# Approximate k-NN speed-up

The goal was to cut the time approximate k-NN (`Adaptive::knn`, `knn_approx(q, k, psi)`) takes to reach a given
recall by 30%: at most 0.77 of the baseline's time, geometric mean over datasets, filters and recall 0.9 / 0.95 / 0.99,
k = 10, with no cell more than about 10% worse. The baseline is `e27453a` (identical in `rust/` to main `686c52f`);
the result is the integration branch at `b52b861`.

## Result

**Time to recall, new / base** (AVX2, two runs each, both builds' measured constants re-timed in the same session;
geomean of the 0.9 / 0.95 / 0.99 cells, range over the six cells of both runs in brackets):

| dataset | none | random-1 | random-25 | region-1 | region-25 | 15 cells |
|---|---|---|---|---|---|---|
| yahoo (384) | 0.52 (0.49-0.55) | 0.97 (0.93-1.02) | 0.80 (0.67-0.93) | 0.80 (0.67-0.90) | 0.62 (0.57-0.67) | **0.725** |
| LAION (512) | 0.52 (0.46-0.56) | 0.95 (0.92-0.98) | 0.53 (0.45-0.67) | 0.77 (0.75-0.79) | 0.52 (0.48-0.57) | **0.637** |
| arxiv (768) | 0.58 (0.55-0.60) | 1.01 (0.96-1.06) | 0.74 (0.57-0.85) | 0.69 (0.65-0.72) | 0.64 (0.56-0.69) | **0.718** |
| iNaturalist (2048) | 0.55 (0.47-0.58) | 1.09 (0.82-1.27) | 0.82 (0.59-0.98) | 1.01 (0.90-1.15) | 0.63 (0.57-0.70) | **0.793** |
| glove (100, guardrail) | 0.46 (0.33-0.58) | 0.94 (0.88-1.00) | 0.73 (0.66-0.84) | 0.90 (0.86-0.92) | 0.95 (0.69-1.17) | **0.769** |

- **Geometric mean over the four datasets of 384 dimensions and up: 0.716** (1.40x faster; 0.726 with glove). The
  target (0.77) is met on every one of them.
- AVX-512 build against the AVX-512 baseline, yahoo: 0.730.
- **Exact queries also faster, answers identical** (paired per-query ratio; `--exact`, 100 queries, 3 reps):

  | | yahoo | LAION | arxiv |
  |---|---|---|---|
  | exact threshold, ~10 / 100 / 1,000 / 10,000 rows | 0.84 | 0.87 | 0.83 |
  | exact k-NN, k = 10 | 0.83 | 0.87 | 0.83 |

- **Cells more than 10% worse** (see Known issues): iNaturalist random-1 (1.13-1.27 at 0.8-0.95), glove region-25 at
  0.99 (1.11-1.17); iNaturalist region-1 was 1.04-1.15 in one run and 0.90-1.01 in the other.

## How it was measured

- This container: 4 vCPU Intel Xeon (AVX-512), 15 GB. Builds on cores 0-2; every timed run on core 3 under one lock.
  AVX2 builds (`-C target-cpu=x86-64-v3`) are primary because the owner's machine is AVX2.
- Indexes: the compare suite's fits (G = 64 groups; iNaturalist 12), 100 queries, 5 filters.
- `ab-harness/ab.sh` loads both builds into one process and shuffles every (build, psi) cell per query; time to recall
  is interpolated on each build's recall/time curve (psi 2.5-8, psi = infinity excluded).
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
| study tooling | `4f62041` `833b022` `76382b0` `b52b861` | fine cycle counters (feature `fine`), `clcost` binary, `run2` `gsitu` / `gkern` / `gdump`, gate study test | none (outside the library) |

## Correctness

- Every refactor was checked bit for bit (`ab-harness/check.sh`): 0 of 4,200 answers and 0 plans differ on yahoo and
  LAION for each of the identical pieces (approximate at 6 psi x 5 filters, exact k-NN and thresholds).
- Exact queries: identical answers in every exact A/B (1,500 of 1,500 on the final build).
- `cargo test --release`: AVX2 121 passed, AVX-512 120 passed; the same 3 synth4k tests fail as on `e27453a`, with the
  same messages and the same exact-path hash (`f89e1481e5e9b6ed`).

## Decisions and what was ruled out

- **Always skipping the randomised levels ("lean") was built, then replaced.** It gave about 0.80 on its own, but it
  trades costs paid once per query (rotations, tables) for costs paid per row (stored vectors), which turns at scale
  and with stored vectors on disk, and it gave up the rotated reads. The cost-chosen gate replaced it:
  - in memory it never enters the randomised levels on yahoo, LAION, arxiv (k = 10 and 100) or a yahoo refit with 8x
    larger clusters, and enters on 2-10% of unfiltered iNaturalist queries. A survivor is sparse in its 32-row
    transposed code block, so the randomised levels cost 0.2-0.4 us a row there against 0.04-0.17 us for its stored
    vector; forcing them on was 1.3-1.9x slower;
  - with stored vectors read from disk (page cache emptied per query, priced reads) it enters on most clusters and is
    0.97 / 0.71 / 0.56 of always-lean at psi 4 / 5 / 6, about base's time;
  - in memory it is about 2% slower than always-lean (inside the noise).
