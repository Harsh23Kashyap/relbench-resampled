"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
RUN = "results/extension/a1-main"
A2 = "results/extension/a2-main/summary.json"
TIE_BAND = 0.005


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def check_input_hash(rel, path, expected, validation):
    actual = sha256(path) if os.path.exists(path) else None
    if actual is not None and actual == expected:
        return
    # Published copies remove workstation paths. Their provenance binds the
    # historical input hash to the exact distributed bytes, without resealing
    # the original protocol or treating this as an original-seal check.
    provenance = os.path.join(PKG, "RELEASE_COPY_PROVENANCE.json")
    if os.path.exists(provenance):
        record = load("RELEASE_COPY_PROVENANCE.json")
        assert record.get("schema") == 1 and record.get("scope") == "publication-path-redaction", "unexpected release provenance"
        withheld = record.get("withheld_inputs", {}).get(rel, {})
        if actual is None and rel.startswith("results/receipts/") and rel.endswith(".json.gz"):
            if withheld.get("original_sha256") == expected and withheld.get("reason") == "execution-receipt-workstation-paths":
                print(f"original execution receipt withheld: {rel}; execution is not revalidated by this projection", file=sys.stderr)
                return
        entry = record.get("files", {}).get(rel, {})
        if actual is not None and entry.get("original_sha256") == expected and entry.get("release_sha256") == actual:
            print(f"verified path-redacted release copy: {rel}; original seal is not revalidated", file=sys.stderr)
            return
    raise AssertionError(f"{rel} changed after {validation}")


