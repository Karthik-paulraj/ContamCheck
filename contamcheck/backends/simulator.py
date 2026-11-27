"""Deterministic simulator backend.

The simulator is a caricature of a contaminated model: it memorises a "training
corpus" via exact n-gram hits and a question->answer map, and behaves at chance
everywhere else. It exists so the whole framework runs offline and
reproducibly, and so every agent's signal points the same way:

  - a contaminated example (its text embedded in the corpus) has near-zero
    perplexity (high memory hit rate), a memorised MCQ answer with high
    confidence (so perturbing it destroys accuracy), and strong n-gram /
    provenance overlap with the corpus;
  - a clean example scores at chance on all of these.

:class:`ReferenceSimulator` is the same model with an *empty* memory — the
"clean reference" the perplexity-differential agent compares the suspect
against.
"""

from __future__ import annotations

import math
from collections import Counter

from contamcheck.backends.base import BaseLLMBackend
from contamcheck.utils.tokenize import normalize_text, tokenize


class MemoryNgramIndex:
    """Exact set of token n-grams (up to ``order``) appearing in the corpus."""

    def __init__(self, docs: list[str], order: int = 5) -> None:
        self.order = order
        self.ngrams: set[tuple[str, ...]] = set()
        for doc in docs:
            toks = tokenize(doc)
            if not toks:
                continue
            for i in range(len(toks)):
                lo = max(0, i - order + 1)
                self.ngrams.add(tuple(toks[lo : i + 1]))

    def __len__(self) -> int:
        return len(self.ngrams)

    def contains(self, ctx: tuple[str, ...]) -> bool:
        return ctx in self.ngrams


def build_token_counter(docs: list[str]) -> Counter[str]:
    counter: Counter[str] = Counter()
    for doc in docs:
        counter.update(tokenize(doc))
    return counter


def _contains_subsequence(haystack: list[str], needle: list[str]) -> bool:
    """Contiguous subsequence test — is ``needle`` a run inside ``haystack``?"""
    if not needle:
        return True
    n, m = len(haystack), len(needle)
    if m > n:
        return False
    for i in range(n - m + 1):
        if haystack[i : i + m] == needle:
            return True
    return False


class SimulatorBackend(BaseLLMBackend):
    """A deterministic memorizing model.

    Parameters
    ----------
    memory_docs:
        The "training corpus". Any 5-gram seen here is "remembered".
    memorized_qa:
        Mapping from :func:`~contamcheck.utils.tokenize.normalize_text`
        question strings to the memorized correct option index.
    background_token_counter:
        Token distribution for the unmemorized background. Defaults to the
        distribution of ``memory_docs``.
    order:
        N-gram order used for the memory index.
    """

    backend_name = "simulator"
    access_level = "white"

    _MEM_HIT_LOGPROB = math.log(0.9)
    _WHOLE_STR_HIT_LOGPROB = math.log(0.95)

    def __init__(
        self,
        memory_docs: list[str],
        memorized_qa: dict[str, int] | None = None,
        background_token_counter: Counter[str] | None = None,
        order: int = 5,
        model_name: str = "contamcheck-simulator",
        seed: int = 42,
    ) -> None:
        super().__init__(model_name=model_name, seed=seed)
        self.memory = MemoryNgramIndex(memory_docs, order=order)
        self.memorized_qa: dict[str, int] = dict(memorized_qa or {})
        self.vocab = list(background_token_counter or build_token_counter(memory_docs))
        self.base_logprob = (
            math.log(1.0 / len(self.vocab)) if self.vocab else math.log(1.0)
        )
        # Whole-document token lists for the "memorized as a unit" check.
        self._doc_tokens: list[list[str]] = [tokenize(d) for d in memory_docs]
        self._verbatim_cache: dict[str, bool] = {}

    # ------------------------------------------------------------ language --
    def supports_logprobs(self) -> bool:
        return True

    def is_verbatim(self, text: str) -> bool:
        """True when ``text``'s tokens occur verbatim inside a corpus document."""
        cached = self._verbatim_cache.get(text)
        if cached is not None:
            return cached
        toks = tokenize(text)
        found = any(
            _contains_subsequence(doc, toks) for doc in self._doc_tokens
        )
        self._verbatim_cache[text] = found
        return found

    def token_logprobs(self, text: str) -> list[float]:
        toks = tokenize(text)
        if not toks:
            return []
        # A question embedded verbatim in the corpus is memorized as a unit:
        # every token (including the context-less leading ones) is fluent.
        if self.is_verbatim(text):
            return [self._WHOLE_STR_HIT_LOGPROB] * len(toks)

        out: list[float] = []
        for i, tok in enumerate(toks):
            ctx = tuple(toks[max(0, i - self.memory.order + 1) : i + 1])
            if self.memory.contains(ctx):
                out.append(self._MEM_HIT_LOGPROB)
            else:
                out.append(self.base_logprob)
        return out

    def sequence_loss(self, text: str) -> float:
        lp = self.token_logprobs(text)
        if not lp:
            return 0.0
        return -float(sum(lp)) / len(lp)

    def perplexity(self, text: str) -> float:
        return float(math.exp(self.sequence_loss(text)))

    # ------------------------------------------------------------- MCQ ----
    def answer_mcq(
        self,
        question: str,
        options: list[str],
        seed: int | None = None,
    ) -> tuple[int, float]:
        rng = self._draw(seed)
        key = normalize_text(question)
        memorized = self.memorized_qa.get(key)
        n = len(options)
        if memorized is not None and 0 <= memorized < n:
            return memorized, 0.95
        return int(rng.integers(n)), 1.0 / max(n, 1)


class ReferenceSimulator(SimulatorBackend):
    """The clean reference: same token distribution, no memory.

    Used by the perplexity-differential agent as the "uncontaminated baseline"
    model. Because nothing is memorized, every token scores at the background
    log-probability and perplexity is ``~vocab_size`` for any text.
    """

    backend_name = "simulator-reference"

    def __init__(
        self,
        background_token_counter: Counter[str] | None = None,
        model_name: str = "contamcheck-reference",
        seed: int = 42,
    ) -> None:
        # Empty memory docs -> empty n-gram index -> uniform background.
        super().__init__(
            memory_docs=[],
            memorized_qa={},
            background_token_counter=background_token_counter,
            model_name=model_name,
            seed=seed,
        )

    def answer_mcq(self, question: str, options: list[str], seed: int | None = None) -> tuple[int, float]:
        # A reference model never answers from memory.
        rng = self._draw(seed)
        return int(rng.integers(len(options))), 1.0 / max(len(options), 1)
