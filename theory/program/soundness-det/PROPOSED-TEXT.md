# Text proposed for chapter 1

From the track `soundness-det`, 24 November 2026. Each entry says where the text goes in `theory/01-certificates.md`,
what it replaces, and the text. Nothing in the chapter was edited. Statements and proofs are in `CLAIMS.md` of this
directory, which the entries cite by lemma; all are unrefereed. Whether a tag changes is the editor's decision; the
entries say which tag the new text would carry.

## P1. §1.2, statement 1.2.3

*Replaces* the bullet on h_fix, the paragraph "When the index evaluates this in f32 …" and the paragraph "The gap is
in the floating-point allowances …". The displayed inequality and the first two bullets stay. *Tag of the restated
1.2.3:* [proved, unrefereed], under the conditions named.

> - h_fix = |α|·‖m‖·(DA + ξ_c) + e_inv·(‖q‖ + |α|·‖m‖)·r_max + 4·10⁻⁶ covers the key's rounding or clamp and the f32
>   evaluation of m·r (§1.1), the basis term |Δ·ε| of Lemma 1.2.2, the f32 cast of q·m (at most 9.2·10⁻⁸), and the
>   f64 roundings of the build and the query that are not relative to any term of the bound (`crates/liminal/src/v2/q.rs`
>   line 792).
>
> When the index evaluates this in f32 it adds to the half-width η·`edet`, a bound on the tables' quantisation and
> float error, and `fl` = 16·2⁻²⁴·(|q·m + α·m·r| + |η·ŝ_ℓ|), a bound on the evaluation itself. The integer kernel of
> §1.6 replaces both by its own error term (Lemma 1.6.1).
>
> **The f32 interval contains the score.** [proved, unrefereed] Suppose the centre norm is at most 1.09 and every
> decoded coordinate value is below 3.5 (both asserted by the build), n ≤ 4096, the cluster's key-clamp excess ξ_c is
> at most 40, e_inv ≤ 10⁻⁶, r_max ≥ ‖r‖, and the size condition (S) below holds. Then for every row and every
> deterministic level the f32 lower end is at most q·x, and the f32 upper end at ψ_ℓ ≥ 1 is at least q·x. Each
> allowance pays for the following, and for nothing else:
>
> - |α|·‖m‖·(DA + ξ_c): the key and the f32 evaluation of m·r, for every α. A key is either rounded (error at most
>   half a step) or clamped (error at most ξ_c), never both, and the one not used pays for the f32 cast of h_fix.
> - e_fl = 12·2⁻²⁴·(Σ|w_q| + |α|Σ|w_m|): the rounding of the weights, which is at most 2⁻²⁴·|w_q| + 2·2⁻²⁴·|α·w_m|
>   per coordinate with combined tables and 2⁻²⁴·|w_q| + 3·2⁻²⁴·|α·w_m| with own tables before the weight's last
>   rounding, times a decoded value below 3.5.
> - `edet`: half a step per unit; the float error of the tables (at most 11 units of 2⁻²⁴·Σ|w|·max|E| with own tables,
>   against 56 or more allowed); the fused evaluation of each level's sum; the f32 additions that accumulate the
>   levels' sums (at most five); and, with own tables, the last rounding of each weight.
> - `fl`: the roundings of q·m + α·m·r, of η·ŝ_ℓ, of their sum and of the two ends, 3.1 of its 16 units.
> - 4·10⁻⁶: the cast of q·m and the terms of (S).
>
> (S): the absolute f64 roundings, namely those of q·m, of Vᵀm (in the weights and in ‖D_ℓΔ_V‖), of the encoder's
> error vector, and of z̃ = fl(X·r) (χ·(‖q‖ + |α|‖m‖)·r_max, §1.9, defect 7), sum to at most 3.9·10⁻⁶. Each is of order
> n·2⁻⁵³·(1 + |α|) times sizes of order 1. The code bounds neither |α| nor the basis norms, so (S) is a hypothesis; it
> holds with three orders of magnitude to spare for |α| of order 1 at n = 768.
>
> With own tables, e_fl alone does not cover the weights for decoded values between 3.003 and 3.5 (four roundings,
> 4·3.5 > 12.012); the last rounding is charged to the tables' term. The real inequality above, read with ŝ_ℓ on the
> own path's f32 weights, therefore needs 2⁻²⁴·Σ|w|·max|E| added to e_fl in that range. The default path, with
> combined tables, is not affected.

