"""Benchmarks Page — Benchmark Management."""

from __future__ import annotations

import streamlit as st
import pandas as pd

from contamcheck.data import list_benchmarks, load_benchmark, load_benchmark_json
from contamcheck.models.benchmark import Benchmark
from contamcheck.utils.serialization import from_json

from contamcheck.dashboard.components import (
    page_hero,
    section_header,
    divider,
    empty_state,
    card,
)
from contamcheck.dashboard.state import get_session_state


def render() -> None:
    """Render the benchmarks page."""
    ss = get_session_state()

    page_hero(
        "Benchmarks",
        "Manage benchmark datasets for contamination auditing. Load bundled or custom benchmarks.",
    )

    section_header("Available Benchmarks")

    # Bundled benchmarks
    bundled = list_benchmarks()
    if bundled:
        st.markdown("**Bundled Benchmarks**")
        for name in bundled:
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.markdown(f"**{name}**")
                with col2:
                    if st.button("Load", key=f"load_{name}", use_container_width=True):
                        benchmark = load_benchmark(name)
                        ss.benchmark = benchmark
                        st.success(f"Loaded {len(benchmark.examples)} examples")
                        st.rerun()
                with col3:
                    if st.button("Preview", key=f"preview_{name}", use_container_width=True):
                        _show_preview(name)
            divider()

    # Upload custom benchmark
    section_header("Upload Custom Benchmark")
    uploaded = st.file_uploader("Benchmark JSON", type=["json"], key="bench_upload")

    if uploaded:
        try:
            benchmark = from_json(Benchmark, uploaded.getvalue().decode("utf-8"))
            st.success(f"Loaded {len(benchmark.examples)} examples from {benchmark.name}")
            if st.button("Use This Benchmark", type="primary"):
                ss.benchmark = benchmark
                st.rerun()

            with st.expander("Preview"):
                _show_benchmark_df(benchmark)
        except Exception as e:
            st.error(f"Failed to parse benchmark: {e}")

    # Current benchmark
    if ss.benchmark and ss.benchmark.examples:
        divider()
        section_header(f"Current: {ss.benchmark.name}")
        _show_benchmark_df(ss.benchmark)


def _show_preview(name: str) -> None:
    """Show benchmark preview in a dialog/expander."""
    benchmark = load_benchmark(name)
    _show_benchmark_df(benchmark)


def _show_benchmark_df(benchmark: Benchmark) -> None:
    """Display benchmark as a dataframe."""
    df = pd.DataFrame([{
        "id": e.id,
        "question": e.question[:100] + ("..." if len(e.question) > 100 else ""),
        "category": e.category,
        "options": len(e.options),
        "correct": e.correct or "—",
        "contaminated": "✓" if e.contaminated_ground_truth else "—",
    } for e in benchmark.examples])

    st.dataframe(df, use_container_width=True, hide_index=True)

    st.caption(f"Total: {len(benchmark.examples)} examples | Categories: {len(set(e.category for e in benchmark.examples))}")


if __name__ == "__main__":
    render()