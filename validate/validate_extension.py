"""Second implementation of the amended extension run (results/extension/a1-main).

Written from PROTOCOL.md, AMENDMENT-1.md, the RelBench metric definition (unweighted ROC AUC per task,
equal-weight mean over the 12 classification tasks) and the raw files only. It imports nothing from
src/ or scripts/. It recomputes:
  * every input hash against environment/inputs.lock.json and leaderboard.json against its lock;
  * the 324 point AUROCs (27 entries x 12 tasks) with sklearn from the prediction zips and test.parquet,
    after its own key alignment, against leaderboard.json and rescoring.json;
  * test membership (key bijection, no duplicates) and the test split (every row at or after the
    dataset's test_timestamp);
  * the primary endpoint and every reported count and interval from the stored draws;
  * identities (published mean equals the mean of 12 task values, gap point estimates equal
    published differences, databases drawn independently, draws centred on the point values);
  * a separate clustered and row-level bootstrap on the three small databases with its own random
    stream, compared with the stored draws by standard deviation;
and runs planted corruptions that must each make the validation fail.

Usage: validate_extension.py [run_name] [--out results/<name>-validation.json]
"""
import hashlib
import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

PKG = Path(__file__).resolve().parents[1]
ROOT = PKG.parents[1]
CACHE = ROOT / "cache"
LABELS = CACHE / "datasets" / "relbench-v1-eval"
SUBS = CACHE / "datasets" / "relbench-submissions"
LEADERBOARD = CACHE / "src" / "stanford-star__relbench" / "leaderboard" / "leaderboard.json"
LOCK = PKG / "environment" / "inputs.lock.json"

TASKS = ["rel-amazon/user-churn", "rel-amazon/item-churn", "rel-avito/user-visits", "rel-avito/user-clicks",
         "rel-event/user-repeat", "rel-event/user-ignore", "rel-f1/driver-dnf", "rel-f1/driver-top3",
         "rel-hm/user-churn", "rel-stack/user-engagement", "rel-stack/user-badge", "rel-trial/study-outcome"]
SEED, B_MAIN = 20261209, 10_000
STABILITY = [20261210, 20261211, 20261212, 20261213, 20261214]
B_STAB = 2_000
EXACT = 1e-12
TIE = 0.005
DEV = (380, 390)
SMALL_DBS = ["rel-event", "rel-f1", "rel-trial"]
SECOND_B = 2_000
SECOND_SEED = 777_001


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest_field(text, key):
    m = re.search(rf"^{key}:\s*'?([^'\n]+)'?\s*$", text, re.M)
    return m.group(1).strip() if m else None


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail=""):
        self.items.append({"name": name, "ok": bool(ok), "detail": detail})
        return bool(ok)

    @property
    def passed(self):
        return all(c["ok"] for c in self.items)

    def failed(self):
        return [c["name"] for c in self.items if not c["ok"]]


# ---------------------------------------------------------------- raw inputs

def load_inputs():
    lock = json.loads(LOCK.read_text())
    board = json.loads(LEADERBOARD.read_text())
    entries = []
    for e in board:
        cls = e.get("boards", {}).get("binary_classification")
        if not cls or cls.get("cov") != 1.0:
            continue
        cands = lock["submissions"].get(str(e["issue"]), {}).get("candidates", [])
        if not cands:
            continue
        entries.append({"issue": e["issue"], "name": e["name"], "zip": SUBS / cands[0]["file"],
                        "zip_sha": cands[0]["sha256"], "published": dict(cls["results"]), "published_mean": cls["mean"]})
    entries.sort(key=lambda x: x["issue"])
    tasks = {}
    for t in TASKS:
        db, name = t.split("/")
        tm = (LABELS / db / "tasks" / name / "manifest.yaml").read_text()
        dm = (LABELS / db / "manifest.yaml").read_text()
        gt = pd.read_parquet(LABELS / db / "tasks" / name / "test.parquet")
        tasks[t] = {"db": db, "entity": manifest_field(tm, "entity_col"), "time": manifest_field(tm, "time_col"),
                    "target": manifest_field(tm, "target_col"), "entity_table": manifest_field(tm, "entity_table"),
                    "num_eval_timestamps": int(manifest_field(tm, "num_eval_timestamps") or 0),
                    "test_timestamp": manifest_field(dm, "test_timestamp"), "gt": gt}
    return {"lock": lock, "board": board, "entries": entries, "tasks": tasks, "preds": LazyPreds(entries)}


class LazyPreds(dict):
    """Prediction tables read from the zips on first use; only the three small databases stay in memory."""

    def __init__(self, entries):
        super().__init__()
        self.zips = {e["issue"]: e["zip"] for e in entries}

    def __missing__(self, key):
        issue, t = key
        with zipfile.ZipFile(self.zips[issue]) as z:
            fn = t.replace("/", "__") + ".csv"
            hit = [n for n in z.namelist() if n.endswith(fn)]
            df = pd.read_csv(io.BytesIO(z.read(hit[0]))) if len(hit) == 1 else None
        if t.split("/")[0] in SMALL_DBS:
            self[key] = df
        return df

    def copy_with(self, key, value):
        new = LazyPreds([])
        new.zips = self.zips
        new.update(self)
        new[key] = value
        return new


