# 4. What a query must read

⟪Chapters 1 and 3⟫ give the certificates: after reading part of a row, a query holds an interval for the row's score, and
it stops reading the row once the interval lies wholly on one side of the threshold t. This chapter asks what that rule
costs, and how the cost grows with the number of rows N.

The central idea is simple. Call the distance from a row's score to the edge of its interval on the threshold's side the
**slack**. A row whose score lies a distance Δs below t is decided at the first level whose slack is less than Δs. So a
row far from the threshold is decided cheaply, and a row close to it must be read deeply. The rows a level leaves
undecided are those within its slack of t, a thin **shell** around the threshold (figure ⟦4.1⟧), and the bytes a query
reads are a sum over levels of the level's bytes times the number of rows in the previous level's shell (Lemma ⟦4.3.1⟧).

![Figure ⟦4.1⟧: a query's score density (top) and the levels a row reads against its score (bottom), schematic. Each level leaves undecided only the rows within its slack w_ℓ of t, so each deeper level is read by a thinner shell.](fig/4-shells.svg)

How the cost grows with N follows from how the shell grows. If the corpus grows by sampling more rows from the same
distribution while the answer size k stays fixed, the threshold t_N that admits k rows moves up into the tail of the
query's scores. A shell of fixed width then holds a number of rows set by the shape of that tail (Proposition ⟦4.3.2⟧),
and since cosines are bounded, that number is eventually a fixed share of N: a level whose slack does not shrink is
asymptotically linear (Theorem ⟦4.3.4⟧). On the data the work is sublinear over the sizes that matter, because the tail
has not yet ended and slack shrinks as clusters tighten with N, but only weakly so for OOD queries (figure ⟦4.2⟧).

**How the sections fit.** §⟦4.1⟧ says what is held fixed as N grows and how work is counted, and §⟦4.2⟧ asks which
lower bounds apply. §⟦4.3⟧ turns the staged read into a shell count and derives how it grows with N; §⟦4.4⟧ to §⟦4.6⟧
measure that growth on the data, against N, against the visible set and across dimensions. The approximate mode obeys a
different law, in different units on different data: chapter ⟦6⟧ states it, and §⟦4.7⟧ sets it beside the exact
path's. §⟦4.8⟧ asks how large clusters should be as N grows. Chapter ⟦5⟧ then holds N fixed and asks how one row's
bytes are best spent.

**Map of results.**

| Section | Question | Results |
|---|---|---|
| §⟦4.1⟧ | What can "sublinear" usefully mean? | Theorem ⟦4.1.1⟧ |
| §⟦4.2⟧ | Which lower bounds apply, and do they bind on the data? | Propositions ⟦4.2.1⟧, ⟦4.2.2⟧; cited bounds |
| §⟦4.3⟧ | What does a staged read cost, and how does that grow with N? | Lemma ⟦4.3.1⟧; Proposition ⟦4.3.2⟧; Corollary ⟦4.3.3⟧; Theorem ⟦4.3.4⟧; Proposition ⟦4.3.5⟧; Claim ⟦4.3.6⟧ |
| §⟦4.4⟧ | How fast does the work grow on the data, and what changes that? | Lemma ⟦4.4.1⟧; measured exponents |
| §⟦4.5⟧ | How does the work grow with the visible set? | measurements |
| §⟦4.6⟧ | What does the dimension change? | a model and measurements |
| §⟦4.7⟧ | How does the exact path's law compare with the approximate mode's? | a comparison |
| §⟦4.8⟧ | How large should clusters be? | measurements and models |

"The index" is the one of ⟪chapter 0, §0.2⟫. No proposition of this chapter appears in
`research/proofcheck/CONSOLIDATED_PROOFS.md` or `research/proofcheck/REFEREE.md`, so every proof here is
[proved, unrefereed]; Editor's query ⟦9⟧ records how the sources' other labels were mapped. The symbols this chapter adds
are listed at its end. The chapter was reordered and renumbered on 24 November 2026; the concordance at its end maps the
old numbers to the new.

### ⟦4.1⟧ What "sublinear" should mean

Before asking whether cost is sublinear in N, one must say what is held fixed. If the share of the corpus that matches
is fixed, Theorem ⟦4.1.1⟧ makes every index linear, so this section fixes the answer size k and states how work is counted.

**The metric.** The owner's metric for the exact path is the percentage of the dataset that must be read to guarantee
that every row meeting the threshold has been identified, with probability above 1 − ε. The dataset is the f16 vectors
(2n bytes a row); every byte touched counts, including index and code bytes, and the total is divided by N·2n. The
guarantee is ⟪chapter 0⟫'s, Pr_ω[S(t) ⊆ R ⊆ S(t − d)] ≥ 1 − ε over the build's seed ω alone, for every q chosen
independently of ω and every t and d ≥ 0, with d = 0 the primary figure. The event is simultaneous over all rows, and
"for all q, with probability 1 − ε" does not hold. On 1M rows the index already reads less than the true matches would
occupy in full at thresholds of 0.9 and below, because most matches are certified from their codes (Measured).

**Theorem ⟦4.1.1⟧** (entropy bound). [proved, unrefereed] Let an index answer threshold queries with Pr[R ≠ S(t)] ≤ ε,
reading bits adaptively from any stored structure, and let the rows match independently, each with probability p. Then,
with entropies in bits, the expected number of bits read is at least N·h₂(p) − h₂(ε) − εN, so the share of the f16
dataset read is at least about h₂(p)/(16n). Here h₂(p) = −p log₂ p − (1 − p) log₂(1 − p).

*Proof* (the source's argument, with its steps written out). The bits read form a transcript, and because each read
depends only on the bits read before it, the possible transcripts form a prefix-free code, so E[bits] ≥
H(transcript) ≥ H(transcript | q). The output R is a function of the transcript and q, and R = S(t) except with
probability ε. S(t) takes at most 2^N values, so Fano's inequality gives H(S(t) | transcript, q) ≤ h₂(ε) + εN. Hence
H(transcript | q) ≥ H(S(t) | q) − H(S(t) | transcript, q) ≥ H(S(t) | q) − h₂(ε) − εN, and for independent rows
H(S(t) | q) = N·h₂(p). Dividing by the 16n bits of a row gives the share. ∎

At a fixed answer fraction p the bound is linear in N, whatever the index and however large, so no index is sublinear
in that sense and only the constant is in play. That constant is far from the design's: at p = 0.01% the bound is
0.0015 bits a row, while the design reads about 28 bytes a row for OOD queries. The bound is also attained, in the
source's argument, by an unbounded index over a finite query set, so the metric has no useful floor unless the index's
size is capped [model].

**The quantity tracked instead.** Fix k, from 10 to 10,000, including exact k-NN at k = 10. The entropy bound is then
about log₂ C(N, k) ≈ k·log₂(N/k) bits, which permits sublinear work. Write W(N; k) for the work of one query, counted in
centres read, rows touched (any byte of the row read), or coordinates (or bytes) read. "Sublinear" means W = O(N^β) with
β < 1 for N from 10⁶ to 10⁹, since an exponent that tends to one beyond that range is still worth having inside it. The
index is capped at a constant number of bytes a row, plus shared structures of which a query reads o(1) bytes a row,
because without a cap a table of answers makes the question empty. N grows by sampling more rows from the same
distribution ("densifying"), modelled by nested random subsamples of one sample. A query's F̄ (⟪chapter 0, §0.6⟫) is then
fixed, and the threshold for k matches is t_N with F̄(t_N) = k/N. Growth by adding unrelated content is easier, because
the new rows sit far from the threshold. Two effects share one exponent: the answer fraction k/N falls, and the clusters
(K = N/1,000 in the measurements) and the local bases tighten. W is also studied against the visible set's size |V| for
a fixed corpus (§⟦4.5⟧).

**Fixed reads.** The metric must also count each query's fixed reads: the K centres read to form q·m (K·2n bytes, 0.1%
of the dataset at 1,000 rows a cluster) and the local bases. They are as large as what the support table saves
(Measured). A fair report therefore states an index-size cap, counts per-query fixed reads, and gives bytes a row beside
the percentage, which falls as 1/n by itself.

*Status and sources.* The metric and the guarantee: the owner's, research/origins/FINDINGS.md §1, §2. Theorem ⟦4.1.1⟧:
research/reading-less/REPORT.md §1, marked "not independently verified" (Editor's query ⟦6⟧);
⟪chapter 2's Proposition 2.13⟫ is the same bound from the same source, and ⟪chapter 2's Editor's queries 4 and 5⟫ cover
the points of this chapter's queries ⟦6⟧ and ⟦16⟧. The 0.0015 bits, the 28 bytes and the quantity tracked: research/sublinear/REPORT.md §2. The unbounded index:
research/reading-less/REPORT.md §1 [model]; ⟪chapter 2 §2.8⟫ tags the same remark [sketch: gap named], because no
construction is written down, and ⟪`06-open-problems.md`⟫ lists the difference. The fixed reads and the proposals for
reporting: research/reading-less/REPORT.md §1 and headline; no row of research/origins/FINDINGS.md or
research/reading-less/REPORT.md counts the centres or the bases.

*Measured* [measured]. The baseline at 1M BioCLIP-2 rows (n = 768), item queries (in the corpus), with the
approximations listed in research/origins/FINDINGS.md §6.6 (research/origins/FINDINGS.md §1):

| Threshold t | 0.95 | 0.9 | 0.8 | 0.7 |
|---|---|---|---|---|
| True matches, share of rows | 0.22% | 0.60% | 1.95% | 9.17% |
| Dataset read, d = 0, deterministic | 0.35% | 0.50% | 1.70% | 5.81% |
| Dataset read, d = 0.01 | 0.32% | 0.46% | 1.49% | 4.91% |
| Dataset read, d = 0.05 | 0.31% | 0.44% | 1.28% | 3.90% |

research/reading-less/REPORT.md §1 states that the baseline is 1,200 to 1,900 times above the bound, without saying
which baseline or which rows (Editor's query ⟦16⟧). The centres read (K·2n bytes, 0.1% of the dataset at 1,000 rows a
cluster) are as large as what the support table saves (research/reading-less/REPORT.md, headline; 200,000 rows).

### ⟦4.2⟧ Lower bounds

Could any index make exact search grow slowly? Unconditional cell-probe bounds are too weak to tell. A bound conditional
on SETH (Proposition ⟦4.2.1⟧) says a sublinear index with a polynomial build would refute a standard conjecture, and the
bounds for restricted models matching the families tried say or suggest that those families are near-linear on OOD
queries. A last result bounds storage, not reads.

#### Unconditional bounds

The strongest cell-probe bound is Pătraşcu and Thorup's: a randomised index of S cells for exact near-neighbour search
over N points in {0,1}^n makes Ω(n / log(S·n/N)) probes, which is Ω(n / log n) with near-linear space, and the same
holds for partial match [cited]. The earlier bounds were Ω(log n) (Borodin, Ostrovsky, Rabani) and Ω(n / log N) for
polynomial space (Barkol, Rabani; Jayram et al. for partial match) [cited, unchecked]. At n = 768 with 16-bit
coordinates these bounds are of the order of a thousand probes, so nothing unconditional separates polylogarithmic from
linear work for exact search with a near-linear index.

#### Bounds conditional on SETH

Under the Strong Exponential Time Hypothesis (SETH), Orthogonal Vectors (OV) on N vectors in dimension ω(log N) needs
N^(2−o(1)) time (Williams) [cited, unchecked]. Abboud, Rubinstein and Williams extend this to approximate bichromatic
maximum inner product [cited, unchecked]. Rubinstein extends it to (1+ε)-approximate bichromatic closest pair in
Euclidean, Manhattan, Hamming and edit distance, and states the consequence that approximate nearest-neighbour search
with polynomial preprocessing needs near-linear query time [cited]. Chen gives exact maximum inner product hardness in
very low dimension [cited, unchecked]. In the other direction, Alman and Williams answer N exact Hamming
nearest-neighbour queries in dimension c₀·log N in N^(2−1/Õ(c₀)) time [cited, unchecked], so offline batches with fast
matrix multiplication can beat N per query by a factor that vanishes as c₀ grows. At N = 10⁹ and n = 768, c₀ is at
least 25 even at one bit a coordinate.

**Proposition ⟦4.2.1⟧** (a fast threshold index solves OV). [proved, unrefereed] Suppose an index over N unit vectors in
dimension n can be built in N^(c_b) time and answers "is there a row x with q·x ≥ t?" in N^(1−η) time, for
n = ω(log N). Then OV is solved in N^(2−η′) time for some η′ > 0. As a lower bound it is conditional on the OV
conjecture.

*Proof.* Let A, B ⊂ {0,1}^n be the OV instance, and write |b| for the number of ones in b. Map b to the unit vector
x_b = (𝟙 − b)/√(n − |b|) and a to q_a = a/√|a|. Split B into classes by the weight n − |b|, of which there are at most
n. In a class, q_a·x_b = (|a| − a·b)/√(|a|·(n − |b|)), which equals √(|a|/(n − |b|)) when a·b = 0 and is at most
(|a| − 1)/√(|a|·(n − |b|)) otherwise. Any t strictly between the two makes "some x in the class with q_a·x ≥ t"
equivalent to "some b in the class orthogonal to a". Cut each class into pieces of N^λ vectors, build an index on each
piece, and ask every a of A against every piece. Building costs n·N^(1−λ)·N^(λc_b) and querying costs
n·N·N^(1−λ)·N^(λ(1−η)) = n·N^(2−λη), which is subquadratic for λ < 1/c_b. ∎

The hard instances of the reduction have many rows within 1/n of the threshold in cosine. The measured data lacks that
property at the top of the tail and has it in the bulk, which is why §⟦4.3⟧ states cost by distance below the threshold.

#### Restricted models that match the families tried

- **Hashing (the list-of-points model).** Andoni, Laarhoven, Razenshteyn and Waingarten give space N^(1+ξ_u) and query
  time N^(ξ_q) with C_apx²·√ξ_q + (C_apx² − 1)·√ξ_u = √(2C_apx² − 1), C_apx the approximation factor, tight in a model
  covering hashing schemes on random instances [cited; the model cited, unchecked]. With near-linear space
  ξ_q = (2C_apx² − 1)/C_apx⁴. For matches at cosine s_m against a background at cosine 0 this is ξ_q = 1 − s_m², and
  ξ_q → 1 as the gap closes (C_apx → 1, which is exact search with rows just below the threshold). For OOD queries,
  after removing the corpus mean, s_m is about 0.3 and the background has spread, so the family's exponent is 0.9 or
  more. §⟦4.4⟧ measures the idealised family.
- **Metric trees and pivots.** Pestov proves, within a stated model, an Ω(N^(1/4)) average-case bound for metric-tree
  schemes when the dataset's size is superpolynomial and subexponential in the intrinsic dimension [cited; Editor's
  query ⟦20⟧]. Chávez et al. define the intrinsic dimension of a distance histogram with mean μ_D and standard deviation
  σ_D as μ_D²/(2σ_D²), and bound what a pivot scheme can discard in terms of it [cited]; on this data it is in the
  hundreds for OOD queries (Measured). Weber, Schek and Blott is the classic statement that partitioning degenerates to
  a scan in high dimension [cited].
- **Low intrinsic dimension.** Cover trees answer exactly in O(C_exp¹²·log N), with C_exp the expansion constant (the
  factor by which a ball's count grows when its radius doubles) [cited], and navigating nets likewise for constant
  dimension [cited, unchecked]. On this data C_exp¹² exceeds 10⁴³ (Measured), so these guarantees are vacuous at any N
  of interest.
- **Range searching.** A threshold query is halfspace range reporting. In dimension D′ with near-linear space the known
  query times are N^(1−1/⌊D′/2⌋) for halfspaces (Matoušek) and N^(1−1/D′) for simplices (Matoušek; Chan) [cited,
  unchecked], and N^(1−1/D′) is a lower bound for simplex reporting with linear space in the pointer-machine model
  (Afshani and Cheng) [cited]. The data's intrinsic dimension n_int is about 20 by three estimators (§⟦4.4⟧), which would
  put those exponents at 0.90 to 0.95. This is a transfer by analogy, because the bounds are for worst-case point sets
  in ℝ^(D′) and the data is a 20-dimensional set in ℝ^768.

The data escapes the worst case only in part (Measured). In-distribution queries do far better than the 0.90 to 0.95
that a dimension of 20 suggests, because their matches sit in a few tight clusters. OOD queries lie off the data, and
their exponent stays above 0.9.

A lower bound on storage completes the list. It concerns what a cluster summary must hold, and says nothing about reads.

**Proposition ⟦4.2.2⟧** (summaries cannot be small). [proved, unrefereed] Suppose row i exceeds every other row of its
cluster by e_i in some direction r̂_i. A summary that decides "the cluster's maximum is at least t" to tolerance e_i/2,
for every sub-collection of the cluster, solves the INDEX problem, so it needs at least (1 − h₂(δ)) bits for each such
row, with δ its failure probability. Its use rests on a measured property: most rows stand out from their cluster by
more than 0.05 in some direction (Measured).

*Proof* (as the source gives it). Querying direction r̂_i at a threshold between row i's score and the largest score of
the other rows tells whether row i is in the sub-collection, so the summary encodes one membership bit for each such
row, and the INDEX lower bound gives (1 − h₂(δ)) bits each. ∎

*Status and sources.* From research/sublinear/REPORT.md §3, whose reference numbers these are, unless stated.
Pătraşcu–Thorup: §3.1, ref. 1, PDF read; the earlier bounds as described in ref. 1. Williams: ref. 5, attributed by
secondary sources. Abboud–Rubinstein–Williams: ref. 6, arXiv listing. Rubinstein: ref. 7, abstract read. Chen: ref. 8.
Alman–Williams: ref. 9, search summary; c₀ ≥ 25: §3.2. Proposition ⟦4.2.1⟧: Proposition 1 of §3.3, with the remark on hard
instances (Editor's query ⟦1⟧). Hashing: ref. 10, abstract read; the model as summarised from ref. 11 [cited, unchecked];
the exponent for OOD queries: §3.4 (Editor's query ⟦10⟧). Pestov: ref. 12, abstract only, partly paraphrased. Chávez et
al.: ref. 13, Definition 9 and §7.2 read. Weber, Schek and Blott: ref. 14, read in `theory/related-work.md`. Cover
trees: ref. 15, abstract read; navigating nets: refs. 16, 17, as described in ref. 15. Range searching: refs. 18, 19
[cited, unchecked]; Afshani and Cheng: ref. 20, abstract and §1.2 read; the caveat of analogy: §3.4. Proposition ⟦4.2.2⟧:
research/reading-less/REPORT.md §2 (Editor's query ⟦7⟧); ⟪chapter 2's Proposition 2.10⟫ is the same result from the same
source.

*Measured* [measured]. On this data the low-dimension guarantees are vacuous and the pivot dimension is in the hundreds;
only in-distribution queries escape near-linear growth.

- The Chávez intrinsic dimension on the 1M sample is 279 for OOD queries (text prompts) and 92 for item queries (held
  out) (research/sublinear/REPORT.md §3.4, `tail.py` → `tail.txt`).
- At the 10th neighbour C_exp is 4,050 for item queries (held out; median) and N/k, the largest value possible, for
  OOD ones (§3.4).
- The first pass's exponents in N at k = 10 (range, and range and table) are 0.49 to 0.64 for item queries (held out)
  and 0.91 to 0.93 for OOD ones, whose 10th-neighbour distance is 0.75 and falls only as N^(−0.015) (§3.4; §⟦4.4⟧ gives
  the runs).
- 91% of rows have e_i > 0.05 and 66% have e_i > 0.1 (research/reading-less/REPORT.md §2, 200,000 rows, n = 768).

### ⟦4.3⟧ The cost law of the design

The exact path reads each row in stages and stops it once its interval no longer contains the threshold. This section
turns that rule into a count: each stage is read by the rows in a shell below the threshold (Lemma ⟦4.3.1⟧), the shell's
growth with N is set by the hazard rate of the query's scores (Proposition ⟦4.3.2⟧, Corollary ⟦4.3.3⟧), and a shell of fixed
width is eventually a fixed share of the corpus (Theorem ⟦4.3.4⟧). Proposition ⟦4.3.5⟧ carries this to k-NN, and Claim ⟦4.3.6⟧
argues that shared structure does not help.

**Setting.** Write s_i = q·x_i for the score of row i and 𝒩(τ) for the number of rows with s_i ≥ τ. A **staged read**
reads b_ℓ bytes of each surviving row at stage ℓ. After stage ℓ, row i has a sound interval [L_{i,ℓ}, U_{i,ℓ}] for s_i,
and it stops once t lies outside it. 𝒰_ℓ is the set of rows not stopped after stage ℓ, with 𝒰₀ every row. For a
non-match, U_{i,ℓ} − s_i is its **upper slack**. As in ⟪chapter 0, §0.6⟫, F̄ and f are the survival function and density
of the query's scores over the corpus distribution, χ = f/F̄ is the hazard rate, and F̄(t_N) = k/N.

**Lemma ⟦4.3.1⟧** (shell identity). [proved, unrefereed] The bytes read are Σ_ℓ b_ℓ·|𝒰_{ℓ−1}|. If every non-match has upper
slack U_{i,ℓ} − s_i between w⁻ and w⁺, then

    𝒩(t − w⁻) − 𝒩(t) ≤ |𝒰_ℓ ∩ non-matches| ≤ 𝒩(t − w⁺) − 𝒩(t).

*Proof.* A non-match is not stopped exactly when U_{i,ℓ} ≥ t, that is, when s_i ≥ t − (U_{i,ℓ} − s_i). ∎

Each level's work on the non-matches is therefore a **shell** count: the number of rows within that level's slack below
the threshold (figure ⟦4.1⟧).

**Proposition ⟦4.3.2⟧** (exponent of a shell). [proved, unrefereed] For rows drawn independently, the expected count
N·F̄(t_N − w) with slack w = w(N) satisfies

    d ln(N·F̄(t_N − w)) / d ln N = 1 − χ(t_N − w)/χ(t_N) + χ(t_N − w)·dw/d ln N.

*Proof.* F̄(t_N) = k/N gives dt_N/d ln N = 1/χ(t_N). Differentiate ln N + ln F̄(t_N − w(N)). ∎

The exponent has two sources of sublinearity. The first is the tail's shape, through the ratio of hazard rates at the
shell's edge and at the threshold. The second is slack that shrinks with N: with w ∝ N^(−ϑ) the last term is
−ϑ·w·χ(t_N − w), which is ϑ times the number of e-folds of density inside the slack.

**Corollary ⟦4.3.3⟧** (three tails). [proved, unrefereed] At a fixed slack w the shell's exponent is 0 for an exponential
tail (constant hazard), w/(w + s* − t_N) for a tail that ends at s* with F̄(s* − z) ∝ z^ν, and w/z_N to leading order in
large z_N for a Gaussian tail with the threshold z_N above the median in the units of w. Here s* is the essential
supremum of the query's scores and ν the tail index at the top of the range.

*Proof.* Put dw/d ln N = 0 in Proposition ⟦4.3.2⟧. A constant χ gives 1 − 1 = 0. For the power tail, χ(s* − z) = ν/z, so
1 − (s* − t_N)/(s* − t_N + w) = w/(w + s* − t_N). For a Gaussian tail in units of its standard deviation, χ(z) ≈ z for
large z, so 1 − (z_N − w)/z_N = w/z_N. ∎

**Theorem ⟦4.3.4⟧** (asymptotically linear). [proved, unrefereed] If scores are bounded above by s*, and every row's upper
slack at stage ℓ is at least w > 0 whatever N is, then for every fixed k the share of rows not stopped after stage ℓ has
a limit inferior of at least F̄(s* − w) > 0.

*Proof.* 𝒰_ℓ contains every row with t_N − w ≤ s_i < t_N. As k/N → 0, t_N → s*, so that set's share tends to
F̄(s* − w). ∎

Cosines are bounded, so Theorem ⟦4.3.4⟧ applies to every certificate whose slack does not shrink to zero: **every
fixed-slack level is asymptotically linear at fixed k**. With clusters of a fixed size the cluster radius falls as
N^(−1/n_int), with n_int about 20 the intrinsic dimension of the data, so the slack does shrink, but slowly. Two limits
follow [model]. For a query on the data manifold, slack and neighbour distance shrink together, and the count of rows
touched tends to a constant of the order C₁^(n_int) for some constant C₁, which no reachable N attains. For a query off
the manifold, as OOD queries are, the slack shrinks as N^(−1/n_int) and the exponent tends to 1 − ν/n_int.

**Proposition ⟦4.3.5⟧** (k-NN). [proved, unrefereed; in the interval model, where what has been read about a row is a set of
scores consistent with it] An algorithm that returns the exact k best rows must hold, for every other row, an upper
bound below τ_k. Its reads on the non-answers are therefore at least those of the threshold query at t = τ_k.

*Proof.* If some non-answer's upper bound is at least τ_k, its score can be raised above τ_k inside the set consistent
with what was read. That changes the answer without changing anything read, so the algorithm cannot yet return. ∎

Reading order and early termination can therefore save only the overshoot of the seed threshold over τ_k, measured at
5% to 22% of an oracle's bytes (Measured). The threshold results at k = 10 in §⟦4.4⟧ are the k-NN results up to that
factor.

**Claim ⟦4.3.6⟧** (shared structure does not rescue linearity). [sketch: gap named] In the family of schemes that form sound
intervals from each row's own stream plus shared summaries, total work is at least the sum over rows of the bits a
per-row code needs to bring its slack below that row's distance from the threshold, and by Theorem ⟦4.3.4⟧ that sum is
linear in N at fixed k once t_N has reached the top of the score range.

*Argument.* ⟪Chapter 2's Corollary 2.4⟫ says that a shared summary of B_s bits over N_g members is worth B_s/N_g bits a
member, and its ⟪Proposition 2.8⟫ (⟪chapter 1's Proposition 1.8.2⟫) that a grouping into K clusters is worth at most log₂K
bits a row. Reading it costs the query B_s bits, so shared structure does not lower the bits read per decided member.
*Gap, named by the source:* the floors are stated for mean widths under a distribution, not row by row, so the sum over
rows is not yet a theorem.

*Status and sources.* All from research/sublinear/REPORT.md §4. Lemma ⟦4.3.1⟧: Proposition 2 there (Editor's query ⟦2⟧).
Proposition ⟦4.3.2⟧: Proposition 3 (Editor's query ⟦3⟧). Corollary ⟦4.3.3⟧: stated after Proposition 3 without proof; the proof
lines are the editor's (Editor's query ⟦4⟧). Theorem ⟦4.3.4⟧: Proposition 4 (Editor's query ⟦5⟧); the on- and off-manifold
limits are "argued" there. Proposition ⟦4.3.5⟧: Proposition 5. Claim ⟦4.3.6⟧: "What follows"; the results it uses are
Corollary 2 of the consolidated proofs (⟪chapter 2's Corollary 2.4⟫) and Proposition 1 of `research/groupings/REPORT.md`
(⟪chapter 2's Proposition 2.8⟫, ⟪chapter 1's Proposition 1.8.2⟫).

*Measured* [measured]. The overshoot of the k-NN seed threshold over τ_k cost 5% to 22% of the bytes read by an oracle
that knows τ_k (research/knn-numpy/REPORT.md, 1M BioCLIP-2, n = 768, bytes excluding bases, as cited in
research/sublinear/REPORT.md §4; Editor's query ⟦15⟧).

### ⟦4.4⟧ Measured exponents and what changed them

How fast does the exact path's work grow with N on the data? This section measures it on nested subsamples of 1M
BioCLIP-2, for a first pass that decides rows from cluster data and keys alone and for a per-row read. It then reads off
the score tail that sets the exponents, lists what changed them, extrapolates to 10⁹ and gives the timed cost at 1M.

**The first pass** decides rows with nothing read per row, using four cuts. **Ball** cuts whole clusters by their
radius. **Range** uses the sorted key of Lemma ⟦4.4.1⟧. **Table** adds the support table, below. **Oracle** counts the rows
in clusters that hold both a match and a non-match, given each cluster's exact score extremes, and "oracle ±0.02" does
the same with the extremes known to ±0.02.

**Lemma ⟦4.4.1⟧** (the undecided rows of a cluster form one range). [proved, unrefereed] For unit q and unit x in a cluster
with centre direction m̂ and key â = x·m̂ (taken exact here),

    q·x ∈ (q·m̂)·â ± √(1 − (q·m̂)²)·√(1 − â²).

The upper bound is concave in â and the lower bound convex, so in a cluster sorted by â the undecided rows form one
contiguous range, found by two binary searches.

*Proof.* Write x = â·m̂ + x_⊥ and q = (q·m̂)·m̂ + q_⊥ with x_⊥, q_⊥ orthogonal to m̂. Then q·x = (q·m̂)·â + q_⊥·x_⊥,
and |q_⊥·x_⊥| ≤ ‖q_⊥‖·‖x_⊥‖ = √(1 − (q·m̂)²)·√(1 − â²). The function â ↦ √(1 − â²) is concave, so the upper bound
is concave and the lower bound convex. The rows with upper bound at least t form a superlevel set of a concave function,
which is an interval, and the rows with lower bound below t form a sublevel set of a convex function, which is also an
interval. The undecided rows are their intersection. ∎

⟪Chapter 1's Lemma 1.7.4⟫ is the current statement for the index: the same result for the stored key with a widening δ_â,
and for the support table's bound as well. It does not say at which end of the range the out rows or the in rows lie.
The bound above is ⟪chapter 1's Lemma 1.7.2 (i)⟫ at R = 1.

The **support table** stores, for anchor directions a′_j (here the K centres), the maximum and minimum over cluster c of
a′_j·x. For q = a′_j + (q − a′_j) the cluster's maximum of q·x is at most the stored maximum plus a bound on the maximum
of (q − a′_j)·x of the same annulus form, so the undecided set is again one range per cluster. ⟪Chapter 1's
Proposition 1.7.1⟫ and the "table plus remainder" bound of ⟪§1.7⟫ state the cut and the bound for the index as built. A
query reads one row of the table (2K bytes), storage is 4K² bytes, and maxima only grow on insert and stay valid after
delete.

**The per-row read** is a block ladder. It reads exact local PCA coordinates in dyadic blocks (1, 1, 2, 4, …, 256,
256), bounds the unread remainder block by block, and charges nothing for the row's own m·r and block norms. A row reads
blocks until it is decided, and coordinates stand in for bytes. One series grows the number of local bases with N
(12, 12, 12, 16, 32, 64) and the other keeps 12 bases at every N.

**What the measurements show** (figure ⟦4.2⟧, Measured). At k = 10 the range and table cuts and the per-row read grow as
N^0.79 to N^0.93 for OOD queries and N^0.49 to N^0.64 for in-distribution ones; the rest of the chapter refers to these
ranges. Deeper levels have lower exponents, as Proposition ⟦4.3.2⟧ predicts, because their smaller slack puts their shells
higher in the tail. As p falls the local exponents rise, which is Theorem ⟦4.3.4⟧ arriving. In-distribution queries are
already there: at any fixed width their shells grow as N^0.92 to N^0.95 (Measured), so their sublinearity in the first
pass comes entirely from slack that shrinks as clusters tighten around the query. Only knowing the query's own cluster
extremes changed the exponent by much. That is reachable for a repeated query direction, as one cached row of two bytes
a cluster per query (2 MB a query at 10⁹), valid for every threshold and every viewer through the viewer's mask, but
not for a fresh query.

![Figure ⟦4.2⟧: work at k = 10 against N, each series relative to its value at N = 31,250, log–log: the rows left by the range and table cuts, and the coordinates read with 12 bases. The dotted lines have slopes 1 and 0.5. Computed from the first-pass and per-row tables below [measured].](fig/4-work-vs-N.svg)

**Extrapolation to 10⁹.** [conjecture] Carrying two readings of each exponent (the fitted one, and the last doubling's)
from 1M to 10⁹ gives, for OOD queries at k = 10: 45% to 46% of rows undecided by the range (75% at 1M), 35% to 37% by
range and table (69%), 10 to 20 coordinates a row with 12 bases (47), and 2,000 to 7,000 rows under the oracle (3,000).
For in-distribution queries: 1.6% to 1.9% by the range (22%), 0.3% to 0.45% by range and table (9.3%), and 0.07 to
0.18 coordinates a row (2.9). A thousand times more data then costs roughly 200 to 400 times more per-row work for OOD
queries, and the first pass still touches a third to a half of the rows. If the tail has already ended, which the tail
table suggests is close, the true figures are nearer the upper ends.

*Status and sources.* Lemma ⟦4.4.1⟧: research/reading-less/REPORT.md §2, "C1", without a status label; the tag is the
editor's (Editor's query ⟦8⟧). It is part (d) of ⟪Lemma 1.7.4⟫ in its annulus case, which the range referee
(`program/kernel/referee-range.md`) found correct; whether its tag is raised is ⟪chapter 1's Editor's query 17⟫. The
support table: research/reading-less/REPORT.md §2. The runs and findings: research/sublinear/REPORT.md §5.1 to §5.6 and
§9; the extrapolation: §5.7, `extrap.py` → `extrap.txt`. The timed cost: design/system.md §4, §4.1 and §4.2 (Editor's
queries ⟦12⟧ and ⟦24⟧).

*Measured* [measured]. The exponents of §⟦4.4⟧'s main text come from the tables below, and only cached cluster extremes
change them much.

*Setup* (research/sublinear/REPORT.md §5.1). The 1M BioCLIP-2 sample (n = 768), with 369 OOD queries (text prompts) and
100 item queries (held out: their rows are removed, so the full set has 999,900 rows). `prep_sub.py` scores all 469
queries exactly and draws nested random subsamples of 31,250, 62,500, 125,000, 250,000, 500,000 and 999,900 rows. Each
subsample has its own spherical k-means with N/1,000 clusters, its own support table with the centres as anchors, and
its own local PCA bases. The rms residual falls with N as 0.507, 0.471, 0.441, 0.416, 0.394, 0.377 (N^(−0.086) overall,
N^(−0.066) over the last doubling). Exponents are least-squares slopes of log(mean over queries) on log N over the six
sizes, with 95% bootstrap intervals over queries, and "last doubling" is the slope from 500k to 1M. Everything is
counted and nothing is timed. Every bound was checked against the exact score wherever it was used, with 0 violations in
1.85·10⁹ interval checks in the zero-read run, 9.95·10⁹ in the two per-member runs and 7.5·10⁷ cluster-bound checks in
the hierarchy.

*The first pass*: the share of rows not decided with nothing read per row (§5.2, `zero.py` → `fit.txt`; 0 violations
in 1,848,439,684 interval checks).

| | 31k | 125k | 500k | 1M | Exponent [95%] | Last doubling |
|---|---|---|---|---|---|---|
| **OOD, k = 10**: t_N, sd above the median | 4.65 | 5.04 | 5.34 | 5.48 | | |
| Ball | 100% | 100% | 99.4% | 98.5% | 0.996 | 0.99 |
| Range | 97.1% | 87.0% | 79.3% | 75.3% | 0.929 [0.925, 0.934] | 0.93 |
| Range and table | 95.8% | 83.9% | 74.0% | 69.1% | 0.908 [0.901, 0.914] | 0.90 |
| Centres read under the table | 100% | 100% | 100% | 100% | 1.00 | 1.00 |
| Oracle | 6.3% | 2.0% | 0.64% | 0.30% | 0.115 [0.090, 0.138] | −0.09 |
| Oracle ±0.02 | 11.0% | 4.7% | 2.0% | 1.2% | 0.337 [0.309, 0.368] | 0.24 |
| **OOD, k = 1,000**: range and table | 100% | 97.0% | 87.7% | 82.7% | 0.944 [0.940, 0.949] | 0.91 |
| **Item (held out), k = 10**: t_N, sd above the median | 4.86 | 5.20 | 5.48 | 5.59 | | |
| Ball | 100% | 96.6% | 83.2% | 73.8% | 0.914 [0.900, 0.929] | 0.83 |
| Range | 76.8% | 48.6% | 29.0% | 22.2% | 0.643 [0.613, 0.678] | 0.62 |
| Range and table | 54.5% | 26.6% | 12.7% | 9.3% | 0.488 [0.421, 0.556] | 0.56 |
| Centres read under the table | 81% | 66% | 53% | 47% | 0.848 [0.798, 0.889] | 0.84 |
| Oracle | 4.6% | 1.6% | 0.54% | 0.32% | 0.223 [0.175, 0.268] | 0.27 |
| **Item (held out), k = 1,000**: range and table | 91.5% | 60.3% | 32.5% | 23.2% | 0.599 [0.537, 0.654] | 0.51 |

A thousandfold more data costs about 600 times more first-pass work for OOD queries at k = 10. Every centre is read at
every N for OOD queries, because the support table's anchors are never near them. The oracle count is nearly flat
because at k = 10 the matches sit in 2 or 3 clusters of 1,000 at every N. The support table here has as many anchors as
clusters at every N, which cannot hold at 10⁹; with 16 to 64 anchors the item-query exponent would sit between the
"range" and "table" rows (§5.2).

*The per-row read* (§5.3, `ladder.py` → `lfit.txt`, `lfit_g.txt`; 0 violations in 5,268,107,400 and 4,682,732,400
interval checks).

| Coordinates read per row of N | 31k | 125k | 500k | 1M | Exponent [95%] | Last doubling |
|---|---|---|---|---|---|---|
| OOD, k = 10, 12 bases | 74.4 | 66.8 | 55.1 | 47.3 | 0.873 [0.862, 0.882] | 0.78 |
| OOD, k = 10, bases growing | 74.4 | 66.8 | 46.3 | 35.9 | 0.793 [0.781, 0.805] | 0.63 |
| OOD, k = 1,000, 12 bases / growing | 190 | 139 | 99.9 / 87.8 | 83.5 / 67.0 | 0.766 / 0.703 | 0.74 / 0.61 |
| Item (held out), k = 10, 12 bases | 11.7 | 7.8 | 4.2 | 2.9 | 0.597 [0.566, 0.624] | 0.46 |
| Item (held out), k = 10, bases growing | 11.7 | 7.8 | 3.3 | 2.0 | 0.493 [0.461, 0.520] | 0.29 |
| Item (held out), k = 1,000, 12 bases / growing | 91.9 | 44.4 | 20.8 / 17.7 | 13.6 / 10.5 | 0.453 / 0.378 | 0.39 / 0.25 |

Coordinates read at fixed k grow as N^0.79 to N^0.87 for OOD queries and N^0.49 to N^0.60 for item queries. For OOD
queries at k = 10 with 12 bases, the share undecided after 0, 32 and 128 coordinates has exponents 0.930, 0.890
and 0.824. Deep levels of item queries reach the constant regime, since about 200 rows need more than 128 coordinates at
every N. The bases are fitted on the rows they code, which flatters the small-N costs (a group holds about 2,600 rows in
768 dimensions at 31k) and biases the fitted exponents upward, so the last-doubling column is the safer guide (§5.3).

*The score tail* (§5.4, OOD queries (text prompts) at the full 1M, `tail.py` → `tail.txt`). Under densification a fixed
k at a larger N is a smaller p, so reading the table left to right is reading N upward at fixed certificates.

| OOD queries, p = | 10⁻² | 10⁻³ | 10⁻⁴ | 10⁻⁵ | 10⁻⁶ |
|---|---|---|---|---|---|
| t_N, sd above the median (a Gaussian tail gives) | 3.01 (2.33) | 4.25 (3.09) | 4.98 (3.72) | 5.48 (4.26) | 5.87 (4.75) |
| Rows within 3 sd below t_N | 48.2% | 16.0% | 8.0% | 4.5% | 2.7% |
| Rows within 6 sd below t_N | 99.9% | 94.4% | 80.0% | 65.3% | 53.0% |
| Local exponent of the 3 sd shell in N | 0.47 | 0.69 | 0.74 | 0.79 | 0.77 |
| Local exponent of the 6 sd shell in N | 0.99 | 0.93 | 0.91 | 0.92 | 0.90 |

Each standard deviation of slack removed from a certificate cuts the rows it leaves by a factor of 3 to 4 and lowers its
exponent by about 0.05. At p near 10⁻⁵ the OOD shells hold 65% at 6 sd, 14% at 4 sd, 4.5% at 3 sd and 1.1% at 2 sd, with
exponents at k = 10 of 0.91, 0.79, 0.74 and 0.68 (Editor's query ⟦11⟧). The tail is heavier than Gaussian in position (5.5
sd where a Gaussian has 4.3) but steep at its top, since the 10th best of 1M is 0.4 sd below the best. The 1 sd shell's
local exponent rises from 0.26 at 10⁻² to 0.83 at 10⁻⁶. Item queries' shells grow as N^0.92 to N^0.95 at any fixed
width. The score sd is 0.040 (OOD) and 0.068 (item), and the best score is 5.9 and 6.0 sd above the median. The
intrinsic dimension seen from item queries is 21.6, 20.2 and 15.7 by the Levina–Bickel estimator at 20, 100 and 1,000
neighbours, 20.1 from the 10th-neighbour distance (which falls as N^(−0.050)), and 19 from the cluster radius law of
`research/groupings/REPORT.md`; seen from OOD queries it is 52 to 89.

*What changed the exponent.* Cached cluster extremes, the oracle rows: 0.12 (OOD) and 0.22 (item) with exact extremes,
0.34 (OOD) and 0.49 (item) with extremes to ±0.02; how often query directions repeat was not measured (§1, §5.2, §9).
The other levers changed the exponent by a few hundredths or only the constant; at k = 10, measured unless stated
(§5.2, §5.3, §5.6, §6; Editor's query ⟦10⟧):

| Candidate | Effect at k = 10 (OOD / item) |
|---|---|
| Clusters kept at 1,000 rows as N grows (K ∝ N) | about −0.04 of OOD exponent (inferred: at the fixed 1M clustering the range leaves 75.3% at k = 10 and 80.2% at k = 100, an exponent of 0.97 in k/N alone, against 0.93 with clusters that track N) |
| More local bases as N grows (12 → 64) | −0.06 to −0.10 of exponent; −24% / −31% coordinates at 1M; 64,000 bases at 10⁹ would take 150 GB as float32 |
| Tighter first certificate | about −0.05 of exponent per sd of slack removed (from the shell table; the M-norm key, which sorts a cluster's rows by ‖r‖ in the M⁻¹ norm of `research/groupings/REPORT.md` §3.3, not re-run across N) |
| Hierarchy over centres (fan-out about 4, 58,750 leaves, `tree.py`) | reads 129% / 66.5% of the leaf centres; rows under undecided leaves 82.3% / 22.5%; worse than a flat list for OOD queries |
| Idealised cap-filter hashing (`lsf.py`, an analytic expectation tuned per query) | OOD: 61% of N at 1M (exponent 0.89) with 256 table entries a row, 34% (0.81) with 4,096 entries (16 KB a row); item: 3.5% (0.45) and 1.6% (0.46) |
| Finer clusters, anchors for fresh OOD queries, group summaries, trees over rows | none; ruled out in earlier reports (finer clusters: radius ∝ K^(−0.053)) |
| Batched scans, result caches | constant only [model] |

The hierarchy fails because its cut is the ball bound and a ball's radius barely depends on the level. Hashing for OOD
queries matches the theory of §⟦4.2⟧ and does no better than the design's own first pass, at far greater storage. The
item-query optimum of the hash family sits at caps of about 10 to 11, which means of the order of 10²⁵ filters, so it is
a bound on the family and no design. With 16 entries a row no query gains over a scan (§5.6).

*Fixed thresholds on 200,000-row subsets* (denser than the 1M sample; research/reading-less/REPORT.md, headline,
`base.py`, `pair.py`; 200 item queries (in the corpus); 0 violations). The sorted range and the support table
cut the share of the dataset read and the share of rows touched:

| n = 768, threshold | 0.95 | 0.9 | 0.8 | 0.7 |
|---|---|---|---|---|
| Matches, share of rows | 1.07% | 3.73% | 7.90% | 15.97% |
| Dataset read: baseline replica / range / range and table (K = 200) | 0.564 / 0.347 / 0.306% | 0.870 / 0.687 / 0.560% | 1.868 / 1.782 / 1.466% | 5.336 / 5.305 / 5.118% |
| Rows touched: range / range and table | 20.1 / 12.6% | 38.1 / 17.8% | 72.6 / 39.4% | 89.0 / 76.4% |
| Entropy bound (Theorem ⟦4.1.1⟧) | 0.00044% | 0.0013% | 0.0027% | 0.0046% |

The baseline touches every row. A row at distance Δs below the threshold costs the baseline about C(t)/Δs bytes, with
C(t) ≈ 0.7, 1.5, 3 and 5.5 byte·cosine at the four thresholds, so at t = 0.95 the 0.56% of rows within 0.005 of the
threshold take 29% of the bytes (§1). With a perfect cluster summary only 3.7%, 6.3%, 10.7% and 25.0% of rows would
need reading, which places the weakness of cluster pruning in the bound rather than in the partition (§2).

*Timed cost at 1M* (design/system.md §4; 999,000 BioCLIP-2 rows, n = 768, f16; one pinned thread of a Ryzen 9 5900X
under WSL2, about ±5% noise from shared cores; `research/native-prototype/results/const/cmp.py` on
`rust/results/system/t_s4_{2,3,4}.out`; item queries (held out) and OOD queries (text prompts)):

| Answer | Item ms | Item B/row | Item full | OOD ms | OOD B/row | OOD full |
|---|---|---|---|---|---|---|
| 0.01% | 2.48 | 2.9 | 0.11% | 20.2 | 20.6 | 0.55% |
| 1% | 8.06 | 18.6 | 0.71% | 39.6 | 67.0 | 0.78% |
| 10% | 53.2 | 133.2 | 2.85% | 61.1 | 184.5 | 4.80% |
| 50% | 72.9 | 276.2 | 8.43% | 80.6 | 322.8 | 10.38% |

A plain f16 scan of every row takes 86 to 89 ms on the same machine, so the index is 35 times faster for item queries at
0.01% and 1.1 to 1.2 times faster at 50%. Large answers cost nearly a scan because almost every row must be read deep
enough to be decided: at a 50% item answer 91% of rows enter the first randomised level and 20% the last, and at a 1%
OOD answer 95% enter the first level and 46% reach 56 bytes. The fixed cost of 6 to 7 ms once most groups are open is
about 3 ms for 37.7 MB of int8 basis products, 1.8 to 1.9 ms for the cut over 6 MB of float64 centres, and 0.8 ms for
the rotations (design/system.md §4.2, `research/native-prototype/results/system/bd_p2c.out`). These are the fixed reads
§⟦4.1⟧ says the metric must count.

### ⟦4.5⟧ The visible set

How does the work grow with the size of a viewer's visible set V, for a fixed corpus and clustering? It is sublinear in
|V| only in the same weak sense as in N, on top of min(K, about |V|) centres (Measured), because work per visible row
rises as the set thins: the k-th best visible score is lower. Visible sets contiguous in id order (taxonomic slices)
read only the centres of the clusters they meet. An index built on a random visible set alone is no better than the
shared clustering, and below roughly 10⁴ to 10⁵ visible rows a scan of the visible set is the better plan. The
approximate path finds the same subsample property in its own units (chapter ⟦6⟧; §⟦4.7⟧ sets it beside the exact
path's).

*Status and sources.* research/sublinear/REPORT.md §5.5 and §1 (Editor's query ⟦19⟧).

*Measured* [measured]. Work grows as |V|^0.84 (OOD) and |V|^0.59 (item) in coordinates, and rows touched as |V|^0.96
and |V|^0.81. Random visible subsets of the 1M clustering, with k = 10 inside the subset and cluster extremes over all
rows; 369 OOD queries (text prompts) and 100 item queries (held out) (research/sublinear/REPORT.md
§5.5, `zero.py`, `ladder.py`):

| Visible rows | 977 | 15,625 | 62,500 | 250,000 | 999,900 | Exponent in \|V\| |
|---|---|---|---|---|---|---|
| Clusters holding a visible row (OOD centres read) | 548 | 999 | 999 | 999 | 999 | 0 above about 5,000 |
| OOD: not decided by range | 94.7% | 85.4% | 81.5% | 78.1% | 75.3% | 0.97 |
| OOD: coordinates per visible row | 115 | 61.8 | 50.3 | 42.1 | 35.9 | 0.836 [0.822, 0.847] |
| OOD: oracle with extremes over all rows (rows) | 150 | 413 | 786 | 1,502 | 3,026 | 0.47 |
| Item: not decided by range and table | 46.7% | 20.6% | 14.9% | 11.8% | 9.3% | 0.81 |
| Item: coordinates per visible row | 36.0 | 8.6 | 4.9 | 3.2 | 2.0 | 0.593 [0.560, 0.623] |

Contiguous visible sets read the centres of 10, 44, 144 and 375 clusters for 977, 15,625, 62,500 and 250,000 visible
rows, and their coordinates grow as |V|^0.67 for OOD queries at k = 10. At 31,250 visible rows, an index built on the
set alone, with its own 31 clusters, leaves 97.1% undecided by range and reads 74.4 coordinates a row, while the shared
999 centres leave 83.3% and read 55.6; counting a centre as 768 coordinates, the totals are 2.35M and 2.51M.

### ⟦4.6⟧ Dimension

The cost law of §⟦4.3⟧ does not mention the dimension n. It acts through two numbers: each level's slack in units of the
query's score sd, and the tail's shape in the same units.

**Slack grows with the effective dimension** [model; Editor's query ⟦17⟧]. With nothing read, the bound on Δ·r is
‖Δ‖·‖r‖ and its typical value is that divided by √n_eff, so the zero-read slack is about √n_eff within-cluster sd,
which the source says holds whatever the model. More dimensions therefore put the first pass further into the bulk and
move its exponent toward one. A randomised level at a fixed number of bits a dimension keeps a fixed slack in sd units,
so bytes a row scale with n and the share of the vector read stays roughly constant.

**Fewer dimensions leave less room in the tail** [model], as computed on a proxy that projects corpus and queries on the
top n principal directions and renormalises, which is a truncation of one model rather than another model:

| n | OOD: t_N at p = 10⁻⁵, sd above the median | OOD: within 3 sd | OOD: within 6 sd | Item (held out): local dimension (20 neighbours) | Item (held out): C_exp |
|---|---|---|---|---|---|
| 32 | 3.76 | 25.1% | 99.6% | 15.2 | 962 |
| 96 | 4.98 | 6.3% | 85.2% | 18.6 | 1,857 |
| 256 | 5.42 | 4.6% | 68.3% | 21.3 | 3,596 |
| 768 | 5.48 | 4.5% | 65.3% | 21.6 | 4,050 |

A low dimension leaves fewer standard deviations between the bulk and the best matches, so a certificate of a given
slack in sd units decides less, which is consistent with GloVe-100 touching 96% of rows in research/knn-numpy/REPORT.md.
The rows' intrinsic dimension is 15 to 22 whatever the ambient dimension, so the low-dimension guarantees of §⟦4.2⟧ stay
vacuous across the range. The conditional lower bound of Proposition ⟦4.2.1⟧ needs only n = ω(log N), which every dimension
from 100 to 5,000 satisfies, and the hashing exponent 1 − s_m² depends on the matches' cosine against the background and
not on n. No second embedding model and no native large dimension were run.

*Status and sources.* research/sublinear/REPORT.md §7, where the slack is "argued" and the proxy is `dims.py`,
`tail_32.txt`, `tail_96.txt`, `tail_256.txt`.

*Measured* [measured]. At n = 1,024 (BioCLIP-2.5 ViT-H/14, 200,000 rows, `agent3b/data1024/`, item queries (in
the corpus)) the range and table read 0.159% to 0.419% of the dataset at thresholds 0.95 to 0.7 and touch 5.0% to
12.8% of rows (research/reading-less/REPORT.md, headline).

### ⟦4.7⟧ The exact and approximate laws compared

The approximate k-NN path returns k rows to a target recall and certifies nothing, so neither Proposition ⟦4.3.5⟧ nor
Theorem ⟦4.3.4⟧ applies to it. Its read obeys a law measured on four datasets in its own units (rows of the clusters
read, with search inside a read cluster exact), stated in chapter ⟦6⟧: with n̄ = N/K rows per cluster, the rows read to
a fixed recall fit rows ∝ n̄^u·N^v, and since u + v is 0.9 to 1, the share of the corpus read depends on K and hardly on
N, Φ(K) ∝ K^(−u) [measured]. This section sets that law beside the exact path's.

**The two laws compared.** They count different things on different data, so their exponents can be set side by side
but not subtracted.

- **Units and data.** The exact path's exponents count rows touched and coordinates read in each row's own stream, at a
  fixed k, on BioCLIP-2 (n = 768) with in-distribution and OOD queries. The approximate law counts every row of every
  cluster read, to a mean recall, on glove, yahoo, LAION text and sift. Both use nested random subsamples, so both model
  densifying growth.
- **Exponents.** At fixed cluster size (K ∝ N) the exact path's range and table cuts and per-row read grow at k = 10
  with the exponents of §⟦4.4⟧, and the approximate read with N^v as above. On LAION's text queries, the approximate
  path's OOD case, v is 0.39 at recall 0.95 and 0.60 at 0.99.
- **Asymptotics.** The exact path has a theorem: every fixed-slack level is asymptotically linear (Theorem ⟦4.3.4⟧), and
  k-NN costs at least the threshold query at τ_k (Proposition ⟦4.3.5⟧). The approximate path has no such result in the
  sources. Its fitted v rises with the recall target on every dataset, but no source fits an exponent at recall 1.
- **Where the sublinearity comes from.** In both, much of it comes from a partition that refines as N grows. At the
  fixed 1M clustering the exact path's range cut has an exponent of 0.97 in k/N, against 0.93 with clusters that track N
  (§⟦4.4⟧), and the approximate share Φ(K) depends on K and hardly on N.
- **Visible sets.** Both find that a random visible set behaves as a smaller corpus with the same partition (§⟦4.5⟧ and
  chapter ⟦6⟧).

*Status and sources.* `vexact-visitorder: research/visit-order/hierarchy/layered.md` (`layered.md` below): §0, §1 and
§2 for the law (it writes γ and η for u and v, and S for n̄); its measurements, and the model at 100M and 1B of §8.1,
are in chapter ⟦6⟧. Whether N^v is a floor for centre-keyed hierarchies is Editor's query ⟦14⟧.

### ⟦4.8⟧ Cluster size against N

How large should clusters be as N grows? Three sources set the size, each optimising a different quantity, and they do
not agree for the exact path at large N (Editor's query ⟦13⟧).

**The exact path's exponent.** Clusters kept at 1,000 rows as N grows (K = N/1,000) are part of every measured exponent
of §⟦4.4⟧, and are worth about 0.04 of the OOD exponent, a share inferred from the measurements [model]. Over the 1.5
decades measured, the rms residual falls as N^(−0.086), and the cluster radius at fixed size falls as N^(−1/n_int) with
n_int about 20, which slows the approach to Theorem ⟦4.3.4⟧'s linear limit. Finer clusters at fixed N gain little, since
their radius falls only as K^(−0.053). This source recommends keeping clusters near 1,000 rows as N grows.

**The exact path's time at 1M.** Larger clusters cut the per-cluster phases roughly in proportion to K, but the cut then
prunes less and part of the saving goes back to per-row work, so small in-distribution answers lose (Measured). From the
profiled phases the source models an OOD query as G × 0.12 ms for groups, K × (3 + 8 to 17) µs for clusters, 11 ns a
row-level and the full vectors, so at fixed rows a cluster the cluster and row terms grow linearly in N [model]. It
recommends about 4,000 rows a cluster with 64 groups and the 16/32 deterministic schedule, two deterministic levels
ending at 16 and 32 B in place of six (OOD −18% to −33%, in-distribution −10% to −23%). At 200,000 rows the support
table's rows touched rise with cluster size (Measured).

**The approximate path.** Rows read grow as n̄^u with u = 0.2 to 0.7 across the fits of chapter ⟦6⟧ (0.41 to 0.62 at
k = 10, recall 0.95), so a larger cluster costs reads, while a smaller one costs centres. The build rule
(`fit::per_cluster_by_n`) sets n̄ ∝ √N, 2,000 rows a cluster at 1M (chapter ⟦6⟧ gives 100M and 1B), under which the
read grows as N^(u/2+v). `layered.md` proposes leaves of 2,000 rows under clusters larger than that from 8M rows on,
which is the only candidate there that changes the exponent, from N^(u/2+v) to N^v. The approximate path would read
leaves while the exact path keeps its large clusters, and the leaves need exact queries timed on such a build before
adoption. Their gain is [model] at 100M and 1B, and was measured in that shape at 1M as 4 to 9 times fewer rows than
reading parents whole.

*Status and sources.* The exponent: research/sublinear/REPORT.md §4, §5.1, §5.6, and §9 for the recommendation. The
time at 1M and its model: research/native-prototype/REPORT_CLUSTERSIZE.md ("Extrapolation" for the model). Rows touched
at 200,000 rows: research/reading-less/REPORT.md §2. The approximate path: `layered.md` §0.

*Measured* [measured]. At 1M, clusters of 4,000 rows are faster in most cells and slower for small in-distribution
answers; at 200,000 rows larger clusters touch more rows.

- On 999,000 BioCLIP-2 rows, one pinned core of a 4-core AVX-512 Xeon VM, median over 3 runs of the median over 20
  queries, two repeats with 0% to 7% spread on the baseline; OOD queries (text prompts) and item queries
  (research/native-prototype/REPORT_CLUSTERSIZE.md; `results/clustersize/`, `tools/fit.py`, `src/run2.rs`). All
  fits gave 0 wrong rows against brute force. At OOD 0.01%, P16 removes 8.4 ms of per-cluster work and adds 4.8 ms of
  per-row work, with 32% more rows entering the first level.

  | Fit | rows a cluster | K | groups | OOD 0.01% | OOD 1% | OOD 50% | item 0.01% | item 1% | item 50% |
  |---|---|---|---|---|---|---|---|---|---|
  | base | 1,000 | 999 | 64 | 31.8 ms | 62.6 | 122.4 | 2.5 | 13.8 | 113.5 |
  | P4 | 4,000 | 250 | 64 | −17% | −13% | −8% | −9% | +16% | −8% |
  | P16 | 16,000 | 62 | 62 | −10% | −12% | −13% | +79% | +43% | −11% |

- At 200,000 rows and thresholds 0.95, 0.9, 0.8 and 0.7, the support table's rows touched are 17.5%, 26.7%, 57.8% and
  85.8% with 4,000 rows a cluster, 12.6%, 17.8%, 39.4% and 76.4% with 1,000, and 9.4%, 13.4%, 27.1% and 64.5% with 250
  (research/reading-less/REPORT.md §2; item queries (in the corpus)).

### Open

- **Row-by-row floors** for Claim ⟦4.3.6⟧, in place of floors for mean widths [research/sublinear/REPORT.md §4, §10].
- **Unconditional separation** of polylogarithmic from linear exact search [cited; research/sublinear/REPORT.md §3.1].
- **Exponents beyond 1M**: one sample of 20 dense taxonomic slices over 1.5 decades; growth by unrelated content and
  the M-norm key across N untested [research/sublinear/REPORT.md §10].
- **Cached cluster extremes**: how often query directions repeat [research/sublinear/REPORT.md §9].
- **The approximate law at 100M and beyond**: u and v on Deep1B or BigANN/SIFT1B slices at 10M and 100M, and on
  LAION-100M or MS-Turing 100M, decide whether leaves matter more (v under 0.3) or less (u under 0.3)
  [`layered.md` §8.1].
- **A floor for centre-keyed hierarchies**: `layered.md` §0 and §2 file "N^v is the best exponent" under [measured]; it
  is an inference from fits, open until the PI rules (Editor's query ⟦14⟧).
- **The approximate exponent as recall rises**: whether v tends to one as recall tends to 1; no source addresses it.
- **Dimension**: no second embedding model or native large dimension; only a PCA truncation of one model
  [research/sublinear/REPORT.md §7].
- **Cluster size for the exact path at scale**: the linear-in-N time model of
  research/native-prototype/REPORT_CLUSTERSIZE.md is unmeasured beyond 1M; sizes between 1,000 and 4,000 or 4,000 and
  16,000 were not timed.

### Editor's queries

1. **Proposition ⟦4.2.1⟧, degenerate vectors.** The map needs |a| ≥ 1 and |b| ≤ n − 1. The zero vector of A and the
   all-ones vector of B are trivial cases that the source does not treat. The source also leaves η′ (its δ′)
   unspecified; the factor n is N^(o(1)) when n is polylogarithmic in N, so any η′ < λη works then. Neither point
   changes the result.
2. **Lemma ⟦4.3.1⟧, lower bound.** The lower bound 𝒩(t − w⁻) − 𝒩(t) ≤ |𝒰_ℓ ∩ non-matches| needs every row with small slack
   at stage ℓ to have survived the earlier stages, which holds when the intervals are nested across stages (or the
   slack is measured on their running intersection). The source's one-line proof does not state this.
3. **Proposition ⟦4.3.2⟧ and the shell.** Proposition ⟦4.3.2⟧ is the exponent of N·F̄(t_N − w), which counts the k matches with
   the shell, while Lemma ⟦4.3.1⟧'s shell excludes them. The two agree when the shell is much larger than k. The
   proposition is also about an expected count, while the measurements fit counts.
4. **Corollary ⟦4.3.3⟧.** The source states the three tail cases as consequences of Proposition 3 without proof; the proof
   lines here are the editor's. The Gaussian case holds only to leading order in large z_N, because the Gaussian hazard
   rate is z only asymptotically, and the source states it as an equality. The statement here now says "to leading
   order"; the tag is the source's and the PI may prefer [sketch: gap named] for the Gaussian case.
5. **Theorem ⟦4.3.4⟧.** The proof works with the population threshold t_N rather than the empirical k-th best score, and
   with the population share rather than the sample share. A statement about the sample share needs a law of large
   numbers (or Glivenko–Cantelli) step and the assumption that F̄ has no atom at s*. The source does not say whether
   the limit inferior holds almost surely or in expectation.
6. **Theorem ⟦4.1.1⟧.** The source writes "E[bits] ≥ H(S(t)|q) − h(ε) − εN = N·h(p)", an equality that drops the h₂(ε) + εN
   terms. The statement here keeps them; they are negligible when ε is far below h₂(p). The bound also assumes rows
   match independently, so it is a bound over a distribution of corpora. research/reading-less/REPORT.md is marked "not
   independently verified".
7. **Proposition ⟦4.2.2⟧.** The source's proof is a one-line reduction to INDEX, and the model (what the summary answers,
   for which sub-collections and which τ) is not spelled out. The proof here is the editor's reading of that line.
8. **Lemma ⟦4.4.1⟧.** research/reading-less/REPORT.md gives the annulus bound and the concavity argument without a status
   label. The tag [proved, unrefereed] was assigned by the editor from the argument the source gives, and the PI may
   prefer to keep it untagged or move it to ⟪chapter 1⟫, where ⟪Lemma 1.7.4⟫ carries the same tag from other sources
   (`research/combined-design/REPORT.md` item 2, `research/origins/DESIGN.md` §3).
9. **Label mapping.** The sources label claims proved, measured, cited, argued, conjectured, derived and estimated.
   "Argued" in research/sublinear/REPORT.md (the dimension slack, the on- and off-manifold limits, batching and caches)
   was mapped to [model] where the argument is a derivation under a stated model of the data; its "What follows"
   paragraph was mapped to [sketch: gap named] because the source names the gap. "Derived" and "estimated" in
   `layered.md` were mapped to [model].
10. **Hashing exponents within research/sublinear/REPORT.md.** Section 3.4 quotes 0.81 to 0.93 for OOD queries (text)
    and the summary table of §6 gives 0.81–0.93 (text) and 0.45–0.70 (item), with 34% to 79% and 1.6% to 26% of rows.
    The table of §5.6 shows text 0.81 to 0.89 and item 0.45 to 0.46, with 34% to 61% and 1.6% to 3.5%. The wider
    ranges may include configurations not tabulated (for example 16 entries a row, or the grid limit of 6 in
    `lsf_grid6.log`); this chapter reports the §5.6 table.
11. **Shell exponents within research/sublinear/REPORT.md §5.4.** The table gives a local exponent of 0.79 for the 3 sd
    shell at p = 10⁻⁵, while the text quotes exponents at k = 10 of 0.79 at 4 sd and 0.74 at 3 sd. The text's figures
    may be fits over the measured N range rather than local exponents at p = 10⁻⁵; the source does not say.
12. **Different rows and machines.** research/sublinear/REPORT.md uses 999,900 rows, design/system.md and
    research/native-prototype/REPORT_CLUSTERSIZE.md 999,000, and research/reading-less/REPORT.md denser 200,000-row
    subsets. design/system.md times on a Ryzen 9 5900X (AVX2) and research/native-prototype/REPORT_CLUSTERSIZE.md on a
    4-core AVX-512 Xeon VM, so their milliseconds cannot be compared.
13. **Three cluster-size rules.** research/sublinear/REPORT.md recommends about 1,000 rows a cluster at every N, for the
    exact path's exponent; research/native-prototype/REPORT_CLUSTERSIZE.md recommends about 4,000 at 1M, for the exact
    path's time; `layered.md` uses the build rule n̄ ∝ √N (2,000 at 1M) and keeps "the exact path's large clusters"
    while adding 2,000-row leaves for the approximate path. The sources do not reconcile these for the exact path at
    large N.
14. **A floor stated under a measured heading.** `layered.md` §2 is headed [measured] but includes the statement that
    N^v is the best exponent any hierarchy keyed by centre and spread reaches on these data. That is an inference from
    the fits. It appears here under "Open" with the source's label stated beside it, rather than retagged as a
    conjecture, because the rules do not let the editor change a source's status; the PI should rule on it.
15. **Overshoot of the k-NN seed.** Proposition ⟦4.3.5⟧'s 5% to 22% is quoted by research/sublinear/REPORT.md from
    research/knn-numpy/REPORT.md, which is not a source of this chapter; research/knn-numpy/REPORT.md gives it in bytes
    excluding bases on 1M BioCLIP-2. The same report says "cost is linear in N" for exact k = 10 on the strength of the
    share of rows touched at one size, which the fitted exponents of §⟦4.4⟧ refine.
16. **Which baseline is 1,200 to 1,900 times above the entropy bound.** research/reading-less/REPORT.md §1 gives the
    ratio without naming the baseline. Read against its own 200,000-row table (baseline replica 0.564% to 5.336%, bound
    0.00044% to 0.0046%), the ratios are about 670 to 1,280. The 1,200 to 1,900 agrees roughly with the
    research/origins/FINDINGS.md 1M baseline against h₂(p)/(16n) at that table's match shares, but the source does not
    say so.
17. **Dimension slack: "whatever the model".** research/sublinear/REPORT.md §7 marks the √n_eff slack "argued" and says
    it holds "whatever the model", yet gives no derivation of the 1/√n_eff factor. The tag [model] (from "argued")
    needs a stated model, which the source does not give; [sketch: gap named] may fit better.
18. **Which term leads under 1% visible sets.** `layered.md` §8.1's summary table says the centre scan is the largest
    term of "levels" at 1% visible (55 to 70% at 100M for n ≥ 384, 50 to 80% at 1B), but its own rows for glove
    (n = 128) give tables 1.6 MB against centres 0.8 MB at 100M, and codes 4.4 MB and tables 2.3 MB at 1B with centres
    not among the two largest terms. The chapter follows the rows. (The model and its rows are now in chapter ⟦6⟧.)
19. **The OOD exponent of rows touched in |V|.** research/sublinear/REPORT.md §1 gives 0.96; its §5.5 table gives 0.97
    for the share not decided by the range. The chapter quotes both where the source does; the source does not say
    whether they are different fits.
20. **Pestov's status.** research/sublinear/REPORT.md §3.4 marks ref. 12 **cited** ("abstract only"), and its reference
    list says "abstract, partly paraphrased". The chapter keeps the source's [cited], and the PI may wish to have stage
    0's library check it.
21. Moved to chapter ⟦5⟧, query ⟦1⟧.
22. Moved to chapter ⟦5⟧, query ⟦2⟧.
23. Moved to chapter ⟦5⟧, query ⟦3⟧.
24. **§⟦4.4⟧'s timed cost and the mixed builds.** §⟦4.4⟧ quotes design/system.md §4.1's entering shares (91% and 20% at
    item 50%) beside the fixed costs from `bd_p2c.out`. The referee (§4.1) finds that §4.1 is the final build and
    `bd_p2c.out` the p2c build, which sends more rows deeper, so any per-row cost derived from the two together is
    biased; §⟦4.4⟧ does not divide one by the other, but a reader may. The OOD 1% sentence of §⟦4.4⟧ ("95% enter the
    first level and 46% reach 56 bytes") uses "first level" for the candidate share, where chapter ⟦5⟧ uses "first
    randomised level" for 56 B.
25. Moved to chapter ⟦5⟧, query ⟦4⟧.
26. Moved to chapter ⟦5⟧, query ⟦5⟧.
27. Moved to chapter ⟦5⟧, query ⟦6⟧.

### Symbols

The symbols of ⟪chapter 0⟫ apply. This chapter adds the following, each defined where it is first used, and gives the
source's letter where it differs.

| Symbol | Meaning |
|---|---|
| W(N; k) | the work of one query at answer size k, counted in one of three units: centres read, rows touched (any byte of the row read), or coordinates (or bytes) read |
| β | an exponent of work in N, W = O(N^β) |
| p | the answer fraction k/N; in Theorem ⟦4.1.1⟧, the probability that a row matches |
| h₂(p) | binary entropy in bits, −p log₂ p − (1 − p) log₂(1 − p), as in ⟪chapter 2⟫ (the sources write h(p)) |
| B_s, N_g | in Claim ⟦4.3.6⟧, the bits of a shared summary and the number of rows sharing it, as in ⟪chapter 2's Corollary 2.4⟫ (the source writes B and M) |
| H(·) | in Theorem ⟦4.1.1⟧ only, an entropy in **bits**, so that it compares with bits read (⟪chapter 0⟫'s H is in nats) |
| η, η′, c_b, λ | in Proposition ⟦4.2.1⟧ only: the query-time saving N^(1−η) and the resulting OV saving N^(2−η′), the build-time exponent N^(c_b), and the piece size N^λ (the source writes δ, δ′, c, γ) |
| s_m | in the hashing bound, the matches' cosine against a background at cosine 0 (the source writes τ) |
| μ_D, σ_D | the mean and standard deviation of a distance histogram (the source writes μ, σ) |
| D′ | the dimension of a point set in the range-searching bounds (the source writes D) |
| C₁ | an unspecified constant in the on-manifold limit after Theorem ⟦4.3.4⟧ (the source writes C) |
| e_i | in Proposition ⟦4.2.2⟧, the margin by which row i exceeds every other row of its cluster in direction r̂_i |
| s_i | the score q·x_i of row i |
| 𝒩(τ) | the number of rows with s_i ≥ τ (the source writes n(τ)) |
| [L_{i,ℓ}, U_{i,ℓ}] | the sound interval for s_i after stage ℓ of a staged read |
| b_ℓ | bytes per row of stage ℓ |
| 𝒰_ℓ | the rows not stopped after stage ℓ, with 𝒰₀ every row (the source writes A_ℓ) |
| w⁻, w⁺ | bounds on the upper slack U_{i,ℓ} − s_i of the non-matches at stage ℓ |
| s* | the essential supremum of a query's scores over the corpus distribution |
| ϑ | the rate at which a slack shrinks, w ∝ N^(−ϑ) (the source writes η) |
| ν, z | the tail index at the top of the score range, F̄(s* − z) ∝ z^ν as z → 0 (the source writes a) |
| z_N | the height of t_N above the median, in the units of w, for a Gaussian tail |
| â | the key x·m̂ of row x in its cluster, m̂ = m/‖m‖, as in ⟪chapter 1⟫, here taken exact (the source writes a) |
| n_int | the intrinsic dimension of the data (the source writes D) |
| C_exp | the expansion constant, the factor by which a ball's count grows when its radius doubles (the source writes c) |
| C_apx | the approximation factor of an approximate near-neighbour problem (the source writes c) |
| ξ_q, ξ_u | hashing exponents: query time N^(ξ_q) and space N^(1+ξ_u) (the source writes ρ_q, ρ_u) |
| V | a viewer's visible set |
| n̄ | rows per cluster, N/K (`layered.md` writes S) |
| u, v | the exponents of the approximate law, rows read ∝ n̄^u·N^v (`layered.md` writes γ, η) |
| Φ(K) | the share of the rows the approximate order reads at K clusters (`layered.md` writes φ(K)) |

### Concordance

The chapter was reordered and renumbered on 24 November 2026; files written before then use the old numbers. Old §4.9
became chapter ⟦5⟧, and the law of old §4.7, its measurements and its model at 100M and 1B moved to chapter ⟦6⟧. Editor's
queries keep their numbers; queries 21, 22, 23, 25, 26 and 27, on old §4.9, moved to chapter ⟦5⟧ as its queries ⟦1⟧ to
⟦6⟧. The figures keep their numbers. The Content column gives the old titles.

| Old | New | Content |
|---|---|---|
| §4.1 | §⟦4.1⟧ | What "sublinear" should mean |
| Theorem 4.1 | Theorem ⟦4.1.1⟧ | entropy bound |
| §4.2 | §⟦4.2⟧ | Lower bounds |
| Proposition 4.2 | Proposition ⟦4.2.1⟧ | a fast threshold index solves OV |
| Proposition 4.3 | Proposition ⟦4.2.2⟧ | summaries cannot be small |
| §4.3 | §⟦4.3⟧ | The cost law of the design |
| Lemma 4.4 | Lemma ⟦4.3.1⟧ | shell identity |
| Proposition 4.5 | Proposition ⟦4.3.2⟧ | exponent of a shell |
| Corollary 4.6 | Corollary ⟦4.3.3⟧ | three tails |
| Theorem 4.7 | Theorem ⟦4.3.4⟧ | asymptotically linear |
| Proposition 4.8 | Proposition ⟦4.3.5⟧ | k-NN |
| Claim 4.9 | Claim ⟦4.3.6⟧ | shared structure does not rescue linearity |
| §4.4 | §⟦4.4⟧ | Measured exponents and what changed them |
| Lemma 4.10 | Lemma ⟦4.4.1⟧ | the undecided rows of a cluster form one range |
| §4.5 | §⟦4.5⟧ | The visible set |
| §4.6 | §⟦4.6⟧ | Dimension |
| §4.7 | chapter ⟦6⟧ | The approximate mode: the law of the read (the law, its Measured block, the model at 100M and 1B) |
| §4.7, "The two laws compared" | §⟦4.7⟧ | The exact and approximate laws compared |
| §4.8 | §⟦4.8⟧ | Cluster size against N |
| §4.9 | chapter ⟦5⟧ | Spending a row's bytes: the hand-over, the rate–margin law and the price of a scalar; its opening opens chapter ⟦5⟧ |
| §4.9.1 | §⟦5.1⟧ | The model |
| §4.9.2 | §⟦5.2⟧ | The hand-over from deterministic to randomised levels |
| §4.9.3 | §⟦5.3⟧ | The rate–margin law for bytes read |
| §4.9.4 | §⟦5.4⟧ | The price of a stored scalar |
| §4.9.5 | §⟦5.5⟧ | The first randomised level with the scalars charged |
| §4.9.6 | §⟦5.6⟧ | What survives as a candidate, and what is withdrawn |
| Figure 4.1 | Figure ⟦4.1⟧ | the shells (`fig/4-shells.svg`) |
| Figure 4.2 | Figure ⟦4.2⟧ | work against N (`fig/4-work-vs-N.svg`) |
