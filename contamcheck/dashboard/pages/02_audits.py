"""Audits Page — Configure & Run Contamination Audits."""

from __future__ import annotations

import streamlit as st
import pandas as pd
import json

from contamcheck.data import list_benchmarks, load_benchmark, load_benchmark_json, load_corpus, load_validation_set
from contamcheck.graph.pipeline import AuditPipeline
from contamcheck.models.benchmark import Benchmark
from contamcheck.utils.serialization import from_json, to_json

from contamcheck.dashboard.components import (
    page_hero,
    section_header,
    divider,
    config_form,
    profile_manager,
    render_progress_panel,
    render_audit_controls,
    render_verdict_table,
    render_evidence_detail,
    render_agent_breakdown,
    signal_badge,
    empty_state,
    signal_pie_chart,
    contamination_distribution,
    render_chart,
)
from contamcheck.dashboard.state import get_session_state
from contamcheck.dashboard.config_store import get_config_store


def render() -> None:
    """Render the audits page."""
    ss = get_session_state()
    store = get_config_store()

    page_hero(
        "Audit Lab",
        "Configure and run contamination audits. Select a benchmark, choose your model backend, and analyze results.",
    )

    # Quick status bar
    _render_audit_status_bar(ss)

    st.markdown("---")

    # Main configuration in tabs for better organization
    tab_config, tab_benchmark, tab_execution = st.tabs([
        "⚙️ Configuration",
        "📋 Benchmark",
        "▶ Execution",
    ])

    with tab_config:
        _render_config_tab(ss, store)

    with tab_benchmark:
        _render_benchmark_tab(ss)

    with tab_execution:
        _render_execution_tab(ss)


def _render_audit_status_bar(ss) -> None:
    """Render a quick status bar showing audit readiness."""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        backend = ss.audit_config.backend if ss.audit_config else "not set"
        st.caption(f"**Backend:** {backend}")
    with col2:
        model = ss.audit_config.model_name if ss.audit_config else "not set"
        st.caption(f"**Model:** {model}")
    with col3:
        benchmark = ss.benchmark.name if ss.benchmark and ss.benchmark.examples else "not loaded"
        st.caption(f"**Benchmark:** {benchmark}")
    with col4:
        access = ss.audit_config.access_level if ss.audit_config else "not set"
        st.caption(f"**Access:** {access}")


def _render_config_tab(ss, store) -> None:
    """Render the configuration tab."""
    # Load profile if selected
    profile_name, loaded_config = profile_manager()
    if loaded_config:
        ss.audit_config = loaded_config

    # Configuration form
    section_header("Audit Configuration", "Configure backend, access level, and pipeline parameters")
    config = config_form(ss.audit_config)
    ss.audit_config = config


def _render_benchmark_tab(ss) -> None:
    """Render the benchmark selection tab."""
    section_header("Benchmark", "Select or upload a benchmark to audit")

    col1, col2 = st.columns([2, 1])
    with col1:
        source = st.radio("Source", ["Bundled", "Upload JSON"], horizontal=True, key="audit_bench_source")

    if source == "Bundled":
        bench_name = st.selectbox("Benchmark", list_benchmarks(), key="audit_bench_select")
        if st.button("Load Benchmark", type="secondary", use_container_width=True):
            benchmark = load_benchmark(bench_name)
            ss.benchmark = benchmark
            st.success(f"Loaded {len(benchmark.examples)} examples from {bench_name}")
    else:
        uploaded = st.file_uploader("Benchmark JSON", type=["json"], key="audit_bench_upload")
        if uploaded:
            benchmark = from_json(Benchmark, uploaded.getvalue().decode("utf-8"))
            ss.benchmark = benchmark
            st.success(f"Loaded {len(benchmark.examples)} examples from upload")

    # Show benchmark preview
    if ss.benchmark and ss.benchmark.examples:
        with st.expander(f"Benchmark Preview: {ss.benchmark.name} ({len(ss.benchmark.examples)} examples)", expanded=True):
            df = pd.DataFrame([{
                "id": e.id,
                "question": e.question[:80] + ("..." if len(e.question) > 80 else ""),
                "category": e.category,
                "options": len(e.options),
                "correct": e.correct,
            } for e in ss.benchmark.examples])
            st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No benchmark loaded. Select a bundled benchmark or upload a JSON file.")


