"""Agent registry: name -> runner class + access-level allowlisting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from contamcheck.models.config import AuditConfig

if TYPE_CHECKING:  # pragma: no cover - only for type checkers
    from contamcheck.agents.base import AgentContext, AgentRunner


@dataclass(frozen=True)
class AgentRegistration:
    name: str
    cls: type
    family: str  # membership | perturbation | provenance
    access_level: str  # minimum access level required
    default_confidence: float


#: agent name -> registration. Access level = the *minimum* level that unlocks it.
AGENT_REGISTRY: dict[str, AgentRegistration] = {}

_LEVEL_ORDER = {"black": 0, "gray": 1, "white": 2}


def _register(cls) -> None:
    AGENT_REGISTRY[cls.agent_name] = AgentRegistration(
        name=cls.agent_name,
        cls=cls,
        family=cls.family,
        access_level=cls.access_level,
        default_confidence=cls.default_confidence,
    )


def _populate() -> None:
    if AGENT_REGISTRY:
        return
    from contamcheck.agents.membership import (  # noqa: PLC0415
        MiaLossAgent,
        MinKAgent,
        NGramAgent,
        PerplexityAgent,
    )
    from contamcheck.agents.perturbation.agent import PerturbationAgent  # noqa: PLC0415
    from contamcheck.agents.provenance.agent import ProvenanceAgent  # noqa: PLC0415

    for cls in (
        NGramAgent,
        PerplexityAgent,
        MiaLossAgent,
        MinKAgent,
        PerturbationAgent,
        ProvenanceAgent,
    ):
        _register(cls)


def resolve_agent_names(config: AuditConfig) -> list[str]:
    """The enabled agent names: explicit allowlist, else access-level default."""
    _populate()
    if config.agents:
        unknown = [a for a in config.agents if a not in AGENT_REGISTRY]
        if unknown:
            raise ValueError(f"unknown agents: {unknown}")
        return list(config.agents)

    required = _LEVEL_ORDER[config.access_level]
    names = [name for name, reg in AGENT_REGISTRY.items() if _LEVEL_ORDER[reg.access_level] <= required]
    return sorted(names)


def build_agents(ctx: "AgentContext", names: list[str] | None = None) -> list["AgentRunner"]:
    """Instantiate the active agents for one run against a shared context."""
    _populate()
    if names is None:
        names = resolve_agent_names(ctx.config)
    return [AGENT_REGISTRY[name].cls(ctx) for name in names]
