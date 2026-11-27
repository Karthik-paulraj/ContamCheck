"""Perturbation transformers + perturbation agent tests."""

from __future__ import annotations

from contamcheck.agents.perturbation.agent import PerturbationAgent
from contamcheck.agents.perturbation.perturbations import (
    entity_swap,
    negate_question,
    shuffle_options,
    synonym_swap,
)
from contamcheck.data import load_synonyms


def test_synonym_swap_changes_text():
    q = "Which is the largest country in the world?"
    out = synonym_swap(q, load_synonyms(), seed=1)
    assert out != q
    assert "country" in out or "largest" in out or "world" in out


def test_synonym_swap_deterministic():
    q = "Which is the largest country in the world?"
    assert synonym_swap(q, load_synonyms(), seed=5) == synonym_swap(q, load_synonyms(), seed=5)


def test_entity_swap():
    q = "Which empire was ruled by Genghis Khan during the thirteenth century?"
    out = entity_swap(q, seed=0)
    assert "Napoleon" in out and "Genghis" not in out


def test_negate_question_flips():
    q = "Which of the following is the capital of France?"
    out, negated = negate_question(q)
    assert negated
    assert "NOT" in out.upper()
    assert out != q


def test_shuffle_options_permutation():
    options = ["a", "b", "c", "d"]
    new_options, perm = shuffle_options(options, seed=7)
    assert sorted(new_options) == sorted(options)
    assert len(perm) == 4
    for old, new in enumerate(perm):
        assert new_options[new] == options[old]


def test_perturbation_high_on_memorized(agent_ctx, cont_example):
    agent = PerturbationAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.score >= 0.5, f"memorized example should degrade on perturbation, got {s.score}"
    assert len(s.evidence) == len(agent_ctx.config.perturbation_types)


def test_perturbation_low_on_clean(agent_ctx, clean_example):
    agent = PerturbationAgent(agent_ctx)
    s = agent.score_example(clean_example)
    assert s.score < 0.4, f"clean example should barely degrade, got {s.score}"


def test_perturbation_confidence_scales_with_score(agent_ctx, cont_example):
    agent = PerturbationAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.confidence == 0.3 + 0.7 * s.score


def test_freeform_degrades(agent_ctx):
    from contamcheck.models.benchmark import BenchmarkExample

    agent = PerturbationAgent(agent_ctx)
    free = BenchmarkExample(id="f1", question="Write an essay on photosynthesis.", correct=None)
    s = agent.score_example(free)
    assert s.confidence == 0.0
    assert s.evidence[0].degraded