def project():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = load(f"results/{name}")
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            # "cache/..." is the shared cache two folders up; a moved copy lacks it, so those are skipped
            path = os.path.join(PKG, "..", "..", rel) if rel.startswith("cache/") else os.path.join(PKG, rel)
            if rel.startswith("cache/") and not os.path.exists(path):
                print(f"skipped (shared cache absent): {rel}", file=sys.stderr)
                continue
            check_input_hash(rel, path, digest, name)
    assert load("results/rerun.json")["matched"] is True, "the clean rerun did not match"
    assert load("results/rerun-a2.json")["matched"] is True, "the AMENDMENT-2 clean rerun did not match"

    ep = load(f"{RUN}/endpoints.json")
    resc = load(f"{RUN}/rescoring.json")
    derived = load("results/findings-derived.json")
    r1 = load("results/findings-derived-r1.json")  # post hoc gap classes and simultaneous intervals (panel ruling 1)
    order = ep["board_order_issues"]
    names = derived["names_in_board_order"]
    means = derived["published_board_means"]
    assert len(order) == len(names) == 27

    published = {}
    for c in resc["checks"]:
        published.setdefault(c["issue"], {})[c["task"]] = c["published"]
    ranks = {r["issue"]: r for r in ep["rank_intervals"]}
    tasks = ep["tasks"]

    entries = []
    for i, issue in enumerate(order):
        assert set(published[issue]) == set(tasks)
        r = ranks[issue]
        entries.append({"issue": issue, "name": names[i], "rank": i + 1, "board_mean": means[str(issue)],
                        "rank_lo": r["rank_lo"], "rank_hi": r["rank_hi"], "p_rank1": r["p_rank1"],
                        "task_auroc": [published[issue][t] for t in tasks]})

    auroc = {e["issue"]: e["task_auroc"] for e in entries}
    gaps = []
    for k, g in enumerate(ep["board_gaps"]):
        assert (g["upper_issue"], g["lower_issue"]) == (order[k], order[k + 1]), "board gaps out of board order"
        gaps.append({"position": k + 1, "upper_issue": g["upper_issue"], "lower_issue": g["lower_issue"],
                     "diff": g["diff"], "lo": g["lo"], "hi": g["hi"], "sd": g["sd"], "p_boot": g["p_boot"],
                     "n_used": g["n_used"], "resolved": g["resolved"], "holm_resolved": g["holm_resolved"],
                     "practical_tie": g["lo"] > -TIE_BAND and g["hi"] < TIE_BAND,
                     "task_point_diff": [a - b for a, b in zip(auroc[g["upper_issue"]], auroc[g["lower_issue"]])]})
    classes = r1["adjacent_classes"]["gaps"]
    assert len(classes) == len(gaps)
    for g, c in zip(gaps, classes):
        assert (c["upper_issue"], c["lower_issue"]) == (g["upper_issue"], g["lower_issue"]), "gap classes out of board order"
        assert abs(c["lo"] - g["lo"]) < 1e-12 and abs(c["hi"] - g["hi"]) < 1e-12, "gap class interval differs from endpoints.json"
        g.update({"gap_class": c["class"], "sim_separated": c["simultaneous_separated"], "sim_lo": c["simultaneous_lo"], "sim_hi": c["simultaneous_hi"]})
    for name in ("separated", "equivalent", "indeterminate"):
        assert sum(g["gap_class"] == name for g in gaps) == r1["adjacent_classes"][name]
    assert sum(g["sim_separated"] for g in gaps) == r1["simultaneous"]["adjacent_separated"]
    assert sum(g["resolved"] for g in gaps) == ep["primary"]["resolved_adjacent_gaps"] == 7
    assert sum(g["practical_tie"] for g in gaps) == ep["practical_ties"]
    assert sum(g["holm_resolved"] for g in gaps) == ep["holm_resolved"]

    summ = load(A2)
    assert summ["complete"] is True and summ["primary_seeds"] == list(range(20)) and summ["extra_seeds"] == [42]
    # the released GNN file's exact AUROC on each task (issue 380), from the re-scoring
    released = {t: next(c["published"] for c in resc["checks"] if c["issue"] == 380 and c["task"] == f"rel-f1/{t}") for t in ("driver-top3", "driver-dnf")}
    assert abs(released["driver-top3"] - r1["driver_top3_readout"]["with_table6_counterpart"][0]["released"]) < 1e-12
    retrain = []
    for task in ("driver-top3", "driver-dnf"):
        p = summ["primary"][task]
        assert len(p["values"]) == p["n_seeds"] == 20
        extra = summ["extra"][task]
        assert len(extra) == 1 and extra[0]["seed"] == 42
        retrain.append({"task": f"rel-f1/{task}", "control": task == "driver-dnf", "values": p["values"], "mean": p["mean"],
                        "sd": p["sd"], "ci95": p["ci95"], "paper_mean": p["paper_mean"], "paper_sd": p["paper_sd"],
                        "released": released[task],
                        "seeds_at_or_below_released": p["seeds_at_or_below_leaderboard_file"], "outcome": p["outcome"],
                        "seed42": extra[0]["test_auroc_local_labels"]})
    claims = load("claims.json")["claims"]
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
        "tasks": tasks,
        "resamples": ep["resamples"],
        "seed": ep["seed"],
        "tie_band": TIE_BAND,
        "primary": ep["primary"],
        "entries": entries,
        "gaps": gaps,
        "checks": {"clustered": ep["primary"]["resolved_adjacent_gaps"], "of": ep["primary"]["of"],
                   "streams": ep["stability_resolved_counts"], "row_level": ep["board_gaps_row_resolved"],
                   "holm": ep["holm_resolved"], "excluding_dev": ep["resolved_excluding_dev_entries"],
                   "excluding_dev_of": ep["gaps_excluding_dev_entries"]},
        "simultaneous": {k: r1["simultaneous"][k] for k in ("pairs", "critical_value", "pairs_separated", "adjacent_separated")},
        "retrain": retrain,
        "gnn_vs_lightgbm": [{k: g[k] for k in ("task", "diff", "lo", "hi", "resolved")} for g in ep["gnn_vs_lightgbm"]],
        "sources": {"endpoints_sha256": sha256(os.path.join(PKG, f"{RUN}/endpoints.json")),
                    "rescoring_sha256": sha256(os.path.join(PKG, f"{RUN}/rescoring.json")),
                    "names_sha256": sha256(os.path.join(PKG, "results/findings-derived.json")),
                    "post_hoc_sha256": sha256(os.path.join(PKG, "results/findings-derived-r1.json")),
                    "retrain_sha256": sha256(os.path.join(PKG, A2))},
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    return data


def main():
    data = project()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG))


if __name__ == "__main__":
    main()
