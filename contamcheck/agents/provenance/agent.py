"""Provenance agent.

Attempts to locate the question (or its paraphrase) inside the training corpus
by lexical and, when available, semantic similarity. High provenance similarity
to a corpus document is evidence the item was seen during training.
"""

from __future__ import annotations

from contamcheck.agents.base import AgentRunner, _evidence
from contamcheck.agents.provenance.char_ngram import CharNgramSimilarity
from contamcheck.agents.provenance.embeddings import embedding_similarity
from contamcheck.models.benchmark import BenchmarkExample
from contamcheck.models.scores import AgentScore


class ProvenanceAgent(AgentRunner):
    agent_name = "provenance"
    family = "provenance"
    access_level = "black"  # corpus lookup + query suffice
    default_confidence = 0.5

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._char_sim = CharNgramSimilarity(ctx.corpus)

    def score_example(self, ex: BenchmarkExample) -> AgentScore:
        char_top, char_max = self._char_sim.top_matches(ex.question, k=3)

        # Semantic similarity is a bonus when sentence-transformers is installed.
        emb_available = False
        emb_top: list[tuple[int, str, float]] = []
        if self.ctx.config.access_level != "black":
            emb_top, emb_available = embedding_similarity(ex.question, self.ctx.corpus)
        emb_max = emb_top[0][2] if emb_top else 0.0

        score = max(char_max, emb_max)
        degraded = not emb_available

        # Evidence: combine the top lexical and semantic matches.
        description = f"max corpus similarity {score:.3f}"
        if degraded:
            description += " (embeddings unavailable; char n-gram only)"
        detail = {
            "char_ngram_max": char_max,
            "embedding_max": emb_max,
            "embeddings_available": emb_available,
            "top_char_matches": [{"line": i, "text": d, "score": s} for i, d, s in char_top],
            "top_embedding_matches": [{"line": i, "text": d, "score": s} for i, d, s in emb_top[:3]],
        }
        artifact_ref = ""
        if char_top:
            artifact_ref = f"line {char_top[0][0]}"
            detail["best_line"] = char_top[0][0]

        return AgentScore(
            example_id=ex.id,
            agent=self.agent_name,
            family=self.family,
            access_level=self.access_level,
            score=score,
            raw_value=char_max,
            confidence=self.default_confidence,
            evidence=[
                _evidence(
                    self,
                    ex,
                    description=description,
                    detail=detail,
                    artifact_ref=artifact_ref,
                    degraded=degraded,
                )
            ],
        )
