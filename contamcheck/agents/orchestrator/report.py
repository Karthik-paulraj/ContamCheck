"""Report assembly: verdicts + summary -> ContaminationReport."""

from __future__ import annotations

import datetime

from contamcheck.models.config import AuditConfig
from contamcheck.models.report import ContaminationReport, ReportSummary
from contamcheck.models.scores import AggregateScore, AgentScore
from contamcheck.models.verdict import Verdict
from contamcheck.utils.serialization import to_dict


def _per_agent_agreement(
    verdicts: list[Verdict], scores_by_example: dict[str, list[AgentScore]]
) -> dict[str, float]:
    """Mean fraction of examples where each agent agreed with the final verdict.

    An agent agrees when it flagged a contaminated example (or vice versa).
    Inconclusive verdicts (``None``) are excluded from the agreement pool.
    """
    agent_names: set[str] = set()
    for scores in scores_by_example.values():
        agent_names.update(s.agent for s in scores)

    totals: dict[str, int] = {a: 0 for a in agent_names}
    agreements: dict[str, int] = {a: 0 for a in agent_names}
    for v in verdicts:
        if v.is_contaminated is None:
            continue
        for s in scores_by_example.get(v.example_id, []):
            totals[s.agent] += 1
            flagged = s.score >= 0.5
            if flagged == v.is_contaminated:
                agreements[s.agent] += 1

    return {
        agent: (agreements[agent] / totals[agent] if totals[agent] else 0.0)
        for agent in sorted(agent_names)
    }


def build_report(
    benchmark_name: str,
    model_name: str,
    backend: str,
    config: AuditConfig,
    verdicts: list[Verdict],
    scores_by_example: dict[str, list[AgentScore]],
    aggregates: list[AggregateScore],
    metadata: dict | None = None,
) -> ContaminationReport:
    """Assemble the final report and summary statistics."""
    flagged = [v for v in verdicts if v.is_contaminated is True]
    contested = [v for v in verdicts if v.is_contaminated is None]

    agg_z = [a.combined_z for a in aggregates if a.combined_z != 0.0]

    summary = ReportSummary(
        contamination_rate=len(flagged) / len(verdicts) if verdicts else 0.0,
        flagged_ids=[v.example_id for v in flagged],
        per_agent_agreement=_per_agent_agreement(verdicts, scores_by_example),
        contested_count=len(contested),
        aggregate_z_mean=sum(agg_z) / len(agg_z) if agg_z else 0.0,
    )

    return ContaminationReport(
        benchmark_name=benchmark_name,
        model_name=model_name,
        backend=backend,
        generated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        config=to_dict(config),
        total_examples=len(verdicts),
        flagged_count=len(flagged),
        verdicts=verdicts,
        summary=summary,
        metadata=metadata or {},
    )
