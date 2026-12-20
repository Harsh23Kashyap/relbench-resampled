# PROTOCOL

## Status at registration

UNRUN; locally frozen. Registered 2026-12-09 before any bootstrap of the evaluation cohort. Before the seal only the development slice in results/exposure-ledger.md was computed: the baseline re-score of entries 380 and 390 on three tasks (6 of 6 exact, BASELINE_FIDELITY.md) and the discriminating-power check (results/dev/power_check.json). The seal (results/freeze.json) covers this file, the runner, the library, the tests and the lockfiles.

## Question

When is a RelBench leaderboard gap reliable enough to act on? Concretely: in the published classification-board order, how many adjacent gaps are larger than the noise from which test entities happen to fall in the test window?

## Hypothesis

With test entities resampled as clusters, paired across entries, at most 13 of the 26 adjacent gaps in the published board order have a 95% interval for the difference in mean AUROC that excludes zero. Mechanism: repeated rows per entity and small test windows (rel-f1, rel-event user-repeat, rel-trial) make per-task AUROC noisy, and the equal-weight mean over 12 tasks inherits that noise. Predicted pattern: unresolved gaps concentrate among ranks 2 to 13, where published gaps are smallest, and the row-level bootstrap resolves more gaps than the clustered one.

## Data

- Test labels: Hugging Face stanford-star/relbench-v1 at revision 21d7284df2a9621c71f21bc4a1a30b7e8effb8dd, the 12 classification tasks of relbench.submit.LEADERBOARD_TASKS["classification"] (dataset and task manifests plus test.parquet; sha256 of each in environment/inputs.lock.json).
- Predictions: the classification zip linked from each submission issue, for every leaderboard entry in leaderboard/leaderboard.json (relbench commit 19d501374de5468567066bea08ec15320f8f07ae) with all 12 classification tasks. sha256 of each zip and issue page in environment/inputs.lock.json.
- Evaluator: relbench.submit.evaluate_task and relbench.submit._build_pred_array from the same commit, installed from that commit by environment/uv.lock.

## Evaluation cohort

- Rule fixed now: every entry with cov 1.0 on the classification board and a released zip. At registration that is 27 entries (issues 4, Random, links no predictions and is out). All test rows of all 12 tasks.
- An entry is dropped before the bootstrap if any of its 12 re-scored AUROCs differs from leaderboard.json by more than 1e-12 on either scoring path; the board order is then formed from the remaining entries, and the drop is reported.
- Development slice used before the seal: entries 380 (GNN) and 390 (LightGBM) on rel-f1/driver-dnf, rel-f1/driver-top3 and rel-trial/study-outcome (results/exposure-ledger.md). These three tasks stay in the cohort; a secondary count excludes every gap involving the two development entries.

## Methods

- Point estimate per entry and task: unweighted AUROC on the evaluator-aligned rows; must equal the published value.
- Resampling unit: the entity. For each database and each resample, entities of each entity table are drawn with replacement (multinomial over the union of that table's test entities across the database's tasks). The draw is shared by every task on that database and by every entry, so every comparison is paired and two tasks on one database move together. Databases are drawn independently. Each row's weight is its entity's multiplicity; AUROC is the weighted Mann-Whitney statistic with ties counted one half.
- Board mean per resample: the mean of the 12 per-task AUROCs, as on the leaderboard.
- Resamples: 10,000 at seed 20261209 (primary), plus 5 further seeds (20261210 to 20261214) at 2,000 each for Monte Carlo stability: 6 bootstrap seeds in all, one more than the paper's 5 training runs. Training seeds cannot be varied: the predictions are released single runs.
- Runner: scripts/run_extension.py, library src/s302/ (auc.py, boot.py, assemble.py, analysis.py, data.py). Work is split into one job per database, mode and seed (49 jobs). Each job's random stream depends only on (seed, database, mode), so the split does not change any draw.
- Single-class resamples: a resample in which some task has one label class gives that task's AUROC as NaN. Each interval is taken over the finite resamples of its comparison, the number used is stored as n_used, and the NaN count per task is reported.

## Control

The row-level paired bootstrap on the same entries, tasks, seed and resample count, which treats every test row as independent. It is the strongest equally informed alternative a reader could compute from the same files, and it isolates the effect of clustering.

## Primary endpoint

The number of the 26 adjacent gaps in the published board order (published mean, highest first, ties broken by lower issue number) whose two-sided 95% percentile interval, over the 10,000 primary clustered resamples, for (upper entry's board mean minus lower entry's board mean) excludes zero strictly. Numerical target and reading: 20 or more resolved means the order is reliable as published (hypothesis rejected); 13 or fewer means the board should be read in tiers (hypothesis supported); 14 to 19 means partly ordered.

## Analysis plan

