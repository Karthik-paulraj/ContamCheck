"""LangGraph workflow: fan-out, conditional FDR edge, bounded refinement loop."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from contamcheck.graph import nodes as N
from contamcheck.graph.state import ContamState


def _needs_fdr(state: ContamState) -> str:
    """Run FDR control once, before the verdict pass, when enabled."""
    if state["config"].fdr and not state["fdr_applied"]:
        return "fdr_reaggregate"
    return "verdict"


def _needs_refinement(state: ContamState) -> str:
    """Loop contested examples through the evaluator-optimizer while budget lasts."""
    if state["contested_ids"] and state["refinement_iteration"] < state["config"].max_refinement_rounds:
        return "evaluator_optimizer"
    return "report"


def build_graph():
    """Compile the contamination-audit workflow graph.

    Layout::

        START -> validate -> (membership | perturbation | provenance)
                  all three -> verifier -> [fdr] -> verdict -> [evaluator_optimizer loop] -> report -> END
    """
    g = StateGraph(ContamState)
    g.add_node("validate", N.validate_input)
    g.add_node("membership", N.membership_node)
    g.add_node("perturbation", N.perturbation_node)
    g.add_node("provenance", N.provenance_node)
    g.add_node("verifier", N.statistical_verifier_node)
    g.add_node("fdr", N.fdr_reaggregate_node)
    g.add_node("verdict", N.verdict_node)
    g.add_node("evaluator_optimizer", N.evaluator_optimizer_node)
    g.add_node("report", N.report_node)

    g.add_edge(START, "validate")

    # Three independent agent-family branches.
    g.add_edge("validate", "membership")
    g.add_edge("validate", "perturbation")
    g.add_edge("validate", "provenance")

    # Verifier waits for all three branches to merge their scores.
    g.add_edge("membership", "verifier")
    g.add_edge("perturbation", "verifier")
    g.add_edge("provenance", "verifier")

    g.add_conditional_edges(
        "verifier",
        _needs_fdr,
        {"fdr_reaggregate": "fdr", "verdict": "verdict"},
    )
    g.add_edge("fdr", "verdict")

    g.add_conditional_edges(
        "verdict",
        _needs_refinement,
        {"evaluator_optimizer": "evaluator_optimizer", "report": "report"},
    )
    g.add_edge("evaluator_optimizer", "verdict")  # refinement loop

    g.add_edge("report", END)
    return g.compile()
