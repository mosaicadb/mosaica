# What the support table's anchors are worth, and how they scale: plan

Written 2026-11-28 with Joe. Nothing here has been run. `PROPOSAL.md` beside this file is the design change that
prompted it (anchors as a subset of the centres, plus anchors from a query sample). This plan comes first: it asks
whether the support table earns its place at all, at what anchor count, and whether that count can stay fixed as N
grows. The proposal's arms become one phase of it (phase 3).

## The questions

1. **Value.** What does the support table decide that the centre's own bound does not, per query kind (in-distribution,
   out-of-distribution text), per query type (approximate, exact k-NN, threshold), as a function of the number of
   anchors A, from A = 0 upwards?
2. **Scaling.** Does a fixed A give the same value as N grows, so that the table stays K × A while K grows as √N? What
   do storage, build and query pay for it at 10⁸ to 10⁹ rows?

Study B (`research/leaves/REPORT.md`, "Anchors") compared 1,024 k-means anchors with the 4,095 centres at 9.65M and
found them within about ±3% end to end, which is at the machine's noise. It did not compare either with no table, and
it timed rather than counted. Neither question is answered yet.

## The bound as built, as a support function

Notation as in chapter 1, §1.7. For a cluster c with centre direction m̂ and stored key range [a_lo, a_hi] (widened by
δ_â), let

- h_c(u) = max over the rows x of c of u·x, the **support function** of the cluster's rows;
- Ω_c = { x : ‖x‖ ≤ R, a_lo ≤ x·m̂ ≤ a_hi }, the ball cut to the cluster's key band, which contains every row of c;
- cap_c(u) = h_{Ω_c}(u) = max over a in [a_lo, a_hi] of (u·m̂)a + ‖u_m‖√(R² − a²), its support function.

Both are support functions of convex sets, so both are sublinear: h(u + v) ≤ h(u) + h(v), h(λu) = λh(u) for λ ≥ 0.

For a query q, anchor p̂ and β = q·p̂ ≥ 0 (β < 0 is the same with −p̂ and `lo` in place of `hi`), write q_⊥ = q − βp̂ and
θ for the angle between q and p̂, so ‖q_⊥‖ = sin θ for a unit query. The cluster's upper bounds are then:

- **centre only** (Lemma 1.7.2 (i)): cap_c(q);
- **table** (Proposition 1.7.1 with Lemma 1.7.2 (ii)): β·h_c(p̂) + cap_c(q_⊥), where h_c(p̂) is the stored `hi`.

The table bound is the sublinearity h_c(q) ≤ h_c(βp̂) + h_c(q_⊥) with its first term read from the table and its second
bounded by the cap. So the anchors are samples of each cluster's support function, and the query interpolates from the
nearest sample. The index takes the smaller of the two bounds at each key value (`cut_params2`, `sorted_range2` in
`crates/liminal/src/v2/q.rs`, ~1248: `isect` of the two `sup_set`s), so the table can only help.

**The gain.** At the level of the cluster's maximum, the table's gain over the centre's bound is exactly

    Δ_c(q, p̂) = cap_c(q) − β·h_c(p̂) − cap_c(q_⊥) = β·D_c(p̂) − L_c(q, p̂),

where

- D_c(p̂) = cap_c(p̂) − h_c(p̂) ≥ 0 is the cluster's **deficit** along p̂: how far its rows fall short of filling the band
  in that direction (≥ 0 because c ⊂ Ω_c);
- L_c(q, p̂) = cap_c(βp̂) + cap_c(q_⊥) − cap_c(q) ≥ 0 is the **splitting loss** (≥ 0 by sublinearity of cap_c).

By sublinearity again, cap_c(βp̂) = cap_c(q − q_⊥) ≤ cap_c(q) + cap_c(−q_⊥), so

    L_c ≤ cap_c(q_⊥) + cap_c(−q_⊥) = sin θ · w_c(q̂_⊥),

with w_c(u) = cap_c(u) + cap_c(−u) the band's width in direction u. Hence Δ_c > 0 whenever

    tan θ < D_c(p̂) / w_c(q̂_⊥),

a ratio of the cluster's deficit to its width that does not involve N directly. [proved here, unrefereed; elementary]

