"""Provenance agent + char n-gram similarity tests."""

from __future__ import annotations

from contamcheck.agents.provenance.agent import ProvenanceAgent
from contamcheck.agents.provenance.char_ngram import CharNgramSimilarity


def test_char_ngram_finds_injected_doc(tmp_corpus):
    sim = CharNgramSimilarity(tmp_corpus)
    top, max_cos = sim.top_matches("What is the capital city of France?", k=1)
    assert max_cos > 0.4
    assert top and "france" in top[0][1].casefold()


def test_char_ngram_low_for_unrelated(tmp_corpus):
    sim = CharNgramSimilarity(tmp_corpus)
    _top, max_cos = sim.top_matches("What is the boiling point of mercury?", k=1)
    assert max_cos < 0.4


def test_provenance_high_on_memorized(agent_ctx, cont_example):
    agent = ProvenanceAgent(agent_ctx)
    s = agent.score_example(cont_example)
    assert s.score > 0.4, f"embedded question should have high corpus similarity, got {s.score}"
    assert s.evidence[0].artifact_ref  # points at the corpus line


def test_provenance_low_on_clean(agent_ctx, clean_example):
    agent = ProvenanceAgent(agent_ctx)
    s = agent.score_example(clean_example)
    assert s.score < 0.4, f"clean question should have low corpus similarity, got {s.score}"


def test_embeddings_gracefully_absent(agent_ctx, cont_example):
    """Without sentence-transformers, the embedding signal degrades, not crashes."""
    agent = ProvenanceAgent(agent_ctx)
    s = agent.score_example(cont_example)
    ev = s.evidence[0]
    assert ev.degraded  # char-ngram fallback in effect
    assert "embeddings_available" in ev.detail
    assert ev.detail["embeddings_available"] is False
