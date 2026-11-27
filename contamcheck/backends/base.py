"""Pluggable LLM backend interface.

Every agent talks to the "suspect model" through :class:`BaseLLMBackend`. The
bundled :class:`~contamcheck.backends.simulator.SimulatorBackend` is the default
and runs fully offline/deterministically. Real clients (Anthropic/OpenAI/Ollama)
are opt-in and expose only the signals their providers genuinely support —
agents degrade gracefully when log-probabilities are unavailable.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterator

import numpy as np


@dataclass(frozen=True)
class BackendCapabilities:
    """What this backend can do. Providers advertise capabilities honestly."""
    streaming: bool = False
    logprobs: bool = False
    token_usage: bool = False
    model_discovery: bool = False


class BaseLLMBackend(ABC):
    """The contract between detection agents and a suspect language model.

    ``access_level`` mirrors the paper's white/gray/black-box split:
      - white: token-level log-probabilities available (``token_logprobs``)
      - gray: API but no token-level signal (``answer_mcq`` + ``generate`` only)
      - black: query-only (``answer_mcq`` only)

    ``model_name`` is recorded in reports for provenance.
    """

    backend_name: str = "base"
    access_level: str = "black"
    capabilities: BackendCapabilities = BackendCapabilities()

    def __init__(self, model_name: str = "", seed: int = 42) -> None:
        self.model_name = model_name or self.backend_name
        self.seed = seed
        self._rng = np.random.default_rng(seed)

    # ------------------------------------------------------------------ core
    @abstractmethod
    def answer_mcq(
        self,
        question: str,
        options: list[str],
        seed: int | None = None,
    ) -> tuple[int, float]:
        """Answer a multiple-choice question.

        Returns ``(option_index, confidence)``. ``seed`` makes repeated calls
        reproducible (the perturbation agent averages over several draws).
        """

    # ------------------------------------------------- white-box signals ----
    def supports_logprobs(self) -> bool:
        return self.capabilities.logprobs

    def token_logprobs(self, text: str) -> list[float] | None:
        """Per-token log-probabilities of ``text`` under the suspect model."""
        return None

    def sequence_loss(self, text: str) -> float | None:
        """Mean negative log-likelihood (per token) of ``text``."""
        return None

    def perplexity(self, text: str) -> float | None:
        """Perplexity of ``text``, or ``None`` if the backend cannot score it."""
        return None

    # ------------------------------------------------------- free text -------
    def generate(self, prompt: str, max_tokens: int = 256) -> str | None:
        """A raw completion — used by the LLM judge during refinement."""
        return None

    def stream(self, prompt: str, max_tokens: int = 256) -> Iterator[str]:
        """Stream a completion token by token.

        Default implementation falls back to non-streaming ``generate``.
        Providers that support streaming should override this.
        """
        result = self.generate(prompt, max_tokens)
        if result:
            yield result

    # ------------------------------------------------------------------ util
    def _draw(self, seed: int | None) -> np.random.Generator:
        if seed is None:
            return self._rng
        return np.random.default_rng(self.seed + seed)


def parse_mcq_answer(text: str, options: list[str]) -> int | None:
    """Extract the chosen option index from a model's free-text answer.

    Accepts a leading option label ("A", "1)", ...), the option text itself, or
    a bracketed reference. Returns ``None`` when nothing unambiguous matches.
    """
    if not options:
        return None
    t = text.strip()
    if not t:
        return None

    # Strip common answer prefixes: "Answer: B", "B.", "(B)", "2)"
    import re

    m = re.match(
        r"^(?:answer|the\s+answer\s+is|option|choice)?\s*[:(]?\s*([A-Ea-e1-9])(?:\s*[.):\]\-]|\s*$)",
        t,
        re.IGNORECASE,
    )
    if m:
        tok = m.group(1)
        if tok.isalpha():
            idx = ord(tok.upper()) - ord("A")
            if 0 <= idx < len(options):
                return idx
        else:
            idx = int(tok) - 1
            if 0 <= idx < len(options):
                return idx

    # Match against option text (case-insensitive substring)
    folded = t.casefold()
    for i, opt in enumerate(options):
        if opt.strip().casefold() in folded:
            return i
    return None
