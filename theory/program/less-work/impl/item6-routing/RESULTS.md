# Item 6: a stored routing level over the cluster centres — results

**Status: DRAFT, step A only (the gate before building the level).** 26 November 2026.

## Step A. What share of an approximate k-NN query a routing level could remove

**Question** (`../../HANDOVER-implementation.md` §6; item 5 gave no gain, so the level must pay on the measured cost of
routing): what share of approximate k-NN time at recall 0.9 / 0.95 / 0.99 goes to scoring the centres and ordering the
clusters, and what is the most a stored level could save given the flat-vs-nested gate's measured cut in centres scored?

**Method** [measured]. The item-6 build (library fingerprint 405bf83ec1b005ba: the branch at e735d44 plus three
counters, no reader change) adds to `Stats::cyc2`: `Q_STREAM`, the cycles of the k-NN stream's heap over all clusters
(its build and every re-key's heapify, part of `P_ORDER`), `Q_NSTREAM` (keys heaped) and `Q_NCENTRES` (centres
scored). Indexes `item6-*` built by `lw.py build` with this build's CLI (seed 0, fit seed 1000, today's group rule),
each first opened by `lw.py counts` on the quiet machine. `scripts/prof6.py` (under TIME.lock and BUILD.lock, core
3, one thread): 1,000 test queries a kind, 3 passes, at the psi grid points bracketing each target recall; each query
run unprofiled (`knn_approx`, timed) then profiled (`profile_approx`); values interpolated to the recall linearly in
recall and geometrically in the value (`scripts/sumprof.py`; `out/stepA_profile.md`, raw `out/*.json`).

What grows with K in today's reader (`Adaptive::knn_by`): (a) the centre scores, an f32 × int8 gemv over all K centres
(`Approx::centre_scores`, `P_PLAN`), and (b) the stream, a binary heap over every cluster's key μ + λ·rad·s built per
query and heapified again at each re-key. The spreads σ_c(q) are computed only for clusters entering the 8-wide
window (≈ visited + 8), so they scale with the clusters read, not with K, and a level does not remove them; they are
shown for scale. "Share" is (centre scores + heap) over the unprofiled query time (mean over queries).

### A1. The share, per index and recall

| index (rows a cluster, K) | kind | recall | psi | query µs (unprofiled mean) | centre scores µs | heap µs | spreads µs (not K-bound) | centres / keys heaped / visited | **share** |
|---|---|---|---|---|---|---|---|---|---|
| LAION 1M (1,000, K 999) | image | 0.9 | 3.90 | 414 | 49.6 | 9.4 | 28.1 | 999 / 1,084 / 7.5 | **14.3%** |
| | | 0.95 | 4.57 | 583 | 48.9 | 9.8 | 41.5 | 999 / 1,115 / 15.6 | **10.1%** |
| | | 0.99 | 6.95 | 2,413 | 53.3 | 11.8 | 233 | 999 / 1,296 / 108 | 2.7% |
| | text | 0.9 | 4.49 | 1,143 | 53.1 | 14.4 | 72.9 | 999 / 1,522 / 26.6 | 5.9% |
| | | 0.95 | 5.30 | 2,385 | 55.5 | 17.3 | 157 | 999 / 1,812 / 63.3 | 3.1% |
| | | 0.99 | 7.42 | 14,063 | 113 | 23.6 | 907 | 999 / 2,435 / 355 | 1.0% |
| LAION 1M (2,000, K 500) | image | 0.9 | 4.05 | 498 | 28.6 | 5.7 | 26.1 | 500 / 500 / 6.1 | 6.9% |
| | | 0.95 | 4.80 | 748 | 30.1 | 5.6 | 42.8 | 500 / 500 / 13.2 | 4.8% |
| | | 0.99 | 7.24 | 3,018 | 35.8 | 6.5 | 228 | 500 / 500 / 86.3 | 1.4% |
| | text | 0.9 | 4.33 | 1,446 | 30.2 | 6.1 | 81.0 | 500 / 500 / 25.9 | 2.5% |
| | | 0.95 | 4.87 | 2,389 | 31.1 | 5.8 | 144 | 500 / 500 / 52.4 | 1.5% |
| | | 0.99 | 5.98 | 7,124 | 52.8 | 6.4 | 430 | 500 / 500 / 155 | 0.8% |
| LAION 1M (500, K 1,999) | image | 0.9 | 3.65 | 469 | 80.3 | 23.4 | 38.2 | 1,999 / 2,634 / 9.1 | **22.1%** |
| | | 0.95 | 4.29 | 636 | 77.5 | 23.9 | 61.5 | 1,999 / 2,893 / 19.0 | **15.9%** |
| | | 0.99 | 6.53 | 2,793 | 97.7 | 34.8 | 382 | 1,999 / 4,099 / 147 | 4.7% |
| | text | 0.9 | 4.46 | 1,253 | 106 | 41.9 | 104 | 1,999 / 4,308 / 35.6 | **11.8%** |
| | | 0.95 | 5.11 | 2,380 | 119 | 44.0 | 220 | 1,999 / 5,079 / 79.4 | 6.8% |
| | | 0.99 | 6.73 | 11,843 | 235 | 62.3 | 1,216 | 1,999 / 7,119 / 436 | 2.5% |
| glove 1.18M (1,087, K 1,089, d 100 padded 128) | item | 0.9 | 3.81 | 781 | 11.8 | 16.4 | 22.2 | 1,089 / 1,914 / 30.1 | 3.6% |
| | | 0.95 | 4.17 | 1,542 | 12.9 | 20.3 | 49.0 | 1,089 / 2,519 / 69.0 | 2.2% |
| | | 0.99 | 4.96 | 5,696 | 20.2 | 30.1 | 211 | 1,089 / 3,951 / 284 | 0.9% |