def aligned_scores(task, pred):
    """Return (y, s, problems): labels and scores in test.parquet order, joined on (entity, time)."""
    gt, ent, tcol, tgt = task["gt"], task["entity"], task["time"], task["target"]
    problems = []
    if pred is None:
        return None, None, ["prediction file missing"]
    for c in (ent, tcol, tgt):
        if c not in pred.columns:
            problems.append(f"column {c} missing")
    if problems:
        return None, None, problems
    p = pred[[ent, tcol, tgt]].copy()
    p[tcol] = pd.to_datetime(p[tcol])
    p[ent] = p[ent].astype(gt[ent].dtype)
    g = gt[[ent, tcol, tgt]].copy()
    g[tcol] = pd.to_datetime(g[tcol])
    if p.duplicated([ent, tcol]).any():
        problems.append(f"{int(p.duplicated([ent, tcol]).sum())} duplicate prediction keys")
    if g.duplicated([ent, tcol]).any():
        problems.append(f"{int(g.duplicated([ent, tcol]).sum())} duplicate test keys")
    m = g.merge(p.rename(columns={tgt: "__s"}), on=[ent, tcol], how="outer", indicator=True)
    if (m["_merge"] != "both").any():
        problems.append(f"key sets differ: {int((m['_merge'] == 'left_only').sum())} test rows unpredicted, "
                        f"{int((m['_merge'] == 'right_only').sum())} extra predictions")
        return None, None, problems
    m = g.reset_index().merge(p.rename(columns={tgt: "__s"}), on=[ent, tcol], how="left").sort_values("index")
    s = m["__s"].to_numpy(float)
    if not np.isfinite(s).all() or s.min() < 0 or s.max() > 1:
        problems.append("scores outside [0, 1] or not finite")
    return m[tgt].to_numpy(int), s, problems


def check_inputs(inp, ck, hashes=True):
    lock = inp["lock"]
    if hashes:
        bad = [k for k, v in lock["labels"].items() if sha256(LABELS / k) != v]
        ck.add("label file hashes (manifests and test.parquet) match inputs.lock.json", not bad,
               f"{len(lock['labels']) - len(bad)} of {len(lock['labels'])} match; mismatched: {bad}")
        badz = [e["issue"] for e in inp["entries"] if sha256(e["zip"]) != e["zip_sha"]]
        ck.add("prediction zip hashes match inputs.lock.json", not badz,
               f"{len(inp['entries']) - len(badz)} of {len(inp['entries'])} match; mismatched: {badz}")
        badh = [k for k, v in lock["submissions"].items() if sha256(SUBS / "issues" / f"{k}.html") != v["issue_html_sha256"]]
        ck.add("issue page hashes match inputs.lock.json", not badh,
               f"{len(lock['submissions']) - len(badh)} of {len(lock['submissions'])} match; mismatched: {badh}")
        ck.add("leaderboard.json hash matches inputs.lock.json", sha256(LEADERBOARD) == lock["leaderboard_json_sha256"], "")
    n_full = sum(1 for e in inp["board"] if e.get("boards", {}).get("binary_classification", {}).get("cov") == 1.0)
    no_zip = [e["issue"] for e in inp["board"] if e.get("boards", {}).get("binary_classification", {}).get("cov") == 1.0
              and not lock["submissions"].get(str(e["issue"]), {}).get("candidates")]
    ck.add("cohort: entries with cov 1.0 and a released zip", len(inp["entries"]) == 27,
           f"{n_full} entries with cov 1.0 on the classification board; {len(no_zip)} without predictions ({no_zip}); "
           f"{len(inp['entries'])} in the cohort")
    mean_bad = [e["issue"] for e in inp["entries"]
                if abs(np.mean([e["published"][t] for t in TASKS]) - e["published_mean"]) > EXACT]
    ck.add("identity: published board mean equals the mean of the 12 task values", not mean_bad, f"violations: {mean_bad}")


