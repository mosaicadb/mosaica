# Open-cost study: results

**Status: in progress.** Part 1's tables are written as they come.

Question (the owner, through the track's coordinator): what it costs the approximate k-NN reader to open a cluster,
what can be done about it, and what that means for small cells. Every time is THIS MACHINE's (a shared 4-core VM,
TIMING.md of the harness), profiled with the time-stamp counter; the unit that travels is **u, one first-level row
read**: the cycles of level 0's blocks over the rows entering level 0, in the same run.

## 0. Where the 8.1 µs came from, and what it is

[measured by the harness, glove, 1.18M × 100, 2,000 rows a cluster, `compute-constants.txt`; read from the code,
`crates/liminal/src/v2/adaptive.rs` `measure_once`]

The figure is the library's cost-model constant `cl_us`, not a measurement of an opening. `measure_once` visits 32
clusters per pseudo-query (8 corpus rows, 4 visible shares), each once on the index path with a fresh reader primed at
the 10th and 100th best score, and fits time = `cl_us` + `cut_row_us[s]` × (rows the sorted range leaves) by relative
least squares. So:

- `cl_us` is an **intercept**: whatever does not scale with the rows the range leaves, *including* the sorted range
  (q·m in f64, the cut, the two binary searches), the candidate list, the opening, the stored-vector call; and
  whatever curvature the line leaves (rows of the best clusters go deeper than rows of far ones), with a relative
  weighting that favours the short visits.
- It is timed **without the level width** (k-NN sets `with_width(psi)`; the timing does not), with its group already
  set up, and it is cold for the first visit and warm for the second threshold.
- The "300 row reads" divides it by `cut_row_us_1` (0.022 to 0.031 µs), the fitted slope per row the range leaves
  (each row's whole path: levels and, if it survives, its stored vector), which is not a first-level row read.
- On LAION the same constant is 5.2 to 10.3 µs across sizes and seeds (8.9 / 9.7 at 1,000 rows, 5.2 / 5.6 / 8.6 at
  2,000, 10.3 / 7.9 at 4,000): its seed-to-seed spread is as large as its size trend.
- What it leaves out matters most on glove: G = round(N / (0.5 n²)) gives **237 groups for 592 clusters**, so nearly
  every opening on glove is also its group's first, and pays `grp_us` (not timed on glove by the harness; 35 to 55
  µs on LAION at n = 512, 8 groups).

The instrumented reader below measures the opening in place instead.

## 1. Anatomy

[measured; 1,000 queries per kind (unprofiled time: mean over queries of the least of 2 runs), phases summed over 500
profiled queries; arm 0 of `src-opt` = the library's reader with time-stamp counters; `scripts/battery.sh`,
`anatomy.py`, `analyse.py`, `tables.py`; core 1 alone, after the 01:15 restart; interpolated to recall 0.9 and 0.95
between bracketing psi. Profiling adds about 15 to 20% to a query; shares are of the profiled query and 2 to 5% of
it is left unattributed (loop overhead, timer reads).] u is one first-level row read in the same run: **6.7 to 7.5
ns on every dataset** (level 0 is 16 B a row whatever n). Done so far: glove 2,000; LAION 1,000 and 2,000, text and
image. Still running or not run: glove 1,000 / 4,000, LAION 4,000, yahoo (see the end of this section).

