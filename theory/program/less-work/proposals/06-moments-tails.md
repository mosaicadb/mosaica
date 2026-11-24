# 06. Moments, polynomials and tails of the within-cluster score law

24 November 2026. One of eight proposal files of the idea-generating phase. The lens is analytic: for a cluster c and
a query q, what can be known about the count N_c(q, t) = #{x ∈ c : q·x ≥ t} without reading the rows, and what can be
proved about it. Nothing here was run against data. The computations are numpy evaluations of classical inequalities
and simulations of stated models; the scripts are in the session's scratchpad,
`/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad/` (`cms_bounds.py`,
`ladder_sim.py` with its library copy `ladder_sim_lib.py`, `ladder_sim2.py`, `ladder_noneigh.py`, `normal_gap.py`,
`radial_numbers.py`, `subcentres.py`, most with an `.out`), and are not part of the repository. The scratchpad is
not durable; each script is under 150 lines and its method is stated where its numbers are used. Nothing here is
refereed. Every reference to the literature is from memory or from a search summary, and is [cited, unchecked].

**The answer in seven lines.**

1. **A sound cluster-level decision from moments is out of reach** (§5). The sharp moment bound with 2p exact moments
   along q excludes a normal cluster of 1,000 rows at 6.7, 4.4, 3.8 and 3.6 spreads for 2p = 4, 6, 8, 12 [computed],
   against 31.6 for Cantelli and 3.24 for the expected largest row. But the moments must be exact, exact moments of
   order above 2 are the rows themselves, and any bound uniform in the direction costs √n spreads.
2. **Exact moments along q do carry the count, because they contain the neighbours** (Direction 2). In models, an
   order built from 8 exact moments recovers three quarters or more of the gap between the ζ-order and the
   clairvoyant order, measured in the logarithm of the rows read, and 4 moments a sixth to a half [model]. One
   identity says when: a single row at height z is visible in the first m moments when the Christoffel–Darboux sum
   CD_m(z) exceeds the cluster size (Proposition 2.1). With the true neighbours taken out of the moments the same
   order gains nothing when the clusters share a shape, and 1.24 to 1.29 times when their shapes differ [model]. So
   what a stored summary of moments can know is the cluster's shape, and no more.
3. **Two moments leave much on the table for a structural reason.** The count at ζ spreads depends on the cumulants
   up to order about ζ² (the Cramér series, §2.2): at ζ = 4 an excess kurtosis of 0.1 along q multiplies the count by
   2.9. An exact σ_c does not help with that.
4. **The measured pooled tail is a scale mixture.** A normal law whose scale is log-normal across rows with a
   coefficient of variation of 0.20 (LAION, text queries) or 0.25 (yahoo) reproduces the four recorded tail
   probabilities of `program/approximate/CLAIMS.md` A2.4 to within 30%, and their near-constant decay rate
   [computed, against the record]. This suggests Direction 1: the within-cluster score law is **radial**, a mixture
   over a per-row scale, and the part of the tail a summary can know is the cluster's law of that scale.
5. **Under that law a cluster's tail spread is not its rms spread** (Proposition 1.2), M3 fails in the way §6.7
   measured, and the rows worth reading in a marginal cluster are a prefix of the cluster sorted by scale. In the
   model the prefix read needs 1.3 to 3 times fewer rows at a spread of scales of 0.08 to 0.15, and far fewer above
   [model]. Whether real rows have such a scale, known before a row is read, is a one-day measurement on the dumps.
6. **A stop with a guarantee for a restricted class** exists for a hazard floor (Proposition 4.1) and buys a sample
   size free of the unread rows, but no rows. The log-concave class the notes name as a candidate is contradicted by
   A2.4's own table: the pooled decay rate falls with height on three of the four pools [my arithmetic].
7. **Much of the clairvoyant ceiling over whole clusters may be the realisation.** In a model with a normal
   within-cluster law, where the ζ-order is the best static order, the clairvoyant order still needs 1.1 to 1.8 times
   fewer rows at recall 0.9 and 1.3 to 3.1 times at 0.95, by the spread of the centres; with a radial law of cv 0.15
   in every cluster, where the ζ-order is again the best cluster order, 1.2 to 3.8 and 1.8 to 6.8 (§7) [model]. The
   measured factors are 1.7 to 5.5 and 2.6 to 8.8 (`00-headroom-audit.md` §2.1). A factor of that size is therefore
   no evidence that a better cluster-level summary exists; only information about rows removes a realisation.

**Ranking**: Direction 1 (the radial law), Direction 2 (moment visibility and the ladder, mostly for its one
experiment), Direction 3 (directions against atoms at equal bytes), Direction 4 (a stop on a hazard floor). §5 lists
what I examined and found hopeless.

## 0. Setting and local symbols

Chapter 0's symbols hold. Additions, all local to this file:

- E_c[·] is the average over the rows of cluster c. N_c(q, t) is the number of rows of c scoring at least t; chapter
  6's N_c is N_c(q, τ_k). n_c is the cluster size.
- â_i = x_i·m̂ is row i's key (chapter 1, §1.7). x_{i,m} = x_i − â_i·m̂ is the row's part orthogonal to the centre
  direction, of length √(1 − â_i²), and u_i its direction. q_m = q − (q·m̂)m̂, and q̂_m its direction.
