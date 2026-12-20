"""Tests for the amendment-2 runner's pure parts: seed parsing, metric parsing and the outcome rule."""
import math
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))

import run_amendment2 as r2  # noqa: E402


def test_parse_seeds():
    assert r2.parse_seeds("0-3,42") == [0, 1, 2, 3, 42]
    assert r2.parse_seeds("7") == [7]


def test_parse_metrics_numpy_repr():
    out = "Epoch: 01\nBest Val metrics: {'average_precision': np.float64(0.5), 'roc_auc': np.float64(0.8125)}\n"
    assert r2.parse_metrics(out, "Best Val metrics")["roc_auc"] == 0.8125
    assert r2.parse_metrics("nothing", "Best Val metrics") is None


def _rows(task, vals):
    return [{"task": task, "seed": s, "test_auroc_local_labels": v} for s, v in enumerate(vals)]


def test_summary_outcomes_and_interval():
    top3 = [0.68 + 0.001 * i for i in range(20)]          # far below 0.7554
    dnf = [0.7262 + 0.002 * ((-1) ** i) for i in range(20)]  # centred on the paper
    s = r2.summarise(_rows("driver-top3", top3) + _rows("driver-dnf", dnf), set(range(20)))
    assert s["driver-top3"]["outcome"] == "below the paper"
    assert s["driver-dnf"]["outcome"] == "consistent with the paper"
    m = sum(top3) / 20
    sd = math.sqrt(sum((v - m) ** 2 for v in top3) / 19)
    lo, hi = s["driver-top3"]["ci95"]
    assert abs((hi - lo) / 2 - 2.093024054408263 * sd / math.sqrt(20)) < 1e-12
    assert abs(s["driver-top3"]["gap_points"] - (0.7554 - m) * 100) < 1e-9
    assert s["driver-top3"]["seeds_at_or_below_leaderboard_file"] == sum(v <= 0.6801 for v in top3)


def test_summary_ignores_extra_seed_and_missing_scores():
    rows = _rows("driver-top3", [0.75, 0.76]) + [{"task": "driver-top3", "seed": 42, "test_auroc_local_labels": 0.1},
                                                 {"task": "driver-top3", "seed": 3}]
    s = r2.summarise(rows, {0, 1, 3})
    assert s["driver-top3"]["n_seeds"] == 2
    assert s["driver-top3"]["outcome"] == "consistent with the paper"
