# 7. Open problems

What do chapters 1 to 6 and 8 leave undone? This chapter gathers the answer in one place, so that a reader can see
what is not known, what the sources disagree on and what work is owed without reading every chapter's last pages. It
adds no result; `LEDGER.md` gives the status of every claim.

Each entry of §7.1 states the result or conjecture concerned in a line, says what is missing, and names where it is
stated in full. A **named gap** is a proof whose missing step is identified, tagged [sketch: gap named]; the tags are
those of `README.md`. An entry that a chapter has since closed stays, marked settled with the date and the place that
settles it. An **Editor's query** (§7.2) records a point where sources disagree, a proof looks wrong or a statement is
ambiguous, which the editor did not repair.

| Section | Contents |
|---|---|
| §7.1 | Floors and lower bounds (chapters 2 and 4); deterministic certificates and the built index (chapter 1); codes; randomised levels and constants (chapter 3); cost laws (chapter 4); how a row's bytes are spent (chapter 5); approximate search (chapter 6); what chapter 8 ruled out |
| §7.2 | Editor's queries of chapters 1 to 6 and 8, and nine queries from comparing the chapters |
| §7.3 | Work owed to the notes, work that needs the machine or a binary, and the owner's decisions (`program/STATE.md`) |
| §7.4 | Prior art found after the chapters were written, correcting what chapters 1, 2 and 6 say about novelty |

## 7.1 Conjectures and named gaps

The chapters prove their results under stated models: Gaussian residuals and offsets for the floors, one block and a
restricted class of schemes for the randomised lower bounds, nested subsamples up to 1M rows for the cost laws, and one
model tested on a 50k dump for how a row's bytes are spent. Most of what is open is how far those results extend beyond
their models, and which proofs of the build's arithmetic a second reader has checked.

### Floors and lower bounds

A **floor** is a lower bound on the mean half-width E h that any code of a given size must leave (chapter 2).

