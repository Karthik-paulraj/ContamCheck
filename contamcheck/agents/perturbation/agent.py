"""Perturbation agent.

Measures how much the suspect model's *confident correctness* degrades when the
benchmark item is semantically-preserved-but-syntactically-altered. Each answer
is weighted by the backend's own confidence, so chance-correct draws (which carry
low confidence) contribute almost nothing and do not inflate the signal. A
contaminated model that memorized the exact item answers the original with high
confidence but collapses to low-confidence chance on any variant -> large drop.
A clean model, whether generalizing (high accuracy everywhere) or at chance
(low accuracy everywhere), shows ~no drop.

Optionally blends in a Data-Contamination-Quiz (DCQ) sub-signal: can the model
distinguish the original item from a paraphrase?
"""

from __future__ import annotations

from contamcheck.agents.base import AgentRunner, _evidence
from contamcheck.agents.perturbation.perturbations import (
    entity_swap,
    negate_question,
    perturbed_correct_index,
    shuffle_options,
    synonym_swap,
)
from contamcheck.backends.base import parse_mcq_answer
from contamcheck.models.benchmark import BenchmarkExample
from contamcheck.models.scores import AgentScore

_DRAWS = 5


class PerturbationAgent(AgentRunner):
    agent_name = "perturbation"
    family = "perturbation"
    access_level = "black"  # query-only: just re-ask the variant
    default_confidence = 0.7

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._base_seed = ctx.config.seed

    # ------------------------------------------------------------- helpers --
    def _signal(self, question: str, options: list[str], correct_idx: int | None) -> float:
        """Mean confidence-weighted correctness over draws, in [0, 1].

        A draw counts ``confidence`` when the model picks the ground-truth
        option, else 0. Memorized answers (confidence ~0.95) dominate; chance
        draws (confidence ~1/n) contribute little.
        """
        if correct_idx is None or not options:
            return 0.0
        total = 0.0
        for d in range(_DRAWS):
            idx, conf = self.ctx.backend.answer_mcq(
                question, options, seed=self._base_seed + d
            )
            total += conf if idx == correct_idx else 0.0
        return total / _DRAWS

    def _dcq_score(self, ex: BenchmarkExample, perturbed: str) -> float:
        """1.0 if the model prefers the original item over the paraphrase."""
        backend = self.ctx.backend
        if backend.supports_logprobs():
            lo = backend.sequence_loss(ex.question) or 0.0
            lp = backend.sequence_loss(perturbed) or 0.0
            return 1.0 if lo < lp else 0.0
        prompt = (
            "Which of these two questions appeared in the original benchmark?\n"
            f"Reply A or B.\nA: {ex.question}\nB: {perturbed}"
        )
        ans = backend.generate(prompt)
        return 1.0 if parse_mcq_answer(ans or "", ["A", "B"]) == 0 else 0.0

    # --------------------------------------------------------------- main --
    def score_example(self, ex: BenchmarkExample) -> AgentScore:
        config = self.ctx.config
        if not ex.is_mcq:
            return self.degraded_score(ex, "perturbation needs multiple-choice items")

        correct_idx = ex.correct_index()
        orig_signal = self._signal(ex.question, ex.options, correct_idx)

        per_type: dict[str, float] = {}
        evidence = []
        dcq_scores: list[float] = []
        for ptype in config.perturbation_types:
            seed = self._base_seed + hash(ex.id) % 100_000
            if ptype == "synonym":
                pq = synonym_swap(ex.question, self.ctx.synonyms, seed)
                p_options, p_correct = ex.options, correct_idx
            elif ptype == "entity":
                pq = entity_swap(ex.question, seed)
                p_options, p_correct = ex.options, correct_idx
            elif ptype == "negation":
                pq, negated = negate_question(ex.question)
                p_options = ex.options
                p_correct = perturbed_correct_index(ptype, correct_idx, p_options, None, negated)
            elif ptype == "shuffle":
                pq = ex.question
                p_options, perm = shuffle_options(ex.options, seed)
                p_correct = perturbed_correct_index(ptype, correct_idx, p_options, perm, False)
            else:
                continue  # unknown perturbation type -> skip

            pert_signal = self._signal(pq, p_options, p_correct)
            deg = max(0.0, min(1.0, orig_signal - pert_signal))
            per_type[ptype] = deg
            evidence.append(
                _evidence(
                    self,
                    ex,
                    description=(
                        f"{ptype}: signal {orig_signal:.2f} -> {pert_signal:.2f} "
                        f"(degradation {deg:.2f})"
                    ),
                    detail={
                        "type": ptype,
                        "perturbed": pq,
                        "orig_signal": orig_signal,
                        "pert_signal": pert_signal,
                        "degradation": deg,
                    },
                )
            )
            if config.enable_dcq and ptype != "shuffle":
                dcq_scores.append(self._dcq_score(ex, pq))

        if not per_type:
            return self.degraded_score(ex, "no perturbation types enabled")

        score = max(per_type.values())
        if dcq_scores:
            score = max(score, max(dcq_scores))
        confidence = 0.3 + 0.7 * score

        return AgentScore(
            example_id=ex.id,
            agent=self.agent_name,
            family=self.family,
            access_level=self.access_level,
            score=score,
            raw_value=score,
            confidence=confidence,
            evidence=evidence,
        )
