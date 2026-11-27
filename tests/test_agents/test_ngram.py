"""N-gram overlap agent tests."""

from __future__ import annotations

from contamcheck.agents.membership.ngram import NGramAgent
from contamcheck.models.benchmark import BenchmarkExample


def test_exact_match_found(agent_ctx, cont_example):
    agent = NGramAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.score >= 0.9, f"verbatim embedded question should score high, got {s.score}"
    detail = s.evidence[0].detail
    assert detail["longest_run"] >= detail["total"] * 0.8


def test_clean_example_not_flagged(agent_ctx, clean_example):
    agent = NGramAgent(agent_ctx)
    s = agent.score_example(clean_example)
    assert s.score <= 0.3, f"clean question should score low, got {s.score}"


def test_paraphrase_not_flagged(agent_ctx, cont_example):
    """A reworded question absent from the corpus shares no long n-grams."""
    agent = NGramAgent(agent_ctx)
    para = BenchmarkExample(
        id="p1",
        question="Which city is the capital of France?",
        options=["Paris", "London", "Berlin", "Rome"],
        correct="Paris",
    )
    s = agent.score_example(para)
    assert s.score <= 0.3, f"absent paraphrase should not match long n-grams, got {s.score}"


def test_adaptive_n_for_short_questions(agent_ctx):
    agent = NGramAgent(agent_ctx)
    short = BenchmarkExample(id="s1", question="What is the capital city of France?",
                             options=["Paris", "London", "Berlin", "Rome"], correct="Paris")
    s = agent.score_example(short)
    detail = s.evidence[0].detail
    assert detail["n"] <= 13
    assert detail["n"] == len(short.question.split()) or detail["n"] >= 5


def test_evidence_artifact_ref_present(agent_ctx, cont_example):
    agent = NGramAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.evidence[0].artifact_ref, "evidence should reference the corpus line"
