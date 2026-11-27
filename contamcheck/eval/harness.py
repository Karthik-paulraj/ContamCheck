"""Evaluation harness: inject contamination, run the pipeline, score metrics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from contamcheck.eval.injector import contaminate, make_clean_benchmark
from contamcheck.eval.metrics import (
    EvalMetrics,
    agreement_score,
    confusion_matrix,
    precision_recall_fdr,
    roc_auc,
)
from contamcheck.graph.pipeline import AuditPipeline
from contamcheck.models.config import AuditConfig


class EvaluationHarness:
    """Run the contamination-audit pipeline against injected ground truth."""

    def __init__(self, config: AuditConfig | None = None) -> None:
        self.base_config = config or AuditConfig(backend="simulator", access_level="white")

    def run(
        self,
        n_examples: int = 40,
        contamination: float = 0.3,
        seed: int = 42,
        access_level: str | None = None,
    ) -> EvalMetrics:
        """One evaluation run -> EvalMetrics."""
        from contamcheck.backends.simulator import SimulatorBackend

        bm = make_clean_benchmark(n_examples=n_examples, seed=seed)
        cbm, ground_truth, corpus_docs, mem_qa = contaminate(bm, contamination, seed)
        backend = SimulatorBackend(memory_docs=corpus_docs, memorized_qa=mem_qa, seed=seed)

        cfg = AuditConfig(
            backend="simulator",
            access_level=access_level or self.base_config.access_level,
            threshold=self.base_config.threshold,
            fdr=self.base_config.fdr,
            fdr_alpha=self.base_config.fdr_alpha,
            confidence_level=self.base_config.confidence_level,
            max_refinement_rounds=self.base_config.max_refinement_rounds,
            seed=seed,
        )
        pipe = AuditPipeline(backend=backend, config=cfg, corpus=corpus_docs)
        report = pipe.run(cbm)

        preds = [v.is_contaminated for v in report.verdicts]
        labels = [bool(ground_truth[v.example_id]) for v in report.verdicts]
        scores = [v.probability for v in report.verdicts]

        conf = confusion_matrix(preds, labels)
        precision, recall, fdr = precision_recall_fdr(conf)
        auc, points = roc_auc(scores, labels)
        agreement = agreement_score(preds, report.summary.per_agent_agreement)

        return EvalMetrics(
            precision=precision,
            recall=recall,
            fdr=fdr,
            roc_auc=auc,
            agreement=agreement,
            confusion=conf,
            roc_points=points,
        )

    def run_sweep(
        self,
        fractions=(0.1, 0.3, 0.5),
        seeds=(1, 2, 3),
        n_examples: int = 40,
    ) -> pd.DataFrame:
        """Sweep contamination fractions x seeds -> one row per (fraction, seed)."""
        rows = []
        for frac in fractions:
            for seed in seeds:
                m = self.run(n_examples=n_examples, contamination=frac, seed=seed)
                rows.append({"fraction": frac, "seed": seed, **m.as_dict()})
        return pd.DataFrame(rows)


def summarize(metrics: EvalMetrics) -> str:
    """Human-readable single-line summary of one evaluation run."""
    return (
        f"precision={metrics.precision:.2f} recall={metrics.recall:.2f} "
        f"FDR={metrics.fdr:.2f} AUC-ROC={metrics.roc_auc:.2f} "
        f"agreement={metrics.agreement:.2f} "
        f"(TP={metrics.confusion.tp} FP={metrics.confusion.fp} "
        f"FN={metrics.confusion.fn} TN={metrics.confusion.tn} "
        f"inconclusive={metrics.confusion.inconclusive})"
    )
