"""Model Lab persistence integration components."""

from __future__ import annotations

import streamlit as st
import json
from datetime import datetime
from typing import Optional

from contamcheck.dashboard.components import (
    section_header,
    divider,
    status_badge,
    card,
    empty_state,
)
from contamcheck.dashboard.state import get_session_state
from contamcheck.persistence import get_experiment_store


def render_history_sidebar() -> None:
    """Render history in the Model Lab sidebar."""
    store = get_experiment_store()
    
    with st.sidebar:
        st.markdown("---")
        st.markdown("**📜 Recent Interactions**")
        
        runs = get_recent_runs(limit=10)
        if not runs:
            st.caption("No history yet")
            return
        
        for run in runs:
            run_type_icon = {
                "model_interaction": "💬",
                "audit": "🔍",
                "evaluation": "📊",
            }.get(run.get("run_type", ""), "📝")
            
            provider = run.get("provider", "—")
            model = run.get("model", "—")
            created = run.get("created_at", "")
            
            # Format timestamp
            try:
                dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                time_str = dt.strftime("%H:%M")
                date_str = dt.strftime("%Y-%m-%d")
            except Exception:
                time_str = created[:5] if created else "?"
                date_str = ""
            
            label = f"{run_type_icon} {model}"
            if st.button(label, key=f"hist_{run['run_id']}", use_container_width=True):
                load_run(run["run_id"])
            
            st.caption(f"{provider} · {date_str} {time_str}")


def get_recent_runs(limit: int = 10) -> list[dict]:
    """Get recent runs for history display."""
    try:
        from contamcheck.persistence import get_experiment_store
        store = get_experiment_store()
        return store.list_runs(limit=limit)
    except Exception:
        return []


def load_run(run_id: str) -> None:
    """Load a run into the current session."""
    try:
        from contamcheck.persistence import get_experiment_store
        from contamcheck.dashboard.state import get_session_state
        
        store = get_experiment_store()
        ss = get_session_state()
        
        run = store.get_run_with_details(run_id)
        if not run:
            st.error("Run not found")
            return
        
        # Restore session state
        ss.selected_backend = run.get("provider", "simulator")
        ss.selected_model = run.get("model", "DemoModel")
        
        # Restore conversation if available
        if run.get("conversation"):
            conv = run["conversation"]
            ss.ps_conversation = conv.get("messages", [])
            ss.ps_system_prompt = conv.get("system_prompt", "You are a helpful AI assistant.")
        
        # Restore generation config
        config = parse_config_snapshot(run.get("config_snapshot", "{}"))
        if config.get("generation_config"):
            gen_config = config["generation_config"]
            ss.lmstudio_gen_config = gen_config
        
        # Restore response
        ss.ps_current_response = run.get("response", "")
        
        # Restore metadata
        metadata = parse_generation_metadata(run.get("response_metadata", "{}"))
        from contamcheck.dashboard.components.prompt_studio import GenerationMetadata
        ss.ps_metadata = GenerationMetadata(
            model=metadata.get("model", ""),
            provider=metadata.get("provider", ""),
            latency_ms=metadata.get("latency_ms", 0),
            first_token_ms=metadata.get("first_token_ms", 0),
            input_tokens=metadata.get("input_tokens"),
            output_tokens=metadata.get("output_tokens"),
            total_tokens=metadata.get("total_tokens"),
            tokens_per_second=metadata.get("tokens_per_second"),
            error=metadata.get("error"),
        )
        
        st.success(f"Loaded run from {run.get('created_at', '')[:19]}")
        st.rerun()
        
    except Exception as e:
        st.error(f"Failed to load run: {e}")


def render_run_actions(run: dict) -> None:
    """Render action buttons for a run."""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📄 View Details", key=f"view_{run['run_id']}", use_container_width=True):
            show_run_details(run)
    
    with col2:
        if st.button("📤 Export", key=f"export_{run['run_id']}", use_container_width=True):
            export_run(run)
    
    with col3:
        if st.button("🗑 Delete", key=f"delete_{run['run_id']}", use_container_width=True):
            if confirm_delete(run):
                delete_run(run["run_id"])


