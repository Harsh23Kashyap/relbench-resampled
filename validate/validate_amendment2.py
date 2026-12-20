"""Second implementation of the AMENDMENT-2 summary (results/extension/a2-main).

Written from AMENDMENT-2.md, the RelBench metric definition (unweighted ROC AUC of the prediction column
against the task's target column on the test table) and the raw files only. It imports nothing from
src/ or scripts/. From the prediction CSVs, the done records, the receipts, stdout, progress.jsonl and
the local test labels it recomputes:
  * the three seal files, the label hashes against environment/inputs.lock.json, the run record;
  * per (task, seed): receipt command, cwd and return code, CSV hash, key bijection with the test
    table (no duplicates, no missing or extra rows), the test split (every row at or after the
    dataset's test_timestamp), test AUROC with sklearn after its own key alignment, and the validation
    and hosted-evaluator scores parsed from stdout;
  * seed membership (seeds 0 to 19 primary, 42 apart, both tasks, one record each, distinct models);
  * the primary endpoint per task (mean, SD with ddof 1, 95% t interval with scipy's t quantile,
    the sealed outcome rule, gap in AUROC points, min, max, seeds at or below the leaderboard file);
  * the secondary measures, descriptive: training-seed SD next to the paper's 5-run SD and the
    released GNN file's test-entity SD from the sealed clustered draws, all in AUROC points; seed 42
    against the released issue-380 file;
and runs planted corruptions that must each make the validation fail.

Usage: validate_amendment2.py [run_name] [--out results/amendment-2-validation.json]
"""
import copy
import gzip
import hashlib
import io
import json
import re
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

PKG = Path(__file__).resolve().parents[1]
ROOT = PKG.parents[1]
CACHE = ROOT / "cache"
LABELS = CACHE / "datasets" / "relbench-v1-eval" / "rel-f1"
RELBENCH = CACHE / "src" / "stanford-star__relbench"
ZIP380 = CACHE / "datasets" / "relbench-submissions" / "issue380-gnn-classification.zip"
SEALS = ["results/freeze.json", "results/amendment-1-freeze.json", "results/amendment-2-freeze.json"]
TASKS = ["driver-top3", "driver-dnf"]
PRIMARY = list(range(20))
EXTRA = [42]
EXACT = 1e-12


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256(path):
    return sha256_bytes(Path(path).read_bytes())


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": str(detail)})
        return bool(ok)

    @property
    def passed(self):
        return all(c["ok"] for c in self.items)


# ---------------------------------------------------------------- loading (raw files only)

def paper_constants():
    """Table 6 values as AMENDMENT-2.md quotes them, in AUROC points."""
    text = (PKG / "AMENDMENT-2.md").read_text()
    top3 = re.search(r"75\.54 plus or minus ([0-9]+\.[0-9]+)", text)
    dnf = re.search(r"72\.62 plus or minus ([0-9]+\.[0-9]+)", text)
    return {"driver-top3": (75.54, float(top3[1])), "driver-dnf": (72.62, float(dnf[1]))}


def target_col(task):
    text = (LABELS / "tasks" / task / "manifest.yaml").read_text()
    return re.search(r"^target_col:\s*(\S+)", text, re.M)[1]


def test_cutoff():
    text = (LABELS / "manifest.yaml").read_text()
    return pd.Timestamp(re.search(r"^test_timestamp:\s*'?([0-9-]+)'?", text, re.M)[1])


