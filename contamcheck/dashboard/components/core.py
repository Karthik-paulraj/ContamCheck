"""ContamCheck UI Components — Core Primitives.

Reusable building blocks for the premium dashboard.
"""

from __future__ import annotations

import streamlit as st
from contextlib import contextmanager
from contamcheck.dashboard.theme import get_theme


# ──────────────────────────────────────────────────────────────────────
# Section Header
# ──────────────────────────────────────────────────────────────────────

def section_header(
    title: str,
    description: str | None = None,
    action: tuple[str, callable] | None = None,
) -> None:
    """Render a section header with optional description and action."""
    st.markdown(f"""
    <div class="cc-section-header">
        <div>
            <h3 class="cc-section-header__title">{title}</h3>
            {f'<p class="cc-section-header__description">{description}</p>' if description else ''}
        </div>
    </div>
    """, unsafe_allow_html=True)

    if action:
        label, callback = action
        if st.button(label, key=f"section_action_{title.lower().replace(' ', '_')}", type="secondary"):
            callback()


# ──────────────────────────────────────────────────────────────────────
# Metric Cards
# ──────────────────────────────────────────────────────────────────────

def metric_card(
    label: str,
    value: str | int | float,
    description: str | None = None,
    delta: str | None = None,
    delta_color: str = "normal",
) -> None:
    """Render a single metric card using Streamlit's native metric."""
    st.metric(label=label, value=value, delta=delta, delta_color=delta_color)
    if description:
        st.caption(description)


def metric_grid(metrics: list[dict], columns: int = 4) -> None:
    """Render a grid of metric cards."""
    cols = st.columns(min(columns, len(metrics)))
    for i, metric in enumerate(metrics):
        with cols[i % columns]:
            metric_card(
                label=metric.get("label", ""),
                value=metric.get("value", ""),
                description=metric.get("description"),
                delta=metric.get("delta"),
                delta_color=metric.get("delta_color", "normal"),
            )


# ──────────────────────────────────────────────────────────────────────
# Status Badge
# ──────────────────────────────────────────────────────────────────────

def status_badge(
    text: str,
    variant: str = "neutral",
) -> None:
    """Render a status badge."""
    variants = {
        "success": "cc-badge--success",
        "warning": "cc-badge--warning",
        "danger": "cc-badge--danger",
        "running": "cc-badge--running",
        "neutral": "cc-badge--neutral",
    }
    css_class = variants.get(variant, "cc-badge--neutral")
    st.markdown(f'<span class="cc-badge {css_class}">{text}</span>', unsafe_allow_html=True)


def signal_badge(signal: str) -> None:
    """Render a contamination signal badge."""
    mapping = {
        "contaminated": ("contaminated", "danger"),
        "clean": ("clean", "success"),
        "inconclusive": ("inconclusive", "warning"),
    }
    label, variant = mapping.get(signal, (signal, "neutral"))
    status_badge(label, variant)


# ──────────────────────────────────────────────────────────────────────
# Empty State
# ──────────────────────────────────────────────────────────────────────

def empty_state(
    title: str,
    description: str,
    action_label: str | None = None,
    action_callback: callable | None = None,
    icon: str | None = None,
) -> None:
    """Render an empty state."""
    default_icon = """
    <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
        <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
        <line x1="9" y1="9" x2="15" y2="15"></line>
        <line x1="15" y1="9" x2="9" y2="15"></line>
    </svg>
    """
    svg = icon or default_icon

    st.markdown(f"""
    <div class="cc-empty-state">
        <div class="cc-empty-state__icon">{svg}</div>
        <h3 class="cc-empty-state__title">{title}</h3>
        <p class="cc-empty-state__description">{description}</p>
    </div>
    """, unsafe_allow_html=True)

    if action_label and action_callback:
        st.button(action_label, type="primary", on_click=action_callback, use_container_width=True)


