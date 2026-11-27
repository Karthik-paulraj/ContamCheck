"""Evaluator-optimizer: resolve contested verdicts with stricter signals.

Contested examples (inconclusive signal, straddling CI, near-tied vote) get a
second look with tighter criteria before a final call:
  1. a strict n-gram confirmation based on the longest contiguous matched run;
  2. an optional LLM judge when a real chat backend is configured;
  3. if the example is still contested after the configured number of rounds,
     the verdict is marked inconclusive (``is_contaminated=None``) rather than
     guessed.
"""

from __future__ import annotations

from contamcheck.agents.base import AgentContext
from contamcheck.agents.orchestrator.consensus import detect_contested
from contamcheck.agents.orchestrator.verdict import build_verdict
from contamcheck.models.config import AuditConfig
from contamcheck.models.scores import AggregateScore, AgentScore
from contamcheck.models.verdict import Verdict


def _ngram_coverage(scores: list[AgentScore]) -> float | None:
    """Longest contiguous matched run / total n-grams, from the n-gram evidence."""
    for s in scores:
        if s.agent == "n_gram" and s.evidence:
            detail = s.evidence[0].detail
            longest = detail.get("longest_run", 0)
            total = detail.get("total", 0)
            if total:
                return longest / total
    return None


def _llm_judge(ctx: AgentContext, verdict: Verdict, scores: list[AgentScore]) -> str | None:
    """Ask a real LLM (not the simulator) to adjudicate with the evidence trail."""
    backend = ctx.backend
    if backend.backend_name == "simulator":
        return None
    lines = [
        f"Example {verdict.example_id}. Aggregate probability {verdict.probability:.2f}.",
        "Agent signals:",
    ]
    for s in scores:
        lines.append(f"  {s.agent}: {s.score:.2f} (confidence {s.confidence:.2f})")
    lines.append("Respond with exactly: contaminated, clean, or inconclusive.")
    answer = backend.generate("\n".join(lines))
    if not answer:
        return None
    a = answer.strip().casefold()
    for word in ("contaminated", "clean", "inconclusive"):
        if word in a:
            return word
    return None


def refine_contested(
    contested_verdicts: list[Verdict],
    scores_by_example: dict[str, list[AgentScore]],
    aggs_by_example: dict[str, AggregateScore],
    ctx: AgentContext,
    config: AuditConfig,
) -> list[Verdict]:
    """Apply one refinement pass; the workflow loops until contested examples are
    resolved or ``max_refinement_rounds`` is exhausted."""
    refined: list[Verdict] = []
    for v in contested_verdicts:
        scores = scores_by_example.get(v.example_id, [])
        agg = aggs_by_example.get(v.example_id)
        coverage = _ngram_coverage(scores)

        is_contaminated = v.is_contaminated
        round_count = v.refinement_rounds + 1

        if coverage is not None:
            # Strict rule: a very long verbatim run strongly confirms contamination;
            # a negligible run on an otherwise-wavering example clears it.
            if coverage >= 0.8:
                is_contaminated = True
            elif coverage <= 0.2 and v.probability < config.threshold:
                is_contaminated = False

        judge = _llm_judge(ctx, v, scores)
        if judge == "contaminated":
            is_contaminated = True
        elif judge == "clean":
            is_contaminated = False
        # "inconclusive" from the judge keeps whatever we have.

        still_contested = (
            is_contaminated is None or (agg is not None and detect_contested(agg, scores, config))
        )
        if still_contested and round_count >= config.max_refinement_rounds:
            is_contaminated = None  # honestly inconclusive

        refined.append(
            Verdict(
                example_id=v.example_id,
                is_contaminated=is_contaminated,
                probability=v.probability,
                confidence_interval=v.confidence_interval,
                supporting_agents=v.supporting_agents,
                dissenting_agents=v.dissenting_agents,
                consensus="refined",
                refinement_rounds=round_count,
                evidence_trail=v.evidence_trail,
            )
        )
    return refined
