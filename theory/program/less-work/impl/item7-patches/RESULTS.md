# Item 7 (small, sound, optional): results

Handover §7, on the branch with items 2 to 6 (base 9369f4a). Ported: `01-reuse-sorted-range`, `05-reciprocal-step`,
`04-candidate-buffer`. Not ported: `02-integer-step-bound` (changes approximate answers), `03-prefetch`. Evidence of
the study: `gates/open-cost/RESULTS.md` §3 and §4.3. Every number here: one build seed (reader changes keep the
partition), LAION 1M (K 999, G 8) and glove (K 1,089, G 24) at the default rules, built by this item's CLI;
1,000 test queries a kind; the timing protocol (TIME.lock, BUILD.lock exclusive, core 3, one thread).

## What was ported, kept and dropped

| patch | state of the base | what item 7 did | kept? |
|---|---|---|---|
| 01 reuse the sorted range | **already in the library for approximate k-NN** (`q::Cut2`, `KnnReader::cut`, set by both stops: today's `knn_with` and item 4's one-price stop) | ported its intent to the one reader that still found the range twice: the approximate threshold query's probe (`adaptive::Charges::choose` now returns the `Cut2` it priced, the read builds `Pre::Open` from it, `q::open_pre`) | **kept** (identical answers; 1.0 to 2.5% of a query in cycles) |
| 04 candidate buffer | **already in the library** (`KnnReader::cands`, kept between visits) | nothing to port; added the timing arm to measure it | **kept** (it was there; 0.2 to 0.7% of a k-NN query) |
| 05 reciprocal step | not in the library; `combine_lut` rewritten since the patch (two passes, the error terms four units at a time in f64 vectors) | ported: `kern::part_quant` multiplies by a broadcast 1/σ instead of two `vdivpd` per four units (the error bound's `mag`, the integer levels' `qsum`); serves `combine_lut`, `combine_lut_ext` and the cheap opening's `group_lut`; the test reference `combine_lut_unitwise` follows | **kept, without its switch** (identical answers; 0.7 to 2% of the table kernel, 0.01 to 0.03% of a query: below what the query-level cycles resolve, but a product for a quotient adds no code) |

**Switches.** One index cannot be opened by two builds (and each build times its own cost constants at first open),
so every before/after comparison ran on one build with a timing arm per patch restoring the reader before it:
bit 11 `CUT_AGAIN` (k-NN's visit and the threshold probe find the range again), bit 12 `CAND_ALLOC` (a candidate list
allocated each visit), bit 10 `RCP_OFF` (the divisions). `CUT_AGAIN` and `CAND_ALLOC` stay, documented in
`v2/opts.rs` as timing arms only (one test of a mask field per index-path read). `RCP_OFF` was removed after the
measurements: it needed a `div` parameter through three kernels and the reader, for a change that is a product in place
of a quotient. Bit 10 is free again (`lw.py` keeps the name for the measurement build). The measurement build is
commit 5018227 (pyliminal fingerprint 3ba9cf14c2e88131); the final code differs from it only by the removed switch
and bench.

**Instrumentation kept:** the k-NN visit's prelude (centre score, sorted range, candidate list) is ticked into
`P_CUT` when `PROF` is on (it was in no phase before), so 01 and 04 have a line of their own in `profile_approx`.

## Identity [measured]

Answers of each timing arm against the library, 1,000 queries a kind (`lw.py exact`: exact k-NN ids and exact
threshold row sets at t = the true rank-10 / rank-100 score; approximate k-NN ids at five ψ of today's stop and, with the
kind's stored calibration from 1,000 example queries, at five γ of the one-price stop; `ident_thr.py`: approximate
threshold row sets, ranks 10 and 100 at ψ 1, 2, 4.5 and 8):

| set | exact knn10 / thr10 / thr100 | approximate k-NN, today's stop (ψ) | approximate k-NN, one-price stop (γ) | approximate threshold |
|---|---|---|---|---|
| LAION 1M text | 1000 / 1000 / 1000 | 3, 4.5, 5.25, 6, 7.5: 1000 each | 2.5, 2.98, 3.35, 4.17, 5: 1000 each | 8 settings: 1000 each |
| LAION 1M image | 1000 / 1000 / 1000 | 3, 4, 4.5, 6, 7: 1000 each | 2, 2.61, 3.01, 3.96, 5: 1000 each | 8 settings: 1000 each |
| glove | 1000 / 1000 / 1000 | 3, 3.8, 4.2, 5, 6: 1000 each | 3, 3.92, 4.18, 4.71, 5.5: 1000 each | 8 settings: 1000 each |

