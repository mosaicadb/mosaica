# Infra: data, baseline wheels, timing harness (infra agent)

Everything here: scripts in `/home/user/ann-work/infra/`, data in `SUITE_DATA=/home/user/suite-data`, baseline
results in `/home/user/ann-work/results/baseline/`, A/B outputs in `/home/user/ann-work/results/ab/`.

## Status (updated as pieces land; last: 12:35)

| piece | state |
|---|---|
| AVX2 baseline venv `/home/user/ann-work/venv-base-avx2` (clean worktree `/home/user/ann-work/wt/base` at e27453a, `-C target-cpu=x86-64-v3`) | **ready** (build 540 s on the busy machine) |
| native (AVX-512) venv `/home/user/ann-work/venv-base-native` | **ready** (611 s) |
| yahoo-minilm-384-normalized (K 339, **G 64**) | **ready**: prep, fit, kept index `work/<ds>/vexact/index`; profile + noise floor done (6, 7) |
| laion-clip-512-normalized (K 500, **G 64**; learn sample 100,000 in prep/learn.npy) | **ready**: prep, fit, kept index; profile + noise floor done (6, 7) |
| glove-100-angular (K 592, G 64) | **ready**: prep, fit, kept index (no profile/noise run: guardrail) |
| arxiv-nomic-768-normalized (G 64), inaturalist-resnet-2048-cosine (G 12) | prep ready; arxiv fit done 12:28 (27 min), encoding; iNat fit next. A line is appended below when each kept index is ready |
| build_wheel.sh, ab.sh, check.sh, profile_all.py, profile_table.py, share_constants.py, noise_summary.py | **ready and tested** |

- 12:34 **arxiv-nomic-768-normalized ready** (K 672 G 64; fit done in 1643 s, opened/encoded in 291 s; constants on core 3: grp_us=149.04999999999998; see logs/fit64-arxiv-nomic-768-normalized.log). Not profiled / no noise run.

- 13:14 **inaturalist-resnet-2048-cosine ready** (K 250 G 12; fit done in 1471 s, opened/encoded in 850 s; constants on core 3: grp_us=1315.64; see logs/fit64-inaturalist-resnet-2048-cosine.log). Not profiled / no noise run.

