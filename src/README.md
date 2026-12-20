# src

`s302/`, the analysis package used by the sealed runs: `auc.py` (ROC AUC), `boot.py` (entity-clustered and row-level paired bootstrap draws), `assemble.py` (aligns prediction files with test labels), `analysis.py` (gap intervals, counts, Holm, rank intervals, `compute_endpoints`), `data.py` (input paths and hash checks). Sealed in results/freeze.json; do not edit. `ROOT` in data.py is the study laptop's path.

Tests: `environment/.venv/bin/python -m pytest -q tests` from the package folder.
