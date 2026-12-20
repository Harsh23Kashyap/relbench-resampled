# RelBench classification leaderboard, re-scored, resampled and retrained

An independent study of "RelBench: A Benchmark for Deep Learning on Relational Databases" (Robinson et al., NeurIPS 2024 Datasets and Benchmarks, arXiv:2407.20060). It re-scores every released classification submission from its prediction file, resamples the test entities to see how many neighbouring places on the leaderboard hold, and retrains the reference rel-f1 GNN 20 times to place one released file against a seed distribution.

## Questions

1. If the test entities (drivers, users, studies) were a different draw from the same test regime, how many of the 26 adjacent gaps between the 27 entries with released predictions would still have a 95% interval that excludes zero?
2. The released GNN file on rel-f1/driver-top3 scores 68.01 AUROC against the paper's 75.54 plus or minus 0.63. Which is the outlier, the paper's number or the released file?

## Findings

Retrain (AMENDMENT-2, locally hash-sealed before any endpoint seed ran; AUROC times 100):

- rel-f1/driver-top3: 20 training seeds of the RelBench GNN example under its default flags give 77.33 (95% 76.22 to 78.43, SD 2.36; lowest 73.21, highest 83.24). 0 of 20 seeds fall at or below the released file's 68.01, which sits 9.32 points and 3.95 seed SDs below the mean. The current example exceeds the paper's reported mean; the released file falls below every observed seed. How that file was produced is untested here.
- Positive control, rel-f1/driver-dnf: 72.57 (95% 71.97 to 73.17), consistent with the paper's 72.62 plus or minus 0.27; the released file's 72.61 sits inside the seed spread, with 12 of 20 seeds at or below it.
- Seed 42, the released run's seed, rerun on CPU: 80.60 on driver-top3 and 72.83 on driver-dnf. Neither reproduces its released file exactly.
- Without retraining, 20 of the 27 released entries score at or above 75.54 on driver-top3 (highest 93.79), so the hosted labels do not hold every entry below the paper's number.

Board resampling (the locally hash-sealed primary study):

- 7 of 26 adjacent gaps have a 95% interval that excludes zero under a paired bootstrap that resamples test entities as clusters (10,000 resamples). Between ranks 2 and 23, 2 of 21 do.
- Read with the rank intervals, the board is a partially resolved adjacent ordering: 7 gaps separated, 1 practical tie (ranks 2 and 3, 0.0002, 95% -0.0038 to 0.0046, inside plus or minus 0.005, a tolerance this study chose) and 18 indeterminate. An unresolved gap is not a tie.
- The top entry (Kapso) ranks first in 10,000 of 10,000 resamples and leads rank 2 by 0.0094 board-mean AUROC (95% 0.0052 to 0.0136).
- Control: a row-level bootstrap that treats every test row as independent also resolves 7 of 26 board gaps (per task, 100 of 312 against 95 clustered). 10 of the 12 tasks have one test row per entity, so the two bootstraps resample the same thing there.
- Holm-adjusted over the 26 gaps: 5. Simultaneous 95% intervals over all 351 pairs (post hoc): 240 pairs separated, 5 of 26 adjacent gaps.

## What was reproduced, extended and built

