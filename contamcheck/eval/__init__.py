"""Evaluation harness: synthetic contamination injection + metrics."""

from __future__ import annotations

from contamcheck.eval.harness import EvaluationHarness, summarize
from contamcheck.eval.metrics import EvalMetrics

__all__ = ["EvalMetrics", "EvaluationHarness", "summarize"]
