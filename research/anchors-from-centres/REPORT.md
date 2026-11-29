# What the support table's anchors are worth, and how they scale: phases 0 to 2

Run 28–29 November 2026, to `PLAN.md` beside this file. Phases 0 to 2 are counted, offline, outside the library. Phase 3
(timed, in the library, with a no-table arm) is not run. `results/tables.md` holds every table that `report.py`
prints. `results/<dataset>/<fit>/` holds the runs' `covering.json`, `counted.json` and `meta.json`. `run.sh` reproduces
everything.

> **Outcome: keep the table for its within-cluster range bound, and make its anchors centres.** The whole-cluster
> cut is worth nothing measurable, and a sketched centre stage already drops what it would.
>
> **Earlier summary:** Counted, it decides many first-pass rows but saves
> little per-row work (2.5%). Timed in the library at 1.93M on this shared machine, removing it makes exact k-NN on
> in-distribution queries about 18% slower, in two runs. And 1,024 k-means anchors cost 20–35% on fast approximate
> queries, through the anchor search, where every centre as an anchor costs nothing extra. The 9.65M run on the timing
> machine is still to come.
>
> **Done since:** the library's default anchors past 1,024 clusters are now snapped centres, searched only among the
> clusters a query visits. Timed, that removes most of the k-means anchors' cost on approximate queries (below,
> "Snapped default anchors, timed").
>
> - **Phase 2b:** with every centre as an anchor at 9.65M, the table decides 26% of the rows the centre bound leaves,
>   but those rows would have cost the per-row ladder little. It saves 2.5% of the coordinates the ladder reads at
>   k = 10 (2.1% at k = 100). 1,024 snapped centres save 1.4%. The saving has stopped growing: 2.1%, 2.5%, 2.5% at
>   1.93M, 4.82M, 9.65M.
>
> - **At about 1M rows,** all centres as anchors remove 15% of the rows that the centre bound alone leaves undecided
>   at k = 10, on both high-dimensional in-distribution sets (arxiv 14.6%, LAION image 15.2%).
> - **At 9.65M,** the same arm removes 28.0% on LAION image queries, and 1,024 k-means anchors remove 23.0%. At 9.65M
>   the table with every centre also decides 12% of clusters whole, where the centre bound alone decides 0.2%.
> - **Out-of-distribution queries gain nothing.** LAION text queries gain exactly zero at every A, including from
>   anchors fitted to a text-query sample.
> - **No fixed A is enough.** At A ≤ 256 the value grows with N up to 4.82M and then levels off (0.155 at 9.65M
>   against 0.161 with 256 anchors). With 1,024 anchors and with every centre it is still rising at 9.65M, and the gap
>   between them widens (2.3 points at 1.93M, 5.0 at 9.65M). The anchor angle at a fixed A stays put as N grows (P1
>   holds), so value against θ is not fixed across N (P2 does not hold as stated).
> - **Storage.** An 8-bit table keeps 95–97% of the value.
>
> Phases 0 to 2b are counted. Phase 3 was timed here at 1.93M (`timed.py`). The full run on the timing machine is
> built (`--no-table`, the `anchors-10m` suite, `phase3.sh`) and not yet run.

## What was counted

**Datasets.**

| dataset | N | dimensions | queries | role |
|---|---|---|---|---|
| arxiv-nomic-768 (VIBE) | 1,324,643 | 768 | 200 text (in distribution) | high-dimensional, one kind |
| LAION (`laion-p10-*` population) | 0.48M, 0.96M, 1.93M, 4.82M, 9.65M, nested | 512 | 200 image (part 10, in distribution) and 200 text (out of distribution) at 0.96M; 200, 200, 100 and 100 image at the other sizes | the main set, and the scaling series |
| glove-100-angular | 1,183,514 | 100 | 200 words | contrast only: low-dimensional and unrepresentative |

**Fits.** Each size has its own spherical k-means fit (faiss) at study B's rule, S = max(1,500, √N): K = 322, 643,
1,286, 2,196 and 3,106 for LAION, 883 for arxiv and 789 for glove. These are one seed each and are not the library's
fit (`fit.py`).

**What a run does,** per query (`counted.py`):

- **Exact scores,** and from them four thresholds: the 10th and 100th best scores, and the scores reached by the top
  0.01% and top 1% of rows.
- **Bounds,** per row of each cluster:
  - the centre's bounds alone: arm "none", Lemma 1.7.2 (i), on the stored key a = x·m̂;
  - for each anchor set, the table's bounds, Proposition 1.7.1 with Lemma 1.7.2 (ii);
  - the row's bound is the tighter of the two, as `cut_params2` takes it.
  - The table is built in f64 and widened by ±2·10⁻⁶.
