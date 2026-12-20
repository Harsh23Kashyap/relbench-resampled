import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from s302.auc import Prepared, cluster_weights, excludes_zero, percentile_interval, weighted_auc  # noqa: E402


def test_unit_weights_match_sklearn_with_ties():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 500).astype(float)
    s = np.round(rng.random(500) + 0.3 * y, 2)
    assert abs(weighted_auc(Prepared(s, y), np.ones(500)) - roc_auc_score(y, s)) < 1e-12


def test_integer_weights_equal_row_duplication():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, 200).astype(float)
    s = rng.random(200) + 0.5 * y
    w = rng.integers(0, 4, 200).astype(float)
    rep = np.repeat(np.arange(200), w.astype(int))
    assert abs(weighted_auc(Prepared(s, y), w) - roc_auc_score(y[rep], s[rep])) < 1e-12


def test_cluster_weights_sum_to_cluster_count():
    w = cluster_weights(np.random.default_rng(2), 37)
    assert w.sum() == 37 and w.shape == (37,)


def test_single_class_resample_gives_nan():
    assert np.isnan(weighted_auc(Prepared([0.1, 0.2], [1.0, 1.0]), np.ones(2)))


def test_interval_and_zero_rule():
    lo, hi = percentile_interval(np.linspace(-1, 1, 1001))
    assert abs(lo + 0.95) < 1e-9 and abs(hi - 0.95) < 1e-9
    assert excludes_zero(0.01, 0.2) and excludes_zero(-0.2, -0.01) and not excludes_zero(-0.01, 0.2)
    assert not excludes_zero(0.0, 0.2)