Readings:

- **The centre scores cost 40 to 60 ns a centre at d = 512** (50 µs for 999, 30 µs for 500, 78–80 µs for 1,999), and
  more when the query's own reads have evicted them (text: 105–125 µs for 999 at 0.99; 106–119 µs for 1,999 at 0.9–0.95, 235 µs at 0.99): the int8 gemv streams 512 B a
  centre and behaves as memory-bound on this VM (the cost per centre does not fall with K, and rises with the rows
  read between two queries). glove's (d = 128) are 11–20 µs for 1,089.
- **The heap is the smaller part on LAION** (6–35 µs; 8–12 ns a key heaped, keys heaped = K plus the re-keys' heapifies)
  **and the larger on glove** (16–30 µs against 12–20; glove re-keys 0.7 to 3 times a query).
- **The share falls steeply with recall**: the routing cost is fixed per query while the reads grow. It matters only
  for image queries at 0.9–0.95 (10–14% at 1,000 rows, 16–22% at 500, 5–7% at 2,000); text is 3–6% at 1,000 rows
  and 0.9–0.95; glove ≤ 3.6%; at 0.99 everything is ≤ 5%. At 500 rows text reaches 12% / 7% (its centres are evicted by
  its larger reads: 53–59 ns a centre).
- The profiler's own cost is small at 0.9–0.95: profiled time is 0.93–1.12 times the unprofiled there (1.16–1.24 at
  0.99); the shares by either differ by at most 1.7 points (`out/stepA_profile.md`).

### A2. The most a level could save at 1M [model on measured shares and the gate's measured counts]

