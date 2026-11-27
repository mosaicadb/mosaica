# Item 6: a stored routing level over the cluster centres — results

26–27 November 2026. **Verdict: no routing level, sound or heuristic** (the orchestrator's decision on the gate below).
What was built: the k-NN stream by bucketed selection (`adaptive::TopStream`, step 1, the default), which gives
exactly the old heap's order, and routing counters (`Q_STREAM`, `Q_NSTREAM`, `Q_NCENTRES`, `Q_SIGMA`). The
cluster-size re-measure is **open**: item 4's one-price stop may move the size optimum; deferred by the owner after item 4 landed.

In short [measured unless marked]:

- **Routing's share** (centre scores plus the stream or selection over all K, over the unprofiled query) at recall
  0.95: LAION 1M at 1,000 rows 10% (image) / 3% (text); at 500 rows 16% / 7%; glove 2%. **At 4.82M (K 2,196):
  12.5% / 5.1% with today's stop, 15.3% / 4.5% with the one-price stop** (§B).
- **A sound level scores more centres than no level** (§C). A bound on a group's members' centre scores that never
  skips a cluster the order or the stop would reach expands 126–130 of 137 groups at 4.82M: 2,300 centres scored
  against 2,196. Group offsets (radius 0.44) are large against the spread of centre scores over clusters (sd 0.08
  image, 0.02 text).
- **A heuristic level** (a group key that may skip) buys at most 6–8% of an image query at 0.95 at 4.82M and under
  0.5% of a text query, while leaving a needed cluster unexpanded in 2–3% of queries (ψ_g = 4). With the
  flat-vs-nested gate's cut, which skips more, 9–11% / 3% (§D). Text is under 5% in every version.
- **Step 1** (§E): the bucketed stream is exact: identical order, counts and answers. Its own cycles are
  0.45–0.89 of the heap's at K ≈ 1,000 and about even at K ≈ 2,000. The time ratios over the heap are
  0.94–1.16, none resolved: 5 passes kept everywhere, per-pass ranges ±5–15%. It is not a measurable
  speed-up: the whole stream is 1–5% of a query.

## A. Step A at 1M: what share of an approximate k-NN query a routing level could remove

**Question** (`../../HANDOVER-implementation.md` §6; item 5 gave no gain, so the level must pay on the measured cost of
routing): what share of approximate k-NN time at recall 0.9 / 0.95 / 0.99 goes to scoring the centres and ordering the
clusters, and what is the most a stored level could save given the flat-vs-nested gate's measured cut in centres scored?

**Method** [measured]. The first item-6 build (library fingerprint 405bf83ec1b005ba: the branch at e735d44 plus three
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

### A5. Step A's first proposal (superseded)

Step A proposed building the level scoped to large K, judged at K ≈ 2,000 (1M at 500 rows). The orchestrator asked
first for the real share at 4.82M under both stops, and for a level whose unexpanded groups are bounded, so that no
cluster the stop would read is silently skipped. §B–§D answer that; the level was dropped.

## B. The gate: the routing share measured at LAION 4.82M

`item6-laion5m_g37_s0`: a copy of `laion5m_g37_s0` (K 2,196, G 37, the 4.82M rule's partition). Its fit files were
copied, Xs.npy regenerated exactly from the original's stored vectors (`laion10m/b10.py xs`), the copy encoded with
the item-6 build (fingerprint dca43d0493fc4a19), its vectors.bin found byte-identical (`cmp`) and replaced by a hard
link to the original's. The original was not modified; the copy was deleted after the measurement. Cost constants
timed at the copy's own first open (`lw.py counts`). Same protocol as §A (`prof6.py`: 1,000 test queries a kind, 3
passes, core 3, both locks). Today's stop swept over ψ; the one-price stop (`ONE_PRICE_STOP`, default settings: m 16,
κ 16, f 1.15, level width coupled to γ) over γ from 1.5 to 7 by 0.25. "K-bound" = the centre scores plus, under
today's stop, the stream (`TopStream`'s first version: build, refills, re-keys), under the one-price stop the
selection of its 16 over all K and the screen's comparisons; σ's are counted apart. Outputs
`out/stepA_profile_5m.md`, `out/item6-laion5m_g37_s0__m*.json`.

