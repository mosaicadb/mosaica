# Proposal 05. Proximity structure: what the neighbours already found say about where the rest are

Less-work track, idea phase, 24 November 2026. One researcher's lens; nothing here is refereed, and no statement below
has entered a chapter. Tags are those of `theory/README.md`. A proof given here is [proved, unrefereed]; a number from
the synthetic check of §0.3 is [model]; a figure carried from a chapter keeps that chapter's tag and its section is
named. Papers are [cited, unchecked] unless a line says how they were read.

**The question.** A graph index reads far fewer vectors than a partition index at equal recall, because each good
candidate points to others. Which part of that is a statement about the data that a partition index can use while it
stays a partition index, and which part is closed to it?

**The answer in brief.**

1. Every order in chapter 6 is a first-order object: it knows each cluster's expected count g_c and nothing about how
   the counts of different clusters move together. Theorem 6.4.2 and Theorem 6.20.2 say adaptivity adds almost nothing,
   and both rest on independence between clusters given the centres. Co-location is the failure of that hypothesis.
   Proposition 0.1 says exactly where the hypothesis enters, and Proposition 2.1 shows a static order cannot use
   dependence between clusters however strong it is. Only an order that reads **which rows** it has found can.
2. The cheapest object that carries the dependence is a short list in each row naming the clusters that hold its own
   nearest rows (2 to 8 bytes a row). In a synthetic check at N from 100k to 400k it cut the rows read to recall 0.95
   by 1.5 to 2.3 times at cluster granularity where the clairvoyant order gains 2.7 to 5.4 times, and the gain grew
   with N: the static order's rows grew as N^0.34 to N^0.39, the list-following order's as N^0.07 to N^0.14 [model].
   The K × K flow matrix W did not help in the same check. The lists read 16 to 25% more rows than the static order on
   data with no clumps, and 4 to 16% more on OOD queries built as class prompts [model]. So the idea is conditional
   on a property of the data, and §1.7 gives the one-day measurement that decides it on real dumps.
3. At a fixed unit size the clairvoyant order reads at most k units whatever N is. So the measured growth N^v of the
   approximate read at fixed leaf size (chapter 6, §6.11: v = 0.2 to 0.5 at recall 0.9 to 0.95) is all order gap, and
   the 3 to 11 times of the notes at 1M is a lower estimate of the gap at larger N.
4. The part closed to a partition index is granularity. Any reader of whole units reads at least
   r²k/(1 + (k − 1)κ_co) units for recall r, with κ_co the chance that two answer rows share a unit (Proposition 3.1).
   A graph's unit is one row.
5. The theory of navigability does not explain the graphs' advantage on this data. Its degree bounds are exponential
   in the doubling dimension, which is about 12 here (C_exp = 4,050, chapter 4, §4.2), and in the worst case a
   navigable graph needs average degree about √N, which is what a flat partition already pays (§0.4).

| | Direction | Target statement | Prize | Cheapest test |
|---|---|---|---|---|
| 1 | Rows as routers, and the kriged key | Propositions 1.1 to 1.4 [proved]; Conjecture 1.5: the first-hit law | 1.2 to 2 times fewer rows in-distribution at 1M [guess]; larger at larger N [model] | the router's coverage curve on existing dumps, one day |
| 2 | A tree model with a neighbour relation: floors and the exponent | Propositions 2.1 to 2.3 [proved]; Conjecture 2.4: the adaptive reader attains the floor at ϑ_A + ϑ_B up to the first-hit cost | the exponent v of §6.11, not a constant | clairvoyant and oracle-router rows on the dumps of `scaling.py` at three N |
| 3 | The co-location function κ_co(n̄) and the unit of an approximate read | Proposition 3.1 [proved]; Conjecture 3.2: the footprint is a power law n̄^(−b) in the unit size, with b < 1 − u | names the best unit size before any build; 1.6 to 2.6 times at 62-row units [model] | the footprint and κ_co at five unit sizes from one fit |
| 4 | Routing as cells shrink: the flow graph on the centres | Lemma 4.1 [proved]; Proposition 4.2 [proved]; Conjecture 4.3 | at most 1.16 to 1.5 times at 9.65M [measured share, leaves study] | the row sparsity of W and the frontier's recall on one fit |

---

## 0. Common ground

### 0.1 Which hypothesis of chapter 6 the lens drops

Chapter 6 bounds what adapting to the scores can add in two places. This section states what each bound assumes, so
that it is clear the proposals leave a model and do not contradict a theorem.

**Proposition 0.1** (where independence enters). [proved, unrefereed]

1. *Static orders are blind to dependence.* For any joint law of the scores, the best static set under a budget
   depends on the law only through g_c = E[N_c | I]. (This is Lemma 6.2.1.)
2. *Identity (6.3) holds for any law.* Let ℋ_c be everything a policy can have observed before it decides to probe c:
   the scores, the identities and any stored bytes of rows outside c. Then k·E[Rec(π)] = E[Σ_{c∈V_π} E[N_c | ℋ_c]]
   for every adaptive policy π. M1 is used in Theorem 6.4.2 only for the last step, E[N_c | X_{−c}] ≤ n_c F̄_c(τ_{−c}),
   which says the history informs N_c through one threshold and nothing else.
3. *Without M1 the right side of (6.3) can reach the clairvoyant order's value.* There are joint laws, with the
   marginal law M1 gives each cluster, under which E[N_c | ℋ_c] = N_c for half the clusters.

*Proof.* (1) is Lemma 6.2.1. (2) The decision to probe c is taken before anything of c is seen, so 1[c ∈ V_π] is
ℋ_c-measurable for a deterministic policy, and a randomised one is a mixture; hence E[N_c·1[c ∈ V_π]] =
E[1[c ∈ V_π]·E[N_c | ℋ_c]], and summing gives the identity. (3) Let the clusters come in pairs (c, c′) with
the same score multiset, drawn for the pair as M1 draws it for one cluster. Then N_c′ = N_c, and once c is read
E[N_c′ | ℋ_c′] = N_c′. ∎

So the proposals do not evade the bound (6.3). They leave M1, under which its right side falls to the knapsack that is
told τ_k. Theorem 6.20.2 is the same: its proof uses that the leaves' increments are independent given the internal
values, and its remark extends it to "any further information independent of the level-D increments". A stored list
of a row's neighbours is not independent of those increments: it says which rows have nearly the same residual.

**Is M1 wrong on the data?** Three measurements say the counts are over-dispersed. Every (μ, σ) order needs 3 to 11
times the clairvoyant order's rows (chapter 6, §6.23 and §6.26), where the in-model gap is 0.004 to 0.03 in recall
(`research/visit-order/theory.md` §8). 69.8% of a row's 10 nearest rows lie in its own cell on the 200k BioCLIP-2
sample at K = 200 (chapter 8, §8.4). And `hierarchy/policy.md` §11.5 names the cause in words: "the answer's rows are
near one another, so they fall into few units together". None of the three measures dependence **between** clusters,
which is what an adaptive order needs. That is the gap in the evidence, and §1.7 closes it.

### 0.2 Local symbols

Chapter 0's symbols hold. This file adds the following, all local.

