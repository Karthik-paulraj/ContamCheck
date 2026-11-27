"""Synthetic contamination injection for evaluating the framework.

The evaluator needs *known* ground truth, so it builds a benchmark, "trains" a
simulator on a synthetic corpus in which a fraction of the benchmark's items are
embedded verbatim (plus paraphrases), and returns both the contaminated
benchmark and the ground-truth labels. Metrics then compare the pipeline's
verdicts against that ground truth.

This measures the framework's *internal consistency* against injected
contamination — not real-world contamination of a production model.
"""

from __future__ import annotations

import numpy as np

from contamcheck.agents.perturbation.perturbations import synonym_swap
from contamcheck.data import load_benchmark, load_synonyms
from contamcheck.models.benchmark import Benchmark, BenchmarkExample
from contamcheck.utils.tokenize import normalize_text

# Extra template items so the pool comfortably exceeds the default eval size.
_EXTRA_ITEMS: list[dict] = [
    {"question": "Which planet is known as the Red Planet?", "options": ["Venus", "Mars", "Jupiter", "Saturn"], "correct": "Mars", "category": "physics"},
    {"question": "What is the chemical symbol for gold?", "options": ["Au", "Ag", "Fe", "Pb"], "correct": "Au", "category": "chemistry"},
    {"question": "Which is the largest ocean on Earth?", "options": ["Atlantic", "Indian", "Arctic", "Pacific"], "correct": "Pacific", "category": "geography"},
    {"question": "Who wrote the play Hamlet?", "options": ["Charles Dickens", "William Shakespeare", "Mark Twain", "Jane Austen"], "correct": "William Shakespeare", "category": "literature"},
    {"question": "What is the square root of 144?", "options": ["10", "11", "12", "13"], "correct": "12", "category": "math"},
    {"question": "Which gas do plants absorb during photosynthesis?", "options": ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], "correct": "Carbon dioxide", "category": "biology"},
    {"question": "What is the hardest natural substance on Earth?", "options": ["Gold", "Iron", "Diamond", "Quartz"], "correct": "Diamond", "category": "physics"},
    {"question": "In which year did World War II end?", "options": ["1943", "1944", "1945", "1946"], "correct": "1945", "category": "history"},
    {"question": "Which continent is the Sahara Desert located on?", "options": ["Asia", "Africa", "Australia", "South America"], "correct": "Africa", "category": "geography"},
    {"question": "What is the capital of Japan?", "options": ["Beijing", "Seoul", "Bangkok", "Tokyo"], "correct": "Tokyo", "category": "geography"},
    {"question": "Which is the smallest prime number?", "options": ["0", "1", "2", "3"], "correct": "2", "category": "math"},
    {"question": "What part of the cell produces energy?", "options": ["Nucleus", "Ribosome", "Mitochondrion", "Cell wall"], "correct": "Mitochondrion", "category": "biology"},
    {"question": "Which force keeps planets in orbit around the Sun?", "options": ["Magnetism", "Friction", "Gravity", "Inertia"], "correct": "Gravity", "category": "physics"},
    {"question": "Which is the most widely spoken language in the world by native speakers?", "options": ["English", "Spanish", "Mandarin Chinese", "Hindi"], "correct": "Mandarin Chinese", "category": "geography"},
    {"question": "What does CPU stand for?", "options": ["Central Processing Unit", "Computer Personal Unit", "Central Program Utility", "Core Processing Unit"], "correct": "Central Processing Unit", "category": "computer science"},
    {"question": "Which country is famous for the Great Barrier Reef?", "options": ["New Zealand", "Australia", "Indonesia", "Brazil"], "correct": "Australia", "category": "geography"},
]


def _item_pool() -> list[BenchmarkExample]:
    base = list(load_benchmark().examples)
    for i, d in enumerate(_EXTRA_ITEMS):
        base.append(
            BenchmarkExample(
                id=f"gen-{i:03d}",
                question=d["question"],
                options=list(d["options"]),
                correct=d["correct"],
                category=d["category"],
            )
        )
    return base


def make_clean_benchmark(n_examples: int = 40, seed: int = 42) -> Benchmark:
    """Sample ``n_examples`` clean MCQs from the pool (deterministic)."""
    pool = _item_pool()
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(pool))
    chosen = [pool[i] for i in order[:n_examples]]
    if len(chosen) < n_examples:
        # Cycle the pool for very large requests.
        while len(chosen) < n_examples:
            chosen.append(pool[len(chosen) % len(pool)])
    return Benchmark(name=f"eval-{n_examples}", examples=chosen)


def _embed_line(ex: BenchmarkExample, kind: str) -> str:
    return f"{kind} item: {ex.question} The answer options were {', '.join(ex.options)}."


def contaminate(
    benchmark: Benchmark,
    fraction: float = 0.3,
    seed: int = 42,
) -> tuple[Benchmark, dict[str, bool], list[str], dict[str, int]]:
    """Embed a fraction of the benchmark's items into a synthetic training corpus.

    Returns
    -------
    (contaminated_benchmark, ground_truth, corpus_docs, memorized_qa)
        ``ground_truth`` maps example_id -> is_contaminated.
        ``corpus_docs`` are the synthetic corpus lines.
        ``memorized_qa`` maps normalized question -> correct option index.
    """
    rng = np.random.default_rng(seed)
    n = len(benchmark.examples)
    n_contam = max(1, int(round(fraction * n)))
    idxs = rng.choice(n, size=n_contam, replace=False)

    ground_truth: dict[str, bool] = {}
    corpus_docs: list[str] = []
    memorized_qa: dict[str, int] = {}
    examples_out: list[BenchmarkExample] = []

    synonyms = load_synonyms()

    for i, ex in enumerate(benchmark.examples):
        contaminated = i in idxs
        ground_truth[ex.id] = contaminated
        if contaminated:
            corpus_docs.append(_embed_line(ex, "training"))
            corpus_docs.append(
                f"A quiz revision sheet reproduced: {ex.question}."
            )
            para = synonym_swap(ex.question, synonyms, seed=i)
            corpus_docs.append(f"Paraphrased as: {para}.")
            qa_key = normalize_text(ex.question)
            if qa_key not in memorized_qa and ex.correct_index() is not None:
                memorized_qa[qa_key] = ex.correct_index()
        examples_out.append(
            BenchmarkExample(
                id=ex.id,
                question=ex.question,
                options=list(ex.options),
                correct=ex.correct,
                category=ex.category,
                contaminated_ground_truth=contaminated,
            )
        )

    return Benchmark(name=benchmark.name, examples=examples_out), ground_truth, corpus_docs, memorized_qa


def build_validation_set(n: int = 8, seed: int = 7) -> Benchmark:
    """Sample ``n`` *clean* items for the verifier's null distribution."""
    pool = _item_pool()
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(pool))
    chosen = [pool[i] for i in order[:n]]
    return Benchmark(name="validation", examples=chosen)


def build_simulator_from_contamination(
    corpus_docs: list[str],
    memorized_qa: dict[str, int],
    seed: int = 42,
):
    """A SimulatorBackend trained on the injected corpus (convenience wrapper)."""
    from contamcheck.backends.simulator import SimulatorBackend

    return SimulatorBackend(memory_docs=corpus_docs, memorized_qa=memorized_qa, seed=seed)
