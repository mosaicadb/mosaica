# LIMINAL: the index as it stands

LIMINAL (A Level-wise Interval Membership Index for Nearness Above a Limit) answers one question exactly: given a query
vector q and a threshold t, which of the items a viewer may see have an inner product with q of at least t? It reads a
few bytes of most items and the full vector of a few, and it decides every item by a bound that holds for that item
alone. It also answers exact k-nearest-neighbour queries, and approximate k-NN and threshold queries that read fewer
clusters. The index described here is the library in `crates/liminal/` (package `liminal-index`) with the `liminal`
binary in `crates/liminal-cli/`, built with its default options. Where the code and a report disagree the code is
followed and the disagreement named.

Most figures come from one dataset. It is 999,000 BioCLIP-2 image embeddings in 768 dimensions, stored as
half-precision (f16) vectors of 1,536 bytes. Queries come in two kinds, and the distinction matters more than the
modality. In-distribution queries are held-out image embeddings, drawn from the same distribution as the data.
Out-of-distribution (OOD) queries are embeddings of species prompts from the model's text tower, searched against the
image embeddings, so they come from a different region of the space. OOD queries cost more for two reasons: they put
much of their weight in directions where the data varies little and the code is coarse, so each interval is wider for
the same bytes; and their similarities to the data are low and bunched, so many more items lie near any threshold.
Supplying a sample of expected queries at build, which the fit uses for the basis, addresses the first reason directly
(section 2.1). Every figure names the build and the machine it comes from. The builds differ in defaults that change
speed, so a figure from an older build is marked as such. The machines are a Ryzen 9 5900X (AVX2, no AVX-512) under
WSL2, timed on one pinned thread unless a figure says otherwise, and a 4-core Intel Xeon with AVX-512 in a container.

## 1. What it answers

A **row** is one stored vector, and each row belongs to one **entity**, the id that results are returned in. The build
refuses two rows of one entity, because the nearest-neighbour selection counts rows. A **viewer's visible set** is a
Roaring bitmap of entity ids, permuted into row order once per session (0.5 ms for a 1% set at 1M, 8–9 ms for 50%, on
an older build). Let S(t) = {x visible : q·x ≥ t}, evaluated exactly on the stored f16 vectors and the query rounded to
f16. "Exact" here means exact in that arithmetic, so the answers differ from a float64 brute force only by items whose
score lies within f16 rounding of t.

The **threshold query** returns R, a bitmap of entity ids. At build time the index draws random rotations from a public
seed ω, and the guarantee is over that draw alone: for any query, threshold and visible set chosen without knowledge of
ω,

    Pr over ω [ S(t) ⊆ R ⊆ S(t − d) ] ≥ 1 − ε,  with ε = 10⁻⁹.

The **tolerance** d is the caller's option and defaults to 0, in which case R = S(t). A positive d takes an item in once
its lower bound reaches t − d but still leaves it out only when its upper bound is below t, so every match is returned
and some items just below the threshold may be returned too. The **k-nearest-neighbour query** returns the k visible
entities with the largest q·x, exact with the same probability. The **approximate** queries (section 2.3) carry no such
guarantee: an approximate threshold answer is a subset of the exact one, and approximate k-NN returns items with their
exact scores but may miss some of the true k nearest.

Every decision about an item depends only on that item's stored data, the query and the threshold, so a result computed
over all rows and masked by a viewer's bitmap is the result that viewer would get directly, and one cached result can
serve every viewer. The guarantee spends ε over every row, so it uses **N**, the row count rounded up to a power of two
(2²⁰ at 999,000 rows), never a viewer's count. A cache must therefore drop its results when that power rises and must
not mix two powers in one result. Each item's budget is spent on one side only, so a result is valid for its own (query,
threshold), and reusing its intervals for another threshold or for k-NN needs the two-sided budget. The library has no
cache; every result carries the power (`Meta2::npow`) for one to use.

## 2. The pipeline

### 2.1 Build

`liminal --vectors V --index DIR create` (in the library `v2::create`) makes an index directory in one step and runs
no Python. It partitions the vectors into clusters (`crates/liminal/src/partition.rs`: spherical k-means as faiss's, on
a sample of 200 rows per centre, then every row to its nearest centre), fits the build parameters
(`crates/liminal/src/fit.rs`), encodes every item and saves the encoded index in `DIR/encoded`. Neither the partition
nor the fit holds the vectors in memory: both read them through a mapping, in chunks or cluster by cluster. `crates/liminal/tools/partition.py`
(with faiss) and `crates/liminal/tools/fit.py` stay as independent implementations whose output the build also takes.
`liminal --v2 --index DIR --rebuild` re-encodes an existing fit. On the Ryzen, `create` with the defaults took 65 s of
wall time on 1M BioCLIP-2, with a peak resident size of 3.5 GB (`create.log` of the measurement in section 4.1; the
peak counts mapped pages of the vectors).

**Clusters.** The fit normalises the vectors, pads them to a multiple of 32 dimensions and clusters them to
max(1,000, ⌊√N⌋) items per cluster on average (`fit::per_cluster_by_n`, `crates/liminal/src/fit.rs:67`): 1,000 up to
about 1M items, then √N (3,162 at 10M, 31,622 at 1B). At 999,000 rows that gives K = 999 clusters, of 7 to 4,489 rows
in the default build. `--per-cluster M` sets about M instead. Each centre m is stored at 8 bits per dimension, and the
residual r = x − m is taken against the stored centre, so q·x = q·m + q·r holds exactly. Within a cluster the rows are
sorted by a 16-bit **key**, x·m̂. Because the vectors have unit length the key gives each item's m·r and residual norm,
and from them a scale s that normalises the residual so that one code table serves every item of a group. The key's
error allowance includes the cluster's largest clamp excess (`Cl2::da`).