| Symbol | Meaning |
|---|---|
| 𝒯(q), N_c | the true top-k set and its count in unit c (chapter 6, §6.1) |
| unit | whatever is read whole: a cluster, or a sub-cluster of about n̄ rows |
| c(x) | the unit holding row x |
| NN_J(x) | the J rows of largest x·y other than x |
| list L_J(x) | the units other than c(x) that meet NN_J(x), each with its count j_c(x) = \|NN_J(x) ∩ c\| |
| rim_J(x) | the similarity of x to its J-th nearest row |
| z_y(x; c) | x·(y − m_c)/σ_c(x), the standardised elevation of row y of unit c towards x; σ_c(x)² = xᵀΣ_c x |
| ϱ_c(q, x) | qᵀΣ_c x / (σ_c(q)σ_c(x)), the correlation over the rows of c between their scores against q and against x |
| Fp(q) | the footprint {c : N_c > 0} |
| κ_co | the probability that two distinct answer rows, drawn uniformly, lie in the same unit: E[Σ_c N_c(N_c − 1)]/(k(k − 1)) |
| W | the neighbour-flow matrix: W[c, c′] is the share of the J nearest rows of the rows of c that lie in c′ (not Proposition 6.6.2's shape matrix) |
| R(B), R₁(B) | the static order's mean recall after B units, and its first-hit recall (§1.2) |
| θ_x | the angle between q and x, cos θ_x = s(x) |

### 0.3 The synthetic check

A check on synthetic mixtures was run to support or kill the conjectures. It is a toy and proves nothing about real
embeddings; it shows which way each mechanism points and on what it depends.

*Set-up* [model]. Unit vectors in n = 64; N from 25k to 400k; spherical k-means with 1,000 rows a cluster (K = N/1000);
exact σ_c(q); k = 10; 300 held-out queries from the data's own law; exact search inside a read cluster. Rows to a mean
recall are read off the curve "the same number of units for every query", as in chapter 6, §6.11. Three data models:

- **filament**: 1,200 classes of log-normal size, each a thin two-dimensional sheet plus isotropic noise, so classes
  cross cell boundaries;
- **clumped**: 900 classes, each an eight-dimensional blob;
- **smooth**: one anisotropic Gaussian with spectrum (1 + i)^(−1/2), no clumps at any scale. This is the control: it is
  the data for which chapter 6's models are right.

The first two have 64 to 66% of a row's 10 nearest rows in its own cluster at N = 100k, near the 69.8% measured on
BioCLIP-2; the smooth model has 36%.

*Orders.* **static**: μ_c + 3σ_c(q). **clairvoyant**: N_c/n_c. **row lists**: the static share n_c·Φ̄((τ* − μ_c)/σ_c)
of chapter 6, §6.10, plus β times the votes of the lists L_J(x) of the k best rows found so far, re-made after every
read; J = 32 and β = 1 unless stated. **oracle router**: the same with votes from true answer rows only. **W** and
**sub-W**: the same with the votes read from the K × K matrix W, or from a (sub-cluster × cluster) table with 16
sub-clusters a cluster. **F4**: no stored state; the votes are the static shares computed with the best found row as
the query (the form of `hierarchy/policy.md` §11.5, F4).

*Results* [model]. Rows to mean recall 0.90 / 0.95 / 0.99, and the static order's rows over the order's:

| N = 100k | static | clairvoyant | oracle router | row lists | best W or sub-W (β from 0.1 to 10) | F4, best β |
|---|---|---|---|---|---|---|
| filament | 6,285 / 10,464 / 18,352 | 2.68 / 3.24 / 3.76 | 1.63 / 1.94 / 2.10 | 1.44 / 1.63 / 1.64 | 1.02 / 1.08 / 0.97 | 1.03 / 0.98 / 0.95 |
| filament, second seed | 5,226 / 9,156 / 17,773 | 2.20 / 2.87 / 3.66 | 1.45 / 1.85 / 2.30 | 1.21 / 1.46 / 1.53 | not run | not run |
| clumped | 7,400 / 11,042 / 19,753 | 2.50 / 2.68 / 3.19 | 1.60 / 1.59 / 1.62 | 1.53 / 1.57 / 1.69 | not run | not run |
| smooth (control) | 7,969 / 11,153 / 22,226 | 1.68 / 1.90 / 2.89 | 0.70 / 0.66 / 0.74 | 0.86 / 0.81 / 0.80 | 0.80 / 0.77 / 0.72 (β from 1) | 0.80 / 0.72 / 0.60 |
| filament, OOD class prompts | 13,357 / 17,244 / 26,319 | 2.89 / 3.03 / 3.52 | 0.85 / 0.87 / 1.00 | 0.86 / 0.88 / 0.96 | not run | not run |

The OOD queries are the unit class centre plus 1.5 times a random unit vector, so the answer is the ten rows of one
class nearest its centre, spread over 4.6 clusters.

Growth with N at 1,000 rows a cluster, rows to recall 0.95 (and the exponent fitted between 25k and 400k):

| | 25k | 50k | 100k | 200k | 400k | exponent at 0.95 | at 0.99 |
|---|---|---|---|---|---|---|---|
| filament, static | 5,364 | 6,936 | 10,464 | 13,037 | 15,680 | 0.39 | 0.56 |
| filament, row lists | 4,934 | 5,497 | 6,418 | 6,698 | 7,247 | 0.14 | 0.17 |
| filament, clairvoyant | 3,582 | 3,301 | 3,227 | 3,329 | 2,913 | about 0 | about 0 |
| clumped, static | 5,321 | 8,693 | 11,042 | 15,455 | 13,496 | 0.34 | 0.64 |
| clumped, row lists | 4,771 | 6,259 | 7,026 | 7,691 | 5,801 | 0.07 | 0.26 |
| clumped, clairvoyant | 3,459 | 4,122 | 4,120 | 4,087 | 3,211 | about 0 | about 0 |

Sub-clusters as the unit (1,600 units of about 62 rows at N = 100k, static key with each sub-cluster's exact spread):

| | static | clairvoyant | oracle router | row lists |
|---|---|---|---|---|
| filament | 858 / 2,191 / 5,929 | 3.80 / 7.02 / 12.9 | 2.26 / 3.51 / 3.31 | 1.81 / 2.63 / 2.38 |
| clumped | 891 / 2,279 / 6,844 | 3.23 / 6.26 / 13.6 | 1.81 / 2.89 / 3.19 | 1.63 / 2.40 / 2.58 |

List length, filament at 100k: J = 8 gives 1.55 / 1.71 / 1.33 with 1.4 foreign clusters named a row (about 3 bytes);
J = 32 gives 1.44 / 1.63 / 1.64 (about 8 bytes); J = 128 gives 1.28 / 1.45 / 1.29 (about 26 bytes); the two foreign
clusters holding most of a row's 8 nearest rows give 1.57 / 1.63 / 1.29.

*What the check supports.* (i) Lists in rows carry information that a table on units does not: W and sub-W are within
noise of the static order or below it at every β tried, down to 0.45 at β = 10. (ii) The gain needs clumps: on the
smooth control the lists read 16 to 25% more rows than the static order. (iii) The gain grows with N and with finer
units. (iv) OOD class prompts get nothing from short lists.

*Its limits.* One k-means fit a run and 300 queries. The leaves study of 24 November 2026
(`inputs/cluster-size-2026-11-24.md`, §3) finds rows read vary 2 to 9% between k-means seeds on real data and that a
comparison resolves 8 to 15% only with three seeds and 1,000 queries. So a ratio between 0.85 and 1.15 in the tables
above is noise, the exponents are good to about ±0.1, and the clumped model's fall from 200k to 400k is a change of
regime (clusters become finer than classes), not a trend. The mixing weight β was not fitted. The data models were
tuned once, to the measured own-cluster share, before any order was run on them.

*Scripts.* `coloc_sim2.py` (the tables; arguments `filament|clumped|smooth SEED N`, `gran=16` for sub-cluster units,
`ood=1.5`, `J=`, `krig=1`) and `conic_cert.py` (§1.2, Proposition 1.4), with their outputs `out_*.txt`, `scale_*.txt`
and `var_*.txt`, are in
`/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad/`. That directory is temporary; the
scripts should be copied under `program/less-work/` if a direction is taken up. The filament model's parameters are
`d_loc=2 s3=2.5 s2=0.4 s4=0.3 n_sup=3 n_cls=400`; the clumped model's are the script's defaults.

### 0.4 What the theory of navigable graphs says here

The lens asked what navigability theory says about a router's degree and reach. For this data the answer is negative.

- **Bounds in the doubling dimension are vacuous.** Indyk and Xu's analysis of DiskANN gives, for an α-shortcut
  reachable graph, an ((α + 1)/(α − 1) + ε)-approximate neighbour for any query in O(log_α(Δ/ε)) greedy steps, with
  degree at most O(α)^dd·log Δ, dd the doubling dimension and Δ the aspect ratio [cited, unchecked: from memory]. On
  BioCLIP-2 the expansion constant at the 10th neighbour is 4,050 (chapter 4, §4.2), so dd is about 12 and the degree
  bound exceeds N by many orders, as the cover-tree bound does there. The approximation factor is also the wrong
  guarantee: at α = 2 it is 3, and most rows are within a factor 3 of the nearest in distance.
- **In the worst case a navigable graph is no sparser than a partition.** Diwan, Gou, Musco, Musco and Suel
  (arXiv:2405.18680) build a navigable graph of average degree O(√(N log N)) for any N points and any distance, and
  show that random points in dimension O(log N) need average degree Ω(N^(1/2 − δ)) [cited, unchecked: a search
  summary of the abstract and theorems]. Their construction joins every point to its √(N log N) nearest points and to
  a random set of about √N hubs. That is the shape of a flat partition index with K = √N: a table of hubs every query
  scores, and a local list. So for structureless data the guarantee of greedy routing costs what the partition
  already pays, K + n̄ ≥ 2√N, and the graphs' advantage in practice is a statement about the data, not about graphs.
- **Uniform data gives the same exponents to both.** Laarhoven's graph-based trade-offs match the optimal hashing
  exponent of chapter 4, §4.2 at near-linear space on random sphere data, and Prokhorenkova and Shekhovtsov's analysis
  of greedy search agrees in the sparse regime [cited, unchecked: from memory].

So no theorem in that literature separates a graph from a partition on data like this. A separation has to come from a
model of the data in which rows near one another have nearly equal scores and the partition's summaries do not see it.
Direction 2 proposes one.

---

## 1. Rows as routers: the pair structure of the answer, and the kriged key

### 1.1 The idea

When the reader has scored a cluster it holds rows that are close to the query. Each of those rows knows, from the
build, which other clusters hold its own nearest rows. If the answer's rows are near one another, those clusters hold
more of the answer than their centres' scores say. So each row stores a short list of foreign clusters, and after
each read the unread clusters are re-ranked by the lists of the best rows found. The centres route the query to its
first hit, as now; the rows found route it from there. Nothing is copied or moved, so the layout the exact modes
depend on is untouched.

The static order treats a cluster's residual scores as noise with a known spread. They are not noise: the score is a
linear function of the row, so two rows close to each other have nearly the same score whichever clusters they are in.
Estimating an unread row's score from the scores of read rows near it is kriging, and it has a closed form in the
quantities the index already stores (Proposition 1.1).

### 1.2 The mathematical target

**Setting.** A found row x in a read unit, an unread unit c with centre m_c and residual covariance Σ_c, and the rows
y ∈ c ∩ NN_J(x), which x's list names. **Model K**: the residuals r_y = y − m_c of the rows of c are i.i.d. N(0, Σ_c).
This is the Gaussian case of M3 for two directions at once.

**Proposition 1.1** (the kriged key). [proved, unrefereed, in model K] For a row y of c with elevation z = z_y(x; c),

    q·y | z  ~  N( μ_c + ϱ_c(q, x)·z·σ_c(q),  σ_c(q)²·(1 − ϱ_c(q, x)²) ),

so its chance of scoring at least t is Φ̄((ζ_c(t) − ϱ_c z)/√(1 − ϱ_c²)) in place of Φ̄(ζ_c(t)). Given found rows
x_1, …, x_m and all the elevations z_y(x_i; c), the conditional variance of q·y is min over a ∈ ℝ^m of
σ_c(q − Σ_i a_i x_i)²: the squared distance, in the unit's own metric, from q to the span of the rows found.

*Proof.* (q·r_y, x·r_y) is bivariate normal with variances σ_c(q)², σ_c(x)² and covariance qᵀΣ_c x; the first claim
is the regression of one coordinate on the other. For m rows the conditional variance of q·r_y given (x_i·r_y)_i is
the residual variance of the best linear predictor, min_a Var((q − Σ a_i x_i)·r_y). ∎

*What it buys.* The posterior value of an unread unit is G_c = Σ_{y named} Φ̄((ζ_c − ϱ_c z_y)/√(1 − ϱ_c²)) +
(n_c − j_c)·Φ̄(ζ_c), with one stored elevation a named unit in place of the z_y. Both σ_c(x) and ϱ_c(q, x) come from
the 16 directions the order already stores for c, at the cost of pricing c once more. At ζ_c = 4, ϱ_c = 0.8 and z = 3.5
the per-row chance rises from 3·10⁻⁵ to 0.023. In the synthetic check the rows named by one found answer row's list in
unread clusters (3,620 rows over 300 queries, filament; 3,341, clumped) held 854 and 702 answer rows. The static
per-row chance predicted 1.1 and 1.4. The kriged chance predicted 560 and 339, low by 1.5 and 2.1 times in total and
within 25% where it exceeds 0.4 [model] (`coloc_sim2.py krig=1`). The mean ϱ_c was 0.87 and 0.77.

**Proposition 1.2** (invariance). [proved, unrefereed] Under the shift q′ = b·q + v of Theorem 6.6.1, ϱ_c(q′, x) =
ϱ_c(q, x) and ζ_c is unchanged, so the kriged key is unchanged. Any rule that uses the found rows only through their
ranking, such as the votes of the k best rows' lists, is unchanged by every increasing map of the scores common to
all rows.

*Proof.* Σ_c v = 0 gives q′ᵀΣ_c x = b·qᵀΣ_c x and σ_c(q′) = b·σ_c(q); ζ_c is invariant by Theorem 6.6.1. The ranking of
the rows is unchanged by an increasing map. ∎

So a list-following order has the invariance that the radius order lacked and that the (μ, σ) orders were built to
have. The invariance does not make it work on OOD queries; Proposition 1.3 says why it can fail there.

**Proposition 1.3** (the product law). [proved, unrefereed: the identity; the consequence is a model] For unit
vectors q, x, y,

    x·y = s(x)·s(y) + sin θ_x·sin θ_y·cos φ,

with φ the angle between the parts of x and y orthogonal to q. If those parts point in independent uniform directions
of a D-dimensional tangent space, cos φ has mean 0 and variance 1/(D − 1), so two answer rows have similarity near
τ_k², and under a locally uniform density the rank of one answer row among the neighbours of another is about
k·(1 + τ_k²)^(D/2)/τ_k.

*Proof.* Write x = s(x)q + sin θ_x·u and y = s(y)q + sin θ_y·w with unit u, w orthogonal to q, and multiply. The
count of rows within cosine c of a point on a D-sphere is proportional to (1 − c²)^(D/2)/c to leading order, and the
ratio at c = τ_k² and c = τ_k is (1 + τ_k²)^(D/2)/τ_k. ∎

*What it says.* The triangle inequality only gives x·y ≥ cos(θ_x + θ_y). The product law is the sharp statement in
high dimension, and it cuts both ways. In a space with no structure beyond its dimension, the neighbours of q are
**not** in one another's short lists: at D = 20 and τ_k = 0.8 the rank is about 180·k. Lists work only where cos φ is
far above 0 for answer pairs, which is to say where the data is clumped. In the check the mean similarity of two
answer rows was 0.82 against τ_k² = 0.67 on the filament data, as high as τ_k itself, and the lists gained. On the
OOD class prompts it was 0.64, and a 32-row list named 31% of the answer's other clusters where the static order
named 35% [model]. For OOD queries s(x)s(y) is small, so answer rows are far apart in the rows' own geometry,
which is what the RoarGraph study reports for text against image embeddings (below).

**Proposition 1.4** (a conic certificate from found rows). [proved, unrefereed; nearly vacuous in the check] Let
a_i ≥ 0 and let y be a row outside NN_J(x_i) for every found row x_i. Then

    q·y ≤ Σ_i a_i·rim_J(x_i) + ‖q − Σ_i a_i x_i‖.

Consequently, if the right side is below t̂ for some a ≥ 0, no unit unnamed by every list holds a row scoring t̂ or
more, and the exact modes may skip those units.

*Proof.* q·y = Σ a_i (x_i·y) + (q − Σ a_i x_i)·y. Each x_i·y is at most rim_J(x_i) because y is not among the J
nearest rows of x_i and a_i ≥ 0, and the last term is at most the norm because y is a unit vector. A unit unnamed by
L_J(x_i) holds no row of NN_J(x_i). ∎

This is the support function's sublinearity with found rows as the directions, and it is sound for any data. It is
recorded because it is the only way found rows could prune for the exact modes, and because the check says it does
not: with the true top 10 as the found rows and a from non-negative least squares, the residual norm was 0.36
(filament) and the bound fell below τ_k for 0%, 3%, 14% and 57% of queries at J = 32, 128, 512 and 8,192, and for no
query on the smooth data [model] (`conic_cert.py`). By the product law true neighbours sit near the rim, so the bound
cannot exclude them. It would bite only on near-duplicate data. I do not propose building it.

**The statement to prove.** Define the **first-hit recall** R₁(B): the mean share of answer rows y such that y lies
in the first B units of the static order, or some answer row x in those units has c(y) ∈ L_J(x).

**Conjecture 1.5** (the first-hit law). [conjecture]

1. *Accounting.* The list-following order reaches recall R₁(B) after reading the first B static units and the units
   its lists name, whatever the data. (This part is immediate once "the lists name" is restricted to answer rows; the
   content is that votes from rows that are not answers cost at most a constant factor.)
2. *Cap.* If the h units holding an answer clump are reached by the static order as positively associated events,
   R₁(B) ≤ 1 − (1 − R(B))^h, with equality under independence. So the static recall the router needs falls from r to
   1 − (1 − r)^(1/h) at best: from 0.95 to 0.78 at h = 2 and to 0.63 at h = 3.
3. *Tree form.* In model T with clumps of h leaves under h parents whose values are conditionally independent given
   the clump's value, the beam of (6.8) at the last level becomes K·Φ̄(z_T√ϑ − z_{ε,h}√(1 − ϑ)) with
   z_{ε,h} = Φ⁻¹(1 − ε^(1/h)) in place of z_ε. At ϑ = 0.45, z_T = 4.26 and ε = 0.1 that is 4.5 times fewer parents at
   h = 2 and 10.7 times fewer at h = 3 [computed by hand from (6.8); conditional independence is optimistic, because
   the centres of adjacent clusters score alike].

Why it would be new: chapter 6 has no statement in which the order depends on the identity of a row found, and the
librarians' reports list none. The nearest theorem is the opposite one, Theorem 6.20.2.

### 1.3 Mechanism

Approximate k-NN, at the point where the order is re-keyed (the stream is already re-keyed about 17 times a query,
chapter 6, §6.8). The saving is in clusters read: the clusters that hold the last one or two answer rows are read
when a found row names them, not when the static key reaches them. On glove at 1M the static order reads 75 clusters
to recall 0.95 (chapter 6, §6.11) while the answer occupies at most ten.

- *In-distribution queries*: the main case.
- *OOD queries*: no gain expected from short lists (Proposition 1.3; the check). A list built from **queries**
  (the clusters that co-occur in the answers of pseudo-queries shifted as in Theorem 6.6.1) is the analogue of
  RoarGraph's projection and is untested here; in the toy it could not be tested honestly, because prompts for one
  class are one query.
- *Filtered queries*: the found rows are visible rows, so they locate the visible region, which no centre does.
  Under region sets the clairvoyant order needs 3 to 5 times fewer rows (chapter 6, §6.26), and that is where I would
  expect the largest gain, but a list built over all rows covers too small a ball when few rows are visible. Under a
  random set of share f the k visible neighbours are about the k/f nearest of all, so the list must be a ladder
  (the clusters of the 8, 64 and 512 nearest rows) read to the depth the visible share calls for.
- *Exact k-NN*: an order cannot change the answer or its guarantee. A better order raises t̂ to τ_k sooner, and
  everything read after that is read at the tightest threshold. The saving is bounded by the exact query's excess
  over the threshold query at τ_k (Proposition 4.3.5 of chapter 4), which I did not find measured.

### 1.4 What the index would store or compute

- **Per row**: the ids of up to two or three foreign clusters among those of its J nearest rows (J = 8 was enough in
  the check), each with a 4-bit count and a 4-bit elevation. That is 2 to 8 bytes a row beside the row's stream, 1 to
  3% of a 256-byte row. A row whose J nearest rows are all in its own cluster stores nothing.
- **At build**: each row's J nearest rows outside its own cluster. An exact k-NN graph is not needed. The check with
  the two most-named foreign clusters of 8 neighbours shows a coarse list suffices, and Gottesbüren et al. report
  that graphs of recall under 0.3 still partition well (`library/partition.md` §3.4). The cheap route is the index's
  own approximate query at a low ψ for each row, restricted to the row's first 4 to 8 clusters in the static order:
  about 4,000 to 8,000 row scores a row, 10¹⁰ at 1M, the cost of roughly 10⁵ approximate queries at today's read
  [my arithmetic from §6.11's 30k to 181k rows a query]. Lists are per row, so an insert adds its own and leaves
  others stale; a stale list costs reads and never correctness.
- **At query time**: per re-key, the lists of the k best rows found (k lookups) and, for the kriged key, one more
  pricing of each named unit (2·16·n multiply-adds). The mixing weight β is the measured lift of a named cluster over
  its static share, fitted at build on corpus pseudo-queries. On data with no clumps the fit returns about zero and
  the order is the static one.

### 1.5 The prize

At cluster granularity, 1.2 to 2 times fewer rows for in-distribution queries at 1M. **This is a guess**, bracketed by
two figures. From below: a SOAR second assignment, which exploits the same boundary rows statically, read 12 to 15%
fewer items on glove and nytimes (chapter 6, §6.27). From above: the clairvoyant order's 5.5, 1.7 and 3.1 times at
recall 0.9 on glove, yahoo and LAION text with the exact spread (`hierarchy/theory.md` §4.1: 5.86, 1.82, 2.67%
against 1.07, 1.06, 0.85%). In the check the lists recovered 40 to 60% of the logarithm of the clairvoyant gap; at
that share the three datasets would give 2.2, 1.3 and 1.7, and LAION text is an OOD set for which the check says to
expect nothing. At larger N the check's exponents (0.07 to 0.14 against 0.34 to 0.39 at recall 0.95) would make the
gain grow by about 1.8 times a decade [model].

### 1.6 Prior art and the ruled-out chapter

- **F4 of `hierarchy/policy.md` §11.5** proposed "the centre score against the best item found so far" and a ceiling
  measurement that was never run. Directions 1 and 2 are its development. Two things differ. The statistic is a stored
  list, not a recomputed centre score: in the check the stateless form gained nothing (0.95 to 1.03). And the
  recomputed form has a derivation, Proposition 1.1, that the weight of a found row is ϱ_c(q, x) and not a constant.
- **"A second assignment of rows"** is rejected in §6.27 because it breaks the exact layout and its copies are
  scattered reads. A list copies nothing and reads whole clusters in place.
- **"A graph over centres"** is rejected in `hierarchy/layered.md` §3. This direction puts no graph on the centres;
  §4 returns to that with the new routing measurement.
- **Chapter 8, §8.4** proposed a partition **of** the neighbour graph and did not run it. That changes which rows
  share a cell. This direction keeps the k-means cells and stores the edges the cells cut. They are complements: a
  graph partition lowers the cut, and the lists route across what remains.
- **SPANN's closure and SOAR's spilling** duplicate boundary rows [cited: `library/partition.md` §3.1, §3.2]. **Quake**
  ranks partitions by the share of the query ball beyond each bisector [cited: `library/codes-and-search.md`], which is
  geometry from the centres and uses nothing found. **LIRA** and **Cluster with Auctions** learn a probing function of
  the query [cited: `library/partition.md` §3.5]. **RoarGraph** (Chen et al., PVLDB 17, arXiv:2408.08933) reports that
  the nearest neighbours of an OOD query are far from one another and builds its graph from query-to-row
  co-occurrence [cited, unchecked: a search summary]. **NN-descent** (Dong, Moses and Li 2011) builds k-NN graphs on
  "a neighbour of a neighbour is likely a neighbour" and analyses it through the doubling constant [cited, unchecked:
  from memory]. **Active search** (Garnett et al., ICML 2012) is the same decision problem, finding as many members
  of a rare class as a budget allows from a kernel model of the labels, with a known gap between myopic and optimal
  policies [cited, unchecked: from memory]; it reads single points and has no partition.
- Two web searches for a partition index that re-ranks unread clusters from per-row neighbour-cluster pointers
  returned none (24 November 2026). That is weak evidence of absence.

### 1.7 Cheapest falsification

No build is needed. From the existing replay dumps (the query's exact scores for every row and the fit), on glove,
yahoo, LAION with held-out image queries and with text queries, 1,000 queries and three k-means seeds:

1. **The router's coverage curve.** For each query take the answer row x that the static order reaches first. Compute
   NN_J(x) by brute force for J = 8, 32, 128 (10⁴ rows against N, minutes). Report the share of the answer's rows
   outside c(x) whose cluster is named by L_J(x), beside the share covered by the same number of further static
   clusters. In the check this was 0.72 against 0.44 at J = 8 on the filament data and 0.38 against 0.57 on the
   smooth control. **Bar: the list's coverage is at least 1.3 times the static order's at J = 8 and J = 32 on
   held-out in-distribution queries of two of the three datasets.** If it is below 1.0, the direction is dead for
   that data and Direction 2's model does not describe it.
2. **The oracle replay.** Re-run the replay with votes from true answer rows only. It is the ceiling of every
   list-following order. **Bar: at least 1.25 times fewer rows at recall 0.95**, above the 8 to 15% that three seeds
   and 1,000 queries resolve (leaves study, §3).
3. **The pair statistic.** The mean of ϱ_c(q, x) over answer rows x and the clusters of the footprint, and the mean
   similarity of two answer rows against τ_k², for image and text queries. It says in one number whether the text
   queries are in the regime of Proposition 1.3 where lists fail.

### 1.8 Other metrics

Proposition 1.1 is about a linear score and holds for inner product with rows of any norm. For L2 with scores
q·x − ‖x‖²/2 (as chapter 6, §6.11 treats sift) the regression gains the norm term, which is a stored scalar. Lists
are defined by any dissimilarity, and the accounting part of Conjecture 1.5 uses none. The product law is special to
the sphere; its Euclidean form is the law of cosines, ‖x − y‖² = ‖x − q‖² + ‖y − q‖² − 2‖x − q‖‖y − q‖cos φ. In a
general metric space only the triangle inequality remains and Proposition 1.3's sharpening is lost. For inner product
with unnormalised rows, lists built by inner product point at large-norm rows for every x; they should be built by
cosine.

### 1.9 Risks

- **The data may not be clumped across cell boundaries.** The 69.8% says neighbours fall in few clusters; it does not
  say the rest are in clusters that the found rows' lists name. SOAR's 12 to 15% on glove is a warning.
- **OOD.** No gain in the check, and 4 to 16% more rows if β is not fitted per query type. The fit of β needs
  pseudo-queries that resemble the OOD queries, which is the difficulty `hierarchy/policy.md` §11 already met.
- **Votes from rows that are not answers** pull the order towards the found rows' own neighbourhoods; that is the
  whole loss on the smooth control.
- **The stop.** The window stop prices eight clusters by the static key. A cluster a list names enters outside that
  order, so the stop's heuristic changes and has to be re-measured. A closure rule (stop when every cluster named by
  the k best rows is read and none improved t̂) is the graph indexes' stop and has no guarantee here (§0.4).
- **Exact modes**: no guarantee is touched, since only the order changes. **Filters**: lists name clusters with no
  visible row; the count of visible rows a cluster holds is known and removes them.
- **Build cost and updates**, as §1.4.

---

## 2. A tree model with a neighbour relation: the floor static orders cannot pass, and the exponent

### 2.1 The idea

Chapter 6's tree model (model T, §6.19 and §6.20) makes a leaf's score its parent's value plus an independent
increment, and proves that nobody, adaptive or not, reads fewer than B_leaf(r) leaves. On real data the clairvoyant
order reads far fewer, and so do graph indexes. The model must be missing something that both use. The proposal is
that the missing thing is a second grouping of the leaves, the clumps, that cuts across the parents and that the build
knows. Then three numbers describe a corpus: the share of a leaf's variance its parent explains, ϑ_A; the share its
clump explains, ϑ_B; and how many parents a clump straddles. The model would say what a partition index can reach
with lists (the floor at ϑ_A + ϑ_B), what it cannot reach without them (the floor at ϑ_A), and how each grows with N.

### 2.2 The mathematical target

**Model C** (crossed). Leaves i = 1..N. Each leaf has a parent c(i) among K and a clump g(i); no two leaves of one
clump share a parent, and a clump has h leaves. The leaf's value is U_i = A_{c(i)} + B_{g(i)} + ε_i with independent
centred normals of variances v·ϑ_A, v·ϑ_B and v·(1 − ϑ_A − ϑ_B). The reader is given every A_c and the membership
table (c(i), g(i)) for nothing, and not B or ε. With ϑ_B = 0 this is model T's last level. Model C keeps model T's
hypothesis that siblings' increments are independent and drops it for leaves of one clump under different parents,
whose increments have correlation ϑ_B/(1 − ϑ_A).

**Proposition 2.1** (static rules cannot use the clumps). [proved, unrefereed] Take any joint law of the leaves in
which the parents' values are as in model T and, given the internal values 𝒢, each leaf U_i is
N(A_{c(i)}, v(1 − ϑ_A)), whatever the dependence between leaves. Every rule whose queried set 𝒬 is a function of 𝒢
and its own randomness obeys Theorem 6.20.2's bound, E|𝒬| ≥ B_leaf(r; ϑ_A), for targets at a fixed level T. In
particular it holds in model C whatever ϑ_B and the membership table are.

*Proof.* For such a rule 1{i ∈ 𝒬} is 𝒢-measurable up to independent randomness, so P(U_i ≥ T, i ∈ 𝒬) =
E[1{i ∈ 𝒬}·p_i] with p_i = P(U_i ≥ T | 𝒢) = Φ̄((T − A_{c(i)})/√(v(1 − ϑ_A))), by hypothesis. From
there the proof of Theorem 6.20.2 is unchanged: Σ_{i∈𝒬} p_i ≤ λ|𝒬| + Σ_i (p_i − λ)₊ and the choice of λ_r. In model C,
B and ε are independent of 𝒢, so U_i given 𝒢 is N(A_{c(i)}, v(1 − ϑ_A)). ∎

This is the tree-model form of Proposition 0.1 (1). It matters because it says finer static summaries of a cluster,
the features F1 to F3, are a different lever from this one: they raise ϑ_A, and nothing static touches ϑ_B.

**Proposition 2.2** (the floor with the neighbour relation). [proved, unrefereed] In model C every adaptive rule that
finds a share r of the targets in expectation has E|𝒬| ≥ B_leaf(r; ϑ_A + ϑ_B).

*Proof.* Give the rule every B_g as well. The leaves are then independent given the pair values A_{c(i)} + B_{g(i)},
which have variance v(ϑ_A + ϑ_B) and covariance v(ϑ_A + ϑ_B) with U_i. Theorem 6.20.2 uses nothing of the tree above
a leaf's own parent and holds with one leaf a parent (its remark), so it applies with the pair (c, g) as the parent. ∎

From the table under Theorem 6.20.3, at 500 × 2,000 leaves B_leaf(0.9) is 85,084, 20,735 and 4,198 at ϑ = 0.30, 0.45
and 0.60 [computed, chapter 6]. So each 0.15 of variance moved from the increment to the clump lowers the floor 4 to 5
times.

**Proposition 2.3** (the clairvoyant order does not grow with N). [proved, unrefereed] For any data and any
partition into units, the clairvoyant order reaches recall 1 in at most k units. With units of at most n̄_max rows it
reads at most k·n̄_max rows at every N.

*Proof.* The answer has k rows, so at most k units have N_c > 0, and the order by N_c/n_c reads those first. ∎

Trivial, but it changes how the measured law reads. At a fixed leaf size chapter 6, §6.11 finds rows ∝ N^v with
v = 0.2 to 0.5 at recall 0.9 to 0.95 and 0.5 to 0.7 at 0.99, and Editor's query 29 asks whether N^v is a floor for
centre-keyed hierarchies. By Proposition 2.3 the whole growth is the order's. In model T it is forced: B_leaf(r; ϑ)
grows as N^(1 − ϑ) up to a factor exp(O(√log N)) [from (6.8) with z_T² ≈ 2 ln(N/k)], so the model predicts
v ≈ 1 − ϑ_A plus about 0.1 at these sizes, which the fits' measured shares could confirm or refute.

**Conjecture 2.4** (the adaptive reader attains the lower floor up to the first hit). [conjecture] In model C, the
rule "query leaves in decreasing A; after each query re-rank the unqueried leaves by their posterior chance given the
values read" finds a share r of the targets with

    E|𝒬| ≤ (1 + o(1))·( B_leaf(r₁; ϑ_A) + C·B_leaf(r; ϑ_A + ϑ_B) ),     r₁ = 1 − (1 − r)^(1/h),

for a constant C depending on ϑ_B/(1 − ϑ_A) only, as N → ∞ with h and the shares fixed. Consequently its exponent in
N is max(1 − ϑ_A − ϑ_B, the exponent of the first-hit term), strictly below the static 1 − ϑ_A whenever ϑ_B > 0 and
h ≥ 2.

*Why I believe it.* The first term is the cost of reading one leaf of each target clump; the second is Proposition
2.2's floor paid on the clump-mates. *Why it may be false.* A clump is found through its member under the best parent,
and its other members sit under worse parents, so their values are lower by the difference of the parents' values.
With ϑ_A large the clump-mates of a target are seldom targets, and the gain shrinks. Real geometry is kinder than
model C in this respect: two rows close to each other have nearly equal scores although their centres' scores differ,
which means the increment is anti-correlated with the parent's difference. A model with U_i equal across a clump
needs a leaf's value to load on all h of its parents, which is model T with multiple assignment. Which of the two
describes the data is the first thing the measurement of §2.7 says.

*Why it would be new.* The librarians found no paper that models cluster search as a generalised random energy model
(chapter 7, §7.4), and the crossed version is not in Addario-Berry and Maillard. The exponent statement would be the
first result in the notes in which an order changes the growth with N and not a constant, and the first formal
account of why a graph index reads fewer vectors: its edges are the membership table.

### 2.3 Mechanism

It is Direction 1's mechanism. What this direction adds is the model that says how large the gain is, how it grows,
and which hypothesis of chapter 6 fails. It serves approximate k-NN, in-distribution queries first.

### 2.4 What the index would store or compute

Nothing beyond Direction 1. The model needs two measurements at build, from a sample of rows: ϑ_A as now (the share
of the score variance the centres explain), and ϑ_B, the share of the remaining variance explained by the mean score
of a row's J nearest rows in other clusters. Both are regressions over pseudo-queries.

### 2.5 The prize

An exponent. If the list-following order's exponent is half the static one, as in the check (0.07 to 0.14 against
0.34 to 0.39 at recall 0.95; 0.17 to 0.26 against 0.56 to 0.64 at 0.99 [model]), then from 1M to 1B the gain
multiplies by 1,000^0.25 to 1,000^0.39, that is 6 to 15 times, on top of the gain at 1M. Model 6.11.1's 1B figures
(10 to 109 MB a query in its "all" design) carry v at full strength over three decades, so they are where this would
show. This is a model's extrapolation of a toy's exponent and is marked as such.

### 2.6 Prior art and the ruled-out chapter

Theorem 6.20.2 and its remark are the starting point; Proposition 2.2 is that theorem applied to a finer parent.
Derrida's generalised random energy model and Addario-Berry and Maillard's algorithmic threshold are in chapter 6,
§6.20, with the caution that the hardness theorem is about the binary refinement (chapter 8, §8.9, item 8.9.10); I
make no use of it. Nothing in chapter 8 concerns this model.

### 2.7 Cheapest falsification

On the dumps of `hierarchy/layered/scaling.py` (nested subsamples at N, N/4 and N/16, 1,000 queries):

1. the clairvoyant order's rows at the three N and a fixed n̄. Proposition 2.3 says they are flat; the measurement
   gives the level, and so the order gap at each N;
2. the oracle router's rows at the three N (§1.7, item 2). **Bar: its fitted exponent is below the static order's by
   at least 0.1 on two datasets**, the resolution of a 16-fold range;
3. whether v ≈ 1 − ϑ_A + 0.1 holds on the fits' measured shares. If v is far below it, model T's independence already
   fails for the static order and the tree law needs repair before a crossed model is built on it.

The conjecture itself can be attacked in a day by simulating model C at 500 × 2,000 leaves, as referee 1 attacked
Theorem 6.20.2.

### 2.8 Other metrics

Model C is a model of scores, so it is indifferent to the metric. Propositions 2.1 to 2.3 use no geometry.

### 2.9 Risks

The model may describe no real corpus: the clump may explain little beyond the parent (ϑ_B small), or the straddle h
may be 1 for most target clumps, in which case the adaptive floor equals the static one. Recall in Theorem 6.20.2 is
a ratio of expectations at a fixed level and not the mean recall of a top-k query; Theorem 6.20.3 is the top-k form,
and the crossed version of it is not attempted here. The exact modes and filters are not touched by a model.

---

## 3. The co-location function κ_co(n̄), and the unit of an approximate read

### 3.1 The idea

A partition index reads whole units; a graph reads single rows. However good the order, a reader of units must read
every unit that holds part of the answer. How many that is depends on one property of the data and the partition: the
chance that two answer rows share a unit. That chance, as a function of the unit's size, is a curve one can measure
from a single fit. It says how much of the graphs' advantage is closed to a partition at each unit size, and where
the best unit size lies once the order is good.

### 3.2 The mathematical target

**Proposition 3.1** (the footprint floor). [proved, unrefereed] Let a reader of whole units, static or adaptive and
with any stored side information, read the set V, with E[Σ_{c∈V} N_c] ≥ r·k. Then

    E|V| ≥ r²·k / (1 + (k − 1)·κ_co),

and it reads at least that many times the smallest unit's rows.

*Proof.* Σ_{c∈V} N_c ≤ √|V|·√(Σ_c N_c²) by Cauchy–Schwarz, so r·k ≤ E[√|V|·√(Σ_c N_c²)] ≤ √(E|V|·E Σ_c N_c²) by
Cauchy–Schwarz again, and E Σ_c N_c² = k + k(k − 1)κ_co by the definition of κ_co. ∎

With single rows as units κ_co = 0 and the floor is r²k rows. With clusters of n̄ rows it is
n̄·r²k/(1 + (k − 1)κ_co(n̄)). The ratio, n̄/(1 + (k − 1)κ_co(n̄)), is the **granularity gap**: the part of a graph's
advantage in rows that no order, list or summary can close at that unit size. The other part is the **order gap**,
the reader's units over the footprint's, and Directions 1 and 2 are about it. The floor is loose: in the check κ_co
was 0.63 at 1,000 rows and the floor 1.2 clusters at r = 0.9, against the clairvoyant order's 2.2 [model].

**Conjecture 3.2** (a power law for the footprint). [conjecture] Let F_r(n̄) be the mean number of units the
clairvoyant order reads to recall r when the units are k-means cells of n̄ rows. On an embedding corpus with
in-distribution queries, F_r(n̄) ∝ n̄^(−b) over n̄ from about 30 to 8,000 with b between 0.1 and 0.35, and b < 1 − u,
u being the static order's exponent in the unit size (chapter 6, §6.11). Consequently the clairvoyant order's rows
grow as n̄^(1 − b), faster than the static order's n̄^u, and the order gap grows as the units shrink, as n̄^(−(1 − b −
u)).

