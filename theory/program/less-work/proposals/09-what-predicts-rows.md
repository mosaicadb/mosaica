# 09. What predicts rows read: the answer cell's key in the field of all cells' keys

25 November 2026. A theorist's proposal for the less-work track; not refereed, and no statement here has been read by
anyone but its author. Scripts and their outputs are in `../toys/p09/`; what was fixed before the held-out
arrangements were computed is `../toys/p09/PREREG.md`. Every count is of the gates' idealised reader (whole cells,
the cell's exact mean score as its key, exact search inside a read cell, the same number of cells for every query,
recall@10 as a mean over 1,000 test queries), not the library's.

**Question.** k-means maximises the share of variance that the cells explain. Measured: that share does not predict
the rows an approximate k-NN query reads. Which functional of a partition and of its key does, can a build compute it
without the test queries' answers, and can a partition be built to optimise it?

**The answer first.**

1. *The functional.* For a query q and one of its answers x, the cost is U(q, x) = Ḡ_q(a(q, x)): the **field** G_q,
   the law of all cells' keys for q weighted by their rows, evaluated at the **answer cell's key** a(q, x). Rows read
   at recall r are N times the r-quantile of U over (query, answer) pairs (known: proposal 01, Conjecture 1.5 (c);
   gate A, T3a′). What is new here is the structure of that quantity.
   (i) The share of score variance ϑ is exactly the slope of the least-squares line of a cell's key on a row's
   score, over all rows (Proposition 2.1). Rows depend on the same regression at the ten best rows of a million, 10
   standard deviations out on yahoo, where a line fitted to the bulk has no authority. Put another way: the share in
   the queries' metric uses the *marginal* law of the queries, and an answer's key depends on the law of a query
   *given its answer*.
   (ii) The answer cell's key is the answer's score times the row's own closeness to its centre, plus a term in the
   direction from the answer to the query (Identity 1.2). The mean of the first, **radial**, term over rows is the
   objective k-means maximises. So the plain k-means objective, 1 − SSE/N, is the first-order term of the right
   functional. It ranks every small-cell arrangement computed here and, with rank correlations of 0.89 to 1.00,
   the candidate partitions of §6.4; it is the share in the queries' metric that fails. (It does not rank seeds,
   which differ in it by 0.1 %.)
   (iii) Markov's inequality in exponential form gives ln U ≤ −Λ*_q(a), the Cramér rate of the answer cell's key in
   the field (Theorem 3.1). Its lower (1 − r)-quantile over build pairs, **Ξ_r**, is a smooth functional that a
   build computes from corpus rows used as queries; exp(−Ξ_r) bounds the share of rows read and is loose by a
   nearly constant factor of 6. With its converse (the information-spectrum form of the referee's Theorem U) it
   says what "variance is a bulk statement, rows are a tail event" means: the read is pinned between two *lower
   quantiles* of an information density, and the mutual information, of which the variance share is the Gaussian
   proxy, is that density's mean.
   (iv) **Field invariance** [measured]: at a fixed number of cells the field is the same for flat and nested
   cells to within 1 to 10 % in rows; for the shared codebook it moves by up to 22 %, in that codebook's favour.
   The whole difference between arrangements is in the answers' keys (§5.2). A partition does not choose its
   competitors.
2. *The three anomalies* (§5). The functional was fixed on yahoo at 125 rows a cell and then computed on
   arrangements not looked at (`PREREG.md`).
   - **Shared codebook** (yahoo and LAION, 31 and 125 rows; images and text): Ξ_0.9 on build pairs ranks free
     cells ahead in every case and predicts the ratio of rows at 0.85 to 0.92 of the measured 1.7 to 2.2, where ϑ
     ranks the three arrangements in exactly the reverse of their rows on LAION images.
   - **Flat against nested**: predicted 1.84 for a measured 1.57 on yahoo at 31 rows (1.92 for 1.59 with leave-out
     keys), 1.26 to 1.67 for 1.23 to 1.61 on LAION; ϑ differs by 0.005 on yahoo and has the wrong sign on LAION
     images. Over all eighteen pairs predicted over measured is 0.85 to 1.19 (bar fixed in advance: 1.35).
   - **Seeds: not explained.** No functional, mine or anyone's, ranks the ten seeds on both query kinds. With the
     mean key the seed effect is not reproducible between halves of the test queries; where it is (μ + ψσ), the tail
     functionals are themselves too noisy at 5,000 build queries, and the two bulk statistics with signal (ϑ on
     images, E ln U on text) each work on one kind only (§5.4).
3. *The objective* (§6). The bound of (iii) is the log loss of a Gibbs router, 𝒥. It is concave in the routing
   vectors and offsets (the fit of Vecchiato et al. 2024 on a fixed clustering), and over the cells it has a Lloyd
   step that provably does not decrease it (Proposition 6.1): each row goes to the cell whose routing vector best
   matches the mean of the queries the row answers, less a price on cells that are read often. In the Gaussian
   model its fixed point is the bottleneck metric. Built and counted, three seeds a corpus (§6.4):
   - **k-means in the queries' metric reads 1.2 to 3.6 times the rows of plain k-means in distribution, with a
     higher variance share (0.805 against 0.647 on LAION); k-means in the bottleneck metric reads 1.15 to 13
     times.** Fitted for OOD text they read 1.6 to 4.5 times. Both were recommendations on record, unbuilt.
   - The score-aware loss as a partition objective: −3 % on yahoo, +16 to +20 % on LAION.
   - k-means on rows smoothed over their neighbours (the mean-key form of 𝒥's cell step): **7 to 12 % fewer rows
     on yahoo, 2 to 6 % on LAION images (inside the seed noise), 4 to 8 % for OOD text**.
   - Fitting the key to 𝒥 on k-means' cells: 3 % on yahoo; on LAION images 42 to 58 % against the mean key, within
     4 to 18 % of the exact-spread key with no spread at query time. Nearly all of it is one offset per cell,
     0.98 correlated with the cell's squared radius: the fit rediscovers chapter 6's radius order.
   **Recommendation: keep k-means for the partition; fit the description (at least the offset) to 𝒥; use Ξ on build
   pairs to price any proposed arrangement or key before building it.** Predicted gain of a partition objective
   over k-means: 2 to 12 %, corpus-dependent; the one arm worth a build test is `smooth` at λ = 0.1 (T3, T4).
4. *What is known and what is new* is §8; *what I predicted wrongly* is §9. The mathematics is elementary
   throughout: identities, Markov's inequality, a two-line converse, and a convexity argument. Nothing here would
   stand as a theorem in its own right. The contribution is the decomposition, the field-invariance law, and
   measurements that decide between functionals and between objectives.

**How the parts fit.** §1 writes the cost of one pair exactly, as the field at the answer cell's key, and splits
that key. §2 says what the variance share is and why it is not that. §3 bounds the cost by a smooth rate and gives
the converse. §4 says what a build can compute. §5 tests the functionals on the three anomalies. §6 turns the
bound into an objective, proves its Lloyd step, and ranks it against the other candidates on data. §7 is the
protocol for an implementation agent. §8 and §9 say what is known and what failed.

**Map.**

| § | Question | Result | Status |
|---|---|---|---|
| 1 | What is the cost of one (query, answer) pair, exactly? | Identity 1.1 (field and answer key); Identity 1.2 (deficit, radial and directional parts; what k-means controls) | proved, unrefereed (identities) |
| 2 | What does the variance share measure? | Proposition 2.1 (ϑ is a bulk regression slope); Example 2.2 (ϑ near 1 with retention far below it); Proposition 2.3 (the retention ceiling of a cell of b rows) | proved, unrefereed |
| 3 | Which smooth functional bounds the read? | Theorem 3.1 (Chernoff bound, the Gibbs router, the information-spectrum converse); Corollary 3.2 (the Gaussian field gives back Conjecture 1.5's Z and the tree law); Model 3.3 (an exponential field) | proved, unrefereed; the model measured in §5.3 |
| 4 | What can a build estimate? | Ξ_r and N·M_r on corpus rows used as queries; the two-term decomposition | defined; measured in §5 |
| 5 | Do they explain the three anomalies? | prediction tests P-a, P-b, P-c | measured |
| 6 | An objective for the partition and for the cell's description | Proposition 6.1 (a Lloyd iteration that ascends the Gibbs objective); Identity 6.2 (smoothed rows); the candidates ranked on yahoo and LAION | proved, unrefereed; measured |
| 7 | Tests for an implementation agent | T1 to T6 with bars | |
| 8 | Known against new | | |
| 9 | Predictions of mine that failed, and limits | | |

**Reading done.** `theory/README.md`, `00-notation.md`; `06-approximate.md` (headings; §6.1 and §6.2 read; (6.8) and
Theorem 6.20.2 at their statements only);
`gates/small-cells/RESULTS.md` (all), `gates/A-static-floor/RESULTS.md` (all), `gates/cluster-law/RESULTS.md` (M1,
M2); `referee/referee-static-floor.md` §6 to §8; `proposals/01-cluster-geometry.md` §0 to §2;
`03-embedding-structure.md` D2 (headings and conjectures); `08-ruled-out.md` §8.4; `08-small-cells.md` (map and
tests); the gates' scripts `prep.py`, `small-cells/{common,fit_nested,fit_flat,compose,leaveout}.py`,
`A-static-floor/{accum,knn_sample,seeds10}.py`, `harness/fit_custom.py`. **Web**: the arXiv abstract pages and HTML
of Guo et al. (1908.10396, through ar5iv), Sun et al. (SOAR, 2404.00774) and Vecchiato et al. (2404.11731), each
through one fetch summarised by a small model, and one search for learned partitions. What each fetch established
is said where it is cited.

---

## 0. Setting and local symbols

Chapter 0's symbols hold: N unit rows in ℝⁿ, a query q, score s(x) = q·x, k = 10, μ_c = q·m_c, ϑ a share of
variance. A **partition** P has cells c with n_c rows, mass η_c = n_c/N and mean row m_c. A **key** is any real
function y_c(q) of a query and a cell that the reader can form before reading rows; the reader reads cells in
decreasing key. The **mean key** is y_c(q) = μ_c(q) = q·m_c. A **pair** is (q, x) with x one of the k answers of q;
probabilities and quantiles "over pairs" are over a query drawn from a query law and one of its answers drawn
uniformly. **Build pairs** are pairs whose queries a build has: corpus rows used as queries (each removed from its
own cell's mean and from its own answers), or a sample of training queries.

Local symbols (each is declared here and listed at the end):

- c(x): the cell of row x. a(q, x) = y_{c(x)}(q): the **answer cell's key**.
- G_q: the **field** of q, the law that gives mass η_c to the value y_c(q). Ḡ_q(t) = Σ_c η_c·1[y_c(q) ≥ t].
  ȳ_q and sd_q are its mean and standard deviation.
- U(q, x) = Ḡ_q(a(q, x)): the **out-ranking mass**, the mass of the cells whose key is at least the answer cell's,
  that cell included. M_r is the r-quantile of U over pairs (proposal 01's symbol).
- D(q, x) = q·(x − m_{c(x)}): the answer's **deficit**, the score its cell's mean loses.
- ϑ_q: the share of the variance of q·x over the rows that the cells explain. ϑ_q^ans: the answers' **retention**,
  defined in §2.
- Λ_q(β) = ln Σ_c η_c·exp(β·y_c(q)) for a **tilt** β ≥ 0: the cumulant generating function of the field.
  Λ*_q(t) = sup_{β ≥ 0} [βt − Λ_q(β)]: its **rate**. Ξ_r: the lower (1 − r)-quantile over pairs of Λ*_q(a(q, x)).
- P_β(c | q) = η_c·exp(β·y_c(q) − Λ_q(β)): the **Gibbs router**. ι_β(q, x) = ln(P_β(c(x) | q)/η_{c(x)}) = β·a − Λ_q(β):
  its **information density** at the pair.
- χ: the hazard rate of a field, −d ln Ḡ_q/dt, where a field is modelled as exponential (chapter 0 uses χ for the
  hazard of a query's scores over rows; here it is the hazard of the keys over cells, and is always called the
  field's).
- 𝒥: the Gibbs objective of §6. v_c, b_c: a cell's routing vector and offset. g_x: the sum of the build queries that
  row x answers; r_x their number.

Tags are the README's. A statement proved here is [proved, unrefereed]. A measurement names its dataset, size and
script; scripts are in `../toys/p09/`, their raw outputs in `../toys/p09/out/`.

---

## 1. The cost of one pair, exactly

This section writes the rows read as a functional of two objects, one that belongs to the query and all the cells,
and one that belongs to the answer and its own cell. Everything in it is an identity.

**Identity 1.1** (field and answer key). [proved, unrefereed: definitions] Fix a partition and a key. The reader
that, for each query, reads every cell c with Ḡ_q(y_c(q)) ≤ u reads at most N·u rows of each query and finds the
answer x of q exactly when U(q, x) ≤ u. So its recall is Pr[U ≤ u] over pairs, and the least mass at which it
reaches recall r is M_r. A reader that reads the same *number* m of cells for every query finds x exactly when at
most m cells have a key at least a(q, x); for cells of equal size the two readers coincide.

*Proof.* The cells with Ḡ_q(y_c) ≤ u are an initial segment of the order by decreasing key, of total mass at most u,
and c(x) is among them exactly when Ḡ_q(a(q, x)) = U(q, x) ≤ u. The second reader is the same statement with the
counting measure on cells in place of η. ∎

This is Proposition 1.1 of proposal 01 for the key as built, and M_r is that proposal's functional. Gate A measured
that N·M_r on held-out training pairs is within 0.86 to 1.14 of the test queries' rows [measured; gate A, T3a′], and
in every run of this proposal N·M_0.9 on the test pairs themselves is within 7 % of the fixed-count reader's rows
[measured; `out/run_*.log`, columns `rows@0.9` and `N*M_0.9`]. So the question "what predicts rows" is the question
"what controls the upper tail of U", and U has exactly two ingredients: the field G_q, which involves every cell
but not the answer, and the number a(q, x), which involves only the answer's own cell.

**Identity 1.2** (the deficit, its two parts, and what k-means controls). [proved, unrefereed: algebra] For the
mean key,

    a(q, x) = s(x) − D(q, x),        D(q, x) = q·(x − m_{c(x)}) = s(x) − (1/n_{c(x)})·Σ_{y ∈ c(x)} q·y.            (1.1)

The answer cell's key is the mean score of the answer's cellmates, and the deficit is what the answer's score
exceeds it by. Write q = s·x + √(1 − s²)·w with s = q·x and w a unit vector orthogonal to x. Then

    a(q, x) = s·(x·m_{c(x)}) + √(1 − s²)·(w·m_{c(x)}).                                                             (1.2)

The first term is **radial**: it depends on the row and its cell only. The second is **directional**: it depends on
where the query lies around its answer. For unit rows,

    Σ_x (1 − x·m_{c(x)}) = Σ_c n_c·(1 − ‖m_c‖²) = Σ_x ‖x − m_{c(x)}‖²,                                              (1.3)

so the mean of x·m_{c(x)} over all rows is 1 − SSE/N = Σ_c η_c‖m_c‖², the quantity Euclidean k-means maximises.

*Proof.* (1.1): m_c is the mean of the cell's rows. (1.2): substitute q and use w·x = 0. (1.3): Σ_{x ∈ c} x·m_c =
n_c‖m_c‖², and Σ_{x ∈ c} ‖x − m_c‖² = n_c − 2n_c‖m_c‖² + n_c‖m_c‖². ∎

*What it says.* **k-means maximises the mean of the radial part of the answer cell's key, for an answer drawn
uniformly from the rows.** It is the right objective exactly when (a) every row is equally likely to be an answer,
(b) the directional part averages out, that is, queries sit symmetrically around their answers relative to the
answers' centres, (c) the field does not move, and (d) the mean of the key, not its lower tail, sets the cost.
Statement (c) turns out to hold (§5.2). The others fail in a measured way: on yahoo at 125 rows a cell the answers'
keys average 0.349, of which the radial part is 0.261 and the directional part 0.088, a quarter of the key; the
answers are nearer their centres than rows at large (x·m_c 0.441 against 0.411); and in the hardest tenth of the
pairs the radial part is lower by 0.07 and the directional part by 0.10 (it is −0.01: for the hard pairs the query
does not lean towards the answer's centre at all). Over pairs ln U correlates −0.74 with the directional part and
−0.47 with the radial part. So *within* an arrangement the tail is set by the direction more than by the distance.
*Between* arrangements it is the other way: of the 0.053 by which the shared codebook's answer keys fall short of
flat cells', 0.038 is radial [measured; yahoo, seed 0, cells of 125 rows, 1,000 test queries; `split.py`,
`out/split_yahoo_125.txt`]. That is why k-means' own objective ranks arrangements (§5.1, §6.4) and still leaves the
hard pairs unexplained.

The deficit D is the quantity that Sun et al. (SOAR) call the quantised score error ⟨q, r⟩ and name as what makes a
partition miss a neighbour [cited: the paper's HTML read through one fetch; their Theorem 3.1 assumes queries
uniform on the sphere]. The field is the part they, and the score-aware loss of Guo et al., leave out (§8).

---

## 2. What the variance share measures

This section shows that the variance share is a regression slope over all rows, defines the quantity the read
depends on instead, and bounds it.

Fix a query q. Draw a row x uniformly and put S = q·x and A = q·m_{c(x)}, the score of the row and the mean key of
its cell. ϑ_q = Var(A)/Var(S), with both variances over the uniform row.

**Proposition 2.1** (ϑ is the slope of the bulk regression). [proved, unrefereed] E[S | c(x)] = A, so
Cov(S, A) = Var(A), and

    ϑ_q = Cov(S, A)/Var(S) = corr(S, A)².

That is, ϑ_q is the slope of the least-squares line of the cell's key on the row's score, both centred at ȳ_q:
the best linear prediction of a cell's centred key from one of its rows' centred score s is ϑ_q·(s − ȳ_q).

*Proof.* A is the mean of S over the cell, so E[S | c(x)] = A and
Cov(S, A) = E[(A − ȳ_q)·E[S − ȳ_q | c(x)]] = Var(A). The slope of the least-squares line of A on S is
Cov(S, A)/Var(S). ∎

The read depends on E[A | x is an answer], the same regression at the k best of N rows. Define the answers'
**retention**

    ϑ_q^ans = E[A − ȳ_q | x an answer of q] / E[S − ȳ_q | x an answer of q].

If (S, A) were jointly Gaussian the regression would be linear everywhere and ϑ_q^ans = ϑ_q; that is the tree model
of chapter 6 and the pair model of proposal 01, and in them the variance share is a sufficient statistic. Nothing
ties the two in general.

**Example 2.2** (a share near 1 with retention far below it; equal shares with different retention). [proved,
unrefereed: arithmetic] Let one query's scores have a continuous law, and let the cells be the K slices of equal
mass in the order of S. As K grows ϑ_q → 1. The answers lie in the top slice, whose key is the mean of the top N/K
scores, so ϑ_q^ans is the ratio of the centred mean of the top N/K scores to that of the top k. For scores with an
exponential law the mean of the top m of N exceeds the mean of all by ln(N/m) hazard units (to within 1/m), so with
N = 10⁶, k = 10 and 2,000 rows a cell ϑ_q^ans = ln 500/ln 10⁵ = 0.54, while ϑ_q is above 0.99 (the top slice, the
widest, has variance 1 in those units and mass 1/500). Conversely, merge all slices but the top one into cells that
each mix high and low slices: ϑ_q falls towards the top slice's own contribution, about 8 % ((ln 500)²/500), and
ϑ_q^ans does not move. ∎

**Proposition 2.3** (the retention ceiling). [proved, unrefereed] For any partition, any query and any answer x
whose cell has b rows, a(q, x) is at most the mean of the b best scores of q. So ϑ_q^ans is at most the ratio of
the centred mean of the best b scores to the centred mean of the best k, for cells of b ≥ k rows, whatever the
partition; for an exponential law of scores that is ln(N/b)/ln(N/k).

*Proof.* a(q, x) is the mean of b scores of distinct rows. ∎

The ceiling is attained by the clairvoyant cell, the b best rows. A partition's retention is then a product: the
ceiling, which only the cell size and the tail of the scores set, times how well the answer's cell resembles the
query's own b-neighbourhood. The second factor is what an objective can move. On yahoo the ceiling is 0.93 for
b = 31 and 0.86 for b = 100 [measured; the hundred best scores of each of 1,000 test queries; `extras.py`]; flat
cells of 31 rows retain 0.667, which is 0.71 of it, nested cells 0.69 and shared-codebook cells 0.61.

*Measured.* [measured; yahoo, seed 0, 1,000 test queries, exact means; `run_arr.py`, `summ.py`, `out/summ_yahoo.txt`]

| arrangement, rows a cell | ϑ (mean over queries) | answers' retention (mean over pairs of (a − ȳ_q)/(s − ȳ_q)) | rows at recall 0.9 |
|---|---|---|---|
| parents, 2,000 | 0.417 | 0.398 | 15,780 |
| shared codebook, 125 | 0.512 | 0.494 | 8,206 |
| nested, 125 | 0.532 | 0.562 | 4,850 |
| flat, 125 | 0.532 | 0.583 | 3,505 |
| shared codebook, 31 | 0.560 | 0.565 | 4,382 |
| nested, 31 | 0.588 | 0.642 | 2,368 |
| flat, 31 | 0.593 | 0.667 | 1,508 |

The answers stand 10 to 11 standard deviations of the field above its mean (the scores' law over rows is far from
normal), so the bulk slope is extrapolated a long way. Nested and flat cells retain more of an answer's score than
their bulk slope says (by 0.03 to 0.07), the shared codebook and the parents do not (−0.02 to +0.005); flat and
nested cells of 125 rows have the same ϑ to four digits and retention 0.583 against 0.562. The retention is a
statement about means; §3 gives the
functional for the tail.

---

## 3. The smooth functional: the rate of the answer cell's key in the field

U is a step function of the keys and its quantile is noisy. This section bounds it by a smooth quantity with a
gradient, and shows that the bound and the matching converse are both quantile statements about an information
density.

**Theorem 3.1** (Chernoff bound, Gibbs router, converse). [proved, unrefereed] Fix a partition and a key.

(a) For every pair and every β ≥ 0,

    ln U(q, x) ≤ Λ_q(β) − β·a(q, x) = −ι_β(q, x),        hence        ln U(q, x) ≤ −Λ*_q(a(q, x)).

(b) M_r ≤ exp(−Ξ_r), where Ξ_r = sup{ξ : Pr[Λ*_q(a) ≥ ξ] ≥ r} is the lower (1 − r)-quantile of the rate over pairs.
For every θ > 0 also M_r ≤ ((1 − r)⁻¹·E[U^θ])^(1/θ) ≤ ((1 − r)⁻¹·E exp(−θ·ι_β))^(1/θ).

(c) For every β, E ι_β ≤ I(C; Q) + KL(π‖η), the information of the referee's Theorem U (ii), with C = c(X), π the
answers' law on cells, and equality when P_β(· | q) is the true law of the answer's cell given q.

(d) Let ι*(q, c) = ln(P(c | q)/η_c) be the true information density, with P(c | q) the probability that an answer of
q lies in cell c. Every static rule on this partition (Theorem U's sense: any order, key or summary that does not
depend on the answer rows themselves), with recall r and mean share of rows Sh, satisfies, for every real γ,

    r ≤ e^γ·Sh + Pr[ι* > γ],        that is        Sh ≥ e^(−γ)·(Pr[ι* ≤ γ] − (1 − r)).

*Proof.* (a) Ḡ_q(a) is the G_q-mass of {y ≥ a}. By Markov's inequality for exp(βy),
Ḡ_q(a) ≤ e^(−βa)·∫e^(βy) dG_q(y) = exp(Λ_q(β) − βa). The right side is exp(−ι_β) by the definition of P_β.
Take the infimum over β.
(b) On the event {Λ*_q(a) ≥ ξ}, U ≤ e^(−ξ) by (a). If that event has probability at least r, then Pr[U ≤ e^(−ξ)] ≥ r
and M_r ≤ e^(−ξ). For the moment form, Pr[U > u] ≤ E[U^θ]/u^θ, which is at most 1 − r at
u = ((1 − r)⁻¹E[U^θ])^(1/θ); and U^θ ≤ exp(−θι_β) by (a).
(c) For each q, Σ_c P(c | q)·ln(P_β(c | q)/η_c) = KL(P(· | q)‖η) − KL(P(· | q)‖P_β(· | q)) ≤ KL(P(· | q)‖η), and the
mean over q of KL(P(· | q)‖η) is I(C; Q) + KL(π‖η) (the identity in the proof of Theorem U (ii)).
(d) In Theorem U's notation the rule is a function g(c, q) into [0, 1] with r = ∫g dP₁ and Sh = ∫g dP₀, where
dP₁/dP₀ = e^(ι*). On {ι* ≤ γ}, dP₁ ≤ e^γ dP₀. So r = ∫g·1[ι* ≤ γ] dP₁ + ∫g·1[ι* > γ] dP₁ ≤ e^γ·Sh + P₁[ι* > γ]. ∎

*What it says.* By (b) with the best key, and by (d): for every ε > 0,

    ε·exp(−q_{1−r+ε}(ι*)) ≤ (least share at recall r) ≤ exp(−q_{1−r}(ι*)),

where q_p is the lower p-quantile over pairs (take γ = q_{1−r+ε}(ι*) in (d); take the key ι* and β = 1 in (a)). **The
read is set by the lower tail of the information density, between its (1 − r)- and (1 − r + ε)-quantiles.** The
mutual information of Theorem U (ii) is the *mean* of ι*, and in a Gaussian model that mean is a function of shares
of variance alone (−½ ln(1 − ρ_i²) summed over the canonical directions a partition resolves). Two arrangements with
the same mean and different lower tails read different
numbers of rows. That is the precise form of the gate's sentence "variance share is a statement about all cells;
rows depend on whether the answers' cell stands out".

For the key as built, ι_β replaces ι* in the upper bound, and (c) says its mean cannot exceed the mean of ι*: a key
is good to the extent that its Gibbs router's information density has a high lower quantile.

*How loose.* On every arrangement, query set and recall computed here (13 arrangements of two corpora, test and
build queries, recall 0.9 and 0.95) exp(−Ξ_r) is 4.7 to 7.7 times M_r [measured; `out/summ_*.txt`]. The bound is
loose by a nearly constant factor of about 6, which is why differences of Ξ predict ratios of rows (§5.1) and why
N·exp(−Ξ_r)/6 is within a factor 1.3 of the rows themselves [fitted constant].

(a) is Markov's inequality, and in the form "the rank of the right class is at most the reciprocal of its softmax
probability" it is folklore. (d) is the information-spectrum converse for a binary test [cited, unchecked: the
Verdú–Han lemma; in the form used here, Polyanskiy, Poor and Verdú 2010, from memory]. Neither is new mathematics;
I have not seen them applied to a partition index.

**Corollary 3.2** (the Gaussian field gives back the known law). [proved, unrefereed: substitution] If G_q is
normal with mean ȳ_q and variance sd_q², then Λ*_q(a) = Z²/2 with Z = (a − ȳ_q)/sd_q, the standardised key of
proposal 01's Conjecture 1.5; the exact value is U = Φ̄(Z). If moreover (S, A) is jointly normal, then for an answer
at height z in units of the scores' spread, Z is normal with mean √ϑ·z and variance 1 − ϑ, which is the tree law
(6.8) and Law (1.2).

Gate A refuted that two-number form (the keys' law over cells is heavy-tailed; the predictions miss by factors of
0.15 to 3). The rate Λ* is what replaces Z²/2 when the field is whatever it is: it needs no model of the field,
only the field.

**Model 3.3** (an exponential field). [model] Suppose that over the range of the answers' keys every field has
Ḡ_q(t) = Ḡ_q(t₀)·exp(−χ·(t − t₀)). Then for two arrangements A and B with the same field,

    ln(rows_A/rows_B) at recall r = χ·(a^B_(1−r) − a^A_(1−r)),

with a_(1−r) the lower (1 − r)-quantile of the answers' keys: **each unit of key an arrangement loses in the lower
tail of its answers' keys costs a factor e^χ in rows.** The rate is then linear in a, not quadratic. §5.3 measures
χ: the model holds locally on yahoo and not on LAION, where the field's tail is heavier than exponential.

---

## 4. What a build can estimate

Everything above is a functional of pairs. A build has pairs without any test query: corpus rows used as queries,
with their exact or approximate nearest rows, for in-distribution queries; a sample of training queries otherwise.
Two estimates follow, and one decomposition.

- **N·M_r on build pairs**: the r-quantile of U. Known (proposal 01; gate A T3a′). A quantile of a heavy-tailed
  variable: with 1,000 queries its sampling error is of the size of the seed effect (§5.4).
- **Ξ_r on build pairs**: the lower (1 − r)-quantile of the rate Λ*_q(a), with the supremum taken over a grid of 61
  tilts (β = 0, 4, …, 240 per unit of score), which can only lower it, so the bound stands. New here.
  Prediction rule, fixed in `PREREG.md`: arrangements of one corpus at one cell count rank in rows as they rank in
  −Ξ_r, and rows_A/rows_B ≈ exp(Ξ_r(B) − Ξ_r(A)).
- **The two-term decomposition**: for arrangements A and B and the same pairs, evaluate the field of one at the
  answer keys of the other, U^{AB} = Ḡ_q^A(a^B). Then

      ln(M_r^{BB}/M_r^{AA}) = ln(M_r^{BB}/M_r^{AB}) + ln(M_r^{AB}/M_r^{AA}),

  the first term the change of field at B's keys and the second the change of answer keys in A's field. This needs
  the two arrangements to have comparable cells (the same count), which is the comparison each anomaly makes.

A corpus row used as a query must leave its own cell's mean, or a 31-row cell's key carries 1/31 of q·q = 1. With
that correction the cost is one pass for the cells' means and K·n multiply-adds a build query, plus a sort of K
keys and the 61 tilts: for 5,000 build queries at K = 32,240 and n = 512, three to four minutes on one shared core
[measured; `out/run_laion_31_s0.log`], and seconds at K = 500. The neighbours of 5,000 rows by
exhaustive search are 5,000·N·n, two minutes at N = 10⁶. Leave-out keys (the small-cells gate's S3) are formed the
same way from the build pairs' own answer scores.

---

## 5. The three anomalies

One section per anomaly, then the field. The development data, seen while the functionals were chosen, was yahoo,
seed 0, at 125 rows a cell. Everything else in §5.1 and §5.2 was computed after `PREREG.md` fixed the functional
Ξ_r, the prediction rule exp(ΔΞ) and the bar (rank right, ratio within a factor 1.35). The arrangements are the
small-cells gate's: **flat** cells (k-means at K = N/size), **nested** cells (k-means inside each 2,000-row parent)
and **shared-codebook** cells (`add`, raw basis, G = 9 on yahoo and 8 on LAION, rebuilt by the gate's procedure with
other random draws; the key is the exact mean of the composed cells, the gate's "exact mean, same cells"). Test
rows reproduce the gate's wherever both exist (flat and nested: to the row; shared codebook: 8,206 against 7,924 at
125 rows on yahoo, 4,382 against 4,371 at 31).

### 5.1 Shared codebook, and flat against nested: the prediction tests P-a and P-b

[measured; yahoo 677,305 × 384 and LAION 999,448 × 512, seed 0, 1,000 test queries a kind; build pairs: 5,000 corpus
rows as queries (gate A's `sample_nn.npz`), for LAION text 5,000 training captions; mean key, exact means;
`run_arr.py`, `tables.py`, `anomalies.py`, `out/tables_5_1.md`, `out/anomalies.csv`]

| corpus, queries, rows a cell | arrangement | ϑ (queries' metric) | isotropic share Σ_c η_c‖m_c‖² | answers' retention | Ξ_0.9 on build pairs | test rows at recall 0.9 |
|---|---|---|---|---|---|---|
| yahoo, 125 (development) | flat / nested / shared | 0.532 / 0.532 / 0.512 | 0.411 / 0.397 / 0.354 | 0.583 / 0.562 / 0.494 | 3.62 / 3.13 / 2.69 | 3,505 / 4,850 / 8,206 |
| yahoo, 31 | flat / nested / shared | 0.593 / 0.588 / 0.559 | 0.482 / 0.463 / 0.413 | 0.667 / 0.642 / 0.565 | 4.43 / 3.82 / 3.28 | 1,508 / 2,368 / 4,382 |
| LAION image, 31 | flat / nested / shared | 0.760 / 0.768 / **0.770** | 0.723 / 0.716 / 0.683 | 0.725 / 0.714 / 0.645 | 4.38 / 4.01 / 3.37 | 1,987 / 2,672 / 5,962 |
| LAION image, 125 | flat / nested / shared | 0.718 / 0.734 / **0.754** | 0.684 / 0.683 / 0.657 | 0.652 / 0.655 / 0.597 | 3.55 / 3.32 / 2.87 | 4,372 / 5,396 / 9,695 |
| LAION text (OOD), 31 | flat / nested / shared | 0.603 / 0.600 / 0.559 | as image | 0.620 / 0.596 / 0.495 | 3.08 / 2.56 / 1.91 | 6,941 / 11,183 / 23,881 |
| LAION text (OOD), 125 | flat / nested / shared | 0.543 / 0.549 / 0.523 | as image | 0.537 / 0.528 / 0.440 | 2.23 / 1.98 / 1.45 | 16,275 / 20,843 / 40,915 |

Ratios of test rows at recall 0.9, measured, then predicted from build pairs by exp(ΔΞ_0.9), then by the ratio of
N·M_0.9 (in brackets the same at recall 0.95):

| corpus, queries, rows a cell | shared over nested: measured / Ξ / N·M | nested over flat: measured / Ξ / N·M |
|---|---|---|
| yahoo, 125 (development) | 1.69 / 1.54 / 1.64 (1.51 / 1.40 / 1.48) | 1.38 / 1.65 / 1.61 (1.32 / 1.62 / 1.67) |
| yahoo, 31 | 1.85 / 1.71 / 1.82 (1.75 / 1.50 / 1.60) | 1.57 / 1.84 / 1.78 (1.67 / 1.94 / 1.89) |
| LAION image, 31 | 2.23 / 1.89 / 2.02 (1.88 / 1.69 / 1.87) | 1.34 / 1.45 / 1.40 (1.51 / 1.47 / 1.46) |
| LAION image, 125 | 1.80 / 1.56 / 1.72 (1.79 / 1.49 / 1.63) | 1.23 / 1.26 / 1.21 (1.33 / 1.20 / 1.22) |
| LAION text, 31 | 2.14 / 1.92 / 2.21 (1.87 / 1.61 / 1.91) | 1.61 / 1.67 / 1.69 (1.68 / 1.55 / 1.67) |
| LAION text, 125 | 1.96 / 1.69 / 1.94 (1.87 / 1.42 / 1.69) | 1.28 / 1.29 / 1.35 (1.28 / 1.25 / 1.36) |

**Verdicts against `PREREG.md`.**

- **P-a (shared codebook): passed.** On LAION images the shared-codebook cells explain more score variance than
  the free cells (0.770 against 0.768 at 31 rows, 0.754 against 0.734 at 125) and read 2.23 and 1.80 times their
  rows; ϑ puts the three arrangements in exactly the reverse of their order in rows, at both sizes. Ξ_0.9 on build
  pairs ranks them correctly in all six cells and predicts the ratio at 0.85 to 0.92 of the measured one (bar:
  within a factor 1.35; it under-predicts the shared codebook's loss by 8 to 15 % everywhere).
- **P-b (flat against nested): passed.** On yahoo at 31 rows ϑ differs by 0.005 between flat and nested (bar: under
  0.01; at 125 rows it is the same to four digits) and the rows by 1.57; on LAION images ϑ ranks nested *ahead* of
  flat at both sizes (0.768 against 0.760; 0.734 against 0.718) while nested reads 1.34 and 1.23 times flat's rows.
  Ξ_0.9 ranks flat ahead in all six cells; predicted over measured is 1.01 to 1.19. With the gate's leave-out keys
  the same holds (measured 1.59 on yahoo at 31 rows, predicted 1.92; all twelve leave-out cells between 0.81 and
  1.21; `out/anomalies.csv`).
- Over the twelve pre-stated comparisons and the six of shared against flat, exact keys: predicted over measured
  is 0.85 to 1.19 at recall 0.9 and 0.74 to 1.23 at 0.95. N·M_r, the known functional, does as well or a little
  better (0.88 to 1.18 at 0.9). So the smooth bound loses nothing that matters against the quantity it bounds, on
  differences of 1.2 to 3.4 times. In absolute value it is loose: N·exp(−Ξ_0.9) is 5.5 to 7.6 times N·M_0.9 on
  these arrangements and build pairs; it is the *differences* of Ξ that carry over.
- The over-prediction of flat's advantage on yahoo (1.17 to 1.25) is in the build pairs, not in Ξ: N·M_r on the
  same pairs over-predicts by as much. Corpus rows used as queries sit inside the cells that were fitted to them
  (flat cells are fitted on a sample that holds 30 to 65 % of the rows), and removing a row from its own cell's
  mean does not remove it from the fit. T1 asks for build queries held out of the fit.
- **The plain k-means objective ranks every triple.** The isotropic share Σ_c η_c‖m_c‖² = 1 − SSE/N orders flat,
  nested and shared as their rows order them in all four (corpus, size) cases, including LAION images. By Identity
  1.2 it is the mean radial part of the answers' keys. So the measured statement "explained variance does not
  predict rows" is about the share of *score* variance in the *queries'* metric, tr(B_P Σ_qq)/tr(T Σ_qq); the share
  in the rows' own metric, which is what k-means maximises, does rank these arrangements. Weighting by the queries'
  second moment made the predictor worse (and §6.4: building for it reads 1.2 to 3.6 times the rows). The reason is in
  §2: Σ_qq describes how a random query scores a random row, the bulk; an answer's key depends on the law of a
  query *given its answer*, which is centred near s·x whatever Σ_qq is.

*A description is a key, and the functional prices it too* [measured; yahoo, seed 0; `extras.py`,
`out/extras_yahoo_*.txt`]. For the shared-codebook cells with the composed key q·(m_parent + w_j) in place of the
cells' exact means, test rows rise by 1.25 at 125 rows and 1.52 at 31 (recall 0.9; 1.21 and 1.43 at 0.95); from build
pairs exp(ΔΞ) predicts 1.24 and 1.50 (1.18 and 1.46). The gate's 1.29 at 125 rows is the same comparison with its
draws.

### 5.2 Where the difference sits: field invariance

For two arrangements and the same test pairs, N·M_0.9 with the field of one and the answers' keys of the other
(§4). [measured; `decomp.py`, `out/decomp.txt`; seed 0, 1,000 test queries, exact means]

| corpus, queries, rows a cell | pair A, B | field A keys A | field B keys A | field A keys B | field B keys B | cells A, B |
|---|---|---|---|---|---|---|
| yahoo, 125 | nested, flat | 4,935 | 4,728 | 3,577 | 3,540 | 5,423, 5,418 |
| yahoo, 31 | nested, flat | 2,369 | 2,331 | 1,477 | 1,500 | 21,852, 21,849 |
| LAION image, 31 | nested, flat | 2,555 | 2,517 | 1,961 | 1,923 | 32,239, 32,240 |
| LAION text, 31 | nested, flat | 10,890 | 11,080 | 6,391 | 6,694 | 32,239, 32,240 |
| LAION image, 125 | nested, flat | 5,537 | 4,979 | 4,809 | 4,527 | 7,992, 7,996 |
| yahoo, 125 | nested, shared | 4,935 | 4,355 | 8,869 | 8,155 | 5,423, 5,412 |
| yahoo, 31 | nested, shared | 2,369 | 1,990 | 4,646 | 4,191 | 21,852, 21,135 |
| LAION image, 31 | nested, shared | 2,555 | 2,318 | 6,138 | 5,756 | 32,239, 24,274 |
| LAION image, 125 | nested, shared | 5,537 | 5,365 | 9,995 | 9,952 | 7,992, 6,990 |
| LAION text, 31 | nested, shared | 10,890 | 8,485 | 27,313 | 23,469 | 32,239, 24,274 |

- Between flat and nested cells, swapping the field changes the count by 1 to 5 % (yahoo at both sizes, LAION at
  31 rows) and by 6 to 10 % on LAION images at 125 rows; swapping the answers' keys reproduces the ratio.
- Between nested and shared-codebook cells the field moves by 0.4 to 22 %, **in the shared codebook's favour**: it
  has up to a quarter fewer non-empty cells, of more unequal size, so less mass stands at high keys. Its answers'
  keys cost it a factor 1.8 to 2.5 in the same field. The field explains no part of the anomaly; it hides up to a
  fifth of it.
- **Claim 4 of `PREREG.md`** (a field swap changes N·M_0.9 by at most 15 %): holds in 18 of the 20 swaps above and
  fails in two (nested keys in the shared codebook's field: 16 % on yahoo at 31 rows, 22 % on LAION text at 31
  rows), both with the shared codebook, whose cell count is not the nested cells'. At equal cell count it holds
  with room.

So, to the accuracy that matters here, **a partition does not choose its competitors; it chooses its answers'
keys.** This is why the variance share misleads: a share is a statement about the field's spread and the bulk slope
together, and the field is the part that does not differ.

### 5.3 The field's shape

[measured; `field.py`, `out/field_yahoo.txt`, `out/field_laion.txt`; pairs with U between 3 cells' mass and 0.2]
Regressing ln U on the answer cell's standardised key Z = (a − ȳ_q)/sd_q over pairs, the slope (the field's hazard
per standard deviation of the field) is 1.1 to 1.25 at the lower decile of Z on yahoo and 1.8 to 2.35 on LAION, and
falls to 0.04 to 0.5 at the upper decile. A normal field would have a hazard that *rises* with Z, from 3 to 6 over
the same range. So the field's upper tail is heavier than exponential, the rate Λ* grows more slowly than linearly
in the key, and Model 3.3 holds only locally: with the hazard at the lower decile it gives the ratio of rows
between flat, nested and shared cells on yahoo within 9 % (for example 0.024 of key × 19 per unit = 0.47 nats,
1.60, against 1.58 measured for nested over flat at 31 rows), and misses on LAION by factors 1.4 to 1.7 either way.
A single hazard is not the description; the functional must carry the whole field, as U and Λ* do.

### 5.4 Seeds

The gate's table: ten k-means seeds on LAION at 2,000 rows a cluster, rows varying with a standard deviation of
3.5 %. `seeds.py` recomputes the ten partitions' rows (they reproduce gate A's to the row) and adds two things:
the rows on each half of the 1,000 test queries, and the build-time functionals on 5,000 build queries, on each
half of those as well. [measured; LAION, 2,000 rows a cluster, ten seeds; `seeds.py`, `seeds_tab.py`,
`seeds_rel.py`, `seeds_ret.py`; `out/seeds_tab.txt`, `out/seeds_rel.txt`, `out/seeds_ret.txt`]

| queries, key, recall | sd of rows over seeds | split-half Spearman of the seed effect (queries 0–499 against 500–999) | reliability of the full set (Spearman–Brown on the logs) |
|---|---|---|---|
| image, μ, 0.9 / 0.95 | 3.9 % / 4.9 % | −0.14 / −0.36 | 0.03 / below 0 |
| image, μ + ψσ, 0.9 / 0.95 | 3.2 % / 3.7 % | +0.35 / +0.54 | 0.59 / 0.65 |
| text, μ, 0.9 / 0.95 | 3.9 % / 4.1 % | +0.10 / −0.08 | 0.57 / about 0 |
| text, μ + ψσ, 0.9 / 0.95 | 4.1 % / 3.8 % | +0.81 / +0.87 | 0.94 / 0.87 |

Spearman correlation with the test rows across the ten seeds, signed so that a positive value is the right
direction (key and recall in the order μ 0.9, μ 0.95, μ + ψσ 0.9, μ + ψσ 0.95; for μ + ψσ the rows use the best ψ
of gate A's grid on the test queries, as gate A does, and the functionals the best ψ on the build pairs):

| functional (build queries only unless said) | image | text |
|---|---|---|
| Ξ_r, same key | −0.18, +0.07, −0.15, +0.25 | +0.07, −0.18, −0.07, −0.52 |
| N·M_r, same key | −0.05, +0.39, −0.08, −0.01 | +0.45, −0.18, +0.02, −0.49 |
| E ln U, same key (the mean, not a quantile) | +0.04, −0.19, +0.38, −0.18 | +0.33, +0.44, +0.70, +0.84 |
| ϑ, queries' metric | +0.77, +0.82, +0.37, +0.83 | +0.12, +0.31, +0.27, +0.24 |
| isotropic share (the k-means objective) | −0.03, −0.19, +0.04, −0.26 | +0.48, +0.39, +0.59, +0.55 |
| answers' retention, mean key | +0.32, −0.01, +0.36, +0.25 | +0.50, +0.37, +0.68, +0.67 |

**Verdict on P-c: the functional fails here, and so does every other.** What I predicted: a low ceiling, and the
right sign for Ξ_r and N·M_r on both query kinds. What was found:

- With the mean key the seed effect is not reproducible: the two halves of the test queries rank the ten seeds
  independently (Spearman −0.36 to +0.10; by the Pearson correlation of the logs three of the four cells are at or
  below zero and one, text at recall 0.9, is at 0.40). The 4 to 5 % spread of rows across seeds with that key is which
  hard
  queries a seed happens to serve badly, not a property of the seed. With μ + ψσ the seeds do differ: reliability
  0.6 on images and 0.9 on text. So the ceiling is low for one key and not for the other; that half of the
  prediction was wrong.
- Ξ_r and N·M_r have no consistent sign, and in the one cell where the seed effect is most reliable (text, μ + ψσ,
  recall 0.95) both have the wrong sign (−0.5). The cause is measured: **the tail functionals are themselves not
  reproducible across seeds at this sample size**. Computed on two disjoint halves of the build queries (2,500
  each), Ξ_0.95 with the mean key correlates −0.28 (images) and −0.10 (text) between halves across the ten seeds,
  N·M_0.95 −0.45 and −0.20. A lower quantile over a few thousand heavy-tailed pairs has a sampling error as large
  as a 3 to 4 % seed effect. With μ + ψσ Ξ_0.95 is moderately reproducible (0.65 on images, 0.44 on text), so
  there its wrong sign (p = 0.13) is not explained by noise alone, and I have no account of it. The mean
  functionals are reproducible (E ln U: 0.47 to 0.77 between halves) and are bulk statements again.
- No functional ranks the seeds on both query kinds. ϑ in the queries' metric does on images (0.37 to 0.83, and
  0.70 to 0.75 against each half of the test queries with μ + ψσ, so the two halves agree) and does not on text; E ln U
  on build pairs does on text with μ + ψσ (0.70 and 0.84; 0.77 and 0.79 against each half) and not on images. The
  answers' mean retention on build pairs is the only one with the right sign in seven of eight cells, at
  correlations of 0.25 to 0.68 where the effect is reliable.

*Reading.* Seeds are one family of arrangements, statistically alike, differing by a few tenths of a per cent in
every share. Within
such a family a bulk statistic measured without noise can track a small effect that a tail quantile cannot
resolve, and ϑ's success on images is of that kind: it is a valid local proxy within k-means optima and an invalid
one between kinds of arrangement, where §5.1 shows it reversing and §6.4 shows that maximising it costs 1.2 to 3.6
times the rows. The honest summary of the third anomaly is that **a 3.5 % effect is below what any tail functional
estimated from 5,000 build queries can see, and with the mean key it is below what 1,000 test queries can see.**
T6 says what would decide it. Choosing a seed by any functional on record should not be built: the best seed of
ten is worth 4 to 5 % at most (gate A), and the two functionals with signal disagree by query kind.

---

## 6. An objective for the partition, and for a cell's description

This section turns the bound of Theorem 3.1 into an objective, proves that a Lloyd-type iteration ascends it, says
what it costs at build, and ranks it against the other candidates on real data.

### 6.1 The Gibbs objective and its two steps

Let the key be linear with an offset, y_c(q) = q·v_c + b_c, with a **routing vector** v_c and offset b_c per cell
(the tilt β is absorbed in their scale; the mean key is v_c = β·m_c, b_c = 0). For build pairs (q_i, x_i), i = 1..P,
with build queries 𝒬, put

    𝒥(c, V, b) = (1/P)·Σ_i [q_i·v_{c(x_i)} + b_{c(x_i)}] − (1/|𝒬|)·Σ_{q ∈ 𝒬} ln Σ_c η_c·exp(q·v_c + b_c).

𝒥 is the mean information density E ι of the Gibbs router of Theorem 3.1, and minus the softmax cross-entropy of
"which cell holds an answer of q" measured against the cells' masses. For a row x let g_x be the sum of the build
queries it answers and r_x their number, and for a cell let

    π_c = (1/|𝒬|)·Σ_q exp(q·v_c + b_c) / Σ_{c′} η_{c′}·exp(q·v_{c′} + b_{c′}) = E_q[P(c | q)]/η_c,

the cell's **read ratio**: how often the router reads it, per unit of its mass.

**Proposition 6.1** (a Lloyd iteration for 𝒥). [proved, unrefereed]

(i) For every pair, ln U ≤ −ι; so E ln U ≤ −𝒥 and M_r ≤ exp(−q_{1−r}(ι)), with U the out-ranking mass under the
key q·v_c + b_c.

(ii) For fixed cells 𝒥 is concave in (V, b).

(iii) For fixed (V, b), move every row x to a cell

    c′(x) ∈ argmax_c [ (g_x·v_c + r_x·b_c)/P − π_c/N ],

with π computed before the move. Then 𝒥 does not decrease.

(iv) 𝒥 ≤ ln N. So alternating a maximisation (or any ascent) in (V, b) with step (iii) converges in value.

*Proof.* (i) is Theorem 3.1 (a), (b) at β = 1 for this key. (ii) The first sum is linear in (V, b); each
ln Σ_c η_c exp(q·v_c + b_c) is a log-sum-exp of affine functions, which is convex. (iii) The first sum equals
(1/P)·Σ_x [g_x·v_{c(x)} + r_x·b_{c(x)}], a sum over rows in which row x's term depends on its own cell only. The
second term depends on the cells through the masses η alone: it is f(η) = −E_q ln(Σ_c η_c·u_c(q)) with
u_c(q) = exp(q·v_c + b_c) > 0. Minus the logarithm of a positive linear function is convex, so f is convex and
f(η′) ≥ f(η) + ∇f(η)·(η′ − η), with ∂f/∂η_c = −E_q[u_c(q)/Σ_{c′} η_{c′}u_{c′}(q)] = −π_c. A reassignment c → c′
changes η by (1/N)·Σ_x (e_{c′(x)} − e_{c(x)}), with e_c the unit vector of cell c. Hence

    𝒥(c′) − 𝒥(c) ≥ Σ_x { [(g_x·v_{c′(x)} + r_x·b_{c′(x)})/P − π_{c′(x)}/N] − [(g_x·v_{c(x)} + r_x·b_{c(x)})/P − π_{c(x)}/N] },

and the rule makes every summand non-negative. (iv) By (i), ι ≤ −ln U, and U ≥ η_{c(x)} ≥ 1/N. ∎

*Reading the cell step.* Multiply the rule by N. With the row's propensity h_x = r_x·N/P (its number of build queries
over the mean number a row) and ḡ_x = g_x/r_x the mean of the queries it answers, it reads

    c′(x) ∈ argmax_c [ h_x·(ḡ_x·v_c + b_c) − π_c ].

A row goes to the cell whose routing vector best matches **the mean of the queries the row answers**, weighted by
how often it is an answer, less the cell's read ratio. This is condition 2 of proposal 01's Proposition 2.1
(Problem V: "a(x)·𝒬_x(R_c) − λ·P_Q(R_c)") with the Gibbs router's log-lift in place of hard read regions; here the
router is explicit, the (V, b) step is a concave problem, and the cell step is proved monotone for the batch move.
When the router is calibrated (E_q P(c | q) = η_c) every π_c is 1 and the price drops out. A row that answers no
build query has h_x = 0 and goes to the least-read cell: with a finite sample of build queries that is noise, and a
build must regularise it, for instance by giving every row itself as a build query with a small weight.

*The Gaussian case is the bottleneck metric* [sketch: gap named]. For a jointly Gaussian pair, ḡ_x = E[Q | X = x] =
Σ_QX·Σ_X⁻¹·x, and for cells whose queries are Gaussian with a common covariance Σ_{Q|C} the maximiser of (ii) is the
linear discriminant, v_c = Σ_{Q|C}⁻¹·E[Q | C = c]. The cell step is then nearest-centre in the metric of Σ_{Q|C}⁻¹
after the map x ↦ Σ_QX·Σ_X⁻¹·x, which for small cells (Σ_{Q|C} → Σ_{Q|X}) is the referee's
x ↦ Σ_{Q|X}^(−½)·Σ_QX·Σ_X⁻¹·x. *The gap*: the common-covariance assumption, which hard cells do not satisfy; it is
the gap of proposal 01's Sketch 2.2. So the bottleneck metric is 𝒥's fixed point in the Gaussian model, and 𝒥 is
what replaces it when the model fails: the regression is replaced by the empirical mean of the queries a row
answers, and the noise metric by the fitted router.

**Identity 6.2** (the mean answer key, and the smoothed rows). [proved, unrefereed: algebra] For the mean key and
unit rows, the sum of the answer cells' keys over build pairs is Σ_i q_i·m_{c(x_i)} = Σ_c n_c·ḡ_c·m_c, with ḡ_c the
mean of g_x over the cell's rows. And for any λ > 0, the objective of Euclidean k-means on the vectors
z_x = x + λ·g_x, the quantity each Lloyd pass does not decrease, is

    Σ_c n_c·‖m_c + λ·ḡ_c‖² = Σ_c n_c·‖m_c‖² + 2λ·Σ_c n_c·ḡ_c·m_c + λ²·Σ_c n_c·‖ḡ_c‖².

The first term is N times the mean radial key of Identity 1.2, k-means' own objective; the second is 2λ times the
summed answer keys; the third rewards cells whose rows answer the same queries.

*Proof.* Σ_i q_i·m_{c(x_i)} = Σ_x g_x·m_{c(x)} = Σ_c m_c·Σ_{x ∈ c} g_x. k-means on z minimises
Σ_x ‖z_x‖² − Σ_c n_c‖z̄_c‖², and z̄_c = m_c + λḡ_c. ∎

So "k-means on rows smoothed over the queries they answer" is the mean-key form of the same objective: it trades
the radial part of the answers' keys against their directional part at a rate λ. In distribution a row's own
nearest rows stand in for the queries it answers, and z_x is the row plus λ times the sum of its ten neighbours
(candidate `smooth` below, at λ = 0.1, 0.3 and 1; the candidate normalises z_x and runs the build's spherical
k-means, so the identity describes it only up to that normalisation).

### 6.2 The cell's description is the (V, b) step

A cell's compact description, for routing, is its key. Given the cells, Proposition 6.1 (ii) says what to fit: the
routing vectors and offsets that maximise 𝒥 within whatever family the storage allows. Three cases.

- *A free vector per cell* (n bytes at 8 bits): softmax regression on build pairs, started at the cells' means. This
  is the fit of Vecchiato et al. (2024), with the answers' cells of all k answers as labels and the cells' masses
  as the prior.
- *A composed key* (the small-cells gate's shared codebook, v_cell = v_parent + w_j): 𝒥 is still concave in the
  parents' vectors and the codewords jointly, so the codebook can be fitted to 𝒥 instead of to the residuals'
  Euclidean distortion. The gate fitted it to distortion and lost a factor 1.25 to 1.5 in rows to the key alone
  (§5.1, last paragraph); how much of that a 𝒥-fitted codebook recovers is not measured.
- *A coded sub-centre* (the gate's measurement 4): the same, with the code's reconstruction as v.

In each case the functional of §4, on build pairs, prices the description before anything is built: exp(ΔΞ)
predicted the composed key's cost within 2 % at recall 0.9 on yahoo at both sizes.

*What the fit finds, in distribution: an offset in the cell's radius* [measured; prep's 2,000-row cells, seeds 0 to
2; 30,000 corpus rows as build queries with their approximate neighbours; `route_ablate.py`,
`out/route_ablate_*.txt`]. Keep the cells' means and fit only a common scale β and one offset b_c per cell (K + 1
numbers). On LAION images, seed 0, the test rows fall from 21,315 / 47,070 / 192,252 (mean key; recall 0.9 / 0.95 /
0.99) to 11,759 / 21,519 / 74,696, against 12,546 / 23,552 / 73,232 for the full fit of (V, b) and 10,602 / 19,420 /
65,588 for μ + ψσ with the exact spread. Over the three seeds the offset key reads 0.52 to 0.55 / 0.46 to 0.47 /
0.39 to 0.40 of the mean key's rows and 1.04 to 1.14 times the exact-spread key's. On yahoo it reads 0.93 to 1.00
of the mean key's rows at recall 0.9 and 0.95. The fitted offset is the cell's squared radius: corr(b_c, 1 − ‖m_c‖²)
is 0.97 to 0.98 on LAION and 0.88 to 0.92 on yahoo, with b_c/β = 0.37 to 0.39 times (1 − ‖m_c‖²) on LAION and 0.31
to 0.34 times on yahoo by least squares. So the (V, b) step rediscovers the radius order of chapter 6 (orders O0
and O2), and on LAION, where cells differ widely in radius (the sd of 1 − ‖m_c‖² over cells is 0.10, against 0.04
on yahoo), that is nearly all it has to give. Identity 1.2 explains the sign: a row of a wide cell loses
s·(1 − x·m_c) of its score to the cell's mean, on average s·(1 − ‖m_c‖²). It does not give the size: the offset
s̄·(1 − ‖m_c‖²), with s̄ the answers' mean score and nothing fitted, is too large by a factor two and reads *more*
rows than no offset (24,973 against 21,315 on LAION images, seed 0), because it lifts wide cells that hold no
answer as well. **The offsets are specific to the query family**: the ones fitted on image queries, applied to
text queries, read 2.9 to 3.3 times the mean key's rows (193,637 against 59,374 on seed 0).

### 6.3 Cost at build

- *Pairs.* In distribution: an approximate neighbour graph, each row searching the three clusters of an existing
  2,000-row partition that it scores highest: 3·N·2,000·n multiply-adds, 1.6·10¹² on yahoo (177 s on one core,
  measured) and 3.1·10¹² on LAION (166 s); it agrees with the exact ten neighbours on 80 % and 83 % of them
  [measured; `cand.py`, `knn_graph`]. Out of distribution: the training queries' exact answers, |𝒬|·N·n.
- *The (V, b) step*: |𝒬|·K·n per gradient; 40 L-BFGS steps on 30,000 build queries at K = 339, n = 384 take 80 s
  on one core.
- *The cell step*: one assignment pass, N·K·n, the cost of one Lloyd pass, plus the neighbour sums (N·k row reads).
- *The mean-key form* (`smooth`): k-means on z_x, the same passes as k-means, plus the graph.

So the objective costs a small multiple of the k-means it replaces, and nothing at query time beyond what the key
already costs. The offsets b_c are one stored scalar per cell.

### 6.4 The candidates, ranked

[measured; idealised reader; K = N/2,000 cells fitted on prep's 200,000-row sample with prep's seeding, three seeds,
1,000 test queries a kind; rows over `base`'s rows of the same seed, mean and range over seeds; "μ" is the cell's
exact mean as key, "μ + ψσ" adds the exact spread with the best ψ of gate A's grid (optimistic for every arm
alike); `cand.py`, `cand_tab.py`, `out/cand_tab_*.txt`]

The arms. Each fixes the cells; the reader's key is then the cells' true mean (and spread), except for `route`.

- `base`: prep's spherical k-means (it reproduces `part_pc2000_s<seed>.npz` exactly).
- `qmet`: Euclidean k-means on rows mapped by Σ_qq^½, the queries' metric of P1.7 and proposal 03's D2. In
  distribution Σ_qq is the rows' second moment; for text it is the training captions'.
- `ib`: Euclidean k-means on rows mapped by Σ_{Q|X}^(−½)·Σ_QX·Σ_X⁻¹, the referee's bottleneck map, with moments from
  100,000 (row, mean of its ten neighbours) pairs in distribution and 20,000 (caption, mean of its ten answers)
  pairs for text; a ridge of 1 % of the mean eigenvalue on both inverses.
- `aniso`: Lloyd's iteration for the score-aware loss of Guo et al., η·(1 − x·c)² + ‖c‖² − (x·c)² for unit rows, with
  η = (n − 1)·T²/(1 − T²) at their threshold T = 0.2, started from `base`.
- `smooth`: spherical k-means on the normalised z_x = x + λ·(sum of the row's ten approximate nearest rows); each
  row is assigned by its smoothed vector (Identity 6.2).
- `route`: `base`'s cells with the key q·v_c + b_c, (V, b) fitted to 𝒥 by 40 L-BFGS steps from v_c = 40·m_c on 30,000
  corpus rows as build queries (for text: on 15,000 training captions), with a ridge towards the means.

"Neighbours in own cell" is the share of a row's ten approximate neighbours that share its cell; the graph was
built by searching three clusters of the seed-0 partition, which flatters `base` on seed 0 (0.67 against 0.61 on
the other seeds of yahoo).

**Yahoo (in distribution).** `base` reads 16,151 / 31,768 rows with μ at recall 0.9 / 0.95 and 13,447 / 26,038 /
93,120 with μ + ψσ at 0.9 / 0.95 / 0.99.

| candidate | μ, 0.9 | μ, 0.95 | μ + ψσ, 0.9 | μ + ψσ, 0.95 | μ + ψσ, 0.99 | ϑ | isotropic share | neighbours in own cell | exp(−ΔΞ_0.9), build pairs, μ |
|---|---|---|---|---|---|---|---|---|---|
| `base` (k-means) | 1 | 1 | 1 | 1 | 1 | 0.416 | 0.279 | 0.63 | 1 |
| `qmet` (queries' metric) | 1.59 [1.54, 1.64] | 1.56 | 1.53 [1.45, 1.58] | 1.46 | 1.19 | **0.438** | 0.258 | 0.47 | 1.64 |
| `ib` (bottleneck metric) | 1.53 [1.51, 1.56] | 1.56 | 1.32 [1.27, 1.36] | 1.31 | 1.15 | 0.406 | 0.265 | 0.53 | 1.47 |
| `aniso` (score-aware loss, T = 0.2) | 0.96 [0.93, 0.99] | 0.98 | 0.96 [0.94, 0.99] | 0.97 | 0.96 | 0.416 | 0.279 | 0.62 | 0.97 |
| `route` (base's cells, fitted (V, b)) | 0.97 [0.95, 0.99] | 0.97 | – | – | – | – | 0.279 | 0.63 | 0.96 |
| `smooth`, λ = 0.1 | 0.95 [0.93, 0.96] | 0.98 | 0.90 [0.88, 0.90] | 0.93 | 0.90 | 0.409 | 0.277 | 0.70 | 0.88 |
| `smooth`, λ = 0.3 | 0.96 [0.95, 0.97] | 0.97 | **0.88** [0.85, 0.91] | **0.90** | **0.88** | 0.405 | 0.274 | 0.71 | 0.89 |
| `smooth`, λ = 1 | 1.00 [0.99, 1.01] | 1.00 | 0.88 [0.87, 0.88] | 0.89 | 0.90 | 0.402 | 0.272 | 0.72 | 0.89 |

**LAION, image queries (in distribution).** `base` reads 21,355 / 46,291 rows with μ at recall 0.9 / 0.95 and 10,604
/ 19,924 / 65,894 with μ + ψσ at 0.9 / 0.95 / 0.99. `qmet` and `ib` are the arms fitted for image queries.

| candidate | μ, 0.9 | μ, 0.95 | μ + ψσ, 0.9 | μ + ψσ, 0.95 | μ + ψσ, 0.99 | ϑ | isotropic share | neighbours in own cell | exp(−ΔΞ_0.9), build pairs, μ |
|---|---|---|---|---|---|---|---|---|---|
| `base` | 1 | 1 | 1 | 1 | 1 | 0.647 | 0.620 | 0.66 | 1 |
| `qmet` | 3.63 [3.29, 3.88] | 3.17 | 2.81 [2.76, 2.85] | 2.56 | 1.90 | **0.805** | 0.575 | 0.25 | 2.88 |
| `ib` | 12.7 [12.0, 13.7] | 9.4 | 6.32 [6.18, 6.51] | 6.17 | 4.36 | 0.489 | 0.544 | 0.21 | 7.0 |
| `aniso` | 1.16 [1.15, 1.17] | 1.18 | 1.20 [1.19, 1.22] | 1.19 | 1.19 | 0.689 | 0.618 | 0.58 | 1.14 |
| `smooth`, λ = 1 | 1.05 [0.96, 1.14] | 1.11 | 0.98 [0.96, 1.01] | 0.97 | 1.01 | 0.619 | 0.616 | 0.73 | 1.06 |
| `route` (base's cells, fitted (V, b)) | 0.58 [0.58, 0.59] | 0.51 | (1.17 of `base`'s μ + ψσ) | (1.18) | (1.16) | – | 0.620 | 0.66 | 0.57 |

**LAION, text queries (OOD).** `base` reads 59,590 / 124,546 rows with μ and 26,275 / 51,154 / 149,801 with μ + ψσ.
`qmet` and `ib` here are the arms fitted on the training captions and their answers; `route` is fitted on 15,000
training captions.

| candidate | μ, 0.9 | μ, 0.95 | μ + ψσ, 0.9 | μ + ψσ, 0.95 | μ + ψσ, 0.99 | ϑ (text) |
|---|---|---|---|---|---|---|
| `base` | 1 | 1 | 1 | 1 | 1 | 0.443 |
| `qmet`, text | 2.81 [2.76, 2.83] | 2.47 | 2.01 [1.94, 2.05] | 1.85 | 1.57 | **0.520** |
| `ib`, text | 4.46 [4.24, 4.59] | 3.49 | 4.42 [4.35, 4.48] | 3.66 | 2.51 | 0.273 |
| `aniso` | 1.37 [1.35, 1.38] | 1.32 | 1.16 [1.14, 1.18] | 1.15 | 1.02 | 0.447 |
| `smooth`, λ = 1 | 0.97 [0.94, 1.03] | 1.00 | 0.97 [0.95, 0.99] | 0.98 | 0.97 | 0.431 |
| `route`, fitted on captions | 1.16 [1.13, 1.19] | 1.17 | – | – | – | – |

Rank correlation, across the candidates of one seed, between the mean-key rows at recall 0.9 (in-distribution
queries) and three build-time numbers [measured; `out/pd_spearman.txt`]:

| | yahoo, seeds 0 / 1 / 2 (6 candidates) | LAION image, seeds 0 / 1 / 2 (8 candidates) |
|---|---|---|
| Ξ_0.9 on build pairs | 0.60 / 0.77 / 0.83 | 0.98 / 1.00 / 0.95 |
| isotropic share (the k-means objective) | 1.00 / 0.90 / 0.90 (5 candidates) | 0.96 / 0.96 / 0.89 (7) |
| ϑ, queries' metric | −0.20 / −0.30 / −0.50 (5) | 0.32 / 0.32 / 0.29 (7) |

What the tables say, against the predictions written before them (`PREREG.md`, addenda):

1. **k-means in the queries' metric reads 1.5 to 1.6 times the rows of plain k-means on yahoo and 1.9 to 3.6 times
   on LAION images, and it has the highest variance share of all** (0.438 against 0.416; 0.805 against 0.647). For
   OOD text, fitted on the text queries' own second moment, it raises the text queries' share from 0.443 to 0.520
   and reads 1.6 to 2.8 times the rows. It is the cleanest refutation of the share as an objective: the arm built
   to maximise it loses most, in and out of distribution. (Predicted: ϑ above `base`, rows not below `base` by more
   than 10 % in distribution; no prediction for text. Right, and far more strongly than I expected. P1.7 and
   proposal 03's D2 expected the gain to be largest for OOD queries; it is a loss there too.)
2. **k-means in the Gaussian bottleneck's metric reads 1.15 to 1.56 times the rows on yahoo, 4 to 13 times on
   LAION images, and 1.9 to 4.5 times for OOD text when fitted on (caption, answer) pairs.** The partition on record as
   the model's recommendation (referee, §7) had not been built; in these counts it is the worst arm. (Predicted: no
   gain above 10 %. Right.) The map amplifies the directions in which a query and its answer agree and gives up the
   radial part of the answers' keys (isotropic share 0.265 against 0.279; 0.544 against 0.620); a ridge of 1 % was
   the only regularisation, and a low-rank map might lose less, but nothing here suggests it would win.
3. **The score-aware loss as a partition objective changes rows by −2 to −4 % on yahoo and +16 to +20 % on LAION**
   (+2 to +37 % for text). (Predicted: within ±10 %. Right on yahoo, wrong on LAION.) It too raises ϑ on LAION
   (0.689 against 0.647) and reads more.
4. **Fitted routing vectors on k-means' cells are worth 3 % on yahoo and 42 to 58 % on LAION images against the
   mean key.** (Predicted: 10 to 30 % in distribution. Wrong both ways.) On LAION images the fitted linear key,
   with no spread, comes within 16 to 18 % of μ + ψσ with the *exact* spread. §6.2 shows that almost all of it is
   one offset per cell. For OOD text a router fitted on 15,000 training captions reads 16 to 17 % *more* rows than
   the plain mean key; I did not diagnose this (40 L-BFGS steps, 256,000 parameters, a ridge towards the means,
   unregularised offsets). One reading, untested: 𝒥 is the mean of the information density, the offsets it learns
   favour the cells that hold many captions' answers, and the lower tail of the density, which sets the rows, pays
   for the mean. The tail-weighted form (maximise −θ⁻¹·ln E exp(−θι), which by Theorem 3.1 (b) bounds M_r directly)
   is the natural repair; it is still concave in (V, b), and I have not proved its cell step monotone.
5. **Cells that keep neighbours together (`smooth`) read fewer rows on every query set at the small weight λ =
   0.1, by a margin that is clear on yahoo and inside the seed noise on LAION.** Rows over `base`, μ + ψσ, recall
   0.9 / 0.95 / 0.99, mean of three seeds [range]:

   | λ | yahoo | LAION image | LAION text (OOD) |
   |---|---|---|---|
   | 0.1 | 0.90 [0.88, 0.90] / 0.93 [0.90, 0.98] / 0.90 [0.87, 0.94] | 0.98 [0.91, 1.05] / 0.95 [0.88, 1.00] / 0.94 [0.88, 1.04] | 0.93 [0.92, 0.93] / 0.96 [0.93, 0.99] / 0.96 [0.89, 1.03] |
   | 0.3 | 0.88 [0.85, 0.91] / 0.90 [0.87, 0.93] / 0.88 [0.87, 0.90] | 0.98 [0.95, 1.02] / 1.00 [0.95, 1.04] / 0.98 [0.88, 1.07] | 0.97 [0.94, 1.00] / 0.98 [0.96, 0.99] / 1.00 [0.96, 1.07] |
   | 1 | 0.88 [0.87, 0.88] / 0.89 [0.83, 0.93] / 0.90 [0.87, 0.96] | 0.98 [0.96, 1.01] / 0.97 [0.90, 1.03] / 1.01 [0.95, 1.12] | 0.97 [0.95, 0.99] / 0.98 [0.95, 1.00] / 0.97 [0.94, 1.02] |

   With the mean key at λ = 0.1: 0.95 / 0.98 / 0.99 (yahoo), 0.97 / 0.96 / 0.99 (LAION image), 0.91 / 0.94 / 0.96
   (LAION text); at λ = 1 the mean key gains nothing on yahoo and reads 5 to 13 % more on LAION images. (Predicted
   for λ = 1: 5 to 20 % fewer in distribution. Right on yahoo with the spread, wrong on LAION. Predicted for λ = 0.1
   and 0.3 from Identity 6.2: 2 to 8 % fewer on yahoo with the mean key; right at recall 0.9. Predicted for LAION
   before its λ = 0.1 and 0.3 runs: no better than λ = 1 by more than 5 % on images; right but for recall 0.99.)
   A hard form of the same idea, three sweeps of label propagation on the neighbour graph from `base`'s cells
   (`graphlp.py`; chapter 8, §8.4 lists a neighbour-graph partition as never run), does no better: 0.90 / 0.95 /
   0.96 of `base` on yahoo with μ + ψσ, 1.05 / 1.07 / 1.06 on LAION images, 0.99 / 1.03 / 1.03 for text, and 2 to
   7 % *more* rows than `base` with the mean key on yahoo (predicted before it ran: within 5 % of `smooth`, no
   better than `base` with the mean key; about right). It is a refinement of k-means' cells, not a balanced cut of
   the graph, and says nothing about the latter. The share of a row's ten neighbours in its own cell rises (0.63 to
   0.70–0.72 on yahoo, 0.66 to 0.72–0.73
   on LAION) while ϑ *falls* in both (0.416 to 0.402–0.409; 0.647 to 0.619–0.628): on yahoo the best arm has the
   lowest ϑ of the k-means family.
6. **Ξ on build pairs predicts the mean-key rows of the arms**: on yahoo within 4 % (1.64 for 1.59, 1.47 for 1.53,
   0.97 for 0.96, 0.96 for 0.97) except the three `smooth` arms, where it is optimistic by 7 to 11 % (0.88–0.89
   for 0.95–1.00); on LAION images 0.57 for 0.58 (`route`), 1.06 for 1.05 (`smooth`), 1.14 for 1.16 (`aniso`),
   2.9 for 3.6 (`qmet`), and 7 for 13 (`ib`, where a quarter of the corpus is read and the bound saturates). The
   `smooth` arms on yahoo were fitted on the neighbour graph of the corpus and the build queries are corpus rows
   inside that graph: the leak of §5.1 again. **P-d as stated (Spearman at least 0.8 in each seed) failed on yahoo**
   (0.60, 0.77, 0.83), through `smooth`'s place among four arms within 6 % of each other, **and passed on LAION**
   (0.98, 1.00, 0.95).
7. **Across built partitions the plain k-means objective ranks the rows as well as Ξ does, and ϑ does not rank
   them at all** (last table: 0.89 to 1.00 for the isotropic share; −0.50 to +0.32 for ϑ). Every arm that gave up
   isotropic share lost rows, in rough proportion. This and §5.1 are the same fact from two sides: k-means' own
   objective is the first-order term of the right functional.

### 6.5 Recommendation, and what it should give

**For the partition, in distribution: keep spherical k-means.** I looked for an objective that beats it and did
not find one that does so on both corpora. The theory says why a large gain should not be expected from
re-partitioning at a fixed number of cells: the mean radial part of the answers' keys *is* k-means' objective
(Identity 1.2), the field does not respond to the partition (§5.2), and what is left is the directional part, a
quarter of the key. The one candidate with a gain, k-means on rows smoothed over their nearest rows (Identity
6.2, the mean-key form of 𝒥's cell step), reads **7 to 12 % fewer rows on yahoo, 2 to 6 % fewer on LAION images
(inside the seed noise) and 4 to 8 % fewer for OOD text**, at recall 0.9 to 0.99 with μ + ψσ and λ = 0.1 (0.3 on
yahoo), in counts of the idealised reader with three seeds. That is the predicted gain of the objective this
proposal produces: **2 to 12 %, corpus-dependent**. If one arm is to be built it is `smooth` at λ = 0.1, the only
weight that did not lose on any query set, key or recall in the seed means; T3 tests it on glove, which has the largest
clairvoyant gap of the three corpora and the widest footprint (4.7 clusters hold the ten answers at 2,000 rows a
cluster; gate A, M2).

**For a cell's description: fit the key to 𝒥, and at least its offset.** In distribution one fitted scalar per cell
on top of the mean key reads 0.39 to 0.55 of the mean key's rows on LAION images and is within 4 to 14 % of the
exact-spread key (§6.2). The library's order already carries a radius term (chapter 6, order H), so I expect
little of this to be new *rows* for the library; what it offers is a derivation of that term, a way to fit it,
and a key that needs no spread at query time (the small-cells gate priced the library's spread at about 26 rows a
cluster scored). Price any proposed description by Ξ on build pairs before building it (§5.1: within 2 % for the
composed key).

**For OOD queries: nothing here helps beyond `smooth`'s 4 to 8 %.** k-means in the text queries' metric, the
bottleneck map fitted on
(caption, answer) pairs, and a router fitted on captions all read more rows than plain k-means with the mean key
(1.6 to 4.5 times; 1.16 times). The offsets that help image queries hurt text queries by a factor 3 (§6.2), so a
fitted description is specific to a query family. The spread σ_c(q), which adapts to the query, remains the best
key for text here (0.44 of the mean key's rows).

**Not recommended**: k-means in the queries' metric; k-means in the bottleneck metric as a linear map; the
score-aware loss as a partition objective; choosing a seed by a functional.

**What would change this.** A true neighbour-graph partition (balanced cut of the 10-neighbour graph, as in Neural
LSH) is a stronger form of `smooth` than those tried here; Dong et al. report up to 2.3 times fewer candidates
than k-means at 16 to 256 cells [cited in chapter 8, §8.4; not read by me]. The library reads a rank-16 sketch of
the spread, not the exact σ: if `smooth`'s gain on yahoo lives in the part of the spread the sketch drops, it will
not survive (T5). The library assigns rows to their best centre and `smooth` assigns by the smoothed vector (T4).
The neighbour graph was built from the seed-0 partition, which favours seed 0's co-location figure and nothing
else that I can see.

---

## 7. Tests for an implementation agent

Common to all. Datasets and query sets of `gates/prep.py`: glove (item), yahoo (item), LAION (image, in
distribution; text, OOD). **The first test to run is T3's `smooth` and `graph` arms on glove** (an hour of counts);
T1 and T2 are cheaper still and can run beside it. 1,000 test queries a kind, k = 10, recall 0.9, 0.95 and 0.99. Seeds
0, 1, 2 with prep's
seeding rule (`rng(1000·pc + seed)`, a 200,000-row sample, 12 Lloyd passes). Counts first, by gate A's idealised
reader (`A-static-floor/accum.py`, `analyse.py`: the mean key, and μ + ψσ with ψ chosen on training queries, not on
the test queries as `cand.py` does); then, for arms that pass and can be expressed as centres, the library through
`gates/harness/fit_custom.py --centres`. Seed noise is 2 to 9 % in counts, so a between-build bar is on the mean of
three seeds and no arm is adopted on less than 8 %. "Build pairs" are 5,000 corpus rows used as queries with their
exact ten nearest rows (`A-static-floor/knn_sample.py`), each removed from its own cell's mean; for LAION text,
5,000 training captions. Every bar below is fixed here, before the implementation agent's runs; where this
proposal already has a number, the bar says so.

**T1. The functional as a diagnostic (no build; an hour).** For the small-cells gate's arrangements not computed
here (glove at 31 and 125 rows; seeds 1 and 2 of yahoo and LAION; the `rvq`, `tree` and `imi` systems), compute
Ξ_0.9 and N·M_0.9 on build pairs (`run_arr.py`, `anomalies.py`) and compare exp(ΔΞ) with the measured ratio of test
rows for each pair of arrangements at one cell count. *Pass*: the rank is right for every pair whose measured ratio
exceeds 1.2, and the predicted ratio is within a factor 1.35 of the measured one in at least 5 of every 6 cells.
*Kill*: a wrong rank on a pair with measured ratio above 1.3, or more than a third of the cells outside 1.35. (Here:
12 of 12 pre-stated cells inside, range 0.85 to 1.19; §5.1.) Then repeat with the build queries **held out of the
fit** (remove the 5,000 rows from the k-means sample and from the neighbour graph): *bar* the optimism for
arrangements fitted on neighbour structure (predicted over measured) falls from the 1.17 to 1.25 seen here to
under 1.1.

**T2. Field invariance (no build).** `decomp.py` on the same arrangements: the field of one evaluated at the
answer keys of the other. *Pass*: swapping the field changes N·M_0.9 by at most 15 % in every pair at equal cell
count. *Kill*: more than 25 % on two of the three corpora; the decomposition of §4 is then not the description and
an objective must model the field as well.

**T3. The candidates, counts.** Arms: `base`; `smooth` at λ = 0.1 and 0.3 with an approximate neighbour graph
(`cand.py`'s:
three clusters searched per row); `graph`, a balanced partition of the 10-neighbour graph into K parts (any
standard multilevel partitioner; sizes within 1.5 times the mean) with the cells' means as centres; `gibbs`, the
full iteration of Proposition 6.1 (three rounds of the (V, b) fit and the cell step, a row's g_x the sum of its
graph neighbours plus the row itself, started from `base`), counted with its fitted key and with μ + ψσ on its
cells; and on `base`'s cells the keys `offset` (the (β, b) fit of §6.2) and `offset` + ψσ. Sizes 2,000 and 500
rows a cluster; three seeds; glove, yahoo and LAION images.
- *Adopt* a partition arm for in-distribution use if its rows (μ + ψσ, ψ from training queries) are at most 0.90
  of `base`'s at recall 0.9 **and** 0.95 on at least two of the three corpora, the mean of three seeds, with no
  corpus or recall above 1.03. *Kill* if above 0.95 on two of the three.
- `smooth` here: 0.88 to 0.93 on yahoo, 0.94 to 1.00 on LAION images (λ = 0.1 and 0.3). Glove decides it: adopt
  needs at most 0.90 there; at 0.95 or more on glove it is a one-corpus effect and is dropped.
- `graph` and `gibbs`: no number here. The kill line is the same; a result at or below 0.80 on two corpora would
  refute this proposal's reading that re-partitioning at fixed K has little to give.
- Keys: `offset` + ψσ against μ + ψσ on `base`'s cells. *Adopt as a direction* at 0.92 or less on two corpora;
  *kill* above 0.97. (The offset alone is within 4 to 14 % of μ + ψσ on LAION images and 15 to 21 % on yahoo, with
  no spread; whether it adds to the spread is not measured.)
- **Do not rerun** `qmet` and `ib` (1.15 to 13 times `base` on two corpora and both query kinds) or `aniso` (0.96
  on yahoo, 1.02 to 1.37 on LAION) as partition objectives.
- For OOD text: `route` fitted on all 20,000 training captions with a held-out fifth for early stopping, and its
  tail-weighted form (θ = 0.5 and 1). *Adopt as a direction* at 0.90 of the mean key's rows; *kill* above 1.0
  (here: 1.16 without the held-out stop).
- Report for every arm the build-pair Ξ_0.9 with held-out build queries, to extend T1 to these partitions.

**T4. Centres only (the library's constraint).** `fit_custom.py` assigns every row to its best centre, so an arm
whose rows are not at their best centre cannot be passed as it is. For each arm adopted in T3, take the unit means
of its cells as centres, re-assign by best centre, and count again. *Pass*: at least two thirds of the arm's log
gain in rows survives. *Kill*: less than half; the arm then needs the assignment inside `fit.py`, which is a code
change to be costed separately.

**T5. The library (harness).** For arms that pass T4: build with `fit_custom.py --centres`, three seeds, and
measure with `harness/run_lib.py` at matched recall 0.9 and 0.95: rows touched, clusters read, and time by
`harness/timing.py`. *Pass*: at least 8 % fewer rows touched on two in-distribution corpora and no more time on
any; exact-mode cost (rows undecided for exact k-NN on 100 queries) not above 1.03 of `base`'s. *Kill*: under 4 %
in rows, or time above `base`'s on two corpora.

**T6. Seeds, done so that it can decide.** The ten-seed table has too little reliable variance to rank functionals
(§5.4). Repeat on LAION text with the 20,000 training captions split in two: 10,000 as test queries, 5,000 as build
queries, ten seeds, 2,000 rows a cluster, mean key and μ + ψσ. Report the split-half reliability of the seed effect
first. *If it is below 0.6, stop*: seeds are not distinguishable at this size and no functional should be asked to
choose one. *If it is above*: Ξ_0.95 on the build pairs must reach a Spearman correlation of 0.6 with the rows;
*kill* at 0.3 or below.

---

## 8. Known against new

| Statement | Standing |
|---|---|
| Rows at recall r are N times the r-quantile of the out-ranking mass U (Identity 1.1) | **known**: proposal 01, Proposition 1.1 and the functional M_r of Conjecture 1.5 (c); measured by gate A (T3a′) |
| The deficit q·(x − m_c) is what makes a partition miss a neighbour (Identity 1.2, first line) | **known**: it is chapter 0's Δ·r plus the centre term, and Sun et al. (SOAR, NeurIPS 2023) name the same quantity, ⟨q, r⟩, as the cause of a miss and assign a second cell to decorrelate it [cited: paper's HTML through one fetch] |
| The split of the answer cell's key into a radial and a directional part (1.2) | the first-moment form of the decomposition behind the score-aware loss of Guo et al. (2020), whose Theorem 3.2 gives E[w(⟨q, x⟩)·⟨q, r⟩²] = h_∥‖r_∥‖² + h_⊥‖r_⊥‖² for queries uniform on the sphere [cited: ar5iv HTML through one fetch; proof not read]. **Routine.** New only as a reading: k-means' objective is the mean radial part of the answers' keys (1.3) |
| ϑ is the slope of the regression of a cell's key on a row's score (Proposition 2.1) | **known**: ϑ is Pearson's correlation ratio; that it equals corr(S, E[S | cell])² is a textbook identity |
| The answers' retention against ϑ; Example 2.2; the retention ceiling (Proposition 2.3) | arithmetic; **new as the explanation** of why the variance share fails, as far as the notes and one search show |
| Theorem 3.1 (a), (b): ln U ≤ −Λ*_q(a); M_r ≤ exp(−Ξ_r) | Markov's inequality. "Rank is at most the reciprocal of the softmax probability" is folklore. **New only as a build-time functional for a partition index** |
| Theorem 3.1 (c) | Gibbs' inequality; the variational lower bound on mutual information [cited, unchecked: Barber and Agakov 2003] |
| Theorem 3.1 (d) | the information-spectrum converse for a binary test [cited, unchecked: Verdú and Han 1994; Polyanskiy, Poor and Verdú 2010]. A two-line refinement of the referee's Theorem U (ii), which is its mean form |
| Corollary 3.2 | substitution; recovers proposal 01's Z and the tree law |
| Field invariance (§5.2) and the exponential field (§5.3) | **new, empirical**: their standing is the measurements' |
| The Gibbs objective 𝒥 for the routing vectors on a fixed clustering | **known**: Vecchiato, Lucchese, Nardini and Bruch (2024) fit a linear router W by softmax cross-entropy with the cell of the top-1 answer as label, on fixed k-means clusterings, and report large gains in top-1 accuracy at 1 % of cells probed for text queries against passages (for example 0.78 to 0.94 on MS MARCO with MiniLM); they name iterative re-clustering as future work and do not test it [cited: arXiv HTML through one fetch] |
| Proposition 6.1 (iii): a batch cell step that provably does not decrease 𝒥 | the argument (convexity of −ln in the masses, a minorise-maximise step) is routine; I did not find it stated. Alternating a learned router with re-assignment is the scheme of the learned partitions (BLISS, Gupta et al. 2022; Neural LSH, Dong et al. 2020, which partitions the neighbour graph and then learns the router; LIRA, Zeng et al. 2025, which names the "boundary problem") [cited, unchecked: one search's summaries]. **Not new as an idea; new as a proved Lloyd step in the linear class, and as a derivation from the rows** |
| The cell step as proposal 01's Problem V | proposal 01, Proposition 2.1 (hard read regions); here with the Gibbs router |
| The Gaussian fixed point of 𝒥 is the bottleneck metric | a sketch; the metric is the referee's (Proposition M) and Chechik et al.'s |
| Identity 6.2 (k-means on rows smoothed over the queries they answer) | algebra. Smoothing rows over a neighbour graph before clustering is common practice in graph and spectral clustering; **new only as the mean-key form of 𝒥** |
| k-means in the queries' metric and in the bottleneck metric read 1.2 to 13 times *more* rows in distribution and 1.6 to 4.5 times more for OOD text (§6.4) | **new, measured**: both were recommended on record (P1.7 and proposal 03 D2; the referee's Proposition M) and neither had been built |
| The plain k-means objective ranks arrangements and candidates where the share in the queries' metric does not (§5.1, §6.4) | **new, measured**; the reason is Identity 1.2 |
| The offset the (V, b) fit finds is the cell's squared radius (§6.2) | the radius order is **known** (chapter 6, orders O0, O2, H); new only as a derivation and a fit |
| The ten-seed table cannot rank functionals (§5.4) | **new, measured** |

**Against the learned partitions.** A learned partition optimises the router and the cells for (query, neighbour)
pairs with a model of large capacity, and its objective is a classification loss. What this proposal adds to that
line is small and specific: (1) the loss is tied to rows by an inequality, with the mass prior η_c in it, so the
quantity optimised is the read and not the top-1 accuracy; (2) in the linear class, which is the only one a
centre scan can afford, the alternation has a closed cell step with a proof of ascent; (3) the measurements say
where the gain is and is not: in distribution a fitted linear key is worth 3 % on yahoo and 42 to 58 % on LAION
images against the mean key, nearly all of it an offset in the cell's radius that the library's order already
has in another form; the cells' co-location of neighbours is worth 7 to 12 % on yahoo and 2 to 8 % on LAION; and
for OOD text a router fitted on 15,000 captions did worse than the cells' means.

**Against ScaNN and SOAR.** The score-aware loss weights the radial part of a row's residual more than the
orthogonal part, on the ground that queries which score a row highly lie near its direction. In this proposal's
terms it minimises a second moment of the deficit under an isotropic law of the direction w, for a *code*; used as
a partition objective it changes rows by −2 to −4 % on yahoo and +16 to +20 % on LAION images (§6.4). The measured
directional part is a quarter of
the answers' keys and far from isotropic (its mean over answers is +0.09, not 0), which is the part an isotropic
model cannot see. SOAR attacks the upper tail of the deficit directly, by a second cell whose residual is
orthogonal to the first; that is outside a partition, and it is proposal 01's Direction 4. The functional of this
proposal prices it: a second assignment replaces a(q, x) by the larger of two keys and raises the field's mass by
the share of rows stored twice, so its worth is exp(χ·(gain in the lower quantile of the answers' keys)) against
(1 + the spill share).

---

## 9. Predictions of mine that failed, and limits

Kept in one place so that the summary at the top is not read without them.

1. **The seeds (P-c).** Ξ_r and N·M_r do not rank the ten seeds, and neither does anything else on both query
   kinds (§5.4). The goal "one functional for all three anomalies" is met for the two anomalies of size 1.2 to 3
   and not for the one of size 3.5 %. In one cell (text, μ + ψσ, recall 0.95) Ξ has the wrong sign at −0.5 and I
   cannot explain it by noise alone.
2. **A partition objective that beats k-means by a factor.** I do not have one. The candidate the theory produced
   gains 7 to 12 % on one corpus and 2 to 8 % on the other.
3. **Fitted routing vectors.** Predicted 10 to 30 % in distribution; measured 3 % on yahoo and 42 to 58 % on LAION
   images, where it is the known radius offset. For OOD text the fit as run reads 16 % more rows than the mean
   key.
4. **The score-aware loss.** Predicted within ±10 %; +16 to +20 % on LAION images.
5. **`smooth` in distribution.** Predicted 5 to 20 % fewer rows; right on yahoo, 2 to 6 % on LAION images.
6. **The size of the radius offset.** Identity 1.2 suggests s̄·(1 − ‖m_c‖²); the fit gives 0.34 to 0.39 times
   (1 − ‖m_c‖²) and the unfitted value is worse than no offset.
7. **P-d.** Ξ on build pairs ranks freshly built partitions only when the build queries are outside what the
   partition was fitted on; for `smooth` on yahoo it was optimistic by 7 to 11 %. It saturates when a quarter of
   the corpus is read (`ib` on LAION: 7 predicted, 13 measured).
8. **Field invariance within 15 %.** Two of twenty swaps were outside (16 % and 22 %), both with the shared
   codebook, whose cell count differs.
9. **Model 3.3.** One hazard per corpus does not describe the field on LAION.
10. **Not done.** glove was not run. Only seed 0 of the small-cells arrangements was computed (the gate's own three
    seeds agree to 0.05 on its ratios). Ξ was fixed and tested for the mean key in §5.1; with μ + ψσ it was used
    only for the seeds. Nothing was run through the library, so every count is of the idealised reader with exact
    means and spreads, and ψ was chosen on the test queries for every arm alike, as in gate A. The full iteration
    of Proposition 6.1 (`gibbs`) was not run; its two steps were, separately (`route`, `smooth`). The router for
    text was not tuned.
11. **Citations.** Three papers were read through one fetch each of their arXiv HTML, summarised by a small model:
    treat the formulas quoted from them as [cited] at that depth and no more. Everything else from the literature
    is from memory or a search summary and tagged unchecked.

## Symbols

| Symbol | Meaning | Where |
|---|---|---|
| c(x), n_c, η_c, m_c | the cell of row x; a cell's rows, mass n_c/N and mean row | §0 |
| y_c(q) | the reader's key for cell c; the mean key is μ_c = q·m_c | §0 |
| a(q, x) | the answer cell's key y_{c(x)}(q) (not chapter 0's a_j) | §0, §1 |
| G_q, Ḡ_q, ȳ_q, sd_q | the field: the law of the keys over cells weighted by rows; its survival function, mean, standard deviation | §0 |
| U(q, x), M_r | the out-ranking mass Ḡ_q(a(q, x)); its r-quantile over pairs (proposal 01's M_r) | §1 |
| D(q, x) | the answer's deficit q·(x − m_{c(x)}) | §1 |
| w | the unit vector orthogonal to x with q = s·x + √(1 − s²)·w | §1 |
| ϑ_q, ϑ_q^ans | the cells' share of the variance of q·x over rows; the answers' retention | §2 |
| isotropic share | Σ_c η_c‖m_c‖² = 1 − SSE/N, the k-means objective a row | §1, §5.1 |
| β | a tilt (not Theorem U's Neyman–Pearson function) | §0, §3 |
| Λ_q(β), Λ*_q(t) | the field's cumulant generating function; its rate sup_β [βt − Λ_q(β)] | §3 |
| Ξ_r | the lower (1 − r)-quantile over pairs of Λ*_q(a(q, x)) | §3, §4 |
| P_β(c \| q), ι_β, ι* | the Gibbs router; its information density β·a − Λ_q(β); the true one ln(P(c \| q)/η_c) | §3 |
| χ | the field's hazard rate −d ln Ḡ_q/dt (chapter 0's χ is the scores' hazard over rows) | §3, §5.3 |
| 𝒥, v_c, b_c, π_c | the Gibbs objective; a cell's routing vector, offset and read ratio | §6 |
| g_x, r_x, ḡ_x, h_x | the sum, number and mean of the build queries that row x answers; its propensity r_x·N/P | §6 |
| z_x, λ | the smoothed row x + λ·g_x; the neighbours' weight (λ is declared here, as chapter 0 asks) | §6 |
| `base`, `qmet`, `ib`, `aniso`, `smooth` | the candidate partitions of §6.4 | §6.4 |
| `route`, `offset` | keys fitted to 𝒥 on `base`'s cells: (V, b), and (β, b) with the cells' means kept | §6.2, §6.4 |

## Scripts

All in `../toys/p09/`; outputs in `../toys/p09/out/`; scratch in `/home/user/liminal-data/work/p09/`. Every script
was run pinned to one core with one thread.

| Script | What it does |
|---|---|
| `p09lib.py` | the idealised reader's per-pair quantities (a, U, the rate on a grid of 61 tilts), leave-self-out and leave-out keys, cell means in one pass, the gate's shared-codebook cells rebuilt |
| `run_arr.py` | flat, nested and shared-codebook cells of one corpus, seed and size: every per-pair quantity for the test queries and the build queries |
| `summ.py`, `tables.py`, `anomalies.py` | the tables of §2 and §5.1 |
| `decomp.py` | the field of one arrangement at the answers' keys of another (§5.2); isotropic shares |
| `split.py` | the radial and directional parts of the answers' keys (§1) |
| `field.py` | the field's hazard over the range of the answers' keys (§5.3) |
| `extras.py` | the retention ceiling; the composed key against the same cells' exact means |
| `seeds.py`, `seeds_tab.py`, `seeds_rel.py`, `seeds_ret.py` | the ten seeds (§5.4) |
| `cand.py`, `cand_tab.py` | the candidate partitions (§6.4) |
| `route_ablate.py` | scale and offsets only against the full router (§6.2) |
| `graphlp.py` | a neighbour-graph refinement of prep's cells (§6.4, item 5) |
| `PREREG.md` | what was fixed before the held-out computations, with its four addenda (each written before the run it predicts was read) |
| `chain1.sh` to `chain4.sh` | the order in which the runs were made |
