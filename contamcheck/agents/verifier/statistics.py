"""Statistical machinery for signal aggregation.

Pure scipy/numpy — no statsmodels needed. Covers: one-sided p-values, Fisher /
Stouffer combination, Benjamini-Hochberg FDR control, t-based confidence
intervals, and z-scoring.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import chi2, norm, t as t_dist


_Z_CLIP = 10.0


def z_score(x: float, mu: float, sigma: float) -> float:
    """z = (x - mu)/sigma, clipped to [-10, 10].

    Beyond |z| ~ 8 the one-sided tail is numerically zero, so the clip only
    tames pathological values from near-degenerate validation nulls (tiny
    ``sigma``); it never changes a p-value or verdict.
    """
    z = (x - mu) / (sigma + 1e-9)
    return float(np.clip(z, -_Z_CLIP, _Z_CLIP))


def one_sided_upper_p(z: float) -> float:
    """P(X >= z) under a standard normal — the contamination-direction tail."""
    return float(1.0 - norm.cdf(z))


def fisher_combine(p: np.ndarray) -> float:
    """Combine independent one-sided p-values via Fisher's method.

    ``chi2 = -2 * sum(log(p))`` ~ chi-square with 2m degrees of freedom. p=0 is
    clipped to a floor so the transform stays finite.
    """
    p = np.clip(np.asarray(p, dtype=float), 1e-300, 1.0)
    chi2_stat = -2.0 * float(np.sum(np.log(p)))
    df = 2 * len(p)
    return float(1.0 - chi2.cdf(chi2_stat, df))


def stouffer_combine(z: np.ndarray, weights: np.ndarray | None = None) -> float:
    """Weighted Stouffer's method: combined z = sum(w z) / sqrt(sum(w^2))."""
    z = np.asarray(z, dtype=float)
    if weights is None:
        weights = np.ones_like(z)
    else:
        weights = np.asarray(weights, dtype=float)
    return float(np.sum(weights * z) / np.sqrt(np.sum(weights**2)))


def bh_fdr(p: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg FDR-adjusted q-values (same order as input).

    q = p * m / rank, with monotone adjustment from the largest rank downward.
    """
    p = np.asarray(p, dtype=float)
    m = len(p)
    if m == 0:
        return np.array([], dtype=float)
    order = np.argsort(p)
    ranked = p[order]
    q = ranked * m / (np.arange(1, m + 1))
    # enforce monotonicity: q[i] <= q[i+1]
    running = np.minimum.accumulate(q[::-1])[::-1]
    q = np.minimum(running, 1.0)
    out = np.empty_like(q)
    out[order] = q
    return out


def t_interval(scores: np.ndarray, confidence: float = 0.95) -> tuple[float, float]:
    """Mean +/- t-interval over ``scores``. Degenerate for 1 score."""
    scores = np.asarray(scores, dtype=float)
    n = len(scores)
    if n == 0:
        return 0.0, 1.0
    mean = float(np.mean(scores))
    if n == 1:
        return mean, mean
    sd = float(np.std(scores, ddof=1))
    crit = float(t_dist.ppf((1.0 + confidence) / 2.0, df=n - 1))
    half = crit * sd / np.sqrt(n)
    return max(0.0, mean - half), min(1.0, mean + half)


def weighted_mean(scores: np.ndarray, weights: np.ndarray) -> float:
    s = np.asarray(scores, dtype=float)
    w = np.asarray(weights, dtype=float)
    if w.sum() <= 0:
        return float(s.mean()) if len(s) else 0.5
    return float(np.sum(w * s) / np.sum(w))
