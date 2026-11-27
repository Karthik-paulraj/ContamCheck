"""ContamCheck UI Components — Charts & Visualization.

Plotly-based charts with dark theme styling.
"""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

from contamcheck.dashboard.theme import get_theme


def _get_dark_template() -> dict:
    """Get Plotly dark template matching our theme."""
    t = get_theme()
    return {
        "layout": {
            "paper_bgcolor": t.SURFACE,
            "plot_bgcolor": t.SURFACE,
            "font": {"family": t.FONT_FAMILY, "color": t.TEXT_PRIMARY, "size": 12},
            "title": {"font": {"size": 16, "color": t.TEXT_PRIMARY}},
            "xaxis": {
                "gridcolor": t.BORDER,
                "zerolinecolor": t.BORDER,
                "linecolor": t.BORDER,
                "tickfont": {"color": t.TEXT_SECONDARY},
                "titlefont": {"color": t.TEXT_SECONDARY},
            },
            "yaxis": {
                "gridcolor": t.BORDER,
                "zerolinecolor": t.BORDER,
                "linecolor": t.BORDER,
                "tickfont": {"color": t.TEXT_SECONDARY},
                "titlefont": {"color": t.TEXT_SECONDARY},
            },
            "legend": {
                "bgcolor": t.SURFACE,
                "bordercolor": t.BORDER,
                "font": {"color": t.TEXT_PRIMARY},
            },
            "hoverlabel": {
                "bgcolor": t.SURFACE_ELEVATED,
                "bordercolor": t.BORDER,
                "font": {"color": t.TEXT_PRIMARY, "family": t.FONT_FAMILY},
            },
            "colorway": [t.ACCENT, t.SUCCESS, t.WARNING, t.DANGER, "#8b5cf6", "#ec4899"],
        }
    }


def roc_curve(fpr: list[float], tpr: list[float], auc: float) -> go.Figure:
    """Render ROC curve with AUC."""
    fig = go.Figure()

    # ROC curve
    fig.add_trace(go.Scatter(
        x=fpr,
        y=tpr,
        mode="lines",
        name=f"ROC Curve (AUC = {auc:.3f})",
        line=dict(color=get_theme().ACCENT, width=2),
        fill="tozeroy",
        fillcolor=f"rgba(59, 130, 246, 0.1)",
    ))

    # Diagonal reference
    fig.add_trace(go.Scatter(
        x=[0, 1],
        y=[0, 1],
        mode="lines",
        name="Random Classifier",
        line=dict(color=get_theme().TEXT_MUTED, width=1, dash="dash"),
    ))

    fig.update_layout(
        template=_get_dark_template(),
        title="ROC Curve",
        xaxis_title="False Positive Rate",
        yaxis_title="True Positive Rate",
        xaxis=dict(range=[0, 1], constrain="domain"),
        yaxis=dict(range=[0, 1], constrain="domain", scaleanchor="x", scaleratio=1),
        height=350,
        margin=dict(l=50, r=30, t=50, b=50),
    )

    return fig


def agent_agreement_chart(agreement: dict[str, float]) -> go.Figure:
    """Render horizontal bar chart of per-agent agreement."""
    if not agreement:
        return None

    df = pd.DataFrame({
        "Agent": list(agreement.keys()),
        "Agreement": list(agreement.values()),
    }).sort_values("Agreement", ascending=True)

    fig = go.Figure(go.Bar(
        x=df["Agreement"],
        y=df["Agent"],
        orientation="h",
        marker_color=get_theme().ACCENT,
        text=[f"{v:.1%}" for v in df["Agreement"]],
        textposition="outside",
        textfont=dict(color=get_theme().TEXT_PRIMARY, size=11),
    ))

    fig.update_layout(
        template=_get_dark_template(),
        title="Per-Agent Agreement with Final Verdict",
        xaxis_title="Agreement Rate",
        yaxis_title="",
        xaxis=dict(range=[0, 1.1], tickformat=".0%"),
        height=max(200, len(df) * 40 + 80),
        margin=dict(l=120, r=50, t=50, b=50),
    )

    return fig


