# SELECTION

Checked 2026-12-09. Ten candidates from 2023 on, each with Jure Leskovec as an author. Author lists come from the arXiv API; affiliations come from each paper's first page. Code licenses come from the LICENSE file at the repository root (raw.githubusercontent.com or a shallow clone). This study is about the group's work on learning from relational data with graphs, so RelBench is considered first and kept unless it fails the feasibility gate.

Feasibility gate, used for every candidate: authorship verified; paper open access; code released with a license; data public; the primary experiment fits a CPU-only Apple laptop (M4 Pro, 48 GB, no CUDA) with free tools; a scale exists where the paper's effect still shows.

Substance scores: scientific value (30), centrality to his current work (25), headroom for one new result (20), scale invariance (15), application and fit to the study question, when a benchmark estimate is reliable enough to act on (10).

## 1. RelBench: A Benchmark for Deep Learning on Relational Databases

- Venue and year: NeurIPS 2024 Datasets and Benchmarks Track (dblp record via OpenReview search: "NeurIPS 2024"; repository README: "accepted at NeurIPS 2024 Datasets & Benchmarks Track"). arXiv:2407.20060v1, 29 Jul 2024 (the only arXiv version).
- Authors: Joshua Robinson, Rishabh Ranjan, Weihua Hu, Kexin Huang, Jiaqi Han, Alejandro Dobles, Matthias Fey, Jan E. Lenssen, Yiwen Yuan, Zecheng Zhang, Xinwei He, Jure Leskovec. Leskovec is last author, affiliations 1 and 2 (Stanford University; Kumo.AI). Robinson, Ranjan, Hu and Huang are marked equal contribution.
- Open access: https://arxiv.org/abs/2407.20060
- Code: https://github.com/stanford-star/relbench (redirect from snap-stanford/relbench), Apache License 2.0 (LICENSE read), shallow clone at commit 19d501374de5468567066bea08ec15320f8f07ae. The evaluator path (relbench.submit, relbench.metrics) needs only pandas, numpy and scikit-learn.
- Data: Hugging Face dataset stanford-star/relbench-v1, revision 21d7284df2a9621c71f21bc4a1a30b7e8effb8dd. Its card says the conversion, task definitions and splits are CDLA-Permissive-2.0, and each database keeps the license of its upstream source. The paper's Appendix D says the rel-amazon, rel-stack and rel-f1 sources do not specify a license, and that rel-avito and rel-hm come from Kaggle with non-commercial, academic-use terms. Test labels are hosted as tasks/<task>/test.parquet; driver-dnf is 3,190 bytes and rel-amazon user-churn is 1,738,967 bytes.
- Released outputs: public leaderboard prediction CSVs attached to GitHub submission issues. Issue 380 (GNN) gnn-classification.zip is 7,000,718 bytes, sha256 ef9c6b8c94fdb70297df79be234169c57f6769d7a13aa11959400642f9c66530. Issue 390 (LightGBM) lgbm-classification.zip is 9,773,211 bytes, sha256 79ba58bc4b35430fa0284369e7891c007e7abc8f07197d78560da9af363f664b. Each zip has 12 CSVs, one per classification-board task. The repository's leaderboard/leaderboard.json lists 36 entries; 28 of them carry all 12 classification tasks.
- Feasibility gate: PASS. Re-scoring released CSVs is a join and an AUROC per task, which takes seconds on a CPU. Retraining the reference GNN on rel-f1 (74,063 rows) is also CPU-sized. The large databases (rel-amazon, rel-event at 41M rows) are needed only for retraining, not for re-scoring.
- Scores: scientific value 26/30 (the benchmark every later RDL paper reports on); centrality 25/25 (his group's main line on relational deep learning); headroom 17/20 (the paper reports mean plus or minus std over 5 runs and the leaderboard ranks single-number means, with no row-level uncertainty for adjacent rank gaps); scale invariance 14/15 (re-scoring happens at the paper's full test scale); application and fit 9/10 (the study question: when a leaderboard gap is reliable enough to act on). Total 91/100.

## 2. Relational Deep Learning: Graph Representation Learning on Relational Databases

- Venue and year: ICML 2024 position paper (RelBench reference list: "ICML Position Paper, 2024"). arXiv:2312.04615v1, 7 Dec 2023.
- Authors: Matthias Fey, Weihua Hu, Kexin Huang, Jan Eric Lenssen, Rishabh Ranjan, Joshua Robinson, Rex Ying, Jiaxuan You, Jure Leskovec (last; Stanford University and Kumo.AI). The first page says authors are listed alphabetically.
- Open access: https://arxiv.org/abs/2312.04615 (21 pages)
- Code and data: the same RelBench repository and datasets as candidate 1, Apache-2.0.
- Feasibility gate: PASS on artifacts. It is the blueprint that RelBench implements, and its claims are tested in RelBench rather than in a separate experiment of its own.
- Scores: scientific value 24/30; centrality 25/25; headroom 8/20 (a position paper has little to re-measure on its own); scale invariance 10/15; fit 8/10. Total 75/100. Kept as the companion source for the method description.

