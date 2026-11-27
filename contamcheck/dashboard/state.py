"""ContamCheck Session State Management.

Centralized, typed session state for the Streamlit application.
"""

from __future__ import annotations

import streamlit as st

from contamcheck.models.benchmark import Benchmark
from contamcheck.models.config import AuditConfig
from contamcheck.models.report import ContaminationReport


class SessionKeys:
    """Session state key constants."""
    # Core data
    BENCHMARK = "cc_benchmark"
    REPORT = "cc_report"
    AUDIT_CONFIG = "cc_audit_config"

    # UI state
    ACTIVE_PAGE = "cc_active_page"
    SIDEBAR_COLLAPSED = "cc_sidebar_collapsed"
    CURRENT_PROFILE = "cc_current_profile"

    # Audit execution
    AUDIT_RUNNING = "cc_audit_running"
    AUDIT_PROGRESS = "cc_audit_progress"
    AUDIT_CURRENT_NODE = "cc_audit_current_node"
    AUDIT_EVENTS = "cc_audit_events"

    # Model Lab
    SELECTED_BACKEND = "cc_selected_backend"
    SELECTED_MODEL = "cc_selected_model"
    MODEL_CONFIGS = "cc_model_configs"

    # LM Studio
    LMSTUDIO_STATUS = "cc_lmstudio_status"
    LMSTUDIO_STATUS_CHECKED_AT = "cc_lmstudio_status_checked_at"

    # Prompt Studio
    PS_CONVERSATION = "ps_conversation"
    PS_SYSTEM_PROMPT = "ps_system_prompt"
    PS_CURRENT_RESPONSE = "ps_current_response"
    PS_GENERATING = "ps_generating"
    PS_STOP_REQUESTED = "ps_stop_requested"
    PS_METADATA = "ps_metadata"
    PS_PROMPT_HISTORY = "ps_prompt_history"
    PS_TEMPLATES = "ps_templates"