- **Keeping the shared rotations resident in cache** was declined: it takes about 10 MB of cache from everything else.
- **8-bit fast-scan tables** (to bring level 0 from 2.3 ns a row towards ~0.5) would change the certified decisions.
- **A second prefetch stream into L2 for the bases** helps from DRAM but costs 8-13% when bases stream from the last-level
  cache, so its effect depends on the machine; left out.
- **A physical, cold-calibrated repack rule** measured within noise and would slow k-NN's level-1 compaction; left out.
- **Per-block pricing of the randomised levels** in the gate: its fit cannot separate blocks from rows with sparse
  survivors (ill-conditioned); reverted.

## After the final benchmark

- **Sigma rule (`0130038`), fixes iNaturalist random-1.** A sigma saves its cluster's direct read only if it leaves
  the cluster unread, which is unknown when it is priced: computing it loses at most the sigma, skipping it at most the
  read less the sigma. The rule takes the smaller worst loss: a sigma when `2 sig_us < direct(nv)` (was
  `sig_us < direct(nv)`). Both are measured constants; the 2 is where the two worst losses are equal, not a fit. In every
  cell sigmas minus clusters visited is about LOOKAHEAD - 1, so nearly every sigma's cluster was read anyway.
  - iNaturalist random-1 against base at recall 0.8 / 0.9 / 0.95 / 0.99: 1.00 / 1.00 / 1.01 / 0.87 (was 1.22 / 1.22 /
    1.20 / 1.00). Sigmas a query at psi 4: iNaturalist 26.5 -> 3.5, yahoo 33.3 -> 5.0, glove 204.7 -> 17.5 (random-1).
  - 15-cell geomean against `b52b861`, own constants re-timed, two runs: iNaturalist 0.974 / 0.968, yahoo 0.966 /
    0.986, LAION 1.007 / 0.985, glove 0.956 / 1.020; the unfiltered and 25% filters are unchanged. Against base:
    iNaturalist 0.770 / 0.752, yahoo 0.707, LAION 0.627, glove 0.730 (arxiv not yet re-run).
  - Exact queries do not use the rule (exact-path hash unchanged); tests as at `b52b861`.

## Known issues

- **iNaturalist random-1 (1.13-1.27 at recall 0.8-0.95), fixed by `0130038` (above).** The rule that decides whether to compute a cluster's sigma
  prices it at `sig_us < dir_us + row_us x visible rows`, assuming a sigma saves the whole read; in fact it saves it only
  when the cluster then goes unread, and most priced clusters are read anyway. The baseline's `sig_us` (7.0 us)
  over-priced sigmas by 1.5-2x against their in-query cost (3.2-4.9 us), which kept the rule from firing; the new
  build's 4.0 us is accurate, so it computes 5-7x the sigmas on clusters of about 20 visible rows. Restoring the old
  `sig_us` alone gives 0.80-0.92 of the current random-1 time. Accepted for now by the owner; the rule is being
  redesigned to weigh a sigma's value (follow-up below).
- **glove region-25 at recall 0.99 (1.11-1.17).** The planner now sends more clusters through the index path, whose
  level width loses about 0.6 points of recall at n = 100, so 0.99 needs a higher psi; faster at every psi. Guardrail
  dataset; the width rule was settled.
- **Recall at a fixed psi** moves where clusters move from direct reads to the index path (yahoo random-25 0.970 ->
  0.960 at psi 5, iNaturalist unfiltered 0.988 -> 0.979). Time to recall accounts for it.

## Follow-ups in progress

- **f32 query-side rotations** (owner-unparked; `notes/program/rotations/CLAIMS.md` E1 and the referee's notes in
  `notes/03-randomised.md`): allowance derived and tested, f64 matrices dropped at open. The kernel packs each matrix in
  32-row column panels with one fused multiply-add chain per output, so one group and a batch give bit-identical
  values; a batch reads each matrix once. Exact queries against `b52b861`, answers identical: yahoo 0.99 / 1.00, LAION
  0.99, arxiv 0.99, iNaturalist 0.96; `rot_us` 1.6-2.3x lower (iNaturalist 819 -> 361 us). Approximate k-NN is neutral
  on shared constants, but on its own constants iNaturalist unfiltered is 6.5% slower: with cheaper rotations the gate
  enters the randomised levels on 8-16% of clusters (was 0.1-3.7%) and those entries cost more than it predicts. Not
  merged until the gate's pricing is fixed (suspected: its constants timed on warm codes or warm rotation panels).
- **Per-block rotation on demand** (built, being measured): a level rotates only the blocks it codes (blocks not yet
  coded enter through norms), bit-identical to the whole rotation; the first randomised level needs about 5% of the
  rotation bytes (14% on iNaturalist). To land with the f32 rotations and the gate fix as one unit.
- **Depth-chosen entry into the randomised levels** was built and measured: no gain on today's builds (in memory it
  picks what in/out picks; on disk it reads to full depth), and its per-level costs are ill-conditioned (yahoo level 3
  fitted to 0 in four opens). Kept on a side branch; the gate stays in/out.
- int16 rotations need the referee's open points closed first (a certified spectral bound, the deep blocks).

## Reproducing

The harness is in `ab-harness/` (written for this container's layout: `SUITE_DATA=/home/user/suite-data`, venvs and
worktrees under `/home/user/ann-work`; see its README). Raw A/B outputs of the final benchmark are in `results/`.
