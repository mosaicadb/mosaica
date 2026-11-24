# Soundness of the randomised levels as built: notebook

Track `soundness-rand`. One working day, 24 November 2026. Code at HEAD `91f0520`. Nothing outside this directory
was edited; nothing was committed.

## 24 November 2026

**Reading.** `theory/README.md`, chapter 0, chapter 3 in full, chapter 1 §1.2, §1.4, §1.6;
`research/design-studies/surge/integer-kernel.txt` §0–2 and `referee.txt` §6; `design/system.md` §2.2–3; then
`q.rs` (`group_q2r`, `rotate`, `rot2`, `CQ2`, `fill_rand`, `cluster_q2w`, `State`, `RandLv`, `rand_half`,
`run_cluster`, `Refiner`, `knn2`, `select_knn`), `kern.rs` (`build_lut`, `part_sums2`, `group_tab`, `centre_tab`,
`combine_lut`), `mod.rs` (`RAND_TABLES`, `rand_encode`, `rand_choose`, `Part::pack`, `rate_depth`, the plan of the
randomised levels, `set_calibration`, `eta_steps`, `encode_cluster`, `cluster_info`, the constants in `build2`),
`tail.rs` (`tail_s`, `level_constant`), `query.rs` (`next_up_if_below`).

**First finding: the brief's premise is the other way round.** The brief speaks of "the code at HEAD that decides the
randomised levels in integers" and of "the hand-over from f32 to integers at the first randomised level". At HEAD
the randomised levels are decided in f32. `rand_half` (q.rs:1395) is all `__m512` float arithmetic; the only integers
are the table sums `part_sums2` returns, converted to f32 at once (q.rs:1926). The hand-over at q.rs:1659–1674 runs
from the integer accumulators of the deterministic levels *to* an f32 sum. So Lemma R (the product bound of a
fixed-point multiplier) has no object, and the result to prove is "the f32 decision implies the real certificate".
Following the brief's own rule (where the build departs from the design, follow the build and list the departures),
that is what the track does. Departures listed in CLAIMS C0.

