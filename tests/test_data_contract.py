"""Dataclass <-> dict/JSON round-trip tests for every model."""

from __future__ import annotations

from contamcheck.models.benchmark import Benchmark, BenchmarkExample
from contamcheck.models.config import AuditConfig
from contamcheck.models.evidence import Evidence
from contamcheck.models.report import ContaminationReport, ReportSummary
from contamcheck.models.scores import AgentScore, AggregateScore
from contamcheck.models.verdict import Verdict
from contamcheck.utils.serialization import from_dict, from_json, to_dict, to_json


def test_benchmark_roundtrip():
    b = Benchmark(
        name="t",
        examples=[
            BenchmarkExample(
                id="e1",
                question="Q?",
                options=["a", "b"],
                correct="a",
                category="x",
                contaminated_ground_truth=True,
            ),
            BenchmarkExample(id="e2", question="freeform?"),
        ],
    )
    restored = from_dict(Benchmark, to_dict(b))
    assert restored == b
    assert restored.examples[0].contaminated_ground_truth is True
    assert restored.examples[1].options == []


def test_config_roundtrip():
    c = AuditConfig(backend="simulator", access_level="gray", agents=["n_gram"])
    assert from_dict(AuditConfig, to_dict(c)) == c


def test_evidence_and_scores_roundtrip():
    ev = Evidence(
        agent="n_gram", example_id="e1", description="matched 3 n-grams",
        detail={"n_grams": ["a b c"], "count": 3}, artifact_ref="line-5",
    )
    score = AgentScore(
        example_id="e1", agent="n_gram", family="membership", access_level="white",
        score=0.9, raw_value=0.9, confidence=0.8, evidence=[ev],
    )
    restored = from_dict(AgentScore, to_dict(score))
    assert restored == score
    assert restored.evidence[0].detail["n_grams"] == ["a b c"]


def test_aggregate_score_roundtrip():
    a = AggregateScore(
        example_id="e1",
        agent_scores={"n_gram": 0.9, "perplexity": 0.7},
        per_agent_p={"n_gram": 0.01, "perplexity": 0.05},
        combined_p=0.001, combined_z=3.1, aggregate_probability=0.85,
        conf_lower=0.6, conf_upper=0.95, raw_p=0.001, fdr_q=0.01,
        signal="contaminated",
    )
    restored = from_dict(AggregateScore, to_dict(a))
    assert restored == a


def test_verdict_tuple_roundtrip():
    v = Verdict(
        example_id="e1", is_contaminated=True, probability=0.9,
        confidence_interval=(0.7, 0.99),
        supporting_agents=["n_gram"], dissenting_agents=[],
        consensus="weighted", refinement_rounds=1,
        evidence_trail=[Evidence(agent="n_gram", example_id="e1", description="d")],
    )
    restored = from_dict(Verdict, to_dict(v))
    assert restored == v
    assert restored.confidence_interval == (0.7, 0.99)


def test_report_roundtrip():
    report = ContaminationReport(
        benchmark_name="b", model_name="m", backend="simulator",
        generated_at="2026-01-01T00:00:00Z", config={"threshold": 0.5},
        total_examples=1, flagged_count=1,
        verdicts=[Verdict(example_id="e1", is_contaminated=True, probability=0.9,
                          confidence_interval=(0.6, 0.95))],
        summary=ReportSummary(contamination_rate=1.0, flagged_ids=["e1"]),
    )
    restored = from_dict(ContaminationReport, to_dict(report))
    assert restored == report
    assert restored.verdicts[0].confidence_interval == (0.6, 0.95)


def test_json_roundtrip():
    b = Benchmark(
        name="t",
        examples=[BenchmarkExample(id="e1", question="Q?", options=["a", "b"], correct="a")],
    )
    restored = from_json(Benchmark, to_json(b))
    assert restored == b


def test_none_and_tuple_values():
    v = Verdict(example_id="e1", is_contaminated=None, probability=0.5,
                confidence_interval=(0.3, 0.7))
    restored = from_dict(Verdict, to_dict(v))
    assert restored.is_contaminated is None
