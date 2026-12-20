import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "src"))
from s302 import boot  # noqa: E402


def _runner():
    spec = importlib.util.spec_from_file_location("run_extension", PKG / "scripts" / "run_extension.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_seal_problems_missing_and_tampered(tmp_path):
    run = _runner()
    assert run.seal_problems(tmp_path) == ["missing seal: results/freeze.json"]
    (tmp_path / "results").mkdir()
    f = tmp_path / "PROTOCOL.md"
    f.write_text("sealed text\n")
    digest = hashlib.sha256(f.read_bytes()).hexdigest()
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"PROTOCOL.md": digest}}))
    assert run.seal_problems(tmp_path) == []
    f.write_text("edited after the seal\n")
    assert run.seal_problems(tmp_path) == ["changed: PROTOCOL.md"]


def _tasks(rng):
    out = []
    for name, n in (("a", 120), ("b", 90)):
        ids = rng.integers(0, 30, n)
        y = (rng.random(n) < 0.4).astype(float)
        y[:2] = [0.0, 1.0]
        preds = np.vstack([y * k + rng.random(n) for k in (0.9, 0.5, 0.1)])
        out.append({"name": name, "entity_table": "users", "entity_ids": ids, "y": y, "preds": preds})
    return out


def test_bootstrap_is_deterministic_per_seed_db_and_mode():
    prepared, n_clusters = boot.prepare_database(_tasks(np.random.default_rng(5)))
    a = boot.bootstrap_database(prepared, n_clusters, 50, 11, "db", mode="cluster")
    b = boot.bootstrap_database(prepared, n_clusters, 50, 11, "db", mode="cluster")
    c = boot.bootstrap_database(prepared, n_clusters, 50, 11, "db", mode="row")
    d = boot.bootstrap_database(prepared, n_clusters, 50, 11, "other", mode="cluster")
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c) and not np.array_equal(a, d)


def test_cluster_mode_shares_one_draw_across_tasks():
    tasks = _tasks(np.random.default_rng(6))
    tasks[1]["entity_ids"] = tasks[0]["entity_ids"][:90]
    prepared, n_clusters = boot.prepare_database(tasks)
    assert n_clusters == {"users": len(np.unique(tasks[0]["entity_ids"]))}
    assert np.array_equal(prepared[0]["cluster"][:90], prepared[1]["cluster"])


def test_compute_endpoints_on_fixture():
    run = _runner()
    rng = np.random.default_rng(7)
    issues = [380, 390] + list(range(500, 525))
    e_n, t_n, b = len(issues), 12, 400
    truth = np.linspace(0.9, 0.6, e_n)
    point = np.repeat(truth[:, None], t_n, axis=1)
    keys = [f"cluster-{run.SEED}", f"row-{run.SEED}"] + [f"cluster-{s}" for s in run.STABILITY_SEEDS]
    store = {k: point[None] + rng.normal(0, 0.002, (b, e_n, t_n)) for k in keys}
    store[f"cluster-{run.SEED}"][3, :, 0] = np.nan  # one single-class resample on task 0
    tasks = [f"db/t{j}" for j in range(t_n)]
    entries = [{"issue": i, "published_mean": float(m), "published": {t: float(m) for t in tasks}} for i, m in zip(issues, truth)]
    ep = run.compute_endpoints(store.__getitem__, point, entries, tasks)
    assert ep["primary"]["of"] == 26 and ep["board_order_issues"] == issues
    assert ep["single_class_resamples_primary"]["db/t0"] == 1
    assert all(g["n_used"] == b - 1 for g in ep["board_gaps"])
    assert ep["primary"]["resolved_adjacent_gaps"] == 26  # spacing 0.0115 against noise sd 0.002 / sqrt(12)
    assert len(ep["gnn_vs_lightgbm"]) == t_n and ep["task_gaps_total"] == 26 * t_n
    assert ep["gaps_excluding_dev_entries"] == 24
    assert set(ep["stability_resolved_counts"]) == {str(s) for s in run.STABILITY_SEEDS}
    json.dumps(ep, default=float)


def test_job_writes_draws_once(tmp_path):
    import pytest

    run = _runner()
    tasks = _tasks(np.random.default_rng(8))
    db, key, name = run._job(("db", tasks, tmp_path, "cluster", 11, 30))
    assert (db, key) == ("db", "cluster-11")
    prepared, n_clusters = boot.prepare_database(tasks)
    direct = boot.bootstrap_database(prepared, n_clusters, 30, 11, "db", mode="cluster")
    assert np.array_equal(np.load(tmp_path / name), direct)
    with pytest.raises(FileExistsError):
        run._job(("db", tasks, tmp_path, "cluster", 11, 30))


def test_hash_mismatches_flags_changed_and_missing(tmp_path):
    from s302 import data

    f = tmp_path / "a.bin"
    f.write_bytes(b"abc")
    good = hashlib.sha256(b"abc").hexdigest()
    assert data.hash_mismatches({f: good}) == []
    assert data.hash_mismatches({f: "0" * 64}) == [f"changed: {f}"]
    assert data.hash_mismatches({tmp_path / "gone": good}) == [f"missing: {tmp_path / 'gone'}"]


def test_pinned_inputs_match_lock():
    from s302 import data

    entries = data.board_entries()
    assert len(entries) == 27
    assert data.verify_inputs(entries) == []
