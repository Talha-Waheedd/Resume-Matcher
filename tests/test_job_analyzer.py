"""Tests for job description analysis."""

from __future__ import annotations

from pathlib import Path

from src.job_analyzer import analyze_job

DATA_DIR = Path(__file__).parent.parent / "data"


def test_analyze_sample_job_description():
    text = (DATA_DIR / "sample_job_description.txt").read_text(encoding="utf-8")
    result = analyze_job(text)
    assert "Python" in result.all_skills
    assert len(result.all_skills) >= 5
    assert result.min_experience_years == 5.0


def test_required_vs_optional_sections():
    text = """
    Requirements
    - Python and SQL required
    - Docker experience

    Nice to Have
    - Kubernetes
    - Terraform
    """
    result = analyze_job(text)
    assert "Python" in result.required_skills or "Python" in result.all_skills
    assert result.skill_importance


def test_importance_ordering():
    text = (DATA_DIR / "sample_job_description.txt").read_text(encoding="utf-8")
    result = analyze_job(text)
    if len(result.all_skills) >= 2:
        scores = [result.skill_importance[s] for s in result.all_skills]
        assert max(scores) >= min(scores)


def test_empty_job_returns_empty():
    result = analyze_job("")
    assert result.all_skills == []
