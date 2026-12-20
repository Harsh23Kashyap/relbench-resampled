import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from s302 import analysis  # noqa: E402


def test_board_order_breaks_ties_by_issue():
    assert analysis.board_order([0.7, 0.8, 0.7], [12, 5, 3]) == [1, 2, 0]


def test_band_boundaries():
    assert analysis.band(20).startswith("ordered")
    assert analysis.band(19) == "partly ordered"
    assert analysis.band(14) == "partly ordered"
    assert analysis.band(13).startswith("tiers")


def test_holm_step_down():
    rej = analysis.holm_rejections(np.array([0.001, 0.04, 0.02, 0.5]))
    assert rej.tolist() == [True, False, False, False]


def test_board_gaps_on_fixture():
    rng = np.random.default_rng(3)
    base = np.array([0.9, 0.7, 0.699])[None, :, None]
    draws = base + rng.normal(0, 0.005, (4000, 3, 2))
    point = np.repeat(base[0], 2, axis=1)
    gaps = analysis.board_gaps(draws, point, [0, 1, 2])
    assert gaps[0]["resolved"] and not gaps[1]["resolved"]
    assert abs(gaps[0]["diff"] - 0.2) < 1e-12


def test_rank_intervals_shapes():
    draws = np.zeros((10, 3, 2)) + np.array([0.9, 0.8, 0.7])[None, :, None]
    r = analysis.rank_intervals(draws)
    assert [x["rank_lo"] for x in r] == [1, 2, 3] and r[0]["p_rank1"] == 1.0
