"""Tests for missing keyword analysis."""

from __future__ import annotations

from pathlib import Path

from src.job_analyzer import analyze_job
from src.missing_keywords import find_missing, priority_label
from src.resume_analyzer import analyze_resume

DATA_DIR = Path(__file__).parent.parent / "data"


def test_find_missing_skills():
    resume = analyze_resume("SKILLS\nPython SQL Git")
    job = analyze_job("Requirements\nPython SQL Docker AWS Kubernetes Terraform")
    missing = find_missing(job, resume)
    missing_names = [m.skill for m in missing]
    assert "Docker" in missing_names
    assert "Python" not in missing_names


def test_missing_sorted_by_importance():
    job = analyze_job(
        "Requirements\nPython Python Python\nDocker\nTerraform"
    )
    resume = analyze_resume("SKILLS\nGit")
    missing = find_missing(job, resume)
    if len(missing) >= 2:
        assert missing[0].importance >= missing[-1].importance


def test_priority_labels():
    assert priority_label(0.8) == "High"
    assert priority_label(0.5) == "Medium"
    assert priority_label(0.2) == "Low"


def test_no_missing_when_fully_matched():
    text = "Python SQL Docker AWS Git REST API"
    resume = analyze_resume(f"SKILLS\n{text}")
    job = analyze_job(f"Requirements\n{text}")
    missing = find_missing(job, resume)
    assert missing == []
