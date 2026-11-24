# Referee's report 1 on `soundness-det/CLAIMS.md`

24 November 2026. Refereed: `CLAIMS.md`, `NOTEBOOK.md`, `PROPOSED-TEXT.md`, the Python checks and their outputs, against
the code at HEAD (52736f1; `crates/` is unchanged since 01cb279, so the tree the claims read at 7fd1f08 is the tree
read here). Paths below are relative to `crates/liminal/src/`. Nothing outside this directory was edited, nothing was
committed, and no Rust was built or run.

A repair or restatement written in this report is the referee's own and is [proved, unrefereed] (or a sketch, where it
says so) until someone else reads it. Every numerical result here is [model]: Python transcriptions, not the binary.

## 1. Verdicts

| Claim | Verdict | Repairs (section 2) |
|---|---|---|
| Theorem A (f32 interval contains q·x) | **Correct with repairs.** The decomposition, Lemmas A1, A2, A5, A6 and the assembly are right as written. The statement's hypotheses need repair, and three counts need correcting; none changes the conclusion for an index the code accepts | R1, R2, R3, R4, R5 |
| Finding A2 (`ewdet` comment false for own tables) | **Correct**, verified independently: 1.141341 on the claimed coordinate. One fact is missing: with the shipped tree tables the decoded maximum is 2.778 < 3.003, so no index built from a shipped fit is in the affected range | R6 |
| B1 (Lemma 1.6.1 with built B_ℓ) | Correct, under H4b on the own path | R7 (H4b restated) |
| B2 (δ°_ℓ bounds (1)) | Correct. The case split on Sa_u against σ is needed and is right | — |
| B3 (Lemma 1.6.3 (i), (ii), either sign) | Correct | — |
| B4 (Lemma 1.6.2 to all orders) | Correct | — |
| B5 (integer decisions sound) | Correct given Theorem A as repaired; it rests on Theorem 1.6.4 and Proposition 1.6.7, which stay [proved, unrefereed], and on H4b for 1.6.7's hypothesis on Θ | R7 |
| C1 (`full_err_qn`) | **Correct for `dot_f16`, incomplete as a claim about the full-vector step.** The bulk decisions use `dot_f16_x4`, which the lemma does not cover and for which the coded count has 2 units of room, not half. The remark that the coded count is "about twice" what is needed is wrong for that kernel | R8 |
| D1 (‖ε‖/‖r‖ ≤ e_inv − 10⁻¹² + χ) | Correct. The two conclusions (covered by the 4·10⁻⁶ under (S); not proved for `NuCut`'s 10⁻⁹) are correct and stand without the Rust outputs | R9 (index of γ, notation) |
| E1 (m·r in f32) | Correct | — |
| E2 (the key) | Correct | — |
| E3 (`root_up`) | Lemma correct. The remark that the comments at q.rs 279–281 and 928–929 are short is wrong; only the count at q.rs 936 is | R10 |

No claim is wrong in its conclusion. No counterexample to any stated inequality was found in 69,432 end-to-end
interval checks, 6,204 full-vector cases and the re-runs.

## 2. Required repairs

**R1. H3 is not what the code asserts.** `DetTab::new` (v2/mod.rs 296–297) asserts
top = max_j (max|cent_j| + Σ_st |delta_j,st|) < 3.5 for j ∈ {1, 2, 4}. H3 states "the sum over its fields of the largest
|table value| is M < 3.5", and calls it asserted. These are different quantities. The first bounds the decoded value
(up to the f32 rounding of the tree steps at mod.rs 820, at most two roundings of about 2⁻²⁴·2.7 each, which the
assertion does not count). The second is larger in general and is what Lemma A3 (c) uses
(Sa^q_0 + Sa^q_1 + Sa^q_2 ≤ M·Σ|wq_c|) and what Finding A2's repair term u·Σ_p Sa_p is bounded by.
Repair: split H3 into H3a, |V_c| ≤ M with M = top + 4·2⁻²⁴·top (asserted, up to that rounding), used by Lemma A2; and
H3b, the sum over a coordinate's fields of the largest |field value| is at most M′ (not asserted), used by A3 (c). A3 (c)
then reads 1.01u·M′·Σ|wq_c|, which is inside the 8.48u·Σ|wq_c| that Lemma A2 leaves while M′ ≤ 8.3. For the shipped
tables M′ = top = 2.778251 (`ref_tables_shipped.py`), because each tree step is largest on the outermost leaf.

**R2. The query condition in H7 is a real restriction and the theorem's scope must say so.** `group_q2r` takes the
one-rounding branch only when every f16 value of the query *before* its scaling is below 2 in magnitude (q.rs 461; `q16`
is cloned unscaled by `Prep2::scaled`, q.rs 188). A query far from unit norm takes the other branch (q.rs 463–471), where
`qv` is fl(L + H) of two separately rounded parts, and the crate tests such queries
(`queries_far_from_unit_norm_answer_exactly`, v2/e2e.rs 145, norms 366 down to 0.001). For them
|qv_c − qv*_c| ≤ ū(|H_c| + |L_c| + |qv_c|), which is absolute and not relative to |qv_c|. Theorem A as stated does not
cover them. Repair, as a sketch: in the dust replace 2ū|qv_c| (second term) and ū|qv_c| (third term) by
δqv_c = ū(|H_c| + |L_c|) + 2ū|qv_c|, with |H_c| + |L_c| ≤ Σ_i |V_ci|·(|q_i| + 2·2^(−sh)) after scaling; the rest of the
proof is unchanged. Until that is written, the theorem and P1 must carry "for a query whose f16 values are below 2
before scaling".

**R3. n ≤ 4096 is not unasserted: the code asserts n ≤ 2048 and n a multiple of 32 on every levelled query.**
`qv_exact_r` and `qv_exact_v` (v2/setup.rs 17–18 and 57–58) panic otherwise, and `group_q2r` calls one of them for every
group a query opens. H1 calls "n ≤ 4096 and a multiple of 4" "asserted or structural" without a line; cite these. The
build does not assert it, but no query can open a group of an index with n > 2048. Nothing in the proofs has a threshold
between 2048 and 4096 except the point of R4.

**R4. Lemma A4 (a): the count for `dot32` is the AVX-512 kernel's.** On AVX-512 (q.rs 730–753) a term passes through
n/64 + 3 fused steps and 2 additions, n/64 + 5, as the proof says. On AVX2 (q.rs 423–449) it is n/64 + 3 fused steps and
3 additions (`t[k]`, then two levels), n/64 + 6. With the two factor roundings, e′ ≤ (n/64 + 8)·u·(1 + 80u) on AVX2, and
the step "e′ ≤ e − 0.99u" holds only while n/64 + 8 ≤ 69, that is n ≤ 3,967. For larger n on AVX2 the coded
e = (n/64 + 8)·u is short at second order and the proof's bracket is negative near x = 1. This cannot occur in a query
the code accepts (R3), so (a) stands for the build. State the lemma for n ≤ 2048, with both counts.

**R5. Lemma A4 (b): a coordinate can have seven fields, not five.** `det_alloc_tree` (v2/mod.rs 329–353) allows tree
moves 0 → 1 → 2 → 4 and then four residual stages. `val_c` is then an f64 sum of seven f32 increments (six roundings),
and the constant 21.1ū·η·sig_c becomes (1 + 6)·3.5·(1 + small)·ū ≈ 24.6ū·η·sig_c, or (1 + 6)·M′ū with R1's M′. The
fourth term of the dust changes accordingly. It is a dust term, so nothing else moves.

**R6. Finding A2: add what holds for the shipped tables.** `src/tree_tables.json` is what `fit.rs` (line 740) and
`tools/fit.py` write into every fit. For it top = 2.778251, and 4·2.778 = 11.11 < 12.012, so `ewdet` alone covers the
own-table weights of every index built from a shipped fit. The finding is about the asserted limit: the comment at
q.rs 790 and DECODED_MAX = 3.5 together do not justify 12u with own tables; 3.003 would. Two repairs are open to the
owner and the text should name both: lower DECODED_MAX to 3.0, or keep 3.5 and charge the last rounding to `err` as
Lemma A3 (c) does. Either makes the comment true. The check should also say that the counterexample is per coordinate
for a hypothetical decoded value of 3.5; `ref_ewdet.py` adds a vector of 64 coordinates under one α at 1.094 times
`ewdet` as coded, still with hypothetical |v_c| = 3.4999.

**R7. H4b: state it as the straddle condition, and say it also carries the `qsum` assertion.** As stated
(Sa_u ≤ 10³ × the cluster's largest unit range) H4b keeps entries off the clamp, as the proof of A3 (a) shows. But
Proposition 1.6.7's hypothesis Σ(largest entries) ≤ 256·IHMAX is secured by the assertion on `qsum` (q.rs 1709), and
`qsum` adds ⌈(hi − lo)/σ·(1 + 10⁻⁵)⌉ + 1 per unit (kern.rs 70), which bounds the unit's largest entry only if the float
error of t − lo, up to 10u·Sa_u/σ steps, is below about 1 step. At Sa_u = 10³ ranges that error is up to 39 steps. Θ
still stays within 256·IHMAX, because the step's factor 1 + 1/512 leaves about 4,000 steps in the budget and 64 units
use at most 2,500, but that argument is not in `CLAIMS.md`. The clean repair: replace H4b by "every deterministic
field's 16 values straddle zero (min ≤ 0 ≤ max)". Then Sa_u ≤ the unit's real range, every entry is below 65,408 (the
chapter's figure; 65,407 was the largest in both transcriptions), and the float error is at most 0.04 steps, inside
`qsum`'s + 1. The condition holds for the shipped tables: all six tree steps and every ±δ stage have range equal to
twice their largest magnitude (`ref_tables_shipped.py`). It is one assertion in `DetTab::new`.

**R8. Lemma C1 must cover `dot_f16_x4`.** `decide_full_from` (q.rs 2893–2898) and `decide_full_packed`
(q.rs 2927–2952), which decide the pending rows of a threshold query in bulk, and `topk_f16` (q.rs 2869) take their
scores from `dot_f16_x4` and compare them with the same `full_err2`. That kernel is not `dot_f16`: on AVX-512
(kernel.rs 108–128) each row has *one* 16-lane accumulator, so a term passes through N = ⌊n/16⌋ fused steps, the
reduction (4 if by halves) and the tail: h₄ = N + 4 + (n mod 16). On AVX2 (kernel.rs 172–193) it is two 8-lane
accumulators, N fused steps, one addition and `hsum_ps` (3): the same h₄. The coded count N + 6 + (n mod 16) covers h₄
with 2 units to spare, and the proof of C1 goes through with h₄ in place of h, because 1.01·h₄²·u ≤ 2 + 0.0099·h₄ for
every n the code accepts. So the bound is right, but:

- the sentence "The coded count … is about twice the count h the two-accumulator order needs" and P6's "0.480 of the
  coded one" describe the wrong kernel for most full-vector decisions. In my transcription the tie pattern reaches
  0.9636 of the coded bound at n = 4096, 0.9384 at n = 2048 and 0.8618 at n = 768 with `dot_f16_x4`
  (`out_ref_full.txt`). Nobody should conclude from the claim that the count can be halved;
- the assumption on `_mm512_reduce_add_ps` is load-bearing here. For `dot_f16` any lowering of the 16-lane reduction is
  covered once n ≥ 320 (depth at most 15, and ⌊N/2⌋ − 10 ≥ 0). For `dot_f16_x4` a lowering deeper than 6 breaks the
  count at every n. The claim should say so and name the check: the disassembly of `dot_f16_x4`, or the `stdarch`
  source of the toolchain in use. From memory, and unchecked here, current `stdarch` writes the reduction by halves.

**R9. Lemma D1: one index and two symbols.** The summary and §0 write χ = 2γ_{n+1}·G; the lemma proves 2γ_{n+2}·G. Use
n + 2 throughout. In the chapter, χ is already the hazard rate (`00-notation.md` §0.6) and γ_i the eigenvalues of
§0.3, so P7 must rename χ or declare it in §0.8, and write 2(n + 2)·2⁻⁵³/(1 − (n + 2)·2⁻⁵³) in place of γ_{n+2}.

**R10. Lemma E3: the comments at q.rs 279–281 and 928–929 are not short.** The proof bounds the rounding of
d = fl(fl(qn²) − fl(β²)) by 6.01ū·qn² ("three roundings on quantities up to qn² + β²"). Each rounding acts on its own
operand: ū·qn², ū·β² and ū·|qn² − β²|, together 2ū·max(qn², β²) ≤ 2.0001ū·qn². With that the count for ρ_⊥ is
(n + 1.01) + 2.0001n + 2.0001 + (n + 2) + 1 (the slack's addition) ≈ 4n + 6.1, below the comment's 4n + 8, and for s1
about 4n + 8.1, below the comment's 4n + 10. The lemma's own looser 4n + 9.1 and 4n + 11.1 are still inside the coded
4n + 16, so the lemma stands; the sentences "The comments' counts … because the three roundings …" in §E and "one or
two units short" in P7 should go. The third comment (q.rs 936–937) is short, as the summary says: its own list
(1.5n + 2, n, three roundings) sums to 2.5n + 5, it writes 2.5n + 4, and the rounding of the stored m̂_i adds one more.
The coded 3n + 8 covers it.

**Smaller points.**

- Line references: `mv32` is v2/mod.rs 1925 (not 1926); `mn` in `cluster_info` is 1888 (not 1890).
- H5 is written as a hypothesis "counted in (S)", but no term of the dust is r_max's rounding. It does not need to be
  a hypothesis. Sketch: by Lemma E2, x·m̂ ≥ ã − (DA + ξ_c) + 5·10⁻⁷ − ū − δ_a, so the real
  ‖x‖² + ‖m‖² − 2‖m‖·al, with al = ã − (DA + ξ_c), exceeds ‖r‖² by at least 2‖m‖·4.9·10⁻⁷; x₂ − ‖x‖² ≥ 5·10⁻¹³
  (v2/mod.rs 2293, n ≤ 4096); the f64 evaluation at mod.rs 1929–1930 and mn against ‖m‖ lose at most
  4ū·x₂ + 4·10⁻¹⁴·‖m‖ + 2·10⁻¹¹·‖m‖, inside those two margins for row norms up to 41. Write it as a lemma.
- H6 is used once, to let e_inv's own 10⁻¹² pay for the f32 cast of the basis term (6.1u·e_inv ≤ 0.9·10⁻¹² needs
  e_inv ≤ 2.4·10⁻⁶). It could be dropped by adding 6.1u·T₂ to the dust instead.
- Lemma E3 (a) assumes the anchor's norm; the check that enforces it was read by neither the claimant nor me. With the
  default anchors (the centres' m̂, v2/mod.rs 2182) the norm is 1 within (n + 2)ū by construction.

## 3. The conditions the code does not assert

| Condition | Needed? | Stated precisely? | In the built index, as far as the code shows |
|---|---|---|---|
| ξ_c ≤ 40 (H4) | Yes, by the proof's method: the unused half-step h pays for the f32 cast of `fixed`, and h ≥ 3.6·10⁻⁷·ξ_c fails past ξ_c ≈ 42. A real shortfall needs ξ_c of a few hundred (u·ξ_c > DA) | Yes. H4's second half, (1.5n + 3)·√x₂ ≤ 1.4·10⁷, is implied by row norms ≤ 41 at any n ≤ 4096; one condition "every row has ‖x‖ ≤ 41" would do | ξ_c ≤ max‖x‖ − 1, and rows are unit vectors in f16 (largest recorded norm 1 + 4·10⁻⁴, §1.9 defect 1). Nothing asserts a row norm; `kx` and `x2` are only recorded. One assertion on `kx` at build would discharge it |
| e_inv ≤ 10⁻⁶ (H6) | Only as a convenience (above) | Yes | e_inv is 1.0–1.6·10⁻¹² in every transcription and 1.0·10⁻¹² in the chapter's record. Not asserted: the Newton loop of `quant_basis` (v2/mod.rs 739–753) stops after 8 steps whether or not it converged |
| r_max ≥ ‖r‖ (H5) | Yes (the basis term) | Yes, but its status is wrong: it follows from the code (sketch above) | Holds |
| n ≤ 4096 | Yes for the constants | Yes | Asserted more strongly: n ≤ 2048, n ≡ 0 mod 32, at v2/setup.rs 17–18 and 57–58 (R3) |
| (S), on 1 + \|α\| | Yes. The α-proportional dust cannot be charged to \|α\|·‖m‖·(DA + ξ_c), whose spare is 1.7·10⁻⁹·\|α\|‖m‖ at ‖m‖ = 1.09, below χ·r_max | The dust is defined in exact quantities, so (S) is precise, but it is per row and not checkable as written; the sufficient form in terms of n, \|α\|, ‖V_c‖, G should be the stated hypothesis. Corrections R2 and R5 change two of its terms | Holds by about three orders of magnitude at \|α\| of order 1 and n = 768 (largest term 1.8·10⁻⁹·(‖q‖ + \|α\|‖m‖)·r_max). Nothing bounds `alr` (q.rs 771). Since Lemma 1.1.1 holds for every α, the code could *clamp* `alr` to a fixed range at no cost in soundness; with the repair of defect 7 that would turn (S) into a condition on the build alone |
| Straddle (H4b), own tables on the integer path | Yes: without it an entry can reach the clamp with unbounded error, and `qsum` stops being a bound (R7). Not needed on the f32 path (a step per part), where a clamped entry stays within the bound | Not in its best form (R7) | Holds for the shipped tree tables (verified from `tree_tables.json`). A fit carrying other tables is constrained only by top < 3.5 |
| Query values below 2 before scaling (H7) | Yes, as the proof stands | Yes, but it is missing from the summary, from "What remains"'s list of conditions and from P1 | Fails for queries far from unit norm, which the library accepts and tests (R2) |
| Depth 4 of `_mm512_reduce_add_ps` (C1) | For `dot_f16` only below n = 320; for `dot_f16_x4` at every n (R8) | Yes | Not established from this repository |

## 4. Statements against the code

Operation order, types and constants were read at HEAD for every displayed formula of §A–§E. They match, with these
notes.

- The f32 level (q.rs 1939–1962) is transcribed exactly, including the fused P, the unfused `sa`, c₆ = 1 + 2⁻²⁰
  (`1.0 + 1e-6` in f32, q.rs 1637) and the order of the three sums of `hh`.
- `ewdet`, `fixed`, `dwa`, the own-table weight (q.rs 776–792) and `l1m[0]`, `wm`, `mv`, `bm`, `rmax`
  (v2/mod.rs 1888–1931) match. `wm′` (mod.rs 1898) and `wm` (mod.rs 1288, q.rs 788) are different numbers, as Lemma A2
  says.
- `build_lut`, `group_tab`, `centre_tab`, `combine_lut`, `int_sigma`, `det_spans`, `rtab`, `int_thresholds` and the
  margins (q.rs 1705–1723) match §A3 and §B. `up` is as written (kern.rs 475).
- The tree fields are f32 differences of f32 centroids (v2/mod.rs 820); the claims' V_c, "the real sum of its fields'
  f32 table values", is the right object.
- `key_of` multiplies the excess by 1 + 2·`f64::EPSILON` = 1 + 4ū, as Lemma E2 says.
- Mismatches: H3 (R1), the scope of H7 (R2), the citation for n (R3), the AVX2 `dot32` (R4), the field count (R5), the
  full-vector kernel (R8), and the two line numbers above.

## 5. Proofs

Read line by line with every count redone: A1, A2, A5, A6, the assembly of Theorem A, A3 (a), A4 (a) and (c), B2, B3,
B4, B5, C1, D1, E1, E2, E3 (a) and (b). Read for structure with the leading constants recomputed, and otherwise
resting on the numerical checks: A3 (b) and (c), A4 (b), E3 (c). Counts that came out differently are R4, R5 and R10.
Counts confirmed:

- A1: 4u·2.09·(1 + 2·10⁻⁶) = 4.98296·10⁻⁷, spare 1.70·10⁻⁹; the two cases close for δ_a ≤ 1.55·10⁻⁹ and ξ_c ≤ 42.4.
- A2: one, two and three roundings on the centre's side (combined, own before the last, own), so 3.5·2 = 7.0,
  3.5·3 = 10.5 and 3.5·4 = 14 against 12.012.
- A3 (a): 4 (fused chain) + 3 × 2 (difference, reciprocal, product on |d| ≤ 2Sa) = 10 per entry; + 1 for the offset's
  cast = 11; + 1 for the fused part value = 12; + 5 for the additions of `adet` = 17, against 56.
- A5: three roundings on each term of `hh`; the lower end has (1 − 4u) and 12.8 of the 16 units of `fl` left over,
  and the stated (1 − 5u) and 10u are weaker than what the proof gives. For dial ≥ 1, fl(hh·dial) ≥ hh exactly.
- B2: δ°'s grid term is n_p·σ/2·(1 − 6.0·10⁻⁸); 3·10⁻⁸·σ ≤ 2.52u·Sa_u when Sa_u ≥ σ/5, and a unit with Sa_u < σ/5 has
  all entries 0 and error below 0.41σ.
- B3: the losses are ū|B| (Rin) and 2ū|B + δ| (Rout), from rounding X + δ, or ψX and B + δ, before the cancelling
  operation.
- B4: five roundings in y, seven in the slack, two outer additions; spare 117.96ū|y| and 124.99ū(mag + |a|)/(ησ).
- D1: the four-term identity for ε is exact; (2γ_n + 2.02ū)·G ≤ 2γ_{n+2}·G.

## 6. Independent checks

All in this directory; own transcriptions from the Rust, with `rnd.py` (integer round-to-nearest-even, self-tested
against Python's and numpy's rounding on some 700,000 comparisons) and not `fl32.py`.

| Script, output | What | Result |
|---|---|---|
| `ref_ewdet.py`, `out_ref_ewdet.txt` | Finding A2 in exact rationals: the claimed coordinate; a search of 300,000 coordinates; a vector of 64 under one α | 3.5·\|w − Δσ\|/A = 1.141341 (claimed 1.1413); \|w − Δσ\| = 3.917·u·\|α·wm\|; the share covers a decoded value of 3.067. Own search: largest 1.0994, 111 above 1; combined at most 0.5809. Vector: 1.0943 × `ewdet` |
| `ref_theoremA.py`, `out_ref_theoremA_seed7.txt`, `…seed11.txt` | End-to-end model the claims did not have: 72 small indexes (n = 32, three levels, 40 rows; int8 basis at conditions 1, 30, 227; a third with tree tables stretched to a decoded maximum of 3.49; clamped keys in half), basis, encoder, own and combined tables, the f32 level, with q·x and every error term in exact rationals. Regimes: natural α; α to 10⁴ times; query next to α·m; a query aligned with a row's coding error after tuning D_ℓ so that the norm code is tight | 0 of 69,432 intervals miss q·x. The decomposition is an exact identity in all of them. Largest N₁/T₁ 0.9927 (clamped keys), N₂/T₂ 0.0025, N₃/(dwa·rho·c₆) 0.999998, N₄/(η·`ewdet`) 0.120, N₅/(η·`edet`) 0.632, N₆/4·10⁻⁶ 0.015. Least dwa/‖D(qv − α·mv)‖ − 1 = 4.2·10⁻⁸ (Lemma A4 (a): 3.9·10⁻⁸); least rho/ρ_e − 1 = 1.002·10⁻⁶ (A4 (b): 9.9·10⁻⁷). Largest \|q·x − est\|/hh = 0.999986. Integer path, common step: \|σΘ + B_ℓ − ŝ_ℓ\| ≤ 0.646·δ°_ℓ, no entry at the clamp, largest entry 65,407 |
| `ref_full.py`, `out_ref_full.txt` | `dot_f16` (AVX-512 by halves, AVX2, and a sequential reduction) and `dot_f16_x4` (both builds), n from 16 to 4096, exact products, tie patterns, decisions at thresholds on the exact score and next to s ∓ e | 0 above the coded bound, 0 above the proved bound, 0 wrong decisions in 6,204 cases plus 1,551 with the sequential reduction. `dot_f16`: 0.4799 of the coded and 0.9549 of the proved bound at n = 4096 (the claims' figures). `dot_f16_x4`: 0.9636 of the coded bound at n = 4096 |
| `ref_tables_shipped.py`, `out_ref_tables_shipped.txt` | The shipped tree tables: top, M′, straddle, field count | top = M′ = 2.778251; every field straddles zero; up to 7 fields a coordinate |
| `ref_chi.py`, `out_ref_chi.txt` | χ at n ≤ 768 in numpy; ‖ε‖/(e_inv‖r‖) for 8 rows at n = 768, condition 250, in exact rationals | χ = 1.78·10⁻⁹ at n = 768, condition 247 (claimed 1.8·10⁻⁹); 8.4·10⁻¹¹ at condition 1; largest ‖ε‖/(e_inv‖r‖) = 0.017 |

The main term is where the certificate has least room: 2.1·10⁻⁶ relative, as Lemma A4 (c) says (1.6·10⁻⁶ after the
(1 − 5u)). The key term reaches 0.993 of its allowance on a clamped row. No other allowance was pressed past 0.65 by
the end-to-end model; the weights' allowance is pressed only by the per-coordinate constructions.

**Re-runs.** `check_weights.py`, `check_eval.py`, `check_full.py`, `check_int2.py`, `check_basis.py` and
`check_tables.py` were re-run unchanged (`rerun/`, times in `rerun/times.txt`); each output is byte-identical to the
committed `out_*.txt`. `check_mr.py` and `check_root.py` were not re-run.

## 7. Evidence that rests on the Rust outputs not re-run

- *Theorem A* cites `out_e2e_*.txt` only as "consistent"; the theorem rests on its proof. The end-to-end evidence it
  lacked is now `ref_theoremA.py`. It stands without the Rust outputs.
- *H4b* cites the prior output "every deterministic field's values straddle zero: true". Now verified from
  `tree_tables.json`. Stands.
- *C1* cites `out_dotf16.txt` (4.9 million cases of the compiled kernel) as support. The bound stands without it for
  the orders modelled. Whether the compiled AVX-512 kernels reduce by halves is not settled by any output here, and it
  matters for `dot_f16_x4` (R8).
- *D1* takes χ = 1.8·10⁻⁹ at n = 768 from `out_basis.txt`. Reproduced (1.78·10⁻⁹). The "1.4% of e_inv at n = 768"
  is reproduced in size (1.7% on 8 rows). Both conclusions stand.
- *The exactness of `part_sums2`* (H1) and *the lane orders* rest on crate tests that neither the claimant nor I ran.
  This is the chapter's standing reservation (§1.6, "Not settled without the binary"), not a new one.

## 8. `PROPOSED-TEXT.md`

Faithful in substance to `CLAIMS.md` for P2, P4, P5, P8 (queries 16, 19, 24) and P7's defects 5 and 7. Not yet fit to
enter as written:

- **P1** omits hypotheses that Theorem A uses: the query's values below 2 before scaling (R2), no underflow or
  overflow, and H4's bound on x₂. It says each allowance pays "for nothing else", but on the combined path Lemma A3 (c)
  charges 3.54·2⁻²⁴·Σ|w_q| of the `adet` additions to e_fl's spare; the e_fl and `edet` bullets must say so. It states
  (S) in words only; the house rule is to state a result exactly, so the dust must be displayed, under a name other
  than D (the weights) and without M (the metric of §0.3). "Every decoded coordinate value is below 3.5 (asserted)" is
  right for the decoded value and not for the sum that A3 (c) needs (R1). "n ≤ 4096" should cite the asserted
  n ≤ 2048.
- **P2** is right in its numbers. It should add that the shipped tables decode to at most 2.78 (R6), and its
  comparison of the two referees' counts belongs in "Status and sources", not in "As built".
- **P3**: "below 65,440, provided the float error … is small against that range" is not exact. State the straddle
  condition and keep the chapter's 65,408 (R7).
- **P5**: "Theorem 1.6.4's hypotheses … therefore hold for the build" needs "given that no entry is clamped (the
  straddle condition), which the code does not assert". The proposed opening, "argued in Lemmas 1.6.1–1.6.3, all
  unrefereed", contradicts Lemma 1.6.1's tag [proved, refereed].
- **P6** describes `dot_f16` only and quotes 0.480 of the coded bound. It must give both kernels, h₄ = N + 4 + (n mod
  16) for `dot_f16_x4`, and the dependence on the lowering (R8). Until the lowering is checked, the AVX-512 half is a
  proof under a named hypothesis and the tag should say so.
- **P7**, defect 2: drop "The comments' own intermediate counts (4n + 8, 4n + 10, 2.5n + 4) are one or two units
  short"; only the third is (R10). Defect 7: χ and γ clash with the notes' symbols (R9).
- **P8**, query 26: lists two unasserted conditions; there are five that matter (ξ_c, e_inv, (S), the straddle
  condition, the query's values), plus the 3.003.
- *Tags.* Every new proof is offered as [proved, unrefereed], which was right when written. [model] is used
  correctly for every count. After this report: the statements that needed no repair (B2, B3, B4, D1, E1, E2, Finding
  A2, C1 for `dot_f16` on AVX2) can enter as [proved, refereed]; Theorem A, B1, B5, C1 as extended and E3's commentary
  enter as restated, and the restatements of R1, R2, R5 and R8 and the sketch for H5 are unrefereed until read by
  someone else.
- *Style.* British spelling and the symbols ψ_ℓ, ξ_c, ū, e_fl are the chapter's. New symbols need entries in the
  chapter's symbol table (the dust, χ renamed, Sa or Σ|w|·max|E|).

## 9. Can the work enter chapter 1?

Yes, after the repairs, and it should: it closes the named gap of 1.2.3 for the default path, settles Editor's queries
16, 19 and 24, turns the full-vector bound and the counts of defects 2 and 5 from code comments into proofs, and
shows where defect 7 is and is not covered. In order of weight:

1. R8 before P6 enters: the full-vector text must be about the kernel that makes the decisions.
2. R1, R2, R3 and the full list of unasserted conditions before P1 enters: 1.2.3 becomes a theorem with hypotheses,
   and the hypotheses must be the ones used.
3. R4, R5, R7, R9, R10 are corrections of counts and wording.

What the code should be asked for, none of it needed for the mathematics to enter: an assertion that every
deterministic field straddles zero; DECODED_MAX = 3.0 or a corrected comment at q.rs 790; χ added to e_inv (the repair
of defect 7); a clamp on `alr`; an assertion on `kx`; and a look at the lowering of `_mm512_reduce_add_ps`.

**Not checked by this referee.** The compiled kernels and their lane orders; `part_sums2`; the hand-over to the
randomised levels (outside the claims); the anchor-norm check behind E3 (a); `check_mr.py` and `check_root.py`; the
constants of A3 (b) beyond their leading terms; the integer thresholds, margins and compare end to end (Lemmas B3 and
B4 were checked by proof and by re-running `check_int2.py`, not by an independent transcription).