- ν_i is a **scale** of row i: a positive number known from the row and its cluster alone (chapter 1 writes ν_x for a
  row's stored norm). ν̃_i = ν_i/√(E_c ν²).
- a_c(ζ) is the **tail factor** of cluster c (Proposition 1.2); chapter 0's a_j does not occur here.
- P_0, P_1, … are the orthonormal polynomials of a law on ℝ, and CD_m(z) = Σ_{j≤m} P_j(z)² its Christoffel–Darboux
  sum; 1/CD_m(z) is the Christoffel function.
- θ is a tilt (the argument of a moment generating function). n_pool is the number of pooled standardised scores a
  stop holds (A2.2 writes n). G, v_c, W, M, r and Miss are chapter 8 §8.3's.
- "cv" is a coefficient of variation.

**Heights.** Everything below is at the standardised heights where the read is decided: the nearest unread cluster
sits at ζ = 3.7 to 3.8 at the decision (A2.3) [measured], and a cluster of 1,000 to 2,000 rows expected to hold one
row above τ_k sits at ζ = 3.1 to 3.3 if its law is normal (Proposition 6.3.5). So the count wanted is 0, 1 or 2 rows
in 1,000: the tail at the level of single rows.

## 1. Direction 1: the radial law of a cluster

### 1.1 The idea

Write a row as its component along the cluster's centre direction, which the key stores, plus a remainder of known
length √(1 − â²). A query's score on the row is then a location fixed by the key, plus the remainder's length times a
cosine between two directions. If the query's direction is generic relative to the row's (uniform, or normal in some
metric), that cosine is a fixed, light-tailed law, and the row's score is normal with a **scale that belongs to the
row**. The cluster's score law is then a mixture over its rows' scales. A mixture of normals of different scales has a
heavier tail than a normal of the same variance, and its tail is populated by the rows of large scale. So the
cluster's tail count depends on the cluster through the law of its rows' scales, which is known at build, and the rows
likely to be neighbours in a far cluster are a known subset of it. This is Diaconis and Freedman's theorem on
projections of high-dimensional point clouds [cited, unchecked], read at the height of the tail and with the row
norms that the index already stores.

### 1.2 The mathematical target

**Proposition 1.1** (the exact radial mean). [proved, unrefereed] Fix a cluster and q·m̂, and let q̂_m be uniform on
the unit sphere of the hyperplane orthogonal to m̂. Then for every t,

    E[N_c(q, t)] = Σ_{i∈c} T_{n−1}( (t − (q·m̂)·â_i) / (‖q_m‖·√(1 − â_i²)) ),

with T_{n−1}(x) = Pr[U ≥ x] for U one coordinate of a uniform unit vector in ℝ^(n−1). If instead q_m = A·g for a
fixed matrix A and a standard normal g, then E[N_c(q, t)] = Σ_i Φ̄((t − (q·m̂)·â_i)/‖Aᵀx_{i,m}‖).

*Proof.* q·x_i = (q·m̂)â_i + ‖q_m‖√(1 − â_i²)·(q̂_m·u_i) (Lemma 1.7.2's decomposition, with R = 1). For fixed u_i,
q̂_m·u_i is one coordinate of a uniform unit vector; in the second case (Ag)·x_{i,m} = g·Aᵀx_{i,m} is normal with
variance ‖Aᵀx_{i,m}‖². The expectation of a count is the sum of the rows' probabilities. ∎

The statement uses nothing about the configuration of the rows. It says that, on average over generic directions,
row i's scale is √(1 − â_i²), or its norm in the queries' metric AAᵀ, and nothing else about the cluster matters. It is
a statement about one cluster: given all K centre scores there is no randomness left in q when the centres span ℝⁿ
(K = 999 > n = 768).

**The radial model (R).** Row i of cluster c scores s_i = loc_i + ν_i·ς_c(q)·ξ_i, where loc_i and ν_i are known from
the row and the cluster, ς_c(q) is one number per cluster and query, and the ξ_i have one law Γ, independent of ν_i.
M3 is the case of equal ν_i. With loc_i = (q·m̂)â_i and ν_i = √(1 − â_i²), Proposition 1.1 is model R on average
over directions.

**Proposition 1.2** (the tail factor). [proved, unrefereed, under R with loc_i = μ_c and Γ normal] Define a_c(ζ) by
E_c[Φ̄(ζ/ν̃_i)] = Φ̄(ζ/a_c(ζ)). Then:

1. F̄_c(t) = Φ̄(ζ_c(t)/a_c(ζ_c(t))): the cluster's count is that of a normal cluster whose spread is a_c·σ_c;
2. a_c(ζ) ≥ 1 for ζ ≥ √3·max_i ν̃_i, with equality only when every ν_i is equal, and a_c(ζ) → max_i ν̃_i as ζ → ∞;
3. the row-cost optimal static order (Theorem 6.2.2) is by ζ_c/a_c(ζ_c), not by ζ_c. The ζ-order is the order of an
   index whose logarithm is wrong by ln Φ̄(ζ/a_c) − ln Φ̄(ζ) ≈ (ζ²/2)(1 − a_c⁻²), to which Theorem 6.5.1 applies.

*Proof.* (1) is the definition. (2) g(y) = Φ̄(ζ/√y) has g″(y) = φ(u)·u·(u² − 3)/(4y²) with u = ζ/√y, so g is convex
where ζ² ≥ 3y; E_c ν̃² = 1 and Jensen give E_c g(ν̃²) ≥ g(1) = Φ̄(ζ). For the limit, Φ̄(ζ/ν̃_max)/n_c ≤ E_c Φ̄(ζ/ν̃_i) ≤
Φ̄(ζ/ν̃_max). (3) p_c = F̄_c(τ_k) and Φ̄ is decreasing. ∎

Sizes [computed, `radial_numbers.py`, log-normal scales]: a_c(4) is 1.06, 1.16 and 1.26 at cv 0.10, 0.20 and 0.30, so
two clusters at the same ζ = 4 with cv 0.10 and 0.30 differ 9.7 times in rows above the threshold. §6.5 puts the
tolerable relative error of a spread at 1/(2ζ²), which is 3% at ζ = 4. So if clusters differ in the spread of their
rows' scales by this much, the exact σ_c is the wrong spread for the order by several times the tolerance.

**Conjecture 1.3** (the heavy tail is radial). [conjecture] For the suite's OOD queries there is a scale ν_i, a
function of the row and its cluster alone, such that the scores standardised by loc_i and ν_i·ς_c(q), pooled as in
A2.4, have a mean decay rate −d ln P/dz of at least 3.5 between 3 and 6 (normal: 4.7; A2.4 measured 1.97 to 2.77 with
one spread per cluster). Candidates, in order of cost: √(1 − â_i²) from the key; the 4-bit norm code of the first
deterministic level; the residual's norm in the dual metric of chapter 1, §1.3 (Proposition 1.7.5's ν_x).

**Target 1.4** (a quantitative form). [conjecture] For q̂_m uniform and a cluster whose directions satisfy
|u_i·u_j| ≤ ε for all but a share η of the pairs, the law of N_c(q, t) is within a total variation of the order of
Σ_i p_i² + (exp(ε·ζ²) − 1)·(Σ_i p_i)² + (a term in η for the exceptional pairs) of a Poisson law with the mean of
Proposition 1.1, p_i being the rows' probabilities and ζ the height of the threshold for a typical row. The tool is
the Chen–Stein method [cited, unchecked]. The middle term comes from the overlap of two caps whose axes make a cosine
ε: given that one row is at the threshold, the other is above it with probability Φ̄(ζ√((1 − ε)/(1 + ε))) in place of
Φ̄(ζ). With ε = 0.05, the cosine of two generic residuals in an effective dimension of 350 or so, and ζ = 4.5, that
is a factor 2.7, so the condition is at its edge for the suite's OOD case and the statement has content. The
published forms of the projection theorem bound a distance in the bulk; what is needed here, and what I did not find,
is a relative-error statement at heights of 3 to 6 spreads for a finite cluster. Large deviations of random
projections are known for product-like measures and under a thin-shell condition (Gantert, Kim and Ramanan; Kim, Liao
and Ramanan) [cited, unchecked].

*Why it would be new.* The projection theorem is from 1984. Its use to say which rows of an inverted list a query
should read, and what a list's tail count is, I did not find in two searches (IVF routing by residual norm, tail
shape of per-list scores). In the notes, M3 has one shape for every cluster; model R gives each cluster its own shape
from a quantity the build knows, and Proposition 1.2 turns it into one multiplier on σ_c.

