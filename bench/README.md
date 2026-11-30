# The benchmark suite

One entry point for every comparison of the index (`crates/liminal/`, through the bindings in `python`) against
other systems, on public datasets, in two sizes: **quick** (an afternoon on one machine) and **full**.

There are three query types, and filtering is an axis across all three:

- **approximate k-NN**: unfiltered on the public suites, VIBE (`bench/adapters/vibe`) and ANN-Benchmarks (`bench/adapters/annb`),
  unchanged, so those figures are the suites' own; under a visible set on this runner (the public suites have no
  filters), as recall against time at a few settings;
- **exact k-NN**: this runner;
- **threshold queries** (every item with q.x >= t; t is set so that a given share of the corpus, or of the visible
  set, answers): this runner.

The filter axis is `none` plus each suite's visible sets: `random-p` (a uniform random p% of the ids) and, in the full
suite, `region-p` (a correlated set: the rows whose nearest k-means centre, of 300, falls in a random subset of the
centres, whole centres taken until the next would overshoot, then filled to p% from that centre's rows).

For each type the suite names the standard system and the frontier one, beside ours:

| type | ours | standard | frontier | database (full only) |
|---|---|---|---|---|
| exact k-NN | liminal (`knn`) | faiss `IndexFlatIP` | PDX-BOND; faiss Panorama (`IndexFlatIPPanorama`) | pgvector |
| threshold | liminal (`threshold`) | faiss `IndexFlatIP.range_search` | faiss Panorama | pgvector |
| approximate k-NN, filtered | liminal (`knn_approx`) | faiss HNSW + `IDSelectorBitmap` | ACORN-γ | |
| approximate k-NN, unfiltered | VIBE / ANN-Benchmarks: liminal-approx, hnswlib, faiss IVF-PQ fast scan, glass (quick); the suites' default lists (full) |||

## Quick and full

| | quick | full |
|---|---|---|
| datasets | glove-100-angular (ANN-Benchmarks), yahoo-minilm-384-normalized, laion-clip-512-normalized (out of distribution), inaturalist-resnet-2048-cosine (2,048 dimensions), bioclip2-768 (BioCLIP-2, images and text prompts) | VIBE's 9 cosine and normalized sets (bench/adapters/vibe/README.md), glove-100-angular, nytimes-256-angular |
| queries | 100 per dataset (BioCLIP: its 150) | 100 |
| exact k | 10, 100 | 1, 10, 100, 1000 |
| threshold shares | 0.01%, 1%, 10% | 0.01%, 0.1%, 1%, 10%; also 30%, 50%, 75% on yahoo and laion |
| filters | none, random-1, random-25 | none, random-1, -10, -25, -50, region-1, region-25 |
| under a filter | exact k = 10; threshold 1% of the visible set; approximate k = 10 | exact k = 10, 100; threshold 0.1% and 1%; approximate k = 10 |
| approximate grids | short (an overlay of the public suites' configs, `suites.py`) | the public suites' own |
| pgvector | no | on yahoo and laion |

Both are plain dicts in `suites.py`; `params` there holds each system's build and query parameters.

## Layout

- `run.py`: the entry point; stages `prep`, `run`, `check`, `report` (default), `public` and `cap`.
- `suites.py`: the suites, filters and system parameters. `datasets.py`: the datasets and their sources.
- `prep.py`: per dataset, under `DATA/prep/<name>/`: the corpus normalised in f64 and stored as f32 (`corpus32.npy`,
  row i is entity i) and f16 (`corpus16.npy`, unless `--no-f16`; no system here reads it), the query subset
  (`queries.npy`, f64), on out-of-distribution sets up to 100,000 rows of the learn sample (for the index's dual fit),
  the visible sets, and the truth: entity ids by f64 similarity to the depth the suite needs (`order*.npy`), and per
  query the thresholds at each share and the k-NN boundaries, each the midpoint between the k-th and (k+1)-th f64
  similarity (`thresholds*.npy`, `knn_thr*.npy`), so every exact answer has exactly k items. Similarities are f64
  products of the f64 queries with the stored f32 vectors.
- `runsys.py`: the run stage for one dataset and one system, in its own process (started by `run.py` under `taskset`
  on the build cores). Rows go to `results/<suite>/<dataset>/<system>.csv` (one per query and cell),
  `builds.csv` and `<system>_setup.csv` (the time to set each visible set); answers are dumped under
  `DATA/dumps/` for the check.
- `check.py`: every exact answer against the truth, with the rounding allowance of the earlier `threshold-db/check.py`;
  writes `results/<suite>/<dataset>/check.csv`.
- `report.py`: `results/<suite>/REPORT.md` (a table per type across datasets, the filtered approximate runs, the
  builds) and its figures (`plotting.py`, in the style of the earlier threshold-db and topk plots: exact methods solid,
  approximate methods dashed at their cheapest setting reaching a recall target, hollow where none did, names at the
  line ends): per dataset `<dataset>.png` (k-NN at k = 10 and threshold queries against the share of items visible,
  and threshold queries against the answer size); `recall_qps.png`, the ANN-Benchmarks view (per dataset and
  filter, recall@10 against queries per second, approximate methods through their Pareto frontier and exact methods
  as points; a dataset with several kinds of query, such as image and text, is drawn once per kind over that kind's
  queries alone, in `recall_qps_image.png` and `recall_qps_text.png`); at scale `scale.png` (time against N per filter, approximate k-NN
  at recall 0.9 and 0.95) and `scale_build.png` (build time, index size and peak memory against N).
- `public.py`: the public suites' driver (below).
- `capmem.py`: the optional memory cap (cgroup v1 and v2) and its evidence; `prep_scale.py`: the scale suites' prep
  (its sources in `scale_sources.py`, its truth in `scale_truth.py`, its checks in `check_scale_prep.py`);
  `machine.py`: the machine record a run keeps with its results.
- `systems/`: one adapter per system (`base.py` has the interface). `install/`: builds of PDX-BOND, ACORN, DiskANN
  and NemoANN, Qdrant's release binary, and `userdeps.sh` (the native builds' Ubuntu libraries unpacked without root,
  for `DEPS=`); `native/`: the ACORN, DiskANN and NemoANN drivers, and the header that builds DiskANN against
  OpenBLAS. `bioclip/`: the
  BioCLIP-2 fetch and prep. `adapters/`: LIMINAL as an algorithm in ANN-Benchmarks (`annb/`) and VIBE (`vibe/`).

## Running it

```bash
# once: the bindings (see bench/adapters/annb/README.md), faiss, and optionally PDX-BOND and ACORN
cd python && RUSTFLAGS="-C target-cpu=native" maturin build --release -o /tmp/wheels && pip install /tmp/wheels/pyliminal-*.whl
pip install faiss-cpu h5py matplotlib pyyaml        # faiss 1.13 or later has Panorama; 1.16.0 was used
bash bench/install/pdx.sh ~/src/pdx           # pdxearch with BOND
bash bench/install/acorn.sh ~/src/acorn       # then export ACORN_BENCH=~/src/acorn/acorn_bench

export SUITE_DATA=~/suite-data                      # outside the tree; HDF5 files are downloaded here
python3 -I bench/run.py quick                 # prep, run, check, report on every quick dataset
python3 -I bench/run.py quick --datasets yahoo-minilm-384-normalized --systems liminal,faiss-flat \
    --types exact,threshold --filters none,random-1
python3 -I bench/run.py quick --stages public --vibe ~/vibe --annb ~/ann-benchmarks
bash bench/install/diskann.sh ~/src/diskann  # then export DISKANN_BENCH=~/src/diskann/diskann_bench
bash bench/install/nemoann.sh ~/src/nemoann  # then export NEMOANN_DIR=~/src/nemoann
bash bench/install/qdrant.sh ~/src/qdrant    # then export QDRANT_BIN=~/src/qdrant/qdrant
# (without root: bash bench/install/userdeps.sh ~/src/deps, then DEPS=~/src/deps before diskann.sh and nemoann.sh)
python3 -I bench/run.py quick --stages prep,cap,report      # optional: the synthetic cap axis (see below)
python3 -I bench/run.py scale-test                           # the scale path on 200k / 500k / 1M (2 GB download)
python3 -I bench/run.py scale --download /big/disk/laion     # 10M / 40M / 100M (see the table below)
```

Options: `--core` (the timing core, default 3) and `--build-cores` (default 0-2); `--hdf5-dirs` (more places to look
for `<name>.hdf5`, such as VIBE's `data/`); `--drop-hdf5` and `--drop-corpus` (keep one large dataset on disk at a
time); `--step N` (time every N-th query only); `--reps`; `--keep-work` (keep the indexes; by default each system's
work directory is removed after its run). BioCLIP needs `--bioclip-raw` (the output of `bioclip/fetch.py`)
and `--bioclip-text` (a directory with the BioCLIP-2 text-prompt embeddings `text_q.npy` and `text_insample.npy`, and
optionally `text_train.npy` as the learn sample), since its text queries are not published anywhere.

## The protocol

As `../research/early-benchmarks/threshold-db`: queries run one at a time on one thread pinned to one core (`taskset`, the libraries' own thread
settings at 1, and the index's one-thread pool pinned with `core=`), warm (the data in memory), each (query, parameter)
5 times; a query's figure is the median of its 5, and a cell's the median over queries, with the p90 over the same
per-query medians. Builds may use several threads (`--build-cores`) and are recorded apart. Times are taken in Python
around each call, from the query vector to the ids as numpy; ACORN, served by a C++ process over a pipe, reports the
search call's own time, as in the earlier `threshold-db/ann.py`.

Exactness: `check.py` compares every exact answer with the f64 truth. An item that differs is within the rounding
allowance when |s - t| is at most what rounding the stored vectors and the query can move its similarity (f16 systems,
i.e. liminal: 2^-11 on each; f32 systems: 2^-24 on each plus an f32 accumulation bound of n 2^-24 sum_i |q_i x_i|). The
approximate runs report recall against the same truth (the k nearest visible items). Every dumped answer, approximate
ones included, is also checked against its visible set: `outside_visible` in `check.csv` counts returned ids outside
it, and the report marks a cell with any as WRONG.

## The public suites (`--stages public`)

`public.py` runs `bench/adapters/vibe/run.sh` and `bench/adapters/annb/run.sh` on the suite's datasets with the suite's `ALGOS`. For the
quick suite it shortens their parameter grids: each named algorithm's `run_groups` in the checkout's `config.yml` are
replaced by the suite's for the length of the run (values picked from the public grids), and the file is restored
afterwards (`python3 -I public.py quick vibe VIBE_DIR` prints the overlay without running). The suites' code is not
changed and their results stay in the checkouts; plot or export them with the suites' own tools.

## Adding a system

Write a class in `systems/` with `name`, `types` (any of `exact`, `threshold`, `approx`), `rounding` (`f16` or `f32`)
and `build(threads)`, then whichever of `knn(q, k)`, `range(q, t)`, `approx(q, k, param)` its types need, and
`set_visible(ids, name)` if it filters (`settings()` lists variants, such as faiss's id selector against a compacted
copy). Raise `Unavailable` from `build` when a library is missing: the run records it in `builds.csv` and goes on.
Register it in `systems/__init__.py`, add its parameters to `SYSTEM_PARAMS` in `suites.py`, and name it under a role of
the types it serves in each suite's `systems`.

## Adding a dataset

Add it to `datasets.py` (source `vibe` or `annb` take the public HDF5 files; another source needs a reader in
`prep.py`, as `bioclip` has) and to a suite's `datasets`. Every dataset is treated as cosine.

## Systems: versions and forms

- **liminal**: the working tree's `crates/liminal/` through `python` (built with `-C target-cpu=native`), built as
  `bench/adapters/annb/liminal/module.py` does: `pyliminal.Index.create` (`v2::create`: the partition, the dual-basis fit,
  with the learn sample as its query sample on out-of-distribution sets, and the encoding, all in Rust; planner `auto`)
  with the library's default build: clusters and groups by N, one partition cell, the default 1,024 support-table
  anchors, two deterministic levels at 16 and 32 bytes (the parameter `dlv`; `dlv=[]` builds the fit's six). Before
  2026-11-28 the build ran `tools/fit.py` and then `pyliminal.Index`; since then three things differ in the rows it
  records. Its detail gives `create_s`, the whole build, where it gave `fit_s` and `encode_s`. Its `index_bytes` no
  longer counts a fit's copy of the vectors (fit.py's `Xs.npy`), since create keeps none beside the index's
  `vectors.bin`, nor disk mode's separate `full.f16`. And between about 1.05M and 16.7M rows the support table now has
  the library's 1,024 k-means anchors, where the fit.py path had one per cluster up to 4,096; study B measured that
  change at 9.65M, paired over three seeds on one partition, within about 3% on every query type
  (research/leaves/REPORT.md, "Anchors"), so those rows are comparable with earlier ones to about that much. The
  k-means draws differ too (create's own random numbers and a sample of 200 rows per centre), so no build repeats an
  earlier one exactly. Exact k-NN is `knn`, the threshold query the
  bindings' `threshold` (`threshold2` through the planner, entity ids), approximate `knn_approx` (psi 3.5, 4.5, 6 in
  the quick suite), all under `set_visible`. With the parameter `fit_from` (the `compare` suite: `fit`) the index is
  built from a fit made beforehand under `DATA/fit/<dataset>` instead of creating one.
- **faiss-flat**: pip `faiss-cpu` 1.16.0. `search` and `range_search` on `IndexFlatIP`; under a visible set through
  `IDSelectorBitmap` (`idselector`) and over a compacted `IndexFlatIP` of the visible rows (`compacted`, built when the
  set is set).
- **faiss-panorama**: `IndexFlatIPPanorama`, 8 levels, after an orthogonal PCA rotation of the data and of each query
  (inside the timed call), as the earlier `threshold-db/ann.py`. Under a visible set through `IDSelectorBitmap`.
- **pdx-bond**: `pdxearch` from github.com/cwida/PDX at 91618e0 (the last revision with BOND), `IndexBONDFlat`: L2 over
  the unit vectors, the PDX layout in blocks of 10,240, written by the adapter and mapped (`restore`). k-NN only (PDX
  has no range search); under a visible set `filtered_search` with a selection vector.
- **faiss-hnsw**: `IndexHNSWFlat`, M 16, efConstruction 200, inner product; efSearch 64, 256, 1024 with
  `IDSelectorBitmap`.
- **acorn**: ACORN-γ (stanford-futuredata/ACORN at c259f11 with `install/acorn.patch`, the static
  `faiss_avx2` library) through `native/acorn_bench.cpp`: M 32, γ 12, M_β 32, L2 over the unit vectors;
  efSearch 64, 256, 1024. The build is one piece on the build cores.
- **faiss-ivf-panorama**: `IndexIVFFlatPanorama` (faiss 1.14 and later), 8 levels, inner product, after the same PCA
  rotation as faiss-panorama; nlist 4096 from a million vectors, else the power of two nearest 4 sqrt(N); approximate
  k-NN by nprobe, under a visible set through `IDSelectorBitmap`.
- **Unfiltered only** (the public suites' quick algorithms, as adapters on this runner so that they are timed as every
  other system; `systems/ann_libs.py` and `faiss_sys.py`): **hnswlib** 0.8.0 (pip; space `ip`, M 16 and 36,
  efConstruction 500); **faiss-ivfpqfs** (`IVF1024,PQ{d/2}x4fs` under `IndexRefineFlat`, nprobe by k_factor, as
  ANN-Benchmarks' faiss-ivfpqfs); **glass** 2.1 (github.com/zilliztech/pyglass at d2296ec, built from source with
  `-march=native` against pybind11 2.x; the pip wheel `glassppy` needs AVX-512), VIBE's form: HNSW R 32, L 400, SQ8U
  graph and search quantisers, FP16 refine; **pynndescent** (pip; metric `dot`, ANN-Benchmarks' angular groups NN-40
  and NN-80-accurate, epsilon per query).
- **pgvector**: PostgreSQL with pgvector, sequential scans, one worker; `ORDER BY v <#> q LIMIT k` and
  `WHERE (v <#> q) <= -t`, a visible set as `id IN (SELECT id FROM vis_...)`. Timed at the client as
  the earlier `threshold-db/dbrun.py`. Needs `psycopg` and `PGVECTOR_DSN`; pin the server to the timing core yourself.

## The comparison suite (`compare`)

Every query type under every filter (none, random-1, random-25, region-1, region-25) on eight datasets, with
approximate k-NN run unfiltered on this runner too, so that the public suites' graph and quantisation indexes are timed
exactly as the filtered systems are. Exact k-NN at k = 10; threshold at 0.01%, 1% and 10% unfiltered and 1% of the
visible set under a filter. Approximate k-NN at k = 10 over grids that reach from about recall 0.8 to as high as each
system goes (`suites.py`, `COMPARE`): liminal psi 1.5 to 9; faiss HNSW and ACORN ef 10 to 16,384; faiss IVF-Panorama
nprobe 1 to 4,096; IVF-PQ fast scan nprobe 1 to 128 by k_factor 4, 16, 64 and 256; hnswlib ef 10 to 1,000 on M 16 and
36; glass ef 10 to 1,000; pynndescent epsilon 0 to 0.36 on two graphs. liminal is built from the fits under
`DATA/fit/<dataset>` (`fit_from`), not refitted.

`report.py` adds, for any suite with approximate k-NN, a table of each system's time at recall 0.8, 0.9, 0.95 and 0.99
(the fastest grid point that reaches it, and its ratio to liminal's), an at-a-glance table against faiss HNSW and the
fastest other system, and `approx_panels.png` (recall@10 against ms per query, one panel per dataset and filter, log
time axis).

Three summary charts average over datasets, one panel per filter: each system's speed-up over faiss flat with the same
filter, as a geometric mean over the datasets with a bar for their range.
`plot_avg_approx.py <results dir> <png>` draws approximate k-NN at each recall target (a hollow dot: the system reached
that recall on only some datasets); `plot_avg_exact_threshold.py <results dir> <png> exact|threshold` the other two.
In `results/compare/` they are `avg_approx.png`, `avg_exact.png` and `avg_threshold.png`.

```bash
export SUITE_DATA=... ACORN_BENCH=.../acorn_bench
python3 -I bench/run.py compare --datasets inaturalist-resnet-2048-cosine --stages run,check,report \
    --core 11 --build-cores 0-7
```

Results: `results/compare/` (all eight datasets, 2026-11-22, a Ryzen 9 5900X under WSL2, AVX2 without AVX-512; timing on core 11 with its
sibling 10 idle, builds on cores 0-7). The liminal rows were rerun on 2026-11-23 with the bindings and library at liminal's
ce07b42 (branch claude/sleepy-gauss-oxn4mm, the approximate k-NN speed-up), on the same fits and machine; the other
systems' rows are from 2026-11-22. Not run: qsgngt, which ANN-Benchmarks installs as a
prebuilt wheel and binaries from a third-party repository with no source. The iNaturalist cells of faiss HNSW and
IVF-Panorama under region-1, and of IVF-PQ fast scan, were rerun after their grids were widened; every other cell is
from one run per dataset.

## The memory-cap axis (`--stages cap`): optional and synthetic

How memory-constrained runs are meant to be done is the scale suite below: on whatever machine runs it, its RAM is the
cap. The cap axis is an optional synthetic test besides it, not part of any suite's default stages (run it with
`--stages cap`). Read its figures with care:

- It is meaningful only on a normal machine or VM whose storage is not cached by a hypervisor. A VM's host often caches
  its virtual disk (and WSL2's vhdx may be cached by Windows), so reads the cgroup forces out of the guest's page cache
  come back from the host's memory, not from the device. This sandbox's disk is such a disk: 4 KiB O_DIRECT reads of a
  recently written or read file took about 33 us at the median, of a large file nobody had read about 650-750 us.
- A system that reads with O_DIRECT (DiskANN) bypasses the page cache, so a cgroup cap does not constrain its reads at
  all: for it the result is the peak memory it needed (the evidence table), not a time under pressure.

A cap is a fraction of the dataset's size, defined as **N x d x 4 bytes** (its f32 vectors as distributed): 50%, 25%
and 10%, plus `uncapped` (the same code path with no limit). Every system on a dataset gets the same cap, for its whole
query process, page cache included, with no swap, so that only the page cache gives way. The quick suite runs the axis
on yahoo-minilm-384 and laion-clip-512, the full suite on every dataset and `scale-test` on laion-s200k when asked
(`suites.py`, `caps`). Under a cap each warm query's last repetition records its storage reads (the system's own
counters, the bytes its processes read, major faults), reported per cell with the peak memory.

**How it is applied** (`capmem.py`, `runsys.py --cap`). Each system builds once, uncapped, on the build cores, and keeps
its index in the work directory. Each cap then runs in a fresh process that first moves into a memory cgroup of its own
before it allocates anything: on cgroup v1 (as in a container whose memory controller is writable) a child of its own
group; on cgroup v2 the scope `run.py` starts it in, `systemd-run --user --scope -p MemoryMax=infinity
-p MemorySwapMax=0` (as the earlier `threshold-db/REPORT_CAPPED.md` did). It opens the kept index without rebuilding,
drops every file of the system from the page cache (fsync, then `posix_fadvise(DONTNEED)`; pages another group left in
the cache would otherwise serve it unseen) and reclaims its group's cache, then sets the limit: v1
`memory.limit_in_bytes` and `memory.memsw.limit_in_bytes` (memory plus swap), v2 `memory.max` and
`memory.swap.max = 0`. A server the system drives (DiskANN's) is started by that process, so it is inside the group.
After each cell the run logs the group's usage, anonymous and file memory, peak, limit hits (v1 `failcnt`, v2
`max` events), OOM kills, major faults and the bytes read from storage (`caps/<system>.cap-<cap>.mem.csv`). On this
container's kernel (6.18, cgroup v1) `failcnt` stayed at 0 although the groups ran at their limit; the evidence that a
cap held is the peak equal to the limit, the usage pinned there, and the storage reads (the mapped faiss scan, for
instance, read its whole file again on every query under every cap).

**Does not fit.** A limit the kernel refuses (v1 cannot shrink the group below what it cannot reclaim, EBUSY), and a
process the OOM killer stops under the cap, are recorded as `does not fit` in `caps/status.csv`; the cells a run
finished before an OOM kill are kept. An in-memory system named on the axis (faiss HNSW) is built inside each capped
process and the cap set after it, so a cap below what it holds is refused or ends in an OOM kill: `does not fit`.

**Cold and warm.** Each cell first times one cold query (query 0, once): liminal drops its full vectors (the codes stay),
the other systems their group's page cache (anonymous memory, such as faiss IVF's centroids and DiskANN's PQ codes,
stays). Then the warm repetitions run as everywhere (20 queries, 5 repetitions; the mapped faiss scan, which reads its
whole file per query once the file no longer fits the cache, 5 queries once).

**The systems under a cap** (`disk = True` in `systems/`):

- **liminal, disk mode**: the saved index opened with `v2::open` (its codes are mapped from their files, so they are
  page cache too, not anonymous memory) and the full vectors moved to a file of their own (`full_file`:
  `Rows::to_file`, a fresh file outside the saved index's `encoded-*` directory, which `to_file` refuses), read as the
  earlier capped runs read them: `MADV_RANDOM`, pread through io_uring with `willneed` ahead of each batch, O_DIRECT for
  extents from 8 KiB, and the planner pricing those reads (`disk_constants`, timed once per machine and cached in the
  index directory). The bindings' options mirror `crates/liminal-cli/src/run2.rs`'s `--full-file`, `--full-advice`, `--full-read`,
  `--willneed`, `--direct-min` and `--dontcache-min`.
- **faiss-flat-mmap**: `IndexFlatIP` written to a file and opened with `IO_FLAG_MMAP_IFC` (the scan baseline).
- **faiss-ivf-disk**: IVF4096 (fewer lists below 1M vectors) with QT_fp16 codes and `OnDiskInvertedLists`, the earlier
  `threshold-db/capped/faiss_capped.py`; approximate, nprobe 16, 64, 256; under a visible set through
  `IDSelectorBitmap` in `SearchParametersIVF`, as faiss HNSW.
- **diskann**: DiskANN's SSD index (microsoft/DiskANN C++ 0.7.0 through `native/diskann_bench.cpp`; R 64, L 100,
  Linux AIO with O_DIRECT, no node cache), approximate and unfiltered (it takes no query-time visible set), search list
  20, 50, 100, 200, beam width 2. Its PQ codes are the part that must stay in memory; one index per dataset is built with
  a PQ budget of 5% of the dataset's size (half the 10% cap), so it fits every cap; the budget is recorded with the
  build (`caps/builds.csv`). For a memory tier the PQ size comes instead from `budget_gb` (the tier's total, less
  `reserve_gb`, default 0.3 GB, for the runner), by the measured model below, or is given as `pq_bytes`; what the
  budget leaves beyond the codes fills DiskANN's node cache (breadth first from the medoid, at most 10% of the nodes,
  `node_cache`). The diskannpy wheel wraps the
  same release but times through Python and has no wheel for newer Pythons, so the C++ library is built directly
  (`install/diskann.sh`, against OpenBLAS: DiskANN's CMake insists on Intel MKL, 2.2 GB, for four BLAS/LAPACK calls).
  One change was needed: with one search thread, `load()` deadlocks in 0.7.0 (it holds the only I/O context while
  reading the medoids), so the server opens two contexts.
- **nemoann**: NemoANN (github.com/GyuyeongKim/NemoANN-public at da369fe, a modified PipeANN; `install/nemoann.sh` with
  `install/nemoann.patch`, served by `native/nemoann_bench.cpp`), approximate, unfiltered and under any visible set.
  Each visible set the prep holds is a label, the rows' memberships a `.spmat` label file, and a filtered query names
  its set's label: NemoANN checks the label in memory before each read and moves through a failing node with its
  in-memory neighbour list ("graph tunneling"). The build is the authors' (`prepare.sh`): a Vamana disk index (R 96,
  build list 128, 32-byte PQ), a navigation graph over a 1% sample, and the neighbour store (R_max 32). In memory: the PQ
  codes, the neighbour store, the navigation graph, the labels and two row maps; on disk, read with io_uring
  (O_DIRECT): the graph and the f32 vectors. With `budget_gb` the PQ size is what the budget leaves after the rest
  ("does not fit" below a byte a vector). Search list L from the grid, beam width 32, mem_L 10, as the paper; one search
  thread on the timing core, and its io_uring polling thread (SQPOLL) pinned to another physical core (`aux_core`,
  `$SUITE_AUX_CORE`, else the first build core): left alone the poller inherits the search thread's single-core
  affinity and the two contend for it (on glove-100, 47 ms a query instead of 1.1). So NemoANN's queries use two
  cores where every other system's use one: its times are one query in flight, but not one core's work. The patch adds that pinning
  (`NEMO_SQPOLL_CPU`, `IORING_SETUP_SQ_AFF`) and reads the neighbour store into anonymous memory, where upstream maps
  its file, so that a memory cgroup cannot drop it as page cache. With `index_from="diskann"` NemoANN uses the
  DiskANN 0.7 index already built in the sibling work directory (DiskANN's disk layout is NemoANN's, read as it is)
  and writes only its own PQ codes, navigation graph, labels and neighbour store; DiskANN's own PQ pivots differ from
  NemoANN's by one section (an identity dimension order NemoANN still reads), so its codes are rebuilt rather than
  converted. The search call's own time is reported, with its SSD reads, the bytes they read and the nodes tunnelled.
- **qdrant**: Qdrant's server (v1.20.2, the static musl release binary, `install/qdrant.sh`), started by the adapter
  as a child process, so inside the cap's cgroup, with its storage in the work directory, configured as its documents
  set it up for data larger than memory: vectors on disk as float16, the HNSW graph on disk (m 16, ef_construct 100),
  quantised vectors held in RAM (`always_ram`: int8 scalar, quantile 0.99; with `budget_gb`, binary where the int8 copy
  does not fit), and searches rescored from the vectors on disk (oversampling 2). Inner product. Each visible set is a
  value of an indexed keyword payload field, created before the graph so that Qdrant adds its per-value links, and a
  filtered query matches it. Build: the server on the build cores, the rows uploaded over REST with indexing off, then
  indexing on until the collection is green (upload and indexing times and the storage's size go to `builds.csv`).
  Queries: the server restarted pinned to the timing core with one search thread and one HTTP worker, one indexed
  segment searched (Qdrant keeps an empty appendable segment beside it, which the build's segment count includes);
  each query's time is the server's own `time` (the handler's, without the client round trip), and the request's
  hardware counters go to the query stats. The adapter needs no client package (orjson, if installed, speeds the
  upload).
- **pgvector** (full suite): the adapter is defined; under a cap its server must run inside the group (restart the
  postmaster from the capped process, with `shared_buffers` under the cap). Not run here.

**A memory tier's budget.** The out-of-memory evaluation (`scale-eval/PLAN.md`) gives every system one total memory
budget. `--cap` (runsys.py, and `--caps` in run.py) takes it as an absolute size (`2.5GiB`, `800MiB`, `3G`) as well as
a fraction of N x d x 4 bytes, and run.py gives an absolute cap to the systems that size themselves to a budget
(`budgeted`: DiskANN, NemoANN, Qdrant) as `--budget`, their parameter `budget_gb`, building each such system for that
cap before running under it. Each sizes what it holds by a model of its driver's anonymous memory, measured on
glove-100 (1.18M rows, 100 dimensions) and yahoo-minilm-384 (0.68M, 384) after loading and 20 queries per filter at
the grid's largest setting, after `reserve_gb` (default 0.3 GB) for the runner:

| system | fixed | a row | each code byte a row | other | measured points (driver's anonymous memory, MB) |
|---|---|---|---|---|---|
| DiskANN | 15 MB | 0 | 1.0 | a cached node: its vector (to 8 floats) + 4 (R + 1) + 400 B | glove PQ 16 / 64: 25.8 / 82.7; with PQ 100 and 118,351 nodes: 233.4; yahoo PQ 16 / 64: 18.1 / 50.7; PQ 384 and 67,730 nodes: 414.4 |
| NemoANN | 65 MB | 202 B (+ 4 (R_max - 32)) | 1.05 | 0.052 B a dimension a row (the navigation sample), 12 B a label entry | glove PQ 16 / 32 / 100: 326.9 / 316.5 / 415.0; yahoo PQ 16 / 32 / 64: 200.7 / 215.8 / 245.7 |
| Qdrant | 20 MB | 158 B | 1.16 (d bytes int8, d / 8 binary) | | glove int8 / binary: 318.8 / 200.0; yahoo int8 / binary: 394.6 / 139.8 (settled: 10 s without a 1% drop) |

The fixed and per-row parts are fitted to these points and then raised until the model is above every one (by 8 to 27
MB for DiskANN, 10 to 41 MB for NemoANN, 25 to 34 MB for Qdrant). NemoANN's 202 B a row is its neighbour store (132 B at
R_max 32), its row maps (8 B), and what its loads leave with the allocator (tcmalloc keeps the temporary copies); its
model is about 60 B a row above the first one this branch had, which the review found short by 58-65 B. Checked by
building each system for a budget that picks a given size and capping its run 60 MB above the model's prediction for
that size (the runner holds about 20-30 MB): DiskANN glove PQ 32 (cap 108 MiB, the group's anonymous memory at the
end 63 MiB), yahoo PQ 100 (137, 92); NemoANN glove PQ 24 (389, 346), yahoo PQ 48 (299, 253); Qdrant glove int8 (386,
325), yahoo binary (214, 155). Every one ran its cells under the cap. Qdrant's first opening after an upload replays
its write-ahead log and holds about twice its later anonymous memory (yahoo binary: 253 MiB, then 136), so its build
ends by opening the collection once more.

A budget below a system's floor (its model at the smallest codes, with the reserve) is "does not fit" at the build.
The budget sizes the build, so each tier is a build of its own, but DiskANN and NemoANN keep their graph: a kept index
(the cap axis keeps its build; elsewhere `--keep-work`) of the same corpus and graph is reused, and only its PQ codes
are rewritten for another size (`diskann_bench pq`, `nemoann_bench pq`; on glove-100, 34 to 93 s against DiskANN's
276 s build, and 12 to 38 s against NemoANN's 908 s). NemoANN's reuse is keyed on the graph it reads, so on DiskANN's
graph (`index_from`) a rebuilt DiskANN index (another size or time) makes NemoANN rebuild its neighbour store and
navigation graph. Qdrant rebuilds. NemoANN and Qdrant hold their parts in anonymous memory and read the rest with
O_DIRECT (NemoANN) or through the page cache (Qdrant's mapped vectors and graph), so under a cap Qdrant's reads
compete for the page cache as liminal's do, and NemoANN's, like DiskANN's, do not. Qdrant's allocator gives back what
opening the collection used only over some seconds (on glove-100, 404 MiB anonymous at once, 271 MiB 20 s later), so
its adapter waits for that to settle before the cap is set.

**A server under a cap.** The servers (DiskANN's, NemoANN's, ACORN's drivers, Qdrant) are children of the runner, so
in its cgroup, and die with it (`PR_SET_PDEATHSIG`); closing one waits a minute (Qdrant two) and then kills it. The
OOM killer usually stops the server, the largest process, rather than the runner: the runner then sees its server
gone, finds the group's OOM-kill count risen (`memory.events`, v1 `memory.oom_control`), records "does not fit" (in
`caps/status.csv`, or in `builds.csv` for a build under a suite's `mem_max`) and exits with 3.

**faiss IVF on disk** maps its lists with the kernel's default readahead, which under a tight cap read far more than
the probed lists (glove-100 at a 113 MiB cap, 10 queries unfiltered at nprobe 16, 64 and 256: 0.6, 24 and 129 GB read, a median of
2.6, 703 and 2,776 ms a query); the adapter now advises random access (`MADV_RANDOM`, the parameter `advice`;
"normal" restores the old behaviour) on the mapped lists, and the same cells read 13, 41 and 115 MiB at 1.7, 5.3 and
14 ms. Its committed capped rows were taken without the advice and are not rerun.

`disk-test` is a smoke suite for these four systems on two small prepared sets (glove-100-angular, yahoo-minilm-384),
approximate k-NN unfiltered and under random 1% and 25% visible sets, uncapped and capped at all and a quarter of
N x d x 4 bytes. Its rows are checks that the adapters work, not results.

## The LAION scale suite (`scale`, `scale-test`)

Speed only: "validate correctness at smaller scales, speed at larger ones". LAION-400M's CLIP ViT-B/32 embeddings,
512 dimensions, at 10M, 40M and 100M (`laion-10m`, `laion-40m`, `laion-100m`), with text embeddings as
out-of-distribution queries, as VIBE's laion-clip-512.

**Source.** LAION's own release at `deploy.laion.ai/8f83b608504d46bb81708ec86e912220/embeddings/` (`img_emb/`,
`text_emb/`, `metadata/`): 410 parts of 1,000,448 rows (the last 518,720), f16, about 1 GB each. Part 0's images are
exactly VIBE's laion-clip-512 corpus (checked: within 9e-8 of VIBE's `train` after normalisation), and VIBE draws its
queries and learn sample from `text_emb_0.npy`, so the scale sets extend VIBE's. The address VIBE's `datasets.py`
uses, `the-eye.eu`, serves an expired TLS certificate (and 403 over plain HTTP); `cat-state/clip-embeddings` on Hugging
Face holds only one 9,212-row sample part; `laion/relaion400m` holds metadata only (and is gated).

**Sets.** A population is the first 100 parts (99,687,027 rows: part 8 holds 642,675). Each size takes the same uniform random fraction of
every part's rows (10%, 40%, 100%), the smaller sizes a prefix of the same per-part permutation, so 10M is inside 40M
inside 100M and each is stratified by part, as `research/native-prototype/REPORT_SCALING.md` built R1M inside R3M. Queries: 100 text rows of
part 0; the learn sample: 100,000 other text rows (for the dual fit). Visible sets: random 1%.

**Prep** (`prep_scale.py`) streams: one part at a time is downloaded, its rows for every size are normalised and
written as f16 (`corpus16.npy`; no f32 copy at scale), and the part is deleted. The truth then comes from two
streaming passes over each size's stored corpus (`scale_truth.py`, described under the scale evaluation below), so
`order.npy` (the top 100), the k-NN boundaries and the thresholds are exact up to f32 rounding, computed without an
N x nq matrix (the f64 prep would need 80 GB at 100M). Sets prepared before 2026-11-29 got the same truth from one
pass that kept a running top K per query; the two agree up to the order of tied items, and their k-NN boundaries and
thresholds differ by up to 3e-7 (the products' summation order; within the allowance below). The visible sets are now
made by `prep.visible_set` and seeded as prep.py seeds them, so a fresh prep of `results/scale-test`'s sets
(`laion-s200k`, `-500k`, `-1m`) would draw other `random-1` rows than those results used. No answer dumps and no check
stage: exact k-NN is compared with the streaming truth, the threshold answer sizes are recorded, and approximate k-NN
gets its recall.

Items of an exact k-NN answer that differ from that truth are examined with check.py's rounding allowance (f16 vector
and query, 2^-11 each), plus n 2^-24 for the truth's f32 sums (`scale_diffs.csv`, marked `~` or `WRONG` in the report).
The streaming truth itself applies no allowance. In the scale test the few that differ are exact ties (two rows with
bit-identical stored vectors, one in the answer and one not) or pairs within about 2e-6 of each other whose order flips
when the query is rounded to f16, as liminal rounds it: with the f16 query liminal's item is the larger one.

**Systems**: liminal (exact, threshold, approximate; disk mode: its saved index mapped, the full vectors on file),
faiss flat over f16 (`IndexScalarQuantizer` QT_fp16, mapped; 10 queries once: a scan at 100M reads 100 GB), and for
approximate k-NN faiss IVF on disk, DiskANN's SSD index and faiss HNSW over f16 (`IndexHNSWSQ` QT_fp16, M 16,
efConstruction 200; in memory). `scale-test` is the same code on two parts: 200k inside 500k inside 1M.

**The machine is the cap.** The scale suite runs on whatever machine it is given, with no cgroup limit: the machine's
RAM is the cap. `run.py` records the machine with the results (`results/<suite>/machine.json`, shown at the top of the
report): CPU model, cores and SIMD flags (AVX2, AVX-512), RAM and swap, free space on the data disk, kernel, and
virtualisation (`systemd-detect-virt --vm` and `--container`, else /sys/class/dmi and the CPU's hypervisor flag). The
report labels each size's regime against that RAM: the f16 vectors and each system's footprint (its index on disk, or
what an in-memory system holds; and its build's peak RSS) `fits` (at most half the RAM), `partly fits` (up to the
RAM) or `exceeds RAM`. The in-memory systems run too: one the OOM killer stops, or that refuses (DiskANN when its
build would not fit on the disk), is reported as `does not fit`, not skipped. Each query's last repetition records its
storage reads (KiB its processes read, major faults, liminal's io_uring reads, DiskANN's reads and rounds), in the
`stats` column and the report's "Storage reads per query". The sizes are fixed, so runs on different machines share
data points.

**What each size needs** (from the 1M-scale measurements here, 512 dimensions; scale linearly):

Measured here at 200k, 500k and 1M (`results/scale-test/`, 3 build threads on a 2.1 GHz Xeon, 15 GB), extrapolated
linearly above that; nothing above 3M has been measured for the index (`research/native-prototype/REPORT_SCALING.md`).

| | per million vectors (measured) | 10M | 40M | 100M |
|---|---|---|---|---|
| download (streamed, one 1 GB part on disk at a time) | all 100 parts whatever the size, 100 GB, plus 1 GB of text | 101 GB | 101 GB | 101 GB |
| prep time (download-bound here: 60-110 s a part) | | 2-3 h | 2-3 h | 2-3 h |
| corpus16.npy | 1.0 GB | 10 GB | 41 GB | 102 GB |
| liminal files: Xs.npy (fit) + saved index (vectors.bin, codes) + the disk-mode copy of the vectors | 2.3 GB + 1.0 GB | 34 GB | 136 GB | 340 GB |
| liminal codes alone (on file in disk mode, so page cache under a cap) | 0.3-0.4 GB (0.43 GiB at 768-d, threshold-db) | 4 GB | 16 GB | 40 GB |
| liminal query process in disk mode: anonymous memory at open | 152 MiB at 1M (90 MiB at yahoo's 677k) | ~1.5 GiB | ~6 GiB | ~15 GiB |
| liminal build: peak RSS (fit.py, then the encode, which holds the f16 vectors on the heap) | 2.0 / 2.4 / 3.0 GiB at 0.2 / 0.5 / 1M | ~15 GiB | ~54 GiB | ~130 GiB |
| liminal build time (3 threads) | 350 s (fit 139 s, encode 127 s) | ~1 h | ~4 h | ~10 h |
| liminal exact k-NN, k = 10, one thread | 53 ms (11 ms at 200k, 27 ms at 500k) | | | |
| faiss flat f16, mapped: file / one scan | 1.0 GB / 150 ms from the page cache | 10 GB / 1.5 s | 41 GB / 6 s | 102 GB / 15 s from the cache, about 50 s from a 2 GB/s disk |
| DiskANN: index / disk during the build (f32 corpus file, the graph build's copy, the index) / build peak RSS / build time | 6.0 GB / 8.4 GB / 4.1 GiB at 500k / 1,040 s (at 500k: 519 s) | 60 GB / 84 GB | 240 GB / 340 GB | 600 GB / 840 GB |
| faiss HNSW f16 (in memory): index / build peak RSS / build time | 1.07 GB / 2.8 GiB / 230 s | 11 GB / ~25 GiB / ~40 min | 43 GB / ~100 GiB | 107 GB / ~250 GiB: exceeds most machines' RAM |
| faiss IVF on disk: files / build peak RSS (lists are built in memory, then moved to disk) | 1.0 GB / 3.3 GiB | 10 GB / ~30 GiB | 41 GB / ~130 GiB | 102 GB / ~330 GiB: build in shards (faiss's `merge_ondisk`) |

The liminal rows assume the in-memory build (`v2::rebuild`) that the bindings use; at 100M its heap copy of the vectors
alone is 100 GB, so build where memory allows or with a build that writes the vectors to file as it goes (the earlier
capped runs built in memory, then moved the vectors to a file).

**Known limits of the index at scale** (flagged, not fixed here, since `crates/liminal/` is out of bounds for this work):

- Cluster size: max(1000, isqrt(N)) items per cluster by default (`--per-cluster by-n`), so about 3,160 clusters at
  10M and 10,000 at 100M; untested above 10M.
- Rows per cluster: positions inside a cluster are 32-bit (checked 2026-11-29; an earlier note here of 16-bit
  positions described the sub-clustered prototype, not the library). Under the default rule the largest clusters
  pass 65,536 rows from about 170M items; that is tested, not a limit.
- `fit.py` fits its k-means on a 200,000-row sample, whatever N.
- Build memory above 3M is unmeasured (`research/native-prototype/REPORT_SCALING.md` stops there).

## How query time grows with N (`scale-size`, `scale-size-test`)

Speed only, unfiltered: how each system's time per query grows as the corpus goes from half a million rows to ten
million, all in memory on one machine. The answer is in `results/scale-size/REPORT.md` and `scale_size.png`.

**Sizes.** One population, the first 10 parts of LAION-400M (9,646,707 rows: some parts are shorter than 1,000,448),
taken by `prep_scale.py` exactly as the scale suite takes its sizes: 5%, 10%, 20%, 50% and 100% of every part's rows,
nested and stratified by part, so `laion-p10-500k`, `-1m`, `-2m`, `-5m` and `-10m` hold 482,332, 964,673, 1,929,345,
4,823,354 and 9,646,707 rows (the names round). Each size is its own f16 file, 17.9 GB in all.

**Queries.** 200 in one set: queries 0-99 are text embeddings of part 0 (out of distribution, as VIBE's laion and the
scale suite), queries 100-199 image embeddings of part 10, outside the population (in distribution). `meta.json`
records the kind of each (`query_kinds`) and the rows they came from (`query_source`); the plot and the report split
every figure by kind, so each is a median over 100 queries. The truth for all 200 comes from the same streaming pass
as the scale suite's (top 100, k-NN boundaries, thresholds at 0.01% and 1%); on the 50k test set it agrees exactly
with a brute-force f64 top 10, and every threshold answers its share. liminal's learn sample is mixed to match the
queries: 50,000 other text rows of part 0 and 50,000 other image rows of part 10 (none of them a query).

**Recall and duplicates.** LAION holds many exact duplicate images. Where bit-identical vectors straddle the 10th
place, the truth's choice among them is arbitrary, and on the 20k test set it alone held every system below recall
0.997. At scale, approximate recall therefore counts a returned item as found when its stored vector is bit-identical
to a truth item that was not returned, matched one to one (`runsys.py`, `duplicate_hits`; it applies to the `scale`
suites too). Exact k-NN's `nonmatch` is unchanged: items differing from the streaming truth are examined in
`scale_diffs.csv` as before.

**Systems** (`suites.py`, `size_suite`):

- **liminal** in memory (not disk mode): fitted here by `fit.py --basis dual --query-sample learn.npy` on 8 threads,
  as the adapter does when no `fit_from` is given, then encoded; exact k-NN (k = 10), threshold (0.01% and 1%) and
  approximate k-NN over the compare suite's psi grid (1.5 to 9). The queries run on the saved index reopened after the
  encode (`reopen`: `pyliminal.Index` on the directory again, which takes `v2::open`, mapping the saved index and
  encoding nothing, as any later process does), not on the index the encode (`v2::rebuild`) left in the process: at
  9.65M that one crashed twice, a segfault in `liminal::v2::q::run_cluster` (an out-of-bounds 32-byte AVX2 read, at
  offsets 0x24c606 and 0x24abf1 of the bindings built from liminal ce07b42), once in the 1% threshold cell and once in
  exact k-NN, while the reopened index ran the whole sequence (exact, then both thresholds, 5 repetitions of 200
  queries each) twice without a fault. The library is not changed here; the fault is flagged for it. The fit and
  saved index live in the work directory and are removed after each size's run.
- **faiss HNSW** over f16 (`IndexHNSWSQ` QT_fp16) at every size, M 16, efConstruction 200, ef 10 to 16,384.
- **faiss IVF-PQ fast scan**: the compare suite's `PQ{d/2}x4fs`, but the refine reranks on f16 vectors
  (`IndexRefine` over `IndexScalarQuantizer` QT_fp16, not `IndexRefineFlat`), so the 10M index is half the size;
  nlist the power of two nearest 4 sqrt(N) (2,048, 4,096, 4,096, 8,192, 16,384), trained on max(200,000, 40 nlist)
  rows; nprobe 1 to 4,096 (faiss caps it at nlist) by k_factor 4, 16, 64 and 256. At 9.65M (nlist 16,384) recall
  0.99 first comes at nprobe 4,096.
- **pynndescent**: the compare suite's NN-40 and NN-80-accurate graphs over an f32 copy of the vectors in memory,
  each build in a process of its own (`split_builds`; its rows carry the build as `setting`). NNDescent copies an f32
  array it is given (to normalise it) and `prepare()` reorders that copy into another, so the adapter releases its own
  f32 array before `prepare()`. Its build still peaks at about 6 GiB per million rows (34 GiB at 4.82M): at 9.65M both
  builds were stopped by the OOM killer under the 40 GiB cap about two minutes in (the adapter's f32 array and
  NNDescent's normalised copy are 18 GiB each, and the build peaks well above both); the machine has 47 GiB, so they
  are recorded as `does not fit`.

Approximate k-NN for all four; exact and threshold for liminal only. The protocol is the compare suite's: one query at
a time on core 11, 5 repetitions, a query's figure the median of its 5, a cell's the median over the kind's queries;
builds on cores 0-7. Each system's process runs under `systemd-run --user --scope -p MemoryMax=40G
-p MemorySwapMax=2G` (the suite's `mem_max` and `swap_max`): an OOM kill is recorded as `does not fit` in
`builds.csv`. A process still running after 6 hours (`timeout_h`) is stopped by pid and recorded as `not run`.
`builds.csv` holds each build's time, peak RSS (with liminal's fit.py; it includes the pages of the memory-mapped
corpus a build reads, about 1 GiB per million rows), the index's size, and in `detail` the process's memory after the
build: `rss_after_build_gib` (VmRSS), `anon_after_build_gib` (RssAnon) and `held_after_build_gib` (anonymous memory
plus the resident pages of files mapped from the system's work directory, such as liminal's saved index: what the index
holds in memory, without the mapped corpus). `held_after_queries_gib`, added after the queries, counts in the same way
the servers a system drives (ACORN's, DiskANN's, NemoANN's and Qdrant's processes) beside the runner, since
bench/scale-adapters (2026-11-29); before it, the server's memory was left out, so ACORN's and DiskANN's committed rows
miss their index (ACORN's whole graph, DiskANN's PQ codes) and are not comparable with later ones. They are not rerun.

Results: `results/scale-size/` (2026-11-23, a Ryzen 9 5900X under WSL2, 47 GiB, AVX2; the bindings and library at
liminal ce07b42). Every cell is from one run, except that liminal ran at every size again on its reopened index (and
twice at 9.65M, both complete); faiss IVF-PQ at 0.48M again on the grid widened to nprobe 4,096; and faiss HNSW and
IVF-PQ at 0.48M to 1.93M, and pynndescent at 0.48M and 0.96M, again so that their builds record the memory they hold
and pynndescent's peak without the adapter's copy. On the same build, the reopened index's exact k-NN took the same
time as the freshly encoded one's (4.82M: 81.4 ms both; 9.65M: 148.5 against 146.1 ms over all 200 queries).

`plot_scale.py` draws `scale_size.png` (log-log, rows against ms per query; per kind: approximate k-NN at recall 0.9,
0.95 and 0.99, the fastest grid point whose mean recall over that kind's queries reaches the target, a gap and a
hollow marker at the best point where it does not; and liminal's exact and threshold queries) and writes `REPORT.md`
with the same numbers, the log-log slope from the smallest size to the largest, and the builds.

```bash
export SUITE_DATA=...                                  # about 18 GB for the corpora, 23 GB more during the 10M run
python3 -I bench/run.py scale-size-test --stages prep,run --core 11 --build-cores 0-7   # 20k and 50k, 3 GB download
python3 -I bench/plot_scale.py bench/results/scale-size-test scale-size-test
python3 -I bench/run.py scale-size --stages prep                # 12 parts downloaded one at a time, about 30 min
python3 -I bench/run.py scale-size --stages run --core 11 --build-cores 0-7 --datasets laion-p10-500k
python3 -I bench/plot_scale.py                                  # results/scale-size/
```

### Why LIMINAL's approximate query time grows with N

Two experiments on the same corpora and queries (2026-11-23, same machine and library).

**A fixed cluster size (`scale-size-pc2000`).** fit.py's default cluster size then grew with N above 2M rows (4,000
at 4.82M, 8,000 at 9.65M). The suite `scale-size-pc2000` refitted LIMINAL at 4.82M with 2,000 items per cluster and
at 9.65M with 2,356, the fewest that kept the clusters within the 4,096 the library then encoded without anchors (at
2,000 it would have had 4,823); groups stayed by N. Below 2M the default fit then had 2,000 per cluster, so its rows
served. `scale_size.png` drew this LIMINAL dashed, and `REPORT.md` added its rows and a table interpolated between psi
grid points (the grid's steps moved single cells by up to half). Interpolated, 0.48M to 9.65M: image queries at recall
0.95 went from 0.172 to 0.612 ms with fixed clusters against 0.893 ms by default (slope 0.42 against 0.55), and at
0.99 from 0.515 to 1.87 against 3.59 ms (0.43 against 0.65); text queries gained at 0.9 (0.77 against 0.95 ms) and
0.99 (8.35 against 13.8 ms) but not at 0.95 (1.85 against 1.79 ms). Exact k-NN and threshold queries did not change.
The suite now fits 2,000 per cluster at every size. At 9.65M that fit has 4,823 clusters and builds with the 1,024
default anchors, where the default fit (3,106 per cluster) has one anchor per cluster, so at that size the comparison
also differs in anchors; in the cluster-size study anchors made no difference beyond about 3%.

**B where a query's time goes (`profile_size.py`, `profile_size_report.py`).** At each index's psi for recall 0.95
(the suite's own pick), per query: what `explain_approx` reports (clusters priced and read, groups set up, rows
touched, rows past the deterministic levels, stored vectors read) and the library's own time-stamp-counter slots
(`profile_approx`, which the installed bindings already have; nothing rebuilt), grouped into phases. Results:
`results/scale-size/profile/REPORT.md` and one CSV per index. On the index path every row of a cluster read is scored
at the first level, so the rows touched are the clusters read times their size, and the time follows the rows touched.
From 0.48M to 9.65M by default, image queries read 3.4 times the clusters (8.4 to 28.9), each 4 times the size, so 14
times the rows (18k to 265k), and the per-row work grows from 38% to 56% of the query; text queries read about as many
clusters (47 to 50) and 4 times the rows. With fixed clusters at 9.65M, image queries read 39 clusters and 117k rows.
The centre scores, the order, group setup and per-cluster setup take 2 to 11% each. The profiler's own cost inflates
the profiled times (by up to 2 times on text queries), so the phase shares are approximate.

### Threshold queries with a fixed answer size (`scale-size-count`)

With a fixed share of the corpus the threshold is the same quantile at every N, so the answer, and its work, grows
linearly. `scale-size-count` asks LIMINAL (default fit, reopened index, the same protocol) for 1,000, 25,000, 50,000,
100,000 and 500,000 rows at every size: each query's threshold is the midpoint between its m-th and (m+1)-th
similarity, from `prep_scale.add_counts` (at the time a second streaming pass over the stored corpus with the prep's
own products, now the truth's two passes; written to `thresholds_counts.npy`; it reproduced `thresholds.npy` at the
shares to 2.4e-7). A count the corpus does
not exceed (500,000 at 0.48M) is not applicable and not run. The answers have the size asked for (the median over
queries exactly; single queries up to a tenth either way where exact-duplicate vectors tie at the threshold).
`results/scale-size-count/` holds `scale_size_count.png` and `REPORT.md`, with the fixed-share lines for comparison.
The slopes are 0.73 to 0.89 (text) and 0.74 to 0.76 (image), against 0.90 to 0.97 for fixed shares: the time still
grows nearly linearly, so most of a threshold query's work at these sizes does not depend on its answer. Twice a run
stage segfaulted in the library (`pyliminal.abi3.so` at 0x24abb8 and 0x24ac31, beside the earlier 0x24abf1 and
0x24c606) on the reopened index, at 0.48M and 4.82M; both ran clean when repeated, so `reopen` makes the fault rarer
but does not avoid it.

```bash
python3 -I bench/run.py scale-size-pc2000 --stages run --core 11 --build-cores 0-7 --systems liminal
python3 -I bench/plot_scale.py                                  # adds the dashed line to results/scale-size/
python3 -I bench/profile_size.py laion-p10-10m DIR/index results/scale-size/profile/laion-p10-10m-default.csv --core 11
python3 -I bench/profile_size_report.py                         # results/scale-size/profile/REPORT.md
python3 -I bench/run.py scale-size-count --stages prep          # thresholds_counts.npy for every size
python3 -I bench/run.py scale-size-count --stages run --types threshold --core 11 --build-cores 0-7
python3 -I bench/plot_scale.py bench/results/scale-size-count scale-size-count
```

## The scale evaluation's data (`scale-eval`, `scale-eval-a`, `scale-eval-1b`)

The datasets and truth for `scale-eval/PLAN.md`: LIMINAL against its competitors at 20M and 50M on three datasets,
and on Deep1B further at 100M, 200M and 1B. Only the prep is here so far; the systems the suites name are those
registered now.

| | LAION | Deep1B | MS MARCO v2.1 |
|---|---|---|---|
| source | LAION-400M's CLIP ViT-B/32 image embeddings, `deploy.laion.ai`, the first 100 parts | big-ann-benchmarks' `base.1B.fbin` (Yandex's storage), f32 | Cohere's `msmarco-v2.1-embed-english-v3` on Hugging Face, `passages_npy/`: 60 f16 files, 113,520,750 rows |
| dimensions | 512 | 96 | 1,024 |
| sizes | `laion-20m`, `laion-50m`: 20% and 50% of every part's rows (19,937,445 and 49,843,514) | `deep-20m`, `-50m`, `-100m`, `-200m`, `-1b`: prefixes | `msmarco-20m`, `-50m` (20,003,251 and 49,999,852): the same share of every file's blocks of 1,000 consecutive rows |
| what is read | all 100 parts whole (rows are drawn from every part) | the largest size's prefix, by range requests | the largest size's blocks, by range requests |
| queries (200) | 100 text embeddings of part 0, 100 image embeddings of part 100 | 200 of `query.public.10K.fbin` | 200 of the 1,677 TREC Deep Learning 2021-2023 queries (`queries_jsonl/`) |
| learn sample | 50,000 text and 50,000 image rows, none a query | none | none |
| published truth | none | top 100 at 10M, 100M and 1B (L2) | each query's top 1,000 over the whole corpus |

Every dataset's sizes are nested: the smaller is a subset of the larger (LAION's 20M of its 50M, as 10M of 40M
before; Deep1B's are prefixes; MS MARCO's take a prefix of the same per-file permutation of blocks). The phase-A
slices (`scale-eval-a`) are of the same sources: `deep-1m`, `-5m` and `-10m` (prefixes again), `msmarco-1m` and
`-5m` (inside `msmarco-20m`), and LAION's `laion-p10-1m` and `-5m`, the size suite's first 10 parts with its image
queries from part 10. `scale-eval-1b` is Deep1B at 1B with 1,000 queries.

MS MARCO is sampled in blocks, not rows, so that a size reads only its own rows: drawing rows would need every file
whole (232 GB) for any size, 1M included. Its consecutive rows are passages of one document, so a size holds runs of
whole documents rather than part of every document. Its f16 files hold Cohere's embeddings rounded to f16 (the parquet copy has them in f32, 264 GB with the texts;
not compared here); the prep normalises them in f32 and rounds them to f16 again.

**Visible sets**: `random-25`, `random-1`, `region-25` and `region-1`, made by `prep.visible_set` as for every other
dataset; the region sets' 300 k-means centres are fitted on 1,000,000 stored rows (the suites' `filter_spec`), then
every row is labelled in a pass over the stored corpus.

**Truth** (`scale_truth.py`): per query and per visible set, the top 100 ids, the k-NN boundaries at k = 10 and 100
and the thresholds answering 0.01% and 1% of the set, each a midpoint between neighbouring f32 similarities of the
f32 queries with the stored f16 vectors. A threshold at 1% of the set is far down the ranking (500,000 rows at 50M,
10 million at 1B), too deep for a running top list per query, so the truth takes two passes over the stored corpus
instead. The first puts every similarity into one of 65,536 equal bins over [-1.01, 1.01) and counts them per query
and visible set; counting from the top, the counts name the bin that holds each rank the truth needs. The second
pass computes the same products and keeps, per query and set, every row at or above the bin of rank 101 (the top
list) and, for each deeper rank, the similarities in that rank's bin and its neighbours, with a count of the rows
above them. The second pass counts for itself, so the two passes' products need not agree bit for bit; a rank that
falls outside what was kept stops the prep. The memory is the counts (105 MB per set at 200 queries) and a few bins'
rows per query; the time is two matrix products of the corpus with the queries, plus a bin index and a few
comparisons per similarity and visible set. The order holds min(100, n) ids, n the rows visible; prep.py's held n - 1 where the depth
it needed reached n, one short of the exact answer for k >= n, and now holds n too (every reader takes a prefix).

**Checks** (`check_scale_prep.py DATASET [--f64] [--gt] [--nested LARGER]`): `--f64` computes the f64 truth over the
same stored vectors as `prep.py` does (`prep.similarities`, `prep.truth_rows`; nq x N x 8 bytes of memory) and
requires every boundary and threshold of the streaming truth to lie within (d + 1) 2^-24 of it (the f32 rounding of
the query and of the sum), and every item in one top k but not the other within twice that of the f64 boundary.
`--gt` compares Deep1B's top 10 with big-ann-benchmarks' ground truth where it is published, and MS MARCO's top rows
with the published top 1,000 over the whole corpus (the rows of a size that are in a query's published top 1,000 must
be the size's own best rows, in order); there an item that differs is explained when its f16 similarity lies within
2^-10 of the boundary, twice the f16 rounding of one similarity. `--nested` checks that the size's rows are among a
larger size's, bit for bit. Every run also prints the queries' best similarities, to show whether a query has a copy
in the corpus.

```bash
export SUITE_DATA=...
python3 -I bench/run.py scale-eval-a --stages prep --datasets deep-1m,deep-5m,deep-10m    # one dataset at a time
python3 -I bench/check_scale_prep.py deep-5m --f64 --nested deep-10m
python3 -I bench/check_scale_prep.py deep-10m --gt
python3 -I bench/run.py scale-eval --stages prep --datasets msmarco-20m,msmarco-50m        # both sizes in one stream
```

Prep one dataset at a time, its sizes together (`--datasets` limits the stream to the sizes named, and one stream
writes them all): prepping a smaller size alone and a larger one later reads the smaller one's rows twice.

**Phase A (2026-11-29, this machine, cores 0-5).** All seven slices prepared and checked; every check passed.

| | rows | stream (download) | visible sets + truth | f64 check: largest gap to the f64 truth | items differing from the f64 top k | published truth |
|---|---|---|---|---|---|---|
| `deep-1m`, `-5m`, `-10m` | 1M, 5M, 10M | 6 min (3.8 GB at 9-10 MB/s) | 66 s, 104 s, 132 s | 2.9e-7 (allowance 5.8e-6) | 60, 56 of them exact ties (duplicate stored vectors); none beyond 2 x allowance | 10M: 1,996 of 2,000 top-10 items as published; 8 differ, all within the f16 rounding of the boundary |
| `msmarco-1m`, `-5m` | 1,000,000, 5,002,887 | 14 min (12 GB at 12-15 MB/s) | 101 s, 192 s | 1.8e-7 (allowance 6.1e-5) | 6, all exact ties | 1M: the 1,710 published top-1,000 items it holds are its own best rows, in order (none differ); 5M: 9,052, none differ; similarities within 1.3e-6 of the published cosines |
| `laion-p10-1m`, `-5m` | 964,673, 4,823,354 | 22 min (12 GB at about 9 MB/s) | 67 s, 114 s | 5.4e-7 (allowance 3.1e-5) | 124, all exact ties (duplicate images) | none published |

The truth's two passes took 72 s at 10M x 200 queries on Deep1B (36 ns a similarity, over five sets) and 63 s at 5M
on MS MARCO (63 ns: 1,024 dimensions); the region sets' k-means and labelling add 30 to 70 s each at 5M. Also checked:
the streaming truth on `laion-9.65m` (read only) against its f64 truth from prep.py, every one of its random and
region 1% and 25% sets (boundaries within 5.3e-7, 16 differing top-10 items, none beyond the allowance); the LAION
stream as refactored against `laion-p1-20k` and `-50k` as the earlier prep made them (corpus, queries, learn sample
and query ids bit-identical; boundaries and thresholds within 3e-7; 28 differing top-k items, all at the boundary);
every slice nested bit for bit in the next larger one. No query has a copy in its corpus: the best similarity is at
most 0.9998 on Deep1B, 0.83 on MS MARCO and 0.986 for LAION's images (part 10 against parts 0-9). Deep1B's rows are
unit length to f32 rounding (within 1.8e-7, also at six offsets up to row 999,990,000, sampled by range requests);
MS MARCO's to f16 rounding (9.1e-5); LAION's within 5.8e-4.

**Downloads expected for the large sizes**, at what this machine's link gave (9-15 MB/s whatever the number of
connections):

| | read | time |
|---|---|---|
| LAION 20M and 50M (one stream) | all 100 parts, 102 GB, plus text part 0 and image part 100 | about 3 h (110 s a part here) |
| Deep1B 20M / 50M / 100M / 200M | the largest prefix: 7.7 / 19.2 / 38.4 / 76.8 GB | 15 min / 35 min / 1.1 h / 2.2 h |
| Deep1B 1B | 384 GB | about 11 h |
| MS MARCO 20M / 50M | 41 / 102 GB (one stream for both: 102 GB) | 1 h / 2.4 h |

The corpora on disk: LAION 20.4 + 51.0 GB, Deep1B 3.8 / 9.6 / 19.2 / 38.4 GB (192 GB at 1B), MS MARCO 41 + 102 GB.
The truth at 50M should take 10 to 30 minutes a dataset from the rates above; at 1B with 1,000 queries the two
passes would take about 10 hours single-threaded outside the products.

**Owed before 1B** (in the plan, not done):

- the truth's passes split across processes (single-threaded outside the products, they would take about 10 hours);
- memory that grows with N in the visible sets: the permutation behind a random set and the k-means labels of every
  row (8 and 4 bytes a row, 8 and 4 GB at 1B);
- nested sizes each store their own full corpus (the 20M to 200M prefixes of Deep1B are 71 GB together, the 1B
  corpus 192 GB more).

## The filter ladders (`filter-ladder`, `filter-ladder-10m`)

How query time changes with the share of rows visible: every query type under random and region visible sets at 90,
80, 70, 60, 50, 40, 30, 25, 20, 10, 5, 1, 0.5 and 0.1%, plus unfiltered; exact k-NN at k = 10, threshold at 1% of the
visible set, approximate k-NN at k = 10 over the compare suite's grids; liminal at the library's defaults (fitted from
the corpus alone, no query sample); 3 repetitions. `plot_filter_ladder.py SUITE DATASET` draws the figures (time
against the share visible, one row per query kind, log and linear time axes) and writes `LADDER.md`; `report.py` writes
`REPORT.md` and `recall_qps_image.png` and `recall_qps_text.png`.

- `filter-ladder`: BioCLIP-2 (999,950 x 768), 50 image and 100 text-prompt queries; `results/filter-ladder/`.
- `filter-ladder-10m`: LAION at 9,646,707 x 512 (`laion-9.65m`: scale-size's corpus, f16 only, hard-linked by prep
  from `--from-prep` or `DATA/prep/laion-p10-10m`), the first 50 image queries (part 10, outside the corpus) and the
  first 50 text queries (part 0) of that prep's 2,000; `results/filter-ladder-10m/`. The region sets keep 300 centres,
  each about 0.33% of the rows as at 1M, with k-means fitted on a sample of 1,000,000 rows (10% of the corpus, as
  BioCLIP's 100,000 of 1M). The truth is f64 over the stored f16 vectors. Approximate recall counts a returned
  bit-identical duplicate of a missed truth item as found, as at scale (`duplicates` in the prep). Systems: liminal
  (served from its saved index reopened, as scale-size), faiss flat over a compacted copy of the visible rows only (no
  id selector; the whole index is built for the unfiltered cells alone, so the process holds one of the two), faiss
  Panorama, faiss HNSW (f32), faiss IVF-Panorama and ACORN-γ (M 32, γ 12, M_β 32: its driver reads the f16 corpus by
  blocks into storage reserved once, 23.5 GiB at its peak). Each system's process runs under a 42 GiB memory cap.
  `LADDER.md` sets the compacted copy's preparation per visible set beside liminal's query time: the copy is a separate
  index of only the visible rows, built in advance, and serves no other filter.

```bash
export SUITE_DATA=... ACORN_BENCH=.../acorn_bench     # acorn_bench built from this tree's native/acorn_bench.cpp
python3 -I bench/run.py filter-ladder-10m --stages prep --from-prep .../prep/laion-p10-10m
python3 -I bench/run.py filter-ladder-10m --stages run --systems liminal --core 7 --build-cores 0-5,8-11
python3 -I bench/run.py filter-ladder-10m --stages run --systems faiss-flat --step 2 --core 7 --build-cores 0-5,8-11
python3 -I bench/run.py filter-ladder-10m --stages check,report
python3 -I bench/plot_filter_ladder.py filter-ladder-10m laion-9.65m
```

Results: `results/filter-ladder-10m/` (2026-11-28, the Ryzen 9 5900X under WSL2, 47 GiB; timing on core 7 with its
sibling 6 idle, builds on 10 threads, cores 0-5 and 8-11; library and bindings at this branch's head). Every system ran
once, one at a time, 100 queries and 3 repetitions, except faiss flat over its compacted copies, timed on every second
query (25 image, 25 text: a scan, whose time hardly varies by query). Every exact answer is within the rounding
allowance. The whole run took about 10.6 hours: prep 11 minutes; liminal 64 (build 11); faiss Panorama 106; faiss
flat 55; faiss IVF-Panorama 97; faiss HNSW 59 (build 35); ACORN-γ 241 (build 174).

## Status

The quick suite's exact, threshold and filtered cells were run on a 4-core cloud VM (Xeon at 2.1 GHz with AVX-512,
15 GB, timing on core 3, builds on cores 0-2) on yahoo-minilm-384-normalized, laion-clip-512-normalized,
inaturalist-resnet-2048-cosine and glove-100-angular: `results/quick/REPORT.md`. Not run there:

- **ACORN** ran on yahoo only: its build took 1,247 s on 3 cores for 677k vectors of 384 dimensions, and the other
  datasets would each have taken an hour or more. Run it with `--keep-work` (a kept index is reused) on a larger
  machine.
- **bioclip2-768**: the source is implemented, but its text queries are BioCLIP-2 text-prompt embeddings that are not
  published; produce `text_q.npy` and `text_insample.npy` with the BioCLIP-2 text tower (as `research/text-queries/encode_text.py`
  does) and fetch the images with `bioclip/fetch.py`.
- **pgvector** (full suite only): the adapter was checked against brute force on a 20,000-row table (PostgreSQL 16,
  pgvector 0.6.0 from Ubuntu's packages), not run on a dataset.
- **The public suites** (`--stages public`): the overlay was checked (applied and restored on VIBE and ANN-Benchmarks
  checkouts), but the images for faiss and glass were not built here, and ANN-Benchmarks' Docker images were absent,
  so the unfiltered approximate k-NN was left for a machine with the images.
- **The cap axis**: its runs here (yahoo-minilm-384 and laion-clip-512, at 50%, 25% and 10%) were removed from the
  results. They measured this VM's host cache, not storage: the files the cgroup pushed out of the guest's cache came
  back from the host's memory in about 33 us per 4 KiB read, against 650-750 us for a file nobody had read (the 32 us
  that `../research/early-benchmarks/threshold-db/capped/diskbench.c` reported here was that cache). They are in the history at 10d3605. The
  mechanics were checked again once on laion-s200k (`scale-test --stages cap`) and not committed.
- **The scale suite** was tested end to end on its small sizes (`scale-test`: 200k, 500k and 1M from two LAION parts;
  `results/scale-test/REPORT.md`, which records the machine); `scale` itself (10M to 100M) is for a machine with the
  disk and memory above.
- **liminal in `results/quick` is on `crates/liminal/` at d999606** (the adaptive approximate order over psi, the library's
  default levels) on all four datasets, rerun alone (`--systems liminal`); the other systems' rows are from the earlier
  run, as their code did not change.

## The scripts this suite replaced

The suite replaced these scripts, which were removed after its first quick run; they are in the history at 3a384da:

- `bench/`: `run.sh` (the Rust-timed filtered runs: `crates/liminal-cli/src/ann.rs`, scored by `score.py`), `annlib.py`,
  `baselines.py`, `convert.py`, `filters.py`, `score.py`, `report.py`, `remeasure.sh`.
- `bench/threshold-db/`: `ann.py`, `check.py`, `dbrun.py`, `load.py`, `clickhouse.sh`, `summarise.py`, `plot.py`,
  `plot_filtered.py`, `table_filtered.py` (ClickHouse is replaced by pgvector).
- `bench/topk/`: `ann_topk.py`, `plot.py`.

What was left of `bench/threshold-db/` and `bench/topk/` is now in
[`research/early-benchmarks/`](../research/early-benchmarks/), as the historical record of those runs, except the files
the suite still uses: the BioCLIP-2 fetch and prep (`bioclip/fetch.py`, `bioclip/prep.py`) and ACORN's patch and driver
(`install/acorn.patch`, `native/acorn_bench.cpp`).

## Results

`results/<suite>/` keeps each suite's `REPORT.md`, its figures and the machine record. The raw rows (the CSV files the
reports were generated from, and the logs) are not kept in the repository; a run writes them again.