- **The full floor** (Conjecture 2.9.1: for Gaussian residuals, E h ≥ Σᵢ √min(γᵢ, θ), with θ the water level at which Σᵢ
  ½ ln⁺(γᵢ/θ) equals B ln 2, B the code's bits). Settled on 21 November 2026: Theorem 2.3.6 proves it for Gaussian
  residuals and Gaussian offsets independent of them, [proved, refereed], and Theorem 2.3.7 adds Corollary 2.2.2's constant
  κ_k on the head. What it leaves open is in chapter 2's Open list: a floor for the real data, offsets that are not
  Gaussian, a code that attains the floor in the mean, and codes whose cells couple the head and the tail in high
  dimension, which nobody has tested. Chapter 2 §2.3 and §2.9 (`program/floors/CLAIMS.md`, "For the notes";
  `program/floors/referee/referee-core.md`).
- **The floors track's extensions and the transport claims.** They have a referee's report
  (`program/floors/referee/referee-extensions.md`) and have not entered the chapters (`program/STATE.md`, "Owed").
- **The least value of κ_k − k.** κ_k is the constant of Corollary 2.2.2, E h ≥ κ_k·(γ₁⋯γ_k)^(1/2k)·2^(−B/k) for a code of
  B bits. That κ_k − k is least at k = 1, where it is √e − 1, is [computed] over every k ≤ 5,000 and a logarithmic grid
  to 10⁷, and is not proved. Lemma 2.3.5 proves only κ_k ≥ k. Chapter 2 §2.3 (query 18).
- **Gaussian residuals as the worst case** (Conjecture 2.9.2, [conjecture]: the least E h for a non-Gaussian residual is
  no larger than for a Gaussian one of the same covariance). Missing: an achievability argument at low rate; the
  high-rate case rests on a one-dimensional numerical check (chapter 2, query 10). Chapter 2 §2.9.
- **Non-Gaussian offsets** (Conjecture 2.9.3, [conjecture]: Theorem 2.2.1's floor, proved for a Gaussian offset Δ = Σ_Q^½g,
  holds for a non-Gaussian offset of covariance Σ_Q; some condition is needed, since it fails for Δ supported on
  finitely many directions). Missing: replacements for E[g_⊥ | g_S] = 0 and for rotation invariance in the Urysohn
  step, and the conditions under which Theorem 2.2.1 survives. Chapter 2 §2.9.
- **√k for a class unknown at build** (Conjecture 2.9.4, [conjecture]: a certificate that must hold over a k-dimensional
  class W of offsets not known at build pays a factor of order √k; chapter 3 Open lists it as "√k_W is unavoidable").
  Missing: a lower bound for every subspace W, or a minimax form over decoders; only a uniformly random W is covered.
  Chapter 2 §2.9, chapter 3 Open.
- **The tail without the factor 2** (Conjecture 2.9.5, [conjecture]: for U a coordinate of a uniform unit vector in
  ℝ^(d_j) and s ≤ 1/√2, Pr[|U| ≥ s] ≤ (1 − s²)^(d_j/2); Proposition 3.4.1 proves it with a factor 2). Missing: a proof; it
  holds on a grid for 2 ≤ d_j ≤ 5,000. Chapter 2 §2.9, chapter 3 Open.
- **A floor for the real data.** None is proved: the residuals and queries are not Gaussian, queries depend on items,
  the measured spectra are diagonal models, and the shared bases and the m·e scalar are not counted. Chapter 1 §1.5 and
  Open, chapter 2 §2.8 and Open (`research/proofcheck/REFEREE.md`, "Headline claim").
- **Floors for randomised certificates.** Chapter 2's floors cover deterministic, sound certificates only. Changed on 21
  November 2026: chapter 3, §§3.12–3.16, proves a lower bound for the confidence constant in a class 𝓛 of one-block schemes
  whose estimate is linear in Δ and whose half-width is a multiple of ‖Δ‖ (Theorem 3.14.5, [proved, refereed]; its
  first-order form, Corollary 3.14.6, [proved, unrefereed], gives E h₁ ≥ ζ/√(4^ν − 1 + ζ²)·(1 − o(1)), with h₁ the
  half-width at ‖Δ‖ = 1, ζ the upper δ-quantile of one sphere coordinate and ν here the bits per degree of freedom).
  The bound is met in 𝓛 (Proposition 3.15.1), and nothing is proved outside 𝓛. R9, the earlier nearest statement, is
  corrected in chapter 3 §3.17 (the R9 entry below). What remains is G1 to G3 and the items after them in that list.
  Chapter 2's Open list now records the lower bound in 𝓛 and R9's correction (comparison query 7, settled).
- **Instance-optimality across encodings.** Theorem 2.6.1: for a fixed stream of level prefixes, every exact
  deterministic reader reads at least ℓ*(x, q, t) levels of each row x, and the reader that stops when the exact range
  of the score excludes t reads exactly that many. The stream is fixed, and the scheme's weighted Cauchy–Schwarz
  certificate is not the exact range the upper half needs. Missing: a per-query bound across encodings. Chapter 2 §2.6
  and Open.
- **Item-by-item floors** (Claim 4.3.6, [sketch: gap named]: with sound intervals formed from each row's own stream plus
  shared summaries, total work at fixed k grows linearly in N once the threshold nears the top of the score range).
  Missing: floors stated row by row rather than for mean widths under a distribution, so that shared summaries provably
  cannot lift a fixed-k query off linear growth. Chapter 4 §4.3 and Open (`research/sublinear/REPORT.md` §4, §10).
- **An index-size cap.** The entropy bound (Proposition 2.7.1, Theorem 4.1.1: an index of any size that errs with
  probability at most ε reads at least H(S(q, t) | q) − h₂(ε) − εN bits in expectation) has no useful content unless
  index size is capped, and no bound with a cap is stated; the claim that an unbounded index attains it has no
  construction. Chapter 2 §2.7 and Open, chapter 4 §4.1.
- **Summaries chosen from bits already read.** Propositions 1.8.3 and 2.5.3: for residuals of norm at most ν, a query
  that chooses among A read sets, independently of the data, gains at most ν·√(2·λ_max(Σ_Q)·ln A) over the best fixed
  set. They cover only choices that
  do not depend on the data, and the bound is numerically weak on this data. Chapter 1 Open, chapter 2 Open.
- **Unconditional separation.** Nothing known separates polylogarithmic from linear work for exact search with a
  near-linear index. Chapter 4 §4.2 and Open.

### Deterministic certificates and the built index

Chapter 1's certificates are proved in exact arithmetic. What is open is mostly how the build evaluates them in
floating point and in integers, and which of the referees' own proofs a second reader has checked.

- **The defects of the build.** Chapter 1 §1.9 lists eight defects found by the referees of the kernel and of the
  sorted range and by the partition experiment, with what would settle each on a binary. All eight were open at commit
  8c0b316f9, which the referees read. At commit 041729cf3 defects 1–6 (the key clamp, the root of a cancelling
  difference, the unit-count guard, the NaN threshold, the m·r allowance, the table cache) are repaired by the merge
  a351f13 of 21 November 2026; defect 7 (e_inv does not bound the rounding of z̃) is open; and defect 8 (groups with
  fewer rows than the dimension) has changed: the default grouping rule now gives about 0.5n² rows a group, but no
  floor on a group's size was added. Chapter 1 §1.9 gives the commits and evidence; query 22 there is settled, and
  query 26, settled on 24 November 2026, restated 1.2.3 with the cluster's clamp excess. The end-to-end tests of the
  repairs were not run. Since 24 November 2026 the rounding counts behind the repairs of defects 1, 2 and 5 are proved
  ([proved, refereed], `program/soundness-det/`; the sharper counts for defect 2 and the verdict on its code comments
  are [proved, unrefereed]), and defect 7 is analysed: ‖ε‖ ≤ (e_inv − 10⁻¹² + e_z)‖r‖ ([proved, refereed]), so e_inv
  misses a rounding of z̃ bounded by e_z ≈ 1.8·10⁻⁹ at n = 768 [model]; the fixed term's 4·10⁻⁶ covers it under the
  size condition C8 ([proved, unrefereed], resting on Theorem A), and `NuCut`'s 10⁻⁹ is not proved to cover it; the repair, adding e_z to e_inv, is a to-do in
  `design/roadmap.md`. Chapter 1 §1.9 and Open.
- **The floating-point allowances** of the f32 certificate (§1.2 item 1.2.3, whose half-width η·(w_ℓ + e_fl) + h_fix
  contains e_fl and, in h_fix, the constant 4·10⁻⁶, and to which the f32 evaluation adds `edet` and `fl`). Since 24
  November 2026 all four are proved under conditions C1–C8 (chapter 1, Theorem A, [proved, unrefereed]: the soundness
  track's restatement after its referee, whose extension to queries with f16 values of 2 or more before scaling is
  unchecked), and the integer path is sound for the score itself under the same conditions and the straddle condition
  C9 ([proved, unrefereed]). The f64 thresholds (Lemma 1.6.2) and margins (Lemma 1.6.3 (i), (ii)) are [proved,
  refereed], to every order. What stays open is the conditions the code does not assert: C4 (the sum of a coordinate's
  field maxima at most 8.3), C5 (row norms at most 41), C7 (no overflow), C8 (the dust, which grows with |α|, at most
  3.9·10⁻⁶) and C9 (every deterministic field straddles zero, integer path with own tables); `design/roadmap.md` holds
  the code changes for C4, C5, C8 and C9 and none for C7, for which there is no evidence either way (chapter 1, query
  29). The code's comment on `ewdet` overstates
  its reach with own tables (3.003 against the asserted 3.5); no shipped index is affected. The track and its referee
  disagree on one constant of the dust (query 30). The rounding counts under the roots of the cut are proved (§1.9,
  defect 2), and so is the bound behind DA = 0.5/32767 + 5·10⁻⁷, which with centre norms at most 1.09 covers the f32
  evaluation of m·r for every α (defect 5). Chapter 1 §1.2, §1.6 and Open.
- **The full-vector rounding bound** (`full_err_qn`): the f32 rounding allowance when the full vector is read. Proved
  since 24 November 2026 for both kernels: `dot_f16` on AVX2 [proved, refereed]; `dot_f16_x4`, which makes the bulk
  decisions, [proved, unrefereed], with two rounding units to spare; on AVX-512 both rest on hypothesis (R), that
  `_mm512_reduce_add_ps` has depth at most 4, which nobody has checked against a binary or the toolchain's source and
  which `dot_f16_x4` needs at every n (chapter 1, query 28). Chapter 1 §1.6 and Open.
- **The two-norm bound** (Proposition 1.2.5, [sketch: gap named]: a row that stores a ≥ ‖e‖² and ν ≥ ‖W⁻¹e‖ has
  |Δ·e|² ≤ (a + kν²)·Σᵢ Δᵢ²/(1 + kWᵢ⁻²) for every k ≥ 0). The step the sources assert is written only in the editor's
  reading. Chapter 1 §1.2 and Open.
- **The offset orthogonal to the code** ([sketch: gap named]: if r = γ·code + e with e orthogonal to the code, Δ may be
  replaced by its part orthogonal to the code). The hypothesis e ⟂ code needs a least-squares scale γ that the built
  tree code lacks. Chapter 1 §1.2 (query 5).
- **The built kernel's departures from the refereed design** (signed B_ℓ, the dial on the OUT side only). Settled on 21
  November 2026 by `program/kernel/referee-kernel.md` §2 and §6: both are sound by the theorem's own argument, and
  Theorem 1.6.4 (the integer kernel decides only what the real bound decides) is now stated as built, [proved,
  unrefereed], because the statement and proof are the referee's. Chapter 1 §1.6 (query 14).
- **The kernel as built awaits a second reader.** Theorem 1.6.4, Lemma 1.6.3 (iii) and Propositions 1.6.7 and 1.6.8 are
  the kernel referee's own proofs, with float constants counted by hand, and are [proved, unrefereed]. Lemma 1.6.2 and
  Lemma 1.6.3 (i), (ii), which were the kernel referee's too, are [proved, refereed] since 24 November 2026, by the
  soundness track's proofs. The two steps Theorem 1.6.4 took as hypotheses are proved (query 16, settled): the IN
  margin for B_ℓ ≥ 0 [proved, refereed], and δ°_ℓ in (1), whose refereed part is need_ℓ ≤ δ°_ℓ and which rests on the
  count after Lemma 1.6.1 [proved, unrefereed]. The extension of Proposition 1.6.7 (no integer overflow) from 64 to 127 units is [sketch: gap named] (query 20). Chapter 1
  §1.6 and Open.
- **The randomised levels' integer form.** Settled on 24 November 2026: the build has none. The randomised levels are
  evaluated in f32, and chapter 3 §3.10 states and proves that form (Theorem 3.10.8, refereed to first order; Corollary
  3.10.10 is Theorem R as built). Lemma R (`research/design-studies/surge/integer-kernel.txt` §2) bounds a
  multiplier the build does not have and is not transcribed.
- **Unrefereed short proofs.** Lemma 1.7.4 (the rows a key range leaves undecided form one contiguous range),
  Proposition 1.7.1, Lemmas 1.7.2 and 1.7.3 and Proposition 1.7.5 are the range referee's restatements,
  [proved, unrefereed]; the earlier exact-key form of 1.7.4 (= Lemma 4.4.1 in its annulus case), which that referee found
  correct, is its part (d). Whether the statements the referee read now enter as [proved, refereed] is the PI's decision
  (chapter 1, query 17). Propositions 1.3.1, 1.8.2 (= 2.5.2) and 1.8.3 (= 2.5.3) still need a referee. Chapter 1 §1.7 and
  Open.
- **The ν-sort** (Proposition 1.7.5: in a cluster sorted by the norm ν_x of each row's stored coordinates, the rows
  decided out, or in, by a bound that widens with ν_x form a prefix). Restated by the range referee,
  [proved, unrefereed] (query 13, settled 21 November 2026); still not run natively. It would remove the support table,
  whose anchor ratio at 10⁹ rows is unresolved (the 16–64 anchors regime is a [conjecture], §1.7), and the support
  table's size on disk is unknown (query 15). Chapter 1 Open.
- **Two measures of the zero-bit slack** (the half-width with nothing read: dualproto's plain ball against groups'
  block bound) are not reconciled. Chapter 1 §1.3 and Open (query 12).
- **The fit of Σ_Q.** One Σ_Q serves every group and one ridge value was tried; the evidence on OOD queries (text
  prompts) for the mixed fit is optimistic, and why the per-group fit fails is a [conjecture]. Chapter 1 §1.3 and Open.
- **Non-unit vectors and L2.** The sorted-range lemma does not transfer, and the fixed-point similarity on stored
  integers is covered for unit f16 rows only. Chapter 1 Open.
- **Prior art for the matrix-geometric-mean metric** has been searched: Proposition 1.3.1 (the metric M = Σ_Q⁻¹ # Σ_R
  minimises tr(MΣ_Q)·tr(M⁻¹Σ_R)) is Bhatia, Jain and Lim's Theorem 2 ([cited], source read by the extensions referee),
  and no search, quantisation or sketching paper was found that uses the metric ([cited, unchecked]). Chapter 1 §1.3
  and Open; §7.4 below.

### Codes

- **The deterministic code's gap to the rate–distortion bound** (1.13–1.46 per coordinate, 1.1–1.25 against entropy
  coding at deep levels). Lattice and trellis codes are not built for the deterministic levels; an E8 lattice's 7% is a
  [conjecture]. Chapter 1 §1.5 and Open, chapter 2 §2.8.
