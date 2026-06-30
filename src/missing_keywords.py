"""
Missing keyword gap analysis with importance ranking.

Keeps Streamlit out of this module so gap analysis can be tested independently.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.job_analyzer import JobAnalysis
from src.resume_analyzer import ResumeAnalysis


@dataclass
class MissingKeyword:
    """A skill required by the job but absent from the resume."""

    skill: str
    importance: float
    context: str
    priority: str


def priority_label(importance: float) -> str:
    """
    Map importance score to a human-readable priority badge.

    Args:
        importance: Score between 0 and 1.

    Returns:
        'High', 'Medium', or 'Low'.
    """
    if importance > 0.7:
        return "High"
    if importance >= 0.4:
        return "Medium"
    return "Low"


def find_missing(
    job: JobAnalysis,
    resume: ResumeAnalysis,
    top_n: int | None = None,
) -> list[MissingKeyword]:
    """
    Find skills in the job description missing from the resume, ranked by importance.

    Args:
        job: Parsed job description analysis.
        resume: Parsed resume analysis.
        top_n: Optional limit on number of results.

    Returns:
        List of MissingKeyword sorted by importance descending.
    """
    resume_skills = set(resume.skills)
    missing_skills = [s for s in job.all_skills if s not in resume_skills]
    missing_skills.sort(
        key=lambda s: job.skill_importance.get(s, 0.0),
        reverse=True,
    )

    if top_n is not None:
        missing_skills = missing_skills[:top_n]

    return [
        MissingKeyword(
            skill=skill,
            importance=job.skill_importance.get(skill, 0.0),
            context=job.skill_context.get(skill, ""),
            priority=priority_label(job.skill_importance.get(skill, 0.0)),
        )
        for skill in missing_skills
    ]