| stop | kind | recall | dial | query µs (unprofiled mean) | centre scores µs | stream, or selection + screen µs | σ µs | σ's | visited | **K-bound share** |
|---|---|---|---|---|---|---|---|---|---|---|
| today's | image | 0.9 / 0.95 / 0.99 | ψ 4.20 / 4.86 / 6.52 | 820 / 1,174 / 3,550 | 114 / 119 / 149 | 22 / 28 / 74 | 41 / 68 / 248 | 17 / 27 / 96 | 9.6 / 20.1 / 88.1 | **16.5 / 12.5 / 6.3%** |
| | text | | ψ 4.86 / 5.70 / 7.16 | 2,501 / 5,417 / 23,149 | 131 / 167 / 293 | 57 / 107 / 281 | 111 / 252 / 1,132 | 42 / 96 / 414 | 34.9 / 89.3 / 411 | **7.5 / 5.1 / 2.5%** |
| one-price | image | | γ 2.99 / 3.40 / 4.18 | 735 / 1,057 / 2,438 | 115 / 119 / 127 | 39 / 42 / 50 | 43 / 72 / 251 | 19 / 31 / 112 | 6.5 / 13.3 / 47.2 | **20.9 / 15.3 / 7.2%** |
| | text | | γ 3.37 / 3.74 / 4.47 | 2,361 / 4,725 / 16,748 | 121 / 155 / 279 | 47 / 58 / 98 | 204 / 495 / 1,715 | 94 / 226 / 763 | 25.8 / 57.0 / 203 | **7.1 / 4.5 / 2.3%** |

- The centre scores cost 114–167 µs for 2,196 centres (52–76 ns a centre), up to 293 µs when a text query's reads
  evict them. §A3's model (11–20% image, 3–6% text at 0.95) was right for image and high for text (its text query
  times were too low).
- Under the one-price stop the K-bound share is larger on image (its queries are faster) and about the same on text.
  Its σ's (the 16 for τ̂ plus what the screen admits, 1.4–3.8 times the clusters read) are another 7–10% of a query;
  they are for clusters the screen admits, which a level would not remove.
- The stream's own cost at 4.82M text (57–281 µs with 0.8–2.8 re-keys a query) is what led to §E's refill rework.

## C. Why a sound level scores more centres (bound replay)

