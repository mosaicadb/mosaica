# Open-cost study: notebook

What was done, in order, and what went wrong. Times are wall-clock on this machine (25 November 2026, UTC). The
machine is the shared 4-core VM of the harness (TIMING.md); every absolute time is THIS MACHINE's.

## Set-up

- **Where the 8.1 µs came from.** `gates/small-cells/NOTEBOOK.md` 00:05 quotes the harness's glove constants
  (`work/harness/test/glove_pc2000/compute-constants.txt`, since deleted): `cl_us` = 8.1 µs. `cl_us` is a constant
  of the library's cost model (`adaptive.rs`, `Measured`), timed at the first open of an index by `measure_once`:
  for 8 pseudo-queries (corpus rows) × 4 visible shares, 32 clusters (the 16 best by centre score and 16 spread
  over the rest), each visited once on the index path by a fresh `KnnReader` primed at the 10th and the 100th best
  score, and `cl_us` is the **intercept** of a relative least-squares line of visit time against the rows the
  sorted range leaves. So it is (i) everything a visit pays that does not scale with the rows the range leaves,
  *including* the sorted range itself (which the model charges again as `cut_us`), the candidate list, the
  stored-vector scoring call; (ii) timed without the level width (`KnnReader::with_width` is not set in the timing,
  and k-NN sets it), with the group already set up (`setup_groups` before), and with the group's tables built by
  whichever sample cluster came first; (iii) an intercept, so any curvature in the time against rows (rows of the
  best clusters go deeper into the levels than rows of far ones) lands in it. The "300 row reads" divides it by
  `cut_row_us_1` = 0.022 to 0.031 µs, which is itself a fitted slope (a row the range leaves, through the levels and
  its stored vector where it survives), not a first-level row read.
- The harness's LAION constants (`work/harness/idx/laion_pc*/compute-constants.txt`): `cl_us` 8.9 / 9.7 (1,000
  rows), 5.2 / 5.6 / 8.6 (2,000), 10.3 / 7.9 (4,000) µs across seeds; `cut_us` 1.7 to 2.7; `grp_us` 35 to 55;
  `cut_row_us_1` 0.021 to 0.028. The spread of `cl_us` between seeds of the same size (5.2 to 8.6) is itself a
  sign that it is a noisy intercept.
- Groups: `fit.py` puts G = round(N / (0.5 n²)): 237 groups for glove's 592 clusters (n = 100), 9 for yahoo, 8 for
  LAION. On glove nearly every cluster opened is the first of its group, so a glove opening also pays a group setup,
  which `cl_us` leaves out.
- Source copied (tar, without `target/` and `.git`) to `/home/user/liminal-data/work/open-cost/src/`; the
  instrumentation is `scripts/instrument.py` (applied to the copy; its diff is `patches/00-instrumentation.diff`).
  It adds `Stats::cyx`, 32 more time-stamp-counter slots, read only when `PROF` is set, and a binding
  `profile_approx2`. Bindings built with `RUSTFLAGS="-C target-cpu=native"`, own `CARGO_TARGET_DIR`, into a venv
  of my own (`work/open-cost/venv`).
- Indexes copied from the harness (without `Xs.npy`, per-query files and cached constants):
  glove_pc2000_s0, laion_pc{1000,2000,4000}_s0. Built here with `scripts/build_idx.sh` (as `run_lib.py build`
  does, on core 1, one thread): glove_pc1000_s0, glove_pc4000_s0, yahoo (below).

## Runs