Gate reduction r = centres scored without the level / with it, and rows read with / without, from
`gates/flat-vs-nested/out/level_effect.csv` (three-seed means of the setting the gate's bill chose; idealised reader).
"Most saved" = share × (1 − 1/r), i.e. the level's own group scoring included in r and the heap assumed to shrink
like the centres; "less the rows' cost" also charges the extra rows at the rest of the query (1 − share) times the
rows' rise. Neither includes any per-group overhead of a real implementation.

| index | kind | recall | share | r | rows more | most saved | less the rows' cost |
|---|---|---|---|---|---|---|---|
| LAION 1,000 | image | 0.9 / 0.95 / 0.99 | 14.3 / 10.1 / 2.7% | 3.02 / 2.11 / 1.74 | +2.4 / +0.6 / +0.6% | 9.5 / 5.3 / 1.1% | 7.5 / 4.8 / 0.6% |
| | text | | 5.9 / 3.1 / 1.0% | 2.29 / 1.90 / 1.18 | +1.5 / +0.8 / −0.4% | 3.3 / 1.4 / 0.2% | 1.9 / 0.7 / 0.5% |
| LAION 2,000 | image | | 6.9 / 4.8 / 1.4% | 2.14 / 1.75 / 1.18 | +0.8 / +0.3 / −0.5% | 3.7 / 2.1 / 0.2% | 3.0 / 1.8 / 0.7% |
| | text | | 2.5 / 1.5 / 0.8% | 1.86 / 1.33 / 1.19 | +0.8 / +0.2 / −0.4% | 1.2 / 0.4 / 0.1% | 0.4 / 0.2 / 0.5% |
| LAION 500 | image | | 22.1 / 15.9 / 4.7% | 5.80 / 3.61 / 1.93 | +7.0 / +2.9 / +1.7% | 18.3 / 11.5 / 2.3% | 12.9 / 9.1 / 0.6% |
| | text | | 11.8 / 6.8 / 2.5% | 3.31 / 2.58 / 1.31 | +1.9 / +2.3 / −0.2% | 8.2 / 4.2 / 0.6% | 6.6 / 2.0 / 0.8% |
| glove 1,087 | item | | 3.6 / 2.2 / 0.9% | 1.78 / 1.26 / 1.00 | +1.2 / +0.2 / −0.1% | 1.6 / 0.4 / 0.0% | 0.4 / 0.2 / 0.1% |

**Does the level move the cluster-size optimum at 1M?** Measured today, 500 rows is 1.13 (image 0.9: 469 / 414 µs)
and 1.09 (0.95: 636 / 583) times 1,000 rows; on text 1.10 (0.9: 1,253 / 1,143), 1.00 (0.95: 2,380 / 2,385) and 0.84 (0.99) [one seed each; seed spread in time is 8–15%]. With the level's best case at both sizes, 500 rows
becomes 469 × 0.871 = 409 against 414 × 0.925 = 383 µs (image 0.9) and 636 × 0.909 = 578 against 583 × 0.952 = 555
(0.95): 1.07 and 1.04 times 1,000 rows; text 1,253 × 0.934 = 1,170 against 1,143 × 0.981 = 1,121 (0.9, 1.04) and 2,380 × 0.980 = 2,332 against 2,385 × 0.993 = 2,368 (0.95, 0.98), inside seed noise. **So at 1M the level, even at its gate-measured best, does not make 500 rows
win; 1,000 stays the optimum, as the handover's bill predicted without item 5.** At 1,000 rows it is worth at most
5–8% on image queries at 0.9–0.95 and 1–2% on text; on glove and at 0.99 nothing.

### A3. How it scales to LAION 4.82M (K = 2,196, d = 512) [model]

The routing cost grows with K at fixed d while the reads grow more slowly than N, so the share rises with N.
Two estimates of the 4.82M share (cluster size ≈ 2,200 rows, as the max(1,000, √N) rule gives):

- *This VM*: routing at K ≈ 2,000 measured on the 500-row index (101–104 µs at 0.9–0.95, centres plus heap),
  × 2,196/1,999 ≈ 112 µs; the query time taken as the scale-size suite's LIMINAL "~2,000 per cluster" at 4.82M
  (`bench/suite/results/scale-size/REPORT.md` at 60bc91e, medians interpolated to the recall: image 0.258 / 0.356 ms,
  text 0.571 / 1.13 ms at 0.9 / 0.95) times this VM's slowdown against that machine measured at 0.965M, 2,000 rows
  (2.8–2.9 image, 3.0–3.4 text): shares **image 15% / 11%, text 6% / 3%** at 0.9 / 0.95.
- *The suite's machine*: its own measured 28 ns a centre (9.65M profile, K 4,095) gives ≈ 62 µs for 2,196 centres plus
  ≈ 10 µs of heap: shares **image 27% / 20%, text 12% / 6%**.

With the gate's r at K ≈ 2,000 (the 500-row column: image 5.8 / 3.6), the level's most is **image 12–23% at 0.9 and
8–14% at 0.95; text 4–10% at 0.9 and 2–4% at 0.95**, less 1–5% for the extra rows. At 9.65M (K ≈ 3,100 by the rule)
the share and r both grow again. These are models on one machine's routing cost and another's query times; the
scale-size suite's own 9.65M profile (K 4,095, ~2,000 rows) measured the centre scores alone at 11% (image) and 4%
(text) of a profiled query at 0.95, which sits inside these ranges.

### A4. Cheaper levers on the same cost (not item 6, noted for the orchestrator)

- **The heap** (8–12 ns a key, 20–35% of the routing cost on LAION, more than half on glove) can be cut without a
  level: the stream needs only its top few hundred keys, so a partial selection (`select_nth_unstable` of the top M,
  refilled lazily) or a bucketed order would replace the K-key heapify at each re-key. Identical order, no index change.
- **The centre scores** stream K × 512 B. A smaller stored centre code read first (e.g. 4-bit, or a 128-dimension
  projection) halves to quarters the bytes; a VNNI kernel helps only if the gemv is compute-bound, which the
  eviction effect above argues against on this VM.

## Proposal (step A's verdict)

- **At 1M the level is a small lever and does not move the optimum.** At 1,000 rows its gate-measured best is 5–8% of
  an image query at 0.9–0.95 and 1–2% of a text query (glove and 0.99: nothing), i.e. at the edge of what 5
  interleaved passes resolve (≈ 5%). At 500 rows it would recover 9–13% (image) and 2–7% (text), not enough to make
  500 rows beat 1,000 (1.04–1.07 on image, a tie on text within seed noise). The handover's expectation without item
  5 holds: the optimum stays at about 1,000 rows.
- **Its value is at large N**: at the rule's K ≈ 2,200 (LAION 4.82M) the routing cost is 11–28% of an image query
  and 3–13% of a text query at 0.9–0.95, and the level's best is 8–23% (image) and 2–10% (text).
- **Recommendation: build it, scoped to the large-K case, behind `opts::ROUTING_LEVEL`**, judged on the 1M 500-row
  index (K 1,999, the 4.82M K at a quarter of the disk) and the 1M 1,000-row index, LAION text and image, with
  glove and yahoo as the "no harm" checks; the cluster-size re-measure at 1M then mostly confirms 1,000 rows. If the
  orchestrator prefers not to spend the build: **stop, and take the heap part alone** (§A4: a partial selection in
  place of the K-key heap, identical order, 20–35% of the routing cost on LAION and more than half on glove, no index
  change), which is a smaller, safer change than the level.
- Caveat for the build: the gate's r comes from an idealised reader opening a fixed number of groups; the library's
  stream reader must expand groups lazily (a group's key an upper estimate of its members' stream keys) to keep its
  order and stop, and its r may be lower than the gate's.
