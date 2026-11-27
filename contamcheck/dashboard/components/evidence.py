"""ContamCheck UI Components — Evidence Display.

Components for rendering evidence trails and agent scores.
"""

from __future__ import annotations

import streamlit as st
import pandas as pd

from contamcheck.models.report import ContaminationReport
from contamcheck.models.verdict import Verdict
from contamcheck.models.evidence import Evidence


def verdict_table(report: ContaminationReport) -> pd.DataFrame:
    """Convert report verdicts to a styled DataFrame."""
    rows = []
    for v in report.verdicts:
        lo, hi = v.confidence_interval
        rows.append({
            "id": v.example_id,
            "signal": v.signal,
            "probability": round(v.probability, 3),
            "CI lower": round(lo, 3),
            "CI upper": round(hi, 3),
            "supporting": ", ".join(v.supporting_agents) or "—",
            "dissenting": ", ".join(v.dissenting_agents) or "—",
            "rounds": v.refinement_rounds,
        })
    df = pd.DataFrame(rows)
    return df


def render_verdict_table(report: ContaminationReport, key: str = "verdict_table") -> str | None:
    """Render interactive verdict table and return selected example ID."""
    df = verdict_table(report)

    # Configure column display
    column_config = {
        "id": st.column_config.TextColumn("ID", width="small"),
        "signal": st.column_config.TextColumn("Signal", width="small"),
        "probability": st.column_config.NumberColumn("Probability", format="%.3f", width="small"),
        "CI lower": st.column_config.NumberColumn("CI Lower", format="%.3f", width="small"),
        "CI upper": st.column_config.NumberColumn("CI Upper", format="%.3f", width="small"),
        "supporting": st.column_config.TextColumn("Supporting", width="medium"),
        "dissenting": st.column_config.TextColumn("Dissenting", width="medium"),
        "rounds": st.column_config.NumberColumn("Rounds", width="small"),
    }

    # Render with selection
    event = st.dataframe(
        df,
        column_config=column_config,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=key,
    )

    # Return selected row's example_id
    if event.selection.rows:
        selected_idx = event.selection.rows[0]
        return df.iloc[selected_idx]["id"]
    return None


def render_evidence_detail(verdict: Verdict) -> None:
    """Render detailed evidence trail for a verdict."""
    from contamcheck.dashboard.components.core import signal_badge, divider

    # Verdict header
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown(f"**{verdict.example_id}**")
    with col2:
        signal_badge(verdict.signal)
    with col3:
        st.caption(f"Probability: {verdict.probability:.3f}")

    # Consensus info
    lo, hi = verdict.confidence_interval
    st.caption(f"Consensus: {verdict.consensus} · Rounds: {verdict.refinement_rounds} · CI: [{lo:.3f}, {hi:.3f}]")

    if verdict.supporting_agents:
        st.caption(f"⬆ Supporting: {', '.join(verdict.supporting_agents)}")
    if verdict.dissenting_agents:
        st.caption(f"⬇ Dissenting: {', '.join(verdict.dissenting_agents)}")

    if not verdict.evidence_trail:
        st.info("No evidence recorded.")
        return

    # Evidence cards
    for ev in verdict.evidence_trail:
        render_evidence_card(ev)
        divider()


def render_evidence_card(ev: Evidence) -> None:
    """Render a single evidence card."""
    signal_class = ""
    if "contaminated" in ev.description.lower():
        signal_class = "cc-evidence-card__signal--contaminated"
    elif "clean" in ev.description.lower():
        signal_class = "cc-evidence-card__signal--clean"
    elif "inconclusive" in ev.description.lower():
        signal_class = "cc-evidence-card__signal--inconclusive"

    degraded_badge = ""
    if ev.degraded:
        degraded_badge = '<span class="cc-badge cc-badge--warning">degraded</span>'

    artifact_html = ""
    if ev.artifact_ref:
        artifact_html = f'<div class="cc-evidence-card__artifact">📄 {ev.artifact_ref}</div>'

    detail_html = ""
    if ev.detail:
        detail_html = f'<div class="cc-evidence-card__detail">{ev.detail}</div>'

    st.markdown(f"""
    <div class="cc-evidence-card">
        <div class="cc-evidence-card__header">
            <span class="cc-evidence-card__agent">{ev.agent}</span>
            <span class="cc-evidence-card__signal {signal_class}">{ev.description[:80]}{'...' if len(ev.description) > 80 else ''}</span>
            {degraded_badge}
        </div>
        <div class="cc-evidence-card__description">{ev.description}</div>
        {detail_html}
        {artifact_html}
    </div>
    """, unsafe_allow_html=True)


