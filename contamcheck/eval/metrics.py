"""Evaluation metrics: confusion, precision/recall/FDR, ROC-AUC, agreement.

Numpy-only (hand-rolled trapezoidal ROC), so the eval harness has no dependency
on sklearn even though it happens to be installed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Confusion:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0
    inconclusive: int = 0

    @property
    def total(self) -> int:
        return self.tp + self.fp + self.fn + self.tn + self.inconclusive


@dataclass
class EvalMetrics:
    precision: float
    recall: float
    fdr: float
    roc_auc: float
    agreement: float
    confusion: Confusion
    roc_points: list[tuple[float, float]] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "fdr": round(self.fdr, 4),
            "roc_auc": round(self.roc_auc, 4),
            "agreement": round(self.agreement, 4),
        }


def confusion_matrix(
    predictions: list[bool | None], labels: list[bool]
) -> Confusion:
    """Classify verdicts vs ground truth. ``None`` (inconclusive) = not flagged."""
    conf = Confusion()
    for pred, label in zip(predictions, labels):
        if pred is None:
            conf.inconclusive += 1
        elif pred == label:
            if pred:
                conf.tp += 1
            else:
                conf.tn += 1
        else:
            if pred:
                conf.fp += 1
            else:
                conf.fn += 1
    return conf


def precision_recall_fdr(conf: Confusion) -> tuple[float, float, float]:
    """Precision, recall, and false discovery rate (0.0 when no flags)."""
    if conf.tp + conf.fp == 0:
        precision = 0.0
    else:
        precision = conf.tp / (conf.tp + conf.fp)
    recall = conf.tp / (conf.tp + conf.fn) if conf.tp + conf.fn else 0.0
    fdr = conf.fp / (conf.tp + conf.fp) if conf.tp + conf.fp else 0.0
    return precision, recall, fdr


def roc_auc(scores: list[float], labels: list[bool]) -> tuple[float, list[tuple[float, float]]]:
    """Trapezoidal AUC-ROC over (score, label) pairs, plus the curve points."""
    s = np.asarray(scores, dtype=float)
    y = np.asarray(labels, dtype=bool)
    if len(s) == 0 or y.sum() == 0 or (~y).sum() == 0:
        return 0.5, [(0.0, 0.0), (1.0, 1.0)]

    order = np.argsort(-s)  # descending score
    sorted_s = s[order]
    sorted_y = y[order]

    P = int(sorted_y.sum())
    N = len(sorted_y) - P

    # Thresholds in DESCENDING score order so FPR rises monotonically and the
    # curve is traversed left-to-right (ascending thresholds would reverse it).
    thresholds = np.unique(sorted_s)[::-1]

    points: list[tuple[float, float]] = [(0.0, 0.0)]
    for t in thresholds:
        pred = sorted_s >= t
        tp = int((pred & sorted_y).sum())
        fp = int((pred & ~sorted_y).sum())
        f = fp / N
        tt = tp / P
        if abs(points[-1][0] - f) < 1e-12:
            points[-1] = (f, max(points[-1][1], tt))  # vertical segment
        else:
            points.append((f, tt))
    if points[-1] != (1.0, 1.0):
        points.append((1.0, 1.0))

    f_arr = np.array([p[0] for p in points])
    t_arr = np.array([p[1] for p in points])
    if hasattr(np, "trapezoid"):
        auc = float(np.trapezoid(t_arr, f_arr))
    else:  # numpy < 2.0 fallback
        auc = float(np.sum((t_arr[:-1] + t_arr[1:]) * (f_arr[1:] - f_arr[:-1]) / 2.0))
    return auc, points


def agreement_score(
    predictions: list[bool | None],
    agent_agreement: dict[str, float],
) -> float:
    """Mean per-agent agreement with final verdicts (from the report summary)."""
    if not agent_agreement:
        return 0.0
    return float(np.mean(list(agent_agreement.values())))
