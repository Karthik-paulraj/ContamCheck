"""Statistical verifier: BH-FDR, Fisher/Stouffer, t-interval, aggregation."""

from __future__ import annotations

import numpy as np
import pytest

from contamcheck.agents.verifier.agent import aggregate_example, validation_stats
from contamcheck.agents.verifier.statistics import (
    bh_fdr,
    fisher_combine,
    one_sided_upper_p,
    stouffer_combine,
    t_interval,
    z_score,
)
from contamcheck.models.config import AuditConfig
from contamcheck.models.scores import AgentScore


def test_bh_fdr_hand_checked():
    p = np.array([0.01, 0.04, 0.03, 0.5, 0.2])
    q = bh_fdr(p)
    expected = np.array([0.05, 0.066667, 0.066667, 0.5, 0.25])
    assert np.allclose(q, expected, atol=1e-3)


def test_bh_fdr_empty():
    assert bh_fdr(np.array([])).size == 0


def test_one_sided_upper_p_direction():
    assert one_sided_upper_p(0.0) == pytest.approx(0.5)
    assert one_sided_upper_p(1.96) == pytest.approx(0.025, abs=1e-2)
    assert one_sided_upper_p(-1.96) == pytest.approx(0.975, abs=1e-2)
    assert one_sided_upper_p(3.0) < 0.01


def test_fisher_combine_sanity():
    # A single p ~ 0.05 should combine to roughly the same p (df=2 chi-square).
    p_single = fisher_combine(np.array([0.05]))
    assert p_single == pytest.approx(0.05, abs=0.01)
    # Two significant p-values combine to something much smaller.
    p_two = fisher_combine(np.array([0.01, 0.02]))
    assert p_two < 0.005


def test_fisher_combine_clips_zeros():
    # p=0 is floored so the transform stays finite (result is ~0, not NaN).
    p = fisher_combine(np.array([0.0, 0.05]))
    assert np.isfinite(p)
    assert p >= 0.0


def test_stouffer_combine():
    z = np.array([1.0, 2.0, 3.0])
    assert stouffer_combine(z) == pytest.approx(6.0 / np.sqrt(3))
    # Weighted: emphasizing the big z pulls the combined z up.
    assert stouffer_combine(z, np.array([1.0, 1.0, 2.0])) > stouffer_combine(z)


def test_t_interval():
    scores = np.array([0.8, 0.9, 0.7])
    lo, hi = t_interval(scores, 0.95)
    assert lo < np.mean(scores) < hi
    lo2, hi2 = t_interval(np.array([0.5]), 0.95)
    assert lo2 == hi2 == 0.5


def test_z_score():
    assert z_score(1.0, 0.5, 0.1) == pytest.approx(5.0)


def test_aggregate_example_contaminated():
    stats = {"a": (0.2, 0.1), "b": (0.2, 0.1), "c": (0.2, 0.1)}
    scores = [
        AgentScore(example_id="e1", agent="a", family="membership", access_level="white",
                   score=0.9, raw_value=0.9, confidence=0.8),
        AgentScore(example_id="e1", agent="b", family="membership", access_level="white",
                   score=0.85, raw_value=0.85, confidence=0.6),
        AgentScore(example_id="e1", agent="c", family="provenance", access_level="white",
                   score=0.95, raw_value=0.95, confidence=0.7),
    ]
    agg = aggregate_example("e1", scores, stats, AuditConfig(threshold=0.5))
    assert agg.aggregate_probability > 0.8
    assert agg.combined_p < 0.05
    assert agg.signal == "contaminated"


def test_aggregate_example_clean():
    stats = {"a": (0.2, 0.1)}
    scores = [AgentScore(example_id="e2", agent="a", family="membership", access_level="white",
                         score=0.15, raw_value=0.15, confidence=0.8)]
    agg = aggregate_example("e2", scores, stats, AuditConfig(threshold=0.5))
    assert agg.aggregate_probability < 0.4
    assert agg.signal == "clean"


def test_validation_stats_excludes_zeros():
    scores = [
        AgentScore(example_id="v1", agent="a", family="membership", access_level="white",
                   score=0.1, raw_value=0.1, confidence=0.8),
        AgentScore(example_id="v2", agent="a", family="membership", access_level="white",
                   score=0.3, raw_value=0.3, confidence=0.8),
        AgentScore(example_id="v3", agent="a", family="membership", access_level="white",
                   score=0.5, raw_value=0.5, confidence=0.0),  # degraded -> excluded
    ]
    stats = validation_stats(scores)
    mu, sigma = stats["a"]
    assert mu == pytest.approx(0.2)
    assert sigma == pytest.approx(0.1)
