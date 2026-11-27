"""Evidence Page — Deep Dive into Contamination Evidence."""

from __future__ import annotations

import streamlit as st

from contamcheck.dashboard.components import (
    page_hero,
    section_header,
    divider,
    empty_state,
    render_evidence_detail,
    render_evidence_search,
    signal_badge,
)
from contamcheck.dashboard.state import get_session_state


def render() -> None:
    """Render the evidence exploration page."""
    ss = get_session_state()
    report = ss.report

    page_hero(
        "Evidence Explorer",
        "Investigate contamination evidence across agents, examples, and corpus artifacts.",
    )

    if not report:
        empty_state(
            "No Evidence to Explore",
            "Complete an audit run to generate evidence trails for investigation.",
            action_label="Run Audit",
            action_callback=lambda: setattr(ss, "active_page", "audits"),
        )
        return

    # Search/filter controls
    section_header("Search & Filter")
    col1, col2, col3 = st.columns(3)
    with col1:
        search_query = st.text_input("Search Evidence", placeholder="Keywords, phrases...", key="evidence_search")
    with col2:
        agent_options = ["All"] + sorted(set(ev.agent for v in report.verdicts for ev in v.evidence_trail))
        agent_filter = st.selectbox("Agent", agent_options, key="evidence_agent_filter")
    with col3:
        signal_filter = st.selectbox("Signal", ["All", "contaminated", "clean", "inconclusive"], key="evidence_signal_filter")

    divider()

    # Filter and display
    agent_f = None if agent_filter == "All" else agent_filter
    signal_f = None if signal_filter == "All" else signal_filter

    evidence_list = render_evidence_search(report, search_query, agent_f)

    if signal_f:
        evidence_list = [ev for ev in evidence_list
                         if any(v for v in report.verdicts if v.signal == signal_f and ev in v.evidence_trail)]

    if not evidence_list:
        st.info("No evidence matches your filters.")
        return

    st.caption(f"Showing {len(evidence_list)} evidence items")

    # Group by example
    from collections import defaultdict
    by_example = defaultdict(list)
    for ev in evidence_list:
        for v in report.verdicts:
            if ev in v.evidence_trail:
                by_example[v.example_id].append((ev, v.signal))
                break

    for example_id, items in sorted(by_example.items()):
        with st.expander(f"{example_id} ({len(items)} evidence items)"):
            # Find verdict for signal
            verdict = report.verdict_by_id(example_id)
            if verdict:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**{example_id}**")
                with col2:
                    signal_badge(verdict.signal)

            for ev, _ in items:
                st.markdown(f"**[{ev.agent}]** {ev.description}")
                if ev.artifact_ref:
                    st.caption(f"📄 {ev.artifact_ref}")
                if ev.degraded:
                    st.caption("⚠ Degraded signal")
                if ev.detail:
                    with st.expander("Details"):
                        st.json(ev.detail)
                divider()


if __name__ == "__main__":
    render()