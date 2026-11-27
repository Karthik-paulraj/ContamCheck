"""Data model for ContamCheck."""

from __future__ import annotations

from contamcheck.models.benchmark import Benchmark, BenchmarkExample
from contamcheck.models.config import AuditConfig
from contamcheck.models.evidence import Evidence
from contamcheck.models.report import ContaminationReport, ReportSummary
from contamcheck.models.scores import AgentScore, AggregateScore
from contamcheck.models.verdict import Verdict

__all__ = [
    "AgentScore",
    "AggregateScore",
    "AuditConfig",
    "Benchmark",
    "BenchmarkExample",
    "ContaminationReport",
    "Evidence",
    "ReportSummary",
    "Verdict",
]