## 3. RelBench v2: A Large-Scale Benchmark and Repository for Relational Data

- Venue and year: arXiv:2602.12606v2, 13 Feb 2026. The arXiv comment says "Published at ICLR 2026"; the repository README says "accepted at the ICLR 2026 DATA-FM workshop". These two disagree, and the workshop wording is the more specific one.
- Authors: Justin Gu, Rishabh Ranjan, Charilaos Kanatsoulis, Haiming Tang, Martin Jurkovic, Valter Hudovernik, Mark Znidar, Pranshu Chaturvedi, Parth Shroff, Fengyu Li, Jure Leskovec (last; Stanford University).
- Open access: https://arxiv.org/abs/2602.12606 (26 pages)
- Code: same repository, Apache-2.0. Data: stanford-star/relbench-v2-extra on Hugging Face. MIMIC-IV is credentialed access, so one database is not public.
- Feasibility gate: PASS for the public databases.
- Scores: scientific value 22/30; centrality 22/25; headroom 14/20; scale invariance 12/15; fit 7/10. Total 77/100. It extends candidate 1 instead of replacing it, and the original benchmark is the one later work compares against.

## 4. RelGNN: Composite Message Passing for Relational Deep Learning

- Venue and year: ICML 2025 (arXiv comment). arXiv:2502.06784v2, 10 Feb 2025.
- Authors: Tianlang Chen, Charilaos Kanatsoulis, Jure Leskovec (last; Computer Science Department, Stanford University).
- Open access: https://arxiv.org/abs/2502.06784 (17 pages)
- Code: https://github.com/snap-stanford/RelGNN, MIT License (LICENSE read; "Copyright (c) 2023 RelBench Team"). Data: RelBench.
- Feasibility gate: PASS for rel-f1 and rel-trial tasks on CPU. The larger RelBench databases would need many hours of CPU training per seed.
- Scores: scientific value 21/30; centrality 22/25; headroom 14/20; scale invariance 9/15; fit 6/10. Total 72/100.

## 5. Relational Transformer: Toward Zero-Shot Foundation Models for Relational Data

- Venue and year: ICLR 2026 (arXiv comment "Accepted to ICLR 2026"). arXiv:2510.06377v3, 7 Oct 2025.
- Authors: Rishabh Ranjan, Valter Hudovernik, Mark Znidar, Charilaos Kanatsoulis, Roshan Upendra, Mahmoud Mohammadi, Joe Meyer, Tom Palczewski, Carlos Guestrin, Jure Leskovec (last; Stanford University).
- Open access: https://arxiv.org/abs/2510.06377 (26 pages)
- Code: https://github.com/snap-stanford/relational-transformer, Apache License 2.0 (LICENSE read). Data: RelBench.
- Feasibility gate: FAIL on compute for the primary experiment. Pretraining a transformer across many databases needs GPUs. Zero-shot inference from released weights might fit, but that is not the paper's main claim.
- Scores: scientific value 24/30; centrality 22/25; headroom 12/20; scale invariance 5/15; fit 7/10. Total 70/100.

## 6. ContextGNN: Beyond Two-Tower Recommendation Systems

- Venue and year: arXiv:2411.19513v1, 29 Nov 2024 (14 pages). No venue is stated on arXiv.
- Authors: 13 authors from Yiwen Yuan to Matthias Fey, with Leskovec second to last; the first page lists Kumo.AI as the affiliation.
- Open access: https://arxiv.org/abs/2411.19513
- Code: https://github.com/kumo-ai/ContextGNN, MIT License (LICENSE read on the default branch). Data: RelBench recommendation tasks.
- Feasibility gate: FAIL on scale. The recommendation tasks run on rel-amazon and rel-hm, with 12.5M and 13.4M destination entities in the paper's Table 2. Training at a scale where the effect shows would not fit on this laptop in the time box. Authorship also sits with the startup rather than his Stanford group.
- Scores: scientific value 20/30; centrality 15/25; headroom 12/20; scale invariance 6/15; fit 5/10. Total 58/100.

## 7. Advancing Open and Reproducible Relational Learning: RelArena-alpha, TabPFN-Rel and RPI

