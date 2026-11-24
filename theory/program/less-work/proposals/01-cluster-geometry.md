# 01. The geometry of the partition and cluster-level decisions

**Question.** An approximate k-NN query reads whole clusters. Which properties of the partition and of a cluster's
summary decide how many it must read, what is the least any partition could read, and which changes to the partition
could read less?

**How the parts fit.** Direction 1 treats the read of one query as a hypothesis test between two laws on the cell
label. That gives an identity for the cost, a split of everything a partition can save into two terms (routing and
propensity), a sharp floor that holds for every partition in a Gaussian model, and a one-parameter formula that fits
the measured law of the read of chapter 6, §6.11. Directions 2 and 3 are the two terms made constructive: a partition
built in the metric that carries routing information (Direction 2), and cells stratified by a row's propensity to be
an answer (Direction 3). Direction 4 is a law for a second assignment. §5 lists the starting points of the brief that
I examined and would close.

**Map.**

| § | Direction | Target | Status of what is here |
|---|---|---|---|
| 1 | The read as a hypothesis test: a sharp floor and a one-parameter law | Propositions 1.1, 1.2; Theorem 1.3; Law (1.2); Conjectures 1.4, 1.5 | two propositions and the theorem proved, unrefereed; the law fitted to §6.11 and checked against a second measurement |
| 2 | The partition as a variational problem: cells against read regions, the metric, the cell masses | Problem V; Proposition 2.1; Sketch 2.2; Conjectures 2.3, 2.4 | a proposition proved, unrefereed; the rest sketch and conjecture; toys |
| 3 | Propensity shells | Proposition 3.1; Target 3.2 | proved in a model; a toy; overlaps `06-moments-tails.md` |
| 4 | A redundancy law for second assignments | Target 4.1 | a toy that agrees with the two measurements on record |
| 5 | Examined and closed | Lemma 5.1 | proved, unrefereed |

**Reading done.** `theory/README.md`, `00-notation.md`; `06-approximate.md` opening, §6.1 to §6.11, §6.12, §6.14, §6.15
in part, §6.19 to §6.27 and Open; `01-certificates.md` §1.7, §1.8; `04-cost-laws.md` §4.2, §4.7, §4.8;
`08-ruled-out.md` table and §8.4; `07-open-problems.md` §7.1 "Approximate search", §7.3, §7.4;
`program/library/partition.md` §3 to §6; `program/partition/CLAIMS.md` P1.5 to P1.9, P2.1, P2.4, P4, P5, L, S;
`program/floors/CLAIMS.md` B2c to B3f; `less-work/inputs/cluster-size-2026-11-24.md` ("the leaves study" below);
and, of this phase, `00-headroom-audit.md` §2.1 to §2.3, `06-moments-tails.md` §1, `07-other-metrics.md` §4.1.

**Overlaps with sibling proposals.** The scratch directory is shared, and three siblings reached nearby ideas
independently. Proposal 02 (its file was not written when I finished; its scripts are `sim1_ib.py`, `sim2_law.py`)
tests an information-bottleneck exponent for the read in the same planted Gaussian model. `06-moments-tails.md`,
Direction 1, and `03-embedding-structure.md`, D1, state a per-row scale law (my Direction 3).
`03-embedding-structure.md`, D2, proposes k-means in the queries' metric (the build change of my Direction 2), with
measured evidence I cite in §2.5. I read only the headings and that one section of 03. So Directions 2 and 3 are
corroborated more than they are new; what this file alone has is Direction 1 (the floor, the split, the fitted law
and its footprint check), the variational form and the allocation law of Direction 2, the choice of norm in
Direction 3, Direction 4 and Lemma 5.1. I say at each point what is added.

**Noise, and how the bars are set.** The leaves study finds that rows read differ by 2 to 9% between k-means seeds
and are identical within a build, and that times need 3 seeds and 1,000 queries to resolve 8 to 15%. So every test
below is on counts, uses 1,000 queries, and is of one of three kinds: no build at all (dumps, matrices); paired on
one build, where the seed cancels (Direction 3); or between builds, with at least 3 seeds an arm and a bar of 1.25
(Direction 2), or 10 seeds where a correlation is wanted (§1.7, test 3).

**Web searches** (three, and one page fetched): the list-of-points lower bound of Andoni, Laarhoven, Razenshteyn and
Waingarten; inverted-file partitions with "noise stability", "Borell" or "information bottleneck"; hubness with
inverted files. Results are in §1.6 and §3.6.

## 0. Local symbols

Chapter 0's symbols hold. This file adds the following; each is local to it.

- (Q, X): a query and one of its answers, as random vectors. The **pair model** takes them jointly Gaussian, each
  standard normal in ℝ^D, with E[Q Xᵀ] = ρ·I, 0 < ρ < 1; the other rows are independent standard normal vectors,
  independent of (Q, X). ρ is here this **pair correlation** (chapter 0 allows a declared correlation; it is not
  ρ_{g,ℓ} or ρ_q). ρ₁ ≥ ρ₂ ≥ … are canonical correlations when the pair is not isotropic. D is the dimension of the
  model, not n.
- γ is the standard Gaussian measure of ℝ^D. A partition has cells A_c with **masses** η_c = γ(A_c) (on data,
  n_c/N). A static rule has **read regions** R_c: it reads cell c for query q when q ∈ R_c. ξ_c = γ(R_c).
- C = c(X) is the label of the cell holding the answer. P_C^ans is the law of C over (query, answer) pairs,
  P_C^rows the law of the label of a random row, P_{C|q} the law of C for the answers of q.
- **Share** Sh(K, r): the expected share of the rows read by a rule that reaches recall r, Σ_c η_c ξ_c. The notes
  write Φ(K) for the measured share (§6.11); I avoid that letter because Φ is the normal distribution.
- a_K = Φ̄⁻¹(1/K) and z_r = Φ⁻¹(r).
- J_ρ(η, ξ) = Pr[G₁ ≥ Φ̄⁻¹(η), G₂ ≥ Φ̄⁻¹(ξ)] for standard normal G₁, G₂ of correlation ρ (not §6.10's J_c).
- h(r) = −r ln r − (1 − r) ln(1 − r), in nats. d(r‖b) = r ln(r/b) + (1 − r) ln((1 − r)/(1 − b)).
- I_IB(R) = sup{I(Q; T) : T depends on (Q, X) through X only, I(X; T) ≤ R}, the information-bottleneck function.
- υ(x) = √(rᵀΣ_Q r), the **query-metric scale** of a row with residual r.
- T, B_P, W_P: the rows' total covariance and its between-cell and within-cell parts for a partition P; Σ_qq = E qqᵀ
  (as in `program/partition/CLAIMS.md` P1.7).
- Z(q, x): the standardised key of the answer's cell, defined in Conjecture 1.5.

Tags are the README's. A statement proved in this file is [proved, unrefereed]. Toy results are [model] and name
their script; scripts are in the session scratch directory under `p01/` (listed in §8).

---

## 1. Direction 1: the read as a hypothesis test, a sharp floor, and a one-parameter law

### 1.1 The idea

Fix a query. Each row carries a label, its cell. The rows that answer the query have one law on the labels, and the
rows at large have another. A rule that reads a set of cells to catch a share r of the answers is a test between
those two laws: its power is the recall and its false-alarm mass is the share of rows read. So the least possible
read is the Neyman–Pearson function of the two laws, and how far apart the two laws can be is limited by what a
K-valued label can know about a query's direction. In Gaussian space that limit is an isoperimetric theorem (Borell's
noise-stability inequality), and it gives an exact floor for every partition into K cells, of any shape, under any
routing rule. The floor has one parameter, the correlation ρ between a query and its answers, and its closed form
fits the measured law of the read.

### 1.2 The mathematical target

**Setting.** As in §6.1: recall is the mean share of the true k found, a probe of cell c costs its rows, and a
static rule chooses its cells from the query alone. In the population form the rows have law P^rows, a query q has
answers with law P_{X|q}, and the cost is the P^rows-mass of the cells read.

