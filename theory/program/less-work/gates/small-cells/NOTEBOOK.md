# Small-cells gate notebook

In order of doing. Times are wall-clock on the shared VM (UTC), every job on core 2 alone (`taskset -c 2`, one BLAS
thread), which other agents' jobs also used throughout, so throughput was a third to a half of a core. Everything
counted here is an **idealised reader** (whole cells, exact per-cell mean score and spread from every row, exact scores
inside a read cell, the same number of cells for every query), not the library's reader.

## 24 November 2026

**23:25. Read** `theory/README.md`, `00-notation.md`, the leaves-study input, the audit §2.4 (rows per cluster read),
proposal 04 Direction 2 (§2.0 to §2.4), gate A's notebook, tables and scripts, `gates/prep.py`. No
`proposals/08-small-cells-TESTS.md` yet. `gates/harness/READY` does not exist and there is no `harness/RESULTS.md`, so
measurement 2 uses a provisional cost model (stated in RESULTS.md).

**What the audit's 21 to 36 times is.** `00-headroom-audit.md` §2.4: the clairvoyant order over 64 cells a 2,000-row
cluster (about 31 rows; nested) needs 21 to 36 times fewer rows than the clairvoyant order over whole 2,000-row
clusters, at recall 0.9, 100 queries, from `hierarchy/theory.md` §4.1 (another instrument, other builds). So the
reproduction is: clairvoyant over nested 31-row cells against clairvoyant over the parent 2,000-row clusters, recall
0.9, same instrument as gate A.

**Definitions carried from gate A** (copied into `common.py`, not imported): `curves` (fixed count of cells for every
query, mean rows and mean recall after m cells), `at` (linear interpolation to a mean recall), clairvoyant key
N_c/n_c with ties by μ_c + 3σ_c, μ_c = q·m_c with m_c the cell's mean row, σ_c the exact sd of q·x over the cell,
ψ grid 0 to 6, k = 10 against `truth_q_<kind>.npz`.

**Plan of scripts.**

- `fit_flat.py`: flat k-means at K = N/size for sizes 31, 62, 125, 250, 500 (prep's own partitions at 1,000 and
  2,000). Departure from prep, stated: for K > 5,000 (sizes 31 and 62 on every dataset, 125 on glove and laion) the
  fitting sample is min(N, 20·K) rows instead of 200,000, and 8 iterations instead of 12. prep's 200,000-row sample
  would leave 5 to 9 sample rows a centre at 31-row cells.
- `fit_nested.py`: each 2,000-row cluster of prep's partition (seeds 0 to 2) split by the same k-means (12
  iterations, all its rows) into round(n_c/size) sub-cells, sizes 31 to 1,000.
- `accum.py`: one pass per (dataset, seed): μ, σ for every cell and test query, and each cell's mean vector.
- `analyse_m1.py`: measurement 1, with three nested routing policies (all sub-centres; lazy best-first opening of
  parents; the best P parents).
- `compose.py`: measurement 3.

**23:40.** Started `fit_flat.py yahoo` and `fit_nested.py yahoo` on core 2. At 23:50 changed the large-K sample rule
from 40·K to 20·K rows (the 40·K fit at 31-row cells would have taken about 50 min a seed on a third of a core);
only sizes 125 and below were affected and none had been fitted.

**00:05.** Harness constants on glove (`work/harness/test/glove_pc2000/compute-constants.txt`): a row read costs
0.022 to 0.031 µs, a cluster opened on the index path 8.1 µs, a cluster read directly 0.44 µs, a cluster's σ 0.58 µs.
The library has no constant for a centre score. A float32 matrix–vector product on core 2 (contended) took 0.014,
0.051 and 0.51 µs a centre at (K, n) = (38k, 100), (22k, 384), (32k, 512) out of cache and 0.007 to 0.028 µs in
cache; ordering (argpartition) 0.002 to 0.004 µs a centre. Basis of the provisional model of measurement 2.

**00:20.** Nested accumulation, yahoo seed 0, 532 s. Measurement 1 (nested part) yahoo seed 0, 904 s, first results
into RESULTS.md. The flat 2,000-row figures agree with gate A's seed 0 (13,271 rows at recall 0.9 against gate A's
seed mean 13,447).

**00:25.** Found `proposals/08-small-cells-TESTS.md` (tests S1 to S9) and `08-small-cells.md`. Extended `compose.py`
to compute S1 (variance ledger), S2 (composed keys with spreads (0), (ii), (iii) exact and rank 16, (iv), and the
exact-mean arm) and S5 (the lazy two-stage reader with composed keys) for the systems `add` G = G_lim (raw, white),
`rvq` and `tree` G = G_lim; wrote `extras.py` for S3 (leave-out keys) and S4 (a) noise injection and (b)(iii)
scalar-quantised offsets. S8 (nested corpus sizes) is not planned: it needs refitted partitions at three sizes.
First `compose.py` run failed on a leftover `del` (fixed, restarted).

**00:50.** Coordinator added measurement 6 (exact modes: cut and sorted range with parent, sub-cell and composed
reference points). Wrote `exact.py` (float64, no allowances, support table with the parents' centre directions as
anchors and exact per-cell extremes, also the range alone without a table); started on yahoo, all 1,000 queries.

