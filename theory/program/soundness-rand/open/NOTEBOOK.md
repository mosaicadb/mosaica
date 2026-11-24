# The four open items of `soundness-rand`: notebook

Track `soundness-rand/open`. One working session, 24 November 2026. Code at HEAD `52736f1` (`crates/` identical to
`91f0520`). Written only in this directory; nothing under `crates/` or elsewhere in `theory/` was edited; no commit.

## 24 November 2026

**Reading.** `theory/README.md`; chapter 3, §3.1–3.3; `../CLAIMS.md` C0–C12, `../NOTEBOOK.md`, `flib.py`,
`t3_prefix.py`, `t5_scalars.py`, `t8_misc.py` and their outputs; chapter 1, §1.6 (Lemma 1.6.1, Proposition 1.6.8).
Code: mod.rs (`RAND_TABLES`, `rand_encode`, `rand_choose`, `rate_depth`, `DetTab::new`, the deterministic fields at
814–828, `Part::pack`, `encode_cluster` 1673–1878, `cluster_info`, `roundup_abs`), kern.rs (`build_lut`, `group_tab`,
`centre_tab`, `combine_lut`), q.rs (`rotate`, `rot2`, `setup_groups`, `row64`, `cluster_q2w`, `rand_half`, the
compares at 2039–2040, `knn2`, `select_knn`, `Refiner`), util.rs (`DetGauss`, `haar_rotation`), store.rs (the
escapes), fit.rs and `tree_tables.json`, derive.rs (`bits_of`).

**Item 1, probabilities.** The clamp: cos φ ≥ r_D·‖y_K‖/(√k′‖y‖), a Beta lower tail. `t8_misc.py` used r = 2⁻⁸; the
exact ratio of the smallest to the largest decoded magnitude is 1/255, which gives 10⁻⁷³·⁹⁸ = 1.035·10⁻⁷⁴ where r = 2⁻⁸ gives 10⁻⁷³·⁹⁶ = 1.10·10⁻⁷⁴ (corrected after the referee: I first had
the two the wrong way round): "below 10⁻⁷⁴" is off by a hair for depth 8 with either, and beside the point for the build, whose part-block rises have depth 1 (10⁻¹¹²).
Small tan: a union of 2^B caps. The six scales do not multiply the count (they pick a code, the set of decoded
vectors is the same). The cap bound gives 10⁻⁸⁶ at 96 positions and depth 8, better than the quoted 10⁻⁵⁴; the
quoted formula 10^(3 − 0.59n) is not what the union of caps gives at 4,096.

**Item 1, the repair.** First idea: tan² = (cn·yn² − dot²)/dot² with a rounding bound, as C12 suggests. It still
subtracts. Second: Lagrange's identity, m²/2 terms: no cancellation but the cost of a second rotation per rise.
Third, kept: the residual ‖κō − y‖. First version used κ rounded up, on the argument that the parabola
κ′ ↦ ‖κ′ō − y‖² increases past its minimum κ·cos²φ. Then worked out the exact value:
‖κ(1 + θ)ō − y‖² = ‖y‖²(tan²φ(1 + 2θ) + θ²/cos²φ), so the loss is 2|θ| relative **for either sign of θ**, and the
rounding up is not needed. What is needed is the fused operation: without it the product's rounding is relative to
κō_p, not to the difference (mutant `nofma`: 565 of 3,000 needs low near a code point).

The clamp has no finite repair. Tried κ̂ = 0 with a large finite tan, so that the block's deterministic error
‖y‖‖Δ‖ would sit under c·ȳt̄Δ̄/√d: it does not work, because the level adds the blocks in quadrature and
√(A² + B²) − A → 0 as the other blocks grow. So: tan = +∞. Checked what the query does with it (O5): hh is +∞ or
NaN, no compare holds. κ̂ = 0 keeps the estimate finite, so the bounds are −∞ and +∞, not NaN, unless Δ̄_j = 0.