def load_state(run):
    run_dir = PKG / "results" / "extension" / run
    progress = [json.loads(l) for l in (run_dir / "progress.jsonl").read_text().splitlines() if l.strip()]
    done, csv, stdout, receipts, attempts = {}, {}, {}, {}, []
    for p in sorted((run_dir / "seeds").glob("*.json")):
        rec = json.loads(p.read_text())
        done[p.name] = rec
        key = (rec.get("task"), rec.get("seed"))
        if rec.get("csv") and (PKG / rec["csv"]).exists():
            csv[key] = (PKG / rec["csv"]).read_bytes()
        so = PKG / rec.get("pred_dir", "missing") / "stdout.txt"
        stdout[key] = so.read_text() if so.exists() else None
        rp = PKG / rec.get("receipt", "missing")
        receipts[key] = json.loads(gzip.decompress(rp.read_bytes())) if rp.exists() else None
    for task in TASKS:
        d = run_dir / "preds" / task
        attempts += sorted(str(x.relative_to(PKG)) for x in d.glob("*-attempt*")) if d.exists() else []
    ends = [e for e in progress if e.get("event") == "run_end" and e.get("complete")]
    summary_name = ends[-1]["summary"] if ends else None
    summary = json.loads((run_dir / summary_name).read_text()) if summary_name else None
    label_bytes = {t: (LABELS / "tasks" / t / "test.parquet").read_bytes() for t in TASKS}
    labels = {t: pd.read_parquet(io.BytesIO(b)) for t, b in label_bytes.items()}
    rr = PKG / "results" / f"extension-run-{run}.json"
    run_record = json.loads(rr.read_text()) if rr.exists() else None
    return {"run": run, "run_dir": str(run_dir.relative_to(PKG)), "progress": progress, "done": done, "csv": csv,
            "stdout": stdout, "receipts": receipts, "attempts": attempts, "summary": summary,
            "summary_name": summary_name, "label_bytes": label_bytes, "labels": labels, "run_record": run_record}


def released_380():
    """The released issue-380 AUROCs (sealed rescoring) and prediction tables."""
    resc = json.loads((PKG / "results" / "extension" / "a1-main" / "rescoring.json").read_text())
    auc = {t: next(c["evaluator"] for c in resc["checks"] if c["issue"] == 380 and c["task"] == f"rel-f1/{t}")
           for t in TASKS}
    with zipfile.ZipFile(ZIP380) as z:
        preds = {t: pd.read_csv(io.BytesIO(z.read(f"rel-f1__{t}.csv"))) for t in TASKS}
    return auc, preds, resc


# ---------------------------------------------------------------- checks

def auroc_from_csv(raw, labels, task, cutoff, ck, tag):
    tcol = target_col(task)
    df = pd.read_csv(io.BytesIO(raw), parse_dates=["date"])
    ok = ck.add(f"{tag}: columns", list(df.columns) == ["driverId", "date", tcol], list(df.columns))
    if not ok:
        return None
    keys = ["driverId", "date"]
    lab = labels.rename(columns={tcol: "y"})
    ck.add(f"{tag}: no duplicate keys", not df.duplicated(keys).any() and not lab.duplicated(keys).any(),
           f"{int(df.duplicated(keys).sum())} duplicate prediction keys")
    m = df.merge(lab, on=keys, how="inner", validate="many_to_many")
    ck.add(f"{tag}: key bijection with the test table", len(df) == len(lab) == len(m),
           f"{len(df)} predictions, {len(lab)} test rows, {len(m)} matched")
    ck.add(f"{tag}: test split", bool((df["date"] >= cutoff).all()), f"earliest {df['date'].min().date()}")
    ck.add(f"{tag}: finite scores", bool(np.isfinite(df[tcol].to_numpy(float)).all()), "")
    if len(m) == 0 or m["y"].nunique() < 2:
        return None
    return float(roc_auc_score(m["y"].to_numpy(), m[tcol].to_numpy(float)))


def parse_score(stdout, label):
    lines = [l for l in (stdout or "").splitlines() if l.startswith(label + ":")]
    if not lines:
        return None
    m = re.search(r"'roc_auc': (?:np\.float64\()?([-0-9.eE+]+)", lines[-1])
    return float(m[1]) if m else None


def recompute_task(vals_by_seed, task, paper, lb_threshold):
    vals = np.array([vals_by_seed[s] for s in PRIMARY if s in vals_by_seed], dtype=float)
    n = len(vals)
    out = {"n_seeds": n}
    if n < 2:
        return out
    mean = float(vals.mean())
    sd = float(vals.std(ddof=1))
    half = float(stats.t.ppf(0.975, n - 1)) * sd / np.sqrt(n)
    lo, hi = mean - half, mean + half
    pm = paper[task][0] / 100
    outcome = "consistent with the paper" if lo <= pm <= hi else ("below the paper" if hi < pm else "above the paper")
    out.update({"mean": mean, "sd": sd, "ci95": [lo, hi], "paper_mean": pm, "paper_sd": paper[task][1] / 100,
                "gap_points": (pm - mean) * 100, "outcome": outcome, "min": float(vals.min()), "max": float(vals.max()),
                "seeds_at_or_below_leaderboard_file": int((vals <= lb_threshold).sum())})
    return out


def close(a, b, tol=EXACT):
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return abs(float(a) - float(b)) <= tol
    return a == b


