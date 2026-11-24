# Referee's report on proposal 05 (`proposals/05-proximity-colocation.md`): rows as routers, the crossed tree model, and whether an order can change the exponent

24 November 2026. Independent referee; no part in the track, and the first reader of the proposal after its author.
Read: `theory/README.md`; `theory/00-notation.md`; chapter 6, §6.1 to §6.4, §6.6, §6.10, §6.11, §6.19 to §6.21 and
§6.27; proposal 05 in full; proposal 03, direction D4 and its "Outside the lens"; proposal 01, §0 and Direction 1
to Law (1.2) and its consequences; the audit `00-headroom-audit.md`, §2.2; the toy scripts `coloc_sim2.py`,
`conic_cert.py`, `sim_planted.py` and the outputs `out_*.txt` and `scale_*.txt` in `toys/`. Nothing outside
`program/less-work/referee/` was edited, no git command was run, and no real data was read. Every computation ran on
one core with numpy and scipy; the scripts and their outputs are in `referee/adaptive/` and are listed in §10.

Tags are the README's. A statement or proof that this report writes is **[proved, unrefereed]** and is marked "the
referee's"; nobody has read it. A number from a script here on synthetic data is [model]; a number from the
evaluation of a formula is [computed]. Papers are [cited] where a line says what was read, and [cited, unchecked]
otherwise. Local symbols are in §11.

## Summary

**The propositions stand; the two conjectures that carry the exponent do not.**

1. **Conjecture 2.4 is false in model C, and the claimed consequence does not follow from its own display** (R1).
   The referee proves a floor the proposal lacks (Theorem A, §2): when the leaves fall into blocks of at most h that
   are independent of one another given what the reader is told, every reader, adaptive or not, queries at least
   1/h of the static optimum. In model C the blocks are the clumps, so every reader obeys
   E|𝒬| ≥ B_leaf(r; ϑ_A)/h. The adaptive reader's exponent in N is therefore the static one, 1 − ϑ_A, for every
   ϑ_B and every fixed h. The exact optimum over all adaptive readers at h = 2 (a two-leaf dynamic programme, by
   quadrature) reads 83,397 leaves at 500 × 2,000 leaves, ϑ_A = 0.30, ϑ_B = 0.15 and recall 0.9, against the static
   85,084: a gain of 2.0%, falling to 0.1% at N = 10¹⁴ [computed]. The conjecture's right side with C = 1 is 40,969
   there, and it would need C = 3.0 at 10⁶ and C = 47 at 10¹⁴, so no constant serves. Separately, the first term of
   the display, B_leaf(r₁; ϑ_A), already has exponent 1 − ϑ_A, so "strictly below the static 1 − ϑ_A" was never a
   consequence of the display.
2. **The toy does not establish an exponent** (R2). Its figures (rows growing as N^0.34 to N^0.39 for the static
   order and N^0.07 to N^0.14 for the lists) are two-point fits over a 16-fold range in which the corpus itself
   changes: the toy grows N at a fixed number of classes, and its own outputs show the own-cluster share rising
   from 0.58 to 0.82 and κ_co from 0.53 to 0.80. I re-ran the clumped model with the classes in proportion to N, so
   that a class keeps its size: the three exponents become 0.85, 0.61 and 0.34 (static, lists, clairvoyant) in
   place of 0.34, 0.07 and 0. The lists' advantage does grow over the range in both designs (1.1 to 2.2 times at
   recall 0.95), and I withdraw my first explanation, that it is an artefact of the growing class. What is stable
   in both designs is that the lists recover 0.4 to 0.6 of the logarithm of the clairvoyant gap; the gain grows
   because that gap grows as K goes from 25 to 400. No model on the table turns this into a power of N: in model C
   the gain is bounded by h, and in the duplicate model behind Conjecture 1.5 (3) it grows as exp(c·√ln N).
3. **Conjecture 1.5** (R3): part 1 is true and is proved here with an additive cost of at most k lists; part 2 is
   not a cap (two exact counter-examples; the cap that holds for any dependence is R₁ ≤ h·R); part 3 is a correct
   computation in a model that is neither model T nor model C, and its gain grows as exp(c·√ln N), which is no
   change of exponent.
4. **The two toys do not contradict each other** (R4, §5). Proposal 03's "steering" is proposal 05's reader F4, a key
   recomputed from the centres' statistics with the found row as the query. It gains nothing or loses in all seven
   cells of corpus × query law that I ran (0.31 to 1.06 over both readers and their weights). Proposal 05's stored
   lists gain on in-distribution queries of its two clumped corpora (1.34 to 1.69), do nothing on proposal 03's corpus
   in distribution, where the answer lies in 1.2 cells and there is nothing to gain, and lose on the unclumped control
   and on OOD queries of all three corpora (0.74 to 0.95), proposal 03's included. Proposal 03 tested steering on OOD
   queries only. The sign follows one property of the data: whether an answer row is among the nearest rows of another
   answer row. The share of answer pairs within one another's 32 nearest rows is 0.65 to 0.87 where lists gain or have
   no room and 0.15 to 0.31 where they lose. The cosine between answer rows does not show it: it exceeds τ_k² in all
   seven cells, and by most where lists lose.
5. **Chapter 6 does not forbid the gain, and proposal 01's Theorem 1.3 does not either** (R7, R8). Identity (6.3)
   holds for any law, as the proposal says (checked by exhaustive enumeration, largest error 7·10⁻¹⁶). The one
   hypothesis Theorem 6.4.2 uses beyond it is that a cluster's scores are independent of everything outside the
   cluster that the reader can see; the i.i.d. half of M1 is not used. A stored list breaks that hypothesis on
   every corpus, by the Lipschitz bound s(y) ≥ s(x) − ‖x − y‖. So the question is one of size, not of permission,
   and Theorem A bounds the size, in a model, by the number of leaves in one dependent block.
6. **The gap to the clairvoyant order is not a measure of what an order can recover** (R6). In model T, where
   Theorem 6.20.2 proves that no reader beats the static rule, the clairvoyant order also reads at most k units at
   every N. Proposition 2.3 is true; its gloss "the whole growth is the order's" is true only as a definition.

Verdicts: Proposition 0.1 stands (wording repair in part 3); 1.1 stands in model K, with a repair to the value
G_c built on it; 1.2 stands; 1.3 the identity stands, the variance is 1/D and not 1/(D − 1), and the rank law
overstates the median rank by 2.4 to 2.8 times in two checks; 1.4 stands with a repair of wording; Conjecture 1.5
as in point 3; 2.1 stands; 2.2 stands but is the floor of a reader told every clump value and is far from
attained; 2.3 stands; **Conjecture 2.4 refuted**; 3.1 stands and is loose by 1/r, the exact floor is given;
Conjecture 3.2 untested, with one inference that does not follow; Lemma 4.1 stands; 4.2 stands (it is the
definition of W). The section "which hypothesis the lens drops" is right.

No error was found in any proof that the proposal tags [proved, unrefereed], beyond the repairs listed. The errors
are in what the proposal believes about its conjectures and in how it reads its toy.

## 1. Verdict per claim

In each entry: the statement, the proof, the attack, the verdict.

**Proposition 0.1** (where independence enters). (1) is Lemma 6.2.1 and is right. (2) For a deterministic policy
the trajectory up to the probe of c is a function of what was seen outside c, so 1[c ∈ V_π] is ℋ_c-measurable, and
E[N_c·1[c ∈ V_π]] = E[1[c ∈ V_π]·E[N_c | ℋ_c]] is the tower property; no hypothesis on the law is used. Right, and it
is also right that M1 enters Theorem 6.4.2 only at G_c(X_{−c}) ≤ n_c F̄_c(τ_{−c}). R7 sharpens which half of M1.
(3) The construction has ties (two clusters with one score multiset), so N_c′ = N_c only up to the tie-break, and
with ℋ_c′ as defined ("everything a policy *can* have observed") the identity E[N_c′ | ℋ_c′] = N_c′ holds for every
cluster, not half; "half" is right for what a policy *has* observed. Repair: make c′ a copy of c shifted down by
less than the least gap. *Attack* (`tiny_enum.py`, part A): every deterministic adaptive policy on 3 clusters of 2
rows, k = 2, budget 2, for 200 product laws and 200 dependent laws. The identity holds to 7·10⁻¹⁶ for every policy
of every law. Under product laws no policy passes Theorem 6.4.2's ceiling; under dependent laws the best policy
passes it in 112 of 200 (by up to 1.365 times) and never passes the law-free ceiling. **Stands, with the wording
repair.**