**Groups and the dual basis.** Clusters are grouped by k-means on their centre directions, into
min(round(N / (0.5 n²)), round(N / 50,000)) groups from 1 to K, so about half of n² items a group and at least about
50,000 (`Groups::ByN`, `crates/liminal/src/fit.rs`; `tools/rules.py` `groups_for`): 3 groups at 1M in 768 dimensions,
14 at 384, 20 at 128 (the second term caps low dimensions; 37 at 4.82M in 512). `--groups by-n-v1` gives the rule
without that cap (122 groups at 1M in 128) and `--groups by-k8` the rule of the older builds (at most 64 groups and 8
clusters a group on average; 64 groups at 1M). Each group gets a basis. The default is the **dual basis**, built from
the group's residual covariance and a covariance of query offsets estimated from 3,000 corpus items used as
pseudo-queries, each against 40 centres. In this basis the query-side coordinates V_qᵀq and the item-side coordinates
V_q⁻¹r are both uncorrelated, with equal variance on the two sides of each coordinate, the pair that
`research/groupings/REPORT.md` section 2.4 derives as minimising the expected width of the bound. On an older build it
read 9–30% fewer bytes for in-distribution queries and 6–10% fewer for OOD queries than a PCA basis
(`research/dual-basis-prototype/REPORT.md`); `--basis pca` gives the PCA basis. When the expected queries come from
another distribution, as text prompts do against image embeddings, `--query-sample` mixes a sample of them into the
query covariance, each side normalised by its trace, at weight 0.5 in the Rust fit and at `--query-weight` (0 to 0.5,
default 0.5) in `fit.py`. On the six-level build of `research/native-prototype/results/combined/s1/bytes_dual_vs_dualmix.log`
the text training prompts cut the bytes OOD queries read by a further 20–22% at answers of 1–75%. The sample is
optional and the default fit uses the data alone. Every bound holds for any basis, so the fit affects only cost. The
basis is stored in int8 with one scale per vector and the build encodes z = V_q⁻¹r for that int8 V_q, so
q·r = (V_qᵀq)·z + q·ε with |ε| ≤ e_inv|r|, and the query computes V_qᵀq exactly in integers. A **profile**, the mean
square of V_qᵀ(q − m) for 5,000 corpus items against their four nearest centres, weights the bit allocation of both
kinds of level.

**Deterministic levels.** Two levels end at 16 and 32 bytes per item (`DLV`, `crates/liminal/src/v2/mod.rs:228`).
`--dlv fit` builds the fit's six levels at 4, 8, 12, 16, 24 and 32 bytes, and `--dlv` any other schedule of one to six.
Each coordinate of z is coded additively, first as a tree field of depth 1, 2 or 4 on Gaussian centroids and then as
1-bit residual stages, and a greedy allocation gives each next bit to the coordinate with the largest profile-weighted
gain per bit, so the second level refines the first. A level's new bits are packed into self-contained 4-bit units and
stored in blocks of 32 items with transposed nibbles, so that a query scores a level by looking each unit up in a
16-entry table, the layout known as fast scan. Each item also stores, per level, a 4-bit code for the weighted norm of
the error the level leaves, rounded up on a grid of steps of 2^(1/16) (wider in the top codes), with code 15 escaping to
an exact float in a side table. That norm makes any code sound, because the unread part of the score is bounded by
weighted Cauchy–Schwarz, |Δ·e| ≤ ‖DΔ‖·‖D⁻¹e‖ for the level's weights D.

**Randomised levels.** Four further levels end at 56, 96, 160 and 256 bytes; above 768 dimensions the schedule continues
in steps of 1.6×, capped at 40% of the f16 vector. They code the error the 32-byte prefix leaves, weighted by the
profile, ordered by importance and split into four blocks at 1/8, 7/24 and 5/8 of n (96, 128, 256 and 288 coordinates at
n = 768). Each block has its own Haar-random rotation drawn from ω and shared by every group. Each rotated coordinate is
coded as a nested binary expansion, and a block's rate only rises from one level to the next, so each level adds bits to
the previous one. Because the rotation is random, the estimate's error in a coded block is A·u, where A = |y| tan φ is a
scale the item stores and u is uniform on the sphere orthogonal to y and independent of A (Lemma 8 of
`research/proofcheck/CONSOLIDATED_PROOFS.md`). The randomised bounds rest on that law alone, and it holds for any data.

**Stored scalars.** The first randomised level stores |y| per block in 8 bits, and each rise of a block stores the
estimator's scale κ in 4 or 8 bits and tan φ in 4 bits. The grids are calibrated on up to 8,192 items of each group,
spread over up to 256 of its clusters, fitted to round up with the least excess, and decoded with byte permutes. A scale
that is too large only widens the bound (R1 of `research/design-studies/bounds3/REPORT.txt`), so the encoder rounds up
against the stored grids, and the build asserts for every item, level and block that the decoded |y| and tan φ are at
least the true values. Values off the grids escape to exact floats: 39,436 of them in the default build at 1M (6
deterministic norms, 3,085 |y|, 11,591 κ and 24,754 tan φ).

