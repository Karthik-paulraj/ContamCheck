"""Perturbation agents: accuracy-degradation probes."""

from __future__ import annotations

from contamcheck.agents.perturbation.agent import PerturbationAgent
from contamcheck.agents.perturbation.perturbations import (
    entity_swap,
    negate_question,
    shuffle_options,
    synonym_swap,
)

__all__ = [
    "PerturbationAgent",
    "entity_swap",
    "negate_question",
    "shuffle_options",
    "synonym_swap",
]
