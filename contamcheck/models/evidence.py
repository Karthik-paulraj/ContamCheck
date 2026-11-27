"""Evidence artifact produced by an agent."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Evidence:
    """A human-readable "why" plus structured detail for one agent signal.

    ``artifact_ref`` points at the corpus document / line the agent matched.
    ``degraded`` marks an optional signal that was skipped (e.g. embeddings not
    installed), so downstream consumers can down-weight it.
    """

    agent: str
    example_id: str
    description: str
    detail: dict = field(default_factory=dict)
    artifact_ref: str = ""
    degraded: bool = False