- **Counted:** rows not decided by these bounds, and clusters left open.
- **Checked:** every bound against the exact scores. **Zero violations in every run.**

**Value.** For each arm and threshold,

    value = 1 − undecided(arm) / undecided(none),

the mean over queries. It is the share of the rows the centre bound leaves that the table decides.

**Anchor sets** for A ∈ {16, 64, 256, 1,024} below K:

- `kmeans-A`: k-means of the centre directions, today's `fit::anchors_of`;
- `snapped-A`: the same, snapped to the nearest centre, duplicates removed;
- `fps-A`: farthest-point sampling of the centres;
- `random-A`: a random subset of the centres;
- `centres-K`: every centre;
- `query-<kind>-A`: k-means of a 50,000-query learn sample disjoint from the queries (20,000 for arxiv, 5,000 for
  glove).

## Phase 0: covering

From the median angle θ between a query and its nearest anchor (`results/tables.md`, phase 0):

- **In-distribution queries sit 31–45° from their nearest anchor.**
  - On arxiv the median falls from 36° at A = 16 to 31° with all 883 centres.
  - On LAION image queries at 0.96M it falls from 45° to 37°.
- **The covering dimension is high.**
  - Fitting 1 − cos θ ∝ A^(−2/d) to the k-means series gives d ≈ 30 on arxiv and 22 on LAION image queries. So each
    halving of θ needs on the order of 2^d times the anchors.
  - FPS and random subsets fit lower d (10–16), because they start worse at small A.
- **Text queries are about 73° from every image centre,** at every A. Anchors fitted to a text-query sample bring them
  to 40° (A = 256), the same as image queries get from image anchors.
- **Snapping costs 1–2° at A ≤ 64 and under 0.5° at 256.** k-means is the best construction at small A, and FPS the
  worst.
- **Coarse ranking is safe.**
  - Ranking anchors from f16 copies never changes the anchor chosen.
  - int8 copies change it for 1.2–1.4% of in-distribution queries and lose at most 0.20°.
  - Text queries on LAION see 8% changed, losing at most 0.36°.
- **θ at a fixed A does not move with N.** On LAION image queries the medians from 0.48M to 9.65M are:

  | anchors | median θ |
  |---|---|
  | kmeans-64 | 42.6 → 41.7° |
  | kmeans-256 | 39.0 → 39.4° |
  | kmeans-1024 (1.93M on) | 36.9 → 37.0° |

  All centres go from 38.5° to 34.3°, because K grows. **P1 holds.**

## Phase 1: value at about 1M rows

Value at k = 10 (k = 100, top 0.01%, top 1% in `results/tables.md`):

| anchors | arxiv text | LAION image | LAION text | glove |
|---|---|---|---|---|
| none: share of rows undecided | 0.983 | 0.938 | 1.000 | 0.972 |
| kmeans-16 | +0.054 | +0.040 | 0 | +0.001 |
| kmeans-64 | +0.074 | +0.065 | 0 | +0.003 |
| kmeans-256 | +0.108 | +0.108 | 0 | +0.011 |
| snapped-256 | +0.096 | +0.098 | 0 | +0.008 |
| fps-256 | +0.086 | +0.095 | 0 | +0.011 |
| random-256 | +0.089 | +0.087 | 0 | +0.005 |
| all centres | +0.146 | +0.152 | 0 | +0.018 |
| query-sample-256 | +0.104 | +0.117 (image) | 0 (text) | +0.006 |
| all centres + query-sample-256 | +0.147 | +0.155 | 0 | +0.018 |

### Findings

- **The table removes 15% of first-pass rows at k = 10 with all centres.** That is on the two high-dimensional
  in-distribution sets.
  - The value is smaller at looser thresholds: 6–10% at k = 100 and at the top 0.01%, and under 1% at the top 1%.
  - Almost no clusters are decided whole: 96–97% stay open at k = 10 with every anchor. The table works on the rows
    inside a cluster's key range, not on skipping clusters.
