# liminal-index

The LIMINAL library: an exact, filter-aware vector index (package `liminal-index`, imported as `liminal`). It is still
a research prototype, not yet a stable API. It encodes a set of vectors (first measured on the 1M BioCLIP-2 set,
n = 768) in the fast-scan code, answers threshold and k-NN queries exactly or approximately within each viewer's visible
set, checks results against brute force, and times them against flat scans. [`design/system.md`](../../design/system.md)
describes the index; the measurements are in [`bench/`](../../bench/) and
[`research/native-prototype/`](../../research/native-prototype/). The command-line tool that makes indexes and runs the
studies on them is [`crates/liminal-cli`](../liminal-cli/) (the `liminal` binary).

## Build

Stable Rust (1.99), release only, `-C target-cpu=native` (set in the workspace's `.cargo/config.toml`). The index runs on AVX2 (with FMA
and F16C) or AVX-512: `src/simd.rs` gives its 16-lane operations as two 256-bit registers when the target lacks AVX-512,
and `src/v2/kern.rs`, `src/v2/q.rs` and `src/kernel.rs` have AVX2 versions of the kernels that need byte permutes, VNNI
or horizontal sums. Set `CARGO_TARGET_DIR` to a directory outside the tree.

```bash
export CARGO_PROFILE_RELEASE_DEBUG=0
cargo build --release
python3 -I testdata/make_synth.py   # once: the test fixture's arrays (not committed; needs numpy and scipy)
cargo test --release      # includes the end-to-end test on testdata/synth4k
```

The end-to-end tests check properties that hold on any draw of the fixture, not values recorded on one. The arrays
are not committed, and another numpy or scipy can make `make_synth.py` write different ones:

- `the_exact_score_is_the_defined_score`: the library's exact score equals the score as `util::exact_dot` defines it,
  computed in the test from the fit's own files (`Xs.npy`, `perm.npy`) with the `half` crate. The brute-force answers
  the other tests compare against rest on this.
- `every_bound_the_index_stores_holds_the_defined_scores`: every row's key interval and its interval at every level hold
  its defined score, as do the intervals returned with the rows a threshold query takes in, and verify mode finds no
  bound violated.
- `the_exact_paths_answer_as_defined_and_account_for_their_work`: answers equal the definition's, and the counters
  account for every row (each cluster skipped, taken whole or opened; each row touched runs through the levels or is
  read in full; each row entering a level is decided there or enters the next).
- `approximate_knn_is_exact_among_the_clusters_it_probes`: knn2_fast is exact up to f32 over every cluster and never
  worse with more clusters probed.

The last two also hold the work totals (rows touched, rows read in full, clusters opened) to recorded values plus 25%.
Other draws of synth4k moved the totals by -20% to +3%. `LIMINAL_WORK=1` prints the totals, for recording new budgets
after a change that is meant to cost more.

These replaced three tests that compared hashes recorded on one copy of the fixture (`synth4k_reference_hashes`,
`knn2_fast_is_unchanged`, `the_exact_paths_are_unchanged`). The arrays regenerate identically with numpy 2.5.3 and
scipy 1.18.1, on AVX2 and AVX-512 alike. Even so, the hashes failed on a fresh checkout from 21 November 2026, because
three deliberate changes moved them and the machine that ran the tests had other arrays, which hid the moves:

- 30510af (store format 11) moved the store hashes.
- a99c883 (DA widened) moved 22 of the exact paths' 8,520 counter lines and no answer.
- b87f151 (k-NN's pooled moments) made `the_constants_change_the_answer_only_through_a_sigma_and_the_moments`
  unsatisfiable. It now compares the two runs' reads up to where their lambdas part.

What the property tests do not catch: a bound narrowed within the slack the data never reaches. On synth4k, the
deterministic levels' half-width cut by 10% passes every test; cut by half, it fails 12. A key bound narrowed by 2e-3
is caught only by the test that plants rows at the key's edge (`keys_clamped_past_da_are_allowed_for`). The hashes
did fail on such changes, but they failed the same way on deliberate fixes.

## Making an index

An index is a directory. `create` makes one from a file of vectors, the whole pipeline in one step: it partitions the
vectors into `DIR/partition` (`src/partition.rs`), fits the build parameters into `DIR` (`src/fit.rs`, with the
support table's anchors and the randomised levels' certificate), encodes every item and saves the index in
`DIR/encoded`. It then removes the partition (unless `--keep-partition`), so the index's `encoded/vectors.bin` is the
only copy of the vectors: a later `--rebuild` reads the rows from it and links it into the new index, and refuses only
options that would put the rows in another order (the norm sort). Nothing runs Python: the partition is `tools/partition.py`'s algorithm in Rust (spherical k-means as
faiss's, the same files), and the fit's certificate comes from a shipped table (`src/certs_table.json`) for the layouts
of common dimensions, else from the Rust port of `tools/certify.py` (`src/certify.rs`). The fit takes a partition
written by either.

```bash
V="$CARGO_TARGET_DIR/release/liminal"
$V --vectors VECTORS.npy --index DIR create [build flags]      # N x n0 floats; row i is entity i; DIR new or empty
$V --v2 --index DIR MODE...                                    # opens the saved index (never encodes) and runs MODE
$V --v2 --index DIR --rebuild [build flags] [MODE...]          # re-encodes the fit in DIR and saves it, then runs MODE
$V --vectors VECTORS.npy partition --out PART [--cells C] [--cross T] [--per-cluster by-n|M] [--seed S]
   [--sample-per-centre 200] [--cell-sample 1000] [--niter 20]   # the partition alone, as tools/partition.py's flags
```

`partition` runs alone, for experiments with coarse cells (`--cells C`: C cells, each with its own fine k-means;
`--cross T`: each row to its nearest centre among its cell's T nearest cells). `create` takes `--cells` and `--cross`
too (one cell by default), and `--query-weight W` (0 to 0.5, 0.5 by default) with `--query-sample`. The same seed and
input give the same files at any thread count; the manifest's moment and token make each run another partition.

In the library these are `v2::create(vectors, dir, &BuildOptions, log)`, `v2::open(dir, &OpenOptions, log)` and
`v2::rebuild(dir, &BuildOptions, log)`; `v2::build` encodes in memory and saves nothing (`--in-memory`).

The build flags are the fields of `v2::BuildOptions`. The partition and the fit, given to `create` only (a rebuild
re-encodes the fit as it is): `--per-cluster by-n|M` (items per cluster; default by-n, max(1000, isqrt(N))),
`--groups by-n|by-n-v1|by-k8|G` (default by-n: min(round(N / (0.5 n²)), round(N / 50,000)) groups, so about 0.5 n² and at
least about 50,000 items a group; by-n-v1, the earlier default: round(N / (0.5 n²))), `--basis dual|pca` (default dual), `--query-sample QUERIES.npy`,
`--cert-time SECONDS` (the time the fit may spend certifying a layout the table lacks; default 600; 0: no certificate,
the build then uses larger closed-form constants). The support table's anchors, to `create` or a rebuild (which builds with them and writes them
into the fit as it installs the index): `--anchors A` (a subset of about A centres, chosen by k-means of their
directions and snapped to the nearest centre; default every centre up to 4,096 clusters, else 1,024), `--text-anchors
PROMPTS.npy`, `--text-count C`. `--no-table` builds no support table and no anchors. The table pays in exact k-NN on
in-distribution queries (about a fifth of their time, through its range bound); timed, threshold and approximate
queries showed no gain beyond noise. So `--no-table` suits an index that will never serve exact k-NN: it saves the
table's 16 bytes per anchor and cluster, its build (about 12% of the encode at 1.93M) and the anchor search
(`research/anchors-from-centres/REPORT.md`). The encoding: `--dlv B,B,...|fit` (the deterministic levels; default 16,32, two levels; `fit`: the
fit's six, 4 / 8 / 12 / 16 / 24 / 32 B), `--rlv B,B,...`, `--profile P.npy`, `--cal-items N`, `--nguar N`, `--nusort`,
`--design-exact`, `--csg-plain`, `--clusters K` (the first K clusters only). `--seed S` seeds the partition, the fit
and the anchors: `create` uses it throughout, and a rebuild or a build in memory (`--in-memory`) when it makes anchors,
from an anchor flag (a rebuild only) or for a fit with no anchors.npy and more than 4,096 clusters.
`create` takes the build flags, `--vectors`, `--index` and `--hash`, nothing else. A build flag where nothing is
built is refused, as is any argument the binary does not know (there are no positional arguments).

`v2::OpenOptions` holds what an open may choose without changing what is stored: `--ddec LEVELS` (the deterministic
levels that decide threshold queries) and `--keep-index` (open although the fit's vectors file, perm.npy or partition
changed since the build).

The saved index records the build options it was built with, and its key covers the fit, the profile, those options,
the formats and a fingerprint of the library's sources (`src/v2/store.rs`, `build_key`; it does not depend on how the
directory's path is spelled). An open reads the fit's parameters and the index's per-cluster records, maps the codes,
keys and vectors, and encodes nothing; a missing index, or a stale one (the fit changed, or any library edit), is an
error that says to rebuild. One directory holds one index: to compare build options on one fit, hard-link the fit into
a second directory (`cp -al DIR DIR2`) and rebuild that one. Other `encoded*` directories there (an earlier version's
`encoded-KEY`, an interrupted rebuild's scratch directory) are logged with their sizes, never removed. A rebuild holds
`DIR/encoded.lock` (a second one waits), writes and syncs a scratch directory of its own and swaps it into place.

`tools/fit.py` also fits a file of vectors, from the data alone, into an index directory that `--rebuild` then encodes
(it keeps an f16 copy of the vectors in cluster order, `Xs.npy`):

```bash
python3 -I tools/fit.py VECTORS.npy INDEX [--metric angular] [--per-cluster M]   # N x n floats; row i is entity i
```

Both normalise (angular), zero-pad to a multiple of 32 dimensions, cluster (by default max(1000, isqrt(N)) items per
cluster; `--per-cluster M` for about M; 8-bit centres), group the clusters (by default min(round(N / (0.5 n²)),
round(N / 50,000)) groups, from one group to one per cluster (`tools/rules.py` `groups_for`), so 3 groups at 1M items of
768 dimensions and 20 at 128; `--groups by-n-v1`: the earlier round(N / (0.5 n²)); `--groups by-k8`: at most 64 groups,
20 n items and 8 clusters per group on average) with a basis per group
(by default the dual pair of the query and residual covariances; `--basis pca`: the residuals' PCA basis), and write the data-only `H25` profile (`profile.npy`), the level schedule and the randomised
blocks (`meta.json`). The fit's deterministic levels end at 4 / 8 / 12 / 16 / 24 / 32 B, and the build's default
replaces them with two, at 16 and 32 B (`BuildOptions::dlv`, `--dlv`); the randomised ones at 56, 96, 160 and
256 B, extended by steps of 1.6x for n above 768 and capped at 40% of the f16 vector and 8 bits per dimension; the four
randomised blocks split n at 1/8, 7/24 and 5/8 (multiples of 16). Every other build parameter (bit allocation,
certificate weights, whitening, block membership and rates, scalar grids) is derived from these in Rust when the index
is built (`src/derive.rs`, `src/v2/mod.rs`). `testdata/make_synth.py` fits the small index the tests use.

## Run

Queries come from `--queries` (npy, original dimension); `verify` also uses 200 corpus items as item queries.

```bash
B="$CARGO_TARGET_DIR/release/liminal --v2 --index INDEX --queries QUERIES.npy"   # results go to INDEX/results (--results)
$B verify levels setup e2e filter                 # correctness, ns per item per level, setup cost, end to end, filtered
$B bytesq                                         # bytes read per item only
$B dbcmp --thr THRESHOLDS.npy                     # threshold queries against flat scans (see run2::dbcmp)
$B dbtopk --order ORDER.npy                       # exact and approximate top-k (see run2::dbtopk)
$B --scale 10 --nq 20                             # 10M synthetic items in the int8 bases
$B --in-memory --clusters 40 verify               # quick development check
```

The runs open the saved index (`v2::open`) and stop with a message when there is none or it is stale: `--rebuild`
encodes it and saves it first (`v2::rebuild`), `--in-memory` encodes it without saving it (`v2::build`), and `--hash`
logs the hash of the codes, scalars, keys, row order and escapes (`Index2::code_hash`) and the hash of everything the
index holds, vectors included (`Index2::store_hash`, also logged by every rebuild and recorded in `index.json`). `e2e`'s
further variants (`--index-b DIR`, ...) open their own saved indexes.

The defaults are the measured configuration: integer deterministic levels, tables combined from the group's and the
centre's, and per-level repack thresholds (`--int`, `--gtab` and `--flags repack` restate them;
`--flags noint,nogtab,norepack` gives the float path). The binary refuses an argument it does not know.

`--plan auto|index|flat|scan` sets the planner, for threshold queries and exact k-NN alike (`src/v2/q.rs`, `plan2`).
Under `auto` it prices each path in microseconds and takes the cheapest: a scan of the visible set, or per cluster the
support table's verdict, its visible rows scored directly, or its cut followed by the index path or by its candidates'
stored vectors. When at least 64 clusters are left open, a sample of one in eight is cut first, so a query whose cut leaves most visible rows (out of
distribution, or under a visible set far from it) is priced as such. In memory the prices are the constants
`adaptive::measure` times on the index (cached in the index directory as `compute-constants.txt`, as the approximate
queries use them) where a caller passes them (`Plan::cost`; the bindings' default, `prices="measured"`, and the CLI), else the fixed
`adaptive::FIXED`. With the full vectors on file and read through io_uring (`--full-file`), the reads are priced
too, from disk constants timed once per machine and device and cached in the index directory
(`disk-constants.txt`; in the per-user cache, `~/.cache/liminal`, when the index directory cannot be written);
`--plan-file` gives those constants (`io_us`, `io_gbps` as name=value lines) instead. Full vectors are held in index row
order, so a scan reads memory in order. A rebuild takes about 100 s at 1M on 4 cores. Each run appends to
`../../research/native-prototype/results/run2.log`; tables go to `../../research/native-prototype/results/*.csv`.

## Layout

- `src/v2/mod.rs` — code fitting, plans, int8 bases, the encoder, the stored layout, per-session compaction.
- `src/v2/q.rs` — query setup, the breadth-first level loop, the planner, threshold queries, scans, exact and
  approximate k-NN, synthetic items.
- `src/v2/kern.rs` — tables, survivor re-packing, the shuffle kernel; `src/v2/tail.rs` — the certified constants;
  `src/v2/disk.rs` — full vectors on file under a memory cap; `src/v2/setup.rs` — the exact basis product.
- `src/v2/e2e.rs` — the end-to-end test.
- `src/certify.rs` — the randomised levels' certificate for a block layout (the method of `tools/certify.py`, which
  stays as the independent implementation) and the shipped table `src/certs_table.json` (`tools/certs_table.py` makes
  it, certifying every entry with both; `liminal certify-layout --ds D1,D2,.. --lnd LN_DELTA` certifies one layout).
- `src/index.rs` — the fitted parameters and the mapped vector file; `src/derive.rs` — the profile and rate design;
  `src/query.rs` — brute force over the stored vectors; `src/kernel.rs` — statistics and the f16 dot products;
  `src/util.rs` — .npy reader, exact similarity on f16 integers, reproducible Haar rotations; `src/simd.rs` — the AVX2
  forms of 16-lane operations.
- `../liminal-cli/src/run2.rs`, `../liminal-cli/src/ann.rs`, `../liminal-cli/src/scale.rs`, `../liminal-cli/src/main.rs` — the experiments and the command line.
- `src/partition.rs` — the partition `create` runs (and `liminal ... partition`): cells, spherical k-means, the files.
- `src/fit.rs`, `src/bucket.rs` — the fit of a partition, and the partition's cells read in the fit's row order.
- `tools/partition.py` — the partition with faiss, kept as the independent reference (the fit takes either);
  `tools/fit.py` — fits the build parameters to a file of vectors.
