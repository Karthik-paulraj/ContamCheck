"""Benchmark example schema validation (Phase 1 of the workflow).

A well-formed benchmark example for ContamCheck:
  - has a non-empty ``id``
  - has a non-empty ``question``
  - if it has options, they are all non-empty strings
  - ``correct`` is optional; when present it should be non-empty

Malformed examples are reported (not silently dropped) so the orchestrator can
surface them in the report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_example(ex: Any) -> ValidationResult:
    """Validate a single benchmark example (dict or dataclass)."""
    result = ValidationResult()
    if not hasattr(ex, "id") or not getattr(ex, "id", ""):
        result.errors.append("missing or empty 'id'")
    if not hasattr(ex, "question") or not str(getattr(ex, "question", "")).strip():
        result.errors.append("missing or empty 'question'")
    options = getattr(ex, "options", None) or []
    if options is not None and not isinstance(options, list):
        result.errors.append("'options' must be a list")
    else:
        for i, opt in enumerate(options):
            if not str(opt).strip():
                result.warnings.append(f"option[{i}] is empty")
    correct = getattr(ex, "correct", None)
    if correct is not None and not str(correct).strip():
        result.warnings.append("'correct' is empty")
    return result


def validate_benchmark_dict(data: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    """Validate a raw benchmark JSON dict.

    Returns ``(valid_examples, errors)`` where ``errors`` is a list of
    ``{"index": int, "errors": [...]}`` records describing dropped examples.
    """
    examples = data.get("examples", [])
    if not isinstance(examples, list):
        return [], [{"index": -1, "errors": ["'examples' must be a list"]}]

    valid: list[dict] = []
    errors: list[dict] = []
    for i, raw in enumerate(examples):
        if not isinstance(raw, dict):
            errors.append({"index": i, "errors": ["example must be an object"]})
            continue
        ex = _example_from_dict(raw)
        vr = validate_example(ex)
        if vr.ok:
            valid.append(raw)
        else:
            errors.append({"index": i, "errors": vr.errors})
    return valid, errors


def _example_from_dict(raw: dict[str, Any]) -> Any:
    # Minimal shim so validate_example works on raw dicts too.
    from types import SimpleNamespace

    return SimpleNamespace(
        id=raw.get("id", ""),
        question=raw.get("question", ""),
        options=raw.get("options", []) or [],
        correct=raw.get("correct"),
        category=raw.get("category", ""),
        contaminated_ground_truth=raw.get("contaminated_ground_truth"),
    )
