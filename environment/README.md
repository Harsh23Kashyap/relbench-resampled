# Environment

Python 3.12 managed by uv (0.11.31 here). Dependencies are pinned in pyproject.toml and resolved in uv.lock (34 packages), including relbench installed from git at commit 19d501374de5468567066bea08ec15320f8f07ae.

## Fresh machine

1. Install uv and Python 3.12 (`uv python install 3.12`).
2. From this directory: `uv sync --frozen --project . --python 3.12`. On the study laptop this went through the shared heavy queue: `cd <toolkit> && PRT_HEAVY_GB=2 python3 -m prt heavy -- uv sync --project <package>/environment --python 3.12`.
3. Download inputs: `python3 ../scripts/fetch_inputs.py` (standard library only). It fetches the 12 classification tasks' manifests and test.parquet from Hugging Face stanford-star/relbench-v1 at revision 21d7284df2a9621c71f21bc4a1a30b7e8effb8dd, the RelBench submission issue pages as HTML, and each linked classification zip, then writes inputs.lock.json with every sha256. It also expects a shallow clone of https://github.com/stanford-star/relbench at the commit above under the shared cache (for leaderboard/leaderboard.json).
4. Check the hashes against the committed inputs.lock.json before any run. A changed hash stops the study.

## Paths

The scripts use absolute paths under ../.. (cache/ for inputs, this package for outputs). On another machine edit ROOT in src/s302/data.py and the CACHE constants in scripts/fetch_inputs.py.

## No credentials

Nothing here needs a login or token. Hugging Face and GitHub files are fetched anonymously; the GitHub API is not used.

## Retrain environment (environment/gnn/)

A second uv project for AMENDMENT-2: Python 3.12, torch 2.6.0 and pyg-lib 0.5.0+pt26 from the PyG CPU wheel index, torch-geometric 2.6.1, pytorch-frame 0.2.5, sentence-transformers 3.4.1 and relbench at the same commit, all pinned in environment/gnn/uv.lock. The venv is not shipped; rebuild it with `uv sync --frozen --project environment/gnn --python 3.12` and delete it after use. The example downloads the rel-f1 database and the GloVe embedder into the shared cache (paths in scripts/run_amendment2.py).
