"""ContamCheck UI Components — Audit Progress.

Components for streaming audit progress display.
"""

from __future__ import annotations

import streamlit as st
import time

from contamcheck.dashboard.state import get_session_state
from contamcheck.dashboard.components.core import section_header, loading_state, status_badge, divider


NODE_DISPLAY_NAMES = {
    "validate": "Validate Input",
    "membership": "Membership Inference",
    "perturbation": "Perturbation Analysis",
    "provenance": "Provenance Search",
    "verifier": "Statistical Verification",
    "fdr": "FDR Control",
    "verdict": "Consensus Verdict",
    "evaluator_optimizer": "Refinement Loop",
    "report": "Report Generation",
}

NODE_DESCRIPTIONS = {
    "validate": "Validating benchmark schema and loading resources",
    "membership": "Running n-gram, perplexity, MIA, and Min-K agents",
    "perturbation": "Measuring accuracy degradation under perturbations",
    "provenance": "Searching corpus for lexical and semantic matches",
    "verifier": "Building validation null and aggregating signals",
    "fdr": "Applying Benjamini-Hochberg correction",
    "verdict": "Computing weighted consensus verdicts",
    "evaluator_optimizer": "Refining contested examples with stricter signals",
    "report": "Assembling final contamination report",
}


def render_progress_panel() -> None:
    """Render the audit progress panel with live updates."""
    ss = get_session_state()

    if not ss.audit_running:
        return

    st.markdown("---")
    section_header("Audit Execution", "Live node progress")

    # Overall progress
    progress_value = ss.audit_progress
    st.progress(progress_value)

    # Current node
    current_node = ss.audit_current_node
    if current_node:
        display_name = NODE_DISPLAY_NAMES.get(current_node, current_node)
        description = NODE_DESCRIPTIONS.get(current_node, "")

        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"**{display_name}**")
            st.caption(description)
        with col2:
            status_badge("running", "running")

    # Node history
    events = ss.audit_events
    if events:
        with st.expander("Execution History", expanded=False):
            for event in events:
                node = event.get("node", "unknown")
                status = event.get("status", "completed")
                timestamp = event.get("timestamp", "")
                display = NODE_DISPLAY_NAMES.get(node, node)

                badge_variant = "success" if status == "completed" else "running"
                status_badge(display, badge_variant)
                st.caption(timestamp)
                divider()


def render_audit_controls(
    on_start: callable | None = None,
    on_cancel: callable | None = None,
    disabled: bool = False,
) -> None:
    """Render audit start/cancel controls."""
    ss = get_session_state()

    if ss.audit_running:
        col1, col2 = st.columns(2)
        with col1:
            st.button(
                "⏸ Audit Running...",
                disabled=True,
                use_container_width=True,
            )
        with col2:
            if st.button("Cancel", type="secondary", use_container_width=True, on_click=on_cancel):
                pass
    else:
        if st.button(
            "▶ Start Audit",
            type="primary",
            use_container_width=True,
            disabled=disabled,
            on_click=on_start,
        ):
            pass


def simulate_audit_progress(
    nodes: list[str],
    duration_per_node: float = 0.5,
) -> None:
    """Simulate audit progress for demo purposes."""
    ss = get_session_state()

    ss.audit_running = True
    ss.audit_progress = 0.0
    ss.clear_audit_events()

    total = len(nodes)
    for i, node in enumerate(nodes):
        if not ss.audit_running:
            break

        ss.audit_current_node = node
        ss.add_audit_event({
            "node": node,
            "status": "running",
            "timestamp": time.strftime("%H:%M:%S"),
        })

        # Simulate work
        start = time.time()
        while time.time() - start < duration_per_node:
            if not ss.audit_running:
                break
            time.sleep(0.1)

        ss.add_audit_event({
            "node": node,
            "status": "completed",
            "timestamp": time.strftime("%H:%M:%S"),
        })
        ss.audit_progress = (i + 1) / total

    ss.audit_running = False
    ss.audit_current_node = None
    ss.audit_progress = 1.0


__all__ = [
    "render_progress_panel",
    "render_audit_controls",
    "simulate_audit_progress",
    "NODE_DISPLAY_NAMES",
    "NODE_DESCRIPTIONS",
]