*Why.* If units were balls of a D-dimensional uniform density, F_r would stay near r·k until n̄ is exponentially
larger than k, which the measured 69.8% own-cell share at n̄ = 1,000 contradicts. A power law is what clumps at every
scale give. The one measurement on record fits: the clairvoyant order's rows at 1, 16 and 64 leaves a cluster are
1.07, 0.10 and 0.03% on glove, 1.06, 0.13 and 0.04% on yahoo and 0.85, 0.10 and 0.04% on LAION text
(`hierarchy/theory.md` §4.1), which is b between 0.13 and 0.34 from figures rounded to one digit [my arithmetic]. The
same table has the static order's rows falling as (leaves)^(−0.39 to −0.51) with the exact spread, so 1 − b − u is
0.2 to 0.4. By Proposition 3.1, 1 + (k − 1)κ_co(n̄) is at least r²k/F_r(n̄), so κ_co carries the same law.

*Why it would be new.* The notes fit u and v for one order. They have no statement of what part of u is the
partition's and what part the order's, and none that the order gap must grow as units shrink.

### 3.3 Mechanism

It turns a design question into a measured curve. The leaves study finds smaller clusters faster for approximate k-NN
down to 1,000 to 2,000 rows, with routing rising to 14 to 34% of the query at 9.65M and the exact modes paying up to
10% (`inputs/cluster-size-2026-11-24.md`, §1). The floor says what finer units could give if routing were free:
κ_co(n̄) tells where n̄·r²k/(1 + (k − 1)κ_co) stops falling. Lists make routing to a fine unit nearly free, because a
list names a unit without any centre being scored. In the check, with 62-row units, lists cut rows 1.6 to 2.6 times
below a static order that was given each sub-cluster's exact spread, which chapter 6, §6.23 found too dear to store,
and the totals (474 to 950 rows to recall 0.9 to 0.95 at N = 100k) are of the size a graph index reads [model].

