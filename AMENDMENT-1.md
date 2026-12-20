# AMENDMENT-1

Written 2026-12-15, before any bootstrap draw of the evaluation cohort existed. PROTOCOL.md and every file in results/freeze.json are unchanged (prt check-seal printed PASS seal before this amendment was written).

## What failed

The sealed run `main` (results/extension/main, receipt results/receipts/extension-main.json.gz, record results/extension-run-main-failed.json) started 2026-12-09T15:35:14+05:30 and exited 1 after 341.0 s. It completed the input hash check (27 entries, 0 mismatches) and the re-scoring of 27 entries on 12 tasks (results/extension/main/rescoring.json, 0 entries excluded), then crashed before any bootstrap job started:

```
File "scripts/run_extension.py", line 127, in <genexpr>
    rows = {db: sum(t["n"] for t in tasks) for db, tasks in by_db.items()}
KeyError: 'n'
```

`assemble.database_inputs` returns task dictionaries without an `n` key (`boot.prepare_database` adds it later, on a different object). The tests did not reach this line because the sealed main() loads the real inputs and no test called it.

## The change

- New runner scripts/run_extension_a1.py. It imports the sealed scripts/run_extension.py and uses its `_job`, `compute_endpoints`, `seal_problems`, `SEED`, `B_MAIN`, `STABILITY_SEEDS`, `B_STABILITY` and `TOL` unchanged, and the sealed src/s302 library unchanged. Its main() repeats the sealed main() with one key fixed: the row count per database is `len(t["y"])` instead of `t["n"]`.
- Why the results cannot depend on the fix: the row count is used only to sort the 49 jobs, longest first, for the worker pool. Each job's random stream depends only on (seed, database, mode) (`boot.database_seed`), and draws are joined by database name after the pool returns, so job order changes no draw and no endpoint.
- Two additions that change no result: a `jobs_planned` progress event, and an `amendment` field in run.json. The code after loading is factored into `execute()` so a test can run it on synthetic inputs.
- The runner also refuses to start unless results/amendment-1-freeze.json matches (exit 3), on top of the sealed check.
- New test tests/test_amendment_runner.py runs `execute()` end to end on synthetic inputs (27 entries, 3 tasks on 2 databases, 30 and 10 resamples, a 2-worker spawn pool) and checks the 14 draw files and the endpoint fields. With it the suite is 22 of 22 passing (results/logs/pytest-amendment-1.log).
- New launcher scripts/launch_amendment.py: one gzip receipt per call, as the sealed launcher does.

## Run names and records

- Primary run: results/extension/a1-main, through prt heavy with PRT_HEAVY_GB=4: `cd ../../toolkit && PRT_HEAVY_GB=4 python3 -m prt heavy -- python3 ./scripts/launch_amendment.py a1-main`.
- The failed run's record results/extension-run.json was moved, byte for byte, to results/extension-run-main-failed.json (sha256 62de287515051d4e6ba579a60421b48e9d6987529011ff6e2a5925104c3bc24c before and after), so that results/extension-run.json records the amended run. results/extension/main and its receipt are kept unchanged.
- Clean rerun: `run_extension_a1.py a1-rerun-1` in a fresh environment built from environment/uv.lock, under the sealed Rerun tolerance.

## What does not change

Question, hypothesis, data, cohort rule, methods, control, primary endpoint and its bands, analysis plan, secondary measures, seeds, resample counts, rerun tolerance and validation scope are as in PROTOCOL.md.

## Seal

results/amendment-1-freeze.json (label amendment-1) covers this file, scripts/run_extension_a1.py, scripts/launch_amendment.py and tests/test_amendment_runner.py.
