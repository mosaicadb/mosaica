# Harness notebook

What was done, in order, and what went wrong. Times are wall-clock on this machine (24 November 2026, UTC).

## Set-up (22:35–22:45)

- Bindings: `cd python && RUSTFLAGS="-C target-cpu=native" maturin build --release` with
  `CARGO_TARGET_DIR=/home/user/liminal-data/work/harness/target`, under `taskset -c 2,3`, 2 m 34 s; wheel installed
  with pip. The CLI (`liminal`) rebuilt the same way into that target directory (the tree's `target/release/liminal`
  was not known to be native). Nothing in the repository's own `target/` was touched.
- Machine: 4 cores, Intel Xeon @ 2.10 GHz with AVX-512 (incl. VNNI, FP16, BF16), 15 GB, no swap.
- How an index is made: `crates/liminal/tools/fit.py CORPUS OUT --basis dual --per-cluster M --seed S
  [--query-sample Q]`, then `liminal --v2 --index OUT --rebuild` (encodes into `OUT/encoded`). `pyliminal.Index(OUT)`
  opens the saved index (it rebuilds only when the saved options differ). The first open times the approximate
  reader's cost constants on the open's core and caches them in `OUT/compute-constants.txt`.
- Trial on GloVe (1.18M x 100, 2,000 rows a cluster, 592 clusters): fit 32 s, encode 75 s alone; 75 s and 179 s
  under contention. Index 438 MB `encoded` plus 329 MB of fit arrays; the fit's `Xs.npy` (vectors in cluster order) is
  not needed once encoded (the index opened and answered identically with it moved away), so the runner deletes it.

## Machine contention seen

- 22:40: load average 6 on 4 cores. `prep.py laion` runs with affinity mask `f` (all cores) and 4 faiss threads;
  two other agents' scripts (`s2_unequal_cells.py`, `model_c_sim.py`) are pinned to core 2 (mask 4), one of the
  cores given to this harness for builds. Builds still ran, slower; timing waits for the prep to finish.
- 22:52: the kernel OOM-killed a python3 process of 8.4 GB anonymous memory in the shared cgroup. Not this harness's
  (its fit had finished; the encode is Rust). Recorded in case another agent lost a run.

## Builds (22:53–01:13)

- LAION, `fit.py --basis dual --query-sample qtrain_text.npy --per-cluster M --seed 1000+s` (the query sample as
  `bench/systems/liminal.py` gives an out-of-distribution set), then `liminal --v2 --index DIR --rebuild`, under
  `taskset -c 2,3` with 2 threads: M = 1,000 / 2,000 / 4,000 (K = 999 / 500 / 250, G = 8 groups), seeds 0, 1, 2.
  Each 11 to 14 minutes under heavy contention (load 6 to 11), about 1.33 GB of encoded index each (the fit's 1 GB
  `Xs.npy` deleted after the encode). Build times in each `build.json` are from a crowded machine: not comparable.
- Mistakes: two waiter loops used `pgrep -f` on a pattern their own command line contained, and waited on
  themselves; killed and redone with `kill -0 PID`. The first wrapper build (`_cust`) renormalised the given
  centres, which flipped one near-tie row and changed every downstream array; fixed (unit rows are passed bit for bit)
  and checked with a fit-only run: `perm, cstart, mq8, msc, grp, V, lam, profile, qi, r2` all byte-identical to the
  original fit.
- Counts (`run_lib.py counts --concurrent`) ran beside the builds, which were stopped (SIGSTOP) only while each index's
  first open timed its cost constants on core 3 (other agents still loaded the machine; the constants are cached
  per index and fixed thereafter).
- Another agent's restarted `prep.py laion` ran on cores 2–3 from 23:15 to 23:43 (the neighbour lists); several
  other agents' jobs were pinned to core 2. Timing was therefore deferred.

## Restart and timing (01:15 onwards)

- The container restarted at about 01:15 and killed the last wrapper build (`_cust`, mid-fit; its directory was
  deleted) and the queued timing. `custns` (centres from file, generator not restored) had finished with its counts.
- After the restart the index files were on disk, not in the page cache: the first timing pass ran at 4% CPU. The
  runner now reads every arm's files once before timing.
- First noise attempt (block design: each arm about 95 s, A then A'): the calibration moved 8 to 23% across
  blocks, so every pass was discarded. A direct test on idle core 3 showed the calibration (median of 5) itself moving
  48 to 58 ms between consecutive readings, with steal time near zero: the host, not a neighbour in this VM.
  Changed: calibration is the minimum of 7, tolerance 5%, and the arms are interleaved slot by slot (each kind and
  psi in turn), all arms open for the whole session. The statistic is the robust mean (per-query median over passes,
  mean over queries); plain per-pass means are still recorded.
- Seeds 1 and 2 needed 6 and 7 tries for 3 passes (02:10–03:12; load from the resumed agents); seed 2 ended with 2
  passes kept (the cap is passes + 4 tries) and is marked below protocol in RESULTS.md.
- Custom partition with the generator restored, rebuilt on core 3 alone (fit 104 s, encode 279 s): same code and
  store hashes as the original; counts differed by up to 0.7% until the original's cost constants were copied in,
  then identical. The cost constants differ between opens (grp_us 35.3 vs 50.2 µs for the same index).
- Cost model: one model for both kinds failed (16% rms); free group and route terms were not identifiable (group
  cost 6 to 270 µs depending on the other terms), so both are fixed from separate measurements (profile phase per
  centre; the library's grp_us) and the model is per kind. Text keeps a 10–15% bias on left-out cluster sizes.
- Disk: custns and the custom build's encoded index deleted after their counts were recorded; the harness is 13 GB.
- Not done: GloVe and Yahoo timings (no model for them), more than 3 seeds, cluster sizes between 1,000 and 4,000.
