"""Benchmark and benchmark-example data classes."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BenchmarkExample:
    """A single benchmark item (typically a multiple-choice question).

    ``options`` is empty for free-form items. ``correct`` holds the answer text
    (may be ``None`` for unlabeled items). ``contaminated_ground_truth`` is only
    set on synthetic/eval data where the true contamination status is known.
    """

    id: str
    question: str
    options: list[str] = field(default_factory=list)
    correct: str | None = None
    category: str = ""
    contaminated_ground_truth: bool | None = None

    @property
    def is_mcq(self) -> bool:
        return len(self.options) >= 2

    def correct_index(self) -> int | None:
        """Index of the correct option in ``options``, or ``None`` if unknown."""
        if not self.options or not self.correct:
            return None
        for i, opt in enumerate(self.options):
            if opt.strip().casefold() == self.correct.strip().casefold():
                return i
        return None


@dataclass
class Benchmark:
    """A named collection of benchmark examples plus arbitrary metadata."""

    name: str
    examples: list[BenchmarkExample] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def by_id(self, example_id: str) -> BenchmarkExample | None:
        for ex in self.examples:
            if ex.id == example_id:
                return ex
        return None
