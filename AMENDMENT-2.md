# AMENDMENT-2

Written 2026-12-15, before any training run of the evaluation seeds existed. PROTOCOL.md, AMENDMENT-1.md and every file in results/freeze.json and results/amendment-1-freeze.json are unchanged. This amendment adds a new experiment; it changes nothing in the sealed bootstrap study.

## Why

The released leaderboard GNN file (issue 380) scores 0.6801 test AUROC on rel-f1/driver-top3, against the paper's Table 6 RDL value of 75.54 plus or minus 0.63 (mean and SD over 5 runs). The sealed study cannot say why: the leaderboard file is one training run, and a single run cannot separate training-seed spread from a difference in code, data or settings. This amendment measures the training-seed spread directly by retraining the released model many times.

## Question

Under RelBench's released example (examples/gnn_entity.py at commit 19d501374de5468567066bea08ec15320f8f07ae) and the currently hosted rel-f1 data, what is the distribution of test AUROC over training seeds on driver-top3, and does its mean agree with the paper's 75.54? driver-dnf is the positive control, where the leaderboard file (0.7261) already agrees with the paper's 72.62 plus or minus 0.27.

## Settings

The orchestrator ruling asks for at least 10 seeds under the default flags and at least 10 under the paper's settings. For rel-f1 node classification the two are the same configuration. The paper's Table 9 (appendix, "Task-specific RDL default hyperparameters") gives for node classification: learning rate 0.005, 10 epochs, batch size 512, hidden size 128, sum aggregation, 2 layers, 128 neighbors, uniform temporal sampling; the rel-trial exception does not apply to rel-f1. The example's argparse defaults are the same eight values. So one configuration runs here, with 20 training seeds per task (seeds 0 to 19), which covers both halves of the ruling with distinct seeds. Seed 42, the leaderboard file's seed, runs as a 21st seed and is reported apart from the primary 20.

Differences from the paper that this amendment does not remove: the code is the November 2026 example (relbench 3.1.0), not the 2024 code; the data are the currently hosted stanford-star/relbench-v1 files; training runs on CPU (Apple M4 Pro), not a GPU; the GloVe text embedder is the one the example loads.

## Methods

- One unmodified call of `python examples/gnn_entity.py --dataset rel-f1 --task <task> --seed <s> --cache_dir <shared cache> --pred_dir <run dir>` per (task, seed), run from the pinned relbench checkout, through scripts/run_amendment2.py. One gzip receipt per call. Seed-major order, the two tasks alternating.
- Every prediction CSV is kept. Primary score: RelBench's evaluator (relbench.submit.evaluate_task) on the local test-label copy that every sealed score used (stanford-star/relbench-v1 at revision 21d7284d, recorded in environment/inputs.lock.json). The example's own final call to the hosted evaluator is kept as a secondary score.
- Environment: environment/gnn/pyproject.toml and environment/gnn/uv.lock (torch 2.6.0, torch-geometric 2.6.1, pyg-lib 0.5.0+pt26, pytorch-frame 0.2.5, sentence-transformers 3.4.1).
- Resumable per seed: a (task, seed) with a done record in results/extension/a2-main/seeds/ is skipped; an interrupted attempt is kept and rerun into a numbered sibling directory.

## Primary endpoint

For each task, over the 20 primary seeds: the mean test AUROC, its SD (ddof 1), and a 95% t interval for the mean (t with 19 degrees of freedom). The gap to the paper is reported in AUROC points (paper mean minus seed mean, times 100).

Outcome rule, fixed now, per task: "consistent with the paper" if the 95% interval for the seed mean contains the paper's mean (75.54 for driver-top3, 72.62 for driver-dnf); "below the paper" if the interval lies wholly below it; "above the paper" if wholly above.

Reading, fixed now:
- driver-dnf consistent and driver-top3 below: the released example under current code and data does not reach the paper's driver-top3 value, and the positive control shows the pipeline itself reproduces; the cause (labels, data version or code change) stays untested by this amendment.
- both consistent: the leaderboard file is a low draw from the training-seed distribution, and the 0.6801 gap is training-seed spread.
- both below: a general setup difference (code, data or hardware), not specific to driver-top3.
- driver-dnf not consistent: the positive control failed and the driver-top3 result is reported but not interpreted.

## Secondary measures

- Where the leaderboard file sits: the count of primary seeds at or below 0.6801 (driver-top3) and 0.7261 (driver-dnf).
- One scale: the training-seed SD next to the paper's 5-run SD and next to the test-entity SD of the released GNN file from the sealed clustered bootstrap (results/extension/a1-main draws, primary Monte Carlo stream), all in AUROC points. Descriptive; no test.
- Seed 42 against the released file's AUROC (does a CPU rerun of the leaderboard seed give the same file).
- Validation AUROC of each run, seconds per run and peak memory.

## Failure handling

A failed (task, seed) is kept with its stdout, stderr and receipt and retried once into a numbered sibling; a second failure is reported as missing and the endpoint uses the seeds that finished, with the count stated. If one seed takes over 20 minutes, the run stops after 10 seeds per task and says so. No run directory, receipt or done record is edited.

## Validation and rerun

A second implementation of the summary (validate/, no producer imports) recomputes every endpoint from the done records and the prediction CSVs, with planted corruptions in a corruption_tests list. A clean rerun of at least 2 seeds per task runs in a fresh venv outside environment/ (deleted after); its tolerance is 0.0001 AUROC per seed, since CPU training with fixed seeds is expected but not guaranteed to be bitwise repeatable.

## Run names and records

Primary run: results/extension/a2-main, `cd ../../toolkit && PRT_HEAVY_GB=6 python3 -m prt heavy -- python3 ./scripts/launch_amendment2.py a2-main`. Run record: results/extension-run-a2-main.json (results/extension-run.json stays the AMENDMENT-1 record). The pilot used before this seal (seed 1000, driver-top3) is in results/dev/a2-pilot and is not part of the endpoint. It finished in 157.7 s including the first download and graph materialisation, with a peak resident set of 5.6 GB under /usr/bin/time -l (results/logs/a2-pilot.log), so the run declares PRT_HEAVY_GB=6. At that pace the 42 calls take about 1.5 to 2 hours, longer than the stage time box, so the run starts detached and writes its own record when it ends. The pilot's AUROC is not used in any endpoint and was seen before this seal.

## Seal

results/amendment-2-freeze.json (label amendment-2) covers this file, scripts/run_amendment2.py, scripts/launch_amendment2.py, tests/test_amendment2.py and environment/gnn/pyproject.toml and uv.lock.