def validate(state, ref, ck):
    """Every check on one state; returns the recomputed values."""
    run = state["run"]
    cutoff = test_cutoff()
    paper = ref["paper"]
    lock = ref["lock"]
    # seals and input hashes
    for s in SEALS:
        rec = json.loads((PKG / s).read_text())
        bad = [f for f, h in rec["files"].items() if not (PKG / f).exists() or sha256(PKG / f) != h]
        ck.add(f"seal intact: {s}", not bad, bad)
    for t in TASKS:
        want = lock.get(f"rel-f1/tasks/{t}/test.parquet")
        ck.add(f"label hash: {t}", want is not None and sha256_bytes(state["label_bytes"][t]) == want, want)
    sealed_at = datetime.strptime(json.loads((PKG / SEALS[2]).read_text())["sealed_at"], "%Y-%m-%dT%H:%M:%S%z").timestamp()
    starts = [e["t"] for e in state["progress"] if e.get("event") in ("run_start", "seed_start")]
    ck.add("every training call started after the amendment-2 seal", starts and min(starts) >= sealed_at,
           f"first start {min(starts) - sealed_at:.1f} s after the seal" if starts else "no starts")

    # membership
    keys = [(r.get("task"), r.get("seed")) for r in state["done"].values()]
    ck.add("one done record per (task, seed)", len(keys) == len(set(keys)), f"{len(keys)} records")
    for name, r in state["done"].items():
        ck.add(f"done file name matches its record: {name}", name == f"{r.get('task')}__seed{r.get('seed')}.json", "")
    want_keys = {(t, s) for t in TASKS for s in PRIMARY + EXTRA}
    ck.add("seed membership: 0 to 19 and 42 on both tasks", set(keys) == want_keys,
           f"missing {sorted(want_keys - set(keys))}, extra {sorted(set(keys) - want_keys)}")

    aucs, vals_by_task, per_seed = {}, {t: {} for t in TASKS}, []
    for name, r in sorted(state["done"].items()):
        key = (r.get("task"), r.get("seed"))
        tag = f"{key[0]} seed {key[1]}"
        raw = state["csv"].get(key)
        if not ck.add(f"{tag}: CSV present", raw is not None, r.get("csv")):
            continue
        ck.add(f"{tag}: CSV sha256 equals the done record", sha256_bytes(raw) == r.get("csv_sha256"), "")
        rc = state["receipts"].get(key)
        if ck.add(f"{tag}: receipt present", rc is not None, r.get("receipt")):
            expect = ["examples/gnn_entity.py", "--dataset", "rel-f1", "--task", key[0], "--seed", str(key[1])]
            cmd = rc.get("cmd") or []
            ck.add(f"{tag}: receipt command is the unmodified default-flag call",
                   len(cmd) == 12 and cmd[1:8] == expect and cmd[8] == "--cache_dir" and cmd[10] == "--pred_dir"
                   and cmd[11] == str(PKG / r["pred_dir"]), " ".join(cmd[1:]))
            ck.add(f"{tag}: receipt cwd is the pinned relbench checkout", rc.get("cwd") == str(RELBENCH), rc.get("cwd"))
            ck.add(f"{tag}: receipt return code 0 and done record agrees", rc.get("returncode") == 0 == r.get("exit_code"), "")
            ck.add(f"{tag}: stdout.txt equals the receipt's stdout", state["stdout"].get(key) == rc.get("stdout"), "")
        auc = auroc_from_csv(raw, state["labels"][key[0]], key[0], cutoff, ck, tag)
        ok = auc is not None and abs(auc - r.get("test_auroc_local_labels", float("nan"))) <= EXACT
        ck.add(f"{tag}: recomputed test AUROC equals the done record", ok,
               f"recomputed {auc}, recorded {r.get('test_auroc_local_labels')}")
        val = parse_score(state["stdout"].get(key), "Best Val metrics")
        hosted = parse_score(state["stdout"].get(key), "Best test metrics")
        ck.add(f"{tag}: validation AUROC parsed from stdout equals the done record",
               val is not None and r.get("val_auroc") is not None and abs(val - r["val_auroc"]) <= EXACT, f"{val}")
        ck.add(f"{tag}: hosted-evaluator AUROC parsed from stdout equals the done record",
               hosted is not None and r.get("test_auroc_hosted_evaluator") is not None
               and abs(hosted - r["test_auroc_hosted_evaluator"]) <= EXACT, f"{hosted}")
        if auc is not None:
            vals_by_task[key[0]][key[1]] = auc
        per_seed.append({"task": key[0], "seed": key[1], "test_auroc": auc, "val_auroc": val,
                         "hosted_minus_local": None if hosted is None or auc is None else hosted - auc,
                         "seconds": r.get("seconds"), "child_peak_gb_so_far": r.get("child_peak_gb_so_far")})
        aucs[key] = auc
    for t in TASKS:
        hashes = [sha256_bytes(state["csv"][k]) for k in state["csv"] if k[0] == t]
        ck.add(f"{t}: every seed gives a different prediction file", len(hashes) == len(set(hashes)),
               f"{len(set(hashes))} distinct of {len(hashes)}")

    # failed attempts are kept with their logs
    failed = [e for e in state["progress"] if e.get("event") == "seed_failed"]
    gone = [e.get("pred_dir") for e in failed if not (PKG / str(e.get("pred_dir"))).exists()]
    ck.add("failed attempts: every seed_failed directory is kept", not gone,
           f"{len(failed)} seed_failed events, {len(state['attempts'])} attempt directories, missing {gone}")

    # primary endpoint
    s = state["summary"]
    recomputed = {}
    if ck.add("summary present (run_end with complete true)", s is not None, state["summary_name"]):
        ck.add("summary says complete", s.get("complete") is True, "")
        ck.add("summary seed lists", s.get("primary_seeds") == PRIMARY and s.get("extra_seeds") == EXTRA, "")
    for t in TASKS:
        thr_summary = (s or {}).get("primary", {}).get(t, {}).get("leaderboard_file_auroc")
        thr = thr_summary if isinstance(thr_summary, (int, float)) else ref["released_auc"][t]
        rec = recompute_task(vals_by_task[t], t, paper, thr)
        rec["seeds_at_or_below_exact_released_auroc"] = int(sum(vals_by_task[t][x] <= ref["released_auc"][t]
                                                                 for x in PRIMARY if x in vals_by_task[t]))
        recomputed[t] = rec
        if s is None:
            continue
        sp = s.get("primary", {}).get(t, {})
        ck.add(f"{t}: leaderboard threshold is the released file's AUROC (to the 4 decimals quoted)",
               isinstance(thr_summary, (int, float)) and round(ref["released_auc"][t], 4) == round(thr_summary, 4),
               f"summary {thr_summary}, released {ref['released_auc'][t]}")
        ck.add(f"{t}: summary values are the 20 primary AUROCs",
               close(sorted(sp.get("values", [])), sorted(vals_by_task[t].get(x) for x in PRIMARY if x in vals_by_task[t])), "")
        for f in ("n_seeds", "mean", "sd", "ci95", "paper_mean", "paper_sd", "outcome", "min", "max",
                  "seeds_at_or_below_leaderboard_file"):
            ck.add(f"{t}: summary {f}", f in rec and close(sp.get(f), rec[f]), f"summary {sp.get(f)}, recomputed {rec.get(f)}")
        ck.add(f"{t}: summary gap_points", "gap_points" in rec and close(sp.get("gap_points"), rec["gap_points"], 1e-10),
               f"summary {sp.get('gap_points')}, recomputed {rec.get('gap_points')}")
        extra = (s.get("extra") or {}).get(t, [])
        ck.add(f"{t}: seed 42 reported apart and equal to its done record",
               len(extra) == len(EXTRA) and all(e == state["done"].get(f"{t}__seed{x}.json") for e, x in zip(extra, EXTRA)), "")
    # identities on the recomputed numbers
    for t in TASKS:
        r = recomputed[t]
        if "ci95" in r:
            ck.add(f"{t}: interval centred on the mean", abs((r["ci95"][0] + r["ci95"][1]) / 2 - r["mean"]) <= EXACT, "")
            ck.add(f"{t}: min <= mean <= max", r["min"] <= r["mean"] <= r["max"], "")

    # run record
    rr = state["run_record"]
    if ck.add(f"run record results/extension-run-{run}.json present", rr is not None, ""):
        ck.add("run record: ran, exit code 0", rr.get("ran") is True and rr.get("exit_code") == 0, rr.get("exit_code"))
        missing = [o for o in rr.get("outputs", []) if not (PKG / o).exists()]
        ck.add("run record: every listed output exists", not missing, missing[:5])
        listed = set(rr.get("outputs", []))
        ck.add("run record: every done record's receipt is listed",
               all(r.get("receipt") in listed for r in state["done"].values()), "")
        ck.add("run record: 42 receipts", rr.get("receipts") == 42, rr.get("receipts"))
    return {"per_task": recomputed, "per_seed": per_seed}


