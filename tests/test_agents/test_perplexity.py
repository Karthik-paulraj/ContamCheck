"""Perplexity-differential agent tests."""

from __future__ import annotations

from contamcheck.agents.membership.perplexity import PerplexityAgent
from contamcheck.models.benchmark import BenchmarkExample


def test_memorized_scores_high(agent_ctx, cont_example):
    agent = PerplexityAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.score >= 0.7, f"verbatim embedded question should have large perplexity drop, got {s.score}"
    assert s.raw_value > 0


def test_clean_scores_low(agent_ctx, clean_example):
    agent = PerplexityAgent(agent_ctx)
    s = agent.score_example(clean_example)
    assert s.score <= 0.2, f"clean question should have negligible drop, got {s.score}"


def test_reference_is_uniform_background(agent_ctx):
    """The clean reference has no memory: perplexity ~ vocab size for any text."""
    ref = agent_ctx.reference
    p = ref.perplexity("what is the capital city of france")
    assert p > 5, f"reference perplexity should be ~vocab size, got {p}"


def test_degrades_without_logprobs(agent_ctx, cont_example):
    from contamcheck.backends.simulator import SimulatorBackend

    no_lp = SimulatorBackend(memory_docs=["x"], memorized_qa={})
    no_lp.supports_logprobs = lambda: False  # type: ignore[method-assign]
    from contamcheck.agents.base import AgentContext

    ctx = AgentContext(config=agent_ctx.config, backend=no_lp, corpus=agent_ctx.corpus,
                       validation=agent_ctx.validation)
    s = PerplexityAgent(ctx).score_example(cont_example)
    assert s.confidence == 0.0
    assert s.evidence[0].degraded