**What the real certificate is.** Worked the identity through the code's own vectors: the prefix leaves
e_c = z̃_c − η·sig_c·val_c in every coordinate (mod.rs:1751), the blocks are w_j = e/τ in position order, y_j = R_j w_j,
the query's block weights are (qv − α·mv)·τ, and Σ_c Δ_V,c e_c = Σ_j ⟨R_jΔ_j, y_j⟩. So what chapter 1's 1.2.3 bounds by
Cauchy–Schwarz is exactly what the blocks estimate, and chapter 1 enters only through its fixed term and e_fl
(Hypothesis D). κ = ‖y‖²/⟨ō, y⟩ in the encoder (mod.rs:1831) is Lemma 3.2.1's scale, and the code is a function of y_j
alone (six scales from y's own rms, mod.rs:414–419).

**Remark found on the way.** For the plain rule c*·sd the rounding up of stored scalars needs no Theorem 3.8.1: c* is
valid for the true scales whatever they are, and a larger half-width is a larger event's complement. The chapter
(§1.4, §3.1) cites 3.8.1 for it; 3.8.1 is what the certificate of c* needs. Put in C1's remarks and PROPOSED-TEXT.

**The f32 count (C9).** Wrote every operation of `rand_half` as a chain of roundings. The surprise: `1.0 + 1e-6` in
f32 is exactly 1 + 2⁻²⁰ = 1 + 16u, and the chain from the terms to lb is up to 13 roundings. So the final factor is
not generous: 3u is all the terms without their own margin have. First-order count closes everywhere; the slot's
term is exactly balanced before the margins inside e_tab and e_w are used. Needed C6 and C7 in the form "true error
≤ (1 − 11u)·e_tab" and "≤ 0.76·e_w" for that.

**ewj (item 2).** `ewj` = 4u·(l1(R x_j) + |α|·1.001·l1(fl32(R m_j))): per unit of κ, in terms of x_j and the centre
(not Δ_j), which is the right shape for a query near a centre. Worst-case need: 2u and 3u on the two sums with own
tables (two casts, the product α·m̃, the subtraction), 1u and 1u with combined tables. So it is covered with a factor
4/3 at worst. It is a randomised-level term, the analogue of chapter 1's e_fl, and belongs in chapter 3, not in
chapter 1's list. Editor's query 21 is right: line 1824's (1 + dmxj) is repair 1's factor. First worked out wrongly
where the factor is needed (I had the table error multiplied by the true κ and looked for the shortfall in
"κ_true × table error" exceeding "κ̂ × allowance"; the test found nothing). The right account: the code's κ-term is
dκ·κ̂·|Â| on the *computed* sum, the need is dκ·κ̂·|A*| on the true one, and they differ by up to dκ·κ̂·(e_tab + e_w).
The shortfall of the slot without the factor is therefore at most dκ·κ̂·min(e_tab + e_w, |A*|). The attack was
rewritten to choose codes that push the table error against the sign of A*, and then it bites (C8).

**Scripts.** `flib.py`: fused multiply–add in f32 by exact product in f64, TwoSum and round-to-odd; self-test against
exact rationals, 11,122 cases with constructed ties, 0 mismatches. A first version broke on 0-d arrays
(`np.ascontiguousarray` returns ndim ≥ 1); fixed. `t1_interval.py` emulates the tables (own and combined), the part
sums, the accumulators and the whole of `rand_half`, against exact rational ends.

- First run, 4.6·10⁶ ends, 0 violations, least slack 12.5u·hh. Mutants: removing the final factor or the 16u in h0
  breaks it; removing (1 + dκ) broke it 3 times in 460,800 on the first table construction.
- The half-step tables were weak: with 20,000-step entries the f32 rounding of the step moves the entry by 10⁻³ of a
  step. Rebuilt with small multiples (k + ½ ± 2·10⁻⁴, k < 60) and with one wide unit and the rest narrow, because the
  allowance's float term (48 + 2n_p)·u·Σ|w|max|E| is 17% of the grid term when units are even (it is
  (48 + 2n_p)·0.0039·mean/max of the grid term), and that unused room hid everything. With both, the stored sums reach
  0.985 of the allowance.
- `t2_ekw.py`: without the factor, 32 violations of 7,200 at c0 = 0, none at c0 = 0.3: the unused part of
  16u·|c0| (9u·0.3 = 1.6·10⁻⁷) is larger than the shortfall. So the old shortfall was real and tiny.
- `t3_prefix.py`, `t4_nd.py`, `t7_compare.py`: nothing found.
- `t5_scalars.py`: the assertion at mod.rs:1855 compares the decoded tan with the computed tanf. Two ways the decoded
  tan can be below the true one: the clamp of cos at 10⁻⁹ (every case of a constructed population), and the
  cancellation in 1 − cos² when tan is tiny (9 of 3,000 constructed cases, shortfall up to 0.47%, at tan near
  3·10⁻⁷). Neither is reachable for a uniform direction at any probability that matters (10⁻⁷⁴ and about 10⁻⁵⁴), so
  they are conditions to name, not failures of the index.
- `t6_law.py`: the law on the built encoder at d = 15, 31 (with a sub-bit rise) and 95, by scale chosen and by
  tercile of tan. Nothing: 594 frequencies, largest deviation 3.39 standard errors.

**Counts that did not close at first.** The f32 deterministic path with combined tables: `gt.err` has 8 units per
field term, the fused chain can use 4, and pv with five later accumulations needs 6. It closes only with Proposition
1.6.8's unused 3.5u·mag_u, and only if the unit's largest table value is at least its largest field term, which needs
every field to be able to take either sign. True of the fit's tables by reading, asserted nowhere: tagged
[sketch: gap named] (C5 (b)). The simulation found the error at most 0.86 of the allowance.