**READ THIS: group count.** The compare suite's (owner's) fits under `fit/` use the EARLIER by-n group rule,
G = min(64, K, N // (20 n0)) = 64 groups on yahoo, LAION, glove, arxiv and 12 on iNaturalist ("the pinned count" in
PLAN.md's group-count table). fit.py at e27453a defaults to the newer rule round(N / (0.5 n0^2)) = 9 (yahoo), 8 (LAION),
237 (glove), 5 (arxiv), 1 (iNat), which the owner timed but did not adopt ("Not decided"). Evidence: the yahoo kept
work dir at G 64 is 1.2054 GiB, the published `results/compare/yahoo.../builds.csv` says 1.205 (at G 9: 1.174); the
brief's "~10 group setups per query" on LAION is impossible with 8 groups. So `fit/` and `work/` here are **G as
benchmarked** (`fit.py ... --groups 64`, iNat `--groups 12`); the new-rule fits (yahoo G 9, LAION G 8, glove G 237) were
deleted at 16:30 for disk; re-create with `NGROUPS=default FITROOT=$SUITE_DATA/fit-newrule WORKROOT=$SUITE_DATA/work-newrule infra/fit_index.sh DS`. The group-setup share of
query time depends strongly on this (LAION psi 5 unfiltered at G 8: ~5% of QUERY; see 6).

## 1. Building a wheel from your worktree into your venv

```bash
/home/user/ann-work/infra/build_wheel.sh /home/user/ann-work/wt/<you> /home/user/ann-work/venv-<you>-avx2 avx2
/home/user/ann-work/infra/build_wheel.sh /home/user/ann-work/wt/<you> /home/user/ann-work/venv-<you>-native native
```

Creates the venv if missing (python 3.13 via `uv venv`; numpy h5py matplotlib pyyaml maturin scipy), builds
`bench/annb/vexact-py` (which compiles `rust/` of THAT worktree) on cores 0-2 with `CARGO_BUILD_JOBS=2`, and
force-reinstalls the wheel (`uv pip install --force-reinstall --no-deps`). `avx2` = `RUSTFLAGS="-C target-cpu=x86-64-v3"`
(primary), `native` = `-C target-cpu=native` (AVX-512). Separate cargo target dirs per flavour (`target-avx2`,
`target-native` inside `bench/annb/vexact-py` of the worktree), so switching flavour does not rebuild everything.
`VENV/vexact-build.txt` records worktree, commit, number of dirty files, hash of the diff, flags; ab.py prints it.
Note `rust/.cargo/config.toml` (native) is not read when building from `bench/annb/vexact-py`: always pass a flavour.

## 2. Data (SUITE_DATA=/home/user/suite-data)

- `prep/<ds>/`: bench/suite/run.py `compare --stages prep` (100 queries; filters none, random-1, random-25, region-1,
  region-25; k 10; threshold shares 1e-4, 1e-2, 1e-1), `--no-f16 --drop-hdf5` (`infra/prep_ds.sh DS`).
- `fit/<ds>/`: `rust/tools/fit.py prep/<ds>/corpus32.npy --metric angular --basis dual --groups G` (clusters by N:
  2,000 per cluster; G by the earlier rule, see the box above), plus `--query-sample prep/<ds>/learn.npy` on LAION
  (out of distribution), as systems/vexact.py runs it (`infra/fit_index.sh DS`). **Pure fit: never open it; copy it**
  (`cp -al`) per build.
- `work/<ds>/vexact/index/`: the compare suite's kept index (`_from_fit`: large .npy hard-linked, the rest copied),
  encoded by the AVX2 baseline wheel with the default build (deterministic levels 16 and 32 bytes), constants timed on
  core 3 under the lock (`infra/fit_index.sh DS`). profile_phases.py / profile_all.py default to it. Do not open it
  with another build (it would re-encode it in place); use your own copy (ab.sh does that for you).
- `ab/<ds>/<venv name>/`: the A/B harness's per-build copies (see 4). **Disk is tight (~15 GB free at 12:15):
  delete your copies when done** (`rm -rf $SUITE_DATA/ab/<ds>/<your venv>*`); a copy costs ~0.7 GB (yahoo), ~1.4 GB
  (LAION), ~2.6 GB (arxiv, iNat). arxiv's and iNaturalist's `prep/<ds>/corpus32.npy` are deleted once their fits exist (only fit.py
  reads it; `infra/download.sh DS && infra/prep_ds.sh DS` re-creates it in ~5 min).

## 3. Profile: every slot (`profile_all.py`)

```bash
flock /home/user/ann-work/timing.lock taskset -c 3 VENV/bin/python -I /home/user/ann-work/infra/profile_all.py DATASET \
    [--index DIR] [--psi 3,4,5,6] [--filters none,random-1,random-25,region-1,region-25] [--nq N] [--npz OUT.npz]
```

A copy of notes/visit-order/scripts/profile_phases.py --adaptive that prints, per (filter, psi), the mean and median
over the 100 queries of EVERY Stats::cyc slot of rust/src/v2/q.rs (PLAN SPREAD ORDER CHOICE BASIS GPOST ROT ROTLATE
CLSETUP INIT LVSETUP TABLES REPACK DECODE BOUNDS COMPACT FULL, ANCHOR/CUT/MERGE when non-zero), the per-query sum of
the exclusive slots against QUERY ("QUERY-sum" = what no slot claims), RUNCL and what inside run_cluster no slot
claims, all counts (C_VISITED C_DIRECT C_INDEX C_GROUPS C_SPREADS C_TABLES C_UNITS C_TSURV C_TSMALL), per-group and
per-index-cluster setup costs, the measured constants, and an unprofiled Python-timed median per query for comparison.
`--index` defaults to the kept suite index (`work/<ds>/vexact/index`, opened by the baseline build); for your build
pass your own copy, e.g. `--index $SUITE_DATA/ab/<ds>/<your venv name>` (made by ab.sh). Takes ~10 s on yahoo.
Slot semantics and caveats are in the script header; the important ones:
- **ORDER overlaps FULL**: `rd.kth()` at the top of each order-loop iteration flushes the deferred direct batch; that
  flush is timed in FULL and also inside ORDER's interval (so `sum excl` can exceed QUERY on direct-heavy queries).
- **Profiling costs ~50%**: per-block `tick()` calls; profiled QUERY 720 us vs 501 us unprofiled on yahoo psi 4
  unfiltered (LAION psi 5: 4850 vs 4018). The inner slots (DECODE, BOUNDS, REPACK, COMPACT) are inflated most. Shares, not absolutes.
- ROT (setup_groups) is 0 for knn_approx: its rotations are ROTLATE (first randomised-level read, inside RUNCL).
- Not in any slot: prep2 (query copies), first-fill scoring before k are held on the index path, sorted_range2 /
  cut_params2 / candidate lists in visit(), group_q2r beyond BASIS+GPOST, allocations, finish()'s sort.

## 4. A/B timing of two builds (`ab.sh`)

```bash
/home/user/ann-work/infra/ab.sh DATASET /home/user/ann-work/venv-base-avx2 /home/user/ann-work/venv-<you>-avx2 \
    [--psi 2.5,3,3.5,4,4.5,5,5.5,6,6.5,7,8] [--filters none,random-1,random-25,region-1,region-25] [--nq 100] \
    [--reps 3] [--share-constants] [--retime] [--seed S] [--out FILE]
```

A = reference, B = candidate; ratios are B / A (< 1: B faster). What it does:
- **Phase 1** (cores 0-2, no lock, `ab_prepare.py` with each arm's own python): each arm gets its own hard-linked copy
  of the fit, `$SUITE_DATA/ab/<ds>/<venv basename>` (B gets `-2` when both venvs are the same), and opens it once,
  which encodes `<copy>/encoded` when missing or stale (any library edit changes the fingerprint in the index key, so
  rebuilding your wheel into the same venv re-encodes automatically on the next ab.sh). Encode times on this
  (busy) machine: yahoo ~130-160 s, LAION see below. An open without encode: ~0.3-1 s.
- **Phase 2** (`ab.py`, one process pinned to core 3): loads BOTH builds' `vexact_py` into one process (each from a
  private copy of its .so, so they are two distinct modules even from one venv), opens each arm's copy with
  `core=3` under the lock (this times the arm's measured constants on core 3 the first time and caches them in
  `<copy>/compute-constants.txt` + marker `compute-constants.core3.txt`; it also times the repack thresholds, which
  happens at EVERY open), then per filter takes the lock and runs, for each query, all (arm, psi) cells in an order
  shuffled per query and repetition (1 untimed pass for recall + explain_approx, then `--reps` timed passes; a query's
  time is the median of its reps). The lock is released between filters. Full run (5 filters x 11 psi x 100 queries x 3 reps): yahoo ~1.5 min,
  LAION ~8 min (psi 7-8 cost 10-15 ms per LAION query; use --psi / --filters / --nq subsets while iterating).
- Output (`--out`, default `/home/user/ann-work/results/ab/<ds>-<A>-vs-<B>-<mmdd-HHMM>.txt`; raw per-query times in the
  `.npz` beside it): ab_orders.py-format lines per (filter, arm, psi) with recall, rows, median us, p90 us, and the
  plan counts (visited/direct/index/groups/spreads/stored); then a summary per filter: recall A/B, median ms A/B,
  B/A of medians, **pair** (geometric mean over queries of each query's B/A: the tight paired statistic, valid when
  both arms read the same rows), mean-time ratio, p90; time to recall 0.8/0.9/0.95/0.99 (ab_curves.py's interpolation,
  psi = inf never on the curve) A / B and B/A, the same on mean times; and the geometric means over cells
  (0.9/0.95/0.99 = the programme's target metric).
- `--share-constants`: B is opened on A's measured constants (rewritten under B's own cache key, B's file restored
  after), so plans are identical: use it to time an exact refactor without constant-timing noise. Default (off): each
  arm uses its own constants, as a real deployment of each build would (plans can differ between arms).
- `--retime`: forget the arms' cached constants; they are timed again on core 3.
- The baseline arm's copies `$SUITE_DATA/ab/<ds>/venv-base-avx2` are shared by everyone's A/Bs (already encoded,
  constants timed on core 3): do not delete them.
- Caches: `<copy>/encoded/` (saved index, ~0.7 GB yahoo, ~1.4 GB LAION per copy), `<copy>/compute-constants*.txt`,
  logs `<copy>.open.log` (phase 1), `<copy>.ab-open.log` (phase 2). Delete `$SUITE_DATA/ab/<ds>/<venv>` when done
  with a build (disk is shared). Memory: both arms' indexes are open during phase 2 (~1 GB each on yahoo, ~2 GB on LAION).

## 4b. Exact-query mode (`ab.sh --exact`, `ab_exact.py`)

```bash
/home/user/ann-work/infra/ab.sh DATASET VENV_A VENV_B --exact [--counts 10,100,1000,10000] [--knn 10] [--filter none] \
    [--nq 100] [--reps 3] [--block 20] [--out FILE]
```

Times the EXACT queries of two builds, same protocol as ab.sh (phase 1 copies/encodes on cores 0-2; phase 2 both
builds in one process on core 3, the (arm, cell) cells of each query shuffled per query and repetition, 1 untimed
pass whose answers are compared, then `--reps` timed; the lock held per block of `--block` queries):
- `thr@c`: `Index.threshold(q, t, verify=False)` (threshold2 through the planner). Per query, t is the midpoint of
  the scores of the prep's c-th and (c+1)-th entities (`order.npy`, the f64 truth), each scored as the f64 product of
  the f64 query with the entity's STORED f16 vector (the fit's `Xs.npy` via `perm.npy`), so about c rows score >= t
  (the answer sizes come out 10 / 100 / 1,000-1,001 / 10,000-10,001).