### 1.3 Mechanism

- **Fewer clusters (approximate k-NN and approximate threshold queries, OOD queries most).** The key becomes
  μ_c + ψ·a_c(ψ)·σ_c(q), and the stop's window test uses the same product. a_c depends on the cluster alone, so the
  key keeps the invariance of Theorem 6.6.1 and stays a plain key with nothing calibrated on queries. The pooled
  (δ_q, ρ_q) still carries what differs by query.
- **Fewer rows per cluster read (the same modes).** Under R the rows of a read cluster worth a first-level read are
  those with ν_i·ς_c(q)·ψ ≥ t̂ − loc_i. With the key as scale this is {â : (q·m̂)â + ψ·ς_c(q)‖q_m‖·√(1 − â²) ≥ t̂},
  which is Lemma 1.7.3's form with a₂ = ψ·ς_c(q)‖q_m‖ in place of ‖q_m‖: one interval of keys, found by the binary
  search the index already has, with no change of layout. `00-headroom-audit.md` §1.2 records that the certified key
  range removes no row in the approximate mode and that the first-level pass over every row of a read cluster is the
  largest remaining term; this is a statistical width for that range.
- **The stop.** A stop on expected misses could take each unread cluster's shape from its scale law instead of from a
  pooled sample. That removes the estimate that §8.3 found off by 2 to 4 times, and not the other two failures of
  A2.5 (queries' tails differ; the first clusters over-predict the rest). I do not claim it reopens §8.3.
- **Exact modes.** Nothing certified changes. The order in which rows are read can follow the same index, which
  raises t̂ sooner; I expect little from it.

### 1.4 What the index would store and compute

- Per cluster, a_c at four heights (4 bytes), or a 16-bin histogram of the rows' scales (16 bytes), and Var_c(â) and
  E_c(1 − â²) (4 bytes) to split σ_c(q)² = (q·m̂)²Var_c(â) + ‖q_m‖²ς_c(q)²E_c(1 − â²) into its two parts. About 24 KB
  for K = 999. Build: one pass over the keys, which the build holds.
- Query: a table lookup per priced cluster; the key range costs two closed-form solves per cluster read, as now.
- With a scale other than the key (a norm code): the cluster-level use is unchanged. The row-level use then needs the
  scale before the first-level read, that is a cluster sorted by it or a 4-bit plane read first (n_c/2 bytes a
  cluster against 16 to 18.5 bytes a row at the first level).

### 1.5 The prize

Everything in this paragraph is [model] or a guess, and the falsification below replaces it by a measurement.

- *What the record supports.* The pooled tails of A2.4 are those of a log-normal scale mixture with cv 0.20 (LAION,
  text queries: 2.8e-3, 2.7e-4, 2.5e-5, 2.4e-6 at 3, 4, 5, 6 against the recorded 2.5e-3, 2.2e-4, 2.0e-5, 2.1e-6) and
  cv 0.25 (yahoo: 3.5e-3, 4.7e-4, 6.4e-5, 9.1e-6 against 4.5e-3, 6.2e-4, 8.7e-5, 1.2e-5), with decay rates 2.33 to
  2.38 and 1.95 to 2.02 against the recorded 2.25 to 2.43 and 1.96 to 1.98 [computed, against the record]. At equal ζ
  the clusters of the top rad tercile hold 1.6 to 3.8 times more rows above τ_k (§6.7) [measured], which a cluster's
  own tail factor would express. And the error of a row at a level, divided by that row's own half-width, is near
  normal (99.9% of rows within 3.1 to 3.9 spreads, normal 3.09; §6.12) [measured]: given a row's norm the left-out
  part of its score already behaves as model R says.
- *Clusters.* With cv drawn per cluster uniformly on 0.02 to 0.35, centres spread 1.75 within-cluster spreads (the
  OOD ratio of chapter 1, §1.8: 0.035 between against 0.020 within), K = 1,000, n_c = 1,000, k = 10, the order by
  the radial index reads 1.6 to 1.8 times fewer rows than the ζ-order at recall 0.8 to 0.95, and nothing is gained
  when the centres spread 4 spreads (`ladder_sim2.py`) [model]. My guess for real OOD data is 1.2 to 1.6.
- *Rows.* Reading rows in the order of their radial index, a prefix of each cluster sorted by scale, against whole
  clusters in the ζ-order, at recall 0.8 / 0.9 / 0.95 (`ladder_sim.py`, `ladder_sim2.py`; same sizes) [model]:

  | cv of the rows' scale | 0.04 | 0.08 | 0.15 | 0.30 |
  |---|---|---|---|---|
  | ζ-order's rows over the prefix read's, OOD-like | 1.24 / 1.15 / 1.05 | 1.37 / 1.33 / 1.53 | 2.33 / 2.54 / 3.01 | 19.0 / 20.9 / 21.6 |
  | clairvoyant order over whole clusters, same ratio | 1.28 / 1.52 / 2.11 | 1.30 / 1.47 / 2.53 | 1.64 / 2.48 / 5.16 | 4.92 / 7.92 / 14.5 |

  At cv 0.15 the top fifth of a cluster's rows by scale holds 92% of its expected rows above a threshold at 4.5
  spreads, and at cv 0.08 it holds 73% [computed].
- *The free instance is probably small.* For the key as scale, cv = (â/(1 − â²))·sd_c(â). From "the key explains 4%
  of a cluster's score variance on LAION text" (§6.12) with q·m̂ near 0.3 and σ_c near 0.02 I get sd_c(â) ≈ 0.013
  and cv ≈ 0.09 [guess: the two figures are borrowed from different datasets]. On the sphere the location term works
  against the scale: d ln(z_i)/dâ = â/(1 − â²) − (q·m̂)/(t − (q·m̂)â), about 6.9 − 3.0 for â = 0.93 and a gap of 0.10,
  so the effective cv is nearer 0.05, and the table's first two columns apply: 1.1 to 1.5 in rows. The tail's cv of
  0.20 to 0.25 would then have to come from a scale the key does not carry, or not from a per-row scale at all.
- *A radial law does not need a heavy tail.* A normal cluster whose covariance has participation ratio PR has
  residual norms of cv about 1/√(2·PR), 0.13 at PR = 30, and given its norm a row's score is a sphere coordinate
  times the norm, although the cluster's score law is exactly normal. So the row-level use (test 2 of §1.7) stands
  apart from Conjecture 1.3, which is about the tail's weight.

### 1.6 Prior art, and the ruled-out chapter

- Diaconis and Freedman, "Asymptotics of graphical projection pursuit", Ann. Statist. 1984: most one-dimensional
  projections of a high-dimensional cloud are close to a scale mixture of normals whose mixing law is the law of the
  points' norms. Dasgupta, Hsu and Verma, "A concentration theorem for projections" (arXiv:1206.6813), a finite
  version. Both [cited, unchecked: from memory and a search summary]. RaBitQ-style indexes store a residual norm per
  row for their distance estimate, not as a prior on the row [cited, unchecked: from memory].
- **"The key at a statistical width" (§6.27, Model 6.12.2) was rejected.** As Model 6.12.2 states it, that rule used
  the key as an estimate of the row's *location*, with one residual spread σ_c√(1 − ϑ) for every row; the key explains
  4% to 20% of the variance and the rule lost. Here the key sets the row's *scale*. I could not open
  `hierarchy/layered.md` §3 to check that no variant with a per-row spread was run; if one was, the row-level half of
  this direction is already tested.
- **Calibrated tables lost to the plain key (§6.8), and the rad-aware model of §6.7 is not built.** a_c is not a
  table fitted across clusters or queries: it is computed from one cluster's own rows and multiplies σ_c inside the
  plain key. It is an instance of feature F2 of `hierarchy/policy.md` §11.5 ("a fitted effect per unit"; not opened
  by me), derived instead of fitted.
- **The stop on expected misses (§8.3)** is not re-proposed; see §1.3.
- The certified counterparts are in chapter 1: Lemma 1.7.2 (the annulus) and Proposition 1.7.5 (sorting by a norm).
- A sibling proposal of this phase (number 03, to judge by its scratch scripts `sim_scale.py` and `shell_toy.py`;
  its file was not yet written when I looked) studies a per-row scale in the tree model. The two were reached
  independently and should be read together. What this file adds is Propositions 1.1 and 1.2, the fit to A2.4, the
  cancellation by the location term on the sphere, and the estimate that the key's own spread is small.

### 1.7 Cheapest falsification (one day, on the per-row dumps of §6.12 and A2)

1. **Rescale and re-measure the tail.** For each candidate scale, standardise each row's score by loc_i and
   ν_i·ς_c(q) and repeat A2.4's table. *Bar*: a mean decay rate of at least 3.5 between 3 and 6 on LAION text and
   yahoo for a scale available before the row's code is read. Below 2.8 for every candidate, Conjecture 1.3 is dead.
2. **Where the neighbours sit.** For each true neighbour outside the query's first cluster, its quantile by scale
   within its cluster. *Bar*: a median in the top fifth. A median below the 60th percentile kills the row-level use.
3. **Replay the key and the range.** The order μ_c + ψ·a_c·σ_c with exact σ_c against μ_c + ψσ_c, and replay B with the
   statistical key range. *Bars*: 1.2 times fewer rows at recall 0.9 to 0.95 on LAION text on the 1,000-query sets;
   30% of first-level rows removed at a cost of 0.5 points of recall.

### 1.8 Other metrics

For L2 the uncertain part of ‖q − x‖² is 2(q − m)·r, whose scale is ‖r‖·‖q − m‖ for a generic direction; for inner
products on non-unit vectors it is q·r, with scale ‖r‖‖q‖. Proposition 1.1 holds with ‖r_i‖ in place of √(1 − â_i²)
and no location term, so the cancellation of §1.5 is absent there. A kernel that is a monotone function of either
inherits it. The index needs a residual norm per row.

### 1.9 Risks

- The fit to A2.4 does not identify a per-row scale. Pooling queries whose tails differ (A2.5, item 1) gives a
  mixture too. Test 1 separates the two.
- The direction and the scale of a row may be dependent: rows far from a centre lie towards neighbouring clusters.
- Rule 1 already uses a per-row half-width at the levels, so what is new in bytes is only the first-level pass.
- Every calibrated correction to the plain key has lost so far (§6.8).

## 2. Direction 2: how many moments carry a tail count

### 2.1 The idea

The average of (q·r)^p over a cluster is a polynomial of degree p in q. With the first 2p such moments known exactly,
the classical moment problem gives the largest count above t that any cluster with those moments can hold. This gives
a **ladder** of cluster orders: with two moments it is the ζ-order, with all of them it is the clairvoyant order. Two
questions follow. How far up the ladder must one go before the count is known, at the heights where the read is
decided? And can any rung above the second be stored?

### 2.2 The mathematical target

**The ladder.** For a cluster with scores s_i, let B_{2p}(c; t) be n_c times the sum, over the nodes at or above t,
of the weights of the (p + 1)-point Gauss–Radau rule of the cluster's empirical score law with a node at t. By the
Chebyshev–Markov–Stieltjes inequalities [cited, unchecked] B_{2p} is the largest number of rows at or above t over
all laws with the cluster's first 2p moments. So N_c(q, t) ≤ B_{2p}(c; t), B_{2p} is non-increasing in p,
B_2 = n_c/(1 + ζ_c²) is Cantelli's bound (Proposition 6.3.3), and B_{2p} = N_c(q, t) once the moments determine the
law. The order by B_{2p}(c; τ_k)/n_c is the ζ-order at p = 1 and the clairvoyant order in the limit
[proved, unrefereed, given the cited inequalities]. B_{2p} is also the value of the best polynomial of degree 2p
lying above the indicator of [t, ∞), integrated against the cluster's law: the polynomial method, one-sided and on the
cluster's own law.

**Proposition 2.1** (moment visibility of one row). [proved, unrefereed] Let F be a law on ℝ with finite moments of
order 2m and more than m points of support, C the covariance matrix of (Z, Z², …, Z^m) under F and δ(z) the vector
(z^j − E Z^j)_{j≤m}. Then δ(z)ᵀC⁻¹δ(z) = CD_m(z) − 1. Consequently, for n_c independent rows from F, replacing one row
by a row at z moves the mean of the vector of the first m empirical moments by a squared Mahalanobis distance of
(CD_m(z) − 1)/n_c in that vector's covariance.

*Proof.* P_1, …, P_m are orthogonal to constants, so P_j(z) = Σ_i B_{ji}(z^i − E Z^i) for an invertible matrix B, and
orthonormality reads B·C·Bᵀ = I. Hence C⁻¹ = BᵀB and δᵀC⁻¹δ = ‖Bδ‖² = Σ_{j=1}^m P_j(z)². The empirical moment vector
has covariance C/n_c, and replacing one row moves its mean by δ(z)/n_c. ∎

**Target 2.2.** [sketch: gap named] As n_c grows with m fixed, the best test of "one row planted at z" from the first
m empirical moments has the error probabilities of a normal shift of size √((CD_m(z) − 1)/n_c); so the first m
moments carry the single-row count at height z if and only if CD_m(z) is of the order of n_c or more. The gap is the
normal limit of the moment vector uniformly in z, and the composite alternative (a row at an unknown height). On the
sound side the largest mass at z allowed by 2p moments is 1/CD_p(z) [cited, unchecked], so a certificate from 2p
moments needs CD_p(z) > n_c: the same function at half the degree. For a normal F and m > z²/4,
CD_m(z) ≈ √(4m − z²)/(2π·φ(z)) [cited, unchecked: Plancherel–Rotach; at z = 4 it gives 4,757 for m = 8 where the sum
is 4,989].

Computed [computed, `cms_bounds.py`]. Sharp bound on Pr(Z ≥ ζ) over the law's own tail, and the shift of
Proposition 2.1 for n_c = 1,000:

| Law | bound / true at ζ = 4, 2p = 2 / 4 / 6 / 8 / 12 | least ζ with n_c·bound < 1, 2p = 4 / 6 / 8 / 12 | shift for a row at 4, m = 2 / 4 / 6 / 8 | at 5 |
|---|---|---|---|---|
| normal | 1,857 / 244 / 54 / 19 / 6.8 | 6.68 / 4.36 / 3.77 / 3.59 | 0.36 / 1.30 / 2.15 / 2.23 | 0.56 / 3.4 / 10.9 / 19.5 |
| radial mixture, cv 0.15 | 401 / 59 / 17 / 8.3 / 6.7 | 6.90 / 4.63 / 4.09 / 4.00 | 0.34 / 0.90 / 1.00 / 1.14 | 0.53 / 2.4 / 4.0 / 4.2 |
| radial mixture, cv 0.30 | 81 / 16 / 7.8 / 7.1 / 5.8 | 7.50 / 5.38 / 5.03 / 4.93 | 0.29 / 0.44 / 0.49 / 0.51 | 0.45 / 0.98 / 1.06 / 1.10 |
| Laplace (exponential tails) | 34 / 9.2 / 6.2 / 6.2 / 4.9 | 8.32 / 6.13 / 5.77 / 5.64 | 0.25 / 0.30 / 0.34 / 0.37 | 0.37 / 0.59 / 0.67 / 0.70 |

So against Cantelli the bound tightens 8 times with 4 moments, 34 times with 6 and 100 times with 8 at ζ = 4 for a
normal law, and with 8 moments it decides a normal cluster of 1,000 rows at 3.77 spreads. For the heavy-tailed laws
the data resemble, moments add little after the sixth, and a single row at 4 to 5 spreads is not visible in the first
twelve, because the bulk already puts rows there.

**The Cramér series** [cited, unchecked] says the same from the other side: for a standardised law with skewness and
excess kurtosis skew and kurt, ln Pr(Z ≥ ζ) ≈ −ζ²/2 + skew·ζ³/6 + (kurt − 3·skew²)·ζ⁴/24 + …. At ζ = 4 both
coefficients are 10.7, so a skewness or an excess kurtosis of 0.1 along q multiplies the count by 2.9, as much as a
quarter of a spread in ζ. The series does not converge at these heights (for cv 0.20 the fourth-order term is 5.4
where the true change is 2.2), which is the statement that all cumulants up to order about ζ² matter.

### 2.3 Mechanism, and the rungs that could be stored

A rung above the second would improve the order (fewer clusters; approximate modes; any query). Three forms:
(a) the direction-free part of the fourth cumulant is the radial law of Direction 1; (b) the fourth-moment form on the
16 stored directions, E_c[(y·Pr)⁴] with P the projection and y = Pᵀq, a quartic form in 16 variables with
C(19, 4) = 3,876 coefficients; (c) a few atoms, Direction 3.

### 2.4 Store and compute

Form (b): 3,876 coefficients a cluster, 4 to 8 KB at one or two bytes each (the spread's directions are 16n + 136
bytes, 12.4 KB at n = 768). Build: 3,876 products per row. Query: 3,876 multiply-adds per priced cluster, a third of
the 16n the spread costs. The full fourth-moment tensor has n⁴/24 ≈ 1.4·10¹⁰ entries and is the rows in another
coordinate system.

### 2.5 The prize

Rows read by the ζ-order over rows read by the order B_{2p}, at recall 0.8 / 0.9 / 0.95, every order told τ_k, exact
moments (`ladder_sim.py`: K = 1,000, n_c = 1,000, k = 10, 40 queries) [model]:

| Model | 4 moments | 6 | 8 | 12 | clairvoyant |
|---|---|---|---|---|---|
| normal, OOD-like | 1.05 / 1.08 / 1.14 | 1.18 / 1.32 / 1.47 | 1.25 / 1.50 / 1.86 | 1.31 / 1.57 / 2.16 | 1.34 / 1.61 / 2.23 |
| radial cv 0.15, OOD-like | 1.14 / 1.16 / 1.57 | 1.39 / 1.69 / 3.09 | 1.49 / 2.13 / 4.10 | 1.59 / 2.36 / 4.85 | 1.64 / 2.48 / 5.16 |
| radial cv 0.30, OOD-like | 1.83 / 2.23 / 2.84 | 3.46 / 5.27 / 8.26 | 4.42 / 7.01 / 12.1 | 4.67 / 7.58 / 13.9 | 4.92 / 7.92 / 14.5 |
| radial cv 0.30, centres spread 4 | 1.11 / 1.13 / 1.52 | 1.20 / 1.30 / 1.90 | 1.20 / 1.31 / 2.16 | 1.22 / 1.33 / 2.24 | 1.24 / 1.33 / 2.26 |

These are ceilings for exact moments along q, and most of each is the realisation: the moments of a cluster along q
contain its neighbours. The second arm replaces, in the moments only, every row at or above τ_k by a fresh draw of the
same row below it, so that the moments describe the cluster's law and not its luck (`ladder_noneigh.py`, 30 queries,
OOD-like, recall 0.8, 0.9, 0.95; every ratio is to the ζ-order whose μ_c and σ_c are computed without the
neighbours, and the run is separate from the table above, so the two agree only to about 0.1) [model]:

| Model | 4 moments, with / without the neighbours | 8 moments, with / without | clairvoyant |
|---|---|---|---|
| normal | 1.09, 1.11, 1.20 / 0.99, 0.95, 1.01 | 1.43, 1.55, 1.68 / 0.92, 0.83, 0.80 | 1.55, 1.67, 2.01 |
| radial cv 0.30, every cluster | 2.51, 2.35, 3.14 / 1.00, 0.99, 0.97 | 6.18, 7.97, 14.9 / 0.88, 0.74, 0.76 | 6.84, 8.82, 17.9 |
| radial cv uniform on 0.02 to 0.35, by cluster | 2.13, 2.44, 3.01 / 1.29, 1.25, 1.24 | 4.94, 7.89, 14.3 / 1.29, 1.27, 1.24 | 5.30, 8.99, 17.4 |

Without the neighbours the moments are worth nothing when every cluster has one shape (and the eighth is noise), and
1.24 to 1.29 when the shapes differ, against the 1.6 to 1.8 of the radial index of §1.5, which knows each shape
exactly. That is the whole of what a query-independent summary of moments can give in these models.

For a stored form on real data I expect less still: a neighbour's height sits in the coordinates a level leaves out
two to three times as much as a normal regression predicts (the slope m of 0.89 to 1.21, against √(1 − ϑ), which is
0.28 to 0.57 for the recorded scatters; §6.15 and chapter 8, items 8.9.2, 8.9.5 and 8.9.8) [measured; the comparison
and the arithmetic are mine], so the fourth moment inside 16 directions will mostly miss the rows that matter. My
guess for form (b) is under 1.1.