**Found on the way.** (i) `rand_choose` returned nothing in the Python transcription for some boundary rows: the
objective is +∞ when a rise has dot = 0 and cn·yn² ≥ 1.8·10⁸, and `obj < best` never fires. (The NaN case I first
added does not exist in Rust; last section.) In Rust the row keeps the
previous row's code. A real defect, unreachable after a rotation; one line repairs it and the repair's classes then
catch every such row. (ii) ‖y‖ below 10⁻¹⁵⁴: yn = 0, the cosine clamps to 1, tan = 0. (iii) `select_knn`'s sort
panics on NaN. (iv) The zero block's `i64::MIN − 1`.

**From the coordinator, mid-session:** the referee of `../CLAIMS.md` (`../referee/referee-1.md`, `ref_scalars.py`)
found total shortfalls (computed tan 0), failures up to 6.2·10⁻⁵ at 96 positions, none at or above τ₀, proposes the
condition "every tan-table value ≥ τ₀(n_j)", and noted the i64 overflow by reading. Done: added a population of 96
positions at depths 4, 6, 8 (137 of 1,000 low on the escape path at HEAD, 335 with the tightest table, 82 with a
computed tan of 0, largest failing tan 6.8·10⁻⁵; 0 with the repair); recorded that O4 is proved for the need and so
for any table, zeros included; compared R3's assertion with the repair in `CLAIMS.md` O4 and `CODE-REPAIR.md`;
compiled the three lines of the grid search (`o1_i64.rs`): wrap in release, panic with overflow checks. Confirmed.

**Item 2.** Rewrote the count part by part. The earlier count charged the accumulation 6u·Σ|w|max|E| per unit. But
the part's value is bounded by the looked-up **table** values, at most T_u = max|Tq_u|, and 4u·mag_u contains
4u·T_u, of which the combine uses nothing. So the need is 6u·T_u against 4u·T_u + (8 − 4)u·s_u, and T_u ≤ s_u: it
closes with 2u·s_u spare and no lower bound on T_u. Checked what the sign property would have given: T_u ≥ s_u/4,
so 3.5u·mag_u ≥ 0.875u·s_u, which is less than the 2u·s_u the earlier count was short. The assertion would not have
closed it. The tree tables are data (`tree_cent.npy`), so the property is not the code's; the shipped JSON has it.
The simulation's main ratio is the grid's (0.86), blind to a 2u miscount; added the two inequalities of the proof
as direct exact checks.

**Item 3.** A decision at an overflow needs e infinite and hh finite. One large term cannot do it (the gap between
the largest f32 and the rounding threshold is 2¹⁰³; the others must supply it), so two terms above 2¹⁰⁰. Also the
mirror case ub = −∞, which leaves a row out. With the repair: a regular block has ab_j ≥ ‖y‖tan φ‖Δ‖, and var finite
forces ab_j < 2⁶⁴, so κ̂|A*| ≤ √2·max(‖y‖‖Δ‖, 2⁶⁴): the angle drops out and a magnitude condition (M) remains. First
attempt at a residual example failed (hh went infinite first); the one that "worked" had tan φ = 0 stored exactly.
[Wrong: the encoder cannot store 0. See the last section.]

**Item 4.** Orthogonality of the accumulated Q does not depend on how the reflector vectors were obtained: any
v ≠ 0 defines an exact reflector, so only the row updates need an error analysis. (4n + 6)ū per row and step, summed:
(2m² + 8m)√m·ū. That is 10⁵ times the measured defect, and still inside the unused share of e_w,j up to 430
positions. The term κ⟨EΔ, ō⟩ carries 1/cos φ through κ‖ō‖, which is why the cover is taken from the slot (per unit of
κ) and not from the random term's spare, which vanishes with tan φ. `t8_misc.py` (c) measured 2 to 3·10⁻¹⁵ with
numpy's dot; with the code's left-to-right sums it is 5 to 9·10⁻¹⁵.