**Overflow.** f32 sums of finite terms can overflow to +∞ while hh stays finite, and then lb = +∞ takes the row in.
Needs κ̂|Â| above 10³⁷, hence cos φ below 10⁻²⁷, inside the clamp event. Recorded (C12, item 4).

**Left undone.** No run of the Rust binary (the brief asks for Python emulation). The f32 deterministic levels'
half-width before the randomised levels (chapter 1's `edet` and `fl` at those levels) is not this track's; only the
sum handed to the randomised levels is. The AVX2 `dot32` (eight lanes) was not emulated; the bound in C3 does not
depend on the lane count beyond n/64 + 2 ≤ 70. The certificate's own arithmetic (`certify.rs`) was not read.

**Housekeeping.** During the day another session committed checkpoints of `theory/program/` that include this
directory's files as they then stood (`c57e0ac`, `7fd1f08`). This track made no commit. `all.done` in the second
checkpoint was a marker of a background run and has been deleted from the working tree; `t1_interval.py`,
`t8_misc.py` and `t8_misc.out` changed after it (the `ewj0` mutant and item (d)).

## 24 November 2026, later: the referee's report

`referee/referee-1.md` read in full, with `ref_lib.py`, `ref_interval.py`, `ref_scalars.py` and their outputs. The
main theorem stands (the referee's exact-integer transcription: 0 violations in 2,048,000 ends, least slack 12.0u·hh;
my counts recounted and agreed step by step). Seven repairs asked; all made in `CLAIMS.md` and `PROPOSED-TEXT.md`.
No tag was changed; `CLAIMS.md` now opens with the referee's verdict per claim.

- **R1, the one of substance, and my error.** I wrote that the real interval's failure is one event per (row, level)
  whatever path computed it. Wrong: Ŝ_ℓ contains η·ŝ, and ŝ is built on the path's own deterministic weights, which
  differ between own tables (q.rs:788, one more rounded product and subtraction) and combined tables (mod.rs:1288). I
  had checked that the *randomised* weights differ by path and handled it through A^W against A*; I did not carry the
  same thought to the deterministic sum, where the ideal is defined on the rounded weights and so is path-dependent
  by construction. The referee's repair is the right object: F⁺ = {X_ℓ > c′·sd̄_ℓ} and F⁻, which involve no ŝ and no
  table. Adopted as Proposition C10″ / 3.X.10′, cited as the referee's, [proved, unrefereed]. C11 and 3.X.11 now count
  F⁺ and F⁻.
- **R2.** Upper end: 1u least spare, not 2u (I took one unit off the fixed term and forgot that η·(e_fl + edet) started
  from 2). Underflow through the square root is about 10⁻²¹, not 10⁻⁴³; still inside 2u·h_fix.
- **R3.** I reported the shortfall of tan from the nine cases my construction happened to produce (up to 0.47%, near
  3·10⁻⁷). The referee's construction shows it can be total (computed tan 0) and reaches a true tan of 6.2·10⁻⁵ at 96
  positions. Also my script tested the escape's value at every rise, not what the build stores when a table value
  exists; said so. The referee's condition (every tan-table value ≥ τ₀) replaces the cap sketch and is assertable.
- **R4.** "The upper clamp raises tanf" was wrong: a cosine of 1 gives tan 0. The inequality holds there anyway.
- **R5.** Degenerate blocks stated under C1 and in the section's setting.
- **R6.** C11 (b): ψ = 1, and q·x is the exact read's score.
- **R7.** C12: f64 rounding of e_c, w_j, x_j, m_j; the degenerate cases; "the fit ran".
- PROPOSED-TEXT: κ proviso restored in 3.X.2 (c) and 3.X.7 (with the built bound 0.415); the 10⁻⁵⁰ sentence split
  into a [computed] and a [sketch] figure; 3.X.4 and 3.X.5 split into 3.X.4/3.X.4′ and 3.X.5/3.X.5′, one tag each;
  T renamed h_det, D renamed D_fix, e_j and A*_j, Â_j declared against their namesakes.
- Not taken: C3's bound stays at n ≤ 3,900 (the referee allows 3,968).
