"""ContamCheck Design System — Premium Dark Theme.

Centralized design tokens and CSS injection for a sophisticated,
research-oriented Streamlit application.
"""

from __future__ import annotations

import streamlit as st

# ──────────────────────────────────────────────────────────────────────
# Design Tokens
# ──────────────────────────────────────────────────────────────────────

class Theme:
    """Design tokens for the ContamCheck visual system."""

    # Color palette — dark-first, research-oriented
    BACKGROUND = "#0a0c10"           # Near-black base
    BACKGROUND_SECONDARY = "#11141a" # Slightly elevated
    SURFACE = "#161a22"              # Card surfaces
    SURFACE_ELEVATED = "#1c212b"     # Hover/elevated surfaces
    SURFACE_HOVER = "#222834"        # Interactive hover

    BORDER = "#2a2f3a"               # Subtle borders
    BORDER_ACCENT = "#3a4152"        # Slightly stronger borders

    TEXT_PRIMARY = "#e8eaf0"         # Primary text
    TEXT_SECONDARY = "#9aa3b2"       # Secondary text
    TEXT_MUTED = "#6b7280"           # Muted/caption text
    TEXT_INVERSE = "#0a0c10"         # Text on accent backgrounds

    ACCENT = "#3b82f6"               # Primary accent (blue)
    ACCENT_HOVER = "#2563eb"
    ACCENT_LIGHT = "#1e3a5f"         # Accent with opacity for backgrounds

    SUCCESS = "#10b981"              # Green
    SUCCESS_LIGHT = "#064e3b"
    WARNING = "#f59e0b"              # Amber
    WARNING_LIGHT = "#78350f"
    DANGER = "#ef4444"               # Red
    DANGER_LIGHT = "#7f1d1d"

    # Contamination-specific signals
    SIGNAL_CONTAMINATED = "#ef4444"
    SIGNAL_CLEAN = "#10b981"
    SIGNAL_INCONCLUSIVE = "#f59e0b"

    # Spacing scale
    SPACE_1 = "4px"
    SPACE_2 = "8px"
    SPACE_3 = "12px"
    SPACE_4 = "16px"
    SPACE_5 = "24px"
    SPACE_6 = "32px"
    SPACE_7 = "48px"
    SPACE_8 = "64px"

    # Border radius
    RADIUS_SM = "4px"
    RADIUS_MD = "8px"
    RADIUS_LG = "12px"
    RADIUS_XL = "16px"
    RADIUS_FULL = "9999px"

    # Shadows
    SHADOW_SM = "0 1px 2px rgba(0, 0, 0, 0.3)"
    SHADOW_MD = "0 4px 8px rgba(0, 0, 0, 0.4)"
    SHADOW_LG = "0 8px 24px rgba(0, 0, 0, 0.5)"
    SHADOW_GLOW = "0 0 24px rgba(59, 130, 246, 0.15)"

    # Typography
    FONT_FAMILY = '"Inter", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", sans-serif'
    FONT_MONO = '"JetBrains Mono", "Fira Code", "Consolas", monospace'

    # Font sizes
    TEXT_XS = "0.7rem"
    TEXT_SM = "0.8125rem"
    TEXT_BASE = "0.9375rem"
    TEXT_LG = "1.0625rem"
    TEXT_XL = "1.25rem"
    TEXT_2XL = "1.5rem"
    TEXT_3XL = "1.875rem"
    TEXT_4XL = "2.25rem"

    # Font weights
    WEIGHT_NORMAL = "400"
    WEIGHT_MEDIUM = "500"
    WEIGHT_SEMIBOLD = "600"
    WEIGHT_BOLD = "700"

    # Line heights
    LEADING_TIGHT = "1.25"
    LEADING_NORMAL = "1.5"
    LEADING_RELAXED = "1.625"

    # Transitions
    TRANSITION_FAST = "120ms ease"
    TRANSITION_NORMAL = "200ms ease"
    TRANSITION_SLOW = "300ms ease"

    # Z-index layers
    Z_DROPDOWN = 100
    Z_STICKY = 200
    Z_MODAL = 300
    Z_POPOVER = 400
    Z_TOAST = 500

    # Layout
    SIDEBAR_WIDTH = "280px"
    SIDEBAR_COLLAPSED = "72px"
    TOPBAR_HEIGHT = "56px"
    CONTENT_MAX_WIDTH = "1400px"


