"""AuditPipeline facade — the primary programmatic entry point."""

from __future__ import annotations

from contamcheck.agents.base import AgentContext
from contamcheck.backends.base import BaseLLMBackend
from contamcheck.backends.simulator import ReferenceSimulator, SimulatorBackend, build_token_counter
from contamcheck.data import load_corpus, load_synonyms, load_validation_set
from contamcheck.graph.edges import build_graph
from contamcheck.graph.state import ContamState, default_state
from contamcheck.models.benchmark import Benchmark
from contamcheck.models.config import AuditConfig
from contamcheck.models.report import ContaminationReport


def _make_reference(backend: BaseLLMBackend, corpus: list[str]) -> ReferenceSimulator | None:
    """A clean reference model sharing the suspect's token distribution."""
    if isinstance(backend, SimulatorBackend):
        return ReferenceSimulator(background_token_counter=build_token_counter(corpus))
    return None


class AuditPipeline:
    """Run a full contamination audit over a benchmark.

    ``run`` executes the LangGraph workflow and returns a
    :class:`~contamcheck.models.report.ContaminationReport`.
    ``run_stream`` yields (node_name, partial_state) events for progress UI.

    Resources default to the bundled corpus / synonyms / validation set; callers
    (CLI, eval harness, dashboard) may override each.
    """

    def __init__(
        self,
        backend: BaseLLMBackend,
        config: AuditConfig,
        corpus: list[str] | None = None,
        synonyms: dict[str, list[str]] | None = None,
        validation=None,
        reference: ReferenceSimulator | None = None,
    ) -> None:
        self.backend = backend
        self.config = config
        self._corpus = corpus if corpus is not None else load_corpus()
        self.ctx = AgentContext(
            config=config,
            backend=backend,
            corpus=self._corpus,
            synonyms=synonyms if synonyms is not None else load_synonyms(),
            validation=validation if validation is not None else load_validation_set(),
            reference=reference if reference is not None else _make_reference(backend, self._corpus),
        )

    def _initial(self, benchmark: Benchmark) -> ContamState:
        return default_state(benchmark, self.config, self.ctx)

    def run(self, benchmark: Benchmark) -> ContaminationReport:
        final = build_graph().invoke(self._initial(benchmark))
        report = final["report"]
        if report is None:
            raise RuntimeError("workflow finished without producing a report")
        return report

    def run_stream(self, benchmark: Benchmark):
        """Yield ``(node_name, partial_state)`` as nodes execute (for dashboards)."""
        for event in build_graph().stream(self._initial(benchmark)):
            yield event
