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

## 1. Anatomy (in progress)

**Preliminary, not to be quoted as a result** [measured, glove_pc2000_s0, 200 item queries, psi 4 and 5,
`scripts/anatomy.py` + `analyse.py`, taken while an index build shared core 1, so absolute times are inflated; the
shares and the units are less affected]. At recall 0.95 (interpolated), per query:

| | share of the query | per unit |
|---|---|---|
| stored vectors (mostly clusters read directly: 29.5 of 47.7 visited) | 57% | 5.7 u a vector |
| level rows (52,940 enter level 0; 4,683 level 1) | 18% | 1, 6.4, 7.8, 7.7 u a row at levels 0 to 3 |
| per-candidate preparation (item scales, integer thresholds, candidate list) | 10% | 0.95 u a candidate |
| **opening, 18.2 clusters opened** | **5%** | **≈ 1,470 u ≈ 18 µs a cluster** (q2w 190, integer step 240, width 120, tables 400, run_cluster's fixed part 420, rest 100) |
| **group set-up, 10.4 groups** | **4%** | **≈ 2,000 u ≈ 25 µs a group** (basis, rotation, group tables about a third each) |
| routing (centre scores 1 u a centre, order, spreads, path choice) | 4% | |

u = 12.5 ns here (level 0's 16 B a row at n = 128). In these units the opening is about 5 times the "300 row
reads" of the cost model, because the model's row is a fitted slope per row the range leaves (about 2 to 3 u), not a
first-level row. On glove the reader already avoids most openings by reading half the clusters directly, which is
why stored vectors dominate: the fixed costs (opening + group) shape the path choice more than the time they take.

The full battery (glove, yahoo, LAION at 1,000 / 2,000 / 4,000 rows, recall 0.9 and 0.95; `scripts/battery.sh`,
outputs `out/anatomy_*.json`) was started on a quiet core 1 after the 01:15 restart and had not finished when this
study was handed back.

## 2. Options (in progress)

Arms built behind `Index.set_opt` (`scripts/opt_arms.py`, applied to `work/open-cost/src-opt`): O_CUT (hand the
sorted range and q·m computed by the path choice to the visit; today both are computed twice per index-path cluster),
O_STEP (the integer step from the units' range bounds, 6 bytes a unit, instead of `det_spans`' pass over every
combined unit), O_PF (prefetch the likeliest next cluster's opening data), O_BUF (no candidate-list allocation a
visit). **Answers unchanged** [measured, glove_pc2000_s0, 1,000 queries, psi 4 and 4.5]: every arm and all four
together return the same ten ids as the library on 1,000 of 1,000 queries. Not yet timed; no patch files beyond
`patches/00-instrumentation.diff` yet. Part 3 not started.
