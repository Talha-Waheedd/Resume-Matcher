"""Tests for skill extraction."""

from __future__ import annotations

from src.skill_extractor import extract_skills, load_skill_database


def test_load_skill_database_has_entries():
    db = load_skill_database()
    assert len(db) >= 30
    assert "Python" in db
    assert "Communication" in db


def test_extract_known_tech_skills():
    text = "Experienced in Python, Docker, AWS, and REST API development."
    skills = extract_skills(text, use_noun_chunks=False)
    assert "Python" in skills
    assert "Docker" in skills
    assert "AWS" in skills
    assert "REST API" in skills


def test_extract_aliases():
    text = "Proficient with JavaScript and Node.js frameworks."
    skills = extract_skills(text, use_noun_chunks=False)
    assert "JavaScript" in skills
    assert "Node.js" in skills


def test_no_false_positive_on_substrings():
    text = "Experience with character analysis and spring cleaning."
    skills = extract_skills(text, use_noun_chunks=False)
    assert "R" not in skills
    assert "Java" not in skills


def test_empty_text_returns_empty():
    assert extract_skills("") == []
    assert extract_skills("   ") == []


def test_general_skills_detected():
    text = "Strong leadership and communication skills with stakeholder management."
    skills = extract_skills(text, use_noun_chunks=False)
    assert "Leadership" in skills
    assert "Communication" in skills
