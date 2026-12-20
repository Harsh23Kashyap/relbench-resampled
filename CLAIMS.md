# CLAIMS

Every sentence and number intended for the site or the email. Each display value is re-read from its JSON pointer by validate/check_claims.py; constants (the interval level, protocol bands, the paper's Table 6 numbers, rank positions) carry their source in claims.json.

## C1

The released prediction files reproduce all 324 published classification AUROCs (27 entries by 12 tasks), with a largest difference of 0.

- Label: released-output replay
- Evidence: results/amendment-1-validation.json#/checks/10/detail, results/amendment-1-validation.json#/checks/4/detail, results/extension/a1-main/endpoints.json#/tasks
- Display values: 324, 27, 12, 0

## C2

The released GNN scores 0.7260674376616405 on rel-f1/driver-dnf and the released LightGBM 0.6885450340827916 on rel-trial/study-outcome, both identical to the published values.

- Label: released-output replay
- Evidence: results/baseline/baseline.json#/checks/0/evaluator, results/baseline/baseline.json#/checks/5/evaluator
- Display values: 0.7260674376616405, 0.6885450340827916

## C3

With test entities resampled as clusters, 7 of the 26 adjacent gaps in the published classification board order have a 95% interval that excludes zero (10,000 resamples).

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/primary/of, results/extension/a1-main/endpoints.json#/primary/resolved_adjacent_gaps, results/extension/a1-main/endpoints.json#/resamples
- Display values: 7, 26, 95, 10,000

## C4

Read with the rank intervals, the board is a partially resolved adjacent ordering: of 26 adjacent gaps, 7 are separated, 1 is a practical tie within this study's own tolerance of plus or minus 0.005, and 18 are indeterminate.

- Label: authored diagnostic, post hoc
- Evidence: results/findings-derived-r1.json, results/extension/a1-main/endpoints.json#/board_gaps
- Display values: 26, 7, 1, 0.005, 18

## C5

Kapso (Leeroo Team) ranks first in 10,000 of 10,000 resamples and leads rank 2 by 0.0094 board-mean AUROC (95% 0.0052 to 0.0136).

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/board_gaps/0/diff, results/extension/a1-main/endpoints.json#/board_gaps/0/hi, results/extension/a1-main/endpoints.json#/board_gaps/0/lo, results/extension/a1-main/endpoints.json#/rank_intervals/6/p_rank1, results/extension/a1-main/endpoints.json#/resamples
- Display values: 10,000, 10,000, 2, 0.0094, 95, 0.0052, 0.0136

## C6

Behind the leader, 2 of the 21 adjacent gaps between ranks 2 and 23 resolve.

- Label: authored diagnostic
- Evidence: results/findings-derived.json#/gaps_ranks_2_to_23/of, results/findings-derived.json#/gaps_ranks_2_to_23/resolved
- Display values: 2, 21, 2, 23

## C7

The two resolved gaps in that range are reldfs-v4 over reldfs-v3 (0.0070, 95% 0.0055 to 0.0084) and reldfs over RDB-PFN (0.0235, 95% 0.0124 to 0.0333).

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/board_gaps/15/diff, results/extension/a1-main/endpoints.json#/board_gaps/15/hi, results/extension/a1-main/endpoints.json#/board_gaps/15/lo, results/extension/a1-main/endpoints.json#/board_gaps/2/diff, results/extension/a1-main/endpoints.json#/board_gaps/2/hi, results/extension/a1-main/endpoints.json#/board_gaps/2/lo
- Display values: 0.0070, 95, 0.0055, 0.0084, 0.0235, 0.0124, 0.0333

## C8

The resolved gaps cut the 27 entries into consecutive runs of 1, 2, 13 and 7 entries, then 4 single baselines; a run is descriptive and is not a tie, and only neighbours are tested.

- Label: authored diagnostic
- Evidence: results/extension/a1-main/endpoints.json#/board_order_issues, results/findings-derived.json#/blocks_between_resolved_gaps/0, results/findings-derived.json#/blocks_between_resolved_gaps/1, results/findings-derived.json#/blocks_between_resolved_gaps/2, results/findings-derived.json#/blocks_between_resolved_gaps/3
- Display values: 27, 1, 2, 13, 7, 4

## C9

amityai-lbm-v0.2 and reldfs-v4 at ranks 2 and 3 are the one practical tie: they differ by 0.0002 (95% -0.0038 to 0.0046), inside plus or minus 0.005, a tolerance this study chose.

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/board_gaps/1/diff, results/extension/a1-main/endpoints.json#/board_gaps/1/hi, results/extension/a1-main/endpoints.json#/board_gaps/1/lo
- Display values: 2, 3, 0.0002, 95, -0.0038, 0.0046, 0.005

## C10

The row-level control, which treats every test row as independent, also resolves 7 of 26 board gaps; per task it resolves 100 of 312 adjacent pairs against 95 for the clustered bootstrap.

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/board_gaps_row_resolved, results/extension/a1-main/endpoints.json#/primary/of, results/extension/a1-main/endpoints.json#/task_gaps_resolved, results/extension/a1-main/endpoints.json#/task_gaps_row_resolved, results/extension/a1-main/endpoints.json#/task_gaps_total
- Display values: 7, 26, 100, 312, 95

## C11

Holm-adjusted over the 26 board gaps, 5 resolve.

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/holm_resolved, results/extension/a1-main/endpoints.json#/primary/of
- Display values: 26, 5

## C12

Without the two entries used before the seal, 4 of 22 gaps resolve.

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/gaps_excluding_dev_entries, results/extension/a1-main/endpoints.json#/resolved_excluding_dev_entries
- Display values: 4, 22

## C13

The count is 7 at each of 5 further resampling streams of 2,000 resamples.

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/stability_resolved_counts, results/extension/a1-main/endpoints.json#/stability_resolved_counts/20261214
- Display values: 7, 5, 2,000

## C14

With the released reference runs, the GNN beats LightGBM on 8 of 12 classification tasks at 95%; it does not resolve on rel-f1/driver-dnf (0.0006, 95% -0.0764 to 0.0817) or rel-trial/study-outcome (-0.0192, 95% -0.0525 to 0.0138).

- Label: actual local execution
- Evidence: results/extension/a1-main/endpoints.json#/gnn_vs_lightgbm/11/diff, results/extension/a1-main/endpoints.json#/gnn_vs_lightgbm/11/hi, results/extension/a1-main/endpoints.json#/gnn_vs_lightgbm/11/lo, results/extension/a1-main/endpoints.json#/gnn_vs_lightgbm/6/diff, results/extension/a1-main/endpoints.json#/gnn_vs_lightgbm/6/hi, results/extension/a1-main/endpoints.json#/gnn_vs_lightgbm/6/lo, results/findings-derived.json#/gnn_vs_lightgbm_resolved/of, results/findings-derived.json#/gnn_vs_lightgbm_resolved/resolved
- Display values: 8, 12, 95, 0.0006, -0.0764, 0.0817, -0.0192, -0.0525, 0.0138

## C15

On study-outcome the paper reports LightGBM ahead (70.09 against 68.60), and the released runs point the same way.

- Label: released-output replay
- Evidence: BASELINE_FIDELITY.md, results/extension/a1-main/endpoints.json
- Display values: 70.09, 68.60

## C16

On rel-f1/driver-dnf, the task with the fewest entities (702 test rows from 42 drivers), the GNN's AUROC has a clustered resampling standard deviation of 0.048 against 0.021 row-level, about 18 times the paper's 5-run training standard deviation of 0.0027; the ratio is descriptive and describes this task only.

- Label: authored diagnostic
- Evidence: results/dev/power_check.json#/part_a/per_task/rel-f1~1driver-dnf/cluster/clusters, results/dev/power_check.json#/part_a/per_task/rel-f1~1driver-dnf/cluster/rows, results/findings-derived.json#/gnn_driver_dnf_auroc_sd/cluster, results/findings-derived.json#/gnn_driver_dnf_auroc_sd/cluster_over_paper_seed_sd, results/findings-derived.json#/gnn_driver_dnf_auroc_sd/paper_seed_sd_rdl, results/findings-derived.json#/gnn_driver_dnf_auroc_sd/row
- Display values: 702, 42, 0.048, 0.021, 18, 5, 0.0027

## C17

The released GNN on rel-f1/driver-top3 scores 68.01 against the paper's 75.54 plus or minus 0.63 (AUROC times 100), a 7.53-point gap, 11.95 times the paper's between-run standard deviation; descriptive, cause untested.

- Label: released-output replay
- Evidence: BASELINE_FIDELITY.md, results/findings-derived-r1.json
- Display values: 68.01, 75.54, 0.63, 7.53, 11.95

## C18

A second implementation rejected 9 of 9 planted corruptions and matched every endpoint within 1e-12.

- Label: separately implemented local validation
- Evidence: results/amendment-1-validation.json, results/findings-derived.json#/validation/corruptions_rejected, results/findings-derived.json#/validation/corruptions_total
- Display values: 9, 9, 1e-12

## C19

A clean rerun in a fresh environment matched the first run with 0 differences, including all 49 draw files byte for byte.

- Label: clean rerun
- Evidence: results/rerun.json#/compared/4, results/rerun.json#/n_differences
- Display values: 0, 49

## C20

Of 28 entries that cover all 12 classification tasks, 27 link released prediction files and all 27 are in the cohort.

- Label: actual local execution
- Evidence: results/amendment-1-validation.json#/checks/4/detail, results/extension/a1-main/endpoints.json#/board_order_issues, results/extension/a1-main/endpoints.json#/tasks
- Display values: 28, 12, 27, 27

## C21

Zero-retrain read-out on rel-f1/driver-top3: 20 of 27 released entries score at or above the paper's RDL mean of 75.54 (highest 93.79), so the hosted labels do not hold every entry below it; the two entries with a Table 6 counterpart sit 7.53 (GNN) and 8.99 (LightGBM) points below their paper means.

- Label: authored diagnostic, post hoc
- Evidence: results/findings-derived-r1.json, results/extension/a1-main/rescoring.json
- Display values: 20, 27, 75.54, 93.79, 7.53, 8.99

## C22

Simultaneous 95% intervals over all 351 entry pairs (max-|t|, critical value 3.67) separate 240 pairs; 5 of the 26 adjacent gaps stay separated.

- Label: authored diagnostic, post hoc
- Evidence: results/findings-derived-r1.json
- Display values: 351, 95, 3.67, 240, 5, 26

## C23

10 of the 12 classification tasks have one test row per entity, so an entity cluster is a row there; only rel-f1/driver-dnf (702 rows, 42 drivers) and rel-f1/driver-top3 (726 rows, 42 drivers) repeat entities.

- Label: authored diagnostic, post hoc
- Evidence: results/findings-derived-r1.json
- Display values: 10, 12, 702, 42, 726

## C24

On those two tasks the clustered standard deviation is a median 1.95 and 2.73 times the row-level one across entries; on the other 10 tasks the median ratio lies between 0.99 and 1.02.

- Label: authored diagnostic, post hoc
- Evidence: results/findings-derived-r1.json
- Display values: 1.95, 2.73, 10, 0.99, 1.02

## C25

Retraining the released rel-f1 GNN example under its default flags with 20 training seeds gives a driver-top3 test AUROC of 77.33 (95% 76.22 to 78.43, SD 2.36), against the paper's 75.54 plus or minus 0.63; 0 of the 20 seeds fall at or below the released leaderboard file's 68.01.

- Label: actual local execution, AMENDMENT-2
- Evidence: results/findings-derived-a2.json, results/extension/a2-main/summary.json#/primary/driver-top3
- Display values: 20, 77.33, 95, 76.22, 78.43, 2.36, 75.54, 0.63, 0, 68.01

## C26

On the positive control, rel-f1/driver-dnf, the same 20 seeds give 72.57 (95% 71.97 to 73.17), consistent with the paper's 72.62 plus or minus 0.27, and the released file's 72.61 sits inside the seed spread, with 12 of 20 seeds at or below it.

- Label: actual local execution, AMENDMENT-2
- Evidence: results/findings-derived-a2.json, results/extension/a2-main/summary.json#/primary/driver-dnf
- Display values: 20, 72.57, 95, 71.97, 73.17, 72.62, 0.27, 72.61, 12

## C27

A CPU rerun of the leaderboard file's own seed, 42, under the default flags gives 80.60 on driver-top3, 12.59 points above the released file, and 72.83 on driver-dnf, 0.22 points from it; neither rerun reproduces its released file exactly.

- Label: actual local execution, AMENDMENT-2
- Evidence: results/findings-derived-a2.json
- Display values: 42, 80.60, 12.59, 72.83, 0.22

## C28

On one scale (AUROC times 100), the training-seed SD is 2.36 on driver-top3 and 1.29 on driver-dnf, 3.7 and 4.8 times the paper's 5-run SDs, and the released file's test-entity SD is 7.90 and 4.75, 3.3 and 3.7 times the training-seed SD; these ratios are descriptive.

- Label: authored diagnostic, AMENDMENT-2
- Evidence: results/findings-derived-a2.json
- Display values: 2.36, 1.29, 3.7, 5, 4.8, 7.90, 4.75, 3.3, 3.7

## C29

The released driver-top3 file sits 9.32 points below the 20-seed mean, 3.95 training-seed SDs, so the outlier is that file, not the paper's number; how the file was produced is untested.

- Label: authored diagnostic, AMENDMENT-2
- Evidence: results/findings-derived-a2.json
- Display values: 9.32, 20, 3.95

## C30

A second implementation recomputed the AMENDMENT-2 summary from the prediction files: 724 of 724 checks passed and 15 of 15 planted corruptions were rejected.

- Label: separately implemented local validation
- Evidence: results/findings-derived-a2.json, results/amendment-2-validation.json#/n_checks
- Display values: 724, 724, 15, 15

## C31

A clean rerun of seeds 0, 1 and 42 on both tasks in a fresh environment matched the first run with 0 differences, and all 6 prediction files were byte-identical.

- Label: clean rerun
- Evidence: results/findings-derived-a2.json, results/rerun-a2.json#/matched
- Display values: 0, 1, 42, 0, 6