### 3.4 What the index would store or compute

For the curve: nothing; F_r and κ_co at five unit sizes from one fit and 1,000 queries. For list-addressed fine units:
the
lists of Direction 1 naming a sub-cluster (a contiguous run of rows) in place of a cluster, which needs rows stored
contiguously by sub-cluster, layout (c) of chapter 6, §6.23.

### 3.5 The prize

The curve costs a day and decides the unit size on evidence. For fine units addressed by lists, the check's 1.6 to
2.6 times in rows over the best static sub-cluster order [model]; on the data the clairvoyant order at 16 leaves a
cluster needs 8 to 11 times fewer rows than the practical keys (chapter 6, §6.23), which is the room.

### 3.6 Prior art and the ruled-out chapter

**This direction collides with two negative results and I rank it accordingly.** Sub-clusters were shelved at 1M in
all three layouts (chapter 6, §6.23 and §6.27): only contiguous storage wins time, and it costs the exact queries 2
to 8%. The leaves study of 24 November 2026 finds 2,000-row leaves inside large clusters tie with plain small
clusters and cost exact k-NN 5 to 11%, and that an earlier win did not survive 1,000 queries and three builds
(`inputs/cluster-size-2026-11-24.md`, §2). What differs here is the router only: those leaves were ranked by their
centres, and a list ranks a leaf by a row already found, with no centre scored and no spread stored. The layout cost
to the exact modes is unchanged, and so is the leaves study's warning about noise. PageANN (Kang et al.,
arXiv:2509.25487) builds a graph whose nodes are SSD pages of similar vectors with links between pages [cited,
unchecked: a search summary]; it is the nearest published design to list-addressed runs, and it is a graph index
with no partition, no codes read by prefix and no exact mode.