- `knn@k`: `Index.knn(q, k)` (knn2).
- Every answer is compared between the arms (`same` column; the run exits 1 and prints the differences otherwise).
- Output: per cell median / mean / p90 ms per arm, B/A of medians and means, the paired per-query geomean, and the
  geomean of the paired ratios over the threshold cells and over all cells. Raw per-query ms in the `.npz`.
- Threads: the Index's rayon pool has ONE thread pinned to the timing core; threshold2's `par_iter`s
  (setup_groups' basis products and rotations, the cluster loop's fold) run inside that pool, i.e. single-threaded.
- The exact planner does not use the measured constants (plan rule "fixed": r_rows 64, r_kappa 0.186), so plans
  match across builds without `--share-constants`; the repack thresholds are still timed per open.
- Time: yahoo ~2 min of lock time (100 queries x 10 cells x 4 passes at 15-35 ms).

Exact-path profile: `profile_exact.py DATASET --index DIR [--count 1000] [--knn 10]` needs a wheel with two extra
bindings, `Index.profile_threshold(q, t)` / `Index.profile_knn(q, k)` (`patch_profile_bindings.py WORKTREE`, bindings
only: the library fingerprint and saved indexes are unchanged). Built: `/home/user/ann-work/venv-base-prof-avx2`
(e27453a) and `/home/user/ann-work/venv-int2-prof-avx2` (03b2995). Results: `/home/user/ann-work/results/exact/`.

