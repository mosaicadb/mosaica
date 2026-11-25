# Proposed text for chapter 3 (and one replacement in `../CLAIMS.md`)

Track `soundness-rand/open`, 24 November 2026; revised after `referee/referee-1.md`. Text offered for the chapters;
nothing in `theory/` outside this directory was edited. Source of every statement: `CLAIMS.md` here (O1–O8).

**Tags.** As written by the track every statement is [proved, unrefereed]. The referee's report says that O1, O2,
O4, O5, O6, O7 (a)–(c) and O8 can carry [proved, refereed] once its repairs are made (they are made in this
version; the referee has not read it), with these limits: O6 and item 6 stay conditional on two unrefereed counts;
the probabilities are [computed] in the model; O7 (c′) is the referee's own statement and is [proved, unrefereed];
counts on a Python transcription are marked [model] as the parent track does, and the editor should decide once what
tag such counts carry. O7 (d) of the first version is withdrawn and must not enter.

**Two kinds of text.** Part A is true of the code at HEAD and can enter now. Part B is true only once the change of
`CODE-REPAIR.md` is in the code; until then it is a statement about a proposal and cannot go into an *As built*
block.

## Part A. True of the build at HEAD

### A1. §3.1, block *As built*: the stored tan φ

> **The stored tan φ.** The encoder computes tan φ_j as √(1 − cos²φ_j)/cos φ_j from a cosine clamped to [10⁻⁹, 1] and
> stores the first table value, or an escape, at least (1 + 10⁻⁷) times it (mod.rs:1829–1848). The stored t̄_j
> satisfies t̄_j ≥ tan φ_j if cos φ_j ≥ 10⁻⁹ **and** one of the following holds: (i) tan φ_j ≥ τ₀(n_j) =
> √(10⁷·(2n_j + 8)·2⁻⁵³) (0.0005 to 0.0008 for blocks of 96 to 288 positions); or (ii) every value of the block's tan
> table at that rise is at least τ₀(n_j). The build asserts none of these. Outside them the statement is false
> [refuted, with inputs: `program/soundness-rand/open/CLAIMS.md`, O3]: with cos φ_j < 10⁻⁹ the stored value is 10⁹ for
> any larger tan; with tan φ_j < τ₀ the subtraction cancels, the computed tan can be 0, and stored values below the
> true one were found for tan φ_j up to 8·10⁻⁵.
>
> Under the model the two events have these probabilities per (row, block, rise) [computed]. *cos φ_j < 10⁻⁹:* at most
> 1.05·10⁻⁷⁴ for blocks of at most 4,096 positions at any depth, and at most 10⁻¹¹² for the rises the build makes (16
> positions or more at depth 1, or the whole block). *tan φ_j < τ₀(n_j)* (which matters only where (ii) fails): at
> most 2^B·τ₀^(n_j−1)/((n_j − 1)·W_(n_j)), B the bits read at the rise; 10⁻⁸⁶ at n_j = 96 and depth 8.

### A2. §3.1, *As built*: the two bounds behind A1 [model]

> **Proposition** (the angle of a rise under the model). [proved, unrefereed] Let the direction of y ∈ ℝ^m be uniform.
> (a) If a rise codes a fixed set K of k′ < m positions at depths between 1 and D, then for c > 0, with a = k′/2,
> b = (m − k′)/2, r_D = 1/(2ᴰ − 1) and x = k′·(c/r_D)² < 1,
>
>     Pr[cos φ < c] ≤ x^a/(a·B(a, b)) · max(1, (1 − x)^(b−1)).
>
> If the rise codes the whole block, cos φ ≥ r_D/√m. (b) If the rise reads B bits, then for τ > 0
>
>     Pr[tan φ < τ] ≤ 2^B·τ^(m−1)·(1 + τ²)^(1−m/2)/((m − 1)·W_m),     W_m = √π·Γ((m−1)/2)/Γ(m/2).
>
> *Proof.* (a) A coded entry of ō has the sign of y_p and magnitude between 2⁻ᴰ and 1 − 2⁻ᴰ, so
> cos φ ≥ r_D·‖y_K‖/(√k′·‖y‖), and ‖y_K‖²/‖y‖² has the law Beta(a, b), whose density is at most
> t^(a−1)·max(1, (1 − x)^(b−1))/B(a, b) on [0, x]. (The factor max(…) is 1 unless m − k′ = 1.) (b) ō is one of at most
> 2^B vectors fixed in advance, so the event lies in a union of 2^B caps of angular radius arctan τ, and a cap of
> radius θ has measure at most sin^(m−1)θ/((m − 1)·cos θ·W_m). ∎

