"""Evaluation Page — Framework Evaluation Against Synthetic Contamination."""

from __future__ import __annotations__

import streamlit as st
import pandas as pd

from contamcheck.eval.harness import EvaluationHarness, summarize
from contamcheck.dashboard.components import (
    page_hero,
    section_header,
    divider,
    render_chart,
    roc_curve,
    metric_grid,
    loading_state,
    card,
)
from contamcheck.dashboard.state import get_session_state


def render() -> None:
    """Render the evaluation page."""
    ss = get_session_state()

    page_hero(
        "Evaluation",
        "Score the framework against synthetic injected contamination. Measures internal consistency, not real-world contamination.",
    )

    section_header("Evaluation Mode")
    mode = st.radio("Mode", ["Single Run", "Sweep"], horizontal=True, key="eval_mode")

    harness = EvaluationHarness()

    if mode == "Single Run":
        _render_single_run(harness)
    else:
        _render_sweep(harness)


def _render_single_run(harness: EvaluationHarness) -> None:
    """Render single run evaluation."""
    col1, col2, col3 = st.columns(3)
    with col1:
        n = st.number_input("Examples", value=20, min_value=5, step=5, key="eval_n")
    with col2:
        frac = st.slider("Contamination Fraction", 0.0, 1.0, 0.3, 0.05, key="eval_frac")
    with col3:
        access = st.selectbox("Access Level", ["white", "gray", "black"], index=0, key="eval_access")

    if st.button("Run Evaluation", type="primary", use_container_width=True):
        with st.spinner("Running evaluation..."):
            m = harness.run(
                n_examples=int(n),
                contamination=frac,
                seed=42,
                access_level=access,
            )

        # Metrics
        section_header("Results")
        metrics = [
            {"label": "Precision", "value": f"{m.precision:.3f}"},
            {"label": "Recall", "value": f"{m.recall:.3f}"},
            {"label": "FDR", "value": f"{m.fdr:.3f}"},
            {"label": "AUC-ROC", "value": f"{m.roc_auc:.3f}"},
        ]
        metric_grid(metrics)

        st.caption(summarize(m))

        # ROC Chart
        fig = roc_curve(
            [p[0] for p in m.roc_points],
            [p[1] for p in m.roc_points],
            m.roc_auc,
        )
        render_chart(fig)


def _render_sweep(harness: EvaluationHarness) -> None:
    """Render sweep evaluation."""
    col1, col2 = st.columns(2)
    with col1:
        n = st.number_input("Examples", value=20, min_value=5, step=5, key="eval_sweep_n")
    with col2:
        fracs = st.text_input("Fractions (comma-separated)", value="0.1,0.3,0.5", key="eval_sweep_fracs")

    seeds = st.text_input("Seeds (comma-separated)", value="1,2,3", key="eval_sweep_seeds")

    if st.button("Run Sweep", type="primary", use_container_width=True):
        try:
            fvals = tuple(float(x) for x in fracs.split(",") if x.strip())
            svals = tuple(int(x) for x in seeds.split(",") if x.strip())
        except ValueError:
            st.error("Fractions and seeds must be comma-separated numbers.")
            return

        with st.spinner(f"Running sweep: {len(fvals)} fractions × {len(svals)} seeds..."):
            df = harness.run_sweep(fractions=fvals, seeds=svals, n_examples=int(n))

        # Summary metrics
        section_header("Sweep Results")
        c1, c2 = st.columns(2)
        c1.metric("Avg AUC-ROC", f"{df['roc_auc'].mean():.3f}")
        c2.metric("Avg Recall", f"{df['recall'].mean():.3f}")

        # Results table
        st.dataframe(df.round(3), use_container_width=True, hide_index=True)

        # Chart
        st.caption(f"Over {len(df)} runs")


if __name__ == "__main__":
    render()