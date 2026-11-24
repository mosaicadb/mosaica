# Proposal 03. What is special about learned embedding spaces

*Lens.* A row produced by a contrastively trained encoder is not an arbitrary point of the sphere. This note asks
which structural facts about such rows and queries are reliable enough to be hypotheses of theorems, and what each
would let the approximate query skip. It proposes four directions, best first, and says which toy checks supported
them and which did not.

*Status.* Nothing here is refereed. Every statement carries a tag of `theory/README.md`. A figure tagged [measured]
is carried from the file named beside it and was not re-measured. A figure tagged [model] with a script name comes
from a numpy toy written for this note; the scripts are in the session's scratch directory
`/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad/` and must be copied if they are to
be kept. Literature given from memory or from a search summary is [cited, unchecked].

*Noise.* By the leaves study of 24 November 2026 (`../inputs/cluster-size-2026-11-24.md`, not checked by this track),
rows read vary 2 to 9% between k-means seeds and time by up to ±10 to 15%, and a comparison of two builds needs at
least 3 seeds and 1,000 queries per query kind to resolve 8 to 15%. Each falsification bar below is therefore either
a statistic computed within one build (paired, so the seed does not enter the comparison, and repeated on 3 builds
only to show it is stable), or a ratio between builds set at 25% or more with the builds it needs stated.

## Map

| | Direction | Hypothesis about embeddings | What it would skip | Evidence so far | Rank |
|---|---|---|---|---|---|
| D1 | The row's scale is free: a heteroscedastic cluster model and a statistical sorted range | within a cluster, the spread of a row's score offset grows with its residual norm, which the key gives exactly | the inner rows of every cluster the query is not inside, with nothing read | toys: 1.3 to 8.8 times fewer rows [model]; an adjacent experiment on three datasets found nothing [measured] | 1 |
| D2 | Route in the metric of what the queries can see | a query family is blind to nuisance directions that carry a large share of the rows' variance | cells that split an answer set along directions the query cannot see | toy: 1.6 to 2.3 times fewer rows for OOD queries when the nuisance share is 26 to 31%, nothing at 15% [model] | 2 |
| D3 | The temperature law: scores as calibrated log-odds | the InfoNCE optimum makes q·x an affine function of pointwise mutual information | nothing directly; a tail envelope, an end point and a per-query hardness scale | a sound envelope (trivial); toy contradicts the hazard form [model] | 3 |
| D4 | The planted-query model: likelihood order, steering by found rows, a coherence stop | a query is a noisy image of one point of the corpus, and its answer set is coherent | clusters the (μ, σ) order reads before the answer's | toy: no gain, steering loses [model] | 4 |

§5 lists what was set aside without a direction (sparse features, prefix structure, centring and whitening, neural
collapse), and §6 lists observations outside the lens.

**Local symbols.** κ_i is here the scale of row i within its cluster (declared locally, as chapter 0, §0.8 allows).
Θ is a model's training temperature, so that its logit scale is 1/Θ (T is taken by model T of chapter 6). PMI is
pointwise mutual information. Σ_T is the second-moment matrix of a query family T. The **home cluster** of a query
is the cluster whose cell it falls in. Other symbols are chapter 0's, and a table closes the note.

---

## D1. The row's scale is free: a heteroscedastic cluster model and a statistical sorted range

### 1. The idea

The approximate query treats a cluster as one unit with one spread σ_c(q): it reads the whole cluster or none of it,
and inside it reads at least the first level of every row. But the rows of a cluster are not equally likely to score
high. A row far from its centre has a long residual, and a long residual has a large projection on the query's offset
more often than a short one. For unit rows the length of the residual is an exact function of the 16-bit key, which
the index stores and sorts by: ‖r‖² = 1 + ‖m‖² − 2‖m‖·â. So the reader knows every row's scale before it reads
anything. The proposal is to make the unit of the read the pair (cluster, key range) in place of the cluster: in a
cluster the query is not inside, read only the rows whose own scale could carry them to t̂, which is a contiguous
range of the sorted keys found by binary search. This is the certified sorted range of chapter 1, §1.7 with its
worst-case width replaced by a statistical one that is proportional to the row's scale.

### 2. The structural hypothesis

**H-scale.** For a query q and a cluster c that is not q's home cluster, write the unknown part of a row's score as
Δ·r (chapter 0, §0.3) and κ_i = ‖r_i,⊥‖ / rms_c‖r_⊥‖, with r_⊥ the part of the residual orthogonal to m̂, so that
κ_i = √(1 − â_i²) / rms. Then the conditional spread of Δ·r_i given the key is proportional to κ_i:
sd(Δ·r_i | â_i) = κ_i·σ_c(q)·(1 + small), for the queries of interest.

Two mechanisms give it, and they hold for different queries.

- *Geometry.* If the cluster is Gaussian with a spectrum of low participation ratio and the query's offset has the
  same spectrum, as the offsets of in-distribution queries do (item offsets and residuals have the same energy by
  band, 26 / 31 / 16 / 14 / 9 / 4% against 23 / 30 / 17 / 15 / 10 / 5% [measured, `research/text-queries/REPORT.md`,
  "Why"]), then a long residual is long along the directions the query weighs. In a toy with spectrum λ_i ∝ 1/i
  (participation ratio 23) the spread of Δ·r in the outer quartile of ‖r‖ is 2.25 times that of the inner quartile,
  and 98% of the rows above 3.5 cluster spreads lie in the outer quartile, none in the inner [model, `sim_shell.py`].
  For an offset in the tail coordinates only, as OOD offsets are, the same toy gives 1.01 and 25% against 22%: the
  geometry carries nothing for OOD queries.
- *A per-row scale.* If r_i = κ_i·g_i with one scale κ_i common to all of a row's coordinates, the scale is visible
  in the key and acts on every direction, the tail coordinates included. With a scale of coefficient of variation
  0.15 the tail-offset figures become 1.35 and 67% against 2%, and with 0.30 they become 2.00 and 91% against 0%
  [model, `sim_shell.py`]. This is the mechanism that could help OOD queries.

