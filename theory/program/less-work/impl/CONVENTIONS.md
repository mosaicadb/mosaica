# Implementing the less-work handover: conventions for every agent

The work list is `../HANDOVER-implementation.md`. Each item gets a directory here (`impl/item2-groups/`, ...) holding
a `NOTEBOOK.md` (what was run, dead ends) and a `RESULTS.md` (the result, with tags as in `../README.md`), plus the
scripts that produced it. Output files too large for git stay under `/home/user/liminal-data/`.

## Machine

A shared 4-core VM, 15 GB RAM, ~60 GB free disk. **Absolute times are not to be cited; ratios between arms timed
interleaved in one session are.** Follow `../gates/harness/TIMING.md`.

- **Timing and counting** run under `taskset -c 3`, one thread (BLAS, Rayon, OpenMP at 1), and hold the global timing
  lock for their whole duration: `flock /home/user/liminal-data/TIME.lock <command>`. Only one timing run on the
  machine at a time.
- **Heavy jobs run one at a time.** Every CPU-heavy command (cargo build/test/run, maturin, fit.py, `liminal
  --rebuild`, prep, any numpy replay longer than a minute) goes through `/home/user/liminal-data/heavy <command>`,
  which takes BUILD.lock **exclusive**, pins to cores 0–2 and caps its thread pools at 3 (CARGO_BUILD_JOBS,
  RUST_TEST_THREADS, RAYON, BLAS, OpenMP). Timing and counting (`lw.py time`, `exact`, `counts`) take BUILD.lock too,
  after TIME.lock, so the machine is quiet while anything is timed. History: shared build locks let four agents'
  compiles and test runs stack up to load 19 on 4 cores (every job at a sixth of its speed), and with builds running
  the 5% calibration gate discarded 6 of 7 timing passes. Take the lock per command, never for idle waits or
  `sleep`; keep each held command as short as you can (build, then release; do not chain unrelated work under one
  hold). `lw.py build` already takes it. A heavy job first waits for TIME.lock to be free, so a timing run that is
  waiting for BUILD.lock goes before new builds (plain flock has no such priority; a timing run once waited 17 min
  while new builds kept slipping in). Light commands (git, grep, small python, editing) need nothing.
- **Disk** is tight (~17 GB of the allowance free on 25 Nov evening). Before building a new index, check `df -h /` and
  remove your own indexes you no longer need; never another agent's. Keep `Xs.npy` in an index you may re-encode.
- The library measures its own cost constants (`compute-constants.txt`) at an index's first open, and they steer path
  choice. Make that first open happen on a quiet machine (`lw.py counts` does),
  never while builds run.
- Memory: keep any single process under ~8 GB; others share the machine.

## Data and indexes

- Raw downloads: `/home/user/liminal-data/dl/` (glove-100-angular.hdf5, yahoo-minilm-384-normalized.hdf5,
  img_emb_0.npy, text_emb_0.npy).
- Prepared data: `/home/user/liminal-data/prep/<glove|yahoo|laion>/` as written by `../gates/prep.py`
  (corpus.npy, q_<kind>.npy, qtrain_<kind>.npy, truth_*.npz, part_pc*_s*.npz, meta.json).
- Library indexes: `/home/user/liminal-data/idx/<name>/`; the foundation agent's harness (`impl/bench/`, see its
  README) builds, counts and times them. Do not rebuild or delete another agent's index; build your own under a new
  name.

## Code

- Every reader change goes behind a **runtime switch** (default off until its acceptance tests pass and the timing
  supports it), so arms can be timed interleaved on one opened index. Fit changes are compared as separate indexes.
- Exact k-NN ids and tol = 0 threshold row sets must stay identical, and their time within 2%, unless the change is
  confined to the approximate reader.
- `cargo test --release` (after `python3 -I crates/liminal/testdata/make_synth.py` once) must pass on the build; the
  Python bindings (`python/`, maturin) must still build.
- Commit on the current branch with clear messages; do not push (the orchestrator pushes). No model names in commits.
