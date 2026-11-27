"""Orchestrator: consensus, contested detection, verdicts, refinement."""

from __future__ import annotations

import pytest

from contamcheck.agents.orchestrator.consensus import (
    detect_contested,
    majority_vote,
    weighted_consensus,
)
from contamcheck.agents.orchestrator.evaluator_optimizer import refine_contested
from contamcheck.agents.orchestrator.verdict import build_verdict
from contamcheck.models.config import AuditConfig
from contamcheck.models.evidence import Evidence
from contamcheck.models.scores import SIGNAL_CONTAMINATED, SIGNAL_INCONCLUSIVE, AgentScore, AggregateScore
from contamcheck.models.verdict import Verdict


def _score(agent, value, conf=0.7):
    return AgentScore(example_id="e1", agent=agent, family="membership",
                      access_level="white", score=value, raw_value=value, confidence=conf)


def test_weighted_consensus():
    scores = [_score("a", 0.9, 0.8), _score("b", 0.1, 0.8), _score("c", 0.8, 0.6)]
    flag, dissent, w_flag = weighted_consensus(scores)
    assert flag == ["a", "c"]
    assert dissent == ["b"]
    # w_flag = (0.8 + 0.6) / (0.8 + 0.8 + 0.6) = 0.636
    assert w_flag == pytest.approx((0.8 + 0.6) / (0.8 + 0.8 + 0.6))


def test_weighted_consensus_excludes_zero_confidence():
    scores = [_score("a", 0.9, 0.0), _score("b", 0.1, 0.8)]
    _f, _d, w_flag = weighted_consensus(scores)
    assert w_flag == 0.0  # only usable agent dissents


def test_majority_vote():
    scores = [_score("a", 0.9), _score("b", 0.1), _score("c", 0.8), _score("d", 0.2)]
    assert majority_vote(scores) == pytest.approx(0.5)


def test_detect_contested_ci_straddles():
    agg = AggregateScore(example_id="e1", aggregate_probability=0.5,
                         conf_lower=0.3, conf_upper=0.7, signal=SIGNAL_INCONCLUSIVE)
    scores = [_score("a", 0.5, 0.8)]
    assert detect_contested(agg, scores, AuditConfig(threshold=0.5))


def test_detect_contested_clear_case_false():
    agg = AggregateScore(example_id="e1", aggregate_probability=0.9,
                         conf_lower=0.8, conf_upper=0.95, signal=SIGNAL_CONTAMINATED,
                         combined_p=0.01)
    scores = [_score("a", 0.9, 0.8), _score("b", 0.8, 0.8), _score("c", 0.7, 0.6)]
    assert not detect_contested(agg, scores, AuditConfig(threshold=0.5))


def test_build_verdict_weighted():
    agg = AggregateScore(example_id="e1", aggregate_probability=0.85, conf_lower=0.7,
                         conf_upper=0.95, combined_p=0.001)
    scores = [_score("a", 0.9, 0.8), _score("b", 0.1, 0.8), _score("c", 0.8, 0.6)]
    v = build_verdict(agg, scores, AuditConfig(threshold=0.5))
    assert v.is_contaminated is True
    assert "a" in v.supporting_agents
    assert "b" in v.dissenting_agents
    assert v.probability == pytest.approx(0.85)
    assert v.evidence_trail == []


def test_build_verdict_fdr_demotion():
    agg = AggregateScore(example_id="e1", aggregate_probability=0.85, conf_lower=0.7,
                         conf_upper=0.95, combined_p=0.001, fdr_q=0.2)
    scores = [_score("a", 0.9, 0.8)]
    v = build_verdict(agg, scores, AuditConfig(threshold=0.5, fdr_alpha=0.05),
                      fdr_applied=True)
    assert v.is_contaminated is False


def test_refine_contested_marks_inconclusive_after_max_rounds(agent_ctx):
    contested = [
        Verdict(example_id="e1", is_contaminated=None, probability=0.5,
                confidence_interval=(0.4, 0.6), consensus="weighted", refinement_rounds=1)
    ]
    scores_by = {
        "e1": [
            AgentScore(example_id="e1", agent="n_gram", family="membership",
                       access_level="white", score=0.4, raw_value=0.4, confidence=0.8,
                       evidence=[Evidence(agent="n_gram", example_id="e1",
                                          description="d", detail={"longest_run": 1, "total": 6})]),
            _score("perplexity", 0.45, 0.6),
        ]
    }
    aggs_by = {
        "e1": AggregateScore(example_id="e1", aggregate_probability=0.5,
                             conf_lower=0.4, conf_upper=0.6, signal=SIGNAL_INCONCLUSIVE)
    }
    cfg = AuditConfig(threshold=0.5, max_refinement_rounds=1)
    out = refine_contested(contested, scores_by, aggs_by, agent_ctx, cfg)
    assert len(out) == 1
    assert out[0].refinement_rounds == 2
    assert out[0].is_contaminated is None  # still contested -> honest inconclusive
    assert out[0].consensus == "refined"


def test_refine_contested_confirms_via_long_run(agent_ctx):
    contested = [
        Verdict(example_id="e1", is_contaminated=None, probability=0.6,
                confidence_interval=(0.5, 0.7), consensus="weighted", refinement_rounds=0)
    ]
    scores_by = {
        "e1": [
            AgentScore(example_id="e1", agent="n_gram", family="membership",
                       access_level="white", score=0.5, raw_value=0.5, confidence=0.8,
                       evidence=[Evidence(agent="n_gram", example_id="e1", description="d",
                                          detail={"longest_run": 10, "total": 10})]),
        ]
    }
    aggs_by = {
        "e1": AggregateScore(example_id="e1", aggregate_probability=0.6,
                             conf_lower=0.5, conf_upper=0.7, signal=SIGNAL_INCONCLUSIVE)
    }
    cfg = AuditConfig(threshold=0.5, max_refinement_rounds=2)
    out = refine_contested(contested, scores_by, aggs_by, agent_ctx, cfg)
    # coverage 1.0 >= 0.8 -> strongly confirmed contaminated.
    assert out[0].is_contaminated is True
