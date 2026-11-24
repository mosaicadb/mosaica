# Where an approximate k-NN query's time goes, by corpus size (recall 0.95)

LIMINAL (liminal ce07b42, the suite's vexact_py), one thread on core 11, unfiltered. Per index and query kind, at the psi whose mean recall@10 first reaches 0.95 in the suite's run of that index (`scale-size`, or `scale-size-pc2000` for 2,000 items per cluster); means over the kind's 100 queries. Counts from `explain_approx`; times from `profile_approx` (the library's own time-stamp-counter slots, second of two passes), whose phases are grouped below; `unprofiled` is `knn_approx` timed from Python (median of 5 per query, then the median and mean over queries). `other` is the whole query less the phases: query preparation, the first k items' scoring on the index path, candidate lists, allocation, the final sort, and work inside run_cluster no slot names. Produced by `profile_size.py` and `profile_size_report.py`.

## Text queries

| | 0.482M default | 9.65M default | 9.65M 2,000/cl |
|---|---|---|---|
| psi (suite's mean recall) | 5 (0.964) | 5 (0.957) | 5.5 (0.960) |
| suite's ms per query (median) | 0.643 | 1.99 | 2.38 |
| unprofiled us, median / mean | 587 / 840 | 1698 / 2736 | 2177 / 2509 |
| clusters in the index | 241 | 1,206 | 4,095 |
| clusters priced (spread) | 53.6 | 56.9 | 90.4 |
| clusters read | 46.6 | 49.9 | 83.4 |
| of which directly | 0.0 | 0.0 | 4.4 |
| of which on the index path | 46.6 | 49.8 | 79.0 |
| groups set up | 3.1 | 12.7 | 14.6 |
| rows touched | 95,829 | 395,269 | 207,152 |
| rows past the deterministic levels | 5,557 | 13,728 | 11,960 |
| stored vectors read | 5,567 | 13,746 | 12,526 |
| **profiled us per query (QUERY)** | **984** | **3254** | **2964** |
| centre scores (all clusters) | 7 (1%) | 36 (1%) | 119 (4%) |
| order: spreads, heap, stop, path choice | 80 (8%) | 134 (4%) | 254 (9%) |
| group setup | 28 (3%) | 181 (6%) | 206 (7%) |
| index-path cluster setup (open, level setup, tables) | 84 (8%) | 148 (5%) | 215 (7%) |
| index-path rows (init, decode, bounds, repack, compact) | 437 (44%) | 1685 (52%) | 1082 (37%) |
| stored vectors (f16 rows, direct and index path) | 231 (23%) | 730 (22%) | 780 (26%) |
| other | 117 (12%) | 340 (10%) | 308 (10%) |
| run_cluster unlabelled (in other) | 96 | 283 | 247 |
| per group set up, us | 9.0 | 14.3 | 14.1 |
| per index-path cluster, setup us | 1.8 | 3.0 | 2.7 |
| per row touched, index-path rows + stored ns | 7.0 | 6.1 | 9.0 |

## Image queries

| | 0.482M default | 9.65M default | 9.65M 2,000/cl |
|---|---|---|---|
| psi (suite's mean recall) | 4.5 (0.950) | 6 (0.965) | 5.5 (0.971) |
| suite's ms per query (median) | 0.172 | 1.09 | 0.766 |
| unprofiled us, median / mean | 153 / 184 | 1018 / 1414 | 674 / 896 |
| clusters in the index | 241 | 1,206 | 4,095 |
| clusters priced (spread) | 15.4 | 36.0 | 45.9 |
| clusters read | 8.4 | 28.9 | 38.9 |
| of which directly | 0.0 | 0.0 | 0.3 |
| of which on the index path | 8.4 | 28.9 | 38.5 |
| groups set up | 1.9 | 7.0 | 6.2 |
| rows touched | 18,407 | 265,319 | 116,617 |
| rows past the deterministic levels | 1,615 | 6,682 | 2,560 |
| stored vectors read | 1,626 | 6,706 | 2,614 |
| **profiled us per query (QUERY)** | **188** | **1698** | **1044** |
| centre scores (all clusters) | 7 (4%) | 34 (2%) | 113 (11%) |
| order: spreads, heap, stop, path choice | 18 (10%) | 72 (4%) | 103 (10%) |
| group setup | 16 (8%) | 83 (5%) | 70 (7%) |
| index-path cluster setup (open, level setup, tables) | 12 (7%) | 68 (4%) | 79 (8%) |
| index-path rows (init, decode, bounds, repack, compact) | 71 (38%) | 944 (56%) | 444 (43%) |
| stored vectors (f16 rows, direct and index path) | 39 (20%) | 289 (17%) | 110 (10%) |
| other | 26 (14%) | 208 (12%) | 125 (12%) |
| run_cluster unlabelled (in other) | 17 | 169 | 82 |
| per group set up, us | 8.4 | 11.9 | 11.3 |
| per index-path cluster, setup us | 1.5 | 2.4 | 2.1 |
| per row touched, index-path rows + stored ns | 6.0 | 4.6 | 4.7 |

