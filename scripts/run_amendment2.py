"""Amendment 2 runner (AMENDMENT-2.md): retrain the released rel-f1 GNN over many training seeds.

Each (task, seed) is one unmodified call of RelBench's examples/gnn_entity.py at the pinned commit,
with one gzip receipt per call. The prediction CSV of every call is kept and scored with RelBench's
evaluator against the local test-label copy (the same copy the sealed study scored). The run is
resumable per seed: a (task, seed) whose done record exists is skipped, and no existing file is
ever overwritten.

Usage:
  run_amendment2.py <run_name> [--seeds 0-19,42] [--tasks driver-top3,driver-dnf] [--dev]
--dev skips the seal check and writes under results/dev/ (used only before the seal, for the pilot).
"""
import argparse
import hashlib
import json
import math
import os
import resource
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("../..")
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "src"))
sys.path.insert(0, str(ROOT / "toolkit"))
from prt import integrity  # noqa: E402

RELBENCH = ROOT / "cache" / "src" / "stanford-star__relbench"
RELBENCH_COMMIT = "19d501374de5468567066bea08ec15320f8f07ae"
GNN_CACHE = ROOT / "cache" / "datasets" / "relbench-gnn-examples-cache"
HF_HOME = ROOT / "cache" / "hf"
SEALS = ["results/freeze.json", "results/amendment-1-freeze.json", "results/amendment-2-freeze.json"]
DATASET = "rel-f1"
TASKS = ["driver-top3", "driver-dnf"]
PRIMARY_SEEDS = list(range(20))
EXTRA_SEEDS = [42]  # the leaderboard file's seed, reported apart from the primary 20
PAPER = {"driver-top3": (0.7554, 0.0063), "driver-dnf": (0.7262, 0.0027)}  # Table 6, mean and sd over 5 runs
LEADERBOARD_FILE = {"driver-top3": 0.6801, "driver-dnf": 0.7260674376616405}  # released issue-380 file, 4 dp for top3
T975 = {19: 2.093024054408263, 20: 2.0859634472658364, 9: 2.2621571627409915}


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_seeds(text):
    out = []
    for part in text.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def seal_problems():
    problems = []
    for s in SEALS:
        if not (PKG / s).exists():
            problems.append(f"missing seal: {s}")
        else:
            problems += integrity.check_seal(str(PKG), s)
    return problems


def child_peak_gb():
    # macOS reports ru_maxrss in bytes
    return resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 2 ** 30


def parse_metrics(stdout, label):
    """The dict printed after 'Best Val metrics:' or 'Best test metrics:' by gnn_entity.py."""
    m = re.findall(rf"{label}: (\{{[^}}]*\}})", stdout)
    if not m:
        return None
    txt = re.sub(r"np\.float64\(([^)]*)\)", r"\1", m[-1])
    try:
        return json.loads(txt.replace("'", '"'))
    except json.JSONDecodeError:
        return None


def score_local(task_name, csv_path):
    """RelBench's evaluator on the local test-label copy (the copy every sealed score used)."""
    from relbench.submit import evaluate_task
    from s302 import data

    ds_name = task_name.split("/")[0]
    with open(csv_path, "rb") as f:
        return float(evaluate_task(task_name, f, dataset=str(data.LABELS / ds_name))["roc_auc"])


def run_one(run_dir, task, seed, python, log):
    done = run_dir / "seeds" / f"{task}__seed{seed}.json"
    if done.exists():
        log({"event": "seed_skipped_done", "task": task, "seed": seed})
        return json.loads(done.read_text())
    pred_dir = run_dir / "preds" / task / f"seed{seed}"
    if pred_dir.exists() and any(pred_dir.iterdir()):
        # an interrupted attempt: keep it, rerun into a numbered sibling
        k = 2
        while (run_dir / "preds" / task / f"seed{seed}-attempt{k}").exists():
            k += 1
        pred_dir = run_dir / "preds" / task / f"seed{seed}-attempt{k}"
    pred_dir.mkdir(parents=True)
    receipt = PKG / "results" / "receipts" / f"{run_dir.name}-{task}-seed{seed}.json.gz"
    k = 2
    while receipt.exists():
        receipt = PKG / "results" / "receipts" / f"{run_dir.name}-{task}-seed{seed}-attempt{k}.json.gz"
        k += 1
    cmd = [python, "examples/gnn_entity.py", "--dataset", DATASET, "--task", task, "--seed", str(seed),
           "--cache_dir", str(GNN_CACHE), "--pred_dir", str(pred_dir)]
    env = dict(os.environ, HF_HOME=str(HF_HOME), TQDM_DISABLE="1", PYTHONHASHSEED="0")
    log({"event": "seed_start", "task": task, "seed": seed, "pred_dir": str(pred_dir.relative_to(PKG))})
    t0 = time.time()
    rec = integrity.run_with_receipt(cmd, str(receipt), cwd=str(RELBENCH), timeout=3600, env=env)
    secs = round(time.time() - t0, 1)
    (pred_dir / "stdout.txt").write_text(rec.get("stdout") or "")
    (pred_dir / "stderr.txt").write_text(rec.get("stderr") or "")
    csv = pred_dir / f"{DATASET}__{task}.csv"
    result = {"task": task, "seed": seed, "exit_code": rec["returncode"], "seconds": secs,
              "receipt": str(receipt.relative_to(PKG)), "pred_dir": str(pred_dir.relative_to(PKG)),
              "child_peak_gb_so_far": round(child_peak_gb(), 3)}
    if rec["returncode"] == 0 and csv.exists():
        result["csv"] = str(csv.relative_to(PKG))
        result["csv_sha256"] = sha256(csv)
        result["test_auroc_local_labels"] = score_local(f"{DATASET}/{task}", csv)
        val = parse_metrics(rec["stdout"], "Best Val metrics")
        test = parse_metrics(rec["stdout"], "Best test metrics")
        result["val_auroc"] = val.get("roc_auc") if val else None
        result["test_auroc_hosted_evaluator"] = test.get("roc_auc") if test else None
        done.parent.mkdir(parents=True, exist_ok=True)
        with integrity.open_new(done) as f:
            json.dump(result, f, indent=1)
        log(dict(result, event="seed_done"))
    else:
        log(dict(result, event="seed_failed", stderr_tail=(rec.get("stderr") or "")[-600:]))
    return result