- **Better codes for the randomised levels.** Closed as a drop-in on 21 November 2026; the bar, the result kept (the
  nesting loss) and what would reopen it are in chapter 8 §8.2.
- **Entropy coding in randomised blocks** (about 3% on OOD queries (text prompts)) is not table-decodable. Chapter 1
  Open.
- **Closing the escape code's quantiser gap** is estimated at 1.3–1.6 times in bytes, a [conjecture]. Chapter 1 §1.5.
- **A stored exact scalar along a learnt direction** (storing g′·r exactly lets the certificate drop Δ's component
  along g′; 10–25% of bytes on OOD queries (text prompts), [conjecture]). Chapter 1 §1.2.

### Randomised levels and constants

A randomised level's certificate may fail, in the model, with probability δ over the build's seed (chapter 3). What is
open is the cost of the union over N items and L levels, lower bounds outside the class 𝓛, and several steps of the
constants.

- **R9** (that no per-item rule can beat a per-item budget of about ε/N; the gap was a construction of N items whose
  failure events overlap negligibly under shared rotations). Settled on 21 November 2026 as far as the sources go, by
  chapter 3 §3.17. R9 as worded is [refuted]; its true form is Corollary 3.17.3 [proved, unrefereed]
  (if the answer is wrong with probability at most ε on every corpus of N items, then for items drawn i.i.d. at the
  threshold and every x > 0, Pr_ω[p(ω) ≥ x/N] ≤ ε/(1 − e^(−x)), p(ω) being one item's failure probability given the
  seed ω);
  Theorem 3.17.2's latitude corpus is the construction, and Theorem 3.17.6 [proved, unrefereed] shows its overlap negligible
  for one block, one level, the plain rule and a random shared codebook. The next five entries are what remains.
- **The factor N·L in Theorem 3.17.6** [sketch: gap named]. The pair overlap of two items at two different levels, whose
  codes are nested refinements. Chapter 3 Open.
- **Theorem 3.17.6 for other rules and several blocks** [sketch: gap named]. Theorem 3.17.6 (the union over N items is
  attained, so the per-item budget must be about ε/N) is proved for the plain rule and one block. Missing: Lemma 3.17.4's
  terms relative to the rule's own
  p̄, and a several-block Lemma 3.17.4. Chapter 3 Open.
- **G3: the built code's pair tail** [sketch: gap named]. Pr[χ > χ₀ | F_1] at 10⁻¹¹ for the index's scalar code, where χ
  is the cosine between the components of two items' errors orthogonal to span(z₁, z₂), z_i the items' rotated
  codewords, and F_1 the first item's failure; the measurements describe the bulk only. Chapter 3 §3.18 and Open.
- **Where the union starts to be attained for small codes**, between one codeword and the 30 to 41 bits of Theorem 3.17.6's sufficient sizes. Chapter 3 Open.
- **k-NN under Corollary 3.17.3 and Theorem 3.17.6.** Neither covers a decision that depends on other items' intervals.
  Chapter 3 Open.
- **G1: a lower bound outside 𝓛** [sketch: gap named; conjecture]. Missing: a trimmed Urysohn inequality (among sets of
  given measure, the cap minimises the mean width that holds all but a δ-fraction of the mass). The conjectured optimum
  is R8's half-width ζ·tan θ_ν·√(1 + ξ² − v²)/(1 + ξ²), with sin θ_ν = 2^(−ν), ξ² = ζ²·tan²φ and v = Δ·y the
  query's latitude relative to the item. Chapter 3 §3.18 and Open.
- **G2: the first-order constant for δ fixed as d → ∞** [sketch: gap named]. Corollary 3.14.6 needs ln(1/δ) ≫ ln d.
  Chapter 3 §3.18 and Open.
- **A lower bound for the index's certificate as built.** Several blocks, intersections across levels and with the
  deterministic bound, and the radial slack are outside 𝓛; the factor L over levels is a sketch. Chapter 3 Open.
- **An f32 build** (§3.3) [sketch: gap named]. Encoding against a rounded matrix costs a factor E[2^Q] on δ plus
  several slacks that were not worked out; the present rule, encoding against f64, avoids it. Chapter 3 Open.
- **The `ewj` term when ‖x_j‖ ≫ ‖Δ_j‖.** Settled on 24 November 2026 (chapter 3, query 21): the term is the
  randomised levels' allowance for the rounding of the rotated weights and belongs to chapter 3 (Lemma 3.10.6); with
  the slot's factor (1 + dmxj), which is §3.3's repair 1 and is in the code, it is covered for every ratio
  ‖x_j‖/‖Δ_j‖ (Lemma 3.10.7). Both refereed.
- **The conditions of Lemma 3.10.2 (b)** (the stored tan φ at least the true one). The build asserts neither
  cos φ_j ≥ 10⁻⁹ nor tan φ_j ≥ τ₀(n_j), and outside them the statement is [refuted] (Claim 3.10.13: the clamp,
  cancellation, underflow, a stale code). In the model they fail with probability at most 1.05·10⁻⁷⁴ and 10⁻⁸⁶
  (Proposition 3.10.12). Repairs: a build assertion that every tan-table value is at least τ₀ (Lemma 3.10.2′,
  [proved, unrefereed]; it closes the cancellation case only), or the encoder repair below. Chapter 3 §3.10 and Open.
- **The encoder repair, not applied** (`program/soundness-rand/open/CODE-REPAIR.md`; a to-do in
  `design/roadmap.md`). With it the stored tan is at least the true one for every input and a degenerate rise decides
  nothing; if moreover every stored tan is at least 2⁻⁴⁰ and η_κ,j ≤ ½, a decision at an overflow needs the constant
  part and the slots to reach 3·10³⁸. Its statements (open O4, O5, O7 (c′)) enter chapter 3 only when it is in the
  code. Chapter 3 Open.
- **The f32 deterministic levels before a randomised level** (Lemma 3.10.4′). (a), own tables, is [sketch: gap named]:
  its count is stated, not derived. (b), combined tables, needs no sign property of the tables (open O6) and is
  [proved, unrefereed] given (a)'s count and Proposition 1.6.8 (ii). Chapter 3 §3.10 and Open.
- **The rotation in floating point.** Covered a priori for blocks up to 438 positions (Proposition 3.10.16); larger
  blocks need a build-time assertion [sketch: gap named]; the effect of rounding on the law, E[2^Q], stays open.
  Chapter 3 §3.2, §3.10 and Open (query 22).
- **Overflow.** At HEAD a decision at an overflow needs two clamp events in one row (Proposition 3.10.14); a
  query-side guard would remove every condition (optional to-do in `design/roadmap.md`). Chapter 3 Open.
- **§3.10 awaits a reader** for Propositions 3.10.10′ and 3.10.11, Lemmas 3.10.2′, 3.10.4′ (b) and 3.10.5′, and Remark
  3.10.14′; the open items' text as repaired has not been re-read by its referee.
- **A drawn seed.** As built the seed is a public constant (§3.11), so no probability over ω exists outside the model.
  Whether to draw it at build is a design question, and it is the owner's (§7.3). Chapter 3 §3.11 and Open.
- **Concavity of F.** Theorem 3.8.5 [proved, refereed] makes per-block constants valid whenever the linear function they
  define lies above F, with F (chapter 3's function, not chapter 0's Σᵢ √γᵢ) mapping a level's block shares to the
  square of its exact half-width. That F is concave, remarked after the theorem and measured on random segments, is a
  [conjecture]. A proof would make every tangent plane a valid set of per-block constants without a certificate.
  Chapter 3 §3.8 and Open.
- **T5's rule** δ(c) = ε/(K·L·D_ℓ) ([conjecture]: a per-event budget that unions only over the D_ℓ items still
  undecided, with K = 2/(1 − 2δ(c)) from Proposition 3.7.5). Missing: a lower-tail bound for the undecided count D_ℓ
  under one shared rotation that beats Markov. Chapter 3 §3.7 and Open.
- **T4's gaps** (Theorem 3.7.4, the band rule: a per-level constant c_ℓ = max(c_min, c(M)) accepted when at most M items
  stay undecided keeps the total failure at most 6ε₀). A seed-free bracket on tan φ at 6 bits, and the proof for Theorem 3.6.2's width. Chapter 3 §3.7 and Open.
- **A tighter certify-in constant** (a constant for certifying items in that is below the all-items one, set from the
  items actually undecided). The surge referee's route is unproved for ties at the boundary of V_a, several
  levels, the self-normalised width and blocks above 1,024 dimensions, and untested. Chapter 3 Open
  (`research/design-studies/surge/referee.txt` §4).
