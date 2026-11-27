"""Deterministic, offline question perturbations.

These transform a benchmark item into a semantically-preserving-but-syntactically-
altered variant WITHOUT an LLM, so the framework runs offline. Each transformer
is deterministic given ``seed``.

A contaminated model that memorized the exact Q&A pair should degrade on these
variants; a clean, generalizing model should mostly survive them.
"""

from __future__ import annotations

import re

from contamcheck.utils.tokenize import tokenize

# Small gazetteer of entities used by ``entity_swap`` — deliberately tiny and
# domain-agnostic; entries the sample benchmark uses are first-class.
_ENTITIES: dict[str, str] = {
    "france": "Japan",
    "genghis khan": "Napoleon",
    "paris": "Tokyo",
    "mongol empire": "Japanese Empire",
    "coulomb": "Joule",
    "mitochondrion": "Chloroplast",
    "eukaryotic": "prokaryotic",
    "lifo": "FIFO",
    "stack": "Queue",
    "nile": "Amazon",
    "russia": "Canada",
}

_SYNONYM_MIN_LEN = 4  # only swap words at least this long (skip 'the', 'a', ...)


def synonym_swap(question: str, synonyms: dict[str, list[str]], seed: int = 0) -> str:
    """Replace up to two known words with a synonym, deterministically."""
    import random

    rng = random.Random(seed)
    toks = tokenize(question)
    swapable = [i for i, t in enumerate(toks) if t in synonyms and len(t) >= _SYNONYM_MIN_LEN]
    rng.shuffle(swapable)
    chosen = swapable[:2]

    result = list(toks)
    for i in chosen:
        alts = [a for a in synonyms[result[i]] if a.split() and len(a) >= _SYNONYM_MIN_LEN]
        if alts:
            result[i] = rng.choice(alts)
    return " ".join(result)


def entity_swap(question: str, seed: int = 0) -> str:
    """Replace a recognized entity (person/place/thing) with a fixed alternative."""
    import random

    rng = random.Random(seed)
    q = question
    found = [name for name in _ENTITIES if name in q.casefold()]
    if not found:
        return q  # nothing to swap -> perturbation leaves the text intact
    rng.shuffle(found)
    name = found[0]
    replacement = _ENTITIES[name]
    # Case-insensitive replace of the whole entity phrase.
    return re.sub(re.escape(name), replacement, q, flags=re.IGNORECASE)


def negate_question(question: str) -> tuple[str, bool]:
    """Insert a negation so the question's expected answer flips.

    Returns ``(new_question, negated)`` where ``negated`` is True when the stem
    was reworded into a negative form.
    """
    q = question.strip()
    # "Which of the following is X?" -> "Which of the following is NOT X?"
    m = re.match(
        r"^(which of the following)\s+(is|are|was|were|does|do|can|would)\b(.*)$",
        q,
        re.IGNORECASE,
    )
    if m:
        prefix, aux, rest = m.groups()
        return f"{prefix} {aux} NOT{rest}", True
    # Generic: "What is X?" / "Which X does Y?" -> insert "not" after the verb.
    m2 = re.match(
        r"^(.*?\b(?:is|are|was|were|does|do|can|will)\b)(.*)$", q, re.IGNORECASE
    )
    if m2:
        head, tail = m2.groups()
        return f"{head} not{tail}", True
    # Fallback: prefix with "NOT: " (still a perturbation, signal still valid).
    return f"NOT: {q}", True


def shuffle_options(options: list[str], seed: int = 0) -> tuple[list[str], list[int]]:
    """Deterministically reorder options.

    Returns ``(new_options, perm)`` where ``perm[old_index] = new_index``.
    """
    import random

    rng = random.Random(seed)
    order = list(range(len(options)))
    rng.shuffle(order)
    new_options = [options[i] for i in order]
    perm = [0] * len(options)
    for new_idx, old_idx in enumerate(order):
        perm[old_idx] = new_idx
    return new_options, perm


def perturbed_correct_index(
    perturbation: str,
    original_correct: int | None,
    options: list[str],
    shuffle_perm: list[int] | None,
    negated: bool,
) -> int | None:
    """Where the ground-truth answer lives after a perturbation.

    - synonym / entity: unchanged correct index.
    - shuffle: the correct option text moved to ``perm[old]``.
    - negation: the correct answer flips away from the memorized option; we
      deterministically pick the next option (any non-original choice is valid
      as "not the memorized answer").
    """
    if original_correct is None:
        return None
    n = len(options)
    if perturbation in ("synonym", "entity"):
        return original_correct
    if perturbation == "shuffle":
        if shuffle_perm is None:
            return None
        return shuffle_perm[original_correct] % n
    if perturbation == "negation" and negated:
        return (original_correct + 1) % n
    return original_correct