| index, queries | recall | time µs (u = ns) | opened / direct / groups | candidates / vectors | routing / group_setup / opening / per_row_prep / level_rows / stored_vectors (% of query) | opening a cluster: u (µs) | group set-up: u (µs) | opening's lines, u: centre products, integer step, width, tables, level set-up, run_cluster fixed, prelude |
|---|---|---|---|---|---|---|---|---|
| glove_pc2000_s0 item | 0.90 | 1510 (6.8) | 8.6 / 13.3 / 5.3 | 25848 / 24667 | 6 / 6 / 4 / 9 / 20 / 51 | 1130 (7.7) | 2939 (20.1) | 130, 264, 191, 221, 143, 100, 73 |
| glove_pc2000_s0 item | 0.95 | 2923 (6.9) | 17.8 / 28.8 / 10.3 | 51968 / 51262 | 6 / 6 / 4 / 8 / 19 / 54 | 1052 (7.2) | 2832 (19.4) | 128, 251, 187, 195, 131, 76, 78 |
| laion_pc1000_s0 image | 0.90 | 663 (7.0) | 7.3 / 0.4 / 1.7 | 8518 / 586 | 17 / 14 / 13 / 9 / 30 / 12 | 1717 (12.0) | 8212 (57.5) | 184, 224, 194, 838, 113, 81, 72 |
| laion_pc1000_s0 image | 0.95 | 949 (6.9) | 15.7 / 0.6 / 2.2 | 18282 / 689 | 16 / 12 / 16 / 10 / 33 / 9 | 1513 (10.5) | 8295 (57.4) | 178, 227, 178, 688, 99, 57, 76 |
| laion_pc1000_s0 text | 0.90 | 1911 (7.5) | 23.1 / 1.4 / 3.2 | 24847 / 1342 | 10 / 11 / 15 / 7 / 42 / 12 | 1959 (14.6) | 9971 (74.6) | 211, 214, 174, 1077, 128, 75, 72 |
| laion_pc1000_s0 text | 0.95 | 3321 (7.3) | 50.0 / 2.1 / 4.4 | 52943 / 1630 | 10 / 8 / 18 / 7 / 47 / 8 | 1868 (13.6) | 9844 (71.9) | 180, 206, 171, 1040, 130, 62, 73 |
| laion_pc2000_s0 image | 0.90 | 732 (7.4) | 6.2 / 0.0 / 1.8 | 13536 / 649 | 12 / 14 / 10 / 11 / 38 / 12 | 2143 (15.9) | 10323 (76.6) | 189, 279, 239, 1045, 162, 128, 82 |
| laion_pc2000_s0 image | 0.95 | 1045 (6.7) | 13.4 / 0.0 / 2.4 | 29606 / 662 | 11 / 11 / 12 / 13 / 41 / 8 | 1669 (11.2) | 8954 (60.1) | 177, 242, 195, 766, 120, 76, 82 |
| laion_pc2000_s0 text | 0.90 | 2159 (6.8) | 25.9 / 0.0 / 3.5 | 51875 / 1298 | 8 / 9 / 13 / 11 / 47 / 9 | 1922 (13.1) | 10140 (69.1) | 177, 233, 195, 1004, 129, 96, 80 |
| laion_pc2000_s0 text | 0.95 | 3732 (6.9) | 53.6 / 0.0 / 4.8 | 106802 / 1324 | 8 / 8 / 15 / 12 / 51 / 5 | 1804 (12.5) | 10821 (75.0) | 169, 230, 188, 927, 125, 75, 83 |

Per-unit costs (u): rows by level, a cluster's table by level, a stored vector, a centre score, per candidate (item scale, thresholds, list):

- glove_pc2000_s0 item @0.90: rows 1.0, 4.4, 8.7, 7.2; tables 114, 148, 428, 410; vector 5.3; centre 1.77; candidate 0.89
- glove_pc2000_s0 item @0.95: rows 1.0, 5.4, 11.7, 8.6; tables 107, 147, 418, 404; vector 5.2; centre 2.12; candidate 0.80
- laion_pc1000_s0 image @0.90: rows 1.0, 2.9, 5.2, 6.2, 10.9, 20.0; tables 93, 102, 219, 348, 476, 728; vector 20.0; centre 5.99; candidate 0.99
- laion_pc1000_s0 image @0.95: rows 1.0, 3.7, 6.6, 7.8, 12.9, 21.6; tables 93, 102, 207, 307, 450, 733; vector 20.6; centre 6.36; candidate 0.82
- laion_pc1000_s0 text @0.90: rows 1.0, 3.1, 7.0, 8.7, 15.2, 20.6; tables 84, 94, 182, 278, 382, 635; vector 27.4; centre 6.31; candidate 0.82
- laion_pc1000_s0 text @0.95: rows 1.0, 2.7, 7.9, 10.1, 17.3, 24.3; tables 83, 99, 175, 264, 362, 658; vector 25.4; centre 8.38; candidate 0.70
- laion_pc2000_s0 image @0.90: rows 1.0, 2.5, 4.7, 5.7, 10.0, 20.3; tables 123, 135, 300, 459, 622, 963; vector 26.3; centre 9.90; candidate 1.08
- laion_pc2000_s0 image @0.95: rows 1.0, 3.0, 5.3, 6.2, 10.0, 18.3; tables 103, 127, 240, 361, 526, 851; vector 24.0; centre 8.56; candidate 0.85
- laion_pc2000_s0 text @0.90: rows 1.0, 3.1, 6.5, 8.4, 11.2, 12.5; tables 95, 122, 207, 309, 438, 738; vector 26.0; centre 7.75; candidate 0.77
- laion_pc2000_s0 text @0.95: rows 1.0, 3.2, 8.1, 10.0, 14.8, 14.6; tables 91, 119, 191, 281, 408, 689; vector 25.8; centre 10.00; candidate 0.71

**What the numbers say.**