### A3. §3.2, a new *As built* block (the condition on floating point stays as its sources give it)

> *As built.* `haar_rotation` (util.rs:298–356) accumulates m Householder reflectors in f64. Applying one reflector
> of length n ≤ 4,096 to a row q errs by at most (4n + 6)·2⁻⁵³·‖q‖, whatever the reflector's vector. Hence there is an
> exactly orthogonal R with ‖R̃ − R‖_F ≤ ε_Q = (2m² + 8m)·√m·2⁻⁵³·(1 + 10⁻⁸) [proved, unrefereed]: 2.1·10⁻¹¹ at m = 96,
> 3.2·10⁻¹⁰ at m = 288. (On a transcription of the routine the defect ‖R̃ᵀR̃ − I‖₂, which is at most 2ε_Q + ε_Q², is 5 to
> 9·10⁻¹⁵ [model].) A computed product R̃w errs by at most ε_P·‖w‖, ε_P = m^1.5·2⁻⁵³·(1 + 10⁻⁸), in any order of
> summation. With the code computed from the rounded product ỹ_j = fl(R̃_jw_j), a coded block's unread part is
>
>     ⟨Δ_j, w_j⟩ = κ_j·⟨R̃_jΔ_j, ō_j⟩ − ⟨R_jΔ_j, P e_j⟩ + D_j,     |D_j| ≤ κ_j‖ō_j‖‖Δ_j‖·(3ε_Q + 2ε_P)·(1 + 10⁻⁶),
>
> with e_j = κ_jō_j − ỹ_j and P the projection orthogonal to R_jw_j. D_j is covered by the part of the weights'
> allowance e_w,j that the weights' rounding leaves unused (24% with own tables, 74% with combined ones), provided
> √m_j·(3ε_Q + 2ε_P) ≤ 0.95·2⁻²⁴ (2.9·2⁻²⁴): for blocks of at most 438 (636) positions with the bound above. An uncoded
> block is covered by the factor 1 + 10⁻⁷ on ȳ_j for m_j ≤ 3,318. The effect of the rounding on the law (the factor
> E[2^Q] of the fourth condition) is not treated by this account.

### A4. §3.1 or §3.10, *As built*: overflow at HEAD

> **Overflow.** The estimate e is an f32 sum of c0 and at most four products κ̂_jÂ_j. If it overflows while the
> half-width stays finite, lb = +∞ takes the row in, or ub = −∞ leaves it out, whatever the threshold. This needs
> two finite terms of the sum above 2¹⁰⁰ [proved, unrefereed]; an infinite term makes the half-width infinite, and
> an infinite or NaN half-width decides nothing. At HEAD, with |c0|, ‖y_j‖‖Δ_j‖ and κ̂_j·ekw_j at most 10¹⁰, it needs two
> blocks with cos φ_j below 1.2·10⁻²⁰, one of them below 1.8·10⁻²⁸: two clamp events at once, of probability below
> 10⁻¹⁴⁷ under the model.

### A5. Editor's queries to add (chapter 3)

