# Referee's report on the static floor: proposals 01 (Directions 1, 2 and Lemma 5.1) and 02 (Directions 1 to 3)

24 November 2026. Independent referee; no part in either proposal. First reader of both.

**Read.** `theory/README.md`; `00-notation.md`; `06-approximate.md` §6.1 to §6.4, §6.9, §6.11, §6.19, §6.20;
`less-work/proposals/01-cluster-geometry.md` in full; `02-intrinsic-dimension.md` §0 to §3 and §8, §9;
`05-proximity-colocation.md` §2.1, §2.2 (for the adaptive floor it claims); the toy scripts `toys/p01/fit_law.py`,
`fit_exact.py`, `pair_sim.py` and `toys/sim1_ib.py` (first half). The other scripts were not read.

**Run.** Eleven scripts under `referee/static-floor/`, each with its output beside it (list in §11). All are numpy or
scipy on one core. Nothing was run on real data. The proposals were not edited. No git command was used.

**Sources opened.** Mossel and Neeman, arXiv:1210.4126 (for Borell's theorem); Andoni, Laarhoven, Razenshteyn and
Waingarten, arXiv:1608.03580; Dubiner, arXiv:0810.4182; Panigrahy, Talwar and Wieder, arXiv:1005.0418; Chechik,
Globerson, Tishby and Weiss, JMLR 6 (2005) (the PDF's text); Liu, van Handel and Verdú, arXiv:1812.10129; Zaidi and
Estella Aguerri, arXiv:1904.03028; Heilman, Mossel and Neeman, arXiv:1403.0885. Each was read through a fetch of the
arXiv HTML or the PDF's text and a model's answers about it, not page by page, and §3 says what was seen. A
statement tagged [cited] below is one whose wording I saw in that way.

**Tags.** A statement or proof written in this report is [proved, unrefereed], and each is marked "(referee's)".
A number from quadrature or a grid is [computed]; a number from a simulation of the pair model is [model].

**Local symbols.** Proposal 01's: Sh for the share of rows read, r for recall, η_c and ξ_c for the masses of a cell and
of its read region, J_ρ, a_K, z_r, Sh_fl(K, ρ, r) for the floor of its Theorem 1.3. Proposal 02's ϱ_i for canonical
correlations and λ for the water level. Added here: β(·) for the Neyman–Pearson function of a partition (§6), A(r) for
the adaptive floor, W(R) for the water-filling function, Y for side information, Ψ_η(ξ) = J_ρ(η, ξ)/η (not chapter
0's ψ), M_ch for the channel's metric of §7 (not chapter 0's M), Cost for the mass a reader reads.

## Summary

**The two inequalities are sound and the central theorem survives attack.** Proposition 1.2 of proposal 01 and Lemma
1.1 of proposal 02 are one and the same inequality, and it is right. Theorem 1.3 is right as stated: Borell's theorem
says what the proof needs, the reduction to it is valid, and the Jensen step is valid. Against the optimal static
router, computed on a grid for more than 50 partitions in dimensions 1 and 2 (slabs, combs, sectors, rings, product
grids, non-convex unions, random Voronoi cells), no partition is below the floor; two half-space cells sit on it to
four digits, as they must.

**What the theorem covers is much narrower than what the proposal draws from it.** It is a floor for a *static* rule
on a partition *fixed independently of the answers*, with *equal* cells, in an *isotropic* pair model. Each of the
four qualifications matters, and I have a computed case for each (for the second, a shift of the count by 10 to 58%,
not a breach of the floor):

- *A reader that stops when it has found the answer is not covered, and beats the floor* (R1). Proposal 01's Remark
  (ii) says the floor holds for adaptive rules. It does not. In the proposal's own toy (D = 64, k-means, K = 256,
  ρ = 0.8, held-out answers) such a reader reads 2.7%, 3.0% and 3.4% of the rows at recall 0.9, 0.95 and 0.99, where
  the static floor is 6.0%, 9.1% and 18.2%. The right floor for it is the integral of the static floor over recall,
  which is 5 to 11 times lower at the sizes of interest (Theorem U (iv), referee's).
- *The partition must not depend on the answer's row* (R2). Every built index violates this, since the answer is one
  of the rows k-means was fitted on. In the model the same partition reads 10% fewer rows at 940 rows a cell and
  31% fewer at 117 when the answers are in the fit (D = 64; 25% and 45% at D = 256).
- *Equal cells are not extremal at every recall* (R4). Conjecture 1.4 (a) is false: two half-space cells of masses
  0.84 and 0.16 reach recall 0.1 at share 0.0262 where the equal-cell floor is 0.0503 (ρ = 0.8, exact). For K ≥ 256
  and recall of 0.5 or more (ρ ≤ 0.9) the equal-cell floor does hold for all masses [computed].
- *With unequal correlations the ρ of the floor is the largest canonical correlation* (R3), and the floor at ρ₁ is
  then far below what a real partition attains; at the root-mean-square correlation the "floor" is broken by slabs
  (they read 0.79 of it).

**The two floors are not the same theorem, and neither implies the other** (R3, §5). The information floor is
dimension-aware and loses a factor 1/r; the Borell floor is exact in r and blind to the dimension. In dimension 1 at
K = 4,096 the information floor is 29 times the stronger; at D ≫ ln K the Borell floor is 4 to 8 times the stronger at
recall 0.9 to 0.95, and more at lower recall. Both follow from one statement, the Neyman–Pearson form, which is §6's
Theorem U.

**The water-filling conjecture is, to first order, a published theorem, and I prove its single-shot weak form** (§7).
The function IB(R) of Model 1.2 is right (checked against Chechik et al.'s equation (14)); I give a short proof by the
entropy power inequality that no label of K values carries more than IB(ln K) about the query, for every n and K
(Proposition W, referee's). The exponent for coordinates in long blocks is the testing-against-independence theorem
(Ahlswede and Csiszár; for Gaussian vectors Rahman and Wagner, Zaidi and Estella Aguerri). What stays open is the
strong converse for Gaussian pairs and anything sharp at the index's sizes, where the "second-order" term is as large
as the first. Proposal 01's weight ρ_i²/(1 − ρ_i²) and proposal 02's canonical-correlation form are the same
allocation, exactly.

**The fit was done as described.** I recover ρ = 0.777, 0.896, 0.851, 0.887 and every ratio of the table (§9).

Verdicts, one line each (details in §1):

| Claim | Verdict |
|---|---|
| 01 Proposition 1.1 | stands; the sentence after it does not (R8) |
| 01 Proposition 1.2 = 02 Lemma 1.1 | stands; one hypothesis to state (R2) |
| 01 Theorem 1.3, both displays | stands, as stated; its printed floor values are 2 to 3% high (R7) |
| 01 Theorem 1.3, Remark (i) (any summary of any size) | wrong as worded; stands for data independent of the answer (R2) |
| 01 Theorem 1.3, Remark (ii) (adaptive rules) | wrong; replaced by Theorem U (iv) (R1) |
| 01 Remark (iii), Law (1.2) not a floor | stands |
| 01 "the clairvoyant gap is realisation", "at most about 1.5 by any order or summary" | gap named: static rules and the isotropic model only (R1, R2, R3) |
| 01 Conjecture 1.4 (a) | refuted as stated; true for K ≥ 256, r ≥ 0.5, ρ ≤ 0.9 [computed] (R4) |
| 01 Conjecture 1.5 (c), the seed functional M_r | not a prediction: M_r is the measured quantity (R9) |
| 01 Lemma 5.1 | stands |
| 01 Proposition 2.1 | stands with repair (two hypotheses) (R10) |
| 01 Sketch 2.2, the weight ρ_i²/(1 − ρ_i²) | the formula stands and equals 02's allocation (proved, referee's); the sketch's gap remains |
| 02 Model 1.2 | stands; now proved for every T (Proposition W) |
| 02 Conjecture 1.3 | weak converse proved; first order published for block-i.i.d. letters; strong converse for Gaussians a named open step (R5) |
| 02 Conjecture 2.1, exponents u, v | the algebra stands; the law is a conjecture, and is a different law from 01's (1.2) (R6) |
| 02 Lemma 3.2 | stands |

## 1. Verdict per claim

Each entry: is the statement well-posed, is each step valid, does the conclusion follow.

### Proposal 01

**Proposition 1.1 (the read is a Neyman–Pearson function).** For one query the statement is the fractional knapsack
with values P_{C|q}(c) and weights P_C^rows(c), which is Theorem 6.2.2 (1), and the proof is that. **Stands.** The
next sentence, "the cost of a partition for a query law is E_q β_r(q)", does not follow: E_q β_r(q) is the cost when
*every* query must reach recall r. Everything after it (Proposition 1.2, Theorem 1.3, the fits) uses *mean* recall,
for which the cost is the Neyman–Pearson function of the joint law of (cell, query) at one price for all queries
(Theorem 6.2.4), and that is smaller. Repair in R8.

**Proposition 1.2 (two terms).** Well-posed once "static rule" is defined as a set S of (query, cell) pairs, or a
probability of reading. Step 1: the mass of S under the joint law of (Q, C) is the recall, and under P_Q × P_C^rows
it is the share: correct, the second because a random row is independent of the query. Step 2: relative entropy does
not increase under the map to 1_S: correct. Step 3: d(r‖Sh) ≥ r ln(1/Sh) − h(r): correct, since
d(r‖Sh) = −h(r) + r ln(1/Sh) + (1 − r) ln(1/(1 − Sh)) and the last term is non-negative. Step 4:
KL(P_{QC} ‖ P_Q × P_C^rows) = I(Q; C) + KL(P_C^ans ‖ P_C^rows): correct. **Stands.** The hypothesis the statement
leaves out is that S may not depend on the answer (R2). "No third term" is true of this inequality and is not a
theorem about partitions: the inequality is not tight (it loses the factor 1/r), so a third lever is not excluded by
it. The stronger statement that is true is Theorem U (i): the frontier *is* the Neyman–Pearson function of the two
laws, so everything a partition can do is in the pair (P_{CQ}, P_C^rows ⊗ P_Q).

*I(Q; C) ≤ I_IB(ln K) ≤ ρ₁²·ln K.* The first inequality is the definition of I_IB with H(C) ≤ ln K. The second was
[cited, unchecked]; it is a corollary of Proposition W (§7), so it is now [proved, unrefereed], with the entropy power
inequality as the one cited tool. "(1.1) is loose by a factor of about 4": I get 4.4 at K = 256, ρ = 0.8, r = 0.9
(information floor 0.0135, Borell floor 0.0595) and 43 at r = 0.5 [computed] (`s5_information.py`, part (b)).

**Theorem 1.3 (a floor for every partition).** Well-posed: the pair model defines γ, the cells, the read regions, the
share Σ_c η_c ξ_c and the recall Pr[Q ∈ R_{c(X)}]. The proof, line by line:

1. *Borell's inequality, two sets.* As cited: for 0 < ρ < 1 and measurable A₁, A₂ ⊂ ℝⁿ,
   Pr[X ∈ A₁, Y ∈ A₂] ≤ Pr[X ∈ B₁, Y ∈ B₂] with B_i the parallel half-spaces {x₁ ≤ Φ⁻¹(γ(A_i))} [cited: Mossel and
   Neeman, Theorem 1.1, statement read]. The right side is J_ρ(γ(A₁), γ(A₂)) by the symmetry x ↦ −x. The model has
   0 < ρ < 1, any dimension, and E[QXᵀ] = ρ·I, which is the theorem's "ρ-correlated". Within hypotheses.
2. *Sum over cells.* r = Σ_c Pr[X ∈ A_c, Q ∈ R_c] ≤ Σ_c J_ρ(η_c, ξ_c). Valid for any masses.
3. *Concavity.* ∂J_ρ/∂ξ = Pr[G₁ ≥ Φ̄⁻¹(η) | G₂ = Φ̄⁻¹(ξ)] = Φ̄((Φ̄⁻¹(η) − ρ·Φ̄⁻¹(ξ))/√(1 − ρ²)). Correct (differentiate in
   b = Φ̄⁻¹(ξ); dξ/db = −φ(b)). It decreases as ξ grows because ρ > 0. So J_ρ(η, ·) is concave. Checked by second
   differences on 16 grids: the largest is 1.4·10⁻¹⁷ [computed] (`s1_floor_values.py`, (c)).
4. *Jensen with equal masses.* (1/K)·Σ_c J_ρ(1/K, ξ_c) ≤ J_ρ(1/K, Sh), Sh being the mean of the ξ_c. Valid.
   K·J_ρ(1/K, Sh) = Pr[G₂ ≥ Φ̄⁻¹(Sh) | G₁ ≥ a_K]. Valid. The map Sh ↦ K·J_ρ(1/K, Sh) increases, so the bound inverts to
   Sh ≥ Sh_fl. Valid.

**Stands**, for a deterministic static rule, a partition fixed before (Q, X) is drawn, rows with the law of X, and
(second display) equal cells. Randomised routers are covered too, by concavity (Theorem U (i) does it once). Unequal
cells, the sphere, unequal correlations and adaptive readers are R4, R11, R3 and R1. The floor values printed in the
proposal's tables are 2 to 3% too high (R7).

*Remark (i)* ("the read regions are arbitrary, so the floor holds whatever summary of a cluster the router holds, of
any size"). True if the summary is a function of the cell as a region of space, or of rows other than the answer.
False for a summary computed from the cell's own rows, which include the answer: at any size it is false trivially (a
summary that lists the cell's rows lets the router go straight to the answer's cell), and at the size of one centre it
already moves the count by 10 to 58% (R2). **Wrong as worded; stands with the hypothesis added.**

*Remark (ii)* (adaptive rules). The sketch says: given the other rows the rule is a family of read regions, and the
bound is concave in the share. The first half is right for the *recall* and wrong for the *cost*: the reader's cost
is not the mass of those regions, because it may stop once it has read the answer's cell. Theorem 6.20.2's argument
does not transfer, because there the number of targets is random and each leaf is a target independently given the
internal values, so finding one says nothing about the rest; in the pair model the answer is one planted row, and
finding it ends the search. **Wrong**, by computation (R1). The author tagged it a sketch with a named gap; the gap
cannot be closed, and Theorem U (iv) is what replaces it.

*Remark (iii).* Pr[G₂ ≥ b | G₁ = g] increases with g, so Pr[G₂ ≥ b | G₁ ≥ a_K] ≥ Pr[G₂ ≥ b | G₁ = a_K], which is r at
b₀ = ρ·a_K − z_r·√(1 − ρ²); hence the floor's root is at least b₀ and Sh_fl ≤ Φ̄(b₀). **Stands.** On a grid of 180
(K, ρ, r) the ratio Sh_fl/Φ̄(b₀) is at most 0.991 [computed] (`s1_floor_values.py`, (b)). So Law (1.2) is *not* a
floor and is not derived for k-means; its tag [model, fitted] is the right one.

**"What follows if the pair model is the right description."**

1. *"The clairvoyant gap is the realisation … by any order, key or cluster summary over this partition, a factor of at
   most about 1.5."* **Gap named.** What is established, in the model: a static rule whose data do not depend on the
   answer reads at least Sh_fl, and k-means with the centre score was 1.38 to 1.70 times that in four configurations
   at D ≥ 64 (the proposal's ratios, corrected by R7). What is not: (a) a reader that stops (R1), which in the same
   toy reads 2.1 to 5.8 times *less* than the static floor; (b) a router whose summaries are functions of the realised
   rows (R2); (c) data with unequal correlations, where the floor is at ρ₁ and far below every built partition (R3).
   The clairvoyant order uses the realisation, and a reader that stops also uses it, in part.
2. *"Cell shape is closed in the isotropic case."* **Stands in the model, for static rules, when D ≫ ln K.** At lower
   dimension the floor is loose and says little: in dimension 1 the best static rule on 64 slabs reads 4.4 times the
   floor at recall 0.9 (ρ = 0.8), and in dimension 2 on 32 sectors 2.5 times [computed] (`s3_lowdim_attack.py`). The
   proposal's own 16-dimensional rows (1.7 to 2.1) are this effect, not a failing of k-means.
3. *The exponent tends to ρ² with a factor exp(ρ·z_r·√(2(1 − ρ²)·ln K)).* A correct expansion of (1.2); and the figure
   3·10⁻⁷ is right (Φ̄(4.98)). **Stands** as a property of the formula.
4. *The size rule.* Not refereed (a model's prediction against times).

**Conjecture 1.4.** (a) **Refuted as stated** (R4). (b) is a multi-probe form of an open problem; note that the
standard simplex is known *not* to be the most noise-stable partition when the prescribed measures are not all equal
[cited: Heilman, Mossel and Neeman, abstract read], which is in line with R4.

**Conjecture 1.5.** (a) and (b) are testable and untested. (c) is not a prediction (R9).

**Lemma 5.1 (centres alone exclude almost nothing).** Well-posed if the centre directions are distinct (the
denominators 1 − m̂_j·m̂_c are then positive) and q ≠ −m̂_c when λ* = 1. The proof's one line is right: x·m̂_c − x·m̂_j is
proportional to (q·m̂_c − q·m̂_j) + λ*(1 − m̂_c·m̂_j), which is non-negative for every j by the definition of λ*; and
q·x = (1 + λ*·q·m̂_c)/‖q + λ*m̂_c‖ with ‖q + λ*m̂_c‖² = 1 + 2λ*·q·m̂_c + λ*². **Stands.** 2,000 random instances: no
failure; the worked figure is 0.924 [computed] (`s7_misc.py`, (a)). The duality formula above it is right (Lagrangian
of a linear objective on the ball; Slater). The conclusion "what excludes a cluster is its stored extent, never its
Voronoi cell" follows for *sound* exclusion, which is all it claims.

**Proposition 2.1 (the two conditions).** The identity L = Σ_c ∫_{A_c} [a(x)·𝒬_x(R_c) − λ·P_Q(R_c)] dP^rows(x) needs
P^ans ≪ P^rows, which is not stated. Given the regions, the integrand is maximised pointwise over c: valid (K is
finite, so the selection is measurable). Given the cells, the second form is maximised by R_c = {q : P(X ∈ A_c, q) >
λ·P^rows(A_c)·p_Q(q)}: valid. Each step does not decrease L, and L ≤ 1, so the values converge: valid. **Stands with
repair** (R10): the hypothesis; "at a maximiser, if one exists"; convergence is of the value, to a fixed point that
need not be a maximiser. On 300 random finite instances no step decreased L [computed] (`s7_misc.py`, (f)).

**Sketch 2.2, the weight.** KL(𝒬_x ‖ 𝒬_x′) = ½·Σ_i (ρ_i²/(1 − ρ_i²))·(x_i − x′_i)²/v_i is the divergence between two
normal laws of equal covariance whose means differ by ρ_i(x_i − x′_i)/√v_i in a coordinate of variance 1 − ρ_i².
Correct. That this metric gives the bottleneck's rates is §7, Proposition M (proved, referee's). The passage from
condition 2 to a nearest-centre rule stays the sketch's named gap.

### Proposal 02

**Lemma 1.1.** The same inequality as 01's Proposition 1.2, with ln 2 in place of h(r) (weaker by ln 2 − h(r), which
is 0.37 nats at r = 0.9, and never stronger). The setting states the hypothesis that 01 omits ("a partition … fixed
independently of the particular rows and queries it is judged on"). One phrase needs the same care: a static rule
"which may use any statistics of the cells" must mean statistics that do not depend on the answer; the author's own
remark that for a fixed corpus the inequality becomes the clairvoyant bound shows the distinction is understood.
**Stands.**

*Its two consequences.* Φ ≥ ½^(1/r)·K^(−η_ch/r): follows. η_ch = ϱ₁² for a Gaussian channel: now a corollary of
Proposition W. **Stand.**

**Model 1.2 (the Gaussian bottleneck).** The stationarity condition, the rates R_i = ½ ln⁺(ϱ_i²(1 − λ)/(λ(1 − ϱ_i²)))
and dIB/dR = λ are right (I re-derived them). With their trade-off parameter b = 1/λ and their eigenvalues l_i = 1 −
ϱ_i² they are Chechik et al.'s I(T; X) = ½ Σ ln((b − 1)(1 − l_i)/l_i) and I(T; Y) = I(T; X) − ½ Σ ln(b(1 − l_i)),
their equation (14) [cited: read in the paper's text; agreement to 10⁻¹⁶ in `s7_misc.py`, (d)]. That paper does not
prove that the best T is Gaussian: it cites an unpublished report of Globerson and Tishby. Proposition W proves it
here. **Stands.**

**Conjecture 1.3.** §7. In short: part 1 in its weak form (the exponent divided by r) is proved for every n and K;
parts 1 and 2 to first order for coordinates in long i.i.d. blocks are published; the strong converse for Gaussian
pairs is a named open step; part 3 is calculus on the first-order law.

**"The isotropic case is Direction 2"** and **Conjecture 2.1's exponents.** With sin²θ_K = K^(−2/n) and
sin²θ_N = (k/N)^(2/n), ln Φ = (n/2)·ln(1 − cos²θ_K·cos²θ_N). Differentiating: −∂ ln Φ/∂ ln K =
sin²θ_K·cos²θ_N/sin²θ_KN; −∂ ln Φ/∂ ln N at fixed K is sin²θ_N·cos²θ_K/sin²θ_KN; and v = 1 − the two =
sin²θ_K·sin²θ_N/sin²θ_KN. The three limits stated are right. The water level of Model 1.2 at ϱ² = cos²θ_N and
R_i = ln K/n is the same u. **The algebra stands** (finite differences agree to four digits, `s7_misc.py`, (c)). The
law itself is a conjecture with a calculation behind it, as tagged; R6 sets it beside 01's law.

**Lemma 3.2 (a partition cannot explain a private component).** ν_t has density Pr[T = t | ξ]/Pr[T = t] against γ:
correct. Σ_t Pr[T = t]·KL(ν_t‖γ) = I(T; ξ) ≤ H(T) ≤ ln K: correct. Talagrand's inequality for N(0, σ²I) is
W₂² ≤ 2σ²·KL [cited, unchecked: the standard form, from memory], and the distance between means is at most W₂ by
Jensen: correct. **Stands.** By simulation the explained energy is 0.43 to 0.73 of 2σ²·H(T) for cells cut by K random
directions (`s7_misc.py`, (b)); the constant 2 is attained by half-spaces as K grows with ln K ≪ D. The same bound is
what 01 cites as "Talagrand's level-1 inequality".

## 2. Findings

Most serious first.

**R1. The floor does not cover a reader that stops; Remark (ii) is false, and the claim built on it falls.**
Take the pair model with a recognisable answer. A reader reads cells in decreasing likelihood ratio, stops when it
has read the answer's cell, and gives up below a price. Its recall is the static rule's; its cost is the mass read
*until the answer is found*. Four computations (`s4_adaptive.py`):

| Setting | recall | this reader | static floor Sh_fl | Theorem U (iv)'s floor A(r) |
|---|---|---|---|---|
| K = 2 half-space cells, ρ = 0.8, exact | 0.898 / 0.980 / 1.000 | 0.551 / 0.592 / 0.602 | 0.622 / 0.799 / 1.000 | 0.234 / 0.291 / 0.309 |
| D = 2, 32 sectors, ρ = 0.8, grid | 0.9 / 0.95 / 0.99 | 0.203 / 0.213 / 0.220 | 0.168 / 0.232 / 0.380 | 0.040 / 0.050 / 0.061 |
| D = 64, k-means K = 256, ρ = 0.8 [model] | 0.9 / 0.95 / 0.99 | 0.0266 / 0.0303 / 0.0344 | 0.0595 / 0.0914 / 0.1817 | 0.0115 / 0.0151 / 0.0201 |
| D = 64, k-means K = 1,024, ρ = 0.8 [model] | 0.9 / 0.95 / 0.99 | 0.0138 / 0.0159 / 0.0185 | 0.0294 / 0.0480 / 0.1068 | 0.0051 / 0.0069 / 0.0096 |

In the third and fourth rows the reader is below the static floor by factors of 2.1 to 5.8. (There the reader stops
when it reads a row of cosine at least 0.66 with the query; 0.6 to 0.7% of the planted answers fall short of that and
are paid for in full, and at most 1 query in 6,000 has another row above it.) In the second row it is below at recall
0.95 and 0.99 although sectors in the plane are a poor partition (their static optimum is 2.3 to 2.5 times the
floor). In every row it respects A(r) = ∫₀^r Sh_fl(K, ρ, u) du, which Theorem U (iv) proves to be the floor for this
class. A(r) is 4.7 to 11 times below Sh_fl(r) at K = 256 to 1,024, ρ = 0.78 to 0.90 and recall 0.9 to 0.99
(`s9_sphere_notes.py`, (c)).

*What this means for the track.* (a) "By any order, key or cluster summary … a factor of at most about 1.5; the rest
is which cells happen to hold the k rows" is a statement about static rules only. A reader that learns from what it
reads has, in the same model, a floor 5 to 11 times lower, so the pair model does not settle the audit's question
about the clairvoyant gap; it moves it to "how much of what a stopping reader could gain is attainable". (b) The model
overstates that gain: a planted answer is recognisable, a true k-th neighbour is not. On data, unfiltered, a fixed
cluster count took between 0.6 and 1.9 times the rows of the per-query stop (§6.9, Measured): the stop gains at most
1.9 and often loses, so the real figure is nearer 1 than 5. The honest reading is that the static floor is a floor for
the nprobe curve, which is what §6.11 measured, and says nothing about stops. (c) *On proposal 05.* Its Proposition
2.2 gives adaptive rules a lower floor because leaves of one clump share a hidden term that a reader learns by
reading. Theorem 1.3 does not contradict it and does not cover it: its statement is for read regions, which is the
static class. What contradicts both 05 and the computation above is Remark (ii) alone. The two mechanisms differ: here
the reader only stops (its side information is independent of the answer given the query, which is the hypothesis of
Theorem U (iv)); in 05's model C the answers are dependent given the query, the reader re-ranks, and neither the
static floor nor A(r) applies.

**R2. "Fixed independently of the answer" is a hypothesis, it is false in every built index, and its effect is not
small.** Theorem 1.3's partition and read regions may depend on anything independent of (Q, X). k-means centres are
means of the corpus rows, and the answer is one of them. In the pair model, scoring the same k-means partition and
key with the answer held out of the fit and with the answer in the fit (`s8_leak.py`; ρ = 0.8, recall 0.9 / 0.95):

| D | rows a cell (K) | answers held out | answers in the fit | in the fit over held out | floor Sh_fl | in the fit over floor |
|---|---|---|---|---|---|---|
| 64 | 938 (64) | 0.171 / 0.236 | 0.154 / 0.217 | 0.90 / 0.92 | 0.119 / 0.171 | 1.29 / 1.27 |
| 64 | 117 (512) | 0.064 / 0.101 | 0.044 / 0.069 | 0.69 / 0.68 | 0.042 / 0.066 | 1.05 / 1.04 |
| 64 | 20 (3,000) | 0.044 / 0.068 | 0.022 / 0.038 | 0.51 / 0.55 | 0.017 / 0.029 | 1.33 / 1.31 |
| 64 | 5 (8,000) | 0.071 / 0.100 | 0.030 / 0.047 | 0.42 / 0.47 | 0.010 / 0.018 | 3.00 / 2.65 |
| 256 | 938 (64) | 0.173 / 0.239 | 0.129 / 0.179 | 0.75 / 0.75 | 0.119 / 0.171 | 1.09 / 1.05 |
| 256 | 117 (512) | 0.081 / 0.119 | 0.044 / 0.069 | 0.55 / 0.58 | 0.042 / 0.066 | 1.06 / 1.05 |
| 256 | 20 (3,000) | 0.090 / 0.123 | 0.043 / 0.062 | 0.48 / 0.50 | 0.017 / 0.029 | 2.53 / 2.15 |

So the leak is worth 10% of the rows at about 940 rows a cell and 31% at about 120 when D = 64, and 25% and 45% when
D = 256: it grows with D/n̄ (the answer adds about ρ‖x‖²/n_c to its own cell's key). In none of these did the count
with answers in the fit go below the floor; it comes down to 1.04 to 1.09 of it. In the limit of one row a cell the
floor fails trivially: the centre is the row, the key is the score, and the share read is 1/N. The proposal noticed
the leak ("two configurations dipped below"; its floor values being 2 to 3% high by R7, I cannot say whether they were
below the true floor), dealt with it by holding answers out, and then stated the floor for "any summary of any
size". What the analogue of D is for a real index (a row's private energy against the spread of centre scores) I
did not measure. Three consequences.
(a) Remark (i) needs the hypothesis. (b) The floor is a floor for the *held-out* count; a built index's count may lie
under the held-out count by this margin, and a comparison "k-means over floor" must say which it used. (c) The share
in the theorem is a mass; in rows, Σ_c (n_c/N)·ξ_c ≥ min_c (n_c/(N·η_c))·Σ_c η_c ξ_c, a further factor of about
1 − √(2 ln K/n̄) below. Proposal 02's toy of §9.2 has its answers in the fit at 125 to 2,000 rows a cell, so its
"within 10% to 19%" carries the same margin.

**R3. The two floors are different theorems; "D does not appear" is a weakness; and with a spectrum the ρ of the floor
is ρ₁.** (i) *Not the same.* §5 gives a case each way. (ii) *Dimension.* Because the Borell floor has no D, it is
attained only when K nearly-half-space cells exist, that is when ln K ≪ D. In dimension 1 the true optimum on 64 slabs
is 2.5 to 9.8 times the floor over recall 0.99 to 0.3 (ρ = 0.8; 4.4 at 0.9), and in dimension 2 on 32 sectors 1.9 to
3.7 times. The first-order truth for ln K comparable to D is the bottleneck exponent, which is strictly smaller than
ρ²·ln K. So "Theorem 1.3 is sharp" holds in the regime of the proposal's first four table rows and not in general.
(iii) *Unequal correlations.* The theorem assumes E[QXᵀ] = ρ·I. For a jointly Gaussian pair with canonical
correlations ρ₁ ≥ ρ₂ ≥ … the same floor holds with ρ = ρ₁ (Theorem U (iii), referee's), and with no smaller number:
for (ρ₁, ρ₂) = (0.9, 0.3) eight slabs along the first direction read 0.79 to 0.87 of the "floor" at the
root-mean-square correlation 0.671 at recall 0.9 to 0.99 [computed] (`s3_lowdim_attack.py`, last block). A floor at ρ₁
is nearly empty on data whose leading correlation is close to 1, so on real spectra Theorem 1.3 cannot be what bounds
the gain of proposal 01's own Direction 2; the information floor with Proposition W is.

**R4. Conjecture 1.4 (a) is false; the equal-cell floor is not a floor for unequal cells at low recall.** With two
half-space cells of masses (η, 1 − η) and half-space read regions Borell's bound is attained, so the best share over
all two-cell partitions is computable exactly (`s2_unequal_cells.py`, (a)):

| ρ | recall 0.1 | 0.3 | 0.5 | 0.7 to 0.95 |
|---|---|---|---|---|
| 0.5 | 0.84 of Sh_fl(2) at η = 0.22 | 1.00 | 1.00 | 1.00 |
| 0.8 | 0.52 at η = 0.16 | 0.97 | 1.00 | 1.00 |
| 0.9 | 0.39 at η = 0.14 | 0.88 | 1.00 | 1.00 |
| 0.97 | 0.29 at η = 0.12 | 0.75 | 0.96 | 1.00 |

The mechanism is a cell that is never read: at a high price the rule reads only small cells, so a partition that
puts the mass it will not serve into one large cell has smaller cells elsewhere. The "evidence" given for the
conjecture (a cell of mass η costs about η^(1+ρ²), convex) ignores that option. For general K, Theorem U (iii, c)
gives a floor valid for every vector of masses, Sh_any = sup_λ (r − K·ĝ_λ(1/K))/λ; its ratio to Sh_fl [computed]
(`s2_unequal_cells.py`, (b)):

| ρ | K | recall 0.1 | 0.3 | 0.5 | 0.7 | 0.9 to 0.99 |
|---|---|---|---|---|---|---|
| 0.6 | 2 / 16 / 256 / 1,024 / 4,096 | 0.68 / 0.84 / 0.99 / 1.00 / 1.00 | 0.94 / 1.00 / 1.00 / 1.00 / 1.00 | 1.00 (all) | 1.00 | 1.00 (K = 2: 0.994 at 0.99) |
| 0.8 | 2 / 16 / 256 / 1,024 / 4,096 | 0.38 / 0.54 / 0.74 / 0.83 / 0.89 | 0.81 / 0.91 / 1.00 / 1.00 / 1.00 | 0.96 / 1.00 / 1.00 / 1.00 / 1.00 | 1.00 | 1.00 |
| 0.9 | 2 / 16 / 256 / 1,024 / 4,096 | 0.08 / 0.20 / 0.46 / 0.53 / 0.59 | 0.70 / 0.75 / 0.89 / 0.94 / 0.97 | 0.90 / 0.96 / 1.00 / 1.00 / 1.00 | 0.99 / 1.00 / 1.00 / 1.00 / 1.00 | 1.00 |

A ratio of 1 proves that Sh_fl is a floor for every vector of masses at that point. A ratio below 1 says only that
this proof fails there: Sh_any is a Lagrangian dual and need not be attained (for K = 2 the first table has the exact
values, which lie between). The recall below which equal cells cease to be extremal is 0.31, 0.14, 0.09, 0.06 at
ρ = 0.6; 0.50, 0.32, 0.26, 0.21 at ρ = 0.8; and 0.63, 0.49, 0.44, 0.38 at ρ = 0.9, for K = 16, 256, 1,024, 4,096.
So where the notes work (K ≥ 256, recall ≥ 0.5, ρ ≤ 0.9) the equal-cell floor is also the floor for unequal cells,
and comparing a k-means partition of uneven cells with Sh_fl is legitimate there. That is a computed fact, not a
proved one. (At K = 2 there is also an effect at very high recall: 0.9957 of Sh_fl at ρ = 0.6, r = 0.999, exact;
`s2b_k2_high_recall.py`.)

**R5. The water-filling law would not be new mathematics to first order.** §7 and §8. Proposal 02 lists as "what
would be new: unequal ϱ_i at finite n, the second-order term at a fixed recall, a partition in place of overlapping
buckets, and the identification of the fitted u with λ". Unequal ϱ_i with block-i.i.d. coordinates is the vector
Gaussian case of testing against independence [cited: Zaidi and Estella Aguerri, Theorem 2 with one encoder and no
side information], and Dubiner's Theorem 10.1 treats products of different matrices for discrete alphabets [cited].
A second-order (√n) converse for testing against independence under a rate limit exists for finite alphabets [cited:
Liu, van Handel and Verdú, Theorem 4.11]. A partition *is* the Ahlswede–Csiszár encoder. What is not in what I read:
a Gaussian strong converse, and anything single-shot.

**R6. The two closed forms are different laws.** Law (1.2) of proposal 01 and the cap law of proposal 02 are both
offered for "k-means cells read in centre order". At the radii of 02's own toy, with ρ = cos θ_N, they differ by
1.3 to 1.5, and the count lies between them (`s9_sphere_notes.py`, (b); recall 0.95, sphere of ℝ²⁰):

| N, K | counted | 02's cap law | Sh_fl(K, cos θ_N) | 01's Law (1.2) at ρ = cos θ_N |
|---|---|---|---|---|
| 16,000, 128 | 0.236 | 0.212 | 0.251 | 0.314 |
| 256,000, 2,048 | 0.053 | 0.043 | 0.044 | 0.062 |
| 256,000, 512 | 0.097 | 0.081 | 0.081 | 0.111 |
| 256,000, 128 | 0.169 | 0.144 | 0.146 | 0.196 |

Two readings. First, 02's cap law is numerically the Gaussian floor at ρ = cos θ_N (within 3% in the last three
rows): it predicts that centre-ordered k-means *attains* Theorem 1.3's floor, which 01's simulations deny (1.4 to
1.7). Second, the count in the first row is below the Gaussian floor at cos θ_N. That is not a counterexample: θ_N is
the tenth neighbour's angle and the other nine are closer, the answers are in the fit at 125 rows a cell (R2), and a
pair at a fixed angle on a 20-sphere is not the Gaussian pair (R11). But it shows that neither toy can referee the
other at the 10 to 20% level, and that the gate's test on fresh data should carry both forms.

**R7. The floor values printed in proposal 01 are 2.3 to 3.4% too high.** `pair_sim.py`'s `floor_share` evaluates the
inner tail on every fiftieth grid point and repeats it, a left-endpoint rule that understates the conditional
probability. By three quadratures that agree to 10⁻¹² (`s1_floor_values.py`, (a) and (f): Gauss–Legendre, scipy's
bivariate normal and scipy's `quad`) the floor at K = 256, ρ = 0.8 is 0.0595 / 0.0914 at recall 0.9 / 0.95, not 0.0609
/ 0.0934; at K = 1,024 it is 0.0294 / 0.0480, not 0.0301 / 0.0491; at K = 256, ρ = 0.9 it is 0.0207 / 0.0308, not
0.0214 / 0.0317. The proposal's own shares give a conditional probability of 0.9032 and 0.9519 where 0.9 and 0.95 are
meant. The "k-means over floor" column becomes 1.42 / 1.40, 1.53 / 1.52, 1.38 / 1.42, 1.70 / 1.69, 1.76 / 1.73 and
2.13 / 2.07. In §4.2, "copies read fall below the single-assignment floor (0.0611 against 0.0627)" becomes 0.0611
against 0.0613, which is no evidence either way. Nothing else changes.

**R8. Proposition 1.1's corollary uses the wrong constraint.** See §1. Repair (referee's): "the cost of a partition
for a query law at mean recall r is β⁻¹(r), with β the Neyman–Pearson function of P_{CQ} against P_C^rows ⊗ P_Q
(Theorem U (i)); E_q β_r(q) is the cost when each query must reach r, and is at least β⁻¹(r)."

**R9. The seed functional M_r is the thing it is meant to predict.** M_r is the r-quantile over (query, neighbour)
pairs of the mass of the cells whose key is at least the key of the neighbour's cell. Rows read at recall r by the
key order is that same quantity, up to counting cells in place of mass and the choice of sample. So Conjecture 1.5
(c)'s first half ("ln rows is an increasing function of M_r between seeds") is close to a tautology, and
Proposition 1.1 contributes nothing to it. What is a real proposal is narrower and worth keeping: *estimate the read
at build time on held-out rows used as queries*, and test whether that estimate ranks seeds for the real query
families. Whether (m_Z, s_Z) carry half the variance is an empirical question the theory does not bear on.

**R10. Proposition 2.1: hypotheses.** Add P^ans ≪ P^rows; say "at a maximiser, if one exists, for almost every row";
say the alternation converges in value and may stop at a fixed point that is not a maximiser. Problem V's remark "a
maximiser at price λ has the largest recall at its share" is right. The converse fails: a point of the frontier over
partitions maximises L at some price only where that frontier is concave, and for two cells it is not concave at low
recall (at ρ = 0.8, r = 0.1 the exact least share is 0.52 of Sh_fl and the Lagrangian dual is 0.38 of it; R4). So
alternating the two conditions cannot reach every efficient partition.

**R11. The sphere.** §1.8 of proposal 01 says a statement on the sphere is "plausible and unproved". Three cases
(referee's, §6). (a) If (Q, X) are a ρ-correlated Gaussian pair *normalised to unit length*, Theorem 1.3 holds with
the same ρ and nothing to prove: cells on the sphere are cones in Gauss space. [proved, unrefereed] (b) If Q given X
has a density that is non-decreasing in q·x, caps replace half-spaces by the Baernstein–Taylor inequality [cited,
unchecked: its statement seen only in the abstract of a later, withdrawn paper] and J_ρ is replaced by the two-cap
function; the concavity step then needs an argument I have only sketched. [sketch: gap named] (c) If the answer is
at a *fixed angle* from the query, caps are not extremal in low dimension: on S², for a cell that is a cap of radius
0.2 and answers at angle 1.0, the annulus of query directions at angle 0.8 to 1.2 from the cell's centre has mass
0.167 and catches every answer, where a concentric cap needs 0.319 (`s9_sphere_notes.py`, (a); closed forms). In
that law the likelihood ratio is not monotone in the centre score, and the best static order is not the centre
order. In high dimension the two agree to first order.

**R12. Minor.** (a) 01, §1.6: the lower bound of Andoni et al. is proved for the Hamming cube, by hypercontractivity;
see §3. (b) 01, Theorem 1.3 needs "rows have the law of the answers"; with a propensity dP^ans/dP^rows ≤ Λ the floor
is Sh ≥ Sh_fl computed with the answers' masses, divided by Λ (referee's remark; one line from Σ η_c ξ_c ≥
Λ⁻¹ Σ π_c ξ_c). (c) 02, Lemma 1.1: use h(r) in place of ln 2, as 01 does. (d) 02's toy C weights the white rows by
ϱ_i, not by ϱ_i/√(1 − ϱ_i²) as its own Conjecture 1.3 and Model 1.2 require; the difference is a factor 1.6 in share
when two correlations are 0.97 (§7, table).

## 3. The cited results, at the source

| Citation | What the source says | Use in the proposals |
|---|---|---|
| Borell 1985, as in Mossel and Neeman 2015 | Theorem 1.1: for any 0 < ρ < 1 and measurable A₁, A₂ ⊂ ℝⁿ, Pr_ρ(X ∈ A₁, Y ∈ A₂) ≤ Pr_ρ(X ∈ B₁, Y ∈ B₂), B_i = {x₁ ≤ Φ⁻¹(γ_n(A_i))}; reversed for −1 < ρ < 0. Theorem 1.2: E J(f(X), g(Y)) ≤ J(E f, E g) for f, g into [0, 1] [cited: statement read] | Applied within hypotheses. Two sets of given measure, any dimension. It says nothing by itself about K cells, unequal correlations, the sphere, or adaptivity; §6 does those reductions |
| Andoni, Laarhoven, Razenshteyn, Waingarten 2017 | List-of-points model (Definition 1.5): lists L_i = P ∩ A_i, a query scans the lists of I(q). Theorem 1.6/7.1: for random instances in the Hamming cube with d = ω(log n), space n^(1+ρ_u) and query time n^(ρ_q − o(1)) force c√ρ_q + (c − 1)√ρ_u ≥ √(2c − 1). Proof by hypercontractivity: Lemma 6.2, the *robust expansion* Φ_r(1/m, γ) ≥ γ^q·m^(1+q/p−q) for (q − 1)(p − 1) = σ² [cited: statements read] | The formula is quoted correctly. At ρ_u = 0 it gives ρ_q ≥ 1 − σ², σ = 1 − 1/c the correlation of a near pair: the exponent K^(1−ρ²) is a correct translation *for the Hamming cube*; for the sphere the paper proves the matching upper bound, and a lower bound only for one cell probe. The lower bound is not for the sphere and not through Borell |
| Panigrahy, Talwar, Wieder 2010 | Robust expansion Φ_r(δ, γ): how large a set must be to catch a share γ of the neighbours of a set of measure δ; lower bounds follow from it. Examples on the Hamming cube and ℓ∞ [cited: definition and theorems read, garbled in part] | Not cited by either proposal. Theorem 1.3's function ξ ↦ Ψ_η(ξ) *is* the robust expansion of Gauss space, computed exactly |
| Dubiner 2010 | Bucketing codes: T pairs of subsets (B_{0,t}, B_{1,t}) of the two point sets, a point may lie in several buckets; finite alphabets, product laws; Theorem 10.1 covers products of different matrices; the bound is tight in the limit (Theorem 10.2). No Gaussian or sphere example. For bits agreeing with probability p, n^(1/p+ε) comparisons suffice; optimality of 1/p is its Conjecture 7.1 [cited: read through a summary] | 02 cites it correctly as the nearest prior art and as unread. It is about all pairs between two sets, with replication; a partition is the case of one bucket a point on one side |
| Ahlswede and Csiszár 1986 | Testing against independence with one side compressed at rate R: exponent max{I(U; Y) : I(U; X) ≤ R}, and a strong converse [cited, unchecked: the paper itself not opened; this is how four later papers describe it] | 02's reading is right |
| Rahman and Wagner 2012; Zaidi and Estella Aguerri 2020 | Scalar Gaussian testing against independence (R–W, Theorem 7); the vector Gaussian case, with Gaussian test channels optimal (Z–E, Theorem 2; K = 1, no side information). Exponent regions for a fixed ε, no strong converse claimed [cited: Z–E statement read; R–W as Z–E describe it] | Not cited. They are the first-order water-filling law |
| Liu, van Handel, Verdú 2019 | Theorem 4.11: finite alphabet, testing against independence under a communication constraint, a converse with an explicit O(√n) term. Gaussian results for image size (Theorem 4.9, Corollary 4.10) and for source coding; no Gaussian form of 4.11 stated [cited: statement read] | Not cited. The second-order converse of Conjecture 1.3 (1), for finite alphabets |
| Chechik, Globerson, Tishby, Weiss 2005 | Theorem 3.1 and (14): the formulas of Model 1.2. Optimality of a Gaussian T is cited to an unpublished report [cited: read] | Model 1.2 is a correct restatement |
| Strong data processing, η = ρ₁² for Gaussians | Not opened | Now a corollary of Proposition W |
| Heilman, Mossel, Neeman 2014 | The standard simplex is not the most noise-stable partition for prescribed measures not all equal to 1/k [cited: abstract] | Bears on Conjecture 1.4 |
| Talagrand's transport inequality; Baernstein–Taylor | Not opened; [cited, unchecked] | Lemma 3.2; R11 (b) |

## 4. The falsification attempt

| Attack | Script | Outcome |
|---|---|---|
| Optimal static router on 36 partitions of the line (slabs, combs of 2 and 5 intervals a cell, symmetric two-interval cells; K = 2, 8, 64; ρ = 0.5, 0.8, 0.95), recall 0.3 to 0.99 | `s3_lowdim_attack.py` | least ratio to Sh_fl: 1.0000 (two half-lines, which attain it); every other at least 1.018 |
| The same in the plane: sectors, interleaved sectors, rings, product grids 4×4, 8×4, 16×2 (K = 8 to 32, ρ = 0.8) | same | least ratio 1.23 |
| Random Voronoi cells of unequal mass (K = 12, 40): each cell against Borell's bound, and the sum against Σ_c J | same | no cell above its bound (largest excess 0); recall 0.71 against Σ_c J = 0.84, and the like |
| Cells aligned with the correlation structure, (ρ₁, ρ₂) = (0.9, 0.3) | same | floor at ρ₁ holds (least ratio 1.53); the "floor" at the r.m.s. correlation is broken (0.79) |
| Unequal cells, K = 2 exact; all K at the level of the bound | `s2_unequal_cells.py`, `s2b_k2_high_recall.py` | the equal-cell floor is broken at low recall (R4) |
| Routers that read several cells, randomised routers | all of the above | the optimal router reads as many cells as the price allows; covered by the theorem and never below it |
| A reader that stops when it finds the answer | `s4_adaptive.py` | below the static floor by 2.1 to 5.8 (R1); never below A(r) |
| The answer among the fitted rows | `s8_leak.py` | 8 to 58% fewer rows than held out; down to 1.04 of the floor and not below (R2) |
| The information inequality along the whole static frontier, K = 2 to 4,096 slabs | `s5_information.py`, (a) | kl(r‖Sh) − I(C; Q) ≤ −0.07 everywhere |
| Proposition W on scalar and product quantisers | `s5_information.py`, (c), (d) | I(C; Q) below W(ln K) in all 27 cases; closest 0.999 (256 slabs) |
| Theorem U (iv) (the referee's own) | `s4_adaptive.py`, (b) | the stopping reader is 1.3 to 4.1 times the partition's own adaptive floor ∫₀^r β⁻¹, never below |

A computed counterexample was found for Remark (ii), for Conjecture 1.4 (a), and for the use of a mean correlation;
none for Theorem 1.3, Proposition 1.2/Lemma 1.1, Lemma 5.1, Proposition 2.1, Lemma 3.2 or the statements of §6.

## 5. Are the two floors the same theorem?

No. Both are relaxations of one exact statement (Theorem U (i)): the pair (share, recall) of any static rule lies
under the Neyman–Pearson function β of the law P₁ of (answer's cell, query) against the law P₀ of (a row's cell, an
independent query).

- *The information floor* (01 Proposition 1.2, 02 Lemma 1.1) applies the data-processing inequality for relative
  entropy to β. It holds for every pair law, and it sees the dimension through I(C; Q). It loses the factor 1/r,
  because relative entropy controls the *mean* of the log-likelihood ratio and a test at recall r is governed by its
  r-quantile.
- *The Borell floor* (01 Theorem 1.3) bounds β itself, cell by cell, by the half-space value. It is exact in r. It
  needs the isotropic Gaussian pair, and it cannot see the dimension, because one cell alone may be a half-space
  whatever K is; what stops K cells from all being half-spaces is not used.

Neither implies the other, and each is the stronger somewhere [computed] (`s5_information.py`, (a), (b); ρ = 0.8
unless said):

| Setting | recall | least share of the partition (exact) | information floor | Borell floor Sh_fl |
|---|---|---|---|---|
| D = 1, 64 slabs | 0.5 / 0.9 | 0.205 / 0.526 | 0.101 / 0.421 | 0.023 / 0.119 |
| D = 1, 4,096 slabs | 0.5 / 0.9 | 0.205 / 0.525 | 0.100 / 0.420 | 0.0014 / 0.0143 |
| D ≫ ln K, K = 256 (I(C; Q) ≤ ρ²·ln K) | 0.5 / 0.9 / 0.95 | not known (k-means: 0.085 at 0.9 [model]) | 0.00021 / 0.0135 / 0.0194 | 0.0090 / 0.0595 / 0.0914 |
| D ≫ ln K, K = 4,096, ρ = 0.9 | 0.9 / 0.95 | not known | 0.00039 / 0.00067 | 0.0030 / 0.0049 |

So in dimension 1 the information floor is within 20% of the truth at recall 0.9 and the Borell floor is 4 to 37 times
too low (in dimension 1 no label knows more than I(X; Q) = 0.51 nats, whatever K is, while the Borell floor keeps
falling as K^(−ρ²)); with D ≫ ln K the Borell floor is the stronger by 4 to 8 at recall 0.9 to 0.95, and by the
proposal's simulations it is within 1.4 to 1.7 of k-means. I could not derive either from the other, and the two
examples show that no such derivation exists without further hypotheses. A common strengthening would be a bound on β
that uses both the partition constraint and the dimension; for K cells of equal mass in ℝ^D that is the multi-probe
form of the standard simplex problem, which is open.

## 6. The statement the program should carry

Everything here is the referee's, and [proved, unrefereed] with Borell's theorem and the entropy power inequality
[cited]. It replaces 01's Propositions 1.1 (corollary), 1.2, Theorem 1.3 with its remarks, and 02's Lemma 1.1.

**Setting.** 𝒳 is the space of rows and P^rows a law on it. A query Q and one of its answers X have a joint law;
P^ans is the law of X. A **partition** is a measurable map c from 𝒳 to {1, …, K}, fixed before (Q, X) is drawn;
η_c = P^rows(c = c) and π_c = P^ans(c = c) are a cell's shares of rows and of answers, and C = c(X). **Side
information** is any random Y with Y independent of X given Q: the reader's coins, the other rows of the corpus, the
query's other answers if the answers are independent given the query. A **static rule** is a measurable
φ(q, y, c) ∈ [0, 1], the probability that cell c is read. Its recall is r = E φ(Q, Y, C) and its share is
Sh = E Σ_c η_c·φ(Q, Y, c), the expected mass of the cells read. Let P₁ be the law of (C, Q), P₀ = η ⊗ P_Q, and

    β(s) = sup { ∫ g dP₁ : g measurable from {1..K} × 𝒬 to [0, 1], ∫ g dP₀ ≤ s },

the Neyman–Pearson function of P₁ against P₀. It is concave and non-decreasing, and the supremum is attained by
g = 1{dP₁/dP₀ > t} with a randomised boundary.

**Theorem U** (the static floor, and the floor for a reader that stops). (referee's) [proved, unrefereed]

(i) *Neyman–Pearson form.* Every static rule has r ≤ β(Sh), and for every s the rule "read c when
P(C = c | q)/η_c > t, with the boundary randomised" has share s and recall β(s).

(ii) *Information form.* kl(r‖Sh) ≤ KL(P₁‖P₀) = I(C; Q) + KL(π‖η), whence
Sh ≥ exp(−(I(C; Q) + KL(π‖η) + h(r))/r).

(iii) *Gaussian form.* Let (X, Q) be jointly Gaussian with canonical correlations 1 > ρ₁ ≥ ρ₂ ≥ … ≥ 0, let the rows
have the law of X (so π = η), and let ξ_c = E φ(Q, Y, c). Write ρ for ρ₁ and Ψ_η(ξ) = J_ρ(η, ξ)/η. Then
r ≤ Σ_c J_ρ(η_c, ξ_c), and consequently

  (a) r ≤ Ψ_{η_min}(Sh), with η_min the least mass among the cells the rule ever reads;
  (b) for cells of equal mass, r ≤ Ψ_{1/K}(Sh) = Pr[G₂ ≥ Φ̄⁻¹(Sh) | G₁ ≥ a_K], that is Sh ≥ Sh_fl(K, ρ₁, r);
  (c) for cells of any masses, Sh ≥ sup_{λ>0} (r − K·ĝ_λ(1/K))/λ, where g_λ(η) = max_ξ [J_ρ(η, ξ) − λ·η·ξ] and ĝ_λ is
      the least concave function above g_λ on [0, 1].

The same holds when the rows and the queries are images of such a pair under any measurable maps applied to X and to
Q separately, in particular when both are normalised to the unit sphere.

(iv) *A reader that stops.* Let the corpus be X together with rows Y₁, …, Y_{N−1}, and let a reader, knowing Q and its
coins, name cells one at a time, see the rows of each cell it names, and stop when it chooses, each choice depending
on what it has seen. Suppose (Y₁, …, Y_{N−1}, coins) is independent of X given Q. Let its recall be r = Pr[the cell
of X is read] and its cost, written Cost, the mass Σ η_c of the cells it reads. Then

    E Cost ≥ A(r) = ∫₀^r β⁻¹(u) du,        β⁻¹(u) = inf{s : β(s) ≥ u},

and A(r) ≤ r·β⁻¹(r). In the Gaussian case with equal cells, A(r) ≥ ∫₀^r Sh_fl(K, ρ₁, u) du. With k answers a query
that are independent given the query and recall the mean share found, the same bound holds.

*Proof.* (i) Put g(c, q) = E[φ(q, Y, c) | Q = q]. Because Y is independent of X given Q, it is independent of C given
Q, so E[φ(Q, Y, C) | Q, C] = g(C, Q) and r = ∫ g dP₁. And Sh = E Σ_c η_c·E[φ(Q, Y, c) | Q] = ∫ g dP₀. So r ≤ β(Sh) by
the definition of β. The Neyman–Pearson lemma gives the maximiser: for any g with ∫ g dP₀ ≤ s and g* the threshold
rule with ∫ g* dP₀ = s, ∫ (g* − g)(dP₁/dP₀ − t) dP₀ ≥ 0, the integrand being non-negative at every point (if π is not
dominated by η, the cells of zero row mass are read first, at no cost). Concavity: a mixture of two rules is a rule.

(ii) The map (c, q) ↦ a coin of bias g(c, q) sends P₁ to Bernoulli(r) and P₀ to Bernoulli(Sh), and relative entropy
does not increase under a channel. KL(P₁‖η ⊗ P_Q) = KL(P₁‖π ⊗ P_Q) + KL(π‖η) = I(C; Q) + KL(π‖η). Last,
kl(r‖Sh) ≥ r ln(1/Sh) − h(r).

(iii) *Step 1, a bilinear form of Borell's theorem.* Let (X′, Q′) be ρ-correlated standard Gaussian vectors in ℝ^m,
0 < ρ < 1, and f, g measurable into [0, 1]. Then E[f(X′)·g(Q′)] ≤ J_ρ(E f, E g). Indeed, fix g and put
h(x) = E[g(Q′) | X′ = x]. Among f into [0, 1] with E f = η, E[f·h] is largest for f = 1 on {h > t} and 0 on
{h < t}; γ has no atoms, so there is a set A between {h > t} and {h ≥ t} with γ(A) = η, and
E[f(X′) g(Q′)] ≤ E[1_A(X′) g(Q′)]. The same argument in the other variable gives a set B with γ(B) = E g and
E[1_A(X′) g(Q′)] ≤ Pr[X′ ∈ A, Q′ ∈ B]. Borell's theorem bounds this by J_ρ(η, E g).

*Step 2, the largest correlation.* In canonical coordinates X is standard and Q_i = ρ_i X_i + √(1 − ρ_i²)·Z_i with Z
standard and independent of X (pad the shorter vector with independent standard coordinates, on which nothing
depends; if ρ₁ = 0 there is nothing to prove). Put s_i = ρ_i/ρ₁ ∈ [0, 1], X′_i = s_i X_i + √(1 − s_i²)·V_i and
Q*_i = ρ₁ X′_i + √(1 − ρ₁²)·Z′_i, with V, Z′ standard and independent of each other and of X. Then (X, Q*) has the law
of (X, Q), the pair (X′, Q*) is ρ₁-correlated standard, and X, X′, Q* form a Markov chain. So for a cell A and
g_c(q) = g(c, q),

    Pr[X ∈ A, cell read] = E[1_A(X)·g_c(Q*)] = E[f̃(X′)·g_c(Q*)],    f̃(x′) = Pr[X ∈ A | X′ = x′],

with E f̃ = γ(A) = η_c and E g_c = ξ_c. Step 1 gives at most J_{ρ₁}(η_c, ξ_c). Sum over cells.

*Step 3, images.* If rows are a(X) and queries b(Q), a partition of the rows is the partition c∘a of X-space with
the same masses, and a rule on b(Q) is a rule on Q. Nothing else changes.

*(a).* Ψ_η(ξ) = Pr[G₂ ≥ Φ̄⁻¹(ξ) | G₁ ≥ Φ̄⁻¹(η)]. Given G₁ = g the probability is Φ̄((b − ρg)/√(1 − ρ²)), increasing in g,
and the law of G₁ given G₁ ≥ a increases stochastically with a; so Ψ_η(ξ) is non-increasing in η. It is concave in ξ
(the proposal's step 3) with Ψ_η(0) = 0. Let m ≤ 1 be the mass of the cells with ξ_c > 0. Then
r ≤ Σ_c η_c Ψ_{η_c}(ξ_c) ≤ Σ_c η_c Ψ_{η_min}(ξ_c) ≤ m·Ψ_{η_min}(Sh/m) ≤ Ψ_{η_min}(Sh), by Jensen and by
m·Ψ(s/m) ≤ Ψ(s) for concave Ψ vanishing at 0. *(b)* is (a) with η_min = 1/K, or the proposal's Jensen step.
*(c).* For λ > 0, r − λ·Sh = Σ_c [J_ρ(η_c, ξ_c) − λ η_c ξ_c] ≤ Σ_c g_λ(η_c) ≤ Σ_c ĝ_λ(η_c) ≤ K·ĝ_λ(1/K), by Jensen for
the concave ĝ_λ and Σ_c η_c = 1.

(iv) Run the same reader, with the same Q and coins, on the corpus without X; call it the ghost. A cell other than
c(X) holds the same rows in both corpora, so by induction the two readers name the same cells until one of them
names c(X). Hence the reader reads c(X) if and only if the ghost does, and if the ghost names c(X) at its step t
the reader's cost is at least the mass M_t of the ghost's first t cells. For s ∈ [0, 1] let W_s be the set of the
ghost's cells c_t with M_t ≤ s. W_s is a function of (Q, Y, coins), so it is a static rule with side information
(Y, coins), of mass at most s for every outcome; by (i) and the monotonicity of β, Pr[c(X) ∈ W_s] ≤ β(s). The event
{Cost ≤ s} is contained in {the ghost never reads c(X)} ∪ {c(X) ∈ W_s}, of probability at most (1 − r) + β(s). So
Pr[Cost > s] ≥ (r − β(s))₊ and

    E Cost = ∫₀¹ Pr[Cost > s] ds ≥ ∫₀¹ (r − β(s))₊ ds = ∫₀^r β⁻¹(u) du,

the last by Fubini, since the set {s : β(s) < u} has length β⁻¹(u). A(r) ≤ r·β⁻¹(r) because β⁻¹ is non-decreasing.
In the Gaussian case β(s) ≤ Ψ_{1/K}(s), so β⁻¹(u) ≥ Sh_fl(K, ρ₁, u). With k answers, apply the argument to each
answer X_j with the other answers added to the side information, which is allowed when they are independent of X_j
given Q, and average over j. ∎

**Which readers each part covers.**

| Reader | Covered by | Floor |
|---|---|---|
| Any order or key, any per-query budget, several cells a query, randomised; data that are functions of the space, of the population, or of rows other than the answers | (i), (ii), (iii) | β⁻¹(r); the information floor; Sh_fl(K, ρ₁, r) |
| The same, and it stops (or re-plans) from the rows it has read, while what it has read tells it nothing about an unread answer beyond the query | (iv) | A(r), 5 to 11 times lower |
| Summaries or cells that depend on the answer rows themselves (every fitted index, to a degree; any per-row stored datum) | none | R2 measures the degree for a centre |
| Answers dependent given the query, so that one found answer points to others (05's model C); a row stored in several cells; part of a cell read | none | 05's Proposition 2.2 for the first, in its model |

**What the parts buy.** (i) is the exact statement and is attained, so it is the definition of "the best any static
router can do on this partition"; any router trained on (query, neighbour) pairs gives a point under β. (ii) is the
only part that holds on real data without a model. (iii, b) is 01's Theorem 1.3, extended to unequal correlations,
randomised routers and the sphere; (iii, c) says what holds for uneven cells. (iv) is the statement for the built
stop.

*Not proved:* that (iii) is attained for K ≥ 3 at any finite D (it is attained for K = 2); any bound that uses the
dimension together with exactness in r; (iii) for a fixed-angle pair on the sphere.

## 7. The water-filling conjecture

**Proposition W** (what a label can know: the single-shot water-filling bound). (referee's) [proved, unrefereed; the
entropy power inequality cited, unchecked] Let X have independent standard normal coordinates X₁, …, X_n and
Q_i = ϱ_i X_i + √(1 − ϱ_i²)·Z_i, with Z standard normal and independent of X and 0 ≤ ϱ_i < 1. Let T be any random
variable with T independent of Q given X. Then

    I(T; Q) ≤ W(I(T; X)),    W(R) = max { Σ_i f_i(R_i) : R_i ≥ 0, Σ_i R_i ≤ R },    f_i(R) = −½ ln(1 − ϱ_i²(1 − e^(−2R))),

and the maximum is at R_i = ½ ln⁺(ϱ_i²(1 − λ)/(λ(1 − ϱ_i²))) with λ set by Σ_i R_i = R. In particular the cell C of any
partition into K cells has I(C; Q) ≤ W(H(C)) ≤ W(ln K) ≤ ϱ₁²·ln K, for every n and K. W is the function IB of
proposal 02's Model 1.2, and Gaussian T attain it.

*Proof.* *One coordinate.* Let U be a random variable such that Z_i is independent of (U, X_i), with I(U; X_i) finite.
Given U = u the variable ϱ_i X_i has a density and is independent of √(1 − ϱ_i²)·Z_i, so by the entropy power
inequality exp(2h(Q_i | U = u)) ≥ ϱ_i²·exp(2h(X_i | U = u)) + 2πe(1 − ϱ_i²). The function t ↦ ½ ln(ϱ_i² e^(2t) + c) is
convex, so by Jensen h(Q_i | U) ≥ ½ ln(ϱ_i² e^(2h(X_i | U)) + 2πe(1 − ϱ_i²)). With h(X_i | U) = ½ ln(2πe) − I(U; X_i)
and h(Q_i) = ½ ln(2πe), this is I(U; Q_i) ≤ f_i(I(U; X_i)). If I(U; X_i) is infinite, f_i(∞) = I(X_i; Q_i) ≥ I(U;
Q_i).

*Chain.* The Q_i are independent, so I(T; Q) = Σ_i I(T; Q_i | Q_{<i}) = Σ_i I(U_i; Q_i) with U_i = (T, Q_{<i}). T is
independent of Z given X and X is independent of Z, so (T, X) is independent of Z; (U_i, X_i) is a function of
(T, X, Z_{<i}), so it is independent of Z_i. The one-coordinate bound applies with R_i = I(U_i; X_i).

*The rates sum to at most I(T; X).* R_i ≤ I(T, Q_{<i}, X_{<i}; X_i) = I(T, X_{<i}; X_i) + I(Q_{<i}; X_i | T, X_{<i}).
Given X_{<i}, Q_{<i} is a function of Z_{<i}, and I(Z_{<i}; X_i | T, X_{<i}) ≤ I(Z_{<i}; T, X) = 0. And I(T, X_{<i};
X_i) = I(T; X_i | X_{<i}) because the X_i are independent. Summing, Σ_i R_i ≤ Σ_i I(T; X_i | X_{<i}) = I(T; X).

*The maximum.* f_i is increasing, with f_i′(R) = ϱ_i² e^(−2R)/(1 − ϱ_i² + ϱ_i² e^(−2R)) decreasing, so f_i is concave
and the Kuhn–Tucker conditions are f_i′(R_i) = λ where R_i > 0 and ϱ_i² = f_i′(0) ≤ λ where R_i = 0; solving gives the
rates stated. f_i′ ≤ ϱ_i² ≤ ϱ₁² gives W(R) ≤ ϱ₁²·R. For T_i = X_i + noise the entropy power inequality is an
equality, so Gaussian T attain W. I(C; X) = H(C) ≤ ln K for a partition. ∎

With Theorem U (ii) this is a floor that holds for every partition, every static rule, every n and K:

    kl(r ‖ Sh) ≤ W(ln K)      (rows distributed as answers; otherwise add KL(π‖η)).

**The conjecture, part by part.**

1. *Converse with the right constant, −ln Sh_r ≤ IB(ln K) + O(√IB).* The weak form, −ln Sh_r ≤ (IB(ln K) + h(r))/r,
   is the display above: **proved**. With constant 1 it is the strong converse for testing against independence
   under a rate limit. For finite alphabets and i.i.d. letters it is a theorem, with the √n term [cited: Ahlswede and
   Csiszár 1986 as described by later papers; Liu, van Handel and Verdú, Theorem 4.11]. **Named open step:** the same
   for a memoryless Gaussian pair, with coordinates of unequal correlation. Liu et al. give the Gaussian tool (their
   Corollary 4.10) and do not state the theorem. I did not attempt it. A route by Hölder's inequality needs
   Σ_c ‖P(c | ·)‖_α^α over partitions, and hypercontractivity bounds that only through ϱ₁, which gives ρ₁²·ln K and
   not the water-filling; so the open step is real.
2. *Achievability.* For coordinates in long i.i.d. blocks the first-order exponent IB is attained by
   quantise-and-test with Gaussian test channels [cited: Zaidi and Estella Aguerri, Theorem 2; Rahman and Wagner for
   the scalar case]. That the scheme can be a deterministic partition is standard. The second-order term −z_r·√V is a
   **conjecture**; I found no source.
3. *The exponent is the water level.* dW/dR = λ is the envelope theorem, so this is a corollary of the first-order
   law *in the limit*. **Reduces to 1 and 2.**

*The regime matters more than the open step.* The conjecture is for n, ln K and ln(N/k) growing in proportion. An
index has ln K ≈ 7 nats and several hundred coordinates each with its own ϱ_i: nothing repeats, and the rate per
active coordinate is a bit or two. There the correction is as large as the main term. For a product quantiser of
K = 4,096 cells in six coordinates (`s5_information.py`, (d); I(C; Q) exact, the read under the optimal static router
by Monte Carlo):

| ϱ_i | IB(ln K), nats | allocation rule | bits a coordinate | I(C; Q) | −ln Sh at recall 0.5 / 0.9 |
|---|---|---|---|---|---|
| 0.95, 0.9, 0.8, 0.6, 0.4, 0.2 | 2.685 | exhaustive optimum | 4 3 3 2 0 0 | 2.493 | 4.06 / 2.38 |
| | | weights ϱ²/(1 − ϱ²) (01; 02's conjecture) | 4 3 2 2 1 0 | 2.486 | 4.08 / 2.37 |
| | | weights ϱ² (02's toy C; small-ϱ form) | 3 3 3 2 1 0 | 2.458 | 4.04 / 2.35 |
| | | equal (plain k-means on white rows) | 2 2 2 2 2 2 | 2.126 | 3.68 / 2.08 |
| 0.97, 0.97, 0.6, 0.6, 0.6, 0.6 | 3.416 | exhaustive optimum = weights ϱ²/(1 − ϱ²) | 4 4 1 1 1 1 | 3.155 | 4.77 / 3.04 |
| | | weights ϱ², and equal | 2 2 2 2 2 2 | 2.616 | 4.19 / 2.54 |
| 0.8 six times | 2.749 | every rule | 2 2 2 2 2 2 | 2.443 | 4.15 / 2.22 |

At recall 0.5 the read's exponent *exceeds* IB(ln K) by 1.35 to 1.40 nats, a factor 4 in share, which the O(√IB)
permits (√IB is 1.6 to 1.8 here, and the proved weak form allows 6.8 to 8.2 nats) and which shows that "−ln Sh = IB"
is not a usable law at these sizes; and a scalar quantiser at one bit keeps 0.82 of f(ln 2) (ρ = 0.8). So the proved
weak form and Theorem U (i) (compute β from pairs) are what the track can use; the limit law is a guide to the
*allocation*.

**The optimal partition if the conjecture holds, and whether the two proposals agree.**

**Proposition M** (the two weightings are one allocation). (referee's) [proved, unrefereed] In the setting of
Proposition W, the Gaussian test channels that minimise the weighted squared error Σ_i w_i·E(X_i − X̂_i)² at rate R,
with w_i = ϱ_i²/(1 − ϱ_i²), have the rates R_i of the Gaussian bottleneck at the same R.

*Proof.* A test channel that leaves coordinate i a mean squared error D_i ≤ 1 has rate ½ ln(1/D_i) there. Reverse
water-filling for the weighted error gives w_i D_i = θ on the active coordinates and D_i = 1 where w_i ≤ θ, so
R_i = ½ ln⁺(w_i/θ). The bottleneck's rates are ½ ln⁺(ϱ_i²(1 − λ)/(λ(1 − ϱ_i²))) = ½ ln⁺(w_i/θ) at θ = λ/(1 − λ), and
the active sets agree because w_i > θ exactly when ϱ_i² > λ. Equivalently: the bottleneck minimises
Σ_i ½ ln(1 + w_i D_i) = I(X; Q | T) and the weighted error minimises Σ_i w_i D_i under the same constraint, and both
have the stationarity condition w_i D_i = constant. ∎

So proposal 01's weight ρ_i²/(1 − ρ_i²) and proposal 02's canonical-correlation form **agree exactly**, as rate
allocations. In matrix form, with Σ_QX Σ_X⁻¹ the regression of the query on its answer and Σ_{Q|X} the covariance of
its residual, the metric is M_ch = Σ_X⁻¹ Σ_XQ Σ_{Q|X}⁻¹ Σ_QX Σ_X⁻¹ (the channel's metric; not chapter 0's M), and
**the partition the model recommends is k-means on the rows mapped by x ↦ Σ_{Q|X}^(−½)·Σ_QX·Σ_X⁻¹·x**: cluster each
row by the query it predicts, in units of the prediction's noise. Directions with ϱ_i² at or below the water level
λ(K) get no cells; the router reads in decreasing P(c | q)/η_c. The table above bears it out within product
quantisers: that weighting finds the exhaustive optimum or comes within 0.007 nats of it; the small-ρ weight ϱ_i²
(02's toy C, and P1.7's form) loses 0.54 nats, a factor 1.64 in rows at recall 0.9, when two correlations are 0.97;
plain k-means on white rows loses 0.37 nats on a graded spectrum (1.35 in rows at recall 0.9). Two cautions.
Proposition M is about Gaussian test channels; that the Voronoi cells of k-means in the metric M_ch approach the
bottleneck's partition at finite K is 01's named gap and stays one. And M_ch needs Σ_{Q|X}, the scatter of queries
about what their answers predict, estimated from (query, neighbour) pairs; with 7,300 pairs in 768 dimensions (02,
§1.9) it is not estimable without shrinkage or a low rank.

## 8. Known against new

| Statement | Status in the literature |
|---|---|
| Theorem U (i): the static frontier is a Neyman–Pearson function | the Neyman–Pearson lemma; as a description of a probe rule it is Theorem 6.2.4 of the notes. Routine |
| U (ii) = 01 P1.2 = 02 L1.1 | data processing for relative entropy; the converse half of Ahlswede and Csiszár's setting. Routine consequence |
| U (iii, b) = 01 Theorem 1.3 | the *robust expansion* of Panigrahy, Talwar and Wieder (2010), evaluated for Gauss space by Borell's theorem. The exponent K^(−ρ²) is Andoni et al. (2017), Lemma 6.2, by hypercontractivity. The exact finite-K form through Borell I did not find stated for partition indexes in one search; it is two lines from a 1985 theorem. Routine consequence, possibly unstated |
| U (iii): ρ₁ for unequal correlations; cones for the sphere; (a), (c) for unequal cells | routine (a Markov coupling; a change of variables; Jensen). The falsity of "equal cells are extremal" at low recall is in line with Heilman, Mossel and Neeman |
| U (iv): the integral floor for a reader that stops | the layer-cake formula on top of (i). I did not search for it; it is elementary. Optimal search for one hidden object in order of probability over cost is classical |
| Proposition W | the Gaussian information bottleneck (Chechik et al. 2005), whose optimality proof by the entropy power inequality is attributed there to an unpublished report; the same argument is the usual one for Gaussian source coding with a helper [from memory]. Known |
| First-order water-filling exponent | published: Ahlswede and Csiszár 1986; Rahman and Wagner 2012; Zaidi and Estella Aguerri 2020 |
| Proposition M | an observation; I did not find it stated, and it is three lines |
| Law (1.2) as a description of measured probe counts; the cap law's u and v | new as far as two short searches show, and empirical: their standing is the gate's, not a proof's |
| The metric M_ch for a query-aware partition | the Gaussian bottleneck's projection is canonical correlation analysis with a known scaling (Chechik et al.); its use to *partition a vector index* I did not find. Empirical competitors exist (learned and query-aware partitions; 01 cites two) |

**Is any of it publishable in its own right?** Not as mathematics. Every proved statement here is a short corollary
of a named theorem, and the one piece that would be a theorem of substance, a sharp single-shot floor that sees both
the dimension and the recall, is not proved and in its cleanest form is an open problem of Gaussian geometry. What
could carry a paper is empirical, and depends on results the track does not have yet: (1) if the gate confirms a
one-parameter law of probe cost across cluster sizes and corpora, then "an inverted file's nprobe curve is the
Gaussian robust-expansion curve with one fitted correlation, and here is the floor it sits 1.4 times above" is a
clean short paper for a systems or information-retrieval venue; (2) if k-means in the metric M_ch reads 1.25 times fewer
rows for out-of-distribution queries on real data, the closed-form metric with its derivation is a contribution next
to the learned partitions, which have no such form. Neither exists today. The floor and the stopping-reader
separation would be the theory section of such a paper, not a paper.

## 9. The empirical claim

I copied the eight rows of Replay A from `06-approximate.md` §6.11 and refitted (`s6_refit.py`; bounded scalar
minimisation of the squared error of ln share, K = N/n̄, recall 0.95).

| | ρ (proposal) | ρ (referee) | law over measured, n̄ = 250 / 1,000 / 4,000 / 16,000 | rms log error |
|---|---|---|---|---|
| glove | 0.777 | 0.777 | 1.02 / 0.97 / 0.97 / 1.05 | 0.036 |
| yahoo | 0.896 | 0.896 | 0.98 / 0.99 / 1.03 / 1.03 | 0.025 |
| LAION text | 0.851 | 0.851 | 1.00 / 0.99 / 1.04 / 0.96 | 0.030 |
| sift | 0.887 | 0.887 | 0.75 / 1.02 / 1.22 / 1.33 | 0.226 |
| N/16: glove, yahoo, LAION | 0.742, 0.865, 0.821 | 0.742, 0.866, 0.821 | (two points each) | 0.017 to 0.053 |

**The fit was done as described and the numbers are right** (one ratio differs in the last digit: 1.00 for 0.99).
The exact floor form fits with rms 0.060, 0.051, 0.078 (proposal: 0.052 to 0.078). Three things the proposal does
not say, none of which contradicts it:

- *Leave one cluster size out.* Fitting ρ on three sizes and predicting the fourth gives 0.95 to 1.06 on the three
  cosine sets (sift 0.61 to 1.38). The law predicts, within 6%, on these twelve points.
- *It is four points a dataset, and a straight line does as well.* A power law in K with two free numbers has rms
  0.045, 0.013, 0.022 on the same points, against the law's 0.036, 0.025, 0.030 with one. One parameter doing the
  work of two is the claim's whole content, and it rests on twelve points; the law's curvature (its local exponent
  moves by 0.05 over the range) is below what four points resolve.
- *ρ is not a constant of the corpus.* It falls by 0.03 on the N/16 subsamples, which the proposal reports and reads
  as densification. By the proposal's own sensitivity (d ln Sh/dρ of −11 to −19) 0.03 is a factor 1.4 to 1.8 in
  rows, so a law "with one fitted number per corpus" needs ρ(N), and that is a second fitted function. The fitted ρ
  is also not the pair correlation of Theorem 1.3 (Law (1.2) is not the floor, and by R3 the theorem's ρ on real data
  is ρ₁); it is a shape parameter.

## 10. What the track should stop believing, and what it can keep

Stop believing:

1. That Theorem 1.3 bounds "any router". It bounds static routers whose data are independent of the answers. A
   reader that stops is outside it and, in the same model, has a floor 5 to 11 times lower (R1).
2. That the model shows the clairvoyant gap is unattainable by ordering work. It shows that for the nprobe curve in
   an isotropic model. Whether a stop can take more is open in theory and was at most 1.9 times on data (§6.9).
3. That the two proposals found the same floor. They share one inequality (the information form); Theorem 1.3 is a
   different statement, stronger in one regime and far weaker in another (R3).
4. That "the floor does not depend on the dimension" is a strength, or that Theorem 1.3 is sharp in general (R3).
5. That equal cells are extremal (R4), or that the floor's ρ on real data is a mean correlation (R3).
6. That the water-filling law, if proved, would be new mathematics (R5), or that it is a law at K ≈ 10³ (§7).
7. That M_r is a functional supplied by the theory (R9).
8. The printed floor values, by 2 to 3% (R7).

Keep:

1. Theorem U (i) as the definition of the best static router on a partition, and as a measurement: β is the ceiling
   for every key on that partition, any router trained on (query, neighbour) pairs gives a point under it, and the
   gap between the built order and the best trained router on held-out pairs is a model-free lower estimate of what
   a better key could gain. (β itself needs P(c | q), a regression in the query's dimension.)
2. Theorem 1.3 as the floor for the fixed-count curve in the isotropic model, with ρ₁ in general.
3. The information floor as the only model-free statement; with Proposition W it is the only one that sees a
   spectrum, in the Gaussian model.
4. The allocation ρ_i²/(1 − ρ_i²), on which the two proposals agree and which the product-quantiser computation
   supports; and the metric M_ch as the thing to test for out-of-distribution queries.
5. Law (1.2) as a fitted description awaiting the gate.

## 11. Not refereed, and the scripts

*Not refereed:* proposal 01's Directions 3 and 4, the footprint check, the size rule, Conjecture 2.4; proposal 02's
tree exponent of §1.2, Proposition 2.2, §2.3's routing rule, Identity 3.1, Conjecture 3.3, Direction 4; every toy
script I did not open; anything on real data. *Not done:* a proof of the strong converse of §7; a search of the
literature on optimal stopping in search beyond what is named; the Baernstein–Taylor and Talagrand statements at
their sources.

Scripts, in `referee/static-floor/`, each run as `taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3
<script>`, output in the `.out` file of the same name:

| Script | What |
|---|---|
| `sf_lib.py` | J_ρ by Gauss–Legendre, the floor, Law (1.2), the Neyman–Pearson frontier of two finite measures |
| `s1_floor_values.py` | the floor's values (R7), Remark (iii), concavity, monotonicity in η, the hypercontractive form |
| `s2_unequal_cells.py`, `s2b_k2_high_recall.py` | R4. The first run was cut by the session's 10-minute limit after ρ = 0.8; `s2_unequal_cells.py b 0.9` gave the rest, in `s2_unequal_cells_b_rho0.9.out` |
| `s3_lowdim_attack.py` | the attack on Theorem 1.3 in dimensions 1 and 2 with the optimal static router |
| `s4_adaptive.py` | R1 |
| `s5_information.py` | §5 and §7's tables |
| `s6_refit.py` | §9 |
| `s7_misc.py` | Lemma 5.1, Lemma 3.2, the exponents of Conjecture 2.1, Model 1.2 against Chechik et al., Proposition M, Proposition 2.1 |
| `s8_leak.py` | R2 |
| `s9_sphere_notes.py` | R11 (c), R6's table, A(r) against Sh_fl |

## Symbols

| Symbol | Meaning |
|---|---|
| Sh, r, K | share of rows read (a mass); mean recall; number of cells |
| η_c, π_c, ξ_c | a cell's share of rows, its share of answers, the mass of its read region |
| J_ρ(η, ξ), Ψ_η(ξ) | Pr[G₁ ≥ Φ̄⁻¹(η), G₂ ≥ Φ̄⁻¹(ξ)] at correlation ρ; J_ρ(η, ξ)/η |
| a_K, z_r | Φ̄⁻¹(1/K); Φ⁻¹(r) |
| Sh_fl(K, ρ, r) | the equal-cell floor: Φ̄(b) with Pr[G₂ ≥ b | G₁ ≥ a_K] = r |
| P₁, P₀, β, β⁻¹ | the law of (answer's cell, query); η ⊗ P_Q; the Neyman–Pearson function of P₁ against P₀ and its inverse |
| A(r), Cost | ∫₀^r β⁻¹(u) du, the floor for a reader that stops; the mass of the cells a reader reads |
| Y | side information, independent of the answer given the query |
| g_λ, ĝ_λ, Sh_any | max_ξ [J_ρ(η, ξ) − ληξ]; its least concave majorant; the floor for cells of any masses |
| ρ_i (01), ϱ_i (02) | canonical correlations of (query, answer), ρ₁ the largest |
| f_i(R), W(R), λ | −½ ln(1 − ϱ_i²(1 − e^(−2R))); the water-filling function (= IB of 02's Model 1.2); the water level |
| w_i, M_ch | ϱ_i²/(1 − ϱ_i²); the channel's metric Σ_X⁻¹ Σ_XQ Σ_{Q|X}⁻¹ Σ_QX Σ_X⁻¹ |
| kl(·‖·), h(·) | binary relative entropy and entropy, in nats |