def render_agent_breakdown(report: ContaminationReport) -> None:
    """Render per-agent agreement breakdown."""
    agreement = report.summary.per_agent_agreement
    if not agreement:
        st.info("No per-agent agreement data available.")
        return

    # Create bar chart data
    chart_data = pd.DataFrame({
        "Agent": list(agreement.keys()),
        "Agreement": list(agreement.values()),
    }).sort_values("Agreement", ascending=True)

    # Render horizontal bar chart using streamlit
    st.bar_chart(chart_data.set_index("Agent"), use_container_width=True)

    # Also show as cards
    cols = st.columns(min(4, len(agreement)))
    for i, (agent, score) in enumerate(sorted(agreement.items(), key=lambda x: -x[1])):
        with cols[i % 4]:
            st.metric(
                label=agent,
                value=f"{score:.1%}",
                delta=None,
            )


def render_evidence_search(
    report: ContaminationReport,
    search_query: str = "",
    agent_filter: str | None = None,
) -> list[Evidence]:
    """Filter and return evidence matching criteria."""
    results = []
    for v in report.verdicts:
        for ev in v.evidence_trail:
            if search_query and search_query.lower() not in ev.description.lower():
                continue
            if agent_filter and ev.agent != agent_filter:
                continue
            results.append(ev)
    return results


# Backward compatibility alias
verdicts_dataframe = verdict_table


def render_report_header(report: ContaminationReport) -> None:
    """Metric cards summarizing an audit report."""
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Examples", report.total_examples)
    col2.metric("Flagged", report.flagged_count,
                delta=f"{report.summary.contamination_rate:.1%}")
    col3.metric("Contested", report.summary.contested_count)
    col4.metric("Mean aggregate z", f"{report.summary.aggregate_z_mean:.3f}")
    st.caption(
        f"Model **{report.model_name}** ({report.backend}) — benchmark "
        f"**{report.benchmark_name}** — generated {report.generated_at[:19]}"
    )


def render_verdict_detail(v: Verdict) -> None:
    """One example's expander with its evidence trail."""
    from contamcheck.dashboard.components.core import signal_badge, divider

    label = v.signal
    with st.expander(f"`{v.example_id}` — {label} — prob {v.probability:.3f}"):
        lo, hi = v.confidence_interval
        st.markdown(f"**Consensus:** {v.consensus} · **refinement rounds:** "
                    f"{v.refinement_rounds} · **CI:** [{lo:.3f}, {hi:.3f}]")
        if v.supporting_agents:
            st.markdown("**Flagging:** " + ", ".join(v.supporting_agents))
        if v.dissenting_agents:
            st.markdown("**Dissenting:** " + ", ".join(v.dissenting_agents))
        if not v.evidence_trail:
            st.write("_No evidence recorded._")
            return
        for ev in v.evidence_trail:
            st.markdown(
                f"- **[{ev.agent}]** {ev.description}"
                + (f" — `{ev.artifact_ref}`" if ev.artifact_ref else "")
                + (" — _degraded signal_" if ev.degraded else "")
            )
            if ev.detail:
                with st.container():
                    st.code(str(ev.detail), language=None)


__all__ = [
    "verdict_table",
    "verdicts_dataframe",
    "render_verdict_table",
    "render_report_header",
    "render_verdict_detail",
    "render_evidence_detail",
    "render_evidence_card",
    "render_agent_breakdown",
    "render_evidence_search",
]