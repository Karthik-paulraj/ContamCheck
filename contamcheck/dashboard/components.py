"""Shared Streamlit renderers for the ContamCheck dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from contamcheck.models.report import ContaminationReport
from contamcheck.models.verdict import Verdict

_SIGNAL_EMOJI = {"contaminated": ":red[● contaminated]", "clean": ":green[● clean]", "inconclusive": ":orange[● inconclusive]"}


def verdicts_dataframe(report: ContaminationReport) -> pd.DataFrame:
    """Verdicts -> flat table for st.dataframe."""
    rows = []
    for v in report.verdicts:
        lo, hi = v.confidence_interval
        rows.append({
            "id": v.example_id,
            "signal": v.signal,
            "probability": round(v.probability, 3),
            "CI lower": round(lo, 3),
            "CI upper": round(hi, 3),
            "supporting": ", ".join(v.supporting_agents) or "-",
            "dissenting": ", ".join(v.dissenting_agents) or "-",
            "rounds": v.refinement_rounds,
        })
    return pd.DataFrame(rows)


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
    label = _SIGNAL_EMOJI.get(v.signal, v.signal)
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