### 2.6 Prior art, and the ruled-out chapter

The moment bounds are classical (Chebyshev, Markov, Stieltjes; Krein and Nudelman; the semidefinite form of Bertsimas
and Popescu) [cited, unchecked]. The Christoffel function of an empirical moment matrix as an outlier score is
Lasserre and Pauwels (arXiv:1606.03858, arXiv:1701.02886) [cited, unchecked: abstracts through a search summary]; they
score points in the data's own space, not the visibility of one row in the moments of a projection. Bruch, Krishnan
and Nardini use Cantelli for the order (`program/library/codes-and-search.md` §2.3). I found no use of moments above
the second for routing in one search. §6.3 notes after Proposition 6.3.4 that fourth moments "need tensors no query
can afford"; this direction agrees for the full tensor and adds the size of what is forgone. Nothing in chapter 8
concerns it.

### 2.7 Cheapest falsification

**The ladder on the dumps, in two arms** (half a day; `cms_index` in `ladder_sim.py` is the code). The dumps hold
every row's score for 100 queries. Compute each cluster's exact moments along each query, order by B_4, B_6, B_8, and
record rows to recall 0.9 and 0.95 beside the exact-σ order and the clairvoyant order of `00-headroom-audit.md` §2.1.
Then repeat with the query's true neighbours left out of each cluster's moments. The first arm splits the recorded
clairvoyant factor (5.5, 1.7, 3.1 at recall 0.9 on glove, yahoo, LAION text) by moment order; the second says how
much of it is the clusters' shapes, which a summary could store, and how much the realisation, which it could not. No
measurement on record does either. *Bar for going on to a stored form*: in the second arm, B_4 at least 1.3 times
fewer rows than the exact-σ order on LAION text. Then form (b) from the same dump, to the same bar. If the second
arm's B_4 is under 1.15, stop at the theory.

