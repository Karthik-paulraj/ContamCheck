"""Loss-based membership-inference agent.

Tests whether the example's loss under the suspect model is an outlier relative
to the known-clean validation set. If the example was memorized, its loss is far
below the clean null -> the one-sided p-value ``Phi(-z)`` approaches 1.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import norm

from contamcheck.agents.base import AgentRunner, _evidence
from contamcheck.models.benchmark import BenchmarkExample
from contamcheck.models.scores import AgentScore


class MiaLossAgent(AgentRunner):
    agent_name = "mia_loss"
    family = "membership"
    access_level = "white"
    default_confidence = 0.7

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._null: tuple[float, float] | None = None

    def _null_stats(self) -> tuple[float, float]:
        """(mu, sigma) of clean validation losses under the suspect model."""
        if self._null is not None:
            return self._null
        if not self.ctx.validation or not self.ctx.validation.examples:
            raise RuntimeError("mia_loss agent needs a validation set")
        losses = [
            self.ctx.backend.sequence_loss(ex.question)
            for ex in self.ctx.validation.examples
        ]
        losses = [l for l in losses if l is not None]
        mu = float(np.mean(losses))
        sigma = float(np.std(losses))
        self._null = (mu, sigma)
        return self._null

    def score_example(self, ex: BenchmarkExample) -> AgentScore:
        if not self.ctx.backend.supports_logprobs():
            return self.degraded_score(ex, "backend has no log-probabilities")

        mu, sigma = self._null_stats()
        loss_test = self.ctx.backend.sequence_loss(ex.question)
        if loss_test is None:
            return self.degraded_score(ex, "sequence_loss unavailable")

        z = (loss_test - mu) / (sigma + 1e-9)
        score = float(norm.cdf(-z))  # P(loss <= test_loss) under the clean null
        confidence = min(1.0, 0.3 + 0.4 * abs(z))

        return AgentScore(
            example_id=ex.id,
            agent=self.agent_name,
            family=self.family,
            access_level=self.access_level,
            score=score,
            raw_value=z,
            confidence=confidence,
            evidence=[
                _evidence(
                    self,
                    ex,
                    description=(
                        f"test loss {loss_test:.3f} vs validation null "
                        f"(mu={mu:.3f}, sigma={sigma:.3f}); z={z:.2f}, p={score:.3f}"
                    ),
                    detail={
                        "test_loss": loss_test,
                        "null_mean": mu,
                        "null_std": sigma,
                        "z": z,
                        "p_value": score,
                    },
                )
            ],
        )
