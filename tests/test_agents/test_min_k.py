"""Min-K% probability agent tests."""

from __future__ import annotations

from contamcheck.agents.membership.min_k import MinKAgent


def test_min_k_high_on_memorized(agent_ctx, cont_example):
    agent = MinKAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.score > 0.7, f"memorized bottom-K tokens should be fluent, got {s.score}"


def test_min_k_low_on_clean(agent_ctx, clean_example):
    agent = MinKAgent(agent_ctx)
    s = agent.score_example(clean_example)
    assert s.score < 0.3, f"clean bottom-K tokens should match baseline, got {s.score}"


def test_min_k_k_clipping_on_short_text(agent_ctx, cont_example):
    agent = MinKAgent(agent_ctx)
    # Short text: k must be at least 1 (no division-by-zero or empty slice).
    s = agent.score_example(cont_example)
    assert s.raw_value > 0
