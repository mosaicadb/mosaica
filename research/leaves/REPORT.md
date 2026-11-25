# Leaves (rule 2 of `hierarchy/layered.md`): 0.48M to 9.65M rows

Phase 1 (up to 2M rows, with filters) comes first. Phase 2 (4.82M and 9.65M, unfiltered, with slopes in N and
profiles) is the section "Phase 2" at the end, and its summary is here.

> **Outcome: not adopted.** Leaves beat today's default from about 2.5M rows, but only matched plain clusters of a
> similar size (behind by 11 to 27% on image queries at recall 0.99), and the "Verdict after 4a" below finds that a
> smaller default cluster size captures most of the gain. Studies B and C turned that into the rule max(1,500, √N); the
> library took its √N part as max(1,000, √N) (`fit::per_cluster_by_n`); study C found that the 1,500 floor trades
> approximate for exact speed. The theory program's less-work track later compared flat clusters against
> nested sub-cells like for like and closed the nested direction: flat ties or wins, 0.93 to 1.07
> (`theory/program/less-work/README.md`, the flat-vs-nested gate).
>
> **Code.** This is a write-up: the leaves themselves (`BuildOptions::leaves`, `v2/leaf.rs`, the leaf cut, the stream's
> leaf keys, `tools/leaf_fit.py`) are not in the library. They are on the branch `research/leaves` at 47ed693, built
> on the approximate k-NN speed-up (`research/ann-speedup/`, which is in the library), and that commit reproduces the
> runs under `results/`. Study B there notes that `run_cluster` segfaults in exact and threshold queries with leaves.

## Phase 2 in short

- **At 9.65M, leaves beat plain small clusters, mostly.** Leaves of 2,000 rows inside today's 8,000-row clusters
  reach recall 0.9 / 0.95 / 0.99 in 0.98 / 0.75 / 0.83 of plain 2,000-row clusters' time on text queries, and in
  0.76 / 0.97 / 0.79 on image queries. Against 2,356-row clusters (the most the library takes without anchors) the
  ratios are 1.08 / 0.73 / 0.75 on text and 0.81 / 0.98 / 1.36 on image. Against their own parents (today's
  default) they take 0.68 to 0.91 of the time.
- **Why: routing grows with N, and leaves pay less for it.** At 9.65M the fixed cost a query pays before reading
  anything (the centre scores of every cluster, building the stream, the order work) is about 0.3 ms for 4,823 plain
  clusters, against 0.14 ms with leaves. Centre scoring alone is 18% of an image query on plain 2,000-row clusters and
  6% with leaves (5% of a text query either way). For the same recall, leaves also read fewer stored vectors (7.6k
  against 12k on text) for about the same rows.
- **Where they still lose.** At recall 0.99 on image queries, against 2,356-row clusters, leaves take 1.36 times
  as long. That is phase 1's two penalties: a leaf cannot cross its parent's boundary, and its rows are coded about
  the parent's centre.
- **16,000-row parents with leaves** are no better than plain 2,000-row clusters at 9.65M (1.02 to 1.51).
- **At 4.82M** (two leaves per 4,000-row parent) leaves are at par or worse: 1.07 to 1.17 of plain 2,000-row
  clusters on text, and 1.12 to 1.98 on image.
- **Slopes in N from 0.96M to 9.65M**, time to recall 0.95, text / image:

  | arm | slope |
  |---|---|
  | today's rule | 0.57 / 0.54 |
  | the rule with leaves | 0.42 / 0.39 |
  | plain 2,000-row clusters | 0.54 / 0.40 |
  | plain 2,356-row clusters at 9.65M | 0.56 / 0.40 |
  | scale-size, for comparison | 0.52 / 0.59 |
  | scale-size-pc2000, for comparison | 0.54 / 0.42 |

  Leaves lower the slope of text queries by 0.12 to 0.15 against every other arm.
- **Exact and threshold queries** run at 0.95 to 1.06 of plain 2,000-row clusters at 9.65M. The runs cost image
  exact k-NN 5 to 8% in a paired probe at 4.82M, and about 18% unpaired at 9.65M; text exact k-NN and threshold
  queries are unaffected.
- **Build and size at 9.65M**: the encode goes from 110 s to 162 s (+47%), the index from 21.17 to 21.26 GiB (+0.4%),
  and peak RSS from 22.8 to 23.8 GiB.

Branch `research/leaves` (worktree `liminal-leaves`), on liminal `ce07b42`. Timed 2026-11-23 on the Ryzen 9 5900X
(WSL2, AVX2), one query thread pinned to core 11, builds on other cores. Results and scripts: `results/`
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
  `../../crates/liminal/testdata/synth4k` had to be regenerated with today's `make_synth.py` and numpy; they are not caused by leaves.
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


## Phase 2: 4.82M and 9.65M

**Method.** As in phase 1, with these differences:
- The datasets are the size suite's LAION parts: laion-p10-5m (4,823,354 rows) and laion-p10-10m (9,646,707), plus
  laion-p10-500k (482,337) for the slopes. All unfiltered, 100 text and 100 image queries.
- Every arm ran on a quiet machine (the crash agent had stopped): builds on cores 0 to 10, queries on core 11 alone,
  under a 36G memory cap. Each arm had its own fit, built and timed by the suite, then profiled, then deleted, so one
  index was on disk at a time.
- At 9.65M the peak was 21 GB in use (15 GB left free). No run crashed.
- The plain 2,000-row arm at 9.65M (4,823 clusters) was built with `anchors.npy` written by `fit::write_anchors`
  (1,024 image anchors, the fit's seed; `scripts/anchors-tool-main.rs`). Every other arm uses the clusters' centres as
  its anchors.
- Profiles are `profile_size.py` (with a `--leaves` option added) at psi 4 to 8 on each index. They are tabulated at
  the psi whose mean recall first reaches 0.95 in the suite's run of that arm (`scripts/proftab.py`). "Centre scores"
  is the `PLAN` slot: the clusters' centre scores, and with leaves every expansion (the leaves' centre scores and
  visible counts).
- Results: `results/leaves-size/`, `tables-{500k,5m,10m}.txt`, `slopes.txt` and `profile/`.

### Approximate k-NN, ms to recall 0.9 / 0.95 / 0.99 (ratio to plain 2,000-row clusters at the same N)

| N | queries | pc2000 | today's rule (parents) | rule + leaves | pc16000 + leaves | pc2356 |
|---|---|---|---|---|---|---|
| 4.82M | text | 0.618 / 1.27 / 6.47 | pc4000: 0.679 (1.10) / 1.27 (1.00) / 6.71 (1.04) | 0.66 (1.07) / 1.48 (1.17) / 6.93 (1.07) | 0.649 (1.05) / 1.15 (0.90) / 9.44 (1.46) | |
| 4.82M | image | 0.27 / 0.384 / 0.904 | pc4000: 0.344 (1.28) / 0.551 (1.44) / 1.33 (1.47) | 0.303 (1.12) / 0.428 (1.12) / 1.79 (1.98) | 0.308 (1.14) / 0.466 (1.22) / 2.00 (2.21) | |
| 9.65M | text | 0.864 / 1.91 / 8.69 | pc8000: 1.06 (1.23) / 2.02 (1.06) / 10.2 (1.17) | 0.844 (0.98) / 1.43 (0.75) / 7.26 (0.83) | 0.933 (1.08) / 1.95 (1.02) / 13.1 (1.51) | 0.78 (0.90) / 1.97 (1.03) / 9.67 (1.11) |
| 9.65M | image | 0.487 / 0.606 / 3.34 | pc8000: 0.546 (1.12) / 0.827 (1.36) / 2.89 (0.86) | 0.372 (0.76) / 0.588 (0.97) / 2.63 (0.79) | 0.427 (0.88) / 0.879 (1.45) / 3.98 (1.19) | 0.46 (0.95) / 0.601 (0.99) / 1.94 (0.58) |

At 0.48M, against plain 2,000-row clusters (text 0.258 / 0.466 / 1.65, image 0.141 / 0.192 / 0.545), 16,000-row
parents with leaves (30 parents) take 1.57 / 1.87 / 1.62 on text and 1.28 / 1.45 / 0.96 on image.

Two of the 9.65M baselines need reading with care:
- **Plain 2,000-row clusters at recall 0.99 on image queries** (3.34 ms) are slower than 2,356-row clusters (1.94).
  Their recall flattens at 0.97 to 0.99 between psi 6 and 8. The two indexes differ in their anchors (1,024 fixed
  anchors against the 4,095 centres) as well as in their cluster count. Take the 0.99 image column as uncertain to
  within a factor of about 1.5.
- **The fixed cost at the smallest psi.** The time at psi 1.5 is 0.30 ms for plain 2,000-row clusters, 0.25 ms for
  2,356-row ones, and 0.14 ms for leaves in 8,000-row parents. That gap is routing: every cluster's centre scored,
  the stream built and the pooled scale. It is the floor under the whole curve.

### Exact k-NN (k 10) and threshold queries, median ms (ratio to pc2000)

