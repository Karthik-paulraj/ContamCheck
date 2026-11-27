"""LLM backends: pluggable interface + deterministic simulator + opt-in clients."""

from __future__ import annotations

from contamcheck.backends.base import BaseLLMBackend
from contamcheck.backends.registry import get_backend
from contamcheck.backends.simulator import ReferenceSimulator, SimulatorBackend

__all__ = [
    "BaseLLMBackend",
    "ReferenceSimulator",
    "SimulatorBackend",
    "get_backend",
]
