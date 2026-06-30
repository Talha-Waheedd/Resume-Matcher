"""
Match scoring: keyword overlap, TF-IDF similarity, and combined weighted score.

Keeps Streamlit out of this module so matching logic can be tested independently.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.job_analyzer import JobAnalysis
from src.resume_analyzer import ResumeAnalysis


@dataclass
class MatchResult:
    """Structured match score output."""

    final_score: float = 0.0
    overlap_score: float = 0.0
    tfidf_score: float = 0.0
    weighted_skill_score: float = 0.0
    experience_score: float = 0.0
    education_score: float = 0.0
    matched_skills: list[str] = field(default_factory=list)
    missing_skills: list[str] = field(default_factory=list)


def _overlap_score(job: JobAnalysis, resume: ResumeAnalysis) -> tuple[float, list[str], list[str]]:
    """
    Compute simple keyword overlap with 2x weight for required job skills.

    Returns:
        Tuple of (score 0-100, matched skills, missing skills).
    """
    job_set = set(job.all_skills)
    resume_set = set(resume.skills)
    if not job_set:
        return 0.0, [], []

    matched = sorted(job_set & resume_set)
    missing = sorted(job_set - resume_set)

    required = set(job.required_skills)
    weighted_total = sum(2.0 if s in required else 1.0 for s in job_set)
    weighted_matched = sum(
        2.0 if s in required else 1.0 for s in matched
    )
    score = (weighted_matched / weighted_total) * 100 if weighted_total else 0.0
    return round(score, 1), matched, missing


def _tfidf_score(resume_text: str, job_text: str) -> float:
    """
    Compute TF-IDF cosine similarity between resume and job description.

    Returns 0.0 for very short texts where vectorization is unreliable.
    """
    if len(resume_text) < 50 or len(job_text) < 50:
        return 0.0
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform([resume_text, job_text])
        sim = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
        return round(float(sim) * 100, 1)
    except ValueError:
        return 0.0


def _weighted_skill_score(job: JobAnalysis, matched: list[str]) -> float:
    """Score skills by job importance weights."""
    if not job.all_skills:
        return 0.0
    total_weight = sum(job.skill_importance.get(s, 0.5) for s in job.all_skills)
    matched_weight = sum(job.skill_importance.get(s, 0.5) for s in matched)
    if total_weight == 0:
        return 0.0
    return round((matched_weight / total_weight) * 100, 1)


def _experience_score(job: JobAnalysis, resume: ResumeAnalysis) -> float:
    """Score experience alignment (100 if resume meets or exceeds JD minimum)."""
    if job.min_experience_years is None:
        return 100.0
    if resume.experience_years is None:
        return 0.0
    if resume.experience_years >= job.min_experience_years:
        return 100.0
    return round((resume.experience_years / job.min_experience_years) * 100, 1)


def _education_score(job: JobAnalysis, resume: ResumeAnalysis) -> float:
    """Score education alignment based on degree keyword overlap."""
    if not job.degrees_required:
        return 100.0
    if not resume.education:
        return 0.0
    job_degrees_lower = {d.lower() for d in job.degrees_required}
    resume_degrees_lower = {d.lower() for d in resume.education}
    overlap = job_degrees_lower & resume_degrees_lower
    if overlap:
        return 100.0
    if any("bachelor" in d or "bs" in d for d in resume_degrees_lower):
        return 50.0
    return 0.0


def compute_match(job: JobAnalysis, resume: ResumeAnalysis) -> MatchResult:
    """
    Compute final match score using combined weighted methodology.

    Final = 60% skills + 30% experience + 10% education.

    Args:
        job: Parsed job description analysis.
        resume: Parsed resume analysis.

    Returns:
        MatchResult with all score components and skill lists.
    """
    overlap, matched, missing = _overlap_score(job, resume)
    tfidf = _tfidf_score(resume.raw_text, job.raw_text)
    skill_weighted = _weighted_skill_score(job, matched)
    exp_score = _experience_score(job, resume)
    edu_score = _education_score(job, resume)

    final = 0.6 * skill_weighted + 0.3 * exp_score + 0.1 * edu_score
    final = round(min(max(final, 0.0), 100.0), 1)

    return MatchResult(
        final_score=final,
        overlap_score=overlap,
        tfidf_score=tfidf,
        weighted_skill_score=skill_weighted,
        experience_score=exp_score,
        education_score=edu_score,
        matched_skills=matched,
        missing_skills=missing,
    )
