"""Compare the AMENDMENT-2 clean rerun (results/extension/a2-rerun-1) with the primary run (a2-main).

Imports nothing from src/ or scripts/. For each rerun (task, seed): the receipt's return code, the
prediction CSV's key bijection with the local test table, its test AUROC recomputed with sklearn, and
the same AUROC recomputed from the a2-main CSV and read from the a2-main done record. Tolerance, as
AMENDMENT-2.md fixes it: 0.0001 AUROC per seed. Byte equality of the CSVs and the largest prediction
difference are reported beside it and do not decide the match.

Usage: compare_a2_rerun.py [--rerun a2-rerun-1] [--main a2-main] [--out results/rerun-a2.json]
"""
import gzip
import hashlib
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

PKG = Path(__file__).resolve().parents[1]
ROOT = PKG.parents[1]
LABELS = ROOT / "cache" / "datasets" / "relbench-v1-eval" / "rel-f1"
TOL = 0.0001


def arg(name, default):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


def target_col(task):
    return re.search(r"^target_col:\s*(\S+)", (LABELS / "tasks" / task / "manifest.yaml").read_text(), re.M)[1]


def score(csv_path, task):
    tc = target_col(task)
    pred = pd.read_csv(csv_path, parse_dates=["date"])
    lab = pd.read_parquet(LABELS / "tasks" / task / "test.parquet").rename(columns={tc: "y"})
    m = pred.merge(lab, on=["driverId", "date"], how="inner")
    bij = len(pred) == len(lab) == len(m) and not pred.duplicated(["driverId", "date"]).any()
    return float(roc_auc_score(m["y"], m[tc])), bij, pred


def main():
    rerun, main_run = arg("--rerun", "a2-rerun-1"), arg("--main", "a2-main")
    out = PKG / arg("--out", "results/rerun-a2.json")
    rdir, mdir = PKG / "results" / "extension" / rerun, PKG / "results" / "extension" / main_run
    calls = json.loads((rdir / "calls.json").read_text())
    rows, differences = [], []
    for c in calls["calls"]:
        task, seed = c["task"], c["seed"]
        rc = json.loads(gzip.decompress((PKG / c["receipt"]).read_bytes()))
        r_csv = rdir / "preds" / task / f"seed{seed}" / f"rel-f1__{task}.csv"
        done = json.loads((mdir / "seeds" / f"{task}__seed{seed}.json").read_text())
        m_csv = PKG / done["csv"]
        row = {"task": task, "seed": seed, "rerun_exit_code": rc["returncode"]}
        if rc["returncode"] != 0 or not r_csv.exists():
            row["matched"] = False
            differences.append(f"{task} seed {seed}: rerun exited {rc['returncode']} or wrote no CSV")
            rows.append(row)
            continue
        a_r, bij_r, p_r = score(r_csv, task)
        a_m, bij_m, p_m = score(m_csv, task)
        tc = target_col(task)
        j = p_r.merge(p_m, on=["driverId", "date"], suffixes=("_rerun", "_main"))
        diff = (j[f"{tc}_rerun"] - j[f"{tc}_main"]).abs()
        row.update({
            "rerun_test_auroc": a_r, "main_test_auroc_recomputed": a_m,
            "main_test_auroc_done_record": done["test_auroc_local_labels"],
            "abs_difference": abs(a_r - done["test_auroc_local_labels"]),
            "rerun_key_bijection": bij_r, "main_key_bijection": bij_m,
            "csv_byte_identical": hashlib.sha256(r_csv.read_bytes()).hexdigest() == done["csv_sha256"],
            "max_abs_prediction_difference": float(diff.max()), "rows_compared": int(len(j)),
            "rerun_seconds": c["seconds"], "main_seconds": done["seconds"],
        })
        row["matched"] = bool(bij_r and bij_m and row["abs_difference"] <= TOL and abs(a_m - done["test_auroc_local_labels"]) <= 1e-12)
        if not row["matched"]:
            differences.append(f"{task} seed {seed}: rerun {a_r} vs main {done['test_auroc_local_labels']}")
        rows.append(row)
    progress = [json.loads(l) for l in (rdir / "progress.jsonl").read_text().splitlines() if l.strip()]
    ends = [e for e in progress if e.get("event") == "run_end"]
    record = {
        "label": "clean rerun (AMENDMENT-2)",
        "environment": ("fresh venv .venv-a2-rerun-1 outside environment/, built by uv sync --frozen --no-cache from "
                        "environment/gnn/uv.lock with UV_NO_CACHE=1 and PYTHONDONTWRITEBYTECODE=1 "
                        "(results/logs/a2-rerun-1-build.log); a new empty --cache_dir for the example's materialised "
                        "graph and text embeddings, deleted after; new run directory results/extension/" + rerun
                        + "; the hash-locked downloads in cache/hf read as inputs"),
        "commands": [
            "cd ../../toolkit && PRT_HEAVY_GB=2 python3 -m prt heavy -- bash "
            "./validate/a2_build_rerun_env.sh",
            "cd ../../toolkit && PRT_HEAVY_GB=6 python3 -m prt heavy -- bash "
            "./validate/a2_rerun_chain.sh",
        ] + [c["command"] for c in calls["calls"]],
        "compared_against": f"results/extension/{main_run}",
        "compared": ["test AUROC per (task, seed) on the local test labels",
                     "key bijection of each rerun CSV with the test table"],
        "reported_not_compared": ["CSV byte equality", "largest absolute prediction difference", "seconds"],
        "excluded_fields": ["timings", "absolute paths in receipts"],
        "tolerances": {"test AUROC per seed": TOL, "a2-main done record against its own CSV": 1e-12},
        "seeds": sorted({c["seed"] for c in calls["calls"]}), "tasks": sorted({c["task"] for c in calls["calls"]}),
        "gnn_cache_deleted": bool(ends and ends[-1].get("gnn_cache_deleted")),
        "rows": rows,
        "matched": bool(rows) and all(r["matched"] for r in rows),
        "differences": differences,
        "n_differences": len(differences),
    }
    with open(out, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({k: record[k] for k in ("matched", "n_differences", "seeds", "tasks")}))
    return 0 if record["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())
