# 02. Complexity measures of the data: what governs the read, and what can be exploited

24 November 2026. One of eight proposal files of the idea-generating phase. The lens is the complexity of the data:
which measurable property of a corpus and a query law governs the clusters and rows an approximate query reads, whether
a theorem ties the read to it, and whether an index can attain the bound. Nothing here was run against data. The
computations are numpy simulations of stated models and evaluations of formulae. The scripts are in the session's
scratchpad, `/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad/` (`sim1_ib.py`,
`sim2_law.py`, `sim3_spectral.py`, `calc_extrap.py`, `calc_misc.py`, the first three with a `.txt` of their output);
the scratchpad is not durable, and §9 states each script's method and its numbers. Nothing here is refereed. Every
reference to the literature is from memory or from a search summary and is [cited, unchecked] unless it says
otherwise. The owner's input of 24 November (`../inputs/cluster-size-2026-11-24.md`, "the leaves study") arrived while
this was being written; §2.0 says what these measures predict for its figures, and the falsification bars are set
above its noise floor.

**The answer in eight lines.**

1. **No single intrinsic dimension predicts the exponents.** The expansion constant, the local intrinsic dimension
   and n_eff each enter, but the read is governed by two radii and the angle between them: the radius of a cell and
   the radius of the neighbourhood. On an isotropic corpus of dimension n_int the share of rows read is, to first
   order, the mass of the cap whose angle is the hypotenuse of the right spherical triangle on those two radii
   (Direction 2). From it, u = sin²θ_K·cos²θ_N / sin²θ_KN and v = sin²θ_K·sin²θ_N / sin²θ_KN, which are not constants.
2. **The law has no fitted parameter and holds in a toy.** On 16,000 to 256,000 rows uniform on the sphere of ℝ²⁰ it
   predicts the rows read by the centre order to recall 0.9 and 0.95 within 10% to 19%, where the Gaussian tree
   model (6.8) with the measured share and height is 1.3 to 2.1 times high [model] (§9.2). The same toy reproduces
   the measured form of chapter 6, §6.11: u = 0.40 to 0.46, v = 0.43 to 0.48, u + v = 0.86 to 0.89.
3. **So the measured law's form is not evidence of structure.** Three toy corpora of different geometry all give
   u + v between 0.86 and 1.00 at these sizes (§9.2). What differs between them is how v moves with N, which decides
   the read at 10⁸ to 10⁹.
4. **Under densification the explained share ϑ is a function of K, not of ln K / ln N.** The three measured
   profiles of `program/approximate/CLAIMS.md` A1.7 fit ϑ(K) = 1 − K^(−2/n_quant) with one number each, n_quant = 22.7
   (yahoo), 22.4 (LAION text) and 30.7 (glove), to 2% to 4% of 1 − ϑ over 64 ≤ K ≤ 38,000 [computed] (§2.2). The assumption
   that the profile is fixed in entropy position, which the model at K ∝ √N uses, is not what a fixed corpus law gives.
5. **The general theory is a test against independence** (Direction 1). A cell-reading index decides, for each row,
   between "a neighbour of q" and "unrelated to q" from the row's cell alone. The information the cell carries about
   the query bounds the read (Lemma 1.1, proved), the best partition is an information bottleneck, and for a
   Gaussian channel the exponent is a reverse water-filling over the squared canonical correlations between
   queries and their neighbours. The local exponent u is the water level. The two-radius law is its isotropic case.
6. **Where a gain can be: the partition's metric for OOD queries.** k-means spends its ln K nats where the rows
   vary; the bound spends them where queries are informative about neighbours. When the two differ a toy loses 5.7
   to 68 times in rows (§9.1). For in-distribution queries on an isotropic corpus k-means attains the exponent, which
   agrees with chapter 8, §8.4. Whether real OOD queries are of the first kind is one day's computation.
7. **The best cell size has a one-line rule that includes routing**: at the optimum the centres cost u times what
   the rows cost, so routing is u/(1 + u) of the query, about a third (§2.3). The leaves study's figures put the best
   flat index at about N^0.5 for image queries.
8. **For the exact modes these measures add nothing** beyond chapter 4's shell law. They explain one thing: a
   certified bound must use the triangle inequality's reach where the approximate mode uses Pythagoras', and at
   equal radii the two differ by 2^(n_int/2), about 1,000 for n_int = 20 (§2.8).

**Ranking**: Direction 1, then 2, then 3, then 4 (§7).

---

## 0. Setting, sources, local symbols

Chapter 0's symbols hold: n is the ambient dimension, N the rows, K the cells, k the answer size, τ_k the k-th best
score, μ_c = q·m_c, σ_c(q)² = qᵀΣ_c q, rad_c² = 1 − ‖m_c‖², γ_i the eigenvalues of Σ_Q^½ Σ_R Σ_Q^½. From chapter 4:
n̄ = N/K, the exponents u and v of rows ∝ n̄^u·N^v, Φ for the share of rows read, n_int for an intrinsic dimension,
C_exp for the expansion constant. From chapter 6: ϑ for the share of a query's score variance that a set of cells
explains, Φ̄ for the standard normal survival function, the recall target r (as in §6.20; the residual is written
x − m_c here). The symbols this file adds are listed at its end; the ones needed at once are these.

- **The two radii.** θ_K is the angle between a row and its cell's centre direction, and θ_N the angle between a
  query and its k-th neighbour; θ_KN is defined by cos θ_KN = cos θ_K·cos θ_N. On an isotropic corpus
  sin²θ_K = 1 − ϑ(K) = rad², the mean residual energy.
- **The neighbour channel.** (X, Q) is a pair drawn by taking a query Q from the query law and X uniformly from its
  k nearest rows. P_X is the law of a uniformly chosen row. ϱ_1 ≥ ϱ_2 ≥ … are the canonical correlations of (X, Q).
