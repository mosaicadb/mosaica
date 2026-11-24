# The four open items of `soundness-rand`: claims

Track `soundness-rand/open`, 24 November 2026. It closes the four items that `../CLAIMS.md` (claims C0–C12) left
open. Code read at HEAD `52736f1`; everything under `crates/` is identical to `91f0520`, the commit `../CLAIMS.md`
cites, so its line numbers hold. Files: `crates/liminal/src/v2/mod.rs`, `q.rs`, `kern.rs`, `crates/liminal/src/util.rs`,
`index.rs`, `fit.rs`. Every proof here is the track's own and has been read by nobody else: the tag is **[proved,
unrefereed]** unless a claim says otherwise. The scripts transcribe the code's arithmetic in Python (IEEE doubles,
numpy float32, a correctly rounded fused multiply–add, exact rationals); they do not run the binary, so their counts
are [model]. Nothing outside this directory was edited, and nothing under `crates/` was changed.

## Outcome in one paragraph

1. **Stored tan φ.** The two probability bounds are proved (O1, O2): the clamp event has probability at most
   1.05·10⁻⁷⁴ per (row, block, rise) for blocks of at most 4,096 positions (10⁻¹¹² for the rises the build makes), and
   the small-tan event at most 10⁻⁸⁶ at n_j = 96, sharper than the 10⁻⁵⁴ quoted. At HEAD the statement "stored tan ≥
   true tan" fails on four kinds of input, two of them new (O3). A repair of about fifteen lines in the encoder makes it
   hold for **every** input (O4, `CODE-REPAIR.md`): tan φ is computed as ‖κō − y‖/‖y‖ with one fused operation per
   position, which does not cancel, and a rise whose code carries almost none of the block stores tan = +∞, which the
   query turns into an interval that decides nothing (O5). 0 failures in 38,079 regular rises, against 14,289 at HEAD
   on the same inputs.
