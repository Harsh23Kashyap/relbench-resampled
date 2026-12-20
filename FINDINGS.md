# Findings

Subject: the RelBench classification leaderboard (Robinson et al., "RelBench: A Benchmark for Deep Learning on Relational Databases", NeurIPS 2024 Datasets and Benchmarks, arXiv:2407.20060), re-scored from the released prediction files of every entry and resampled over test entities, plus a sealed retrain of the reference rel-f1 GNN. Evidence labels follow each paragraph. Fix round 1 (15 Dec 2026) added the post hoc re-analyses of panel ruling 1 and the sealed retrain of AMENDMENT-2. Sentences that changed are listed under Errata.

## New results in fix round 1

### AMENDMENT-2: the released driver-top3 file is the outlier, not the paper

AMENDMENT-2.md was locally hash-sealed at 15:01:16 +05:30 on 15 Dec 2026 (results/amendment-2-freeze.json), before any endpoint seed ran. It retrains the reference rel-f1 GNN (relbench examples/gnn_entity.py at commit 19d50137, unmodified default flags, which equal the paper's Table 9 node-classification settings) on driver-top3, with driver-dnf as the positive control. Each task gets 20 training seeds (0 to 19), plus seed 42, the released run's seed, which is reported apart. That is 20 training runs per task against the paper's 5. All 42 calls finished with exit 0 in 7,326.7 s on CPU (Apple M4 Pro), peak resident memory about 5.3 GB. Source: results/extension/a2-main/summary.json, results/extension-run-a2-main.json. Label: actual local execution, second implementation, clean rerun.

All numbers are AUROC times 100.

| Task | 20-seed mean (95% t interval) | Seed SD | Paper (Table 6) | Released file | Seeds at or below the released file |
|---|---|---|---|---|---|
| rel-f1/driver-top3 | 77.33 (76.22 to 78.43) | 2.36 | 75.54 plus or minus 0.63 | 68.01 | 0 of 20 |
| rel-f1/driver-dnf (control) | 72.57 (71.97 to 73.17) | 1.29 | 72.62 plus or minus 0.27 | 72.61 | 12 of 20 |

- driver-top3: the seed mean lies 1.79 points above the paper's mean, and its interval lies wholly above 75.54, so the sealed outcome rule reads "above the paper". The lowest of the 20 seeds is 73.21 and the highest 83.24. The released leaderboard file (issue 380, 68.01) sits 9.32 points below the seed mean, 3.95 seed SDs, and below every seed. These are descriptive distances, not a test.
- driver-dnf, the positive control: the seed mean is 0.05 points below the paper and its interval contains 72.62 ("consistent with the paper"). The released file sits inside the seed spread, 0.04 points from the seed mean.
- Seed 42 under the default flags gives 80.60 on driver-top3, 12.59 points above the released file (prediction correlation 0.85 over 726 rows), and 72.83 on driver-dnf, 0.22 points from it (correlation 0.98 over 702 rows). Neither CPU rerun reproduces its released file exactly, so seed 42 alone does not regenerate the leaderboard file.

Reading. The sealed reading list in AMENDMENT-2 named four outcomes; this one (control consistent, driver-top3 above) is not among them, and the nearest sealed reading ("both consistent: the leaderboard file is a low draw") does not fit, because 0 of 20 seeds reach the file's value. The run shows that the current example code on the hosted labels reaches and passes the paper's driver-top3 number, and reproduces the paper's driver-dnf number, while the released driver-top3 file falls outside the retrain's seed range. The gap found in the reproduction therefore sits in that one released file, not in the paper's Table 6. How that file was produced (code version, flags, label version at submission time, hardware, checkpoint choice) is untested here and is a question for the authors. The run used the November 2026 example (relbench 3.1.0) on CPU, so the 1.79-point excess over the paper is a difference between separately run configurations and is not read causally.

An outside retrain agrees: rel-f1-bench (github.com/MaelKri/rel-f1-bench, README as of its latest commit, 9 Nov 2026) reports the reference GNN at 0.763 plus or minus 0.025 on driver-top3 and 0.729 plus or minus 0.019 on driver-dnf over 10 seeds on a GPU. It does not discuss the released leaderboard file.

One scale for the two spreads (descriptive): the training-seed SD is 2.36 on driver-top3 and 1.29 on driver-dnf, 3.7 and 4.8 times the paper's 5-run SDs. The released file's test-entity SD from the sealed clustered bootstrap (primary Monte Carlo stream) is 7.90 and 4.75, 3.3 and 3.7 times the training-seed SD. On these two 42-driver tasks, which test drivers fall in the window moves one model's AUROC more than the training seed does. Source: results/findings-derived-a2.json (scripts/derive_a2.py). Label: authored diagnostic.

Checks: a second implementation (validate/validate_amendment2.py, imports nothing from src/ or scripts/) recomputed every per-seed AUROC from the prediction CSVs with sklearn and the summary from those: 724 of 724 checks passed, and 15 of 15 planted corruptions were rejected (reordered seeds, changed scores, membership changes, label flips, a pre-cutoff row, an appended byte, a changed outcome string, a changed receipt return code). Source: results/amendment-2-validation.json. A clean rerun of seeds 0, 1 and 42 on both tasks, in a fresh venv outside environment/ built from the lock file with the package cache off and a new empty graph cache, matched with 0 differences, and all 6 prediction files were byte-identical; the venv and graph cache were deleted after. Source: results/rerun-a2.json. Label: clean rerun.

### Driver-top3 read-out across all 27 entries

With no retraining, 20 of the 27 released entries score at or above the paper's RDL mean of 75.54 on rel-f1/driver-top3, and the highest is 93.79 (MoREGT). So the hosted labels at revision 21d7284d do not hold every entry below the paper's number. The two entries that have a Table 6 counterpart both sit low: the GNN at 68.01 against 75.54 plus or minus 0.63 (a 7.53-point gap, 11.95 times the paper's between-run SD) and LightGBM at 64.93 against 73.92 plus or minus 5.75 (8.99 points, 1.56 SD). The 7 entries below 75.54 are 4 baselines (Majority 50.00, Entity Median 62.03, Entity Mean 70.37, LightGBM 64.93), the GNN, GNN + LightGBM (72.48) and LEDGER (73.86). With AMENDMENT-2, this makes label drift an unlikely explanation for the GNN gap on this task; the LightGBM file was not retrained, so its gap stays unexplained. Source: results/findings-derived-r1.json (driver_top3_readout), from results/extension/a1-main/rescoring.json. Label: authored diagnostic, post hoc.

### Why the clustered and row-level counts agree

Ten of the 12 classification tasks have one evaluation timestamp and one test row per entity, so an entity cluster is a single row and the two bootstraps resample the same thing. Only rel-f1/driver-dnf (702 rows, 42 drivers, 29 timestamps) and rel-f1/driver-top3 (726 rows, 42 drivers, 30 timestamps) repeat entities. On those two tasks the clustered SD is a median 1.95 and 2.73 times the row-level SD across entries; on the other 10 tasks the median ratio lies between 0.99 and 1.02. So the two bootstraps differ on 2 of the 12 tasks in the board mean, which is consistent with both resolving 7 of 26 board gaps. Source: results/findings-derived-r1.json (per_task). Label: authored diagnostic, post hoc.

| Task | Test rows | Entities | Rows per entity | Median clustered/row SD |
|---|---|---|---|---|
| rel-amazon/user-churn | 351,885 | 351,885 | 1.00 | 1.00 |
| rel-amazon/item-churn | 166,842 | 166,842 | 1.00 | 0.99 |
| rel-avito/user-visits | 36,129 | 36,129 | 1.00 | 1.02 |
| rel-avito/user-clicks | 47,996 | 47,996 | 1.00 | 1.00 |
| rel-event/user-repeat | 246 | 246 | 1.00 | 1.00 |
| rel-event/user-ignore | 1,958 | 1,958 | 1.00 | 1.00 |
| rel-f1/driver-dnf | 702 | 42 | 16.71 | 1.95 |
| rel-f1/driver-top3 | 726 | 42 | 17.29 | 2.73 |
| rel-hm/user-churn | 74,575 | 74,575 | 1.00 | 0.99 |
| rel-stack/user-engagement | 88,137 | 88,137 | 1.00 | 1.01 |
| rel-stack/user-badge | 255,360 | 255,360 | 1.00 | 1.00 |
| rel-trial/study-outcome | 825 | 825 | 1.00 | 1.00 |

### Simultaneous intervals and gap classes

Over all 351 entry pairs, simultaneous 95% intervals (max-|t| over the 10,000 primary resamples, critical value 3.67) separate 240 pairs. Among the 26 adjacent gaps, 5 stay separated simultaneously: rank 1 over rank 2, rank 3 over rank 4, rank 16 over rank 17, rank 23 over rank 24 and rank 26 over rank 27. The two baseline gaps on either side of LightGBM (gaps 24 and 25) lose separation, as they did under Holm. Classified by their per-gap 95% intervals, the 26 adjacent gaps are 7 separated, 1 equivalent (ranks 2 and 3, inside plus or minus 0.005, a tolerance this study chose) and 18 indeterminate. Rank intervals for every entry are in endpoints.json (rank_intervals). The stacking used here reproduces the sealed per-gap interval ends within 3.2e-16. Source: results/findings-derived-r1.json (simultaneous, adjacent_classes). Label: authored diagnostic, post hoc.

## Primary result of the sealed study

The estimand: for each pair of entries, the difference in board-mean AUROC on new target entities drawn from the same test regime, with each entry's released prediction file held fixed. It omits training-seed spread, shared dependence within a race, event or time window, and any change of test period.

With test entities resampled as clusters (one draw per entity, shared by every entry and by every task on the same database, 10,000 resamples), 7 of the 26 adjacent gaps in the published board order have a 95% interval that excludes zero. Read with the rank intervals, this is a partially resolved adjacent ordering, not a set of ties: an indeterminate gap means the test window cannot order the two entries, and only the ranks 2 and 3 pair passes the equivalence test. Source: results/extension/a1-main/endpoints.json, primary. Label: actual local execution, second implementation, clean rerun.

Where the separated gaps sit:

- Rank 1 against rank 2: Kapso (Leeroo Team) leads amityai-lbm-v0.2 by 0.0094 board-mean AUROC (95% 0.0052 to 0.0136). Kapso ranks first in 10,000 of 10,000 resamples.
- Ranks 2 to 23 (the 22 learned entries behind the leader): 2 of 21 adjacent gaps resolve. They are reldfs-v4 over reldfs-v3 (ranks 3 and 4, 0.0070, 95% 0.0055 to 0.0084) and reldfs over RDB-PFN (ranks 16 and 17, 0.0235, 95% 0.0124 to 0.0333).
- The last 4 gaps, from the GNN at rank 23 down through Entity Mean, LightGBM, Entity Median and Majority, all resolve per gap.
- The 7 separated gaps cut the 27 entries into consecutive runs of 1, 2, 13 and 7 entries, then 4 single baselines. A run is descriptive and is not a tie: inside the run of 13, the entry at rank 4 (95% rank interval 4 to 7) and the entry at rank 16 (14 to 16) are separated by their rank intervals.
- The one practical tie: amityai-lbm-v0.2 and reldfs-v4 at ranks 2 and 3 differ by 0.0002 (95% -0.0038 to 0.0046), and the whole interval lies inside plus or minus 0.005.

Cohort: 27 entries. The board lists 28 entries that cover all 12 classification tasks; the Random baseline (issue 4) links no prediction file. No entry was excluded by the re-scoring rule.

## Reproduction

The released files reproduce the leaderboard exactly. The second implementation recomputed all 324 published AUROCs (27 entries by 12 tasks) with sklearn from the raw zips and test labels; on that path the largest difference was 0 (the package's own AUROC path differs by 1 unit in the 16th digit). The two reference runs used as the reproduction target: the released GNN scores 0.7260674376616405 on rel-f1/driver-dnf and the released LightGBM 0.6885450340827916 on rel-trial/study-outcome, both identical to leaderboard.json. Source: results/amendment-1-validation.json, results/baseline/baseline.json. Label: released-output replay.

Against the paper's Table 6 (5-run means), 5 of 6 development values lie within 3 of the paper's SDs. The exception is the released GNN on rel-f1/driver-top3: 68.01 against 75.54 plus or minus 0.63, a 7.53-point gap, 11.95 times the paper's between-run SD. The ratio is descriptive. AMENDMENT-2 above shows that 20 retrains of the same example land at 77.33 (95% 76.22 to 78.43), so the current example exceeds the paper's reported mean and the released file is below every observed seed; what produced that file is untested. The 3 SD test is weak for LightGBM here, where it passes an 8.99-point gap because the paper's SD is 5.75. Source: BASELINE_FIDELITY.md, results/findings-derived-r1.json, results/findings-derived-a2.json.

## Control beside it

For the retrain, the control is driver-dnf: the same 20 seeds give 72.57 (95% 71.97 to 73.17) against the paper's 72.62, and 12 of 20 seeds fall at or below the released file, so the pipeline reproduces on the task where the released file agrees with the paper.

For the sealed bootstrap study, the row-level paired bootstrap, which treats every test row as independent, also resolves 7 of 26 board gaps. The protocol predicted that the row-level control would resolve more. The per-task table explains the agreement: 10 of 12 tasks have one row per entity, so the two bootstraps differ only on the two rel-f1 tasks. Per task, across the 312 adjacent pairs (26 per task), the row-level bootstrap resolves 100 and the clustered one 95. Source: endpoints.json (board_gaps_row_resolved, task_gaps_resolved, task_gaps_row_resolved), results/findings-derived-r1.json. Label: actual local execution.

On rel-f1/driver-dnf, the task with the fewest entities (702 test rows from 42 drivers), the GNN's AUROC has a clustered resampling SD of 0.048 and a row-level one of 0.021. The paper's 5-run training SD for RDL on that task is 0.27 points (0.0027 AUROC), about 18 times smaller. These are two different sources of spread, one released run against five paper runs, and the ratio describes this task only. AMENDMENT-2 now measures the training-seed SD for that model on that task directly (1.29 points over 20 seeds), and the test-entity SD is 3.7 times it. Source: results/findings-derived.json, results/findings-derived-a2.json. Label: authored diagnostic.

## Secondary results

- Holm-adjusted over the 26 board gaps: 5 resolve. The two baseline gaps Entity Mean over LightGBM (0.0273, 95% 0.0019 to 0.0540) and LightGBM over Entity Median (0.0362, 95% 0.0092 to 0.0602) drop out.
- Excluding every gap that involves the two development entries (GNN and LightGBM, used before the seal): 4 of 22 resolve.
- Monte Carlo stability: the primary count is 7 at each of the 5 further resampling streams (2,000 resamples each). These streams vary the resampling only, not training. No resample of any task had a single label class, so every interval uses all 10,000 resamples.
- GNN minus LightGBM per task, with the released reference runs: 8 of 12 tasks resolve in the GNN's favour. Four do not: rel-event/user-repeat (-0.0036, 95% -0.0905 to 0.0816), rel-f1/driver-dnf (0.0006, 95% -0.0764 to 0.0817), rel-f1/driver-top3 (0.0308, 95% -0.1836 to 0.2756) and rel-trial/study-outcome (-0.0192, 95% -0.0525 to 0.0138). On study-outcome the paper reports LightGBM ahead (70.09 against 68.60); the released runs point the same way and the interval includes zero. An unresolved task is not a reversal of the paper's claim; these single released runs cannot separate the two methods on that test set.
- Hypothesis pattern: the protocol predicted unresolved gaps would concentrate among ranks 2 to 13. Of the 11 gaps inside ranks 2 to 13, 1 resolves; of the other 15 gaps, 6 resolve. Descriptive, no interval.

## What failed

- The first sealed run (results/extension/main) crashed after the input check and re-scoring, before any bootstrap draw, with a KeyError in the job-ordering line. AMENDMENT-1.md, sealed before any cohort draw existed, replaced only that row. Each job's random stream depends only on seed, database and mode, so the job order cannot change a draw. The failed run and its record are kept.
- The predicted pattern "row-level resolves more gaps than clustered" did not appear at board level (7 and 7), for the reason in the per-task table.
- AMENDMENT-2's sealed reading list did not name the outcome that occurred (control consistent, driver-top3 above the paper). The reading given above is written after the result and is labelled so.
- AMENDMENT-2 assumed about 60 s per call; driver-dnf took about 240 to 270 s, so the run took 7,326.7 s rather than the planned 1.5 to 2 hours. No seed failed or was retried.
- Seed 42 on CPU does not regenerate either released file.

## Checks on the result

- Second implementation of the bootstrap study (validate/validate_extension.py, imports nothing from the analysis code): all endpoints recomputed from raw files and stored draws, equal within 1e-12. Input hashes: 31 of 31 label files, 27 of 27 zips, 28 of 28 issue pages and the leaderboard file match the lock file.
- Planted corruptions in that study: 9 of 9 rejected. One limit: a common shift of 0.01 on every entry of one task leaves every paired difference unchanged, so only the centring check catches it, and on a high-variance task such as rel-f1/driver-dnf it would pass. A shuffled-row control was accepted, as it should be.
- A second bootstrap written separately (2,000 resamples, its own stream) on rel-event, rel-f1 and rel-trial matches the stored clustered SDs: median ratio 1.001 over 128 entry-task cells (range 0.964 to 1.037). Those 5 tasks hold 135 cells; the 7 missing cells equal the 7 cells whose stored row-level SD is 0 (constant predictions), where a ratio is undefined. The second bootstrap's exclusion rule was not re-read.
- Clean rerun of the bootstrap study in a fresh environment built from the lock file with the package cache off: every field of endpoints.json, rescoring.json and input-check.json and all 49 draw files match the first run byte for byte, 0 differences (results/rerun.json). Label: clean rerun.
- AMENDMENT-2: 724 of 724 checks and 15 of 15 corruptions rejected by its second implementation; clean rerun of 3 seeds on 2 tasks matched with 0 differences (see above).

## Implications for the authors

- The released rel-f1/driver-top3 GNN file (issue 380, 68.01) is below all 20 retrains of the current example (73.21 to 83.24), while the retrain mean of 77.33 passes the paper's 75.54. If that file is the reference row the leaderboard shows for RDL, the row understates the method on this task by about 9 points. The released LightGBM file is also low here (64.93 against 73.92). A check of how both reference files were produced would settle it.
- Kapso's first place holds in 10,000 of 10,000 resamples and under simultaneous intervals. Below it, the board's adjacent order is partially resolved: 5 of 26 adjacent gaps survive simultaneous inference over 351 pairs, and ranks 2 to 23 hold 2 separated gaps out of 21.
- On the two 42-driver rel-f1 tasks, the test-entity SD of one model is 3.3 to 3.7 times its training-seed SD, so a per-task interval there needs entity clusters, and 5-run SDs alone understate how far one run can sit from another on a new window. On the other ten classification tasks, every test row is a distinct entity, so a row bootstrap is the same as a clustered one.
- GNN against LightGBM, with the released single runs, separates on 8 of 12 tasks.

## Limits

- The bootstrap intervals cover one source of uncertainty: which entities fall in the fixed test window. They do not cover training-seed spread, because each released entry is a single run. AMENDMENT-2 measures training-seed spread for one model on two tasks only; how seed spread would change the board count is not measured.
- AMENDMENT-2 used the November 2026 example code and the currently hosted labels on CPU; it does not recreate the 2024 code, the data at submission time or GPU numerics. The excess over the paper (1.79 points) and the gap to the released file are differences between separately run configurations and carry no causal reading. Twenty seeds give a t interval for the seed mean; the seed distribution's shape is not modelled.
- Power: before the seal, the lower bound on the clustered board SD gave an 80% minimum detectable effect of at least 0.0326 for the GNN and LightGBM pair, and 3 of 26 published gaps exceed it. A lower bound on SD gives only a lower bound on the MDE, so this does not show the design can resolve any given gap. In the calibration on driver-dnf, clustered power was 13.3% and 27.3% for planted gaps of 0.041 and 0.084. A count of 13 or fewer was likely before any data were seen.
- "Resolved" is a 95% statement per gap. The primary count is not adjusted; Holm gives 5 and simultaneous max-|t| over 351 pairs gives 5 adjacent gaps. The adjacent pairs come from an order built on the same test labels, so per-gap intervals are not selection-aware; the simultaneous intervals are.
- The board mean weights each of the 12 tasks equally, as the leaderboard does. No other weighting was tested, and no variance decomposition by task was run.
- Classification board only, test split only, hosted labels at one revision (Hugging Face stanford-star/relbench-v1, 21d7284d) and leaderboard.json at relbench commit 19d50137. Entries added later are not covered.

## Novelty search (12 works)

Read in full or by the relevant sections this round: RelBench v2 (Gu, Ranjan et al., arXiv:2602.12606v2, ICLR 2026 DATA-FM workshop) full text extracted and searched for bootstrap, confidence, interval, resampling, uncertainty, statistical and p-value: none occurs, and its results tables report means and SDs over 5 runs (appendix D.1); it adds rel-f1 tasks (driver-position, driver-circuit-compete) and does not revisit driver-top3 or the leaderboard files. RelArena-alpha (arXiv:2608.16319v3), the sections on Elo, shared evaluation tooling, per-task results and the comparison against self-reported results: a single-seed rerun of 21 tasks whose Elo intervals come from "bootstrapped battles" over per-task outcomes, so each per-task score is treated as exact; it compares reruns with self-reported numbers per method (RelGNN, RelGT, TabPFN-Rel) but not the leaderboard's released files.

Carried from the earlier search: RelBench (arXiv:2407.20060, 5-run mean and SD on a fixed test set); rel-f1-bench (README re-read at its 9 Nov 2026 state: a 10-seed GPU retrain of the reference GNN, 0.763 plus or minus 0.025 on driver-top3, and a paired driver-level bootstrap with 1,000 resamples over three methods it trained, on three rel-f1 tasks); Miller, arXiv:2411.00640 (clustered error bars for evals); Bouthillier et al., arXiv:2103.03098 (data sampling against seed variance); Madaan et al., arXiv:2406.10229 (seed variance in LLM benchmarks).

Abstracts read this round: Fey et al., Relational Deep Learning, arXiv:2312.04615 (position paper; no evaluation-uncertainty method in the abstract); Chiang et al., Chatbot Arena, arXiv:2403.04132 (ratings from pairwise human votes); Erickson et al., TabArena, arXiv:2506.16791 (a maintained tabular leaderboard; RelArena-alpha cites its tooling for bootstrapped Elo); Card et al., arXiv:2010.06595 (statistical power of small test sets in NLP); Khalaf et al., arXiv:2602.21297 (robust aggregation of pairwise preferences into leaderboards).

Narrowed claim. The 10-seed retrain itself is not new: rel-f1-bench already reports one that agrees with the paper. What none of the 12 works does: (1) entity-level paired resampling of every released entry on the RelBench classification board, with rank intervals and simultaneous intervals; (2) placing the released leaderboard GNN file on driver-top3 against a sealed 20-seed retrain distribution (0 of 20 seeds at or below it) with a positive control. Five of the 12 were checked by abstract only, so a method in their bodies could be missed.

## Errata for sealed and earlier sentences

Sealed files are not edited; these corrections supersede the quoted sentences.

- PROTOCOL.md Methods, "6 bootstrap seeds in all, one more than the paper's 5 training runs": these are 6 Monte Carlo streams over fixed predictions. Zero training seeds were varied by the sealed bootstrap analysis, and the comparison with the paper's 5 runs is withdrawn. The bar's "more seeds than the paper" is met only by AMENDMENT-2's 20 fresh training runs per task.
- PROTOCOL.md Analysis plan, "(half of one AUROC point, the rounding the paper's tables use)": the paper's tables print AUROC times 100 to two decimals. Plus or minus 0.005 is this study's own chosen practical tolerance.
- PROTOCOL.md Analysis plan, "so the design can show the paper's headline ordering": withdrawn; a lower bound on SD gives only a lower bound on the MDE (see Limits).
- PROTOCOL.md Primary endpoint and the earlier FINDINGS.md and CLAIMS.md C4, the "tiers" reading: replaced by a partially resolved adjacent ordering with 7 separated, 1 equivalent and 18 indeterminate gaps.
- GAP.md Outcomes, "'few resolve' tells them which places are ties": an unresolved gap is not a tie; only the ranks 2 and 3 gap passes the equivalence test.
- GAP.md, the ranks 2 and 3 gap printed as 0.0001: the value is 0.00017, 0.0002 at four decimals.
- GAP.md Weakness, "Each task stacks several evaluation timestamps": true for the two rel-f1 tasks only (29 and 30 timestamps); the other 10 tasks have one timestamp and one row per entity.
- GAP.md Weakness, "the smallest tasks drive the noise in the ranking": untested, withdrawn.
- GAP.md Demonstrated, "rows are scored independently by AUROC" as an assumption of the paper: the paper states no sampling model; the row-independence assumption belongs to the row-level control here.
- BASELINE_FIDELITY.md, "The other 10 tasks": 3 of 12 tasks were in the development slice, so 9 tasks lie outside it, not 10.
- Earlier FINDINGS.md and C17, "0.6801 against 75.54 plus or minus 0.63, 12.0 standard deviations" and "This is a difference in setup": the scales are now matched (68.01 against 75.54), the ratio 11.95 is descriptive, and AMENDMENT-2 locates the gap in the released file; its cause is untested.
- Earlier FINDINGS.md Limits, "Adding seed spread would widen intervals, so the count of resolved gaps is not expected to rise": cut.
- IDEAS.md and GAP.md on rel-f1-bench: they omit that its README reports a 10-seed retrain of the reference GNN (0.763 plus or minus 0.025 on driver-top3). The novelty claim above is narrowed accordingly.
- AMENDMENT-2.md Run names, "the 42 calls take about 1.5 to 2 hours": they took 7,326.7 s (about 2.0 hours), with driver-dnf calls about 4 times longer than assumed.

## Unrun

- Retraining the released LightGBM reference on driver-top3 (64.93 against 73.92); not in any sealed protocol.
- Recreating the 2024 code and the labels at submission time to test how the issue-380 driver-top3 file was produced.
- Reading the bodies of the 5 works checked by abstract only (arXiv:2312.04615, 2403.04132, 2506.16791, 2010.06595, 2602.21297).
- The regression and recommendation boards, and an analytic clustered DeLong variance as a cross-check of the bootstrap.
- Deleting environment/gnn/.venv before the public release (rebuilds with `uv sync --frozen --project environment/gnn`); left for the handoff stage.