**Support table, centre tables and certificate.** The cluster cut (section 2.2) needs, for each (anchor, cluster)
pair, the exact extremes of anchor·x over the cluster, rounded outward. The anchors are the fit's `anchors.npy`: by
default 1,024 k-means centres of the centre directions, plus `--text-count` centres of prompts given with
`--text-anchors`. When the default would be at least K centre directions and no prompts are given, as at 1M, the fit
writes no `anchors.npy` and every centre direction is an anchor, a K × K table; past `KK_MAX` = 4,096 clusters the build
takes the default anchors. The table is computed while each cluster is encoded and mapped at open. The build also stores
each cluster's centre tables, the query-independent part of every level's lookup tables. The fit takes the randomised
constant for the index's block layout from a shipped table of certificates (`crates/liminal/src/certs_table.json`), or
else certifies it within `--cert-time` (600 s by default; `crates/liminal/src/certify.rs`, the method of
`crates/liminal/tools/certify.py`), and writes it to `meta.json` (section 3).

**Approximate state.** For the approximate queries the build also stores, per cluster, its RMS radius and its 16 main
directions about the centre in int8 with their variances, computed by subspace iteration on up to 4,096 of its rows
(`crates/liminal/src/v2/order.rs`), and per cluster and deterministic level the small forms from which a query predicts
the spread of a row's error at that level (`crates/liminal/src/v2/wrule.rs`).

**Saving and opening.** The build writes the encoded index into `DIR/encoded` (`v2::saved_dir`): the codes and
scalars per level, keys, row maps, escapes, per-cluster records, support table, approximate state and the f16 vectors in
index row order (`crates/liminal/src/v2/store.rs`). `v2::open` maps the per-row arrays and the vectors, reads the fit's
parameters and the per-cluster records, and encodes nothing. A missing index, or one whose key no longer matches the fit,
the build options or the library, is an error that says to rebuild. For the exact queries the open times only the re-pack
thresholds (0.04 s): on the Ryzen the default 1M index opened in 0.31 s with 81 MB of anonymous memory. `ddec`, which
deterministic levels decide threshold queries, is an open-time option and defaults to all of them; a level that does
not decide still reads its codes. The approximate mode's cost constants are timed once per machine and index and cached
in the index directory (`compute-constants.txt`).

### 2.2 Query

```mermaid
flowchart TD
  A[Round q to f16] --> V{Scan priced below the anchor search and every cluster's floor?}
  V -->|yes| S[Scan the visible rows' f16 vectors]
  V -->|no| B[Nearest anchor; support table takes in or skips whole clusters]
  B --> P{Open cluster: its rows priced below its cut and the path after it?}
  P -->|yes| D[Score its visible rows from their f16 vectors]
  P -->|no| C[Sorted range on the key]
  C --> G[Group setup: exact int8 basis product, rotations]
  G --> H[Cluster setup and per-level tables]
  H --> L[Levels at 16 and 32 B: integer decisions]
  L --> R[Levels 56 to 256 B: randomised bounds]
  R --> F[Full vectors for the undecided]
  F --> Z[Rows to entity ids in a Roaring bitmap]
  D --> Z
  S --> Z
```

*The exact threshold query with the vectors in memory. Each arrow carries only the items still undecided; an item
leaves as soon as it is decided, to the result if it matches.*

**Planner.** The planner prices each path in microseconds and takes the cheapest (`plan2_priced`,
`crates/liminal/src/v2/q.rs`): a scan of the visible rows, or per cluster the support table's verdict, its visible rows
scored directly, or its cut followed by the index path or by its candidates' stored vectors. Before anything is read it
scans when the scan costs no more than the anchor search (exact k-NN: its seed) with every cluster holding a visible row
at the cheaper of its rows and its cut. Otherwise, when the support table leaves at least 64 clusters open, a sample of one in eight is cut first: the share of their
visible rows the cut leaves stands in for the rest, so a query whose cut leaves most rows (out of distribution, or a
visible set far from it) is priced as such and an in-distribution one is not. In memory the prices are constants timed
on the index and cached with it (`adaptive::Measured`, shared with the approximate queries, given as `Plan::cost`): the
exact query's cut, its cluster run on the index path as `run_planned` runs it, a scan of a visible set held in the
cache (priced so when the set fits in half the last-level cache), the anchor search and the seed; or fixed ones
measured on 1M BioCLIP-2 (`adaptive::FIXED`) when none are given; with the vectors on file and their reads
priced, fixed compute costs and disk constants timed once per machine and device.

**Cut and sorted range.** The query is rounded to f16 and its nearest anchor p̂ found, giving β = q·p̂ and the norm ρ of
the rest of q. For every cluster holding a visible item, β times the stored extremes, plus or minus ρ times the largest
item norm, bounds every q·x in the cluster, so a cluster wholly above t is taken in and one wholly below skipped,
unread. In each remaining cluster the query computes q·m and bounds each item from its key alone. The items this decides
lie at the two ends of the sort order, which is a proved property of the bound, so the undecided items form one
contiguous range found by binary search, with certain matches above it and certain non-matches below. The visible rows
in the range are the cluster's **candidates**. In the default build at a 1% answer they are 21% of items for
in-distribution queries and 96% for OOD queries, whose scores are spread less widely (section 4.1).

