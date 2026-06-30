"""
HTML keyword highlighting for side-by-side resume/JD comparison.

Keeps Streamlit out of this module so highlighting logic can be tested independently.
"""

from __future__ import annotations

import html
import re

from src.skill_extractor import load_skill_database


def _skill_pattern(skill: str, aliases: list[str]) -> re.Pattern[str]:
    """Build regex for a skill and its aliases."""
    terms = [re.escape(skill)] + [re.escape(a) for a in aliases]
    pattern = "|".join(terms)
    return re.compile(rf"\b(?:{pattern})\b", re.IGNORECASE)


def highlight_keywords(
    text: str,
    keywords: list[str],
    color: str,
    skill_db: dict | None = None,
) -> str:
    """
    Wrap keyword matches in HTML span tags for st.markdown(unsafe_allow_html=True).

    Args:
        text: Original text to highlight.
        keywords: Canonical skill names to highlight.
        color: Background color hex for highlights.
        skill_db: Optional skill dictionary for alias matching.

    Returns:
        HTML string with highlighted keywords.
    """
    if not text or not keywords:
        return f"<pre style='white-space:pre-wrap;font-family:inherit;'>{html.escape(text)}</pre>"

    db = skill_db or load_skill_database()
    escaped_text = html.escape(text)
    result = escaped_text

    for skill in sorted(keywords, key=len, reverse=True):
        aliases = db.get(skill, [])
        pattern = _skill_pattern(skill, aliases)

        def replacer(match: re.Match[str]) -> str:
            return (
                f"<mark style='background-color:{color};padding:1px 3px;"
                f"border-radius:3px;'>{match.group(0)}</mark>"
            )

        result = pattern.sub(replacer, result)

    return f"<pre style='white-space:pre-wrap;font-family:inherit;'>{result}</pre>"


def highlight_keywords_multi(
    text: str,
    keyword_colors: dict[str, str],
    skill_db: dict | None = None,
) -> str:
    """
    Highlight keywords with per-skill colors (later skills processed first by length).

    Args:
        text: Original text to highlight.
        keyword_colors: Mapping of skill name to background color hex.
        skill_db: Optional skill dictionary for alias matching.

    Returns:
        HTML string with colored highlights.
    """
    if not text or not keyword_colors:
        return f"<pre style='white-space:pre-wrap;font-family:inherit;'>{html.escape(text)}</pre>"

    db = skill_db or load_skill_database()
    result = html.escape(text)

    for skill in sorted(keyword_colors, key=len, reverse=True):
        color = keyword_colors[skill]
        aliases = db.get(skill, [])
        pattern = _skill_pattern(skill, aliases)

        def replacer(match: re.Match[str], c=color) -> str:
            return (
                f"<mark style='background-color:{c};padding:1px 3px;"
                f"border-radius:3px;'>{match.group(0)}</mark>"
            )

        result = pattern.sub(replacer, result)

    return f"<pre style='white-space:pre-wrap;font-family:inherit;'>{result}</pre>"


def build_overlap_table_rows(
    job_skills: list[str],
    resume_skills: list[str],
    importance: dict[str, float],
) -> list[dict]:
    """
    Build rows for the skill overlap comparison table.

    Args:
        job_skills: Skills found in job description.
        resume_skills: Skills found in resume.
        importance: Skill importance scores from job analysis.

    Returns:
        List of dicts with Skill, In Resume, In Job, Importance columns.
    """
    all_skills = sorted(set(job_skills) | set(resume_skills))
    resume_set = set(resume_skills)
    job_set = set(job_skills)
    rows = []
    for skill in all_skills:
        imp = importance.get(skill, 0.0)
        rows.append(
            {
                "Skill": skill,
                "In Resume": "Yes" if skill in resume_set else "No",
                "In Job": "Yes" if skill in job_set else "No",
                "Importance": priority_label_from_score(imp),
            }
        )
    rows.sort(key=lambda r: importance.get(r["Skill"], 0.0), reverse=True)
    return rows


def priority_label_from_score(score: float) -> str:
    """Convert importance score to label for table display."""
    if score > 0.7:
        return "High"
    if score >= 0.4:
        return "Medium"
    if score > 0:
        return "Low"
    return "—"
