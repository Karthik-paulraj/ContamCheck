"""Verdict construction (Phase 4 of the workflow)."""

from __future__ import annotations

from contamcheck.agents.orchestrator.consensus import weighted_consensus
from contamcheck.models.config import AuditConfig
from contamcheck.models.scores import AggregateScore, AgentScore
from contamcheck.models.verdict import Verdict


def build_verdict(
    agg: AggregateScore,
    scores: list[AgentScore],
    config: AuditConfig,
    *,
    fdr_applied: bool = False,
    refinement_rounds: int = 0,
    consensus_type: str = "weighted",
) -> Verdict:
    """Turn one example's aggregate + agent scores into a final verdict.

    ``is_contaminated`` follows the weighted consensus (>= 0.5 of confidence
    flagging) AND the aggregate probability crossing the threshold. When FDR was
    applied, an example whose q-value exceeds the FDR alpha is demoted.
    """
    flag, dissent, w_flag = weighted_consensus(scores)
    probability = agg.aggregate_probability

    is_contaminated = w_flag >= 0.5 and probability >= config.threshold

    if fdr_applied and config.fdr:
        q = agg.fdr_q
        if q is not None and q > config.fdr_alpha and is_contaminated:
            is_contaminated = False

    return Verdict(
        example_id=agg.example_id,
        is_contaminated=is_contaminated,
        probability=probability,
        confidence_interval=(agg.conf_lower, agg.conf_upper),
        supporting_agents=flag,
        dissenting_agents=dissent,
        consensus=consensus_type,
        refinement_rounds=refinement_rounds,
        evidence_trail=[ev for s in scores for ev in s.evidence],
    )