- Venue and year: arXiv:2608.16319v3, 17 Aug 2026 (22 pages).
- Authors: 47 authors led by Adrian Hayler and Noah Hollmann; Leskovec is the sixth author, affiliations 2 and 3 as printed on the first page (Stanford University; NVIDIA).
- Open access: https://arxiv.org/abs/2608.16319
- Code: not checked in this stage. The RelBench leaderboard README links to https://star-project.stanford.edu/relarena-alpha/.
- Feasibility gate: not run. He is a middle author on a 47-author industry-led paper, so it fails centrality before compute is considered. It is still prior work that later stages must cite in the novelty search.
- Scores: scientific value 20/30; centrality 8/25; headroom 10/20; scale invariance 8/15; fit 7/10. Total 53/100.

## 8. LLMs generate structurally realistic social networks but overestimate political homophily

- Venue and year: ICWSM 2025 (arXiv comment). arXiv:2408.16629v2, 29 Aug 2024 (31 pages).
- Authors: Serina Chang, Alicja Chaszczewicz, Emma Wang, Maya Josifovska, Emma Pierson, Jure Leskovec (last; Department of Computer Science, Stanford University).
- Open access: https://arxiv.org/abs/2408.16629
- Code: https://github.com/snap-stanford/llm-social-network. The README is present on the default branch, but there is no LICENSE file at the root of either common default branch name, so any third-party code stays private.
- Feasibility gate: FAIL. There is no code license, and the primary experiment queries hosted LLMs (paid APIs).
- Scores: scientific value 18/30; centrality 8/25; headroom 12/20; scale invariance 6/15; fit 5/10. Total 49/100.

## 9. RFG: Self-Improving Diffusion Large Language Models with Reward-Free Guidance

- Venue and year: arXiv:2509.25604v2, 29 Sep 2025 (26 pages).
- Authors: Tianlang Chen, Minkai Xu, Jure Leskovec, Stefano Ermon (Stanford University).
- Open access: https://arxiv.org/abs/2509.25604
- Code: no repository link appears in the PDF text or on the arXiv abstract page.
- Feasibility gate: FAIL. No released code was found, and the method needs diffusion LLM inference at a scale beyond a CPU laptop.
- Scores: scientific value 20/30; centrality 8/25; headroom 10/20; scale invariance 3/15; fit 4/10. Total 45/100.

## 10. STaRK: Benchmarking LLM Retrieval on Textual and Relational Knowledge Bases

- Venue and year: NeurIPS 2024 Datasets and Benchmarks Track (arXiv comment). arXiv:2404.13207v3, 19 Apr 2024 (25 pages).
- Authors: Shirley Wu, Shiyu Zhao, Michihiro Yasunaga, Kexin Huang, Kaidi Cao, Qian Huang, Vassilis N. Ioannidis, Karthik Subbian, James Zou, Jure Leskovec. The first page marks Zou and Leskovec as senior authors (Department of Computer Science, Stanford University).
- Open access: https://arxiv.org/abs/2404.13207
- Code: https://github.com/snap-stanford/STaRK, MIT License (LICENSE read; "Copyright (c) 2024 Shirley Wu").
- Feasibility gate: PARTIAL. The retrieval baselines with the strongest results use hosted embedding and LLM APIs. Local embedding models would change the systems being compared.
- Scores: scientific value 21/30; centrality 14/25; headroom 13/20; scale invariance 8/15; fit 7/10. Total 63/100.

Not scored: "Towards An AI Virtual Cell: Modeling Perturbation Effects in a Universal Space" (Stanford Digital Repository DOI 10.25740/rz720pw0553). It is a biology modeling report outside the relational-data line, and its code and data were not checked in this stage.

## Chosen paper

Chosen: candidate 1, RelBench (Robinson, Ranjan, Hu, Huang et al., NeurIPS 2024 Datasets and Benchmarks, arXiv:2407.20060v1). It scores highest (91/100), passes the feasibility gate, and is the benchmark at the center of his group's relational deep learning work. Its companion, candidate 2 (Fey et al., ICML 2024 position paper), is the method source.

Why it won: the released leaderboard predictions plus the hosted test labels allow an exact re-scoring on this laptop without retraining. That makes the result a released-output replay at the paper's full test scale, with no GPU and no compile step. Reproduction targets for the next stage: the GNN AUROC on rel-f1/driver-dnf of 0.7260674376616405 and the LightGBM AUROC on rel-trial/study-outcome of 0.6885450340827916 (both from leaderboard/leaderboard.json). The paper's own figures are RDL 72.62 plus or minus 0.27 on driver-dnf, LightGBM 70.09 plus or minus 1.41, and RDL 68.60 plus or minus 1.01 on study-outcome (Table 6). The leaderboard GNN is a single default-flag run under RelBench v3, so it is a different run from the paper's 5-seed means. Two numbers show the size of that difference: driver-top3 is 0.6801 on the leaderboard against 75.54 in the paper, and study-outcome is 0.6693 against 68.60.

Backup, if the re-scoring fails: rel-trial/study-outcome, where the paper reports LightGBM ahead of RDL (70.09 against 68.60 test AUROC, Table 3).
