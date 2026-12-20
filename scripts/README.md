# scripts

- `fetch_inputs.py`: downloads the 12 task label files, the submission issue pages and the 27 prediction zips; writes environment/inputs.lock.json. Standard library only.
- `run_baseline.py`: re-scores the development slice and compares it with leaderboard.json (results/baseline/).
- `power_check.py`: the pre-seal discriminating-power check (results/dev/).
- `run_extension.py`: the first sealed runner; its run `main` crashed and is kept as is.
- `run_extension_a1.py`, `launch_amendment.py`: the AMENDMENT-1 runner and its launcher (`launch_amendment.py <run name>`).
- `launch_extension.py`: launcher for the first runner.
- `derive_findings.py`: writes results/findings-derived.json (descriptive values used in FINDINGS.md).
- `derive_ruling1.py`: the post hoc re-analyses from the stored draws (simultaneous intervals over 351 pairs, gap classes, per-task rows per entity, the 27-entry driver-top3 read-out); writes results/findings-derived-r1.json.
- `run_amendment2.py`, `launch_amendment2.py`: the AMENDMENT-2 retrain runner (one unmodified call of the RelBench examples/gnn_entity.py per task and seed, one gzip receipt each, resumable) and its launcher (`python3 scripts/launch_amendment2.py <run name>`, interpreter from S302_GNN_PYTHON or environment/gnn/.venv). Sealed in results/amendment-2-freeze.json; do not edit.
- `derive_a2.py`: descriptive retrain comparisons on the points scale; writes results/findings-derived-a2.json.

Run the board scripts from the package folder with `environment/.venv/bin/python scripts/<name>.py`, and derive_ruling1.py and derive_a2.py with `environment/gnn/.venv/bin/python`.
