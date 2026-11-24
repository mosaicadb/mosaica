# Referee's report 1 on `soundness-rand/CLAIMS.md` (C0–C12) and `PROPOSED-TEXT.md`

24 November 2026. Independent referee; no part in the track. Read: `theory/README.md`, chapter 0, chapter 3 Part I
(§3.1–§3.3, §3.7, §3.8, §3.10, Open, Editor's query 21), chapter 1 §1.6 (Lemma 1.6.1, Proposition 1.6.8) as far as the
claims lean on it; `CLAIMS.md`, `NOTEBOOK.md`, `PROPOSED-TEXT.md`, `flib.py`, `t1_interval.py`, `t5_scalars.py` in
full and the other scripts' outputs; and the code: `q.rs` 12, 420–449, 453–560, 642–799, 1380–1497, 1600–2075,
3550–3562, 4233–4324; `kern.rs` 25–94, 198–219, 386–410, 825–893, 945–1042; `mod.rs` 225–232, 365–445, 520–590,
648–654, 800–900, 925–960, 1081–1083, 1287–1291, 1662–1669, 1689–1933, 2040–2068, 2085–2140; `tail.rs` 195–230;
`query.rs` 20–36. The code under `crates/` is identical at `91f0520` (the claims' commit), `7fd1f08` and the present
HEAD `52736f1` (`git diff --stat 91f0520 HEAD -- crates` is empty), so the claims' line numbers are HEAD's.

Nothing outside this directory was edited, nothing under `crates/` touched, nothing committed by me. (Another
session's checkpoint commits `e64d75e`, `ca87ecd`, `52736f1` appeared during the work and swept some of this
directory's files in as they then stood.)

## Summary

**The main theorem stands.** I found no error in Theorem C9, in the lemmas it uses (C6 for own tables, C7, C8), in
C10 or in C1. I recounted every rounding of C9 from the source and get the track's numbers at each step. My own
transcription of the code (exact integer arithmetic rounded once per f32 operation, no numpy, no `flib.py`) found
**0 violations in 2,048,000 interval ends**, with the theorem's own constant c′ = ĉ/(1 + 15u) and the comparison
decided in exact rationals; three of the track's mutants break under it as they should.

**The two failures of "stored tan φ ≥ true tan φ" are real**, reproduced with my encoder on the track's input and on
my own. The claim understates one of them: the shortfall is not "up to 0.47%" but can be total, and it occurs at
tan φ up to 6·10⁻⁵, not only near 3·10⁻⁷.

**Repairs required: seven, none of which changes the theorem.** The one of substance is in C10′/C11: the "real
interval" is *not* the same for the sweep and the refiner (ŝ differs by path), so "one event" is false as worded; it
is true for the event {X_ℓ > c′·sd̄_ℓ}, and the union bound must be stated on that event (repair R1).

Verdicts: C0 correct; C1 correct with a repair; C2 (a), (b), (d) correct, (c) correct but understated, with repairs;
C3 correct; C4 correct; C5 (a) correct, (b) a sketch as tagged; C6 correct for own tables, conditional on
Proposition 1.6.8 (ii) for combined ones; C7 correct; C8 correct; C9 correct with two small repairs to its last
paragraph; C10 correct; C10′ and C11 correct with repair R1 and two hypotheses to state; C12 correct as a list, with
three additions.

## 1. Verdict per claim

In each entry: statement against the code, then the proof, then the verdict.

**C0 (what the build does).** Each displayed line matches `rand_half` in type and order: `alrmr` fused (1427), `sa`
(1428), `c0` (1429), `fl` (1430), `h0` two nested fused operations (1431), one fused operation per uncoded block
(1446), `eb` (1487), the sum into `e` (1488), the two fused operations of a coded block in the order dk then ekw
(1490–1491), `ab` as three products in the order (ȳ·t̄)·(1 + 16u)·Δ̄ (1477), `v` = (ab·ab)·inb (1478), the root (1494),
`hh` (1495), `lb`, `ub` (1496). `dk`, `ekw`, `edw` are f32 expressions (1822, 1824, 1829); `inb` is the f32 quotient
1/(n_j − 1) (1821). `1.0 + 1e-6` in f32 is 1 + 2⁻²⁰ (checked in my arithmetic, `out_lib_selftest.txt`). The ten
departures and the fate of the surge referee's four repairs are as the code has them: no integer state at these
levels; the hand-over at 1659–1674 runs from integers to f32; `Mode2::Interval` never takes the integer path (1615);
with `out.iv` the integer levels take nothing in (1623). **Correct.**

**C1 (the real interval).** The identity Σ_c Δ_V,c·e_c = Σ_j ⟨R_jΔ_j, y_j⟩ is right for the code's vectors (mod.rs
1749–1762; q.rs 499–502; mod.rs 1900–1901). The code is a function of y_j and of the plan alone: `rand_choose` reads
y, the depths and the rises (mod.rs 409–445), and the depths are `rate_depth(rate, k, n_j)` (mod.rs 648–654, 846–850),
a function of the rates and the position index, with nothing fitted on rotated rows. The fitted tables touch only the
rounding of the stored scalars, which the proof handles pointwise. Lemma 3.2.1 is used correctly, and Remark (i) is
right: for the plain rule the rounding up is an inclusion of events. **Correct, with repair R5** (the degenerate
blocks, where κ_j and φ_j are not defined).

**C2 (the stored scalars).**
(a) Correct. The sum of squares is sequential f64 (mod.rs 1779); encoder and query form the same f32 products
(mod.rs 939, 1785, 1794, 1800; q.rs 1411–1413); the escape is read back as stored.
(b) Correct to first order. My recount of the cosine's relative error is 2n_j + 7 units of ū (dot n_j + 1, √cn
(n_j + 1)/2 + 1, yn n_j/2 + 2, the product, the quotient, and half a unit for cosf²), inside the claim's 2n_j + 8.
One sentence of the proof is wrong and harmless: "the upper clamp … raises tanf". When the computed cosine reaches
1 the computed tan is 0, clamp or no clamp. The inequality tanf² ≥ tan²φ − 2ε(1 + tan²φ) still holds there, because
then tan²φ ≤ 2ε(1 + tan²φ). Repair R4.
(c) Correct, and understated. See §3.3 below: the shortfall reaches 100% (computed tan exactly 0 while the true one
is 2·10⁻⁸), and failures occur for true tan up to 6.2·10⁻⁵ at 96 positions (0.24·τ₀). "Escape path" needs a
qualification: the encoder takes the first *table* value at or above tneed whenever there is one (mod.rs 1842), so
on a calibrated table the failure needs a table value in the window [tanf·(1 + 10⁻⁷), tan φ), or a computed tan of 0
with a first table value below tan φ. Repair R3 gives a condition that removes the τ₀ case without a probability.
(d) Correct. Both sides form fl32(ȳ·ktab[code]) from the same f32 factors, the 8-bit table being the same f32
product on both (mod.rs 954, 1864; q.rs 1462–1467). The relative error of the encoder's f64 κ is about (2n_j + 7)ū,
below 10⁻¹³ up to n_j = 288 and 9·10⁻¹³ at 4,096; the 0.999 covers either. The proviso "finite positive
f32-representable" is needed and is not discharged anywhere (R5).
(i) I checked the order of the 10⁻⁸⁷ at 96 positions by hand (Pr[χ²₁₆ ≤ 1.04·10⁻¹⁰] ≈ 1.3·10⁻⁸⁷). (ii) is a sketch,
as tagged.
**Correct; repairs R3, R4, R5.**

**C3 (the block norms).** The statement matches q.rs 766–783, with a₂, b₂ the f64 sums of q.rs 507 and mod.rs 1909
and ab the `dot32` of `mv32` and `qdt2` (q.rs 510, 769). My count of `dot32`: n/64 + 3 fused additions per lane and
two rounded additions of the accumulators in the AVX-512 layout (n/64 + 5, plus 2 for the casts: n/64 + 7); in the
AVX2 layout the tail can add three to each of two accumulators and the lanes combine in three levels: n/64 + 8
exactly, the code's own count, so there the only room is max(·, 70), which is one unit or more up to n = 3,968. The
three-regime argument for the f64 errors is right. Note that Δ_j here is formed from the f64 vectors `qvt_pos` and
`mvt_pos` (rounded products qv·τ, mv·τ), not from exact products; the difference is ū relative and belongs with
C12's item 5. **Correct (first order).**

**C4 (the constant).** As the code has it: ln(N·L/ε) at mod.rs 2053; `level_constant` takes the smallest of the
sub-Gaussian value and (1 + 10⁻⁶) times each other source, a certificate only when its ln δ is at most −l1 + 10⁻¹²
and its blocks cover the set in order (tail.rs 205–230); one f32 cast (mod.rs 2062). (1 + 10⁻⁶)(1 − u) ≥ 1 + 15.7u.
**Correct.** (C9 uses c′ = ĉ/(1 + 15u), slightly larger than C4 gives; that is the stronger statement and it holds.)

**C5 (the deterministic sum).** (a) σ is an f32 and Θ ≤ THETA_MAX < 2²², so σ·Θ is exact in f64; one f64 rounding
and one cast follow; `edet` is the f64 expression of line 1673 cast once. The count is right. It rests on
Lemma 1.6.1's equation (1) for the built B and δ, which is chapter 1's (its Editor's query 24). **Correct, given
that.** (b) is tagged [sketch: gap named]; I agree with the tag and did not go further than re-running `t3_prefix.py`.

**C6 (the tables).** Own tables: I recount 3 (chain: the four products are exact, three additions round), 2 (the
shift), 4 (the rounded reciprocal and the product, on a value up to twice the unit's term), 1 (the offset's cast),
1 (pv), 3 (the accumulation): 14, and the unit minimum's 3 enters only through the clamp at 0. The claim's 17 is an
upper count; either is under a third of 48 + 2n_p ≥ 56. S < 2²⁴ holds because `Part::pack` refuses more than 256
units (mod.rs 586–587), and each randomised (level, block) is one part (mod.rs 860–864), so `pv[1 + j]` is never
overwritten. The step (1 − 16.7u)(1 + 4u) ≤ 1 − 11u is right. Combined tables: the extra 4 units on each side are
right (7 of 8 on the group's side), but the bound itself is Proposition 1.6.8 (ii), [proved, unrefereed] in
chapter 1, which I did not referee. **Correct for own tables; conditional on 1.6.8 (ii) for combined ones.**

**C7 (`ewj`).** Recounted: own tables 2u on the query's sum (cast, subtraction) and 3u on the centre's (cast,
product, subtraction), plus 0.032u from the f64 products; combined tables 1u and 1u. l1 is the f64 sum of the
uncast products (q.rs 556) and l1m carries 1.001 (mod.rs 1923). 3.032/4 = 0.758 and 1.032/4 = 0.258. **Correct.**

**C8 (κ's rounding and the slot).** (a) and (b) are right, including the condition η_κ ≤ 0.88 for the 10⁻⁶ to pay
for the cast. As built η_κ ≤ 2^(1/2)·(1 + 10⁻⁶) − 1 = 0.415 for an 8-bit code, because the grid has at least one step
per octave (mod.rs 2104), and at most 5% of a quantile of tan φ for a 4-bit one (mod.rs 2136); the claim could say
so instead of assuming it. (c) is right by the algebra given (take A > 0, a = A − E, κ = κ̂/(1 − η_κ): the need is
dκ·κ̂·A + κ̂·E and the code's two terms without the factor give dκ·κ̂·(A − E) + κ̂·E). The line 1824 factor is §3.3's
repair 1; Editor's query 21 is settled as the claim says. **Correct.**

**C9 (Theorem R as built).** Recounted from the source, step by step.

| Step | Claim | My count |
|---|---|---|
| e against E₀ | 6·(\|alrmr\| + \|sa\|) + 5·Σ\|eb_j\| | 1 + 1 + 1 (c0) + 4 sums = 6 on the first; 1 product + 4 sums = 5 on the second: agrees |
| lb's subtraction | 7 and 6, and hh·(1 − u) | agrees |
| fused additions into hpar | at most 10 | 2 in h0, then 1 per uncoded or 2 per coded block, 4 blocks: 10 |
| hh | (ĉ·sdv + hpar)(1 − u)(1 + 16u)(1 − u) | agrees; with lb's (1 − u): 13u on the random term, 3u on T |
| ab | 3 roundings against (1 + 16u) | agrees: 1 + 13u |
| variance, sums, root | 3u, 3u, u | square 26u, less the square's and the product's rounding and the rounded 1/d_j (3u), less at most 3 sums (3u): 20u; root 10u, less its rounding: 9u. Agrees |
| the random term | 37u (21u sub-Gaussian) | 13 + 9 + 15 = 37; 13 + 9 − 1 = 21 |
| term by term | 3u, 2u, 9u, 3u, 10u, 12u | agrees in each |

The hypotheses used and not all listed: every term of hpar is non-negative, which needs η > 0 (chapter 1's
convention), κ̂_j ≥ 0 and the allowances non-negative; they hold as built. **Correct, with repair R2** (two
statements in the last paragraph: the upper end's least spare is 1u, not 2u, and the underflow bound is wrong by
twenty orders of magnitude, still harmless).

**C10 (the compares).** `next_up_if_below` (query.rs 27–36) returns the least f32 at or above its f64 argument,
including at ±0, at the subnormals, at ±MAX and for a NaN (which stays NaN and decides nothing, as the refiner
relies on at q.rs 3561). tin differs from tout only in `Mode2::Thr` with tol > 0 (1630), which is the conservative
direction elsewhere. The compares are ordered (2039–2040). **Correct.**

**C10′ (the decision).** The two implications are right. The last sentence is not: see R1. **Correct with repair R1.**

**C11 (the δ accounting).** (a) is Theorem 3.7.1 applied to the events of R1; rows with t′ ≤ q·x < t have no harmful
side. (b) `select_knn` (q.rs 4292–4324) leaves the candidate's own bound out of both counts, intersects across
levels and replaces an interval by an exact score unclamped, as Theorem 3.8.6 (iii) asks. **Correct with repair R1,
and with two hypotheses to state (R6).**

**C12 (what the chain rests on).** Each item is right as far as I checked (items 1, 2 are chapter 1's; item 4's
mechanism is as described: a finite `eb` near 10³⁸ leaves hh finite and lb = +∞). **Correct; three additions (R7).**

## 2. Repairs required

**R1. The event of C10′ and C11 (substance).** Ŝ_ℓ contains η·ŝ, and ŝ is "the ideal table sum on the path's
weights". The two paths have different weights at the deterministic levels: with own tables
fl32(w_q − fl32(α·fl32(mv32·sig))) (q.rs 788), with combined tables the real number w_q − α·fl32(mv32·sig)
(mod.rs 1288; Proposition 1.6.8 (i)). So ŝ, Ŝ_ℓ and the interval [Ŝ_ℓ − H̄_ℓ, Ŝ_ℓ + H̄_ℓ] differ between the sweep and
the refiner by a quantity of the size of η·e_fl, and the events {q·x > Ŝ_ℓ + H̄_ℓ} of the two paths are two events,
not one. As worded ("an event that depends on (row, level, query, ω) and not on how the interval was computed";
PROPOSED-TEXT, the paragraph after Corollary 3.X.10) the claim is false, and a strict reading would cost k-NN up to
2·N·L events. The repair, which I state and prove here ([proved, unrefereed]: it is mine):

> For a row, a level and a query let F⁺ = {X_ℓ > c′·sd̄_ℓ} and F⁻ = {X_ℓ < −c′·sd̄_ℓ}, with X_ℓ = −Σ_{j∈C_ℓ} ⟨R_jΔ_j, e_j⟩
> and sd̄_ℓ² = Σ_{j∈C_ℓ} (ȳ_j t̄_j Δ̄_j)²/d_j. Under Theorem C9's hypotheses and Hypothesis D for the path's own ŝ, a row
> with q·x ≥ t left out at level ℓ with ψ ≥ 1 lies in F⁺, and a row with q·x < t′ taken in lies in F⁻. F⁺ and F⁻
> do not depend on the path, and each has probability at most δ.
>
> *Proof.* OUT gives Ŝ_ℓ + H̄_ℓ < t ≤ q·x. By C1's identity q·x − Ŝ_ℓ = D + Σ_{j∉C_ℓ} ⟨Δ_j, w_j⟩ + X_ℓ with
> |D| ≤ h_fix + η·e_fl and |⟨Δ_j, w_j⟩| ≤ ȳ_jΔ̄_j, so X_ℓ > c′·sd̄_ℓ. IN is the mirror image. X_ℓ depends on the row's
> rotated vectors and on Δ_j, and sd̄_ℓ on the stored scalars and on Δ̄_j; Δ_j and Δ̄_j come from α = `alr` and `nd`,
> which `cluster_q2w` computes the same way for both paths (q.rs 771, 783; the refiner calls it at 3556), and c′
> from `csgl`. None involves ŝ or a table. The probability is the last step of C1's proof. ∎

C10′, C11 and Proposition 3.X.11 should count these events.

**R2. C9's last paragraph.** (i) "ψ·hh(1 − 2u) ≥ … with least spare 2u": the term η·(e_fl + edet) has 2u at the
lower end and therefore 1u at the upper end (h_fix and the uncoded blocks have 2u there). Write "at least 1u".
(ii) "An underflow moves a result by at most 2⁻¹⁴⁹, in all below 10⁻⁴³": not through the square root. If ab_j² or its
product with 1/d_j underflows, var is short by up to 2⁻¹⁴⁷ and sdv by up to 2⁻⁷³·⁵ = 7.5·10⁻²³, so the random term can
be short by about 10⁻²¹. That is still far inside 2u·h_fix ≥ 4·10⁻¹³, so the conclusion stands; the figure must
change.

**R3. C2 (c): the size and range of the tan shortfall, and a condition without a probability.** Replace "short by
0.27%; the largest shortfall seen is 0.47%" and "at tan φ near 3·10⁻⁷" by what happens: below τ₀ the computed tan
can be anything down to 0, the stored value is then the table's first value (or the escape's), and failures occur
for true tan up to at least 6·10⁻⁵ at 96 positions (§3.3). The absolute error is bounded: tan²φ − tanf² ≤
2ε(1 + tan²φ), so the stored tan is short by at most √(2ε) ≈ 2 to 4·10⁻⁷ for blocks of 96 to 288 positions. No term
of the half-width covers it (the slot's unused room is about 6·10⁻⁸·‖y_j‖‖Δ_j‖/√n_j against a need of
c·3·10⁻⁷·‖y_j‖‖Δ_j‖/√d_j). A sufficient condition that the build can assert, in place of the cap sketch (ii)
([proved, unrefereed]: mine):

> If cos φ_j ≥ 10⁻⁹ and every value of the block's tan table at that rise is at least τ₀(n_j), then t̄_j ≥ tan φ_j.
>
> *Proof.* If tan φ_j ≥ τ₀, this is C2 (b). Otherwise the stored value is a table value, or an escape, which is
> taken only above every table value; either is at least τ₀ > tan φ_j. ∎

The fitted tables satisfy it with room at the index's sizes if the fit ran (uniform directions at depth 6 have
tan φ ≥ 28·τ₀ in my runs, and §3.3 gives 0.0076 at depth 8 against τ₀ ≤ 0.0008), but a group with an empty
calibration pool keeps an all-zero table (mod.rs 888, 2092–2094) and fails it. The claim should either adopt the
condition or keep (b)'s proviso and say that the failure is total, not 0.47%.

**R4. C2 (b)'s proof.** Delete "which raises tanf"; say that a computed cosine of 1 or more gives a computed tan of
0, and that the inequality holds there because tan²φ ≤ 2ε(1 + tan²φ).

**R5. The degenerate blocks (C1, C2 (d), C8, C9 (K)).** κ_j = ‖y_j‖²/⟨ō_j, y_j⟩ and φ_j are undefined when y_j = 0 or
⟨ō_j, y_j⟩ = 0, and C2 (d) assumes κ_j finite, positive and f32-representable without saying what happens otherwise.
State the cases (mod.rs 1829–1831, 1859–1873; my reading):

- y_j = 0: the encoder stores κ = 0 by escape, the estimate's term is 0 and so is the truth; set κ_j = 0 and e_j = 0
  and everything holds. (The grid search computes `base − 1` from a saturated i64::MIN; that overflows in a debug
  build. An implementation matter, noted for the owner.)
- ⟨ō_j, y_j⟩ = 0, y_j ≠ 0: κ = ‖y_j‖²/10⁻³⁰⁰ is +∞ as an f32 unless ‖y_j‖ < 1.8·10⁻¹³¹; the bounds are NaN or infinite
  on the wrong side and decide nothing. Inside the clamp event (cos φ = 0).
- κ_j above f32's range: the same. κ_j subnormal in f32 (below 10⁻³⁸): the escape's relative error exceeds u; the
  absolute error, 2⁻¹⁵⁰·|Â_j|, is inside the underflow allowance of R2.

**R6. Two hypotheses of C11 (b).** (i) ψ = 1 at every level, as (a) says and (b) does not; `knn2` uses the default
dial (q.rs 323, 4249), so this is true as built. (ii) Theorem 3.8.6 (iii)'s condition that the bounds bound "the
exact-read score bit for bit": the q·x of Hypothesis D must be the score the final read returns (`exact_value2`,
exact in f16 arithmetic by chapter 1, §1.6 "Full vectors"). That is Hypothesis D's to secure, and C11 should say it
relies on it; the same holds for S(t) in (a).

**R7. Additions to C12.** (i) Item 5 should include the f64 rounding of e_c = z̃_c − η·sig_c·val_c (a cancelling
difference, mod.rs 1751), of w_j = e/τ and of x_j, m_j (rounded products with τ): about 3ū·Σ_c|Δ_V,c·z̃_c|, some
10⁻¹⁵, inside the spare 3u·h_fix ≥ 7·10⁻¹³; the model's "y_j = R_j w_j is exact" does not cover them. (ii) The
degenerate cases of R5. (iii) "The fit ran": the uncalibrated all-zero tables of R3.

Smaller points, for the track to take or leave: C3 may say n ≤ 3,968; C4 (c) and C9 use 15.7u and 15u for the same
margin, and `t1_interval.py` tests the weaker of the two (c = ĉ/(1 + 9.4·10⁻⁷)); C8 can replace its assumption
η_κ ≤ 0.88 by the built bound 0.415.

## 3. The numerical evidence

### 3.1 The track's emulation

`flib.py`'s fused multiply–add (exact f64 product, TwoSum, round to odd, one rounding to f32) is a correct
construction for f32 operands; its self-test re-ran clean (11,122 cases). `t1_interval.py` transcribes `build_lut`,
`group_tab`, `combine_lut`, the part values, the accumulators and `rand_half` in the code's types and order; I
compared it line by line with the Rust and found no departure that matters. Its limits, none of which invalidates
it: the decoded scalars and codes are free inputs (no encoder), so C2 enters only through `t5_scalars.py`; ψ is
always 1; block sizes are 16 to 64; the real ends use a float square root with a 10⁻¹² margin and the constant
ĉ/(1 + 9.4·10⁻⁷), slightly weaker than C9's c′; the "tight" regime sets h_fix = 0, outside hypothesis (F), which only
makes the test harder. `t5_scalars.py` tests the escape value of tan for every rise, including rises where a table
value would be taken; its "escape" failures are therefore failures of the escape *function*, reachable in the build
only when the table tops out below tneed (R3). The counts are [model], as the claims say.

### 3.2 Re-runs of the track's scripts (new seeds; outputs `rerun_*.out`)

| Script | Arguments | Result |
|---|---|---|
| `flib.py` | | 11,122 cases, 0 mismatches |
| `t1_interval.py` | 300 configs, seed 9101 | 230,400 ends, 0 violations, least slack 13.7u·hh |
| `t1_interval.py noone6` | 150, seed 9102 | 115,200 ends, 19 violations |
| `t1_interval.py nofactor` | 150, seed 9102 | 115,200 ends, **0** violations (the track: 25 in 460,800 at seed 21) |
| `t2_ekw.py` | 20 trials, seed 9107, c0 = 0 | HEAD 0 of 5,760; without the factor 31 of 5,760 |
| `t3_prefix.py` | 20, seed 9106 | 5,120 rows, 0 violations, largest ratio 0.85 |
| `t4_nd.py` | 40, seed 9105 | 320 blocks, 0 violations |
| `t5_scalars.py` | 600, seed 9103 | uniform 0 of 4,402 rises; near a code point 3 of 600 (escape); clamp 600 of 600 |
| `t6_law.py` | 400,000, seed 9108 | 542 frequencies, largest deviation 2.94 standard errors |
| `t7_compare.py` | 300,000, seed 9104 | 5.4·10⁶ compares, 0 mismatches |

All reproduce. The `nofactor` mutant is rare enough under `t1` that a run a quarter of the track's size missed it;
`t2`, built for it, finds it at once.

### 3.3 My own checks (scripts `ref_lib.py`, `ref_interval.py`, `ref_scalars.py`; outputs `out_*.txt`) [model]

Written from the Rust source without `flib.py`. Every f32 operation is an exact integer computation rounded once to
nearest even (`ref_lib.rnd`); the self-test compares the operations, the quotient and the square root with a slow
definition in exact rationals: 240,000 cases, 0 mismatches.

**Theorem C9 / C10′** (`ref_interval.py`). Four blocks of 16 to 48 positions, four levels, rises of one or two bits
and sub-bit first rises, own and combined tables, weights generic and within 10⁻⁷ to 10⁻¹ of α times the centre's,
a regime with the allowances the caller controls at 0 and h_fix = 4·10⁻⁶, ψ ∈ {1, 1.5, 4}. Half the rows are encoded
by my transcription of the encoder from an exact y (the code, ȳ, t̄, κ̂ on grids or by escape, and the true κ as an
exact rational); the other half take random or adversarial codes with free scalars and κ at its worse end. Δ̄_j is
the smallest f32 at or above ‖Δ_j‖. The test is the theorem's: lb ≤ Ŝ − H̄ and ub ≥ Ŝ + ψ·H̄ with c′ = ĉ/(1 + 15u),
decided as G ≥ 0 and G² ≥ c′²·V in rationals.

| Arithmetic | Ends | Violations | Least slack, u·hh |
|---|---|---|---|
| HEAD (seeds 101–104, 4,000 configurations each) | 2,048,000 | **0** | 12.0 |
| final factor 1 (`noone6`) | 192,000 | 1,005 | −7.2 |
| no 16u term in h0 (`noh16`) | 192,000 | 3,547 | |
| e_w,j = 0 (`ewj0`) | 192,000 | 212 | |
| slot without (1 + dκ_j) (`nofactor`) | 192,000 | 0 | 13.7 |
| dk_j = dκ_j (`nodk16`) | 192,000 | 0 | 13.7 |

In the same HEAD runs, checked exactly: hypothesis (T) never failed (largest |Â_j − ⟨W_j, ō_j⟩|/e_tab,j = 0.913),
hypothesis (W) never failed (largest ratio to e_w,j 0.16 against the 0.76 allowed); and over 128,000 encoded rows and
1,240,688 rises, ȳ_j < ‖y_j‖ 0 times, t̄_j < tan φ_j 0 times, κ̂_j outside η_κ,j 0 times. My check does not reproduce
the `nofactor` violation: my tables use at most 0.91 of e_tab, and the shortfall needs nearly all of it. I accept
C8 (c) on its algebra and on the re-run of `t2_ekw.py`.

**The tan φ counterexamples** (`ref_scalars.py`, seeds 2026 and 2027, 3,000 rows per part each).

- *The track's input* (16 positions, depth 6, hex doubles of `t5_scalars.out`): my encoder gives computed tan
  3.0356·10⁻⁷, escape value 3.0387892·10⁻⁷, true tan (exact rational) 3.0469550·10⁻⁷: stored below true by 0.268%.
  The track's figures, digit for digit.
- *Near a point of the code* (blocks of 16, 32, 96; depths 4, 6, 8; my own construction): the stored tan is below
  the true one in 168 and 151 of 3,000 rows with an all-zero table (the escape path), and in 782 and 779 with the
  tightest table a fit could hold (first value just above tanf·(1 + 10⁻⁷)). In 14 and 17 rows the computed tan is
  exactly 0 while the true one is about 2·10⁻⁸: a shortfall of 100%. The largest true tan among the failures is
  4.8·10⁻⁵ and 6.2·10⁻⁵, both at 96 positions (0.19 and 0.24 of τ₀). No failure has true tan ≥ τ₀, as C2 (b)
  says. With a table whose first value is τ₀: 0 failures in 6,000 rows (R3's condition).
- *The clamp* (16 coded positions carrying 10⁻¹³ to 10⁻⁹ of ‖y‖): cos φ < 10⁻⁹ and stored tan below the true one in
  3,000 of 3,000, twice; the stored value is as little as 1.1·10⁻⁵ of the true one.
- *Uniform directions* (96 to 288 positions, a sub-bit rise and depths 1, 2, 4, 6): 3,000 rises, 0 failures of any
  scalar; least true tan 28·τ₀.

**C3** (same script, part E): `dot32` in both lane layouts, n = 768, the four block sizes, x_j generic, within 10⁻⁹
to 10⁻¹ of α·m_j, and with coordinates spread over four decades: 480 blocks, Δ̄_j < ‖Δ_j‖ 0 times, least
Δ̄_j/‖Δ_j‖ − 1 = 4.4·10⁻⁷, largest ratio 3·10⁶ (the width cost the claim reports).

## 4. PROPOSED-TEXT.md

**Faithful to the claims?** Yes, with the claims' defects carried over and three of its own.

- The paragraph after Corollary 3.X.10 ("The real interval of a (row, level) does not depend on how the level was
  computed … so they are one event") is R1's error; replace it by R1's statement, and let Proposition 3.X.11 count
  F⁺ and F⁻.
- Theorem 3.X.8's proof carries R2's two figures ("at least 2u to spare", "2⁻¹⁴⁹").
- Lemma 3.X.2 (b)'s proof carries R4's sentence; its Measured line and Open item B6 carry R3's understatement
  ("by up to 0.47%, at tan φ near 3·10⁻⁷"; B6's "below about 10⁻³" is the right range for the proof, and the
  failures I see stop at 0.24·τ₀).
- Own to the text: Lemma 3.X.2 (c) and Lemma 3.X.7 drop the claims' proviso that κ_j is finite, positive and
  representable (R5). Lemma 3.X.7 states η_κ,j ≤ 0.88 as a hypothesis; the built bound can be given instead.
  Proposition 3.X.11 (b) needs R6's two hypotheses.

**Tags.** Right in the main: every new result is [proved, unrefereed], the first-order counts say so, Hypothesis D
and Proposition 1.6.8 (ii) keep chapter 1's tags, the emulation counts are [model]. Three corrections.
(i) "Under the model both conditions fail with probability below 10⁻⁵⁰" (after Lemma 3.X.2) is untagged and joins a
[computed] figure with a [sketch] one; tag each, or drop the sentence for R3's condition. (ii) Lemma 3.X.4 carries
two tags in one statement; the README gives a statement one tag, so split it into the integer case (proved) and the
f32 case (sketch). (iii) Lemma 3.X.5 should be split the same way, or say in its tag line, as it does, that the
combined case is conditional; as one statement it cannot become refereed while 1.6.8 (ii) is not.

**House style.** The section opens with its question and its plan, defines before use, gives full proofs, keeps the
history out of the main text and puts sources, code references and counts in the three blocks; British spelling
throughout. Points to fix: (i) the proof of Theorem 3.X.8 uses T for the sum of the half-width's deterministic
terms, while T(a; x) is chapter 0's tail and appears in Proposition 3.X.1 of the same section; rename it.
(ii) A*_j and Â_j sit next to chapter 0's A_j = ‖y_j‖·tan φ_j, a different object; D is chapter 0's level weights
and is used here for the prefix's remainder; e_j is chapter 1's coding error of a level and here the error in
rotated coordinates. Each needs a line in B8's symbol list saying so, or another letter. (iii) The block
*Measured* holds no measurement; the README allows a model's figure there under its own tag, and the block's
opening tag does that, so it may stay, but its first sentence should say "by emulation, not on the binary" before
the figures rather than inside the tag. (iv) "As built (the code at HEAD `91f0520`…)": the code is the same at the
present HEAD; say so once. Part B's replacements are accurate against the chapter as I read it (B3, B4, B6, B7
against §3.3, Open and Editor's query 21); B5's "checked against the code" I can confirm for mod.rs 2046–2064,
tail.rs 205–230 and `select_knn`.

## 5. Can the work enter chapter 3?

Yes, after R1 to R7, as a new section of Part I, in the model and under Hypothesis D as the text says.

- **May carry [proved, refereed] once the track has made the repairs** (I checked each proof line by line, recounted
  the roundings, and attacked it with my own code; the repairs to these are corrections of a remark or a figure and
  do not touch the statements): C1 (Proposition 3.X.1) with R5's convention; C2 (a), (b), (d) (Lemma 3.X.2) with R4
  and R5; C3 (Lemma 3.X.3); C4's arithmetic; C5 (a) (Lemma 3.X.4, integer case); C6 for own tables (Lemma 3.X.5, own
  tables); C7 (Lemma 3.X.6); C8 (Lemma 3.X.7); C9 (Theorem 3.X.8) with R2; C10 (Lemma 3.X.9); the two implications of
  C10′ (Corollary 3.X.10, first paragraph). Those counted to first order in u keep that qualification in the tag.
- **Stay [proved, unrefereed]:** R1's statement and R3's condition, which are mine, and with them C11
  (Proposition 3.X.11) as restated on F⁺ and F⁻, until someone other than me has read them; C6 for combined tables,
  until Proposition 1.6.8 (ii) is refereed.
- **Stay [sketch: gap named]:** C5 (b); the cap bound of C2 (ii).
- **Stay as named conditions with breaking inputs:** cos φ_j ≥ 10⁻⁹, and tan φ_j ≥ τ₀ unless R3's table condition is
  asserted at build.

The chain as a whole therefore reads, after the repairs: refereed from the stored scalars to the compares on the
path with own tables and integer deterministic levels' hand-over; conditional on chapter 1 (Hypothesis D, Lemma
1.6.1's built δ, Proposition 1.6.8 (ii)) where the claims say so; and unrefereed in the count of events until R1's
restatement has had a reader.

## Files in this directory

| File | What |
|---|---|
| `ref_lib.py`, `out_lib_selftest.txt` | my f32 arithmetic in exact integers, the encoder and the tables, transcribed from the Rust; self-test |
| `ref_interval.py`, `out_interval_head_seed101..104.txt`, `out_interval_mut_*_seed201.txt` | Theorem C9 / C10′, hypotheses (T), (W), (K), C2 on encoded rows; mutants |
| `ref_scalars.py`, `out_scalars_seed2026.txt`, `out_scalars_seed2027.txt` | the tan φ counterexamples, C2, C3 |
| `rerun_*.out`, `rerun_t1_head_seed9101.time` | the track's scripts re-run with new seeds |