**Results (16:20-17:30; `/home/user/ann-work/results/exact/`)**: unfiltered, 100 queries x 3 reps, core 3. Paired
per-query geomean B/A per cell (median ms A -> B in brackets); every answer identical between arms in every run.

| cell | yahoo base vs base | yahoo B1 (ea95f5e) | yahoo B2 (03b2995) | LAION B1 | LAION B2 | arxiv B2 |
|---|---|---|---|---|---|---|
| thr@10 | 0.994 | 0.916 | 0.895 (14.7 -> 13.0) | 0.946 | 0.927 (36.3 -> 33.8) | 0.928 (25.3 -> 22.9) |
| thr@100 | 1.003 | 0.931 | 0.918 (18.7 -> 16.7) | 0.942 | 0.925 (41.6 -> 38.0) | 0.917 (31.1 -> 28.8) |
| thr@1000 | 1.004 | 0.931 | 0.924 (23.7 -> 22.2) | 0.950 | 0.927 (48.3 -> 44.2) | 0.916 (39.3 -> 35.7) |
| thr@10000 | 1.010 | 0.943 | 0.899 (33.0 -> 29.4) | 0.963 | 0.939 (60.6 -> 55.9) | 0.931 (53.8 -> 50.6) |
| knn@10 | 0.983 | 0.918 | 0.907 (16.4 -> 14.8) | 0.955 | 0.932 (41.3 -> 38.4) | 0.935 (28.3 -> 26.4) |
| geomean, threshold cells | 1.003 | 0.930 | 0.909 | 0.950 | 0.929 | 0.923 |

