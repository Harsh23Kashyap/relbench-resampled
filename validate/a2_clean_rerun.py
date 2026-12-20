"""AMENDMENT-2 clean rerun, step 2: rerun seeds 0, 1 and 42 on both tasks in the fresh venv.

Written apart from scripts/run_amendment2.py and importing nothing from src/ or scripts/. Each call is
the same unmodified command AMENDMENT-2.md fixes (examples/gnn_entity.py at the pinned commit, default
flags), with three differences that turn caches off: the fresh venv's python, a new empty --cache_dir
for the example's materialised graph and text embeddings (deleted after), and a new --pred_dir under
results/extension/a2-rerun-1. The hash-locked downloads in cache/hf are read as inputs. Standard
library only; scoring and comparison happen in validate/compare_a2_rerun.py.

Usage: python3 a2_clean_rerun.py <fresh venv python>
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
ROOT = PKG.parents[1]
sys.path.insert(0, str(ROOT / "toolkit"))
from prt import integrity  # noqa: E402

RELBENCH = ROOT / "cache" / "src" / "stanford-star__relbench"
COMMIT = "19d501374de5468567066bea08ec15320f8f07ae"
RUN = "a2-rerun-1"
SEEDS = [0, 1, 42]
TASKS = ["driver-top3", "driver-dnf"]


def main():
    python = sys.argv[1]
    if not Path(os.path.abspath(python)).is_relative_to(PKG / ".venv-a2-rerun-1"):
        print("expects the fresh venv's python", file=sys.stderr)
        return 2
    head = subprocess.run(["git", "-C", str(RELBENCH), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(RELBENCH), "diff", "--quiet", "HEAD"]).returncode != 0
    if head != COMMIT or dirty:
        print("relbench checkout is not a clean copy of the pinned commit", file=sys.stderr)
        return 4
    run_dir = PKG / "results" / "extension" / RUN
    gnn_cache = PKG / ".a2-rerun-1-gnncache"
    if run_dir.exists() or gnn_cache.exists():
        print("rerun paths already exist; refusing to reuse them", file=sys.stderr)
        return 2
    run_dir.mkdir(parents=True)
    gnn_cache.mkdir()
    log = lambda r: integrity.append_progress(run_dir / "progress.jsonl", dict(r, t=time.time()))
    env = dict(os.environ, HF_HOME=str(ROOT / "cache" / "hf"), TQDM_DISABLE="1", PYTHONHASHSEED="0",
               PYTHONDONTWRITEBYTECODE="1")
    log({"event": "run_start", "python": python, "seeds": SEEDS, "tasks": TASKS, "relbench_commit": head})
    calls = []
    for seed in SEEDS:
        for task in TASKS:
            pred_dir = run_dir / "preds" / task / f"seed{seed}"
            pred_dir.mkdir(parents=True)
            receipt = PKG / "results" / "receipts" / f"{RUN}-{task}-seed{seed}.json.gz"
            cmd = [python, "examples/gnn_entity.py", "--dataset", "rel-f1", "--task", task, "--seed", str(seed),
                   "--cache_dir", str(gnn_cache), "--pred_dir", str(pred_dir)]
            log({"event": "call_start", "task": task, "seed": seed})
            t0 = time.time()
            rec = integrity.run_with_receipt(cmd, str(receipt), cwd=str(RELBENCH), timeout=3600, env=env)
            (pred_dir / "stdout.txt").write_text(rec.get("stdout") or "")
            (pred_dir / "stderr.txt").write_text(rec.get("stderr") or "")
            item = {"task": task, "seed": seed, "exit_code": rec["returncode"], "seconds": round(time.time() - t0, 1),
                    "receipt": str(receipt.relative_to(PKG)), "command": " ".join(cmd)}
            calls.append(item)
            log(dict(item, event="call_done"))
    shutil.rmtree(gnn_cache)
    with integrity.open_new(run_dir / "calls.json") as f:
        json.dump({"run": RUN, "python": python, "calls": calls}, f, indent=1)
    log({"event": "run_end", "gnn_cache_deleted": not gnn_cache.exists()})
    return 0 if all(c["exit_code"] == 0 for c in calls) else 1


if __name__ == "__main__":
    sys.exit(main())
