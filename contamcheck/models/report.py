"""Top-level contamination report."""

from __future__ import annotations

from dataclasses import dataclass, field

from contamcheck.models.verdict import Verdict


@dataclass
class ReportSummary:
    """Rolled-up statistics over all verdicts."""

    contamination_rate: float = 0.0
    flagged_ids: list[str] = field(default_factory=list)
    per_agent_agreement: dict[str, float] = field(default_factory=dict)
    contested_count: int = 0
    aggregate_z_mean: float = 0.0


@dataclass
class ContaminationReport:
    """The full output of an audit run."""

    benchmark_name: str
    model_name: str
    backend: str
    generated_at: str
    config: dict
    total_examples: int
    flagged_count: int
    verdicts: list[Verdict] = field(default_factory=list)
    summary: ReportSummary = field(default_factory=ReportSummary)
    metadata: dict = field(default_factory=dict)

    def verdict_by_id(self, example_id: str) -> Verdict | None:
        for v in self.verdicts:
            if v.example_id == example_id:
                return v
        return None