def check_tasks_raw(inp, ck, tasks=TASKS, issues=None, rescoring=None):
    """sklearn AUROC from raw files, membership and split. Returns the aligned arrays."""
    aligned, worst, mism, member, split = {}, 0.0, [], [], []
    issues = issues or [e["issue"] for e in inp["entries"]]
    by_issue = {e["issue"]: e for e in inp["entries"]}
    resc = {(c["issue"], c["task"]): c for c in (rescoring or {}).get("checks", [])}
    for t in tasks:
        task = inp["tasks"][t]
        ts = pd.to_datetime(task["gt"][task["time"]])
        if ts.min() < pd.Timestamp(task["test_timestamp"]):
            split.append(f"{t}: earliest test row {ts.min().date()} before test_timestamp {task['test_timestamp']}")
        if task["num_eval_timestamps"] and ts.nunique() > task["num_eval_timestamps"]:
            split.append(f"{t}: {ts.nunique()} timestamps exceed num_eval_timestamps {task['num_eval_timestamps']}")
        for i in issues:
            y, s, probs = aligned_scores(task, inp["preds"][(i, t)])
            if probs:
                member.append(f"{i} {t}: {'; '.join(probs)}")
                continue
            auc = roc_auc_score(y, s)
            if task["db"] in SMALL_DBS:
                aligned[(i, t)] = (y, s)
            d = abs(auc - by_issue[i]["published"][t])
            worst = max(worst, d)
            if d > EXACT:
                mism.append(f"{i} {t}: sklearn {auc!r} vs published {by_issue[i]['published'][t]!r}")
            if rescoring is not None:
                c = resc.get((i, t))
                if c is None or abs(c["evaluator"] - auc) > EXACT or abs(c["ours"] - auc) > EXACT:
                    mism.append(f"{i} {t}: rescoring.json disagrees with sklearn")
    n = len(tasks) * len(issues)
    ck.add("membership: every test row predicted once, no extra keys, scores in [0, 1]", not member,
           f"{n - len(member)} of {n} entry-task files pass; problems: {member[:5]}")
    ck.add("split: every test row at or after the dataset test_timestamp", not split, f"problems: {split}")
    ck.add("sklearn AUROC from raw files equals published (and rescoring.json) within 1e-12", not mism,
           f"{n - len(mism)} of {n} match; largest absolute difference {worst:.3g}; problems: {mism[:5]}")
    return aligned


# ---------------------------------------------------------------- endpoints from draws

def pct(d):
    lo, hi = np.percentile(d, [2.5, 97.5])
    return float(lo), float(hi)


def p_boot(d):
    return float(min(1.0, 2 * min(np.mean(d <= 0), np.mean(d >= 0))))


def holm(ps, alpha=0.05):
    order = np.argsort(ps, kind="stable")
    out, m, stop = [False] * len(ps), len(ps), False
    for k, i in enumerate(order):
        if not stop and ps[i] <= alpha / (m - k):
            out[i] = True
        else:
            stop = True
    return out


def summarize(d, point):
    d = d[np.isfinite(d)]
    lo, hi = pct(d)
    return {"diff": float(point), "lo": lo, "hi": hi, "sd": float(np.std(d, ddof=1)), "resolved": bool(lo > 0 or hi < 0),
            "p_boot": p_boot(d), "n_used": int(d.size)}


def load_draws(run_dir, key, dbs):
    return np.concatenate([np.load(run_dir / f"draws-{key}-{db}.npy", allow_pickle=False) for db in dbs], axis=2)


def recompute(draws, entries, task_names):
    """All endpoints from draws dict {'cluster-<seed>': (B, E, T) array}."""
    issues = [e["issue"] for e in entries]
    E = len(entries)
    point = np.array([[e["published"][t] for t in task_names] for e in entries])
    pub_mean = [e["published_mean"] for e in entries]
    order = sorted(range(E), key=lambda i: (-pub_mean[i], issues[i]))

    def board(arr):
        bm = arr.mean(axis=2)
        pm = point.mean(axis=1)
        gaps = [dict(summarize(bm[:, u] - bm[:, l], pm[u] - pm[l]), upper_issue=issues[u], lower_issue=issues[l])
                for u, l in zip(order[:-1], order[1:])]
        for g, h in zip(gaps, holm([g["p_boot"] for g in gaps])):
            g["holm_resolved"] = h
        return gaps

    def tasks(arr):
        out = []
        for t, name in enumerate(task_names):
            o = sorted(range(E), key=lambda i: (-point[i, t], issues[i]))
            for u, l in zip(o[:-1], o[1:]):
                out.append(dict(summarize(arr[:, u, t] - arr[:, l, t], point[u, t] - point[l, t]), task=name,
                                upper_issue=issues[u], lower_issue=issues[l]))
        return out

    main = draws[f"cluster-{SEED}"]
    gaps, gaps_row = board(main), board(draws[f"row-{SEED}"])
    tg, tg_row = tasks(main), tasks(draws[f"row-{SEED}"])
    count = sum(g["resolved"] for g in gaps)
    band = "order reliable: hypothesis rejected" if count >= 20 else ("tiers: hypothesis supported" if count <= 13 else "partly ordered")
    ig, il = issues.index(DEV[0]), issues.index(DEV[1])
    bm = main.mean(axis=2)
    ranks = (-bm).argsort(axis=1).argsort(axis=1) + 1
    rank_iv = [{"issue": issues[i], "rank_lo": float(np.percentile(ranks[:, i], 2.5)),
                "rank_hi": float(np.percentile(ranks[:, i], 97.5)), "p_rank1": float(np.mean(ranks[:, i] == 1))} for i in range(E)]
    nondev = [g for g in gaps if g["upper_issue"] not in DEV and g["lower_issue"] not in DEV]
    return {
        "primary": {"resolved_adjacent_gaps": count, "of": len(gaps), "band": band},
        "board_order_issues": [issues[i] for i in order],
        "board_gaps": gaps,
        "board_gaps_row_resolved": sum(g["resolved"] for g in gaps_row),
        "holm_resolved": sum(g["holm_resolved"] for g in gaps),
        "practical_ties": sum(1 for g in gaps if g["lo"] > -TIE and g["hi"] < TIE),
        "resolved_excluding_dev_entries": sum(g["resolved"] for g in nondev),
        "gaps_excluding_dev_entries": len(nondev),
        "single_class_resamples_primary": {n: int(np.isnan(main[:, :, t]).any(axis=1).sum()) for t, n in enumerate(task_names)},
        "task_gaps_resolved": sum(g["resolved"] for g in tg), "task_gaps_total": len(tg),
        "task_gaps_row_resolved": sum(g["resolved"] for g in tg_row),
        "task_gaps": tg,
        "stability_resolved_counts": {str(s): sum(g["resolved"] for g in board(draws[f"cluster-{s}"])) for s in STABILITY},
        "gnn_vs_lightgbm": [dict(summarize(main[:, ig, t] - main[:, il, t], point[ig, t] - point[il, t]), task=n)
                            for t, n in enumerate(task_names)],
        "rank_intervals": rank_iv,
    }


