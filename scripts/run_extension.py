"""Sealed extension run: entity-clustered paired bootstrap over all released leaderboard entries.

Refuses to start if the seal (results/freeze.json) does not match, and refuses to write into
an existing run directory. Usage: run_extension.py <run_name>   (for example: main, rerun-1)
"""
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "src"))
sys.path.insert(0, "../../toolkit")

from prt import integrity  # noqa: E402
from s302 import analysis, assemble, boot, data  # noqa: E402

SEED = 20261209
B_MAIN = 10_000
STABILITY_SEEDS = [SEED + k for k in range(1, 6)]
B_STABILITY = 2_000
TOL = 1e-12


def _job(args):
    """One (database, mode, seed) bootstrap. Seeds depend only on (seed, database, mode), so
    splitting the work this way gives the same draws as running a database in one process."""
    db, tasks, run_dir, mode, seed, b = args
    prepared, n_clusters = boot.prepare_database(tasks)
    log = lambda rec: integrity.append_progress(run_dir / "progress.jsonl", dict(rec, db=db, t=time.time()))
    t0 = time.time()
    draws = boot.bootstrap_database(prepared, n_clusters, b, seed, db, mode=mode,
                                    progress=lambda k: log({"event": "resamples", "mode": mode, "seed": seed, "done": k}))
    path = run_dir / f"draws-{mode}-{seed}-{db}.npy"
    with integrity.open_new(path, "xb") as f:
        np.save(f, draws, allow_pickle=False)
    log({"event": "draws_saved", "mode": mode, "seed": seed, "file": path.name, "seconds": round(time.time() - t0, 1)})
    return db, f"{mode}-{seed}", path.name


def seal_problems(pkg_dir):
    """Empty list when results/freeze.json exists and every sealed file still matches."""
    if not (Path(pkg_dir) / "results" / "freeze.json").exists():
        return ["missing seal: results/freeze.json"]
    return integrity.check_seal(str(pkg_dir))


