# Proposed text for chapter 3

Track `soundness-rand`, 24 November 2026. Nothing below is in the chapter; it is for the chapter's editors to place.
Every new result is tagged **[proved, unrefereed]** here. An independent referee has since read the claims
(`referee/referee-1.md`, 24 November 2026) and asked for seven repairs, all made below; which results may carry
[proved, refereed] when the text enters the chapter is for the editors, from the referee's §5, and no tag has been
changed here on that account. Proposition 3.X.10′ and Lemma 3.X.2 (b′) are the referee's own statements and proofs
and stay [proved, unrefereed] until someone else has read them. The claims, the scripts and their counts are in
`CLAIMS.md` beside this file (C0–C12).

The passages quoted for replacement in Part B were checked against `theory/03-randomised.md` as it stood at commit
`7fd1f08` (the later of the day's checkpoints; Part I, Open and Editor's query 21 are unchanged there since
`91f0520`). The code under `crates/` is the same at both commits.

**What is proposed, and where.**

1. A new section at the end of Part I, after §3.10, written here as **§3.X** with results 3.X.1 to 3.X.11 (with 3.X.4′, 3.X.5′ and 3.X.10′) (numbers for
   the editors to assign). It replaces the chapter's missing "integer form of the randomised levels": the build has
   none, and the section proves what the build does instead.
2. Seven small replacements elsewhere in chapter 3, and three lines for chapters 1 and 7 (Part B below).

---

## Part A. The new section

### 3.X From the law to the decision: the randomised levels as built

§3.1 to §3.10 give a real-valued interval and the probability that it fails. The index does not evaluate that
interval in real arithmetic: it rounds the stored scalars, builds 16-bit tables from rounded weights, and evaluates
the level in f32. This section shows that nothing is lost on the way. For every ω the interval the index computes
contains a real-valued interval (Theorem 3.X.8), and that real interval fails on a given side with probability at most
δ (Proposition 3.X.1). A wrong decision at a randomised level therefore lies inside the failure of the real interval of
its (row, level). The real interval depends slightly on the code path; the event that its random part fails does
not, and that event is what the union bounds of §3.7 and §3.8 count (Corollary 3.X.10, Proposition 3.X.10′,
Proposition 3.X.11). The section is to the randomised levels what chapter 1, §1.6 is to the
deterministic ones, with one difference of kind: **the randomised levels are not decided in integers.** The design's
integer form (Lemma R and Theorem R of `integer-kernel.txt` §2) was not built; As built lists the departures.

The model is Part I's: each R_j is an exactly orthogonal matrix with the Haar law, the blocks' rotations are
independent, and they are independent of the corpus, the centres and the query; a row's rotated block is the exact
product. What floating point does to the rotation itself is outside the model and is listed at the end.

**How the results combine.** The real interval is built from chapter 1's fixed terms and the error law
(Proposition 3.X.1). Six lemmas then bound, one source at a time, the distance between what the code holds and what
that interval is made of: the stored scalars (3.X.2), the query's block norms (3.X.3), the deterministic sum the level
starts from (3.X.4), the blocks' table sums (3.X.5), the rounding of the rotated weights (3.X.6) and of κ (3.X.7).
Theorem 3.X.8 adds them up through the f32 evaluation, counting every rounding.

