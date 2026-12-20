"""Load hosted test labels and released prediction CSVs, aligned by RelBench's own key join."""
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("../..")
PKG = ROOT / "projects" / "relbench-resampled"
LABELS = ROOT / "cache" / "datasets" / "relbench-v1-eval"
SUBS = ROOT / "cache" / "datasets" / "relbench-submissions"
LEADERBOARD = ROOT / "cache" / "src" / "stanford-star__relbench" / "leaderboard" / "leaderboard.json"
INPUTS_LOCK = PKG / "environment" / "inputs.lock.json"

TASKS = [
    "rel-amazon/user-churn", "rel-amazon/item-churn", "rel-avito/user-visits", "rel-avito/user-clicks",
    "rel-event/user-repeat", "rel-event/user-ignore", "rel-f1/driver-dnf", "rel-f1/driver-top3",
    "rel-hm/user-churn", "rel-stack/user-engagement", "rel-stack/user-badge", "rel-trial/study-outcome",
]


def load_task(task_name):
    """Return (task object, ground-truth test dataframe) from the local label copy."""
    from relbench.load import RelBenchDataset

    ds_name, name = task_name.split("/")
    task = RelBenchDataset(str(LABELS / ds_name)).load_task(name)
    gt = task.get_table("test", mask_input_cols=False).df
    return task, gt


def board_entries():
    """Leaderboard entries with all 12 classification tasks and a released zip, in issue order."""
    board = json.loads(LEADERBOARD.read_text())
    lock = json.loads(INPUTS_LOCK.read_text())["submissions"]
    out = []
    for e in board:
        b = (e["boards"].get("binary_classification") or {})
        cands = lock.get(str(e["issue"]), {}).get("candidates", [])
        if b.get("cov") == 1.0 and cands:
            out.append({"issue": e["issue"], "name": e["name"], "in_context": e["in_context"],
                        "published": b["results"], "published_mean": b["mean"],
                        "zip": SUBS / cands[0]["file"], "zip_sha256": cands[0]["sha256"]})
    return out


def read_prediction_csv(zip_path, task_name):
    ds_name, name = task_name.split("/")
    suffix = f"{ds_name}__{name}.csv"
    with zipfile.ZipFile(zip_path) as z:
        members = [m for m in z.namelist() if m.rsplit("/", 1)[-1] == suffix and not m.startswith("__MACOSX")]
        if len(members) != 1:
            raise ValueError(f"{zip_path.name}: {len(members)} members named {suffix}")
        with z.open(members[0]) as f:
            return pd.read_csv(f)


def aligned_predictions(task, gt, pred_df):
    """Prediction vector aligned to gt rows, using the evaluator's validation and join."""
    from relbench.submit import _build_pred_array

    return np.asarray(_build_pred_array(task, gt, pred_df), dtype=np.float64)


def evaluator_score(task_name, zip_path):
    """The official path: relbench.submit.evaluate_task on the local label copy."""
    from relbench.submit import evaluate_task

    ds_name, name = task_name.split("/")
    suffix = f"{ds_name}__{name}.csv"
    with zipfile.ZipFile(zip_path) as z:
        member = [m for m in z.namelist() if m.rsplit("/", 1)[-1] == suffix and not m.startswith("__MACOSX")][0]
        with z.open(member) as f:
            return float(evaluate_task(task_name, f, dataset=str(LABELS / ds_name))["roc_auc"])


def hash_mismatches(expected):
    """expected: {path: sha256}. Returns 'missing: p' or 'changed: p' for each file that differs."""
    import hashlib

    out = []
    for path, digest in sorted(expected.items(), key=lambda kv: str(kv[0])):
        path = Path(path)
        if not path.exists():
            out.append(f"missing: {path}")
            continue
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while block := f.read(1 << 20):
                h.update(block)
        if h.hexdigest() != digest:
            out.append(f"changed: {path}")
    return out


def verify_inputs(entries):
    """Check the 12 tasks' label files, the entries' zips and leaderboard.json against inputs.lock.json."""
    lock = json.loads(INPUTS_LOCK.read_text())
    expected = {LEADERBOARD: lock["leaderboard_json_sha256"]}
    wanted_ds = {t.split("/")[0] for t in TASKS}
    for rel, digest in lock["labels"].items():
        if rel.split("/")[0] in wanted_ds:
            expected[LABELS / rel] = digest
    for e in entries:
        expected[e["zip"]] = e["zip_sha256"]
    return hash_mismatches(expected)
