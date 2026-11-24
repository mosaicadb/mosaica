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
