"""ContamCheck: A Multi-Agent Framework for Benchmark Contamination Detection.

Implements the architecture described in the paper
"Aravindh_Karthik_IEEE" (ContamCheck): membership-inference, perturbation,
provenance, and statistical-verification agents coordinated by an orchestrator
over a LangGraph workflow.

The default :class:`~contamcheck.backends.simulator.SimulatorBackend` runs fully
offline and deterministically; real LLM clients (Anthropic/OpenAI/Ollama) are
opt-in via the ``llm`` extra.

Submodules are imported lazily so ``import contamcheck`` stays cheap and the
package remains usable while individual components are built out.
"""

from __future__ import annotations

__version__ = "0.1.0"

_PUBLIC_API = {
    "AgentScore": "contamcheck.models.scores",
    "AggregateScore": "contamcheck.models.scores",
    "AuditConfig": "contamcheck.models.config",
    "AuditPipeline": "contamcheck.graph.pipeline",
    "BaseLLMBackend": "contamcheck.backends.base",
    "Benchmark": "contamcheck.models.benchmark",
    "BenchmarkExample": "contamcheck.models.benchmark",
    "ContaminationReport": "contamcheck.models.report",
    "Evidence": "contamcheck.models.evidence",
    "ReportSummary": "contamcheck.models.report",
    "Verdict": "contamcheck.models.verdict",
    "get_backend": "contamcheck.backends.registry",
    "load_benchmark": "contamcheck.data",
    "load_corpus": "contamcheck.data",
    "load_synonyms": "contamcheck.data",
    "load_validation_set": "contamcheck.data",
}


def __getattr__(name: str):
    import importlib

    module = _PUBLIC_API.get(name)
    if module is None:
        raise AttributeError(f"module 'contamcheck' has no attribute {name!r}")
    return getattr(importlib.import_module(module), name)


def __dir__():
    return sorted(set(globals()) | set(_PUBLIC_API))


__all__ = list(_PUBLIC_API) + ["__version__"]
