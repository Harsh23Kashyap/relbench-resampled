# BASELINE_FIDELITY

Written 2026-12-09 before the baseline ran. The Verdict section is appended after the run.

## Reported

- Leaderboard (repository leaderboard/leaderboard.json at commit 19d501374de5468567066bea08ec15320f8f07ae, sha256 in environment/inputs.lock.json), single default runs scored by the RelBench evaluator on the v1 test labels:
  - GNN (issue 380): rel-f1/driver-dnf 0.7260674376616405; rel-f1/driver-top3 0.6801120923913044; rel-trial/study-outcome 0.6693363844393593.
  - LightGBM (issue 390): rel-trial/study-outcome 0.6885450340827916; the driver-dnf and driver-top3 values are read from the same file by the runner.
- Paper (arXiv:2407.20060v1, Table 6, test AUROC, mean plus or minus std over 5 runs): RDL driver-dnf 72.62 plus or minus 0.27, driver-top3 75.54 plus or minus 0.63, study-outcome 68.60 plus or minus 1.01; LightGBM driver-dnf 68.56 plus or minus 3.89, driver-top3 73.92 plus or minus 5.75, study-outcome 70.09 plus or minus 1.41.

## Ours

- Development slice only: entries 380 (GNN) and 390 (LightGBM) on rel-f1/driver-dnf, rel-f1/driver-top3 and rel-trial/study-outcome. The other 10 tasks and 25 entries are not scored in this stage.
- Scoring path 1: relbench.submit.evaluate_task from the pinned relbench commit, with the dataset argument pointed at the locally downloaded manifests and test.parquet (Hugging Face stanford-star/relbench-v1 at 21d7284df2a9621c71f21bc4a1a30b7e8effb8dd), so nothing is fetched at scoring time. The CSV is read straight from the released zip.
- Scoring path 2: this package's weighted Mann-Whitney AUROC (src/s302/auc.py) with all weights 1, on the rows aligned by the evaluator's own key join.
- Setting differences from the paper: the leaderboard runs are one default-flag run each under the current labels (v3 of the package, with the driver-dnf filter issue 402 kept as-is), while the paper reports 5-run means. So the leaderboard numbers are the reproduction target and the paper numbers are a scale comparison only.

## Tolerance

- Against the leaderboard: absolute difference at most 1e-12 for both scoring paths (the computation is deterministic, so anything larger is a mismatch).
- Against the paper: the released single run within 3 of the paper's reported standard deviations of the paper's mean, per task and method. This is expected to fail for the GNN on driver-top3 (0.6801 against 75.54 plus or minus 0.63 was already visible in leaderboard.json during selection); a failure there is recorded, not tuned away.
- Direction check: on the point estimates, the GNN is above LightGBM on driver-dnf and below it on study-outcome, as in the paper.

## Verdict

The first attempt (stage of 2026-12-09, 14:10) did not run: the environment never got a heavy-queue slot. The paragraphs below record the run of 2026-12-09 after the environment was built (uv sync --frozen through prt heavy, log in results/uv-sync.log).

Run: `environment/.venv/bin/python scripts/run_baseline.py`, 12.6 s wall, exit 0. Output written once to results/baseline/baseline.json (label "released-output replay"), console copy in results/logs/baseline.log.

Against the leaderboard: PASS, 6 of 6 values within 1e-12 on both scoring paths.

| Entry | Task | Evaluator | This package's AUROC | Published |
|---|---|---|---|---|
| 380 GNN | rel-f1/driver-dnf | 0.7260674376616405 | 0.7260674376616406 | 0.7260674376616405 |
| 390 LightGBM | rel-f1/driver-dnf | 0.7254916312887328 | 0.7254916312887327 | 0.7254916312887328 |
| 380 GNN | rel-f1/driver-top3 | 0.6801120923913044 | 0.6801120923913043 | 0.6801120923913044 |
| 390 LightGBM | rel-f1/driver-top3 | 0.6492801525919732 | 0.6492801525919732 | 0.6492801525919732 |
| 380 GNN | rel-trial/study-outcome | 0.6693363844393593 | 0.6693363844393593 | 0.6693363844393593 |
| 390 LightGBM | rel-trial/study-outcome | 0.6885450340827916 | 0.6885450340827916 | 0.6885450340827916 |

The evaluator path matches the published values to the last printed digit; this package's AUROC differs by at most 1 unit in the 16th digit.

Against the paper (Table 6, 3 standard deviations of the 5-run mean): 5 of 6 PASS, 1 FAIL as predicted.

- GNN driver-dnf 72.61 against 72.62 plus or minus 0.27: 0.04 sd, PASS.
- GNN driver-top3 68.01 against 75.54 plus or minus 0.63: 12.0 sd, FAIL. Recorded, not tuned. The leaderboard run is one default-flag run on the current labels, so this gap is between the released run and the paper's table, not between this package and the released run.
- GNN study-outcome 66.93 against 68.60 plus or minus 1.01: 1.65 sd, PASS.
- LightGBM driver-dnf 72.55 against 68.56 plus or minus 3.89: 1.03 sd, PASS.
- LightGBM driver-top3 64.93 against 73.92 plus or minus 5.75: 1.56 sd, PASS.
- LightGBM study-outcome 68.85 against 70.09 plus or minus 1.41: 0.88 sd, PASS.

Direction check: PASS on the point estimates. GNN above LightGBM on driver-dnf (by 0.0006) and below it on study-outcome (by 0.0192), as in the paper. The development-slice bootstrap (results/dev/power_check.json) resolves neither difference at 95%, clustered or row-level.

Reproduction target met: the leaderboard values are reproduced exactly from the released prediction files, so the cohort bootstrap can run on the same files.
