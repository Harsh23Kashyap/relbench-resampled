"""Descriptive read-out of the AMENDMENT-2 retrain on one scale (AUROC times 100), for FINDINGS.md and claims.json.

Reads only results/extension/a2-main/summary.json, results/amendment-2-validation.json and
results/rerun-a2.json. No training, no resampling, no test. Writes results/findings-derived-a2.json.
"""
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def main():
    summary = load("results/extension/a2-main/summary.json")
    val = load("results/amendment-2-validation.json")
    rerun = load("results/rerun-a2.json")
    sec = val["recomputed"]["secondary_descriptive"]
    out = {"source": ["results/extension/a2-main/summary.json", "results/amendment-2-validation.json",
                      "results/rerun-a2.json"], "scale": "AUROC times 100", "tasks": {}}
    for task, p in summary["primary"].items():
        s = sec[task]
        seed42 = next(r for r in summary["extra"][task] if r["seed"] == 42)
        released = s["seed42"]["released_file_auroc"] * 100
        mean, sd = p["mean"] * 100, p["sd"] * 100
        out["tasks"][task] = {
            "n_seeds": p["n_seeds"],
            "mean_points": mean,
            "ci95_points": [p["ci95"][0] * 100, p["ci95"][1] * 100],
            "sd_points": sd,
            "min_points": p["min"] * 100,
            "max_points": p["max"] * 100,
            "paper_mean_points": p["paper_mean"] * 100,
            "paper_sd_points": p["paper_sd"] * 100,
            "seed_mean_minus_paper_points": mean - p["paper_mean"] * 100,
            "outcome": p["outcome"],
            "released_file_points": released,
            "seed_mean_minus_released_points": mean - released,
            "released_distance_in_seed_sds": (mean - released) / sd,
            "seeds_at_or_below_released": p["seeds_at_or_below_leaderboard_file"],
            "training_sd_over_paper_sd": sd / (p["paper_sd"] * 100),
            "released_test_entity_sd_points": s["released_file_test_entity_sd_points"],
            "test_entity_sd_over_training_sd": s["released_file_test_entity_sd_points"] / sd,
            "seed42_points": seed42["test_auroc_local_labels"] * 100,
            "seed42_minus_released_points": s["seed42"]["difference_points"],
            "seed42_prediction_pearson_r": s["seed42"]["pearson_r"],
            "seed42_identical_file": s["seed42"]["identical_file"],
        }
    out["validation"] = {"passed": val["passed"], "n_checks": val["n_checks"], "n_failed": val["n_failed"],
                         "corruptions": len(val["corruption_tests"]),
                         "corruptions_rejected": sum(1 for c in val["corruption_tests"] if c["rejected"])}
    out["rerun"] = {"matched": rerun["matched"], "n_differences": rerun["n_differences"],
                    "seeds": rerun["seeds"], "tasks": rerun["tasks"], "rows": len(rerun["rows"]),
                    "rows_csv_identical": sum(1 for r in rerun["rows"] if r["csv_byte_identical"])}
    with open(os.path.join(PKG, "results", "findings-derived-a2.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
