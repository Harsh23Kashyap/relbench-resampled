"""Check a gap record saved from the site against the package's own results files.

Usage, from the package folder: python3 website/tools/check_export.py <record.json>
Every value is re-read from results/ (not from the site's data.json): the gap from endpoints.json, the
names and board means from findings-derived.json, the task AUROCs from rescoring.json, the rank
intervals from endpoints.json, the gap class and simultaneous interval from findings-derived-r1.json. Exit 0 when the record agrees, 1 otherwise.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
RUN = os.path.join(PKG, "results", "extension", "a1-main")
TIE_BAND = 0.005


def load(path):
    with open(path) as f:
        return json.load(f)


def main(path):
    rec = load(path)
    ep = load(os.path.join(RUN, "endpoints.json"))
    resc = load(os.path.join(RUN, "rescoring.json"))
    derived = load(os.path.join(PKG, "results", "findings-derived.json"))
    claims = {c["id"] for c in load(os.path.join(PKG, "claims.json"))["claims"]}
    problems = []

    def same(label, got, want):
        if isinstance(want, float):
            ok = isinstance(got, (int, float)) and abs(got - want) <= 1e-12
        else:
            ok = got == want
        if not ok:
            problems.append(f"{label}: record has {got!r}, results have {want!r}")

    for key in ("schema", "package_version", "data_sha256", "claim_ids", "exported_at", "gap", "upper", "lower", "tasks"):
        if key not in rec:
            problems.append(f"missing field {key}")
    if problems:
        return problems
    same("schema", rec["schema"], 1)
    projected = load(os.path.join(PKG, "website", "public", "data.json"))
    projected_body = {k: v for k, v in projected.items() if k != "data_sha256"}
    projected_hash = hashlib.sha256(json.dumps(projected_body, sort_keys=True).encode()).hexdigest()
    same("projected data identity", projected["data_sha256"], projected_hash)
    same("package version", rec["package_version"], projected["package_version"])
    same("data identity", rec["data_sha256"], projected_hash)
    same("record kind", rec.get("kind"), "relbench neighbour gap")
    for key in ("resamples", "seed", "tie_band"):
        same(key, rec.get(key), projected[key])
    required_claims = {"C3", "C4", "C5", "C7", "C9", "C11", "C22"}
    if not isinstance(rec["claim_ids"], list) or len(rec["claim_ids"]) != len(required_claims) or set(rec["claim_ids"]) != required_claims:
        problems.append("gap record must carry its seven distinct evidence claims")
    unknown = [c for c in rec["claim_ids"] if c not in claims]
    if unknown:
        problems.append(f"claim ids not in claims.json: {unknown}")

    order = ep["board_order_issues"]
    pos = rec["gap"]["position"]
    if not isinstance(pos, int) or not 1 <= pos <= len(ep["board_gaps"]):
        return problems + [f"gap position {pos!r} is not 1 to {len(ep['board_gaps'])}"]
    g = ep["board_gaps"][pos - 1]
    same("upper issue", rec["upper"]["issue"], order[pos - 1])
    same("lower issue", rec["lower"]["issue"], order[pos])
    same("upper issue in gap", g["upper_issue"], order[pos - 1])
    for k in ("diff", "lo", "hi", "resolved", "holm_resolved", "n_used"):
        same(f"gap {k}", rec["gap"][k], g[k])
    same("practical tie", rec["gap"]["practical_tie"], g["lo"] > -TIE_BAND and g["hi"] < TIE_BAND)
    same("resolved rule", rec["gap"]["resolved"], rec["gap"]["lo"] > 0 or rec["gap"]["hi"] < 0)
    # the post hoc gap class and simultaneous interval, from findings-derived-r1.json
    cls = load(os.path.join(PKG, "results", "findings-derived-r1.json"))["adjacent_classes"]["gaps"][pos - 1]
    same("class upper issue", cls["upper_issue"], order[pos - 1])
    for k, want in (("gap_class", cls["class"]), ("sim_separated", cls["simultaneous_separated"]),
                    ("sim_lo", cls["simultaneous_lo"]), ("sim_hi", cls["simultaneous_hi"])):
        if k not in rec["gap"]:
            problems.append(f"missing gap field {k}")
        else:
            same(f"gap {k}", rec["gap"][k], want)

    ranks = {r["issue"]: r for r in ep["rank_intervals"]}
    published = {}
    for c in resc["checks"]:
        published.setdefault(c["issue"], {})[c["task"]] = c["published"]
    for side, idx in (("upper", pos - 1), ("lower", pos)):
        e, issue = rec[side], order[idx]
        same(f"{side} name", e["name"], derived["names_in_board_order"][idx])
        same(f"{side} rank", e["rank"], idx + 1)
        same(f"{side} board mean", e["board_mean"], derived["published_board_means"][str(issue)])
        same(f"{side} rank_lo", e["rank_lo"], ranks[issue]["rank_lo"])
        same(f"{side} rank_hi", e["rank_hi"], ranks[issue]["rank_hi"])
    same("task count", len(rec["tasks"]), len(ep["tasks"]))
    for row, task in zip(rec["tasks"], ep["tasks"]):
        same("task name", row["task"], task)
        same(f"{task} upper AUROC", row["upper_auroc"], published[order[pos - 1]][task])
        same(f"{task} lower AUROC", row["lower_auroc"], published[order[pos]][task])

    dist = os.path.join(PKG, "website", "dist", "data.json")
    if os.path.exists(dist):
        same("data_sha256 against the built data.json", rec["data_sha256"], load(dist)["data_sha256"])
    return problems


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: check_export.py <record.json>")
    found = main(sys.argv[1])
    for p in found:
        print("FAIL", p)
    digest = hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest()[:12]
    print("export check", "FAIL" if found else "PASS", f"(record sha256 {digest})")
    sys.exit(1 if found else 0)
