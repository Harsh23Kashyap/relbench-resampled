# IDEAS

## Candidates

1. Entity-clustered paired bootstrap of every leaderboard entry on all 12 classification tasks: count the adjacent gaps in the published board order whose 95% interval excludes zero. Mechanism: repeated entities and small test windows make the per-task AUROC noisy, and the equal-weight mean inherits the noise of the smallest tasks. Cost: numpy on released predictions, no retraining. Consequence: tells the group which leaderboard places are ties.
2. Per-task test of the paper's headline claim with the released reference runs: GNN (issue 380) against LightGBM (issue 390) on each of the 12 tasks, entity-clustered and paired, including the rel-trial/study-outcome reversal. Mechanism: the same as 1, applied to the paper's own comparison. Cost: a subset of 1.
3. Row-level against entity-clustered intervals on the same pairs: how many gaps look resolved only when the repeated entities are wrongly treated as independent. Mechanism: within-entity correlation across timestamps. Cost: a second bootstrap pass.
4. Test-window shift stress test: re-score each entry on the first and last halves of the test timestamps and check whether the per-task ranking is stable over time. Mechanism: temporal drift inside the test window. Cost: small, but the halves are smaller still, so it can only find large effects.
5. Minimum test size per task: from the clustered variance, the number of test entities a task would need for the median adjacent gap to resolve at 80% power. Mechanism: variance scales with one over the number of clusters. Cost: arithmetic on the outputs of 1.
6. Re-weighting the board mean by inverse variance and checking how much the ranking changes. Mechanism: the equal-weight mean overweights noisy tasks. Cost: small, but it proposes a new leaderboard rule, which is a design opinion more than a finding.
7. Seed rerun of the reference GNN on rel-f1 to put training-seed spread and test-sampling spread side by side on one task. Mechanism: separates the two variance sources the paper conflates. Cost: CPU training, hours per seed set, one database only.

## Novelty check

Searched on 2026-12-09 for about 10 minutes: arXiv API by identifier and title, the RelBench leaderboard README, raw GitHub READMEs. Closest work:

- RelArena-alpha, TabPFN-Rel and RPI (Hayler, Hollmann et al., arXiv:2608.16319v3, https://arxiv.org/abs/2608.16319). Source read for uncertainty statements. Elo ratings over 21 tasks at a single seed, "with confidence intervals derived from bootstrapped battles" from per-task pairwise outcomes. It resamples tasks, not test entities, and reruns methods rather than scoring the leaderboard's released predictions. Does not do idea 1, 2 or 3.
- rel-f1-bench (https://github.com/MaelKri/rel-f1-bench, README read). A paired driver-level bootstrap with 1,000 resamples over three methods it trained on the three rel-f1 driver tasks; reports every difference as not significant and notes driver-top3 has only 14 positive drivers. Closest in mechanism to idea 1, but on one of seven databases, with no leaderboard entries and no board-level ranking.
- Miller, "Adding Error Bars to Evals" (arXiv:2411.00640, https://arxiv.org/abs/2411.00640). Clustered standard errors and paired differences for language model evaluations. The method family idea 1 uses; no relational benchmark.
- Bouthillier et al., "Accounting for Variance in Machine Learning Benchmarks" (arXiv:2103.03098, https://arxiv.org/abs/2103.03098). Data sampling variance against seed variance across five deep learning tasks. Supports idea 7's framing; no RelBench.
- Madaan et al., "Quantifying Variance in Evaluation Benchmarks" (arXiv:2406.10229, https://arxiv.org/abs/2406.10229). Seed variance and monotonicity for LLM benchmarks. Not clustered and not relational.
- RelBench v2 (Gu, Ranjan et al., arXiv:2602.12606v2, https://arxiv.org/abs/2602.12606). Abstract read only: adds datasets and autocomplete tasks; it does not state an interval method for the original leaderboard. The body was not searched, so this is a partial check.

Result: ideas 1, 2 and 3 are not covered by any of these. Idea 1 differs from RelArena-alpha by resampling test entities instead of tasks, and from rel-f1-bench by covering all 12 tasks and every released leaderboard entry.

## Chosen hypothesis

Idea 1, with ideas 2, 3 and 5 as secondary measures computed from the same resamples.

Hypothesis: once test entities are resampled as clusters (one draw per entity, shared across tasks on the same database and across all entries, so comparisons are paired), at most half (13 or fewer) of the 26 adjacent gaps in the published leaderboard order (27 entries with released predictions, ranked by mean AUROC over 12 tasks) have a 95% percentile interval for the difference in mean AUROC that excludes zero.

Mechanism link: the noise in a per-task AUROC grows with the number of repeated rows per entity and shrinks with the number of distinct entities; the board mean gives each task one twelfth of the weight regardless of its size. Predicted pattern if the mechanism holds: unresolved gaps cluster where published gaps are smallest (ranks 2 to 13), and the row-level bootstrap (idea 3) resolves more gaps than the clustered one.

Outcomes that can be told apart, fixed now:
- 20 or more of 26 gaps resolved: the board order is reliable as published; the hypothesis is rejected.
- 13 or fewer resolved: the hypothesis is supported; the board should be read in tiers.
- 14 to 19 resolved: partly ordered; reported as such with the per-gap table.
