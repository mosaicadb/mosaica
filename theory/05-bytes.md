# 5. How a row's bytes are spent

Chapter 4 counted rows as N grows. This chapter holds N fixed and looks inside one row's stream: at how many bytes a
randomised level starts to beat a deterministic one, how many bytes a row at a given margin (its score's distance from
t) must read, and what each coded block costs once the time of its stored scalars is counted. The answers come from one
model of the data, tested where possible on a dump of a 50k index's decisions. The shell idea of chapter 4 returns: a
row reads until a level's half-width, in units of the row's own scale, falls below its margin.

**What a row's stream holds**, as the sources describe it (chapter 3 §3.1). Six deterministic levels at 4, 8, 12, 16, 24
and 32 B of code, which together are the 256-bit prefix; then four randomised levels, named 56, 96, 160 and 256 B. The
names are nominal: they count code bytes only, and what a row stores by each level, with the key, the norm codes and the
scalars, is more (§5.4). The randomised levels split what the prefix leaves into four blocks of 96, 128, 256 and 288
positions. Block j's part y_j is rotated by a random R_j and coded, and the row stores ‖y_j‖, the estimator's scale κ_j
and tan φ_j, with φ_j the angle between the codeword and R_j y_j. A survivor's half-width is c·sd plus deterministic
terms, with sd² = Σ_j (‖y_j‖·tan φ_j·‖Δ_j‖)²/d_j over the coded blocks; an uncoded block adds its Cauchy–Schwarz bound
‖y_j‖·‖Δ_j‖. This is chapter 3's **plain rule**. c is the confidence constant: at 1M, 6.931 at a level with one block
coded and 7.963 with several (chapter 3 §3.10). The first randomised level codes block 0 at 2 bits and leaves the other
three blocks uncoded. A row entering it reads 29.5 B: 24 B of code and 5.5 B of scalars, which are ‖y_j‖ in 8 bits for
each of the four blocks and κ_j in 8 bits and tan φ_j in 4 bits for the one coded block (§5.4). A coded block
**rises** at a level when it is newly coded there or its rate grows, and each rise makes the row read and decode that
block's κ_j and tan φ_j again.

**How the sections fit.** §5.1 sets out the model, with the referee's corrections and the four omissions it found.
§5.2 and §5.3 work in bytes: where a row's stream should hand over from deterministic to rotated coding, and how
many bytes a row at a given margin reads, the second tested on the dump. §5.4 prices the scalars a coded block stores,
in bytes and in time, and §5.5 and §5.6 redo the first randomised level with that price charged: one change survives
as a candidate, a measured cap bounds what any change could save, and coding every block there is withdrawn.

The chapter uses chapter 2's water-filling floor W_T(H) (Theorem 2.3.6) as the price of deterministic bits, chapter 3's
error law (Lemma 3.2.1), plain rule and self-normalised intervals (Theorems 3.6.2, 3.6.3) for a rotated block, and
chapter 4's shell identity (Lemma 4.3.1); each is restated where it is used.

**Map of results.**

| Section | Question | Results |
|---|---|---|
| §5.1 | In which model are the answers derived? | a model of layouts and its frontier h*(B); four omissions |
| §5.2 | At which budget should a row's stream switch to rotated coding? | the margins B₀ and B₁; the hand-over over the frontier, in bytes and in time; measured at 1M: no rotated level (ε = 0), and the hand-over at 16 and 24 B |
| §5.3 | How many bytes must a row read? | the rate–margin law; its test on a dump; the model's two wrong inputs |
| §5.4 | What does a stored scalar cost? | its price in bytes and in time; a design rule |
| §5.5 | Should the first randomised level code more than one block? | a cost formula; the layout programme with a charge per coded block; several blocks under Theorem 3.6.3 |
| §5.6 | What survives? | one candidate; a measured cap on any change; a withdrawal |

Until 24 November 2026 this chapter was §4.9 of chapter 4; the concordance at its end maps the old numbers to the new.
The symbols it adds are listed at its end.

*Sources for the whole chapter.* Under `theory/program/`: `confidence/DESIGN-CLAIMS.md` (claims C3 to C5, cited as
DESIGN-CLAIMS), the dump test `confidence/dump-test/RESULTS.md` (RESULTS), the referee's report
`confidence/referee/referee-design.md` (the referee), and `codes/REPORT.md` for the nesting figures. The referee checked
the derivations, reran the programme and corrected several readings; where it corrected a figure, the corrected figure
is given and sourced to the referee. The codes track is the program's track on table-decodable codes for the randomised
levels (`codes/`); the native trial is the native prototype's trial of three coded blocks at the 56-byte level
(`--design-exact`, `research/native-prototype/REPORT_BOUNDS.md` Part 2); groups 12 and 6 are the spectra of two groups
of a 200k PCA subset, on which the model is evaluated (§5.1). Editor's query 1 covers the status tags, and query 3 the
builds and constants. Cells are named by query class and answer size: "item 50%" is item queries (held out) at a 50%
answer, "OOD 1%" OOD queries (text prompts) at 1%.

### 5.1 The model

Everything in §5.2, the frontier of §5.3, §5.5 and §5.6 that carries [model] or [computed] is derived in the
following model, here with the referee's corrections.

Write Δ·r = Σᵢ √γᵢ·gᵢzᵢ in the eigen-coordinates of chapter 0 (§0.3), with g and z independent standard Gaussians. A
**layout** is a set D of coordinates certified deterministically and blocks T_1, …, T_J that are rotated and coded at
R_j bits a position, with H_D nats of deterministic code on D and H_j nats of prefix on block j. Block T_j has n_j
positions and d_j = n_j − 1. Its half-width and its bits are

    h = W_D(H_D) + c·√( Σ_j W_{T_j}(H_j)²·t(R_j)/d_j ),     bits = (H_D + Σ_j H_j)/ln 2 + Σ_j n_j R_j,