**Runs.** `o1_prob.py`; `o1_tan.py 3000 11`; `o1_i64.rs`; `o2_prefix.py 600 5`; `o3_overflow.py 200000 1`;
`o4_rot.py 3`. Outputs beside them.

**Left undone.** The Rust of `CODE-REPAIR.md` was not compiled or run (the brief forbids changes under `crates/`).
The effect of rounding on the law (the factor E[2^Q] of §3.2) is not proved. The Gaussian generator was not
transcribed. `row64`'s lane order was not emulated (O8 (b) holds for any order). C2 (a) below ‖y‖ = 10⁻¹⁵⁰ was not
re-examined. The build-time assertion for blocks above 430 positions is a sketch. Hypothesis D and Proposition
1.6.8 (ii) remain as `../CLAIMS.md` has them.

## After the referee's report (same day)

`referee/referee-1.md` read in full, with `ref_overflow.py`, `out_stale_rs.txt` and `out_rust_checks.txt`.

**O7 (d) was wrong, and the error was mine.** `o3_overflow.py` stored fl32(tan·(1 + 10⁻⁷)) for the repair, which is 0
on a code point. The encoder I proposed cannot store 0: the need is at least 10⁻¹⁰⁰ and an escape is at least 2⁻⁴⁰.
I had written the escape's floor into O3 and O4 and then did not use it in the overflow script. The 1,295
"decisions at an overflow under the repair" of the first run all came from that. Re-run with what the encoder
stores (escapes only; a fitted table; a table with entries below 2⁻⁴⁰; and the old rule, kept and labelled): 0
decisions in 200,000 rows with escapes or a fitted table, 1,295 with the hostile table. The sentence "cannot be
removed by the encoder" is withdrawn. The referee's replacement (a floor t_min on the stored tan gives
‖y‖‖Δ‖/cos φ < 2⁶⁴(1 + 1/t_min)) checked: 1/cos φ ≤ 1 + tan φ, the arithmetic is right, adopted as (c′) under the
referee's name. Its variant of the diff (`.max(2^-40)` for `+ 1e-100`) is sound for O4 by a two-case argument like
R2's; listed as optional change C, tested on the need in Python (0 of 46,017), not compiled.

**R2.** The underflow paragraph claimed the constant pays for the loss in all cases; above tanf = 10⁻⁸⁴ it is
absorbed, and there the loss is relative and tiny. Both cases written. My mutant without the constant had found
nothing because no population had a row whose residual squares all underflow; the referee's input does (κ must be
exact: I first built it with coded values 0.75·10⁻³⁰, for which κ·ō − y is a rounding error of 10⁻⁴⁶, not 0, and
the mutant still passed; with ±2⁻¹⁰⁰ it fails 3,000 of 3,000).

**R3.** "NaN when ‖y‖² overflows" came from Python's `max`, which `t5_scalars.py`'s transcription uses; Rust's drops
the NaN. Wrote `o1_tan.py`'s own `rand_choose` with Rust's `max` and with the previous row's code and sums kept, so
the stale code is now simulated (4,499 of 6,000 rises low at HEAD in its population), not only counted.

**R4.** I had the two values of r the wrong way round (r = 2⁻⁸ is the larger bound, 1.10·10⁻⁷⁴).
**R5.** Lemma O8.1's range, and 438 / 636 / 3,318.
**R6.** `CODE-REPAIR.md` now says what the referee verified on the Rust, what changes beyond the four failures
(tables on data with zero or degenerate rises; a zero block's decisions), and what nobody has verified. The diff
itself is untouched, so that it stays the one that was compiled; one inaccurate comment in it is noted beside it.

`PROPOSED-TEXT.md` rewritten in two parts: what is true at HEAD (can enter) and what is true once the diff is
applied (cannot enter an *As built* block before); the fourth condition of §3.2 left as its sources give it, the
new material as an *As built* block; symbol entries added.

Re-runs: `o1_tan.py 3000 11` (19 populations, 101,606 rises), `o3_overflow.py 200000 1`. The other outputs are
unchanged. This version has not been read by the referee.
