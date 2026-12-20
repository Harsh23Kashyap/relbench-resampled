# Exposure ledger

What was computed or seen on cohort data before the seal, in time order.

| When (2026-12-09) | What | Entries | Tasks | Seen |
|---|---|---|---|---|
| Selection stage | leaderboard.json published per-task AUROCs and means | all 36 | all 12 | public point estimates only |
| Stage 4 | Rank order of published means (GAP.md) | 28 with cov 1.0 | board mean | public point estimates only |
| Stages 4 to 8, rerun | Re-scored AUROC, evaluator and own (results/baseline/baseline.json) | 380, 390 | rel-f1/driver-dnf, rel-f1/driver-top3, rel-trial/study-outcome | development slice: point estimates |
| Stages 4 to 8, rerun | Clustered and row-level paired bootstrap, 2,000 resamples, seed 20261209 (results/dev/power_check.json, Part A) | 380, 390 | the same 3 tasks | development slice: intervals and sd |
| Stages 4 to 8, rerun | Synthetic predictors on the driver-dnf labels and driver ids, 300 replicates per planted gap (Part B) | none (no released predictions) | rel-f1/driver-dnf labels only | development slice labels |
| Stages 4 to 8, rerun | Test row counts from parquet metadata (no label values) for timing | none | all 12 | row counts only |
| Stages 4 to 8, rerun | Published board order and adjacent gaps recomputed from leaderboard.json | all 27 | board mean | public point estimates only |

Nothing outside the development slice was resampled before the seal. Timing of the large tasks used synthetic arrays of the published row counts, not the cohort labels or predictions.