`scripts/bound_replay.py` [measured, offline, on the index's own int8 centres; `out/bound_*.json`]. The level as
planned: spherical k-means of the K centres into K/16 groups (12 iterations), group centre g_j = the mean of its
members. Unit test queries. As the clusters a query needs, the top V + 8 by centre score (V = clusters visited at the
recall, 8 the window): a stand-in for the stream's order and the stop. A group must be expanded when its key is at
least the least needed score θ; a bound never misses (asserted). Centres scored = groups + members of expanded groups;
r = K / centres scored; "miss" = share of queries with a needed cluster left in an unexpanded group.

| centres (K, groups) | kind, recall (V) | Cauchy-Schwarz q·g_j + \|q\|·R_j | shared 32-direction basis + residual | heuristic ψ_g = 4 | ψ_g = 3 | ψ_g = 2 |
|---|---|---|---|---|---|---|
| 4.82M (2,196, 137) | image 0.9 (9.7) | 2,302 scored, r 0.95 | 2,307, r 0.95 | r 2.28, miss 2.6% | r 4.07, 22% | r 8.1, 80% |
| | image 0.95 (20.3) | 2,308, r 0.95 | 2,311, r 0.95 | r 1.95, 2.4% | r 3.30, 22% | r 6.6, 83% |
| | text 0.9 (35.3) | 2,326, r 0.94 | 2,326, r 0.94 | r 1.34, 6.5% | r 2.15, 49% | r 4.8, 99% |
| | text 0.95 (90.6) | 2,326, r 0.94 | 2,326, r 0.94 | r 1.09, 2.6% | r 1.43, 36% | r 2.6, 95% |
| 1M at 500 rows (1,999, 125) | image 0.95 (19.0) | 2,107, r 0.95 | 2,114, r 0.95 | r 1.94, 3.5% | r 3.12, 23% | r 6.0, 75% |
| | text 0.95 (79.4) | 2,117, r 0.94 | 2,117, r 0.94 | r 1.11, 2.8% | r 1.49, 34% | r 2.8, 96% |

The basis bound with 16 or 64 directions gives the same as with 32 (within 0.1%). The heuristic key is
q·g_j + ψ_g·s_j(q), s_j(q) an estimate of the spread of the members' scores from the same basis.

Why: a bound on a group's best member is its centre's score plus what the members' offsets can add along q, and the
offsets are large. Their largest norm R_j is 0.44 on average, while the centre scores of all clusters for one query
spread with a standard deviation of only 0.08 (image) or 0.024 (text). A bound that holds for any offset direction
(Cauchy-Schwarz), or for the offsets' leading 16–64 shared directions plus the norm of the rest, lifts nearly every
group above θ: 126–130 of 137 groups are expanded at 4.82M, and the level's own group scores push the total above K.
Offsets in 512 dimensions do not concentrate in a few shared directions, so no shared basis helps. The flat-vs-nested
gate's reader opened a fixed number of groups by a heuristic key and paid in rows (+2–3% at 0.95), i.e. §D's kind of
level, not a bounded one.

## D. What a heuristic level would buy and miss [model on measured shares and replayed counts]

Best case at 4.82M, recall 0.95: share × (1 − 1/r). The level's own costs and the price of its misses are not
charged.

| level | image, today's stop | image, one-price stop | text, today's | text, one-price |
|---|---|---|---|---|
| sound (any bound in §C) | ≤ 0 (r 0.95) | ≤ 0 | ≤ 0 (r 0.94) | ≤ 0 |
| heuristic ψ_g = 4 (misses in 2–3% of queries) | 6.1% | 7.5% | 0.4% | 0.4% |
| heuristic ψ_g = 3 (misses in 22–36%) | 8.7% | 10.7% | 1.5% | 1.4% |
| the flat-vs-nested gate's cut (r 3.6 image, 2.6 text; +2–3% rows) | 9.1% | 11.0% | 3.1% | 2.7% |

- The misses have to be paid back with a larger dial (more clusters read for the same recall), which the table leaves
  out. The flat-vs-nested gate counted that price at +2.9% rows (image) and +2.3% (text) at 0.95: most of the text
  entries and about a third of the image entries.
- Under the one-price stop a skipping level also breaks the stop's τ̂ and screen, which see every cluster today: a
  cluster in an unexpanded group would be left out of the cut without its ζ being known.
- So text gains under 5% in every version. Image clears 5% only with a key that skips clusters, which breaks the
  design requirement. **Decision (orchestrator): no level, sound or heuristic.**

## E. Step 1: the k-NN stream by partial selection

**What** (`adaptive::TopStream`, now the default; `crates/liminal/src/v2/adaptive.rs`). Today's k-NN reader keeps its
stream of clusters (key μ + λ·rad·s) in a binary heap of all K keys and heapifies it again at every re-key. The new
stream does no comparisons up front: it spreads the keys by value into about K / 2 equal-width buckets, top first,
with one counting sort, and sorts a bucket only when the stream reaches it. A key's bucket is a monotone function of
its value (a subtraction, a product by a positive scale and a floor, each monotone in floating point), and equal
values share a bucket, so the clusters come out in exactly the heap's order (the lower cluster first among equal
keys). If a key is not finite, the stream falls back to one sorted bucket. A re-key spreads the clusters not yet
given out again. The heap stays as `HeapStream` behind `opts::HEAP_STREAM` (bit 9) only so the two can be timed
interleaved; nothing else reads that bit.

**Exactness** [measured]:
- Test `top_stream_is_the_heaps_order`: 300 random sets of 1 to 2,000 clusters, half of them drawn from 3–4 values
  including −0.0 and 0.0, with re-keys at random points. The stream gives out the same sequence as the heap, pop by
  pop.
- `lw.py counts`: the two arms are identical at every ψ (recall, clusters visited, direct, index, groups, candidates,
  rows touched, stored vectors) on LAION 1,000 and 500 rows and on glove.
- `lw.py exact`, 200 queries a kind: identical 200/200 for every kind and index. That covers approximate k-NN ids at
  ψ 3.5, 4.5 and 6, exact k-NN (k 10), and the exact threshold's rows at tol 0 (t = the rank-10 and rank-100 score).