### 2.8 Other metrics

The ladder and Proposition 2.1 concern the one-dimensional law of the scores, whatever the score. Form (b) needs
scores linear in the residual: inner products, and L2 through q·x − ‖x‖²/2.

### 2.9 Risks

The theory is clean and the practical verdict is probably negative, for the reason in §2.5. The value is the
experiment, and a quotable criterion (CD_m(z) against n_c) for what a cluster summary can know about single rows.

## 3. Direction 3: directions or atoms, at equal bytes

### 3.1 The idea

The count at ζ spreads is governed by the cluster's moment generating function at a tilt θ ≈ ζ/σ_c, not at zero. Sixteen
covariance directions describe it to second order at zero. Sixteen sub-centres describe a mixture, whose cumulants of
every order have rank at most 16: the tensors of Direction 2 in the only low-rank form they can take. Both cost 16n
bytes. Which is the better summary for the tail, and should the atoms be fitted to the bulk (k-means) or to the rows
the tilt selects?

### 3.2 The mathematical target

**Proposition 3.1** (the mixture index). [proved, unrefereed, in its model] Let a cluster be a mixture of
sub-populations j with weights π_j, whose scores along q are normal about μ_c + d_j·σ_c(q) with one spread w·σ_c(q),
so that Σ_j π_j d_j = 0 and w² = 1 − Σ_j π_j d_j². Then p_c = Σ_j π_j·Φ̄((ζ_c − d_j)/w), and for every j,
ln p_c − ln Φ̄(ζ_c) ≥ ln π_j + ln Φ̄((ζ_c − d_j)/w) − ln Φ̄(ζ_c).

*Proof.* The first is the mixture's tail; the second keeps one term. ∎

The index depends on the offsets realised along this q, which the centre and the spread do not carry. Sizes
[computed, `subcentres.py`]: one sixteenth of the rows offset by 1.5 spreads at ζ = 4 with w = 0.87 multiplies the
count by at least 4.0, and by 2 spreads by at least 21; an offset of one spread does not raise it. With 16 equal
sub-populations whose offsets are normal with root mean square s, the standard deviation of ln p_c between clusters
of equal ζ is 0.14, 0.51 and 1.09 at ζ = 4 for s = 0.3, 0.5 and 0.65, and 0.23, 0.84 and 1.77 at ζ = 5. The radius
law of chapter 1, §1.8 (rms residual ∝ K^(−0.053)) puts the residual energy that 16 sub-centres explain at about a
quarter, that is s near 0.5 if a query sees that share [my arithmetic]; on LAION text the sub-centres' offsets along
q are 0.013 rms (§6, Open, item 10) [measured], and the chapters do not give σ_c for that index.

**Conjecture 3.2.** [conjecture] On in-distribution queries a summary of J sub-centres and 16 − J directions, used
only to price whole clusters, has a smaller mean |ln p̂_c − ln p_c| at ζ between 3 and 5 than 16 directions, for some
J ≥ 4. On OOD queries it does not, because in an effective dimension of several hundred the tail is single rows.

**Target 3.3** (the tilted second moment). Under model R with a direction law that depends on the scale, the spread
that enters Proposition 1.2 is that of the rows the tilt selects, qᵀΣ_c^(θ)q with Σ_c^(θ) the second-moment matrix of
the residuals weighted by exp(θ²ν_i²ς²/2). State and prove the form of the Bayes index, and the loss, by Theorem
6.5.1, of using Σ_c. If the outer rows of a cluster lie towards its neighbours, the stored directions should be
theirs.

### 3.3 to 3.9 in brief

- *Mechanism*: the order and the stop (fewer clusters), approximate modes. Clusters are read whole, so the layout that
  shelved sub-clusters (§6.23) is untouched.
- *Store*: 16n bytes a cluster in place of, or beside, the directions; k-means inside each cluster at build. Query:
  16 dot products, as now.
- *Prize*: as read units, 16 sub-clusters cut rows 2.3, 3.6 and 2.1 times (§6.23) [measured]. As a price for whole
  clusters the gain is unmeasured and must be smaller. Guess: 1.1 to 1.4 in distribution, nothing on OOD.
- *Prior art, ruled out*: this is feature F1 of `hierarchy/policy.md` §11.5, listed as open in chapter 6 (Open, item
  3). It is not new. What this file adds is Proposition 3.1's size, the equal-bytes question and Target 3.3. Moment
  tensors of mixtures having low rank is the method of moments for latent-variable models (Anandkumar and others)
  [cited, unchecked].
- *Falsification*: one replay on the dumps of `hierarchy/theory/hier.py`, pricing whole clusters by
  Σ_j n_j·Φ̄((t − q·a_j)/σ_j(q)). *Bar*: 1.3 times fewer rows than the exact-σ order at recall 0.9 on yahoo.
- *Other metrics*: any score linear in the row.
- *Risks*: it overlaps a measured, shelved design; a tilted fit needs a query model at build.

