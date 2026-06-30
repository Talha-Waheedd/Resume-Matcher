"""
Plotly visualizations for match scores and skill comparisons.

Keeps Streamlit out of this module so chart logic can be tested independently.
"""

from __future__ import annotations

import plotly.graph_objects as go


def _score_color(score: float) -> str:
    """Return gauge bar color based on score thresholds."""
    if score < 50:
        return "#e74c3c"
    if score < 75:
        return "#f39c12"
    return "#27ae60"


def create_match_gauge(score: float) -> go.Figure:
    """
    Create a Plotly gauge chart for the match percentage.

    Color zones: red (<50%), yellow (50-75%), green (>75%).

    Args:
        score: Match percentage 0-100.

    Returns:
        Plotly Figure ready for st.plotly_chart.
    """
    color = _score_color(score)
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "%", "font": {"size": 36}},
            title={"text": "Match Score", "font": {"size": 16}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1},
                "bar": {"color": color, "thickness": 0.75},
                "bgcolor": "white",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 50], "color": "#fadbd8"},
                    {"range": [50, 75], "color": "#fdebd0"},
                    {"range": [75, 100], "color": "#d5f5e3"},
                ],
            },
        )
    )
    fig.update_layout(
        height=280,
        margin=dict(t=50, b=20, l=30, r=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def create_skill_overlap_bar(matched: int, missing: int) -> go.Figure:
    """
    Create a simple bar chart showing matched vs missing skill counts.

    Args:
        matched: Number of matched skills.
        missing: Number of missing skills.

    Returns:
        Plotly bar chart Figure.
    """
    fig = go.Figure(
        data=[
            go.Bar(
                x=["Matched", "Missing"],
                y=[matched, missing],
                marker_color=["#27ae60", "#e74c3c"],
            )
        ]
    )
    fig.update_layout(
        title="Skills Overview",
        height=250,
        margin=dict(t=40, b=20, l=30, r=30),
        yaxis_title="Count",
    )
    return fig