with c the confidence constant and t(R) = 1/(4^R − 1), the cap bound on tan²φ at rate R [proved, unrefereed in
`codes/REPORT.md`]. t(R) is the codes track's sphere bound: for any 2^(nR) codewords and a uniformly random direction,
Pr[φ ≤ θ] is at most 2^(nR) times the normalised measure of a cap of angle θ, and t(R) is the value of tan²φ at which
that product reaches one in high dimension, so "at the sphere bound" below means tan²φ = t(R). The deterministic term is
chapter 2's floor, Theorem 2.3.6: a sound certificate of a coordinate set T with H nats has mean half-width at least
W_T(H) = Σ_{i∈T} min(√γᵢ, λ_w), where Σ_{i∈T} ln⁺(√γᵢ/λ_w) = H. The block term is chapter 3's Lemma 3.2.1 (after a
random rotation, a block's coding error points in a uniformly random direction) at the sphere bound. So an "ideal"
comparison sets a floor against an achievable ideal, and does not say which built code wins. The **built** curves
multiply tan φ by the codes track's one-rate ratio ρ_c(R) (1.305 at 1 bit, 1.41 at 2, 1.69 at 7) and by 1.0245 for the
stored scale, and multiply the deterministic floor by 1.19, all measured. In the layout programme (the search over
layouts that finds the frontier below) that factor instead rises from 1 at no bits to 1.19, a ramp the source calls an
estimate, and each coded block is charged 16 bits of scalars [model]. The spectra are groups 12 and 6 of
`research/code-tightening/spec_v1.json`, a 200k PCA subset with pseudo-query offsets, not the 1M index's dual basis, and
c is 8 unless stated. The **frontier** h*(B) is the least half-width, as a share of F, that a local search finds over
layouts at B bits; B*(·) is its inverse.

The referee adds four omissions. (1) **Nesting**: the built block 0 at 56 B is a nested code that also serves the later
rises, and it is 1.625 times the sphere bound at its 2-bit rise (nesting 1.157), or 1.65 with the stored scale on the
dump, where the model uses the one-rate 1.41. The model's first-level block is therefore about 15% too good in tan φ.
(2) The factor 1.19 is held constant at every rate, and that alone drives the built-curve optimum's long prefixes, so
those prefixes are a consequence of the assumption and not a finding. (3) The index stores ‖y_j‖ for every block, where
the model's D carries one 0.5 B norm. (4) The scale η_i of a row is 1.28 to 1.52 times the model's on the dump (§5.3).

*Status and sources.* The model: DESIGN-CLAIMS §0, which reads the built inputs [measured] from `codes/out_built.txt`
(ρ_c), `research/design-studies/bounds3/scale_check.log` (1.0245) and `research/per-item-code/REPORT.md` (1.19). t(R):
`codes/REPORT.md`. The ramp and the 16 bits: DESIGN-CLAIMS C3b.2. The omissions: the referee §1; nesting:
`codes/REPORT.md`.

### 5.2 The hand-over from deterministic to randomised levels

At which budget should a row's stream switch to rotated coding? A rotated block must beat first its own zero-bit bound,
then the same bits spent deterministically. The first randomised level sits just on the losing side of the second
margin.

A rotated block T of n_T positions at R bits a position is narrower than its own zero-bit Cauchy–Schwarz bound exactly
when c²·tan²φ < d_T, with d_T = n_T − 1. At the sphere bound this needs B₀ = (n_T/2)·log₂(1 + c²/d_T) bits, which tends
to c²/(2 ln 2) = 0.721·c² as d_T grows: 35.7 bits at c = 8 and n_T = 96, and 46.2 bits for a long block [model]. A sign
per position needs c²π/2 bits in the limit, 100.5 at c = 8, which is π ln 2 = 2.18 times more.

Beating the same bits spent deterministically is harder. With F_T = Σ_{i∈T} √γᵢ and ω_T(H) = W_T(H)/F_T, the block
wins at B = n_T·R bits exactly when

    c²/(d_T·(4^R − 1)) < ω_T(B ln 2)²,

so a flat block wins iff d_T > c² and B > B₁ = (n_T/2)·log₂(d_T/(d_T − c²)), which is 77.6 bits at c = 8 and n_T = 96
[model]. At high rate the condition becomes d_T·(GM/AM)² > c², with AM and GM the arithmetic and geometric means of the
block's amplitudes: a rotation pays the block's spread of amplitudes and a deterministic code does not [model].