## 4. Direction 4: a stop valid on a hazard floor

### 4.1 The idea, and what was refuted

A2.2 shows that a stop fed by a pooled sample cannot be valid for every shape: an atom of mass 1/(4·n_pool) far above
the sample is invisible to it and holds the misses. The notes leave open a restricted class, and name three: a
hazard rate bounded below, a log-concave tail, a known end of the support. Two findings first.

- **The log-concave class is contradicted by the record.** From A2.4's table the decay rate between 3 and 4, 4 and 5,
  5 and 6 spreads is 1.98, 1.96, 1.98 (yahoo), 2.43, 2.40, 2.25 (LAION text), 2.81, 2.47, 2.02 (LAION, corpus rows)
  and 3.61, 2.88, 1.81 (glove) [my arithmetic on the record]. A log-concave tail has a non-decreasing rate; the
  normal's is 3.70, 4.70, 5.68. On three pools of four the rate falls.
- **A class of bounded moments does not exclude the atom.** An atom of mass 1/(4·n_pool) at height ζ* fits under the
  normal law's own 2p-th moment whenever ζ* ≤ ((m_2p − 1)·4·n_pool)^(1/2p). For n_pool = 4,000 that is 13.4, 7.8, 6.0,
  4.8 and 4.5 for 2p = 4, 6, 8, 12 and 16, and never below √(2 ln(4·n_pool)) = 4.4 [computed]. The stop decides at 3.7
  to 3.8.

### 4.2 The mathematical target

**Proposition 4.1** (a stop on a hazard floor, one-shot). [proved, unrefereed, in A2.2's one-shot setting; the
sequential form a sketch] Let 𝒢(u, χ) be the shapes G with G(ζ) ≤ G(ζ′)·exp(−χ(ζ − ζ′)) for all ζ ≥ ζ′ ≥ u. Let Y be
the number of the n_pool pooled draws at or above u, Ĝ⁺ the upper Clopper–Pearson limit for G(u) at level η, and
M⁺ = Σ_{c unread} v_c·Ĝ⁺·exp(−χ·(ζ_c(t̂) − u)), every unread cluster having ζ_c(t̂) ≥ u. Under A2.1's hypotheses with
G ∈ 𝒢(u, χ), a rule that stops only when M⁺ < (1 − r)·k has E[Miss; stop] ≤ (1 − r)·k + η·k.

*Proof.* On the event G(u) ≤ Ĝ⁺, of probability at least 1 − η, G(ζ_c) ≤ Ĝ⁺·exp(−χ(ζ_c − u)) for every unread c, so
M ≤ M⁺ < (1 − r)·k, and E[Miss | the sample] ≤ M by A2.1, items 1 and 2, the unread scores being independent of the
sample. Off the event Miss ≤ k. ∎

The sample it needs is of order ln(1/η)/G(u), a few thousand rows at u = 2.5, whatever W is; A2.2's bound for all
shapes is (3/32)·W/((1 − r)·k). A2.2's atom is excluded because the hazard is zero below it. A sequential form needs a
confidence sequence in place of the one-shot limit, which is where "the stop selects its own low estimates" (A2.5)
enters; that is the gap.

### 4.3 to 4.9 in brief

- *Mechanism*: the stop, approximate k-NN. *Store*: nothing; χ and u are constants of the class.
- *Prize*: none in rows. With χ at the lowest recorded rate (1.8 to 2.0) and a true rate of 2.4 to 2.8, the bound
  over-predicts 1.8 to 11 times at 1.5 to 2.5 spreads above u, which moves the stop 0.25 to 0.9 spreads later
  [computed, `radial_numbers.py`]; A2.6 found that even the test queries' own shape reads 1.1 to 4.3 times the built
  stop's rows for a nominal 0.9. What it buys is a statement.
- *Ruled out*: this is §8.3's statistic with a one-sided class bound, so §8.3's verdict on rows applies to it, and
  the premise M3 fails in the three ways of A2.5 whatever the class. It differs from the dropped stop only in being
  valid on a stated class, which §8.3 lists as what would reopen the question.
- *Falsification*: the lowest decay rate per (cluster, query) on the dumps above u. If the 1st percentile is under
  1, no useful χ exists.
- *Other metrics*: any, the statement being about standardised scores. *Risk*: a true neighbour is an atom, and a
  near-duplicate of the query in an unread cluster breaks any floor.

## 5. Examined and found hopeless

**5.1 Sound exclusion of a cluster from moments, sums of squares or duality.** Three obstacles, each enough.

- *Exactness.* The certificate N_c(q, t) ≤ B_{2p} needs the moments along q exactly. Its thresholds are in §2.2; the
  best any moment method can do is the Chernoff bound with the exact moment generating function, N_c ≤ n_c·exp(−ζ²/2)
  for a normal law, which excludes at √(2 ln n_c) = 3.72 for n_c = 1,000 against an expected largest row at 3.24, and
  the Markov bound of order 2p alone gives 7.40, 4.97, 4.24, 3.96 for 2p = 4 to 10 [computed].
- *The remainder.* A summary that knows q on a subspace and bounds the rest by Cauchy–Schwarz pays ‖q_⊥‖ times the
  largest residual norm, which already "prunes nothing" (§6.27).
- *Uniformity.* **Proposition 5.1.** [proved, unrefereed] For every p ≥ 1 and every cluster,
  sup_q (Σ_i (q·r_i)^(2p))^(1/2p)/σ_c(q) ≥ max_i ‖r_i‖_{Σ_c⁻¹} ≥ √(rank Σ_c), the supremum over q in the range of
  Σ_c and the inverse taken there. *Proof.* Take q = Σ_c⁻¹r_i: then q·r_i/σ_c(q) = ‖r_i‖_{Σ_c⁻¹}, and one term bounds
  the sum from below. And
  ‖r_i‖²_{Σ_c⁻¹} = n_c·h_ii with h_ii the leverages, which sum to the rank. ∎ So no statement "every row of c scores at
  most μ_c + C·σ_c(q)" holds for all q with C below √768 ≈ 27.7 when n_c > n, by any degree of sum-of-squares
  certificate. Degree 2 is the S-lemma, which is Cauchy–Schwarz in the best metric.

**5.2 The moment generating function as a kernel density.** Σ_i exp(θ·q·x_i) is a Gaussian kernel sum at bandwidth
θ^(−1/2), and the tilt that matters is θ ≈ ζ/σ_c ≈ 200 for σ_c = 0.02. At that bandwidth the sum is its few largest
terms, random features have an additive error n_c/√D against a target of order exp(−θ(1 − t)), and a Taylor polynomial
needs degree about e·θ·(range of q·r), 15 to 30. The polynomial method for kernel density (Alman, Chu, Schild and Song;
Karppa, Aumüller and Pagh) [cited, unchecked: from the brief] works at bandwidths where many points contribute.

