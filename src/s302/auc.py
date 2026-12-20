"""Weighted AUROC on a fixed sort order, and entity-clustered bootstrap weights.

AUROC is computed as the weighted Mann-Whitney statistic with ties counted one half,
which equals sklearn's roc_auc_score when every weight is 1. Sorting happens once per
prediction vector, so each resample costs a gather, two segment sums and a cumsum.
"""
import numpy as np


class Prepared:
    __slots__ = ("order", "starts", "y_sorted")

    def __init__(self, scores, y):
        scores = np.asarray(scores, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        self.order = np.argsort(scores, kind="mergesort")
        s = scores[self.order]
        self.starts = np.flatnonzero(np.r_[True, s[1:] != s[:-1]])
        self.y_sorted = y[self.order]


def weighted_auc(prep, w):
    ws = w[prep.order]
    wp = ws * prep.y_sorted
    wn = ws - wp
    gp = np.add.reduceat(wp, prep.starts)
    gn = np.add.reduceat(wn, prep.starts)
    below = np.cumsum(gn) - gn
    den = gp.sum() * gn.sum()
    if den <= 0:
        return np.nan
    return float(np.dot(gp, below + 0.5 * gn) / den)


def cluster_index(keys):
    """Map each row's cluster key to 0..C-1. Returns (index per row, number of clusters)."""
    uniq, inv = np.unique(np.asarray(keys), return_inverse=True)
    return inv.astype(np.int64), len(uniq)


def cluster_weights(rng, n_clusters):
    """One nonparametric bootstrap draw of clusters: multiplicity of each cluster."""
    return rng.multinomial(n_clusters, np.full(n_clusters, 1.0 / n_clusters)).astype(np.float64)


def percentile_interval(samples, level=0.95):
    a = (1 - level) / 2
    lo, hi = np.quantile(samples, [a, 1 - a], method="linear")
    return float(lo), float(hi)


def excludes_zero(lo, hi):
    return bool(lo > 0 or hi < 0)