def _render_execution_tab(ss) -> None:
    """Render the audit execution tab."""
    section_header("Execution", "Run the contamination audit pipeline")

    # Check readiness
    has_benchmark = ss.benchmark and ss.benchmark.examples
    has_config = ss.audit_config is not None
    ready = has_benchmark and has_config

    if not ready:
        st.warning("**Audit not ready** — complete the following:")
        if not has_config:
            st.caption("• Configure audit settings in the **Configuration** tab")
        if not has_benchmark:
            st.caption("• Load a benchmark in the **Benchmark** tab")

    render_audit_controls(
        on_start=_start_audit,
        on_cancel=_cancel_audit,
        disabled=not ready,
    )

    if ss.audit_running:
        st.markdown("---")
        render_progress_panel()

    st.markdown("---")

    # Results
    if ss.report:
        report = ss.report

        # Summary metrics
        section_header("Results Summary")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Examples", report.total_examples)
        c2.metric("Flagged", report.flagged_count, delta=f"{report.summary.contamination_rate:.1%}")
        c3.metric("Contested", report.summary.contested_count)
        c4.metric("Mean Z", f"{report.summary.aggregate_z_mean:.3f}")

        # Charts
        col1, col2 = st.columns(2)
        with col1:
            fig = signal_pie_chart(report.verdicts)
            render_chart(fig)
        with col2:
            fig = contamination_distribution(report.verdicts)
            render_chart(fig)

        # Verdicts table with selection
        section_header("Verdicts", "Click a row to inspect evidence")
        selected_id = render_verdict_table(report, key="audit_verdict_table")

        # Evidence detail for selected
        if selected_id:
            divider()
            section_header(f"Evidence: {selected_id}")
            verdict = report.verdict_by_id(selected_id)
            if verdict:
                render_evidence_detail(verdict)

        # Agent breakdown
        divider()
        section_header("Per-Agent Agreement")
        render_agent_breakdown(report)

        # Download
        divider()
        st.download_button(
            "📥 Download Report (JSON)",
            data=json.dumps(to_json(report), indent=2),
            file_name=f"contamcheck_report_{report.benchmark_name}.json",
            mime="application/json",
            use_container_width=True,
        )
    else:
        empty_state(
            "No Results Yet",
            "Configure your audit, load a benchmark, and click **Start Audit** to run the pipeline.",
        )


def _start_audit() -> None:
    """Start the audit pipeline."""
    ss = get_session_state()

    if not ss.benchmark or not ss.benchmark.examples:
        st.error("Please select a benchmark first")
        return

    if not ss.audit_config:
        st.error("Please configure the audit first")
        return

    # Clear previous state
    ss.clear_audit_state()
    ss.audit_running = True

    # We'll run the audit in a callback - but Streamlit doesn't support async well
    # So we'll use a simple approach: set a flag and run on next rerun
    ss.audit_pending = True
    st.rerun()


def _cancel_audit() -> None:
    """Cancel the running audit."""
    ss = get_session_state()
    ss.audit_running = False
    st.rerun()


# Check for pending audit execution
ss = get_session_state()
if getattr(ss, "audit_pending", False):
    ss.audit_pending = False
    _execute_audit()


def _execute_audit() -> None:
    """Execute the audit pipeline."""
    ss = get_session_state()

    import time
    from datetime import datetime
    started_at = datetime.now().isoformat()
    start_time = time.time()

    try:
        # Load resources
        corpus = load_corpus()
        validation = load_validation_set()

        # Build backend
        from contamcheck.cli.audit import _build_backend
        backend = _build_backend(
            ss.audit_config.backend,
            ss.audit_config.model_name,
            ss.audit_config.seed,
            corpus,
            ss.benchmark,
            ss.audit_config.simulator_memorize,
        )

        # Create pipeline
        pipe = AuditPipeline(
            backend=backend,
            config=ss.audit_config,
            corpus=corpus,
            validation=validation,
        )

        # Run with streaming
        events = list(pipe.run_stream(ss.benchmark))
        for i, event in enumerate(events):
            for node_name, state in event.items():
                ss.audit_current_node = node_name
                ss.add_audit_event({
                    "node": node_name,
                    "status": "completed",
                    "timestamp": __import__("time").strftime("%H:%M:%S"),
                })
                ss.audit_progress = (i + 1) / max(len(events), 1)

        # Get final report
        final = events[-1] if events else {}
        for node_name, state in final.items():
            if node_name == "report" and state:
                ss.report = state.get("report")
                break

        ss.audit_running = False
        ss.audit_current_node = None

        completed_at = datetime.now().isoformat()
        duration = time.time() - start_time

        if ss.report:
            # Persist successful audit run
            try:
                from contamcheck.persistence import get_experiment_store
                store = get_experiment_store()
                store.save_audit_run(
                    audit_config=ss.audit_config,
                    report=ss.report,
                    provider=ss.audit_config.backend,
                    model=ss.audit_config.model_name,
                    started_at=started_at,
                    completed_at=completed_at,
                    error=None,
                )
            except Exception as persist_err:
                st.warning(f"Audit completed but failed to persist: {persist_err}")
            
            st.success(f"Audit complete — {ss.report.flagged_count}/{ss.report.total_examples} flagged ({duration:.1f}s).")
        else:
            st.error("The workflow finished without producing a report.")

    except Exception as e:
        ss.audit_running = False
        ss.audit_current_node = None
        
        completed_at = datetime.now().isoformat()
        
        # Persist failed audit run
        try:
            from contamcheck.persistence import get_experiment_store
            store = get_experiment_store()
            store.save_audit_run(
                audit_config=ss.audit_config,
                report=None,
                provider=ss.audit_config.backend,
                model=ss.audit_config.model_name,
                started_at=started_at,
                completed_at=completed_at,
                error=str(e),
            )
        except Exception:
            pass  # Don't mask the original error
        
        st.error(f"Audit failed: {e}")
        import traceback
        st.code(traceback.format_exc())

    st.rerun()


if __name__ == "__main__":
    render()