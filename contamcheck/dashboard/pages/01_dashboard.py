"""Dashboard Page — Overview & Quick Stats."""

from __future__ import annotations

import streamlit as st

from contamcheck.dashboard.components import (
    page_hero,
    metric_grid,
    section_header,
    signal_pie_chart,
    contamination_distribution,
    render_chart,
    empty_state,
)
from contamcheck.dashboard.state import get_session_state


def render() -> None:
    """Render the dashboard overview page."""
    ss = get_session_state()
    report = ss.report

    # Hero section
    page_hero(
        "ContamCheck",
        "LLM Contamination Research Workbench — Analyze model behavior, investigate evidence, measure contamination risk.",
    )

    # Quick stats
    if report:
        metrics = [
            {"label": "Questions", "value": report.total_examples},
            {"label": "Flagged", "value": report.flagged_count, "delta": f"{report.summary.contamination_rate:.1%} rate"},
            {"label": "Confidence", "value": f"{report.summary.aggregate_z_mean:.2f}", "description": "Mean aggregate z-score"},
            {"label": "Audits", "value": "1", "description": "Current session"},
        ]
        metric_grid(metrics)

        st.markdown("---")

        # Charts row
        col1, col2 = st.columns(2)
        with col1:
            section_header("Verdict Distribution")
            fig = signal_pie_chart(report.verdicts)
            render_chart(fig)

        with col2:
            section_header("Probability Distribution")
            fig = contamination_distribution(report.verdicts)
            render_chart(fig)

        # Recent activity
        section_header("Recent Verdicts", "Top flagged examples")
        flagged = [v for v in report.verdicts if v.is_contaminated]
        if flagged:
            for v in sorted(flagged, key=lambda x: -x.probability)[:5]:
                with st.container():
                    c1, c2, c3 = st.columns([2, 1, 1])
                    c1.markdown(f"**{v.example_id}**")
                    c2.metric("Probability", f"{v.probability:.3f}")
                    c3.metric("CI", f"[{v.confidence_interval[0]:.2f}, {v.confidence_interval[1]:.2f}]")
        else:
            st.info("No contaminated examples found in current report.")
    else:
        # Empty state
        empty_state(
            "No Audit Data Yet",
            "Run your first contamination audit to see metrics and distributions here.",
            action_label="Start New Audit",
            action_callback=lambda: ss.__setattr__("active_page", "audits"),
        )


if __name__ == "__main__":
    render()