The same for every arm: 01 alone, 04 alone, 05 alone and all three (per-arm rows in `out/tables.md`). **No query
differs anywhere, for any patch, 04 included.** The counts (`lw.py counts`, every ψ / γ of the grids) are equal too.
In the library's tests, `item7_timing_arms_keep_the_answers` checks the same on synth4k (both stops, approximate and
exact thresholds and k-NN, three visible sets, with and without `CHEAP_OPEN`), and `combine_lut_within_bound` that the
tables equal the reference bit for bit.

## Cost: each patch's own line, in cycles [measured]

`prof.py`: `Index.profile_approx` (PROF on) on the same queries, each arm in a rotated order, 5 passes; the arm
without the patch minus the library on the patch's line (01, 04: `P_CUT`, the read's prelude; 05: `P_TABLES`), as a
share of the library's whole query (median over passes; the range of the medians over the slots: today's ψ and the
calibration's γ at recall 0.9 / 0.95 / 0.99, the approximate threshold at ψ 4.5, ranks 10 and 100), and per index-path
read (05: per table unit). Positive: the patch saves.

| patch | set | reader | saving, % of a query | cycles a read (05: a unit) |
|---|---|---|---|---|
| 01 | LAION 1M text | today / stop / threshold | 1.06 to 1.26 / 0.82 to 0.97 / 0.95 to 1.13 | 1,100 to 1,250 / 1,140 to 1,240 / 1,900 to 2,270 |
| 01 | LAION 1M image | today / stop / threshold | 0.86 to 1.82 / 0.70 to 1.47 / 1.18 to 1.25 | 1,080 to 1,180 / 970 to 1,180 / 2,310 to 2,950 |
| 01 | glove | today / stop / threshold | 1.65 to 2.22 / 1.70 to 2.47 / 1.76 to 1.90 | 1,030 to 1,130 / 1,010 to 1,130 / 1,540 to 1,580 |
| 04 | LAION 1M text | today / stop | 0.45 to 0.54 / 0.33 to 0.38 | 460 to 490 / 370 to 540 |
| 04 | LAION 1M image | today / stop | 0.26 to 0.51 / 0.18 to 0.42 | 280 to 320 / 260 to 330 |
| 04 | glove | today / stop | 0.49 to 0.65 / 0.48 to 0.69 | 280 to 370 / 300 to 340 |
| 05 | LAION 1M text | today / stop / threshold | 0.00 to 0.03 / −0.10 to 0.05 / −0.45 to 0.12 | 0.0 to 0.4 / −2.1 to 1.1 / −2.0 to 0.8 |
| 05 | LAION 1M image | today / stop / threshold | −0.08 to −0.03 / −0.06 to 0.20 / −0.20 to 0.28 | −1.3 to −0.5 / −1.1 to 4.7 / −1.7 to 1.5 |
| 05 | glove | today / stop / threshold | −0.05 to 0.14 / −0.13 to 0.17 / 0.04 to 0.17 | −0.5 to 1.0 / −1.4 to 1.5 / 0.2 to 1.0 |
| all three | LAION 1M text | today / stop / threshold | 1.32 to 1.73 / 1.06 to 1.24 / 0.70 to 1.05 | |
| all three | LAION 1M image | today / stop / threshold | 1.36 to 2.35 / 0.82 to 1.67 / 0.80 to 1.58 | |
| all three | glove | today / stop / threshold | 2.04 to 2.94 / 2.20 to 3.07 / 1.60 to 2.26 | |

- **01** is the largest: about 1,000 to 1,250 cycles a k-NN index-path read (the centre score in f64 and the sorted
  range's binary searches), 0.7 to 2.5% of a query, more on glove, where a query is cheaper. The part item 7 added (the
  threshold probe) saves 1.0 to 1.9% of an approximate threshold query at ψ 4.5 (0.0 to 0.2% at ψ 2, which opens few
  clusters). The per-pass ranges exclude zero everywhere.
- **04**: 260 to 540 cycles a read (an allocation and a free), 0.2 to 0.7% of a k-NN query; 0 on thresholds (they
  have no such list).