def close(a, b, tol=EXACT):
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= tol
    return a == b


def compare_lists(mine, theirs, fields, keys=("upper_issue", "lower_issue")):
    bad = []
    if len(mine) != len(theirs):
        return [f"length {len(mine)} vs {len(theirs)}"]
    for k, (m, t) in enumerate(zip(mine, theirs)):
        for key in keys:
            if key in m and m[key] != t.get(key):
                bad.append(f"item {k} {key}: {m[key]} vs {t.get(key)}")
        for f in fields:
            if not close(m[f], t.get(f)):
                bad.append(f"item {k} {f}: {m[f]!r} vs {t.get(f)!r}")
    return bad


def check_endpoints(rec, ep, ck):
    """Compare recomputed endpoints with endpoints.json, field by field."""
    ok = True
    ok &= ck.add("primary endpoint (resolved adjacent board gaps, clustered)", rec["primary"] == ep["primary"],
                 f"recomputed {rec['primary']}; stored {ep['primary']}")
    ok &= ck.add("board order", rec["board_order_issues"] == ep["board_order_issues"], "")
    gf = ["diff", "lo", "hi", "sd", "resolved", "p_boot", "n_used", "holm_resolved"]
    bad = compare_lists(rec["board_gaps"], ep["board_gaps"], gf)
    ok &= ck.add("26 board gaps: diff, lo, hi, sd, p, n_used, resolved, Holm within 1e-12", not bad, f"problems: {bad[:5]}")
    for k in ["board_gaps_row_resolved", "holm_resolved", "practical_ties", "resolved_excluding_dev_entries",
              "gaps_excluding_dev_entries", "task_gaps_resolved", "task_gaps_total", "task_gaps_row_resolved",
              "stability_resolved_counts", "single_class_resamples_primary"]:
        ok &= ck.add(f"count: {k}", rec[k] == ep[k], f"recomputed {rec[k]}; stored {ep[k]}")
    bad = compare_lists(rec["task_gaps"], ep["task_gaps"], ["diff", "lo", "hi", "sd", "resolved", "p_boot", "n_used"],
                        keys=("upper_issue", "lower_issue", "task"))
    ok &= ck.add("312 per-task gaps within 1e-12", not bad, f"problems: {bad[:5]}")
    bad = compare_lists(rec["gnn_vs_lightgbm"], ep["gnn_vs_lightgbm"], ["diff", "lo", "hi", "sd", "resolved", "p_boot", "n_used"], keys=("task",))
    ok &= ck.add("GNN (380) minus LightGBM (390) on 12 tasks within 1e-12", not bad, f"problems: {bad[:5]}")
    bad = compare_lists(rec["rank_intervals"], ep["rank_intervals"], ["rank_lo", "rank_hi", "p_rank1"], keys=("issue",))
    ok &= ck.add("rank intervals and share ranked first for 27 entries", not bad, f"problems: {bad[:5]}")
    return ok


