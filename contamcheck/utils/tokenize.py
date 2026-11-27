"""Deterministic tokenizer shared by the simulator and the detection agents.

Keeping one tokenizer means the n-gram agent, the perturbed-text comparators,
and the simulator all have the same view of "text".
"""

from __future__ import annotations

import re
import unicodedata

_WORD_RE = re.compile(r"[^\W\d_]+|\d+", re.UNICODE)
_PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)


def normalize_text(text: str) -> str:
    """Lowercase, strip accents/diacritics, drop punctuation, collapse whitespace.

    Used to key the simulator's memorized-QA map and to build n-grams, so that
    trivial surface differences (capitalisation, spacing, a trailing '?') do not
    split what is semantically the same string.
    """
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = _PUNCT_RE.sub(" ", text)
    return " ".join(text.casefold().split())


def tokenize(text: str) -> list[str]:
    """Lowercase, split into alphanumeric tokens, drop empties.

    Digits are kept as single tokens so numeric answers/options still align
    between the question and the corpus.
    """
    return [t.casefold() for t in _WORD_RE.findall(normalize_text(text))]