def compute_endpoints(stacked, point, entries, task_names):
    """All endpoints from the stored draws. stacked(key) returns the (B, E, T) draws for 'mode-seed'."""
    issues = [e["issue"] for e in entries]
    means_pub = [e["published_mean"] for e in entries]
    task_pub = np.array([[e["published"][t] for t in task_names] for e in entries])
    order = analysis.board_order(means_pub, issues)
    main_draws = stacked(f"cluster-{SEED}")
    row_draws = stacked(f"row-{SEED}")
    gaps = analysis.board_gaps(main_draws, point, order)
    gaps_row = analysis.board_gaps(row_draws, point, order)
    tgaps = analysis.task_gaps(main_draws, point, task_pub)
    tgaps_row = analysis.task_gaps(row_draws, point, task_pub)
    stability = {str(s): sum(g["resolved"] for g in analysis.board_gaps(stacked(f"cluster-{s}"), point, order))
                 for s in STABILITY_SEEDS}
    i_gnn, i_lgbm = issues.index(380), issues.index(390)
    gnn_lgbm = [dict(analysis.pair_summary(main_draws[:, i_gnn, t] - main_draws[:, i_lgbm, t], point[i_gnn, t] - point[i_lgbm, t]),
                     task=task_names[t]) for t in range(len(task_names))]
    count = sum(g["resolved"] for g in gaps)
    dev = {issues.index(380), issues.index(390)}
    nan_resamples = {task_names[t]: int(np.isnan(main_draws[:, :, t]).any(axis=1).sum()) for t in range(len(task_names))}
    endpoints = {
        "primary": {"resolved_adjacent_gaps": count, "of": len(gaps), "band": analysis.band(count, len(gaps))},
        "board_order_issues": [issues[i] for i in order],
        "board_gaps": [dict(g, upper_issue=issues[g["upper"]], lower_issue=issues[g["lower"]]) for g in gaps],
        "board_gaps_row_resolved": sum(g["resolved"] for g in gaps_row),
        "holm_resolved": sum(g["holm_resolved"] for g in gaps),
        "practical_ties": int(sum(bool(g["lo"] > -0.005 and g["hi"] < 0.005) for g in gaps)),
        "resolved_excluding_dev_entries": sum(g["resolved"] for g in gaps if g["upper"] not in dev and g["lower"] not in dev),
        "gaps_excluding_dev_entries": sum(1 for g in gaps if g["upper"] not in dev and g["lower"] not in dev),
        "single_class_resamples_primary": nan_resamples,
        "task_gaps_resolved": sum(g["resolved"] for g in tgaps), "task_gaps_total": len(tgaps),
        "task_gaps_row_resolved": sum(g["resolved"] for g in tgaps_row),
        "task_gaps": [dict(g, task=task_names[g["task"]], upper_issue=issues[g["upper"]], lower_issue=issues[g["lower"]]) for g in tgaps],
        "stability_resolved_counts": stability,
        "gnn_vs_lightgbm": gnn_lgbm,
        "rank_intervals": [dict(r, issue=issues[i]) for i, r in enumerate(analysis.rank_intervals(main_draws))],
        "tasks": task_names, "seed": SEED, "resamples": B_MAIN,
    }
    return endpoints


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    changed = seal_problems(PKG)
    if changed:
        print("seal check failed:", changed, file=sys.stderr)
        return 3
    run_dir = PKG / "results" / "extension" / sys.argv[1]
    if run_dir.exists():
        print(f"{run_dir} exists; refusing to overwrite", file=sys.stderr)
        return 2
    run_dir.mkdir(parents=True)
    log = lambda rec: integrity.append_progress(run_dir / "progress.jsonl", dict(rec, t=time.time()))
    t_start = time.time()
    entries = data.board_entries()
    bad_inputs = data.verify_inputs(entries)
    with integrity.open_new(run_dir / "input-check.json") as f:
        json.dump({"entries": len(entries), "mismatches": bad_inputs}, f, indent=1)
    if bad_inputs:
        print("input hash check failed:", bad_inputs, file=sys.stderr)
        return 4
    by_db, checks = assemble.database_inputs(data.TASKS, entries, log=log)
    bad = sorted({c["issue"] for c in checks if abs(c["evaluator"] - c["published"]) > TOL or abs(c["ours"] - c["published"]) > TOL})
    keep = [i for i, e in enumerate(entries) if e["issue"] not in bad]
    for tasks in by_db.values():
        for t in tasks:
            t["preds"] = t["preds"][keep]
    entries = [entries[i] for i in keep]
    with integrity.open_new(run_dir / "rescoring.json") as f:
        json.dump({"checks": checks, "excluded_issues": bad, "tolerance": TOL}, f, indent=1, default=float)
    log({"event": "rescoring_done", "entries": len(entries), "excluded": bad})

    workers = int(os.environ.get("S302_WORKERS", "7"))
    rows = {db: sum(t["n"] for t in tasks) for db, tasks in by_db.items()}
    jobs = [(db, by_db[db], run_dir, mode, seed, b)
            for db in sorted(by_db)
            for mode, seed, b in [("cluster", SEED, B_MAIN), ("row", SEED, B_MAIN)] + [("cluster", s, B_STABILITY) for s in STABILITY_SEEDS]]
    jobs.sort(key=lambda j: -rows[j[0]] * j[5])  # longest first, so the pool packs well
    with mp.get_context("spawn").Pool(workers) as pool:
        done = pool.map(_job, jobs, chunksize=1)
    files = {}
    for db, key, name in done:
        files.setdefault(db, {})[key] = name

    task_names, point_cols = [], []
    for db in sorted(by_db):
        prepared, _ = boot.prepare_database(by_db[db])
        task_names += [t["name"] for t in prepared]
        point_cols.append(boot.point_aucs(prepared))
    point = np.hstack(point_cols)

    def stacked(key):
        return np.concatenate([np.load(run_dir / files[db][key], allow_pickle=False) for db in sorted(by_db)], axis=2)

    endpoints = compute_endpoints(stacked, point, entries, task_names)
    with integrity.open_new(run_dir / "endpoints.json") as f:
        json.dump(endpoints, f, indent=1, default=float)
    summary = {"ran": True, "run": sys.argv[1], "seconds": round(time.time() - t_start, 1), "entries": len(entries),
               "primary": endpoints["primary"]}
    with integrity.open_new(run_dir / "run.json") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