Where the exact threshold's time goes (`profile-*.txt`, `profile-threshold1000-side-by-side.txt`; ~1,000 rows):
level reads (DECODE+BOUNDS+REPACK+COMPACT) 60-67%, cluster setup (CLSETUP+INIT+LVSETUP+TABLES) 16-20%, group setup
(setup_groups up front: BASIS+GPOST+ROT) 4.5-6%, run_cluster's unlabelled ~11%, FULL < 1%, cut ~1%. B2 vs base
(profiles run one after the other, +-10% per slot): TABLES 0.63-0.65x, INIT 0.72-0.77x, COMPACT 0.80-0.84x; REPACK
up (yahoo 1.20x, LAION 1.04x: B2's repack calibration picks occupancy thresholds 0.20-0.34 against 0.07-0.19) while
DECODE/BOUNDS drop on yahoo (0.86x) and not on LAION (0.98x); group setup unchanged within noise.

## 5. Do two builds give identical answers? (`check.sh`)

```bash
/home/user/ann-work/infra/check.sh DATASET /home/user/ann-work/venv-base-avx2 /home/user/ann-work/venv-<you>-avx2 \
    [--psi 2,3,4,5,6,8] [--filters ...] [--nq N] [--no-exact] [--own-constants]
```

Untimed (cores 0-2, no lock), same per-build copies as ab.sh. Opens B on A's measured constants (so the planner's
inputs are equal; caches restored afterwards), then per filter and query compares `knn_approx` ids at each psi and
the plan (`explain_approx`: path, visited, direct, index, groups, spreads, batched, touched, full_reads, cost), exact
`knn` (k 10) and exact `threshold` at the prep's thresholds (3 shares unfiltered, 1 under a filter). Prints the first
differences, a count per filter, exits 1 if any answer differs. yahoo: ~3 min. Validated: base vs base, 0 of 4,200
answers and 0 plans differ. Do not run it while ab.sh is timing the same pair (both touch the constants caches).
Note the repack thresholds are re-timed at every open (performance only, not answers).

## 6. Baseline profile (AVX2 baseline, core 3, under the lock; `results/baseline/profile-<ds>.txt|.npz`)

`profile_all.py --psi 3,4,5,6`, filters none / random-1 / random-25 / region-1 / region-25, 100 queries, warm-up pass
then one profiled pass (+3 unprofiled timings per query). One line per cell: `infra/profile_table.py profile-<ds>.npz`
(`results/baseline/profile-<ds>-table.txt`). Absolute us move up to ~2x with the machine's state (other agents'
builds on cores 0-2 share L3/memory); compare shares, or time A/B interleaved.

**yahoo (K 339, G 64), unfiltered, mean us per query (profiled):**