**What this says.** The table's value for one query is set by two things:

- **Covering:** how close the query's nearest anchor is (θ). This depends on the query distribution and A, not on N.
- **Anisotropy:** how much the clusters fail to fill their bands (D/w). This depends on cluster shape. In high dimension
  a cluster's rows reach a random transverse direction only a fraction of the band's half-width, so D/w is large. The
  fraction plausibly grows with the clusters' effective dimension and falls slowly as clusters get more rows (more rows
  fill the band better). [conjecture]

This accounts for what is already measured:

- **Out-of-distribution (text) queries:** the table barely helps them (69.1% vs 75.3% of rows left at 1M,
  `theory/04-cost-laws.md`). θ to every image centre is large for them.
- **Study B:** densifying from 1,024 to 4,095 anchors bought nothing. θ shrinks only as about A^(−1/d) for a query
  distribution of covering dimension d, and d is large for CLIP embeddings.

## Predictions to test

- **P1 (covering).** For each query kind, the distribution of θ against A follows 1 − cos θ ∝ A^(−2/d_q), with d_q
  independent of N. Snapping k-means anchors to the nearest centre moves θ little. Query-sample anchors cut θ for
  out-of-distribution queries, and by how much depends on the spread of the queries.
- **P2 (value curve).** The share of the centre bound's slack the table removes, as a function of θ, is the same at
  every N, apart from a slow drift through D/w as clusters get more rows.
