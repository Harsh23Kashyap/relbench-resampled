"""Amendment 1 runner (AMENDMENT-1.md): the sealed runner's main() with one key fixed.

The sealed run 'main' crashed after re-scoring because the job-ordering line read t["n"], a key
that assemble.database_inputs never sets. Here the row count is len(t["y"]). That value only
orders the jobs for the pool; every draw still depends only on (seed, database, mode). All other
logic is imported from the sealed scripts/run_extension.py and src/s302 without change.

Refuses to start unless both results/freeze.json and results/amendment-1-freeze.json match, and
refuses to write into an existing run directory. Usage: run_extension_a1.py <run_name>
"""
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
sys.path.insert(0, str(PKG / "src"))
sys.path.insert(0, "../../toolkit")

import run_extension as base  # noqa: E402
from prt import integrity  # noqa: E402
from s302 import assemble, boot, data  # noqa: E402

AMENDMENT_SEAL = "results/amendment-1-freeze.json"


def seal_problems(pkg_dir):
    problems = base.seal_problems(pkg_dir)
    if not (Path(pkg_dir) / AMENDMENT_SEAL).exists():
        return problems + [f"missing seal: {AMENDMENT_SEAL}"]
    return problems + integrity.check_seal(str(pkg_dir), AMENDMENT_SEAL)


def execute(run_dir, entries, by_db, checks, b_main=base.B_MAIN, b_stability=base.B_STABILITY, t_start=None):
    """Everything after input loading, as in the sealed main(), with the row-count key fixed."""
    t_start = time.time() if t_start is None else t_start
    log = lambda rec: integrity.append_progress(run_dir / "progress.jsonl", dict(rec, t=time.time()))
    tol = base.TOL
    bad = sorted({c["issue"] for c in checks if abs(c["evaluator"] - c["published"]) > tol or abs(c["ours"] - c["published"]) > tol})
    keep = [i for i, e in enumerate(entries) if e["issue"] not in bad]
    for tasks in by_db.values():
        for t in tasks:
            t["preds"] = t["preds"][keep]
    entries = [entries[i] for i in keep]
    with integrity.open_new(run_dir / "rescoring.json") as f:
        json.dump({"checks": checks, "excluded_issues": bad, "tolerance": tol}, f, indent=1, default=float)
    log({"event": "rescoring_done", "entries": len(entries), "excluded": bad})

    workers = int(os.environ.get("S302_WORKERS", "7"))
    rows = {db: sum(len(t["y"]) for t in tasks) for db, tasks in by_db.items()}
    jobs = [(db, by_db[db], run_dir, mode, seed, b)
            for db in sorted(by_db)
            for mode, seed, b in [("cluster", base.SEED, b_main), ("row", base.SEED, b_main)] + [("cluster", s, b_stability) for s in base.STABILITY_SEEDS]]
    jobs.sort(key=lambda j: -rows[j[0]] * j[5])
    log({"event": "jobs_planned", "jobs": len(jobs), "workers": workers})
    with mp.get_context("spawn").Pool(workers) as pool:
        done = pool.map(base._job, jobs, chunksize=1)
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

    endpoints = base.compute_endpoints(stacked, point, entries, task_names)
    with integrity.open_new(run_dir / "endpoints.json") as f:
        json.dump(endpoints, f, indent=1, default=float)
    summary = {"ran": True, "run": run_dir.name, "amendment": "AMENDMENT-1.md", "seconds": round(time.time() - t_start, 1),
               "entries": len(entries), "primary": endpoints["primary"]}
    with integrity.open_new(run_dir / "run.json") as f:
        json.dump(summary, f, indent=1)
    return summary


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
    summary = execute(run_dir, entries, by_db, checks, t_start=t_start)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