def summarise(results, seeds):
    """Per task: seed mean, sd (ddof 1), 95% t interval, gap to the paper, the sealed outcome rule."""
    out = {}
    for task in TASKS:
        vals = [r["test_auroc_local_labels"] for r in results
                if r.get("task") == task and r.get("seed") in seeds and "test_auroc_local_labels" in r]
        n = len(vals)
        entry = {"n_seeds": n, "values": vals}
        if n >= 2:
            mean = sum(vals) / n
            sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / (n - 1))
            t = T975.get(n - 1)
            if t is None:
                from scipy.stats import t as tdist
                t = float(tdist.ppf(0.975, n - 1))
            half = t * sd / math.sqrt(n)
            pm, psd = PAPER[task]
            lo, hi = mean - half, mean + half
            outcome = "consistent with the paper" if lo <= pm <= hi else ("below the paper" if hi < pm else "above the paper")
            lb = LEADERBOARD_FILE[task]
            entry.update({
                "mean": mean, "sd": sd, "ci95": [lo, hi], "paper_mean": pm, "paper_sd": psd,
                "gap_points": (pm - mean) * 100, "outcome": outcome, "min": min(vals), "max": max(vals),
                "leaderboard_file_auroc": lb,
                "seeds_at_or_below_leaderboard_file": sum(v <= lb for v in vals),
            })
        out[task] = entry
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_name")
    ap.add_argument("--seeds", default=None)
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--dev", action="store_true")
    a = ap.parse_args()
    if not a.dev:
        problems = seal_problems()
        if problems:
            print("seal check failed:", problems, file=sys.stderr)
            return 3
    import subprocess
    head = subprocess.run(["git", "-C", str(RELBENCH), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if head != RELBENCH_COMMIT or subprocess.run(["git", "-C", str(RELBENCH), "diff", "--quiet", "HEAD"]).returncode != 0:
        print(f"relbench clone is not a clean checkout of {RELBENCH_COMMIT}", file=sys.stderr)
        return 4
    base = PKG / "results" / ("dev" if a.dev else "extension")
    run_dir = base / a.run_name
    resumed = run_dir.exists()
    (run_dir / "seeds").mkdir(parents=True, exist_ok=True)
    log = lambda rec: integrity.append_progress(run_dir / "progress.jsonl", dict(rec, t=time.time()))
    seeds = parse_seeds(a.seeds) if a.seeds else PRIMARY_SEEDS + EXTRA_SEEDS
    tasks = [t for t in a.tasks.split(",") if t]
    python = sys.executable
    log({"event": "run_start" if not resumed else "run_resumed", "seeds": seeds, "tasks": tasks, "python": python,
         "gnn_entity_sha256": sha256(RELBENCH / "examples" / "gnn_entity.py"),
         "model_sha256": sha256(RELBENCH / "examples" / "model.py"),
         "text_embedder_sha256": sha256(RELBENCH / "examples" / "text_embedder.py")})
    results = []
    # seed-major order, the two tasks alternating, so a cut run still has paired seeds on both tasks
    for seed in seeds:
        for task in tasks:
            results.append(run_one(run_dir, task, seed, python, log))
    all_done = [json.loads(p.read_text()) for p in sorted((run_dir / "seeds").glob("*.json"))]
    complete = all((run_dir / "seeds" / f"{t}__seed{s}.json").exists() for t in tasks for s in seeds)
    summary = {"amendment": "AMENDMENT-2.md", "run": a.run_name, "dataset": DATASET, "complete": complete,
               "primary_seeds": PRIMARY_SEEDS, "extra_seeds": EXTRA_SEEDS,
               "primary": summarise(all_done, set(PRIMARY_SEEDS)),
               "extra": {t: [r for r in all_done if r["task"] == t and r["seed"] in EXTRA_SEEDS] for t in TASKS},
               "finished": now()}
    name = "summary.json"
    k = 2
    while (run_dir / name).exists():
        name = f"summary-{k}.json"
        k += 1
    with integrity.open_new(run_dir / name) as f:
        json.dump(summary, f, indent=1)
    log({"event": "run_end", "complete": complete, "summary": name})
    print(json.dumps(summary["primary"], indent=1))
    return 0 if complete else 1


if __name__ == "__main__":
    sys.exit(main())
