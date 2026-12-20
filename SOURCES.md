# SOURCES

All sources accessed 2026-12-09. Shared downloads are kept in a separate local download cache, not in this package.

## Paper

- Robinson, Ranjan, Hu, Huang, Han, Dobles, Fey, Lenssen, Yuan, Zhang, He, Leskovec. "RelBench: A Benchmark for Deep Learning on Relational Databases." NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2407.20060v1. https://arxiv.org/abs/2407.20060v1. PDF sha256 dfdf17512348ad59baafd2f8aeb3892855e92218ba14227d4db9f31eb06593a8 (33 pages). The arXiv source bundle (sha256 2610df6dda5c4eda1c650649635967ab4d9a46b76b8c8327826f71814c1aa157) was used for the table sources. License: arXiv non-exclusive distribution. Used for: the full read, the method, reported numbers and limitations.
- Venue check: OpenReview search API, which returns the dblp record "NeurIPS 2024" (note 2VlekQoOQu). Used for: the venue.
- Fey, Hu, Huang, Lenssen, Ranjan, Robinson, Ying, You, Leskovec. "Relational Deep Learning: Graph Representation Learning on Relational Databases." ICML 2024 position paper. arXiv:2312.04615v1. https://arxiv.org/abs/2312.04615. Used for: affiliations and as the method blueprint that RelBench cites; not read in full in this stage.

## Code

- RelBench repository, https://github.com/stanford-star/relbench (snap-stanford/relbench redirects here), shallow clone at commit 19d501374de5468567066bea08ec15320f8f07ae (25 Nov 2026). License: Apache License 2.0 (LICENSE file read). Used for: the evaluator (relbench/submit.py, relbench/metrics.py, relbench/base/task_entity.py), the reference GNN and LightGBM scripts, and leaderboard/leaderboard.json.
- Leaderboard rules: https://github.com/stanford-star/relbench/blob/main/leaderboard/README.md at the same commit. Used for: the prediction CSV format and the 12-task classification board.

## Data and released outputs

- Hugging Face dataset stanford-star/relbench-v1, revision 21d7284df2a9621c71f21bc4a1a30b7e8effb8dd, https://huggingface.co/datasets/stanford-star/relbench-v1. Dataset card license: "other", per database. The card states the conversion, task definitions and splits are CDLA-Permissive-2.0, and each database keeps its upstream license. Files fetched: rel-f1/tasks/driver-dnf/{manifest.yaml, test.parquet} (test.parquet sha256 3f982f9218530b82bd165767b45b113171e474eb73dea44b084b42bb27e10032) and rel-trial/tasks/study-outcome/{manifest.yaml, test.parquet} (sha256 f9bba4dc7de9ead33fb1778f840030bc3e98680ac51423392ef72228bcfd3051), plus README.md. Used for: test labels for re-scoring.
- Leaderboard submission issue 380 (GNN), https://github.com/stanford-star/relbench/issues/380, attachment https://github.com/user-attachments/files/31398758/gnn-classification.zip, sha256 ef9c6b8c94fdb70297df79be234169c57f6769d7a13aa11959400642f9c66530. Used for: released GNN predictions on 12 tasks.
- Leaderboard submission issue 390 (LightGBM), https://github.com/stanford-star/relbench/issues/390, attachment https://github.com/user-attachments/files/31403104/lgbm-classification.zip, sha256 79ba58bc4b35430fa0284369e7891c007e7abc8f07197d78560da9af363f664b. Used for: released LightGBM predictions on 12 tasks.
- The attachments carry no separate license; they are submissions to an Apache-2.0 repository's public leaderboard. They stay in the shared cache and are not copied into public files.

## Candidate papers (selection only)

- RelBench v2, arXiv:2602.12606v2, https://arxiv.org/abs/2602.12606
- RelGNN, arXiv:2502.06784v2, https://arxiv.org/abs/2502.06784; code https://github.com/snap-stanford/RelGNN (MIT, LICENSE read)
- Relational Transformer, arXiv:2510.06377v3, https://arxiv.org/abs/2510.06377; code https://github.com/snap-stanford/relational-transformer (Apache-2.0, LICENSE read)
- ContextGNN, arXiv:2411.19513v1, https://arxiv.org/abs/2411.19513; code https://github.com/kumo-ai/ContextGNN (MIT, LICENSE read on the default branch)
- RelArena-alpha, TabPFN-Rel and RPI, arXiv:2608.16319v3, https://arxiv.org/abs/2608.16319
- LLMs generate structurally realistic social networks but overestimate political homophily, arXiv:2408.16629v2, https://arxiv.org/abs/2408.16629; code https://github.com/snap-stanford/llm-social-network (no LICENSE file found)
- RFG, arXiv:2509.25604v2, https://arxiv.org/abs/2509.25604 (no code link found)
- STaRK, arXiv:2404.13207v3, https://arxiv.org/abs/2404.13207; code https://github.com/snap-stanford/STaRK (MIT, LICENSE read)
- Author lists came from the arXiv API (http://export.arxiv.org/api/query) and affiliations from each PDF's first page.

## Official pages (professor)

- https://cs.stanford.edu/people/jure/, https://cs.stanford.edu/people/jure/bio.html, https://cs.stanford.edu/people/jure/contact.html, https://profiles.stanford.edu/jure-leskovec, https://snap.stanford.edu/people.html. Used for: title, appointments and the group's open-positions note.