*What the repository already says.* Image embeddings have a per-row scale and text embeddings do not: "heavy tails,
almost entirely per-cluster and per-item scale variation" on BioCLIP-2 and BioCLIP-2.5 (kurtosis of the coordinates
3.6 to 4.7 and 5.1 to 9.2), none on GloVe, NYTimes, ada-002 and text-embedding-3-large (3.1 to 3.5), and "once scale
is removed the PCA coordinates are Gaussian" [measured, `research/embedding-entropy/REPORT.md` §1, §2]. On the 200k
BioCLIP-2 sample at K = 200 the key at the 1st percentile is 0.9026 of the median key in the median cell and the
mean key is 0.9183 [measured, `program/partition/experiment/RESULTS.md`, "Layout and shape"]; if the median key is
near the mean, ‖r_⊥‖ at that percentile is 1.41 times its median, a coefficient of variation near 0.15 for a
lognormal law [computed from those two figures; the lognormal form is an assumption]. The effective dimension seen
by in-distribution queries is 20 to 40 and that seen by text queries is about n (chapter 6, §6.6, [sketch: gap
named] there).

*What to measure* (on the per-row dumps of chapter 6, Part II, or any dump with scores, cluster ids and keys):

1. the share of a query's true top 10 that lie in the outer quartile of ‖r_⊥‖ of their cluster, home cluster
   excluded (25% is chance);
2. the ratio of sd(s − E[s | key]) between the outer and inner quartile, per (query, cluster), median over pairs;
3. both for in-distribution and OOD queries, on an image corpus (BioCLIP-2, iNaturalist) and a text corpus (yahoo).

*How reliably it holds.* The geometric part is a property of any low-dimensional cluster and needs no learned
model. The per-row scale is reported for image encoders in this repository only; I know of no paper that states it
as a law, and I did not search for one. It is absent from the text models measured here.

### 3. The mathematical target

**Model T-κ** (the heteroscedastic tree model). As model T of chapter 6, §6.19, with one change at the leaves: leaf
i under parent c has value U_i = A_c + κ_i·ε_i, with ε_i independent N(0, v_D(1 − ϑ)) and κ_i > 0 known to the
algorithm for nothing, as the internal values are, and independent of the ε.

**Conjecture D1.1** (the leaf floor with known scales). In model T-κ, under the conditions of Theorem 6.20.2 on the
algorithm, put p_i = Φ̄((T − A_par(i)) / (κ_i·√(v_D(1 − ϑ)))). If the expected number of targets found is at least r
times the expected number of targets, then E|𝒬| ≥ E #{i : p_i > λ_r}, with λ_r fixed by
E Σ_i p_i·1[p_i > λ_r] = r·E Σ_i p_i, and the rule "query leaf i when p_i > λ_r" attains it. [sketch: gap named: the
proof of Theorem 6.20.2 should carry over line by line, since it uses only that the leaves are independent given
what is known and that p_i is measurable with respect to it; it is not written out, and the continuity of the law
of p that fixes λ_r needs (A, κ) to have a continuous joint law]

Its interest is the comparison it allows. Theorem 6.20.2 is a floor "for an algorithm told any further information
independent of the level-D increments" (chapter 6, §6.20). The scale is not independent of the increment: it
multiplies it. So the floor of Theorem 6.20.2 does not bind a reader that uses the key, and D1.1 is the floor that
does.

