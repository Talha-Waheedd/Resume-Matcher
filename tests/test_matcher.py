"""Tests for match scoring."""

from __future__ import annotations

from pathlib import Path

from src.job_analyzer import analyze_job
from src.matcher import compute_match
from src.resume_analyzer import analyze_resume

DATA_DIR = Path(__file__).parent.parent / "data"


def _sample_analyses():
    resume_text = (DATA_DIR / "sample_resume.txt").read_text(encoding="utf-8")
    job_text = (DATA_DIR / "sample_job_description.txt").read_text(encoding="utf-8")
    return analyze_resume(resume_text), analyze_job(job_text)


def test_sample_data_produces_reasonable_score():
    resume, job = _sample_analyses()
    result = compute_match(job, resume)
    assert 40 <= result.final_score <= 100
    assert len(result.matched_skills) >= 5


def test_identical_skills_high_overlap():
    skills_text = "Python SQL Docker AWS Git REST API Agile pytest Streamlit Pandas"
    resume = analyze_resume(f"SKILLS\n{skills_text}")
    job = analyze_job(f"Requirements\n{skills_text}")
    result = compute_match(job, resume)
    assert result.overlap_score >= 80


def test_disjoint_skills_low_overlap():
    resume = analyze_resume("SKILLS\nExcel Power BI Marketing Sales")
    job = analyze_job("Requirements\nPython Rust Kubernetes Terraform Go")
    result = compute_match(job, resume)
    assert result.overlap_score < 50


def test_combined_score_bounded():
    resume, job = _sample_analyses()
    result = compute_match(job, resume)
    assert 0 <= result.final_score <= 100


def test_experience_score_with_requirement():
    resume = analyze_resume("5+ years of experience in Python development.")
    job = analyze_job("Requirements\n5+ years experience\nPython")
    result = compute_match(job, resume)
    assert result.experience_score == 100.0
