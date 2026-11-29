# Centre-order share of an unfiltered approximate k-NN query, LAION 9.65M

Measured 2026-11-29 on the Ryzen 9 5900X (AVX2, TSC 3,767 MHz), core 6 pinned with taskset, `RAYON_NUM_THREADS=1`
and `OMP_NUM_THREADS=1`, one single-thread rayon pool as the Python binding makes it. The index is
`vexact-data/suite/work/planner-p/laion-9.65m/index` (K = 3,107, n = 512), opened read-only with `v2::open` from a
build of 2285546d3, the commit that built it. That build has the same library fingerprint (ec605d66f5c7486c), so
the cached `compute-constants.txt` key matched and was read, not timed again. Nothing in the index directory changed:
all 50 files have the same size and mtime before and after. The index holds no one-price calibration, so every
query ran today's stop. The workload is the suite's 100 queries (50 image, 50 text), k = 10, unfiltered. One
untimed pass at every psi warmed the cache first. The published ladder was also warm: `runsys.py` times warm
repetitions, apart from one cold query per cell in the memory-cap runs only.

The harness is the `#[ignore]`d test `v2::e2e::centre_scan_profile`. It lives in `e2e.rs`, which the library
fingerprint leaves out, so the build key did not change. It times the live call (`Adaptive::knn`, the same call
the binding's `knn_approx` makes) and reads the library's own rdtsc phase counters. Then it times the calls the
live path makes before its first cluster read, one at a time, and three stand-alone kernels. To run it:

    CS_INDEX=<index> CS_PREP=<prep> CS_OUT=research/centre-scan-profile/queries.csv \
      cargo test --release -p liminal-index --lib centre_scan_profile -- --ignored --nocapture

Raw numbers: `queries.csv`, one row per query and psi, with the median of 3 repetitions;
`queries.micro.csv`, one row per query, with the kernels' median of 5 cold runs and the least of 7 hot runs.

## What the live path does (differs from the brief's premise)

- The live k-NN does not use `ix.qm` (f64 against f32 centres). It scores the centres with
  `Approx::centre_scores`, `kernel::gemv_i8`: the int8 centres times the f32 query, then a per-centre scale. These
  int8 centres match `mq8.npy` exactly, and the scales match `msc.npy` to 1.2e-7 relative. `ix.qm` survives only
  in the constant-timing code (`measure_once`, `measure_priced`).
- `sigma_of` is not computed for every cluster. Every live cluster is keyed `mu + lambda * rad_c * s`, a single
  scale per query from `stream_scale`. The keys go into the bucketed `TopStream`: one counting pass, with a bucket
  sorted only when the stream reaches it. A cluster gets its `sigma` only when it enters the 8-wide window. That
  makes 8 sigmas before the first read, and 30 (median) at psi 5.
- `anc_among` is lazy. It runs at the first cluster considered for the index path, after reading has started, and
  takes about 0.5 us.

## (1) and (2): the live query, in microseconds (median / p90 over the 100 queries)

The centre-order stage is (a) + (b) + (c) + (d), from the library's own counters on the same calls (`P_PLAN`,
`P_SPREAD`, `P_ORDER`, and `Q_STREAM` inside `P_ORDER`). The total comes from the counters-off runs (as the bench
runs) or from the counters-on runs, which the shares divide by.

| | psi 1.5 | psi 5 | psi 5.5 |
|---|---|---|---|
| recall@10, strict (published 0.417 / 0.925 / 0.958) | 0.416 | 0.927 | 0.957 |
| total, counters off | 232.6 / 317.9 | 1050.0 / 3311.4 | 1540.3 / 5899.5 |
| total, counters on | 202.9 / 259.6 | 1017.0 / 3555.7 | 1639.0 / 5862.1 |
| (a) q.m over all K (`centre_scores`, int8 x f32) | 84.0 / 89.6 | 85.8 / 104.1 | 89.1 / 106.6 |
| (b) sigmas (window only; count) | 4.1 / 4.4 (8) | 18.7 / 82.1 (30) | 31.8 / 132.3 (47.5) |
| (c) stream: build, bucket sorts, re-keys | 15.1 / 16.3 | 16.1 / 54.9 | 18.6 / 75.1 |
| (d) the rest of the order loop (window, stop, keys) | 2.0 / 2.7 | 7.4 / 26.4 | 11.8 / 45.2 |
| centre-order stage, (a)+(b)+(c)+(d) | 105.2 / 117.2 | 133.4 / 254.8 | 157.1 / 350.3 |
| share of the query: stage | 53% / 68% | 15% / 35% | 10% / 28% |
| share of the query: (a) alone | 42% / 54% | 9% / 27% | 5% / 21% |
| clusters read (median / p90) | 1 / 1 | 23 / 71 | 40.5 / 129 |