- **Value rises roughly linearly in log A, with no plateau up to K.** The smallest A within 2% of the best counted
  value (the plan's A\*) is K itself at every size. P3, a fixed A past which more anchors buy nothing, is not seen.
- **Out-of-distribution text queries gain exactly nothing.**
  - The centre bound leaves every row undecided for them (1.000), and so does every table, including anchors 40° from
    them fitted to a text-query sample.
  - Their first-pass margins are too small for any of these bounds. Closer anchors do not change that.
  - This argues against the proposal's second idea, adding query-sample anchors, at least as a first-pass measure.
- **In distribution, query-sample anchors are about as good as k-means of the centres.** At A = 256 they score 0.104
  and 0.117 against 0.108 and 0.108. Added to all centres they buy 0.001–0.003.
- **Snapping to centres costs about one point at A = 256,** and more at small A (snapped-64 is 0.048 against 0.065 on
  LAION). FPS is the worst construction at small A.
- **glove, the contrast, gains under 2% with every anchor.** Its anchors are 54–64° away, and its clusters at
  100 dimensions fill their bands better. Its D/w is the largest of the three, so the difference is θ. Nothing is
  concluded from glove alone.

### Precision

**Ranking the anchors coarsely is safe** (phase 0).

**An 8-bit table keeps 95–97% of the value.** These arms store `hi` and `lo` in one byte each:

- `@q8` stores the deficit cap_c(p̂) − hi_c(p̂) as a fraction of the band's width w_c(p̂), rounded down;
- `@abs8` uses a fixed grid of 2/255.

| arm | arxiv | LAION image |
|---|---|---|
| all centres, f64 | +0.146 | +0.152 |
| `@q8` | +0.141 | +0.147 |
| `@abs8` | +0.135 | +0.144 |
| snapped-256, f64 | +0.096 | +0.098 |
| `@q8` | +0.092 | +0.093 |
| `@abs8` | +0.087 | +0.091 |

With p̂·m̂ in f32, the table takes 6·A·K bytes, not 16·A·K. At 10⁹ rows that is 194 MB at A = 1,024, or 6 GB with every
centre (K ≈ 31,600).

**Coded centres cost more than the table gains.** In these arms, q·m̂ comes from centres coded at b bits a coordinate,
with a certified interval and the closed-form worst case over it (`PLAN.md`, precision item 4).

| arm | arxiv | LAION image |
|---|---|---|
| none, 8-bit centres | −0.005 | −0.024 |
| none, 4-bit centres | −0.017 | −0.066 |
| all centres as anchors, 8-bit centres | +0.108 | +0.090 |
| all centres as anchors, 4-bit centres | −0.017 | −0.054 |

- 8 bits keeps 60–75% of the table's value.
- At 4 bits the uncertainty swamps both bounds.
- Because 96–99% of clusters stay open at k = 10 anyway, a coarse first read of the centres would have to be refined
  for nearly every cluster. **A centre cascade does not pay for k-NN first passes.** It may still for selective filters
  or threshold queries, which this study did not test.

### The frame

- **Direction:** right.
  - The gain needs a close anchor (θ), and value falls with θ across constructions.
  - Out-of-distribution queries, far from every centre, gain nothing.
- **Magnitude:** not predicted.
  - The median D/w is 0.17–0.20 on arxiv and LAION, 0.27 on glove.
  - The condition tan θ < D/w would need θ under 11°, but gains appear at 30–40°.
  - Between 7% (glove) and 57% (arxiv, all centres) of (query, cluster) pairs have a positive gain at the cluster's
    maximum.
  - The condition is sufficient and very conservative, because L ≤ sin θ·w is loose. It does not bound the value
    usefully.

## Phase 2: scaling with N (LAION image queries)

Value at k = 10:

| N | K | none: share of rows undecided | kmeans-16 | snapped-16 | kmeans-64 | snapped-64 | kmeans-256 | snapped-256 | kmeans-1024 | snapped-1024 | all centres |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 482,332 | 322 | 0.970 | +0.031 | +0.025 | +0.043 | +0.039 | +0.088 | +0.089 | | | +0.100 |
| 964,673 | 643 | 0.938 | +0.040 | +0.025 | +0.065 | +0.048 | +0.108 | +0.098 | | | +0.152 |
| 1,929,345 | 1,286 | 0.893 | +0.051 | +0.029 | +0.088 | +0.062 | +0.124 | +0.107 | +0.188 | +0.184 | +0.211 |
| 4,823,354 | 2,196 | 0.824 | +0.061 | +0.033 | +0.113 | +0.086 | +0.161 | +0.135 | +0.222 | +0.221 | +0.259 |
| 9,646,707 | 3,106 | 0.771 | +0.073 | +0.032 | +0.110 | +0.076 | +0.155 | +0.120 | +0.230 | +0.211 | +0.280 |

### Findings

- **Value at a small fixed A grows with N up to 4.82M, then levels off.**
  - kmeans-256 goes 0.088 → 0.108 → 0.124 → 0.161 from 0.48M to 4.82M, then 0.155 at 9.65M. kmeans-64 behaves the
    same: 0.113, then 0.110.
  - The snapped series drops at 9.65M (0.135 → 0.120 at 256, 0.221 → 0.211 at 1,024).
  - With 100 queries the drops are within what one size can resolve. They are a levelling, not a clear decline.
  - The levelling comes as clusters start to get more rows (S = 2,196 at 4.82M, 3,106 at 9.65M). That fits the plan's
    conjecture that fuller clusters leave less deficit, although the median D/w does not show it (below).
- **With more anchors, value keeps growing.**
  - kmeans-1024: 0.188 → 0.222 → 0.230 from 1.93M to 9.65M.
  - All centres: 0.100 → 0.152 → 0.211 → 0.259 → 0.280 from 0.48M to 9.65M.
  - So the table matters more at scale, not less, provided A grows with K.
- **More anchors keep paying.**
  - At every size, all centres beat 1,024 anchors, which beat 256.
  - The gap between 1,024 anchors and all centres grows with K: 0.023 at 1.93M, 0.037 at 4.82M, 0.050 at 9.65M.
  - A\* is not fixed. P3 does not hold.
- **Snapped catches up with k-means as A grows.**
  - At 1,024, snapped centres are level with k-means up to 4.82M (0.184 against 0.188, 0.221 against 0.222), and 2
    points behind at 9.65M (0.211 against 0.230).
  - At 16–64 they trail by 2–4 points.
  - A snapped subset is not free, then. Every centre is: it beats every subset at every size.
- **The centre bound alone also improves with N.** Undecided rows fall from 97% to 77% as clusters narrow
  around the queries. Table and centre bound improve together. The table's share of the remainder grows.
- **Clusters decided whole appear at scale.** With every centre, the clusters left open at k = 10 fall from 98% at
  0.48M to 88% at 9.65M (92% with 1,024 anchors). With the centre bound alone they stay at 99.6–100%.
- **The growth is not covering.**
  - θ at a fixed A is flat across N (phase 0), and so is D/w: the median for kmeans-256 is 0.174 → 0.185 → 0.182, and for
    all centres 0.178 → 0.203 → 0.199 (0.48M, 4.82M, 9.65M).
  - Yet the share of (query, cluster) pairs with a positive gain at a fixed A rises: kmeans-256 goes 0.054 → 0.140 from
    0.48M to 4.82M, then 0.123 at 9.65M; all centres goes 0.068 → 0.394 → 0.419.
  - It comes from somewhere the decomposition does not separate. The likeliest candidate is the margins near the
    threshold, which shrink with the clusters' angular size as K grows. Smaller clusters bring the splitting loss L and
    the slack the table competes with closer together.
  - The growth from 0.48M to 1.93M is at a fixed S = 1,500 (the rule's floor), so it comes from K growing, not from
    clusters getting more rows. The plan's separate fixed-S arm at 4.82M and 9.65M was not run.
  - **P2 does not hold as stated.** Value against θ drifts with N: upward while K grows at fixed S, then flat.

## Phase 2b: does the first pass's saving reach the per-row read?

**Method** (`ladder.py`; tables in `results/tables.md`, "Phase 2b").
- Every row the first pass leaves goes to the per-row ladder of `research/sublinear/ladder.py`:
  - exact local PCA coordinates of its residual from the cluster mean, in dyadic blocks (1, 1, 2, 4, …, 256);
  - 12 bases, one per group of clusters;
  - the unread blocks bounded by block norms, the better of two values of α.
- A row's cost is the coordinates it reads before it is decided. Coordinates stand in for the library's coded bytes.
- Arms, on the LAION fits at 1.93M, 4.82M and 9.65M with 200 image queries, at k = 10 and 100:
  - no table;
  - 1,024 snapped centres;
  - every centre;
  - every centre with the query in int8 (one scale), so each q·m̂ is known only to within ‖q − q₈‖ and every bound takes
    its worst case over that interval.
- Also, for 50 queries a size: the centres read in blocks of a global PCA basis of the centre directions. For each
  cluster, the level at which every one of its rows gets the decision the exact centre gives.
- Every bound was checked against the exact score: no violations (36 billion ladder checks).

**Results** (seed 1 of the fit; seed 2 at 9.65M below, which agrees):

| N | rows the table decides (every centre), k = 10 | ladder coordinates saved, every centre, k = 10 / 100 | 1,024 snapped centres | every centre, int8 query |
|---|---|---|---|---|
| 1.93M | 21% | 2.1% / 1.5% | 1.7% / 1.2% | 1.1% / 0.8% |
| 4.82M | 24% | 2.5% / 2.0% | 1.7% / 1.4% | 1.3% / 1.1% |
| 9.65M | 26% | 2.5% / 2.1% | 1.4% / 1.2% | 1.3% / 1.1% |

- **The rows the table decides are cheap ones.** A row the table decides is one whose bound sits far enough from the
  threshold that the ladder's first block or two would have decided it too. At 9.65M (k = 10) the rows the first pass
  leaves without the table read 23.5 coordinates each on average (of 512). The rows the table decides would have
  read 2.3 each: 0.46 coordinates per corpus row saved, over the 20% of rows it decides. So a quarter of the first
  pass's rows becomes 2.5% of the per-row work.
- **The saving is flat in N** from 4.82M, at every arm. It does not repeat phase 2's growth.
- **An int8 query halves it.** The interval on q·m̂ widens the table's bound more than the centre's.
- **Coarse centres help less as N grows,** and less still with the table. To keep the first pass's decisions exact,
  reading centres in blocks needs, at k = 10:
  - without the table: 42%, 53% and 61% of the exact centre reads at 1.93M, 4.82M and 9.65M;
  - with every centre as an anchor: 51%, 58% and 64%.

  About as many clusters need their exact centre. A cascade over the centres would save at most a third of the
  centre reads at 9.65M, and the table makes that less.
- **This is a proxy.** The library reads coded bytes at deterministic and randomised levels, not exact coordinates,
  and pays a per-cluster setup the ladder model does not. Its first levels may decide rows less cheaply than exact
  coordinates do, which would make the table worth more than 2.5%. Phase 3 measures that directly.

**Seed 2 at 9.65M** (a second fit of the same rows, 200 image queries; no violations in 21 billion ladder checks)
agrees with seed 1 to a few tenths of a point:

| 9.65M, k = 10 / 100 | seed 1 | seed 2 |
|---|---|---|
| first-pass rows undecided, no table | 0.787 / 0.873 | 0.787 / 0.873 |
| first-pass rows undecided, every centre | 0.585 / 0.682 | 0.586 / 0.681 |
| ladder coordinates saved, every centre | 2.5% / 2.1% | 2.5% / 2.1% |
| ladder coordinates saved, 1,024 snapped centres | 1.4% / 1.2% | 1.4% / 1.2% |
| ladder coordinates saved, every centre, int8 query | 1.3% / 1.1% | 1.3% / 1.1% |
| centre reads needed in blocks, no table / every centre (k = 10) | 61% / 64% | 62% / 64% |

## Phase 3, small: the library timed on this machine (1.93M rows)

**Method** (`timed.py`; `results/phase3-small/`).
- One fit by the library's own `tools/fit.py` (dual basis with a 100,000-query learn sample, K = 1,389) on the 1.93M
  LAION rows.
- Three arms built from it, differing only in the table:
  - every centre (1,389 anchors, the fit's default);
  - 1,024 k-means anchors;
  - no table (`no_table`).
- 100 text and 100 image queries: exact k-NN (k = 10), threshold queries at shares 1e-4 and 1e-2, and approximate
  k-NN at ψ = 2, 3, 4 and 6. Every arm returned the same exact answers and the same approximate recall.
- One query thread pinned to one core of this 4-core shared cloud machine.
- Rounds: each round runs every arm over every query, the arm order rotated between rounds. A query's time is its
  median over rounds, and arms are compared by the geometric mean over queries of the paired ratio to "every centre".
- Two runs: 7 rounds, then 9 rounds with raw times kept. The second run has bootstrap 95% intervals over queries, and
  an A/A check: the every-centre arm's first half of rounds against its second half.

**Build.** No table encodes in 57 s against 65 s (−12%), and the saved index is 21 MB smaller (2.583 against 2.604 GB).

**Query time, ratio to every centre** (run 1; run 2 with its 95% interval; the A/A ratio of run 2):

| query | kind | every centre, ms | 1,024 anchors | no table | A/A |
|---|---|---|---|---|---|
| exact k-NN | image | 21 | 1.06; 1.10 [1.09, 1.12] | **1.19; 1.18 [1.12, 1.24]** | 1.09 |
| | text | 56 | 0.96; 1.01 | 0.98; 0.98 | 1.04 |
| threshold 1e-4 | image | 13 | 0.97; 1.01 | 1.04; 1.11 [1.09, 1.12] | 0.98 |
| | text | 30 | 0.99; 0.98 | 0.96; 0.96 | 0.98 |
| threshold 1e-2 | image | 13 | 1.03; 0.95 | 1.09; 1.07 [1.06, 1.07] | 1.02 |
| | text | 29 | 1.00; 0.98 | 0.98; 0.99 | 1.02 |
| approx ψ = 2 | image / text | 0.30 / 0.36 | **1.35, 1.29; 1.29, 1.24** | 1.01, 0.98; 1.10, 1.13 | 1.11, 1.02 |
| approx ψ = 3 | image / text | 0.34 / 0.46 | **1.33, 1.21; 1.29, 1.20** | 0.98, 0.98; 1.13, 1.12 | 0.99, 0.99 |
| approx ψ = 4 | image / text | 0.50 / 0.81 | 1.17, 1.05; 1.18, 1.13 | 1.02, 1.05; 1.09, 1.11 | 1.06, 1.03 |
| approx ψ = 6 | image / text | 1.38 / 3.94 | 1.04, 0.96; 1.08, 1.00 | 1.05, 0.97; 1.11, 1.09 | 1.03, 1.04 |

**Reading it.**
- **The noise is about ±10%, not the intervals.** The A/A ratios reach 1.09 to 1.11 with intervals as tight as the
  arms'. So the machine drifts between halves of a run, and the bootstrap over queries understates the uncertainty.
  Only effects above about 10% that repeat across both runs count.
- **Exact k-NN on image queries is 18–19% slower with no table,** in both runs and above the A/A spread. Threshold
  queries on image queries lean the same way (4–11%), at about the noise.
- **Text queries (out of distribution) are unaffected everywhere,** as every counted phase predicted.
- **1,024 k-means anchors cost 20–35% on fast approximate queries** (ψ = 2 and 3, about 0.3 ms) in both runs. No table
  does not. This is the anchor search: k-means anchors are not centres, so each query ranks all 1,024 by dot product
  (`anc_among`). Centre anchors are searched only among the clusters the query visits.
- **No table on approximate k-NN** is within noise: 0.98–1.05 in run 1, 1.09–1.13 in run 2.

**Against phase 2b.** The per-row proxy said 2.5% of per-row work. Exact k-NN loses more than that without the table,
so the table pays somewhere the proxy does not count. The likely places are both cluster-level:
- whole clusters skipped by the table's cut (`support_pre`), whose per-cluster setup the ladder model does not charge;
- the seed of exact k-NN, which ranks clusters by the table's bound and, with no table, by the centre's.

Neither was separated here.

**What this changes.**
- **The table stays** for exact k-NN on in-distribution queries.
- **Anchors should be centres.** K-means anchors (then the default past 1,024 clusters) cost a fifth to a third of a fast
  approximate query, and they gained no more than every centre on any query type. Done: see "Snapped default anchors,
  timed".
- **Still to do:**
  - the Ryzen run at 9.65M (`phase3.sh`), which settles the size of the exact-k-NN gap on a quiet machine;
  - a profile of exact k-NN with and without the table, to say which of the two cluster-level effects it is.

## Snapped default anchors, timed (1.93M)

The library now snaps its default anchors past 1,024 clusters to centres (`fit::anchors_of`): k-means of the centre
directions, each mean replaced by its nearest centre, duplicates dropped. Each anchor's cluster is recorded on open
(`Index2::cl_anc`), and `anc_among` ranks only the anchors of the clusters a query visits.

`timed.py --arms "centres=,a1024=anchors:1024,s1024=anchors:1024"` ran on the same 1.93M fit, 100 queries of each kind
and 7 rounds. a1024 kept its old k-means anchors; s1024 was refitted with the new code. Ratios are to every centre as
an anchor, with 95% bootstrap intervals (`results/phase3-small/timed-anchors.json`).

| query | kind | a1024 (k-means) | s1024 (snapped) | A/A |
|---|---|---|---|---|
| approx ψ=2 | image | 1.13 (1.09–1.17) | 1.02 (0.99–1.06) | 1.04 |
| approx ψ=2 | text | 1.16 (1.12–1.20) | 1.09 (1.05–1.13) | 1.02 |
| approx ψ=3 | image | 1.12 (1.09–1.15) | 1.05 (1.03–1.07) | 1.01 |
| approx ψ=3 | text | 1.19 (1.16–1.22) | 1.09 (1.07–1.12) | 1.07 |
| approx ψ=4 | image | 1.12 (1.10–1.15) | 1.01 (0.99–1.03) | 0.99 |
| approx ψ=4 | text | 1.05 (1.03–1.08) | 0.98 (0.96–1.00) | 0.93 |
| approx ψ=6 | image | 1.04 (1.02–1.06) | 0.97 (0.95–0.98) | 0.94 |
| approx ψ=6 | text | 1.18 (1.13–1.23) | 1.04 (1.02–1.07) | 1.02 |
| exact | image | 0.99 | 1.01 | 1.21 |
| exact | text | 1.00 | 1.00 | 1.04 |

- **This run is noisier than the earlier ones.** The A/A row for exact k-NN on image queries is 1.21, so only effects
  that are both large and consistent across rows count.
- **k-means anchors cost again, 4–19%,** on every approximate row, smaller than the earlier 20–35%.
- **Snapped anchors cost 0–9%,** within or near the A/A spread on every row. The largest residual, about 9% on text
  queries at ψ = 2–3, is where A/A is itself 2–7%.
- **Recall is the same** on every arm, to the third decimal, and exact and threshold queries are unchanged. This is
  expected: the anchor choice changes only the bounds, never the answer.
- **Open:** the s1024 index stores a 1,024-anchor table (2.60 GB against 2.60 GB for every centre at K = 1,389; the
  table is small here). Past about 4,096 clusters the default keeps about 1,024 anchors, and the timing machine run at
  9.65M has not been made with the new default.

## Which part of the table pays, and under a sketched centre stage

**The split, timed** (`timed_parts.py`, `results/phase3-small/timed-parts.json`).
- The 1.93M index with every centre as an anchor, the library's timing switches (`opts` bits 13–15) turning off one
  use of the table at a time, plus the index built with no table.
- 9 rotated rounds, one process, 100 text and 100 image queries.
- Ratios to the full table, with 95% intervals over queries; A/A is the full arm's first half of rounds against its
  second.

| query | full, ms | no cut | no range | table unused | no table built | A/A |
|---|---|---|---|---|---|---|
| exact k-NN, image | 25.0 | 1.01 | **1.19** [1.14, 1.23] | **1.15** [1.10, 1.22] | **1.22** [1.16, 1.29] | 0.99 |
| exact k-NN, text | 61.2 | 1.01 | 1.00 | 0.99 | 1.00 | 0.97 |
| threshold 1e-4, image | 14.6 | 1.08 | 0.98 | 1.09 | 1.04 | 0.99 |
| threshold 1e-2, image | 14.3 | 1.06 | 1.01 | 1.18 | 1.08 | 0.90 |
| threshold, text | 35–36 | 0.94–0.97 | 0.98–1.00 | 0.94–1.02 | 0.99–1.00 | 0.93–0.99 |
| approx ψ = 2 and 4, both kinds | 0.30–0.82 | 1.04–1.09 | 1.00–1.04 | 0.98–1.00 | 1.08–1.13 | 0.93–0.94 |

- **The within-cluster range bound (Lemma 1.7.2 (ii)) carries the table's value.** Exact k-NN on image queries is
  19% slower with the range alone turned off, about as slow as with no table. With the whole-cluster cut
  (Proposition 1.7.1) turned off it is unchanged (1.01). This is the third run showing the exact-k-NN gap.
- **Elsewhere nothing clears the noise.** The A/A spread here is 0.90–0.99, so threshold and approximate effects under
  about 10% are unreadable.
- **The per-row proxy of phase 2b put the range's saving at 2.5% of coordinates.** In the library it is about a fifth
  of exact k-NN's time on in-distribution queries. Likely reason: the library's coded levels decide the rows the range
  removes less cheaply than exact PCA coordinates would. That is an inference, not measured.

**Against the sketch** (`sketch_count.py`, the 9.65M fit, 200 image and 200 text queries).
- The sketch is r = 32 int8 principal coordinates, ranked by estimate + 3σ, its survivors at least
  `research/centre-codes`' D/K and every cluster of the exact answer.
- The table's cut is the one as built (β·hi + ρR, no centre score). Shares of clusters, k = 10:

| | image | text |
|---|---|---|
| left open by the table's cut alone | 95.1% | 100% |
| left open by the centre's bound alone (needs q·m̂) | 99.8% | 99.9% |
| the sketch's survivors | 4.8% | 23.0% |
| survivors the table's cut rules out | 0.02% | 0% |

- **The cut and the sketch do not stack.** The cut needs no centre score, so it could have been a free filter before
  the sketch. But it rules out only 5% of clusters, all of which the sketch drops too: it removes 0.02% of the sketch's
  survivors. With the timing (no cut: 1.01), the whole-cluster cut is worth nothing measurable, with or without a
  sketch.
- **What pays, the range, needs the exact centre score.** It works inside opened clusters only, which are the sketch's
  survivors, and those are scored in full anyway (the per-row read needs q·m too). So moving the centre stage to a
  sketch or a coded centre should keep the table's value, if every opened cluster still gets its exact score before
  its range is cut.
- **A scheme that left opened clusters at a coded score would lose it.** Phase 1's 8-bit centres kept 60–75% of the
  value, and 4-bit centres made the range worse than none.

## Storage and cost at scale

- **Storage at 8 bits.** With the 8-bit table and f32 p̂·m̂ (6·A·K bytes) and K = √N:

  | N | K | A = 1,024 | A = K |
  |---|---|---|---|
  | 10⁷ | 3,162 | 19 MB | 60 MB |
  | 10⁸ | 10,000 | 61 MB | 600 MB |
  | 10⁹ | 31,623 | 194 MB | 6 GB |

- **Where storage settles A.** On these results A = K is the better bound at every N tried. A = 1,024 gives up 11%, 14% and
  18% of the table's value at 1.93M, 4.82M and 9.65M. Storage, not value, is what decides A at 10⁹:
  - all centres at 8 bits is 6 GB against an index of about 500 GB of rows (1 bit a dimension at n = 512 is 64 GB);
  - 4,096 centre anchors would be 0.8 GB.
- **Query cost.** The query reads one row of each table: 6·K bytes, about 0.2 MB at 10⁹, which is small next to the
  K·n centre scores it already computes.
- **Build cost.** The build's GEMM is A·N·n multiply-adds. At 10⁹ rows and n = 512 that is 5·10¹⁴ with A = 1,024, and
  1.6·10¹⁶ with every centre: the same as one pass assigning every row to its cluster.

## Caveats

- **First pass only.** These are counted undecided rows after the first-pass bounds, not time and not the rows the
  library reads.
  - The library then refines undecided rows through the ladder. A table that decides rows the first ladder level would
    have decided anyway buys little.
  - Study B saw no time difference between 1,024 k-means anchors and all centres at 9.65M (±3%, at noise). Here the
    difference at 9.65M is 5 points of first-pass rows (with this study's fits). That the ladder absorbs it fits study
    B, but nothing here proves it.
- **One seed, own fits.** These are the study's own faiss fits, not the library's, at study B's rule.
- **No filters.** The plan's "nearest anchor among the clusters the query must decide" (`anc_among` under a filter)
  was not measured.
- **Fewer queries at the largest sizes.** 100 image queries at 4.82M and 9.65M, so the value is a mean over 100
  queries.
- **No BioCLIP.** Its text prompts need the BioCLIP-2 text tower, which was not set up here.

## What next

**Anchors are centres from here on.**
- An anchor that is a centre needs no search of its own: the query's q·m̂ for that cluster is β. So any subset of the
  centres, all of them included, is ranked at no cost beyond the q·m the cut already computes for every cluster.
- k-means anchors add A·n multiply-adds a query. Centre anchors now cost only the anchors of the visited clusters
  (`anc_among` with `cl_anc`). They still take their own f32 dot product rather than reusing `qms`.
- So the comparison of snapped with k-means anchors does not need its own arm. What remains is a storage choice: how
  many centres, and which subset of them when storage binds (k-means then snapped was the best subset tried).
- This holds while the query computes q·m for every cluster. Once the visit order pre-filters the cluster space
  (`research/visit-order/PLAN.md`), the anchor's q·m̂ is still free whenever its cluster passes the filter.

**Phase 2b is done** (above): about 2.5% of per-row coordinates at 9.65M.

**Next: phase 3, timed in the library,** narrowed by 2b. Built and ready to run on the timing machine:
- `BuildOptions::no_table` (CLI `--no-table`, `pyliminal.Index(..., no_table=True)`): no anchors and no table, every
  cluster cut from the centre's bound alone. Tested: answers equal brute force on every visible set and plan.
- The bench suite `anchors-10m`: three arms on one fit (every centre, 1,024 k-means anchors, no table), laion-p10-10m,
  100 text and 100 image queries, exact k-NN, threshold and approximate k-NN.
- `phase3.sh DATA CORE BUILD_CORES SEEDS` fits each seed, runs the suite and files the results in `results/phase3/`.
- Phase 2b predicts the arms within the machine's noise of each other.
- The 1,024-anchor arm now gets snapped centre anchors, since the library's `--anchors` and default make those.
  Phase 2b puts snapped and k-means anchors within about a point of per-row work.

**If phase 3 finds the arms within noise,** drop the table: it saves 16·A·K bytes (about 154 MB at 9.65M with every
centre), the build's product of every row with every anchor, and the anchor search, and the theory's §1.7 keeps
Lemma 1.7.2 (ii) as an option, not the default.

**If the saving is real, make the centres the anchors by default:**
- every centre, or the largest snapped subset storage allows;
- stored at 8 bits (`@q8` deficits keep 97% of the value at three-eighths of today's bytes);
- the anchor ranked from q·m.

**Dropped.** Query-sample anchors help in-distribution queries no more than centre anchors, and out-of-distribution
queries not at all.

**Theory.** Updated on 29 November 2026:
- chapter 1, §1.7: Remark 1.7.6 (the gain identity Δ = βD − L), the anchors and table size as built, and these
  measurements;
- chapter 4, §4.4: the table's size as built against 4K², and how its value scales;
- ledger rows 1.7.6, 1.bx, 1.by and 4.af; 1.j now notes that these measurements weigh against it.

The predictions P2 and P3 did not hold and are not in the theory.