def check_identities(draws, entries, task_names, dbs, ck):
    point = np.array([[e["published"][t] for t in task_names] for e in entries])
    shapes = {k: v.shape for k, v in draws.items()}
    want = {f"cluster-{SEED}": (B_MAIN, 27, 12), f"row-{SEED}": (B_MAIN, 27, 12), **{f"cluster-{s}": (B_STAB, 27, 12) for s in STABILITY}}
    ck.add("draw arrays: 7 keys with the protocol's resample counts, 27 entries, 12 tasks", shapes == want, f"{shapes}")
    fin = all(np.isfinite(v).all() and v.min() >= 0 and v.max() <= 1 for v in draws.values())
    ck.add("draws finite and inside [0, 1]", fin, "")
    main = draws[f"cluster-{SEED}"]
    z = np.abs(main.mean(axis=0) - point) / np.maximum(main.std(axis=0, ddof=1), 1e-12)
    ck.add("draws centred on the point AUROC (|mean - point| under 4 bootstrap sd for all 324 cells)", float(z.max()) < 4,
           f"largest z {z.max():.2f}; median z {np.median(z):.2f}")
    # databases are drawn independently: board-mean contributions of different databases are uncorrelated
    cols = {db: [i for i, t in enumerate(task_names) if t.startswith(db + "/")] for db in dbs}
    contrib = {db: main[:, :, c].mean(axis=2) for db, c in cols.items()}
    worst, same = 0.0, []
    for a in dbs:
        for b in dbs:
            if a < b:
                live = [i for i in range(27) if contrib[a][:, i].std() > 0 and contrib[b][:, i].std() > 0]
                r = np.array([np.corrcoef(contrib[a][:, i], contrib[b][:, i])[0, 1] for i in live])
                worst = max(worst, float(np.abs(r).max()))
    for db, c in cols.items():
        if len(c) == 2:
            live = [i for i in range(27) if main[:, i, c[0]].std() > 0 and main[:, i, c[1]].std() > 0]
            same.append(round(float(np.median([np.corrcoef(main[:, i, c[0]], main[:, i, c[1]])[0, 1] for i in live])), 3))
    # 27 entries x 21 database pairs: sd of r is about 0.01 under independence, so 0.05 is 5 sd
    ck.add("databases resampled independently (|r| under 0.05 across 21 database pairs x 27 entries)", worst < 0.05,
           f"largest |r| {worst:.4f}; median within-database task correlation (shared entity draw) by database: {same}")
    # identity: a predictor with one constant score has weighted AUROC exactly 0.5 in every resample
    const = [(i, t) for i in range(27) for t in range(12) if main[:, i, t].std() == 0]
    off = [(entries[i]["issue"], task_names[t]) for i, t in const
           if not all(np.all(draws[k][:, i, t] == 0.5) for k in draws)]
    ck.add("identity: constant-score cells give AUROC 0.5 in every resample of every stream", bool(const) and not off,
           f"{len(const)} constant cells (for example entry {entries[const[0][0]]['issue']}); violations {off}" if const else "none found")


# ---------------------------------------------------------------- separate bootstrap on small databases

def auc_prep(y, s):
    """Tie groups of the scores in ascending order, and the label of each row."""
    _, grp = np.unique(s, return_inverse=True)
    return grp, (y == 1).astype(float), int(grp.max()) + 1


def weighted_auc(prep, w):
    """Weighted Mann-Whitney AUROC, ties counted one half (the protocol's definition)."""
    grp, pos1, g = prep
    pos = np.bincount(grp, w * pos1, minlength=g)
    neg = np.bincount(grp, w * (1 - pos1), minlength=g)
    below = np.cumsum(neg) - neg
    wp, wn = pos.sum(), neg.sum()
    if wp == 0 or wn == 0:
        return np.nan
    return float((pos * (below + 0.5 * neg)).sum() / (wp * wn))