- **A global grid fitted on rotated items.** Unproved that it keeps Lemma 3.2.1's law (after a Haar rotation a block's
  coding error points in a uniform direction orthogonal to the block, independent of its size); per-item scales avoid
  it. Chapter 3 §3.2 and Open.
- **Interval-verified certificates.** The certified constants are floating-point computations with margins. Chapter 3
  §3.8 and Open.
- **The Brownian count** of Proposition 3.8.7 (the union over levels) ([sketch: gap named]). Chapter 3 §3.8 and Open.
- **The one-sided upper end of Theorem 3.6.2** ([proved, unrefereed]; the centre-corrected, self-normalised interval) is
  sound only with the cap at b, and the second pass's argument looks wrong for Ê > b. On 21 November 2026 the confidence
  track's referee found the same by simulation, which supports the cap as a condition without re-tagging the statement.
  Proposition 3.15.3's R8 part rests on a one-sided proof of the capped end that the sources may not contain. Chapter 3
  §3.6 and §3.15 (queries 12 and 20).
- **Tolerance d > 0 under adaptive clients.** Theorem 3.5.1 bounds the failure of n_q adaptive queries by n_q·ε, but only
  at d = 0, because it uses that a correct answer is unique. A seed-independent answer rule is needed, and its cost was
  not measured; adaptive inserts are not covered by Theorem 3.5.1. Chapter 3 §3.5 (query 10).
- **The time gain** of the one-sided budget and of the index's own N at 1M needs a quiet machine. Chapter 3 §3.9 and
  Open.
- **The per-match guarantee** (Proposition 3.19.1, [proved, unrefereed]: each match is excluded with probability at most
  ε_item over ω, so every query's expected recall is at least 1 − ε_item, with a constant that depends on no other item
  and not on N): a referee, and its constants for the four-block layout. Chapter 3 §3.19 and Open.
- **The per-match constant and d on the built stream.** The savings of §3.19 are a window model on counts taken at one
  constant; a count of both together on the local stream is owed, and so is where the randomised levels should start
  for a range of ε_item (the hand-over moves as c², chapter 5 §5.2). Chapter 3 §3.19 and Open.

### Cost laws

Chapter 4 fits how bytes and rows read grow with N. Its exponents come from subsamples up to 1M.

- **Exponents beyond 1M.** Every exact-path exponent comes from 1.5 decades of nested subsamples of one sample; the 10⁹
  extrapolation is a [conjecture], and growth by unrelated content is untested. Chapter 4 §4.4 and Open.
- **Cached cluster extremes.** Their value depends on how often query directions repeat, which no log has measured.
  Chapter 4 §4.4 and Open.
- **Dimension.** One embedding model and a PCA truncation only; the √n_eff slack has no stated model (query 17).
  Chapter 4 §4.6 and Open.
- **Cluster size for the exact path at scale.** The linear-in-N time model is fitted at 1M, and three sources recommend
  three cluster sizes (query 13). Chapter 4 §4.8 and Open.

### How a row's bytes are spent

Chapter 5 holds N fixed and looks inside one row's stream: the hand-over, the rate–margin law and the price of a stored
scalar. Its laws come from one model of the data, tested on one 50k dump.

- **The cost of a block-rise, measured.** τ_rise, the time to decode one coded block's rise for one item, is inferred,
  1.4 to 2.8 ns for the decode and 3 to 10 ns all-in, uncertain by factors of 2 and 3.3. Whether the first level should
  code one block or none in time waits on it. Chapter 5 §5.2 and Open.
- **A native test of the 56-byte level.** One index and one binary differing only in the first randomised level (as
  built, one wider block at the same 24 B, two blocks, the `--design-exact` layout), with exact entrant counts and time
  by phase. The cap on any change there is 31.5 B per item of N at item 50% [measured]. Chapter 5 §5.6 and Open.
- **The hand-over and the deterministic staircase on data.** Measured end to end at 1M on 27 November 2026: without
  randomised levels (ε = 0) a query takes 1.1–2.3 times as long, and a hand-over at 16 B reads 1–6% fewer bytes than
  the build's 32 B with no time difference resolved [measured]. Owed: hand-overs below 16 B, the time on a quiet
  machine, and, since the dump has no record below 56 B, the law's deterministic steps and a query's absolute bytes.
  Chapter 5 §5.2 and Open.
