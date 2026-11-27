"""N-gram overlap agent.

Matches contiguous token n-grams of the question against the (bundled or user
supplied) training-corpus index. ``n`` adapts to short questions via
``n_eff = min(config.ngram_n, max(5, len(tokens)))`` so even brief items get a
selective fingerprint. The score is the fraction of the question's n-grams that
appear verbatim in the corpus — near 1.0 for embedded text, ~0 for clean text.
"""

from __future__ import annotations

from contamcheck.agents.base import AgentRunner, _evidence
from contamcheck.models.benchmark import BenchmarkExample
from contamcheck.models.scores import AgentScore
from contamcheck.utils.tokenize import tokenize


class NGramAgent(AgentRunner):
    agent_name = "n_gram"
    family = "membership"
    access_level = "black"  # query + corpus index suffice
    default_confidence = 0.8

    def score_example(self, ex: BenchmarkExample) -> AgentScore:
        config = self.ctx.config
        toks = tokenize(ex.question)
        if not toks:
            return self.degraded_score(ex, "empty question")

        n = min(config.ngram_n, max(5, len(toks)))
        total = len(toks) - n + 1
        if total <= 0:
            return AgentScore(
                example_id=ex.id, agent=self.agent_name, family=self.family,
                access_level=self.access_level, score=0.0, raw_value=0.0,
                confidence=self.default_confidence,
            )

        index = self.ctx.corpus_ngram_index(n)
        matched_grams: list[tuple[str, ...]] = []
        line_hits: list[int] = []
        longest_run = 0
        cur = 0
        for i in range(total):
            gram = tuple(toks[i : i + n])
            if gram in index:
                matched_grams.append(gram)
                line_hits.append(index[gram])
                cur += 1
                longest_run = max(longest_run, cur)
            else:
                cur = 0

        raw = len(matched_grams) / total
        score = min(1.0, raw)

        # Evidence: which corpus lines carried the matches, and the longest run.
        from collections import Counter

        line_counts = Counter(line_hits)
        top_lines = [self.ctx.corpus[ln] for ln, _ in line_counts.most_common(3)]

        return AgentScore(
            example_id=ex.id,
            agent=self.agent_name,
            family=self.family,
            access_level=self.access_level,
            score=score,
            raw_value=raw,
            confidence=self.default_confidence,
            evidence=[
                _evidence(
                    self,
                    ex,
                    description=(
                        f"{len(matched_grams)}/{total} {n}-grams matched the corpus "
                        f"(longest run {longest_run})"
                    ),
                    detail={
                        "n": n,
                        "matched": len(matched_grams),
                        "total": total,
                        "longest_run": longest_run,
                        "matched_grams": [" ".join(g) for g in matched_grams[:8]],
                    },
                    artifact_ref="; ".join(f"line {ln}" for ln in line_counts),
                )
            ],
        )