def contamination_distribution(verdicts: list, threshold: float = 0.5) -> go.Figure:
    """Render histogram of contamination probabilities."""
    probs = [v.probability for v in verdicts if v.probability is not None]
    if not probs:
        return None

    fig = go.Figure()

    fig.add_trace(go.Histogram(
        x=probs,
        nbinsx=20,
        marker_color=get_theme().ACCENT,
        opacity=0.7,
        name="Probability Distribution",
    ))

    # Threshold line
    fig.add_vline(
        x=threshold,
        line_dash="dash",
        line_color=get_theme().WARNING,
        annotation_text=f"Threshold ({threshold:.2f})",
        annotation_position="top",
    )

    fig.update_layout(
        template=_get_dark_template(),
        title="Contamination Probability Distribution",
        xaxis_title="Aggregate Probability",
        yaxis_title="Count",
        height=300,
        margin=dict(l=50, r=30, t=50, b=50),
        showlegend=False,
    )

    return fig


def signal_pie_chart(verdicts: list) -> go.Figure:
    """Render pie chart of contamination signals."""
    signals = [v.signal for v in verdicts]
    counts = pd.Series(signals).value_counts()

    colors = {
        "contaminated": get_theme().SIGNAL_CONTAMINATED,
        "clean": get_theme().SIGNAL_CLEAN,
        "inconclusive": get_theme().SIGNAL_INCONCLUSIVE,
    }

    fig = go.Figure(go.Pie(
        labels=counts.index,
        values=counts.values,
        hole=0.5,
        marker=dict(
            colors=[colors.get(s, get_theme().TEXT_MUTED) for s in counts.index],
            line=dict(color=get_theme().SURFACE, width=2),
        ),
        textinfo="label+percent",
        textfont=dict(color=get_theme().TEXT_PRIMARY, size=12),
    ))

    fig.update_layout(
        template=_get_dark_template(),
        title="Verdict Distribution",
        height=300,
        margin=dict(l=30, r=30, t=50, b=30),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
    )

    return fig


def metric_trend_chart(
    labels: list[str],
    values: list[float],
    title: str = "Trend",
    y_label: str = "Value",
    color: str | None = None,
) -> go.Figure:
    """Render line chart for metric trends."""
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=labels,
        y=values,
        mode="lines+markers",
        line=dict(color=color or get_theme().ACCENT, width=3),
        marker=dict(size=8, color=color or get_theme().ACCENT),
        fill="tozeroy",
        fillcolor=f"rgba(59, 130, 246, 0.1)",
    ))

    fig.update_layout(
        template=_get_dark_template(),
        title=title,
        xaxis_title="",
        yaxis_title=y_label,
        height=300,
        margin=dict(l=50, r=30, t=50, b=50),
        showlegend=False,
    )

    return fig


def heatmap_chart(
    z: list[list[float]],
    x_labels: list[str],
    y_labels: list[str],
    title: str = "Heatmap",
    colorscale: str = "Blues",
) -> go.Figure:
    """Render heatmap for comparison matrices."""
    fig = go.Figure(go.Heatmap(
        z=z,
        x=x_labels,
        y=y_labels,
        colorscale=colorscale,
        showscale=True,
        colorbar=dict(
            thickness=10,
            len=0.7,
            tickfont=dict(color=get_theme().TEXT_SECONDARY),
        ),
        hoverongaps=False,
    ))

    fig.update_layout(
        template=_get_dark_template(),
        title=title,
        height=max(300, len(y_labels) * 30 + 100),
        margin=dict(l=100, r=50, t=50, b=50),
    )

    return fig


def render_chart(fig: go.Figure, key: str | None = None) -> None:
    """Render a Plotly chart with theme."""
    if fig is None:
        st.info("No data to display")
        return
    st.plotly_chart(fig, use_container_width=True, key=key)


__all__ = [
    "roc_curve",
    "agent_agreement_chart",
    "contamination_distribution",
    "signal_pie_chart",
    "metric_trend_chart",
    "heatmap_chart",
    "render_chart",
]