**Proposition 1.1** (the read is a Neyman–Pearson function). [proved, unrefereed] For one query q, the least mass of
cells whose answers have mass at least r is

    β_r(q) = min{ P_C^rows(V) : P_{C|q}(V) ≥ r },

over sets V of cells, with a fractional last cell. It is attained by reading cells in decreasing P_{C|q}(c)/P_C^rows(c).

*Proof.* This is Theorem 6.2.2 with values P_{C|q}(c) and weights P_C^rows(c): the fractional knapsack is filled in
density order, which is the Neyman–Pearson lemma for the two laws on the label. ∎

So the cost of a partition for a query law is E_q β_r(q), a functional of the partition alone. The order as built
approximates the likelihood ratio by the key μ_c + ψσ_c(q).

**Proposition 1.2** (two terms, and no third). [proved, unrefereed] For every partition, every query law and every
static rule of mean recall r and mean share Sh,

    ln(1/Sh) ≤ ( I(Q; C) + KL(P_C^ans ‖ P_C^rows) + h(r) ) / r.                                   (1.1)

*Proof.* Let S = {(q, c) : the rule reads c on q}. Under the joint law of (Q, C) its mass is r; under the product
P_Q × P_C^rows its mass is Sh. Kullback–Leibler divergence does not increase when both laws are mapped to the
indicator of S, so KL(P_{QC} ‖ P_Q × P_C^rows) ≥ d(r‖Sh) ≥ r ln(1/Sh) − h(r). The left side is
E_q KL(P_{C|q} ‖ P_C^rows) = I(Q; C) + KL(P_C^ans ‖ P_C^rows), by adding and subtracting ln P_C^ans. ∎

The first term is **routing information**: what the answer's cell says about the query. The second is
**propensity**: how unevenly answers fall on cells, compared with rows. A partition can lower the read only through
these two. The second vanishes when every row is equally likely to be an answer (queries drawn like the rows), and it
is what "hubs" supply when queries come from another law. I(Q; C) ≤ I_IB(ln K) because C is a function of X with
entropy at most ln K, and for a jointly Gaussian pair I_IB(R) ≤ ρ₁²·R (the strong data-processing constant of a
Gaussian channel is its squared maximal correlation [cited, unchecked]). (1.1) is loose by a factor of about 4 in
share at the sizes of interest [computed, for the Gaussian channel at ϑ = 0.45]; the next theorem is sharp.