**Group and cluster setup.** For each group on the index path the query computes V_qᵀq exactly, as int8 basis entries
times the query split into two 13-bit halves, summed in 32-bit integers and rounded once, and then rotates its weights
for the randomised blocks. Per opened cluster the query subtracts a multiple α of the centre from its weights, which
shrinks the weighted query norm that every deterministic bound multiplies. Tables are built only for the (cluster,
level) pairs some survivor reaches, by combining the group's float tables with the stored centre tables and quantising
to 16 bits with outward rounding and a bound on the rounding error.

**Deterministic levels.** Each candidate's key gives its scale and m·r, and from them integer thresholds for "in" and
"out"; per (cluster, level) the query tabulates the margin for each of the 15 norm codes. A level then decodes 32 items
at a time with byte shuffles and 16-bit additions and compares integer sums with thresholds, so no floating-point bound
is evaluated per item. Verify mode recomputes every such decision in float64.

**Randomised levels.** A survivor's estimate is a constant part, fixed at the first randomised level, plus κ_j times the
decoded sum of each coded block j, evaluated in f32 with its rounding covered. Its half-width is

    h = (c_ℓ · sd + deterministic terms) · (1 + 10⁻⁶),  sd² = Σ_j (|y_j| tan φ_j ‖Δ_j‖)² / d_j,

where d_j is the block's size less one, ‖Δ_j‖ the query's weight norm in the block and c_ℓ the constant of section 3.
The deterministic terms cover the 32-byte prefix's error, table and κ rounding, floating-point evaluation, the f32 copy
of the rotations and, for a block not yet coded, |y_j|·‖Δ_j‖ by Cauchy–Schwarz. An item is in when its lower bound
reaches t and out when its upper bound is below t.

**Re-pack and compaction.** Survivors move between levels as a structure of arrays. After each level the query compacts
only the arrays a later level reads, and it re-packs survivors into dense blocks of 32 when occupancy falls below a
threshold timed per level at open.

**Full vectors and result.** Items still undecided after 256 bytes are scored from their f16 vector in float32, with an
exact integer product only when the float score lies within its rounding bound of t; a full vector cost about 104 ns
on an older build. Accepted rows are mapped to entity ids and gathered into a Roaring bitmap.

**k-nearest neighbours.** The exact k-NN query (`knn2`, `crates/liminal/src/v2/q.rs`) scans the visible rows first
when the scan is priced no higher than the seed with every cluster at the cheaper of its rows and its cut. Otherwise a
seed gives a k-th best score τ₁, and the threshold query runs at τ₁, its planner free to scan after the sample. With the
vectors in memory the seed scores the visible rows of the clusters with the largest centre score (whole clusters, until
1,024 or 4k rows are read) and takes their k-th best less twice the f32 products' error bound (`seed_rows`); with priced
disk reads, or without stored vectors, it reads the 16-byte first level of up to 2,000 visible items in the 64 clusters
with the largest support-table bound and scores the best 2k + 8 of them exactly (`seed2`). The selection then
drops a candidate when at least k others have a lower bound above its upper bound, certifies one when at most k − 1
others have an upper bound at or above its lower bound, and refines the rest a level at a time. Both counts exclude the
candidate itself, which keeps the selection exact when only one side of each interval is guaranteed (R6 of
`research/design-studies/bounds3/REPORT.txt`).

### 2.3 Approximate queries

The approximate queries take one knob, ψ ≥ 0 (`PSI` = 4.5 by default, `crates/liminal/src/v2/adaptive.rs:80`), and
ψ = ∞ is the exact query. Each cluster holding a visible row has a centre score μ_c and a spread σ_c(q) = √(qᵀS_c q) of
its rows' scores along the query, S_c taken from the cluster's 16 stored directions and an isotropic rest. Chapter 6,
§6.8 of `theory/06-approximate.md` describes the reader as built and what was measured for it.

**k-NN.** The query reads clusters in decreasing μ_c + (δ + 3ρ)σ_c(q), where δ and ρ are the mean and spread of
z = (s − μ_c)/σ_c over the rows of every cluster read directly so far (0 and 1 until two rows are scored), so the order
corrects itself when the visible set favours one part of each cluster. The order does not depend on ψ. A stream keyed
by a stand-in for σ_c, from the pooled within-cluster covariance (its keys counting-sorted into buckets, a bucket
sorted when reached: the order of a heap over every key), feeds a window of the next 8 clusters whose σ_c is
computed; the query reads the window's cluster of largest key and stops when the window's largest
μ_c + (δ + ψρ)σ_c is below the running k-th best. The stop is a heuristic: a cluster not yet priced may still reach the
k-th best. **One-price stop.** Where the index stores a calibration made from at
least 500 example queries (`Index.calibrate_one_price`; `v2::oneprice`), k-NN stops by it instead: a plug-in k-th
score τ̂ is solved from the normal tails of the clusters priced first, and the query reads every cluster with
(τ̂ − μ_c)/σ_c ≤ γ, one γ per target recall chosen on the example queries along with the in-cluster width. A
calibration always spans a range of k (by default 1 to 1,000: γ and the level width stored at 1, 3, 10, 30, 100, 300
and 1,000 and read linearly in ln k), and every k in it, the calibration's own included, reads the same way. Under a
visible set spread over the clusters like a random draw, with enough visible rows a cluster, the stop reads at the
effective k = k N / N_vis. Everything else takes the stop above, and the query's info says why (`fallback`):
"switched off", "no calibration", "empty calibration", "too few queries", "no k range" (a calibration of a single k,
or one stored before calibrations kept their k: never used, and warned of when loaded), "visible set clustered",
"visible set sparse", "k out of range" (k, or the effective k, outside the stored range), "visible rows skewed" (the
visible rows sit low in the first cluster read) (`theory/program/less-work/impl/filt2-onestop/RESULTS.md`).
Measured at recall 0.95 it took 0.78–0.95 of the other stop's time, 0.60–0.84 at 0.99
(`theory/program/less-work/impl/item4-onestop/RESULTS.md`). Each cluster is read directly from its stored vectors or on the index path, whichever the cost constants
timed at open price lower. On the index path the deterministic levels read at a width predicted from the stored forms,
and the rows they leave are scored from their stored vectors, unless a gate sends them through the randomised levels
first because the vectors they would spare cost more. A group's setup is bought once the savings its directly read
clusters forwent reach its cost.

