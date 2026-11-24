# 04. Deciding rows adaptively and collectively

Written 24 November 2026 for the idea-generating phase of the less-work effort. The lens: read fewer rows, and fewer
bytes of each, (a) by choosing what to read next for a row and when to stop, and (b) by deciding many rows from
shared information. Nothing here is refereed. Every statement carries a tag of `theory/README.md`; a proof written
here is [proved, unrefereed], and a number from a toy simulation is [model] with its script named in §8.

**How the parts fit.** Reading one row adaptively is three separate choices: which stored bits a level reads, in what
order, and when to stop. In a Gaussian model the last two are settled here: the best order is by information and is
the same for every row (Theorem 3.1), and the best stop is a threshold on the posterior chance, from which the built
rule is 5 to 9% away in bytes [model] (§3). So the reader's only large lever is the first choice, letting the query
pick the bits. That is Direction 1, and a paper of 17 October 2026 has its minimax form (§1.6). Deciding rows
collectively splits by mode. For certificates the chapters' floors already close it (§5). For the approximate mode it
is a budget of bits: an arrangement of a cluster's rows is worth at most log₂(n_c!)/n_c bits a row, and the 64-cell
split already measured spends 6 of the 9.5 (Direction 2). The leaves study of 24 November 2026
(`inputs/cluster-size-2026-11-24.md`, not checked by this track) found that 2,000-row leaves only tie in time with
plain 2,000-row clusters. The budget predicts that tie, and §2.0 says what is left of Direction 2 after it: a bound
and one cheap test, not a design.

| | Direction | Target statement | Prize | Cheapest test |
|---|---|---|---|---|
| 1 | Read where the query has energy | Lemma 1.1 (proved): the error law survives a query-chosen set of rotated coordinates, with tan²φ_S = (1 − E_S)/E_S; Propositions 1.2, 1.3: E_S follows a Lorenz curve, and the gain at high rate is the factor e^(−γ)/2 in variance; Conjecture 1.4: a δ-valid interval for coded coordinates | first randomised level: half-width −17 to −21% with what is proved, −55 to −59% under Conjecture 1.4 [model], capped at 13% of randomised bytes [measured]; first-level codes of the approximate mode: a guess of 0.5 to 0.7 of their bytes | from an existing dump, the Lorenz curve of each query's energy over the units of a level, in build order and in query order |
| 2 | The positional budget | Proposition 2.1 (proved from Corollary 2.2.3): an arrangement is worth ≤ log₂(n_c!)/n_c bits a row; Model 2.2: the rows a positional scheme must touch; Conjecture 2.3: the Gaussian leaf floor is extremal at equal bits | mostly negative knowledge: leaves and smaller clusters buy the same bits, and stored centres cannot pay below about 100-row cells; 2 to 3 times in rows is left in position beyond 64 cells [model], reachable only by a summary that costs like a row | whether a 16 to 20 B code of a 31-row cell's mean ranks cells, paired within one build |
| 3 | The reader's floor | Theorem 3.1 (proved): with equal costs, reading in decreasing information is optimal among all data-adaptive orders; Proposition 3.3: a bytes–margin floor | 5 to 9% of bytes [model]; closes the question | the Neyman–Pearson frontier on the per-row dumps against rule (6.7) |
| 4 | Floors for selective readers | Proposition 4.1 (proved): choices that depend on bits read but not on the query are worth nothing; Conjecture 4.2: the finite-rate curve D^ad(W, R) | none direct; decides how far Direction 1 can go | the simulation of §8 at aligned pairs, with a response-inverting decoder |

## 0. Setting, sources, local symbols

