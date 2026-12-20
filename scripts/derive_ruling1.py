"""Post hoc re-analyses for fix round 1 (panel ruling 1), from stored a1-main draws and released files.

No training and no new resampling: every number comes from the primary stream (20261209) draw files,
endpoints.json, rescoring.json and the hosted test labels. Not part of any sealed analysis.
"""
import json
import os

import numpy as np
import pandas as pd

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(PKG, "results", "extension", "a1-main")
LABELS = os.path.join(PKG, "..", "..", "cache", "datasets", "relbench-v1-eval")
TOL = 0.005
TABLE6_TOP3 = {380: ("RDL", 0.7554, 0.0063), 390: ("LightGBM", 0.7392, 0.0575)}


def main():
    ep = json.load(open(os.path.join(RUN, "endpoints.json")))
    tasks = ep["tasks"]
    order = ep["board_order_issues"]
    issues = sorted(order)
    dbs = sorted({t.split("/")[0] for t in tasks})

    per_task, row_sd = {}, {}
    for db in dbs:
        db_tasks = [t for t in tasks if t.startswith(db + "/")]
        c = np.load(os.path.join(RUN, f"draws-cluster-20261209-{db}.npy"))
        r = np.load(os.path.join(RUN, f"draws-row-20261209-{db}.npy"))
        for k, t in enumerate(db_tasks):
            per_task[t] = c[:, :, k]
            row_sd[t] = r[:, :, k].std(axis=0, ddof=1)
    board = np.mean([per_task[t] for t in tasks], axis=0)
    idx = [issues.index(i) for i in order]
    board = board[:, idx]
    derived = json.load(open(os.path.join(PKG, "results", "findings-derived.json")))
    obs = np.array([derived["published_board_means"][str(i)] for i in order])

    # Recompute the sealed adjacent gaps as a cross-check of the stacking.
    gap_check = []
    for g_i, g in enumerate(ep["board_gaps"]):
        d = board[:, g_i] - board[:, g_i + 1]
        lo, hi = np.percentile(d, [2.5, 97.5])
        gap_check.append(max(abs(lo - g["lo"]), abs(hi - g["hi"])))

    # Simultaneous max-|t| intervals over all pairs.
    n = len(order)
    pairs = [(a, b) for a in range(n) for b in range(a + 1, n)]
    D = np.stack([board[:, a] - board[:, b] for a, b in pairs], axis=1)
    est = np.array([obs[a] - obs[b] for a, b in pairs])
    sd = D.std(axis=0, ddof=1)
    T = np.max(np.abs(D - D.mean(axis=0)) / sd, axis=1)
    crit = float(np.quantile(T, 0.95))
    lo, hi = est - crit * sd, est + crit * sd
    sep = (lo > 0) | (hi < 0)
    adj = [pairs.index((a, a + 1)) for a in range(n - 1)]

    classes = []
    for g_i, g in enumerate(ep["board_gaps"]):
        if g["lo"] > 0 or g["hi"] < 0:
            cls = "separated"
        elif g["lo"] > -TOL and g["hi"] < TOL:
            cls = "equivalent"
        else:
            cls = "indeterminate"
        classes.append({"upper_rank": g_i + 1, "lower_rank": g_i + 2, "upper_issue": g["upper_issue"],
                        "lower_issue": g["lower_issue"], "diff": g["diff"], "lo": g["lo"], "hi": g["hi"],
                        "class": cls, "simultaneous_separated": bool(sep[adj[g_i]]),
                        "simultaneous_lo": float(lo[adj[g_i]]), "simultaneous_hi": float(hi[adj[g_i]])})

    # Per-task rows, entities and the clustered-to-row SD ratio.
    table = []
    for t in tasks:
        db, name = t.split("/")
        gt = pd.read_parquet(os.path.join(LABELS, db, "tasks", name, "test.parquet"))
        time_cols = [c for c in gt.columns if np.issubdtype(gt[c].dtype, np.datetime64)]
        key_cols = [c for c in gt.columns if c not in time_cols and gt[c].nunique() > 2]
        ent = key_cols[0]
        csd = per_task[t].std(axis=0, ddof=1)
        keep = row_sd[t] > 0
        ratio = csd[keep] / row_sd[t][keep]
        table.append({"task": t, "test_rows": int(len(gt)), "entity_column": ent,
                      "distinct_entities": int(gt[ent].nunique()),
                      "rows_per_entity": float(len(gt) / gt[ent].nunique()),
                      "eval_timestamps": int(gt[time_cols[0]].nunique()) if time_cols else None,
                      "cluster_over_row_sd_median": float(np.median(ratio)),
                      "cluster_over_row_sd_min": float(np.min(ratio)),
                      "cluster_over_row_sd_max": float(np.max(ratio)),
                      "entries_with_nonzero_sd": int(keep.sum())})

    # Zero-retrain driver-top3 read-out over all 27 entries.
    resc = json.load(open(os.path.join(RUN, "rescoring.json")))["checks"]
    top3 = {c["issue"]: c["evaluator"] for c in resc if c["task"] == "rel-f1/driver-top3"}
    names = dict(zip(order, derived["names_in_board_order"]))
    vals = sorted(top3.values())
    readout = {
        "entries": len(top3),
        "at_or_above_7554": sum(v >= 0.7554 for v in vals),
        "below_7554": sum(v < 0.7554 for v in vals),
        "max": max(vals), "max_points": max(vals) * 100, "max_issue": max(top3, key=top3.get), "max_name": names[max(top3, key=top3.get)],
        "median": float(np.median(vals)),
        "with_table6_counterpart": [
            {"issue": i, "method": m, "released": top3[i], "paper_mean": p, "paper_sd": s,
             "released_points": top3[i] * 100, "gap_points": (p - top3[i]) * 100,
             "gap_over_paper_sd": (p - top3[i]) / s} for i, (m, p, s) in TABLE6_TOP3.items()],
        "by_issue": {str(i): {"name": names[i], "auroc": top3[i]} for i in order},
    }

    out = {
        "label": "authored diagnostic, post hoc (fix round 1, ruling 1)",
        "source": "results/extension/a1-main draw files (stream 20261209), endpoints.json, rescoring.json, hosted test labels",
        "stacking_check_max_abs_diff": float(max(gap_check)),
        "simultaneous": {"pairs": len(pairs), "critical_value": crit,
                         "pairs_separated": int(sep.sum()),
                         "adjacent_separated": int(sum(sep[a] for a in adj))},
        "adjacent_classes": {"separated": sum(c["class"] == "separated" for c in classes),
                             "equivalent": sum(c["class"] == "equivalent" for c in classes),
                             "indeterminate": sum(c["class"] == "indeterminate" for c in classes),
                             "tolerance": TOL, "gaps": classes},
        "per_task": table,
        "tasks_one_row_per_entity": sum(r["rows_per_entity"] == 1.0 for r in table),
        "one_row_tasks_median_ratio_range": [min(r["cluster_over_row_sd_median"] for r in table if r["rows_per_entity"] == 1.0),
                                             max(r["cluster_over_row_sd_median"] for r in table if r["rows_per_entity"] == 1.0)],
        "zero_sd_cells_event_f1_trial": sum(27 - r["entries_with_nonzero_sd"] for r in table
                                            if r["task"].split("/")[0] in ("rel-event", "rel-f1", "rel-trial")),
        "driver_top3_readout": readout,
    }
    path = os.path.join(PKG, "results", "findings-derived-r1.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("stacking_check_max_abs_diff", "simultaneous", "adjacent_classes")}, default=str)[:1500])
    for row in table:
        print(row)
    print({k: v for k, v in readout.items() if k != "by_issue"})


if __name__ == "__main__":
    main()
