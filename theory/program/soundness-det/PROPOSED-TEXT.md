# Text proposed for chapter 1

From the track `soundness-det`, 24 November 2026, revised after the referee's report 1
(`referee/referee-1.md`). Each entry says where the text goes in `theory/01-certificates.md`, what it replaces, and
the text. Nothing in the chapter was edited. Statements and proofs are in `CLAIMS.md` of this directory. Whether a
tag changes is the editor's decision. The referee found B2, B3, B4, D1, E1, E2, Finding A2 and C1 for `dot_f16` on
AVX2 correct as written; Theorem A, B1, B5, C1 as extended and E3's commentary were restated after its report, and
those restatements (and Lemma E4) have been read by no one else.

**New symbols** the text below needs in the chapter's symbol table (none collides with chapters 0–1: χ, γ, D and M
are avoided): v_max, the largest magnitude a deterministic coordinate decodes to; v′_max, the largest sum over a
coordinate's fields of each field's largest magnitude; e_z = 2(n + 2)·2⁻⁵³/(1 − (n + 2)·2⁻⁵³)·‖|V||X|‖_F, the bound on
the rounding of z̃; δqv_c and δmv_c, the f64 errors of Vᵀq and Vᵀm in coordinate c; dust, the sum defined in P1;
E_c = z̃_c − η·√λ_c·(decoded value), the absolute coding error.

## P1. §1.2, statement 1.2.3

*Replaces* the bullet on h_fix, the paragraph "When the index evaluates this in f32 …" and the paragraph "The gap is
in the floating-point allowances …". The displayed inequality and the first two bullets stay. *Tag proposed for the
restated 1.2.3:* [proved, unrefereed] (the theorem's hypotheses were restated after the referee's report).