**Proposition 1.1** (the kriged key). The regression of one coordinate of a bivariate normal on the other, and for
m found rows the residual variance of the best linear predictor. Both right. The rows that a list names are
selected by their elevation z alone, so conditioning on z is not biased by the selection; the proposal does not say
this and it is what makes the formula usable. *Attack* (`prop_checks.py`): 4·10⁶ residuals in n = 8 with ϱ = 0.69;
the conditional exceedance matches in 12 cells (largest deviation 1.9 standard errors); two found rows give residual
variance 0.02528 against the formula's 0.02527. **Stands in model K.** *Repair to "what it buys"* (the referee's,
[proved, unrefereed, in model K]): the value G_c = Σ_named Φ̄((ζ_c − ϱz_y)/√(1 − ϱ²)) + (n_c − j_c)·Φ̄(ζ_c) counts
the unnamed rows at the static chance. In model K the unnamed rows are those with z below the list's cut z*, and
their chance is P(S ≥ ζ_c | z < z*) = [Φ(z*) − Φ₂(ζ_c, z*; ϱ)]/Φ(z*), which is smaller: by 3.7 times at ζ = 4,
ϱ = 0.8, z* = 3, and by 12.7 times at z* = 2.5 [computed]. The named rows had carried most of the unit's static
value, so G_c counts that value twice. The order it induces among named units is little affected; the comparison of
a named unit with an unnamed one is.

**Proposition 1.2** (invariance). Σ_c v = 0 gives q′ᵀΣ_c x = b·qᵀΣ_c x; the rest is Theorem 6.6.1. Right. It
inherits that theorem's hypothesis, and the set 𝒩 is {0} as soon as one cluster's Σ_c has full rank, which every
cluster with more than n rows in general position has; so on a built index the invariance is exact for the scale b
and approximate for v, as for every order of §6.6. **Stands.**

**Proposition 1.3** (the product law). The identity is the spherical law of cosines and is right. Two repairs.
(i) For independent uniform directions of a D-dimensional tangent space cos φ has variance 1/D, not 1/(D − 1)
(measured 0.3336, 0.1250, 0.0499 at D = 3, 8, 20). (ii) The count of rows within cosine c on the D-sphere is
proportional to (1 − c²)^(D/2)/c to leading order, and the ratio is as stated; at the measured τ_k the exact cap
count at cosine τ_k² is 123 and 607 rows (D = 8 and 16, N = 300k) against the formula's 133 and 660. But two answer
rows are not at cosine τ_k²: their scores exceed τ_k, so their mean cosine is 0.901 and 0.677 against τ_k² = 0.879
and 0.642, and the median rank of one among the other's neighbours is 48 and 278, which is 0.36 and 0.42 of the
formula [model]. The qualitative statement survives: in a space with no structure beyond its dimension, answer rows
are not in one another's short lists. **Stands with the two repairs; the rank law is an upper estimate.**

**Proposition 1.4** (the conic certificate). The algebra is right. As worded the proof's step "x_i·y ≤ rim_J(x_i)
because y is not among the J nearest rows of x_i" fails for y = x_i, which by the definition of NN_J is outside its
own list; the hypothesis must exclude the found rows. The consequence is about unread units and is unaffected.
*Attack*: 40 instances, 235,561 rows outside every list, no violation, least slack 0.38. **Stands with the repair
of wording.** The proposal's own judgement that it is nearly vacuous is right and follows from 1.3.

**Conjecture 1.5** (the first-hit law). See R3. Part 1: **proved by the referee in a stated form** (Proposition D).
Part 2: **wrong as a cap; conditionally true; the universal cap is h·R** (Proposition E). Part 3: **a correct
[computed] figure in a model the proposal does not name; no change of exponent.**

**Proposition 2.1** (static rules cannot use the clumps). The proof is Theorem 6.20.2's with the observation that
only the marginal law of U_i given 𝒢 enters. Right: the step E Σ_i (p_i − λ)₊ = N·E(p − λ)₊ uses the marginal law of
one parent value, and the membership table is not random, so a static rule may use it and gains nothing. *Attack*
(`p2_attack.py`): static keys A_i + c·(the best parent value among i's clump-mates), c from −0.5 to 0.5, in model C at
10⁶ leaves: every one reads more than the plain rule (1.004 to 1.68 times) [model]. **Stands.**

**Proposition 2.2** (the floor with the neighbour relation). Given every B_g, the leaves are independent with
U_i ~ N(A_{c(i)} + B_{g(i)}, v(1 − ϑ_A − ϑ_B)), and Theorem 6.20.2's proof needs only that and the marginal law of
the pair value; the pair values of different leaves are dependent, which the proof does not mind. Right. *Attack*:
a reader told every B_g sits on the floor (20,606 leaves sampled against 20,735 by quadrature); no adaptive rule of
`model_c_sim.py` at any h is below it. **Stands.** But it is the cost of a reader who is *told* the clump values.
A reader who must find them is bound by Theorem A, and in model C the two floors are far apart: 20,735 against
75,420 at the proposal's own size (R1).

**Proposition 2.3** (the clairvoyant order does not grow with N). Trivial and right. **Stands.** Its reading is R6.

**Conjecture 2.4.** **Refuted** (R1).

**Proposition 3.1** (the footprint floor). Two applications of Cauchy–Schwarz and the definition of κ_co. Right.
*Attack* (`tiny_enum.py`, part C): 2,000 random laws of (N_c) at three recalls against the exact least E|V| of a
reader told every N_c; the least margin is +0.005. **Stands.** It is loose by 1/r at both ends (all k rows in one
unit: floor r², truth r; k rows in k units: floor r²k, truth rk). *The exact floor* (the referee's, [proved,
unrefereed]): the least E|V| of any reader with E Σ_{c∈V} N_c ≥ rk is that of the rule "read every unit with
N_c > m, and a unit with N_c = m with probability θ", with (m, θ) set by the constraint; it is the fractional
knapsack over (query, unit) pairs with value N_c and unit cost, which no reader can beat because Σ_{c∈V} N_c ≤
λ|V| + Σ_c (N_c − λ)₊ for every V. It needs the law of the sorted counts, which the same replay gives.

**Conjecture 3.2.** Not tested here. Two remarks. The arithmetic b = 0.13 to 0.34 is right from the quoted
figures, which are rounded to one digit (0.03 against 0.04 moves b by 0.2). "By Proposition 3.1, 1 + (k − 1)κ_co is
at least r²k/F_r, so κ_co carries the same law" does not follow: a lower bound on κ_co does not give it a law. And
F_r lies between r and k, a range of one decade at k = 10, so a power law in n̄ over 2.4 decades can hold only with
b ≤ 0.4 and must saturate at both ends.

**Lemma 4.1.** The cone over a cap with t > 0 is convex, the cells are closed convex cones that cover the space,
and a finite cover of a segment by closed intervals has a connected intersection graph. Right. *Attack*: 120
instances in n = 3, 6, 12 with adjacency decided exactly (the norm of the projection of q on a polyhedral cone, by
non-negative least squares): none disconnected. **Stands.**

**Proposition 4.2.** The definition of W restated; exact to 10⁻¹⁷ on a small instance. **Stands.** It holds for W
computed over all rows; the toy estimates W from a sample.

**§0.1, "the proposals do not evade the bound (6.3); they leave M1".** **Right** (R7).

## 2. R1. Conjecture 2.4 is false: a floor for adaptive readers under block dependence

### 2.1 The theorem

The setting is Theorem 6.20.2's with the tree removed. Leaves i = 1..N have real values U_i. The reader is told a
σ-field 𝒢 for nothing. It queries leaves one at a time, adaptively, with randomness of its own that is independent of
the leaf values, and stops when it chooses; 𝒬 is the set it queries. A target is a leaf with U_i ≥ T for a fixed T,
and it is found when its leaf is queried. Write p_i = P(U_i ≥ T | 𝒢) and t̄ = E Σ_i p_i for the expected number of
targets. The **static optimum** is

    B_st(r) = sup over μ > 0 of ( r·t̄ − E Σ_i (p_i − μ)₊ ) / μ,

the least expected number of leaves of a rule whose set is a function of 𝒢 that finds r·t̄ targets in expectation
(the argument of Theorem 6.20.2; when p_i has no atoms the rule {i : p_i > μ_r} attains it). In model T and in model
C, B_st(r) = B_leaf(r; ϑ_A).

