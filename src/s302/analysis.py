"""Endpoints from stored bootstrap draws. Pure functions of arrays, so tests can feed fixtures.

draws: (B, E, T) AUROC per resample, entry and task. point: (E, T) unweighted AUROC.
"""
import numpy as np

from .auc import excludes_zero, percentile_interval


def board_order(means, issues):
    """Indices sorted by published mean, highest first; ties broken by lower issue number."""
    return sorted(range(len(means)), key=lambda i: (-means[i], issues[i]))


def boot_p(d):
    """Two-sided bootstrap p-value for a difference of zero."""
    return float(min(1.0, 2 * min(np.mean(d <= 0), np.mean(d >= 0))))


def holm_rejections(pvals, alpha=0.05):
    order = np.argsort(pvals, kind="mergesort")
    m = len(pvals)
    rejected = np.zeros(m, dtype=bool)
    for k, idx in enumerate(order):
        if pvals[idx] <= alpha / (m - k):
            rejected[idx] = True
        else:
            break
    return rejected


def pair_summary(d, point_diff):
    """Interval over the finite resamples; a resample with a single-class task gives NaN and
    is left out here, and the count used is reported as n_used."""
    d = d[np.isfinite(d)]
    lo, hi = percentile_interval(d)
    return {"diff": float(point_diff), "lo": lo, "hi": hi, "sd": float(np.std(d, ddof=1)),
            "resolved": excludes_zero(lo, hi), "p_boot": boot_p(d), "n_used": int(len(d))}


def board_gaps(draws, point, order):
    means_b = draws.mean(axis=2)
    means_pt = point.mean(axis=1)
    gaps = []
    for upper, lower in zip(order[:-1], order[1:]):
        d = means_b[:, upper] - means_b[:, lower]
        gaps.append(dict(pair_summary(d, means_pt[upper] - means_pt[lower]), upper=int(upper), lower=int(lower)))
    holm = holm_rejections(np.array([g["p_boot"] for g in gaps]))
    for g, h in zip(gaps, holm):
        g["holm_resolved"] = bool(h)
    return gaps


def task_gaps(draws, point, task_published):
    """task_published: (E, T) published per-task AUROC used for the per-task order."""
    out = []
    n_e, n_t = point.shape
    for t in range(n_t):
        order = sorted(range(n_e), key=lambda i: -task_published[i, t])
        for upper, lower in zip(order[:-1], order[1:]):
            d = draws[:, upper, t] - draws[:, lower, t]
            out.append(dict(pair_summary(d, point[upper, t] - point[lower, t]), task=t, upper=int(upper), lower=int(lower)))
    return out


def rank_intervals(draws):
    means_b = draws.mean(axis=2)
    means_b = means_b[np.isfinite(means_b).all(axis=1)]
    ranks = (-means_b).argsort(axis=1).argsort(axis=1) + 1
    lo = np.quantile(ranks, 0.025, axis=0, method="lower")
    hi = np.quantile(ranks, 0.975, axis=0, method="higher")
    return [{"rank_lo": int(a), "rank_hi": int(b), "p_rank1": float(np.mean(ranks[:, i] == 1))}
            for i, (a, b) in enumerate(zip(lo, hi))]


def band(count, n_gaps=26):
    if count >= 20:
        return "ordered: hypothesis rejected"
    if count <= 13:
        return "tiers: hypothesis supported"
    return "partly ordered"