| slot | psi 4 | % | psi 5 | % |
|---|---|---|---|---|
| PLAN | 14.7 | 2.0 | 15.5 | 1.4 |
| SPREAD | 15.9 | 2.2 | 26.7 | 2.3 |
| ORDER | 11.2 | 1.6 | 12.2 | 1.1 |
| CHOICE | 9.3 | 1.3 | 22.0 | 1.9 |
| BASIS | 39.0 | 5.4 | 82.7 | 7.2 |
| GPOST | 11.8 | 1.6 | 28.3 | 2.5 |
| ROTLATE | 32.5 | 4.5 | 55.2 | 4.8 |
| CLSETUP | 19.4 | 2.7 | 46.3 | 4.1 |
| INIT | 45.8 | 6.4 | 89.3 | 7.8 |
| LVSETUP | 3.4 | 0.5 | 6.1 | 0.5 |
| TABLES | 48.6 | 6.8 | 95.3 | 8.3 |
| REPACK | 97.6 | 13.6 | 187.9 | 16.5 |
| DECODE | 75.1 | 10.4 | 101.9 | 8.9 |
| BOUNDS | 52.6 | 7.3 | 69.3 | 6.1 |
| COMPACT | 22.6 | 3.1 | 42.4 | 3.7 |
| FULL | 159.0 | 22.1 | 164.1 | 14.4 |
| sum of slots | 658.5 | 91.5 | 1045.0 | 91.6 |
| QUERY - sum (unattributed) | 61.2 | 8.5 | 96.4 | 8.4 |
| **QUERY** (profiled) | **719.8** | | **1141.4** | |
| unprofiled (Python-timed) | 501 | | 832 | |
| RUNCL (encloses INIT..COMPACT, ROTLATE) / its unlabelled | 412.7 / 34.5 | | 701.3 / 54.1 | |
| clusters visited / direct / index; groups set up | 2.42 / 0 / 2.42; 1.75 | | 6.50 / 0 / 6.50; 3.68 | |
| per group set up (BASIS+GPOST+ROTLATE) | 47.6 (22.3 + 6.7 + 18.6) | | 45.1 (22.5 + 7.7 + 15.0) | |
| per index-path cluster: setup (CLSETUP+INIT+LVSETUP+TABLES) / reads (DECODE+BOUNDS+REPACK+COMPACT) | 48.4 / 102.4 | | 36.4 / 61.8 | |

Group setup = 11.6% (psi 4) and 14.6% (psi 5) of QUERY; index-path cluster setup 16.3 / 20.8%; REPACK alone 13.6 /
16.5%. On filtered sets the planner reads mostly directly (region-1 psi 5: 16.3 direct, 2.5 index clusters, 2.1
groups; random-1: everything direct, see the caveat on ORDER).

**LAION (K 500, G 64, text queries against images), unfiltered, mean us per query (profiled):**

| slot | psi 4 | % | psi 5 | % |
|---|---|---|---|---|
| PLAN | 26.2 | 1.2 | 28.8 | 0.6 |
| SPREAD | 42.5 | 1.9 | 93.4 | 1.9 |
| ORDER | 21.1 | 0.9 | 33.6 | 0.7 |
| CHOICE | 41.8 | 1.9 | 98.2 | 2.0 |
| BASIS | 180.0 | 8.0 | 385.5 | 7.9 |
| GPOST | 52.1 | 2.3 | 121.2 | 2.5 |
| ROTLATE | 141.6 | 6.3 | 325.0 | 6.7 |
| CLSETUP | 91.0 | 4.1 | 226.7 | 4.7 |
| INIT | 171.4 | 7.6 | 422.9 | 8.7 |
| LVSETUP | 17.5 | 0.8 | 43.4 | 0.9 |
| TABLES | 195.4 | 8.7 | 443.6 | 9.1 |
| REPACK | 332.7 | 14.8 | 817.8 | 16.9 |
| DECODE | 220.1 | 9.8 | 491.6 | 10.1 |
| BOUNDS | 150.3 | 6.7 | 301.6 | 6.2 |
| COMPACT | 112.3 | 5.0 | 305.3 | 6.3 |
| FULL | 252.5 | 11.3 | 267.4 | 5.5 |
| sum of slots | 2048.6 | 91.3 | 4406.1 | 90.8 |
| QUERY - sum (unattributed) | 195.1 | 8.7 | 444.2 | 9.2 |
| **QUERY** (profiled) | **2243.7** | | **4850.3** | |
| unprofiled (Python-timed) | 1708 | | 4018 | |
| RUNCL / its unlabelled | 1470.5 / 129.2 | | 3466.5 / 315.2 | |
| clusters visited / direct / index; groups set up | 15.8 / 0.1 / 15.7; 6.17 | | 44.6 / 0.25 / 44.4; 14.29 | |
| per group set up (BASIS+GPOST+ROTLATE) | 60.6 (29.2 + 8.4 + 22.9) | | 58.2 (27.0 + 8.5 + 22.7) | |
| per index-path cluster: setup / reads | 30.2 / 51.8 | | 25.6 / 43.2 | |