class SessionState:
    """Typed session state accessor."""

    def __init__(self):
        self._ensure_initialized()

    def _ensure_initialized(self) -> None:
        """Initialize session state with defaults."""
        defaults = {
            SessionKeys.BENCHMARK: None,
            SessionKeys.REPORT: None,
            SessionKeys.AUDIT_CONFIG: None,
            SessionKeys.ACTIVE_PAGE: "dashboard",
            SessionKeys.SIDEBAR_COLLAPSED: False,
            SessionKeys.CURRENT_PROFILE: None,
            SessionKeys.AUDIT_RUNNING: False,
            SessionKeys.AUDIT_PROGRESS: 0.0,
            SessionKeys.AUDIT_CURRENT_NODE: None,
            SessionKeys.AUDIT_EVENTS: [],
            SessionKeys.SELECTED_BACKEND: "simulator",
            SessionKeys.SELECTED_MODEL: "DemoModel",
            SessionKeys.MODEL_CONFIGS: {},
            SessionKeys.LMSTUDIO_STATUS: None,
            SessionKeys.LMSTUDIO_STATUS_CHECKED_AT: None,
            SessionKeys.PS_CONVERSATION: [],
            SessionKeys.PS_SYSTEM_PROMPT: "You are a helpful AI assistant.",
            SessionKeys.PS_CURRENT_RESPONSE: "",
            SessionKeys.PS_GENERATING: False,
            SessionKeys.PS_STOP_REQUESTED: False,
            SessionKeys.PS_METADATA: None,
            SessionKeys.PS_PROMPT_HISTORY: [],
            SessionKeys.PS_TEMPLATES: {},
        }
        for key, default in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = default

    # ──────────────────────────────────────────────────────────────
    # Core Data
    # ──────────────────────────────────────────────────────────────

    @property
    def benchmark(self) -> Benchmark | None:
        return st.session_state.get(SessionKeys.BENCHMARK)

    @benchmark.setter
    def benchmark(self, value: Benchmark | None) -> None:
        st.session_state[SessionKeys.BENCHMARK] = value

    @property
    def report(self) -> ContaminationReport | None:
        return st.session_state.get(SessionKeys.REPORT)

    @report.setter
    def report(self, value: ContaminationReport | None) -> None:
        st.session_state[SessionKeys.REPORT] = value

    @property
    def audit_config(self) -> AuditConfig | None:
        return st.session_state.get(SessionKeys.AUDIT_CONFIG)

    @audit_config.setter
    def audit_config(self, value: AuditConfig | None) -> None:
        st.session_state[SessionKeys.AUDIT_CONFIG] = value

    # ──────────────────────────────────────────────────────────────
    # UI State
    # ──────────────────────────────────────────────────────────────

    @property
    def active_page(self) -> str:
        return st.session_state.get(SessionKeys.ACTIVE_PAGE, "dashboard")

    @active_page.setter
    def active_page(self, value: str) -> None:
        st.session_state[SessionKeys.ACTIVE_PAGE] = value

    @property
    def sidebar_collapsed(self) -> bool:
        return st.session_state.get(SessionKeys.SIDEBAR_COLLAPSED, False)

    @sidebar_collapsed.setter
    def sidebar_collapsed(self, value: bool) -> None:
        st.session_state[SessionKeys.SIDEBAR_COLLAPSED] = value

    @property
    def current_profile(self) -> str | None:
        return st.session_state.get(SessionKeys.CURRENT_PROFILE)

    @current_profile.setter
    def current_profile(self, value: str | None) -> None:
        st.session_state[SessionKeys.CURRENT_PROFILE] = value

    # ──────────────────────────────────────────────────────────────
    # Audit Execution
    # ──────────────────────────────────────────────────────────────

    @property
    def audit_running(self) -> bool:
        return st.session_state.get(SessionKeys.AUDIT_RUNNING, False)

    @audit_running.setter
    def audit_running(self, value: bool) -> None:
        st.session_state[SessionKeys.AUDIT_RUNNING] = value

    @property
    def audit_progress(self) -> float:
        return st.session_state.get(SessionKeys.AUDIT_PROGRESS, 0.0)

    @audit_progress.setter
    def audit_progress(self, value: float) -> None:
        st.session_state[SessionKeys.AUDIT_PROGRESS] = max(0.0, min(1.0, value))

    @property
    def audit_current_node(self) -> str | None:
        return st.session_state.get(SessionKeys.AUDIT_CURRENT_NODE)

    @audit_current_node.setter
    def audit_current_node(self, value: str | None) -> None:
        st.session_state[SessionKeys.AUDIT_CURRENT_NODE] = value

    @property
    def audit_events(self) -> list:
        return st.session_state.get(SessionKeys.AUDIT_EVENTS, [])

    @audit_events.setter
    def audit_events(self, value: list) -> None:
        st.session_state[SessionKeys.AUDIT_EVENTS] = value

    def add_audit_event(self, event: dict) -> None:
        events = self.audit_events
        events.append(event)
        self.audit_events = events

    def clear_audit_events(self) -> None:
        self.audit_events = []

    # ──────────────────────────────────────────────────────────────
    # Model Lab
    # ──────────────────────────────────────────────────────────────

    @property
    def selected_backend(self) -> str:
        return st.session_state.get(SessionKeys.SELECTED_BACKEND, "simulator")

    @selected_backend.setter
    def selected_backend(self, value: str) -> None:
        st.session_state[SessionKeys.SELECTED_BACKEND] = value

    @property
    def selected_model(self) -> str:
        return st.session_state.get(SessionKeys.SELECTED_MODEL, "DemoModel")

    @selected_model.setter
    def selected_model(self, value: str) -> None:
        st.session_state[SessionKeys.SELECTED_MODEL] = value

    @property
    def model_configs(self) -> dict:
        return st.session_state.get(SessionKeys.MODEL_CONFIGS, {})

    @model_configs.setter
    def model_configs(self, value: dict) -> None:
        st.session_state[SessionKeys.MODEL_CONFIGS] = value

    def get_model_config(self, backend: str) -> dict | None:
        return self.model_configs.get(backend)

    def set_model_config(self, backend: str, config: dict) -> None:
        configs = self.model_configs
        configs[backend] = config
        self.model_configs = configs

    # ──────────────────────────────────────────────────────────────
    # LM Studio
    # ──────────────────────────────────────────────────────────────

    @property
    def lmstudio_status(self) -> dict | None:
        return st.session_state.get(SessionKeys.LMSTUDIO_STATUS)

    @lmstudio_status.setter
    def lmstudio_status(self, value: dict | None) -> None:
        st.session_state[SessionKeys.LMSTUDIO_STATUS] = value

    @property
    def lmstudio_status_checked_at(self) -> float | None:
        return st.session_state.get(SessionKeys.LMSTUDIO_STATUS_CHECKED_AT)

    @lmstudio_status_checked_at.setter
    def lmstudio_status_checked_at(self, value: float | None) -> None:
        st.session_state[SessionKeys.LMSTUDIO_STATUS_CHECKED_AT] = value

    # ──────────────────────────────────────────────────────────────
    # Prompt Studio
    # ──────────────────────────────────────────────────────────────

    @property
    def ps_conversation(self) -> list:
        return st.session_state.get(SessionKeys.PS_CONVERSATION, [])

    @ps_conversation.setter
    def ps_conversation(self, value: list) -> None:
        st.session_state[SessionKeys.PS_CONVERSATION] = value

    @property
    def ps_system_prompt(self) -> str:
        return st.session_state.get(SessionKeys.PS_SYSTEM_PROMPT, "You are a helpful AI assistant.")

    @ps_system_prompt.setter
    def ps_system_prompt(self, value: str) -> None:
        st.session_state[SessionKeys.PS_SYSTEM_PROMPT] = value

    @property
    def ps_current_response(self) -> str:
        return st.session_state.get(SessionKeys.PS_CURRENT_RESPONSE, "")

    @ps_current_response.setter
    def ps_current_response(self, value: str) -> None:
        st.session_state[SessionKeys.PS_CURRENT_RESPONSE] = value

    @property
    def ps_generating(self) -> bool:
        return st.session_state.get(SessionKeys.PS_GENERATING, False)

    @ps_generating.setter
    def ps_generating(self, value: bool) -> None:
        st.session_state[SessionKeys.PS_GENERATING] = value

    @property
    def ps_stop_requested(self) -> bool:
        return st.session_state.get(SessionKeys.PS_STOP_REQUESTED, False)

    @ps_stop_requested.setter
    def ps_stop_requested(self, value: bool) -> None:
        st.session_state[SessionKeys.PS_STOP_REQUESTED] = value

    @property
    def ps_metadata(self) -> dict | None:
        return st.session_state.get(SessionKeys.PS_METADATA)

    @ps_metadata.setter
    def ps_metadata(self, value: dict | None) -> None:
        st.session_state[SessionKeys.PS_METADATA] = value

    @property
    def ps_prompt_history(self) -> list:
        return st.session_state.get(SessionKeys.PS_PROMPT_HISTORY, [])

    @ps_prompt_history.setter
    def ps_prompt_history(self, value: list) -> None:
        st.session_state[SessionKeys.PS_PROMPT_HISTORY] = value

    @property
    def ps_templates(self) -> dict:
        return st.session_state.get(SessionKeys.PS_TEMPLATES, {})

    @ps_templates.setter
    def ps_templates(self, value: dict) -> None:
        st.session_state[SessionKeys.PS_TEMPLATES] = value

    # ──────────────────────────────────────────────────────────────
    # Utilities
    # ──────────────────────────────────────────────────────────────

    def clear_audit_state(self) -> None:
        """Clear audit-related state."""
        self.report = None
        self.audit_running = False
        self.audit_progress = 0.0
        self.audit_current_node = None
        self.clear_audit_events()

    def reset(self) -> None:
        """Reset all session state to defaults."""
        for key in list(st.session_state.keys()):
            if key.startswith("cc_") or key.startswith("ps_"):
                del st.session_state[key]
        self._ensure_initialized()


# Global instance
_session_state: SessionState | None = None


def get_session_state() -> SessionState:
    """Get the global session state instance."""
    global _session_state
    if _session_state is None:
        _session_state = SessionState()
    return _session_state


__all__ = ["SessionKeys", "SessionState", "get_session_state"]