- Reproduced: all 324 leaderboard AUROCs (27 entries by 12 tasks) from the released zips and the hosted test labels, largest difference 0 on the sklearn and evaluator path. The released GNN scores 0.7260674376616405 on rel-f1/driver-dnf and the released LightGBM 0.6885450340827916 on rel-trial/study-outcome, both exact.
- Extended: the entity-clustered paired bootstrap over every entry with its row-level control, Holm adjustment, rank intervals and 5 further Monte Carlo streams (each gives 7); GNN minus LightGBM per task (8 of 12 resolve in the GNN's favour); the sealed 20-seed retrain on two tasks (42 training runs, 7,326.7 s on CPU).
- Built: a static site (website/) where a reader picks any of the 26 neighbour gaps, reads its interval and gap class against zero and the 0.005 tie band, sees the seed strip for the retrain, and saves a record that a checker re-reads from results/.

## Install and run

Python 3.12 with uv; Node for the site (v24.18.0 here). Board inputs are about 279 MB and live outside the package (environment/README.md).

Board study (environment/):

```
uv sync --frozen --project environment --python 3.12
python3 scripts/fetch_inputs.py
environment/.venv/bin/python -m pytest -q tests
environment/.venv/bin/python scripts/run_baseline.py
environment/.venv/bin/python scripts/run_extension_a1.py <run name>
environment/.venv/bin/python validate/validate_extension.py a1-main --out "$(mktemp -d)/validation.json"
python3 validate/check_claims.py
```

Retrain (environment/gnn/, torch 2.6.0 CPU wheels; the venv is not shipped and rebuilds from the lock file):

```
uv sync --frozen --project environment/gnn --python 3.12
python3 scripts/launch_amendment2.py <run name>
environment/gnn/.venv/bin/python validate/validate_amendment2.py a2-main --out "$(mktemp -d)/validation.json"
```

The 42 training runs took about 2 hours on an Apple M4 Pro CPU with a peak resident memory of about 5.3 GB. The board clean rerun is validate/clean_rerun.sh then validate/compare_rerun.py; the retrain clean rerun is validate/a2_rerun_chain.sh (seeds 0, 1 and 42 in a fresh venv outside environment/, then compare_a2_rerun.py). The sealed scripts use absolute paths from the study laptop (ROOT in src/s302/data.py, the cache paths in scripts/fetch_inputs.py and scripts/run_amendment2.py); on another machine change those, which also changes the sealed hashes.

Site:

```
cd website
npm ci
npm run build
npm run check
npm run preview
```

## Evidence labels

- released-output replay: the 324 re-scored AUROCs.
- actual local execution: the board run results/extension/a1-main (2,903 s, exit 0) and the retrain results/extension/a2-main (42 of 42 calls exit 0).
- separately implemented local validation: validate/validate_extension.py (9 of 9 planted corruptions rejected) and validate/validate_amendment2.py (724 of 724 checks, 15 of 15 corruptions rejected); both import nothing from src/ or scripts/.
- clean rerun: results/rerun.json (board, 0 differences, 49 of 49 draw files byte-identical) and results/rerun-a2.json (retrain seeds 0, 1 and 42 on both tasks, 0 differences, 6 of 6 prediction files byte-identical).
- authored diagnostic: results/findings-derived.json, results/findings-derived-r1.json (post hoc re-analyses) and results/findings-derived-a2.json (descriptive retrain comparisons).
- locally QA checked: the site, 41 of 41 QA checks.
- awaiting deployment: the hosted site.

## Limits

- The retrain uses the November 2026 example code (relbench at commit 19d50137) on CPU with the currently hosted labels, not the 2024 code on a GPU. Its 1.79-point excess over the paper on driver-top3 is a difference between separately run configurations and is not read causally. The cause of the released file's low score is untested.
- The board intervals cover which entities fall in the fixed test window only, with each released prediction file held fixed. They omit training-seed spread, shared dependence within a race, event or time window, and any change of test period.
- The primary count is not adjusted for 26 comparisons; the Holm count (5) and the simultaneous count (5) are. Only adjacent gaps are tested in the primary endpoint, and the adjacent pairs come from an order built on the same test labels.
- The design had low power for small gaps: a lower bound on the SD gives only a lower bound on the minimum detectable effect.
- The board mean weights the 12 tasks equally, as the leaderboard does; no other weighting was tested.
- Classification board only, test split only, labels at Hugging Face stanford-star/relbench-v1 revision 21d7284d and leaderboard.json at relbench commit 19d50137.
- The novelty search covered 12 works, 5 of them by abstract only. An outside 10-seed GPU retrain (github.com/MaelKri/rel-f1-bench) already reports 0.763 plus or minus 0.025 on driver-top3; it does not discuss the released leaderboard file.

## Licenses and credits

Our code: MIT (LICENSE). RelBench code, examples, leaderboard and released predictions: Apache-2.0, from https://github.com/stanford-star/relbench. Data sources and their terms: DATA_AND_LICENSES.md. Copied site assets, font, icons and method credits: THIRD_PARTY_NOTICES.md.

Built by Harsh Kashyap.

An independent study of RelBench: A Benchmark for Deep Learning on Relational Databases; not affiliated with or endorsed by its authors.

Public-copy builds verify path-redacted inputs through RELEASE_COPY_PROVENANCE.json, which binds each historical validation-input hash to the exact published copy. This checks release bytes and does not revalidate or replace the original protocol seal. The original package, where no publication mapping is present, still requires its original input hashes.

The public website projection does not revalidate private execution receipts. Its provenance lists their original hashes explicitly; raw result arrays and published result files remain checked. A missing unlisted input or a changed published input still stops the build.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