- **00:45–01:08.** Two builds of the bindings (11 min each on core 1, shared). The first (instrumentation only) could
  not open any index: the library's source fingerprint (`build.rs`, every `.rs` under `src/`) enters the saved index's
  key, so any edit makes every saved index stale and the open falls into a rebuild (which then fails for want of the
  fit's `Xs.npy`). The study copy `src-opt` therefore takes `LIMINAL_LIB_FINGERPRINT_OVERRIDE=d43f06cc5f1809bd` (the
  fingerprint recorded in the indexes' `index.json`): safe here because the copy changes only query-side code, never
  the encoder. Also needed: `profile.npy` from the fit, and `perm.npy` with its modification time to the nanosecond
  (copies otherwise read as "changed since the index was built").
- `src-opt` = instrumentation + the switchable arms of Part 2 (`scripts/opt_arms.py`, `Index.set_opt(mask)`), with
  every arm off by default, so one wheel serves both Part 1 (mask 0) and Part 2. Built glove_pc1000_s0 and
  glove_pc4000_s0 (fit 94 / 56 s, encode 381 / 357 s), yahoo_pc1000_s0 (fit 160 s, encode 425 s).
- **01:10–01:13.** Identical-ids check, glove_pc2000, 1,000 queries, psi 4 and 4.5: arms 1, 2, 4, 8 and 15 all
  return the same ten ids as arm 0 on 1,000 of 1,000 queries at both psi.
- **01:15.** The container restarted: the LAION identical-ids checks, the yahoo 2,000 build (half-fitted, deleted)
  and a smoke-test's numbers (taken while a build shared the core) were lost. yahoo_pc1000_s0 checked whole
  (build.json, rebuild log ends in "built"). Core 1 is now this study's alone.
- **After the restart.** `scripts/battery.sh`: Part 1's anatomy runs, one after another, arm 0.

## Second agent (from 02:00)

- **02:02.** Took over: every first-agent job had finished (`out/battery.log`, `out/part2.log` end in "done"). Core 1
  is still this study's; cores 0, 2, 3 busy with other agents. Disk 26 GB free.
- **Builds with fewer groups failed silently at first**: `build_idx.sh` took the group count from `GROUPS=`, which bash
  treats as its own (read-only) array of the user's group ids, so the assignment never reached the script and the
  directory was named `_g0` (the fit then refused 0 groups). Renamed to `NGROUPS=`; `jobs/builds.sh` in the work
  directory builds glove 2,000 at 16 and 64 groups and LAION 1,000 at 2 and 32, one after another on core 1.
- **Timing discipline.** Untimed jobs of mine (index builds, the patch compile checks) share core 1; every timing
  session (`scripts/timing1.sh`, `timing2.sh`, `timing3.sh`) pauses them with SIGSTOP for its duration and resumes
  them on exit. The first start of timing1 missed the build script (its pattern named `jobs/builds.sh`, the process is
  `./builds.sh`); its first counterfactual output was deleted and the session restarted with the builds paused.
- **Part 1** regenerated from all anatomy files (`scripts/part1_tables.py`). glove at 1,000 rows opens no cluster, so
  its u is taken from glove's other runs.
- **Counterfactual** (`scripts/cf.sh`): constants edited in place in the index's `compute-constants.txt` with the
  original kept as `compute-constants.orig` (restored after every run and at the start of the script). LAION text
  repeated over psi 4 to 6 to bracket recall 0.9.
- **Warm/cold** (`scripts/warm.py`): the fixed costs are the same with their data in cache.
- **O_RCP** added to `src-opt` (bit 16, `kern.rs` `combine_lut`), bindings rebuilt (5.6 min) into `wheels-opt2` and
  installed in the venv; arm 0 is unchanged code. Timed with `ab.py` arms 0 and 16.
- **Patches** checked by `scripts/check_patches.sh` (each alone on a clean copy of the repository's `crates/`, `python/src`
  and Cargo files; `cargo build --release -p liminal-index`, core 1). The first run copied no `python/`, so patch 00
  (which also changes `python/src/lib.rs`) failed to apply; rerun with it.
- **Deleted** glove_pc4000_s0 and laion_pc4000_s0 (no further use) to keep the study under 14 GB.
- **Part 3 model**: `scripts/part3_model.py`, anchored on LAION 2,000's anatomy, with the small-cells gate's LAION
  nested leave-out factors and yahoo's best-P parent counts; calibrated against the measured 1,000-row step (it is
  12 to 33% pessimistic about smaller cells).