2. **The f32 deterministic prefix with combined tables** closes without the sign property (O6): the earlier count
   charged the accumulation to Σ|w|·max|E|, where it should be charged to the largest table value, which the
   allowance already carries four times. The sign property cannot be proved from the code (the tree tables are data
   read from the fit's files); it holds for the tables the fit ships.
3. **Overflow** (O7). A decision at an overflow needs two terms of the estimate above 2¹⁰⁰. At HEAD that is two blocks
   in the clamp event at once. The repair of item 1 removes every case that comes from the code's angle. What is left
   is a condition on the magnitudes of the inputs (products ‖y_j‖‖Δ_j‖ near 10³⁷), which no stored scalar can remove
   and a one-line guard in the query would.
4. **The rotation in floating point** (O8). For `haar_rotation` as written, ‖R̃ − R‖_F ≤ (2m² + 8m)·√m·2⁻⁵³·(1 + 10⁻⁸)
   for an exactly orthogonal R: 3.2·10⁻¹⁰ at m = 288, against 8·10⁻¹⁵ measured. The identity of C1 then needs
   κ_j‖ō_j‖‖Δ_j‖·(3ε_Q + 2ε_P) more per coded block. The term that covers it is the unused 24% of the weights'
   allowance e_w,j (74% with combined tables): a priori for blocks of at most 430 positions (620), and for any
   block size if the build asserts a measured defect. An uncoded block is covered by the 10⁻⁷ on ȳ_j up to 3,000
   positions.

## Symbols

Those of `../CLAIMS.md`, and:

| Symbol | Meaning |
|---|---|
| ū, u | 2⁻⁵³ and 2⁻²⁴, the rounding units of f64 and f32 |
| γ_k | kū/(1 − kū): a sum of k rounded products, or k roundings in a row, moves a result by at most γ_k in relative terms |
| m, K, k′ | a block's number of positions n_j; the positions a rise codes (depth at least 1); their number |
| D | the largest depth at a rise (at most 8, mod.rs:372–385) |
| ō, φ, κ | the decoded vector of the rise (0 outside K), its angle to y, and ‖y‖²/⟨ō, y⟩, as in C1 |
| dot̃, c̃n, yn | the encoder's f64 values of ⟨ō, y⟩, ‖ō‖² and ‖y‖ (mod.rs:426–427, 1786) |
| regular, zero, degenerate | the three classes of a rise under the repair (O4) |
| M₀ | 2¹²⁸·(1 − 2⁻²⁵): a real number below M₀ in magnitude rounds to a finite f32 |
| R̃, R, E | the stored rotation, an exactly orthogonal matrix near it, and R̃ − R (O8) |
| ε_Q, ε_P | bounds on ‖E‖_F and on the relative error of a computed product R̃w (O8) |

## O1. The clamp event has probability below 1.05·10⁻⁷⁴

**Claim O1.** [proved, unrefereed]; the numbers are [computed]. Let y ∈ ℝ^m have a uniform direction (the model: y =
R_j w_j with R_j Haar). Let a rise code the positions of a fixed set K, |K| = k′ < m, at depths between 1 and D, and
let r_D = 2⁻ᴰ/(1 − 2⁻ᴰ). Then for every c > 0, with a = k′/2, b = (m − k′)/2 and x = k′·(c/r_D)² < 1,

    Pr[cos φ < c] ≤ I_x(a, b) ≤ x^a / (a·B(a, b)) · max(1, (1 − x)^(b−1)).

If K is the whole block, cos φ ≥ r_D/√m always. For c = 10⁻⁹·(1 + 10⁻⁶), D = 8 and every 16 ≤ k′ < m ≤ 4,096 the
right side is at most 10⁻⁷³·⁹⁸ = 1.05·10⁻⁷⁴, attained at m = 4,096, k′ = 16. For the rises the build makes it is at
most 10⁻¹¹²: a rise that codes part of a block has depth 1 (r₁ = 1), and a rise that codes the whole block has
cos φ ≥ 1/(255·64) = 6.1·10⁻⁵, so the event is empty.

*Proof.* A coded entry ō_p is the centre of the cell of y_p/(λ·rms) on a grid of step 2^(1−d), d ≤ D the position's
depth (mod.rs:390–397): it has the sign of y_p and 2⁻ᴰ ≤ |ō_p| ≤ 1 − 2⁻ᴰ (a sum of ±2^−(b+1) over b < d). So
⟨ō, y⟩ = Σ_K |ō_p||y_p| ≥ 2⁻ᴰ·‖y_K‖₁ ≥ 2⁻ᴰ·‖y_K‖₂ and ‖ō‖ ≤ (1 − 2⁻ᴰ)·√k′, whence cos φ ≥ r_D·‖y_K‖/(√k′·‖y‖). So
{cos φ < c} ⊆ {‖y_K‖²/‖y‖² < x}. For a uniform direction, ‖y_K‖²/‖y‖² has the law Beta(a, b) (the ratio of
independent χ² variables with k′ and m − k′ degrees of freedom to their sum), and
I_x(a, b) = B(a, b)⁻¹·∫₀ˣ t^(a−1)(1 − t)^(b−1) dt ≤ B(a, b)⁻¹·max(1, (1 − x)^(b−1))·x^a/a. With K the whole block,
‖y_K‖ = ‖y‖. The number of coded positions is a multiple of 16 or the whole block (`bits_of`, derive.rs:13–20, with
`QUANTUM` = 16, mod.rs:229, 650), and `rate_depth` (mod.rs:648–654) gives depth 1 to a rise of rate below 1 and one
depth to every position otherwise. ∎

*The event the code tests.* The clamp acts when the computed cosine dot̃/(√c̃n·yn + 10⁻³⁰⁰) is below 10⁻⁹
(mod.rs:1829). The computed value is within (2m + 8)·ū of cos φ in relative terms (C2's proof), so that event lies in
{cos φ < 10⁻⁹·(1 + 10⁻⁶)}.

*Numerical check* (`o1_prob.py`, `o1_prob.out`). log₁₀ of the bound for D = 8 [computed]:

| m | k′ = 16 | 32 | 96 | largest over 16 ≤ k′ < m |
|---|---|---|---|---|
| 96 | −87.4 | −174.7 | | −87.36 |
| 288 | −83.3 | −166.1 | −499.3 | −83.31 |
| 1,024 | −78.8 | −157.0 | −469.9 | −78.82 |
| 4,096 | −74.0 | −147.3 | −440.2 | −73.98 |

The largest over all 17 ≤ m ≤ 4,096 and 16 ≤ k′ < m (8.3·10⁶ pairs) is 10⁻⁷³·⁹⁸; with r = 1 it is 10⁻¹¹²·⁴⁹. Against
the closed form I_x(1, b) = 1 − (1 − x)^b (k′ = 2): 985 cases, the bound never below it. By simulation with a depth-1
rise of 16 positions (4·10⁶ directions each, m = 20 to 96, c = 0.05 to 0.2): the frequency of {‖y_K‖²/‖y‖² < 16c²}
is 0.24 to 0.66 of the bound (for instance 188 events against 283 expected from the bound at m = 24, c = 0.1), and
{cos φ < c} did not occur.

*Remark.* `../CLAIMS.md` C2 says "below 10⁻⁷⁴" with r = 2⁻⁸; with the exact r₈ = 1/255 the bound at m = 4,096 is
1.05·10⁻⁷⁴. For the build's own rises the figure is 10⁻¹¹².

## O2. The small-tan event has probability below 10⁻⁸⁶ at n_j = 96

**Claim O2.** [proved, unrefereed]; the numbers are [computed]. Let y ∈ ℝ^m have a uniform direction, m ≥ 3, and let a
rise read B bits of the block's code in all (B = Σ_p depth_p ≤ 8m). Then for every τ > 0

    Pr[tan φ < τ] ≤ 2^B · τ^(m−1) · (1 + τ²)^(1−m/2) / ((m − 1)·W_m),     W_m = √π·Γ((m−1)/2)/Γ(m/2).

At τ = τ₀(m) = √(10⁷·(2m + 8)·2⁻⁵³), the threshold of C2 (b), and B = 8m the right side is 10⁻¹⁷·⁶, 10⁻⁸⁶·², 10⁻¹⁹⁶,
10⁻⁴⁵⁹ at m = 16, 96, 288, 4,096.

*Proof.* The decoded vector ō is one of at most 2^B vectors that do not depend on y: position p takes one of 2^depth_p
values, whatever the scale λ chosen (the six scales change which code is chosen, not the set of decoded vectors). So
{tan φ < τ} ⊆ ∪_v {the angle between y and v is below θ}, θ = arctan τ, a union of at most 2^B caps. The measure of a
cap of angular radius θ ≤ π/2 on S^(m−1) is ∫₀^θ sin^(m−2)t dt / W_m, and
∫₀^θ sin^(m−2)t dt ≤ (cos θ)⁻¹·∫₀^θ sin^(m−2)t·cos t dt = sin^(m−1)θ/((m − 1)·cos θ). With sin θ = τ/√(1 + τ²) and
cos θ = 1/√(1 + τ²) this is the bound. ∎

*Numerical check* (`o1_prob.py`, `o1_prob.out`). log₁₀ of the bound at τ₀(m), every position at depth D [computed]:

| m | τ₀ | D = 1 | 2 | 4 | 6 | 8 | `../CLAIMS.md`: 3 − 0.59m |
|---|---|---|---|---|---|---|---|
| 16 | 2.1·10⁻⁴ | −51.3 | −46.5 | −36.9 | −27.2 | −17.6 | −6.4 |
| 96 | 4.7·10⁻⁴ | −288.5 | −259.6 | −201.8 | −144.0 | −86.2 | −53.6 |
| 288 | 8.1·10⁻⁴ | −802.9 | −716.2 | −542.8 | −369.5 | −196.1 | −166.9 |
| 4,096 | 3.0·10⁻³ | −9,090 | −7,857 | −5,391 | −2,925 | −459.1 | −2,414 |

The cap bound against Simpson's rule: 36 cases (m = 3 to 288, τ = 10⁻³ to 3), never below the integral, and within
10⁻⁴ of it for small τ. By simulation at depth 1 (the code is the sign vector, the caps are disjoint, so the
probability is 2^m times a cap exactly): m = 6, τ = 0.3: 87,661 of 4·10⁶ against 87,776 expected and 88,888 from the
bound; m = 8, τ = 0.25: 7,405 against 7,530 and 7,582.

*Remarks.* (i) The quoted 10^(3 − 0.59·n_j) is not a bound at n_j = 4,096 and depth 8 (it gives 10⁻²⁴¹⁴ where the
union of caps gives 10⁻⁴⁵⁹); at the index's sizes it is weaker than O2. (ii) The breaking input of `t5_scalars.out`
(16 positions at depth 6, tan φ = 3.05·10⁻⁷) lies in an event of probability at most 10⁻⁶⁹·⁸ under the model.
(iii) After the repair of O4 neither O1 nor O2 is needed for soundness. O1 then bounds how often a rise is
degenerate, that is, how often a row is sent to its exact score for this reason.

## O3. "Stored tan φ ≥ true tan φ" at HEAD: four ways it fails

**[refuted]** as a statement about every input; C2 (b) proves it under two conditions. The encoder computes
(mod.rs:1829–1831, 1841)

    cosf = clamp(dot̃/(√c̃n·yn + 10⁻³⁰⁰), 10⁻⁹, 1),   tanf = √(max(1 − cosf², 0))/cosf,   tneed = tanf·(1 + 10⁻⁷)

and stores the first table value, or an escape, at least tneed. The assertion at mod.rs:1855 compares the stored
value with tanf, so it cannot see any of the following. All four are in `o1_tan.py`, the true tan² being the exact
rational (‖ō‖²‖y‖² − ⟨ō, y⟩²)/⟨ō, y⟩² of the same y and the same code.

1. *The clamp* (known, C2 (c)). cos φ < 10⁻⁹: the stored value is 10⁹·(1 + 10⁻⁷) and the true one is larger. 3,000 of
   3,000 rows whose coded positions carry 10⁻¹³ to 10⁻⁹ of ‖y‖.
2. *Cancellation* (known, C2 (c)). 1 − cosf² is formed from a cosf within (2m + 8)·ū of cos φ, so tan²φ is known to
   ±2·(2m + 8)·ū·(1 + tan²φ) only. The 16-position input of `t5_scalars.out`: true tan 3.0470·10⁻⁷, stored
   3.0388·10⁻⁷. Within 10⁻⁷ to 10⁻² of a code point, 9 of 3,000 rows are short on the escape path, by up to 0.92%; within
   10⁻¹⁷ to 10⁻⁷, 886 of 3,000; at 96 positions and depths 4, 6, 8, within 10⁻⁹ to 10⁻³, 137 of 1,000. The shortfall
   can be total: the computed tan is exactly 0 (the computed cosine reaches 1) in 82 of the 96-position rows and
   1,788 of the rows within 10⁻¹⁷ to 10⁻⁷, and the stored value is then whatever the table or the escape's floor
   2⁻⁴⁰ gives. With the tightest table a fit could hold (first value just above tneed) the count at 96 positions is
   335 of 1,000, and the largest true tan among the failures is 6.8·10⁻⁵ there and 8.4·10⁻⁵ in blocks of 16 and 64:
   below τ₀(n_j) in every case, as C2 (b) says. This agrees with the referee of `../CLAIMS.md`
   (`../referee/referee-1.md` §3.3: 168 and 151 of 3,000 on the escape path, total shortfalls, failures up to
   6.2·10⁻⁵ = 0.24·τ₀ at 96 positions, none at or above τ₀).
3. *Underflow of ‖y‖²* (new). If every |y_p| is below 2⁻⁵³⁷ the squares vanish, yn = 0, the computed cosine is
   dot̃/10⁻³⁰⁰, which clamps to 1, and tanf = 0 whatever the angle. Rows of norm 10⁻²⁰⁰ in `o1_tan.py` (6,000 rises with a
   computed tan of 0): the stored tan is the table's first value or 2⁻⁴⁰. The harm is bounded by ‖y_j‖‖Δ_j‖ < 10⁻¹⁵⁰·‖Δ_j‖.
4. *A stale code* (new). `rand_choose` (mod.rs:409–445) starts from `best = +∞` and takes a scale only if
   `obj < best` (line 437). The objective is +∞ when some rise has ⟨ō, y⟩² ≤ 10⁻³⁰⁰ and ‖ō‖²‖y‖² ≥ 1.8·10⁸ (line 435:
   the quotient overflows), and NaN when ‖y‖² overflows. Then no scale is taken, and `out` and `dc` keep what the
   previous call left: the previous row's code of this block and the previous block's (dot, cn). The stored code,
   κ and tan then belong to different vectors. Input: a block whose coded positions at a part-block rise are all 0 and
   whose norm is above 6,708 (66 rows of `o1_tan.py`'s boundary populations). Under the model this is inside the clamp
   event (it needs cos φ < 10⁻¹⁵⁰).

A fifth observation, not a failure of the bound: for a block that is exactly zero the encoder reaches
`base - 1` with `base = i64::MIN` (mod.rs:1861–1862: log₂ 0 = −∞, cast to i64), which overflows in a build with
overflow checks (the referee's note R5, by reading). Confirmed by compiling the three lines (`o1_i64.rs`,
`o1_i64.out`): with the release profile's defaults `base - 1` wraps to i64::MAX, no candidate is in range and κ = 0
is stored as an escape; with overflow checks (a debug build, `cargo test`) it panics. The workspace's release
profile (Cargo.toml:29–33) does not turn the checks on. The stored values (κ̂ = 0 by escape, tan 10⁹) are sound for a
zero block, because the error is 0. The repair's diff removes the overflow.

*Counts* (`o1_tan.out`): over 90,572 rises of 16 populations, the stored value at HEAD is below the true tan (or no
κ exists) in 14,289.

## O4. The repair: stored tan φ ≥ true tan φ for every input

The change is in `CODE-REPAIR.md`. It classes each rise of each row's block, from the f64 vector y and the chosen
code, and stores as follows.

- **zero**: every y_p = 0. Stored κ̂ = 0 (an escape) and the table's value for tneed = 10⁻¹⁰⁰.
- **regular**: not zero, dot̃/(√c̃n·yn + 10⁻³⁰⁰) ≥ 10⁻⁹ and 10⁻³⁰ ≤ yn ≤ 10²⁵. Then

      kappa = fl(fl(yn·yn)/dot̃),   d_p = fl(kappa·ō_p − y_p) (one fused operation),
      tanf = fl(fl(√(fl Σ_p d_p²))/yn),   tneed = fl(fl(tanf·(1 + 10⁻⁷)) + 10⁻¹⁰⁰),

  the sum over the block's positions in order; tneed and kappa are stored as at HEAD.
- **degenerate**: anything else. Stored κ̂ = 0 and t̄ = +∞, both as escapes.

In addition `rand_choose` takes its first scale unconditionally, so that the code is always the row's own.

**Claim O4.** [proved, unrefereed] With the repair, for every finite f64 block y of m ≤ 10⁸ positions, every code the
encoder can choose and every rise:

(a) *regular*: ⟨ō, y⟩ > 0, the stored t̄ satisfies t̄ ≥ tneed ≥ tan φ, and κ lies between 1.5·10⁻³²·(64/√m) and
2.6·10³⁶, so that C2 (d) applies to it;

(b) *zero*: the block's contribution ⟨R_jΔ_j, y_j⟩ is 0 and so is its estimate κ̂_j·Â_j;

(c) *degenerate*: t̄ = +∞ ≥ tan φ, whatever φ is (also when ⟨ō, y⟩ ≤ 0 and no κ exists).

So "stored tan φ ≥ true tan φ" holds for every input, in the sense C1 uses it: ȳ_j·t̄_j ≥ ‖κ_jō_j − y_j‖ whenever
the block's estimate is not identically 0.

*Proof.* (c) and (b) are immediate: with y = 0 the error κō − y is 0 for κ = 0, and κ̂ = 0 is stored exactly.

(a) *An identity.* Let 0 < ⟨ō, y⟩, κ = ‖y‖²/⟨ō, y⟩ and κ′ = κ·(1 + θ) with θ real. Since κ‖ō‖ = ‖y‖/cos φ and
⟨κō, y⟩ = ‖y‖²,

    ‖κ′ō − y‖² = (1 + θ)²·‖y‖²/cos²φ − 2(1 + θ)‖y‖² + ‖y‖² = ‖y‖²·[tan²φ·(1 + 2θ) + θ²/cos²φ] ≥ ‖y‖²·tan²φ·(1 − 2|θ|).    (1)

So the distance from y to κ′ō bounds ‖y‖·tan φ from above up to the relative error of κ′, **whatever the size of
tan φ**: no subtraction of nearly equal numbers of size 1 is left.

*The computed κ.* The sums Σy_p² and Σō_p y_p have terms of one sign (ō_p has the sign of y_p, O1's proof), so
fl(Σy_p²) = ‖y‖²(1 + θ₁) and dot̃ = ⟨ō, y⟩(1 + θ₂) with |θ₁|, |θ₂| ≤ γ_m. A regular rise has
dot̃ ≥ 10⁻⁹·√c̃n·yn > 0, hence ⟨ō, y⟩ > 0. Four more roundings (the root, the square, the quotient) give
kappa = κ(1 + θ), |θ| ≤ γ_(2m+4).

*The computed tan.* A fused operation rounds once: d_p = (kappa·ō_p − y_p)(1 + δ_p), |δ_p| ≤ ū. So
(fl Σd_p²) ≥ ‖kappa·ō − y‖²·(1 − ū)^(m+2), the root and the quotient lose one rounding each, and
yn ≤ ‖y‖·(1 + γ_m)^(1/2)·(1 + ū). With (1), tanf ≥ tan φ·(1 − (3m + 12)ū) to first order, and
tneed ≥ tanf·(1 + 10⁻⁷ − 2ū)·(1 − ū)² ≥ tan φ·(1 + 10⁻⁷ − (3m + 16)ū·(1 + 10⁻⁶)) ≥ tan φ as soon as
(3m + 16)·2⁻⁵³ ≤ 9.9·10⁻⁸, that is m ≤ 2.9·10⁸. The stored value is at least tneed: a table value is taken only if it is
(mod.rs:1842), and the escape is raised until it is (mod.rs:1845–1848); the query reads either back unchanged.

*Underflow, overflow, signs.* In the regular range ‖y‖ ≥ 10⁻³⁰·(1 − mū), so ‖y‖² ≥ 10⁻⁶⁰ and
⟨ō, y⟩ ≥ 10⁻⁹·2⁻⁸·‖y‖·(1 − mū) ≥ 3·10⁻⁴²: a square or a product that underflows moves either sum by at most
m·2⁻¹⁰⁷⁴, below 2⁻⁸⁰⁰ of it, and a term of the wrong sign (possible only when y_p/(λ·rms) underflows to −0) is below
2⁻¹⁰⁰⁰ of ⟨ō, y⟩; both are absorbed in γ_m. A d_p or a d_p² that underflows loses at most 2⁻¹⁰⁷⁵, so the computed root
loses at most √m·2⁻⁵³⁶ and tanf at most √m·2⁻⁵³⁶·10³⁰ < 10⁻¹⁰⁰ for m ≤ 10⁸; that is the constant added to tneed.
Nothing overflows: κ ≤ ‖y‖/(‖ō‖cos φ) ≤ 10²⁵·10⁹·256·(1 + 10⁻⁶) ≤ 2.6·10³⁶ because ‖ō‖ ≥ 2⁻⁸, and d_p² ≤ 10⁷⁴. From
below, κ ≥ ‖y‖/‖ō‖ ≥ 10⁻³⁰/√m. Both ends are normal f32 magnitudes, so the escape fl32(κ) is within u of κ.

*The code is the row's own.* With the first scale always taken, `out` and `dc` are written in every call. If the
objective is +∞ or NaN for a rise, that rise has ⟨ō, y⟩ ≤ 10⁻¹⁵⁰ with ‖ō‖‖y‖ ≥ 1.3·10⁴, or yn = +∞: in both cases
the test for regular fails, and the rise is degenerate. ∎

*Any table.* (a) is proved for tneed, and the stored value is at least tneed whatever the table holds: a table
value is taken only if it is at least tneed ≥ 10⁻¹⁰⁰. So O4 needs nothing of the calibration; in particular an
uncalibrated table of zeros stores every regular rise as an escape and is sound.

*The referee's condition, for comparison.* `../referee/referee-1.md` (R3) proposes to keep the formula of HEAD and
to assert at build that every value of a block's tan table is at least τ₀(n_j): then a stored value is at least τ₀,
and C2 (b) covers tan φ ≥ τ₀. That is sound for the cancellation (case 2 of O3) under cos φ ≥ 10⁻⁹, and it is one
line. It does not touch cases 1, 3 and 4, it refuses a group whose table is uncalibrated, and it floors every stored
tan at τ₀ (0.0005 to 0.0008 at 96 to 288 positions; the referee measured tables starting at 28·τ₀, so the floor
costs nothing today). The two are compatible. With O4's formula the assertion is not needed; if only one line may
change, R3's assertion is the one, and the clamp event keeps its probability from O1.

*Why a fused operation.* With kappa·ō_p rounded before the subtraction the error per position is ū·|κō_p|, of the
size of ū·|y_p|, not of ū·|d_p|: (1) is then lost again when tan φ is below about 10⁻⁹. `f64::mul_add` is correctly
rounded on every target.

*What it costs.* Nothing in width where the two rules can be compared: tneed/tan φ is 1 + 10⁻⁷ to nine digits for
every regular rise with tan φ > 10⁻⁹ (`o1_tan.out`). A block within 10⁻¹¹ of a code point is stored no lower than
before (the escape's floor 2⁻⁴⁰ and the tables apply as at HEAD). At build, m fused operations per (row, block,
rise). The stored format and the query are unchanged. A degenerate rise sends its row to a later level or to its
exact score; under the model that has probability at most O1's bound.

*Numerical check* (`o1_tan.py`, `o1_tan.out`; 3,000 items per population, seed 11; "need" is tneed before the table
or the escape rounds it up, a stricter test than the claim) [model]:

| population | rises | HEAD: stored < true | repair: zero / degenerate / regular | repair: stored < true | repair: need < true |
|---|---|---|---|---|---|
| the breaking input of `t5_scalars.out` | 1 | 1 | 0 / 0 / 1 | 0 | 0 |
| uniform direction, blocks of 96–288, depths 1, 2, 4, 6 (8) | 3,201 | 0 | 0 / 0 / 3,201 | 0 | 0 |
| the same with a part-block first rise | 2,250 | 0 | 0 / 0 / 2,250 | 0 | 0 |
| within 10⁻⁷…10⁻² of a code point | 3,000 | 9 | 0 / 0 / 3,000 | 0 | 0 |
| within 10⁻¹⁷…10⁻⁷ of a code point | 3,000 | 886 | 0 / 0 / 3,000 | 0 | 0 |
| 96 positions, depths 4, 6, 8, within 10⁻⁹…10⁻³ of a code point | 1,000 | 137 | 0 / 0 / 1,000 | 0 | 0 |
| on a code point (tan φ = 0 or one rounding from it) | 3,000 | 0 | 0 / 0 / 3,000 | 0 | 0 |
| one to three coordinates one ulp off a code point | 3,000 | 0 | 0 / 0 / 3,000 | 0 | 0 |
| coded positions carry 10⁻¹³…10⁻⁹ of ‖y‖ (the clamp) | 3,000 | 3,000 | 0 / 3,000 / 0 | 0 | 0 |
| coded positions carry 10⁻⁹·⁵…10⁻⁵ of ‖y‖ | 3,000 | 680 | 0 / 680 / 2,320 | 0 | 0 |
| cos φ within 10⁻⁶ (relative) of 10⁻⁹, either side | 3,000 | 0 | 0 / 1,473 / 1,527 | 0 | 0 |
| ‖y‖ at 10⁻³⁰ and 10²⁵ (either side), 10⁻²⁰⁰, 10⁻¹⁶⁰, 10⁻³¹, 10²⁶, 10¹²⁰ | 42,000 | 6,179 | 0 / 35,992 / 6,008 | 0 | 0 |
| a zero block | 6,000 | 0 | 6,000 / 0 / 0 | 0 | 0 |
| one non-zero coordinate, 10⁻³²⁰…10²⁰ | 6,000 | 3,397 | 0 / 5,348 / 652 | 0 | 0 |
| outliers past the grid's ends; coordinates 10⁻³⁰⁰ of the rest; −0 | 9,000 | 0 | 0 / 0 / 9,000 | 0 | 0 |
| 4,096 positions, a first rise of 16 | 120 | 0 | 0 / 0 / 120 | 0 | 0 |
| **all** | **90,572** | **14,289** | 6,000 / 46,493 / 38,079 | **0** | **0** |

No regular κ falls outside the normal f32 range (0 of 38,079). Mutants of the repair: with the product and the
subtraction rounded separately, tneed is below the true tan in 565 of the 3,000 rows within 10⁻¹⁷…10⁻⁷ of a code
point, by up to 4.0%; the stored value never was, because the escape's floor and its 3.5% steps hide it. Without the
constant 10⁻¹⁰⁰ nothing was found (the inputs it is for have ‖κō − y‖ below 10⁻¹³⁰·‖y‖ and non-zero).

## O5. An infinite scale decides nothing

**Claim O5.** [proved, unrefereed] In `rand_half` (q.rs:1395–1497, the formulas of C0), suppose a block j coded at
the level has t̄_j = +∞ and κ̂_j = 0, and that ĉ_ℓ ≥ 0, ψ ≥ 0 and every other input is a non-negative f32 or NaN where
C0 has a non-negative quantity. Then hh ∈ {+∞, NaN}, lb ∈ {−∞, NaN} and ub ∈ {+∞, NaN}. Neither compare of
q.rs:2039–2040 holds, for any threshold. If moreover ȳ_j > 0, Δ̄_j > 0, ĉ_ℓ > 0, ψ > 0 and the other blocks' values
are finite, then lb = −∞ and ub = +∞ exactly.

*Proof.* ab_j = fl(fl(fl(ȳ_j·∞)·(1 + 2⁻²⁰))·Δ̄_j) is +∞ if ȳ_j and Δ̄_j are positive and NaN if either is 0 or NaN.
Its square times fl(1/d_j) > 0 is +∞ or NaN, and so is every later value of var, because var only receives sums with
non-negative or NaN terms. The root, the fused ĉ·sdv + hpar (hpar ≥ 0 or NaN) and the product with 1 + 2⁻²⁰ keep the
value in {+∞, NaN} (ĉ = 0 gives 0·∞ = NaN). Then lb = fl(e − hh) is −∞ for e < +∞, and NaN for e = +∞ or NaN;
ub = fl(e + fl(hh·ψ)) is +∞ or NaN. The compares are ordered (`_CMP_GE_OQ`, `_CMP_LT_OQ`): lb ≥ tin fails for −∞ and
for NaN, ub < tout fails for +∞ and for NaN. With κ̂_j = 0 the block adds eb_j = fl(0·Â_j) = ±0 to e and
dk_j·0 + 0·ekw_j = 0 to hpar, so e and hpar are those of the other blocks, finite under the last hypothesis. ∎

*What it gives.* Theorem C9 is stated for finite scalars. For a row with a degenerate rise at a coded block, O5
replaces it: the level decides nothing about the row, so no event of C11 is attached to it. The k-NN's refiner
receives [−∞, +∞] and intersects it with what it has (q.rs:4305–4310). The value stays in force until the block's
next rise, which stores its own scalars. Stored values ȳ_j > 0 always (a grid value or an escape at least 2⁻⁶⁰,
mod.rs:1794–1809); Δ̄_j = 0 only if the query's and the centre's weights on the block both vanish (q.rs:781–784), and
then the bounds are NaN: still no decision.

*A hazard that exists at HEAD.* `select_knn` sorts bounds with `partial_cmp(..).unwrap()` (q.rs:4293), which panics
on a NaN. NaN bounds can already arise at HEAD (C0: an overflow gives ∞ − ∞). The repair adds one way to reach one:
a degenerate rise in a block where Δ̄_j = 0. `CODE-REPAIR.md` lists the one-line floor on Δ̄_j that removes it.

*Numerical check* (`o3_overflow.py`, Part 1): for the two constructed rows of O7 and the repair's values,
lb = −∞ and ub = +∞; with Δ̄_j = 0 both are NaN. Among 200,000 random rows evaluated with the repair's values there
is no decision at an overflow under condition (M) of O7.

## O6. The f32 deterministic prefix with combined tables closes without the sign property

`../CLAIMS.md` C5 (b) is tagged [sketch: gap named]: with combined tables its count needed 10 units of u·Σ|w_q|·max|E|
on the group's side (4 for the fused chain, 6 for the rounding of the part's value and its accumulation) against the 8
that `gt.err` holds, and looked for the other 2 in the unused part of 4u·mag_u, which it could bound from below only
if every field's table has entries of both signs.

**Can the sign property be proved from the code?** No. A residual field's table is (−δ, +δ) (mod.rs:823–825), which
has both signs. A tree field's table is cent_b[i] − cent_a[i >> (b − a)] (mod.rs:820), and `cent` is read from the
index's files (`tree_cent`, index.rs:242; mod.rs:277). `DetTab::new` asserts only that a coordinate decodes below 3.5
(mod.rs:297), and the test at e2e.rs:1547–1553 overwrites an entry freely. The tables the fit ships
(`crates/liminal/src/tree_tables.json`, written by fit.rs:729–740) do have the property for all six moves between
depths 0, 1, 2 and 4 (`o2_prefix.out`, first lines) [computed]. So the property is a fact about data, not about
code. It is also not needed:

**Claim O6.** [proved, unrefereed; to first order in u, like C5 and C6; it rests on the same two counts as C5 (b):
the own-table count of the centre's tables (15 units) and Proposition 1.6.8 (ii)'s description of the combine] On
the path with f32 deterministic levels and combined tables (q.rs:1919–1941 with kern.rs:952–1042), for at most six
deterministic levels (`NDL_MAX`, mod.rs:224) and units of at most four fields, |adet − ŝ| ≤ edet, **whatever the
signs of the fields' tables**. The group's side closes with 2u·Σ|w_q|·max|E| to spare.

*Proof.* Fix a part of n_p units. For a unit u write s_u = Σ_f |w_q,f|·max|E_f| (so `gt.err` = 8u·Σ_u s_u·(1 + 10⁻⁶),
kern.rs:851), s^m_u the same for the centre, T_u = max_v |Tq_u(v)| the largest magnitude of the group's computed
table (the code's max(|tmin|, |tmax|)), M_u = max(|lo_u|, |hi_u|) the largest magnitude of the combined values, and
asm = |α|σ_m. The part's allowance is (kern.rs:1021, 1037)

    err = 8u·Σs_u·(1 + 10⁻⁶) + |α|·err_m + sc·n_p/2·(1 + 10⁻⁶) + Σ_u [4u·(T_u + asm·θ^m_max,u + M_u) + 3u·65,536·sc] + 4u·|off| + 10⁻³⁰,

with err_m = n_p·σ_m/2·(1 + 10⁻⁶) + (48 + 2n_p)·u·Σs^m_u the centre table's own allowance (kern.rs:90).

*Step 1: the tables.* Let X = sc·S + off be the part's value in real arithmetic on the stored step, offset and
integer sum S, and L its ideal value. Following a looked-up entry through the code: the group's fused chain errs by
at most 4u·s_u (four roundings on partial sums of at most s_u); the combine t_u = fl(Tq_u − θ^m·fl(α·σ_m)) by at
most u·(M_u + asm·θ^m_max,u); the shift and the product with fl(1/sc) by at most 3u·65,533·sc; the grid by sc/2; the
offset's cast by u·|off|; the centre's stored table, per unit of α, by at most n_p·σ_m/2 + 15u·Σs^m_u (the own-table
count of C5 (b): chain 4, minimum 4, shift 2, product 4, cast 1). So

    |X − L| ≤ 4u·Σs_u + Σ_u u·(M_u + asm·θ^m_max,u) + 3u·65,533·sc·n_p + n_p·sc/2 + u·|off| + |α|·(n_p·σ_m/2 + 15u·Σs^m_u).

Against err, the terms **not used** are, to first order:

    4u·Σs_u,   4u·ΣT_u,   3u·Σ(M_u + asm·θ^m_max,u),   3u·|off|,   |α|·(33 + 2n_p)·u·Σs^m_u,   and 10⁻⁶ = 16.8u of each grid term.

The 4u·T_u is untouched because the combine's rounding is relative to its own result and to the centre's term,
never to the group's table alone.

*Step 2: the part's value and the accumulation.* pv_ℓ = fl(sc·S + off) is one fused operation, and
adet = fl(adet + pv_ℓ) once per level, from 0 (q.rs:1926, 1940). The first sum is exact. With L_d ≤ 6 levels, pv_ℓ's
own rounding and the at most five later sums it enters cost at most 6u·|X_ℓ| to first order, each partial sum being
at most Σ|X_i| in magnitude. Now

    |X_ℓ| ≤ |L| + |X_ℓ − L| ≤ Σ_u |L^q_u(v_u)| + |α|·Σ_u |L^m_u(v_u)| + err ≤ Σ_u (T_u + 4u·s_u) + |α|·Σ_u s^m_u + err,

because the ideal group entry is within 4u·s_u of the computed one, whose magnitude is at most T_u. This is the
step the earlier count missed: it charged 6u·s_u per unit, and s_u can exceed T_u when a field's table is one-signed
or the fields of a unit cancel. Charged to T_u, the need is

    6u·ΣT_u + 6u·|α|·Σs^m_u + 6u·err.

*Step 3: the comparison.* 6u·ΣT_u = 4u·ΣT_u + 2u·ΣT_u, and T_u ≤ s_u·(1 + 4u), so it takes the unused 4u·ΣT_u and
half of the unused 4u·Σs_u; 2u·Σs_u remains. 6u·|α|·Σs^m_u is 6 of the centre's unused 33 + 2n_p ≥ 41. In 6u·err, the
grid terms take 6u of their own 16.8u, and the float terms are of second order (at most 6u·60u times quantities
that each keep a first-order spare). Last, err is cast to f32 and the at most six parts are added in f32
(q.rs:1701): 7u of the whole, of which the grid terms pay from the 10.8u they have left (the centre's 9.8u, its
allowance having been cast once more), and the float terms from their spares. So Σ_ℓ (|X_ℓ − L_ℓ| + accumulation)
≤ edet. ∎

*Remark.* The sign property would give T_u ≥ max_f |w_f|·max|E_f| ≥ s_u/4, a lower bound on what the earlier count
wanted to borrow. The count above needs only the upper bound T_u ≤ s_u·(1 + 4u), which always holds.

*The one-line assertion, and why it is not proposed.* The property could be asserted in `DetTab::new` after
mod.rs:297 (for each of the six moves a → b between depths 0, 1, 2, 4, the values cent_b[i] − cent_a[i >> (b − a)]
contain one ≤ 0 and one ≥ 0). It would give T_u ≥ s_u/4 to first order (the field with the largest term, the others
chosen with its sign or zero). The earlier count needs 2u·s_u from 3.5u·mag_u ≥ 3.5u·T_u, and 3.5u·s_u/4 is only
0.875u·s_u: the assertion does not close that count either. O6 closes it with or without the assertion.

*Numerical check* (`o2_prefix.py`, `o2_prefix.out`; `t3_prefix.py`'s emulation of `group_tab`, `build_lut`,
`combine_lut` and of the accumulation, imported unchanged; 600 configurations per kind of table, seed 5) [model].
Field tables with entries of both signs, with every field one-signed, and mixed; weights generic, with the group's
within 10⁻⁶…10⁻¹ of α times the centre's, and with the centre's 10⁻⁶ of the group's (so that the centre's allowance
gives no room) and the group's weights of one sign; rows with random codes, each unit's worst entry either way, and
the entry of largest ideal value at every level so that the partial sums grow.

| field tables | rows | violations of \|adet − ŝ\| ≤ edet | largest \|adet − ŝ\|/edet | largest \|adet − ΣX_ℓ\|/(6u·Σ\|X_ℓ\|) | (row, level) with \|X_ℓ\| > ΣT_u + \|α\|Σs^m_u + err |
|---|---|---|---|---|---|
| both signs | 28,800 | 0 | 0.855 | 0.415 | 0 |
| mixed | 28,800 | 0 | 0.840 | 0.418 | 0 |
| one sign | 28,800 | 0 | 0.810 | 0.381 | 0 |

The last two columns test the two inequalities of Step 2 directly, in exact rationals. The first ratio is dominated
by the grid (half a step per unit), as in `t3_prefix.out`; the float terms are about 1% of it, so that column would
not see a miscount of 2u·Σs_u, and the proof, not the count of violations, carries the claim.

## O7. Overflow

**Claim O7.** [proved, unrefereed] Call a *decision at an overflow* a value lb = +∞ or ub = −∞ at a randomised
level: the row is taken in, or left out, whatever the threshold. (`../CLAIMS.md` C12 names lb = +∞; ub = −∞ is its
mirror image and leaves a row out.) Let the level have at most four coded blocks, and suppose (T), (W) and (K) of
Theorem C9.

(a) *Any encoder.* A decision at an overflow has e = ±∞ and hh finite. Then at least two of the at most five numbers
|c0|, |eb_j| are 2¹⁰⁰ or more, and (|c0| + Σ_j |eb_j|)·(1 + 4u) ≥ M₀. In particular one block cannot produce it unless
|c0| ≥ 2¹⁰⁰.

(b) *At HEAD.* Σ_j [(1 + η_κ,j)·‖y_j‖‖Δ_j‖/cos φ_j + κ̂_j·ekw_j] ≥ (M₀ − |c0|)·(1 − 6u). If |c0|, every ‖y_j‖‖Δ_j‖ and
every κ̂_j·ekw_j are at most 10¹⁰ and η_κ,j ≤ ½, two blocks have cos φ_j ≤ 1.2·10⁻²⁰ and one of them
cos φ_j ≤ 1.8·10⁻²⁸: both in the clamp event, with independent rotations, so the probability under the model is at
most the square of O1's bound, below 10⁻¹⁴⁷ per row, level and pair of blocks.

(c) *With the repair of O4.* A row with a degenerate rise at a coded block has no decision (O5). For a row whose
coded blocks are regular or zero,

    Σ_j [(1 + η_κ,j)·√2·max(‖y_j‖‖Δ_j‖, 2⁶⁴) + κ̂_j·ekw_j] ≥ (M₀ − |c0|)·(1 − 6u).

So under the condition

    (M)   |c0| ≤ 10³⁸,   ‖y_j‖‖Δ_j‖ ≤ 10³⁷,   κ̂_j·ekw_j ≤ 10³⁷,   η_κ,j ≤ ½   for every coded block,

there is no decision at an overflow. (M) does not involve the angle φ_j.

(d) (M) cannot be dropped: four regular blocks with tan φ_j = 0, ‖y_j‖ = 10²⁵, ‖Δ_j‖ = 10¹³ give e = +∞ with
hh = 7.8·10³², hence lb = +∞.

*Proof.* (a) lb = fl(e − hh) = +∞ with hh ∈ [0, ∞) needs e = +∞ (if e is finite, e − hh ≤ e < M₀; if hh = +∞ or NaN,
lb is −∞ or NaN); likewise ub = −∞ needs e = −∞ and fl(hh·ψ) < +∞. e is c0 plus the eb_j added one at a time, each
sum rounded. A partial sum is infinite only if its exact value reaches M₀ in magnitude, and a finite partial sum is at
most (|c0| + Σ|eb_i|)·(1 + u)³ before the last addition. If all terms but one were below 2¹⁰⁰, then before the large
term T ≤ 2¹²⁸ − 2¹⁰⁴ is added the partial sum is below 2¹⁰², after it the exact value is below
2¹²⁸ − 2¹⁰⁴ + 2¹⁰² < M₀ and rounds to at most 2¹²⁸ − 2¹⁰⁴, and each later term of less than 2¹⁰⁰ leaves it there.

(b) |eb_j| ≤ κ̂_j|Â_j|·(1 + u) and |Â_j| ≤ |A*_j| + e_tab,j + e_w,j by (T) and (W); κ̂_j·(e_tab,j + e_w,j) ≤ κ̂_j·ekw_j;
and κ̂_j|A*_j| ≤ (1 + η_κ,j)·κ_j‖ō_j‖‖Δ_j‖ = (1 + η_κ,j)·‖y_j‖‖Δ_j‖/cos φ_j by (K), Cauchy–Schwarz and κ‖ō‖ = ‖y‖/cos φ.
Insert in (a). For the numbers: the largest of four terms is at least (M₀ − 10¹⁰)/4 − 10¹⁰, so
cos φ_j ≤ 1.5·10¹⁰·4/3.4·10³⁸ = 1.8·10⁻²⁸; a second term is at least 2¹⁰⁰ − 10¹⁰, so cos φ_j ≤ 1.5·10¹⁰/1.27·10³⁰.

(c) hh finite needs var finite, hence fl(ab_j²) < ∞, hence ab_j < 2⁶⁴ for every coded block. By C0,
ab_j ≥ ȳ_j·t̄_j·Δ̄_j ≥ ‖y_j‖·tan φ_j·‖Δ_j‖ for a regular block, by C2 (a), O4 (a) and C3. If tan φ_j ≤ 1 then
1/cos φ_j ≤ √2. If tan φ_j > 1 then sin φ_j > 1/√2 and ‖y_j‖‖Δ_j‖/cos φ_j = ‖y_j‖‖Δ_j‖·tan φ_j/sin φ_j < √2·2⁶⁴. Either
way ‖y_j‖‖Δ_j‖/cos φ_j ≤ √2·max(‖y_j‖‖Δ_j‖, 2⁶⁴); a zero block has eb_j = 0. Insert in (b). Under (M) the left side
is at most 4·(1.5·√2·10³⁷ + 10³⁷) = 1.25·10³⁸ < 2.4·10³⁸ ≤ (M₀ − |c0|)(1 − 6u).

(d) is the row computed in `o3_overflow.out`, Part 1. ∎

**Does the repair of item 1 remove the overflow?** It removes all of it that C12 item 4 described: the route through
cos φ_j. Before the repair a row could reach it with inputs of any size; after it, only with ‖y_j‖‖Δ_j‖ of the
size of 10³⁷ or more in two blocks, or a slot κ̂_j·ekw_j or a constant part c0 of that size. For unit vectors these
products are at most 2. What is left is hypothesis (F) of Theorem C9 restricted to the estimate, and (M) is a
checkable form of it. It cannot be removed by the encoder, because (d) has an exact code. It can be removed in the
query by not deciding when e is infinite (`CODE-REPAIR.md`, optional change B): then (M) is not needed at all.

*Numerical check* (`o3_overflow.py`, `o3_overflow.out`) [model]. Part 1, two coded blocks with ‖y‖ = ‖Δ‖ = 1,
‖ō‖ = 2, cos φ = 4·10⁻³⁹: at HEAD eb = ±2.25·10³⁸ each, e = ±∞, hh = 1.1·10³³, so lb = +∞ (A* > 0) or ub = −∞
(A* < 0); with the repair lb = −∞ and ub = +∞. One such block alone: e = 2.25·10³⁸, finite. cos φ = 10⁻⁵⁰ at HEAD:
κ̂ = +∞ and lb = NaN. Part 2, 200,000 random rows of one to four blocks over 29 decades of ‖y‖ and of ‖Δ‖, half of
them aimed at κ·A* between 10³⁶ and 5·10³⁸ and a fifth on a code point with ‖y‖‖Δ‖ in that range:

| stored scalars | decisions at an overflow | with two terms ≥ 2¹⁰⁰ | necessary conditions of (a), (b) or (c) violated | under (M) |
|---|---|---|---|---|
| HEAD | 1,405 | 1,405 | 0 | |
| repair | 1,295 | 1,295 | 0 | 0 |

Every decision at an overflow under the repair has some ‖y_j‖‖Δ_j‖ ≥ 1.26·10³⁸. At HEAD the smallest
cos φ_j/(‖y_j‖‖Δ_j‖) of a deciding row is at most 7.9·10⁻³⁹, inside (b)'s 4(1 + η)/M₀ = 1.2·10⁻³⁸·(1 + η).

## O8. The rotation in floating point

**What the code does.** `haar_rotation` (util.rs:298–356) fills an m×m matrix G with Gaussians, runs Householder QR
in f64 and accumulates Q explicitly: for k = 0, …, m − 1 it forms v ∈ ℝ^(m−k) from column k of the reduced matrix,
vn = fl(Σv_i²), and, if vn > 0, replaces every row q of Q by

    d = fl(Σ_{i≥k} q_i·v_i),   f = fl(2d/vn),   q_i ← fl(q_i − fl(f·v_i))   (i ≥ k),

the sums left to right; last, it negates the columns where the triangular factor's diagonal is negative. The result
R̃ is stored once per block (mod.rs:1956). It is applied three ways: to an item, ỹ_j = fl(R̃_j w_j) by `dgemm`
(mod.rs:1760); to a query, by `row64` or `dgemm` (q.rs:536, 588), with fused additions in two sets of eight lanes;
to a centre, by a left-to-right sum (mod.rs:1906).

**Lemma O8.1** (one reflector). [proved, unrefereed] For v ≠ 0 with n = m − k entries let H = I − 2vvᵀ/(vᵀv), which
is exactly orthogonal. If no product underflows, the computed row q′ satisfies ‖q′ − qH‖ ≤ β_n·‖q‖ with
β_n = (4n + 6)·ū, for n·ū ≤ 2⁻²⁰.

*Proof.* vn = vᵀv·(1 + θ), |θ| ≤ γ_n, and the computed d is within γ_n·‖q‖‖v‖ of qᵀv (a sum of n rounded products).
With f̂ = 2qᵀv/(vᵀv), the computed f = 2d/vn·(1 + δ₁) satisfies

    |f − f̂|·‖v‖ ≤ [2γ_n(1 + ū) + 2(ū + γ_n)]/(1 − γ_n)·‖q‖ =: c₁·‖q‖,    c₁ ≤ (4n + 2)·ū·(1 + 2⁻¹⁸).

The update is q′_i = (q_i − f·v_i(1 + δ₂))(1 + δ₃), so
‖q′ − qH‖ ≤ |f − f̂|‖v‖ + ū·|f|‖v‖ + ū·(‖q − fv‖ + ū|f|‖v‖) ≤ ‖q‖·[c₁ + ū(2 + c₁) + ū(1 + c₁) + ū²(2 + c₁)],
using |f̂|‖v‖ ≤ 2‖q‖ and ‖q − f̂v‖ = ‖q‖. The bracket is at most (4n + 6)·ū. ∎

**Claim O8.** [proved, unrefereed] Let R̃ be the matrix `haar_rotation` returns for a block of m positions, m ≤ 4,096.

(a) *The defect.* There is an exactly orthogonal R (the product of the reflectors of the computed vectors, with the
signs) such that

    ‖R̃ − R‖_F ≤ ε_Q(m) := √m·(exp((2m² + 8m)·ū) − 1) ≤ (2m² + 8m)·√m·ū·(1 + 10⁻⁸),

and so ‖R̃ᵀR̃ − I‖₂ ≤ 2ε_Q + ε_Q², and R̃ is within ε_Q of its polar factor. ε_Q = 2.1·10⁻¹¹, 4.2·10⁻¹¹, 2.4·10⁻¹⁰,
3.2·10⁻¹⁰ at m = 96, 128, 256, 288.

(b) *A product.* For any order of summation, fused or not, ‖fl(R̃w) − R̃w‖ ≤ γ_m·‖R̃‖_F·‖w‖ ≤ ε_P(m)·‖w‖ with
ε_P = γ_m·√m·(1 + ε_Q): 1.0·10⁻¹³ at m = 96, 5.4·10⁻¹³ at m = 288.

(c) *The identity of C1.* Let ỹ_j = fl(R̃_j w_j) be the vector the encoder codes, and let κ_j, ō_j, φ_j be computed
from ỹ_j, with A*_j = ⟨R̃_jΔ_j, ō_j⟩ as C7 defines it (the stored matrix as real numbers). Write ε₁ = ε_Q + ε_P. Then
for a coded block

    ⟨Δ_j, w_j⟩ = κ_j·A*_j − ⟨R_jΔ_j, P e_j⟩ + D_j,     |D_j| ≤ κ_j‖ō_j‖‖Δ_j‖·(ε_Q + 2ε₁/(1 − ε₁)),

where e_j = κ_jō_j − ỹ_j, P is the projection orthogonal to R_j w_j and ‖P e_j‖ ≤ ‖ỹ_j‖·tan φ_j. For an uncoded block
|⟨Δ_j, w_j⟩| ≤ ‖Δ_j‖‖ỹ_j‖/(1 − ε₁).

(d) *Cover.* An uncoded block's term ȳ_jΔ̄_j covers it when ε₁ ≤ 1.4·10⁻⁷: a priori for m ≤ 3,000. A coded
block's D_j is covered by the part of the slot κ̂_j·ekw_j that C7 leaves unused, 0.24·e_w,j with own tables and
0.74·e_w,j with combined ones, when

    √m_j·(3ε_Q + 2ε_P) ≤ 0.95u   (own tables),      ≤ 2.9u   (combined tables).

With ε_Q(m) of (a) the left side is 0.010u, 0.024u, 0.19u, 0.27u at m = 96, 128, 256, 288; the conditions hold a
priori for m ≤ 430 and m ≤ 620. No change to the code is needed at the index's block sizes. For larger blocks the
build can assert a measured defect (below).

*Proof.* (a) Let Q̃_k be the computed matrix after step k and Q̂_k = H_0⋯H_k the exact product of the reflectors of the
computed vectors (H_k = I when vn = 0). Row by row, Lemma O8.1 gives Q̃_k = Q̃_{k−1}H_k + F_k with
‖F_k‖_F ≤ β_(m−k)·‖Q̃_{k−1}‖_F. Since H_k is orthogonal, ‖Q̃_k − Q̂_k‖_F ≤ ‖Q̃_{k−1} − Q̂_{k−1}‖_F + β·(√m + ‖Q̃_{k−1} − Q̂_{k−1}‖_F),
that is ‖Q̃_k − Q̂_k‖_F + √m ≤ (1 + β_(m−k))·(‖Q̃_{k−1} − Q̂_{k−1}‖_F + √m). So
‖Q̃_m − Q̂_m‖_F ≤ √m·(Π(1 + β_n) − 1) ≤ √m·(exp(Σ_{n=1}^m (4n + 6)ū) − 1) and Σ(4n + 6) = 2m² + 8m. The signs
multiply columns by ±1 exactly. A singular value σ of R̃ has |σ − 1| ≤ ε_Q, the polar factor is the nearest
orthogonal matrix, and ‖R̃ᵀR̃ − I‖₂ = max|σ² − 1|. *Underflow:* the entries of Q̃ are at most 1 + ε_Q and an
underflowing product moves a result by at most 2⁻¹⁰⁷⁴; over the 3m³ operations that is below 10⁻³⁰⁰ in all.
*Which vectors v:* the argument uses no property of v beyond v ≠ 0, so the rounding in the reduction of G, in nrm and
in v itself does not enter; it changes which orthogonal matrix R is, not how far R̃ is from it.

(b) Each entry is a sum of m products, each rounded or fused, in some order: its error is at most
γ_m·Σ_k|R̃_ik||w_k| ≤ γ_m·‖R̃_i‖‖w‖; take the norm over i. ‖R̃‖_F ≤ √m + ε_Q.

(c) Let E = R̃_j − R_j and d = ỹ_j − R_jw_j = Ew_j + (fl(R̃_jw_j) − R̃_jw_j), so ‖d‖ ≤ ε₁‖w_j‖ and
‖w_j‖ = ‖R_jw_j‖ ≤ ‖ỹ_j‖/(1 − ε₁). R_j is orthogonal, so ⟨Δ_j, w_j⟩ = ⟨R_jΔ_j, R_jw_j⟩ = ⟨R_jΔ_j, ỹ_j⟩ − ⟨R_jΔ_j, d⟩, which
gives the uncoded bound. For a coded block ỹ_j = κ_jō_j − e_j with e_j ⟂ ỹ_j and ‖e_j‖ = ‖ỹ_j‖tan φ_j, and
⟨R_jΔ_j, κ_jō_j⟩ = κ_jA*_j − κ_j⟨EΔ_j, ō_j⟩. Split e_j = Pe_j + (e_j − Pe_j): the part along R_jw_j has norm
|⟨e_j, R_jw_j⟩|/‖w_j‖ = |⟨e_j, d⟩|/‖w_j‖ ≤ ε₁‖e_j‖. So

    D_j = −κ_j⟨EΔ_j, ō_j⟩ − ⟨R_jΔ_j, d⟩ − ⟨R_jΔ_j, e_j − Pe_j⟩,

and the three terms are at most κ_j‖ō_j‖‖Δ_j‖·ε_Q, ε₁‖Δ_j‖‖ỹ_j‖/(1 − ε₁) and ε₁‖Δ_j‖‖e_j‖. Both ‖ỹ_j‖ = κ_j‖ō_j‖cos φ_j
and ‖e_j‖ = κ_j‖ō_j‖ sin φ_j are at most κ_j‖ō_j‖.

(d) Uncoded: C9 needs b̄_j = ȳ_jΔ̄_j ≥ ‖Δ_j‖‖w_j‖, and ȳ_jΔ̄_j ≥ ‖ỹ_j‖‖Δ_j‖·(1 + 10⁻⁷)²(1 − u)(1 − (m/2 + 2)ū) ≥
‖ỹ_j‖‖Δ_j‖·(1 + 1.4·10⁻⁷) by C2 (a) and C3. Coded: Step 1 of C9 bounds the slot's need by
κ̂_j(1 + dκ_j)·[(1 − 11u)·e_tab,j + 0.76·e_w,j] and then replaces 0.76 by 1 − 11u; the difference,
κ̂_j(1 + dκ_j)(1 − u)·(0.24 − 11u)·e_w,j ≥ κ_j·(0.24 − 11u)·e_w,j by C8 (a), is claimed by nothing. By C7's proof
e_w,j ≥ 4u·(Σ_p|v_p| + |α|Σ_p|μ_p|)·(1 − 2u) with v = R̃_jx_j and μ = R̃_jm_j, and
Σ|v_p| ≥ ‖R̃_jx_j‖ ≥ (1 − ε_Q)‖x_j‖, so e_w,j ≥ 4u(1 − 2u)(1 − ε_Q)·‖Δ_j‖. With ‖ō_j‖ ≤ √m_j the condition
√m_j·(3ε_Q + 2ε_P)·(1 + 3ε₁) ≤ (0.96 − 44u)(1 − 2u)(1 − ε_Q)·u follows from the one stated. With combined tables
C7's constant is 0.26 in place of 0.76. ∎

**What O8 does not prove.** (i) *The law.* In (c) the random part is ⟨R_jΔ_j, Pe_j⟩ with Pe_j orthogonal to R_jw_j
and no longer than ‖ỹ_j‖tan φ_j. Lemma 3.2.1 gives it the law a_j·U_j if R_j is Haar **and** Pe_j is a function of
R_jw_j alone. The second fails by rounding: the code is chosen from ỹ_j = R_jw_j + d. Chapter 3, §3.2 (fourth
condition) prices this as a factor E[2^Q] on δ, Q the number of coordinates within rounding of a cell boundary; O8
neither proves nor uses that factor. (ii) *The model.* "R_j is Haar" is a model of a pseudo-random matrix, as in §3.2;
(a) says which exact orthogonal matrix the model is about and how far the stored one is from it. (iii) The Gaussian
generator (ChaCha20, `det_ln`) was not transcribed.

*A build-time assertion for large blocks* (optional; not needed for m ≤ 430). After mod.rs:1956, compute
η_j = ‖R̃_jᵀR̃_j − I‖_F in f64 and assert η_j ≤ 10⁻¹¹. The computed value is within m·γ_m·(1 + ε_Q)² ≤ 2·10⁻⁹ of the
true one a priori at m = 4,096, so for that size the assertion must be made with an extended-precision product;
up to m = 1,024 (error 1.2·10⁻¹⁰, threshold then 10⁻⁹) the f64 product suffices and (d) holds with
ε_Q = 1.2·10⁻⁹: √1,024·(3.6·10⁻⁹ + 7·10⁻¹²) = 1.9u, inside the 2.9u of combined tables only. This is a sketch of
what would be needed, not a claim.

*Numerical check* (`o4_rot.py`, `o4_rot.out`; a transcription of `haar_rotation` with left-to-right sums and no
fused operation, against 80-bit arithmetic) [model]. Matrices G: two Gaussian, one within 10⁻¹³ of rank one, one
with columns scaled over 200 decades, one with two zero columns, one triangular, all ones, the identity; m = 16, 96,
128, 256, 288: 40 matrices.

| quantity | cases | bound exceeded | largest measured / bound |
|---|---|---|---|
| one step, ‖fl(QH) − QH‖_F against β_n‖Q‖_F (Lemma O8.1) | 28 matrices, every step | 0 | 0.071 |
| ‖R̃ᵀR̃ − I‖₂ against 2ε_Q + ε_Q² | 40 | 0 | 3.8·10⁻³ (m = 16); 2.8·10⁻⁵ at m = 288 |
| ‖fl(R̃x) − R̃x‖ against γ_m‖R̃‖_F‖x‖, left-to-right and numpy's | 960 | 0 | 0.042 |
| \|⟨Δ, w⟩ − ⟨R̃Δ, fl(R̃w)⟩\| against (2ε_Q + ε_Q² + ε_P(1 + ε_Q))‖Δ‖‖w‖, random and worst singular pair | 480 | 0 | 3.7·10⁻³ |

The measured defect ‖R̃ᵀR̃ − I‖₂ is about 5·10⁻¹⁵ at m = 96 and 8 to 9·10⁻¹⁵ at m = 288 for Gaussian G, and at most
1.8·10⁻¹⁴ over all 40 matrices; `../t8_misc.out` (c) has 2 to 3·10⁻¹⁵ with numpy's pairwise sums. In units of
u/√m the worst identity defect is 5·10⁻⁶: the a priori bound of (a) is about 10⁵ times what is measured, and (d)
holds with that bound.

## What these claims still rest on

1. O1, O2, O7 (b) and the last sentence of O4 are statements in the model (R_j Haar, y_j = R_j w_j).
2. O4 is a proof about a proposed change. Its check is a Python transcription of the changed lines, not a build.
3. O6 takes from `../CLAIMS.md` the own-table count of the centre's tables (15 units of 48 + 2n_p) and from chapter 1
   Proposition 1.6.8 (ii) the description of the combine, both [proved, unrefereed]; it counts to first order in u.
4. O7 (c) uses C2 (a), C3 and O4 (a) for ab_j ≥ ‖y_j‖tan φ_j‖Δ_j‖.
5. O8 leaves the effect of rounding on the law (E[2^Q]) where chapter 3 has it.
6. Not addressed here, seen on the way: `select_knn` panics on a NaN bound (O5); a zero block overflows an i64
   subtraction in a build with overflow checks (O3); C2 (a)'s ȳ_j ≥ ‖y_j‖ was not re-examined for blocks of norm
   below 10⁻¹⁵⁰, where ‖y‖² underflows (under the repair such a block is degenerate, so tan = +∞ covers it).

## Files

| File | What |
|---|---|
| `NOTEBOOK.md` | the day's record |
| `CODE-REPAIR.md` | the change to the encoder for item 1, as a description and a diff; two optional changes |
| `PROPOSED-TEXT.md` | the text proposed for chapter 3 (and the replacement for C5 (b)) |
| `o1_prob.py`, `o1_prob.out` | O1, O2: the bounds evaluated; closed forms, Simpson's rule and simulations |
| `o1_tan.py`, `o1_tan.out` | O3, O4: stored tan at HEAD and with the repair against the exact tan; mutants |
| `o1_i64.rs`, `o1_i64.out` | O3: the three lines of the κ grid search on a zero block, compiled with and without overflow checks |
| `o2_prefix.py`, `o2_prefix.out` | O6: the f32 prefix with combined tables and one-signed field tables; the shipped tables' signs |
| `o3_overflow.py`, `o3_overflow.out` | O5, O7: `rand_half` in f32 at an overflow and at t̄ = +∞ |
| `o4_rot.py`, `o4_rot.out` | O8: `haar_rotation` transcribed; the step, the defect, the products, the identity |
