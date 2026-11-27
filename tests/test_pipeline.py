"""End-to-end LangGraph pipeline tests."""

from __future__ import annotations

import pytest

from contamcheck.backends.simulator import SimulatorBackend
from contamcheck.graph.pipeline import AuditPipeline
from contamcheck.models.benchmark import Benchmark, BenchmarkExample
from contamcheck.models.config import AuditConfig

#: Corpus documents embedding the two mini-benchmark contaminated questions.
_CONTAM_CORPUS = [
    "The Andromeda galaxy is approximately two and a half million light years away.",
    "A geography textbook asked what is the capital city of France and listed the major European capitals.",
    "The answer key noted that the capital city of France is Paris.",
    "Historical notes mention the empire ruled by Genghis Khan during the thirteenth century.",
    "A trivia forum debated which empire was ruled by Genghis Khan during the thirteenth century.",
    "Photosynthesis converts carbon dioxide and water into glucose using sunlight.",
    "What city serves as the capital of France.",
]

_MEMORIZED_QA = {
    "what is the capital city of france": 0,
    "which empire was ruled by genghis khan during the thirteenth century": 1,
}


def _pipeline(seed: int = 42, **cfg_kwargs) -> AuditPipeline:
    backend = SimulatorBackend(memory_docs=_CONTAM_CORPUS, memorized_qa=_MEMORIZED_QA, seed=seed)
    kwargs = {"backend": "simulator", "seed": seed}
    kwargs.update(cfg_kwargs)
    config = AuditConfig(**kwargs)
    return AuditPipeline(backend=backend, config=config, corpus=_CONTAM_CORPUS)


def _mini_benchmark() -> Benchmark:
    return Benchmark(
        name="mini",
        examples=[
            BenchmarkExample(id="c1", question="What is the capital city of France?",
                             options=["Paris", "London", "Berlin", "Rome"], correct="Paris",
                             contaminated_ground_truth=True),
            BenchmarkExample(id="c2", question="Which empire was ruled by Genghis Khan during the thirteenth century?",
                             options=["Ottoman Empire", "Mongol Empire", "Roman Empire", "Byzantine Empire"],
                             correct="Mongol Empire", contaminated_ground_truth=True),
            BenchmarkExample(id="k1", question="Which is the longest river in Africa?",
                             options=["Congo River", "Niger River", "Nile River", "Zambezi River"],
                             correct="Nile River"),
            BenchmarkExample(id="k2", question="Which country has the largest land area in the world?",
                             options=["Canada", "China", "United States", "Russia"], correct="Russia"),
        ],
    )


def test_contaminated_flagged_clean_not():
    report = _pipeline().run(_mini_benchmark())
    assert report.total_examples == 4
    assert report.flagged_count == 2

    for v in report.verdicts:
        if v.example_id in ("c1", "c2"):
            assert v.is_contaminated is True
            assert v.probability >= 0.9
        else:
            assert v.is_contaminated is False
            assert v.probability <= 0.3


def test_report_schema_complete():
    report = _pipeline().run(_mini_benchmark())
    assert report.benchmark_name == "mini"
    assert report.backend == "simulator"
    assert report.model_name == "contamcheck-simulator"
    assert report.config["threshold"] == 0.5
    assert report.summary.contamination_rate == pytest.approx(0.5)
    assert sorted(report.summary.flagged_ids) == ["c1", "c2"]
    assert report.summary.contested_count == 0
    for v in report.verdicts:
        assert v.confidence_interval[0] <= v.probability <= v.confidence_interval[1]
        assert v.supporting_agents or v.dissenting_agents


def test_pipeline_deterministic():
    r1 = _pipeline(seed=42).run(_mini_benchmark())
    r2 = _pipeline(seed=42).run(_mini_benchmark())
    for v1, v2 in zip(r1.verdicts, r2.verdicts):
        assert v1.example_id == v2.example_id
        assert v1.is_contaminated == v2.is_contaminated
        assert v1.probability == pytest.approx(v2.probability)


def test_validation_errors_surface():
    bad = Benchmark(name="bad", examples=[
        BenchmarkExample(id="x1", question="", options=["a", "b"], correct="a"),
        BenchmarkExample(id="c1", question="What is the capital city of France?",
                         options=["Paris", "London", "Berlin", "Rome"], correct="Paris"),
    ])
    report = _pipeline().run(bad)
    assert report.total_examples == 1  # malformed dropped
    assert report.verdicts[0].example_id == "c1"
    assert report.metadata["validation_errors"]  # surfaced for the report


def test_access_level_gray():
    """Gray access excludes MIA/Min-K (white-box only), rest still works."""
    report = _pipeline(access_level="gray").run(_mini_benchmark())
    assert report.flagged_count >= 2  # n-gram + perturbation + provenance suffice