Group setup 16.7% (psi 4) and 17.1% (psi 5) of QUERY; index-path cluster setup 21.2 / 23.4%; level reads 36-40%
(REPACK alone 15-17%); FULL 11 / 5.5%. Compare G 8 (`newrule-G8/profile-laion-table.txt`): psi 5 sets up 4.9 groups,
group setup 5% of QUERY. Measured constants of the kept LAION index (core 3): dir_us 0.632, row_us_1/4/16/64 0.143 /
0.196 / 0.169 / 0.125, cl_us 10.3, cut_row_us 0.041 / 0.133 / 0.329 / 0.549, cut_us 3.06, grp_us 59.6, sig_us 2.48;
rule (125, 0.0).

Measured constants of the kept yahoo index (core 3): dir_us 0.565, row_us_1/4/16/64 0.120 / 0.159 / 0.128 / 0.098,
cl_us 20.3, cut_row_us_1/4/16/64 0.030 / 0.105 / 0.200 / 0.216, cut_us 2.80, grp_us 33.9, sig_us 1.99; exact
planner's rule (252, 0.0). **These vary between timings**: 8 timings in a row on core 3 gave max/min 1.08-1.37 per
constant (`constants-noise-yahoo.txt`), and across machine states ~2x (cl_us 12.6-25, grp_us 25-42, row_us_64
0.047-0.123 on yahoo copies within an hour).

**ORDER/FULL overlap, large on direct-heavy filters**: on random-1 every cluster has at most 16 visible rows, so it
goes straight into the direct batch from the order's window refill, and its scoring (FULL) happens inside ORDER's
timed region: ORDER ~90% and "unattributed" -34 to -54% there. Read ORDER on random-1 as "order + direct reads".

**The owner's "~740 us unlabelled" on LAION (psi 5, 45% of QUERY)**: the old profile script prints neither REPACK,
COMPACT, ROTLATE, BASIS nor GPOST. Here (LAION G 64, psi 5) those five are 40% of QUERY: group setup
(BASIS+GPOST+ROTLATE) 17.1% and REPACK+COMPACT 23.2%; only 9.2% is in no slot. So roughly a third of that
"unlabelled" time is group setup and half is the survivors' repacking/compaction, not group setup alone. The per-group
cost in situ is ~58-61 us at n 512 (27-29 BASIS, 8.5 GPOST, 23 ROTLATE), close to the planner's grp_us (59.6), i.e.
2-3x the isolated `gsetup` figure as the brief says.

## 7. Noise floor: base vs base (AVX2), what difference is real (`results/baseline/noise/`)

Same wheel in both arms, separate index copies, 100 queries, 3 reps (one run 5), psi 2.5-8, five filters.
`infra/noise_summary.py RUN.txt ...` tabulates. "gm .9+" = geometric mean over the 15 cells (0.9/0.95/0.99 x 5
filters), the programme's metric; "paired" = geometric mean over (filter, psi) of the per-query B/A.