- **The 8.1 µs stands on glove as the opening alone, and is not the fixed cost.** Opening one cluster on the index
  path costs 1,050 to 1,130 u = 7.2 to 7.7 µs on glove (n = 100) and 1,500 to 2,150 u = 10.5 to 16 µs on LAION
  (n = 512). In the harness's unit (a row the range leaves, about 3.5 u) the glove figure is the "300 rows"; in
  first-level rows it is about 1,100. The largest line is the cluster's **level tables** (700 to 1,100 u on LAION,
  rising with the level: 90 to 120 u for each deterministic level, 200 to 960 u for each randomised one, so a
  cluster whose rows reach level 5 pays about 2,000 u of tables alone); then the integer step (210 to 280 u), the
  width (170 to 240), the centre products (130 to 210), the level set-up (100 to 160) and run_cluster's fixed part.
  Cold misses were not separated from compute (the warm probe `open_probe` is built but was not run).
- **Group set-up is the larger fixed cost per occurrence**: 2,800 to 2,900 u = 19 to 20 µs a group on glove
  (n = 128), 8,200 to 10,800 u = 57 to 77 µs a group on LAION (n = 512), in three near-equal parts: the basis
  product, the randomised blocks' rotation (done at the first randomised level read) and the group's tables. Per
  query it costs 6 to 14% (as much as the openings on LAION image).
- **On glove the fixed costs are avoided rather than paid**: of 47 clusters visited at recall 0.95, 29 are read
  directly (0.6 groups per opened cluster under G = N/(0.5 n²) = 237), so opening and group set-up are only 4% and
  6% of the query while **stored vectors are 51 to 54%** (51,000 vectors at 5.2 u each). On LAION (8 groups) every
  cluster is opened (0 to 2 direct), opening is 10 to 18% and group set-up 8 to 14%.
- **Routing in the leaves study's sense** (centre scores + order) is only 2 to 5% here at 1M; spreads add 3 to 4%
  and the path choice (whose main cost is a second computation of each cluster's sorted range) 2.5 to 3%. The
  opening and group lines together (17 to 28% on LAION) are larger than all of routing.
- **The prize** if opening and group set-up were free (their lines removed, path choice unchanged): LAION 22 to 28%
  of the query (text 2,000: 23%; image 2,000: 23 to 24%; text 1,000: 26%; image 1,000: 27 to 28%); glove 10%
  directly, plus whatever re-routing the 29 direct clusters to the index path would save. That second term is not
  measured (the counterfactual run with the constants set to zero was queued, not run).
- Cluster size, 1,000 against 2,000 rows (LAION): opening a cluster costs about the same, and the 1,000-row index
  opens about as many clusters for half the candidates at text recall 0.95 (50 against 54), so the opening's share
  rises from 15 to 18% (text) and 12 to 16% (image).

## 2. Options (in progress)

Arms built behind `Index.set_opt` (`scripts/opt_arms.py`, applied to `work/open-cost/src-opt`): O_CUT (hand the
sorted range and q·m computed by the path choice to the visit; today both are computed twice per index-path cluster),
O_STEP (the integer step from the units' range bounds, 6 bytes a unit, instead of `det_spans`' pass over every
combined unit), O_PF (prefetch the likeliest next cluster's opening data), O_BUF (no candidate-list allocation a
visit). **Answers unchanged** [measured, glove_pc2000_s0, 1,000 queries, psi 4 and 4.5]: every arm and all four
together return the same ten ids as the library on 1,000 of 1,000 queries. Not yet timed; no patch files beyond
`patches/00-instrumentation.diff` yet. Part 3 not started.

## Not done at hand-back (run ended by the hand-back mechanism, not by a block in the work)

- Part 1: glove 1,000 / 4,000, LAION 4,000 and yahoo 1,000 were running in `scripts/battery.sh` (outputs land in
  `out/anatomy_*.json`; `scripts/tables.py out/anatomy_*.json` regenerates the table above). yahoo 2,000 was lost
  in the restart and not rebuilt. The zero-cost counterfactual was not run.
- Part 2: `scripts/part2.sh` (all arms, interleaved, 5 passes, glove and LAION at 1,000 and 2,000, with the
  identical-ids check on LAION) is queued to start when the battery ends (`out/part2.log`, `out/ab_*.json`).
  Patches written: `patches/01-reuse-sorted-range.diff`, `02-integer-step-bound.diff`,
  `03-prefetch-next-opening.diff`, `04-candidate-buffer.diff` (not compiled on their own; the same code compiled
  and ran behind switches in `src-opt`). The fewer-groups rebuild of glove (`GROUPS=16|64 scripts/build_idx.sh
  glove 2000 0`) and the batched basis product were not run.
- Part 3 not written.
