"""Agent-level and aggregate contamination scores."""

from __future__ import annotations

from dataclasses import dataclass, field

from contamcheck.models.evidence import Evidence

SIGNAL_CONTAMINATED = "contaminated"
SIGNAL_CLEAN = "clean"
SIGNAL_INCONCLUSIVE = "inconclusive"


@dataclass
class AgentScore:
    """A normalized contamination score from a single detection agent.

    ``score`` is in ``[0, 1]`` (higher = more contaminated). ``confidence`` in
    ``[0, 1]`` is the weight used for weighted consensus and Stouffer combining.
    """

    example_id: str
    agent: str
    family: str  # membership | perturbation | provenance
    access_level: str  # white | gray | black
    score: float
    raw_value: float
    confidence: float
    evidence: list[Evidence] = field(default_factory=list)


@dataclass
class AggregateScore:
    """Post-verifier aggregation for a single example."""

    example_id: str
    agent_scores: dict[str, float] = field(default_factory=dict)
    per_agent_p: dict[str, float] = field(default_factory=dict)
    combined_p: float = 1.0
    combined_z: float = 0.0
    aggregate_probability: float = 0.5
    conf_lower: float = 0.0
    conf_upper: float = 1.0
    raw_p: float = 1.0
    fdr_q: float | None = None
    signal: str = SIGNAL_INCONCLUSIVE
