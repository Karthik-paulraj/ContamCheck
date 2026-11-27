"""Evaluation metrics containers (evaluation harness output)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ConfusionMatrix:
    """TP/FP/FN/TN plus a separately tracked inconclusive count."""

    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0
    inconclusive: int = 0


@dataclass
class EvalMetrics:
    """Metrics for one synthetic-contamination evaluation run."""

    precision: float = 0.0
    recall: float = 0.0
    fdr: float = 0.0
    roc_auc: float = 0.5
    agreement: float = 0.0
    confusion: ConfusionMatrix = field(default_factory=ConfusionMatrix)
    roc_points: list[tuple[float, float]] = field(default_factory=list)  # (fpr, tpr)
    n_examples: int = 0
    contamination_fraction: float = 0.0
    seed: int = 0
