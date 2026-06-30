"""
Streamlit UI helpers: theming, session state, layout, and badges.

This is the only src module that references Streamlit types for rendering helpers.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

ASSETS_DIR = Path(__file__).parent.parent / "assets"
DATA_DIR = Path(__file__).parent.parent / "data"

COLORS = {
    "primary": "#1a365d",
    "accent": "#2b6cb0",
    "success": "#27ae60",
    "warning": "#f39c12",
    "danger": "#e74c3c",
    "match_bg": "#d5f5e3",
    "missing_bg": "#fadbd8",
}


def init_session_state() -> None:
    """Initialize session state defaults for history and analysis results."""
    defaults = {
        "history": [],
        "last_report": None,
        "resume_text": "",
        "job_text": "",
        "analysis_done": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def apply_custom_styles() -> None:
    """Inject corporate color theme via CSS."""
    css_path = ASSETS_DIR / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    else:
        st.markdown(
            f"""
            <style>
            .main-header {{
                color: {COLORS['primary']};
                font-size: 2rem;
                font-weight: 700;
                margin-bottom: 0.25rem;
            }}
            .sub-header {{
                color: {COLORS['accent']};
                font-size: 1rem;
                margin-bottom: 1.5rem;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )


def render_header() -> None:
    """Render the app title and subtitle."""
    st.markdown('<p class="main-header">Resume Keyword Matcher</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Compare your resume against a job description</p>',
        unsafe_allow_html=True,
    )


def render_priority_badge(priority: str) -> str:
    """Return HTML for a colored priority badge."""
    color_map = {"High": COLORS["danger"], "Medium": COLORS["warning"], "Low": COLORS["accent"]}
    color = color_map.get(priority, COLORS["accent"])
    return (
        f"<span style='background:{color};color:white;padding:2px 8px;"
        f"border-radius:4px;font-size:0.8rem;'>{priority}</span>"
    )


def render_skill_chips(skills: list[str], color: str = "#d5f5e3") -> None:
    """Render skills as inline colored chips."""
    if not skills:
        st.caption("No skills detected.")
        return
    chips = " ".join(
        f"<span style='background:{color};padding:4px 10px;margin:2px;"
        f"border-radius:12px;display:inline-block;font-size:0.85rem;'>{s}</span>"
        for s in skills
    )
    st.markdown(chips, unsafe_allow_html=True)


def render_metrics_row(
    matched: int,
    total: int,
    experience_years: float | None,
    education_count: int,
    final_score: float,
) -> None:
    """Render key metrics in a four-column row."""
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Skills Matched", f"{matched}/{total}")
    with col2:
        st.metric("Match Score", f"{final_score}%")
    with col3:
        exp_display = f"{experience_years:.0f} yrs" if experience_years else "N/A"
        st.metric("Experience", exp_display)
    with col4:
        st.metric("Education Items", education_count)


def load_sample_data() -> tuple[str, str]:
    """
    Load bundled sample resume and job description text.

    Returns:
        Tuple of (resume_text, job_description_text).
    """
    resume_path = DATA_DIR / "sample_resume.txt"
    job_path = DATA_DIR / "sample_job_description.txt"
    resume_text = resume_path.read_text(encoding="utf-8") if resume_path.exists() else ""
    job_text = job_path.read_text(encoding="utf-8") if job_path.exists() else ""
    return resume_text, job_text


def append_history(entry: dict) -> None:
    """Append an analysis entry to session history (keep last 10)."""
    history = st.session_state.get("history", [])
    history.insert(0, entry)
    st.session_state["history"] = history[:10]
