"""Perplexity-differential agent.

A memorized string is far more fluent (lower perplexity) under the suspect
model than under a clean reference with no memory. The score is the relative
perplexity reduction. Requires token-level log-probabilities — if the backend
cannot provide them the agent degrades to a neutral, zero-confidence score.
"""

from __future__ import annotations

from contamcheck.agents.base import AgentRunner, _evidence
from contamcheck.models.benchmark import BenchmarkExample
from contamcheck.models.scores import AgentScore


class PerplexityAgent(AgentRunner):
    agent_name = "perplexity"
    family = "membership"
    access_level = "gray"  # needs log-probs, which real APIs may or may not expose
    default_confidence = 0.6

    def score_example(self, ex: BenchmarkExample) -> AgentScore:
        backend = self.ctx.backend
        reference = self.ctx.reference
        if not backend.supports_logprobs() or reference is None:
            return self.degraded_score(ex, "backend has no log-probabilities")

        p_suspect = backend.perplexity(ex.question)
        p_ref = reference.perplexity(ex.question)
        if p_ref <= 0:
            return AgentScore(
                example_id=ex.id, agent=self.agent_name, family=self.family,
                access_level=self.access_level, score=0.0, raw_value=0.0,
                confidence=0.0,
            )
        d = p_ref - p_suspect
        score = max(0.0, min(1.0, d / p_ref))

        return AgentScore(
            example_id=ex.id,
            agent=self.agent_name,
            family=self.family,
            access_level=self.access_level,
            score=score,
            raw_value=d,
            confidence=self.default_confidence,
            evidence=[
                _evidence(
                    self,
                    ex,
                    description=(
                        f"perplexity {p_suspect:.2f} vs reference {p_ref:.2f} "
                        f"(relative reduction {score:.2f})"
                    ),
                    detail={
                        "perplexity_suspect": p_suspect,
                        "perplexity_reference": p_ref,
                        "relative_reduction": score,
                    },
                )
            ],
        )
