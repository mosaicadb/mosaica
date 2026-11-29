# Ledger of claims

Every claim of chapters 1 to 6 and 8, in chapter order. A numbered result keeps its number in the chapter (1.3.1 is
Proposition 1.3.1). A claim the chapter states without a number gets the chapter's number and a letter sequence
(1.a, 1.b, …) in the order it appears; letters added after the ledger was first built continue each chapter's sequence
after its last letter, so no earlier id changes, and a row sits at its place in the chapter whatever its letter.
Chapter 8 has rows only for claims that are not already a row of chapters 1 to 6, and names the row it would repeat
where it touches one. The status is the tag the chapter gives; where a row carries more than one tag, the first is the
claim's main tag and the others are named in the claim. A bracket that begins with a tag of `README.md` and goes on only
with its source, its scope (which form, at what size) or who did the work keeps that tag here; one whose words change
or combine the kind of evidence (a simulation called measured, a model evaluation called computed, "model with measured
costs") is copied whole and listed after the table. The source column names the original file and section as the
chapter cites them; paths are those of the chapter.

| Id | Claim | Status | Section | Source |
|---|---|---|---|---|
| 1.1.1 | q·x = q·m + α·m·r + Δ·r for every α, with Δ = q − αm | [proved, unrefereed] | 1.1 | `research/origins/FINDINGS.md` §4 item 2; `research/text-queries/REPORT.md` "Fixes"; `research/design-studies/surge/integer-kernel.txt` §0 |
| 1.a | Bounding Δ·r in place of q·e tightened bounds about threefold on BioCLIP-2 | [measured] | 1.1 | `research/origins/FINDINGS.md` §4 |
| 1.1.2 | The key â gives m·r = ‖m‖â − ‖m‖² and ‖r‖² = 1 − 2‖m‖â + ‖m‖² | [proved, unrefereed] | 1.1 | `research/per-item-code/REPORT.md` "The code as kept" item 3; `research/embedding-entropy/REPORT.md` §4; `research/design-studies/surge/level0/REPORT.txt` §1 |
| 1.b | Taking the item scale and residual norm from the key cut per-item bytes 1–8% | [measured] | 1.1 | `research/per-item-code/REPORT.md` (`run2.py`) |
| 1.1.3a | With α = q·m/‖m‖², Δ ⟂ m and ‖Δ‖ = √(1 − (q·m̂)²) ≤ 1 (= 3.6.2 (i)) | [proved, refereed] | 1.1 | `research/design-studies/surge/level0/REPORT.txt` §1 Theorem B(i); `research/design-studies/surge/referee.txt` §3; `program/kernel/referee-range.md` |
| 1.1.3b | For positive diagonal D with Dm ≠ 0, α* = ⟨Dq, Dm⟩/‖Dm‖² minimises ‖D(q − αm)‖ (the range referee's restatement) | [proved, unrefereed] | 1.1 | `research/text-queries/REPORT.md` "Fixes"; `research/combined-design/REPORT.md` item 3; `program/kernel/referee-range.md` |
| 1.c | α* at every deterministic level cut bytes 9/7/4/2% (item) and 7/6/4/2% (text) | [measured] | 1.1 | `research/combined-design/REPORT.md` (`core.py`) |
| 1.d | Sharing tables with α = 0 read 40–46% more bytes | [measured] | 1.1 | `research/native-prototype/REPORT2.md` via `integer-kernel.txt` §3 |
| 1.e | ‖Δ‖ over true neighbours 0.80–0.81 (GloVe), 0.93 (NYTimes) at k = 10 | [measured] | 1.1 | `research/design-studies/surge/level0/REPORT.txt` §1 |
| 1.2.1 | Weighted Cauchy–Schwarz: \|Δ·e\| ≤ ‖DΔ‖·‖D⁻¹e‖ | [proved, unrefereed] | 1.2 | `research/origins/FINDINGS.md` §4 item 5; `design/system.md` §2.1 |
| 1.2.2 | Quantised basis: u·r = (Vᵀu)·z̃ + u·ε, \|u·ε\| ≤ e_inv‖u‖‖r‖ | [proved, unrefereed] | 1.2 | `research/design-review/REPORT.md` §2 item 4; `design/system.md` §2.1 |
| 1.2.3 | The certificate as built, with DA + ξ_c in h_fix; its floating-point allowances proved under C1–C8 (1.bk), the gap being the conditions the code does not assert (C4, C5, C7, C8), the own-tables case 3.003 < v_max < 3.5 for e_fl alone (1.bl), and the second query branch, written after the referee and unchecked | [sketch: gap named] | 1.2 | `research/design-studies/surge/integer-kernel.txt` §0 (A0); `crates/liminal/src/v2/q.rs`; `program/soundness-det/CLAIMS.md` §A |
| 1.bk | Theorem A: under C1–C8 the f32 interval of every deterministic level contains q·x (the lower end always, the upper end at ψ_ℓ ≥ 1), with own or combined tables; C4, C5, C7 and C8 are not asserted by the code; the dust's encoder constant is 24.6, which the code supports (the track wrote 28.1; corrected in its claims) | [proved, unrefereed] | 1.2 | `program/soundness-det/CLAIMS.md` §A (Theorem A, Lemmas A1–A6); `program/soundness-det/referee/referee-1.md` §§1, 5 (R1, R2, R3, R5); `program/soundness-det/PROPOSED-TEXT.md` P1 |
| 1.bl | With own tables e_fl alone covers the weights' rounding only for decoded values up to 3.003 (6.006 with combined tables), while the code's comment cites 3.5 (a coordinate at 1.1413 times e_fl's share at 3.5 [model]); the shipped tables decode to at most 2.778; that the inequality holds with 2⁻²⁴·Σ_p Sa_p added to e_fl, and that Theorem A is unaffected, rest on 1.bk and are [proved, unrefereed] | [proved, refereed] | 1.2 | `program/soundness-det/CLAIMS.md` §A Finding A2; `program/soundness-det/referee/referee-1.md` R6 (`ref_ewdet.py`, `ref_tables_shipped.py`) |
| 1.bm | The stored r_max is at least ‖r‖ for every row, under C2, C5 and C7 | [proved, unrefereed] | 1.2 | `program/soundness-det/CLAIMS.md` Lemma E4; `program/soundness-det/referee/referee-1.md` "Smaller points" |
| 1.bn | Checks of Theorem A: 0 of 69,432 intervals miss q·x in the referee's end-to-end model; 0 violations of the weights', tables' and evaluation's bounds in 79,200, 1,204,736 and 240,000 cases | [model] | 1.2 | `program/soundness-det/referee/ref_theoremA.py`; `check_weights.py`, `check_tables.py`, `check_eval.py` |
| 1.l | Verify mode: 0 violations in 731M/605M/512M checks; 0 of 10.6M integer decisions not implied | [measured] | 1.2 | `research/dual-basis-prototype/REPORT.md` §2; `research/native-prototype/REPORT_BOUNDS.md` |
| 1.as | The f32 evaluation of m·r from the key is off by up to 2.7·10⁻⁷·‖m‖, covered by h_fix only while \|α\|·‖m‖ ≤ 23 | [model] | 1.2 | `program/kernel/referee-kernel.md` §3e |
| 1.m | Actual \|Δ·e\| 29× (text) and 21× (item) below the bound at 96 B | [measured] | 1.2 | `research/text-queries/REPORT.md` |
| 1.n | Zero-read interval spans ±6.1 sd (text), ±4.5 sd (item) | [measured] | 1.2 | `research/groupings/REPORT.md` §3.5 (`margin.py`) |
| 1.o | Typical errors 5–10% of the bound; worst pairs are near-duplicates | [measured] | 1.2 | `research/origins/FINDINGS.md` §5 |
| 1.2.4 | One stored norm fixes the weights: other weights give a bound at least ν‖WΔ‖ | [proved, unrefereed] | 1.2 | `research/design-studies/surge/ood/REPORT.txt` item 6 |
| 1.2.5 | Two stored norms: \|Δ·e\|² ≤ (a + kν²)·Σ Δ_i²/(1 + kW_i⁻²) | [sketch: gap named] | 1.2 | `ood/REPORT.txt` item 6; `research/per-item-code/REPORT.md` "The code as kept" item 4 |
| 1.p | Two-norm gain 2–10% (stand-ins, item profile), 0–2% (H25), 0.3% (box ∩ ellipsoid) | [measured] | 1.2 | `ood/twonorm.py`; `research/per-item-code/REPORT.md` |
| 1.q | Storing two norms worse overall once bytes are charged | [measured] | 1.2 | `research/design-review/REPORT.md` §2 item 1 (`e4_detprofile.py`) |
| 1.r | Offset orthogonal to the code; its gain "a few per cent" is [conjecture] | [sketch: gap named] | 1.2 | `research/origins/FINDINGS.md` §4 item 5; `ood/REPORT.txt` item 5 |
| 1.s | A stored exact scalar along a learnt g saves 10–25% of text bytes | [conjecture] | 1.2 | `ood/REPORT.txt` item 2 |
| 1.t | Box ∩ ball, sign and Hölder bounds no better than weighted Cauchy–Schwarz | [conjecture] | 1.2 | `research/origins/FINDINGS.md` §7 |
| 1.u | Deterministic width ≈ Σa_i, randomised ≈ c√(Σa_i²); gain ≈ √(coded coordinates)/c | [model] | 1.2 | `research/origins/FINDINGS.md` §5 |
| 1.3.1 | tr(MΣ_Q)·tr(M⁻¹Σ_R) ≥ (Σ√γ_i)², equality at the geometric mean Σ_Q⁻¹ # Σ_R; published as Bhatia–Jain–Lim 2019, Theorem 2, eq. (16) [cited] | [proved, unrefereed] | 1.3 | `research/groupings/REPORT.md` §2.4 Proposition 3; `program/floors/referee/referee-extensions.md` B1 |
| 1.3.2 | The zero-bit M-ball is within AM/GM of √γ_i of the best zero-bit certificate (uses 2.2.2 [proved, refereed], κ_k ≥ k [computed]) | [proved, unrefereed] | 1.3 | `research/groupings/REPORT.md` §2.4; `research/proofcheck/constants.py` |
| 1.v | Dual basis in exact coordinates cuts coordinates read (text and item) | [measured] | 1.3 | `research/groupings/REPORT.md` §3.3 |
| 1.w | Native dual basis cuts bytes; mixed fit 20–22% more on OOD; 0 wrong | [measured] | 1.3 | `research/dual-basis-prototype/REPORT.md` §§2–3; `research/native-prototype/results/combined/s1/bytes_dual_vs_dualmix.log` |
| 1.x | Dead-list entry overturned: dual pair narrows half-width 17–32%; why the per-group fit fails is [conjecture] | [measured] | 1.3 | `research/dual-basis-prototype/REPORT.md` §6 (`tools/clipcheck.py`) |
| 1.y | Zero-bit slack: plain ball barely beats PCA; block bound 0.250 → 0.213 / 0.190 | [measured] | 1.3 | `research/dual-basis-prototype/REPORT.md` §6; `research/groupings/REPORT.md` §3.3 (`tables/bases.txt`) |
| 1.z | Grouping in the M⁻¹ metric changes coordinates read by at most 0.7 per item | [measured] | 1.3 | `research/groupings/REPORT.md` §3.4 (`prep_m.py`) |
| 1.ac | Fixed-rate tree code costs 1.5–2.0% more bytes and decodes 10–17× faster (times [model]) | [measured] | 1.4 | `research/per-item-code/REPORT.md` "Bytes against time"; `research/design-review/REPORT.md` §1.1 |
| 1.ad | Encoder on real residuals: signs plus 1-bit stages; clip shares; tails; kurtosis 3.08 | [measured] | 1.4 | `research/dual-basis-prototype/REPORT.md` §6 (`VEXACT_CLIPSTATS`) |
| 1.ae | A rounding-direction bug broke the scale bound in 542 cases | [measured] | 1.4 | `research/per-item-code/REPORT.md` |
| 1.af | At 56 B mean half-width 0.080, 0.062 from uncoded blocks; random term whole from 96 B | [measured] | 1.4 | `research/native-prototype/REPORT_BOUNDS.md` Part 2 (`study/bounds_study.py`) |
| 1.ag | Halving optimal; tan²φ 0.133 at 2 bits; nesting costs 0.179 vs 0.137 | [computed] | 1.5 | `research/native-prototype/REPORT_BOUNDS.md`; `study/quant_study.py` |
| 1.ah | Deterministic levels at 1.17–1.37× the conjectured and 1.42–1.86× the proved floor; E8 7% is [conjecture] | [computed] | 1.5 | `research/per-item-code/REPORT.md` (`floor2.py`) |
| 1.ai | Referee's narrowed comparison: escape code 1.36–1.42×, scalar code 1.5–1.7× and 2.7–9×; corrected ratios | [computed] | 1.5 | `research/proofcheck/REFEREE.md` "Headline claim" |
| 1.aj | Negentropy J = 80 bits; usable savings 1.9–10.4% (image), under 1% (text); 1.3–1.6× from closing the gap is [conjecture] | [measured] | 1.5 | `research/embedding-entropy/REPORT.md` |
| 1.6.1 | The accumulators: \|σΘ + B_ℓ − ŝ_ℓ\| ≤ e_ℓ for any B_ℓ the per-unit bounds hold for; the proof never uses \|B_ℓ\| < σ, so a signed B_ℓ is allowed; that the built (f32-cast) B_ℓ and δ_ℓ meet its hypotheses is 1.at | [proved, refereed] | 1.6 | `research/design-studies/surge/integer-kernel.txt` §1.2; `program/kernel/referee-kernel.md` §2 |
| 1.at | (1) holds with the built B_ℓ and δ_ℓ, given C9 on the path with own tables: float part 11 units against 56 or more allowed (the kernel referee counted 9 against 48) | [proved, unrefereed] | 1.6 | `referee-kernel.md` §3d; `program/soundness-det/CLAIMS.md` Lemmas A3 (a), B1; `program/soundness-det/referee/referee-1.md` R7 |
| 1.bo | The slack: need_ℓ ≤ δ°_ℓ = δ_ℓ/(1 + 10⁻⁶)², and need_ℓ ≤ δ°_ℓ − 42·2⁻²⁴·Σ_p Sa_p on own tables; δ_ℓ − δ°_ℓ ≥ 2.0004ū(\|B_ℓ\| + δ_ℓ); the consequence that (1) holds with δ°_ℓ rests on 1.at and is [proved, unrefereed] | [proved, refereed] | 1.6 | `program/soundness-det/CLAIMS.md` Lemma B2; `program/soundness-det/referee/referee-1.md` |
| 1.au | Model of the tables: (1) reached at most 0.976·e_ℓ, no entry clamped; e_ℓ 0.51–0.63 steps a unit with own tables | [model] | 1.6 | `referee-kernel.md` (`k4_tables.py`) |
| 1.6.2 | The f64 thresholds round outward: T_in's argument ≥ K_in/σ and T_out's ≤ K_out/σ, for any tol and dial, every order of ū kept (the kernel referee's proof was first order) | [proved, refereed] | 1.6 | `referee-kernel.md` §3b; `program/soundness-det/CLAIMS.md` Lemma B4; `program/soundness-det/referee/referee-1.md` |
| 1.av | Attack on the thresholds: 0 violations in 1,700,000 cases against exact rationals | [model] | 1.6 | `referee-kernel.md` (`k2_thresholds.py`) |
| 1.6.3 | The f64 margins: σ·Rout ≥ B_ℓ + δ°_ℓ + ψ_ℓX and σ·Rin ≥ X + δ°_ℓ − B_ℓ for B_ℓ of either sign; (iii), X covers the true weighted error norm, is [proved, unrefereed] | [proved, refereed] | 1.6 | `referee-kernel.md` §3c; `program/soundness-det/CLAIMS.md` Lemmas B2, B3; `program/soundness-det/referee/referee-1.md` |
| 1.aw | Attack on the margins: 63 quotients short of an integer by ≤ 1.0·10⁻¹⁰ steps, all covered by `up`; Rin and Rout never short | [model] | 1.6 | `referee-kernel.md` (`k3_margins.py`) |
| 1.bq | Thresholds and margins against exact rationals: 0 of 400,000 thresholds on the wrong side (least spare 15.4 times the bound), 0 of 200,017 margins short, 66,684 with B_ℓ ≥ 0 | [model] | 1.6 | `program/soundness-det/check_int2.py` |
| 1.6.4 | As built: IN implies the certificate's lower end at ψ = 1 whatever the dial; OUT implies est + ψ_ℓ·hh < t, a certificate for ψ_ℓ ≥ 1 and a statistical exclusion below; its hypotheses are proved since 24 November 2026 (C9 on own tables); the design's form was [proved, refereed] | [proved, unrefereed] | 1.6 | `integer-kernel.txt` §1.3 (its Theorem D); `research/design-studies/surge/referee.txt` §6; `referee-kernel.md` §2, §6 |
| 1.bp | Integer decisions against the score: under C1–C9, IN implies q·x ≥ t − tol and OUT at ψ_ℓ ≥ 1 implies q·x < t, with own or combined tables | [proved, unrefereed] | 1.6 | `program/soundness-det/CLAIMS.md` Corollary B5; `program/soundness-det/referee/referee-1.md` R7 |
| 1.6.5 | 256d + g ≥ 0 iff d + ⌊g/256⌋ ≥ 0 | [proved, refereed] | 1.6 | `integer-kernel.txt` §1.4 |
| 1.6.6 | The design's saturating additions never saturate; the build takes the referee's second repair (see 1.6.7) | [refuted] | 1.6 | `integer-kernel.txt` range paragraph; `referee.txt` §6 |
| 1.6.7 | Saturation as built, at most 64 units: the saturating two-word compare equals the exact IN and OUT tests; the sentinel never decides; clamped thresholds only withhold | [proved, unrefereed] | 1.6 | `referee-kernel.md` §3a; comment at `crates/liminal/src/v2/kern.rs` lines 398–404 |
| 1.ax | The compare stays exact up to 127 units (the editor's reading of the ranges for U units) | [sketch: gap named] | 1.6 | `referee-kernel.md` §3a verdict |
| 1.ay | Attack on the compare: 0 mismatches at 64 and 127 units; at 128 units the OUT compare is wrong, at 160 both | [model] | 1.6 | `referee-kernel.md` (`k1_compare.py`) |
| 1.6.8 | Centre tables as built: linear in the weights; the f32 combine's per-part bound makes (1) hold; the design's δ_ℓ ≤ 3Uσ does not hold for the built combine | [proved, unrefereed] | 1.6 | `integer-kernel.txt` §3; `referee-kernel.md` §3d |
| 1.az | Combined tables' e_ℓ a unit: median 0.6–0.84 steps, at most 1.8, in ordinary regimes; median 344–367, up to 1,750, when w_q ≈ α·w_m | [model] | 1.6 | `referee-kernel.md` (`k4_tables.py`) |
| 1.ba | Of 72,711 integer decisions placed near the boundary, none not implied by the real certificate | [model] | 1.6 | `referee-kernel.md` §§2–6 |
| 1.ak | Full-vector step: \|s − q·x\| ≤ ((1 + 2⁻²⁴)^h′ − 1)·Σ\|q_i x_i\| with h′ = h₁ (`dot_f16`) or h₄ (`dot_f16_x4`), and the coded `full_err_qn` decides correctly for n ≤ 4096 and ‖q‖√x₂ ≤ 4,000; on AVX-512 under (R), the reduction's depth at most 4, unchecked; `dot_f16` on AVX2 is [proved, refereed]; the sum-of-products bound by induction on the summation tree | [proved, unrefereed] | 1.6 | `design/system.md` §§1, 2.2; `full_err_qn` in `crates/liminal/src/v2/q.rs`; `program/soundness-det/CLAIMS.md` Lemma C1; `program/soundness-det/referee/referee-1.md` R8 |
| 1.br | Full-vector checks: 19,280 cases of both kernels and both builds, 0 above the coded or proved bound; `dot_f16_x4` at 0.9636 of the coded bound at n = 4096, `dot_f16` at 0.4799 | [model] | 1.6 | `program/soundness-det/check_full.py`; `program/soundness-det/referee/ref_full.py` |
| 1.al | End to end: 0 wrong at 50k; byte-identical to the f16 scan at 1M | [measured] | 1.6 | `research/native-prototype/REPORT_BOUNDS.md` (`check.sh`); `design/system.md` §3 |
| 1.7.1 | Cluster cut for any anchor p̂ and number β with ρ_⊥ ≥ ‖q − βp̂‖: β̲_c − ρ_⊥√x₂ ≤ q·x ≤ β̄_c + ρ_⊥√x₂ (the range referee's restatement) | [proved, unrefereed] | 1.7 | `design/system.md` §2.2; `research/origins/DESIGN.md` §3; `research/reading-less/REPORT.md` §2 C2; `program/kernel/referee-range.md` |
| 1.7.2 | Two bounds from the key: the annulus \|q·x − (q·m̂)â\| ≤ ‖q_m‖√(R² − â²), and table plus remainder | [proved, unrefereed] | 1.7 | `research/reading-less/REPORT.md` §2 C1; `program/kernel/referee-range.md` |
| 1.7.3 | Each bound is concave (upper) or convex (lower) in â, so {U ≥ t} and {L < t} are intervals; trigonometric forms | [proved, unrefereed] | 1.7 | `program/kernel/referee-range.md` |
| 1.7.4 | For the stored key widened by δ_â: out rows score below t, in rows at least t, the undecided rows one contiguous range inside the not-out range, the ends not fixed; (d), exact keys, is the earlier lemma (= 4.4.1 in its annulus case) | [proved, unrefereed] | 1.7 | `research/reading-less/REPORT.md` §2 C1; `research/combined-design/REPORT.md` item 2; `research/origins/DESIGN.md` §3; `program/kernel/referee-range.md` |
| 1.ao | Float64 model of the cut and range: closed forms match the bound; undecided set contiguous at true keys; all 1,729 wrong decisions are rows with \|x·m̂\| > 1 + DA; out and in rows occur at either end | [model] | 1.7 | `referee-range.md` F2, F7 (`closed_form_check.py`, `range_attack.py`) |
| 1.ap | For the annulus bound alone, which end is out or in follows the angles ϑ and ϑ_t; the report gives the rule without proof | [sketch: gap named] | 1.7 | `referee-range.md` "Verdicts" |
| 1.7.5 | Bounds from the stored basis and ν_x ≥ ‖z̃_x‖, for any α or the best of several, are monotone in ν_x, so a ν-sorted cluster decides a prefix and at most one prefix is non-empty | [proved, unrefereed] | 1.7 | `research/groupings/REPORT.md` §3.3; `research/origins/DESIGN.md` §9 item 2; `NuCut` in `crates/liminal/src/v2/q.rs`; `program/kernel/referee-range.md` |
| 1.aq | Model of `NuCut`: 748 wrong decisions in 244,800 checks, all rows with \|x·m̂\| > 1 + DA | [model] | 1.7 | `referee-range.md` (`nucut_attack.py`) |
| 1.ar | The rounding of z̃ that e_inv leaves out is up to about 5·10⁻¹⁰ relative at n = 768 | [model] | 1.7 | `referee-range.md` F8 |
| 1.7.6 | The table's gain over the annulus at the cluster's largest score is β·D_c − L_c (deficit along the anchor less a splitting loss at most sin θ·w_c), so it is positive when tan θ < D_c/w_c | [proved, unrefereed] | 1.7 | `research/anchors-from-centres/PLAN.md` |
| 1.f | Candidates at a 1% answer: 22% (in-distribution), 95% (OOD) | [measured] | 1.7 | `design/system.md` §2.2 |
| 1.g | Items touched after cut and range, by answer size, same in every basis | [measured] | 1.7 | `research/dual-basis-prototype/REPORT.md` §3 |
| 1.h | Undecided rows under range alone, with table, and with an oracle | [measured] | 1.7 | `research/groupings/REPORT.md` §3.1 (`measure.py`) |
| 1.i | Rows touched depend on the anchor-to-cluster ratio | [measured] | 1.7 | `research/design-review/REPORT.md` §1.3 (`e1_anchors.py`) |
| 1.j | 16–64 anchors is the regime comparable to 10⁹ rows (at 9.65M, 16–64 anchors give under half of what every centre gives: 1.by) | [conjecture] | 1.7 | `research/design-review/REPORT.md` §1.3 |
| 1.k | Sorting by the norm of 1.7.5 leaves 61–97% (text), 13–84% (item) | [measured] | 1.7 | `research/groupings/REPORT.md` §3.3 |
| 1.bx | The table as built is 16·A·K bytes (f32 lo, hi; f64 p̂·m̂), A = min(K, 1,024) by default; 8-bit lo and hi keep 95–97% of its counted value | [measured] | 1.7 | `crates/liminal/src/fit.rs` (`anchors_of`), `crates/liminal/src/v2/mod.rs` (`Index2::apm`); `research/anchors-from-centres/REPORT.md` |
| 1.by | First-pass value of the table at k = 10 (in distribution): ~15% at 1M with every centre, rising in log A with no plateau to A = K; 10% → 28% from 0.48M to 9.65M with A = K, levelling at A ≤ 256; 0 for OOD queries at any A; angle to anchor and median D/w flat in N; 0 violations | [measured] | 1.7 | `research/anchors-from-centres/REPORT.md` |
| 1.bz | The rows the table decides are cheap for the per-row ladder: at 9.65M every centre saves 2.5% of ladder coordinates (k = 10) while deciding 26% of first-pass rows; 1,024 anchors 1.4%; flat from 4.82M; two fits agree | [measured] | 1.7 | `research/anchors-from-centres/REPORT.md` (phase 2b, `ladder.py`) |
| 1.ca | Timed at 1.93M (shared machine, noise ±10%): no table makes in-distribution exact k-NN 18–19% slower in two runs, OOD unaffected; 1,024 k-means anchors cost 20–35% on ~0.3 ms approximate queries through the anchor search | [measured] | 1.7 | `research/anchors-from-centres/REPORT.md` (phase 3 small, `timed.py`) |
| 1.cb | The table's timed value is its range bound (Lemma 1.7.2 (ii)): with it off, in-distribution exact k-NN takes 1.19 of the time; with the whole-cluster cut (1.7.1) off, 1.01; under the r = 32 sketch the cut rules out 0.02% of survivors at 9.65M | [measured] | 1.7 | `research/anchors-from-centres/REPORT.md` (`timed_parts.py`, `sketch_count.py`) |
| 1.cc | Default anchors past 1,024 clusters made snapped centres, searched among the visited clusters: against every centre at 1.93M, 0.97–1.09 on approximate queries (k-means anchors 1.04–1.19), exact and threshold unchanged, within the A/A spread | [measured] | 1.7 | `research/anchors-from-centres/REPORT.md` (`timed.py --arms`, `results/phase3-small/timed-anchors.json`) |
| 1.8.1 | Tightest interval from two angles to a representative is [cos(φ_q + φ_x), cos(φ_q − φ_x)], n ≥ 3 (= 2.5.1) | [proved, unrefereed] | 1.8 | `research/groupings/REPORT.md` §2.1 |
| 1.8.2 | A K-way grouping is worth at most log₂K bits per item (= 2.5.2) | [proved, unrefereed] | 1.8 | `research/groupings/REPORT.md` §2.2 Proposition 1 |
| 1.aa | B_s summary bits over N_g independent items worth B_s/N_g each (cites 2.2.3) | [proved, refereed] | 1.8 | `research/proofcheck/CONSOLIDATED_PROOFS.md` Corollary 2; `research/proofcheck/REFEREE.md` |
| 1.8.3 | Query-chosen summaries gain at most ν√(2λ_max(Σ_Q) ln A) (= 2.5.3) | [proved, unrefereed] | 1.8 | `research/groupings/REPORT.md` §2.3 Proposition 2 |
| 1.8.4 | Cluster extremes ask more precision than per-member decisions | [model] | 1.8 | `research/groupings/REPORT.md` §2.5 |
| 1.ab | Group summaries leave 89–100% (text) undecided; finer groups do not pay; score sd and slack figures | [measured] | 1.8 | `research/groupings/REPORT.md` §§3.1–3.2 |
| 1.bb | Defect 1, the key clamp: rows with x·m̂ > 1 + DA break the range, `NuCut` and the certificate (1,729 wrong in 872,256 checks; a constructed row decided out at score t); widening by √x₂ − 1 gave 0 wrong | [model] | 1.9 | `referee-range.md` F1, F2, F6, F7; `referee-kernel.md` §3e (b), K3 (`range_attack.py`, `range_corner.py`, `nucut_attack.py`, `k6_key.py`) |
| 1.bs | The key's bound: \|ã − x·m̂\| ≤ max(0.5/32767 + ū, ξ_c) + δ_a, δ_a ≤ (1.5n + 3)ū‖x‖; a key is rounded or clamped, never both | [proved, refereed] | 1.9 | `program/soundness-det/CLAIMS.md` Lemma E2; `program/soundness-det/referee/referee-1.md` |
| 1.bc | Defect 2, the square root of a cancelling difference: ρ_⊥ and s1 fall below their exact values, and a matching row is skipped with its cluster | [model] | 1.9 | `referee-range.md` F3 (`range_corner.py` part B, `range_corner_c.py`) |
| 1.bt | Defect 2's repair: ρ_⊥, s1 and rp as coded are at least their exact values, with counts 4n + 9.1 and 4n + 11.1 inside the coded 4n + 16; the sharper counts (2.01ū, 4n + 6.1, 4n + 8.1) and the verdict that the comments for ρ_⊥ and s1 are right and the one at q.rs 936–937 one rounding short are [proved, unrefereed] | [proved, refereed] | 1.9 | `program/soundness-det/CLAIMS.md` Lemma E3; `program/soundness-det/referee/referee-1.md` R10 |
| 1.bd | Defect 3, no unit-count guard on the default path: a schedule of 128 or more units makes the OUT compare wrong | [model] | 1.9 | `referee-kernel.md` §3a, K1 (`k1_compare.py`) |
| 1.be | Defect 4, a NaN threshold sends T_in to TMIN and takes items IN (from reading the code; nothing run) | [model] | 1.9 | `referee-kernel.md` §3b, K2 |
| 1.bf | Defect 5, the m·r allowance is short for \|α\|·‖m‖ > 23 | [model] | 1.9 | `referee-kernel.md` §3e (a), K4 (`k6_key.py`) |
| 1.bu | Defect 5's repair: the f32 evaluation of m·r is within 4·2⁻²⁴(1 + ‖m‖)‖m‖(1 + 2·10⁻⁶) of ‖m‖ã − ‖m‖², at most 4.983·10⁻⁷‖m‖ for ‖m‖ ≤ 1.09 | [proved, refereed] | 1.9 | `program/soundness-det/CLAIMS.md` Lemma E1; `program/soundness-det/referee/referee-1.md` |
| 1.bg | Defect 6, the table cache keyed by level only; unreachable today (from reading the code) | [model] | 1.9 | `referee-kernel.md` §4 |
| 1.bh | Defect 7, e_inv does not bound the rounding of z̃; the size is absorbed by other margins unwritten | [model] | 1.9 | `referee-range.md` F8 |
| 1.bv | Defect 7 analysed: ‖ε‖ ≤ (e_inv − 10⁻¹² + e_z)‖r‖ with e_z = 2g_{n+2}·‖\|V\|\|X\|‖_F; that h_fix's 4·10⁻⁶ covers the excess under C8 is [proved, unrefereed] (it rests on Theorem A, 1.bk); `NuCut`'s 10⁻⁹ is not proved to cover it | [proved, refereed] | 1.9 | `program/soundness-det/CLAIMS.md` Lemma D1; `program/soundness-det/referee/referee-1.md` R9 |
| 1.bw | e_z ≈ 1.8·10⁻⁹ at n = 768 and condition 227; no row above e_inv (largest 0.79·e_inv in 2,000 rows); m·r within 0.918 of its bound over 1,179,957,675 cases; 0 of 12,750 root cases short | [model] | 1.9 | `program/soundness-det/check_basis.py`, `check_mr.py`, `check_root.py`; `referee/ref_chi.py` |
| 1.bi | Defect 8, groups with fewer rows than n: a 617-row group needs 200 B at w* = 0.06 against a mean of 36 B; costs bytes, not soundness | [measured] | 1.9 | `program/partition/experiment/RESULTS.md` items 1, 2 (`diag_groups.py`) |
| 1.bj | No row lies beyond 1 + DA on eight built indexes; largest \|x·m̂\| 0.996, largest norm 1 + 4.0·10⁻⁴; the key-clamp repair is preventive | [measured] | 1.9 | `program/LOG-2026-11-21.md`, visit-order session |
| 1.am | Prior work read in full: VA-file, IQ-tree, BOND, LEMP, ANSMET, PDX, Panorama, Extended RaBitQ, QUIP, LeanVec, RoarGraph, ScaNN's anisotropic loss, iDistance, M-tree, list of clusters, Schubert, GNAT, LAESA, Tribase | [cited] | 1.10 | `theory/related-work.md` |
| 1.an | Prior work from abstracts or summaries: VA+-file, FEXIPRO, L2AP, ScaNN, SOAR, SPANN, SPFresh, Fukunaga–Narendra, TRIM, CLIP | [cited, unchecked] | 1.10 | `theory/related-work.md` |
| 2.1.2 | The floor Σ√min(γ_i, θ) with B counting code bits only | [refuted] | 2.1 | `research/origins/FINDINGS.md` §5; `research/code-tightening/REPORT.md` §2; `research/origins/PROOFS.md` Agent 1 |
| 2.1.1 | With exact real scalars no positive floor holds; with ‖e‖ and m·e the cell has measure zero | [proved, refereed] | 2.1 | `research/origins/PROOFS.md` Agent 1; `research/proofcheck/REFEREE.md` verdicts |
| 2.1.1R | For non-Gaussian r the proved bound falls by exp(−J/k) | [proved, refereed] | 2.1 | `research/origins/PROOFS.md`; `REFEREE.md`; `CONSOLIDATED_PROOFS.md` §1 remarks |
| 2.2.1 | Volume floor: E h ≥ E‖g_k‖·ω_k^(−1/k)·exp((H_S − H(c))/k) | [proved, refereed] | 2.2 | `CONSOLIDATED_PROOFS.md` §1 (Theorem 1); `REFEREE.md` |
| 2.2.2 | Gaussian residuals: E h ≥ κ_k(γ₁⋯γ_k)^(1/2k)·2^(−B/k) | [proved, refereed] | 2.2 | `CONSOLIDATED_PROOFS.md` §1 (Corollary 1) |
| 2.a | κ_k ≥ k for k ≤ 200,000 | [computed] | 2.2 | `research/proofcheck/constants.py`; `research/code-tightening/theory.py` |
| 2.b | 1-D high-rate quantiser attains the bound (1.0001); no tested code fell below it | [computed] | 2.2 | `research/proofcheck/toyfloor.py`; `research/proofcheck/misc.py` (a) |
| 2.c | Worst achieved/floor 1.13 on 3,000 non-commuting pairs | [computed] | 2.2 | `REFEREE.md` "Fixes to the floor" |
| 2.2.3 | Shared information: B replaced by B + B_s/N_g for independent items | [proved, refereed] | 2.2 | `CONSOLIDATED_PROOFS.md` §1 (Corollary 2); `REFEREE.md` |
| 2.3.1 | H(μ) ≤ ln(√(2πe)·C(μ)) for a law on ℝ: Bolley–Gentil–Guillin 2018, Theorem 2.1 at n = 1; proof kept, text read by the librarian only | [cited] | 2.3 | `program/floors/CLAIMS.md` N.1; `program/library/floors-novelty.md` §1; `referee-core.md` stage 1; `stage0-floor-check/RESULTS.md` §1 (a consequence) |
| 2.3.2 | H(ν) ≤ Σᵢ ln(√(2πe)·Cᵢ(ν)) along the triangular coupling; that it implies the published n-dimensional form is [proved, unrefereed] | [proved, refereed] | 2.3 | `program/floors/CLAIMS.md` N.2; `referee-core.md` stage 1; `stage0-floor-check/RESULTS.md` §2 (the per-cell bound, which rests on it) |
| 2.3.3 | The water-filling programme: W(H) = Σ√min(γ_i, θ) | [proved, refereed] | 2.3 | `program/floors/CLAIMS.md` N.3; `referee-core.md` stages 1, 3 |
| 2.3.4 | Convexity and bounds for Ψ, W and V_S (items 1–5); item 6, the sum bound, and the condition γ₁ > γ₂ in item 4 are [proved, unrefereed] | [proved, refereed] | 2.3 | `program/floors/CLAIMS.md` N.4; `referee-core.md` stages 2, 3 |
| 2.3.5 | κ_k ≥ k for every k ≥ 1 | [proved, refereed] | 2.3 | `program/floors/CLAIMS.md` N.5; `referee-core.md` stage 2 |
| 2.ad | κ_k − k ≥ 0.6487, least value √e − 1 at k = 1, over every k ≤ 5,000 and a logarithmic grid to 10⁷ only; no proof covers every k | [computed] | 2.3 | `referee-core.md` stage 3; `referee/core_f2_misc.log` (Editor's query 18) |
| 2.3.6 | Full floor: E h ≥ W(I(z; c)) ≥ Σ√min(γ_i, θ) for Gaussian r and Δ, any n, non-commuting covariances (= 2.9.1); the case I = ∞ is [proved, unrefereed] | [proved, refereed] | 2.3 | `program/floors/CLAIMS.md` N.6; `referee-core.md` stage 1; `RESULTS.md` |
| 2.3.7 | E h ≥ V_S(I(z; c)) for every head set S; k ≥ 1, empty T and I = ∞ are [proved, unrefereed] | [proved, refereed] | 2.3 | `program/floors/CLAIMS.md` N.7; `referee-core.md` stage 3; `RESULTS.md` |
| 2.3.8 | With the water-filling head, E h ≥ κ_k√θ + Σ_{i>k}√γ_i; ties and k = n₊ in the proof are [proved, unrefereed] | [proved, refereed] | 2.3 | `program/floors/CLAIMS.md` N.7; `referee-core.md` stage 3; `RESULTS.md` §3 (head sets near the water level) |
| 2.x | Tightness of 2.3.6: computed codes within 1.00055 and 1.0026 of W; Ingber–Courtade–Weissman's scheme tight in probability only [cited] | [computed] | 2.3 | `program/floors/CLAIMS.md` N.6; `referee/core_f2_misc.log`; `RESULTS.md`; `referee-extensions.md` P1 |
| 2.y | The water-filling head is not always the best (3.649 against 4.091 for γ = (4, 1, 1)); best head gains 1–2% over W on the measured spectra | [computed] | 2.3 | `program/floors/CLAIMS.md` N.7; `floors_eval.py`; `check_after_referees.log` line 2 |
| 2.z | A seed shared by encoder and certificate: the floors hold at I(z; c \| ω) | [proved, unrefereed] | 2.3 | `program/floors/CLAIMS.md` N.7 |
| 2.aa | Corollary 2.2.2 and Theorems 2.4.1 and 2.4.2 follow from 2.3.6–2.3.7; Theorem 2.2.1 does not | [proved, unrefereed] | 2.3, 2.4 | `program/floors/CLAIMS.md` N.7; `referee-core.md` "Summary for the PI"; `check_after_referees.log` line 1 |
| 2.ab | The formula was stated before (Wu–Wang–Flierl, no converse; isotropic converses by Ingber–Courtade–Weissman and Steiner–Dempfle–Ingber–Weissman); 2.3.6 is the first finite-n, non-commuting, mean-width converse as far as the search goes | [cited] | 2.3, 2.10 | `program/library/floors-novelty.md` §3; `referee-extensions.md` P1–P2 |
| 2.ac | Numerical checks by the author, the core referee and the falsifier: no code below the floors | [computed] | 2.3 | `check_schemes.py`; `check_chain1d.py`; `referee/core_*.py`; `RESULTS.md` |
| 2.4.1 | Concentration floor: E h ≥ Σ_T√γ_i − (√(2H(c)) + 1/√2)√(Σ_Tγ_i) | [proved, refereed] | 2.4 | `CONSOLIDATED_PROOFS.md` §2 (Theorem 2); `REFEREE.md` |
| 2.d | Per-cell inequality checked on balls in 5, 50, 500 dimensions | [computed] | 2.4 | `research/proofcheck/toyfloor.py` (4) |
| 2.4.2 | Combined floor (head with 1/√e and B + 1, plus concentration tail) | [proved, refereed] | 2.4 | `CONSOLIDATED_PROOFS.md` §3 (Theorem 3); `research/origins/PROOFS.md` |
| 2.e | Best proved / conjectured: 0.70 at 0 B to 1.00 at 384 B (group 12) | [computed] | 2.4 | `research/code-tightening/theory.py`, `theory.log` |
| 2.f | Power-law spectra: best proved bound 1.001–1.027 of the conjectured | [computed] | 2.4 | `research/code-tightening/theory.log` |
| 2.5.1 | One representative: interval [cos(φ_q + φ_x), cos(φ_q − φ_x)] (= 1.8.1) | [proved, unrefereed] | 2.5 | `research/groupings/REPORT.md` §2.1 |
| 2.g | The member factor falls as K^(−0.053) | [measured] | 2.5 | `research/groupings/REPORT.md` §3.2 |
| 2.5.2 | A grouping is worth at most log₂K bits per item (= 1.8.2) | [proved, unrefereed] | 2.5 | `research/groupings/REPORT.md` §2.2 |
| 2.h | 16× groups saves 4.5 of 45 coordinates and costs 11.4 in centres; summaries leave 89–100% | [measured] | 2.5 | `research/groupings/REPORT.md` §1, tables 3.1–3.2 |
| 2.5.3 | Query-chosen summaries (= 1.8.3) | [proved, unrefereed] | 2.5 | `research/groupings/REPORT.md` §2.3 |
| 2.i | Correction ≈ slack·√(2 ln A/D) for offsets over D directions | [model] | 2.5 | `research/groupings/REPORT.md` §2.3 |
| 2.j | λ_max(Σ_Q) is 18% of the trace for text | [measured] | 2.5 | `research/groupings/scripts/offsets.py` |
| 2.k | 64 anchors of 2,000 lower undecided clusters only 25.8% → 22.1% | [measured] | 2.5 | `research/reading-less/pair.py` |
| 2.5.4 | Summaries deciding cluster maxima need 1 − h₂(δ) bits per such item (= 4.2.2) | [proved, unrefereed] | 2.5 | `research/reading-less/REPORT.md` §2 |
| 2.l | 91% of items have e_i > 0.05, 66% > 0.1 | [measured] | 2.5 | `research/reading-less/REPORT.md` §2 |
| 2.6.1 | A fixed-stream reader must read ℓ* levels; the in-order reader reads exactly ℓ* | [proved, refereed] | 2.6 | `CONSOLIDATED_PROOFS.md` §4 (Theorem 4); `REFEREE.md` "Theorem D" |
| 2.6.2 | Byte-granular readers: level reader within max C_ℓ/(C_{ℓ−1} + 1) | [proved, refereed] | 2.6 | `CONSOLIDATED_PROOFS.md` §4; `REFEREE.md` |
| 2.m | Exact box ∩ ellipsoid 3/7/14% narrower than weighted Cauchy–Schwarz | [measured] | 2.6 | `research/guarantees-per-bit/exp_c.py` E3 |
| 2.n | The same range lowers bytes read by about 0.3% | [measured] | 2.6 | `research/per-item-code/REPORT.md` |
| 2.7.1 | Entropy bound: E[bits read] ≥ H(S \| q) − h₂(ε) − εN (= 4.1.1) | [proved, unrefereed] | 2.7 | `research/reading-less/REPORT.md` §1 |
| 2.o | Bound is 0.00028–0.0046% of the dataset on the 200k subsets | [computed] | 2.7 | `research/reading-less/stats.py`, `stats.log`, `stats1024.log` |
| 2.p | Baseline code reads 0.564–5.336% at n = 768 | [measured] | 2.7 | `research/reading-less/base.py` |
| 2.q | An unbounded index over finitely many queries attains the bound (4.c tags it [model]) | [sketch: gap named] | 2.7 | `research/reading-less/REPORT.md` §1 |
| 2.r | Synthetic Gaussian residuals: certificate 1.36–7.4× the best proved bound | [measured] | 2.8 | `research/code-tightening/theory.py`, `theory.log` |
| 2.s | Agent 3a's model ratios, corrected to count scalars: 1.49–2.11 | [model] | 2.8 | `research/guarantees-per-bit/exp_c.py` E4; `REFEREE.md` "Most important error" |
| 2.t | Code track on real residuals: before → after against both floors; E8 7% is [conjecture] | [computed] | 2.8 | `research/per-item-code/floor2.py`; `quant/logs/floor_*.log` |
| 2.u | Per-item floors on bytes read; baseline 3.9–10× above | [model] | 2.8 | `research/reading-less/stats.py`; `research/reading-less/REPORT.md` |
| 2.9.1 | Full floor E h ≥ Σ√min(γ_i, θ); settled by 2.3.6 (= 2.3.6) | [proved, refereed] | 2.9 | `CONSOLIDATED_PROOFS.md` §6; `program/floors/CLAIMS.md` N.6 |
| 2.9.2 | Gaussian residuals are the worst case for the true optimum | [conjecture] | 2.9 | `CONSOLIDATED_PROOFS.md` §6 |
| 2.9.3 | Theorem 2.2.1 holds for non-Gaussian offsets with covariance Σ_Q | [conjecture] | 2.9 | `CONSOLIDATED_PROOFS.md` §6 |
| 2.9.4 | √k unavoidable for a class unknown at build | [conjecture] | 2.9 | `CONSOLIDATED_PROOFS.md` §6 |
| 2.9.4′ | For a uniformly random W, E‖P_W(x − x̂)‖² = (k/n)‖x − x̂‖² | [proved, refereed] | 2.9 | `REFEREE.md` "T4" remark (Editor's query 15) |
| 2.9.5 | Pr[\|U\| ≥ s] ≤ (1 − s²)^(d_j/2) for s ≤ 1/√2; grid check [computed] | [conjecture] | 2.9 | `CONSOLIDATED_PROOFS.md` §6; `research/proofcheck/constants.py` |
| 2.v | Ordentlich–Polyanskiy; Indyk–Wagner | [cited] | 2.10 | `theory/related-work.md` item 4 |
| 2.w | Shannon lower bound; Alon–Klartag; Okajima–Yoshida; Xiao–Cao; Seidl–Kriegel; Urysohn, Gaussian isoperimetry, concentration, Fano, prefix codes | [cited, unchecked] | 2.10 | `theory/related-work.md` items 4–5 |
| 3.2.1 | Error law: E ⟂ y, ‖E‖ = ‖y‖tan φ, direction uniform on y^⊥, for any codebook | [proved, refereed] | 3.2 | `CONSOLIDATED_PROOFS.md` §5 (Lemma 8); `referee.txt` §2 |
| 3.a | The law holds on nytimes and glove (sd 0.9999–1.0000, sphere tails); kurtosis 2.988 at 50k | [measured] | 3.2 | `research/design-studies/surge/level0/lawcheck.py`; `research/design-studies/bounds3/scale_check.py` |
| 3.3.1 | A rounded copy R̃_j of the rotation on the query side, the build encoding against R_j, costs the allowance ‖y_j‖·sec φ_j·(ρ_R,j + η_R,j)·‖Δ_j‖, same constant and δ | [proved, refereed] | 3.3 | `program/rotations/CLAIMS.md` E1; `rotations/referee/referee-1.md` "E1, E2" |
| 3.ao | The worst query's change of the estimate reached 0.52–0.58 of the allowance, never above it | [model] | 3.3 | `referee-1.md` (`ref_e.py`) |
| 3.ap | Encoding against R̃ breaks the exact law at a coarse grid (mean +0.046, 90 standard errors) | [model] | 3.3 | `referee-1.md` (`ref_e_build.py`) |
| 3.aq | A guarantee at f32 encoding against R̃ costs a factor E[2^Q] on δ (E[Q] ≈ 0.35 at depth 8, [model]) plus slacks not worked out | [sketch: gap named] | 3.3 | `referee-1.md` "Is 'the build must not encode against R̃' necessary?" |
| 3.ar | The codes from R·y and R̃·y differed for no item with f32 and for 1–62% with int16 | [model] | 3.3 | `referee-1.md` |
| 3.as | The referee's ten repairs to the use of 3.3.1 (the factor 1 + dk_j in the slot, the product against x_j, the kernel's f32 bound, the centre tables, and others) | [proved, unrefereed] | 3.3 | `referee-1.md` items 1–10 |
| 3.at | The slot form exceeds 3.3.1's form by √n_j/‖ō‖, 2.0 to 4.2; int16 through the slot costs 0.05–0.1 / 0.4–0.7 / 6–13% at depths 1 / 4 / 8 | [computed] | 3.3 | `ref_e.txt` |
| 3.au | E2: the allowance in f32 is at most 0.0024% of c·sd; int16 0.025–3.9%; int8 unusable from depth 4 | [computed] | 3.3 | `rotations/e_rounding.py`, `out_e.txt`; reproduced in part by the referee |
| 3.b | Exact one-sided tail ½·I_{1−s²}((d − 1)/2, ½); d = n − 1 for one block | [proved, refereed] | 3.4 | `level0/REPORT.txt` §1; `referee.txt` §2 |
| 3.4.1 | Pr[\|u₁\| ≥ s] ≤ 2(1 − s²)^(m/2) for s ≤ 1/√2 | [proved, refereed] | 3.4 | `CONSOLIDATED_PROOFS.md` §5 (Proposition 10); `REFEREE.md` "Exact tail" |
| 3.c | Exact tail multiplies c by 0.54–0.94; closed bound vs numerical constants | [computed] | 3.4 | `research/proofcheck/constants.py`; `referee.txt` §2 |
| 3.4.2 | E exp(λu₁) ≤ exp(λ²/(2m)); sub-Gaussian bound over blocks | [proved, refereed] | 3.4 | `CONSOLIDATED_PROOFS.md` §5 (Proposition 11; Editor's query 1) |
| 3.4.3 | Sub-bit sketch: tan²φ/(πn_j/(2k′) − 1) → 1 | [proved, refereed] | 3.4 | `CONSOLIDATED_PROOFS.md` §5 (Proposition 13); `REFEREE.md` |
| 3.d | E tan²φ infinite for k′ ≤ 2; excess 78/11/2%; sketch matched 2M synthetic pairs [measured] | [computed] | 3.4 | `research/proofcheck/misc.py` (b); `research/guarantees-per-bit/exp_d.py` |
| 3.4.4 | Class-uniform bound over a subspace W fixed independently of ω | [proved, refereed] | 3.4 | `CONSOLIDATED_PROOFS.md` §5 (Theorem 9); `REFEREE.md` "T4" |
| 3.e | Real offsets full-dimensional; subspace class width 0.88–0.99 of plain CS | [measured] | 3.4 | `research/guarantees-per-bit/REPORT.md` |
| 3.5.1 | Adaptive queries at d = 0: Pr[some wrong] ≤ n_q·ε | [proved, refereed] | 3.5 | `CONSOLIDATED_PROOFS.md` §5 (Theorem 5); `REFEREE.md` "T1" |
| 3.f | d > 0 is not adaptively safe | [proved, unrefereed] | 3.5 | `research/guarantees-per-bit/REPORT.md`; `REFEREE.md` |
| 3.5.2 | Leakage: 2^(B_z)·n_q·ε | [proved, refereed] | 3.5 | `CONSOLIDATED_PROOFS.md` §5 (Theorem 6); `REFEREE.md` "T2" |
| 3.g | The leakage bound is close to tight (3.0–15.2 sd predicted) | [measured] | 3.5 | `research/guarantees-per-bit/exp_b.py` |
| 3.5.3 | Query-time randomness does not help: error ≥ ½ on some corpus | [proved, refereed] | 3.5 | `CONSOLIDATED_PROOFS.md` §5 (Theorem 7); `REFEREE.md` "T3" |
| 3.h | Public seed: no guarantee below the deterministic certificate against a party that reads it | [proved, refereed] | 3.5 | `CONSOLIDATED_PROOFS.md` §5; `REFEREE.md`; `referee.txt` §1 |
| 3.5.4 | Union over a seed-free set 𝒰 of undecided pairs | [proved, refereed] | 3.5 | `CONSOLIDATED_PROOFS.md` §5 (Proposition 12); `REFEREE.md` "Other checks" |
| 3.6.1 | Exact k-NN fails with probability at most k·L·δ, for the stated algorithm class | [proved, refereed] | 3.6 | `level0/REPORT.txt` §1 Theorem A; `referee.txt` §1 |
| 3.i | Monte Carlo confirms 3.6.1; the width without e_m is unsound (810 wrong) | [measured] | 3.6 | `research/design-studies/surge/referee_work/thmA_mc.py`; `referee.txt` §2 |
| 3.j | The union over k is tight | [model] | 3.6 | `research/design-studies/surge/bounds2.txt` §2 (`simcap.py`) |
| 3.k | Drop events at different levels are disjoint; any fixed split of ε is sound | [proved, unrefereed] | 3.6 | `bounds2.txt` §2 |
| 3.l | Gaps between neighbours give a constant | [refuted] | 3.6 | `bounds2.txt` §2 |
| 3.m | Items' errors are independent under one rotation | [refuted] | 3.6 | `bounds2.txt` §2 (`pairdep.py`) |
| 3.n | Theorem 3.6.2's upper end needs only the upper event (valid only with the cap at b; Editor's query 12) | [proved, unrefereed] | 3.6 | `bounds2.txt` §2 |
| 3.o | One-sided tail plus uneven split worth about 1% of bytes on glove | [model] | 3.6 | level-0 counts, `bounds2.txt` §2 |
| 3.p | Constants for k-NN | [computed] | 3.6 | `level0/consts.py`; `referee.txt` §2; `bounds2/consts2.py` |
| 3.6.2 | Centre-corrected, self-normalised interval (i), (ii) as repaired, (iii) | [proved, refereed] | 3.6 | `level0/REPORT.txt` §1 Theorem B; `referee.txt` §3 |
| 3.q | Backstop q·x* < t̂ + (√d − c)‖Δ‖sd: holds for the plain width; [refuted] for the self-normalised width | [proved, refereed] | 3.6 | `referee.txt` §3 |
| 3.r | Theorem 3.6.2 cuts glove survivors 1.2–2.2× at the same constant | [measured] | 3.6 | `level0/lvl0c.py` |
| 3.6.3 | Theorem B for several blocks (R8) | [proved, refereed] | 3.6 | `research/design-studies/bounds3/REPORT.txt` §2 R8; `bounds3/referee/REFEREE.txt` item 10 |
| 3.s | ξ² is 0.092/0.079/0.012/0.0008 at the four levels; saves 0.6% of bytes | [measured] | 3.6 | `bounds3/REPORT.txt` |
| 3.7.1 | T1: Pr[R ≠ S] ≤ L(\|S∩U₀\|δ(c_ex) + \|U₀∖S\|δ(c_in)) (Editor's query 4) | [proved, refereed] | 3.7 | `bounds2.txt` T1; `bounds3/referee/REFEREE.txt` item 8; `referee.txt` §4 |
| 3.t | Verifying admitted items costs 0.89–1.17 reads per match | [measured] | 3.7 | `thr768.py` |
| 3.7.2 | T2: self-bounding exclusion at c_x(𝒩) | [proved, unrefereed] | 3.7 | `bounds2.txt` T2 |
| 3.7.3 | T3: cap grid, ≤ 2.1ε₀ (increasing caps) or 3.1ε₀ | [proved, unrefereed] | 3.7 | `bounds2.txt` T3 |
| 3.u | Toy: the factor 2.1 cannot be dropped | [measured] | 3.7 | `simcap.py` |
| 3.7.4 | T4: band rule, ≤ 6ε₀ for the plain width; [sketch: gap named] for its use | [proved, unrefereed] | 3.7 | `bounds2.txt` T4 (Editor's query 5) |
| 3.7.5 | T5: E[wrong] ≤ K·δ(c)·E[undecided] | [proved, unrefereed] | 3.7 | `bounds2.txt` T5 |
| 3.v | The rule δ(c) = ε/(K·L·D_ℓ) is sound up to a small factor; toy [measured]; floor c ≈ 7.7–7.8 [model] | [conjecture] | 3.7 | `bounds2.txt`; `simband.py` |
| 3.w | Tolerance d: unions unchanged; d worth d/(2sd_ℓ) units of c | [proved, unrefereed] | 3.7 | `bounds2.txt` |
| 3.x | Expected errors ≤ ε has the same constant as Pr[any error] ≤ ε | [proved, unrefereed] | 3.7 | `bounds2.txt` |
| 3.y | Filters: all-items constant makes masked results equal visible-set results | [proved, unrefereed] | 3.7 | `bounds2.txt` |
| 3.z | Constants for thresholds | [computed] | 3.7 | `bounds2/consts3.py` |
| 3.aa | Measured effect on thresholds; exact reads ∝ \|S\|^0.8, measured and argued, is [model] | [measured] | 3.7 | `thr768.py` |
| 3.ab | Chernoff with exact Λ over shares gives 9.086 (implementation unrefereed) | [computed] | 3.8 | `research/native-prototype/REPORT_BOUNDS.md` Part 2 |
| 3.8.1 | R1: T(a; x) non-decreasing in every a_j | [proved, refereed] | 3.8 | `bounds3/REPORT.txt` R1; referee item 5 |
| 3.8.2 | R2: any h ≥ H_δ(ā) from rounded-up scales is valid | [proved, refereed] | 3.8 | R2; referee item 3 |
| 3.8.3 | R3: h = c*·sd valid; values by a checked certificate [computed] | [proved, refereed] | 3.8 | R3; referee item 6 |
| 3.ac | Four separate blocks cost almost nothing against one rotation (8.7659 vs 8.7653) | [computed] | 3.8 | `cert2.py`; `bounds3/REPORT.txt` |
| 3.8.4 | R4: closed form by convex order against one sphere | [proved, refereed] | 3.8 | R4; referee item 7 |
| 3.ad | "Four blocks are no worse than one sphere in d_Σ dimensions" | [refuted] | 3.8 | `bounds3/REPORT.txt` |
| 3.8.5 | R5: per-block constants; concavity of F is [conjecture] | [proved, refereed] | 3.8 | R5; referee item 9; `plane_cert.py` |
| 3.ae | Pointwise rule from the fourth cumulant alone | [refuted] | 3.8 | `bounds3/REPORT.txt` |
| 3.8.6 | R6: (i) one-sided thresholds and (iii) changed k-NN counts sound; (ii) `knn2d` [refuted] | [proved, refereed] | 3.8 | R6; referee items 1, 8 |
| 3.8.7 | R7: overlap of two levels' failures bounded by Pr[Z ≥ 2] | [proved, refereed] | 3.8 | R7; referee item 10 |
| 3.af | Level correlations 0.22–0.47 [measured]; overlaps e^−31 to 7·10⁻⁷ [computed]; Brownian count [sketch: gap named]; conditioning as a saving [refuted] | [measured] | 3.8 | `level_corr.py`; `overlap01.py` |
| 3.ag | Constants by split weight and by L | [computed] | 3.8 | `bounds3/REPORT.txt` |
| 3.8.8 | Block-wise splitting, Bernstein and Jensen routes | [refuted] | 3.8 | `bounds3/REPORT.txt` R10 |
| 3.ah | Constants table | [computed] | 3.8 | `bounds3/consts.py`; `cert2.py` |
| 3.ai | Replay on the 50k dump: rows A to R; 10.8% of exact reads per unit of c | [measured] | 3.9 | `bounds3/final_sim.py` |
| 3.aj | The stored scale was 2.45% too large; refit of the tan φ table | [measured] | 3.9 | `scale_check.py`; `research/native-prototype/REPORT_CONST.md` step 4 |
| 3.ak | Native index steps 1–4; 0 wrong; largest error 5.47 sd | [measured] | 3.9 | `research/native-prototype/results/const/`; `research/native-prototype/REPORT_CONST.md` |
| 3.al | N from the index's size is sound under the referee's condition | [proved, refereed] | 3.10 | `bounds3/referee/REFEREE.txt` item 2 |
| 3.10.1 | The real interval: under Hypothesis D (chapter 1's 1.2.3 before its unread part is bounded), for a query fixed independently of ω, q·x leaves Ŝ_ℓ ± H̄_ℓ on a given side with probability at most δ; rounding the scales up is an inclusion of events | [proved, refereed] | 3.10 | `program/soundness-rand/CLAIMS.md` C1; `soundness-rand/referee/referee-1.md` §1 (C1, R5) |
| 3.10.2 | The stored scalars: ȳ_j ≥ ‖y_j‖; t̄_j ≥ tan φ_j if cos φ_j ≥ 10⁻⁹ and tan φ_j ≥ τ₀(n_j) (first order in ū, no underflow of the squares; chapter 3, Editor's query 23); κ̂_j within η_κ,j of κ_j; query and encoder decode the same f32 values | [proved, refereed] | 3.10 | `CLAIMS.md` C2 (a), (b), (d); `referee-1.md` §1 (R4, R5) |
| 3.10.2′ | t̄_j ≥ tan φ_j if cos φ_j ≥ 10⁻⁹ and every value of the block's tan table at the rise is at least τ₀(n_j) | [proved, unrefereed] | 3.10 | `referee-1.md` R3 (the referee's statement and proof); `CLAIMS.md` C2 (b′) |
| 3.10.3 | Δ̄_j ≥ ‖Δ_j‖ for every block, for an index of dimension n ≤ 3,900 (first order in u) | [proved, refereed] | 3.10 | `CLAIMS.md` C3; `referee-1.md` §1 |
| 3.10.4 | \|adet − ŝ\| ≤ edet where the deterministic levels are decided in integers, given Lemma 1.6.1 (1) for the built B_ℓ and δ_ℓ | [proved, refereed] | 3.10 | `CLAIMS.md` C5 (a); `referee-1.md` §1 |
| 3.10.4′ (a) | The same where the deterministic levels are f32, own tables: the own-table count is stated, not derived, and no referee read it | [sketch: gap named] | 3.10 | `CLAIMS.md` C5 (b); `PROPOSED-TEXT.md` 3.X.4′ |
| 3.10.4′ (b) | The same, combined tables, whatever the signs of the fields' tables (first order in u), given (a)'s count and Proposition 1.6.8 (ii); its referee found it correct given those | [proved, unrefereed] | 3.10 | `program/soundness-rand/open/CLAIMS.md` O6; `open/referee/referee-1.md` O6 (chapter 3, Editor's query 28, settled) |
| 3.10.5 | A block's tables, own tables: \|Â_j − ⟨W_j, ō_j⟩\| ≤ e_tab,j·(1 − 11u) (first order in u) | [proved, refereed] | 3.10 | `CLAIMS.md` C6; `referee-1.md` §1 |
| 3.10.5′ | The same, combined tables, given Proposition 1.6.8 (ii) | [proved, unrefereed] | 3.10 | `CLAIMS.md` C6; `referee-1.md` §1, §5 |
| 3.10.6 | `ewj`: the rotated weights' rounding is at most 0.76·e_w,j with own tables and 0.26·e_w,j with combined ones; the term is chapter 3's, stated against x_j and the centre (first order in u) | [proved, refereed] | 3.10 | `CLAIMS.md` C7; `referee-1.md` §1 |
| 3.10.7 | κ's rounding and the slot: \|κ̂_ja − κ_jA\| ≤ dκ_jκ̂_j\|a\| + κ̂_j(1 + dκ_j)E; the factor (1 + dκ_j) at q.rs line 1824 is §3.3's repair 1, and without it the slot is short by up to dκ_jκ̂_j·min(E, \|A*_j\|) | [proved, refereed] | 3.10 | `CLAIMS.md` C8; `referee-1.md` §1 |
| 3.10.8 | The computed f32 interval of a randomised level contains the real one, as built (first order in u); the stored constant fl32(c·(1 + 10⁻⁶)) ≥ c·(1 + 15.7u) | [proved, refereed] | 3.10 | `CLAIMS.md` C9, C4; `referee-1.md` §1 (R2) |
| 3.10.9 | The f32 compares against the rounded-up thresholds decide as the real compares; a NaN decides nothing | [proved, refereed] | 3.10 | `CLAIMS.md` C10; `referee-1.md` §1 |
| 3.10.10 | Theorem R as built: for every ω a wrong decision lies outside the real interval of its path on its harmful side | [proved, refereed] | 3.10 | `CLAIMS.md` C10′; `referee-1.md` §1; `research/design-studies/surge/integer-kernel.txt` §2 and `referee.txt` §6 |
| 3.10.10′ | The events F⁺, F⁻ of the random part contain every wrong out and in, do not depend on the code path, and have probability at most δ | [proved, unrefereed] | 3.10 | `soundness-rand/referee/referee-1.md` R1 (the referee's statement and proof); `CLAIMS.md` Proposition C10″ |
| 3.10.11 | The budget as built: a threshold answer has Pr[S(t) ⊆ R ⊆ S(t′)] ≥ 1 − N₀Lδ and exact k-NN is exact with probability ≥ 1 − NLδ, under Theorem 3.10.8's hypotheses, Hypothesis D, Lemma 3.10.2 (b) or 3.10.2′, ψ = 1 | [proved, unrefereed] | 3.10 | `CLAIMS.md` C11; `referee-1.md` R1, R6 |
| 3.ca | The level emulated: 0 violations of 3.10.8 in 4,608,000 interval ends (track) and 2,048,000 (referee, exact integers); without the final factor, the 16u term of the constant part or e_w,j it breaks; without the slot's factor it breaks only for a coarse κ grid at ‖x_j‖/‖Δ_j‖ of 10² to 10³, by at most 0.22% of the half-width | [model] | 3.10 | `soundness-rand/t1_interval.py`, `t2_ekw.py`; `referee/ref_interval.py` |
| 3.cb | Rows built to break Lemma 3.10.2 (b) store a tan below the true one, up to a total shortfall, for true tan up to 0.24·τ₀; none with a table floored at τ₀ | [model] | 3.10 | `soundness-rand/t5_scalars.py`; `referee/ref_scalars.py` |
| 3.cc | The law on the built encoder: 594 one-sided tail frequencies within 3.39 standard errors of the law | [model] | 3.10 | `soundness-rand/t6_law.py` |
| 3.10.12 | In the model, Pr[cos φ < 10⁻⁹] ≤ 1.05·10⁻⁷⁴ per (row, block, rise) for blocks up to 4,096 positions (10⁻¹¹² for the rises the build makes), and Pr[tan φ < τ₀] ≤ 10⁻⁸⁶ at n_j = 96 and depth 8; the figures are [computed] | [proved, refereed] | 3.10 | `program/soundness-rand/open/CLAIMS.md` O1, O2; `open/referee/referee-1.md` O1, O2 |
| 3.10.13 | "The stored tan φ is at least the true one for every input" at HEAD: it fails through the clamp, cancellation, underflow of ‖y‖² and a stale code in `rand_choose` | [refuted] | 3.10 | `open/CLAIMS.md` O3; `open/referee/referee-1.md` O3 (`out_stale_rs.txt`, the compiled routine) |
| 3.10.14 | If the estimate's terms are finite, a decision at an f32 overflow needs two of them of at least 2¹⁰⁰; at HEAD, two clamp events in one row, below 10⁻¹⁴⁷ in the model ([computed]) | [proved, refereed] | 3.10 | `open/CLAIMS.md` O7 (a), (b); `open/referee/referee-1.md` O7 |
| 3.10.14′ | When the half-width is finite the estimate's terms are finite | [proved, unrefereed] | 3.10 | `open/referee/referee-1.md` R1 (i) (the referee's addition); `open/CLAIMS.md` O7 (a) |
| 3.10.15 | One Householder reflector applied in f64 errs by at most (4n + 6)·2⁻⁵³·‖q‖, for n ≤ 4,096 | [proved, refereed] | 3.10 | `open/CLAIMS.md` Lemma O8.1; `open/referee/referee-1.md` O8, R5 |
| 3.10.16 | `haar_rotation`'s matrix is within (2m² + 8m)·√m·2⁻⁵³·(1 + 10⁻⁸) of an orthogonal one; the identity's extra term is covered by the unused part of e_w,j up to 438 positions (636 with combined tables), and an uncoded block up to 3,308 ([computed]; the referee's 3,318 is a slip, chapter 3, Editor's query 31) | [proved, refereed] | 3.10 | `open/CLAIMS.md` O8; `open/referee/referee-1.md` O8 |
| 3.cd | The open items emulated: at HEAD a stored tan below the true one in 18,917 of 101,606 rises built to break it; 1,405 decisions at an overflow in 200,000 random rows, each with two terms ≥ 2¹⁰⁰; `haar_rotation`'s defect 5 to 9·10⁻¹⁵, about 10⁻⁵ of the a priori bound | [model] | 3.10 | `open/o1_tan.py`, `o3_overflow.py`, `o4_rot.py`; the referee's `ref_tan.py`, `ref_overflow.py`, `ref_rot.py` |
| 3.ce | The encoder repair (`open/CODE-REPAIR.md`), not in the code: with it the stored tan is at least the true one for every input (O4), a degenerate rise decides nothing (O5), and, if every stored tan is at least 2⁻⁴⁰ (an escape always is; a table value only if asserted or the diff uses .max(2⁻⁴⁰)) and η_κ,j ≤ ½, a decision at an overflow needs \|c0\| + Σ_j κ̂_j·e_slot,j > 3·10³⁸ (O7 (c′), the referee's). Statements about a proposal; recorded in chapter 3's Open only | [proved, unrefereed] | 3 (Open) | `open/CLAIMS.md` O4, O5, O7 (c′); `open/referee/referee-1.md` |
| 3.11.1 | The law holds for every codebook exactly when every orthonormal pair goes to a uniform point of V₂(ℝⁿ); a density ratio M costs a factor M (M^J over J blocks) | [proved, refereed] | 3.11 | `program/rotations/CLAIMS.md` A1; `referee-1.md` "A1" |
| 3.11.2 | A rotation with finitely many values is a function of z for almost every y, and some codebook then puts the error at its Cauchy–Schwarz size | [proved, refereed] | 3.11 | `rotations/CLAIMS.md` A2; `referee-1.md` "A2" |
| 3.av | 3.11.2 applies to the index's own seeded dense matrix, so it cannot be the reason to reject sign–Hadamard products | [proved, unrefereed] | 3.11 | `referee-1.md` "A2" |
| 3.11.3 | A rotation from B_s fair bits: δ < 2^(−B_s) forces no failure, and a half-width h(A, ‖Δ_⊥‖) that never fails is at least Cauchy–Schwarz | [proved, refereed] | 3.11 | `rotations/CLAIMS.md` C1; `referee-1.md` "C1" |
| 3.aw | With a 64-bit seed the per-event budget at N = 10⁹ is 4.6 atoms, and falls below one atom at N = 2³³ | [computed] | 3.11 | `rotations/CLAIMS.md` C2; arithmetic checked by the referee |
| 3.ax | The guarantee is ε at the answer level, 1.8·10¹⁰ atoms at every N, so a longer seed makes nothing provable; the advice to use one is withdrawn | [proved, unrefereed] | 3.11 | `referee-1.md` "C2" (a model of the generator as independent Haar draws) |
| 3.12.1 | Cap measure: C_d·sin^dθ/d ≤ Ω_d(θ) ≤ C_d·sin^dθ/(d·cos θ) | [proved, refereed] | 3.12 | `program/confidence/CLAIMS.md` C1.1 (F1); `referee-lower-bounds.md` §8 |
| 3.13.1 | Haar rotation and nearest codeword: Ê − Δ·y = tan φ·‖Δ_⊥‖·U; ζ·tan φ·‖Δ‖ is valid (A1) | [proved, refereed] | 3.13 | `CLAIMS.md` C1.1; `referee-lower-bounds.md` §8 |
| 3.13.2 | cos φ stored rounded down on a geometric grid: h = [η_g + (1 + η_g)ζt̄]‖Δ‖ is valid (A2) | [proved, refereed] | 3.13 | `CLAIMS.md` C1.1; `referee-lower-bounds.md` §8 |
| 3.13.3 | M random codewords: Pr[φ > θ] ≤ exp(−M·Ω_d(θ)); tan θ₁ = tan θ_ν(1 + O(ln d/d)) (A3) | [proved, refereed] | 3.13 | `CLAIMS.md` C1.1; `referee-lower-bounds.md` §8 |
| 3.bh | A fixed covering code does the same without the d⁻² exception (Böröczky–Wintsche) | [cited, unchecked] | 3.13 | the librarian's summary |
| 3.bi | No codebook has sin φ below 2^(−ν)(1 − a/d) on more than about e^(−a)/√(2πd) of the sphere: θ_ν is the least angle | [proved, unrefereed] | 3.13 | `CLAIMS.md` C1.1 "The limit on tan φ"; `program/codes/REPORT.md` |
| 3.13.4 | Achievability: B = νd + O(log d) bits give E_ω h ≤ ζ_d(δ/2)·tan θ_ν·(1 + O(ln d/d)) + d⁻² (Theorem A) | [proved, refereed] | 3.13 | `CLAIMS.md` C1.1; `referee-lower-bounds.md` §8 |
| 3.14.1 | The algebra: max over v is √(e_∥² + ζ²e_⊥²); min over κ is W_ζ(φ)² (B0) | [proved, refereed] | 3.14 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §4 |
| 3.14.2 | Validity for one y and a family of queries: E_ω T_d((h₁ + v·e_∥)/(√(1 − v²)·e_⊥)) ≤ δ (B1) | [proved, refereed] | 3.14 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §4 |
| 3.14.3 | A grid of latitudes: Pr_ω[h₁ < cos ψ_m·√(e_∥² + ζ₀²e_⊥²)] ≤ m·δ/T_d(ζ₀) (B2) | [proved, refereed] | 3.14 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §4 |
| 3.bj | Cutting the half-width to 0.95 of the quantile multiplies the failure probability by 334 (d = 95) and 92 (d = 255) | [computed] | 3.14 | `c1_converse.py` part 2 |
| 3.14.4 | Cap bound: σ{y : φ ≤ θ} ≤ M·Ω_d(θ) for every ω, with φ := π for ŷ = 0 (B3) | [proved, unrefereed] | 3.14 | `CLAIMS.md` C1.3 |
| 3.14.5 | The converse in 𝓛, every d and δ: E h₁ ≥ cos ψ_m·W_{ζ₀}(θ)·(1 − mδ/T_d(ζ₀) − M·Ω_d(θ)) (Theorem B) | [proved, refereed] | 3.14 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §4 |
| 3.14.6 | First order: E h₁ ≥ ζ/√(4^ν − 1 + ζ²)·(1 − o(1)) when ln(1/δ)/ln d → ∞ (B4) | [proved, unrefereed] | 3.14 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §4 |
| 3.14.7 | Theorem 3.14.5 integrated over the quantile: E h₁ ≥ cos ψ_m·∫₀¹ W_{ζ(u)}(θ(u)) du (B6) | [proved, refereed] | 3.14 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §4 |
| 3.15.1 | R8 with its half-width frozen at Ê = 0, h₁ = W_ζ(φ), is one-sided δ-valid and meets 3.14.5 (A4) | [proved, unrefereed] | 3.15 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §2 |
| 3.bk | Over seven codes and 63 cells the one-sided rate of 3.15.1 never exceeded δ | [model] | 3.15 | `ref_sim_a4.py` |
| 3.bl | 3.15.1's upper end lies above the plain end in 13–22% of draws at v = 0, 50–98% at v = −0.3, over 99% at −0.9 | [model] | 3.15 | `referee-lower-bounds.md` §2 |
| 3.15.2 | 3.15.1 inside the bit budget: ĉ on a geometric grid and h₁ = W_ζ(φ̂) + η_g (A4′) | [proved, unrefereed] | 3.15 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §1(a) |
| 3.15.3 | One event serves the plain end, 3.15.1's end and capped R8 in one block (A5) | [proved, unrefereed] | 3.15 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §2 (Editor's query 20) |
| 3.bm | The smallest of the three ends was exceeded at rates 0.0097–0.0102 against δ = 0.01 | [model] | 3.15 | `c1_revision.log` part 4 |
| 3.bn | Without the cap, R8's upper end used one-sidedly fails up to 2δ for aligned queries; with it at most δ | [model] | 3.15 | `referee-lower-bounds.md` §2; reproduced by the theorist |
| 3.15.4 | One side against two in 𝓛: a two-sided scheme satisfies 3.14.5; one side costs at most one halving of δ (B5) | [proved, unrefereed] | 3.15 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §4 |
| 3.bo | The two tails of 3.15.1 sum to 1.0000·T_d(ζ) for ξ² ≥ 0.09, 1.035 at 0.018, 1.91 (referee 1.94) at 0.001 | [computed] | 3.15 | `c1_revision.log` part 3; `ref_num1.py` (Editor's query 18) |
| 3.bp | The optimum in 𝓛 for one block: w* = ζ/√(4^ν − 1 + ζ²) to first order | [proved, unrefereed] | 3.15 | combines 3.14.5, 3.14.6, 3.15.2, 3.13.3 |
| 3.bq | Under the averaged requirement the shrunk estimate's error is exactly sin φ·U′, so such a converse proves at most ζ·E sin φ (the track's N2) | [proved, unrefereed] | 3.15 | `CLAIMS.md` N2; `referee-lower-bounds.md` §3 |
| 3.br | The sin rule fails fixed queries: 1.8% at v = 0.3 to 78% at 0.99 for δ = 0.01 | [model] | 3.15 | `c1_revision.py` part 4; the referee's run |
| 3.bs | TurboQuant's 4^(−b) against 1/(4^b − 1) | [cited, unchecked] | 3.15 | the librarian's summary |
| 3.bt | At the index's block sizes the proved lower bound in 𝓛 is 4–6% below the proved upper bound and 1–5% below w*; plain exceeds w* by √(1 + ξ²) | [computed] | 3.15 | `c1_converse.py` part 3; `c1_revision.py` part 1; `ref_num1.py` |
| 3.bu | Simulation at d = 12, 512 codewords: one-sided rates of plain, sin, 3.15.1, R8 with and without cap, and their minimum, by latitude | [model] | 3.15 | `c1_revision.py` part 4 |
| 3.16.1 | The confidence tax: R_cert − R_sd = ½·log₂[(w² + ζ²(1 − w²))/(w² + 1/d)], tending to log₂ c for w ≪ 1/√d (given 3.15.2 and 3.14.5) | [proved, unrefereed] | 3.16 | `CLAIMS.md` C1.3; `referee-lower-bounds.md` §5 |
| 3.bv | Tax figures: limits 2.88 / 3.05 / 3.12 bits at d = 95 / 255 / 767 | [computed] | 3.16 | `c1_revision.log` part 2; reproduced in part by the referee |
| 3.17.1 | No per-item rule beats the item's own quantile with N items (R9 as worded; first tagged a sketch); replaced by Corollary 3.17.3, with Theorem 3.17.6 where the union is attained | [refuted] | 3.17 | `bounds3/REPORT.txt` R9; `confidence/referee/referee-lower-bounds.md` §6 |
| 3.17.2 | Given the seed, the failure events of i.i.d. items are independent with one probability p(ω); N·p̄ − (N²/2)·π₂ ≤ Pr[some item fails] ≤ N·p̄ | [proved, unrefereed] | 3.17 | `program/confidence/CLAIMS.md` C2.1; `confidence/referee/referee-lower-bounds.md` §6 |
| 3.ay | The latitude-corpus model agreed with simulation in 16 one-block cells and a two-block case (0.6020 against 0.6014) | [model] | 3.17 | `referee-lower-bounds.md` (`ref_sim_c.py`) |
| 3.17.3 | R9 in quantile form: for every per-item rule, Pr_ω[p(ω) ≥ x/N] ≤ ε/(1 − e^(−x)) | [proved, unrefereed] | 3.17 | `referee-lower-bounds.md` §6 (statement); `CLAIMS.md` C2.1 (proof) |
| 3.az | Mean form: p̄ ≤ ε/N + (N/2)·π₂, so the union is attained up to 1 − γ/2 when π₂ ≤ γ·p̄/N (the track's Corollary C1) | [proved, unrefereed] | 3.17 | `CLAIMS.md` C2.1 |
| 3.17.4 | Random shared codebook, equator corpus: π₂ ≤ 2e^(−λ) + λ²δ² + M·δ·I*(θ), with step (c) or the referee's (c′) | [proved, unrefereed] | 3.17 | `CLAIMS.md` C2.2; `referee-lower-bounds.md` §6 |
| 3.ba | One codeword's event was 0.83–0.96 of δ·I(θ) in four settings, never above | [model] | 3.17 | `c2_revision.py` |
| 3.17.5 | Any code: Pr[F_1 ∩ F_2 \| z_1, z_2] ≤ T_{d−1}(ζ√(2/(1 + χ))) | [proved, unrefereed] | 3.17 | `CLAIMS.md` C2.2; `referee-lower-bounds.md` §6 |
| 3.bb | The bound of 3.17.5 is below δ·10⁻¹¹ for χ ≤ χ₀ = 0.52 / 0.45 / 0.34 / 0.33 at d = 95 / 127 / 255 / 287 | [computed] | 3.17 | `c2_union.log` part 3; reproduced by the referee |
| 3.17.6 | One block, one level, the plain rule and a random shared codebook: some corpus fails with probability ≥ Nδ(1 − 0.01 − Nλ²δ/2), so δ ≤ (ε/N)(1 + 0.011) | [proved, unrefereed] | 3.17 | `CLAIMS.md` C2.3; `referee-lower-bounds.md` §6 |
| 3.bc | Codebook sizes sufficient at N = 10⁹: 50–51 bits by step (c), 30–41 bits by (c′); at d = 95 and 29 bits the union is attained within 2% | [computed] | 3.17 | `c2_union.log` part 2; `c2_revision.log` part 1; `ref_num2b.py` |
| 3.bd | The union needs M ≫ N·ln²(N/δ), and fails with fewer codewords than items | [refuted] | 3.17 | `referee-lower-bounds.md` §6 |
| 3.be | With one codeword the union over N is not attained (π₂ of order δ) (the track's Claim E) | [proved, unrefereed] | 3.17 | `CLAIMS.md` C2; `referee-lower-bounds.md` §6 |
| 3.bf | The excess Pr[F_2 \| F_1] − p̄ of a small random code depends on d and δ, not on M/N alone | [model] | 3.17 | `ref_sim_c.py` part D |
| 3.bg | 3.17.6 does not cover the factor N·L over levels, other rules, several blocks or the built code (G3); k-NN not at all | [sketch: gap named] | 3.17 | `CLAIMS.md` C2; `referee-lower-bounds.md` §6 |
| 3.bw | G1: no lower bound outside 𝓛; a trimmed Urysohn inequality is missing | [sketch: gap named] | 3.18 | `CLAIMS.md` C1; `referee-lower-bounds.md` §7 |
| 3.bx | The least mean half-width in the full model is R8's, ζ·tan θ_ν·√(1 + ξ² − v²)/(1 + ξ²) | [conjecture] | 3.18 | `CLAIMS.md` C1 |
| 3.by | G2: the first-order constant for δ fixed as d → ∞ | [sketch: gap named] | 3.18 | `CLAIMS.md` C1 |
| 3.bz | G3: no bound on Pr[χ > χ₀ \| F_1] at 10⁻¹¹ for the built scalar code | [sketch: gap named] | 3.18 | `CLAIMS.md` C2; `referee-lower-bounds.md` §6 |
| 3.19.1 | The per-match guarantee: each match is excluded with probability at most ε_item over ω, so every query's expected recall is at least 1 − ε_item; the constant depends on no other item and not on N; Markov's tail on the misses | [proved, unrefereed] | 3.19 | `research/design-studies/surge/bounds2.txt` "Expected errors", written out by the PI |
| 3.cf | Consequences of 3.19.1: precision keeps a separate budget; masking per viewer commutes; at d = 0 the answer is unique but an adaptive client gets only n_q·ε_item·|S(t)| from 3.5.1, and with d > 0 it is not unique; only the expectation is promised (near-duplicates fail together) | [proved, unrefereed] | 3.19 | the PI, from 3.7.1, §3.7 "Filters", §3.5 and §3.6 |
| 3.cg | Per-match constants for ε_item = 10⁻⁹ to 10⁻² at d_j = 95, 287 and 767 and the normal tail, L = 4 (3.47 at 10⁻³ and d_j = 767, against the whole-answer 8.69 at four levels); a level coding all four blocks should be taken near d_j = 767 | [computed] | 3.19 | the PI and the auditor (`scipy.stats.beta`) |
| 3.ch | At a deterministic level (bytes a fixed function of the item), a rule deciding from the item's bytes, the query and summaries unchanged by replacing it, not from ω, that excludes a row whose pre-image reaches t is wrong for every ω on some corpus | [proved, unrefereed] | 3.19 | the PI, from Theorem 2.6.1; restricted after the audit |
| 3.ci | Once d ≥ c_in·sd_ℓ every estimate in the undecided window lies below t | [proved, unrefereed] | 3.19 | the PI, algebra on §3.7's window |
| 3.cj | Exact reads per match against d on the flat code and the local stream at five shares; the local stream has none from d = 0.002, the flat code none at 0.01; its reads left at 0.005 are all non-matches; code bytes fall 0–13% at d = 0.01; T3's smaller exclusion constant left 20% fewer undecided after the flat code's 1-bit level at 0.01% | [measured] | 3.19 | `research/threshold-sets/REPORT.md`; `research/threshold-sets/logs/flat.log`; `research/design-studies/surge/bounds2.txt` |
| 3.ck | d = 0.01 saves 0.2–16% of the local stream's bytes; bytes spent before the first randomised level are 91–29% of its code bytes (arithmetic on measured counts) | [measured] | 3.19 | the PI, from `research/threshold-sets/REPORT.md` |
| 3.cl | ε_item = 10⁻³ cuts each randomised level's window by 30% and exact reads by 30%; alone an estimated 1.3–16% of bytes saved, with d = 0.005 1.5–27% | [model] | 3.19 | the PI, the window model on `research/threshold-sets/REPORT.md` |
| 3.am | PQR-Search; from 21 November its (τ, δ)-recall, expected-recall and per-neighbour modes (Theorems 3 and 4, Corollary 3), its range remark (its δ/n, the exclude side only) and its SSNPP range experiment (§6.6) | [cited] | 3.20 | `research/design-studies/surge2/literature.txt`; `program/library/range-search.md` |
| 3.an | ADSampling; RaBitQ | [cited, unchecked] | 3.20 | `research/design-studies/surge2/literature.txt` |
| 4.a | Baseline share read at 1M by threshold and d | [measured] | 4.1 | `research/origins/FINDINGS.md` §1 |
| 4.1.1 | Entropy bound: N·h₂(p) − h₂(ε) − εN bits (= 2.7.1) | [proved, unrefereed] | 4.1 | `research/reading-less/REPORT.md` §1 |
| 4.b | The baseline is 1,200–1,900× above the bound (baseline unnamed; Editor's query 16) | [measured] | 4.1 | `research/reading-less/REPORT.md` §1 |
| 4.c | Theorem 4.1.1 is attained by an unbounded index (2.q tags it [sketch: gap named]) | [model] | 4.1 | `research/reading-less/REPORT.md` §1 |
| 4.d | Per-query fixed reads are as large as what the support table saves | [measured] | 4.1 | `research/reading-less/REPORT.md` headline |
| 4.e | Pătraşcu–Thorup Ω(n/log(Sn/N)) probes; Rubinstein; Afshani–Cheng; ALRW hashing; Pestov; Chávez et al.; Weber–Schek–Blott; cover trees | [cited] | 4.2 | `research/sublinear/REPORT.md` §3, refs. 1, 7, 10, 12–15, 20 |
| 4.f | Earlier cell-probe bounds; Williams; ARW; Chen; Alman–Williams; the hashing model; navigating nets; Matoušek; Chan | [cited, unchecked] | 4.2 | `research/sublinear/REPORT.md` §3, refs. 5, 6, 8, 9, 11, 16–19 |
| 4.2.1 | A sublinear threshold index with polynomial build solves OV subquadratically (a lower bound conditional on the OV conjecture) | [proved, unrefereed] | 4.2 | `research/sublinear/REPORT.md` §3.3 Proposition 1 |
| 4.g | Intrinsic dimension 279 (text), 92 (item); C_exp 4,050 and N/k; guarantees vacuous | [measured] | 4.2 | `research/sublinear/REPORT.md` §3.4 (`tail.py`) |
| 4.h | Item exponents 0.49–0.64, text 0.91–0.93 | [measured] | 4.2 | `research/sublinear/REPORT.md` §3.4 |
| 4.2.2 | Summaries cannot be small (given a measured property) (= 2.5.4) | [proved, unrefereed] | 4.2 | `research/reading-less/REPORT.md` §2 |
| 4.i | 91% of rows have e_i > 0.05 (= 2.l) | [measured] | 4.2 | `research/reading-less/REPORT.md` §2 |
| 4.3.1 | Shell identity for staged reads | [proved, unrefereed] | 4.3 | `research/sublinear/REPORT.md` §4 Proposition 2 |
| 4.3.2 | Exponent of a shell in terms of hazard rates | [proved, unrefereed] | 4.3 | `research/sublinear/REPORT.md` §4 Proposition 3 |
| 4.3.3 | Three tails: 0, w/(w + s* − t_N), w/z_N to leading order | [proved, unrefereed] | 4.3 | `research/sublinear/REPORT.md` §4 |
| 4.3.4 | Every fixed-slack level is asymptotically linear at fixed k | [proved, unrefereed] | 4.3 | `research/sublinear/REPORT.md` §4 Proposition 4 |
| 4.j | On- and off-manifold limits (C₁^(n_int); 1 − ν/n_int) | [model] | 4.3 | `research/sublinear/REPORT.md` §4 |
| 4.3.5 | Exact k-NN reads at least the threshold query at τ_k (interval model) | [proved, unrefereed] | 4.3 | `research/sublinear/REPORT.md` §4 Proposition 5 |
| 4.k | Seed overshoot 5–22% of an oracle's bytes | [measured] | 4.3 | `research/knn-numpy/REPORT.md` via `research/sublinear/REPORT.md` §4 |
| 4.3.6 | Shared structure does not rescue linearity | [sketch: gap named] | 4.3 | `research/sublinear/REPORT.md` §4 "What follows" |
| 4.4.1 | The undecided rows of a cluster form one range, exact key, annulus bound (= 1.7.4 (d) in its annulus case; 1.7.4 is the current statement) | [proved, unrefereed] | 4.4 | `research/reading-less/REPORT.md` §2 C1 (tag assigned by the editor) |
| 4.af | The table as built is 16·A·K bytes, not 4K²; its value grows with A to A = K and, at A = K, with N; extrapolations that take A = K are optimistic at affordable A [conjecture] | [measured] | 4.4 | `research/anchors-from-centres/REPORT.md`; chapter 1 §1.7 |
| 4.l | First pass: shares undecided and exponents | [measured] | 4.4 | `research/sublinear/REPORT.md` §5.2 (`zero.py`) |
| 4.m | Per-row read: coordinates grow as N^0.79–0.87 (text), N^0.49–0.60 (item) | [measured] | 4.4 | `research/sublinear/REPORT.md` §5.3 (`ladder.py`) |
| 4.n | Score tail: shells by width and p | [measured] | 4.4 | `research/sublinear/REPORT.md` §5.4 (`tail.py`) |
| 4.o | Intrinsic dimension 15.7–21.6 (item), 52–89 (text) | [measured] | 4.4 | `research/sublinear/REPORT.md` §5.4 |
| 4.p | Only cached cluster extremes change the exponent much (0.12–0.49) | [measured] | 4.4 | `research/sublinear/REPORT.md` §1, §5.2, §9 |
| 4.q | Other levers change exponents by hundredths; batching and caches constant only [model] | [measured] | 4.4 | `research/sublinear/REPORT.md` §§5.2, 5.3, 5.6, 6 |
| 4.r | 200k subsets: range and table cuts; byte concentration near t; perfect summary | [measured] | 4.4 | `research/reading-less/REPORT.md` headline, §§1–2 |
| 4.s | Extrapolation to 10⁹ | [conjecture] | 4.4 | `research/sublinear/REPORT.md` §5.7 (`extrap.py`) |
| 4.t | Timed cost at 1M; fixed cost 6–7 ms | [measured] | 4.4 | `design/system.md` §4, §4.2 |
| 4.u | Visible sets: work sublinear in \|V\| in the same weak sense | [measured] | 4.5 | `research/sublinear/REPORT.md` §5.5 |
| 4.v | Zero-read slack about √n_eff within-cluster sd (Editor's query 17) | [model] | 4.6 | `research/sublinear/REPORT.md` §7 |
| 4.w | Fewer dimensions leave less room in the tail | [model] | 4.6 | `research/sublinear/REPORT.md` §7 (`dims.py`) |
| 4.x | At n = 1,024 range and table read 0.159–0.419% | [measured] | 4.6 | `research/reading-less/REPORT.md` headline |
| 4.ab | Clusters of fixed size worth about 0.04 of the text exponent | [model] | 4.8 | `research/sublinear/REPORT.md` |
| 4.ac | Cluster size against time at 1M; linear-in-N time model [model] | [measured] | 4.8 | `research/native-prototype/REPORT_CLUSTERSIZE.md` |
| 4.ad | Rows touched rise with cluster size at 200k | [measured] | 4.8 | `research/reading-less/REPORT.md` §2 |
| 4.ae | 2,000-row leaves: 4–9× fewer rows at 1M [measured]; gain at 100M and 1B | [model] | 4.8 | `layered.md` §0 |
| 5.ag | An item entering the first randomised level reads 29.5 B: 24 B of code and 5.5 B of scalars | [measured] | 5, opening | `research/native-prototype/results/system/bd_p2c.out`; `design/system.md` §2.1, §5; DESIGN-CLAIMS C5.1; the referee §4.1 |
| 5.ah | The cap bound on tan²φ at rate R is t(R) = 1/(4^R − 1) | [proved, unrefereed] | 5.1 | `codes/REPORT.md` |
| 5.ai | Built curves: one-rate code ratio ρ_c 1.305 / 1.41 / 1.69 at 1 / 2 / 7 bits, stored scale 1.0245, deterministic factor 1.19 | [measured] | 5.1 | `codes/out_built.txt`; `research/design-studies/bounds3/scale_check.log`; `research/per-item-code/REPORT.md`, via DESIGN-CLAIMS §0 |
| 5.aj | The layout programme's deterministic factor rising from 1 to 1.19, and 16 bits of scalars per coded block (the source's estimate) | [model] | 5.1 | DESIGN-CLAIMS C3b.2 |
| 5.ak | A rotated block beats its own zero-bit bound from B₀ = (n_T/2)·log₂(1 + c²/d_T) bits, 35.7 at c = 8 and n_T = 96; a sign per position needs 2.18 times more | [model] | 5.2 | DESIGN-CLAIMS C3a.1; the referee §2 |
| 5.al | A flat block beats the same bits spent deterministically iff d_T > c² and B > B₁ (77.6 bits at c = 8, n_T = 96); at high rate iff d_T(GM/AM)² > c² | [model] | 5.2 | DESIGN-CLAIMS C3a.2; the referee §2 |
| 5.am | With the nested code the first randomised level is 3% on the losing side of that margin; a one-rate code would win by 11% | [model] | 5.2 | the referee §2, E1 (correcting DESIGN-CLAIMS C3a.2) |
| 5.an | Over the frontier the hand-over is at most 16 B with ideal curves and between 32 and 40 B with built ones; group 6 gives the same | [model] | 5.2 | DESIGN-CLAIMS C3b.3; `c3b_g12_c8_*.log`; `c3_tables.log`; `c3b_g6_c8_*.log`; the referee §3 |
| 5.ao | The hand-over moves as c²: at c = 4 at most 4 B (ideal) and 8 B (built) | [model] | 5.2 | DESIGN-CLAIMS C3b.4 item 2 |
| 5.ap | The best layout found is at least 1.4 / 2.1 / 2.7 times narrower than W at 32 / 96 / 256 B (ideal), 1.2 / 1.5 / 1.9 times than 1.19·W at 56 / 96 / 256 B (built) | [model] | 5.2 | DESIGN-CLAIMS C3b.3, C3b.4 |
| 5.aq | In time, no coded block at the first level is between 3% wider and 11% narrower than one; crossover 1.7 ns, so one against none is undecided | [model] | 5.2 | DESIGN-CLAIMS C5.3 item 3; the referee §4.2 |
| 5.ar | Under Theorem 3.6.2 at Ê = 0, B₀ disappears and a flat block with d_T > c² wins from its first bit (interval [proved, refereed] in chapter 3) | [model] | 5.2 | the referee §4.4 (restating DESIGN-CLAIMS C5.4) |
| 5.bv | With no rotated level (ε = 0, deterministic levels to 256 B) a 1M query takes 1.11–1.22 times the build's time at 0.01% answers and 2.0–2.3 at 10–75%, reads 1.3–3.9 times the bytes and 6–21 times the full vectors, and at 50–75% the time of a plain scan | [measured] | 5.2 | `research/eps0-deterministic/REPORT.md` (`run_e2e.sh`; `results/e2e2_mix_det_norand.csv`, `results/e2e2_scan.csv`) |
| 5.bw | Of the same entrants at 56 B, a rotated level decides 1.25–2 times as many as a deterministic level of the same code bytes, at 29.5 against 24.5 B read per entrant | [measured] | 5.2 | `research/eps0-deterministic/REPORT.md` |
| 5.bx | A hand-over at 16 B reads 0.940–0.991 of the build's (32 B) bytes in every cell, at 24 B 0.976–1.044; time 0.90–1.12, inside the runs' spread | [measured] | 5.2 | `research/handover/REPORT.md` (`summarise.py`; `results/e2e2_ho_*.csv`) |
| 5.by | A rotated level at 32 B after a 16 B prefix decides 1.1–1.6 times as many entrants as the deterministic level there, at about 22 against 16.5 B per entrant | [measured] | 5.2 | `research/handover/REPORT.md` |
| 5.as | The rate–margin law: an item's bytes depend on ũ_i alone, a query's bytes are a shell count in units of each item's scale, and each halving costs n_⋆(ũ) bits | [model] | 5.3 | DESIGN-CLAIMS C4.1 items 1–3; the referee §5 |
| 5.at | At an optimum n_⋆ = Σ_j n_j cos²φ_j, holding along the computed frontier within 4% from 24 to 256 B | [model] | 5.3 | DESIGN-CLAIMS C3b.1 item 4, C3b.3 item 6; the referee §3 |
| 5.au | Query type enters through ũ and the class's own w̄_ℓ; answer size only through ũ; the visible set untested | [measured] | 5.3 | RESULTS §2; the referee §5 (replacing DESIGN-CLAIMS C4.1 item 4) |
| 5.av | On the frontier an item at a tenth of its zero-bit bound needs at most about 56 B, at a hundredth about 215 B; not a power law; the deterministic floor alone needs about 96 B at a tenth | [model] | 5.3 | DESIGN-CLAIMS C4.1; the referee §3, §5 |
| 5.aw | Dump test: each level's normalised width is a property of the level; survival steps at 0.990–1.005 of w̄_ℓ; the law predicts each query's bytes (1.000–1.001 pooled, rms 0.049–0.051); T5 0.92–1.23 | [measured] | 5.3 | RESULTS §1, §2 (`c4_dump_test.py`, `c4_dump_test_replay.py`, `t2_criteria.py`, `t5.py`) |
| 5.ax | The estimate's error costs nothing net: 238.0 B against the index's 237.9 at item 50% | [measured] | 5.3 | RESULTS §3.1 |
| 5.ay | The model's inputs are wrong in two terms at item 50%: Gaussian margins ×1.68 and the scale η ×1.28; η_i falls with the answer size, refuting C4.2's suggested cause in direction | [measured] | 5.3 | RESULTS §3.2 (`step3.py`, `chain_table.py`); the referee §5 |
| 5.az | Carried to 1M, 131.7 × 1.68 × 1.24 = 274 B against 276.2 B measured (arithmetic on two factors) | [model] | 5.3 | RESULTS §5 (Editor's query 6) |
| 5.ba | The best package that keeps the decode is worth about 3% of bytes (an estimate in the source) | [model] | 5.3 | `codes/REPORT.md`; the referee §6 item 7 |
| 5.bb | Stored bytes per item by level, 6.5 to 276.3; one block-rise costs 1–1.5 B and each block 1 B of ‖y‖ once | [measured] | 5.4 | `bd_p2c.out`, via DESIGN-CLAIMS C5.1; the referee §4.1 |
| 5.bc | The scalars are about 1% of what an item reaching 256 B stores and 4–5% of what a query reads at item 50% | [model] | 5.4 | DESIGN-CLAIMS C5.1 |
| 5.bd | Profiled phases at 1M: the randomised scalars' decode is 4.5–12.4% of the wall | [measured] | 5.4 | `design/system.md` §4.2 = `bd_p2c.out` |
| 5.be | About 1.4–2.8 ns per (item, coded block, rise) for the decode alone, uncertain by a factor 2 and biased high; 3–10 ns all-in, uncertain by 3.3 and confounded | [model] | 5.4 | DESIGN-CLAIMS C5.1; the referee §4.1 |
| 5.bf | The dump test counts 5.60 rises per item of N at item 50% (5.73 at c = 8) | [measured] | 5.4 | RESULTS §4 |
| 5.bg | τ_byte ≈ 0.133 ns, τ_lvl ≈ 3.2 ns, a full vector ≈ 104 ns; by 256 B an item pays 11 block-rises, 15–110 ns, against about 34 ns of code decode | [model] | 5.4 | DESIGN-CLAIMS C5.1, C5.5; the referee §4.1, §7 |
| 5.bh | A level that codes a second block pays 15% on its random term (constant 6.931 against 7.963) | [computed] | 5.4 | DESIGN-CLAIMS C5.1 |
| 5.bi | More coded blocks at 56 B save time only below 0.3–1.1 ns a block-rise (three or four) or 0.7–3.3 ns (two at free rates); bytes save 0.2–2.9 B | [model] | 5.5 | DESIGN-CLAIMS C5.2 (`c5a.py`) |
| 5.bj | The model predicts a 6–26% fall in entrants to 96 B where the native trial measured 2% | [model] | 5.5 | DESIGN-CLAIMS C5.2 item 4; the referee §4.1 |
| 5.bk | The likely cause is the model's block norms; the index's block 0 is about 1.5 times heavier | [model] | 5.5 | DESIGN-CLAIMS C5.2 item 4, C3 (c) item 4 |
| 5.bl | Charging scalars per coded block: in time at most one coded block at the first level; in bytes a near-tie, three blocks winning by 3.6–5.9% at 1–1.5 B | [model] | 5.5 | DESIGN-CLAIMS C5.3 (`c5b.py`); `referee/rd_c5b_s.py`; the referee §4.2 |
| 5.bm | Charged 2.5 B a coded block, the later levels still code three, four and two blocks | [model] | 5.5 | DESIGN-CLAIMS C5.3 item 4 |
| 5.bn | Under Theorem 3.6.3 three blocks are 24% narrower but save time only below 0.5–1.5 ns; two blocks at about 1 and ¾ bit could pay | [model] | 5.5 | the referee §4.4 (`rd_c5c_r8.py`) |
| 5.bo | The candidate, one wider block at the same 24 B: −19 to −20% (−14% with dump-like norms), −22 to −26% under 3.6.2 at Ê = 0 | [model] | 5.6 | DESIGN-CLAIMS C5.3 item 2, C5.7 V1 (`c5e.py`); the referee §4.4 |
| 5.bp | Any change to the 56-byte level can save at most 31.5 B per item of N, 13% of the randomised bytes, at item 50% | [measured] | 5.6 | RESULTS §3.3, §4 (`step3.py`, `step3_levels.py`) |
| 5.bq | The candidate's predicted time gain is about 1 ns per item, 1.3% of the query, against ±5% timing noise | [model] | 5.6 | DESIGN-CLAIMS C5.7 |
| 5.br | The native trial of three coded blocks at 56 B cut entrants to 96 B by 2% and was 8–24% slower at 1M | [measured] | 5.6 | `research/native-prototype/REPORT_BOUNDS.md` Part 2, via DESIGN-CLAIMS C5.1 |
| 5.bs | Nested table-decodable codes keep 6–8%, the one-rate gains do not survive nesting, and no block at 56 B can use a one-rate sub-bit code | [measured] | 5.6 | `codes/REPORT.md`; the referee §6 item 1 |
| 5.bt | With the scalars charged: the ideal optimum codes one block at the first level; scalars are 5–25% of bytes but 8–52% of time; each level entered costs about 3.2 ns | [model] | 5.6 | DESIGN-CLAIMS C5.6; the referee §4.1, §7 |
| 5.bu | Going from 14 levels to 4 was faster at every cell for 3–11% more bytes | [measured] | 5.6 | `research/native-prototype/REPORT_RAND.md`, as read in DESIGN-CLAIMS C5.5 |
| 6.2.1 | E[Rec(V) \| I] = (1/k)Σ_V g_c for static policies | [proved, unrefereed] | 6.2 | `theory.md` §2.1 |
| 6.2.2 | Static recall is a 0/1 knapsack; density prefix bounds; Dantzig [cited, unchecked] | [proved, unrefereed] | 6.2 | `theory.md` §2.2 |
| 6.2.3 | Smith's rule minimises the area under the recall curve | [cited, unchecked] | 6.2 | `theory.md` §2.3 |
| 6.2.4 | A global threshold on g_c/w_c is optimal for mean recall at mean cost | [proved, unrefereed] | 6.2 | `theory.md` §2.4 |
| 6.a | Quake, LAET, DARTH are instances; min-sum set cover guarantees | [cited, unchecked] | 6.2 | `theory.md` §§2.4–2.5 |
| 6.2.5 | Weitzman's reservation index gives a cluster order μ_c + ψ_cσ_c | [cited, unchecked] | 6.2 | `theory.md` §2.5 |
| 6.3.1 | Exact Bayes index p_c = E[F̄_c(τ_k)], Σ n_c p_c = k (Editor's query 3) | [proved, unrefereed] | 6.3 | `theory.md` §3.1 |
| 6.b | Plug-in and smoothed approximations of (6.1) | [proved, unrefereed] | 6.3 | `theory.md` §3.1 |
| 6.3.2 | Under M3 the order is by ζ_c for every shape | [proved, unrefereed] | 6.3 | `theory.md` §3.2 |
| 6.3.3 | Cantelli count bound; Cantelli [cited, unchecked] | [proved, unrefereed] | 6.3 | `theory.md` §3.3 |
| 6.3.4 | No model, no guarantee from first and second moments | [proved, unrefereed] | 6.3 | `theory.md` §3.3 |
| 6.3.5 | Linear rules are tangents of the ζ-fan | [proved, unrefereed] | 6.3 | `theory.md` §3.4 |
| 6.4.1 | Adaptive beats static (0.85 vs 0.70) on an example | [proved, unrefereed] | 6.4 | `theory.md` §4.1 |
| 6.4.2 | Ceiling on adaptive policies; the gap's size is [sketch: gap named]; simulation [model] | [proved, unrefereed] | 6.4 | `theory.md` §4.2; `research/visit-order/theory/sim.py` |
| 6.5.1 | Margin identity and e^(−2δ) guarantee; sensitivity consequences | [proved, unrefereed] | 6.5 | `theory.md` §8, §5 |
| 6.c | H's α_H as shrinkage of σ̂_c; simulation [model] | [sketch: gap named] | 6.5 | `theory.md` §5, §11 |
| 6.6.1 | Invariance under q′ = bq + v | [proved, unrefereed] | 6.6 | `theory.md` §6.1 |
| 6.6.2 | O2 from O3 under (A1), (A2) | [proved, unrefereed] | 6.6 | `theory.md` §6.2 |
| 6.d | One ξ′ = 0.4 within 0.006 of the best on five datasets | [measured] | 6.6 | `theory.md` §6.2 (Editor's query 12) |
| 6.e | 1/n′ = qᵀΣ_c q/tr Σ_c; average is the participation ratio | [proved, unrefereed] | 6.6 | `theory.md` §7 |
| 6.f | ξ₀ = 0.5 and 0.1 correspond to n′ of 20–40 and ≈ n | [sketch: gap named] | 6.6 | `theory.md` §7 |
| 6.g | Replays: radius order fails on text; invariant orders recover; global stop beats fixed probes | [measured] | 6.7 | `README.md` Findings; `scripts/` |
| 6.h | Ablation, size factor, stress, self-correcting order, pooled estimate, heuristic stop | [measured] | 6.8 | `results/ablation/`, `results/order-rows/`, `region25-order/README.md`, `PLAN.md` |
| 6.i | Bruch, Krishnan and Nardini use the same order | [cited, unchecked] | 6.8 | arXiv 2405.12207, via `HANDOVER.md` |
| 6.j | Per-cluster visible centres: 0.63–1.02 of pooled rows | [measured] | 6.8 | `region25-order/README.md` |
| 6.ad | The within-cluster tail is near exponential (rate 1.97–2.77); an estimated tail is off 2–4× at the decision; no stop on expected misses read fewer rows than the built stop | [measured] | 6.9 | `CLAIMS.md` A2.3–A2.6 (`replay_np.py`) |
| 6.ae | Idealised replay: a fixed cluster count took 0.68–1.65 of the stop's rows at equal mean recall | [measured] | 6.9 | `CLAIMS.md` A2.6 items 1, 4; tables T7, T8 |
| 6.af | On the library's reader the pooled stop wins on LAION, yahoo, landmark and BioCLIP and under filters; the fixed count wins unfiltered on arxiv, iNaturalist, glove and SIFT | [measured] | 6.9 | `program/LOG-2026-11-21.md`; logs in `vexact-data/sc-study/out-fixed2/` |
| 6.10.1 | Group-opening plan optimal over closed sets | [proved, unrefereed] | 6.10 | `hierarchy/policy.md` §2.1 |
| 6.10.2 | Largest-index order has every plan as a prefix; area optimality [cited, unchecked] | [proved, unrefereed] | 6.10 | `hierarchy/policy.md` §2.2 |
| 6.10.3 | Expanding a cluster with n_c^vis·c_item ≤ o_c never pays | [proved, unrefereed] | 6.10 | `hierarchy/policy.md` |
| 6.10.4 | Log-error δ in values loses at most e^(−2δ) | [proved, unrefereed] | 6.10 | `hierarchy/policy.md` |
| 6.10.5 | Lazy heap takes the eager order's actions | [proved, unrefereed] | 6.10 | `hierarchy/policy.md` |
| 6.u | Policy replay refuted the specification in three places | [measured] | 6.10 | `hierarchy/policy_replay.md`; `hierarchy/policy.md` §11.1 |
| 6.10.6 | Shares are free of κ_q at τ_k; first-order error at τ* | [proved, unrefereed] | 6.10 | `hierarchy/policy.md` §11.2 |
| 6.10.7 | The plan on calibrated shares maximises expected recall at its cost; replay [measured], synthetic [model] | [proved, unrefereed] | 6.10 | `hierarchy/policy.md`; `hierarchy/theory/policy_check2.py` |
| 6.dd | Approximate reads at 1M: 23–64 MB a query | [measured] | 6.11 | `layered.md` §1 (replay B) |
| 6.de | Approximate law rows ∝ n̄^u·N^v; share depends on K; visible set as subsample | [measured] | 6.11 | `layered.md` §2 (`layered/scaling.py`) |
| 6.11.1 | MB per query at 100M and 1B | [model] | 6.11 | `layered.md` §8.1 (`layered/extrapolate.py`) |
| 6.k | Rule 1 is greedy recall per cost under a normal residual; one ψ within 0–17% | [model] | 6.12 | `hierarchy/layered.md` §4.1 |
| 6.12.1 | ρ_{g,ℓ}² = Σa_i²/(Σa_i)² | [model] | 6.12 | `hierarchy/layered.md` §4.2 |
| 6.l | Derived ρ within 2–5% (in distribution), 15% above on LAION text; BioCLIP-2 factor 0.4–0.5 | [measured] | 6.12 | `hierarchy/layered/explore.py`; `research/design-studies/annideas/REPORT.md` |
| 6.12.2 | Pass probability Φ((ψ − g√(1 − ϑ))/√ϑ) for a stage (Editor's query 6) | [model] | 6.12 | `hierarchy/layered.md` §4.3 |
| 6.m | The key explains 4–20%; a statistical width on it costs bytes | [measured] | 6.12 | `hierarchy/layered.md` §4.3 |
| 6.n | Statistical widths read 6–10× fewer MB unfiltered; recall and ψ effects | [measured] | 6.12 | `hierarchy/layered.md` §5 |
| 6.ag | The derived width is 1.29–2.04 times too narrow on iNaturalist and right within 6% on yahoo and LAION | [measured] | 6.13 | `rho_check.py`; `program/LOG-2026-11-21.md` |
| 6.ah | The mean of the ratio and the ratio of the means agree within 3% in A3's model | [model] | 6.13 | `referee/ref2_a41.txt` |
| 6.13.1 | (Δ·e_vec)/h = Δ̂·ê, a cosine; the derived ρ² replaces the cluster's error second moment by the profile's diagonal (A4.1) | [proved, refereed] | 6.13 | `CLAIMS.md` A4.1; `referee-2.md` §1 |
| 6.ai | When a cluster's own error directions carry the query's weight, actual over derived rises from 1.00 to 2.1–2.7 at 32 clusters a group | [model] | 6.13 | `CLAIMS.md` A4.2; `out/a4_model.txt` |
| 6.da | Where the derived width's error lies (iNaturalist 12 / 1 groups, medians of actual over predicted): derived 1.44 / 2.24 against the coding error; group's measured diagonal 1.15 / 1.52; cluster diagonal 1.15 / 1.47; mean error nothing; 16 σ_c directions 1.04 / 1.06, p90 to 1.13 | [measured] | 6.13 | `program/LOG-2026-11-21.md`, visit-order session (`sample-when-needed/decomp.txt`) |
| 6.db | A per-cluster ratio from corpus rows as queries, no sample, reads the fewest rows at 0.9 kept (iNaturalist 144 against 253 derived, 163 sampled; LAION 428 against 518, 741); errs wide by 1.18 on LAION's text queries; sampling some clusters is worse than either pure rule | [measured] | 6.13 | `program/LOG-2026-11-21.md`, visit-order session (`sample-when-needed/summary.txt`) |
| 6.dc | A width from the cluster's error second moment in the 16 directions of σ_c(q), no sample and no query set: 0.9 kept at ψ 4.1–4.8 on five indexes; rows 13–21% below the stored ratio's (free form 4–15% below); the diagonal-only form fails on iNaturalist | [measured] | 6.13 | `program/LOG-2026-11-21.md`, visit-order session (`sample-when-needed/w-rule-table.txt`); a replay, unfiltered, not timed |
| 6.aj | A row with s ≥ t is kept by a width Y iff e ≤ Y + (s − t) | [proved, refereed] | 6.14 | `CLAIMS.md` A4.3 item 1 |
| 6.ak | ψσ̂ keeps 0.790–0.824 of the true ten at ψ = 4; a neighbour's e/σ̂ follows its height (slope 0.92–1.24); 0.24–0.35 lie beyond 4σ̂ | [measured] | 6.14 | `pair_check.py` |
| 6.14.1 | Under a linear normal regression of e on s, E[e \| s] = ρ_es·z·σ̂ and the plain rule keeps a threshold row with probability Φ((ψ − ρ_es·ζ)/√(1 − ρ_es²)); slope at most 1 (Editor's query 26) | [proved, refereed] | 6.14 | `CLAIMS.md` A4.3; `referee-2.md` §2 |
| 6.al | The uncorrelated normal account of the loss (Model 6.12.2's model) on these data | [refuted] | 6.14 | `referee-2.md` §2 item 3 |
| 6.am | An uncentred slope through the origin is ρ_es + ē/(σ̂·z) | [proved, unrefereed] | 6.14 | `referee-2.md` §2 |
| 6.an | The rule (6.7): keep a row when â ≥ t̂ − (m·max(ζ_c, 0) + ψ0·√ϑ)·σ̂, with m = 1; fitted, not derived | [measured] | 6.15 | `program/LOG-2026-11-21.md`, last section |
| 6.ao | Under the law e = m·z·σ̂ + √ϑ·σ̂·g, the width keeps a threshold neighbour iff g ≤ ψ0 − (m − 1)·ζ/√ϑ | [proved, refereed] | 6.15 | `CLAIMS.md` A4.5 item 1; `referee-2.md` §4 |
| 6.ap | Over a whole cluster that law would give Var(e) ≈ (m² + ϑ)·σ̂² | [model] | 6.15 | `referee-2.md` §4 item 1 |
| 6.ar | Taking the height from the whole cluster cut iNaturalist's miss at ψ0 = 2 from 0.082 to 0.049 | [measured] | 6.15 | `width_checks.py --whole`; `program/LOG-2026-11-21.md` |
| 6.as | With every quantity from the sample the rule keeps 0.918–0.976 at ψ0 = 2; under in-cluster quarter cuts it reads up to 2.5 times the plain rule's rows | [measured] | 6.15 | `psi_eff.py`, `kappa_check.py` |
| 6.at | With the height from the whole cluster (shift mean(e)) it keeps 0.93–0.99 at ψ0 = 2 across 18 cases, within 0–5% of the best rows but +17% on LAION at 8 groups | [measured] | 6.15 | `width_checks.py --whole` (Editor's queries 17, 25) |
| 6.au | The plain rule at the same dial keeps 0.22–0.95 | [measured] | 6.15 | `program/LOG-2026-11-21.md` "answers to referee 2" |
| 6.av | The sample form reads about 0–4% fewer rows than a re-dialled plain rule on three indexes, 0–15% on LAION | [computed] | 6.15 | `referee-2.md` §4 |
| 6.bh | The scatter's 99.9th percentile is 4.6–7.5 and it widens with height | [measured] | 6.15 | `program/LOG-2026-11-21.md` "The level width under filters" |
| 6.bi | A slope that varies between pairs widens the pooled scatter; the coefficient of ζ for one meaning of ψ0 is an upper quantile of the slopes | [model] | 6.15 | `referee-2.md` §4 item 2 |
| 6.16.1 | The law of e given (s, Vis) equals that given s iff P(Vis \| s, e) does not depend on e | [proved, unrefereed] | 6.16 | `referee-2.md` §6 |
| 6.aw | The whole-cluster height is invariant for filters on score, random sets and whole-cluster sets; synthetic laws agree to two decimals [model] | [proved, unrefereed] | 6.16 | `referee-2.md` §6; `ref2_filter.txt` |
| 6.ax | It fails for filters correlated with the error at a given score; a correlated quarter cut moved E[e \| s] by ±0.73σ̂ | [model] | 6.16 | `referee-2.md` §6; `ref2_filter.txt` |
| 6.az | The shift to add is the sample's mean of e − m·σ̂·(s − μ_c)/σ_c | [model] | 6.16 | `referee-2.md` §6 |
| 6.ba | Under a quarter cut on score σ̂ from the visible sample is 13–21% too narrow | [model] | 6.16 | `referee-2.md` §6 item 2 |
| 6.bb | Below the mean a width with a negative height at the bulk's slope should read fewer rows at the same kept share | [model] | 6.16 | `referee-2.md` §6 item 4 |
| 6.bk | The sample form's error variance ν² (the referee's repaired formula, not re-read); kept 0.954 at ζ = 3, 32 rows | [model] | 6.17 | `referee-2.md` §5; `ref2_a45.txt` |
| 6.bl | The track's formula for ν² as written | [refuted] | 6.17 | `referee-2.md` §5 |
| 6.bm | 64 sampled rows are enough and 32 marginal for far clusters | [computed] | 6.17 | `CLAIMS.md` A4.7 |
| 6.17.1 | At a fully coded randomised level, E_ω[â_R] = s, E_ω[(â_R − â)²] = e² + v_R, E_ω[(â_R − â)·â_R] = e·s + v_R (A4.7) | [proved, refereed] | 6.17 | `CLAIMS.md` A4.7; `referee-2.md` §5; `ref2_a47.txt` |
| 6.bn | The sample must be larger by 1 + 2v_R/σ̂² + v_R²/σ̂⁴ for normal errors: 1.2 or 1.6 times | [proved, refereed] | 6.17 | `CLAIMS.md` A4.7 |
| 6.bo | An uncoded block, or an upper bound used for v_R, biases σ̂² and σ_c² low, the unsafe side | [model] | 6.17 | `referee-2.md` §5 |
| 6.bp | A sample read at the first fully coded randomised level estimates σ̂, μ_c, σ_c within 2–6%, at about 10 kB against 256 kB | [measured] | 6.17 | `rand_sample.py`; `program/LOG-2026-11-21.md` |
| 6.ct | With ψ0 = ψ the sampled width is too wide: time to recall 1.25–1.78 times the derived-ρ build on LAION, yahoo, BioCLIP; 0.57–0.88 on iNaturalist | [measured] | 6.18 | `program/LOG-2026-11-21.md`, visit-order session |
| 6.cu | The stop's ψ is roughly a quantile of the threshold's height in the neighbours' home clusters (median 2.8–3.6 spreads); (6.7) already pays for the height | [model] | 6.18 | `program/approximate/DIAL.md`; `program/approximate/referee/referee-3.md` |
| 6.cv | Cost-optimal split of misses between stop and levels: equal risk per row declined, with κ = c₁/(c₀ + c₁φ); equal risk per neighbour would need κ near 80 | [model] | 6.18 | `program/approximate/DIAL.md`; `program/approximate/referee/referee-3.md` |
| 6.cx | The levels' dial must rise with ψ (0.72–0.85 per unit in replay); a constant caps LAION's recall at 0.970 / 0.989 for ψ0 = 2 / 3 | [model] | 6.18 | `program/approximate/DIAL.md`; `program/approximate/referee/referee-3.md` |
| 6.cy | Fixed ψ0 = 3: time over the earlier build 0.84/0.59/0.56 iNaturalist, 0.93/1.06/1.31 yahoo, 1.44/1.77/– LAION; LAION rows past the levels 15,304 → 5,699 | [measured] | 6.18 | `program/LOG-2026-11-21.md`, visit-order session |
| 6.cz | Offset dial ψ0 = max(0, ψ − 1.5) timed: within 7% of ψ0 = 3 at recall 0.9 / 0.95, reaches 0.99 where the constant does not; over the derived-ρ build 1.39/1.70/2.10 LAION, 1.31/1.47/1.76 yahoo, 1.03/0.99/1.14 arxiv, 0.86/0.62/0.60 iNaturalist | [measured] | 6.18 | `program/LOG-2026-11-21.md`, visit-order session |
| 6.19.1 | Tree law in model T: beam size B_j; OV remark [cited, unchecked] | [proved, unrefereed] | 6.19 | `hierarchy/theory.md` §2.3 |
| 6.o | Tree law within 25% at groups, optimistic 1.5–13× below clusters; middle level 3.6–10× fewer centres | [measured] | 6.19 | `hierarchy/theory/hier.py` |
| 6.20.1 | Model T on a regular tree is Derrida's generalised random energy model; its binary refinement is the continuous model with profile Π; they agree in path laws, counts and hull, differ in x_* and the floor (A1.1) | [proved, unrefereed] | 6.20 | `program/approximate/CLAIMS.md` A1.1; `referee/referee-1.md` A1.1 |
| 6.bz | The generalised random energy model is Derrida's | [cited, unchecked] | 6.20 | from memory, and as Addario-Berry and Maillard describe it |
| 6.ca | Nodes valued as the mean of their rows make siblings correlated −1/(F − 1), which the track's tests do not test | [proved, unrefereed] | 6.20 | `referee-1.md` A1.1 item 5 |
| 6.20.2 | The leaf floor at a fixed level: E\|𝒬\| ≥ K_D·P(A_{D−1} > θ_r), attained by a threshold on the parent's value (A1.2) | [proved, unrefereed] | 6.20 | `CLAIMS.md` A1.2; `referee-1.md` A1.2 |
| 6.cb | The floor holds for any tree shape and side information, so it bounds the rows any hierarchy reads, and one level lower the stored vectors read | [proved, unrefereed] | 6.20 | `referee-1.md` A1.2; `CLAIMS.md` A1.2 remarks |
| 6.cc | No leaf-query rule in 12,000 trees beat the floor; the two built to sit on it were within 0.05 targets | [model] | 6.20 | `referee/ref1_a12.txt` |
| 6.20.3 | The leaf floor for the k best, (6.9) (A1.2b, the referee's) | [proved, unrefereed] | 6.20 | `CLAIMS.md` A1.2b; `referee-1.md` A1.2 remark (i) |
| 6.cd | With a few hundred parents the floor for the k best is 1.05–3.1 times B_leaf, because τ_k does not concentrate; the static optimum lies 1–4% above | [computed] | 6.20 | `referee/ref1_a12c.py`; `ref1_a12.txt`; `scripts/topk_model.py check` |
| 6.ce | On the three suite fits the static optimum is 1.19–1.88 times B_leaf(0.9) | [computed] | 6.20 | `out/topk_model_fits.txt` |
| 6.cq | The cost exponent above x_* (Addario-Berry and Maillard's open question 2, formula (5.1)) | [conjecture] | 6.20 | arXiv:1810.05129 |
| 6.cr | Pemantle 2009: a fraction 1 − ε of the best level costs N·exp(Θ(ε^(−1/2))) | [cited, unchecked] | 6.20 | abstract via a search summary; Ho and Maillard, arXiv:2107.11465 |
| 6.21.1 | σ_g(q)² = qᵀC_g q + mean_c σ_c(q)² | [proved, unrefereed] | 6.21 | `hierarchy/theory.md` (3.1) |
| 6.21.2 | Expand-or-scan values V_g(λ) give the optimal adaptive tree policy under (S1), (S2) | [proved, unrefereed] | 6.21 | `hierarchy/theory.md` §3.2 |
| 6.p | Branching-bandit index [cited, unchecked]; DP agreement on 300 instances | [model] | 6.21 | `hierarchy/theory.md` §3.2 |
| 6.21.3 | Never expand a sparse node | [proved, unrefereed] | 6.21 | `hierarchy/theory.md` §3.2 |
| 6.q | Total-variance key cuts parents expanded 15–25% | [measured] | 6.21 | `hierarchy/theory.md` |
| 6.r | Best ψ does not depend on the unit's size | [model] | 6.22 | `hierarchy/theory.md` §3.4 |
| 6.s | Sub-clusters in rows 2.1–3.8×; in time only with contiguous layout; leaf design [model] | [measured] | 6.23 | `hierarchy/theory.md` §4.1; `subclusters.md`; `hierarchy/layered.md` §§8.6–8.7 |
| 6.t | Groups do not prune; savings around setup [model]; κ 0.7–1.1 | [measured] | 6.24 | `hierarchy/theory.md` §2.4; `groups-setup.md`; `hierarchy/layered.md` §0, §8.7 |
| 6.v | Approximate threshold queries: three simplifications | [proved, unrefereed] | 6.25 | `hierarchy/theory.md` §6.1 |
| 6.w | Threshold orders, sub-clusters, the library's threshold query timings; the share fix checked in simulation only | [measured] | 6.25 | `hierarchy/theory.md` §6.2; `hierarchy/policy.md` §11.3; `PLAN.md` |
| 6.dg | Rule (6.7) and the width W apply at a fixed threshold, the height right from the first cluster read; Lemma 6.16.1 unchanged | [model] | 6.26 | the PI |
| 6.dh | A statistical width removes work on non-matches only; under a constant-hazard tail the bands of width b hold about \|S(t)\|(e^(χb) − 1) rows below t and \|S(t)\|(1 − e^(−χb)) above, so at the fine levels the gain is at most about half | [model] | 6.26 | the PI |
| 6.di | The sampled width's fixed cost per cluster grows with the clusters read; the build-time ratio or W suit threshold queries | [model] | 6.26 | the PI, from §6.18 |
| 6.dj | One price across clusters and levels is the optimum for threshold queries ((S1) and (S2) of 6.21.2 hold); k-NN's fitted offset 1.5 does not carry over [model] | [proved, unrefereed] | 6.26 | the PI, a reading of Theorem 6.21.2 |
| 6.dk | Theorem 6.20.2 is the threshold case and the static rule attains it; 6.20.3's floor is not attained (no algorithm knows τ_k) and lies above B_leaf because τ_k does not concentrate; in every cell of 6.20.3's table a threshold query reads fewer leaves than that floor [computed] | [proved, unrefereed] | 6.26 | the PI, from 6.20.2 and 6.20.3 |
| 6.dl | The stop on expected misses stays unusable for threshold queries: by A2.2 a stop valid for every shape needs about a tenth as many pooled rows as unread rows per expected miss (one-shot decision; the sequential form a sketch) | [proved, unrefereed] | 6.26 | the PI, from §6.9 |
| 6.dm | With no pooled shift, in-cluster bottom sets cost the threshold query reads and top sets recall; per-cluster visible centres fix both | [model] | 6.26 | the PI |
| 6.dn | Indexes tuned to an average recall of 0.99 left 5.0–19.2% of in-distribution and 51.4–99.6% of out-of-distribution queries below 0.99 at k = 100 | [cited] | 6.26 | PQR-Search (arXiv:2611.07579) §1, §2.1 |
| 6.do | Approximate range search on graph indices is heuristic, 67–99% of its benchmark queries empty (Manohar, Kim and Blelloch); conformal control is over the query distribution (ConANN, [cited, unchecked]); no range method found orders clusters by a spread at the true threshold | [cited] | 6.26 | `program/library/range-search.md` |
| 6.x | Random visible sets thin each cluster with the same table | [model] | 6.27 | `hierarchy/policy.md` §4.1 |
| 6.y | Random visible set as a subsample; correlated sets read 35–48% | [measured] | 6.27 | `hierarchy/layered.md` §0; `hierarchy/theory.md` §7.1 |
| 6.z | Shares cancel common miscalibration (by 6.10.6); drift measured | [proved, unrefereed] | 6.27 | `hierarchy/policy.md` §11.3 |
| 6.cs | A SOAR second assignment read 12–15% fewer items at the same recall and was no faster (glove 863 against 922 queries a second) | [measured] | 6.28 | `research/early-benchmarks/ann-benchmarks/REPORT.md` "What the numbers say" item (c) |
| 6.aa | A sub-centre as a 20-byte coded row would not rank sub-centres | [conjecture] | Open | `hierarchy/theory.md` §5.2 |
| 6.df | N^v is the best exponent of a centre-keyed hierarchy on these data (Editor's query 29) | [measured] | Open | `layered.md` §0, §2 |
| 8.a | Block norms cut the text half-width by 10% or more only with J ≥ 8, and from J = 4 cost more bytes than they save; the mixed basis cuts text 21–33% and costs items 6–19%; 0 violations | [measured] | 8.1 | `stage0-block-norms/REPORT.md` "Verdict", "The numbers that decide it" |
| 8.b | The best diagonal weighting per (query, item) pair sits at about 0.6 of the single norm for every kind of query | [measured] | 8.1 | `stage0-block-norms/REPORT.md` "What it shows" |
| 8.c | The built code sits 1.31–1.77 times above the cap bound in tan (the bound is 3.bi, 5.ah); 1.31–1.42 where the variance sits, none of it nesting | [measured] | 8.2 | `codes/built.py`; `codes/REPORT.md` "Where the built code stands" |
| 8.d | At one rate, codes with today's decode gain 13–16% of width at 2 bits, 12% at 4 and 15–17% below one bit; E8 7–10%, D4 4–6% | [measured] | 8.2 | `codes/REPORT.md` "Verdict"; `codes/NOTEBOOK.md` entry 8 |
| 8.e | Nested: residual stages lose (1.945 times built tan at the 7-bit rise), a trellis-coded last plane gains nothing, E8 loses 1–10% | [measured] | 8.2 | `codes/NOTEBOOK.md` entry 7 |
| 8.f | Under the phased trellis κ and tan φ keep their meaning and today's tables fit as well (500 items) | [measured] | 8.2 | `codes/NOTEBOOK.md` entry 9 |
| 8.g | The nesting loss: a table-additive trellis keeps 6–8% of the 13–16% it gains at one rate (as 5.bs), E8 nothing; each further 1% at the 2-bit rise costs about 3% at the 1-bit rise | [measured] | 8.2 | `codes/REPORT.md` "Verdict" item 2 |
| 8.h | The best package narrows the last level 8.2% (6.6% with a 16-state encoder), below the 10% bar; as built about 7% fewer full-vector reads, 3% of bytes (as 5.ba), 1% of time (estimates) | [model] | 8.2 | `codes/REPORT.md` "Verdict", "What it would be worth, as built"; `codes/NOTEBOOK.md` entry 10 |
| 8.i | 24 encoder scales in place of six narrow the 6- and 7-bit rises by 6–8% | [measured] | 8.2 | `codes/exp_encoder.py`; `codes/REPORT.md` "Verdict" item 1 |
| 8.j | That change is worth about one point of the last level's width (an estimate) | [model] | 8.2 | `LOG-2026-11-21.md` "Needs the machine"; `codes/NOTEBOOK.md` entry 10 |
| 8.k | A block whose last rise is its only rise can use the one-rate codes; the 16-word codebook below one bit is the cheapest | [measured] | 8.2 | `codes/REPORT.md` "Verdict" item 3; `codes/NOTEBOOK.md` entry 4 |
| 8.l | The corrected stop bound with an estimated tail uses κ_σ = M_σ/M̂_σ (median 27, 90th percentile 300 in the referee's run [model]) | [proved, unrefereed] | 8.3 | `approximate/CLAIMS.md` A2.1 |
| 8.m | Two steps of A2.2's first proof (a shape chosen after the sample, a false independence) | [refuted] | 8.3 | `approximate/CLAIMS.md` A2.2; `approximate/referee/referee-1.md` |
| 8.n | With 1,300–4,000 pooled rows the prediction is off by a factor 2.2–4.0 at the decision | [measured] | 8.3 | `approximate/CLAIMS.md` A2.3 |
| 8.o | One shape over-predicts at τ_k by 2.2–2.5 times, the first clusters over-predict the rest by 1.7–3.1 times, and the stop selects its own low estimates | [measured] | 8.3 | `approximate/CLAIMS.md` A2.5 |
| 8.p | The stops on expected misses read 0.87–3.01 times the built stop's rows; at a nominal 0.9 the delivered mean recall is 0.65–0.99 | [measured] | 8.3 | `approximate/CLAIMS.md` A2.6 |
| 8.q | The per-query spread: ρ_ℓ(q, c)² = E_ω[a]/‖a‖₁ exactly for a fixed offset, returning (6.6) on average | [proved, unrefereed] | 8.3 | `approximate/CLAIMS.md` A3.1 |
| 8.r | It removes 8.5 of the 13.5 points of excess on LAION text at 16 B and changes in-distribution widths by under 1% | [computed] | 8.3 | `approximate/CLAIMS.md` A3.3 (a stand-in allocation) |
| 8.s | The harness test will not overturn A2.6's ranking (A2.8) | [conjecture] | 8.3 | `approximate/CLAIMS.md` A2.8; `approximate/REPLAY-SPEC.md` |
| 8.t | The coding cost of a Gaussian cell is at least D_λ = Σᵢ φ(λ²γᵢ), with D_λ/λ → F and a log-determinant at high price | [proved, unrefereed] | 8.4 | `partition/CLAIMS.md` P1.1, P1.2 |
| 8.u | In a two-segment example the partition k-means prefers costs 2.00 bits a row more at w = 0.05 | [model] | 8.4 | `partition/CLAIMS.md` P1.3 |
| 8.v | Within a group, k-means in the group's metric is coding-optimal | [refuted] | 8.4 | `partition/referee/referee-1.md` P1.4 |
| 8.w | The mismatch of k-means and coding cost appears wherever a covariance is formed | [model] | 8.4 | `partition/CLAIMS.md` P1.4, S.1 |
| 8.x | The sorted range counts the keys' low tail, whose sum spherical k-means ascends; the approximate order is served by a trace in the queries' metric | [proved, unrefereed] | 8.4 | `partition/CLAIMS.md` P1.6, P1.7 |
| 8.y | The built fit leaves 4.4% of rows away from their best centre | [measured] | 8.4 | `partition/experiment/RESULTS.md` item 1 |
| 8.z | Partition experiment: no alternative clears twice the seed spread (B ≤ 2.5% of S1b, C16 2.4%); balanced k-means trades decisions for layout; the neighbour-graph partition was not run | [measured] | 8.4 | `partition/experiment/RESULTS.md` "Summary table", "Drop rules" |
| 8.aa | The built grouping is worth 16% of S1d and 22% of bytes against one basis; a random grouping keeps a quarter; a basis per cell is 10% narrower still | [measured] | 8.4 | `partition/experiment/RESULTS.md` item 3 |
| 8.ab | Fewer bases cost bytes: 3–7% from 64 groups to 31 and 6–10% per halving from 62 to 7 at 1M | [measured] | 8.4 | `research/native-prototype/REPORT_CLUSTERSIZE.md`; `partition/CLAIMS.md` P2.5 |
| 8.ac | The bases cost 37.7 B a row at G = 64 | [computed] | 8.4 | `partition/CLAIMS.md` P2.5 |
| 8.ad | Log-determinant coding length for segmentation (Ma et al.); coding-optimal partitions beating k-means (Archer and Leen); neighbour-graph partitions (Dong et al.) | [cited] | 8.4 | `library/partition.md` verdicts 1.6, 3.6, 6.1 |
| 8.ae | The entropy-constrained encoder rule (Chou, Lookabaugh and Gray) | [cited, unchecked] | 8.4 | `library/partition.md` |
| 8.af | Pair-uniformity is strictly weaker than Haar (H2) | [proved, unrefereed] | 8.5 | `rotations/CLAIMS.md` H2 |
| 8.ag | A2 as the reason to reject sign–Hadamard products (see 3.av) | [refuted] | 8.5 | `rotations/referee/referee-1.md` "A2" |
| 8.ah | One sign–Hadamard round fails outright, 16 sd at n_b = 256 with probability ½ per side (B1) | [proved, unrefereed] | 8.5 | `rotations/CLAIMS.md` B1; rebuilt by the referee |
| 8.ai | Two to four rounds exceed the budget 2^(−60.8) on subgroup-constant inputs: 2^(−19.1) to 2^(−58.5) at 256, down to 2^(−31.9) at 1,024 | [computed] | 8.5 | `referee-1.md` (B4 recomputed) |
| 8.aj | "At blocks of 64 and below the construction does not reach the constant" | [refuted] | 8.5 | `referee-1.md` "Addendum to B4" |
| 8.ak | Sign–Hadamard rounds fail at blocks of 64 and 128 too, for one to four rounds | [computed] | 8.5 | `referee-1.md` "Addendum to B4" |
| 8.al | Incoherence does not rescue them (B5) | [sketch: gap named] | 8.5 | `rotations/CLAIMS.md` B5 |
| 8.am | An incoherence assumption with constant 4/√n_b, at 256 for two and three rounds | [refuted] | 8.5 | `referee-1.md` |
| 8.an | A seed of 128 bits for N ≥ 2³³ (C2) (see 3.ax) | [refuted] | 8.5 | `referee-1.md` "C2" |
| 8.ao | Butterflies: for y = e₀, Δ = e₁ and any codebook, \|Δ·E\| is a function of z alone and its sign a fair coin (D2, repaired) | [proved, unrefereed] | 8.5 | `rotations/CLAIMS.md` D2; `referee-1.md` "D1 to D4" |
| 8.ap | That error's rms is 3.7–4.1 sd at n_b = 256, and it exceeds 7.8 sd on 20–37% of draws at 1,024 | [computed] | 8.5 | `rotations/CLAIMS.md` D4 |
| 8.aq | A random-pair Kac walk needs at least 21.4·n_b steps to be within 2.5·10⁻¹⁹ of uniform | [proved, unrefereed] | 8.5 | `rotations/CLAIMS.md` D1 |
| 8.ar | No density-ratio bound for Kac walks | [sketch: gap named] | 8.5 | `rotations/CLAIMS.md` D3 |
| 8.as | Under Haar measure on a closed subgroup the error given z is invariant under y's stabiliser, so fewer stored numbers cost more scalars or deterministic terms (H1) | [proved, unrefereed] | 8.5 | `rotations/CLAIMS.md` H1 |
| 8.at | The Kronecker row of H1 for unequal factors | [refuted] | 8.5 | `referee-1.md` |
| 8.au | Unitary and symplectic forms keep the law in n_b − 2 or n_b − 4 dimensions at the price of a second scalar (H4) | [proved, unrefereed] | 8.5 | `rotations/CLAIMS.md` H4 |
| 8.av | The unitary form's deterministic term is 10% of c·sd on average and 21% at the ninth decile (n_b = 64) | [computed] | 8.5 | `rotations/CLAIMS.md` H4 |
| 8.aw | Independent Haar rotations on sub-blocks keep the law (F1–F5) | [proved, unrefereed] | 8.5 | `rotations/CLAIMS.md` F1–F5 |
| 8.ax | With one κ per block a radial term widens the bound 12–20% at two sub-blocks | [computed] | 8.5 | `rotations/CLAIMS.md` F; reproduced by the referee |
| 8.ay | No ensemble with o(n²) parameters is uniform on pairs (H6) | [conjecture] | 8.5 | `rotations/CLAIMS.md` H6 |
| 8.az | A shared subtractive dither gives independent uniform errors depending on the item through s alone: Δ·E = s·Σ_p Δ_p·2^(−d_p)·V_p (G1) | [proved, unrefereed] | 8.6 | `rotations/CLAIMS.md` G1; `referee-1.md` "G1 to G10" |
| 8.ba | The sub-Gaussian constant 9.256 at N = 10⁹ is valid for every weight vector (G5) | [proved, unrefereed] | 8.6 | `rotations/CLAIMS.md` G5 |
| 8.bb | A Rademacher bound gives 9.040 (G5a) | [cited, unchecked] | 8.6 | `rotations/CLAIMS.md` G5a |
| 8.bc | The worst case is 8.896 (G5a) | [conjecture] | 8.6 | `rotations/CLAIMS.md` G5a |
| 8.bd | These are 4.8%, 2.4% and 0.7% above today's 8.830 | [computed] | 8.6 | `rotations/CLAIMS.md` G5; reproduced by the referee |
| 8.be | One step and one norm per block, 8 bytes for four blocks against 15 to 20.5 (G6) | [proved, unrefereed] | 8.6 | `rotations/CLAIMS.md` G6 |
| 8.bf | Nested from one bit the dither's spread is 2.0–2.65 times today's at every depth, 1.0–1.4 bits a position lost | [computed] | 8.6 | `rotations/g_dither.py`; `rotations/CLAIMS.md` G7 |
| 8.bg | A dither over a lattice cell in 8 to 24 dimensions would halve the crest factor (G10) | [conjecture] | 8.6 | `rotations/CLAIMS.md` G10 |
| 8.bh | Against F2 with the head as S a code reaches 1.0023, the ratio falling roughly in inverse proportion to the tail's length; the floor is close to tight for a short head and a long norm-coded tail (the 1.0026 against F1 is 2.x) | [computed] | 8.8 | `stage0-floor-check/RESULTS.md` "Verdicts" and appendix |
| 8.cx | With the tail known, the stop on expected misses bounds mean recall; in the model at r = 0.9, 7% (normal) and 23% (Student-t) of queries fall below r [model] | [proved, unrefereed] | 8.9 | `program/approximate/CLAIMS.md` A2.1; `referee/ref1_a2.py` |
| 8.cy | A stop fed by the pooled sample and valid for every shape needs about a tenth as many pooled rows as rows unread (one-shot; sequential form a sketch) | [proved, unrefereed] | 8.9 | `CLAIMS.md` A2.2 |
| 8.cz | The shared-component model (A4.4) gives a median e/σ̂ of 0.67–0.80 where 0.89–1.21 was measured, and a negative intercept; a gap by the referee's verdict | [model] | 8.9 | `CLAIMS.md` A4.4; `referee-2.md` §3; `ref2_a44.txt` |
| 8.da | Adding mean(e) to the midpoint counts the height twice (A4.9 item 1) | [refuted] | 8.9 | `referee-2.md` §6 item 3 |
| 8.db | "A visible set needs no separate treatment" (A4.7) and "take every quantity from the visible sample" (A4.9 item 1), for filters that cut a cluster on score | [refuted] | 8.9 | `referee-2.md` §5, §7 |
| 8.dc | The sample form's recorded misses at ψ0 = 2 / 3: 0.024–0.082 / 0.008–0.028 | [measured] | 8.9 | visit-order session record |
| 8.dd | ψ0 means about 1 − ½·exp(−√2·ψ0), from a Laplace scatter's chance at the threshold | [refuted] | 8.9 | `referee-2.md` §4 item 2 |
| 8.de | With the slack counted a Laplace scatter misses 0.012–0.049 at ψ0 = 2 and 0.003–0.012 at 3 | [model] | 8.9 | `ref2_a45.txt` |
| 8.df | Sampled statistics add a factor 1.2–1.3, and the recorded misses are 1.3–3.8 times a Laplace scatter's: the tail is heavier | [computed] | 8.9 | `out/a4_width_noise.txt`; `referee-2.md` §4 item 2 |
| 8.bj | A recall of 0.999 a level needs ψ0 near 4.4 (A4.8) | [refuted] | 8.9 | `referee-2.md` §4 item 2, §7 |
| 8.bq | The slope far up is √(PR(left)/PR(var)) (A4.4 item 2), except when every coordinate is wholly coded or left out | [refuted] | 8.9 | `referee-2.md` §3 |
| 8.br | The repaired slope far up, (Σdist_i/Σvar_i)·√(Σvar_i²/Σdist_i·var_i) | [model] | 8.9 | `referee-2.md` §3 |
| 8.bs | The efficient rule and the stable-dial rule are the same rule (A4.5 item 3) | [refuted] | 8.9 | `referee-2.md` §4 item 3 |
| 8.bt | The two rules agree within a cluster, not at one price across clusters; with the constant a threshold row is kept with probability 0.46–0.49 / 0.82–0.84 / 0.97–0.98 at ψ0 = 0 / 1 / 2 | [model] | 8.9 | `referee-2.md` §4; `ref2_a44.txt`; `ref2_a45b.txt` |
| 8.bu | Under the track's model the kept share is P(g ≤ ψ0) on every index (A4.5 item 5) | [refuted] | 8.9 | `referee-2.md` §4 item 5 |
| 8.bv | The ψ0 needed for 0.9 kept ranges from −0.91 to 0.71 over settings; one meaning needs the width κ_Δ·(t − μ_c) + c0 + ψ0·s_res | [model] | 8.9 | `out/a4_resemble.txt`; `referee-2.md` §4 item 5 |
| 8.bw | Independent heavy tails cannot reach ϑ above about 0.8 | [refuted] | 8.9 | `referee-2.md` §3 |
| 8.bx | Cov(â, e) > 0; the slope of score on midpoint is 1.04–1.09; the plain rule is 7–18% worse than κ = 1 − ϑ on LAION | [measured] | 8.9 | `referee-2.md` §3 |
| 8.by | "A width one scatter too wide is 1.6 to 2 times the rows" (A4.9), understated; it is 1.8–2.8 [computed] | [refuted] | 8.9 | `referee-2.md` §7 |
| 8.cw | The derived formula ψ0 = max(0, ψ − ū − s̄ + (1/√2)·ln(1/(κφ̂))) has nothing fitted | [refuted] | 8.9 | `program/approximate/referee/referee-3.md` §4 |
| 8.cf | Addario-Berry–Maillard Theorem 1.1: easy below x_*, exponential above, for a continuous random energy model | [cited] | 8.9 | arXiv:1810.05129 |
| 8.cg | The ground state x_s, after Bovier and Kurkova | [cited, unchecked] | 8.9 | through Addario-Berry and Maillard |
| 8.ch | The hardness theorem applied to model T, so that a non-concave profile costs every hierarchy exponentially many reads | [refuted] | 8.9 | `referee-1.md` A1.1 item 2 |
| 8.ci | For the index's tree the beam's count (6.8) bounds the read from above | [model] | 8.9 | `CLAIMS.md` A1.6 |
| 8.cj | On yahoo, LAION text and glove the profile is not concave, the last segment steepest | [measured] | 8.9 | `CLAIMS.md` A1.7 item 1 (`replay_np.py`) |
| 8.ck | A margin of 2.5–5% read from the hull sum | [refuted] | 8.9 | `referee-1.md` A1.5 item 4 |
| 8.cl | The realised level of the best L leaves moves from 0.90 to 1.00 of the expected, so the hull sum predicts to about 0.05 | [model] | 8.9 | `ref1_a14_a15.txt` part C |
| 8.cm | Model T's split is Bovier and Kurkova's weak and strong correlation regimes | [refuted] | 8.9 | `referee-1.md` A1.5 item 3 |
| 8.cn | Leaves of about 125 rows bring the row term down to the centres' term | [refuted] | 8.9 | `referee-1.md` A1.4 item 5 |
| 8.co | By count the row term is the largest in all twelve designs, by 20–100 times | [computed] | 8.9 | `ref1_a14_a15.txt` part B |
| 8.cp | The static optimum falls 2.1–2.4 times to 125-row leaves and 1.4–2.1 times more to 31-row leaves, against measured 2.7–4.1 and 2.3–2.5 | [model] | 8.9 | `CLAIMS.md` A1.9 |

## Counts by main tag

| Tag | Rows |
|---|---|
| [proved, refereed] | 88 |
| [proved, unrefereed] | 137 |
| [sketch: gap named] | 17 |
| [conjecture] | 16 |
| [refuted] | 33 |
| [measured] | 141 |
| [computed] | 50 |
| [model] | 114 |
| [cited] | 10 |
| [cited, unchecked] | 15 |
| total | 621 |

| Chapter | Rows |
|---|---|
| 1 | 103 |
| 2 | 59 |
| 3 | 165 |
| 4 | 38 |
| 5 | 41 |
| 6 | 124 |
| 8 | 91 |
| total | 621 |

Rows are claims as the chapters group them, so a measured row often holds several figures, and a row's secondary tags
(a [conjecture] inside a [measured] row, for example) are not counted. Six results and one measurement appear in two
chapters (1.7.4 (d) = 4.4.1, 1.8.1 = 2.5.1, 1.8.2 = 2.5.2, 1.8.3 = 2.5.3, 2.5.4 = 4.2.2, 2.7.1 = 4.1.1, and 2.l = 4.i), and each appearance
has its own row; so do the cap bound of `codes/REPORT.md` (3.bi, 5.ah) and the nesting figure 6 to 8% (5.bs, inside
8.g). Conjecture 2.9.1 and Theorem 2.3.6 are one statement within chapter 2, and each has its own row. The letters 2.x to
2.ad follow 2.w although section 2.3 comes before sections 2.4 to 2.10, and the letters added in chapters 1, 3, 4, 5 and
6 follow each chapter's last letter in the same way, so that no earlier letter changes. When the chapters were
reordered and renumbered on 24 November 2026, each numbered result's row took the result's new number, and each lettered
row kept its letter under the number of the chapter it now sits in. So chapter 5's rows, which were chapter 4's §4.9,
begin at 5.ag; a row that moved into chapter 6 or 8 and found its letter taken there continues that chapter's sequence
(6.dd to 6.df, 8.cx to 8.df); the two remarks keep the number of the result they follow (2.1.1R, 2.9.4′); and R9 and R10
of chapter 3 are 3.17.1 and 3.8.8. The rows of chapter 3's §3.19 and chapter 6's §6.26, written on 21 November 2026
on the branch `research/theory-program` as 3.51, 3.ca to 3.cg and 5.dd to 5.dl, entered on 25 November 2026 as 3.19.1,
3.cf to 3.cl and 6.dg to 6.do, since 3.ca to 3.ce and 6.dd to 6.df were taken; the rows of the sections they displaced
took those sections' new numbers (3.20, 6.27, 6.28). Chapter 8's sections 8.7 and most of 8.3 restate rows of chapters 3, 5 and 6 and of
its own §8.9 (3.17.1, 3.17.3, 3.15.1 to 3.15.3, 3.bc, 3.bd, 5.bi to 5.bl, 6.ad to 6.af, 8.cx and 8.cy) and add no row of
their own beyond those listed. Its §8.9 holds the statements of chapter 6's approximate track that a referee refuted or
the track withdrew, with the figures stated beside them; their rows moved there from chapter 6, which keeps the rows of
what each statement leaves.

## Tags outside the scheme

No row and no secondary tag of chapters 1 to 6 and 8 now carries a tag outside the scheme. The 31 rows that did were
mapped to the weakest README tag that fits, with the qualifier moved into the chapter's sentence in words:

- [measured, simulation] (3.ao, 3.ap, 3.ar, 3.ay, 3.ba, 3.bf, 3.bk, 3.bl, 3.bm, 3.bn, 3.br, 3.bu) became [model], since
  README's [measured] is on real data; each sentence says the figures are by simulation and names the script.
- [proved by example; measured] (3.j) became [model]: the example is argued, and the measurement is a toy simulation.
- [refuted as a constant] (3.l) and [refuted as stated] (3.bd) became [refuted], with "as a constant" and "as stated" in
  the sentence; so did [refuted as a saving] inside 3.af.
- [measured and argued] inside 3.aa became [model], with "as measured and argued" in the sentence.
- [measured on a proxy] (4.w) and [measured, share inferred] (4.ab) became [model], with the proxy and the inferred
  share named in the sentence.
- [computed in the model] (5.an, 5.ao, 5.ap, 5.av), [model and computed] (5.at), [model on measured sizes] (5.bc),
  [model with measured costs] (5.bi, and chapter 8, §8.7) and [model against measured] (5.bj) became [model], with the
  computation or the measured inputs named in the sentence.
- [proved, unrefereed; conditional on the OV conjecture] (4.2.1) and [proved, unrefereed; given a measured property]
  (4.2.2) became [proved, unrefereed], with the condition stated after the tag.
- [model, measured] (6.r), [computed and measured, unrefereed] (8.cp) and [checked by referee 2 in simulation] (6.bo)
  became [model]; [computed, unrefereed] (6.ce) became [computed].
- [proved as identities] (8.x) became [proved, unrefereed], with "as identities" in the sentence; section 8.4 records
  no referee's check of P1.6 and P1.7.
- [computed on measured counts] (8.n) became [measured], chapter 6's tag for the same figure (6.ad), with "computed
  from measured counts" in the sentence.

Rows that use a README tag outside its definition: 2.r is [measured] on synthetic data, and the grid check of 2.9.5 is
[computed] although it evaluates no proved inequality. Defects 4 and 6 of §1.9 (1.be, 1.bg) are [model] although
nothing was run, and defect 7 (1.bh) is an estimate with standard rounding bounds. Chapters 5 and 8 no longer use
[estimate]: the figures the sources tag so enter as [model] with the word "estimate" kept (5.aj, 5.ba, 8.h, 8.j).

## Unrefereed results that other chapters or the built index rely on

Each of these rests on one proof that nobody else has checked, or on a sketch, and something later depends on it.

- **1.7.1, 1.7.2, 1.7.3 and 1.7.4, the cluster cut and the contiguous range.** The index's `support_pre` and `sorted_range2`
  rely on them, and chapter 4's "range" exponents measure 1.7.4. The statements for the index as built are the range
  referee's own; the earlier exact-key form, 1.7.4 (d) and 4.4.1, was found correct by that referee and its tag was not
  raised (chapter 1, Editor's query 17). Defects 1 and 2 (1.bb, 1.bc) break their hypotheses in the code.
- **1.7.5, the ν-sort.** `NuCut` in `crates/liminal/src/v2/q.rs` implements it; the restatement is the range referee's own.
- **1.2.1 and 1.2.2, weighted Cauchy–Schwarz and the quantised basis.** Every deterministic decision of the index uses
  them, and chapter 6's rule 1 (6.12.1) takes 1.2.1's bound as its width. Both are one-line consequences of
  Cauchy–Schwarz.
- **1.bk (Theorem A), 1.bm, 1.bp and 1.ak, the floating-point allowances and the full-vector rounding bound.** The
  built certificate, the integer path and the full-vector step rest on the soundness track's proofs as restated after
  its referee, with no second reader. They hold under conditions the code does not all assert (C4, C5, C7, C8 and, on
  the integer path with own tables, C9), and on AVX-512 the full-vector bound needs hypothesis (R) on the reduction's
  depth; the gap of 1.2.3 is those conditions. Verify mode found no violation (1.l).
- **1.6.4, 1.6.7, 1.6.8, 1.6.3 (iii) and 1.at, the integer kernel as built.** The kernel referee's own proofs, with
  float constants counted by hand, and the soundness track's count for 1.at; Theorem 1.6.4 was refereed in its design
  form only, and its hypotheses are proved since 24 November 2026 (1.6.2, 1.6.3 (i), (ii) and 1.bo refereed). The compare above 64 units rests
  on the sketch 1.ax, and the default path does not assert the unit count (1.bd).
- **1.8.2 (= 2.5.2) and 4.3.1–4.3.4.** Chapter 4's Claim 4.3.6 combines 2.5.2 with the refereed 2.2.3, and 4.3.4 is the basis of
  "every fixed-slack level is asymptotically linear".
- **2.7.1 (= 4.1.1), the entropy bound.** Chapter 4 uses it to set the metric; the source's proof is one sentence.
- **3.n, the one-sided upper end of Theorem 3.6.2.** The one-sided k-NN constants (3.p) rest on it, and chapter 3's
  Editor's query 12 doubts the argument for Ê > b. The R8 part of 3.15.3 rests on the same reading (chapter 3, Editor's
  query 20).
- **3.as, the referee's repairs to the use of 3.3.1.** A rounded rotation on the query side through the kernel's slot is
  sound only with repair 1's factor (1 + dk_j), which the code at HEAD carries (3.10.7, refereed).
- **3.10.10′ and 3.10.11, the events and the budget as built.** The index spends its δ on the events F⁺ and F⁻, which
  are the soundness-rand referee's own restatement (R1), and 3.10.11 counts them; neither has a second reader. They
  also rest on 3.10.2 (b)'s conditions, which the build does not assert (3.10.13, 3.10.12), and, for the f32
  deterministic levels and combined tables, on 3.10.4′ (a), a sketch, and on 3.10.4′ (b) and 3.10.5′, which rest on
  Proposition 1.6.8 (ii).
- **6.2.2, 6.2.4 and 6.3.5.** The built order μ_c + 3σ_c(q) is justified in §6.8 by these results, and 6.6.1 by the stand-in
  key's invariance. Rule 1 (§6.12) rests on 6.12.1, which is a model and not a proof; the visit-order session's build has
  since taken the measured rule 6.an, which is fitted and not derived, and whose shift as built is not measured.

The constants the index uses (chapter 3 §3.10) rest on refereed results (3.8.1–3.8.4, 3.8.6 (i), 3.al) and on computed
values; the f32 evaluation of the levels rests on 3.10.8, refereed to first order, and its count of events on
3.10.10′ and 3.10.11, unrefereed. Two computations behind them were not refereed line by line: the Chernoff fallback's implementation (3.ab) and
`plane_cert.py` (3.8.5).

## Disagreements found while rebuilding

Three found earlier are resolved by the mapping above: the estimate of the tail at the decision (6.ad and 8.n are both
[measured]), Proposition 3.15.1's upper end against the plain end (3.bl and §8.7 are both [model]), and the hand-over
budgets for group 6 (§5.2 now tags groups 12 and 6 alike [model]).

- **Tags of §3.3, §3.11 and §§3.12–3.16 against their tracks.** The confidence and rotations tracks mark every proof
  unrefereed; chapter 3 tags [proved, refereed] the results whose text the referee read unchanged (3.3.1, 3.11.1 to
  3.11.3, 3.12.1 to 3.14.3, 3.14.5, 3.14.7), after an audit (chapter 3, Editor's queries 14 and 15). The chapter is consistent with itself,
  so the ledger keeps its tags; the PI may downgrade them.
- **Proposition 6.14.1's last clause.** Chapter 6 keeps it [proved, refereed] while its Editor's query 26 notes that
  slope 1 needs e to be an increasing linear function of s, not any linear function. The tag is the chapter's.
- **The soundness track's constants and tags (1.bk, 1.6.2, 1.6.3).** The track and its referee disagree on the encoder
  term of Theorem A's dust (28.1 against 24.6); chapter 1 states 24.6, which the code supports, records the point
  (chapter 1, Editor's query 30), and the track's files now carry 24.6 with a note. The track's `PROPOSED-TEXT.md` kept Lemmas 1.6.2 and 1.6.3 at [proved, unrefereed];
  chapter 1 tags them [proved, refereed], (iii) of 1.6.3 excepted, because the track's referee found the track's proofs
  of them correct as written.
