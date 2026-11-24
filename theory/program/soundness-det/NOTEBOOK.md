# soundness-det: working notes

Track: floating-point soundness of the deterministic certificate (chapter 1: 1.2.3, §1.6, full vectors, defects 2, 5,
7). Results are in `CLAIMS.md`; this file records what was done, in order, and what was tried and dropped.

## 24 November 2026

**Start.** Read `theory/README.md`, `00-notation.md`, `01-certificates.md` §§1.1, 1.2, 1.6, 1.9 and the Editor's
queries 16, 19, 24, 26; the code in the working tree (commit 7fd1f08): `index.rs` 1–135; `v2/q.rs` 160–330, 420–800,
840–1085, 1500–2070; `v2/kern.rs` 1–95, 196–231, 386–579, 840–1039; `v2/mod.rs` 262–300, 495–520, 700–760, 1278–1292,
1601–1630, 1686–1745, 1886–1932, 2296–2310; `kernel.rs` 77–166. `referee-kernel.md` was not re-read beyond what the
chapter quotes of it.

**What the previous attempt left.** Three Python scripts with outputs (`check_int.py`: thresholds and margins;
`check_mr.py`: m·r over every key; `check_root.py`: `root_up`), a corpus generator, and a Rust program `emu/` with
its outputs (`out_e2e_*`, `out_tables_*`, `out_basis*`, `out_dotf16.txt`). No statements or proofs. The outputs name
lemmas ("B3", "B4", "E1") of a write-up that does not exist; the lettering here keeps those three names for the same
subjects. The Rust program was neither built nor extended; its outputs are cited as the prior attempt's, not re-run.

**Order of work.**

1. Wrote out the f32 level evaluation operation by operation (q.rs 1939–1962) and listed what each allowance must
   pay for. First surprise: `fl` = 16u(|P| + |sa|) cannot pay for the additions that build `adet` over the levels
   (their size is that of the partial sums). They have to come out of `edet`. Counted: own tables have room
   (17 of 56 units); combined tables only just, and only by borrowing 3.54u·Σ|wq| from `ewdet`'s spare for the first
   three levels (Lemma A3 (c)).
2. Counted the weights' roundings. Own tables: four roundings on the centre's side (fl32(mv), ·sig, ·α, the
   subtraction), so 4u·3.5 = 14u against 12.012u. The comment at q.rs 790 does not hold as written for own tables.
   `check_weights.py` finds a coordinate at 1.1413 (limit 14/12.012 = 1.1655). Resolution: the last rounding is an
   error of the table's own weight, and `err` has 38 units of u·Sa to spare. Recorded as Finding A2. The chapter's
   "6 and 24" for the largest decoded value becomes 3.003 and 6.006.
3. The key: a key is rounded or clamped, never both. That is what lets |α|·‖m‖·(DA + ξ_c) survive its f32 cast for
   every α (Lemma A1); the first attempt, charging the cast to the 4·10⁻⁶, needed |α|‖m‖ ≤ 10⁶.
4. Absolute f64 errors (the f64 sum for mv, the encoder's e_c, q·m, the rounding of z̃) are not relative to anything
   in the half-width and scale with |α|. Collected them as the dust D and the size condition (S). Tried to avoid (S)
   by defining Δ_V with the computed mv; that moves the error into the basis term and does not remove it.
5. Lemma A5 first derived with (1 − 4u) on both sides; the upper side has one more rounding (hh·dial), so it is
   stated with (1 − 5u). `check_eval.py` tests the stronger form and passes; that is luck of the cases, not a proof of
   the stronger form.
6. Item 2. The margins: wrote the three f64 operations of each quotient; the loss is ū|B| for Rin and 2ū|B + δ| for
   Rout, for any sign of B. So Lemma 1.6.3 (ii) needs no sign condition, only δ_ℓ − δ°_ℓ ≥ 2ū(|B| + δ). Then δ° against
   (1): the grid term of δ° is 3·10⁻⁸ of a step *below* half a step per unit after the f32 cast of `err`. For a
   moment this looked like a counterexample to "δ° bounds (1)". It is not: a unit whose error reaches half a step has
   Sa_u ≥ σ/4, and the float term then has the room (Lemma B2). The thresholds: redid the count with every term kept;
   the first-order constants were already right (spare 14.7).
7. The clamp on the integer path with own tables: the float error of t − lo is relative to Sa_u, not to the unit's
   range, so "the step keeps every entry below 65,408" needs Sa_u ≲ 4000 ranges. True when fields straddle zero
   (prior output: "every deterministic field's values straddle zero: true"), not asserted. Recorded as H4b.
8. Item 3: h = ⌈N/2⌉ + 5 + n mod 16 against the coded N + 6 + n mod 16. The tie pattern (lanes starting at 1, then
   products of half an ulp) reaches 0.955 of the proved bound at n = 4096.
9. Item 4: Lemma D1. The worst-case χ is above e_inv's 10⁻¹² from n = 64; at n = 768 it is 1.8·10⁻⁹, inside the
   4·10⁻⁶ for moderate α and not inside `NuCut`'s 10⁻⁹. Looked for a violating row in the transcription (adversarial
   directions, conditions to 10⁶): none; the worst is 0.79·e_inv. Did not find a way to align n rounding errors.
