"""Character n-gram cosine similarity (numpy-only provenance fallback).

Cheap and dependency-free: compare the question against every corpus document by
overlap of character n-gram counts. A verbatim (or lightly paraphrased) embedded
question shares a large fraction of its char-4-grams with its source document.
"""

from __future__ import annotations

import math
import re
from collections import Counter

_SPACE_RE = re.compile(r"\s+")


class CharNgramSimilarity:
    """Cosine similarity between a query and the corpus over char n-grams."""

    def __init__(self, corpus: list[str], n: int = 4) -> None:
        self.n = n
        self.corpus = corpus
        self._doc_grams: list[Counter] = [self._grams(doc) for doc in corpus]

    @staticmethod
    def _clean(text: str) -> str:
        # Casefold and collapse whitespace; keep punctuation-free text compact.
        return _SPACE_RE.sub(" ", text.casefold()).strip()

    def _grams(self, text: str) -> Counter:
        s = self._clean(text)
        if len(s) < self.n:
            return Counter({s: 1}) if s else Counter()
        return Counter(s[i : i + self.n] for i in range(len(s) - self.n + 1))

    @staticmethod
    def _cosine(a: Counter, b: Counter) -> float:
        if not a or not b:
            return 0.0
        common = set(a) & set(b)
        num = sum(a[c] * b[c] for c in common)
        denom = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(
            sum(v * v for v in b.values())
        )
        return num / denom if denom else 0.0

    def top_matches(self, query: str, k: int = 3) -> tuple[list[tuple[int, str, float]], float]:
        """Return ``(top_k [(line_no, doc, cosine)], max_cosine)``."""
        qg = self._grams(query)
        scores = [
            (i, doc, self._cosine(qg, self._doc_grams[i]))
            for i, doc in enumerate(self.corpus)
        ]
        scores.sort(key=lambda t: -t[2])
        return scores[:k], (scores[0][2] if scores else 0.0)
