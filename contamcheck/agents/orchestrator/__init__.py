"""Orchestrator: consensus, verdicts, refinement loop, and report assembly."""

from __future__ import annotations

from contamcheck.agents.orchestrator.consensus import (
    detect_contested,
    majority_vote,
    weighted_consensus,
)
from contamcheck.agents.orchestrator.evaluator_optimizer import refine_contested
from contamcheck.agents.orchestrator.report import build_report
from contamcheck.agents.orchestrator.verdict import build_verdict

__all__ = [
    "build_report",
    "build_verdict",
    "detect_contested",
    "majority_vote",
    "refine_contested",
    "weighted_consensus",
]
