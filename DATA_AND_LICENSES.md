# Data and licenses

## Inputs (not redistributed)

All inputs stay in a cache outside the package; environment/inputs.lock.json records each file's sha256 and scripts/fetch_inputs.py downloads them again.

- Test labels: Hugging Face dataset stanford-star/relbench-v1, revision 21d7284df2a9621c71f21bc4a1a30b7e8effb8dd, the manifest and test.parquet of the 12 classification tasks. The dataset card gives the license as "other", per database: the conversion, task definitions and splits are CDLA-Permissive-2.0, and each database keeps its upstream terms. Per the paper's Appendix D, two sources are Kaggle data under non-commercial terms and three (Amazon reviews, Stack Exchange, Ergast F1) state no license. This study uses the labels for scoring only and ships none of them.
- Leaderboard and evaluator: https://github.com/stanford-star/relbench at commit 19d501374de5468567066bea08ec15320f8f07ae, Apache-2.0 (LICENSE file read). leaderboard/leaderboard.json is read, not copied.
- Released predictions: the classification zips attached to the RelBench submission issues (27 entries). They carry no separate license; they are submissions to an Apache-2.0 repository's public leaderboard. They stay in the cache and are not copied into the package.
- Retrain inputs (AMENDMENT-2): the full rel-f1 database and its task tables from Hugging Face stanford-star/relbench-v1 (downloaded by relbench into the shared cache; the F1 source, Ergast, states no license per the paper's Appendix D), the RelBench example examples/gnn_entity.py at commit 19d501374de5468567066bea08ec15320f8f07ae (Apache-2.0, run unmodified from the cached checkout, not copied), and the GloVe text embedder the example loads (Hugging Face sentence-transformers/average_word_embeddings_glove.6B.300d, in the shared cache, not copied). Python dependencies are pinned in environment/gnn/uv.lock (torch, torch-geometric, pyg-lib, pytorch-frame, sentence-transformers, each under its own license); none is shipped.
- Paper: arXiv:2407.20060v1, arXiv non-exclusive distribution license; read, not redistributed.

## Outputs (in this package)

- results/: AUROCs, bootstrap draws (arrays of resampled AUROC values), endpoints, validation and rerun records. For the board study they are derived values; no label or released prediction row is stored. The retrain (results/extension/a2-main) stores the test predictions of our own 42 training runs, keyed by driver and timestamp, with no labels.
- Our code and text: MIT (LICENSE).

## Third-party files shipped

See THIRD_PARTY_NOTICES.md: tasteskill 2.5.1 site assets (MIT), Instrument Sans (SIL OFL 1.1, through npm), Lucide icon shapes (ISC), and the unslop review method (CC BY 4.0, method only).