- **05** at query level is within ±0.3% with ranges straddling zero: the tables are 1.5 to 6% of a query at these
  settings and the kernel has been rewritten since the study (22 to 27 cycles a unit here, against the study's 52 to
  93). Its own size is from an ignored kernel bench (pinned, 96 units, 20,000 calls a round, 21 rounds alternating;
  run on the measurement build, commit 5018227): **15.01 against 15.32 cycles a unit with a step per part (0.980), 18.30
  against 18.44 on the integer levels' common step (0.993)**: 0.14 to 0.3 cycles a unit, which is 0.01 to 0.03% of a
  query. Not worse, so kept; not measurable in a query.
- Same work in every arm on every slot (tables built, their units, index-path reads: equal sums in every pass).

## Wall time [measured]

`lw.py time`, today's stop, the library (all three patches) against the arm without them
(`+RCP_OFF,CUT_AGAIN,CAND_ALLOC`), interleaved, 5 passes kept, `--psis auto`, calibration tolerance 30%. Ratio
with / without item 7 (below 1: item 7 faster), robust means, the range of the per-pass ratios:

| set | recall 0.9 (ψ) | recall 0.95 (ψ) | recall 0.99 (ψ) | passes kept / discarded |
|---|---|---|---|---|
| LAION 1M text | 1.003 [0.995, 1.026] (4.47) | 0.998 [0.933, 1.031] (5.31) | 0.949 [0.899, 0.991] (7.48) | 5 / 1 |
| LAION 1M image | 0.980 [0.869, 1.032] (3.91) | 0.995 [0.878, 1.206] (4.58) | 0.941 [0.889, 1.019] (7.00) | 5 / 1 |
| glove | 0.953 [0.906, 0.978] (3.80) | 0.978 [0.925, 1.049] (4.17) | 1.025 [0.951, 1.098] (4.97) | 5 / 0 |

Nothing got slower: eight of nine ratios are at or below 1.003, the ninth (glove 0.99, 1.025) has a range from 0.95
to 1.10. The cycles predict 1 to 3% faster; the passes resolve about 5% on this machine (the calibration workload moved
16 to 37% between passes during these runs), so the wall time is consistent with the cycles and does not resolve them.
The counts of both arms are identical at every ψ.

## Exact modes [measured]

Only 05 reaches the exact modes (01 and 04 are in approximate readers' code). Answers: identical above (and 1,000 of
1,000 again in each timing run below). Time, the arm without 05 (`+RCP_OFF`) against the library, **alternated query by
query** (`abq.py`: per query the two arms back to back, the order flipped each query and repeat; 3 repeats; mean of
the per-query medians), pinned under the locks:

| set | knn10 | thr10 | thr100 |
|---|---|---|---|
| glove (1,000 queries) | 0.9996 (repeats 1.003, 1.000, 0.994) | 1.0031 (1.008, 1.003, 1.001) | 0.9994 (0.998, 1.004, 1.004) |
| LAION 1M text (500 queries) | 0.9989 (1.002, 1.002, 1.002) | 1.0002 (0.989, 0.999, 1.000) | 1.0004 (1.003, 0.987, 1.002) |

Within 0.4% everywhere: the exact modes' time is unchanged (the 2% bar). The slot-interleaved `lw.py exact` runs
(5 passes, 200 or 1,000 queries a slot; `item7_exact_time_*`, `item7_exact_time2_glove`) gave 0.95 to 1.05 with
per-pass ranges of ±6 to 22%: on glove thr10 0.954 [0.900, 0.985] and, rerun, 0.962 [0.857, 1.057] for the arm
without against the library, the others 0.98 to 1.01. The calibration workload moved 30 to 95% between those passes;
the query-by-query alternation above removes that drift and shows no effect.

## Checks

- `cargo test --release` (through heavy) on the final code: lib 145 passed, 0 failed (18 ignored), the other targets ok;
  on the measurement build too (145 passed).
- Python bindings: built with maturin on the final code (`wheels/item7-final`, fingerprint 630bab6512f40186) and
  import; the workspace (CLI included) builds.

## Files

- `NOTEBOOK.md`: what was run, in order, and the dead end (a four-arm wall-time run at 11 minutes a pass).
- Scripts: `calib7.py` (stored calibrations), `stage1.sh` (first open, calibrations, counts), `stage2.sh` (identity,
  cycles, time), `ident_thr.py`, `prof.py`, `pairs.py` (a time summary against another arm; not needed in the end),
  `tables.py` (this file's tables, `out/tables.md` in full), `abq.py` (exact modes alternated query by query).
- Outputs: `out/` (calibrations, threshold identity, tables); `/home/user/liminal-data/work/item7/` (logs, `prof/`),
  `/home/user/liminal-data/bench/timings/item7_*` (lw.py exact and time). The indexes were deleted.
