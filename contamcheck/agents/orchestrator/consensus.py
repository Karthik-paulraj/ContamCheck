"""Conflict resolution across agent signals (orchestrator-workers pattern)."""

from __future__ import annotations

from contamcheck.models.config import AuditConfig
from contamcheck.models.scores import AggregateScore, AgentScore

SCORE_THRESHOLD = 0.5


def usable(scores: list[AgentScore]) -> list[AgentScore]:
    return [s for s in scores if s.confidence > 0]


def flagging_dissenting(scores: list[AgentScore]) -> tuple[list[str], list[str]]:
    """Agent names flagging contamination vs those dissenting (usable signals only)."""
    flag = [s.agent for s in usable(scores) if s.score >= SCORE_THRESHOLD]
    dissent = [s.agent for s in usable(scores) if s.score < SCORE_THRESHOLD]
    return flag, dissent


def weighted_consensus(scores: list[AgentScore]) -> tuple[list[str], list[str], float]:
    """(flagging, dissenting, weighted flagging fraction).

    ``w_flag`` = sum of confidences of flagging agents / sum of all usable
    confidences. In [0, 1]; >= 0.5 means the confident agents lean contaminated.
    """
    flag, dissent = flagging_dissenting(scores)
    usable_scores = usable(scores)
    total_w = sum(s.confidence for s in usable_scores)
    if total_w <= 0:
        return flag, dissent, 0.0
    w_flag = sum(s.confidence for s in usable_scores if s.agent in flag) / total_w
    return flag, dissent, w_flag


def majority_vote(scores: list[AgentScore]) -> float:
    """Fraction of usable agents that flag contamination (unweighted)."""
    usable_scores = usable(scores)
    if not usable_scores:
        return 0.0
    return sum(1 for s in usable_scores if s.score >= SCORE_THRESHOLD) / len(usable_scores)


def detect_contested(
    agg: AggregateScore,
    scores: list[AgentScore],
    config: AuditConfig,
) -> bool:
    """Whether a verdict needs a refinement round.

    Contested when: the aggregate signal is inconclusive, the confidence interval
    straddles the threshold, or the flagging/dissenting vote is near-tied. A
    clean example with low probability and a high (mid-band) combined p is NOT
    contested — it is simply consistent with the clean null.
    """
    if agg.signal == "inconclusive":
        return True
    if agg.conf_lower < config.threshold < agg.conf_upper:
        return True
    flag, dissent = flagging_dissenting(scores)
    if abs(len(flag) - len(dissent)) <= 1:
        return True
    return False
