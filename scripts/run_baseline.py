"""Baseline on the development slice: re-score GNN (issue 380) and LightGBM (issue 390)
on rel-f1/driver-dnf, rel-f1/driver-top3 and rel-trial/study-outcome with the RelBench
evaluator and with this package's AUROC. Writes results/baseline/ once; refuses to overwrite.
"""
import json
import sys
import time
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "src"))
sys.path.insert(0, "../../toolkit")

from prt import integrity  # noqa: E402
from s302 import assemble, data  # noqa: E402

DEV_TASKS = ["rel-f1/driver-dnf", "rel-f1/driver-top3", "rel-trial/study-outcome"]
DEV_ISSUES = (380, 390)


def main():
    out_dir = PKG / "results" / "baseline"
    if (out_dir / "baseline.json").exists():
        print("results/baseline/baseline.json exists; refusing to overwrite", file=sys.stderr)
        return 2
    out_dir.mkdir(parents=True, exist_ok=True)
    progress = out_dir / "progress.jsonl"
    log = lambda rec: integrity.append_progress(progress, dict(rec, t=time.time()))
    entries = [e for e in data.board_entries() if e["issue"] in DEV_ISSUES]
    _, checks = assemble.database_inputs(DEV_TASKS, entries, log=log)
    for c in checks:
        c["evaluator_minus_published"] = c["evaluator"] - c["published"]
        c["ours_minus_published"] = c["ours"] - c["published"]
        c["exact"] = abs(c["evaluator_minus_published"]) <= 1e-12 and abs(c["ours_minus_published"]) <= 1e-12
    rec = {"label": "released-output replay", "slice": DEV_TASKS, "issues": list(DEV_ISSUES),
           "checks": checks, "all_exact": all(c["exact"] for c in checks)}
    with integrity.open_new(out_dir / "baseline.json") as f:
        json.dump(rec, f, indent=1)
    for c in checks:
        print(f"{c['issue']} {c['task']}: evaluator={c['evaluator']!r} ours={c['ours']!r} published={c['published']!r} exact={c['exact']}")
    return 0 if rec["all_exact"] else 1


if __name__ == "__main__":
    sys.exit(main())
