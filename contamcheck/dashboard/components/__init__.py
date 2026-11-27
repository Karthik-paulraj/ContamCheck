"""ContamCheck UI Components Package."""

from __future__ import annotations

from contamcheck.dashboard.components.core import (
    section_header,
    metric_card,
    metric_grid,
    status_badge,
    signal_badge,
    empty_state,
    error_state,
    loading_state,
    card,
    divider,
    page_hero,
)

from contamcheck.dashboard.components.evidence import (
    verdict_table,
    render_verdict_table,
    render_report_header,
    render_verdict_detail,
    render_evidence_detail,
    render_evidence_card,
    render_agent_breakdown,
    render_evidence_search,
    verdicts_dataframe,
)

from contamcheck.dashboard.components.config import (
    model_card,
    config_form,
    profile_manager,
    model_manager,
)

from contamcheck.dashboard.components.progress import (
    render_progress_panel,
    render_audit_controls,
    simulate_audit_progress,
    NODE_DISPLAY_NAMES,
    NODE_DESCRIPTIONS,
)

from contamcheck.dashboard.components.charts import (
    roc_curve,
    agent_agreement_chart,
    contamination_distribution,
    signal_pie_chart,
    metric_trend_chart,
    heatmap_chart,
    render_chart,
)

from contamcheck.dashboard.components.history import (
    render_history_sidebar,
    get_recent_runs,
    load_run,
    render_run_actions,
    show_run_details,
    export_run,
    confirm_delete,
    delete_run,
    render_history_page,
)

__all__ = [
    # Core
    "section_header",
    "metric_card",
    "metric_grid",
    "status_badge",
    "signal_badge",
    "empty_state",
    "error_state",
    "loading_state",
    "card",
    "divider",
    "page_hero",
    # Evidence
    "verdict_table",
    "verdicts_dataframe",
    "render_verdict_table",
    "render_report_header",
    "render_verdict_detail",
    "render_evidence_detail",
    "render_evidence_card",
    "render_agent_breakdown",
    "render_evidence_search",
    # Config
    "model_card",
    "config_form",
    "profile_manager",
    "model_manager",
    # Progress
    "render_progress_panel",
    "render_audit_controls",
    "simulate_audit_progress",
    "NODE_DISPLAY_NAMES",
    "NODE_DESCRIPTIONS",
    # Charts
    "roc_curve",
    "agent_agreement_chart",
    "contamination_distribution",
    "signal_pie_chart",
    "metric_trend_chart",
    "heatmap_chart",
    "render_chart",
    # History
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