| N | query | pc2000 | rule (parents) | rule + leaves | pc16000 + leaves | pc2356 |
|---|---|---|---|---|---|---|
| 4.82M | exact, text | 104 | 103 (0.99) | 106 (1.02) | 104 (1.00) | |
| 4.82M | exact, image | 30.8 | 30.3 (0.98) | 33.8 (1.10) | 35.3 (1.15) | |
| 4.82M | threshold 0.01%, text / image | 111 / 47.7 | 107 (0.97) / 44.9 (0.94) | 108 (0.97) / 46.2 (0.97) | 106 (0.96) / 46.7 (0.98) | |
| 4.82M | threshold 1%, text / image | 165 / 110 | 160 (0.97) / 108 (0.98) | 160 (0.97) / 107 (0.97) | 157 (0.95) / 104 (0.95) | |
| 9.65M | exact, text | 206 | 196 (0.95) | 203 (0.99) | 198 (0.97) | 198 (0.96) |
| 9.65M | exact, image | 58.3 | 51.9 (0.89) | 61.1 (1.05) | 62.1 (1.06) | 55.6 (0.95) |
| 9.65M | threshold 0.01%, text / image | 218 / 90.4 | 208 (0.95) / 83.6 (0.92) | 210 (0.96) / 88.4 (0.98) | 210 (0.96) / 88.8 (0.98) | 217 (0.99) / 87.1 (0.96) |
| 9.65M | threshold 1%, text / image | 325 / 215 | 316 (0.97) / 208 (0.97) | 314 (0.97) / 206 (0.95) | 317 (0.98) / 208 (0.97) | 327 (1.01) / 211 (0.98) |

- **A one-off outlier at 4.82M.** In the first run, the rule-with-leaves arm's exact text queries took 147 ms against
  101 ms for its parents (kept in `leaves-size/laion-p10-5m-first-run`). I rebuilt and timed both again. The suite
  gave 106 against 103 ms, and a paired probe of `knn2` (`scripts/knnprobe.rs`, `ab-4.82m-exact.txt`, two rounds
  alternating) gave identical work and times on text (109.2 against 109.0 ms). So the 147 was not reproduced; the
  table shows the rerun.
- **The runs' real cost.** On image queries the same paired probe gives 36.8 to 37.4 against 34.5 to 35.2 ms: 5 to 8%,
  all in the sweep, for the same rows and decisions. That is the level kernel gathering candidates from two runs
  instead of one range.
- **Text exact k-NN reads every row.** At 4.82M it touched all 4.8M rows on both indexes, which is why runs cost text
  queries nothing.

### Where the time goes, recall 0.95 (profile_approx, means over each kind's 100 queries)

Text queries:

