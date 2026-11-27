"""Final contamination verdict for one benchmark example."""

from __future__ import annotations

from dataclasses import dataclass, field

from contamcheck.models.evidence import Evidence


@dataclass
class Verdict:
    """Final decision for one example.

    ``is_contaminated`` is ``None`` for inconclusive verdicts that remained
    contested after refinement. ``confidence_interval`` is ``(lower, upper)`` on
    the aggregate probability.
    """

    example_id: str
    is_contaminated: bool | None
    probability: float
    confidence_interval: tuple[float, float]
    supporting_agents: list[str] = field(default_factory=list)
    dissenting_agents: list[str] = field(default_factory=list)
    consensus: str = "weighted"  # majority | weighted | refined
    refinement_rounds: int = 0
    evidence_trail: list[Evidence] = field(default_factory=list)

    @property
    def signal(self) -> str:
        if self.is_contaminated is None:
            return "inconclusive"
        return "contaminated" if self.is_contaminated else "clean"