| run (yahoo, G 64) | constants | gm all 20 | gm .9+ (15) | cell min | cell max | paired |
|---|---|---|---|---|---|---|
| yahoo-own-1 | each arm its own (timed in this session) | 1.005 | 1.002 | 0.941 | 1.121 | 0.998 |
| yahoo-shared-1 | B on A's | 1.001 | 1.000 | 0.960 | 1.066 | 0.997 |
| yahoo-own-2 | each its own, both re-timed | 0.966 | 0.961 | **0.794** | 1.112 | 0.970 |
| yahoo-shared-reps5 | B on A's, 5 reps | 0.990 | 0.995 | 0.926 | 1.041 | 1.001 |
| laion-own-1 (G 64) | each its own (B's 20-30% lower) | 0.982 | 0.985 | 0.926 | 1.051 | 0.995 |
| laion-shared-1 | B on A's | 1.016 | 1.019 | 0.978 | 1.075 | 1.011 |
| laion-own-2 | each its own, re-timed (B's grp_us 0.62x A's) | 0.999 | 0.995 | 0.950 | 1.084 | 1.028 |

Pooled over these 7 runs (140 cells): one cell's sd(log ratio) 0.050, i.e. **+-10% at 2 sd** for any single
(filter, recall) cell (same at 0.8 / 0.9 / 0.95 / 0.99); 2.5-97.5% range 0.93-1.08, worst 0.79. **The 15-cell
geometric mean: 0.961-1.019 over 7 runs** (+-2.6% at 2 sd if cells were independent; they are not quite, constant
noise moves a whole filter). Per-filter paired geomean: 0.98-1.02 except when the arms' constants differ (0.87).

(G 8/9 runs, same picture: `results/baseline/newrule-G8/`, cells 0.87-1.16, gm .9+ 0.983-1.015.)

What this means for your A/Bs:
- **One cell** (filter x recall target) of time to recall moves by up to about +-10% (sd of log ratio ~0.05-0.07;
  the 0.99 cells and random-1, whose queries take 50-250 us, are the noisiest) with NOTHING changed. Do not believe
  a single-cell difference under ~15% from one run; rerun (or swap arms) to confirm.
- **The 15-cell geometric mean** lands within about +-3-4% of 1.00 when constants are shared or timed together
  (0.995-1.002); the programme's 0.77 target is far outside the noise.
- **Plans can differ between arms because the measured constants are timing-noisy**: in yahoo-own-2 arm A's dir_us
  came out 0.34 against B's 0.53 (grp_us 41.7 vs 39.6), A bought more groups on region-1 (2.94 vs 2.00 at psi 8) and
  B was 13-20% faster on that whole filter (cells 0.79-0.86) with identical code. ab.py now prints the constants'
  B/A and warns when any differs by >15%. For a change meant to be "same plan, faster code", use
  `--share-constants` (and `check.sh` for identical answers); for a change that alters what the planner should do
  (or the constants themselves, e.g. a cheaper group setup lowers grp_us), run own constants, `--retime`, and repeat.
- **The paired per-query statistic** (the `pair` column; meaningful when both arms read the same rows, i.e. shared
  constants and no algorithm change) is the tightest: per filter within ~1-2%, overall 0.997-1.002.
- Absolute times drift up to ~2x over minutes on this shared machine (yahoo unfiltered psi 4: 0.39-0.45 ms in
  different runs); only interleaved ratios are meaningful.

**AVX2 vs native (AVX-512) baseline, yahoo, shared constants** (`yahoo-avx2-vs-native-shared.txt`): native is faster
by ~7% (paired 0.932; per filter 0.900-0.985; gm .9+ 0.939). AVX2 and AVX-512 give identical answers and plans on
yahoo with shared constants (`newrule-G8/check-yahoo-avx2-vs-native.txt`: 0 of 4,200 differ; the encoded index is
byte-identical across ISAs: same store hash).

## 8. Other tools

- `share_constants.py SRC_INDEX DST_INDEX` (and `--restore DST`): put SRC's measured constants under DST's own cache
  key, so a build opening DST plans as SRC's did (e.g. profile your copy on the baseline's constants).
- `constants_noise.py IDX [N]` (under the lock, core 3): re-time the constants N times, print their spread.
- `noise_summary.py RUN.txt ...`: cell spread / geomeans / paired stats over ab.py outputs.
- `profile_table.py PROFILE.npz`: one line per (filter, psi) of a profile_all.py run, shares by lever.
- `fit_index.sh DS` (env FITROOT, WORKROOT, NGROUPS): fit + kept index as above; `prep_ds.sh DS`, `download.sh DS...`.
- Logs of everything the infra agent ran: `/home/user/ann-work/infra/logs/`.
