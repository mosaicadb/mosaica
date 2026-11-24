# Soundness of the randomised levels as built: claims

Track `soundness-rand`, 24 November 2026. Code read at HEAD `91f0520` (branch `claude/compassionate-hypatia-fgvsry`):
`crates/liminal/src/v2/q.rs`, `kern.rs`, `mod.rs`, `tail.rs`, and `crates/liminal/src/query.rs`. Line numbers are
that commit's (the code under `crates/` is unchanged at the day's later checkpoint `7fd1f08`). Every proof here is the track's own and has been read by nobody else: the tag is **[proved,
unrefereed]** unless a claim says otherwise. The scripts emulate the code's arithmetic in Python (numpy float32, a
correctly rounded fused multiply–add, exact integers and rationals); they do not run the binary, so their counts are
[model].

**The model.** As instructed, the rotations are taken as Haar given ω: each stored matrix R_j is an exactly orthogonal
matrix with the Haar law, the blocks' rotations are independent, and they are independent of the corpus, the centres,
the grouping and the query. The item's rotated block y_j = R_j·w_j is exact. What floating point does to this is listed
under C12, outside the model.

## Referee's report 1 (24 November 2026), and what was done with it

`referee/referee-1.md`, by an independent referee with its own exact-arithmetic transcription of the code (0
violations of Theorem C9 in 2,048,000 interval ends). Its verdicts are recorded here; **no tag below has been
changed on their account** (tags change when the text enters the chapter).

| Claim | The referee's verdict | Repair asked, and where it is made |
|---|---|---|
| C0 | correct | |
| C1 | correct, with a repair | R5: the degenerate blocks (C1, "Degenerate blocks") |
| C2 (a), (b), (d) | correct | R4: one sentence of (b)'s proof; R5: (d)'s proviso discharged |
| C2 (c) | correct, understated | R3: the size and range of the shortfall; the referee's table condition (C2 (b′)) |
| C3 | correct (first order) | |
| C4 | correct | |
| C5 (a) | correct, given Lemma 1.6.1's equation (1) | |
| C5 (b) | a sketch, as tagged | |
| C6 | correct for own tables; conditional on Proposition 1.6.8 (ii) for combined ones | |
| C7 | correct | |
| C8 | correct | (the built bound on η_κ now stated) |
| C9 | correct, with two small repairs | R2: the upper end's spare, the underflow figure |
| C10 | correct | |
| C10′ | the two implications correct; the last sentence false | R1: restated on the events F⁺, F⁻ (the referee's statement and proof) |
| C11 | correct with R1 and two hypotheses | R1, R6 |
| C12 | correct as a list; three additions | R7 |

The referee's own statements adopted here (R1's proposition on F⁺ and F⁻, R3's table condition) are the referee's,
[proved, unrefereed] until someone else has read them.

## Outcome in one paragraph

**The randomised levels are not decided in integers.** At HEAD only the deterministic levels are (chapter 1, §1.6). At
the first randomised level the integer accumulators are converted once to an f32 sum, and every randomised level is
then evaluated in f32 by `rand_half` (q.rs:1395–1497) and decided by two f32 compares (q.rs:2039–2040). The design's
Lemma R bounds a 16-bit fixed-point multiplier that the build does not have, so it has no object and is not
transcribed. Theorem R survives in the referee's one-line form: for every ω the computed interval contains a
real-valued interval, so a wrong decision implies that the real interval failed; the event to count is the failure
of the interval's random part, which does not depend on the code path (C10′, as repaired after the referee's R1). The claims below state that real
interval (C1), prove the containment with every rounding counted (C5–C9, **Theorem C9**), turn it into decisions (C10)
and into the guarantee the index spends its δ on (C11). Three steps hold only under named conditions that the code
does not assert, each with a breaking input or a bound (C2, C12).

## Symbols

Chapter 0's and chapter 1's symbols are kept: q·m, α, m·r, η (the item scale) and h_fix are the f32 values `qm`,
`alr`, `mr`, `s` and `fixed`, read as reals; e_fl is `ewdet`; ŝ is the sum, in real arithmetic, of the ideal table
entries the row looks up at the deterministic levels (chapter 1, §1.6: the ideal tables are those of the f32 weights).
New here:

| Symbol | Meaning | Code |
|---|---|---|
| u | 2⁻²⁴, the f32 rounding unit (chapter 1's ū is 2⁻⁵³) | `U` q.rs:12 |
| Δ_V | qv − α·mv, the offset in the group's coordinates, from the f64 vectors the code holds | `gq.qv`, `Cl2::mv32` before its cast |
| p, c(p), τ_c | a position, its coordinate `ridx[p]`, and the profile weight `dt` of coordinate c | `gp.ridx`, `gp.dt` |
| e_c | z̃_c − η·sig_c·val_c, the error the 32-byte prefix leaves in coordinate c | mod.rs:1751 |
| w_j, y_j | the row's block: w_j[p] = e_c/τ_c for p in block j; y_j = R_j w_j | mod.rs:1752, 1756–1762 |
| x_j, m_j, Δ_j | the query's, the centre's and the offset's weights on block j: x_j[p] = qv_c·τ_c, m_j[p] = mv_c·τ_c, Δ_j = x_j − α·m_j | `qvt_pos` q.rs:499–502; `mvt_pos` mod.rs:1901 |
| C_ℓ | the blocks coded at randomised level ℓ | `rl.coded` q.rs:1811 |
| ō_j | block j's decoded code at its latest rise: each entry a sum of ±2^−(b+1) over the bits read, so \|ō_j[p]\| < 1 | `RAND_TABLES` mod.rs:372–385 |
| κ_j, φ_j, A_j | ‖y_j‖²/⟨ō_j, y_j⟩; the angle between ō_j and y_j; ‖y_j‖·tan φ_j | mod.rs:1829–1831 |
| A*_j | ⟨R_jΔ_j, ō_j⟩, the ideal table sum of block j | |
| Â_j | the f32 accumulator of block j's table sums | `sv.aj` q.rs:1451 |
| ȳ_j, t̄_j, κ̂_j | the decoded ‖y_j‖, tan φ_j and κ_j (f32) | q.rs:1413, 1468, 1467 |
| Δ̄_j | the f32 upper bound on ‖Δ_j‖ | `cq.nd` q.rs:783 |
| η_κ,j, dκ_j | the κ grid's relative bound `eta_steps(kstep)`, and η_κ,j/(1 − η_κ,j) + 10⁻⁶ in f32 | mod.rs:1082; `dmxj` q.rs:1770 |
| e_tab,j, e_w,j | the allowances for block j's tables and for its weights' rounding | `ej` q.rs:1702; `ewj` q.rs:699 |
| ĉ_ℓ, c_ℓ | the level's constant in f32, and the constant the fit certified | `csgl` mod.rs:2062; tail.rs:205 |
| ψ | the dial at the level (1 unless the caller sets it) | `pr.dial[l]` q.rs:1826 |

## C0. What the build does, and where it departs from the design [by reading the code]

**The level as built.** For a survivor at randomised level ℓ, `rand_half` computes in f32 (q.rs lines in brackets):

    c0   = fl(fl(α·mr + qm) + fl(η·adet))                                   [1427–1429]  once, at the first such level
    h0   = fl(16u·fl(|fl(α·mr + qm)| + |fl(η·adet)|) + fl(η·edw + h_fix))   [1430–1431]  edw = fl(edet + e_fl) [1829]
    e    = c0 + Σ_{j∈C_ℓ} eb_j,   eb_j = fl(κ̂_j·Â_j)                        [1487–1488]  left to right, each sum rounded
    hpar = h0 + Σ_{j∉C_ℓ} ȳ_j·Δ̄_j + Σ_{j∈C_ℓ} (dk_j·|eb_j| + κ̂_j·ekw_j)     [1446, 1490–1491]  one fused operation per term
    var  = Σ_{j∈C_ℓ} fl(fl(ab_j²)·fl(1/d_j)),  ab_j = fl(fl(fl(ȳ_j·t̄_j)·(1 + 2⁻²⁰))·Δ̄_j)   [1477–1478, 1492]
    hh   = fl(fl(ĉ_ℓ·fl(√var) + hpar)·(1 + 2⁻²⁰))                          [1494–1495]
    lb   = fl(e − hh),   ub = fl(e + fl(hh·ψ))                              [1496]

with dk_j = fl(dκ_j + 16u) (line 1822) and the slot ekw_j = fl(fl(e_tab,j + e_w,j)·fl(1 + dκ_j)) (line 1824). The
code's `1.0 + 1e-6` is evaluated in f32 and equals 1 + 2⁻²⁰ = 1 + 16u exactly (`flib.py`). The row is taken in when
lb ≥ tin and left out when ub < tout (lines 2039–2040, C10).

**Departures from `integer-kernel.txt` §2** (the design), each followed in what comes after:

1. *No integer form.* There is no output step σ_r, no multiplier K_ij = round(2¹⁵·m_ij), no `mulhrs` product P_ij, no
   integer margin W_i and no int16 state Din, Dout. Lemma R (|P − m·Θ′| ≤ 1.5) has nothing to bound. The estimate is
   the f32 product κ̂_j·Â_j.
2. *The hand-over runs from integers to f32*, once, at the first randomised level (q.rs:1659–1674): the accumulators
   (Hs, Ls) become adet = fl32(B + σ·(256·Hs + Ls)), with an allowance edet (C5). The k-NN
   refiner (`Mode2::Interval`, q.rs:1615) never uses the integer levels; its deterministic sums are f32 from the
   start. The k-NN sweep is a threshold run and does use them, for out decisions only.
3. *Nothing is incremental.* The design kept M_i and V_i and updated them for the blocks a level touches. The build
   recomputes e, hpar and var from every coded block at every level, from stored κ̂_j, Â_j and the block's variance
   term.
4. *κ is decoded in f32*: a 16-entry permute for a 4-bit code, the product of two for an 8-bit one, times ȳ_j
   (q.rs:1458–1467). The encoder forms the same f32 products (mod.rs:1864, 939, 954), so the two agree bit for bit.
5. *The κ-rounding term* is dk_j·|κ̂_jÂ_j| with dk_j = dκ_j + 16u, in place of `mulhi(|P|, dmx + 2⁻¹²)`.
6. *The slot* is (e_tab,j + e_w,j)·(1 + dκ_j) per unit of the decoded κ, in place of ⌈K·(e_j + ew_j + σ_j/2)⌉.
7. *No constant slack* "2 per coded block + const_ℓ". Its place is taken by the 16u terms in h0 and dk and by the
   final factor 1 + 16u.
8. *The dial is on the out side only, and the tolerance on the in side only*, as at the deterministic levels.
9. *Tables* are 16-bit with one step per part, built in f32 (own tables) or combined in f32 from the group's and the
   centre's (the default); the design's step was σ_r/kmax_j.
10. *The square root* is taken per row in f32.

**The surge referee's repairs to Lemma R and Theorem R** (`referee.txt` §6), and what became of each:

- *"K is built by a truncating `mulhi` chain; derive the slack from the actual bound; `mulhi` in W rounds down."* No
  such chain exists. Its counterpart is the κ grid's relative bound, which C8 proves.
- *"The clean proof is one line: the integer interval contains the ideal one for every rotation."* That is the form of
  Theorem C9 and Corollary C10.
- *"Din and Dout must saturate into the mask."* There is no integer state. An f32 bound that is NaN decides nothing,
  because both compares are ordered; an overflow is C12, item 4.
- *"τ from the k-th largest lower bound must be restricted to deterministic bounds if c comes from Theorem A."* The
  build does not take its constant from Theorem 3.6.1. It pays N·L one-sided events and uses lower bounds as
  Theorem 3.8.6 (iii) allows (C11).

## C1. The real interval, in the model

**Hypothesis D** (chapter 1's part). |q·x − (q·m + α·m·r + η·ŝ + Σ_c Δ_V,c·e_c)| ≤ h_fix + η·e_fl. This is the
certificate of chapter 1, 1.2.3, with its bound on the unread part replaced by the unread part itself; 1.2.3 is
[sketch: gap named] (its floating-point allowances have no written proof), and this track takes it as given. Since
z̃_c = η·sig_c·val_c + e_c in every coordinate, the unread part is exactly Σ_c Δ_V,c·e_c.

**Claim C1** (the real interval). [proved, unrefereed] In the model and under Hypothesis D, fix a row, a query fixed
independently of ω and a randomised level ℓ. Let

    Ŝ_ℓ = q·m + α·m·r + η·ŝ + Σ_{j∈C_ℓ} κ_j·A*_j,
    H̄_ℓ = h_fix + η·e_fl + Σ_{j∉C_ℓ} b̄_j + c_ℓ·sd̄,      sd̄² = Σ_{j∈C_ℓ} ā_j²/d_j,

where b̄_j ≥ ‖y_j‖‖Δ_j‖ and ā_j ≥ ‖y_j‖·tan φ_j·‖Δ_j‖ are any functions of the row's rotated vectors and the query, and
c_ℓ satisfies T(a; c_ℓ·√(Σ_j a_j²/d_j)) ≤ δ for every a ≥ 0 over the dimensions d_j, j ∈ C_ℓ. Then

    q·x − Ŝ_ℓ = D + Σ_{j∉C_ℓ} ⟨Δ_j, w_j⟩ + X_ℓ,     X_ℓ = −Σ_{j∈C_ℓ} ⟨R_jΔ_j, e_j⟩,   e_j = κ_jō_j − y_j,

with |D| ≤ h_fix + η·e_fl, and Pr_ω[X_ℓ > c_ℓ·sd̄] ≤ δ, Pr_ω[X_ℓ < −c_ℓ·sd̄] ≤ δ. Hence Pr[q·x > Ŝ_ℓ + H̄_ℓ] ≤ δ and
Pr[q·x < Ŝ_ℓ − H̄_ℓ] ≤ δ.

*Proof.* The positions are a permutation of the coordinates, so Σ_c Δ_V,c·e_c = Σ_p (Δ_V,c τ_c)(e_c/τ_c) =
Σ_j ⟨Δ_j, w_j⟩ = Σ_j ⟨R_jΔ_j, y_j⟩, the last because R_j is orthogonal. For j ∈ C_ℓ, y_j = κ_jō_j − e_j, so
⟨R_jΔ_j, y_j⟩ = κ_jA*_j − ⟨R_jΔ_j, e_j⟩. This gives the identity with D as in Hypothesis D. For j ∉ C_ℓ,
|⟨Δ_j, w_j⟩| ≤ ‖Δ_j‖‖w_j‖ = ‖Δ_j‖‖y_j‖ ≤ b̄_j. The code ō_j is a function of y_j alone: the scale is chosen among six
from y_j's own root mean square, the depths are the plan's, and κ_j and tan φ_j are computed from (ō_j, y_j)
(mod.rs:409–445, 1829–1831). Lemma 3.2.1 then gives, conditionally on the rotated vectors, ⟨R_jΔ_j, e_j⟩ =
a_j·U_j with a_j = A_j·‖P_{w_j⊥}Δ_j‖ ≤ ‖y_j‖ tan φ_j ‖Δ_j‖ ≤ ā_j and the U_j independent coordinates of uniform unit
vectors of ℝ^(d_j). So, given the rotated vectors, Pr[X_ℓ > c_ℓ·sd(a)] = T(a; c_ℓ·sd(a)) ≤ δ with
sd(a)² = Σ a_j²/d_j, by the hypothesis on c_ℓ and the symmetry of the U_j. Since sd̄ ≥ sd(a) pointwise,
{X_ℓ > c_ℓ·sd̄} ⊆ {X_ℓ > c_ℓ·sd(a)}; integrate over the rotated vectors. The lower side is the same. ∎

*Degenerate blocks* (repair R5; the cases are the referee's reading of mod.rs:1829–1831 and 1859–1873, which the
track checked against the code). κ_j and φ_j are undefined when y_j = 0 or ⟨ō_j, y_j⟩ = 0. The conventions and
outcomes:

- y_j = 0. The encoder stores κ = 0 by escape. Set κ_j = 0 and e_j = 0: the block's term of the estimate is 0, so is
  the truth, X_ℓ has no term from the block, and C1 holds with any ā_j ≥ 0. (The grid search computes `base − 1` from
  a saturated i64::MIN, which overflows in a debug build: an implementation matter, for the owner.)
- ⟨ō_j, y_j⟩ = 0 with y_j ≠ 0. The stored κ = ‖y_j‖²/10⁻³⁰⁰ is +∞ as an f32 unless ‖y_j‖ < 1.8·10⁻¹³¹; the bounds are
  then NaN or infinite on the side that decides nothing. This is inside the clamp event of C2 (cos φ_j = 0), which C1
  and what follows exclude by condition.
- κ_j above f32's range: the same outcome. κ_j below f32's normal range (under about 10⁻³⁸): the escape's relative
  error exceeds u, and C2 (d) does not hold as a relative bound; the absolute error is at most 2⁻¹⁵⁰·|Â_j|, inside the
  underflow allowance of C9.

So C2 (d), C8 and C9's hypothesis (K) are stated for 0 < κ_j within f32's normal range, the first case is covered by
the convention, and the other two decide nothing or sit inside C9's underflow allowance.

*Remarks.* (i) For the plain rule the rounding up of the scales needs no monotonicity theorem: it is an inclusion of
events, because c_ℓ is valid for the true a whatever it is. Theorem 3.8.1 is used inside the certificate that
produces c_ℓ, not here. (ii) Scalars calibrated on other rotated rows are covered for the same reason: the argument
uses ā_j ≥ a_j pointwise and the law of each row given its own rotated vectors. (iii) The hypothesis on c_ℓ is
Theorem 3.8.3's c* for several blocks (certificate, R4 or Chernoff) and the exact quantile for one block; C4 says
what the build stores.

*Code.* The estimate and the terms: C0. *Falsification.* `t6_law.py` (identities and the law on the built encoder):
e_j·y_j/(‖e_j‖‖y_j‖) at most 6.5·10⁻¹⁵ and |‖e_j‖/(‖y_j‖tan φ_j) − 1| at most 2.4·10⁻¹³ over 9·10⁶ rows; 594 one-sided
tail frequencies at 1 to 4 sd (overall, by the scale chosen, by tercile of tan φ; blocks of 16, 32 with a sub-bit first
rise, and 96 positions; 4·10⁶, 4·10⁶ and 10⁶ samples) against the exact law, largest deviation 3.39 standard errors
where the largest of 594 standard normals is about 3.57 (`t6_law.out`) [model; by simulation].

## C2. The stored scalars against the true ones

**Claim C2.** [proved, unrefereed], with conditions (b) and (c) for tan φ. For every row, block and rise, in the model:

(a) ȳ_j ≥ ‖y_j‖·(1 + 10⁻⁷)·(1 − (n_j/2 + 2)·2⁻⁵³) ≥ ‖y_j‖.

(b) t̄_j ≥ tan φ_j provided cos φ_j ≥ 10⁻⁹ and tan φ_j ≥ τ₀(n_j) = √(10⁷·(2n_j + 8)·2⁻⁵³): 0.00047, 0.00054, 0.00076,
0.00081 at n_j = 96, 128, 256, 288, and 0.0030 at 4,096 (`t8_misc.out` (b)).

(b′) (the referee's condition, repair R3; [proved, unrefereed], the referee's) If cos φ_j ≥ 10⁻⁹ and every value of
the block's tan table at that rise is at least τ₀(n_j), then t̄_j ≥ tan φ_j, whatever tan φ_j is.

(c) Without the conditions of (b) or (b′) the statement is **false**, and the failure can be total: below τ₀ the
computed tan can be anything down to exactly 0 while the true one is not, and the stored value is then the table's
first value at or above it (or the escape's). In absolute terms the stored tan is short by at most
√(2ε·(1 + tan²φ_j)), ε = (2n_j + 8)·2⁻⁵³: 2 to 4·10⁻⁷ for blocks of 96 to 288 positions. No term of the half-width
covers that. See the breaking inputs below.

(d) κ_j·(1 − η_κ,j) ≤ κ̂_j ≤ κ_j·(1 + η_κ,j) whenever κ_j is a finite positive f32-representable magnitude, and the
decoded values ȳ_j, κ̂_j, t̄_j the query forms are bit for bit the encoder's.

*Proof.* (a) The encoder computes yn = fl(√Σ y_p²) in f64, whose relative error is at most (n_j/2 + 2)·2⁻⁵³, and
picks the first grid value with fl32(pr·ytab[code]) ≥ yn·(1 + 10⁻⁷), or an escape v ≥ yn·(1 + 10⁻⁷) (mod.rs:1786,
1794–1809). The query decodes the same f32 product: pr = fl32(ypredw·s) and ytab[c] = fl32(yhl[1][c>>4]·yhl[0][c&15])
on both sides (mod.rs:939, 1785, 1800; q.rs:1411–1413), and an escape is read back as stored (q.rs:1400).
(b) The encoder computes cosf = dot/(√cn·yn) clamped to [10⁻⁹, 1], tanf = √(1 − cosf²)/cosf, and stores the first
table value, or an escape, at least tanf·(1 + 10⁻⁷) (mod.rs:1829–1830, 1841–1848). dot = Σ ō_p y_p and
cn = Σ ō_p² are sums of non-negative terms (ō_p has the sign of y_p, because a cell's centre lies on the side of 0
that the cell does), as is yn², so each has relative error at most (n_j + 1)·2⁻⁵³, and cosf has relative error at most
ε = (2n_j + 8)·2⁻⁵³ to first order. With cos φ ≥ 10⁻⁹ the lower clamp does not act. A computed cosine of 1 or more
gives a computed tan of 0, clamp or no clamp; the inequality that follows holds there too, because then
tan²φ ≤ 2ε·(1 + tan²φ). So tanf² ≥ tan²φ − 2ε·(1 + tan²φ) to first order in every case, and
tanf·(1 + 10⁻⁷) ≥ tan φ as soon as 2·10⁻⁷·tan²φ ≥ 2ε·(1 + tan²φ)·(1 + 2·10⁻⁷), which tan φ ≥ τ₀ secures. The query
reads the table value or the escape back unchanged (q.rs:1468, 1475).
(d) The encoder accepts a grid code only if |v/κ − 1| ≤ 0.999·η_κ for v = fl32(ȳ·ktab[code]) and its f64 κ, whose
relative error is below 10⁻¹³; otherwise it stores fl32(κ), within u ≤ η_κ of κ (mod.rs:1858–1873). The query forms
fl32(ȳ·ktab[code]) with the same f32 factors (q.rs:1462–1467). The proviso on κ_j is discharged under C1,
"Degenerate blocks".
(b′) (the referee's proof.) If tan φ_j ≥ τ₀ this is (b). Otherwise the stored value is a table value, or an escape,
which is taken only above every table value (mod.rs:1842–1851); either is at least τ₀ > tan φ_j. ∎

*On (b′).* The build can assert it, and it replaces the probability sketch (ii) below. The fitted tables satisfy it
with room at the index's sizes when the fit ran (the referee: uniform directions at depth 6 have tan φ ≥ 28·τ₀; §3.3
gives a root-mean-square tan of 0.0076 at depth 8 against τ₀ ≤ 0.0008). A group whose calibration pool is empty keeps
an all-zero table (mod.rs:888, 2092–2094) and fails it; then every tan is stored by escape and (c) applies.

*Why the conditions are harmless in the model, and what they cost outside it.* (i) cos φ_j < 10⁻⁹ needs
‖y_coded‖/‖y_j‖ < 2.6·10⁻⁷·√k′ for a rise that codes k′ positions, because |ō_p| ≥ 2⁻⁸ on a coded position. The
build codes at least 16 positions (`QUANTUM`, mod.rs:229), and under the model the probability is below 10⁻⁷⁴ for
every block size up to 4,096 (`t8_misc.out` (a)) [computed]. (ii) tan φ_j < τ₀ needs y_j within angle τ₀ of one of at
most 6·2^(8n_j) code directions; a union over them with the measure of a cap gives about 10^(3 − 0.59·n_j), 10⁻⁵⁴ at
n_j = 96 [sketch: gap named: the cap bound is quoted, not proved here; (b′) makes it unnecessary]. (iii) Both events are functions of ω, so in a strict
count they add to the failure probability; at these sizes they add nothing. The build's assertion (mod.rs:1855)
compares the decoded tan with the *computed* tanf, so it cannot see either case.

*Code.* mod.rs:1773–1878; q.rs:1407–1423, 1458–1476. *Falsification* (`t5_scalars.py`, `t5_scalars.out`; the encoder
emulated in f64, the true values exact rationals) [model]:

| population | rows | rises | ȳ below ‖y‖ | t̄ below tan φ | κ̂ outside its bound |
|---|---|---|---|---|---|
| y uniform in direction, blocks of 96–288, depths 1, 2, 4, 6 (8) | 3,000 | 12,925 | 0 | 0 | 0 |
| the same with a sub-bit first rise (16 or 32 positions) | 3,000 | 9,000 | 0 | 0 | 0 |
| y within ε of a point whose coordinates are cell centres, ε = 10⁻⁷…10⁻² | 3,000 | 3,000 | 0 | **9** | 0 |
| a sub-bit rise whose coded coordinates carry 10⁻¹³…10⁻⁹ of ‖y‖ | 3,000 | 3,000 | 0 | **3,000** | 0 |

`t5_scalars.py` tests the escape's value of tan at every rise, including rises where the build would take a table
value (it takes the first table value at or above tneed whenever there is one, mod.rs:1842). Its "tan low" counts
are therefore failures of the escape function; in the build they need a table that tops out below tneed, a table
value in the window [tanf·(1 + 10⁻⁷), tan φ), or a computed tan of 0 with a first table value below tan φ.

**Breaking input for (c), near a code point.** A block of 16 positions, every position at depth 6 (the y in
`t5_scalars.out`, as hex doubles): true tan φ = 3.0470·10⁻⁷, the escape's value 3.0388·10⁻⁷, short by 0.27%; the
referee's encoder reproduces it digit for digit. That is one instance, not the size of the effect. The referee's own
construction (`referee/ref_scalars.py`, 3,000 rows per part, two seeds; blocks of 16, 32, 96; depths 4, 6, 8) finds
the stored tan below the true one in 168 and 151 rows with an all-zero table and in 782 and 779 with the tightest
table a fit could hold; in 14 and 17 rows the computed tan is exactly 0 while the true one is about 2·10⁻⁸, a
shortfall of 100%; the largest true tan among the failures is 6.2·10⁻⁵ at 96 positions (0.24·τ₀), and none is at or
above τ₀. With a table whose first value is τ₀: 0 failures in 6,000 rows, as (b′) says [model; the referee's].
**Breaking input for (c), the clamp.** Any block whose rise codes 16 positions that carry less than 10⁻¹⁸ of ‖y‖²:
the stored tan is 10⁹·(1 + 10⁻⁷) while the true one is larger, in 3,000 of 3,000 cases (the referee: as little as
1.1·10⁻⁵ of the true one).

## C3. The block norms

**Claim C3.** [proved, unrefereed; to first order in u and ū] Δ̄_j ≥ ‖Δ_j‖·(1 + 10⁻⁷)·(1 − u) ≥ ‖Δ_j‖ for every block,
for n ≤ 3,900 and any f32 α.

*Proof.* ‖Δ_j‖² = a₂ − 2α·ab + α²·b₂ with a₂ = ‖x_j‖², b₂ = ‖m_j‖², ab = ⟨x_j, m_j⟩ = Σ_c qv_c mv_c τ_c². The code
holds a₂ and b₂ as f64 sums of squares (relative error at most (n_j + 2)·2⁻⁵³) and ab as `dot32` of fl32(mv) and
fl32(qv·τ²) (q.rs:510, 769). The two casts cost at most 2u·Σ|qv_c mv_c τ_c²| to first order; each lane of `dot32`'s
accumulators takes at most n/64 + 3 fused additions, each within u of its partial sum, and the lanes are combined by
two rounded additions (three in the AVX2 build, which has eight accumulators of eight lanes, q.rs:423–449), so the
accumulation costs at most (n/64 + 6)·u·Σ|·|; the f64 reductions are below 2⁻⁵⁰ relative. By Cauchy–Schwarz
Σ|qv_c mv_c τ_c²| ≤ √(a₂b₂), so |ab_computed − ab| ≤ (n/64 + 8)·u·√(a₂b₂), which is the code's own count, and the
code adds 2|α|·e·√(a₂b₂) with e = max(n/64 + 8, 70)·u (q.rs:766, 782): for n ≤ 3,900 that is at least a unit more
than the need. The f64 errors of a₂, α²b₂ and of the
evaluation are at most 3·(n_j + 4)·2⁻⁵³·(√a₂ + |α|√b₂)², which the terms 10⁻¹²·a₂, 2|α|·e·√(a₂b₂) and the factor
(1 + 10⁻⁷)² on the square cover in every ratio of |α|√b₂ to √a₂ (below 10⁷ by the first two, above it by the third,
since then ‖Δ_j‖² ≥ (|α|√b₂ − √a₂)²). The cast to f32 loses at most u. ∎

*Code.* q.rs:761–784; mod.rs:1909. *Falsification.* `t4_nd.py` (`dot32` emulated lane for lane, the norm exact):
0 violations in 24,000 blocks (n = 128 to 1,000; generic, x_j within 10⁻⁹ to 10⁻¹ of α·m_j, and coordinates spread
over 8 decades); least Δ̄_j/‖Δ_j‖ − 1 = 4.4·10⁻⁸ (`t4_nd.out`) [model]. When x_j is within 10⁻⁹ of α·m_j the bound is
up to 2.5·10⁶ times ‖Δ_j‖: the term 2|α|e√(a₂b₂) then dominates. That costs width, not soundness.

## C4. The constant, and the budget it is computed for

**Claim C4.** [proved, unrefereed] for the arithmetic; the constants themselves are [computed], as in §3.8.
(a) The build takes ln(1/δ) = ln(N·L/ε), with N = 2^`npow` at least the row count, L the number of randomised levels
and ε the fit's (mod.rs:2053): one side of one (row, level) event. (b) For each distinct set of coded blocks it takes
c_ℓ = the smallest of: the sub-Gaussian √(2 ln(1/δ)); and (1 + 10⁻⁶) times the exact quantile for one block, or, for
several, a stored certificate at a budget no looser than its own (to 10⁻¹² in ln δ) that covers the set as a subset,
R4 and Chernoff (tail.rs:205–230). (c) ĉ_ℓ = fl32(c_ℓ) ≥ c_ℓ·(1 − u); so ĉ_ℓ ≥ c′·(1 + 10⁻⁶)·(1 − u) ≥ c′·(1 + 15.7u)
for the certified c′ of every source except the sub-Gaussian one, where ĉ_ℓ ≥ c′·(1 − u).

*Proof.* Reading tail.rs:205–230 and mod.rs:2046–2064; (c) is one f32 cast. ∎ The sub-Gaussian case loses u = 6·10⁻⁸
of c, which C9's spare on the random term covers (it has 37u there with the margin and 21u without). A one-block
level takes the exact tail, a level with several the four-block certificate on a face of the simplex (§3.8).

## C5. The deterministic sum a randomised level starts from

**Claim C5.** At the first randomised level, |adet − ŝ| ≤ edet, where adet and edet are the f32 values the level
uses.

(a) *Integer deterministic levels* (threshold queries by default). [proved, unrefereed], given equation (1) of
chapter 1's Lemma 1.6.1 with the built B and δ = `id.e` ([proved, refereed] for the lemma, [proved, unrefereed] for
the count that the built δ bounds the units' errors).

(b) *f32 deterministic levels* (the k-NN refiner, or a cluster opened without the integer state).
[sketch: gap named] The count closes to first order for own tables. For combined tables it closes only if every
deterministic field's table has a non-negative and a non-positive entry (true of the fit's tables as mod.rs:814–828
builds them, but asserted nowhere) and rests on Proposition 1.6.8 (ii)'s count, which is unrefereed.

*Proof of (a).* The code forms v = fl64(B + σ·(256·Hs + Ls)) and adet = fl32(v) (q.rs:1667–1670). 256·Hs + Ls = Θ is
an exact integer below 2²²; σ is an f32, so σ·Θ is exact in f64; the sum rounds once, by at most ū·|v|, and the cast
by at most u·|v|, with |v| ≤ |B| + σ·THETA_MAX. So |adet − (σΘ + B)| ≤ (u + ū)·(|B| + σ·THETA_MAX)·(1 + ū), and with
(1), |adet − ŝ| ≤ δ + (u + 2ū)·(|B| + σ·THETA_MAX). The code sets edet = fl32((δ + 2u·(|B| + σ·THETA_MAX))·(1 + 10⁻⁶))
(q.rs:1673); after the cast it is at least (δ + 2u·(|B| + σ·THETA_MAX))·(1 + 15u), which exceeds the bound. ∎

*Count for (b).* adet is the f32 sum over levels of pv = fl32(S·scale + off), S the exact integer sum of the entries
looked up (at most 256·65,535 < 2²⁴, so its conversion is exact: a part has at most 256 units, mod.rs:586–587). In
units of u·Σ|w|·max|E| per unit of a part (the allowance's float term is 48 + 2n_p of them, kern.rs:90): the fused
chain of at most four fields 4, the minimum 4, the shift 2, the product with 1/scale 4, the offset's cast 1, pv's
rounding 1, and the accumulation over six levels at most 5 (a part's value enters at most five later rounded sums):
21 of at least 56. With combined tables the centre's side has the same room (its own table's 48 + 2n_p), and the
group's side has 8 against a need of at most 4 for its chain plus 6 for pv and the accumulation; the difference is
made up by Proposition 1.6.8's unused 3.5u·mag_u per unit, which is at least 3.5u times the unit's largest field
term when every field can take either sign. The edet the level uses is the f32 sum of the parts' allowances
(q.rs:1701), at most six additions, covered by the grid term's factor 1 + 10⁻⁶.

*Code.* q.rs:1659–1674 (hand-over), 1699–1711, 1919–1941; kern.rs:33–94, 833–874, 952–1042.
*Falsification.* `t3_prefix.py`: six levels of 8, 8, 8, 8, 16, 16 units, units of one 4-bit field, two 2-bit fields, a
2-bit and two 1-bit fields or four 1-bit fields; codes random, each unit's worst entry in either direction, and
alternating by level so that partial sums cancel; weights generic and with the group's within 10⁻⁶ to 10⁻¹ of α times
the centre's. 0 violations in 307,200 rows (38,400 per cell of {own, combined} × {f32, integer} × two regimes); the
largest |adet − ŝ|/edet is 0.86 (`t3_prefix.out`) [model].

## C6. The tables of a randomised block

Write W_j for the weights the block's tables are built from: W_j[p] = fl32(q̃_p − fl32(α·m̃_p)) on the path with own
tables (q.rs:703) and the real number q̃_p − α·m̃_p on the path with combined tables, where q̃ = fl32(R_j x_j)
(q.rs:555) and m̃ = fl32(R_j m_j) (mod.rs:1907) are the stored f32 rotated weights. Let A^W_j = ⟨W_j, ō_j⟩.

**Claim C6.** [proved, unrefereed; to first order in u; for combined tables it rests on Proposition 1.6.8 (ii)]
|Â_j − A^W_j| ≤ e_tab,j·(1 − 11u) at every level, for a block that has risen at most four times.

*Proof.* Â_j is the f32 sum over the block's rises of pv = fl32(S·scale + off), and e_tab,j the f32 sum of the parts'
allowances `err` (q.rs:1451, 1702, 1926). A randomised field is one bit with entries ±2^−(b+1), so the products of the
fused chain are exact and only its three additions round. *Own tables* (kern.rs:33–94), in units of
u·Σ_f |W_f|·2^−(b_f+1) =: u·sabs per part: the chain 3, the unit's minimum 3, the shift by it 2, the product with
1/scale 4 (two roundings on a value at most twice the unit's term), the offset's cast 1, pv's rounding 1, and the
accumulation at most 3 (a part's value enters at most three later rounded sums, and |pv| ≤ sabs·(1 + o(1))): 17 units,
against the allowance's float term (48 + 2n_p)·u·sabs with n_p ≥ 4. The rounding of each entry to the grid is at most
scale/2 per unit, which is the allowance's first term without its factor 1 + 10⁻⁶. The clamps to [0, 65,535] move an
entry only by what the float term already counts. *Combined tables* (kern.rs:952–1042): Proposition 1.6.8 (ii) gives
|scale·S + off − A^W_part| ≤ err′, where err′ is `err` less the unused part of its float terms; pv's rounding and the
accumulation need 4u·(sabs_q + |α|·sabs_m)·(1 + o(1)) more, with sabs_q and sabs_m the group's and the centre's sabs.
The group's side has 8u·sabs_q in `gt.err` against 3 for its chain, and the centre's side (48 + 2n_p)·u·sabs_m against
13. In both cases the true error is at most `err` in f64 less a share of at least 10⁻⁶ ≥ 16.7u of it (the grid terms
carry the factor 1 + 10⁻⁶ and the float terms are less than half used). The cast of `err` to f32 loses u and the at
most three additions into e_tab,j lose 3u, and a centre table's allowance was cast once more: (1 − 11u). ∎

*Code.* kern.rs:33–94, 198–219, 833–893, 952–1042; q.rs:1451, 1699–1704, 1919–1927. *Falsification.* Inside
`t1_interval.py` (C9), which builds every table both ways and picks, unit by unit, the entry that errs most; and
`t2_ekw.py`, whose tables are built so that every unit has an entry 2·10⁻⁴ short of half a step in each direction:
there the stored sums err by up to 0.985 of e_tab,j + e_w,j and never more [model].

## C7. The weights' rounding: `ewj`

**Claim C7.** [proved, unrefereed; to first order in u] In the model, for every level and every code,

    |A^W_j − A*_j| ≤ Σ_p |W_j[p] − (R_jΔ_j)[p]|·|ō_j[p]| ≤ 0.76·e_w,j,      e_w,j = fl32(4u·(l1_j + |α|·l1m_j) + 10⁻³⁰),

for blocks of at most 4,096 positions, where l1_j is the code's f64 sum of |(R_j x_j)[p]| (q.rs:556) and l1m_j =
fl32(1.001·Σ_p |m̃_p|) (mod.rs:1923). On the path with combined tables the bound is 0.26·e_w,j.

*Proof.* |ō_j[p]| < 1. Write v_p and μ_p for the exact (R_j x_j)[p] and (R_j m_j)[p], so (R_jΔ_j)[p] = v_p − α·μ_p.
The f64 products the code forms differ from them by at most n_j·2⁻⁵³·‖x_j‖ and n_j·2⁻⁵³·‖m_j‖ per position (a dot
product of n_j terms against a unit row), in all n_j²·2⁻⁵³·(‖x_j‖ + |α|‖m_j‖) ≤ 0.032u·(Σ|v_p| + |α|Σ|μ_p|), because
‖x_j‖ = ‖R_j x_j‖ ≤ Σ|v_p| and n_j² ≤ 2²⁴ (at n_j = 288 the 0.032 is 0.00015). The casts give |q̃_p − v_p| ≤ u|v_p| and
|m̃_p − μ_p| ≤ u|μ_p|. With combined tables W_j[p] = q̃_p − α·m̃_p and nothing else rounds: the sum is at most
1.032u·(Σ|v_p| + |α|Σ|μ_p|). With own tables the product fl32(α·m̃_p) adds u·|α m̃_p| and the subtraction
u·|W_j[p]| ≤ u·(|q̃_p| + |α m̃_p|)·(1 + u): the sum is at most (2.032u·Σ|v_p| + 3.032u·|α|·Σ|μ_p|)·(1 + 2u). On the
other side l1_j ≥ Σ|v_p|·(1 − 0.032u) and l1m_j ≥ 1.001·Σ|m̃_p|·(1 − u) ≥ Σ|μ_p|, so
e_w,j ≥ 4u·(Σ|v_p| + |α|Σ|μ_p|)·(1 − 2u). The ratios are at most 3.032·(1 + 5u)/4 < 0.76 and 1.032·(1 + 3u)/4 < 0.26. ∎

*What it is.* `ewj` is the randomised levels' analogue of chapter 1's e_fl: a deterministic allowance, per unit of κ,
for the rounding of the rotated weights. It is stated in terms of x_j and the centre, not of Δ_j, as §3.3's repair 3
requires, and it is what covers a query near a centre: when ‖x_j‖ ≫ ‖Δ_j‖ the error is of the size of u·‖x_j‖
whatever ‖Δ_j‖ is, and so is the allowance. Its cost is width: κ̂_j·e_w,j is about 3.4·10⁻⁶·(‖x_j‖/‖Δ_j‖) of the
block's random term at depth 1 and n_j = 288 [model: ‖ō‖ ≈ √n_j/2, sin φ ≈ 0.6, c = 7.9], 1% of it when ‖x_j‖ is
3,000 times ‖Δ_j‖.

*Code.* q.rs:547–560, 695–706; mod.rs:1896–1924. *Falsification.* `t8_misc.py` (d): on 4,000 blocks whose unrounded
weights sit just off the midpoint between two f32 values (so that each cast errs by almost u), Σ_p|W_j[p] − (R_jΔ_j)[p]|
is at most 0.81·u·(Σ|v| + |α|Σ|μ|) with own tables and 0.57 with combined ones, against the 4 allowed. In
`t1_interval.py` the term is needed and sufficient: with e_w,j set to 0 the attack breaks 876 of 460,800 interval
ends; with 1u in place of 4u, none; at HEAD, none (C9) [model].

## C8. κ's rounding, the slot `ekw`, and §3.3's repair 1

**Claim C8.** [proved, unrefereed] Let j be coded at the level, with 0 < κ_j representable as in C2 (d) and
η_κ,j < 1. Then

(a) |κ̂_j − κ_j| ≤ dκ_j·κ̂_j·(1 − u) and κ_j ≤ κ̂_j·(1 + dκ_j)·(1 − u);

(b) for any real a and A with |a − A| ≤ E: |κ̂_j·a − κ_j·A| ≤ dκ_j·κ̂_j·|a| + κ̂_j·(1 + dκ_j)·E. With a = Â_j, A = A*_j
and E = e_tab,j + e_w,j (C6, C7) the right side is, up to rounding, the two terms dk_j·|eb_j| + κ̂_j·ekw_j of C0.

(c) The factor (1 + dκ_j) of line 1824 **is** §3.3's repair 1, in the code at HEAD. Without it (the slot
e_tab,j + e_w,j alone) the allowance is short, in the worst case over the signs, by
dκ_j·κ̂_j·(|A*_j| − |Â_j|)₊ ≤ dκ_j·κ̂_j·min(E, |A*_j|), and that shortfall is attained.

*Proof.* (a) By C2 (d), κ̂/(1 + η_κ) ≤ κ ≤ κ̂/(1 − η_κ) (with 0.999·η_κ for a grid code, u for an escape), so
κ − κ̂ ≤ κ̂·η_κ/(1 − η_κ) and κ̂ − κ ≤ κ̂·η_κ. dκ = fl32(η_κ/(1 − η_κ) + 10⁻⁶) ≥ (η_κ/(1 − η_κ) + 10⁻⁶)·(1 − u), and the
10⁻⁶ pays for the cast and the factor (1 − u) as long as η_κ/(1 − η_κ) ≤ 8, that is η_κ ≤ 0.88. As built that always
holds (the referee's remark): an 8-bit grid has at least one step to the octave, so η_κ ≤ 2^(1/2)·(1 + 10⁻⁶) − 1 = 0.415
(mod.rs:2104), and a 4-bit one has η_κ at most 5% of a low quantile of tan φ (mod.rs:2127–2140); at 256 steps to the
octave η_κ = 0.14%. (b) κ̂a − κA = (κ̂ − κ)·a +
κ·(a − A); use (a) on each factor. (c) The other grouping, κ̂a − κA = κ̂·(a − A) + (κ̂ − κ)·A, shows the least
sufficient allowance is κ̂·E + dκ·κ̂·|A| in the worst case over the signs, and |A| can exceed |a| by E; the code's
κ-term is dκ·κ̂·|a|. The difference is dκ·κ̂·(|A| − |a|)₊, at most dκ·κ̂·E and at most dκ·κ̂·|A|, and it is reached when
the table error has the sign opposite to A*_j and κ_j is at the top of its range. ∎

*So does repair 1's "shortfall" still exist?* **No.** At HEAD the slot carries the factor and (b) holds term by
term. Three precisions. (i) Repair 1 as written concerns the allowance √n_j·ρ_R·‖Δ_j‖ for a rounded copy of the
rotation, which the build does not have (the query reads the f64 matrix, ρ_R = 0); what the build has in the slot is
e_tab,j + e_w,j, and the same factor is what that needs. (ii) The Open item's remark, that the old allowance "sits
inside the kernel's 10⁻⁶ only while ‖x_j‖ is within about ten times ‖Δ_j‖", is of the right kind and not exact: the
old shortfall was at most dκ_j·κ̂_j·min(e_tab,j + e_w,j, |A*_j|), a share dκ_j of the slot's term, and it grew with
‖x_j‖/‖Δ_j‖ because the slot does (the centre table's grid enters as |α|σ_m/2 per unit, Proposition 1.6.8 (iii),
and e_w,j as u·‖x_j‖). (iii) It was small: in `t2_ekw.py`, at the index's sizes, removing the factor breaks the
interval only when κ's grid is coarse (η_κ = 2.9%, a 4-bit code), the block is large (256 positions), ‖x_j‖/‖Δ_j‖
is 10² to 10³ and the estimate's constant part is near 0, and then by at most 0.22% of the half-width; with a
constant part of 0.3 the unused part of the term 16u·|c0| hides it.

*Code.* q.rs:1639, 1767–1772 (dκ), 1822–1824 (dk, ekw), 1487–1491; mod.rs:1082–1084, 1858–1873.
*Falsification* [model]:

| script | arithmetic | interval ends | violations |
|---|---|---|---|
| `t2_ekw.py`, c0 = 0 (`t2_ekw_c0_0.out`) | HEAD | 7,200 | 0 |
| | without the factor | 7,200 | **32** (combined tables, 256 positions, ‖x_j‖/‖Δ_j‖ = 10², 10³, η_κ = 2.9%; excess up to 0.22% of the half-width) |
| `t2_ekw.py`, c0 = 0.3 (`t2_ekw_c0_03.out`) | HEAD / without the factor | 7,200 / 7,200 | 0 / 0 |
| `t1_interval.py` mutant `nofactor` (`t1_mut_nofactor.out`) | without the factor | 460,800 | **25** |

A breaking input for the slot without the factor is the first violation printed in `t1_mut_nofactor.out` (combined
tables, η_κ = 8.3%, the block's first rise).

## C9. The f32 interval contains the real one

**Theorem C9** (as built). [proved, unrefereed; to first order in u] Fix a row that reaches randomised level ℓ, with at
most four blocks, each risen at most four times. Suppose:

- (P) |adet − ŝ| ≤ edet (C5);
- (T) |Â_j − A^W_j| ≤ e_tab,j·(1 − 11u) and (W) |A^W_j − A*_j| ≤ 0.76·e_w,j for j ∈ C_ℓ (C6, C7);
- (K) κ̂_j is within its bound of κ_j (C2 (d));
- (F) no f32 operation of C0 overflows, and h_fix ≥ 4·10⁻⁶ (as built, q.rs:792);
- (N) η > 0, κ̂_j ≥ 0 and every allowance (edet, e_fl, e_tab,j, e_w,j, dκ_j) is non-negative, as built.

Let c′ = ĉ_ℓ/(1 + 15u) (or ĉ_ℓ/(1 − u) for a sub-Gaussian constant), and let Ŝ_ℓ and H̄_ℓ be C1's with b̄_j = ȳ_j·Δ̄_j,
ā_j = ȳ_j·t̄_j·Δ̄_j (the f32 values, multiplied as reals) and c_ℓ = c′:

    H̄_ℓ = h_fix + η·e_fl + Σ_{j∉C_ℓ} ȳ_jΔ̄_j + c′·√(Σ_{j∈C_ℓ} (ȳ_j t̄_j Δ̄_j)²/d_j).

By C4 (c), c′ is at least the constant the fit certified, so C1 applies with it; by C2 and C3, b̄_j and ā_j are as C1
requires.

Then, as real numbers, for ψ ≥ 1:

    lb ≤ Ŝ_ℓ − H̄_ℓ      and      ub ≥ Ŝ_ℓ + ψ·H̄_ℓ ≥ Ŝ_ℓ + H̄_ℓ.

The spare is at least 2u on every term at the lower end and at least 1u at the upper end, and 21u on the random
term (37u with the constant's margin).

*Proof.* Write E₀ = q·m + α·m·r + η·adet + Σ_{j∈C} κ̂_jÂ_j, the estimate in real arithmetic on the f32 values.

*Step 1, the estimate's deterministic error.* Ŝ − E₀ = η·(ŝ − adet) + Σ_j (κ_jA*_j − κ̂_jÂ_j). By (P), (T), (W) and
C8 (a) and (b), |Ŝ − E₀| ≤ B₁ := η·edet + Σ_j [dκ_j·κ̂_j·|Â_j| + κ̂_j·(1 + dκ_j)·(e_tab,j + e_w,j)·(1 − 12u)], using
(1 − 11u)·e_tab + 0.76·e_w ≤ (1 − 11u)·(e_tab + e_w) and the factor (1 − u) of C8 (a).

*Step 2, the estimate's evaluation.* Each of fl(α·mr + qm), fl(η·adet), their sum, the products eb_j and the at most
four sums into e errs by at most u times its result, and every partial sum is at most M := |alrmr| + |sa| + Σ|eb_j| in
magnitude to first order. So |e − E₀| ≤ u·[6·(|alrmr| + |sa|) + 5·Σ|eb_j|], and lb = fl(e − hh) ≤ e − hh + u·(|e| + hh),
whence

    lb ≤ E₀ − hh·(1 − u) + u·[7·(|alrmr| + |sa|) + 6·Σ|eb_j|].

So lb ≤ Ŝ − H̄ follows from

    hh·(1 − u) ≥ H̄ + B₁ + u·[7·(|alrmr| + |sa|) + 6·Σ|eb_j|].                              (∗)

*Step 3, the half-width's evaluation.* Let h_det be the sum, in real arithmetic on the f32 values, of the terms of
hpar:
h_fix, η·edw, 16u·flv, ȳ_jΔ̄_j for j ∉ C, and dk_j·|eb_j| and κ̂_j·ekw_j for j ∈ C. Every term is non-negative by (N), so
each fused operation's result is at most the final one, and each loses at most u times it. There are 2 such
operations in h0, one per uncoded block and two per coded block, at most 10. So hpar ≥ h_det·(1 − 10u). Then
hh ≥ (ĉ·sdv + hpar)·(1 − u)·(1 + 16u)·(1 − u), and

    hh·(1 − u) ≥ ĉ·sdv·(1 + 13u) + h_det·(1 + 3u).

*Step 4, the random term.* ab_j ≥ ȳ_jt̄_jΔ̄_j·(1 + 16u)(1 − u)³; its square times fl(1/d_j) loses 3u more; the at most
three rounded sums into var lose 3u; the root loses u. So sdv ≥ √(Σ ā_j²/d_j)·(1 + 9u), and with ĉ = c′·(1 + 15u):
ĉ·sdv·(1 + 13u) ≥ c′·sd̄·(1 + 37u).

*Step 5, term by term in (∗).* h_fix: equal, spare 3u. η·(e_fl + edet) against η·edw·(1 + 3u), edw = fl(edet + e_fl):
spare 2u. 7u·(|alrmr| + |sa|) against 16u·flv·(1 + 3u), flv ≥ (|alrmr| + |sa|)·(1 − u): spare 9u·flv. ȳ_jΔ̄_j: equal,
spare 3u. For j ∈ C: dκ_j·κ̂_j|Â_j| + 6u·|eb_j| against dk_j·|eb_j|·(1 + 3u), where dk_j ≥ (dκ_j + 16u)(1 − u) and
|eb_j| ≥ κ̂_j|Â_j|·(1 − u): spare 10u·|eb_j|. κ̂_j(1 + dκ_j)(e_tab,j + e_w,j)·(1 − 12u) against κ̂_j·ekw_j·(1 + 3u),
where ekw_j ≥ (e_tab,j + e_w,j)(1 + dκ_j)(1 − u)³: spare 12u. c′·sd̄ against c′·sd̄·(1 + 37u). So (∗) holds, with the
second-order terms (at most 200u² in all) far inside the least spare.

*The upper end.* ub = fl(e + fl(hh·ψ)) costs one more rounding than lb, so ub ≥ E₀ + ψ·hh·(1 − 2u) − u·[…], and
ψ·hh·(1 − 2u) ≥ ψ·(H̄ + B₁ + u[…]) ≥ ψH̄ + B₁ + u[…] for ψ ≥ 1. Each term has one unit less than at the lower end:
the least spare is 1u, on η·(e_fl + edet), and 2u on h_fix and the uncoded blocks (repair R2 (i)).

*Underflow* (repair R2 (ii)). An underflow moves a sum or a product by at most 2⁻¹⁴⁹. Through the square root it
moves more: if ab_j² or its product with 1/d_j underflows, var is short by up to 2⁻¹⁴⁷ and its root by up to
2⁻⁷³·⁵ = 7.5·10⁻²³, so the random term can be short by about 10⁻²¹. All of it is far inside the least spare on the
fixed term, 2u·h_fix ≥ 4·10⁻¹³. ∎

**The count is tight in one place.** The final factor is 1 + 16u, and the chain of rounded operations between the
terms and lb uses up to 13u of it (10 fused additions, the last fused addition, the product and the subtraction). The
remaining 3u is all that the terms without a margin of their own (h_fix, the uncoded blocks) have. The simulation
agrees: removing the factor breaks the interval (below).

*Code.* q.rs:1395–1497, 1797–1836. *Falsification.* `t1_interval.py`: every f32 operation of C0 and of the tables
emulated, the real ends in exact rationals on the unrounded rotated weights (the square root in f64 taken 10⁻¹² too
large, against the code), κ at whichever end of its range is worse, the deterministic sum at whichever end of ±edet
is worse. Own and combined tables; weights generic, with x_j within 10⁻⁷ to 10⁻¹ of α·m_j, at f32 midpoints, and
built for half-step table entries; a regime with every allowance that the caller could make 0 set to 0; codes random,
each unit's worst entry in either direction, and aligned with the weights' rounding. [model] The script's constant is
ĉ/(1 + 9.4·10⁻⁷), slightly weaker than the theorem's c′ = ĉ/(1 + 15u), its decoded scalars are free inputs, and ψ is
1 throughout. The referee's transcription (`referee/ref_interval.py`: exact integer arithmetic, rows encoded by its
own encoder, c′ itself, ψ ∈ {1, 1.5, 4}, the comparison in rationals) found 0 violations in 2,048,000 ends, least
slack 12.0u·hh, and breaks under `noone6`, `noh16` and `ewj0`; it does not reproduce `nofactor` (its tables use at
most 0.91 of e_tab,j), which `t2_ekw.py` finds on re-run (31 of 5,760).

| arithmetic | interval ends checked | violations | least slack, in u·hh |
|---|---|---|---|
| HEAD (`t1_head_11..14.out`) | 4,608,000 | **0** | 13.4 |
| final factor 1 in place of 1 + 2⁻²⁰ (`noone6`) | 460,800 | 29 | −2.0 |
| no 16u term in h0 (`noh16`) | 460,800 | 10,577 | |
| e_w,j = 0 (`ewj0`) | 460,800 | 876 | |
| slot without (1 + dκ_j) (`nofactor`) | 460,800 | 25 | |
| e_w,j with 1u for 4u (`ewj1`) | 460,800 | 0 | 13.7 |
| dk_j = dκ_j, no 16u (`nodk16`) | 460,800 | 0 | 13.7 |

The last two rows show what the attack cannot see: 4u in e_w,j has room (C7), and the 16u in dk_j is never needed
because dκ_j ≥ 10⁻⁶ = 16.8u already.

## C10. The decision

**Claim C10** (the compares). [proved, unrefereed] Let tout = `next_up_if_below`(fl32(t), t) and tin the same of
t′ = fl64(t − tol) (tin = tout when tol = 0). For every f32 x: x ≥ tin ⟺ x ≥ t′, and x < tout ⟺ x < t, as reals. A NaN
bound satisfies neither compare.

*Proof.* If fl32(t) ≥ t it is the least f32 at or above t, because rounding to nearest returns one of the two f32
neighbours of t. Otherwise the next f32 above it is. So tout is the least f32 ≥ t in both cases, and x < tout ⟺ x < t
for f32 x; likewise for tin and t′. The compares are ordered (`_CMP_GE_OQ`, `_CMP_LT_OQ`). ∎

**Corollary C10′** (Theorem R as built). [proved, unrefereed] Under Theorem C9's hypotheses, at a randomised level:

- IN (lb ≥ tin) implies Ŝ_ℓ − H̄_ℓ ≥ t′, and t′ is within ū·|t − tol| of t − tol (equal to it when tol = 0);
- OUT (ub < tout) with ψ ≥ 1 implies Ŝ_ℓ + H̄_ℓ < t; with ψ < 1 it is a statistical exclusion and nothing more.

So, for every ω, a row with q·x < t′ that is taken in at level ℓ has q·x < Ŝ_ℓ − H̄_ℓ, and a row with q·x ≥ t that is
left out has q·x > Ŝ_ℓ + H̄_ℓ, for the Ŝ_ℓ and H̄_ℓ of the path that computed the bound.

**The real interval depends on the path; its random part does not** (repair R1). The track first wrote here that the
failure of the real interval is "an event that depends on (row, level, query, ω) and not on how the interval was
computed", so that the sweep's and the refiner's evaluations of one (row, level) are one event. **That is false as
worded.** Ŝ_ℓ contains η·ŝ, and ŝ is the ideal table sum on the path's own deterministic weights:
fl32(w_q − fl32(α·fl32(mv32·sig))) with own tables (q.rs:788) and the real number w_q − α·fl32(mv32·sig) with combined
ones (mod.rs:1288; Proposition 1.6.8 (i)). The two intervals differ by a quantity of the size of η·e_fl, the events
{q·x > Ŝ_ℓ + H̄_ℓ} of the two paths are two events, and a strict count on them would cost k-NN up to 2·N·L. What is
true, and what C11 counts, is the referee's statement:

**Proposition C10″** (the events; the referee's, `referee/referee-1.md` R1). [proved, unrefereed] For a row, a level
and a query let

    F⁺ = {X_ℓ > c′·sd̄_ℓ},     F⁻ = {X_ℓ < −c′·sd̄_ℓ},     X_ℓ = −Σ_{j∈C_ℓ} ⟨R_jΔ_j, e_j⟩,   sd̄_ℓ² = Σ_{j∈C_ℓ} (ȳ_j t̄_j Δ̄_j)²/d_j.

Under Theorem C9's hypotheses and Hypothesis D for the path's own ŝ, a row with q·x ≥ t left out at level ℓ with
ψ ≥ 1 lies in F⁺, and a row with q·x < t′ taken in lies in F⁻. F⁺ and F⁻ do not depend on the path, and each has
probability at most δ.

*Proof* (the referee's). OUT gives Ŝ_ℓ + H̄_ℓ < t ≤ q·x. By C1's identity, q·x − Ŝ_ℓ = D + Σ_{j∉C_ℓ} ⟨Δ_j, w_j⟩ + X_ℓ with
|D| ≤ h_fix + η·e_fl and |⟨Δ_j, w_j⟩| ≤ ȳ_jΔ̄_j, so X_ℓ > c′·sd̄_ℓ. IN is the mirror image. X_ℓ depends on the row's
rotated vectors and on Δ_j, and sd̄_ℓ on the stored scalars and on Δ̄_j; Δ_j and Δ̄_j come from α = `alr` and `nd`,
which `cluster_q2w` computes the same way for both paths (q.rs:771, 783; the refiner calls it at 3556), and c′ from
`csgl`. None involves ŝ or a table. The probability is the last step of C1's proof. ∎

*Code.* q.rs:1627–1630, 2039–2040; query.rs:27–36. *Falsification.* `t7_compare.py`: 2·10⁶ thresholds (random,
exact f32 values, midpoints between f32 values and their f64 neighbours, zeros and subnormals), the nine f32 values
nearest each: 36·10⁶ compares, 0 mismatches either way (`t7_compare.out`).

## C11. How the δ is spent

**Claim C11.** [proved, unrefereed], on C1, C10′, Proposition C10″, Theorem 3.7.1 and Theorem 3.8.6 (iii) ([proved,
refereed]), in the model, for a query, a threshold, a filter and a row set fixed independently of ω, with the
conditions of C2 (b) or (b′) holding for every row (or their probability added), with ψ = 1 at every level, and
under Hypothesis D on each path, **read with q·x the score the exact read returns** (`exact_value2`, exact in f16
arithmetic by chapter 1, §1.6, "Full vectors"). That reading is Hypothesis D's to secure; S(t), S(t′) and "the k
best" below are in terms of that score, and Theorem 3.8.6 (iii)'s condition that the bounds bound the exact-read
score bit for bit is this (repair R6).

(a) *Thresholds.* With ψ = 1 the returned set R satisfies Pr_ω[S(t) ⊆ R ⊆ S(t′)] ≥ 1 − N₀·L·δ ≥ 1 − ε, where N₀ ≤ N
is the number of visible rows that reach a randomised level and t′ = fl64(t − tol).

(b) *Exact k-NN.* With ψ = 1 at every level (the default dial, which `knn2` uses: q.rs:323, 4249), the result is the
k best visible entities with probability at least 1 − N·L·δ = 1 − ε.

*Proof.* (a) The deterministic levels, the cut and the full reads decide only what holds for every ω (chapter 1), and
which rows reach a randomised level does not depend on ω, because nothing before it reads a rotated code. A row with
q·x ≥ t is lost only by an OUT at some randomised level, which by Proposition C10″ puts it in F⁺ of that (row,
level); a row with q·x < t′ is admitted only by an IN, which puts it in F⁻; a row with t′ ≤ q·x < t has no harmful
side. Each row has one harmful side, each (row, level) one event F⁺ or F⁻ of probability at most δ, with the
constant as C4 stores it, and there are at most N₀·L of them (Theorem 3.7.1).
δ = ε/(N·L) with N ≥ the row count (C4 (a)). (b) `knn2` (q.rs:4233–4282) takes τ₁ from exact scores, runs the
threshold sweep at τ₁ keeping the interval of every row taken in at a randomised level, and `select_knn`
(q.rs:4292–4324) drops and certifies by counts that exclude the candidate, refining with intervals of further levels
intersected, and with exact scores unclamped. That is the rule of Theorem 3.8.6 (iii), which is exact when every upper
bound of the true k best and every lower bound of every other row holds. By C9 an upper bound that fails, computed
by the sweep or by the refiner, puts its (row, level) in F⁺, and a lower bound that fails puts it in F⁻
(Proposition C10″ with the row's exact score in place of t); F⁺ and F⁻ are the same events for both paths, so a row
whose level is computed twice is counted once: N·L one-sided events. ∎

*What is not spent.* The split over levels is even (ln(1/δ) carries L); the constant depends on the level only through
its set of coded blocks. N is all rows, never a viewer's count. Nothing is spent on the conditions of C2 (b), on the
rotation's floating-point defect or on overflow (C12).

## C12. What the chain still rests on

1. **Hypothesis D** (chapter 1, 1.2.3, [sketch: gap named]): the fixed term and e_fl. Not this track's.
2. **Proposition 1.6.8 (ii)** (chapter 1, [proved, unrefereed]): used for combined tables in C5 (b) and C6.
3. **The two conditions of C2 (b)**, which the build does not assert; each has a breaking input, and below τ₀ the
   shortfall of tan can be total. Under the model the clamp has probability below 10⁻⁷⁴ [computed]; the τ₀ condition
   has only a sketch of a bound, and is better replaced by C2 (b′), which the build can assert: every value of every
   tan table at least τ₀(n_j). For the clamp, a repair that needs no probability is to treat the block as uncoded
   when cos φ < 10⁻⁹.
3a. **"The fit ran."** A group with an empty calibration pool keeps all-zero tan tables (mod.rs:888, 2092–2094); it
   fails (b′), stores every tan by escape, and is exposed to C2 (c).
3b. **The degenerate blocks** (y_j = 0, ⟨ō_j, y_j⟩ = 0, κ_j outside f32's normal range): their outcomes are listed
   under C1; none takes a wrong decision outside the clamp event, and the subnormal κ rests on C9's underflow
   allowance.
4. **Overflow.** If the rounded sums into e overflow while hh stays finite, lb = +∞ and the row is taken in. This
   needs κ̂_j|Â_j| above 10³⁷, hence cos φ_j below about 10⁻²⁷: inside the clamp event of item 3. Every other overflow
   makes hh infinite or NaN, which decides nothing.
5. **The rotation in floating point** (outside the model). The stored R_j is not exactly orthogonal and y_j is a
   computed product. For a generator like `haar_rotation` the defect ‖R_jᵀR_j − I‖₂ is 2 to 3·10⁻¹⁵ and the product's
   error 2 to 3·10⁻¹⁶·‖x‖ at n_j = 96 to 288 (`t8_misc.out` (c)); the identity of C1 then needs about 4·10⁻¹⁵·‖Δ_j‖‖y_j‖
   more per block. No term of C0 is named for it. For a coded block it is 10⁻⁵ of the random term's spare
   (21u·c·tan φ/√d_j ≈ 2·10⁻⁹·‖Δ_j‖‖y_j‖ at tan φ = 0.004); for an uncoded block it is inside the 10⁻⁷ on ȳ_j. §3.2's
   bullet says "the width carries η + n^1.5·2⁻⁵² as slack"; as built that slack is the margins of 10⁻⁷ and 2⁻²⁰, not a
   term. The effect on the law itself (the factor E[2^Q] of §3.2) is untouched here. The model's "y_j = R_j w_j is
   exact" also leaves out the f64 rounding of what goes into the rotation and into Δ_j: e_c = z̃_c − η·sig_c·val_c is a
   cancelling difference (mod.rs:1751), w_j = e/τ a rounded quotient, and x_j, m_j rounded products with τ (so C3's
   Δ_j is that of the f64 vectors `qvt_pos`, `mvt_pos`). Together about 3ū·Σ_c|Δ_V,c·z̃_c|, some 10⁻¹⁵, inside the
   spare 3u·h_fix ≥ 7·10⁻¹³ on the fixed term (the referee's R7 (i)).
6. **The sub-Gaussian constant** is cast without a margin (C4 (c)); C9 covers the u it can lose.
7. **The tolerance** is certified to fl64(t − tol), not t − tol (C10′).
8. **First order.** C3, C5 (b), C6, C7 and C9 count roundings to first order in u, like chapter 1's Lemma 1.6.2; the
   second-order terms are below 10⁻⁴·u against spares of at least 1u.

## Files

| File | What |
|---|---|
| `flib.py` | f32 helpers: the fused multiply–add, the constants, a self-test against exact rationals (11,122 cases, 0 mismatches) |
| `t1_interval.py`, `t1_head_*.out`, `t1_mut_*.out` | C9 (and C6–C8 inside it): the level's interval against the real one; mutants |
| `t2_ekw.py`, `t2_ekw_c0_*.out` | C8: the slot with and without (1 + dκ_j) against ‖x_j‖/‖Δ_j‖ |
| `t3_prefix.py`, `t3_prefix.out` | C5: the deterministic sum and edet, f32 and integer paths |
| `t4_nd.py`, `t4_nd.out` | C3: the block norms |
| `t5_scalars.py`, `t5_scalars.out` | C2: the stored scalars; the breaking inputs |
| `t6_law.py`, `t6_law.out` | C1: the identities and the law on the built encoder |
| `t7_compare.py`, `t7_compare.out` | C10: the compares |
| `t8_misc.py`, `t8_misc.out` | the numbers quoted in C2, C7 and C12 |
