"""Descriptive numbers for FINDINGS.md, computed from the a1-main outputs. Not part of the sealed analysis."""
import json
import os
import sys

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = os.path.join(PKG, "results", "extension", "a1-main")
LEADERBOARD = os.path.join(PKG, "..", "..", "cache", "src", "stanford-star__relbench", "leaderboard", "leaderboard.json")


def main():
    ep = json.load(open(os.path.join(RUN, "endpoints.json")))
    lb = {e["issue"]: e for e in json.load(open(LEADERBOARD))}
    order = ep["board_order_issues"]
    gaps = ep["board_gaps"]
    resolved = [g["resolved"] for g in gaps]

    blocks, size = [], 1
    for r in resolved:
        if r:
            blocks.append(size)
            size = 1
        else:
            size += 1
    blocks.append(size)

    ranks_2_to_23 = gaps[1:22]
    ranks_2_to_13 = gaps[1:12]
    ties = [g for g in gaps if g["lo"] > -0.005 and g["hi"] < 0.005]

    issues_sorted = sorted(order)
    tasks = ep["tasks"]
    f1_tasks = [t for t in tasks if t.startswith("rel-f1/")]
    gnn = issues_sorted.index(380)
    sd = {}
    for mode, name in (("cluster", "draws-cluster-20261209-rel-f1.npy"), ("row", "draws-row-20261209-rel-f1.npy")):
        a = np.load(os.path.join(RUN, name), allow_pickle=False)
        k = f1_tasks.index("rel-f1/driver-dnf")
        sd[mode] = float(np.nanstd(a[:, gnn, k], ddof=1))

    means = {}
    for i in order:
        r = lb[i]["boards"]["binary_classification"]["results"]
        means[str(i)] = sum(r.values()) / len(r)

    out = {
        "label": "authored diagnostic",
        "source": "results/extension/a1-main/endpoints.json and draw files; leaderboard.json at relbench commit 19d50137",
        "names_in_board_order": [lb[i]["name"] for i in order],
        "published_board_means": means,
        "gaps_ranks_2_to_23": {"resolved": sum(g["resolved"] for g in ranks_2_to_23), "of": len(ranks_2_to_23)},
        "gaps_ranks_2_to_13": {"resolved": sum(g["resolved"] for g in ranks_2_to_13), "of": len(ranks_2_to_13)},
        "gaps_outside_ranks_2_to_13": {
            "resolved": sum(resolved) - sum(g["resolved"] for g in ranks_2_to_13),
            "of": len(gaps) - len(ranks_2_to_13),
        },
        "blocks_between_resolved_gaps": blocks,
        "largest_block": max(blocks),
        "practical_tie_gaps": [{"upper_issue": g["upper_issue"], "lower_issue": g["lower_issue"]} for g in ties],
        "resolved_gap_positions": [i + 1 for i, r in enumerate(resolved) if r],
        "gnn_driver_dnf_auroc_sd": {
            "cluster": sd["cluster"],
            "row": sd["row"],
            "paper_seed_sd_rdl": 0.0027,
            "cluster_over_paper_seed_sd": sd["cluster"] / 0.0027,
        },
    }
    val = json.load(open(os.path.join(PKG, "results", "amendment-1-validation.json")))
    corr = val["corruption_tests"]
    out["validation"] = {
        "corruptions_rejected": sum(1 for c in corr if c.get("rejected")),
        "corruptions_total": len(corr),
        "passed": val["passed"],
    }
    gl = ep["gnn_vs_lightgbm"]
    out["gnn_vs_lightgbm_resolved"] = {"resolved": sum(g["resolved"] for g in gl), "of": len(gl)}
    path = os.path.join(PKG, "results", "findings-derived.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("names_in_board_order", "published_board_means")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