**Conjecture D1.2** (what the scale is worth, Gaussian cluster). Let the leaves under a parent be U_i = A_c +
√(v_D(1 − ϑ))·g_{i,1} with g_i standard normal in n_eff dimensions and κ_i = ‖g_i‖/√n_eff. The ratio of the floor
of Theorem 6.20.2 to that of D1.1 at recall r tends to 1 as n_eff → ∞ at a fixed threshold height, and for fixed
n_eff grows without bound as the height z_T grows, like the reciprocal of P(χ²_{n_eff}/n_eff ≥ (z_T/z*)²) for a
constant z* fixed by r. [conjecture; the toy below gives its size at the suite's heights]

**Proposition D1.3** (a statistical sorted range is a range). For a cluster sorted by key, constants a and b ≥ 0,
and a threshold t, the rows with a·â + b·√(1 − â²) ≥ t form one contiguous range of the sorted keys. [proved,
unrefereed: â ↦ a·â + b·√(1 − â²) is concave on [−1, 1], as in Lemma 4.4.1 and Lemma 1.7.3, so its superlevel set
is an interval]

With a = q·m̂ and b = ψ·σ_⊥(q), where σ_⊥(q)² is the cluster's mean of (q_⊥·x_⊥)²/(1 − â²), the proposition says
the rows a statistical width keeps are found by two binary searches, as the certified range is, at no bytes per row
skipped. σ_⊥(q) is σ_c(q) up to the cluster's rms scale, so nothing new is stored beyond that rms.

**Conjecture D1.4** (the tail of a cluster is a scale mixture read off its keys). Under H-scale the standardised
within-cluster tail is Ĝ_c(z) = (1/n_c)·Σ_i Φ̄(z/κ_i), a function of the cluster's key histogram alone. It predicts,
with no fit per query, (a) the measured within-cluster hazard of 1.97 to 2.77 per spread between 3 and 6 spreads,
where a normal tail has 4.7 (chapter 6, §6.9); a lognormal scale of coefficient of variation 0.30 gives 1.7
[model, `sim_scale.py`]; (b) that the exceedance rate at equal ζ_c differs between clusters (chapter 6, §6.7: 1.6 to
3.8 times between rad terciles), through the clusters' different scale laws; and (c) that the scatter of a
neighbour's level error widens with its height (chapter 6, §6.15), because the neighbours high above a cluster's
mean are its long rows. [conjecture; each of (a) to (c) is a check on existing dumps]

Why it would be new: I found no statement in the chapters or in the four searches I ran of a floor for readers that
know each leaf's scale, or of a cluster tail derived from the stored keys. Certified pruning of inverted lists by
the cosine law exists (see point 7).

### 4. Mechanism

Approximate k-NN, every query kind for the per-row-scale mechanism, in-distribution queries for the geometric one;
filters do not interfere, since the range is intersected with the visible rows as the certified range is.

- *Inside a visited cluster* that is not the home cluster, rows below the statistical range are never read, where
  today each is read at least at the first level.
- *In the order and the stop*, a cluster stops being all-or-nothing. A far cluster contributes its outer shell
  only, at a density the whole cluster does not have. This is the knapsack of Theorem 6.2.2 over finer units, and
  the expansion of Theorem 6.21.2 at zero expansion cost, because the key order is already the storage order. It is
  what sub-clusters gave in rows (2.1 to 3.8 times, chapter 6, §6.23) without their layout, which is what cost the
  exact queries 2 to 17%.
- *In the level widths*, a per-row scale in place of a per-cluster σ̂ may absorb part of the height term of rule
  (6.7), whose slope is fitted and not derived (§6 below, item 2).

The home cluster gains nothing: a query's neighbours inside its own cluster sit at the query's own radius, not in
the outer shell.

### 5. What the index would store or compute

Per cluster, the rms of ‖r_⊥‖ (4 bytes) and, for D1.4, 8 quantiles of the key (16 bytes). Per query and cluster,
two binary searches on the sorted keys, which the index path already performs for the certified range. No row
changes, no layout changes, no rebuild of codes.

### 6. The prize

In model T-κ with K = 500 clusters of 2,000 rows, k = 10, recall 0.9 and both rules told τ_k, the row rule reads
fewer rows than whole clusters by these factors [model, `sim_scale_gauss.py`, `sim_scale.py`; 30 to 40 queries a
cell]:

| ϑ | Gaussian cluster, n_eff = 20 / 40 / 100 | lognormal scale, CV 0.15, exact / seen through a noisy norm | CV 0.30, exact / noisy |
|---|---|---|---|
| 0.30 | 8.8 / 3.3 / 1.9 | 4.9 / 1.75 | 53 / 25 |
| 0.45 | 5.7 / 2.1 / 1.6 | 4.2 / 1.5 | 58 / 26 |
| 0.60 | 2.9 / 1.9 / 1.3 | 3.9 / 1.6 | 53 / 19 |

The figures at CV 0.30 are artefacts of a lognormal law whose top rows are extreme and should not be read as a
forecast. Where the scale carries no information, reading by a noisy scale costs about three times the rows (0.32
to 0.37 in the same toy at CV 0), so the rule must be gated on a measured ratio per index.

Tied to measured figures: at 1M the approximate path reads 61k LAION rows in 29 clusters to recall 0.95 (chapter 6,
§6.11), while the ten answers of an OOD query sit in 2 or 3 clusters (chapter 4, §4.4, the oracle rows). With
BioCLIP-2's computed scale variation of 0.15 the toy's range is 1.5 to 5 times fewer rows. Bytes fall by less than
rows, because a skipped inner row would have been dropped at its first read, at 4 to 18.5 bytes of a mean of 25 to 180
bytes a row [computed: the megabytes of chapter 6, §6.12 over the rows of §6.11, for glove, yahoo and LAION text]. **My estimate is 1.3 to 2 times fewer rows in the clusters that
are not the home cluster, and under 1.3 times in bytes; it is a guess**, and the evidence in point 7 is against it
on text corpora.

### 7. Prior art and the ruled-out chapter

- *The sorted key at a statistical width was rejected* [measured, `research/visit-order/hierarchy/layered.md` §4.4;
  chapter 6, §6.12]: glove needed 107 clusters against 77 at recall 0.95 and 5.10 MB against 4.61. What differs:
  that rule used the key as an estimate of the score's *mean*, with one spread for the cluster ("τ from the
  cluster's spread less what the key explains"), and failed because the key explains 4 to 20% of the variance
  (Model 6.12.2). The present rule uses the key for the row's *spread*. Model 6.12.2 does not cover it: a statistic
  can explain none of the variance of a score and still decide its tail.
- *Key ranges as sub-clusters gained nothing* [measured, `research/visit-order/subclusters.md`, layout (b): 0.97 to
  1.13 of the library's time at recall 0.8 to 0.95 on glove, yahoo and LAION text]. This is the nearest experiment
  and it is evidence against D1. What differs is less than I would like: sixteen equal-count shells keyed by a
  sub-centre and a spread are a coarse form of the row rule, and the null on glove and yahoo contradicts the
  geometric mechanism's toy, which predicts 1.3 to 1.9 times even at n_eff = 100. What it leaves untested is the
  per-row-scale mechanism on an image corpus: glove and yahoo have no scale variation, and LAION was run with text
  queries only. The arm exists on branch `subclusters-exp` and reruns on BioCLIP-2 or iNaturalist.
- *The dead list* (`research/origins/FINDINGS.md` §7): "Finer or nested clusters, radius ∝ K^(−0.06)" concerns
  certified radii; "per-cluster shape descriptions" concerns certified shapes. Neither is a statistical width.
- *Literature.* Pruning inverted lists by the law of cosines from each row's distance to its centroid is published
  ("CLIP: Lightweight Cosine-Law-Based Inverted-List Pruning for IVF-Based Vector Search", arXiv:2606.29968), and a
  per-query stopping test that uses residual norms appeared this month ("Per-Query Recall Guarantees for
  Approximate Nearest Neighbor Search in Dynamic Vector Databases", arXiv:2611.07579) [both cited, unchecked: titles
  and a search summary only; neither was read]. Either may already contain the statistical form.
- *Proposal 06 of this phase* (`06-moments-tails.md`, Direction 1, the "radial model") reaches the same model from
  the tails: it fits the recorded pooled tails of `program/approximate/CLAIMS.md` A2.4 by a lognormal scale mixture
  of coefficient of variation 0.20 (LAION text) and 0.25 (yahoo) [computed there]. The two notes were written
  independently and should be read together. What this one adds is the split into two mechanisms by query kind,
  the toy on anisotropic spectra in which the effect vanishes for tail offsets without a per-row scale, the floor
  D1.1, and the adjacent null on key ranges above, which that note does not cite. A fit of the pooled tail does not
  show that the mixing scale is the key's: pooling clusters of different spreads also gives a mixture, and the text
  models of `research/embedding-entropy/REPORT.md` (yahoo's is not among them) show no per-row scale. Statistic 1
  of point 8 is what separates the two.

### 8. Cheapest falsification

No build, one index, paired; half a day on the existing dumps.

1. *The statistic* of point 2, item 1. **Bar: at least 50% of the true top 10 outside the home cluster lie in the
   outer quartile of their cluster** (chance 25%), on BioCLIP-2 for in-distribution and for OOD queries
   separately, 1,000 queries each. Below 35% for both kinds, D1 is dead.
2. *The replay*, only if (1) passes: on the same dump, rows entering the first level under the row rule against
   whole clusters, each dial tuned to the same mean recall, 1,000 queries per kind. **Bar: 25% fewer rows at recall
   0.9 and 0.95, on each of 3 builds.** The comparison is paired within a build, so the seed noise of 2 to 9% does
   not enter the ratio; three builds show only that the ratio is stable.

### 9. Generality

The geometric mechanism should hold for any corpus whose clusters have a low participation ratio and whose queries
share their spectrum, learned or not (SIFT and glove included), but the null on glove and yahoo says to expect
little there. The per-row-scale mechanism is specific to encoders whose rows carry a common scale, which here means
the two image models. For L2 or inner-product scores with rows of unequal norm the scale is the stored norm of the
residual instead of the key, and Proposition 1.7.5 already sorts by a stored norm. The exact modes gain nothing: the
certified range already uses √(1 − â²).

### 10. Risks

- The adjacent null of point 7 may simply be the answer.
- Real clusters are not elliptical: a long residual may be long in a few nuisance directions the query does not
  weigh. `sim_shell.py` shows the effect vanish for tail offsets without a per-row scale.
- On an index where the scale is uninformative the rule costs rows (point 6), so it needs a build-time gate.
- Theorem 6.6.1's invariance must be re-proved for the rule: a shift v with v·m̂ ≠ 0 moves the part of the score
  the key knows, so the rule must be written on the residual of the score given the key. I have not done this.

---

## D2. Route in the metric of what the queries can see

### 1. The idea

A caption cannot say everything a picture shows. Pose, background, lighting and framing move an image embedding a
long way and a text embedding hardly at all. k-means on the rows minimises the rows' own within-cell variance, so
it spends cells on whatever varies most, these nuisance directions included. The rows a prompt wants then lie on
both sides of cell boundaries the prompt cannot see, and its answer is spread over cells that the order must find
one by one. The proposal is to choose the partition in the second-moment metric of the queries: k-means on the rows
mapped by Σ^½ for a query second moment Σ that mixes the families served.

### 2. The structural hypothesis

**H-vis.** There is a subspace V carrying a share ν of the rows' variance in which a query family T has almost no
second moment, and ν is large (a quarter or more). Equivalently, the cells of plain k-means explain markedly less
of the score variance for family T than for in-distribution queries.

*What the repository already says.* On the 200k BioCLIP-2 sample at K = 200 the cells explain 0.58 of the score
variance for the 369 held-out text prompts, 0.86 for species prompts and 0.87 for items; a species occupies 6.1
cells on average and 44 when weighted by rows; covering 9 of the 10 best takes 4.25%, 2.10% and 3.62% of the rows
[measured, `program/partition/experiment/RESULTS.md`, scores S4a and S4b and "Layout and shape", partition A1]. Text
offsets hold 12 / 14 / 12% of their energy in the first three bands of a cluster's local dimensions where residuals
hold 23 / 30 / 17%, and 47% beyond dimension 128 where residuals hold 15% [measured,
`research/text-queries/REPORT.md`, "Why"]. So text prompts weigh least the directions along which a cell's rows
vary most. In the leaves study, shrinking LAION clusters from 2,000 to 1,000 rows at 0.96M moved image queries to
0.72 of their time at recall 0.99 and text queries to 1.35 [measured by that study, preliminary and unchecked]:
finer cells of the same kind helped the family that sees what they split, and not the other.

*What to measure.* (a) ν: the share of tr(T_x), T_x the rows' total covariance, in the eigen-directions of Σ_T that
together hold the least 10% of tr(Σ_T). (b) The same three scores S4a, S4b and footprint for a partition by labels
(genus or species cells on BioCLIP-2, whose taxonomy `research/text-queries/fetch_meta.py` already fetches), as a
ceiling for what any semantic partition could give.

*How reliably it holds.* That captions under-determine images, and that this imbalance shapes CLIP's geometry, is
argued by Schrodi and others (2024, "Two effects, one trigger") [cited, unchecked: from memory]; the modality gap
itself is Liang and others (2022) [cited, unchecked]. Both concern CLIP-like models. For a text encoder with short
queries against long passages the same imbalance is plausible and unmeasured here. BioCLIP-2's gap is unusually
small (`research/text-queries/REPORT.md`), so it is a conservative test.

### 3. The mathematical target

Known, in `program/partition/CLAIMS.md` P1.7 [proved as an identity there]: the mean over a family of the score
variance left inside the cells is tr(W_P·Σ_T), the k-means objective for the rows mapped by Σ_T^½. P1.7 names two
reservations: neighbours live in the tail, which a variance does not describe, and the identity says nothing about
two families at once. The targets address those two.

**Conjecture D2.1** (rows, not variance). In the tree model with Gaussian leaves, let ϑ_f(P) be the share of family
f's score variance that partition P explains. By Theorem 6.20.2 the rows any reader needs for recall r are at least
B_leaf(r; ϑ_f(P)), which decreases in ϑ. So for one family the K-cell partition with the least floor is k-means in
that family's metric. [sketch: gap named: Theorem 6.20.2 is for a regular tree with equal within-node variance; a
partition chosen by the data breaks both, and the monotonicity in ϑ is read off (6.8) and not proved]

**Conjecture D2.2** (the metric for a mixed workload). For families f with weights w_f, the partition that
minimises Σ_f w_f·B_leaf(r; ϑ_f(P)) satisfies the first-order condition of k-means in the metric
Σ* = Σ_f w_f·b_f·Σ_f / tr(T_x Σ_f), with b_f = −∂B_leaf/∂ϑ at ϑ_f(P), the rows family f saves per unit of explained
share. So the families are mixed by their marginal cost in rows, not by their share of the queries, and the mix is
found by iterating the fit. [conjecture: the envelope argument, not written out] This is the partition's analogue
of "one basis for a mixture of query families" (`program/floors/CLAIMS.md` B4b), which mixes families for the
coding basis and whose first-order result, that a small share of a second family costs the first at second order
and gains the second at first order, I expect to hold here too.

**Conjecture D2.3** (footprint under a product model). Let rows be unit(s_y + v + w) with class means s_y in a
subspace S, a nuisance v in V ⊥ S whose law is the same for every class, and small isotropic w; let family T have
no component in V. If plain k-means splits V into J parts, an answer set of k rows of one class meets about
min(J, k) cells in expectation, and a partition measurable with respect to S meets one. [conjecture; the toy below
agrees in direction]

Why it would be new: D2.1 and D2.2 turn an identity about variance into statements about rows read, with a rule
for mixing families. I do not claim the mechanism is new (point 7).

### 4. Mechanism

Approximate k-NN, OOD queries. Fewer cells hold the answer, and the centres explain more of the score, so the
order reaches the answer earlier and the stop fires earlier. In-distribution queries pay if their neighbours are
decided by the nuisance directions; D2.2 is the rule for the trade. Filters are unaffected. The exact modes pay:
a partition that is not k-means in the rows' own metric has longer residuals, so wider certificates.

### 5. What the index would store or compute

Nothing at query time. The build maps the rows by Σ*^½ before k-means (one n × n product a row, about the cost of
one Lloyd pass at K = n) and needs a sample of the queries it will serve, which the mixed fit of chapter 1, §1.3
already takes. Everything downstream is unchanged.

### 6. The prize

In a toy with 2,000 classes in a three-level tree, six views in a nuisance subspace, about 220k rows and 192 cells,
read in the order μ_c + 3σ_c with exact σ_c [model, `sim_nested.py`, two seeds, 400 queries a kind]:

| Nuisance share of row variance | Partition | Text: mean rows to recall 0.9 | Image: mean rows to recall 0.9 |
|---|---|---|---|
| 26 to 31% | plain k-means | 1.41%, 2.04% | 0.84%, 0.86% |
| | k-means in the text metric | 0.87%, 0.90% | 0.76%, 1.01% |
| | genus cells from the labels | 0.64%, 0.64% | 0.53%, 0.56% |
| 15% | plain k-means | 0.78% | 0.69% |
| | k-means in the text metric | 0.85% | 0.74% |

So 1.6 to 2.3 times fewer rows for the text family at a large nuisance share, image queries between 10% better and
17% worse, and nothing at a small share. A nested partition (48 parents in the text metric, 4 children each by
plain k-means) was worse than plain k-means for both families in every run (1.74% and 2.33% for text) and is not
proposed. In the toy the share of image-score variance the cells explain fell from 0.62 to 0.50, which is the cost
to the exact modes.

Tied to measured figures: every (μ, σ) order reaches recall 0.86 at 1.6% of rows on LAION text where the
clairvoyant order reaches 0.97 to 0.99 (chapter 6, §6.7), and on BioCLIP-2 the held-out prompts need 4.25% of rows
to cover 9 of 10 where species prompts need 2.10%. **If held-out prompts could be brought to the species prompts'
footprint the gain would be about 2 times in rows for the hardest OOD queries; this is a guess, bounded above by the
label ceiling of point 8.**

### 7. Prior art and the ruled-out chapter

- Chapter 8, §8.4 ruled out coding-cost assignments and balanced k-means against bars on coding and decisions. None
  of its arms changed the metric of the k-means, and P1.7 was recorded as an identity and not run.
  `research/groupings/REPORT.md` §3.4 assigned rows by the M⁻¹ norm, the certificate's metric, and moved coordinates
  read by under 1%; that is a different metric for a different use. §8.4 names what would reopen it: "a neighbour-graph
  partition at thousands of cells for the approximate order alone". D2 is a different reopening and must clear the
  same kind of bar.
- Query-aware partitions are published as learned mechanisms: LIRA (arXiv:2503.23409) and "Cluster with Auctions
  for Vector Search" (arXiv:2607.13728) train on the query distribution; OOD-DiskANN (arXiv:2211.12850) and
  RoarGraph ([33] of `related-work.md`) do the same for graphs; ParlayANN's authors report that inverted-file
  indexes answer OOD queries poorly and call adapting them open (arXiv:2305.04359) [all cited, unchecked: search
  summaries]. None was found to state a second-moment metric or a rule for mixing families.

### 8. Cheapest falsification

1. *One statistic, no build*: ν of point 2 on BioCLIP-2 and on LAION. **Below 0.15, stop**: the toy shows no gain
   there.
2. *The ceiling, no new k-means*: S4b for genus or species cells against partition A1 on the 200k sample. **If
   the labels do not cut S4b for held-out prompts by 30% (4.25% to 3.0% or less), stop**: no partition by meaning
   will.
3. *One arm in the existing harness* (`program/partition/EXPERIMENT-SPEC.md`): k-means on rows mapped by Σ*^½ at
   text shares 0.2, 0.5 and 1. The seed spread of S4b there is 0.0055 for text and 0.0060 for items, 13 to 17% of
   the score, so **the bar is S4b for held-out prompts at most 0.70 of A1's, as a mean over 3 seeds of each, with
   S4b for items at most 1.15 and S1b (bytes at w* = 0.06) at most 1.05**. That is six builds of the 200k sample.
4. Only then a timed comparison: 3 seeds of each partition and 1,000 queries a kind, bar 25% in time to recall 0.9
   and 0.95 for OOD queries.

### 9. Generality

It should hold wherever queries and rows come from different encoders or different kinds of object: text against
images, short queries against passages. For in-distribution queries Σ_T is the rows' own second moment, which
weights the directions of largest variance, "the opposite of whitening" (P1.7), and plain k-means is already close.
For SIFT and glove with their benchmark queries nothing is expected. The identity is metric-free: for L2 it holds
with distances in place of scores.

### 10. Risks

- On BioCLIP-2 species prompts are already at 0.86 explained and 2.1% of rows; the gain, if any, is confined to
  free descriptions and prompts for absent taxa, the smaller and harder part of the workload.
- The partition serves the coding basis and the sorted range as well. A gain in the order may be paid back in
  bytes read by exact queries, as balanced k-means paid in decisions (§8.4).
- The seed noise is as large as a moderate gain, so the test needs the builds listed.
- "Text is not one family" (`program/floors/CLAIMS.md` B4d): the metric fitted on training prompts may not serve
  prompts unlike them.

---

## D3. The temperature law: scores as calibrated log-odds

### 1. The idea

The loss that trained a CLIP-like model says what a score means. At the optimum of the symmetric InfoNCE loss the
score of a pair is, up to a constant, the temperature times the pointwise mutual information of the pair. Three
laws for the scores of one query over a corpus follow, and they speak to the question the brief asks: whether the
loss implies a law for the tail that the stop needs.

### 2. The structural hypothesis

**H-cal.** For queries q of the trained query modality and rows x of the corpus,
q·x = c₀ + Θ·PMI(q; x) + a(x), with PMI(q; x) = ln[p(q | x)/p(q)], c₀ a constant of the model and a(x) a per-row
term of small variance.

That PMI minimises the symmetric InfoNCE loss is published (Uesaka and others, arXiv:2404.19228) [cited, unchecked:
abstract through a search summary]; the density-ratio form of the optimal critic goes back to van den Oord, Li and
Vinyals (2018) [cited, unchecked: from memory]. Whether a trained model sits at that optimum is an empirical
matter, and softmax classifiers are known to be over-confident [cited, unchecked].

*What to measure*, with no index: for 1,000 text queries and all N rows by brute force, the free energy
L_q = Θ·ln((1/N)·Σ_x exp(q·x/Θ)), with Θ read from the checkpoint's logit scale.

### 3. The mathematical target

**Proposition D3.1** (the envelope). For any unit q, any corpus and any Θ > 0, the number of rows with
q·x ≥ L_q + Θ·z is at most N·e^(−z). [proved, unrefereed: Markov's inequality for exp(q·x/Θ) under the uniform law
on rows]

It is sound and needs no hypothesis, but L_q is a sum over every row. H-cal is what makes it usable:

**Conjecture D3.2** (one free energy for all queries). Under H-cal with a ≡ 0, L_q = c₀ for every query of the
family, because the mean over rows of p(q | x)/p(q) is 1. So the tail of every query lies under one envelope,
N·exp(−(s − c₀)/Θ), fixed at build. [model: an identity under H-cal]

**Conjecture D3.3** (an end point, and the size of the relevant set). Under H-cal, q·x ≤ c₀ + Θ·ln(1/p(q)), and a
query whose best rows are confidently relevant has n_q ≈ N·exp(−(s_max − c₀)/Θ) relevant rows. [model]

**Conjecture D3.4** (hardness is self-information). The per-query calibration factor κ_q of chapter 6, §6.10, whose
10 to 90% range is e^(−2.5) to e^(+1.6), is to first order an affine function of (s_max − c₀)/Θ. [conjecture]

*A consistency check on figures in the chapters* [computed, under two assumptions I could not check: Θ = 0.01 for
BioCLIP-2, CLIP's usual value, and a Gaussian bulk]. Chapter 4, §4.4 gives an OOD score spread of 0.040, a best
score 5.9 spreads (0.236) above the median, and a 10th best 0.4 spreads (0.016) below the best. A Gaussian bulk
puts c₀ at the median plus 0.040²/(2Θ) = 0.08; D3.3 with n_q between 10 and 100 puts the best score 0.17 to 0.20
above the median, against 0.236. The top ten span 1.6Θ, where an exponential tail of rate 1/Θ would span 2.8Θ.

*What the toy says* [model, `sim_infonce.py`: a linear image tower and free class vectors in 24 dimensions, 1,000
classes, symmetric InfoNCE at fixed Θ, a fresh corpus of 100,000 rows]. L_q varies over queries by 0.48, 0.24 and
0.17 nats at Θ = 0.03, 0.06 and 0.12, but the best score varies as little (0.53, 0.19, 0.10), so the toy, whose
classes are all the same size, cannot tell calibration from homogeneity. The end point of D3.3 is exceeded by 2 and
1 nats at the two lower temperatures and holds at 0.12. The hazard between the 1st and 10th best is 76, 77 and 92
per unit of score at the three temperatures: it does not scale with 1/Θ. **A law "hazard ≈ c/Θ" is contradicted in
this toy**, where the encoder's capacity and not the temperature sets the geometry; the envelope held with 3 to 100
times to spare. (The script holds a 1,000 × 100,000 score matrix and its sorted copy, several gigabytes.)

### 4. Mechanism

None directly. D3.2 would give a tail whose rate is fixed by the model and not estimated per query, which is what
the stop on expected misses lacked (chapter 8, §8.3: "a tail estimated per query is off by a factor of 2 to 4").
D3.4 would give the per-query price that Theorem 6.2.4 needs before any row is read. A stop that subtracts the
partition mass of the rows read from N·exp(c₀/Θ) would be exact in form, but it needs L_q to a relative precision
of about 1/n_q, which no calibration will give; I do not propose it.

### 5. What the index would store or compute

Two numbers a query family (c₀ and Θ). Per query, nothing beyond the scores it reads.

### 6. The prize

**A guess: at most the 5 to 25% that the pooled stop loses to a fixed cluster count on four datasets (chapter 6,
§6.9), and only if D3.2 or D3.4 survives.** Its value is mainly that it is the cheapest test in this note and
either gives the stop a model-fixed tail or closes the question.

### 7. Prior art and the ruled-out chapter

The PMI reading is published (point 2). Chapter 8, §8.3 dropped the stop on expected misses because no estimated
tail made its setting a recall; D3 would reopen it only with a tail fixed by Θ, and must clear §8.3's bar. I found
no use of the training temperature in a search index, in four searches that were not aimed at this.

### 8. Cheapest falsification

A few hours, no build, so the seed noise does not apply.

1. The spread of L_q over 1,000 text queries. **Bar: its standard deviation is at most half that of τ_10 over the
   same queries, and at most 1 nat in units of Θ.** Otherwise D3.2 says nothing the top score does not.
2. The correlation of ln κ_q, or of the rows a query needs to recall 0.9, with (s_max − L_q)/Θ. **Bar: a
   correlation of at least 0.5 in absolute value.**
3. The same on a second model of different temperature and loss (a SigLIP or a text bi-encoder trained at scale
   20), since one model cannot separate Θ from the data.

### 9. Generality

Models trained with a softmax contrastive loss at a known temperature. A sigmoid loss (SigLIP) gives the pair's
log-odds with a bias in place of PMI [cited, unchecked]. Image against image scores in a CLIP model are not trained
by the loss, so the law says nothing about in-distribution queries there. It does not exist for SIFT or glove.

### 10. Risks

The toy already contradicts the hazard form. Trained models are over-confident, so a(x) may be several nats. The
laws may be true and useless: the envelope is a Markov bound and is loose where the stop needs it.

---

## D4. The planted-query model: likelihood order, steering by found rows, a coherence stop

### 1. The idea

Chapter 6 orders clusters by the chance that a row of the cluster scores above τ_k, with a cluster's scores
modelled by their mean and spread. A different model says a query is a noisy image of one point u of the corpus
(q = a·g + b·u + ξ, g along the modality gap, ξ cross-modal noise), and its answer is the rows near u. Three things
would follow: the Bayes order is the posterior that u lies in the cluster, a Gaussian likelihood of the query under
b²Σ_c + Σ_ξ; once one answer is found the rest are near it, so the order should be steered by the centres' scores
against the found row (feature F4 of `research/visit-order/hierarchy/policy.md` §11.5, proposed there and never
run); and the stop could be certified by in-distribution geometry, by excluding every cluster with no row within
the answer set's coherence of a found row.

### 2. The structural hypothesis

**H-plant.** The rows of the true top k are mostly rows near one point of the corpus, and they are mutually close:
the least cosine between the best row and the other nine is near the value it has for in-distribution queries.

*What to measure*: that least cosine, for OOD and in-distribution queries; and whether the 2 or 3 clusters that
hold an OOD query's answers (chapter 4, §4.4) are neighbours of one another or unrelated.

### 3. The mathematical target

**Conjecture D4.1.** Under H-plant with isotropic ξ the likelihood order is μ_c + (b/2)·rad_c² in the units of the
gap-removed query, a radius order whose weight is proportional to the query's image-like scale b. It would explain
why the fitted radius weight was 0.5 for images and 0.1 for text (chapter 6, §6.6) and why clusters of large rad
hold more rows above τ_k at equal ζ_c (§6.7). [model: algebra from ‖q − b·m_c‖²]

**Conjecture D4.2** (a coherence stop). If the top k lie within cosine κ₀ of one another, a reader that stops when
no unread cluster can hold a row within κ₀ of any of its k held rows has recall 0 or 1, and 1 as soon as one held
row is a true answer. [proved, unrefereed, as stated, for a reader that searches the clusters it reads exactly: if a held row is a true
answer, every other answer is within κ₀ of it, so none is in an unread cluster and all are held; if none is, every
answer is unread]

### 4 to 6. Mechanism, storage, prize

The order and the stop of the approximate k-NN, for OOD queries. The likelihood needs nothing beyond the 16 stored
directions and Σ_ξ, one n × n matrix a family. The prize would have been the gap between the (μ, σ) orders and the
clairvoyant order, 0.86 against 0.97 to 0.99 at 1.6% of rows on LAION text (chapter 6, §6.7).

**The toy does not support it** [model, `sim_planted.py`: 2,000 classes, about 220k rows, 200 k-means cells that
are not the classes, 400 queries a kind, exact Σ_c for every order]. Recall at 2% of rows for OOD queries:

| Cross-modal noise ‖ξ‖, within-class shape | μ_c + 3σ_c | ζ-order, true τ_k | likelihood order | clairvoyant | steering by the best found row, weight 0 / 1 / 2 |
|---|---|---|---|---|---|
| 0.15, compact classes | 0.849 | 0.848 | 0.851 | 0.927 | 0.849 / 0.836 / 0.818 |
| 0.3, compact classes | 0.838 | 0.846 | 0.847 | 0.926 | 0.838 / 0.833 / 0.822 |
| 0.6, compact classes | 0.683 | 0.691 | 0.691 | 0.843 | 0.683 / 0.649 / 0.641 |
| 0.3, diffuse classes | 0.573 | 0.587 | 0.594 | 0.748 | 0.573 / 0.559 / 0.548 |

The likelihood order is within about 0.02 of the (μ, σ) orders everywhere, the isotropic form is no better, and steering
by a found row loses recall at every weight, including where 90% of the top ten are rows of the query's class. The
found row's neighbours share its nuisance, which the query does not rank by. The answer sets of OOD queries are
loose in the toy (least cosine 0.45 to 0.79 against 0.66 to 0.89 in distribution), and the rows within that cosine
of the best row are 0.2 to 7.7% of the corpus, so the coherence stop would exclude little. In every cell the
clairvoyant order needs 1.5 to 4.5 times fewer rows to recall 0.9 than any order from (μ_c, Σ_c): in the toy, as on the data, the gap
is not closed by a better function of the cluster's first two moments.

### 7. Prior art

F4 of `policy.md` §11.5; pseudo-relevance feedback and query expansion in retrieval (Rocchio; Chum and others 2007)
[cited, unchecked]; routing by a mixture model's posterior is the soft assignment of a Gaussian mixture.

### 8. Cheapest falsification

Already half done by the toy. On real data, the two statistics of point 2, within one build. **Bar to reopen: the
least cosine within the true top 10 of OOD queries is at least 0.9 of its in-distribution value, and the rows
within it of the best row are under 0.5% of the corpus.** Then run `policy.md`'s planned F4 ceiling: the order by
centre score against the true nearest neighbour, bar 25% fewer rows to recall 0.9 on 1,000 queries.

### 9, 10. Generality and risks

The model needs classes; it is the taxonomy of BioCLIP in particular. The risk is the one the toy showed: an OOD
query's top k is decided in part by noise that no in-distribution neighbour predicts.

---

## 5. Set aside without a direction

- **Sparse features and inverted lists.** `research/origins/FINDINGS.md` §7 argued against dictionary codes with
  inverted lists for the exact modes: the stopping rule for unseen rows is an ℓ1 sum of worst cases. For the
  approximate mode the idea is open in principle, and sparse codes of dense embeddings are published as a mechanism
  (CSR, "Beyond Matryoshka", 2025) [cited, unchecked]. But this repository's own measurement is that image
  residuals are Gaussian once scale is removed, and that the sparse independent directions found in the two OpenAI
  text models cost a scalar code 3 to 6 times more than they gain (`research/embedding-entropy/REPORT.md` §2). On
  the worked example there is no measured sparsity to build on. What would reopen it: a dictionary of 16n atoms
  with 32 active that explains over 90% of q·x for OOD queries on BioCLIP-2.
- **Prefix structure.** It exists by training in Matryoshka models only; BioCLIP and LAION CLIP are not such
  models, and the fitted dual basis already orders coordinates by what they are worth (chapter 1, §1.3).
- **Centring, whitening, dominant directions.** A common mean vector adds the same amount to every row's score and
  is absorbed by the centres; a component of the query along directions in which no cluster varies changes nothing
  (Theorem 6.6.1). The stored basis already whitens against the query profile. An exact second key along the gap
  direction is an unbuilt lead of `research/text-queries/REPORT.md`; on BioCLIP-2 the gap holds 17% of the offset
  energy, so it could narrow a certificate by at most 9% [computed: 1 − √0.83].
- **Neural collapse and hierarchical means.** The strong form, rows as class means plus small noise, fails here:
  the rms residual falls only as N^(−0.07) (chapter 4, §4.4) and the radius as K^(−0.06) (`origins/FINDINGS.md`
  §7). The weak form, a tree of means that explains a share of the score, is model T of chapter 6, §6.19 to §6.20.
  What the labels add is the ceiling experiment of D2, point 8.
- **One basis for several query families.** Proved and priced in `program/floors/CLAIMS.md` B4b to B4d; not
  re-proposed.

## 6. Outside the lens

1. **The clairvoyant gap is not an order problem at the cluster level.** In every toy cell of D4 three different
   Bayes-motivated orders agree to about 0.02 and all sit 1.5 to 4.5 times above the clairvoyant order in rows. That matches
   chapter 6, §6.7 and `policy.md` §11.5: the missing information is below the cluster. D1 and the sub-cluster work
   act there; a better cluster key does not.
2. **Rule (6.7) with a per-row scale.** The height term m·ζ_c of (6.7) is fitted, and the scatter widens with
   height (chapter 6, §6.15). Both are what a per-cluster σ̂ would show if a neighbour's error scaled with the row's
   own norm, which each level stores in 4 bits. A check on the existing dumps: regress e on z with σ̂ replaced by
   σ̂·u_i/rms(u), u_i the row's stored norm; if the slope on z falls towards √(1 − ϑ), the height term is a proxy
   for the row's scale. [conjecture; I could not tell from the chapter whether the built width is per row]
3. **Saturation as the source of the slope near 1.** Proposition 6.14.1 says the slope is 1 exactly when e is a
   linear function of s. A quantiser that clips does that: beyond its range the error grows one for one with the
   coordinate. Clip rates of 2.0 to 2.6% are on record (chapter 1, §1.3), and a query's neighbours are the rows with
   extreme coordinates along its offset. Chapter 6 and chapter 8, §8.9 do not mention clipping as a source of the
   slope. [conjecture; the check is the slope among neighbours with and without a clipped coordinate]
4. **A caution on small gains.** The leaves study's "leaves win" did not survive 1,000 queries and 3 builds. The
   toys here use 30 to 400 queries and one or two seeds; their ratios above 1.5 are indicative and those below are
   not findings.

## Ranking, and what I would do first

D1, D2, D3, D4. D1 is first because its test costs half a day on dumps that exist, needs no build, is paired
within a build so that the seed noise does not blur it, and its mathematics (a floor for readers that know each
leaf's scale, and a cluster tail read off the keys) is new to these notes whichever way the test falls; I put its
chance of clearing its bar on an image corpus at about one in four, because the nearest experiment on text corpora
found nothing. D2 has the better evidence that the structure exists (0.58 against 0.87 explained, a species over 44
cells) and the larger possible gain for the hardest OOD queries, but its mechanism is published, it changes the one
object that three uses share, and its test needs six builds to rise above the seed noise. D3 is cheap and mostly
explanatory, and its strongest form already failed in a toy. D4 is recorded so that nobody repeats it without the
two statistics that would reopen it.

First, in one sitting on the existing BioCLIP-2 and LAION dumps, I would compute four statistics that need no build
and decide three of the four directions: the share of true neighbours in the outer key quartile of their cluster
(D1), the nuisance share ν and the label ceiling for S4b (D2), the spread of the free energy L_q over text queries
(D3), and the coherence of the true top ten (D4). Only the directions whose statistic clears its bar would go on to
a replay or a build, D1's replay before D2's six builds.

## Symbols

| Symbol | Meaning | Where |
|---|---|---|
| κ_i | the scale of row i in its cluster, √(1 − â_i²) over the cluster's rms (local; not chapter 0's κ) | D1 |
| σ_⊥(q) | the cluster's spread of q_⊥·x_⊥ per unit of √(1 − â²) | D1 |
| Ĝ_c | the standardised tail of cluster c as a scale mixture over its keys | D1.4 |
| model T-κ | model T of chapter 6 with leaf values A_c + κ_i·ε_i and κ_i known | D1 |
| home cluster | the cluster whose cell holds the query | D1 |
| Σ_T, Σ* | the second moment of query family T; the mixed metric of D2.2 | D2 |
| T_x, W_P | the rows' total covariance; the pooled within-cell covariance of partition P | D2 |
| ν | the share of the rows' variance in directions family T does not weigh | D2 |
| ϑ_f(P) | the share of family f's score variance that partition P explains | D2 |
| S4a, S4b, S1b | scores of `program/partition/EXPERIMENT-SPEC.md`: explained share; rows to cover 9 of 10; bytes at w* = 0.06 | D2 |
| Θ | a model's training temperature; its logit scale is 1/Θ | D3 |
| L_q | the free energy Θ·ln((1/N)·Σ_x exp(q·x/Θ)) of query q | D3 |
| c₀, a(x) | the constant and the per-row term of H-cal | D3 |
| n_q | the number of rows relevant to query q | D3 |
| κ₀ | the least cosine within an answer set (local) | D4 |