**Setting and symbols.** q·m, α, m·r, η (the item scale), h_fix and e_fl are chapter 1's (§1.2, §1.6), as the f32
values the code uses, read as reals; ŝ is the row's deterministic table sum on the ideal tables, as in §1.6. u = 2⁻²⁴
is the f32 rounding unit and ū = 2⁻⁵³ the f64 one. A **position** p is a coordinate c(p) of the group's basis taken in
the build's order of importance, with profile weight τ_c; the positions of block j are consecutive. For a row, e_c is
the error the 32-byte prefix leaves in coordinate c, and its block is w_j[p] = e_c/τ_c, with y_j = R_j·w_j. For a query
and a cluster, Δ_V is the offset in the group's coordinates and Δ_j[p] = Δ_V,c·τ_c its weight on block j; x_j and m_j
are the query's and the centre's weights, so Δ_j = x_j − α·m_j. At randomised level ℓ, C_ℓ is the set of coded blocks;
for j ∈ C_ℓ, ō_j is the block's decoded code at its latest rise (each entry a sum of ±2^−(b+1) over the bits read, so
below 1 in magnitude), κ_j = ‖y_j‖²/⟨ō_j, y_j⟩, φ_j the angle between ō_j and y_j, e_j = κ_jō_j − y_j the error in
rotated coordinates and A*_j = ⟨R_jΔ_j, ō_j⟩ the ideal table sum. A bar marks an upper bound the query holds; a hat, a
computed value. Four letters here are close to others in the notes and are not them: A*_j and its accumulator Â_j are
table sums, not chapter 0's error scale A_j = ‖y_j‖·tan φ_j; e_j is a block's error in rotated coordinates, not
chapter 1's e_ℓ, the coding error of a deterministic level; D_fix below is the prefix's remainder, not chapter 1's
weights D_ℓ; and h_det is the deterministic part of a half-width (T stays chapter 0's tail T(a; x)).

**Degenerate blocks.** κ_j and φ_j are undefined when y_j = 0 or ⟨ō_j, y_j⟩ = 0. If y_j = 0 the encoder stores κ = 0;
take κ_j = 0 and e_j = 0: the block's estimate is 0 and so is the truth, and every statement below holds. If
⟨ō_j, y_j⟩ = 0 with y_j ≠ 0, or κ_j is above f32's range, the decoded κ is +∞ and the level's bounds are NaN or
infinite on the side that decides nothing; the first of these is cos φ_j = 0, inside the event Lemma 3.X.2 (b)
excludes. If κ_j is below f32's normal range (under about 10⁻³⁸) its stored value is off by more than u relatively
but by at most 2⁻¹⁵⁰·|Â_j| in the estimate, inside Theorem 3.X.8's underflow allowance. Elsewhere "κ_j in range"
means 0 < κ_j within f32's normal range.

**What the level computes.** A survivor carries, per block, the decoded ȳ_j ≥ ‖y_j‖ and, once the block is coded,
the decoded κ̂_j and t̄_j, and the f32 accumulator Â_j of its table sums. The query holds Δ̄_j ≥ ‖Δ_j‖, the f32 constant
ĉ_ℓ, the f32 deterministic sum adet with its allowance edet, and three allowances per block: e_tab,j for its tables,
e_w,j for the rounding of its rotated weights, and dκ_j for the rounding of κ. In f32, with every sum and product
rounded and the half-width's sums fused:

    e   = (q·m + α·m·r + η·adet) + Σ_{j∈C_ℓ} κ̂_j·Â_j,
    hh  = [ ĉ_ℓ·√(Σ_{j∈C_ℓ} (ȳ_j t̄_j Δ̄_j (1 + 16u))²/d_j)
            + h_fix + η·(edet + e_fl) + 16u·(|q·m + α·m·r| + |η·adet|)
            + Σ_{j∉C_ℓ} ȳ_j·Δ̄_j
            + Σ_{j∈C_ℓ} ( (dκ_j + 16u)·|κ̂_j·Â_j| + κ̂_j·(e_tab,j + e_w,j)·(1 + dκ_j) ) ]·(1 + 16u),
    lb  = e − hh,      ub = e + ψ·hh.

The code writes the factor as 1 + 10⁻⁶; in f32 that is 1 + 2⁻²⁰ = 1 + 16u exactly. A row is taken in when lb ≥ t − tol
and left out when ub < t, the thresholds rounded as in Lemma 3.X.9. The lines of the half-width are, in order: the
random term; the prefix (chapter 1's fixed term, the tables' and weights' allowances at the deterministic levels, and
the f32 evaluation of the estimate's constant part); the blocks not yet coded, by Cauchy–Schwarz; and, for each coded
block, the rounding of κ and the **slot**, the allowance per unit of κ for its tables and weights.

**Hypothesis D** (chapter 1's part). |q·x − (q·m + α·m·r + η·ŝ + Σ_c Δ_V,c·e_c)| ≤ h_fix + η·e_fl, where q·x is the
score the exact read returns. This is the certificate of chapter 1, 1.2.3, before its unread part Σ_c Δ_V,c·e_c is
bounded by Proposition 1.2.1. It carries 1.2.3's tag, [sketch: gap named]. ŝ, and with it the hypothesis, is the
code path's own: the ideal tables are those of the path's f32 weights, which differ between own and combined tables
(chapter 1, Proposition 1.6.8 (i)).

**Proposition 3.X.1** (the real interval). [proved, unrefereed] In the model and under Hypothesis D, fix a row, a
query fixed independently of ω and a randomised level ℓ. Let b̄_j ≥ ‖y_j‖‖Δ_j‖ and ā_j ≥ ‖y_j‖·tan φ_j·‖Δ_j‖ be any
functions of the row's rotated vectors and the query, let c_ℓ satisfy T(a; c_ℓ·√(Σ_j a_j²/d_j)) ≤ δ for every a ≥ 0 over
the dimensions d_j, j ∈ C_ℓ, and let

    Ŝ_ℓ = q·m + α·m·r + η·ŝ + Σ_{j∈C_ℓ} κ_j·A*_j,
    H̄_ℓ = h_fix + η·e_fl + Σ_{j∉C_ℓ} b̄_j + c_ℓ·sd̄,      sd̄² = Σ_{j∈C_ℓ} ā_j²/d_j.

Then Pr_ω[q·x > Ŝ_ℓ + H̄_ℓ] ≤ δ and Pr_ω[q·x < Ŝ_ℓ − H̄_ℓ] ≤ δ.

*Proof.* The positions are a permutation of the coordinates and R_j is orthogonal, so
Σ_c Δ_V,c·e_c = Σ_j ⟨Δ_j, w_j⟩ = Σ_j ⟨R_jΔ_j, y_j⟩. For j ∈ C_ℓ, y_j = κ_jō_j − e_j, so ⟨R_jΔ_j, y_j⟩ = κ_jA*_j −
⟨R_jΔ_j, e_j⟩. With Hypothesis D,

    q·x − Ŝ_ℓ = D_fix + Σ_{j∉C_ℓ} ⟨Δ_j, w_j⟩ + X_ℓ,      |D_fix| ≤ h_fix + η·e_fl,      X_ℓ = −Σ_{j∈C_ℓ} ⟨R_jΔ_j, e_j⟩.

For j ∉ C_ℓ, |⟨Δ_j, w_j⟩| ≤ ‖Δ_j‖‖y_j‖ ≤ b̄_j. The code ō_j is a function of y_j alone (the encoder chooses among six
scales from y_j's own root mean square, and κ_j and φ_j are computed from ō_j and y_j), so by Lemma 3.2.1, given the
rotated vectors, ⟨R_jΔ_j, e_j⟩ = a_j·U_j with a_j = ‖y_j‖ tan φ_j·‖P_{w_j⊥}Δ_j‖ ≤ ā_j and the U_j independent coordinates
of uniform unit vectors of ℝ^(d_j). So Pr[X_ℓ > c_ℓ·sd(a) | rotated vectors] = T(a; c_ℓ·sd(a)) ≤ δ, with
sd(a)² = Σ a_j²/d_j. Because sd̄ ≥ sd(a) pointwise, {X_ℓ > c_ℓ·sd̄} ⊆ {X_ℓ > c_ℓ·sd(a)}. Integrate; the lower side is the
same by symmetry. ∎

Two things are worth noting. The rounding up of the scales is here an inclusion of events: c_ℓ is valid for the true
scales whatever they are, so no monotonicity is needed, and scalars calibrated on other rotated rows are covered
without further argument. Theorem 3.8.1 is what the certificate of c_ℓ needs, not this step. And the hypothesis on c_ℓ
is Theorem 3.8.3's c* for several blocks and the exact quantile for one.

**Lemma 3.X.2** (the stored scalars). [proved, unrefereed] In the model, for every row, block and rise:

(a) ȳ_j ≥ ‖y_j‖;

(b) t̄_j ≥ tan φ_j, provided cos φ_j ≥ 10⁻⁹ and tan φ_j ≥ τ₀(n_j) = √(10⁷·(2n_j + 8)·ū), which is 0.0005 to 0.0008 for
blocks of 96 to 288 positions;

(b′) t̄_j ≥ tan φ_j, provided cos φ_j ≥ 10⁻⁹ and every value of the block's tan table at that rise is at least
τ₀(n_j) (the referee's condition and proof; [proved, unrefereed]);

(c) κ_j·(1 − η_κ,j) ≤ κ̂_j ≤ κ_j·(1 + η_κ,j) whenever κ_j is in range, with η_κ,j the bound of the block's κ grid at
that rise;

and the query decodes ȳ_j, t̄_j and κ̂_j to the very f32 values the encoder checked.

*Proof.* (a) The encoder computes ‖y_j‖ in f64 with relative error at most (n_j/2 + 2)·ū and stores the first grid
value, or an exact escape, that is at least (1 + 10⁻⁷) times it. (b) It computes cos φ_j as ⟨ō_j, y_j⟩/(‖ō_j‖‖y_j‖),
clamps it to [10⁻⁹, 1], takes tan from it, and stores the first table value, or an escape, at least (1 + 10⁻⁷) times
that. Each ō_j[p] has the sign of y_j[p], so the three sums are of non-negative terms and the computed cosine has
relative error at most ε = (2n_j + 8)·ū to first order. The lower clamp does not act when cos φ_j ≥ 10⁻⁹. A computed
cosine of 1 or more gives a computed tan of 0; the bound that follows holds there too, because then
tan²φ_j ≤ 2ε·(1 + tan²φ_j). So the computed tan² is at least tan²φ_j − 2ε·(1 + tan²φ_j), and (1 + 10⁻⁷)² times it
is at least tan²φ_j once tan φ_j ≥ τ₀. (b′) If tan φ_j ≥ τ₀ this is (b). Otherwise the stored value is a table
value, or an escape, which is taken only above every table value; either is at least τ₀ > tan φ_j. (c) The encoder accepts a grid code only if the decoded value is within
0.999·η_κ,j of its f64 κ, and otherwise stores the nearest f32. The decoded values agree because both sides form the
same f32 products of the same table entries. ∎

Condition (b) is not vacuous. Below τ₀ the computed tan can be anything down to 0 while the true one is not, so the
shortfall of the stored value can be total; in absolute terms it is at most √(2ε·(1 + tan²φ_j)), 2 to 4·10⁻⁷ at the
index's block sizes, and no term of the half-width covers it. The build's assertion compares the decoded tan with
the computed one and cannot see it (As built, Measured). (b′) removes the condition on tan φ_j at the price of one
on the tables, which a build can assert and which the fitted tables meet with room when the fit ran. Under the
model, cos φ_j < 10⁻⁹ has probability below 10⁻⁷⁴ for a rise of at least 16 positions [computed]; for tan φ_j < τ₀
there is only a union over code directions with the measure of a cap, about 10^(3 − 0.59·n_j)
[sketch: gap named: the cap bound is quoted, not proved].

**Lemma 3.X.3** (the block norms). [proved, unrefereed; to first order in u] Δ̄_j ≥ ‖Δ_j‖ for every block, for
n ≤ 3,900.

*Proof.* ‖Δ_j‖² = ‖x_j‖² − 2α⟨x_j, m_j⟩ + α²‖m_j‖². The code holds the two squares as f64 sums and the product as an
f32 dot product of two rounded vectors, whose error is at most (n/64 + 8)·u·‖x_j‖‖m_j‖ (two casts, at most n/64 + 3
fused additions per lane, two or three rounded additions of the lanes, and Cauchy–Schwarz). It adds
2|α|·max(n/64 + 8, 70)·u·‖x_j‖‖m_j‖ and 10⁻¹²·‖x_j‖², takes the root, and multiplies by 1 + 10⁻⁷ before the cast. The
f64 errors, at most 3(n_j + 4)·ū·(‖x_j‖ + |α|‖m_j‖)², are covered by the two added terms when |α|‖m_j‖ ≤ 10⁷·‖x_j‖
and by the factor (1 + 10⁻⁷)² otherwise. ∎

**Lemma 3.X.4** (the deterministic sum, integer levels). [proved, unrefereed] Where the deterministic levels are
decided in integers, and given equation (1) of Lemma 1.6.1 for the built B and δ_ℓ, |adet − ŝ| ≤ edet.

*Proof.* At the first randomised level the code forms adet = fl32(fl64(B + σ·Θ)) from the exact
accumulator Θ = 256·Hs + Ls. σ·Θ is exact in f64, the sum rounds once and the cast once, so
|adet − (σΘ + B)| ≤ (u + 2ū)·(|B| + σ·THETA_MAX), and by (1), |adet − ŝ| ≤ δ_ℓ + (u + 2ū)·(|B| + σ·THETA_MAX). The
code's edet is fl32((δ_ℓ + 2u·(|B| + σ·THETA_MAX))·(1 + 10⁻⁶)), which is larger. ∎

**3.X.4′ (the deterministic sum, f32 levels).** [sketch: gap named] Where the deterministic levels are evaluated in
f32 (the k-NN refiner, and any cluster opened without the integer state), |adet − ŝ| ≤ edet.

*The argument and its gap.* There adet is the f32 sum over six levels of fl32(S·scale + off) and edet the f32 sum of
the tables' allowances. To first order the roundings need 21 units of u·Σ|w|·max|E| per part (the tables 14, the offset's
cast 1, the part value 1, the six-level accumulation 5) against 48 + 2n_p with own tables. With combined tables the
count closes only with the unused part of Proposition 1.6.8's allowance, and only if every deterministic field's table
has a non-negative and a non-positive entry, which the fit's tables have and the build does not assert.

Let W_j be the weights block j's tables are built from: fl32(q̃_p − fl32(α·m̃_p)) with own tables and q̃_p − α·m̃_p
with combined ones, q̃ and m̃ being the f32 casts of R_j x_j and R_j m_j.

**Lemma 3.X.5** (the tables of a block, own tables). [proved, unrefereed; to first order in u] For a block that has
risen at most four times, |Â_j − ⟨W_j, ō_j⟩| ≤ e_tab,j·(1 − 11u).

**Lemma 3.X.5′** (the tables of a block, combined tables). [proved, unrefereed; to first order in u; given
Proposition 1.6.8 (ii) of chapter 1, itself unrefereed] The same bound.

*Proof of both.* Â_j is the f32 sum over the block's rises of fl32(S·scale + off), with S the exact integer sum of the entries
looked up: a part has at most 256 units, so S < 2²⁴ and its conversion is exact. e_tab,j is the f32 sum of the parts'
allowances. A randomised field is one bit with entries ±2^−(b+1), so the products of a unit's fused chain are exact.
With own tables, in units of u·Σ_fields |W|·2^−(b+1) per part: the chain's three additions 3, the unit's minimum 3,
the shift by it 2, the product with the rounded reciprocal of the step 4, the offset's cast 1, the part value 1, and
the accumulation at most 3: 17, against 48 + 2n_p ≥ 56 in the allowance. The rounding to the grid is half a step per
unit, the allowance's first term without its factor 1 + 10⁻⁶. With combined tables Proposition 1.6.8 (ii) bounds the
table sum in real arithmetic; the part value and the accumulation need 4 units more on each side, against 8 − 3 on
the group's and 48 + 2n_p − 13 on the centre's. So the true error is at most the allowance less 10⁻⁶ ≥ 16.7u of it;
the allowance's casts and the three additions into e_tab,j lose at most 5.7u. ∎

**Lemma 3.X.6** (the rotated weights; the term `ewj`). [proved, unrefereed; to first order in u] In the model, for
blocks of at most 4,096 positions and every code,

    |⟨W_j, ō_j⟩ − A*_j| ≤ 0.76·e_w,j,      e_w,j = fl32(4u·(l₁(R_j x_j) + 1.001·|α|·l₁(m̃)) + 10⁻³⁰),

with l₁ the sum of absolute values (the first as the code's f64 sum). With combined tables the bound is 0.26·e_w,j.

*Proof.* |ō_j[p]| < 1, so the left side is at most Σ_p |W_j[p] − (R_jΔ_j)[p]|. The f64 products differ from the exact
R_j x_j and R_j m_j by at most n_j·ū·‖x_j‖ and n_j·ū·‖m_j‖ per position, in all at most
0.032u·(l₁(R_j x_j) + |α|·l₁(R_j m_j)), since ‖x_j‖ ≤ l₁(R_j x_j) and n_j² ≤ 2²⁴. Each cast costs u times the entry.
With combined tables nothing else rounds: 1.032u on each sum. With own tables the product α·m̃_p costs u·|α m̃_p| and
the subtraction u·(|q̃_p| + |α m̃_p|): 2.032u on the query's sum and 3.032u on the centre's. The allowance is 4u on
each, less rounding. ∎

This term is the randomised levels' counterpart of chapter 1's e_fl. It is stated against x_j and the centre, not
against Δ_j, as repair 3 of §3.3 requires, and that is what keeps it valid for a query near a centre: when
‖x_j‖ ≫ ‖Δ_j‖ the weights' rounding is of the size of u·‖x_j‖ whatever ‖Δ_j‖ is, and so is the allowance. The price is
width. κ̂_j·e_w,j is about 3.4·10⁻⁶·‖x_j‖/‖Δ_j‖ of the block's random term at depth 1 and n_j = 288 [model], so 1% of it
when ‖x_j‖ is 3,000 times ‖Δ_j‖.

**Lemma 3.X.7** (κ's rounding and the slot). [proved, unrefereed] Let dκ_j = fl32(η_κ,j/(1 − η_κ,j) + 10⁻⁶) and
η_κ,j ≤ 0.88; as built η_κ,j ≤ 0.415, because a κ grid has at least one step to the octave. For κ_j in range and
under Lemma 3.X.2 (c), |κ̂_j − κ_j| ≤ dκ_j·κ̂_j·(1 − u) and κ_j ≤ κ̂_j·(1 + dκ_j)·(1 − u). Hence, for reals
a and A with |a − A| ≤ E,

    |κ̂_j·a − κ_j·A| ≤ dκ_j·κ̂_j·|a| + κ̂_j·(1 + dκ_j)·E.

*Proof.* κ̂/(1 + η_κ) ≤ κ ≤ κ̂/(1 − η_κ), so κ − κ̂ ≤ κ̂·η_κ/(1 − η_κ) and κ̂ − κ ≤ κ̂·η_κ; the 10⁻⁶ pays for the cast and
the factor 1 − u. Then κ̂a − κA = (κ̂ − κ)·a + κ·(a − A). ∎

With a = Â_j, A = A*_j and E = e_tab,j + e_w,j this is the pair of terms the level carries for a coded block. The
factor (1 + dκ_j) on the slot is needed, because the code's κ-term multiplies the computed sum |Â_j| where the error
is proportional to the true one |A*_j|, and the two differ by up to E. Without the factor the allowance is short by
up to dκ_j·κ̂_j·min(E, |A*_j|), and the shortfall is attained (Measured). This is repair 1 of §3.3, for the slot the
build has.

**Theorem 3.X.8** (the computed interval contains the real one, as built). [proved, unrefereed; to first order in u]
Fix a row at randomised level ℓ, with at most four blocks, each risen at most four times, no f32 overflow, and
h_fix ≥ 4·10⁻⁶, η > 0, κ̂_j ≥ 0 and non-negative allowances (all as built). Suppose |adet − ŝ| ≤ edet (Lemma 3.X.4 or
3.X.4′, by the path), the bounds of Lemma 3.X.5 or 3.X.5′ and of Lemma 3.X.6 for the coded blocks, and Lemma 3.X.2 (c)
with every κ_j in range. Let
c′ = ĉ_ℓ/(1 + 15u), and let Ŝ_ℓ and H̄_ℓ be those of Proposition 3.X.1 with b̄_j = ȳ_j·Δ̄_j, ā_j = ȳ_j·t̄_j·Δ̄_j and
c_ℓ = c′. Then, as real numbers and for ψ ≥ 1,

    lb ≤ Ŝ_ℓ − H̄_ℓ      and      ub ≥ Ŝ_ℓ + ψ·H̄_ℓ.

*Proof.* Let E₀ = q·m + α·m·r + η·adet + Σ_{j∈C} κ̂_jÂ_j be the estimate in real arithmetic on the f32 values, and
M₀ = |fl(α·m·r + q·m)| + |fl(η·adet)|, eb_j = fl(κ̂_jÂ_j).

*The estimate's error.* Ŝ − E₀ = η·(ŝ − adet) + Σ_j (κ_jA*_j − κ̂_jÂ_j). By the hypotheses and Lemma 3.X.7,
|Ŝ − E₀| ≤ B₁ := η·edet + Σ_j [dκ_j·κ̂_j|Â_j| + κ̂_j(1 + dκ_j)(e_tab,j + e_w,j)(1 − 12u)].

*The estimate's evaluation.* The fused product-and-sum, the product η·adet, their sum, each eb_j and each of the at
most four sums into e err by at most u times their results, and every partial sum is at most M₀ + Σ|eb_j| in
magnitude. So |e − E₀| ≤ u·[6M₀ + 5Σ|eb_j|], and the last subtraction adds u·(|e| + hh):

    lb ≤ E₀ − hh·(1 − u) + u·[7M₀ + 6Σ|eb_j|].

It is therefore enough that

    hh·(1 − u) ≥ H̄ + B₁ + u·[7M₀ + 6Σ|eb_j|].                                             (∗)

*The half-width's evaluation.* Let h_det be the sum, in real arithmetic on the f32 values, of the half-width's terms
other than the random one. Every term is non-negative, so each of the at most ten fused additions that form it (two for the
prefix, one per uncoded block, two per coded block) loses at most u times the final value: the computed sum is at
least h_det·(1 − 10u). The last fused addition, the product with 1 + 16u and the factor (1 − u) of (∗) give

    hh·(1 − u) ≥ ĉ_ℓ·sdv·(1 + 13u) + h_det·(1 + 3u),

with sdv the computed root. In the random term, each block's product ȳ_jt̄_jΔ̄_j(1 + 16u) loses 3u, its square times the
rounded 1/d_j loses 3u more, the at most three rounded sums lose 3u, and the root u: sdv ≥ √(Σ ā_j²/d_j)·(1 + 9u), so
ĉ_ℓ·sdv·(1 + 13u) ≥ c′·sd̄·(1 + 37u).

*Term by term in (∗).* h_fix and each ȳ_jΔ̄_j: equal, with 3u to spare. η·(e_fl + edet) against η·fl(edet + e_fl):
2u to spare. 7u·M₀ against 16u·fl(M₀): 9u·M₀ to spare. For a coded block, dκ_jκ̂_j|Â_j| + 6u|eb_j| against
fl(dκ_j + 16u)·|eb_j|: 10u·|eb_j| to spare. The slot: κ̂_j(1 + dκ_j)(e_tab,j + e_w,j)(1 − 12u) against κ̂_j times the
computed slot, which is at least (e_tab,j + e_w,j)(1 + dκ_j)(1 − 3u): 12u to spare. The random term: 37u to spare. The
second-order terms are below 200u² in all.

*The upper end.* ub costs one rounding more, the product ψ·hh. Since hh(1 − 2u) ≥ H̄ + B₁ + u[…] and ψ ≥ 1,
ψ·hh(1 − 2u) ≥ ψ·H̄ + B₁ + u[…]. Each term has one unit less than at the lower end: at least 1u to spare, on
η·(e_fl + edet), and 2u on the fixed term and the uncoded blocks.

*Underflow.* An underflow moves a sum or a product by at most 2⁻¹⁴⁹. Through the square root it moves more: if a
block's squared term underflows, the variance is short by up to 2⁻¹⁴⁷ and its root by up to 7.5·10⁻²³, so the random
term can be short by about 10⁻²¹. All of it is far inside the spare on the fixed term, at least 2u·h_fix ≥ 4·10⁻¹³. ∎

The count has little room in one place. The chain of rounded operations between the terms and lb takes up to 13u, and
the final factor gives 16u: the terms with no margin of their own (the fixed term and the uncoded blocks) have 3u.
The other terms carry their own margins, which is why the slot needs Lemmas 3.X.5 and 3.X.6 in the form given.

**Lemma 3.X.9** (the compares). [proved, unrefereed] Let t↑ be fl32(t) if that is at least t and the next f32 above
it otherwise, and t′↑ the same for t′ = fl64(t − tol). For every f32 x: x ≥ t′↑ ⟺ x ≥ t′ and x < t↑ ⟺ x < t. A NaN
satisfies neither.

*Proof.* Rounding to nearest returns one of the two f32 neighbours of t, so t↑ is the least f32 that is at least t.
The compares are ordered. ∎

**Corollary 3.X.10** (decisions; Theorem R as built). [proved, unrefereed] Under the hypotheses of Theorem 3.X.8, a
row taken in at randomised level ℓ has Ŝ_ℓ − H̄_ℓ ≥ t′, and a row left out with ψ ≥ 1 has Ŝ_ℓ + H̄_ℓ < t. So for every
ω a row scoring below t′ that is taken in, or a row scoring at least t that is left out, lies outside the real
interval of Proposition 3.X.1 on its harmful side. With ψ < 1 an out is a statistical exclusion and nothing more.

The real interval of a (row, level) does depend on how the level was computed, through ŝ: the threshold sweep
(integer deterministic levels, combined tables) and the k-NN refiner (f32 deterministic levels, own tables) build
their deterministic tables on different f32 weights, so their Ŝ_ℓ differ by a quantity of the size of η·e_fl, and
"the real interval failed" is one event per path. Counted so, k-NN would pay up to 2·N·L events. What the two paths
share is the random part.

**Proposition 3.X.10′** (the events; the referee's, `referee-1.md` R1). [proved, unrefereed] For a row, a level and
a query let

    F⁺ = {X_ℓ > c′·sd̄_ℓ},      F⁻ = {X_ℓ < −c′·sd̄_ℓ},      sd̄_ℓ² = Σ_{j∈C_ℓ} (ȳ_j t̄_j Δ̄_j)²/d_j,

with X_ℓ as in Proposition 3.X.1. Under the hypotheses of Theorem 3.X.8 and Hypothesis D for the path's own ŝ, a row
with q·x ≥ t left out at level ℓ with ψ ≥ 1 lies in F⁺, and a row with q·x < t′ taken in lies in F⁻. F⁺ and F⁻ do
not depend on the path, and each has probability at most δ.

*Proof.* Out gives Ŝ_ℓ + H̄_ℓ < t ≤ q·x. By the identity in the proof of Proposition 3.X.1,
q·x − Ŝ_ℓ = D_fix + Σ_{j∉C_ℓ} ⟨Δ_j, w_j⟩ + X_ℓ with |D_fix| ≤ h_fix + η·e_fl and |⟨Δ_j, w_j⟩| ≤ ȳ_jΔ̄_j, so
X_ℓ > c′·sd̄_ℓ. In is the mirror image. X_ℓ depends on the row's rotated vectors and on Δ_j, and sd̄_ℓ on the stored
scalars and on Δ̄_j; α, Δ_j and Δ̄_j are computed the same way on both paths, and c′ comes from the stored constant.
None involves ŝ or a table. The probability is the last step of Proposition 3.X.1's proof. ∎

**Proposition 3.X.11** (the budget, as built). [proved, unrefereed], on Proposition 3.X.10′ and Theorems 3.7.1 and
3.8.6 (iii). In the model, under Hypothesis D on each path (with q·x the score the exact read returns, which is
Theorem 3.8.6 (iii)'s condition that the bounds bound the exact-read score), under the conditions of Lemma 3.X.2 (b)
or (b′) for every row, with ψ = 1 at every level, for a query, threshold and filter fixed independently of ω, with
δ = ε/(N·L) and N at least the row count:

(a) a threshold query returns R with Pr_ω[S(t) ⊆ R ⊆ S(t′)] ≥ 1 − N₀·L·δ ≥ 1 − ε, N₀ being the visible rows
that reach a randomised level;

(b) exact k-NN returns the k best visible entities with probability at least 1 − N·L·δ = 1 − ε.

*Proof.* (a) Which rows reach a randomised level does not depend on ω, and every decision before one holds for every
ω (chapter 1). By Proposition 3.X.10′ a row scoring at least t that is left out at level ℓ lies in that (row,
level)'s F⁺, a row scoring below t′ that is taken in lies in its F⁻, and a row in between has no harmful side. Each
event has probability at most δ, with the constant the build stores (at least c*, or the exact quantile for one
block). Sum over at most N₀·L events (Theorem 3.7.1). (b) The selection takes its first threshold from exact scores, keeps
the interval of every row the sweep takes in at a randomised level, drops and certifies by counts that exclude the
candidate, intersects a row's intervals across levels and stores exact scores unclamped. That is the rule of
Theorem 3.8.6 (iii), exact when every upper bound of the true k best and every lower bound of every other row holds.
By Theorem 3.X.8 an upper bound that fails puts its (row, level) in F⁺ and a lower bound that fails puts it in F⁻,
whether the sweep or the refiner computed it; the events are the same for both, so a level computed twice is counted
once: N·L one-sided events. ∎

The split of ε over levels is even, and the constant depends on the level only through its set of coded blocks.

*Status and sources.* The section is the track `theory/program/soundness-rand/` (`CLAIMS.md` C0–C12, with the scripts
and their outputs), read by an independent referee (`referee/referee-1.md`: "the main theorem stands", seven repairs,
made here; its own transcription found 0 violations of Theorem 3.X.8 in 2,048,000 interval ends). Lemma 3.X.2 (b′)
and Proposition 3.X.10′ are the referee's statements and proofs, read by nobody else. The tags are left as the track
wrote them; the referee's §5 says which may change. The design is
`research/design-studies/surge/integer-kernel.txt` §2 (Lemma R, Theorem R), refereed in
`research/design-studies/surge/referee.txt` §6 ("correct with repair"). Lemma R is not transcribed, because the
fixed-point multiplier it bounds was not built. Theorem R is Corollary 3.X.10, in the form the referee recommended
("the integer interval contains the ideal one for every rotation, so its failure event is inside the ideal one"), for
an f32 interval. Hypothesis D and Proposition 1.6.8 (ii) are chapter 1's and keep its tags. Lemmas 3.X.3 to 3.X.6 and
Theorem 3.X.8 count roundings to first order in u, as chapter 1's Lemma 1.6.2 does.

*As built* (the code at `91f0520`, 24 November 2026; `crates/` is identical at the later checkpoints of that day, up
to `52736f1`).

- *Where the level is.* `rand_half`, `crates/liminal/src/v2/q.rs` lines 1395–1497: the decode of ‖y_j‖ (1407–1423),
  the constant part and its half-width, once (1425–1439), an uncoded block (1446), a rise (1450–1483), the estimate
  and the two terms of a coded block (1487–1491), the half-width and the bounds (1494–1496). The level's constants
  are filled at lines 1797–1836: `dk` = dκ_j + 16u (1822), the slot `ekw` = (`ej` + `ewj`)·(1 + `dmxj`) (1824), `csgl`
  (1825), `edw` (1829). The compares are lines 2039–2040, with the thresholds of lines 1627–1630 and
  `next_up_if_below` (`crates/liminal/src/query.rs` line 27).
- *The hand-over* from the integer deterministic levels is q.rs lines 1659–1674. It runs from integers to f32.
- *The allowances.* `ewj`: `fill_rand`, q.rs line 699, from `rot2`'s sum (line 556) and `l1m`
  (`crates/liminal/src/v2/mod.rs` line 1923). `ej`: q.rs line 1702, the sum of the parts' `err`
  (`crates/liminal/src/v2/kern.rs` line 90 for own tables, line 1037 for combined ones). `dmxj`: q.rs lines 1767–1772,
  from `eta_steps` (mod.rs line 1082). `nd`: `cluster_q2w`, q.rs lines 780–784.
- *The encoder.* `encode_cluster`, mod.rs lines 1773–1878: ‖y_j‖ (1785–1810), the cosine, tan and κ (1829–1831), tan's
  code (1841–1856), κ's (1858–1873); the assertion that the decoded scales are not below the computed ones is line
  1855. The constants: mod.rs lines 2046–2064 and `level_constant`, `crates/liminal/src/v2/tail.rs` lines 205–230,
  which multiplies every constant but the sub-Gaussian one by 1 + 10⁻⁶ before the cast to f32.
- *Departures from the design* (`integer-kernel.txt` §2): no output step, multiplier, integer margin or int16 state;
  the estimate and half-width are recomputed from every coded block at each level, not updated incrementally; κ is
  decoded in f32 from one or two 16-entry tables times ȳ_j; the κ-rounding term is (dκ_j + 16u)·|κ̂_jÂ_j| in place of
  `mulhi(|P|, dmx + 2⁻¹²)`; the slot is (e_tab,j + e_w,j)·(1 + dκ_j) in place of ⌈K·(e_j + ew_j + σ_j/2)⌉; the design's
  constant slack per coded block is replaced by the 16u terms and the final factor; the dial is on the out side and the
  tolerance on the in side only; the tables are 16-bit with a step per part.
- *The referee's repairs to the design*, and their fate. The truncating `mulhi` chain does not exist; its counterpart
  is Lemma 3.X.7. The saturation of Din and Dout does not arise; a NaN bound decides nothing, and an overflow is the
  last item below. The restriction of the k-NN threshold to deterministic bounds does not apply, because the build
  pays N·L events and uses Theorem 3.8.6 (iii).
- *What the section does not cover, with sizes.*
  - A group whose calibration pool is empty keeps all-zero tan tables: it fails Lemma 3.X.2 (b′), and every tan is
    then stored by escape. "The fit ran" is a hypothesis of (b′), not a fact the build checks.
  - The model's exact y_j = R_j w_j also leaves out the f64 rounding of what enters it: e_c is a cancelling
    difference, w_j a rounded quotient, x_j and m_j rounded products with τ. Together about 3ū·Σ_c|Δ_V,c·z̃_c|, some
    10⁻¹⁵, inside the 3u·h_fix ≥ 7·10⁻¹³ to spare on the fixed term.
  - Lemma 3.X.2 (b)'s two conditions are not asserted by the build. Under the model, cos φ_j < 10⁻⁹ has probability
    below 10⁻⁷⁴ for a rise of at least 16 positions (the build's least) at every block size up to 4,096 [computed],
    and tan φ_j < τ₀ about 10^(3 − 0.59·n_j) [sketch].
  - If the rounded sums of the estimate overflow while the half-width stays finite, the lower bound is +∞ and the row
    is taken in. This needs κ̂_j|Â_j| above 10³⁷, hence cos φ_j below about 10⁻²⁷, inside the event above.
  - The rotation in floating point is outside the model. For a generator like `haar_rotation` the orthogonality defect
    is 2 to 3·10⁻¹⁵ and a product's error 2 to 3·10⁻¹⁶ of the vector's norm at n_j = 96 to 288 [computed], so the
    identity of Proposition 3.X.1 needs about 4·10⁻¹⁵·‖Δ_j‖‖y_j‖ more per block. No term is named for it; it is 10⁻⁵ of
    the random term's spare for a coded block and inside the 10⁻⁷ on ȳ_j for an uncoded one. §3.2's fourth condition
    speaks of slack "the width carries": as built that slack is these margins.
  - The sub-Gaussian constant is cast to f32 without a margin; Theorem 3.X.8 holds for it with c′ = ĉ_ℓ/(1 − u) and
    21u to spare on the random term.
  - With a tolerance, a row taken in is certified to fl64(t − tol), within ū·|t − tol| of t − tol.

*Measured* [model]. Every figure in this block is from an emulation, not from the binary: Python transcriptions of
the code's arithmetic (numpy float32 with a correctly rounded fused multiply–add, exact integers and rationals; the
referee's, exact integers rounded once per operation) on synthetic inputs. Scripts and outputs are in
`theory/program/soundness-rand/` and its `referee/`. No input broke the code's arithmetic; every weakened variant
that should break did, except two whose terms have room.

- *The referee's transcription* (`referee/ref_interval.py`): rows encoded by its own encoder, the theorem's c′,
  ψ ∈ {1, 1.5, 4}, the comparison in rationals. 0 violations in 2,048,000 ends, least slack 12.0u·hh; 1,005, 3,547 and
  212 of 192,000 with the final factor, the 16u term of the constant part and e_w,j removed.

- *Theorem 3.X.8* (`t1_interval.py`): 4,608,000 interval ends, with own and combined tables, weights generic, within
  10⁻⁷ to 10⁻¹ of α times the centre's, at f32 midpoints, and built for half-step table entries; codes random and
  adversarial; κ and the deterministic sum at their worse ends. 0 violations; least slack 13.4u·hh. With the final
  factor removed: 29 violations in 460,800. With the 16u term of the constant part removed: 10,577. With e_w,j = 0:
  876. With the slot's factor (1 + dκ_j) removed: 25. With 1u for 4u in e_w,j, and with dκ_j for dκ_j + 16u: 0 each
  (4u has room by Lemma 3.X.6, and dκ_j is at least 10⁻⁶ = 16.8u already).
- *The slot's factor against ‖x_j‖/‖Δ_j‖* (`t2_ekw.py`: one block at depth 1, tables with an entry 2·10⁻⁴ short of
  half a step in every unit, |y| = 0.1, tan φ = 0.75, c = 7.9, ‖x_j‖/‖Δ_j‖ from 1 to 10⁵, η_κ = 0.14%, 1.5%, 2.9%). The
  code as built: 0 violations in 14,400 ends. Without the factor: 32 in 7,200 when the estimate's constant part is 0,
  all with combined tables, 256 positions, η_κ = 2.9% and ‖x_j‖/‖Δ_j‖ = 10² or 10³, by at most 0.22% of the
  half-width; none when the constant part is 0.3, where the unused part of its 16u allowance is larger.
- *Lemma 3.X.4* (`t3_prefix.py`): 0 violations in 307,200 rows over own and combined tables, f32 and integer levels;
  the error reached 0.86 of edet.
- *Lemma 3.X.3* (`t4_nd.py`): 0 violations in 24,000 blocks; when x_j is within 10⁻⁹ of α·m_j the bound is up to
  2.5·10⁶ times ‖Δ_j‖, a cost in width.
- *Lemma 3.X.2* (`t5_scalars.py`): for uniform directions, 0 of 21,925 rises with a stored scale below the true one.
  For rows built to violate condition (b): the escape's value of tan was below the true one in 9 of 3,000 rows placed
  within 10⁻⁷ to 10⁻² of a point of the code, and in 3,000 of 3,000 rows whose sub-bit rise codes coordinates carrying
  less than 10⁻¹⁸ of ‖y_j‖². The referee's construction (`referee/ref_scalars.py`, 3,000 rows, two seeds) finds more:
  168 and 151 failures with an all-zero table, 782 and 779 with the tightest table a fit could hold, 14 and 17 rows
  whose computed tan is exactly 0 against a true 2·10⁻⁸ (a shortfall of 100%), and failures up to a true tan of
  6.2·10⁻⁵ at 96 positions (0.24·τ₀), none at or above τ₀; with a table whose first value is τ₀, 0 failures in 6,000
  rows.
- *Lemma 3.X.6* (`t8_misc.py`): the weights' rounding reached 0.81 of the 4 units allowed with own tables and 0.57
  with combined ones, on 4,000 blocks whose casts err by almost u.
- *Lemma 3.X.9* (`t7_compare.py`): 36·10⁶ compares at 2·10⁶ thresholds, 0 mismatches.
- *Proposition 3.X.1 on the built encoder* [model; by simulation] (`t6_law.py`): the error is orthogonal to y_j to
  10⁻¹⁴ and its norm is ‖y_j‖ tan φ_j to 10⁻¹³; 594 one-sided tail frequencies at 1 to 4 sd (9·10⁶ rows; blocks of 16,
  of 32 with a sub-bit first rise, and of 96 positions; overall, by the scale chosen and by tercile of tan φ) lie
  within 3.39 standard errors of the law, where the largest of 594 standard normals is about 3.57.

---

## Part B. Replacements elsewhere

**B1. The chapter's opening, "Two parts".** Replace "Part I, the guarantee as built (§3.1–3.10)" and its last sentence
by:

> **Part I, the guarantee as built (§3.1–3.10 and §3.X).** … It ends with what the constants save, which ones the
> index uses, and the proof that the f32 arithmetic of the levels loses nothing (§3.X).

and add to the map of results:

> | §3.X | Does the arithmetic of the levels keep the guarantee? | Proposition 3.X.1; Lemmas 3.X.2–3.X.7 (with 3.X.4′, 3.X.5′), 3.X.9; Theorem 3.X.8; Corollary 3.X.10; Propositions 3.X.10′, 3.X.11 |

**B2. §3.1, after the displayed half-width.** Replace "The deterministic terms cover the prefix's error, table and κ
rounding, floating-point evaluation and, for a block not yet coded, ‖y_j‖·‖Δ_j‖ by Cauchy–Schwarz (chapter 1, §1.4
describes the codes and these terms)." by:

> The deterministic terms cover the prefix's error, table and κ rounding, the rounding of the rotated weights,
> floating-point evaluation and, for a block not yet coded, ‖y_j‖·‖Δ_j‖ by Cauchy–Schwarz. §3.X writes them out and
> proves that they cover what they name; chapter 1, §1.4 describes the codes.

**B3. §3.3, the paragraph "The kernel carries such allowances in a slot".** Replace its last sentence ("The slot form
is valid only when its term carries repair 1's factor (1 + dk_j).") by:

> The slot form is valid only when its term carries repair 1's factor (1 + dk_j). At HEAD the slot carries it
> (Lemma 3.X.7).

**B4. §3.3, As built, repair 1.** Keep the referee's text and add after it, dated:

> *24 November 2026.* The code at HEAD has the factor: the slot is (`ej` + `ewj`)·(1 + `dmxj`) (q.rs line 1824), and
> Lemma 3.X.7 proves it sufficient for what the slot holds, the tables' and the weights' allowances. The build has no
> rounded copy of the rotation, so the term √n_j·ρ_R,j·‖Δ_j‖ this repair speaks of is absent (ρ_R = 0). The shortfall
> the factor removes was at most dk_j·κ̂_j·min(e_tab,j + e_w,j, |A*_j|) [proved, unrefereed]; in the track's simulation
> its removal breaks the interval only for a coarse κ grid, a large block, ‖x_j‖/‖Δ_j‖ of 10² to 10³ and an estimate
> whose constant part is near 0, by at most 0.22% of the half-width (§3.X, Measured).

**B5. §3.10, the parenthesis** "(as design/system.md describes it; checked against the code at HEAD on 24 November 2026
only for `CSG`, in `crates/liminal/src/fit.rs`)". Replace by:

> (as design/system.md describes it; the first two items and the selection rule were checked against the code at HEAD
> on 24 November 2026, mod.rs lines 2046–2064, tail.rs lines 205–230 and q.rs lines 4233–4324, in §3.X; `CSG` in
> `crates/liminal/src/fit.rs`)

and add to the first item: "The constant is multiplied by 1 + 10⁻⁶ before it is stored in f32, except the
sub-Gaussian one (§3.X, As built)."

**B6. Open, the item "The existing `ewj` term when ‖x_j‖ ≫ ‖Δ_j‖".** Replace by:

> - **The conditions of Lemma 3.X.2 (b)** [proved, unrefereed, with breaking inputs]. The stored tan φ_j can be below
>   the true one when cos φ_j < 10⁻⁹ (the encoder's clamp) or when tan φ_j is below τ₀, about 10⁻³ (cancellation in
>   1 − cos²φ in f64); there the shortfall can be total, and failures were built up to 0.24·τ₀. The build asserts
>   neither condition. The clamp has probability below 10⁻⁷⁴ under the model [computed]; the other has only a sketch.
>   Repairs without a probability: assert at build that every tan-table value is at least τ₀(n_j) (Lemma 3.X.2 (b′);
>   it also catches a group whose fit did not run), and treat a block as uncoded when the cosine is below the clamp.
> - **The f32 deterministic levels in front of a randomised level** (Lemma 3.X.4) [sketch: gap named]. The count of
>   the accumulation's roundings closes for combined tables only if every deterministic field's table can take
>   either sign, which the build does not assert.
> - **The rotation in floating point.** No term of the half-width is named for the stored matrices' orthogonality
>   defect; it is about 10⁻⁵ of the random term's spare (§3.X, As built). §3.2's fourth condition should say so.

The `ewj` item itself is settled: the term is the randomised levels' allowance for the rounding of the rotated
weights (Lemma 3.X.6), it is in chapter 3 and not among chapter 1's deterministic terms, and with the slot's factor it
is covered for every ratio ‖x_j‖/‖Δ_j‖ (Lemma 3.X.7).

**B7. Editor's query 21.** Add:

> *Settled, 24 November 2026* (`program/soundness-rand/CLAIMS.md` C7, C8). The factor is repair 1's. `ewj` is
> 4u·(l₁(R_j x_j) + 1.001·|α|·l₁(R_j m_j)), in terms of x_j and the centre as repair 3 requires; its worst-case need is
> 0.76 of it with own tables and 0.26 with combined ones. Repair 1's shortfall no longer exists; before the factor it
> was at most dk_j·κ̂_j·min(e_tab,j + e_w,j, |A*_j|).

**B8. Symbols.** Add: u (2⁻²⁴); x_j, m_j, w_j (the query's, the centre's and the row's block in weighted positions);
A*_j (the ideal table sum ⟨R_jΔ_j, ō_j⟩); Â_j (its f32 accumulator, `aj`); ȳ_j, t̄_j, κ̂_j (the decoded scalars); Δ̄_j
(`nd`); e_tab,j, e_w,j (`ej`, `ewj`); η_κ,j and dκ_j (`eta_steps`, `dmxj`; §3.3's dk_j is dκ_j, and the code's `dk` is
dκ_j + 16u); ĉ_ℓ (`csgl`); Ŝ_ℓ, H̄_ℓ (the real interval's centre and half-width); t′ (fl64(t − tol)); F⁺, F⁻ (the
events of Proposition 3.X.10′); D_fix (the prefix's remainder in Proposition 3.X.1; chapter 1's D_ℓ is a level's
weights); h_det (the deterministic part of the computed half-width; T remains the tail T(a; x)); e_j (a block's error
in rotated coordinates, κ_jō_j − y_j; chapter 1's e_ℓ is a deterministic level's coding error). A*_j and Â_j are to be
declared beside chapter 0's A_j = ‖y_j‖·tan φ_j, which they are not.

**B9. For chapter 1's editors** (not this chapter). §1.4, "The randomised levels keep a deterministic part": add
"Chapter 3, §3.X proves these terms sufficient." §1.6, "The randomised levels' integer form belongs to chapter 3" and
the matching line of its Status and sources: replace by "The randomised levels are not decided in integers: the build
converts the accumulators to an f32 sum at the first of them (Lemma 3.X.4) and evaluates them in f32. Chapter 3, §3.X
proves that evaluation sound; the design's Lemma R is not built." §1.4's sentence "Rounding these up is safe by
chapter 3's Theorem 3.8.1" may add "(for the plain rule it is an inclusion of events, Proposition 3.X.1)".

**B10. For chapter 7's editors.** §7.1, "The randomised levels' integer form": settled as above (no integer form;
§3.X states and proves the f32 form; unrefereed). §7.1, "The `ewj` term when ‖x_j‖ ≫ ‖Δ_j‖" and comparison queries 4
and 9: settled (Lemma 3.X.6, Lemma 3.X.7; the term belongs to chapter 3). New entries: the three Open items of B6,
and "§3.X awaits a referee".
