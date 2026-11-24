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
exact ratio of the smallest to the largest decoded magnitude is 1/255, which moves 10⁻⁷⁴·⁰ to 10⁻⁷³·⁹⁸: "below 10⁻⁷⁴"
is off by a hair for depth 8, and beside the point for the build, whose part-block rises have depth 1 (10⁻¹¹²).
Small tan: a union of 2^B caps. The six scales do not multiply the count (they pick a code, the set of decoded
vectors is the same). The cap bound gives 10⁻⁸⁶ at 96 positions and depth 8, better than the quoted 10⁻⁵⁴; the
quoted formula 10^(3 − 0.59n) is not a bound at 4,096.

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
objective is +∞ when a rise has dot = 0 and cn·yn² ≥ 1.8·10⁸, and `obj < best` never fires. In Rust the row keeps the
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
attempt at a residual example failed (hh went infinite first); the one that works has tan φ = 0 exactly.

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
