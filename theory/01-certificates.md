# 1. Deterministic certificates

A query is a unit vector q and a threshold t. For every visible row x the index must decide whether q·x ≥ t, and it
must never decide wrongly. Each row is stored as a sequence of progressively finer descriptions (chapter 0, §0.2), and
reading each one costs bytes. The aim is to decide each row after reading as little of it as possible.

Every step of a query works in the same way. From what it has read, the query computes an interval that is guaranteed
to contain q·x, called a **certificate**. If the whole interval is at or above t, the row is **in**. If the whole
interval is below t, the row is **out**. Otherwise the row is **undecided**, and the query reads more of it
(figure 1.1). With a tolerance d > 0 (chapter 0), the test for in is against t − d.

![Figure 1.1: a certificate and the three outcomes, with tolerance d = 0](fig/1-certificate.svg)

The certificates of this chapter are **deterministic**: by design, an in or out decision is correct for every query
and every row, whatever the build's seed ω. §1.2 and §1.6 prove the build's floating-point allowances under stated
conditions and name those the code does not assert, and §1.9 records where the build is defective. Chapter 3 covers the later levels, whose certificates are **randomised**. Each of
those can be wrong, but only with a small probability over ω.

**Two parts.** A certificate can draw on two sources of information, and the chapter has a part for each.

- **Part I, the per-row certificate (§1.1–1.6).** The query reads a row's own code, a few bytes at a time, and bounds
  the part of the score it has not yet read. Almost all the work is done here. Part I asks how a few stored numbers can
  bound the unread part at all, which coordinates make the bound tightest, and whether the index can evaluate the bound
  in integer arithmetic without losing soundness.
- **Part II, deciding rows without reading their codes (§1.7–1.8).** The query uses data stored once per cluster,
  together with each row's 16-bit key, to decide some rows before reading any of their code. Part II asks what can be
  decided this cheaply, and why it can never do much more.

§1.8 links the two parts. Knowing a row's cluster is worth at most log₂K ≈ 10 bits of that row's code (Proposition
1.8.2), and a summary shared by N_g rows at most its size over N_g bits per row, so the investment has to go into
per-row codes. The measurements agree. At a 1% answer, the Part II steps leave about 90–95% of rows undecided for OOD
queries (text prompts) and about half for in-distribution ones (item queries; Editor's query 3 records the spread, and
one source that gives 22%). Part I comes first, although a query runs Part II first, because the per-row
certificate is the central idea and the cluster-level steps make most sense once the reader knows what they save
(figure 1.2).

![Figure 1.2: the path of a query through the steps of chapters 1 and 3](fig/1-query-path.svg)

OOD queries are hard for both parts, for different reasons. In Part I, the weights and the basis are fitted at build
time to a profile of query offsets, and a query cannot re-weight afterwards (Proposition 1.2.4). An OOD query's offsets
fall outside a profile fitted to the rows, so its interval is wider. Adding a sample of the expected queries to the
profile recovers much of the loss (§1.3). In Part II, the steps work only when the query is close to some centre or
anchor (Proposition 1.8.1), and the measured OOD queries are close to none (§1.7, Measured). Proposition 1.8.3 limits what more
anchors could recover.

**Map of results.**

| Section | Question | Results |
|---|---|---|
| §1.1 | Which part of the score is unknown once the key is read? | Lemmas 1.1.1, 1.1.2; Proposition 1.1.3 |
| §1.2 | How does one stored number per level bound that part? | Propositions 1.2.1, 1.2.4, 1.2.5; Lemma 1.2.2; the certificate as built, 1.2.3, and its f32 form, Theorem A |
| §1.3 | Which coordinates make the bound tightest? | Proposition 1.3.1; Corollary 1.3.2 |
| §1.4 | What are the codes? | a description |
| §1.5 | How far are they from chapter 2's floors? | comparisons |
| §1.6 | Is the integer evaluation sound? | Theorem 1.6.4, with Lemmas 1.6.1–1.6.3 and 1.6.5 and Propositions 1.6.7–1.6.8; integer decisions against the score; the full-vector bound |
| §1.7 | What can be decided from cluster data and the key? | Proposition 1.7.1; Lemmas 1.7.2–1.7.4; Proposition 1.7.5; Remark 1.7.6 |
| §1.8 | What can cluster-level information buy at most? | Propositions 1.8.1–1.8.3; Remark 1.8.4 |
| §1.9 | What is wrong in the build? | eight defects: six repaired at 041729cf3, defect 7 open and analysed, defect 8 changed |
| §1.10 | Prior work | |

Unless a passage says otherwise, "the index" is the one described in chapter 0, §0.2 (1M BioCLIP-2 image embeddings,
n = 768, f16 rows, K = 999 clusters, G = 64 groups). Results of the theory program's tracks enter after a referee's
report; a statement restated or extended after the report, or a part the referee did not read, is [proved,
unrefereed]. The symbols this chapter adds are listed at its end.

