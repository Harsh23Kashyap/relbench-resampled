"""Discriminating-power check on the development slice, run before the seal.

Part A (real predictions, development slice only): GNN (380) against LightGBM (390) on
rel-f1/driver-dnf, rel-f1/driver-top3 and rel-trial/study-outcome. Clustered and row-level
paired bootstrap, 2,000 resamples each; reports the per-task difference, its interval and the
standard deviation of the three-task mean difference divided by 12, a lower bound on the
board-level standard deviation (the other nine tasks only add variance).

Part B (synthetic scores on the real driver-dnf label and driver structure, no released
predictions): 300 replicate pairs of predictors with a shared entity effect and an
entry-specific entity effect. Null pairs measure how often each interval wrongly excludes 0;
pairs with a planted gap measure power.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "src"))
sys.path.insert(0, "../../toolkit")

from prt import integrity  # noqa: E402
from s302 import assemble, boot, data  # noqa: E402
from s302.auc import Prepared, cluster_weights, excludes_zero, percentile_interval, weighted_auc  # noqa: E402

DEV_TASKS = ["rel-f1/driver-dnf", "rel-f1/driver-top3", "rel-trial/study-outcome"]
B = 2000
SEED = 20261209


def part_a(log):
    entries = [e for e in data.board_entries() if e["issue"] in (380, 390)]
    by_db, _ = assemble.database_inputs(DEV_TASKS, entries, log=log)
    res, sum_diff = {}, {}
    for mode in ("cluster", "row"):
        sums = np.zeros(B)
        for db, tasks in sorted(by_db.items()):
            prepared, n_clusters = boot.prepare_database(tasks)
            point = boot.point_aucs(prepared)
            draws = boot.bootstrap_database(prepared, n_clusters, B, SEED, db, mode=mode)
            for j, t in enumerate(prepared):
                d = draws[:, 0, j] - draws[:, 1, j]
                lo, hi = percentile_interval(d)
                res.setdefault(t["name"], {})[mode] = {
                    "gnn": point[0, j], "lgbm": point[1, j], "diff": point[0, j] - point[1, j],
                    "lo": lo, "hi": hi, "sd": float(d.std(ddof=1)), "resolved": excludes_zero(lo, hi),
                    "rows": t["n"], "clusters": n_clusters[t["table"]]}
                sums += d
        sum_diff[mode] = {"sd_of_three_task_sum_over_12": float(sums.std(ddof=1) / 12),
                          "mde80_lower_bound": float(2.8 * sums.std(ddof=1) / 12)}
    return {"per_task": res, "board_lower_bound": sum_diff}


def part_b(log, reps=300, b_inner=1000):
    task, gt = data.load_task("rel-f1/driver-dnf")
    y = gt[task.target_col].to_numpy(dtype=np.float64)
    ids = gt[task.entity_col].to_numpy()
    uniq, cl = np.unique(ids, return_inverse=True)
    rng = np.random.default_rng(SEED + 7)
    out = {}
    for gap_signal in (0.0, 0.25, 0.5):
        hits = {"cluster": 0, "row": 0}
        true_gaps = []
        for r in range(reps):
            shared = rng.normal(0, 1.0, len(uniq))[cl]
            own = [rng.normal(0, 1.0, len(uniq))[cl] for _ in range(2)]
            s1 = (0.8 + gap_signal) * y + shared + own[0] + rng.normal(0, 0.5, len(y))
            s2 = 0.8 * y + shared + own[1] + rng.normal(0, 0.5, len(y))
            p1, p2 = Prepared(s1, y), Prepared(s2, y)
            true_gaps.append(weighted_auc(p1, np.ones(len(y))) - weighted_auc(p2, np.ones(len(y))))
            for mode in ("cluster", "row"):
                d = np.empty(b_inner)
                for b in range(b_inner):
                    w = cluster_weights(rng, len(uniq))[cl] if mode == "cluster" else cluster_weights(rng, len(y))
                    d[b] = weighted_auc(p1, w) - weighted_auc(p2, w)
                lo, hi = percentile_interval(d)
                hits[mode] += excludes_zero(lo, hi)
        out[str(gap_signal)] = {"reps": reps, "mean_observed_gap": float(np.mean(true_gaps)),
                                "exclude_zero_rate_cluster": hits["cluster"] / reps,
                                "exclude_zero_rate_row": hits["row"] / reps}
        log({"event": "part_b", "gap_signal": gap_signal, **out[str(gap_signal)]})
    return {"task_structure": "rel-f1/driver-dnf", "rows": len(y), "drivers": len(uniq), "inner_resamples": b_inner,
            "by_gap_signal": out}


def main():
    out_dir = PKG / "results" / "dev"
    if (out_dir / "power_check.json").exists():
        print("results/dev/power_check.json exists; refusing to overwrite", file=sys.stderr)
        return 2
    out_dir.mkdir(parents=True, exist_ok=True)
    log = lambda rec: integrity.append_progress(out_dir / "power_progress.jsonl", dict(rec, t=time.time()))
    t0 = time.time()
    rec = {"label": "authored diagnostic", "seed": SEED, "resamples": B, "part_a": part_a(log), "part_b": part_b(log),
           "seconds": None}
    rec["seconds"] = round(time.time() - t0, 1)
    with integrity.open_new(out_dir / "power_check.json") as f:
        json.dump(rec, f, indent=1, default=float)
    print(json.dumps(rec, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
