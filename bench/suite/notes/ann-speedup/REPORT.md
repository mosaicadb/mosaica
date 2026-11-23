# Approximate k-NN speed-up

The goal was to cut the time approximate k-NN (`Adaptive::knn`, `knn_approx(q, k, psi)`) takes to reach a given
recall by 30%: at most 0.77 of the baseline's time, geometric mean over datasets, filters and recall 0.9 / 0.95 / 0.99,
k = 10, with no cell more than about 10% worse. The baseline is `e27453a` (identical in `rust/` to main `686c52f`);
the result is the integration branch at `805f2e1` (benchmarked), plus a bit-identical clean-up after it (`f0131bd`).

## Result

**Time to recall, new / base** (AVX2, two runs each, both builds' measured constants re-timed in the same session;
geomean of the 0.9 / 0.95 / 0.99 cells, range over the six cells of both runs in brackets):

| dataset | none | random-1 | random-25 | region-1 | region-25 | 15 cells (run 1 / run 2) |
|---|---|---|---|---|---|---|
| yahoo (384) | 0.53 (0.49-0.55) | 0.83 (0.78-0.89) | 0.76 (0.62-0.90) | 0.72 (0.67-0.76) | 0.56 (0.47-0.62) | **0.669** (0.684 / 0.654) |
| LAION (512) | 0.52 (0.48-0.57) | 0.88 (0.84-0.95) | 0.53 (0.45-0.65) | 0.78 (0.73-0.83) | 0.52 (0.50-0.55) | **0.628** (0.621 / 0.635) |
| arxiv (768) | 0.58 (0.56-0.59) | 0.99 (0.91-1.07) | 0.63 (0.48-0.76) | 0.71 (0.67-0.74) | 0.60 (0.58-0.63) | **0.689** (0.687 / 0.690) |
| iNaturalist (2048) | 0.54 (0.51-0.57) | 0.87 (0.66-1.03) | 0.78 (0.54-0.97) | 0.91 (0.85-0.99) | 0.62 (0.54-0.70) | **0.730** (0.716 / 0.744) |
| glove (100, guardrail) | 0.40 (0.33-0.43) | 0.85 (0.73-0.94) | 0.75 (0.72-0.77) | 0.86 (0.84-0.87) | 0.79 (0.61-0.94) | **0.705** (0.707 / 0.702) |

- **Geometric mean over the four datasets of 384 dimensions and up: 0.678** (1.47x faster; 0.683 with glove). The
  target (0.77) is met on every dataset.
- **No cell is more than 10% worse.** The worst are arxiv random-1 (1.07 in one cell) and iNaturalist random-1 (1.03).
  Random-1 gains least because a query with 1% of rows visible reads every cluster directly, where only the per-row
  kernels and the sigma rule apply.
- AVX-512 build against the AVX-512 baseline, yahoo: 0.749.
- **Exact queries also faster, answers identical** (paired per-query ratio; `--exact`, 100 queries, 3 reps;
  500 of 500 answers identical on each dataset):

  | | yahoo | LAION | arxiv | iNaturalist |
  |---|---|---|---|---|
  | exact threshold, ~10 / 100 / 1,000 / 10,000 rows | 0.84 | 0.86 | 0.84 | 0.85 |
  | exact k-NN, k = 10 | 0.83 | 0.86 | 0.85 | 0.84 |

