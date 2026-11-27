"""Agent runner abstraction and shared context."""

from __future__ import annotations

from abc import ABC, abstractmethod

from contamcheck.backends.base import BaseLLMBackend
from contamcheck.models.benchmark import Benchmark, BenchmarkExample
from contamcheck.models.config import AuditConfig
from contamcheck.models.scores import AgentScore
from contamcheck.utils.logging import get_logger
from contamcheck.utils.tokenize import tokenize

log = get_logger("agents")


class AgentContext:
    """Shared read-only resources handed to every agent for one audit run.

    ``corpus_ngram_index(n)`` builds (lazily, cached) a map from token n-gram
    tuples to the first corpus line that contains them — used by the n-gram and
    provenance agents.
    """

    def __init__(
        self,
        config: AuditConfig,
        backend: BaseLLMBackend,
        corpus: list[str] | None = None,
        synonyms: dict[str, list[str]] | None = None,
        validation: Benchmark | None = None,
        reference=None,
    ) -> None:
        self.config = config
        self.backend = backend
        self.corpus: list[str] = corpus or []
        self.synonyms: dict[str, list[str]] = synonyms or {}
        self.validation = validation
        self.reference = reference  # clean-reference backend for perplexity/MIA
        self.validation_errors: list[dict] = []
        self._ngram_cache: dict[int, dict[tuple[str, ...], int]] = {}

    def corpus_ngram_index(self, n: int) -> dict[tuple[str, ...], int]:
        """Map of token n-gram -> first corpus line index containing it."""
        cached = self._ngram_cache.get(n)
        if cached is not None:
            return cached
        index: dict[tuple[str, ...], int] = {}
        for line_no, doc in enumerate(self.corpus):
            toks = tokenize(doc)
            if len(toks) < n:
                continue
            for i in range(len(toks) - n + 1):
                gram = tuple(toks[i : i + n])
                index.setdefault(gram, line_no)
        self._ngram_cache[n] = index
        return index

    def corpus_docs(self) -> list[tuple[int, str]]:
        """(line_no, text) pairs for provenance evidence."""
        return list(enumerate(self.corpus))


class AgentRunner(ABC):
    """Base class for every detection agent.

    Each agent produces one :class:`AgentScore` per example. Subclasses set the
    ``agent_name`` / ``family`` / ``access_level`` class attributes and
    implement :meth:`score_example`.
    """

    agent_name: str = "agent"
    family: str = "membership"
    access_level: str = "black"
    default_confidence: float = 0.5

    def __init__(self, ctx: AgentContext) -> None:
        self.ctx = ctx

    # ------------------------------------------------------------ abstract --
    @abstractmethod
    def score_example(self, ex: BenchmarkExample) -> AgentScore:
        """Score one benchmark example -> an :class:`AgentScore`."""

    # --------------------------------------------------------------- utils --
    def run(self, examples: list[BenchmarkExample]) -> list[AgentScore]:
        """Score examples, optionally in parallel (bounded worker pool)."""
        import concurrent.futures

        if len(examples) <= 1:
            return [self.score_example(ex) for ex in examples]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            return list(pool.map(self.score_example, examples))

    def degraded_score(self, ex: BenchmarkExample, reason: str) -> AgentScore:
        """A neutral, low-confidence score for signals the backend cannot produce."""
        return AgentScore(
            example_id=ex.id,
            agent=self.agent_name,
            family=self.family,
            access_level=self.access_level,
            score=0.5,
            raw_value=0.0,
            confidence=0.0,
            evidence=[
                _evidence(self, ex, description=f"skipped: {reason}", degraded=True)
            ],
        )


def _evidence(runner: AgentRunner, ex: BenchmarkExample, **kwargs):
    from contamcheck.models.evidence import Evidence

    return Evidence(
        agent=runner.agent_name,
        example_id=ex.id,
        description=kwargs.pop("description", ""),
        detail=kwargs.pop("detail", {}),
        artifact_ref=kwargs.pop("artifact_ref", ""),
        degraded=kwargs.pop("degraded", False),
    )