The chapter was renumbered on 24 November 2026; the concordance at its end maps the old numbers to the new. Its *As
built* blocks describe the code at commit 041729cf3, with its file paths and line numbers; its `crates/` tree is that of
01cb27929, the last commit to change the code. Where a referee's finding
rests on the code at commit 8c0b316f9, which the referees read, the block says so (Editor's query 22).

## Part I: the per-row certificate

**What a row stores.** A row x of a cluster with centre m is written x = m + r, with r its **residual**. The centre is
stored at 8 bits per dimension and r is taken against the stored centre, so x = m + r holds exactly. Besides its
cluster, the row stores:

- its **key** â = x·m̂, with m̂ = m/‖m‖, in 16 bits (the stored value is written ã);
- six deterministic levels, ending at 4, 8, 12, 16, 24 and 32 bytes. They code z̃, the coordinates of r in the group's
  stored basis V, divided by an **item scale** η that is computed from the key (§1.4). Each coordinate of z̃/η is
  standardised by its group scale √λ_i before coding, and ẑ_ℓ denotes the value decoded after level ℓ with that scale
  restored. So the query knows ẑ_ℓ, and the **coding error** e_ℓ = z̃/η − ẑ_ℓ is unknown;
- for each level, a 4-bit code for a number ν_ℓ ≥ ‖D_ℓ⁻¹e_ℓ‖, the error's length under the level's diagonal
  **weights** D_ℓ (§1.2).

§1.4 describes the code itself. In short, each coded coordinate is a sign followed by 1-bit refinements, and each
level's bits go where they narrow the bound most.

### 1.1 Known and unknown parts of the score

The score splits into a part the query knows once it has read the key and a part, Δ·r, that the levels must bound. A
free number α decides how the two parts share the score, and it is chosen to make the unknown part small.

**Lemma 1.1.1** (the Δ decomposition). [proved, unrefereed] For every real α, with Δ = q − αm,

    q·x = q·m + α·m·r + Δ·r.

*Proof.* Δ·r = q·r − α·m·r. Adding q·m + α·m·r gives q·m + q·r, which is q·x. ∎

The first term is one number per query and cluster. Because the identity holds for every α, α can change the width of
a bound and never its soundness. At a randomised level α must also be fixed independently of ω. Chapter 3's error law
(Lemma 3.2.1: after a random rotation, a block's coding error points in a uniformly random direction orthogonal to
the block) holds only for
query directions chosen without knowledge of the rotation.

**Lemma 1.1.2** (the key gives m·r and ‖r‖). [proved, unrefereed] For a unit row x with key â = x·m̂,

    m·r = ‖m‖â − ‖m‖²,    ‖r‖² = 1 − 2‖m‖â + ‖m‖².

*Proof.* m·x = ‖m‖â, so m·r = m·x − ‖m‖². Expanding ‖x − m‖² with ‖x‖ = 1 gives the second identity. ∎

So the key gives the second term of Lemma 1.1.1 exactly, and once it is read only Δ·r is unknown. Together the two
identities give m·r = (1 − ‖m‖² − ‖r‖²)/2, so a separately stored m·r or residual norm would carry nothing the key
does not.

**Proposition 1.1.3** (choosing α).

(a) [proved, refereed] For unit q and α = q·m/‖m‖², the offset Δ = q − αm is orthogonal to m and
‖Δ‖ = √(1 − (q·m̂)²) ≤ 1. Because α depends only on q and the centre, Δ is fixed independently of ω.

*Proof.* Δ·m = q·m − α‖m‖² = 0. Then ‖Δ‖² = ‖q‖² − 2α·q·m + α²‖m‖² = 1 − (q·m)²/‖m‖² = 1 − (q·m̂)². ∎

(b) [proved, unrefereed] For positive diagonal D with Dm ≠ 0, ‖D(q − αm)‖ is least at α* = ⟨Dq, Dm⟩/‖Dm‖².

*Proof.* The square is ‖Dq‖² − 2α⟨Dq, Dm⟩ + α²‖Dm‖², a convex quadratic in α with vertex α*, because ‖Dm‖² > 0. ∎

Part (a) is the choice chapter 3 uses (Theorem 3.6.2 (i)). The levels apply (b) in the group's coordinates, with Vᵀq
and Vᵀm in place of q and m, so the factor minimised is ‖DΔ_V‖, which sets each deterministic level's half-width
(§1.2). The index uses one α per cluster, from a single weight vector, so it is a choice of this kind rather than α*
for each level's D_ℓ exactly (As built).

*Status and sources.*

- Lemma 1.1.1: `research/origins/FINDINGS.md` §4 item 2 for α = 1; `research/text-queries/REPORT.md` "Fixes" and
  `research/design-studies/surge/integer-kernel.txt` §0 for general α. The referee of the cluster cut
  (`program/kernel/referee-range.md`, "Verdicts") read it and found no error.
- Lemma 1.1.2: `research/per-item-code/REPORT.md` "The code as kept" item 3, `research/embedding-entropy/REPORT.md`
  §4, and `research/design-studies/surge/level0/REPORT.txt` §1, which uses the combined form. The same referee found no
  error, and adds that the first identity needs no unit norm and that in general ‖r‖² = ‖x‖² − 2‖m‖â + ‖m‖².
- Proposition 1.1.3 (a): Theorem B(i) of `research/design-studies/surge/level0/REPORT.txt` §1. Refereed in
  `research/design-studies/surge/referee.txt` §3, which adds that the source estimator's stored scalar is a cached
  function of the code, the centre and the rotation, and so adds no information. The referee of the cluster cut also
  found no error. It is Theorem 3.6.2 (i) of chapter 3.
- Proposition 1.1.3 (b): `research/text-queries/REPORT.md` "Fixes" and `research/combined-design/REPORT.md` item 3,
  with the statement and proof as restated in `program/kernel/referee-range.md`, "The statements and proofs as they
  should stand". The referee found no error in the earlier statement and added the hypothesis Dm ≠ 0, without which α*
  is undefined. The restatement is the referee's own, so it is unrefereed.

*As built* (at 041729cf3).

- The index computes one α per (query, cluster) in floating point, from the weighted query and centre coordinates, and
  uses it at every level. It evaluates each level's ‖D_ℓΔ_V‖ at that α with an allowance for f32 rounding
  (`cluster_q2w`, `crates/liminal/src/v2/q.rs` lines 761–800). Whether one α is used consistently at every randomised
  level is Editor's query 11.
- A query of any norm is scaled at the entry by the power of two that brings its norm into [2^(−½), 2^½], and t with
  it; powers of two scale exactly, so the answer is unchanged, and the absolute margins of the bounds (10⁻⁹ in the cut
  and the range, 4·10⁻⁶ in the fixed term) apply at the scale they are sized for (`Prep2::unit`, q.rs lines 174–190).
- The key is stored in 16 bits, and the build clamps it to [−1, 1]. Each cluster records ξ_c, the largest excess
  max(0, |x·m̂| − 1) of its rows, rounded up (`key_of`, `crates/liminal/src/index.rs` lines 13–17), and every reader of
  the key allows DA + ξ_c for its error (`Cl2::da`, `crates/liminal/src/v2/mod.rs` lines 1281–1285), with
  DA = 0.5/32767 + 5·10⁻⁷ (index.rs line 6). So the m·r the key gives is off by at most ‖m‖·(DA + ξ_c), and the
  certificate adds |α|·‖m‖·(DA + ξ_c) to its fixed term (§1.2). The 5·10⁻⁷ covers the f32 evaluation of m·r from the
  key for centre norms up to 1.09 (proved in §1.9, defect 5), and a fit with a larger centre norm is refused when it is read (index.rs lines 10
  and 118–135). At 8c0b316f9, which the referees read, DA was 0.5/32767 + 10⁻⁷ with no ξ_c, so the bound failed for
  rows with |x·m̂| > 1 + DA, and the f32 evaluation of m·r was covered only while |α|·‖m‖ ≤ 23 (§1.9, defects 1 and
  5, both repaired).
- Lemma 1.1.2 needs ‖x‖ = 1. The index covers the f16 rounding of the norm through the bound x₂ on ‖x‖² (§1.7).
- α plays no part in the cluster cut or the sorted range. It enters only the norm sort (Proposition 1.7.5) and the
  levels.

*Measured* [measured]. Splitting off the known terms, and choosing α well, each save a measurable share of the bytes
read.

- Bounding Δ·r in place of the full coding error q·e tightened the bounds about threefold on the BioCLIP-2 sample of
  `research/origins/FINDINGS.md` §4, which names no script for this figure.
- Taking the item scale and the residual norm from the key cut per-row bytes by 1–8%
  (`research/per-item-code/REPORT.md`, `run2.py`; BioCLIP-2 1M with 200 in-distribution item queries and 369
  OOD ones (text prompts), and four other datasets).
- Using α* at every deterministic level cut per-row bytes by 9 / 7 / 4 / 2% for in-distribution item queries
  and 7 / 6 / 4 / 2% for OOD queries (text prompts) at answers of 0.01 / 0.1 / 1 / 5%
  (`research/combined-design/REPORT.md`, numpy prototype `core.py`, 1M BioCLIP-2, 200 and 369 queries).
- A native variant that shared tables across clusters by setting α = 0 read 40–46% more bytes
  (`research/native-prototype/REPORT2.md`, as reported in `research/design-studies/surge/integer-kernel.txt` §3).
- With α = q·m/‖m‖², ‖Δ‖ over true neighbours was 0.80–0.81 on GloVe (n = 100, K = 4,096) and 0.93 on NYTimes
  (n = 256, K = 1,024) at k = 10 (`research/design-studies/surge/level0/REPORT.txt` §1; scripts `lvl0*.py` there).

### 1.2 Bounding the unread part

After reading level ℓ the query must bound what it has not read. This section shows that one number per level, stored
by the row, bounds the whole unread part. It then assembles the interval the index uses, and shows why the weights in
that bound must be fixed when the index is built.

Write Δ_V = VᵀΔ for the query offset in the group's coordinates. The basis V is stored in int8, so r = Vz̃ + ε for a
small error ε, and Δ·r = Δ_V·z̃ + Δ·ε (Lemma 1.2.2 below). Since z̃ = η(ẑ_ℓ + e_ℓ),

    Δ·r = η·(Δ_V·ẑ_ℓ) + η·(Δ_V·e_ℓ) + Δ·ε.

The first term is known: it is a sum of table lookups, written ŝ_ℓ = Δ_V·ẑ_ℓ. The second is the unread part, which
Proposition 1.2.1 bounds. The third comes from storing the basis in int8, and Lemma 1.2.2 bounds it.

**Proposition 1.2.1** (weighted Cauchy–Schwarz). [proved, unrefereed] For positive diagonal D and any vectors Δ and e,
|Δ·e| ≤ ‖DΔ‖·‖D⁻¹e‖. If ν ≥ ‖D⁻¹e‖, then Δ·e ∈ [−‖DΔ‖ν, ‖DΔ‖ν].

*Proof.* Δ·e = (DΔ)·(D⁻¹e), and Cauchy–Schwarz (|u·v| ≤ ‖u‖‖v‖) applies. ∎

Applied to the unread part, |Δ_V·e_ℓ| ≤ ‖D_ℓΔ_V‖·ν_ℓ. The query computes ‖D_ℓΔ_V‖ once per cluster and level, and the
row supplies ν_ℓ. The bound uses nothing about the code except ν_ℓ ≥ ‖D_ℓ⁻¹e_ℓ‖. A coordinate that the code cannot reach
therefore only makes ν_ℓ larger: it widens the interval and never makes it wrong.

**The weights.** D_ℓ is fixed when the index is built. Its entries are D_i = (v_i/Q_i)^(1/4), with v_i the mean square
of the level's coding error in coordinate i (the sources say variance) and Q_i the mean square of coordinate i of a
profile of query offsets (As built). The half-width is ‖DΔ_V‖·‖D⁻¹e‖, and by Cauchy–Schwarz its squared mean is at most
E‖DΔ_V‖²·E‖D⁻¹e‖², so the weights are chosen to make that product small (Editor's query 1 notes that it is not the mean
width itself). Among diagonal weights they minimise E‖DΔ_V‖²·E‖D⁻¹e‖² = (Σ_i D_i²Q_i)·(Σ_i v_i/D_i²). By Cauchy–Schwarz
the product is at least (Σ_i √(Q_i v_i))², with equality when D_i²Q_i is proportional to v_i/D_i², that is, when D_i⁴ is
proportional to v_i/Q_i. (The sources give the formula. The argument is the editor's, and it is the diagonal case of
Proposition 1.3.1.)

**Lemma 1.2.2** (a quantised basis). [proved, unrefereed] Let V be the stored basis, z̃ any vector the encoder stores
for r, ε = r − Vz̃, and e_inv ≥ ‖ε‖/‖r‖. Then for every vector u,

    u·r = (Vᵀu)·z̃ + u·ε,    |u·ε| ≤ e_inv·‖u‖·‖r‖.

*Proof.* Substitute r = Vz̃ + ε and apply Cauchy–Schwarz to u·ε. ∎

**1.2.3 The certificate as built.** [sketch: gap named] Combining Lemma 1.1.1, Proposition 1.2.1 and Lemma 1.2.2, the
index decides row x at deterministic level ℓ by

    |q·x − (q·m + α·m·r + η·ŝ_ℓ(x))| ≤ η·(w_ℓ(c_ν) + e_fl) + h_fix.

The bracket on the left is the interval's centre, which the query knows after level ℓ; the left side is the score's
distance from it. On the right:

- w_ℓ(c_ν) = ‖D_ℓΔ_V‖·ν_ℓ(c_ν)·(1 + 10⁻⁶) bounds the unread part, with ν_ℓ(c_ν) the value decoded from the row's 4-bit
  norm code c_ν;
- e_fl bounds the effect of rounding the weights to f32 (`ewdet` in the source and the code);
- h_fix = |α|·‖m‖·(DA + ξ_c) + e_inv·(‖q‖ + |α|·‖m‖)·r_max + 4·10⁻⁶ covers the key's rounding or clamp and the f32
  evaluation of m·r (§1.1), the basis term |Δ·ε| of Lemma 1.2.2, since ‖Δ‖ ≤ ‖q‖ + |α|·‖m‖ and ‖r‖ ≤ r_max, the
  largest residual norm in the cluster, the f32 cast of q·m (at most 9.2·10⁻⁸), and the dust of Theorem A below
  (`crates/liminal/src/v2/q.rs` line 792); ξ_c is the cluster's key-clamp excess (§1.1, As built).

A caller may also set a dial ψ_ℓ, which multiplies the half-width on the out side only (§1.6). At ψ_ℓ ≥ 1 every
decision is still certified; below 1 an out decision is statistical. The design's form of (A0) put ψ on both sides.

When the index evaluates this in f32 it adds to the half-width η·`edet`, a bound on the tables' quantisation and float
error, and `fl` = 16·2⁻²⁴·(|q·m + α·m·r| + |η·ŝ_ℓ|), a bound on the evaluation itself. The integer kernel of §1.6
replaces both by its own error term (Lemma 1.6.1).

The algebra follows from the three results above. The floating-point allowances e_fl, `edet`, `fl` and the constant
4·10⁻⁶ are proved under conditions C1–C8 below (Theorem A, [proved, unrefereed]). The gap that remains is in the
conditions the code does not assert, C4, C5, C7 and C8 (As built; Editor's query 29); in the own-tables case
3.003 < v_max < 3.5, where the inequality as stated, with e_fl alone, is not proved ("With own tables", below); and in
the second branch of the query's coordinates, for queries whose f16 values reach 2 before scaling, whose term in the
dust was written after the referee's report and no check exercises. Verify mode has found no violation (Measured).

**The f32 interval.** Write ū = 2⁻⁵³ and g_k = kū/(1 − kū) for the f64 rounding unit and its k-fold accumulation. The
dust and the conditions below are written in the numbers the code holds: sig_c = fl32(√λ_c), the f32 scale by which
coordinate c is standardised; d_ℓ,c, the f32 weight of D_ℓ in coordinate c; dwa_ℓ, the f32 upper bound the code computes
on ‖D_ℓΔ_V‖; qv_c, the f64 number the code holds for (Vᵀq)_c; and η and α as the f32 values the code uses. Let v_c be
the value coordinate c decodes to through level ℓ (the real sum of its fields' f32 table values, so (ẑ_ℓ)_c = sig_c·v_c),
v_max the largest |v_c| over coordinates and levels, and v′_max the largest, over coordinates, of the sum over a coordinate's fields
of each field's largest magnitude; v′_max ≥ v_max, with equality when every field is largest on one common history.
Write E_c = z̃_c − η·sig_c·v_c = η·(e_ℓ)_c for the absolute coding error of coordinate c, Vᵀq and Vᵀm for the exact
coordinates of the query and the centre, and δqv_c and δmv_c for the errors of the f64 numbers the code holds for them:
δmv_c ≤ g_{n+1}·‖V_c‖·‖m‖ with V_c the c-th basis vector, and δqv_c = 2ū·|qv_c| when every f16 value of the query before
its scaling is below 2, and otherwise δqv_c = 2ū·|qv_c| + ū·Σ_i|(V_c)_i|·(|q_i| + 2·2^(−sh)), with 2^(−sh) the
power of two by which the query is scaled at the entry (§1.1, As built). With the bound e_z = 2g_{n+2}·‖|V||X|‖_F on the
rounding of z̃ (§1.9, defect 7; X is the stored inverse of the basis and |·| is taken entrywise), the **dust** of a row
at level ℓ is

    dust = g_n·‖q‖·‖m‖
         + v_max·η·Σ_c sig_c·(δqv_c + |α|·δmv_c)
         + Σ_c (δqv_c + |α|·δmv_c)·|E_c|
         + dwa_ℓ·max(0, 24.6·ū·η·‖(sig_c/d_ℓ,c)_c‖ − 0.99·10⁻¹²)
         + (‖q‖ + |α|·‖m‖)·r_max·max(0, e_z + 6.1·2⁻²⁴·e_inv − 0.9·10⁻¹²).

It collects the f64 roundings that are absolute, not relative to anything the half-width contains, and that grow with
1 + |α|: q·m in f64, the f64 coordinates of the query and the centre as they enter the weights and the main term, the
encoder's f64 arithmetic on the coding error, and the rounding of z̃ with the cast of the basis term.

The conditions, with whether the code asserts each:

- C1 (asserted or structural, as the track's H1): n ≤ 2048 and n a multiple of 32, asserted on every query that opens a
  group (`crates/liminal/src/v2/setup.rs` lines 17–18 and 57–58) but not by the build or on the scan path; at most six
  deterministic levels and at most 64 units in all, asserted at build; each level one part of at least 4 units and
  each unit of at most four fields, by construction; the integer sum of a part's entries exact, which rests on a crate
  test (`part_sums2_at_the_largest_part`) that neither the track nor its referee ran;
- C2 (asserted): 0 < ‖m‖ ≤ 1.09;
- C3 (asserted, up to two f32 roundings): v_max < 3.5·(1 + 4·2⁻²⁴);
- C4 (not asserted): v′_max ≤ 8.3 (v′_max = v_max = 2.778 for the shipped tree tables);
- C5 (not asserted): every row has norm at most 41, so that ξ_c ≤ 40;
- C6 (structural): the encoder and the query compute η and the decoded norm with the same f32 operations;
- C7 (not asserted): every input is finite and no f32 or f64 operation of the evaluation underflows or overflows;
- C8 (not asserted): dust ≤ 3.9·10⁻⁶.

**Theorem A** (the f32 interval contains the score). [proved, unrefereed] Under C1–C8, for every row of an opened
cluster and every deterministic level ℓ evaluated on the f32 path, with own or combined tables (§1.6), the f32 lower
end of the interval is at most q·x, and the f32 upper end at ψ_ℓ ≥ 1 is at least q·x. So an in decision of the f32
path implies q·x ≥ t − d, and an out decision at ψ_ℓ ≥ 1 implies q·x < t.

*Proof* (in outline; every count is in `program/soundness-det/CLAIMS.md` §A). Let α be the f32 value the code uses;
Lemmas 1.1.1 and 1.2.2 hold for it. With Δ_V = Vᵀq − α·Vᵀm exact and z̃_c = η·sig_c·v_c + E_c, they give the identity

    q·x = q·m + α·m·r + η·Σ_c (Δ_V)_c·sig_c·v_c + Δ_V·E + Δ·ε.

The code computes est* = q·m + α·m·r + η·A in its own numbers: q·m and m·r as computed, and A the level's
accumulated table sum on the f32 weights. Then |q·x − est*| ≤ N₁ + … + N₆, and each term is bounded by a share of the
computed half-width G = (the main term) + h_fix + η·(e_fl + `edet`).

- N₁, the key and m·r: at most (1 − 6·2⁻²⁴)·|α|·‖m‖·(DA + ξ_c) by C2, C5 and the bounds of §1.9 on the key (defect 1)
  and on the f32 evaluation of m·r (defect 5). A key is either rounded (error at most half a step) or clamped (error at
  most ξ_c), never both, and the share not used pays for the f32 cast of h_fix, whatever α is.
- N₂, the basis term |Δ·ε|: at most (‖q‖ + |α|·‖m‖)·r_max·(e_inv − 10⁻¹² + e_z), by Lemma 1.2.2, the bound on ε of
  §1.9, defect 7, and r_max ≥ ‖r‖ (below). The part e_inv·(‖q‖ + |α|·‖m‖)·r_max is the basis term of h_fix; the rest,
  with the f32 cast of that term, is the last term of the dust.
- N₃, the unread part |Δ_V·E| with the exact Δ_V: the computed ‖D_ℓΔ_V‖ exceeds the exact one by a factor of at least
  1 + 3.9·10⁻⁸ for every α, and the decoded norm exceeds the true weighted error norm ρ_e by a factor of at least
  1 + 9.9·10⁻⁷, less 24.6·ū·η·‖(sig_c/d_ℓ,c)_c‖ for the encoder's f64 arithmetic (C6); with the factor 1 + 10⁻⁶ of
  w_ℓ this leaves 1.6·10⁻⁶ of the main term spare. The f64 errors of the offsets and the encoder's shortfall are the
  third and fourth terms of the dust.
- N₄, the weights: each f32 weight is within 2⁻²⁴·|w_q| + 2·2⁻²⁴·|α·w_m| of its exact value with combined tables, and
  within 2⁻²⁴·|w_q| + 3·2⁻²⁴·|α·w_m| with own tables before the weight's last rounding, plus the f64 terms of the dust;
  times a decoded value of at most v_max (C3), this is inside η·e_fl = η·12·2⁻²⁴·(Σ|w_q| + |α|·Σ|w_m|).
- N₅, the tables and the additions that accumulate the levels' sums: inside η·`edet`. With own tables the float part
  needs 17 units of 2⁻²⁴·Σ|w|·max|E| a part against 56 or more allowed, and one of the spare units pays for the weight's
  last rounding. With combined tables the first three levels' additions need 1.01·2⁻²⁴·v′_max·Σ|w_q|, which the tables'
  term cannot carry, and which is inside what N₄ leaves of η·e_fl while v′_max ≤ 8.3 (C4).
- N₆, the f32 cast of q·m and its f64 evaluation: at most 9.19·10⁻⁸ + g_n·‖q‖·‖m‖, inside the 4·10⁻⁶ with the rest of
  the dust while dust ≤ 3.9·10⁻⁶ (C8).

So |q·x − est*| ≤ (1 − 5·2⁻²⁴)·G. The f32 evaluation of the two ends loses at most 5·2⁻²⁴·G plus 3.1 of the 16 units
of `fl`, on each side; for the upper end at ψ_ℓ ≥ 1 the product with the dial only adds. So the lower end is at most
q·x and the upper end at least q·x. ∎

The allowances therefore pay as follows.

- |α|·‖m‖·(DA + ξ_c): the key and the f32 evaluation of m·r, for every α, and the f32 cast of h_fix.
- e_fl = 12·2⁻²⁴·(Σ|w_q| + |α|·Σ|w_m|): the rounding of the weights, times a decoded value of at most v_max; and, with
  combined tables, 1.01·2⁻²⁴·v′_max·Σ|w_q| of the f32 additions that accumulate the levels' sums.
- `edet`: half a step per unit; the float error of the tables (at most 11 units of 2⁻²⁴·Σ|w|·max|E| with own tables,
  against 56 or more allowed); the fused evaluation of each level's sum; the rest of the additions that accumulate the
  levels' sums (at most five); and, with own tables, the last rounding of each weight.
- `fl`: the roundings of q·m + α·m·r, of η·ŝ_ℓ, of their sum and of the two ends, 3.1 of its 16 units.
- 4·10⁻⁶: the cast of q·m and the dust.

So the theorem closes the named gap of 1.2.3 up to its conditions, and says what each constant of the code is for. For
|α| of order 1 at n = 768 the dust is below 10⁻⁸, the largest term being e_z·(‖q‖ + |α|·‖m‖)·r_max with
e_z ≈ 1.8·10⁻⁹ [model] (§1.9, defect 7). The code bounds neither |α| nor the basis norms, so C8 is a real condition.
Because Lemma 1.1.1 holds for every α, a clamp on α would secure it at no cost in soundness, only in width for the
clamped clusters.

**With own tables.** [proved, refereed] With own tables, e_fl alone covers the weights' rounding only for v_max ≤ 3.003
(four roundings on the centre's side, and 4·3.5 > 12.012); with combined tables, for v_max ≤ 6.006. So the real
inequality of 1.2.3, read with ŝ_ℓ on the own path's f32 weights and e_fl alone, which verify mode tests, is not proved
for 3.003 < v_max < 3.5: a single coordinate reaches 1.1413 times e_fl's share at a hypothetical v_max of 3.5 [model].
The shipped tables have v_max = 2.778, so no index built from a shipped fit is in that range, and the default path,
with combined tables, is not affected at any v_max < 6 (As built). The tag covers these counts. That the inequality
holds with 2⁻²⁴·Σ_p Sa_p, summed over the parts read, added to e_fl, and that Theorem A is unaffected because the
tables' term has the room, rest on Theorem A's accounting of the tables (N₅) and are [proved, unrefereed].

**r_max bounds the residual.** [proved, unrefereed] Under C2, C5 and C7, the stored r_max, the largest over the
cluster's keys of fl√max(x₂ + ‖m‖² − 2‖m‖·(ã − DA − ξ_c), 0) evaluated in f64, is at least ‖r‖ for every row of the
cluster.

*Proof.* ‖r‖² = ‖x‖² + ‖m‖² − 2‖m‖(x·m̂). By the key's bound (§1.9, defect 1), x·m̂ ≥ ã − DA − ξ_c + 5·10⁻⁷ − ū − δ_a
with δ_a ≤ (1.5n + 3)ū·‖x‖, so the exact expression under the root exceeds ‖r‖² by at least 2‖m‖·4.9·10⁻⁷ plus
x₂ − ‖x‖² ≥ 5·10⁻¹³ (§1.7, As built). The f64 evaluation and the root lose at most 5ū(x₂ + ‖m‖² + 2‖m‖·|ã − DA − ξ_c|),
and the f64 centre norm against ‖m‖ at most 2.3·10⁻¹³·‖m‖(‖m‖ + 2|ã − DA − ξ_c|); for row norms up to 41 both are
inside those two margins. ∎

So r_max ≥ ‖r‖, which Lemma 1.2.2's use in h_fix and Proposition 1.7.5 need, is a property of the build and not a
hypothesis.

**Proposition 1.2.4** (one stored norm fixes the weights). [proved, unrefereed] Let a row store ν = ‖W⁻¹e‖ for a
positive diagonal W. The errors consistent with ν form the ellipsoid {e : ‖W⁻¹e‖ ≤ ν}, whose support function in
direction Δ is ν‖WΔ‖, so Proposition 1.2.1 with D = W is the exact range for that information. If a query uses other
positive diagonal weights W′ with the same stored ν, its bound ‖W′Δ‖·max_i(W_i/W′_i)·ν is at least ν‖WΔ‖.

*Proof.* Substituting e = Wf, the support function is sup over ‖f‖ ≤ ν of (WΔ)·f = ν‖WΔ‖. For W′, each coordinate
satisfies |e_i/W′_i| = |e_i/W_i|·(W_i/W′_i), so ‖W′⁻¹e‖ ≤ max_i(W_i/W′_i)·ν, and the bound of Proposition 1.2.1 is
‖W′Δ‖·max_i(W_i/W′_i)·ν. Coordinatewise, W′_i·max_j(W_j/W′_j)·|Δ_i| ≥ W_i·|Δ_i|, so this is at least ν‖WΔ‖. ∎

So the weights are a build decision. A query whose offsets differ from the profile cannot re-weight the bound after
the fact, which is why the fit of the profile and the basis (§1.3) matters for OOD queries.

**Proposition 1.2.5** (two stored norms). [sketch: gap named] If a row stores a ≥ ‖e‖² and ν ≥ ‖W⁻¹e‖, then for every
k ≥ 0,

    |Δ·e|² ≤ (a + k ν²) · Σ_i Δ_i² / (1 + k W_i⁻²).

The gap: both sources assert this ("valid for every k", "sound by weak duality") without writing the step. The
editor's reading of the step is that every e satisfying both constraints satisfies Σ_i (1 + k W_i⁻²) e_i² ≤ a + k ν².
That is an ellipsoid whose support function in direction Δ is the square root of the right side. The gain is small,
and storing the second norm does not repay its bytes (Measured).

Other refinements in the sources, none of them built:

- *An offset orthogonal to the code.* [sketch: gap named] If r = γ·code + e with e orthogonal to the code, Δ may be
  replaced by its component orthogonal to the code. The gap is the hypothesis: e ⟂ code holds for a least-squares
  scale γ, and the built tree code has no such scale (Editor's query 5). Its gain is put at "a few per cent"
  [conjecture].
- *A stored exact scalar along a fixed direction.* For a fixed unit g′ with g′·r stored exactly,
  Δ·r = (Δ·g′)(g′·r) + Δ′·r with Δ′ = Δ − (Δ·g′)g′, so the certificate may use Δ′ in place of Δ. The identity is
  elementary. The predicted saving, 10–25% of OOD bytes after charging one byte per row with g′ learnt from a query
  log, is [conjecture].
- *Box ∩ ball bounds, one-sided sign bounds and Hölder variants* are argued to be no better than weighted
  Cauchy–Schwarz for spread errors [conjecture].

**A model: deterministic against randomised widths.** [model] Write a_i = √(Q_i·λ_i·g(b_i)) for coordinate i's
contribution, with λ_i the residual variance and g(b) the distortion of a b-bit uniform quantiser on a unit Gaussian.
The best deterministic bound is then about Σ_i a_i, and a randomised one about c·√(Σ_i a_i²). The randomised gain is
about √(number of coded coordinates)/c, which is nothing for short codes. This is the sources' reason for keeping the
first levels deterministic. The same a_i give chapter 6's statistical width ρ_{g,ℓ} = ‖a‖₂/‖a‖₁ (Model 6.12.1,
which takes the bound of Proposition 1.2.1 as its h).

*Status and sources.*

- Proposition 1.2.1: `research/origins/FINDINGS.md` §4 item 5; `design/system.md` §2.1. That it holds for any code is
  from `research/design-studies/surge/stage2-design.txt` §1.7.
- The weights: the formula is in `research/origins/FINDINGS.md` §4 item 5; the minimising argument is the editor's.
- Lemma 1.2.2: `research/design-review/REPORT.md` §2 item 4; `design/system.md` §2.1.
- 1.2.3: (A0) of `research/design-studies/surge/integer-kernel.txt` §0; `crates/liminal/src/v2/q.rs`. The kernel
  referee (`program/kernel/referee-kernel.md` §3e) examined three of its inputs (As built). Until 24 November 2026 the
  statement carried DA alone in h_fix, as the code at 8c0b316f9 did (q.rs line 574 there), and its gap was that e_fl,
  `edet`, `fl` and the constant 4·10⁻⁶ were justified only in code comments and checked in verify mode, with no written
  source proving them. It now carries DA + ξ_c, as the code at 041729cf3 does (Editor's query 26), and its gap is
  narrowed to the conditions of Theorem A that the code does not assert. The tag stays [sketch: gap named] for the
  statement about the build; the conditional statement is Theorem A.
- Theorem A: Theorem A of `program/soundness-det/CLAIMS.md` §A (track `soundness-det`, 24 November 2026), with its
  Lemmas A1–A6; the text is that track's `PROPOSED-TEXT.md`, P1, written into this section. Its conditions are the
  track's hypotheses H1 (C1), H2 (C2), H3a (C3), H3b (C4), H4 (C5), H7 (C6), H8 (C7) and (S) (C8). The track's referee
  (`program/soundness-det/referee/referee-1.md` §§1, 5) found the decomposition, Lemmas A1 (the key's share), A2 (the
  weights), A5 (the f32 evaluation), A6 (the fixed term) and the assembly correct as written, and the hypotheses in need
  of repair: R1, the decoded maximum, which the code asserts, is not the sum of the field maxima that the tables' term
  uses (now C3 and C4); R2, queries whose f16 values reach 2 before scaling take a second branch for Vᵀq; R3, n ≤ 2048
  is asserted; R5, a coordinate can have seven fields. It read Lemmas A3 (b), (c) and A4 (b) for structure, with their
  leading constants recomputed. The track restated the hypotheses in answer, wrote r_max ≥ ‖r‖ as a lemma, and
  extended the dust to the second branch of the query's coordinates from the referee's sketch; nobody else has read the
  restatement or the extension, and no check exercises that branch. So Theorem A is [proved, unrefereed]. The
  hypotheses e_inv ≤ 10⁻⁶ and r_max ≥ ‖r‖ of the track's first version are no longer needed.
- *The dust's fourth constant* (Editor's query 30). The track wrote 28.1 (`CLAIMS.md` Lemma A4 (b)), counting two
  rounded products in the encoder's `s * sig * val` and six roundings of the f64 sum of up to seven f32 fields; the
  referee writes 24.6 (R5), counting one product. The code computes e = z[c] − s·sig[c]·val[c] in f64
  (`crates/liminal/src/v2/mod.rs` line 1712) with s the f32 item scale and sig[c] an f32 group scale, so the first
  product is of two f32 values and exact in f64 (as the track's own §0 says), and only the product with val[c] rounds.
  This chapter states 24.6, the value the code supports. The track's 28.1 gives a larger dust, so Theorem A with it is
  also true, and asks more of C8. `CLAIMS.md` and `PROPOSED-TEXT.md` now carry 24.6, with a note of the correction.
- *Numerical checks of Theorem A* [model] (Python transcriptions of the named Rust lines with exact values in
  rationals, not the binary). The referee's end-to-end model (`referee/ref_theoremA.py`, seeds 7 and 11: 72 small
  indexes at n = 32 with three levels and 40 rows, int8 bases at conditions 1, 30 and 227, a third with tree tables
  stretched to a decoded maximum of 3.49, clamped keys in half, natural α, α to 10⁴ times, queries next to α·m and
  queries aligned with a row's coding error) found 0 of 69,432 intervals that miss q·x; the largest |q·x − est|/hh was
  0.999986, the main term had the least room (2.1·10⁻⁶ relative), and the key's term reached 0.993 of its allowance on a
  clamped row. The track's own checks: `check_weights.py`, 79,200 coordinates, 0 above the weights' bounds;
  `check_tables.py`, 1,204,736 entries with own tables and 7,500 (part, codes) a path, 0 above the bounds or the code's
  `err`; `check_eval.py`, 240,000 cases of the f32 evaluation, 0. The prior attempt's runs of the compiled code on four
  synthetic corpora (`out_e2e_*.txt`, for example 3,082,542 intervals with 0 deterministic violations) were not
  re-run.
- *With own tables*: `CLAIMS.md` §A, Finding A2, found correct and verified independently by the referee (1.141341 on
  the claimed coordinate; a vector of 64 coordinates under one α at 1.094 times `ewdet`, `referee/out_ref_ewdet.txt`;
  both at a hypothetical decoded value of 3.5 or 3.4999 [model]), so [proved, refereed]. The shipped tables' 2.778 is
  the referee's (R6, `referee/ref_tables_shipped.py`, from `crates/liminal/src/tree_tables.json`). The kernel referee's
  count for the weights, (1 to 2)·2⁻²⁴ per weight times the decoded value, gave limits of about 6 on the path with own
  tables and 24 on the path with combined tables, and the referee found no error within that condition; the soundness track's
  count (Lemma A2 and Finding A2) gives 6.0 and 3.0 (6.006 and 3.003 exactly), with a coordinate at 1.14 times e_fl's
  share for a hypothetical decoded value of 3.5 with own tables [model].
- *r_max bounds the residual*: `CLAIMS.md` Lemma E4, the referee's sketch ("Smaller points") written out by the track
  after the report; [proved, unrefereed].
- Proposition 1.2.4: `research/design-studies/surge/ood/REPORT.txt` item 6.
- Proposition 1.2.5: `research/design-studies/surge/ood/REPORT.txt` item 6; `research/per-item-code/REPORT.md` "The
  code as kept" item 4, which applies the same device to the error ellipsoid intersected with a ball whose radius comes
  from the key, with a closed form at five values of k.
- The refinements: `research/origins/FINDINGS.md` §4 item 5 and `research/design-studies/surge/ood/REPORT.txt` item 5
  (the orthogonal offset); `research/design-studies/surge/ood/REPORT.txt` item 2 (the stored scalar, where the
  direction is written g); `research/origins/FINDINGS.md` §7 (box, sign and Hölder bounds).
- The model: `research/origins/FINDINGS.md` §5, which tags it "[argued, consistent with measurement]"; g(b) is from
  §4 item 4 there.

*As built* (at 041729cf3).

- Each row stores, per deterministic level, a 4-bit code for ν_ℓ on a grid of ratio 2^(1/16) relative to the item
  scale, rounded up. Code 15 escapes to an exact float in a side table (`design/system.md` §2.1,
  `research/per-item-code/REPORT.md` item 5).
- The weights come from a profile: the mean square of Vᵀ(q − m) for 5,000 corpus rows against their four nearest
  centres.
- The basis is stored in int8 with one scale per vector. The build encodes z̃ = V⁻¹r for that int8 V, and e_inv is the
  measured defect of the computed inverse, which is started from a Gauss–Jordan inverse and polished by Newton steps.
  The largest condition number of the int8 basis was 209–227 and the largest defect 1.0·10⁻¹²
  (`research/dual-basis-prototype/REPORT.md` §4). That e_inv does not bound the rounding of z̃ itself is §1.9, defect 7.
- The query computes Vᵀq exactly, as int8 entries times the query split into two 13-bit halves, summed in 32-bit
  integers and rounded once (`design/system.md` §2.2; `qv_exact`, q.rs lines 329 and 382), when every f16 value of the
  unscaled query is below 2 (q.rs lines 188 and 461); otherwise as two parts, each rounded once (see "The query's
  coordinates" below). The scaling of the query to norm at most 2^½ (§1.1, As built) does not decide the branch,
  because the f16 query is kept unscaled.
- The fixed term as built is h_fix = |α|·‖m‖·(DA + ξ_c) + e_inv·(‖q‖ + |α|·‖m‖)·r_max + 4·10⁻⁶ (q.rs line 792), with
  ξ_c the cluster's key-clamp excess (§1.1, As built). 1.2.3 is now stated in this form; the code at 8c0b316f9 (q.rs
  line 574 there) had DA alone (Editor's query 26).
- The f32 level (q.rs lines 1939–1962, 16 rows at a time) computes, in f32, P = fl(α·m·r + q·m) by a fused operation,
  A = the running sum of the levels' part values, est = fl(P + fl(η·A)), `fl` = fl(16·2⁻²⁴·(|P| + |η·A|)),
  hh = fl(fl(fl(dwa_ℓ·ρ)·(1 + 2⁻²⁰)) + fl(h_fix + fl(η·(`edet` + `ewdet`) + `fl`))), and the two ends
  fl(est − hh) and fl(est + fl(hh·ψ_ℓ)), with ρ the decoded norm; a row is in when the lower end is at least the least
  f32 at or above t − d, and out when the upper end is below the least f32 at or above t (q.rs lines 1628–1630 and
  2039–2040). Theorem A is about these operations. It does not cover a deterministic sum handed from the integer path
  to the randomised levels (q.rs line 1673), or the randomised levels (chapter 3).
- The kernel referee examined three inputs of 1.2.3 that the f32 path and the integer kernel share. At 8c0b316f9, which
  it read, each held only under a condition the code did not assert. At 041729cf3 the code asserts or covers each
  condition, as below. Theorem A now proves e_fl, `edet`, `fl` and the 4·10⁻⁶ under C1–C8; the gap stays named for
  the conditions the code does not assert (the last item of this block).
  - *The item scale η.* The encoder (`item_scale`, `crates/liminal/src/index.rs` lines 22–28) and the query (q.rs
    lines 1591–1593) apply the same f32 operations in the same order to the same key. The stored norm code is relative
    to that η, and verify mode asserts the equality (q.rs line 1605). η ≥ √(10⁻¹²/Σλ) > 0, with Σλ the denominator of
    η in §1.4. No rounding question arises, and the referee found no error. Unchanged since 8c0b316f9.
  - *The query weights.* w_q = fl32(qv·sig), with qv exact to one f64 rounding, so the weights are rounded to nearest.
    The term η·e_fl = η·12·2⁻²⁴·(Σ|w_q| + |α|Σ|w_m|) (`ewdet`, q.rs line 791) covers them while the largest decoded
    coordinate value is at most 6.0 on the path with combined tables (two roundings on the centre's side) and 3.0 on
    the path with own tables (four). The kernel referee's count of these limits, and the track's, are in Status and
    sources. At 8c0b316f9 only a code comment put the value below 3.5. At 041729cf3 the build asserts it:
    `DetTab::new` refuses tree tables whose largest decoded magnitude (a tree centroid plus every residual stage)
    reaches DECODED_MAX = 3.5 (`crates/liminal/src/v2/mod.rs` lines 270 and 297), so C3 holds for every build; the
    assertion does not count the f32 rounding of the tree fields, which are f32 differences of f32 centroids (mod.rs
    line 820), hence the factor 1 + 4·2⁻²⁴ in C3. The shipped tree tables decode to at most 2.778. Between 3.0 and
    3.5, on the path with own tables, the weight's last rounding is covered by the tables' error bound and not by
    e_fl, so the comment at q.rs line 790 ("|v_c| < DECODED_MAX = 3.5"), offered as the reason for the factor 12,
    overstates its reach for own tables ("With own tables", §1.2). No index built from a shipped fit is affected.
    The repairs open to the owner are to lower DECODED_MAX to 3.0, or to keep 3.5 and charge the last rounding to the
    tables' bound (`design/roadmap.md`, "Soundness: code changes the proofs point to").
  - *m·r.* m·r is computed in f32 from the key (q.rs line 1595). The f32 evaluation differs from ‖m‖ã − ‖m‖² by at
    most 4·2⁻²⁴·(1 + ‖m‖)·‖m‖ by the code's comment (index.rs lines 4–5), and by up to 4.3·10⁻⁷·‖m‖ for centre norms
    just above 1 in the sweep over every key reported with commit a99c883. Both lie within the 5·10⁻⁷·‖m‖ in DA for
    ‖m‖ ≤ 1.09, which the build enforces (§1.1, As built), so the allowance |α|·‖m‖·(DA + ξ_c) covers the f32
    evaluation for every α, and the 4·10⁻⁶ is not drawn on. At 8c0b316f9, which the referee read, DA carried 10⁻⁷,
    the evaluation differed by up to 2.7·10⁻⁷·‖m‖ over every key and 404 centre norms [model], and the rest came out
    of the 4·10⁻⁶, which sufficed only while |α|·‖m‖ ≤ 23 (§1.9, defect 5, repaired). The clamp of the key is covered
    by ξ_c (§1.9, defect 1, repaired). The comment's bound is now proved (§1.9, defect 5).
- *The query's coordinates.* `group_q2r` rounds Vᵀq once when every f16 value of the query before its scaling is below 2
  in magnitude (q.rs lines 461–462; the f16 query is kept unscaled, line 188). Otherwise it forms Vᵀq as the f64 sum of
  two parts, each rounded once (q.rs lines 463–471). The library accepts such queries and tests them
  (`queries_far_from_unit_norm_answer_exactly`, `crates/liminal/src/v2/e2e.rs` line 145, norms from 366 down to
  0.001). Theorem A covers both branches through δqv_c; the second branch rests on the track's extension, which nobody
  else has read.
- *Conditions the code does not assert* (Editor's query 29). C4: `DetTab::new` asserts the decoded maximum, not the sum
  of the field maxima; the shipped tables give 2.778 for both. C5: rows are unit vectors in f16, and the largest
  recorded norm is 1 + 4.0·10⁻⁴ (§1.9, defect 1), but nothing asserts a row norm; the clamp excess `kx` and x₂ are only
  recorded. C7: no f32 or f64 overflow is ruled out at the entry, and no evidence bears on it; the track's lemmas are
  stated without underflow, which moves a result by at most 2⁻¹⁴⁹ and is not written into them. C8: nothing bounds α (`alr`, q.rs line 771) or the
  basis norms, so the dust is not bounded by the build. `design/roadmap.md`, "Soundness: code changes the proofs point
  to", holds the code changes that would turn these into guarantees: a clamp on α (C8), the repair of defect 7 (the
  last term of the dust), the straddle assertion of §1.6, the comment on `ewdet`, and an assertion of C4 and C5 at
  build ("Assert the two remaining size conditions of chapter 1's Theorem A"). C7 is the condition with no item.

*Measured* [measured]. The certificate held in every check, and it is loose for the typical row and tight only for the
worst pairs.

- Verify mode recomputes every decision in float64. It found 0 deterministic violations in 731M, 605M and 512M
  interval checks on the three basis variants (`research/dual-basis-prototype/REPORT.md` §2), and 0 of 10.6M integer
  decisions that the float64 bound did not imply (`research/native-prototype/REPORT_BOUNDS.md`, correctness table).
- At 96 B the actual |Δ·e| was 29 times below the certified bound for OOD queries (text prompts) and 21 times below it
  for in-distribution ones (`research/text-queries/REPORT.md`, 1M).
- With nothing read, the interval spans ±6.1 score standard deviations for OOD queries (text prompts) and ±4.5 for
  in-distribution ones (`research/groupings/REPORT.md` §3.5, `margin.py`, 200k sample).
- Typical errors are 5–10% of the deterministic bound while the worst pairs reach it. Those pairs are near-duplicates of
  the query whose offset points along the row's own error (`research/origins/FINDINGS.md` §5).
- A second stored norm (Proposition 1.2.5) gained 2–10% over the better of the plain and weighted bounds for OOD
  stand-in queries under the in-distribution profile, and 0–2% under the hedged profile H25
  (`research/design-studies/surge/ood/twonorm.py`, 200k BioCLIP-2, stand-ins in place of real text prompts). The exact
  box ∩ ellipsoid range gained about 0.3% (`research/per-item-code/REPORT.md`). Storing two norms was worse overall once
  the second norm's bytes were charged (`research/design-review/REPORT.md` §2 item 1, `e4_detprofile.py`, 524k rows).

### 1.3 The best coordinates: the dual basis

Proposition 1.2.1 can be applied in any coordinates. For any positive definite M, |Δ·r| ≤ ‖Δ‖_M·‖r‖_{M⁻¹}, with
‖v‖²_M = vᵀMv; this is Cauchy–Schwarz after the change of variables v ↦ M^½v. Choosing M is the same as choosing the
basis that residuals are coded in, and it decides how tight the bound is on average. This section finds the best M
and compares the result with the best possible certificate.

**Proposition 1.3.1** (the best norm for a representative bound). [proved, unrefereed] Let Σ_Q and Σ_R be the
second-moment matrices of Δ and r (Editor's query 2), and γ₁ ≥ … ≥ γₙ the eigenvalues of B = Σ_Q^½ Σ_R Σ_Q^½. For every
positive definite M,

    E‖Δ‖²_M · E‖r‖²_{M⁻¹} = tr(MΣ_Q)·tr(M⁻¹Σ_R) ≥ (Σ_i √γ_i)²,

with equality at M = Σ_Q^(−½) B^½ Σ_Q^(−½) = Σ_Q⁻¹ # Σ_R, the matrix geometric mean (and at its positive multiples).

*Proof.* Put P = Σ_Q^½ M Σ_Q^½. Then tr(MΣ_Q) = tr P, and P⁻¹B = Σ_Q^(−½) M⁻¹ Σ_R Σ_Q^½, so
tr(M⁻¹Σ_R) = tr(P⁻¹B). Cauchy–Schwarz for the trace inner product, tr(XᵀY) ≤ √tr(XᵀX)·√tr(YᵀY), gives
tr B^½ = tr(P^½ · P^(−½)B^½) ≤ √(tr P)·√(tr(P⁻¹B)), with equality when P is a multiple of B^½. Finally
tr B^½ = Σ_i √γ_i. ∎

The minimiser is a published result: Theorem 2 of Bhatia, Jain and Lim [cited].

**The dual basis.** Diagonalise B = OΓOᵀ, with O orthogonal and Γ = diag(γ_i), and put V° = Σ_Q^(−½)OΓ^¼. The pair

    Δ° = V°ᵀΔ = Γ^¼OᵀΣ_Q^(−½)Δ,    r″ = V°⁻¹r = Γ^(−¼)OᵀΣ_Q^½r

satisfies Δ°·r″ = Δ·r, ‖Δ°‖ = ‖Δ‖_M and ‖r″‖ = ‖r‖_{M⁻¹} at the optimal M, and E Δ°Δ°ᵀ = E r″r″ᵀ = Γ^½. In these
coordinates, the **dual basis**, the query side and the residual side both have uncorrelated coordinates with equal
second moments √γ_i. Any certificate written for an orthonormal basis (prefix codes, block norms, sorted ranges) carries
over unchanged, because it uses only the identity Δ°·r″ = Δ·r and Cauchy–Schwarz. The index stores V, the int8 rounding
of V° with one scale per vector. The identities above hold for V° and approximately for V (where Δ° becomes the Δ_V = VᵀΔ of §1.2), and soundness never depends
on them (Lemma 1.2.2): the query side is Vᵀq with the centre removed in the same coordinates, and the row side z̃ is r″
up to that rounding (§1.2).

**Corollary 1.3.2** (the zero-bit ball against the floor). [proved, unrefereed] Let r be Gaussian, and Δ Gaussian and
independent of r. With no bits read, every sound certificate has E h ≥ κ_k·(γ₁⋯γ_k)^(1/2k) for each k with γ_k > 0,
where κ_k is the floor constant of chapter 0, §0.8. For k ≤ 200,000 this is at least k times the geometric mean of
√γ₁, …, √γ_k, because κ_k ≥ k there [computed]. The M-ball certificate has mean half-width
E‖Δ‖_M·E‖r‖_{M⁻¹} ≤ Σ_i √γ_i. So, at k = n, the ball is within the ratio of the arithmetic to the geometric mean of
the √γ_i of the best zero-bit certificate.

*Proof.* The floor is chapter 2's Corollary 2.2.2 at B = 0 [proved, refereed]: for Gaussian r and a code of at most B
bits, every sound certificate has E h ≥ κ_k·(γ₁⋯γ_k)^(1/2k)·2^(−B/k). κ_k ≥ k for k ≤ 200,000 [computed]. The ball's
bound is Proposition 1.3.1 with Jensen's inequality, E‖Δ‖_M·E‖r‖_{M⁻¹} ≤ √(E‖Δ‖²_M·E‖r‖²_{M⁻¹}). ∎

A design whose weights are diagonal in the eigenbasis of Σ_R, as the earlier PCA design was, reaches these coordinates
only when Σ_Q and Σ_R commute.

*Status and sources.*

- Proposition 1.3.1: Proposition 3 of `research/groupings/REPORT.md` §2.4, a short proof no referee has checked. It
  is Theorem 2 of Bhatia, Jain and Lim (Expo. Math. 2019; arXiv:1712.01504), eq. (16), minimiser included, as a referee
  confirmed from the paper's source ([cited]; `program/floors/referee/referee-extensions.md`, B1).
- The dual basis: the source states these facts. The editor checked them by substitution: Δ°·r″ =
  ΔᵀΣ_Q^(−½)OΓ^¼Γ^(−¼)OᵀΣ_Q^½r = Δ·r, and E r″r″ᵀ = Γ^(−¼)OᵀBOΓ^(−¼) = Γ^½. (The source writes V for O, V_q for V° and
  g″ for Δ°.)
- Corollary 1.3.2: `research/groupings/REPORT.md` §2.4, which states the rms form ("an rms slack of Σ √γᵢ"). The floor
  is Corollary 1 of the consolidated proofs; κ_k ≥ k is from `research/proofcheck/constants.py` and the remarks on
  Corollary 2.2.2. The remark on the PCA design is from the same section.
- Editor's query 1 asks what `design/system.md` means by the dual pair minimising "the expected width".

*As built.* Clusters are grouped by k-means on their centre directions, and each group gets its own basis. Σ_Q is fitted
once for all groups from 3,000 corpus rows used as pseudo-queries, with offsets Δ = q − (q·m̂)m̂ to 40 clusters drawn by
size and a ridge of 0.1·tr(Σ_Q)/n. An optional sample of expected queries can be mixed in (the **mixed fit**). The fit
affects cost only, because every bound in this chapter holds for any basis (`design/system.md` §2.1,
`research/dual-basis-prototype/REPORT.md` §1). Three offset conventions are in play: the weights' profile uses q − m,
this fit uses q − (q·m̂)m̂, and queries use the built α. They affect cost only, for the same reason. Groups with fewer
rows than n are §1.9, defect 8.

*Measured* [measured]. The dual basis cuts what a query reads, most of all for OOD queries when a sample of them is
mixed into the fit. With nothing read it barely beats the earlier PCA basis, so its gains come from how it spreads
energy across the levels.

- *Exact coordinates* (`research/groupings/REPORT.md` §3.3, numpy, 1M, K = 1,000, 369 OOD queries (text prompts) and
  100 in-distribution ones, a per-member read in dyadic blocks). Coordinates read per row at answers of
  0.01 / 0.1 / 1 / 5% fell, for OOD queries, from 44.9 / 64.9 / 116.7 / 202.0 in the PCA basis to
  37.7 / 54.9 / 99.9 / 175.9 with the geometric mean fitted on data only and 25.3 / 38.8 / 75.8 / 142.1 with the mixed
  fit. For in-distribution queries they fell from 4.2 / 10.5 / 37.0 / 112.3 to 2.8 / 6.8 / 23.0 / 68.8 (data only)
  and 3.0 / 7.3 / 24.9 / 74.6 (mixed). The best diagonal weights in the PCA basis, fitted to the OOD queries, reached
  only 43.2 / 62.7 / 113.6 / 197.9 for them.
- *Native quantised code* (`research/dual-basis-prototype/REPORT.md` §§2–3, Rust version 2 prototype, 1M, 200
  in-distribution and 369 OOD queries (text prompts), `bytesq`). Against the PCA basis, the data-only fit cut bytes per
  row by 9 / 17 / 24 / 30% for in-distribution queries and 10 / 9 / 7 / 6% for OOD ones. The fit mixing corpus rows
  with 2,206 held-out prompts cut them by 6 / 13 / 19 / 25% and 34 / 32 / 28 / 25%. Every variant gave 0 wrong
  answers, 0 deterministic and 0 randomised violations, and exact k-NN on 569 of 569 queries. On the index of
  `design/system.md`, supplying the text training prompts cut OOD bytes by a further 20–22% at answers of 1–75%
  (`research/native-prototype/results/combined/s1/bytes_dual_vs_dualmix.log`).
- *The dead-list entry overturned* (`research/dual-basis-prototype/REPORT.md` §6, `tools/clipcheck.py`, 12 groups,
  220,263 rows, 569 queries). `research/origins/FINDINGS.md` §7 had recorded simultaneous diagonalisation as hurting
  beyond 16 B. Re-run in the same quantiser, the loss came from fitting Σ_Q per group to nearest-cluster offsets. With
  the global fit above, the dual pair narrowed the mean certified half-width against PCA by 19% at 4 B and 32% at 96 B
  for in-distribution queries, and by 17% at 96 B for OOD ones. Clip rates were 2.0–2.6% in every basis, so clipping
  was not the cause. Why the per-group fit fails (it gives no bits to directions where real offsets still carry energy)
  is [conjecture].
- *Zero-bit slack.* With nothing read, the plain M-ball in the dual basis barely beats PCA (in-distribution 0.149
  against 0.152, OOD 0.228 against 0.232; the mixed fit gains 9% on OOD queries), so the byte gains come from compacting
  energy across levels (`research/dual-basis-prototype/REPORT.md` §6, `tools/diag_sq.py`). The block-by-block bound in
  exact coordinates of `research/groupings/REPORT.md` §3.3 (`tables/bases.txt`) falls further: for OOD queries from
  0.250 in the PCA basis to 0.213 with the data-only fit and 0.190 with the mixed fit, and for in-distribution ones from
  0.248 to 0.181 and 0.188. `research/dual-basis-prototype/REPORT.md` quotes only the 0.250 → 0.190 pair, which is the
  mixed fit. The two measures have not been reconciled (Open, Editor's query 12).
- *Grouping in the same metric.* Assigning rows to the centre nearest in the M⁻¹ norm instead of by cosine changed
  coordinates read by at most 0.7 per row (under 1% for OOD queries; 0.1 per row, up to 4%, for in-distribution ones)
  and moved only the group-ball bound, which the sorted range already beats (`research/groupings/REPORT.md` §3.4,
  `prep_m.py`).

### 1.4 The codes as built

The bounds of §1.2 hold for any code that stores ν_ℓ ≥ ‖D_ℓ⁻¹e_ℓ‖. This section describes the codes the index uses:
the deterministic levels, the randomised levels of chapter 3, and the scalars stored with them.

**The deterministic levels.** The six deterministic levels code z̃/η, the row's stored coordinates divided by the
**item scale**

    η = ‖r‖/√(Σλ),

with ‖r‖ taken from the key (Lemma 1.1.2) and Σλ the sum of the group's residual variances λ_i. Dividing by η puts every
row on a common scale, so one code serves rows of every residual norm. Under the dual basis Σλ is replaced by the
group's mean ‖r‖², which equals Σλ only for an orthogonal basis.

Each coordinate of z̃/η is coded additively: first a tree field of depth 1, 2 or 4 on Gaussian centroids, then 1-bit
residual stages. A greedy nested allocation gives each next bit to the coordinate with the largest profile-weighted gain
per bit, minimising Σ_i √(λ_i·Q_i·g_tree(b_i)), where Q_i is the profile's mean square offset (§1.2), b_i the bits
given to coordinate i and g_tree(b) the distortion of a b-bit tree quantiser on a unit Gaussian. Because the allocation
is nested, every level refines the one before. A level's new bits are packed into self-contained 4-bit **units**, stored
in blocks of 32 rows with transposed nibbles, so a query scores a level by looking each unit up in a 16-entry table and
adding (the fast-scan layout); ŝ_ℓ is the sum of these lookups. Each level also stores the 4-bit norm code c_ν of ν_ℓ
(§1.2).

On real residuals a quarter to a third of coded coordinates lie beyond the code's reach (Measured). That only makes
ν_ℓ larger, so it costs width and not soundness.

**The randomised levels.** Four further levels end at 56, 96, 160 and 256 bytes. They code the error that the 32-byte
prefix leaves, weighted by the profile, ordered by importance and split into blocks at 1/8, 7/24 and 5/8 of n (96, 128,
256 and 288 positions at n = 768). Each block has its own Haar rotation drawn from ω and shared by every group. Each
rotated coordinate is coded as a nested uniform binary expansion with a scale chosen per row from six values, and a
block's rate only rises from one level to the next. The code supports chapter 3's error law, Lemma 3.2.1: after the
rotation, a block's coding error is orthogonal to the block y_j, has length ‖y_j‖ tan φ_j, and points in a uniformly
random direction. The constants are in chapter 3.

**The stored scalars.** The first randomised level stores ‖y_j‖ per block in 8 bits, and each rise of a block stores
the estimator's scale κ_j in 4 or 8 bits and tan φ_j in 4 bits. ‖y_j‖ and tan φ_j are rounded up: the encoder rounds
up against the stored tables, and the build asserts for every row, level and block that the decoded ‖y_j‖ and tan φ_j
are at least the true values; values off the grids escape to exact floats. Rounding these up is safe by chapter 3's
Theorem 3.8.1: the probability that the randomised error exceeds x is non-decreasing in each block's error scale, so a
larger stored scale only widens the bound (Theorem 3.8.2 applies this per row; for the plain rule it is an inclusion
of events, chapter 3's Proposition 3.10.1). The rounding of κ_j is covered by a
deterministic term (below). The tables are fitted to round up with the least excess,
and each 256-entry table is the product of two 16-entry tables indexed by the two nibbles of the code, so decoding is
two byte permutes and a multiply.

The randomised levels keep a deterministic part. A block not yet coded contributes ‖y_j‖·‖Δ_j‖ by Cauchy–Schwarz, and
the 32-byte prefix's error, table and κ rounding, the rounding of the rotated weights and floating-point evaluation
add further terms. Chapter 3, §3.10 proves these terms sufficient (Theorem 3.10.8).

*Status and sources.*

- The deterministic levels: `design/system.md` §2.1 and `research/per-item-code/REPORT.md`; the item scale:
  `research/per-item-code/REPORT.md` item 3, and for the dual basis `research/dual-basis-prototype/REPORT.md` §4
  change 2.
- The randomised levels: `design/system.md` §2.1, `research/native-prototype/REPORT_BOUNDS.md` "The quantiser".
  Lemma 3.2.1 is Lemma 8 of the consolidated proofs.
- The stored scalars: `design/system.md` §2.1, `research/native-prototype/REPORT_BOUNDS.md` Part 1. Rounding up is
  result R1 of `research/design-studies/bounds3/REPORT.txt` (Theorem 3.8.1 of chapter 3, with Theorem 3.8.2 for its use).
- The deterministic part of the randomised levels: `design/system.md` §2.2.

*Measured* [measured]. The deterministic code is simple in practice, and from 96 B on the randomised half-width is all
random term.

- *What the encoder does on real residuals* (`research/dual-basis-prototype/REPORT.md` §6, `VEXACT_CLIPSTATS`, all 1M
  rows). Every coded deterministic coordinate is a sign (±0.798, the mean of a half-Gaussian) followed by up to four
  1-bit stages, and tree depths 2 and 4 are never chosen. Under the PCA basis, 31.7 / 28.2 / 25.5 / 23.3% of coded
  coordinates lie beyond the code's reach at 4 / 8 / 16 / 32 B, and that excess is 14.7 / 19.1 / 25.8 / 35.5% of the
  squared weighted error. The dual variants are within 2.5 points of these figures. Coded values beyond 3 and 4
  standard deviations occur at 0.301% and 0.0118%, against 0.27% and 0.0063% for a Gaussian, and the kurtosis is 3.08.
- *The code it replaced.* The fixed-rate tree code replaced an escape code (a sign, a unary index on a fixed grid, then
  halvings), which read 13–30% fewer bytes than the first scalar code (`research/origins/DESIGN.md` §5) but decoded at
  15–20 ns per coded byte (`research/design-review/REPORT.md` §1.1). The fixed-rate code costs 1.5–2.0% more bytes on
  BioCLIP-2 and decodes 10–17 times faster (`research/per-item-code/REPORT.md`, "Bytes against time"; the times are
  [model], estimated from measured decode rates).
- *Escapes.* 41,393 stored scalars escape to exact floats at 1M (`research/native-prototype/REPORT_BOUNDS.md` Part 1).
- *Why every rounding direction is checked.* A relative block-norm code that rounded values below its grid up to the
  grid's minimum broke the reconstruction-scale bound in 542 cases, and a fallback on both sides removed them
  (`research/per-item-code/REPORT.md`).
- *The deterministic part at 56 B* (`research/native-prototype/REPORT_BOUNDS.md` Part 2, `study/bounds_study.py`, a
  dump of 9.7M intervals on a 50k index, 10 item queries and 10 OOD queries (text prompts)). The
  mean half-width at 56 B was 0.080, of which 0.062 was the Cauchy–Schwarz term on the three uncoded blocks; from 96 B
  on the random term was the whole half-width.

### 1.5 How far the codes are from optimal

Chapter 2 proves **floors**: lower bounds on the mean half-width E h of any sound certificate with a given number of
stored bits. This section measures the codes of §1.4 against them and says where the gap lies. With γ_i and κ_k as in
chapter 0, and for Gaussian r, Δ Gaussian and independent of r, and a message of at most B bits, the two floors are:

- the **volume floor**, Corollary 2.2.2 [proved, refereed]: every sound certificate has
  E h ≥ κ_k·(γ₁⋯γ_k)^(1/2k)·2^(−B/k) for every k with γ_k > 0;
- the **water-filling floor**, Theorem 2.3.6 [proved, refereed] (formerly Conjecture 2.9.1): E h ≥ Σ_i √min(γ_i, θ),
  with θ the water level for B.

**The randomised quantiser.** [computed] A search over the ratio of successive steps at every depth, on Gaussian blocks
of 128 and for the six rise schedules in use, found halving optimal in every case. At one rise of 2 bits the code's
tan²φ is 0.133, the Lloyd–Max value for a Gaussian (the least mean square error of a 2-bit scalar quantiser). Nesting
costs something: at 2 bits the code reaches 0.179 against 0.137 when the same block must also serve 3 and 6 bits, and
unequal steps do not recover it.

**The deterministic levels against the floors.** [computed] With real residuals, Gaussian offsets and every stored bit
counted, the deterministic levels on BioCLIP-2 sit at 1.34–1.37 times the water-filling floor before the changes of
`research/per-item-code/REPORT.md` and 1.17–1.21 times after, which is 1.60–1.86 and 1.42–1.66 times the volume floor.
On BioCLIP-2.5 (n = 1,024) the figures are 1.30–1.31 and 1.17–1.18 against the water-filling floor and 1.58–1.78 and
1.44–1.65 against the volume floor. The water-filling figures were computed while that floor was still Conjecture 2.9.1. Chapter 2 §2.8 gives the same figures with the item-offset profile's rows beside them.

At the early levels most of the gap was stored scalars and not the shape of the quantiser. What remains is the
per-coordinate scalar quantiser's loss against the rate–distortion bound (1.13–1.46 times) and, at the deep levels, the
fixed-rate tree code against entropy coding (about 1.1–1.25 times). An E8 lattice could recover about 7% of width at
depth 3 and beyond [conjecture]; it is not built.

No floor is proved for the real data, for five reasons: the residuals are non-Gaussian; the offsets were taken
diagonal in the residual basis; queries are neither Gaussian nor independent of rows; the shared local bases (about 600
bits per row at 1M) are not counted; and a stored scalar m·e, the centre's product with the coding error, is
information about r.

**Structure beyond second order.** The floors use only second moments. A code could also exploit the negentropy J,
how far the residuals' law is from a Gaussian with the same covariance. Held-out cross-entropy under explicit models
bounds J from below; modelling it would save at most 3–8% of bytes read on the BioCLIP sets and under 1% on the text
sets (Measured).

*Status and sources.*

- The randomised quantiser: `research/native-prototype/REPORT_BOUNDS.md`, `study/quant_study.py`.
- The floors comparison: `research/per-item-code/REPORT.md` (`floor2.py`). Chapter 2's Editor's queries 12 and 17 say
  what `floor2.py` measures and which "before" it uses.
- The referee (`research/proofcheck/REFEREE.md`, "Headline claim") checked an earlier version of this comparison,
  narrowed it, and listed the five reasons above. [computed] The escape code of an early design study (agent 1 in the
  sources) sits 1.36–1.42 times above the volume floor at 96–576 B, but only on synthetic Gaussian residuals with
  diagonal spectra and independent Gaussian offsets, and the earlier scalar code sat 1.5–1.7 times above it at 96–192 B
  and 2.7–9 times beyond. Ratios that divided a certificate using three stored scalars by a floor that did not count
  them were corrected from 1.40 / 1.36 / 1.36 / 1.41 / 1.55 / 2.02 to 1.61 / 1.52 / 1.49 / 1.51 / 1.65 / 2.11. Editor's
  query 4 separates these ranges from the ones above.
- Structure beyond second order: `research/embedding-entropy/REPORT.md`.

*Measured* [measured] (`research/embedding-entropy/REPORT.md`). Structure beyond second order is worth at most 3–8% of
bytes read on the BioCLIP sets and under 1% on the text sets.

- On BioCLIP-2 (n = 768, 200k) J is 80 bits per row, and modelling it would lower the floor by a factor of 0.93, or 0.89
  with an ICA rotation. A usable code at matched distortion saves 1.9–4.0% of bits, a finer Gaussian mixture about 9%,
  and prediction from neighbours 3.5%. On BioCLIP-2.5 the floor factor is 0.83 (0.79) and the usable saving 4.9–10.4%.
- On GloVe, NYTimes, ada-002 and text-embedding-3-large every marginal or scale model saves under 1%. The heavy tails of
  the image embeddings are almost entirely per-cluster and per-row scale variation.
- Bytes read would fall by at most 3–8% on BioCLIP and under 1% on the text sets. By the report's cost law, which
  turns bits saved into bytes read and gives these figures, closing the escape code's 1.36–1.42× quantiser gap (the
  referee's figure for the early study's code, not the fixed-rate code as built) is estimated to be worth 1.3–1.6
  times in bytes [conjecture].

### 1.6 Soundness of rounding in the integer kernel

The certificate of 1.2.3 is a real inequality. The index does not evaluate it row by row in floating point: it decides
the deterministic levels in integers, 32 rows at a time with byte shuffles and 16-bit additions, comparing integer sums
with integer thresholds (`design/system.md` §2.2). This section shows that every integer decision is implied by the
real certificate. The steps it rests on are proved: the accumulators' bound (Lemma 1.6.1, refereed; its count with the
built B_ℓ and δ_ℓ, unrefereed), the thresholds (Lemma 1.6.2) and the margins (Lemma 1.6.3). One condition on the
tables, that every field straddles zero, is not asserted by the code on the path with own tables, and the compare is
exact only up to 127 units (§1.9, defect 3). With Theorem A the integer decisions are then decisions about q·x itself.
The section ends with the full-vector step, whose f32 bound is proved for both kernels, on AVX-512 under a named
hypothesis on the hardware reduction.

**How the results combine.** Per cluster and level the kernel keeps 16-bit tables and integer margins, one pair per
norm code c_ν; per row it computes integer thresholds; a row is IN or OUT when the sum Θ of the table entries it looks
up clears a threshold by a margin (figure 1.3). Theorem 1.6.4 shows that IN implies the lower end of the certificate of
1.2.3 and OUT its upper end, under four hypotheses, each proved for the build (the first and the fourth given C9 on the path with own tables):

- the table sums are within δ_ℓ of ŝ_ℓ, and within δ°_ℓ, δ_ℓ less its multiplicative slack: Lemma 1.6.1 with the count
  and the slack after it, and Proposition 1.6.8 for the combined tables the index uses by default;
- the thresholds are rounded outward: Lemma 1.6.2;
- the margins are rounded upward: Lemma 1.6.3;
- the two-word compare equals the exact integer compare: Lemma 1.6.5 when no word overflows, and Proposition 1.6.7 with
  the saturating arithmetic as built. The design's own argument that no word saturates, 1.6.6, is refuted.

The real certificate in turn contains q·x by Theorem A, so an integer decision is correct for the score (integer
decisions against the score, after Theorem 1.6.4).

![Figure 1.3: the integer kernel, with the result that justifies each step](fig/1-integer-kernel.svg)

The results describe the kernel at 8c0b316f9, which the kernel referee read. Its arithmetic is unchanged at 041729cf3
(As built). The randomised levels are not decided in integers: the build converts the accumulators to an f32 sum at
the first of them (chapter 3, Lemma 3.10.4) and evaluates them in f32. Chapter 3, §3.10 proves that evaluation sound
(Theorem 3.10.8); the design's Lemma R is not built.

*Conventions.* In this section q·m, α, h_fix and m·r denote the f32 values the code uses, widened to f64. σ is one f32
step shared by a cluster's deterministic levels, and η > 0 is the item scale, computed in f32 from the 16-bit key. A
**part** is the set of units a level adds. For each unit, L_u(v) is the ideal table entry, computed in real arithmetic
on the f32 weights, and ŝ_ℓ is the sum of the ideal entries the row looks up through level ℓ. This is 1.2.3's ŝ_ℓ on
the f32 weights; e_fl covers the difference. ψ_ℓ is the caller's dial at level ℓ and ψ_max its largest value over the
deterministic levels; tol is chapter 0's tolerance d as the kernel receives it.

**The tables.** On the path with own tables, the computed table t_u(v) is an f32 fused multiply–add chain over at most
four fields, b_u is the f32 sum of the fields' minima, and

    θ_u(v) = rne((t_u(v) − b_u)·fl(1/σ)), clamped to [0, 65,535],

held as a high part and a low byte, with rne rounding to nearest even. On the default path the tables are combined from
the group's and the centre's (Proposition 1.6.8). B_ℓ is the signed sum of the offsets over the units through level ℓ,
rounded to f32 per part. The accumulators are unsigned sums, and nothing is added to them per level. δ_ℓ (the sources
write e_ℓ) is the sum of the error bounds of the parts through level ℓ, times (1 + 10⁻⁶). For a part of n_p units with
own tables the bound is

    n_p·σ/2·(1 + 10⁻⁶) + (48 + 2n_p)·2⁻²⁴·Σ|w|·max|E| + 10⁻³⁰,

where Σ|w|·max|E| is the code's bound on the magnitude of the part's table values (the weights' magnitudes times max|E|,
the largest decoded field value; E is not the coding error e). Write Sa_p for it on part p, and Sa_u for the same
quantity over the fields of one unit u. The first term is half a step per unit, for rounding to the grid; the second covers the floating-point
evaluation. The step is chosen so that the clamp never acts: if every deterministic field straddles zero (the least of
its 16 values is at most 0 and the largest at least 0; condition C9), then σ ≥ (largest unit range)·(1 + 1/512)/65,535
keeps every entry below 65,408, and an entry's float error is below 0.04 steps, so the bound `qsum` on the sum of the
units' largest entries holds. The condition is needed, because the float error of t_u(v) − b_u is relative to Sa_u and
not to the unit's range. It holds for the shipped tree tables and the ±δ stages; the code does not assert it (As
built). A slightly negative t_u(v) − b_u rounds to 0 within the float term. The code asserts that the sum of the units' largest entries is at most 256·IHMAX, so Θ below lies in
[0, THETA_MAX].

**Lemma 1.6.1** (the accumulators). [proved, refereed] Let Hs be the sum of the high parts and Ls the sum of the low
bytes looked up for a row through level ℓ, and Θ = 256·Hs + Ls. Then Θ is exactly the sum of the θ_u looked up. If,
moreover, every entry looked up satisfies |σθ_u(v) + b_u − L_u(v)| ≤ δ_u, and B_ℓ = Σ b_u and δ_ℓ ≥ Σ δ_u over the
units through level ℓ, then

    |σΘ + B_ℓ − ŝ_ℓ| ≤ δ_ℓ.                                                    (1)

*Proof.* 256·hi + lo reconstructs each θ_u exactly, so Θ = Σθ_u. Summing the per-unit bounds over the units read gives
(1). ∎

So the query can work with the integer Θ in place of ŝ_ℓ at a known cost δ_ℓ. Two facts make (1) hold for the build,
with the built B_ℓ, which is the f64 sum of the parts' f32 offsets and not Σ b_u.

*The count.* [proved, unrefereed] Under C1 and C7, and C9 on the path with own tables, |σΘ + B_ℓ − ŝ_ℓ| ≤ need_ℓ for the
built B_ℓ, where need_ℓ is the sum over the parts through level ℓ of Σ_u min(σ/2, 2.001·Sa_u) + 11.02·2⁻²⁴·Sa_p with own
tables, and of the bound of Proposition 1.6.8 with combined tables. On the path with own tables an entry is within
min(σ/2, 2.001·Sa_u) + 10.01·2⁻²⁴·Sa_u of its ideal value (the fused chain 4; the subtraction, the reciprocal of the step
and the product, 3 on a difference of up to twice that magnitude), the f32 cast of the part's offset adds 1, and the
allowance is 48 + 2n_p ≥ 56 units of 2⁻²⁴·Σ|w|·max|E|. The f64 sum of the f32 offsets differs from the exact sum of the
units' offsets by that eleventh unit, so need_ℓ covers the built B_ℓ: it is the triangle inequality
δ_ℓ ≥ Σ δ_u + |B_ℓ − Σ b_u| of Editor's query 24, written out. With need_ℓ ≤ δ_ℓ (the slack, below), (1) holds with the
built B_ℓ and δ_ℓ.

*The slack.* [proved, refereed] Under the same conditions, with δ°_ℓ = δ_ℓ/(1 + 10⁻⁶)², need_ℓ ≤ δ°_ℓ, and on the path
with own tables need_ℓ ≤ δ°_ℓ − 42·2⁻²⁴·Σ_p Sa_p; and δ_ℓ − δ°_ℓ ≥ 2.0004ū·(|B_ℓ| + δ_ℓ). Consequently (1) holds with
δ°_ℓ in place of δ_ℓ; that consequence rests on the count and is [proved, unrefereed].

*Proof.* δ°_ℓ is at least 1 − 1.0001·10⁻⁶ times the sum of the parts' bounds as cast to f32, and each cast loses at most
2⁻²⁴ relative. So on the path with own tables a part contributes at least n_p·σ/2·(1 − 6.0·10⁻⁸) + 55.98·2⁻²⁴·Sa_p: the
grid term of δ°_ℓ is *below* half a step per unit, by 3·10⁻⁸ of a step, and the float term must pay for it. If
Sa_u ≥ σ/5, then 3·10⁻⁸·σ ≤ 2.52·2⁻²⁴·Sa_u, and 55.98 − 11.02 − 2.52 ≥ 42 units remain. If Sa_u < σ/5, every entry of the
unit is 0 and its error is at most 2.001·Sa_u + 11.02·2⁻²⁴·Sa_u < 0.41σ, which leaves 0.09σ ≥ 42·2⁻²⁴·Sa_u. With combined
tables the grid term is short by 3·10⁻⁸ of a step a unit, within the 8.2·2⁻²⁴ of a step a unit that the term
3·2⁻²⁴·65,536 of Proposition 1.6.8 has over its need, and the centre's grid term, cast twice, is covered by the centre's
float term in the same two cases. Last, δ_ℓ − δ°_ℓ ≥ 1.99·10⁻⁶·δ_ℓ, while δ_ℓ ≥ 55·2⁻²⁴·|B_ℓ| (own tables) or
3.9·2⁻²⁴·|B_ℓ| (combined), and 1.99·10⁻⁶·3.9·2⁻²⁴ ≥ 2.0004·ū·1.01. ∎

So the slack that survives the casts is not in the grid term at all; it is in the float term, and the proof needs the
case split on Sa_u against σ (Editor's query 16, settled).

**The margins.** For a norm code c_ν < 15, in f64,

    X_ℓ(c_ν) = dwa_ℓ·pconst_ℓ·(1 + 10⁻⁶)·ntab_ℓ[c_ν] + ewdet,

which is w_ℓ(c_ν) + e_fl of 1.2.3: dwa_ℓ is the f32 upper bound on ‖D_ℓΔ_V‖, pconst_ℓ·ntab_ℓ[c_ν] is the decoded norm
ν_ℓ(c_ν), and ewdet is the weight-rounding term e_fl. Then

    Rin_ℓ(c_ν) = up((X_ℓ(c_ν) + δ_ℓ − B_ℓ)/σ),    Rout_ℓ(c_ν) = up((B_ℓ + δ_ℓ + ψ_ℓ·X_ℓ(c_ν))/σ),

with up(x) = ⌈x + (|x| + 1)·10⁻¹²⌉ rounding outward. A margin is kept only if RIN_MIN ≤ Rin_ℓ(c_ν) < RSENT
(ROUT_MIN ≤ Rout_ℓ(c_ν) < RSENT). Otherwise, and for the escape code c_ν = 15, it is the sentinel RSENT. The constants
are RIN_MIN = THETA_MAX − TMAX + 1 = −4,047,166, ROUT_MIN = TMIN = −6,144,000, RSENT = 8,388,352, THETA_MAX = 2,097,088
and TMAX = 6,144,255.

**The thresholds.** Per row, once, in f64,

    K_in = (t − tol + h_fix − q·m − α·m·r)/η,          K_out = (t − ψ_max·h_fix − q·m − α·m·r)/η,
    T_in = clamp(⌈y_in + slack + |y_in|·2⁻⁴⁶⌉),        T_out = clamp(⌊y_out − slack − |y_out|·2⁻⁴⁶⌋),

with y = fl(K/σ), slack = (|t| + |h_fix| + |q·m| + |α·m·r|)·2⁻⁴⁶/(ησ), and the clamp to [TMIN, TMAX]. When the query
asks for out decisions only (`out.iv`), K_in = +∞ and T_in = TMAX, so the integer levels take nothing in.

**The rule.** With Θ as in Lemma 1.6.1,

    IN at level ℓ  iff  Θ − Rin_ℓ(c_ν) ≥ T_in  (non-strict),       OUT at level ℓ  iff  Θ + Rout_ℓ(c_ν) < T_out  (strict),

both evaluated by the two-word compare and then masked by the live lanes. The real statement each is meant to imply,
which verify mode tests, is, with est = q·m + α·m·r + η·ŝ_ℓ and hh = η·X_ℓ(c_ν) + h_fix,

    IN ⟹ est − hh ≥ t − tol,        OUT ⟹ est + ψ_ℓ·hh < t.

**Lemma 1.6.2** (the thresholds in f64). [proved, refereed] Let ū = 2⁻⁵³, and let η, m·r, α, q·m, h_fix and σ be f32
values, exact in f64, with no f64 underflow or overflow. Then the argument of the ceiling in T_in is at least K_in/σ,
and the argument of the floor in T_out is at most K_out/σ, for any tol and any dial.

*Proof.* Write mag = |t| + h_fix + |q·m| and a = α·m·r, which is exact in f64 (two f32 factors). The caller's
c_in = fl(fl(fl(t − tol) + h_fix) − q·m) differs from its exact value by at most ū(1 + 2ū)(3|c_in| + 2h_fix + 2|q·m|),
using |t − tol| ≤ |c_in| + h_fix + |q·m|; c_out by at most ū(1 + ū)(2|c_out| + |q·m|), whatever ψ_max is, because
ψ_max·h_fix is exact. The subtraction of a, fl(1/η), fl(1/σ) and two products are five relative roundings, so

    |y − K/σ| ≤ 8.03ū·|y| + ū·(3.001|a| + 2.001(h_fix + |q·m|))/(ησ).

The computed slack is at least 127.99ū·(mag + |a|)/(ησ) (seven roundings), the relative term is exactly 128ū·|y|, and
the two additions lose at most 2.01ū(|y| + slack). So the argument of the ceiling exceeds K_in/σ by at least
117.96ū·|y| + 124.9ū·(mag + |a|)/(ησ) ≥ 0, and the argument of the floor is below K_out/σ by as much. ∎

The thresholds subtract nearly equal numbers and divide by a small η, so their error is absolute; a slack in
proportion to the terms' sizes covers it, with a factor of 14.7 to spare on the relative term and 42 on the absolute
one.

**Lemma 1.6.3** (the margins in f64). Let δ°_ℓ = δ_ℓ/(1 + 10⁻⁶)², δ_ℓ less its multiplicative slack (its two factors
of 1 + 10⁻⁶), and assume no f64 underflow or overflow. Then, for every margin that is kept (not the sentinel), and B_ℓ
of either sign,

(i) [proved, refereed] σ·Rout_ℓ(c_ν) ≥ B_ℓ + δ_ℓ + ψ_ℓ·X_ℓ(c_ν) − 2.0004ū·(|B_ℓ| + δ_ℓ) ≥ B_ℓ + δ°_ℓ + ψ_ℓ·X_ℓ(c_ν);

(ii) [proved, refereed] σ·Rin_ℓ(c_ν) ≥ X_ℓ(c_ν) + δ_ℓ − B_ℓ − 1.0002ū·|B_ℓ| ≥ X_ℓ(c_ν) + δ°_ℓ − B_ℓ;

(iii) [proved, unrefereed] in real arithmetic, pconst_ℓ·η·ntab_ℓ[c_ν]·(1 + 10⁻⁶) exceeds the row's true weighted error norm ρ_e (the
quantity that η·ν_ℓ bounds) by a factor of about 1 + 1.9·10⁻⁶, which covers the two f32 products and the f64
roundings in X_ℓ(c_ν).

*Proof.* (ii) Let Q = (X + δ_ℓ − B_ℓ)/σ. The code rounds X + δ_ℓ, subtracts B_ℓ and divides: the computed quotient is
at least Q − 3.01ū|Q| − 1.0001ū|B_ℓ|/σ, the last term because X + δ_ℓ is rounded before B_ℓ is subtracted. `up` adds
at least 0.999·10⁻¹²·(|Q| + 1), which covers the relative term. (i) The same with ψ_ℓ·X and B_ℓ + δ_ℓ each rounded
before they are added: the loss is 2.0002ū|B_ℓ + δ_ℓ|/σ. In both, the second inequality is the slack after Lemma 1.6.1,
δ_ℓ − δ°_ℓ ≥ 2.0004ū(|B_ℓ| + δ_ℓ), which holds because δ_ℓ contains at least 3.9·2⁻²⁴·|B_ℓ| of float allowance; σ is
an f32, and the product with it is exact in the reals. (iii) X is computed in f64
from f32 factors, with three roundings. The encoder guarantees fl32(fl32(pconst·η)·ntab[c_ν]) ≥ ρ_e(1 + 10⁻⁶) + 10⁻¹²
for the true weighted error norm ρ_e (checked by a loop on the stored code), so the real pconst·η·ntab[c_ν]·(1 + 10⁻⁶)
exceeds ρ_e by a factor of about 1 + 1.9·10⁻⁶. That covers the two f32 products (1.2·10⁻⁷) and the f64 roundings. ∎

So `up` and the slack of δ_ℓ together cover the margins for either sign of B_ℓ, and δ°_ℓ still bounds the error in
(1). Theorem 1.6.4's hypotheses on the margins and on (1) are therefore proved for the build, given that no entry is
clamped: on the path with own tables that is the straddle condition C9, which the code does not assert (Editor's query
16, settled).

**Theorem 1.6.4** (integer decisions are implied by the real bound, as built). [proved, unrefereed] Suppose that (1)
holds with the built B_ℓ and with an allowance δ°_ℓ ≤ δ_ℓ (the count and the slack after Lemma 1.6.1, under C9 on the
path with own tables), that σ·Rin_ℓ(c_ν) ≥ X_ℓ(c_ν) + δ°_ℓ − B_ℓ and σ·Rout_ℓ(c_ν) ≥ B_ℓ + δ°_ℓ + ψ_ℓ·X_ℓ(c_ν) (Lemma
1.6.3 (i), (ii)), and that T_in ≥ K_in/σ and T_out ≤ K_out/σ (Lemma 1.6.2, for thresholds the clamp leaves unchanged;
Proposition 1.6.7 deals with clamped ones). Let h_fix ≥ 0, X_ℓ(c_ν) ≥ 0 and
ψ_ℓ ≤ ψ_max. Then

(i) IN at level ℓ implies est − hh ≥ t − tol, which is the lower end of the certificate of 1.2.3, whatever the dial;

(ii) OUT at level ℓ implies est + ψ_ℓ·hh < t. For ψ_ℓ ≥ 1 this implies that the upper end of the certificate of 1.2.3
is below t; for ψ_ℓ < 1 it is a statistical exclusion and nothing more.

*Proof.* (i) Θ ≥ T_in + Rin_ℓ(c_ν) gives σΘ ≥ K_in + X + δ°_ℓ − B_ℓ, so ŝ_ℓ ≥ σΘ + B_ℓ − δ°_ℓ ≥ K_in + X by (1).
Multiplying by η > 0 gives q·m + α·m·r + η·ŝ_ℓ − (η·X + h_fix) ≥ t − tol, which is est − hh ≥ t − tol. (ii)
Θ + Rout_ℓ(c_ν) < T_out gives σΘ + B_ℓ + δ°_ℓ + ψ_ℓ·X < σT_out ≤ K_out, so ŝ_ℓ + ψ_ℓ·X < K_out by (1), and
q·m + α·m·r + η·ŝ_ℓ + ψ_ℓ·η·X + ψ_max·h_fix < t. Because h_fix ≥ 0 and ψ_max ≥ ψ_ℓ, est + ψ_ℓ(η·X + h_fix) < t. When
ψ_ℓ ≥ 1, hh ≥ 0 gives est + hh ≤ est + ψ_ℓ·hh < t. ∎

So, under these hypotheses, an integer decision is never one the real certificate does not imply, and the hypotheses
are proved for the build, given C9 on the path with own tables (the first through the count after Lemma 1.6.1, the
fourth through `qsum`). Every rounding widens: Rin and Rout are rounded up, T_in up
and T_out down. Ties fall on the safe side, because IN is non-strict and OUT strict at every step. A row whose score
equals t therefore cannot be OUT while the certificate of 1.2.3 holds, and may be IN only if its lower bound equals its
score; Θ + Rout = T_out leaves the row undecided.

**Integer decisions against the score.** [proved, unrefereed] Assume C1–C8 of Theorem A and, on the path with own
tables, C9. On the integer path with own or combined tables, IN at level ℓ implies q·x ≥ t − tol, and OUT at level ℓ
with ψ_ℓ ≥ 1 implies q·x < t.

*Proof.* Lemmas 1.6.1–1.6.3, with the count and the slack after Lemma 1.6.1, are the hypotheses of Theorem 1.6.4, and
Proposition 1.6.7 is the compare (C1 gives its 64 units, and C9 its bound on Θ through `qsum`). So IN gives
est − hh ≥ t − tol and OUT gives est + ψ_ℓ·hh < t. It remains that |q·x − est| ≤ hh. This is Theorem A's decomposition
with no table term: the key, the basis term, q·m and the dust are within h_fix; the unread part is within η·X_ℓ(c_ν) by
Lemma 1.6.3 (iii) with the bounds on the main term in Theorem A's proof; and the weights are within η·`ewdet` with
combined tables. With own tables the weights may exceed η·`ewdet` by η·2⁻²⁴·Σ_p Sa_p ("With own tables", §1.2); the
slack after Lemma 1.6.1 leaves 42·2⁻²⁴·Σ_p Sa_p of δ°_ℓ unused, so the proof of Theorem 1.6.4 yields
est − hh ≥ t − tol + 42η·2⁻²⁴·Σ_p Sa_p and est + ψ_ℓ·hh < t − 42η·2⁻²⁴·Σ_p Sa_p, which covers it. ∎

So, under the conditions of Theorem A and C9, the integer path is sound for the score itself, not only for the real
certificate; the conditions the code does not assert are those of §1.2, As built, with C9 (As built below).

**Lemma 1.6.5** (the two-word compare). [proved, refereed] For integers d and g, 256d + g ≥ 0 if and only if
d + ⌊g/256⌋ ≥ 0.

*Proof.* Write g = 256f + r with 0 ≤ r < 256. If d + f ≤ −1 then 256(d + f) + r ≤ −1. If d + f ≥ 0 the sum is at least
0. ∎

The kernel evaluates d = Hs − TH ∓ RH and g = Ls − TL ∓ RL on the high and low words (TH, TL and RH, RL) of the
thresholds and margins, and tests d + (g >> 8) with an arithmetic shift. So the lemma makes the 16-bit compare equal to
the full-width one when no word overflows. Proposition 1.6.7 deals with overflow.

**1.6.6 Saturation (the design).** The source's range paragraph chose h = 7 and R_cap = 16,000 so that
2U(2^h − 1) + R_cap + 64 ≤ 32,767 with U = 64 units, and concluded that the saturating additions never saturate.
[refuted] The referee showed that the budget counts R_cap once: on unmasked lanes Hs − TH − RH reaches −48,256, which
wraps to +17,280 under wrapping arithmetic and gives a false IN. Two repairs work: R_cap ≤ 8,222, or every operation
saturating in the order (Hs − TH), then ∓RH, then +(g >> 8), which gave 0 sign mismatches in 4,000,000 random cases.
The built kernel takes the second repair, with signed margins.

**Proposition 1.6.7** (saturation as built). [proved, unrefereed] Suppose that the deterministic levels of a cluster
hold at most 64 units, that every entry lies in [0, 65,535], that the sum of the units' largest entries is at most
256·IHMAX (so Θ ∈ [0, THETA_MAX] and Hs ∈ [0, 8,128]), that T_in and T_out are clamped to [TMIN, TMAX], and that each
margin lies in [RIN_MIN, RSENT) on the IN side or [ROUT_MIN, RSENT) on the OUT side, or equals RSENT. Then

(a) the kernel's IN test, sat(sat(Hs − TH) − RH) + ((Ls − TL − RL) >> 8) ≥ 0 with the last addition saturating and the
low word wrapping, holds exactly when Θ − Rin ≥ T_in, and its OUT test, the same with +RH, +RL and < 0, holds exactly
when Θ + Rout < T_out;

(b) a margin equal to RSENT never decides;

(c) a clamped threshold only withholds decisions.

*Proof.* (a) Hs ∈ [0, 8,128] and TH ∈ [−24,000, 24,000], so Hs − TH ∈ [−24,000, 32,128] is exact. RH lies in
[−15,810, 32,767] on the IN side and in [−24,000, 32,767] on the OUT side, so d = Hs − TH ∓ RH can leave i16 in either
direction, and the second operation saturates. Ls ≤ 64·255, so g = Ls − TL ∓ RL lies in [−510, 16,320] on the IN side
and in [−255, 16,575] on the OUT side, so g is exact in i16 and g >> 8 = ⌊g/256⌋ ∈ [−2, 64]. Lemma 1.6.5 gives
256d + g ≥ 0 ⟺ d + ⌊g/256⌋ ≥ 0 for the true d. If d was not saturated, the last saturating addition can clip
only a sum above 32,767, whose true value is positive, or below −32,768, whose true value is negative, so the sign is
kept. If d saturated high, the true d is at least 32,768, and both the computed word (at least 32,765)
and the true value 256d + g are positive. If d saturated low, the true d is at most −32,769, the computed word is at
most −32,704, and the true value is at most 256·(−32,769) + 16,575 < 0. (b) With R = RSENT,
Θ − RSENT ≤ THETA_MAX − RSENT = −6,291,264 < TMIN ≤ T_in, so the row is never IN, and Θ + RSENT ≥ RSENT > TMAX ≥ T_out,
so it is never OUT. (c) If T_in is lowered to TMAX, then Θ − Rin ≤ THETA_MAX − RIN_MIN = TMAX − 1, so the row is never
IN. If T_out is raised to TMIN, then Θ + Rout ≥ ROUT_MIN = TMIN, which is never below TMIN, so the row is never OUT.
Raising T_in to TMIN or lowering T_out to TMAX makes the test harder to pass. All of this needs Θ ∈ [0, THETA_MAX], which
holds because entries are clamped at 0 and the code asserts the sum of the units' largest entries. ∎

*Up to 127 units.* [sketch: gap named] The report's verdict is that the compare is exact for at most 127 units
("sound with the proof above for at most 127 units"), and its attack found no mismatch at 127. The gap is that the
report writes the ranges of its proof for 64 units only. The editor's reading of them for U units, which is not in the
report and which no referee has read, is as follows. Ls ≤ 255U, so g lies in [−510, 255U] on the IN side and in
[−255, 255U + 255] on the OUT side; both lie in i16 for U ≤ 127, because 255·127 + 255 = 32,640, and then
g >> 8 ∈ [−2, 127]. The bounds on Hs and Θ come from the assertion on the units' largest entries and not from U. The
saturated-low step then reads −32,768 + 127 for the computed word and 256·(−32,769) + 255·127 + 255 for the true value,
both negative (Editor's query 20).

**At 128 units the OUT compare is wrong**, and at 160 units both sides are (Status and sources). The build holds the
deterministic levels to at most 64 units on every integer path, so Proposition 1.6.7 as stated covers it (As built;
§1.9, defect 3, repaired).

**Centre tables.** On the default path the index does not build a cluster's tables from its own weights. It combines
the group's float tables, built once per query, with tables of the centre stored at build time, keeping α
(`design/system.md` §2.2). Proposition 1.6.8 shows that this gives the same estimate and a valid δ_ℓ.

**Proposition 1.6.8** (centre tables as built). [proved, unrefereed]

(i) *Linearity.* The weights of cluster c are w_c = w_q − α_c·w_m, with w_q per (query, group) and w_m the centre in
the same coordinates, rounded to f32; these are the same f32 weights that the path with own tables and verify mode's
f64 reference use. Tables are linear in the weights, so the real table of the combined path is
L^c_u(v) = L^q_u(v) − α_c·L^m_u(v), with L^q per (query, group, level) and L^m per cluster and independent of the query.
The estimate and the real half-width are therefore those of the path with own tables.

(ii) *The combine.* The combined tables compute, for each unit u and nibble value v,
t_u(v) = fl32(Tq_u(v) − θ^m_u(v)·fl32(α·σ_m)) by one fused operation, with Tq_u the group's f32 table, θ^m_u the stored
centre table and σ_m its step. μ_u is the exact minimum of the 16 computed values, θ_u(v) = rne((t_u(v) − μ_u)·fl(1/σ))
is saturated to 16 bits, and the part's offset is Σμ_u − α·Σlo^m_u, rounded to f32, with lo^m_u the centre table's
offset. The error bound of a part, summed
into δ_ℓ, is

    err_q + |α|·err_m + σ·(n_p/2·(1 + 10⁻⁶) + Σ_u (4·2⁻²⁴·mag_u + 3·2⁻²⁴·65,536)) + 4·2⁻²⁴·|off| + 10⁻³⁰,

with err_q = 8·2⁻²⁴·Σ|w_q|·max|E| the group table's float error, err_m the stored centre table's own bound (its grid
step σ_m/2 per unit plus float terms), mag_u the code's bound on the unit's magnitude in steps, and off the part's
offset. With this δ_ℓ, (1) holds.

(iii) The design's bound δ_ℓ ≤ 3Uσ does not hold for the built combine.

*Proof.* (i) is linearity of the table in the weights, in real arithmetic on the f32 weights w_q − α·w_m. (ii) Each
term covers what it names. The FMA's rounding and the rounded factor α·σ_m need 0.5·2⁻²⁴·(|α|σ_m·θ^m_max + max|t_u|)/σ
steps against 4·2⁻²⁴·mag_u. The subtraction and the product with 1/σ need 1.5·2⁻²⁴·65,536 against 3·2⁻²⁴·65,536. The
offset's cast needs 0.5·2⁻²⁴·|off| against 4·2⁻²⁴·|off|. err_q and |α|·err_m carry the float error of the group's table
and the grid and float error of the centre's table, scaled by |α|. Saturation never acts, because
σ ≥ (largest combined range)·(1 + 1/512)/65,533, computed from the same f32 values that the combine recomputes.
(iii) The centre table's grid enters as |α|·σ_m/2 per unit, in the centre table's step σ_m, which is unrelated to the
cluster's step σ. When the query is close to α times the centre in the group's coordinates, the combined range, and
with it σ, is small while |α|σ_m is not. ∎

Part (iii) is a loss of tightness, not of soundness: δ_ℓ can be many steps per unit when the query nearly cancels the
centre (Status and sources).

**Full vectors.** Rows still undecided after 256 bytes are scored from their f16 vector in float32,
with an exact integer product only when the float score lies within its rounding bound of t. "Exact" means exact in f16
arithmetic on the stored vectors and the query rounded to f16, so answers can differ from a float64 brute force only by
rows whose score lies within f16 rounding of t.

Two kernels compute the f32 score s, and every caller compares it with the same coded bound

    e_v = (⌊n/16⌋ + 6 + n mod 16)·2⁻²⁴·‖q‖·√x₂·1.01 + 10⁻¹²

(`full_err_qn`): a row is in if s ≥ fl(t + e_v), out if s < fl(t − e_v), and otherwise scored exactly. `dot_f16`, one row
at a time, sums the products in 16-lane accumulators by fused operations (two on AVX-512, four 8-lane ones on AVX2),
adds the accumulators, reduces the lanes, then adds the last n mod 16 dimensions one at a time. `dot_f16_x4`, four rows
a pass, which makes the bulk decisions of a threshold query and the scores of the exact scan, has one 16-lane
accumulator per row on AVX-512 (two 8-lane ones on AVX2), then the same reduction and tail. Write

    h₁ = ⌈⌊n/16⌋/2⌉ + 5 + (n mod 16)  for `dot_f16`,        h₄ = ⌊n/16⌋ + 4 + (n mod 16)  for `dot_f16_x4`

for the largest number of rounded operations one product passes through, and let **(R)** be the hypothesis that on
AVX-512 `_mm512_reduce_add_ps` adds its 16 lanes as a tree of depth at most 4. The AVX2 kernels write their reductions
out and need no assumption.

**The full-vector bound.** For `dot_f16` on AVX2, [proved, refereed]; for `dot_f16_x4` on AVX2, and for both kernels on
AVX-512 under (R), [proved, unrefereed]. Let q be the scaled query (f16 values times a power of two), x a stored row and
h′ the count of the kernel used. Then

    |s − q·x| ≤ ((1 + 2⁻²⁴)^h′ − 1)·Σ_i|q_i x_i| ≤ h′·2⁻²⁴·(1 + 1.01·h′·2⁻²⁴)·‖q‖·‖x‖.

If moreover x₂ ≥ ‖x‖², n ≤ 4096 and ‖q‖·√x₂ ≤ 4,000, then for either kernel s ≥ fl(t + e_v) implies q·x ≥ t, and
s < fl(t − e_v) implies q·x < t, for every f64 t.

*Proof.* A product of `dot_f16` passes through its lane's fused chain, the sum of the accumulators, the reduction (at
most four additions deep, by (R) on AVX-512) and the n mod 16 tail additions: at most h₁ rounded operations. A product
of `dot_f16_x4` passes through a chain of ⌊n/16⌋ operations, then the reduction of 16 lanes (four by (R)) on AVX-512,
or the sum of the two accumulators and a reduction three additions deep on AVX2, then the tail: at most h₄. A tail term
is rounded as a product and passes through fewer additions. The f16-to-f32 conversions are exact, and no product
underflows (f16 magnitudes are at least 2⁻²⁴ and the query's scaling is by a power of two between 2⁻⁴⁰ and 2⁴⁰). So the
computed sum is within ((1 + v)^h − 1)·Σ|a_i b_i| of the exact one, with v = 2⁻²⁴ and h the largest number of rounded
operations any one term passes through. By induction on the summation tree: every node's computed value is
Σ_i a_i b_i·Π_j(1 + ε_ij) over the products below it, with |ε_ij| ≤ v and one factor for each rounded operation on the
path from product i to that node (a rounded product gives one to its own term, a rounded or fused sum one to every term
it adds), because rounding a value multiplies all of it by one 1 + ε. At the root each term has at most h factors, and
|Π_j(1 + ε_ij) − 1| ≤ (1 + v)^h − 1. Cauchy–Schwarz gives the second form. For
the decisions: the computed norm of q is at least ‖q‖(1 − (n/2 + 2)ū), so
e_v ≥ (⌊n/16⌋ + 6 + n mod 16)·1.0099·2⁻²⁴·‖q‖·‖x‖ + 0.99·10⁻¹². The coded count is h₄ + 2, and at least
h₁ + ⌊n/16⌋/2 + ½; and 1.01·h′²·2⁻²⁴ ≤ 2 + 0.0099·h′ for h′ ≤ 275, which n ≤ 4096 secures. So e_v − |s − q·x| ≥ 0.99·10⁻¹²
for either kernel. fl(t ± e_v) is within ū(|t| + e_v) of t ± e_v, which is below 0.99·10⁻¹² when |t| + e_v ≤ 8,900; then
s ≥ fl(t + e_v) gives q·x ≥ s − |s − q·x| ≥ t, and likewise below. When |t| + e_v > 8,900, |s| ≤ 4,001 < |t| − e_v − 1, so
only the branch that agrees with the sign of t can be taken, and it is right because |q·x| ≤ 4,000 < |t|. ∎

The build meets the size conditions under C5, and under C1 for levelled queries: a query that opens a group asserts
n ≤ 2048 (C1), and a scaled query has norm at most 2^½ (§1.1, As built), so ‖q‖·√x₂ ≤ 2^½·41 under C5. The exact scan
(`scan_knn`, which calls `topk_f16` at q.rs line 2869) does not go through `qv_exact`, so on that path n ≤ 4096 is not
asserted.
The coded count is about twice h₁ but only h₄ + 2, so for `dot_f16_x4` it has two units to spare at every n and the bound
is nearly attained (Status and sources); it must not be halved on the strength of `dot_f16`. (R) is load-bearing. For
`dot_f16` it matters only below n = 320, because from there any lowering of the 16-lane reduction, of depth at most 15,
is covered. For `dot_f16_x4` the coded count allows a reduction of depth at most 6, so (R) is needed at every n. It has
not been checked against a binary or the toolchain's source (Editor's query 28).

*Status and sources.*

- *The design and the build.* The design is `research/design-studies/surge/integer-kernel.txt`, which an earlier referee
  checked (`research/design-studies/surge/referee.txt` §6). The build is that of commit 8c0b316f9, as the kernel referee
  read it (`program/kernel/referee-kernel.md` §1). Lemmas 1.6.1 and 1.6.5 are the design's, refereed there, and hold for
  the build with the same proofs. Lemmas 1.6.2 and 1.6.3, Theorem 1.6.4 and Propositions 1.6.7 and 1.6.8 are stated as
  built; their proofs are the kernel referee's, so they are [proved, unrefereed], and their float constants are the
  referee's count by hand, not a machine-checked analysis. The referee records a path it could not break as "no error
  found", not as "correct". Its numerical attacks run float64 and exact-rational transcriptions of the kernel's
  arithmetic on synthetic inputs, not the binary, so their counts are [model].
- *Lemma 1.6.1:* equation (1) of `integer-kernel.txt` §1.2. The design took B_ℓ as a remainder with |B_ℓ| < σ and added
  ⌊B_ℓ/σ⌋ to the accumulators. The kernel referee read the lemma with the built B_ℓ, the whole signed sum, and found the
  proof unchanged, because it never uses |B_ℓ| < σ (`referee-kernel.md` §2). That the code's δ_ℓ is a bound of the kind
  the lemma needs is §3d. In the referee's model (`k4_tables.py`: two seeds of 600 trials over five weight regimes, five
  level schedules up to 64 units and three table shapes, own and combined tables), the worst case of (1) over all codes
  reached 0.976·δ_ℓ and never exceeded it in 3,600 level checks per seed, and no entry was clamped [model]. With own
  tables δ_ℓ came to 0.51–0.63 steps σ per unit, against the design's 0.5.
- *The count and the slack after Lemma 1.6.1:* `program/soundness-det/CLAIMS.md` Lemmas B1 and B2, and Lemma A3 (a)
  for the per-entry count. Until 24 November 2026 the chapter gave the kernel referee's count (`referee-kernel.md` §3d,
  [proved, unrefereed]): on the path with own tables the float part needs 9 units of 2⁻²⁴·Σ|w|·max|E| (the FMA chain 2,
  the offset 3.5, the subtraction 1, the product with 1/σ 2, the offset's cast 0.5) against the 48 allowed, and every
  `as f32` on an error bound, which rounds to nearest and can lose 3·10⁻⁸ relative, is covered because each bound's
  leading term carries 1 + 10⁻⁶, δ_ℓ carries a further 1 + 10⁻⁶, and the float terms have a factor of 2 or more in
  hand. The soundness track counts 11 units (12 with the fused part value, 17 with the additions of the f32 path; its
  referee confirmed these counts) and shows that after the casts the grid term of δ°_ℓ is short of half a step per
  unit, which the float term pays. Its referee (`program/soundness-det/referee/referee-1.md`) found B2 correct as
  written, so the slack, need_ℓ ≤ δ°_ℓ and δ_ℓ − δ°_ℓ ≥ 2.0004ū(|B_ℓ| + δ_ℓ), is [proved, refereed]; it found B1
  correct under the condition on the tables, which it asked to be restated as the straddle condition (R7, with the
  argument for `qsum`), and the track's restatement has no second reader, so the count, and with it the consequence
  that (1) holds with δ°_ℓ, are [proved, unrefereed]. The shipped tables satisfy C9: all six tree moves and every ±δ stage
  have range twice their largest magnitude (`referee/ref_tables_shipped.py`). Checks [model]: `check_tables.py`, 7,500
  (part, codes) a path on four paths, 0 above the proved bounds or the code's `err`, largest error over `err`
  0.908–0.968, and 0 entries clamped with a common step (largest 65,407.3); the referee's end-to-end model gave
  |σΘ + B_ℓ − ŝ_ℓ| ≤ 0.646·δ°_ℓ and no entry at the clamp.
- *Lemma 1.6.2:* `referee-kernel.md` §3b for the statement. The report's proof is first order in ū: c_in's error at
  most ū(3|c_in| + 2·mag), so |y − K/σ| ≤ 8ū·|K/σ| + (4ū·|a| + 2ū·mag)/(ησ) to first order, against a slack of at least
  127ū·(mag + |a|)/(ησ) and a relative term of at least 127ū·|y|, with a factor of about 14 to spare. It was argued in
  no written source before. The proof above keeps every term (`program/soundness-det/CLAIMS.md`, Lemma B4); its referee
  (`program/soundness-det/referee/referee-1.md`) found it correct as written, so the lemma is [proved, refereed] since
  24 November 2026, and the first-order constants stand (the spare is 14.7). Checks [model] (`check_int2.py`): 400,000
  cases against exact rationals, η from 10⁻⁷, |α| to 10³, dials to 10⁶, tol to 10³, K/σ placed on integers and stepped
  an ulp: 0 arguments on the wrong side, least spare 15.4 times the bound. The lemma settles Editor's query 7: the dial
  above 1 is covered for any dial. The referee's attack
  (`k2_thresholds.py`: 1,700,000 cases against exact rationals, with η at its floor, |α| in the hundreds, dials to 10⁶,
  tol to 10³, t placed so that K/σ is an integer to f64 accuracy and stepped by ±3 ulps, and c_in − a at cancellation)
  found 0 violations [model]. The outward rounding cost 0 steps beyond the exact ceiling or floor in the best case, so
  the slack is not wasteful.
- *Lemma 1.6.3:* `referee-kernel.md` §3c, which writes ρ for ρ_e and argues (ii) only for B_ℓ < 0 (Editor's query 16).
  The referee's attack (`k3_margins.py`: 296,012 cases placed at cancellation) found that the computed quotient fell
  below an integer that the exact one exceeded 63 times, all at |R| ≥ 1,859, by at most 1.0·10⁻¹⁰ steps, where `up`
  adds at least 1.9·10⁻⁹ [model]. Near small integers it never did, because integer multiples of σ lie on the f64 grid
  of the summands, σ being an f32. Rout was short of the exact quotient in 0 cases and Rin in 0. The kernel referee's
  proofs of (i) and (ii), which the chapter gave until 24 November 2026, were: (ii) when B_ℓ < 0, the usual case
  because B_ℓ is a sum of minima of tables that straddle 0, the quotient has no cancellation, its f64 error is about
  3·2⁻⁵³ relative and `up` covers it; (i) the quotient can cancel, |B_ℓ|/σ is up to about 2²⁰ steps, so the f64 sum can
  be off by 2⁻⁵³·2²¹ ≈ 2·10⁻¹⁰ steps while `up` adds only 10⁻¹² near 0, and the slack of δ_ℓ, at least 4·10⁻⁶ steps
  beyond half a step per unit on at least 8 units, closes it. Parts (i) and (ii) as stated now, for B_ℓ of either sign,
  are `program/soundness-det/CLAIMS.md` Lemma B3 with Lemma B2, found correct as written by that track's referee, so
  [proved, refereed]. Checks [model] (`check_int2.py`): 200,017 margins against exact rationals, quotients placed next
  to integers up to 3·10⁶, 66,684 of them with B_ℓ ≥ 0; Rin or Rout below the exact bound in 0. Part (iii) is the
  kernel referee's, [proved, unrefereed].
- *Theorem 1.6.4:* Theorem D of `integer-kernel.txt` §1.3 for the design, renamed here to avoid the Theorem D of the
  consolidated proofs, which is Theorem 2.6.1 of chapter 2 (Editor's query 9); statement and proof as built from
  `referee-kernel.md` §2 and §6. The design's theorem scaled both sides by one dial ψ, used |B_ℓ| with B_ℓ a remainder,
  and was found correct (`referee.txt` §6). The kernel referee shows that the built form follows by the same argument:
  the design's proof uses |B_ℓ| only through −|B_ℓ| ≤ B_ℓ ≤ |B_ℓ|, and putting B_ℓ itself in each place makes those two
  steps equalities, while the dial is set to 1 on the IN side. For ψ = 1 the built decisions are the design's with the
  tighter signed margin. The ties: `referee-kernel.md` §4. Until 24 November 2026 the theorem took two of its steps as
  hypotheses, the IN margin for B_ℓ ≥ 0 and δ°_ℓ in (1) (Editor's query 16); both are now proved, and the theorem's
  own proof stays the kernel referee's.
- *Integer decisions against the score:* `program/soundness-det/CLAIMS.md` Corollary B5. The track's referee found it
  correct given Theorem A as repaired, resting on Theorem 1.6.4 and Proposition 1.6.7 and on the straddle condition for
  1.6.7's bound on Θ (R7). As restated it has no second reader: [proved, unrefereed].
- *Lemma 1.6.5:* `integer-kernel.txt` §1.4. *1.6.6:* the range paragraph of `integer-kernel.txt`, refuted in
  `referee.txt` §6.
- *Proposition 1.6.7:* `referee-kernel.md` §3a, from `cmp2w` and the comment in the code. The referee's attack
  (`k1_compare.py`: 4,000,000 random cases per setting, half on the decision boundary, with thresholds and margins at
  their range ends, plus a sweep of every saturation corner) found 0 mismatches at 64 and at 127 units, and the
  sentinel and the clamps never decided [model]. At 128 units the OUT compare fails, because the low word's shift
  turns negative, and at 160 units both sides do; the first counterexample is in §1.9, defect 3 [model].
- *Proposition 1.6.8:* `integer-kernel.txt` §3 for the linearity, `referee-kernel.md` §3d for the construction and its
  bound. The design's statement, an integer combine by `mulhi` with 0.5 + 0.5 + 2 fine steps per unit and so
  δ_ℓ ≤ 3Uσ, describes a construction the build does not use, and that bound is false for the built form. In the
  referee's model (`k4_tables.py`, as above), δ_ℓ per unit with combined tables had a median of 0.6–0.84 fine steps and
  a maximum of 1.8 in the ordinary weight regimes, against the design's 3, but a median of 344–367 and a maximum of
  1,750 when w_q = α·w_m·(1 ± 10⁻³) [model].
- *The randomised levels' integer form* (Lemma R and Theorem R of `integer-kernel.txt` §2), which the referee found
  correct with repairs, was not built: the randomised levels are evaluated in f32. Chapter 3, §3.10 proves the f32
  form (Theorem 3.10.8, and Corollary 3.10.10, which is Theorem R as built); Lemma R, which bounds a fixed-point
  multiplier the build does not have, is not transcribed (`program/soundness-rand/CLAIMS.md` C0).
- *Checked, no error found* (`referee-kernel.md` §§2–6). The referee found no input on which an integer decision
  contradicts the real certificate (A0) of 1.2.3. In its model of the tables, own and combined, (1) was never exceeded,
  no entry was clamped, the sum of the largest entries never exceeded `qsum` or 256·IHMAX, and of 72,711 decisions
  placed near the boundary, 11,567 of them within a few steps of it, none was not implied by the real certificate
  [model]. Three edge cases bear on soundness:
  - a zero residual: η is floored, so K/σ is huge and both thresholds clamp to values that only withhold (although the
    rows nearest their centre are those whose key is clamped, §1.9, defect 1);
  - norm code 15, and a NaN or out-of-range margin: these become RSENT on both sides and never decide at that level;
  - a single-row cluster: the block's other 31 lanes are computed and masked out by `inm & act` and `outm & act`, and
    lanes past the candidate count rounded up to 8 keep stale thresholds and are masked the same way. An empty cluster
    must not be passed to `run_cluster`, which indexes `cands[0]` (a panic, not a wrong answer).

  The checks on widths that are not a multiple of the SIMD width are in `referee-kernel.md` §§2–6.
- *Not settled without the binary* (`referee-kernel.md` §7 item 1): whether the transcriptions match the compiled
  kernels (the lane orders of `order32`, `order16` and `look16`, and the AVX2 and AVX-512 `cmp2w`). The referee traced
  them by hand and found no error. The crate's tests `two_word_compare_matches_i64`, `int_level_matches_scalar`,
  `int_thresholds_match_scalar`, `combine_lut_within_bound` and `part_sums2_at_the_largest_part` in
  `crates/liminal/src/v2/kern.rs` settle it, once built for AVX-512 and once for AVX2 without AVX-512. Both builds
  passed at 041729cf3 (Measured).
- *Full vectors:* `design/system.md` §§1, 2.2. Until 24 November 2026 the step was [sketch: gap named]: the float32
  rounding bound was stated in code, and no written source proved it. The bound is `program/soundness-det/CLAIMS.md`
  Lemma C1 and `PROPOSED-TEXT.md` P6. The track's referee found it correct for `dot_f16` as written (on AVX2 it needs
  no assumption) and incomplete as a claim about the step, because the bulk decisions use `dot_f16_x4`, for which the
  coded count has two units of room and not half (R8); the track extended the lemma to that kernel after the report,
  and the extension has no second reader. Whether the AVX-512 reduction has depth 4 was read by neither the track nor
  its referee (the referee recalls, unchecked, that `stdarch` reduces by halves). Checks [model] (`check_full.py`,
  `out_full.txt`: both builds of both kernels, n from 16 to 4096, unit rows and queries, a query next to the row, a tie
  pattern in which every addition rounds down, a few large coordinates, row norms to 1.0003; exact products in
  integers): 19,280 cases, 0 above the proved or the coded bound; `dot_f16_x4` reached 0.9636 of the coded bound at
  n = 4096, 0.9384 at 2048 and 0.8618 at 768, and 0.9807 of its proved bound; `dot_f16` reached 0.4799 of the coded
  bound and 0.9549 of its proved one. The referee's own transcription (`referee/ref_full.py`) gave the same figures and
  0 wrong decisions at thresholds on the exact score and next to s ∓ e_v, in 6,204 cases and 1,551 more with a sequential
  reduction. The prior attempt's run of the compiled `dot_f16` (`out_dotf16.txt`, not re-run) reached 0.36 of the coded
  bound; it says nothing about `dot_f16_x4` or (R).

*As built* (at 041729cf3).

- *Where the kernel is* (`referee-kernel.md` §1, with today's lines): `crates/liminal/src/v2/kern.rs` lines 386–415
  (the comment on the ranges, then the constants), `rtab` (line 470, the margins), `int_thresholds` at lines 526 (AVX2)
  and 557 (AVX-512), `cmp2w` at lines 602 and 662, `int_level` at lines 624 and 676; `crates/liminal/src/v2/q.rs` lines
  1616–1625 for the thresholds, 1705–1724 for the margins, 1890–1912 for the masks, and `check_det` (line 1502), which
  tests the real statements in verify mode. q·m, α, h_fix and m·r are `qm`, `alr`, `fixed` and `mr`. The tables are
  `build_lut` (kern.rs line 33, own) and `combine_lut` (line 952, combined, the default `gtab` path); the step is
  `int_sigma` (line 427) on the own path and `det_spans` (line 916, called from `CQ2::enable_int`, q.rs lines 711–725)
  on the combined one; w_m is `Cl2::wm` = fl32(mv32·sig) (`crates/liminal/src/v2/mod.rs` line 1287). The encoder's
  guarantee in Lemma 1.6.3 (iii) is mod.rs lines 1724–1737. The full-vector rounding bound is `full_err_qn` (q.rs line
  1057).
- *The full-vector kernels.* `dot_f16` is `crates/liminal/src/kernel.rs` lines 80–103 (AVX-512) and 143–166 (AVX2),
  used one row at a time by `exact_ge2` (q.rs lines 1067–1081). `dot_f16_x4` is kernel.rs lines 108–128 and 172–193,
  used by the bulk decisions `decide_full_from` (q.rs lines 2893–2898) and `decide_full_packed` (q.rs lines 2927–2952),
  and by `topk_f16` (`crates/liminal/src/query.rs` lines 134–165, called with `full_err_qn` at q.rs line 2869; its use
  of the bound was read at the call only). The kernels' own doc comment (kernel.rs lines 77 and 141,
  "(n/16 + 4)·2⁻²⁴·Σ|q_i x_i|") has no term for the tail and is short for n not a multiple of 16; `full_err_qn` does not
  use it. How `_mm512_reduce_add_ps` is lowered in the AVX-512 build, hypothesis (R), is a to-do in `design/roadmap.md`,
  "Soundness: code changes the proofs point to".
- *The straddle condition C9* is not asserted. `DetTab::new` asserts only the decoded maximum (§1.2, As built); a fit
  carrying tables other than the shipped `crates/liminal/src/tree_tables.json` is constrained only by it. Without C9
  an entry with own tables and a common step can reach the clamp with an unbounded error, and `qsum` (kern.rs line 70,
  asserted at most 256·IHMAX at q.rs line 1709) stops being a bound. One assertion in `DetTab::new` would secure it
  (`design/roadmap.md`, as above). It is not needed on the f32 path, which has a step per part, where a clamped entry
  stays within its bound.
- *Unchanged since 8c0b316f9; checked.* Between 8c0b316f9 and 041729cf3, `kern.rs` changed only in the unit-count guard
  below and its test's range. `build_lut`, `combine_lut`, `group_tab`, `det_spans`, `rtab`, `int_thresholds`, `cmp2w`
  and `int_level` are unchanged, as are the step and budget of `int_sigma` and `enable_int`, the margins' formula,
  `up`, the thresholds' call with its slack, `ewdet`, the encoder's guarantee, `full_err_qn` and the constants
  IHMAX = 8,128, THETA_MAX, TMIN, TMAX, RSENT, RIN_MIN and ROUT_MIN. So the arithmetic that Lemmas 1.6.1–1.6.3, Theorem
  1.6.4 and Propositions 1.6.7 and 1.6.8 analyse is the same at both commits. Two inputs changed: the fixed term h_fix
  now carries the cluster's key-clamp excess and the wider DA (§1.2, As built), which the theorem takes as given; and
  the dial, below.
- *The dial per cluster.* At 041729cf3 the dial ψ_ℓ is held per (query, cluster) (`CQ2::ddial`, q.rs line 660): the
  query's dial by default, or, in approximate k-NN, the factor of its level-width rule (`CQ2::set_width`, q.rs lines
  677–683; `wrule::factor`, `crates/liminal/src/v2/wrule.rs` lines 118–126, a value in [0, 1]). The thresholds take
  ψ_max over that cluster's deterministic levels (q.rs line 1620) and the margins its ψ_ℓ (line 1713). Theorem 1.6.4
  holds for any dial with ψ_ℓ ≤ ψ_max; with ψ_ℓ < 1 an OUT is a statistical exclusion (Editor's query 27).
- *Differences between the code and the design* (`referee-kernel.md` §§1–3, 6):
  - *Signed B_ℓ.* The design's margin is ⌈(ψ·X + δ_ℓ + |B_ℓ|)/σ⌉ on both sides, with B_ℓ a remainder. The built margins
    carry −B_ℓ on the IN side and +B_ℓ on the OUT side, with B_ℓ the whole sum. Theorem 1.6.4's argument covers it.
    The margins can then be negative, down to RIN_MIN and ROUT_MIN, which changes the saturation argument
    (Proposition 1.6.7) but not the implication.
  - *No centring constant.* The design adds ⌊B_ℓ/σ⌋ to the accumulators per level; the code adds nothing, and the
    accumulators are unsigned sums. This removes the design referee's third gap.
  - *The dial on the OUT side only*, as in the f32 path (`lb = est − hh`, `ub = est + hh·dial`) and `check_det`. The
    design scaled both sides by ψ, so its IN at ψ < 1 was not a certificate.
  - *ψ_max on the fixed term.* One T_out serves every deterministic level, so the fixed term takes the largest dial.
    This only lowers T_out, so the integer OUT asks for slightly more than the f32 path's `ub < t` at a level whose dial
    is below the largest. It is conservative.
  - *tol* and *`out.iv`*, which the design does not have. With tol, IN certifies score ≥ t − tol, the left inclusion
    of the guarantee with d = tol.
  - *Thresholds* are computed in f64 with an absolute and a relative slack of 2⁻⁴⁶ (Lemma 1.6.2), not in f32 with a
    relative 2⁻²⁰, and are clamped to [TMIN, TMAX].
  - *Margins* are computed in f64, rounded by `up`, and replaced by the sentinel RSENT outside their ranges and for code
    15, in place of the design's R_ℓ ∈ [0, R_cap] with R_cap = 16,000.
  - *Entries* are 16-bit integers in [0, 65,535], where the design had [0, 2^(h+8) − 1] with h = 7.
  - *The compare* saturates in the design referee's order (Proposition 1.6.7).
  - *Centre tables* are combined in f32 by one fused operation, not in integers by `mulhi` (Proposition 1.6.8).
  - *The unit count.* `det_units` (kern.rs lines 418–422) asserts at most DET_UNITS_MAX = 64 units (line 409) on both
    integer paths, from `int_sigma` (line 428) and from `CQ2::enable_int` (q.rs line 717), and the build refuses
    deterministic levels that end past 32 bytes (mod.rs lines 2420–2423). At 8c0b316f9, which the referee read, it
    was asserted only in `int_sigma`, on the path with own tables, and not on the default path (§1.9, defect 3,
    repaired).
- *The design referee's other two gaps* are closed: the design's f32 thresholds, whose error is absolute,
  (|t| + |ψ·h_fix| + |q·m| + |α·m·r|)·2⁻²²/(ησ) steps, are now f64 (Lemma 1.6.2); and the f32 rounding of
  (L_u(v) − b_u)/σ, up to 2⁻⁸ of a step per unit, is in the tables' float term.
- *A comment* in the code writes "Θ + Rout ≥ ROUT_MIN > TMIN"; it is "≥", which is enough because OUT is strict.

*Measured* [measured]. End to end, every check found no wrong answer.

- On a 50k index (200 item queries and 200 OOD queries (text prompts), seven answer sizes,
  filtered visible sets, k-NN, float64 oracle, `check.sh`), every step of `research/native-prototype/REPORT_BOUNDS.md`
  gave 0 wrong answers, 0 deterministic and 0 randomised violations in about 44M interval checks, 0 of 10.6M integer
  decisions not implied, and exact k-NN on 400 of 400 queries.
- At 1M the index's answers were byte-identical to the plain f16 scan at every visible set (`design/system.md` §3).
- The five crate tests named in Status and sources as settling the transcriptions passed at 041729cf3, built once for
  AVX-512 (`target-cpu=native` on an AVX-512 machine) and once for AVX2 without AVX-512 (`target-cpu=x86-64-v3`), with
  `cargo test --release` (run by the editor, 24 November 2026). The end-to-end tests of §1.9's repairs need the
  `testdata/synth4k` arrays, which are not committed, and were not run.

## Part II: deciding rows without reading their codes

### 1.7 The cluster cut and the sorted range

Before reading any code, the query tries to decide rows from two cheap kinds of data: per-cluster extremes of an
anchor's dot product with the rows, and each row's 16-bit key. The **cluster cut** (Proposition 1.7.1) uses the
extremes to take in or skip whole clusters. In a cluster that survives, two bounds on q·x that depend only on the key
(Lemma 1.7.2) are concave above and convex below (Lemma 1.7.3). So, with the rows sorted by key, the undecided rows form
one contiguous range (Lemma 1.7.4), which the index finds by binary search without evaluating a bound per row.
Proposition 1.7.5 gives a variant that sorts by a stored norm in place of the key.

**Setting.** A cluster has a stored centre m and its direction m̂ = m/‖m‖.

- **Row norms.** x₂ is a number with ‖x‖² ≤ x₂ for every stored row. Rows are unit vectors stored in f16, so x₂ is 1
  plus a small allowance for rounding (As built). Write R = √x₂.
- **The key.** â = x·m̂, so |â| ≤ R. The stored key ã satisfies |ã − â| ≤ δ_â, where δ_â is a widening the index
  allows for the key's rounding, and the rows of a cluster are sorted by ã.
- **Anchors and the support table.** An anchor is a vector p̂, meant to be of unit length. In the index as built the
  anchors are the centre directions when there are at most 1,024 clusters, and otherwise about 1,024 of them, chosen by k-means of
  the directions and snapped to the nearest centre (As built). For each anchor and cluster c the build stores lo_c ≤ p̂·x ≤ hi_c over the cluster's
  rows, rounded outward. A query uses one anchor for every cluster, the one nearest to it, chosen once per query.
- **The query's split.** β is a number, meant to be q·p̂, and q_⊥ = q − βp̂ is the rest of the query; ρ_⊥ is a computed
  number with ρ_⊥ ≥ ‖q_⊥‖. Write β̄_c = max(β·lo_c, β·hi_c) and β̲_c = min(β·lo_c, β·hi_c).
- **Parts orthogonal to m̂.** For any vector v, v_m = v − (v·m̂)m̂, so ‖v_m‖² = ‖v‖² − (v·m̂)².

**Proposition 1.7.1** (the cluster cut). [proved, unrefereed] Let q and p̂ be any vectors and β any number, with q_⊥,
ρ_⊥, β̄_c and β̲_c as above. Then every row x of cluster c satisfies

    β̲_c − ρ_⊥R ≤ q·x ≤ β̄_c + ρ_⊥R.

If ‖p̂‖ = 1 and β = q·p̂, then ‖q_⊥‖² = ‖q‖² − β².

*Proof.* q·x = β(p̂·x) + q_⊥·x. Since lo_c ≤ p̂·x ≤ hi_c, the number β(p̂·x) lies between β·lo_c and β·hi_c, in either
order according to the sign of β, and hence in [β̲_c, β̄_c]. By Cauchy–Schwarz, |q_⊥·x| ≤ ‖q_⊥‖‖x‖ ≤ ρ_⊥R. For the
last claim, ‖q − βp̂‖² = ‖q‖² − 2β(q·p̂) + β²‖p̂‖² = ‖q‖² − β². ∎

A cluster whose lower bound reaches t is taken in unread, and one whose upper bound is below t is skipped unread. For a
unit query and a unit anchor, with β = q·p̂ exact, ρ_⊥ = √(1 − β²) suffices. The statement allows any p̂ and β because
in floating point neither ‖p̂‖ = 1 nor β = q·p̂ holds exactly; what soundness needs is only ρ_⊥ ≥ ‖q − βp̂‖ (§1.9,
defect 2). The extremes stay valid when rows are deleted and need only widen when rows are inserted, which is why the
design keeps them for the write path (not built).

In each cluster that survives the cut, the query bounds each row from its key alone, in two ways. The idea is
geometric (figure 1.4): the key fixes the row's component along m̂, and the rest of the row is short.

![Figure 1.4: what the key says about a row, with x drawn in the plane of m̂ and q](fig/1-key-bound.svg)

**Lemma 1.7.2** (two bounds from the key). [proved, unrefereed] For every row x of the cluster,

(i) (annulus) |q·x − (q·m̂)â| ≤ ‖q_m‖·√(R² − â²);

(ii) (table plus remainder) β̲_c + (q_⊥·m̂)â − ‖(q_⊥)_m‖·√(R² − â²) ≤ q·x ≤ β̄_c + (q_⊥·m̂)â + ‖(q_⊥)_m‖·√(R² − â²).

Here q_⊥·m̂ = q·m̂ − β·p̂·m̂ is one number per (query, cluster).

*Proof.* Write x = âm̂ + x_m with x_m ⟂ m̂, so ‖x_m‖² = ‖x‖² − â² ≤ R² − â². For any vector v,
v·x = (v·m̂)â + v·x_m = (v·m̂)â + v_m·x_m, because x_m ⟂ m̂, and |v_m·x_m| ≤ ‖v_m‖·√(R² − â²). Taking v = q gives (i).
For (ii), q·x = β(p̂·x) + q_⊥·x. The first term lies in [β̲_c, β̄_c] as in Proposition 1.7.1, and v = q_⊥ bounds the
second. ∎

Bound (i) is narrow when the query is close to m̂; bound (ii) lets the support table absorb the query's component along
the anchor and applies the same geometry to the rest. Each bound has the form

    U(a) = a₀ + a₁a + a₂√(R² − a²)    or    L(a) = b₀ + a₁a − a₂√(R² − a²),    a ∈ [−R, R], a₂ ≥ 0,

an upper bound U and a lower bound L on q·x for a row with key a. In (i), a₀ = b₀ = 0, a₁ = q·m̂ and a₂ = ‖q_m‖; in
(ii), a₀ = β̄_c, b₀ = β̲_c, a₁ = q_⊥·m̂ and a₂ = ‖(q_⊥)_m‖. Write U₁, L₁ for the pair from (i) and U₂, L₂ for the pair
from (ii). A bound stays valid when a₂ and a₀ are replaced by larger numbers and b₀ by a smaller one, which is what lets
the index round these constants outward.

**Lemma 1.7.3** (the shape of the bounds). [proved, unrefereed] U is concave and L convex on [−R, R], and both are
continuous. For every t, {a : U(a) ≥ t} is a closed interval and {a : L(a) < t} an interval open in [−R, R]; either may
be empty. With a = R cos θ, θ ∈ [0, π], ϱ = √(a₁² + a₂²) and φ = atan2(a₂, a₁) ∈ [0, π],

    U = a₀ + ϱR cos(θ − φ),    L = b₀ + ϱR cos(θ + φ).

*Proof.* The map a ↦ √(R² − a²) is continuous on [−R, R], with second derivative −R²(R² − a²)^(−3/2) < 0 inside, so
it is concave. Since a₂ ≥ 0 and a₁a is linear, U is concave and L convex. If U(a′) ≥ t and U(a″) ≥ t, then for
λ ∈ [0, 1], U(λa′ + (1 − λ)a″) ≥ λU(a′) + (1 − λ)U(a″) ≥ t, so the set is convex, hence an interval, and it is
closed by continuity. The same argument with L(λa′ + (1 − λ)a″) ≤ λL(a′) + (1 − λ)L(a″) < t gives the second
claim. The trigonometric forms follow from a₁ = ϱ cos φ, a₂ = ϱ sin φ and √(R² − a²) = R sin θ. ∎

Nothing here depends on the sign of a₁ (that is, of q·m̂ or q_⊥·m̂), on the sign or size of t, or on α, which does not
occur. At a = ±R the square root is 0, and both bounds equal their constant plus or minus a₁R. The trigonometric form
is what the index solves in closed form.

So the keys where the upper bound reaches t form one interval, and so do the keys where the lower bound stays below t
(figure 1.5).

![Figure 1.5: the bounds of Lemma 1.7.2 (i) against the key, for q·m̂ = 0.9, ‖q_m‖ = √0.19, R = 1 and t = 0.55; in this example the out rows lie at low keys and the in rows at high keys, but either can lie at either end](fig/1-key-range.svg)

**Lemma 1.7.4** (one contiguous undecided range, for the stored key). [proved, unrefereed] Let U₁, U₂ and L₁, L₂ be the
bounds of Lemma 1.7.2, t a threshold, I_U = {U₁ ≥ t} ∩ {U₂ ≥ t} and I_L = {L₁ < t} ∩ {L₂ < t}. Let J_U ⊇ I_U and
J_L ⊇ I_L be intervals, and J⁺ the set of points within δ_â of an interval J. Call a row *out* if ã ∉ J_U⁺, *in* if
ã ∈ J_U⁺ and ã ∉ J_L⁺, and *undecided* if ã ∈ J_U⁺ ∩ J_L⁺. Then

(a) every out row has q·x < t;

(b) every in row has q·x ≥ t;

(c) in the order of ã, the rows that are not out form one contiguous range, the undecided rows form one contiguous
range inside it, and the in rows are the at most two ranges between them;

(d) with exact keys (δ_â = 0, ã = â, J_U = I_U, J_L = I_L), the undecided rows are exactly those with
min(U₁, U₂)(â) ≥ t and max(L₁, L₂)(â) < t.

The lemma does not say at which end the out rows or the in rows lie; each kind can lie at either end, or at both.

*Proof.* I_U and I_L are intervals by Lemma 1.7.3, as intersections of two intervals. (a) If ã ∉ J_U⁺ then, as
|ã − â| ≤ δ_â, â ∉ J_U ⊇ I_U, so U_i(â) < t for some i, and q·x ≤ U_i(â) < t by Lemma 1.7.2. (b) If ã ∉ J_L⁺ then
â ∉ I_L; since â ∈ [−R, R], L_i(â) ≥ t for some i, and q·x ≥ L_i(â) ≥ t. (c) J_U⁺ and J_L⁺ are intervals, and so is
their intersection. Membership of a row in each depends on ã alone, so rows with equal keys fall together, and the rows
whose sort key lies in an interval are contiguous in the sort order. The in rows are those of the first range outside
the second, which is nested in it. (d) is the definition. ∎

J_U, J_L and δ_â are there for the index, which solves U ≥ t and L < t in closed form (Lemma 1.7.3), widens the
solutions slightly and finds the range by binary search on the stored keys (As built). The visible rows in the
undecided range are the cluster's **candidates**, which go on to the levels of Part I.

*Which end.* [sketch: gap named] For the annulus bound alone, with ϑ the angle of q to m̂ and
ϑ_t = arccos(t/(‖q‖√x₂)), the referee states that the high-key end is out when ϑ > ϑ_t and in when ϑ < ϑ_t, and that
the low-key end is out when ϑ + ϑ_t < π and in when ϑ + ϑ_t > π. The gap is that the report gives the rule without a
proof. The description in `design/system.md` §2.2 ("certain matches above it and certain non-matches below") is
therefore wrong in general (Editor's query 6).

Lemma 4.4.1 of chapter 4 states the annulus case of the exact-key lemma and uses it for the "range" cut of its scaling
measurements.

**Sorting by a norm.** The sorted range needs the key and, for bound (ii), the support table. A row's coded residual
gives another one-number summary: its length. Here V is the group's stored basis, z̃_x the stored coordinates of
r = x − m, and ε = r − Vz̃_x the basis error of Lemma 1.2.2.

**Proposition 1.7.5** (sorting by the residual's norm). [proved, unrefereed] Suppose ‖ε‖ ≤ e_inv‖r‖ for every row. Let
ν_x ≥ ‖z̃_x‖, and let b_min ≤ m·r ≤ b_max and r_max ≥ ‖r‖ over the cluster. For any α chosen from q and the cluster
alone, with Δ = q − αm, D_α ≥ ‖VᵀΔ‖ and E_α ≥ e_inv(‖q‖ + |α|‖m‖)r_max,

    q·m + min(αb_min, αb_max) − D_α·ν_x − E_α ≤ q·x ≤ q·m + max(αb_min, αb_max) + D_α·ν_x + E_α.

The upper end is non-decreasing and the lower end non-increasing in ν_x, and so are the least upper end and the
greatest lower end over any finite set of values of α. Hence, in a cluster sorted by ν_x, the rows whose upper end is
below t form a prefix, the rows whose lower end is at least t form a prefix, and at most one of the two prefixes is
non-empty.

*Proof.* q·x = q·m + q·r = q·m + α(m·r) + Δ·r (Lemma 1.1.1). The term α(m·r) lies between αb_min and αb_max. Next,
Δ·r = Δ·Vz̃_x + Δ·ε = (VᵀΔ)·z̃_x + Δ·ε. By Cauchy–Schwarz, |(VᵀΔ)·z̃_x| ≤ ‖VᵀΔ‖‖z̃_x‖ ≤ D_αν_x, and
|Δ·ε| ≤ ‖Δ‖e_inv‖r‖ ≤ (‖q‖ + |α|‖m‖)e_inv r_max ≤ E_α. This gives the two inequalities. Since D_α ≥ 0, the ends are
monotone in ν_x; a minimum of non-decreasing functions is non-decreasing, and a maximum of non-increasing functions is
non-increasing. A monotone condition on the sort key holds on a prefix. If both prefixes were non-empty, the first row
would have its upper end below t and its lower end at least t, which contradicts lower end ≤ q·x ≤ upper end. ∎

With V° in place of V (so z̃_x = r″), ‖r″‖ = ‖r‖_{M⁻¹} and ‖V°ᵀΔ‖ = ‖Δ‖_M by §1.3. Sorting by ν_x decides a prefix of
each cluster with one stored number per row and no support table or anchors. The index implements it but has not run it
(As built).

**What the table adds.** Bound (ii) only helps where it is tighter than bound (i). The next remark says exactly how
much tighter, at the level of the cluster's largest score, in terms of two support functions:

- h_c(u) = max over the rows x of c of u·x, the support function of the cluster's rows;
- cap_c(u) = max over a ∈ [a_lo, a_hi] of (u·m̂)a + ‖u_m‖√(R² − a²). This is the support function of
  Ω_c = {x : ‖x‖ ≤ R, a_lo ≤ x·m̂ ≤ a_hi}, the ball cut to the cluster's key range [a_lo, a_hi], which holds every row
  of c.

Both are support functions of sets, so both are sublinear: h(u + v) ≤ h(u) + h(v), and h(λu) = λh(u) for λ ≥ 0.

**Remark 1.7.6** (the table's gain over the annulus). [proved, unrefereed] Let ‖q‖ = ‖p̂‖ = 1, β = q·p̂ ≥ 0,
q_⊥ = q − βp̂ and hi_c = h_c(p̂). Ignore rounding and the widening δ_â. Over the cluster's key range, the largest value
of U₁ is cap_c(q), and the largest value of U₂ is β·h_c(p̂) + cap_c(q_⊥). The difference is

    Δ_c = cap_c(q) − β·h_c(p̂) − cap_c(q_⊥) = β·D_c − L_c,

where:

- D_c = cap_c(p̂) − h_c(p̂) ≥ 0 is the cluster's **deficit** along p̂: how far its rows fall short of filling the band
  in that direction;
- L_c = cap_c(βp̂) + cap_c(q_⊥) − cap_c(q) ≥ 0 is the **splitting loss**.

Moreover L_c ≤ ‖q_⊥‖·w_c(q̂_⊥), with w_c(u) = cap_c(u) + cap_c(−u) the band's width in direction u. So Δ_c > 0, and
the table lowers the cluster's bound, whenever tan θ < D_c/w_c(q̂_⊥), where θ is the angle between q and p̂. β < 0 is
the same with −p̂ and lo_c.

*Proof.* The first two claims hold because, on the key range, U₁ and U₂ are the maxima over the disc of radius
√(R² − a²) at each key a. Then cap_c(βp̂) = β·cap_c(p̂), so Δ_c = β(cap_c(p̂) − h_c(p̂)) − L_c. D_c ≥ 0 because the
rows lie in Ω_c, and L_c ≥ 0 by sublinearity of cap_c. Sublinearity also gives
cap_c(βp̂) = cap_c(q − q_⊥) ≤ cap_c(q) + cap_c(−q_⊥), so L_c ≤ cap_c(q_⊥) + cap_c(−q_⊥) = ‖q_⊥‖·w_c(q̂_⊥). For a unit
query ‖q_⊥‖ = sin θ and β = cos θ. ∎

The remark splits the table's value into a covering term (θ, set by the anchors and the query distribution) and a
shape term (D_c/w_c, set by the clusters). The sufficient condition is very conservative (Measured):

- the median D/w of 0.17 to 0.20 would need θ under about 11°;
- yet the table already decides rows for queries 30 to 40° from their anchor.

So the remark predicts the direction of the table's value, not its size.

*Status and sources.*

- The statements are those of the referee of the cluster cut and the sorted range (`program/kernel/referee-range.md`,
  "The statements and proofs as they should stand"), who read the code at commit 8c0b316f9 and restated the chapter's
  earlier statements so that they cover the index as built. Each restatement is the referee's own and so is
  [proved, unrefereed]. Its verdicts on the earlier statements are in "Verdicts".
- Proposition 1.7.1: `design/system.md` §2.2, `research/origins/DESIGN.md` §3 steps 1–2,
  `research/reading-less/REPORT.md` §2 C2. The referee found no error in the earlier statement, which took ρ_⊥ = ‖q_⊥‖, and restated it for any p̂ and any
  β once ρ_⊥ ≥ ‖q − βp̂‖. The write path: `research/reading-less/REPORT.md` §2.
- Lemma 1.7.2: `research/reading-less/REPORT.md` §2 C1 for the annulus, the chapter's earlier text for the table plus
  remainder. The referee writes c, p, r and c′ for a₀, a₁, a₂ and b₀; this chapter keeps c for a cluster and r for a
  residual.
- Lemma 1.7.3: as written in `referee-range.md`.
- Lemma 1.7.4: `research/reading-less/REPORT.md` §2 C1, `research/combined-design/REPORT.md` item 2,
  `research/origins/DESIGN.md` §3 step 3. The referee's verdict on the earlier statement, which was about rows sorted by
  the true key â, is that it and its proof are correct for exact keys; that statement is part (d). For the index the
  lemma had to be restated for the stored key with a widening, and it must not say at which end the decided rows lie.
  Lemma 4.4.1 of chapter 4 comes from the same source.
- *Numerical checks* [model] (`referee-range.md` F2, F7; float64 transcriptions of `anc_of`, `cut_params2`, `sup_set`,
  `inf_set`, `isect`, `sorted_range2`, `support_pre`, `bound_up` and `bound_down`, the key and x₂ of the build, on small
  synthetic indexes with n = 3 to 32, f16 rows, 8-bit centres and adversarial queries and thresholds, with exact
  rational comparisons near t):
  - `closed_form_check.py` compared `sup_set` and `inf_set` with the bound on a grid of 4,003 keys for 20,000 random
    coefficient sets, including a₂ down to 10⁻⁹ and a₁ = 0. No grid point satisfying the inequality fell outside the
    returned interval, and none failed it by more than 10⁻⁹ inside, so the code's interval is the lemma's.
  - Over the checks of seeds 2, 3 and 5 (counted in §1.9, defect 1), the real-valued undecided set at the true keys
    was never non-contiguous in true-key order. Read in the stored order it was non-contiguous in 3,887 checks, through
    rows at equal stored keys with different true keys; this is why the lemma is stated for ã. Every wrong decision
    came from the key clamp (defect 1), and none occurred with the key in range.
  - Along increasing key, with O for out, I for in and u for undecided, seed 2 gave the arrangements u 107,135;
    uO 36,872; uI 36,267; Ou 25,858; OuI 25,332; Iu 24,459; OuO 24,056; IuI 20,695; O 20,476; IuO 18,683; I 12,798;
    OI 2,215; IO 1,438. So out rows and in rows each occur at either end, and no arrangement had an out run and an in
    run at the same end.
- *Which end:* `referee-range.md`, "Verdicts", which writes φ and ψ for ϑ and ϑ_t.
- Proposition 1.7.5: `research/groupings/REPORT.md` §3.3, `research/origins/DESIGN.md` §9 item 2, the comment on `NuCut`
  in `crates/liminal/src/v2/q.rs` (lines 855–858 at 041729cf3, 634–635 at 8c0b316f9). `research/groupings/REPORT.md` §3.3 states the bound in one sentence,
  in exact coordinates and without E_α. The referee found no error in the chapter's earlier statement or its proof,
  basis term included (Editor's query 13), and its restatement adds the claim that at most one prefix is non-empty and
  the extension to the best of several values of α. It notes that it did not referee §1.3, on which the remark on the
  exact dual basis rests. The report writes V_q for V. The referee's model of `NuCut` (`nucut_attack.py`: int8 basis
  with one scale per vector, Newton-polished inverse, e_inv, ν rounded up to 16 bits on the cluster's grid, b_min,
  b_max and r_max from the stored keys, three values of α, the cut-offs and their margins; n = 4 to 32; seeds 1 to 3)
  offered 15.0M row decisions and took 1.87M [model]. Every wrong decision it found came from the key clamp, whose
  rows have m·r outside [b_min, b_max] because b_min and b_max come from the clamped key (counts in §1.9, defect 1).
- Remark 1.7.6: `research/anchors-from-centres/PLAN.md`, "The bound as built, as a support function". It is elementary
  and has not been refereed. The measurements of its terms (D/w, the share of pairs with Δ_c > 0) are in
  `research/anchors-from-centres/REPORT.md`, "The frame".

*As built* (at 041729cf3; the referee's reading of 8c0b316f9 is `referee-range.md` F0 and F8).

- *Anchors.* The fit writes the anchors (`anchors_of`, `crates/liminal/src/fit.rs` line 888, with
  `FitOptions::image` = 1,024 by default):
  - the centre directions themselves when K ≤ 1,024;
  - otherwise a subset of about 1,024 centre directions: k-means of the directions, each mean snapped to its nearest
    centre, duplicates dropped (until the anchors study, the k-means means themselves, which are not centres);
  - plus, optionally, k-means anchors of text prompts.

  `design/system.md` §2.1 has every centre direction as an anchor, and the design of `research/origins/DESIGN.md` §2
  also had 256 text-prompt anchors. The query picks its nearest anchor once (`anc_among`,
  `crates/liminal/src/v2/q.rs`). When the anchors are centres it ranks only the anchors of the clusters the query
  visits (`Index2::cl_anc`, recomputed on open), by an f32 dot product with the query, and all anchors only when none
  of those clusters has one or the anchors are not centres. A loaded anchor is admitted at norm 1 ± 10⁻¹² (`check_anchors`,
  `crates/liminal/src/index.rs` line 188), and β is a computed dot product.
- *ρ_⊥.* The index computes ρ_⊥ = √(max(‖q‖² − β², 0) + (4n + 16)·2⁻⁵³·‖q‖² + 2·10⁻¹²·β²)·(1 + 10⁻¹²), putting a
  bound on the rounding of the difference under the root (`root_up` and `anc_of`, q.rs lines 275–284). The norms of
  q_m and (q_⊥)_m in Lemma 1.7.2 are computed the same way, with their own rounding bounds (s1 and rp, q.rs lines 930
  and 938). The bounds are counted in code comments (q.rs lines 279–281, 928–929 and 936–937) and are now proved (§1.9,
  defect 2); the third comment is one rounding short, and the coded slack covers it. At 8c0b316f9, which the referee read, ρ_⊥ = √max(‖q‖² − β², 0)·(1 + 10⁻¹²) + 10⁻¹², and likewise s1 and
  rp, and that number was not always at least ‖q_⊥‖ (§1.9, defect 2, repaired).
- *The support table.* lo_c and hi_c are stored as f32 on a grid of 2⁻¹⁵, 4 bytes a value in memory (`Index2::hi`,
  `Index2::lo`, `crates/liminal/src/v2/mod.rs` lines 1236–1237), not 2 bytes each (Editor's query 15). Each is the
  exact f64 extreme moved outward by 10⁻⁹ and then rounded outward to the grid (`bound_up`, `bound_down`, mod.rs lines
  2028 and 2035). The f32 screen in `support_bounds` (mod.rs line 1993), which recomputes in f64 every row within twice
  the f32 error of the f32 extreme, is argued correctly for unit anchors and any summation order; the referee found no
  error in it. These functions are unchanged since 8c0b316f9.
- *The table's size.* `Index2::apm` holds p̂·m̂ as f64 for every (anchor, cluster), so with lo_c and hi_c the table is
  16 bytes per (anchor, cluster), 16·A·K in all: 52 MB at A = 1,024 and K = √N at 10⁷ rows, and 518 MB at 10⁹.
  Offline (Measured), 8-bit hi and lo kept 95 to 97% of the table's value. With f32 p̂·m̂ that would be 6·A·K bytes.
- *The key and DA.* `rows_of` (mod.rs line 1601) computes â = x·m̂ in f64 from the f16 row and the f64 direction
  m̂ = m/‖m‖ of the stored centre, stores round(clamp(â, −1, 1)·32767) as an i16 and the excess max(0, |â| − 1),
  rounded up (`key_of`, index.rs lines 13–17, called at mod.rs line 1607), and sorts the cluster by (stored key, row).
  The cluster keeps ξ_c, the largest excess, and its key error bound is DA + ξ_c (`Cl2::da`, mod.rs lines 1281–1285),
  with DA = 0.5/32767 + 5·10⁻⁷, half the key's quantum plus 5·10⁻⁷ (index.rs line 6). A cluster with no clamped row
  has ξ_c = 0. At 8c0b316f9, which the referees read, DA = 0.5/32767 + 10⁻⁷ and the clamp was not allowed for (§1.9,
  defect 1, repaired).
- *x₂* = 1 + max over rows of (‖x‖² − 1)·(1 + 10⁻⁹) + 10⁻¹², and never below 1 + 10⁻¹², from the f16 rows in f64
  (mod.rs line 2293).
- *The sorted range.* `sorted_range2` (q.rs line 942) solves U ≥ t and L < t in the closed forms of Lemma 1.7.3
  (`sup_set`, `inf_set`, `isect`, q.rs lines 803, 824 and 845, unchanged since 8c0b316f9) and takes

      J_U = cl{U₁ ≥ t − 10⁻⁹} ∩ cl{U₂ ≥ t − 10⁻⁹},    J_L = cl{L₁ < t + 10⁻⁹} ∩ cl{L₂ < t + 10⁻⁹},    δ_â = DA + ξ_c + 10⁻⁹,

  so it puts 10⁻⁹ on the threshold as well as widening the key interval. It then finds the rows whose stored key lies
  in J_U⁺ and in J_L⁺ with two `partition_point` calls each. Lemma 1.7.4 applies under two hypotheses: |ã − â| ≤
  DA + ξ_c, which ξ_c secures for clamped keys, and the outward rounding of the bounds' constants, which the rounding
  bounds under the roots secure if their counts hold. At 8c0b316f9, which the referees read, δ_â = DA + 10⁻⁹ and the
  code secured neither in every case (§1.9, defects 1 and 2).
- *The norm sort.* `NuCut` (q.rs line 860) takes the tighter of the bounds for three values of α,
  α ∈ {qv·mv/‖mv‖², q·m/‖m‖², 0} (q.rs line 874, with qv and mv the query and centre in the group's coordinates), with
  b_min and b_max widened by ‖m‖·(DA + ξ_c) (mod.rs lines 2304–2305) and r_max computed from the keys less DA + ξ_c
  (mod.rs lines 1928–1931), which is at least ‖r‖ for row norms up to 41 (§1.2, "r_max bounds the residual"). The index as measured sorts by the stored key ã: `research/dual-basis-prototype/REPORT.md`
  §7 lists the ν-sort as not run natively, and `design/system.md` does not use it. With it, the support table and its
  anchors could be dropped.
- *Intervals returned in f32* with the rows taken in by the key, the norm sort or the support table are rounded outward
  from f64 (`f32_outward`, q.rs line 3258; commit fe17620). At 8c0b316f9 they were rounded to nearest, so a tight upper
  bound could fall below the row's exact score, which exact k-NN's selection relies on.
- *e_inv* does not bound the rounding of z̃, so the hypothesis ‖ε‖ ≤ e_inv‖r‖ of Proposition 1.7.5 is not
  established as a bound (§1.9, defect 7, open). What is proved is ‖ε‖ ≤ (e_inv − 10⁻¹² + e_z)‖r‖, so the proposition
  holds with e_inv + e_z in place of e_inv; the +10⁻⁹ in `NuCut`'s E_α (q.rs line 877) is not proved to cover the
  difference.
- *The centre's 8 bits* have no effect on soundness, because the key, q·m and p̂·m̂ all use the same stored centre and
  the same m̂ = m/‖m‖ in f64. A fit with a zero centre, or one of norm above 1.09, is refused when it is read
  (`centres_of`, index.rs lines 118–135).

*Measured* [measured]. The cut and the range decide many rows for in-distribution queries and few for OOD ones; the
support table matters, and the norm sort does at least as well as the table, in exact coordinates.

- In the index at a 1% answer, the candidates are 22% of rows for item queries (held out) and 95% for OOD queries
  (text prompts) (`design/system.md` §2.2).
- In the native version 2 prototype, the share of rows touched after the cut and the range was 13 / 22 / 47 / 84% for
  item queries and 75 / 83 / 94 / 99.6% for OOD queries (text prompts) at answers of
  0.01 / 0.1 / 1 / 5%, the same in every basis variant (`research/dual-basis-prototype/REPORT.md` §3, 200 and 369
  queries). See Editor's query 3.
- With exact coordinates (`research/groupings/REPORT.md` §3.1, `scripts/measure.py`, K = 1,000), the sorted range on â
  alone left 80.2 / 86.6 / 95.6 / 99.7% of rows undecided for OOD queries (text prompts) and 30.9 / 44.8 / 72.7 / 97.7%
  for item queries (in the corpus); adding the support table with 1,000 anchors left 74.8 / 82.7 / 94.1 / 99.6%
  and 13.8 / 23.2 / 47.8 / 84.2%. An oracle that knew each cluster's exact extremes would leave
  0.97 / 3.32 / 15.1 / 44.8% and 0.66 / 1.57 / 6.54 / 28.3%.
- The table depends on the ratio of anchors to clusters. For item queries (in the corpus) at 1M, rows touched
  rose from 12.9 / 20.6 / 38.9 / 76.0% with 1,000 anchors to 27.6 / 39.9 / 59.8 / 96.3% with the range alone, and at
  the 0.01% answer every centre was opened with 16 anchors or fewer (68% with 1,000) (`research/design-review/REPORT.md`
  §1.3, `e1_anchors.py`). The review conjectures that 16–64 anchors is the regime comparable to 10⁹ rows [conjecture].
- **The table's value against anchor count and N** (`research/anchors-from-centres/REPORT.md`). Setup:
  - counted offline, not timed, from the first pass only: the cut, the sorted range and the table, with nothing read
    per row;
  - the study's own spherical k-means fits at S = max(1,500, √N);
  - k = 10, in-distribution queries;
  - 0 bound violations.

  Value is the share of the rows left undecided by bound (i) alone that the table then decides.
  - **At about 1M rows,** every centre as an anchor gives 14.6% on arxiv-nomic-768 and 15.2% on LAION image queries.
  - **Against A,** value rises roughly linearly in log A, with no plateau up to A = K. On LAION at 0.96M it is 4.0%,
    6.5% and 10.8% with 16, 64 and 256 k-means anchors.
  - **Out-of-distribution queries** (LAION text) gain nothing at any A. That includes 256 anchors fitted to a sample of
    text queries, which sit 40° from them rather than 73°.
  - **On the nested LAION sizes** (0.48M to 9.65M):
    - every centre gives 10.0% → 15.2% → 21.1% → 25.9% → 28.0%;
    - 1,024 k-means anchors give 18.8% → 22.2% → 23.0% from 1.93M;
    - 256 anchors give 8.8% → 10.8% → 12.4% → 16.1% → 15.5%;
    - 16 to 64 anchors give 3% to 11% throughout.
  - **The angle to the nearest anchor at a fixed A does not move with N,** and nor does the median D/w (0.17 to 0.20).
    So the growth of the table's value with N is not explained by Remark 1.7.6's terms.
  - **Whole clusters decided:** with every centre as an anchor at 9.65M the table decides 12% of clusters whole, against
    0.2% for bound (i) alone.

  These measurements speak against the conjecture above. At 9.65M, 16 to 64 anchors capture under half of what every
  centre gives, and value still grows with A at every size tried.
- **What those rows save in the per-row read** (same report, phase 2b; the block ladder of chapter 4, §4.4, exact local
  PCA coordinates standing in for coded bytes; 0 violations in 57 billion checks).
  - At 9.65M, with every centre as an anchor, the table decides 26% of the first pass's undecided rows at k = 10.
  - But it saves only 2.5% of the coordinates the ladder reads (2.1% at k = 100): those rows would have read 2.3
    coordinates each, against 23.5 for the average row the range leaves.
  - 1,024 anchors save 1.4%. The saving is flat from 4.82M, and two fits of the 9.65M rows agree to a tenth of a point.

  So, measured by per-row work, the table is worth about a tenth of what its first-pass counts suggest.
- **Timed** (same report, phase 3 small; 1.93M rows, the library's own fit, a shared 4-core machine, two runs of 7
  and 9 rounds, noise about ±10% by an A/A check).
  - With no table (`BuildOptions::no_table`), exact k-NN on in-distribution queries was 18–19% slower in both runs.
    Out-of-distribution queries were unaffected.
  - 1,024 k-means anchors cost 20–35% on approximate queries of about 0.3 ms, through the anchor search. Centre anchors
    did not.

- **Which part pays** (same report, the split). The library's timing switches turn off the table's uses one at a time.
  - Without the whole-cluster cut (Proposition 1.7.1), exact k-NN takes 1.01 of the time.
  - Without the range bound (Lemma 1.7.2 (ii)), it takes 1.19, about as much as with no table.

  So the table's value is the range bound inside opened clusters. The per-row proxy priced it at 2.5% of coordinates,
  and in the library it is about a fifth of exact k-NN's time on in-distribution queries.
- **The two parts need different things.** The cut needs only β and one table entry, with no centre score; the range
  bound needs q·m̂ for the cluster (through q_⊥·m̂).
  - Under a sketched centre stage (`research/visit-order/hierarchy/layered.md` §6), the cut rules out 0.02% of the
    sketch's survivors at 9.65M.
  - The range bound keeps its value as long as every opened cluster gets its exact centre score.
  - With coded centres it loses value faster than bound (i): 60–75% kept at 8 bits, none at 4.
- Sorting by the norm of Proposition 1.7.5 left 61.1 / 70.8 / 85.7 / 97.0% of rows for OOD queries (text prompts) and
  13.3 / 22.1 / 47.0 / 83.8% for item queries (in the corpus) under the data-only fit, with nothing read per row
  and no table (`research/groupings/REPORT.md` §3.3, numpy, exact coordinates).

### 1.8 What cluster-level information can buy

The steps of §1.7 decide rows from information shared by a cluster. This section bounds what any such sharing can
buy: one representative leaves a slack that is a product of two distances, neither of them small (Proposition 1.8.1);
a label is worth at most log₂K bits per row (Proposition 1.8.2); a shared summary is worth its bits divided among the
rows (Corollary 2.2.3); and letting the query choose among A summaries gains at most a term in √(ln A)
(Proposition 1.8.3). So the index invests in per-row codes.

**Proposition 1.8.1** (one representative). [proved, unrefereed] For unit q, x and p with φ_q = ∠(q, p) and
φ_x = ∠(x, p), and n ≥ 3, the tightest interval for q·x that depends on φ_q and φ_x alone is
[cos(φ_q + φ_x), cos(φ_q − φ_x)], of width 2 sin φ_q sin φ_x.

*Proof.* Write q = cos φ_q·p + sin φ_q·u and x = cos φ_x·p + sin φ_x·v with u, v unit vectors orthogonal to p. Then
q·x = cos φ_q cos φ_x + sin φ_q sin φ_x·(u·v), and for fixed u the product u·v takes every value in [−1, 1] as v
ranges over the unit sphere of p^⊥. ∎

The annulus bound of Lemma 1.7.2 is this proposition with p = m̂. Its slack is the product of the query's distance from
the representative and the row's. The source argues that neither factor can be made small: the row's distance falls
only as K^(−0.053) as the clusters get finer (after Proposition 1.8.2 below), and the query's needs a representative
near every fresh query. Proposition 1.8.1 is Lemma 2.5.1 of chapter 2.

**Proposition 1.8.2** (a grouping is worth at most log₂K bits per row). [proved, unrefereed] Let x have a density, let
V₁, …, V_K be a partition of space with fixed centres m_j, and let r = x − m_j for x ∈ V_j, with j the cell label. Hold
the law of Δ fixed, Gaussian and independent of x, and write x′ = Σ_Q^½x. For any encoder of r with message **c** and
any sound certificate, for every k-dimensional subspace S,

    E h ≥ E‖g_k‖ · ω_k^(−1/k) · exp((H(P_S x′) − H(j) − H(**c** | j))/k),    with H(j) ≤ ln K,

where P_S is the orthogonal projection onto S, H(P_S x′) a differential entropy in nats, g_k a standard Gaussian vector
in ℝᵏ and ω_k the volume of the unit ball of ℝᵏ, as in chapter 2.

*Proof.* Apply chapter 2's Theorem 2.2.1 [proved, refereed] within each cell. It states that for r′ = Σ_Q^½r with
P_S r′ of differential entropy H_S, and Δ = Σ_Q^½g with g standard Gaussian and independent of r, every encoder and
sound certificate have E h ≥ E‖g_k‖·ω_k^(−1/k)·exp((H_S − H(**c**))/k). Given j, r′ is a translate of x′, so
H(P_S r′ | j) = H(P_S x′ | j) = H(P_S x′) − I(P_S x′; j) ≥ H(P_S x′) − H(j). Average over j and use the convexity of
exp. ∎

So the label enters the floor exactly as the bit budget B does: any K-way grouping, by any rule, lowers the floor by at
most the factor K^(−1/k). `research/groupings/REPORT.md` reads the measured radius law, residual ∝ K^(−0.053), as this
statement with k ≈ 19. A k-means partition of N ≫ K points fits the hypothesis of fixed centres up to the dependence of
a centre on one row, which is of order one over the group size. Proposition 2.5.2 of chapter 2 is the same result,
with the reading of "hold the law of Δ fixed" set out in its Editor's query 14.

A summary of B_s bits shared by N_g rows with independent residuals is worth at most B_s/N_g bits per row: chapter 2's
Corollary 2.2.3 [proved, refereed] gives the floor of Corollary 2.2.2 with B replaced by B + B_s/N_g. The independence is
needed, because near-duplicates let a shared message inform every row.

**Proposition 1.8.3** (summaries the query chooses). [proved, unrefereed] Let the query choose a = a(Δ) among A read
sets, the choice not depending on the data. Under read set a, let w_a(g) be half the width, in direction g, of the set
of residuals consistent with everything read, in the coordinates r′ = Σ_Q^½r, with Δ = Σ_Q^½g and g standard Gaussian.
Let every residual satisfy ‖r‖ ≤ ν. Then

    E w_{a(g)}(g) ≥ min_a E w_a(g) − ν·√(2·λ_max(Σ_Q)·ln A),

with expectations over the data and g.

*Proof.* Φ_a(g) = E_data w_a(g) is an average of functions that are Lipschitz with constant L = ν‖Σ_Q^½‖, because each
is half the sum of two support functions of a set inside the ball of radius L. Gaussian concentration gives
E exp(λ(EΦ_a − Φ_a)) ≤ exp(λ²L²/2), hence E max_a (EΦ_a − Φ_a(g)) ≤ L√(2 ln A). Then
E Φ_{a(g)}(g) ≥ E min_a Φ_a(g) ≥ min_a EΦ_a − L√(2 ln A). ∎

Each min_a E w_a is bounded below by the floor at the rate read under a. When offsets spread over D directions, the
correction is the Cauchy–Schwarz slack times √(2 ln A / D), which is the cosine of the angle to the nearest of A random
anchors, so an anchor table helps only when ln A is comparable to D. On this data the statement is weak: λ_max(Σ_Q) is
18% of the trace for the OOD queries (text prompts; `offsets.py`), so the correction exceeds the slack at A = 1,000.
The proposition does not cover choices that depend on bits already read. Proposition 2.5.3 of chapter 2 is the same
result.

**Remark 1.8.4** (why cluster extremes are the wrong target). [model] A group is cut only when its largest row clears
the threshold by the slack, and for Gaussian scores the largest of about 1,000 rows sits more than three within-group
standard deviations above the group mean. A row is decided when its own score clears. Certifying a group's extremes to
±δ therefore asks for more precision than deciding its rows one by one, and an oracle's count of undecided groups is
neither a floor nor a target for a scheme that reads per row.

*Status and sources.*

- Proposition 1.8.1: `research/groupings/REPORT.md` §2.1, which also argues that neither factor of the slack can be
  made small. Chapter 2's Editor's query 7 discusses n = 2.
- Proposition 1.8.2: Proposition 1 of `research/groupings/REPORT.md` §2.2. Theorem 2.2.1 is Theorem 1 of the consolidated
  proofs.
- Corollary 2.2.3 is Corollary 2 of the consolidated proofs. The referee added that the independence is needed
  (`research/proofcheck/REFEREE.md`, "Fixes to the floor").
- Proposition 1.8.3: Proposition 2 of `research/groupings/REPORT.md` §2.3.
- Remark 1.8.4: `research/groupings/REPORT.md` §2.5.
- Propositions 1.8.2 and 1.8.3 are short proofs that no referee has checked; `research/groupings/REPORT.md` §5 says
  the same of its Propositions 1–3, the third of which is Proposition 1.3.1.

*Measured* [measured] (`research/groupings/REPORT.md` §§3.1–3.2, numpy, 1M, K = 1,000, PCA bases, % of rows not
decided at answers of 0.01 / 0.1 / 1 / 5%). Shared summaries decide far fewer rows than the same bytes spent per row.

- An idealised group summary that knows the exact extremes in a group's first 64 local coordinates leaves
  89.0 / 93.9 / 98.9 / 99.9% for OOD queries (text prompts) and 32.9 / 49.9 / 78.4 / 98.6% for item queries (in the
  corpus), while the same 64 coordinates held per row leave 15.9 / 24.1 / 45.1 / 72.4% and
  0.51 / 2.12 / 12.1 / 44.5%. Block norms alone as a summary leave 99.9–100% for OOD queries.
- Finer groups do not pay. Going from 1,000 to 15,880 groups (4 more bits of label) saved an OOD query 4.5 of 45
  coordinates per row at the 0.01% answer and cost 11.4 coordinates per row in centres; across 1,000 to 58,750 groups
  the rms residual fell from 0.3765 to 0.3034, as K^(−0.053).
- An OOD query's scores (text prompts) had standard deviation 0.040 (0.020 within groups), against a plain
  Cauchy–Schwarz slack of 0.296 and a block slack of 0.250 with a threshold 0.074–0.200 above the median, and 75% of
  an OOD query's score variance lay between groups (84% for item queries (in the corpus)).

## After the two parts

### 1.9 Open defects of the build

The referees of the program's kernel track found seven places where the code did not secure a hypothesis of this
chapter's statements, or not in every case, and the partition experiment found an eighth, in the grouping. The table
summarises them; each entry gives what the code did, the breaking input, the proposed repair, what would settle it on
a binary, and its status at 041729cf3.

*Which code.* This section describes the code at commit 041729cf3, whose `crates/` tree last changed at 01cb27929; the
code moved from `rust/` to `crates/liminal/` in commits fac1137 and a129227. Each defect's account of what the code
did, its breaking input and its counts are the referees' record of the code at commit 8c0b316f9, which they read
(`program/kernel/referee-range.md`, `program/kernel/referee-kernel.md`), with file paths in today's layout and line
numbers of that commit. Each entry then ends with its status at 041729cf3, with today's lines. Defect 8 is from
`program/partition/experiment/RESULTS.md`. All eight were passed to the implementing session on 21 November 2026. None
is repaired at 8c0b316f9. At 041729cf3 defects 1–6 are repaired, all by commits of the branch "fix/soundness-corners",
merged in a351f13 on 21 November 2026; defect 7 is open; and defect 8 has changed with the grouping rule (Editor's
query 22). Since 24 November 2026 the soundness track (`program/soundness-det/`) has proved the rounding counts behind
the repairs of defects 1, 2 and 5, and has settled defect 7 in part: the missing rounding is bounded, and is covered by
one margin under a condition and not proved to be covered by the other.

*Evidence.* Defects 1–7 are [model]: they rest on the referees' reading of the code and, for defects 1, 2, 3 and 5,
on float64 or numpy transcriptions of it, and none was reproduced in a binary. In each
transcription the referee rewrote the named Rust functions in Python by reading the code, ran them in float64 on small
synthetic indexes or on synthetic inputs to one routine, and compared the decisions with exact scores in rational
arithmetic; the binary's summation order and lane order were not reproduced. Defects 4 and 6 come from reading the code
alone, and defect 7 from an estimate with standard rounding bounds. Defect 8 is [measured]. Verify mode cannot reach the
first two in the cut and the sorted range, because it compares answers with brute force but takes its thresholds from
answer sizes (`referee-range.md`, "Not settled without the binary or the data", item 2). The kernel referee names a
verify run on a purpose-built index that could confirm defect 1 in the certificate, though a zero there would not clear
it (entry 1 below).

| Defect | What it can break | Seen on a real index? | Proposed repair | Status at 041729cf3 |
|---|---|---|---|---|
| 1. The key clamp | cut, range, norm sort and certificate, for rows with \|x·m̂\| > 1 + DA | No, on eight built indexes | add each cluster's largest clamp excess to its key allowance | repaired (30510af, fb4c5b2), as proposed; the key's bound proved |
| 2. The square root of a cancelling difference | cut and range, when ρ_⊥ or ‖q_m‖ is near 0 | Not tested | add the rounding error before the root | repaired (0b69ff3), as proposed; its rounding counts proved |
| 3. The missing unit-count guard | the compare, for 128 units or more | No: shipped levels have at most 64 | assert at most 127 (or 64) units | repaired (ef7e3ce): at most 64, and refused at build |
| 4. The NaN threshold | a query with t = NaN takes in rows wrongly | Not run | send NaN to TMAX, or refuse it | repaired (20a52f0): refused at every threshold entry |
| 5. The m·r allowance | the certificate's fixed term, when \|α\|·‖m‖ > 23 | Not measured | DA = 0.5/32767 + 3·10⁻⁷ | repaired (a99c883), otherwise: 5·10⁻⁷ and centre norms at most 1.09; the comment's bound proved |
| 6. The table cache keyed by level only | tables with the wrong step | Unreachable | assert the cached step is σ | repaired (c94b9a2), as proposed |
| 7. e_inv does not bound the rounding of z̃ | Lemma 1.2.2 and Proposition 1.7.5's hypothesis | No breaking input | (editor) write the argument, or widen e_inv; (soundness track) add e_z to e_inv | open; the rounding is bounded by e_z and covered by the fixed term's 4·10⁻⁶ under C8, not proved covered by `NuCut`'s 10⁻⁹ |
| 8. Groups with fewer rows than the dimension | bytes read, not soundness | Yes, on a 200k sample | (editor) at least 3n fit rows a group | changed (037653e): far larger groups by default; no floor |

1. **The key clamp** (`referee-range.md` F1, F2, F6, F7; `referee-kernel.md` §3e (b), finding K3). The two referees
   found this defect independently.
   - *What the code does.* `rows_of` (`crates/liminal/src/v2/mod.rs` line 1589) stores round(clamp(x·m̂, −1, 1)·32767). A stored
     row has an f16-rounded norm, not norm 1, so x·m̂ can exceed 1 for a row lying along its centre, and the clamp then
     discards the excess. The key's error is then x·m̂ − 1, which exceeds DA as soon as x·m̂ > 1 + DA ≈ 1 + 1.536·10⁻⁵.
     Everything that assumes |ã − â| ≤ DA is then unsound for that row: `sorted_range2` and `key_interval2` (Lemma 1.7.4),
     the r_max, b_min and b_max of `cluster_info` and `build2` (Proposition 1.7.5, h_fix), the |α|·‖m‖·DA term of the
     levels' fixed half-width (1.2.3), and the m·r that the randomised levels and the f32 path read.
   - *Breaking input, cut and range* [model] (`range_attack.py`, `range_corner.py` part A). Over seeds 2, 3 and 5 as
     built, 872,256 (cluster, query, threshold) checks offered 81.8M row decisions and took 26.8M; 1,729 were wrong, all
     of them rows with |x·m̂| > 1 + DA. The constructed case: n = 16, two clusters with orthogonal centre directions as
     the anchors, and a cluster of six near-duplicates along its centre direction m̂, one of norm 1 + 1.197·10⁻⁴ with
     true key 1 + 1.197·10⁻⁴, stored as 32767. With q = unit(0.75·p̂ + 0.65·m̂) rounded to f16 and t equal to that row's
     exact score 0.655012466, the not-excluded key interval is [1.0000885, 1.0001616], wholly above 1 + DA + 10⁻⁹, so
     the stored key 1.0 falls outside it and the row is decided out although its score equals t.
   - *Breaking input, norm sort* [model] (`nucut_attack.py`). 748 wrong decisions and 979 exact scores outside the
     bounds of their norm code in 244,800 checks, all rows with |x·m̂| > 1 + DA.
   - *Breaking input, certificate* [model] (`k6_key.py`, 24,000 rows). For a cluster whose mean is one row (a single
     row, or exact duplicates), with the centre stored in int8 with one scale as the fit does, the key's error exceeds
     DA for 0% of rows at n = 768 (largest 1.5·10⁻⁵, just inside), 4.2% at n = 256, 16% at n = 100, 32% at n = 32, and
     44% for rows with a few large coordinates at any n. The largest errors are 5·10⁻⁵ to 3·10⁻⁴, against an allowance
     of 1.5·10⁻⁵·|α|‖m‖ + 4·10⁻⁶. The estimate is then low by α·‖m‖·(x·m̂ − 1), and the certificate does not contain
     the score. On the integer path such a row is very likely not decided at all, because its scale is tiny and its
     norm code is the escape, which may be why the deterministic counts never showed it.
   - *Exposure of the 1M index.* `research/native-prototype/results/run1m.log` and `scale.log` print "x2 bound 4.882e-4", so
     √x₂ − 1 = 2.44·10⁻⁴, sixteen times DA. A row at the top of that norm range is clamped past DA when its angle to its
     centre direction is under about 21 mrad. The range referee estimates, without measuring, that the 8-bit centre of
     a cluster of duplicates sits about 8 mrad from its rows at n = 768.
   - *Count on built indexes* [measured, by the visit-order session, eight indexes, 21 November 2026]
     (`program/LOG-2026-11-21.md`, "After the first pass"). No row lies beyond 1 + DA on any of the eight indexes. The
     largest |x·m̂| is 0.996 (BioCLIP), and the largest row norm is 1 + 4.0·10⁻⁴ (SIFT). So no recorded result was
     touched by this defect, and its repair is preventive. The owner decided on 21 November 2026 to repair it now, by
     adding each cluster's largest clamp excess to its key allowance.
   - *Repairs proposed.* The range referee: assert |x·m̂| ≤ 1 + 10⁻⁷ at build, or widen the sorted range by
     DA + max(0, √x₂ − 1). In its model the widening gave 0 wrong decisions in 369,600 checks of seed 2, and rows decided
     fell from 10.73M to 10.57M, where √x₂ − 1 is near 10⁻³ [model]. The kernel referee: assert |x·m̂| ≤ 1 + 10⁻⁷ at
     build and scale the key's range, or add the cluster's largest clamp excess to DA per cluster.
   - *What would settle it on a binary.* Count at build, in `rows_of`, the rows with |x·m̂| > 1 + DA; or, on a built
     index, the rows with stored key ±32767 and their x·m̂ in f64. A unit test beside `e2e.rs` would build an index
     holding a row of norm 1.0002 along its centre and run the query of `range_corner.py` part A at the row's exact
     score, expecting the row in the answer. For the certificate, build a small index at n ≤ 256 from a corpus with
     groups of exact duplicates large enough to be clusters of their own, use those rows as queries, and run
     verify mode (`--v2 --index <dir> --in-memory verify`), reading `cert_viol`, `viol_det`, `viol_rand` and the wrong
     in and out counts. A non-zero `cert_viol` or `viol_rand` on those rows confirms the defect; zero does not clear it,
     because the violation needs a threshold within about 10⁻⁴ of the row's score.
   - *At 041729cf3: repaired*, by commit 30510af, with fb4c5b2 writing the bound once. `key_of`
     (`crates/liminal/src/index.rs` lines 13–17) returns with each key the excess max(0, |â| − 1) of the computed â,
     rounded up; `rows_of` keeps the cluster's largest, ξ_c (`crates/liminal/src/v2/mod.rs` lines 1604–1609), which is
     stored with the cluster (`Cl2::kx`; store format 11). Every reader of the key allows DA + ξ_c (`Cl2::da`, mod.rs
     lines 1281–1285): the sorted range and the key interval (`Cut::da`, `crates/liminal/src/v2/q.rs` lines 939, 945
     and 975), r_max (mod.rs lines 1928–1931), b_min and b_max (mod.rs lines 2304–2305), and the levels' fixed term
     (q.rs line 792), which the randomised levels and the f32 path also read. This is the kernel referee's second
     repair, the one the owner chose. By the editor's reading it closes the defect: |ã − â| ≤ DA + ξ_c for every row,
     the rounding of â in f64 being far inside DA. The test `keys_clamped_past_da_are_allowed_for`
     (`crates/liminal/src/v2/e2e.rs` line 1419) plants rows of norm 1.0002 to 1.0003 along a centre, with the query
     along it and thresholds at their exact scores, and checks every plan's answer and intervals, each row's key bounds
     with and without the norm sort, and k-NN; the editor did not run it. With the defect repaired, the hypotheses
     that the clamp broke, |ã − â| ≤ δ_â in Lemma 1.7.4, b_min ≤ m·r ≤ b_max and r_max ≥ ‖r‖ in Proposition 1.7.5,
     and the key's share of h_fix in 1.2.3, now hold for the build, the last with DA + ξ_c in place of DA (Editor's
     query 26). No tag changes.
   - *The key's bound, proved* (`program/soundness-det/CLAIMS.md`, Lemma E2; found correct by that track's referee).
     [proved, refereed] For a row x of cluster c with stored key k, ã = k/32767 and m̂ = m/‖m‖,
     |ã − x·m̂| ≤ max(0.5/32767 + ū, ξ_c) + δ_a with δ_a ≤ (1.5n + 3)ū·‖x‖. *Proof.* The build computes â in f64 with n
     products and sums, one rounding in each m̂_i and the relative error (n/2 + 1)ū of the centre's norm, so it is within
     δ_a of x·m̂. If |â| ≤ 1 the key is the rounding of fl(32767â), within 0.5 + 32767ū of 32767â. If |â| > 1 the key is
     ±32767 and |ã − â| = |â| − 1, which is at most the excess `key_of` returns, rounded up by 1 + 4ū, and so at most
     ξ_c. ∎ For row norms up to 41, δ_a ≤ 1.4·10⁻¹¹, far inside the 5·10⁻⁷ of DA, which is the editor's reading above,
     now proved. A key is rounded or clamped, never both, which is what Theorem A uses (§1.2).

2. **The square root of a cancelling difference** (`referee-range.md` F3).
   - *What the code does.* ρ_⊥ = √max(‖q‖² − β², 0)·(1 + 10⁻¹²) + 10⁻¹² (`anc_of`, `crates/liminal/src/v2/q.rs` line 182), and
     likewise s1 = √max(‖q‖² − (q·m̂)², 0)·(1 + 10⁻¹²) + 10⁻¹² (line 705) and rp = √max(ρ_⊥² − rm², 0)·(1 + 10⁻¹²) +
     10⁻¹² (line 711), with rm the computed q_⊥·m̂; s1 and rp are the norms of q_m and (q_⊥)_m in Lemma 1.7.2. Exactly,
     ‖q − βp̂‖² = ‖q‖² − β² + β²(‖p̂‖² − 1) + 2β(β − q·p̂), and the computed difference carries the rounding of ‖q‖², β²
     and β, an absolute error ε_r of order 10⁻¹⁶·‖q‖² (in the worst case about 2n·2⁻⁵³·‖q‖², and up to 2·10⁻¹²·β² for
     a loaded anchor of norm 1 ± 10⁻¹²). The square root turns ε_r into a deficit of ε_r/(2ρ_⊥), and of √ε_r ≈ 10⁻⁸
     when ρ_⊥ itself is of that size. The slack 10⁻¹² covers it only for ρ_⊥ ≳ 10⁻⁴, and the 10⁻⁹ on the threshold
     only for ρ_⊥ ≳ 10⁻⁷. Proposition 1.7.1 and Lemma 1.7.2 need ρ_⊥ ≥ ‖q_⊥‖ and the constants rounded outward, so they do
     not apply when the deficit is not covered.
   - *Breaking input* [model] (`range_corner.py` part B, `range_corner_c.py`, exact values in rationals). For a query
     equal to a centre's int8 vector (exact in f16), ρ_⊥ as coded was below the exact ‖q − βp̂‖ in 219 of 400 queries
     at n = 32 (largest deficit 1.83·10⁻⁸, above 10⁻⁹ in 101) and in 45 of 60 at n = 768 (largest 1.36·10⁻⁸, above
     10⁻⁹ in 13); s1 was short in 209 of 400 and 49 of 60. With that query and a top row whose p̂·x lies just under a
     point of the table's 2⁻¹⁵ grid, `support_pre` skips the cluster at t equal to the top row's exact score: in one
     printed case at n = 8, ρ_⊥ as coded is 1.0·10⁻¹² against an exact 1.726·10⁻⁸, and
     β·hi + ρ_⊥·√x₂ = 0.827366226830 < t − 10⁻⁹ = 0.827366231872 while the row scores exactly t. A matching row is
     skipped with its cluster, in 8 cases from 400 centres tried. The binary sums q·p̂ in another order, which changes
     which queries hit the defect and not whether the formula is safe. In the sorted range the same deficit in s1 and rp
     is in practice hidden by the 10⁻⁷ in DA, but nothing written says so, and the worst-case ε_r is larger than that
     margin.
   - *Repair proposed.* Add the rounding before the root: ρ_⊥ = √(max(‖q‖² − β², 0) + c·n·2⁻⁵³·‖q‖² + 2·10⁻¹²·β²)
     with c ≈ 4, and the same for s1 and rp, where for rp the term is 2|rm| times the error of rm. The referee puts the
     cost at under 10⁻⁶ of width at ρ_⊥ = 0 and nothing measurable elsewhere.
   - *What would settle it on a binary.* A unit test of `support_pre` with the query equal to a centre's int8 vector
     and a top row placed just under a grid point of the table, as in `range_corner_c.py`. Verify mode does not reach
     it.
   - *At 041729cf3: repaired*, by commit 0b69ff3, with the referee's repair. `root_up(d, slack)` =
     √(max(d, 0) + slack)·(1 + 10⁻¹²) (`crates/liminal/src/v2/q.rs` lines 275–277) puts a bound on the difference's
     rounding under the root: (4n + 16)·2⁻⁵³·‖q‖² + 2·10⁻¹²·β² for ρ_⊥ (`anc_of`, lines 282–284), the referee's form
     with c·n replaced by 4n + 16; (4n + 16)·2⁻⁵³·‖q‖² for s1 (line 930); and 2|rm|·(3n + 8)·2⁻⁵³·‖q‖ +
     6·2⁻⁵³·(ρ_⊥² + rm²) for rp (line 938), the referee's 2|rm| times the error of rm plus the rounding of the squares.
     The absolute 10⁻¹² outside the root is gone. The test `a_query_along_an_anchor_keeps_a_cluster_whose_top_row_matches`
     (`crates/liminal/src/v2/e2e.rs` line 1481) is the referee's unit test; the editor did not run it. By the editor's
     reading the repair closes the defect if the rounding counts hold. They are written in code comments (q.rs lines
     279–281, 928–929 and 936–937) and not in a written source, like the other floating-point allowances. Queries are
     now scaled to a norm near 1 (§1.1, As built), so ‖q‖ in these terms is at most 2^½. With the counts, the
     hypotheses of Proposition 1.7.1 and Lemma 1.7.2, ρ_⊥ ≥ ‖q_⊥‖ and the constants rounded outward, hold for the build.
     No tag changes.
   - *The rounding counts, proved* (`program/soundness-det/CLAIMS.md`, Lemma E3; the lemma found correct by that
     track's referee). [proved, refereed] Let n ≤ 4096, q the scaled query, β the computed f64 product of q with the
     anchor p, with |‖p‖² − 1| ≤ 2·10⁻¹² + (n + 2)ū, and rm the computed q_⊥·m̂. With the slacks as coded, ρ_⊥ ≥ ‖q − βp‖,
     s1 ≥ √(‖q‖² − (q·m̂)²) and rp ≥ √(‖q − βp‖² − ((q − βp)·m̂)²). *Proof.* `root_up(d, slack)` has square at least
     (max(d, 0) + slack)(1 + 2·10⁻¹² − 6ū), so it suffices that the exact square X is at most d + slack for the computed
     d and slack. For ρ_⊥, X = ‖q‖² − β² + β²(‖p‖² − 1) + 2β(β − q·p); ‖q‖² is within (n + 1.01)ū of the square of the
     computed norm, |2β(β − q·p)| ≤ 2.0001nū·‖q‖², the three roundings of d, on quantities up to ‖q‖² + β², lose at most
     6.01ū·‖q‖², and the anchor's norm adds (2·10⁻¹² + (n + 2)ū)β², with the slack's own addition about
     (4n + 9.1)ū·‖q‖² + 2·10⁻¹²·β², inside the coded (4n + 16)ū·‖q‖² + 2·10⁻¹²·β². For s1, q·m̂ as computed is within
     (1.5n + 2)ū‖q‖ of its value, and the count is about (4n + 11.1)ū·‖q‖², inside the coded 4n + 16. For rp, rm is
     within (2.5n + 5.1)ū·‖q‖ of (q − βp)·m̂, and with the bound for ρ_⊥, X ≤ d + 3.01ū(ρ_⊥² + rm²) +
     2|rm|(2.5n + 5.1)ū·‖q‖, inside the coded slack. ∎ (The referee read (c) for structure, with its leading constants
     recomputed.)
   - *The sharper counts and the comments.* [proved, unrefereed] Each rounding of d acts on its own operand (ū·‖q‖²,
     ū·β² and ū·|‖q‖² − β²|), so together they lose at most 2.01ū·‖q‖², not 6.01ū (the referee's R10, written into the
     track's proof after the report). The exact squares then exceed the computed differences by at most
     (4n + 6.1)·2⁻⁵³·‖q‖² (ρ_⊥), (4n + 8.1)·2⁻⁵³·‖q‖² (s1) and 2|rm|·(2.5n + 5.1)·2⁻⁵³·‖q‖ + 3.01·2⁻⁵³·(ρ_⊥² + rm²)
     (rp). So the comments' counts for ρ_⊥ and s1 (4n + 8 and 4n + 10) are right; the comment for rm (2.5n + 4, q.rs
     lines 936–937) is one rounding short, and the coded 3n + 8 covers it. The anchor-norm condition holds for the default anchors, the centres' directions,
     within (n + 2)ū by construction; for loaded anchors the track did not read the check, and by the editor's reading
     `check_anchors` (§1.7, As built), which admits norm 1 ± 10⁻¹², secures it. Checks [model] (`check_root.py`): 12,750
     cases against exact rationals at n from 8 to 768, queries equal to or near a centre or an anchor, two summation
     orders: 0 short for ρ_⊥, s1 and rp, while the form at 8c0b316f9 was short in 1,537 (ρ_⊥) and 952 (s1) of the same
     cases; the cases never drew on rp's slack, so (c) rests on the proof.

3. **The missing unit-count guard** (`referee-kernel.md` §3a, finding K1).
   - *What the code does.* "At most 64 deterministic units" is asserted only in `int_sigma` (`crates/liminal/src/v2/kern.rs`
     line 435), the path without combined tables. The default plan has `gtab: true`, whose step is computed in
     `CQ2::enable_int` (`crates/liminal/src/v2/q.rs` lines 488–498) with no such assertion. The build accepts any deterministic
     schedule below the first randomised level (`crates/liminal/src/v2/mod.rs` lines 2345–2350), so a build with `--dlv` ending
     at 64 bytes or more, and `--rlv` starting above it, gives 128 or more units.
   - *Breaking input* [model] (`k1_compare.py`). At 128 units the OUT compare is wrong: Hs = 0, Ls = 32,639,
     T_out = −4,201,876, Rout = −4,234,514 gives OUT where the exact compare does not, because Ls + RL passes 32,767. At
     160 units both sides are wrong. With the shipped schedules (at most 32 bytes, 64 units) the compare is exact by
     Proposition 1.6.7. The report puts the limit at 127 units, so that any schedule up to 63 bytes (126 units) is
     exact; the chapter carries that extension as a sketch after Proposition 1.6.7.
   - *Repair proposed.* Assert at most 127 units in `enable_int` (or at most 64, to keep the comment's ranges), or
     refuse such a schedule at build.
   - *What would settle it on a binary.* Verify mode cannot show it in practice, because it needs a low-word sum above
     32,512. Extending the crate test `two_word_compare_matches_i64` to Ls ≤ 255·units for the largest unit count a
     build accepts would.
   - *At 041729cf3: repaired*, by commit ef7e3ce, with the referee's repair in its "at most 64" form and its
     alternative together. `det_units` (`crates/liminal/src/v2/kern.rs` lines 418–422) asserts at most
     DET_UNITS_MAX = 64 units (line 409) on both integer paths, from `int_sigma` (line 428) and from `CQ2::enable_int`
     (`crates/liminal/src/v2/q.rs` line 717), and the build refuses deterministic levels that end past 32 bytes
     (`crates/liminal/src/v2/mod.rs` lines 2420–2423). `two_word_compare_matches_i64` (kern.rs line 1118) draws Ls up
     to DET_UNITS_MAX·255. By the editor's reading this closes the defect: the hypothesis of Proposition 1.6.7, at
     most 64 units, now holds on every integer path, and the 127-unit extension after it is not needed by the build.
     No tag changes.

4. **The NaN threshold** (`referee-kernel.md` §3b, finding K2; edge, low).
   - *What the code does.* `int_thresholds` clamps as min(max(v, TMIN), TMAX) with x86 semantics
     (`crates/liminal/src/v2/kern.rs` line 526 on AVX2, line 556 on AVX-512), which sends a NaN to TMIN for both thresholds. TMIN
     is the safe end for T_out and the unsafe end for T_in. With finite inputs no NaN arises: η > 0, every product is
     finite, and K_in = +∞ under `out.iv` gives TMAX.
   - *Breaking input* [model] (the referee's reading of `int_thresholds` at commit 8c0b316f9; nothing was run). A
     threshold query with t = NaN gives T_in = TMIN, so every row whose margin is not the sentinel
     is taken IN, where the f32 path, with ordered compares, decides nothing. The refiner's NaN threshold runs in
     Interval mode, which never uses the integer path, so only a caller passing t = NaN to a threshold query reaches it.
     t = −∞ also gives T_in = TMIN, which is the right answer there. The finding is from reading the code; the report
     gives no count for it.
   - *Repair proposed.* Write the clamp of T_in as min(TMAX, max(TMIN, v)) with the operands ordered so that NaN goes to
     TMAX, or refuse a NaN threshold at the entry.
   - *What would settle it on a binary.* The report names no test. The editor's reading is that one threshold query
     with t = NaN on any index, through the integer path, would show it.
   - *At 041729cf3: repaired*, by commit 20a52f0, with b0a4cb2 for the Python binding, by the referee's second repair.
     `threshold_ok` and `check_threshold` (`crates/liminal/src/v2/q.rs` lines 3263–3277) refuse t = NaN at the entry
     of `threshold2` (line 3280), `run_planned` (line 3318), `scan_visible` (line 2792) and the approximate threshold
     query (`crates/liminal/src/v2/adaptive.rs` line 912); the binding raises ValueError. The clamp in
     `int_thresholds` is unchanged and still sends NaN to TMIN (`crates/liminal/src/v2/kern.rs` lines 534 and 564), so
     only a caller of the public `run_cluster` (q.rs line 1541) with t = NaN in threshold mode could still reach it;
     no entry of the library does. The test `a_nan_threshold_is_refused` (`crates/liminal/src/v2/e2e.rs` line 117)
     checks the refusal; the editor did not run it. By the editor's reading this closes the defect for every
     threshold query. Lemma 1.6.2 and Theorem 1.6.4 take finite inputs, which the refusal secures. No tag changes.

5. **The m·r allowance** (`referee-kernel.md` §3e (a), finding K4; a small gap).
   - *What the code does.* m·r = fl32(‖m‖₃₂·(ã) − ‖m‖₃₂²) from the key, with the f32 centre norm, and its allowance in
     h_fix is |α|·‖m‖·DA + 4·10⁻⁶ (`crates/liminal/src/v2/q.rs` line 574).
   - *Breaking input* [model] (`k6_key.py`, every key times 404 centre norms). The f32 evaluation differs from
     ‖m‖ã − ‖m‖² by up to 2.7·10⁻⁷·‖m‖, which is more than the 10⁻⁷ in DA. The rest must come out of the absolute
     4·10⁻⁶, which suffices while |α|·‖m‖ ≤ 23. Nothing bounds |α|, which is a least-squares coefficient in weighted
     coordinates, and for |α|·‖m‖ > 23 the allowance is short by 1.7·10⁻⁷·|α|‖m‖ − 4·10⁻⁶.
   - *Repair proposed.* DA = 0.5/32767 + 3·10⁻⁷.
   - *What would settle it on a binary.* Print the largest |α|·‖m‖ over opened clusters on the text queries. Above 23
     the float share of the m·r allowance is short.
   - *At 041729cf3: repaired*, by commit a99c883, with 1a1a69a and 803c217 for the refusal, by a repair other than
     the referee's. DA = 0.5/32767 + 5·10⁻⁷ (`crates/liminal/src/index.rs` line 6), and a fit with a centre norm
     above CENTRE_NORM_MAX = 1.09 is refused wherever a fit is read (`centres_of`, index.rs lines 10 and 118–135). The
     code's comment (index.rs lines 4–5) bounds the f32 evaluation of m·r by 4·2⁻²⁴·(1 + ‖m‖)·‖m‖, which 5·10⁻⁷·‖m‖
     covers while ‖m‖ ≤ 1.09; commit a99c883 reports a sweep over every key that reached 4.3·10⁻⁷·‖m‖ for centre
     norms just above 1. That is more than the referee's 2.7·10⁻⁷ over 404 centre norms [model], and more than its
     proposed 3·10⁻⁷, so by the commit's sweep the referee's repair would have fallen short there. The fixed term is
     |α|·‖m‖·(DA + ξ_c) + e_inv·(‖q‖ + |α|·‖m‖)·r_max + 4·10⁻⁶ (`crates/liminal/src/v2/q.rs` line 792). The float
     share of the m·r error is now inside |α|·‖m‖·DA for every α, so the limit |α|·‖m‖ ≤ 23 no longer applies and the
     4·10⁻⁶ is not drawn on for it. By the editor's reading this closes the defect, given the comment's bound, a first
     order count that no written source proves. The test `centres_past_the_norm_the_key_covers_are_refused`
     (`crates/liminal/src/v2/e2e.rs` line 1559) checks the refusal; the editor did not run it. The m·r share of h_fix in
     1.2.3 now holds for the build with DA + ξ_c in place of DA (Editor's query 26). No tag changes.
   - *The comment's bound, proved* (`program/soundness-det/CLAIMS.md`, Lemma E1; found correct by that track's
     referee). [proved, refereed] With k a stored key, ã = k/32767 and the centre's norm computed in f64 and cast to
     f32, the f32 evaluation mr = fl(fl(‖m‖₃₂·fl(ã)) − fl(‖m‖₃₂²)) satisfies, for n ≤ 4096 and with no underflow,
     |mr − (‖m‖ã − ‖m‖²)| ≤ 4·2⁻²⁴·(1 + ‖m‖)·‖m‖·(1 + 2·10⁻⁶), at most 4.983·10⁻⁷·‖m‖ for ‖m‖ ≤ 1.09. *Proof.* ‖m‖₃₂ is
     within 2⁻²⁴(1 + 4·10⁻⁶) of ‖m‖ relatively, fl(ã) within 2⁻²⁴ of ã, and the two products and the difference each add
     a rounding of at most 2⁻²⁴. With |ã| ≤ 1 the product is within 3·2⁻²⁴(1 + 1.5·10⁻⁶)·‖m‖ of ‖m‖ã and the square
     within 3·2⁻²⁴(1 + 1.5·10⁻⁶)·‖m‖² of ‖m‖², and the difference adds 2⁻²⁴(‖m‖ + ‖m‖²)(1 + 3.1·2⁻²⁴). The sum is the
     bound. ∎ The margin to the 5·10⁻⁷·‖m‖ in DA is 1.7·10⁻⁹·‖m‖, so CENTRE_NORM_MAX cannot be raised past 1.097 without a
     wider DA. Checks [model] (`check_mr.py`): every key times 18,005 centre norms in (0, 1.09], 1,179,957,675 cases,
     0 above the bound; the largest error was 0.918 of it, 4.39·10⁻⁷·‖m‖ at ‖m‖ = 1.0066.

6. **The table cache keyed by level only** (`referee-kernel.md` §4; latent).
   - *What the code does.* `cq.luts[l]` (`crates/liminal/src/v2/q.rs` lines 1369–1384) caches a cluster's tables by level only.
     Tables built in Interval mode, with a step per part, would be reused on the integer path with step σ if one `CQ2`
     with the integer path enabled were ever run in both modes.
   - *Breaking input* [model] (the referee's reading of the code at commit 8c0b316f9; nothing was run). None
     reachable: the three `Mode2::Thr` call sites open a fresh cluster setup, and the Interval
     call sites never enable the integer path. The finding is from reading the code.
   - *Repair proposed.* Assert that a cached deterministic table's step equals σ, which would make the reuse impossible.
   - *What would settle it on a binary.* No input reaches it; the assertion would keep it unreachable.
   - *At 041729cf3: repaired*, by commit c94b9a2, with the referee's repair. `run_cluster` asserts on the integer path
     that every cached deterministic table's step equals σ (`crates/liminal/src/v2/q.rs` line 1696; the cache is lines
     1679–1694). A reuse of the kind described would now stop the query rather than decide with the wrong step, so
     Lemma 1.6.1's tables are those of step σ whenever the integer path decides. Closed, by the editor's reading. No
     tag changes.

7. **e_inv does not bound the rounding of z̃** (`referee-range.md` F8).
   - *What the code does.* e_inv = (the computed Frobenius defect of V·X)·(1 + 10⁻⁶) + 10⁻¹² (`crates/liminal/src/v2/mod.rs`
     line 747), with X the computed inverse. It does not bound the rounding of z̃ = fl(X·r), or of the defect itself.
     Lemma 1.2.2 and Proposition 1.7.5 need e_inv ≥ ‖ε‖/‖r‖ for the stored z̃.
   - *Size* [model] (standard rounding bounds applied to the code as read, not the binary's summation order). The
     referee estimates the missing rounding at up to about 5·10⁻¹⁰ relative at
     n = 768 and condition 227, and typically far less. The +10⁻⁹ in `NuCut`'s E_α (q.rs line 654) and the 4·10⁻⁶ in
     the levels' fixed term (q.rs line 574) absorb it, but no source says so. The report gives no breaking input.
   - *Repair proposed.* The report proposes none, beyond placing the point with the gap named in 1.2.3. The editor's
     reading is that the absorbing argument should be written, or the rounding of z̃ added to e_inv.
   - *What would settle it on a binary.* The report names nothing. The editor's reading is that only the written
     argument settles it, and that a measurement on the binary would show the size of the rounding against the margins
     that absorb it.
   - *At 041729cf3: open.* e_inv is computed as before (`crates/liminal/src/v2/mod.rs` line 753; `defect` unchanged),
     and the margins that absorb the missing rounding are unchanged: the +10⁻⁹ in `NuCut`'s E_α
     (`crates/liminal/src/v2/q.rs` line 877) and the 4·10⁻⁶ in the levels' fixed term (q.rs line 792). No commit
     between 8c0b316f9 and 041729cf3 touches the point.
   - *Analysis* (`program/soundness-det/CLAIMS.md`, Lemma D1; found correct by that track's referee, with the index
     n + 2 and its symbols repaired, R9). [proved, refereed] For n ≤ 4096 and every row, with V the real basis, X the
     stored inverse, ε = r − Vz̃ and e_z = 2g_{n+2}·‖|V||X|‖_F (entrywise absolute values),
     ‖ε‖ ≤ (e_inv − 10⁻¹² + e_z)·‖r‖. *Proof.* With V̂ the f64 basis and r̂ = fl(x − m),
     ε = (I − V̂X)r − (V − V̂)z̃ − V̂(z̃ − Xr̂) − V̂X(r̂ − r). A product of n terms in any order gives |z̃ − Xr̂| ≤ g_n|X||r̂|
     entrywise, so the third term is at most g_n·‖|V||X|‖_F·‖r‖(1 + ū). |V − V̂| ≤ ū|V| and |r̂ − r| ≤ ū|r| give the
     second and fourth terms at most 2.01ū·‖|V||X|‖_F·‖r‖. The computed product T = fl(V̂X) has |T − V̂X| ≤ g_n|V̂||X|,
     so ‖I − V̂X‖_F ≤ ‖T − I‖_F + g_n·‖|V||X|‖_F, and the computed defect is at least ‖T − I‖_F(1 − n²ū), which the
     factor 1 + 10⁻⁶ in e_inv covers. Summing gives the bound. ∎ So e_inv is a proved bound only when e_z ≤ 10⁻¹².
     Since ‖|V||X|‖_F ≥ ‖VX‖_F ≈ √n, that needs n ≤ 270 at best; at n = 768 and condition 227, e_z ≈ 1.8·10⁻⁹ [model],
     a worst-case bound above the range referee's estimate. The excess (e_z − 10⁻¹²)·(‖q‖ + |α|‖m‖)·r_max must come from
     the outer margins. The 4·10⁻⁶ of the levels' fixed term covers it under C8 of Theorem A (§1.2) [proved,
     unrefereed, resting on Theorem A], which holds while
     (‖q‖ + |α|‖m‖)·r_max ≤ 2,100; no assertion secures that for large |α|. The +10⁻⁹ of `NuCut` does not cover it in
     the worst case: it would need (‖q‖ + |α|‖m‖)·r_max ≤ 0.55, and ‖q‖ alone is at least 2^(−½). So the statement
     above, that these margins absorb the missing rounding, is proved for the fixed term under C8 and not proved for the
     norm sort; the 10⁻⁹ of `NuCut` also has other uses (the f64 evaluation of its D_α and E_α) that the track did not
     count. No row above e_inv was found: in 2,000 rows with ε in exact rationals (n ≤ 128, conditions to 10⁶,
     `check_basis.py`) the largest ‖ε‖/‖r‖ was 0.79·e_inv, and 0.022·e_inv at condition 227; at n = 768 and condition
     250 the referee's eight rows reached 0.017·e_inv (`referee/ref_chi.py`, which reproduced e_z = 1.78·10⁻⁹ at
     condition 247) [model]. The worst-case count assumes n aligned rounding errors, so in practice e_inv's own 10⁻¹²
     absorbs the rounding, with a factor of about 50 in hand at the shipped sizes; that is an observation [model], not a
     proof. The repair the track proposes is to add e_z to e_inv at build (one n × n product a group), about 2·10⁻⁹ at
     n = 768: it widens h_fix by at most 2·10⁻⁹·(‖q‖ + |α|‖m‖)·r_max and `NuCut`'s E_α visibly but slightly, takes the
     last term out of the dust, and makes Proposition 1.7.5's hypothesis hold for every basis (`design/roadmap.md`,
     "Soundness: code changes the proofs point to"). The defect stays open.

8. **Groups with fewer rows than the dimension** (`program/partition/experiment/RESULTS.md`, item 1 notes, item 2 "Where
   the coding spread comes from", and "Limits of the evidence").
   - *What the code does.* `crates/liminal/tools/fit.py` sets G = min(64, K, N/(20n)), which gives 20n rows a group on average,
     and assigns clusters to groups by k-means on the unit centre directions, with one dual basis per group
     (`program/partition/NOTEBOOK.md`, "What is built, checked in the source"). `RESULTS.md` finds that this rule
     "does not hold a group above n rows" at 200,000 rows and G = 12. A group of fewer than n rows has a singular pooled
     covariance, which the fit floors (Editor's query 21).
   - *Breaking input* [measured] (200,000-row BioCLIP-2 sample, n = 768, K = 200, G = 12, `diag_groups.py`; costs under
     the floor's idealised level model, not the built code's bytes). With build seed 1 the grouping holds a group of 2
     cells and 617 fit rows, fewer than n, whose pooled covariance is singular and floored. The 208 held-out rows of that group need
     200 B at w* = 0.06, against a mean of 36 B, which by itself adds about 0.7 B to the mean. Build seed 2 made two
     groups of one cell each, with 1 and 3 fit rows. Over groups of at least 3n fit rows, the seed spread of the coding
     score falls from 1.08 B to about 0.6 B. The defect costs bytes and not soundness, because every bound of this
     chapter holds for any basis (§1.3, As built).
   - *Repair proposed.* `RESULTS.md` proposes none for the build. Its experiments B and C hold a floor of 3n = 2,304
     fit rows a group, B by refusing moves out of a smaller group and C by reverting them; the editor's reading is that
     such a floor in `fit.py` would be one repair.
   - *What would settle it on a binary.* The source names nothing. The editor's reading is that the group sizes of the
     1M index's fit show whether any group there has fewer than n rows.
   - *At 041729cf3: changed, not repaired.* Commit 037653e, which 8c0b316f9 does not contain, changed the default
     (`by-n`) group count to G = round(N/(0.5·n²)), clamped to [1, K] (`groups_for`, `crates/liminal/tools/rules.py`
     lines 16–23; `Groups::ByN` and GROUP_KAPPA = 0.5, `crates/liminal/src/fit.rs` lines 30 and 50). That is about
     0.5·n² rows a group on average, 294,912 at n = 768, so a 1M index gets 3 groups, against 64 under the earlier
     rule, and the experiment's 200,000-row sample 1, against its G = 12. The earlier rule survives only as `by-k8`, with at most
     K/8 groups, or a fixed G. Groups are still found by k-means on the unit centre directions with no floor on their
     size (`crates/liminal/tools/fit.py` lines 229–230), and no floor of 3n fit rows was added. So the case measured is
     no longer the default, but a group with fewer than n rows remains possible whenever G ≥ 2 and k-means leaves a
     group small. The 1M index described in chapter 0 (G = 64) was built under the earlier rule.

A further precondition that the code at 8c0b316f9 did not assert, the largest decoded coordinate value behind e_fl,
is recorded in §1.2's As built; the kernel referee did not list it as a finding. At 041729cf3 the build asserts it
below DECODED_MAX = 3.5 (`crates/liminal/src/v2/mod.rs` lines 270 and 297; commit a99c883). With own tables e_fl alone
covers the weights only up to 3.003, so the comment that justifies e_fl by that limit overstates its reach; the
certificate is sound all the same, and the shipped tables decode to at most 2.778 (§1.2, "With own tables"). The
soundness track also names conditions of its proofs that the code does not assert, C4, C5, C7, C8 and C9 (§1.2 and
§1.6, As built); they are not listed as defects, because no built index is known to violate them, and they are listed with
the code changes that would secure them in `design/roadmap.md` (Editor's query 29).

### 1.10 Prior work

The attributions are those of `theory/related-work.md`, whose bibliography records how each source was checked. A source the
survey read in full is tagged [cited]; one known from an abstract, a summary or a citation only is tagged
[cited, unchecked].

| Component | Prior work | Tag |
|---|---|---|
| Progressive refinement of compressed approximations with guaranteed bounds, then full reads | VA-file [1], IQ-tree [3], BOND [4], LEMP [6], ANSMET [8], PDX [9], Panorama [10] | [cited] |
| The same | VA+-file [2], FEXIPRO [7] | [cited, unchecked] |
| A stored remainder norm with Cauchy–Schwarz | LEMP's INCR [6], Panorama [10] | [cited] |
| The same | L2AP [19] | [cited, unchecked] |
| Stored scalars counted as cost | Extended RaBitQ [13] | [cited] |
| Fitting a code to a query distribution unlike the data | QUIP [31], LeanVec [32], RoarGraph [33]; ScaNN's anisotropic loss [30] uses no query sample | [cited] |
| Clusters, residuals against the centres, 4-bit codes scored from 16-entry tables, rescoring; with no bound per item | ScaNN [30], SOAR [53], SPANN [54], SPFresh [55] | [cited, unchecked] |
| The sorted range on a key relative to a reference point | iDistance [34] | [cited] |
| Covering-radius pruning of clusters | M-tree [35], the list of clusters [36]; cosine form, Schubert [38] | [cited] |
| The same, origin | Fukunaga and Narendra [37] | [cited, unchecked] |
| Per-cluster minimum and maximum against split points | GNAT's range tables [39]; pivots, LAESA [40]; inverted-file use, Tribase [41] | [cited] |
| The same, recent inverted-file variants | TRIM [42], CLIP [43] | [cited, unchecked] |

The numbers refer to the bibliography of `theory/related-work.md`. The survey judged the following parts new or partly
new: the weighting of a stored norm by query offsets applied to the quantisation error of every prefix of a nested code,
with outward-rounded log-grid scalars charged in the rate; a mixture of corpus rows and expected OOD queries (text
prompts) in the fit of the allocation and certificate weights of an exact method; and, as "possibly new and small", the
concave-above, convex-below lemma behind Lemma 1.7.4. It found no single prior scheme carrying deterministic
certificates in its first levels and randomised ones after. The Lloyd–Max quantiser of §1.5 and the matrix geometric
mean of §1.3 are used in the sources without a citation.

### Open

- *Unrefereed proofs.* Propositions 1.3.1, 1.8.2 and 1.8.3 are short proofs that no referee has checked
  (`research/groupings/REPORT.md` §5 says the same of Propositions 1–3), and chapter 2's Propositions 2.5.2 and 2.5.3, the
  same results, share this status. The restatements of §1.7 (Proposition 1.7.1, Lemmas 1.7.2, 1.7.3 and 1.7.4,
  Proposition 1.7.5) are the range referee's own and await a referee; that referee found the earlier, exact-key form of
  Lemma 1.7.4 (Lemma 4.4.1 of chapter 4 in its annulus case) correct. In §1.2, Theorem A and the bound r_max ≥ ‖r‖ are
  the soundness track's restatements after its referee and await a second reader.
- *The kernel as built.* Theorem 1.6.4, Lemma 1.6.3 (iii) and Propositions 1.6.7 and 1.6.8 are the kernel referee's
  own proofs, with float constants counted by hand, and await a referee; Lemma 1.6.2 and Lemma 1.6.3 (i), (ii) are
  refereed since 24 November 2026. The count after Lemma 1.6.1 and the integer decisions against the score are the
  soundness track's restatements after its referee, and await a second reader. The extension of Proposition 1.6.7 from
  64 to 127 units is a sketch whose ranges no source writes (Editor's query 20).
- *The floating-point allowances.* Theorem A proves the allowances of the f32 certificate (e_fl, `edet`, `fl` and the
  constant 4·10⁻⁶) under C1–C8; it is the soundness track's restatement after its referee, its extension to queries
  whose f16 values reach 2 before scaling has no check, and it awaits a second reader. The conditions the code does not
  assert are C4 (the sum of field maxima), C5 (row norms), C7 (no overflow) and C8 (the dust, which grows with |α|),
  with C9 (fields straddle zero) on the integer path with own tables; `design/roadmap.md` holds the code changes that
  would secure C4, C5, C8 and C9, and none for C7 (Editor's query 29). The constant of the dust's encoder term is
  disputed between the track and its referee (Editor's query 30). The rounding counts under the roots of the cut and the
  range, and the bound on the f32 evaluation of m·r behind DA, are proved (§1.9, defects 2 and 5).
- *The full-vector step.* The bound is proved for both kernels, on AVX-512 under hypothesis (R), that the hardware
  reduction has depth 4, which nobody has checked (Editor's query 28); the extension to `dot_f16_x4`, which makes most
  full-vector decisions, awaits a second reader.
- *The two-norm bound* of Proposition 1.2.5 needs a written proof.
- *Defects.* Of the eight defects of §1.9, all open at commit 8c0b316f9, six are repaired at 041729cf3; defect 7
  (e_inv) is open, and analysed: the missing rounding is bounded by e_z and is covered by the fixed term under C8, not
  proved covered by `NuCut`'s margin; defect 8 (small groups) has changed with the grouping rule and has no floor.
- *The ν-sort* of Proposition 1.7.5 has not been run natively. It would remove the support table, whose size and anchor
  ratio at 10⁹ rows are unresolved (`research/design-review/REPORT.md` §1.3), and the atomic widening of the table on
  insert.
- *Zero-bit slack.* Two measures of the dual basis's zero-bit slack disagree (for OOD queries (text prompts) with the
  data-only fit, 0.232 → 0.228 for the plain ball in `research/dual-basis-prototype/REPORT.md` §6 against
  0.250 → 0.213 for the block bound in `research/groupings/REPORT.md` §3.3) and have not been reconciled.
- *The fit.* One Σ_Q serves every group and one ridge value was tried (`research/groupings/REPORT.md` §5,
  `research/dual-basis-prototype/REPORT.md` caveats). The evidence on OOD queries for the mixed fit is optimistic,
  because test and training prompts came from the same templates (`research/design-review/REPORT.md` §1.6).
- *The floors.* No floor is proved for the real data (§1.5). The deterministic code's remaining gap to the
  rate–distortion bound (1.13–1.46 per coordinate, 1.1–1.25 against entropy coding at deep levels) is untouched;
  lattice and trellis codes are not built, and entropy coding in randomised blocks (about 3% on text) is not
  table-decodable.
- *Chosen summaries.* Proposition 1.8.3 does not cover summaries chosen from bits already read, and it is numerically
  weak on this data.
- *Other similarities.* The sorted-range lemma does not transfer to non-unit vectors or to L2 distance, where the bound
  on the part of x orthogonal to m̂ changes (`research/design-studies/surge/stage2-design.txt` §1.8(b)); the fixed-point
  definition of similarity on stored integers asked for in `research/design-review/REPORT.md` §1.10 is covered for unit
  f16 rows only through x₂.
- *Prior art for the metric.* The program's librarian has searched it. Proposition 1.3.1 is Theorem 2 of Bhatia, Jain
  and Lim (§1.3, [cited]; `program/floors/referee/referee-extensions.md`, B1), and no search, quantisation or sketching
  paper was found that uses the metric (`program/library/theory.md`, item 2; [cited, unchecked]; chapter 7 §7.4).

### Editor's queries

1. `design/system.md` §2.1 says the dual pair is what `research/groupings/REPORT.md` §2.4 "derives as minimising the expected width of the
   bound". Proposition 1.3.1 minimises E‖Δ‖²_M·E‖r‖²_{M⁻¹}, which bounds the squared mean width from above when Δ and r
   are independent (Corollary 1.3.2). The two objectives differ, and the wording in `design/system.md` should say which is meant.
2. Proposition 1.3.1 uses E‖Δ‖²_M = tr(MΣ_Q), which holds for the second-moment matrix of Δ or for a covariance of a
   mean-zero Δ. The sources call Σ_Q a covariance, and the built fit uses offsets Δ = q − (q·m̂)m̂ with no centring step
   mentioned (`research/dual-basis-prototype/REPORT.md` §1). This chapter states the result for second-moment matrices. The fit scripts
   compute exactly that: `research/groupings/scripts/sigmaq.py` and `research/dual-basis-prototype/tools/dual.py` accumulate DᵀD over the offsets and
   divide by their count, with no centring. The reports' word "covariance" should read "second-moment matrix".
3. `design/system.md` §2.2 gives the candidates at a 1% answer as 22% of rows for in-distribution queries and 95% for OOD
   queries. `research/dual-basis-prototype/REPORT.md` §3 and `research/groupings/REPORT.md` §3.1 give 47–48% for item queries and 94% for text at the same
   answer size, and `research/combined-design/REPORT.md` gives 46.9% and 90.3%. `design/system.md`'s 22% matches the item figure at the 0.1% answer
   in the other three sources (22.3, 22 and 23.2%), so it may be mislabelled by answer size. The builds, query sets or
   definitions (candidates of opened clusters against items touched) may also differ; the figures should be reconciled
   or their definitions stated.
4. `research/origins/DESIGN.md` §6 item 3 says the per-item code "sits 1.36–1.42× above the proved floor on Gaussian data", which is the
   referee's figure for agent 1's escape code on synthetic residuals. `research/per-item-code/REPORT.md` gives 1.60–1.86 times the proved
   floor for the code before its changes on real residuals and 1.42–1.66 after. These are different codes on different
   data, so the two ranges should not be compared as one quantity.
5. The refinement "e ⟂ code, so Δ can be replaced by its component orthogonal to the code" (`research/origins/FINDINGS.md` §4 item 5) is
   listed among free refinements in `research/design-studies/surge/ood/REPORT.txt` item 5. It holds for a code with a least-squares
   scale, as in the construction of `research/origins/FINDINGS.md` §4, and it does not hold as stated for the built tree code, whose scale
   comes from the key.
6. `design/system.md` §2.2 describes the decided rows as "certain matches above it and certain non-matches below",
   while Lemma 1.7.4 proves only that the undecided rows are contiguous.
   *Settled, 21 November 2026,* by `program/kernel/referee-range.md` (F2 and "Verdicts"). In rows and out rows can each
   lie at either end: in the referee's model the decided rows took every arrangement listed in §1.7's Status and
   sources, OuO, IuI and IuO among them [model]. The description in `design/system.md` §2.2 is wrong in general;
   that file is unchanged. The referee's rule for the annulus bound alone is given after Lemma 1.7.4
   [sketch: gap named]. The editor's step for it, which no referee has read: at a = ±R the root vanishes, so
   U = L = ‖q‖R cos ϑ at the high end and ‖q‖R cos(π − ϑ) at the low end; comparing with t = ‖q‖R cos ϑ_t gives both
   rules for |t| ≤ ‖q‖R.
7. The referee's absolute slack for the f32 thresholds includes |α·m·r|; does `int_thresholds`
   (`crates/liminal/src/v2/kern.rs`) cover it, with |h_fix| in its scale where the referee writes |ψ·h_fix|?
   *Settled, 21 November 2026,* by `program/kernel/referee-kernel.md` §3b. The f64 slack, with 2⁻⁴⁶ in place of 2⁻²²,
   is argued in Lemma 1.6.2 ([proved, unrefereed], first order in the rounding unit; Editor's query 19; proved to every
   order and refereed since 24 November 2026), and |h_fix|
   in place of |ψ·h_fix| is covered for any dial, because ψ_max·h_fix ≤ |t| + |c_out| + |q·m|.
8. Proposition 1.2.5 and the coordinate facts after Proposition 1.3.1 contain steps written out by the editor: the
   enclosing-ellipsoid argument for the former and the substitution checks for the latter. The sources assert both
   without these steps, and the tags were kept at the sources' level.
9. `research/design-studies/surge/integer-kernel.txt` names its main result "Theorem D", which collides with Theorem D (instance
   optimality) of the consolidated proofs; it is Theorem 1.6.4 here.
10. `research/origins/DESIGN.md` §2 describes a 1-byte error norm per level and a level-0 norm byte; `design/system.md` and `research/per-item-code/REPORT.md`
    describe a 4-bit norm code per level and no level-0 norm. This chapter follows `design/system.md`, which follows the code.
    *Note, 21 November 2026:* the kernel referee's reading of the code (`program/kernel/referee-kernel.md` §1 and §4:
    margins for norm codes c_ν < 15, with code 15 the escape) agrees with `design/system.md`. The point about `research/origins/DESIGN.md`
    stands.
11. Proposition 1.1.3(a) is refereed for α = q·m/‖m‖² in the randomised setting of `research/design-studies/surge/level0/REPORT.txt`. The
    index computes a different α, a least-squares coefficient in the weighted coordinates, which Lemma 1.1.1 makes sound at
    the deterministic levels. Whether one α per (query, cluster) is used consistently at every randomised level, as
    chapter 3's union bound needs, is outside this chapter's sources and should be checked there (Lemma 3.2.1 and
    Theorem 3.6.2 (i) state the condition that α be fixed independently of ω).
12. `research/dual-basis-prototype/REPORT.md` §6 says `research/groupings/REPORT.md` reports a cut "0.250 to 0.190 for text". That pair compares the
    PCA basis with the mixed fit (`research/groupings/tables/bases.txt`), while `research/dual-basis-prototype/REPORT.md`'s own 0.232 → 0.228 is for the data-only
    fit; the like-for-like block figure is 0.250 → 0.213. The two measures still differ (plain ball against block-by-block
    bound, quantised against exact coordinates), but part of the apparent disagreement was a mismatched comparison.
13. Proposition 1.7.5 is stated in the stored-basis quantities that `NuCut` uses, because the exact-coordinate form
    of `research/groupings/REPORT.md` §3.3 omits the basis rounding that Lemma 1.2.2 requires; no source wrote the
    proof out.
    *Settled, 21 November 2026,* by `program/kernel/referee-range.md` ("Verdicts" and "The statements and proofs as
    they should stand"): the statement and proof are correct, basis term included. The restatement in §1.7 adds the
    best of several values of α and the claim that at most one prefix is non-empty, and stays [proved, unrefereed].
    Two points remain against the code: e_inv ≥ ‖ε‖/‖r‖ is not established as a bound (§1.9, defect 7), and every wrong
    decision in the referee's model of `NuCut` came from the key clamp (defect 1).
14. The built kernel (comment at `crates/liminal/src/v2/kern.rs` lines 386–404, and `q.rs` where `int_thresholds` is
    called) departs from the design of `research/design-studies/surge/integer-kernel.txt` §1.3: it uses the signed
    remainder (−B_ℓ in the IN margin, +B_ℓ in the OUT margin) and applies the dial to the OUT side only. Is it sound?
    *Settled, 21 November 2026,* by `program/kernel/referee-kernel.md` §2 and §6: both changes are sound by the
    theorem's own argument, and Theorem 1.6.4 is now stated as built ([proved, unrefereed]). The other differences are
    in §1.6's As built.
15. The earlier text of §1.7 said the support table stores lo_c and hi_c "in 2 bytes each". The referee of the cluster
    cut found them stored as f32 on a 2⁻¹⁵ grid, 4 bytes a value in memory (`referee-range.md` F8). Neither report says
    how they are stored on disk, and the chapter named no source for the 2-byte figure. `design/system.md` §2.1 and the
    on-disk format should be checked, because the size of the table at 10⁹ rows is one of the open questions of §1.7.
16. Lemma 1.6.3 (ii) is argued in `referee-kernel.md` §3c only for B_ℓ < 0, which the report calls the usual case. For
    B_ℓ ≥ 0 the quotient (X + δ − B)/σ can cancel as Rout's can, and the report gives no argument; its attack found Rin
    short of the exact quotient in 0 cases [model]. The editor's reading is that the slack of δ_ℓ used for Rout would
    cover the same shortfall, but no source writes that step, so Theorem 1.6.4 takes the IN margin inequality as a
    hypothesis. The proof of (i) also needs δ°_ℓ, δ_ℓ less its two factors of 1 + 10⁻⁶, still to bound the error in
    (1). The report says only that σ·Rout ≥ B_ℓ + δ°_ℓ + ψ_ℓX "still holds", and its §3d uses part of the same factors
    to cover the `as f32` rounding of each error bound, so the step is not written; Theorem 1.6.4 takes it as a
    hypothesis too. The proof's "on at least 8 units" is not needed as such: n units give δ_ℓ a slack of about n·10⁻⁶
    steps, and the shortfall of 2·10⁻¹⁰ steps does not grow with n, so one unit suffices by three orders of magnitude
    (and `Part::pack` asserts a multiple of 4 units). The open point is that the same slack is also spent on the
    `as f32` rounding.
    *Settled, 24 November 2026,* by `program/soundness-det/CLAIMS.md`, Lemmas B2 and B3, found correct by that track's
    referee (`referee/referee-1.md`): Lemma 1.6.3 (ii) holds for B_ℓ of either sign with a loss of 1.0002ū|B_ℓ|
    [proved, refereed]; and δ°_ℓ is at least the count's bound need_ℓ, although its grid term is 3·10⁻⁸ of a step short
    per unit after the f32 casts, because the float term covers the shortfall (§1.6, the slack after Lemma 1.6.1,
    [proved, refereed]). That δ°_ℓ then bounds (1) rests on the count, restated after the report, and is [proved,
    unrefereed]. Theorem 1.6.4 no longer takes either step as a hypothesis.
17. The referee of the cluster cut read Lemmas 1.1.1 and 1.1.2, the earlier statement of Proposition 1.7.1 and the earlier,
    exact-key Lemma 1.7.4 (now part (d) of Lemma 1.7.4) and found no error in any of them ("Verdicts"). Their tags were not
    raised in this transcription, because the referee's attack was aimed at the code and its own restatements replace
    the earlier statements. Whether these statements, and Lemma 4.4.1 of chapter 4 (the annulus case), now enter as
    [proved, refereed] is for the PI to decide.
18. Other chapters still describe the kernel's allowances and departures as unargued: `07-open-problems.md` (the
    entries on the floating-point allowances, the f64 threshold slack, "the built kernel's departures from the refereed
    design" and the unrefereed Lemma 1.7.4) and chapter 4's Lemma 4.4.1. The kernel referee's report now argues the f64
    slack, the margins, the tables and the departures (§1.6, [proved, unrefereed]), and the range referee's report
    covers Lemma 1.7.4. Those entries should be revised by their chapters' editor; this transcription did not touch them.
19. Lemma 1.6.2's proof is first order in the rounding unit ū, as `referee-kernel.md` §3b writes it ("(first
    order)"). The report claims a factor of about 14 to spare and writes no second-order terms. The float constants of
    the built tables (after Lemma 1.6.1) and of Proposition 1.6.8 are likewise the referee's count by hand. Proposition
    1.6.8 also uses a per-unit magnitude mag_u, which the report does not define beyond comparing 4·2⁻²⁴·mag_u with
    0.5·2⁻²⁴·(|α|σ_m·θ^m_max + max|v|)/σ; that it is a bound in steps is the editor's reading of that comparison.
    *Settled in part, 24 November 2026.* For Lemma 1.6.2: `program/soundness-det/CLAIMS.md`, Lemma B4, keeps every
    order, its referee found it correct, and the constants of the first-order proof stand (Lemma 1.6.2 is now [proved,
    refereed]). For the tables: Lemma A3 there gives 11 units with own tables, where the kernel referee counted 9, and
    writes the combined path's count with mag_u as the code computes it (`crates/liminal/src/v2/kern.rs` line 1024),
    which confirms the editor's reading of mag_u; the referee read the combined count for structure only, and its
    constants beyond the leading terms rest on the track's numerical check. Proposition 1.6.8 stays the kernel
    referee's proof.
20. Proposition 1.6.7 is stated for at most 64 units, because `referee-kernel.md` §3a writes its proof with the ranges
    for 64 (g ∈ [−510, 16,320] or [−255, 16,575], g >> 8 ∈ [−2, 64], a saturated-low word at most −32,704). The same
    report's verdict, and its attack at 127 units [model], put the limit at 127 units, and the code's own comment
    (`crates/liminal/src/v2/kern.rs` lines 391 and 398–404) gives the 64-unit ranges. The ranges for U ≤ 127 after the
    proposition are the editor's and are tagged [sketch: gap named]. A referee should read them, or the report should
    write them.
21. Defect 8's account of the grouping rule is taken from the partition track's reading of `crates/liminal/tools/fit.py`
    (`program/partition/NOTEBOOK.md`) and from `RESULTS.md`. Neither gives line numbers for `fit.py` or
    `crates/liminal/tools/rules.py`, nor the size of the eigenvalue floor in the build's fit (the experiment's own model floors
    at 10⁻¹² of the largest, `EXPERIMENT-SPEC.md`), so this chapter gives neither.
22. The *As built* blocks and §1.9 described the code at commit 8c0b316f9, which both kernel-track referees read, and a
    reviewer found the code at the branch head changed (a wider DA, a per-cluster key-clamp excess, an asserted largest
    decoded value). *Settled, 24 November 2026.* The editor read the code at 041729cf3 (its `crates/` tree last changed
    at 01cb27929) for everything the As-built blocks of §§1.1, 1.2, 1.6 and 1.7, §1.9 and the defects cite, and the
    history from 8c0b316f9 (`git log 8c0b316f9..041729cf3 -- crates rust`), in which the repairs are the merge a351f13
    of 21 November 2026. The blocks now describe 041729cf3 with its line numbers, and keep 8c0b316f9's behaviour only
    where a referee's finding rests on it. Defects 1–6 are repaired, defect 7 is open and defect 8 has changed (§1.9,
    with the commit and evidence for each). The kernel's arithmetic analysed in §1.6 is unchanged; only the unit-count
    guard and the dial's source changed (§1.6, As built). 1.2.3's three conditions are now asserted or covered (§1.2,
    As built). Two points are carried to queries 26 and 27. Not determined: the end-to-end tests of the repairs were
    not run, for want of the uncommitted test arrays, and the rounding counts behind the repairs of defects 2 and 5 are
    code comments, not written proofs (proved since 24 November 2026, §1.9).
23. Proposition 1.3.1 needs Σ_Q positive definite for Σ_Q^(−½) to exist, and Σ_R non-singular for the minimiser M to
    be positive definite. Neither the source nor the statement says so; the fit's ridge makes Σ_Q positive definite in
    the build.
24. Lemma 1.6.1 asks for B_ℓ = Σ b_u, while the built B_ℓ is rounded to f32 per part. The cast costs 0.5 units of
    2⁻²⁴·Σ|w|·max|E| within the 48 allowed on the path with own tables, and 4·2⁻²⁴·|off| on the combined path
    (`referee-kernel.md` §1, §3d), so the code's δ_ℓ covers it, but the hypothesis as stated asks for the exact sum.
    The one-line repair: require δ_ℓ ≥ Σ δ_u + |B_ℓ − Σ b_u| and apply the triangle inequality.
    *Settled, 24 November 2026,* by `program/soundness-det/CLAIMS.md`, Lemma B1: the per-part bound is proved for
    σ·S + (the f32 offset), so (1) holds with the built B_ℓ, given the straddle condition C9 on the path with own
    tables (§1.6, the count after Lemma 1.6.1, [proved, unrefereed]).
25. Folded into query 16.
26. 1.2.3 states h_fix = |α|·‖m‖·DA + e_inv·(‖q‖ + |α|·‖m‖)·r_max + 4·10⁻⁶ and cites `q.rs` line 574, which is the
    code at 8c0b316f9, where DA = 0.5/32767 + 10⁻⁷. At 041729cf3 the fixed term is |α|·‖m‖·(DA + ξ_c) + e_inv·(‖q‖ +
    |α|·‖m‖)·r_max + 4·10⁻⁶ (`crates/liminal/src/v2/q.rs` line 792), with ξ_c the cluster's key-clamp excess and
    DA = 0.5/32767 + 5·10⁻⁷ (§1.1, As built). With ξ_c the key's share is a bound for every row, which with DA alone it
    was not (§1.9, defect 1), and the f32 evaluation of m·r needs no limit on |α|·‖m‖ (defect 5). So the statement's "as
    built" form now reads differently from the build: read literally, with DA alone, it is the defective form. The
    statement and its tag are left as they were. Whether 1.2.3 should be restated with DA + ξ_c, and its gap
    re-examined now that its conditions on η, the decoded values and m·r are asserted or covered, is for the next
    referee.
    *Settled, 24 November 2026.* The soundness track proposed the restatement with DA + ξ_c and proved the f32 form
    (`program/soundness-det/PROPOSED-TEXT.md`, P1; `CLAIMS.md`, Theorem A). 1.2.3 is restated with DA + ξ_c, and
    Theorem A (§1.2) proves its allowances under C1–C8, [proved, unrefereed]. Its gap is re-examined and narrowed to the
    conditions the code does not assert, C4, C5, C7 and C8 (query 29), and it keeps [sketch: gap named]. e_inv ≤ 10⁻⁶
    and r_max ≥ ‖r‖, hypotheses of the track's first version, are not needed.
27. §1.6's conventions call ψ_ℓ "the caller's dial", and 1.2.3 says a caller may set it. At 041729cf3 the dial is held
    per (query, cluster), and approximate k-NN sets it from its level-width rule, to a value in [0, 1] (§1.6, As
    built). Theorem 1.6.4 is stated for any dial with ψ_ℓ ≤ ψ_max, so the integer decisions are still those the real
    bound at that dial implies, and an OUT at ψ_ℓ < 1 is a statistical exclusion, as the theorem says. What the
    level-width rule's exclusions guarantee is not this chapter's question (chapter 6). The wording "the caller's" is
    narrower than the build; the statements are unchanged.
28. *Hypothesis (R).* The full-vector bound on AVX-512 assumes that `_mm512_reduce_add_ps` adds its 16 lanes as a tree
    of depth at most 4 (§1.6, Full vectors). For `dot_f16_x4`, which makes the bulk full-vector decisions, the coded
    count has two rounding units to spare, so a lowering deeper than 6 would break the bound at every n; for `dot_f16`
    (R) matters only below n = 320. Neither the soundness track nor its referee read a binary or the toolchain's
    `stdarch` source; the referee recalls, unchecked, that it reduces by halves. The disassembly of `dot_f16_x4` in the
    AVX-512 build, or that source, would settle it (`design/roadmap.md`, "Soundness: code changes the proofs point
    to"). Until then the AVX-512 half of the full-vector bound is a proof under a named hypothesis.
29. *Conditions the code does not assert.* Theorem A (§1.2) and the integer decisions against the score (§1.6) hold
    under conditions the code does not assert: C4, v′_max ≤ 8.3, where `DetTab::new` asserts only v_max < 3.5; C5,
    every row of norm at most 41; C7, no f32 or f64 underflow or overflow, for which there is no evidence either way
    (the track's lemmas are stated without underflow, which moves a result by at most 2⁻¹⁴⁹ and is not written into
    them); C8, dust ≤ 3.9·10⁻⁶, which grows with |α|,
    and nothing bounds α; and C9, every deterministic field straddles zero (integer path with own tables). The
    referee's report covers only queries whose f16 values are below 2 before scaling; the dust's term for the others
    was written by the track after the report, from the referee's sketch, and no check exercises it. A sixth point is not a condition of the theorem: with own tables e_fl stands
    alone only for v_max ≤ 3.003, while the code's comment on `ewdet` cites 3.5 (§1.2, "With own tables"). For the
    shipped tables and the indexes on record each condition holds with room (v′_max = 2.778, row norms at most
    1 + 4.0·10⁻⁴, the dust below 10⁻⁸ for |α| of order 1). `design/roadmap.md`, "Soundness: code changes the proofs
    point to", lists a clamp on α, the straddle assertion, the comment on `ewdet`, the repair of defect 7, and an
    assertion of C4 and C5 at build ("Assert the two remaining size conditions of chapter 1's Theorem A"); it has no
    item for C7. Which of these
    to turn into assertions is the owner's decision; until then the gap of 1.2.3 stays named.
30. *The dust's encoder constant.* The soundness track and its referee disagree on the fourth term of the dust (§1.2):
    the track wrote 28.1·ū·η·‖(sig_c/d_ℓ,c)_c‖, counting two rounded products in the encoder's `s * sig * val`
    (`crates/liminal/src/v2/mod.rs` line 1712) and six roundings of the sum of up to seven fields; the referee writes
    24.6 (R5), counting one product. In the code s is the f32 item scale and sig[c] an f32 group scale, both widened to
    f64, so s·sig[c] is a product of two f32 values and exact in f64, and only the product with val[c] rounds. The
    chapter states 24.6, which the code supports. The difference changes only the dust: with 28.1 the dust is larger,
    so C8 asks more and Theorem A with it is also true. The track's `CLAIMS.md` and `PROPOSED-TEXT.md` now carry 24.6,
    with a note recording the correction (24 November 2026).
31. §1.2 carries Theorem A in outline; a section of its own with full proofs and numbered results is owed (placed after
    §1.6, with numbered lemmas, a table of the conditions and a concordance from the track's names; `program/STATE.md`,
    Owed).

### Symbols

The symbols of chapter 0 apply. This chapter adds the following, each defined where it is first used.

| Symbol | Meaning |
|---|---|
| m̂ | m/‖m‖, the direction of the cluster's stored centre |
| â, ã | the key x·m̂ of a row, and the value stored for it in 16 bits; rows are sorted by ã |
| DA | the key's error bound for an unclamped key: DA = 0.5/32767 + 5·10⁻⁷, half the key's quantum plus 5·10⁻⁷ (`crates/liminal/src/index.rs` line 6, at 041729cf3; 0.5/32767 + 10⁻⁷ at 8c0b316f9) |
| ξ_c (As built, §1.9 and the queries only) | cluster c's key-clamp excess, the largest max(0, \|x·m̂\| − 1) over its rows, rounded up; the index assumes \|ã − â\| ≤ DA + ξ_c (`Cl2::da`) |
| δ_â | the widening of the sorted range, which Lemma 1.7.4 needs to be at least \|ã − â\|; the index takes δ_â = DA + ξ_c + 10⁻⁹ (DA + 10⁻⁹ at 8c0b316f9; the referee of §1.7 writes δ, which chapter 0 keeps for a failure probability) |
| p̂, β | the anchor nearest the query, and β = q·p̂ as computed (Proposition 1.7.1 allows any number) |
| q_⊥, ρ_⊥ | q_⊥ = q − βp̂, and ρ_⊥ a number at least ‖q_⊥‖ (the cut's remainder norm of chapter 0) |
| v_m | v − (v·m̂)m̂ for any vector v, the part orthogonal to m̂ (so q_m and x_m below) |
| lo_c, hi_c | the stored extremes of p̂·x over cluster c, rounded outward |
| β̄_c, β̲_c (§1.7 only) | max(β·lo_c, β·hi_c) and min(β·lo_c, β·hi_c) |
| x₂, R | x₂ is a bound on ‖x‖² for every stored row (1 up to f16 rounding); R = √x₂ (§1.7 only) |
| a, U, L, a₀, a₁, a₂, b₀ (§1.7 only) | a is a key value in [−R, R]; U(a) = a₀ + a₁a + a₂√(R² − a²) and L(a) = b₀ + a₁a − a₂√(R² − a²) are an upper and a lower bound on q·x for a row with key a, and U₁, U₂, L₁, L₂ the two pairs of Lemma 1.7.2 (the referee writes c, p, r, c′ for a₀, a₁, a₂, b₀) |
| ϱ, φ (Lemma 1.7.3 only) | the polar form of a bound's coefficients |
| θ | the water level of the water-filling floor (§1.5); the angle with a = R cos θ (Lemma 1.7.3); θ_u(v) is a table entry (§1.6) |
| ϑ, ϑ_t (§1.7 only) | the angle of q to m̂, and arccos(t/(‖q‖√x₂)); the referee writes φ and ψ |
| ν_x, D_α, E_α, b_min, b_max (Proposition 1.7.5) | a row's stored bound on ‖z̃_x‖, a bound on ‖VᵀΔ‖, the basis-rounding term of the norm sort for a given α, and bounds on m·r over the cluster |
| ε_r (§1.9 only) | the absolute rounding error of a computed difference of squares before its square root |
| I_U, I_L, J_U, J_L, J⁺ (§1.7 only) | the key intervals of Lemma 1.7.4, the intervals the index computes in their place, and J⁺ the set of points within δ_â of an interval J |
| D, D_ℓ | the positive diagonal weights of a deterministic level ℓ |
| e, e_ℓ | the coding error a level leaves, e_ℓ = z̃/η − ẑ_ℓ |
| ν_ℓ | the stored, rounded-up value of ‖D_ℓ⁻¹e_ℓ‖ |
| w_ℓ, e_fl, h_fix | the unread part's bound ‖D_ℓΔ_V‖·ν_ℓ(c_ν)·(1 + 10⁻⁶), the allowance for rounding the weights to f32, and the fixed term of the half-width (1.2.3) |
| ε, e_inv, r_max | the basis error r − Vz̃ of Lemma 1.2.2, a bound on ‖ε‖/‖r‖, and the largest residual norm in the cluster |
| e_z | 2g_{n+2}·‖\|V\|\|X\|‖_F, with X the stored inverse of the basis and \|·\| entrywise: the bound on the rounding of z̃ that e_inv leaves out, ‖ε‖ ≤ (e_inv − 10⁻¹² + e_z)‖r‖ (§1.9, defect 7; the soundness track first wrote χ, which chapter 0 keeps for the hazard rate) |
| λ_i, Σλ, Q_i | the residual variance in coordinate i and its sum over the group's coordinates; the profile's mean square of Δ_V in coordinate i (§1.2, §1.4) |
| V, z̃, Δ_V | a group's stored basis (int8), the coordinates the encoder stores for r (z̃ ≈ V⁻¹r), and VᵀΔ, the query offset in those coordinates |
| ẑ_ℓ, c_ν | the approximation of z̃/η known after level ℓ, and a row's 4-bit norm code, the argument of ν_ℓ, w_ℓ, X_ℓ, Rin_ℓ and Rout_ℓ (the kernel referee writes n, which chapter 0 keeps for the dimension) |
| O, V°, Δ°, r″ (§1.3 only) | the orthogonal eigenvectors of B, the exact dual basis Σ_Q^(−½)OΓ^¼ (the stored V is its int8 rounding), V°ᵀΔ, and V°⁻¹r |
| η | the item scale derived from the key (the sources write s, which chapter 0 keeps for the score) |
| ŝ_ℓ(x) | the decoded partial score of x through level ℓ, a sum of table entries |
| ψ_ℓ, ψ_max | the caller's dial at level ℓ on the out side of the deterministic half-width (`Prep2::dial[ℓ]`), and its largest value over the deterministic levels; ψ is the design's single dial (§1.6). The kernel referee writes D_ℓ and D_max |
| σ | the integer kernel's table step (unsubscripted; chapter 6's σ_c does not appear here) |
| **c** | the message an encoder stores for one row, as in chapter 2 |
| N_g, B_s | the number of rows that share a summary and the summary's bits, as in chapter 2's Corollary 2.2.3 (the sources write M and S, which chapter 0 keeps for the metric and the answer set) |
| j (Proposition 1.8.2 only) | the label of the cell of a partition, as in chapter 2's Proposition 2.5.2 (the source writes ℓ, which this chapter keeps for a level) |
| φ_q, φ_x (Proposition 1.8.1 only) | the angles of q and x to a representative p, as in chapter 2's Lemma 2.5.1 |
| ν (Propositions 1.2.4, 1.2.5) | a stored value of ‖W⁻¹e‖ for weights W, as ν_ℓ is of ‖D_ℓ⁻¹e_ℓ‖ (the source writes s, which chapter 0 keeps for the score) |
| g(b), g_tree(b) | the distortion of a b-bit uniform or tree quantiser on a unit Gaussian (§1.2, §1.4); g in §1.6 is a word of the compare |
| g_k | kū/(1 − kū), the f64 rounding unit accumulated over k operations (§1.2, §1.9; the soundness track first wrote γ_k, which chapter 0 keeps for the eigenvalues); not the distortion g(b) |
| B (§1.3 only) | the matrix Σ_Q^½ Σ_R Σ_Q^½, as in `research/groupings/REPORT.md` §2.4; elsewhere B is a number of bits, as in chapter 0 |
| k | in Proposition 1.2.5 the free parameter of the two-norm bound, as in the sources; in Corollary 1.3.2 and Proposition 1.8.2 the dimension of a subspace, as in chapter 2; elsewhere the number of neighbours, as in chapter 0 |
| K_in, K_out, T_in, T_out, R_ℓ, R_cap, B_ℓ, Θ, U, h, d, g (§1.6 only) | the integer kernel's thresholds, the design's margin and its cap, the sum of table offsets, the accumulator, the unit count, the high-part width and the two words of its compare, as in `research/design-studies/surge/integer-kernel.txt`; they do not carry chapter 0's meanings there |
| θ_u(v), b_u, L_u(v), t_u(v) (§1.6 only) | unit u's stored 16-bit table entry for nibble value v, its offset, its ideal entry in real arithmetic on the f32 weights, and its computed f32 entry |
| Rin_ℓ(c_ν), Rout_ℓ(c_ν), X_ℓ(c_ν), up(·) (§1.6 only) | the built kernel's IN and OUT margins for norm code c_ν, the half-width they carry, and the outward rounding of a margin, as in `program/kernel/referee-kernel.md` §1 |
| Hs, Ls, TH, TL, RH, RL (§1.6 only) | the high and low words of the accumulator, of a threshold and of a margin |
| tol (§1.6 only) | the tolerance d of chapter 0 as the kernel receives it; d in §1.6 is a word of the compare |
| est, hh (§1.6 only) | the estimate q·m + α·m·r + η·ŝ_ℓ and the half-width η·X_ℓ(c_ν) + h_fix |
| δ_ℓ, δ°_ℓ, δ_u, mag_u (§1.6 only) | the bound on the error of a level's table sums (the sources write e_ℓ, which this chapter keeps for the coding error), δ_ℓ less its multiplicative slack, a bound on the error of unit u's table entries (Lemma 1.6.1), and the per-unit magnitude of Proposition 1.6.8 |
| ū, ρ_e | the f64 rounding unit 2⁻⁵³ (§1.2, §1.6, §1.9; the kernel report writes u, which §1.6 keeps as a unit's index), and a row's true weighted error norm at a level (§1.2, §1.6; the report writes ρ) |
| v_max, v′_max (§1.2, §1.6) | the largest magnitude a standardised deterministic coordinate decodes to at any level, and the largest sum over a coordinate's fields of each field's largest magnitude (the soundness track writes M and M′; M is the metric of §0.3) |
| E_c, v_c, sig_c, d_ℓ,c, dwa_ℓ, qv_c (§1.2; dwa_ℓ also §1.6) | z̃_c − η·sig_c·v_c = η·(e_ℓ)_c, the absolute coding error of coordinate c; the value coordinate c decodes to, (ẑ_ℓ)_c/sig_c; fl32(√λ_c); the f32 weight of D_ℓ in coordinate c; the f32 upper bound on ‖D_ℓΔ_V‖; and the f64 number the code holds for (Vᵀq)_c |
| δqv_c, δmv_c, sh (§1.2 only) | the errors of the f64 coordinates the code holds for Vᵀq and Vᵀm in coordinate c, and the query's entry scaling 2^(−sh) |
| dust (§1.2, §1.6, §1.9) | the sum of the absolute f64 roundings that grow with 1 + \|α\|, displayed before Theorem A; C8 asks dust ≤ 3.9·10⁻⁶ (the soundness track writes D, which this chapter keeps for the weights) |
| C1–C9 | the conditions of Theorem A (C1–C8, §1.2) and the straddle condition on the tables (C9, §1.6); C4, C5, C7, C8 and C9 are not asserted by the code. The soundness track writes H1, H2, H3a, H3b, H4, H7, H8, (S) and H4b |
| est*, G, N₁–N₆ (Theorem A's proof only) | the computed centre of the interval in exact arithmetic on the code's numbers, the computed half-width, and the six error terms |
| δ_a (§1.2, §1.9 only) | the error of the key â as computed in f64, at most (1.5n + 3)ū·‖x‖ |
| Sa_u, Sa_p (§1.2, §1.6) | Σ\|w\|·max\|E\| over the fields of one unit u, and over a part p |
| s, e_v, h₁, h₄, h′, (R) (§1.6, full vectors only) | the f32 score of a full vector, the coded bound `full_err_qn`, the operation counts of `dot_f16` and `dot_f16_x4` and the count of the kernel used, and the hypothesis on the depth of the AVX-512 reduction; h₁ and h₄ are not the high-part width h of the compare |
| THETA_MAX, TMIN, TMAX, RIN_MIN, ROUT_MIN, RSENT, IHMAX (§1.6 only) | the kernel's range constants in `crates/liminal/src/v2/kern.rs` lines 406–412 |
| w_q, w_m, σ_m, n_p (§1.6 only) | a group's query weights, a cluster's centre weights, the step of the stored centre tables, and the number of units in a part |

### Concordance

The chapter was reordered and renumbered on 24 November 2026. Files written before then, among them the referee reports,
notebooks and log under `program/`, use the old numbers. Editor's queries and the defects of §1.9 keep their
numbers. Old Proposition 1.7 moved from the old §1.2 to the start of the new §1.8.

The Content column gives the old titles.

| Old | New | Content |
|---|---|---|
| §1.1 | §1.1 | The decomposition of the score |
| Lemma 1.1 | Lemma 1.1.1 | the Δ decomposition |
| Lemma 1.2 | Lemma 1.1.2 | the key gives m·r and ‖r‖ |
| Proposition 1.3 | Proposition 1.1.3 | the centre correction |
| §1.3 | §1.2 | Weighted Cauchy–Schwarz with a stored norm |
| Proposition 1.8 | Proposition 1.2.1 | weighted Cauchy–Schwarz |
| Lemma 1.9 | Lemma 1.2.2 | a quantised basis |
| 1.10 | 1.2.3 | the certificate as built |
| Proposition 1.11 | Proposition 1.2.4 | one stored norm fixes the weights |
| Proposition 1.12 | Proposition 1.2.5 | two stored norms |
| §1.4 | §1.3 | The best norm: the dual basis |
| Proposition 1.13 | Proposition 1.3.1 | the best norm for a representative bound |
| Corollary 1.14 | Corollary 1.3.2 | the zero-bit ball against the floor |
| §1.6 | §1.4 | The codes as built |
| §1.7 | §1.5 | How far the codes are from optimal |
| §1.8 | §1.6 | Soundness of rounding in the integer kernel |
| Lemma 1.18 | Lemma 1.6.1 | the accumulators |
| Lemma 1.18a | Lemma 1.6.2 | the thresholds in f64 |
| Lemma 1.18b | Lemma 1.6.3 | the margins in f64 |
| Theorem 1.19 | Theorem 1.6.4 | integer decisions are implied by the real bound |
| Lemma 1.20 | Lemma 1.6.5 | the two-word compare |
| 1.21 | 1.6.6 | saturation (the design) [refuted] |
| Proposition 1.21′ | Proposition 1.6.7 | saturation as built |
| Proposition 1.22 | Proposition 1.6.8 | centre tables as built |
| §1.2 | §1.7 | The cluster cut and the sorted range |
| Proposition 1.4 | Proposition 1.7.1 | the cluster cut |
| Lemma 1.5a | Lemma 1.7.2 | two bounds from the key |
| Lemma 1.5b | Lemma 1.7.3 | the shape of the bounds |
| Lemma 1.5 | Lemma 1.7.4 | one contiguous undecided range, for the stored key |
| Proposition 1.6 | Proposition 1.7.5 | sorting by the residual's norm |
| §1.5 | §1.8 | What a grouping and a group summary can buy; it now also holds old Proposition 1.7 |
| Proposition 1.7 | Proposition 1.8.1 | one representative |
| Proposition 1.15 | Proposition 1.8.2 | a grouping is worth at most log₂K bits per item |
| Proposition 1.16 | Proposition 1.8.3 | summaries the query chooses |
| Remark 1.17 | Remark 1.8.4 | why cluster extremes are the wrong target |
| §1.8a | §1.9 | Open defects of the build; the defects keep their numbers 1–8 |
| §1.9 | §1.10 | Prior work |