- I(·;·) is mutual information in nats (not §6.1's information I), KL(·‖·) relative entropy, and
  kl(r‖Φ) = r ln(r/Φ) + (1 − r) ln((1 − r)/(1 − Φ)) its binary form.
- Ū_m(y) = Pr[U ≥ y] for U one coordinate of a uniform unit vector in ℝ^m (chapter 0's U_j, with m for d_j).
- z_N is the height of τ_k above the mean of the query's scores in units of their standard deviation.

**Sources read.** `04-cost-laws.md` in full; `06-approximate.md` opening, §6.1 to §6.3, §6.5 to §6.8, §6.11, §6.12,
§6.14, §6.15, §6.19 to §6.24, §6.27 and Open; `08-ruled-out.md` table, §8.1, §8.4, item 8.9.2;
`07-open-problems.md` §7.1 and §7.4; `program/approximate/CLAIMS.md` A1.4 to A1.7; `program/partition/CLAIMS.md`
P1.7 and P4.2; `program/library/partition.md` §4 to §6; `research/sublinear/REPORT.md` §3.4, §4, §5.4 to §5.6;
`research/embedding-entropy/REPORT.md`; the leaves study as carried in `../inputs/`; and §2 and §3 of
`00-headroom-audit.md` in this directory.

**Tags.** Statements proved here are short and carry [proved, unrefereed]. Simulations of a stated model are
[model], evaluations of a formula [computed], and figures from the chapters keep the chapter's tag.

---

## 1. Direction 1: the read is a test against independence

### 1.1 The idea

An index that reads whole cells makes one decision per row: read it or not. It makes that decision knowing only the
row's cell. So, row by row, it is testing the hypothesis "this row is one of q's neighbours" against "this row is
unrelated to q", from an observation that has been compressed to ln K nats. The share of rows read is the test's
false-alarm rate, and one minus the recall is its miss rate. Statistics has known for forty years what the best
trade between those two is when one side is compressed: it is set by the mutual information that the compressed
description keeps about the other side, and the best compression is what is now called an information bottleneck.

This turns "how hard is this corpus for this query law" into one object, the joint law of a query and its
neighbour, and "how good is this partition" into one number, the information a row's cell carries about the query
whose neighbour it is. For jointly Gaussian pairs that information has a closed form. Its ingredients are the
canonical correlations ϱ_i between queries and their neighbours, and a partition of K cells is a budget of ln K nats
to spread over the canonical directions. The best spread is a reverse water-filling, and the water level is the
exponent u of the read law.

### 1.2 The mathematical target

**Setting.** Rows are drawn independently from P_X on the unit sphere. A **partition** is a measurable map c from
the sphere to {1..K}, fixed independently of the particular rows and queries it is judged on (k-means cells in the
limit of many rows a cell are of this kind; a partition that memorises its corpus is not). A **static rule** is a
map V from queries to sets of cells, which may use any statistics of the cells. Its recall is
r = Pr[c(X) ∈ V(Q)] under the neighbour channel, and its read share is Φ = Σ_c w_c·Pr[c ∈ V(Q)], with
w_c = P_X(c(X) = c). Write π^c for the law of c(X) under the neighbour channel, the cells' share of neighbours.

**Lemma 1.1** (the read is bounded by what the cell knows about the query). [proved, unrefereed] For every partition
and every static rule,

    kl(r ‖ Φ) ≤ I(c(X); Q) + KL(π^c ‖ w),      and so      Φ ≥ exp(−(I(c(X); Q) + KL(π^c ‖ w) + ln 2)/r).

*Proof.* Under the neighbour channel the pair (c(X), Q) has some law P₁, and "the row's cell is read" is an event A
in that pair with P₁(A) = r. Under P₀ = w ⊗ P_Q, the law of an unrelated row's cell and a query, P₀(A) = Φ.
Relative entropy cannot increase under the map (c, q) ↦ 1[c ∈ V(q)], so KL(P₁‖P₀) ≥ kl(r‖Φ). And
KL(P₁‖w ⊗ P_Q) = KL(P₁‖π^c ⊗ P_Q) + KL(π^c‖w) = I(c(X); Q) + KL(π^c‖w). The second form uses
kl(r‖Φ) ≥ r·ln(1/Φ) − ln 2. ∎

The first term is the information a cell carries about the particular query. The second is query-independent: it
is the gain from reading first the cells that hold many queries' neighbours (hub cells), and it vanishes when
neighbours are spread like rows. Because c(X) is a function of X taking K values, I(c(X); Q) ≤ **IB(ln K)**, the
information-bottleneck function of the channel, IB(R) = sup{I(T; Q) : T − X − Q, I(T; X) ≤ R}. The lemma is a weak
converse: it loses the factor 1/r. In the toy of §9.1 the rows read are 2.6 to 21 times above this floor. It is stated
for static rules; what a rule that adapts to the scores it has read can add is bounded by Theorem 6.4.2.

Two consequences need no model.

- *An exponent cannot exceed the channel's contraction coefficient.* With η_ch = sup_T I(T; Q)/I(T; X), the
  strong-data-processing coefficient of the channel from X to Q, I(c(X); Q) ≤ η_ch·ln K, so when neighbours are
  spread over cells like rows (π^c = w), Φ ≥ ½^(1/r)·K^(−η_ch/r) for every partition and rule. For a Gaussian channel η_ch = ϱ_1² [cited, unchecked: Ahlswede and Gács 1976; Anantharam, Gohari, Kamath
  and Nair 2013].
- *For a fixed corpus the same inequality is the clairvoyant bound.* If c may depend on the corpus, the right side
  is, for cells of equal size, ln K less the mean entropy of a query's neighbours over cells, which is what the
  clairvoyant order of §6.1 attains. The lemma separates what a partition of the space can know from what a realisation happens to hold.

**Model 1.2** (the Gaussian channel) [model; the formula cited, unchecked]. Let (X, Q) be jointly Gaussian with
canonical correlations ϱ_i in coordinates where X is white. Then

    IB(R) = max { Σ_i −½ ln(1 − ϱ_i²·(1 − e^(−2R_i))) :  R_i ≥ 0,  Σ_i R_i = R },

attained by R_i = ½ ln⁺( ϱ_i²(1 − λ) / (λ(1 − ϱ_i²)) ) with the multiplier λ set by Σ_i R_i = R. Coordinates with
ϱ_i² ≤ λ get no rate, and dIB/dR = λ. [Chechik, Globerson, Tishby and Weiss 2005 give the Gaussian bottleneck in
parametric form; the per-coordinate form here is my restatement, checked in the one-coordinate case, where a
description at rate R explains a share 1 − e^(−2R) of X, and numerically in §9.1.]

**Conjecture 1.3** (the water-filling read law). [conjecture] Let the neighbour channel be Gaussian with n
coordinates, and let n, ln K and ln(N/k) grow in proportion. Then for every fixed r in (0, 1):

1. *Converse with the right constant.* Every partition into K cells and every static rule has
   −ln Φ_r ≤ IB(ln K) + O(√IB).
2. *Achievability.* Voronoi cells of K centres drawn in the metric that gives canonical coordinate i the variance
   1 − e^(−2R_i), read in decreasing Gaussian likelihood ratio, attain −ln Φ_r = IB(ln K) − z_r·√V + o(√IB), with z_r
   the normal quantile of r and V the variance of the information density ln(dP(c|q)/dw_c) over neighbour pairs.
3. *The exponent is the water level.* Along K at fixed N, u = −∂ ln Φ/∂ ln K → λ(K). It starts at ϱ_1² and falls as
   K grows.

For coordinates that are independent and identically distributed, (1) and (2) are the theorem on testing against
independence under a rate constraint [Ahlswede and Csiszár 1986] and, for bucketing schemes in which a row may sit
in several buckets, Dubiner's bucketing information [Dubiner, IEEE Trans. Inf. Theory 2010, arXiv:0810.4182;
abstract read through a fetch summary]. What would be new: unequal ϱ_i at finite n, the second-order term at a
fixed recall, a partition in place of overlapping buckets, and the identification of the fitted u with λ.

**Proposition target 1.4** (what k-means loses). [conjecture, in Model 1.2] k-means on the rows allocates its rate
by the rows' variances, R_i^km = ½ ln⁺(Var X_i / λ′), and so attains
E_km(K) = Σ_i −½ ln(1 − ϱ_i²(1 − e^(−2R_i^km))) ≤ IB(ln K), with equality only when the two allocations coincide.
The loss IB − E_km is computable from two spectra when the rows' principal axes are the canonical ones, and from
the two matrices otherwise. When the neighbours of a Gaussian query are no more than the extremes of a Gaussian
background, ϱ_i is proportional to the row variance along axis i; to first order in small ϱ_i the bottleneck
metric is then the queries' second-moment metric, and the statement reduces to P1.7 of
`program/partition/CLAIMS.md`.

**The isotropic case is Direction 2.** On the uniform sphere of ℝ^(n_int) every ϱ_i is cos θ_N and a K-cell
description explains 1 − K^(−2/n_int), so IB(ln K) = −(n_int/2)·ln(1 − cos²θ_N·cos²θ_K) and λ is
sin²θ_K·cos²θ_N / sin²θ_KN. Plain Voronoi cells attain it to first order.

**Trees.** In the same model a beam over L levels of centres, with the fan-out chosen best, costs
N^(1 − ϱ²L/(L + ϱ²)) centre scores and rows together when all ϱ_i = ϱ and n is large against ln N: 1/(1 + ϱ²) for a
flat index, tending to 1 − ϱ² as L grows [model; `calc_misc.py`: for ϱ² = 0.5, 0.667, 0.600, 0.571 at L = 1, 2, 3
and limit 0.500]. The limit is the exponent of the best list-of-points scheme at near-linear space, which chapter 4,
§4.2 cites from Andoni, Laarhoven, Razenshteyn and Waingarten as ξ_q = 1 − s_m². So in the random-instance model a
tree of centres read by a beam is not a weaker family than hashing; a flat list is, by ϱ⁴/(1 + ϱ²) in the exponent.
This is A1.4's beam exponent on the diagonal profile, read in the hashing literature's units.

### 1.3 Mechanism

Which reads: clusters, and through them rows, in approximate k-NN. Which queries: OOD first, and filtered queries
whose visible set shifts the channel. Three uses, in increasing cost.

1. **A floor on the data.** Estimate the ϱ_i of the neighbour channel from (query, neighbour) pairs, evaluate IB and
   E_km at the index's K, and compare with the measured −ln Φ. It says how much of the gap to the clairvoyant order
   (1.7 to 5.5 times at recall 0.9, `00-headroom-audit.md` §2.1) any partition of the space could close, within
   the Gaussian proxy.
2. **The stored directions and the routing key in the channel's metric.** The 16 directions a cluster stores for
   σ_c(q) are its covariance's leading directions. Under the query law the leading directions of Σ_Q^½ Σ_c Σ_Q^½
   minimise the mean error of qᵀΣ_c q at equal bytes. Theorem 6.5.1 puts the tolerance at about 5% at ζ = 3, and for
   text queries the offsets are generic to each cluster's covariance (n′ ≈ n, chapter 6, §6.6).
3. **The partition's metric.** Cells cut in the bottleneck metric, for the approximate order. This changes what the
   exact path's clusters are, so it is last.

It does nothing for the exact modes: a sound interval cannot use a likelihood.

### 1.4 What the index would store and compute

- *Floor (use 1)*: nothing stored. One exact scan for 10⁴ sample queries at build (10⁴·N·n multiply-adds; at 1M and
  n = 768 about 8·10¹²), an n × n singular value decomposition per query family, and a water-filling.
- *Use 2*: the same 16n + 136 bytes a cluster as today; the build's subspace iteration runs on Σ_Q^½-mapped rows.
  A key in the channel's metric is qᵀW m_c for a fixed n × n matrix W: one n² product per query, then K dot products
  as now.
- *Use 3*: no new bytes; k-means on linearly mapped rows.

### 1.5 The prize

A guess, bounded on both sides by measured figures.

- *In distribution*: nothing in the exponent is expected. On an isotropic corpus k-means attains IB, and §8.4 found
  no partition ahead of k-means beyond twice the seed spread on in-distribution decisions.
- *OOD*: unknown, and the floor computation decides it. Two measured signs that the cells carry less about a text
  query's neighbours than their variance share suggests: on LAION text the neighbours' centre score falls 0.30
  short of regression to the mean, and the centre order needs 1.9 times the Gaussian model's rows where it needs
  0.55 times on yahoo and 1.4 times on glove (`CLAIMS.md` A1.7 items 3 and 6) [measured]. In a toy whose channel favours the
  directions of low row variance, plain k-means reads 5.7 times (mild) to 27 times (extreme) the rows of the
  bottleneck metric at recall 0.9 and K = 1,024 [model] (§9.1). My guess for real text queries is 1.2 to 2 times in
  rows from uses 2 and 3 together, and it could be nothing.
- *As a floor*: it would turn "attainability unknown" in rank 2 of the headroom audit's table into a number.

### 1.6 Prior art, and the ruled-out chapter

- Known: testing against independence under a rate limit and its exponent (Ahlswede and Csiszár); the Gaussian
  bottleneck (Chechik and others); Dubiner's bucketing information for the planted-pair problem, which is the
  closest prior art and which I have not read beyond its abstract; hypercontractive lower bounds for hashing and
  for list-of-points schemes (Motwani, Naor and Panigrahy; O'Donnell, Wu and Zhou; Andoni and others). Three
  searches found no paper that states the read of an inverted file as a bottleneck curve of the query–neighbour law,
  gives a single-shot bound for partitions, or measures canonical correlations of a neighbour channel for
  cross-modal queries. That is absence in a short search, not proof of novelty.
- §8.4 (alternatives to k-means): its schemes changed the partition for coding cost, at K = 200 on in-distribution
  decisions. This direction concerns the approximate order, predicts no gain there, and predicts a gain only where
  the channel's canonical directions and the rows' variances disagree. P1.7 (k-means in the queries' second-moment
  metric) is the special case of Proposition 1.4 noted above; P1.7's own reservation, that neighbours live in the
  tail and a variance does not describe them, is what a likelihood-ratio objective addresses. P4.2
  (neighbour-graph partitions) maximises the same information for a fixed corpus with rows as queries, and
  Lemma 1.1 says why it then needs a learned router: the gain is in the realisation, not in a rule on the space.
- §8.1 (block norms) found that for OOD queries "the lever is the basis". This is the same lever one level up.
- §6.27 rejected a second assignment of rows and sign codes of centres; neither is proposed.
- *A computable ceiling that I tested and set aside.* For a fixed corpus, the mean over cells of the share of
  neighbour links kept inside a cell is at most the mean of the K largest eigenvalues of the normalised k-NN graph
  (Ky Fan). On 6,000 rows uniform on the sphere of ℝ²⁰ the ceiling is 0.57 to 0.80 where k-means keeps 0.20 to
  0.50 [model] (§9.3). It is true and too loose to rule a graph partition in or out.

### 1.7 Cheapest falsification

One day, no build, on dumps that exist (the 200k BioCLIP-2 sample with its 369 + 361 text prompts and 49,978
held-out rows; the LAION replay dumps).

1. Form neighbour pairs at k = 10 and k = 100 for held-out rows and for text prompts. Estimate ϱ_i with shrinkage,
   for corpus-centred rows and, separately, for residuals within clusters.
2. Evaluate IB(ln K) and E_km(K) at K = 200 and 1,000.

*Bar.* The direction is dead as a design if, for text prompts, exp(IB − E_km) is below 1.25, since the leaves study
resolves 8% to 15% with three seeds and 1,000 queries. It is dead as a floor if the Gaussian proxy puts IB below the
measured −ln Φ of the built order by more than the dispersion term, which would show the channel is too far from
Gaussian for the proxy to bound anything. If it passes, the second day is a replay (no encode) of use 2 on three
seeds and 1,000 queries, with the bar at 20% fewer rows at equal recall for text queries and no loss beyond 8% in
distribution.

### 1.8 Other metrics

The lemma and the bottleneck use no metric: they need only the joint law of a row and the query it answers. They
hold for L2, for inner products on vectors of unequal norm, and for a learned similarity. The Gaussian closed form
needs second moments to carry the channel, which fails for strongly clustered or discrete data.

### 1.9 Risks

- The Gaussian value is neither a floor nor a ceiling for a non-Gaussian channel; only Lemma 1.1 is unconditional,
  and its information term is hard to estimate from above in hundreds of dimensions.
- 730 text prompts give 7,300 pairs at k = 10 in 768 dimensions; the ϱ_i need shrinkage and the training prompts.
- A channel fitted to one query family serves that family. The build already faces this choice for its bases
  (chapter 7, §7.3, "a basis per query family").
- Conjecture 1.3 may be a restatement of Dubiner's theorem once that paper is read.

---

## 2. Direction 2: the two-radius law

### 2.0 What the leaves study says, and what these measures predict for it

The leaves study (LAION-400M, 0.48M to 9.65M rows, 512 dimensions, 1,000 text and 1,000 image queries; not checked
by this track) gives four things that bear on this direction.

1. *Exponents.* Approximate time grows as N^0.4 to N^0.66 under today's rule and as N^0.42 for image queries at
   2,000 rows a cluster. Time is routing plus rows, and routing grows as N at a fixed cell size. With a mean routing
   share of 0.15 to 0.25 over the range (it is 14% to 34% at 9.65M), the two image slopes, 0.42 fixed and 0.55 under
   today's rule (n̄ ∝ N^0.60 over 0.96M to 9.65M), give v = 0.23 to 0.32 and u = 0.40 to 0.57 [computed from the
   study's slopes under an assumed share; `calc_misc.py`]. The two-radius law on a sphere gives, between 10⁶ and 10⁷
   at 2,000 rows a cell, a local row exponent of 0.29 for n_int = 20 and 0.42 for n_int = 30, with first-order
   u = 0.54 to 0.56 and 0.43 to 0.46 [computed; `calc_extrap.py`]. LAION's n_quant at 1M is 22.4 for text queries
   (§2.2). So for n_int of 20 to 23 the law's prediction for the fixed-size time slope is 0.40 to 0.50, against 0.42
   measured. This is
   agreement in range and not a test, because n_int for image queries on this set was not measured independently.
   *What it predicts further*: the row exponent at a fixed cell size keeps falling, to 0.19 (n_int = 20) or 0.29
   (n_int = 30) between 10⁸ and 10⁹, unless Direction 3's floor intervenes.
2. *Exact and threshold queries grow as N^0.75 to N^1.0 whatever the cell size.* None of these measures predicts
   that exponent; chapter 4's shell law does, and the figures agree with its 0.79 to 0.93. This lens adds one
   sentence: a cell's radius moves as K^(−1/n_int), so four times as many cells shrink the certified reach by 7%
   at n_int = 20, which is why the cell size does not matter there.
3. *The law rows ≈ N·Φ(K) holds in N and fails in cell size, under-predicting by 1.6 to 1.9 times from 4,000 to
   8,000 rows.* The two-radius law says a constant u is the wrong form: u rises with the cell's radius towards
   cos²θ_N. But the size of that curvature is small, a few per cent over one doubling. And no law of whole cells
   can give more: for nested partitions and the best choice of cells, doubling the cell size at most doubles the
   rows [proved, unrefereed: read the parents of the cells that were read]. If the study's factor is on top of
   the model's own 2^u ≈ 1.4 for a doubling, the measured factor exceeds 2 and so does not come from the
   partition's geometry. It comes from what the law leaves out: the stop's window of 8 priced clusters, which at
   8,000 rows is 64,000 rows; the granularity of whole clusters when only a few are read; or the spread's sketch,
   built from at most 4,096 rows. The test is a replay of those builds with the same number of clusters for every
   query and exact spreads.
4. *Smaller cells are faster down to about 1,000 rows, and routing is then 14% to 34%.* §2.3 gives the rule.

### 2.1 The idea

Take a row x that is a neighbour of q. Three points matter: q, x and the centre of x's cell. The angle from q to x
is the neighbour radius θ_N, and the angle from x to its centre is the cell radius θ_K. In high dimension the
direction from x to its centre and the direction from x to q are nearly orthogonal, because nothing ties one to
the other. The triangle is then a right spherical triangle, and its third side, from q to the centre, obeys
spherical Pythagoras: cos θ_KN = cos θ_K·cos θ_N. Reading cells in order of centre score, the query reaches x's
cell after reading the cells whose centres are within θ_KN. So the share of rows read is the corpus's mass within
the hypotenuse. A metric tree may use only the triangle inequality and must read to θ_K + θ_N. The whole difference
between the vacuous guarantees of chapter 4, §4.2 and the measured reads is the difference between those two
radii.

### 2.2 The mathematical target

**Conjecture 2.1** (two-radius law on the sphere). [conjecture; a calculation for random centres; supported in a
toy] Let rows and queries be independent and uniform on the unit sphere of ℝ^(n_int), let the cells be the Voronoi
cells of K centres (random centres for the provable form, k-means centres for the conjecture), and let cells be
read in decreasing centre score. Let n_int → ∞ with ln K / n_int and ln(N/k) / n_int fixed. Then for every fixed
recall r in (0, 1), with sin²θ_K = K^(−2/n_int)(1 + o(1)) and sin²θ_N = (k/N)^(2/n_int)(1 + o(1)),

    Φ_r = Ū_{n_int}( cos θ_N·cos θ_K − z_r·sin θ_N·sin θ_K / √(n_int − 1) )·(1 + o(1)),

and to first order Φ = (sin θ_KN)^(n_int), with

    u = sin²θ_K·cos²θ_N / sin²θ_KN,     v = sin²θ_K·sin²θ_N / sin²θ_KN,     u + v = sin²θ_K / sin²θ_KN,

and −∂ ln Φ/∂ ln N at fixed K equal to sin²θ_N·cos²θ_K / sin²θ_KN.

*Where it comes from.* Write m̂ for the centre direction of x's cell. Then
q·m̂ = cos θ_N cos θ_K + sin θ_N sin θ_K·U, with U the cosine of the angle at x between the two directions. If the
direction to the centre is independent of the direction to q, U is a coordinate of a uniform unit vector in
ℝ^(n_int − 1), with spread 1/√(n_int − 1). The share of cells whose centre scores at least y is Ū_{n_int}(y) when the
centres are spread like the rows. The gap in a proof for k-means is that independence, and that k-means cells have
one radius.

Three limits. For ln K and ln(N/k) small against n_int, −ln Φ = (2/n_int)·ln K·ln(N/k): the read is bilinear in
the two logarithms, and the measured power law is a local tangent. For both large, Φ·K → (1 + (k/n̄)^(2/n_int))^(n_int/2),
a number of cells that depends on n̄/k alone: v → 0, and the rows tend to a constant, 2.05·10⁵ at n̄ = 2,000 and
n_int = 20 to first order [computed]. This is the constant "of the order C₁^(n_int), which no reachable N attains" of
chapter 4, §4.3, with its value. Between the two, where every measurement sits, u and v are both near a half.

**The general form** [model]. For a corpus that is not isotropic, the same argument gives the read as the survival
function of the centre scores, taken at the neighbour's expected centre score less a dispersion:
Φ_r = Ḡ_K(√ϑ·z_N − z_r·ς), with Ḡ_K the survival function of the standardised centre scores, ϑ = ϑ(K) and ς the
spread of a neighbour's standardised centre score. With Ḡ_K normal this is (6.8). The sphere's Ḡ_K is the cap law,
which is lighter than normal, and that is most of the toy's factor 1.3 to 2.1 between the two; the rest is the
factor sin θ_N in the dispersion.

**Proposition 2.2** (the profile is a function of K). [proved, unrefereed, for a fixed partition of the space; for
k-means it rests on the consistency of k-means, Pollard 1981, cited, unchecked] If rows are drawn independently
from one law and the cells are a fixed partition of the space into K cells, the share ϑ(K) of a query's score
variance that the cells explain does not depend on N.

*Proof.* The cells' means and masses are population quantities, and the sample's converge to them as N grows at
fixed K. ∎

So under densification ϑ at K = √N rises with N, and "the profile stays fixed as N grows", which A1.7 item 7 marks
"assumed, not measured" and uses for the model's exponents under the build rule, does not hold. In the toys ϑ at a
fixed K is constant across a 16-fold range of N to within 0.03, the drift being over-fitting at small n̄ (§9.2).

**Computed from the measured profiles** [computed from `CLAIMS.md` A1.7 item 1; `calc_misc.py`]. Solving
ϑ = 1 − K^(−2/n_quant) for n_quant at each measured point:

| | groups (64) | clusters | 4 cells a cluster | 16 | 64 | one n_quant for all five |
|---|---|---|---|---|---|---|
| yahoo | 25.3 | 21.4 | 22.1 | 22.8 | 23.0 | 22.7 |
| LAION text | 25.3 | 20.8 | 21.3 | 22.5 | 23.3 | 22.4 |
| glove | 37.3 | 28.6 | 29.5 | 30.6 | 31.3 | 30.7 |

One number fits each profile with a root-mean-square error of 0.024 to 0.035 in ln(1 − ϑ), and a fit that also
allows an unexplained floor chooses a floor of zero. The points lie "on the diagonal" at the clusters because
1 − K^(−2/22) crosses ln K / ln N near K = 500 when N = 10⁶; at another N they would not. The steep last segment,
from 31-row cells to rows, is not evidence of a floor either: one row a cell explains everything on any corpus.

### 2.3 Mechanism: the best cell size, with routing

The law does not lower a read by itself. It replaces a fitted power law in the three decisions that set the read
at scale.

- **The best cell size.** With c_K the cost of scoring a centre and c_row that of a row, a flat index costs
  c_K·K + c_row·N·Φ(K, N). At the best K the derivative vanishes: c_K·K = u·c_row·N·Φ. So **at the best cell size
  routing is u/(1 + u) of the query's time**, 29% to 38% for u = 0.41 to 0.62 [proved, unrefereed, as calculus on
  the cost model]. The study measures routing at 14% to 34% at 2,000 rows and 9.65M, and finds smaller cells faster
  down to about 1,000 rows at 0.96M. Both say the built sizes are at or above the optimum, and neither needs a sweep
  to say so: the routing share alone tells on which side a build is.
- **The exponent of the best flat index** is (u + v)/(1 + u), with n̄* ∝ N^(1 − (u+v)/(1+u)): 0.56 to 0.66 for the
  four fits of §6.11 at recall 0.95, n̄* ∝ N^0.34 to N^0.44, and 0.51 for the study's image queries whatever
  routing share is assumed [computed]. Today's rule (n̄ ∝ N^0.6 between 1M and 10M) and the old √N rule both grow
  cells faster than that.
- **The extrapolation.** A power law fitted on 62,500 to 10⁶ rows of the sphere at n_int = 20 and carried to 10⁹
  gives 4.8·10⁵ rows where the law itself gives 1.7·10⁵, a factor 2.8 [computed]. Chapter 6's Model 6.11.1 says
  ±0.1 in v is a factor of 2 at 1B; this is that uncertainty with a direction and a mechanism.

Modes: approximate k-NN and the approximate threshold query. Queries: in-distribution, and OOD through the general
form.

### 2.4 What the index would store and compute

Nothing new is stored. The build already holds every input: each row's key â = x·m̂ is cos θ_K row by row, and
τ_k on a query sample is cos θ_N. A build-time table of ϑ(K) at three values of K costs three k-means runs on a
sample.

### 2.5 The prize

- A rule for cell size by N with routing counted, which the leaves study lists as its open end. At 9.65M the study
  puts 8,000-row cells at 0.92 to 1.35 of the time of 2,000-row cells, so the stake of the rule at 10M is up to
  a third of query time, and it grows with N as the two rules diverge.
- The read at 10⁸ to 10⁹: a factor of 2 to 3 in the planning figure for rows, in one direction or the other
  (§2.3, Direction 3). This is a prediction to be checked, not a saving.
- A parameter-free baseline. A corpus that reads more than its two radii predict has structure the cells miss; one
  that reads less has structure they found. The leaves study's open question, what makes a good seed, becomes
  whether a seed's ϑ(K) and key spread predict its rows.

### 2.6 Prior art, and the ruled-out chapter

- The volume of the intersection of two caps, and the exponents of cap filters built on it, are standard in
  hashing on the sphere [Becker, Ducas, Gama and Laarhoven 2016; Andoni and Razenshteyn 2015]. The random-centre
  form of Conjecture 2.1 is a calculation of that kind. I did not find it stated for an inverted file read in
  centre order under densification, nor the closed forms for u and v, nor the routing rule; two searches, so again
  absence in a short search.
- The Gaussian tree model and (6.8) are in chapter 6. This is its replacement of two inputs (the share and the
  height) by two radii that one mass function gives, and of its normal law by the centre scores' own.
- Chapter 8 rules out nothing here. The hierarchy of `research/sublinear/REPORT.md` §5.6 failed "because its cut is
  the ball bound and a ball's radius barely depends on the level": that is the triangle reach, which this law
  explains and does not use.
- The leaves study finds sub-clusters inside large clusters not worth pursuing against plain small cells. Nothing
  here proposes leaves; §2.3 is about the size of plain cells.

### 2.7 Cheapest falsification

On the leaves study's nested builds, or on Replay A's dumps (which record each cluster's exact μ_c and σ_c):

1. For each (N, n̄), compute cos θ_K from the keys, cos θ_N from the neighbours' scores after removing the corpus
   mean, ϑ(K), z_N and the empirical Ḡ_K. Predict the rows of the centre order at recall 0.9 and 0.95 with no
   fitted constant, by the general form.
2. Compare with the rows the replay counts, on three seeds and 1,000 queries.

*Bars.* (a) Across the grid the prediction is within 25% of the count after one common factor is allowed, the
study's resolution being 8% to 15%. (b) The predicted local v between 0.96M and 9.65M at 2,000 rows is within 0.08
of the measured row exponent. (c) ϑ at a fixed K moves by less than 0.03 across the nested sizes. Failing (c)
refutes Proposition 2.2's use; failing (a) or (b) kills the law for this data.

### 2.8 Other metrics

- *L2.* The same with flat Pythagoras: the read is the mass within √(R_K² + R_N²) of the query.
- *Inner product with unequal norms.* The norm is a third coordinate; the law holds within a shell of norms.
- *General metric spaces.* It fails, and that is the point: without an inner product only θ_K + θ_N is
  available. At equal radii the two reaches differ in mass by ((1 + 1)²/(1 + 1))^(n_int/2) = 2^(n_int/2), 1,024 for
  n_int = 20 [computed]. In the units of chapter 4, §4.2, a Hilbert-space search pays about √C_exp where a
  metric-space search pays C_exp: 64 against 4,050 for item queries at the tenth neighbour.
- *Exact modes.* A sound bound must cover U = 1, which is the triangle reach, Lemma 4.4.1's annulus. The
  approximate mode is exactly the replacement of U = 1 by U ≈ ψ/√(n_int − 1).

### 2.9 Risks

- Real corpora are not isotropic. On a toy with an 8-dimensional signal the isotropic cap law is 2.2 to 3.7 times
  high and (6.8) is within 15% (§9.2). The general form needs the measured Ḡ_K, and its closure (a neighbour's
  expected centre score is ϑ times its height) holds in the mean on three fits but falls 0.30 short on LAION text.
- The first-order exponents omit the dispersion, which in the toy adds about 0.1 to v.
- It may reduce no read: it is a law and a rule for K. Its value is in decisions.

---

## 3. Direction 3: what lies below the neighbour scale

### 3.1 The idea

The two-radius law makes the read at 10⁹ depend on one thing that cannot be seen at 10⁶: how the neighbour radius
shrinks as the corpus densifies. If the corpus has one dimension at every scale, the radius keeps shrinking, v
falls and the rows tend to a constant. If each row carries a private component that no other row shares, of
dimension large against ln N, the radius stalls, the neighbours of a query are chosen by their private parts, and
no partition can sort rows by a part that is private. The read is then a fixed share of the corpus up to
logarithms. That would be the approximate mode's Theorem 4.3.4. Which case holds is a measurable property of the
data, and it is the open items 17 to 19 of chapter 6.

### 3.2 The mathematical target

**Identity 3.1** (the shell law of the approximate mode). [proved, unrefereed; a definition unfolded] Fix a partition
and a key. For a query let G(y) be the share of rows in cells whose key is at least y, and y_r the largest y such
that a share r of its neighbours lie in cells of key at least y. The key order reads N·G(y_r) rows to recall r. If
the partition is a fixed partition of the space, G does not depend on N, and at fixed K

    d ln(rows)/d ln N = 1 − ϑ^tail,      ϑ^tail = χ_G(y_r)·(dy_r/dτ_k) / χ(τ_k),

with χ_G = −d ln G/dy the hazard rate of the keys and χ that of the scores, as in Proposition 4.3.2.

ϑ^tail is the share of the tail's decay that the cells resolve. In the Gaussian tree model it is ϑ less a
dispersion term. On the sphere it is sin²θ_N·cos²θ_K / sin²θ_KN. If the neighbours' keys stop rising with τ_k it
is zero. The measured value is 0.07 (glove at K = 296) and 0.11 (sift at K = 250) from the shares of §6.11, against
a variance share of 0.36 for glove at 592 clusters (A1.7) [computed from measured figures]. The same gap appears one level down, measured
directly: a level that explains ϑ = 0.67 to 0.92 of a cluster's score variance leaves a neighbour's error on a
line of slope 0.92 to 1.24 where the normal account gives 0.28 to 0.57 (§6.14), so the level resolves about
1 − m·√(1 − ϑ) of a neighbour's height, 0.4 to 0.7 at m = 1, where it explains 0.67 to 0.92 of the variance
[computed from measured figures].

**Lemma 3.2** (a partition cannot explain a private component). [proved, unrefereed; Talagrand's transport
inequality cited, unchecked] Let ξ be N(0, σ²·I_D), and let T be any random variable with at most K values, which
may depend on ξ and on anything independent of it. Then Σ_t Pr[T = t]·‖E[ξ | T = t]‖² ≤ 2σ²·I(T; ξ) ≤ 2σ²·ln K. So
the cells of any partition explain at most a share 2 ln K / D of the private energy, and of the variance of ξ·w
for a direction w drawn uniformly in the private space.

*Proof.* Let ν_t be the law of ξ given T = t and γ the law of ξ. ν_t has density Pr[T = t | ξ]/Pr[T = t] against γ,
and Σ_t Pr[T = t]·KL(ν_t‖γ) = I(T; ξ) ≤ ln K. Talagrand's inequality gives W₂²(ν_t, γ) ≤ 2σ²·KL(ν_t‖γ), and the
squared distance between two laws' means is at most W₂². The mean of γ is zero. Average over directions for the
last claim. ∎

**Conjecture 3.3** (a dichotomy). [conjecture] Let a row be the normalised sum of √(1 − ν²)·z and ν·ξ, with z drawn
from a law of dimension n_sig on a sphere and ξ uniform on a sphere of D further dimensions, and let queries follow
the same law. Fix k, r < 1 and cells of at least n̄ rows.

1. If ν = 0, the rows read by the centre order over a near-optimal quantiser tend to a constant as N → ∞.
2. If ν > 0 and D ≥ C·(ln N)², then for every partition of the space and every static rule the rows read are at
   least N·(ln N)^(−n_sig/4 − o(1)): linear up to a power of ln N.
3. In between, the read follows the two-radius law with sin²θ_N bounded below by the private part's floor.

The condition in (2) comes from Direction 1: a private part of dimension D lets K cells gain at most a factor
K^(z_N²/D), which is bounded when D is large against ln K·ln N. The power of ln N comes from a signal whose scores
have a power tail of index n_sig/2 against a private part with a normal tail. Both steps are heuristic.

### 3.3 to 3.9 in brief

*Mechanism.* It decides whether finer cells keep paying as N grows, and so whether the remaining lever at scale is
the partition or the bytes of a row. It reduces no read by itself. Modes: approximate. For the exact modes Theorem
4.3.4 already says linear.

*Store and compute.* Nothing stored. A build-time diagnostic from a query sample and nested subsamples.

*Prize.* The same factor of 2 to 3 at 10⁹ as §2.5, with its sign. Under (1) the read at a fixed cell size is nearly
flat beyond 10⁸; under (2) it is linear.

*What is measured already.* The local intrinsic dimension seen from item queries is 15.7, 20.2 and 21.6 at 1,000,
100 and 20 neighbours (chapter 4, §4.4): it rises as the scale shrinks, which leans towards a private part, mildly.
A private part of at most 768 dimensions could not satisfy D ≥ C(ln N)² at 10⁹, where (ln N)² is 430, so real data
is most likely case (3).

*Prior art and ruled-out.* Lemma 3.2 is a standard consequence of Talagrand's inequality. Signal-plus-noise models
of nearest-neighbour search are common; I know no statement of (2). Nothing in chapter 8 bears on it. Chapter 6's
Open item 19 asks whether v tends to one as recall rises; this is a different limit, N at fixed recall.

*Cheapest falsification.* On nested subsamples at a fixed K, record the mean standardised centre score of a
neighbour's cell beside z_N. In the toys the ratio is constant on the single-scale sphere (0.62, 0.59, 0.59),
drifts down with a private part (0.69, 0.66, 0.64) and falls when the signal has saturated (0.88, 0.82, 0.79, with
the centre score itself flat at 3.17 to 3.19 while z_N rises from 3.62 to 4.05) [model] (§9.2). *Bar*: a ratio
that falls by 8% or more over a 16-fold range of N, on 1,000 queries and three seeds, puts the data on the private
side and says v will rise; one that falls by 4% or less says v will fall; between the two the test is undecided.

*Other metrics.* The identity and the lemma are metric-free. The dichotomy is stated for cosine.

*Risks.* A 16-fold range may not separate the cases; the toys' ratios differ by 5% to 10%. The conjecture's two
steps are heuristic, and (2) may need a stronger condition.

---

## 4. Direction 4: a statistical floor for a row's levels

### 4.1 The idea

Direction 1's argument applies one level down. Inside a cluster that is being read, a level of B bits is a
compressed description of a row, and dropping the row at that level is a test of "neighbour" against "typical row
of this cluster". Chapter 2 gives floors for certified widths per bit. The approximate mode has none: its widths
are fitted. The test's exponent per bit is such a floor.

### 4.2 The mathematical target

**Conjecture 4.1.** [conjecture] In a group with Gaussian residuals of covariance Σ_R and Gaussian offsets of
covariance Σ_Q, let a code of B bits be read at a level, and let the reader keep a row at height g spreads with
probability at least r₀. Then the share of a cluster's rows that pass is at least
Φ̄((g − z_{r₀}·√(1 − ϑ*))/√ϑ*)·(1 − o(1)), where ϑ*(B) = Σ_i (γ_i − λ)₊ / Σ_i γ_i and λ is the water level with
Σ_i ½ log₂⁺(γ_i/λ) = B. The bytes read past the key are then at least Σ_ℓ b_ℓ times that share at the bits of level
ℓ − 1.

Given ϑ this is Model 6.12.2 turned into a bound; the new part is the ceiling ϑ*(B), which is the classical reverse
water-filling for a quadratic distortion weighted by the queries, with the same water level as Theorem 2.3.6's
floor on the mean half-width. In the Gaussian model the code that is best for certified width is therefore also
best for the test, and the two modes do not pull the stream apart.

### 4.3 to 4.9 in brief

*Mechanism and prize.* A statement of how far the built stream is from the best possible for the approximate drop.
The 16-byte level explains ϑ = 0.81, 0.84 and 0.72 (glove, yahoo, LAION text; §6.12) [measured]. For glove an
isotropic source of 100 dimensions gives ϑ*(128 bits) = 1 − 2^(−2.56) = 0.83 [computed], so glove is at its floor.
For yahoo and LAION the spectra decide. My expectation is that little is left, in line with rank 5 of the headroom
audit's table ("at most about a fifth of bytes"), so the prize is a certified absence of headroom, or a specific
level that is short.

*Store and compute.* Nothing stored; a water-filling on each group's γ_i.

*Prior art and ruled-out.* Reverse water-filling is classical. Where neighbours differ from typical rows, the
relevant share is that of a neighbour's height, not of the variance (§3.2). The track's model of a component
shared with the query (item 8.9.2) is the Gaussian form of that idea at this level, and as run it gave slopes of
0.67 to 0.80 against 0.89 to 1.21 measured. I do not propose it again; Direction 1's channel would have to be
non-Gaussian to do better, and I have no model for that. `06-moments-tails.md` in this directory treats the row
law's shape.

*Cheapest falsification.* Evaluate ϑ*(B) at 32, 64, 128 and 256 bits from the γ_i of each group of the three suite
fits and set it beside the measured ϑ. *Bar*: a level whose ϑ is more than 0.05 below ϑ* is short; none means the
direction closes with a negative.

*Other metrics.* Any score that is linear in the row's code.

*Risks.* Likely a negative result. The Gaussian model is wrong in the tail, which is where the drop acts.

---

## 5. Examined and set aside

- **The expansion constant and cover-tree bounds as a guide to the read.** They are built on the triangle reach.
  §2.8 gives the factor by which that overstates a Hilbert-space read, and no constant-chasing recovers 2^(n_int/2).
- **A covering-number bound that is sound.** "Rows read ≤ the mass within θ_K + θ_N" is true and is the ball bound of
  chapter 4, §4.4, which leaves 98.5% of rows for OOD queries. The useful geometric statement replaces the sum
  of radii by the hypotenuse and is statistical (Conjecture 2.1).
- **A per-query hardness statistic with a guaranteed recall.** The centre scores of one query give its own G, and
  with t̂ they give the cells within the hypotenuse; that is the built stop's form. A guarantee needs a tail class,
  Proposition 6.3.4 says moments give none, and per-query stops on estimated recall are published (chapter 7, §7.4).
  I add only that the spread relevant to a neighbour is σ_c(q) times sin θ_N, smaller than the cluster's.
- **Local low rank as a certified gain.** A cluster's leading directions carry too little of the residual for a
  two-block Cauchy–Schwarz bound (§6.27, "the remainder term prunes nothing"), and §8.1 closed block norms.
- **A within-cluster law with bounded support** (rows near a sphere of the cluster's own dimension). It would make
  the tail lighter than normal; the measured tails are heavier (§6.7, A1.7 item 2).
- **The spectral ceiling on neighbour co-location** (§1.6, §9.3): true, and too loose to decide anything.

---

## 6. Ranking, and what I would do first

1. **Direction 1** (the read as a test against independence). The only one that could lower a read, for OOD
   queries, and the only one that gives a floor over all partitions. Its first step costs a day and has a clear
   bar. Its risk is that the gain is nil on real text queries and that its theory is partly Dubiner's.
2. **Direction 2** (the two-radius law). The most certain: a closed form with no fitted parameter, supported in a
   toy, consistent with the leaves study's slopes, and it yields the cell-size rule with routing that the study
   asks for. It lowers work through decisions, not through a new mechanism.
3. **Direction 3** (below the neighbour scale). Decides the sign of the correction at 10⁸ to 10⁹. Cheap to test,
   weakly discriminating over a 16-fold range.
4. **Direction 4** (a floor for a row's levels). Probably a negative; half a day.

**First.** One script on the leaves study's nested builds and the 200k BioCLIP-2 dump, three seeds and 1,000
queries a kind, computing in one pass: the two radii, ϑ(K), z_N and the centre scores' law for every (N, n̄), with
the predicted rows beside the counted ones (bars of §2.7); the neighbours' centre score against z_N at fixed K (bar
of §3.3); the routing share against u/(1 + u); and the canonical correlations of the neighbour channel for image
and text queries with IB against E_km (bar of §1.7). That is two days and decides Directions 1 to 3. I would read
Dubiner's paper in full before writing any of Conjecture 1.3 as a claim.

---

## 7. Outside the lens

- **The profile assumption in `CLAIMS.md` A1.7 item 7** ("with f = A(½) held fixed") is contradicted by
  Proposition 2.2 for a densifying corpus. The model's exponents under K ∝ √N (0.62 to 0.73) should be recomputed
  with ϑ a function of K. With ϑ rising along K = √N they come out lower.
- **A factor above 2 for a doubling of cell size cannot be the partition's** (§2.0, item 3). If the leaves study's
  1.6 to 1.9 is on top of the model's own factor, the place to look is the stop's fixed window of 8 clusters,
  which is a fixed number of rows only when cells have a fixed size.
- **What makes a good seed.** Seeds differ by 2% to 9% in rows. A build could rank its seeds by ϑ(K) in the
  queries' metric (P1.7's score S4a) or by the sample estimate of Direction 1's information. Whether either
  predicts rows is a regression on the study's 3 × 2 builds; picking the best of three is worth about one standard
  deviation, 3% to 9%.
- **Hub cells for OOD queries.** The second term of Lemma 1.1, KL(π^c‖w), is a query-independent gain: if text
  queries' neighbours concentrate in some cells, a prior on cells is worth that many nats before any centre is
  scored. It is measurable from the same pairs as §1.7.
- **The shift of Theorem 6.6.1 and the channel.** A direction v with v·x constant on every cluster carries no
  information about neighbours, and the bottleneck metric gives it no rate. The invariance theorem is the
  statement that such directions have ϱ = 0.

---

## 8. Predictions in one table

| Quantity | Predicted by | Value | Measured |
|---|---|---|---|
| Row exponent at 2,000 rows a cell, 10⁶ to 10⁷ | two-radius law, n_int = 20 / 30 | 0.29 / 0.42 [computed] | time slope 0.42, image (leaves study); rows 0.23 to 0.32 after an assumed routing share |
| The same, 10⁸ to 10⁹ | two-radius law | 0.19 / 0.29 [computed] | none |
| Routing share at the best cell size | §2.3 | u/(1 + u): 0.29 to 0.38 | 14% to 34% at 2,000 rows, 9.65M; smaller cells still faster at 0.96M |
| Exponent of the best flat index | §2.3 | (u + v)/(1 + u): 0.51 to 0.66 [computed] | none |
| ϑ at fixed K across N | Proposition 2.2 | constant | not measured; "assumed fixed in ln K/ln N" in A1.7 |
| ϑ(K) on the suite fits | one n_quant each | 22.7, 22.4, 30.7 | fits five points each to 2% to 4% [computed] |
| Exact and threshold exponents | none of these; chapter 4 | 0.79 to 0.93 (OOD) | 0.75 to 1.0 (leaves study) |
| Rows for a doubling of cell size | nested partitions | at most 2 | 1.6 to 1.9 above a model (leaves study) |

---

## 9. Toy computations

All [model]. numpy only; k-means is Lloyd's algorithm from random rows, 8 to 25 passes.

### 9.1 The bottleneck (`sim1_ib.py`)

200,000 rows in ℝ³², white in the channel's coordinates; 4,000 queries, each planted on one row with correlation
ϱ_i in coordinate i; the share of rows read when the planted row's cell is reached, at the median and the 0.9
quantile of queries.

*A. Isotropic, ϱ² = 0.49.* Cells by k-means, centre order.

| K | share at recall 0.5 / 0.9 | normal tail law at the measured ϑ | ϑ measured (ceiling 1 − K^(−2/n)) | IB(ln K), nats | floor of Lemma 1.1 at 0.5 / 0.9 |
|---|---|---|---|---|---|
| 16 | 0.125 / 0.437 | 0.100 / 0.357 | 0.105 (0.159) | 1.30 | 0.019 / 0.168 |
| 64 | 0.062 / 0.266 | 0.050 / 0.234 | 0.172 (0.229) | 1.90 | 0.0056 / 0.085 |
| 256 | 0.027 / 0.190 | 0.026 / 0.153 | 0.240 (0.293) | 2.48 | 0.0018 / 0.045 |
| 1,024 | 0.012 / 0.102 | 0.013 / 0.097 | 0.312 (0.352) | 3.03 | 0.0006 / 0.024 |

No count is below the floor. The floor is 4 to 21 times below the counts, which is the weak converse's 1/r and the
dispersion.

*B. A channel against the variance*: 8 coordinates with ϱ = 0.9 and variance 1, 24 with ϱ = 0.2 and variance 9.

| K | k-means on the rows, centre score | k-means on the 8 informative coordinates, likelihood-ratio key | ratio at 0.5 / 0.9 |
|---|---|---|---|
| 16 | 0.376 / 0.873 | 0.067 / 0.244 | 5.7 / 3.6 |
| 64 | 0.342 / 0.796 | 0.031 / 0.106 | 11 / 7.5 |
| 256 | 0.285 / 0.781 | 0.0088 / 0.049 | 32 / 16 |
| 1,024 | 0.266 / 0.750 | 0.0039 / 0.027 | 68 / 27 |

Plain k-means explains 0.14 to 0.39 of the variance of the uninformative coordinates and 0.000 to 0.007 of the
informative ones. A likelihood-ratio key on its cells does not help (0.31 at K = 1,024): the cells hold nothing.

*C. A milder channel*: ϱ_i² falls geometrically from 0.8 to 0.02 over the 32 coordinates while the variance rises
from 1 to 4. At K = 1,024 plain k-means reads 0.250 / 0.743 and k-means on white rows weighted by ϱ_i reads
0.018 / 0.131: 14 and 5.7 times. Restricting to the 12 coordinates above the water level changes nothing (0.018 /
0.137).

### 9.2 The read law (`sim2_law.py`)

Three corpora of unit vectors: uniform on the sphere of ℝ²⁰; a signal uniform on the sphere of ℝ⁸ with half its
energy in private isotropic noise of 64 further dimensions; 64 four-dimensional pieces with 40% private noise.
N = 16,000, 64,000, 256,000 (nested), n̄ = 125, 500, 2,000, 400 held-out queries, k = 10, exact σ_c, the same number
of clusters for every query.

*Fits of rows ∝ n̄^u·N^v* (centre order / μ + 3σ, recall 0.95):

| corpus | u | v | u + v | share at fixed K against N, exponent |
|---|---|---|---|---|
| sphere, ℝ²⁰ | 0.40 / 0.43 | 0.48 / 0.47 | 0.87 / 0.89 | −0.10 to −0.12 |
| signal 8 + private 64 | 0.39 / 0.43 | 0.51 / 0.49 | 0.90 / 0.91 | −0.05 to −0.11 |
| pieces + private | 0.59 / 0.60 | 0.34 / 0.39 | 0.93 / 1.00 | −0.01 to +0.03 |

For comparison §6.11 measures u + v = 0.9 to 1.0, and shares at fixed K falling as N^(−0.07) (glove) and N^(−0.11)
(sift).

*The cap law on the sphere of ℝ²⁰*, centre order, recall 0.95, rows; no fitted constant.

| N, n̄ | counted | cap law (ratio) | (6.8) with measured ϑ and z_N (ratio) | sin²θ_K, sin²θ_N |
|---|---|---|---|---|
| 16,000, 125 | 3,783 | 3,385 (0.89) | 5,601 (1.48) | 0.657, 0.521 |
| 16,000, 500 | 6,354 | 5,518 (0.87) | 8,243 (1.30) | 0.771, 0.521 |
| 64,000, 125 | 7,345 | 6,444 (0.88) | 13,005 (1.77) | 0.574, 0.453 |
| 64,000, 500 | 13,631 | 11,394 (0.84) | 20,739 (1.52) | 0.676, 0.453 |
| 64,000, 2,000 | 20,901 | 18,810 (0.90) | 30,612 (1.46) | 0.777, 0.453 |
| 256,000, 125 | 13,489 | 10,967 (0.81) | 28,147 (2.09) | 0.500, 0.392 |
| 256,000, 500 | 24,730 | 20,715 (0.84) | 47,370 (1.92) | 0.591, 0.392 |
| 256,000, 2,000 | 43,129 | 36,825 (0.85) | 75,066 (1.74) | 0.683, 0.392 |

The local v at n̄ = 125 falls from 0.48 (16,000 to 64,000) to 0.44 (64,000 to 256,000) in the counts, and from 0.46
to 0.38 in the law. On the corpus with an 8-dimensional signal the isotropic cap law, with n_int taken as the
reciprocal of the score variance (28), is 2.2 to 3.7 times high, and (6.8) is within 0.85 to 1.08. ϑ at K = 128
across the three sizes is 0.342, 0.323, 0.317 (sphere) and 0.595, 0.589, 0.587 (signal and private).

### 9.3 The spectral ceiling (`sim3_spectral.py`)

6,000 rows, the symmetrised 10-nearest-neighbour graph, dense eigenvalues. Share of a row's ten nearest rows in its
own k-means cell, against the mean of the K largest eigenvalues:

| corpus | K = 6 | 24 | 96 | 384 |
|---|---|---|---|---|
| sphere, ℝ⁶ | 0.79 / 0.96 | 0.67 / 0.92 | 0.57 / 0.85 | 0.46 / 0.72 |
| sphere, ℝ²⁰ | 0.50 / 0.80 | 0.33 / 0.74 | 0.25 / 0.65 | 0.21 / 0.57 |
| signal 8 + private 64 | 0.61 / 0.87 | 0.44 / 0.77 | 0.31 / 0.66 | 0.21 / 0.55 |

---

## Symbols

Chapter 0's symbols apply, with chapter 4's n̄, u, v, Φ, n_int, C_exp, χ and chapter 6's ϑ, Φ̄, r (recall target).
This file adds:

| Symbol | Meaning |
|---|---|
| θ_K, θ_N | the angle between a row and its cell's centre direction; the angle between a query and its k-th neighbour |
| θ_KN | the hypotenuse: cos θ_KN = cos θ_K·cos θ_N |
| n_quant | the dimension in ϑ(K) = 1 − K^(−2/n_quant), fitted to a measured profile |
| (X, Q), P_X | the neighbour channel (a query and one of its k nearest rows, drawn uniformly); the law of a uniformly chosen row |
| ϱ_i | the canonical correlations of the neighbour channel (ρ is taken in chapters 0 and 6) |
| w_c, π^c | the share of rows in cell c; the share of neighbours in cell c |
| I(·;·), KL(·‖·), kl(·‖·) | mutual information in nats (not §6.1's I), relative entropy, binary relative entropy |
| IB(R) | the information-bottleneck function of the neighbour channel at rate R nats |
| E_km(K) | the exponent k-means attains in Model 1.2 |
| η_ch | the strong-data-processing coefficient of the channel from X to Q |
| λ | the multiplier of a water-filling (chapter 0: "a price or Lagrange multiplier, declared where used") |
| R, R_i | a rate in nats, and its share on canonical coordinate i |
| V | in Conjecture 1.3, the variance of the information density; in §1.2, also the rule's set of cells V(q), as in §6.1 |
| Ū_m(y) | Pr[U ≥ y], U one coordinate of a uniform unit vector in ℝ^m |
| z_N, z_r | the height of τ_k above the mean score in standard deviations; the normal quantile of the recall target |
| Ḡ_K, G, y_r, χ_G | the survival function of the standardised centre scores; the share of rows in cells of key at least y; the key reached at recall r; the hazard rate of G |
| ς | the spread of a neighbour's standardised centre score |
| ϑ^tail | the share of the score tail's decay that the cells resolve (Identity 3.1) |
| ϑ*(B) | the largest share of a cluster's score variance that B bits can explain in the Gaussian group model |
| c_K, c_row | the cost of scoring one centre and of reading one row |
| ξ, D, ν, n_sig | in §3 only: a row's private component, its dimension, its share of the norm, and the signal's dimension (D is not chapter 0's weights; ν is not a norm code) |
| W | in §1.3 and §1.4, a fixed n × n matrix of the routing key; W₂ in Lemma 3.2 is the transport distance |