**Theorem A** (the block floor). [proved, unrefereed: the referee's] Suppose the leaves are partitioned into
**blocks** of at most h leaves, and that given 𝒢 the families (U_i)_{i∈g} of different blocks g are independent.
Write P_g = Σ_{i∈g} p_i, and call a block **touched** when at least one of its leaves is queried. Then for every
reader:

1. E[targets found] ≤ E Σ_{g touched} P_g.
2. If E[targets found] ≥ r·t̄, then

       E|𝒬| ≥ E #{touched blocks} ≥ B_blk(r) = sup over λ > 0 of ( r·t̄ − E Σ_g (P_g − λ)₊ ) / λ.

3. B_blk(r) ≥ B_st(r)/h.
4. The factor h in (3) cannot be improved: there are laws with blocks of h leaves in which a reader finds r·t̄
   targets with (1 + (h − 1)p)/h of the static optimum, for every p > 0.

*Proof.* (1) A found target lies in a touched block, so the number found is at most Σ_g 1{g touched}·M_g, with M_g
the number of targets in g. Fix g and run the same reader on the input in which the values of the leaves of g are
replaced by constants. The two runs agree until a leaf of g is first queried, so the event {g touched} is a function
of 𝒢, the values of the leaves outside g and the reader's randomness. Given 𝒢, the values in g are independent of all
three. Hence E[1{g touched}·M_g] = E[1{g touched}·E[M_g | 𝒢]] = E[1{g touched}·P_g]; sum over g.

(2) For every λ > 0 and every set S of blocks, Σ_{g∈S} P_g ≤ λ|S| + Σ_g (P_g − λ)₊. Take S the touched blocks, take
expectations and use (1): r·t̄ ≤ λ·E#{touched} + E Σ_g (P_g − λ)₊. Each touched block holds a queried leaf, so
|𝒬| ≥ #{touched}.

(3) If P_g > λ then P_g − λ = Σ_{i∈g} (p_i − λ/|g|) ≤ Σ_{i∈g} (p_i − λ/h)₊, because |g| ≤ h; so (P_g − λ)₊ ≤
Σ_{i∈g} (p_i − λ/h)₊ always. Put λ = hμ in (2): E|𝒬| ≥ (r·t̄ − E Σ_i (p_i − μ)₊)/(hμ) for every μ > 0, and the
supremum over μ is B_st(r)/h.

(4) Let the h leaves of a block share one value, a target with probability p, independently between blocks, with
𝒢 trivial. Every leaf has p_i = p, so a static rule reads r·N leaves. The reader that queries one leaf in a share r
of the blocks, and the other h − 1 leaves of a block only when the first is a target, finds r·N·p targets with
r·(N/h)·(1 + (h − 1)p) queries. ∎

The proof uses no Gaussian law, no tree, nothing about how a block is spread over parents, and no hypothesis on the
dependence inside a block. It is Theorem 6.20.2's argument with the block in the place of the leaf. In Lagrangian
form it is one line: the blocks are independent and the objective is additive, so the best reader at a price λ acts
on each block alone, and on one block it earns at most (P_g − λ)₊.

**Theorem A′** (the k best). [proved, unrefereed: the referee's] With the targets the k leaves of largest value,
let P′_g be the expected number of the k best in block g given 𝒢 and the leaves outside g. The same proof, with the
conditioning of Theorem 6.20.3, gives E|𝒬| ≥ sup_λ (r·k − E Σ_g (P′_g − λ)₊)/λ, and
P′_g ≤ Σ_{i∈g} Φ̄((τ_{−g} − A_{c(i)})/√(v(1 − ϑ_A))) in model C, τ_{−g} being the k-th best value outside g. I have not
computed it.

**Corollary A1** (model C). [proved, unrefereed: the referee's] In model C the clumps are blocks: given 𝒢 = (A_c),
the leaves of different clumps share neither B nor ε. Therefore every reader that finds a share r of the targets has

    E|𝒬| ≥ max( B_blk(r), B_leaf(r; ϑ_A + ϑ_B) ) ≥ B_leaf(r; ϑ_A)/h,

where the middle term is Proposition 2.2's. Consequently:

- the exponent in N of every reader is at least that of B_leaf(r; ϑ_A), which is the static rule's, whatever ϑ_B and
  whatever fixed h;
- the display of Conjecture 2.4 fails for every constant C once N is large. With ϑ = ϑ_A and v = 1, the law of
  (A − ϑT)/√(ϑ(1 − ϑ)) given U ≥ T tends to the standard normal as T → ∞, so θ_r = ϑT − √(ϑ(1 − ϑ))·Φ⁻¹(r) + o(1)
  and θ_{r₁} − θ_r tends to a constant δ > 0 for r₁ < r; then B_leaf(r₁; ϑ)/B_leaf(r; ϑ) = P(A > θ_{r₁})/P(A > θ_r)
  ≤ exp(−θ_r·δ/ϑ) → 0. Likewise B_leaf(r; ϑ_A + ϑ_B)/B_leaf(r; ϑ_A) → 0. So the conjecture's right side is o(B_leaf(r;
  ϑ_A)) for every C, and its left side is at least B_leaf(r; ϑ_A)/h.

**The display never implied the consequence.** B_leaf(r₁; ϑ_A) = N·Φ̄(z_T√ϑ_A − Φ⁻¹(r₁)·√(1 − ϑ_A) + o(1)) has
exponent 1 − ϑ_A for every fixed r₁ in (0, 1): lowering the recall of the first hit moves the factor
exp(O(√ln N)) and not the power. So the sentence "its exponent in N is max(1 − ϑ_A − ϑ_B, the exponent of the
first-hit term), strictly below the static 1 − ϑ_A" is wrong on the conjecture's own terms; the maximum is 1 − ϑ_A.

### 2.2 Why the picture behind the conjecture fails in model C

The conjecture pictures a target clump: h targets under h parents, any one of which leads to the rest. Model C has no
such clumps at large N. Given that leaf i is a target, a clump-mate j has U_j = A_{c(j)} + B_g + ε_j with a fresh
parent value, and P(U_j ≥ T | U_i = T) = Φ̄(z_T·√((1 − ϑ_B)/(1 + ϑ_B))), about (k/N)^((1 − ϑ_B)/(1 + ϑ_B)). The
expected number of clumps holding two targets is of order k·h·(k/N)^((1 − ϑ_B)/(1 + ϑ_B)), which tends to 0. So each
target is alone in its clump. A clump-mate of a target sits under an ordinary parent, and the only way to learn that
its clump is high is to read it, which costs one query, the price of reading the candidate itself. The proposal's
own "why it may be false" names this ("the clump-mates of a target are seldom targets"); it is not a matter of ϑ_A
being large. It holds for every ϑ_B < 1.

### 2.3 The attack, and the adaptive reader's true cost

