# 0. Setting and notation

This chapter states the problem, sketches the index the other chapters analyse, and fixes one meaning for each symbol
used across chapters. The sources use the same letter for different things, so §0.8 lists the letters whose meaning
depends on the chapter.

## 0.1 The problem

- **Corpus.** N unit vectors in ℝⁿ, called **rows** (the sources also say **items**). n is the dimension; never write
  d for it.
- **Query.** A unit vector q, a threshold t, and a tolerance d ≥ 0 (d is never subscripted).
- **Score.** s(x) = q·x. A query may carry a filter. The rows it admits are **visible**, and with no filter every row
  is visible.
- **Answers.** The exact answer is S(t) = {x visible : s(x) ≥ t}. The k-nearest-neighbour answer is the k visible rows
  of largest score; τ_k is the true k-th best score, and t̂ the running k-th best during a search.
- **Guarantee.** The returned set R satisfies Pr_ω[S(t) ⊆ R ⊆ S(t − d)] ≥ 1 − ε. In words, R contains every visible
  row scoring at least t, and no row scoring below t − d. ω is the random seed the build draws (for the rotations of
  ⟪chapter 3⟫), and the probability is over ω alone, for a fixed corpus and query.

**Two kinds of query.** A query is **in-distribution** if it is drawn from the same distribution as the rows, and
**out-of-distribution (OOD)** if it is not. OOD queries are where the bounds are widest and the index reads most. In the
experiments, in-distribution queries are embeddings from the same collection as the rows ("item queries" in the
sources). In some experiments they are rows left in the corpus, so each query matches itself at cosine 1; in others they
are held out of it. Measurements say which, as "item queries (in the corpus)" or "item queries (held out)", or "item
queries" where the source does not say. The OOD queries are embeddings of species prompts searched against image
embeddings ("text queries" in the sources), so all the evidence on OOD queries comes from one kind of OOD: the gap
between text and image embeddings. The chapters speak of in-distribution and OOD queries in their arguments, and name
the query set in their measurements.

## 0.2 The index in outline

The chapters analyse one design, built in `crates/liminal` and described in `design/system.md`. The example used
throughout is 1M BioCLIP-2 image embeddings with n = 768, K = 999 clusters and G = 64 groups.

**What is stored.**

- **Clusters.** The rows are partitioned into K clusters by k-means. Each cluster has a centre m, stored at 8 bits per
  dimension, and each row is written x = m + r, with r its **residual**.
- **Groups.** The clusters are grouped into G groups. Each group has its own basis, in which its residuals are coded
  (chapter 1, §1.3).
- **The support table.** For each cluster and each of a set of **anchor** directions, the build stores the least and
  greatest value of the anchor's dot product with the cluster's rows.
- **Per row**, in the order a query reads it (figure 0.1):
  - the **key** â = x·m̂, the row's component along its centre's direction m̂ = m/‖m‖, in 16 bits;
  - six **deterministic levels**, ending at 4, 8, 12, 16, 24 and 32 bytes. They code r ever more finely, and each also
    stores a 4-bit bound on the error it leaves (chapter 1);
  - four **randomised levels**, ending at 56, 96, 160 and 256 bytes. They code what the deterministic levels leave,
    after a random rotation drawn from ω, together with a few stored scalars (⟪chapter 3⟫);
  - the full vector in f16, read only for rows still undecided at the end.

![Figure 0.1: what a row stores, in the order a query reads it (not to scale)](fig/0-row-layout.svg)

**What a query does.** For each cluster, the query first tries to decide the whole cluster, and then each end of it,
from the support table and the keys, without reading any row's code (chapter 1, Part II). It then reads the
undecided rows level by level, stopping for each row as soon as an interval for its score clears t on one side.
Chapter 1, Part I covers the deterministic levels and ⟪chapter 3⟫ the randomised ones. ⟪Chapter 4⟫ covers what a query
must read, ⟪chapter 5⟫ the approximate mode, which stops earlier, and ⟪chapter 2⟫ the lower bounds every such scheme
obeys.

## 0.3 Clusters, residuals, offsets

- K clusters, G groups of clusters. Cluster c has centre m_c (m when the cluster is fixed), n_c rows and residual
  covariance Σ_c.
- The **offset** is Δ = q − αm, with α the centre correction (α = 1 in the floors chapter). Then
  s(x) = q·m + α·m·r + Δ·r, and only Δ·r is uncertain once the key is read (chapter 1, §1.1).