- **P3 (fixed A).** From P1 and P2: past some A\* set by d_q, more anchors buy nothing measurable, at any N.
- **P4 (costs).** Today's build stores `hi` and `lo` as f32 and `apm` (p̂·m̂) as f64, all A × K: 16·A·K bytes. With
  K = √N past 2.25M (study B's rule):

  | N | K | A = 256 | A = 1,024 | A = K |
  |---|---|---|---|---|
  | 10⁷ | 3,162 | 13 MB | 52 MB | 160 MB |
  | 10⁸ | 10,000 | 41 MB | 164 MB | 1.6 GB |
  | 10⁹ | 31,623 | 130 MB | 518 MB | 16 GB |

  - **Query:** reads one row of each table: 16·K bytes, about 0.5 MB at 10⁹.
  - **Build:** takes A·N·n multiply-adds, about 5·10¹⁴ at 10⁹, n = 512, A = 1,024.
  - **Theory chapters:** `theory/04-cost-laws.md` gives 4K² bytes and 2K a query, which is the table with centre
    anchors at f16. That needs reconciling with the build either way.

**A caveat on "free" anchor search.** Anchors that are centres are ranked free only while the query computes q·m for
every cluster. At 10⁹ that pass reads K·n values, 65 MB of f32 centres at n = 512. The visit-order plan
(`research/visit-order/PLAN.md`) already expects to pre-filter the cluster space there. Once it does, the anchor
subset's q·m is A·n of extra work again, as today's f32 ranking is. Phase 3 should record which regime each run is in.

## Precision: anchors, the table and the centres

Joe asked whether the anchors, and the centres, could be held in f16 or int8, or read with the deterministic and
randomised bounds the rows use. The bound above uses four numbers, and each has its own answer:

1. **Choosing the anchor.** Any anchor gives a sound bound. Only the chosen anchor's β = q·p̂ enters it, and that only
   through ρ_⊥ ≥ ‖q − βp̂‖, computed once per query. So the ranking of the anchors can be as coarse as we like (f16,
   int8, fewer bits). The only cost is the angle lost when the coarse ranking picks a worse anchor. The f64 recheck of
   the near-ties in `Prep2::anc_among` buys at most that angle. Phase 0 measures it (`covering.py`: θ to the anchor
   chosen from f16 and int8 copies).
2. **The stored extremes, `hi` and `lo`.** They can be rounded outward to any grid, at a cost of β times the step:
   - **On a fixed grid** of 2/255 over [−1, 1], the step is about 0.008, the size of the margins that matter.
   - **As deficits.** cap_c(p̂) is computable at query time from p̂·m̂ and the key range, so the table can store the
     deficit D_c(p̂) = cap_c(p̂) − hi_c(p̂) as a fraction of the band's width w_c(p̂), rounded down. The loss is then
     at most w_c/255 per bound, and the table is 2 bytes per (anchor, cluster) for `hi` and `lo`, plus p̂·m̂.
   - **Measured in phase 1:** arms `S@q8` (deficits) and `S@abs8` (fixed grid).
3. **p̂·m̂ (`apm`, f64 today).** With centre anchors it is the centres' Gram matrix, m̂_a·m̂_c. f32 with its error
   carried into q_⊥·m̂ would do, so `hi`, `lo` and `apm` would take 6·A·K bytes in place of 16·A·K.
4. **q·m̂ for every cluster.** Both bounds use it: the centre's directly, the table's through q_⊥·m̂ = q·m̂ − β p̂·m̂.
   This is the one that scales: K·n per query, 65 MB of f32 centres at 10⁹ rows and n = 512.
   - **Certified interval.** A coded centre gives q·m̂ only to within a certified interval: |q·m̂ − q·m̂_b| ≤ ‖m̂ − m̂_b‖
     for a unit q. Both bounds stay sound if they take their worst case over the interval. For a row with key a, that
     worst case is closed-form: the upper bound is largest at q·m̂ = a/R, the lower smallest at −a/R, each clipped to
     the interval (and likewise for q_⊥·m̂ with ρ_⊥ in place of 1).
   - **Refinement.** A cluster the coarse bound already decides needs no exact q·m̂. Only the clusters it leaves open
     do, and refining those recovers exactly the exact-centre decisions. So the share of clusters left open at b bits
     is the share of centres a two-stage read must take at full precision.
   - **Measured in phase 1:** arms `none#c8`, `none#c4` and `S#c8`, `S#c4`, centres coded at 8 and 4 bits a coordinate
     with one scale each.
   - **This is the rows' ladder applied to the centres.** The deterministic levels give exactly such certified
     intervals, block by block, so centres could be read as the rows are, stopping per cluster once the cluster is
     decided. The randomised levels would make the cluster cut hold with probability 1 − ε per cluster, with a union
     over the clusters a query decides: the same accounting as the rows (`research/eps0-deterministic/`), but over
     K ≈ √N clusters rather than N rows. Deterministic levels come first. A cascade over the centres belongs with the
     visit-order plan's pre-filtering of the cluster space (`research/visit-order/PLAN.md`). This study only counts
     how much a coarse first read would leave.

## Phases

### Phase 0: covering (offline, no index)

**Inputs:** for each dataset, a fit's centres and its queries (`prep.py`, `fit.py`):

- LAION, the scale-size suite's population (`laion-p10-*`: 0.48M in 0.96M in 1.93M in 4.82M in 9.65M rows, chosen as
  `bench/prep_scale.py` chooses them): 500 text queries (out of distribution) and 500 image queries of part 10
  (in distribution, outside the corpus);
- `arxiv-nomic-768-normalized` (VIBE; 768 dimensions, in distribution): the high-dimensional in-distribution set;
- `glove-100-angular`: 100 dimensions, a test of the pipeline and a low-dimensional contrast only. It is not
  representative of the embeddings the index is for, and nothing is concluded from it alone;
- `bioclip2-768` image and text queries, if its text prompts can be encoded here (they need the BioCLIP-2 text tower;
  `research/text-queries/`).

The fits are spherical k-means (faiss) at study B's rule, not the library's fit (`fit.py` says how they differ).

**Anchor sets,** for A ∈ {16, 64, 256, 1,024, 4,096, K} where A ≤ K:

