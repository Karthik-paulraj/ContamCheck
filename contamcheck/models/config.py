"""Audit configuration."""

from __future__ import annotations

from dataclasses import dataclass, field

# Access levels per the paper: white-box (weights/logprobs), gray-box (API but
# richer signals), black-box (query-only).
ACCESS_LEVELS = ("white", "gray", "black")

BACKENDS = ("simulator", "anthropic", "openai", "ollama", "lmstudio")


@dataclass
class AuditConfig:
    """Everything that tunes one contamination audit run.

    ``agents`` is an explicit allowlist override; when ``None`` the access-level
    mapping in :mod:`contamcheck.agents` decides which agents run.
    """

    backend: str = "simulator"
    model_name: str = "contamcheck-simulator"
    access_level: str = "white"  # white | gray | black
    agents: list[str] | None = None  # allowlist override; None = by access level
    corpus_path: str | None = None  # None -> bundled training_corpus.txt
    validation_path: str | None = None  # None -> bundled validation_set.json
    ngram_n: int = 13
    min_k_percent: float = 0.20
    perturbation_types: list[str] = field(
        default_factory=lambda: ["synonym", "entity", "negation", "shuffle"]
    )
    enable_dcq: bool = False
    enable_icl_disruption: bool = False
    threshold: float = 0.5
    fdr: bool = True
    fdr_alpha: float = 0.05
    confidence_level: float = 0.95
    max_refinement_rounds: int = 2
    seed: int = 42
    validation_size: int = 8
    simulator_memorize: str = "contaminated"  # contaminated | all | none