def secondary(state, ref, recomputed):
    """Descriptive: one scale in AUROC points, and seed 42 against the released file."""
    out = {}
    draws = np.load(PKG / "results" / "extension" / "a1-main" / "draws-cluster-20261209-rel-f1.npy", allow_pickle=False)
    order = list(dict.fromkeys(c["issue"] for c in ref["rescoring"]["checks"]))
    i380 = order.index(380)
    points = np.array([[next(c["evaluator"] for c in ref["rescoring"]["checks"] if c["issue"] == iss and c["task"] == f"rel-f1/{t}")
                        for t in ("driver-dnf", "driver-top3")] for iss in order])
    centre_err = float(np.abs(np.nanmean(draws, axis=0) - points).max())
    swapped_err = float(np.abs(np.nanmean(draws, axis=0) - points[:, ::-1]).max())
    out["draw_axis_check"] = {"entry_order": "first appearance in rescoring.json", "columns": ["driver-dnf", "driver-top3"],
                              "max_abs_mean_minus_point": centre_err, "same_with_columns_swapped": swapped_err}
    for j, t in enumerate(("driver-dnf", "driver-top3")):
        col = draws[:, i380, j]
        r = recomputed["per_task"][t]
        out[t] = {"training_seed_sd_points": r.get("sd", float("nan")) * 100,
                  "paper_5run_sd_points": ref["paper"][t][1],
                  "released_file_test_entity_sd_points": float(np.nanstd(col, ddof=1)) * 100,
                  "single_class_resamples": int(np.isnan(col).sum())}
    for t in TASKS:
        key = (t, 42)
        if key not in state["csv"]:
            continue
        mine = pd.read_csv(io.BytesIO(state["csv"][key]))
        rel = ref["released_preds"][t]
        m = mine.merge(rel, on=["driverId", "date"], suffixes=("_seed42", "_released"))
        tc = target_col(t)
        diff = (m[f"{tc}_seed42"] - m[f"{tc}_released"]).abs()
        a42 = next(p["test_auroc"] for p in recomputed["per_seed"] if p["task"] == t and p["seed"] == 42)
        out[t]["seed42"] = {"test_auroc": a42, "released_file_auroc": ref["released_auc"][t],
                            "difference_points": (a42 - ref["released_auc"][t]) * 100 if a42 is not None else None,
                            "matched_rows": int(len(m)), "max_abs_prediction_difference": float(diff.max()),
                            "pearson_r": float(np.corrcoef(m[f"{tc}_seed42"], m[f"{tc}_released"])[0, 1]),
                            "identical_file": bool(diff.max() == 0)}
    return out, centre_err < swapped_err


