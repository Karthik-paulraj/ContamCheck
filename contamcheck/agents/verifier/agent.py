"""Statistical verifier: aggregate per-agent signals into per-example aggregates.

Every agent's normalized score is z-scored against the *known-clean* validation
distribution for that agent (its null), converted to a one-sided p-value, then
combined with Fisher and weighted-Stouffer methods into a single aggregate
contamination probability with a t-confidence interval.
"""

from __future__ import annotations

import numpy as np

from contamcheck.agents.verifier.statistics import (
    fisher_combine,
    one_sided_upper_p,
    stouffer_combine,
    t_interval,
    weighted_mean,
    z_score,
)
from contamcheck.models.config import AuditConfig
from contamcheck.models.scores import (
    SIGNAL_CLEAN,
    SIGNAL_CONTAMINATED,
    SIGNAL_INCONCLUSIVE,
    AgentScore,
    AggregateScore,
)

_ALPHA = 0.05


def validation_stats(scores: list[AgentScore]) -> dict[str, tuple[float, float]]:
    """Per-agent ``(mu, sigma)`` over known-clean validation scores (the null).

    Zero-confidence (degraded) signals are excluded so they don't skew the null.
    Agents with too few usable samples fall back to a (0.5, 0.15) flat prior.
    """
    by_agent: dict[str, list[float]] = {}
    for s in scores:
        if s.confidence <= 0:
            continue
        by_agent.setdefault(s.agent, []).append(s.score)

    stats: dict[str, tuple[float, float]] = {}
    for agent, vals in by_agent.items():
        arr = np.asarray(vals, dtype=float)
        if len(arr) >= 2:
            stats[agent] = (float(np.mean(arr)), float(np.std(arr)))
        else:
            stats[agent] = (0.5, 0.15)
    return stats


def aggregate_example(
    example_id: str,
    scores: list[AgentScore],
    stats: dict[str, tuple[float, float]],
    config: AuditConfig,
) -> AggregateScore:
    """Combine one example's agent scores into an AggregateScore."""
    if not scores:
        return AggregateScore(example_id=example_id)

    agent_scores: dict[str, float] = {}
    per_agent_p: dict[str, float] = {}
    zs: list[float] = []
    weights: list[float] = []
    used_scores: list[float] = []

    for s in scores:
        agent_scores[s.agent] = s.score
        if s.confidence <= 0:
            continue  # degraded signals don't enter the test
        mu, sigma = stats.get(s.agent, (0.5, 0.15))
        z = z_score(s.score, mu, sigma)
        zs.append(z)
        weights.append(s.confidence)
        per_agent_p[s.agent] = one_sided_upper_p(z)
        used_scores.append(s.score)

    if zs:
        combined_p = fisher_combine(np.array(list(per_agent_p.values())))
        combined_z = stouffer_combine(np.array(zs), np.array(weights))
        probability = weighted_mean(np.array(used_scores), np.array(weights))
        lo, hi = t_interval(np.array(used_scores), config.confidence_level)
    else:
        combined_p, combined_z = 1.0, 0.0
        probability = float(np.mean(agent_scores.values())) if agent_scores else 0.5
        lo, hi = 0.0, 1.0

    if probability >= config.threshold and combined_p < _ALPHA:
        # Aggregate probability above threshold AND statistically significant
        # deviation above the clean null -> strong contamination signal.
        signal = SIGNAL_CONTAMINATED
    elif probability < config.threshold:
        # Aggregate probability below threshold: consistent with the clean null.
        signal = SIGNAL_CLEAN
    else:
        # Above threshold but weak statistics (or conflicting signals) -> contested.
        signal = SIGNAL_INCONCLUSIVE

    return AggregateScore(
        example_id=example_id,
        agent_scores=agent_scores,
        per_agent_p=per_agent_p,
        combined_p=combined_p,
        combined_z=combined_z,
        aggregate_probability=probability,
        conf_lower=lo,
        conf_upper=hi,
        raw_p=combined_p,
        signal=signal,
    )
