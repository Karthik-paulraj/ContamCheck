"""Min-K% probability agent (Min-K% Pro / memorization detector).

A memorized example has anomalously high probabilities on its *least* likely
tokens (bottom K%). The agent compares the suspect example's Min-K score against
the mean Min-K over the known-clean validation set, normalizing into [0, 1].
"""

from __future__ import annotations

import math

import numpy as np

from contamcheck.agents.base import AgentRunner, _evidence
from contamcheck.models.benchmark import BenchmarkExample
from contamcheck.models.scores import AgentScore


class MinKAgent(AgentRunner):
    agent_name = "min_k"
    family = "membership"
    access_level = "white"
    default_confidence = 0.6

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._baseline: float | None = None

    def _min_k(self, text: str) -> float:
        lp = self.ctx.backend.token_logprobs(text)
        if not lp:
            return 0.0
        k = max(1, int(self.ctx.config.min_k_percent * len(lp)))
        bottom = sorted(lp)[:k]
        return float(math.exp(float(np.mean(bottom))))

    def _baseline_value(self) -> float:
        if self._baseline is not None:
            return self._baseline
        if not self.ctx.validation or not self.ctx.validation.examples:
            raise RuntimeError("min_k agent needs a validation set")
        vals = [self._min_k(ex.question) for ex in self.ctx.validation.examples]
        self._baseline = float(np.mean(vals))
        return self._baseline

    def score_example(self, ex: BenchmarkExample) -> AgentScore:
        if not self.ctx.backend.supports_logprobs():
            return self.degraded_score(ex, "backend has no log-probabilities")

        mk = self._min_k(ex.question)
        baseline = self._baseline_value()
        score = max(0.0, min(1.0, (mk - baseline) / (1.0 - baseline + 1e-9)))

        return AgentScore(
            example_id=ex.id,
            agent=self.agent_name,
            family=self.family,
            access_level=self.access_level,
            score=score,
            raw_value=mk,
            confidence=self.default_confidence,
            evidence=[
                _evidence(
                    self,
                    ex,
                    description=(
                        f"Min-K({self.ctx.config.min_k_percent:.0%}) = {mk:.4f} vs "
                        f"validation baseline {baseline:.4f}"
                    ),
                    detail={
                        "min_k": mk,
                        "baseline": baseline,
                        "k_percent": self.ctx.config.min_k_percent,
                    },
                )
            ],
        )