**01:15.** Yahoo seed 0: `compose.py` at 500 rows (34 min), `exact.py` (34 min), `subq.py`, `variance.py`,
`extras.py` done. **S3 changes the reading of measurement 1**: with the answer rows left out of their own cell's
mean and spread, μ+ψσ over 31-row nested cells reads 2.9 (recall 0.9) and 3.8 (0.95) times the rows of the exact
keys; μ alone 1.3 times. A 31-row cell's exact spread is largely memory of the answer rows it holds (one high-scoring
row inflates a 31-row cell's σ along q). Wrote `leaveout.py` to redo the whole prize curve, flat and nested, with
leave-out keys, and started it on yahoo seed 0. Queues `qA` to `qD` (`queue.sh`) hold the rest: yahoo seeds 1 and 2,
glove, LAION (flat seed 0 only at sizes below 1,000: the 31-row fit costs about 2 h a seed there), composed systems
at 125 and 31 rows.

**01:15 to 01:18. Container restart**: every process died (yahoo flat fits of seed 2, flat accumulation, glove and
LAION chains, `leaveout.py`). Files survived; `check.py` tests every npz member. Survived and whole: yahoo seed 0
(everything), yahoo seed 1 nested accumulation and flat partitions, glove nested partitions (3 seeds) and seed-0
nested accumulation. Nothing of LAION. Coordinator's new priorities: S3 (leave-out) first, then measurement 3 with
S1, S2, then the prize curve on LAION and glove, then measurement 6, then the rest; the 8.1 µs opening cost is the
library cost model's intercept, not a measured opening (`gates/open-cost/RESULTS.md` §0), so the time model must not
rest on it: give counts. Core 2 is now ours alone. Restarted as one queue (`q1.txt`); the whitened codebook is kept
only at G = G_lim (it lost at every G at 500 rows).

**01:20 to 02:50.** Queue `q1`: check (no damaged file), `leaveout.py yahoo 0` (3 min on a free core), composed
systems at 125 rows on yahoo (15 min) and LAION (36 min), LAION seed-0 nested partitions, accumulation, leave-out and
measurement 1 (nested). Control run `COMPOSE_GS=K1` (one codebook a parent) on yahoo 125: 6,002 rows against free
cells' 4,850, so the composed construction is sound and the factor lost is the sharing. Results into RESULTS.md as
they came (S3, leave-out prize curve, measurement 3 at 500 and 125 rows). `compose.py` gained `COMPOSE_GS` (only the
named G, no rvq/tree/imi), used for seeds 1 and 2. Queue `q2` rewritten for the coordinator's priorities: seeds 1, 2
of S3 and of `add` G_lim at 125 and 31 rows (yahoo, LAION), LAION flat cells (seed 0), measurement 6 on LAION, glove,
then measurements 4, 5 and S4 on LAION. `analyse_m1.py` (the routing policies) is not rerun for seeds 1, 2:
`leaveout.py` gives both the exact-key and leave-out rows for every seed. Per-query accumulations are deleted once
used (`cleanup.sh`) to stay under 5 GB.

**03:32 to 04:55.** `compose.py yahoo 0 31` done (35 min). `compose.py laion 0 31` reached 9 GB resident (four
systems with per-cell spread accumulators at 32,000 cells and 2,000 queries), over the 3 GB rule; killed after 80
min, nothing written. Rerun per query kind with `COMPOSE_LIGHT=1` (spreads for `add` G_lim raw only). Seeds 1, 2 run
with `COMPOSE_NOSPREAD=1` (rows and ledger only).

**04:55 to 07:16.** `compose.py laion 0 31` per kind in light mode (resident anonymous memory 1.4 to 3.6 GB; the
earlier 5 to 9 GB readings were mostly the corpus's file-backed pages from the memory map, but the four-spread run
was genuinely too large). Yahoo seeds 1, 2: nested accumulation, leave-out, `add` G_lim at 125 and 31 rows (1 min
each without spreads). LAION flat cells seed 0: fits 47 min in all (31 rows: 31 min, 644,800-row sample, 8
iterations), accumulation 6 min, leave-out 12 min. Measurement 2 rewritten on leave-out rows and as counts first
(`model_m2.py` now reads `out/lo_all.csv`). `exact.py laion` started at 07:16.

**07:16 to 09:50.** `exact.py laion` (24 min), LAION nested seeds 1, 2 (fits 16 min, accumulation 8 min each,
leave-out, `add` G_lim at 125 and 31 rows), glove: leave-out on the nested cells (seed 0), flat fits seed 0 (31 rows:
about 40 min on a 763,560-row sample), accumulation, leave-out. All into RESULTS.md as they came, with the verdict
table and "what this means". Glove has no clairvoyant figures for the small cells (`analyse_m1.py` was not rerun
there). Remaining in the queue: `extras.py`, `subq.py`, `variance.py` on LAION seed 0.

**10:30.** `subq.py laion` stopped after two of its forty settings (about 3.5 min each at 2,000 queries and n = 512, so
over 2 h); measurement 4 stands on yahoo. `variance.py laion` run instead.
