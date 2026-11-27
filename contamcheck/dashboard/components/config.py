"""ContamCheck UI Components — Model & Configuration.

Components for model management and audit configuration.
"""

from __future__ import annotations

import streamlit as st

from contamcheck.models.config import AuditConfig, ACCESS_LEVELS
from contamcheck.agents import resolve_agent_names
from contamcheck.dashboard.config_store import get_config_store, ModelConfig
from contamcheck.dashboard.state import get_session_state
from contamcheck.dashboard.components.core import section_header, status_badge, divider


BACKENDS = ["simulator", "anthropic", "openai", "ollama", "lmstudio"]
AGENT_OPTIONS = ["n_gram", "perplexity", "mia_loss", "min_k", "perturbation", "provenance"]
PERTURBATION_TYPES = ["synonym", "entity", "negation", "shuffle"]


def model_card(
    config: ModelConfig,
    is_active: bool = False,
    on_select: callable | None = None,
    on_test: callable | None = None,
    on_delete: callable | None = None,
) -> None:
    """Render a model configuration card."""
    border_class = "style='border-color: var(--cc-accent); box-shadow: var(--cc-shadow-glow);'" if is_active else ""

    st.markdown(f"""
    <div class="cc-model-card" {border_class}>
        <div class="cc-model-card__header">
            <div>
                <div class="cc-model-card__name">{config.model_name}</div>
                <div class="cc-model-card__provider">{config.backend.upper()}</div>
            </div>
        </div>
        <div class="cc-model-card__config">
            <div class="cc-model-card__config-item">
                <span class="cc-model-card__config-label">Base URL</span>
                <span class="cc-model-card__config-value">{config.base_url or 'default'}</span>
            </div>
            <div class="cc-model-card__config-item">
                <span class="cc-model-card__config-label">API Key</span>
                <span class="cc-model-card__config-value">{'***' if config.api_key else 'not set'}</span>
            </div>
            <div class="cc-model-card__config-item">
                <span class="cc-model-card__config-label">Default</span>
                <span class="cc-model-card__config-value">{'Yes' if config.is_default else 'No'}</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Select", key=f"select_{config.backend}", type="primary" if is_active else "secondary", use_container_width=True):
            if on_select:
                on_select(config)
    with col2:
        if st.button("Test", key=f"test_{config.backend}", use_container_width=True):
            if on_test:
                on_test(config)
    with col3:
        if st.button("Delete", key=f"delete_{config.backend}", type="secondary", use_container_width=True):
            if on_delete:
                on_delete(config)


def config_form(config: AuditConfig | None = None) -> AuditConfig:
    """Render the audit configuration form and return updated config."""
    ss = get_session_state()
    store = get_config_store()

    if config is None:
        config = ss.audit_config or AuditConfig()

    # Backend Configuration
    section_header("Backend Configuration", "Select the model backend and configure connection")

    col1, col2 = st.columns(2)
    with col1:
        backend = st.selectbox(
            "Backend",
            BACKENDS,
            index=BACKENDS.index(config.backend) if config.backend in BACKENDS else 0,
            key="cfg_backend",
        )
    with col2:
        model_name = st.text_input(
            "Model Name",
            value=config.model_name or "DemoModel",
            key="cfg_model_name",
        )

    # LM Studio / Ollama specific fields
    base_url = None
    api_key = None
    if backend in ("lmstudio", "ollama"):
        col1, col2 = st.columns(2)
        with col1:
            base_url = st.text_input(
                "Base URL",
                value="http://localhost:1234/v1" if backend == "lmstudio" else "http://localhost:11434/v1",
                key="cfg_base_url",
            )
        with col2:
            api_key = st.text_input(
                "API Key (optional)",
                type="password",
                value="lm-studio" if backend == "lmstudio" else "",
                key="cfg_api_key",
            )

    # Generation settings for LM Studio
    gen_settings = {}
    if backend == "lmstudio":
        divider()
        section_header("Generation Settings", "Configure LM Studio generation parameters")
        col1, col2 = st.columns(2)
        with col1:
            temperature = st.slider(
                "Temperature",
                0.0, 2.0,
                value=ss.lmstudio_gen_config.get("temperature", 0.2) if hasattr(ss, "lmstudio_gen_config") else 0.2,
                step=0.05,
                key="cfg_temperature",
            )
            top_p = st.slider(
                "Top P",
                0.0, 1.0,
                value=ss.lmstudio_gen_config.get("top_p", 0.95) if hasattr(ss, "lmstudio_gen_config") else 0.95,
                step=0.05,
                key="cfg_top_p",
            )
        with col2:
            max_tokens = st.number_input(
                "Max Tokens",
                value=ss.lmstudio_gen_config.get("max_tokens", 512) if hasattr(ss, "lmstudio_gen_config") else 512,
                min_value=1,
                max_value=8192,
                step=64,
                key="cfg_max_tokens",
            )
            timeout = st.number_input(
                "Timeout (seconds)",
                value=ss.lmstudio_gen_config.get("timeout", 60) if hasattr(ss, "lmstudio_gen_config") else 60,
                min_value=5,
                max_value=300,
                step=5,
                key="cfg_timeout",
            )
        gen_settings = {
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
            "timeout": timeout,
        }
        ss.lmstudio_gen_config = gen_settings

    divider()

    # Access Level & Agents
    section_header("Access Level & Agents", "Access level determines available detection agents")

    access_level = st.selectbox(
        "Access Level",
        ACCESS_LEVELS,
        index=ACCESS_LEVELS.index(config.access_level) if config.access_level in ACCESS_LEVELS else 0,
        key="cfg_access_level",
    )

    active_agents = resolve_agent_names(config)
    agents = st.multiselect(
        "Enabled Agents (empty = access level default)",
        AGENT_OPTIONS,
        default=[a for a in config.agents] if config.agents else [],
        key="cfg_agents",
    )

    divider()

    # Pipeline Parameters
    section_header("Pipeline Parameters", "Configure detection thresholds and statistical controls")

    col1, col2 = st.columns(2)
    with col1:
        threshold = st.slider(
            "Contamination Threshold",
            0.0, 1.0,
            value=config.threshold,
            step=0.05,
            key="cfg_threshold",
        )
        seed = st.number_input(
            "Random Seed",
            value=config.seed,
            step=1,
            key="cfg_seed",
        )
    with col2:
        use_fdr = st.checkbox(
            "Benjamini-Hochberg FDR Control",
            value=config.fdr,
            key="cfg_fdr",
        )
        max_rounds = st.number_input(
            "Max Refinement Rounds",
            value=config.max_refinement_rounds,
            min_value=0,
            max_value=5,
            step=1,
            key="cfg_max_rounds",
        )

    divider()

    # Advanced Agent Parameters
    with st.expander("Advanced Agent Parameters"):
        ngram_n = st.number_input(
            "N-gram Size",
            value=config.ngram_n,
            min_value=5,
            max_value=20,
            step=1,
            key="cfg_ngram_n",
        )
        min_k_percent = st.slider(
            "Min-K% Percentile",
            0.05, 0.5,
            value=config.min_k_percent,
            step=0.05,
            key="cfg_min_k",
        )
        perturbation_types = st.multiselect(
            "Perturbation Types",
            PERTURBATION_TYPES,
            default=config.perturbation_types,
            key="cfg_perturbation_types",
        )
        enable_dcq = st.checkbox(
            "Enable DCQ (Data Contamination Quiz)",
            value=config.enable_dcq,
            key="cfg_dcq",
        )
        enable_icl = st.checkbox(
            "Enable ICL Disruption",
            value=config.enable_icl_disruption,
            key="cfg_icl",
        )

    # Store generation settings in session for LM Studio
    if gen_settings:
        ss.lmstudio_gen_config = gen_settings

    # Build and return updated config
    updated_config = AuditConfig(
        backend=backend,
        model_name=model_name,
        access_level=access_level,
        agents=agents if agents else None,
        threshold=threshold,
        seed=int(seed),
        fdr=use_fdr,
        max_refinement_rounds=int(max_rounds),
        ngram_n=int(ngram_n),
        min_k_percent=min_k_percent,
        perturbation_types=perturbation_types,
        enable_dcq=enable_dcq,
        enable_icl_disruption=enable_icl,
    )

    # Store base_url and api_key in session for later use
    if base_url:
        ss.set_model_config(backend, {
            "backend": backend,
            "model_name": model_name,
            "base_url": base_url,
            "api_key": api_key,
        })

    return updated_config


def profile_manager() -> tuple[str | None, AuditConfig | None]:
    """Render profile management UI. Returns (profile_name, loaded_config) or (None, None)."""
    store = get_config_store()
    ss = get_session_state()

    section_header("Configuration Profiles", "Save and load audit configurations")

    profiles = store.list_profiles()
    profile_names = [p.name for p in profiles]

    col1, col2 = st.columns([3, 1])
    with col1:
        selected_profile = st.selectbox(
            "Load Profile",
            ["— Select —"] + profile_names,
            index=0,
            key="profile_load_select",
        )
    with col2:
        if st.button("Load", type="secondary", disabled=selected_profile == "— Select —"):
            if selected_profile != "— Select —":
                loaded = store.load_profile_config(selected_profile)
                if loaded:
                    ss.current_profile = selected_profile
                    return selected_profile, loaded

    st.caption("Current profile: " + (ss.current_profile or "none"))

    # Save current as profile
    with st.expander("Save Current as Profile"):
        profile_name = st.text_input("Profile Name", key="new_profile_name")
        profile_desc = st.text_area("Description (optional)", key="new_profile_desc")
        if st.button("Save Profile", type="primary"):
            if profile_name and ss.audit_config:
                store.save_current_as_profile(profile_name, ss.audit_config, profile_desc)
                st.success(f"Profile '{profile_name}' saved!")
                st.rerun()

    # Delete profile
    if profiles:
        with st.expander("Delete Profile"):
            del_profile = st.selectbox("Select Profile to Delete", profile_names, key="del_profile_select")
            if st.button("Delete", type="secondary"):
                store.delete_profile(del_profile)
                if ss.current_profile == del_profile:
                    ss.current_profile = None
                st.success(f"Profile '{del_profile}' deleted!")
                st.rerun()

    return None, None


def model_manager() -> ModelConfig | None:
    """Render model configuration manager. Returns selected model config or None."""
    store = get_config_store()
    ss = get_session_state()

    section_header("Model Configurations", "Manage model endpoints and credentials")

    configs = store.list_model_configs()

    if not configs:
        st.info("No model configurations saved. Add one below.")
    else:
        for config in configs:
            is_active = (config.backend == ss.selected_backend)
            model_card(
                config,
                is_active=is_active,
                on_select=lambda c: _select_model(c),
                on_test=lambda c: _test_model(c),
                on_delete=lambda c: _delete_model(c.backend),
            )
            divider()

    # Add new model config
    with st.expander("Add Model Configuration"):
        new_backend = st.selectbox("Backend", BACKENDS, key="new_model_backend")
        new_model = st.text_input("Model Name", key="new_model_name")
        new_base_url = st.text_input("Base URL (for LM Studio/Ollama)", key="new_model_base_url")
        new_api_key = st.text_input("API Key (optional)", type="password", key="new_model_api_key")

        if st.button("Save Configuration", type="primary"):
            if new_backend and new_model:
                model_config = ModelConfig(
                    backend=new_backend,
                    model_name=new_model,
                    base_url=new_base_url or None,
                    api_key=new_api_key or None,
                )
                store.save_model_config(model_config)
                st.success(f"Configuration for {new_backend} saved!")
                st.rerun()

    return None


def _select_model(config: ModelConfig) -> None:
    """Handle model selection."""
    ss = get_session_state()
    ss.selected_backend = config.backend
    ss.selected_model = config.model_name
    # Update audit config
    if ss.audit_config:
        ss.audit_config.backend = config.backend
        ss.audit_config.model_name = config.model_name
    st.success(f"Selected {config.backend}: {config.model_name}")


def _test_model(config: ModelConfig) -> None:
    """Test model connection."""
    # This would call the backend health check
    # For now, just show a message
    st.info(f"Testing connection to {config.backend}... (not implemented yet)")


def _delete_model(backend: str) -> None:
    """Delete model configuration."""
    store = get_config_store()
    if store.delete_model_config(backend):
        st.success(f"Deleted {backend} configuration")
        st.rerun()


__all__ = [
    "model_card",
    "config_form",
    "profile_manager",
    "model_manager",
]