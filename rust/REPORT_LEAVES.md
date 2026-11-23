# Leaves (rule 2 of `hierarchy/layered.md`), phase 1: up to 2M rows

Branch `research/leaves` (worktree `liminal-leaves`), on liminal `ce07b42`. Timed 2026-11-23 on the Ryzen 9 5900X
(WSL2, AVX2), one query thread pinned to core 11, builds on other cores. Results and scripts: `results/leaves/`
(`tables-*.txt` are the tables below with every psi point; `scripts/suite.patch` is the suite copy's change against
`vexact-comp/bench/suite`).

## The answer

At 1M to 2M rows, leaves do not beat plain 2,000-row clusters for approximate k-NN. They do beat the large parents
they sit in, by about two times, and they cost the exact and threshold queries nothing.

- **Against the parents they split** (8,000 or 16,000 rows): unfiltered, the time to reach recall 0.9 or 0.95 falls
  by 1.4 to 3.4 times. Under 25% filters it falls by 0.95 to 1.5 times, so on LAION random-25 in 8,000-row parents
  leaves gain nothing. One exception: on image queries at recall 0.99 at 2M, leaves in 8,000-row parents are slower
  than the parents themselves.
- **Against plain 2,000-row clusters at the same N**, to reach recall 0.9 to 0.95:
  - unfiltered, leaves take 1.05 to 1.5 times as long in 8,000-row parents, and 1.15 to 2.2 times in 16,000-row
    ones;
  - under random-25 they take 1.6 to 1.9 times as long, and under region-25 1.07 to 1.4 times;
  - at recall 0.99 the range is 0.92 to 3.3 times;
  - under 1% filters they take 1.1 to 1.4 times as long, where the parents themselves were at par or faster.
- **Exact k-NN and threshold queries**: runs inside a cluster cost nothing measurable (within ±5% of the parents
  without leaves, both ways). The parents themselves are 0 to 10% faster than 2,000-row clusters unfiltered. They are
  13 to 26% slower under region-25, which is the gap the scope addition asked about. The leaf cut (support bounds per
  leaf) does not close that gap.
- **Build and size**: leaves add 1 to 6 s to an encode of 13 to 33 s (5 to 24%), and about 5 MB per 1M rows of 512
  dimensions (0.25% of the index). The fit is unchanged.

So the case for leaves rests on scale. The cluster cap and centre scoring are not yet costs at 1M to 2M. At 1M to 2M,
the cost of nesting is larger than what leaves save:
- a leaf cannot cross its parent's boundary;
- a leaf's rows are coded about the parent's centre.

Phase 2 (4.82M, 9.65M) is where the comparison can turn, because there plain 2,000-row clusters start paying for
their number.

## What was built

