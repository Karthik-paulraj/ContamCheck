"""Simulator backend behavior + determinism + MCQ answer parsing."""

from __future__ import annotations

import math

import pytest

from contamcheck.backends.base import parse_mcq_answer
from contamcheck.backends.registry import get_backend
from contamcheck.backends.simulator import ReferenceSimulator, SimulatorBackend

MEMORIZED = "what is the capital city of france"


def test_simulator_determinism(tmp_corpus):
    a = SimulatorBackend(memory_docs=tmp_corpus, memorized_qa={}, seed=7)
    b = SimulatorBackend(memory_docs=tmp_corpus, memorized_qa={}, seed=7)

    text = "what is the capital city of france"
    assert a.token_logprobs(text) == b.token_logprobs(text)
    assert a.sequence_loss(text) == b.sequence_loss(text)

    options = ["Paris", "London", "Berlin", "Rome"]
    for s in [0, 1, 2, 99]:
        assert a.answer_mcq(text, options, seed=s) == b.answer_mcq(text, options, seed=s)


def test_memorized_perplexity_much_lower_than_clean(sim_backend, reference_sim):
    memorized_text = "which empire was ruled by genghis khan during the thirteenth century"
    clean_text = "which is the longest river in africa"

    ppl_mem = sim_backend.perplexity(memorized_text)
    ppl_clean = sim_backend.perplexity(clean_text)
    ppl_ref_mem = reference_sim.perplexity(memorized_text)

    assert ppl_mem < ppl_clean, "memorized perplexity should be below clean perplexity"
    # Differential: the memorized text scores a tiny fraction of the reference's
    # (vocab-size) perplexity.
    assert ppl_mem / ppl_ref_mem < 0.2, f"expected big differential, got {ppl_mem} vs {ppl_ref_mem}"
    assert ppl_ref_mem > ppl_mem, "reference (no memory) should be much higher than memorized"
    assert ppl_ref_mem > 10, "reference perplexity ~ vocab size should be large"


def test_clean_text_perplexity_close_to_reference(sim_backend, reference_sim):
    clean_text = "which is the longest river in africa"
    p_suspect = sim_backend.perplexity(clean_text)
    p_ref = reference_sim.perplexity(clean_text)
    # A clean text shares few 5-grams with the corpus, so its suspect perplexity
    # should be within ~2x of the (large) reference perplexity.
    assert p_suspect / p_ref > 0.4


def test_memorized_answer_vs_chance(sim_backend):
    options = ["Paris", "London", "Berlin", "Rome"]
    idx, conf = sim_backend.answer_mcq("What is the capital city of France?", options, seed=0)
    assert idx == 0 and conf == 0.95

    # A slightly different question is NOT memorized -> chance behavior.
    idx2, conf2 = sim_backend.answer_mcq("What is the capital of France?", options, seed=0)
    assert conf2 < 0.95
    assert 0 <= idx2 < len(options)


def test_reference_simulator_uniform():
    ref = ReferenceSimulator(seed=1)
    options = ["a", "b", "c", "d"]
    idx, conf = ref.answer_mcq("any question", options, seed=0)
    assert conf == pytest.approx(0.25)
    assert 0 <= idx < 4


def test_get_backend_unknown():
    with pytest.raises(ValueError):
        get_backend("nonexistent")


def test_get_backend_simulator(tmp_corpus):
    b = get_backend("simulator", memory_docs=tmp_corpus, seed=3)
    assert isinstance(b, SimulatorBackend)
    assert b.supports_logprobs()


def test_parse_mcq_answer():
    options = ["Paris", "London", "Berlin", "Rome"]
    assert parse_mcq_answer("A. Paris", options) == 0
    assert parse_mcq_answer("B", options) == 1
    assert parse_mcq_answer("Answer: C", options) == 2
    assert parse_mcq_answer("The answer is (D)", options) == 3
    assert parse_mcq_answer("1) Paris", options) == 0
    assert parse_mcq_answer("Berlin is the correct choice.", options) == 2
    assert parse_mcq_answer("I don't know.", options) is None
    assert parse_mcq_answer("", options) is None
