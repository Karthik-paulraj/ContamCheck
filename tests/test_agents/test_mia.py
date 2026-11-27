"""Loss-based membership-inference agent tests."""

from __future__ import annotations

from contamcheck.agents.membership.mia_loss import MiaLossAgent


def test_memorized_scored_high(agent_ctx, cont_example):
    agent = MiaLossAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.score > 0.8, f"memorized example should be a clear loss outlier, got {s.score}"
    assert s.raw_value < 0  # z negative: test loss far below the clean null mean


def test_clean_scored_low(agent_ctx, clean_example):
    agent = MiaLossAgent(agent_ctx)
    s = agent.score_example(clean_example)
    assert s.score < 0.6, f"clean example should not be a strong outlier, got {s.score}"


def test_contaminated_above_clean(agent_ctx, cont_example, clean_example):
    agent = MiaLossAgent(agent_ctx)
    s_cont = agent.score_example(cont_example)
    s_clean = agent.score_example(clean_example)
    assert s_cont.score > s_clean.score


def test_confidence_nonzero_for_clear_signal(agent_ctx, cont_example):
    agent = MiaLossAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.confidence >= 0.5
