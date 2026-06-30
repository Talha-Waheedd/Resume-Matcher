"""
Job description analysis: section detection, skill importance, and context.

Keeps Streamlit out of this module so analysis logic can be tested independently.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from src.skill_extractor import extract_degrees, extract_skills, load_skill_database
from src.text_cleaner import clean_text, to_lowercase_copy

REQUIRED_HEADERS = re.compile(
    r"(?i)^(requirements?|qualifications?|must\s+have|required|minimum\s+qualifications?)\s*:?\s*$"
)
OPTIONAL_HEADERS = re.compile(
    r"(?i)^(nice\s+to\s+have|preferred|bonus|pluses?)\s*:?\s*$"
)
SECTION_HEADERS = re.compile(
    r"(?i)^(requirements?|qualifications?|responsibilities|about|nice\s+to\s+have|preferred)\s*:?\s*$"
)

EXPERIENCE_PATTERN = re.compile(
    r"(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+[\w-]+){0,4}\s*(?:experience|exp\b)",
    re.IGNORECASE,
)


@dataclass
class JobAnalysis:
    """Structured output from job description analysis."""

    all_skills: list[str] = field(default_factory=list)
    required_skills: list[str] = field(default_factory=list)
    optional_skills: list[str] = field(default_factory=list)
    skill_importance: dict[str, float] = field(default_factory=dict)
    skill_context: dict[str, str] = field(default_factory=dict)
    min_experience_years: float | None = None
    degrees_required: list[str] = field(default_factory=list)
    raw_text: str = ""


def _split_sections(text: str) -> list[tuple[str, str]]:
    """
    Split job description into labeled sections by header lines.

    Returns:
        List of (section_label, section_body) tuples.
    """
    lines = text.splitlines()
    sections: list[tuple[str, str]] = []
    current_label = "general"
    current_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if SECTION_HEADERS.match(stripped):
            if current_lines:
                sections.append((current_label, "\n".join(current_lines)))
            label = stripped.rstrip(":").lower()
            if REQUIRED_HEADERS.match(stripped):
                current_label = "required"
            elif OPTIONAL_HEADERS.match(stripped):
                current_label = "optional"
            else:
                current_label = label
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        sections.append((current_label, "\n".join(current_lines)))
    return sections if sections else [("general", text)]


def _skill_context(text: str, skill: str, skill_db: dict[str, list[str]]) -> str:
    """Return the sentence containing a skill mention, if found."""
    sentences = re.split(r"[.!?\n]+", text)
    aliases = [skill.lower()] + [a.lower() for a in skill_db.get(skill, [])]
    for sentence in sentences:
        lower = sentence.lower()
        if any(alias in lower for alias in aliases):
            return sentence.strip()[:200]
    return ""


def _position_score(text_lower: str, skill: str, aliases: list[str]) -> float:
    """Score 0-1 based on how early the skill appears in the text."""
    positions: list[int] = []
    for alias in [skill.lower(), *[a.lower() for a in aliases]]:
        idx = text_lower.find(alias)
        if idx >= 0:
            positions.append(idx)
    if not positions:
        return 0.0
    earliest = min(positions)
    return max(0.0, 1.0 - earliest / max(len(text_lower), 1))


def analyze_job(text: str, skill_db: dict | None = None, nlp=None) -> JobAnalysis:
    """
    Analyze a job description for skills, requirements, and importance scores.

    Args:
        text: Raw job description text.
        skill_db: Optional skill dictionary override.
        nlp: Optional pre-loaded spaCy model.

    Returns:
        JobAnalysis with skills, importance scores, and context snippets.
    """
    cleaned = clean_text(text)
    if not cleaned:
        return JobAnalysis()

    db = skill_db or load_skill_database()
    all_skills = extract_skills(cleaned, db, nlp=nlp)
    sections = _split_sections(cleaned)
    text_lower = to_lowercase_copy(cleaned)

    required_skills: set[str] = set()
    optional_skills: set[str] = set()

    for label, body in sections:
        section_skills = set(extract_skills(body, db, nlp=nlp, use_noun_chunks=False))
        if label == "required":
            required_skills.update(section_skills)
        elif label == "optional":
            optional_skills.update(section_skills)

    if not required_skills and not optional_skills:
        fold_len = int(len(cleaned) * 0.4)
        above_fold = cleaned[:fold_len]
        required_skills = set(extract_skills(above_fold, db, nlp=nlp, use_noun_chunks=False))
        optional_skills = set(all_skills) - required_skills
    else:
        unassigned = set(all_skills) - required_skills - optional_skills
        required_skills.update(unassigned & set(all_skills))

    skill_counts: Counter[str] = Counter()
    for skill in all_skills:
        aliases = db.get(skill, [])
        search_terms = [skill.lower(), *[a.lower() for a in aliases]]
        count = sum(len(re.findall(re.escape(term), text_lower)) for term in search_terms)
        skill_counts[skill] = max(count, 1)

    max_count = max(skill_counts.values()) if skill_counts else 1
    importance: dict[str, float] = {}
    context: dict[str, str] = {}

    for skill in all_skills:
        norm_freq = skill_counts[skill] / max_count
        pos = _position_score(text_lower, skill, db.get(skill, []))
        if skill in required_skills:
            section_bonus = 1.0
        elif skill in optional_skills:
            section_bonus = 0.3
        else:
            section_bonus = 0.6
        importance[skill] = round(
            0.5 * norm_freq + 0.3 * pos + 0.2 * section_bonus, 3
        )
        context[skill] = _skill_context(cleaned, skill, db)

    exp_match = EXPERIENCE_PATTERN.search(cleaned)
    min_years = float(exp_match.group(1)) if exp_match else None

    return JobAnalysis(
        all_skills=all_skills,
        required_skills=sorted(required_skills),
        optional_skills=sorted(optional_skills),
        skill_importance=importance,
        skill_context=context,
        min_experience_years=min_years,
        degrees_required=extract_degrees(cleaned),
        raw_text=cleaned,
    )