**5.3 Sketching the tensor.** A sketch of dimension D of Σ_i r_i^(⊗p) estimates (q·r_i)^p with variance of order
n_c·‖q‖^(2p)‖r‖^(2p)/D [cited, unchecked, for TensorSketch], so seeing one row at ζ needs D of order n_c·(n′/ζ²)^p
with n′ = tr Σ_c/σ_c(q)², several hundred for OOD queries: 10⁷ numbers a cluster at p = 4 [my arithmetic].

**5.4 Spherical harmonics in the ambient frame.** By Funk–Hecke the degree-ℓ part of q ↦ N_c(q, t) is the degree-ℓ
part of the cluster's measure times the cap's Gegenbauer coefficient. In the Hermite limit, the share of the
indicator's energy in degrees up to L is [computed]:

| height of the threshold | L = 4 | 8 | 16 | 32 | 64 | 256 |
|---|---|---|---|---|---|---|
| 4 (the cluster's own frame) | 0.09 | 0.49 | 0.65 | 0.76 | 0.83 | 0.92 |
| 13.9 (t = 0.5 on the sphere of ℝ⁷⁶⁸) | 0 | 0 | 0 | 0 | 0.33 | 0.71 |

In the ambient frame nothing lies below degree 32, and the space of degree-2 harmonics already has 295,295
dimensions against 1,000 rows. The cluster's own frame rescues the degree (8 to 12), and §5.1 and §5.3 then apply. A
two-sided polynomial converges slowly at any height (the jump); the one-sided polynomial of §2.2 is the right object.

## 6. My ranking, and what I would do first

1. **Direction 1** is the only one that names something a cluster summary can know about the single-row tail, fits
   the recorded tails with one parameter, costs bytes in the tens per cluster, and acts on both levers of
   `00-headroom-audit.md` §3 (rank 1, the first-level pass; rank 2, the order). Its prize is uncertain by an order of
   magnitude because it turns on one unmeasured number, the spread of a row scale within a cluster.
2. **Direction 2** for its experiment: the ladder splits the clairvoyant factor by moment order and, in its second
   arm, into the clusters' shapes and the realisation. That tells every proposal that prices clusters what is there
   to be had. Proposition 2.1 is worth writing down whatever the outcome. I do not expect a stored form to follow.
3. **Direction 3** is a known open feature with a sharper statement. Run it only if the ladder's second arm shows
   the shapes worth 1.3.
4. **Direction 4** closes an open item in the narrow sense and saves no rows.

**First**, in one day on the existing dumps and before any proof: test 1 and test 2 of §1.7 (the rescaled tail, and
the neighbours' quantile by scale, for the three candidate scales), and the two arms of the ladder of §2.7 in the same
pass, since all of them read the same per-row scores. If a scale brings the decay rate above 3.5, the next steps are
the replay of §1.7, item 3, and the proof of Target 1.4 for a fixed cluster. If none does, the heavy tail is not
radial, Direction 1 reduces to a small correction from the key, and the ladder's second arm says whether anything at
the cluster level is worth storing. My expectation, from the models, is that most of the recorded clairvoyant factor
over whole clusters is realisation, and that the work to be saved is in which rows of a read cluster are touched.

## 7. Outside the lens

- **The spread costs as much as a first-level pass.** 16n + 136 bytes a cluster is 12.4 KB at n = 768, which is 12
  bytes a row at 1,000 rows a cluster and 6 at 2,000 [my arithmetic]. A cluster priced by its spread has paid a third
  to two thirds of what reading every row's first level costs, and that pass would give each row's estimate. Whether
  pricing should be a partial read is a question for the lens on rows.
- **Given the centre scores, the query is known** when K > n and the centres span. Any argument that averages over
  "queries with the same statistics" (A2.1's reading of its expectation; Proposition 1.1 here) is then about a model
  of the scores or about one cluster, not about a set of real queries.
- **Several anchors.** The support function of a cluster is sublinear, so for λ_j ≥ 0,
  max_{x∈c} q·x ≤ Σ_j λ_j·hi_{c,j} + ‖q − Σ_j λ_j p̂_j‖·R. The index uses one anchor a query. Proposition 1.8.3 bounds
  the gain of choosing among A summaries, not of combining them. I expect the sum of maxima to be loose, and did not
  compute it.
- **How much of the clairvoyant ceiling is the realisation.** `00-headroom-audit.md` §3 notes that no measurement
  says. In model M3 with a normal shape, where the ζ-order is the best static order and the whole factor is the
  realisation, the ζ-order's rows over the clairvoyant order's are, at recall 0.8 / 0.9 / 0.95 with K = 500 and
  2,000 rows a cluster (`normal_gap.py`, 30 queries; a cluster is a coarse unit here, so ±0.2) [model]:

  | centres spread, in within-cluster spreads | 1.0 | 1.75 | 3.0 |
  |---|---|---|---|
  | normal within-cluster law | 1.50 / 1.80 / 3.06 | 1.10 / 1.29 / 2.17 | 1.02 / 1.10 / 1.27 |
  | radial mixture, cv 0.15 | 3.03 / 3.79 / 6.81 | (K = 1,000: 1.64 / 2.48 / 5.16) | 1.06 / 1.21 / 1.82 |

  The measured factors at 0.9 and 0.95 are 1.7 and 2.6 (yahoo), 3.1 and 4.7 (LAION text), 5.5 and 8.8 (glove). So a
  factor of up to about 2 at recall 0.9 can be realisation alone, and with a heavier within-cluster law the
  realisation is larger still. The second arm of the ladder of §2.7 is the measurement that separates it from what a
  summary could store.

## Symbols

| Symbol | Meaning |
|---|---|
| N_c(q, t), E_c[·] | the number of rows of c scoring at least t; the average over the rows of c |
| â_i, x_{i,m}, u_i, q_m, q̂_m | a row's key x_i·m̂; its part orthogonal to m̂, and that part's direction; the same for q |
| ν_i, ν̃_i | a row's scale; the scale over its root mean square in the cluster |
| ς_c(q) | the spread of the standardised cosine in model R, one number per cluster and query |
| a_c(ζ) | the tail factor: E_c[Φ̄(ζ/ν̃_i)] = Φ̄(ζ/a_c(ζ)) |
| T_{n−1} | the tail of one coordinate of a uniform unit vector in ℝ^(n−1) |
| P_j, CD_m(z) | orthonormal polynomials of a law; Σ_{j≤m} P_j(z)² |
| B_{2p}(c; t) | the sharp bound on N_c(q, t) from the cluster's first 2p moments along q |
| skew, kurt | the skewness and excess kurtosis of a standardised law |
| θ, Σ_c^(θ) | a tilt; the second-moment matrix of the residuals under the tilt's weights |
| 𝒢(u, χ), Ĝ⁺, M⁺, n_pool | the class of shapes with hazard at least χ above u; an upper confidence limit for G(u); the bound on M; the pooled sample's size |
| cv | a coefficient of variation |
| h_ii | the leverage of row i in its cluster |
