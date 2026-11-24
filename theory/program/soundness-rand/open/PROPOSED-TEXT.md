# Proposed text for chapter 3 (and one replacement in `../CLAIMS.md`)

Track `soundness-rand/open`, 24 November 2026. Text offered for the chapters; nothing in `theory/` outside this
directory was edited. Every statement below is **[proved, unrefereed]** (source: `CLAIMS.md` here, O1–O8) unless
tagged otherwise, and none may enter a chapter as refereed before a referee has read it. Items 1, 2 and 5 describe
the build **after** the change of `CODE-REPAIR.md`; until that change is made, the text marked "at HEAD" is the one
that applies.

## 1. §3.1, block *As built*: the stored tan φ

> **The stored tan φ.** For each rise of a block the encoder stores t̄_j with ȳ_j·t̄_j ≥ ‖κ_jō_j − y_j‖, the norm of the
> coding error, for every input. It distinguishes three cases from the f64 block y_j.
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
> t̄_j ≥ tan φ_j.
>
> *Proof.* Write κ′ = κ(1 + θ) for the computed κ; its relative error is |θ| ≤ (2n_j + 4)·2⁻⁵³·(1 + 10⁻⁶), because
> ‖y‖² and ⟨ō, y⟩ are sums of terms of one sign. Since κ‖ō‖ = ‖y‖/cos φ and ⟨κō, y⟩ = ‖y‖²,
>
>     ‖κ′ō − y‖² = ‖y‖²·[tan²φ·(1 + 2θ) + θ²/cos²φ] ≥ ‖y‖²·tan²φ·(1 − 2|θ|).
>
> A fused operation computes each κ′ō_p − y_p with one rounding, relative to the result, so the computed norm is at
> least ‖κ′ō − y‖·(1 − (n_j/2 + 3)·2⁻⁵³), and the computed ‖y‖ is at most ‖y‖·(1 + (n_j/2 + 2)·2⁻⁵³). The factor
> 1 + 10⁻⁷ exceeds the product of these losses, (3n_j + 16)·2⁻⁵³ in all. The constant 10⁻¹⁰⁰ exceeds what an underflow
> can remove (at most √n_j·2⁻⁵³⁶/‖y‖). ∎
>
> The formula it replaces, √(1 − cos²φ)/cos φ from a cosine clamped to [10⁻⁹, 1], subtracts two numbers within
> (2n_j + 8)·2⁻⁵³ of each other when tan φ is small, and stored a value below tan φ for tan φ up to 8·10⁻⁵ (always below
> τ₀(n_j) = √(10⁷·(2n_j + 8)·2⁻⁵³)), sometimes 0; with cos φ < 10⁻⁹ it stored 10⁹ for any larger tan.

*At HEAD, in place of the above:* "t̄_j ≥ tan φ_j provided cos φ_j ≥ 10⁻⁹ and tan φ_j ≥ τ₀(n_j), or every value of the
block's tan table is at least τ₀(n_j) (the referee's condition). Neither is asserted by the build. Under the model
the first fails with probability at most 1.05·10⁻⁷⁴ per (row, block, rise) for blocks of at most 4,096 positions,
and at most 10⁻¹¹² for the rises the build makes; the second with probability at most
2^B·τ₀^(n_j−1)/((n_j − 1)·W_(n_j)), which is 10⁻⁸⁶ at n_j = 96 and depth 8 (`open/CLAIMS.md`, O1, O2) [computed]."

## 2. §3.1 or §3.2, *Measured* or *As built*: how often a rise is degenerate [model]

> Under the model a rise that codes k′ of a block's m positions at depths up to D has cos φ < c with probability at
> most x^a/(a·B(a, b)), a = k′/2, b = (m − k′)/2, x = k′·c²·(2ᴰ − 1)² (the lower tail of a Beta(a, b) variable,
> because cos φ ≥ ‖y_K‖/((2ᴰ − 1)·√k′·‖y‖)). A rise that codes the whole block has cos φ ≥ 1/((2ᴰ − 1)·√m). The build
> codes 16 positions or more at depth 1, or the whole block: at c = 10⁻⁹ the bound is below 10⁻¹¹² for every m up to
> 4,096. A degenerate rise is therefore not an event to budget; it is a row that costs one exact score.

## 3. §3.2, the fourth condition (the rotation is computed in floating point)

Replace the bullet's first sentence ("The polar factor P* … so the width carries η + n^1.5·2⁻⁵² as slack") by:

> - The rotation is computed in floating point. `haar_rotation` accumulates m Householder reflectors in f64. Each
>   application of a reflector to a row q errs by at most (4n + 6)·2⁻⁵³·‖q‖, n the reflector's length, whatever the
>   reflector's vector. Hence the stored R̃ satisfies ‖R̃ − R‖_F ≤ ε_Q = (2m² + 8m)·√m·2⁻⁵³·(1 + 10⁻⁸) for an exactly
>   orthogonal R: 2.1·10⁻¹¹ at m = 96 and 3.2·10⁻¹⁰ at m = 288 (measured: 5 to 9·10⁻¹⁵ [model: a transcription]). A
>   computed product R̃w errs by at most ε_P‖w‖, ε_P = m^1.5·2⁻⁵³·(1 + 10⁻⁸). With the code computed from the rounded
>   product ỹ = fl(R̃w), the block's unread part is
>
>       ⟨Δ_j, w_j⟩ = κ_j·⟨R̃_jΔ_j, ō_j⟩ − ⟨R_jΔ_j, P e_j⟩ + D_j,     |D_j| ≤ κ_j‖ō_j‖‖Δ_j‖·(3ε_Q + 2ε_P)·(1 + 10⁻⁶),
>
>   with e_j = κ_jō_j − ỹ_j and P the projection orthogonal to R_jw_j. As built no term is named for D_j. It is
>   covered by the part of the weights' allowance e_w,j that the weights' rounding does not use (24% with own tables,
>   74% with combined ones), provided √m_j·(3ε_Q + 2ε_P) ≤ 0.95·2⁻²⁴ (2.9·2⁻²⁴): for blocks of at most 430 (620)
>   positions with the bound above. An uncoded block is covered by the factor 1 + 10⁻⁷ on ȳ_j for m_j ≤ 3,000.

and keep the bullet's second sentence (the factor E[2^Q]) as it is: `open/CLAIMS.md` O8 does not prove it.

## 4. §3.1 or §3.10, *As built*: overflow

> **Overflow.** The estimate e is an f32 sum of c0 and at most four products κ̂_jÂ_j. If it overflows while the
> half-width stays finite, lb = +∞ takes the row in and ub = −∞ leaves it out. This needs two of those five terms
> above 2¹⁰⁰. With the stored tan as in item 1 it cannot happen while |c0| ≤ 10³⁸ and, for every coded block,
> ‖y_j‖‖Δ_j‖ ≤ 10³⁷, κ̂_j·ekw_j ≤ 10³⁷ and η_κ,j ≤ ½: a condition on the magnitudes of the inputs, not on the code. (For
> unit vectors ‖y_j‖‖Δ_j‖ ≤ 2.) Four blocks with ‖y_j‖‖Δ_j‖ = 10³⁸ on a code point do reach it. Every other overflow
> makes the half-width +∞ or NaN, which decides nothing.

*At HEAD:* "… This needs two blocks with cos φ_j below 1.2·10⁻²⁰, one of them below 1.8·10⁻²⁸, when the magnitudes
are at most 10¹⁰: two clamp events at once, of probability below 10⁻¹⁴⁷ under the model."

## 5. Editor's queries to add (chapter 3)

> - `rand_choose` takes no scale when its objective is +∞ or NaN for all six (a rise whose coded positions are all
>   exactly 0 in a block of norm above 6,708, or ‖y‖² overflowing), and the row keeps the previous row's code. The
>   premise of Lemma 3.2.1, that the code is a function of the row's own rotated vector, fails for such a row.
>   `open/CODE-REPAIR.md` takes the first scale unconditionally.
> - `select_knn` panics on a NaN bound (`partial_cmp(..).unwrap()`, q.rs:4293); NaN bounds arise from ∞ − ∞ at an
>   overflow.
> - For a block that is exactly zero the κ grid search subtracts 1 from i64::MIN (mod.rs:1861–1862): a wrap in a
>   release build, a panic with overflow checks.

## 6. Replacement for `../CLAIMS.md` C5 (b) (for its owner; that file was not edited)

> (b) *f32 deterministic levels* (the k-NN refiner, or a cluster opened without the integer state). [proved,
> unrefereed; to first order in u; on Proposition 1.6.8 (ii)] |adet − ŝ| ≤ edet for own and for combined tables,
> for at most six deterministic levels, whatever the signs of the fields' tables.
>
> *Count for combined tables.* Per unit u let s_u = Σ|w_q|·max|E| and T_u the largest magnitude of the group's
> computed table, T_u ≤ s_u·(1 + 4u). The fused chain needs 4u·s_u of `gt.err`'s 8u·s_u. The part's value X satisfies
> |X| ≤ Σ_u T_u + |α|·Σ_u s^m_u + err, so its rounding and the five later sums need 6u·ΣT_u + 6u·|α|·Σs^m_u + 6u·err.
> The allowance's term 4u·mag_u contains 4u·T_u, which the combine does not use (its rounding is relative to the
> combined value and to the centre's term). So 6u·T_u is paid by that 4u·T_u and by 2u of `gt.err`'s remaining
> 4u·s_u; the centre's 6 units come from its own (48 + 2n_p) − 15; the grid terms pay 6u and the casts' 7u from their
> 10⁻⁶ = 16.8u. No lower bound on T_u, and so no property of the tables' signs, is used.

(The tables the fit ships do have entries of both signs in every field, `open/o2_prefix.out`; the build does not
check it, and the count does not need it.)