- Independent unit: the entity within its entity table and database; databases independent of each other.
- Clustering: as in Methods. Rows of one entity across timestamps, and across tasks of one database, share a weight.
- Minimum detectable effect: from the development slice, the clustered standard deviation of the three-task share of the board-mean difference between GNN and LightGBM sets a lower bound on the board-level standard deviation (results/dev/power_check.json); a gap smaller than 2.8 times the board-level standard deviation has under 80% power at a two-sided 0.05 level. Sample size is fixed by the released test sets; nothing is added.
- Discriminating-power result (before the seal): the lower bound is 0.0117 board-mean AUROC (clustered) against 0.0029 (row-level), so the 80% MDE for the GNN and LightGBM pair is at least 0.0326. That pair's published board gap is 0.0977, three times the bound, so the design can show the paper's headline ordering. Of the 26 published adjacent gaps, 3 exceed 0.0326 and 5 exceed 0.0163. The bound is specific to that pair of dissimilar models: entries built on one another (the reldfs versions, the RT variants, the two Temp-RDL poolings) have correlated predictions and a smaller paired variance, so the count is not fixed by this bound, and the bands stay as registered.
- Calibration (before the seal): synthetic predictors with a shared and an own entity effect on the driver-dnf labels and its 42 drivers, 300 replicates, 1,000 inner resamples. Null pairs: the clustered interval excluded zero in 14 of 300 (4.7%), the row-level interval in 152 of 300 (50.7%). Planted gaps of 0.041 and 0.084 AUROC: clustered power 13.3% and 27.3%. This is why the clustered bootstrap is primary and the row-level one is only the control; a row-level count is expected to overstate how many gaps are real.
- Discordant-pair floor: not applicable to AUROC differences in the binary sense. The analogous floor: a task resample with a single label class gives no AUROC; if any resample of any task has a single class the runner records it, and the affected resamples are reported rather than dropped silently.
- Equivalence margin for a tie: a gap counts as a practical tie when its whole 95% interval lies inside plus or minus 0.005 board-mean AUROC (half of one AUROC point, the rounding the paper's tables use). Reported as a secondary count; it does not change the primary.
- Method: percentile intervals; two-sided bootstrap p-values (twice the smaller tail share of resampled differences at or beyond zero) for the Holm count.
- Inconclusive: the primary is a count and is always defined. The reading is inconclusive only if the 5 stability seeds put the count on both sides of a band boundary (13/14 or 19/20); then the primary seed is reported with that caveat and no band is claimed.

## Secondary measures

1. Per-task adjacent gaps: in each task's published order, the 26 adjacent pairs per task (312 in total); count resolved, clustered and row-level.
2. The paper's claim with the released reference runs: GNN (380) minus LightGBM (390) on each of the 12 tasks, interval and resolved flag, including rel-trial/study-outcome, where the paper reports LightGBM ahead.
3. Row-level control count for the 26 board gaps (the Control).
4. Holm-adjusted count of the 26 board gaps.
5. 95% rank intervals per entry and the share of resamples in which each entry ranks first.
6. Monte Carlo stability: the primary count at each of the 5 extra seeds.
7. Practical-tie count (interval inside plus or minus 0.005).
8. The primary count with gaps involving the development entries (380, 390) excluded.

## Costs

numpy on CPU, no model inference. Per-call timings on synthetic arrays of the published row counts (FEASIBILITY.md): about 0.45 s per resample over 27 entries on rel-amazon and 0.29 s on rel-stack, about 7.5 CPU hours in all. With 7 worker processes and the longest job (rel-amazon row-level) at about 80 minutes, the expected wall time is about 1.5 hours idle and up to about 3 hours under shared load; peak memory under 4 GB. The development-slice power check took 226.9 s. It runs detached through prt heavy with PRT_HEAVY_GB=4: `cd ../../toolkit && PRT_HEAVY_GB=4 python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_extension.py main`.

## Rerun tolerance

The clean rerun (scripts/run_extension.py rerun-1 in a fresh environment built from environment/uv.lock) uses the same seeds, so every field of endpoints.json except timings must match exactly; float fields to 1e-12. Any difference is a non-match, reported and never retried into agreement.

## Failure handling

- Seal missing or mismatched: the runner exits 3 and writes nothing.
- Re-scoring mismatch for an entry: the entry is excluded as in Evaluation cohort, and the mismatch is a reported finding.
- A crash mid-run: the run directory is kept with its progress log; a fix goes in AMENDMENT-1.md and runs into a new directory name.
- A changed input hash (zip, manifest, test.parquet or leaderboard.json, checked against environment/inputs.lock.json before any scoring): the runner writes input-check.json with the mismatches and exits 4; nothing is substituted.

## Validation scope

A separate validator (validate/, written by a different agent) recomputes from the stored draws and rescoring.json, without importing src/s302: the primary count, the row-level count, the GNN against LightGBM intervals, and the unweighted AUROC of at least two entries on two tasks with sklearn. It runs corruption tests (swap two entries' draws, shift one task's draws by 0.01) that must change the recomputed values. It does not re-download inputs.

## Unrun

At registration everything after the development slice: the cohort re-scoring, the 10,000-resample clustered and row-level bootstraps, the stability seeds, the validator and the clean rerun. Not planned at all: retraining any model, the regression and recommendation boards, and an analytic (clustered DeLong) variance as a cross-check.