> - No term of the built width is named for the rotation's floating-point defect D_j (§3.2, *As built*); it is
>   covered by the unused part of e_w,j for blocks of at most 438 positions. §3.2's "the width carries η + n^1.5·2⁻⁵²
>   as slack" does not describe the build.
> - `rand_choose` takes no scale when its objective is +∞ for all six (a rise whose coded positions are all exactly
>   0 in a block of norm above 6,708), and the row keeps the previous row's code. The premise of Lemma 3.2.1, that
>   the code is a function of the row's own rotated vector, fails for such a row. Seen on the compiled routine
>   (`open/referee/out_stale_rs.txt`). `open/CODE-REPAIR.md` takes the first scale unconditionally.
> - `select_knn` panics on a NaN bound in a candidate's first interval (`partial_cmp(..).unwrap()`, q.rs:4293); NaN
>   bounds arise from ∞ − ∞ at an overflow.
> - For a block that is exactly zero the κ grid search subtracts 1 from i64::MIN (mod.rs:1861–1862): a wrap in a
>   release build, a panic with overflow checks.
> - Whether `derive::design` can emit a positive rate below 1/n_j, for which `rate_depth` codes no position, was not
>   checked.

### A6. Replacement for `../CLAIMS.md` C5 (b) (for its owner; that file was not edited)

> (b) *f32 deterministic levels* (the k-NN refiner, or a cluster opened without the integer state). [proved,
> unrefereed; to first order in u; on Proposition 1.6.8 (ii) and on the own-table count of the centre's tables, 15
> units of 48 + 2n_p] |adet − ŝ| ≤ edet for own and for combined tables, for at most six deterministic levels,
> whatever the signs of the fields' tables.
>
> *Count for combined tables.* Per unit u let s_u = Σ|w_q|·max|E| and T_u the largest magnitude of the group's
> computed table, T_u ≤ s_u·(1 + 4u). The fused chain needs 4u·s_u of `gt.err`'s 8u·s_u. The part's value X satisfies
> |X| ≤ Σ_u T_u + 4u·Σ_u s_u + |α|·Σ_u s^m_u + err, so its rounding and the five later sums need 6u·ΣT_u + 6u·|α|·Σs^m_u
> + 6u·err. The allowance's term 4u·mag_u contains 4u·T_u, which the combine does not use (its rounding is relative
> to the combined value and to the centre's term). So 6u·T_u is paid by that 4u·T_u and by 2u of `gt.err`'s remaining
> 4u·s_u; the centre's 6 units come from its own (48 + 2n_p) − 15; the grid terms pay 6u and the casts' 7u from their
> 10⁻⁶ = 16.8u. No lower bound on T_u, and so no property of the tables' signs, is used.

(The tables the fit ships do have entries of both signs in every field, `open/o2_prefix.out`; the build does not
check it, and the count does not need it.)

## Part B. True once `CODE-REPAIR.md` is applied (not *As built* before that)

### B1. §3.1: the stored tan φ, replacing A1

