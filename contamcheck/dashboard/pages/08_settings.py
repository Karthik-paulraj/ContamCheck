"""Settings Page — Application Configuration."""

from __future__ import annotations

import streamlit as st
import json

from contamcheck.dashboard.components import (
    page_hero,
    section_header,
    divider,
    status_badge,
    card,
    config_form,
)
from contamcheck.dashboard.state import get_session_state
from contamcheck.dashboard.config_store import get_config_store


def render() -> None:
    """Render the settings page."""
    ss = get_session_state()
    store = get_config_store()

    page_hero(
        "Settings",
        "Configure application behavior, appearance, and defaults.",
    )

    # Appearance
    section_header("Appearance", "Theme and display preferences")

    col1, col2 = st.columns(2)
    with col1:
        st.selectbox("Theme", ["Dark (Default)", "Light", "System"], index=0, disabled=True)
        st.caption("Dark theme is currently the only supported option. Other themes coming soon.")
    with col2:
        st.selectbox("Density", ["Comfortable", "Compact", "Spacious"], index=0, disabled=True)
        st.caption("Density control coming soon.")

    divider()

    # Model Providers
    section_header("Model Providers", "Configure default model backends")

    configs = store.list_model_configs()
    if configs:
        for config in configs:
            with card(f"{config.backend.upper()} — {config.model_name}"):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.caption(f"Base URL: {config.base_url or 'default'}")
                    st.caption(f"API Key: {'Set' if config.api_key else 'Not set'}")
                with c2:
                    if st.button("Set Default", key=f"default_{config.backend}"):
                        store.set_default_model_config(config.backend)
                        st.success(f"Set {config.backend} as default")
                        st.rerun()
    else:
        st.info("No model providers configured. Add them in the Model Lab.")

    divider()

    # Execution
    section_header("Execution", "Audit pipeline defaults")

    if ss.audit_config:
        config = config_form(ss.audit_config)
        ss.audit_config = config
    else:
        st.info("Configure defaults in the Audit Lab first.")

    divider()

    # Advanced
    section_header("Advanced", "Debug and development options")

    col1, col2 = st.columns(2)
    with col1:
        debug = st.checkbox("Debug Mode", value=False)
        if debug:
            st.caption("Enables verbose logging and debug output.")
    with col2:
        dev_tools = st.checkbox("Developer Tools", value=False)
        if dev_tools:
            st.caption("Shows additional debugging information.")

    # Session state inspector (dev only)
    if dev_tools:
        divider()
        section_header("Session State Inspector")
        with st.expander("View Session State"):
            state_dict = {k: v for k, v in st.session_state.items() if k.startswith("cc_")}
            st.json(state_dict)

    divider()

    # About
    section_header("About")
    st.markdown("""
    **ContamCheck** — Multi-Agent Framework for LLM Benchmark Contamination Detection

    Version: 0.1.0  
    Authors: Karthik P & Aravindh S

    This dashboard provides a visual interface for:
    - Running contamination audits
    - Managing model backends
    - Exploring evidence trails
    - Evaluating framework performance

    For more information, see the project documentation.
    """)


if __name__ == "__main__":
    render()