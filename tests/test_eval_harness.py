"""Tests for the evaluation harness (synthetic injection + metrics).

The harness measures *internal consistency*: inject known contamination into a
synthetic corpus, run the pipeline, and compare verdicts to ground truth.
"""

from __future__ import annotations

import numpy as np
import pytest

from contamcheck.eval.harness import EvaluationHarness, summarize
from contamcheck.eval.injector import build_validation_set, contaminate, make_clean_benchmark
from contamcheck.eval.metrics import confusion_matrix, precision_recall_fdr, roc_auc


def test_metrics_all_floats_in_range():
    m = EvaluationHarness().run(n_examples=20, contamination=0.5, seed=42)
    for key in ("precision", "recall", "fdr", "roc_auc", "agreement"):
        val = getattr(m, key)
        assert isinstance(val, float), key
        assert 0.0 <= val <= 1.0, (key, val)


def test_smoke_recall_high_and_auc():
    """Directional smoke: perfect-ish separation on injected contamination."""
    m = EvaluationHarness().run(n_examples=20, contamination=0.5, seed=42)
    assert m.recall > 0.9          # contaminated items must be caught
    assert m.precision > 0.5       # flags should mostly be real
    assert m.roc_auc > 0.7         # ranking must separate clearly
    assert m.confusion.inconclusive >= 0
    assert m.confusion.total == 20


def test_smoke_deterministic():
    h = EvaluationHarness()
    m1 = h.run(n_examples=20, contamination=0.3, seed=7)
    m2 = h.run(n_examples=20, contamination=0.3, seed=7)
    assert m1.roc_auc == pytest.approx(m2.roc_auc)
    assert m1.precision == pytest.approx(m2.precision)
    assert m1.recall == pytest.approx(m2.recall)


def test_run_sweep_dataframe():
    df = EvaluationHarness().run_sweep(fractions=(0.1, 0.5), seeds=(1,), n_examples=20)
    expected = {"fraction", "seed", "precision", "recall", "fdr", "roc_auc", "agreement"}
    assert expected <= set(df.columns)
    assert len(df) == 2
    assert sorted(df["fraction"]) == [0.1, 0.5]
    for _, row in df.iterrows():
        assert 0.0 <= row["roc_auc"] <= 1.0
        assert 0.0 <= row["recall"] <= 1.0


def test_summarize_covers_metrics():
    m = EvaluationHarness().run(n_examples=20, contamination=0.5, seed=42)
    s = summarize(m)
    for key in ("precision", "recall", "FDR", "AUC-ROC", "agreement"):
        assert key in s


# ---- pure-metric unit tests (numpy-only ROC) ----

def test_roc_auc_perfect_separation():
    scores = [0.94, 0.95, 0.96] + [0.1, 0.2, 0.3, 0.4]
    labels = [True, True, True] + [False] * 4
    auc, points = roc_auc(scores, labels)
    assert auc == pytest.approx(1.0)
    assert points[0][0] == 0.0          # starts at FPR 0
    assert points[-1] == (1.0, 1.0)     # ends at full TPR/FPR
    # monotone in FPR left-to-right
    fprs = [p[0] for p in points]
    assert fprs == sorted(fprs)


def test_roc_auc_imperfect_separation():
    # One clean example scores above the contaminated mass -> 0.75 by hand.
    scores = [0.94, 0.95, 0.96, 0.97, 0.1, 0.9, 0.3, 0.4]
    labels = [True, True, True, False, False, False, True, False]
    auc, _ = roc_auc(scores, labels)
    assert auc == pytest.approx(0.75)


def test_roc_auc_ties_at_chance():
    auc, _ = roc_auc([0.5] * 6, [True, False, True, False, True, False])
    assert auc == pytest.approx(0.5)


def test_roc_auc_guards_single_class():
    assert roc_auc([0.5, 0.6], [True, True])[0] == pytest.approx(0.5)
    assert roc_auc([0.5, 0.6], [False, False])[0] == pytest.approx(0.5)
    assert roc_auc([], [])[0] == pytest.approx(0.5)


def test_confusion_and_prf():
    conf = confusion_matrix(
        predictions=[True, False, None, True, None, False],
        labels=[True, True, False, False, False, False],
    )
    # pairs: TP, FN, inc, FP, inc, TN
    assert conf.tp == 1 and conf.fp == 1 and conf.fn == 1 and conf.tn == 1
    assert conf.inconclusive == 2
    p, r, fdr = precision_recall_fdr(conf)
    assert p == pytest.approx(0.5)
    assert r == pytest.approx(0.5)
    assert fdr == pytest.approx(0.5)


def test_confusion_zero_flags_no_div_by_zero():
    p, r, fdr = precision_recall_fdr(confusion_matrix([], []))
    assert (p, r, fdr) == (0.0, 0.0, 0.0)


# ---- injector ground-truth integrity ----

def test_injector_ground_truth_matches_benchmark():
    bm = make_clean_benchmark(n_examples=30, seed=42)
    assert len(bm.examples) == 30
    cbm, gt, corpus, mem = contaminate(bm, fraction=0.3, seed=42)
    n = len(cbm.examples)
    n_contam = max(1, int(round(0.3 * n)))
    assert sum(gt.values()) == n_contam
    for ex in cbm.examples:
        # contaminate() always stamps fresh ground truth on the output items.
        assert ex.contaminated_ground_truth == gt[ex.id]
        assert len(ex.options) >= 2
    assert len(corpus) >= n_contam * 2  # verbatim + paraphrase lines per item
    assert len(mem) == n_contam


def test_validation_set_size():
    val = build_validation_set(n=8, seed=7)
    assert len(val.examples) == 8
    assert all(ex.question and len(ex.options) >= 2 for ex in val.examples)