Because a fixed level makes the best reader act on each clump alone, the least cost over **all** adaptive readers is
computable at h = 2: on a clump with parent values (a₁, a₂) the reader either does nothing, or reads leaf 1 and then
leaf 2 if its posterior chance exceeds the price, or the reverse; the value of reading leaf i first is
p(a_i) − λ + ψ(a_j), with ψ(a) = E_W(p_post(a, W) − λ)₊ and W = B + ε_i what the first read shows. `model_c_floor.py`
integrates this on a grid (it reproduces the chapter's B_leaf, 85,084, 20,735 and 4,198, to the digit).

Leaf queries at recall 0.9, k = 10, h = 2, ϑ_A = 0.30, ϑ_B = 0.15 [computed]:

| N | static B_leaf(r; ϑ_A) | Proposition 2.2's floor | Theorem A: B_blk | **least cost of any adaptive reader** | the conjecture's rule with a price | conjecture's right side, C = 1 | static over optimal |
|---|---|---|---|---|---|---|---|
| 10⁵ | 13,904 | 4,586 | 11,627 | 13,547 | 13,554 | 8,481 | 1.026 |
| 10⁶ (500 × 2,000) | 85,084 | 20,735 | 75,420 | 83,397 | 83,432 | 40,969 | 1.020 |
| 10⁸ | 3.091·10⁶ | 4.06·10⁵ | 2.936·10⁶ | 3.060·10⁶ | 3.061·10⁶ | 9.55·10⁵ | 1.010 |
| 10¹⁰ | 1.0883·10⁸ | 7.61·10⁶ | 1.0663·10⁸ | 1.0832·10⁸ | 1.0834·10⁸ | 2.25·10⁷ | 1.005 |
| 10¹² | 3.7383·10⁹ | 1.38·10⁸ | 3.7098·10⁹ | 3.7315·10⁹ | 3.7318·10⁹ | 5.43·10⁸ | 1.002 |
| 10¹⁴ | 1.25906·10¹¹ | 2.44·10⁹ | 1.25567·10¹¹ | 1.25819·10¹¹ | 1.25822·10¹¹ | 1.34·10¹⁰ | 1.001 |

Local exponents between 10¹² and 10¹⁴: static 0.764, the best adaptive reader 0.764, Proposition 2.2's floor 0.624,
against 1 − ϑ_A = 0.70 and 1 − ϑ_A − ϑ_B = 0.55 (the excess over the limit is the factor exp(O(√ln N)), as the
proposal says of model T). With ϑ_B = 0.30 the gain at 10⁶ is 6.4% and at 10¹⁴ 0.2%; with ϑ_A = 0.45, ϑ_B = 0.15 and
recall 0.95 it is 1.2% and 0.01% (`out_model_c_floor_*.txt`). The rule the conjecture names (re-rank by posterior
chance) is within 0.3% of the optimum in all three settings, so nothing was lost by the choice of rule: the
information is not there.

An independent simulation that samples clumps and integrates nothing (`model_c_sim.py`, N = 10⁶, recall 0.9, the
conjecture's rule with a price) [model]:

| ϑ_A, ϑ_B | h = 2 | 3 | 8 | 64 | 512 |
|---|---|---|---|---|---|
| 0.30, 0.15 | 1.022 | 1.040 | 1.135 | - | - |
| 0.30, 0.30 | 1.067 | - | 1.41 | 3.8 | 11.1 |

(static leaves over the rule's leaves; Theorem A's bound is h). The h = 2 cells agree with the quadrature (1.020 and
1.061 for the same rule). Buying a first read for information below its own value ("scout" in the script) never
helped at h ≤ 8.

**So, in model C: the adaptive reader's exponent is 1 − ϑ_A, the static one, and its gain over the static rule
tends to 1.** At the proposal's own size the gain is 2 to 7% for clumps of two and 4 to 41% for clumps of three to
eight, where the conjecture's right side with C = 1 is 2.1 to 3.5 times below the static rule.

### 2.4 What would change the exponent

Theorem A bounds the gain by the size of a block, and the second table shows the gain rising with it. For a reader
of leaves that locates the only door: **dependence blocks whose size grows with N.**

**Proposition B** (floors at every scale). [proved, unrefereed: the referee's] Let the leaf's value be
U_i = A_{c(i)} + Σ_{ℓ=1..L} B^ℓ_{g_ℓ(i)} + ε_i with independent centred normal terms of variance shares ϑ_A, ϑ_1, …,
ϑ_L and the rest, the groupings g_1, …, g_L nested from coarse to fine, a level-ℓ group holding at most h_ℓ leaves,
and the reader told the A_c and the groupings. Then every reader has, for each ℓ = 1, …, L + 1 (h_{L+1} = 1),

    E|𝒬| ≥ B_leaf(r; ϑ_A + ϑ_1 + … + ϑ_{ℓ−1}) / h_ℓ.

*Proof.* Tell the reader the values B^1, …, B^{ℓ−1}. Given them and the A_c, the level-ℓ groups are independent
blocks of at most h_ℓ leaves, and the static optimum is B_leaf at the share explained by what is told. Apply
Theorem A (3). ∎

ℓ = L + 1 is Proposition 2.2 and ℓ = 1 is Corollary A1; the proposal had one end of a family.

**Conjecture C** (one level of clumps of polynomial size). [conjecture: the referee's. The lower bound is Corollary
A1 with B_blk evaluated to leading order and not rigorously; the upper bound is a sketch: gap named] In model C with
clumps of h = N^γ leaves, the least cost of an adaptive reader has exponent

    1 − ϑ_A                         if γ ≤ ϑ_A,
    max(1 − γ, 1 − ϑ_A − ϑ_B)       if γ ≥ ϑ_A.

*Lower bound.* For γ ≤ ϑ_A a clump holds a leaf under a parent at the target's level (about N^(−ϑ_A) of the leaves
are) with probability about N^(γ − ϑ_A) ≤ 1, so P_g is carried by one leaf, and B_blk has the exponent of the static
rule. For γ ≥ ϑ_A every clump holds about N^(γ − ϑ_A) such leaves, P_g concentrates at h·k/N, and B_blk(r) is about
r·N^(1 − γ): a share r of the clumps must be touched. Proposition 2.2 gives the other term. *Upper bound, sketched.*
Read O(1) leaves in every clump (N^(1 − γ) reads), keep the clumps whose mean residual U − A is near ϑ_B·T, and read
in them the leaves under parents at the target's level. *The gap:* the count of clumps kept by error after m reads
has exponent 1 − γ − ϑ_B²/(ϑ_B + (1 − ϑ_A − ϑ_B)/m), and it must be shown that a fixed m, or one growing as ln N,
brings the second phase to exponent 1 − ϑ_A − ϑ_B. The simulated 11.1 times at h = 512 = N^0.45, where
B_leaf(0.9; 0.60) = 4,198 and the rule read 8,128, does not contradict it; one size proves no exponent.

In words: a clump helps the exponent only when it is larger than the reciprocal of the share of leaves the parents
already single out, N^(ϑ_A). With ϑ_A of 0.36 to 0.45 (the shares the audit quotes at the cluster level) and
N = 10⁶ that is 150 to 500 rows moving together in score for a reason no centre sees. Whether a corpus has such
sets is a measurement, and §5.5 says which.

**Leaves and whole units.** Theorem A is about a reader of single leaves, and its benchmark B_st is the best static
rule of single leaves, which may use the membership table. The index reads whole units. A reader of whole units is
weaker than a reader of leaves, so Theorem A's floor holds for it, counted in rows. But a *static* rule of whole
units is weaker still, and against that benchmark a list reader's gain is not bounded by h. The duplicate model of
Conjecture 1.5 (3) shows it: h rows of one value in h units, a static rule that must reach each unit by its own key,
and a list reader that needs to reach one; the gain is 4.6 at h = 2 and grows as exp(c·√ln N) (§4). So at the
granularity of units the statement is: no power of N from bounded clumps in either model, a bounded factor in
model C, and a slowly growing one in the duplicate model.

**What this does to the proposal.** §2.5 ("The prize: an exponent … from 1M to 1B the gain multiplies by 6 to 15
times") has no model under it. Directions 1 and 2 may still be worth a constant factor (R2, R4).

## 3. R2. The toy does not establish an exponent

The proposal reads from its scaling runs "the static order's rows grew as N^0.34 to N^0.39, the list-following
order's as N^0.07 to N^0.14" and builds §1.5 and §2.5 on the difference.

1. *The corpus changes with N.* `scale.sh` and `scale2.sh` grow N from 25k to 400k with 1,200 and 900 classes
   fixed, so the mean class grows from 21 and 28 rows to 333 and 444. The runs' own first lines show the regime
   moving [model, the proposal's outputs]:

   | N | filament: own-cluster share / κ_co / τ_k | clumped: own-cluster share / κ_co / τ_k |
   |---|---|---|
   | 25k | 0.594 / 0.533 / 0.715 | 0.578 / 0.530 / 0.688 |
   | 50k | 0.614 / 0.591 / 0.781 | 0.583 / 0.534 / 0.719 |
   | 100k | 0.659 / 0.627 / 0.818 | 0.639 / 0.595 / 0.757 |
   | 200k | 0.725 / 0.663 / 0.842 | 0.724 / 0.676 / 0.777 |
   | 400k | 0.782 / 0.771 / 0.861 | 0.818 / 0.797 / 0.801 |

   The proposal notes a change of regime for the clumped model between 200k and 400k; it is present across the
   whole range in both models.
2. *The static rows are not a power law.* At recall 0.90 they fall from 200k to 400k in both models (7,880 to
   6,107; 8,620 to 4,323), and the exponents are fits through the end points, from one seed and 300 queries.
3. *A second design gives other exponents.* I expected the growth of the gain to come from the growing class,
   since Theorem A makes block size the one lever in model C. To test it I re-ran the clumped model with the
   classes in proportion to N (75, 150, 300, 600 and 1,200 a super-class), so that a class keeps its 111 rows, τ_k
   stays at 0.75 to 0.76 and the share of answer pairs within one another's 32 nearest rows stays at 0.61 to 0.66
   (`reconcile.py clumped 0 N 200 CLASSES short`). Rows to mean recall 0.95, 200 in-distribution queries [model]:

   | N | static | row lists | clairvoyant | static over lists | clusters holding the answer | own-cluster share |
   |---|---|---|---|---|---|---|
   | 25k | 3,542 | 3,193 | 2,327 | 1.11 | 1.78 | 0.78 |
   | 50k | 6,229 | 4,691 | 3,313 | 1.33 | 2.40 | 0.72 |
   | 100k | 12,060 | 7,558 | 4,534 | 1.60 | 3.04 | 0.63 |
   | 200k | 19,873 | 10,302 | 5,110 | 1.93 | 3.33 | 0.59 |
   | 400k | 37,148 | 17,257 | 6,054 | 2.15 | 4.08 | 0.52 |

   **The expectation failed**: the gain grows here too, so the growing class is not what makes it grow, and I
   withdraw that explanation. But the end-point exponents are now 0.85 (static), 0.61 (lists) and 0.34
   (clairvoyant), where the proposal's design gives 0.34, 0.07 and 0. The same reader on the same family of corpora
   has an "exponent" of 0.07 or of 0.61 according to how the generator is scaled. In this design too the corpus
   drifts with N (the last two columns), because the three super-classes stay while the classes multiply. The
   generator has no scaling in which N alone changes. The filament model in the same design, at 25k, 100k and
   400k, gives 3,172, 9,874 and 28,184 rows for the static order, 2,799, 5,844 and 12,840 for the lists and 2,089,
   3,321 and 4,722 for the clairvoyant order: exponents 0.79, 0.55 and 0.29, and gains of 1.13, 1.69 and 2.19.
4. *What is stable.* In both designs, once N ≥ 50k, the lists recover a steady share of the logarithm of the
   clairvoyant gap: 0.45, 0.48, 0.48, 0.42 in mine, and 0.44, 0.46, 0.52, 0.59 (clumped) and 0.31, 0.42, 0.49, 0.46
   (filament) in the proposal's [my arithmetic]. The gain grows because the clairvoyant gap grows, and that gap
   grows because the static order's rows grow with K while the answer stays in a few clusters. These runs have K
   from 25 to 400; they are not near any limit.
5. *What the models say about the limit.* In model C the gain is bounded by h (Theorem A). In the duplicate model
   of Conjecture 1.5 (3), which is the kinder model and the closer one to a class of near rows, the gain is
   exp(c·√ln N), with local exponent 0.08 to 0.12 at 10⁷ and falling (§4). A share of ln(clairvoyant gap) that
   stayed at one half would be a change of exponent; in both models the share tends to 0. Over one decade at these
   sizes the toy cannot tell a constant share from a falling one.

So the statement "the gain grew with N" is true of the toy over its range, in two designs. The statements "the
list-following order's rows grow as N^0.07 to N^0.14" and "the gain would grow by about 1.8 times a decade" (§1.5)
are not supported: the first is an artefact of the design, and the second carries a decade's trend three decades
beyond a regime that is still changing. Nested random subsamples of a real corpus (replay A of §6.11) keep the
classes and grow them, as the proposal's design does, so the gate's scaling runs will have the same difficulty and
should report the footprint and the own-cluster share at each N beside the rows.

## 4. R3. Conjecture 1.5

**Part 1 (accounting).** True, and stronger than conjectured for a two-phase reader.

**Proposition D** (the first-hit accounting). [proved, unrefereed: the referee's] For any data, any partition into
units, any stored lists L(x) of units and any static order, let the reader read the first B units of the static
order, each searched exactly, and then every unread unit named by L(x) for x among the k best rows it then holds.
Its recall on every query is at least the share of answer rows that lie in the first B units or in a unit named by
an answer row of the first B units, so its mean recall is at least R₁(B); and it reads at most B + k·ℓ units, ℓ the
longest list.

*Proof.* An answer row is among the k best of the corpus, hence among the k best of any set of rows that holds it;
so every answer row in the first B units is one of the k best rows held, and its list is followed. At most k lists
are followed. ∎

So votes from rows that are not answers cost at most k·ℓ further units, an additive term and not a factor. This is
for the two-phase reader. The toy's reader (static share plus β times votes, re-made after each read) has no such
guarantee, and R5 shows it does not behave like one.

**Part 2 (the cap) is not a cap.** Two exact counter-examples (`prop_checks.py`):

- two units hold a clump and the static order's first unit is one of them, each with chance ½; with B = 1,
  R = 0.5 and R₁ = 1, above 1 − (1 − R)² = 0.75. With a fixed budget the events "unit j is among the first B" are
  negatively dependent, as draws without replacement are, so the proposal's hypothesis of positive association is not
  the harmless case;
- two independent units reached with chances 0.9 and 0.1: R = 0.5 and R₁ = 0.91. So "equality under independence"
  needs equal chances as well; with unequal chances independence gives more than the cap.

Of 20,000 random joint laws of the h events, 12,970 exceed 1 − (1 − R)^h.

**Proposition E** (the cap that holds). [proved, unrefereed: the referee's] If no answer row's list names the units
of more than h − 1 answer rows outside its own unit, then R₁(B) ≤ min(1, h·R(B)) for every data set, order and B.

*Proof.* A covered answer row is in the first B units or is reached from an answer row there, and each answer row
there reaches at most h − 1 others; so the covered rows are at most h times the answer rows in the first B units. ∎

None of the 20,000 laws exceeds it. So the static recall a router needs is at least r/h: 0.475 and 0.317 for
r = 0.95, where the proposal has "0.78 and 0.63 at best". The proposal's figures are what independence with equal
chances gives; they are a typical case, not a bound.

**Part 3 (the tree form).** The arithmetic is right: at ϑ = 0.45, z_T = 4.26, ε = 0.1 the beam falls 4.59 and 10.75
times at h = 2 and 3 [computed] (the proposal: 4.5 and 10.7). Three things should be said with it.

- The model is not model T and not model C. It has h leaves of *equal* value under h parents whose values are
  independent given that value: the model of a row stored h times, or of h near-duplicates. In model C the h
  leaves share B and not the value, and the gain is that of §2.3.
- The mechanism is the miss law ε → ε^(1/h) of redundant assignment. A row list reaches it adaptively and SOAR
  reaches it statically, by making a second assignment's residual nearly independent of the first's [cited: the
  abstract and Google's description of arXiv:2404.00774]. It is known in kind.
- The gain is exp(c·√ln N) and not a power: the local exponent of the ratio is 0.08 at 10⁷, 0.05 at 10¹⁵ and
  0.04 at 10³⁰ for h = 2 [computed]. Between 10⁶ and 10⁹ the factor moves from about 4.6 to 7.5, not by the
  1,000^0.25 = 5.6 times further that an exponent would give.

**Status.** Part 1 proved (Proposition D). Part 2 replaced by Proposition E. Part 3 a [computed] figure in the
duplicate model. Nothing in the conjecture changes an exponent.

## 5. R4. The two toys reconciled

### 5.1 The two models and the two readers, exactly

*Proposal 03* (`sim_planted.py`). **Corpus**: unit rows in n = 48 with no component along one "gap" coordinate;
2,000 classes in a three-level hierarchy (20 families of 10 genera of 10 species, offsets of scale 0.55, 0.45 and
0.40 on a common mean of 0.9); class sizes log-normal about 80; within a class a rank-4 shape shared by the genus
plus isotropic noise 0.38; and, added to every row, one of three global "view" offsets of scale 0.55, which cut
across the classes. About 227k rows in K = 200 spherical k-means cells, which are not the classes. **Queries**:
in-distribution, fresh rows of the same law; OOD, unit(0.45·unit(class mean) + 0.7·gap + isotropic noise).
**Reader** ("steering"): read the two best cells by μ_c + 3σ_c; take the best row found, x_b; re-rank the other
cells once by std(μ_c(q) + 3σ_c(q)) + w·std(μ_c(x_b) + 3σ_c(x_b)), each key standardised over cells. Nothing is
stored with a row. It was run **on the OOD queries only**, and scored by recall at 1, 2 and 5% of the rows.

*Proposal 05* (`coloc_sim2.py`). **Corpus**: unit rows in n = 64; 3 super-classes of 300 or 400 classes, each
class a Gaussian sheet of dimension 2 ("filament") or 8 ("clumped") plus isotropic noise, class weights log-normal;
or one anisotropic Gaussian ("smooth"); N = 100k in K = 100 cells. **Queries**: in-distribution, fresh rows; OOD,
the class centre plus 1.5 times a random unit vector. **Readers**: *row lists*, in which each row stores the
clusters of its J = 32 nearest rows and, after every read, the unread clusters are ranked by (static share + β·the
votes of the lists of the k best rows held)/n_c; and *F4*, the same with the votes replaced by the static share
computed with the best row held as the query. Scored by rows to a mean recall at a fixed cluster count.

So the two toys differ in three things at once: the corpus, the query law on which the reader was tried, and the
reader. Proposal 03's steering and proposal 05's F4 use the same statistic, the centres' means and spreads seen
from a found row. Proposal 05's lists use a different one: which clusters hold the found row's realised
neighbours. And two cells of proposal 05's own table already agree with proposal 03: F4 gains nothing on its
filament corpus, and its lists lose on its OOD queries.

### 5.2 Every cell

`reconcile.py` transcribes both generators and both readers and runs each reader on each corpus and each query
law. *list_once* is the stored list on proposal 03's schedule (one re-ranking after two cells), which separates
the statistic from the schedule. One k-means fit and 200 queries a cell, k = 10, J = 32. The figures are the static
order's rows over the reader's rows at mean recall 0.90 / 0.95 [model]; above 1 the reader reads fewer rows.

| corpus, queries | clairvoyant | steering (03), w = 1 | F4 (05), β = 0.3 | list once | row lists (05) | oracle, β = 1,000 |
|---|---|---|---|---|---|---|
| filament, in-distribution | 2.43 / 2.97 | 1.03 / 1.06 | 0.95 / 0.98 | 1.41 / 1.47 | **1.34 / 1.69** | 1.60 / 1.90 |
| clumped, in-distribution | 2.46 / 2.66 | 1.05 / 1.02 | 0.99 / 0.99 | 1.39 / 1.36 | **1.50 / 1.60** | 1.50 / 1.59 |
| planted (03), in-distribution | 0.99 / 1.26 | 1.00 / 1.00 | 1.00 / 0.97 | 1.00 / 1.00 | 1.00 / 0.99 | 1.00 / 1.01 |
| smooth, in-distribution | 1.80 / 2.19 | 0.83 / 0.85 | 0.82 / 0.72 | 0.88 / 0.87 | **0.84 / 0.85** | 0.68 / 0.74 |
| filament, OOD | 2.92 / 3.26 | 0.90 / 0.96 | 0.77 / 0.79 | 0.91 / 0.96 | **0.89 / 0.95** | 0.87 / 0.95 |
| clumped, OOD | 2.70 / 2.89 | 0.96 / 0.95 | 0.87 / 0.85 | 0.95 / 0.95 | **0.92 / 0.90** | 0.85 / 0.86 |
| planted (03), OOD | 1.49 / 1.66 | 0.82 / 0.70 | 0.54 / 0.46 | 0.83 / 0.87 | **0.74 / 0.82** | 0.79 / 0.88 |

The filament and clumped rows reproduce the proposal's own table within its noise (it has 1.44 / 1.63 and
1.53 / 1.57 for the lists, 1.63 / 1.94 and 1.60 / 1.59 for the oracle, at 300 queries). The planted OOD row
reproduces proposal 03's direction: steering loses at both weights (at w = 2: 0.64 / 0.56). By recall at 3% of the
rows it loses 0.032 and 0.056; proposal 03 reports losses of 0.005 to 0.042 at 2% over its four settings, so the
sign agrees and my losses are somewhat larger.

Read down the columns:

- **The recomputed key never gains.** Steering and F4 are within noise of 1 or below it in all seven cells, the
  two clumped in-distribution cells included, where the lists gain 1.3 to 1.7 times on the same queries. So
  proposal 03's negative result is about its statistic and would have been negative on proposal 05's corpus too.
- **The stored list gains in two cells, is idle in one and loses in four.** It loses on proposal 03's OOD queries
  as steering does. So proposal 05's positive result would have been negative on proposal 03's queries.
- **The schedule is not the difference.** The list used once, after two cells, gains nearly what the list re-made
  after every read gains (1.41 / 1.47 against 1.34 / 1.69; 1.39 / 1.36 against 1.50 / 1.60).
- **The loss on OOD queries does not depend on the size.** In the scaling runs of §3 the static order's rows
  over the lists' are 0.81 to 1.01 on the OOD queries at recall 0.95, at every N from 25k to 400k and in both
  models, while the same ratio in distribution grows from 1.1 to 2.2.
- **Proposal 03's corpus has no room in distribution.** Its in-distribution answers lie in 1.22 cells (95% of a
  row's 10 nearest rows are in its own cell), the static order reaches recall 0.95 in two cells, and the
  clairvoyant order is no better. No reader can show a gain or a loss there.

### 5.3 Why the recomputed key fails where the list works

For each query take the answer row x that the static order reaches first, and ask which of three guides covers the
clusters of the other answer rows best, each allowed the same number of clusters (the number x's list names):
x's list; the static order continued; and the centre key μ_c(x) + 3σ_c(x) of the found row. Share of the answer's
rows outside x's cluster that are covered, at J = 8 / 32 [model]:

| corpus, queries | x's list | the static order continued | the centre key of x |
|---|---|---|---|
| filament, in-distribution | 0.75 / 0.97 | 0.49 / 0.77 | 0.40 / 0.73 |
| clumped, in-distribution | 0.61 / 0.89 | 0.44 / 0.74 | 0.36 / 0.65 |
| planted, in-distribution | 0.72 / 0.89 | 0.59 / 0.71 | 0.47 / 0.53 |
| smooth, in-distribution | 0.37 / 0.64 | 0.60 / 0.82 | 0.37 / 0.65 |
| filament, OOD | 0.19 / 0.30 | 0.18 / 0.33 | 0.13 / 0.23 |
| clumped, OOD | 0.09 / 0.19 | 0.14 / 0.27 | 0.08 / 0.20 |
| planted, OOD | 0.05 / 0.07 | 0.05 / 0.15 | 0.03 / 0.06 |

The centre key of the found row is below the static order continued in every cell. That is the whole of proposal
03's finding, and it has a reason: to the centres' statistics a found row is a blurred copy of the query. μ_c(x)
and σ_c(x) say where clusters lie around x in the mean, which μ_c(q) and σ_c(q) already say around q, and q is the
point the answer is defined by. Proposal 05 reports the same of its W and sub-W tables, and for the same reason.
A list is not a function of the centres' statistics. It records where x's realised neighbours are, and it beats
the static order exactly when those neighbours are the answer.

### 5.4 The property that decides the sign

**Whether an answer row is among the nearest rows of another answer row.** Write T_J for the share of ordered
pairs (x, y) of distinct answer rows with y among the J nearest rows of x, and ρ̃ for the median, over such pairs,
of the rank of y among x's neighbours. Both need the rows and the queries and no index.

| corpus, queries | T_8 | T_32 | ρ̃ / k | list over static coverage, J = 8 / 32 | clusters holding the answer | row lists (§5.2) |
|---|---|---|---|---|---|---|
| filament, in-distribution | 0.43 | 0.87 | 0.9 | 1.55 / 1.25 | 2.58 | 1.34 / 1.69 |
| planted, in-distribution | 0.35 | 0.77 | 1.3 | 1.22 / 1.24 | 1.22 | 1.00 / 0.99 (no room) |
| clumped, in-distribution | 0.28 | 0.65 | 1.8 | 1.38 / 1.21 | 3.04 | 1.50 / 1.60 |
| planted, OOD | 0.12 | 0.31 | 11.8 | 0.83 / 0.50 | 2.48 | 0.74 / 0.82 |
| filament, OOD | 0.09 | 0.23 | 46 | 1.02 / 0.91 | 4.79 | 0.89 / 0.95 |
| clumped, OOD | 0.08 | 0.18 | 63 | 0.64 / 0.69 | 4.75 | 0.92 / 0.90 |
| smooth, in-distribution | 0.06 | 0.15 | 35 | 0.62 / 0.78 | 5.12 | 0.84 / 0.85 |

The seven cells split cleanly: T_32 of 0.65 or more, with the list's coverage above the static order's at both
depths, where the lists gain or have no room; T_32 of 0.31 or less, with coverage below the static order's at
J = 32, where they lose. Three other statistics that one might have used do not split them.

- *The cosine between answer rows.* It is above τ_k² in all seven cells and by most where lists lose: 0.84 against
  τ_k² = 0.22 on the planted OOD queries, 0.64 against 0.33 on the filament OOD queries, 0.59 against 0.43 on the
  smooth control, and 0.82 against 0.67 on the filament queries in distribution. On the planted OOD queries two
  answer rows are far closer to each other (0.84) than either is to the query (τ_k = 0.47), and yet one is the
  118th neighbour of the other. So the "pair statistic" of the proposal's §1.7 item 3 would have read the OOD
  queries as the best regime for lists. It should be replaced by T_J.
- *κ_co and the number of clusters holding the answer.* κ_co is 0.58 on the planted OOD queries, where lists
  lose, and 0.60 on the clumped queries in distribution, where they gain most.
- *The footprint against independent placement.* The clusters holding the answer are 0.64 to 0.82 of the number
  that independent placement by the static shares at τ_k would give, in every cell.

Why the rank and not the cosine. The rank of y among x's neighbours is the number of rows at least as near to x
as y is: the size of the pool of rows that, from x, look as good as another answer row. A list of J rows names y's
cluster when that pool is not much larger than J, or lies in the answer's few clusters anyway. For a query that is
itself like a row, the answer is the query's own neighbourhood and the pool is about k·2^(D/2) for a local dimension
D (Proposition 1.3 in its Euclidean limit): 0.9k on two-dimensional sheets, 1.8k in eight-dimensional blobs of 110
rows, 35k in the smooth control. For an OOD query the answer rows are picked out of a larger pool by a direction
in which the rows do not vary together; proposal 03's sentence for it is exact: "the found row's neighbours share
its nuisance, which the query does not rank by". They can then be close in cosine and far in rank. Proposition
1.3's remark says this for the smooth case; its claim that lists work "where cos φ is far above 0 for answer pairs"
is the part the table refutes.

A second condition is needed and is trivial: there must be room. The planted corpus in distribution has T_32 = 0.77
and no gain, because the answer does not leave its cell.

In the language of Theorem A, T_J measures whether the answer is one dependent block that a found member exposes,
and the number of clusters the answer holds bounds how many units that block spans.

### 5.5 What to measure on real embeddings to know the regime in advance

The gate tests the lists; these are the cheaper measurements that say what to expect, in the order of their cost.

1. **T_J at J = 8 and 32, and the median rank ρ̃ / k, per query law.** For 1,000 queries: the exact top k, then the
   J nearest rows of each answer row by brute force (10⁴ rows against N). No partition and no index. For
   in-distribution queries drawn from the corpus it is a property of the corpus alone, the transitivity of its
   k-nearest-neighbour graph, and can be had at build time from a sample of rows used as queries. For OOD queries
   it needs the OOD queries. *Reading, from the seven cells above and no more:* T_32 ≥ 0.65 is the regime in which
   lists gained; T_32 ≤ 0.3 the regime in which they lost; between is untested.
2. **Room**: the clusters holding the answer and the clairvoyant order's rows against the static order's, from the
   same exact scores once a partition is fitted. If the answer lies in fewer than about 1.5 units nothing is to be
   gained at that unit size.
3. **The coverage ratio** of the proposal's §1.7 item 1, with one addition: report it at an equal number of
   clusters, as here, and also for the centre key of the found row, which is the control that separates "the list
   knows something" from "any second query helps".
4. **The block's span**, for Proposition E and Theorem A: the mean number of answer rows in other units that one
   answer row's list reaches. It bounds the gain of a first-hit reader (R₁ ≤ h·R) and is the h of the theory.

I would drop from the gate's reading: the mean cosine between answer rows against τ_k², κ_co as a predictor of the
lists (it remains the input of Proposition 3.1), and any bar set on the oracle router at one weight (R5).

*Limits.* Seven cells, one fit and 200 queries each, three synthetic generators. The split is clean and the
thresholds are not calibrated. On data where 0.3 < T_32 < 0.65 this report says nothing.

## 6. R5 to R8: what is and is not a ceiling or a floor

**R5. The "oracle router" is not the ceiling of list-following orders.** §1.7 item 2, §2.7 item 2 and §3.7 set
bars on the oracle router as "the ceiling of every list-following order". It is one order, with votes from true
answer rows weighted 1,000 times the static share, and the proposal's own tables have the plain row lists reading
fewer rows than it by a wide margin on the smooth control (0.86 / 0.81 / 0.80 against 0.70 / 0.66 / 0.74) and by
small margins elsewhere: clumped at recall 0.99 (1.69 against 1.62), clumped at 25k and 50k, and filament at 25k
and recall 0.95 and 0.99 (1.09 and 1.07 against 1.05 and 0.98). My runs repeat it (§5.2: smooth 0.84 / 0.85 against
0.68 / 0.74; clumped OOD 0.92 / 0.90 against 0.85 / 0.86). An oracle that reads worse than the static order on the
control is a reader with a wrong weight, not a ceiling. A bar set on it can pass or fail for reasons unrelated to
the lists. *Repair:* the ceiling of a list reader at a given J is the best order that is a function of the static
shares and of the lists of true answer rows found, which is a dynamic programme; a usable stand-in is the oracle at
the best β of a grid, reported with the grid. The honest bar is the coverage ratio of §1.7 item 1, which has no
weight in it.

**R6. The gap to the clairvoyant order is not headroom.** §2.1 argues: model T proves nobody reads fewer than
B_leaf; the clairvoyant order and graph indexes read far fewer on real data; "the model must be missing something
that both use". The first half of the inference fails. In model T itself the clairvoyant order reads at most k
units at every N (Proposition 2.3 needs no model), while Theorem 6.20.2 holds. The clairvoyant order is told the
realisation, which the model's readers cannot know; its distance from them measures the noise, not a missing
structure. Model C repeats the lesson: the clairvoyant order reads at most k units, Proposition 2.2's floor is at
ϑ_A + ϑ_B, and with clumps of two no reader comes within a factor 4.0 of that floor at 10⁶ (§2.3). So "the whole
growth N^v is order gap" is true as a definition and says nothing about what an order can recover; proposal 01
reaches the same reading from its side ("the clairvoyant gap is the realisation"). The "granularity gap" of §3.2,
n̄/(1 + (k − 1)κ_co), has the same defect in another form: it is a ratio of two lower bounds, and a ratio of lower
bounds bounds nothing. A graph does not read r²k rows.

By the proposal's own test (§2.7 item 3), the tree law should be checked before a crossed model is built on it.
The figures are on record: the audit quotes ϑ of 0.36 to 0.45 at the cluster level, so 1 − ϑ + 0.1 is 0.65 to
0.74, and §6.11 measures v of 0.20 to 0.41 at recall 0.9. I have not checked at which K those shares were
measured, and at a fixed leaf size the share rises with N, so this is a pointer and not a finding; but as the
proposal words its test, model T fails it.

**R7. Theorem 6.4.2: exactly which hypothesis is dropped, and whether real data drops it.**

- *The identity and the first inequality of (6.3) hold for any law.* The proposal is right. Verified exhaustively
  (§1, Proposition 0.1).
- *The second inequality, G_c(X_{−c}) ≤ n_c F̄_c(τ_{−c}), uses one thing:* that the expected number of rows of c
  above a level t, given the scores X_{−c} of the other clusters, is the unconditional n_c F̄_c(t). That is
  independence of cluster c's scores from the rest, given I. The i.i.d. half of M1 is not used, if F̄_c is read as
  the mean survival function of the rows of c (the 200 product laws of the enumeration are not i.i.d. within a
  cluster, and none passes the ceiling).
- *With stored lists the hypothesis must hold given the lists too.* The proposal's ℋ_c is larger than σ(X_{−c}): it
  holds the identities of the rows found and their stored bytes. Theorem 6.4.2 then bounds a list reader only if
  the scores of c are independent of (X_{−c}, identities, lists).
- *Every corpus drops that.* For unit vectors and a linear score, s(y) = s(x) + q·(y − x) ≥ s(x) − ‖x − y‖, so a row
  that x's list names at cosine at least rim_J(x) scores at least s(x) − √(2(1 − rim_J(x))) [proved, unrefereed: the
  referee's; one line]. Its score does not have the law F_c. Proposition 1.1 is the Gaussian form of the same fact.
  So Theorem 6.4.2 never forbids a list reader, on any data. It also promises nothing: the question is whether the
  named units are worth more than the units the static order would read next, which is a matter of size.
- *A remark on M1 itself.* I holds μ_c = q·m_c for K centres. When the centres span ℝⁿ (K ≥ n, as in the worked
  example with K = 999 and n = 768), I determines q, and for a fixed corpus every score. If the query is the only
  thing random, then "given I" nothing is, and Lemma 6.2.1's g_c = E[N_c | I] is N_c. M1 is therefore a statement
  about what an order chooses to ignore, not a property a corpus has or lacks. A test of it must name the coarse
  statistic conditioned on (for instance ζ_c), and Proposition 0.1 (1) should say "depends on the law only through
  E[N_c | the statistics the order uses]". This touches chapter 6, not only the proposal, and I record it for the
  Editor.

Theorem 6.20.2 is the same: its remark extends it to "any further information independent of the level-D
increments", and a list is not. Theorem A is its extension to information that depends on the increments of a
bounded block.

**R8. Proposal 01's Theorem 1.3 and Proposition 2.2 can both be true, and are about different readers in different
models.**

- *What Theorem 1.3 proves.* In the pair model (one answer X correlated ρ with the query; every other row
  independent of the pair), for read regions R_c that are fixed sets: a **static** rule, the cells read being a
  function of q alone. Its Remark (i), "whatever summary of a cluster the router holds, of any size", needs the
  summary to be independent of the answer row; a summary computed from the cell's rows, the answer among them,
  makes R_c depend on X, and a summary large enough to hold the rows reads one cell. The proposal's own toy saw
  this leak ("with the answer among the fitted rows … two configurations dipped below").
- *What it sketches.* Remark (ii) extends it to rules that adapt to the rows read, and tags the extension a sketch.
  The argument covers a reader that uses the **scores or vectors of other rows**, which the pair model makes
  independent of (Q, X). It does not cover two things. (a) A stop on finding the answer: with one answer per query,
  finding it says the other cells hold none, the counts N_c are dependent through Σ_c N_c = 1, and the reader that
  reads in the static order and stops on a hit has the static rule's recall with a smaller mean share. The sibling
  referee's `static-floor/s4_adaptive.out` appears to compute this; I did not check it. (b) A stored list: the list
  of a found row is a function of every row, the answer included.
- *So "any router" there does not include a reader that chooses its next cell from the lists of rows it has
  read.* It includes every static router whose summaries do not see the answer row, and, if the sketch is
  completed, readers that adapt to scores alone.
- *Proposition 2.2* is about every adaptive reader of leaves in model C, which has what the pair model lacks: a
  term B shared by leaves under different parents and hidden from the centres. With ϑ_B = 0 the two floors of
  Direction 2 coincide and adaptivity adds nothing, as in the pair model.

One caution on carrying proposal 01's model here. In the pair model with several answers ρQ + √(1 − ρ²)·Z_j, two
answers have cosine ρ², the product law of Proposition 1.3, and it is tempting to read a corpus that the pair model
fits as one where lists gain nothing. That does not follow. Whether one answer is in another's list is a matter of
rank and not of cosine (§5.4), and the rank depends on how dense the other rows are near an answer, which the pair
model does not fix. Nor does the answer's footprint decide it: in my runs the footprint relative to independent
placement is 0.64 to 0.82 in all seven cells, those where lists gain and those where they lose.

## 7. Smaller findings

**R9. §1.5 carries a share measured in one regime to corpora whose regime is unknown.** "The lists recovered 40 to
60% of the logarithm of the clairvoyant gap" is right of the toy's clumped cells in distribution (R2 item 4
confirms it), and those are cells with T_32 of 0.65 to 0.87 (§5.4). §1.5 applies the share to the clairvoyant
gaps of glove, yahoo and LAION text to get 2.2, 1.3 and 1.7 times. Where T_32 is low the share is negative, in the
toy. So the three figures are conditional on a measurement nobody has made, and the bracket "1.2 to 2 times" should
carry that condition in the same sentence.

**R10. §0.4 (navigability).** Checked at the source where a line says so. Diwan, Gou, Musco, Musco and Suel
(arXiv:2405.18680): a navigable graph of average degree O(√(N log N)) for any N points and any distance, and
random points in O(log N) dimensions admit none of average degree O(N^α) for α < ½ [cited: abstract and theorem
statements through a search summary of the arXiv page]; the proposal's statement is right. Indyk and Xu
(arXiv:2310.19126): the ((α + 1)/(α − 1) + ε)-approximation in O(log_α(Δ/((α − 1)ε))) steps is their Theorem 3.4 and
the degree bound O((4α)^dd·log Δ) their Lemma 3.3 [cited: read on ar5iv]; right. Laarhoven, and Prokhorenkova and
Shekhovtsov, as the proposal has them [cited, unchecked: only the second paper's abstract was reached]. The
section's conclusion, that no theorem of that literature separates a graph from a partition on such data, is fair.
"That is the shape of a flat partition index" is an analogy and should be marked as one: navigability there is
about reaching a data point from any start, not about approximate search for a query off the data.

**R11. The stop.** §1.9 says a list-named cluster "enters outside" the window stop's order. Proposition D gives the
one guarantee available: with the two-phase reader the extra read is at most k·ℓ units a query, whatever the stop.
At ℓ = 2 or 3 foreign clusters a row (§1.4) that is 20 to 30 clusters, against the 15 to 75 the notes report read
to recall 0.95 at 1M (§6.11). So a list must be far shorter than k·ℓ in effect, or the accounting itself eats the
gain; the toy's 1.9 clusters named at J = 8 is the relevant figure, and the gate should report clusters named per
query beside rows.

## 8. Known against new, and whether any of this is a paper

| Statement | Status after this report | Published, routine or new |
|---|---|---|
| Proposition 0.1 | stands | routine: the tower property; the form of every stochastic-probing bound |
| Proposition 1.1 | stands in model K | routine: Gaussian conditioning (kriging); its use to price an unread cluster from a found row I did not find published |
| Proposition 1.2 | stands | routine |
| Proposition 1.3 | stands with repairs | textbook identity; the rank law is a cap-volume computation of the kind in the analyses of NN-descent and of graph search on the sphere |
| Proposition 1.4 | stands | routine: sublinearity of a support function; pivot-based pruning in kind |
| Proposition D, E (Conjecture 1.5, parts 1 and 2) | proved here, unrefereed | routine |
| Conjecture 1.5, part 3 | computed | known in kind: the miss law of redundant assignment (SOAR, spill trees, multi-probe) |
| Propositions 2.1, 2.2 | stand | corollaries of the notes' Theorem 6.20.2 |
| Proposition 2.3 | stands | trivial |
| Theorem A, A′, Proposition B | proved here, unrefereed | routine in proof (a knapsack bound over independent blocks); I did not find the statement. The adaptivity-gap literature assumes independent items (Bradac, Singla and Zuzic 2019, as the notes cite it); with correlation the nearest work is Pandora's box with correlations (Chawla et al., arXiv:1911.01632), which is about approximation by partially adaptive rules, not a block bound [cited, unchecked: abstracts] |
| Conjecture C | open | new as far as I can find; small |
| Proposition 3.1 | stands | routine: a collision-probability bound on a support |
| Lemma 4.1 | stands | routine: the cells meeting a convex set are connected; it is why greedy search on a Delaunay graph is exact |
| Proposition 4.2 | stands | a definition |
| The mechanism of Direction 1 | open, empirical | the idea is published at the level of rows: graph-based adaptive re-ranking (MacAvaney, Tonellotto and Macdonald, CIKM 2022, arXiv:2208.08942) scores the corpus-graph neighbours of the best documents found, on the clustering hypothesis, and LADR (Kulkarni et al., SIGIR 2023, arXiv:2307.16779) seeds a proximity graph from an inverted index and explores the neighbours of the top results until they stop changing [cited: abstracts through search summaries]. A partition index whose rows carry the *clusters* of their neighbours, and re-ranks unread clusters by them, I did not find in two searches; RAIRS (arXiv:2601.07183) and SOAR are static redundant assignment |
| The measurement that decides the regime | - | published in kind: Voorhees' nearest-neighbour test of the cluster hypothesis (SIGIR 1985) counts how many of the n nearest neighbours of a relevant document are relevant [cited: descriptions of the test; the paper was not read] |

**Is any of it publishable in its own right?** Not as it stands, and I would not present it as close.

- The surviving statements of the proposal are routine or corollaries of the notes' own theorem. The statement that
  would have been new, an order that changes the exponent, is false in the model offered.
- What the refereeing produced is a negative result of some interest: in a Gaussian tree model with a hidden
  cross-cutting grouping, adaptivity is worth at most the size of the grouping's blocks, and nothing in the
  exponent until the blocks are polynomially large. The proof is ten lines. It is a remark in a paper, or a section
  of the notes; it is not a paper.
- A paper would need three things none of which exists yet. First, Conjecture C proved with matching bounds, and
  its many-level form. That form is close to a problem Addario-Berry and Maillard treat (arXiv:1810.05129). Their
  main model lets an algorithm query any vertex of the tree, internal ones included, and gives a linear-time
  algorithm below a level x_* and exponentially many queries above it. Their Section 4 treats the weaker model
  that reads leaves only: an internal value is estimated by averaging the leaves below it, any level below x_* is
  reached in N′^(2+o(1)) queries (N′ the depth), and the hardness above x_* carries over [cited: the abstract, and
  Sections 1, 4 and 5 on ar5iv through a summary; not read line by line]. What I did not find there or elsewhere is
  the crossed case: one grouping whose values are given, a second, hidden one that can be read only through
  leaves, and finitely many levels (the step profile, to which chapter 6 already says their theorem does not
  transfer). Second, evidence that real corpora have blocks of the size the theorem needs. Third, a reader that
  attains the bound.
- "Why a graph index reads fewer vectors than a partition index" is not answered by model C, in which a reader of
  single rows with the whole membership table for nothing still reads N^(1 − ϑ_A) rows. The proposal's sentence
  "its edges are the membership table" should go. Model C is not a model of a graph index.

## 9. What the track should stop believing, and what it may keep

*Stop believing:*

1. that an order can change the exponent v of §6.11 by following rows already found, on the strength of model C.
   In model C it cannot (Theorem A), and Conjecture 2.4 is refuted. §2.5's "6 to 15 times from 1M to 1B" and the
   brief answer's "the gain grew with N" as a law should go;
2. that the toy measured exponents. It measured, over one decade and with the corpus drifting, lists that recover
   about half of the logarithm of the clairvoyant gap on clumped synthetic data in distribution;
3. that the gap to the clairvoyant order is room. It is room plus realisation, and in every model the notes have,
   it is mostly realisation;
4. that 1 − (1 − r)^(1/h) is the best a first-hit router can need. It is the independent, equal-chance case; the
   bound is r/h;
5. that proposals 03 and 05 disagree. They ran different readers on different query laws, and each result holds
   on the other's corpus;
6. that the cosine between answer rows, or κ_co, says whether lists will work. The rank does;
7. that the oracle router at β = 1,000 is a ceiling;
8. that Proposition 2.2 says what a partition index "can reach with lists". It says what a reader told every clump
   value would pay.

*Keep:*

- Direction 1 as a mechanism worth the gate's measurement, for a constant: 1.3 to 1.7 times in rows in the two
  synthetic cells where T_32 ≥ 0.65 and the answer straddles units, and 5 to 35% more rows elsewhere unless the
  weight is fitted to zero. Whether any real corpus is in the first regime is what the gate decides; nothing in
  this report bears on that;
- Proposition 1.1 as the right form of a list's vote, with the repair to G_c;
- Proposition 3.1 with its exact form, and Proposition D as the accounting for a two-phase reader;
- Theorem A and Proposition B, if a second reader confirms them, as the statement of what dependence between
  leaves is worth to a reader of leaves: at most the size of the dependent block.

## 10. Computations

All under `program/less-work/referee/adaptive/`, run as
`taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 …`.

| Script | Output | What it does |
|---|---|---|
| `model_c_floor.py thA thB r` | `out_model_c_floor_*.txt` | quadrature in model C, h = 2: static, Proposition 2.2's floor, Theorem A's floors, the least cost of any adaptive reader, the conjecture's rule, the conjecture's right side; local exponents. Checks itself against the chapter's three B_leaf values |
| `model_c_sim.py thA thB r h [clumps] [N]` | `out_model_c_sim.txt` | sampled clumps, any h: static, the conjecture's rule with a price, and a rule that buys a first read for information |
| `p2_attack.py thA thB r h` | `out_p2_attack.txt` | static rules that use the membership table (Proposition 2.1); a reader told every B_g (Proposition 2.2) |
| `tiny_enum.py` | `out_tiny_enum.txt` | exact enumerations: identity (6.3) and its two ceilings over every adaptive policy; Theorem A on small discrete instances by exhaustive dynamic programming; Proposition 3.1 against the exact clairvoyant optimum |
| `prop_checks.py` | `out_prop_checks.txt` | Propositions 1.1, 1.3, 1.4, Conjecture 1.5 parts 2 and 3, Lemma 4.1, Proposition 4.2 |
| `reconcile.py CORPUS SEED [N] [NQ] [classes] [short]` | `out_reconcile_*.txt`, `out_scale_*.txt` | both toys' corpora, both query laws, both readers; the statistics of §6; the scaling check of §3 |

*Limits.* Everything here is a model or a toy. The quadrature's optimum is exact only for h = 2 and a fixed level;
for the k best Theorem A′ is proved and not computed. `reconcile.py` uses one k-means fit and 200 queries a cell,
fewer than the proposal's 300, and the leaves study's warning applies to it as to the proposal: a ratio between
0.85 and 1.15 is noise. No statement in this report is about a real corpus.

## 11. Symbols (local to this report)

| Symbol | Meaning |
|---|---|
| h | the number of leaves in a clump or block (the proposal's use; chapter 0's h is a half-width) |
| 𝒢, 𝒬 | what the reader is told for nothing; the set of leaves it queries (as in §6.20) |
| p_i, P_g | P(U_i ≥ T \| 𝒢); its sum over the leaves of block g |
| t̄ | the expected number of targets |
| B_st(r), B_blk(r) | the static optimum; the block-knapsack floor of Theorem A |
| B_leaf(r; ϑ) | Theorem 6.20.2's floor at explained share ϑ |
| γ | in Conjecture C only: the exponent of the clump size, h = N^γ |
| ℓ | in §4 and R11: the longest stored list, in units; in Proposition B: a level |
| R(B), R₁(B) | the proposal's static recall and first-hit recall after B units |
| ϱ, z, ζ_c, κ_co, W, L_J, NN_J, rim_J | as in the proposal's §0.2 |