**Theorem 1.3** (a floor for every partition). [proved, unrefereed; Borell's inequality cited, unchecked] In the pair
model, let {A_c} be any measurable partition of ℝ^D with masses η_c and {R_c} any measurable read regions with
ξ_c = γ(R_c). The rule's share is Sh = Σ_c η_c ξ_c and its recall is r = Pr[Q ∈ R_{c(X)}]. Then

    r ≤ Σ_c J_ρ(η_c, ξ_c).

If the cells have equal mass 1/K, then

    r ≤ Pr[ G₂ ≥ Φ̄⁻¹(Sh) | G₁ ≥ a_K ],      so      Sh ≥ Sh_fl(K, ρ, r) = Φ̄(b),  b the root of Pr[G₂ ≥ b | G₁ ≥ a_K] = r.

The dimension D does not appear.

*Proof.* Borell's inequality: for ρ-correlated standard Gaussian vectors and measurable sets A and B,
Pr[X ∈ A, Q ∈ B] ≤ J_ρ(γ(A), γ(B)), with equality for parallel half-spaces [cited, unchecked: Borell 1985; the
two-set form as in Mossel and Neeman 2015]. Sum over cells: r = Σ_c Pr[X ∈ A_c, Q ∈ R_c] ≤ Σ_c J_ρ(η_c, ξ_c). For
fixed η, ∂J_ρ/∂ξ = Pr[G₁ ≥ Φ̄⁻¹(η) | G₂ = Φ̄⁻¹(ξ)] = Φ̄((Φ̄⁻¹(η) − ρΦ̄⁻¹(ξ))/√(1 − ρ²)), which decreases as ξ grows, so
J_ρ(η, ·) is concave. With η_c = 1/K, Jensen gives Σ_c J_ρ(1/K, ξ_c) ≤ K·J_ρ(1/K, Sh), since Sh is the mean of the
ξ_c, and K·J_ρ(1/K, Sh) is the conditional probability stated. ∎

*Remarks.* (i) The read regions are arbitrary, so the floor holds whatever summary of a cluster the router holds,
of any size. (ii) It holds for a rule that adapts to the rows it has read, by the argument of Theorem 6.20.2: the
other rows are independent of (Q, X), so given them the rule is a family of read regions, and the bound is concave in
the share. I have not written this out, so for adaptive rules it is a [sketch: gap named: the step that fixes the
answer's row, as in Theorem 6.20.2's proof]. (iii) Since G₂ given G₁ = g is N(ρg, 1 − ρ²) and g ≥ a_K,
Sh_fl ≤ Φ̄(ρ·a_K − z_r·√(1 − ρ²)). The right side is therefore not a floor. It is the form the floor takes when the
answer's cell is exactly at a_K, and it is the law below.

**Law (1.2)** (a one-parameter law of the read). [model, fitted]

    Sh(K, r) = Φ̄( ρ·a_K − z_r·√(1 − ρ²) ).                                                        (1.2)

*Where it comes from.* Take K ≤ D cells "row x belongs to the coordinate where it is largest" and the key q_c. The
answer's own coordinate is about a_K, the query's is N(ρ·a_K, 1 − ρ²), and every other key is standard normal. The
tree law (6.8) of §6.19 has the same shape with (z_T√ϑ, √(1 − ϑ)) in place of (ρ·a_K, √(1 − ρ²)). The two agree to
leading order when ϑ is at the level-1 bound ϑ ≤ 2 ln K / D [cited, unchecked: Talagrand's level-1 inequality].

*Against the floor, in the model* [model] (`p01/pair_sim.py`, `pair_sim2.py`: N = 120,000 rows, 6,000 held-out
answers, 12 Lloyd passes, key q·m̂_c). Share of rows at recall 0.9 / 0.95:

| D, K, ρ | k-means cells | floor Sh_fl | law (1.2) | k-means over floor |
|---|---|---|---|---|
| 64, 256, 0.8 | 0.0845 / 0.1282 | 0.0609 / 0.0934 | 0.0871 / 0.1269 | 1.39 / 1.37 |
| 64, 1,024, 0.8 | 0.0450 / 0.0730 | 0.0301 / 0.0491 | 0.0437 / 0.0680 | 1.50 / 1.49 |
| 256, 256, 0.8 | 0.0824 / 0.1300 | 0.0609 / 0.0934 | 0.0871 / 0.1269 | 1.35 / 1.39 |
| 64, 256, 0.9 | 0.0352 / 0.0521 | 0.0214 / 0.0317 | 0.0332 / 0.0468 | 1.64 / 1.64 |
| 16, 256, 0.8 | 0.1045 / 0.1583 | 0.0609 / 0.0934 | 0.0871 / 0.1269 | 1.72 / 1.69 |
| 16, 1,024, 0.8 | 0.0625 / 0.0994 | 0.0301 / 0.0491 | 0.0437 / 0.0680 | 2.08 / 2.02 |

No cell of the simulation is below the floor once the answers are held out of the fit (with the answer among the
fitted rows its own row leaks into its centre, and two configurations dipped below). k-means with the centre score is 1.35 to
1.65 times the floor when ln K is small against D, and about 2 times in 16 dimensions. Law (1.2) is within 10% of
k-means in the first four rows.

*Against the measured law of the read* [computed, against §6.11's table] (`p01/fit_law.py`; rows read to recall
0.95 at k = 10, replay A, K = N/n̄; one ρ per dataset by least squares on the logarithm of the share):

| | ρ | measured share at n̄ = 250 / 1,000 / 4,000 / 16,000 | (1.2) over measured | rms log error |
|---|---|---|---|---|
| glove, N = 1.18M | 0.777 | 4.31% / 8.29% / 14.7% / 23.5% | 1.02 / 0.97 / 0.97 / 1.05 | 0.036 |
| yahoo, N = 0.68M | 0.896 | 1.11% / 2.69% / 6.15% / 14.3% | 0.98 / 0.99 / 1.03 / 1.03 | 0.025 |
| LAION text (OOD), N = 1.0M | 0.851 | 1.80% / 3.90% / 7.84% / 17.5% | 0.99 / 0.99 / 1.04 / 0.96 | 0.030 |
| sift (L2), N = 1.0M | 0.887 | 1.33% / 2.32% / 4.56% / 9.50% | 0.75 / 1.02 / 1.22 / 1.33 | 0.226 |

One parameter fits four cluster sizes, a 64-fold range of K, within 5% on the three cosine datasets. It fails on
sift, where the score is q·x − ‖x‖²/2 on vectors of unequal norm. Three further checks, none of them fitted:

- *The exponent's fall with recall.* With ρ fixed at the value fitted at recall 0.95, the log–log slope u of (1.2)
  over the same range of K is 0.46 / 0.41 / 0.33 (glove), 0.67 / 0.63 / 0.55 (yahoo), 0.58 / 0.54 / 0.46 (LAION text)
  at recall 0.9 / 0.95 / 0.99. §6.11 measured 0.47 / 0.41 / 0.29, 0.69 / 0.62 / 0.47 and 0.62 / 0.54 / 0.40. The
  law has the measured fall from 0.9 to 0.95 and a half to two thirds of the fall to 0.99.
- *The trend with N.* On the N/16 subsamples the fitted ρ is 0.742, 0.865 and 0.821, lower by 0.03 on each. So the
  weak dependence on N at fixed K (§6.11, "the share depends on K") reads as neighbours growing more correlated with
  the query as the corpus densifies. The exponent v is then not a separate law.
- *The clairvoyant order and the answer's footprint* [model, against `00-headroom-audit.md` §2.2]
  (`p01/footprint.py`). Give each query ten answers ρQ + √(1 − ρ²)·Z_j with ρ from the table and K = N/2,000:

  | | cells holding the ten answers | clairvoyant cells to recall 0.9 / 0.95: model, then measured | μ-order over clairvoyant at 0.9 / 0.95: model, then measured |
  |---|---|---|---|
  | glove (ρ 0.777, K 592) | 7.4 to 7.7 | 6.8 to 7.0 / 7.7 to 7.8, then 6.3 / 7.9 | 6.3 / 9.0, then 5.5 / 8.8 |
  | yahoo (ρ 0.896, K 339) | 5.0 to 5.2 | 4.5 to 4.8 / 5.5 to 5.8, then 3.6 / 4.9 | 2.2 / 2.8, then 1.7 / 2.6 |
  | LAION text (ρ 0.851, K 500) | 6.2 to 6.4 | 5.7 to 5.9 / 6.7 to 6.8, then 4.3 / 5.6 | 3.3 / 4.5, then 3.1 / 4.7 |

  (Ranges are D = 32 and 128. "Measured" clairvoyant cells are the audit's rows divided by 2,000.) The model with
  the ρ fitted on one replay predicts the clairvoyant order of another within 10 to 35%, and the size of the gap
  between the (μ, σ) orders and the clairvoyant order within 30% (within 10% at recall 0.95).

**What follows if the pair model is the right description** [model].

1. *The clairvoyant gap is the realisation.* In the model k-means with the centre score is within 1.35 to 1.65 of
   the floor for every static rule, while the clairvoyant order is 2 to 9 times below it, as measured. The audit's
   question "how much of the clairvoyant gap is attainable" (its §2.2) then has the answer: by any order, key or
   cluster summary over this partition, a factor of at most about 1.5; the rest is which cells happen to hold the k
   rows. This agrees with the audit's reading of the tree model and extends it from (μ, σ) keys to every router.
2. *Cell shape is closed in the isotropic case.* No partition into K cells reads less than Sh_fl, and k-means is
   within 1.35 to 1.65 of it. What is left is K, ρ (Direction 2), propensity (Direction 3) and storing a row
   twice, which leaves the class of partitions (Direction 4).
3. *Open items 18 and 19 of chapter 6.* For fixed r < 1 the exponent of the share in K tends to ρ², with a factor
   exp(ρ·z_r·√(2(1 − ρ²)·ln K)) that grows with recall. So there is a floor of this form for a centre-keyed
   partition, in the model, and at fixed K the fitted exponent falls towards 0 only when
   1 − r is of the order of Φ̄(ρ·a_K/√(1 − ρ²)), which is 3·10⁻⁷ at K = 1,000 and ρ = 0.85.
4. *A size rule.* (1.2) gives the rows of the partition term of the cost at any K, to set against K·n for the
   centres. Against the leaves study's times at 0.96M it has the right size and is not a test, since those are
   times and include routing: with ρ = 0.85 to 0.90 the rows relative to 2,000-row clusters are 0.62 to 0.73 at
   1,000 rows, 1.37 to 1.60 at 4,000 and 1.85 to 2.55 at 8,000 [computed, `p01/size_pred.py`], where the study timed
   0.72 to 0.92, 1.07 to 1.45 and 1.26 to 2.46 (leaving out text at recall 0.99 at 1,000 rows, 1.35).

**Conjecture 1.4** (equal cells, and the read analogue of the standard simplex conjecture). [conjecture] In the pair
model, for every K and r, (a) the supremum of Σ_c J_ρ(η_c, ξ_c) at a given share is attained at equal masses, so
Sh_fl is a floor for partitions of unequal cells too; (b) for K ≤ D + 1 the least share over partitions and rules is
attained by the Voronoi cells of K equidistant centres. *Evidence for (a).* To catch most of a cell of mass η the
read region needs about ρ·Φ̄⁻¹(η) spreads, so the cell costs about η^(1+ρ²), which is convex in η. *Context for (b).*
It is the multi-probe form of the standard simplex conjecture (Isaksson and Mossel), which asks for the most
noise-stable partition into K equal parts and is open for K ≥ 3; the perimeter form is proved (Milman and Neeman,
the Gaussian multi-bubble theorem, K ≤ D + 1) [both cited, unchecked: from memory].

**Conjecture 1.5** (the parameter is measurable, and it is the functional that predicts rows read). [conjecture]
For a built partition and a sample of (query, true neighbour) pairs, let key_c(q) be the order's key and

    Z(q, x) = ( key_{c(x)}(q) − mean_c key_c(q) ) / sd_c key_c(q),

with the mean and spread over cells weighted by n_c. Let m_Z and s_Z be the mean and spread of Z over the pairs.
Then (a) rows read at recall r by a fixed cluster count are within 10% of N·Φ̄(m_Z − z_r·s_Z); (b) m_Z = ρ̂·a_K and
s_Z² = 1 − ρ̂² give the same ρ̂ within 0.02, and that ρ̂ is the fitted ρ of the table; (c) between builds that differ
only in the k-means seed, ln(rows read) is an increasing function of the empirical quantile
M_r = the r-quantile over pairs of Σ_c (n_c/N)·1[key_c(q) ≥ key_{c(x)}(q)], and (m_Z, s_Z) explain at least half of
its variance across seeds while the k-means objective explains less than a fifth.

*On (c).* This is my answer to the leaves study's open question, "what makes a good seed". The theory says the
functional is not the k-means objective tr W_P, cluster-size balance or centre spread. It is the separation between
the key of an answer's cell and the keys of all cells, Proposition 1.1's Neyman–Pearson function evaluated for the
built key. M_r is that function estimated on a sample, and (m_Z, s_Z) is its two-number summary. A cheaper proxy
that needs no neighbours is the share of score variance the cells explain in the queries' metric,
tr(B_P Σ_qq)/tr(T Σ_qq) (P1.7), which two builds of equal tr W_P need not share. The sensitivity is large: by (1.2),
d ln Sh/dρ is −11 to −19 for K from 480 to 4,823 and ρ from 0.85 to 0.90, so the study's 2 to 9% spread of rows
between seeds is a spread of ρ̂ of 0.001 to 0.008 [computed, `p01/size_pred.py`]. Two partitions of equal k-means
objective can differ by that. One figure on record bears on the proxy: on the 200k sample the seed spread of the
explained share is 0.0015 (text prompts) and 0.0019 (items) (`program/partition/experiment/RESULTS.md`, S4a)
[measured], which by this sensitivity is 1 to 2% of rows [computed, taking ρ² proportional to the explained share].
That is the low end of the study's 2 to 9%, so the explained share may not carry all of the spread, and M_r is the
fuller functional.

*Why new.* §1.6.

### 1.3 Mechanism

The direction reads no fewer rows by itself. It says where a reduction can and cannot come from, for approximate
k-NN and the approximate threshold query, for in-distribution and OOD queries alike.

- It bounds what the order, the key and any richer cluster summary can still give over a fixed partition: about 1.5
  in the model, against a clairvoyant gap of 1.7 to 8.8 (`00-headroom-audit.md` §2.1).
- It names the three levers (K, ρ, propensity) and prices each: at K = 1,000 and recall 0.95, (1.2) gives shares of
  3.9%, 2.6% and 2.0% at ρ = 0.85, 0.88 and 0.90, so 0.03 of ρ is a factor 1.5.
- It gives a build a number to choose a seed by. The study's spread between seeds is 2 to 9% of rows and up to ±10 to
  15% of time at 9.65M; picking the best of a few seeds by M_r takes a share of that at build cost only.
- For the exact modes it says nothing new: as r → 1 the share tends to 1, as Theorem 4.3.4 requires.

### 1.4 What the index would store or compute

Nothing per cluster or per row, and nothing at query time. At build, optionally: M_r, m_Z and s_Z on about 1,000
held-out rows used as queries with their exact neighbours (or the training prompts for OOD), K·n multiply-adds a
pair, a few seconds at 1M. A build that tries s seeds pays s times the k-means.

### 1.5 The prize

- *As knowledge* (tied to `00-headroom-audit.md` §2.2 and chapter 6, Open, items 2, 3, 18, 19): it would settle that
  the clairvoyant gap of 1.7 to 8.8 times is not attainable by ordering work, and stop further work on orders and
  cluster summaries for whole-cluster reads once the measured headroom over the floor is under about 1.5.
- *As rows*: seed selection, a share of the 2 to 9% spread (leaves study, §3). The size is a guess until
  Conjecture 1.5 (c) is tested; with three seeds the expected gain of the best over the mean is about 0.85 of one
  standard deviation, so 2 to 8% of rows.
- *As a rule*: a cluster-size law with one fitted number per corpus and query kind, which the present power law is
  not (the study reports that the power law under-predicts rows by 1.6 to 1.9 times when carried from 4,000-row to
  8,000-row clusters; I have not tested (1.2) on that case).

### 1.6 Prior art, and the ruled-out chapter

- **The exponent is published.** Andoni, Laarhoven, Razenshteyn and Waingarten (SODA 2017, arXiv:1608.03580) define
  the list-of-points model (lists L_i = P ∩ A_i, a query scans the lists of an index set I(q)) and prove, for random
  Hamming instances in dimension ω(log N), c·√ρ_q + (c − 1)·√ρ_u ≥ √(2c − 1); at near-linear space the query exponent
  for the spherical random instance is 1 − (cosine of the near point)², which is K^(1 − ρ²) lists for a K-cell
  partition [cited: definition, statement and formulas read through a fetch of the arXiv HTML; the proof not read].
  Chapter 4, §4.2 cites the same paper for the exact path. Chapter 6 does not connect it to §6.11.
- **Borell's inequality** and its two-set and two-function forms are classical [cited, unchecked].
- **The notes.** The tree law (6.8) and the leaf floors (Theorems 6.20.2, 6.20.3) are floors in model T for a
  hierarchy whose centres explain a given share ϑ. Theorem 1.3 differs in three ways: it is over all partitions and
  routers, not given ϑ; it is exact at finite K and recall; and it is parametrised by ρ, which the fit shows to be
  the stable quantity across K. `00-headroom-audit.md` §2.2 already reads the tree model as "no further gain from
  centre values and spreads"; this extends that to every summary.
- **Proposal 02** tests the information-bottleneck exponent K^(−ρ²) and its converse in the same planted model. What
  this file adds, as far as I can tell from its scripts: the sharp finite form through Borell, the split (1.1) with
  the propensity term, the fit to §6.11, the footprint check and the reading of the clairvoyant gap.
- **New, as far as three searches show**: a floor for inverted-file partitions through Gaussian noise stability; a
  closed form for rows read against K and recall with one parameter; the prediction of the clairvoyant footprint.
  The search for "noise stability", "Borell" or "information bottleneck" with inverted files returned only empirical
  work on the boundary problem (LIRA, arXiv:2503.23409, among others).
- Nothing in chapter 8 is re-proposed.

### 1.7 Cheapest falsification

All three use counts, not times. Counts are identical within a build (leaves study, §3), so only the sampling of
queries and, where builds are compared, the seed add noise.

1. **Z on existing dumps** (half a day; replay A recorded every cluster's μ_c and σ_c, and the replays record N_c).
   Compute m_Z and s_Z for glove, yahoo and LAION text at each n̄. *Bars*: predicted rows within 15% of measured at
   recall 0.9 and 0.95 on the 1,000-query sets with nothing fitted; the two estimates of ρ̂ within 0.03 of each
   other. If the keys' law over cells is far from normal, or the two estimates differ by more than 0.05, the pair
   model is not the description and (1.2) is a curve fit.
2. **One ρ across six cluster sizes** (an hour, on the leaves study's counts at 0.96M, 1,000 queries, 3 seeds).
   *Bar*: one ρ per query kind fits rows touched at 1,000 to 8,000 rows a cluster within 10% at recall 0.9 and 0.95.
   The between-seed spread there is the yardstick, and the 8,000-row case is the one the power law missed.
3. **Seeds** (a day of builds at 0.48M: 10 seeds, 1,000 queries of each kind). *Bar*: Conjecture 1.5 (c) as stated,
   with a rank correlation of at least 0.7 between M_r on held-out pairs and rows read. Ten seeds are needed because
   three give no usable correlation.

### 1.8 Other metrics

The pair model and Theorem 1.3 do not mention the score: they need a partition and a pair law, so they hold for L2
with nearest-centre cells and for inner products. What changes is the propensity term of (1.1): with rows of unequal
norm it is not zero for inner products, and sift's misfit (norms enter its score) is the place to look. Borell's
inequality has a spherical relative for caps (the Baernstein–Taylor rearrangement inequality) [cited, unchecked],
so a statement on the sphere without the Gaussian model is plausible and unproved.

### 1.9 Risks

- Real answers are not planted: they are the top scores, and the fit of (1.2) is one curve of two shape parameters
  tied together, on four points a dataset. Checks 1 and 2 are what separates a law from a fit.
- The footprint check used the audit's inferred "clusters' worth", and over-predicts by 25 to 35% on two datasets.
- ρ̂ may not be definable stably when keys are far from normal across cells (OOD with a strong common component;
  Theorem 6.6.1's shift is removed by the standardisation, other effects are not).
- The floor compares static rules; the adaptive case is a sketch.

---

## 2. Direction 2: the partition as a variational problem

### 2.1 The idea

k-means minimises residual energy. Proposition 1.1 says what the read minimises: the false-alarm mass of a test on
the cell label. Written as a problem in two unknowns, the cells in row space and the read regions in query space, it
has alternating optimality conditions like Lloyd's, in which a row goes to the cell whose read region holds the most
of the queries it answers, net of a price on the region's size. In a Gaussian model the conditions reduce to k-means
in a metric that weights each direction by how well a query predicts its answer there, and to a rule for the cell
masses. Plain k-means is the case in which every direction predicts equally.

### 2.2 The mathematical target

**Problem V.** Given the law of (query, answer) pairs and of the rows, a number of cells K and a price λ > 0,

    maximise over partitions {A_c} and read regions {R_c}:   L = Pr[Q ∈ R_{c(X)}] − λ·Σ_c P^rows(A_c)·P_Q(R_c).

The first term is recall and the second the share of rows read, so by the argument of Theorem 6.2.4 a maximiser at
price λ has the largest recall at its share.

**Proposition 2.1** (the two conditions). [proved, unrefereed] Write 𝒬_x for the law of the queries that x answers,
and a(x) = dP^ans/dP^rows for the row's propensity. At a maximiser of L,

1. given the cells, R_c = {q : P_{C|q}(c)/P_C^rows(c) > λ} (Proposition 1.1's density rule);
2. given the regions, almost every row x lies in a cell that maximises a(x)·𝒬_x(R_c) − λ·P_Q(R_c).

Each step does not decrease L, so alternating them converges in value.

*Proof.* L is a sum over cells of ∫_{A_c} [a(x)·𝒬_x(R_c) − λ·P_Q(R_c)] dP^rows(x). For fixed regions the integrand is
maximised pointwise in c, which is (2). For fixed cells, L = ∫ Σ_c 1[q ∈ R_c]·(P(X ∈ A_c, q) − λ·P^rows(A_c)·p_Q(q)) dq,
maximised by taking q into R_c exactly when the bracket is positive, which is (1). ∎

Condition 2 is the assignment step of a clustering whose "distance" from a row to a cell is how badly the cell's
read region covers the queries that retrieve the row. The read regions are the dual objects of the cells: a cell's
representative in query space need not be its mean in row space.

**Sketch 2.2** (the Gaussian case: k-means in a signal-to-noise metric). [sketch: gap named] Let (Q, X) be jointly
Gaussian with canonical correlations ρ_i along canonical directions of X with variances v_i. As λ → 0 with cells
small against the answers' spread, condition 2 becomes "nearest centre" in the distortion
KL(𝒬_x ‖ 𝒬_x′) = ½ Σ_i (ρ_i²/(1 − ρ_i²))·(x_i − x′_i)²/v_i, so the fixed points are those of k-means after scaling
canonical direction i by √(ρ_i²/(1 − ρ_i²))/√v_i. *The gap*: the passage from condition 2 to a nearest-centre rule is
argued for read regions that are half-space-like (the regime of Theorem 1.3), not proved; for a hard partition this
is the deterministic information bottleneck, whose Gaussian form I have not found stated.

*Two special cases.* (i) Equal ρ_i and v_i: plain k-means, and by Theorem 1.3 nothing is to be gained. (ii) Answers
defined by the score, q·x ≥ τ, with Gaussian rows of covariance T and queries of second moment Σ_qq, and small
ρ_i: the queries that retrieve x are tilted along Σ_qq·x, the distortion is (τ/υ²)²·‖x − x′‖²_{Σ_qq} to leading order,
and the rule is **k-means on the rows mapped by Σ_qq^½**. That is partition claim P1.7's identity
(tr(W_P Σ_qq) is the unexplained score variance), which the track stated for the explained variance and did not
run. The sketch derives it from the read itself, and corrects it where ρ_i is not small (the weight is ρ_i²/(1 − ρ_i²),
not ρ_i²) and where rows differ in propensity (the factor τ/υ², Direction 3).

**Conjecture 2.3** (the read at the optimum). [conjecture] For a jointly Gaussian pair, as ln K → ∞ with D of the
order of ln K, the least share over K-cell partitions at fixed recall is exp(−I_IB(ln K)·(1 + o(1))). The converse
half is (1.1). I_IB for Gaussian pairs is known in closed form (Chechik, Globerson, Tishby and Weiss 2005
[cited, unchecked]): directions enter in decreasing ρ_i, each above its own critical rate.

**Conjecture 2.4** (the allocation of cell masses). [conjecture] Suppose the corpus splits into regions j of mass
w_j in which the pair correlation is ρ_j, and a cell of mass η in region j costs about η^(1+ρ_j²) (the heuristic of
Conjecture 1.4). Then the read-optimal partition equalises the marginal cost (1 + ρ_j²)·η_j^(ρ_j²) across regions:
cells are larger where neighbours are tight (ρ_j high) and smaller where they are loose. It is neither equal masses
nor the point density of a least-distortion quantiser. *Evidence that allocation matters*: balanced k-means read 53%
more rows in the approximate order for in-distribution queries on the 200k sample (chapter 8, §8.4, alternative D)
[measured].

*Why new.* P1.7 has case (ii) as an identity. The variational problem in cells and read regions, its two
conditions, the weight ρ_i²/(1 − ρ_i²), the allocation law, and a prediction of the gain from spectra the fit already
holds (§2.5) are, as far as I found, not in the notes or in `library/partition.md`.

### 2.3 Mechanism

Fewer clusters at equal recall for approximate k-NN and the approximate threshold query, by raising the routing term
of (1.1). The gain is zero when queries weight directions as k-means already does, so I expect little for
in-distribution queries and the most for OOD queries, whose second moment is concentrated (λ_max(Σ_Q) is 18% of the
trace for the text prompts, chapter 1, §1.8) and not aligned with the rows' variance. For the exact modes it is a
cost: cells cease to be caps about their centre in the ambient metric, so keys fall and extents widen
(`program/partition/CLAIMS.md` P4.8, the costs of its row 1).

### 2.4 What the index would store or compute

- Build: Σ_qq from the training queries the fit already uses for Σ_Q, one n × n symmetric square root, k-means on
  mapped rows. No more passes than now.
- Stored: nothing per row. If the routing vector of a cell differs from its coding centre, a second centre per
  cluster, n bytes at 8 bits (0.4 B a row at 2,000 rows a cluster and n = 768).
- Query: the key is still one dot product per cluster, so nothing is added per cluster, which matters at K ≈ N/2,000
  where routing is already 14 to 34% of a query (leaves study, §1). If the query is mapped once, that is n² multiply-
  adds, 10% of a centre scan at K = 4,823 and n = 512, or 2·64·n with a rank-64 map.

### 2.5 The prize

- *Computable before any build* [model]. Idealise a K-cell partition as reverse water-filling at rate ln K and put
  the explained share into the tree law. For synthetic spectra (`p01/rd_metric.py`, n = 768, K = 1,000, recall 0.95):
  in-distribution queries (Σ_qq = T, eigenvalues i^(−½) to i^(−1.5)) gain 0.02 to 0.03 of explained share, 1.15 to
  1.7 times fewer rows; isotropic queries gain nothing; two OOD-like cases, with the queries' variance on directions
  11 to 60 or in reversed order on the first 100, gain 0.11 to 0.18 of explained share, 2.2 to 3.0 times fewer rows.
  These numbers show the scale of what is at stake and nothing about real spectra.
- *Toy* [model] (`p01/ib_sim.py`, D = 64, N = 120,000, K = 256 and 1,024). With 16 directions at ρ_i = 0.95 and 48
  at 0.30, ambient k-means reads 38 to 46% of the rows at recall 0.9 and k-means in the metric of Sketch 2.2 reads
  0.8 to 2.3%; with ρ_i falling geometrically from 0.97 to 0.20, 36 to 41% against 8 to 9% with the centre score as
  key and 2.5 to 4.4% with a key that also weights the directions; with equal ρ_i the two agree within 4%. The toy is built to show the effect. Proposal 02's `sim1_ib.py` has the same finding.
- *The precondition is measured.* On the 200k BioCLIP-2 sample at K = 200 the cells explain 0.58 of the score
  variance for held-out text prompts and 0.87 for items (`program/partition/experiment/RESULTS.md`, S4a) [measured;
  found through `03-embedding-structure.md`, D2]. The built partition serves the OOD family markedly less well.
- *On real data* the measured chain is: a doubling of K raises the explained share by about 0.03 (P2.4) and cuts
  rows by a factor 2^u = 1.3 to 1.5 (§6.11). So each 0.03 of explained share in the queries' metric gained at fixed
  K is worth about one doubling of K without its routing cost. My guess is under 0.02 for in-distribution queries
  and 0.03 to 0.10 for OOD queries, that is 1.3 to 2.5 times fewer rows for OOD. It is a guess.

### 2.6 Prior art, and the ruled-out chapter

- **`03-embedding-structure.md`, D2** proposes the same build change, from the tree model's floor, with a rule for
  mixing query families. What this section adds: Problem V and its two conditions, which do not go through a
  variance; the weight ρ_i²/(1 − ρ_i²); the allocation of cell masses; and, from Direction 1, that in the isotropic
  case nothing is to be had.
- **§8.4 did not run this.** It tested coding schemes B and C16 and balanced k-means on the 200k sample. "k-means in
  the queries' metric" is row 6 of P4.8, size "unknown", not run. §8.4's list of what would reopen the question
  names a partition for the approximate order alone. What differs here: a derivation from the read, a prediction of
  the size from two matrices, and bars set against the seed noise the leaves study has since measured.
- The history is a caution: on that sample no partition scheme gained more than twice the seed spread on a coding
  score.
- ScaNN's anisotropic loss weights the residual by the score and assumes isotropic queries in closed form
  (`library/partition.md` §3.2, which also lists "an anisotropic loss with a non-isotropic Σ_Q" as not done).
  Query-aware and learned partitions exist as empirical systems (LIRA; "Cluster with Auctions", arXiv:2607.13728,
  which claims up to 4.7 times at equal recall when queries and data differ in law) [cited, as read by the
  librarian]. Clustering by Kullback–Leibler distortion is Bregman clustering (Banerjee and others 2005) and
  information-theoretic co-clustering (Dhillon and others 2003) [cited, unchecked: from memory].
- Neighbour-graph partitions (P4.2) maximise the share of neighbour pairs kept together, which is the noise
  stability of the partition at the neighbours' scale. By Conjecture 1.4 (b) Voronoi cells are extremal for that in
  the isotropic model, so their published gains must come from anisotropy or from cells that one centre cannot
  route, which is what Gottesbüren and others found.

### 2.7 Cheapest falsification

1. **A computation** (half a day; needs T, Σ_qq and training pairs, no build). Compute the explained share
   tr(B_P Σ_qq)/tr(T Σ_qq) of the built partition and of the reverse water-filling optimum in the Σ_qq metric at the
   same K, and the canonical correlations of (query, true neighbour) pairs. *Bar*: the optimum exceeds the built
   partition's share by at least 0.03 for the OOD query set. Below 0.015 for both query kinds the direction is dead
   at this K.
2. **A replay** (a day; a 0.48M slice, K = N/2,000, counts only). k-means on Σ_qq^½-mapped rows against the built
   rule, each run to a fixed point (P1.6's baseline), 3 seeds an arm, 1,000 queries of each kind, the order
   μ_c + 3σ_c with exact σ_c. *Bars*: at least 1.25 times fewer rows at recall 0.9 and 0.95 for OOD queries (the
   seeds' spread is 2 to 9%, so three seeds an arm resolve about 10%); no more than 1.05 times the rows for
   in-distribution queries; and the partition track's scores S2+3 and S1b (rows left by the cut and the range; bytes
   at a width) worse by no more than 3% and twice the seed spread.
3. **Conjecture 2.4** rides on the same builds: regress ln n_c of the better seeds on a local ρ̂ per cluster.

### 2.8 Other metrics

Problem V and Proposition 2.1 use no property of the score. For L2 the tilt of the retrieving queries is along
Σ_qq(x − m) and the same map applies. For inner products on non-unit rows the propensity factor is not constant and
the norm enters the assignment, as in norm-ranged partitions for maximum inner product (Yan and others 2018
[cited, unchecked: from memory]).

### 2.9 Risks

- One partition serves the exact path, the coding and the order. A partition better for the order may cost the
  other two more than it saves; the leaves study shows the exact modes already pay up to 10% for small clusters.
- It needs a query law at build. An index built for one law and queried with another could read more than k-means.
- Gaussian idealisations at about half a bit a dimension; the prize is a guess until computation 1.
- The partition track's result that small objective differences do not reach built bytes.

---

## 3. Direction 3: propensity shells

`06-moments-tails.md`, Direction 1, and `03-embedding-structure.md`, D1, propose the same mechanism: a row's score
has a scale that belongs to the row, so a cluster's tail is populated by its rows of large scale. I keep this
section short and state only what the partition view adds.

### 3.1 The idea

The second term of (1.1) is free information: it needs no knowledge of the query's direction. Within a cluster, the
rows most likely to be among the answers of some query are those whose residual is long in the directions queries
use. If rows are sorted by that length, the likely answers of a far cluster are a contiguous end of it, and the
cluster can be read in part. A cell split by radius gains from a single stored scalar per row what a cell split by
direction gains only slowly, because by Theorem 1.3 direction is expensive (a label of ln K nats knows at most
ρ²·ln K about a query) while radius is not bounded by it.

### 3.2 The mathematical target

**Proposition 3.1** (the query-metric scale is the sufficient statistic). [proved, unrefereed, under the stated
model] Let the offset Δ be normal with second moment Σ_Q and independent of the gap g = t − q·m − α·m·r. Then for a
row with residual r, Pr_Δ[s(x) ≥ t | r, g] = Φ̄(g/υ(x)), with υ(x) = √(rᵀΣ_Q r). No assumption is made on the rows.
Consequently, among rules that choose rows of a cluster from row-side data and g alone, the Neyman–Pearson set at
every price is {x : υ(x) ≥ g/ψ} for a multiplier ψ. With g taken at the cluster's mean, as the order does, it is a
suffix of the cluster sorted by υ.

*Proof.* s(x) − (q·m + α·m·r) = Δ·r (chapter 0, §0.3), and Δ·r is normal with variance rᵀΣ_Q r given r. The
likelihood ratio of "answer" against "row" is increasing in Φ̄(g/υ), which increases with υ for g > 0. ∎

So the right scalar is neither the ambient residual length (the key's √(1 − â²)), which weights all n directions
alike, nor the dual norm ‖r‖_{M⁻¹} of Proposition 1.7.5, whose metric is the geometric mean of Σ_Q and Σ_R⁻¹. In
coordinates that diagonalise the dual pair, υ(x)² = Σ_i √γ_i·(r″_i)², a weighted energy of the leading coded
coordinates [sketch: gap named: read off the defining property of the dual basis, not checked against §1.3's
conventions]. For normal rows its logarithm has spread about (2n_γ)^(−½) with n_γ = (Σγ_i)²/Σγ_i², and n_γ ≤ n_eff by
Hölder's inequality, so the spread is at least the 0.08 measured for the dual norm (`program/partition/CLAIMS.md`
P1.6, item 3) [model: normal rows].

**Target 3.2** (the gain of shells). [model, to be made a theorem under the scale-mixture law] Split every cluster
into J shells of equal mass by υ and treat (cluster, shell) as the unit, with key μ_c + ψ·σ_c(q)·υ̂_j/ῡ_c (υ̂_j and ῡ_c
the root mean squares of υ over the shell and the cluster; averaged over queries of second moment Σ_Q the shell's
spread is exactly υ̂_j, an identity). Find the factor by which the rows at recall r fall, as a function of the
spread s of ln υ, J and ϑ. Computed in the one-level tree model with a log-normal scale (`p01/shell_toy.py`,
ϑ = 0.45, k/N = 10⁻⁵, recall 0.9 and 0.95 agree within 3%):

| s | 0 | 0.05 | 0.08 | 0.12 | 0.17 |
|---|---|---|---|---|---|
| clusters over 2 shells | 1.00 | 1.13 | 1.33 | 1.63 | 1.9 |
| clusters over 8 shells | 1.00 | 1.22 | 1.62 | 2.6 | 4.5 |
| clusters over single rows | 1.00 | 1.24 | 1.7 | 3.1 | 7.3 |

(At s = 0 the toy's share at recall 0.9 is 0.0207, which is chapter 6's B_leaf(0.9) at ϑ = 0.45: a check.)

### 3.3 Mechanism

Approximate k-NN and threshold queries, both query kinds: a marginal cluster is read as its outer shells only, and a
cluster just beyond the stop still gives up its outermost shell. The first-level read of every row of a read
cluster, the largest remaining term (`00-headroom-audit.md` §1.2), falls in proportion. Exact modes: the υ-sort
decides a prefix soundly by Proposition 1.7.5's argument with the pair (‖Δ‖_{Σ_Q⁻¹}, ‖r‖_{Σ_Q}), a valid if wider
pairing; the norm sort was at least as good as the support table in exact coordinates (chapter 1, §1.7, Measured)
and needs no anchors, which matters above 4,096 clusters, where anchors cost threshold queries 11 to 20% (leaves
study, §1).

### 3.4 What the index would store or compute

υ per row at build from coordinates the encoder already has (O(n) a row). Rows sorted by υ in place of the key (no
bytes), or the key kept and J − 1 shell boundaries and J scale factors a cluster stored (32 B a cluster at J = 8).
At query time J scalar multiplications per priced cluster and no further dot product, so routing at K ≈ N/2,000 is
unchanged to first order.

### 3.5 The prize

1.2 to 1.7 times fewer rows of the read clusters if s is 0.05 to 0.08, more if it is larger [model]. A caution from
the toy itself: with s from 0.12 to 0.17 its whole-cluster share at ϑ = 0.45 and recall 0.95 is 11 to 22%, against LAION text's
measured 3.9% at K = 1,000, so
either s is small or the threshold sits higher than a normal law puts it. `06-moments-tails.md` §1.5 fits pooled
tails with a scale spread of 0.20 to 0.25 and notes that this need not be a per-row scale. The decisive number, the
spread of ln υ within a cluster, is not on record.

### 3.6 Prior art, and the ruled-out chapter

- "The key at a statistical width" (§6.27, Model 6.12.2) used the key as a location with one spread for every row.
  This uses a different scalar as the row's scale. `06-moments-tails.md` §1.6 makes the same distinction for the key.
- Sub-clusters by direction were shelved for layout (§6.23): contiguity by sub-cluster breaks the key sort. Shells
  are contiguous under one sort, which the exact path can use.
- Hubness, that a few rows are neighbours of many queries, is documented for cross-modal retrieval and treated by
  rescaling scores; a search for its use in inverted-file partitions found nothing. Norm-ranged partitions for
  maximum inner product are the analogue for rows of unequal norm [cited, unchecked].
- What this adds to `06-moments-tails.md`: the norm (Proposition 3.1), the propensity term of (1.1) as the bound on
  what any such scalar can give, and the reading of shells as cells.

### 3.7 Cheapest falsification

One build, paired, so the seed does not enter. (a) Compute s per cluster on the 200k sample; *bar* s ≥ 0.06 (median).
(b) The share of true neighbours outside the query's first cluster that lie in the top quarter of their cluster by
υ; *bar* at least 0.5 (0.25 is no information). (c) A replay with 8 shells against whole clusters on 1,000 queries;
*bar* 1.2 times fewer rows at recall 0.9 and 0.95, which paired counts on 1,000 queries resolve. (d) The term itself:
KL(P^ans ‖ P^rows) over (cluster, shell) labels less the same over cluster labels, at least 0.25 nats.

### 3.8 Other metrics

For L2 and for inner products on non-unit rows the uncertain part is again Δ·r with the fitting offset, and υ is
defined the same way. For inner products the row's own norm adds to it.

### 3.9 Risks

The levels already use far more of each row than υ, so only the first read is saved. The sort key can serve one
scalar. If the heavy tail is a property of (row, query) pairs and not of rows, s is the dual norm's 0.08 or less and
the gain is at the low end.

---

## 4. Direction 4: a redundancy law for second assignments

### 4.1 The idea, and what was ruled out

Storing a row in two cells gives a query two chances to find it. Chapter 6, §6.27 retired the option: a SOAR second
assignment read 12 to 15% fewer items and was no faster, and it breaks the exact layout. I do not re-propose it at
today's sizes. What is missing is a law for when it pays, since the published gains run from 1.14 times at 2,000
cells to 3.4 and 4.3 times at 7.2M cells (`library/partition.md` §3.2), and the index's cell count is about to rise.

### 4.2 The mathematical target

**Target 4.1.** [conjecture] In the pair model with each row stored in its s best cells, the share of stored copies
read at recall r is, to leading order,

    Sh_s = s·Φ̄( ρ·a_K − z_{r,s}·√(1 − ρ²) − g_s ),      z_{r,s} = Φ⁻¹(1 − (1 − r)^(1/s)),

where g_s ≥ 0 is the loss from the s-th cell being farther and from the correlation of the s keys' errors. Redundancy
pays when exp(b·(z_r − z_{r,s})·√(1 − ρ²)) > s·exp(b·g_s), with b = ρ·a_K − z_r·√(1 − ρ²): the gain grows with a_K,
that is with K, and with recall. The best second cell is the one whose key error is most negatively correlated with
the first, subject to its distance; SOAR's orthogonal residual is the uncorrelated case. The published theorem of
this kind is asymptotic: the list-of-points trade-off between ρ_q and ρ_u (§1.6), in which a constant number of
copies does not change the exponent.

*Toy* [model] (`p01/pair_sim2.py`, `pair_sim3.py`; D = 64, ρ = 0.8, held-out answers; copies read with a second
assignment over rows read without, same K, at recall 0.9 / 0.95 / 0.99):

| K | second-nearest centre | SOAR's rule (λ = 1) |
|---|---|---|
| 256 | 0.94 / 0.92 / 0.95 | 0.94 / 0.92 / 0.85 |
| 1,024 | 0.78 / 0.78 / 0.89 | 0.76 / 0.75 / 0.89 |
| 4,096 | 0.79 / 0.75 / 0.70 | 0.73 / 0.72 / 0.62 |

So 6 to 28% fewer copies at recall 0.9 to 0.95 for K up to 4,096. That brackets the index's measured 12 to 15% and
SOAR's 1.14 times on GloVe. The residuals of the two cells have a mean cosine of 0.8 to 0.96 in this model, and
SOAR's rule lowers it by at most 0.03, because most of a residual is the part no centre explains. At recall
0.99 and K = 4,096 the copies read fall below the single-assignment floor of Theorem 1.3 (0.0611 against 0.0627), as
they may: a second copy leaves the class of partitions.

### 4.3 to 4.9 in brief

- *Mechanism.* Approximate k-NN at high recall and large K only.
- *Store.* A reference of 4 B a row, or a second copy of the first-level code (16 to 18.5 B a row); the cells double.
- *Prize.* At K of 500 to 5,000: 1.1 to 1.4 times in copies read, which the scattered reads consumed when measured.
  At K of 10⁵ to 10⁶ (2,000-row cells at 0.2 to 2 billion rows) the leading-order form with g_s = 0 and ρ = 0.85
  gives 2.3 to 2.8 times at recall 0.95 [computed], and the toy suggests that is optimistic by about a fifth. A guess.
- *Prior art.* SOAR's Theorem 3.1 and Lemma 3.2 are about a loss, not about rows read; SPANN's closure is a rule.
- *Falsification.* Extend the toy to K = 65,536 (an hour). *Bar*: the form of Target 4.1 with one fitted g_s
  predicts the three published SOAR ratios and the toy's table within 25%. If it cannot give 3 times at 7.2M cells
  with ρ below 0.95, the law is wrong.
- *Other metrics.* None specific.
- *Risks.* Layout, as before. The verdict of §6.27 stands at today's K whatever the law says.

---

## 5. Starting points examined and closed

- **Exclusion rules beyond the triangle inequality.** `07-other-metrics.md` §4.1 sets out the four-point, n-simplex,
  Hilbert and Ptolemaic bounds in the notes' language; I agree with it. In short: the annulus bound (Lemma 1.7.2 (i))
  is the four-point bound for the pivots 0 and m̂, and a deterministic level is the n-simplex bound with weights. The
  one question of the brief it leaves is the best rule from centres alone. The sharp rule is the value of a convex
  programme, sup{q·x : ‖x‖ ≤ 1, x·(m_c − m_j) ≥ (‖m_c‖² − ‖m_j‖²)/2 for all j} =
  min over λ ≥ 0 of ‖q + Σ_j λ_j(m_c − m_j)‖ − Σ_j λ_j(‖m_c‖² − ‖m_j‖²)/2 [proved, unrefereed: Lagrange duality for a
  linear objective on a ball cut by half-spaces, Slater's condition holding when the cell has interior], and Hilbert
  exclusion is the choice of a single λ_j. It is useless in high dimension:

  **Lemma 5.1** (centres alone exclude almost nothing). [proved, unrefereed] For unit q and unit centre directions
  with cells {x : x·m̂_c ≥ x·m̂_j for all j}, let λ* = max(0, max_j (q·m̂_j − q·m̂_c)/(1 − m̂_j·m̂_c)). Then cell c holds
  a unit vector x with q·x = (1 + λ*·q·m̂_c)/√(1 + 2λ*·q·m̂_c + λ*²).

  *Proof.* x = (q + λ*m̂_c)/‖q + λ*m̂_c‖ has x·m̂_c − x·m̂_j proportional to (q·m̂_c − q·m̂_j) + λ*(1 − m̂_c·m̂_j) ≥ 0. ∎

  For an OOD query with centre scores within 0.1 of each other and centres with pairwise cosine at most 0.8, λ* ≤ 0.5
  and every cell holds a point of cosine at least 0.92 to the query at q·m̂_c = 0.3, against thresholds near 0.35
  [computed, on these assumed figures]. For random centres the same construction gives 1 − O(ln K / n). So what
  excludes a cluster is its stored extent, never its Voronoi cell.
- **Richer convex summaries for sound exclusion** (ellipsoids, zonotopes, polytopes with more anchors). The support
  table with every centre as an anchor is already an outer polytope, used through one facet. Using all facets is
  the dual bound min over λ of Σ_j max(λ_j·lo_cj, λ_j·hi_cj) + R·‖q − Σ_j λ_j p̂_j‖ [proved, unrefereed: the support
  function of an intersection]. It cannot help the OOD case: to bring the remainder under the 0.06 a k-NN threshold
  needs (three within-cluster spreads; chapter 1, §1.8, Measured) the query must be nearly in the span of the
  anchors used, and then the sum of extents is large. Proposition 1.8.3, Proposition 4.2.2 and Remark 1.8.4 already
  say this in general, and §6.27 records the measured form ("the remainder term prunes nothing"). Closed.
- **A cluster summary of B bits for the approximate order.** By Theorem 1.3 and its remark (i), in the pair model no
  summary of any size lowers the read of whole clusters below the floor, and the built key is within about 1.5 of
  it. What a richer summary can still do is change the unit that is read (sub-clusters, shells), which is K or
  Direction 3 under another name. The right object for a count above a threshold is the cluster's family of
  halfspace-depth regions (the convex floating bodies, whose support function in direction q is a quantile of q·x
  [cited, unchecked]); M3 is the statement that they are homothetic, and `06-moments-tails.md` treats the tail.
- **Balanced cells.** Conjecture 1.4 (a) favours equal masses only when ρ is the same everywhere, and §8.4 measured
  that balancing costs the order 53% in rows. Conjecture 2.4 is the replacement.

## 6. Ranking, and what I would do first

1. **Direction 1.** It is the firmest mathematics here (a proved floor, an identity, a split), it fits three
   measured tables with one number and predicts a fourth measurement it was not fitted to, and it costs nothing to
   test on dumps that exist. Its direct saving is small (seed choice); its value is that it tells the owner which of
   the other proposals of this phase can pay.
2. **Direction 2.** The only one that could move the OOD case by a large factor, and its size is a computation on
   two matrices. It carries the most risk for the exact path. `03-embedding-structure.md`, D2, proposes the same
   build change; the two should be merged, with Problem V as the statement of what is being minimised.
3. **Direction 3.** A modest, cheap gain with a bonus for the exact modes at large K; one number decides it.
   `06-moments-tails.md` and `03-embedding-structure.md` argue it in more depth, and three independent arrivals at
   it are a reason to run its one-day test early.
4. **Direction 4.** A law that mostly confirms a ruling-out, and says at what scale to look again.

**First.** Falsification tests 1 and 2 of §1.7 (m_Z and s_Z on the replay dumps; one ρ across the leaves study's six
cluster sizes), which need no build. In the same pass, computation 1 of §2.7 and number (a) of §3.7. If the Z test
passes, I would then write out Theorem 1.3 for adaptive rules and attempt Conjecture 1.4 (a), because together they
would turn the audit's "not known" for the clairvoyant gap into a theorem. The seed test (§1.7, test 3) goes to the
leaves study, which has the builds.

## 7. Outside the lens

- **The stop's dial as a recall.** If Conjecture 1.5 holds, Z of a query's answers is normal with a spread s_Z that
  the pooled statistics could estimate, and recall r corresponds to keys down to m_Z − z_r·s_Z. That would give ψ a
  meaning in recall. §8.3 found that tail-fitted stops fail, and this is a different quantity (the law of the
  answer's cell key over cells, not the tail of scores within a cluster), so it is not covered by that verdict; I
  have not tested it.
- **Seed variance as an instrument.** Counts differ 2 to 9% between seeds and are exact within a build. Ten seeds at
  0.48M are a cheap natural experiment for any proposed functional, of this proposal or another.
- **sift.** The one dataset law (1.2) does not fit is the one whose rows have unequal norms. It may be the cleanest
  place to measure the propensity term.
- **The leaves study's "model under-predicts 1.6 to 1.9 times at 8,000 rows"** is against a power law in n̄. (1.2)
  is not a power law: its local exponent rises with K. I did not have the counts to check which way the error goes.

## 8. Checks run

All numpy, in `/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad/p01/` (a session
scratch directory; the scripts are short and would need copying under `program/less-work/` to be kept).

| Script | What | Result |
|---|---|---|
| `fit_law.py`, `fit_exact.py`, `fit_law2.py` | (1.2) and the exact floor form against §6.11's table | rms log error 0.025 to 0.036 (closed form) and 0.052 to 0.078 (floor form) on three cosine datasets; 0.16 to 0.23 on sift; a form with √(2 ln K) in place of a_K fits worse (0.12 to 0.17) |
| `pair_sim.py`, `pair_sim2.py` | pair model, k-means and coordinate cells against the floor | floor never crossed with held-out answers; k-means 1.35 to 2.1 of the floor |
| `footprint.py` | clairvoyant cells and footprint at the fitted ρ | table in §1.2 |
| `size_pred.py` | (1.2) across cluster sizes; d ln Sh/dρ | §1.2, item 4; Conjecture 1.5 |
| `ib_sim.py`, `rd_metric.py` | Direction 2's toy and the water-filling illustration | §2.5 |
| `shell_toy.py` | Target 3.2 | table in §3.2 |
| `pair_sim2.py`, `pair_sim3.py` | second assignment | table in §4.2 |

Not checked: Theorem 1.3's proof by anyone else; every citation tagged unchecked; anything on real data.

## Symbols

| Symbol | Meaning |
|---|---|
| (Q, X), ρ, ρ_i, D | the pair model's query and answer, their correlation, canonical correlations, the model's dimension |
| γ; A_c, η_c; R_c, ξ_c | Gaussian measure; a cell and its mass; a read region and its mass |
| C; P_C^ans, P_C^rows, P_{C|q} | the answer's cell label; its laws over pairs, over rows, and for one query |
| Sh, Sh_fl, Sh_s | share of rows read; the floor of Theorem 1.3; with s assignments |
| a_K, z_r, z_{r,s} | Φ̄⁻¹(1/K); Φ⁻¹(r); Φ⁻¹(1 − (1 − r)^(1/s)) |
| J_ρ | the bivariate normal upper-orthant probability |
| h, d(·‖·), β_r(q) | binary entropy and divergence in nats; the Neyman–Pearson function of one query |
| I_IB | the information-bottleneck function |
| Z, m_Z, s_Z, M_r, ρ̂ | the standardised key of an answer's cell, its mean and spread, the empirical read quantile, the estimate of ρ |
| L, λ, 𝒬_x, a(x) | Problem V's objective and price; the law of the queries a row answers; a row's propensity |
| υ(x), s, J, υ̂_j, ῡ_c, n_γ | the query-metric scale; the spread of its logarithm; shells a cluster; shell and cluster rms scales; (Σγ_i)²/Σγ_i² |
| T, B_P, W_P, Σ_qq | total, between-cell and within-cell covariance; the queries' second moment |
| g_s, b | the loss term of Target 4.1; ρ·a_K − z_r·√(1 − ρ²) |