### 3.7 Cheapest falsification

F_r(n̄) and κ_co(n̄) at n̄ = 30, 125, 500, 2,000, 8,000 on one fit of each suite dataset with nested sub-clusters.
**The conjecture is dead if the slope of log F_r against log n̄ changes by more than a factor 2 across the range, or
if b ≥ 1 − u.** The
proposal of fine list-addressed units is dead if the oracle router at 16 leaves a cluster (§1.7, item 2, with
sub-clusters as units) gains less than 1.5 times over the exact-spread static order, since it must pay 5 to 11% on
the exact side.

### 3.8 Other metrics

Proposition 3.1 uses counts only and holds for any metric, any partition and any query law.

### 3.9 Risks

Rows are not the cost. A row dropped at the 4-byte level costs a sixtieth of a row read to the end, so the
granularity gap in bytes is far smaller than in rows, and the floor should be restated in bytes with the level
widths of chapter 6, Part II before it guides a design. Fine units raise per-unit overhead under sparse filters
(chapter 6, §6.26: at 1% visible a cluster holds 20 visible rows). Above 4,096 clusters the support table needs
anchors, which cost threshold queries 11 to 20% (leaves study, §1); list-addressed runs inside clusters avoid raising
K, which is their one advantage over plain small clusters for the exact modes.