- Interim build `b52b861` (before the sigma rule, the f32 rotations and the gate's re-timed constants): 0.716 on the
  four datasets, with iNaturalist random-1 at 1.13-1.27 and glove region-25 at 0.99 at 1.11-1.17. Its outputs are kept
  in `results/b52b861/`.

## How it was measured

- This container: 4 vCPU Intel Xeon (AVX-512), 15 GB. Builds on cores 0-2; every timed run on core 3 under one lock.
  AVX2 builds (`-C target-cpu=x86-64-v3`) are primary because the owner's machine is AVX2.
- Indexes: the compare suite's fits (G = 64 groups; iNaturalist 12), 100 queries, 5 filters.
- `ab-harness/ab.sh` loads both builds into one process and shuffles every (build, psi) cell per query; time to recall
  is interpolated on each build's recall/time curve (psi 2.5-8, psi = infinity excluded). `ab-harness/ttr_table.py`
  makes the table above from its outputs.
- Noise (base against base): geomean of the 15 cells 0.96-1.02; a single cell under about 15% from one run is not real.
  The arms' own measured constants can differ by 1.5x between opens, which moves plans; changes that keep the plans
  were timed on shared constants, changes that alter them with each build's own constants re-timed and repeated.
- Profiles (`profile_all.py`) roughly double the per-block slots (REPACK, DECODE, BOUNDS, COMPACT); shares are a guide,
  the A/B decides.

## Where the time went (baseline, LAION psi 5, profiled shares)

Group setup 17% (14 groups a query at ~58 us; in situ 2-3x the isolated cost because each group is bought cold and
re-reads the shared rotations), index-path cluster setup 23% (45 clusters at ~26 us), survivor gather and compaction
23%, decode and bounds 16%, stored vectors 5.5%, unattributed 9%. The "~740 us unlabelled" of earlier profiles was the
slots the old script did not print.

## What changed

| lever | commits | change | answers |
|---|---|---|---|
| cluster setup | `435b4e8` `cb1737b` `d0c2491` | survivor state reused, not reallocated and zeroed per reader; only read-before-write accumulators zeroed; the choice's sorted range handed to the read; vectorised table combine; group tables written in place; next randomised tables prefetched. 27.1 -> 16.9 us per index-path cluster | identical |
| cost model | `f0bdc00` | `measure_once` times the index-path read with its sorted range given, as k-NN reads it (`cl_us` counted it twice) | identical under given constants |
| group setup | `da8c431` | AVX2 / AVX-512 basis kernels with prefetch and tree reductions; fused post-processing; a group's other arrays requested before the basis product. -8 to -12 us a group | identical (hash of every group's setup) |
| index path for k-NN | `c88bc4e` `ea95f5e` `b4a342c` `66cac71` | k-NN's index path is priced as it actually runs (its own constants `kcl_us`, `kcut_row_us`; it was priced at 2-4x its real cost, so filtered queries read directly). After the deterministic levels a cluster's survivors go through the randomised levels only when the measured costs say they pay: `live x (stored vector - randomised row) > randomised fixed + rotation still owed`, the rotation bought per group as group setup is, the levels read at psi / c as before (`RandGate`). `dir_us` timed on a one-row read, each path timed in its own pass | approximate plans change by design; exact unchanged |
| per-row kernels | `5ab355f` `4ce346f` `03b2995` `7f657b2` `1d7326e` | stored vectors prefetched four rows ahead (contiguous read at the memory-bandwidth floor: 91 -> 56 ns at n = 512); AVX2 compaction without reloads or variable-length copies; AVX2 survivor gather with a vector plan and OR-ed shuffles; gather read-ahead per source block; integer in-thresholds only where a block may take a row in; repack calibration from the least of nine windows | identical |
| sigma rule | `0130038` | a window cluster gets its sigma when the direct read it may save costs more than twice the sigma (was: more than the sigma). A sigma saves the read only if it leaves the cluster unread, unknown when it is priced: computing it loses at most the sigma, skipping it at most the read less the sigma; the rule takes the smaller worst loss. In every cell sigmas minus clusters visited was about LOOKAHEAD - 1, so nearly every sigma's cluster was read anyway. iNaturalist random-1 sigmas a query 26.5 -> 3.5 | approximate plans change; exact unchanged |
| f32 rotations | `0771e8b` `68fd78c` `cbb4f6e` `6404887` `8f6ad6c` `476be57` `e6d5e90` `80a668b` | query-side rotations in f32 with their allowance (`notes/program/rotations/CLAIMS.md` E1, the referee's notes in `notes/03-randomised.md`); f64 matrices dropped at open. Each matrix packed in 32-row column panels, one fused multiply-add chain per output, so one group alone and a batch give bit-identical values; a batch reads each matrix once; the panel stream prefetched 6 KB ahead. `rot_us` at open (AVX2): yahoo 7.6 -> 4.0, LAION 17.9 -> 6.7, arxiv 78.7 -> 20.8, iNaturalist 855 -> 223 us | exact identical (500 of 500 on every dataset); approximate identical under the same constants |
| gate's constants | `805f2e1` | the randomised levels' costs (`rcl_us`, `rrow_us`) timed on the clusters a query sends through them, each at the k-th best a query meets it at (the first cluster against its own k largest-key rows, as k-NN reads it), fitted in microseconds. They were timed only at the last k-th best, where ~10 rows a cluster pass the deterministic levels, and under-predicted the in-query cost 2.9-4.5x on iNaturalist; with cheaper rotations the gate then entered where it did not pay (unfiltered iNaturalist 6.5% slower). Now 0.76-1.47x | approximate plans change; exact unchanged |
| study tooling | `4f62041` `833b022` `76382b0` `b52b861` `0fea99e` `15db3eb` `6dd662b` `3ed5b76` | `clcost` binary, `run2` `gsitu` / `gkern` / `gdump` / `rates` / `rotbench`, gate study test (the `fine` cycle counters used for the study were removed in the clean-up) | none (outside the library) |
| review clean-up | 26 commits, `6a9189f`..`f0131bd` | from a review of the whole delta: k-NN docs describe the gate (they still described always-lean); randomised-level timing takes the whole cluster on norm-sorted indexes (none of the five benchmark indexes is); VNNI / VBMI / VBMI2 kernels gated on their own features with the AVX2 forms as fallback, and a CPU check at build and open that fails clearly instead of on an illegal instruction; one generic f32 / f64 rotation panel for both ISAs; `enum RandLevels { All, Never, Gated }` for two flags and an option; one prefetch helper for seven loops; `measure_once` helpers; dead code and the `fine` counters removed; the next level's tables requested only when the read will take that level; tests for the lazy in-thresholds, the extended table combine and gate decisions that follow the live rows. Library -145 lines, study code -65, tests +199. Answers bit-identical (`check.sh` 0 of 4,200 on yahoo, LAION, iNaturalist); timing neutral (15-cell 0.997-1.009 shared constants, exact iNaturalist 0.986, arxiv 1.001) | identical |

## The gate in practice

- **In memory it never sends a cluster through the randomised levels** on yahoo, LAION, arxiv or iNaturalist (k = 10,
  psi 4 and 6, all filters; `results/805f2e1/gate-*.txt`): a row through them costs more than its stored vector at
  every visible share (yahoo, LAION, arxiv), or about the same so that the fixed cost is never recovered (iNaturalist,
  where the gate decides on 5-20 clusters a query and declines them all). A survivor is sparse in its 32-row transposed
  code block, so the randomised levels cost 0.09-0.38 us a row there (`rrow_us`) against 0.02-0.39 us for its stored
  vector (`row_us` by visible share).
- **With stored vectors read from disk** (page cache emptied per query) it enters on most clusters: 2.3 / 5.3 / 11.8
  clusters a query at psi 4 / 5 / 6 on yahoo, saving about 1,800-2,500 stored-vector reads and 14-24 ms a query against
  never entering. The choice is the cost comparison measured on the machine, not a fixed policy, so it moves with scale
  and storage.

## Correctness

- Every refactor was checked bit for bit (`ab-harness/check.sh`): 0 of 2,100-4,200 answers and 0 plans differ for each
  identical piece (approximate at 6 psi x 5 filters, exact k-NN and thresholds; yahoo and LAION, the f32 rotations also
  arxiv and iNaturalist).
- Exact queries: identical answers in every exact A/B (2,000 of 2,000 on the final build).
- `cargo test --release` at the branch tip: AVX2 126 passed, AVX-512 125 passed (and an AVX-512 build without VNNI /
  VBMI / VBMI2 passes the same); the same 3 synth4k tests fail as on `e27453a`, with the same messages and the same
  exact-path hash (`f89e1481e5e9b6ed`).
- The benchmark above ran on `805f2e1`; the clean-up after it is bit-identical in answers and plans and within noise in
  time (row above).

## Decisions and what was ruled out

- **Always skipping the randomised levels ("lean") was built, then replaced** by the cost-chosen gate. It trades costs
  paid once per query (rotations, tables) for costs paid per row (stored vectors), which turns at scale and with stored
  vectors on disk, and it gave up the rotated reads. In memory the gate is within noise of always-lean.
- **Per-block rotation on demand** (a randomised level rotates only the blocks it codes; bit-identical to the whole
  rotation) was built and measured, then dropped for its complexity: exact queries 1.000-1.008 against the f32 build
  (from level 1 every block is needed on yahoo, LAION and arxiv), and with the gate's old constants it made unfiltered
  iNaturalist 8.8% slower by making the first randomised level cheap to enter. Branch `exp/trackB` (not merged).
- **A depth-choosing gate** (enter the randomised levels and stop at the depth the costs favour) gained nothing measurable
  (in memory it picks what in/out picks; on disk it reads to full depth) and its per-level costs are ill-conditioned
  (yahoo level 3 fitted to 0 in four opens). Branch `exp/trackD-depth` (not merged).
- **Pricing a sigma only when a decision is undecided** over the cluster's bounds (bound-based): the bounds are too wide
  to rule out more than a few sigmas (iNaturalist random-1 16.4 -> 16.2 at psi 3). Branch `exp/trackD-lazy`.
- **Keeping the shared rotations resident in cache** was declined: it takes about 10 MB of cache from everything else.
- **int16 rotations** need the referee's open points closed first (a certified spectral bound, the deep blocks).
- **8-bit fast-scan tables** (to bring level 0 from 2.3 ns a row towards ~0.5) would change the certified decisions.
- **A second prefetch stream into L2 for the bases** helps from DRAM but costs 8-13% when bases stream from the last-level
  cache, so its effect depends on the machine; left out.
- **A physical, cold-calibrated repack rule** measured within noise and would slow k-NN's level-1 compaction; left out.
- **Per-block pricing of the randomised levels** in the gate: its fit cannot separate blocks from rows with sparse
  survivors (ill-conditioned); reverted.

## Known issues

- **Recall at a fixed psi** moves where clusters move from direct reads to the index path, and the sigma rule prices
  fewer sigmas (yahoo random-1 0.951 -> 0.975 at psi 4; random-25 0.970 -> 0.958 at psi 5). Time to recall accounts
  for it; a caller who fixes psi sees a different recall.

## Follow-ups

- `run_cluster` is about 720 lines; splitting it (per-level table setup, the integer-to-float switch, the gate
  decision) was left out of the clean-up because changed inlining could cost time; to be done with an A/B.
- Study-code leftovers: run2's own `Fx`, a duplicated TLB-eviction loop, rotbench's f64-rows arm.

## Reproducing

The harness is in `ab-harness/` (written for this container's layout: `SUITE_DATA=/home/user/suite-data`, venvs and
worktrees under `/home/user/ann-work`; see its README). Raw A/B outputs of the two benchmark rounds are in
`results/805f2e1/` (final) and `results/b52b861/` (interim), each with its `run.sh`.