The shares are per-query ratios to the counters-on total. The p90 column is the 90th percentile of the ratio, so it
comes from the fast queries.

Before the first cluster read, the same calls timed one at a time with `Instant`:

| | psi 1.5 | psi 5 | psi 5.5 |
|---|---|---|---|
| prep2 + unit + dial | 1.6 | 1.6 | 1.8 |
| centre_scores | 83.4 | 85.0 | 86.9 |
| \|q\|^2 + stream_scale | 1.2 | 1.2 | 1.3 |
| live filter + `Stream::new` (counting spread) | 18.7 | 19.4 | 20.3 |
| first 8 pops | 0.3 | 0.4 | 0.4 |
| first 8 sigmas | 3.8 | 4.0 | 4.0 |
| everything before the first read | 109.2 (47% of total) | 112.1 (11%) | 115.8 (7%) |
| `anc_among` (lazy, after reads start) | 0.5 | 0.5 | 0.6 |

## (3) The centre-scoring kernels on their own (all K = 3,107, per query, microseconds)

"Cold" is the median of 5 runs, each kernel interleaved with the others and a full sigma pass. That pass evicts
the centres, which roughly matches a query following a query that read many rows. "Hot" is the least of 7 runs
back to back.

| kernel | cold median / p90 | hot median | max \|score - f64 q.m\| |
|---|---|---|---|
| f64 x f32 `ix.qm` (what the brief assumed) | 278.6 / 308.4 | 120.2 | (reference) |
| int8 x f32 `gemv_i8` (live today) | 90.8 / 95.4 | 82.6 | 5.3e-8 (max 1.5e-7) |
| int8 x int8, query quantised (throwaway AVX2 maddubs) | 74.3 / 81.5 | 32.2 | 2.5e-3 (max 4.1e-3) |
| sketch: 32 PCA directions + K x 32 int8 | 10.9 / 11.9 | 8.0 | 7.8e-2 (max 0.21) |
| for scale: `sigma` for every cluster | 1614 / 1696 | | |

- **int8 x f32 against f64.** Today's kernel agrees with the f64 product to rounding (1.5e-7 at most). Its scores
  differ from f64 only through the int8 centres, and those are the stored centres exactly.
- **int8 x int8.** Quantising the query adds an error of up to 4e-3, against a median spread of q.m over the
  clusters of 0.30. That is not "within rounding", and it would reorder near-tied clusters. Hot in cache, it takes
  32 us against 83 us for today's kernel. Cold, both kernels read 1.6 MB from DRAM at about 22 GB/s, which floors
  each at about 74 us. The AVX2 `gemv_i8` is bound by compute (82 us hot), so when the centres are cold, int8 x
  int8 saves little.
- **Sketch.** The top 32 directions hold 67% of the centres' variance. The per-query part takes 8 to 11 us: the
  query times the mean, a 32 x 512 projection, and K x 32 int8 products. Its error, 0.08 median and 0.21 max, is
  too large to order the clusters on its own. In the median query, 30 of the 32 best clusters by q.m fall in the
  sketch's top 128, so it would need a full-precision re-score of a few hundred candidates as a second stage.

## Reading

- At psi 1.5, the centre order accounts for about half of the query (53% median), and the int8 centre scan
  alone for 42%. Building the stream costs another 15 to 19 us, in second place.
- At psi 5 and 5.5, the reads dominate, and the order stage drops to 15% and 10% (median). Up to a third of a
  query goes to it at p90 (35% and 28%).
- A faster centre scan would cut 50 to 75 us from every query. At psi 1.5 that is a quarter to a third of the
  query. At the high-recall settings it is under a tenth.
