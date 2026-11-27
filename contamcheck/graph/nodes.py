"""The nine LangGraph nodes that implement the audit workflow."""

from __future__ import annotations

from collections import defaultdict

import numpy as np

from contamcheck.agents import build_agents
from contamcheck.agents.orchestrator.consensus import detect_contested
from contamcheck.agents.orchestrator.evaluator_optimizer import refine_contested
from contamcheck.agents.orchestrator.report import build_report
from contamcheck.agents.orchestrator.verdict import build_verdict
from contamcheck.agents.verifier.agent import aggregate_example, validation_stats
from contamcheck.agents.verifier.statistics import bh_fdr
from contamcheck.graph.state import ContamState
from contamcheck.models.scores import AgentScore


def group_scores(scores: list[AgentScore]) -> dict[str, list[AgentScore]]:
    """Flatten agent results into ``example_id -> [AgentScore]``."""
    grouped: dict[str, list[AgentScore]] = defaultdict(list)
    for s in scores:
        grouped[s.example_id].append(s)
    return dict(grouped)


def validate_input(state: ContamState) -> dict:
    """Phase 1 — schema-check examples; malformed ones are dropped."""
    from contamcheck.utils.validate import validate_example

    examples, errors = [], []
    for ex in state["benchmark"].examples:
        result = validate_example(ex)
        if result.ok:
            examples.append(ex)
        else:
            errors.append({"id": ex.id, "error": "; ".join(result.errors)})
    state["ctx"].validation_errors = errors
    return {"examples": examples, "ctx": state["ctx"]}


def _agent_node(state: ContamState, family: str) -> dict:
    ctx = state["ctx"]
    agents = [a for a in build_agents(ctx) if a.family == family]
    results: list[AgentScore] = []
    for agent in agents:
        results.extend(agent.run(state["examples"]))
    return {"agent_results": results}


def membership_node(state: ContamState) -> dict:
    return _agent_node(state, "membership")


def perturbation_node(state: ContamState) -> dict:
    return _agent_node(state, "perturbation")


def provenance_node(state: ContamState) -> dict:
    return _agent_node(state, "provenance")


def statistical_verifier_node(state: ContamState) -> dict:
    """Phase 3 — build the clean validation null, then aggregate each example."""
    ctx = state["ctx"]
    config = state["config"]

    # Score the known-clean validation set with the same active agents to build
    # each agent's null distribution (mu, sigma) over *normalized* scores.
    agents = build_agents(ctx)
    val_scores: list[AgentScore] = []
    if ctx.validation and ctx.validation.examples:
        for agent in agents:
            val_scores.extend(agent.run(ctx.validation.examples))
    stats = validation_stats(val_scores)

    grouped = group_scores(state["agent_results"])
    aggregates = [
        aggregate_example(eid, scores, stats, config)
        for eid, scores in sorted(grouped.items())
    ]
    return {"aggregate_results": aggregates}


def fdr_reaggregate_node(state: ContamState) -> dict:
    """Apply Benjamini-Hochberg FDR control across all examples' raw p-values."""
    aggs = state["aggregate_results"]
    if not aggs:
        return {"fdr_applied": True}
    ps = np.array([a.raw_p for a in aggs], dtype=float)
    qs = bh_fdr(ps)
    for agg, q in zip(aggs, qs):
        agg.fdr_q = float(q)
    return {"aggregate_results": aggs, "fdr_applied": True}


def verdict_node(state: ContamState) -> dict:
    """Phase 4 — weighted-consensus verdicts + contested-example detection.

    On later refinement-loop passes, verdicts that already went through the
    evaluator-optimizer (``refinement_rounds > 0``) are *preserved* rather than
    rebuilt — the refinements (strict n-gram rulings, honest inconclusive marks)
    must survive. Examples still unresolved keep the loop going until the bound.
    """
    config = state["config"]
    grouped = group_scores(state["agent_results"])
    existing = {v.example_id: v for v in state["verdicts"]}
    verdicts = []
    contested_ids = []
    for agg in state["aggregate_results"]:
        scores = grouped.get(agg.example_id, [])
        prior = existing.get(agg.example_id)
        if prior is not None and prior.refinement_rounds > 0:
            v = prior
            if v.is_contaminated is None:
                contested_ids.append(v.example_id)
        else:
            v = build_verdict(agg, scores, config, fdr_applied=state["fdr_applied"])
            if detect_contested(agg, scores, config):
                contested_ids.append(v.example_id)
        verdicts.append(v)
    return {"verdicts": verdicts, "contested_ids": contested_ids}


def evaluator_optimizer_node(state: ContamState) -> dict:
    """Re-examine contested examples with stricter signals, then rebuild verdicts."""
    config = state["config"]
    ctx = state["ctx"]
    grouped = group_scores(state["agent_results"])
    aggs_by = {a.example_id: a for a in state["aggregate_results"]}
    verdicts_by = {v.example_id: v for v in state["verdicts"]}

    contested = [v for v in state["verdicts"] if v.example_id in state["contested_ids"]]
    if not contested:
        return {"verdicts": state["verdicts"], "refinement_iteration": 1}

    refined = refine_contested(contested, grouped, aggs_by, ctx, config)
    merged = {v.example_id: v for v in state["verdicts"]}
    for v in refined:
        merged[v.example_id] = v

    # Examples the loop has exhausted stay contested until the loop bound.
    still = [vid for vid in state["contested_ids"] if merged[vid].is_contaminated is None]
    return {"verdicts": list(merged.values()), "contested_ids": still,
            "refinement_iteration": 1}


def report_node(state: ContamState) -> dict:
    """Assemble the final ContaminationReport."""
    report = build_report(
        benchmark_name=state["benchmark"].name,
        model_name=state["config"].model_name,
        backend=state["config"].backend,
        config=state["config"],
        verdicts=state["verdicts"],
        scores_by_example=group_scores(state["agent_results"]),
        aggregates=state["aggregate_results"],
        metadata={"validation_errors": getattr(state["ctx"], "validation_errors", [])},
    )
    return {"report": report}