---

## 4. Routing as cells shrink: the flow graph on the centres

### 4.1 The idea

The leaves study measures routing (scoring every centre and ordering) at 14 to 34% of a small-cluster query at 9.65M
with K = 4,823 (`inputs/cluster-size-2026-11-24.md`, §1), and smaller cells are otherwise better for approximate
k-NN. So a way to avoid scoring all K centres now has a measured prize: if routing were free the query would be 1.16
to 1.5 times faster at that size, and more as K grows. The Delaunay graph of the centres cannot do it, because in
high dimension almost every pair of cells is adjacent. The flow matrix W is the data-weighted Delaunay graph: W[c, c′]
is the mass of rows of c whose neighbourhoods cross into c′, which is the mass near the shared facet. The proposal is
to enter by a small hierarchy and then score and price only the W-neighbours of clusters already read.

### 4.2 The mathematical target

**Lemma 4.1** (a footprint is connected through the facets it meets). [proved, unrefereed] Let the cells be the
spherical Voronoi cells of the centre directions, C_c = {u : u·m̂_c ≥ u·m̂_c′ for all c′}, and let B = {u : q·u ≥ t}
with t > 0. Join c and c′ when C_c ∩ C_c′ ∩ B is not empty. Then the cells that meet B form a connected graph.

*Proof.* The cone over B, {w : q·w ≥ t‖w‖}, is convex for t ≥ 0, and each cell is the unit sphere cut by a closed
convex cone. For u, u′ in B the segment between them lies in the cone over B and, as t > 0, misses the origin. The
cells' cones cut it in finitely many closed intervals that cover it, so consecutive intervals share a point, whose
normalisation lies in B and in both cells. That gives a path of joined cells from any cell meeting B to any other. ∎