**Threshold.** The approximate threshold query reads, exactly, the clusters whose μ_c + ψσ_c reaches t, after the
support table has dropped those wholly below t and taken in those wholly above. It decides first from the bounds
√(least variance)·‖q‖ ≤ σ_c ≤ √(largest variance)·‖q‖ and computes σ_c only for the clusters these leave open. On a
visible set where the exact query scans first, it is the exact query from the start.

## 3. The guarantee

The cut, the sorted range, the deterministic levels and the full-vector decisions are proved bounds with their rounding
covered, so they are never wrong. A randomised decision is wrong only when an estimate's error falls outside its
half-width on the side that misleads: a match is lost only through a failed upper bound and a non-match admitted only
through a failed lower bound. The index therefore spends δ = ε/(N·L) on one side of each (item, level) event, with L = 4
randomised levels, and the union bound over N·L events gives 1 − ε. The union cannot usefully be shortened, because one
item's errors at successive levels correlate only 0.45–0.47 and two levels almost never fail together (R7).

The constant c_ℓ is the quantile at δ of X = Σ_j a_j U_j, where U_j is one coordinate of a uniform unit vector in d_j
dimensions and the scales a_j are unknown. For one coded block the tail of U is an incomplete beta function, and c is
its exact quantile scaled by √d. For several blocks `crates/liminal/src/v2/tail.rs` takes the smallest of three bounds
valid over all scales: the certificate in `meta.json`, a closed form from convex order against one sphere of Σd_j
dimensions (R4), and Chernoff's bound with each coordinate's exact moment generating function. A certificate covers
every subset of its blocks and every budget at least as loose as its own. At 1M, ln(1/δ) = ln(2²⁰ · 4 / 10⁻⁹) = 35.97,
and the build log lists three sets of coded blocks:

| Level | Blocks coded (d_j) | c_ℓ | Source |
|---|---|---|---|
| 56 B | block 0 (95) | 6.931 | exact tail of one sphere coordinate |
| 96 B and 160 B | blocks 0–2 (95, 127, 255) | 7.963 | the four-block certificate, which covers its subsets |
| 256 B | all four (95, 127, 255, 287) | 7.963 | certificate |

The sub-Gaussian constant at the same budget would be 8.482. The certified value rests on four results in
`research/design-studies/bounds3/REPORT.txt`. Lemma 8 gives each block's error law and, because each block has its own
rotation, the independence of blocks. R1 shows the tail is non-decreasing in every scale, so rounded-up scalars are
covered. R3 reduces the worst case over scales to a grid computation whose every approximation errs on the safe side. R6
proves the one-sided budget for threshold queries and for the k-NN counts above. The referee
(`research/design-studies/bounds3/referee/REFEREE.txt`) found nothing unsound and computed the exact worst cases
independently, 0.008–0.009 below each certified value; the certified figures are floating-point computations, not
interval-verified. The bit rates are designed with a fixed constant (`CSG`), so the stored code does not depend on N.
Chapters 1 and 3 of `theory/` hold the proofs of the floating-point allowances as built and the conditions the code does
not yet assert (`design/roadmap.md`, "Soundness").

