"""
Resume Keyword Matcher — Streamlit entry point.

Run with: streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from src.highlighter import build_overlap_table_rows, highlight_keywords, highlight_keywords_multi
from src.job_analyzer import analyze_job
from src.matcher import compute_match
from src.missing_keywords import find_missing
from src.nlp_processor import set_nlp
from src.pdf_parser import PDFParserError, extract_text_from_pdf, validate_file_size
from src.resume_analyzer import analyze_resume
from src.session_store import (
    build_report,
    make_history_entry,
    report_to_json,
    report_to_text,
)
from src.suggestions import generate_suggestions
from src.text_cleaner import clean_text
from src.ui_helpers import (
    COLORS,
    append_history,
    apply_custom_styles,
    init_session_state,
    load_sample_data,
    render_header,
    render_metrics_row,
    render_priority_badge,
    render_skill_chips,
)
from src.visualizations import create_match_gauge, create_skill_overlap_bar


@st.cache_resource
def load_spacy_model():
    """Load spaCy model once per Streamlit session."""
    import spacy

    return spacy.load("en_core_web_sm")


def render_sidebar() -> None:
    """Sidebar: sample data, session history, export."""
    st.sidebar.header("Options")

    if st.sidebar.button("Load Sample Data", use_container_width=True):
        resume_text, job_text = load_sample_data()
        st.session_state.resume_text = resume_text
        st.session_state.job_text = job_text
        st.session_state.analysis_done = False
        st.toast("Sample data loaded!")

    st.sidebar.divider()
    st.sidebar.subheader("Session History")

    history = st.session_state.get("history", [])
    if not history:
        st.sidebar.caption("No analyses yet.")
    else:
        for i, entry in enumerate(history[:5]):
            st.sidebar.caption(
                f"**{entry['score']}%** — {entry['job_snippet']} "
                f"({entry['matched_count']} matched)"
            )

    if st.session_state.get("last_report"):
        report = st.session_state.last_report
        st.sidebar.download_button(
            "Export Report (JSON)",
            data=report_to_json(report),
            file_name="match_report.json",
            mime="application/json",
            use_container_width=True,
        )
        st.sidebar.download_button(
            "Export Report (TXT)",
            data=report_to_text(report),
            file_name="match_report.txt",
            mime="text/plain",
            use_container_width=True,
        )


def render_input_column() -> tuple[str, str, bool]:
    """Left column: resume upload and job description input."""
    resume_text = st.session_state.get("resume_text", "")
    job_text = st.session_state.get("job_text", "")

    uploaded = st.file_uploader(
        "Upload Resume (PDF)",
        type=["pdf"],
        help="PDF only, max 5 MB. Text-based PDFs work best.",
    )

    if uploaded is not None:
        if not validate_file_size(uploaded.size):
            st.error("File must be under 5 MB.")
        else:
            try:
                resume_text = extract_text_from_pdf(uploaded.read())
                st.session_state.resume_text = resume_text
                st.success("Resume extracted successfully.")
            except PDFParserError as exc:
                st.error(str(exc))

    use_text_resume = st.checkbox(
        "Or paste resume text",
        help="Use this if you don't have a PDF handy.",
    )
    if use_text_resume:
        pasted_resume = st.text_area(
            "Resume Text",
            value=resume_text,
            height=200,
            placeholder="Paste your resume text here...",
        )
        if pasted_resume:
            resume_text = clean_text(pasted_resume)
            st.session_state.resume_text = resume_text

    job_text = st.text_area(
        "Job Description",
        value=job_text,
        height=280,
        placeholder="Paste the full job description here...",
    )
    st.session_state.job_text = job_text

    ready = bool(resume_text.strip()) and bool(job_text.strip())
    analyze_clicked = st.button(
        "Analyze Match",
        type="primary",
        disabled=not ready,
        use_container_width=True,
    )

    if resume_text.strip():
        with st.expander("Extracted Resume Text"):
            st.text(resume_text[:3000] + ("..." if len(resume_text) > 3000 else ""))

    return resume_text, job_text, analyze_clicked


def run_analysis(resume_text: str, job_text: str, nlp) -> None:
    """Execute full analysis pipeline and store results."""
    with st.spinner("Analyzing resume and job description..."):
        job = analyze_job(job_text, nlp=nlp)
        resume = analyze_resume(resume_text, nlp=nlp)
        match = compute_match(job, resume)
        missing = find_missing(job, resume)
        suggestions = generate_suggestions(job, resume, match)

    st.session_state.analysis_result = {
        "job": job,
        "resume": resume,
        "match": match,
        "missing": missing,
        "suggestions": suggestions,
    }

    report = build_report(match, missing, suggestions, job_text)
    st.session_state.last_report = report
    append_history(
        make_history_entry(
            match.final_score,
            match.matched_skills,
            [m.skill for m in missing],
            job_text,
        )
    )
    st.session_state.analysis_done = True
    st.toast("Analysis complete!")


def render_results() -> None:
    """Right column and bottom panels with analysis results."""
    result = st.session_state.get("analysis_result")
    if not result:
        st.info("Upload a resume and paste a job description, then click **Analyze Match**.")
        return

    job = result["job"]
    resume = result["resume"]
    match = result["match"]
    missing = result["missing"]
    suggestions = result["suggestions"]

    st.plotly_chart(create_match_gauge(match.final_score), use_container_width=True)

    render_metrics_row(
        matched=len(match.matched_skills),
        total=len(job.all_skills),
        experience_years=resume.experience_years,
        education_count=len(resume.education),
        final_score=match.final_score,
    )

    st.subheader("Matched Skills")
    render_skill_chips(match.matched_skills, color=COLORS["match_bg"])

    if job.all_skills:
        st.plotly_chart(
            create_skill_overlap_bar(len(match.matched_skills), len(match.missing_skills)),
            use_container_width=True,
        )

    with st.expander("Score Breakdown"):
        col1, col2, col3 = st.columns(3)
        col1.metric("Weighted Skills (60%)", f"{match.weighted_skill_score}%")
        col2.metric("Experience (30%)", f"{match.experience_score}%")
        col3.metric("Education (10%)", f"{match.education_score}%")
        st.caption(
            f"Overlap: {match.overlap_score}% | TF-IDF: {match.tfidf_score}%"
        )

    st.divider()
    st.subheader("Side-by-Side Comparison")

    comp_left, comp_right = st.columns(2)
    with comp_left:
        st.markdown("**Resume** (matched skills in green)")
        st.markdown(
            highlight_keywords(
                resume.raw_text[:4000],
                match.matched_skills,
                COLORS["match_bg"],
            ),
            unsafe_allow_html=True,
        )
    with comp_right:
        st.markdown("**Job Description** (green = matched, red = missing)")
        jd_colors = {s: COLORS["match_bg"] for s in match.matched_skills}
        jd_colors.update({s: COLORS["missing_bg"] for s in match.missing_skills})
        st.markdown(
            highlight_keywords_multi(job.raw_text[:4000], jd_colors),
            unsafe_allow_html=True,
        )

    rows = build_overlap_table_rows(job.all_skills, resume.skills, job.skill_importance)
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)

    with st.expander("Missing Keywords — Consider adding these to your resume", expanded=True):
        if not missing:
            st.success("No missing keywords — great alignment!")
        else:
            for item in missing[:10]:
                badge = render_priority_badge(item.priority)
                context = item.context or "Mentioned in job description."
                st.markdown(
                    f"**{item.skill}** {badge} — _{context}_",
                    unsafe_allow_html=True,
                )

    with st.expander("Suggestions", expanded=True):
        add_suggestions = [s for s in suggestions if s.action == "add_to_resume"]
        highlight_suggestions = [s for s in suggestions if s.action == "highlight_existing"]

        if add_suggestions:
            st.markdown("**Add these skills to your resume**")
            for s in add_suggestions[:5]:
                badge = render_priority_badge(s.priority)
                ctx = s.context or "Required by the job description."
                st.info(f"**{s.skill}** {badge}\n\n{ctx}")

        if highlight_suggestions:
            st.markdown("**Skills to highlight more prominently**")
            for s in highlight_suggestions[:3]:
                st.warning(s.context)

        if not add_suggestions and not highlight_suggestions:
            st.success("Your resume aligns well with this job description.")


def main() -> None:
    st.set_page_config(
        page_title="Resume Keyword Matcher",
        page_icon="📄",
        layout="wide",
    )
    init_session_state()
    apply_custom_styles()
    render_sidebar()
    render_header()

    nlp = load_spacy_model()
    set_nlp(nlp)

    left_col, right_col = st.columns([1, 1], gap="large")

    with left_col:
        st.subheader("Input")
        resume_text, job_text, analyze_clicked = render_input_column()

    with right_col:
        st.subheader("Results")
        if analyze_clicked:
            if not resume_text.strip() or not job_text.strip():
                st.warning("Please provide both a resume and a job description.")
            else:
                run_analysis(resume_text, job_text, nlp)
        render_results()


if __name__ == "__main__":
    main()