- **The rate–margin law under a visible set**, and with the zero-bit normalisation of its frontier table: both
  untested (chapter 5's query 2). Chapter 5 §5.3 and Open.
- **The two wrong inputs at 1M.** On the 50k dump the rate–margin law's model is wrong in two inputs: its Gaussian
  margins (scores are denser near the threshold than a Gaussian) and the scale η of an entrant after the prefix. Whether
  the margins term (×1.68) and the scale term (×1.28) carry from the 50k dump to the 1M index, and why the 1M index
  reads 133.2 B at item 10% where the 50k index reads 69.6 B. Chapter 5 §5.3 and Open.
- **A lower bound on h*(B) over all layouts.** h*(B) is the least half-width, as a share of F = Σᵢ √γᵢ (chapter 0), over
  the layouts at B bits. The frontier is a local search and an upper bound, and a continuous relaxation does not give a
  lower one. Chapter 5 §5.1 and Open.
- **The built rates at 96 and 160 B** (how the built index splits those levels' bits among blocks) are indicative of a
  misallocation and are not a finding. Chapter 5 Open.

### Approximate search

Chapter 6's approximate mode visits clusters in an order and stops early. Its stop has no guarantee, its law of the read
is measured on four datasets and carried to 100M and 1B only in a model, and several of its widths are fitted rather
than derived.

- **A stop with a guarantee.** The window stop is a heuristic (11 of 878 stops on synth4k), and the exact lazy stop
  costs too much. In part settled on 21 November 2026 (chapter 6 §6.9; chapter 8 §8.3 and §8.9, item 8.9.1): a stop fed
  by the pooled sample cannot be valid for every shape of the within-cluster tail, a Cantelli stop valid for every
  standardised shape is useless in size, and the stop on expected misses was dropped. A guarantee for a restricted
  class of tails is still open. Chapter 6 §6.8 and Open, item 1.
- **The stop at high recall unfiltered.** On arxiv, iNaturalist, glove and SIFT a fixed cluster count reads fewer rows
  than the pooled stop. Chapter 6 §6.9 and Open, item 15.
- **The size of the adaptivity gap** on real data ([sketch: gap named] after Theorem 6.4.2, which bounds the recall of
  any adaptive policy by the best choice of clusters within the budget, each valued given the other clusters'
  scores). Chapter 6 §6.4 and Open.
- **Shrinkage** ([sketch: gap named]: the order H's multiplier α_H < 1 on a cluster's estimated spread σ̂_c acts as
  shrinkage of σ̂_c towards a pooled value). The identification of H's α_H with shrinkage of σ̂_c is an interpretation.
  Chapter 6 §6.5.
- **ξ₀ against n′** ([sketch: gap named]: the fitted radius weight ξ₀ of the order μ_c + ξ₀·rad_c corresponds to an
  effective dimension n′, with 1/n′ = qᵀΣ_c q/tr Σ_c). It assumes ψ ≈ 3 for in-distribution and OOD queries alike.
  Chapter 6 §6.6.
- **Calibrated shares on OOD queries** (a unit's estimated share of the answer, right on average for OOD queries), and
  whether a learned level or features F1–F4 (the mixture over sub-clusters, a fitted effect per unit, the stored
  extremes, and what is already found; `hierarchy/policy.md` §11.5) close part of the gap to the clairvoyant order, the
  order that knows each cluster's true count. Chapter 6 Open.
- **Per-cluster visible centres**: measured in rows, not built or timed. Chapter 6 §6.8 and Open.
- **The approximate law at 100M and beyond.** Rows read to a recall grow as n̄^u·N^v (n̄ the mean cluster size); u and v
  on 10M–100M slices decide whether leaves matter. Chapter 6 §6.11 and Open, item 17 (`layered.md` §8.1).
- **A floor for centre-keyed hierarchies.** `layered.md` states N^v as the best exponent such a hierarchy reaches, under
  a [measured] heading; it is an inference from fits. Chapter 6 Open, item 18 (query 29).
- **The approximate exponent as recall rises.** Whether v tends to one as recall tends to 1, as Theorem 4.3.4 forces for
  the exact path at fixed slack, is not addressed. Chapter 6 §6.11 and Open, item 19.
- **Rule 1 in time** (rule 1 reads a unit further when â + ψσ̂ ≥ t̂, with σ̂ a level's statistical width ρ_{g,ℓ}·h): the
  build at `370580d8e` is untimed. Its width (Model 6.12.1) is a [model] whose product step
  assumes uncorrelated norms (query 5, in part answered on 21 November 2026 by an exact statement for a fixed offset,
  which leaves the product step of (6.6) unchanged). Chapter 6 §6.15 now replaces the derived width with a measured rule. Chapter 6 §6.12 and Open.
- **The slope of the level width** (the slope m of (6.7), the rule that keeps a row at a deterministic level when
  â ≥ t̂ − (m·max(ζ_c(t̂), 0) + ψ_lev·√ϑ)·σ̂). It is fitted (m = 1), not derived: the track's model gives 0.67 to 0.80
  where 0.89 to 1.21 was measured. A derivation and a fit at build are open. Chapter 6 §6.15 and Open, item 11; the
  track's model is in chapter 8 §8.9, item 8.9.2.
- **Filters that select on the coded or the left-out part of a row.** Lemma 6.16.1 (a filter leaves a row's error law
  given its score unchanged exactly when visibility given the score does not depend on the error) fails for them, and
  the size of the effect on real attribute and region filters is not bounded. Chapter 6 §6.16 and Open, item 12.
- **The plain rule's rows at equal recall** against (6.7) are not on record. Chapter 6 §6.15 and Open, item 13.
- **A discriminator from the reader's pooled statistics**: whether (δ_q, ρ_q) can choose per query between the
  whole-cluster and the sample height. It is referee 2's observation, not a result. Chapter 6 Open, item 14.
- **The width's corrected shift and the narrower σ̂ under a cut on score.** The build's shift is not yet measured, and
  σ̂ from a visible sample is 13 to 21% too narrow under a quarter cut on score in the linear model. Chapter 6 §6.16
  and Open, item 16; the refuted recommendations (add mean(e); take every quantity from the visible sample) are in
  chapter 8 §8.9, item 8.9.3.
- **The group count** G = N/(κn²) (one basis per κn² rows, balancing a basis's setup cost against what its tightness
  saves): re-applied in `037653e01`, not yet timed. Chapter 6 §6.24 and Open.
- **Scale**: the leaf, basis and sketch rules of `layered.md` §§8.6–8.7, and sub-clusters at 8,000 rows a cluster.
  Chapter 6 Open.
- **The branching-bandit index** for nodes ([cited, unchecked]), supported only by an exhaustive check on small
  instances. Chapter 6 §6.21 and Open.
- **The tree law beyond 38,000 leaves**, and the regression slopes of σ_c(q) on σ̂_{c,r} and σ_μ(q)·rad_c that
  `theory.md` §5 predicts (experiment E5, not run). Chapter 6 Open.
- **The leaf floors of the tree model** (Proposition 6.20.1 identifies the tree model with a generalised random energy
  model; Theorems 6.20.2 and 6.20.3: any search that finds a share r of the targets in expectation queries at least a stated
  expected number of leaves) were revised after referee 1 and are
  [proved, unrefereed] until a referee reads the revision. Chapter 6 §6.20 (query 24).
- **Sub-centres as coded rows** ([conjecture]): the code's error is as large as the spread it must rank. Chapter 6 Open.
- **The approximate threshold query's level widths** ([model]). Rule (6.7) or the width W at a fixed threshold, the
  tie of the randomised levels' width to ψ that the owner chose, and a dial fitted or derived for threshold heights,
  since k-NN's offset of 1.5 does not carry over; none is built or measured on a threshold query. Chapter 6 §6.26.
- **The approximate threshold query under filters** ([model]). It has no pooled shift, so in-cluster bottom and top
  sets cost it reads or recall; per-cluster visible centres would fix both. Chapter 6 §6.26.

### Ruled out

Chapter 8 records the proposals the program tested and did not adopt, each with what would reopen it. Three conjectures
stay there: a lattice dither in 8 to 24 dimensions (G10, §8.6), the non-existence of a pair-uniform ensemble with o(n²)
parameters (H6, §8.5), and that the harness replay will not overturn A2.6's ranking (A2.8, §8.3).

## 7.2 Editor's queries

The queries are summarised here, numbered as in their chapters; the full text is at the end of each chapter. A query
that its chapter marks settled or answered says so, with the date.

### Chapter 1

1. `design/system.md` says the dual pair minimises "the expected width"; Proposition 1.3.1 minimises a product of second
   moments.
2. Σ_Q is a second-moment matrix in the fit scripts, and the reports' "covariance" should say so.
3. Candidates at a 1% answer: 22% in `design/system.md` against 47–48% elsewhere; SYSTEM's figure may be mislabelled.
4. 1.36–1.42× (escape code, synthetic) and 1.42–1.86× (built code, real residuals) are different quantities.
5. "Offset orthogonal to the code" needs a least-squares scale the built code lacks.
6. Whether in-rows can lie on both sides of the undecided range. Settled on 21 November 2026 by the range referee:
   in rows and out rows can each lie at either end [model], and Lemma 1.7.4 now says it does not fix the ends.
7. The f64 threshold slack and |h_fix| in place of |ψ·h_fix|. Settled on 21 November 2026 by the kernel referee: the
   slack is argued in Lemma 1.6.2, and the scale covers any dial.
8. Proposition 1.2.5 and the checks after Proposition 1.3.1 contain steps the editor wrote.
9. The integer kernel's "Theorem D" collides with the consolidated proofs' Theorem D.
10. `research/origins/DESIGN.md`'s 1-byte norm against the 4-bit norm code as built. The kernel referee's reading agrees
    with `design/system.md` (note of 21 November 2026); the point about `research/origins/DESIGN.md` stands.
11. Whether one α per (query, cluster) is used at every randomised level.
12. The zero-bit comparison 0.250 → 0.190 mixes fits; like for like it is 0.250 → 0.213.
13. Proposition 1.7.5 in stored-basis form. Settled on 21 November 2026 by the range referee, who found it correct and
    restated it; the tag stays [proved, unrefereed]. Defects 1 and 7 of §1.9 remain against the code.
14. The built kernel's signed B_ℓ and one-sided dial. Settled on 21 November 2026 by the kernel referee: both are sound,
    and Theorem 1.6.4 is stated as built, [proved, unrefereed].
15. The support table's lo_c and hi_c are f32 in memory, not 2 bytes each; their size on disk is unknown.
16. Lemma 1.6.3 (ii) is argued only for B_ℓ < 0, and the slack δ°_ℓ is not written; Theorem 1.6.4 takes both as
    hypotheses. One unit, not eight, gives δ_ℓ the slack the proof needs; the open point is that the same slack is also
    spent on the `as f32` rounding. Settled on 24 November 2026 by the soundness track (Lemmas B2, B3, refereed): (ii)
    holds for either sign, and δ°_ℓ is at least the count's bound need_ℓ, the float term paying for the grid term's
    shortfall; that δ°_ℓ then bounds (1) rests on the count, which is [proved, unrefereed].
17. Whether the statements the range referee read and found correct (Lemmas 1.1.1, 1.1.2, the earlier Proposition 1.7.1
    and Lemma 1.7.4, and Lemma 4.4.1) now enter as [proved, refereed]; for the PI.
18. Other chapters still described the kernel's allowances and departures as unargued. This chapter's §7.1 is revised
    on 21 November 2026, and chapter 4's Lemma 4.4.1 now points to Lemma 1.7.4.
19. Lemma 1.6.2's proof is first order in ū, and the float constants and mag_u are the referee's count by hand.
    Settled in part on 24 November 2026: Lemma 1.6.2 is proved to every order and refereed; the tables' count is 11
    units with own tables, and mag_u is as the code computes it; the combined count's constants beyond their leading
    terms rest on a numerical check.
20. Proposition 1.6.7 is proved for 64 units; the ranges for up to 127 are the editor's, [sketch: gap named].
21. Defect 8's account of the grouping rule gives no line numbers in `fit.py` and no size for the eigenvalue floor.
22. The As-built blocks and §1.9 described commit 8c0b316f9. Settled on 24 November 2026: they now describe 041729cf3;
    defects 1–6 are repaired, 7 is open and 8 has changed; the kernel's arithmetic in §1.6 is unchanged; 1.2.3's
    conditions are asserted or covered. Two points are carried to queries 26 and 27.
23. Proposition 1.3.1 needs Σ_Q positive definite and Σ_R non-singular, which neither source nor statement says; the
    fit's ridge makes Σ_Q positive definite in the build.
24. Lemma 1.6.1 asks for B_ℓ = Σ b_u, while the built B_ℓ is rounded to f32 per part. The code's δ_ℓ covers the
    rounding; the one-line repair is δ_ℓ ≥ Σ δ_u + |B_ℓ − Σ b_u|. Settled on 24 November 2026: (1) holds with the built
    B_ℓ, given the straddle condition C9 on the path with own tables ([proved, unrefereed]).
25. Folded into query 16.
26. 1.2.3's h_fix is stated with DA alone, the code at 8c0b316f9; the build at 041729cf3 allows DA plus the cluster's
    key-clamp excess. Whether to restate 1.2.3, and re-examine its gap, is for the next referee. Settled on 24 November
    2026: 1.2.3 is restated with DA + ξ_c, Theorem A proves its allowances under C1–C8 ([proved, unrefereed]), and its
    gap is narrowed to the conditions the code does not assert (query 29).
27. §1.6 calls ψ_ℓ "the caller's dial", and 1.2.3 says a caller may set it; at 041729cf3 it is held per (query,
    cluster), and approximate k-NN sets it from its level-width rule, to a value in [0, 1]. Theorem 1.6.4 holds for any
    dial up to ψ_max, so only the wording is narrower than the build; the statements are unchanged.
28. Hypothesis (R): the full-vector bound on AVX-512 assumes `_mm512_reduce_add_ps` has depth at most 4; `dot_f16_x4`
    needs it at every n, `dot_f16` only below n = 320. Unchecked; the disassembly or the `stdarch` source would settle
    it (a to-do in `design/roadmap.md`).
29. The conditions of Theorem A and of the integer decisions against the score that the code does not assert (C4, C5,
    C7, C8, C9), and the second query branch, written after the referee and unchecked. `design/roadmap.md` has items
    for C4 and C5 (assertions at build), C8 (a clamp on α, with defect 7's repair) and C9 (an assertion that fields
    straddle zero), and none for C7, for which there is no evidence either way.
30. The dust's encoder constant: the soundness track wrote 28.1, its referee 24.6. The code's s·sig is a product of two
    f32 values, exact in f64, so only one product rounds; the chapter states 24.6, and the track's files now carry it
    with a note.
31. §1.2 carries Theorem A in outline; a section of its own with full proofs and numbered results is owed.

### Chapter 2

1. Agent 1's computed bounds use the constant 1 instead of 1/√2 and were not recomputed.
2. "0.93 or more from 96 bytes" holds for group 12 only; group 2 gives about 0.91.
3. Every floor on a "measured spectrum" takes Σ_Q diagonal in the residual basis.
4. The 1,200–1,900× of `research/reading-less/REPORT.md` does not reproduce (685–1,280× unrounded).
5. Proposition 2.7.1's equality holds only at ε = 0, its percentage needs a factor 100, and its proof steps are the
   editor's.
6. Proposition 2.5.4's reduction to INDEX is not specified.
7. Lemma 2.5.1 needs n ≥ 3 for one step, though its conclusion holds at n = 2.
8. Conjecture 2.9.1's hypotheses, which the source does not state. Answered for the conjecture as the chapter states it:
   Theorem 2.3.6 states its setting in full (§2.3), that setting contains the hypotheses the chapter assumed (those of
   Corollary 2.2.2), and the core referee reads the conjecture with the same ones.
9. The box ∩ ellipsoid gain is 3–14% of width in one source and 0.3% of bytes in another.
10. The high-rate case of Conjecture 2.9.2 rests on a one-dimensional numerical check.
11. The referee's "worst 1.13" does not say which code was measured.
12. `floor2.py` gives a model upper bound with the escape code, no bases counted, and identical n1024 rows.
13. Agent 3a's T5 lacked the independence of items for shared bits.
14. "Hold the offset law fixed" in Proposition 2.5.2 is read as one law in every cell, independent of x.
15. The [proved, refereed] tag of the random-W identity rests on a referee remark.
16. Which of three points are the referee's "two small fixes".
17. `floor2.py`'s "before" differs from the bytes-read "before" of `research/per-item-code/REPORT.md`.
18. That κ_k − k is least at k = 1 (√e − 1) is stated without a tag or proof; see §7.1, "The least value of κ_k − k".
19. "No cell has such a law" (§2.3, "How tight") is too strong as a bare claim. The editor's unrefereed argument:
    equality in Theorem 2.3.6's proof needs a continuum of messages at positive rate, so no code with countably many
    messages has such cells; a referee should confirm it.

### Chapter 3

1. `REFEREE.md` does not name Lemma 8, Proposition 11 or Proposition 12; nothing records a referee reading
   Proposition 11's proof.
2. The exact Beta tail is used without proof anywhere.
3. "Shrinks c by" in the source means "multiplies c by".
4. T1's refereed tag rests on referee reports of its application, not of `bounds2.txt`'s text.
5. T4 step (ii) writes c_min where c is direct; the result is unaffected.
6. The second pass's claim that block rotations lose part of the exact-tail gain is refuted by the third.
7. The level-0 report tags its self-normalised backstop proved; the referee refuted it.
8. "Would double k-NN's failure bound" holds for `knn2d`, not for Theorem 3.6.1's class.
9. The native certifier gives 8.775 where the report certifies 8.774.
10. Agent 3a's claim that Theorem 5 covers adaptive inserts is unproved.
11. Which levels code three blocks at 1M needs the build log.
12. The one-sided upper end of Theorem B is claimed with no cap; the referee's counter-example needs the cap at b. On
    21 November 2026 the confidence track's referee found the same by simulation; bounds2's tag stays open for the PI.
13. Theorem 3.6.3's remark on a second event and Proposition 3.15.3's one event for one block are consistent only if the
    remark is about several blocks, which it does not say.
14. The tags of §§3.12–3.16: results the referee read unchanged are tagged [proved, refereed] against the track's blanket
    [proved, unrefereed]; audited claim by claim on 21 November 2026.
15. The same choice for §3.3 and §3.11 (Propositions 3.3.1, 3.11.2, 3.11.3 and Theorem 3.11.1); audited on 21 November 2026.
16. §3.2's refereed bullet reads the per-event δ as a promise about seeds; §3.5 now states the correction.
17. The rotations track's int16 shares: the referee reproduced three of four depths, and its figures supersede the
    track's for the kernel's slot.
18. Lemma 3.15.4's sum of the two tails at d = 255: 1.91 (theorist) against 1.94 (referee).
19. Lemma 3.15.4's last figure: 0.5% as quoted, 0.93% by the track's formula, 0.73% by direct evaluation.
20. Proposition 3.15.3 uses Theorem 3.6.2's repaired upper end on a one-sided event, while §3.6 states it on the two-sided
    event; whether a one-sided proof of the capped end exists is for the PI.
21. At the head of the branch on 24 November 2026 the slot `ekw` carries the factor (1 + dmxj[j]), which looks like
    §3.3's repair 1; repair 1's "shortfall" and the Open item on the `ewj` term may be out of date, for the PI to check
    against the code. Settled on 24 November 2026: the factor is repair 1's, and `ewj` belongs to chapter 3 (Lemmas
    3.10.6, 3.10.7).
22. §3.2's fourth condition says the width carries a slack for the rotation's rounding; the build names no term for
    it, and the unused part of e_w,j covers it up to 438 positions.
23. Lemma 3.10.2 (b) assumes no underflow; a block whose squares underflow breaks it (harm below 10⁻¹⁵⁰·‖Δ_j‖).
24. `rand_choose` keeps the previous row's code when its objective is +∞ for every scale, so Lemma 3.2.1's premise
    fails for that row.
25. A zero block's κ grid search subtracts 1 from i64::MIN.
26. `select_knn` panics on a NaN bound in a candidate's first interval.
27. Whether `derive::design` can emit a positive rate below 1/n_j was not checked.
28. Settled: a result that rests on unrefereed steps is [proved, unrefereed]; Lemma 3.10.4′ (b) is so tagged.
29. Counts on a Python transcription are tagged [model]; README has no tag for them.
30. The deterministic weights by path: the soundness referee's R1 against Proposition 1.6.8 (i)'s wording.
31. The reach of ε₁ ≤ 1.4·10⁻⁷ in Proposition 3.10.16 (d) is 3,308 positions, not the referee's 3,318.

### Chapter 4

1. Proposition 4.2.1's degenerate vectors and the unspecified η′.
2. Lemma 4.3.1's lower bound needs intervals nested across stages.
3. Proposition 4.3.2's shell includes the k matches, and Lemma 4.3.1's does not.
4. Corollary 4.3.3's Gaussian case holds only to leading order, which the statement now says, and its proof lines are
   the editor's; the PI may prefer [sketch: gap named] for that case.
5. Theorem 4.3.4 is about the population share, not the sample share.
6. The source's equality in Theorem 4.1.1 drops the h₂(ε) + εN terms.
7. Proposition 4.2.2's model is not spelled out.
8. Lemma 4.4.1's tag was assigned by the editor.
9. How "argued", "derived" and "estimated" were mapped to tags.
10. Hashing exponent ranges disagree within `research/sublinear/REPORT.md`.
11. The 3 sd shell exponent disagrees within §5.4 of the same report.
12. Different row counts and machines across the sources.
13. Three cluster-size rules are not reconciled.
14. Moved to chapter 6, query 29.
15. Where the overshoot figure of Proposition 4.3.5 comes from.
16. Which baseline is 1,200–1,900× above the entropy bound.
17. The √n_eff slack is "argued" with no model; [sketch: gap named] may fit better.
18. Moved to chapter 6, query 30.
19. The exponent of rows touched in |V| for OOD queries (text prompts) is 0.96 in one place and 0.97 in another.
20. Pestov's status, [cited] from an abstract.
21. Moved to chapter 5, query 1.
22. Moved to chapter 5, query 2.
23. Moved to chapter 5, query 3.
24. §4.4's entering shares and fixed costs come from different builds, so a per-item cost from the two is biased.
25. Moved to chapter 5, query 4.
26. Moved to chapter 5, query 5.
27. Moved to chapter 5, query 6.

### Chapter 5

1. DESIGN-CLAIMS's [estimate] labels in this chapter enter as [model]; the design rule of §5.4 carries no tag.
2. Two normalisations of η_i: the dump confirms the law in one, and the frontier table is untested in the other.
3. Builds, constants and stored sizes differ across the sources of this chapter.
4. "4 to 6%" against the referee's own table, 5.9% at 1 B and 3.6% at 1.5 B.
5. The source puts the first randomised level 11% on the winning side and the referee 3% on the losing side; §5.2
   follows the referee. The measurements of 27 November 2026 count decisions, not widths, and lean to the source.
6. The second factor in "131.7 × 1.68 × 1.24" is 1.28 for η alone; the source does not say which it meant.

### Chapter 6

1. No section "the theory of the order" exists in `PLAN.md`.
2. How the visit-order notes' tags were mapped.
3. The sum rule of Proposition 6.3.1 is exact only up to a term exponentially small in N.
4. Theorem 6.5.1 needs o = 0, and Proposition 6.3.4 an even n_c.
5. Model 6.12.1's product step assumes uncorrelated norms; ρ is 25% above 1/√n on yahoo. In part answered on 21
   November 2026: A3.1 states the ratio exactly for a fixed offset, and the product step of (6.6) is unchanged.
6. Model 6.12.2's losses recompute to 0.67 / 1.3 / 17.3%, not 0.7 / 1.4 / 19%.
7. The built rule 1 reads the randomised levels and uses a median ρ per level. Closed on 21 November 2026 for the
   median per level, which the track read in the code; the point about reading the randomised levels is unchanged.
8. Two findings about τ_k look opposed.
9. Superseded recommendations of `hierarchy/theory.md` §8.
10. `approx-design.txt`'s recall bound cites a report outside the chapter's sources.
11. Whether rule 1's headline bytes used the derived or the measured ρ.
12. ξ′ = 0.4 is within 0.006 of the best in one source and +0.007 in another.
13. The group setup times have no traced source.
14. The idealised replay and the real reader disagree on LAION, and the sources do not say which difference reverses
    the result.
15. "5 to 25%" against arxiv's 27% fewer rows for the fixed count.
16. ϑ in the whole-cluster rule is read as 1 − σ̂²/σ_c(q)²; the formula is not written in the record.
17. "18 cases" against a list of 17.
18. Which shift the measurements used: settled by the log (mean(e), before the correction); no commit and no path for
    `width_checks.py` are recorded.
19. LAION's derived ρ: 15% above the measured in §6.12, 0.94 of it in §6.13; different statistics, both reported.
20. "A4.4's identity" in the log is A4.7's in the claims.
21. Lemma 6.16.1's converse holds almost everywhere and needs P(Vis | s) > 0; stated beside the proof.
22. The proofs of the dropped stop: chapter 8, §8.3 states A2.1 and A2.2 without their proofs.
23. Which build is the stop `f528836`.
24. Proposition 6.20.1 and Theorems 6.20.2 and 6.20.3 stay [proved, unrefereed] until a referee reads the revision.
25. "The best rule for each case" in the 18-case measurement is not named.
26. Proposition 6.14.1's last clause needs an increasing linear function for the slope to be 1.
27. σ̄ and ζ̄, used for the spread of τ_k about τ* (§6.3) and the size of the adaptivity gap (§6.4), are not defined in
    `theory.md`; by the delta method the exact form is v = √k/|Λ′(τ*)|. The chapter glosses them as typical values of
    σ_c and ζ_c near τ*.
28. [computed] is used outside the README's meaning (for a simulation and for arithmetic on measured figures) and is
    kept as the sources give it.
29. A floor stated under a [measured] heading in `layered.md`.
30. `layered.md` §8.1's summary of the leading term conflicts with its glove rows.

### Chapter 8

1. The brief's "recomputed rates in E7": the rotations claims have no E7; 8.5 gives the referee's B4 rates.
2. [estimate] is outside the tag scheme and is carried as given.
3. "Free" for the 24 encoder scales is withdrawn on the PI's note; the measurement stands.
4. `confidence/DESIGN-CLAIMS.md` C5.3 item 1 still reads "the optimum codes one block"; 8.7 gives the referee's
   restatement.
5. 8.6's "1.3 to 1.8" is G7's table; the claims' prose gives 1.3 to 1.45.

### Queries from comparing the chapters

1. **One remark, two tags.** The claim that an unbounded index over a finite query set attains the entropy bound is
   [sketch: gap named] in chapter 2 §2.7 (2.q) and [model] in chapter 4 §4.1 (4.c), from the same source
   (`research/reading-less/REPORT.md` §1). The PI should choose one.
2. **The same narrowed comparison, tagged once.** The referee's narrowed reading of agent 1's headline (escape code
   1.36–1.42×) is [computed] in chapter 1 §1.5 and untagged in chapter 2 §2.8.
3. **Tags outside the scheme**, listed after the table in `LEDGER.md`, need mapping: [proved by example; measured],
   [refuted as a constant], [measured and argued], [refuted as a saving], [measured on a proxy], [measured, share
   inferred] and [model, measured]. Agent 1's synthetic Monte Carlo (2.r) is [measured] on synthetic data, and the grid
   check of Conjecture 2.9.5 is [computed] though it evaluates no proved inequality. [estimate], carried in chapters 5
   and 8 from the program's files, is a further one (chapter 5, query 1; chapter 8, query 2).
4. **A result assigned to no chapter.** Lemma R and Theorem R, the randomised levels' integer form, were assigned to
   chapter 3 by chapter 1, and chapter 3 did not state them. Settled on 24 November 2026: the build has no integer
   form, and chapter 3 §3.10 proves the f32 form it has (§7.1, "The randomised levels' integer form").
5. **Proposition 1.8.1 and Lemma 2.5.1** state the same result with and without the condition n ≥ 3; chapter 2's query 7
   says the conclusion holds at n = 2.
6. **Proposition 2.7.1 and Theorem 4.1.1** state the same bound under different names, with the same open points (chapter
   2 queries 4 and 5, chapter 4 queries 6 and 16); the recomputed ratio is 685–1,280× unrounded in chapter 2 and about
   670–1,280× rounded in chapter 4.
7. **R9 in chapter 2.** Chapter 2's Open list ("Randomised certificates") called chapter 3's R9 the nearest statement
   of a lower bound, after §3.17 had marked R9 as worded [refuted] and §§3.12–3.16 had proved a lower bound in 𝓛. Settled on
   21 November 2026: chapter 2's entry names §§3.12–3.16 and Corollary 3.17.3 and marks R9 refuted as worded.
8. **Lemma 2.3.5 in the ledger.** `LEDGER.md` gives one tag, [proved, refereed], to a row that holds both κ_k ≥ k and the
   least value √e − 1 at k = 1; the second is [computed] only (chapter 2, query 18).
9. **The `ewj` term.** Chapter 3's Open list assigned it to chapter 1's deterministic terms, and chapter 1 did not list
   it. Settled on 24 November 2026: it is chapter 3's (Lemma 3.10.6), and chapter 3's Open item is withdrawn (§7.1,
   "The `ewj` term when ‖x_j‖ ≫ ‖Δ_j‖").

## 7.3 In progress and owed

This section records what the first pass of the program left in progress, owed or waiting on a decision, as
`program/STATE.md` gave it on 21 November 2026. Nothing in it is a result.

**Owed to the notes.**

| Item | Where it stands |
|---|---|
| A second reader for the referee-written proofs of chapter 1 (§1.7 and §1.6), and for the soundness track's restatements after its referee (Theorem A, r_max ≥ ‖r‖, the count after Lemma 1.6.1, the integer decisions against the score, the full-vector bound for `dot_f16_x4`) | [proved, unrefereed]; no second reader |
| A second reader for the twelve unrefereed results of chapter 3's Part II (3.14.4, 3.14.6, 3.15.1–3.15.4, 3.16.1, 3.17.2–3.17.6) | [proved, unrefereed] |
| A second reader for chapter 3 §3.10's unrefereed results (Propositions 3.10.10′, 3.10.11; Lemmas 3.10.2′, 3.10.4′ (b), 3.10.5′; Remark 3.10.14′), and a derivation of the sketch 3.10.4′ (a) | [proved, unrefereed]; [sketch: gap named] |
| A re-reading of `program/soundness-rand/open/` as repaired after its referee | repairs made, not re-read |
| A referee for the revised tree model and leaf floors of chapter 6 §6.20 | revised after referee 1, not re-read |
| The Editor's queries opened in the first pass | chapter 1, 15 to 21 (and 28 to 31, opened on 24 November 2026); chapter 3, 13 to 20 (and 22 to 31, opened on 24 November 2026; 21 and 28 settled); chapter 4, 24; chapter 5, 1 to 6; chapter 6, 14 to 26 |
| Floors: the extensions and the transport claims | a referee's report (`floors/referee/referee-extensions.md`); not in the chapters |
| Confidence: G1, G2, G3, the factor L, the union for other rules and for several blocks, k-NN | open (§7.1) |
| Level width: a derivation of the slope; filters that select on the coded part of a row; the plain rule at equal rows | open (§7.1) |
| A referee for Proposition 3.19.1, the per-match guarantee, and for the other unrefereed statements added after the pass (§3.19: the exclusion at the deterministic levels and the window's algebra; §6.26: the readings of Theorems 6.21.2, 6.20.2 and 6.20.3 and of A2.2) | [proved, unrefereed] |

**Needs the machine or a binary.**

| Item | Purpose |
|---|---|
| The build defects of chapter 1 §1.9: the end-to-end tests of the repairs of defects 1, 2, 4 and 5 (they need the uncommitted `testdata/synth4k` arrays); the kernel tests passed on AVX-512 and on AVX2 alone at 041729cf3 | to confirm the repairs on a binary |
| The lowering of `_mm512_reduce_add_ps` in the AVX-512 build (chapter 1, query 28), by disassembly of `dot_f16_x4` or the toolchain's `stdarch` source | to settle hypothesis (R) of the full-vector bound |
| The first randomised level: one wider block at the same 24 B, two blocks, and the `--design-exact` layout with phases recorded | to measure the cost of a scalar read rather than infer it (chapter 5) |
| A fit with the text training prompts at a share of 0.2, against the shipped mixed fit (floors B4d) | the share of text prompts the single fit should use |
| The hand-over from deterministic to randomised levels in time, on a quiet machine, and below 16 B | the bytes favour 16 B over the build's 32 B (chapter 5 §5.2, Measured); the time on a shared VM did not resolve. The owner kept 32 B on 27 November 2026; a todo, not scheduled |
| The 24-scale encoder | low priority: about one point of the last level's width, at an encode loop four times longer (chapter 8 §8.2) |
| The exclusion constant and d together on the local stream (`research/threshold-sets/lb_run.py`), then the start of the randomised levels for a range of ε_item | to replace §3.19's window model with counts |
| The threshold benchmarks of `program/library/range-search.md`: Manohar et al.'s unit-norm sets (OpenAI-arXiv, MSTuring, DEEP at 1M) for ψ, and SSN++ at 10M against PQR-Search's §6.6 for the per-match and whole-answer modes | comparisons with published range results |

**Decisions that are the owner's.** How to proceed on the build defects still open, e_inv (defect 7) and a floor on a
group's size (defect 8); which of the conditions chapter 1's proofs need and the code does not assert to turn into
assertions (chapter 1, query 29; `design/roadmap.md`), and of chapter 3's (§3.10: the tan-table floor τ₀, the clamp),
and whether to apply the encoder repair of `program/soundness-rand/open/CODE-REPAIR.md`; whether the seed is drawn at build and stored, where as built it is a public constant; a basis
per query family, or a lower share of text training prompts in the single fit; and whether to redesign the first
randomised level.

## 7.4 Prior art found by the program's librarians (21 November 2026)

The program's librarians searched the literature after the chapters were written. Their findings correct what chapters
1, 2 and 6 say about novelty. The reports, with how each source was read, are `program/library/theory.md` and
`program/library/codes-and-search.md`. Each point is [cited, unchecked] here until the track that depends on it has
read the source itself, unless it says otherwise.

- **Proposition 1.3.1 (the geometric-mean metric) is published.** Bhatia, Jain and Lim (Expo. Math. 2019), Theorem 2,
  eq. (16): F(A, B) = min over X > 0 of √(tr(AX)·tr(BX⁻¹)), with minimiser A⁻¹#B. This attribution is [cited], with
  the source read: the extensions referee confirmed it, equation numbers and minimiser included, from the arXiv TeX
  source (`program/floors/referee/referee-extensions.md`, B1; chapter 1 §1.3). Zadeh, Hosseini and Sra (ICML 2016)
  solve the same problem for metric learning. No search, quantisation or sketching paper was found that uses it.
- **The full-floor formula (Conjecture 2.9.1, Theorem 2.3.6) was stated before, and its converse at finite n is new as
  far as the program's search goes.** Wu, Wang and Flierl (arXiv:2001.07941) state the formula for Σ_Q = Σ_R without a
  proved converse. The converses that are proved are isotropic: asymptotic in Ingber, Courtade and Weissman (IEEE Trans.
  Inf. Theory 61, 2015), and at finite blocklength for the probability of the answer "maybe" in Steiner, Dempfle,
  Ingber and Weissman (arXiv:1404.5173). Theorem 2.3.6 is the first proof of the converse at finite n, for covariances
  that need not commute, in the mean-width form, as far as the program's search goes. Tightness holds in probability by
  Ingber, Courtade and Weissman's scheme and, in the mean, only by computed codes. This point is [cited], with the
  sources read: the extensions referee read the arXiv sources of Wu, Wang and Flierl and of Ingber, Courtade and
  Weissman, and the librarian read that of Steiner, Dempfle, Ingber and Weissman
  (`program/floors/referee/referee-extensions.md` P1–P2, `program/library/floors-novelty.md` §3). Chapter 2 §2.3 and
  §2.10.
- **Codes beyond the scalar gap are published as a mechanism.** BlockQuant (arXiv:2605.19972), QuIP#, NestQuant and QTIP
  code rotated vectors with block-spherical, lattice and trellis codes. Nested codes read prefix by prefix, the loss
  from nesting them, and a per-item angle bound inside a certificate were not found.
- **The tree model of chapter 6 (Model T) is a generalised random energy model.** Addario-Berry and Maillard
  (arXiv:1810.05129), Theorem 1.1, give an algorithmic threshold for its continuous version. No paper was found that
  models cluster search this way.
- **Per-query stops on an estimated recall are published** (PAC-NN, LAET, Auncel, Quake, DARTH, ConANN, CaST). Chapter 6
  follows `theory.md` in calling Quake, LAET and DARTH instances of the global threshold on p_c; they stop on a
  per-query recall target instead.
- **Smaller corrections.** Bruch, Krishnan and Nardini's multiplier 3 is a Cantelli bound at the 0.9 quantile, not a
  Gaussian tail. For the matroid form of Weitzman's rule, Singla (2018) has the theorem and Kleinberg, Waggoner and Weyl
  a footnote. Only E8's normalised second moment is exact; the Barnes–Wall and Leech values are numerical.
- **Range (threshold) queries** (`program/library/range-search.md`, added after the pass). PQR-Search
  (arXiv:2611.07579) states per-query guarantees over a random transformation in exact, (τ, δ)-recall, expected-recall
  and per-neighbour forms for k-NN (its proofs not read), and states range queries in the whole-answer form with its
  budget δ/n (δ/N in these notes' symbols); chapter 3 §3.20 and §3.19, where Proposition 3.19.1 is its per-neighbour
  form for threshold sets [cited]. Approximate range search on graph indices (Manohar, Kim and Blelloch,
  arXiv:2502.13245) and conformal control of the false-negative rate (ConANN) carry no per-query guarantee; chapter 6
  §6.26. Arya and Mount's approximate range searching (Computational Geometry 2000) is chapter 0's tolerance d with the
  band on both sides of the boundary [cited, unchecked].