- Σ_R is the second-moment matrix of r over a group's rows, and Σ_Q that of Δ over the queries. The sources call both
  covariances (chapter 1, Editor's query 2).
- γ₁ ≥ γ₂ ≥ … ≥ γₙ are the eigenvalues of Σ_Q^½ Σ_R Σ_Q^½.
- M = Σ_Q⁻¹ # Σ_R = Σ_Q^(−½)(Σ_Q^½ Σ_R Σ_Q^½)^½ Σ_Q^(−½) is the metric of the dual basis.
- F = Σᵢ √γᵢ. n_eff = F² / Σᵢ γᵢ.

## 0.4 Certificates

- A **certificate** is an interval for Δ·r, of half-width h, computed from what has been read. It is **sound** if the
  interval always contains Δ·r. It is **δ-valid** if, on the side that could lead to a wrong decision, it fails with
  probability at most δ over ω.
- h_A(y) = sup over a ∈ A of y·a is the support function of a set A (always subscripted by the set).
- A deterministic level's certificate is |Δ_V·e| ≤ ‖DΔ_V‖·‖D⁻¹e‖, with Δ_V the offset in the group's coordinates, e the
  coding error and D the level's weights (chapter 1, §1.2).
- B is a number of bits, H(·) an entropy in nats.

## 0.5 Randomised levels

- L randomised levels, indexed ℓ. Block j has n_j positions and d_j = n_j − 1 degrees of freedom (always subscripted;
  the sources also write m_b).
- y_j is the row's block, R_j its Haar rotation, φ_j the angle between the code and R_j y_j, A_j = ‖y_j‖ tan φ_j the
  stored error scale, a_j = A_j ‖Δ_j‖.
- sd² = Σ_j a_j² / d_j. U_j is one coordinate of a uniform unit vector in ℝ^(d_j).
- T(a; x) = Pr[Σ_j a_j U_j ≥ x]. H_δ(a) is the x with T(a; x) = δ. c* is the largest H_δ(a)/sd over all block shares.
- ε is the failure probability of a whole answer and δ (bare) that of one (row, level) event: δ = ε/(N·L) one-sided.
- c, c_ℓ, c* are confidence constants in units of sd.

## 0.6 Cost laws

- F̄ and f are the survival function and density of a query's scores over the corpus; χ = f/F̄ is the hazard rate (the
  sources write h). t_N is the threshold with F̄(t_N) = k/N. A **shell** is the set of rows within a level's slack w of
  the threshold.

## 0.7 Approximate search

- μ_c = q·m_c. σ_c(q)² = qᵀΣ_c q. ζ_c = (τ_k − μ_c)/σ_c. rad_c² = 1 − ‖m_c‖².
- p_c is the probability that a random row of cluster c is a true neighbour, g_c = n_c·p_c.
- ψ is the caller's multiplier on a spread. A unit with estimate â and spread σ̂ is read further when â + ψσ̂ ≥ t̂.
- δ_q and ρ_q are the query's estimated shift and scale of the visible rows' scores in each cluster's standardised
  units (delta and rho in `adaptive.rs`).
- ρ_{g,ℓ} = ‖a‖₂/‖a‖₁ is the statistical width of group g's level ℓ as a share of its certified half-width.

## 0.8 Letters that change meaning

| Letter | Meaning, by chapter |
|---|---|
| c | a confidence constant (⟪3⟫); a cluster index, as a subscript (⟪5⟫); the stored message of an item (⟪2⟫, written **c** there and declared) |
| κ | κ_k the floor constant E‖g_k‖·√(2πe)·ω_k^(−1/k) (⟪2⟫); κ_j the estimator's stored scale (⟪3⟫); any other use is declared locally |
| ρ | ρ_{g,ℓ} and ρ_q as above (⟪5⟫); a correlation (⟪3⟫, declared); the cut's remainder norm is written ρ_⊥ (1) |
| δ | bare δ is a failure probability; δ_q is the query's shift (⟪5⟫); δ_ℓ, δ°_ℓ, δ_u (1, §1.6) and δ_â (1, §1.7) |
| λ | a price or Lagrange multiplier, declared where used |
| w | a slack (⟪4⟫); a cost in rows (⟪5⟫) |
| g | a standard Gaussian vector (⟪2⟫); g_c above (⟪5⟫) |
| ψ | the caller's dial on a deterministic half-width (1); the caller's multiplier on a spread (⟪5⟫) |

The first pass of the theory program renamed these letters of its tracks and referees, because each source letter already
has another meaning in these notes. Each chapter declares them in its symbol table.

| Chapter | Written here | The source writes | Meaning |
|---|---|---|---|
| 1 (§1.7) | δ_â | δ (range referee) | the widening of the sorted range |
| 1 (§1.6) | ψ_ℓ, ψ_max | D_ℓ, D_max (kernel referee) | the dial of level ℓ and its largest value over the deterministic levels |
| 1 (§1.6) | ū | u (kernel referee) | the f64 rounding unit 2⁻⁵³ |
| 1 (§1.6) | ρ_e | ρ (kernel referee) | an item's true weighted error norm at a level |
| 1 (§1.2, §1.6) | c_ν | n (kernel referee) | a row's 4-bit norm code, the argument of ν_ℓ, w_ℓ, X_ℓ, Rin_ℓ and Rout_ℓ |
| 1 (§1.6) | δ_ℓ, δ°_ℓ | e_ℓ (integer-kernel design, kernel referee), e°_ℓ (this chapter before 24 November 2026) | the bound on the error of a level's table sums, and that bound less its multiplicative slack; e_ℓ is the coding error of §1.2 |
| ⟪3 (§3.6a, §3.7a)⟫ | ζ, ζ₀ | q, q₀ (confidence track) | the upper δ-quantile of one sphere coordinate, and a smaller trial value |
| ⟪3 (§3.7a)⟫ | ξ² | k | ζ²·tan²φ |
| ⟪3 (§3.6a, §3.7a)⟫ | v | s | the latitude Δ·y of the query relative to the item |
| ⟪3 (§3.6a, §3.7a)⟫ | ν | R | the rate in bits per degree of freedom |
| ⟪3 (§3.6a, §3.7a)⟫ | **c** | c | the stored message of one block of an item |
| ⟪3 (§3.7a)⟫ | κ, h₁, e_∥, e_⊥ | η, a and b | ‖ŷ‖ for the decoded estimate ŷ, the half-width per unit of ‖Δ‖, and the error's parts along and across y |
| ⟪3 (§3.6a)⟫ | λ | Λ | the expected number of codewords within θ of an item |
| ⟪3 (§3.6a)⟫ | I₀, I | J | the pair terms of ⟪Lemma 3.31⟫ |
| ⟪4 (§4.9.2)⟫ | B₁ | B* (confidence design) | the bits at which a rotated block beats the same bits spent deterministically |
