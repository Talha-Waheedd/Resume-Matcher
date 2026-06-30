"""
Skill extraction via dictionary matching and spaCy noun chunks.

Keeps Streamlit out of this module so extraction logic can be tested independently.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from src.nlp_processor import extract_noun_chunks, process_text
from src.text_cleaner import to_lowercase_copy

SKILLS_DIR = Path(__file__).parent.parent / "data" / "skills"

# Tools/cloud/frameworks subset for TOOL bucket classification
TOOL_SKILLS = {
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Git", "Jenkins",
    "Terraform", "Ansible", "Jira", "Tableau", "Power BI", "Excel",
    "MongoDB", "PostgreSQL", "MySQL", "Redis", "Snowflake", "Airflow",
    "React", "Angular", "Vue.js", "Node.js", "Django", "Flask",
    "FastAPI", "Spring Boot", ".NET", "Selenium", "Streamlit",
}

QUALIFICATION_SKILLS = {
    "AWS Certified", "PMP", "CPA", "Six Sigma",
}

DEGREE_PATTERNS = [
    r"\bB\.?S\.?\b",
    r"\bBachelor(?:'s)?\b",
    r"\bM\.?S\.?\b",
    r"\bMaster(?:'s)?\b",
    r"\bPh\.?D\.?\b",
    r"\bMBA\b",
    r"\bAssociate(?:'s)?\b",
]


def load_skill_database() -> dict[str, list[str]]:
    """
    Load and merge tech and general skill dictionaries from JSON files.

    Returns:
        Mapping of canonical skill name to list of aliases.
    """
    combined: dict[str, list[str]] = {}
    for filename in ("tech_skills.json", "general_skills.json"):
        path = SKILLS_DIR / filename
        if path.exists():
            with open(path, encoding="utf-8") as f:
                combined.update(json.load(f))
    return combined


def _alias_pattern(alias: str) -> re.Pattern[str]:
    """
    Build a case-insensitive regex for an alias with word boundaries.

    Short aliases (<=2 chars) use stricter boundary rules to reduce false positives.
    """
    escaped = re.escape(alias.lower())
    if len(alias) <= 2:
        return re.compile(rf"(?<![a-zA-Z]){escaped}(?![a-zA-Z])", re.IGNORECASE)
    return re.compile(rf"\b{escaped}\b", re.IGNORECASE)


def _build_patterns(skill_db: dict[str, list[str]]) -> dict[str, list[re.Pattern[str]]]:
    """Pre-compile regex patterns for all skill aliases."""
    patterns: dict[str, list[re.Pattern[str]]] = {}
    for canonical, aliases in skill_db.items():
        all_aliases = list(dict.fromkeys([canonical.lower(), *[a.lower() for a in aliases]]))
        patterns[canonical] = [_alias_pattern(a) for a in all_aliases]
    return patterns


def extract_skills(
    text: str,
    skill_db: dict[str, list[str]] | None = None,
    nlp=None,
    use_noun_chunks: bool = True,
) -> list[str]:
    """
    Extract normalized skill names from text using dictionary matching.

    Args:
        text: Raw or cleaned resume/JD text.
        skill_db: Mapping of canonical skill name to alias list.
        nlp: Optional pre-loaded spaCy model.
        use_noun_chunks: Whether to supplement with spaCy noun chunks.

    Returns:
        Sorted list of unique canonical skill names found in text.
    """
    if not text or not text.strip():
        return []

    db = skill_db or load_skill_database()
    patterns = _build_patterns(db)
    text_lower = to_lowercase_copy(text)
    found: set[str] = set()

    for canonical, alias_patterns in patterns.items():
        for pattern in alias_patterns:
            if pattern.search(text_lower):
                found.add(canonical)
                break

    if use_noun_chunks and len(text) > 50:
        try:
            doc = process_text(text, nlp=nlp)
            for chunk in extract_noun_chunks(doc):
                for canonical, alias_patterns in patterns.items():
                    if canonical.lower() in chunk or any(
                        ap.search(chunk) for ap in alias_patterns
                    ):
                        found.add(canonical)
        except Exception:
            pass

    return sorted(found)


def extract_degrees(text: str) -> list[str]:
    """
    Detect degree mentions using regex patterns.

    Args:
        text: Resume or job description text.

    Returns:
        List of matched degree strings.
    """
    degrees: list[str] = []
    for pattern in DEGREE_PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            degrees.append(match.group(0))
    return list(dict.fromkeys(degrees))


def classify_skills(skills: list[str]) -> dict[str, list[str]]:
    """
    Bucket extracted skills into SKILL, TOOL, and QUALIFICATION categories.

    Args:
        skills: List of canonical skill names.

    Returns:
        Dict with category keys and skill lists.
    """
    buckets: dict[str, list[str]] = {
        "SKILL": [],
        "TOOL": [],
        "QUALIFICATION": [],
    }
    for skill in skills:
        if skill in QUALIFICATION_SKILLS:
            buckets["QUALIFICATION"].append(skill)
        elif skill in TOOL_SKILLS:
            buckets["TOOL"].append(skill)
        else:
            buckets["SKILL"].append(skill)
    return buckets
