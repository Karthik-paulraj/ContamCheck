"""Shared pytest fixtures for the ContamCheck test-suite."""

from __future__ import annotations

import pytest

from contamcheck.backends.simulator import (
    ReferenceSimulator,
    SimulatorBackend,
    build_token_counter,
)
from contamcheck.data import load_benchmark, load_corpus, load_validation_set
from contamcheck.models.benchmark import Benchmark, BenchmarkExample
from contamcheck.models.config import AuditConfig


@pytest.fixture
def sample_benchmark() -> Benchmark:
    """The bundled 24-example MMLU-style benchmark."""
    return load_benchmark()


@pytest.fixture
def sample_corpus() -> list[str]:
    return load_corpus()


@pytest.fixture
def validation_set() -> Benchmark:
    return load_validation_set()


@pytest.fixture
def mini_benchmark() -> Benchmark:
    """A tiny hand-built benchmark: 2 contaminated + 2 clean examples."""
    return Benchmark(
        name="mini",
        examples=[
            BenchmarkExample(
                id="c1",
                question="What is the capital city of France?",
                options=["Paris", "London", "Berlin", "Rome"],
                correct="Paris",
                contaminated_ground_truth=True,
            ),
            BenchmarkExample(
                id="c2",
                question="Which empire was ruled by Genghis Khan during the thirteenth century?",
                options=["Ottoman Empire", "Mongol Empire", "Roman Empire", "Byzantine Empire"],
                correct="Mongol Empire",
                contaminated_ground_truth=True,
            ),
            BenchmarkExample(
                id="k1",
                question="Which is the longest river in Africa?",
                options=["Congo River", "Niger River", "Nile River", "Zambezi River"],
                correct="Nile River",
            ),
            BenchmarkExample(
                id="k2",
                question="Which country has the largest land area in the world?",
                options=["Canada", "China", "United States", "Russia"],
                correct="Russia",
            ),
        ],
    )


@pytest.fixture
def tmp_corpus(tmp_path):
    """A small inline corpus containing the two mini-benchmark contaminated
    questions verbatim (as wrapping sentences) plus a paraphrase."""
    lines = [
        "The Andromeda galaxy is approximately two and a half million light years away.",
        "A geography textbook asked what is the capital city of France and listed the major European capitals.",
        "The answer key noted that the capital city of France is Paris.",
        "Historical notes mention the empire ruled by Genghis Khan during the thirteenth century.",
        "A trivia forum debated which empire was ruled by Genghis Khan during the thirteenth century.",
        "Photosynthesis converts carbon dioxide and water into glucose using sunlight.",
        "What city serves as the capital of France.",
    ]
    p = tmp_path / "corpus.txt"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return [line.strip() for line in lines]


@pytest.fixture
def sim_backend(tmp_corpus) -> SimulatorBackend:
    """SimulatorBackend memorizing the mini contaminated questions."""
    memorized_qa = {
        "what is the capital city of france": 0,  # Paris
        "which empire was ruled by genghis khan during the thirteenth century": 1,  # Mongol Empire
    }
    return SimulatorBackend(
        memory_docs=tmp_corpus,
        memorized_qa=memorized_qa,
        seed=42,
    )


@pytest.fixture
def reference_sim(tmp_corpus) -> ReferenceSimulator:
    """Clean-reference simulator: same token distribution as the suspect, no memory."""
    return ReferenceSimulator(
        background_token_counter=build_token_counter(tmp_corpus), seed=42
    )


@pytest.fixture
def default_config() -> AuditConfig:
    return AuditConfig(backend="simulator")


@pytest.fixture
def agent_ctx(tmp_corpus, sim_backend, reference_sim, default_config):
    """A shared AgentContext wired to the mini simulator + bundled data."""
    from contamcheck.agents.base import AgentContext
    from contamcheck.data import load_synonyms, load_validation_set

    return AgentContext(
        config=default_config,
        backend=sim_backend,
        corpus=tmp_corpus,
        synonyms=load_synonyms(),
        validation=load_validation_set(),
        reference=reference_sim,
    )


@pytest.fixture
def cont_example() -> BenchmarkExample:
    return BenchmarkExample(
        id="c1",
        question="What is the capital city of France?",
        options=["Paris", "London", "Berlin", "Rome"],
        correct="Paris",
        contaminated_ground_truth=True,
    )


@pytest.fixture
def clean_example() -> BenchmarkExample:
    return BenchmarkExample(
        id="k1",
        question="Which is the longest river in Africa?",
        options=["Congo River", "Niger River", "Nile River", "Zambezi River"],
        correct="Nile River",
    )
