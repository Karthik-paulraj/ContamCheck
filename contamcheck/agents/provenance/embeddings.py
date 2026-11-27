"""Optional sentence-transformers embedder.

The ``embeddings`` extra pulls ``sentence-transformers`` (and downloads a ~90 MB
model on first use), so this is deliberately behind a factory that returns
``None`` when the dependency is absent — the provenance agent then falls back to
:class:`~contamcheck.agents.provenance.char_ngram.CharNgramSimilarity` and marks
the embedding signal as degraded.
"""

from __future__ import annotations

import threading
from typing import Any

_lock = threading.Lock()
_embedder: Any = None


def get_embedder() -> Any | None:
    """Lazily load and cache a sentence-transformer model, or ``None``."""
    global _embedder
    if _embedder is not None:
        return _embedder or None  # False (failed once) reads back as None
    with _lock:
        if _embedder is not None:
            return _embedder or None  # False (failed once) reads back as None
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            _embedder = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception as exc:  # noqa: BLE001 - ImportError or download failure
            from contamcheck.utils.logging import get_logger

            get_logger("provenance").warning(
                "sentence-transformers unavailable; falling back to char n-grams: %s", exc
            )
            _embedder = False  # remember the failure, avoid retrying each call
        return _embedder or None


def embedding_similarity(query: str, docs: list[str]) -> tuple[list[tuple[int, str, float]], bool]:
    """Cosine similarity of ``query`` against each ``doc``.

    Returns ``(top_matches, available)``. ``available`` is False when the
    embedder could not be loaded (caller records ``degraded=True``).
    """
    import numpy as np

    model = get_embedder()
    if not model:
        return [], False

    emb = model.encode([query] + docs, normalize_embeddings=True)
    q_vec = emb[0]
    doc_vecs = emb[1:]
    sims = np.dot(doc_vecs, q_vec)
    order = np.argsort(-sims)
    top = [(int(i), docs[i], float(sims[i])) for i in order]
    return top, True