- Exact modes never reach the stream (it lives only in `Adaptive::knn_by`), so their time is unchanged by
  construction. The harness's exact-mode ratios on these runs (3 passes of 200 queries) were 0.93–1.09 with per-pass
  ranges of ±3–15%, which is its noise on that workload (as item 3 found), not an effect.
- `cargo test --release`: 144 passed, 18 ignored (the micro-benchmark is one of them), plus 4 CLI tests. The bindings
  build.

**The stream's own cycles** (`Q_STREAM`, both arms timed in place; `prof6.py`, 500 queries, 2 passes, interpolated to
the recall; `scripts/sumstream.py`, `out/step1_stream.md`) [measured]:

| index | kind | recall | query µs (unprofiled, top) | stream µs: heap → top | top / heap | saved, share of the query | keys computed (heap / top) |
|---|---|---|---|---|---|---|---|
| item6-laion_pc1000_s0 | image | 0.9 | 362 | 11.4 → 7.9 | 0.69 | 1.0% | 1055 / 1055 |
| item6-laion_pc1000_s0 | image | 0.95 | 531 | 12.9 → 9.1 | 0.70 | 0.7% | 1079 / 1079 |
| item6-laion_pc1000_s0 | image | 0.99 | 3022 | 35.7 → 16.2 | 0.45 | 0.6% | 1235 / 1235 |
| item6-laion_pc1000_s0 | text | 0.9 | 1299 | 22.3 → 16.7 | 0.75 | 0.4% | 1483 / 1483 |
| item6-laion_pc1000_s0 | text | 0.95 | 2702 | 31.8 → 23.8 | 0.75 | 0.3% | 1797 / 1797 |
| item6-laion_pc1000_s0 | text | 0.99 | 15235 | 101.3 → 53.2 | 0.53 | 0.3% | 2452 / 2452 |
| item6-laion_pc500_s0 | image | 0.9 | 1606 | 29.8 → 28.1 | 0.94 | 0.1% | 3155 / 3155 |
| item6-laion_pc500_s0 | image | 0.95 | 901 | 34.7 → 35.6 | 1.03 | -0.1% | 3537 / 3537 |
| item6-laion_pc500_s0 | image | 0.99 | 3727 | 73.0 → 57.5 | 0.79 | 0.4% | 4894 / 4894 |
| item6-laion_pc500_s0 | text | 0.9 | 1274 | 53.2 → 63.6 | 1.20 | -0.8% | 4968 / 4968 |
| item6-laion_pc500_s0 | text | 0.95 | 2284 | 68.3 → 61.5 | 0.90 | 0.3% | 5853 / 5853 |
| item6-laion_pc500_s0 | text | 0.99 | 13012 | 165.4 → 114.3 | 0.69 | 0.4% | 7407 / 7407 |
| item6-glove_pcby-n_s0 | item | 0.9 | 855 | 26.6 → 23.2 | 0.87 | 0.4% | 2147 / 2147 |
| item6-glove_pcby-n_s0 | item | 0.95 | 1823 | 40.9 → 36.5 | 0.89 | 0.2% | 2859 / 2859 |
| item6-glove_pcby-n_s0 | item | 0.99 | 6770 | 85.3 → 67.8 | 0.79 | 0.3% | 4402 / 4402 |

**Time to recall, the bucketed stream over the heap** (`lw.py time`, both arms on one opened index, interleaved,
1,000 queries a slot, calibration tolerance 20%, robust mean; per-pass range in brackets) [measured]:

| index | kind | recall 0.9 | 0.95 | 0.99 | passes |
|---|---|---|---|---|---|
| LAION 1M, 1,000 rows (K 999) | image | 0.952 [0.88, 0.99] | 1.048 [0.99, 1.11] | 1.155 [1.00, 1.26] | 5 passes kept, 6 discarded |
| LAION 1M, 1,000 rows (K 999) | text | 0.990 [0.94, 1.04] | 0.986 [0.89, 1.02] | 1.009 [1.00, 1.05] | 5 passes kept, 6 discarded |
| the same, image, repeated | image | 0.974 [0.90, 1.12] | 0.941 [0.84, 1.00] | 0.964 [0.89, 1.04] | 5 passes kept, 1 discarded |
| LAION 1M, 500 rows (K 1,999) | image | 1.034 [0.93, 1.12] | 1.005 [0.91, 1.14] | 1.003 [0.97, 1.04] | 5 passes kept, 2 discarded |
| LAION 1M, 500 rows (K 1,999) | text | 0.982 [0.86, 1.05] | 0.995 [0.93, 1.05] | 1.002 [0.99, 1.03] | 5 passes kept, 2 discarded |
| glove, 1,087 rows (K 1,089) | item | 1.004 [0.90, 1.11] | 1.028 [0.90, 1.16] | 0.975 [0.83, 1.09] | 5 passes kept, 3 discarded |

