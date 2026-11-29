# Support-table anchors: a representative subset of the centres, plus anchors from known queries

A proposal and an experiment to run, written 2026-11-28 from a discussion with Joe. Nothing here is built.

## What the anchors do

For every cluster c and anchor a, the support table stores the largest and smallest a·x over c's rows (`hi.bin`,
`lo.bin`; `support_bounds` in `crates/liminal/src/v2/mod.rs`). A query q picks one anchor and writes
q = a + (q − a). Cluster c's best score is then at most its stored maximum for a, plus a bound on what (q − a) can
add over the cluster (`theory/04-cost-laws.md`, the support table; chapter 1, Proposition 1.7.1). A cluster whose cap
falls below what the query still needs is skipped whole. So the bound is as tight as the query is close to its
anchor. The anchors' job is to cover the directions queries come from. What matters is how dense that covering is,
not how many clusters there are, as `fit::anchors_for`'s documentation already says: "a fixed A keeps the table
K x A at any N".

## What the library does today

- **K ≤ 4,096 with no anchors in the fit:** the anchors are the K centre directions (`Index2::anc_centres`). The
  query finds its anchor from the q·m it already computes to order the clusters, so the search costs nothing extra.
  Under a filter it can pick the nearest anchor among the live clusters' own centres (`Prep2::anc_among`).
- **Otherwise** (`fit::anchors_of`): `image` anchors (default 1,024) are spherical k-means centroids of the centre
  directions. Optionally, k-means over text prompts adds `text_count` more (default 256). These anchors are not
  centres, so every query ranks all of them in f32, which costs A × n per query, before taking q·p in f64 for the
  best few.
- `v2::create` (the Rust build) always applies `image` = 1,024. The `fit.py` path used the centres up to 4,096
  clusters.

**Measured:** study B (`research/leaves/REPORT.md`, section "Anchors") compared 1,024 k-means anchors with the 4,095
centres at 9.65M on LAION. It used the same partition, three seeds, and paired ratios. Every query type was within
about ±3%: approximate image queries up to +3%, threshold queries −3%. So covering density past 1,024 anchors buys
nothing measurable there. What the k-means anchors do cost is the per-query f32 ranking, which centres do not need.

## The proposal

1. **Image anchors are a representative subset of the centres.** Run spherical k-means on the centre directions as
   now, snap each result to its nearest centre, and remove duplicates. Farthest-point sampling is the alternative to
   try if snapping loses coverage. When K ≤ A the subset is every centre, which is today's case. One rule then covers
   every N: the 4,096-cluster cap and the "default anchors past KK_MAX" special case (`default_anchors`,
   `kk_past_max`) go away.
   - Every anchor is a centre, so the anchor search reads the q·m the query already has. No f32 ranking is needed at
     any K.
   - The index records each anchor's cluster (A × u32) so the search can look up its q·m.
   - `anc_among`'s filtered choice keeps working where the live clusters' centres are anchors. For the rest, either
     map each cluster to its nearest anchor at build (K × u32), or fall back to all anchors. The experiment should
     measure which.
2. **Anchors from known queries, where present.** When the build has a query sample (the dual fit's optional
   `query_sample`, Joe's rule: fit to the data by default, queries optional), k-means over it gives the extra
   anchors, in place of separate prompts. These are not centres and keep the f32 ranking, but only over them: about
   256 × n, roughly 10 µs at 512 dimensions. They matter where queries differ from the data, as with LAION text
   queries, MS MARCO query embeddings and BioCLIP text prompts. The plumbing exists (`FitOptions::text_anchors`,
   `text_count`); it needs pointing at the query sample.

Nothing stored changes form except the new anchor-to-cluster map. The bounds stay sound for any anchor, so answers are
unchanged and only work and time move.

## The experiment

**Design:** paired, as study B. One partition per seed, three seeds, with the anchors written into the fit after
k-means, so the arms differ only in their anchors.

**Datasets:**
- LAION at 9.65M (`laion-9.65m`, image and text queries): K about 3,107 under today's by-N rule, plus a run at
  2,000 rows per cluster (K about 4,823) to cover K > 4,096.
- glove-100 at 1.18M (in-distribution, 100 dimensions).
- BioCLIP 768 (image and text queries).

**Arms:**
- **A0:** today's create default (1,024 k-means anchors).
- **A1:** all centres (only where K ≤ 4,096).
- **A2:** 1,024 snapped centres.
- **A3:** A2 plus 256 query-sample anchors (LAION, BioCLIP).
- **A4:** 256 snapped centres. This tests how few suffice.

**Measures, per query and per type** (approximate k-NN at recall 0.9 / 0.95 / 0.99, exact k-NN at k = 10, threshold
at 0.01% and 1%):
- the anchor search's time (`Stats::anc_us`, profile);
- clusters decided wholly in or out by the support bounds, and rows touched;
- end-to-end time at the recall targets, with ratios against A0 per seed and their geometric mean;
- for each query, 1 − q·a for its chosen anchor (how close the covering is), as a distribution per arm and query
  kind;
- under random-25% and region-25% filters as well as unfiltered, since the filtered anchor choice changes in A2.

**What would settle it:**
- A2 within ±2% of A0 on pruning, with the anchor search's time gone, makes the subset of centres the default.
- A3 measurably better than A2 on out-of-distribution query kinds makes query anchors the default when a sample is
  given.
- A4 close to A2 says the default A can drop.

## Pointers

- **Fit:** `crates/liminal/src/fit.rs`, `anchors_for` / `anchors_of` (~851, ~899), `write_anchors`, `make_anchors`.
- **Build:** `crates/liminal/src/v2/mod.rs`: `Anchors` (~200), `anchor_mhat` (~1459), `support_bounds` (~2308),
  `default_anchors` (~3054), `KK_MAX`.
- **Query:** `crates/liminal/src/v2/q.rs`, `Prep2::anc` / `anc_among` (~232), and the anchor search's cost in the
  planner (`anc_us`).
- **Coordinate with** the planner-prices work: branch `perf/planner-prices` has a work-in-progress change, "anchor by
  live clusters", in the same search.
- **Earlier anchor commits:** 0c45b9e10 (anchor ranking from q·m), 6b2e50fae (f32 ranking), 75b0a1f84 (default
  anchors past KK_MAX).
