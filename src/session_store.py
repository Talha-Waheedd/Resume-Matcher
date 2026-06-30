"""
Session history and report export helpers.

Uses plain dicts so this module stays testable without Streamlit.
Streamlit session_state wiring lives in app.py / ui_helpers.py.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from src.matcher import MatchResult
from src.missing_keywords import MissingKeyword
from src.suggestions import Suggestion


def make_history_entry(
    score: float,
    matched: list[str],
    missing: list[str],
    job_snippet: str,
) -> dict[str, Any]:
    """
    Create a session history record for one analysis run.

    Args:
        score: Final match percentage.
        matched: List of matched skill names.
        missing: List of missing skill names.
        job_snippet: First line or title from the job description.

    Returns:
        Dict suitable for st.session_state['history'].
    """
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "score": score,
        "matched_count": len(matched),
        "missing_count": len(missing),
        "matched": matched,
        "missing": missing,
        "job_snippet": job_snippet[:80],
    }


def build_report(
    match: MatchResult,
    missing: list[MissingKeyword],
    suggestions: list[Suggestion],
    job_text: str,
) -> dict[str, Any]:
    """
    Build a JSON-serializable analysis report.

    Args:
        match: Match result with scores and skill lists.
        missing: Ranked missing keywords.
        suggestions: Actionable suggestions.
        job_text: Original job description text.

    Returns:
        Report dict for JSON export.
    """
    return {
        "score": match.final_score,
        "breakdown": {
            "skills": match.weighted_skill_score,
            "experience": match.experience_score,
            "education": match.education_score,
            "overlap": match.overlap_score,
            "tfidf": match.tfidf_score,
        },
        "matched_skills": match.matched_skills,
        "missing_skills": [
            {
                "skill": m.skill,
                "importance": m.importance,
                "priority": m.priority,
                "context": m.context,
            }
            for m in missing
        ],
        "suggestions": [
            {
                "skill": s.skill,
                "importance": s.importance,
                "priority": s.priority,
                "context": s.context,
                "action": s.action,
            }
            for s in suggestions
        ],
        "job_snippet": job_text.splitlines()[0][:80] if job_text else "",
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def report_to_json(report: dict[str, Any]) -> str:
    """Serialize a report dict to formatted JSON."""
    return json.dumps(report, indent=2)


def report_to_text(report: dict[str, Any]) -> str:
    """Serialize a report dict to a plain-text summary."""
    lines = [
        "RESUME KEYWORD MATCHER — ANALYSIS REPORT",
        "=" * 44,
        f"Match Score: {report['score']}%",
        "",
        "Score Breakdown:",
        f"  Skills:      {report['breakdown']['skills']}%",
        f"  Experience:  {report['breakdown']['experience']}%",
        f"  Education:   {report['breakdown']['education']}%",
        f"  Overlap:     {report['breakdown']['overlap']}%",
        f"  TF-IDF:      {report['breakdown']['tfidf']}%",
        "",
        f"Matched Skills ({len(report['matched_skills'])}):",
    ]
    lines.extend(f"  - {s}" for s in report["matched_skills"])
    lines.append("")
    lines.append(f"Missing Skills ({len(report['missing_skills'])}):")
    for item in report["missing_skills"]:
        lines.append(f"  - {item['skill']} [{item['priority']}]")
    lines.append("")
    lines.append("Suggestions:")
    for s in report["suggestions"]:
        lines.append(f"  - [{s['action']}] {s['skill']}: {s['context'][:100]}")
    return "\n".join(lines)