So an exact search could, in principle, walk outwards from the query's cell through facets within angle θ of q and
stop when none remains. The lemma is about cells, not rows: the built fit has 4.4% of rows away from their best
centre (chapter 8, §8.4), and whether a facet meets B is a quadratic program, of which the distance to the bisector
is only a lower bound (the hyperplane bound of Ramaswamy and Rose, `library/partition.md` §5.3). In high dimension
nearly every facet meets B, so the lemma alone saves nothing. It is the reason a frontier search is not a heuristic
in kind.

**Proposition 4.2** (the frontier's loss for row-like queries). [proved, unrefereed] For a query equal to a row x
drawn uniformly from cluster c, with k = J and x itself left out of its answer, the expected share of the answer
lying outside {c} ∪ {c′ : W[c, c′] ≥ ε} is Σ_{c′ ≠ c : W[c,c′] < ε} W[c, c′].

*Proof.* The answer of the query x is then NN_J(x), and W[c, c′] is by definition the mean over x ∈ c of the share of
NN_J(x) in c′. ∎

So W is exact for one query law and says how sparse the frontier can be: in the check 15 to 16 entries of a row of W
exceeded 1% at K = 100, 9 to 10 at K = 200 and 5 to 7 at K = 400 [model]. It says nothing for a query that is not near
a row.

**Conjecture 4.3** (a sparse flow graph suffices for in-distribution queries). [conjecture] For held-out
in-distribution queries on an embedding corpus, the search that enters at the best cluster and thereafter scores only
clusters within two W_ε-steps of a cluster already read loses at most 2·(the pruned flow of Proposition 4.2) in
recall against the full order, and the number of centres it scores grows as the footprint's W_ε-neighbourhood, not
as K.

*Why it would be new.* The centre graphs in use (HNSW over centroids in IVF libraries, SPANN's tree and graph over
centroids [cited, unchecked: from memory]) are built on the metric between centres. This graph is built on the rows'
flow and is searched with the index's own key, μ + ψσ, which is not a metric.

### 4.3 Mechanism

Fewer centres scored and priced a query, for approximate k-NN at large K. It reads no fewer rows. The entry still
needs the best cluster among K; one middle level scores 3.6 to 10 times fewer centres at up to 5% more rows
(chapter 6, §6.19), and the frontier then replaces the rest of the scan.

### 4.4 What the index would store or compute

W thresholded at ε: about 5 to 16 entries a cluster, 3 bytes each, 15 to 50 bytes a cluster against 16n + 136 for
its directions. At build it is a by-product of Direction 1's lists, or of a 2% sample of rows (the check estimated W
from 6,000 to 20,000 rows).