# ──────────────────────────────────────────────────────────────────────
# Error State
# ──────────────────────────────────────────────────────────────────────

def error_state(
    title: str,
    description: str,
    details: str | None = None,
    retry_label: str | None = None,
    retry_callback: callable | None = None,
) -> None:
    """Render an error state with optional details and retry."""
    st.markdown(f"""
    <div class="cc-error-state">
        <h3 class="cc-error-state__title">{title}</h3>
        <p class="cc-error-state__description">{description}</p>
    </div>
    """, unsafe_allow_html=True)

    if details:
        with st.expander("Technical Details"):
            st.code(details, language=None)

    if retry_label and retry_callback:
        st.button(retry_label, type="primary", on_click=retry_callback)


# ──────────────────────────────────────────────────────────────────────
# Loading State
# ──────────────────────────────────────────────────────────────────────

def loading_state(
    message: str = "Loading...",
    steps: list[str] | None = None,
    active_step: int = 0,
) -> None:
    """Render a loading state with optional step indicators."""
    steps_html = ""
    if steps:
        for i, step in enumerate(steps):
            status_class = "cc-loading-state__step--active" if i == active_step else ""
            if i < active_step:
                status_class += " cc-loading-state__step--done"
            steps_html += f'<div class="cc-loading-state__step {status_class}">{step}</div>'

    st.markdown(f"""
    <div class="cc-loading-state">
        <div class="cc-loading-spinner"></div>
        <p class="cc-loading-state__text">{message}</p>
        {f'<div class="cc-loading-state__steps">{steps_html}</div>' if steps else ''}
    </div>
    """, unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
# Card Wrapper
# ──────────────────────────────────────────────────────────────────────

@contextmanager
def card(
    title: str | None = None,
    description: str | None = None,
    action: tuple[str, callable] | None = None,
) -> None:
    """Render a card container as a context manager.
    
    Usage:
        with card("Title", "Description"):
            st.write("Content inside card")
    
    Or with action button:
        with card("Title", action=("Click me", callback)):
            st.write("Content")
    """
    # Use a single container for the entire card - no raw HTML wrapper needed
    # The theme styles .stContainer with card appearance
    with st.container(border=True) as container:
        # Render header if needed
        if title or action:
            header_cols = st.columns([1, 1]) if action else [1]
            with header_cols[0]:
                if title:
                    st.markdown(f"### {title}")
            if action:
                with header_cols[-1]:
                    label, callback = action
                    if st.button(label, key=f"card_action_{title or 'card'}", type="secondary"):
                        callback()
        
        if description:
            st.caption(description)
        
        yield  # Content goes here


# ──────────────────────────────────────────────────────────────────────
# Divider
# ──────────────────────────────────────────────────────────────────────

def divider() -> None:
    """Render a subtle divider."""
    st.markdown('<hr style="border: none; border-top: 1px solid var(--cc-border); margin: var(--cc-space-5) 0;">', unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────
# Page Hero
# ──────────────────────────────────────────────────────────────────────

def page_hero(
    title: str,
    subtitle: str | None = None,
    action: tuple[str, callable] | None = None,
) -> None:
    """Render a page hero section."""
    st.markdown(f"""
    <div style="margin-bottom: var(--cc-space-8);">
        <h1 style="font-size: var(--cc-text-4xl); font-weight: var(--cc-weight-bold); color: var(--cc-text-primary); margin: 0 0 var(--cc-space-2) 0; letter-spacing: -0.02em;">{title}</h1>
        {f'<p style="font-size: var(--cc-text-lg); color: var(--cc-text-secondary); margin: 0; line-height: var(--cc-leading-relaxed);">{subtitle}</p>' if subtitle else ''}
    </div>
    """, unsafe_allow_html=True)

    if action:
        label, callback = action
        if st.button(label, type="primary", key=f"hero_action_{title.lower().replace(' ', '_')}"):
            callback()


__all__ = [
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
]