# 3. The randomised levels: the error law, the guarantee, the constants

The deterministic levels of chapter 1 bound the unread part of a score for every query and every row, and they pay for
it: a bound that can never fail must cover the error's worst direction. After 32 bytes a row moves to four
**randomised levels**, whose intervals may fail, but only with a small probability over the build's seed ω. This
chapter asks how narrow such an interval can be, and how the failure probabilities of many intervals add up to the
guarantee of chapter 0: Pr_ω[S(t) ⊆ R ⊆ S(t − d)] ≥ 1 − ε for the whole answer.

**What a randomised level stores.** A row's block y_j of the error the deterministic prefix leaves is multiplied by a
rotation R_j drawn from ω under the Haar measure (the uniform law on rotations), and R_j y_j is coded as a codeword ō_j
with a few scalars: ‖y_j‖, the estimator's scale κ_j and tan φ_j, φ_j being the angle between ō_j and R_j y_j (§3.1).

**Why the rotation helps.** The decoded estimate ŷ_j = κ_j·R_jᵀō_j is scaled so that its component along y_j is exact.
Its error E_j is therefore orthogonal to y_j, and its length A_j = ‖y_j‖·tan φ_j is stored. Its direction is uniform on
the unit sphere of y_j^⊥, whatever the code, because rotating the whole picture about y_j changes neither the code nor
the Haar law (Lemma 3.2.1, figure 3.1). For a query offset fixed independently of ω, the unknown part of the score is
then A_j·‖P_{y⊥}Δ_j‖ times one coordinate U_j of a uniform unit vector in ℝ^(d_j), with d_j = n_j − 1: a law known
exactly, with variance 1/d_j.

![Figure 3.1: the coding error of one block, and the intervals it allows (d = 255; one-sided δ = 2.5·10⁻¹⁹, that is N = 10⁹, L = 4)](fig/3-error-law.svg)

**From the law to an interval.** The level's error is Σ_j a_j U_j, with standard deviation at most sd (chapter 0, §0.5).
An interval of half-width c·sd about the estimate fails on a given side with probability at most δ once c is large
enough that T(a; c·sd) ≤ δ. A bound that never fails needs √d_j·sd for one block, the length of the error times ‖Δ_j‖.
The randomised interval needs about 7 to 8 sd at a million rows (6.93 and 7.96, §3.10), so on the index's blocks
(√d_j = 9.75 to 16.9) it is 1.4 to 2.1 times narrower, and the gain grows with the block.

**From events to the answer.** Each (row, level) pair whose interval is used is one event, and a wrong answer needs some
event to fail on its harmful side (Proposition 3.5.4). The union bound then gives the answer-level guarantee with δ =
ε/(number of events). For exact k-nearest-neighbour (k-NN) queries only the upper bounds of the k true neighbours count,
k·L events (Theorem 3.6.1). The index's k-NN loop also certifies from lower bounds and pays N·L
(Theorem 3.8.6 (iii), §3.10). For a threshold set every row that reaches a randomised level counts, and the index takes
δ = ε/(N·L) one-sided (Theorem 3.7.1, §3.10). Because the tail falls like exp(−c²/2) or faster, the union over N rows
costs about 2·ln N in c²: against a single row it adds 1.3 to 1.8 to c at a million rows (figure 3.2). Two limits frame
this: the probability is over ω for a query fixed before ω is drawn (§3.5, §3.11), and no per-item rule escapes the
union over N except by making its failures fall together on a few seeds (§3.17).

![Figure 3.2: the constant against the number of events in the union [computed from the exact tail of §3.4]](fig/3-union-constant.svg)

**Two parts.** The chapter first builds the guarantee the index gives, then asks what no rule can avoid paying.

- **Part I, the guarantee as built (§3.1–3.10).** What a level stores, the error law and its tail, the cost of a
  rounded rotation on the query side, what a probability over ω promises a client, the events that k-NN and threshold
  queries must pay for, and the constant a level with several blocks needs. It ends with what the constants save,
  which ones the index uses, and the proof that the f32 arithmetic of the levels as built loses nothing, under
  conditions the build does not assert (the stored tan φ, overflow, an exact rotation) (§3.10).
- **Part II, what any rule must pay (§3.11–3.18).** What the law needs of the rotation and what a seed of finite
  width can promise (§3.11); for one block at a given rate, how narrow a δ-valid half-width can be in a class 𝓛 of
  schemes that contains the plain rule, and what that costs in bits (§3.12–3.16); whether a per-item rule can avoid
  the union over N (§3.17); and what is not proved (§3.18).
- **After the two parts (§3.19–3.20).** What a guarantee per match, which does not pay the union over N, and the
  tolerance d buy (§3.19), which uses both parts; and the prior work (§3.20).

Part II uses Part I's error law, its self-normalised interval (R8) and its bound on the overlap of two events; nothing in
Part I depends on Part II.

**Map of results.**

| Section | Question | Results |
|---|---|---|
| §3.1 | What does a level store, and what half-width does a query use? | a description |
| §3.2 | What is the law of the coding error? | Lemma 3.2.1, with the conditions for its use |
| §3.3 | Can the query use a rounded copy of the rotation? | Proposition 3.3.1; the build rule |
| §3.4 | How heavy is the tail? | Propositions 3.4.1–3.4.3; Theorem 3.4.4 |
| §3.5 | What does a probability over ω promise? | Theorems 3.5.1–3.5.3; Proposition 3.5.4 |
| §3.6 | Which events must an exact k-NN answer pay for? | Theorems 3.6.1–3.6.3 |
| §3.7 | Which events must a threshold set pay for? | Theorems 3.7.1–3.7.4; Proposition 3.7.5 |
| §3.8 | What constant does a level with several blocks need? | Theorems 3.8.1–3.8.6; Proposition 3.8.7; Remark 3.8.8 |
| §3.9 | What do the constants save? | measurements |
| §3.10 | Which constants does the index use, and does the arithmetic of the levels keep the guarantee? | a description; the rule for N; Proposition 3.10.1; Lemmas 3.10.2–3.10.7 (with 3.10.2′, 3.10.4′, 3.10.5′), 3.10.9; Theorem 3.10.8; Corollary 3.10.10; Propositions 3.10.10′, 3.10.11; at HEAD, Propositions 3.10.12, 3.10.14, 3.10.16, Claim 3.10.13 (refuted), Remark 3.10.14′, Lemma 3.10.15 |
| §3.11 | What does the law need of the rotation, and what can a finite seed promise? | Theorem 3.11.1; Propositions 3.11.2, 3.11.3 |
| §3.12 | In what model is one block's half-width bounded? | the model; Lemma 3.12.1 |
| §3.13 | What half-width can a code of rate ν reach? | Propositions 3.13.1–3.13.3; Theorem 3.13.4 |
| §3.14 | What must a scheme in 𝓛 pay? | Lemmas 3.14.1–3.14.4; Theorem 3.14.5; Corollaries 3.14.6, 3.14.7 |
| §3.15 | Which scheme in 𝓛 meets the bound? | Propositions 3.15.1–3.15.3; Lemma 3.15.4; the optimum in 𝓛 |
| §3.16 | How many bits does the confidence constant cost? | Corollary 3.16.1 |
| §3.17 | Can a per-item rule avoid the union over N? | Claim 3.17.1 (refuted); Theorem 3.17.2; Corollary 3.17.3; Lemmas 3.17.4, 3.17.5; Theorem 3.17.6 |
| §3.18 | What is not proved? | the gaps G1–G3 |
| §3.19 | What does a guarantee per match buy, alone and with the tolerance d? | Proposition 3.19.1; why no data-statistical width enters the guarantee at the deterministic levels; measurements; a model |
| §3.20 | Prior work | |

R1 to R7 are Theorems 3.8.1–3.8.6 and Proposition 3.8.7, R8 is Theorem 3.6.3, R9 is Claim 3.17.1 and R10 is
Remark 3.8.8; the other source names are listed at the end of the chapter. Unless a passage says otherwise, "the index" is
chapter 0's (1M BioCLIP-2, n = 768), ε = 10⁻⁹, and a "one-sided" budget is δ = ε/(N·L) on the harmful side of each event
only, while "two-sided" is δ = ε/(2NL) per side, which the code used before the third pass. Chapter 1 treats the
deterministic levels in front of these, and chapter 6 the approximate mode that reuses their intervals.

The chapter was reordered and renumbered on 24 November 2026, and §3.19 was added after the two parts on 25 November 2026; the
concordance at its end maps the old numbers to the new.

## Part I: the guarantee as built

Part I builds the guarantee the index gives. §3.1 describes the levels; §3.2 to §3.4 prove the law of the
coding error, what a rounded rotation on the query side costs, and the tail; §3.5 says what a probability over ω
promises; §3.6 and §3.7 choose the events that k-NN and threshold answers pay for; §3.8 finds the constant for a
level with several blocks; and §3.9 and §3.10 measure the constants and record those the index uses. §3.10 ends by
proving that the levels as built, evaluated in f32, keep the guarantee, and by saying what that proof assumes of the
build at HEAD.

### 3.1 What a randomised level stores

This section describes the levels and the half-width a query uses; the rest of the chapter justifies the half-width and
chooses its constant.

The index has L = 4 randomised levels, ending at 56, 96, 160 and 256 bytes per row. They code the error that the 32-byte
deterministic prefix leaves, weighted by the profile of chapter 1, §1.2, and split into four blocks at 1/8, 7/24 and 5/8
of n: 96, 128, 256 and 288 coordinates at n = 768, so d_j = 95, 127, 255, 287. Each block has its own Haar rotation
drawn from ω and shared by every group. Each rotated coordinate is coded as a nested binary expansion whose rate only
rises from one level to the next, so a level refines the codes before it, and a block may be uncoded at the first
levels. The first randomised level stores ‖y_j‖ per block in 8 bits, and each rise of a block's rate stores the
estimator's scale κ_j and tan φ_j, both rounded up against fitted tables. The half-width of a **survivor**, a row not
yet decided, at level ℓ is

    h = (c_ℓ·sd + deterministic terms)·(1 + 10⁻⁶),   sd² = Σ_j (‖y_j‖·tan φ_j·‖Δ_j‖)²/d_j,

the sum running over the coded blocks. c_ℓ is the level's confidence constant (§3.8, §3.10). The deterministic terms
cover the prefix's error, table and κ rounding, the rounding of the rotated weights, floating-point evaluation and, for
a block not yet coded, ‖y_j‖·‖Δ_j‖ by Cauchy–Schwarz. §3.10 writes them out and proves that they cover what they name
(Theorem 3.10.8); chapter 1, §1.4 describes the codes. A row is taken in when its lower bound reaches t
and left out when its upper bound is below t. Rows undecided after 256 bytes are scored from their f16 vector. This is
the **plain rule**; §3.6 gives a narrower, self-normalised interval.

*Status and sources.* `design/system.md` section 2.1 (the levels and the half-width) and section 2.2 (the final read).
The sentence on the deterministic terms said, before §3.10's proof, "(chapter 1, §1.4 describes the codes and these
terms)" (`program/soundness-rand/PROPOSED-TEXT.md`, B2).

*As built* (the code at HEAD on 24 November 2026). **The stored tan φ.** The encoder computes tan φ_j as
√(1 − cos²φ_j)/cos φ_j from a cosine clamped to [10⁻⁹, 1] and stores the first table value, or an escape, at least
(1 + 10⁻⁷) times it (`crates/liminal/src/v2/mod.rs` lines 1829–1848). The stored value is at least the true tan φ_j
if cos φ_j ≥ 10⁻⁹ and either tan φ_j ≥ τ₀(n_j) = √(10⁷·(2n_j + 8)·2⁻⁵³) (0.0005 to 0.0008 for blocks of 96 to 288
positions) or every value of the block's tan table at that rise is at least τ₀(n_j) (Lemma 3.10.2 (b), Lemma 3.10.2′),
provided the squares in the encoder's f64 sums do not underflow (Editor's query 23). The build
asserts none of these, and outside them the statement is false (Claim 3.10.13, [refuted]: with cos φ_j < 10⁻⁹ the
stored value is 10⁹ for any larger tan; with tan φ_j < τ₀ the subtraction cancels and the computed tan can be 0).
Under the model the conditions fail with probability at most 1.05·10⁻⁷⁴ (10⁻¹¹² for the rises the build makes) and
10⁻⁸⁶ at n_j = 96 and depth 8 per (row, block, rise) (Proposition 3.10.12) [computed]. An encoder repair that would
remove the conditions, and a cheaper assertion on the tables that removes the cancellation case, are to-dos in
design/roadmap.md (Open).

### 3.2 The error law

This section proves that after a Haar rotation the direction of a block's coding error is uniform, whatever the code,
and lists what an implementation must respect for the proof to apply.

**Lemma 3.2.1** (the error law). [proved, refereed] Let y be an item's block, R a Haar rotation, ō any codeword that is
a function of Ry, φ the angle between ō and Ry, and ŷ = (‖y‖²/⟨ō, Ry⟩)·Rᵀō. The error E = ŷ − y is orthogonal to y, has
norm A = ‖y‖·tan φ, and E = A·u with u uniform on the unit sphere of y^⊥ and independent of A. This holds for any
codebook.

*Proof.* ⟨ŷ, y⟩ = ‖y‖², so E ⟂ y and ‖E‖ = ‖y‖·tan φ. Let O be a rotation fixing y. Then R·Oᵀ is Haar and maps y to Ry,
so it gives the same code and the same A, and its estimate is O·ŷ (so its error is O·E, since Oy = y). So, conditional
on Ry, the law of E is invariant under every rotation fixing y. ∎

The consequence for a query is what the chapter uses. For a query weight Δ_j fixed independently of ω, Lemma 3.2.1 gives
Δ_j·E_j = A_j·‖P_{y⊥}Δ_j‖·U_j, with U_j one coordinate of a uniform unit vector in ℝ^(d_j). Blocks with separate
rotations have independent U_j given the A_j. Since ‖P_{y⊥}Δ_j‖ ≤ ‖Δ_j‖ and E U_j² = 1/d_j, sd² bounds the variance of
the level's error, with equality when every Δ_j is orthogonal to y_j. The row stores A_j, so the query knows the scale
of its error and only the sign and size of U_j are random.

**Conditions for using the lemma.** The proof needs the code to be a function of the item's own rotated vector and of
nothing else that depends on ω. The referees attach these conditions. In them v = Δ_j·y_j is the block's unknown
contribution, Ê = Δ_j·ŷ_j its estimate and b = ‖y_j‖‖Δ_j‖ its Cauchy–Schwarz bound.

- A grid step fitted on 20,000 rotated items, as `lawcheck.py` and `lvl0c.py` did, makes the codebook depend on ω
  through other items. The referee could not make this show at n = 8, but it is unproved. The repair is a per-item
  scale, or a union over the 13 grid values (c = 6.25 / 6.69 / 6.90 at n = 100 / 256 / 768).
- An estimator scale derived from rounded scalars (f′ in place of the true scale f, the κ of §3.1) adds a radial error
  (f′/f − 1)·Ê, which a width rounded up does not cover when the residual is nearly parallel to the offset and Ê is
  negative. At n = 8, |v|/b = 0.995 and a one-byte cos φ, upper-bound failures ran at 1.1 to 4 times the exact law
  (`lawmc3.py`). The repair adds η·|Ê| with η ≥ |1 − f/f′|, or brackets 1/f.
- With scalars calibrated on other rotated items, U_j is not uniform conditional on the scalars. The argument that holds
  is pointwise: the true a is a function of the item's own rotated vector, and h ≥ H_δ(a) holds pointwise when h is
  non-decreasing in ā and ā ≥ a.
- The rotation is computed in floating point. The polar factor P* of the computed P satisfies ‖P − P*‖₂ ≤ ‖PᵀP − I‖_F,
  and the error of a computed matrix–vector product paired with a code is up to n^1.5·2^−53·‖ō‖·‖q‖, so the width
  carries η + n^1.5·2^−52 as slack. Because the code is computed from the rounded product, not from P*r, the failure
  probability is at most δ·E[2^Q], with Q the number of coordinates within rounding of a quantiser boundary or of a tie
  between two grid steps: a factor of about 1 + 10⁻⁸.
- Haar is a model of a pseudo-random rotation from a 64-bit seed, so probabilities near 2^−64 mean nothing. The
  one-sided budget at N = 10⁹ and L = 4 is 2.5·10⁻¹⁹ per event, about 2^−62 (`research/design-studies/bounds3/REPORT.txt` section 8).

§3.11 corrects the reading of the last bullet (Editor's query 16), and §3.3 applies the fourth to a rounded copy of the
rotation on the query side.

*Status and sources.*

- Lemma 3.2.1 is Lemma 8 of the consolidated proofs (`research/proofcheck/CONSOLIDATED_PROOFS.md` section 5), checked in
  `research/design-studies/surge/referee.txt` section 2 (see Editor's query 1).
- The conditions: `research/design-studies/surge/referee.txt` section 2 and
  `research/design-studies/bounds3/referee/REFEREE.txt` item 3.

*As built* (the code at HEAD on 24 November 2026). The rotations are computed in floating point: `haar_rotation`
(`crates/liminal/src/util.rs` lines 298–356) accumulates m Householder reflectors in f64, m = n_j. Applying one
reflector to a row errs by at most (4m + 6)·2⁻⁵³ of the row's norm (Lemma 3.10.15), so the stored matrix R̃_j (here
the build's own matrix, not §3.3's rounded copy) is within ε_Q = (2m² + 8m)·√m·2⁻⁵³·(1 + 10⁻⁸) of an exactly orthogonal
R_j in Frobenius norm: 2.1·10⁻¹¹ at m = 96, 3.2·10⁻¹⁰ at m = 288 (Proposition 3.10.16). On a transcription of the
routine the defect ‖R̃ᵀR̃ − I‖₂, which is at most 2ε_Q + ε_Q², is 5 to 9·10⁻¹⁵ [model]. What the defect and a rounded
product add to a coded block's unread part is covered by the part of the weights' allowance e_w,j that the weights'
rounding leaves unused, for blocks of at most 438 positions (636 with combined tables), and for an uncoded block by the
factor 1 + 10⁻⁷ on the stored ‖y_j‖ up to 3,308 positions. No term of the built width is named for it, so the slack the
fourth condition above speaks of is, as built, these margins (Editor's query 22). The effect of the rounding on the law,
the factor E[2^Q] of that condition, is not treated by this account.

*Measured* [measured]. On real data the standardised error has the sphere's law, not a Gaussian's.

- Over 5.8·10⁷ nytimes (d = 255) and 4.7·10⁷ glove (d = 99) query-item pairs with 1- and 2-bit codes,
  z = (v − Ê)/(sd·‖P_{y⊥}Δ‖) has standard deviation 0.9999–1.0000, and its tail follows the sphere, not the Gaussian
  (`research/design-studies/surge/level0/lawcheck.py`):

| | Pr[\|z\| > 3]: measured / law / Gaussian | Pr[\|z\| > 4]: measured / law / Gaussian |
|---|---|---|
| nytimes | 2.53·10⁻³ / 2.54·10⁻³ / 2.70·10⁻³ | 5.01·10⁻⁵ / 5.06·10⁻⁵ / 6.33·10⁻⁵ |
| glove | 2.30·10⁻³ / 2.30·10⁻³ / 2.70·10⁻³ | 3.3–3.6·10⁻⁵ / 3.38·10⁻⁵ / 6.33·10⁻⁵ |

- At n = 8, with 3 and 4 million rotations and 1- and 3-bit codes, the one-sided frequencies at s = 0.3 to 0.9 lay
  within 2.8 standard errors of the law.
- On the 50k BioCLIP-2 index the standardised error has kurtosis 2.988, the value the block law predicts,
  3 − 6·Σ_j w_j²/(d_j + 2) (`research/design-studies/bounds3/scale_check.py`).

### 3.3 A rounded copy of the rotation on the query side

The dense Haar matrices are 9.93 MB in f64 at n = 2,048, and a query reads them once per group. This section shows
that the query may use a copy rounded to f32 or int16 while the build keeps encoding against the f64 matrix, and that
the cost is a deterministic term added to the half-width, with the constant unchanged. The point is that the codeword
and its scalars are computed from the exact product R_j·y_j, so Lemma 3.2.1 still applies to them, and the query's
rounding only perturbs the inner product it forms, by an amount Cauchy–Schwarz bounds.

**Proposition 3.3.1** (the allowance). [proved, refereed] Let the build encode block j against R_j as now:
z = R_j·y_j, ō = 𝒞(z), and κ_j and tan φ_j computed from (ō, z). Let the query hold any matrix R̃_j and compute x̃, its
floating-point value of R̃_j·Δ_j. Let ρ_R,j ≥ ‖R̃_j − R_j‖₂ and η_R,j ≥ ‖x̃ − R̃_jΔ_j‖/‖Δ_j‖. Then

    | κ_j⟨ō, x̃⟩ − κ_j⟨ō, R_jΔ_j⟩ |  ≤  ‖y_j‖·sec φ_j·(ρ_R,j + η_R,j)·‖Δ_j‖.

So if h is a valid half-width for the exact estimate, h + Σ_j (ρ_R,j + η_R,j)·‖y_j‖·sec φ_j·‖Δ_j‖ is a valid half-width
for the computed one, with the same constant and the same δ, for any data. As a share of the random term c·sd_j of
block j the allowance is at most (ρ_R,j + η_R,j)·√d_j/(c·sin φ_j).

*Proof.* κ_j⟨ō, x̃ − R_jΔ_j⟩ is at most κ_j‖ō‖·(‖x̃ − R̃_jΔ_j‖ + ‖(R̃_j − R_j)Δ_j‖), and κ_j‖ō‖ = ‖ŷ_j‖ = ‖y_j‖/cos φ_j.
The exact estimate's error is untouched, because ō, κ_j and tan φ_j are functions of R_j·y_j alone and Lemma 3.2.1 is
applied to R_j. sec φ_j is computed from the stored tan φ_j and ‖y_j‖, both rounded up, and the term increases in each.
The share is ‖y_j‖ sec φ_j·ρ_R,j·‖Δ_j‖ divided by c·‖y_j‖ tan φ_j·‖Δ_j‖/√d_j. ∎

The bound is pointwise in ω, so it may use a ρ_R,j computed from the realised matrices. It is within a factor 2 of
attained: in the referee's simulation with the worst query for each item, Δ ∝ (R̃ − R)ᵀō, the change of the estimate
reached 0.52 to 0.58 of the allowance and never exceeded it (300 items, n_j = 256 and 768, depths 1, 4 and 8, f32 and
int16) [model; `ref_e.py`].

**The build rule.** The build must go on encoding against its f64 matrix: it must not encode against R̃_j, or derive κ_j
or tan φ_j from a product with R̃_j. Otherwise the codeword is a function of R_j·y_j + (R̃_j − R_j)·y_j, and R̃_j − R_j is a
function of R_j not carried by R_j·y_j, so Lemma 3.2.1's premise fails. Proposition 3.3.1 puts no condition on R̃_j itself.
The referee asked whether the rule is necessary, and found it exact for int16 and int8 and overstated for f32.

- For the exact law it is necessary. With a grid as coarse as the entries (step 1/8 at n_j = 64) and the one-bit code
  taken from R̃y, the standardised error had mean +0.046 (90 standard errors) and Pr[> 2 sd] = 0.0234 against the law's
  0.0223; with step 2⁻¹⁰ nothing showed in 4·10⁶ draws [model; by simulation, `ref_e_build.py`].
- For a guarantee at f32 it is not. The device after Lemma 3.2.1 (a code computed from a rounded product costs a factor
  E[2^Q] on δ, Q the coordinates within rounding of a cell boundary) applies when Q is defined from z alone with the
  worst-case radius ‖N_p‖₂·‖y‖ per coordinate, N = R̃ − R: given z the code is one of 2^Q functions of z, and the lemma
  applies to each. The referee estimates E[Q] ≈ 0.35 at n_j = 768 and depth 8 (about 0.0005 at depth 1), a factor of
  about e^0.35 on δ and 0.04 in c at the deepest code [model; the referee's estimate]. That route also needs a radial
  slack of order ρ_R·sec φ·|Ê|, a tan φ rounded up by ρ_R·sec²φ (the present margin of 10⁻⁷ on tan φ is too small at
  depth 8) and the same count for near-ties between the six scales, which was not worked out. [sketch: gap named]
- For int16, E[Q] is in the hundreds and no argument is available. In the referee's simulation the realised codes from R·y and R̃·y differed for no
  item with f32 and for 1% to 62% of items with int16 [model; `ref_e.py`].

So the rule as stated is the simple sufficient one, and it costs nothing, because the build regenerates the f64 matrix
from the seed and no query reads it.

**What a rounded copy costs** (E2 of the rotations track) [computed, `theory/program/rotations/e_rounding.py`,
`out_e.txt`: one Haar matrix per size; entries rounded to nearest; the integer formats use one scale, the largest entry;
ρ_R the Schatten bound of order 128; floating point, not interval-verified; the referee reproduced the f32 and int16
rows at n_j = 256 and 768 on their own matrices and code, and did not check int8 or the other sizes]. The built code's
rms tan φ at depths 1 to 8 is 0.754,
0.365, 0.194, 0.105, 0.056, 0.029, 0.015, 0.0076 (uniform directions, n_j = 256). Allowance in Proposition 3.3.1's form, as a
percentage of c·sd at c = 7.8 and the rms tan φ:

| Block n_j | f32: ρ_R; share at depths 1 / 4 / 8 | int16: ρ_R; share at depths 1 / 4 / 8 |
|---|---|---|
| 256 (track) | 5.0·10⁻⁸; at most 0.0014% | 8.9·10⁻⁵; 0.030 / 0.18 / 2.4% |
| 256 (referee) | 5.10·10⁻⁸; 0.000017 / 0.00010 / 0.0014% | 7.4·10⁻⁵; 0.025 / 0.145 / 2.0% |
| 768 (track) | about 5·10⁻⁸; at most 0.0024% | 8.3·10⁻⁵; 0.049 / 0.28 / 3.9% |
| 768 (referee) | 5.15·10⁻⁸; 0.000030 / 0.00017 / 0.0022% | 8.2·10⁻⁵; 0.049 / 0.27 / 3.6% |

The int16 ρ_R moves by ±20% with the draw's largest entry. With the Frobenius norm in place of the certified operator
norm the shares are 4 times larger at n_j = 64 and 14 times at 768. int8 (track only) costs 8 to 13% at depth 1 on the
large blocks and is unusable from depth 4. Accumulating the product naively in f32 gives a worst case γ_n·√n of 0.75 /
4.3 / 59% at n_j = 768 and depths 1 / 4 / 8, so the product must be accumulated in f64, in exact integers, or in blocked
f32 sums with the kernel's bound as corrected in repair 4 and against the vector of repair 3 (As built).

The kernel carries such allowances in a **slot**: `ekw`, its per-block allowance for the f32 cast of the rotated
weights, which the level kernel multiplies by the decoded κ. The **slot form** of the allowance is √n_j·ρ_R,j·‖Δ_j‖
carried there, and dk_j is the relative rounding of the decoded κ_j (As built, repairs 1 and 2). Read with those
repairs: f32 on the query side is free at every block size and depth, whether through Proposition 3.3.1's form or the
slot; it halves the bytes (4.97 MB at n = 2,048). int16 quarters them (2.48 MB) and costs under 0.3% of the random term
up to depth 4 in Proposition 3.3.1's form, or 0.4 to 0.7% at depth 4 and 6 to 13% at depth 8 in the slot form. The slot
form is valid only when its term carries repair 1's factor (1 + dk_j). At HEAD the slot carries it (Lemma 3.10.7).
Nothing was timed.

*Status and sources.* The rotations track, `theory/program/rotations/CLAIMS.md` section E, and its referee,
`theory/program/rotations/referee/referee-1.md` section "E1, E2"; the track's ρ and η are written ρ_R and η_R here.
Proposition 3.3.1 is E1 of the track; the referee's verdict is "E1, the inequality: no error found" (Editor's query 15).
The necessity of the build rule is the referee's section "Is 'the build must not encode against R̃' necessary?". The
figures are E2 of the track (Editor's query 17).

*As built* (the code at HEAD on 24 November 2026). The rotations are generated in f64
(`haar_rotation`, `crates/liminal/src/util.rs` line 298). The repairs below say what the kernel must carry for the
allowance of a rounded copy. Their line numbers are updated to HEAD; the referee cited `q.rs` lines 570, 1512, 1186,
1185, 566 and 543, and `ewj` has since moved from `cluster_q2w` to `fill_rand`. The slot `ekw` has also changed in
substance (Editor's query 21).

**The referee's repairs to the use of Proposition 3.3.1** (referee items 1 to 10, in order of weight). Each is
[proved, unrefereed]: the referee's own argument, not re-read by anyone.

1. *The slot form needs the factor (1 + dk_j).* The kernel adds a per-block allowance for the f32 cast of the rotated
   weights, `ewj` in `fill_rand` (`crates/liminal/src/v2/q.rs` line 699), into the slot `ekw` (line 1824), and the level
   kernel multiplies that slot by the decoded κ (`hpar += kap·ekw`, line 1491), while the κ-rounding term is dk_j·|Ê_j|
   with Ê_j the computed block estimate (line 1490). Proposition 3.3.1 is stated with the true κ_j. Write κ_dec⟨ō, x̃⟩ −
   κ_j⟨ō, R_jΔ_j⟩ = (κ_dec − κ_j)⟨ō, x̃⟩ + κ_j⟨ō, x̃ − R_jΔ_j⟩: the first term is what dk_j·|Ê_j| covers, and the second
   needs the true κ_j ≤ κ_dec·(1 + dk_j). So the slot term √n_j·ρ_R,j·‖Δ_j‖ must be multiplied by (1 + dk_j), or
   replaced by Proposition 3.3.1's own form ‖y_j‖·sec φ_j·ρ_R,j·‖Δ_j‖ from the stored scalars, which has no decoded κ in
   it. With f32 the shortfall, about 6·10⁻⁹·tan φ·‖y‖‖Δ‖ at depth 1, lies inside the kernel's factor (1 + 10⁻⁶), which
   is worth about 2.8·10⁻⁷·tan φ·‖y‖‖Δ‖ at d = 767; with int16, about 10⁻⁵·tan φ·‖y‖‖Δ‖, it does not.
   *24 November 2026.* The code at HEAD has the factor: the slot is (`ej` + `ewj`)·(1 + `dmxj`) (q.rs line 1824), and
   Lemma 3.10.7 proves it sufficient for what the slot holds, the tables' and the weights' allowances. The build has no
   rounded copy of the rotation, so the term √n_j·ρ_R,j·‖Δ_j‖ this repair speaks of is absent (ρ_R = 0). The shortfall
   the factor removes was at most dk_j·κ̂_j·min(e_tab,j + e_w,j, |A*_j|) [proved, refereed: C8 (c)]; in the track's
   simulation its removal breaks the interval only for a coarse κ grid, a large block, ‖x_j‖/‖Δ_j‖ of 10² to 10³ and an
   estimate whose constant part is near 0, by at most 0.22% of the half-width (§3.10, the subsection "The randomised
   levels as built", Measured; `program/soundness-rand/CLAIMS.md` C8).
2. *The int16 figures in the slot.* The slot form √n_j·ρ_R,j·‖Δ_j‖ bounds Σ_p |ō_p|·|((R̃ − R)Δ)_p| since |ō_p| ≤ 1, and
   it exceeds Proposition 3.3.1's form by √n_j/‖ō‖: 2.0 at depth 1, median 2.6 (largest 3.6) at depth 4, median 3.0 to
   3.5 (largest 4.2) at depth 8 [computed, `ref_e.txt`]. The track said two to three times. So for int16 in the slot the
   allowance is about 0.05 to 0.1% / 0.4 to 0.7% / 6 to 13% of c·sd at depths 1 / 4 / 8 (n_j = 256 to 768); these figures
   supersede the track's int16 figures for any use through the slot. f32 is immaterial either way.
3. *The product's error is against x_j and the centre, not Δ_j.* The query does not form R̃Δ. It forms R̃x per group,
   casts to f32 and subtracts α times the stored rotated centre per cluster (`wmr`, line 703). So the product's error is
   η_R,j·(‖x_j‖ + |α|·‖m_j‖), not η_R,j·‖Δ_j‖, and ‖x_j‖ can exceed ‖Δ_j‖ without bound for a query near a centre. With
   f64 accumulation (η_R about 2·10⁻¹², inside the existing 4u of `ewj`) this changes nothing. For blocked f32 sums the
   bound must multiply ‖x_j‖ + |α|‖m_j‖.
4. *The kernel's f32 bound.* `cluster_q2w` uses max(n/64 + 8, 70)·u (line 766), not (n/64 + 8)·u, for a dot product of
   two f32-rounded vectors against √(Σa²·Σb²). At n = 768 that is 70u, 3.5 times the 20u behind the track's 0.02% and
   1.5% for blocked f32 sums.
5. *The centre tables.* The form with ‖Δ_j‖ holds only if the stored rotated centres and everything derived from them
   (`wmr`, `l1m`, the per-cluster centre tables) are recomputed with R̃_j; otherwise the allowance is ρ_R,j·‖x_j‖, not
   ρ_R,j·‖Δ_j‖. Rotating centres with R̃_j does not break the build rule, because a centre is not coded.
6. *The share is at the rms tan φ, not per item.* The share ρ_R√d/(c·sin φ) is unbounded as tan φ → 0, and per item the
   referee saw up to 0.0028% (f32) and 4.5% (int16) at n_j = 768, depth 8, in 300 items. What is bounded is the
   absolute allowance ρ_R·sec φ·‖y‖‖Δ‖, which for f32 is a tenth of the `ewj` term already carried.
7. *ρ_R rounded outward, and f32 without a norm.* The Schatten bound used for ρ_R is at least ‖N‖₂ in exact arithmetic
   but can sit within 10⁻¹³ of it when one singular value dominates, so it must be evaluated with a margin. For f32 no
   norm need be computed: |N_ik| ≤ 2⁻²⁴|R_ik| entrywise gives ρ_R ≤ ‖N‖_F ≤ 2⁻²⁴·‖R‖_F = 2⁻²⁴·√n_j, which is 1.65·10⁻⁶
   at n_j = 768, a share of 0.07% at depth 8.
8. *Fixed-point weights.* "η_R = 0" for an integer product covers the product alone; converting x_j to fixed point adds
   an input error of (1 + ρ_R)·κ‖ō‖·‖x_fx − x‖, which needs its own term.
9. *Widths that depend on the estimate.* Proposition 3.3.1 is for a plain width. For the self-normalised widths of
   Theorems 3.6.2 and 3.6.3 the allowance enters as Ē = Ê_computed + allowance, not as an added term.
10. *ρ_R is against the matrix the build encoded with, bit for bit.* It holds while every item, inserts included, was
    encoded with the same f64 R. `haar_rotation` is scalar f64 with its own logarithm, so regeneration is reproducible;
    a stored hash of R beside R̃ and ρ_R would make that checkable.

The track's remaining notes on use stand: a certified operator norm by ‖N‖₂ ≤ (tr (NᵀN)^p)^(1/2p), within a factor
n^(1/2p) of the truth (p = 64 by six squarings is within 1.05 at n = 768), where the Frobenius norm is too large by
about √n/2; and, for the product accumulated in f64 with R̃'s entries in f32, int16 or int8,
η_R ≤ γ_n·√n·(1 + ρ_R) with γ_n = n·2⁻⁵³/(1 − n·2⁻⁵³). The build's own matrix is itself a floating-point matrix, and
ρ_R adds to the slack ‖R − P*‖ ≤ ‖RᵀR − I‖_F already carried after Lemma 3.2.1.

### 3.4 Tails

Lemma 3.2.1 fixes the law of each error coordinate, so the failure probability of an interval is a tail probability of a
known distribution. This section gives that tail exactly, two closed bounds that are easy to invert for c, the law of
the cheapest code (a few sign bits), and a bound that holds for a whole class of queries at once. Throughout, U is one
coordinate of a uniform unit vector in ℝ^d; its density is proportional to (1 − s²)^((d−3)/2) on [−1, 1], so its tail
is lighter than a Gaussian's and ends at 1 (figure 3.1).

**The exact tail.** [proved, refereed] Pr[U ≥ s] = ½·I_{1−s²}((d − 1)/2, ½), with I the regularised incomplete beta
function. For one block over all n coordinates the right dimension is d = n − 1 (using n would move c by 0.02 at
n = 100). Every constant this chapter computes for one block inverts this tail.

**Proposition 3.4.1** (a closed tail bound). [proved, refereed] Let u be uniform on the unit sphere of ℝᵐ, m ≥ 2. For
0 ≤ s ≤ 1/√2, Pr[|u₁| ≥ s] ≤ 2(1 − s²)^(m/2).

*Proof.* Let C = {u : u₁ ≥ s}. Its measure is the volume of the cone {τu : u ∈ C, 0 ≤ τ ≤ 1} divided by ω_m. For a point
τu of the cone, ‖τu − s·e₁‖² = τ² − 2τs·u₁ + s² ≤ τ² − 2τs² + s². This is convex in τ. At τ = 1 it equals 1 − s², and at
τ = 0 it equals s², which is at most 1 − s² because s ≤ 1/√2. So the cone lies in a ball of radius √(1 − s²), and
Pr[u₁ ≥ s] ≤ (1 − s²)^(m/2). Double for the two sides. ∎

The restriction on s is needed, because for m = 2 the inequality fails from s ≈ 0.946. Since (1 − s²)^(m/2) ≤
exp(−ms²/2), the proposition sharpens the sub-Gaussian tail. Solving the exact tail instead of 2·exp(−c²/2) at the same
failure probability multiplies c by 0.741 / 0.638 / 0.537 at m = 30 and by 0.915 / 0.936 / 0.940 at m = 767, for
c = 6 / 8 / 10 [computed, `research/proofcheck/constants.py`, reproduced by the referee]. The closed bound is still worth less
than the numerical tail: for k = 10 neighbours and three levels it gives 6.25 / 6.72 / 6.93 / 6.99 at n = 100 / 256 /
768 / 1,536 against 5.99 / 6.37 / 6.54 / 6.59 [computed, `research/design-studies/surge/referee.txt` section 2].
Conjecture 2.9.5 of chapter 2 is this bound without the factor 2 (see Open).

**Proposition 3.4.2** (several blocks: a sub-Gaussian bound). [proved, refereed] For u uniform on the unit sphere of ℝᵐ,
E exp(λu₁) = ₀F₁(; m/2; λ²/4) ≤ exp(λ²/(2m)). Hence, for independent blocks with scales a_j = A_j‖Δ_j‖ and dimensions
d_j, Pr[|Σ_j a_j U_j| ≥ c·√(Σ_j a_j²/d_j)] ≤ 2·exp(−c²/2), and the Chernoff bound with the exact function is at least
as tight.

*Proof.* The series Σ_i (λ²/4)^i/(i!·(m/2)_i) is the stated function. Since (m/2)_i ≥ (m/2)^i, each term is at most
(λ²/(2m))^i/i!. Blocks use independent rotations, so by Lemma 3.2.1 the U_j are independent given the A_j. Apply
Chernoff. ∎

This bound gives 9.33 (two-sided, N = 10⁹, L = 4), the constant the code used before it took the exact tail
(§3.8, As built). The series matches Monte Carlo at m = 5 and 30 (`research/proofcheck/constants.py`).

**Proposition 3.4.3** (the sub-bit sketch). [proved, refereed] Keep the signs of the first k′ of
n_j rotated coordinates. Then cos φ = Σ_{i≤k′}|z_i|/(√k′·‖z‖) with z = R_j y_j, and as k′ → ∞ with n_j ≥ k′,
tan²φ/(π n_j/(2k′) − 1) → 1 in probability. The block error then has standard deviation close to
‖y_j‖·‖Δ_j‖·√(π/(2k′) − 1/n_j).

*Proof.* z/‖z‖ has the law of G/‖G‖ for a standard Gaussian G. By the law of large numbers (1/k′)Σ_{i≤k′}|G_i| → √(2/π)
and ‖G‖²/n_j → 1, so cos²φ·π n_j/(2k′) → 1. The denominator π n_j/(2k′) − 1 is at least π/2 − 1, so the ratio
converges. By Lemma 3.2.1 the error variance is A²·‖P_{y⊥}Δ_j‖²/(n_j − 1). ∎

E tan²φ is infinite for k′ ≤ 2, and the mean exceeds the formula by 78% at k′ = 4, 11% at k′ = 16 and 2% at k′ = 64
[computed, `research/proofcheck/misc.py` (b)]. The sketch beats a deterministic bound on the same block once k′ exceeds
c²π/2, about 100 bits at c = 8 and 157 at c = 10 (Measured).

**Theorem 3.4.4** (a bound uniform over a class of queries). [proved, refereed] Let d_j ≥ 3 and let W be a subspace of the
block of dimension k_W, fixed independently of ω. With probability at least 1 − exp(−c²/2), simultaneously for every Δ,

    |⟨E, Δ⟩| ≤ A·[ ‖P_W Δ‖·(√(k_W/d_j) + c/√(d_j − 2)) + ‖P_W^⊥ Δ‖ ].

*Proof.* |⟨u, Δ⟩| ≤ ‖P_W u‖·‖P_W Δ‖ + ‖P_W^⊥ Δ‖ since ‖u‖ = 1. The map u ↦ ‖P_W u‖ is 1-Lipschitz, and
E‖P_W u‖² = (k_W − ‖P_W y‖²/‖y‖²)/d_j ≤ k_W/d_j, so E‖P_W u‖ ≤ √(k_W/d_j). On the unit sphere of a d_j-dimensional space,
a 1-Lipschitz F satisfies Pr[F ≥ E F + t] ≤ exp(−(d_j − 2)t²/2) (Lévy; Ledoux, *The Concentration of Measure
Phenomenon*, Theorem 2.3). Take t = c/√(d_j − 2). ∎

For a union of M such subspaces, replace c² by c² + 2 ln M. The bound holds for all Δ at once, so it covers queries
chosen with knowledge of ω, provided W and the items are independent of ω. Its price is the term √k_W: the half-width,
as a multiple of A‖Δ‖, is c/√d_j for one query, √(c² + 2 ln M)/√d_j for a finite class of M queries, (√k_W + c)/√d_j
for a subspace class and √(c² + 1.39·B_z)/√d_j after B_z leaked bits (Theorem 3.5.2). The exact Beta law of ‖P_W u‖²
stays below the bound in every case tried (`research/proofcheck/misc.py` (c)). Real query offsets are
full-dimensional, so a subspace class buys little (Measured). Conjecture 2.9.4 of chapter 2 asks whether the factor
√k_W is unavoidable for every such class.

*Status and sources.*

- The exact tail: `research/design-studies/surge/level0/REPORT.txt` section 1 states it, and
  `research/design-studies/surge/referee.txt` section 2 confirmed it to six digits between tails of 10⁻³ and 10⁻¹⁹, and
  the dimension d = n − 1. No source proves it (Editor's query 2).
- Propositions 3.4.1, 3.4.2 and 3.4.3 and Theorem 3.4.4 are Propositions 10, 11 and 13 and Theorem 9 of the consolidated proofs
  (`research/proofcheck/CONSOLIDATED_PROOFS.md` section 5). `research/proofcheck/REFEREE.md` checks Proposition 3.4.1
  ("Exact tail"), Proposition 3.4.3 ("Sub-bit law: correct asymptotically in k′") and Theorem 3.4.4 ("T4"). For
  Proposition 3.4.2 see Editor's query 1, and for the wording "multiplies c by" Editor's query 3.

*Measured* [measured]. The sketch's law holds on synthetic data, and real offsets defeat subspace classes.

- On 2 million synthetic pairs the sub-bit sketch matched the prediction of Proposition 3.4.3 to three digits
  (`research/guarantees-per-bit/exp_d.py`).
- On the 200k BioCLIP-2 subset, real query offsets are full-dimensional in the whitened blocks (participation ratio 103
  of 128 and 160 of 256), so a subspace class gives a width of 0.88–0.99 of plain Cauchy–Schwarz against 0.47–0.71 for
  the per-query bound (`research/guarantees-per-bit/REPORT.md`).

### 3.5 What a probability over the seed promises

Every guarantee in this chapter is a probability over ω for a query fixed before ω is drawn. This section says what that
promises. It asks how far the promise extends: to a client that adapts its queries to earlier answers, to a client that
sees more than answers, and to a decoder with its own randomness; and it states the union bound over (item, level)
events that every later guarantee uses. One answer limits everything else: against a client that reads the seed no
randomised guarantee holds except the class-uniform bound of Theorem 3.4.4. What Lemma 3.2.1 needs of the rotation's
distribution, what a seed with finitely many values can promise, and the fact that the seed as built is a public
constant are the subject of §3.11, at the start of Part II.

**Theorem 3.5.1** (adaptive queries, d = 0). [proved, refereed] Suppose Pr_ω[R(q, t, ω) ≠ S(q, t)] ≤ ε
for every (q, t) fixed independently of ω. Let a client issue n_q queries, each a function of its own coins and the
earlier answers, with the coins independent of ω. Then Pr[some answer is wrong] ≤ n_q·ε.

*Proof.* Fix the coins. Let (q*_i, t*_i) be the queries the client issues when answered by the exact oracle S. They do
not depend on ω. Let F_i = {R(q*_i, t*_i, ω) = S(q*_i, t*_i)}. On F_1 ∩ … ∩ F_{i−1} the real answers so far equal the
exact ones, so the real i-th query is (q*_i, t*_i). A first wrong answer at step i therefore implies the complement of
F_i. Apply the union bound and average over the coins. ∎

The proof uses that a correct answer is unique, so it does not extend to d > 0. [proved, unrefereed] With d > 0 and
randomised certificates, whether an item in the band [t − d, t) is returned depends on its estimate and so on ω, and a
binary search on t reads the estimate. The fix is a seed-independent answer rule, either d = 0 or band items decided
from a public deterministic code, whose cost was not measured.

**Theorem 3.5.2** (leakage). [proved, refereed] If the client also observes side information whose
whole transcript takes at most 2^(B_z) values, then Pr[some answer is wrong] ≤ 2^(B_z)·n_q·ε. With ε proportional to
exp(−c²/2), replacing c² by c² + 2·B_z·ln 2 restores the bound.

*Proof.* For each transcript value z define the ideal sequence by running the client against S with side information
z. These are 2^(B_z)·n_q queries fixed independently of ω. If all are answered correctly, the real run follows the
ideal sequence of the real transcript and every answer is correct. Apply the union bound. ∎

Latency and bytes read depend on ω, so a client that adapts on them needs Theorem 3.5.2. The bound is close to tight: a
constant of 8 falls to about 130 leaked bits (Measured).

**Theorem 3.5.3** (query-time randomness does not help). [proved, refereed] Fix the bytes read for an
item, and let F be the set of vectors that store those bytes. If min_F q·x′ < t ≤ max_F q·x′, any decoder, randomised
or not, that reads no more errs with probability at least ½ on some corpus.

*Proof.* Take x₁, x₂ ∈ F on opposite sides of t. The decoder's input is identical on the two corpora, so it includes the
item with the same probability p. Its error probabilities are 1 − p and p. ∎

The argument is the indistinguishability argument of chapter 2's Theorem 2.6.1, applied to a randomised decoder. So
randomness at query time cannot replace bytes; the randomised levels gain from randomness drawn at build time, before
the data are coded.

**Remark** (public seed). [proved, refereed] Theorems 3.5.1 and 3.5.2 need the client's coins, and the corpus, to be
independent of ω. A party that reads the seed is outside Theorem 3.5.1, makes Theorem 3.5.2 vacuous, and faces a scheme
that is deterministic to it, so Theorem 3.5.3 applies and no guarantee below the deterministic certificate can hold
against it. With live ingest, someone who reads the seed can insert items built to fail for a fixed query, which none
of these results covers. Centres refitted from a corpus that contains such items make other items' residuals depend on
ω, so a new rotation must be drawn whenever centres are refitted. Theorem 3.4.4 is the only result that holds for
seed-dependent queries, provided W and the items are independent of ω.

**Proposition 3.5.4** (union over undecided items). [proved, refereed] Let 𝒰 be a set of (item,
level) pairs that does not depend on ω, such that every decision outside 𝒰 is correct for every ω. If each randomised
interval fails with probability at most 2·exp(−c²/2), then Pr[some decision is wrong] ≤ 2·|𝒰|·exp(−c²/2).

*Proof.* A wrong decision occurs at a pair in 𝒰 whose interval fails. 𝒰 is fixed, so the union bound applies. ∎

This is how per-event budgets become the answer's ε: §3.6 and §3.7 choose 𝒰 and the side of each event. A
deterministic certificate computed on seed-rotated codes depends on ω and cannot define 𝒰. Because 𝒰 depends on
(q, t), the proposition bounds a failure probability reported for the query, not one promised before it.

*Status and sources.*

- Theorems 3.5.1, 3.5.2 and 3.5.3, the remark on the public seed and Proposition 3.5.4 are Theorems 5, 6 and 7, a remark and
  Proposition 12 of the consolidated proofs (`research/proofcheck/CONSOLIDATED_PROOFS.md` section 5). The referee's
  checks are in `research/proofcheck/REFEREE.md`: "T1", "T2: the side information must be the whole transcript", "T3",
  "T1–T4 and the public seed" and "Other checks" (Proposition 3.5.4's remark; Editor's query 1). The remark also draws on
  `research/design-studies/surge/referee.txt` section 1, as does the sentence on latency. Theorem 3.5.1 leaves inserts out
  (Editor's query 10).
- d > 0: `research/guarantees-per-bit/REPORT.md` ("d > 0 is not adaptively safe", tagged there "measured + proved" and
  not independently verified); `research/proofcheck/REFEREE.md` confirms only that Theorem 5 fails as written for d > 0.

*Measured* [measured]. Leakage bounds are close to tight (`research/guarantees-per-bit/exp_b.py`). Predicting one item's
error from B_z leaked sign bits of its error vector reaches 3.0 / 5.6 / 8.4 / 10.3 / 11.0 sd at B_z = 16 / 64 / 256 /
1,024 / 4,096 for n_j = 128 (deterministic ceiling 11.3), and 3.1 / 6.0 / 10.0 / 13.6 / 15.2 for n_j = 256
(ceiling 16.0). A constant of 8 therefore falls to about 130 leaked bits, and 10 to 250–900. What the randomised
levels buy over the deterministic certificate, the only one that holds against a party that reads the seed: at 1M an
index with no randomised level (ε = 0, deterministic levels to 256 B) takes 1.1–1.2 times as long at 0.01% answers
and 2.0–2.3 times at 10–75% (chapter 5 §5.2, Measured; `research/eps0-deterministic/REPORT.md`).

### 3.6 Exact k-NN: a union over k items

An exact k-NN query returns the k best visible rows, and a randomised level may drop a row only when its upper bound
falls below the running k-th best score t̂. This section shows that only k·L events matter: the upper bounds of the true
top k at each level. If none of those fails, no true neighbour is dropped, whatever the other rows' intervals do.
An **entity** is one object of the corpus, which may be stored as several rows (spilled copies, versions). The section
then lists the conditions a search must meet for this to hold, what a user sees when it fails, and the constants; the
subsection gives a narrower interval, built on the centre correction of chapter 1.

**Theorem 3.6.1** (a k-NN needs a union over k items). [proved, refereed]

*Setting.* The corpus, the centres and the assignment, the visible set V after every filter and the query q are fixed
independently of the rotation, which is Haar. s(x) is the one score function used for full reads, and 𝒯_k is the
first k entities of V in the order (s descending, id ascending). c is fixed before the query from (n, k, L, ε) only.
For each item and level, the upper bound U_ℓ(x) is computed from q, the item's level-ℓ code and scalars, per-cluster
constants and c, and from nothing else.

*Algorithm class.* (a) Every threshold t̂ used in a drop test is at most the k-th largest s among distinct visible
entities scored exactly so far (−∞ with fewer than k). (b) An item is discarded only by the strict test U_ℓ(x) < t̂, or
by a bound that holds for every rotation. (c) Every visible item not discarded is scored exactly. (d) The result is the
first k scored entities in the same order.

*Claim.* Pr_ω[result ≠ 𝒯_k] ≤ Σ_{x* ∈ 𝒯_k} Σ_ℓ Pr[U_ℓ(x*) < s(x*)] ≤ k·L·δ.

*Proof.* t̂ ≤ s_k always, by (a), because t̂ is the k-th best of a subset. If no upper bound of a member of 𝒯_k fails,
then U_ℓ(x*) ≥ s(x*) ≥ s_k ≥ t̂ for every x* ∈ 𝒯_k, so by (b) no member is discarded, by (c) all are scored, and by (d)
the result is 𝒯_k. Apply the union bound over the fixed set 𝒯_k × levels, which is Proposition 3.5.4 with 𝒰 = 𝒯_k ×
levels. ∎

For each fixed pair (x*, ℓ) the failure event is a function of ω alone, defined whether or not the algorithm evaluates
that bound, and the implication "answer wrong ⇒ some such event" holds one rotation at a time. Which bounds are
evaluated, in what order and against which t̂ therefore cannot matter, and t̂ may depend on ω. Six conditions, each of
which can break the theorem when left out, make the algorithm class concrete:

1. t̂ counts distinct entities. If one entity can be scored through two rows
   (spilled copies, two versions of an upserted item, a deleted or suppressed row), the k-th best over rows can exceed
   s_k.
2. The drop test is strict, with one order; "≤ t̂" can drop a tied neighbour.
3. The bound bounds the score that full reads compute, bit for bit.
4. One event per bound direction. A level that uses the uncorrected estimator in the kernel and the centre-corrected one
   in the re-check has two events, so L = 4 and c = 6.02 / 6.41 / 6.58 in place of 5.99 / 6.37 / 6.54.
5. No randomised lower bound may raise t̂ or admit an item, and no randomised bound may skip a cluster.
6. The filter is independent of the rotation. A filter built from an exact-mode result is fine with its ε added; one
   built from an approximate-mode result voids the bound.

The bound must also be centre-corrected at level 1. A width of c·‖Δ‖·sd applied to the estimator without the centre
term e_m (Theorem 3.6.2 (i)) is unsound, because that estimator's error is A·‖P_{r⊥}q‖·U with ‖P_{r⊥}q‖ up to 1, and
‖Δ‖ bounds it only for the centre-corrected estimator (Measured).

**What the guarantee says.** Because the theorem uses only the upper bounds of 𝒯_k, one side of each interval suffices,
and the union is k·L one-sided events. The guarantee, in words, is this: with probability at least 1 − ε over ω the
result is exactly the k best visible items, and every returned score is exact in every case. What a user could see with
probability ε is one or more true neighbours missing, each replaced by the next best item; never a wrong score and never
an invisible item. A missing item's score is below the deterministic upper end computed at its drop. The miss repeats on
every run of that query, and for every viewer whose top k contains the item, until the item is re-encoded. Theorem 3.5.1
applies because 𝒯_k is unique.

**Five further facts about the union.**

- *The union over k is tight* [model]. By example, k matches tied at the k-th score with unrelated residuals
  fail nearly independently, and by simulation a toy with the oracle constant c(|S|) fails at 0.093–0.101 at ε = 0.1
  (`simcap.py`, n = 16, 40,000 seeds).
- *Levels* [proved, unrefereed]. An item is dropped once, so its drop events at different levels are disjoint, and the
  only slack is the split of ε across levels, which is sound for any fixed weights.
- *Gaps between neighbours, as a constant* [refuted]. The i-th neighbour is lost only if its bound fails by the gap
  s_i − s_k as well, but the gaps are unknown until the answer is known. A rank-dependent rule is unsound, a posterior
  check on the returned gaps is unsound because losing a tied neighbour makes the gaps look safe, and lowering t̂ to
  manufacture a gap is the same as raising c. The most the gaps could give is c(kL) − c(L): 0.26 / 0.31 / 0.34 at
  k = 10 and 0.50 / 0.61 / 0.67 at k = 100, for n = 100 / 256 / 768.
- *Independence across items under one rotation* [refuted]. Two items' errors are images of fixed vectors under one
  Haar isometry, so their Gram matrix is fixed by the codes. Their correlation grows with the residuals' cosine
  (Measured). Independence would not help in any case, because for independent events Pr[union] ≥ sum − sum²/2, so the
  union bound loses only a factor 1 − ε/2.
- *One-sided tail* [proved, unrefereed; see Editor's query 12]. Theorem 3.6.2's upper end needs only the event v − Ê ≤
  ξ√(b² − v²): the left side minus the right is decreasing and then increasing in v, so the event implies that v is at
  most the larger root. The surge referee found that with the upper event alone the formula's end is wrong when Ê > b
  and right only with the cap at b (below Theorem 3.6.2), so the one-sided constants are sound only with that cap.

Together the one-sided tail and an uneven split of ε over levels are worth about 1% of bytes and 5–12% of first-level
survivors on glove, because the 1-bit pass over every item is 89% of the bytes [model, from the level-0 counts].

**Constants for k-NN** [computed; `research/design-studies/surge/level0/consts.py`, reproduced in `research/design-studies/surge/referee.txt`
section 2; the rows "all N = 10⁹ × 3, one-sided", "k = 10 × 3, one-sided" at n = 1,536 and "k = 10 × 4" from the
referee's recomputation; the row "level 1 holds 0.9ε" from `reports/surge/bounds2/consts2.py`]. ε = 10⁻⁹ unless
stated; one rotation over all n dimensions.

| Events | sub-Gaussian | n = 100 | n = 256 | n = 768 | n = 1,536 |
|---|---|---|---|---|---|
| all N × 5 levels, two-sided (before) | 9.35 | 7.48 | 8.36 | 8.79 | 8.90 |
| all N = 10⁹ × 3, one-sided | 9.22 | 7.41 | 8.26 | 8.66 | 8.77 |
| k = 10 × 3, two-sided | 7.05 | 5.99 | 6.37 | 6.54 | 6.59 |
| k = 10 × 3, one-sided | 6.95 | 5.92 | 6.28 | 6.44 | 6.49 |
| k = 10 × 3, one-sided, level 1 holds 0.9ε | 6.80 | 5.81 | 6.15 | 6.30 | |
| k = 10 × 4, two-sided (condition 4) | 7.09 | 6.02 | 6.41 | 6.58 | 6.63 |
| k = 100 × 3, two-sided | 7.36 | 6.23 | 6.66 | 6.86 | 6.91 |
| k = 1,000 × 3, two-sided | 7.67 | 6.44 | 6.94 | 7.16 | 7.22 |
| k = 10 × 3, two-sided, ε = 10⁻⁶ | 5.98 | 5.16 | 5.38 | 5.47 | 5.50 |
| deterministic cap √(n − 1) | | 9.95 | 15.97 | 27.69 | 39.18 |

At n = 100 the sub-Gaussian 9.35 is 94% of the deterministic cap, which is why it pruned nothing. A guarantee over
100,000 queries at 10⁻⁹ in total needs c = 7.00 / 7.68 / 7.99 at n = 100 / 256 / 768. The union over k in place of N
saves about 2 in c at n = 768.

#### The centre-corrected, self-normalised interval

The plain rule bounds the error by its largest standard deviation, which Lemma 3.2.1 reaches only when Δ is orthogonal to
the block. But the error's scale is A·‖P_{r⊥}Δ‖, and ‖P_{r⊥}Δ‖ shrinks exactly when Δ is aligned with the residual, that
is when the unknown v = Δ·r is large. Writing the scale in terms of v turns the failure event into a quadratic
inequality in v, whose solution is a narrower interval at the same constant.

**Theorem 3.6.2** (the centre-corrected, self-normalised interval). [proved, refereed] Consider one rotated block over
the residual, y = r, with centre m.

(i) *Centre correction.* Take Δ = q − αm with α = q·m/‖m‖², fixed per (query, cluster) and independent of ω. Then
q·x = q·m + α·(m·r) + Δ·r with m·r known, and ‖Δ‖ = √(1 − (q·m̂)²) ≤ 1 for unit q (chapter 1's Lemma 1.1.1 and
Proposition 1.1.3 (a)). The estimate of Δ·r is
f⟨ō, Rq⟩ + α(e_m − m·r), where f = ‖r‖/⟨ō, R r̂⟩ and e_m = m·r − f⟨ō, Rm⟩ is one stored scalar per item.

(ii) *Self-normalised width.* With v = Δ·r the unknown and b = ‖r‖‖Δ‖, ‖P_{r⊥}Δ‖² = ‖Δ‖² − v²/‖r‖², so the event
|U| ≤ c/√d is exactly the event |v − Ê| ≤ ξ·√(b² − v²), with ξ = c·tan φ/√d. Solving the quadratic gives the interval
ends (Ê ± ξ√((1 + ξ²)b² − Ê²))/(1 + ξ²).

(iii) The same formula with ξ = tan φ is a deterministic interval, which holds for every rotation and contains the
randomised one whenever c ≤ √d.

*Repaired statement of (ii), upper end.* On the event |U| ≤ c/√d of the item's level-ℓ code, with ξ ≥ c·tan φ/√d,
b̄ ≥ ‖r‖‖Δ‖ and Ē ≥ Ê: v ≤ b̄ if Ē ≥ b̄; otherwise v ≤ min(b̄, (Ē + ξ√((1 + ξ²)b̄² − Ē²))/(1 + ξ²)) when the root is
real, and the item is kept when it is not.

*Proof of (ii).* By Lemma 3.2.1 the error of Ê is A·‖P_{r⊥}Δ‖·U, and A·‖P_{r⊥}Δ‖ = ‖r‖tan φ·√(‖Δ‖² − v²/‖r‖²) =
tan φ·√(b² − v²). So |U| ≤ c/√d is the stated event. Squaring gives (1 + ξ²)v² − 2Êv + Ê² − ξ²b² ≤ 0, whose roots are
the stated ends. ∎

The referee's three repairs are these. A negative discriminant, Ê² > (1 + ξ²)b², means the event has failed, and the
formula gives no number, so the item is kept or the deterministic interval is used. The upper end increases with Ê
only while Ê ≤ b, so rounding Ê up narrows the bound beyond b, and the end is set to b there. With only the upper event,
the formula's end is wrong when Ê > b (1,931 of 20,000 cases, by up to 0.40·b), and the cap at b makes it right in all
cases; the one-sided k-NN constants need that cap.

The level-0 report also claimed a backstop: a missed neighbour satisfies q·x* < t̂ + (√d − c)·‖Δ‖·sd(x*). That holds
for the plain width [proved, refereed]. For the self-normalised width it is [refuted]: the gap between the deterministic
and randomised ends exceeds (√d − c)·sd in 32% of random cases with Ê < 0 and 0.8% with Ê > b, by up to 8.9 times
(b = 1, ξ = 0.3, tan φ = 0.5, Ê = −1.044: ends −0.675 and −0.956, gap 0.280 against 0.200), and never for 0 ≤ Ê ≤ b. What
holds with certainty is that a missed neighbour's score is at most its deterministic upper end; the closed-form gap holds
when 0 ≤ Ê ≤ b (Editor's query 7).

At the same constant Theorem 3.6.2 cuts survivors by 1.2 to 2.2 times on glove (Measured).

**Theorem 3.6.3** (Theorem 3.6.2 for several blocks; R8). [proved, refereed] Let Θ_j = d_j b_j²/a_j², Θ = Σ_j Θ_j =
Σ_j d_j/tan²φ_j, which does not depend on the query, and ξ² = c²/Θ with c ≥ c*. On the event {v − Ê ≤ c × true sd},
v ≤ (Ê + √(c²·sd²·(1 + ξ²) − ξ²Ê²))/(1 + ξ²) if Ê² ≤ sd²·Θ, and v ≤ Σ_j b_j otherwise. The lower end is the mirror
image.

*Proof.* The true variance is sd² − Σ_j v_j²/Θ_j, and Σ_j v_j²/Θ_j ≥ v²/Θ by Cauchy–Schwarz. If v > Ê, squaring gives a
quadratic in v whose larger root is the bound. If v ≤ Ê, the bound is at least Ê exactly when Ê² ≤ sd²·Θ; otherwise use
|v| ≤ Σ_j b_j ≤ √(sd²·Θ). ∎

The theorem needs c*, not the item's own constant, because the true shares are unknown, and its event differs from the
plain interval's, so taking the smaller of the two costs a second event (Editor's query 13). At Ê = 0 it is the plain
width divided by √(1 + ξ²). On real data ξ² is small at the later levels, because the finely coded blocks dominate Θ
(Measured), so it is not built: it saves 0.6% of bytes for a square root and a division per item per level.

*Status and sources.*

- Theorem 3.6.1 is Theorem A of the level-0 report (`research/design-studies/surge/level0/REPORT.txt` section 1), as
  repaired by the referee (`research/design-studies/surge/referee.txt` section 1), who also lists the six conditions and
  wrote the guarantee in words. The five further facts are the second pass's (`research/design-studies/surge/bounds2.txt`
  section 2).
- Theorem 3.6.2 is Theorem B of the level-0 report (section 1); (i), (ii) as repaired and (iii) are refereed in
  `research/design-studies/surge/referee.txt` section 3, which checked the two-sided solution set against a grid in
  20,000 random cases with no mismatch and gives the three repairs and the backstop's counter-example.
- Theorem 3.6.3 is R8 of the third constants pass (`research/design-studies/bounds3/REPORT.txt` section 2), refereed in
  `research/design-studies/bounds3/referee/REFEREE.txt` item 10 ("no errors found") and checked on 200,000 random cases
  (`checks.py`).

*Measured* [measured]. The theorem's algorithm class behaves as proved, the uncorrected width does not, and the
self-normalised interval cuts survivors by 1.2 to 2.2 times at the same constant.

- A Monte Carlo on Theorem 3.6.1's algorithm class (`research/design-studies/surge/referee_work/thmA_mc.py`: n = 16,
  1,501 items, 12 clusters, k = 5, two levels, 60% visible, a tie at rank k, 8 queries × 3,000 rotations, c = 2.2). Some
  true neighbour's bound failed in 0.1042 of runs against k·L·δ = 0.1085, the answer was wrong in 0.0102 (serial) and
  0.0064 (two thread-local thresholds), and no answer was wrong while every true neighbour's bound held, in 24,000 runs
  of each.
- In the same Monte Carlo the level-1 width without the centre term gave 810 wrong answers with every correct bound
  holding. On glove, where ‖Δ‖ = 0.80, its effective constant is 4.80 in place of 6, a per-event tail of 1.9·10⁻⁷
  against a budget of 1.7·10⁻¹¹ (11,500 times); on nytimes, at ‖Δ‖ = 0.93, it is 27 times
  (`research/design-studies/surge/referee.txt` section 2).
- [model; by simulation] Two items' normalised errors under one rotation correlate 0.00 / 0.02 / 0.09 / 0.38 / 0.77 /
  0.92 at residual cosine 0 / 0.3 / 0.6 / 0.9 / 0.99 / 0.999 (`pairdep.py`, n = 100, 1 bit, 400,000 rotations).
- On glove (N = 1,183,514, k = 10, all clusters scanned) the interval of Theorem 3.6.2 cuts survivors by 1.2 to 2.2
  times at the same constant (`research/design-studies/surge/level0/lvl0c.py`). With the plain width the 2-bit level
  leaves 105k survivors at c = 9.35; with Theorem 3.6.2 at c = 6 it leaves 5.8k, and the 1- and 4-bit levels leave 131k
  and 56. Around c = 6 to 9 each unit of c roughly doubles the 2-bit survivors. On nytimes (N = 290,000) the 2-bit
  level leaves 23.8k at 9.35 plain and 3.57k at 6.5 with Theorem 3.6.2.
- On the 50k BioCLIP-2 dump ξ² is 0.092 / 0.079 / 0.012 / 0.0008 at the four levels.

### 3.7 Threshold sets

A threshold query returns every visible row scoring at least t. It cannot use Theorem 3.6.1, because an error at any row
can change the answer, so the union runs over every row that reaches a randomised level. This section shows that each
row has one harmful side (Theorem 3.7.1), so only one tail of each interval is paid for; that the constant may depend on
counts seen during the query (Theorems 3.7.2 to 3.7.4), which moves the union towards the rows actually near t; and what
the resulting constants are worth.

*Setting.* V is the viewer's visible set, S = {x ∈ V : q·x ≥ t}, and U₀ ⊆ V is the set of visible items that reach a
randomised level, which must not depend on ω. At level ℓ an undecided item is excluded if Ê + c_ex·sd < t, certified in
if Ê − c_in·sd ≥ t, and otherwise passed on; after level L it is read exactly. This is the **mixed rule**. Verifying
every admitted item instead costs at least one exact read per match, which rules it out for large answers (Measured).

**Theorem 3.7.1** (one harmful side). [proved, refereed] A match is decided wrongly only through its upper bound, and
a non-match only through its lower bound. Hence

    Pr[R ≠ S] ≤ L·( |S ∩ U₀|·δ(c_ex) + |U₀ \ S|·δ(c_in) ).

*Proof.* Union bound over the (item, level) pairs of U₀, one event each; U₀ is fixed (Proposition 3.5.4). ∎

Three consequences follow. The all-items constant is c(N₀L) taken one-sided, which is 8.61 / 8.72 / 8.83 at n = 512 /
768 / 1,536 with five levels instead of 8.68 / 8.79 / 8.90. Any pair (c_ex, c_in) with the displayed sum at most ε is
sound. And because N₀ is known before any randomised decision and is the same for every seed, Proposition 3.5.4 already
lets the constant be chosen per query from N₀. That lowers c by about ln(N/N₀)/c: 0.26 at N₀ = N/10 and 0.53 at N/100.
On the 50k dump this gains little, because most rows reach a randomised level (Measured).

**Theorem 3.7.2** (self-bounding exclusion). [proved, unrefereed] Let c_x(·) be the constant with count × L × δ = ε_ex.
Let the algorithm, at each exclusion, use any constant at least c_x(𝒩), where 𝒩 is the number of items of U₀ not yet
excluded. Then Pr[some match is excluded] ≤ ε_ex, for any order of work and any number of re-tests.

*Proof.* Let c₀ = c_x(|S ∩ U₀|), a number that does not depend on the seed, and G the event that every match's upper
bound at constant c₀ holds at every level; Pr[not G] ≤ ε_ex. Take the first wrong exclusion in execution order. Before
it no match was excluded, so 𝒩 ≥ |S ∩ U₀| and the constant used was at least c₀. An upper bound that fails at a larger
constant fails at c₀, so G fails. The bad event therefore lies inside not-G. ∎

The data-dependent constant needs no union over its possible values, because the only event used is the fixed event G;
the argument is the first-failure argument of Theorem 3.5.1. Its weakness is that 𝒩 counts everything not yet excluded,
which on weak first levels is far above |S|.

**Theorem 3.7.3** (cap grid for exclusion). [proved, unrefereed] Take caps M_j = M₀·2^j and constants c_j with
L·δ(c_j) = ε₀/M_j. Run the query at c_j, giving R_j, and accept if |R_j ∩ U₀| ≤ M_j, otherwise go to the next cap. Assume
no non-match is admitted, which holds with certainty when admitted items are verified and on Theorem 3.7.1's certify-in
event under the mixed rule. Then Pr[the accepted result differs from S] ≤ 2.1·ε₀ when caps are tried in increasing order
from M₀ = 64, and ≤ 3.1·ε₀ for any order or starting cap.

*Proof.* Fix j and let F_j be the number of matches whose upper bound fails at c_j; E F_j ≤ |S|·ε₀/M_j and
|R_j| ≥ |S| − F_j. If |S| ≤ M_j, Pr[R_j ≠ S] ≤ |S|·ε₀/M_j. If |S| > M_j, acceptance needs F_j ≥ |S| − M_j ≥ 1, and Markov
gives ε₀(|S|/M_j)/(|S| − M_j), which is at most (1 + 1/M_j)·ε₀ at the cap just below |S| and at most 2ε₀/M_j at lower
caps. In increasing order the search stops at the first cap ≥ |S| at the latest, so the sum over caps is
ε₀(1 + 1 + 1/M₀ + 4/M₀). In any order the caps above |S| add a geometric series, for a total of ε₀(2 + 1 + 5/M₀). ∎

Markov is used because near-duplicate matches fail together: under one rotation two items' errors correlate strongly
when their residuals are nearly parallel (§3.6, Measured). The result is c_ex = c(about 4.2·|S ∩ U₀|·L) with the whole
of ε, or 8.4·|S ∩ U₀|·L with half, and no dependence on N. A toy shows the factor 2.1 cannot be dropped (Measured).

**Theorem 3.7.4** (band rule, both sides). [proved, unrefereed] for the plain width; [sketch: gap named] for its use. Fix
nominal scales s̄_ℓ(x) that do not depend on the seed and do not increase in ℓ, and a bracket β ≥ 1. An item whose
realised scale exceeds β·s̄ uses the all-items constant c_far at that level; otherwise its scale is raised to at least
s̄. Let L·N₀·δ(c_far) = ε₀, δ(c_acc) = ε₀/(2·𝒥·L(L + 1)) with 𝒥 the number of caps, and c_min =
(β·c_far + c_acc)/(1 + β). At level ℓ use c_ℓ = max(c_min, c(M)) with L·δ(c(M)) = ε₀/M for a cap M, on both sides, and
accept the level if the number D_ℓ of items still undecided after it is at most M. Then Pr[some wrong decision] ≤ 6ε₀.

*Proof.* For item x, level ℓ and constant c, let p_x = |q·x − t|/s̄_ℓ(x), which is seed-free.
(i) Far or badly coded items: if p_x > β(c_far − c), a wrong decision at c needs a harmful error beyond
c + p_x/β > c_far. These events do not depend on c, and their union over items and levels has probability at most ε₀.
(ii) Near items, P = {p_x ≤ β(c_far − c)}, form a seed-free set of size n_P that does not increase in c. Each is wrong
with probability at most δ(c). A near item is decided at or before level ℓ only if some level's error exceeds
c_min − β(c_far − c) ≥ c_acc in absolute value, since scales at earlier levels are at least s̄_ℓ. So the number Y of near
items not left undecided has E Y ≤ 2ℓ·δ(c_acc)·n_P.
(iii) If n_P ≤ 2M the near items contribute at most (n_P/M)·ε₀/L; summed over the caps where this holds (an upper set of
a doubling grid, with n_P non-increasing) that is at most 4ε₀/L per level. If n_P > 2M, acceptance (D_ℓ ≤ M) forces
Y ≥ n_P/2, with probability at most 4ℓ·δ(c_acc) by Markov; summed over caps and levels this is at most ε₀.
Every event is defined per (item, level, cap) and does not depend on which items reached the level, so the rule for
choosing caps is free. The total is 6ε₀. Only per-item laws are used, each conditional on that item's own rotated
vector, never a joint law. ∎

The result is c_ℓ = max(c_min, c(12·L·D_ℓ)), with a floor of 8.12 / 8.21 / 8.30 at n = 512 / 768 / 1,536, five levels
and β = 1.4. Two gaps are named. β needs a seed-free bracket on tan φ per level; at n = 768 the measured spread of tan φ
makes β = 1.4 safe for 1–4 bits and calls for care at 6 (Measured). And the proof is written for the plain width;
Theorem 3.6.2's width needs the same steps in its own units. The floor is an artefact of using Markov with no joint law.
The third pass notes that T3 and T4 (Theorems 3.7.3 and 3.7.4) carry over to block rotations, because their proofs use
only each item's own law, which is still symmetric and log-concave, and that their constants are the second pass's to
within 0.01, because the four-block worst case equals the single-sphere tail to 0.001
(`research/design-studies/bounds3/REPORT.txt` section 6). Step (ii) is transcribed as written (Editor's query 5).

**Proposition 3.7.5** (expected wrong decisions). [proved, unrefereed] For a fixed constant c and one level,
E[number of wrong decisions] ≤ K·δ(c)·E[number left undecided], with K = 2/(1 − 2δ(c)).

*Proof.* The sphere coordinate has a symmetric log-concave density, so δ(a + b) ≤ 2δ(a)δ(b). An item at distance p sd
from t is wrong with probability at most δ(c + p). If p ≤ c it stays undecided with probability at least ½ − δ(c). If
p > c it stays undecided with probability δ(p − c) − δ(p + c), and δ(c + p) ≤ 2δ(c)δ(p − c). ∎

The natural rule built on it, δ(c) = ε/(K·L·D_ℓ), a union over the undecided with no floor, is a [conjecture]: sound up
to a small factor. The missing step is a lower-tail bound for D_ℓ under one shared rotation that beats Markov; a
second-moment bound would do if the near-threshold items contain no large group of near-duplicates. In a toy it never
failed above ε (Measured). With near-independent items a level at constant c fails with probability about
(undecided after the level)/c² × δ(c), so at the last level with 10⁷ exact reads and a fifth of ε, at n = 768, no
analysis of this decision rule can go below c ≈ 7.7–7.8 [model]. T4 proves 8.5 there and the all-items constant is
8.72, so the whole prize is about 10% of exact reads.

Three further statements of the second pass are [proved, unrefereed].

- *Tolerance d.* Certify in when the lower bound reaches t − d and exclude when the upper bound is below t. The unions
  are unchanged, because they run over matches above t and non-matches below t − d. An item is undecided at level ℓ
  only if its estimate lies in a window of width (c_in + c_ex)·sd_ℓ − d, so a level with (c_in + c_ex)·sd_ℓ ≤ d leaves
  nothing undecided, and d is worth d/(2·sd_ℓ) units of c at level ℓ. The answer is then no longer unique, so
  Theorem 3.5.1 and a filter built from another vector result lose their proofs.
- *Expected errors.* "Expected number of wrongly decided items ≤ ε" has the same constant as "probability of any error
  ≤ ε", because the union bound is the expectation. A per-item guarantee at ε_item = 10⁻⁹ has constant c(L) =
  6.14 / 6.18 / 6.22 at n = 512 / 768 / 1,536, independent of N, and by Proposition 3.7.5 the expected number of wrong
  items in a query is at most 2ε_item × (undecided after the first level). For a 10⁸ answer the probability that some bit
  is wrong is then bounded only by 0.4.
- *Filters.* Every count above runs over visible items, so the all-items constant becomes c(N_V·L), 7.92 at n = 768 for
  10⁶ visible items against 8.66 for all 10⁹
  (both one-sided with three levels, as in §3.6's table; the threshold table below has five). With the all-items
  constant each decision depends on one item, so a result masked per viewer equals the result computed over the visible
  set, for every seed. With count-based constants (T1(c), T3, T4) the constant depends on other items, so on a failing
  seed a visible bit could depend on invisible data, and a cached result masked per viewer should be made only with the
  all-items constant.

**Constants for thresholds** [computed, `reports/surge/bounds2/consts3.py`; N = 10⁹, ε = 10⁻⁹, five levels, one
rotation over all n dimensions]. T1(c) is Theorem 3.7.1 with the constant chosen from N₀.

| Union | sub-Gaussian | n = 512 | n = 768 | n = 1,536 |
|---|---|---|---|---|
| N × 5, two-sided (before) | 9.35 | 8.68 | 8.79 | 8.90 |
| T1: all N, harmful side only | 9.28 | 8.61 | 8.72 | 8.83 |
| T3 exclude side, \|S\| = 10³ / 10⁵ / 10⁷ (ε/2) | 7.92 / 8.48 / 9.01 | 7.34 / 7.87 / 8.36 | 7.41 / 7.95 / 8.46 | 7.47 / 8.03 / 8.56 |
| T1(c): exposed set N₀ = 10⁶ / 10⁷ / 10⁸ | 8.50 / 8.77 / 9.03 | 7.89 / 8.14 / 8.38 | 7.97 / 8.23 / 8.48 | 8.06 / 8.32 / 8.58 |
| T4: undecided = 10⁶ / 10⁷ / 10⁸ | 8.79 / 9.05 / 9.30 | 8.16 / 8.40 / 8.63 | 8.25 / 8.50 / 8.74 | 8.34 / 8.60 / 8.85 |
| T4 floor (β = 1.4) | 8.75 | 8.12 | 8.21 | 8.30 |
| single item × L (not attainable) | 6.68 | 6.14 | 6.18 | 6.22 |

At n = 768 the sound constants lie between 7.4 and 8.8, and their measured effect is a few per cent of exact reads
(Measured).

**Certifying in from codes.** Two points about threshold answers that certify items in from codes. The answer is no
longer made of exactly scored items, so the deterministic statement weakens to S(t + G) ⊆ R ⊆ S(t − G), with G the
largest gap between the deterministic and randomised ends among the decisions made, about 1.6 to 2.7 times the
randomised width at n ≥ 512. And the surge referee found no proof of a certify-in constant below the all-items one from
an observed count: an observed undecided count depends on ω and the undecided set is a subset of the near-threshold set,
the wrong direction for a union bound. Theorem 3.7.4, written after that report, is the first such rule and is
unrefereed; the referee's own route is under Open.

*Status and sources.*

- The section is the second pass's analysis (`research/design-studies/surge/bounds2.txt` section 1). Theorems 3.7.1 to
  3.7.4 and Proposition 3.7.5 are its T1 to T5. bounds2.txt says every proof in it is unchecked.
- Theorem 3.7.1 is tagged refereed on two reports that checked the argument as applied:
  `research/design-studies/bounds3/referee/REFEREE.txt` item 8 and `research/design-studies/surge/referee.txt` section 4
  (Editor's query 4).
- Theorem 3.7.2: the surge referee proved the same induction independently for the level-0 report's self-bounding
  sketch, and found it needs no ε/J split, only a width monotone in c (`research/design-studies/surge/referee.txt`
  section 4).
- Theorem 3.7.4: bounds2.txt T4 names it as the result to referee (Editor's query 5).
- The points on certifying in are the surge referee's (`research/design-studies/surge/referee.txt` section 4).

*Measured* [measured]. On BioCLIP-2, the sound constants differ by a few per cent of exact reads.

- Verifying every admitted item cost 0.89–1.17 exact reads per match against 0.08–0.37 for the mixed rule (`thr768.py`).
- On the 50k BioCLIP-2 dump, OOD queries (text prompts) have N₀ at 64–99% of N, so choosing the constant from N₀ gains
  them nothing, and item queries at tight thresholds would gain 3–6%
  (`research/design-studies/bounds3/REPORT.txt` section 6).
- Theorem 3.7.3 in a toy (`simcap.py`, n = 16, ε = 0.1, 40,000 seeds): the failure rate was at most 0.046 for independent
  matches sitting at t and 0.003 for duplicates; without the factor 2.1 it sat at ε (0.098–0.102 at |S| = M₀ and
  M₀ + 1), so the factor cannot be dropped.
- At n = 768 the relative spread of tan φ is 2.6% / 3.1% / 6.5% / 11% at 1 / 2 / 4 / 6 bits.
- The rule δ(c) = ε/(K·L·D_ℓ) in a toy (`simband.py`, n = 64, N = 2,000, ε = 0.1, 4,000 seeds) ran at c = 3.02 against an
  all-items 3.71 and failed at 0.087 with 100 independent items at the threshold, 0.040 with half of them duplicates and
  0.090 with every item at the threshold, never above ε.
- Exact reads per true match after the 6-bit level
  (`thr768.py`: BioCLIP-2 200k, flat global-rotation codes of 1, 2, 4 and 6 bits (96 / 192 / 384 / 576 B cumulative), 40
  item queries (in the corpus), constants as if N = 10⁹ at the same answer share, Theorem 3.6.2's interval; no match lost
  and no non-match admitted in any row). The band row uses Theorem 3.6.2's interval and no bracket, so it shows the size
  of T4's effect, not a run of the proved rule. The cascade has four levels, so its one-sided T1 constant is 8.69, not
  the five-level 8.72 of the table above.

| Answer share | 0.01% | 0.1% | 1% | 10% | 30% |
|---|---|---|---|---|---|
| 8.79 both sides (before) | 0.376 | 0.229 | 0.159 | 0.104 | 0.080 |
| T1, 8.69 | 0.374 | 0.227 | 0.157 | 0.103 | 0.079 |
| T4 band rule | 0.359 | 0.215 | 0.150 | 0.100 | 0.078 |
| single-item constant 6.15 (not sound) | 0.281 | 0.160 | 0.112 | 0.073 | 0.056 |
| T1 with d = 0.002 / 0.005 / 0.01 | 0.099 / 0.004 / 0 | 0.076 / 0.008 / 0 | 0.065 / 0.010 / 0 | 0.052 / 0.012 / 0 | 0.044 / 0.010 / 0 |

- Exact reads are (score density at t) × (c_in + c_ex) × (last-level sd) within a factor of two on this sample, so they
  are linear in the two constants, and against answer size they follow the hazard rate, as measured and argued: about
  |S|^0.8 [model]. The depth of the last code level (4 to 6 bits per dimension: 3 to 3.4 times fewer reads) and the
  tolerance d move exact reads far more than any sound constant.

### 3.8 The constants for block rotations

With several blocks the error at a level is Σ_j a_j U_j, and the shares w_j = a_j²/(d_j·sd²) depend on the item and
the query, so the rule that fixes c does not know them. The constant must hold for every share vector that occurs. This
section shows that scales may be rounded up (R1), that the exact half-width for known scales is the item's own quantile
H_δ (R2), and that c* = sup_w c(w) is valid for every item (R3). It then certifies c* numerically, gives a closed
fallback (R4) and per-block constants (R5), says which side of each interval must be paid for (R6), and shows that the
factor L over levels is real (R7). The setting throughout is ε = 10⁻⁹, L = 4 and the BioCLIP-2 layout at n = 768
(d_j = 95, 127, 255, 287). Before this work the code used Chernoff's bound, which gave 9.086 for four blocks (As built);
the certified worst case is 8.774.

**Theorem 3.8.1** (R1; scales may be rounded up). [proved, refereed] Let U_1, …, U_J be independent, each with a density
symmetric about 0 and non-increasing on [0, ∞). For x > 0, T(a; x) is non-decreasing in every a_j ≥ 0.

*Proof.* Fix j and let Z = Σ_{i≠j} a_i U_i. If Z = 0 then T = Pr[U_j ≥ x/a_j]. Otherwise Z has a density f_Z that is
symmetric and unimodal, since a convolution of symmetric unimodal densities is. By the symmetry of U_j,
T = E[(G(x − a_j|U_j|) + G(x + a_j|U_j|))/2] with G(y) = Pr[Z ≥ y]. For fixed u ≥ 0 the derivative in a_j of
G(x − a_j u) + G(x + a_j u) is u(f_Z(x − a_j u) − f_Z(x + a_j u)) ≥ 0, because |x − a_j u| ≤ x + a_j u. ∎

It applies because the coordinate's density is proportional to (1 − s²)^((d−3)/2), unimodal for d ≥ 3, and every block
has d ≥ 15.

**Theorem 3.8.2** (R2; the exact half-width per item). [proved, refereed] For an item, a level and its coded blocks, let
ā_j ≥ A_j‖P_{y⊥}Δ_j‖ and h ≥ 0 be functions of the item's rotated vectors, its stored scalars and the query, with
T(ā; h) ≤ δ. Then Pr[error ≥ h] ≤ δ and Pr[error ≤ −h] ≤ δ. In particular h = H_δ(ā) is valid, and no function of ā
alone can be smaller.

*Proof.* Given the rotated vectors the error is Σ_j a_j U_j with a_j = A_j‖P_{y⊥}Δ_j‖ ≤ ā_j, so
Pr[error ≥ h | rotated vectors] = T(a; h) ≤ T(ā; h) ≤ δ by Theorem 3.8.1. Integrate. ∎

When stored scalars are calibrated on other rotated items the conditional step does not go through literally, and the
argument that holds is pointwise, as stated after Lemma 3.2.1. c*·sd, R5 and R8 with barred quantities all satisfy it. Two
consequences follow: scalars rounded up on any grid are covered, and the minimum of several upper bounds of H_δ is still
one event per (item, level), since each is at least H_δ.

**Theorem 3.8.3** (R3; the worst case over block shares). [proved, refereed] for the reduction. h = c*·sd is valid for
every item, with c* = sup_w c(w).

*Proof.* H_δ(a) ≤ c*·sd for every a, so Theorem 3.8.2 applies. ∎

The values of c* are [computed] by a certificate the third pass's referee checked (`REFEREE.txt` item 6).

**The certificate method** (`cert2.py`, about 60 lines; the method is in `crates/liminal/src/certify.rs` and
`crates/liminal/tools/certify.py`). It shows T(a(w); X) ≤ δ for every share vector w by three steps, each an inequality in the safe
direction.

1. By Theorem 3.8.1 shares may be rounded up. At grid step 1/K every share vector lies in a cell whose corner g has
   Σ_j g_j = 1 + (J − 1)/K, so sup_w T(a(w); X) is at most the maximum over corners. Cells whose corner fails are split
   in eight and re-tested at K → 2K, from 64 up to 4,096, and the certificate holds when no cell fails.
2. a_j U_j ≤ Y_j = η⌈a_j U_j/η⌉, so the tail is at most that of the lattice sum, with η = 0.001 sd.
3. The lattice tail is an exact finite sum, evaluated through the discrete Fourier transform of the tilted
   probabilities. The frequencies left out are bounded by the block with the smallest remainder, since every other
   factor has modulus at most 1. Margins are 10⁻⁶ relative and 10⁻¹¹ absolute, and the probability mass function uses
   eight-point Gauss–Legendre per cell.

The slack of the certificate is 0.008–0.009 (grid 1.5c/K, lattice 3η). The referee found the cell cover, refinement,
lattice rounding direction and Fourier truncation correct, and floating-point error about 10⁻¹² relative against the
margins; in 360 cases the certificate lay above the full-frequency lattice, which lay above the exact tail at the corner,
which lay above the exact tail at w. At the certified X the true ln tail is 0.07–0.09 below ln δ. Independent tails by FFT convolution, by inversion with arbitrary precision (agreeing
to 10⁻⁹) and by importance sampling (within 0.002 in ln) gave exact worst cases of 8.7659 / 8.6951 / 8.0271 / 7.9485,
each 0.008–0.009 below the certified 8.774 / 8.704 / 8.036 / 7.957. X = 8.695 fails as it must. The supremum over shares
has one local maximum, at (0.1254, 0.167, 0.333, 0.3746), close to w_j = (d_j + 2)/Σ_i(d_i + 2), the shares that bring the
fourth cumulant closest to zero; that location is a predictor, not a theorem, and the referee's check of the supremum
is a scan, not a second certificate. The certified numbers are floating-point computations, not interval-verified. A certificate covers every subset of its blocks (shares on a face of the simplex)
and every budget at least as loose as its own, and certificates are never interpolated in ln δ, because the quantile is
concave in ln δ and a chord underestimates it.

Rotating four blocks separately costs almost nothing against one rotation of all dimensions: the exact worst case is
8.7659 against 8.7653 for one coordinate of a sphere in 767 dimensions [computed] (Editor's query 6). c* lies below the
exact tail of one coordinate in d′ = Σ_j(d_j + 2) − 2 dimensions by 0.00002 to 0.0006 in all twelve configurations
computed.

**Theorem 3.8.4** (R4; a closed form by convex order against one sphere). [proved, refereed] Let d_Σ = Σ_j d_j,
ν_j = E√Beta(d_j/2, (d_Σ − d_j)/2) = Γ(d_j/2 + ½)Γ(d_Σ/2)/(Γ(d_j/2)Γ(d_Σ/2 + ½)), and s² = Σ_j a_j²/ν_j². Then for every x,

    T(a; x) ≤ inf over t′ < x of E(s·U_D − t′)₊/(x − t′),

with U_D one coordinate of a uniform unit vector in ℝ^(d_Σ) and E(U_D − t′)₊ = C(1 − t′²)^((d_Σ−1)/2)/(d_Σ − 1) −
t′·Pr[U_D ≥ t′], C = Γ(d_Σ/2)/(√π·Γ((d_Σ − 1)/2)). Since s ≤ θ·√(d_Σ)·sd with θ² = max_j d_j/(d_Σ ν_j²) (1.0023 at
n = 768), this gives one constant.

*Proof.* Let g be standard Gaussian in ℝ^(d_Σ) with blocks g_j. The ω_j = g_j/‖g_j‖ are independent, uniform on their
spheres, and independent of the norms ‖g_j‖. u = g/‖g‖ is uniform on the unit sphere of ℝ^(d_Σ), and ϱ_j = ‖g_j‖/‖g‖ is a
function of the norms, so ϱ is independent of the ω_j, and ϱ_j² is Beta(d_j/2, (d_Σ − d_j)/2). For b with block norms
β_j, ⟨b, u⟩ = Σ_j β_j ϱ_j U_j with U_j coordinates of the ω_j, and ⟨b, u⟩ has the law of ‖b‖·U_D. For convex f, Jensen
given the U_j gives E f(Σ_j β_j ϱ_j U_j) ≥ E f(Σ_j β_j ν_j U_j). With β_j = a_j/ν_j, E f(Σ_j a_j U_j) ≤ E f(s·U_D). Apply
it to f(y) = (y − t′)₊ and Markov's inequality 1{X ≥ x} ≤ (X − t′)₊/(x − t′). ∎

In this proof ω_j and ϱ_j are local to the proof and are not the seed.

R4 gives 8.885 two-sided and 8.815 one-sided at n = 768, N = 10⁹, keeping 63% of the gap between 9.086 and 8.766 with
one-dimensional numerics only, and it is the fallback for layouts without a certificate. The plain statement "four blocks
are no worse than one sphere in d_Σ dimensions" is [refuted] by 0.0015.

**Theorem 3.8.5** (R5; one constant per block). [proved, refereed] for the statement. If c̄ ∈ ℝ₊^J satisfies H_δ(a)² ≤
Σ_j c̄_j² a_j²/d_j for every a, then h = √(Σ_j c̄_j² ā_j²/d_j) is a valid half-width, and so is the smaller of it and
c*·sd.

*Proof.* The hypothesis makes h ≥ H_δ(ā) pointwise, so Theorem 3.8.2 applies; the minimum of two such bounds is one
event (Theorem 3.8.2, second consequence). ∎

Planes of constants come from tangents. F(v) = H_δ(√(v_1 d_1), …)² is homogeneous of degree one, so its tangent plane at
shares w⁰ is ∇F(w⁰)·v, and c̄_j² = ∂_jF(w⁰) touches F at w⁰. F is concave as far as measured
(400 random segments of the simplex, all second differences negative; 27,000 random points below three tangent planes),
which would make every tangent plane valid, but that is a [conjecture]. Three planes are certified by the grid method on
the ellipsoid (`plane_cert.py`; the referee confirmed them on a 1/24 grid with margin 0.010–0.011 but did not referee
the script line by line). They are for n = 768, N = 10⁹, one-sided, anchored at the 50k dump's mean shares; the anchor
decides only how tight a plane is, never whether it is valid.

| Level | anchor shares | c̄_j, blocks 0–3 | at the anchor |
|---|---|---|---|
| 96 B | 0.27 0.41 0.31 0.01 | 8.426 8.323 8.860 9.316 | 8.533 sd |
| 160 B | 0.27 0.25 0.45 0.04 | 8.379 8.610 8.660 9.217 | 8.592 sd |
| 256 B | 0.10 0.16 0.63 0.11 | 8.861 8.789 8.449 9.079 | 8.617 sd |

A pointwise rule from the fourth cumulant alone, c(w) ≤ the sphere tail in 1/Σ_j(w_j²/(d_j + 2)) − 2 dimensions, is
[refuted] by up to 0.13.

**Theorem 3.8.6** (R6; the harmful side only). [proved, refereed] (i) and (iii); (ii) [refuted].

(i) *Thresholds.* A match is lost only if one of its upper bounds fails and a non-match admitted only if one of its
lower bounds fails, and each decision uses that level's interval alone. So δ = ε/(NL) per event, and every constant is
taken at twice the tail: 7.413 → 7.373 and 8.774 → 8.704.

(ii) *k-NN as coded in the loop `knn2d`* is not sound under one-sided validity. The loop intersects an item's intervals
across levels and counts the candidate itself: t̂ is the k-th largest lower bound over all candidates, and a candidate is
certified when at most k upper bounds reach its lower bound. If the harmless side of an item fails, its intersected
interval can invert (lower > upper), and then a true neighbour can exclude itself and a non-neighbour certify itself.
With that loop the one-sided constants give k-NN a bound of 2ε.

(iii) *k-NN with two counts changed.* Drop a candidate when at least k other candidates have a lower bound above its
upper bound; certify it when at most k − 1 other candidates have an upper bound at or above its lower bound; store an
exact score without clamping it to earlier bounds. Assume every upper bound of the true top k holds and every lower bound
of every other item holds (N·L one-sided events). Then the result is exact.

*Proof of (iii).* A top-k item x is never dropped: a candidate z with lower bound above upper(x) ≥ s(x) cannot be
outside the top k, because then its lower bound would be at most s(z) ≤ s(x); and there are at most k − 1 others inside.
An item y outside is never certified: the k top-k items are all candidates and each has upper ≥ its score ≥ s(y) ≥
lower(y), and an item tied with the k-th score is covered because the count uses ≥. The sweep at the seed threshold τ₁
(the k-th best of the exact scores the search starts from, §3.10) drops only on upper < τ₁ ≤ s_k. So the survivors scored
exactly contain the top k, and certified items are in it. ∎

Part (iii) costs N·L events where Theorem 3.6.1 needs only k·L, because it uses lower bounds to certify; the index uses it
(§3.10). Simulations confirm (ii) and (iii), and show that "no clamping" is needed for the returned scores, not for the
set (Measured). The referee's conditions for (iii) are these:

- Distinct entities are required, deterministically. With k = 2, two rows of one entity at 0.9 and the true second-best
  x at 0.8, both rows have lower > upper(x), so x is dropped.
- The bound must bound the exact-read score bit for bit; a float version lost true neighbours whenever upper = score was
  off by one rounding.
- The candidates must contain the top k, so τ₁ must come from exact scores of distinct visible entities.

**Proposition 3.8.7** (R7; the union over levels). [proved, refereed] For one item let F_ℓ = {error_ℓ > h_ℓ}. Then
Pr[F_ℓ ∩ F_ℓ′] ≤ Pr[Z ≥ 2] with Z = error_ℓ/h_ℓ + error_ℓ′/h_ℓ′, which is again a sum of independent scaled sphere
coordinates, one per block, of variance 1/c_ℓ² + 1/c_ℓ′² + 2ρ/(c_ℓ c_ℓ′).

*Proof.* On both events Z ≥ 2, and error_ℓ and error_ℓ′ are linear in the same uniform vectors. ∎

For one block coded at both levels, Z ≥ 2 has exactly the probability of U ≥ s*·√(2/(1 + ρ)), with s* = c_ℓ/√d the
level's quantile, Pr[U ≥ s*] = δ. One item's errors at successive levels correlate at ρ = 0.22 to 0.47 (Measured). At
ρ = 0.47 this gives Pr[both fail]/δ ≤ e^−31 for one block and e^−15.6 for four blocks at the worst shares; e^−10.7 at
ρ = 0.6 and e^−4.7 at 0.8 [computed]. The first level (block 0 alone) against the second
(four blocks, block 0 unchanged) overlaps by 7·10⁻¹⁰ to 7·10⁻⁷ of δ for block 0 holding 22–55% of the second level's
variance, by direct integration (`overlap01.py`). So Pr[some level fails] ≥ (L − 10⁻⁶)·δ when each level runs at δ: the
factor L is real, and no maximal inequality removes it for intervals of this form. Pairs overlap by more than 10% only
above ρ = 0.9, which needs more than about twenty levels over this range of sds. In a Brownian picture even continuous
monitoring counts as about c²·ln(sd_first/sd_last), some 140 tests [sketch: gap named]. Conditioning on an earlier level
does not help either, because the items at level ℓ + 1's boundary are those whose level-ℓ estimate was ρc sds from t, so
as a saving it is refuted [refuted].

Any fixed weights π_ℓ with Σπ_ℓ = 1 are sound for splitting ε over levels. The four-block constants by weight are 8.551
(all of ε), 8.589 (0.7), 8.695 (0.25), 8.789 (0.1), 8.899 (1/30), and the one-block constants 7.291, 7.312, 7.373,
7.426, 7.487 [computed]. The best weights are proportional to (items undecided after the level) × (cost of what they
read next). The constant for L = 3 / 4 / 5 is 8.666 / 8.695 / 8.718.

**Remark 3.8.8** (R10; refuted on the way). Adding block-wise bounds with ε split over blocks gives 15.9 sd at the worst shares against
8.70, never below H_δ. Bernstein-type bounds from |U| ≤ 1 are dominated by Chernoff with the exact moment generating
function, which is dominated by the exact tail. Jensen against the large sphere or a Gaussian with constant 1 does not
apply, because the tail is convex along the total variance and concave across shares, which is why R4 carries a factor.

**Constants** [computed, `research/design-studies/bounds3/consts.py`; certified rows by `cert2.py`; ε = 10⁻⁹, L = 4; half-width in sd].

| | n = 512, N = 10⁶ / 10⁹ | n = 768, N = 10⁶ / 10⁹ | n = 1,536, N = 10⁶ / 10⁹ |
|---|---|---|---|
| block dimensions d_j | 63 79 175 191 | 95 127 255 287 | 191 255 511 575 |
| sub-Gaussian, two-sided | 8.558 / 9.330 | 8.558 / 9.330 | 8.558 / 9.330 |
| one block, exact tail, two-sided | 6.469 / 6.786 | 6.976 / 7.413 | 7.549 / 8.142 |
| four blocks, Chernoff, two-sided | 8.275 / 8.962 | 8.372 / 9.086 | 8.470 / 9.214 |
| R4, two-sided | 8.078 / 8.781 | 8.156 / 8.885 | 8.234 / 8.990 |
| R3 exact worst case, two-sided | 7.945 / 8.658 | 8.027 / 8.766 | 8.110 / 8.876 |
| certified | 7.954 / 8.666 | 8.036 / 8.774 | 8.119 / 8.885 |
| one block, one-sided | 6.432 / 6.758 | 6.927 / 7.373 | 7.485 / 8.087 |
| Chernoff, one-sided | 8.201 / 8.897 | 8.295 / 9.018 | 8.391 / 9.142 |
| R4, one-sided | 8.003 / 8.714 | 8.078 / 8.815 | 8.154 / 8.918 |
| R3 exact worst case, one-sided | 7.869 / 8.590 | 7.949 / 8.695 | 8.029 / 8.803 |
| certified, one-sided | 7.878 / 8.598 | 7.957 / 8.704 | 8.038 / 8.811 |
| R3 exact, one-sided, two / three blocks | 7.29/7.73 / 7.84/8.40 | 7.57/7.85 / 8.20/8.57 | 7.83/7.98 / 8.54/8.74 |

At n = 768, N = 10⁹, one-sided, two and three blocks (95, 127) and (95, 127, 255) give 8.198 and 8.568 exact, 8.207 and
8.577 certified. Each item's own exact constant averages 8.48 / 8.52 / 8.56 by level. For reference, the Gaussian
quantile is 8.912 and the single-item constant 6.15, which is not attainable.

*Status and sources.* The section is the third constants pass (`research/design-studies/bounds3/REPORT.txt`), refereed in
`research/design-studies/bounds3/referee/REFEREE.txt`, which found nothing unsound and reproduced the four main
constants. Theorems 3.8.1–3.8.6 and Proposition 3.8.7 are its R1 to R7.

- Theorem 3.8.1: referee item 5 (Birnbaum's peakedness theorem; 360 corner-against-interior cases).
- Theorem 3.8.2: R2, with the referee's wording fix (item 3) on scalars calibrated on other rotated items.
- Theorem 3.8.3: the reduction is refereed; the certificate and its values were checked by the referee (item 6).
- Theorem 3.8.4: referee item 7 ("sound, every step"; θ = 1.002307 recomputed; `tail.rs`'s `convex_order` implements
  the same inequality and bisects on the safe side).
- Theorem 3.8.5: referee item 9 for the statement; the proof line is the report's "valid half-width (R2)" written out.
- Theorem 3.8.6: `research/design-studies/bounds3/REPORT.txt` R6; referee items 1 and 8. The third pass first "proved"
  (ii) sound, and only a simulation caught the error (Measured). See Editor's query 8.
- Proposition 3.8.7: referee item 10.
- The certified 8.774 against the native certifier's 8.775: Editor's query 9.

*As built* (the code at commit c25333fa9, before the third pass; §3.10 describes the present build). Before the third
pass the code (commit c25333fa9, `research/native-prototype/REPORT_BOUNDS.md` Part 2) took the exact tail where one
block is coded, c = s*·√d with Pr[U ≥ s*] = exp(−c_old²/2), which gives 7.413 at n_j = 96. Where several blocks are
coded it took Chernoff's bound with each coordinate's exact log moment generating function Λ_d: Pr[X ≥ h] ≤
exp(−λh + Σ_j Λ_{d_j}(λa_j)). The constant must bound max_w min_λ, which is at most min_λ max_w; for a fixed λ the sum
is separable, so each share is rounded up to a multiple of 1/1,000 (Λ is increasing) and the maximum found by dynamic
programming, with Λ tabulated by Simpson's rule and read by linear interpolation, an upper bound because Λ is convex.
The result was 9.086 for four blocks, against 9.073 for max_w min_λ on a grid [computed]. This is Proposition 3.4.2's
Chernoff bound with the exact function, so it needed no new argument; the implementation was not refereed. Before that
commit the sub-Gaussian 9.33 was used everywhere
(9.46 with the earlier fourteen levels, `research/native-prototype/REPORT_RAND.md`). §3.10 gives what the index uses now.

*Measured* [measured]. Errors at successive levels are only moderately correlated; simulations confirm that the
one-sided `knn2d` loop fails as Theorem 3.8.6 (ii) says.

- [model; by simulation] `knn_onesided.py`, transcribing the `knn2d` loop, gave 0 wrong in 4,000 with intervals valid on
  both sides and 554 wrong in 4,000 with intervals valid on the harmful side only; the changed counts gave 0 in 4,000.
- [model; by simulation] The referee's adversarial run
  (`knn_adv.py`, 2 seeds × 20,000 trials, integer arithmetic so that ties are exact, a harmless side wrong by up to 30
  half-widths, a harmful side tight 15% of the time) gave 2,214 and 2,201 wrong sets for the old loop and 0 for the
  changed rule. Clamping exact scores to earlier bounds left the sets right but carried a wrong score in 604 and 578 of
  them.
- One item's errors at successive levels correlate 0.454 (96 B, 160 B), 0.470 (160 B, 256 B) and 0.224 (96 B, 256 B),
  with sd ratios 0.43, 0.40 and 0.17 (`level_corr.py`, 0.9–1.9 million pairs).

### 3.9 Measured effect of the constants

This section measures what the sound constants of §3.6 to §3.8 save, first by replaying recorded intervals at each
constant on a 50k dump, then in the native index. It also traces an excess in the stored scale to its source.

*Measured* [measured]. On the 50k dump the best sound combination cuts exact reads by 6.6–7.1% and bytes by 4.7–4.8%; in
the native index most of the gain comes from taking N from the index's own size. No step made a wrong decision.

**On the 50k dump** (`research/design-studies/bounds3/final_sim.py`: the regenerated 50k BioCLIP-2 dump, 10 item queries
and 10 OOD queries (text prompts) × 7 answer sizes, 9.7 million records; a record exists while the 9.33 bound keeps an
item, and every row is at most as wide, so every row is replayed exactly). Change against the committed constants
(7.413 / 9.086); bytes are from the first randomised level on, full vector 1,536 B.

| Row | Constants | item queries: exact reads / bytes | OOD (text prompts): exact reads / bytes |
|---|---|---|---|
| A | 9.330 everywhere | +2.6% / +2.4% | +2.6% / +2.2% |
| S | harmful side only, committed method (7.373 / 9.018) | −0.8% / −0.6% | −0.7% / −0.6% |
| C | exact worst case, two-sided (7.413 / 8.774) | −3.4% / −2.4% | −3.4% / −2.5% |
| C1 | R4, one-sided (7.373 / 8.815) | −3.0% / −2.1% | −2.9% / −2.2% |
| D | exact worst case, one-sided (7.373 / 8.704) | −4.1% / −3.0% | −4.1% / −3.1% |
| P | D + per-block constants (R5) | −5.3% / −3.9% | −5.0% / −3.9% |
| E | D + each item's own exact constant | −5.9% / −4.4% | −5.5% / −4.2% |
| L | D + ε split 0.1 / 0.1 / 0.1 / 0.7 | −5.3% / −3.4% | −5.3% / −3.5% |
| EL | E + that split (best sound combination) | −7.1% / −4.8% | −6.6% / −4.7% |
| T | D + Theorem 3.6.3's interval | −4.2% / −3.6% | −4.2% / −3.6% |
| X | single-item constant 5.67 / 6.15 (not sound) | −31.8% / −23.5% | −31.9% / −24.4% |
| N | D at N = 10⁶ (6.927 / 7.957) | −12.3% / −8.9% | −12.3% / −9.3% |
| R | D with the stored scale's rounding removed (not available to the code) | −6.4% / −4.7% | −6.4% / −4.8% |

No row made a wrong decision. The per-item constants of rows E and EL come from an interpolated table, with an error of
up to 0.01 near the faces of the simplex. Exact reads move 10.8% per unit of c in rows A, C and D alike, linearly, so the constant
is a weak lever and is close to used up. Row D gives −2.5% to −6.0% of exact reads by answer size.

**The stored scale.** The stored scale was 2.45% too large in rms (2.3–2.6% by level): the mean of (truth − estimate)²/sd²
is 0.953 ± 0.001 over 0.9 million items (`scale_check.py`). The referee reproduced it (ratios 1.0245 / 1.0264 /
1.0228) and located the excess in blocks 0 and 1, about 7% and 3% high, with no measurable margin in blocks 2 and 3. Too
large is safe by Theorem 3.8.1, but costs 0.21 in c and 2.4% of exact reads (row R). The source is the 15-value tan φ table:
at the encoder, tan² was 6.5–8.8% high in block 0, 2.8–6.2% in block 1 and 1.9–5.2% in blocks 2 and 3, against 0.4–0.5%
for ‖y‖². Refitting the 15 values as the round-up quantiser with the least mean square ratio, by dynamic programming
over 1,024 candidates, cut these to 4.2–5.0%, 2.0–4.1% and 1.4–3.6% at the same bits, and the build now asserts that
every decoded ‖y‖ and tan φ is at least the true value (`research/native-prototype/REPORT_CONST.md` step 4). The rest of the 2.45% comes from
‖y‖ (0.2% of sd) and from bounding ‖P_{y⊥}Δ_j‖ by ‖Δ_j‖ (about 1/(2n_j), 0.5% for block 0), which no stored code can fix.

**In the native index** (`research/native-prototype/results/const/check.sh`, `run.sh`, `cmp.py`; 50k and 1M BioCLIP-2
dual indexes, `research/native-prototype/REPORT_CONST.md`). Items entering each level against the start (50k verify
counts):

| Step | 160 B | 256 B | full vector |
|---|---|---|---|
| 1 certified constant | −2.9% | −3.2% | −3.3% |
| 2 one-sided | −3.5% | −4.0% | −4.1% |
| 3 the index's own N (2¹⁶) | −13.6% | −15.2% | −15.6% |
| 4 refitted tan table | −14.1% | −15.9% | −16.2% |

Steps 1 and 2 match rows C and D above. At 1M, start to final, bytes fell 6.5–8.5% and full-vector reads 12–13% at
answers of 10–75%, and bytes fell 0–4% at 0.01–1%. Time moved −1% to −3% for item queries and 0 to +1% for OOD queries
(text prompts), within the ±5% noise of runs on a shared machine, so the time gain is not yet measured. Every step gave
no wrong item, no violation in 42.2–44.1 million interval checks and exact k-NN on 400 of 400 queries, and the largest
randomised error stayed at 5.47 sd, 2.17 sd inside the final 50k constant of 7.64.

The earlier step from 9.33 to the exact-law constants (7.413 / 9.086) cut items entering 96 / 160 / 256 B by 2.7 / 2.2 /
2.5% and full vectors by 2.6% at 50k, and saved 1–2% of time at 1M
(`research/native-prototype/REPORT_BOUNDS.md` Part 2). On the same dump, against c = 9.33 and for item queries, the
one-sided union alone (c = 9.256) saved under 1% at every level, and the several-block self-normalised interval of
Theorem 3.6.3, at the one-sided constant, saved 1.5 / 4.4 / 1.5% of entrants and 0.9% of full reads.

### 3.10 What the index uses, and whether the levels as built keep the guarantee

This section records which of the options above the index uses, and the one result it needs for them: that the union
may run over the index's own row count, rather than a fixed N = 10⁹, and still give ε per query. Its two subsections
then prove that the levels as built, which round their scalars and tables and are evaluated in f32, keep the guarantee
(Theorem 3.10.8, Proposition 3.10.11), and say what that proof assumes of the build at HEAD.

The owner chose, from the third pass's options, the harmful side only for both threshold and k-NN queries, with the k-NN
loop changed as in Theorem 3.8.6 (iii), and N taken from the index's own size. As built
(as design/system.md describes it; the first two items and the selection rule were checked against the code at HEAD
on 24 November 2026, mod.rs lines 2046–2064, tail.rs lines 205–230 and q.rs lines 4233–4324, in the subsection "The
randomised levels as built" below; `CSG` in `crates/liminal/src/fit.rs`):

- δ = ε/(N·L) on one side of each (item, level) event, with ε = 10⁻⁹, L = 4 and N the row count rounded up to a power of
  two, over all rows and never a viewer's count. At 1M, N = 2²⁰ and ln(1/δ) = ln(2²⁰·4/10⁻⁹) = 35.97. The constant is
  multiplied by 1 + 10⁻⁶ before it is stored in f32, except the sub-Gaussian one (below, As built).
- For one coded block the constant is the exact quantile of one sphere coordinate; for several, the smallest of the
  certificate in `meta.json`, R4 and Chernoff with the exact moment generating function. The fit takes the certificate
  from a shipped table or certifies the layout within `--cert-time` (600 s by default).
- The k-NN selection drops and certifies by counts that exclude the candidate itself, stores exact scores unclamped, and
  the build refuses two rows of one entity. Its seed threshold τ₁ is the k-th best of 2k + 8 exact scores.
- The bit rates are designed with a fixed constant (`CSG`, two-sided, N = 10⁹), so the stored code does not depend on N.

At 1M the build log lists three sets of coded blocks (Editor's query 11):

| Level | Blocks coded (d_j) | c_ℓ at 1M (N = 2²⁰) | Source |
|---|---|---|---|
| 56 B | block 0 (95) | 6.931 | exact tail of one sphere coordinate |
| 96 B and 160 B | blocks 0–2 (95, 127, 255) | 7.963 | the four-block certificate, which covers its subsets |
| 256 B | all four (95, 127, 255, 287) | 7.963 | certificate |

The sub-Gaussian constant at the same budget would be 8.482. On the 50k index (N = 2¹⁶) the constants are 6.724 for
block 0 and 7.639, the four-block certificate, where all four blocks are coded; the three-block set occurs at 1M only.
A certificate for the three blocks alone would be lower (8.568 exact, one-sided, at N = 10⁹), but it is not built,
because the design certifies one layout per index.

**The rule for N.** [proved, refereed] A result is exact with probability at least 1 − ε over the rotation if every
randomised decision in it uses a constant valid at δ = ε/(N_c·L), where N_c is at least the number of live rows whose
bounds can affect the result at the query's snapshot, and N_c, the item set and the filter do not depend on the
rotation.

The row count satisfies that; inserts crafted from the seed or from observed failures do not. Inserts and deletes do not
break it, because the guarantee is per query at its snapshot, not uniform over the index's life. Mixing constants inside
one result breaks it (2²⁰ rows at 2²⁰ plus 2²⁰ more at 2²¹ gives 1.5ε), so a cache must drop its results when the power
rises; a fall is safe, and churn at a fixed power is fine. A cached all-items result masked per viewer is sound if, when
served, every decision about a still-live row was made at a constant for an N_c at least the live rows it covers then,
and it was computed over all rows. A one-sided result is valid only for its own (query, threshold), and reusing its
intervals for another threshold or for k-NN needs the two-sided budget. Each power needs its own valid constant, a
certificate at a ln δ at most the one needed or R4, never an interpolation. Each doubling of N adds about ln 2/c ≈ 0.08
to c.

*Status and sources.* The owner's choice: `research/native-prototype/REPORT_CONST.md`, opening; option a of
`research/design-studies/bounds3/REPORT.txt` section 5, item 2, and section 7. The build: design/system.md sections 1–3
(the table, section 3). The 50k constants: `research/native-prototype/REPORT_CONST.md`, "Constants used per level". The
rule for N is sound under the referee's condition (`research/design-studies/bounds3/referee/REFEREE.txt` item 2).

#### The randomised levels as built: from the law to the decision

§3.1 to §3.9 give a real-valued interval and the probability that it fails. The index does not evaluate that
interval in real arithmetic: it rounds the stored scalars, builds 16-bit tables from rounded weights, and evaluates
the level in f32. This subsection shows that nothing is lost on the way, under conditions the build does not assert
(on the stored tan φ, on overflow and on an exactly orthogonal rotation; the next subsection). For every ω the interval
the index computes contains a real-valued interval (Theorem 3.10.8), and that real interval fails on a given side with
probability at most δ (Proposition 3.10.1). A wrong decision at a randomised level therefore lies inside the failure of
the random part of the real interval of its (row, level); that event does not depend on the code path, and it is what
the union bounds of §3.7 and §3.8 count (Corollary 3.10.10, Propositions 3.10.10′ and 3.10.11). The subsection is to the
randomised levels what chapter 1, §1.6 is to the deterministic ones, with one difference of kind: **the randomised
levels are not decided in integers.** The design's integer form (Lemma R and Theorem R of `integer-kernel.txt` §2) was
not built; As built lists the departures. The next subsection takes up what the chain assumes of the stored tan φ, of
overflow and of the rotation's rounding.

The model is Part I's: each R_j is an exactly orthogonal matrix with the Haar law, the blocks' rotations are
independent, and they are independent of the corpus, the centres and the query; a row's rotated block is the exact
product. What floating point does to the rotation itself is outside the model; Proposition 3.10.16 bounds it.

**How the results combine.** The real interval is built from chapter 1's fixed terms and the error law
(Proposition 3.10.1). Six lemmas then bound, one source at a time, the distance between what the code holds and what
that interval is made of: the stored scalars (3.10.2), the query's block norms (3.10.3), the deterministic sum the
level starts from (3.10.4, 3.10.4′), the blocks' table sums (3.10.5, 3.10.5′), the rounding of the rotated weights
(3.10.6) and of κ (3.10.7). Theorem 3.10.8 adds them up through the f32 evaluation, counting every rounding; Lemma
3.10.9 and Corollary 3.10.10 turn it into decisions, and Propositions 3.10.10′ and 3.10.11 into the budget.

**Setting and symbols.** q·m, α, m·r, η (the item scale), h_fix and e_fl are chapter 1's (§1.2, §1.6), as the f32
values the code uses, read as reals; ŝ is the row's deterministic table sum on the ideal tables, as in §1.6. u = 2⁻²⁴
is the f32 rounding unit and ū = 2⁻⁵³ the f64 one. A **position** p is a coordinate c(p) of the group's basis taken in
the build's order of importance, with profile weight τ_c; the positions of block j are consecutive. For a row, e_c is
the error the 32-byte prefix leaves in coordinate c, and its block is w_j[p] = e_c/τ_c, with y_j = R_j·w_j. For a query
and a cluster, Δ_V is the offset in the group's coordinates and Δ_j[p] = Δ_V,c·τ_c its weight on block j; x_j and m_j
are the query's and the centre's weights, so Δ_j = x_j − α·m_j. At randomised level ℓ, C_ℓ is the set of coded blocks;
for j ∈ C_ℓ, ō_j is the block's decoded code at its latest rise (each entry a sum of ±2^−(b+1) over the bits read, so
below 1 in magnitude), κ_j = ‖y_j‖²/⟨ō_j, y_j⟩, φ_j the angle between ō_j and y_j, e_j = κ_jō_j − y_j the error in
rotated coordinates and A*_j = ⟨R_jΔ_j, ō_j⟩ the ideal table sum. A bar marks an upper bound the query holds; a hat, a
computed value. Four letters here are close to others in the notes and are not them: A*_j and its accumulator Â_j are
table sums, not chapter 0's error scale A_j = ‖y_j‖·tan φ_j; e_j is a block's error in rotated coordinates, not
chapter 1's e_ℓ, the coding error of a deterministic level; D_fix below is the prefix's remainder, not chapter 1's
weights D_ℓ; and h_det is the deterministic part of a half-width (T stays chapter 0's tail T(a; x)). In this
subsection and the next, w_j is a row's block, not §3.8's share.

**Degenerate blocks.** κ_j and φ_j are undefined when y_j = 0 or ⟨ō_j, y_j⟩ = 0. If y_j = 0 the encoder stores κ = 0;
take κ_j = 0 and e_j = 0: the block's estimate is 0 and so is the truth, and every statement below holds. If
⟨ō_j, y_j⟩ = 0 with y_j ≠ 0, or κ_j is above f32's range, the decoded κ is +∞ and the level's bounds are NaN or
infinite on the side that decides nothing; the first of these is cos φ_j = 0, inside the event Lemma 3.10.2 (b)
excludes. If κ_j is below f32's normal range (under about 10⁻³⁸) its stored value is off by more than u relatively
but by at most 2⁻¹⁵⁰·|Â_j| in the estimate, inside Theorem 3.10.8's underflow allowance. Elsewhere "κ_j in range"
means 0 < κ_j within f32's normal range.

**What the level computes.** A survivor carries, per block, the decoded ȳ_j ≥ ‖y_j‖ and, once the block is coded,
the decoded κ̂_j and t̄_j, and the f32 accumulator Â_j of its table sums. The query holds Δ̄_j ≥ ‖Δ_j‖, the f32 constant
ĉ_ℓ, the f32 deterministic sum adet with its allowance edet, and three allowances per block: e_tab,j for its tables,
e_w,j for the rounding of its rotated weights, and dκ_j for the rounding of κ. In f32, with every sum and product
rounded and the half-width's sums fused:

    e   = (q·m + α·m·r + η·adet) + Σ_{j∈C_ℓ} κ̂_j·Â_j,
    hh  = [ ĉ_ℓ·√(Σ_{j∈C_ℓ} (ȳ_j t̄_j Δ̄_j (1 + 16u))²/d_j)
            + h_fix + η·(edet + e_fl) + 16u·(|q·m + α·m·r| + |η·adet|)
            + Σ_{j∉C_ℓ} ȳ_j·Δ̄_j
            + Σ_{j∈C_ℓ} ( (dκ_j + 16u)·|κ̂_j·Â_j| + κ̂_j·(e_tab,j + e_w,j)·(1 + dκ_j) ) ]·(1 + 16u),
    lb  = e − hh,      ub = e + ψ·hh.

The code writes the factor as 1 + 10⁻⁶; in f32 that is 1 + 2⁻²⁰ = 1 + 16u exactly. ψ is the caller's dial at the
level, 1 unless set, and tol ≥ 0 the query's tolerance (chapter 0's d; the code's `tol`). A row is taken in when
lb ≥ t − tol and left out when ub < t, the thresholds rounded as in Lemma 3.10.9. The lines of the half-width are, in
order: the random term; the prefix (chapter 1's fixed term, the tables' and
weights' allowances at the deterministic levels, and the f32 evaluation of the estimate's constant part); the blocks not
yet coded, by Cauchy–Schwarz; and, for each coded block, the rounding of κ and the **slot**, the allowance per unit of
κ for its tables and weights. Write c0 for the f32 value of the estimate's constant part, the first bracket of e,
eb_j = fl(κ̂_j·Â_j) for a coded block's term, and e_slot,j = fl(fl(e_tab,j + e_w,j)·fl(1 + dκ_j)) for the slot as
computed.

**Hypothesis D** (chapter 1's part). |q·x − (q·m + α·m·r + η·ŝ + Σ_c Δ_V,c·e_c)| ≤ h_fix + η·e_fl, where q·x is the
score the exact read returns. This is the inequality of chapter 1's certificate 1.2.3 before its unread part
Σ_c Δ_V,c·e_c is bounded by Proposition 1.2.1 (weighted Cauchy–Schwarz). It is chapter 1's to secure, and chapter 1
tags 1.2.3 [sketch: gap named]: its Theorem A closes the floating-point allowances under conditions C1–C8, some of
which the code does not assert, and with own tables e_fl covers the weights' rounding only for decoded values
v_max ≤ 3.003 (the shipped tables reach 2.778). This subsection takes the hypothesis as given. ŝ, and with it the
hypothesis, is the code path's own: the ideal tables are those of the path's f32 weights, which differ between own and
combined tables (chapter 1, Proposition 1.6.8 (i); Editor's query 30).

**Proposition 3.10.1** (the real interval). [proved, refereed] In the model and under Hypothesis D, fix a row, a
query fixed independently of ω and a randomised level ℓ. Let b̄_j ≥ ‖y_j‖‖Δ_j‖ and ā_j ≥ ‖y_j‖·tan φ_j·‖Δ_j‖ be any
functions of the row's rotated vectors and the query, let c_ℓ satisfy T(a; c_ℓ·√(Σ_j a_j²/d_j)) ≤ δ for every a ≥ 0 over
the dimensions d_j, j ∈ C_ℓ, and let

    Ŝ_ℓ = q·m + α·m·r + η·ŝ + Σ_{j∈C_ℓ} κ_j·A*_j,
    H̄_ℓ = h_fix + η·e_fl + Σ_{j∉C_ℓ} b̄_j + c_ℓ·sd̄,      sd̄² = Σ_{j∈C_ℓ} ā_j²/d_j.

Then Pr_ω[q·x > Ŝ_ℓ + H̄_ℓ] ≤ δ and Pr_ω[q·x < Ŝ_ℓ − H̄_ℓ] ≤ δ.

*Proof.* The positions are a permutation of the coordinates and R_j is orthogonal, so
Σ_c Δ_V,c·e_c = Σ_j ⟨Δ_j, w_j⟩ = Σ_j ⟨R_jΔ_j, y_j⟩. For j ∈ C_ℓ, y_j = κ_jō_j − e_j, so ⟨R_jΔ_j, y_j⟩ = κ_jA*_j −
⟨R_jΔ_j, e_j⟩. With Hypothesis D,

    q·x − Ŝ_ℓ = D_fix + Σ_{j∉C_ℓ} ⟨Δ_j, w_j⟩ + X_ℓ,      |D_fix| ≤ h_fix + η·e_fl,      X_ℓ = −Σ_{j∈C_ℓ} ⟨R_jΔ_j, e_j⟩.

For j ∉ C_ℓ, |⟨Δ_j, w_j⟩| ≤ ‖Δ_j‖‖y_j‖ ≤ b̄_j. The code ō_j is a function of y_j alone (the encoder chooses among six
scales from y_j's own root mean square, and κ_j and φ_j are computed from ō_j and y_j), so by Lemma 3.2.1, given the
rotated vectors, ⟨R_jΔ_j, e_j⟩ = a_j·U_j with a_j = ‖y_j‖ tan φ_j·‖P_{w_j⊥}Δ_j‖ ≤ ā_j and the U_j independent
coordinates of uniform unit vectors of ℝ^(d_j). So Pr[X_ℓ > c_ℓ·sd(a) | rotated vectors] = T(a; c_ℓ·sd(a)) ≤ δ, with
sd(a)² = Σ a_j²/d_j. Because sd̄ ≥ sd(a) pointwise, {X_ℓ > c_ℓ·sd̄} ⊆ {X_ℓ > c_ℓ·sd(a)}. Integrate; the lower side is
the same by symmetry. ∎

Two things are worth noting. The rounding up of the scales is here an inclusion of events: c_ℓ is valid for the true
scales whatever they are, so no monotonicity is needed, and scalars calibrated on other rotated rows are covered
without further argument. Theorem 3.8.1 is what the certificate of c_ℓ needs, not this step. And the hypothesis on c_ℓ
is Theorem 3.8.3's c* for several blocks and the exact quantile for one.

**Lemma 3.10.2** (the stored scalars). [proved, refereed; (b) to first order in ū] In the model, for every row, block
and rise:

(a) ȳ_j ≥ ‖y_j‖;

(b) t̄_j ≥ tan φ_j, provided cos φ_j ≥ 10⁻⁹ and tan φ_j ≥ τ₀(n_j) = √(10⁷·(2n_j + 8)·ū), which is 0.0005 to 0.0008 for
blocks of 96 to 288 positions;

(c) κ_j·(1 − η_κ,j) ≤ κ̂_j ≤ κ_j·(1 + η_κ,j) whenever κ_j is in range, with η_κ,j the bound of the block's κ grid at
that rise;

and the query decodes ȳ_j, t̄_j and κ̂_j to the very f32 values the encoder checked.

*Proof.* (a) The encoder computes ‖y_j‖ in f64 with relative error at most (n_j/2 + 2)·ū and stores the first grid
value, or an exact escape, that is at least (1 + 10⁻⁷) times it. (b) It computes cos φ_j as ⟨ō_j, y_j⟩/(‖ō_j‖‖y_j‖),
clamps it to [10⁻⁹, 1], takes tan from it, and stores the first table value, or an escape, at least (1 + 10⁻⁷) times
that. Each ō_j[p] has the sign of y_j[p], so the three sums are of non-negative terms and the computed cosine has
relative error at most ε = (2n_j + 8)·ū to first order. The lower clamp does not act when cos φ_j ≥ 10⁻⁹. A computed
cosine of 1 or more gives a computed tan of 0; the bound that follows holds there too, because then
tan²φ_j ≤ 2ε·(1 + tan²φ_j). So the computed tan² is at least tan²φ_j − 2ε·(1 + tan²φ_j), and (1 + 10⁻⁷)² times it
is at least tan²φ_j once tan φ_j ≥ τ₀. (c) The encoder accepts a grid code only if the decoded value is within
0.999·η_κ,j of its f64 κ, and otherwise stores the nearest f32. The decoded values agree because both sides form the
same f32 products of the same table entries. ∎

The proof of (b) assumes that the squares in the encoder's f64 sums do not underflow; see Claim 3.10.13, case 3, and
Editor's query 23.

**Lemma 3.10.2′** (the stored tan against a floored table). [proved, unrefereed: the referee's condition and proof] In
the model, t̄_j ≥ tan φ_j for every row, block and rise, provided cos φ_j ≥ 10⁻⁹ and every value of the block's tan
table at that rise is at least τ₀(n_j).

*Proof.* If tan φ_j ≥ τ₀ this is Lemma 3.10.2 (b). Otherwise the stored value is a table value, or an escape, which is
taken only above every table value; either is at least τ₀ > tan φ_j. ∎

Condition (b) is not vacuous. Below τ₀ the computed tan can be anything down to 0 while the true one is not, so the
shortfall of the stored value can be total; in absolute terms it is at most √(2ε·(1 + tan²φ_j)), 2 to 4·10⁻⁷ at the
index's block sizes, and no term of the half-width covers it. The build's assertion compares the decoded tan with
the computed one and cannot see it (Claim 3.10.13). Lemma 3.10.2′ removes the condition on tan φ_j at the price of one
on the tables, which a build can assert and which the fitted tables meet with room when the fit ran. Under the model the
two conditions of (b) fail rarely: cos φ_j < 10⁻⁹ has probability at most 1.05·10⁻⁷⁴ per (row, block, rise) for blocks
of at most 4,096 positions, and tan φ_j < τ₀ at most 10⁻⁸⁶ at n_j = 96 and depth 8 (Proposition 3.10.12) [computed].

**Lemma 3.10.3** (the block norms). [proved, refereed; to first order in u] Δ̄_j ≥ ‖Δ_j‖ for every block, for an
index of dimension n ≤ 3,900.

*Proof.* ‖Δ_j‖² = ‖x_j‖² − 2α⟨x_j, m_j⟩ + α²‖m_j‖². The code holds the two squares as f64 sums and the product as an
f32 dot product of two rounded vectors, whose error is at most (n/64 + 8)·u·‖x_j‖‖m_j‖ (two casts, at most n/64 + 3
fused additions per lane, two or three rounded additions of the lanes, and Cauchy–Schwarz). It adds
2|α|·max(n/64 + 8, 70)·u·‖x_j‖‖m_j‖ and 10⁻¹²·‖x_j‖², takes the root, and multiplies by 1 + 10⁻⁷ before the cast. The
f64 errors, at most 3(n_j + 4)·ū·(‖x_j‖ + |α|‖m_j‖)², are covered by the two added terms when |α|‖m_j‖ ≤ 10⁷·‖x_j‖
and by the factor (1 + 10⁻⁷)² otherwise. ∎

**Lemma 3.10.4** (the deterministic sum, integer levels). [proved, refereed] Where the deterministic levels are
decided in integers, and given equation (1) of Lemma 1.6.1 for the built B_ℓ and δ_ℓ, |adet − ŝ| ≤ edet.

Lemma 1.6.1 (1) says that the exact integer accumulator Θ = 256·Hs + Ls of the entries looked up satisfies
|σΘ + B_ℓ − ŝ| ≤ δ_ℓ, with σ the tables' step, B_ℓ the sum of their offsets and δ_ℓ their slack; here δ_ℓ is chapter 1's
slack, not a failure probability.

*Proof.* At the first randomised level the code forms adet = fl32(fl64(B_ℓ + σ·Θ)) from the exact accumulator. σ·Θ is
exact in f64, the sum rounds once and the cast once, so |adet − (σΘ + B_ℓ)| ≤ (u + 2ū)·(|B_ℓ| + σ·THETA_MAX), and
by (1), |adet − ŝ| ≤ δ_ℓ + (u + 2ū)·(|B_ℓ| + σ·THETA_MAX). The code's edet is
fl32((δ_ℓ + 2u·(|B_ℓ| + σ·THETA_MAX))·(1 + 10⁻⁶)), which is larger. ∎

**Lemma 3.10.4′** (the deterministic sum, f32 levels). (a) [sketch: gap named: the own-table count is stated, not
derived; no referee read it] for own tables; (b) [proved, unrefereed; to first order in u; given (a)'s count and
Proposition 1.6.8 (ii)] for combined tables. Where the deterministic levels are evaluated in f32 (the k-NN refiner, and
any cluster opened without the integer state), with at most six deterministic levels and units of at most four fields,
|adet − ŝ| ≤ edet, whatever the signs of the fields' tables.

There adet is the f32 sum over the levels of the part values fl32(σ_p·S + o_p), S the exact integer sum of the entries
looked up, σ_p the part's step and o_p its offset, and edet is the f32 sum of the parts' allowances `err`.

*Argument for (a), and its gap.* To first order the roundings need 21 units of u·Σ|w|·max|E| per part (the tables 14,
the offset's cast 1, the part value 1, the six-level accumulation 5) against 48 + 2n_p in the allowance, n_p the part's
units. The count is stated, not derived step by step: the grid's half step per unit and the cast and sum of the
allowances are not counted against it, and no referee has read it.

*Proof of (b).* Fix a part of n_p units. For a unit i write s_i = Σ_f |w_q,f|·max|E_f| over its fields (so the group's
table carries 8u·Σ_i s_i·(1 + 10⁻⁶)), s^m_i the same for the centre, T^q_i the largest magnitude of the group's
computed table on the unit, T^c_i the largest magnitude of the combined values, σ_m the centre table's step and
θ^m_max,i its largest 16-bit entry on the unit. The part's allowance is

    err = 8u·Σ_i s_i·(1 + 10⁻⁶) + |α|·err_m + σ_p·n_p/2·(1 + 10⁻⁶)
          + Σ_i [4u·(T^q_i + |α|σ_m·θ^m_max,i + T^c_i) + 3u·65,536·σ_p] + 4u·|o_p| + 10⁻³⁰,

with err_m = n_p·σ_m/2·(1 + 10⁻⁶) + (48 + 2n_p)·u·Σ_i s^m_i the centre table's own allowance.

*Step 1: the tables.* Let X = σ_p·S + o_p be the part's value in real arithmetic on the stored step, offset and sum,
and X* its ideal value. Following a looked-up entry through the code: the group's fused chain errs by at most 4u·s_i;
the combine of the group's entry with α times the centre's, one fused operation, by at most u·(T^c_i +
|α|σ_m·θ^m_max,i); the shift and the product with the rounded reciprocal of the step by at most 3u·65,533·σ_p; the grid
by σ_p/2; the offset's cast by u·|o_p|; the centre's stored table, per unit of α, by at most n_p·σ_m/2 + 15u·Σ_i s^m_i
(the own-table count of (a) for the centre's tables: chain 4, minimum 4, shift 2, product 4, cast 1). So

    |X − X*| ≤ 4u·Σs_i + Σ_i u·(T^c_i + |α|σ_m·θ^m_max,i) + 3u·65,533·σ_p·n_p + n_p·σ_p/2 + u·|o_p|
               + |α|·(n_p·σ_m/2 + 15u·Σs^m_i).

Against err, the terms not used are, to first order: 4u·Σs_i, 4u·ΣT^q_i, 3u·Σ(T^c_i + |α|σ_m·θ^m_max,i), 3u·|o_p|,
|α|·(33 + 2n_p)·u·Σs^m_i, and 10⁻⁶ = 16.8u of each grid term. The 4u·T^q_i is untouched because the combine's rounding
is relative to its own result and to the centre's term, never to the group's table alone.

*Step 2: the part's value and the accumulation.* The part value is one fused operation, and adet = fl(adet + pv) once
per level, from 0. The first sum is exact. With at most six levels, a part value's own rounding and the at most five
later sums it enters cost at most 6u·|X| to first order, each partial sum being at most Σ|X| over the levels in
magnitude. Now

    |X| ≤ |X*| + |X − X*| ≤ Σ_i (T^q_i + 4u·s_i) + |α|·Σ_i s^m_i + err,

because the ideal group entry is within 4u·s_i of the computed one, whose magnitude is at most T^q_i. Charged to T^q_i,
not to s_i, which can exceed it when a field's table is one-signed or the fields of a unit cancel, the need is
6u·ΣT^q_i + 6u·|α|·Σs^m_i + 6u·err.

*Step 3: the comparison.* 6u·ΣT^q_i = 4u·ΣT^q_i + 2u·ΣT^q_i, and T^q_i ≤ s_i·(1 + 4u), so it takes the unused 4u·ΣT^q_i
and half of the unused 4u·Σs_i; 2u·Σs_i remains. 6u·|α|·Σs^m_i is 6 of the centre's unused 33 + 2n_p ≥ 41. In 6u·err,
the grid terms take 6u of their own 16.8u, and the float terms are of second order. Last, err is cast to f32 and the
at most six parts are added in f32: 7u of the whole, of which the grid terms pay from the 10.8u they have left (the
centre's 9.8u, its allowance having been cast once more), and the float terms from their spares. So the error of adet
is at most edet. No lower bound on T^q_i is used, and so no property of the tables' signs. ∎

The tables the fit ships do have entries of both signs in every field; the build does not check it, and (b) does not
need it.

Let W_j be the weights block j's tables are built from: fl32(q̃_p − fl32(α·m̃_p)) with own tables and q̃_p − α·m̃_p
with combined ones, q̃ and m̃ being the f32 casts of R_j x_j and R_j m_j.

**Lemma 3.10.5** (the tables of a block, own tables). [proved, refereed; to first order in u] For a block that has
risen at most four times, |Â_j − ⟨W_j, ō_j⟩| ≤ e_tab,j·(1 − 11u).

**Lemma 3.10.5′** (the tables of a block, combined tables). [proved, unrefereed; to first order in u; given
Proposition 1.6.8 (ii) of chapter 1, itself unrefereed] The same bound.

Proposition 1.6.8 (ii) of chapter 1 bounds the error of a combined table, in real arithmetic, by the allowance it
carries.

*Proof of both.* Â_j is the f32 sum over the block's rises of fl32(S·scale + off), with S the exact integer sum of the
entries looked up: a part has at most 256 units, so S < 2²⁴ and its conversion is exact. e_tab,j is the f32 sum of the
parts' allowances. A randomised field is one bit with entries ±2^−(b+1), so the products of a unit's fused chain are
exact. With own tables, in units of u·Σ_fields |W|·2^−(b+1) per part: the chain's three additions 3, the unit's minimum
3, the shift by it 2, the product with the rounded reciprocal of the step 4, the offset's cast 1, the part value 1, and
the accumulation at most 3: 17, against 48 + 2n_p ≥ 56 in the allowance. The rounding to the grid is half a step per
unit, the allowance's first term without its factor 1 + 10⁻⁶. With combined tables Proposition 1.6.8 (ii) bounds the
table sum in real arithmetic; the part value and the accumulation need 4 units more on each side, against 8 − 3 on
the group's and 48 + 2n_p − 13 on the centre's. So the true error is at most the allowance less 10⁻⁶ ≥ 16.7u of it;
the allowance's casts and the three additions into e_tab,j lose at most 5.7u. ∎

**Lemma 3.10.6** (the rotated weights; the term `ewj`). [proved, refereed; to first order in u] In the model, for
blocks of at most 4,096 positions and every code,

    |⟨W_j, ō_j⟩ − A*_j| ≤ 0.76·e_w,j,      e_w,j = fl32(4u·(l₁(R_j x_j) + 1.001·|α|·l₁(m̃)) + 10⁻³⁰),

with l₁ the sum of absolute values (the first as the code's f64 sum). With combined tables the bound is 0.26·e_w,j.

*Proof.* |ō_j[p]| < 1, so the left side is at most Σ_p |W_j[p] − (R_jΔ_j)[p]|. The f64 products differ from the exact
R_j x_j and R_j m_j by at most n_j·ū·‖x_j‖ and n_j·ū·‖m_j‖ per position, in all at most
0.032u·(l₁(R_j x_j) + |α|·l₁(R_j m_j)), since ‖x_j‖ ≤ l₁(R_j x_j) and n_j² ≤ 2²⁴. Each cast costs u times the entry.
With combined tables nothing else rounds: 1.032u on each sum. With own tables the product α·m̃_p costs u·|α m̃_p| and
the subtraction u·(|q̃_p| + |α m̃_p|): 2.032u on the query's sum and 3.032u on the centre's. The allowance is 4u on
each, less rounding. ∎

This term is the randomised levels' counterpart of chapter 1's e_fl, and it belongs to this chapter. It is stated
against x_j and the centre, not against Δ_j, as repair 3 of §3.3 requires, and that is what keeps it valid for a query
near a centre: when ‖x_j‖ ≫ ‖Δ_j‖ the weights' rounding is of the size of u·‖x_j‖ whatever ‖Δ_j‖ is, and so is the
allowance. The price is width. κ̂_j·e_w,j is about 3.4·10⁻⁶·‖x_j‖/‖Δ_j‖ of the block's random term at depth 1 and
n_j = 288 [model], so 1% of it when ‖x_j‖ is 3,000 times ‖Δ_j‖.

**Lemma 3.10.7** (κ's rounding and the slot). [proved, refereed] Let dκ_j = fl32(η_κ,j/(1 − η_κ,j) + 10⁻⁶) and
η_κ,j ≤ 0.88; as built η_κ,j ≤ 0.415 for an 8-bit grid, which has at least one step to the octave (mod.rs line
2104), and a 4-bit grid's η_κ,j is at most 5% of a low quantile of tan φ (mod.rs line 2136). For κ_j in range and
under Lemma 3.10.2 (c), |κ̂_j − κ_j| ≤ dκ_j·κ̂_j·(1 − u) and κ_j ≤ κ̂_j·(1 + dκ_j)·(1 − u). Hence, for reals
a and A with |a − A| ≤ E,

    |κ̂_j·a − κ_j·A| ≤ dκ_j·κ̂_j·|a| + κ̂_j·(1 + dκ_j)·E.

*Proof.* κ̂/(1 + η_κ) ≤ κ ≤ κ̂/(1 − η_κ), so κ − κ̂ ≤ κ̂·η_κ/(1 − η_κ) and κ̂ − κ ≤ κ̂·η_κ; the 10⁻⁶ pays for the cast
and the factor 1 − u. Then κ̂a − κA = (κ̂ − κ)·a + κ·(a − A). ∎

With a = Â_j, A = A*_j and E = e_tab,j + e_w,j this is the pair of terms the level carries for a coded block. The
factor (1 + dκ_j) on the slot is needed, because the code's κ-term multiplies the computed sum |Â_j| where the error
is proportional to the true one |A*_j|, and the two differ by up to E. Without the factor the allowance is short by
up to dκ_j·κ̂_j·min(E, |A*_j|), and the shortfall is attained (Measured). This is repair 1 of §3.3, for the slot the
build has.

**Theorem 3.10.8** (the computed interval contains the real one, as built). [proved, refereed; to first order in u]
Fix a row at randomised level ℓ, with at most four blocks, each risen at most four times, no f32 overflow, and
h_fix ≥ 4·10⁻⁶, η > 0, κ̂_j ≥ 0 and non-negative allowances (all as built). Suppose |adet − ŝ| ≤ edet (Lemma 3.10.4 or
3.10.4′, by the path), the bounds of Lemma 3.10.5 or 3.10.5′ and of Lemma 3.10.6 for the coded blocks, and Lemma 3.10.2
(c) with every κ_j in range. Let c′ = ĉ_ℓ/(1 + 15u), and let Ŝ_ℓ and H̄_ℓ be those of Proposition 3.10.1 with
b̄_j = ȳ_j·Δ̄_j, ā_j = ȳ_j·t̄_j·Δ̄_j and c_ℓ = c′. Then, as real numbers and for ψ ≥ 1,

    lb ≤ Ŝ_ℓ − H̄_ℓ      and      ub ≥ Ŝ_ℓ + ψ·H̄_ℓ.

As built the stored constant is ĉ_ℓ = fl32(c_ℓ·(1 + 10⁻⁶)) ≥ c_ℓ·(1 + 15.7u) for the certified c_ℓ of every source but
the sub-Gaussian one (one cast), so c′ ≥ c_ℓ and the theorem holds with the certified constant (`CLAIMS.md` C4,
refereed); for the sub-Gaussian constant see As built.

*Proof.* Let E₀ = q·m + α·m·r + η·adet + Σ_{j∈C} κ̂_jÂ_j be the estimate in real arithmetic on the f32 values, and
M₀ = |fl(α·m·r + q·m)| + |fl(η·adet)|.

*The estimate's error.* Ŝ − E₀ = η·(ŝ − adet) + Σ_j (κ_jA*_j − κ̂_jÂ_j). By the hypotheses and Lemma 3.10.7,
|Ŝ − E₀| ≤ B₁ := η·edet + Σ_j [dκ_j·κ̂_j|Â_j| + κ̂_j(1 + dκ_j)(e_tab,j + e_w,j)(1 − 12u)].

*The estimate's evaluation.* The fused product-and-sum, the product η·adet, their sum, each eb_j and each of the at
most four sums into e err by at most u times their results, and every partial sum is at most M₀ + Σ|eb_j| in
magnitude. So |e − E₀| ≤ u·[6M₀ + 5Σ|eb_j|], and the last subtraction adds u·(|e| + hh):

    lb ≤ E₀ − hh·(1 − u) + u·[7M₀ + 6Σ|eb_j|].

It is therefore enough that

    hh·(1 − u) ≥ H̄ + B₁ + u·[7M₀ + 6Σ|eb_j|].                                             (∗)

*The half-width's evaluation.* Let h_det be the sum, in real arithmetic on the f32 values, of the half-width's terms
other than the random one. Every term is non-negative, so each of the at most ten fused additions that form it (two for
the prefix, one per uncoded block, two per coded block) loses at most u times the final value: the computed sum is at
least h_det·(1 − 10u). The last fused addition, the product with 1 + 16u and the factor (1 − u) of (∗) give

    hh·(1 − u) ≥ ĉ_ℓ·sdv·(1 + 13u) + h_det·(1 + 3u),

with sdv the computed root. In the random term, each block's product ȳ_jt̄_jΔ̄_j(1 + 16u) loses 3u, its square times the
rounded 1/d_j loses 3u more, the at most three rounded sums lose 3u, and the root u: sdv ≥ √(Σ ā_j²/d_j)·(1 + 9u), so
ĉ_ℓ·sdv·(1 + 13u) ≥ c′·sd̄·(1 + 37u).

*Term by term in (∗).* h_fix and each ȳ_jΔ̄_j: equal, with 3u to spare. η·(e_fl + edet) against η·fl(edet + e_fl):
2u to spare. 7u·M₀ against 16u·fl(M₀): 9u·M₀ to spare. For a coded block, dκ_jκ̂_j|Â_j| + 6u|eb_j| against
fl(dκ_j + 16u)·|eb_j|: 10u·|eb_j| to spare. The slot: κ̂_j(1 + dκ_j)(e_tab,j + e_w,j)(1 − 12u) against κ̂_j times the
computed slot, which is at least (e_tab,j + e_w,j)(1 + dκ_j)(1 − 3u): 12u to spare. The random term: 37u to spare. The
second-order terms are below 200u² in all.

*The upper end.* ub costs one rounding more, the product ψ·hh. Since hh(1 − 2u) ≥ H̄ + B₁ + u[…] and ψ ≥ 1,
ψ·hh(1 − 2u) ≥ ψ·H̄ + B₁ + u[…]. Each term has one unit less than at the lower end: at least 1u to spare, on
η·(e_fl + edet), and 2u on the fixed term and the uncoded blocks.

*Underflow.* An underflow moves a sum or a product by at most 2⁻¹⁴⁹. Through the square root it moves more: if a
block's squared term underflows, the variance is short by up to 2⁻¹⁴⁷ and its root by up to 7.5·10⁻²³, so the random
term can be short by about 10⁻²¹. All of it is far inside the spare on the fixed term, at least 2u·h_fix ≥ 4·10⁻¹³. ∎

The count has little room in one place. The chain of rounded operations between the terms and lb takes up to 13u, and
the final factor gives 16u: the terms with no margin of their own (the fixed term and the uncoded blocks) have 3u.
The other terms carry their own margins, which is why the slot needs Lemmas 3.10.5 and 3.10.6 in the form given.

**Lemma 3.10.9** (the compares). [proved, refereed] Let t↑ be fl32(t) if that is at least t and the next f32 above it
otherwise, and t′↑ the same for t′ = fl64(t − tol). For every f32 x: x ≥ t′↑ ⟺ x ≥ t′ and x < t↑ ⟺ x < t. A NaN
satisfies neither.

*Proof.* Rounding to nearest returns one of the two f32 neighbours of t, so t↑ is the least f32 that is at least t.
The compares are ordered. ∎

**Corollary 3.10.10** (decisions; Theorem R as built). [proved, refereed] Under the hypotheses of Theorem 3.10.8, a
row taken in at randomised level ℓ has Ŝ_ℓ − H̄_ℓ ≥ t′, and a row left out with ψ ≥ 1 has Ŝ_ℓ + H̄_ℓ < t. So for every
ω a row scoring below t′ that is taken in, or a row scoring at least t that is left out, lies outside the real
interval of Proposition 3.10.1 on its harmful side. With ψ < 1 an out is a statistical exclusion and nothing more.

The real interval of a (row, level) depends on how the level was computed, through ŝ: the threshold sweep (integer
deterministic levels, combined tables) and the k-NN refiner (f32 deterministic levels, own tables) build their
deterministic tables on different f32 weights, so their Ŝ_ℓ differ by a quantity of the size of η·e_fl, and "the real
interval failed" is one event per path. Counted so, k-NN would pay up to 2·N·L events. What the two paths share is the
random part.

**Proposition 3.10.10′** (the events). [proved, unrefereed: the referee's statement and proof] For a row, a level
and a query let

    F⁺ = {X_ℓ > c′·sd̄_ℓ},      F⁻ = {X_ℓ < −c′·sd̄_ℓ},      sd̄_ℓ² = Σ_{j∈C_ℓ} (ȳ_j t̄_j Δ̄_j)²/d_j,

with X_ℓ as in Proposition 3.10.1. Under the hypotheses of Theorem 3.10.8 and Hypothesis D for the path's own ŝ, a row
with q·x ≥ t left out at level ℓ with ψ ≥ 1 lies in F⁺, and a row with q·x < t′ taken in lies in F⁻. F⁺ and F⁻ do
not depend on the path, and each has probability at most δ.

*Proof.* Out gives Ŝ_ℓ + H̄_ℓ < t ≤ q·x. By the identity in the proof of Proposition 3.10.1,
q·x − Ŝ_ℓ = D_fix + Σ_{j∉C_ℓ} ⟨Δ_j, w_j⟩ + X_ℓ with |D_fix| ≤ h_fix + η·e_fl and |⟨Δ_j, w_j⟩| ≤ ȳ_jΔ̄_j, so
X_ℓ > c′·sd̄_ℓ. In is the mirror image. X_ℓ depends on the row's rotated vectors and on Δ_j, and sd̄_ℓ on the stored
scalars and on Δ̄_j; α, Δ_j and Δ̄_j are computed the same way on both paths, and c′ comes from the stored constant.
None involves ŝ or a table. The probability is the last step of Proposition 3.10.1's proof. ∎

**Proposition 3.10.11** (the budget, as built). [proved, unrefereed], on Proposition 3.10.10′ and Theorems 3.7.1 and
3.8.6 (iii). In the model, under the hypotheses of Theorem 3.10.8 at every level (at most four blocks and four rises,
no f32 overflow, every κ_j in range, Lemma 1.6.1 (1) or Proposition 1.6.8 (ii) by path, n ≤ 3,900), under Hypothesis D
on each path (with q·x the score the exact read returns, which is Theorem 3.8.6 (iii)'s condition that the bounds bound
the exact-read score), under the conditions of Lemma 3.10.2 (b) or 3.10.2′ for every row (and with no underflow of the
squares in the encoder's sums; Editor's query 23), with ψ = 1 at every level, for a query, threshold and filter fixed
independently of ω, with δ = ε/(N·L) and N at least the row count:

(a) a threshold query returns R with Pr_ω[S(t) ⊆ R ⊆ S(t′)] ≥ 1 − N₀·L·δ ≥ 1 − ε, N₀ being the visible rows
that reach a randomised level;

(b) exact k-NN returns the k best visible entities with probability at least 1 − N·L·δ = 1 − ε.

*Proof.* (a) Which rows reach a randomised level does not depend on ω, and every decision before one holds for every
ω (chapter 1). By Proposition 3.10.10′ a row scoring at least t that is left out at level ℓ lies in that (row,
level)'s F⁺, a row scoring below t′ that is taken in lies in its F⁻, and a row in between has no harmful side. Each
event has probability at most δ, with the constant the build stores (at least c*, or the exact quantile for one
block). Sum over at most N₀·L events (Theorem 3.7.1). (b) The selection takes its first threshold from exact scores,
keeps the interval of every row the sweep takes in at a randomised level, drops and certifies by counts that exclude
the candidate, intersects a row's intervals across levels and stores exact scores unclamped. That is the rule of
Theorem 3.8.6 (iii), exact when every upper bound of the true k best and every lower bound of every other row holds.
By Theorem 3.10.8 and the argument of Proposition 3.10.10′, with the row's exact score in place of t, an upper bound
that fails puts its (row, level) in F⁺ and a lower bound that fails puts it in F⁻, whether the sweep or the refiner
computed it; the events are the same for both, so a level computed twice is counted
once: N·L one-sided events. ∎

The split of ε over levels is even, and the constant depends on the level only through its set of coded blocks. The
conditions of Lemma 3.10.2 (b) are events of ω; in a strict count their probabilities are added to the budget, and by
Proposition 3.10.12 they add nothing at these sizes (`CLAIMS.md` C2, remark (iii)).

*Status and sources.*

- The subsection is the track `theory/program/soundness-rand/` (`CLAIMS.md` C0–C12, with the scripts and their
  outputs; `NOTEBOOK.md`; `PROPOSED-TEXT.md` Part A, written as §3.X with results 3.X.1–3.X.11, numbered here 3.10.1–
  3.10.11), read by an independent referee (`referee/referee-1.md`: "the main theorem stands"; seven repairs R1–R7, all
  made in `CLAIMS.md` and `PROPOSED-TEXT.md`, which open with the referee's verdict per claim and where each repair was
  made; the referee's own transcription found 0 violations of Theorem 3.10.8 in 2,048,000 interval ends). Proposition
  3.10.1 is C1, with R5's degenerate blocks; Lemma 3.10.2 is C2, its (c) being C2 (d), and Lemma 3.10.2′ is C2 (b′),
  the referee's R3 condition; Lemma 3.10.3 is C3; Lemmas 3.10.4 and 3.10.4′ are C5 (a) and (b); Lemmas 3.10.5 and
  3.10.5′ are C6; Lemma 3.10.6 is C7; Lemma 3.10.7 is C8; Theorem 3.10.8 is C9, with R2's two figures (the upper end's
  least spare is 1u, not 2u; the underflow through the root is about 10⁻²¹, not 10⁻⁴³); Lemma 3.10.9 is C10; Corollary
  3.10.10 is C10′; Proposition 3.10.10′ is Proposition C10″, the referee's R1; Proposition 3.10.11 is C11, restated on
  F⁺ and F⁻ (R1) and with R6's two hypotheses (ψ = 1; q·x the exact read's score). The setting and the departures are
  C0, and what the chain rests on is C12, with R7's additions.
- Tags, from the referee's §5. [proved, refereed]: C1, C2 (a), (b), (d), C3, C5 (a), C6 for own tables, C7, C8, C9 and
  the two implications of C10′, the repairs to these being corrections of a remark or a figure; those counted to first
  order in u keep that in the tag. [proved, unrefereed]: Proposition 3.10.10′ and Lemma 3.10.2′, the referee's own
  statements; Proposition 3.10.11 as restated on them; Lemma 3.10.5′, which rests on Proposition 1.6.8 (ii), itself
  unrefereed; Lemma 3.10.4′ (b). [sketch: gap named]: Lemma 3.10.4′ (a). Lemma 3.10.4′ is C5 (b), which is
  [sketch: gap named] in `CLAIMS.md` and in the post-referee `PROPOSED-TEXT.md` (3.X.4′), and the parent referee agreed
  with that tag and went no further. Its gap as the track named it was combined tables, where the count needed every
  deterministic field's table to take either sign, which the build does not assert; its own-table count is stated,
  not derived, so (a) keeps the sketch's tag. Lemma 3.10.4′ (b) is O6 of the open items
  (`program/soundness-rand/open/CLAIMS.md`), which needs no property of the signs and which its referee
  (`open/referee/referee-1.md`) found "correct to first order, on the two counts it names", that is correct given
  (a)'s count for the centre's tables and Proposition 1.6.8 (ii); by the chapter's rule a result that rests on
  unrefereed steps is [proved, unrefereed] (Editor's query 28).
- The probabilities after Lemma 3.10.2 are the open items' O1 and O2 (Proposition 3.10.12). `CLAIMS.md` C2 gave
  "below 10⁻⁷⁴" for the first, a rounding of 1.10·10⁻⁷⁴ (with r = 2⁻⁸; the exact r₈ = 1/255 gives 1.035·10⁻⁷⁴, open O1's
  remark), and for the second a cap bound of about 10^(3 − 0.59·n_j) [sketch: gap named: the cap bound is quoted, not
  proved], which stays a sketch; O2's bound is proved and sharper at the index's sizes. The parent referee's §3.3
  corrected C2 (c)'s first account of the tan shortfall ("up to 0.47%, at tan φ near 3·10⁻⁷"): it can be total.
- The design is `research/design-studies/surge/integer-kernel.txt` §2 (Lemma R, Theorem R), refereed in
  `research/design-studies/surge/referee.txt` §6 ("correct with repair"). Lemma R is not transcribed, because the
  fixed-point multiplier it bounds was not built. Theorem R is Corollary 3.10.10, in the form the referee recommended
  ("the integer interval contains the ideal one for every rotation, so its failure event is inside the ideal one"), for
  an f32 interval. Chapter 1 had assigned the randomised levels' integer form to this chapter (§1.6).
- The track first wrote that the failure of the real interval is one event per (row, level) whatever path computed
  it. The referee found that false as worded (R1): ŝ is the path's own, so the two paths' real intervals are two
  events; the random part's events F⁺ and F⁻ are one. Proposition 3.10.11 counts those.
- The term `ewj`. This chapter's Open list said, before this subsection: "The existing `ewj` term when ‖x_j‖ ≫ ‖Δ_j‖
  (possibly out of date: Editor's query 21). The rotations referee observed, without checking, that today's allowance
  for the f32 cast has the shape of §3.3's repair 1 without the factor (1 + dk_j), and sits inside the kernel's 10⁻⁶
  only while ‖x_j‖ is within about ten times ‖Δ_j‖. It belongs to chapter 1's deterministic terms." Settled here: the
  term is the randomised levels' allowance for the rounding of the rotated weights (Lemma 3.10.6), it is this
  chapter's, and with the slot's factor it is covered for every ratio ‖x_j‖/‖Δ_j‖ (Lemma 3.10.7; Editor's query 21).
- Hypothesis D, Lemma 1.6.1 (1) for the built B_ℓ and δ_ℓ, and Proposition 1.6.8 (ii) are chapter 1's and keep its
  tags. Lemmas 3.10.3 to 3.10.6 and Theorem 3.10.8 count roundings to first order in u, as chapter 1's Lemma 1.6.2
  does; the second-order terms are below 10⁻⁴·u against spares of at least 1u (`CLAIMS.md` C12, item 8).

*As built* (the code at `91f0520`, 24 November 2026, which the track and both referees read; `crates/` is the same at
every later commit of that day, including the head of the branch).

- *Where the level is.* `rand_half`, `crates/liminal/src/v2/q.rs` lines 1395–1497: the decode of ‖y_j‖ (1407–1423),
  the constant part and its half-width, once (1425–1439), an uncoded block (1446), a rise (1450–1483), the estimate
  and the two terms of a coded block (1487–1491), the half-width and the bounds (1494–1496). The level's constants
  are filled at lines 1797–1836: `dk` = dκ_j + 16u (1822), the slot `ekw` = (`ej` + `ewj`)·(1 + `dmxj`) (1824), `csgl`
  (1825), `edw` (1829). The compares are lines 2039–2040, with the thresholds of lines 1627–1630 and
  `next_up_if_below` (`crates/liminal/src/query.rs` line 27).
- *The hand-over* from the integer deterministic levels is q.rs lines 1659–1674. It runs from integers to f32. The k-NN
  refiner (`Mode2::Interval`, q.rs line 1615) never takes the integer path.
- *The allowances.* `ewj`: `fill_rand`, q.rs line 699, from `rot2`'s sum (line 556) and `l1m`
  (`crates/liminal/src/v2/mod.rs` line 1923). `ej`: q.rs line 1702, the sum of the parts' `err`
  (`crates/liminal/src/v2/kern.rs` line 90 for own tables, line 1037 for combined ones). `dmxj`: q.rs lines 1767–1772,
  from `eta_steps` (mod.rs line 1082). `nd`: `cluster_q2w`, q.rs lines 780–784. The f32 deterministic levels with
  combined tables: q.rs lines 1919–1941 with kern.rs lines 952–1042.
- *The encoder.* `encode_cluster`, mod.rs lines 1773–1878: ‖y_j‖ (1785–1810), the cosine, tan and κ (1829–1831), tan's
  code (1841–1856), κ's (1858–1873); the assertion that the decoded scales are not below the computed ones is line
  1855. The constants: mod.rs lines 2046–2064 and `level_constant`, `crates/liminal/src/v2/tail.rs` lines 205–230,
  which multiplies every constant but the sub-Gaussian one by 1 + 10⁻⁶ before the cast to f32.
- *Departures from the design* (`integer-kernel.txt` §2): no output step, multiplier, integer margin or int16 state;
  the estimate and half-width are recomputed from every coded block at each level, not updated incrementally; κ is
  decoded in f32 from one or two 16-entry tables times ȳ_j; the κ-rounding term is (dκ_j + 16u)·|κ̂_jÂ_j| in place of
  `mulhi(|P|, dmx + 2⁻¹²)`; the slot is (e_tab,j + e_w,j)·(1 + dκ_j) in place of ⌈K·(e_j + ew_j + σ_j/2)⌉; the design's
  constant slack per coded block is replaced by the 16u terms and the final factor; the dial is on the out side and the
  tolerance on the in side only; the tables are 16-bit with a step per part.
- *The referee's repairs to the design*, and their fate. The truncating `mulhi` chain does not exist; its counterpart
  is Lemma 3.10.7. The saturation of Din and Dout does not arise; a NaN bound decides nothing, and an overflow is
  Proposition 3.10.14. The restriction of the k-NN threshold to deterministic bounds does not apply, because the build
  pays N·L events and uses Theorem 3.8.6 (iii).
- *What the subsection does not cover, with sizes.*
  - A group whose calibration pool is empty keeps all-zero tan tables: it fails Lemma 3.10.2′, and every tan is
    then stored by escape. "The fit ran" is a hypothesis of Lemma 3.10.2′, not a fact the build checks.
  - The model's exact y_j = R_j w_j also leaves out the f64 rounding of what enters it: e_c is a cancelling
    difference, w_j a rounded quotient, x_j and m_j rounded products with τ. Together about 3ū·Σ_c|Δ_V,c·z̃_c|, some
    10⁻¹⁵, inside the 3u·h_fix ≥ 7·10⁻¹³ to spare on the fixed term.
  - Lemma 3.10.2 (b)'s two conditions are not asserted by the build; nor is Lemma 3.10.2′'s table floor. Under the model
    they
    fail with the probabilities of Proposition 3.10.12; outside them the statement is false (Claim 3.10.13). The
    assertion and the encoder repair that would remove them are to-dos in design/roadmap.md ("Soundness: code changes
    the proofs point to"); see Open.
  - Overflow: a decision at an overflow is Proposition 3.10.14; at HEAD it needs two blocks in the clamp event at once.
  - The rotation in floating point is outside the model; Proposition 3.10.16 bounds what it adds and shows it covered
    at the index's block sizes. §3.2's fourth condition speaks of slack "the width carries": as built that slack is
    the margins of 10⁻⁷ on ȳ_j and of the unused part of e_w,j, not a term (Editor's query 22).
  - The sub-Gaussian constant is cast to f32 without a margin; Theorem 3.10.8 holds for it with c′ = ĉ_ℓ/(1 − u) and
    21u to spare on the random term.
  - With a tolerance, a row taken in is certified to fl64(t − tol), within ū·|t − tol| of t − tol.

*Measured* [model]. Every figure in this block is by emulation, not on the binary: Python transcriptions of the code's
arithmetic (numpy float32 with a correctly rounded fused multiply–add, exact integers and rationals; the referee's,
exact integers rounded once per operation) on synthetic inputs (Editor's query 29). Scripts and outputs are in
`theory/program/soundness-rand/` and its `referee/`. No input broke the code's arithmetic; every weakened variant that
should break did, except two whose terms have room.

- *The referee's transcription* (`referee/ref_interval.py`): rows encoded by its own encoder, the theorem's c′,
  ψ ∈ {1, 1.5, 4}, the comparison in rationals. 0 violations in 2,048,000 ends, least slack 12.0u·hh; 1,005, 3,547 and
  212 of 192,000 with the final factor, the 16u term of the constant part and e_w,j removed.
- *Theorem 3.10.8* (`t1_interval.py`): 4,608,000 interval ends, with own and combined tables, weights generic, within
  10⁻⁷ to 10⁻¹ of α times the centre's, at f32 midpoints, and built for half-step table entries; codes random and
  adversarial; κ and the deterministic sum at their worse ends. 0 violations; least slack 13.4u·hh. With the final
  factor removed: 29 violations in 460,800. With the 16u term of the constant part removed: 10,577. With e_w,j = 0:
  876. With the slot's factor (1 + dκ_j) removed: 25. With 1u for 4u in e_w,j, and with dκ_j for dκ_j + 16u: 0 each
  (4u has room by Lemma 3.10.6, and dκ_j is at least 10⁻⁶ = 16.8u already).
- *The slot's factor against ‖x_j‖/‖Δ_j‖* (`t2_ekw.py`: one block at depth 1, tables with an entry 2·10⁻⁴ short of
  half a step in every unit, |y| = 0.1, tan φ = 0.75, c = 7.9, ‖x_j‖/‖Δ_j‖ from 1 to 10⁵, η_κ = 0.14%, 1.5%, 2.9%). The
  code as built: 0 violations in 14,400 ends. Without the factor: 32 in 7,200 when the estimate's constant part is 0,
  all with combined tables, 256 positions, η_κ = 2.9% and ‖x_j‖/‖Δ_j‖ = 10² or 10³, by at most 0.22% of the
  half-width; none when the constant part is 0.3, where the unused part of its 16u allowance is larger.
- *Lemma 3.10.4* (`t3_prefix.py`): 0 violations in 307,200 rows over own and combined tables, f32 and integer levels;
  the error reached 0.86 of edet. *Lemma 3.10.4′ (b)* (`open/o2_prefix.py`): 0 violations in 86,400 rows with field
  tables of both signs, mixed and one-signed, largest error 0.855 of edet; the referee's own transcription
  (`open/referee/ref_prefix.py`): 0 in 57,600 rows, the proof's ledger never short in 2,400 configurations, smallest
  spare 4.9u·Σs_i against the 2u claimed.
- *Lemma 3.10.3* (`t4_nd.py`): 0 violations in 24,000 blocks; when x_j is within 10⁻⁹ of α·m_j the bound is up to
  2.5·10⁶ times ‖Δ_j‖, a cost in width.
- *Lemma 3.10.2* (`t5_scalars.py`): for uniform directions, 0 of 21,925 rises with a stored scale below the true one.
  For rows built to violate condition (b): the escape's value of tan was below the true one in 9 of 3,000 rows placed
  within 10⁻⁷ to 10⁻² of a point of the code, and in 3,000 of 3,000 rows whose sub-bit rise codes coordinates carrying
  less than 10⁻¹⁸ of ‖y_j‖². The referee's construction (`referee/ref_scalars.py`, 3,000 rows, two seeds) finds more:
  168 and 151 failures with an all-zero table, 782 and 779 with the tightest table a fit could hold, 14 and 17 rows
  whose computed tan is exactly 0 against a true 2·10⁻⁸ (a shortfall of 100%), and failures up to a true tan of
  6.2·10⁻⁵ at 96 positions (0.24·τ₀), none at or above τ₀; with a table whose first value is τ₀, 0 failures in 6,000
  rows.
- *Lemma 3.10.6* (`t8_misc.py`): the weights' rounding reached 0.81 of the 4 units allowed with own tables and 0.57
  with combined ones, on 4,000 blocks whose casts err by almost u.
- *Lemma 3.10.9* (`t7_compare.py`): 36·10⁶ compares at 2·10⁶ thresholds, 0 mismatches.
- *Proposition 3.10.1 on the built encoder* [model; by simulation] (`t6_law.py`): the error is orthogonal to y_j to
  10⁻¹⁴ and its norm is ‖y_j‖ tan φ_j to 10⁻¹³; 594 one-sided tail frequencies at 1 to 4 sd (9·10⁶ rows; blocks of 16,
  of 32 with a sub-bit first rise, and of 96 positions; overall, by the scale chosen and by tercile of tan φ) lie
  within 3.39 standard errors of the law, where the largest of 594 standard normals is about 3.57.

#### At HEAD: the stored tan φ, overflow and the rotation in floating point

The chain above holds under three things the build does not assert: that the stored tan φ_j is at least the true one
(Lemma 3.10.2 (b), Lemma 3.10.2′), that no decision is taken at an f32 overflow, and that the stored rotation is exactly
orthogonal. This subsection says how often the first fails in the model (Proposition 3.10.12), shows that without its
conditions it is false (Claim 3.10.13), finds what a decision at an overflow needs (Proposition 3.10.14), and bounds
the rotation's rounding and shows it covered at the index's block sizes (Lemma 3.10.15, Proposition 3.10.16). In this
subsection m = n_j is a block's number of positions.

**Proposition 3.10.12** (the angle of a rise under the model). [proved, refereed]; the figures are [computed]. Let
the direction of y ∈ ℝ^m be uniform, as it is for y_j = R_j w_j with R_j Haar.

(a) If a rise codes a fixed set K of k′ < m positions at depths between 1 and D, then for c > 0, with a = k′/2,
b = (m − k′)/2, r_D = 1/(2ᴰ − 1) and x = k′·(c/r_D)² < 1,

    Pr[cos φ < c] ≤ I_x(a, b) ≤ x^a/(a·B(a, b)) · max(1, (1 − x)^(b−1)),

with I_x the regularised incomplete beta function and B(a, b) the beta function. If the rise codes the whole block,
cos φ ≥ r_D/√m always.

(b) If m ≥ 3 and the rise reads B_r bits of the block's code in all, then for τ > 0

    Pr[tan φ < τ] ≤ 2^(B_r)·τ^(m−1)·(1 + τ²)^(1−m/2)/((m − 1)·W_m),     W_m = √π·Γ((m−1)/2)/Γ(m/2).

For c = 10⁻⁹·(1 + 10⁻⁶), D = 8 and every 16 ≤ k′ < m ≤ 4,096 the bound of (a) is at most 1.05·10⁻⁷⁴, largest at
m = 4,096, k′ = 16. For the rises the build makes it is at most 10⁻¹¹²: a rise that codes part of a block has depth 1
(r₁ = 1), and a rise that codes the whole block has cos φ ≥ 1/(255·64) = 6.1·10⁻⁵, so the event is empty. At τ = τ₀(m)
and B_r = 8m, (b) gives 10⁻¹⁷·⁶, 10⁻⁸⁶·², 10⁻¹⁹⁶ and 10⁻⁴⁵⁹ at m = 16, 96, 288 and 4,096.

*Proof.* (a) A coded entry ō_p is the centre of the cell of y_p/(λ·rms) on a grid of step 2^(1−d), d ≤ D the position's
depth: it has the sign of y_p and 2⁻ᴰ ≤ |ō_p| ≤ 1 − 2⁻ᴰ. So ⟨ō, y⟩ = Σ_K |ō_p||y_p| ≥ 2⁻ᴰ·‖y_K‖₁ ≥ 2⁻ᴰ·‖y_K‖₂ and
‖ō‖ ≤ (1 − 2⁻ᴰ)·√k′, whence cos φ ≥ r_D·‖y_K‖/(√k′·‖y‖), and {cos φ < c} ⊆ {‖y_K‖²/‖y‖² < x}. For a uniform direction,
‖y_K‖²/‖y‖² has the law Beta(a, b) (the ratio of independent χ² variables with k′ and m − k′ degrees of freedom to their
sum), whose density is at most t^(a−1)·max(1, (1 − x)^(b−1))/B(a, b) on [0, x]; integrate. With K the whole block,
‖y_K‖ = ‖y‖. The number of coded positions is a multiple of 16 or the whole block, and a rise of rate below 1 has
depth 1, one of rate 1 or more one depth on every position. (b) ō is one of at most 2^(B_r) vectors that do not depend
on y: position p takes one of 2^depth_p values, whatever the scale chosen. So {tan φ < τ} lies in a union of at most
2^(B_r) caps of angular radius θ = arctan τ. A cap of radius θ ≤ π/2 on S^(m−1) has measure
∫₀^θ sin^(m−2)t dt/W_m ≤ sin^(m−1)θ/((m − 1)·cos θ·W_m), and sin θ = τ/√(1 + τ²), cos θ = 1/√(1 + τ²). ∎

The clamp of Lemma 3.10.2 acts when the computed cosine, dot̃/(√c̃n·yn + 10⁻³⁰⁰) in the encoder's f64 sums, is below
10⁻⁹. Within (2m + 8)·ū of cos φ, which holds when ‖y‖ ≥ 10⁻³⁰ so that the 10⁻³⁰⁰ is negligible, that event lies in
{cos φ < 10⁻⁹·(1 + 10⁻⁶)}, the event (a) bounds. So both conditions of Lemma 3.10.2 (b) fail, in the model, with
probability far below any budget. They are not asserted, and the next result shows inputs that break the conclusion.

**Claim 3.10.13** (the stored tan φ is at least the true one, for every input, at HEAD). [refuted] The encoder at HEAD
computes cosf = clamp(dot̃/(√c̃n·yn + 10⁻³⁰⁰), 10⁻⁹, 1), tanf = √(max(1 − cosf², 0))/cosf and tneed = tanf·(1 + 10⁻⁷),
and stores the first table value, or an escape, at least tneed. Its assertion (mod.rs line 1855) compares the stored
value with tanf and so sees none of the following four failures, each with inputs (the true tan² being the exact
rational (‖ō‖²‖y‖² − ⟨ō, y⟩²)/⟨ō, y⟩² of the same y and code).

1. *The clamp.* cos φ < 10⁻⁹: the stored value is 10⁹·(1 + 10⁻⁷) and the true one is larger. Input: a rise whose coded
   positions carry 10⁻¹³ to 10⁻⁹ of ‖y‖.
2. *Cancellation.* 1 − cosf² is formed from a cosf within (2m + 8)·ū of cos φ, so tan²φ is known only to
   ±2·(2m + 8)·ū·(1 + tan²φ). Input: 16 positions at depth 6 near a code point, true tan 3.0470·10⁻⁷, stored
   3.0388·10⁻⁷. The shortfall can be total: the computed cosine reaches 1 and the computed tan is exactly 0. The
   failures stop below τ₀(n_j), as Lemma 3.10.2 (b) says.
3. *Underflow of ‖y‖².* If every |y_p| is below 2⁻⁵³⁷ = 2·10⁻¹⁶² the squares vanish, yn = 0, the computed cosine clamps
   to 1 and tanf = 0 whatever the angle; up to about 10⁻¹⁵⁴ the squares are subnormal and the computed tan is wrong
   without being 0. The harm is bounded: the block's whole contribution is below 10⁻¹⁵⁰·‖Δ_j‖ (Editor's query 23).
4. *A stale code.* `rand_choose` (mod.rs lines 409–445) starts from an objective of +∞ and takes a scale only if its
   objective is smaller. The objective is +∞ for every scale when some rise has ⟨ō, y⟩² ≤ 10⁻³⁰⁰ and
   ‖ō‖²‖y‖² ≥ 1.8·10⁸; then no scale is taken, and the row keeps the previous row's code of the block and the previous
   block's sums, so the stored code, κ and tan belong to different vectors. Input: a block whose coded positions at a
   part-block rise are all 0 and whose norm is above 6,708. The premise of Lemma 3.2.1, that the code is a function of
   the row's own rotated vector, fails for such a row (Editor's query 24). Under the model it needs cos φ < 10⁻¹⁵⁰,
   inside the clamp event.

Cases 1 and 4 lie outside cos φ_j ≥ 10⁻⁹, and case 2 outside tan φ_j ≥ τ₀ with a table that has a value below τ₀;
Lemma 3.10.2 (b) and Lemma 3.10.2′ exclude them by condition. Case 3 is outside the rounding count of Lemma 3.10.2 (b),
which assumes no underflow.

**Proposition 3.10.14** (a decision at an overflow). [proved, refereed]; the probability is [computed]. Call a *decision
at an overflow* a value lb = +∞ or ub = −∞ at a randomised level: the row is taken in, or left out, whatever the
threshold. Let the level have at most four coded blocks, suppose the bounds of Lemma 3.10.5 or 3.10.5′ and of Lemma
3.10.6, and Lemma 3.10.2 (c), and let M_∞ = 2¹²⁸·(1 − 2⁻²⁵), so that a real number below M_∞ in magnitude rounds to a
finite f32.

(a) A decision at an overflow has e = ±∞ and hh finite. If c0 and every eb_j are finite (Remark 3.10.14′ shows that
they are), at least two of these at most five numbers are 2¹⁰⁰ or more in magnitude, and (|c0| + Σ_j |eb_j|)·(1 + 4u) ≥
M_∞. In particular one block cannot produce it unless |c0| ≥ 2¹⁰⁰.

(b) Σ_j [(1 + η_κ,j)·‖y_j‖‖Δ_j‖/cos φ_j + κ̂_j·e_slot,j] ≥ (M_∞ − |c0|)·(1 − 6u). If |c0|, every ‖y_j‖‖Δ_j‖ and every
κ̂_j·e_slot,j are at most 10¹⁰ and η_κ,j ≤ ½, two blocks have cos φ_j ≤ 1.2·10⁻²⁰ and one of them cos φ_j ≤ 1.8·10⁻²⁸:
both in the clamp event, with independent rotations, so under the model the probability is at most the square of
Proposition 3.10.12 (a)'s bound, below 10⁻¹⁴⁷ per row, level and pair of blocks.

*Proof.* (a) lb = fl(e − hh) = +∞ with hh ∈ [0, ∞) needs e = +∞ (if e is finite, e − hh ≤ e < M_∞; if hh = +∞ or NaN,
lb is −∞ or NaN); likewise ub = −∞ needs e = −∞ and fl(hh·ψ) < +∞. e is c0 plus the eb_j added one at a time, each sum
rounded. A partial sum is infinite only if its exact value reaches M_∞ in magnitude, and a finite partial sum is at most
(|c0| + Σ|eb_i|)·(1 + u)³ before the last addition. If all terms but one were below 2¹⁰⁰, then before the large term T ≤
2¹²⁸ − 2¹⁰⁴ is added the partial sum is below 2¹⁰², after it the exact value is below 2¹²⁸ − 2¹⁰⁴ + 2¹⁰² < M_∞ and
rounds to at most 2¹²⁸ − 2¹⁰⁴, and each later term of less than 2¹⁰⁰ leaves it there.
(b) |eb_j| ≤ κ̂_j|Â_j|·(1 + u) and |Â_j| ≤ |A*_j| + e_tab,j + e_w,j by Lemmas 3.10.5 and 3.10.6;
κ̂_j·(e_tab,j + e_w,j) ≤ κ̂_j·e_slot,j; and κ̂_j|A*_j| ≤ (1 + η_κ,j)·κ_j‖ō_j‖‖Δ_j‖ = (1 + η_κ,j)·‖y_j‖‖Δ_j‖/cos φ_j by
Lemma 3.10.2 (c), Cauchy–Schwarz and κ‖ō‖ = ‖y‖/cos φ. Insert in (a). For the numbers: the largest of four terms is at
least (M_∞ − 10¹⁰)/4 − 10¹⁰, so cos φ_j ≤ 1.5·10¹⁰·4/3.4·10³⁸ = 1.8·10⁻²⁸; a second term is at least 2¹⁰⁰ − 10¹⁰, so
cos φ_j ≤ 1.5·10¹⁰/1.27·10³⁰ = 1.2·10⁻²⁰. ∎

**Remark 3.10.14′** (the terms are finite). [proved, unrefereed: the referee's addition] If hh is finite, then c0 and
every eb_j are finite, so the hypothesis of Proposition 3.10.14 (a) always holds. *Proof.* An infinite c0 makes the
16u term of the constant part infinite and with it hh, and an infinite eb_j makes (dκ_j + 16u)·|eb_j| infinite. ∎

So at HEAD a decision at an overflow needs two clamp events in one row, or inputs of size 10³⁰ and more. An infinite
or NaN half-width decides nothing, because both compares are ordered.

**Lemma 3.10.15** (one reflector). [proved, refereed] Let γ_k = kū/(1 − kū). For v ≠ 0 with n entries let
H = I − 2vvᵀ/(vᵀv), which is exactly orthogonal. If no product underflows, the row q′ computed from a row q as
d = fl(Σ_i q_i·v_i), f = fl(2d/fl(vᵀv)), q′_i = fl(q_i − fl(f·v_i)) satisfies ‖q′ − qH‖ ≤ β_n·‖q‖ with β_n = (4n + 6)·ū,
for n ≤ 4,096.

*Proof.* The computed vᵀv is vᵀv·(1 + θ), |θ| ≤ γ_n, and the computed d is within γ_n·‖q‖‖v‖ of qᵀv (a sum of n
rounded products). With f̂ = 2qᵀv/(vᵀv), the computed f = 2d/fl(vᵀv)·(1 + δ₁) satisfies

    |f − f̂|·‖v‖ ≤ [2γ_n(1 + ū) + 2(ū + γ_n)]/(1 − γ_n)·‖q‖ =: c₁·‖q‖,    c₁ ≤ (4n + 2)·ū·(1 + 2⁻¹⁸)   for n ≤ 6·10⁴.

The update is q′_i = (q_i − f·v_i(1 + δ₂))(1 + δ₃), so ‖q′ − qH‖ ≤ |f − f̂|‖v‖ + ū·|f|‖v‖ + ū·(‖q − fv‖ + ū|f|‖v‖) ≤
‖q‖·[c₁ + ū(2 + c₁) + ū(1 + c₁) + ū²(2 + c₁)], using |f̂|‖v‖ ≤ 2‖q‖ and ‖q − f̂v‖ = ‖q‖. The bracket is (4n + 5)·ū plus
terms below (4n + 2)·ū·2⁻¹⁸, which is at most (4n + 6)·ū for n ≤ 6·10⁴. ∎

**Proposition 3.10.16** (the rotation in floating point). [proved, refereed]; the reaches are [computed]. Let R̃ be
the matrix `haar_rotation` returns for a block of m ≤ 4,096 positions: Householder QR of a Gaussian matrix in f64, with
Q accumulated explicitly one reflector at a time as in Lemma 3.10.15, and columns negated where the triangular factor's
diagonal is negative. Here R̃_j is the stored matrix and R_j an exactly orthogonal one near it, not §3.3's rounded copy.

(a) *The defect.* There is an exactly orthogonal R (the product of the reflectors of the computed vectors, with the
signs) such that

    ‖R̃ − R‖_F ≤ ε_Q(m) := √m·(exp((2m² + 8m)·ū) − 1) ≤ (2m² + 8m)·√m·ū·(1 + 10⁻⁸),

so ‖R̃ᵀR̃ − I‖₂ ≤ 2ε_Q + ε_Q², and R̃ is within ε_Q of its polar factor. ε_Q = 2.1·10⁻¹¹, 4.2·10⁻¹¹, 2.4·10⁻¹⁰ and
3.2·10⁻¹⁰ at m = 96, 128, 256 and 288.

(b) *A product.* For any order of summation, fused or not, ‖fl(R̃w) − R̃w‖ ≤ γ_m·‖R̃‖_F·‖w‖ ≤ ε_P(m)·‖w‖ with
ε_P = γ_m·√m·(1 + ε_Q): 1.0·10⁻¹³ at m = 96, 5.4·10⁻¹³ at m = 288.

(c) *The identity of Proposition 3.10.1.* Let ỹ_j = fl(R̃_j w_j) be the vector the encoder codes, let κ_j, ō_j, φ_j be
computed from ỹ_j, with A*_j = ⟨R̃_jΔ_j, ō_j⟩ (the stored matrix as real numbers), and write ε₁ = ε_Q + ε_P. Then for a
coded block

    ⟨Δ_j, w_j⟩ = κ_j·A*_j − ⟨R_jΔ_j, P e_j⟩ + D_j,     |D_j| ≤ κ_j‖ō_j‖‖Δ_j‖·(ε_Q + 2ε₁/(1 − ε₁)),

where e_j = κ_jō_j − ỹ_j, P is the projection orthogonal to R_j w_j and ‖P e_j‖ ≤ ‖ỹ_j‖·tan φ_j. For an uncoded block
|⟨Δ_j, w_j⟩| ≤ ‖Δ_j‖‖ỹ_j‖/(1 − ε₁).

(d) *Cover.* An uncoded block's term ȳ_jΔ̄_j covers it when ε₁ ≤ 1.4·10⁻⁷, a priori for m ≤ 3,308. A coded block's D_j
is covered by the part of the slot κ̂_j·e_slot,j that Lemma 3.10.6 leaves unused, 0.24·e_w,j with own tables and
0.74·e_w,j with combined ones, when

    √m·(3ε_Q + 2ε_P) ≤ 0.95u   (own tables),      ≤ 2.9u   (combined tables).

With ε_Q of (a) the left side is 0.010u, 0.024u, 0.19u and 0.27u at m = 96, 128, 256 and 288; the conditions hold a
priori for m ≤ 438 and m ≤ 636.

*Proof.* (a) Let Q̃_k be the computed matrix after step k and Q̂_k = H_0⋯H_k the exact product of the reflectors of the
computed vectors (H_k = I when the vector is 0). Row by row, Lemma 3.10.15 gives Q̃_k = Q̃_{k−1}H_k + F_k with
‖F_k‖_F ≤ β_(m−k)·‖Q̃_{k−1}‖_F. Since H_k is orthogonal, ‖Q̃_k − Q̂_k‖_F ≤ ‖Q̃_{k−1} − Q̂_{k−1}‖_F + β·(√m + ‖Q̃_{k−1} −
Q̂_{k−1}‖_F), that is ‖Q̃_k − Q̂_k‖_F + √m ≤ (1 + β_(m−k))·(‖Q̃_{k−1} − Q̂_{k−1}‖_F + √m). So
‖Q̃_m − Q̂_m‖_F ≤ √m·(Π(1 + β_n) − 1) ≤ √m·(exp(Σ_{n=1}^m (4n + 6)ū) − 1), and Σ(4n + 6) = 2m² + 8m. The signs multiply
columns by ±1 exactly. A singular value σ of R̃ has |σ − 1| ≤ ε_Q, the polar factor is the nearest orthogonal matrix,
and ‖R̃ᵀR̃ − I‖₂ = max|σ² − 1|. An underflowing product moves a result by at most 2⁻¹⁰⁷⁴, below 10⁻³⁰⁰ over the 3m³
operations. The argument uses no property of the reflectors' vectors beyond v ≠ 0, so the rounding in the reduction
changes which orthogonal matrix R is, not how far R̃ is from it.
(b) Each entry is a sum of m products, each rounded or fused, in some order: its error is at most
γ_m·Σ_k|R̃_ik||w_k| ≤ γ_m·‖R̃_i‖‖w‖; take the norm over i. ‖R̃‖_F ≤ √m + ε_Q.
(c) Let E = R̃_j − R_j and d = ỹ_j − R_jw_j = Ew_j + (fl(R̃_jw_j) − R̃_jw_j), so ‖d‖ ≤ ε₁‖w_j‖ and
‖w_j‖ = ‖R_jw_j‖ ≤ ‖ỹ_j‖/(1 − ε₁). R_j is orthogonal, so ⟨Δ_j, w_j⟩ = ⟨R_jΔ_j, ỹ_j⟩ − ⟨R_jΔ_j, d⟩, which gives the
uncoded bound. For a coded block ỹ_j = κ_jō_j − e_j with e_j ⟂ ỹ_j and ‖e_j‖ = ‖ỹ_j‖tan φ_j, and
⟨R_jΔ_j, κ_jō_j⟩ = κ_jA*_j − κ_j⟨EΔ_j, ō_j⟩. Split e_j = Pe_j + (e_j − Pe_j): the part along R_jw_j has norm
|⟨e_j, R_jw_j⟩|/‖w_j‖ = |⟨e_j, d⟩|/‖w_j‖ ≤ ε₁‖e_j‖. So D_j = −κ_j⟨EΔ_j, ō_j⟩ − ⟨R_jΔ_j, d⟩ − ⟨R_jΔ_j, e_j − Pe_j⟩, and
the three terms are at most κ_j‖ō_j‖‖Δ_j‖·ε_Q, ε₁‖Δ_j‖‖ỹ_j‖/(1 − ε₁) and ε₁‖Δ_j‖‖e_j‖, where ‖ỹ_j‖ = κ_j‖ō_j‖cos φ_j and
‖e_j‖ = κ_j‖ō_j‖ sin φ_j are at most κ_j‖ō_j‖.
(d) Uncoded: Theorem 3.10.8 needs b̄_j = ȳ_jΔ̄_j ≥ ‖Δ_j‖‖w_j‖, and ȳ_jΔ̄_j ≥ ‖ỹ_j‖‖Δ_j‖·(1 + 10⁻⁷)²(1 − u)(1 − (m/2 +
2)ū) ≥ ‖ỹ_j‖‖Δ_j‖·(1 + 1.4·10⁻⁷) by the proofs of Lemmas 3.10.2 (a) and 3.10.3. Coded: Theorem 3.10.8's proof bounds the
slot's need by κ̂_j(1 + dκ_j)·[(1 − 11u)·e_tab,j + 0.76·e_w,j] and then uses only (1 − 11u)·e_w,j; the difference,
κ̂_j(1 + dκ_j)(1 − u)·(0.24 − 11u)·e_w,j ≥ κ_j·(0.24 − 11u)·e_w,j by Lemma 3.10.7, is claimed by nothing. By Lemma
3.10.6's proof e_w,j ≥ 4u·(Σ_p|v_p| + |α|Σ_p|μ_p|)·(1 − 2u) with v = R̃_jx_j and μ = R̃_jm_j, and
Σ|v_p| ≥ ‖R̃_jx_j‖ ≥ (1 − ε_Q)‖x_j‖, so e_w,j ≥ 4u(1 − 2u)(1 − ε_Q)·‖Δ_j‖. With ‖ō_j‖ ≤ √m the condition
√m·(3ε_Q + 2ε_P)·(1 + 3ε₁) ≤ (0.96 − 44u)(1 − 2u)(1 − ε_Q)·u follows from the one stated. With combined tables Lemma
3.10.6's constant is 0.26 in place of 0.76. ∎

The proposition makes the model's "R_j is exactly orthogonal and y_j = R_j w_j exact" cost nothing at the index's
block sizes (96 to 288 positions): the defect is covered by margins the build already carries. It does not touch the
law. In (c) the random part is ⟨R_jΔ_j, Pe_j⟩, and Lemma 3.2.1 gives it the law a_j·U_j if R_j is Haar and Pe_j is a
function of R_jw_j alone; the second fails by rounding, because the code is chosen from ỹ_j = R_jw_j + d. §3.2's
fourth condition prices that as a factor E[2^Q] on δ, which this result neither proves nor uses. "R_j is Haar" remains
a model of a pseudo-random matrix, as in §3.2, and the Gaussian generator was not transcribed.

*Status and sources.*

- The subsection is the open items of the soundness track, `theory/program/soundness-rand/open/` (`CLAIMS.md` O1–O8,
  `NOTEBOOK.md`, `PROPOSED-TEXT.md` Part A, with the scripts and their outputs), read by an independent referee
  (`open/referee/referee-1.md`: O1, O2, O3, O4, O5, O6 and O8 correct, O7 (a)–(c) correct with a repair, O7 (d) wrong;
  six repairs R1–R6, made in `CLAIMS.md`, which lists them at its end; the referee has not read the repaired text).
  Proposition 3.10.12 is O1 and O2; Claim 3.10.13 is O3; Proposition 3.10.14 is O7 (a) and (b); Lemma 3.10.15 is
  Lemma O8.1; Proposition 3.10.16 is O8. O6 is Lemma 3.10.4′ (b), above.
- Tags. Results the referee found correct as written enter as [proved, refereed]: O1 and O2, whose statements are
  unchanged (R4 corrected two remarks); O7 (b); O8, whose lemma is now stated for n ≤ 4,096, inside the range up to
  6·10⁴ the referee verified (R5), with the reaches 438 and 636 recomputed by the referee (the track had 430 and 620,
  on the safe side). The uncoded block's reach is 3,308: the referee's 3,318 is a slip, since ε₁ at m = 3,318 is
  1.4100·10⁻⁷ > 1.4·10⁻⁷ in its own `out_rot.txt` (the track had 3,000; Editor's query 31). O7 (a) was found right "with
  one line to add": that line, that the terms are finite when the half-width is, and its proof are the referee's (R1
  (i)); they are Remark 3.10.14′, [proved, unrefereed], and (a) is stated with finiteness as a hypothesis, as the
  referee read it. O3 is a refutation, reproduced by the referee on its own transcription and, for the stale code, on
  `rand_choose` copied verbatim and compiled (`open/referee/out_stale_rs.txt`); its first version's sub-case "NaN when
  ‖y‖² overflows" was withdrawn (R3: Rust's `f64::max` drops a NaN).
- Not entered. O7 (d), which claimed that the overflow cannot be removed by the encoder, is withdrawn: its row was
  computed with a stored tan of 0, which the repaired encoder cannot store. O4, O5, O7 (c) and the referee's O7 (c′)
  are statements about the encoder repair of `open/CODE-REPAIR.md`, which is not in the code; they are
  `PROPOSED-TEXT.md` Part B and stay out of this chapter until the repair is applied (Open).
- History. `CLAIMS.md` C12 item 4 described one overflow route, lb = +∞ through one block with κ̂_j|Â_j| above 10³⁷;
  Proposition 3.10.14 supersedes it: two terms must reach 2¹⁰⁰, and ub = −∞ is the mirror case. C12 item 5 measured the
  defect ‖R_jᵀR_j − I‖₂ at 2 to 3·10⁻¹⁵ with numpy's sums and estimated the identity's extra term at about
  4·10⁻¹⁵·‖Δ_j‖‖y_j‖ per block; Proposition 3.10.16 proves an a priori bound.

*As built* (the code at `52736f1`, identical under `crates/` to `91f0520`).

- The encoder's scalar path is `encode_cluster`, mod.rs lines 1773–1878, with `rand_choose` at lines 409–445 (the scale
  taken only if `obj < best`, line 437; the objective's quotient, line 435) and the κ grid search at lines 1858–1873.
  For a block that is exactly zero the search computes `base - 1` with `base = i64::MIN` (lines 1861–1862): it wraps in
  a release build and panics with overflow checks (Editor's query 25). The stored values it then writes (κ̂ = 0 by
  escape, tan 10⁹) are sound for a zero block, whose error is 0.
- `haar_rotation`, `crates/liminal/src/util.rs` lines 298–356; the matrix is stored once per block (mod.rs line 1956)
  and applied to an item by `dgemm` (mod.rs line 1760), to a query by `row64` or `dgemm` (q.rs lines 536, 588) and to a
  centre by a left-to-right sum (mod.rs line 1906).
- The query's handling of an infinite or NaN bound: both compares are ordered (q.rs lines 2039–2040); the refiner
  intersects intervals with `f64::max` and `f64::min` (q.rs line 4315), which drop a NaN, while `select_knn` sorts first
  intervals with `partial_cmp(..).unwrap()` (q.rs line 4293), which panics on a NaN (Editor's query 26). NaN bounds
  arise at HEAD from ∞ − ∞ at an overflow, and from a decoded κ̂_j = +∞ when ⟨ō_j, y_j⟩ = 0 (Degenerate blocks, above).
- A part-block rise codes 16 positions or more only if ⌊rate·n_j⌋ ≥ 1; whether `derive::design` can emit a positive
  rate below 1/n_j, for which `rate_depth` codes no position, was not checked (Editor's query 27).
- The conditions this subsection names are not asserted by the build; the encoder repair, a guard of `select_knn`
  against a NaN bound and an optional query-side guard against overflow are to-dos in design/roadmap.md ("Soundness:
  code changes the proofs point to").

*Measured* [model]. Every count is on a Python transcription of the code's arithmetic, not on the binary, except where
the Rust was compiled (Editor's query 29). Scripts and outputs are in `theory/program/soundness-rand/open/` and its
`referee/`.

- *Proposition 3.10.12* (`o1_prob.py`; the referee's `ref_prob.py`, 8,325,240 pairs). The largest bound of (a) over
  17 ≤ m ≤ 4,096 and 16 ≤ k′ < m is 10⁻⁷³·⁹⁸⁵ = 1.035·10⁻⁷⁴; with r = 1 it is 3.2·10⁻¹¹³. Against the closed form at k′
  = 2 the bound was never below it (985 cases; the referee's 2,280). By simulation with a depth-1 rise of 16 positions
  the frequency of the Beta event is 0.24 to 0.66 of the bound (the referee: 0.28 to 0.66), and {cos φ < c} never
  occurred outside it (the referee's 6·10⁶ directions). The cap bound of (b) was never below Simpson's rule (36
  cases) or the exact union by quadrature (49); at depth 1, m = 6, τ = 0.3: 87,661 events in 4·10⁶ against 87,776
  expected and 88,888 from the bound.
- *Claim 3.10.13* (`o1_tan.py`, 101,606 rises in 19 populations): the stored value at HEAD is below the true tan, or no
  κ exists, in 18,917. Case 2: within 10⁻¹⁷ to 10⁻⁷ of a code point, 948 of 3,000 rows short on the escape path; at 96
  positions with the tightest table a fit could hold, 352 of 1,000; the largest true tan among the failures 5.5·10⁻⁵ at
  96 positions and 7.9·10⁻⁵ in blocks of 16 and 64, below τ₀(n_j) in every case. Case 4: 4,499 of 6,000 rises with the
  previous row's state kept as the Rust does. The referee's transcription (`ref_tan.py`, two seeds): case 1, 2,996 and
  2,998 of 3,000 short; case 2, 648 and 632, the largest true tan 0.18·τ₀ and 0.21·τ₀; case 3, 6,000 of 6,000; case 4,
  4,446 and 4,547 of 6,000; and on the compiled routine a row of norm 5.5·10⁴ with its part-block positions 0 kept the
  previous row's code and sums.
- *Proposition 3.10.14* (`o3_overflow.py`; the referee's `ref_overflow.py`). Two coded blocks with ‖y‖ = ‖Δ‖ = 1,
  ‖ō‖ = 2, cos φ = 4·10⁻³⁹: eb = ±2.25·10³⁸ each, e = ±∞, hh = 1.1·10³³, so lb = +∞ or ub = −∞; one such block alone
  leaves e = 2.25·10³⁸, finite. In 200,000 random rows over 29 decades of ‖y‖ and ‖Δ‖, 1,405 decisions at an overflow
  at HEAD, every one with two terms of at least 2¹⁰⁰, and none violating (a) or (b).
- *Proposition 3.10.16* (`o4_rot.py`, a transcription of `haar_rotation` against 80-bit arithmetic, 40 matrices at
  m = 16 to 288, Gaussian and degenerate): one reflector's error at most 0.071 of β_n; ‖R̃ᵀR̃ − I‖₂ about 5·10⁻¹⁵ at m =
  96 and 8 to 9·10⁻¹⁵ at m = 288 for Gaussian input, at most 1.8·10⁻¹⁴ over all 40, and at most 2.8·10⁻⁵ of 2ε_Q + ε_Q²
  at m = 288; products at most 0.042 of their bound in 960; the identity's defect at most 3.7·10⁻³ of its bound in 480,
  in units of u/√m at most 5·10⁻⁶. The a priori bound of (a) is about 10⁵ times what is measured. The referee's
  transcription (8 matrices): 1.5·10⁻¹⁵ to 1.0·10⁻¹⁴.

## Part II: what any rule must pay

Part I computes the constant that a given rule needs, and Part II asks what any rule must pay. It begins with the
model itself: what the Haar assumption is needed for, and that the built seed is a public constant.

**What Part II borrows.** Five results of Part I are used below, each stated there in full: Lemma 3.2.1, the error
law (after a Haar rotation the coding error is A·u with u uniform on the unit sphere of y^⊥, whatever the code); Theorem
3.4.4, a bound on the error that holds with high probability for every query offset at once, at a price √k_W for a
subspace W of dimension k_W fixed independently of ω; Theorem
3.6.2, the centre-corrected, self-normalised interval for one block, whose repaired upper end is capped at b; Theorem
3.6.3 (R8), the same interval for several blocks; and Proposition 3.8.7, which bounds the probability that two of
one item's events both fail by Pr[Z ≥ 2], Z being the sum of the two normalised errors, again a sum of scaled sphere
coordinates.

### 3.11 What the law needs of the rotation, and the seed's width

Every result of Part I models the rotation as Haar. This section says exactly what Lemma 3.2.1 needs of the
rotation's law (Theorem 3.11.1), and what a rotation drawn from finitely many seeds can promise (Propositions 3.11.2
and 3.11.3, and the 64-bit seed). It ends with the seed as built, which is a public constant. Here y is one block of n positions,
z = R·y, ō a codeword that is a function of z, κ = ‖y‖²/⟨ō, z⟩, e = κō − z the error in rotated coordinates, E = Rᵀe,
A = ‖e‖ and Δ_⊥ = P_{y⊥}Δ; "the law" is Lemma 3.2.1's scalar statement that, given z, Δ·E has the law of A·‖Δ_⊥‖·U with U
one coordinate of a uniform unit vector of ℝ^(n−1). In this section d = n − 1, the block's degrees of freedom, and not
chapter 0's tolerance. V₂(ℝⁿ), the Stiefel manifold, is the set of orthonormal pairs in ℝⁿ.

**Theorem 3.11.1** (the exact condition). [proved, refereed] Let μ be a law on O(n), n ≥ 3. The following are
equivalent.

1. For every y, every Δ fixed independently of R, and every codebook (every measurable ō(z) with ⟨ō, z⟩ > 0), the law
   holds.
2. For every orthonormal pair (a, b), the pair (Ra, Rb) is uniform on the Stiefel manifold V₂(ℝⁿ).

For a bound in place of the exact law the following suffices: if for every orthonormal (a, b) the conditional law of Rb
given Ra has a density at most M against the uniform law on the unit sphere of (Ra)^⊥, then for every codebook
Pr[Δ·E ≥ x | z] ≤ M·Pr[A·‖Δ_⊥‖·U ≥ x], and with J independently rotated blocks the factor is M^J.

*Proof.* (2 ⇒ 1) Let a = y/‖y‖ and b = Δ_⊥/‖Δ_⊥‖. Uniformity on V₂ means that given Ra the vector v′ = Rb is uniform on
the unit sphere of (Ra)^⊥ = z^⊥. Now RΔ = (Δ·y/‖y‖²)·z + ‖Δ_⊥‖·v′ and e ⟂ z, so Δ·E = ⟨e, RΔ⟩ = ‖Δ_⊥‖·⟨e, v′⟩. Given
z, e is a fixed vector of z^⊥ of norm A and v′ is uniform on the unit sphere of z^⊥, a space of dimension n − 1, so
⟨e, v′⟩ has the law of A·U.
(1 ⇒ 2) Take y = a and Δ = b. For a unit vector field e(z) ∈ z^⊥ and a positive function t(z), the codebook
ō = z + t(z)·e(z) has κ = 1, error t(z)·e(z) and A = t(z). By 1, ⟨e(z), Rb⟩ has the law of U given z for every such
field. Apply this to the fields e_w(z) = P_{z⊥}w/‖P_{z⊥}w‖ for w in a countable dense set: given z, every one-dimensional
marginal of Rb in z^⊥ is that of the uniform law on the sphere of z^⊥, so by Cramér–Wold the conditional law of Rb is
that uniform law. It remains to show that Ra is uniform. Write T_F for the operator that sends a law ν on the sphere to
∫ unif(S(x^⊥)) dν(x). The conditional statement for (a, b) gives law(Rb) = T_F·law(Ra), and for (b, a) it gives
law(Ra) = T_F·law(Rb), so law(Ra) = T_F²·law(Ra). T_F commutes with rotations, so it multiplies the degree-k spherical
harmonics by a constant λ_k, the value at 0 of the normalised Gegenbauer polynomial: λ_k = 0 for odd k and |λ_k| < 1 for
even k ≥ 2 when n ≥ 3. So every harmonic component of law(Ra) of degree at least 1 vanishes, and Ra is uniform.
The bound with M: given z the density of v′ is at most M times uniform, so every conditional probability is at most M
times its uniform value; blocks are independent. ∎

The referee adds two unstated points, which do not change the statement. Statement 1 holds for almost every z. And
"the law" is the scalar law for one Δ: pair-uniformity does not give the law of the whole vector u of Lemma 3.2.1, so a
result that uses more than one direction of E at once, such as Theorem 3.4.4's subspace classes, is not covered by
condition 2 and would need uniformity of (Ra, R·W).

Haar measure satisfies 2, and so does any law invariant under R ↦ R·Oᵀ for every O fixing the block; asked for every
block, those O generate O(n), so that sufficient condition is Haar itself, while pair-uniformity is strictly weaker
(the track's H2, outside this chapter). A density ratio M costs c² → c² + 2·ln M at a sub-Gaussian tail, since the budget
becomes δ/M; a total-variation distance τ from pair-uniformity gives only Pr ≤ δ + τ, which needs τ ≲ δ.

**Proposition 3.11.2** (a finitely supported rotation leaves nothing random). [proved, refereed] Let R take
finitely many values R₁, …, R_S. For every y outside the finite union of proper subspaces ker(R_s − R_t), s ≠ t, the
matrix R is a function of z = Ry. For such y and any Δ not parallel to y there is a codebook, a function of z alone, for
which Δ·E = A·‖Δ_⊥‖ with probability one: the error sits at its Cauchy–Schwarz size, √d·sd.

*Proof.* If R_s y = R_t y then y ∈ ker(R_s − R_t), a proper subspace when R_s ≠ R_t. So z determines R, and RΔ_⊥ is a
function g′(z) with g′(z) ⟂ z. Take ō(z) = z + g′(z): then κ = 1, e = g′(z), and Δ·E = ⟨g′(z), RΔ⟩ = ‖Δ_⊥‖² =
A·‖Δ_⊥‖. ∎

The proposition refutes the exact conditional law, and "any codebook", for a codebook built with knowledge of Δ and of
the family. It does not refute a tail bound for the built codebook, which needs only the joint law of (e(z), RΔ).

The referee's point on its scope is this. [proved, unrefereed: the referee's remark] Proposition 3.11.2 applies word for
word to the index's own dense matrix, which is a function of a 64-bit seed and so takes at most 2⁶⁴ values, fewer than
the 2^(kn) of k sign rounds with truly random signs. So for the present build too, "for every codebook" holds only in
the Haar model, and Proposition 3.11.2 cannot be the reason to reject products of sign diagonals and Hadamard matrices.
The reasons are explicit failing inputs for the built code under one to four such rounds (the track's section B) and
Proposition 3.11.3.

**Proposition 3.11.3** (a budget below the seed's atom forces a deterministic bound). [proved, refereed] Let the
rotation be a function of B_s fair bits, or take S equally likely values (B_s = log₂ S). (i) For fixed (y, Δ) every event
has a probability that is a multiple of 2^(−B_s), so a half-width that is δ-valid with δ < 2^(−B_s) never fails.
(ii) Let the half-width be h = h(A, ‖Δ_⊥‖), a function of the stored error scale and of the query's norm, as c·sd is. If
it never fails for any fixed pair, then h(A, t′) ≥ A·t′ for every value A that occurs: it is at least the Cauchy–Schwarz
bound, which is c = √d in units of sd.

*Proof.* (i) is counting. (ii) Take y and a seed value ω₀, with rotation R₀ and error vector E₀ = R₀ᵀe(R₀y) of norm A₀,
orthogonal to y. The vector Δ = t′·E₀/A₀ is a fixed query, orthogonal to y, so ‖Δ_⊥‖ = t′. At ω = ω₀, an event of
positive probability, the error is A₀·t′ and the stored scale is A₀, so h(A₀, t′) ≥ A₀·t′. ∎

For blocks with d ≤ c² the width c·sd is already at least Cauchy–Schwarz, so nothing is lost by a deterministic bound
there.

**The 64-bit seed.** The rotations track drew the following from Proposition 3.11.3. If every rotation
comes from one 64-bit seed, S ≤ 2⁶⁴ and every per-event probability is a multiple of 2⁻⁶⁴ = 5.42·10⁻²⁰. The one-sided
budget δ = ε/(N·L) = 2.5·10⁻¹⁹ at N = 10⁹, L = 4 and ε = 10⁻⁹ is 4.6 atoms; with N rounded up to a power of two it is 1.07
atoms at N = 2³² and first falls below one atom at N = 2³³. [computed; arithmetic checked by the referee] The track
concluded that a build for more than about 4·10⁹ rows should draw its rotations from a seed of 128 bits or more.

The referee withdrew that conclusion. [proved, unrefereed: the referee's argument, a model of the generator as
independent Haar draws] The guarantee is the answer-level one, Pr_ω[answer wrong] ≤ ε = 10⁻⁹, which is 1.8·10¹⁰ atoms
at every N. The per-event δ is a step in a union bound under the Haar model, not a promise about seeds. For a generator
that behaves like 2⁶⁴ independent Haar draws, the number of seeds failing one event is about Poisson(δ·2⁶⁴), and the
fraction of seeds that fail a query is ε to within one part in 10⁵, whether δ·2⁶⁴ is 4.6 or 0.5. So nothing changes at
one atom, and "at most four seeds fail a given event" is not something the build establishes at N = 10⁹; it is what
δ-validity would mean if it were proved for the generator, and it is not. A longer seed is harmless and makes nothing
provable. The advice to use a longer seed above 4·10⁹ rows is withdrawn.

**The seed as built** is a public constant (As built), so S = 1: nothing is drawn, every event has probability 0 or 1
for given data and query, and every guarantee of this chapter is a statement in the Haar model, for data and queries
that do not depend on the constant. This sharpens the remark on the public seed in §3.5, which treats a party that reads
the seed; as built, every party can. If a real probability over ω is wanted, the change that buys it is drawing the
seed at build from the system's entropy and storing it, at any width, since the width matters only against ε and not
against δ.

*Status and sources.*

- Theorem 3.11.1 and Propositions 3.11.2 and 3.11.3 are A1, A2 and C1 of the rotations track
  (`theory/program/rotations/CLAIMS.md` sections A and C); the referee's verdicts in
  `theory/program/rotations/referee/referee-1.md` are "A1: no error found", "A2: no error found" and "C1: no error found"
  (Editor's query 15). T_F is the track's T (the Funk transform), renamed because T(a; x) is taken; B_s is the track's
  B, renamed because B counts a message's bits from §3.12 on. The remark on Proposition 3.11.2's scope is the referee's ("A2").
- The 64-bit seed is C2 of the track; its withdrawal is the referee's ("C2"). See Editor's query 16.

*As built* (the code at HEAD on 24 November 2026). The build's seed is a public compile-time constant:
`crates/liminal/src/index.rs` line 18 reads `pub const SEED: u64 = 20261112;` (line 5 when the referee wrote), and
design/system.md speaks of "a public seed" (referee, "C2").

### 3.12 The model and the caps

For one block coded in B bits, how narrow can a δ-valid half-width be? This section and the four after it answer
within a class of schemes; this one states the model in which the question is asked and the measure of a cap, which
every count of codewords below uses. Write T_d(x) = Pr[U ≥ x] for U one coordinate of a uniform unit vector in ℝ^d,
ζ = ζ_d(δ) for its upper δ-quantile, so that T_d(ζ) = δ and ζ·√d is the one-block constant c, ν = B/d for the rate in
bits per degree of freedom, and θ_ν for the angle with sin θ_ν = 2^(−ν), the angle a code of rate ν can reach.

The answer is proved for a class 𝓛 of schemes that contains the index's plain rule on one block, and the least mean
half-width in 𝓛 is, to first order, w* = ζ/√(4^ν − 1 + ζ²). The argument has three parts.

- *Achievability* (§3.13). A random code of rate ν leaves an angle φ close to θ_ν, so the plain rule's half-width is about
  ζ·tan θ_ν = ζ·(4^ν − 1)^(−½) (Theorem 3.13.4).
- *The converse in 𝓛* (§3.14). Validity against queries at every latitude v forces the half-width up to the error's length in
  a ζ-weighted norm, and no reconstruction at angle φ has that length below W_ζ(φ); counting caps shows that φ ≥ θ_ν
  for most items. Together these give w* (Theorem 3.14.5, Corollary 3.14.6).
- *Meeting the bound* (§3.15). Shrinking the estimate towards 0 by the factor 1/(1 + ξ²), with ξ = ζ·tan φ, attains W_ζ(φ), and
  so w* (Propositions 3.15.1, 3.15.2).

The confidence tax (Corollary 3.16.1, §3.16) turns w* into bits. Nothing is proved outside 𝓛, which leaves out
much of the index's certificate (see "What 𝓛 contains and what it leaves out", §3.14).

*The model.* The build draws ω from a probability space, independently of the item and the query. The item's block is a
unit vector y ∈ S^d ⊂ ℝ^(d+1); a lower bound for unit blocks is a lower bound for any scheme that must handle all norms,
and the upper bound scales by ‖y‖ when ‖y‖ is stored outside the B bits. The stored message is **c** = enc(y, ω) ∈ {1,
…, M}, M = 2^B = 2^(νd), with enc any measurable function, and nothing else about y is kept. The query offset Δ ∈
ℝ^(d+1) is fixed independently of ω, and the quantity to bound is Δ·y. At query time the scheme outputs an estimate ŝ =
est(**c**, Δ, ω) and a half-width h = hw(**c**, Δ, ω) ≥ 0, both any measurable functions; in particular h may depend on
the message, so a stored scale such as ‖y‖ tan φ counts inside **c**. The scheme is *one-sided δ-valid* if
Pr_ω[Δ·y − ŝ > h] ≤ δ for every (y, Δ), and *two-sided δ-valid* if Pr_ω[|ŝ − Δ·y| > h] ≤ δ for every (y, Δ). Since h is
random, "the least half-width" means its mean over y and Δ uniform on S^d and over ω.

**Lemma 3.12.1** (cap measure). [proved, refereed] On S^d ⊂ ℝ^(d+1), for 0 ≤ θ < π/2, the normalised measure of
a cap of angle θ is Ω_d(θ) = C_d·∫₀^θ sin^(d−1)t dt with C_d = Γ((d+1)/2)/(√π·Γ(d/2)), and

    C_d·sin^dθ/d ≤ Ω_d(θ) ≤ C_d·sin^dθ/(d·cos θ).

*Proof.* For the lower bound, sin^(d−1)t ≥ sin^(d−1)t·cos t, whose integral is sin^dθ/d. For the upper bound, the
derivative of sin^dt/(d·cos t) is sin^(d−1)t + sin^(d+1)t/(d·cos²t) ≥ sin^(d−1)t. ∎

Since C_d/d = (2πd)^(−½)(1 + O(1/d)),
Ω_d(θ)^(1/d) = sin θ·(1 + O(ln d/d)) for θ bounded away from π/2.

On the model's mean: a lower bound on the mean half-width of the model bounds the supremum over (y, Δ) of E_ω h; it says nothing about a single
y, and a scheme may be narrow on a set of y of measure up to M·Ω_d(θ) (the confidence track's referee,
`referee-lower-bounds.md` section 1(c)).

*Status and sources.* The confidence track, `theory/program/confidence/CLAIMS.md` part C1, revised after its referee,
`theory/program/confidence/referee/referee-lower-bounds.md` sections 1 to 5 and 7. A statement tagged [proved, refereed]
here is one whose statement and proof the referee read in the track and found no error in, and which the revision left
unchanged; a proof here may spell out a step the track leaves implicit (Editor's query 14). Its result names are listed
under Source names.

- The model: CLAIMS.md C1.0; referee section 1, "no error found as a formalisation of one block, one item, one query".
- Lemma 3.12.1: CLAIMS.md C1.1; referee section 8.

### 3.13 Achievability

A random code of rate ν leaves an angle φ close to θ_ν, so the plain rule of §3.1 on one block has a half-width of
about ζ·tan θ_ν. This section proves it in the model of §3.12: the rule's law (Proposition 3.13.1), its scalar
stored within the bit budget (Proposition 3.13.2), the angle a random code reaches (Proposition 3.13.3), and the
three together (Theorem 3.13.4).

**Proposition 3.13.1** (the scheme and its law). [proved, refereed] Let ω = (R, 𝒞): R a Haar rotation of ℝ^(d+1)
and 𝒞 a codebook of M unit vectors independent of R (𝒞 may be fixed). Store the index of the codeword nearest R·y, and
let φ be its angle to R·y and x₀ = Rᵀ·(that codeword). For φ < π/2 put Ê = Δ·x₀/cos φ. Then Ê − Δ·y = tan φ·‖Δ_⊥‖·U,
with Δ_⊥ = Δ − (Δ·y)y and U one coordinate of a uniform unit vector in ℝ^d, independent of (φ, **c**, 𝒞). Hence, for a
rule that depends on (φ, Δ) only, h = ζ_d(δ/2)·tan φ·‖Δ‖ is two-sided δ-valid and h = ζ_d(δ)·tan φ·‖Δ‖ is one-sided
δ-valid; and the scheme "if ζ·tan φ ≥ 1, output ŝ = 0 and h = ‖Δ‖" is also valid, because |Δ·y| ≤ ‖Δ‖ always.

*Proof.* Lemma 3.2.1 with ‖y‖ = 1: the error vector is tan φ·u, with u uniform on the unit sphere of y^⊥ given R·y, hence
given (φ, **c**). So Δ·(error) = tan φ·‖Δ_⊥‖·(u·Δ_⊥/‖Δ_⊥‖). Given φ the failure probability is
Pr[|U| > ζ_d(δ/2)·‖Δ‖/‖Δ_⊥‖] ≤ δ, since ‖Δ_⊥‖ ≤ ‖Δ‖. The switch to (0, ‖Δ‖) is a function of φ. ∎

This is the plain rule of §3.1 for one block.

**Proposition 3.13.2** (the scalar inside the bit budget). [proved, refereed] Proposition 3.13.1 stores the real
number φ, which the model does not allow. Store instead ĉ = cos φ rounded down on a geometric grid of ratio 1 + η_g, and
use ŝ = Δ·x₀/ĉ and t̄ = √(1/ĉ² − 1). Then g = cos φ/ĉ ∈ [1, 1 + η_g], ŝ − Δ·y = (g − 1)·Δ·y + g·tan φ·‖Δ_⊥‖·U, and
h = [η_g + (1 + η_g)·ζ·t̄]·‖Δ‖ is valid (ζ = ζ_d(δ/2) two-sided or ζ_d(δ) one-sided), with
t̄ ≤ (1 + η_g)·tan φ + √(3η_g).

*Proof.* |(g − 1)Δ·y| ≤ η_g‖Δ‖. t̄ ≥ tan φ because ĉ ≤ cos φ, so g·tan φ·‖Δ_⊥‖·|U| ≤ (1 + η_g)·t̄·‖Δ‖·|U|, and the event
{|U| > ζ} has probability δ given φ. Finally t̄² ≤ (1 + η_g)²/cos²φ − 1 = (1 + η_g)²tan²φ + 2η_g + η_g². ∎

With φ ≤ θ₁ < π/2 guaranteed, or the fallback of Proposition 3.13.1
outside it, the grid on [cos θ₁, 1] has ln(1/cos θ₁)/ln(1 + η_g) cells, so η_g = d⁻² costs O(log d) bits.

**Proposition 3.13.3** (the angle at rate ν). [proved, refereed] Let 𝒞 be M independent uniform points of S^d.
For every fixed y and θ, Pr[φ > θ] = (1 − Ω_d(θ))^M ≤ exp(−M·Ω_d(θ)). So with θ₁ defined by M·Ω_d(θ₁) = 2 ln d,
Pr[φ > θ₁] ≤ d⁻², and by Lemma 3.12.1, sin θ₁ = 2^(−ν)·(1 + O(ln d/d)) for fixed ν, so
tan θ₁ = tan θ_ν·(1 + O(ln d/d)), with tan θ_ν = (4^ν − 1)^(−½). The constant in O depends on ν and grows as ν → 0.

*Proof.* The M angles to R·y are independent, and each is at most θ with probability Ω_d(θ). ∎

A fixed covering code does the same without the d⁻² exception
(Böröczky and Wintsche give covering density at most d ln d + d ln ln d + 5d) [cited, unchecked: from the librarian's
summary]. Conversely, for any M points and y uniform, Pr[φ ≤ θ] ≤ M·Ω_d(θ), so no codebook has sin φ below
2^(−ν)(1 − a/d) on more than about e^(−a)/√(2πd) of the sphere: θ_ν is the least angle for schemes of Lemma 3.2.1's form.
[proved, unrefereed]

**Theorem 3.13.4** (achievability). [proved, refereed] For fixed ν > 0 and δ = δ_d with
ζ_d(δ_d)·√d ≥ 1, there is a scheme in the model, of B = νd + O(log d) bits and two-sided δ-valid, whose half-width
satisfies, for every (y, Δ) with ‖Δ‖ = 1, h ≤ ζ_d(δ/2)·tan θ_ν·(1 + O(ln d/d)) with probability at least 1 − d⁻² over ω,
and h ≤ 1 always. So E_ω h ≤ ζ_d(δ/2)·tan θ_ν·(1 + O(ln d/d)) + d⁻². The one-sided statement is the same with ζ_d(δ).

*Proof.* Propositions 3.13.1, 3.13.2 with η_g = d⁻², and 3.13.3. The additive terms η_g and ζ·√(3η_g) are O(1/d) relative to
ζ·tan θ₁, because ζ ≥ d^(−½) and tan θ₁ is a constant. ∎

Theorem 3.13.4's half-width is ζ·(4^ν − 1)^(−½). It is an upper bound, and the half-width of Proposition 3.15.2 below is
smaller by the factor √(1 + ξ²).

*Status and sources.* The confidence track, part C1, with its referee, as in §3.12.

- Propositions 3.13.1 to 3.13.3 and Theorem 3.13.4: CLAIMS.md C1.1; referee section 8, which did not check the
  constants inside the O(ln d/d) terms of Theorem 3.13.4. The remark on the least angle after Proposition 3.13.3 is
  CLAIMS.md C1.1, "The limit on tan φ", taken from `theory/program/codes/REPORT.md`; the referee's verdicts do not name
  it.

### 3.14 The class 𝓛 and the converse

This section proves the converse for a class 𝓛 of schemes whose estimate is linear in the query and whose half-width is
a multiple of its norm. Validity against queries at every latitude forces the half-width up to the error's length in a
ζ-weighted norm (Lemmas 3.14.1–3.14.3), and counting caps shows that the angle is at least about θ_ν for most items
(Lemma 3.14.4). Theorem 3.14.5 combines the two at every d and δ, Corollary 3.14.6 gives the first-order bound w*,
and Corollary 3.14.7 the bound used for numbers at the index's sizes.

**The class 𝓛.** The estimate is ŝ = Δ·ŷ(**c**, ω) for a reconstruction point ŷ(**c**, ω) ∈ ℝ^(d+1) of any length and
direction, and the half-width is h = h₁(**c**, ω)·‖Δ‖ with h₁ ≥ 0. The message, the seed and the code are unrestricted.
For fixed (y, ω) write e = ŷ − y, e_∥ = e·y = ŷ·y − 1, e_⊥ = ‖ŷ − (ŷ·y)y‖, ŷ = κ·x with x a unit vector and κ ≥ 0, and
φ = angle(x, y) ∈ [0, π]; if ŷ = 0, put φ := π, so e_∥ = −1 and e_⊥ = 0. Then e_∥ = κ cos φ − 1 and e_⊥ = κ sin φ.

**What 𝓛 contains and what it leaves out.** In 𝓛: one block with the
plain rule, whose estimate f·⟨ō, RΔ⟩ is linear in Δ (the centre correction of Theorem 3.6.2 (i) cancels identically) and
whose half-width c·‖y‖·tan φ·‖Δ‖/√d is a multiple of ‖Δ‖, with stored scales rounded up inside h₁(**c**, ω); and the
interval of Proposition 3.15.1. Not in 𝓛:

1. the radial slack η·|Ê| required after Lemma 3.2.1, which depends on the direction of Δ;
2. any intersection with the deterministic interval |Δ·y| ≤ ‖Δ‖‖y‖ or with an earlier level's interval, which the
   search loops make;
3. R8 (Theorem 3.6.3, and Theorem 3.6.2 (ii) for one block), which uses the same message and is never wider than
   Proposition 3.15.1's interval;
4. several blocks, where the half-width is √(Σ_j h₁,j²‖Δ_j‖²) and not a multiple of ‖Δ‖.

So the index's certificate is in 𝓛 only for one block with the plain rule, and Theorem 3.14.5 says nothing about (2) to
(4). Every statement about w* below is a statement about 𝓛 and one block. 𝓛 is a fair class there, but it excludes the
project's own refereed interval R8, so w* is "the least mean half-width in 𝓛" and never "the least half-width".

The converse rests on one function of the angle: W_ζ(φ) = ζ·tan φ/√(1 + ζ²tan²φ) for φ < π/2, and W_ζ(φ) = 1 for
φ ≥ π/2. It is the plain half-width ζ·tan φ, shrunk by √(1 + ζ²tan²φ) and capped at the deterministic bound 1.

**Lemma 3.14.1** (the algebra). [proved, refereed] (i) For e_⊥ ≥ 0, the maximum over v ∈ [−1, 1] of
−v·e_∥ + ζ·√(1 − v²)·e_⊥ is √(e_∥² + ζ²e_⊥²). (ii) The minimum over κ ≥ 0 of (κ cos φ − 1)² + ζ²κ²sin²φ is W_ζ(φ)²,
attained at κ = cos φ/(cos²φ + ζ²sin²φ) for φ < π/2 and at κ = 0 for φ ≥ π/2.

*Proof.* (i) Cauchy–Schwarz for (−e_∥, ζe_⊥)·(v, √(1 − v²)), with equality attainable because e_⊥ ≥ 0. (ii) For
cos φ ≤ 0 the first term is at least 1, which is W_ζ(φ)² there. Otherwise the quadratic in κ has its minimum where
cos φ·(1 − κ cos φ) = ζ²κ sin²φ, and its value there is ζ²sin²φ·(cos²φ + ζ²sin²φ)/(cos²φ + ζ²sin²φ)², which is
W_ζ(φ)². ∎

W_ζ(φ) increases in φ and in ζ.

**Lemma 3.14.2** (validity for one y and one family of queries). [proved, refereed] Let the scheme be in 𝓛 and
one-sided δ-valid. Fix y and v ∈ [−1, 1]. Then

    E_ω T_d( (h₁ + v·e_∥) / (√(1 − v²)·e_⊥) ) ≤ δ,

with the argument +∞ or −∞ by the sign of h₁ + v·e_∥ when √(1 − v²)·e_⊥ = 0, and T_d(0/0) := 0.

*Proof.* Let u′ be uniform on the unit sphere of y^⊥, independent of ω, and Δ = v·y + √(1 − v²)·u′. Each such Δ is a fixed
unit query, so Pr_ω[Δ·y − ŝ > h] ≤ δ for each u′; average over u′. Now Δ·y − ŝ = −Δ·e = −v·e_∥ − √(1 − v²)·(e·u′), and
e·u′ = e_⊥·U with U a coordinate of a uniform unit vector of ℝ^d, independent of ω. U is symmetric, so given ω the
failure probability is T_d((h₁ + v·e_∥)/(√(1 − v²)·e_⊥)). ∎

Averaging over u′ is legitimate because each Δ(u′) is a fixed query and u′ is independent of ω. The queries that bind are
those correlated with the item (v ≠ 0); this is where tan φ, rather than sin φ, enters (see "Why tan φ and not sin φ", §3.15).

**Lemma 3.14.3** (a grid of latitudes and the steep tail). [proved, refereed] Let v_i = sin(−π/2 + iπ/(m − 1)),
i = 0, …, m − 1, m ≥ 2, and ψ_m = π/(2(m − 1)). Fix ζ₀ ∈ (0, 1). For every y,

    Pr_ω[ h₁ < cos ψ_m·√(e_∥² + ζ₀²e_⊥²) ] ≤ m·δ/T_d(ζ₀).

*Proof.* Write (v, √(1 − v²)) = (sin ψ, cos ψ) with ψ ∈ [−π/2, π/2]. Then −v·e_∥ + ζ₀√(1 − v²)·e_⊥ =
√(e_∥² + ζ₀²e_⊥²)·cos(ψ − ψ*) for some ψ* ∈ [−π/2, π/2], the maximiser of Lemma 3.14.1 (i). A grid angle ψ_i lies within
ψ_m of ψ*, so −v_i·e_∥ + ζ₀√(1 − v_i²)·e_⊥ ≥ cos ψ_m·√(e_∥² + ζ₀²e_⊥²). If h₁ is below that, then
(h₁ + v_i·e_∥)/(√(1 − v_i²)·e_⊥) < ζ₀, and the i-th failure probability of Lemma 3.14.2 is at least T_d(ζ₀) (it is 1 when
√(1 − v_i²)·e_⊥ = 0). By Lemma 3.14.2 and Markov's inequality, Pr_ω[the i-th failure probability ≥ T_d(ζ₀)] ≤ δ/T_d(ζ₀).
The grid index depends on ω through ψ*, so take the union over all m indices. ∎

T_d(ζ₀)/δ is the factor by which the failure probability rises
when the half-width falls from ζ_d(δ) to ζ₀ standard units; it is exponential in d·(ζ_d(δ)² − ζ₀²)/2. At δ = 2.5·10⁻¹⁹,
cutting the half-width to 0.95 of the quantile multiplies the failure probability by 334 at d = 95 and 92 at d = 255
[computed, `c1_converse.py` part 2].

**Lemma 3.14.4** (the cap bound). [proved, unrefereed] For every fixed ω and θ ≤ π/2,
σ{y : φ(y, ω) ≤ θ} ≤ M·Ω_d(θ), with σ the uniform probability on S^d.

*Proof.* φ(y, ω) ≤ θ puts y in the cap of angle θ about the direction of ŷ(**c**, ω) for **c** = enc(y, ω). There are at
most M such directions, and a message with ŷ = 0 has φ = π and contributes none. ∎

**Theorem 3.14.5** (the converse in 𝓛, every d and δ). [proved, refereed] For every one-sided δ-valid
scheme in 𝓛 with M = 2^(νd) messages, every m ≥ 2, ζ₀ ∈ (0, 1) and θ ∈ (0, π/2],

    σ⊗μ{ (y, ω) : h₁ ≥ cos ψ_m·W_{ζ₀}(θ) } ≥ 1 − m·δ/T_d(ζ₀) − M·Ω_d(θ),

with σ the uniform probability on S^d and μ the law of ω, and so E_{y,ω} h₁ ≥ cos
ψ_m·W_{ζ₀}(θ)·(1 − m·δ/T_d(ζ₀) − M·Ω_d(θ)). A two-sided δ-valid scheme is one-sided δ-valid, so the same holds for it.

*Proof.* By Lemma 3.14.1 (ii), √(e_∥² + ζ₀²e_⊥²) ≥ W_{ζ₀}(φ), which is at least W_{ζ₀}(θ) when φ ≥ θ. Integrate Lemma 3.14.3
over y, and remove the set of Lemma 3.14.4. ∎

It bounds the mean over y uniform and ω, in 𝓛, for one block. The exceptions have two sources: the (y, ω) on which h₁
is below the error's ζ₀-weighted length, which validity at m latitudes limits to mass m·δ/T_d(ζ₀); and the items whose
angle is below θ, which M codewords limit to mass M·Ω_d(θ).

**Corollary 3.14.6** (first order). [proved, unrefereed] Let ν > 0 be fixed, d → ∞, and δ = δ_d → 0 with
ln(1/δ_d)/ln d → ∞. Then for one-sided δ-valid schemes in 𝓛,

    E_{y,ω} h₁ ≥ W_ζ(θ_ν)·(1 − o(1)) = ζ/√(4^ν − 1 + ζ²)·(1 − o(1)),   ζ = ζ_d(δ).

*Proof.* In Theorem 3.14.5 take m = d, T_d(ζ₀) = d²·δ and M·Ω_d(θ) = 1/d. Then cos ψ_m → 1, the exceptional mass is 2/d,
and sin θ → 2^(−ν) by Lemma 3.12.1. It remains to show W_{ζ₀}(θ)/W_ζ(θ) → 1. For 0 < x < 1,
T_d(x) = C′_d·∫ₓ¹(1 − t²)^((d−3)/2)dt with C′_d = Γ(d/2)/(√π·Γ((d − 1)/2)). Multiplying the integrand by t ≤ 1, or by
t/x ≥ 1, gives (1 − x²)^((d−1)/2)/(d − 1) ≤ ∫ ≤ (1 − x²)^((d−1)/2)/(x(d − 1)). With L(x) = −ln(1 − x²) this is
ln(1/T_d(x)) = ((d − 1)/2)·L(x) + ½·ln d + O(1) − r(x), with 0 ≤ r(x) ≤ ln(1/x). At ζ = ζ_d(δ) and ζ₀ = ζ_d(d²δ),
((d − 1)/2)·(L(ζ) − L(ζ₀)) ≤ 2 ln d + ln(1/ζ), and ((d − 1)/2)·L(ζ) ≥ ln(1/δ) − ½ ln d − O(1). Once δ is below a constant,
ζ ≥ c₀/√d for a constant c₀, so ln(1/ζ) = O(ln d), and 1 − L(ζ₀)/L(ζ) = O(ln d/ln(1/δ)) → 0. Since x = √(1 − e^(−L)) has
d ln x/d ln L = L/(2(e^L − 1)) ≤ ½, ln(ζ/ζ₀) ≤ ½·ln(L(ζ)/L(ζ₀)) → 0, for every size of ζ including ζ → 1. And
∂ ln W_ζ(θ)/∂ ln ζ = cos²θ/(cos²θ + ζ²sin²θ) ≤ 1, so W_{ζ₀}(θ)/W_ζ(θ) ≥ ζ₀/ζ → 1. ∎

Corollary 3.14.6 is a limit statement. At the index's budget, δ = 2.5·10⁻¹⁹, ln(1/δ)/ln d is 9.4 at d = 95 and 7.7
at d = 255, where ζ_d(d²δ)/ζ_d(δ) ≈ √(1 − 2 ln d/ln(1/δ)) and the corollary's choices are off by 8 to 15% (the referee's
figures). Numbers at the index's sizes therefore come from Corollary 3.14.7.

**Corollary 3.14.7** (Theorem 3.14.5 integrated). [proved, refereed] For ϑ ∈ (0, 1) and u ∈ (0, 1], let
ζ(u) = ζ_d(mδ/(ϑu)), or 0 if mδ/(ϑu) ≥ ½, and let θ(u) solve M·Ω_d(θ(u)) = (1 − ϑ)u. Then

    E_{y,ω} h₁ ≥ cos ψ_m·∫₀¹ W_{ζ(u)}(θ(u)) du.

*Proof.* By Theorem 3.14.5 with ζ₀ = ζ(u) and θ = θ(u), the event h₁ < cos ψ_m·W_{ζ(u)}(θ(u)) has probability at most
ϑu + (1 − ϑ)u = u (when ζ(u) = 0 the event is empty). The right side decreases as u decreases, so
u ↦ cos ψ_m·W_{ζ(u)}(θ(u)) lies below the quantile function of h₁, whose integral is E h₁. ∎

ϑ is the share of the exceptional mass given to the tail; the track writes ρ.

*Status and sources.* The confidence track, part C1, with its referee, as in §3.12.

- The class 𝓛 and what it contains and leaves out: CLAIMS.md C1.3, the latter from referee section 4, accepted. The
  convention φ := π for ŷ = 0 is the referee's repair 1(b): the first version's π/2 broke Lemma 3.14.4 at θ = π/2 with
  M = 1.
- Lemmas 3.14.1 to 3.14.3, Theorem 3.14.5 and Corollary 3.14.7: CLAIMS.md C1.3; referee section 4, with the verdicts "both parts
  checked by hand, including cos φ ≤ 0" (Lemma 3.14.1), "no error found; hypotheses used and not stated: none beyond 𝓛 and
  one-sided validity" (Theorem 3.14.5) and "the integrand is non-decreasing and lies below the upper quantile function"
  (Corollary 3.14.7). Theorem 3.14.5's proof uses Lemma 3.14.4 with the repaired convention, which the referee says leaves the
  theorem unaffected.
- Lemma 3.14.4: CLAIMS.md C1.3. The referee found the first version correct after its repair 1(b), which the revision
  adopted; the repaired text has not been re-read.
- Corollary 3.14.6: CLAIMS.md C1.3. The statement is unchanged from the version the referee read; the quantile step, which
  the first version checked only numerically, now has the referee's proof (section 4), and the pair has not been
  re-read.

### 3.15 Meeting the bound in 𝓛

Shrinking the plain estimate towards 0 by the factor 1/(1 + ξ²), with ξ = ζ·tan φ, attains the converse's W_ζ(φ), and
so w*. This section gives that scheme for a real angle (Proposition 3.15.1) and within the bit budget (Proposition
3.15.2), shows that one event serves it, the plain rule and capped R8 together (Proposition 3.15.3), compares one
side with two (Lemma 3.15.4), states the optimum in 𝓛, and gives its numbers at the index's block sizes.

**Proposition 3.15.1** (R8 with its half-width frozen at Ê = 0). [proved, unrefereed] In the scheme of Proposition
3.13.1 (a random or covering code, a Haar rotation, the code a function of R·y alone and φ the true angle, as Lemma 3.2.1
requires), with φ < π/2 stored as a real number, take

    ŷ = κ*·x₀,  κ* = cos φ/(cos²φ + ζ²sin²φ) = 1/(cos φ·(1 + ξ²)),  h₁ = W_ζ(φ) = ζ·tan φ/√(1 + ξ²),  ξ² = ζ²tan²φ,

and for φ ≥ π/2 take ŷ = 0 and h₁ = 1. With ζ = ζ_d(δ) the scheme is one-sided δ-valid for every (y, Δ). Conditionally
on φ its failure probability equals δ at v = Δ·y/‖Δ‖ = +ξ/√(1 + ξ²) and is smaller elsewhere; because that v depends on
φ, for a fixed query and a code whose φ varies the unconditional failure probability is below δ at every v. With
ζ = ζ_d(δ/2) it is two-sided δ-valid.

*Proof.* As in Lemma 3.2.1's proof, x₀ = cos φ·y + sin φ·u″ with u″ uniform on the unit sphere of y^⊥ and independent of φ.
So e = e_∥·y + e_⊥·u″ with e_∥ = κ* cos φ − 1 = −ξ²/(1 + ξ²) and e_⊥ = κ* sin φ = tan φ/(1 + ξ²). For a unit
Δ = v·y + √(1 − v²)·u′ with u′ fixed, Δ·e = v·e_∥ + √(1 − v²)·e_⊥·U. The one-sided failure probability given φ is
T_d((h₁ + v·e_∥)/(√(1 − v²)·e_⊥)), which is at most T_d(ζ) because h₁² = e_∥² + ζ²e_⊥² = ξ²/(1 + ξ²) and so
h₁ ≥ −v·e_∥ + ζ√(1 − v²)·e_⊥ by Lemma 3.14.1 (i), with equality at v = ξ/√(1 + ξ²). Two-sided: the lower tail is the mirror
image, v → −v. ∎

The theorist's runs gave 0.0090 to 0.0093 against δ = 0.01 at the worst v. The referee's
simulation over seven codes (the sign code at n = 8, a 2-bit scalar grid at n = 13, a ternary code at n = 5, random
codebooks of 512, 16, 2 and 1 words) and 63 cells never put the one-sided rate above δ (largest 0.0094 at δ = 0.01 and
0.0192 at δ = 0.02), and in every cell the rate matched the proof's conditional law within two standard errors
[model; `ref_sim_a4.py`].

*What Proposition 3.15.1 is and is not.*

1. It is not a new interval. For one block R8 has centre Ê/(1 + ξ²) and half-width ζ·tan φ·√(1 + ξ² − Ê²)/(1 + ξ²), with
   Ê = Δ·x₀/cos φ the unbiased estimate (Theorem 3.6.2 (ii) with b = 1, or Theorem 3.6.3). Proposition 3.15.1 has the same
   centre, since Δ·ŷ = Ê/(1 + ξ²), and the same half-width with Ê² dropped under the root. So its interval contains
   R8's for every outcome: it is R8 widened to its half-width at Ê = 0, which is the one change that puts it in 𝓛. §3.6
   already records that R8 at Ê = 0 is the plain width divided by √(1 + ξ²). What is new is only that this member of 𝓛
   meets Theorem 3.14.5.
2. It does not dominate the plain rule one-sidedly. "Narrower than the plain rule by √(1 + ξ²)" is a statement about
   half-widths, not about the bound an exclusion uses. Its upper end Ê/(1 + ξ²) + ξ/√(1 + ξ²) is above the plain upper
   end Ê + ξ exactly when Ê < −ξ·√(1 + ξ²)/(1 + √(1 + ξ²)), about −½·ζ·tan φ. In the referee's runs that held in 13 to
   22% of draws at v = 0, in 50 to 98% at v = −0.3 for codes with ξ² below 0.4 (15 to 23% for the codebooks of 16 words
   or fewer), and in over 99% at v = −0.9 [model; by simulation, `ref_sim_a4.py`]. So neither end should be used alone; Proposition 3.15.3
   shows that their minimum costs no second event.

**Proposition 3.15.2** (Proposition 3.15.1 inside the bit budget). [proved, unrefereed] Proposition 3.15.1 stores the
real number φ, and rounding φ up is not safe by itself: the bias e_∥ moves by (cos φ/cos φ̂ − 1)/(1 + ξ̂²), which W_ζ(φ̂)
does not cover. Instead store ĉ ≤ cos φ on a geometric grid of ratio 1 + η_g, so that g = cos φ/ĉ ∈ [1, 1 + η_g]; put
φ̂ = arccos ĉ ≥ φ, ξ̂² = ζ²tan²φ̂, κ̂ = 1/(ĉ·(1 + ξ̂²)), ŷ = κ̂·x₀ and h₁ = W_ζ(φ̂) + η_g. This is one-sided δ-valid at
ζ = ζ_d(δ).

*Proof.* e_∥ = κ̂ cos φ − 1 = (κ̂ĉ − 1) + (g − 1)·κ̂ĉ with κ̂ĉ = 1/(1 + ξ̂²) ≤ 1, so e_∥ = ê_∥ + ϵ_g with
ê_∥ = −ξ̂²/(1 + ξ̂²) and 0 ≤ ϵ_g ≤ η_g. And e_⊥ = κ̂ sin φ ≤ κ̂ sin φ̂ = ê_⊥. For every v,
−v·e_∥ + ζ√(1 − v²)·e_⊥ ≤ −v·ê_∥ + ζ√(1 − v²)·ê_⊥ + η_g ≤ √(ê_∥² + ζ²ê_⊥²) + η_g = W_ζ(φ̂) + η_g by Lemma 3.14.1 (i). So the
argument of T_d in the proof of Proposition 3.15.1 is at least ζ. ∎

With η_g = d⁻² the grid costs O(log d) bits, as in Proposition 3.13.2, and W_ζ(φ̂) ≤ W_ζ(φ)·(1 + O(d⁻¹)) on the event of
Proposition 3.13.3. So the bound of Theorem 3.14.5 is met at B = νd + O(log d) bits by Proposition 3.15.2.

**Proposition 3.15.3** (one event serves the plain rule, Proposition 3.15.1 and capped R8). [proved, unrefereed] Take
units ‖y‖ = ‖Δ‖ = 1, one block and real φ < π/2, and let 𝓔₁ = {v − Ê ≤ ξ·√(1 − v²)}, which is the event {−U ≤ ζ} of
probability 1 − δ given φ. On 𝓔₁ all three of the following hold:

- plain: v ≤ Ê + ξ;
- Proposition 3.15.1: v ≤ Ê/(1 + ξ²) + ξ/√(1 + ξ²);
- R8 with Theorem 3.6.2's cap: v ≤ 1 if Ê ≥ 1 or 1 + ξ² − Ê² < 0, and otherwise
  v ≤ min(1, (Ê + ξ·√(1 + ξ² − Ê²))/(1 + ξ²)).

So the smallest of the three upper ends is a one-sided bound that costs one event, not three.

*Proof.* By Proposition 3.13.1, v − Ê = −tan φ·√(1 − v²)·U, so 𝓔₁ is {−U ≤ ζ}. Plain: √(1 − v²) ≤ 1. Proposition 3.15.1:
v·(1 + ξ²) − Ê = (v − Ê) + ξ²·v ≤ ξ·(√(1 − v²) + ξ·v) ≤ ξ·√(1 + ξ²) by Cauchy–Schwarz. R8: Theorem 3.6.2's repaired
statement of the upper end, with b̄ = 1 and Ē = Ê, which is proved on this same event. ∎

Theorem 3.6.2's repaired statement is written on the two-sided event |U| ≤ c/√d, while the proof uses it on the
one-sided event 𝓔₁ (Editor's query 20). In
the theorist's simulation (d = 12, 512 random codewords, δ = 0.01, 400,000 draws per row) the smallest of the three ends
was exceeded at rates 0.0097 to 0.0102 at v = 0, ±0.3, 0.6, 0.9 and 0.99, and 0.0001 at v = −0.9 [model;
`c1_revision.log` part 4]. The remark after Theorem 3.6.3 that R8 and the plain interval have different events, so that
their minimum costs a second event, concerns several blocks, where the shares are unknown; for one block Proposition
3.15.3 shows a single event serves both (see Editor's query 13).

The cap is needed. Without it R8's upper end, used one-sidedly at ζ_d(δ), fails with probability rising to 2δ for aligned
queries: 0.0168 at v = 0.9, 0.0197 at 0.99 and 0.0200 at 0.999 (n = 13, M = 512, δ = 0.01), and 0.0394 at v = 0.99
(n = 5, δ = 0.02); with the cap it is at most δ in every cell, by simulation [model; referee section 2, `ref_sim_a4.py`;
reproduced by the theorist]. Its two-sided validity held in every cell.

**Lemma 3.15.4** (one side against two). [proved, unrefereed] (i) A two-sided δ-valid scheme in 𝓛 satisfies Theorem
3.14.5 with δ, and at v = 0 the stronger E_ω T_d(h₁/e_⊥) ≤ δ/2, because there both tails are equal. (ii) Proposition 3.15.1
with ζ_d(δ/2) is two-sided δ-valid. So the two-sided optimum in 𝓛 lies between w* at ζ_d(δ) and w* at ζ_d(δ/2). (iii) A
one-sided scheme run on Δ and on −Δ is a two-sided scheme at 2δ, since in 𝓛 the estimate is odd and the half-width even
in Δ. So one side costs at most one halving of δ.

*Proof.* (i) At v = 0 the error is e_⊥·U, which is symmetric. (ii) Proposition 3.15.1. (iii) Linearity. ∎

"Exactly one halving" would be wrong for ξ² not small. The two tails of Proposition 3.15.1 peak at v = ±ξ/√(1 + ξ²), and
at either peak the other tail is negligible: the largest sum of the two tails over v, in units of T_d(ζ), is 1.0000 at
d = 95 (ξ² = 0.19 and 1.38) and at d = 255, ξ² = 0.09; 1.035 at d = 255, ξ² = 0.018; and 1.91 at d = 255, ξ² = 0.001
(the referee computed 1.94) [computed, `c1_revision.log` part 3; `ref_num1.py`]. So for ξ² ≥ 0.09, Proposition 3.15.1 at
ζ_d(δ) is already two-sided δ-valid to four digits, and the one-sided and two-sided optima in 𝓛 coincide. The effect is
never more than ζ_d(δ/2)/ζ_d(δ) − 1 ≈ ln 2/(d·ζ²), which the track and the referee put at 0.5% at d = 255
(Editor's query 19).

**The optimum in 𝓛.** Theorem 3.14.5 with Corollary 3.14.6, and Propositions 3.15.2 and 3.13.3, all above, give: among schemes
in 𝓛, for one block, the least mean half-width at rate ν is, to first order in Corollary 3.14.6's regime,

    w*(ν, δ, d) = ζ/√(4^ν − 1 + ζ²) = ζ·tan θ_ν/√(1 + ζ²tan²θ_ν),   ζ = ζ_d(δ) (one-sided).

[proved, unrefereed: it combines refereed results with Proposition 3.15.2 and Corollary 3.14.6, which are not re-read] w* is
Theorem 3.13.4's target ζ·(4^ν − 1)^(−½) divided by √(1 + ξ²), with ξ² = ζ²tan²θ_ν; the target is the limit ξ → 0. The
plain rule is valid and wider than w* by √(1 + ξ²) at the ideal angle. The bound is forced by queries with latitude v up
to ξ/√(1 + ξ²) (0.13 at ξ² = 0.018, 0.29 at 0.09); a typical offset has |v| of order 1/√d, where R8's gain over
Proposition 3.15.1 is O(1/d), but the guarantee is for every query. Figure 3.3, after the table below, draws w* and the
plain half-width against the rate.

*Why tan φ and not sin φ* [proved, unrefereed]. For any code
of Lemma 3.2.1's form, if Δ is uniform on S^d and independent of (y, ω), the shrunk estimate cos φ·(Δ·x₀) has error
Δ·(y − cos φ·x₀), and ‖y − cos φ·x₀‖ = sin φ exactly. So the error is sin φ·U′ with U′ a coordinate of a uniform unit
vector in ℝ^(d+1), independent of φ, and the half-width ζ_{d+1}(δ)·sin φ·‖Δ‖ fails with probability exactly δ on average
over Δ. A converse that uses only the requirement averaged over independent (y, Δ) therefore proves at most
ζ_{d+1}(δ)·E sin φ, about ζ·2^(−ν). That rule is not valid for fixed queries: at δ = 0.01, by simulation, it failed in 1.8% of draws at
v = 0.3, 12% at 0.6, 48% at 0.9 and 78% at 0.99 [model; `c1_revision.py` part 4; the referee found
1.3%, 9.4%, 40% and 73% at 0.3, 0.6, 0.9, 0.999]. The tan comes from queries correlated with the item, which Lemma 3.14.2
uses. The ratio of the two forms is cos θ_ν = √(1 − 4^(−ν)): 0.968 at ν = 2, 0.866 at ν = 1, 0.541 at ν = ¼. The track
reads this as the difference between TurboQuant's 4^(−b) and 1/(4^b − 1) [cited, unchecked: from the librarian's
summary].

#### Numbers at the index's block sizes

[computed, `theory/program/confidence/c1_converse.py` part 3 and `c1_revision.py` part 1; rows (95, 1), (255, ¼) and
(95, ¼) reproduced by the referee's `ref_num1.py`.] One-sided, δ = 10⁻⁹/(10⁹·4) = 2.5·10⁻¹⁹, one block, in 𝓛. "Plain" is
ζ·tan θ_ν at the ideal angle; "mean" is the exact mean of W_ζ(φ) for Proposition 3.15.1 with a random code, Pr[φ > θ] =
(1 − Ω_d(θ))^M, which is the proved upper bound for real φ (Proposition 3.15.2's grid adds O(1/d)); "Corollary 3.14.7" is
Corollary 3.14.7's proved lower bound as a left sum of the non-decreasing integrand on 400 cells, maximised over m ∈ {5,
9, 17, 33} and ϑ ∈ {0.5, 0.8, 0.95}.

| d | ν | ζ_d(δ) | ξ² = ζ²tan²θ_ν | plain | w* | mean (upper) | Corollary 3.14.7 (lower) | 3.14.7/mean | 3.14.7/w* |
|---|---|---|---|---|---|---|---|---|---|
| 95 | ¼ | 0.7565 | 1.381 | 1.1754 | 0.7616 | 0.7852 | 0.7550 | 0.962 | 0.991 |
| 95 | 1 | 0.7565 | 0.191 | 0.4367 | 0.4002 | 0.4122 | 0.3908 | 0.948 | 0.976 |
| 95 | 2 | 0.7565 | 0.038 | 0.1953 | 0.1917 | 0.1972 | 0.1863 | 0.945 | 0.972 |
| 95 | 7 | 0.7565 | 0.000 | 0.0059 | 0.0059 | 0.0061 | 0.0057 | 0.944 | 0.970 |
| 255 | ¼ | 0.5186 | 0.649 | 0.8058 | 0.6275 | 0.6405 | 0.6106 | 0.953 | 0.973 |
| 255 | 1 | 0.5186 | 0.090 | 0.2994 | 0.2868 | 0.2910 | 0.2743 | 0.943 | 0.956 |
| 255 | 2 | 0.5186 | 0.018 | 0.1339 | 0.1327 | 0.1344 | 0.1265 | 0.941 | 0.953 |
| 255 | 7 | 0.5186 | 0.000 | 0.0041 | 0.0041 | 0.0041 | 0.0039 | 0.941 | 0.952 |

ζ_d(δ)·√d is 7.37 at d = 95 and 8.28 at d = 255, the one-block constants of the index's budget. At these sizes the
proved lower bound in 𝓛 is 4 to 6% below the proved upper bound, and 1 to 5% below the first-order w*. The rest is the
finite-d cost of the union over the grid of latitudes (2 to 3%) and of the integral over the steep tail (about 1%). The
plain half-width exceeds w* by √(1 + ξ²): 54% at ¼ bit and 9% at 1 bit on the block of 96 positions, 28% and 4% on the
block of 256, and under 2% from 2 bits up. These are one block at the ideal angle, inside 𝓛, not savings for the index
(see "What 𝓛 contains and what it leaves out", §3.14); its built code also has a tan φ 1.3 to 1.8 times the ideal
(`theory/program/codes/REPORT.md`), which makes ξ² larger. Where ζ·tan θ_ν > 1 (¼ bit) the plain half-width exceeds the
deterministic bound |Δ·y| ≤ ‖Δ‖‖y‖, an interval cut there is outside 𝓛, and w* is 0.76 and 0.63 of the deterministic
bound at d = 95 and 255; so the low-rate rows say least about the index.

![Figure 3.3: one block, one-sided, δ = 2.5·10⁻¹⁹: w* and the plain half-width against the rate, and both with the table's proved bounds as ratios to w* [computed: curves from w* and ζ·tan θ_ν; points from the table above]](fig/3-lower-bound.svg)

**Simulation** [model; `c1_revision.py` part 4: d = 12, 512 random codewords, δ = 0.01, 400,000 draws per
row, standard error 0.00016]. One-sided rates of "truth above the upper end". "Uniform" is Δ uniform and independent of
y; the other rows are fixed queries at latitude v. "sin" is the rule of the averaged requirement above.

| v | plain | sin | Proposition 3.15.1 | R8, no cap | R8 with cap | smallest of three | share with the 3.15.1 end above the plain end |
|---|---|---|---|---|---|---|---|
| uniform | 0.0074 | 0.0098 | 0.0031 | 0.0098 | 0.0097 | 0.0097 | 22% |
| 0 | 0.0102 | 0.0006 | 0.0024 | 0.0102 | 0.0102 | 0.0102 | 13% |
| 0.3 | 0.0064 | 0.0182 | 0.0075 | 0.0100 | 0.0100 | 0.0100 | 0.4% |
| 0.6 | 0.0005 | 0.1198 | 0.0090 | 0.0100 | 0.0100 | 0.0100 | 0% |
| 0.9 | 0.0000 | 0.4825 | 0.0000 | 0.0169 | 0.0099 | 0.0099 | 0% |
| 0.99 | 0.0000 | 0.7802 | 0.0000 | 0.0199 | 0.0098 | 0.0098 | 0% |
| −0.3 | 0.0068 | 0.0000 | 0.0001 | 0.0102 | 0.0102 | 0.0102 | 50% |
| −0.9 | 0.0000 | 0.0000 | 0.0000 | 0.0031 | 0.0001 | 0.0001 | 100% |

Every simulation, the referee's included, is at n ≤ 25 and δ ≥ 0.001; figures at δ = 2.5·10⁻¹⁹ are computed from the
formulae.

*Status and sources.* The confidence track, part C1, with its referee, as in §3.12.

- Proposition 3.15.1: CLAIMS.md C1.3, restated after the referee, whose verdict on the first wording was "no error found
  in the statement for real φ" (section 2) and who supplied the conditional wording and the case φ ≥ π/2; the
  restatement has not been re-read. *What Proposition 3.15.1 is and is not* is the referee's section 2, accepted in full.
- Proposition 3.15.2: CLAIMS.md C1.3. The repair and its proof sketch are the referee's (section 1(a)); the theorist wrote
  the proof out, and no one else has read it.
- Proposition 3.15.3: CLAIMS.md C1.3; the statement and proof are the referee's (section 2), not re-read by anyone.
- Lemma 3.15.4: CLAIMS.md C1.3; (iii) was corrected after the referee (section 4), who found "exactly one halving" wrong
  for ξ² not small. See Editor's queries 18 and 19.
- *Why tan φ and not sin φ* is the track's N2; the exact form is the referee's (section 3).

### 3.16 The confidence tax

The least mean half-width w* of §3.15 can be read the other way round: as the rate a certificate of given width needs.
This section compares that rate with the rate that makes the estimate's standard deviation equally small; the
difference is the price of confidence in bits.

**Corollary 3.16.1** (the confidence tax). [proved, unrefereed, given Proposition 3.15.2 and Theorem 3.14.5] In 𝓛, for one
block, one-sided and to first order in Corollary 3.14.6's regime, a δ-certificate of mean half-width w
(in units of ‖y‖‖Δ‖) needs

    R_cert(w) = ½·log₂(1 + ζ²·(1 − w²)/w²)

bits per degree of freedom, ζ = ζ_d(δ), while making the unbiased estimate's standard deviation tan θ_ν/√d equal to w
needs R_sd(w) = ½·log₂(1 + 1/(d·w²)). The tax is

    R_cert − R_sd = ½·log₂[ (w² + ζ²(1 − w²)) / (w² + 1/d) ],

whose limit as w → 0 is log₂(ζ·√d) = log₂ c bits per degree of freedom, with c the one-block constant; the limit needs
w ≪ 1/√d.

*Proof.* Solve w = ζ/√(4^ν − 1 + ζ²) for ν, which gives 4^ν = 1 + ζ²(1 − w²)/w², and tan θ_ν/√d = w, which gives
4^ν = 1 + 1/(d·w²); subtract the logarithms. As w → 0 the ratio tends to ζ²·d. ∎

Figures [computed,
`c1_revision.log` part 2; the referee reproduced 2.16, 2.90 and 3.03 at d = 255, the three limits, and 0.92]:

| d | c = ζ√d | 1/√d | limit (bits) | w = 0.3 | w = 0.1 | w = 0.03 | w = 0.01 |
|---|---|---|---|---|---|---|---|
| 95 | 7.37 | 0.103 | 2.88 | 1.30 | 2.41 | 2.82 | 2.88 |
| 255 | 8.28 | 0.063 | 3.05 | 0.92 | 2.16 | 2.90 | 3.03 |
| 767 | 8.69 | 0.036 | 3.12 | 0.49 | 1.63 | 2.75 | 3.07 |

At the limit a block of 256 positions pays about 97 bytes for confidence. The tax says that an interval of c standard
deviations needs a standard deviation c times smaller, at 6 dB per bit, with the exact form of the saturation at coarse
widths; nothing deeper is proved by it. At the index's sizes the proved bounds bracket w* within about ±5%, which is
±0.07 bit per degree of freedom.

*Status and sources.* The confidence track, part C1, with its referee, as in §3.12.

- Corollary 3.16.1: CLAIMS.md C1.3. The referee found the algebra correct and the condition misstated: the first version
  said w ≪ ζ, and the limit needs w ≪ 1/√d (section 5).

### 3.17 The union over N items: R9 corrected

Every threshold constant of Part I pays a union over the items that reach a randomised level, which costs about 2·ln N
in c². R9 (Claim 3.17.1) claimed that no per-item rule can avoid it. This section gives a counter-example to R9 as worded,
the form of R9 that is true, and a theorem that the union is attained for one block coded by the plain rule with a
random shared codebook. The idea is that, given the seed, distinct items' failures are independent (Theorem 3.17.2), so
a rule can only beat the union by making the failure probability itself depend heavily on the seed, which buys nothing
(Corollary 3.17.3); and for a random code it does not (Theorem 3.17.6).

*Setting.* Block j of every item in a group is rotated by the same Haar rotation R_j, and any codebook is shared; ω is
the whole shared seed. A **per-item rule** is any rule under which item i's decision at each level (exclude, include,
read on) is a function of item i's own stored messages, the seed ω and the query. Item i **fails** (event F_i) if some
level excludes it although it matches, or includes it although it does not. Δ′ = (R_jΔ_j)_j is the rotated query.

**Claim 3.17.1** (R9; what no per-item rule can beat). [refuted as worded, 21 November 2026]. If every decision at a
randomised level is a function of that item alone, and the answer must be exact with probability 1 − ε on every corpus
of N items, then Σ_ℓ T(a_ℓ; h_ℓ) ≤ (ε/N)(1 + o(1)) for every scale vector that occurs; the item's own exact quantile
with ε split over levels cannot be undercut, and N cannot be replaced by anything smaller.

**R9 as worded is false**
[refuted; the counter-example is the confidence track's referee's, `referee-lower-bounds.md` section 6]. Fix a set S′ of rotated queries with Pr[Δ′ ∈ S′] = ε, and let the rule exclude every
item when Δ′ ∈ S′ and otherwise read every item to the end. This is a per-item rule. The answer is wrong with
probability exactly ε on every corpus that has a match, and the mean per-item failure probability is ε, not ε/N. So the
union is avoided by any rule that makes its items fail together. Such a rule gains nothing by it, and Corollary 3.17.3
says so.

**Theorem 3.17.2** (independence given the seed). [proved, unrefereed] Let the N items be drawn
independently from one law, independently of ω. For any codebooks, any shared rotations, any number of blocks and levels
and any per-item rule, conditionally on ω the events F_1, …, F_N are independent with a common probability p(ω). Hence,
averaged over the random corpus,

    Pr[some item fails] = E_ω[1 − (1 − p(ω))^N],   N·p̄ − (N(N − 1)/2)·π₂ ≤ Pr[some item fails] ≤ N·p̄,

with p̄ = E p(ω) and π₂ = E p(ω)² = Pr[F_1 ∩ F_2]. So some fixed corpus of N items has
Pr_ω[some item fails] ≥ N·p̄ − (N²/2)·π₂.

*Proof.* Given ω, F_i is a function of item i alone, and the items are i.i.d. and independent of ω. The lower bound is
Bonferroni's second inequality, or (1 − p)^N ≤ 1 − Np + N(N − 1)p²/2. An average over corpora is attained by some
corpus. ∎

Conditioning on ω matters: conditioning on Δ′ alone is false for a random shared codebook, and for a rule that uses the
rotations other than through Δ′ (Status and sources).

*The latitude corpus.* Fix the query, a threshold t, and per block a norm and a block score, with the part of the score
read before the randomised levels taken equal for all items. Draw each item's block j independently and uniformly from
the latitude {y : ‖y‖ = given norm, Δ_j·y = given block score}. Then every item has score exactly t, so every item is a
match at margin zero and an upper bound that fails at any level excludes a match: F_i implies a wrong answer. And R_j maps
the latitude of Δ_j onto that of Δ′_j, so for a rule that uses the rotations only through Δ′, p depends on ω only
through (Δ′, codebooks). The corpus must be free to place blocks anywhere on the latitude with one common prefix read.
The referee's simulation, with a fixed query, a corpus on its latitude and one Haar matrix per trial, agreed with this
model in 16 one-block cells and in a two-block, two-level case (Pr[at least one failure] 0.6020 against 0.6014)
[model; `ref_sim_c.py`].

**Corollary 3.17.3** (R9 in quantile form). [proved, unrefereed] Suppose the answer is wrong with
probability at most ε on every corpus of N items. Take any i.i.d. corpus whose items are at the threshold, so that F_i
implies a wrong answer. Then for every x > 0,

    Pr_ω[p(ω) ≥ x/N] ≤ ε/(1 − e^(−x)).

For example p(ω) ≤ 0.7/N outside a set of seeds of probability 2ε, and p(ω) ≤ 3/N outside one of probability 1.06ε.

*Proof.* Given ω, Pr[some item fails] = 1 − (1 − p(ω))^N ≥ 1 − e^(−N·p(ω)), which is at least 1 − e^(−x) when
p(ω) ≥ x/N. Averaged over ω and over the corpus this probability is at most ε, so Pr_ω[p(ω) ≥ x/N]·(1 − e^(−x)) ≤ ε. ∎

It holds for every per-item rule, every code, and any number of blocks and levels. It is consistent with
the counter-example, where p(ω) = 1 on a set of seeds of probability ε. In words: a rule cannot keep a per-item failure
rate above about 1/N on more than a few ε of the seeds; it can only move its failures onto few seeds, where they buy
nothing. In mean form, under the same hypothesis p̄ ≤ ε/N + (N/2)·π₂, so the union is attained up to the factor 1 − γ/2
whenever π₂ ≤ γ·p̄/N with γ < 2 (the track's Corollary C1, [proved, unrefereed]); this bounds a mean over a random
latitude item, and R9's "for every scale vector that occurs" cannot be had, because an item's scales are random through φ.

When p(ω) is nearly constant in ω the union over N is attained. The rest of this section proves that for one block, one
level, the plain rule and a random shared codebook. Both lemmas below are for the *equator corpus*: one block, one
level, ‖y‖ = ‖Δ‖ = 1 and v = Δ·y = 0, so items are uniform on the unit sphere of Δ^⊥; and the plain one-sided rule with
exact φ, half-width ζ·tan φ with ζ = ζ_d(δ), so p̄ = δ up to Pr[φ ≥ π/2] ≤ 2^(−M). In the rotated frame, with z_i = R·y_i,
x_i item i's codeword and φ_i its angle, F_i = {−Δ′·x_i > ζ·sin φ_i} (and φ_i < π/2) (Ω_d, T_d, ζ_d as in §3.12).
C_d·sin^(d−1)φ is the density of the angle between a fixed point and a uniform one (Lemma 3.12.1).

**Lemma 3.17.4** (a random codebook: the pair term). [proved, unrefereed] Let the codebook be M independent
uniform points of S^d, shared by all items and independent of the rotation. For every θ ∈ (0, π/2), with
λ = M·Ω_d(θ),

    π₂ ≤ 2·e^(−λ) + λ²·δ² + M·δ·I*(θ),

where I*(θ) may be either of

    (c)  I₀(θ) = Ω_d(θ)·Ω_{d−1}(θ) ≤ Ω_d(θ)²·(1 + 2/d)/(sin θ·cos θ);
    (c′) I(θ) = ∫₀^θ C_d·sin^(d−1)φ·T_d( cos θ/√(1 − ζ²·sin²φ) ) dφ,

and (c′) is smaller than (c) by a factor of about ((1 − ζ²)/(1 − ζ²sin²θ))^((d−1)/2). So
N·π₂/δ ≤ 2N·e^(−λ)/δ + N·λ²·δ + N·M·I*(θ).

*Proof.* For a codeword c′ let G_i(c′) = {angle(c′, z_i) ≤ θ and −Δ′·c′ > ζ·sin angle(c′, z_i)}. Then
F_i ⊂ {φ_i > θ} ∪ ⋃_{c′} G_i(c′), and Pr[φ_i > θ] = (1 − Ω_d(θ))^M ≤ e^(−λ) (Proposition 3.13.3). The union over the two
items of {φ_i > θ} gives the first term.
(a) One codeword, one item. Given z_i and the angle φ ≤ θ of c′ from z_i, c′ = cos φ·z_i + sin φ·u′ with u′ uniform on the
unit sphere of z_i^⊥. Δ′ ⊥ z_i, so Δ′·c′ = sin φ·U with U a coordinate of a uniform unit vector in ℝ^d, and
Pr[G_i(c′) | φ] = T_d(ζ) = δ. So Pr[G_i(c′)] = Ω_d(θ)·δ.
(b) Two codewords c′ ≠ c″. Given Δ′, the pairs (z_1, c′) and (z_2, c″) are independent, so
Σ_{c′≠c″} Pr[G_1(c′) ∩ G_2(c″)] ≤ M²·Ω_d(θ)²·δ² = λ²δ².
(c) One codeword for both. Pr[G_1(c′) ∩ G_2(c′)] ≤ Pr[G_1(c′) and angle(c′, z_2) ≤ θ]. Given (c′, Δ′, z_1), z_2 is uniform
on the unit sphere of Δ′^⊥, and z_2·c′ = √(1 − τ²)·U with τ = −Δ′·c′, so
Pr[z_2·c′ ≥ cos θ | c′, Δ′, z_1] = T_d(cos θ/√(1 − τ²)) ≤ T_d(cos θ) = Ω_{d−1}(θ). With (a), the sum over c′ is at most
M·Ω_d(θ)·δ·Ω_{d−1}(θ).
(c′) The same line without discarding τ. On G_1(c′), τ > ζ·sin φ_1, and T_d(cos θ/√(1 − τ²)) decreases in τ, so
Pr[G_1(c′) and angle(c′, z_2) ≤ θ] ≤ E[1_{G_1(c′)}·T_d(cos θ/√(1 − ζ²sin²φ_1))] = δ·I(θ), using (a) for each φ_1 and the
density C_d·sin^(d−1)φ of the angle of c′ from z_1.
The comparison of caps in (c) is Lemma 3.12.1 in dimensions d − 1 and d, with C_{d−1}·d/(C_d·(d − 1)) ≤ 1 + 2/d:
C_{d−1}/C_d = [Γ(d/2)/Γ((d − 1)/2)]²·2/(d − 1) ≤ 1 by Wendel's inequality Γ(x + ½) ≤ √x·Γ(x) at x = (d − 1)/2, and
d/(d − 1) ≤ 1 + 2/d for d ≥ 2. ∎

Step (c′) is the sharper one. By simulation, the event's probability for one uniform codeword was 0.83 to 0.96 of δ·I(θ)
in four settings (d = 6, 12, 24; δ = 0.01, 0.002; 10 to 20 million draws) and never exceeded it
[model; `c2_revision.py`].

**Lemma 3.17.5** (any code, through the angle between two errors). [proved, unrefereed] For any fixed codebook
(or conditionally on a random one), d ≥ 3, and any two fixed linearly independent items y_1, y_2 orthogonal to Δ, let
e_i = x_i/cos φ_i − z_i be item i's error vector in the rotated frame and χ the cosine of the angle between the components
of e_1 and e_2 orthogonal to span(z_1, z_2), with χ = 1 if the two items decode to the same codeword. Then

    Pr[F_1 ∩ F_2 | z_1, z_2] ≤ T_{d−1}( ζ·√(2/(1 + χ)) ).

*Proof.* If O is a rotation fixing y_1 and y_2 then R·Oᵀ is Haar, gives the same (z_1, z_2), and sends Δ to R·OᵀΔ. So
given (z_1, z_2) the rotated query Δ′ is uniform on the unit sphere of span(z_1, z_2)^⊥, of dimension d − 1. Write
−Δ′·e_i = r_i·W_i with r_i = ‖(e_i)_⊥‖ ≤ ‖e_i‖ = tan φ_i and W_i the coordinate of −Δ′ along (e_i)_⊥. On F_1 ∩ F_2 both
W_i > ζ, so W_1 + W_2 > 2ζ, and W_1 + W_2 = √(2 + 2χ)·(a coordinate of a uniform unit vector of ℝ^(d−1)). ∎

It is Proposition 3.8.7's method with two items in place of two levels. The bound is below δ·10⁻¹¹ when χ ≤ χ₀, with χ₀ =
0.52 / 0.45 / 0.34 / 0.33 at d = 95 / 127 / 255 / 287 [computed, `c2_union.log` part 3; reproduced by the referee]. So
for any code π₂ ≤ δ·10⁻¹¹ + Pr[F_1 and χ > χ₀]: the question is how often two unrelated items' errors are aligned by
more than about a third (a half on the smallest block), given that one of them fails. Theorem 3.17.6 does not use this
lemma; it is the route to the built code (gap G3, §3.18).

**Theorem 3.17.6** (the union over N is attained). [proved, unrefereed] Take one block of d degrees of
freedom, one level, a random codebook of M = 2^B codewords shared by the items and independent of the shared Haar
rotation, the plain one-sided rule with exact φ at per-item level δ, and N items. Let λ = ln(200·N/δ) and
M·Ω_d(θ) = λ. If N·M·I*(θ) ≤ 0.01, with I* from step (c) or (c′) of Lemma 3.17.4, then there is a corpus of N items, all at
the threshold of one query, with

    Pr_ω[the answer is wrong] ≥ N·δ·(1 − 0.01 − N·λ²·δ/2).

So for this scheme a guarantee of ε on every corpus forces δ ≤ (ε/N)·(1 + 0.011) when N·δ·λ² ≤ 10⁻³: its per-item budget
is ε/N, and not ε/N′ for any N′ < 0.99·N.

*Proof.* Theorem 3.17.2 on the equator corpus gives a corpus with failure probability at least N·p̄ − (N²/2)·π₂, and
p̄ = δ up to 2^(−M). With this λ, 2N·e^(−λ)/δ = 0.01, so Lemma 3.17.4 gives N·π₂/δ ≤ 0.01 + N·λ²·δ + 0.01. The failure
probability is therefore at least N·δ − (N/2)·δ·(0.02 + N·λ²·δ). ∎

In Corollary 3.17.3's terms this is a case where p(ω) is rarely large: π₂ ≤ λ²·δ² + 0.02·δ/N, far below δ/N.

The scope is exactly this: the plain rule, one block, one level, a random shared codebook. The code-size condition is
sufficient only. At N = 10⁹ and δ = 2.5·10⁻¹⁹ (ε = 10⁻⁹, L = 4 entering only through δ), with λ = 68.9, the middle term
N·λ²·δ is 1.2·10⁻⁶ and the last term N·M·I*(θ) is below 0.01 from [computed, `c2_union.log` part 2 and
`c2_revision.log` part 1; reproduced by the referee's `ref_num2b.py`]:

| step used | d = 95 | d = 127 | d = 255 | d = 287 |
|---|---|---|---|---|
| (c), the theorist's | 50 bits | 50 | 51 | 51 |
| (c′), the referee's refinement | 30 bits | 33 | 40 | 41 |

The first row is the slack of step (c), not a boundary. At d = 95 and 29 bits, where M = 5.4·10⁸ is less than N, the
last term with (c′) is 0.026, so there the union is attained within 2% with fewer codewords than items, and the track's
first claims that the union needs M ≫ N·ln²(N/δ) and fails with fewer codewords than items are [refuted]. What survives
is the case of one codeword (the track's Claim E, [proved, unrefereed]): with M = 1 every item of the equator corpus
with cos φ_i > 0 fails as soon as τ = −Δ′·c′ ≥ ζ, because sin φ_i ≤ 1, so p(Δ′) = ½ on an event of probability
T_{d+1}(ζ) and π₂ ≥ ¼·T_{d+1}(ζ), of order δ rather than δ², and the union over N is not attained. Where between one
codeword and the table's sizes the union starts to be attained is open; the referee measured by simulation the excess
Pr[F_2 | F_1] − p̄ for a random shared code at n = 13 as 0.5/M, 0.25/M, 0.14/M at M = 8, 64, 512 for δ = 0.01 and
0.35/M, 0.10/M, 0.05/M for δ = 0.002, so the boundary depends on d and δ, not on M/N alone
[model; `ref_sim_c.py` part D].

What Theorem 3.17.6 does not cover, each [sketch: gap named]: the factor N·L over levels, which needs
Pr[F_{1,ℓ} ∩ F_{2,ℓ′}] for two items at two levels whose codes are nested refinements, while Lemma 3.17.4 is for one
codebook and Proposition 3.8.7 for one item; rules other than the plain one, because Lemma 3.17.4's terms are bounded
relative to δ while the conclusion needs them relative to the rule's own p̄
(for Proposition 3.15.1 on the equator, T_d(ζ√(1 + ξ²)), about 10⁻⁶·δ at d = 95 and one bit), and the equator is the wrong
corpus for that interval, whose worst latitude is v = ξ/√(1 + ξ²); several blocks, which need a several-block Lemma
3.17.4, where partial sharing of codewords gives χ < 1 and Lemma 3.17.5 applies; and the built scalar code in place of a
random one (G3). k-NN, where an item's decision depends on other items' intervals, is not covered at all.

So for the index: for one block coded with a random code and decided by the plain rule, δ cannot be taken larger than
ε/N by more than 1%. For every per-item rule, Corollary 3.17.3 forbids a per-item failure rate above about 1/N on more
than a few ε of the seeds. Neither says that the index's constant is forced as built, because its levels have up to four
blocks, use a scalar code and intersect intervals.

*Status and sources.* The confidence track, `theory/program/confidence/CLAIMS.md` part C2 (revised after the referee),
and its referee, `theory/program/confidence/referee/referee-lower-bounds.md` section 6.

- Theorem 3.17.2 is Theorem C of the track (C2.1), repaired after the referee: the first version conditioned on Δ′ alone,
  which is false for a random shared codebook (with Δ′ fixed and one random codeword shared by two items,
  Pr[F_1 ∩ F_2 | Δ′] was 83 times the product, `ref_sim_c.py` part B) and for a rule that uses the rotations other than
  through Δ′. The referee proposed conditioning on ω, which is the statement here.
- Corollary 3.17.3 is Corollary Q of the track. The statement is the referee's (section 6) and the proof the track's
  (CLAIMS.md C2.1); nobody has re-read the pair.
- Lemma 3.17.4 is Lemma C2 of the track (C2.2). The referee found no error in the first version, whose step (c) was
  stated without the conditioning on z_1 and whose inequality on C_d was checked only numerically for d ≥ 4. The proof
  by Wendel's inequality and step (c′) are the referee's (section 6), and (c′) is itself unrefereed.
- Lemma 3.17.5 is Lemma C4 of the track (C2.2); the referee found no error (section 6) and supplied the hypotheses d ≥ 3,
  linear independence and conditioning on a random codebook, which the revision added.
- Theorem 3.17.6 is Theorem D of the track (C2.3). The referee found no error in the version it read (section 6, "for what
  it states"); the revision narrowed the title and statement to this scope and added step (c′), and nobody has re-read
  it.
- Claim 3.17.1 is R9 of the third pass (`research/design-studies/bounds3/REPORT.txt`), tagged there sketch: gap named and
  not checked by the third pass's referee; refuted when the confidence track's referee gave a per-item rule whose items
  fail together, with mean per-item failure probability ε rather than ε/N. *Sketch:* take N items at the threshold, half just above and half just below. An item at margin zero is
  wrongly decided at level ℓ with probability T(a_ℓ; h_ℓ) on its harmful side, the levels' events are disjoint up to
  e^−15 (Proposition 3.8.7), and if the items' events are nearly independent the probability of some error is the
  sum. *Gap:* N items whose failure events overlap negligibly under the index's shared rotations; within a group the
  sketch relies on the measured pair dependence (0.00 / 0.02 / 0.09 at residual cosine 0 / 0.3 / 0.6) rather than a
  construction. If R9 held, a union only over the levels an item reaches could not lower the default constant, because
  an item at the threshold reaches every level.

### 3.18 Gaps

Part II leaves three gaps. G1 and G2 concern the bound in 𝓛 of §3.12 to §3.16: whether it holds outside 𝓛, and
its first-order constant when δ stays fixed. G3 concerns the union over N of §3.17 for the index's own code.

- **G1 (the full model)** [sketch: gap named]. Outside 𝓛 the half-width may depend on the direction of Δ and the
  estimate need not be linear in Δ; R8 is such a scheme, and no lower bound of any kind, not even ζ·2^(−ν), is proved
  there. What is proved: for fixed (ω, **c**) with cell K = enc(·, ω)⁻¹(**c**), 2h is at least the width, in direction
  Δ, of the part of K on which the scheme does not fail. What is missing is a "trimmed Urysohn inequality": among sets
  of given measure, the cap minimises the mean over directions of the width that holds all but a δ-fraction of the mass.
  The confidence track's referee remarks (`referee-lower-bounds.md` section 7) that, for a scheme that starts with a
  Haar rotation, "for every y" is, in the rotated frame, an average over R·y uniform, so the validity requirement is
  exactly the family of Bayes problems "Δ′ uniform, R·y uniform on the latitude v of Δ′", one for each v. The track
  conjectures that the least mean half-width in the full model is that of R8, ζ·tan θ_ν·√(1 + ξ² − v²)/(1 + ξ²) at
  latitude v, which equals w* at v = 0 [conjecture]. Known meanwhile: R8 has a half-width below 𝓛's bound by the factor
  √(1 − Ê²/(1 + ξ²)), through its dependence on the estimate.
- **G2 (δ fixed as d → ∞)** [sketch: gap named]. Corollary 3.14.6 needs ln(1/δ) ≫ ln d. For δ fixed, Theorem 3.14.5 with
  m = 9 and T_d(ζ₀) = 270·δ (which needs δ < 1/540) gives a bound a constant factor below w*, and the first-order constant
  is not proved. At v = 0, E_ω T_d(h₁/e_⊥) ≤ δ and T_d is convex on [0, ∞) for d ≥ 3, so E_ω[h₁/e_⊥] ≥ ζ_d(δ) for every y
  by Jensen; what resists is a lower bound e_⊥ ≥ tan φ·(1 − o(1)) outside an event small enough not to move the quantile.
  The index is not in this regime.
- **G3 (the built code)** [sketch: gap named]. Theorem 3.17.6 is for a random shared codebook. For the index's scalar code
  there is no bound on Pr[χ > χ₀ | F_1] at the level 10⁻¹¹ needed by Lemma 3.17.5. The measured correlation of two items'
  normalised errors under a one-bit sign code (0.00 at residual cosine 0, 0.02 at 0.3) and the referee's run in which the
  sign code at n = 13 behaved like a 512-word random code (Pr[F_2 | F_1] = 0.0096 against p̄ = 0.0099) describe the bulk
  and say nothing about a tail of 10⁻¹¹.

*Status and sources.* The confidence track and its referee, as in §3.12.

- G1 includes the referee's remark of section 7.

## After the two parts

### 3.19 A per-match guarantee, the tolerance, and what they buy

Section 3.7 states a per-item guarantee in one line. This section states it as a recall guarantee for every query, gives
its constants, says why no width computed from statistics over rows or queries can enter chapter 0's guarantee at the
deterministic levels, and estimates what the per-match constant and the tolerance d buy, alone and together. In this section d is always the tolerance; a block's
degrees of freedom are written d_j. Chapter 6 §6.26 compares the result with the approximate threshold query. The
per-neighbour form of the guarantee for k-NN is published (PQR-Search, §3.20).

**Proposition 3.19.1** (the per-match guarantee). [proved, unrefereed] Fix the corpus, the visible set, q and t
independently of ω. At each randomised level ℓ let the exclusion test use a constant of at least that level's confidence
constant for a one-sided per-event budget δ_ℓ, with Σ_ℓ δ_ℓ ≤ ε_item, and let the certify-in side use any constant. Then every match
x ∈ S(t) is excluded with probability at most ε_item over ω, so E_ω[|S(t) \ R|] ≤ ε_item·|S(t)|, and when S(t) is not
empty the query's expected recall E_ω[|R ∩ S(t)|/|S(t)|] is at least 1 − ε_item. The constant depends on the block
sizes, L and ε_item, and not on N, on |S(t)| or on any other item. By Markov's inequality, the probability of losing at
least a given number of matches is at most ε_item·|S(t)| divided by that number.

*Proof.* A match is lost only through an upper bound that falls below t ≤ s(x) at some randomised level, since the
deterministic levels' bounds hold for every ω; this is the one-sided event of Theorem 3.7.1, of probability at most δ_ℓ
at level ℓ by Lemma 3.2.1 and the definition of the level's constant. The union over the item's levels gives ε_item.
Summing over the matches gives the expectation, and dividing by |S(t)| the recall. Markov's inequality gives the last
statement. ∎

Four consequences follow, each from the statement [proved, unrefereed].

- *Precision is a separate budget.* Theorem 3.7.1's union splits by side, so the certify-in side may keep the
  whole-answer constant: then nothing below t − d is returned except with probability ε_in, whatever ε_item is.
- *Masking commutes.* Each decision depends on one item's data and on constants that depend on no other item, so a
  result masked per viewer equals the result computed over the visible set for every ω, as with the all-items constant
  (§3.7, "Filters").
- *Adaptive clients are not covered.* At d = 0 the correct answer S(t) is still unique, but Pr_ω[R ≠ S(t)] may be as
  large as ε_item·|S(t)|, so Theorem 3.5.1 gives only n_q·ε_item·|S(t)| for a client that adapts, and nothing about its
  expected recall. With d > 0 the answer is in addition not unique (§3.5). A lost match is lost on every run of that
  query until the item is re-encoded, as in §3.6.
- *Only the expectation is promised.* Near-duplicates fail together (correlation 0.92 at residual cosine 0.999,
  `pairdep.py`, §3.6), so the misses of one query can come in clumps; Markov's tail above is the most the statement
  gives.

**The constants** [computed]. Each is the one-sided tail of one coordinate of a uniform unit vector in ℝ^(d_j) at
δ_ℓ = ε_item/4 for L = 4 levels, by the Beta law of Editor's query 2:

| ε_item | 10⁻⁹ | 10⁻⁶ | 10⁻⁴ | 10⁻³ | 10⁻² |
|---|---|---|---|---|---|
| d_j = 95 | 5.67 | 4.74 | 3.91 | 3.40 | 2.77 |
| d_j = 287 | 6.03 | 4.93 | 4.01 | 3.45 | 2.80 |
| d_j = 767 | 6.15 | 4.99 | 4.04 | 3.47 | 2.80 |
| normal tail | 6.22 | 5.03 | 4.06 | 3.48 | 2.81 |

The rows at d_j = 95 and 287 are single blocks, the first and the largest of the layout of §3.1. A level that codes all
four blocks should be expected near the d_j = 767 row, because §3.8 finds the four-block worst case within 0.0006 of
the tail of one coordinate of a sphere in Σ_j(d_j + 2) − 2 dimensions (8.7659 against 8.7653 in 767 dimensions); taking
the d_j = 287 row for it would make the constant too small. The 10⁻⁹ entry of that row is §3.7's single-item constant
6.15. The whole-answer exclusion constant they replace is 8.69 at n = 768 with four levels (8.72 with five, Theorem
3.7.1's T1 row). PQR-Search's expected-recall mode, at a per-neighbour budget of 0.1 over two test stages, needs 1.65
error spreads (§3.20), the normal tail at 0.05.

**Why no data-statistical width can enter the whole-answer guarantee at the deterministic levels** [proved,
unrefereed]. Let a level's bytes be a fixed function of the item (a deterministic level, the encoder a fixed map, as
Theorem 2.6.1 requires), and let a rule decide item x at that level from x's bytes, the query and shared summaries that do not change
when x is replaced, and not from ω; a width ψ·σ̂ set from statistics over other rows or over queries is such a rule. If
it excludes x while some x′ in x's pre-image 𝓕_ℓ(x) has q·x′ ≥ t, then on the corpus with x′ in place of x the answer
is wrong for every ω. *Proof.* Theorem 2.6.1's replacement leaves x's bytes, the summaries and so the decision
unchanged, and the decision does not depend on ω. ∎ At a randomised level the bytes depend on ω, so the argument holds
one seed at a time, and a width narrower than the certified one can enter chapter 0's guarantee there, through ω, which
is what Proposition 3.19.1 and the randomised levels do; Theorem 3.5.3 rules out randomness drawn at query time.
Proposition 6.3.4 is the same exclusion for a cluster stop, in the language of a data model.

**The tolerance's window.** Section 3.7 gives the window: an item is undecided at level ℓ when its estimate lies in
[t − c_ex·sd_ℓ, t − d + c_in·sd_ℓ), of width (c_in + c_ex)·sd_ℓ − d. Once d ≥ c_in·sd_ℓ every estimate in the window
lies below t, so the exact reads it leaves are of rows whose estimate is below t [proved, unrefereed]. The bytes resist
d because d is worth d/(2·sd_ℓ) units of constant at level ℓ (§3.7): everything at the last level, little at the
shallow ones, where the bytes are spent on rows far below t (Measured, below).

**The two together** [model]. ε_item raises the window's lower end and d lowers its upper end, so at each level the
window narrows by (c_ex − c_ex′)·sd_ℓ + d, and the two effects add while that sum stays below the window's width. With c_ex′ = 3.47 (ε_item = 10⁻³, d_j = 767) against 8.72, and the certify-in side kept at 8.72, the
window loses 30% at every randomised level where the density is flat across it, and exact reads, linear in c_in + c_ex
(§3.7), fall by 30%; the measured single-item row of §3.7 (6.15 on both sides, 0.112 against 0.157 reads per match at
1%) is that law's 0.71 [measured]. For the local stream, whose constant is a Chernoff bound and not 8.72, the 30% is
taken as it is. Applied to the local stream's counts after each randomised level (`research/threshold-sets/REPORT.md`,
undecided per match after 48 to 384 code bytes, which decide the reads at 96 to 576 B), with the entrants of the first
randomised level unchanged, the share of total bytes saved is:

| Answer share | 0.01% | 0.1% | 1% | 10% | 30% |
|---|---|---|---|---|---|
| d = 0.005 alone [measured] | 0.2% | 1.9% | 5.7% | 11.1% | 11.2% |
| ε_item = 10⁻³ alone [model] | 1.3% | 3.5% | 8.2% | 14.1% | 16.3% |
| both [model] | 1.5% | 5.4% | 13.9% | 25.2% | 27.4% |

The row for ε_item alone leaves out the 30% fall in exact reads, worth 0.06 to 1.4 points; leaving it out is
conservative and avoids counting twice in the last row, where d = 0.005 has already removed the exact reads. The last
row is the sum of the two above it. The flat-density assumption probably understates the effect at small answers,
where the rows below t are denser than those above: on the flat code, T3's smaller exclusion constant (7.95 against
T1's 8.69 for an answer of 10⁵ at N = 10⁹) left 20% fewer undecided after the 1-bit level at 0.01%
(`research/design-studies/surge/bounds2.txt`) [measured]. ε_item does not reach the bytes spent before the first
randomised level, and d reaches them only slightly; they are 91, 80, 59, 36 and 29% of the local stream's code bytes at
the five shares [measured: arithmetic by the PI on the table]. The per-match constant reaches them only by moving the
hand-over to randomised levels, which moves as c²: at c = 4 chapter 5 §5.2 puts it at 8 B or less with built curves,
against 32 to 40 B at c = 8 [model]. The decode of the randomised scalars, about half of the bounds' time at item 50%
(chapter 5, §5.4), would grow with it. A count of c_ex and d together on the local stream, and of where the randomised
levels should start for a range of ε_item, are owed (`program/STATE.md`).

*Status and sources.* Added on 21 November 2026 by the PI, from a discussion with the owner after the first pass, on the
branch `research/theory-program` (as §3.6b and Proposition 3.51), and placed here on 25 November 2026. The owner's
decision on the threshold query's parameters that follows from it is in `program/STATE.md`. An auditor checked every
addition against its sources and its corrections are applied; no referee has read the section.

- Proposition 3.19.1 is the second pass's per-item statement (§3.7, "Expected errors";
  `research/design-studies/surge/bounds2.txt`), written out as a recall guarantee by the PI. The four consequences are
  the PI's, from Theorem 3.7.1, §3.7 "Filters", §3.5 and §3.6.
- The constants were computed by the PI; the auditor recomputed the d_j = 767 row (`scipy.stats.beta`).
- The exclusion at the deterministic levels is a direct consequence of Theorem 2.6.1, written by the PI and restricted
  after the auditor's report.
- The window's algebra and the model of the two together are the PI's, on §3.7's window and on
  `research/threshold-sets/REPORT.md`.

*As built.* Approximate k-NN reads its randomised levels at a factor min(1, ψ·(median over groups of 1/c)) on the whole
upper half-width, deterministic terms included (`dial_of` and `inv_c_of` in `crates/liminal/src/v2/adaptive.rs`; the PI
read it on branch research/sampled-width at `5dd425a9b`), which is approximately Proposition 3.19.1's width at constant
ψ. Its statistical widths at the deterministic levels and its cluster stop are the parts that the exclusion above rules
out of chapter 0's guarantee.

*Measured* [measured]. A tolerance d removes almost all exact reads past the last level but saves at most about a sixth
of the bytes, because most bytes are spent at the shallow levels, on rows far below t. 150k BioCLIP-2 rows, 100 held-out item queries
(`research/threshold-sets/REPORT.md` and `research/threshold-sets/logs/flat.log`); the flat code uses 8.72 on both
sides, the local stream an exact Chernoff bound over its four blocks at the same budget. Exact reads per true match
after the last level, at d = 0 / 0.002 / 0.005 / 0.01:

| Answer share | 0.01% | 0.1% | 1% | 10% | 30% |
|---|---|---|---|---|---|
| flat code | 0.432 / 0.115 / 0.009 / 0 | 0.266 / 0.075 / 0.010 / 0 | 0.176 / 0.061 / 0.011 / 0 | 0.098 / 0.043 / 0.010 / 0 | 0.061 / 0.034 / 0.008 / 0 |
| local-basis stream | 0.125 / 0 / 0 / 0 | 0.064 / 0 / 0 / 0 | 0.033 / 0 / 0 / 0 | 0.016 / 0 / 0 / 0 | 0.011 / 0 / 0 / 0 |
| local stream, code bytes per item at d = 0 / 0.01 | 10.2 / 10.2 | 15.3 / 15.0 | 29.7 / 27.7 | 70.6 / 61.5 | 109.4 / 96.3 |

On the flat code every exact read left at d = 0.005 is a non-match (`flat.log`, the match column 0.000 at every share),
as the window's algebra says. The flat code's run differs from §3.7's table (6 levels against 4, 100 held-out queries
against 40 corpus items), so its figures differ from §3.7's by up to a quarter at d = 0 and 0.002, and the small counts
at d = 0.005 by up to 2.3 times. Counting the exact reads' bytes, d = 0.01 saves 0.2, 2.6, 8.3, 15.9 and 16.0% of the
local stream's bytes at the five shares [measured: arithmetic by the PI on the table], and on the 1M index of chapter
4 §4.1 the dataset read falls by 8 to 15% at d = 0.01 and 11 to 33% at d = 0.05 [measured]. As
`research/threshold-sets/REPORT.md` puts it, "per-match exact reads concentrate at t, the code bytes in the bulk".

### 3.20 Prior work

The union over the k true neighbours and the exact law of the error coordinate are published, and the chapter builds on
them by name (`research/design-studies/surge2/literature.txt`).

- ADSampling (Gao and Long, SIGMOD 2023, arXiv:2303.09855), Section 4, Corollary 4.2: for methods that generate
  candidates in one batch, correct distance comparisons for the K nearest objects rather than all N suffice, with
  log(DK/δ′) in place of log(DN/δ′) in its cost bound; objects that pass get exact distances; the constant c₀ is
  unspecified and ε₀ = 2.1 is set empirically. [cited, unchecked] (read through a summariser).
- Loh and Lee, "Per-Query Recall Guarantees for Approximate Nearest Neighbor Search in Dynamic Vector Databases"
  (PQR-Search, arXiv:2611.07579, 5 November 2026, v2), a concurrent preprint. Its Theorem 2 bounds Pr[result not exact] by
  a sum over unvisited true neighbours and stages, at most k·β with β = δ/k, and says a sum over all n vectors would need
  δ/n, as range queries do. Its Eq. 5 is the exact Beta law, G_D(−s) = ½·Pr[Beta(½, (D − 2)/2) > s²/(D − 1)], with
  quantiles in place of a constant, and its Lemma 1 the error identity. It also has a slack factor below 1 that is the
  decision form of the self-normalised width, a threshold that shrinks during the search (Theorem 5, the argument of
  t̂ ≤ s_k), a bitmap-filter corollary (Corollary 2) and an exact mode. It credits the k-neighbour union to ADSampling.
  [cited] (read from a crude text extraction of the PDF; tables not read). *21 November 2026*, from the extended version
  (an ICDE 2027 submission), whose §1, §2.2, §3.2 around Theorem 4, §6.6 and Appendix C.3 the PI read in text extracted
  from the PDF (`program/library/range-search.md`). Every guarantee is per fixed query, over its random transformation,
  with the seed kept from whoever issues queries. Besides the exact mode it has a (τ, δ)-recall mode, Pr[Recall(q) < τ]
  ≤ δ, from a per-neighbour budget δ(m + 1)/k and Markov's inequality (Theorem 3), and an expected-recall mode,
  E[Recall(q)] ≥ τ for every query, from a per-neighbour budget 1 − τ (Theorem 4), which at τ = 0.9 and two test stages
  needs 1.65 error spreads against 3.08 to 3.26. Its Corollary 3 states the per-neighbour form: every true neighbour is
  missed with probability at most the budget. For range queries it states only the whole-answer form: "The same
  reasoning applies to range queries", with its budget δ/n (δ/N in our symbols; its n is the number of vectors and its δ
  a whole-query probability) making the probability of missing even one vector within the radius at most its δ (§3.2).
  Its §6.6 runs that form on the Big-ANN'21 SSNPP range ground truth at 1M and 10M with a miss budget of 0.01: no copy
  missed in 50,000 trials, 20 times FAISS's flat range search at 10M on one thread, where HNSW missed copies for 16.7%
  of the 10M queries that have copies, and IVF tuned to an average recall of 0.99 missed copies for 5.7% of the queries
  (the paper does not name the base) [cited]. Proposition 3.19.1 is its per-neighbour form carried to threshold sets,
  and the exclude side of Theorem 3.7.1 is its range remark; neither is new. Its remark has no certify-in side and no
  split of the budget by side.
- RaBitQ (arXiv:2405.12497), Appendix B.3, states the exact density of the error coordinate, proportional to
  (1 − x²)^((D−3)/2), and its independence of the code, but its Theorem 3.2 uses 2·exp(−c₀ε₀²) with c₀ unspecified, and it
  sets ε₀ = 1.9 empirically. [cited, unchecked] (summariser).

The literature check did not find the centre correction with a stored per-item scalar (Theorem 3.6.2 (i)), or the
closed-form two-sided interval end and its use as a deterministic interval (Theorem 3.6.2 (ii)–(iii)). For the
self-normalised width it found the decision form only, in PQR-Search's slack factor. That search covered the RaBitQ
line, ADSampling, DDC, MRQ, SAQ and PQR-Search, in about eight minutes of reading, and is not a proof of novelty. The
threshold results came a day later: the second pass reports that the one-sided count of Theorem 3.7.1, the count-based
unions of Theorems 3.7.2–3.7.4 and the inequality of Proposition 3.7.5 are not in the literature notes, which never searched
for them (`research/design-studies/surge/bounds2.txt`, "Related work"). A search for range-query prior art on 21 November
2026 (`program/library/range-search.md`) found the whole-answer and per-neighbour forms in PQR-Search, as above, and no
count-based union, attainment of the union over N (Theorem 3.17.6) or tolerance on the precision side only; it was a
search of hours, not a proof of novelty.

### Open

- **Tail without the factor 2** [conjecture]. Pr[|u₁| ≥ s] ≤ (1 − s²)^(m/2) for s ≤ 1/√2; it holds on a grid for
  2 ≤ m ≤ 5,000, with equality at m = 2, s = 1/√2 (`research/proofcheck/constants.py`). It is Conjecture 2.9.5 of chapter 2.
- **√k_W is unavoidable for a class unknown at build** [conjecture]. Known only for a uniformly random W. It is
  Conjecture 2.9.4 of chapter 2.
- **Concavity of F** (Theorem 3.8.5) [conjecture; measured]. A proof would make every tangent plane a valid set of
  per-block constants without a certificate.
- **R9** (Claim 3.17.1) [sketch: gap named]. A construction of N items whose failure events overlap negligibly under shared rotations:
  settled as far as the sources go by §3.17 (21 November 2026). What remains open is in the next two items.
- **The limits of Theorem 3.17.6** [sketch: gap named]: the factor N·L over levels, rules other than the plain one,
  several blocks, the built code (G3), small codes between one codeword and 30 to 41 bits, and k-NN. Each is stated at
  the end of §3.17.
- **G1, G2** [sketch: gap named; conjecture]: a lower bound outside 𝓛, and the first-order constant for δ fixed as d →
  ∞. Both are stated in §3.18.
- **A lower bound for the index's certificate as built.** Several blocks, intersections across levels and with the
  deterministic bound, and the radial slack are all outside 𝓛; the factor L over levels is a sketch.
- **An f32 build** (§3.3) [sketch: gap named]. Encoding against a rounded matrix costs a factor E[2^Q] on δ (about
  e^0.35 at depth 8 and n_j = 768 by the referee's estimate), plus a radial slack, a larger margin on tan φ and a count of
  near-ties between the six scales, which was not worked out. The present rule (encode against f64) avoids it.
- **The conditions of Lemma 3.10.2 (b)**, with breaking inputs (Claim 3.10.13). The stored tan φ_j can be below the
  true one when cos φ_j < 10⁻⁹ (the encoder's clamp) or when tan φ_j is below τ₀, about 10⁻³ (cancellation in
  1 − cos²φ in f64); there the shortfall can be total, and failures were built up to 0.24·τ₀. Underflow of ‖y_j‖² and a
  stale code in `rand_choose` are two more ways. The build asserts neither condition. Under the model they fail with
  probability at most 1.05·10⁻⁷⁴ and 10⁻⁸⁶ per (row, block, rise) (Proposition 3.10.12) [computed]. Repairs without a
  probability: assert at build that every tan-table value is at least τ₀(n_j) (Lemma 3.10.2′; it also catches a
  group whose fit did not run), and treat a block as uncoded when the cosine is below the clamp. The table assertion
  is listed in design/roadmap.md as a cheaper, partial alternative to the encoder repair of the next item; it closes
  the cancellation case only.
- **The encoder repair, not applied** (`program/soundness-rand/open/CODE-REPAIR.md`, a to-do in design/roadmap.md). It
  computes tan φ_j as ‖κ_jō_j − y_j‖/‖y_j‖ with one fused operation per position and stores tan φ_j = +∞ for a
  degenerate rise; with it the stored tan would be at least the true one for every input, a degenerate rise would decide
  nothing, and, provided every stored tan is at least 2⁻⁴⁰ (an escape always is; a table value only if the build asserts
  it or the diff uses .max(2⁻⁴⁰)) and η_κ,j ≤ ½, a decision at an overflow would need |c0| + Σ_j κ̂_j·e_slot,j > 3·10³⁸
  (open `CLAIMS.md` O4, O5 and O7 (c′), the last the referee's and [proved, unrefereed]). These are statements about a
  proposal and enter §3.10 only once the repair is in the code.
- **The f32 deterministic levels in front of a randomised level** (Lemma 3.10.4′) [sketch: gap named]. Part (b) closes
  the count for combined tables without any property of the tables' signs, given (a)'s count. Part (a), the own-table
  count, is stated and not derived (the grid's half step and the cast and sum of the allowances are not counted against
  it). What remains is a derivation of (a), and a reader for it, for (b) and for Proposition 1.6.8 (ii) of chapter 1, on
  which (b) and Lemma 3.10.5′ rest.
- **The rotation in floating point** (Proposition 3.10.16). Its defect is covered a priori for blocks of at most 438
  positions (636 with combined tables). Larger blocks need a build-time assertion of a measured defect, for which an f64
  product suffices up to 1,024 positions and an extended-precision one is needed at 4,096 [sketch: gap named; open
  `CLAIMS.md` O8, "A build-time assertion for large blocks"]. No term of the width is named for the defect (Editor's
  query 22), and the effect of the rounding on the law, the factor E[2^Q] of §3.2, stays open.
- **Overflow** (Proposition 3.10.14). At HEAD a decision at an overflow needs two clamp events in one row, or inputs of
  size 10³⁰ and more. A query-side guard that decides nothing on an infinite estimate would remove every condition; it
  is an optional to-do in design/roadmap.md.
- **A referee for §3.10's unrefereed results.** Propositions 3.10.10′ and 3.10.11, Lemmas 3.10.2′, 3.10.4′ (b) and
  3.10.5′, and Remark 3.10.14′; and the open items' text as repaired after its report has not been re-read by that
  referee.
- **A drawn seed.** As built the seed is a public constant (§3.11), so no probability over ω exists outside the model.
  Whether to draw it from the system's entropy at build is a design question, not a mathematical one.
- **Proposition 3.19.1 for a referee**, and its constants for the four-block layout (§3.19).
- **The per-match constant on the built stream** (§3.19). A count of c_ex and d together on the local stream, in place
  of the window model, and where the randomised levels should start for a range of ε_item.
- **T5's rule** [conjecture]. A lower-tail bound for the undecided count D_ℓ under one shared rotation that beats Markov.
- **T4's gaps**. A seed-free bracket on tan φ at 6 bits, and the proof for Theorem 3.6.2's width.
- **A tighter certify-in constant**. The referee's route (`research/design-studies/surge/referee.txt` section 4): with V_a the fixed set
  of items within a sd of t, on the event that every item of V_a has error below (c_N − a) sd, all of V_a is undecided at
  c_N, so c(observed) ≥ c(|V_a|). Not proved for ties at the boundary of V_a, several levels, the self-normalised width or
  blocks above 1,024 dimensions, and not tested.
- **A global grid fitted on rotated items** (Lemma 3.2.1's conditions). Unproved; per-item scales avoid it.
- **Interval-verified certificates**. The certified constants are floating-point computations with margins; R4 is the
  fallback that needs none.
- **The Brownian count** of Proposition 3.8.7 [sketch].
- **The time gain** of the one-sided budget and the index's own N at 1M needs a quiet machine.

### Editor's queries

1. `research/proofcheck/REFEREE.md`'s verdict table does not name Lemma 8 (Lemma 3.2.1), Proposition 11 (Proposition 3.4.2)
   or Proposition 12 (Proposition 3.5.4). Their [proved, refereed] tags rest on the header of `CONSOLIDATED_PROOFS.md`
   ("results that survived an independent referee check"), on `research/design-studies/surge/referee.txt` section 2 for
   Lemma 8, and on REFEREE.md's "Other checks" paragraph for Proposition 12's remark. Nothing records a referee reading
   Proposition 11's proof.
2. The closed form Pr[U ≥ s] = ½·I_{1−s²}((d − 1)/2, ½) is used without proof in every source. It is the standard Beta
   law of u₁², and the referee checked it numerically; whether it counts as proved here is the PI's call.
3. Proposition 10's (Proposition 3.4.1's) remark says solving the exact tail "shrinks c by 0.74 / 0.64 / 0.54". The
   referee's reproduction (0.741 / 0.638 / 0.537) and the size of the numbers show these are factors, and section 3.4
   says "multiplies c by".
4. Theorem 3.7.1 (T1) is tagged [proved, refereed] although `bounds2.txt` says every proof in it is unchecked. The tag
   rests on two referee reports that checked the same argument as applied: `research/design-studies/bounds3/referee/REFEREE.txt` item 8
   (thresholds, harmful side only, sound as coded) and `research/design-studies/surge/referee.txt` section 4 ("each item has one harmful
   side"). If the PI wants T1's own text refereed, downgrade to [proved, unrefereed].
5. Theorem 3.7.4 (T4), step (ii), writes the threshold a near item's error must pass as c_min − β(c_far − c). The direct
   computation gives c − β(c_far − c), which is at least c_min − β(c_far − c) because c ≥ c_min, and both are at least
   c_acc. The statement stands either way; the step is transcribed as written.
6. `bounds2.txt` section 3 argues that block rotations give up part of the exact-tail gain, and its constants table says
   block layouts lie between one rotation and the sub-Gaussian column. `bounds3/REPORT.txt` item 2 refutes this for the
   BioCLIP-2 layout (8.7659 against 8.7653). The chapter follows the third pass.
7. The level-0 report tags its backstop "[proved]" for the self-normalised width; the referee refuted it for that width
   with a counter-example and kept it for the plain width. The chapter follows the referee.
8. `research/native-prototype/REPORT_BOUNDS.md` says the one-sided union "would double k-NN's failure bound". That is true of the `knn2d` loop
   (Theorem 3.8.6 (ii)), but Theorem 3.6.1's class uses only upper bounds and is one-sided as it stands. The two statements
   concern different selection rules.
9. The native certifier finds 8.775 two-sided where the report certifies 8.774; `REPORT_CONST.md` attributes the 0.001 to
   its starting point. Both are above the referee's exact 8.7659.
10. `research/guarantees-per-bit/REPORT.md` says Theorem 5 "also covers items the client inserts adaptively". The consolidated statement
    covers only queries, and REFEREE.md requires the corpus to be independent of ω. For a client that sees only answers
    with d = 0, the ideal-sequence argument looks as if it would extend to inserts, but no source proves it, so the
    chapter leaves inserts out of Theorem 3.5.1.
11. design/system.md section 3 lists blocks 0–2 as coded at 96 and 160 B and all four at 256 B at 1M. `REPORT_CONST.md` heads
    its three-block column "96 / 160 / 256 B, blocks 0–2 (1M only)", which includes 256 B. The 50k dump codes all four
    blocks from 96 B, which agrees with "1M only". Which levels code three blocks at 1M (and whether it varies by group)
    is for the PI to settle from the build log; section 3.10 follows design/system.md, and an earlier draft's 50k column for the
    three-block row, which no source gives, has been removed.
12. `bounds2.txt` section 2 tags the one-sided upper end of Theorem B (Theorem 3.6.2) [proved] with no cap: "the event
    implies t ≤ the larger root". The surge referee (`referee.txt` section 3, dated the day before) found that with the
    upper event alone the end is too low when Ê > b in 1,931 of 20,000 cases, by up to 0.40·b, and right in all cases
    only with the cap at b. The second pass's argument looks wrong for Ê > b, where v − Ê − ξ√(b² − v²) is negative at
    v = b, so the event does not confine v below the root. The chapter keeps bounds2's tag and states the cap as a
    condition. *21 November 2026:* the confidence track's referee found the same independently by simulation: R8's upper
    end used one-sidedly without the cap fails at up to 2δ for aligned queries, and at most δ with it
    (§3.15, after Proposition 3.15.3). This supports the cap as a condition; it does not re-tag bounds2's statement, which
    stays open for the PI.
13. Theorem 3.6.3's remark says R8's event differs from the plain interval's, so taking the smaller of the two costs a
    second event. Proposition 3.15.3 shows that for one block one event serves the plain end, Proposition 3.15.1's end and
    the capped R8 end. The confidence track and its referee read the remark as about several blocks, where the shares
    are unknown, and the two statements are then consistent; the remark does not say so, and it is left as written.
14. Tags in §3.12 to §3.16. The confidence track tags every result [proved, unrefereed] in its revised form, because no one has
    re-read the revision. This chapter tags [proved, refereed] the results whose statement and proof the referee read
    and found no error in and the revision left unchanged, checked by comparing `CLAIMS.md` with
    `CLAIMS_before_referee.md`: Lemma 3.12.1, Propositions 3.13.1 to 3.13.3, Theorem 3.13.4, Lemmas 3.14.1 to 3.14.3, Theorem 3.14.5
    and Corollary 3.14.7. Theorem 3.14.5's proof uses Lemma 3.14.4, whose convention φ := π is the referee's repair and is
    tagged unrefereed; the referee states the theorem is unaffected. If the PI reads the track's blanket tag as binding,
    downgrade these to [proved, unrefereed]. *Audit, 21 November 2026:* a claim-by-claim comparison of the two files in
    `program/confidence/` confirmed these tags; Lemma 3.14.4, Corollary 3.14.6, Propositions 3.15.1 to 3.15.3, Lemma 3.15.4 and
    Corollary 3.16.1 stay unrefereed.
15. The same choice in §3.3 and §3.11: Proposition 3.3.1 (E1) and Theorem 3.11.1, Propositions 3.11.2 and 3.11.3
    (A1, A2, C1 of the rotations track) are tagged [proved, refereed] on the rotations referee's "no error found"; the
    track itself marks every proof unrefereed and was not revised after the referee. The referee's unstated hypotheses
    for Theorem 3.11.1 (almost every z; the scalar law only) are recorded beside it, not added to the statement. *Audit,
    21 November 2026:* `program/rotations/CLAIMS.md` is the text the referee read, and E1, A1, A2 and C1 match it after
    renaming; the referee's own remarks and repairs 1 to 10 are tagged unrefereed.
16. §3.2's bullet "Haar is a model of a pseudo-random rotation from a 64-bit seed, so probabilities near 2^−64 mean
    nothing", with the per-event budget of about 2^−62, reads the per-event δ as a promise about seeds. The rotations
    referee (§3.11, "The 64-bit seed") argues that the guarantee is against ε, which is 1.8·10¹⁰ atoms at every N, and
    that the per-event δ is a step in a union bound under the model; and the seed as built is a public constant, so S = 1.
    The bullet is refereed text and is left as written; §3.11 now states the correction.
17. The rotations track's E2 table gives int16 shares at depths 1 / 2 / 4 / 8; the referee reproduced depths 1, 4 and 8
    only, at n_j = 256 and 768, with a ρ_R that moves ±20% between draws (7.4·10⁻⁵ against the track's 8.9·10⁻⁵ at 256).
    §3.3 gives both rows. For use through the kernel's slot the referee's figures (repair 2) supersede the track's.
18. Lemma 3.15.4's sum of the two tails at d = 255, ξ² = 0.001: the theorist computes 1.91 (2·T_d(ζ√(1 + ξ²))/T_d(ζ) =
    1.908 at v = 0) and the referee 1.94. Both give the same conclusion; the chapter quotes the theorist's with the
    referee's beside it.
19. Lemma 3.15.4's last figure. The track and the referee quote ζ_d(δ/2)/ζ_d(δ) − 1 ≈ ln 2/(d·ζ²) as 0.5% at d = 255.
    With the track's own ζ = 0.54 (or the table's 0.5186) the formula gives 0.93% (1.0%), not 0.5%. A direct evaluation
    of the two quantiles from the incomplete beta function, made for this audit, gives 0.73% at d = 255 and 0.54% at
    d = 95. The conclusion (under 1%) stands either way; the figure is for the PI to settle with the track.
20. Proposition 3.15.3's proof applies Theorem 3.6.2's repaired upper end on the one-sided event 𝓔₁ = {−U ≤ ζ}, and the
    track says that end "is proved on this same event". Theorem 3.6.2's repaired statement, as written in §3.6, is on the
    two-sided event |U| ≤ c/√d. Query 12 records that the surge referee found the capped end right with the upper event
    alone, by a check on 20,000 cases, and that bounds2's one-sided argument looks wrong without the cap. Whether a
    one-sided proof of the capped end exists in the sources is for the PI; until then the R8 part of Proposition 3.15.3
    rests on that reading.
21. At HEAD on 24 November 2026, `crates/liminal/src/v2/q.rs` lines 1823–1824 set the slot as
    `ekw: (ej[j] + cq.ewj[j]) * (1.0 + dmxj[j])`, with the comment that ej and ewj bound the error per unit of the true
    kappa, which is at most the decoded one times 1 + dmxj; line 1822 sets `dk` to dmxj + 16u. This looks like repair
    1's factor (1 + dk_j) of §3.3, now in the code. §3.3 keeps the referee's text as written; repair 1's "shortfall"
    and the Open item on the existing `ewj` term may be out of date, and are for the PI to check against the code.
    *Settled, 24 November 2026* (`program/soundness-rand/CLAIMS.md` C7, C8; refereed in its `referee/referee-1.md`).
    The factor is repair 1's. `ewj` is 4u·(l₁(R_j x_j) + 1.001·|α|·l₁(R_j m_j)), in terms of x_j and the centre as repair
    3 requires; its worst-case need is 0.76 of it with own tables and 0.26 with combined ones (Lemma 3.10.6). Repair 1's
    shortfall no longer exists; before the factor it was at most dk_j·κ̂_j·min(e_tab,j + e_w,j, |A*_j|) (Lemma 3.10.7).
    The term belongs to this chapter, and the Open item on it is withdrawn (§3.10, Status and sources of "The randomised
    levels as built").
22. §3.2's fourth condition says the width "carries η + n^1.5·2^−52 as slack". The build names no term for the
    rotation's floating-point defect: what covers it is the unused part of the weights' allowance e_w,j for blocks of at
    most 438 positions, and the factor 1 + 10⁻⁷ on the stored ‖y_j‖ for an uncoded block (Proposition 3.10.16). The
    condition is refereed text and is left as its sources give it; §3.2's As built says what the build carries.
23. Lemma 3.10.2 (b) is proved with relative rounding errors and no underflow. Case 3 of Claim 3.10.13 (every |y_p|
    below 2⁻⁵³⁷) makes the computed tan 0 whatever the angle, so the stored value is the table's first value or the
    escape's floor 2⁻⁴⁰, which can be below the true tan while both conditions hold. The lemma therefore holds only for
    blocks whose squares do not underflow, which neither source states. The harm is below 10⁻¹⁵⁰·‖Δ_j‖, far inside
    the fixed term's spare, and under the encoder repair such a block is degenerate. The lemma is transcribed as the
    referee read it.
24. `rand_choose` takes no scale when its objective is +∞ for all six (a rise whose coded positions are all exactly 0
    in a block of norm above 6,708), and the row keeps the previous row's code. The premise of Lemma 3.2.1, that the
    code is a function of the row's own rotated vector, fails for such a row. Seen on the compiled routine
    (`program/soundness-rand/open/referee/out_stale_rs.txt`); `open/CODE-REPAIR.md` takes the first scale
    unconditionally.
25. For a block that is exactly zero the κ grid search subtracts 1 from i64::MIN (mod.rs lines 1861–1862): a wrap in a
    release build, a panic with overflow checks. The diff of `open/CODE-REPAIR.md` removes it.
26. `select_knn` panics on a NaN bound in a candidate's first interval (`partial_cmp(..).unwrap()`, q.rs line 4293);
    NaN bounds arise from ∞ − ∞ at an overflow and from κ̂_j = +∞ when ⟨ō_j, y_j⟩ = 0. A guard is a to-do in design/roadmap.md.
27. Whether `derive::design` can emit a positive rate below 1/n_j, for which `rate_depth` codes no position, was not
    checked (open `CLAIMS.md` O1).
28. *Settled, 24 November 2026:* a result that rests on unrefereed steps is [proved, unrefereed], whatever its referee
    allows; so Lemma 3.10.4′ (b) (open O6) is unrefereed, like Lemma 3.10.5′.
29. Counts on a Python transcription of the code are neither [measured] nor [model] in `README.md`'s sense, as the
    open-items referee notes. The chapter tags them [model], as both tracks do, and says "by emulation, not on the
    binary"; the README may want a tag for them.
30. The parent referee's R1 rests on the deterministic weights differing by path: fl32(w_q − fl32(α·w_m)) with own
    tables (q.rs line 788) and the real number w_q − α·w_m on the f32 w_m with combined ones (mod.rs line 1288). Chapter
    1's Proposition 1.6.8 (i) says the combined path's weights are "the same f32 weights that the path with own tables
    ... use". The two readings differ in whether the subtraction is rounded. Proposition 3.10.10′ is unaffected, since
    F⁺ and F⁻ involve no deterministic table; whether 1.6.8 (i)'s wording should change is for chapter 1's editors.
31. The open-items referee gives 3,318 positions as the reach of ε₁ ≤ 1.4·10⁻⁷ (Proposition 3.10.16 (d)); its own
    `out_rot.txt` has ε₁ = 1.4100·10⁻⁷ there. The reach is 3,308 (3,312 against the exact margin), which the chapter
    writes.

### Source names

The sources name results by their own labels, and the Status blocks keep those names. They map as follows.

| Source name | Document | Here |
|---|---|---|
| Lemma 8; Propositions 10, 11, 12, 13; Theorems 5, 6, 7, 9 | consolidated proofs | Lemma 3.2.1; Propositions 3.4.1, 3.4.2, 3.5.4, 3.4.3; Theorems 3.5.1, 3.5.2, 3.5.3, 3.4.4 |
| T1, T2, T3, T4 | `research/proofcheck/REFEREE.md` | Theorems 3.5.1, 3.5.2, 3.5.3, 3.4.4 |
| Theorem A; Theorem B | level-0 report | Theorem 3.6.1; Theorem 3.6.2 |
| T1, T2, T3, T4, T5 | second pass | Theorems 3.7.1, 3.7.2, 3.7.3, 3.7.4; Proposition 3.7.5 |
| R1–R7; R8; R9, R10 | third pass | Theorems 3.8.1–3.8.6 and Proposition 3.8.7; Theorem 3.6.3; Claim 3.17.1, Remark 3.8.8 |
| E1; E2; A1; A2; C1; C2 | rotations track | Proposition 3.3.1; its figures (§3.3); Theorem 3.11.1; Propositions 3.11.2, 3.11.3; "The 64-bit seed" (§3.11) |
| Theorem C; Corollary Q; Corollary C1; Lemmas C2, C4; Theorem D; Claim E | confidence track, part C2 | Theorem 3.17.2; Corollary 3.17.3; the mean form after it; Lemmas 3.17.4, 3.17.5; Theorem 3.17.6; the case of one codeword after it |
| F1; A1, A2, A3; Theorem A; B0–B3; Theorem B; B4; B6; A4, A4′, A5; B5; N2; the confidence tax | confidence track, part C1 | Lemma 3.12.1; Propositions 3.13.1–3.13.3; Theorem 3.13.4; Lemmas 3.14.1–3.14.4; Theorem 3.14.5; Corollaries 3.14.6, 3.14.7; Propositions 3.15.1–3.15.3; Lemma 3.15.4; "Why tan φ and not sin φ"; Corollary 3.16.1 |
| C1; C2 (a), (b), (d); C2 (b′); C3; C4; C5 (a), (b); C6; C7; C8; C9; C10; C10′; Proposition C10″; C11 | soundness track for the randomised levels | Proposition 3.10.1; Lemma 3.10.2 (a), (b), (c); Lemma 3.10.2′; the constant after Theorem 3.10.8; Lemma 3.10.3; Lemmas 3.10.4, 3.10.4′; Lemmas 3.10.5, 3.10.5′; Lemma 3.10.6; Lemma 3.10.7; Theorem 3.10.8; Lemma 3.10.9; Corollary 3.10.10; Proposition 3.10.10′; Proposition 3.10.11 (its `PROPOSED-TEXT.md` writes §3.X and 3.X.1–3.X.11) |
| O1, O2; O3; O6; O7 (a), (b); Lemma O8.1; O8 | open items of that track | Proposition 3.10.12; Claim 3.10.13; Lemma 3.10.4′ (b); Proposition 3.10.14; Lemma 3.10.15; Proposition 3.10.16 |
| Lemma R; Theorem R | `research/design-studies/surge/integer-kernel.txt` §2 | not built; Theorem R as built is Corollary 3.10.10 |

The named sources are: the consolidated proofs, `research/proofcheck/CONSOLIDATED_PROOFS.md`, refereed in
`research/proofcheck/REFEREE.md`; the level-0 report, `research/design-studies/surge/level0/REPORT.txt`, and the surge
referee, `research/design-studies/surge/referee.txt`; the second pass, `research/design-studies/surge/bounds2.txt`; the
third pass, `research/design-studies/bounds3/REPORT.txt`, refereed in
`research/design-studies/bounds3/referee/REFEREE.txt`; the rotations and confidence tracks, `theory/program/rotations/`
and `theory/program/confidence/`, each with a referee report; the soundness track for the randomised levels,
`theory/program/soundness-rand/`, refereed in its `referee/referee-1.md`, and its open items,
`theory/program/soundness-rand/open/`, refereed in `open/referee/referee-1.md`; and "the owner", the project's
principal, who chose among the third pass's options (§3.10).

### Symbols

The symbols of chapter 0 apply. This chapter adds the following, each defined where it is first used.

| Symbol | Meaning |
|---|---|
| ō_j | the codeword stored for block j, in rotated coordinates; any function of R_j y_j |
| ŷ_j, E_j | the block's estimate (‖y_j‖²/⟨ō_j, R_j y_j⟩)·R_jᵀō_j and its error E_j = ŷ_j − y_j |
| u_j | the unit vector with E_j = A_j u_j |
| b_j | ‖y_j‖·‖Δ_j‖, the Cauchy–Schwarz bound on block j's contribution |
| v_j, v, Ê | the true contribution Δ_j·y_j, the total v = Σ_j v_j, and its estimate |
| w_j | a share a_j²/(d_j·sd²), so Σ_j w_j = 1; c(w) = H_δ(a)/sd at shares w; in §3.10's subsections w_j is a row's block (below) |
| δ_d(c) | Pr[U ≥ c/√d] for U one coordinate of a uniform unit vector in ℝ^d: the one-sided tail at c sd; δ(c) when d is fixed |
| c(E) | the constant with E·δ(c) = ε, a union over E one-sided events |
| Θ, ξ | Θ = Σ_j d_j/tan²φ_j; ξ = c/√Θ, which is c·tan φ/√d for one block |
| 𝒯_k, s_k | the true top k of the visible set (ties broken by id) and the true k-th score (τ_k of chapter 0) |
| 𝒰 | a set of (item, level) pairs |
| U₀, N₀ | the visible items that reach a randomised level, and their number |
| c_in, c_ex | the constants of lower bounds (certify in) and of upper bounds (exclude) |
| sd_ℓ(x) | item x's error sd at level ℓ |
| n_q, B_z | the number of queries a client issues; the bits of side information it observes |
| k_W, k′ | the dimension of a subspace W; the number of sign bits of the sub-bit sketch |
| ρ | the correlation of one item's errors at two levels |
| Λ_d | the log moment generating function of U in ℝ^d |
| J | the number of blocks coded at a level |
| ω_m | the volume of the unit ball of ℝᵐ, always subscripted; bare ω is the seed |
| p_x | an item's distance from t in units of its scale (T4's b and T5's p in the second pass) |
| d (unsubscripted, in §3.2, §3.4, Theorem 3.6.2, δ_d, §3.12 to §3.19) | the degrees of freedom of a single block, d_j with j dropped; in §3.12 to §3.19 the block lives in ℝ^(d+1) and its unit sphere is S^d; where §3.5, §3.7 and §3.19 speak of a tolerance d, d is chapter 0's tolerance (§3.19 writes d_j for a block's degrees of freedom) |
| m, s (Propositions 3.4.1 and 3.4.2) | the dimension of a sphere's space and a tail level; elsewhere m is a centre and s(x) a score, as in chapter 0; in §3.14 m is the number of grid points of Lemma 3.14.3 |
| ζ_d(δ), ζ, ζ₀ (§3.12 to §3.19) | the upper δ-quantile of U in ℝ^d, Pr[U ≥ ζ_d(δ)] = δ, so ζ_d(δ)·√d is the one-block constant c with δ_d(c) = δ; ζ₀ is a smaller trial value. The confidence track writes q and q₀ |
| T_d(x) | Pr[U ≥ x] for U one coordinate of a uniform unit vector in ℝ^d, equal to 1 below −1 and 0 above 1; T_d(c/√d) = δ_d(c). The subscript d distinguishes it from T(a; x) |
| **c**, B, ν (§3.12 to §3.19) | the stored message of one block of an item, one of M = 2^B values; ν = B/d, the rate in bits per degree of freedom (the track writes c and R) |
| 𝒞, x₀, Δ′ | a codebook; the decoded direction Rᵀ·(codeword), a unit vector; the rotated query offset R·Δ (per block, Δ′_j) |
| Ω_d(θ), C_d | the normalised measure of a cap of angle θ on S^d; C_d = Γ((d+1)/2)/(√π·Γ(d/2)) (the track writes κ_d) |
| θ, θ_ν | a cap angle; sin θ_ν = 2^(−ν), so tan θ_ν = (4^ν − 1)^(−½) (the track writes θ_R) |
| 𝓛, ŷ, κ, h₁, e_∥, e_⊥ (§3.12 to §3.19) | the class of schemes with estimate Δ·ŷ(**c**, ω) and half-width h₁(**c**, ω)·‖Δ‖; κ = ‖ŷ‖; with e = ŷ − y, e_∥ = e·y and e_⊥ = ‖ŷ − (ŷ·y)y‖ (the track writes η, a and b) |
| ŝ, h (§3.12 to §3.19) | a scheme's estimate of Δ·y and its half-width, any functions of (**c**, Δ, ω) in the model; Ê keeps its meaning, the unbiased estimate Δ·x₀/cos φ |
| W_ζ(φ) | ζ·tan φ/√(1 + ζ²tan²φ) for φ < π/2, and 1 for φ ≥ π/2 (the track writes H_q) |
| ξ² (§3.12 to §3.19) | ζ²·tan²φ, which is Theorem 3.6.2's ξ² for one block of unit norm (the track writes k) |
| v (§3.12 to §3.19) | Δ·y for ‖y‖ = ‖Δ‖ = 1, the latitude of the query relative to the item (the track writes s); it is §3.6's v in these units; in Lemma 3.14.3, v_i are grid latitudes, not block contributions |
| ψ_m | the half-spacing π/(2(m − 1)) of the grid of Lemma 3.14.3 (the track writes ε_m) |
| w*, R_cert, R_sd | the least mean half-width in 𝓛 at rate ν, and the rates a certificate and a standard deviation of a given size need (§3.15, §3.16) |
| F_i, p(ω), p̄, π₂ (§3.17) | item i fails; p(ω) = Pr[F_i given ω]; p̄ = E p(ω); π₂ = E p(ω)² = Pr[F_1 ∩ F_2] |
| λ (§3.17) | M·Ω_d(θ), the expected number of codewords within θ of an item (the track writes Λ) |
| I₀(θ), I(θ) | the pair terms of Lemma 3.17.4 from its steps (c) and (c′) (the track writes J); the bare subscripted I_{1−s²} of §3.4 is the incomplete beta function |
| χ (Lemma 3.17.5 only) | the cosine of the angle between two items' error components; chapter 0's hazard rate does not appear here |
| I*(θ), τ, G_i (Lemma 3.17.4) | either pair term I₀ or I; τ = −Δ′·c′ for a codeword c′, not chapter 0's τ_k; G_i(c′) the event that item i fails through codeword c′ |
| n, μ, T_F, v′, g′, t′, B_s, S (§3.11) | the block's number of positions, with d = n − 1; a law on O(n), and in Theorem 3.14.5 the seed's law; the Funk transform; Rb; the codebook's error field; a query norm; the seed's bits; its number of equally likely values (S(t) of chapter 0 is not used there) |
| L(x), C′_d, c₀ (Corollary 3.14.6's proof only) | −ln(1 − x²); Γ(d/2)/(√π·Γ((d − 1)/2)); a constant with ζ ≥ c₀/√d; elsewhere L is the number of levels |
| ϑ, ζ(u), θ(u) (Corollary 3.14.7) | the share of exceptional mass given to the tail (the track writes ρ); the quantile and cap angle at level u |
| c̄, c̄_j (Theorem 3.8.5) | a vector of per-block constants, one per coded block (the third pass writes κ_j for c̄_j²; ĉ here is a rounded cosine) |
| ĉ, φ̂, ξ̂, κ̂, g, t̄, ϵ_g, ê_∥, ê_⊥ (Propositions 3.13.2 and 3.15.2) | cos φ rounded down on the grid; arccos ĉ; ζ·tan φ̂; the scale from ĉ; cos φ/ĉ; √(1/ĉ² − 1); the bias moved by rounding (the track writes ζ); e_∥ and e_⊥ at φ̂ |
| 𝓔₁ (Proposition 3.15.3) | the one-sided event {−U ≤ ζ} (the track writes E₁, which here is block 1's error) |
| R̃_j, ρ_R,j, η_R,j, dk_j (§3.3) | a rounded copy of the rotation R_j held for queries; a bound on ‖R̃_j − R_j‖₂; a bound on the relative error of the computed product; the relative rounding of the decoded κ_j (`dk` in the kernel) |
| D_ℓ | the number of items still undecided after level ℓ (chapter 1's D_ℓ, a level's weights, does not appear here) |
| ε_item, ε_ex, ε_in | the budget per match: each match is excluded with probability at most ε_item (§3.7, §3.19); the whole-answer budgets of the exclude side (Theorem 3.7.2) and of the certify-in side (§3.19). The owner's decision of 21 November 2026 (`program/STATE.md`) writes δ for ε_item |
| K (Proposition 3.7.5 and its rule) | the factor 2/(1 − 2δ(c)); in the certificate method, K is a grid resolution; in Proposition 3.10.12, the set of positions a rise codes; chapter 0's cluster count K does not appear here |
| M, M_j | the number of subspaces in a union (after Theorem 3.4.4) and the caps of Theorem 3.7.3; in §3.11 to §3.19, M is the number of messages or codewords of a block (and of a density ratio in Theorem 3.11.1); chapter 0's metric M does not appear here |
| G | the event of Theorem 3.7.2, and the surge referee's gap in S(t + G) ⊆ R ⊆ S(t − G) (§3.7); chapter 0's group count G does not appear here |
| β, P | the scale bracket and the set of near items of Theorem 3.7.4 |
| η | a slack: the radial-error and floating-point slacks after Lemma 3.2.1, and the lattice step of the certificate method; in §3.10's subsections η is chapter 1's item scale; η_g is the ratio of a geometric grid for a stored scalar (§3.13, §3.15), and η_R,j and η_κ,j are defined above and below |
| e_m (Theorem 3.6.2) | the stored per-item scalar m·r − f⟨ō, Rm⟩ of the centre correction |
| c_far, c_acc, c_min, s̄_ℓ(x), 𝒥 (Theorem 3.7.4) | the all-items constant used for badly coded items; the constant of the acceptance events; (β·c_far + c_acc)/(1 + β); an item's nominal, seed-free scale at level ℓ; the number of caps |
| N_V, N_c (§3.7, §3.10) | the number of visible items; a count at least the live rows whose bounds can affect a result |
| d_Σ, U_D (Theorem 3.8.4) | Σ_j d_j; one coordinate of a uniform unit vector in ℝ^(d_Σ) |
| τ₁ (Theorem 3.8.6, §3.10) | the seed threshold of the k-NN loop, the k-th best of its first exact scores |
| β_j, ν_j, θ, ϱ_j, C (Theorem 3.8.4 only) | block norms, the mean Beta factors, the constant with s ≤ θ·√(d_Σ)·sd, the norm shares in the proof, and the normalising constant of U_D |
| f, f′ | the estimator's scale ‖r‖/⟨ō, R r̂⟩ of Theorem 3.6.2 (the κ of §3.1), and its value computed from rounded scalars (§3.2) |
| V₂(ℝⁿ) | the Stiefel manifold of orthonormal pairs in ℝⁿ (Theorem 3.11.1) |
| F (Theorem 3.8.5 only) | the function v ↦ H_δ(√(v_1 d_1), …)²; F with a subscript is an event, and chapter 0's F = Σᵢ √γᵢ does not appear here |
| u, ū (§3.10's subsections) | 2⁻²⁴ and 2⁻⁵³, the rounding units of f32 and f64; elsewhere u is a uniform unit vector (Lemma 3.2.1, §3.4) and u_j the unit vector with E_j = A_j u_j |
| γ_k (Lemma 3.10.15, Proposition 3.10.16) | kū/(1 − kū): k roundings in a row, or a sum of k rounded products, move a result by at most γ_k relatively |
| p, c(p), τ_c, e_c (§3.10) | a position, its coordinate in the group's basis, that coordinate's profile weight (not τ₁, nor §3.17's τ), and the error the 32-byte prefix leaves in it |
| w_j, x_j, m_j, Δ_V (§3.10) | the row's block in weighted positions, w_j[p] = e_c/τ_c, with y_j = R_j w_j; the query's and the centre's weights on block j, so Δ_j = x_j − α·m_j; the offset in the group's coordinates |
| C_ℓ | the blocks coded at randomised level ℓ |
| e_j (§3.10) | κ_jō_j − y_j, a block's error in rotated coordinates (chapter 1's e_ℓ is a deterministic level's coding error; e_c, e_m, e_fl, e_tab,j, e_w,j are named separately) |
| A*_j, Â_j | the ideal table sum ⟨R_jΔ_j, ō_j⟩ and its f32 accumulator (`aj`); not chapter 0's error scale A_j = ‖y_j‖·tan φ_j |
| ȳ_j, t̄_j, κ̂_j | the decoded ‖y_j‖, tan φ_j and κ_j (f32); the t̄ of Proposition 3.13.2 is another quantity |
| Δ̄_j | the f32 upper bound on ‖Δ_j‖ (`nd`) |
| e_tab,j, e_w,j, e_slot,j | the allowances for block j's tables and for its weights' rounding (`ej`, `ewj`), and the slot fl(fl(e_tab,j + e_w,j)·fl(1 + dκ_j)) (`ekw`) |
| η_κ,j, dκ_j | the κ grid's relative bound (`eta_steps`), and fl32(η_κ,j/(1 − η_κ,j) + 10⁻⁶) (`dmxj`); §3.3's dk_j is dκ_j, and the code's `dk` is dκ_j + 16u |
| ĉ_ℓ, c′ (§3.10) | the level's constant in f32 (`csgl`), and ĉ_ℓ/(1 + 15u); the ĉ of §3.13 is a rounded cosine, and the c′ of §3.17 a codeword |
| ψ | the caller's dial at a level, 1 unless set; ψ_m is the half-spacing of §3.14 |
| q·m, α, m·r, h_fix, e_fl, ŝ (§3.10) | chapter 1's: the centre's score, the centre coefficient, the item's centre term, the fixed term and the weights' rounding, as the f32 values the code uses read as reals; ŝ is the row's deterministic table sum on the ideal tables (the ŝ of §3.12 to §3.19 is a scheme's estimate) |
| adet, edet, e, hh, lb, ub, c0, eb_j | the f32 deterministic sum and its allowance; the level's estimate, half-width and bounds; the estimate's constant part and a coded block's term fl(κ̂_j·Â_j) (e is not the error vector of §3.11 to §3.19) |
| B_ℓ, σ, Θ, δ_ℓ, Hs, Ls (Lemma 3.10.4) | chapter 1's offset sum, table step, integer accumulator 256·Hs + Ls and slack (Lemma 1.6.1); the Θ of §3.6 and a budget δ are other quantities |
| Ŝ_ℓ, H̄_ℓ, sd̄, b̄_j, ā_j | the real interval's centre and half-width (Proposition 3.10.1), and the bounds it is built from |
| X_ℓ, D_fix | the random part −Σ_{j∈C_ℓ} ⟨R_jΔ_j, e_j⟩ and the prefix's remainder (not the D_ℓ of chapters 0 and 1) |
| h_det, E₀, M₀, B₁, sdv (Theorem 3.10.8's proof only) | the deterministic part of the computed half-width (T stays the tail T(a; x)); the estimate in real arithmetic on the f32 values; the magnitude of its constant part; the bound on its error; the computed root |
| W_j (Lemma 3.10.6) | the weights block j's tables are built from |
| tol, t′, t↑, t′↑ (§3.10, Lemma 3.10.9) | the query's tolerance, chapter 0's d (the code's `tol`); fl64(t − tol); the least f32 at or above t and t′; the t′ of Theorem 3.8.4 and of §3.11 are other quantities |
| F⁺, F⁻ | the events of Proposition 3.10.10′, the random part beyond c′ times its stored scale |
| σ_p, o_p, n_p, `err`, s_i, s^m_i, T^q_i, T^c_i, σ_m, θ^m_max,i, X, X* (Lemma 3.10.4′'s proof only) | a part's step, offset, number of units and allowance; for a unit i, Σ|w|·max|E| for the group and for the centre, the largest magnitude of the group's computed table and of the combined values, the centre table's step and largest entry; a part's value and its ideal value (T^q_i is not the tail T(a; x)) |
| τ₀(n_j) | √(10⁷·(2n_j + 8)·ū), the tan below which HEAD's formula can store too little |
| m, k′, D, r_D, B_r, W_m (Proposition 3.10.12) | a block's number of positions n_j; the positions a rise codes (the k′ of Proposition 3.4.3 counts sign bits); the largest depth at the rise; 1/(2ᴰ − 1); the bits the rise reads; √π·Γ((m−1)/2)/Γ(m/2); B(a, b) there is the beta function |
| M_∞ | 2¹²⁸·(1 − 2⁻²⁵): a real number below it in magnitude rounds to a finite f32 |
| R̃_j, R_j, ε_Q, ε_P, ε₁, D_j, β_n (Lemma 3.10.15, Proposition 3.10.16) | the stored f64 rotation and an exactly orthogonal matrix within ε_Q of it (in §3.3, R̃_j is a rounded copy for queries and R_j the build's matrix); bounds on ‖R̃ − R‖_F and on the relative error of a computed product; ε_Q + ε_P; the defect of block j's identity (not chapter 0's level weights); one reflector's error bound |

The sources write m_b (consolidated proofs) or m (level-0 report) for d_j; the level-0 report's single block spans all n
dimensions, so its m is n − 1, and its w_j is ‖Δ‖ = ‖q − αm‖. The second pass writes delta(c) for δ(c).

### Concordance

The chapter was reordered and renumbered on 24 November 2026; files written before then use the old numbers. Editor's
queries and Figures 3.1–3.3 keep their numbers. The second part of old §3.4 moved to the start of Part II, R9 moved
from old §3.7 to the start of the new §3.17 (old §3.6a), and old §3.7a was divided among §3.12–§3.16 and §3.18,
with old Lemma 3.34 moved from its "Achievability" to §3.12. On 25 November 2026 old §3.6b, added on 21 November 2026
on the branch `research/theory-program` and not carried in the renumbering of 24 November, was placed after the two
parts as §3.19, and the prior work moved from §3.19 to §3.20. The New column gives the numbers after that, and the last
row maps the number of 24 November.

The Content column gives the old titles.

| Old | New | Content |
|---|---|---|
| §3.1 | §3.1 | What a randomised level stores |
| §3.2 | §3.2 | The error law |
| Lemma 3.1 | Lemma 3.2.1 | the error law |
| §3.2a | §3.3 | A rounded copy of the rotation on the query side |
| Proposition 3.25 | Proposition 3.3.1 | the allowance |
| §3.3 | §3.4 | Tails |
| Proposition 3.2 | Proposition 3.4.1 | a closed tail bound |
| Proposition 3.3 | Proposition 3.4.2 | several blocks: a sub-Gaussian bound |
| Proposition 3.4 | Proposition 3.4.3 | the sub-bit sketch |
| Theorem 3.5 | Theorem 3.4.4 | a bound uniform over a class of queries |
| §3.4, to the end of Proposition 3.9 | §3.5 | What a probability over the seed promises |
| Theorem 3.6 | Theorem 3.5.1 | adaptive queries, d = 0 |
| Theorem 3.7 | Theorem 3.5.2 | leakage |
| Theorem 3.8 | Theorem 3.5.3 | query-time randomness does not help |
| Proposition 3.9 | Proposition 3.5.4 | union over undecided items |
| §3.5 | §3.6 | Exact k-NN: a union over k items, with its subsection on the centre-corrected, self-normalised interval |
| Theorem 3.10 | Theorem 3.6.1 | a k-NN needs a union over k items |
| Theorem 3.11 | Theorem 3.6.2 | the centre-corrected, self-normalised interval |
| Theorem 3.12 | Theorem 3.6.3 | Theorem 3.11 for several blocks; R8 |
| §3.6 | §3.7 | Threshold sets |
| Theorem 3.13 | Theorem 3.7.1 | one harmful side |
| Theorem 3.14 | Theorem 3.7.2 | self-bounding exclusion |
| Theorem 3.15 | Theorem 3.7.3 | cap grid for exclusion |
| Theorem 3.16 | Theorem 3.7.4 | band rule, both sides |
| Proposition 3.17 | Proposition 3.7.5 | expected wrong decisions |
| §3.7 | §3.8 | The constants for block rotations (without R9) |
| Theorem 3.18 | Theorem 3.8.1 | R1; scales may be rounded up |
| Theorem 3.19 | Theorem 3.8.2 | R2; the exact half-width per item |
| Theorem 3.20 | Theorem 3.8.3 | R3; the worst case over block shares |
| Theorem 3.21 | Theorem 3.8.4 | R4; a closed form by convex order against one sphere |
| Theorem 3.22 | Theorem 3.8.5 | R5; one constant per block |
| Theorem 3.23 | Theorem 3.8.6 | R6; the harmful side only |
| Proposition 3.24 | Proposition 3.8.7 | R7; the union over levels |
| R10 (unnumbered) | Remark 3.8.8 | R10, refuted on the way |
| §3.8 | §3.9 | Measured effect of the constants |
| §3.9 | §3.10 | What the index uses |
| §3.4, "What the law needs of the rotation, and the seed's width" | §3.11 | the same |
| Theorem 3.26 | Theorem 3.11.1 | the exact condition |
| Proposition 3.27 | Proposition 3.11.2 | a finitely supported rotation leaves nothing random |
| Proposition 3.28 | Proposition 3.11.3 | a budget below the seed's atom forces a deterministic bound |
| §3.7a, opening and "The model" | §3.12 | A lower bound for the confidence constant in one block |
| Lemma 3.34 | Lemma 3.12.1 | cap measure |
| §3.7a, "Achievability" | §3.13 | Achievability |
| Proposition 3.35 | Proposition 3.13.1 | the scheme and its law |
| Proposition 3.36 | Proposition 3.13.2 | the scalar inside the bit budget |
| Proposition 3.37 | Proposition 3.13.3 | the angle at rate ν |
| Theorem 3.38 | Theorem 3.13.4 | achievability |
| §3.7a, "The class 𝓛 and the converse" | §3.14 | The class 𝓛 and the converse |
| Lemma 3.39 | Lemma 3.14.1 | the algebra |
| Lemma 3.40 | Lemma 3.14.2 | validity for one y and one family of queries |
| Lemma 3.41 | Lemma 3.14.3 | a grid of latitudes and the steep tail |
| Lemma 3.42 | Lemma 3.14.4 | the cap bound |
| Theorem 3.43 | Theorem 3.14.5 | the converse in 𝓛, every d and δ |
| Corollary 3.44 | Corollary 3.14.6 | first order |
| Corollary 3.45 | Corollary 3.14.7 | Theorem 3.43 integrated |
| §3.7a, "Meeting the bound in 𝓛" and "Numbers at the index's block sizes" | §3.15 | Meeting the bound in 𝓛 |
| Proposition 3.46 | Proposition 3.15.1 | R8 with its half-width frozen at Ê = 0 |
| Proposition 3.47 | Proposition 3.15.2 | Proposition 3.46 inside the bit budget |
| Proposition 3.48 | Proposition 3.15.3 | one event serves the plain rule, Proposition 3.46 and capped R8 |
| Lemma 3.49 | Lemma 3.15.4 | one side against two |
| §3.7a, "The confidence tax" | §3.16 | The confidence tax |
| Corollary 3.50 | Corollary 3.16.1 | the confidence tax |
| §3.6a | §3.17 | The union over N items: R9 corrected |
| R9 (unnumbered, in §3.7) | Claim 3.17.1 | R9, what no per-item rule can beat [refuted as worded] |
| Theorem 3.29 | Theorem 3.17.2 | independence given the seed |
| Corollary 3.30 | Corollary 3.17.3 | R9 in quantile form |
| Lemma 3.31 | Lemma 3.17.4 | a random codebook: the pair term |
| Lemma 3.32 | Lemma 3.17.5 | any code, through the angle between two errors |
| Theorem 3.33 | Theorem 3.17.6 | the union over N is attained |
| §3.6b | §3.19 | A per-match guarantee, the tolerance, and what they buy (added 21 November 2026; placed 25 November 2026) |
| Proposition 3.51 | Proposition 3.19.1 | the per-match guarantee |
| §3.7a, "Gaps" | §3.18 | Gaps |
| §3.10 | §3.20 | Prior work |
| §3.19 (24 November 2026) | §3.20 | Prior work; renumbered 25 November 2026 |
