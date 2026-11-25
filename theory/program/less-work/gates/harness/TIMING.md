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

## One pass, slot by slot

- Every arm's index files are first read into the page cache, and every arm is opened once for the whole session.
- A **slot** is one arm, one query kind, one psi: every one of the 1,000 test queries once, each call timed with
  `time.perf_counter_ns` (the Python call overhead, a few microseconds, is the same for every arm).
- A **pass**: for each kind, 200 warm-up queries (psi 4.5) on each arm, then for each psi of the grid, one slot of
  every arm in turn (A B C), the arm order rotated each pass (B C A, C A B, ...). Arms are thus interleaved every
  0.5 to 30 seconds, not every few minutes: the first design (one block of all kinds and psi per arm, about 95 s,
  A B C) was abandoned after the noise run below showed the machine's speed moving by 10 to 40% within minutes.
- At least **3 passes** are kept (5 for the noise run).

## Calibration and discarded passes

- A fixed single-thread workload is timed before and after every pass: a compute part (40 products of a 256 x 512
  by a 512 x 512 float32 matrix, in cache) and a memory part (two sums over a 256 MB array, out of cache); each the
  **minimum** of 7 repetitions (a median of 5, tried first, moved 10 to 20% between consecutive readings on an idle
  core: the machine's own jitter, not a neighbour).
- If either part moves by more than **5%** between before and after, the pass is discarded and run again (up to 4
  extra passes). The drift from the session's reference and a short compute probe after every slot (its spread
  within the pass) are recorded with each pass, kept or not.

## Statistics

- Recall and counts are deterministic for an index (constants fixed): one `counts` run gives, per (kind, psi), mean
  recall@10 against the exact truth and the mean counts from `explain_approx` (clusters visited, read directly and on
  the index path, groups, spreads, rows touched, stored vectors read, rows past the deterministic levels), and the
  phases of `profile_approx` on 100 queries.
- An arm's time at a psi is the **robust mean**: each query's median over the kept passes, then the mean over the
  1,000 queries. A stall of the machine hits a run of queries in one pass; the per-query median removes it, while
  the mean over queries keeps the quantity the owner's study uses (mean time to a mean recall).
- Interpolation to a recall target (0.9, 0.95, 0.99): between the two grid points of psi whose mean recall brackets
  the target, linear in recall, geometric in the quantity (time or a count). Outside the grid it is not reported.
- The ratio between arms is of robust means at the target; beside it, the range over passes of the within-pass ratio
  of plain means, as a spread.
- Across seeds (builds): each seed's ratio (to the same seed's baseline arm, timed in the same session), then the
  mean over seeds, with the range over seeds.

## Resolution

See RESULTS.md section 1: the same index timed against itself (A A', 5 passes) gives robust ratios within
0.989–1.031 at every grid point and 0.997–1.023 at the recall targets. The smallest ratio this protocol resolves for
**one build** is therefore about ±3 to 5%; between configurations, build-to-build (seed) variance
dominates, and 3 seeds resolve no better than about 8 to 15% (leaves study, 24 November 2026).
