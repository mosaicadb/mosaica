# Referee's report 1 on `soundness-rand/open` (claims O1–O8, `CODE-REPAIR.md`, `PROPOSED-TEXT.md`)

24 November 2026. Independent referee; no part in the track. Read: `theory/README.md`; chapter 3, §3.1–§3.2;
`../../CLAIMS.md` C0, C1, C2, C5, C7, C9 and `../../referee/referee-1.md` as far as the claims lean on them;
`CLAIMS.md`, `NOTEBOOK.md`, `CODE-REPAIR.md`, `PROPOSED-TEXT.md`, `o1_tan.py`, `o1_i64.rs` in full, the other scripts'
outputs and the parts of `o3_overflow.py` that set the stored scalars; and the code: `mod.rs` 215–232, 360–450,
640–660, 814–826, 886–889, 1082–1084, 1182–1207, 1655–1672, 1735–1885, 1900–1957, 2085–2140; `q.rs` 770–790,
1385–1497, 1690–1712, 1912–2120, 4285–4320; `kern.rs` 25–94, 826–912, 940–1045; `util.rs` 290–377; `store.rs`
270–280, 520–530, 1150–1175; `derive.rs` 10–20; `build.rs`.

The code under `crates/` is identical at `91f0520`, `52736f1` (the claims' commit) and the commit I started from,
`126e94a` (`git diff --stat` empty), so the claims' line numbers hold. Nothing outside this directory was edited,
nothing under `crates/` was touched, nothing was committed by me. (Two commits by other sessions, `cc7b28b` and
`d34cf30`, appeared during the work; neither changes `crates/`, and one swept some of this directory's files in as
they then stood.) Rust was compiled only in scratch copies outside the repository.

Statements marked **[mine]** below are the referee's own and are [proved, unrefereed] by the rule of `README.md`.

## Summary

**The repair is sound and its proof is right.** I checked the proof of O4 line by line and recounted its roundings
((3m + 11)·2⁻⁵³ against the (3m + 16) claimed). My own transcription of the encoder found **0 regular rises with the
need below the true tan φ in 86,668** (two seeds, exact rationals), 0 with ⟨ō, y⟩ ≤ 0, 0 with κ outside f32's normal
range, on populations built to break it. The four counterexamples at HEAD are real; the fourth (the stale code) I
confirmed on the Rust itself.

**The diff is ready in the sense that matters first:** it applies to `mod.rs` at HEAD with no offset, the patched
crate compiles with no warning, the crate's tests give the same results patched and unpatched, and on three fitted
indexes of 6,000 rows the patched build writes **the same index bit for bit** (`out_rust_checks.txt`). None of this
had been done by the track.

**One statement is wrong: O7 (d)**, and with it the sentence that the overflow "cannot be removed by the encoder".
The row of (d) was computed with a stored tan of exactly 0, which the repaired encoder cannot store. With any value
it can store through an escape (at least 2⁻⁴⁰) or a fitted table, the half-width of that row is +∞ and nothing is
decided. (d) holds only for a tan table with an entry below 1.8·10⁻¹⁹. O7 (a), (b), (c) stand.

**Six repairs of wording or of small gaps** (R1–R6 below), none of which changes a conclusion other than O7 (d).

Verdicts: **O1 correct** (repair R4: a remark's arithmetic); **O2 correct** (R4: one remark overstated); **O3
correct** (R3: one sub-case does not exist; the script does not simulate the fourth case); **O4 correct** (R2: two
lines of the proof to complete); **O5 correct**; **O6 correct** to first order, on the two counts it names; **O7
(a)–(c) correct with a repair, (d) wrong** (R1); **O8 correct** (R5: the lemma's stated range).

## 1. Verdict per claim

### O1. The clamp event — correct

*Against the code.* `rand_encode` returns the cell centre, with the sign of y_p and magnitude in [2⁻ᵈ, 1 − 2⁻ᵈ]; the
value of a code cut to its first d bits has the same sign and range (checked for every cell and every pair of
depths in `ref_enc.py`'s self-test). `bits_of` and `rate_depth` give a part-block rise depth 1 on a multiple of 16
positions (or the whole block), and a rate of 1 or more one depth on every position (mod.rs:648–654,
derive.rs:13–20). So a rise is either part-block at depth 1 or whole-block, as the claim says.

*Proof.* cos φ ≥ r_D·‖y_K‖/(√k′·‖y‖), the Beta law and the bound on I_x are right, including the factor
max(1, (1 − x)^(b−1)), which is needed when m − k′ = 1.

*Numbers* (`ref_prob.py`, `out_prob.txt`; my code, 8,325,240 pairs). The largest bound is 10⁻⁷³·⁹⁸⁴⁹ = **1.035·10⁻⁷⁴**
at (m, k′) = (4,096, 16): "at most 1.05·10⁻⁷⁴" is true (the 1.05 comes from rounding the exponent to −73.98). With
r = 1: 10⁻¹¹²·⁴⁹ = 3.2·10⁻¹¹³, so "at most 10⁻¹¹²" is true. The exact I_x(8, 2,040) by quadrature agrees with the
bound to four decimals of the exponent. Table values at m = 96, 288, 1,024, 4,096 agree to the digit printed.
Closed form k′ = 2: 2,280 cases, bound never below. Simulation: {cos φ < c} never outside {‖y_K‖²/‖y‖² < k′c²} in
6·10⁶ directions; the Beta event's frequency is 0.28 to 0.66 of the bound.

*Repairs* (R4). (i) The remark and the notebook say the exact r₈ = 1/255 "moves 10⁻⁷⁴·⁰ to 10⁻⁷³·⁹⁸". It is the other
way: r = 2⁻⁸ gives 10⁻⁷³·⁹⁶ = 1.10·10⁻⁷⁴ and r = 1/255 gives 1.035·10⁻⁷⁴. The parent's "below 10⁻⁷⁴" was a rounding of
10⁻⁷³·⁹⁶ and was false for either r; O1's 1.05·10⁻⁷⁴ is the figure to use. (ii) "The event the code tests lies in
{cos φ < 10⁻⁹·(1 + 10⁻⁶)}" needs the 10⁻³⁰⁰ in the denominator to be negligible, that is √c̃n·yn ≥ 10⁻²⁹⁰ or so. It
holds in the repair's range of ‖y‖; say so. (Checked in `ref_tan.py`: no rise that the cosine test made degenerate, with ‖y‖ in
range, had an exact cosine at or above 10⁻⁹·(1 + 10⁻⁶).) (iii) A part-block rise codes at least 16 positions only if ⌊r·n_j⌋ ≥ 1;
`bits_of` returns 0 positions otherwise. I did not check that `derive::design` never emits such a rate; under the
repair such a rise would be degenerate for every row.

### O2. The small-tan event — correct

*Proof.* The decoded vector at a rise is one of at most 2^B vectors whatever the scale; the cap measure and its bound
by sin^(m−1)θ/((m − 1)·cos θ) are right; the normaliser W_m is right.

*Numbers.* Mine agree with every entry of the table; at m = 96, depth 8: 10⁻⁸⁶·²⁴, so "below 10⁻⁸⁶" is true. The
exact union of 2^(8m) caps by quadrature gives the same exponents to 0.01. The cap bound is never below the measure
(49 cases). Depth-1 simulation: 87,926 against 87,778 expected (m = 6), 7,546 against 7,530 (m = 8), 1,496 against
1,577 (m = 10, 2.0 standard errors low; the track's run had 1,557).

*Repair* (R4). Remark (i) says the parent's 10^(3 − 0.59·n_j) "is not a bound at n_j = 4,096". What is shown is that
the union of caps does not give it there (10⁻⁴⁵⁹ against 10⁻²⁴¹⁴). Whether the probability exceeds 10⁻²⁴¹⁴ is not
shown. Say "is not what the union of caps gives".

### O3. Four failures at HEAD — correct, all four reproduced

`ref_tan.py` (my transcription `ref_enc.py`, written from the Rust; two seeds, 3,000 items each; "stored" is the
escape's value with no table; "need" is tneed, the tightest table a fit could hold) [model]:

| case | rises | stored < true | need < true | computed tan = 0, true > 0 |
|---|---|---|---|---|
| 1, the clamp (16 coded positions carry 10⁻¹³…10⁻⁹ of ‖y‖) | 3,000 / 3,000 | 2,996 / 2,998 | 2,997 / 2,998 | |
| 2, within 10⁻¹⁷…10⁻⁷ of a code point (16, 64, 96 positions; depths 4, 6, 8) | 2,060 / 2,046 | 648 / 632 | 1,292 / 1,276 | 1,188 / 1,161 |
| 2, within 10⁻⁷…10⁻² | 940 / 954 | 2 / 3 | 184 / 200 | 0 |
| 3, ‖y‖ = 10⁻³⁰⁰…10⁻¹⁶⁵ | 6,000 / 6,000 | 6,000 / 6,000 | 6,000 / 6,000 | 6,000 / 6,000 |
| 4, the stale code (state kept from the previous row, as the Rust does) | 6,000 / 6,000 | 4,446 / 4,547 | 4,446 / 4,547 | |

The largest true tan among case 2's failures is 0.18·τ₀ and 0.21·τ₀: none at or above τ₀, as C2 (b) says. In case 4
every failing rise has ⟨ō, y⟩ ≤ 0 for the stored code: no κ exists, and a finite tan is stored.

*Case 4 on the Rust itself* (`stale_head.rs`, `stale_repaired.rs`, `out_stale_rs.txt`: mod.rs:369–445 copied
verbatim with a driver). At HEAD, a row whose part-block positions are 0 and whose norm is 5.5·10⁴ leaves `out` and
`dc` exactly as the previous row left them. With the diff it gets its own code and sums.

*Repairs* (R3). (i) "The objective is … NaN when ‖y‖² overflows" is false in Rust: `f64::max` drops a NaN operand,
so (∞ − ∞).max(10⁻³⁰⁰) = 10⁻³⁰⁰ and a scale is taken (checked in the same program). The stale code has one cause,
the +∞. The Python scripts use Python's `max`, which keeps the NaN; the classes are unaffected, because such a row
is degenerate either way. The sentence recurs in `CODE-REPAIR.md` and in `PROPOSED-TEXT.md` item 5. (ii) `o1_tan.py`
does not simulate case 4: it counts the trigger (66 rows) and then uses the first scale's code for HEAD too. The
failure was by reading; it is now measured (table above) and seen in the Rust. (iii) `CODE-REPAIR.md` says "‖y‖ below
10⁻¹⁵⁴: the computed tan is 0". Exactly 0 needs every |y_p| below 2⁻⁵³⁷ (2·10⁻¹⁶², as `CLAIMS.md` says); between the
two ‖y‖² is subnormal and the computed tan is wrong but not 0. (iv) The population "cos at 1e-9 +- 1e-15" is drawn
within 10⁻⁶; `CLAIMS.md` has it right, the script's label and `CODE-REPAIR.md` do not.

The i64 observation is right (I did not recompile `o1_i64.rs`; its output is what Rust's saturating cast and
wrapping subtraction give).

### O4. The repair — correct

*Identity (1).* ‖κ(1 + θ)ō − y‖² = ‖y‖²·[(1 + θ)²·tan²φ + θ²], which equals the track's form. So
‖κ′ō − y‖ ≥ ‖y‖·tan φ·(1 − |θ|).

*The computed κ.* γ_m on each sum (terms of one sign: a wrong-signed term needs y_p/(λ·rms) to underflow to −0 and is
below 2⁻¹⁰⁰⁰ of ⟨ō, y⟩), then the root (counted twice, since yn is squared), the square and the quotient:
|θ| ≤ (2m + 4)·2⁻⁵³. Agreed. A regular rise has dot̃ ≥ 10⁻⁹·√c̃n·yn ≥ 4·10⁻⁴² > 10⁻³⁰⁰, so the repaired
`yn² / dot` is HEAD's `yn² / dot.max(1e-300)` bit for bit (checked: 0 differences in 86,668).

*The computed tan.* One rounding per fused operation; (1 − ū)^(m+2) on the sum of squares; one for the root, one
for the quotient; yn high by at most (m/2 + 1)·ū. In all tanf ≥ tan φ·(1 − (3m + 9)·ū), then two roundings in tneed:
(3m + 11)·ū against the claimed (3m + 16)·ū. The claim is safe.

*Ranges.* κ ≤ 10²⁵·10⁹·256 = 2.56·10³⁶ and κ ≥ 10⁻³⁰/√m: normal f32 magnitudes for m ≤ 10⁸. Nothing overflows in f64.

*The code is the row's own.* With `li == 0 ||` the buffers are written in every call, and a later scale replaces the
first only if its objective is smaller, as at HEAD. For a finite objective the choice is HEAD's (the first scale
was already taken, since any finite number is below +∞). Checked: the sums handed on equal the sums recomputed from
the stored code in all 246,480 rises.

*The stored value.* A table value is taken only if it is at least tneed; the escape is raised until it is;
`roundup_abs(+∞)` returns +∞ and both loops stop. The assertion at mod.rs:1855 holds in all three classes.

*Repairs* (R2). (i) The underflow paragraph says the lost amount "is the constant added to tneed". For tanf above
about 10⁻⁸⁴ the addition of 10⁻¹⁰⁰ is absorbed by rounding and adds nothing. The proof needs both cases: if
tanf ≥ 10⁻⁸⁴ the loss (at most 4.4·10⁻¹²⁸ at m = 10⁸) is below 10⁻⁴⁰ of tanf and inside the factor 1 + 10⁻⁷; if
tanf < 10⁻⁸⁴ the constant survives the addition and exceeds the loss. The conclusion stands. (ii) "Stored ȳ_j > 0
always (a grid value or an escape at least 2⁻⁶⁰)" (in O5) is true but the reason given covers the escape only. A grid
code is computed from max(yn, 10⁻³⁰)/pr and only raised, so a grid value is at least about 10⁻³⁰; pr = 0 sends the
code to the escape.

*The constant is needed* [mine; measured on my transcription]. The track "found nothing" without the 10⁻¹⁰⁰. A
block that sits exactly on a depth-1 code in 16 positions, with the other 16 at 10⁻²⁰⁰ to 10⁻¹⁶⁵ and ‖y‖ = 3·10⁻³⁰,
has every squared residual underflow: without the constant the need is 0 and the true tan is about 10⁻¹³⁵, in
**3,000 of 3,000** rows (both seeds). With it, 0. The stored value is affected only where a table holds a value
below the true tan, that is an uncalibrated table of zeros.

*Mutant without the fused operation:* need below the true tan in 1,425 and 1,389 rises (the track: 565 of 3,000 in
its population). The fused operation is necessary.

### O5. An infinite scale decides nothing — correct

Each step of q.rs:1437–1496 checked with t̄ = +∞, κ̂ = 0: ab is +∞ (or NaN if ȳ or Δ̄ is 0), var stays +∞ or NaN
through the sums and is stored so for the later levels, hh is +∞ or NaN, lb is −∞ or NaN, ub is +∞ or NaN; both
compares are ordered. In f32 (`ref_overflow.py`): lb = −∞, ub = +∞; with Δ̄_j = 0, NaN and NaN. The verify counters
(q.rs:1971–1994) and the interval output take these values without harm. `select_knn` intersects a refined interval
with `f64::max`/`f64::min` (q.rs:4315, not 4305–4310), which drop a NaN, so the panic of q.rs:4293 needs a NaN in a
candidate's first interval. `nd` is read only at q.rs:1446, 1477 and 2017, so optional change A is safe there.

### O6. The f32 prefix with combined tables — correct to first order

*Against the code.* The allowance is the claim's formula (kern.rs:851, 1024–1026, 1037, 90). The group's chain is at
most four fused operations; the combine is one fused operation on Tq, the centre's u16 entry and fl(α·σ_m); the
shift, the product with fl(1/sc) and the nearest integer follow; the minimum is the exact minimum of the computed
values; `off` is cast once; pv is one fused operation and adet one rounded sum per level (q.rs:1926, 1940).

*Proof.* Step 1's bound and its list of unused terms: agreed term by term. Step 2: the coefficient of |X_ℓ| is its
own rounding plus the later sums it enters, at most 6. |X_ℓ| ≤ ΣT_u + 4u·Σs_u + |α|·Σs^m_u + err: agreed. Step 3:
T_u ≤ s_u·(1 + 4u) always; 6u·ΣT_u takes the unused 4u·ΣT_u and 2u of the unused 4u·Σs_u. No lower bound on T_u is
used, so no property of signs. The claim's dependence on the centre's own-table count (15 of 48 + 2n_p) and on
Proposition 1.6.8 (ii) is stated and stays.

*My count* (`ref_prefix.py`, `out_prefix_seed77.txt`; own transcription of `group_tab`, `build_lut`, `centre_tab`,
`combine_lut` and the accumulation; fused operations exact and rounded once; field tables of both signs, one sign,
one sign and nearly constant, mixed; three weight regimes) [model]: **0 violations of |adet − ŝ| ≤ edet in 57,600
rows** (2,400 configurations, 345,600 (row, level)); 0 cases of T_u > s_u·(1 + 4u); 0 of Step 1's bound exceeded; 0
of either inequality of Step 2. The proof's ledger evaluated with each configuration's numbers (Step 1's need plus
6u·(ΣT + |α|Σs^m + err), against the f32 sum edet): never short in 2,400, smallest spare 4.9u·Σs_u (the claim: at
least 2u·Σs_u). In the 600 configurations with nearly constant tables the grid terms are under 5% of edet, so the
float terms carry the allowance; the largest |adet − ŝ|/edet there is 0.06.

### O7. Overflow — (a), (b), (c) correct with a repair; (d) wrong

(a) Right, with one line to add (R1 (i)): the proof treats the five terms as finite. They are, when hh is finite:
an infinite c0 makes h0 infinite (16u·(|alrmr| + |sa|) ≥ 16u·|c0|), and an infinite eb_j makes dk_j·|eb_j| infinite.

(b) Right. 1.5·10¹⁰·4/3.4·10³⁸ = 1.8·10⁻²⁸ and 1.5·10¹⁰/1.27·10³⁰ = 1.2·10⁻²⁰; (1.05·10⁻⁷⁴)² = 1.1·10⁻¹⁴⁸.

(c) Right as a sufficient condition. (M) is not free of the angle as stated: κ̂_j·ekw_j contains
κ̂_j = ‖y_j‖/(‖ō_j‖cos φ_j). For a regular rise κ̂_j ≤ 3.9·10¹¹·‖y_j‖, so a condition on magnitudes can replace it.

(d) **Wrong as stated.** `o3_overflow.py` line 51 stores t̄ = fl32(tan·(1 + 10⁻⁷)), which is 0 for a block on a code
point. The repaired encoder cannot store 0: the need is 10⁻¹⁰⁰, and the stored value is the first table value at
least that, or the escape, at least 2⁻⁴⁰ = 9.1·10⁻¹³ (`roundup_abs(.., 20, −40)`). For the row of (d), in f32
(`ref_overflow.py`, `out_overflow.txt`):

| stored tan | e | hh | outcome |
|---|---|---|---|
| 0 (the track's) | +∞ | 4.0·10³² | lb = +∞: a decision |
| 9.1·10⁻¹³ (the escape) | +∞ | +∞ | no decision |
| 0.01 (a fitted table's first value) | +∞ | +∞ | no decision |
| 10⁻¹⁸ | +∞ | +∞ | no decision |
| 10⁻¹⁹, 10⁻³⁰ (a table with such an entry) | +∞ | 4.0·10³² | lb = +∞: a decision |

So (d) is true only for a tan table with an entry below 2⁶⁴/(ȳ_jΔ̄_j) = 1.8·10⁻¹⁹. The same defect is in Part 2:
its 1,295 "decisions at an overflow" under the repair come from rows stored with tan = 0 and must be re-run with the
values the encoder stores. The sentence "it cannot be removed by the encoder, because (d) has an exact code" is
wrong, and so is the matching sentence of `PROPOSED-TEXT.md` item 4.

*What is true instead* [mine; proved, unrefereed]. Let every stored t̄_j at a regular coded block be at least
t_min > 0. If hh is finite then ȳ_j·t̄_j·Δ̄_j < 2⁶⁴ (as in (c)), so ‖y_j‖‖Δ_j‖ < 2⁶⁴/t_min and
‖y_j‖‖Δ_j‖·tan φ_j < 2⁶⁴, whence ‖y_j‖‖Δ_j‖/cos φ_j ≤ ‖y_j‖‖Δ_j‖·(1 + tan φ_j) < 2⁶⁴·(1 + 1/t_min). With t_min = 2⁻⁴⁰
this is 2.03·10³¹, four such terms with η_κ ≤ ½ sum to 1.3·10³², and no decision at an overflow occurs while
|c0| + Σ_j κ̂_j·ekw_j ≤ 3·10³⁸: the condition on ‖y_j‖‖Δ_j‖ drops out of (M). In f32 the half-width is finite only up
to ȳ_jΔ̄_j = 2.0·10³¹ at t̄ = 2⁻⁴⁰ (`out_overflow.txt`). An escape always has t̄ ≥ 2⁻⁴⁰. A table value has it if the
build asserts that every table value is 0 or at least 2⁻⁴⁰, or if the diff's `+ 1e-100` is replaced by
`.max(2f64.powi(-40))`, which also covers the underflow (when tanf·(1 + 10⁻⁷) is below 2⁻⁴⁰, so is tan φ: the
factor's margin there, 6·10⁻²⁰, exceeds the loss of 10⁻¹²⁷). This is a suggestion for the track to check, not a required change.

### O8. The rotation in floating point — correct

*Lemma O8.1.* The bracket is (4n + 5)·ū plus terms below (4n + 2)·ū·2⁻¹⁸: within (4n + 6)·ū for n ≤ 6·10⁴. The lemma
states it for n·ū ≤ 2⁻²⁰ (n up to 8·10⁹), where it fails; Claim O8 uses m ≤ 4,096, where it holds (R5).

*(a)–(d).* The recursion, Σ(4n + 6) = 2m² + 8m, the singular-value step, the product bound for any order of
summation, the three terms of D_j and their bounds are right. The cover: C9's Step 1 replaces 0.76·e_w by
(1 − 11u)·e_w and nothing else claims the difference (I read C9 through its Step 5); C7 already counts the query's
own f64 products. Arithmetic recomputed (`ref_rot.py`, `out_rot.txt`): ε_Q = 2.09·10⁻¹¹, 4.25·10⁻¹¹, 2.37·10⁻¹⁰,
3.17·10⁻¹⁰; √m·(3ε_Q + 2ε_P) = 0.010u, 0.024u, 0.19u, 0.27u; the conditions hold up to m = 438 and m = 636 (the claim
says 430 and 620, on the safe side) and ε₁ ≤ 1.4·10⁻⁷ up to m = 3,318 (the claim: 3,000).

*My transcription of `haar_rotation`* (left-to-right sums, Gaussian input from numpy, 80-bit reference; 8
matrices, m = 16 to 288): ‖R̃ᵀR̃ − I‖₂ = 1.5·10⁻¹⁵ to 1.0·10⁻¹⁴, at most 3.4·10⁻³ of the bound (1.6·10⁻⁵ at m = 288);
the product error at most 0.034 of γ_m‖R̃‖_F‖x‖ in 400 products [model]. The track's "5 to 9·10⁻¹⁵" is confirmed. I
did not test the lemma step by step or the identity (c) numerically.

What O8 leaves open (the law under rounding, E[2^Q]) is stated by the track and stays open.

## 2. Repairs required

**R1 (O7).** (i) Add to (a): an infinite c0 or eb_j makes hh infinite. (ii) Withdraw (d) as stated, or restate it
for a tan table with an entry below 1.8·10⁻¹⁹. (iii) Withdraw "cannot be removed by the encoder"; the statement
marked [mine] above is offered in its place, to be checked. (iv) Re-run `o3_overflow.py` Part 2 and the last line of
Part 1 with the encoder's stored values (need 10⁻¹⁰⁰, escape floor 2⁻⁴⁰, a table). (v) Say that (M) involves φ_j
through κ̂_j in the slot. (vi) Change the outcome paragraph, item 3, and `PROPOSED-TEXT.md` item 4 to match.

**R2 (O4).** Complete the underflow paragraph with the two cases; give the reason for ȳ_j > 0 on the grid path.
Record that the constant 10⁻¹⁰⁰ is needed, with the input above.

**R3 (O3, `CODE-REPAIR.md`, `PROPOSED-TEXT.md` item 5).** Remove "or NaN when ‖y‖² overflows". State that
`o1_tan.py` counts the trigger of case 4 and does not simulate it. Correct "10⁻¹⁵⁴" and the "1e-15" label.

**R4 (O1, O2).** O1's remark and the notebook: r = 2⁻⁸ gives 1.10·10⁻⁷⁴, r = 1/255 gives 1.035·10⁻⁷⁴. State the
condition on the 10⁻³⁰⁰ for "the event the code tests". O2 remark (i): "not what the union of caps gives".

**R5 (O8).** State Lemma O8.1 for n ≤ 4,096 (it holds to 6·10⁴). In `PROPOSED-TEXT.md` item 3 the "measured 5 to
9·10⁻¹⁵" is ‖R̃ᵀR̃ − I‖₂, not ‖R̃ − R‖_F; say which.

**R6 (`CODE-REPAIR.md`).** See section 4.

## 3. The numerical evidence

All scripts are mine, written from the Rust, and do not import the track's. Counts are [model]: a transcription,
not the binary, except `out_rust_checks.txt` and `out_stale_rs.txt`, which are the Rust.

| script, output | what | result |
|---|---|---|
| `ref_prob.py`, `out_prob.txt` | O1, O2 bounds, quadrature, closed form, simulations | section 1 |
| `ref_enc.py` | the encoder's scalar path, HEAD and repaired; Rust's `max`, `clamp`, casts and left-to-right sums kept | self-test passes |
| `ref_tan.py 3000 20261`, `… 20262` | O3 at HEAD, O4 on the same and on boundary inputs | below |
| `ref_prefix.py 200 77` | O6 | section 1 |
| `ref_overflow.py` | O5, O7 (d) | section 1 |
| `ref_rot.py 5` | O8 (a), (b) and its arithmetic | section 1 |
| `stale_head.rs`, `stale_repaired.rs` | `rand_choose` verbatim, HEAD and patched | section 1, O3 |
| `out_rust_checks.txt` | the diff applied, compiled, tested, and the built indexes compared | section 4 |

**The repaired encoder** (`out_tan_seed20261.txt`, `out_tan_seed20262.txt`; 123,240 rises per seed, 18 populations):

| | seed 20261 | seed 20262 |
|---|---|---|
| zero / degenerate / regular | 1,200 / 78,674 / 43,366 | 1,200 / 78,738 / 43,302 |
| regular: need < true tan (exact) | 0 | 0 |
| regular: stored < true tan (no table; a table) | 0 | 0 |
| regular: ⟨ō, y⟩ ≤ 0 | 0 | 0 |
| regular: κ outside f32's normal range, or different from HEAD's formula | 0 | 0 |
| sums not the row's own | 0 | 0 |
| degenerate by the cosine with exact cos φ ≥ 10⁻⁹·(1 + 10⁻⁶) | 0 | 0 |
| need/tan φ − 1 where tan φ > 10⁻⁹ | 1.000·10⁻⁷ throughout | the same |

Boundary populations (counts of seed 20261): cos φ within 10⁻¹⁶…10⁻⁵ of 10⁻⁹ on either side (1,491 regular, 1,509
degenerate); ‖y‖ within 10⁻¹⁶…10⁻⁵ of 10⁻³⁰ and of 10²⁵ (6,134 / 5,866); ‖y‖ at 10⁻³²⁰ to 10³⁰⁰ including an overflowing ‖y‖² (54,000, all
degenerate); zero blocks of +0 and −0; one non-zero coordinate from 10⁻³²⁰ to 10²⁴; on a code point times an
arbitrary real factor, a few ulps off it, and the same at ‖y‖ = 3·10⁻³⁰; random depths 0 to 8 per position with
outliers, coordinates 10⁻³⁰⁰ of the rest and −0; 4,096 positions.

**What the repair changes for a regular rise** (same sums, HEAD's formula against the repair's, need above 10⁻³):
the two needs differ by at most 7.0·10⁻¹⁰ in relative terms near a code point and 1.7·10⁻¹³ on uniform directions;
in 57,214 rises neither the f32 value of the need nor the escape's value differed once.

## 4. `CODE-REPAIR.md`: is it ready for the owner?

**The diff is what the proof assumes.** `rp[pp]` is the block's chosen code, `gp.rdepth[lr][pp]` the depth
`rand_choose` used for this rise (mod.rs:1769), `y` the row's rotated f64 vector, `rand_value` the same table lookup
`rand_choose` sums. kappa, the fused residual, the root, the quotient and tneed are the operations of O4 in the
order of O4. The classes are tested as O4 defines them.

**It applies and compiles** (`out_rust_checks.txt`). `git apply --check` accepts all four hunks with no offset;
`cargo check` on the patched copy finishes with no warning. The track had not compiled it.

**Behaviour beyond the stated cases.**

- *File format:* unchanged. Escapes are raw f32 (store.rs:526–529); +∞ and 0 are hashed and written as bits;
  the finiteness check at store.rs:276 is on the calibration tables, which the diff keeps finite.
- *Stored bytes on ordinary data:* on three fitted directories (6,000 rows, 64 dimensions, six deterministic levels
  and one randomised level) the patched build's `store_hash` and `code_hash` equal HEAD's. The hash covers the plan
  with its tables, every code and scalar array and every escape's bits. These indexes hold no zero or degenerate
  rise, so this confirms the regular path only. Equality is not guaranteed in general: the regular tanf differs
  from HEAD's by rounding (10⁻¹³ typically), which can move a table value or a code by one step.
- *Tests:* the crate's library tests give the same result on the HEAD copy and the patched copy: 60 passed and 61
  failed on both as the repository stands (the 61 need the `synth4k` fixture, whose files are not in the
  repository), and 103 passed and 19 failed on both with one of the fitted directories put in the fixture's place
  (the 19 are tied to `synth4k` itself). The owner should run the real suite; `synth4k_reference_hashes` will say
  whether that index is unchanged.
- *Decisions, where the classes differ from HEAD.* (i) A zero block stores the table's first tan in place of the
  clamp's 10⁹: one escape fewer per rise, and the row is no longer widened by ȳ_j·10⁹·Δ̄_j, so it can be decided
  where HEAD left it open. That is sound (the error is 0) but it is a change in decisions that the document does
  not list. (ii) A row with cos φ < 10⁻⁹, or with ‖y_j‖ outside [10⁻³⁰, 10²⁵], is undecided at every level that uses
  the rise's scalars and goes to its exact score. (iii) A row in the stale-code case gets its own code.
- *Calibration.* The pools no longer receive the zero and degenerate rises. At HEAD they received tan = 10⁹ (or 0)
  and log₂ κ = ±∞ for them. On data with such rises the fitted tables therefore change. The document's sentence
  "the tables, the calibration … are unchanged" is true of the procedure and not of the values; say so. An empty
  pool is handled as at HEAD (mod.rs:2100, 2121).
- *Saved indexes.* `build.rs` puts every library source in the key of a saved index, so an index saved before the
  change is stale after it without further action. "Rebuild" is automatic.
- *Cost.* The workspace builds with `target-cpu=native` (`.cargo/config.toml`), so `mul_add` is one instruction.
  Without that flag it is a call into libm per position.

**Verdict.** The diff can go to the owner once the document is repaired (R6): (a) say that it was compiled and
tested by the referee, with the results above; (b) correct the three statements of R3; (c) replace "the tables, the
calibration and the query are unchanged" by the list above, including the zero block's new decisions; (d) drop or
restate the reference to O7 in optional change B ("then (M) is not needed at all" is right; the motivation from (d)
is not); (e) mention the suggestion `.max(2f64.powi(-40))` only if the track adopts and proves it. The diff itself
needs no change.

## 5. `PROPOSED-TEXT.md`

**Faithful, with four exceptions.**

1. Item 1, "at HEAD" text. The second condition is given as "every value of the block's tan table is at least
   τ₀(n_j)". C2 (b′) also requires cos φ_j ≥ 10⁻⁹; the text drops it. And "the first fails with probability …, the
   second with probability …" reads as the probabilities of the two alternative conditions, while the figures are
   those of the two halves of the first (cos φ < 10⁻⁹; tan φ < τ₀). Reword.
2. Item 2 omits the factor max(1, (1 − x)^(b−1)); as written the bound is false by a factor (1 − x)^(−1/2) when
   m − k′ = 1. Add the factor or "for m − k′ ≥ 2".
3. Item 4, "Four blocks with ‖y_j‖‖Δ_j‖ = 10³⁸ on a code point do reach it": wrong (R1).
4. Item 5, "or ‖y‖² overflowing": wrong (R3). Item 3: R5.

Item 6 (the replacement for C5 (b)) is faithful to O6; add that it rests on the centre's own-table count as well as
on Proposition 1.6.8 (ii).

**Tags.** Every statement is offered as [proved, unrefereed], which is right for the track's text. After this report
O1, O2, O4, O5, O6, O7 (a)–(c) and O8 can carry [proved, refereed] once the repairs are made, with these limits:
O6 and item 6 stay conditional on the two unrefereed counts they name; the probabilities are [computed] in the
model; counts on a transcription are neither [measured] nor [model] in `README.md`'s sense (the track uses [model],
as its parent did; the chapter's editor should decide once). The statement I offer under O7 is [proved, unrefereed].

**House style.**

- Items 1 and 2 describe a build that does not exist until the owner applies the diff. They cannot enter an *As
  built* block before that; the "at HEAD" text is the one that can.
- Item 1's last paragraph ("The formula it replaces …") is the history of a statement. It belongs in *Status and
  sources*, not in the main text.
- Item 3 replaces a sentence of §3.2's fourth condition, which is sourced to two earlier referees, by an account of
  `haar_rotation`. The condition should stay as the sources give it; the new material is an *As built* block of
  §3.2, and the fact that no term of the built width is named for D_j belongs under Editor's queries.
- The text adds symbols (r_D, k′, K, τ₀, W_m, B, ε_Q, ε_P, D_j, the three classes) without the entries for the
  chapter's symbol table that `README.md` requires.
- Spelling and sentence length are in the house style.

## 6. Can the claims enter chapter 3, and can the repair go to the owner?

**The claims.** Yes for O1, O2, O3, O5, O6 and O8 after R3–R5, as [proved, refereed] with the limits of section 5
(O3 as [refuted] statements about HEAD, by way of Editor's queries). Yes for O4 after R2, but only as a statement
about the repaired encoder, to enter when the diff is in the code. O7 (a)–(c) yes after R1; **O7 (d) and the
sentence drawn from it must not enter.** `PROPOSED-TEXT.md` needs the four corrections and the re-layout of section
5 before an editor takes it.

**The code repair.** Yes: the diff is correct, applies, compiles and changed no stored bit on three ordinary
indexes. `CODE-REPAIR.md` needs R6 first, so that the owner is told what was verified and what changes for zero and
degenerate rises. Not verified by anyone: a build on real data with the repository's own fixture and flags, and an
index that actually contains a degenerate rise queried end to end.

## Files in this directory

| File | What |
|---|---|
| `referee-1.md` | this report |
| `ref_enc.py` | the encoder's scalar path at HEAD and repaired, with Rust's semantics |
| `ref_tan.py`, `out_tan_seed20261.txt`, `out_tan_seed20262.txt` | O3, O4 |
| `ref_prob.py`, `out_prob.txt` | O1, O2 |
| `ref_prefix.py`, `out_prefix_seed77.txt` | O6 |
| `ref_overflow.py`, `out_overflow.txt` | O5, O7 (d) |
| `ref_rot.py`, `out_rot.txt` | O8 |
| `stale_head.rs`, `stale_repaired.rs`, `out_stale_rs.txt` | `rand_choose` verbatim, compiled outside the repository |
| `out_rust_checks.txt` | the diff applied, compiled and tested in scratch copies; the built indexes' hashes |
