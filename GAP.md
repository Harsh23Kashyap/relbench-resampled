# GAP

Paper: Robinson, Ranjan, Hu, Huang et al., "RelBench: A Benchmark for Deep Learning on Relational Databases", NeurIPS 2024 Datasets and Benchmarks, arXiv:2407.20060v1. Companion method paper: Fey et al., ICML 2024 position paper, arXiv:2312.04615.

## Demonstrated

- On 7 relational databases with temporal train, validation and test splits, a heterogeneous GraphSAGE over the primary-foreign-key graph (RDL) beats a single-table LightGBM on 11 of 12 entity classification tasks (Table 3; average test AUROC 75.83 against 63.66). The one reversal is rel-trial/study-outcome (LightGBM 70.09 plus or minus 1.41 against RDL 68.60 plus or minus 1.01).
- Every reported number is a mean and standard deviation over 5 training runs. The bolding rule "not statistically different" names no test, and no interval covers test-set sampling: which entities happen to fall in the test window.
- Assumptions behind the comparison: the test window is a fixed sample, rows are scored independently by AUROC, and the ranking of methods on that one window is the quantity of interest.
- The public leaderboard built on the same tasks (repository leaderboard/leaderboard.json at commit 19d50137) ranks 36 entries by the mean of 12 per-task test AUROCs, as single numbers with no interval. 28 entries cover all 12 classification tasks, and 27 of them link released prediction files (the Random baseline, issue 4, links none).

## Reproducible here

- The evaluator (relbench.submit.evaluate_task, which calls sklearn roc_auc_score after a strict key join) runs on CPU with pandas and scikit-learn.
- The hosted test labels for all 12 classification tasks total about 5.6 MB at Hugging Face revision 21d7284d (sha256 in environment/inputs.lock.json).
- Released predictions for all 27 entries were downloaded from their public submission issues (GitHub attachments and pinned Hugging Face commits), 279 MB in the shared cache.
- So the leaderboard can be re-scored exactly at the paper's full test scale, and any resampling analysis over test entities runs on the real predictions without retraining. Retraining RDL on rel-amazon, rel-event or rel-stack is out of reach on this laptop and is not needed for the question.

## Weakness

- Test rows are not independent. Each task stacks several evaluation timestamps, so one driver, user or study appears in many test rows, and two tasks on the same database (rel-f1 dnf and top3; rel-stack engagement and badge; rel-avito; rel-event) share entities. A row-level interval would be too narrow.
- Test sets differ in size by three orders of magnitude, from a few hundred rows (rel-event user-repeat, rel-f1 tasks) to several hundred thousand (rel-amazon user-churn). The leaderboard mean weights every task equally, so the smallest tasks drive the noise in the ranking.
- Neighbouring leaderboard entries are often close: the published means of ranks 2 to 13 span 0.7832 to 0.8024, twelve entries inside 0.0192 AUROC, and ranks 2 and 3 differ by 0.0001. Whether such gaps exceed test-sampling noise is not reported anywhere in the paper or on the leaderboard.
- The seed spread the paper reports (for example driver-dnf RDL plus or minus 0.27) measures training noise on a fixed test set; it says nothing about how far the AUROC would move on another draw of drivers.

## Prior work

- RelArena-alpha (Hayler, Hollmann et al., arXiv:2608.16319v3, Leskovec a co-author) reruns 21 entity tasks at a single seed and reports Elo ratings "with confidence intervals derived from bootstrapped battles" over per-task pairwise outcomes (Section 4). That resamples tasks, not test entities, so it measures task-mix uncertainty and treats each per-task win as exact.
- rel-f1-bench (github.com/MaelKri/rel-f1-bench, README read) compares LightGBM, TabPFN and the reference GNN on the three rel-f1 driver tasks with "a paired driver-level bootstrap (1,000 resamples)" and finds no significant difference. It covers one database, three methods it trained itself, and none of the leaderboard entries.
- General guidance exists for clustered error bars on benchmark items (Miller, arXiv:2411.00640) and for variance in ML benchmarks (Bouthillier et al., arXiv:2103.03098; Madaan et al., arXiv:2406.10229). None of these touch RelBench.
- Not found in the novelty search (IDEAS.md): an entity-clustered, paired analysis of the released predictions of every RelBench leaderboard entry on all 12 classification tasks.

## Outcomes

- Useful: a count, with a 95% interval method fixed in advance, of how many adjacent gaps in the published leaderboard order are larger than test-sampling noise, plus which paper claims (RDL against LightGBM per task) survive the same test. Either direction is useful: "most gaps resolve" tells the group the board can be read as ordered; "few resolve" tells them which places are ties.
- Tie: the count lands in the middle band set in PROTOCOL.md, so the board is partly ordered. That is still reported with the per-gap table.
- Failure: the re-scoring does not reproduce the published leaderboard numbers exactly, in which case the bootstrap is not run on that entry and the mismatch is the finding; or the design cannot resolve even a gap the paper calls clear (checked before the seal in the discriminating-power check).