> - h_fix = |α|·‖m‖·(DA + ξ_c) + e_inv·(‖q‖ + |α|·‖m‖)·r_max + 4·10⁻⁶ covers the key's rounding or clamp and the f32
>   evaluation of m·r (§1.1), the basis term |Δ·ε| of Lemma 1.2.2, the f32 cast of q·m (at most 9.2·10⁻⁸), and the
>   dust defined below (`crates/liminal/src/v2/q.rs` line 792).
>
> When the index evaluates this in f32 it adds to the half-width η·`edet`, a bound on the tables' quantisation and
> float error, and `fl` = 16·2⁻²⁴·(|q·m + α·m·r| + |η·ŝ_ℓ|), a bound on the evaluation itself. The integer kernel of
> §1.6 replaces both by its own error term (Lemma 1.6.1).
>
> **The f32 interval contains the score.** [proved, unrefereed] Suppose:
>
> (a) n ≤ 2048 and n is a multiple of 32 (asserted on every levelled query, `crates/liminal/src/v2/setup.rs` lines
> 17–18 and 57–58), and there are at most six deterministic levels of at most 64 units (asserted);
>
> (b) 0 < ‖m‖ ≤ 1.09 (asserted);
>
> (c) v_max < 3.5·(1 + 4·2⁻²⁴) (asserted by `DetTab::new` up to two f32 roundings), and v′_max ≤ 8.3 (not asserted;
> v′_max = v_max = 2.778 for the shipped tree tables);
>
> (d) every row has norm at most 41, so that ξ_c ≤ 40 (not asserted);
>
> (e) no f32 or f64 operation of the evaluation underflows or overflows;
>
> (f) dust ≤ 3.9·10⁻⁶ (not asserted), where, with δmv_c ≤ (n + 1)·2⁻⁵³·‖V_c‖‖m‖·(1 + 10⁻¹²) and δqv_c = 2·2⁻⁵³|(Vᵀq)_c|
> for a query whose f16 values are below 2 before its scaling (for other queries δqv_c has a further term
> 2⁻⁵³·Σ_i|V_ci|·(|q_i| + 2·2^(−sh)); this case follows the referee's sketch and is unrefereed),
>
>     dust = n·2⁻⁵³·‖q‖‖m‖·(1 + 10⁻¹²)
>          + v_max·η·Σ_c √λ_c·(δqv_c + |α|·δmv_c)
>          + Σ_c (δqv_c + |α|·δmv_c)·|E_c|
>          + ‖D_ℓΔ_V‖·max(0, 24.6·2⁻⁵³·η·‖(√λ_c/D_ℓ,c)_c‖ − 0.99·10⁻¹²)
>          + (‖q‖ + |α|‖m‖)·r_max·max(0, e_z + 6.1·2⁻²⁴·e_inv − 0.9·10⁻¹²).
>
> (*Note, 24 November 2026:* this constant was 28.1, counting two rounded products in the encoder's `s * sig * val`; s and sig_c are f32 values whose product is exact in f64, so 24.6, the referee's count, is the one the code supports. Chapter 1, Editor's query 30.)
>
> Then for every row and every deterministic level the f32 lower end is at most q·x, and the f32 upper end at
> ψ_ℓ ≥ 1 is at least q·x. (r_max ≥ ‖r‖ is not a hypothesis: it follows from (b), (d) and the key's bound.) The
> allowances pay as follows:
>
> - |α|·‖m‖·(DA + ξ_c): the key and the f32 evaluation of m·r, for every α. A key is either rounded (error at most
>   half a step) or clamped (error at most ξ_c), never both, and the one not used pays for the f32 cast of h_fix.
> - e_fl = 12·2⁻²⁴·(Σ|w_q| + |α|Σ|w_m|): the rounding of the weights, at most 2⁻²⁴·|w_q| + 2·2⁻²⁴·|α·w_m| per
>   coordinate with combined tables and 2⁻²⁴·|w_q| + 3·2⁻²⁴·|α·w_m| with own tables before the weight's last rounding,
>   times a decoded value of at most v_max; and, with combined tables, 1.01·2⁻²⁴·v′_max·Σ|w_q| of the f32 additions
>   that accumulate the levels' sums, which the tables' term cannot carry for the first three levels.
> - `edet`: half a step per unit; the float error of the tables (at most 11 units of 2⁻²⁴·Σ|w|·max|E| with own tables,
>   against 56 or more allowed); the fused evaluation of each level's sum; the rest of the additions that accumulate
>   the levels' sums (at most five); and, with own tables, the last rounding of each weight.
> - `fl`: the roundings of q·m + α·m·r, of η·ŝ_ℓ, of their sum and of the two ends, 3.1 of its 16 units.
> - 4·10⁻⁶: the cast of q·m and the dust.
>
> The dust collects the f64 roundings that are absolute and grow with 1 + |α|. For |α| of order 1 at n = 768 it is
> below 10⁻⁸, the largest term being e_z·(‖q‖ + |α|‖m‖)·r_max with e_z ≈ 1.8·10⁻⁹ [model] (§1.9, defect 7). The code
> bounds neither |α| nor the basis norms. Because Lemma 1.1.1 holds for every α, a clamp on α would secure (f) at no
> cost in soundness.
>
> With own tables, e_fl alone does not cover the weights for v_max between 3.003 and 3.5 (four roundings,
> 4·3.5 > 12.012); the last rounding is charged to the tables' term. The real inequality above, read with ŝ_ℓ on the
> own path's f32 weights, therefore needs 2⁻²⁴·Σ|w|·max|E| added to e_fl in that range. The shipped tables have
> v_max = 2.778, so no index built from a shipped fit is in that range, and the default path, with combined tables,
> is not affected at any v_max < 6.

## P2. §1.2, As built, the bullet "The query weights"

*Replaces* the two sentences from "The term η·e_fl = …" to "… and found no error within that condition."

> The term η·e_fl = η·12·2⁻²⁴·(Σ|w_q| + |α|Σ|w_m|) (`ewdet`, q.rs line 791) covers them while the largest decoded
> coordinate value is at most 6.0 on the path with combined tables (two roundings on the centre's side) and 3.0 on the
> path with own tables (four). The build asserts 3.5; the shipped tree tables decode to at most 2.778. Between 3.0 and
> 3.5, on the path with own tables, the weight's last rounding is covered by the tables' error bound and not by e_fl.

*Adds to "Status and sources", 1.2.3:*

> The kernel referee's count for the weights, (1 to 2)·2⁻²⁴ per weight, gave limits of 24 and 6 for the decoded
> value; the soundness track's count (`program/soundness-det/CLAIMS.md`, Lemma A2 and Finding A2, confirmed by its
> referee) gives 6.0 and 3.0, with a coordinate [model] at 1.14 times e_fl's share for a hypothetical decoded value
> of 3.5 with own tables.

## P3. §1.6, the tables and the paragraph after Lemma 1.6.1

*Replaces* the sentence "The step is chosen so that the clamp never acts: … within the float term." *with:*

> The step is chosen so that the clamp never acts: if every deterministic field straddles zero (the least of its 16
> values is at most 0 and the largest at least 0), then σ ≥ (largest unit range)·(1 + 1/512)/65,535 keeps every entry
> below 65,408, and an entry's float error is below 0.04 steps, so the bound `qsum` on the sum of the units' largest
> entries holds. The condition is needed, because the float error of t_u(v) − b_u is relative to Σ|w|·max|E| and not
> to the unit's range. It holds for the shipped tree tables and the ±δ stages; the code does not assert it. A
> slightly negative t_u(v) − b_u rounds to 0 within the float term.

*Replaces* the paragraph "So the query can work with the integer Θ … (Editor's query 24)." *with:*

> So the query can work with the integer Θ in place of ŝ_ℓ at a known cost δ_ℓ. That the built δ_ℓ and B_ℓ satisfy
> (1), given the straddle condition on the path with own tables, is [proved, unrefereed]
> (`program/soundness-det/CLAIMS.md`, Lemmas A3, B1 and B2). On the path with own tables an entry is within
> min(σ/2, 2·Σ|w|max|E|) + 10·2⁻²⁴·Σ|w|max|E| of its ideal value (the fused chain 4; the subtraction, the reciprocal of
> the step and the product, 3 on a difference of up to twice that magnitude), the f32 cast of the part's offset adds
> 1, and the allowance is 48 + 2n_p ≥ 56. The built B_ℓ is the f64 sum of the f32 offsets, and its difference from
> the exact sum of the units' offsets is that eleventh unit, so (1) holds with the built B_ℓ. It also holds with
> δ°_ℓ = δ_ℓ/(1 + 10⁻⁶)² in place of δ_ℓ. The f32 cast of each bound leaves δ°_ℓ's grid term 3·10⁻⁸ of a step below
> half a step per unit; the float term pays for it, because a unit whose error reaches half a step has
> Σ|w|max|E| ≥ σ/4. The combined path is Proposition 1.6.8.

## P4. §1.6, Lemma 1.6.2

*Replaces* the statement's "to first order in ū" by nothing (the claim holds exactly), and the proof. *Tag unchanged*
(the referee found the proof correct).

> **Lemma 1.6.2** (the thresholds in f64). [proved, unrefereed] Let ū = 2⁻⁵³, and let η, m·r, α, q·m, h_fix and σ be
> f32 values, exact in f64, with no f64 underflow or overflow. Then the argument of the ceiling in T_in is at least
> K_in/σ, and the argument of the floor in T_out is at most K_out/σ, for any tol and any dial.
>
> *Proof.* Write mag = |t| + h_fix + |q·m| and a = α·m·r, which is exact in f64 (two f32 factors). The caller's
> c_in = fl(fl(fl(t − tol) + h_fix) − q·m) differs from its exact value by at most
> ū(1 + 2ū)(3|c_in| + 2h_fix + 2|q·m|), using |t − tol| ≤ |c_in| + h_fix + |q·m|; c_out by at most
> ū(1 + ū)(2|c_out| + |q·m|), whatever ψ_max is, because ψ_max·h_fix is exact. The subtraction of a, fl(1/η), fl(1/σ)
> and two products are five relative roundings, so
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
> (1) (after Lemma 1.6.1). Theorem 1.6.4's hypotheses on the margins and on (1) are therefore proved for the build,
> given that no entry is clamped: on the path with own tables that is the straddle condition of the tables'
> paragraph, which the code does not assert (`program/soundness-det/CLAIMS.md`, Lemmas B1–B3; 200,017 margins against
> exact rationals, a third with B_ℓ ≥ 0, 0 violations [model]).

*In the section's opening paragraph*, "two steps remain hypotheses (Editor's queries 16 and 24), one proof is first
order (query 19)" would become "its hypotheses are argued in Lemma 1.6.1 (refereed; its use with the built B_ℓ and
δ_ℓ is unrefereed) and Lemmas 1.6.2 and 1.6.3; one condition on the tables, that every field straddles zero, is not
asserted by the code".

## P6. §1.6, "Full vectors"

*Replaces* the paragraph's last sentence, "The gap: the float32 rounding bound is stated in code, and no written
source proves it." *Tag proposed:* [proved, unrefereed] for the AVX2 build; for the AVX-512 build a proof under the
named hypothesis (R) below, and the tag should say so until (R) is checked.

> Two kernels compute the f32 score, and every caller compares it with the same coded bound,
> (N + 6 + n mod 16)·2⁻²⁴·‖q‖·√x₂·1.01 + 10⁻¹² with N = ⌊n/16⌋ (`full_err_qn`, q.rs line 1057). `dot_f16`, one row at
> a time, passes each term through at most h = ⌈N/2⌉ + 5 + (n mod 16) rounded operations (a fused chain on two
> accumulators, their sum, a reduction, then the last n mod 16 dimensions one at a time). `dot_f16_x4`, four rows a
> pass, which makes the bulk decisions of a threshold query and the scores of the exact scan (`decide_full_from`,
> `decide_full_packed`, `topk_f16`), has one accumulator per row and passes each term through at most
> h₄ = N + 4 + (n mod 16). The error of either is at most ((1 + 2⁻²⁴)^h′ − 1)·Σ|q_i x_i| with its own count h′. The
> coded count is about twice h but only h₄ + 2: for `dot_f16_x4` it has two units to spare at every n. It exceeds the
> proved bound of either kernel by at least 0.99·10⁻¹², which covers the f64 additions t ± e, for n ≤ 4096 and
> ‖q‖·√x₂ ≤ 4,000 (`program/soundness-det/CLAIMS.md`, Lemma C1). **(R)** On AVX-512 the count assumes that
> `_mm512_reduce_add_ps` adds its 16 lanes as a tree of depth 4. For `dot_f16_x4` the coded bound allows depth at
> most 6, so (R) is needed at every n; for `dot_f16` only below n = 320. (R) has not been checked against a binary or
> the toolchain's source. The AVX2 kernels write their reductions out and need no assumption. In transcriptions of
> both builds of both kernels, 19,280 cases with exact products gave none above the coded bound or the proved one;
> `dot_f16_x4` reached 0.9636 of the coded bound at n = 4096 (0.8618 at n = 768) and `dot_f16` 0.4799 [model].

## P7. §1.9

*Defect 7, appended to "At 041729cf3: open."* The defect stays open; the table's "Proposed repair" cell would read
"add e_z to e_inv".

> *Analysis* (`program/soundness-det/CLAIMS.md`, Lemma D1; found correct by its referee). ‖ε‖/‖r‖ ≤ e_inv − 10⁻¹² + e_z
> with e_z = 2(n + 2)·2⁻⁵³/(1 − (n + 2)·2⁻⁵³)·‖|V||X|‖_F, which covers the rounding of z̃, of the defect, of the f64
> basis and of r. So e_inv is a proved bound only when e_z ≤ 10⁻¹², which needs n ≤ 270 at best; at n = 768 and
> condition 227, e_z ≈ 1.8·10⁻⁹ [model]. The 4·10⁻⁶ of the levels' fixed term covers the excess while
> (‖q‖ + |α|‖m‖)·r_max ≤ 2,100, which no assertion secures for large |α|. The +10⁻⁹ of `NuCut` does not cover it in
> the worst case: it would need (‖q‖ + |α|‖m‖)·r_max ≤ 0.55. So the statement above, that these margins absorb the
> missing rounding, is not proved for the norm sort. No row above e_inv was found: in 2,000 rows with ε in exact
> rationals (n ≤ 128, condition to 10⁶) the largest ‖ε‖/‖r‖ was 0.79·e_inv, and 0.022·e_inv at condition 227; at
> n = 768 and condition 250 the referee's eight rows reached 0.017·e_inv [model]. The worst-case count assumes n
> aligned rounding errors. The repair is to add e_z to e_inv at build, about 2·10⁻⁹ at n = 768.

*Defect 2, appended to "At 041729cf3: repaired".*

> The rounding counts are now proved (`program/soundness-det/CLAIMS.md`, Lemma E3; the lemma found correct by its
> referee): the exact squares exceed the computed differences by at most (4n + 6.1)·2⁻⁵³·‖q‖² (ρ_⊥, with an anchor of
> norm 1 within 10⁻¹²), (4n + 8.1)·2⁻⁵³·‖q‖² (s1) and 2|rm|·(2.5n + 5.1)·2⁻⁵³·‖q‖ + 3.01·2⁻⁵³·(ρ_⊥² + rm²) (rp), each
> inside the coded slack. The comments' counts for ρ_⊥ and s1 (4n + 8 and 4n + 10) are right; the comment for rm
> (2.5n + 4, q.rs lines 936–937) is one rounding short, and the coded 3n + 8 covers it. 12,750 cases against exact
> rationals: 0 short [model].

*Defect 5, appended to "At 041729cf3: repaired".*

> The comment's bound is now proved (`program/soundness-det/CLAIMS.md`, Lemma E1; found correct by its referee): the
> f32 evaluation is within 4·2⁻²⁴·(1 + ‖m‖)·‖m‖·(1 + 2·10⁻⁶) of ‖m‖ã − ‖m‖², at most 4.983·10⁻⁷·‖m‖ for ‖m‖ ≤ 1.09. The
> sweep over every key and 18,005 centre norms reached 0.918 of the bound [model]. The margin is 1.7·10⁻⁹·‖m‖, so
> CENTRE_NORM_MAX cannot be raised past 1.097 without a wider DA.

## P8. Editor's queries

*Query 16, appended.*

> *Settled* by `program/soundness-det/CLAIMS.md`, Lemmas B2 and B3 (found correct by that track's referee): (ii)
> holds for B_ℓ of either sign with a loss of 1.0002ū|B_ℓ|; δ°_ℓ bounds (1), although its grid term is 3·10⁻⁸ of a
> step short per unit after the f32 casts, because the float term covers the shortfall.

*Query 19, appended.*

> *Settled* for Lemma 1.6.2: `CLAIMS.md`, Lemma B4, keeps every order; the constants of the first-order proof stand.
> For the tables: Lemma A3 gives 11 units with own tables, where the kernel referee counted 9, and writes the
> combined path's count with mag_u as the code computes it (`kern.rs` line 1024); the constants of the combined count
> beyond their leading terms rest on the track's numerical check.

*Query 24, appended.*

> *Settled* by `CLAIMS.md`, Lemma B1: the per-part bound is proved for σ·S + (the f32 offset), so (1) holds with the
> built B_ℓ, given the straddle condition on the path with own tables.

*Query 26, appended.*

> The soundness track proposes the restatement with DA + ξ_c and a proof of the f32 form
> (`program/soundness-det/PROPOSED-TEXT.md`, P1; `CLAIMS.md`, Theorem A). Five conditions it uses are not asserted by
> the code: the bound on the dust, which grows with |α|; a row norm of at most 41 (ξ_c ≤ 40); v′_max ≤ 8.3, where the
> code asserts only v_max < 3.5; that every deterministic field straddles zero (integer path with own tables); and,
> for the proof as refereed, a query whose f16 values are below 2 before scaling (the extension to other queries is
> written but unrefereed). A sixth point is not a condition of the theorem: with own tables e_fl stands alone only
> for v_max ≤ 3.003. e_inv ≤ 10⁻⁶ and r_max ≥ ‖r‖, hypotheses of the first version, are no longer needed.