# ---------------------------------------------------------------- corruptions

def edit_csv(raw, fn):
    lines = raw.decode().splitlines()
    return ("\n".join(fn(lines)) + "\n").encode()


def set_row_score(lines, i, val):
    head, rows = lines[0], lines[1:]
    parts = rows[i].split(",")
    parts[-1] = str(val)
    rows[i] = ",".join(parts)
    return [head] + rows


def shuffle_scores(lines):
    head, rows = lines[0], lines[1:]
    scores = [r.split(",")[-1] for r in rows]
    rng = np.random.default_rng(5)
    perm = rng.permutation(len(scores))
    return [head] + [",".join(r.split(",")[:-1] + [scores[p]]) for r, p in zip(rows, perm)]


def corruptions(state):
    """Planted corruptions; seeds are picked by position among the primary seeds present (0 to 19 in a full run)."""
    out = []
    have = {t: sorted(k[1] for k in state["csv"] if k[0] == t and k[1] in PRIMARY) for t in TASKS}
    pick = lambda t, i: have[t][i % len(have[t])]
    extra = {t: next((k[1] for k in state["csv"] if k[0] == t and k[1] in EXTRA), None) for t in TASKS}

    def c(name, fn):
        s = copy.deepcopy(state)
        fn(s)
        out.append((name, s))

    def csv_edit(t, seed, fn):
        return lambda s: s["csv"].__setitem__((t, seed), edit_csv(s["csv"][(t, seed)], fn))

    a, b = pick("driver-top3", 3), pick("driver-top3", 4)

    def swap_records(s):
        x, y = s["done"][f"driver-top3__seed{a}.json"], s["done"][f"driver-top3__seed{b}.json"]
        x["test_auroc_local_labels"], y["test_auroc_local_labels"] = y["test_auroc_local_labels"], x["test_auroc_local_labels"]
    c(f"reorder: exchange the recorded test AUROCs of seeds {a} and {b} (driver-top3)", swap_records)
    k = pick("driver-dnf", 5)
    c(f"reorder: shuffle the score column of one prediction CSV (driver-dnf seed {k})", csv_edit("driver-dnf", k, shuffle_scores))
    k = pick("driver-dnf", 0)
    name = f"driver-dnf__seed{k}.json"
    c(f"score change: one recorded test AUROC plus 0.0005 (driver-dnf seed {k})",
      lambda s: s["done"][name].__setitem__("test_auroc_local_labels", s["done"][name]["test_auroc_local_labels"] + 0.0005))
    k = pick("driver-top3", 2)
    c(f"score change: one prediction score set to 0.99 in a CSV (driver-top3 seed {k}, first row)",
      csv_edit("driver-top3", k, lambda l: set_row_score(l, 0, 0.99)))
    c("score change: summary mean plus 0.0001 (driver-top3)",
      lambda s: s["summary"]["primary"]["driver-top3"].__setitem__("mean", s["summary"]["primary"]["driver-top3"]["mean"] + 0.0001))

    def include_extra(s):
        p = s["summary"]["primary"]["driver-dnf"]
        v = p["values"] + [s["done"][f"driver-dnf__seed{extra['driver-dnf']}.json"]["test_auroc_local_labels"]]
        p.update(values=v, n_seeds=len(v), mean=float(np.mean(v)), sd=float(np.std(v, ddof=1)))
    if extra["driver-dnf"] is not None:
        c(f"membership change: seed {extra['driver-dnf']} counted among the primary seeds of driver-dnf in the summary", include_extra)
    k = pick("driver-dnf", 7)
    c(f"membership change: drop the done record of seed {k} (driver-dnf)", lambda s: s["done"].pop(f"driver-dnf__seed{k}.json"))
    k9 = pick("driver-top3", 9)
    c(f"membership change: drop one prediction row (driver-top3 seed {k9})", csv_edit("driver-top3", k9, lambda l: l[:-1]))
    k11 = pick("driver-dnf", 11)
    c(f"membership change: duplicate one prediction row (driver-dnf seed {k11})", csv_edit("driver-dnf", k11, lambda l: l + [l[1]]))

    def flip(task, from_v, to_v):
        def f(s):
            col = target_col(task)
            df = s["labels"][task]
            i = df.index[df[col] == from_v][0]
            df.loc[i, col] = to_v
        return f
    c("label flip: one positive test label set to 0 (driver-top3)", flip("driver-top3", 1, 0))
    c("label flip: one negative test label set to 1 (driver-dnf)", flip("driver-dnf", 0, 1))

    def early(lines):
        parts = lines[1].split(",")
        parts[1] = "2009-12-01"
        return [lines[0], ",".join(parts)] + lines[2:]
    k13 = pick("driver-top3", 13)
    c(f"split: one prediction row dated before the test cutoff (driver-top3 seed {k13})", csv_edit("driver-top3", k13, early))
    k15 = pick("driver-dnf", 15)
    c(f"hash: one byte appended to a prediction CSV (driver-dnf seed {k15})",
      lambda s: s["csv"].__setitem__(("driver-dnf", k15), s["csv"][("driver-dnf", k15)] + b" "))

    def flip_outcome(s):
        p = s["summary"]["primary"]["driver-dnf"]
        p["outcome"] = "below the paper" if p["outcome"] != "below the paper" else "consistent with the paper"
    c("outcome: summary outcome string changed (driver-dnf)", flip_outcome)
    k17 = pick("driver-top3", 17)
    c(f"receipt: return code set to 1 in one receipt (driver-top3 seed {k17})",
      lambda s: s["receipts"][("driver-top3", k17)].__setitem__("returncode", 1))
    return out


