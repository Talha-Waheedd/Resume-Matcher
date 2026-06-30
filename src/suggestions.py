"""
Actionable suggestions for improving resume-job alignment.

Keeps Streamlit out of this module so suggestion logic can be tested independently.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.job_analyzer import JobAnalysis
from src.matcher import MatchResult
from src.missing_keywords import find_missing, priority_label
from src.resume_analyzer import ResumeAnalysis
from src.skill_extractor import load_skill_database


@dataclass
class Suggestion:
    """A single actionable recommendation for the user."""

    skill: str
    importance: float
    context: str
    action: str  # "add_to_resume" | "highlight_existing"
    priority: str = ""


def generate_suggestions(
    job: JobAnalysis,
    resume: ResumeAnalysis,
    match: MatchResult,
    top_n: int = 5,
) -> list[Suggestion]:
    """
    Generate suggestions for skills to add and skills to highlight.

    Args:
        job: Parsed job description analysis.
        resume: Parsed resume analysis.
        match: Match result with skill lists.
        top_n: Number of top missing skills to suggest adding.

    Returns:
        List of Suggestion objects.
    """
    suggestions: list[Suggestion] = []
    missing = find_missing(job, resume, top_n=top_n)

    for item in missing:
        suggestions.append(
            Suggestion(
                skill=item.skill,
                importance=item.importance,
                context=item.context,
                action="add_to_resume",
                priority=item.priority,
            )
        )

    db = load_skill_database()
    resume_lower = resume.raw_text.lower()
    if not resume.has_skills_section:
        for skill in resume.skills:
            aliases = [skill.lower()] + [a.lower() for a in db.get(skill, [])]
            in_body = any(alias in resume_lower for alias in aliases)
            if in_body and skill in match.matched_skills:
                suggestions.append(
                    Suggestion(
                        skill=skill,
                        importance=job.skill_importance.get(skill, 0.5),
                        context=(
                            f"'{skill}' appears in your experience but not in a "
                            "dedicated Skills section. Consider adding a Skills "
                            "section or highlighting it in Projects."
                        ),
                        action="highlight_existing",
                        priority=priority_label(job.skill_importance.get(skill, 0.5)),
                    )
                )

    return suggestions[: top_n + 3]