On a 50k index of an older build (N = 2¹⁶, constants 6.724 and 7.639), 200 item and 200 OOD queries at seven answer
sizes and four filtered visible sets gave no wrong item, no violation in 42.2 million interval checks, exact k-NN
throughout, and a largest randomised error of 5.47 standard deviations against a constant of 7.64. At 1M, `verify` on
an index of two deterministic levels, 500 clusters and 64 groups (`research/native-prototype/REPORT_BUILD.md`, "Final
gates of batch 4") found no wrong item over 80 queries at seven answer sizes and four filtered sets, no violation in 924
million interval checks and no k-NN mismatch. The comparison of section 6 checked every exact answer on eight datasets
against brute force and found none wrong beyond f16 rounding. `verify` on the default 1M build is owed.

## 4. Speed at 1M, one thread

### 4.1 End to end

The default build (`create` at commit fdbae778a: 999 clusters, 3 groups, deterministic levels at 16 and 32 B) was timed
on the Ryzen on 27 November 2026 with `liminal --v2 --index DIR e2e --nq 20 --runs 3 --sizes 0.01,0.5 --threads 1 --pin 7
--no-approx`, against 20 in-distribution and 20 OOD queries; the logs are outside the repository, in that session's
`vexact-data/funnel-c1m/`. Each time is
the median over three runs of the median over the queries, with the range over runs. Bytes are read per item of N and
include full vectors, so 15.4 B/item is 1% of the f16 data. "Touched" is the share of rows entering the first level and
"full" the share whose full vector is read.

| Answer | Queries | ms (min..max) | B/item | Touched | Full |
|---|---|---|---|---|---|
| 1% | in-distribution | 3.98 (3.86..4.12) | 14.1 | 0.214 | 0.23% |
| 1% | OOD | 23.35 (23.2..23.4) | 80.4 | 0.956 | 0.78% |
| 50% | in-distribution | 53.8 (53.4..54.4) | 315.9 | 0.977 | 10.1% |
| 50% | OOD | 57.0 (56.9..57.7) | 367.6 | 1.000 | 12.4% |

The planner scanned no query; about 4 clusters a query were scored directly and the rest ran on the index path. A
plain f16 scan of every row (`--plan scan`) took 87.7 ms for in-distribution and 86.7 ms for OOD queries, timed at the
1% answer only. Against it the index is 22 times faster for in-distribution queries at 1% and 3.7 times for OOD queries,
and 1.5–1.6 times at 50%. Large answers cost nearly as much as a scan because almost every item must be read deep
enough to be decided:

| Share of rows entering | 16 B | 32 B | 56 B | 96 B | 160 B | 256 B | full vector |
|---|---|---|---|---|---|---|---|
| in-distribution 1% | 0.214 | 0.113 | 0.067 | 0.035 | 0.012 | 0.005 | 0.002 |
| in-distribution 50% | 0.977 | 0.965 | 0.944 | 0.867 | 0.536 | 0.256 | 0.101 |
| OOD 1% | 0.956 | 0.747 | 0.594 | 0.343 | 0.071 | 0.020 | 0.008 |
| OOD 50% | 0.999 | 0.997 | 0.991 | 0.950 | 0.622 | 0.301 | 0.124 |

OOD queries cost more at small answers because their scores are concentrated: at 1%, 96% of items enter the first
level and 59% reach the first randomised level, against 21% and 7% for in-distribution queries.

Other answer sizes have been timed only on an older build: six deterministic levels at 4–32 B, 1,000 items per cluster,
64 groups, and a planner that timed its constants (the final build of `research/native-prototype/REPORT_CONST.md`, the
same machine, queries and protocol, cores shared with another benchmark, about ±5% noise). They are owed a rerun on the
default build, with the same `e2e` command and `--sizes 0.0001,0.001,0.1,0.75`.

| Answer (older build) | In-dist ms | In-dist B/item | In-dist full | OOD ms | OOD B/item | OOD full |
|---|---|---|---|---|---|---|
| 0.01% | 2.48 | 2.9 | 0.11% | 20.2 | 20.6 | 0.55% |
| 0.1% | 3.51 | 5.8 | 0.24% | 23.6 | 26.1 | 0.40% |
| 1% | 8.06 | 18.6 | 0.71% | 39.6 | 67.0 | 0.78% |
| 10% | 53.2 | 133.2 | 2.85% | 61.1 | 184.5 | 4.80% |
| 50% | 72.9 | 276.2 | 8.43% | 80.6 | 322.8 | 10.38% |
| 75% | 69.0 | 238.9 | 6.82% | 75.5 | 282.2 | 8.49% |

Exact k-NN on the default build has not been timed at 1M BioCLIP-2. The comparison of section 6 times it on a build of
500 clusters and 64 groups.

### 4.2 Where the time goes

No phase breakdown of the default build exists; it is owed, from `e2e` with the profiled breakdown (`breakdown2` in
`crates/liminal-cli/src/run2.rs`) on the default 1M index. The newest, `research/native-prototype/results/system/bd_p2c.out`,
comes from the build of `research/native-prototype/REPORT_BOUNDS.md`: six deterministic levels, 999 clusters, 64
groups, constants 7.413 and 9.086 at N = 10⁹. The wall time is the best of two unprofiled runs, and the phases come from
a third, profiled run whose time stamps add their own cost, mostly to "level other". Times are ms per query, means over
20 queries.

| Phase (older build) | In-dist 1% | In-dist 50% | OOD 1% | OOD 50% |
|---|---|---|---|---|
| Wall, unprofiled | 7.70 | 75.75 | 40.06 | 79.77 |
| Wall, profiled | 12.79 | 87.69 | 47.97 | 93.34 |
| Query setup: anchor, cut, basis products, group post-processing, rotations | 3.76 | 6.66 | 6.64 | 6.41 |
| Cluster setup and per-level setup | 1.20 | 3.71 | 3.64 | 3.75 |
| Tables | 0.86 | 6.11 | 4.84 | 6.29 |
| Candidate init (key to scale, integer thresholds) | 0.66 | 3.03 | 2.79 | 3.08 |
| Level decode | 1.24 | 18.23 | 7.36 | 19.55 |
| Bounds and decisions | 1.19 | 21.23 | 8.23 | 22.66 |
| of which randomised scalars' decode | 0.58 | 10.78 | 4.20 | 11.61 |
| Re-pack and compaction | 1.66 | 9.14 | 7.97 | 8.90 |
| Level other (mostly profiler stamps) | 0.84 | 6.73 | 4.39 | 7.27 |
| Full vectors | 0.86 | 10.90 | 1.11 | 13.54 |
| Result bitmap | 0.13 | 0.58 | 0.16 | 0.57 |
| Other (bookkeeping, merge, unattributed) | 0.36 | 1.36 | 0.85 | 1.31 |
| Bytes read per item | 19.1 | 301.1 | 69.9 | 352.6 |
| Wrong items against brute force | 0 | 0 | 0 | 0 |

In that build a query's fixed cost was 6–7 ms once most groups were open: about 3 ms for the 37.7 MB of int8 basis
products of 64 groups, 1.8–1.9 ms for the cut, which reads 6 MB of float64 centres, and 0.8 ms for the rotations. The
default build has 3 groups, whose int8 bases take 1.8 MB, so its fixed cost has a different make-up, not yet measured.
At large answers the work per item dominated: decode, bounds and decisions together took 39–42 ms, nearly half of the
profiled time, decode was bound by the bytes read, and half of the bounds time was decoding the randomised scalars.

## 5. Memory

The per-item figures are the default build's stored bytes per item, cumulative by level as its build log gives them;
the fixed parts are computed from the structure sizes in `crates/liminal/src/v2/` and were not measured separately.

| Part | Per item | At 1M |
|---|---|---|
| Key and the deterministic levels at 16 and 32 B, codes and norm codes | 35.0 B | 35 MB |
| First randomised level (24 B of code, 5.5 B of scalars) | 29.5 B | 29 MB |
| Levels at 96, 160 and 256 B, codes and scalars | 211.0 B | 211 MB |
| Row-to-entity and entity-to-row ids | 8 B | 8 MB |
| Full f16 vectors | 1,536 B | 1.43 GiB |
| int8 bases, 3 groups of 768 × 768 | | 1.8 MB |
| Support table (K × K, f32 extremes) and anchor products (f64) | | 16 MB |
| Approximate state: radii and 16 int8 directions a cluster (16n + 136 bytes), level-width forms | | 15 MB |
| Centre tables, per-cluster records, centres, rotations (0.7 MB), escapes | | not recomputed for this build |

Codes and scalars take 0.26 GiB, a sixth of the vectors, and a saved 1M index takes about 1.8 GB on disk
(`research/native-prototype/REPORT_BUILD.md`). An opened index maps the per-row arrays and the vectors from its files
rather than holding them on the heap: the default 1M index held 81 MB of anonymous memory after the open. Whatever is
not resident is read from the page cache or the device as queries touch it.

The share of a query's items that reads each part decides what must be resident. Every query reads the fixed parts of
the groups and clusters it opens. The first level is read by 21% to 100% of items in the four cells of section 4.1,
while the 256-byte level is entered by 0.5% to 30% and full vectors by 0.2% to 12%, so the deep levels and the vectors
are the parts that can stay on disk, where each level is already stored contiguously per cluster. With the vectors on
file and their reads priced, the planner switches to its cost model (section 2.2). A comparison under a memory cap was
run on an older build (`research/early-benchmarks/threshold-db/REPORT_CAPPED.md`); a run with the current planner is
owed (`design/roadmap.md`).

## 6. Against other systems

`bench/results/compare/REPORT.md` compares the library with exact and approximate systems on eight datasets of 0.5M to
1.34M rows in 100 to 2,048 dimensions, unfiltered and under random and region visible sets of 1% and 25%, on the Ryzen, one
pinned thread, recorded 23 November 2026. Its LIMINAL index differs from the default build in clusters and groups: each
was fitted by `fit.py` with the rules of that date (500 clusters and 64 groups at 1M BioCLIP-2) and, on the
out-of-distribution sets, with the learn sample as query sample, then built with two deterministic levels. Its BioCLIP-2
set is 999,950 rows with 50 held-out image and 100 text queries; times are medians over queries in ms.

| BioCLIP-2, one thread | LIMINAL | faiss flat (f32) | faiss flat over a compacted copy | faiss Panorama |
|---|---|---|---|---|
| exact k-NN, k = 10, unfiltered | 9.96 | 110 | | 27.5 |
| threshold, 0.01% answer | 10.6 | 109 | | 25.4 |
| threshold, 1% answer | 20.8 | 109 | | 44.2 |
| threshold, 10% answer | 36.8 | 110 | | 84.4 |
| exact k-NN, k = 10, random 1% visible | 0.722 | 4.41 | 0.891 | 2.71 |
| threshold, 1% of a random 1% visible set | 0.791 | 4.69 | 0.891 | 2.95 |

- **Exact queries.** Unfiltered, LIMINAL is the fastest exact method on every dataset but GloVe-100 at a 10% answer,
  where faiss flat takes 23.6 ms against its 31.0. Under 1% visible sets it beats faiss over a compacted copy of the
  visible rows on BioCLIP-2, arxiv, iNaturalist and yahoo, and on landmark in three of four cells. The compacted copy
  is faster on LAION-512 in three of four cells and on GloVe-100 and SIFT-128 about twice as fast. At 25% visible it
  is faster on GloVe in every cell, and for threshold queries under the random set on LAION, SIFT and yahoo.
- **Approximate k-NN.** Unfiltered, the fastest other system (pynndescent or glass, and on GloVe at recall 0.9–0.95
  faiss IVF-PQ fast scan) is faster than LIMINAL at every recall on every dataset; on BioCLIP-2 LIMINAL takes 0.374 ms at recall 0.9 against faiss HNSW's 0.300 and 1.03 ms at
  0.99 against HNSW's 69.9 (pynndescent 0.128 and 0.897). At the default ψ = 4.5 it reaches recall 0.895 there in 0.303
  ms. Under 1% visible sets, random or region, it is faster than every other system at every recall on all eight
  datasets, by 2.4 to 32 times over the fastest of them; on BioCLIP-2 it takes 0.074 ms at recall 0.9 under random 1%
  against faiss IVF-Panorama's 0.458 and HNSW's 1.4.

Every exact answer of LIMINAL in that report is exact or within f16 rounding. The rows of the default build are owed: the
compare suite rerun for LIMINAL alone, with a fit by the current rules.

## 7. Known limits and open items

**Small and low-dimensional visible sets.** Where a compacted copy of the visible rows is cheap to scan, as on GloVe-100
and SIFT-128 at 1% visible, faiss over that copy is faster (section 6). Small, cache-warm genus sets are 1.28–1.96
times slower than a plain scan on an older build (`design/roadmap.md`, "Exact path"). A packed scan of the visible rows
(`pscan`) is built and off by default.

**The cluster and group rules.** The cluster size max(1,000, √N) comes from the time-optimal sizes for approximate
k-NN on LAION at 0.96M to 9.65M rows and GloVe at 0.1M to 1.18M (`research/leaves/REPORT.md`, studies B and C); exact
and threshold queries prefer fewer, larger clusters and pay 6 to 20% for it at about 1M. The rule is untested above
9.65M rows. The group rule gives 3 groups at 1M BioCLIP-2, and the default build with it has been timed only at the
1% and 50% answers of section 4.1. Above about 170M items some clusters pass 65,536 rows; positions inside a cluster
are 32-bit, so they are indexed as any other (an earlier note of a 16-bit limit described a prototype).

**Crashes.** One run on an older build segfaulted in the timing loop for OOD queries with a fifth randomised level at
384 B and the since-deleted `bail` option; seven reruns, three with guard pages and bounds assertions, and an
AddressSanitizer build at 50k and 1M were clean. Exact and threshold queries also segfaulted in `v2::q::run_cluster` in
study B of `research/leaves/REPORT.md` (4.82M and 9.65M LAION, two library revisions), with the survivor state's headers
overwritten; debug builds, a standalone binary and AddressSanitizer did not reproduce it. The cause of either is
unknown and may be the machine's overclock.

**Not measured.** The default build has not been measured above 1M rows, on any dataset but BioCLIP-2, at any dimension
but 768, under a memory cap or behind a cache; an older build was measured up to 9.65M LAION rows
(`bench/results/scale-size/REPORT.md`) and on eight datasets (section 6). There is no write path: inserts, deletes and
suppressions are designed in `research/origins/DESIGN.md` section 4 and not built.

**Built and off.** Several paths are built and off by default, among them the norm sort of `research/origins/DESIGN.md`
section 9 (`--nusort`) and the packed scan. The columnar store, which `rust/REPORT3.md` (branch `research/colorder`)
rejected at 1–27% more bytes and 10–25% more time, is deleted. The integer deterministic levels, tables combined from
the group's and the centre's, and the per-level re-pack thresholds are on by default (`--flags noint,nogtab,norepack`
turns them off). The tolerance is the one option that moves cost much: on an older build d = 0.01 halved the bytes and
saved 17–19% of the time at 50% answers, while small answers barely moved, because their cost lies in items far below
the threshold.

## 8. Map of the reports

`README.md` and `research/README.md` list the studies by directory. `research/origins/DESIGN.md` consolidates the design
from the numpy prototypes, with the write path and related work, and its query description and costs predate the native
code. `research/origins/FINDINGS.md` holds the problem statement, the metric and the owner's decisions
(`design/decisions.md`), and `research/proofcheck/` the refereed proofs of the floors and of the randomised guarantees
(Lemma 8, Theorems 5–7, Propositions 10–13). `theory/` holds the chapters that supersede them, and
`theory/program/STATE.md` the decisions taken since.

Each report in `research/native-prototype/` records one step and its before and after at 1M; `crates/liminal/README.md`
says how to build and run. `REPORT2.md` introduced the fast-scan code, re-packing, int8 bases and the planner.
`REPORT_SETUP.md` cut the fixed per-query costs and made the breakdown account for every millisecond. `REPORT_RAND.md`
moved to four randomised levels. `REPORT_BOUNDS.md` made the randomised bounds cheaper and tighter, measured the
tolerance and deeper schedules, and records the crash. `REPORT_CONST.md` set the certified constants, the one-sided
budget, N from the index and the tan φ levels. `REPORT_DETLEVELS.md` measured fewer deterministic levels, and
`REPORT_BUILD.md` the saved index, the Rust fit, partition and certificate, the K × A support table, the planner
without timing and the choice of two deterministic levels. `REPORT_CLUSTERSIZE.md` and `REPORT_SCALING.md` measured
cluster sizes, and `research/leaves/REPORT.md` the time-optimal cluster size by N. `rust/REPORT3.md` (branch
`research/colorder`) rejected the columnar store.

`research/visit-order/` holds the approximate mode's order and stop, and chapter 6 of `theory/` its theory.
`bench/README.md` describes the benchmark suites and `bench/results/` their results. `research/design-studies/README.md`
indexes the mathematics. `research/design-studies/bounds3/REPORT.txt` derives the constants (R1–R9) and
`research/design-studies/bounds3/referee/REFEREE.txt` checks them; `research/design-studies/surge/` holds the integer
decision kernel and the threshold-set constants, and `research/design-studies/surge2/` the approximate mode and the write
path at scale. The result files this document cites from older builds are in `research/native-prototype/results/system/`.