def main():
    args = sys.argv[1:]
    out_path = None
    if "--out" in args:
        i = args.index("--out")
        out_path = Path(args[i + 1])
        del args[i:i + 2]
    run = args[0] if args else "a2-main"
    out_path = out_path or PKG / "results" / "amendment-2-validation.json"
    if not out_path.is_absolute():
        out_path = PKG / out_path
    t0 = time.time()
    state = load_state(run)
    released_auc, released_preds, resc = released_380()
    lock = {}
    lock_raw = json.loads((PKG / "environment" / "inputs.lock.json").read_text())
    # labels are a list in the lock; their digests sit in a sibling map
    for k, v in lock_raw.items():
        if isinstance(v, dict):
            lock.update({kk: vv for kk, vv in v.items() if isinstance(vv, str) and len(vv) == 64})
    lock.update({k: v for k, v in lock_raw.items() if isinstance(v, str) and len(v) == 64})
    ref = {"paper": paper_constants(), "lock": lock, "released_auc": released_auc,
           "released_preds": released_preds, "rescoring": resc}
    ck = Checks()
    recomputed = validate(state, ref, ck)
    sec, axis_ok = secondary(state, ref, recomputed)
    ck.add("sealed draw axes: entry order and rel-f1 columns centre on the rescored points", axis_ok,
           sec["draw_axis_check"])
    tests = []
    for name, s in corruptions(state):
        c2 = Checks()
        try:
            validate(s, ref, c2)
            failing = [x["name"] for x in c2.items if not x["ok"]]
            rejected = not c2.passed
        except Exception as exc:  # a corruption that crashes the validator also counts as caught
            failing, rejected = [f"exception: {type(exc).__name__}: {exc}"], True
        tests.append({"name": name, "rejected": rejected, "failing_checks": failing[:6]})
    inputs = {}
    for rel in [f"{state['run_dir']}/progress.jsonl", f"results/extension-run-{run}.json", "AMENDMENT-2.md",
                "results/amendment-2-freeze.json", "environment/inputs.lock.json",
                "results/extension/a1-main/rescoring.json", "results/extension/a1-main/draws-cluster-20261209-rel-f1.npy"]:
        if (PKG / rel).exists():
            inputs[rel] = sha256(PKG / rel)
    if state["summary_name"]:
        inputs[f"{state['run_dir']}/{state['summary_name']}"] = sha256(PKG / state["run_dir"] / state["summary_name"])
    for r in state["done"].values():
        for k in ("csv", "receipt"):
            if r.get(k) and (PKG / r[k]).exists():
                inputs[r[k]] = sha256(PKG / r[k])
    for t in TASKS:
        inputs[str((LABELS / "tasks" / t / "test.parquet").relative_to(ROOT))] = sha256_bytes(state["label_bytes"][t])
    inputs[str(ZIP380.relative_to(ROOT))] = sha256(ZIP380)
    record = {
        "validator": "validate/validate_amendment2.py",
        "run": run,
        "inputs": inputs,
        "passed": ck.passed and all(t["rejected"] for t in tests),
        "checks": ck.items,
        "n_checks": len(ck.items),
        "n_failed": sum(not c["ok"] for c in ck.items),
        "corruption_tests": tests,
        "recomputed": {"primary_endpoint": {t: recomputed["per_task"][t] for t in TASKS},
                       "per_seed": recomputed["per_seed"], "secondary_descriptive": sec},
        "failed_attempts_kept": state["attempts"],
        "method_notes": [
            "AUROC: sklearn roc_auc_score on the prediction column after an inner merge on (driverId, date) with the local test table; no tie or weight options.",
            "Interval: mean plus or minus t(0.975, n-1) times SD/sqrt(n), t from scipy.stats, SD with ddof 1; outcome rule as AMENDMENT-2.md fixes it.",
            "Paper constants are parsed from AMENDMENT-2.md (Table 6, AUROC points); the released-file AUROCs come from the sealed rescoring.json.",
            "Secondary measures are descriptive: training-seed SD over 20 runs, the paper's 5-run SD, and the test-entity SD of the released file from the sealed primary Monte Carlo stream.",
        ],
        "seconds": round(time.time() - t0, 1),
    }
    with open(out_path, "x") as f:
        json.dump(record, f, indent=1, default=float)
    print(json.dumps({"passed": record["passed"], "n_checks": record["n_checks"], "n_failed": record["n_failed"],
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)} of {len(tests)}",
                      "failed": [c["name"] for c in ck.items if not c["ok"]][:20]}, indent=1))
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