## P2. §1.2, As built, the bullet "The query weights"

*Replaces* the two sentences from "The term η·e_fl = …" to "… and found no error within that condition."

> The term η·e_fl = η·12·2⁻²⁴·(Σ|w_q| + |α|Σ|w_m|) (`ewdet`, q.rs line 791) covers them while the largest decoded
> coordinate value is at most 6.0 on the path with combined tables (two roundings on the centre's side) and 3.0 on the
> path with own tables (four). The kernel referee's count, (1 to 2)·2⁻²⁴ per weight, gave 24 and 6; the count of the
> soundness track (`program/soundness-det/CLAIMS.md`, Lemma A2 and Finding A2) finds a coordinate [model] at 1.14
> times e_fl's share for a decoded value of 3.5 with own tables. The build asserts 3.5, so on the path with own tables
> the weight's last rounding is covered by the tables' error bound and not by e_fl.

## P3. §1.6, the tables and the paragraph after Lemma 1.6.1

*Replaces* the sentence "The step is chosen so that the clamp never acts: … within the float term." *with:*

> The step is chosen so that the clamp never acts: σ ≥ (largest unit range)·(1 + 1/512)/65,535 keeps every entry
> below 65,440, provided the float error of t_u(v) − b_u, which is relative to Σ|w|·max|E| and not to the unit's range,
> is small against that range. It is when every field's values straddle zero, as the tree centroids and the ±δ stages
> do; the code does not assert it. A slightly negative t_u(v) − b_u rounds to 0 within the float term.

*Replaces* the paragraph "So the query can work with the integer Θ … (Editor's query 24)." *with:*

> So the query can work with the integer Θ in place of ŝ_ℓ at a known cost δ_ℓ. That the built δ_ℓ and B_ℓ satisfy
> (1) is [proved, unrefereed] (`program/soundness-det/CLAIMS.md`, Lemmas A3, B1 and B2). On the path with own tables
> an entry is within min(σ/2, 2·Σ|w|max|E|) + 10·2⁻²⁴·Σ|w|max|E| of its ideal value (the fused chain 4; the
> subtraction, the reciprocal of the step and the product, 3 on a difference of up to twice that magnitude), the f32 cast of the part's offset adds 1, and the allowance is
> 48 + 2n_p ≥ 56. The built B_ℓ is the f64 sum of the f32 offsets, and its difference from the exact sum of the units'
> offsets is that eleventh unit, so (1) holds with the built B_ℓ. It also holds with δ°_ℓ = δ_ℓ/(1 + 10⁻⁶)² in place
> of δ_ℓ. The f32 cast of each bound leaves δ°_ℓ's grid term 3·10⁻⁸ of a step below half a step per unit; the float
> term pays for it, because a unit whose error reaches half a step has Σ|w|max|E| ≥ σ/4. The combined path is
> Proposition 1.6.8.

## P4. §1.6, Lemma 1.6.2

*Replaces* the statement's "to first order in ū" by nothing (the claim holds exactly), and the proof. *Tag unchanged.*

> **Lemma 1.6.2** (the thresholds in f64). [proved, unrefereed] Let ū = 2⁻⁵³, and let η, m·r, α, q·m, h_fix and σ be
> f32 values, exact in f64, with no f64 underflow or overflow. Then the argument of the ceiling in T_in is at least
> K_in/σ, and the argument of the floor in T_out is at most K_out/σ, for any tol and any dial.
>
> *Proof.* Write mag = |t| + h_fix + |q·m| and a = α·m·r, which is exact in f64 (two f32 factors). The caller's
> c_in = fl(fl(fl(t − tol) + h_fix) − q·m) differs from its exact value by at most
> ū(1 + 2ū)(3|c_in| + 2h_fix + 2|q·m|), using |t − tol| ≤ |c_in| + h_fix + |q·m|; c_out by at most
> ū(1 + ū)(2|c_out| + |q·m|), whatever ψ_max is, because ψ_max·h_fix is exact. The subtraction of a, fl(1/η), fl(1/σ)
> and two products are five relative roundings, so with γ₅ = 5ū/(1 − 5ū)
>
>     |y − K/σ| ≤ 8.03ū·|y| + ū·(3.001|a| + 2.001(h_fix + |q·m|))/(ησ).
>
> The computed slack is at least 127.99ū·(mag + |a|)/(ησ) (seven roundings), the relative term is exactly 128ū·|y|,
> and the two additions lose at most 2.01ū(|y| + slack). So the argument of the ceiling exceeds K_in/σ by at least
> 117.96ū·|y| + 124.9ū·(mag + |a|)/(ησ) ≥ 0, and the argument of the floor is below K_out/σ by as much. ∎

*In "Status and sources", Lemma 1.6.2:* replace "It is first order in ū, as the report gives it" by "The report's
proof is first order in ū; the proof above keeps every term (`program/soundness-det/CLAIMS.md`, Lemma B4; 400,000
cases against exact rationals, 0 violations [model])".

## P5. §1.6, Lemma 1.6.3 and the sentence after it

*Replaces* parts (i) and (ii) of the statement and of the proof, and the sentence "The report takes δ°_ℓ still to
bound the error in (1) … (Editor's query 16)." Part (iii) stays. *Tag unchanged.*

> (i) σ·Rout_ℓ(c_ν) ≥ B_ℓ + δ_ℓ + ψ_ℓ·X_ℓ(c_ν) − 2.0004ū·(|B_ℓ| + δ_ℓ) ≥ B_ℓ + δ°_ℓ + ψ_ℓ·X_ℓ(c_ν);
>
> (ii) σ·Rin_ℓ(c_ν) ≥ X_ℓ(c_ν) + δ_ℓ − B_ℓ − 1.0002ū·|B_ℓ| ≥ X_ℓ(c_ν) + δ°_ℓ − B_ℓ, for B_ℓ of either sign;
>
> *Proof.* (ii) Let Q = (X + δ − B)/σ. The code rounds X + δ, subtracts B and divides: the computed quotient is at
> least Q − 3.01ū|Q| − 1.0001ū|B|/σ, the last term because X + δ is rounded before B is subtracted. `up` adds at least
> 0.999·10⁻¹²·(|Q| + 1), which covers the relative term. (i) The same with ψ_ℓ·X and B + δ each rounded before they
> are added: the loss is 2.0002ū|B + δ|/σ. In both, the second inequality is δ_ℓ − δ°_ℓ ≥ 1.99·10⁻⁶·δ_ℓ ≥
> 2.0004ū(|B_ℓ| + δ_ℓ), which holds because δ_ℓ contains at least 3.9·2⁻²⁴·|B_ℓ| of float allowance.
>
> So `up` and the slack of δ_ℓ together cover the margins for either sign of B_ℓ, and δ°_ℓ still bounds the error in
> (1) (after Lemma 1.6.1). Theorem 1.6.4's hypotheses on the margins and on (1) therefore hold for the build
> (`program/soundness-det/CLAIMS.md`, Lemmas B1–B3; 200,017 margins against exact rationals, a third with B_ℓ ≥ 0,
> 0 violations [model]).

*In the section's opening paragraph*, "two steps remain hypotheses (Editor's queries 16 and 24), one proof is first
order (query 19)" would become "its hypotheses are argued in Lemmas 1.6.1–1.6.3, all unrefereed".

## P6. §1.6, "Full vectors"

*Replaces* the paragraph's last sentence, "The gap: the float32 rounding bound is stated in code, and no written
source proves it." *Tag would become* [proved, unrefereed].

> The f32 product passes each term through at most h = ⌈⌊n/16⌋/2⌉ + 5 + (n mod 16) rounded operations (a fused chain
> on two 16-lane accumulators, their sum, a reduction four additions deep, then the last n mod 16 dimensions one at a
> time), so its error is at most ((1 + 2⁻²⁴)^h − 1)·Σ|q_i x_i| ≤ h·2⁻²⁴·(1 + 1.01h·2⁻²⁴)·‖q‖‖x‖. The coded bound,
> (⌊n/16⌋ + 6 + n mod 16)·2⁻²⁴·‖q‖·√x₂·1.01 + 10⁻¹² (`full_err_qn`, q.rs line 1057), exceeds it by at least
> 0.99·10⁻¹², which covers the f64 additions t ± e, for n ≤ 4096 and ‖q‖·√x₂ ≤ 4,000
> (`program/soundness-det/CLAIMS.md`, Lemma C1). On AVX-512 the depth of the 16-lane reduction is the compiler's
> lowering of `_mm512_reduce_add_ps`, taken as pairwise; the AVX2 kernel writes its reduction out. In a transcription
> of both orders, 9,580 cases with exact products reached 0.955 of the proved bound and 0.480 of the coded one, with
> none above either [model].

## P7. §1.9

*Defect 7, appended to "At 041729cf3: open."* The defect stays open; the table's "Proposed repair" cell would read
"add 2(n + 2)·2⁻⁵³·‖|V||X|‖_F to e_inv".

> *Analysis* (`program/soundness-det/CLAIMS.md`, Lemma D1, [proved, unrefereed]). ‖ε‖/‖r‖ ≤ e_inv − 10⁻¹² + χ with
> χ = 2γ_{n+2}·‖|V||X|‖_F, which covers the rounding of z̃, of the defect, of the f64 basis and of r. So e_inv is a
> proved bound only when χ ≤ 10⁻¹², which needs n ≤ 270 at best; at n = 768 and condition 227, χ ≈ 1.8·10⁻⁹ [model].
> The 4·10⁻⁶ of the levels' fixed term covers the excess while (‖q‖ + |α|‖m‖)·r_max ≤ 2,100, which no assertion
> secures for large |α|. The +10⁻⁹ of `NuCut` does not cover it in the worst case: it would need
> (‖q‖ + |α|‖m‖)·r_max ≤ 0.55. So the statement above, that these margins absorb the missing rounding, is not proved
> for the norm sort. No row above e_inv was found: in 2,000 rows with ε in exact rationals (n ≤ 128, condition to
> 10⁶) the largest ‖ε‖/‖r‖ was 0.79·e_inv, and 0.022·e_inv at condition 227 [model]; the worst-case count assumes n
> aligned rounding errors. The repair is to add χ to e_inv at build, about 2·10⁻⁹ at n = 768.

*Defect 2, appended to "At 041729cf3: repaired".*

> The rounding counts are now proved (`program/soundness-det/CLAIMS.md`, Lemma E3, [proved, unrefereed]): the exact
> squares exceed the computed differences by at most (4n + 9.1)·2⁻⁵³·‖q‖² (ρ_⊥, with an anchor of norm 1 within
> 10⁻¹²), (4n + 11.1)·2⁻⁵³·‖q‖² (s1) and 2|rm|·(2.5n + 5.1)·2⁻⁵³·‖q‖ + 3.01·2⁻⁵³·(ρ_⊥² + rm²) (rp), each inside the coded
> slack. The comments' own intermediate counts (4n + 8, 4n + 10, 2.5n + 4) are one or two units short of these and
> the slacks cover the difference. 12,750 cases against exact rationals: 0 short [model].

*Defect 5, appended to "At 041729cf3: repaired".*

> The comment's bound is now proved (`program/soundness-det/CLAIMS.md`, Lemma E1, [proved, unrefereed]): the f32
> evaluation is within 4·2⁻²⁴·(1 + ‖m‖)·‖m‖·(1 + 2·10⁻⁶) of ‖m‖ã − ‖m‖², at most 4.983·10⁻⁷·‖m‖ for ‖m‖ ≤ 1.09. The
> sweep over every key and 18,005 centre norms reached 0.918 of the bound [model]. The margin is 1.7·10⁻⁹·‖m‖, so
> CENTRE_NORM_MAX cannot be raised past 1.097 without a wider DA.

## P8. Editor's queries

*Query 16, appended.*

> *Settled, pending a referee,* by `program/soundness-det/CLAIMS.md`, Lemmas B2 and B3: (ii) holds for B_ℓ of either
> sign with a loss of 1.0002ū|B_ℓ|; δ°_ℓ bounds (1), although its grid term is 3·10⁻⁸ of a step short per unit after
> the f32 casts, because the float term covers the shortfall.

*Query 19, appended.*

> *Settled, pending a referee,* for Lemma 1.6.2: `CLAIMS.md`, Lemma B4, keeps every order; the constants of the
> first-order proof stand. For the tables: Lemma A3 gives 11 units with own tables, where the referee counted 9, and
> writes the combined path's count with mag_u as the code computes it (`kern.rs` line 1024).

*Query 24, appended.*

> *Settled, pending a referee,* by `CLAIMS.md`, Lemma B1: the per-part bound is proved for σ·S + (the f32 offset), so
> (1) holds with the built B_ℓ.

*Query 26, appended.*

> The soundness track proposes the restatement with DA + ξ_c and a proof of the f32 form under stated conditions
> (`program/soundness-det/PROPOSED-TEXT.md`, P1; `CLAIMS.md`, Theorem A). Two conditions are not asserted by the
> code: the size condition (S), and, with own tables, a decoded value at most 3.003 if e_fl is to stand alone.
