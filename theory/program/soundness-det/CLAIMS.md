# Soundness of the deterministic floating-point allowances: claims

Track `soundness-det`, 24 November 2026. Statements, proofs, code locations and checks for the floating-point lemmas
behind chapter 1 (1.2.3, §1.6, the full-vector step, defects 2, 5 and 7). Working notes are in `NOTEBOOK.md`; the text
proposed for the chapter is in `PROPOSED-TEXT.md`. Nothing here is refereed.

**Code read.** The working tree at commit 7fd1f08, whose `crates/` tree the chapter dates to 01cb27929. Paths are
relative to `crates/liminal/src/`. Every line number below was read in that tree.

**Tags.** New proofs are [proved, unrefereed]. Every numerical check is [model]: a Python transcription of the named
Rust lines (numpy float32 with one rounding per operation, fused operations emulated by rounding to odd in f64, exact
values in `fractions.Fraction` or integers), not the binary. The compiled kernels were not run in this session.

**Summary** (as repaired after the referee's report 1; see "Referee's report 1" below).

| Item | Result | Verdict |
|---|---|---|
| 1 | Theorem A: the f32 interval of a deterministic level contains the exact score | proved under H1–H4, H7, H8 and the size condition (S); H3b, H4 and (S) are not asserted by the code |
| 1 | Finding A2: `ewdet` alone covers the weights' rounding only for decoded values up to 3.003 on the path with own tables (6.006 with combined tables); DECODED_MAX is 3.5 | the code comment's count is false at the asserted limit; the shipped tables decode to at most 2.778, so no index from a shipped fit is in the affected range; the interval is sound in any case because the tables' term has the room |
| 2 | Lemma B1 (Lemma 1.6.1 with the built B_ℓ), B2 (δ°_ℓ bounds (1)), B3 (Lemma 1.6.3 (i), (ii) for B_ℓ of either sign), B4 (Lemma 1.6.2 to all orders) | proved; B1 needs the straddle condition H4b on the path with own tables |
| 2 | Corollary B5: integer decisions are sound | proved under Theorem A's hypotheses and H4b |
| 3 | Lemma C1: `full_err_qn` bounds the f32 product of both kernels, `dot_f16` and `dot_f16_x4` | proved on AVX2; on AVX-512 proved given that `_mm512_reduce_add_ps` is lowered as a tree of depth 4, which `dot_f16_x4` needs at every n (the coded count has 2 units to spare there) |
| 4 | Lemma D1: ‖ε‖/‖r‖ ≤ e_inv − 10⁻¹² + e_z, e_z = 2g_{n+2}·‖\|V\|\|X\|‖_F | proved. That the margins absorb e_z: proved for the 4·10⁻⁶ of h_fix under (S); **not proved** for `NuCut`'s 10⁻⁹, where the worst-case e_z at n = 768 exceeds the margin. No violating row found |
| 5 | Lemma E1 (m·r in f32), E2 (the key), E3 (`root_up` in `anc_of` and `cut_params2`), E4 (r_max ≥ ‖r‖) | proved; the comment at q.rs 936–937 is one rounding short and the coded slack covers it |

## Referee's report 1

`referee/referee-1.md` (24 November 2026), with its own transcriptions, read every claim. Its verdicts, recorded here
without any change of tag (every tag below is still the one this track wrote):

- *Found correct as written:* Lemmas A1, A2, A5, A6 and the assembly of Theorem A; Finding A2; B2, B3, B4; D1; E1; E2;
  the statement of E3; C1 for `dot_f16`.
- *Found correct with repairs, now applied:* Theorem A's hypotheses (R1, R2, R3, R5), Lemma A4 (a) (R4), B1 and B5
  (R7), C1's scope (R8), D1's index and symbols (R9), E3's remarks (R10), H5 and H6 (smaller points).
- *Its end-to-end model* (`referee/ref_theoremA.py`, which this track did not have): 0 of 69,432 intervals miss q·x.

What was changed in answer, and so has been read by no one else: H3 split into H3a and H3b; the dust's query term
δqv (R2, the referee's sketch written out); the count for the encoder (R5; 24.6 since the editor's correction, see Lemma A4 (b)); H4b as the straddle condition with
the `qsum` argument; Lemma C1 for `dot_f16_x4`; Lemma E4; the sufficient form (S′).

## 0. Conventions and hypotheses

u = 2⁻²⁴ and ū = 2⁻⁵³ are the unit roundoffs of f32 and f64 (`U`, q.rs 12; `U64`, q.rs 272). fl(·) is one rounding to
nearest; for a result that neither underflows nor overflows, fl(x) = x(1 + δ) with |δ| ≤ u/(1 + u), and
|fl(x) − x| ≤ u·min(|x|, |fl(x)|). g_k = kū/(1 − kū). A product of two f32 values is exact in f64. For a sum of k
products evaluated in floating point in any order, with or without fused operations, the error is at most
((1 + v)^h − 1)·Σ|a_i b_i|, where v is the unit roundoff and h the largest number of rounded operations any one term
passes through (Higham, *Accuracy and Stability of Numerical Algorithms*, §3.1 and §4.2; the proof is the induction on
the summation tree).

The objects, all exact real numbers once stored: the row x (f16 values), the centre m (f32 values), r = x − m, the
query q (f16 values times a power of two, `Prep2::unit`, q.rs 176–190), the basis V (int8 times one f64 scale per
vector), the stored coordinates z̃ (f64, mod.rs 1626–1629), ε = r − Vz̃, the weights sig_c and d_ℓ,c (f32), the item
scale η = `s` (f32), α = `alr` (f32). Write qv* = Vᵀq and mv* = Vᵀm (reals), qv and mv for the f64 numbers the code
holds (q.rs 462; mod.rs 1892–1895), V_c for the value coordinate c decodes to through level ℓ (the real sum of its
fields' f32 table values), E_c = z̃_c − η·sig_c·V_c and ρ_e = ‖D_ℓ⁻¹E‖.

Hypotheses. "Asserted" means the code refuses or panics otherwise.

- **H1** (shape; asserted or structural). n ≤ 2048 and a multiple of 32: `qv_exact_r` and `qv_exact_v` panic otherwise
  (v2/setup.rs 17–18, 57–58), and `group_q2r` calls one of them for every group a query opens (q.rs 462), so no
  levelled query runs on a larger n; the build itself does not assert it. At most NDL_MAX = 6 deterministic levels
  (mod.rs 224), each one part of n_p ≥ 4 units (a multiple of 4, `groups: nu / 4`, kern.rs 91), at most 64 units in
  all (mod.rs 2420–2423); a unit has at most four fields on disjoint bits of its nibble (kern.rs 50). The integer sum S
  of a part's entries is exact (`part_sums2`; crate test `part_sums2_at_the_largest_part`, not run here).
- **H2** (asserted). 0 < ‖m‖ ≤ 1.09 as computed in f64 (index.rs 126–132).
- **H3a** (asserted, up to two f32 roundings). |V_c| ≤ M at every level, with M = top·(1 + 4u) and
  top = max_j(max|cent_j| + Σ_st|delta_j,st|) < DECODED_MAX = 3.5 (`DetTab::new`, mod.rs 270, 296–297; the tree fields
  are f32 differences of f32 centroids, mod.rs 820, which the assertion does not count). Used by Lemma A2.
- **H3b** (not asserted). For every coordinate, the sum over its fields of the largest |field value| is at most M′.
  Used by Lemma A3 (c), which needs M′ ≤ 8.3, and by the term u·Σ_p Sa_p of Finding A2. M′ ≥ M in general: H3a bounds
  the value a coordinate decodes to, H3b the sum of its fields' separate maxima, and the two agree when every field
  is largest on one common history, the outermost leaf. They do for the shipped tables, where top = M′ = 2.778251
  (`referee/ref_tables_shipped.py`, from `tree_tables.json`). A coordinate has at most seven fields (three tree moves
  0 → 1 → 2 → 4 and four residual stages, mod.rs 329–353).
- **H4** (not asserted; rows are unit vectors in f16, largest recorded norm 1 + 4·10⁻⁴). Every row has ‖x‖ ≤ 41. Then
  ξ_c ≤ 40 and δ_a = (1.5n + 3)ū‖x‖ ≤ 1.4·10⁻¹¹, which is what Lemma A1 uses. An assertion on `kx` at build would
  secure it.
- **H4b** (not asserted; needed only on the integer path with own tables). Every deterministic field straddles zero:
  the least of its 16 values is ≤ 0 and the largest ≥ 0. Then Sa_u ≤ the unit's real range. It holds for the shipped
  tables (all six tree moves and every ±δ stage have range twice their largest magnitude,
  `referee/ref_tables_shipped.py`).
- **H5** (withdrawn as a hypothesis). r_max ≥ ‖r‖ is Lemma E4.
- **H6** (withdrawn). e_inv ≤ 10⁻⁶ was a convenience; the f32 cast of the basis term is now in the dust.
- **H7** (structural). The encoder and the query compute η and the decoded norm with the same f32 operations
  (index.rs 24–28; q.rs 1591–1593, 1945; mod.rs 1725, 1735).
- **H8** (no exceptional values). Every input is finite and no f32 or f64 operation named below underflows or
  overflows. (An underflow changes a result by at most 2⁻¹⁴⁹; the lemmas are stated without it.)

**The query's coordinates.** `qv_exact` rounds Vᵀq once (q.rs 326) when every f16 value of the query *before* its
scaling is below 2 in magnitude (q.rs 461–462; `q16` is kept unscaled, q.rs 188). Otherwise (q.rs 463–471; queries far
from unit norm, which the library accepts and tests) qv = fl(L + H) of two parts each rounded once. In both branches

    |qv_c − qv*_c| ≤ δqv_c,    δqv_c = 2ū|qv_c|  (first branch),    δqv_c = ū(|H_c| + |L_c|) + 2ū|qv_c|  (second),

with |H_c| + |L_c| ≤ Σ_i|V_ci|·(|q_i| + 2·2^(−sh)) after scaling (the second form is the referee's R2, which this
track adopts: each part carries one relative rounding, the sum one more). Everything below uses the f64 number qv and
meets qv* only through δqv, so Theorem A covers both branches; the second only enlarges the dust.

**The size condition (S).** Several f64 roundings are absolute, not relative to anything the half-width contains.
Write δmv_c = |mv_c − mv*_c| ≤ g_{n+1}·‖V_c‖·‖m‖ (the f64 sum of mod.rs 1894, V_c the c-th basis vector) and
e_z = 2g_{n+2}·‖|V||X|‖_F (Lemma D1). Define, for a row and a level, the *dust*

    dust = g_n·‖q‖‖m‖                                                    (q·m in f64, mod.rs 1361)
         + M·η·Σ_c sig_c·(δqv_c + |α|·δmv_c)                             (the weights, Lemma A2)
         + Σ_c (δqv_c + |α|·δmv_c)·|E_c|                                 (the offset in the main term)
         + dwa_ℓ·max(0, 24.6ū·η·‖sig/d_ℓ‖₂ − 0.99·10⁻¹²)                 (the encoder's f64 arithmetic, Lemma A4)
         + (‖q‖ + |α|‖m‖)·r_max·max(0, e_z + 6.1u·e_inv − 0.9·10⁻¹²)     (the rounding of z̃ and the cast, Lemmas D1, A6).

**(S)**: dust ≤ 3.9·10⁻⁶. A sufficient form in quantities of the index and the query, for the first branch of the
query's coordinates (δqv_c ≤ 2ū‖V_c‖‖q‖) and n ≥ 32:

**(S′)**: (1 + |α|)·(n + 2)ū·(1.6 + 1.1·M·η·Σ_c sig_c‖V_c‖ + 1.1·‖V‖_F·‖E‖)
          + dwa_ℓ·max(0, 24.6ū·η·‖sig/d_ℓ‖₂ − 0.99·10⁻¹²) + (‖q‖ + |α|‖m‖)·r_max·max(0, e_z + 6.1u·e_inv − 0.9·10⁻¹²) ≤ 3.9·10⁻⁶.

((S′) implies (S): g_n‖q‖‖m‖ ≤ 1.55(n + 2)ū; δmv_c ≤ 1.1(n + 2)ū‖V_c‖; Cauchy–Schwarz on the third term.) With
n = 768, |α| ≤ 10, η·sig_c ≤ 1, ‖V_c‖ ≤ 10, the first line is below 10⁻¹⁰ and the last term is
1.8·10⁻⁹·(‖q‖ + |α|‖m‖)·r_max at condition 227. The code bounds neither |α| (`alr`, q.rs 771) nor the basis norms, so
(S) is a hypothesis; the α-proportional part cannot be charged to |α|‖m‖(DA + ξ_c), whose spare is only
1.7·10⁻⁹·|α|‖m‖. Lemma 1.1.1 holds for every α, so the code could clamp `alr` to a fixed range at no cost in soundness
(only in width for the clamped clusters); with e_z added to e_inv (§D) that would make (S) a condition on the build
alone. No code was changed.

## A. Item 1: the f32 interval contains the exact score (1.2.3)

**The code** (q.rs 1939–1962, deterministic level ℓ of the f32 path, 16 rows at a time). With `qm`, `alr`, `mr`, `s`,
`adet`, `rho`, `dwa[l]`, `fixed`, `edet`, `ewdet`, `ddial[l]` all f32:

    P = fl(alr·mr + qm) (fused);  A = adet = fl(adet + pv);  sa = fl(s·A);  est = fl(P + sa);
    fl = fl(16u·fl(|P| + |sa|));  e₂ = fl(edet + ewdet);  c₆ = fl32(1 + 10⁻⁶) = 1 + 2⁻²⁰;
    hh = fl(fl(fl(dwa·rho)·c₆) + fl(fixed + fl(s·e₂ + fl)));  lb = fl(est − hh);  ub = fl(est + fl(hh·dial)).

`pv` = fl(S·scale + off) (fused, q.rs 1926) is the level's part value, `edet` the f32 running sum of the parts' `err`
(q.rs 1701), `rho` = fl(fl(pconst·s)·ntab[c_ν]) or the escape value (q.rs 1945–1955), and

    ewdet = fl32(12u·(l1det + |α|·l1m₀) + 10⁻³⁰),   fixed = fl32(|α|·mn·(DA + ξ_c) + e_inv·(qn + |α|·mn)·r_max + 4·10⁻⁶)

(q.rs 791–792), with l1det = Σ_c|wq_c| (q.rs 513) and l1m₀ = fl32(1.001·Σ_c|wm′_c|), wm′_c = fl32(mv_c·sig_c)
(mod.rs 1898, 1921). A row is IN when lb ≥ tin and OUT when ub < tout, where tin and tout are the least f32 at or above
t − tol and t (q.rs 1628–1630, 2039–2040), so lb ≥ tin implies lb ≥ t − tol and ub < tout implies ub < t.

**Theorem A.** [proved, unrefereed] Assume H1, H2, H3a, H3b with M′ ≤ 8.3, H4, H7, H8 and (S). For every row of an opened cluster and every deterministic
level ℓ evaluated on the f32 path, with own or combined tables,

    lb ≤ q·x,    and    q·x ≤ ub  whenever dial ≥ 1.

So an IN of the f32 path implies q·x ≥ t − tol and, at dial ≥ 1, an OUT implies q·x < t. The proof is Lemmas A1–A6.

**Decomposition.** By Lemmas 1.1.1 and 1.2.2 with α = `alr`, and z̃_c = η·sig_c·V_c + E_c,

    q·x = q·m + α·(m·r) + η·Σ_c Δσ_c·V_c + Δ_V*·E + Δ·ε,    Δσ_c = (qv*_c − α·mv*_c)·sig_c,  Δ_V* = qv* − α·mv*.

Let est* = qm + alr·mr + s·A with the f32 numbers. Then |q·x − est*| ≤ N₁ + … + N₆ with
N₁ = |α|·|mr − m·r|, N₂ = |Δ·ε|, N₃ = |Δ_V*·E|, N₄ = η·|Σ_c(Δσ_c − w̄_c)V_c|, N₅ = η·|A − Σ_c w̄_c V_c|,
N₆ = |qm − q·m|, where w̄_c is the weight the lemmas below name. Lemma A5 shows that the computed interval covers
est* ± (1 − 5u)·G with G = dwa·rho·c₆ + fixed + s·e₂; Lemmas A1–A4 and A6 show N₁ + … + N₆ ≤ (1 − 5u)·G.

**Lemma A1** (the key's share; N₁). [proved, unrefereed] Under H2, H4, H8,
N₁ ≤ |α|·‖m‖·(max(h + ū, ξ_c) + δ_a + 4u(1 + ‖m‖)(1 + 2·10⁻⁶)), with h = 0.5/32767 and δ_a ≤ (1.5n + 3)ū·‖x‖, and

    N₁ ≤ (1 − 6u)·|α|·mn·(DA + ξ_c)·(1 − 4ū),

the last factor covering the f64 evaluation of the first term of `fixed`.

*Proof.* Lemma E2 gives |ã − x·m̂| ≤ max(h + ū, ξ_c) + δ_a and m·r = ‖m‖(x·m̂) − ‖m‖² (Lemma 1.1.2, which needs no
unit norm). Lemma E1 gives |mr − (‖m‖ã − ‖m‖²)| ≤ 4u(1 + ‖m‖)‖m‖(1 + 2·10⁻⁶). At ‖m‖ ≤ 1.09(1 + 2.3·10⁻¹³) the last
is at most 4.9830·10⁻⁷·‖m‖. So the second claim holds if

    (h + 5·10⁻⁷ + ξ_c)(1 − 3.6·10⁻⁷) ≥ max(h + ū, ξ_c) + δ_a + 4.9830·10⁻⁷,

where 3.6·10⁻⁷ ≥ 6u + 5ū + 2.3·10⁻¹³ also covers mn against ‖m‖. If ξ_c ≤ h the left side exceeds the right by
ξ_c + 1.70·10⁻⁹ − 1.2·10⁻¹¹ − δ_a − ū ≥ 0, because δ_a ≤ 1.4·10⁷·ū = 1.56·10⁻⁹ by H4. If ξ_c > h it exceeds it by
h + 1.70·10⁻⁹ − 3.6·10⁻⁷(ξ_c + 1.6·10⁻⁵) − δ_a ≥ 1.5·10⁻⁵ − 3.6·10⁻⁷·ξ_c − 1.6·10⁻⁹ ≥ 0 for ξ_c ≤ 40. ∎

The point of the two cases: a key is either rounded (error h, the clamp idle) or clamped (error at most ξ_c, no
rounding), never both, so the unused one pays for the f32 cast of `fixed` whatever |α| is.

**Lemma A2** (the weights; N₄). [proved, unrefereed] Under H7, H8, per coordinate, with wq = fl32(fl64(qv·sig))
(q.rs 479), wm = fl32(fl32(mv)·sig) (mod.rs 1288, 1925) and wm′ = fl32(fl64(mv·sig)):

- (combined tables; ideal weight w̄ = wq − α·wm, Proposition 1.6.8 (i))
  |w̄ − Δσ| ≤ 1.0001u|wq| + 2.0001u|α||wm′| + sig·(δqv + |α|δmv);
- (own tables; w = fl(wq − fl(α·wm)), q.rs 788, and w̄ = wq − fl(α·wm))
  |w̄ − Δσ| ≤ 1.0001u|wq| + 3.0001u|α||wm′| + sig·(δqv + |α|δmv), and |w − w̄| ≤ u|w|;
- so |w − Δσ| ≤ 2.0001u|wq| + 4.0001u|α||wm′| + (the same f64 terms) for own tables.

Hence, with |V_c| ≤ M < 3.5(1 + 4u) (H3a), N₄ ≤ η·M·u·(1.0001·Σ|wq_c| + k·1.0001·|α|Σ|wm′_c|) + (the second term of the dust), k = 2
(combined) or 3 (own), while (1 − 7u)·ewdet ≥ 11.99u·(Σ|wq_c| + 1.0009|α|Σ|wm′_c|). The part of s·ewdet left over is
at least η·u·(8.48·Σ|wq_c| + 5.0|α|Σ|wm′_c|) with combined tables and η·u·(8.48·Σ|wq_c| + 1.5|α|Σ|wm′_c|) with own
tables.

*Proof.* wq: one f64 and one f32 rounding of qv·sig, and |qv − qv*| ≤ δqv (§0). wm: fl32(mv) and the f32 product,
two roundings, so |wm − mv·sig| ≤ (2u + u²)|mv·sig| and |mv·sig| ≤ |wm′|(1 + 1.0001u); mv against mv* is δmv. The
product fl(α·wm) adds u|α·wm| and the subtraction u|w|. Summing gives the three bounds. For ewdet: the f64 expression
is rounded three times in f64 and once to f32, l1m₀ ≥ 1.0009·Σ|wm′_c| after its f32 cast, and the f32 path multiplies
e₂ = fl(edet + ewdet) by s inside a fused operation and loses at most 6u more (Lemma A5). ∎

**Finding A2** (the comment at q.rs 790 is short for own tables). The comment justifies 12u by |v_c| < 3.5. By the
count above the whole error of an own-table weight is up to 4u·|α·wm| per coordinate, and 3.5·4 = 14 > 12.012. So
`ewdet` alone bounds η·|Σ(Δσ_c − w_c)V_c| only for M ≤ 12.012/4 = 3.003 with own tables (M ≤ 6.006 with combined
tables), not for every M < 3.5. The chapter's "below about 6 on the path with own tables and 24 on the path with
combined tables" (§1.2, As built) is the referee's count of 2u and ½u per weight; the counts here are 4u and 2u.
*Counterexample to the per-coordinate count* [model] (`check_weights.py`, `out_weights.txt`): qv = 0x1.200adc0f10921p-19,
mv = −0x1.0011b6f634bf9p-3, sig = 0x1.002b2ap-5, alr = −0x1.002e2cp+5 gives 3.5·|w − Δσ| = 1.1413 times
12u(|wq| + 1.001|α||wm′|); the largest possible ratio is 14/12.012 = 1.1655. What saves the certificate is that the
last rounding, u|w_c|, is an error *of the table's weight* and is at most u·Sa_p in a part's value (Sa_p = Σ|w|·max|E|
over the part), which the part's `err` has room for (Lemma A3). The real inequality of 1.2.3 read with ŝ_ℓ on the own
path's f32 weights and e_fl alone, which `check_det` tests (q.rs 1514), is therefore not proved for 3.003 < M < 3.5;
it holds with u·Σ_p Sa_p added to e_fl. No violating index was built; verify mode's `cert_viol` on the path with own
tables at such an M is where it would show. The default path (combined tables) is not affected.

*What holds for the shipped tables.* `src/tree_tables.json`, which every fit carries, decodes to at most
top = 2.778251, and 4·2.778 = 11.11 < 12.012, so `ewdet` alone covers the own-table weights of every index built from
a shipped fit (`referee/ref_tables_shipped.py`). The finding is about the asserted limit: the comment at q.rs 790 and
DECODED_MAX = 3.5 together do not justify 12u with own tables; 3.003 would. Two repairs are open to the owner: lower
DECODED_MAX to 3.0, or keep 3.5 and charge the last rounding to `err`, as Lemma A3 (c) does. The counterexample above
is one coordinate at a hypothetical decoded value of 3.5; the referee adds a vector of 64 coordinates under one α at
1.094 times `ewdet` as coded, at |v_c| = 3.4999 (`referee/out_ref_ewdet.txt`).

**Lemma A3** (the tables; N₅). [proved, unrefereed] Under H1, H8. Write Sa_u = Σ_f |w_f|·max|E_f| over the fields of
unit u (reals), Sa_p its sum over a part, L_u(v) the ideal entry on the f32 weights.

(a) *Own tables* (`build_lut`, kern.rs 33–94), for a step per part or a common step: every entry satisfies

    |scale·θ_u(v) + lo_u − L_u(v)| ≤ min(scale/2, 2.001·Sa_u) + 10.01u·Sa_u,

and with the common step σ of `int_sigma` (kern.rs 427–446) or larger, under H4b, every entry is below
65,408 and the clamp at 65,535 never acts. For any
codes, |scale·S + off₃₂ − ΣL_u| ≤ n_p·scale/2 + 11.01u·Sa_p and |pv − ΣL_u| ≤ n_p·scale/2 + 12.02u·Sa_p, while
err₃₂ ≥ n_p·scale/2·(1 + 9.4·10⁻⁷) + 55.99u·Sa_p.

(b) *Combined tables* (`combine_lut`, kern.rs 952–1039): with the ideal entry L^c = L^q − α·L^m, for any codes

    |sc·S + off₃₂ − ΣL^c_u| ≤ N_c := 4.0001u·Sa^q_p + |α|·(n_p·σ_m/2 + 11.01u·Sa^m_p) + sc·(n_p/2 + Σ_u(u·mag_u + 3u·65,533.2)) + 1.0001u|off|,

|pv − ΣL^c_u| ≤ N_c + u(|off| + sc·S), no entry saturates, and

    err₃₂(1 − 12u) ≥ N_c + u(|off| + sc·S) + 3.99u·Sa^q_p + 44.9u·|α|·Sa^m_p + 5.5u·sc·n_p.

(c) *The level sum.* Write edet for the real sum of the err₃₂ of the levels through ℓ (the f32 running sum of q.rs
1701 is at least (1 − 5u) of it). A = adet after level ℓ satisfies

    N₅ = η·|A − Σ_c w_c V_c| ≤ (1 − 12u)·s·edet − η·u·Σ_p Sa_p    (own; w_c the f32 weights),
    N₅ ≤ (1 − 12u)·s·edet + η·1.01u·M′·Σ_c|wq_c|                      (combined),

and in the combined case the last term is within the part of s·ewdet that Lemma A2 leaves over.

*Proof.* (a) The fused chain t_u(v) over k ≤ 4 fields has |t − L| ≤ ((1 + u)⁴ − 1)·Sa_u. The offset lo_u is an f32 sum
of k rounded products: at most k product roundings (together ≤ u·Sa_u) and k − 1 sum roundings (each ≤ u·Sa_u), so
|lo_u − lo*_u| ≤ 4u(1 + 4u)·Sa_u with lo*_u = min_v L_u(v) (disjoint bits). d = fl(t − lo) adds u|d|, and
y = fl(d·fl(1/scale)) two more relative roundings; |d| ≤ 2Sa_u(1 + 5u). With y* = (L − lo)/scale,
|y − y*|·scale ≤ 4.0001u·Sa_u + 3.0001u|d| ≤ 10.01u·Sa_u. If θ = rne(y) is not clamped, |θ − y| ≤ ½. If y rounds
below 0 and is clamped to 0, then y* ≥ (lo* − lo)/scale ≥ −4.01u·Sa_u/scale and y* ≤ y + 10.01u·Sa_u/scale with
y ≤ −½, so |0 − y*|·scale ≤ 10.01u·Sa_u. If y ≥ 65,535.5 with a step per part, scale = fl(rmax/65,535) and
rmax ≥ (hi_u − lo_u)(1 − u) give y* ≤ 65,535(1 + 2.01u) + 4.01u·Sa_u/scale, and y* ≥ 65,535.5 − 10.01u·Sa_u/scale, so
|65,535 − y*|·scale ≤ 10.01u·Sa_u again (65,535·2.01u·scale ≤ 4.03u·Sa_u). With the common step,
σ ≥ (largest unit range)(1 + 1/512)/65,535·(1 − 2u) and d ≤ (the unit's real range) + 8.1u·Sa_u ≤ (1 + 8.1u)·(the
range) by H4b, so y ≤ 65,535/(1 + 1/512)·(1 + 30u) < 65,408 and no clamp acts. The same bound gives the hypothesis of
Proposition 1.6.7 on Θ: the float error of an entry is at most 10.01u·Sa_u/σ ≤ 10.01u·65,535 < 0.04 steps, so a unit's
largest entry is at most ⌈(hi − lo)/σ·(1 + 10⁻⁵)⌉ + 1, the term `qsum` adds for it (kern.rs 70), and the code asserts
qsum ≤ 256·IHMAX (q.rs 1709). (Without H4b the float error of t − lo, which is relative to Sa_u and not to the range,
could carry an entry past the clamp with an unbounded error, and `qsum` would stop being a bound; the chapter's
sentence that the step keeps every entry below 65,408 needs the condition.)
The min: when the unit's range is below scale/2 every entry is 0 and the error is L − lo ≤ range + 4.01u·Sa_u. The
part: off is the f64 sum of the lo_u (error ≤ 64ū·Sa_p) and off₃₂ its cast, u·Sa_p(1 + 5u); pv adds the fused
rounding u|pv| ≤ 1.003u·Sa_p (|pv| ≤ Sa_p + err, and n_p·scale/2 ≤ 10⁻³·Sa_p because scale ≤ 2.001·Sa_p/65,535).
For err: `sa` is an f32 sum (kern.rs 65), so sabs ≥ Sa_p(1 − 9u); err = n_p·scale/2·(1 + 10⁻⁶) + (48 + 2n_p)u·sabs
with n_p ≥ 4, cast to f32.

(b) v = fl(Tq − θ^m·a_m) with a_m = fl(α·σ_m): |v − (Tq − α·σ_m·θ^m)| ≤ u|v| + u|α|σ_m·θ^m ≤ u·mag_u·sc(1 + u),
because sc·mag_u ≥ |α|σ_m·θ^m_max + max|v| (kern.rs 1024). μ_u is the exact minimum of the computed v. The
subtraction, fl(1/sc) and the product lose 3u(1 + 1.01u) of (v − μ)/sc ≤ 65,533/(1 − u)², hence 3u·65,533.2 steps; no
value reaches 65,535, by sc = fl(rmax/65,533) or the common step from the same computed ranges (`det_spans`,
kern.rs 916–932; q.rs 716–719). |Tq − L^q| ≤ ((1 + u)⁴ − 1)·Sa^q_u, against `gt.err` = 8u·sabs(1 + 10⁻⁶)
(kern.rs 851). The centre's table (`centre_tab`, kern.rs 877–893, a `build_lut` with a step per part) contributes
|α| times its error by (a), against |α|·`ct.err`. The offset off = Σμ_u − α·ct.off is f64 (dust 70ū|off|) and cast
once. For the spare: 4u(1 − 12u) − 1.0001u ≥ 2.99u on mag and on |off|; the fused rounding u(|off| + sc·S) is at most
u|off| + 2.002u·sc·Σmag_u, because sc·θ_u ≤ (|hi_u| + |lo_u|)(1 + 4u) + sc/2; 3u·65,536(1 − 13u) − 3u·65,533.2 ≥ 8.2u
per unit; the grid's (1 + 10⁻⁶)(1 − 12u) ≥ 1; 8u(1 + 10⁻⁶)(1 − 12u) − 4.0001u ≥ 3.99u; and for the centre,
`ct.err`(1 − 12u) ≥ n_p·σ_m/2 + 55.9u·Sa^m_p.

(c) The first level sets A = pv exactly; each later level adds one rounding u|A_ℓ′|, at most five in all (H1). Own
tables: |A_ℓ′| ≤ 1.003·Σ_{j≤ℓ′} Sa_j, so the additions cost at most 5.02u·Sa_j per level; with (a), the level needs
n_p·scale/2 + 17.04u·Sa_j. `edet` is an f32 running sum of the err₃₂ (five roundings) and e₂ one more: a factor
(1 − 6u) at most, inside the (1 − 12u) with Lemma A5's (1 − 5u). So the float part has 55.99(1 − 12u) − 17.04 ≥ 38.9
units of u·Sa_j to spare, of which one is given to |w − w̄| (Lemma A2). Combined tables: |A_ℓ′| ≤ (1 + 6u)(|ŝ_ℓ′| + edet_ℓ′)
with |ŝ_ℓ′| ≤ Σ_{j≤ℓ′}(Sa^q_j + |α|Sa^m_j). Level j lies in at most c_j = 5, 5, 4, 3, 2, 1 of the five sums. The α
part, 5u|α|Sa^m_j, is within 44.9u|α|Sa^m_j. The q part, c_j·u·Sa^q_j, is within 3.99u·Sa^q_j except for
1.01u·(Sa^q_0 + Sa^q_1 + Sa^q_2) ≤ 1.01u·M′·Σ_c|wq_c| by H3b, which is 3.54u·Σ_c|wq_c| at M′ = 3.5 and inside the 8.48u·Σ_c|wq_c| that Lemma A2 leaves while M′ ≤ 8.3 (each coordinate's fields have maxima summing to at most M′). The terms u·edet_ℓ′ are within 5.5u·sc·n_p and the second-order parts of the other spares. ∎

**Lemma A4** (the main term; N₃). [proved, unrefereed] Under H1, H7, H8:

(a) dwa_ℓ ≥ (1 + 3.9·10⁻⁸)·‖D_ℓ(qv − α·mv)‖ for every α (q.rs 776–778);

(b) rho ≥ (1 + 9.9·10⁻⁷)·ρ_e + 0.99·10⁻¹² − 24.6ū·η·‖sig/d_ℓ‖₂ (mod.rs 1712–1745);

(c) N₃ ≤ dwa·rho·c₆·(1 − 5u) − 1.6·10⁻⁶·dwa·rho + (the third and fourth terms of the dust).

*Proof.* (a) Let Cq = Σd²qv², Bm = Σd²mv², Aqm = Σd²qv·mv, W² = Cq − 2αAqm + α²Bm. `cq` = Cq(1 + θ₁) with
|θ₁| ≤ g_{n/4+4} (q.rs 488–497: d² is exact, two products and n/4 + 1 sums per term), `bm` = Bm(1 + θ₂) with
|θ₂| ≤ g_{n+2} (mod.rs 1911–1916). `aqm` = dot32(mv32, qvd2) (q.rs 776): the factors are rounded once each to f32 and
`dot32` passes a term through at most n/64 + 5 rounded f32 operations on AVX-512 (q.rs 730–753) and n/64 + 6 on AVX2 (q.rs 423–449, one more addition for `t[k]`; the last
conversions are f64), so |aqm − Aqm| ≤ ((1 + u)^(n/64+8) − 1)·Σ|d²qv·mv| ≤ e′·√(Bm·Cq) with
e′ ≤ (n/64 + 8)u(1 + 80u) ≤ e − 0.99u, where e = max(n/64 + 8, 70)·u = 70u for n ≤ 2048 (q.rs 766; on AVX2 this step would fail past n = 3,967, where n/64 + 8 > 69, which H1 excludes). The f64 evaluation of
dw2 = cq − 2α·aqm + α²bm + 2|α|e√(bm·cq) loses at most 12.2ū(Cq + α²Bm). So, with x = |α|√Bm/√Cq,

    dw2 + 10⁻¹²·cq ≥ W² + Cq·(0.98·10⁻¹² − 1.2·10⁻¹³ − 4.7·10⁻¹³·x² + 1.17·10⁻⁷·x).

For x ≤ 2.4·10⁵ the bracket is positive. For larger x, W ≥ (x − 1)√Cq, so the deficit is at most 4.8·10⁻¹³·W². Either
way √(max(dw2, 0) + 10⁻¹²cq) ≥ W(1 − 2.4·10⁻¹³), and the factor 1 + 10⁻⁷ followed by the f32 cast leaves
(1 + 10⁻⁷)(1 − u − 2ū)(1 − 2.4·10⁻¹³) ≥ 1 + 3.9·10⁻⁸. (b) The encoder's e_c = fl(z_c − fl(fl(s·sig_c)·val_c)) has
|e_c − E_c| ≤ ū|e_c| + 24.6ū·η·sig_c (one rounded product, and val_c an f64 sum of at most seven f32 increments (H3b: six roundings, each on a partial sum that is a decoded value, at most M; (1 + 6)·3.5·(1 + small) ≤ 24.6). *Correction, 24 November 2026 (chapter 1, Editor's query 30):* this count was 28.1 = 2.01·3.5 + 6·3.5, counting two products in `s * sig * val` (mod.rs 1712); s (the f32 item scale) and sig_c (an f32 scale) multiply exactly in f64 (§0), so only the product with val_c rounds, as the referee's 24.6 (R5) counts. 28.1 remains a valid, looser constant); the division by d, the squares, the sum and the root lose at most (n/2 + 4)ū relatively. The
code stores a value v with (v as f64) ≥ fl(fl(ρ̂(1 + 10⁻⁶)) + 10⁻¹²) for its computed ρ̂ (mod.rs 1724, 1735–1745), and
the query computes the same f32 number (H7). (c) |Δ_V*·E| ≤ ‖D(qv − α·mv)‖·ρ_e + Σ_c|δΔ_c||E_c| (Proposition 1.2.1),
and c₆(1 − 5u) = 1 + 6.56·10⁻⁷, so dwa·rho·c₆(1 − 5u) − dwa·ρ_e ≥ dwa·rho·(1.6·10⁻⁶) − dwa·(the deficit of (b)). ∎

**Lemma A5** (the f32 evaluation; `fl`). [proved, unrefereed] Under H8, for f32 inputs,

    lb ≤ est* − (1 − 5u)·G − 10u·(|P| + |sa|),    and for dial ≥ 1,    ub ≥ est* + (1 − 5u)·G + 10u·(|P| + |sa|),

with est* = qm + alr·mr + s·A and G = dwa·rho·c₆ + fixed + s·e₂ as real numbers.

*Proof.* |P − (qm + alr·mr)| ≤ u|P|, |sa − s·A| ≤ u|sa|, |est − (P + sa)| ≤ u(|P| + |sa|)(1 + u), so
|est − est*| ≤ (2u + u²)(|P| + |sa|). 16u is a power of two, so fl ≥ 16u(1 − u)(|P| + |sa|). Each term of hh passes through
three rounded operations (the product, the factor c₆ and the last sum; or the fused operation and two sums), so
hh ≥ (G + fl)(1 − u)³. lb ≤ est − hh + u(|est| + hh),
so lb ≤ est* − hh(1 − u) + (3u + 2u²)(|P| + |sa|) ≤ est* − (1 − 4u)G − (15.9 − 3.1)u(|P| + |sa|). For ub,
fl(hh·dial) ≥ hh(1 − u) when dial ≥ 1, and ub ≥ est + fl(hh·dial) − u(|est| + fl(hh·dial)) gives
ub ≥ est* + (1 − 5u)G + (15.9 − 3.1)u(|P| + |sa|). ∎

So `fl` = 16u(|P| + |sa|) is used for 3.1 of its 16 units; the rest is spare. It does not pay for the additions that
build `adet` (their size is that of the partial sums, not of |sa|); Lemma A3 (c) charges those to `edet`.

**Lemma A6** (the fixed term and the constant 4·10⁻⁶; N₂, N₆ and the dust). [proved, unrefereed] Under H2, H4, H8 and (S),

    N₁ + N₂ + N₆ + dust ≤ (1 − 5u)·fixed.

*Proof.* fixed ≥ (1 − u)(1 − 6ū)·(T₁ + T₂ + 4·10⁻⁶) with T₁ = |α|·mn·(DA + ξ_c) and T₂ = e_inv·(qn + |α|·mn)·r_max.
Lemma A1 gives N₁ ≤ (1 − 6u)T₁(1 − 4ū). N₂ ≤ ‖Δ‖·‖ε‖ ≤ (‖q‖ + |α|‖m‖)·r_max·(e_inv − 10⁻¹² + e_z) by Lemmas 1.2.2, D1 and E4; qn and mn are within (n/2 + 2)ū of ‖q‖ and ‖m‖, which 10⁻¹³ of the 10⁻¹² covers; the cast's 6.1u·e_inv goes to the dust. So N₂ ≤ (1 − 6.1u)T₂ + (‖q‖ + |α|‖m‖)·r_max·max(0, e_z + 6.1u·e_inv − 0.9·10⁻¹²), the last being a
term of the dust. N₆ ≤ u(1 + g_n)|q·m| + g_n‖q‖‖m‖, and ‖q‖ ≤ 2^½(1 + 10⁻¹²), ‖m‖ ≤ 1.09, so N₆ ≤ 9.19·10⁻⁸ + (the first
term of the dust). Then (1 − 6.1u)·4·10⁻⁶ − 9.19·10⁻⁸ ≥ 3.9·10⁻⁶ ≥ dust by (S). ∎

So the constant 4·10⁻⁶ pays for: the f32 cast of q·m (at most 9.2·10⁻⁸, the only use that is always of that order),
and the f64-level terms collected in the dust, the largest of which is the rounding of z̃ (item 4). It is not drawn on for
m·r (Lemma A1), for the casts of `fixed`, `ewdet` or the tables' bounds, or for the f32 evaluation.

*Proof of Theorem A.* By Lemmas A1–A4 and A6, N₁ + … + N₆ ≤ (1 − 5u)(dwa·rho·c₆ + fixed + s·e₂) = (1 − 5u)·G: the
weights' term N₄ and the tables' term N₅ sum to at most (1 − 6u)·s·(ewdet + edet) ≤ (1 − 5u)·s·e₂ by Lemmas A2 and
A3 (c) (own tables: the last rounding of the weights is the η·u·ΣSa_p that A3 (c) leaves; combined tables: the
3.54u·Σ|wq_c| is within the 8.48u·Σ|wq_c| that A2 leaves); N₃ is Lemma A4 (c), with its dust terms in A6. So
|q·x − est*| ≤ (1 − 5u)·G and Lemma A5 gives lb ≤ est* − (1 − 5u)G ≤ q·x ≤ est* + (1 − 5u)G ≤ ub. ∎

**Not covered by Theorem A.** A deterministic sum handed from the integer path to the randomised levels
(`edet` at q.rs 1673), and every randomised level (chapter 3).

**Checks** [model].

| Script, output | What | Cases | Violations |
|---|---|---|---|
| `check_weights.py`, `out_weights.txt` | Lemma A2's three bounds in exact rationals; four regimes (general; every factor just above a power of two with \|wq\| ≪ \|α·wm\|; wq cancelling α·wm; like sizes) | 79,200 coordinates | 0 of W1, W2, W3; ratio 3.5·error/(ewdet's share): combined ≤ 0.5805, own before the last rounding ≤ 0.8622, own 1.1413 (above 1: Finding A2) |
| `check_tables.py`, `out_tables.txt` | Lemma A3 (a), (b): transcription of `build_lut`, `int_sigma`, `centre_tab`, `det_spans`, `combine_lut`; units of 1–4 fields; weights general, of wide range, cancelling (wq = α·wm·(1 ± 10⁻³…10⁻⁷)), at powers of two; worst and random codes | 1,204,736 own entries; 7,500 (part, codes) per path, four paths | 0 above the proved bounds, 0 above the code's `err`; largest error/`err` 0.908–0.968; 0 entries clamped with a common step (largest 65,407.3) |
| `check_eval.py`, `out_eval.txt` | Lemma A5 in exact rationals (with 1 − 4u and 11u, stronger than stated); six regimes (cancellation in P, in est, est near hh, mantissas just above powers of two, magnitudes 10⁻²⁰…10⁶) | 240,000 | 0; (need)/hh ≤ 0.99999992 |

The prior attempt's runs of the compiled code on four synthetic corpora (`out_e2e_*.txt`: for example 3,082,542
intervals checked with 0 deterministic violations, and 480,000 intervals with the exact score at most 0.633 of the
half-width from the midpoint) were not re-run in this session; they are consistent with Theorem A and far from its
boundary.

## B. Item 2: the hypotheses of Theorem 1.6.4

**The code.** Per deterministic level on the integer path (q.rs 1705–1723): B_ℓ = `id.b[l]`, the f64 running sum of
the parts' f32 offsets `off`; δ_ℓ = `id.e[l]` = δ_{ℓ−1} + (Σ_p err₃₂)(1 + 10⁻⁶) in f64; X = `x` =
fl(fl(dw·ntab[c_ν]) + ewdet) with dw = fl(fl(dwa·pconst)(1 + 10⁻⁶)) in f64; Rin = up(fl(fl(fl(X + δ_ℓ) − B_ℓ)/σ)),
Rout = up(fl(fl(fl(B_ℓ + δ_ℓ) + fl(ψ·X))/σ)), up(x) = ⌈fl(x + fl(fl(|x| + 1)·10⁻¹²))⌉ (kern.rs 475). The thresholds:
c_in = fl(fl(fl(t − tol) + fixed) − qm), c_out = fl(fl(t − ψ_max·fixed) − qm), mag = fl(fl(|t| + |fixed|) + |qm|)
(q.rs 1623–1624) and, per row (kern.rs 541–547, 569–575), r = fl(1/s), a = alr·mr (exact in f64),
slack = fl(fl(fl(mag + |a|)·r)·fl(2⁻⁴⁶/σ)), y = fl(fl(fl(c − a)·r)·fl(1/σ)),
T_in = ⌈fl(fl(y_in + slack) + |y_in|·2⁻⁴⁶)⌉, T_out = ⌊fl(fl(y_out − slack) − |y_out|·2⁻⁴⁶)⌋.

δ°_ℓ = δ_ℓ/(1 + 10⁻⁶)², as the chapter defines it. ŝ_ℓ is the ideal sum on the f32 weights (own tables: `cq.w`;
combined: wq − α·wm).

**Lemma B1** (Lemma 1.6.1 with the built B_ℓ, and the count after it). [proved, unrefereed] Under H1, H4b, H8, for
every row and level on the integer path, with own or combined tables,

    |σΘ + B_ℓ − ŝ_ℓ| ≤ need_ℓ,

where need_ℓ is the sum over the parts through ℓ of Σ_u min(σ/2, 2.001·Sa_u) + 11.02u·Sa_p (own tables) or of N_c with
its centre term read the same way (combined tables; Lemma A3 (b)). The built B_ℓ differs from the real sum of the
units' offsets by at most 1.01u·Σ_p Sa_p (own) or 1.0001u·Σ_p|off_p| + 70ū|off_p| (combined), and need_ℓ contains it.

*Proof.* Lemma 1.6.1's first sentence gives Θ = Σθ_u. Lemma A3 (a) and (b) bound each part's
|σ·S_p + off₃₂,p − ΣL_u| with the f32 cast of the offset included (the eleventh unit of u·Sa_p; the term 1.0001u|off|
of N_c), which is the triangle inequality the chapter's query 24 asks for. The f64 running sum of at most six f32
offsets adds at most 6ū·Σ|off₃₂,p|, inside the 0.01u·Sa_p (own) or the 70ū|off_p| (combined). ∎

**Lemma B2** (δ°_ℓ still bounds (1)). [proved, unrefereed] Under the same hypotheses, need_ℓ ≤ δ°_ℓ; on the path
with own tables need_ℓ ≤ δ°_ℓ − 42u·Σ_p Sa_p; and δ_ℓ − δ°_ℓ ≥ 2.0004ū(|B_ℓ| + δ_ℓ).

*Proof.* δ_ℓ ≥ (1 + 10⁻⁶)(1 − 7ū)·Σ_p err₃₂,p, so δ°_ℓ ≥ (1 − 1.0001·10⁻⁶)·Σ_p err₃₂,p, and err₃₂ ≥ (1 − u)·err. Own
tables: per part this is at least n_p·σ/2·(1 − 6.0·10⁻⁸) + 55.98u·Sa_p; the two factors of 1 + 10⁻⁶ on the grid term
are spent, one on the chapter's definition of δ° and all but 6·10⁻⁸ of the other restored, the f32 cast of `err`
taking the 6·10⁻⁸. So the grid term of δ° is *below* half a step per unit, by 3·10⁻⁸·σ a unit, and the float term
must pay for it. Per unit: if Sa_u ≥ σ/5 then 3·10⁻⁸·σ ≤ 2.52u·Sa_u, and 55.98 − 11.02 − 2.52 ≥ 42; if Sa_u < σ/5 the
unit's error is at most 2.001·Sa_u + 11.02u·Sa_u < 0.41σ, which leaves 0.09σ ≥ 42u·Sa_u. Combined tables: the grid
term is short by 3·10⁻⁸·sc a unit, within the 8.2u·sc a unit that the term 3u·65,536 has over 3u·65,533.2; the
centre's grid term |α|·n_p·σ_m/2 has been cast twice and is short by 6·10⁻⁸·|α|σ_m a unit, which the centre's float
term covers by the same two cases (44.9u|α|Sa^m_u spare). Last, δ_ℓ − δ°_ℓ ≥ 1.99·10⁻⁶·δ_ℓ, δ_ℓ ≥ 55.98u·Σ Sa_p ≥
55u·|B_ℓ| (own) or δ_ℓ ≥ 3.99u·Σ|off_p| ≥ 3.9u·|B_ℓ| (combined), and 1.99·10⁻⁶·3.9u ≥ 2.0004ū·1.01. ∎

This answers Editor's query 16's open point (the same slack is also spent on the `as f32` rounding): the slack that
survives the casts is not in the grid term at all; it is in the float term, and the proof needs the case split on
Sa_u against σ.

**Lemma B3** (Lemma 1.6.3 (i) and (ii), for B_ℓ of either sign). [proved, unrefereed] Under H8, for every margin
that is kept (not the sentinel), with the f64 numbers X ≥ 0, δ_ℓ ≥ 0, B_ℓ, ψ_ℓ ≥ 0 and σ > 0 (σ an f32),

    σ·Rin ≥ X + δ_ℓ − B_ℓ − 1.0002ū·|B_ℓ|,        σ·Rout ≥ B_ℓ + δ_ℓ + ψ_ℓ·X − 2.0004ū·(|B_ℓ| + δ_ℓ).

With Lemma B2: σ·Rin ≥ X + δ°_ℓ − B_ℓ and σ·Rout ≥ B_ℓ + δ°_ℓ + ψ_ℓ·X, whatever the sign of B_ℓ.

*Proof.* Let Q = (X + δ − B)/σ. s₁ = fl(X + δ) = (X + δ)(1 + δ₁), and s₁ − B = Qσ(1 + δ₁) + B·δ₁, so
q̂ = fl(fl(s₁ − B)/σ) ≥ Q − 3.01ū|Q| − 1.0001ū|B|/σ. The argument of the ceiling in `up` is at least
q̂ + 0.999·10⁻¹²(|q̂| + 1), and 0.999·10⁻¹²|q̂| ≥ 3.01ū|Q| + (terms in 10⁻²⁸|B|/σ). So Rin ≥ Q − 1.0002ū|B|/σ. The
cancellation that the chapter's proof of (ii) avoids by taking B < 0 costs exactly ū|B|: X + δ is rounded before B is
subtracted. For Rout, p = fl(ψX) = ψX(1 + δ₀) and s₁ = fl(B + δ) = (B + δ)(1 + δ₁) give
s₁ + p = Qσ(1 + δ₀) + (B + δ)(δ₁ − δ₀), so q̂ ≥ Q − 3.01ū|Q| − 2.0002ū|B + δ|/σ, and `up` absorbs the relative term as
before. Multiplication by σ is exact in the reals. ∎

**Lemma B4** (Lemma 1.6.2, every order of ū). [proved, unrefereed] Let t and tol be f64, fixed ≥ 0, qm, alr, mr,
s > 0 and σ > 0 be f32, ψ_max an f32, and assume H8 for the f64 operations above. Then, exactly,

    fl(fl(y_in + slack) + |y_in|·2⁻⁴⁶) ≥ K_in/σ,        fl(fl(y_out − slack) − |y_out|·2⁻⁴⁶) ≤ K_out/σ,

so T_in ≥ K_in/σ and T_out ≤ K_out/σ before the clamp, for any tol and any dial; and
|y − K/σ| ≤ 8.03ū|y| + ū(3.001|a| + 2.001(fixed + |qm|))/(sσ).

*Proof.* Write C = t − tol + fixed − qm, so K_in = (C − a)/s. c_in = C + δ_c with
|δ_c| ≤ ū(|fl(t − tol)| + |fl(fl(t − tol) + fixed)| + |c_in|) ≤ ū(1 + 2ū)(3|c_in| + 2·fixed + 2|qm|), using
|t − tol| ≤ |c_in| + fixed + |qm| up to roundings. a is exact. y is (c_in − a)/(sσ) times five factors 1 + δ (the
subtraction, 1/s, 1/σ, two products), so y = (K/σ)(1 + θ) + (δ_c/(sσ))(1 + θ) with |θ| ≤ g₅, and
|K/σ| ≤ (|y| + 1.0001|δ_c|/(sσ))/(1 − g₅). Also |c_in| ≤ |c_in − a| + |a| ≤ |y|·sσ(1 + 4.01ū) + |a|. Hence

    |y − K/σ| ≤ 5.01ū|y| + 1.0001·|δ_c|/(sσ) ≤ 8.03ū|y| + ū(3.001|a| + 2.001(fixed + |qm|))/(sσ).

The computed slack is at least (|t| + fixed + |qm| + |a|)·2⁻⁴⁶/(sσ)·(1 − 7ū) (two sums for mag, one with |a|, 1/s,
2⁻⁴⁶/σ and two products), that is 127.99ū·(mag + |a|)/(sσ), and |y|·2⁻⁴⁶ = 128ū|y| exactly. The two outer additions
lose at most 2.01ū(|y| + slack). So the argument of the ceiling is at least

    K_in/σ + (128 − 2.01 − 8.03)ū|y| + (127.99(1 − 2.01ū) − 3.001)ū·(mag + |a|)/(sσ) ≥ K_in/σ.

For c_out, ψ_max·fixed is exact in f64 (two f32 factors), so |δ_c| ≤ ū(1 + ū)(2|c_out| + |qm|), smaller than above
and free of ψ_max; the floor's argument is at most K_out/σ by the mirrored inequality. ∎

The spare is a factor 117.96/8.03 = 14.7 on the relative term and 42 on the absolute one, the chapter's "about 14".
No second-order term was dropped; the first-order proof was right in its constants.

**Corollary B5** (integer decisions are sound). [proved, unrefereed] Assume the hypotheses of Theorem A, H4b and (S). On the integer path
with own or combined tables, IN at level ℓ implies q·x ≥ t − tol, and OUT at level ℓ with ψ_ℓ ≥ 1 implies q·x < t.

*Proof.* Lemmas B1–B4 are the hypotheses of Theorem 1.6.4 ((1) with the built B_ℓ and allowance δ°_ℓ; the two margin
inequalities; the thresholds), and Proposition 1.6.7 is the compare. So IN gives est − hh ≥ t − tol and OUT gives
est + ψ_ℓ·hh < t, with est = qm + alr·mr + η·ŝ_ℓ and hh = η·X + fixed. It remains that |q·x − est| ≤ hh. This is the
decomposition of §A with N₅ = 0: N₁ + N₂ + N₆ + dust ≤ fixed (Lemma A6); N₃ ≤ dwa·ρ_e ≤ η·dwa·pconst·ntab·(1 + 10⁻⁶)(1 − 4ū),
because the real η·pconst·ntab is at least rho/(1 + u)² and rho ≥ (1 + 9.9·10⁻⁷)ρ_e up to the dust (Lemma A4; this is
Lemma 1.6.3 (iii), with the factor 1 + 1.87·10⁻⁶); N₄ ≤ η·ewdet(1 − ū) with combined tables (Lemma A2). With own
tables N₄ exceeds η·ewdet by at most η·u·Σ_p Sa_p (Finding A2), and Lemma B2 gives (1) with 42u·ΣSa_p to spare, so the
proof of Theorem 1.6.4 yields est − hh ≥ t − tol + 42u·η·ΣSa_p and est + ψ_ℓ·hh < t − 42u·η·ΣSa_p, which covers it. ∎

**Checks** [model].

| Script, output | What | Cases | Violations |
|---|---|---|---|
| `check_int2.py`, `out_int2.txt` (the prior attempt's `check_int.py` with the bounds as stated here) | Lemma B4 in exact rationals: η from 10⁻⁷, \|α\| to 10³·N(0,1), dials to 10⁶, tol to 10³; K/σ placed on integers and stepped an ulp; c − a at cancellation | 400,000 | 0 arguments on the wrong side; 0 above the bound on \|y − K/σ\|; least spare 15.4 times that bound |
| the same | Lemma B3 in exact rationals: quotients placed next to integers up to 3·10⁶, B_ℓ ≥ 0 in a third | 200,017 (66,684 with B_ℓ ≥ 0) | 0 for Rin (0 with B_ℓ ≥ 0), 0 for Rout; Rin or Rout below the exact quotient: 0 |
| `check_tables.py`, `out_tables.txt` | Lemma B1's per-part bounds on the integer path, own and combined tables | 7,500 (part, codes) each | 0 |

## C. Item 3: the full-vector step

**The code.** Two kernels score a stored row against the query in f32, and every caller compares the score with the
same bound e = `full_err_qn` = fl(fl((N + 6 + n mod 16)·u·qn·√x₂·1.01) + 10⁻¹²), N = ⌊n/16⌋ (q.rs 1057–1059): in if
s ≥ fl(t + e), out if s < fl(t − e), otherwise the exact integer product.

- `dot_f16` (kernel.rs 80–103 on AVX-512; 143–166 on AVX2), used by `exact_ge2` (q.rs 1067–1081), one row at a
  time. AVX-512: two 16-lane accumulators over 32 dimensions a step by fused operations, one more step of 16 into the
  first, the sum of the two, `_mm512_reduce_add_ps`, then the last n mod 16 dimensions one at a time as
  fl(r + fl(x_i·q_i)). AVX2: four 8-lane accumulators, (s₀ + s₂) + (s₁ + s₃), `hsum_ps` (three additions deep), the
  same tail.
- `dot_f16_x4` (kernel.rs 108–128 on AVX-512; 172–193 on AVX2), four rows a pass, used by the bulk decisions
  `decide_full_from` (q.rs 2893–2898) and `decide_full_packed` (q.rs 2927–2952) and by `topk_f16` (query.rs 134–165,
  called with `full_err_qn` at q.rs 2869; its use of the bound was read at the call only). AVX-512: *one* 16-lane
  accumulator per row over all N steps, `_mm512_reduce_add_ps`, the tail. AVX2: two 8-lane accumulators per row over
  N steps, their sum, `hsum_ps`, the tail. Most full-vector decisions of a threshold query are made by this kernel.

**Lemma C1.** [proved, unrefereed] Let q be the scaled query (f16 values times a power of two, exact in f32), x a
stored row (f16), and

    h = ⌈N/2⌉ + 5 + (n mod 16)  for `dot_f16`,        h₄ = N + 4 + (n mod 16)  for `dot_f16_x4`.

Assume **(R)**: on AVX-512, `_mm512_reduce_add_ps` adds its 16 lanes as a tree of depth at most 4. (The AVX2 kernels
write their reductions out and need no assumption.) Then, with h′ the count of the kernel used,

    |s − q·x| ≤ ((1 + u)^h′ − 1)·Σ_i|q_i x_i| ≤ h′·u·(1 + 1.01·h′·u)·‖q‖·‖x‖.

If moreover x₂ ≥ ‖x‖², n ≤ 4096 and ‖q‖·√x₂ ≤ 4,000, then for either kernel s ≥ fl(t + e) implies q·x ≥ t and
s < fl(t − e) implies q·x < t, for every f64 t.

*Proof.* `dot_f16`: a term of the vector part enters a lane's fused chain (at most ⌈N/2⌉ operations: the first
accumulator takes the extra step when N is odd), then the sum of the accumulators (one), the reduction (at most
four) and the n mod 16 tail additions: at most h rounded operations. `dot_f16_x4`: the chain has N operations; then
the reduction of 16 lanes (four, by (R)) on AVX-512, or the sum of the two accumulators and `hsum_ps` (one and three)
on AVX2; then the tail: at most h₄. In both, a tail term is rounded as a product and passes through at most n mod 16
additions, fewer. The f16-to-f32 conversions are exact and no product underflows (f16 magnitudes are at least 2⁻²⁴ and
the query's scaling is by a power of two between 2⁻⁴⁰ and 2⁴⁰), so §0's bound applies with v = u; Cauchy–Schwarz
gives the second form. For the decisions: qn ≥ ‖q‖(1 − (n/2 + 2)ū) (q.rs 294), so
e ≥ (N + 6 + n mod 16)·1.0099·u·‖q‖‖x‖ + 0.99·10⁻¹². The coded count is h₄ + 2 and at least h + N/2 + ½, and
1.01·h′²·u ≤ 2 + 0.0099·h′ for h′ ≤ 275 (n ≤ 4096: 1.01·275²·u = 0.0046), so e − |s − q·x| ≥ 0.99·10⁻¹² for either
kernel. fl(t ± e) is within ū(|t| + e) of t ± e, which is below 0.99·10⁻¹² when |t| + e ≤ 8,900; then s ≥ fl(t + e)
gives q·x ≥ s − |s − q·x| ≥ t, and likewise below. When |t| + e > 8,900 and ‖q‖√x₂ ≤ 4,000, |s| ≤ 4,001 < |t| − e − 1,
so only the branch that agrees with the sign of t can be taken, and it is right because |q·x| ≤ 4,000 < |t|. ∎

**How much room the coded count has.** For `dot_f16` the coded N + 6 + n mod 16 is about twice h. For `dot_f16_x4`
it is h₄ + 2: two units to spare at every n, and the bound is nearly attained (0.9636 of the coded bound at n = 4096,
0.9384 at 2048, 0.8618 at 768, below). The count must not be halved on the strength of `dot_f16`.

**(R) is load-bearing.** For `dot_f16` any lowering of the 16-lane reduction is covered once n ≥ 320 (depth at most
15, and ⌊N/2⌋ − 10 ≥ 0), so (R) matters only below that. For `dot_f16_x4` the coded count allows a reduction of depth
at most 6: a deeper lowering breaks the proof at every n. (R) was not established from this repository: neither this
track nor the referee read a binary or the toolchain's `stdarch` source (the referee recalls, unchecked, that it
reduces by halves). The check that would settle it is the disassembly of `dot_f16_x4` in the AVX-512 build, or that
source. Until then the AVX-512 half of the lemma is a proof under a named hypothesis.

The kernels' own doc comment (kernel.rs 77, 141, "(n/16 + 4)·2⁻²⁴·Σ|q_i x_i|") has no term for the tail and is short
for n not a multiple of 16; `full_err_qn` does not use it.

**Checks** [model] (`check_full.py`, `out_full.txt`). Both builds of both kernels, n ∈ {16, 31, 32, 33, 47, 48, 63,
64, 100, 255, 256, 768, 783, 1024, 2048, 4096}, five kinds of input: unit rows and queries; a query next to the row
(all products positive); the tie pattern (each of the first 32 or 16 lanes starts at 1 and then adds products of
exactly half an ulp, so every addition is a tie and rounds down); a few large coordinates; row norms to 1.0003 with
query norms in [2^(−½), 2^½]. Exact products in integers.

| Kernel | Cases | Above the proved bound | Above the coded bound | Largest error / coded bound | Largest error / proved bound |
|---|---|---|---|---|---|
| `dot_f16` | 9,640 | 0 | 0 | 0.4799 (n = 4096) | 0.9549 (h) |
| `dot_f16_x4` | 9,640 | 0 | 0 | 0.9636 (n = 4096) | 0.9807 (h₄) |

The referee's independent transcription (`referee/ref_full.py`) has the same figures, 0 wrong decisions at thresholds
placed on the exact score and next to s ∓ e, and 0 above the coded bound for `dot_f16` with a sequential reduction.
The prior attempt's run of the compiled `dot_f16` (`out_dotf16.txt`, not re-run) reached 0.36 of the coded bound; it
says nothing about `dot_f16_x4` or about (R).

## D. Item 4: defect 7, the rounding of z̃

**The code.** `quant_basis` (mod.rs 705–755): Vq = the f64 values fl(int8·vsc); X by Newton–Schulz;
e_inv = defect(fl(Vq·X))·(1 + 10⁻⁶) + 10⁻¹², defect the computed Frobenius norm of T − I. `rows_of` (mod.rs
1614–1629): r̂ = fl(x − m) in f64, z̃ = fl(X·r̂) by `dgemm`. The margins named as absorbing the rounding: the +10⁻⁹ in
`NuCut`'s E_α (q.rs 877) and the 4·10⁻⁶ of the fixed term (q.rs 792).

**Lemma D1.** [proved, unrefereed] For n ≤ 4096 and every row, with V the real basis (int8 times vsc), X the stored
inverse, ε = r − Vz̃ and G = ‖|V||X|‖_F (entrywise absolute values),

    ‖ε‖ ≤ (e_inv − 10⁻¹² + e_z)·‖r‖,    e_z = 2g_{n+2}·G.

*Proof.* ε = (I − VqX)r − (V − Vq)z̃ − Vq(z̃ − X r̂) − VqX(r̂ − r). For a product of n terms in any order,
|z̃ − Xr̂| ≤ g_n|X||r̂| entrywise, so ‖Vq(z̃ − Xr̂)‖ ≤ g_n·G·‖r‖(1 + ū). |V − Vq| ≤ ū|V| and |r̂ − r| ≤ ū|r| entrywise give
the second and fourth terms at most 2.01ū·G·‖r‖. The computed T = fl(VqX) has |T − VqX| ≤ g_n|Vq||X|, so
‖I − VqX‖_F ≤ ‖T − I‖_F + g_n·G; the computed defect is at least ‖T − I‖_F(1 − n²ū), and n²ū ≤ 1.9·10⁻⁹ is inside the
factor 1 + 10⁻⁶. Summing: ‖ε‖/‖r‖ ≤ (e_inv − 10⁻¹²) + (2g_n + 2.02ū)·G ≤ e_inv − 10⁻¹² + 2g_{n+2}·G. ∎

**Whether the margins cover it.** e_inv is a proved bound on ‖ε‖/‖r‖ exactly when e_z ≤ 10⁻¹² (call this C7). Since
G ≥ ‖VX‖_F ≈ √n, C7 needs 2(n + 2)ū·√n ≤ 10⁻¹², so it can hold only for n ≤ 270, and in the transcription it fails
from n = 64 at condition 30, from n = 16 at condition 227 and at n = 128 for every basis (`out_basis_py.txt`). Otherwise the excess
(e_z − 10⁻¹²)·(‖q‖ + |α|‖m‖)·‖r‖ has to come from the outer margins:

- *The 4·10⁻⁶ of h_fix.* [proved, unrefereed, under (S)] It is the last term of the dust, and Lemma A6 covers it
  when dust ≤ 3.9·10⁻⁶. With e_z = 1.8·10⁻⁹ (n = 768, condition 227: the prior replica's figure, reproduced by the referee in numpy as 1.78·10⁻⁹ at condition 247, `referee/out_ref_chi.txt`) that holds while
  (‖q‖ + |α|‖m‖)·r_max ≤ 2,100, so for |α|‖m‖ up to about 10³. Nothing in the code bounds |α|.
- *The 10⁻⁹ of `NuCut`.* **Not proved.** It would need (‖q‖ + |a|‖m‖)·r_max·(e_z − 10⁻¹²) ≤ 10⁻⁹, that is
  (‖q‖ + |a|‖m‖)·r_max ≤ 0.55 at e_z = 1.8·10⁻⁹, and ‖q‖ alone is at least 2^(−½). The statement in §1.9, defect 7,
  that the +10⁻⁹ absorbs the missing rounding does not follow from a worst-case count at n = 768.

No row was found to violate e_inv itself. The worst-case count assumes n rounding errors aligned in every coordinate,
and the observed error is far smaller: at most 2.2% of e_inv at condition 227 and 79% at condition 10⁶ (n ≤ 128, this
session), 1.4% at n = 768 and condition 227 (prior replica). So in practice it is e_inv's own 10⁻¹² that absorbs the
rounding, with a factor of about 50 in hand at the shipped sizes; that is an observation [model], not a proof.

*Repair proposed.* Add e_z = 2(n + 2)ū·‖|V||X|‖_F to e_inv at build (one n × n product per group). At n = 768 and
condition 227 that raises e_inv from 1.5·10⁻¹² to about 1.8·10⁻⁹, which adds at most 2·10⁻⁹·(‖q‖ + |α|‖m‖)·r_max to
h_fix (against its 4·10⁻⁶) and to E_α (against its 10⁻⁹, a visible but small widening of the norm-sort bound). With
it the last term of the dust drops out of (S), and Proposition 1.7.5's hypothesis e_inv ≥ ‖ε‖/‖r‖ holds for every basis.

**Checks** [model] (`check_basis.py`, `out_basis_py.txt`). n ∈ {16, 32, 64, 128}, condition ∈ {1, 30, 227, 10⁴, 10⁶};
rows: random, a basis vector (z̃ near a unit vector), the direction X stretches most, a residual of norm 10⁻⁶, and
power-of-two coordinates; each an f16 row less an f32 centre. 2,000 rows with ε in exact rationals: 0 above e_inv·‖r‖,
0 above Lemma D1's bound. The prior replica in Rust (`out_basis.txt`, `out_basis_hunt.txt`: up to n = 768 and
condition 10⁶, 0 rows above e_inv, worst 0.895·e_inv) was not re-run.

## E. Item 5: the counts behind the repairs of defects 2 and 5

**Lemma E1** (m·r in f32; defect 5). [proved, unrefereed] Let k be a stored key, ã = k/32767, mn the f64 norm of the
centre (mod.rs 1888) and mn₃₂ = fl32(mn). The code computes a₃₂ = fl(k/32767) and mr = fl(fl(mn₃₂·a₃₂) − fl(mn₃₂²))
in f32 (q.rs 1575, 1591, 1595). For n ≤ 4096, under H8,

    |mr − (‖m‖ã − ‖m‖²)| ≤ 4u·(1 + ‖m‖)·‖m‖·(1 + 2·10⁻⁶),

which is at most 4.9830·10⁻⁷·‖m‖ for ‖m‖ ≤ 1.09, inside the 5·10⁻⁷·‖m‖ that DA carries (index.rs 4–6), with
1.70·10⁻⁹·‖m‖ to spare.

*Proof.* mn₃₂ = ‖m‖(1 + δ₀) with |δ₀| ≤ u(1 + 4·10⁻⁶): the f64 sum of squares and its root are within (n/2 + 1)ū ≤
2.3·10⁻¹³ relatively, then one f32 rounding. a₃₂ = ã(1 + δ₁); the two products and the difference add δ₂, δ₃, δ₄,
each at most u. With |ã| ≤ 1, |fl(mn₃₂·a₃₂) − ‖m‖ã| ≤ ((1 + |δ₀|)(1 + u)² − 1)·‖m‖ and
|fl(mn₃₂²) − ‖m‖²| ≤ ((1 + |δ₀|)²(1 + u) − 1)·‖m‖², each 3u(1 + 1.5·10⁻⁶) relatively; the difference adds
u·(‖m‖ + ‖m‖²)(1 + 3.1u). The sum is 4u(1 + ‖m‖)‖m‖(1 + 2·10⁻⁶). At ‖m‖ = 1.09(1 + 2.3·10⁻¹³), the largest centre
`centres_of` accepts, 4u·2.09·(1 + 2·10⁻⁶) = 4.9830·10⁻⁷. ∎

The comment's count (index.rs 4–5) is right. The bound is nearly attained: the sweep below reaches 0.918 of it, and
4.39·10⁻⁷·‖m‖ at ‖m‖ = 1.0066, so 5·10⁻⁷ has little room and CENTRE_NORM_MAX could not be raised past 1.097.

**Lemma E2** (the key). [proved, unrefereed] For a row x of cluster c with stored key k (`key_of`, index.rs 15–17;
`rows_of`, mod.rs 1604–1609), ã = k/32767 and m̂ = m/‖m‖,

    |ã − x·m̂| ≤ max(0.5/32767 + ū, ξ_c) + δ_a,    δ_a ≤ (1.5n + 3)ū·‖x‖.

*Proof.* The build computes a = fl(Σ x_i·fl(m_i/mn)) in f64: n products and sums, one rounding in each m̂_i and the
relative error (n/2 + 1)ū of mn, so |a − x·m̂| ≤ δ_a. If |a| ≤ 1 the key is round(fl(32767a)), within
0.5 + 32767ū of 32767a. If |a| > 1 the key is ±32767, ã = ±1, and |ã − a| = |a| − 1, which is at most the excess
`key_of` returns (rounded up by 1 + 4ū after one rounding) and so at most ξ_c. ∎

**Lemma E3** (`root_up`; defect 2). [proved, unrefereed] Let n ≤ 4096, q the scaled query, qn its computed norm
(q.rs 294), β = fl(q·p) the computed f64 product with the anchor p (q.rs 232), |‖p‖² − 1| ≤ 2·10⁻¹² + (n + 2)ū (the
comment's condition at q.rs 281; the check that enforces it, in `v2::prepare`, was not read), m̂ = m/‖m‖,
cm = fl(fl(q·m)/mn), pm the f64 product of p with the stored m̂ (q.rs 934) and rm = fl(cm − fl(β·pm)). Then, with the
slacks as coded (q.rs 283, 930, 938),

(a) ρ_⊥ = `rho` ≥ ‖q − βp‖;  (b) `s1` ≥ √(‖q‖² − (q·m̂)²);  (c) `rp` ≥ √(‖q − βp‖² − ((q − βp)·m̂)²).

*Proof.* `root_up(d, slack)` = fl(fl(√fl(max(d, 0) + slack))·(1 + 10⁻¹²)) has square at least
(max(d, 0) + slack)(1 + 2·10⁻¹² − 6ū), so it suffices in each case that the exact square X is at most d + slack for
the computed d and slack (the slack's own evaluation loses at most 5ū of it).

(a) X = ‖q‖² − β² + β²(‖p‖² − 1) + 2β(β − q·p). ‖q‖² ≤ qn²(1 + (n + 1.01)ū) (n − 1 sums, the root twice).
|β − q·p| ≤ g_n‖q‖‖p‖, so |2β(β − q·p)| ≤ 2.0001nū·qn². d = fl(fl(qn²) − fl(β²)) ≥ qn² − β² − 2.01ū·qn² (each of the three roundings acts on its own operand: ū·qn², ū·β² and ū|qn² − β²|, together 2ū·max(qn², β²)). So X ≤ d + (3n + 3.1)ū·qn² + (2·10⁻¹² + (n + 2)ū)β², and the
coded slack (4n + 16)ū·qn² + 2·10⁻¹²β² exceeds it by at least 10ū·qn² (β² ≤ qn²(1 + 10⁻¹¹)).

(b) |cm − q·m̂| ≤ (1.5n + 2)ū‖q‖(1 + 10⁻¹²) (the product, the norm, the division), so
|cm² − (q·m̂)²| ≤ (3n + 4.01)ū‖q‖². X ≤ d + (n + 1.01 + 3n + 4.01 + 2.01)ū·qn² = d + (4n + 7.1)ū·qn² ≤ d + slack.

(c) Let m̂_c = m/mn. pm is within (n + 1)ū of p·m̂_c (n products and sums, one rounding in each stored m̂_i), cm within
(n + 1)ū‖q‖ of q·m̂_c, and the product and the difference add 2ū‖q‖: |rm − (q − βp)·m̂_c| ≤ (2n + 4)ū‖q‖(1 + 10⁻¹²).
(q − βp)·m̂ is that times mn/‖m‖ = 1 + θ, |θ| ≤ (n/2 + 1)ū, and |(q − βp)·m̂| ≤ ‖q‖(1 + 10⁻¹²). So g = (q − βp)·m̂
has |rm − g| ≤ (2.5n + 5.1)ū·qn, g² ≥ rm² − 2|rm||rm − g|, and by (a)
X = ‖q − βp‖² − g² ≤ ρ_⊥² − rm² + 2|rm|(2.5n + 5.1)ū·qn ≤ d + 3.01ū(ρ_⊥² + rm²) + 2|rm|(2.5n + 5.1)ū·qn ≤ d + slack,
the slack being 2|rm|(3n + 8)ū·qn + 6ū(ρ_⊥² + rm²). ∎

*The comments' counts.* With the slack's own addition counted, the counts here are 4n + 6.1 for ρ_⊥ and 4n + 8.1 for
s1, below the comments' 4n + 8 (q.rs 279–281) and 4n + 10 (q.rs 928–929): those two comments are right. (An earlier
version of this section charged the difference's roundings as 6ū·qn² and called them short; the referee's R10
corrected it.) The third comment (q.rs 936–937) is short: its own list (1.5n + 2, n, three roundings) sums to 2.5n + 5
where it writes 2.5n + 4, and the rounding of each stored m̂_i adds one more, 2.5n + 5.1 in all. The coded 3n + 8
covers it, so the repair of defect 2 stands with the code as it is. For the default anchors (the centres' directions,
mod.rs 2182) the norm condition of (a) holds within (n + 2)ū by construction; the check on loaded anchors was not read.

**Lemma E4** (r_max). [proved, unrefereed] Under H2, H4, H8, the stored r_max (mod.rs 1928–1931:
the largest over the cluster's keys of fl√max(x₂ + mn² − 2mn·al, 0), al = ã − (DA + ξ_c)) is at least ‖r‖ for every
row of the cluster.

*Proof.* ‖r‖² = ‖x‖² + ‖m‖² − 2‖m‖(x·m̂). By Lemma E2, x·m̂ ≥ ã − max(h + ū, ξ_c) − δ_a ≥ al + 5·10⁻⁷ − ū − δ_a, so the
real ‖x‖² + ‖m‖² − 2‖m‖·al exceeds ‖r‖² by at least 2‖m‖·4.9·10⁻⁷. x₂ = 1 + max(0, max‖x‖² − 1)(1 + 10⁻⁹) + 10⁻¹²
(mod.rs 2293, the norms computed in f64 within (n + 1)ū‖x‖²) exceeds ‖x‖² by at least 5·10⁻¹³ for ‖x‖² ≤ 2 and by
0.99·10⁻⁹(‖x‖² − 1) beyond. The f64 evaluation and the root lose at most 5ū(x₂ + mn² + 2mn|al|), and mn against ‖m‖ at
most 2.3·10⁻¹³·‖m‖(‖m‖ + 2|al|): the part proportional to ‖m‖ is inside 2‖m‖·4.9·10⁻⁷ (|al| ≤ 42 by H4), and
5ū·x₂ is inside the margin of x₂ (at most 1.2·10⁻¹⁵ against 5·10⁻¹³ for x₂ ≤ 2, and below 0.99·10⁻⁹(x₂ − 1) beyond). ∎

This is the referee's sketch written out; with it H5 is no longer a hypothesis.

**Checks** [model].

| Script, output | What | Cases | Violations |
|---|---|---|---|
| `check_mr.py`, `out_mr.txt` (prior attempt's script, re-run) | Lemma E1 with the f64 norm as reference: every key × 18,005 centre norms in (0, 1.09], among them 2,000 in [1, 1.0001], 500 within 10⁻⁶ of 1.09, 2,000 just above powers of two | 1,179,957,675 | 0; largest error 0.918 of the bound, 4.39·10⁻⁷·‖m‖ at ‖m‖ = 1.0066, key −32669; 0.878 of 5·10⁻⁷·‖m‖ |
| `check_root.py`, `out_root.txt` (prior attempt's script, re-run) | Lemma E3 in exact rationals, n ∈ {8, 32, 64, 256, 768}; queries equal to a centre, near a centre or an anchor (10⁻⁹ to 10⁻²), generic; two summation orders | 12,750 | 0 for ρ_⊥, s1, rp; the difference's rounding used at most 4.7% (ρ_⊥) and 11% (s1) of the slack. The form at 8c0b316f9 is short in 1,537 (ρ_⊥) and 952 (s1) of the same cases |

The check of rp never drew on its slack (largest share 0.0000): its cases do not stress (c), which rests on the proof.

## What remains

Conditions the code does not assert, all of which Theorem A or its corollaries use:

1. (S), a bound on the absolute f64 roundings, which grow with 1 + |α|. A clamp on `alr` and e_z added to e_inv
   would turn it into a condition on the build.
2. H3b with M′ ≤ 8.3 (the sum of each coordinate's field maxima); the code asserts the decoded maximum only.
3. H4, every row of norm at most 41 (so ξ_c ≤ 40).
4. H4b, every deterministic field straddles zero: integer path with own tables only.
5. With own tables, a decoded maximum of at most 3.003 if `ewdet` is to stand alone (Finding A2); otherwise the
   tables' term covers the difference. Not a condition of Theorem A.
6. (R), the depth of `_mm512_reduce_add_ps`, for Lemma C1 on AVX-512; needed at every n by `dot_f16_x4`.

Also open:

- The extension of the dust to queries with f16 values of 2 or more before scaling (δqv's second form) is the
  referee's sketch written out here; nobody else has read it, and no check exercises that branch.
- The hand-over of the integer sum to the randomised levels (q.rs 1659–1674) and the randomised levels themselves.
- The exactness of `part_sums2` (H1) and the lane orders rest on crate tests; no binary was run in this session.
- This track ran no end-to-end model; the referee's (`referee/ref_theoremA.py`) found 0 of 69,432 intervals outside.
- Finding A2 was shown per coordinate (and by the referee for a vector of 64), not as a violated certificate on a
  built index.
- The 10⁻⁹ of `NuCut` has other uses (the f64 evaluation of its D and E) that were not counted here.
- The anchor-norm check behind Lemma E3 (a) for loaded anchors was not read.