**Storage (`v2/leaf.rs`, `BuildOptions::leaves`, the bindings' `leaves=2000`).**
- Each cluster is split by k-means (k-means++ seeding, at most 20 Lloyd iterations, on its f16 rows in key order)
  into round(S / 2,000) leaves.
- Its rows are stored ordered by (leaf, key), so each leaf is a contiguous key-sorted run. Codes, keys,
  per-cluster records, groups and W2 forms stay the cluster's.
- Each leaf stores:
  - an int8 centre (its rows' mean, held as int8 times a scale, as the fit stores cluster centres);
  - its order state about that centre (radius, 16 directions and their variances), computed as a cluster's;
  - its support bounds against the index's anchors (`leaf_*.bin`).
- Saved and opened with the index. In the build key and the cost model's cache key only when set, so an index
  without leaves is bit-identical to `ce07b42`: the four reference-hash tests give the same hashes as the base on the
  same fixture.

**Approximate k-NN (`Adaptive::knn`, generalised to units).**
- The k-NN reads units: leaves, or clusters when there are none.
- With leaves, the stream holds the clusters. When a cluster leaves the stream, it is expanded: its leaves' int8
  centres are scored, their visible rows counted, and those with a visible row join the stream.
- From there the existing machinery runs unchanged on leaves: the window of 8, sigma pricing, the order key and stop
  rule, the direct/index choice by the measured costs, and the W2 level width.
- The cost model (`measure`) times reads of leaves.
- A leaf on the index path is read with its parent's tables and sorted range (`KnnReader::visit_span`).
- The W2 width uses the parent's sigma, because the leaf's codes are the parent's.

**Exact and threshold queries.**
- The parent stays the unit. The cut is computed once; its sorted range is searched in each run (`q::Pre::Runs`),
  and all runs' candidates go through the level kernel in one call. This is layout (c) of `subclusters.md`.
- `KnnReader::visit` on a whole cluster reads its runs one after another.

**The leaf cut (`Plan::leaf_cut`, the scope addition's part 2).**
- Before a leaf's sorted range, its own support bounds decide it wholly out or wholly in, as `support_pre` decides a
  cluster.
- This stays certified: the bounds are the max and min of x·anchor over the leaf's rows, rounded outward, exactly as
  the clusters' are.

**Tests.** `cargo test --release --lib`: 129 passed, 4 failed, 17 ignored.
- The 4 failures are `synth4k_reference_hashes`, `knn2_fast_is_unchanged`, `the_exact_paths_are_unchanged` and
  `the_constants_change_the_answer_only_through_a_sigma_and_the_moments`. They fail identically on `ce07b42` with the
  same fixture (the same hashes and the same "0 clusters on the index path"). The cause is that
  `testdata/synth4k` had to be regenerated with today's `make_synth.py` and numpy; they are not caused by leaves.
- New tests:
  - `leaf::tests::split_orders_rows_by_leaf_and_keeps_every_row`;
  - `e2e::leaves_are_key_sorted_runs_of_their_clusters_rows`;
  - `e2e::queries_on_leaves_answer_exactly`: threshold queries on every plan with `verify`, `knn2` at k = 1, 10 and
    100, leaf cut on and off, approximate k-NN at large psi equal to brute force;
  - `e2e::leaves_are_timed_saved_and_opened`.

**Commits.**
- `27d44e638` leaves;
- `4363acf39` leaf cut;
- `f8e6abdf9` reach key;
- the report commit after them.

## Where the note's design did not work as stated, and what I chose

1. **Expanding a cluster "by the same optimistic rule".** Keyed by its own mu + lambda·rad·s, a cluster's key falls
   below its best leaf's, so its leaves are found late.
   - On LAION text queries at 1M in 16,000-row clusters, recall at psi 5 was 0.88 against 0.92 for reading the leaves
     in a flat order, for the same rows read.
   - I key a cluster by its leaves' reach instead: the largest, over its leaves, of the leaf centre's distance from
     the cluster centre plus the leaf's radius. That matches the flat order's recall.
   - The cost: it expands most clusters at this N (44 of 60 at psi 5), so it saves little centre scoring here. The
     replay's "2 to 4 times the parents read" did not hold for these keys.
   - The first 1M run used the cluster's own radius. It is kept in `results/leaves/leaves-size-first-run-noisy`, but
     it also ran while another agent loaded six cores, which slowed every arm by up to two times. Do not compare it
     with the tables below.
2. **"A leaf is a 1M-style cluster inside the large one."** Not quite, in two measured ways (LAION image queries at
   2M, 8,000-row parents, psi 6 / 7; plain 2,000-row clusters in brackets).
   - **The nesting.** Leaves need more rows for the same recall: 177k rows for 0.980 against 101k rows for 0.988.
     They are k-means inside a parent and cannot cross its boundary.
   - **The codes.** A leaf's rows are coded about the parent's centre, so at the W2 width the levels drop more true
     neighbours:
     - with leaves, recall goes from 0.954 to 0.971 at psi 6 and from 0.980 to 0.990 at psi 7 when the width is set to
       the certified one;
     - for plain clusters it goes only from 0.988 to 0.991.

     The certified width does not pay: it reads 15 to 20 times the stored vectors.

   I kept the design as stated: parent codes, parent W2 forms, leaves from k-means inside the parent.
3. **Exact queries' cost of runs.** Unlike `subclusters.md`'s 16 runs of 125 rows (5 to 17%), 4 to 8 runs of 2,000
   rows cost the exact and threshold queries nothing measurable here: leaves against their own parents are within
   ±5% in every cell, both ways.

## Tables

Time to reach a recall: for each psi point (14 from 1.5 to 9), the mean recall@10 and the median over queries of each
query's median ms (5 repetitions); then the ms at the target recall, log-linear between the two points either side.
Ratios are to plain 2,000-row clusters (`pc2000`) at the same N. `pcS` is a fit at S rows per cluster; `-leaves`
adds 2,000-row leaves to the same fit (the leaf cut off); `-leafcut` is the same index with `Plan::leaf_cut` on (exact
and threshold queries only). Groups follow fit.py's default (by N). Each arm is built and timed in its own process
under a memory cap.

### LAION, 10 parts: 0.96M (laion-p10-1m), unfiltered

Approximate k-NN, ms at recall 0.9 / 0.95 / 0.99 (ratio to pc2000):

| queries | pc2000 | pc8000 | pc8000-leaves | pc16000 | pc16000-leaves |
|---|---|---|---|---|---|
| text | 0.288 / 0.549 / 2.41 | 0.667 (2.32) / 1.27 (2.32) / 3.07 (1.27) | 0.368 (1.28) / 0.639 (1.16) / 2.32 (0.96) | 1.57 (5.45) / 2.33 (4.24) / 5.55 (2.30) | 0.532 (1.85) / 1.21 (2.20) / 4.88 (2.02) |
| image | 0.165 / 0.240 / 0.553 | 0.323 (1.96) / 0.463 (1.93) / 1.07 (1.93) | 0.190 (1.15) / 0.294 (1.23) / 0.622 (1.13) | 0.592 (3.58) / 0.797 (3.33) / 2.22 (4.02) | 0.235 (1.42) / 0.368 (1.54) / 1.01 (1.83) |

Exact k-NN (k 10) and threshold queries, median ms (ratio to pc2000):

| query | pc2000 | pc8000 | pc8000-leaves | pc8000-leafcut | pc16000 | pc16000-leaves | pc16000-leafcut |
|---|---|---|---|---|---|---|---|
| exact, text | 22.9 | 23.7 (1.04) | 22.9 (1.00) | 23.0 (1.01) | 24.4 (1.07) | 23.2 (1.02) | 24.5 (1.07) |
| exact, image | 9.22 | 9.36 (1.01) | 8.92 (0.97) | 9.17 (0.99) | 9.74 (1.06) | 9.52 (1.03) | 9.84 (1.07) |
| threshold 0.01%, text | 22.8 | 22.5 (0.99) | 21.9 (0.96) | 21.8 (0.96) | 20.7 (0.91) | 21.3 (0.94) | 22.7 (0.99) |
| threshold 1%, text | 34.5 | 33.6 (0.97) | 32.2 (0.93) | 32.2 (0.93) | 32.4 (0.94) | 31.5 (0.91) | 34.0 (0.99) |
| threshold 0.01%, image | 11.0 | 10.4 (0.95) | 10.3 (0.93) | 10.5 (0.96) | 9.98 (0.91) | 9.90 (0.90) | 10.8 (0.98) |
| threshold 1%, image | 23.4 | 22.8 (0.97) | 21.8 (0.93) | 21.9 (0.94) | 21.2 (0.91) | 21.4 (0.92) | 22.6 (0.97) |

### LAION, 10 parts: 1.93M (laion-p10-2m), unfiltered

| queries | pc2000 | pc8000 | pc8000-leaves | pc16000 | pc16000-leaves |
|---|---|---|---|---|---|
| text | 0.374 / 0.719 / 3.58 | 0.64 (1.71) / 1.19 (1.65) / 5.94 (1.66) | 0.441 (1.18) / 0.792 (1.10) / 3.97 (1.11) | 1.44 (3.84) / 2.21 (3.07) / 7.25 (2.02) | 0.426 (1.14) / 0.839 (1.17) / 4.42 (1.23) |
| image | 0.215 / 0.295 / 0.529 | 0.393 (1.83) / 0.611 (2.07) / 1.41 (2.66) | 0.249 (1.16) / 0.449 (1.52) / 1.76 (3.32) | 0.596 (2.77) / 0.883 (3.00) / 2.81 (5.31) | 0.287 (1.33) / 0.452 (1.53) / 1.12 (2.12) |

| query | pc2000 | pc8000 | pc8000-leaves | pc8000-leafcut | pc16000 | pc16000-leaves | pc16000-leafcut |
|---|---|---|---|---|---|---|---|
| exact, text | 45.5 | 43.4 (0.95) | 43.8 (0.96) | 43.9 (0.96) | 42.3 (0.93) | 44.0 (0.97) | 43.9 (0.96) |
| exact, image | 16.3 | 15.1 (0.93) | 16.1 (0.99) | 16.4 (1.01) | 16.2 (1.00) | 16.1 (0.99) | 16.2 (1.00) |
| threshold 0.01%, text | 46.4 | 42.1 (0.91) | 42.5 (0.92) | 42.9 (0.92) | 42.8 (0.92) | 42.6 (0.92) | 42.5 (0.92) |
| threshold 1%, text | 68.1 | 62.5 (0.92) | 62.9 (0.92) | 63.4 (0.93) | 62.2 (0.91) | 62.2 (0.91) | 64.2 (0.94) |
| threshold 0.01%, image | 21.1 | 19.2 (0.91) | 19.2 (0.91) | 19.8 (0.94) | 20.0 (0.95) | 18.9 (0.90) | 19.5 (0.93) |
| threshold 1%, image | 46.6 | 42.8 (0.92) | 42.3 (0.91) | 42.1 (0.90) | 42.1 (0.90) | 42.8 (0.92) | 42.8 (0.92) |

### laion-clip-512-normalized (1.0M, text queries), with filters

Approximate k-NN, ms at recall 0.9 / 0.95 / 0.99 (ratio to pc2000):

| filter | pc2000 | pc8000 | pc8000-leaves | pc16000 | pc16000-leaves |
|---|---|---|---|---|---|
| none | 0.374 / 0.608 / 2.15 | 0.762 (2.04) / 1.14 (1.87) / 2.85 (1.33) | 0.392 (1.05) / 0.728 (1.20) / 2.41 (1.12) | 1.60 (4.27) / 2.43 (3.99) / 3.94 (1.83) | 0.512 (1.37) / 0.976 (1.60) / 3.01 (1.40) |
| random-25 | 0.237 / 0.458 / 2.99 | 0.439 (1.86) / 0.756 (1.65) / 2.68 (0.90) | 0.404 (1.71) / 0.794 (1.73) / 2.99 (1.00) | 0.676 (2.85) / 1.15 (2.50) / 2.90 (0.97) | 0.445 (1.88) / 0.751 (1.64) / 3.76 (1.26) |
| region-25 | 0.546 / 1.12 / 3.24 | 0.766 (1.40) / 1.36 (1.22) / 4.01 (1.24) | 0.670 (1.23) / 1.20 (1.07) / 3.00 (0.92) | 1.21 (2.22) / 1.94 (1.73) / 3.89 (1.20) | 0.728 (1.34) / 1.35 (1.21) / 3.84 (1.19) |
| random-1 | 0.103 / 0.156 / 0.271 | 0.089 (0.87) / 0.129 (0.83) / 0.227 (0.84) | 0.129 (1.26) / 0.185 (1.19) / 0.335 (1.24) | 0.099 (0.97) / 0.150 (0.96) / 0.262 (0.96) | 0.129 (1.25) / 0.193 (1.24) / 0.338 (1.25) |
| region-1 | 0.206 / 0.262 / 0.374 | 0.241 (1.17) / 0.286 (1.09) / 0.365 (0.98) | 0.277 (1.35) / 0.336 (1.29) / 0.427 (1.14) | 0.270 (1.31) / 0.329 (1.26) / 0.458 (1.22) | 0.229 (1.11) / 0.303 (1.16) / 0.390 (1.04) |

### yahoo-minilm-384-normalized (0.68M), with filters

| filter | pc2000 | pc8000 | pc8000-leaves | pc16000 | pc16000-leaves |
|---|---|---|---|---|---|
| none | 0.169 / 0.237 / 0.554 | 0.376 (2.22) / 0.495 (2.09) / 0.827 (1.49) | 0.209 (1.23) / 0.343 (1.45) / 0.694 (1.25) | 0.566 (3.34) / 0.715 (3.01) / 1.30 (2.35) | 0.208 (1.23) / 0.334 (1.41) / 0.769 (1.39) |
| random-25 | 0.111 / 0.173 / 0.466 | 0.241 (2.17) / 0.381 (2.20) / 0.880 (1.89) | 0.188 (1.68) / 0.301 (1.74) / 0.763 (1.64) | 0.364 (3.27) / 0.506 (2.92) / 1.45 (3.12) | 0.174 (1.57) / 0.318 (1.83) / 0.849 (1.82) |
| region-25 | 0.211 / 0.345 / 0.759 | 0.320 (1.51) / 0.468 (1.36) / 1.32 (1.74) | 0.260 (1.23) / 0.392 (1.14) / 0.878 (1.16) | 0.384 (1.82) / 0.602 (1.74) / 1.30 (1.71) | 0.298 (1.41) / 0.486 (1.41) / 1.34 (1.76) |
| random-1 | 0.050 / 0.065 / 0.135 | 0.044 (0.88) / 0.061 (0.94) / 0.116 (0.85) | 0.069 (1.38) / 0.091 (1.42) / 0.167 (1.23) | 0.055 (1.11) / 0.075 (1.16) / 0.142 (1.05) | 0.060 (1.20) / 0.086 (1.34) / 0.198 (1.46) |
| region-1 | 0.128 / 0.163 / 0.234 | 0.153 (1.20) / 0.197 (1.21) / 0.265 (1.13) | 0.151 (1.18) / 0.194 (1.19) / 0.254 (1.09) | 0.144 (1.13) / 0.175 (1.08) / 0.237 (1.02) | 0.148 (1.16) / 0.186 (1.14) / 0.257 (1.10) |

## Exact and threshold queries under selective filters (the scope addition)

**Part 1, with the exact path unchanged** (median ms, ratio to pc2000). Threshold queries under a filter are at 1% of
the visible rows.

| dataset, query, filter | pc2000 | pc8000 | pc8000-leaves | pc8000-leafcut | pc16000 | pc16000-leaves | pc16000-leafcut |
|---|---|---|---|---|---|---|---|
| LAION, exact, random-25 | 18.5 | 17.3 (0.94) | 17.4 (0.94) | 19.8 (1.07) | 18.7 (1.01) | 19.7 (1.06) | 18.5 (1.00) |
| LAION, exact, region-25 | 13.8 | 15.6 (1.13) | 15.2 (1.10) | 16.1 (1.17) | 17.0 (1.23) | 16.2 (1.18) | 16.1 (1.17) |
| LAION, exact, random-1 | 0.507 | 0.442 (0.87) | 0.538 (1.06) | 0.446 (0.88) | 0.490 (0.97) | 0.479 (0.95) | 0.548 (1.08) |
| LAION, exact, region-1 | 0.387 | 0.359 (0.93) | 0.383 (0.99) | 0.381 (0.98) | 0.345 (0.89) | 0.333 (0.86) | 0.352 (0.91) |
| LAION, threshold, random-25 | 24.5 | 22.6 (0.92) | 21.6 (0.88) | 24.6 (1.00) | 23.3 (0.95) | 23.3 (0.95) | 22.8 (0.93) |
| LAION, threshold, region-25 | 16.3 | 18.5 (1.14) | 17.4 (1.07) | 18.0 (1.11) | 19.2 (1.18) | 18.5 (1.14) | 18.9 (1.16) |
| LAION, threshold, random-1 | 0.526 | 0.542 (1.03) | 0.507 (0.96) | 0.418 (0.79) | 0.426 (0.81) | 0.426 (0.81) | 0.543 (1.03) |
| LAION, threshold, region-1 | 0.369 | 0.342 (0.93) | 0.380 (1.03) | 0.362 (0.98) | 0.367 (0.99) | 0.341 (0.92) | 0.343 (0.93) |
| yahoo, exact, random-25 | 7.39 | 7.97 (1.08) | 7.87 (1.06) | 8.36 (1.13) | 8.09 (1.10) | 7.96 (1.08) | 7.54 (1.02) |
| yahoo, exact, region-25 | 6.88 | 8.58 (1.25) | 7.89 (1.15) | 7.83 (1.14) | 8.65 (1.26) | 8.29 (1.21) | 8.15 (1.18) |
| yahoo, exact, random-1 | 0.220 | 0.236 (1.07) | 0.227 (1.03) | 0.229 (1.04) | 0.242 (1.10) | 0.227 (1.03) | 0.223 (1.02) |
| yahoo, exact, region-1 | 0.191 | 0.205 (1.07) | 0.176 (0.92) | 0.177 (0.93) | 0.184 (0.96) | 0.170 (0.89) | 0.172 (0.90) |
| yahoo, threshold, random-25 | 13.0 | 12.0 (0.92) | 12.4 (0.95) | 13.5 (1.04) | 12.5 (0.96) | 12.4 (0.95) | 11.7 (0.90) |
| yahoo, threshold, region-25 | 8.96 | 10.3 (1.15) | 9.95 (1.11) | 10.2 (1.14) | 11.3 (1.26) | 10.6 (1.18) | 10.6 (1.19) |
| yahoo, threshold, random-1 | 0.228 | 0.239 (1.05) | 0.233 (1.02) | 0.231 (1.01) | 0.237 (1.04) | 0.229 (1.00) | 0.226 (0.99) |
| yahoo, threshold, region-1 | 0.196 | 0.200 (1.02) | 0.185 (0.94) | 0.178 (0.91) | 0.187 (0.95) | 0.173 (0.89) | 0.177 (0.91) |

- **The gap is under region-25 only.** There, large clusters are 13 to 26% slower than 2,000-row ones, on both
  datasets and both query kinds.
- **The 1% sets show no gap.** The planner scores those visible rows directly (or scans them), whatever the cluster
  size. That is a different regime from `REPORT_CLUSTERSIZE.md`'s 1.4 to 2.4 times, which was unfiltered item queries
  at 0.01 to 1% answers on BioCLIP. Unfiltered at 0.01% here, the parents are 0 to 10% faster.
- **Sub-millisecond cells move by about ±10% between runs.** The pc16000 trio on LAION was rerun on a quiet machine,
  because a diagnosis on the other cores had disturbed the first run. Some cells moved from 0.80 to 0.43 ms.

**Part 2, the leaf cut.**
- Exactness: the support bounds per leaf certify a leaf as wholly out or wholly in, as the cluster's bounds do, and
  the exact tests pass with it on and off.
- Timing: it does not close the region-25 gap. Its region-25 cells are 1.11 to 1.19, against 1.07 to 1.21 without
  it. The changes elsewhere are within noise.
- Why: under region-25 the extra work of a large cluster is in its sorted range, which is cut on the parent's key
  (the projection on the parent's centre). Inside a near leaf, that range leaves more rows undecided than a 2,000-row
  cluster's own key would. The support bounds only remove whole leaves the parent's key already drops.
- What would close it: a cut on each leaf's own key. That needs a second 2-byte key a row (on the leaf's centre
  direction), each leaf's records for the cut (centre norm, anchor products, clamp excess), and rows sorted by that key
  inside each run. At that point a leaf is a 2,000-row cluster for the exact path in all but its codes, so I did not
  build it.

## Build time and index size

Encode (s) and the work directory (GiB, which holds the fit's hard-linked f16 vectors as well):

| dataset | pc2000 | pc8000 | pc8000-leaves | pc16000 | pc16000-leaves |
|---|---|---|---|---|---|
| laion-p10-1m | 17.5, 2.133 | 18.6, 2.116 | 20.2, 2.121 | 17.1, 2.113 | 20.9, 2.118 |
| laion-p10-2m | 27.9, 4.271 | 26.0, 4.232 | 31.2, 4.243 | 26.5, 4.227 | 32.7, 4.237 |
| yahoo (0.68M) | 12.7, 1.174 | 13.0, 1.164 | 13.9, 1.167 | 14.2, 1.162 | 14.5, 1.165 |

- **Leaf state.** Per leaf:
  - an f32 centre (4n bytes; an int8 copy would be n bytes);
  - 16 int8 directions (16n bytes);
  - variances, scales and radius (136 bytes);
  - support bounds (8 bytes per anchor).

  That is 5 to 11 MB at 1M to 2M rows of 512 dimensions, about 5 bytes a row, against 34 bytes a row of codes and keys
  and 1,024 bytes a row of stored vectors. Plain 2,000-row clusters cost more (13 to 39 MB over pc8000) in per-cluster
  records, tables and the K x K support table.
- **The fit.** It does not depend on leaves: 66 to 70 s at 1M on 11 cores at every cluster size here.
- **Peak RSS.** 3.5 to 4.5 GiB at 1M and 5.7 to 6.5 GiB at 2M, against 2.7 and 5.0 GiB for pc2000. That is the
  larger parents' build buffers, not the leaves.

## Why leaves do not beat smaller clusters here

1. **Routing is not yet a cost at 1M to 2M.** At 500 to 1,000 units, scoring every centre is a few tens of
   microseconds, and the cap of 4,096 clusters is far off. The reach key expands most parents anyway.
2. **Nested leaves are worse clusters than a flat partition at the same size.** With LAION image queries at 2M, leaves
   need about 1.7 times the rows for recall 0.98.
3. **Parent-relative codes make the W2 width drop more true neighbours.** That costs 1 to 2 recall points at a psi,
   which shows most at recall 0.99 on image queries (2.1 to 3.3 times there).
4. **Fixed costs under sparse sets.** Under 1% sets a leaf holds about 20 visible rows, and the expansion, the
   per-leaf sigma and the reads' fixed costs are not repaid. This is the same reason sub-clusters lost under 1% sets.

What leaves do achieve:
- they keep the exact path on large parents, which unfiltered is as fast or faster;
- they remove most of the large parents' approximate penalty: at 2M, pc16000 goes from 3 to 4 times pc2000 to 1.1 to
  1.5 times.

## Plan for 4.82M and 9.65M

**Arms**, each in its own process, timed on core 11, size suite protocol (200 queries: 100 text, 100 image):

| N | arm | clusters | notes |
|---|---|---|---|
| 4.82M | default fit (pc4000) | about 1,206 | today's rule |
| 4.82M | pc4000 + leaves | about 1,206 parents, 2,411 leaves | 2 leaves a parent |
| 4.82M | pc16000 + leaves | about 301 parents, 2,411 leaves | the note's shape at 100M |
| 4.82M | pc2000 | about 2,411 | under the 4,096 cap, no anchors needed |
| 9.65M | default fit (pc8000) | about 1,206 | today's rule |
| 9.65M | pc8000 + leaves | about 1,206 parents, 4,823 leaves | rule 2 as stated |
| 9.65M | pc16000 + leaves | about 603 parents, 4,823 leaves | |
| 9.65M | pc2000 with anchors | about 4,823 | over the cap: needs anchors.npy, see below |
| 9.65M | pc2356 | 4,096 | the cap without anchors; the comparison scale-size-pc2000 used, optional |

Leaf-cut arms (exact and threshold only) are cheap to add. Unfiltered, they showed nothing at 1M to 2M.

**Anchors.**
- Only plain 2,000-row clusters at 9.65M need them. With 4,823 clusters the library refuses to build without
  anchors.npy, because the support table would otherwise be K x K.
- fit.py writes none. Add them to the fit directory with `fit::write_anchors`: 1,024 image anchors by default, plus
  text anchors if wanted.
- No leaf arm needs anchors, since parents stay at about 1,206.
- With anchors, each leaf's support table is 1,024 x L x 8 bytes, which is 40 MB at 9.65M. Without them it is K x L,
  46 MB.

**Memory.** Under a 36G cap:
- 4.82M: peak about 12 GiB at the build, and 7 GiB held after the queries;
- 9.65M: peak about 23 GiB, and 13 GiB held.

These are scale-size's figures, plus about 1 GiB for the larger parents' build buffers.

**Disk.** One arm at a time:

| N | fit (f16 vectors and V) | index (its own vectors and codes) | peak |
|---|---|---|---|
| 4.82M | about 5 GB | about 5.3 GB | about 10.5 GB |
| 9.65M | about 10 GB | about 10.5 GB | about 21 GB |

The with-leaves and without-leaves arms of one fit share it, since the suite hard-links it. The 9.65M peak is over
this run's 10 GB budget, so it needs about 22 GB free, or a run of 4.82M only.

**Time.**
- Fits: about 5 min at 4.82M and 10 min at 9.65M on 11 cores.
- Encodes: 1 to 3 min.
- Queries: 5 to 15 min per arm.
- In all, about 2.5 h for both sizes.

**What would change the answer at scale:**
- the centre-scoring share of pc2000. It was 11% of an image query at 9.65M, and it is what leaves with the reach key
  would save if they expanded few parents;
- whether the nesting and code penalties (items 2 and 3 above) stay at 1.1 to 1.5 times while plain clusters'
  routing grows.

If leaves still lose at 9.65M, the next candidates are:
- leaves coded about their own centres (per-leaf W2 forms), which removes penalty 3;
- a flat leaf partition with parents formed over the leaves, which removes penalty 2. The note found such parents
  worse for routing.

## Notes on the method

- **The first 1M run is discarded.** It ran while another agent loaded six cores, and every arm was up to two times
  slower. All tables above were run after that agent stopped, except as noted.
- **Diagnosis runs.** The `diag.py` counts used a separate debugging build with environment hooks, not committed:
  certified width, and expanding every parent.
- **Exactness.**
  - Exact k-NN through the suite: every arm reports 4 items differing from the streaming truth, 0 beyond the rounding
    allowance, the same as pc2000.
  - Threshold answers are checked by the crate's tests with `verify`, the leaf cut on and off.
- **Segfault.** No crash in any run.
