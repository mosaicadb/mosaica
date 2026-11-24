# Timing protocol (harness)

What `run_lib.py time` does, and why. The machine is a shared 4-core cloud VM (Intel Xeon at 2.1 GHz, 15 GB, AVX-512):
absolute times on it are not to be trusted, so every figure quoted from it is a **ratio between arms timed in the same
session**, with its spread. Absolute times appear only in the output files, marked "this machine".

## Placement

- Queries: one thread, the whole timing process under `taskset -c 3` (`run_lib.py` re-executes itself so), with
  OpenBLAS / OpenMP / MKL / Rayon at one thread. The library's own query pool is one thread (`pyliminal.Index`).
- Builds (fit and Rust encode): `taskset -c 2,3`, two threads. A build holds `WORK/BUILD.lock`; a timing or
  counting run holds `WORK/TIME.lock`. Each waits for the other's lock, so no build of this harness runs while
  anything is timed. Other agents are meant to stay on cores 0 and 1 (see NOTEBOOK.md: not all of them do).
- The library's cost constants (`measured_costs`, which steer its path choice) are timed at the first open of an
  index and cached in the index directory (`compute-constants.txt`). That first open happens in `run_lib.py counts`,
  under the same placement and lock as timing. Thereafter they are fixed, so counts are identical on every open.

## One block, one pass

- A **block** is one arm (an index) timed once: open the index, 200 warm-up queries (psi 4.5), then for each query
  kind and each psi of the arm's grid, every one of the 1,000 test queries once, each call timed with
  `time.perf_counter_ns` (the Python call overhead, a few microseconds, is included and is the same for every arm).
  The block's statistic for a (kind, psi) is the mean time per query; medians and 90th percentiles are kept too.
- A **pass** is one block of every arm, interleaved: A B C, and the order rotated each pass (B C A, C A B, ...), so a
  drift over the session does not fall on one arm.
- At least **3 passes** are kept.

## Calibration and discarded passes

- A fixed single-thread workload is timed before and after every block: a compute part (40 products of a 256 x 512
  by a 512 x 512 float32 matrix, in cache) and a memory part (two sums over a 256 MB array, out of cache); each the
  median of 5 repetitions.
- If either part moves by more than **3%** between the block's before and after, the whole pass is discarded
  (pairing between arms is kept only within a clean pass) and run again, up to 3 extra passes. The drift of each
  block's calibration from the session's reference (taken at the start) and the 1-minute load are recorded too.

## Statistics

- Recall and counts are deterministic for an index (constants fixed): one `counts` run gives, per (kind, psi), mean
  recall@10 against the exact truth and the mean counts from `explain_approx` (clusters visited, read directly and on
  the index path, groups, spreads, rows touched, stored vectors read, rows past the deterministic levels), and the
  phases of `profile_approx` on 100 queries.
- Interpolation to a recall target (0.9, 0.95, 0.99): between the two grid points of psi whose mean recall brackets
  the target, linear in recall, geometric in the quantity (time or a count). Outside the grid it is not reported.
- Per pass, the time at the target is interpolated for each arm, and the **ratio to the baseline arm within that
  pass** is formed. The reported ratio is the **median over passes** of that within-pass ratio, with its range
  (min, max) over passes. Counts' ratios have no spread within a build.
- Across seeds (builds), the time at a target is first the median over passes for each build, then the mean over
  builds; the ratio between cluster sizes is of those means, and the seed spread (standard deviation over builds,
  in % of the mean) is reported beside it.

## Resolution

See RESULTS.md, "Noise floor": the same index timed against itself (A A', 5 passes) gives the spread of a
within-pass ratio on this machine. The smallest ratio this protocol resolves for **one build** is about two
standard deviations of the median-of-passes ratio; between configurations, build-to-build (seed) variance
dominates, and 3 seeds resolve no better than about 8 to 15% (leaves study, 24 November 2026).