def second_bootstrap(inp, aligned, run_dir, ck):
    rng = np.random.default_rng(SECOND_SEED)
    issues = [e["issue"] for e in inp["entries"]]
    out, ratios_c, ratios_r, paired = {}, [], [], []
    zero_both = zero_one = 0
    stored_c = {db: np.load(run_dir / f"draws-cluster-{SEED}-{db}.npy", allow_pickle=False) for db in SMALL_DBS}
    stored_r = {db: np.load(run_dir / f"draws-row-{SEED}-{db}.npy", allow_pickle=False) for db in SMALL_DBS}
    for db in SMALL_DBS:
        tnames = [t for t in TASKS if t.startswith(db + "/")]
        ent = inp["tasks"][tnames[0]]["entity"]
        keys = pd.Index(sorted(set().union(*[set(inp["tasks"][t]["gt"][ent]) for t in tnames])))
        idx = {t: keys.get_indexer(inp["tasks"][t]["gt"][ent]) for t in tnames}
        preps = {(iss, t): auc_prep(*aligned[(iss, t)]) for iss in issues for t in tnames}
        sims_c = np.zeros((SECOND_B, 27, len(tnames)))
        sims_r = np.zeros((SECOND_B, 27, len(tnames)))
        for b in range(SECOND_B):
            mult = rng.multinomial(len(keys), np.full(len(keys), 1 / len(keys))).astype(float)
            for j, t in enumerate(tnames):
                w_c = mult[idx[t]]
                n = len(idx[t])
                w_r = rng.multinomial(n, np.full(n, 1 / n)).astype(float)
                for i, iss in enumerate(issues):
                    sims_c[b, i, j] = weighted_auc(preps[(iss, t)], w_c)
                    sims_r[b, i, j] = weighted_auc(preps[(iss, t)], w_r)
        for j, t in enumerate(tnames):
            col = j  # tnames follow TASKS order, which task_order_in_files confirmed for every database file
            sd_c = np.nanstd(sims_c[:, :, j], axis=0, ddof=1)
            sd_r = np.nanstd(sims_r[:, :, j], axis=0, ddof=1)
            st_c = stored_c[db][:, :, col].std(axis=0, ddof=1)
            st_r = stored_r[db][:, :, col].std(axis=0, ddof=1)
            live = st_c > 0
            zero_both += int(((st_c == 0) & (sd_c == 0)).sum())
            zero_one += int(((st_c == 0) != (sd_c == 0)).sum())
            ratios_c += (sd_c[live] / st_c[live]).tolist()
            ratios_r += (sd_r[live] / st_r[live]).tolist()
            ig, il = issues.index(DEV[0]), issues.index(DEV[1])
            d2 = sims_c[:, ig, j] - sims_c[:, il, j]
            d1 = stored_c[db][:, ig, col] - stored_c[db][:, il, col]
            unpaired = float(np.sqrt(stored_c[db][:, ig, col].var(ddof=1) + stored_c[db][:, il, col].var(ddof=1)))
            paired.append(float(np.std(d2, ddof=1) / np.std(d1, ddof=1)))
            out[t] = {"entities": len(keys), "rows": len(idx[t]), "gnn_minus_lgbm_sd_if_unpaired": unpaired,
                      "gnn_minus_lgbm_sd_second": float(np.std(d2, ddof=1)), "gnn_minus_lgbm_sd_stored": float(np.std(d1, ddof=1)),
                      "gnn_minus_lgbm_interval_second": list(pct(d2)), "gnn_minus_lgbm_interval_stored": list(pct(d1)),
                      "median_sd_ratio_cluster": float(np.median(sd_c[live] / st_c[live])),
                      "median_sd_ratio_row": float(np.median(sd_r[live] / st_r[live]))}
    rc, rr = np.array(ratios_c), np.array(ratios_r)
    # with 2,000 resamples the sd of an sd estimate is about 1.6%; 0.85 to 1.15 is about 9 of those
    ck.add("second clustered bootstrap (own code, own stream) matches stored clustered draws by sd on rel-event, rel-f1, rel-trial",
           bool((rc > 0.85).all() and (rc < 1.15).all()) and zero_one == 0,
           f"sd ratio over {rc.size} non-constant entry-task cells: median {np.median(rc):.3f}, range {rc.min():.3f} to "
           f"{rc.max():.3f}; {zero_both} constant cells have sd 0 in both, {zero_one} disagree")
    pr = np.array(paired)
    ck.add("pairing: sd of the GNN minus LightGBM difference matches the second bootstrap (paired draws) on 5 small tasks",
           bool((pr > 0.85).all() and (pr < 1.15).all()), f"ratios {np.round(pr, 3).tolist()}; unpaired sd for comparison in second_bootstrap_small_databases")
    ck.add("second row-level bootstrap matches stored row-level draws by sd on the same databases",
           bool((rr > 0.85).all() and (rr < 1.15).all()),
           f"sd ratio over {rr.size} cells: median {np.median(rr):.3f}, range {rr.min():.3f} to {rr.max():.3f}")
    return out


def task_order_in_files(run_dir, entries, dbs, ck):
    """Recover each database file's task order from the draws themselves (stored mean closest to point)."""
    names = []
    for db in dbs:
        tn = [t for t in TASKS if t.startswith(db + "/")]
        a = np.load(run_dir / f"draws-cluster-{SEED}-{db}.npy", allow_pickle=False)
        if len(tn) == 1:
            names += tn
            continue
        m = a.mean(axis=0)
        pt = np.array([[e["published"][t] for t in tn] for e in entries])
        keep = np.abs(m - pt).sum() <= np.abs(m - pt[:, ::-1]).sum()
        names += tn if keep else tn[::-1]
    return names


# ---------------------------------------------------------------- corruption tests

