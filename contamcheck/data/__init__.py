"""Bundled data accessors.

Everything the pipeline needs is shipped inside the package so the default
build runs fully offline:
  - ``benchmarks/mmlu_style_sample.json``  : the demo benchmark (24 MCQs)
  - ``corpus/training_corpus.txt``         : fake "training corpus" the
                                             SimulatorBackend memorizes and the
                                             n-gram / provenance agents search
  - ``validation/validation_set.json``     : known-clean questions used to build
                                             the statistical verifier's null
  - ``synonyms.json``                      : synonym pairs for perturbation
"""

from __future__ import annotations

import json
import os
from typing import Any

from contamcheck.models.benchmark import Benchmark
from contamcheck.utils.serialization import from_dict

_DATA_DIR = os.path.dirname(os.path.abspath(__file__))


def get_data_path(*parts: str) -> str:
    """Absolute path into the bundled data directory."""
    return os.path.join(_DATA_DIR, *parts)


def load_benchmark(name: str = "mmlu_style_sample.json") -> Benchmark:
    """Load a bundled benchmark file as a :class:`Benchmark`."""
    path = get_data_path("benchmarks", name)
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return from_dict(Benchmark, raw)


def load_benchmark_json(path: str) -> Benchmark:
    """Load an arbitrary benchmark JSON file as a :class:`Benchmark`."""
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return from_dict(Benchmark, raw)


def load_corpus(path: str | None = None) -> list[str]:
    """Load a corpus file (one document per line).

    Defaults to the bundled ``training_corpus.txt``.
    """
    if path is None:
        path = get_data_path("corpus", "training_corpus.txt")
    with open(path, "r", encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip()]


def load_synonyms(path: str | None = None) -> dict[str, list[str]]:
    """Load the synonym map (word -> list of alternative words)."""
    if path is None:
        path = get_data_path("synonyms.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_validation_set(path: str | None = None) -> Benchmark:
    """Load the clean validation set used to build the verifier's null."""
    if path is None:
        path = get_data_path("validation", "validation_set.json")
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return from_dict(Benchmark, raw)


def list_benchmarks() -> list[str]:
    """Names of bundled benchmark files."""
    d = get_data_path("benchmarks")
    return sorted(f for f in os.listdir(d) if f.endswith(".json"))


def _example_dicts() -> list[dict[str, Any]]:  # pragma: no cover - introspection helper
    raw = load_benchmark()
    return [{"id": e.id, "question": e.question} for e in raw.examples]