| | 4.82M pc2000 | 4.82M pc4000 | 4.82M pc4000 + leaves | 4.82M pc16000 + leaves | 9.65M pc2000 | 9.65M pc2356 | 9.65M pc8000 | 9.65M pc8000 + leaves | 9.65M pc16000 + leaves |
|---|---|---|---|---|---|---|---|---|---|
| psi (suite's recall) | 5.5 (0.965) | 5 (0.953) | 5.5 (0.962) | 5 (0.950) | 5.5 (0.963) | 5.5 (0.957) | 5 (0.957) | 5 (0.954) | 5.5 (0.967) |
| unprofiled us (median) | 1,611 | 1,223 | 1,861 | 1,063 | 2,500 | 2,208 | 2,199 | 1,201 | 2,667 |
| clusters in the index | 2,412 | 1,206 | 1,206 | 301 | 4,823 | 4,095 | 1,206 | 1,206 | 603 |
| clusters expanded | | | 195 | 124 | | | | 197 | 220 |
| units read | 77 | 38 | 115 | 96 | 93 | 81 | 48 | 90 | 172 |
| rows touched | 157k | 155k | 229k | 196k | 196k | 201k | 382k | 185k | 351k |
| stored vectors read | 9,759 | 8,560 | 10,687 | 6,784 | 12,058 | 12,394 | 13,744 | 7,613 | 13,193 |
| profiled us (QUERY) | 2,336 | 1,940 | 3,195 | 2,242 | 3,099 | 3,086 | 3,639 | 2,429 | 4,461 |
| **centre scores** | **75 (3%)** | **41 (2%)** | **99 (3%)** | **82 (4%)** | **155 (5%)** | **133 (4%)** | **42 (1%)** | **120 (5%)** | **164 (4%)** |
| order (spreads, heap, stop, choice) | 208 (9%) | 120 (6%) | 287 (9%) | 202 (9%) | 363 (12%) | 268 (9%) | 161 (4%) | 220 (9%) | 403 (9%) |
| group setup | 161 (7%) | 140 (7%) | 202 (6%) | 142 (6%) | 224 (7%) | 221 (7%) | 215 (6%) | 190 (8%) | 282 (6%) |
| index-path unit setup | 200 (9%) | 118 (6%) | 354 (11%) | 227 (10%) | 241 (8%) | 224 (7%) | 174 (5%) | 243 (10%) | 445 (10%) |
| index-path rows | 835 (36%) | 791 (41%) | 1,193 (37%) | 952 (42%) | 1,039 (34%) | 1,067 (35%) | 1,802 (50%) | 928 (38%) | 1,784 (40%) |
| stored vectors | 613 (26%) | 534 (28%) | 732 (23%) | 403 (18%) | 776 (25%) | 878 (28%) | 890 (24%) | 486 (20%) | 921 (21%) |

Image queries:

| | 4.82M pc2000 | 4.82M pc4000 | 4.82M pc4000 + leaves | 4.82M pc16000 + leaves | 9.65M pc2000 | 9.65M pc2356 | 9.65M pc8000 | 9.65M pc8000 + leaves | 9.65M pc16000 + leaves |
|---|---|---|---|---|---|---|---|---|---|
| psi (suite's recall) | 5 (0.963) | 5.5 (0.953) | 5.5 (0.957) | 6 (0.957) | 5 (0.955) | 5.5 (0.969) | 5.5 (0.954) | 6 (0.957) | 7 (0.967) |
| unprofiled us (median) | 404 | 522 | 420 | 503 | 586 | 707 | 810 | 619 | 1,200 |
| clusters expanded | | | 51 | 41 | | | | 66 | 84 |
| units read | 20 | 22 | 34 | 47 | 26 | 39 | 19 | 57 | 124 |
| rows touched | 48k | 103k | 69k | 97k | 65k | 116k | 174k | 117k | 255k |
| stored vectors read | 1,952 | 3,355 | 2,005 | 2,194 | 1,921 | 2,606 | 6,244 | 2,367 | 3,145 |
| profiled us (QUERY) | 532 | 825 | 684 | 839 | 782 | 1,073 | 1,368 | 1,097 | 2,149 |
| **centre scores** | **74 (14%)** | **36 (4%)** | **48 (7%)** | **34 (4%)** | **141 (18%)** | **123 (12%)** | **38 (3%)** | **66 (6%)** | **75 (3%)** |
| order (spreads, heap, stop, choice) | 56 (11%) | 58 (7%) | 75 (11%) | 82 (10%) | 125 (16%) | 108 (10%) | 60 (4%) | 119 (11%) | 233 (11%) |
| group setup | 38 (7%) | 53 (6%) | 47 (7%) | 55 (7%) | 48 (6%) | 71 (7%) | 69 (5%) | 78 (7%) | 133 (6%) |
| index-path unit setup | 38 (7%) | 49 (6%) | 76 (11%) | 91 (11%) | 51 (7%) | 81 (8%) | 50 (4%) | 123 (11%) | 259 (12%) |
| index-path rows | 196 (37%) | 396 (48%) | 280 (41%) | 388 (46%) | 255 (33%) | 452 (42%) | 672 (49%) | 475 (43%) | 1,023 (48%) |
| stored vectors | 66 (12%) | 132 (16%) | 79 (12%) | 90 (11%) | 74 (10%) | 110 (10%) | 320 (23%) | 116 (11%) | 182 (8%) |

(The suite times and the profiled times disagree on the 4.82M text order of rule-with-leaves against pc2000: 1.17
times in time-to-recall, 1.16 in unprofiled us. They agree on everything else in sign.)

### Slopes in N

Time to recall, the exponent from 0.96M (and from 0.48M) to 9.65M; per arm family, using today's rule's cluster
size where the arm follows it. Full table with every N in `slopes.txt`.

| family | text 0.9 / 0.95 / 0.99 from 0.96M | image 0.9 / 0.95 / 0.99 from 0.96M | text 0.95 / image 0.95 from 0.48M |
|---|---|---|---|
| today's rule (2,000 to 2M, 4,000 at 4.82M, 8,000 at 9.65M) | 0.57 / 0.57 / 0.62 | 0.52 / 0.54 / 0.72 | 0.49 / 0.49 |
| the rule with 2,000-row leaves (leaves off below 4M) | 0.47 / 0.42 / 0.48 | 0.35 / 0.39 / 0.68 | 0.38 / 0.37 |
| 16,000-row parents with leaves | 0.24 / 0.21 / 0.43 | 0.26 / 0.38 / 0.60 | 0.27 / 0.38 |
| plain 2,000 (anchors at 9.65M) | 0.48 / 0.54 / 0.56 | 0.47 / 0.40 / 0.78 | 0.47 / 0.38 |
| plain 2,000, 2,356 at 9.65M | 0.43 / 0.56 / 0.60 | 0.44 / 0.40 / 0.54 | 0.48 / 0.38 |
| scale-size (ce07b42, default; for comparison) | 0.49 / 0.52 / 0.73 | 0.51 / 0.59 / 0.83 | 0.44 / 0.55 |
| scale-size-pc2000 (for comparison) | 0.40 / 0.54 / 0.51 | 0.42 / 0.42 / 0.55 | 0.45 / 0.42 |

The 16,000-row family's low slope comes from its slow start: it is 1.6 to 1.9 times plain clusters at 0.48M, and
only reaches par at 9.65M. Exact and threshold queries grow as N^0.75 to N^1.0 in every arm (exact image 0.75 to 0.82,
everything else 0.88 to 1.00), so leaves do not change their exponent.

### Build time, fit time and size

| N | arm | fit s | encode s | index GiB (work dir, with the fit's vectors) | peak RSS GiB |
|---|---|---|---|---|---|
| 4.82M | pc2000 | 290 | 69.0 | 10.70 | 11.6 |
| 4.82M | pc4000 / + leaves | 282 | 60.0 / 91.6 (rerun 56.3 / 73.0) | 10.62 / 10.67 | 11.8 / 12.3 |
| 4.82M | pc16000 + leaves | 271 | 71.9 | 10.60 | 12.9 |
| 9.65M | pc2000 (anchors) | 585 | 105.4 | 21.34 | 22.8 |
| 9.65M | pc2356 | 585 | 146.7 | 21.41 | 22.9 |
| 9.65M | pc8000 / + leaves | 556 | 110.4 / 162.0 | 21.17 / 21.26 | 22.8 / 23.8 |
| 9.65M | pc16000 + leaves | 522 | 142.0 | 21.21 | 24.0 |

**Encode.** Leaves cost 30 to 50% of the encode at scale, against 5 to 24% at 1M to 2M. Each leaf computes:
- its support bounds against every anchor. Here those are the K cluster centres, so the cost grows as K x L.
- its own order state.

The leaf cut is the only user of the support bounds. It did not help unfiltered, so skipping them by default would
take most of that back.

**Size.** Leaves add about 50 to 90 MB at 4.82M and 9.65M, under 0.5% of the index. Plain small clusters cost about
as much again (pc2000 and pc2356 are 0.17 to 0.24 GiB above pc8000 at 9.65M).

### Do leaves beat plain small clusters at 9.65M, and why

Yes at recall 0.9 to 0.95 and at 0.99 on text queries, against both plain arms. The exceptions are text at 0.9
against 2,356-row clusters (1.08) and image at 0.99 against them (1.36). The profiles say why.

1. **Routing is a cost at 9.65M, and leaves pay less of it.** Scoring 4,823 centres costs 141 to 155 us a query and
   4,095 centres 123 to 133 us, against 66 to 120 us with leaves (1,206 centres, then the leaves of the 66 to 197
   clusters expanded). The order work (stream, spreads, stop) is 363 / 125 us on plain 2,000-row clusters against
   220 / 119 us with leaves. Together they are 13 to 34% of a plain small-cluster query, against 14 to 17% with
   leaves. At the low end of the curve, routing is all of the difference (0.30 against 0.14 ms at psi 1.5).
2. **At this N, nested leaves read about what plain clusters read.** At recall 0.95: 185k rows and 7.6k stored
   vectors with leaves, against 196k and 12k for plain 2,000-row clusters (text). The image counts are 117k / 2.4k
   against 65k / 1.9k. The nesting penalty of phase 1 (1.5 to 1.7 times the rows at 2M) has shrunk on text and stays
   on image. Leaves also read fewer stored vectors than plain clusters, which I did not expect: their parents' wider
   level intervals did not cost survivors here.
3. **The penalties remain at recall 0.99 on image queries**: 1.36 times 2,356-row clusters, where 2,356-row clusters
   reach 0.99 at psi 7.

They also beat their own parents (today's rule): 0.68 to 0.91 of the time, because a parent is read whole. That is the 1.7 to
2.2 times as many rows touched in the profiles (382k against 185k on text).

**16,000-row parents with leaves do not pay at 9.65M.** They read twice the leaves for the same recall (172 against
90 on text, 124 against 57 on image), and they expand about 220 of 603 parents on text. Here the nesting penalty
grows with the number of leaves a parent holds.

**The case for rule 2 as stated** (leaves inside the rule's clusters, from the first N at which those exceed 2,000
rows) holds from 9.65M on text, and on image up to recall 0.95. Two things would make it hold at 0.99 and lower the
image slope further:
- per-leaf coding (penalty 3 of phase 1);
- a cheaper level width for leaves.

At 4.82M, with only two leaves a parent, it is not yet worth having.

## Phase 3: leaves coded about their own centres; the leaf cut off by default

Commit `df7833774`. Results are in `results/phase3/`. All of it was timed on a quiet machine on 2026-11-24, on
core 11, with builds on cores 0 to 10.

### Design: what has to be per leaf, and what I built

For a leaf's rows to be coded about the leaf's own centre, everything the codes and the exact path read about a
cluster has to be the leaf's:
- the key (the projection on the centre direction, which also sets each row's item scale for decoding);
- the residual codes and their escapes;
- the per-cluster record (`Cl2`: centre norm, `V_q^T m`, level bounds, the clamp excess, rmax);
- the centre's level tables;
- the W2 forms, and the order state;
- the support-table row, and the cut.

That is a whole cluster. The only part of the parent left is the group (the basis) and its role as a routing unit.
So the simplest correct build is not a second layout inside the cluster. It is a fit whose clusters are the leaves,
with the parents kept for routing only:
- **`tools/leaf_fit.py SRC DST --leaf 2000`** splits every cluster of a fit into k-means leaves (k-means++ seeding, at
  most 20 Lloyd iterations, round(S / 2,000) leaves). It reorders the rows inside the parent's block of Xs.npy, writes
  the leaves as the fit's clusters (centres as int8 with a scale, as fit.py stores them, each in its parent's group),
  and keeps the parents as `routing_first.npy`, `routing_mq8.npy` and `routing_msc.npy`. It takes 12 s at 1M and 25 s
  at 2M (numpy, mostly one core).
- **`v2::leaf::Routing`**, attached at build and open when the fit has routing files. The approximate k-NN streams the
  parents and reads their clusters, with phase 2's expansion and reach key (`adaptive.rs`: one parent level, whose
  units are either leaves inside clusters or clusters inside routing parents).
- **Every other path is the plain index's.** Exact and threshold queries cut, decode and certify each leaf as a
  cluster, so they stay certified by construction. The tests run threshold queries with `verify` and k-NN against
  brute force on an index with routing parents (`e2e::queries_on_leaves_answer_exactly`).
- **What it costs.** In storage it costs what plain 2,000-row clusters cost: the same index size (2.133 against 2.133
  GiB at 1M, 4.269 against 4.271 at 2M), plus the parents' centres and offsets (about 0.1 MB). Decoding works per row
  exactly as in a plain index. The encode takes the same time as plain clusters (17.0 against 16.6 s at 1M, 26.9
  against 26.6 at 2M), plus the leaf fit's 12 to 25 s. Above 4,096 leaves the build needs anchors, as plain clusters
  do. The parents' centre directions are the natural anchors there; that is not built yet.

**The cheaper fix (a level width per leaf without recoding) was not tried.** The W2 width models a row's coding error
given its deviation from the centre it is coded about. For phase 2's leaves that centre is the parent's, so the
parent's form already describes their rows. A per-leaf form along the leaf's directions would need sums per leaf
taken against parent-centred codes, and I see no reason it would predict the error better. Recoding removes the
mismatch instead, and the tables below show it does.

**The per-leaf support bounds** (`BuildOptions::leaf_bounds`) and the leaf cut (`Plan::leaf_cut`) are now off by
default. The options remain, in the bindings as well. At 1M to 2M the saving is small: 0.2 to 0.5 s of an 18 to
30 s encode (1 to 3%), because with anchors equal to the parents' centres the leaf table is P x L. It grows as K x L,
so the saving at 9.65M will be measured in phase 4a.

### Results: ratio to plain 2,000-row clusters, time to recall 0.9 / 0.95 / 0.99

`P2 leaves` are phase 2's leaves (runs inside 8,000-row clusters, coded about the parent). `P3 leaves` are this
design (leaf clusters with 8,000-row routing parents). Both arms are from the same 8,000-row fit, run in this session.

| dataset | filter | queries | plain 2,000 (ms) | P2 leaves | P3 leaves |
|---|---|---|---|---|---|
| LAION 0.96M | none | text | 0.293 / 0.553 / 2.46 | 1.30 / 1.19 / 1.02 | 1.33 / 1.11 / 0.87 |
| LAION 0.96M | none | image | 0.167 / 0.247 / 0.581 | 1.17 / 1.32 / 1.05 | 1.06 / 1.04 / 0.95 |
| LAION 1.93M | none | text | 0.378 / 0.724 / 3.45 | 1.15 / 1.02 / 1.18 | 1.10 / 0.98 / 1.39 |
| LAION 1.93M | none | image | 0.217 / 0.290 / 0.493 | 1.12 / 1.61 / 3.58 | 1.03 / 1.15 / 1.58 |
| laion-clip 1M | none | text | 0.387 / 0.626 / 2.09 | 1.07 / 1.18 / 1.12 | 1.12 / 1.25 / 1.13 |
| laion-clip 1M | random-25 | text | 0.259 / 0.507 / 2.54 | 1.66 / 1.91 / 1.17 | 1.80 / 1.56 / 1.28 |
| laion-clip 1M | region-25 | text | 0.507 / 1.01 / 3.07 | 1.48 / 1.55 / 1.99 | 1.43 / 1.36 / 1.01 |
| yahoo 0.68M | none | all | 0.172 / 0.249 / 0.560 | 1.23 / 1.40 / 1.25 | 1.30 / 1.30 / 1.53 |
| yahoo 0.68M | random-25 | all | 0.120 / 0.178 / 0.468 | 1.49 / 1.46 / 1.53 | 1.42 / 1.53 / 1.36 |
| yahoo 0.68M | region-25 | all | 0.221 / 0.331 / 0.779 | 1.20 / 1.25 / 1.14 | 1.25 / 1.32 / 1.20 |

**Recall 0.99 on image queries** (the coordinator's question). Recoding fixes most of phase 2's loss:
- at 1.93M, P3 leaves take 1.58 times plain clusters' time, against 3.58 for P2 leaves;
- at 0.96M they take 0.95 times, against 1.05.

The recall at each psi shows where the improvement comes from (LAION 1.93M, image):

| psi | plain 2,000 | P2 leaves | P3 leaves |
|---|---|---|---|
| 5 | 0.959 | 0.914 | 0.927 |
| 6 | 0.990 | 0.954 | 0.977 |
| 7 | 0.996 | 0.977 | 0.991 |
| 8 | 0.998 | 0.985 | 0.995 |

**What is left is the nesting.** Profiles at recall 0.95, LAION 1.93M:

| | plain 2,000 | P2 leaves | P3 leaves |
|---|---|---|---|
| image: units read | 17.4 | 40.0 | 27.1 |
| image: rows touched | 40k | 83k | 56k |
| image: profiled us | 391 | 700 | 492 |
| text: units read | 43 | 73 | 71 |
| text: rows touched | 88k | 151k | 146k |
| text: profiled us | 1,167 | 1,634 | 1,640 |

- On image queries, recoding cut the extra rows from 2.0 times plain clusters' to 1.4 times.
- On text queries it changed nothing: about 1.7 times either way. That comes from the partition, since leaves made
  inside a parent cannot cross its boundary, not from the codes.
- Centre scoring is 2 to 7% here in every arm, so at this N routing cannot pay for the nesting.

**Exact and threshold queries** (ratio to plain 2,000-row clusters):

| query | P2 leaves | P3 leaves |
|---|---|---|
| unfiltered (all four datasets) | 0.91 to 1.03 | 0.99 to 1.09 |
| region-25, LAION | 1.13 to 1.14 | 1.06 |
| region-25, yahoo | 1.11 to 1.12 | 1.10 to 1.12 |

The P3 arm's exact path is a plain-cluster path, so it gives up the large parents' small unfiltered advantage. It
closes part of the region-25 gap on LAION but not on yahoo. The leaf clusters are worse clusters than a flat
2,000-row partition, so their own cut prunes less than plain clusters' cut does.

### What phase 3 says

- Coding leaves about their own centres is the fix for the recall lost at high psi: on image queries at recall 0.99,
  1.58 times plain clusters instead of 3.58 at 1.93M.
- At 1M to 2M neither leaf design beats plain 2,000-row clusters: 0.87 to 1.8 times, depending on dataset and filter.
  The remaining cost is the nested partition, and at this N there is no routing cost for leaves to save.
- Whether the P3 design keeps phase 2's win at 9.65M (where routing was 13 to 34% of a plain small-cluster query) is
  for phase 4a.
- Tests: 129 passed, plus the same 4 fixture-hash failures as the base (identical hashes). The leaf tests now cover
  leaves with and without bounds, the leaf cut on and off, and routing parents.

## Phase 4a: the LAION validation run (0.48M to 9.65M, 1,000 + 1,000 queries, repeat builds)

Results are in `results/phase4a/`: `tables.txt`, `model-check.md`, `predictions.md` (committed before the large
sizes ran, `b4e826987`), `profile/`, `other/`, the suite's CSVs in `leaves-val/`, and the scripts. The arms:
- today's default (`def`: 2,000 rows a cluster to 2M, 4,000 to 8M, 8,000 beyond);
- phase 3's leaves on the default fit (`lf`);
- plain 2,000-row clusters (`p2k`, with 1,024 anchors at 9.65M, where there are 4,823 clusters);
- plain 2,356-row clusters at 9.65M (`p2356`, one build);
- phase 2's leaves at 9.65M (`p2l`, seed 0).

Below 2.5M the rule gives 2,000-row clusters, so all three families are one arm there.

### Method

- **Data.** One population, the first 10 LAION parts (9,646,707 rows), stored once
  (`scripts/prep_leaves.py`). Every size is a nested, part-stratified subset fitted from it with `fit.py --rows`.
  0.48M, 0.96M, 1.93M, 4.82M and 9.65M are the old sizes' rows to the byte (checked); 2.5M and 7.5M are new.
- **Queries.** 1,000 text (part 0) and 1,000 image (part 10) for approximate k-NN, with the learn sample 50k + 50k.
  Exact and threshold queries run on a 200-query subset (text 0–99, image 1000–1099).
- **Timing.** psi 3, 4, 4.5, 5, 5.5, 6, 7, 8 with 3 repetitions, on core 11 alone, on a quiet machine. Builds:
  - seeds 0 and 1 at 4.82M, 0 to 2 at 7.5M and 9.65M, for def, lf and p2k;
  - one build at 2.5M and below.
- **Recall reached.** Every cell reached recall 0.99 by psi 8, so nothing below is extrapolated.
- **Crashes.** None.

### Approximate k-NN: ratios, seed by seed

Each cell is the mean over builds, with the [min, max] in brackets, at recall 0.9 / 0.95 / 0.99. The time to recall
is log-linear between psi points, over each kind's 1,000 queries.

| N | kind | lf / p2k | lf / def | p2k / def |
|---|---|---|---|---|
| 2.5M (1 build) | text | 1.16 / 1.07 / 1.01 | 0.89 / 0.92 / 1.00 | 0.77 / 0.86 / 0.99 |
| 2.5M | image | 1.01 / 1.04 / 1.22 | 0.82 / 0.82 / 0.82 | 0.81 / 0.78 / 0.68 |
| 4.82M (2) | text | 1.02 [1.00, 1.03] / 1.06 [1.01, 1.11] / 1.18 [1.14, 1.21] | 0.92 / 1.00 / 1.05 | 0.90 / 0.95 / 0.89 |
| 4.82M | image | 0.93 [0.93, 0.93] / 0.99 [0.99, 1.00] / 1.13 [1.13, 1.14] | 0.87 / 0.87 / 0.82 | 0.93 / 0.88 / 0.73 |
| 7.5M (3) | text | 0.98 [0.96, 0.99] / 1.00 [0.93, 1.09] / 1.10 [0.97, 1.38] | 0.93 / 0.96 / 1.14 | 0.95 / 0.96 / 1.06 |
| 7.5M | image | 0.87 [0.86, 0.89] / 0.94 [0.93, 0.96] / 1.02 [0.95, 1.11] | 0.87 / 0.87 / 0.88 | 1.00 / 0.92 / 0.86 |
| 9.65M (3) | text | 0.99 [0.93, 1.10] / 0.97 [0.85, 1.14] / 0.99 [0.83, 1.14] | 0.85 / 0.95 / 1.08 | 0.87 [0.77, 0.93] / 0.99 [0.86, 1.07] / 1.10 [0.96, 1.23] |
| 9.65M | image | 0.86 [0.82, 0.89] / 0.92 [0.89, 0.94] / 1.11 [1.08, 1.16] | 0.73 / 0.69 / 0.82 | 0.85 / 0.75 / 0.74 |

At 9.65M against the single builds:

| | text | image |
|---|---|---|
| lf / p2356 | 1.00 [0.95, 1.04] / 1.02 [0.93, 1.11] / 0.91 [0.73, 1.04] | 0.96 [0.90, 1.05] / 1.06 [1.01, 1.15] / 1.27 [1.14, 1.42] |
| p2l / p2k | 0.87 / 0.94 / 1.23 | 0.80 / 0.89 / 1.07 |
| lf / p2l | 1.14 / 1.03 / 0.80 | 1.09 / 1.04 / 1.04 |

Absolute times at 9.65M, ms (mean over builds): text def 1.88 / 3.71 / 16.1, lf 1.61 / 3.52 / 17.3, p2k
1.63 / 3.66 / 17.5, p2356 1.61 / 3.44 / 18.9; image def 0.598 / 0.984 / 2.97, lf 0.439 / 0.679 / 2.42, p2k
0.508 / 0.734 / 2.17, p2356 0.456 / 0.638 / 1.91. The full table, at every size, is in `tables.txt`.

**Checking the coordinator's reading.** I get different numbers for leaves against 2,356-row clusters: 1.00 / 1.02 /
0.91 on text and 0.96 / 1.06 / 1.27 on image (the mean of the three lf builds' times over the one p2356 build). Those
are within 0.91 to 1.06 everywhere except image at 0.99. The conclusion is the same either way:

- **What holds:**
  - Leaves are as fast as today's default or faster from 2.5M up, and the gain grows with N: at 9.65M they take
    0.69 to 0.95 of its time at recall 0.9 to 0.95.
  - Leaves are at par with plain small clusters on text queries at 7.5M and 9.65M (0.97 to 1.00, every build within
    0.83 to 1.14), and 0.86 to 0.94 of plain 2,000-row clusters on image queries at recall 0.9 to 0.95.
  - Phase 3's recoding keeps recall at 0.99 close: 0.99 on text at 9.65M.
- **What does not hold:**
  - Phase 2's "leaves beat plain small clusters" at 9.65M (0.75 to 0.98) does not survive 1,000 queries and repeat
    builds: against 2,356-row clusters they are at par (0.91 to 1.06).
  - On image queries at recall 0.99, leaves lose 1.11 times to 2,000-row clusters and 1.27 times to 2,356-row ones.
  - Phase 2's leaves (p2l) beat phase 3's at recall 0.9 (0.87 against 0.99 on text) and lose at 0.99 (1.23 against
    0.99). Neither design is better at every recall.
- **The spread between builds is as large as the effects.** Plain 2,000-row clusters span ±10 to 15% across seeds at
  9.65M, and the lf / p2k ratio runs from 0.83 to 1.16. Single-build differences under about 15% in earlier phases
  should not be relied on.
- **Phase 2's 3.34 ms for plain 2,000-row clusters on image queries at recall 0.99 was an artefact** of one build and
  100 queries. Over three builds and 1,000 queries it is 2.17 ms [2.00, 2.33], which is 1.14 times plain 2,356-row
  clusters (one build), not 1.7.

### Where the time goes at 9.65M (recall 0.95; profile_approx on the 200-query subset, `profile/table-9.65m-recall-0.95.txt`)

| | def | lf | p2k | p2356 | p2l |
|---|---|---|---|---|---|
| text: profiled us | 4,484 to 6,235 | 3,591 to 4,119 | 3,198 to 5,191 | 3,057 | 6,209 |
| text: centre scores | 1% | 3 to 4% | 3 to 5% | 4% | 3% |
| text: order | 4% | 10 to 11% | 11 to 12% | 8% | 8% |
| text: rows touched | 413k to 567k | 239k to 289k | 180k to 312k | 190k | 400k |
| image: profiled us | 2,162 to 2,199 | 1,407 to 3,239 | 1,438 to 1,608 | 1,252 | 1,369 |
| image: centre scores | 2% | 3 to 5% | 9 to 10% | 9% | 5% |
| image: order | 4% | 13 to 14% | 14 to 17% | 10% | 10% |
| image: rows touched | 306k to 309k | 128k to 332k | 130k to 136k | 125k | 132k |

- **Leaves expand a fifth of the parents.** On text queries they expand 208 to 234 of the 1,206 parents (66 to 139
  on image), so they score about as many centres as plain clusters do on text, and half as many on image (66 against
  136 to 160 us).
- **Routing is the whole of leaves' advantage, and it is small.** Centre scores plus order are 14 to 17% of a plain
  small-cluster query, and 13 to 18% of a leaves query.
- **The nesting penalty in rows has nearly gone at 9.65M.** Leaves touch 128k image rows at seeds 0 and 1, against
  130k to 136k for plain clusters. But one leaf build (seed 2, image) took psi 7 to reach 0.95 and touched 332k rows.

### The model check (written before the large sizes ran)

layered.md's law, log count = c + eta log N + gamma log(S / 2,000), was fitted on 0.48M to 4.82M and predicted for
2.5M, 7.5M and 9.65M (`model-check.md`, measured / predicted):

| arm family | stored vectors read | rows touched |
|---|---|---|
| plain 2,000 (p2k) | 0.92 to 1.15 at every size | 0.63 to 1.30 (2.5M has one build and 100 queries) |
| today's rule (def) | 0.89 to 1.09 on text; image up to 1.31 at 9.65M | text 0.76 to 1.02; image 1.12 to 1.20 at 2.5M and 7.5M, but **1.68 to 1.87 at 9.65M** |
| leaves (lf) | 0.74 to 1.29 | text 0.71 to 0.93; image 1.06 to 1.19 to 7.5M, but **1.57 to 1.63 at 9.65M** |

So the law holds in N at a fixed cluster size, and for stored vectors in every arm. It fails where a prediction
carries the cluster-size term from S = 4,000 (or two leaves a parent) to S = 8,000 (four): at 9.65M it
under-predicts image rows by 1.6 to 1.9 times. The exponent in S is not constant. Larger clusters cost image queries
more than the fit at 4,000 rows says.

**The other datasets, from their own counts** (`other/penalty.md`; plain 2,000-row clusters against phase 3's leaves
in 8,000-row parents at the dataset's own N; all queries; diag counts and median ms):

| dataset (N, n) | rows ratio at 0.9 / 0.95 | stored-vector ratio | time ratio at 0.9 / 0.95 |
|---|---|---|---|
| yahoo (0.68M, 384) | 1.45 / 1.54 | 1.06 / 1.18 | 1.27 / 1.34 |
| arxiv (1.34M, 768) | 1.28 / 1.17 | 1.05 / 1.04 | 1.05 / 1.00 |
| BioCLIP (1.0M, 768) | 1.18 / 1.22 | 1.18 / 1.25 | 1.05 / 1.12 |

The model was not used to predict these ratios, because the check showed its cluster-size term does not extrapolate.
Their own counts give the nesting penalty directly, and the time ratio follows it at about two thirds of the
rows-ratio excess (1 + 0.6 to 0.7 x (rows ratio − 1)).

What it implies:
- Leaves pay only where plain clusters' routing (centre scores plus order) exceeds that penalty. On LAION that share
  is 14 to 17% at 9.65M, and the penalty there was about 0 to 10%.
- On yahoo the penalty at 1M is 27 to 34%. With n = 384 its centres are cheap to score, so leaves would not pay until
  well beyond 10M.
- On arxiv and BioCLIP (n = 768) the penalty is 0 to 12% at 1M, and centre scoring costs 1.5 times LAION's per
  centre, so they would likely reach par from about 5M to 10M rows. That is an inference from the shares, not a
  measurement.

### Exact and threshold queries, build and size

- **At 9.65M** (200-query subset, median ms, mean over builds): exact k-NN text def 196, lf 206, p2k 203, p2356 201;
  image 65.2, 72.6, 70.5, 67.2.
- **Threshold queries at 0.01%** on text are def 212, lf 221, p2k 236, p2356 221. At 1% on image they are 219, 227,
  263, 226.
- **Leaves cost exact k-NN 5 to 11%.** Their exact path is a plain-cluster path, as for any 2,000-row clusters.
- **Plain 2,000-row clusters with 1,024 fixed anchors cost threshold queries 11 to 20%**, against centre anchors
  (p2356) and the default. That is study B's anchors question.
- **Encode.** At 9.65M it is 107 to 116 s for def, 107 to 114 s for lf (plus a 130 to 142 s leaf fit, mostly one
  core), 105 to 113 s for p2k and 151 s for p2356. The index is 21.17 GiB for def, 21.34 for lf and p2k, and 21.41 for
  p2356.

### Slopes in N, 0.96M to 9.65M

The endpoint slope per 9.65M build is given as mean [min, max]. The fitted slope is least squares over every size
and build (11 points), with its 95% interval.

| family | text 0.95 endpoint / fitted | image 0.95 endpoint / fitted | image 0.99 endpoint / fitted |
|---|---|---|---|
| today's rule | 0.74 [0.72, 0.76] / 0.75 (0.68 to 0.81) | 0.62 [0.61, 0.63] / 0.59 (0.45 to 0.73) | 0.71 [0.67, 0.76] / 0.68 (0.54 to 0.82) |
| leaves | 0.72 [0.68, 0.75] / 0.73 (0.67 to 0.79) | 0.46 [0.44, 0.50] / 0.45 (0.39 to 0.52) | 0.62 [0.58, 0.67] / 0.61 (0.49 to 0.73) |
| plain 2,000 | 0.74 [0.70, 0.76] / 0.75 (0.68 to 0.82) | 0.50 [0.47, 0.53] / 0.50 (0.42 to 0.57) | 0.58 [0.54, 0.61] / 0.59 (0.48 to 0.70) |

On text the three families' slopes are the same within their intervals. On image at recall 0.9 to 0.95, leaves have
the lowest slope (0.39 to 0.46), but their interval overlaps plain clusters'. These slopes are higher than
scale-size's (0.52 / 0.59) because of the 1,000-query sets and the coarser psi grid, so compare them only with each
other. The recall 0.9 and 0.99 rows are in `tables.txt`.

### Verdict after 4a

Leaves improve on today's default from 2.5M up: they take 0.69 to 1.00 of its time at recall 0.9 to 0.95, most
of the gain coming at 9.65M on image queries. Against
plain small clusters they are at par within the build-to-build spread, ahead by about 10% on image queries at recall
0.9 to 0.95, and behind by 11 to 27% on image at 0.99. The simplest change that captures most of the gain over
today's default is a smaller default cluster size, which is what study B tests.

## Study A: why time to recall varies so much between builds

Results and scripts are in `results/studyA/` (`anova.md` is the full breakdown).

**Design.** LAION 4.82M, plain 2,000-row clusters and today's default (4,000), seeds 0 to 2: 6 builds. Each build
was opened 6 times in alternation:
- 3 opens with the cached cost constants deleted, so each open timed them again;
- 3 opens with the constants the first open had timed.

Each open was its own process on core 11. It timed 1,000 text and 1,000 image queries at psi 3 to 8 (3 repetitions,
median and min ms) and recorded `explain_approx`'s counts on every query. The analysis is nested, on the log of time
to recall (and of each count):
- residual (the machine) is the spread between the fixed-constants opens of one build;
- constants is the re-timed opens' spread beyond that;
- build is the spread of build means beyond the within-build spread.

**Result.** The partition dominates. The cost constants and the machine contribute almost nothing. Standard
deviations, in % of time to recall:

| arm, kind | recall 0.9: build / constants / machine | 0.95 | 0.99 |
|---|---|---|---|
| default, text | 1.9 / 0.0 / 1.0 | 7.1 / 0.0 / 1.3 | 8.9 / 1.2 / 0.8 |
| default, image | 0.0 / 0.3 / 0.9 | 3.5 / 0.0 / 1.4 | 7.1 / 0.0 / 0.8 |
| plain 2,000, text | 3.3 / 0.0 / 1.8 | 6.8 / 2.0 / 0.8 | 6.0 / 0.6 / 1.6 |
| plain 2,000, image | 0.2 / 0.0 / 1.5 | 1.4 / 0.8 / 0.7 | 6.9 / 0.0 / 1.4 |

- **The counts follow the builds.** Rows touched, stored vectors read and units read vary between builds by 2 to 9%
  (19% for the default's stored vectors at text 0.99). Within a build they are identical with fixed constants, and
  vary by under 2% with re-timed ones, where the constants move a few path choices.
- **min_ms gives the same breakdown as median_ms,** with the machine at 0.4 to 1.8%.
- **The constants themselves vary between opens of one build** by 4 to 20% CV (most in cut_row_us_4, cl_us and the
  per-row index-path costs at sparse shares), and by up to 27% between builds. That moves time to recall by at most
  about 2%, so it is not worth a fix now. If it ever were, the remedy would be timing each constant as the median of
  several passes, or caching it per machine instead of per index.

**What it means.**
- Fixing the constants would not narrow the spread. Comparisons between configurations need several builds
  (k-means seeds), and study B keeps 3 seeds with the constants re-timed at every open, as the library does.
- At 4.82M the build spread is 2 to 9% (sd). 4a saw ±10 to 15% ranges at 9.65M with 3 builds, which is consistent
  with an sd of about 5 to 8%.
- With 3 seeds per configuration, a difference of about 2.5 x sqrt(2/3) x sd, roughly 8 to 15%, is resolvable at
  about 2 sigma.

## Study B: the time-optimal cluster size by N

Results, scripts and the crash evidence are in `results/studyB/` (`tables.md` is the full output of
`scripts/analyseB.py`, `anchors-paired.txt` the anchors comparison, `wheels.txt` which build ran each stage).

**Design.** LAION at 0.96M, 4.82M and 9.65M, plain clusters (no leaves) of S rows each. An arm is one fit (k-means
seed 0 to 4) built and timed as in 4a: 1,000 text and 1,000 image queries at psi 3 to 8, 3 repetitions, and exact
k-NN and threshold queries on the 200-query subset. Study A showed the k-means seed dominates the spread, so seeds
are the replicates, and the cost constants are re-timed at every open, as the library does. 4a's runs stand in where
they used the same fit: 2,000 and 4,000 at 4.82M (seeds 0 and 1), and 2,000 with anchors, 2,356 and 8,000 at 9.65M.
"a" marks an arm with the default 1,024 anchors written into the fit. The library refuses more than 4,096 clusters
without anchors, so 1,500a and 2,000a at 9.65M need them.

What ran, against the plan:
- **0.96M:** every size from 700 to 8,000 with 3 seeds. I added 700 because 1,000 was best. The closest pair,
  1,000 and 1,500, got 5 seeds.
- **4.82M:** 1,000 and 1,500 with 3 seeds; 2,000 to 4,000 with 2; 8,000 with 1. This is the cut for the 17-hour
  budget, which the segfaults below made necessary.
- **9.65M:** 2,356, 2,356a and 3,000 with 3 seeds; 1,500a with 2; 2,000a with 3 (from 4a); 4,000 with 1; 8,000 with
  3. I dropped 1,000a after 4.82M showed 1,000 well behind, and gave the third seeds to 3,000 instead of 1,500a,
  because 2,356 and 3,000 were the closest pair.

**Resolution.** The standard error of a ratio between two configurations is 1 to 6% at 0.96M, 3 to 12% at 4.82M,
and 1 to 11% at 9.65M. It is largest at recall 0.99 on text queries, where builds differ most. At about 2 sigma,
differences of 2 to 12% are resolved at 0.96M, 6 to 24% at 4.82M (2 seeds), and 2 to 22% at 9.65M.

### Approximate k-NN: time to recall 0.9 / 0.95 / 0.99, ratio to the best configuration at that N

Geometric means over seeds; the full table, with milliseconds, per-seed spreads and standard errors, is `tables.md`.

| N | S | seeds | text | image |
|---|---|---|---|---|
| 0.96M | 700 | 3 | 1.10 / 1.16 / 1.45 | 1.08 / 1.04 / 1.00 |
| 0.96M | **1,000** | 5 | 1.00 / 1.00 / 1.28 | 1.00 / 1.00 / 1.03 |
| 0.96M | **1,500** | 5 | 1.01 / 1.02 / 1.11 | 1.02 / 1.06 / 1.14 |
| 0.96M | 2,000 (today's rule) | 3 | 1.05 / 1.05 / 1.06 | 1.08 / 1.14 / 1.30 |
| 0.96M | 2,356 | 3 | 1.11 / 1.07 / 1.00 | 1.10 / 1.23 / 1.34 |
| 0.96M | 3,000 | 3 | 1.26 / 1.23 / 1.16 | 1.23 / 1.36 / 1.59 |
| 0.96M | 4,000 | 3 | 1.45 / 1.41 / 1.21 | 1.43 / 1.59 / 1.90 |
| 0.96M | 8,000 | 3 | 2.48 / 2.16 / 1.61 | 2.35 / 2.72 / 3.55 |
| 4.82M | 1,000 | 3 | 1.21 / 1.17 / 1.19 | 1.33 / 1.25 / 1.16 |
| 4.82M | 1,500 | 3 | 1.08 / 1.10 / 1.15 | 1.07 / 1.04 / 1.07 |
| 4.82M | **2,000** | 2 | 1.00 / 1.00 / 1.00 | 1.03 / 1.02 / 1.00 |
| 4.82M | **2,356** | 2 | 1.04 / 1.03 / 1.07 | 1.00 / 1.00 / 1.09 |
| 4.82M | 3,000 | 2 | 1.11 / 1.05 / 1.03 | 1.04 / 1.05 / 1.17 |
| 4.82M | 4,000 (today's rule) | 2 | 1.11 / 1.06 / 1.12 | 1.10 / 1.17 / 1.38 |
| 4.82M | 8,000 | 1 | 1.56 / 1.29 / 1.17 | 1.58 / 1.81 / 2.15 |
| 9.65M | 1,500a | 2 | 1.10 / 1.09 / 1.14 | 1.16 / 1.12 / 1.03 |
| 9.65M | 2,000a | 3 | 1.17 / 1.14 / 1.09 | 1.15 / 1.16 / 1.16 |
| 9.65M | **2,356** | 3 | 1.04 / 1.00 / 1.09 | 1.02 / 1.00 / 1.00 |
| 9.65M | **2,356a** | 3 | 1.04 / 1.00 / 1.05 | 1.06 / 1.03 / 1.01 |
| 9.65M | **3,000** | 3 | 1.00 / 1.08 / 1.02 | 1.00 / 1.02 / 1.00 |
| 9.65M | 4,000 | 1 | 1.09 / 1.12 / 1.03 | 1.01 / 1.08 / 1.11 |
| 9.65M | 8,000 (today's rule) | 3 | 1.36 / 1.15 / 1.00 | 1.35 / 1.56 / 1.59 |

**The optimum is a broad plateau that moves up with N.** The plateau is the sizes within about 5% of the best on
most cells:
- **0.96M:** 1,000 to 1,500. At recall 0.99, larger clusters suit text (2,356 best, 1,000 28% behind) and smaller
  ones suit image (700 to 1,000 best, 1,500 14% behind).
- **4.82M:** 2,000 to 2,356.
- **9.65M:** 2,356 to 3,000.

Off the plateau, time grows quickly on the small side (1,000 at 4.82M costs 16 to 33%) and faster still on the
large side (8,000 costs up to 3.5 times at 0.96M and 1.6 times at 9.65M on image queries). Image queries punish
large clusters more than text queries do, at every N. The best size is close to the square root of N: 980, 2,196
and 3,106. That puts the number of clusters near the square root of N as well.

### Exact k-NN and threshold queries, median ms on the 200-query subset (mean over seeds)

| N | S | exact text / image | threshold 0.0001 text / image | threshold 0.01 text / image |
|---|---|---|---|---|
| 0.96M | 700 | 29.4 / 15.3 | 29.6 / 17.6 | 43.4 / 32.0 |
| 0.96M | 1,000 | 25.9 / 12.8 | 25.9 / 14.7 | 38.9 / 27.7 |
| 0.96M | 1,500 | 24.4 / 11.9 | 24.4 / 13.6 | 36.6 / 25.8 |
| 0.96M | 2,000 | 23.8 / 11.3 | 23.6 / 13.0 | 35.4 / 25.0 |
| 0.96M | 4,000 | 23.1 / 10.7 | 22.4 / 12.4 | 33.7 / 23.7 |
| 4.82M | 1,000 | 141 / 59.7 | 158 / 80.6 | 221 / 131 |
| 4.82M | 1,500 | 109 / 43.3 | 123 / 63.7 | 189 / 123 |
| 4.82M | 2,000 | 105 / 41.0 | 112 / 58.2 | 167 / 117 |
| 4.82M | 2,356 | 104 / 39.4 | 111 / 56.9 | 165 / 115 |
| 4.82M | 4,000 | 99.2 / 37.4 | 105 / 53.7 | 157 / 109 |
| 9.65M | 2,356 | 199 / 67.8 | 216 / 105 | 327 / 222 |
| 9.65M | 2,356a | 195 / 69.3 | 210 / 105 | 316 / 216 |
| 9.65M | 3,000 | 196 / 66.1 | 209 / 102 | 317 / 216 |
| 9.65M | 4,000 | 192 / 61.5 | 204 / 101 | 312 / 212 |
| 9.65M | 8,000 | 196 / 65.2 | 212 / 107 | 334 / 219 |

**Smaller clusters do cost the exact queries, a little on the plateau and a lot below it.**
- **On the plateau:** against today's rule, the plateau's sizes cost 3 to 5% at 0.96M (1,500 against 2,000) and 5
  to 10% at 4.82M (2,000 to 2,356 against 4,000). At 9.65M they cost nothing against 8,000, and 1 to 8% against
  4,000.
- **Below the plateau:** 1,000 at 4.82M costs 12 to 46% against 2,000, and 700 at 0.96M costs 23 to 35%. Every cluster the
  exact path opens has a fixed cost, so the exact queries favour few clusters. That is the opposite of what
  approximate image queries favour.
- **2,000a at 9.65M:** 4a measured its thresholds 11 to 20% slower than 2,356's. That is not the anchors: 1,500a and
  2,356a, which also have anchors, are not slower. All three 2,000a builds ran in 4a, one after another; I have no
  explanation, and its exact queries are in line.

### Anchors

Anchors are written into the fit after k-means, so 2,356 and 2,356a with the same seed have the same partition.
That makes the three seeds paired comparisons. Ratios with anchors to without, per seed, then the geometric mean:

| query | text | image |
|---|---|---|
| approx, recall 0.9 | 0.96 1.04 1.02, mean 1.01 | 1.02 1.05 1.03, mean 1.03 |
| approx, recall 0.95 | 0.98 1.02 1.01, mean 1.00 | 1.00 1.06 1.04, mean 1.03 |
| approx, recall 0.99 | 0.93 0.97 1.00, mean 0.97 | 0.98 1.04 1.01, mean 1.01 |
| exact k-NN | 0.96 0.98 1.00, mean 0.98 | 1.00 1.06 1.01, mean 1.02 |
| threshold 0.0001 | 0.95 0.99 0.98, mean 0.97 | 0.99 1.01 0.99, mean 0.99 |
| threshold 0.01 | 0.95 0.97 0.98, mean 0.97 | 0.96 0.98 0.98, mean 0.97 |

Anchors cost at most about 3%, on approximate image queries at recall 0.9 to 0.95, the only cells where all three
seeds agree in sign. They save about 3% on threshold queries. Neither is much above the machine's 1 to 2%. The
library's limit of 4,096 clusters without anchors is therefore free to lift, and under the rule below it does not
bind until about 16.8M rows.

### Recommended rule

**Rows per cluster S = max(1,500, sqrt(N)).** That is 1,500 up to 2.25M rows, then sqrt(N): 2,196 at 4.82M, 3,106 at
9.65M, 4,096 at 16.8M. The number of clusters is then N / 1,500 below 2.25M and sqrt(N) above. Above 16.8M the
clusters exceed 4,096 and need anchors, which the library's default anchors provide at no measurable cost.

The evidence, against today's rule (2,000 up to 2M, 4,000 up to 8M, 8,000 up to 32M):

| N | rule's S (measured stand-in) | approx, against today's rule: text / image at recall 0.9 / 0.95 / 0.99 | exact and threshold, against today's rule |
|---|---|---|---|
| 0.96M | 1,500 | 0.96 / 0.97 / 1.05, 0.95 / 0.93 / 0.88 | 1.03 to 1.05 |
| 4.82M | 2,196 (2,000 and 2,356) | 0.90 to 0.94 / 0.94 to 0.97 / 0.89 to 0.95, 0.91 to 0.93 / 0.86 to 0.88 / 0.73 to 0.79 | 1.05 to 1.10 |
| 9.65M | 3,106 (3,000) | 0.74 / 0.93 / 1.02, 0.74 / 0.65 / 0.63 | 0.95 to 1.01 |

- **Why 1,500 and not 1,000 at the small end.** At 0.96M, 1,000 and 1,500 are level at recall 0.9 to 0.95. At 0.99,
  1,500 is 13% faster on text and 10% slower on image. 1,500's exact and threshold queries are 6 to 8% faster.
  Below 1,000 everything gets worse.
- **Untested.** Above 9.65M, sqrt(N) is an extrapolation of three points. At 9.65M, 8,000 was still best on text at
  recall 0.99, and image queries carry the large-cluster penalty. A 32M run would test the rule where today's rule
  picks 8,000 and this one picks about 5,700. Below 0.96M, 4a's 0.48M runs used 2,000 only.
- **What it costs.** Exact and threshold queries pay 3 to 10% at 0.96M and 4.82M for the gain in approximate
  time, as the table says. Staying on the plateau's large end does not avoid it: at 4.82M, 3,000's exact queries
  are as slow as 2,356's. The cost falls with N, and at 9.65M the rule is level with today's 8,000.

### The segfaults in exact and threshold queries (run_cluster)

From 00:30 on 25 November, exact and threshold queries started to segfault. Before that, the same wheel had run
phases 3 and 4a, study A and the first 37 arms of study B without one crash. The first crashes were three 4.82M
builds (2,356 rows, seeds 1 and 2, and 3,000 rows, seed 1), each on both of its tries, during the threshold queries.

**What I measured** (`results/studyB/crash/`). I kept one crashing index (4.82M, 2,356 rows, seed 1) and ran
the suite's 400 threshold queries on it, one fresh process per run (`thrrepro.py`):

| build | runs that crashed |
|---|---|
| this branch's release wheel | 9 of 21 logged (more were run, under reused log names), and both of 2 timing runs; at a different query each time; once a panic instead of a segfault |
| the base revision's wheel (ce07b42a3), same index rebuilt (identical store hash) | 0 of 11, 6 of them alternated with the branch's |
| this branch with debug assertions and overflow checks | 0 of 6 |
| this branch as a standalone Rust binary (`thr_repro.rs`), 800 queries a run | 0 of 3 |
| that binary under AddressSanitizer | 0 of 1, nothing reported |

Later in study B, the base wheel crashed as well: in 9 of the 41 exact and threshold stages it ran, at 0.96M and at
9.65M. The branch's wheel crashed in 4 of 6 combined exact-and-approximate stages. It never crashed in 15 stages
that ran only approximate queries.

- **The core does not matter.** Crashes happened on cores 5, 9, 10 and 11.
- **Every crash is in `v2::q::run_cluster`,** in both wheels. I mapped the kernel's crash addresses onto line-table
  builds of the same code. Most fall where the per-level loop sets up a randomised level (`RandLv`, q.rs 2164 to
  2203); the rest are reads and writes in `rand_half` (q.rs about 1767).
- **The panic cannot happen on correct execution.** It reported `index out of bounds: the len is 6 but the index is
  6` at `ix.ctab[ci][l + 1]` (q.rs 2210), under a guard that keeps `l + 1` below 6.
- **The survivor state's headers were overwritten.** The kernel's register dumps (`dmesg.txt`) show the faulting
  pointer loaded from one of `State`'s per-block `Vec<f32>` headers, and its value is not 4-byte aligned. Something
  wrote over those headers.

**What it probably is.** A memory-safety bug in `run_cluster` on the exact and threshold path. The code is the base
revision's, which this branch does not change. Whether it shows depends on the binary's layout and on the build's
data. The base revision's own crash at 9.65M (in-process, in `run_cluster`, behind the suite's `reopen`
workaround) is probably the same bug. I did not find it, so I cannot rule out the machine's overclock either. The
leads are the register dumps and the sites above.

**How study B carried on.** Both wheels build the same index from a fit (same store hash). For clusters without
leaves they run the same exact and threshold code; this branch only refactored it. From 01:44, each arm's threshold
queries ran in a separate process with the base wheel, and from 02:35 its exact queries did too, with up to five
tries each. The approximate queries stayed on this branch's wheel. `wheels.txt` lists which wheel ran each stage.

On one index I could time both wheels' threshold queries. The base ran at 105 / 54 / 158 / 110 ms
(share 0.0001 text / image, 0.01 text / image). The branch's runs on other builds of the same size were 104 to 111 /
54 to 58 / 157 to 168 / 109 to 117 ms.

## Study C: the cluster-size rule on datasets it was not fitted to

The rule from study B is S = max(1,500, sqrt(N)) rows per cluster. Study C tests it on GloVe-100 at small sizes.
Text2Image was meant to test it at large sizes, but it stopped at the metric check. Results and scripts are in
`results/studyC/` (`tables.md` is the full output of `scripts/analyseC.py`).

### Text2Image: stopped at the metric check

Text2Image ranks by inner product, and its base vectors are not normalised. The library cannot index that. Its
only metric is angular: `../../crates/liminal/tools/fit.py` accepts `--metric angular` and nothing else, and it normalises every row
(`Rows.__getitem__`). The index is built from the unit vectors it writes (`Xs.npy`). A Text2Image index would therefore answer cosine
queries while the ground truth ranks by inner product. As the brief
asked, I stopped there rather than normalise the data and call it Text2Image.

I measured how far apart the two rankings are. I read the first 100,000 base rows and the first 100 public queries
with range requests (80 MB in all, not kept). The queries have unit norm. The base rows' norms run from 0.84 to 0.99
(1st and 99th percentiles; median 0.977). Against the true inner-product top 10, the cosine top 10 has a mean
overlap of 0.90, and one query shares none of its ten. An index answering cosine would therefore cap at about
recall 0.9 against Text2Image's truth, whatever its own recall.

Nothing was downloaded beyond those two reads, so the LAION 9.65M population stayed on disk and nothing was deleted.
Two ways to test the rule at 10M to 20M rows remain, and the choice is yours:
- **A normalised Text2Image cut, labelled as a cosine dataset.** VIBE's yandex-200-cosine does this, but only at
  1M.
- **Inner product added to the library.** This needs a norm term in the fit, the keys and the bounds, which is real
  work.

### GloVe-100 angular

**Design.** The population is ANN-Benchmarks' train set: 1,183,514 words, 100 dimensions, normalised and stored as
f16 (`scripts/prep_glove.py`). The 0.1M and 0.3M sizes are nested random cuts of it. Each size uses the first 1,000
test queries for every query type, so exact and threshold queries use 1,000 queries here, not a 200-query subset.
The ground truth is f64 over the stored f16 vectors; its top 10 agrees with ANN-Benchmarks' at 0.9988. The fits
have no query sample, because GloVe's queries come from the same distribution as its rows.
- **Psi grid.** GloVe's recall climbs between psi 3 and 5 (0.68 to 0.99 at 1.18M), so the grid is finer there: 2
  to 6 in 12 points.
- **Seeds and sizes.** Everything else is as in study B: 3 repetitions, constants re-timed at every open, 3 k-means
  seeds per S, paired across S. The closest pair at each size got 5 seeds. I added 300 and 200 rows at 0.1M,
  because 500, the smallest S in the brief, was the best there.
- **Crashes.** I kept study B's workaround: approximate queries with this branch's wheel, then exact and threshold
  queries in separate processes with the base wheel, with retries. Approximate stages crashed 0 times in 72 runs.
  Exact stages crashed 10 times in 82 runs, and threshold stages 12 times in 86. Every arm completed.
- **Resolution.** The standard error of a ratio is 1 to 4% at 0.1M, 2 to 9% at 0.3M and 2 to 13% at 1.18M, largest
  at recall 0.99. At about 2 sigma, that resolves differences of 2 to 8%, 4 to 18% and 4 to 26%.

For GloVe, today's rule gives 2,000 at every size and the new rule gives 1,500, since every size is below 2.25M.
The tables give each S's time as a ratio to the best S at that size. Exact and threshold times are ratios to the
fastest S. Absolute times are in `tables.md`.

| N | S | seeds | approx: recall 0.9 / 0.95 / 0.99 | exact / threshold 0.0001 / threshold 0.01 |
|---|---|---|---|---|
| 0.1M | **200** | 3 | 1.01 / 1.00 / 1.00 | 1.72 / 2.00 / 1.70 |
| 0.1M | **300** (sqrt N = 316) | 5 | 1.00 / 1.01 / 1.05 | 1.44 / 1.66 / 1.46 |
| 0.1M | 500 | 5 | 1.07 / 1.09 / 1.17 | 1.22 / 1.37 / 1.25 |
| 0.1M | 700 | 3 | 1.17 / 1.19 / 1.22 | 1.13 / 1.23 / 1.15 |
| 0.1M | 1,000 | 3 | 1.22 / 1.27 / 1.33 | 1.06 / 1.15 / 1.10 |
| 0.1M | 1,500 (the rule) | 3 | 1.31 / 1.33 / 1.52 | 1.02 / 1.07 / 1.05 |
| 0.1M | 2,000 (today's rule) | 3 | 1.33 / 1.41 / 1.67 | 1.00 / 1.04 / 1.03 |
| 0.1M | 3,000 | 3 | 1.65 / 1.81 / 1.91 | 1.01 / 1.00 / 1.00 |
| 0.3M | **500** (sqrt N = 548) | 5 | 1.00 / 1.02 / 1.02 | 1.36 / 1.42 / 1.27 |
| 0.3M | **700** | 5 | 1.00 / 1.00 / 1.00 | 1.20 / 1.26 / 1.16 |
| 0.3M | **1,000** | 3 | 1.02 / 1.04 / 1.03 | 1.10 / 1.16 / 1.09 |
| 0.3M | 1,500 (the rule) | 3 | 1.09 / 1.09 / 1.13 | 1.04 / 1.06 / 1.03 |
| 0.3M | 2,000 (today's rule) | 3 | 1.18 / 1.17 / 1.20 | 1.01 / 1.02 / 1.01 |
| 0.3M | 3,000 | 3 | 1.33 / 1.31 / 1.46 | 1.00 / 1.00 / 1.00 |
| 1.18M | 500 | 3 | 1.15 / 1.16 / 1.15 | 1.47 / 1.46 / 1.31 |
| 1.18M | **700** | 3 | 1.03 / 1.03 / 1.03 | 1.30 / 1.30 / 1.20 |
| 1.18M | **1,000** (sqrt N = 1,088) | 5 | 1.00 / 1.00 / 1.00 | 1.18 / 1.18 / 1.12 |
| 1.18M | **1,500** (the rule) | 5 | 1.00 / 1.00 / 1.03 | 1.08 / 1.08 / 1.06 |
| 1.18M | 2,000 (today's rule) | 3 | 1.05 / 1.06 / 1.13 | 1.04 / 1.04 / 1.03 |
| 1.18M | 3,000 | 3 | 1.19 / 1.16 / 1.26 | 1.00 / 1.00 / 1.00 |

Bold marks the plateau: the sizes within about 5% of the best on the approximate queries. Against today's rule:

| N | the rule / today's rule (1,500 / 2,000), approx at recall 0.9 / 0.95 / 0.99 | exact / threshold 0.0001 / threshold 0.01 |
|---|---|---|
| 0.1M | 0.98 / 0.94 / 0.91 | 1.02 / 1.03 / 1.03 |
| 0.3M | 0.93 / 0.93 / 0.94 | 1.03 / 1.04 / 1.02 |
| 1.18M | 0.95 / 0.94 / 0.90 | 1.03 / 1.04 / 1.03 |

### What study C says about the rule

**The square root holds on GloVe.** GloVe's plateau sits around sqrt(N) at every size:
- **0.1M:** 200 to 300, with sqrt(N) at 316.
- **0.3M:** 500 to 1,000, with sqrt(N) at 548.
- **1.18M:** 700 to 1,500, with sqrt(N) at 1,088.

With LAION's 1,000 to 1,500 at 0.96M, 2,000 to 2,356 at 4.82M and 2,356 to 3,000 at 9.65M, that is two datasets,
six sizes and 100 to 512 dimensions on which the time-optimal S for approximate k-NN tracks sqrt(N). At 1.18M the
rule's 1,500 is on the plateau. Everywhere on GloVe the rule beats today's 2,000 on approximate queries, by 2 to
10%, for 2 to 4% on exact and threshold queries.

**The floor of 1,500 does not hold for approximate queries.** Below about 1M rows, the best S keeps falling with
sqrt(N). At 0.3M the rule's 1,500 is 9 to 13% off the best, just off the plateau. At 0.1M it is 31 to 52% off.

**The floor is a choice between query types, not an optimum.** Exact and threshold queries want few large clusters
at every size. At 0.1M, the approximate optimum (300) makes them 1.44 to 1.66 times slower than 3,000, while the
rule's 1,500 costs them 2 to 7%. In absolute terms at 0.1M, 300 instead of 1,500 saves 0.03 ms per approximate query
at recall 0.9 and 0.14 ms at 0.99, and adds 0.55 to 0.72 ms per exact or threshold query. The question is which
query type the default should favour below 1M rows:

| floor | approx, off the best (GloVe 0.1M / 0.3M; LAION 0.96M) | exact and threshold, off the fastest (same sizes) |
|---|---|---|
| none: S = sqrt(N) | on the plateau everywhere | 1.44 to 1.66 / 1.27 to 1.42; LAION 1.12 to 1.20 at 1,000 |
| 1,000 | 1.22 to 1.33 / 1.02 to 1.04 (on the plateau); text 0.99 1.28, else 1.00 to 1.03 | 1.06 to 1.15 / 1.09 to 1.16; 1.12 to 1.20 |
| 1,500 (the rule as it stands) | 1.31 to 1.52 / 1.09 to 1.13; 1.01 to 1.14 | 1.02 to 1.07 / 1.03 to 1.06; 1.06 to 1.12 |

If I had to change one thing, I would lower the floor to 1,000: S = max(1,000, sqrt(N)). That keeps GloVe at 0.3M
on its plateau. It is level with 1,500 at LAION 0.96M at recall 0.9 to 0.95, ahead on image queries at 0.99 and
behind on text queries at 0.99. It costs exact and threshold queries 6 to 20% where the rule as it stands costs
them 2 to 12%. Below about 0.3M, no floor serves both query types. Nothing in study C contradicts the sqrt(N) part
above 1M; the test above 9.65M is still owed, now on a cosine dataset.