def corruption_tests(draws, entries, task_names, ep, inp, aligned_ok):
    tests = []

    def run_endpoints(dr, en=entries):
        c = Checks()
        check_endpoints(recompute(dr, en, task_names), ep, c)
        return c

    def record(name, c, what):
        tests.append({"name": name, "rejected": not c.passed, "failed_checks": c.failed()[:6], "what": what})

    k = f"cluster-{SEED}"
    d = dict(draws)
    a = draws[k].copy()
    a[:, [0, 6]] = a[:, [6, 0]]
    d[k] = a
    record("reorder: swap the draws of entries 380 and 393 (primary clustered stream)", run_endpoints(d),
           "entry axis positions 0 and 6 exchanged")

    d = dict(draws)
    a = draws[k].copy()
    t = task_names.index("rel-amazon/user-churn")
    a[:, 6, t] += 0.01
    d[k] = a
    record("score change: add 0.01 to one entry's draws on one task (393, rel-amazon/user-churn)", run_endpoints(d),
           "one entry, one task, all 10,000 resamples")

    d = dict(draws)
    a = draws[k].copy()
    a[:, :, task_names.index("rel-amazon/item-churn")] += 0.01
    d[k] = a
    c = run_endpoints(d)
    check_identities(d, entries, task_names, sorted({x.split("/")[0] for x in TASKS}), c)
    record("score change: add 0.01 to every entry's draws on one task (rel-amazon/item-churn), protocol wording", c,
           "a common shift leaves every paired difference unchanged, so only the centring check can catch it; on a "
           "high-variance task such as rel-f1/driver-dnf (bootstrap sd near 0.03) a 0.01 common shift would pass")

    en = [dict(e) for e in entries]
    en[25] = dict(en[25], published_mean=en[25]["published_mean"] + 0.02)
    record("membership change: move one entry in the board order (443 published mean + 0.02)", run_endpoints(draws, en),
           "changes which pairs are adjacent")

    d = dict(draws)
    d[k] = np.delete(draws[k], 26, axis=1)
    en = entries[:26]
    try:
        c = run_endpoints(d, en)
    except Exception as exc:  # a shape failure counts as rejection only if it is the check firing
        c = Checks()
        c.add("recompute raised", False, repr(exc))
    record("membership change: drop entry 444 from the cohort", c, "26 entries, 25 gaps")

    # raw-file corruptions on the small rel-f1 task
    t = "rel-f1/driver-dnf"
    inp2 = dict(inp)
    inp2["tasks"] = dict(inp["tasks"])
    gt = inp["tasks"][t]["gt"].copy()
    tgt = inp["tasks"][t]["target"]
    first_pos = int(np.flatnonzero(gt[tgt].to_numpy() == 1)[0])
    gt.loc[gt.index[first_pos], tgt] = 0
    inp2["tasks"][t] = dict(inp["tasks"][t], gt=gt)
    c = Checks()
    check_tasks_raw(inp2, c, tasks=[t], issues=[380, 390])
    record("label flip: one positive test label set to 0 (rel-f1/driver-dnf)", c, "sklearn AUROC must leave the published value")

    inp3 = dict(inp)
    inp3["preds"] = inp["preds"].copy_with((380, t), inp["preds"][(380, t)].copy().iloc[1:])
    c = Checks()
    check_tasks_raw(inp3, c, tasks=[t], issues=[380])
    record("membership change: drop one prediction row (380, rel-f1/driver-dnf)", c, "key bijection must fail")

    inp4 = dict(inp)
    p = inp["preds"][(390, t)].copy()
    col = inp["tasks"][t]["target"]
    v = p[col].to_numpy().copy()
    lab = p[[inp["tasks"][t]["entity"], inp["tasks"][t]["time"]]].astype(str).agg("|".join, axis=1)
    g = inp["tasks"][t]["gt"]
    glab = dict(zip(g[inp["tasks"][t]["entity"]].astype(str) + "|" + pd.to_datetime(g[inp["tasks"][t]["time"]]).dt.strftime("%Y-%m-%d"), g[col]))
    y = np.array([glab.get(k, -1) for k in lab])
    ipos = int(np.flatnonzero(y == 1)[0])
    ineg = int(next(j for j in np.flatnonzero(y == 0) if v[j] != v[ipos]))
    v[[ipos, ineg]] = v[[ineg, ipos]]
    p[col] = v
    inp4["preds"] = inp["preds"].copy_with((390, t), p)
    c = Checks()
    check_tasks_raw(inp4, c, tasks=[t], issues=[390])
    record("reorder: exchange the scores of a positive and a negative prediction row (390, rel-f1/driver-dnf)", c,
           "keys kept, two different scores swapped")

    c = Checks()
    e = inp["entries"][0]
    raw = e["zip"].read_bytes() + b"\0"
    c.add("zip hash", hashlib.sha256(raw).hexdigest() == e["zip_sha"], "one byte appended in memory")
    record("hash: one byte appended to the 380 zip (in memory)", c, "")

    # invariance control (must be accepted): shuffle prediction rows, keys stay with their scores
    inp5 = dict(inp)
    inp5["preds"] = inp["preds"].copy_with((380, t), inp["preds"][(380, t)].sample(frac=1.0, random_state=1))
    c = Checks()
    check_tasks_raw(inp5, c, tasks=[t], issues=[380])
    control = {"name": "control: shuffle the row order of one prediction file (keys move with scores)",
               "accepted": c.passed, "expected": "accepted"}
    return tests, control


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    run = args[0] if args else "a1-main"
    out = PKG / "results" / (sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "amendment-1-validation.json")
    if out.exists():
        print(f"{out} exists; a validation record is never overwritten", file=sys.stderr)
        return 2
    t0 = time.time()
    run_dir = PKG / "results" / "extension" / run
    ep = json.loads((run_dir / "endpoints.json").read_text())
    rescoring = json.loads((run_dir / "rescoring.json").read_text())
    input_check = json.loads((run_dir / "input-check.json").read_text())
    ck = Checks()
    inp = load_inputs()
    check_inputs(inp, ck)
    ck.add("run input-check.json: 27 entries, no mismatches", input_check == {"entries": 27, "mismatches": []}, f"{input_check}")
    ck.add("rescoring.json: 324 checks, no excluded entries", len(rescoring["checks"]) == 324 and rescoring["excluded_issues"] == [],
           f"{len(rescoring['checks'])} checks; excluded {rescoring['excluded_issues']}")
    aligned = check_tasks_raw(inp, ck, rescoring=rescoring)
    dbs = sorted({t.split("/")[0] for t in TASKS})
    task_names = task_order_in_files(run_dir, inp["entries"], dbs, ck)
    ck.add("task order recovered from the draws equals endpoints.json tasks", task_names == ep["tasks"],
           f"recovered {task_names}")
    keys = [f"cluster-{SEED}", f"row-{SEED}"] + [f"cluster-{s}" for s in STABILITY]
    draws = {k: load_draws(run_dir, k, dbs) for k in keys}
    check_identities(draws, inp["entries"], task_names, dbs, ck)
    rec = recompute(draws, inp["entries"], task_names)
    check_endpoints(rec, ep, ck)
    gap_points = [abs(g["diff"] - (g2["diff"])) for g, g2 in zip(rec["board_gaps"], ep["board_gaps"])]
    ck.add("identity: 26 gap point estimates equal published mean differences", max(gap_points) <= EXACT, f"largest {max(gap_points):.3g}")
    ck.add("count reconciliation: 26 gaps = 27 - 1; 312 task gaps = 12 x 26; 22 gaps exclude entries 380 and 390",
           rec["primary"]["of"] == 26 and rec["task_gaps_total"] == 312 and rec["gaps_excluding_dev_entries"] == 22, "")
    second = second_bootstrap(inp, aligned, run_dir, ck)
    tests, control = corruption_tests(draws, inp["entries"], task_names, ep, inp, True)
    ck.add("invariance control: shuffled prediction rows accepted", control["accepted"], "")
    inputs = {str(p.relative_to(PKG)): sha256(p) for p in sorted(run_dir.glob("*")) if p.suffix in (".json", ".npy")}
    inputs["environment/inputs.lock.json"] = sha256(LOCK)
    inputs["PROTOCOL.md"] = sha256(PKG / "PROTOCOL.md")
    inputs["AMENDMENT-1.md"] = sha256(PKG / "AMENDMENT-1.md")
    record = {
        "validator": "validate/validate_extension.py",
        "run": f"results/extension/{run}",
        "inputs": inputs,
        "passed": ck.passed and all(t["rejected"] for t in tests),
        "checks": ck.items,
        "corruption_tests": tests,
        "invariance_control": control,
        "recomputed": {
            "primary_endpoint": rec["primary"]["resolved_adjacent_gaps"], "of": rec["primary"]["of"], "band": rec["primary"]["band"],
            "row_level_resolved": rec["board_gaps_row_resolved"], "holm_resolved": rec["holm_resolved"],
            "practical_ties": rec["practical_ties"], "resolved_excluding_dev_entries": rec["resolved_excluding_dev_entries"],
            "task_gaps_resolved": rec["task_gaps_resolved"], "task_gaps_row_resolved": rec["task_gaps_row_resolved"],
            "task_gaps_total": rec["task_gaps_total"], "stability_resolved_counts": rec["stability_resolved_counts"],
            "gnn_vs_lightgbm": [{k: g[k] for k in ("task", "diff", "lo", "hi", "resolved")} for g in rec["gnn_vs_lightgbm"]],
            "point_aurocs_checked_with_sklearn": len(aligned),
        },
        "second_bootstrap_small_databases": {"resamples": SECOND_B, "stream": SECOND_SEED, "tasks": second},
        "method_notes": [
            "percentile intervals use numpy's default linear interpolation at 2.5 and 97.5 over finite resamples",
            "p_boot is twice the smaller share of resampled differences at or beyond zero, capped at 1; Holm step-down at 0.05",
            "sd uses ddof 1; ranks are 1 for the highest board mean in each resample",
            "the second bootstrap uses its own random stream, so it is compared by sd, not draw by draw",
        ],
        "seconds": round(time.time() - t0, 1),
    }
    with open(out, "x") as f:
        json.dump(record, f, indent=1, default=float)
    print(json.dumps({"passed": record["passed"], "failed_checks": ck.failed(),
                      "corruption_rejected": [t["rejected"] for t in tests], "recomputed": record["recomputed"]["primary_endpoint"],
                      "seconds": record["seconds"]}, indent=1))
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