**Read.** `theory/README.md`, `00-notation.md`; chapter 1 §1.2, §1.7, §1.8; chapter 2 §2.5 to §2.7; chapter 3 §3.1,
§3.2, §3.19; chapter 4 §4.3, §4.4, §4.7; chapter 5 opening to §5.3 and §5.6; chapter 6 opening, §6.4, §6.8 to §6.18,
§6.19 to §6.27; chapter 7 §7.1, §7.3, §7.4; chapter 8 table, §8.1, §8.9; `related-work.md`;
`program/library/codes-and-search.md`; `program/STATE.md`; `proposals/00-headroom-audit.md` §1 to §3, whose byte
split I use for the prizes; and `inputs/cluster-size-2026-11-24.md` (the leaves study, on LAION 9.65M; its figures
are that session's and unchecked here), which arrived while this file was being written and is folded into §1.4,
§1.7, §2 and §6.

**The noise floor, for every bar below.** The leaves study finds that rows read vary 2 to 9% between k-means seeds,
and that three seeds and 1,000 queries resolve about 8 to 15%. The bars in this file are of two kinds. A **paired**
bar compares two readings of the same rows in one build with the same queries, so the partition does not enter; I
set those at 15% or more of the quantity, and they need one build. A bar that compares two partitions or two builds
is marked as needing three seeds and 1,000 queries, and is set at the 15% such a comparison resolves, or above.

**Web.** Three searches. They found one paper that bears directly on Direction 1 (§1.6), of which I read the first
14 pages.

**Local symbols** (also in the table at the end). For a randomised block j with rotation R_j (chapter 0, §0.5):
z = R_j y_j is the row's rotated block and û = R_j Δ_j/‖Δ_j‖ the query's rotated direction, a unit vector the reader
computes. For a set S of coordinates, E_S = Σ_{i∈S} û_i² is the **captured share** of the query's energy, and
tan φ_S = √((1 − E_S)/E_S). Ξ(f) is the limit of E_S for the fraction f of largest |û_i| (Proposition 1.2).
R_rd and R_st are bits read and bits stored per position. ι_i is the **information** of a unit of a level for this
query: the variance of the unread part of the score that reading the unit removes. U remains chapter 0's coordinate of
a uniform unit vector in ℝ^(d_j).

## 1. Direction 1: read where the query has energy

### 1.1 The idea

A level reads the same prefix of a row's stream for every query. But the unread part of a score is Σ_i Δ_i e_i, and a
coordinate where this query's offset is small contributes little, whatever the row holds. The stream already stores
more bits than a level reads, since later levels refine and extend the earlier ones. So let the query spend a level's
bytes on the coordinates where its own offset has energy.

Two facts make this precise. First, after a Haar rotation the query's energy over a block's coordinates has a
universal law: half of the coordinates hold 93% of the energy, and a quarter hold 72%, for every query and every
dataset (Proposition 1.2). Second, the choice does not spoil the error law of chapter 3. Lemma 3.2.1 conditions on the
row's rotated block. Condition instead on the query's rotated direction: the choice of coordinates is then fixed, and
what stays random is the row's direction about the query's axis (Lemma 1.1). The level's error scale becomes tan φ_S,
which the reader computes from û alone.

### 1.2 The mathematical target

**Setting.** One block j, the row's block y = y_j ≠ 0 and the query's block Δ_j ≠ 0 fixed, R = R_j Haar and independent
of both. Write Δ̂ = Δ_j/‖Δ_j‖, v = Δ̂·y (so Δ_j·y = ‖Δ_j‖·v), ϱ_⊥ = ‖y − vΔ̂‖ ≤ ‖y‖, n_j the block's positions and
d_j = n_j − 1. A **selection rule** is any measurable map from û to a set S(û) of coordinates with E_S > 0.

**Lemma 1.1** (selected coordinates of a rotated block). [proved, unrefereed] Let the reader read z_i exactly for
i ∈ S(û) and form T_S = (Σ_{i∈S} û_i z_i)/E_S. Then

    T_S − v = ϱ_⊥ · tan φ_S · U,        tan²φ_S = (1 − E_S)/E_S,

where, conditionally on û, U has the law of one coordinate of a uniform unit vector in ℝ^(d_j). In particular U is
independent of û, of S and of E_S. Blocks with separate rotations have independent U given their û.

*Proof.* If ϱ_⊥ = 0 then z = vû and T_S = v. Otherwise write y = vΔ̂ + ϱ_⊥·e with e a unit vector orthogonal to Δ̂, so
z = vû + ϱ_⊥·Re and Re ⟂ û. For any orthogonal O that fixes û, OR is Haar and sends Δ̂ to û, and it sends e to O(Re).
So, given û, the law of Re is invariant under every rotation of û^⊥: it is uniform on the unit sphere of û^⊥, of
dimension d_j. Let û_S be û with the coordinates outside S set to zero. Then Σ_{i∈S} û_i z_i = v·E_S + ϱ_⊥·(Re)·û_S,
and (Re)·û_S = (Re)·P(û_S) with P the projection on û^⊥. Now ‖P(û_S)‖² = E_S − E_S², and a uniform unit vector of
û^⊥ paired with a fixed vector of û^⊥ of norm a is a·U. Divide by E_S. For several blocks, the rotations are
independent. ∎

This is Lemma 3.2.1's argument with the roles of the row and the query exchanged. Four consequences.

- *The plain rule applies with a computed scale.* With a_j = ‖y_j‖·tan φ_S·‖Δ_j‖, the half-widths H_δ(a) of chapter 0
  are δ-valid for exact coordinates. The reader computes tan φ_S; the row supplies only ‖y_j‖, which the first
  randomised level already stores for every block.
- *A fixed set is the known case.* For a set of m coordinates chosen without the query, E_S concentrates at m/n_j and
  tan²φ_S = (n_j − m)/m. That is the estimator of ADSampling [cited, unchecked].
- *A sound version needs no law.* Δ̂·y = û·z, so |Δ̂·y − Σ_{i∈S} û_i z_i| ≤ √(1 − E_S)·√(‖y‖² − ‖z_S‖²) by
  Cauchy–Schwarz [proved, unrefereed]. Both factors are known after the read.
- *A neighbour's error is not larger than a typical row's.* The scale is ϱ_⊥ = ‖y‖·sin∠(Δ_j, y), which is smallest for
  the rows most aligned with the query. This is the reverse of §6.14's finding for the deterministic levels.

**Proposition 1.2** (the Lorenz limit). [proved, unrefereed] Let S take the ⌈f·n_j⌉ coordinates of largest |û_i|.
As n_j → ∞, almost surely

    E_S → Ξ(f) = 2·(z_f·φ(z_f) + Φ̄(z_f)),        with 2·Φ̄(z_f) = f,

φ the standard normal density. As f → 0, Ξ(f) = f·z_f²·(1 + o(1)) with z_f² ~ 2·ln(1/f), so the captured share is
about 2f·ln(1/f).

*Proof.* û has the law of g/‖g‖ with g standard Gaussian. Σ g_i²/n_j → 1, the empirical f-quantile of |g_i| tends to
z_f, and the trimmed mean of g_i² over |g_i| ≥ z_f tends to E[g²; |g| ≥ z_f] by the law of large numbers and
Glivenko–Cantelli. Integrating by parts, E[g²; |g| ≥ z] = 2(zφ(z) + Φ̄(z)). ∎

Ξ is the Lorenz curve of a χ²₁ variable, read from the top. Values [computed]: Ξ(1/8) = 0.49, Ξ(1/4) = 0.72,
Ξ(1/3) = 0.82, Ξ(1/2) = 0.93, Ξ(2/3) = 0.98. At n_j = 96 the mean of E_S is 0.719 at f = 1/4 with standard deviation
0.035, and at n_j = 288 it is 0.722 with 0.020 [model] (`lorenz.py`). So tan²φ_S is 1.06, 0.40 and 0.08 at f = 1/8,
1/4 and 1/2, against 7, 3 and 1 for a fixed set: 6.6 to 12 times less variance at the same coordinates read
[model: 30,000 Haar rotations at n = 64, a row at cosine 0.84 to the query; variance of the standardised error 0.999,
1.010, 0.998, tails as the law's] (`law.py`).

**Proposition 1.3** (the read-side geometric-mean gap). [proved, unrefereed, in the stated model] Let a level hold
coordinates i = 1..M, and suppose that reading coordinate i to depth b_i bits leaves the variance ι_i·4^(−b_i) of its
part of the unread score, with ι_i = Δ_i²·var_i for this query (var_i the coordinate's variance over rows) and
profile value ῑ_i = Q_i·var_i (Q_i the build's query profile, chapter 1 §1.2). Let both readers spend Σ b_i = M·R_rd
bits and let every b_i be positive. The build's depths minimise Σ ῑ_i·4^(−b_i); the query's depths minimise
Σ ι_i·4^(−b_i). Then

    (variance left by the query's depths) / (variance left by the build's depths) = GM(g²)/AM(g²),    g_i² = ι_i/ῑ_i,

the ratio of the geometric to the arithmetic mean of the query's whitened energies. If the g_i are independent
standard Gaussians, the ratio tends to e^(−γ)/2 = 0.2807 (γ Euler's constant): a factor 0.53 in width, or 0.92 bit
per coordinate.

*Proof.* A Lagrange multiplier gives the build b_i = ½·log₂(ῑ_i/θ₀) with θ₀ = GM(ῑ)·4^(−R_rd), so the query is left
Σ ι_i·θ₀/ῑ_i = θ₀·Σ g_i². The query's own depths leave M·θ with θ = GM(ι)·4^(−R_rd). The ratio is
M·GM(ι)/(GM(ῑ)·Σ g_i²) = GM(g²)/AM(g²). For χ²₁, E ln g² = ψ(½) + ln 2 = −γ − ln 2, with ψ the digamma function. ∎

Chapter 5 §5.2 found the same quantity on the data's side: a rotation loses a block's spread of amplitudes,
d_T·(GM/AM)² > c². Here the rotation makes a spread on the query's side, the same for every query, which only a reader
that chooses can collect. Without a rotation the proposition says what the gain is "as a function of how the query's
offset energy is spread over the basis": it is the GM/AM ratio of Δ_i²/Q_i, and it is larger for a query that departs
from the profile.

At low rates and with real scalar codes the gain is smaller [model] (`wf.py`, `quant.py`):

| Bits read per position, R_rd | ¼ | ½ | 1 | 2 | 3 |
|---|---|---|---|---|---|
| Ideal codes, variance ratio query order / fixed order (0.28 in the limit) | 0.60 | 0.50 | 0.40 | 0.33 | 0.30 |
| Lloyd–Max scalar code read in full, or on a fixed subset: normalised error | 5.5 | 2.2 | 0.58 | 0.133 | 0.036 |
| Largest \|û_i\| first, best of the schemes simulated | 1.21 | 0.57 | 0.23 | 0.057 | – |
| which reads | top ¼ at 1 bit | top ¼ at 2 bits | top ½ at 2 bits | top ⅔ at 3 bits | |
| Best full read of any R_rd-bit code, 1/(4^R_rd − 1) (§1.6) | 2.41 | 1.00 | 0.33 | 0.067 | 0.016 |

"Normalised error" is d_j·E(T − v)²/‖y‖², the tan²φ of chapter 3. The simulated rows are for pairs at cosine 0 to 0.3
with a linear decoder; the model [(1 − E_S) + tan²φ_b]/E_S, with tan²φ_b the scalar code's own value, matches them
within 5% at cosine 0. The unit matters: if the reader can only choose units of k coordinates, the top half of the units holds
0.93, 0.85, 0.76 and 0.69 of the energy for k = 1, 2, 4 and 8, and the high-rate gain falls from 0.92 bit to 0.42,
0.20 and 0.09 [model]. So the choice must be made per coordinate, or per pair.

**Conjecture 1.4** (a δ-valid interval for coded coordinates). [conjecture] Let the row store, for each rotated
coordinate, a nested uniform code with reconstruction ẑ_i at the depth read and |ẑ_i − z_i| ≤ χ, and let
T′_S = (Σ_{i∈S} û_i ẑ_i)/E_S. Then T′_S − v is the term of Lemma 1.1 plus (Σ_{i∈S} û_i(ẑ_i − z_i))/E_S, and,
conditionally on û, the second term is sub-Gaussian with variance proxy χ²/E_S·(1 + O(1/n_j)) about a mean bounded by
a radial term of the kind chapter 3 §3.2 repairs. So the level's half-width is c times the root of the two variances,
with no union over the sets S.

What is proved today is weaker: the second term is at most ‖ẑ_S − z_S‖/√E_S by Cauchy–Schwarz, so
(c·tan φ_S/√d_j + ε̄/√E_S)·‖y_j‖·‖Δ_j‖ is a δ-valid half-width for one block, for any ε̄ ≥ ‖ẑ_S − z_S‖/‖y_j‖ that the
reader holds: a stored norm, or √|S|·χ/‖y_j‖ for a bounded code [proved, unrefereed: Lemma 1.1 and Cauchy–Schwarz].
The gap between the two is the price of treating the coding error of the coordinates read as adversarial. The conjecture's missing steps are the dependence between the coordinates of a uniform vector, and the
mean of the coding error for a row aligned with the query.

**Why this would be new, and what is not.** The mechanism, and a minimax separation between readers that use the
query and readers that do not, are published (§1.6). Not found there or elsewhere: the law of Lemma 1.1 as a
certificate for one row; the closed forms Ξ and e^(−γ)/2 at the rates an index uses; the anisotropic statement of
Proposition 1.3; and any use in search. Query-ordered dimensions for exact search are old (BOND, PDX-BOND, §1.6), but
with deterministic remainders and no law for the gain.

### 1.3 Mechanism

- **First randomised level, exact modes.** Today that level codes block 0 at 2 bits and bounds blocks 1 to 3 by
  Cauchy–Schwarz, and the uncoded blocks' term is 76% of the mean half-width over entrants for item queries and 81%
  for OOD ones (chapter 5 §5.6) [measured]. A fixed subset of an uncoded block is worse than nothing, which is why it
  stays uncoded: at an eighth of the coordinates and 2 bits, tan²φ is 8. A query-chosen eighth has tan²φ near 1.3,
  below the break-even d_j/c² of chapter 5 §5.2 for every block (1.5 for block 0 at c = 8, 2.0 to 4.5 for the
  others). So the same 192 bits, spread over the largest |û_i| of all four blocks, replace three Cauchy–Schwarz terms
  by one term in quadrature.
- **Deeper randomised levels.** The same bytes buy a half-width 0.58 to 0.66 times today's at 1 to 2 bits a position
  [model], if Conjecture 1.4 holds.
- **First deterministic level, approximate mode.** The statistical spread of a partly read level is the root of
  Σ ι_i over the units not read. In query order that sum falls along the Lorenz curve of the ι_i. With a profile
  ῑ_i ∝ i^(−α), α from 0 to 1.5, reading a quarter of 256 units in query order leaves 0.37 to 0.52 of the energy that
  the build order leaves [model] (`wf.py`).
- **The neighbours' error, approximate mode.** §6.14 found that a neighbour's error at a deterministic level grows
  with its height, and chapter 8 item 8.9.6 keeps the coefficient κ_Δ on the height in both corrected rules, κ_Δ being
  the share of the query offset's weight that the level leaves out. Query order is the reading that makes κ_Δ small
  by construction: it is 1 − E_S. Whether the measured slope follows κ_Δ is not established (the model of 8.9.2 gave
  the direction and not the number), so this is a hypothesis to test, not a prize.

### 1.4 What the index would store and compute

- **Stored.** Nothing new if the bits the query may choose from are those of the stream's later levels: R_st of 2
  bits a position over 768 positions is 192 B, inside today's 256 B. The proved form of the interval wants 4 bits on
  the coordinates read, hence 384 B stored, 50% more than today.
- **Layout.** This is the cost. The gain needs a choice per coordinate, and a row's stream is read sequentially. A
  choice inside a row's own 256 B touches four cache lines where the 56 B prefix touches one. The layout that keeps
  reads sequential is coordinate-major inside a cluster: one lane per rotated coordinate and bit-plane, n_c bits long,
  rows in key order so that the sorted range of Lemma 1.7.4 is still one contiguous piece of every lane. That pays
  where most rows of a cluster are read (a first level in the approximate mode; OOD queries in the exact modes, where
  95% of rows enter the first level and 46% reach 56 B at a 1% answer, chapter 4 §4.4), and loses where few rows
  survive. It changes the on-disk format of the levels it touches.
- **Computed.** Per query and cluster, û per block (the rotation of Δ_j is already computed), a selection in O(n), and
  tables only for the chosen coordinates. No per-block scalars are decoded, which is what made coding every block at
  56 B slower (chapter 8 §8.7). The selection is a cost per cluster opened, of the order of one to three centre
  scores. It is not routing in the leaves study's sense, which is paid for every centre (14 to 34% of a query at
  9.65M with 2,000-row clusters), but it grows as clusters shrink: at 1,000 rows a cluster it is n operations
  against 1,000 rows' work, a few per cent, and it must be counted in any timing.
- **Build.** A transposition of existing codes. No new fit.

### 1.5 The prize

- **Exact modes, first randomised level.** In the plain-rule model, with block 0 holding 38% or 48% of the sum after
  the prefix as in chapter 5 §5.6 (the model reproduces the uncoded share: 84% and 78%), the same 192 bits give a
  half-width 17 to 21% narrower with the interval that is proved (4-bit depth on the coordinates read), and 55 to 59%
  narrower under Conjecture 1.4 (2 bits on block 0, 1 bit elsewhere) [model] (`level56.py`, `level56b.py`). For
  comparison the surviving candidate of §5.6, one wider block, gives 13 to 20%. **The measured cap applies**: any
  change to that level saves at most 31.5 B per row of N, 13% of the randomised bytes, at item 50% [measured].
- **Exact modes, deeper levels.** A guess: 15 to 25% of the randomised bytes, from a width factor near 0.6 and the
  rate–margin law's bits per halving (chapter 5 §5.3, test T5). Not computed.
- **Approximate mode.** The codes of the first levels are 75%, 26% and 23% of a query's bytes at recall 0.95 on glove,
  yahoo and LAION text (`00-headroom-audit.md` §1.3, from `hierarchy/layered.md` §5.2 [measured]). If query order
  reaches the same spread with 0.5 to 0.7 of the units, as the model with a decaying profile suggests, the prize is 7
  to 37% of the bytes. This is a guess: it rests on a profile nobody has measured for this purpose and on the layout.
- **Stored vectors.** Not a prize. A query-ordered partial read of the f16 vector decides most candidates after a
  tenth to a half of the coordinates [model], but the coordinates read are scattered over all 24 cache lines of the
  row, and a choice by line of 32 coordinates captures only 0.60 of the energy in half the lines.

### 1.6 Prior art, and the ruled-out chapter

- **Balasubramanian, Bhandari and Kasiviswanathan, "Query-Dependent Reading for Quantized Inner-Product Estimation: A
  Minimax Separation", arXiv:2610.24890, 17 October 2026** [cited: pages 1 to 14 read, that is the model, §4 and §5
  to Theorem 5.2; its §6 and appendices not read]. An encoder stores W·d bits about x in the unit ball; a reader probes R·d of them to estimate x·y; the risk is
  d times the worst-case mean-squared error. Its Theorem 4.1: a reader whose addresses do not depend on the query,
  even if they depend on bits already returned, is equivalent to reading an R·d-bit message in full. Its Theorem 4.3
  and Corollary 4.4: that risk tends to 1/(4^R − 1) whatever W is, which is chapter 5's sphere bound t(R). Its
  Theorem 5.1: a protocol on one-bit dithered Gaussian projections, with a pilot batch and one adaptive step, reaches
  (16 + o(1))/(R·log(W/R)) as W/R → ∞, refined to π/(4R·log(W/R)); the abstract states a lower bound
  (1 − o(1))/(2R·log(W/R)) for arbitrary encoders and fully branching readers when W/R → ∞ and R·log(W/R) → 0. So
  the idea of §1.1 and its minimax separation are theirs. What they leave: their regime is W/R → ∞ (the direct bound
  needs W/R ≥ π·e¹⁷), and their Figure 2 puts the numerical crossover with full reading at W/R ≈ 5.2 for R = ¼, with
  a risk near 2.8 at W/R = 4 and near 1.2 at W/R = 32 (read off the figure). The coordinate read of §1.2 gives 1.21
  at W/R = 4 for pairs that are not aligned [model], which is where an index's rows are; for aligned pairs a linear
  decoder is biased and theirs is not. They treat estimation only: no law for one row, no interval, no stop, no
  search. The log(W/R) of their rates is, in my reading, the 2f·ln(1/f) of Proposition 1.2 at small f.
- **BOND** (de Vries et al., SIGMOD 2002) reads dimensions in decreasing query value with deterministic remainders, and
  **PDX-BOND** (Kuffo, Krippner, Boncz, 2025; [9] of `related-work.md`) orders them by the query's distance from the
  dimension's mean, in a vertical layout, and reports that a query-aware order can lose to sequential access on some
  machines [cited, unchecked: a search summary of the paper]. These are the layout's precedent and its warning.
- **BanditMIPS** (Tiwari et al., arXiv:2212.07551) samples coordinates with probability ∝ q_j^(2β) [cited, unchecked:
  a search summary]. Sampling exact coordinates has error falling as m^(−½); a nested code read in query order falls
  as 2^(−R). The bandit formulations of the brief are dominated for stored codes for that reason.
- **Chapters.** Proposition 1.8.3 bounds the gain of a query's choice among A read sets by ν·√(2·λ_max(Σ_Q)·ln A).
  With A the subsets of a block, ln A is of order n and the bound exceeds the whole slack, so it does not constrain
  this direction; Proposition 1.2 is the exact gain for that family. A small number A of alternative stream orders, or
  rotations, is the other end: the captured share of a fixed prefix has standard deviation √(2f(1 − f)/n_j), so A
  orders gain about √(2·ln A) of that, 0.15 at n_j = 96, f = ¼ and A = 16, against the 0.47 of a choice per
  coordinate [model]. That design is not worth building.
- **Ruled out, and what differs.** §8.1 (block norms) tightened Cauchy–Schwarz with more stored norms and every block
  read; here nothing more is stored and less is read. §8.7 withdrew coding every block at 56 B because each coded
  block's scalars cost time and the low rates lost to the zero-bit bound; here no block scalar is decoded, and the low
  rate wins only because the coordinates are chosen. Chapter 6 §6.27 rejected a 4 or 8 byte first level in build
  order; query order is a different level at the same bytes, and must be tested against that result.

### 1.7 Cheapest falsification

No data is needed that the owner does not have, and no build. All three bars are paired within one build (§0), so
the 2 to 9% between seeds does not enter; a later claim in time would need three seeds and 1,000 queries.

1. *One hour.* From any dump with Δ_V per (query, cluster) and the group's per-coordinate tables, compute for the
   16 B level the energy ι_u of each 4-bit unit for each query, and the share of Σ ι_u held by the first half of the
   units in stream order and by the top half in query order; also GM/AM of Δ_i²/Q_i over the coded coordinates.
   **Bar:** on OOD queries (text prompts), query order reaches the stream order's captured energy with at most 0.7 of
   the units, and GM/AM at the unit's granularity is at most 0.6. If the units hold four or more coordinates and
   GM/AM is above 0.75, the direction is dead for the deterministic levels.
2. *Half a day.* On the 50k dump of chapter 5, recompute each entrant's half-width at the first randomised level under
   the proved interval with 192 query-chosen bits. **Bar:** the mean half-width falls by at least 15%, and the count
   entering 96 B, on the same rows, falls by at least 10%. The three-block trial of chapter 5 §5.6 moved that count
   by 2%, which no comparison across builds could have resolved.
3. *The same dump.* The left-out share κ_Δ per (query, cluster) in build order and in query order, against the
   neighbours' measured slope. **Bar:** the slope falls with κ_Δ across pairs. If it does not, the fourth mechanism of
   §1.3 is dropped.

### 1.8 Other metrics

Lemma 1.1 and Propositions 1.2 and 1.3 are statements about an inner product with a rotated block. They hold
unchanged for inner product on vectors that are not unit, and for L2 through ‖q − x‖² = ‖q‖² − 2q·x + ‖x‖² with a
stored norm. The sound remainder uses ‖y‖² − ‖z_S‖², which needs the block's norm, not a unit row.

### 1.9 Risks

- The layout. A coordinate-major first level is a format change, and PDX-BOND's own finding is that sequential
  access can beat a query-aware order.
- Conjecture 1.4 may fail for rows aligned with the query, which are the neighbours. The proved form keeps a third of
  the gain.
- Fast-scan units. A 4-bit unit that packs two or four coordinates halves or quarters the gain (§1.2).
- The cap of chapter 5 §5.6 bounds the first randomised level's share of the prize at 13%.
- The approximate-mode prize rests on an unmeasured profile.
- The seed. As in chapter 3, the query must not depend on ω; the set S depends on ω through û, which the lemma allows.

## 2. Direction 2: the positional budget

### 2.0 What the leaves study changes

The leaves study (24 November 2026, LAION 9.65M, 1,000 queries, three builds an arm) reports that 2,000-row leaves
inside 8,000-row clusters take 0.69 to 0.95 of today's rule's time at recall 0.9 to 0.95, tie with plain 2,000-row
clusters on text queries, lose to them by 1.11 on image queries at recall 0.99, and cost exact k-NN 5 to 11%; that
an earlier win for leaves from 100 queries and one build did not survive; and that with small clusters routing is 14
to 34% of a query. Its author judged leaves not worth pursuing now. Three consequences for this direction.

- **The tie is what the budget predicts.** In Model 2.2 a leaf and a smaller cluster buy the same label bits:
  log₂ of the number of cells, however the cells are reached. They differ only in who pays. Flat small clusters score
  every centre; leaves score the centres of opened parents and pay in layout. Nothing in the budget favours either,
  so this direction does not propose leaves, and it has no argument that a cell beats a smaller cluster in rows.
- **A summary read at query time is routing, and stored centres stop paying near 100-row cells.** A centre at 8 bits
  a dimension costs as much as n/18.5 first-level rows: 28 rows at n = 512 and 42 at n = 768. A cell must hold
  several times that for its centre to cost less than the rows it saves. So with centres, the usable part of the
  budget ends near 4 to 5 bits (cells of 100 to 125 rows), which is where the study's small clusters and leaves
  already are; the 2 to 3 times that Model 2.2 leaves beyond 64 cells cannot be reached that way.
- **What remains is a bound and one test.** The bound: no arrangement inside a cluster is worth more than 9.5 bits a
  row, and none helps a certificate (Proposition 2.1). The test: a cell summary that costs like a row, not like a
  centre. A 16 to 20 B coded summary at the head of each block of b rows is scored by the row kernel from the tables
  the cluster already has, with no centre product and no entry in the order. Its cost is 18.5/b B per row of every
  opened cluster, 0.6 B at b = 31, and it must be charged in full. Chapter 6's open item 10 conjectures that such a
  code cannot rank cells. If that conjecture holds, Direction 2 is closed for the approximate mode as well.

### 2.1 The idea

The sorted range decides rows without touching them because a row's position in its cluster carries its key. Any
other arrangement, by a second key, a space-filling curve, a tree or sub-clusters, also carries information in
position alone. How much can position carry, and how many rows can it save? The answer is a budget in bits, and the
measured 16-cell and 64-cell splits can be read against it.

### 2.2 The mathematical target

**Proposition 2.1** (what an arrangement is worth). [proved, unrefereed: an application of Corollary 2.2.3, which is
[proved, refereed]] Let a build store the n_c rows of a cluster in an order that is any function of those rows. The
order is a shared summary of at most log₂(n_c!) bits. So for rows with independent residuals, in the setting of
Corollary 2.2.3, every sound certificate that uses a row's position obeys the floor of Corollary 2.2.2 with B replaced
by B + log₂(n_c!)/n_c: at most log₂ n_c − 1.44 bits a row, 8.5 at n_c = 1,000 and 9.5 at 2,000.

*Proof.* A permutation of n_c items takes one of n_c! values. Apply Corollary 2.2.3 with B_s = log₂(n_c!) and
N_g = n_c. ∎

So no sort on several keys, no curve and no tree inside a cluster is worth more to a certificate than one more byte
and a bit per row. With the floor's dimension k near 19, as chapter 1 §1.8 reads the radius law, that is a factor
(n_c!)^(−1/(k·n_c)) = 0.73 on the floor at n_c = 1,000. This answers the brief's question for the exact modes: the
right generalisation of the sorted range does not exist at a useful size.

**Model 2.2** (the rows a positional scheme must touch). [model] In the tree model T of chapter 6 §6.19, let the
clusters explain a share ϑ_c of a query's score variance and let the within-cluster residual be Gaussian in k
dimensions. Side information of b bits a row explains at most 1 − 4^(−b/k) of the within-cluster variance, by the
Gaussian rate–distortion function, averaged over directions. Treating that information as one more level of the tree,
Theorem 6.20.2 gives the expected rows touched for recall r as at least

    B_leaf(r; ϑ_c + (1 − ϑ_c)·(1 − 4^(−b/k))),        b ≤ log₂(n_c!)/n_c + β_s,

with β_s the bits per row of any summaries read before a row is touched.

Evaluated at N = 10⁶ with ten targets, r = 0.9, residual dimension k = 20 and clusters of 2,000 rows [computed] (`leaf.py`,
`leaf2.py`; the first column reproduces chapter 6 §6.20's B_leaf of 85,084, 20,735 and 4,198 to within 0.03%):

| ϑ_c | no positional information | 16 cells (4 bits) | 64 cells (6 bits) | all of position (9.5 bits) | position and 8 bits a row |
|---|---|---|---|---|---|
| 0.30 | 85,063 rows | 5.0× fewer | 10× | 32× | 220× |
| 0.45 | 20,730 | 4.1× | 7.6× | 20× | 100× |
| 0.60 | 4,197 | 3.1× | 5.2× | 11× | 41× |

The measured factors are 2.1 to 3.8 for 16 cells and 5.1 to 8.3 for 64 cells with the cell's exact spread
(`00-headroom-audit.md` §2.4, from `hierarchy/theory.md` §4.1 [measured]). The model is within a factor 1.5 of both
with nothing fitted but the dimension 20. Read with that caution, it says two things. **Position alone has 2 to 3
times left beyond 64 cells**, so a finer tree is not where the remaining factor is. And **summary bits are worth more
than position bits already spent**: one byte a row of cell-level information is a further 4 to 7 times in the model,
which is the direction of the measured gain from a cell's own spread (1.4 to 3.4 times, chapter 6 §6.23).

**Conjecture 2.3** (the Gaussian leaf floor is extremal at equal bits). [conjecture] In the model of 2.2, among all
side information with mutual information at most b bits a row with the row's residual, built without the query, no
scheme touches fewer than a constant times B_leaf(r; ·) rows as k grows. The doubt is real: for an event in the upper
tail, information shaped as caps towards many directions (the cap filters of chapter 4 §4.4) may beat the
mean-squared-error optimum, and the comparison with the hashing exponent of chapter 4 §4.2 has not been made. Proving
or refuting this would say whether cells are the right shape for the bits, which Model 2.2 assumes.

**A layout that keeps the sorted range.** Chapter 6 §6.23 found that only rows stored contiguously by sub-cluster gain
time, and that this costs the exact queries 2 to 17%, since the one range becomes one per sub-cluster. An arrangement
that is band-major does not: cut the key order into B_a bands of equal count, and split each band into cells on the
part of the row orthogonal to m̂. The undecided set of Lemma 1.7.4 is then a run of whole bands plus at most two
partial bands [proved, unrefereed: the range is an interval of keys, so it cuts at most two bands]. Reading the two
partial bands whole touches at most 2/B_a of the cluster's rows more. The key explains 4 to 20% of a cluster's score
variance (chapter 6 §6.12), so a band costs the cells little coherence; how little is the test below.

**New against known.** Sub-clusters, their measured gains and their shelving are chapter 6 §6.23. Proposition 2.1 is
a corollary of a refereed result. New here: the reading of an arrangement as bits, the computed ceilings and their
match to the two measured splits, Conjecture 2.3, and the band-major arrangement.

### 2.3 Mechanism

Approximate k-NN and approximate threshold queries, unfiltered and at 25% visible, where every row of a read cluster
is touched at 18.5 B. A query scores a cluster's cells from their summaries and reads the rows of the cells that pass.
The undecided rows are runs, one per kept cell. The exact modes gain nothing (Proposition 2.1) and must not lose.

### 2.4 What the index would store and compute

Cells of b rows cost one summary per cell. A centre at 8 bits a dimension is n/b bytes a row: 25 B at n = 768 and
cells of 31 rows, more than a first-level row, and 6 B at cells of 125 rows. A summary coded as a row (16 to 20 B) is
about 0.6 B a row at cells of 31 rows, and chapter 6's open item 10 conjectures that such a code cannot rank cells.
That conjecture was made for a 20 B code whose error was measured on rows, whose residuals are about twice as long
as a cell centre's offset in Model 2.2 [model], so it is worth one measurement. The build adds one small k-means per
band. The layout changes the order of rows inside a cluster and adds one pseudo-row per block; the leaves study's 5
to 11% on exact k-NN is the cost to expect from any such reordering until the band-major form is shown to avoid it.

### 2.5 The prize

Demonstrated in rows: 2.1 to 3.8 times at 16 cells, 5.1 to 8.3 at 64 with exact spreads [measured]. The ceiling of
position alone is 11 to 32 times in the model, so 2 to 3 times is left; the clairvoyant order over 31-row cells is 21
to 36 times (`00-headroom-audit.md` §2.4), which includes the realisation that nothing stored can know. The audit
ranks this lever first by ceiling, and it grows with N because n̄ ∝ √N. In bytes at 1M the first-level codes are 23 to
75% of a query (§1.5), so a factor 5 in rows is at most 18 to 60% of the bytes.

**In time the demonstrated prize is nil against smaller clusters** (leaves study, §2.0): the rows saved by cells are
also saved by clusters of the same size, down to about 1,000 rows, where routing takes over. So the only prize this
direction can still claim is the 2 to 3 times in rows that the model leaves below 64 cells, less the block heads'
0.6 B a row (3% of a first-level row), and only if a coded head ranks cells. That is a guess resting on a model
that is optimistic one level below the clusters (chapter 6 §6.19).

### 2.6 Prior art, and the ruled-out chapter

Tree-structured vector quantisation and hierarchical k-means are classical [cited, unchecked]. Block-max indexes for
text (WAND, block-max WAND) bound a block's best score term by term; for dense codes the sum of per-unit maxima
exceeds the maximum of the sums by about the root of the number of units, a factor 5.7 at 32 units, so the idea does
not carry [model: one line of arithmetic]. Chapter 6 §6.23 shelved sub-clusters in three layouts: contiguous key
ranges (not coherent), a per-row label (a pass that costs what it saves) and sub-cluster-major (costs the exact
queries). The band-major arrangement differs from the third only in which order is outermost. Finer flat clusters
were rejected for the exact path's per-cluster work; cells have none.

### 2.7 Cheapest falsification

In numpy, on exact scores and the stored codes of one build, for the first 30 clusters a query.

1. *The block head (paired, one build).* Split each cluster into cells of about 31 rows, code each cell's mean
   residual with the group's 16 B level, and compare the coded estimate of q·(cell mean − m_c) with its exact value.
   **Bar:** the code explains at least 0.7 of the variance of the cell means' scores over the cells of a cluster, on
   OOD queries as well. Below 0.5 the open item 10 of chapter 6 stands and the direction is closed.
2. *The model (paired, one build).* The share of within-cluster score variance that cell means explain at 4, 16 and
   64 cells. **Bar:** the shares follow 1 − 4^(−b/k) for one k within 20%.
3. *The band-major layout (two partitions).* Cells cut freely against cells cut inside 8 key bands, rows to recall
   0.9 with the cell key μ + 3σ. This compares partitions, so it needs three seeds and 1,000 queries; **bar:** the
   banded cells read no more than 1.15 times the free cells' rows in the mean over seeds, which is the resolution.

Only if all three pass is a build worth asking for, and its bar is set by the leaves study: at least 20% less time
than plain clusters of the best size, on three seeds and 1,000 queries of each kind, with exact k-NN no slower than
3%.

### 2.8 Other metrics

Proposition 2.1 is a counting statement and holds for any score. Model 2.2 needs a score that is additive over a
tree's levels, which holds for inner products and, with the row's norm in the key, for L2.

### 2.9 Risks

The model matches two measured points and is otherwise unverified, and chapter 6 §6.19 found the tree law optimistic
by 1.5 to 4 times one level below the clusters. The summaries' cost may eat the gain at 1M, as the centres did. The
remaining factor from position is small. The leaves study has already found the nearest built relative of this
design level with smaller clusters in time and worse for exact k-NN, and a first win for leaves there was noise. And
the lever is another lens's main subject; this section adds the budget, not the hierarchy.

## 3. Direction 3: the reader's floor

### 3.1 The idea

The brief asks how far "drop a row when estimate + ψσ̂ < t̂" is from the best sequential test, whether choosing the
next read from the data helps, and whether a lower bound in bytes per row exists. In a Gaussian model all three have
short answers, and the answers say the built reader is nearly optimal for the stream it is given.

### 3.2 The mathematical target

**Model.** For a fixed query, the unread part of a row's score is s = Σ_{i=1..M} X_i with independent X_i ~ N(0, ι_i),
the ι_i known to the reader. Reading unit i reveals X_i. The reader may stop at any time and pay E[L(s) | what it has
read] for a fixed loss L ≥ 0, for instance L(s) = λ·1[s ≥ t] for a dropped row; after all units it pays a terminal
loss. It may choose each next unit as any function of everything read.

**Theorem 3.1** (read the largest information first). [proved, unrefereed] If every unit costs the same, the policy
that reads units in decreasing ι_i, with the best stopping rule for that order, has the least expected cost among all
policies. So a choice of the next read that depends on the bits already read is worth nothing.

*Proof.* By induction on the number of unread units; with one unit there is no choice. Let a policy π read unit j
first while some unread i has ι_i > ι_j. Replacing π's continuation by an optimal one does not raise its cost, and by
the induction hypothesis that continuation, if it does not stop, reads i next and then acts on the set of unread
units and the running sum alone. Let C be the set of values of X_j at which π continues. Define π′: read i; draw an
independent N ~ N(0, ι_j·(1 − ι_j/ι_i)) and put G = (ι_j/ι_i)·X_i + N; stop if G ∉ C; otherwise read j and continue as
π does. The Gaussian vector (G, X_i + X_j, the other X) has the covariance of (X_j, X_i + X_j, the other X), since
Var G = ι_j and Cov(G, X_i + X_j) = ι_j. The cost of π is a function of the second vector and the cost of π′ the same
function of the first, so the two costs are equal. π′ is a mixture of policies that read i first, so one of those is
no worse, and by the hypothesis its best continuation is in decreasing order. ∎

With unequal costs the ratio rule ι_i/cost_i is not optimal: in a six-unit example it costs 4.121 against an optimum
of 4.040 [model] (`dp.py`). An exact dynamic programme over (set read, posterior mean) found no state, among 291,457
continuation states in eight equal-cost settings, where a unit other than the largest was better [model]. The result
is probably classical: Ehrenfeld (1972) treats the order of observations in a sequential test [cited, unchecked: from
memory].

**Proposition 3.2** (the stop). [sketch: gap named] In the order of Theorem 3.1 the optimal one-sided rule drops a row
after level ℓ exactly when its posterior chance P(s ≥ t | read) is below a level p*_ℓ(λ), found by backward
recursion; in the notes' terms ψ becomes ψ_ℓ = Φ̄⁻¹(p*_ℓ). The gap: that the continuation set is an interval of the
posterior mean is observed in every computed case and not proved. Computed for the stream of chapter 0 (2 B key,
levels to 256 B, then 1,536 B) with an assumed schedule of explained shares, ψ_ℓ is flat over the first four
deterministic levels, falls by half a unit to one unit over the randomised levels, and by about two before the stored
vector [model] (`seqtest.py`). That is the direction of the offset dial of chapter 6 §6.18, here from the cost to go.

**Proposition 3.3** (a bytes–margin floor). [sketch: gap named] Let a reader drop rows with score t with probability
at most β. A row at margin u below t that is dropped with probability at least ½ has, at its stopping time, read
information T with E[T/(V(V − T))] ≥ (ln(1/β) − ln 4)/u², V = Σ ι_i. So its bytes are at least those at which the
query-ordered information curve leaves a variance of about u²/ln(1/β), and u²/(2·ln(1/β)) for a row that is dropped
almost surely, which is the built rule's u ≥ ψ·σ̂ at ψ² = 2·ln(1/β). The argument is Wald's inequality between
a bridge to t and a bridge to t − u, whose divergence up to information T is u²T/(2V(V − T)). The gap: Jensen's step
needs the cost as a convex function of T/(V − T), and the statement is per row where the notes' miss rate is per
query. It is the rate–margin law of chapter 5 §5.3 as a lower bound, and the built rule's shape meets it.

**For streams that are not Gaussian** the target is the analogue of Theorem 2.6.1: among readers that decide a row
from its own prefix, expected bytes at a given expected number of dropped neighbours are least for the reader that
stops on prefixes in increasing order of (posterior chance of a neighbour)/(expected bytes saved) [sketch: gap
named: the knapsack argument of Theorem 6.2.4 applied to prefixes; the indistinguishability step is Theorem 2.6.1's].
That reader is computable from a dump, which gives the built rule a measured distance from optimal.

### 3.3 to 3.9 in brief

- *Mechanism.* None new at the reader. Against one ψ, the optimal ψ_ℓ reads 5.2 to 8.5% fewer bytes at equal misses
  with the bar 3 spreads above the cluster mean, and the same within the grid's 1% at 4 spreads [model] (`seqtest.py`).
  §6.12 measured one ψ within 0 to 4% of the best pair on glove and yahoo and 14 to 17% on LAION text.
- *Store and compute.* Nothing stored. One table of ψ_ℓ per query class.
- *Prize.* 5 to 9% of bytes in the model; the measured LAION figure suggests up to 15% on OOD queries. The larger
  value is negative knowledge: order and stop are closed, and the neighbours' error law (§6.14), which is calibration
  and not sequencing, is where the reader's loss is.
- *Prior art.* Wald's sequential test, Chernoff's sequential design and Blackwell's comparison of experiments
  [cited, unchecked]. Chapter 6 §6.12 derives ψ = Φ̄⁻¹(λc_u) for one stage greedily; this is the full recursion.
  Theorem 2.6.1 is the exact-mode counterpart.
- *Cheapest falsification.* On the per-row dumps of chapter 6 Part II, bin rows by level, (t̂ − â)/σ̂ and ζ_c, estimate
  the neighbour share of each bin, and compute the frontier of rows passed against neighbours kept. **Bar:** rule
  (6.7) passes no more than 1.15 times the frontier's rows at equal neighbours kept, on all five indexes. The
  comparison is paired within a build, but the dumps hold 100 queries, about 1,000 neighbours, so a gap under 15%
  is not resolved and the frontier must be fitted on half the queries and scored on the other half. If the bar is
  met, the reader is closed; if not, the frontier is the new rule, to be confirmed on 1,000 queries.
- *Other metrics.* The model is about a sum of independent parts and does not see the metric.
- *Risks.* The data are not Gaussian and a neighbour's error is not a typical row's, so the theorem may describe a
  reader nobody runs. The frontier test does not depend on the model.

## 4. Direction 4: floors for selective readers under a storage cap

### 4.1 The idea

Chapter 2's floors count bits stored, and its floor for readers (Theorem 2.6.1) fixes the stream. Direction 1 lives
between them: it stores more than it reads. The open problems list three gaps there: "summaries chosen from bits
already read", "an index-size cap", and instance-optimality across encodings. One of them closes at once, and the
rest become one question with two rates.

### 4.2 The mathematical target

**Proposition 4.1** (choices that do not use the query are worth nothing). [proved, unrefereed; the argument is
Theorem 4.1 of arXiv:2610.24890 [cited], moved from mean-squared error to sound certificates] Let a reader read at
most B bits of a row's stored record, choosing each address from the bits already returned and not from the query.
Then there is an encoder with a B-bit message, read in full, that gives the reader the same transcript for every row,
and hence the same set of rows consistent with it. So every floor of chapter 2 at B bits holds for such a reader,
whatever the size of the record.

*Proof.* The reader's addresses form a decision tree that does not involve the query. The encoder runs the tree on
its own record and stores the B bits returned. A reader of that message holds the same transcript, and the set of
rows consistent with a transcript is the same in both schemes. ∎

This settles the half of chapter 7's "summaries chosen from bits already read" that Propositions 1.8.3 and 2.5.3
left: adaptivity to the data without the query cannot help. With Theorem 3.1 it says that the query is the only
thing worth adapting to.

**Conjecture 4.2** (the finite-rate curve). [conjecture] In the model of arXiv:2610.24890, for R_st ≥ R_rd,

    lim sup d·D^ad(R_st·d, R_rd·d) ≤ min over f·b ≤ R_rd, b ≤ R_st of [(1 − Ξ(f)) + tan²φ_b]/Ξ(f),

attained by a Haar rotation, a b-bit scalar code and a read of the fraction f of largest |û_i|, with a decoder that
inverts the response for aligned pairs. The right side is 1.17, 0.57, 0.22 and 0.057 at R_rd = ¼, ½, 1 and 2 with
R_st = 1, 2, 2 and 3, against 2.41, 1.00, 0.33 and 0.067 for readers that do not use the query [model: simulated at
cosines 0 to 0.3, §1.2]. The published bounds at these rates are only 1/(4^R_st − 1) ≤ D^ad ≤ 1/(4^R_rd − 1) (its
Corollary 4.2). A matching lower bound for product codes, where Theorem 3.1 suggests the reverse water-filling of
Proposition 1.3 is exact, is the provable first step.

**The same question for certificates** is new ground: the least mean certified half-width as a function of bits
stored and bits read, for a reader that may use the query. Chapter 2's floors are the diagonal R_st = R_rd, and
Proposition 1.8.3 is vacuous for large families of read sets (§1.6).

### 4.3 to 4.9 in brief

- *Mechanism.* None. It bounds Direction 1 and tells the owner whether a better store than a rotated scalar code
  exists for selective reading.
- *Store and compute.* Nothing.
- *Prize.* A guess: the curve of Conjecture 4.2 lies within a small constant of optimal at W/R ≤ 4, so the prize is
  the knowledge that Direction 1's gain cannot be doubled by a cleverer store.
- *Prior art.* The paper above; Yao's cell-probe model and locally decodable codes, as it cites them
  [cited, unchecked]. Proposition 2.7.1's remark that an unbounded index attains the entropy bound is the same
  phenomenon without a cap.
- *Cheapest falsification.* Extend `quant.py` to cosines 0.5 to 1 with a decoder that inverts the mean response.
  **Bar:** the risk stays below 1/(4^R_rd − 1) at every cosine for R_rd ≤ 1. If it does not, the conjecture is false
  as a worst-case statement and survives only for the pairs an index sees.
- *Other metrics.* Inner product on the unit ball; L2 follows with a stored norm.
- *Risks.* The authors of the paper, or others, may be ahead; the question may be hard at fixed rates; and nothing
  here lowers a byte count by itself.

## 5. Examined and set aside

- **Interleaving rows of several clusters so that t̂ rises sooner; a Gittins index.** Bounded by what an oracle that
  knows τ_k saves: 5 to 22% of an oracle's bytes in the exact mode (chapter 4 §4.3 [measured]), and 1 to 4% between
  the floor of Theorem 6.20.3 and the static optimum in the tree model (chapter 6 §6.20 [computed]). The optimal
  schedule for a related objective is already cited in the sources (Weitzman; Singla). The approximate reader's
  first cluster does leave about 1,000 to 1,600 stored vectors a query where a seed of 28 would do
  (`00-headroom-audit.md` §1.2); that is an engineering item, not a theorem.
- **Bandit coordinate sampling** (BanditMIPS, bounded-ME). Dominated by nested codes read in query order (§1.6).
- **Certified block-max summaries, group-testing certificates.** For independent rows a summary's bits are worth
  their share per row (Corollary 2.2.3), and a bound on a block's maximum must contain every row of every block
  consistent with it, so it is no narrower than a per-row code at the same bits a row. Coherent blocks gain only the
  label's bits (Proposition 2.5.2, Proposition 2.1). Remark 1.8.4 already says extremes are the wrong target.
- **A sort on two or more keys; a space-filling order.** For certificates, Proposition 2.1. For statistical use, the
  rows above a bar in a projection on p stored directions are a half-space of ℝ^p, which a tree order cuts into about
  M^(1−1/p) runs for M cells [cited, unchecked: the stabbing number of a balanced partition], and p directions
  explain too little: Model 6.12.2 needs a stage that explains most of the variance, and the key at 4 to 20% was
  rejected for that reason (chapter 6 §6.27).
- **Moment bounds on a block's maximum** (max ≤ the ℓ_p norm of the block's scores). Sound, within a factor b^(1/p) of
  the maximum for b rows, and they need the block's p-th moment tensor, which is larger than the block.
- **A near-duplicate leader with followers coded by difference.** At cosine 0.95 the difference has norm 0.32, about
  a cluster's rms residual (0.38 at 1M, chapter 4 §4.4), so its Cauchy–Schwarz term is no narrower than a cluster's.

## 6. Ranking, and what I would do first

1. **Direction 1.** The only reader-side lever that is not closed, with one lemma proved, a universal constant, a
   mechanism in both exact and approximate modes, and a published neighbour that confirms the idea and leaves the
   index's regime open. Its prize is moderate and capped where measured, and its cost is a layout change.
2. **Direction 3.** Small prize, low cost, and it ends a line of questions with a theorem and one measurement.
3. **Direction 2.** Before the leaves study I had this second, for the size of its prize in rows. After it, the design
   has no case against smaller clusters, and what the direction offers is a bound (position is worth 9.5 bits and
   nothing to a certificate), an explanation of the tie, and one paired test of a summary that costs like a row.
4. **Direction 4.** Pure theory in support of 1, with a competitor.

First, three paired computations on dumps and codes the owner already has, about a day together and with no build:
the Lorenz curves and GM/AM of §1.7 item 1, the frontier of §3.3, and the block-head test of §2.7 item 1. Each has a
bar that kills or keeps its direction, and each compares two readings of the same rows, so the 2 to 9% between
k-means seeds does not blur it. If §1.7 item 1 clears its bar on OOD queries, the next step is §1.7 item 2 on the
50k dump and a referee for Lemma 1.1, which is short enough to check in an hour. I would not start Direction 4
until Direction 1 has cleared its first bar, and I would not ask for any build under Direction 2 unless all three
items of §2.7 pass.

## 7. Outside the lens

- **Label information against prefix information.** A cell's centre is near its rows in every direction, so the share
  it explains is the same for a neighbour as for a typical row. A code's prefix explains a neighbour only where the
  query's offset has energy in the coded coordinates. This would explain why 16 cells cut rows 2 to 4 times while a
  4 or 8 byte first level gained nothing (chapter 6 §6.27), although the two carry similar bits. If right, a first
  level made of a one- or two-byte vector-quantiser index per row would behave like cells without their layout cost.
  Chapter 6 §6.23's masked label "pays a pass that costs what it saves", so this needs the codes lens.
- **The neighbours' share is weighted by the query, not by the data.** A level's ϑ weights a coordinate by its
  variance times the query's energy; a neighbour aligned with the offset is captured in proportion to the query's
  energy alone (κ_Δ of chapter 8 item 8.9.2). A bit allocation that minimised the left-out share of Σ_Q, and not of
  Σ_Q^½ Σ_R Σ_Q^½, would trade typical rows' error for neighbours'. Nobody has measured that trade.
- **A randomised level's error is smallest for neighbours** (Lemma 1.1's ϱ_⊥, and already Lemma 3.2.1's ‖P_{y⊥}Δ_j‖).
  The approximate mode does not use the randomised levels, and its deterministic levels have the opposite property
  (§6.14). A randomised first level at a statistical multiplier has a law that holds row by row, with nothing fitted;
  chapter 5 §5.2 computed the hand-over at c = 4 only for certificates.
- **Proposition 4.1** belongs in chapter 2 §2.5 whatever becomes of the rest, as the answer to half of an open item.
- **At n ≥ 384 and 1M rows the group set-ups are 48% of an approximate query's bytes** (`00-headroom-audit.md` §1.3),
  more than any saving on rows in this file. Every prize above is a share of what is left.

## 8. Toy computations

All numpy, no data, under
`/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad/`. The directory is temporary; each
script is under 80 lines and is described well enough here to be rewritten.

| Script | What it computes | Result |
|---|---|---|
| `law.py` | 30,000 Haar rotations at n = 64; a row at cosine 0.84 to the query; the standardised error of T_S for the top ⅛, ¼, ½ of coordinates and for fixed sets | variance 0.999, 1.010, 0.998 (law 1); two-sided tails at 2 of 0.0438, 0.0456, 0.0447 (law 0.0447); correlation of the squared error with E_S 0.001, 0.007, −0.005; tan²φ_S 1.06, 0.40, 0.08 against 7, 3, 1 |
| `lorenz.py` | E_S of the top fraction, n = 96 to 768, 4,000 draws | within 0.005 of Ξ(f); standard deviation 0.035 (n = 96) to 0.012 (n = 768) at f = ¼ |
| `wf.py` | reverse water-filling on g_i² ~ χ²₁; greedy integer depths with Lloyd–Max distortions; unit sizes; decaying profiles | the tables of §1.2; GM/AM of χ²₁ 0.2803 against e^(−γ)/2 = 0.2807 |
| `quant.py` | b-bit Lloyd–Max codes of rotated coordinates, n = 256, 4,000 pairs a cell, cosines 0, 0.1, 0.3, linear decoder | the simulated row of §1.2; the model within 4% |
| `level56.py`, `level56b.py` | the plain-rule half-width of the first randomised level, today and with 192 query-chosen bits, searched over allocations | §1.5: −55 to −59% (conjectured form), −17 to −21% (proved form), +2 to +3% for fixed subsets |
| `dp.py` | exact dynamic programme for Theorem 3.1 over (set read, posterior mean) | 0 of 291,457 states prefer another unit with equal costs; the ratio rule 2% above the optimum with unequal costs |
| `seqtest.py` | one ψ against the optimal ψ_ℓ for the stream's byte schedule, two assumed schedules of explained shares | §3.3: 5.2 to 8.5% at a bar of 3 spreads |
| `leaf.py`, `leaf2.py` | B_leaf of Theorem 6.20.2 by numerical integration, with positional shares | the table of §2.2 |

## Symbols

| Symbol | Meaning |
|---|---|
| û | R_j Δ_j/‖Δ_j‖, the query's rotated direction in block j (§1) |
| z | R_j y_j, the row's rotated block (§1) |
| v, ϱ_⊥ | Δ̂·y, and the norm of the part of y orthogonal to Δ_j (§1.2); v is chapter 3's latitude |
| S, E_S, tan φ_S | a set of coordinates chosen from û; the share Σ_{i∈S} û_i² it captures; √((1 − E_S)/E_S) (§1.2) |
| Ξ(f) | the limit of E_S for the fraction f of largest \|û_i\|: 2(z_f φ(z_f) + Φ̄(z_f)) (Proposition 1.2) |
| T_S, T′_S | the estimates of v from exact and from coded coordinates (§1.2) |
| ι_i, ῑ_i | a unit's information for this query, and its value on the build's profile (§1.2, §3.2) |
| var_i | the variance of coordinate i over rows, as in chapter 8 §8.9 |
| g_i² | ι_i/ῑ_i, the query's whitened energy (Proposition 1.3) |
| R_rd, R_st | bits read and bits stored per position (the paper of §1.6 writes R and W) |
| tan²φ_b, χ | a b-bit scalar code's own tan², and a bound on its coding error per coordinate (§1.2) |
| k | in §2, the dimension of the within-cluster residual in Model 2.2 (elsewhere the k of k-NN) |
| b, β_s | in §2, bits of side information per row, and those of them that are read summaries |
| B_a | the number of key bands of the band-major arrangement (§2.2) |
| L(s), V | in §3, the loss paid on stopping, and Σ ι_i |
| p*_ℓ, ψ_ℓ | the optimal posterior threshold after level ℓ, and Φ̄⁻¹(p*_ℓ) (Proposition 3.2) |
| D^ad | the minimax risk of a reader that may use the query (arXiv:2610.24890) |