- k-means of the centre directions (today's `fit::anchors_of`);
- the same snapped to the nearest centre, duplicates removed;
- farthest-point sampling of the centres;
- a uniform random subset of the centres (the control);
- k-means of a query sample, for 64 and 256 anchors. These are fitted on one half of each query set and evaluated on
  the other, so no query is its own anchor.

**Measures:**

- per query kind, the distribution of θ to the nearest anchor (median, 90th and 99th percentiles) against A;
- the fitted d_q (P1);
- the same with "nearest anchor among the clusters the query must decide", which is what `anc_among` uses under a
  filter.

**Cost:** numpy, minutes per dataset.

### Phase 1: counted value at one N

**Inputs:** the same datasets at about 1M rows (LAION as a 1M subsample with its own fit, as the sublinear study did),
and phase 0's anchor sets plus **A = 0**.

**Computed:** the rows' exact support functions in f64. For every (query, cluster), compute:

- cap_c(q);
- the table bound for each anchor set;
- h_c(q).

**Measures,** against the thresholds t of exact k-NN at k = 10 and 100, and of threshold queries at 0.01% and 1%:

- clusters decided wholly (in or out) by each bound;
- rows left undecided by the sorted range with and without the table (Lemma 1.7.4, emulated on the stored keys as
  `research/sublinear/zero.py` does);
- Δ_c, D_c and w_c per (query, cluster), and so the value against θ (P2) and the distribution of D/w;
- zero bound violations, checked against exact scores as in the sublinear study.

Counting, not timing, is the point: study B's effects sat at the machine's 1 to 2% noise.

**Output:** value against A, per query kind and type, from A = 0. The smallest A within 2% of the best counted value is
A\*.

### Phase 2: scaling

**Inputs:**

- the nested LAION sizes (0.48, 0.96, 1.93, 4.82 and 9.65M rows), each with its own fit at study B's rule
  (S = max(1,500, √N));
- the same at fixed S = 1,500, which separates growth in N from growth in cluster size.

**Arms:** A ∈ {64, 256, 1,024}, plus all centres where K ≤ 4,096. Phase 1's measures at each size.

**Tests:**

- whether value against θ holds still across N (P2);
- whether D/w drifts with the clusters' row count, and how fast;
- whether A\* stays fixed (P3).

**Extrapolation:** carry two readings of each trend to 10⁹, the fitted slope and the last doubling's, as
`research/sublinear/extrap.py` did.

### Phase 3: timed, in the library

This is the proposal's experiment, narrowed by phases 0 to 2. It is paired, as in study B: one partition per seed,
three seeds, with the anchors written into the fit after k-means (`fit::save_anchors`), so the arms differ only in
their anchors.

**Arms:**

| arm | anchors |
|---|---|
| T0 | today's create default: 1,024 k-means anchors |
| T1 | 1,024 snapped centres |
| T2 | A\* snapped centres |
| T3 | T2 plus 64 or 256 query-sample anchors, as phase 0 chose (LAION, BioCLIP) |
| T4 | no table |

**Datasets:** `laion-9.65m` and `bioclip2-768`. T4 needs a switch: the fit requires at least one anchor (`anchors_of`)
and the build writes the table whenever A > 0. Either add a build option that leaves the table out and the cut to the
centre's bound (as `norand` did for the randomised levels in `research/eps0-deterministic/`), or run A = 1 as a proxy
and say so.

**Measures,** as `PROPOSAL.md` lists:

- the anchor search's time (`anc_us`);
- clusters decided and rows touched;
- end-to-end time at recall 0.9 / 0.95 / 0.99, and for exact k = 10 and threshold queries;
- each run unfiltered and under random-25% and region-25% filters.

## What would settle it

- **The table's value.** Counted value at A\* clearly above zero on some query type (phase 1), with a measurable time
  saving against T4 (phase 3), keeps it. If T4 is within noise of T0 everywhere, the table is a candidate for removal,
  which saves 16·A·K bytes and the build's GEMM.
- **A default A.** A\* from phase 1, if it holds across N in phase 2, becomes the default, replacing the 1,024 that
  `v2::create` applies today.
- **Snapping.** T1 within ±2% of T0 makes centre anchors the default, as the proposal argues. Phase 0 should already
  show it, as a near-equal θ distribution.
- **Query-sample anchors.** T3 better than T2 on text queries, consistently across seeds, makes them the default when
  a sample is given.
- **The frame itself.** If value against θ does not collapse across N or across datasets, the support-function account
  above is missing something, and the report says what.

## Where it goes

- **Report:** this folder's `REPORT.md`, with the scripts and logs beside it, as the other studies.
- **Theory:** if the decomposition and the predictions hold, they go in as a note to chapter 1, §1.7 (the gain of the
  table over the centre's bound) and to `theory/04-cost-laws.md`'s support-table paragraph (anchor count against N,
  and the table's size as built).