> **The stored tan φ.** For each rise of a block the encoder stores t̄_j with ȳ_j·t̄_j ≥ ‖κ_jō_j − y_j‖, the norm of the
> coding error, for every input. It distinguishes three classes from the f64 block y_j.
>
> - *Regular* (the computed cos φ_j is at least 10⁻⁹ and 10⁻³⁰ ≤ ‖y_j‖ ≤ 10²⁵). It computes κ_j = ‖y_j‖²/⟨ō_j, y_j⟩ and
>   then tan φ_j as ‖κ_jō_j − y_j‖/‖y_j‖, one fused multiply–add per position, and stores the first table value, or an
>   escape, at least (1 + 10⁻⁷) times that plus 10⁻¹⁰⁰.
> - *Zero* (y_j = 0). The coding error is 0; κ̂_j = 0 is stored.
> - *Degenerate* (anything else). It stores κ̂_j = 0 and t̄_j = +∞. The query's half-width for the row is then +∞ (or
>   NaN) at every level that uses these scalars, and neither compare holds: the randomised levels decide nothing
>   about the row until the block's next rise, and the row is settled by a later level or by its exact score.
>
> **Proposition** (the stored tan). [proved, unrefereed] For a regular rise of a block of at most 10⁸ positions,
> t̄_j ≥ tan φ_j, whatever the tan table holds.
>
> *Proof.* Write κ′ = κ(1 + θ) for the computed κ; |θ| ≤ (2n_j + 4)·2⁻⁵³·(1 + 10⁻⁶), because ‖y‖² and ⟨ō, y⟩ are sums of
> terms of one sign. Since κ‖ō‖ = ‖y‖/cos φ and ⟨κō, y⟩ = ‖y‖²,
>
>     ‖κ′ō − y‖² = ‖y‖²·[tan²φ·(1 + 2θ) + θ²/cos²φ] ≥ ‖y‖²·tan²φ·(1 − 2|θ|).
>
> A fused operation computes each κ′ō_p − y_p with one rounding, relative to the result. Counting that, the sum of
> squares, the root, the quotient, the error of the computed ‖y‖ and the two roundings of the need, the computed need
> is at least tan φ·(1 + 10⁻⁷)·(1 − (3n_j + 11)·2⁻⁵³), up to what an underflow removes from the computed tan, at most
> ℓ = √n_j·2⁻⁵³⁶/‖y‖ ≤ 4.4·10⁻¹²⁸. If the computed tan is at least 10⁻⁸⁴, ℓ is below 10⁻⁴⁰ of it, inside the factor
> 1 + 10⁻⁷. If it is smaller, the constant 10⁻¹⁰⁰ survives the addition and exceeds ℓ. A table value is taken only if
> it is at least the need. ∎
>
> Under the model a rise is degenerate with probability at most the bound of A2 (a) at c = 10⁻⁹: below 10⁻¹¹² for
> the rises the build makes. A degenerate rise is therefore not an event to budget; it is a row that costs one exact
> score.

*Status and sources* (for B1): Claim O4 and O5 of `program/soundness-rand/open/CLAIMS.md`; referee's report
`open/referee/referee-1.md` (correct; the count (3n_j + 11) is the referee's). History: the formula it replaces,
√(1 − cos²φ)/cos φ from a cosine clamped to [10⁻⁹, 1], is A1's.

### B2. §3.1 or §3.10: overflow, replacing A4's last sentence

> With the stored tan as in B1, a row with a degenerate rise is not decided, and for the other rows a decision at an
> overflow needs Σ_j [(1 + η_κ,j)·√2·max(‖y_j‖‖Δ_j‖, 2⁶⁴) + κ̂_j·ekw_j] ≥ (M₀ − |c0|)·(1 − 6u), M₀ = 2¹²⁸·(1 − 2⁻²⁵)
> [proved, unrefereed]. If moreover every stored tan is at least 2⁻⁴⁰ (every escape is; a table value is if the
> table's values are), it needs |c0| + Σ_j κ̂_j·ekw_j > 3·10³⁸ for η_κ,j ≤ ½, whatever ‖y_j‖‖Δ_j‖ is [proved,
> unrefereed; the referee's statement].

## Symbols to add to chapter 3's table

| Symbol | Meaning |
|---|---|
| K, k′ | the positions a rise codes, and their number |
| D | the largest depth at a rise (at most 8) |
| r_D | 1/(2ᴰ − 1), the ratio of the smallest to the largest magnitude of a decoded entry at depth up to D |
| B | the number of code bits a rise reads in a block |
| τ₀(n_j) | √(10⁷·(2n_j + 8)·2⁻⁵³), the tan below which HEAD's formula can store too little |
| W_m | √π·Γ((m−1)/2)/Γ(m/2), the integral of sin^(m−2) over [0, π] |
| regular, zero, degenerate | the three classes of a rise under the repaired encoder (B1) |
| R̃_j, R_j | the stored rotation of block j, and an exactly orthogonal matrix within ε_Q of it |
| ε_Q, ε_P | bounds on ‖R̃ − R‖_F and on the relative error of a computed product R̃w |
| D_j | the deterministic defect of block j's identity under a rounded rotation (not chapter 0's level weights) |
| M₀ | 2¹²⁸·(1 − 2⁻²⁵): a real number below it in magnitude rounds to a finite f32 |
