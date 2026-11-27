"""LangGraph state schema for the contamination-audit workflow."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from contamcheck.models.benchmark import Benchmark, BenchmarkExample
from contamcheck.models.config import AuditConfig
from contamcheck.models.report import ContaminationReport
from contamcheck.models.scores import AgentScore, AggregateScore
from contamcheck.models.verdict import Verdict


class ContamState(TypedDict):
    """The shared state threaded through the audit graph.

    ``agent_results`` uses a list-concatenation reducer so the three parallel
    agent-family branches (membership / perturbation / provenance) can each
    append their scores; aggregation always groups by ``example_id`` so the
    merge order never matters. ``refinement_iteration`` increments each pass of
    the evaluator-optimizer loop.
    """

    benchmark: Benchmark
    config: AuditConfig
    ctx: Any  # AgentContext — shared read-only resources, never serialized
    examples: list[BenchmarkExample]
    agent_results: Annotated[list[AgentScore], operator.add]
    aggregate_results: list[AggregateScore]
    verdicts: list[Verdict]
    contested_ids: list[str]
    refinement_iteration: Annotated[int, operator.add]
    fdr_applied: bool
    report: ContaminationReport | None


def default_state(benchmark: Benchmark, config: AuditConfig, ctx: Any) -> ContamState:
    return {
        "benchmark": benchmark,
        "config": config,
        "ctx": ctx,
        "examples": benchmark.examples,
        "agent_results": [],
        "aggregate_results": [],
        "verdicts": [],
        "contested_ids": [],
        "refinement_iteration": 0,
        "fdr_applied": False,
        "report": None,
    }
