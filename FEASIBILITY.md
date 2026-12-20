# FEASIBILITY

Checked 2026-12-09 on the study laptop (Apple M4 Pro, 14 cores, 48 GB, macOS, no CUDA).

## Tools

- uv 0.11.31 (Homebrew); CPython 3.12.13 selected by uv for the environment; system python3 3.14.6 for the standard-library fetch script.
- Environment: environment/pyproject.toml, resolved with `uv lock --project environment --python 3.12` into environment/uv.lock (34 packages; numpy 2.2.6, pandas 2.2.3, pyarrow 19.0.1, scikit-learn 1.6.1, scipy 1.15.3, pytest 8.3.5, relbench 3.1.0 from git at 19d501374de5468567066bea08ec15320f8f07ae).
- Install command: `cd toolkit && PRT_HEAVY_GB=2 python3 -m prt heavy -- uv sync --frozen --project <package>/environment --python 3.12`. The first two attempts (13:26, 13:45) never got a heavy slot. The third, in the rerun of this stage, built environment/.venv with exit 0 (results/uv-sync.log).

## Inputs (pinned)

- Test labels: Hugging Face stanford-star/relbench-v1 at 21d7284df2a9621c71f21bc4a1a30b7e8effb8dd. 7 dataset manifests, 12 task manifests and 12 test.parquet files, 31 files in all, 5,569,068 bytes of parquet; sha256 of each in environment/inputs.lock.json.
- Predictions: 27 classification zips from the public submission issues (25 GitHub attachments, 2 Hugging Face files pinned to a commit in the URL), 279 MB in cache/datasets/relbench-submissions; each zip's URL, size and sha256 and each issue page's sha256 in environment/inputs.lock.json. Entry 4 (Random) links no predictions.
- Code: relbench clone at 19d501374de5468567066bea08ec15320f8f07ae; leaderboard.json sha256 in environment/inputs.lock.json.
- Fetch command: `python3 scripts/fetch_inputs.py` (one transient IncompleteRead on issue 444 on the first pass; the rerun skipped finished files and completed; a second rerun picked up issue 392 after the link pattern was widened to percent-encoded names).

## Compute estimate

- Re-scoring: one join and one AUROC per entry and task, 324 in all. The development slice (2 entries, 3 tasks) took 12.6 s including imports.
- Bootstrap cost per call, timed on synthetic arrays of the published test row counts (no cohort labels or predictions): weighted AUROC 11.2 ms at 351,885 rows (rel-amazon user-churn), 4.7 ms at 166,842, 7.1 ms at 255,360 (rel-stack user-badge), 3.0 ms at 88,137; one entity draw plus gather 4.8 to 18.3 ms.
- So one resample over 27 entries costs about 0.45 s on rel-amazon and about 0.29 s on rel-stack, and the 30,000 resamples per database (10,000 clustered, 10,000 row-level, 5 by 2,000 stability) come to about 7.5 CPU hours in all, most of it on those two databases.
- The runner splits the work into 49 jobs, one per database, mode and seed, longest first, on 7 worker processes. The longest single job (rel-amazon row-level, 10,000 resamples) is about 80 minutes, so the expected wall time is about 1.5 hours on an idle machine and up to about 3 hours under the shared load seen today.
- Memory: a rel-amazon worker holds 27 prediction vectors, their sort orders and sorted labels for 518,727 rows, about 350 MB; 7 workers plus the parent stay under 4 GB.

## Preflight

- Done: inputs downloaded and hashed; uv.lock resolved; environment built; 20 unit tests pass (results/logs/pytest-preseal-3.log), including a check that all 27 zips, the label files and leaderboard.json match inputs.lock.json; the development-slice baseline reproduces 6 of 6 published values (BASELINE_FIDELITY.md); the discriminating-power check ran in 226.9 s (results/dev/power_check.json).
- Discriminating power: on synthetic predictors with the driver-dnf labels and its 42 drivers, the clustered interval excluded zero in 14 of 300 null replicates (4.7%), the row-level interval in 152 of 300 (50.7%). The design keeps the clustered bootstrap as primary and the row-level one as the control.