def show_run_details(run: dict) -> None:
    """Show detailed view of a run in a modal/expander."""
    with st.expander(f"Run Details: {run['run_id'][:8]}...", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Run ID:** `{run['run_id']}`")
            st.markdown(f"**Type:** {run.get('run_type', '—')}")
            st.markdown(f"**Status:** {run.get('status', '—')}")
            st.markdown(f"**Provider:** {run.get('provider', '—')}")
        with col2:
            st.markdown(f"**Model:** {run.get('model', '—')}")
            st.markdown(f"**Created:** {run.get('created_at', '—')[:19]}")
            st.markdown(f"**Completed:** {run.get('completed_at', '—')[:19] if run.get('completed_at') else '—'}")
        
        # Show config snapshot
        config = parse_config_snapshot(run.get("config_snapshot", "{}"))
        if config:
            with st.expander("Configuration Snapshot"):
                st.json(config)
        
        # Show response metadata
        metadata = parse_generation_metadata(run.get("response_metadata", "{}"))
        if metadata:
            with st.expander("Generation Metadata"):
                st.json(metadata)
        
        # Show audit report if present
        if run.get("audit_report"):
            with st.expander("Audit Report"):
                try:
                    report = parse_audit_report(run.get("audit_report", "{}"))
                    st.json(report)
                except Exception:
                    st.text(run["audit_report"][:1000] + "..." if len(run.get("audit_report", "")) > 1000 else run["audit_report"])


def export_run(run: dict) -> None:
    """Export a run as JSON."""
    try:
        # Create a clean export
        export_data = {
            "run_id": run["run_id"],
            "run_type": run.get("run_type"),
            "status": run.get("status"),
            "created_at": run.get("created_at"),
            "completed_at": run.get("completed_at"),
            "provider": run.get("provider"),
            "model": run.get("model"),
            "config_snapshot": parse_config_snapshot(run.get("config_snapshot", "{}")),
            "system_prompt": run.get("system_prompt", ""),
            "user_prompt": run.get("user_prompt", ""),
            "response": run.get("response", ""),
            "response_metadata": parse_generation_metadata(run.get("response_metadata", "{}")),
            "audit_report": parse_audit_report(run.get("audit_report", "{}")) if run.get("audit_report") else None,
            "exported_at": datetime.now().isoformat(),
        }
        
        json_str = json.dumps(export_data, indent=2, ensure_ascii=False, default=str)
        
        st.download_button(
            "💾 Download JSON",
            data=json_str,
            file_name=f"contamcheck_run_{run['run_id'][:8]}.json",
            mime="application/json",
            use_container_width=True,
        )
        st.success("Export ready for download")
    except Exception as e:
        st.error(f"Export failed: {e}")


def confirm_delete(run: dict) -> bool:
    """Show confirmation dialog for deletion."""
    key = f"confirm_delete_{run['run_id']}"
    
    if key not in st.session_state:
        st.session_state[key] = False
    
    if not st.session_state[key]:
        if st.button("⚠ Confirm Delete", key=f"confirm_btn_{run['run_id']}", type="secondary"):
            st.session_state[key] = True
            st.rerun()
        return False
    
    # Show confirmation
    st.warning(f"Delete run {run['run_id'][:8]}...? This cannot be undone.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Yes, Delete", key=f"yes_delete_{run['run_id']}", type="primary"):
            return True
    with col2:
        if st.button("Cancel", key=f"cancel_delete_{run['run_id']}"):
            st.session_state[key] = False
            st.rerun()
    return False


def delete_run(run_id: str) -> None:
    """Delete a run from the database."""
    try:
        from contamcheck.persistence import get_experiment_store
        store = get_experiment_store()
        if store.delete_run(run_id):
            st.success("Run deleted")
            st.rerun()
        else:
            st.error("Run not found")
    except Exception as e:
        st.error(f"Delete failed: {e}")


def render_history_page() -> None:
    """Render the full history page for the Experiments tab."""
    from contamcheck.dashboard.components import page_hero, section_header, divider, empty_state, status_badge
    from contamcheck.dashboard.state import get_session_state
    
    ss = get_session_state()
    store = get_experiment_store()
    
    page_hero(
        "Experiments",
        "Browse, search, and manage your experiment history.",
    )
    
    # Filters
    with st.expander("🔍 Filters", expanded=True):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            run_type_filter = st.selectbox(
                "Run Type",
                ["All", "model_interaction", "audit", "evaluation", "benchmark"],
                key="hist_filter_type",
            )
        with col2:
            status_filter = st.selectbox(
                "Status",
                ["All", "running", "completed", "failed", "stopped"],
                key="hist_filter_status",
            )
        with col3:
            # Get unique providers from runs
            runs = get_experiment_store().list_runs(limit=1000)
            providers = sorted(set(r.get("provider", "") for r in runs if r.get("provider")))
            provider_filter = st.selectbox(
                "Provider",
                ["All"] + providers,
                key="hist_filter_provider",
            )
        with col4:
            models = sorted(set(r.get("model", "") for r in runs if r.get("model")))
            model_filter = st.selectbox(
                "Model",
                ["All"] + models,
                key="hist_filter_model",
            )
    
    # Apply filters
    runs = store.list_runs(
        run_type=run_type_filter if run_type_filter != "All" else None,
        provider=provider_filter if provider_filter != "All" else None,
        model=model_filter if model_filter != "All" else None,
        status=status_filter if status_filter != "All" else None,
        limit=100,
    )
    
    if not runs:
        empty_state(
            "No Runs Found",
            "Run an audit or model interaction to start building history.",
            action_label="Start New Audit",
            action_callback=lambda: setattr(get_session_state(), "active_page", "audits"),
        )
        return
    
    # Statistics
    stats = get_experiment_store().get_statistics()
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Runs", stats["total_runs"])
    with col2:
        st.metric("Model Interactions", stats["model_interactions"])
    with col3:
        st.metric("Audits", stats["audits"])
    with col4:
        st.metric("Conversations", stats["conversations"])
    
    divider()
    
    # Run list
    section_header("Recent Runs", f"Showing {len(runs)} runs")
    
    for run in runs:
        with card(run.get("run_type", "run").replace("_", " ").title()):
            col1, col2, col3, col4, col5 = st.columns([2, 2, 1, 1, 1])
            
            with col1:
                # Type badge
                run_type = run.get("run_type", "")
                type_icons = {
                    "model_interaction": "💬",
                    "audit": "🔍",
                    "evaluation": "📊",
                    "benchmark": "📈",
                }
                icon = type_icons.get(run_type, "📝")
                st.markdown(f"{icon} **{run.get('model', '—')}**")
                st.caption(f"Provider: {run.get('provider', '—')}")
            
            with col2:
                created = run.get("created_at", "")
                try:
                    dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                    st.markdown(f"**{dt.strftime('%Y-%m-%d')}**")
                    st.caption(dt.strftime("%H:%M:%S"))
                except Exception:
                    st.caption(created[:19] if created else "—")
            
            with col3:
                status = run.get("status", "—")
                status_badge(status.capitalize(), 
                    "success" if status == "completed" else 
                    "running" if status == "running" else 
                    "danger" if status == "failed" else 
                    "neutral")
            
            with col4:
                duration = "—"
                if run.get("started_at") and run.get("completed_at"):
                    try:
                        start = datetime.fromisoformat(run["started_at"].replace("Z", "+00:00"))
                        end = datetime.fromisoformat(run["completed_at"].replace("Z", "+00:00"))
                        duration = f"{(end - start).total_seconds():.1f}s"
                    except Exception:
                        pass
                st.metric("Duration", duration)
            
            with col5:
                # Action buttons
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("👁", key=f"view_{run['run_id']}", help="View details"):
                        show_run_details(run)
                with col_b:
                    if st.button("🗑", key=f"delete_{run['run_id']}", help="Delete"):
                        if confirm_delete(run):
                            delete_run(run["run_id"])


from datetime import datetime
import json


def parse_config_snapshot(snapshot: str) -> dict:
    try:
        return json.loads(snapshot)
    except Exception:
        return {}


def parse_generation_metadata(metadata: str) -> dict:
    try:
        return json.loads(metadata)
    except Exception:
        return {}


def parse_audit_report(report: str) -> dict:
    try:
        return json.loads(report)
    except Exception:
        return {}


__all__ = [
    "render_history_sidebar",
    "get_recent_runs",
    "load_run",
    "render_run_actions",
    "show_run_details",
    "export_run",
    "confirm_delete",
    "delete_run",
    "render_history_page",
]