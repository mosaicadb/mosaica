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