With built codes the block of 96 at 2 bits wins when c·(tan φ over the sphere bound)·1.0245/1.19 < √(d_T·(1 − 4^(−2))) =
9.44. With its own constant 6.931 and the measured nested code (1.625) the left side is 9.70, 3% on the losing side;
with a one-rate code it would win by 11% [model; Editor's query 5]. The nesting of §5.1 is therefore what puts the
first level on the wrong side.

**Over the whole frontier** [model]. With ideal curves a layout found by the search first beats the deterministic code
at 16 B, and none found does at 12 B. With the built codes the first such budget is 40 B, by 3%, and none found does at
32 B, so the hand-over lies between 32 and 40 B in the search. The search is local, so each figure is an upper bound on
the hand-over budget; a wider search by the referee, with ideal curves, improved the frontier by at most 0.2% at 32 and
56 B. The built schedule hands over at 32 B, where the built codes put it. Group 6 gives the same budgets. The hand-over
moves as c²: at c = 4 it is at most 4 B with ideal curves and at most 8 B with built ones. These c = 4 figures describe
a certificate of the same form at a larger failure probability, not the approximate mode as built, whose deterministic
levels are read with a statistical width rather than against W. At equal bytes the best layout found is at least 1.4,
2.1 and 2.7 times narrower than the deterministic code alone (W) at 32, 96 and 256 B with ideal curves, and at least
1.2, 1.5 and 1.9 times narrower than the built deterministic code (1.19·W) at 56, 96 and 256 B with built ones.

**In time** the first rotated block is itself at the margin [model]. With a block-rise charged at its decode time
(§5.4), coding no block at the first level is between 3% wider and 11% narrower than coding one, and the crossover,
1.7 ns a block-rise, lies inside the decode-alone range of 1.4 to 2.8 ns, so "one rather than none" is not robust. The
"none" side also uses 1.19·W at 556 to 1,044 bits, beyond the 296 bits at which 1.19 was measured, so this stays open.

**Under R8.** Chapter 3's R8 (Theorem 3.6.3, and Theorem 3.6.2 (ii) for one block) gives an interval
[proved, refereed] there (centre Ê/(1 + ξ²), never wider than the plain rule). Taken at its worst-case
half-width (Ê = 0, with Ê chapter 3's estimate of Δ·r), a coded block is never wider than its own Cauchy–Schwarz bound,
so B₀ disappears; and a flat block with d_T > c² beats the same bits spent deterministically from its first bit, while
one with d_T ≤ c² never does [model]. On the built layout this is worth little, because chapter 3 records ξ² = 0.092 at
56 B on the dump and 0.6% of bytes (ξ² as in Theorem 3.6.3, §5.5).

*Status and sources.* B₀ and the sign code: DESIGN-CLAIMS C3a.1; B₁ and the high-rate condition: C3a.2; both recomputed
by the referee §2. The first level's margin: the referee §2, its error E1, correcting C3a.2. The frontier: C3b.3,
`c3b_g12_c8_ideal.log`, `c3b_g12_c8_built.log`; the wider search: the referee §3, §3a; group 6: `c3_tables.log`,
`c3b_g6_c8_*.log`, `c3c_g6_c8.log`; c = 4: C3b.4 item 2 with the referee's "at most", and item 4 for the approximate
mode; the narrowing ratios: C3b.3, C3b.4. In time: C5.3 item 3; the referee §4.2. Under R8: the referee §4.4, restating
C5.4. The measurements below: `research/eps0-deterministic/REPORT.md` and `research/handover/REPORT.md`, from
27 November 2026, after the pass; no referee has read them.

*As built.* The study binary of those reports allows deterministic levels past 32 B: the integer kernel decides those
that end within its 16-bit sums, at most 32 B in (`Meta2::nint`, `crates/liminal/src/v2/mod.rs`), and later ones take
the float path that the randomised levels use. Its plan switch `norand` (`Plan::rand`, `crates/liminal/src/v2/q.rs`)
reads no randomised level and decides what the deterministic levels leave from full vectors.

*Measured* [measured]. On the 1M index the rotated levels win in bytes from 16 B on, far beyond the deterministic code
continued; in time a hand-over earlier than 32 B gains nothing measurable on the machine used. The setting of both
items: the 1M BioCLIP-2 set (999,000 rows, dual basis from the data alone), 20 held-out item queries and 20 OOD queries
(text prompts against image embeddings), unfiltered threshold queries at six answer sizes, one thread on a 4-core
AVX-512 VM, all variants from one fit, one binary and one process; bytes are per item of N and include full vectors.

- **No rotated level (ε = 0).** Deterministic levels at 16, 32, 56, 96, 160 and 256 B (the built code continued: the
  greedy allocation and a 4-bit norm code per level, no stored scalar), against the build (deterministic at 16 and
  32 B, rotated at 56, 96, 160 and 256 B). The ε = 0 index takes 1.11–1.22 times the build's time at 0.01% answers,
  1.11–1.74 at answers of 1% or less and 2.0–2.3 at 10–75%; it reads 1.3–3.9 times the bytes and 6–21 times the full vectors, and at
  50–75% answers it takes the time of a plain f16 scan of every row (173–191 ms against 178–190 ms). Its code bytes
  alone are 1.06–1.41 times the build's: most of the cost is rows its deep levels leave to their full vectors. Of the
  rows entering the level at 56 B, which are the same in both, the rotated level decides 1.25–2 times as many as the
  deterministic one, reading 29.5 B of code and scalars per entrant against 24.5 B. Verify at 50k (400 queries) and at
  1M (40 queries, 1.11·10⁹ interval checks) found no wrong row and no violated bound
  (`research/eps0-deterministic/run_e2e.sh`; `results/e2e2_mix_det_norand.csv`, `results/e2e2_scan.csv`).
- **The hand-over at 16 and 24 B.** H16: deterministic at 16 B, rotated at 32, 56, 96, 160 and 256 B (L = 5, with the
  four-block layout certified at the new budget, 7.988 against 7.963). H24: deterministic at 16 and 24 B, the four
  rotated levels of the build, the first coding 32 B. Over three interleaved runs H16 reads 0.940–0.991 of the build's
  bytes in all 12 cells, and H24 0.976–1.044. Their times are 0.90–1.12 of the build's (medians of three), inside the
  runs' own spread (0.81–1.33 per run). The rotated level at 32 B decides 1.1–1.6 times as many of its entrants as the
  deterministic level there, at about 22 B per entrant against 16.5 B. The hand-over at 24 B that keeps the build's
  level boundaries is degenerate: the rate design codes nothing at its 8-byte rotated level
  (`research/handover/summarise.py`; `results/e2e2_ho_*.csv`).

These refute in direction, for bytes, the built-curve hand-over of 32 to 40 B above, and agree with the ideal-curve
one (at most 16 B); the deterministic factor held at 1.19 (§5.1, omission 2) is the likely cause. They do not test the
first level's margin itself, because they count decisions at unequal stored bytes, not half-widths (Editor's
query 5). In time the hand-over stays undecided, as the model left it.

### 5.3 The rate–margin law for bytes read

How many bytes must a row read? As many as it takes for a level's half-width, in units of the row's own scale, to fall
below the row's margin. A dump of the 50k index confirms this per query, and shows the model's inputs wrong in two
places.

**The law** [model]. Row i has margin |s_i − t|, a scale η_i and normalised margin ũ_i = |s_i − t|/η_i. Write w̃_ℓ for
level ℓ's half-width over η_i, w̄_ℓ for the geometric mean of w̃_ℓ over the level's entrants, and c_e for the ratio of a
level's half-width to the sd of its estimate's error (c at a randomised level, about √n_eff at a deterministic one).

1. *Per row.* A row is decided at the first level whose half-width is below its margin, up to the error of the estimate:
   it survives a level of normalised width w̃ exactly when |ũ_i + (w̃/c_e)·Z| ≤ w̃, with Z the standardised error. So
   the bytes a row reads are a function of ũ_i and the estimate's error, a staircase that steps at the level widths
   (chapter 4's figure 4.1, bottom, in these units).
2. *Per query.* bytes = Σ_ℓ b_ℓ·#{i : ũ_i < w̃_(ℓ−1)}, which is Lemma 4.3.1's shell count with the margin measured in
   units of each row's own scale.
3. *Local form.* With n_⋆(ũ), the dimension in play, defined as the bits that halve the width along the frontier at
   normalised margin ũ, dB*/d log₂(1/ũ) = n_⋆(ũ), so the bits per row are ∫₀¹ n_⋆(ũ)·Pr[ũ_i < ũ] d log₂(1/ũ), with i
   a random row: each halving of the width costs n_⋆ bits for every row still inside the shell of that width. At an
   optimum n_⋆ = Σ_j n_j cos²φ_j for a rotated layout and W_T/λ_w for a deterministic one, and this identity, evaluated
   numerically, holds along the computed frontier to within 4% from 24 to 256 B [model].
4. *Corrected.* Query type enters through ũ and through the class's own level widths w̄_ℓ, not through ũ alone. Within
   a class the answer size enters only through ũ, and the visible set is untested [measured].

On the model's frontier (group 12, c = 8, ideal curves) a row at a tenth of its zero-bit bound needs at most about 56 B
(the frontier is at 0.102 there), one at a hundredth at most about 215 B, and each further halving tends to n bits
(96 B), so the law is not a power law [model]. The deterministic floor alone needs about 96 B at a tenth [model].

**The test** (Measured). On the dump the law predicts each query's bytes of the randomised levels and full vectors to
within 5% rms. The dump has no record below 56 B, so the hand-over, the deterministic staircase and a query's absolute
bytes are out of its reach.

**Where the model's inputs are wrong** (Measured). DESIGN-CLAIMS C4.2 evaluated the law with Gaussian scores and one
scale per group, and under-predicted in-distribution queries at large answers by a factor of 2. That is the model's
error, not the index's: given each row's margin and scale, the index's randomised levels read what the law says. Its
**Gaussian margins** are wrong by a factor 1.68 at item 50%, a term specific to in-distribution queries at large
answers, whose scores are denser near the median threshold than a Gaussian's. Its **scale η** is wrong by a factor 1.28
in bytes, a term common to both classes; and for in-distribution queries η_i falls with the answer size, which refutes
in direction the cause C4.2 had suggested. If both terms carried to 1M, the model's 131.7 B at item 50% would become
131.7 × 1.68 × 1.24 = 274 B against the 276.2 B measured there; that is arithmetic on two factors, not a measurement
[model; the second factor is not the scale term's 1.28 (Editor's query 6)].

DESIGN-CLAIMS C4.3 splits the model's bytes into floor, level spacing, layout, code distance, and scalars and key. That
is a split of the model's bytes, not of what the index reads, and its "code distance" column understates the first
level, whose block is nested (§5.1). The code distance is a distance to the sphere bound and not a recoverable
saving: the codes track estimates that the best code that stays table-decodable would save about 3% of bytes at large
answers [model].

*Status and sources.* The law, items 1 to 3: DESIGN-CLAIMS C4.1, the algebra checked by the referee §5; the identity
for n_⋆: C3b.1 item 4 and C3b.3 item 6, checked by the referee §3. Item 4: RESULTS §2 and the referee §5, replacing
C4.1 item 4. The frontier figures: C4.1; the referee §3 and §5 make them upper bounds and find 217 B by interpolation.
The dump tests the law with η_i the blockwise Cauchy–Schwarz bound after the 32-byte prefix, not in the zero-bit
normalisation of the frontier (the referee §5; Editor's query 2); its limits: RESULTS §5, DESIGN-CLAIMS C4.4. The wrong
inputs: RESULTS §3.2, the referee §5; the carry to 1M: RESULTS §5. C4.3: the referee §5 and §7. The 3%: an estimate in
`codes/REPORT.md`, "What it would be worth"; the referee §6 item 7.

*Measured* [measured]. The law predicts each query's randomised bytes on the dump, and the model's misses come from two
of its inputs.

- *The dump* (RESULTS §1, §2). 9,736,897 index-plan records from 10 item queries (held out) and 10 OOD queries (text
  prompts) at seven answer sizes (0.01% to 75%) over 49,500 BioCLIP-2 rows (n = 768); scripts `c4_dump_test.py`,
  `c4_dump_test_replay.py`, `t2_criteria.py` and `t5.py`. Recorded at the constant 9.33; smaller constants are replays
  in which a record counts only if its row survived every earlier level (without the replay test T3, below, reads 0.957
  at today's constants, with it 1.000). The verdicts are the same at every constant tested.
  - The sd of ln w̃ is 0.061 to 0.146 in every (class, level) cell, against a refutation threshold of 0.3.
  - The half-survival point is at 0.990 to 1.005 of w̄_ℓ in all 24 cells, and the 10–90 span is 0.67 to 1.13 of the
    predicted one.
  - **Test T3, bytes per query.** Predicted over actual bytes of the randomised levels and full vectors is 1.001 pooled
    at 9.33 and at 8, and 1.000 at 6.724/7.639; the rms relative error per (query, size) is 0.049 to 0.051, the worst
    0.17 to 0.18 at item 0.01%, where the answer is 5 rows. T3 uses each class's own w̄_ℓ.
  - Item and OOD survival differ by up to 28, 14, 20 and 40 points at the same ũ at the four levels (at
    9.33; 27, 12, 19 and 35 at 6.724/7.639), because OOD queries' w̄_ℓ is 5% to 19% larger; with ũ divided by each
    class's w̄_ℓ they agree within 2.4 to 6.1 points.
  - **Test T5, bits per halving.** The bits added per halving of w̄_ℓ are 0.92 to 1.23 of Σ_j n_j cos²φ_j at the level
    entered (at 9.33 and 8), and the one step below 1 is within the scalars' share of that step.
  - The estimate's error costs nothing net: decided on true margins with the same half-widths the law reads 238.0 B
    per row of N at item 50% (c = 8) and the index 237.9 (RESULTS §3.1).
- *The chain of substitutions* (RESULTS §3.2, `step3.py`, `chain_table.py`, `step3_c8.log`, `chain_table.log`, 50k
  dump, c = 8). From the model (130.8 B per row of N at item 50%) to the index (272.0 B), one input changes at a
  time, so the factors multiply to the whole:

  | Cell | Model | Index | Factor | Margins | Deterministic levels | Scale η | Normalised widths | Estimate |
  |---|---|---|---|---|---|---|---|---|
  | item 10% | 67.5 | 69.6 | 1.03 | 0.69 | 1.27 | 1.27 | 0.92 | 1.00 |
  | item 50% | 130.8 | 272.0 | 2.08 | 1.68 | 1.035 | 1.28 | 0.935 | 1.000 |
  | OOD 50% | 297.6 | 398.2 | 1.34 | 1.10 | 1.01 | 1.17 | 1.03 | 1.00 |

  The index's normalised widths are 0.81 to 1.03 of the model's built schedule. Item queries' scores are 1.5 to 2.1
  times as dense within 0.0025 to 0.04 of the median threshold as a Gaussian of the same sd. Each entrant's scale after
  the prefix averages 0.0796 at item 50% against the model's equivalent 0.0524, 1.52 times, which makes the absolute
  half-widths 1.23 to 1.59 times the model's. The scale term is 1.16 to 1.23 for OOD queries, where the scale factor
  1.742 fitted in DESIGN-CLAIMS C4.2 (the source's κ) had absorbed it at 1M. For item queries η_i is 0.103 at
  0.01% and 0.080 at 30% to 75%. The dump holds only the product Σ_j ‖y_j‖‖Δ_j‖, so the η term cannot be split between
  the offset, the residual and the 50k index's three-group basis.

### 5.4 The price of a stored scalar

A coded block's scalars take few bytes, but each rise must be read and decoded. Priced in bytes they are cheap; priced
in time they are not.

**In bytes.** One (row, coded block, rise) costs 1 to 1.5 B (κ at 4 or 8 bits and tan φ at 4 bits), and each block
costs 1 B of ‖y‖ once (Measured). That is about 1% of what a row reaching 256 B stores, and the scalars are 4% to 5% of
what a query reads at item 50% (about 14 of 301 B), on the measured sizes [model].

**In time.** The randomised scalars' decode is 4.5% to 12.4% of a query's profiled time at 1M (Measured). Turning that
phase into a cost per rise needs the number of rises decoded, which the profile does not print. Inferring it from the
shares entering each level gives 5.4 to 6.0 rises per row of N at item 50%, and so **about 1.4 to 2.8 ns per (row, coded
block, rise)** for the decode alone [model: a measured phase over inferred counts]. **This figure is uncertain by a
factor of 2 and biased high**: the entering shares come from the final build (constants 6.931/7.963) and the phases from
the earlier p2c build of `research/native-prototype/REPORT_BOUNDS.md` (7.413/9.086), which sends more rows deeper, so
the inferred count is low and the time per rise high. The dump test's count of rises agrees with the inferred count, on
a different index (Measured). The all-in figure, 3 to 10 ns per extra (row, coded block) at the first level, rests on
one sentence that names no cell or build, about a trial that changed every level's rates as well as the number of
blocks, so it is uncertain by a factor 3.3 and confounded.

For scale, from measured phases over inferred counts at item 50% [model]: τ_byte, the time to decode one byte of code
per row, is about 0.133 ns; τ_lvl, the time of entering one level per row, about 3.2 ns (2.4 to 3.6 ns depending on
which phases are counted); and a full vector about 104 ns. So one block-rise costs 1 to 1.5 B but as much time as
decoding 11 to 21 B of code at the decode-alone figure. By 256 B a row has paid 11 block-rises, 15 to 110 ns, against
about 34 ns to decode its 253 B of code [model]. The direction this points is fewer rises per row, not more blocks per
level. The constant is a second cost of a coded block: a level that codes a second block moves from 6.931 to 7.963 and
pays 15% on its whole random term [computed].

**The design rule that follows.** A proposal that changes the codes or the schedule is costed twice: in bytes, and in
time per stored scalar read and decoded, with each (row, coded block, rise) and each level entered counted. The
analyses of DESIGN-CLAIMS C3 and C4 counted the first and not the second, and the conclusions that changed are listed in
§5.6. This is a rule of method; no status tag applies.

*Status and sources.* The byte shares, the inferred count, τ_byte, τ_lvl, the full vector and the constants:
DESIGN-CLAIMS C5.1; the factor of 2 and the bias: the referee §4.1, with the entering shares from design/system.md §4.1
and the phases from `bd_p2c.out` (Editor's query 24 of chapter 4). The all-in figure:
`research/native-prototype/REPORT_BOUNDS.md` Part 2 ("8–24% slower at 1M"), as read in C5.1; the factor 3.3: the referee
§4.1. The 11 block-rises: C5.5, entered by the referee §7. The design rule: C5 and the measurements below (Editor's
query 1).

*Measured* [measured]. The scalars are a few per cent of the bytes and up to an eighth of the time.

- The stored bytes per row, cumulative by level with the key, are 6.5, 11.0, 15.5, 20.0, 28.5, 37.0, 66.5, 106.9, 176.8
  and 276.3, and a row entering the first randomised level reads 29.5 B (`bd_p2c.out` build line and design/system.md
  §2.1, §5, as read in DESIGN-CLAIMS C5.1; checked by the referee §4.1).
- The profiled phases (design/system.md §4.2 = `bd_p2c.out`, 999,000 BioCLIP-2 rows, one thread; item queries (held
  out) and OOD queries (text prompts), as in the timed cost of chapter 4, §4.4):

  | ms per query at 1M | Item 1% | Item 50% | OOD 1% | OOD 50% |
  |---|---|---|---|---|
  | Level decode | 1.24 | 18.23 | 7.36 | 19.55 |
  | Bounds and decisions | 1.19 | 21.23 | 8.23 | 22.66 |
  | of which the randomised scalars' decode | 0.58 | 10.78 | 4.20 | 11.61 |
  | Re-pack and compaction | 1.66 | 9.14 | 7.97 | 8.90 |
  | Full vectors | 0.86 | 10.90 | 1.11 | 13.54 |
  | Profiled wall | 12.79 | 87.69 | 47.97 | 93.34 |
  | Scalars' decode, share of the wall | 4.5% | 12.3% | 8.8% | 12.4% |

- The dump test counts 5.60 rises per row of N at item 50% (5.73 at c = 8) (RESULTS §4).

### 5.5 The first randomised level with the scalars charged

Should the first randomised level code more than one block? Recomputed with the scalars charged, by a cost formula, in
the layout programme and under chapter 3's several-block interval, the answer is at most one block in time and a
near-tie in bytes.

**The cost of one more coded block** [model]. A narrower first level changes one count, the share of rows entering
96 B, because a row enters a later level when its margin is inside the previous level's width and the later widths do
not move. Write e_56 and e_96 for the shares of N entering the levels at 56 B and at 96 B of code, and τ_rise for the
time of one (row, coded block, rise). Per row of N, with J blocks coded at 56 B in place of one,

    Δtime = e_56·(J − 1)·τ_rise − Δe_96·(τ_lvl + 36·τ_byte + 3·τ_rise),
    Δbytes = e_56·(J − 1)·1.5 − Δe_96·(36 + 4.5),

with Δe_96 the fall in the share entering 96 B. On the margins of DESIGN-CLAIMS C4.2, coding three or four blocks would
save time only below 0.3 to 1.1 ns a block-rise, under the decode-alone figure, because every entrant pays for the extra
blocks and only the fraction then decided is saved. Two blocks at free rates is the one alternative near the margin,
paying below 1.5 to 3.3 ns at 1% answers and 0.7 to 1.5 ns at 50%. In bytes two or three blocks at free rates save 0.2
to 2.9 B per row of N. The model over-predicts what a narrower first level gains: it gives a fall of 6% to 26% in the
rows entering 96 B where the native trial of three coded blocks at 56 B measured 2% [model]. The likely cause is the
model's block norms after the prefix, since the index's block 0 is about 1.5 times heavier [model].

**The layout programme with a charge per coded block** [model]. The programme of §5.1 at the built level's budget
(56 B of code), group 12, built curves, with b_blk bytes charged per coded block, and the exact one-block constant for
one block (6.931 at d_T = 95) and 7.963 for two or more (certified for the built layout only, an estimate for the
others). In time, b_blk = τ_rise/τ_byte turns the time objective into bytes of decode. Half-width h/F:

| b_blk | None | One block | Two | Three | Four | Best |
|---|---|---|---|---|---|---|
| 1.0 B | 0.2106 | 0.1755 | 0.1720 | 0.1651 | 0.1661 | three, −5.9% |
| 1.5 B | 0.2089 | 0.1755 | 0.1740 | 0.1691 | 0.1720 | three, −3.6% |
| 2.0 B | 0.2073 | 0.1755 | 0.1760 | 0.1728 | 0.1787 | three, −1.5% |
| 2.5 B | 0.2056 | 0.1755 | 0.1780 | 0.1769 | 0.1853 | one, by 0.8% |
| 11 (1.4 ns) | 0.180 | 0.1755 | 0.218 | 0.283 | 0.411 | one |
| 14 (1.9 ns) | 0.172 | 0.1755 | 0.235 | 0.343 | 0.645 | none |
| 23 (3 ns) | 0.151 | 0.1755 | 0.299 | 0.716 | | none |

Two readings, as the referee corrected them (one block against none in time is undecided, §5.2):

1. **In time, at most one coded block at the first randomised level.** From b_blk ≈ 10.5 (1.4 ns) on, two blocks are at
   least 24% wider than one (0.218 against 0.1755 at 11), and the native trial lost on time. This holds over the whole
   range 1.4 to 10 ns.
2. **In bytes, a near-tie.** One block wins above about 2.3 B per coded block and three blocks below it. The index
   stores ‖y_j‖ for every block whether coded or not, so the marginal stored cost of one more coded block is κ and tan φ
   only, 1 to 1.5 B, at which three blocks win by 3.6% to 5.9% (the referee's "4 to 6%"; Editor's query 4) in the
   model. Every margin here is a few percent, below the model's known errors.

The later levels are not affected in the same way. Charged 2.5 B per coded block in stored bytes, at the budgets of
104.9, 174.8 and 274.3 B, the programme codes three, four and two blocks (0.0726, 0.0282 and 0.0100 of F), so charging
the scalars in bytes does not reduce the number of blocks there [model].

**Several blocks under Theorem 3.6.3** [model]. Chapter 3's Theorem 3.6.3 is a several-block interval ([proved, refereed]
there): at Ê = 0 its half-width is c·sd/√(1 + ξ²), with one pooled ξ² = c²/Θ and Θ = Σ_j d_j/tan²φ_j. Θ is dominated by
the finest-coded block, so the shrink is small. The referee recomputed the first-level alternatives with it, in
DESIGN-CLAIMS C5.4's model, against the built level under Theorem 3.6.2 at Ê = 0 (0.2394·F):

| First level | ξ² | h/F | Against built | Saves time below (four cells) | Bytes per row of N (item 1%, item 50%, OOD 1%, OOD 50%) |
|---|---|---|---|---|---|
| Three blocks at 1, ½, ⅛ bit | 0.27 | 0.1825 | −23.8% | 0.5 to 1.5 ns | −0.3, −2.0, −3.3, −1.1 |
| Four blocks at ½, ½, ⅛, ⅛ | 0.43 | 0.1981 | −17.3% | 0.2 to 0.6 ns | −0.1, −0.2, −1.3, +1.5 |
| Two blocks at 0.93, 0.80 (free) | 0.23 | 0.1856 | −22.5% | 1.1 to 5.8 ns | −0.4, −2.6, −3.7, −2.2 |
| Two blocks at 1, ½ (menu) | 0.29 | 0.2138 | −10.7% | 0.4 to 1.4 ns | −0.1, −0.8, −1.5, −0.1 |

Three blocks are about 24% narrower in the model, but they save time only below 0.5 to 1.5 ns a block-rise, which is
under the decode-alone 1.4 to 2.8 ns in every cell but OOD 1%. Two blocks at about 1 and ¾ bit at free rates remain the
one multi-block first level that could pay in time, more at 1% answers than at 50%. All of these figures carry the two
cautions above: the model's first-level block is too good in tan φ (§5.1, omission 1), and its gain over-predicts the
trial's.

*Status and sources.* The cost formula: DESIGN-CLAIMS C5.2, `c5a.py`, `c5a.log`; the over-prediction: C5.2 item 4,
kept by the referee §4.1; its likely cause: C5.2 item 4 and C3 (c) item 4. The programme: C5.3, `c5b.py`, `c5b.log`;
the rows at 1 and 2 B are the referee's rerun of the same code, `referee/rd_c5b_s.py`, `rd_c5b_s.log`; the
readings: the referee §4.2, replacing C5.3 item 1; the later levels: C5.3 item 4. Several blocks: the referee §4.4,
`referee/rd_c5c_r8.py`, `rd_c5c_r8.log`; these figures replace C5.4's two brackets, an unproved per-block approximation
and a sketch, neither of which enters.

### 5.6 What survives as a candidate, and what is withdrawn

With the scalars charged, one change to the first randomised level survives as a candidate, a measured cap bounds what
any change could save, and the earlier recommendation to code every block is withdrawn.

**The candidate: one wider block at the same 24 B** [model]. Keep the 256-bit prefix and the 24 B of code, and widen
block 0: 192 positions at 1 bit give 0.194·F (−19% against the built level's 0.2405·F under the plain rule), 224
positions at 0.86 bit 0.192 (−20%), and 256 at ¾ bit 0.192. With the norms rescaled so that block 0 holds 48% of the sum
after the prefix, as the dump's level-0 means suggest (the model has 38%), the three give −14%, −14% and −13%. Under
Theorem 3.6.2 at Ê = 0 the first and last give −22% and −26%, and −17% and −19% with the dump-like norms. The candidate
has one block-rise, the same code bytes and the same scalars as the built level, so it survives the scalars. Its source
expects a few percent rather than 14, for the reason of §5.5. Two later facts pull in opposite directions. Nesting
favours it: in a 1-2-3-4 schedule the 1-bit first rise has no nesting loss, while the built 2-bit rise carries 1.157.
The dump caps it: **any change to the first randomised level can save at most 31.5 B per row of N, 13% of the randomised
bytes, at item 50%** (Measured). The test that would decide the candidate must rest on exact entrant counts multiplied
by per-unit costs from the phases, because its predicted time gain at item 50% is about 1 ns per row (1.3% of the query)
against ±5% timing noise [model].

**Withdrawn: coding every block at the 56-byte level**, as DESIGN-CLAIMS C3 (c) item 1 recommended. It loses on time at
every block-rise cost the sources allow (§5.5), and the native trial of three coded blocks at 56 B (`--design-exact`)
cut the rows entering 96 B by 2% and was 8% to 24% slower at 1M (Measured). Chapter 8, §8.7 gives the case, with the
codes track's verdict.

Other conclusions of DESIGN-CLAIMS C3 and C4 that the scalars change [model]:

- The ideal optimum codes every coordinate from the first rotated bit only if scalars are free; at 2.5 B per coded
  block it codes one block at the first level, and in time one or none.
- The scalars are 5% to 25% of the model's bytes, but 8% to 52% of the per-row time, depending on the cell and on
  τ_rise.
- More levels lower the spacing loss in bytes; in time each level entered costs about 3.2 ns per entrant and its rises,
  and it is the largest component in every cell only for τ_rise ≤ 3 ns. Going from 14 levels to 4 was measured faster at
  every cell for 3% to 11% more bytes (Measured).
- For an interval narrower than the plain rule, implement R8 (chapter 3's Theorems 3.6.2 and 3.6.3). The confidence
  track's claim A4, a one-block shrunk-centre interval (chapter 8, §8.7), is not on its own a better one-sided bound,
  because its upper end can lie above the plain one.

*Status and sources.* The candidate: DESIGN-CLAIMS C5.3 item 2, `c5e.py`, `c5e.log`, C5.7 V1; under Theorem 3.6.2, the
referee §4.4; the two later facts, the referee §6 item 6, with the nesting 1.157 from `codes/REPORT.md`. The time test:
C5.7. The withdrawal: C3 (c) item 1; the codes track's verdict, the referee §6 item 1. The other conclusions: C5.6,
with the referee §4.1 and §7; τ_rise ≤ 3 ns: the referee §4.1, its error E4; R8 and A4: the referee §4.4 and §6 item 5.

*Measured* [measured]. The dump caps any change to the first randomised level, and the native trial of more blocks there
was slower.

- At 56 B the uncoded blocks' Cauchy–Schwarz term is 76% of the mean half-width over entrants for item queries
  and 81% for OOD ones (79% and 84% at 6.724/7.639), where the model has 84%. Setting that term to zero cuts
  the randomised bytes at item 50% from 238.0 to 206.5 B per row of N (RESULTS §3.3 and §4, `step3.py`,
  `step3_levels.py`, 50k dump, c = 8).
- The native trial of three coded blocks at 56 B: `research/native-prototype/REPORT_BOUNDS.md` Part 2, one sentence, as
  read in DESIGN-CLAIMS C5.1. The codes track: nested, table-decodable codes keep 6% to 8%, the one-rate gains do not
  survive nesting, and a one-rate sub-bit code applies only to a block whose last rise is its only rise, which no block
  at 56 B is (`codes/REPORT.md`; the referee §6 item 1). Going from 14 levels to 4:
  `research/native-prototype/REPORT_RAND.md`, as read in DESIGN-CLAIMS C5.5.

### Open

- **The cost of a block-rise, measured**: one build printing block-rises decoded and entrants per level beside its
  phases (DESIGN-CLAIMS C5.7 item 4; the referee §4.1); one block or none at the first level waits on it (§5.2).
- **A native test of the 56-byte level**: one index, queries and binary for V0 as built, V1 one wider block at the same
  24 B, V2 two blocks and V3 the `--design-exact` layout, with exact entrant counts, half-widths from a verify dump,
  bytes split into code, scalars and full vectors, and time by phase. The model is believed only if the count entering
  96 B alone moves, within a factor 1.5 of the prediction from the measured block norms, and the time difference matches
  §5.5's formula; the earlier trial fails the second test (DESIGN-CLAIMS C5.7).
- **The hand-over and the deterministic staircase on data**: the hand-over is measured end to end at 16, 24 and 32 B
  and without rotated levels (§5.2, Measured); owed are hand-overs below 16 B, the time on a quiet machine, and a dump
  extended below 56 B for the deterministic staircase (RESULTS §5; DESIGN-CLAIMS C4.4).
- **The rate–margin law under a visible set and in the zero-bit normalisation**: untested (the referee §5).
- **The two wrong inputs at 1M**: whether ×1.68 and ×1.28 carry to the 1M index, what the scale term is made of, and why
  the 1M index reads 133.2 B at item 10% where the 50k index reads 69.6 B and the model 67.5 (RESULTS §3.2, §5).
- **A lower bound on h*(B) over all layouts**: none found; a continuous relaxation does not give one (DESIGN-CLAIMS,
  "What failed"; the referee §3).
- **The built rates at 96 and 160 B**: blocks 0 and 1 carry about twice block 2's variance per unit of n_j cos²φ_j at
  96 B, and block 0 about twice at 160 B, indicative of a misallocation and not a finding (the referee §4.3).

### Editor's queries

1. **Tags in this chapter.** DESIGN-CLAIMS labels the time per block-rise, the all-in cost, the per-level and per-byte
   times, the 11 block-rises by 256 B, the codes track's 3%, the "one or none" comparison in time (C5.3 item 3) and the
   deterministic factor's ramp (C3b.2) [estimate], which is not a tag of these notes. They enter as [model], each with
   what it rests on (a measured phase over inferred counts), which is not an upgrade. The design rule of §5.4 is a
   rule of method and carries no status tag; the PI may wish to state where such rules belong. The referee's report
   verifies derivations and reruns but referees nothing as proved, so no statement of this chapter is
   [proved, refereed] apart from chapter 3's Theorems 3.6.2 and 3.6.3, which it quotes.
2. **Two normalisations of η_i.** The law's frontier table (§5.3) is in units of the zero-bit Cauchy–Schwarz bound;
   the dump test measures η_i as Σ_j ‖y_j‖‖Δ_j‖ after the 32-byte prefix. The dump therefore confirms the law in the
   second normalisation, and the frontier table is untested (the referee §5). The two are not converted anywhere in
   the sources.
3. **Builds, constants and sizes in this chapter.** The model uses c = 8; the dump was recorded at 9.33 (build p1c, which
   predates the per-level exact constants) and replayed at 8 and at the 50k index's 6.724/7.639; the 1M index's
   constants are 6.931/7.963 and the profiled breakdown's build p2c used 7.413/9.086. The 50k build codes all four
   blocks from 96 B, the 1M build blocks 0–2 at 96 and 160 B, so its stored bytes differ (107.5 and 175.2 against 106.9
   and 176.8 B). DESIGN-CLAIMS C5.1 also corrected its own stored-bytes list for C3 (c) and C4 at four levels; the C4.2
   figures quoted in §5.3 used the older list, and the totals move by under 2%.
4. **"4 to 6%".** The referee states that three coded blocks win by 4 to 6% at 1 to 1.5 B per coded block; its own
   table gives 5.9% at 1 B and 3.6% at 1.5 B. §5.5 gives both.
5. **Where the source and the referee disagree on the first level.** DESIGN-CLAIMS C3a.2 puts the first randomised
   level 11% on the winning side of the high-rate margin at its own constant; the referee (E1) puts it 3% on the
   losing side with the nested code. §5.2 follows the referee, and gives the 11% only for a one-rate code. The
   measurements added to §5.2 on 27 November 2026 count decisions, not half-widths, and the two levels store different
   scalars, so they settle neither; they find the rotated level at 56 B deciding 1.25–2 times as many of the same
   entrants as a deterministic level of the same code bytes, which is the source's side.
6. **The second factor in "131.7 × 1.68 × 1.24".** RESULTS §5 carries "both terms", margins and η, to 1M as
   131.7 × 1.68 × 1.24 = 274 B, and the referee does not comment. The η term of RESULTS §3.2 is 1.28, not 1.24; the
   1.24 matches the product of the η, normalised-width and deterministic terms (1.28 × 0.935 × 1.035 = 1.239), which
   would make the sentence carry every non-margin term rather than η alone. The source does not say which it meant,
   so §5.3 quotes the arithmetic as written; the Open item on the two wrong inputs quotes ×1.28.

### Symbols

The symbols of chapter 0 apply. This chapter adds the following, each defined where it is first used, and gives the
source's letter where it differs; s_i and b_ℓ are chapter 4's.

| Symbol | Meaning |
|---|---|
| s_i | the score q·x_i of row i, as in chapter 4 |
| b_ℓ | bytes per row of level ℓ, as in chapter 4's Lemma 4.3.1 |
| T, n_T, d_T | a set of eigen-coordinates (those of chapter 0's γᵢ), its size, and d_T = n_T − 1 |
| F_T | Σ_{i∈T} √γᵢ, chapter 0's F restricted to T |
| W_T(H) | chapter 2's floor on the mean half-width of a sound certificate of T with H nats, Σ_{i∈T} min(√γᵢ, λ_w) with Σ_{i∈T} ln⁺(√γᵢ/λ_w) = H (Lemma 2.3.3, Theorem 2.3.6); always subscripted, unlike chapter 4's work W(N; k) (the source writes W_T and λ) |
| ω_T(H) | W_T(H)/F_T |
| h*(B) | the least half-width, as a share of F, over the layouts of §5.1 at B bits; B*(·) is its inverse |
| n_⋆(ũ) | the dimension in play: the bits that halve the width along the frontier at normalised margin ũ (the source writes k(u)) |
| η_i | always subscripted: row i's scale. In the law as stated it is the zero-bit Cauchy–Schwarz bound in the group's metric; in the dump test it is Σ_j ‖y_j‖‖Δ_j‖ over the four blocks after the 32-byte prefix (the sources write η; the unsubscripted η of chapter 4's Proposition 4.2.1 is unrelated) |
| ũ_i, w̃_ℓ, w̄_ℓ | row i's normalised margin \|s_i − t\|/η_i; level ℓ's half-width over η_i; the geometric mean of w̃_ℓ over a level's entrants (the sources write u_i, w and w̄; u is chapters 4 and 6's exponent of the approximate law) |
| c_e | the ratio of a level's half-width to the sd of its estimate's error: c at a randomised level, about √n_eff at a deterministic one |
| J | the number of coded blocks at a level |
| b_blk | the bytes charged per coded block in the layout programme (the source writes s) |
| τ_rise, τ_lvl, τ_byte | the time of one (row, coded block, rise), of entering one level per row, and of decoding one byte of code per row (the source writes τ, τ_0, τ_byte; chapter 0's τ_k is unrelated) |
| e_56, e_96 | the shares of N entering the levels at 56 B and at 96 B of code |
| D, H_D, H_j | in §5.1, the coordinates a layout certifies deterministically, the nats of deterministic code on D and the nats of prefix on block T_j (chapter 0's D, a level's weights, does not appear in this chapter) |
| R, R_j, t(R) | a rate in bits per position (of block T_j), and t(R) = 1/(4^R − 1), the cap bound on tan²φ at rate R (chapter 0's R_j, a rotation, appears only in the chapter's opening; the threshold t appears only in s_i − t) |
| ρ_c(R) | the built block code's tan φ over the sphere bound at one rate R; the subscript is a label, not a cluster index |
| B₀, B₁ | in §5.2, the bits at which a rotated block of T becomes narrower than its own zero-bit Cauchy–Schwarz bound, and than the same bits spent deterministically (the source writes B₀ and B*; B*(·) here is the inverse of h*) |
| Ê, ξ², Θ | chapter 3's estimate of Δ·r, and Theorem 3.6.3's ξ² = c²/Θ with Θ = Σ_j d_j/tan²φ_j |

### Concordance

The chapter was reordered and renumbered on 24 November 2026; files written before then use the old numbers. Until then
it was §4.9 of chapter 4, and its Editor's queries were chapter 4's queries 21, 22, 23, 25, 26 and 27; its Open list
is the last seven items of chapter 4's. It has no numbered results or figures. The Content column gives the old titles.

| Old | New | Content |
|---|---|---|
| §4.9 | chapter 5 | Spending a row's bytes: the hand-over, the rate–margin law and the price of a scalar (its opening opens the chapter) |
| §4.9.1 | §5.1 | The model |
| §4.9.2 | §5.2 | The hand-over from deterministic to randomised levels |
| §4.9.3 | §5.3 | The rate–margin law for bytes read |
| §4.9.4 | §5.4 | The price of a stored scalar |
| §4.9.5 | §5.5 | The first randomised level with the scalars charged |
| §4.9.6 | §5.6 | What survives as a candidate, and what is withdrawn |
| Editor's query 21 | Editor's query 1 | Tags in §4.9 |
| Editor's query 22 | Editor's query 2 | Two normalisations of η_i |
| Editor's query 23 | Editor's query 3 | Builds, constants and sizes in §4.9 |
| Editor's query 25 | Editor's query 4 | "4 to 6%" |
| Editor's query 26 | Editor's query 5 | Where the source and the referee disagree on the first level |
| Editor's query 27 | Editor's query 6 | The second factor in "131.7 × 1.68 × 1.24" |