# ──────────────────────────────────────────────────────────────────────
# CSS Generation
# ──────────────────────────────────────────────────────────────────────

def _build_css() -> str:
    """Generate the complete CSS stylesheet from design tokens."""
    t = Theme

    return f"""
/* ─────────────────────────────────────────────────────────────────
   ContamCheck Design System — Injected via st.html()
   ───────────────────────────────────────────────────────────────── */

:root {{
    /* Colors */
    --cc-bg: {t.BACKGROUND};
    --cc-bg-secondary: {t.BACKGROUND_SECONDARY};
    --cc-surface: {t.SURFACE};
    --cc-surface-elevated: {t.SURFACE_ELEVATED};
    --cc-surface-hover: {t.SURFACE_HOVER};
    --cc-border: {t.BORDER};
    --cc-border-accent: {t.BORDER_ACCENT};
    --cc-text-primary: {t.TEXT_PRIMARY};
    --cc-text-secondary: {t.TEXT_SECONDARY};
    --cc-text-muted: {t.TEXT_MUTED};
    --cc-text-inverse: {t.TEXT_INVERSE};
    --cc-accent: {t.ACCENT};
    --cc-accent-hover: {t.ACCENT_HOVER};
    --cc-accent-light: {t.ACCENT_LIGHT};
    --cc-success: {t.SUCCESS};
    --cc-success-light: {t.SUCCESS_LIGHT};
    --cc-warning: {t.WARNING};
    --cc-warning-light: {t.WARNING_LIGHT};
    --cc-danger: {t.DANGER};
    --cc-danger-light: {t.DANGER_LIGHT};
    --cc-signal-contaminated: {t.SIGNAL_CONTAMINATED};
    --cc-signal-clean: {t.SIGNAL_CLEAN};
    --cc-signal-inconclusive: {t.SIGNAL_INCONCLUSIVE};

    /* Spacing */
    --cc-space-1: {t.SPACE_1};
    --cc-space-2: {t.SPACE_2};
    --cc-space-3: {t.SPACE_3};
    --cc-space-4: {t.SPACE_4};
    --cc-space-5: {t.SPACE_5};
    --cc-space-6: {t.SPACE_6};
    --cc-space-7: {t.SPACE_7};
    --cc-space-8: {t.SPACE_8};

    /* Border Radius */
    --cc-radius-sm: {t.RADIUS_SM};
    --cc-radius-md: {t.RADIUS_MD};
    --cc-radius-lg: {t.RADIUS_LG};
    --cc-radius-xl: {t.RADIUS_XL};
    --cc-radius-full: {t.RADIUS_FULL};

    /* Shadows */
    --cc-shadow-sm: {t.SHADOW_SM};
    --cc-shadow-md: {t.SHADOW_MD};
    --cc-shadow-lg: {t.SHADOW_LG};
    --cc-shadow-glow: {t.SHADOW_GLOW};

    /* Typography */
    --cc-font-family: {t.FONT_FAMILY};
    --cc-font-mono: {t.FONT_MONO};
    --cc-text-xs: {t.TEXT_XS};
    --cc-text-sm: {t.TEXT_SM};
    --cc-text-base: {t.TEXT_BASE};
    --cc-text-lg: {t.TEXT_LG};
    --cc-text-xl: {t.TEXT_XL};
    --cc-text-2xl: {t.TEXT_2XL};
    --cc-text-3xl: {t.TEXT_3XL};
    --cc-text-4xl: {t.TEXT_4XL};
    --cc-weight-normal: {t.WEIGHT_NORMAL};
    --cc-weight-medium: {t.WEIGHT_MEDIUM};
    --cc-weight-semibold: {t.WEIGHT_SEMIBOLD};
    --cc-weight-bold: {t.WEIGHT_BOLD};
    --cc-leading-tight: {t.LEADING_TIGHT};
    --cc-leading-normal: {t.LEADING_NORMAL};
    --cc-leading-relaxed: {t.LEADING_RELAXED};

    /* Transitions */
    --cc-transition-fast: {t.TRANSITION_FAST};
    --cc-transition-normal: {t.TRANSITION_NORMAL};
    --cc-transition-slow: {t.TRANSITION_SLOW};

    /* Layout */
    --cc-sidebar-width: {t.SIDEBAR_WIDTH};
    --cc-sidebar-collapsed: {t.SIDEBAR_COLLAPSED};
    --cc-topbar-height: {t.TOPBAR_HEIGHT};
    --cc-content-max: {t.CONTENT_MAX_WIDTH};
}}

/* ─────────────────────────────────────────────────────────────────
   Global Streamlit Overrides
   ───────────────────────────────────────────────────────────────── */

/* Root background */
.stApp {{
    background-color: var(--cc-bg) !important;
    color: var(--cc-text-primary) !important;
    font-family: var(--cc-font-family) !important;
}}

/* Main content area */
.main .block-container {{
    max-width: var(--cc-content-max) !important;
    padding-top: var(--cc-space-5) !important;
    padding-bottom: var(--cc-space-8) !important;
    padding-left: var(--cc-space-6) !important;
    padding-right: var(--cc-space-6) !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Sidebar Styling
   ───────────────────────────────────────────────────────────────── */

section[data-testid="stSidebar"] {{
    background-color: var(--cc-bg-secondary) !important;
    border-right: 1px solid var(--cc-border) !important;
    width: var(--cc-sidebar-width) !important;
    min-width: var(--cc-sidebar-width) !important;
    max-width: var(--cc-sidebar-width) !important;
}}

section[data-testid="stSidebar"] > div {{
    padding: var(--cc-space-5) var(--cc-space-4) !important;
}}

section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] .stText,
section[data-testid="stSidebar"] label {{
    color: var(--cc-text-primary) !important;
}}

/* Sidebar navigation items */
section[data-testid="stSidebar"] .stButton > button {{
    width: 100% !important;
    justify-content: flex-start !important;
    background: transparent !important;
    border: none !important;
    color: var(--cc-text-secondary) !important;
    padding: var(--cc-space-2) var(--cc-space-3) !important;
    border-radius: var(--cc-radius-md) !important;
    font-size: var(--cc-text-sm) !important;
    font-weight: var(--cc-weight-medium) !important;
    transition: all var(--cc-transition-fast) !important;
    text-align: left !important;
    gap: var(--cc-space-3) !important;
}}

section[data-testid="stSidebar"] .stButton > button:hover {{
    background-color: var(--cc-surface-hover) !important;
    color: var(--cc-text-primary) !important;
}}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
    background-color: var(--cc-accent) !important;
    color: var(--cc-text-inverse) !important;
}}

section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {{
    background-color: var(--cc-accent-hover) !important;
}}

/* Active navigation item */
section[data-testid="stSidebar"] .stButton > button[data-active="true"] {{
    background-color: var(--cc-accent-light) !important;
    color: var(--cc-accent) !important;
    font-weight: var(--cc-weight-semibold) !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Typography
   ───────────────────────────────────────────────────────────────── */

h1, h2, h3, h4, h5, h6 {{
    color: var(--cc-text-primary) !important;
    font-weight: var(--cc-weight-semibold) !important;
    line-height: var(--cc-leading-tight) !important;
    letter-spacing: -0.02em;
}}

h1 {{ font-size: var(--cc-text-4xl) !important; }}
h2 {{ font-size: var(--cc-text-3xl) !important; }}
h3 {{ font-size: var(--cc-text-2xl) !important; }}
h4 {{ font-size: var(--cc-text-xl) !important; }}
h5 {{ font-size: var(--cc-text-lg) !important; }}
h6 {{ font-size: var(--cc-text-base) !important; }}

p, span, div, label {{
    color: var(--cc-text-primary) !important;
    line-height: var(--cc-leading-normal) !important;
}}

/* Streamlit markdown text */
.stMarkdown, .stText {{
    color: var(--cc-text-primary) !important;
}}

/* Captions and muted text */
.stCaption, .stMarkdown small {{
    color: var(--cc-text-muted) !important;
    font-size: var(--cc-text-sm) !important;
}}

/* Code blocks */
code, pre {{
    font-family: var(--cc-font-mono) !important;
    font-size: var(--cc-text-sm) !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Buttons
   ───────────────────────────────────────────────────────────────── */

.stButton > button {{
    border-radius: var(--cc-radius-md) !important;
    font-weight: var(--cc-weight-medium) !important;
    font-size: var(--cc-text-sm) !important;
    padding: var(--cc-space-2) var(--cc-space-4) !important;
    transition: all var(--cc-transition-fast) !important;
    border: 1px solid transparent !important;
}}

/* Primary */
.stButton > button[kind="primary"] {{
    background-color: var(--cc-accent) !important;
    color: var(--cc-text-inverse) !important;
    border-color: var(--cc-accent) !important;
}}

.stButton > button[kind="primary"]:hover:not(:disabled) {{
    background-color: var(--cc-accent-hover) !important;
    border-color: var(--cc-accent-hover) !important;
    box-shadow: var(--cc-shadow-glow) !important;
}}

/* Secondary */
.stButton > button[kind="secondary"] {{
    background-color: var(--cc-surface) !important;
    color: var(--cc-text-primary) !important;
    border-color: var(--cc-border) !important;
}}

.stButton > button[kind="secondary"]:hover:not(:disabled) {{
    background-color: var(--cc-surface-hover) !important;
    border-color: var(--cc-border-accent) !important;
}}

/* Disabled */
.stButton > button:disabled {{
    opacity: 0.4 !important;
    cursor: not-allowed !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Inputs
   ───────────────────────────────────────────────────────────────── */

.stTextInput input,
.stNumberInput input,
.stSelectbox > div > div,
.stMultiSelect > div > div,
.stTextArea textarea {{
    background-color: var(--cc-surface) !important;
    border: 1px solid var(--cc-border) !important;
    border-radius: var(--cc-radius-md) !important;
    color: var(--cc-text-primary) !important;
    font-size: var(--cc-text-sm) !important;
    padding: var(--cc-space-2) var(--cc-space-3) !important;
    transition: all var(--cc-transition-fast) !important;
}}

.stTextInput input:focus,
.stNumberInput input:focus,
.stSelectbox > div > div:focus-within,
.stMultiSelect > div > div:focus-within,
.stTextArea textarea:focus {{
    border-color: var(--cc-accent) !important;
    box-shadow: 0 0 0 3px var(--cc-accent-light) !important;
    outline: none !important;
}}

.stTextInput label,
.stNumberInput label,
.stSelectbox label,
.stMultiSelect label,
.stTextArea label,
.stSlider label,
.stCheckbox label,
.stRadio label {{
    color: var(--cc-text-secondary) !important;
    font-size: var(--cc-text-sm) !important;
    font-weight: var(--cc-weight-medium) !important;
}}

/* Placeholder */
.stTextInput input::placeholder,
.stTextArea textarea::placeholder {{
    color: var(--cc-text-muted) !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Cards & Containers
   ───────────────────────────────────────────────────────────────── */

/* Metric cards */
[data-testid="stMetric"] {{
    background-color: var(--cc-surface) !important;
    border: 1px solid var(--cc-border) !important;
    border-radius: var(--cc-radius-lg) !important;
    padding: var(--cc-space-5) !important;
    box-shadow: var(--cc-shadow-sm) !important;
    transition: all var(--cc-transition-normal) !important;
}}

[data-testid="stMetric"]:hover {{
    border-color: var(--cc-border-accent) !important;
    box-shadow: var(--cc-shadow-md) !important;
}}

[data-testid="stMetric"] label {{
    color: var(--cc-text-secondary) !important;
    font-size: var(--cc-text-sm) !important;
    font-weight: var(--cc-weight-medium) !important;
}}

[data-testid="stMetric"] [data-testid="stMetricValue"] {{
    color: var(--cc-text-primary) !important;
    font-size: var(--cc-text-2xl) !important;
    font-weight: var(--cc-weight-bold) !important;
    font-family: var(--cc-font-mono) !important;
}}

[data-testid="stMetric"] [data-testid="stMetricDelta"] {{
    font-size: var(--cc-text-sm) !important;
    font-weight: var(--cc-weight-medium) !important;
}}

/* Generic card-like containers */
.stContainer, .stExpander {{
    background-color: var(--cc-surface) !important;
    border: 1px solid var(--cc-border) !important;
    border-radius: var(--cc-radius-lg) !important;
}}

/* Expander */
.stExpander {{
    border-radius: var(--cc-radius-lg) !important;
    overflow: hidden !important;
}}

.stExpander summary {{
    background-color: var(--cc-surface) !important;
    border-bottom: 1px solid var(--cc-border) !important;
    padding: var(--cc-space-3) var(--cc-space-4) !important;
    font-weight: var(--cc-weight-medium) !important;
    color: var(--cc-text-primary) !important;
}}

.stExpander summary:hover {{
    background-color: var(--cc-surface-hover) !important;
}}

.stExpander div[data-testid="stExpanderDetails"] {{
    padding: var(--cc-space-4) !important;
}}

/* ─────────────────────────────────────────────────────────────────
   DataFrames & Tables
   ───────────────────────────────────────────────────────────────── */

.stDataFrame {{
    background-color: var(--cc-surface) !important;
    border: 1px solid var(--cc-border) !important;
    border-radius: var(--cc-radius-lg) !important;
    overflow: hidden !important;
}}

.stDataFrame table {{
    color: var(--cc-text-primary) !important;
}}

.stDataFrame th {{
    background-color: var(--cc-bg-secondary) !important;
    color: var(--cc-text-secondary) !important;
    font-weight: var(--cc-weight-semibold) !important;
    font-size: var(--cc-text-sm) !important;
    padding: var(--cc-space-3) var(--cc-space-4) !important;
    border-bottom: 1px solid var(--cc-border) !important;
    text-align: left !important;
}}

.stDataFrame td {{
    padding: var(--cc-space-3) var(--cc-space-4) !important;
    border-bottom: 1px solid var(--cc-border) !important;
    font-size: var(--cc-text-sm) !important;
}}

.stDataFrame tr:last-child td {{
    border-bottom: none !important;
}}

.stDataFrame tr:hover td {{
    background-color: var(--cc-surface-hover) !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Tabs
   ───────────────────────────────────────────────────────────────── */

.stTabs [data-baseweb="tab-list"] {{
    background-color: var(--cc-surface) !important;
    border-radius: var(--cc-radius-lg) !important;
    padding: var(--cc-space-1) !important;
    border: 1px solid var(--cc-border) !important;
    gap: var(--cc-space-1) !important;
}}

.stTabs [data-baseweb="tab"] {{
    background-color: transparent !important;
    color: var(--cc-text-secondary) !important;
    border-radius: var(--cc-radius-md) !important;
    padding: var(--cc-space-2) var(--cc-space-4) !important;
    font-weight: var(--cc-weight-medium) !important;
    font-size: var(--cc-text-sm) !important;
    transition: all var(--cc-transition-fast) !important;
}}

.stTabs [data-baseweb="tab"]:hover {{
    color: var(--cc-text-primary) !important;
    background-color: var(--cc-surface-hover) !important;
}}

.stTabs [data-baseweb="tab"][aria-selected="true"] {{
    background-color: var(--cc-accent-light) !important;
    color: var(--cc-accent) !important;
    font-weight: var(--cc-weight-semibold) !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Progress Bar
   ───────────────────────────────────────────────────────────────── */

.stProgress > div > div > div {{
    background-color: var(--cc-accent) !important;
    border-radius: var(--cc-radius-full) !important;
}}

.stProgress > div > div {{
    background-color: var(--cc-bg-secondary) !important;
    border-radius: var(--cc-radius-full) !important;
    height: 6px !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Alerts & Status
   ───────────────────────────────────────────────────────────────── */

.stAlert {{
    border-radius: var(--cc-radius-lg) !important;
    border: 1px solid !important;
    padding: var(--cc-space-4) !important;
}}

.stAlert[data-baseweb="notification"][kind="success"] {{
    background-color: var(--cc-success-light) !important;
    border-color: var(--cc-success) !important;
    color: var(--cc-success) !important;
}}

.stAlert[data-baseweb="notification"][kind="error"] {{
    background-color: var(--cc-danger-light) !important;
    border-color: var(--cc-danger) !important;
    color: var(--cc-danger) !important;
}}

.stAlert[data-baseweb="notification"][kind="warning"] {{
    background-color: var(--cc-warning-light) !important;
    border-color: var(--cc-warning) !important;
    color: var(--cc-warning) !important;
}}

.stAlert[data-baseweb="notification"][kind="info"] {{
    background-color: var(--cc-accent-light) !important;
    border-color: var(--cc-accent) !important;
    color: var(--cc-accent) !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Custom Component Classes
   ───────────────────────────────────────────────────────────────── */

/* Section Header */
.cc-section-header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--cc-space-4);
    margin-bottom: var(--cc-space-5);
    padding-bottom: var(--cc-space-3);
    border-bottom: 1px solid var(--cc-border);
}}

.cc-section-header__title {{
    font-size: var(--cc-text-xl) !important;
    font-weight: var(--cc-weight-semibold) !important;
    color: var(--cc-text-primary) !important;
    margin: 0 !important;
}}

.cc-section-header__description {{
    font-size: var(--cc-text-sm) !important;
    color: var(--cc-text-muted) !important;
    margin: var(--cc-space-1) 0 0 0 !important;
}}

/* Metric Card Grid */
.cc-metric-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: var(--cc-space-4);
    margin-bottom: var(--cc-space-6);
}}

.cc-metric-card {{
    background: var(--cc-surface);
    border: 1px solid var(--cc-border);
    border-radius: var(--cc-radius-lg);
    padding: var(--cc-space-5);
    transition: all var(--cc-transition-normal);
}}

.cc-metric-card:hover {{
    border-color: var(--cc-border-accent);
    box-shadow: var(--cc-shadow-md);
}}

.cc-metric-card__label {{
    font-size: var(--cc-text-sm);
    font-weight: var(--cc-weight-medium);
    color: var(--cc-text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: var(--cc-space-2);
}}

.cc-metric-card__value {{
    font-size: var(--cc-text-3xl);
    font-weight: var(--cc-weight-bold);
    color: var(--cc-text-primary);
    font-family: var(--cc-font-mono);
    line-height: var(--cc-leading-tight);
    margin-bottom: var(--cc-space-1);
}}

.cc-metric-card__description {{
    font-size: var(--cc-text-xs);
    color: var(--cc-text-muted);
}}

/* Status Badge */
.cc-badge {{
    display: inline-flex;
    align-items: center;
    gap: var(--cc-space-1);
    padding: var(--cc-space-1) var(--cc-space-2);
    border-radius: var(--cc-radius-full);
    font-size: var(--cc-text-xs);
    font-weight: var(--cc-weight-semibold);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}}

.cc-badge--success {{
    background-color: var(--cc-success-light);
    color: var(--cc-success);
}}

.cc-badge--warning {{
    background-color: var(--cc-warning-light);
    color: var(--cc-warning);
}}

.cc-badge--danger {{
    background-color: var(--cc-danger-light);
    color: var(--cc-danger);
}}

.cc-badge--running {{
    background-color: var(--cc-accent-light);
    color: var(--cc-accent);
    animation: cc-pulse 2s ease-in-out infinite;
}}

.cc-badge--neutral {{
    background-color: var(--cc-bg-secondary);
    color: var(--cc-text-muted);
}}

@keyframes cc-pulse {{
    0%, 100% {{ opacity: 1; }}
    50% {{ opacity: 0.6; }}
}}

/* Empty State */
.cc-empty-state {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: var(--cc-space-8) var(--cc-space-6);
    text-align: center;
    background: var(--cc-surface);
    border: 1px solid var(--cc-border);
    border-radius: var(--cc-radius-xl);
}}

.cc-empty-state__icon {{
    width: 64px;
    height: 64px;
    margin-bottom: var(--cc-space-4);
    opacity: 0.4;
}}

.cc-empty-state__title {{
    font-size: var(--cc-text-xl);
    font-weight: var(--cc-weight-semibold);
    color: var(--cc-text-primary);
    margin: 0 0 var(--cc-space-2) 0;
}}

.cc-empty-state__description {{
    font-size: var(--cc-text-base);
    color: var(--cc-text-secondary);
    margin: 0 0 var(--cc-space-5) 0;
    max-width: 360px;
    line-height: var(--cc-leading-relaxed);
}}

/* Error State */
.cc-error-state {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: var(--cc-space-6);
    text-align: center;
    background: var(--cc-danger-light);
    border: 1px solid var(--cc-danger);
    border-radius: var(--cc-radius-lg);
}}

.cc-error-state__title {{
    font-size: var(--cc-text-lg);
    font-weight: var(--cc-weight-semibold);
    color: var(--cc-danger);
    margin: 0 0 var(--cc-space-2) 0;
}}

.cc-error-state__description {{
    font-size: var(--cc-text-base);
    color: var(--cc-text-primary);
    margin: 0 0 var(--cc-space-4) 0;
}}

.cc-error-state__details {{
    background: var(--cc-bg);
    border: 1px solid var(--cc-border);
    border-radius: var(--cc-radius-md);
    padding: var(--cc-space-3);
    font-family: var(--cc-font-mono);
    font-size: var(--cc-text-xs);
    color: var(--cc-text-secondary);
    text-align: left;
    max-width: 600px;
    overflow-x: auto;
}}

/* Loading State */
.cc-loading-state {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: var(--cc-space-8);
    gap: var(--cc-space-4);
}}

.cc-loading-spinner {{
    width: 32px;
    height: 32px;
    border: 3px solid var(--cc-border);
    border-top-color: var(--cc-accent);
    border-radius: 50%;
    animation: cc-spin 0.8s linear infinite;
}}

@keyframes cc-spin {{
    to {{ transform: rotate(360deg); }}
}}

.cc-loading-state__text {{
    font-size: var(--cc-text-base);
    color: var(--cc-text-secondary);
}}

.cc-loading-state__steps {{
    display: flex;
    flex-direction: column;
    gap: var(--cc-space-2);
    font-size: var(--cc-text-sm);
    color: var(--cc-text-muted);
}}

.cc-loading-state__step {{
    display: flex;
    align-items: center;
    gap: var(--cc-space-2);
}}

.cc-loading-state__step::before {{
    content: "";
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--cc-border);
    animation: cc-step-pulse 1.5s ease-in-out infinite;
}}

.cc-loading-state__step--active::before {{
    background: var(--cc-accent);
    animation: cc-step-pulse 1s ease-in-out infinite;
}}

@keyframes cc-step-pulse {{
    0%, 100% {{ opacity: 0.4; transform: scale(1); }}
    50% {{ opacity: 1; transform: scale(1.2); }}
}}

/* Evidence Card */
.cc-evidence-card {{
    background: var(--cc-surface);
    border: 1px solid var(--cc-border);
    border-radius: var(--cc-radius-md);
    padding: var(--cc-space-4);
    margin-bottom: var(--cc-space-3);
    transition: all var(--cc-transition-fast);
}}

.cc-evidence-card:hover {{
    border-color: var(--cc-border-accent);
}}

.cc-evidence-card__header {{
    display: flex;
    align-items: center;
    gap: var(--cc-space-3);
    margin-bottom: var(--cc-space-3);
    flex-wrap: wrap;
}}

.cc-evidence-card__agent {{
    font-family: var(--cc-font-mono);
    font-size: var(--cc-text-xs);
    font-weight: var(--cc-weight-semibold);
    padding: var(--cc-space-1) var(--cc-space-2);
    border-radius: var(--cc-radius-full);
    background: var(--cc-bg-secondary);
    color: var(--cc-text-secondary);
}}

.cc-evidence-card__signal {{
    font-size: var(--cc-text-xs);
    font-weight: var(--cc-weight-semibold);
}}

.cc-evidence-card__signal--contaminated {{ color: var(--cc-signal-contaminated); }}
.cc-evidence-card__signal--clean {{ color: var(--cc-signal-clean); }}
.cc-evidence-card__signal--inconclusive {{ color: var(--cc-signal-inconclusive); }}

.cc-evidence-card__description {{
    font-size: var(--cc-text-sm);
    color: var(--cc-text-primary);
    margin-bottom: var(--cc-space-2);
    line-height: var(--cc-leading-relaxed);
}}

.cc-evidence-card__detail {{
    font-family: var(--cc-font-mono);
    font-size: var(--cc-text-xs);
    color: var(--cc-text-muted);
    background: var(--cc-bg);
    border: 1px solid var(--cc-border);
    border-radius: var(--cc-radius-sm);
    padding: var(--cc-space-3);
    overflow-x: auto;
}}

.cc-evidence-card__artifact {{
    font-size: var(--cc-text-xs);
    color: var(--cc-text-muted);
    font-family: var(--cc-font-mono);
    margin-top: var(--cc-space-2);
}}

/* Model Card */
.cc-model-card {{
    background: var(--cc-surface);
    border: 1px solid var(--cc-border);
    border-radius: var(--cc-radius-lg);
    padding: var(--cc-space-5);
    transition: all var(--cc-transition-normal);
}}

.cc-model-card:hover {{
    border-color: var(--cc-border-accent);
    box-shadow: var(--cc-shadow-md);
}}

.cc-model-card__header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: var(--cc-space-4);
}}

.cc-model-card__name {{
    font-size: var(--cc-text-lg);
    font-weight: var(--cc-weight-semibold);
    color: var(--cc-text-primary);
}}

.cc-model-card__provider {{
    font-size: var(--cc-text-sm);
    color: var(--cc-text-secondary);
}}

.cc-model-card__config {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: var(--cc-space-4);
    margin-top: var(--cc-space-4);
    padding-top: var(--cc-space-4);
    border-top: 1px solid var(--cc-border);
}}

.cc-model-card__config-item {{
    display: flex;
    flex-direction: column;
    gap: var(--cc-space-1);
}}

.cc-model-card__config-label {{
    font-size: var(--cc-text-xs);
    color: var(--cc-text-muted);
    text-transform: uppercase;
    letter-spacing: 0.05em;
}}

.cc-model-card__config-value {{
    font-family: var(--cc-font-mono);
    font-size: var(--cc-text-sm);
    color: var(--cc-text-primary);
}}

/* Chart Card */
.cc-chart-card {{
    background: var(--cc-surface);
    border: 1px solid var(--cc-border);
    border-radius: var(--cc-radius-lg);
    padding: var(--cc-space-5);
}}

.cc-chart-card__header {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: var(--cc-space-4);
}}

.cc-chart-card__title {{
    font-size: var(--cc-text-lg);
    font-weight: var(--cc-weight-semibold);
    color: var(--cc-text-primary);
    margin: 0 !important;
}}

/* ─────────────────────────────────────────────────────────────────
   Scrollbar
   ───────────────────────────────────────────────────────────────── */

::-webkit-scrollbar {{
    width: 8px;
    height: 8px;
}}

::-webkit-scrollbar-track {{
    background: var(--cc-bg);
}}

::-webkit-scrollbar-thumb {{
    background: var(--cc-border);
    border-radius: var(--cc-radius-full);
}}

::-webkit-scrollbar-thumb:hover {{
    background: var(--cc-border-accent);
}}

/* ─────────────────────────────────────────────────────────────────
   Selection
   ───────────────────────────────────────────────────────────────── */

::selection {{
    background: var(--cc-accent-light);
    color: var(--cc-text-primary);
}}
"""


# ──────────────────────────────────────────────────────────────────────
# Injection
# ──────────────────────────────────────────────────────────────────────

def inject_theme() -> None:
    """Inject the design system CSS into the Streamlit app."""
    st.html(f"<style>{_build_css()}</style>")


def get_theme() -> Theme:
    """Get the theme instance for programmatic access."""
    return Theme


__all__ = ["Theme", "inject_theme", "get_theme"]