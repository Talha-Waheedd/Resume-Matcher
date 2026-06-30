"""
Resume analysis: skills, experience, education, and section detection.

Keeps Streamlit out of this module so analysis logic can be tested independently.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.skill_extractor import extract_degrees, extract_skills, load_skill_database
from src.text_cleaner import clean_text

SECTION_PATTERN = re.compile(
    r"(?i)^(skills?|experience|education|projects?|summary|work\s+history|employment)\s*:?\s*$"
)
EXPERIENCE_YEARS_PATTERN = re.compile(
    r"(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)?",
    re.IGNORECASE,
)
DATE_RANGE_PATTERN = re.compile(
    r"(\d{4})\s*[-–—]\s*(\d{4}|present|current)",
    re.IGNORECASE,
)


@dataclass
class ResumeAnalysis:
    """Structured output from resume analysis."""

    skills: list[str] = field(default_factory=list)
    experience_years: float | None = None
    education: list[str] = field(default_factory=list)
    sections_found: list[str] = field(default_factory=list)
    has_skills_section: bool = False
    roles: list[str] = field(default_factory=list)
    raw_text: str = ""


def _detect_sections(text: str) -> dict[str, str]:
    """
    Split resume into sections by common header names.

    Returns:
        Dict mapping section name to section body text.
    """
    lines = text.splitlines()
    sections: dict[str, str] = {}
    current = "general"
    buffer: list[str] = []

    for line in lines:
        stripped = line.strip()
        if SECTION_PATTERN.match(stripped):
            if buffer:
                sections[current] = "\n".join(buffer).strip()
            current = stripped.rstrip(":").lower()
            buffer = []
        else:
            buffer.append(line)

    if buffer:
        sections[current] = "\n".join(buffer).strip()
    return sections


def _estimate_experience_years(text: str) -> float | None:
    """
    Estimate total years of experience from explicit mentions and date ranges.

    Prefers explicit 'X years' statements; falls back to date range span.
    """
    year_matches = EXPERIENCE_YEARS_PATTERN.findall(text)
    if year_matches:
        return float(max(int(y) for y in year_matches))

    dates = DATE_RANGE_PATTERN.findall(text)
    if not dates:
        return None

    start_years: list[int] = []
    end_years: list[int] = []
    for start, end in dates:
        start_years.append(int(start))
        if end.lower() in ("present", "current"):
            from datetime import datetime

            end_years.append(datetime.now().year)
        else:
            end_years.append(int(end))

    if start_years and end_years:
        return float(max(end_years) - min(start_years))
    return None


def _extract_roles(text: str) -> list[str]:
    """Extract likely job title lines near date ranges."""
    roles: list[str] = []
    for line in text.splitlines():
        if DATE_RANGE_PATTERN.search(line) and "|" in line:
            title = line.split("|")[0].strip()
            if title and len(title) < 80:
                roles.append(title)
        elif DATE_RANGE_PATTERN.search(line) and len(line) < 100:
            title = DATE_RANGE_PATTERN.sub("", line).strip(" |-")
            if title:
                roles.append(title)
    return roles[:10]


def analyze_resume(text: str, skill_db: dict | None = None, nlp=None) -> ResumeAnalysis:
    """
    Analyze a resume for skills, experience, education, and structure.

    Args:
        text: Raw resume text (from PDF or paste).
        skill_db: Optional skill dictionary override.
        nlp: Optional pre-loaded spaCy model.

    Returns:
        ResumeAnalysis with extracted features.
    """
    cleaned = clean_text(text)
    if not cleaned:
        return ResumeAnalysis()

    db = skill_db or load_skill_database()
    sections = _detect_sections(cleaned)
    sections_found = [k for k in sections if k != "general"]

    skills = extract_skills(cleaned, db, nlp=nlp)
    skills_section = sections.get("skills", sections.get("skill", ""))
    has_skills_section = bool(skills_section)

    if skills_section:
        section_skills = set(extract_skills(skills_section, db, nlp=nlp, use_noun_chunks=False))
        skills = sorted(set(skills) | section_skills)

    education_text = sections.get("education", "")
    education = extract_degrees(education_text or cleaned)

    return ResumeAnalysis(
        skills=skills,
        experience_years=_estimate_experience_years(cleaned),
        education=education,
        sections_found=sections_found,
        has_skills_section=has_skills_section,
        roles=_extract_roles(cleaned),
        raw_text=cleaned,
    )
