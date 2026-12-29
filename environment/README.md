# Environment and external inputs

The website uses the saved release files and does not need a model environment. The original board study used Python 3.12 with dependencies in `pyproject.toml` and `uv.lock`, including RelBench commit `19d501374de5468567066bea08ec15320f8f07ae`. AMENDMENT-2 has its own lock under `gnn/` for the CPU training environment. Installed environments are not shipped.

From the repository root, the historical environment setup is:

```sh
uv sync --frozen --project environment --python 3.12
```

The retrain environment is a separate project:

```sh
uv sync --frozen --project environment/gnn --python 3.12
```

Neither setup was repeated for the latest documentation review. The original `prt heavy` scheduler is not included. The bundled `vendor/prt/integrity.py` only supports hash/receipt imports; use `PYTHONPATH=vendor` when invoking scripts or tests that import it.

## Folder layout

Run historical commands from a separate execution copy at `<research root>/projects/relbench-resampled/`. The public loader sets `ROOT = Path("../..")` and locates the package as `ROOT/projects/relbench-resampled`. Shared labels, prediction ZIPs and the pinned RelBench checkout live under `ROOT/cache/`. Other helpers also use paths relative to the current working directory. Running from `environment/` changes what those paths resolve to.

Changing the folder layout or adapting historical code changes its sealed bytes. The publication provenance verifies the released copies; it does not recreate the original execution environment or replace its original seals.

## Acquisition and the retained lock

The raw third-party labels, submission files and private execution receipts are withheld from this release. Their historical hashes and release substitutions are documented in `SOURCE_RELEASE_NOTES.md` and `RELEASE_COPY_PROVENANCE.json`.

`scripts/fetch_inputs.py` fetches pinned labels and the submission pages/files, then rewrites `environment/inputs.lock.json`. It skips nonempty cached files and hashes them again; it is not a read-only comparison against the committed lock. Use a separate execution copy for acquisition, preserve the committed lock as the reference, and compare the acquired files to that reference before a run. Do not use a newly written lock to certify those same new files as the original inputs.

The script also expects `cache/src/stanford-star__relbench/leaderboard/leaderboard.json` from the pinned checkout. The training example separately needs the rel-f1 database and text embeddings at its recorded cache paths. This guide does not claim those external resources were downloaded or revalidated during publication.
