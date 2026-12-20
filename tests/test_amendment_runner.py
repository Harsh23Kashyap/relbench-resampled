"""End-to-end check of the amendment-1 runner on synthetic inputs: pool, draw files and endpoints."""
import json
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
sys.path.insert(0, str(PKG / "src"))
import run_extension_a1 as a1  # noqa: E402


def _synthetic(rng):
    issues = [380, 390] + list(range(500, 525))
    tasks = [("dba/t0", "users", 80), ("dba/t1", "users", 60), ("dbb/t2", "items", 70)]
    by_db = {}
    skill = np.linspace(1.5, 0.0, len(issues))
    for name, table, n in tasks:
        ids = rng.integers(0, 25, n)
        y = (rng.random(n) < 0.4).astype(float)
        y[:2] = [0.0, 1.0]
        preds = np.vstack([y * k + rng.random(n) for k in skill])
        by_db.setdefault(name.split("/")[0], []).append(
            {"name": name, "entity_table": table, "entity_ids": ids, "y": y, "preds": preds})
    names = [name for name, _, _ in tasks]
    entries = [{"issue": issue, "published": {t: 0.7 for t in names}, "published_mean": 1.0 - e / 100}
               for e, issue in enumerate(issues)]
    checks = [{"issue": i, "task": t, "evaluator": 0.7, "ours": 0.7, "published": 0.7} for i in issues for t in names]
    return entries, by_db, checks


def test_execute_runs_the_pool_and_writes_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("S302_WORKERS", "2")
    run_dir = tmp_path / "smoke"
    run_dir.mkdir()
    entries, by_db, checks = _synthetic(np.random.default_rng(3))
    summary = a1.execute(run_dir, entries, by_db, checks, b_main=30, b_stability=10)
    assert summary["primary"]["of"] == 26
    assert len(list(run_dir.glob("draws-*.npy"))) == 2 * 7
    ep = json.loads((run_dir / "endpoints.json").read_text())
    assert ep["board_order_issues"][:2] == [380, 390]
    assert len(ep["gnn_vs_lightgbm"]) == 3 and set(ep["stability_resolved_counts"]) == {str(s) for s in a1.base.STABILITY_SEEDS}
    assert np.load(run_dir / f"draws-cluster-{a1.base.SEED}-dba.npy").shape == (30, 27, 2)


def test_amendment_seal_is_required(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {}}))
    assert a1.seal_problems(tmp_path) == [f"missing seal: {a1.AMENDMENT_SEAL}"]