10. Item 5: both counts hold; three of the comments' intermediate counts are one or two units short and the coded
    slacks cover the difference.

**Scripts written this session:** `fl32.py`, `check_weights.py`, `check_eval.py`, `check_tables.py`,
`check_full.py`, `check_basis.py`, `check_int2.py` (the prior `check_int.py` with the bounds as stated in CLAIMS).
Re-run unchanged: `check_mr.py`, `check_root.py` (same numbers as before). Outputs: `out_weights.txt`, `out_eval.txt`,
`out_tables.txt`, `out_full.txt`, `out_basis_py.txt`, `out_int2.txt`, `out_mr.txt`, `out_root.txt`. Seeds are fixed in
each script (first argument overrides).

**Dropped.** An end-to-end Python model of a cluster (basis, encoder, tables, levels) against Theorem A: too large
for the session; the lemmas were checked singly. A constructed index violating the real inequality of 1.2.3 with own
tables (Finding A2): the per-coordinate counterexample was found, the index was not built.

**Not edited:** anything outside this directory. Nothing committed.

## 24 November 2026, later: after the referee's report 1

Read `referee/referee-1.md` in full, its outputs, and `ref_full.py`'s header; the other referee scripts were read
through their outputs only. No conclusion was found wrong. Repairs applied, in CLAIMS.md, PROPOSED-TEXT.md and two
scripts:

- **R8** (largest). I had proved the full-vector bound for `dot_f16` only. The bulk decisions (`decide_full_from`,
  `decide_full_packed`, `topk_f16`) use `dot_f16_x4`: one accumulator per row, count h₄ = N + 4 + n mod 16 against
  the coded N + 6 + n mod 16. Read kernel.rs 108–128 and 172–193 and q.rs 2869–2952. Lemma C1 now covers both;
  `check_full.py` transcribes both builds of `dot_f16_x4` and reaches 0.9636 of the coded bound at n = 4096 (the
  referee's figure), 0 above. My "about twice what is needed" was true of the wrong kernel. The depth of
  `_mm512_reduce_add_ps` is now a named hypothesis (R), needed at every n.
- **R1.** H3 split: H3a (decoded maximum, asserted) for Lemma A2; H3b (sum of field maxima, not asserted) for A3 (c).
- **R2.** The two-part branch of `qv` (queries with f16 values of 2 or more before scaling): took the referee's
  sketch and wrote it into the dust as δqv; the proofs meet qv* only through that term. Not checked numerically.
- **R3, R4.** n ≤ 2048 and a multiple of 32 is asserted (setup.rs); A4 (a) states both `dot32` counts.
- **R5.** Seven fields a coordinate. My constant becomes 28.1 (two products and six sums); the referee's 24.6 counts
  one product. The code has two (`s * sig * val`), so 28.1 stays. Only the dust depends on it.
- **R6, R7, R9, R10** as asked: the shipped tables' 2.778; H4b as the straddle condition, with the `qsum` argument;
  χ → e_z, γ_k → g_k, index n + 2 throughout (`check_basis.py` re-run with n + 2: still 0 rows above); my 6ū for the
  difference's roundings was loose (2ū is right), so the comments at q.rs 279–281 and 928–929 are not short.
- H5 is now Lemma E4 (read mod.rs 2293 for x₂); H6 dropped (its 6.1u·e_inv moved into the dust); (S′) written as a
  formula; the clamp on `alr` mentioned as a way to secure (S).

Where I was wrong, plainly: the scope of C1 (a kernel not read), the status of n ≤ 4096, H3's "asserted", the field
count, and the remark on two code comments.