Micro-benchmark (`stream_bench`, an ignored test; random keys, 400 repetitions): the bucketed stream takes 0.49–0.83
of the heap's time at K 1,000 and 2,196, with 25 to 420 clusters taken and 0 to 3 re-keys.

**Reading.**
- The bucketed stream is exact. At K ≈ 1,000 (LAION 1,000 rows, glove) it is cheaper in its own cycles: 0.45–0.89 of
  the heap's, saving 0.2–1.0% of a query. At K ≈ 2,000 (LAION 500 rows) it is about even (0.69–1.20).
  The profiled runs there were disturbed: one image row has a 0.9-recall query slower than the 0.95 one.
- The whole stream is 1–5% of a query, so no saving it can make shows in wall time on this machine. The per-pass
  ranges are ±5–15%, and every time ratio but one has a range that contains 1.
- The exception is LAION 1,000-row image at 0.99: 1.155 [1.00, 1.26], against counters that show the stream at
  16 µs, down from 36 µs, in a 2–3 ms query. Repeated alone (5 passes kept): 0.974 / 0.941 / 0.964 at 0.9 / 0.95 / 0.99, so the 1.155 was noise. When the same index was profiled in sequence rather than
  interleaved, the two arms moved by 0.85–1.04 between runs.
- **Recommendation**: keep it, or drop it to keep the code simpler. It is exact, and its own cost is no higher than
  the heap's, but it is not a measurable speed-up. At 4.82M the stream was 2–5% of a query under today's stop (§B),
  so it would save at most about 1–2% there.
- Two earlier versions are described in `NOTEBOOK.md`: a min-heap of the next m, then a sampled threshold. Both were
  exact, and the second was slower than the heap in its counters (`out/v2sel_*`).

## Open

- **The cluster-size re-measure** (handover §6's last step) is not done. Without a level, the handover's bill and
  §A2 put the approximate optimum at about 1,000 rows at 1M. Item 4's one-price stop changes the reads and has K-bound
  work of its own, so the orchestrator will decide on a re-measure once item 4 lands. Item 4 landed (2026-11-27);
  the owner chose to leave the re-measure for now. The cluster-size rule stays max(1,000, √N).
- The centre scores (52–76 ns a centre at 4.82M, memory-bound on this VM) are most of routing's cost. A smaller
  stored centre code read first would cut them without a level (§A4). Not tried.
- Under the one-price stop, its σ's (7–10% of a 4.82M query at 0.95) are the larger routing-like cost; item 4's own
  recommendation (a better cheap spread, fewer σ's) is the lever there.

## Files

- Code: `crates/liminal/src/v2/adaptive.rs` (`TopStream`, `HeapStream`, `Stream`; `knn_by`; the counters in
  `knn_oneprice_op` and `oneprice_plan_cyc`; test `top_stream_is_the_heaps_order`), `q.rs` (`Q_STREAM`, `Q_NSTREAM`,
  `Q_NCENTRES`, `Q_SIGMA`), `opts.rs` (`HEAP_STREAM`, bit 9, a timing arm only). `../bench/lw.py` knows the bit names
  `MEASURE_SHARE` and `HEAP_STREAM`.
- Scripts: `scripts/prof6.py`, `run_prof.sh`, `brackets.py`, `sumprof.py` (profiles), `bound_replay.py` (§C),
  `reencode.sh` (a 1M index re-encoded from its own fit), `time_stream.sh` (§E).
- Outputs: `out/stepA_profile.md`, `out/stepA_profile_5m.md`, `out/*.json`; timings
  `/home/user/liminal-data/bench/timings/item6-stream-*`; logs `/home/user/liminal-data/work/item6/`.