### 4.5 The prize

At most the routing share: 1.16 to 1.5 times in time at 9.65M with 2,000-row clusters [measured share, leaves study,
not checked by this track], if the frontier and the entry together cost nothing; half of that is a fair expectation.
It grows with K. It is no prize at 1M, where the centres are 0.08 to 0.26 MB of a 23 to 64 MB read (chapter 6,
§6.11).

### 4.6 Prior art and the ruled-out chapter

**"A graph over the centres" was rejected** in `hierarchy/layered.md` §3 (chapter 6, §6.27) for four reasons: the
same factor as the tree; the key's spread term is not a metric a graph can be built on; under a visible set most
nodes are dead and must still be walked; no use to the exact queries. What differs: the prize was not measured then
and is now, at a K five times larger; the flow graph is not built on the key or on any metric, so the second reason
does not apply; the first reason stands, and the direction is worth pursuing only if the frontier beats one more tree
level; the third and fourth reasons stand unchanged. **The W matrix as an order failed in the check**: as a source of
votes it was within noise of the static order at its best weight (0.97 to 1.08) and down to 0.45 of it at larger
weights, because W[c, ·]
averages over all the rows of c while the static key already knows where in c the query points. I therefore do not
propose W for the order, which the brief suggested as a starting point; I propose it only to limit which centres are
scored. Section 0.4 gives the theory's verdict on navigability: in the worst case a navigable graph on K centres
needs degree about √K, 70 at K = 4,823, so greedy routing over it touches several hundred centres and has no proved
edge over a two-level tree.

### 4.7 Cheapest falsification

On one fit at the largest N available with 2,000-row clusters, three seeds, 1,000 held-out queries: (i) the number of
entries of a row of W above 1% and the pruned flow; (ii) the recall lost and the centres scored by the two-step
frontier in the replay, against the full order at equal rows. **Bar: at most 0.005 of recall lost at recall 0.95
while scoring under a fifth of the centres**, since the saving must exceed the 8 to 15% noise floor on a term that
is itself 14 to 34% of the query.

### 4.8 Other metrics

W and Proposition 4.2 are defined for any dissimilarity. Lemma 4.1 holds for Euclidean Voronoi cells and balls with
the same proof, and for inner product with unnormalised centres after the usual lift to one more dimension. It
fails for general metrics, where cells need not be convex.

### 4.9 Risks

OOD queries are near no row, so Proposition 4.2 gives no cover and the frontier can strand a query; a fallback to the
full scan when the frontier's best key is below the entry level's is needed and costs the saving. Under filters the
frontier walks clusters with no visible row, as the rejection said. The exact modes gain nothing, and above 4,096
clusters they already pay 11 to 20% on threshold queries for anchors (leaves study, §1), which this does not touch.

---

## Ranking, and what I would do first

1. **Direction 1, rows as routers.** It is the only one with a mechanism that changed the rows read in the check, it
   touches no layout and no guarantee, and one day on existing dumps decides it.
2. **Direction 2, the crossed tree model.** It is the mathematics of Direction 1. It should be worked only if §1.7
   passes, and then it is the piece most likely to become a theorem the chapters want: an order that changes the
   exponent.
3. **Direction 3, the co-location function.** Proposition 3.1 and the curve are cheap and worth having whatever else
   is done, because they split every measured gap into the part an order can close and the part it cannot. The design
   it points to, fine units addressed by lists, collides with two negative results and should wait.
4. **Direction 4, the flow graph for routing.** A bounded prize, real only at large K, with half the old objections
   standing.

**What I would do first.** The three measurements of §1.7 on the replay dumps, with 1,000 queries and three seeds: the
router's coverage against the static order's, the oracle replay, and the pair statistic for image and text queries.
They need the answer rows' nearest rows by brute force and nothing else. In the same pass I would record the
clairvoyant order's rows at each N of the scaling dumps (§2.7) and κ_co at the unit sizes on hand (§3.7), since both
come from the same arrays. If the coverage ratio is under 1.3 on in-distribution queries, Directions 1 and 2 stop and
only Proposition 3.1 and Proposition 2.3 are kept. If it passes, I would simulate model C against Conjecture 2.4
before anyone writes a line of the reader.

## Outside my lens

- **The gap to the clairvoyant order is not a constant.** By Proposition 2.3 the clairvoyant order's rows are bounded
  by k units at every N, while the measured read grows as N^v at a fixed leaf size. The "3 to 11 times" in the brief
  is the gap at 1M with 1,000 to 2,000-row units. At 1B with 2,000-row leaves it is of the order of 10 to 100 times in
  Model 6.11.1 [my arithmetic]. Every proposal in this phase that closes a share of the gap should say at which N.
- **A check of the tree law against the law of the read.** Model T gives v ≈ 1 − ϑ plus a slowly varying term, and
  both sides are measured in the notes (the fits' shares in chapter 6, §6.20; v in §6.11). I did not find them set
  side by side. If they disagree, Editor's query 29 has its answer.
- **A candidate for "what makes a good seed".** The leaves study asks whether some property of a partition predicts
  time to recall. κ_co, or its proxy the own-cluster share of a row's 10 nearest rows, is the footprint floor's
  only input and can be had from a sample of a few thousand rows a build. It is worth correlating with the rows read
  across the seeds already built.
- **Rows against bytes.** Comparisons with graph indexes in vectors read overstate the graphs' advantage over an
  index that drops most rows at 4 to 16 bytes. With the order gap closed, the remaining granularity gap in bytes may
  be small; nobody has computed it.
- **The conic bound of Proposition 1.4** is a sound certificate for the exact modes that needs only a rim per row. It
  failed in the check for the reason Proposition 1.3 gives. On near-duplicate corpora it might not, and it costs two
  bytes a row to find out.
