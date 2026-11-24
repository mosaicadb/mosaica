# 07. Other scores: which structure the theory uses, and how far it extends

24 November 2026. Proposal 07 of the less-work effort, first phase (ideas). Lens: can the results of chapters 1 to 6
be carried to scores other than the cosine of unit vectors, and does the general view give anything back to the cosine
case? Nothing was built and no dataset was read. The numerical checks are small numpy scripts on synthetic data, listed
in §8; a figure from them is tagged [model: synthetic] or [computed].

**The question.** Chapters 1 to 6 are written for unit rows and s = q·x. Which hypotheses do their results use, which
other scores satisfy them, and what must change for the rest?

**The answer in six lines.**

1. Chapters 1 to 3 use one thing almost everywhere: the unknown part of the score is a **bilinear pairing** Δ·r between
   an offset the query knows and a residual the row stores. The geometry of the score enters in two places only:
   Lemma 1.1.2 (one key gives both m·r and ‖r‖) and Lemma 1.7.3 (the key bounds are concave above and convex below).
   Chapter 4 adds one hypothesis (scores bounded above, Theorem 4.3.4) and chapter 6 one (the score is linear in the
   query, Theorem 6.6.1).
2. So the theory transfers to every score that is **affine in a lifted row** (§1.1): maximum inner product, Euclidean
   distance, a fixed Mahalanobis metric, a Bregman divergence in either argument, hyperbolic distance in the Lorentz
   model, Hamming distance, an explicit kernel. The per-row certificates, the dual basis, the floors and the error law
   transfer verbatim. Part II transfers through one lemma (Theorem K, §3.1): the undecided keys form a convex set
   whenever the pairs (key, unknown part) lie in a convex set. The sphere, the paraboloid of Euclidean distance, the
   hyperboloid of hyperbolic space and the epigraph of a Bregman divergence are four cases of it.
3. The audit against the sharp pivot bounds of metric search found a defect of tightness in the cosine case itself.
   The cluster cut (Proposition 1.7.1) and the "table plus remainder" bound (Lemma 1.7.2 (ii)) are stated for any β,
   and the index uses β = q·p̂. That choice is not the best one. Minimised over β the two statements become the exact
   range of the stored data (Proposition S, §4.1), with no new soundness proof and nothing stored
   [proved, unrefereed]. On synthetic data shaped like embeddings the sharp form leaves 26% to 40% fewer rows where
   Part II is effective, and under 2% fewer where it is not [model: synthetic].
4. Two of the brief's questions are already answered inside the program, in tracks that have not entered the chapters:
   no norm pair beats the geometric-mean metric for Gaussian laws and scale mixtures (floors B2), and among Haar
   measures on subgroups only O(n), SO(n), G₂ at n = 7 and Spin(7) at n = 8 carry the error law (rotations H1, H5).
   This proposal adds little to either (§4.3, §4.4).
5. Outside the class, ℓ₁, ℓ_p and Wasserstein distances keep only the triangle-inequality form of Part II. Late
   interaction (MaxSim) composes the per-token certificates by interval arithmetic and pays a union over k·n_q rows,
   not over the corpus (§5, D3). A learned score that is not bilinear keeps a certificate only through its gradient
   at the centre, with a curvature term that no stored byte narrows (D4).
6. Scope (§6): carry **Euclidean distance and maximum inner product** through the theory first, natively at the key
   and verbatim elsewhere; then **late interaction**. Bregman divergences and hyperbolic distance come almost free as
   corollaries and have few users. Kernels and learned scores are a programme of their own. ℓ₁ and Wasserstein are
   outside the theory.

**Map.**

| Section | Contents |
|---|---|
| §1 | The class of scores, and the symbols this proposal adds |
| §2 | The audit by axiom: what each main result uses |
| §3 | The transfer table, with Theorem K and the justification of each cell |
| §4 | What the general view gives back: sharp pivot bounds (Proposition S), negative type, norm pairs, invariance |
| §5 | Five candidate directions, best first |
| §6 | Recommendation on scope |
| §7 | Ranking, and what I would do first |
| §8 | The checks that were run; outside the lens; sources |

Tags are those of `theory/README.md`. A statement tagged [proved, unrefereed] has its argument here and no second
reader. Results of the chapters are cited by number with the chapter's own tag. Every reference to the literature is
[cited, unchecked] unless it says otherwise: it is from memory, or from a search summary.

## 1. The class of scores, and symbols

### 1.1 Scores affine in a lifted row

A score is **affine in a lifted row** when there are a map x ↦ x⁺ ∈ ℝᵖ of rows, a map q ↦ q⁺ ∈ ℝᵖ of queries and one
real number b_x per row with

    s(q, x) = q⁺·x⁺ + b_x + (a term that depends on q alone).

x⁺ is the **lifted row**, which the index codes; q⁺ is the **lifted query**, which the query computes once; b_x is the
**row scalar**, which the row stores. The order of the rows under s is the order under q⁺·x⁺ + b_x.

| Score | x⁺ | q⁺ | b_x | Constraint on x⁺ |
|---|---|---|---|---|
| Cosine (the notes) | x | q | 0 | ‖x‖ = 1 |
| Inner product, any norms (MIPS) | x | q | 0 | none |
| Euclidean distance, ‖q − x‖² = ‖q‖² − 2s | x | q | −‖x‖²/2 | none |
| Mahalanobis, fixed A = LᵀL | Lx | Lq | −‖Lx‖²/2 | none |
| Bregman D_𝒢(x ‖ q) | x | ∇𝒢(q) | −𝒢(x) | domain of 𝒢 |
| Bregman D_𝒢(q ‖ x) | ∇𝒢(x) | q | −𝒢*(∇𝒢(x)) | domain of 𝒢* |
| Hyperbolic, Lorentz model, cosh d = −s | (x₀, x⃗) | (−q₀, q⃗) | 0 | −x₀² + ‖x⃗‖² = −1 |
| Hamming on {0, 1}ⁿ, Ham = (n − s)/2 | 2x − 1 | 2q − 1 | 0 | ‖x⁺‖² = n |
| Jaccard on sets, at threshold t | x | q | −t·\|x\|/(1 + t) | binary |
| Explicit feature map φ (polynomial kernel) | φ(x) | φ(q) | 0 | none |
| Asymmetric bilinear, qᵀWx (two encoders) | x | Wᵀq | 0 | none |

Here 𝒢 is a strictly convex differentiable function, 𝒢* its convex conjugate, and
D_𝒢(x ‖ y) = 𝒢(x) − 𝒢(y) − ∇𝒢(y)·(x − y) its Bregman divergence (𝒢(x) = ½‖x‖² gives ½‖x − y‖², and
𝒢(x) = Σ xᵢ ln xᵢ on the simplex gives the Kullback–Leibler divergence). The rows of the table are checked in §3.2.

**The standard reductions** are two changes of lift. Euclidean distance becomes an inner product by coding b_x as one
more coordinate: x⁺ = (x, −‖x‖²/2), q⁺ = (q, 1). An inner product on rows of norm at most Ξ becomes a cosine by
appending the coordinate √(Ξ² − ‖x‖²) to the row and 0 to the query (Bachrach and others, 2014; Neyshabur and Srebro,
2015). After both, the rows are unit vectors up to the factor Ξ and every statement of the notes applies as written.
§3.2 says what each reduction costs in the notes' terms.

### 1.2 Symbols this proposal adds

| Symbol | Meaning |
|---|---|
| x⁺, q⁺, b_x | the lifted row, the lifted query and the row scalar of §1.1 |
| 𝒢, 𝒢*, D_𝒢 | a convex generator, its conjugate, its Bregman divergence (F is taken: F = Σᵢ √γᵢ) |
| Ξ | the largest row norm, the radius of the lift to the sphere |
| ⟨x, y⟩_L | the Lorentz form −x₀y₀ + x⃗·y⃗ on ℝⁿ⁺¹; x′ = Λ_m x is x after the boost Λ_m that takes the centre m to (1, 0, …, 0) |
| β₀ | q·p̂, the value of β the index uses; β is free, as in Proposition 1.7.1 |
| c₀, s₀ | p̂·m̂ and ‖p̂_m‖ = √(1 − c₀²) for a unit anchor p̂ |
| p̂′ | p̂_m/‖p̂_m‖, the anchor's direction orthogonal to m̂ |
| u, u′ | p̂·x and p̂′·x for a row x, so u = c₀â + s₀u′ |
| b′, q″, ρ″ | q·p̂′; q″ = q − (q·m̂)m̂ − b′p̂′; ρ″ = ‖q″‖ |
| U♯, L♯ | the sharp key bounds of Proposition S |
| 𝒬, n_q, qᵢ | a late-interaction query, a set of n_q unit **query tokens** q₁, …, q_{n_q} |
| 𝒟 | a document, a set of rows (its **tokens**); s(𝒬, 𝒟) = Σᵢ h_𝒟(qᵢ) is its MaxSim score, h_𝒟 the support function of chapter 0, §0.4 |
| tᵢ | the threshold of query token i's own threshold query |
| 𝒦, 𝒦° | a symmetric convex body and its polar (K is the number of clusters) |
| HK | the Hellinger–Kantorovich distance between finite measures |

## 2. The audit by axiom

Each main result is listed with the structure its proof uses. "Pairing" means only that the unknown part of the score
is ⟨offset, residual⟩ for a bilinear form between two vector spaces, which need not be the same space or carry a norm.

| Result | What the proof uses | What it does not use |
|---|---|---|
| Lemma 1.1.1, the Δ decomposition | the pairing; a vector on the query side whose pairing with r is stored (in the notes, m) | unit norm, any norm |
| Lemma 1.1.2, the key gives m·r and ‖r‖ | one inner product for both the score and the row norm, and ‖x‖ = 1 | (this is the one place Part I uses the sphere) |
| Proposition 1.1.3 (a), Δ ⟂ m | an inner product on the query side | unit q, except to write ‖Δ‖ ≤ 1 |
| Propositions 1.2.1, 1.2.4, the weighted bound and its exactness for one stored norm | the pairing, and a norm on the residual side with its dual on the offset side; the ellipsoid is one choice | Hilbert structure beyond that choice |
| Proposition 1.3.1, the dual basis | second moments of Δ and of r; ellipsoidal norms | unit norm; the value Σᵢ √γᵢ is invariant under x ↦ Lx, q ↦ L⁻ᵀq for every invertible L |
| Proposition 1.7.1, the cluster cut | the pairing, Cauchy–Schwarz and a bound R on ‖x‖ | unit norm, except through R |
| Lemmas 1.7.2 to 1.7.4, the sorted range | ‖x_m‖² ≤ R² − â², that is, rows inside a ball; concavity of √(R² − a²) | n, the sign of anything |
| Proposition 1.7.5, the ν-sort | the pairing and Cauchy–Schwarz only | unit norm |
| Proposition 1.8.1, one representative | the sphere, and that the rotations fixing p move u over the whole unit sphere of p^⊥ (n ≥ 3) | |
| Theorem 2.2.1, the volume floor | the pairing; a Gaussian offset (its rotation invariance carries the Urysohn step); a density for the projected residual | unit norm; any relation between the query space and the row space |
| Theorem 2.3.6, the water-filling floor | the pairing; Gaussian residual and Gaussian independent offset | the same |
| Lemma 3.2.1, the error law | a Euclidean structure on the **coding block** y_j; Haar measure on its orthogonal group; an offset fixed independently of ω | everything about the score except the pairing Δ_j·y_j |
| Lemma 4.3.1, Proposition 4.3.2, Corollary 4.3.3, shells | scores are real numbers and certificates are intervals | all geometry |
| Theorem 4.3.4, asymptotically linear | scores bounded above | |
| Lemma 6.2.1, Theorems 6.2.2 to 6.2.4, the knapsack | recall is a sum over clusters of row counts | all geometry |
| Propositions 6.3.2, 6.3.5, the ζ-order | a location and a scale (μ_c, σ_c(q)) for the scores of a cluster; σ_c(q)² = qᵀΣ_c q uses linearity in x | |
| Theorem 6.6.1, shift invariance | linearity of the score in the query | |

Three remarks follow from the table.

- **The query space and the row space are a dual pair, not one space.** Nothing in Part I or in chapters 2 and 3
  compares a query with a row except through the pairing. The identification of the two spaces is used only where a
  centre m, a row-side object, is subtracted from q (Lemma 1.1.1). In general the object subtracted is any vector of
  the query space whose pairing with r the row stores. For a Bregman divergence it is ∇𝒢(m), and the offset lives in
  the space of gradients (§3.2, cell A).
- **The rotation of chapter 3 is a symmetry of the code, not of the score.** It acts on a block of coefficients that
  the build chose. So the randomised levels transfer to every score with a pairing, whatever its geometry, with the
  same group and the same constants.
- **The sphere is used for economy, not for soundness.** Without it Lemma 1.1.2 needs two stored scalars where it
  has one, and the sorted range needs Theorem K in place of Lemma 1.7.3. Every certificate stays sound.

## 3. The transfer table

Cells read "verbatim", "change: …" or "fails: …". The mark after a cell is the status of the judgement:
ᴾ [proved, unrefereed], the argument is in §3.1 or §3.2; ˢ [sketch: gap named in §3.2]; ᶜ [conjecture]. A cell
that carries a figure from a synthetic run says so.

**Table 3a: scores affine in a lifted row.**

| Result | Euclidean, native | MIPS, native | Either, lifted to the sphere | Mahalanobis, fixed A | Bregman D_𝒢(x ‖ q) | Hyperbolic (Lorentz) | Hamming; Jaccard |
|---|---|---|---|---|---|---|---|
| A. Lemma 1.1.1 | change: one more stored term, −‖r‖²/2 ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim after x ↦ Lx ᴾ | change: the offset is ∇𝒢(q) − ∇𝒢(m); the row stores D_𝒢(x ‖ m) ᴾ | verbatim in ℝⁿ⁺¹; cleaner in the centre's frame ᴾ | verbatim on ±1 rows; Jaccard: the threshold depends on the row ᴾ |
| B. Lemma 1.1.2 | fails: two scalars, or one (‖r‖²) at α = 1 ᴾ | fails: key and norm are two scalars ᴾ | verbatim ᴾ | as Euclidean ᴾ | change: one scalar at α = 1; it bounds ‖r‖ only if 𝒢 is strongly convex ᴾ | verbatim in the centre's frame: a = cosh d(x, m) gives x₀′ and ‖x⃗′‖ ᴾ | verbatim; Jaccard needs \|x\| as well ᴾ |
| C. Propositions 1.2.1, 1.2.4 | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim; for KL the key gives ‖r‖₁, so the pair ℓ_∞, ℓ₁ arises ᴾ | verbatim ᴾ | verbatim ᴾ |
| D. Proposition 1.3.1 | verbatim, Σ_Q from q − m ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim; γᵢ unchanged ᴾ | verbatim, Σ_Q from the gradient offsets ᴾ | verbatim, in the centre's frame ᴾ | verbatim ᴾ |
| E. Proposition 1.7.1 | change: R is the cluster's largest ‖r‖, or the triangle form on distances to anchor points ᴾ | change: R is the largest norm of the cluster or of a norm bucket ᴾ | verbatim ᴾ | as Euclidean ᴾ | change: a supremum over a Bregman ball, a search in one variable ˢ | change: √(R² − u²) becomes √(u² − 1) ᴾ | verbatim; Jaccard per size bucket ˢ |
| F. Lemmas 1.7.2 to 1.7.4 | change: sort by ‖r‖ (Theorem K) ᴾ | fails for one key; change: one range per norm bucket (Theorem K in two keys) ᴾ | verbatim, but 1.2 to 2.3 times (MIPS) and 1.0 to 2.7 times (Euclidean) the candidate rows of the native key [model: synthetic] | as Euclidean ᴾ | change: sort by D_𝒢(x ‖ m); holds for every 𝒢 (Theorem K) ᴾ | change: √(R² − a²) becomes √(a² − 1), then verbatim (Theorem K) ᴾ | verbatim; Jaccard per size bucket ˢ |
| G. Theorems 2.2.1, 2.3.6 | verbatim for Δ·r, the scalar counted in B; a joint floor when the scalar is stored coarsely ᶜ | verbatim ᴾ | verbatim; F rises by at most √(E α²·ρ̄²·Var ρ) ᴾ | verbatim ᴾ | verbatim on the simplex's hyperplane; the Gaussian model of the offsets is doubtful ˢ | verbatim for q⃗′·x⃗′; offsets heavy-tailed ˢ | fails as a floor: binary residuals have no density ᴾ |
| H. Lemma 3.2.1 | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ |
| I. Lemma 4.3.1 to Corollary 4.3.3 | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ |
| J. Theorem 4.3.4 | verbatim (s ≤ ‖q‖²/2) ᴾ | fails if norms are unbounded; with Pareto norms a shell at relative slack holds O(k) rows [model] | as MIPS | verbatim ᴾ | verbatim (D_𝒢 ≥ 0) ᴾ | verbatim (s ≤ −1) ᴾ | verbatim ᴾ |
| K. Lemma 6.2.1 to Theorem 6.2.4 | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ |
| L. Propositions 6.3.2, 6.3.5 | change: σ_c from the covariance of (x, ‖x‖²): one more vector and scalar per cluster ᴾ | verbatim ᴾ | verbatim ᴾ | verbatim ᴾ | change: as Euclidean, with 𝒢(x) for ‖x‖²/2 ᴾ | verbatim in ℝⁿ⁺¹ ᴾ | verbatim ᴾ |
| M. Theorem 6.6.1 | change: shifts q + v only, no scale ᴾ | verbatim ᴾ | verbatim ᴾ | as Euclidean ᴾ | change: affine maps of ∇𝒢(q), not of q ˢ | fails for valid queries: q must stay on the hyperboloid ᴾ | fails for valid (binary) queries ᴾ |

**Table 3b: scores that are not affine in a lifted row.**

| Result | ℓ₁, ℓ_p | Kernel through landmarks | MaxSim, Chamfer | Wasserstein | Learned f(q, x) |
|---|---|---|---|---|---|
| A. Lemma 1.1.1 | fails: no pairing; only \|d(q, x) − d(q, x̂)\| ≤ d(x, x̂) ᴾ | change: k(q, x) = z(q)·z(x) ± ρ_q ρ_x ᴾ | verbatim for each (query token, row) ᴾ | fails in dimension ≥ 2; on the line and sliced, as Euclidean on quantile functions ˢ | change: f(q, m) + ∇ₓf(q, m)·r ± ½β‖r‖² if the gradient is Lipschitz; fails with Lipschitz f alone ᴾ |
| B. Lemma 1.1.2 | fails ᴾ | fails: ‖z(x)‖ and ρ_x are two scalars ᴾ | verbatim (tokens are unit vectors) ᴾ | fails ᴾ | fails ᴾ |
| C. Propositions 1.2.1, 1.2.4 | change: half-width d(x, x̂), the same for every query ᴾ | verbatim on z, plus ρ_q ρ_x ᴾ | verbatim per pair; half-widths add over query tokens ᴾ | change: as ℓ₁ ᴾ | verbatim on the linear part, plus ½β‖r‖² ᴾ |
| D. Proposition 1.3.1 | fails: no width depends on the query ᴾ | verbatim on z ᴾ | verbatim, Σ_Q from query tokens ᴾ | fails ᴾ | verbatim, Σ_Q from the gradients ᴾ |
| E. Proposition 1.7.1 | change: the triangle inequality with stored extremes of d(anchor, x) ᴾ | verbatim on z, plus the tail ᴾ | change: Σᵢ of the largest cut bound over the document's clusters ᴾ | change: as ℓ₁ ᴾ | change: f(q, m) ± L(q)·max d(x, m) ᴾ |
| F. Lemmas 1.7.2 to 1.7.4 | change: sort by d(x, m); one range by the triangle inequality alone ᴾ | change: per bucket of ρ_x ˢ | verbatim per query token at its own threshold tᵢ; not one range per document ᴾ | change: as ℓ₁ ᴾ | change: sort by d(x, m); a prefix, as in Proposition 1.7.5 ᴾ |
| G. Theorems 2.2.1, 2.3.6 | fails: the floor is a covering problem in the metric ᴾ | verbatim on z; ρ_q ρ_x is a floor no bit lowers ᴾ | change: per term; the floor of a sum ˢ | fails ᴾ | verbatim on the linear part; ½β‖r‖² is a floor no bit lowers ᴾ |
| H. Lemma 3.2.1 | fails: nothing to rotate against ᴾ | verbatim on z ᴾ | verbatim per row; offsets pooled when one row serves several query tokens; no root-sum-square across rows under one rotation ᴾ | fails ᴾ | verbatim on the linear part ᴾ |
| I. Lemma 4.3.1 to Corollary 4.3.3 | verbatim ᴾ | verbatim ᴾ | verbatim, for documents ᴾ | verbatim ᴾ | verbatim ᴾ |
| J. Theorem 4.3.4 | verbatim ᴾ | verbatim for a bounded kernel ᴾ | verbatim (s ≤ n_q) ᴾ | verbatim ᴾ | verbatim if f is bounded above ᴾ |
| K. Lemma 6.2.1 to Theorem 6.2.4 | verbatim ᴾ | verbatim ᴾ | fails: a document's score needs rows from several clusters, so recall is not additive over clusters ᴾ | verbatim ᴾ | verbatim ᴾ |
| L. Propositions 6.3.2, 6.3.5 | change: σ_c has no closed form; a sample ˢ | verbatim on z ᴾ | change: per query token; the composition is open ᶜ | change: a sample ˢ | change: the delta method, ∇fᵀΣ_c∇f ˢ |
| M. Theorem 6.6.1 | fails ᴾ | fails: not linear in q ᴾ | verbatim per token ᴾ | fails ᴾ | fails ᴾ |

### 3.1 Theorem K: what the sorted range uses

Lemma 1.7.3 proves the sorted range from the concavity of √(R² − a²). The property behind it is the convexity of a set,
and in that form it covers every row of table 3a.

**Theorem K** (the undecided keys form a convex set). [proved, unrefereed] Let each row of a cluster be described by a
**key** a ∈ ℝʲ, which the row stores, and an **unknown part** y ∈ ℝᵖ. Suppose the query knows a closed convex set
𝒞 ⊂ ℝʲ × ℝᵖ that contains (a, y) for every row, and that the score of a row is s = ℓ(a, y) for a function ℓ that is
affine in (a, y) and known to the query. Put U(a) = sup{ℓ(a, y) : (a, y) ∈ 𝒞} and L(a) = inf{ℓ(a, y) : (a, y) ∈ 𝒞} on
the set A of keys for which some (a, y) lies in 𝒞. Then

1. L(a) ≤ s ≤ U(a) for every row, and no interval that depends on the row through a alone and is valid for every
   point of 𝒞 is narrower;
2. A is convex, U is concave on A and L is convex on A;
3. for every t the sets {a ∈ A : U(a) ≥ t} and {a ∈ A : L(a) < t} are convex, and so is their intersection, the set
   of undecided keys.

With one key (j = 1) the rows not certified out, sorted by the key, form one contiguous range, the undecided rows a
contiguous range inside it, and Lemma 1.7.4 applies with these U and L in place of U₁, U₂, L₁, L₂.

*Proof.* (1) is the definition. (2) A is the projection of a convex set. Let a′, a″ ∈ A and λ ∈ [0, 1], and take y′, y″
with (a′, y′), (a″, y″) ∈ 𝒞. The point λ(a′, y′) + (1 − λ)(a″, y″) is in 𝒞, and ℓ is affine, so
U(λa′ + (1 − λ)a″) ≥ λℓ(a′, y′) + (1 − λ)ℓ(a″, y″). Take suprema over y′ and y″. L is −U for −ℓ. (3) A superlevel set
of a concave function is convex, and so is a strict sublevel set of a convex function. ∎

The cases:

| Score | Key a | Unknown part y | 𝒞 | U(a) |
|---|---|---|---|---|
| Cosine (Lemma 1.7.2 (i)) | â = x·m̂ | x_m | â² + ‖y‖² ≤ R², a ball | (q·m̂)â + ‖q_m‖√(R² − â²) |
| Cosine with the table | â | x_m | the ball, cut by lo_c ≤ p̂·x ≤ hi_c | U♯(â) of Proposition S |
| Euclidean | a = ‖r‖²/2 | r | ‖y‖² ≤ 2a, a paraboloid's inside | s(q, m) − a + ‖q − m‖√(2a) |
| Hyperbolic, centre's frame | a = cosh d(x, m) | x⃗′ | ‖y‖² ≤ a² − 1, a ≥ 1, the inside of the upper sheet | −q₀′a + ‖q⃗′‖√(a² − 1) |
| Bregman D_𝒢(x ‖ q) | a = D_𝒢(x ‖ m) | r | D_𝒢(m + y ‖ m) ≤ a, an epigraph | s(q, m) − a + sup{Δ*·y : D_𝒢(m + y ‖ m) ≤ a} |
| MIPS, two keys | (â, ‖x‖) | x_m | â² + ‖y‖² ≤ ‖x‖², a second-order cone | (q·m̂)â + ‖q_m‖√(‖x‖² − â²) |
| Any metric space | a = d(x, m) | none | (direct) | −\|d(q, m) − a\| for the score −d |

Each 𝒞 is convex: a ball; a ball cut by a slab; the epigraph of a convex function (three times); a second-order cone.
In the last row there is no linear structure and the claim is checked directly: −|d(q, m) − a| is concave in a and
the lower bound −(d(q, m) + a) is linear. The hyperboloid of **one** sheet, ‖y‖² ≤ a² + 1, is not convex, and the
sorted range fails there: this is the criterion that separates the cases. For a quadric of revolution with
‖y‖² ≤ g(a) and g(a) = c₂a² + c₁a + c₀, √g is concave on {g > 0} exactly when c₁² ≥ 4c₂c₀ [proved, unrefereed:
(√g)″ = (4c₂c₀ − c₁²)/(4g^(3/2))].

For MIPS with two keys the undecided set is convex in the plane of (â, ‖x‖), not an interval of one order. Rows
grouped into buckets of nearly equal norm and sorted by â inside a bucket have one range per bucket, by Lemma 1.7.4
with R the bucket's largest norm. LEMP partitions by norm for the same reason.

*Checked* [computed] (`quadric_check.py`, §8): 15,000 hyperbolic rows in ℝ⁸⁺¹, 15,000 Euclidean rows and 15,000
Kullback–Leibler rows, no violation of any bound in the table; the hyperbolic key bound with a table was concave on
every one of 300 instances.

### 3.2 Justification of the cells

**A, Lemma 1.1.1.** [proved, unrefereed] For a lifted row x⁺ = m + r, any vector p of the query space and any real
α,

    q⁺·x⁺ + b_x = q⁺·m + [α p·r + b_x] + (q⁺ − αp)·r.

The bracket is what the row must store, and the last term is the only uncertain one. The notes take p = m and b_x = 0.

- *Euclidean.* p = m and b_x = −‖x‖²/2 give s = s(q, m) + (α − 1)m·r + (q − αm)·r − ‖r‖²/2, which is (E1′) of
  `research/design-studies/surge/stage2-design.txt` §1.2. The repository already holds this design; nothing here is
  new for Euclidean distance except its place in Theorem K.
- *Bregman.* p = ∇𝒢(m) and α = 1. Then p·r + b_x = ∇𝒢(m)·(x − m) − 𝒢(x) = −𝒢(m) − D_𝒢(x ‖ m), and with
  s(q, x) = ∇𝒢(q)·x − 𝒢(x) (which is −D_𝒢(x ‖ q) plus a term in q alone),

      s(q, x) = s(q, m) + Δ*·r − D_𝒢(x ‖ m),    Δ* = ∇𝒢(q) − ∇𝒢(m).

  This is the three-point identity of Bregman divergences. So Lemma 1.1.1 at α = 1 is that identity for 𝒢 = ½‖·‖²,
  and the generalised Pythagorean theorem the brief asks about is the statement that the cross term Δ*·r has a sign
  when m is a Bregman projection. The offset is a vector of gradients and the residual a vector of points: a dual
  pair. With m the arithmetic mean of the cluster, which is the Bregman centroid for every 𝒢 (Banerjee, Merugu,
  Dhillon and Ghosh, 2005), the residuals sum to zero as in the notes. For D_𝒢(q ‖ x) exchange 𝒢 and 𝒢* and code
  the rows in gradient coordinates. A symmetrised divergence (Jensen–Shannon) is not affine in any lift and falls to
  table 3b. Checked to 7·10⁻¹⁶ for KL (`quadric_check.py`).
- *Hyperbolic.* cosh d(q, x) = −⟨q, x⟩_L, and ⟨q, x⟩_L = q⁺·x with q⁺ = (−q₀, q⃗): the indefinite form is absorbed
  into the query, and the row side sees an ordinary dot product in ℝⁿ⁺¹. So k-nearest neighbours in hyperbolic space
  are a maximum inner product search, with row norms √(2‖x⃗‖² + 1) that grow like e^(d(x, origin)). In ℝⁿ⁺¹ the
  product q⁺·x cancels heavily between its two parts. The transitive group removes this: the Lorentz boost Λ_m takes
  the centre to (1, 0, …, 0), preserves the form, and costs O(n) per (query, cluster), being a change of rank two.
  In that frame s = −q₀′a + q⃗′·x⃗′ with a = x₀′ = cosh d(x, m), so the offset is q⃗′ ∈ ℝⁿ, of norm sinh d(q, m),
  and the residual is x⃗′ ∈ ℝⁿ, of norm sinh d(x, m). The boost plays the part that subtracting m plays in the notes
  and that a translation plays for Euclidean distance. [proved, unrefereed; the identities checked to 10⁻¹²] The
  Poincaré ball is the same space in other coordinates; its distance is not affine in any lift of the ball's own
  coordinates, so an index should store Lorentz coordinates.
- *Hamming, Jaccard.* On ±1 vectors Ham = (n − s)/2 and every row has norm √n, so after scaling the rows are unit
  vectors and the notes apply as written. For sets, J ≥ t is q·x − (t/(1 + t))·|x| ≥ (t/(1 + t))·|q|, an affine score
  whose row scalar has a coefficient that depends on t. A threshold query fixes t; a k-NN query changes t̂ as it runs,
  and any step computed at one t̂ (the sorted range) is recomputed at the next, as it is today.
- *Table 3b.* An ℓ_p distance has no pairing: all that holds is |d(q, x) − d(q, x̂)| ≤ d(x, x̂), a width that is the
  same for every query. A positive definite kernel is an inner product of feature vectors, but the centre of a
  cluster in feature space costs n_c kernel evaluations to pair with a query. Landmarks repair this: with L landmarks,
  K_LL their kernel matrix and z(x) = K_LL^(−½)k_L(x) ∈ ℝᴸ, the vector z(x) holds the coordinates of the projection of
  x's feature vector on the landmarks' span, so k(q, x) = z(q)·z(x) + (the pairing of the two remainders), and by
  Cauchy–Schwarz |k(q, x) − z(q)·z(x)| ≤ ρ_q ρ_x with ρ_x² = k(x, x) − ‖z(x)‖² [proved, unrefereed]. The row stores ρ_x.
  For a learned f with ∇ₓf(q, ·) β-Lipschitz on the segment from m to x, Taylor's theorem gives
  |f(q, x) − f(q, m) − ∇ₓf(q, m)·r| ≤ ½β‖r‖² [proved, unrefereed]: the offset is the gradient of the score at the centre.

**B, Lemma 1.1.2.** The first identity, m·r = ‖m‖â − ‖m‖², needs no unit norm (the range referee's remark). The
second is ‖r‖² = ‖x‖² − 2‖m‖â + ‖m‖², which needs ‖x‖. So a row of free norm stores two numbers. In the three
geometries of constant curvature one number serves, because the rows lie on a quadric on which the isometry group
acts transitively: in the frame where the centre is the base point, the height above it fixes the length of the rest
(table of Theorem K). For a Bregman divergence the stored D_𝒢(x ‖ m) is the term the score needs, and it bounds the
residual only through strong convexity: if 𝒢 is σ-strongly convex in a norm, ‖r‖² ≤ 2D_𝒢(x ‖ m)/σ. For KL this is
Pinsker's inequality, ‖r‖₁² ≤ 2·KL(x ‖ m), and since Σᵢ rᵢ = 0 the natural bound is
|Δ*·r| ≤ ½(max Δ* − min Δ*)·‖r‖₁: a norm against its dual that is not Euclidean, forced by what the key says.
Itakura–Saito (𝒢 = −Σ ln xᵢ) is not strongly convex on its domain, and has no such bound; Theorem K still gives its
sorted range, with U computed by a search in one variable.

**C, D.** Proposition 1.2.1 is Cauchy–Schwarz for the pairing after a change of variables, and Proposition 1.2.4 is
the support function of the set the stored norm describes; neither mentions the score. Proposition 1.3.1 uses the two
second-moment matrices only. Under x⁺ ↦ Lx⁺, q⁺ ↦ L⁻ᵀq⁺ the pairing is unchanged, Σ_Q ↦ L⁻ᵀΣ_Q L⁻¹, Σ_R ↦ LΣ_R Lᵀ,
and Σ_Q Σ_R is conjugated, so the γᵢ and F are unchanged: the dual basis and the floors are invariants of the dual
pair under the whole linear group. A learned linear metric fixed at build is therefore free. A metric chosen per query
(q ↦ A_q) is not affine in a fixed lift, because b_x = −xᵀA_q x/2 changes with the query; it fails at a cost of n per
row [sketch: gap named: no bound for xᵀA_q x from a row's codes at table-lookup cost is known to me].

**E, F.** Proposition 1.7.1 needs a bound on ‖x‖; with free norms it is the largest norm in the cluster, and the cut
weakens as norms spread. For Euclidean distance the triangle form of the stage 2 design, or Theorem K with a table,
replaces it. Cell F is Theorem K. For the Bregman cell E, the supremum of a linear function over a Bregman ball is
attained on the curve ∇𝒢(x_λ) = ∇𝒢(m) + λΔ* (the dual geodesic) and is found by bisection in λ, which is how Bregman
ball trees prune (Cayton, 2008); the gap is that I have not written the proof. *The lifted column.* [model: synthetic]
`lift_check.py` (§8; n = 64, 30,000 rows in 96 clusters, 50 in-distribution queries, row norms log-normal) compares
the rows that the key alone fails to certify out. For inner product at answers of 0.01%, 0.1% and 1%: native (key and
norm) 0.36 / 2.49 / 14.0% against lifted 0.64 / 3.27 / 20.4% at log-norm spread 0.4, and 2.5 / 15.5 / 75.8% against
5.9 / 28.1 / 92.1% at spread 0.1. For Euclidean distance: native (sort by ‖r‖) 44 / 59 / 96% against lifted
89 / 93 / 99% at spread 0.4, and 34 / 47 / 98% against 92 / 95 / 100% at spread 0.1. The lift keeps every proof and
loses much of Part II.

**G, the floors, and what a reduction costs.** Theorems 2.2.1 and 2.3.6 are statements about the pairing Δ·r under
laws for Δ and r. They hold for any lifted row, with every stored scalar counted in B as Proposition 2.1.1 requires.
[proved, unrefereed, as a reading of the hypotheses]

- *The lift to the sphere, at the per-row levels.* The lifted residual is (r, ρ_x − ρ̄) with ρ_x = √(Ξ² − ‖x‖²) and ρ̄
  its mean over the cluster, and the lifted offset is (Δ, −αρ̄). For any coupling,
  E⟨lifted offset, lifted residual⟩ ≤ F + √(E α²·ρ̄²·Var_c ρ_x), by floors B1 (b) on the first n coordinates and
  Cauchy–Schwarz on the last. F of the lifted problem is the largest such expectation, so the lift raises F by at most
  that term, and by nothing at α = 0 or in a cluster of equal norms. [proved, unrefereed, given B1 (b) and (c) of
  `program/floors/CLAIMS.md` §9]
- *At the key.* The figures of cell F.
- *In the meaning of "exact".* The index's exact score is the score of the stored f16 row. After the Euclidean lift
  the coordinate −‖x‖²/2 is itself rounded to f16, so the exact score is no longer the distance of the stored x, by
  up to about 2⁻¹²‖x‖² [sketch: gap named: the bound is f16's relative precision applied to one coordinate, not
  derived from the build]. A native row scalar recomputed from the stored row at the full-vector step has no such
  term (stage 2 design, §1.3).
- *Euclidean, native, with a coarse scalar.* If ‖r‖² is stored to few bits its half-step adds to every interval. A
  joint floor for the pair (code of r, code of ‖r‖²) is not in chapter 2: the offset on the scalar is the constant
  −½, not Gaussian, which is the setting of Conjecture 2.9.3. [conjecture]
- *Hamming.* Residuals of binary rows have no density, so Theorem 2.2.1 is vacuous. The certificates are sound, but
  a binary corpus needs another floor, and probably another index.

**H, the error law.** The proof of Lemma 3.2.1 uses the rotation of the block y, a codeword that is a function of Ry,
and an offset fixed independently of ω. The offsets of table 3a are functions of the query and the cluster. So the law
holds with the same constants. [proved, unrefereed]

**I, J, the shells.** Lemma 4.3.1 and Proposition 4.3.2 are order statistics of real scores. Theorem 4.3.4 needs the
scores bounded above, which holds for a distance (the score is at most that of distance zero) and for a bounded
kernel. For inner products with unbounded norms it fails in the favourable direction. [model] Let the row norms be
independent of the directions with a Pareto tail of index a_P, let c be the cosine of a random row to q, and let a
level's slack be a share ε of ‖q‖‖x‖ (a width proportional to the row's scale, as the item scale η gives). Then the
number of rows above s is asymptotically C·E[c₊^(a_P)]·s^(−a_P) (Breiman's lemma), and the expected shell at the
k-th threshold holds k·(E[(c + ε)₊^(a_P)]/E[c₊^(a_P)] − 1) rows for every N: an exponent of 0 where bounded scores
give 1. The constant is large when ε exceeds the typical cosine. This is the known ease of inner-product search on
rows of skewed norm (LEMP, FEXIPRO) in the notes' terms.

**K, L, M, the order.** Lemma 6.2.1 is linearity of expectation. For MaxSim it fails: the unit of recall is a
document and the unit of reading a cluster of token rows, and a document is scored only when the rows that carry its
n_q maxima have been read, so the value of a set of clusters is not a sum over its members. σ_c(q)² = qᵀΣ_c q is the
variance of a linear function; for a score with a row scalar it is the variance of q⁺·x⁺ + b_x, which needs the
covariance of (x⁺, b_x): one more vector, Cov_c(x, b_x), and one scalar, Var_c(b_x), per cluster. (The replays of
chapter 6, §6.11 on sift-128-euclidean used each cluster's exact μ_c and σ_c of the scores q·x − ‖x‖²/2, so they
already contain this.) Theorem 6.6.1's shift q′ = b·q + v changes a Euclidean answer unless b = 1: only the
translation survives.

**MaxSim.** For unit tokens each q_i·x is a cosine and every per-row result holds per (query token, row). The score of
a document is s(𝒬, 𝒟) = Σᵢ h_𝒟(qᵢ), a sum of support functions of the document's token set. D3 states how the
certificates compose. Chamfer distance is the same sum with the Euclidean per-token score.

**Wasserstein.** On the line W₂ is the L² distance of quantile functions, and a sliced Wasserstein distance is an
average of such, so both are Euclidean after an explicit lift [sketch: gap named: the discretisation of the quantile
function adds an error I have not bounded]. In dimension two and above W₂ does not embed in a Hilbert space, so only
the triangle inequality is left: cell F with the key d(x, m).

## 4. What the general view gives back

### 4.1 Sharp pivot bounds, and a cut that is not sharp

**The literature's bounds in the notes' language.** A metric space has the **four-point property** when every four
points embed isometrically in ℝ³ (Connor, Vadicamo, Cardillo and Rabitti call such spaces supermetric). Every space
that embeds in a Hilbert space has it, and the unit sphere with the chordal distance √(2 − 2q·x) is one. Four bounds
of that literature are stated here.

- *One pivot* (the triangle inequality for angles; Schubert 2021, [cited] in chapter 1, §1.10). For unit p,
  q·x ≤ (q·p)(x·p) + √(1 − (q·p)²)·√(1 − (x·p)²). With p = m̂ this is the annulus bound, Lemma 1.7.2 (i), and
  Proposition 1.8.1 proves it is the exact range.
- *Several pivots* (the n-simplex projection of Connor, Vadicamo and Rabitti; the projection bounds of Thordsen and
  Schubert, arXiv:2209.12485). For orthonormal e₁, …, e_k spanning the pivots,
  |q·x − Σᵢ (q·eᵢ)(x·eᵢ)| ≤ √(‖q‖² − Σᵢ (q·eᵢ)²)·√(R² − Σᵢ (x·eᵢ)²). It is the exact range of q·x given those 2k + 2
  numbers when n ≥ k + 2, by the construction in the proof of Proposition 1.8.1. A deterministic level in exact
  orthonormal coordinates with unit weights is this bound with k the number of coded coordinates and the stored norm
  as the remainder; the weights, the dual basis and the codes go beyond it.
- *Hilbert exclusion.* A row assigned to the nearer of two centres lies on its side of the bisecting hyperplane.
  For assignment by largest cosine to a centre direction this reads p̂·x ≤ m̂·x = â when the anchor p̂ is another
  centre's direction: a cap on the anchor coordinate that costs nothing to store and is linear in the key. The table's
  hi_c is a cap that does not depend on the key. Neither contains the other: exclusion is the tighter one for a row
  whose key is below hi_c. Being linear in (â, u), it is one more halfspace cutting Theorem K's convex set, so it
  can be added to Proposition S (b) without losing the sorted range [proved, unrefereed, as algebra]. It holds only
  if the build assigns every row to its nearest stored centre, which the notes do not state and a build would have to
  assert. I did not measure how often it binds.
- *The Ptolemaic bound* (Hetland, Skopal, Lokoč and Beecks) bounds d(q, x) from the same five distances as the
  two-pivot simplex bound. That bound is the exact range, so Ptolemy's is never tighter [proved, unrefereed, by
  exactness].

**Where the index stands.** The annulus bound equals the sharp one-pivot form. The cluster cut and the second key
bound do not equal the sharp forms for the data they use, and both can be made to at no cost.

**Proposition S** (the best β). [proved, unrefereed] In the setting of chapter 1, §1.7, let p̂ be a unit anchor with
lo_c ≤ p̂·x ≤ hi_c and ‖x‖ ≤ R for every row of cluster c, and let β₀ = q·p̂, ρ = ‖q − β₀p̂‖.

(a) *The cut.* Every row of the cluster satisfies

    q·x ≤ β₀ū + ρ√(R² − ū²),    ū = the point of [max(lo_c, −R), min(hi_c, R)] nearest to u* = β₀R/√(β₀² + ρ²).

For n ≥ 2 this is the supremum of q·x over {x : ‖x‖ ≤ R, lo_c ≤ p̂·x ≤ hi_c}. The index's bound β̄_c + ρR exceeds it
by at least ρ(R − √(R² − ū²)). When β₀ > 0 and 0 < hi_c < u*, it equals Proposition 1.7.1's bound
β·hi_c + ‖q − βp̂‖·R at β = β₀ − ρ·hi_c/√(R² − hi_c²), which is positive and below β₀.

(b) *The key bound.* Let p̂ ≠ ±m̂, and c₀, s₀, p̂′, b′, ρ″ as in §1.2. For a row of key â write
w = √(R² − â²), u′_lo = max((lo_c − c₀â)/s₀, −w), u′_hi = min((hi_c − c₀â)/s₀, w). If u′_lo > u′_hi no row has that key.
Otherwise

    q·x ≤ U♯(â) = (q·m̂)â + b′ū′ + ρ″√(w² − ū′²),    ū′ = the point of [u′_lo, u′_hi] nearest to b′w/√(b′² + ρ″²).

For n ≥ 3 this is the supremum of q·x over 𝒮(â) = {x : ‖x‖ ≤ R, x·m̂ = â, lo_c ≤ p̂·x ≤ hi_c}.

(c) *It dominates and it is concave.* U♯(â) ≤ U₁(â) and U♯(â) ≤ U₂(â) for the U₂ of every β. U♯ is concave on the
interval of keys that occur. The lower bounds L♯, obtained by applying (a) and (b) to −q, are convex.

(d) *The sorted range.* Lemma 1.7.4 holds with I_U = {U♯ ≥ t} and I_L = {L♯ < t}.

*Proof.* (a) Write x = u·p̂ + x_⊥ with x_⊥ ⟂ p̂, so ‖x_⊥‖² ≤ R² − u² and q·x = β₀u + (q − β₀p̂)·x_⊥ ≤ β₀u + ρ√(R² −
u²). The right side is concave in u, with its maximum over [−R, R] at u*, so over an interval it is largest at the
nearest point to u*. It is attained by x_⊥ parallel to q − β₀p̂, which needs n ≥ 2. The index's bound is β₀u_e + ρR
for the end u_e ∈ {lo_c, hi_c} with the larger β₀u_e, and β₀u_e ≥ β₀ū, which gives the gap. For the last claim put
g(β) = β·hi_c + R√(ρ² + (β₀ − β)²) for β ≥ 0. Its derivative vanishes where (β₀ − β)/√(ρ² + (β₀ − β)²) = hi_c/R, that
is at β₀ − β = ρ·hi_c/√(R² − hi_c²), and there √(ρ² + (β₀ − β)²) = ρR/√(R² − hi_c²), so g = β₀hi_c − ρhi_c²/√(R² −
hi_c²) + ρR²/√(R² − hi_c²) = β₀hi_c + ρ√(R² − hi_c²). The condition hi_c < u* is β₀²(R² − hi_c²) > ρ²hi_c², which is β
> 0.
(b) Write x = âm̂ + u′p̂′ + x″ with x″ orthogonal to m̂ and p̂′. Then ‖x″‖² ≤ w² − u′², p̂·x = c₀â + s₀u′, and
q·x = (q·m̂)â + b′u′ + q″·x″ ≤ (q·m̂)â + b′u′ + ρ″√(w² − u′²). The table's constraint is u′ ∈ [(lo_c − c₀â)/s₀,
(hi_c − c₀â)/s₀]. The right side is concave in u′ with its maximum at b′w/√(b′² + ρ″²), and it is attained by x″
parallel to q″, which needs a third dimension.
(c) U₁(â) and U₂(â), for any β, are upper bounds for q·x on 𝒮(â): the proof of Lemma 1.7.2 uses nothing else about
the row. U♯(â) is the supremum over 𝒮(â). Concavity is Theorem K with key â, unknown part (u′, x″), and
𝒞 = {â² + u′² + ‖x″‖² ≤ R², lo_c ≤ c₀â + s₀u′ ≤ hi_c}, a ball cut by a slab.
(d) Lemma 1.7.4 uses of U₁ and U₂ only that each is an upper bound with an interval as superlevel set. ∎

**What the proposition says about the notes.** Proposition 1.7.1 and Lemma 1.7.2 (ii) are stated for any β, and the
index takes β = q·p̂. Their soundness for every other β is already the referee's restatement: what it needs is
ρ_⊥ ≥ ‖q − βp̂‖. The sharp bounds are the infimum over β of the statements as they stand [computed:
`beta_check.py` finds the infimum over a grid of β within 10⁻¹⁰ of (a) and of (b) on 400 instances; the general
identity is the support function of an intersection as an infimal convolution, Rockafellar, Corollary 16.4.1, cited
from memory as in floors B4a]. So there are two ways to use it. The first is the closed forms (a) and (b), which need
their own rounding analysis. The second is the built code path with two or three values of β per (query, cluster)
in place of one, intersecting the intervals: U₁ is U₂ at β = 0, the index's U₂ is β = β₀, and the β of (a) is a
third. That second way needs no new proof.

*Checked.* [computed] `sharp_check.py`: 4,000 random instances, n = 4 to 11, 160,000 rows: no row above U♯, U♯ never
above min(U₁, U₂), the supremum attained to 4·10⁻¹⁵, U♯ concave in every instance, and the cut of (a) never above the
index's (mean gap 0.19 in score on those instances, which are not shaped like data).

*Effect size.* [model: synthetic] `sharp_effect.py`: n = 96, 48,000 unit rows in 128 spherical k-means clusters drawn
around a common direction (a cone, as embeddings are), 60 held-out in-distribution queries, every centre direction an
anchor, the query's nearest anchor used. Rows not certified out (upper bounds only), as a share of the corpus:

| Data (mean cosine of two rows; rms residual) | Answer | Range alone | Built: cut, U₁, U₂ | Sharp: (a), U♯ | Built form at β ∈ {β₀, β of (a), their mean} | Clusters the cut alone does not skip: built → sharp |
|---|---|---|---|---|---|---|
| 0.28; 0.51 | 0.01% | 13.3% | 1.54% | 1.14% | 1.16% | 51% → 28% |
| | 0.1% | 21.5% | 2.92% | 1.93% | 1.96% | 65% → 43% |
| 0.46; 0.45 | 0.01% | 20.3% | 2.88% | 1.73% | 1.76% | 87% → 48% |
| | 0.1% | 29.6% | 5.60% | 3.85% | 3.91% | 93% → 67% |
| 0.61; 0.38 | 0.01% | 23.0% | 2.44% | 1.50% | 1.52% | 96% → 40% |
| | 0.1% | 32.8% | 4.85% | 3.03% | 3.12% | 98% → 58% |
| 0.45; 0.59 (clusters overlap) | 0.01% | 98.4% | 95.0% | 93.4% | not run | 100% → 100% |
| | 0.1% | 99.5% | 98.5% | 98.1% | not run | 100% → 100% |

The rows counted are non-matching rows. Where Part II decides most rows, the sharp form leaves 26% to 40% fewer of
the rest (a third seed of the second shape gave 36% and 37%), and three values of β recover nearly all of it. Where
Part II decides almost nothing the sharp form removes under 2% of the rest. The data is synthetic, and the
real figures of chapter 1, §1.7 (13.8 / 23.2 / 47.8 / 84.2% undecided for item queries with the table) lie between
the two regimes, so the gain on real data is not known. For OOD queries β₀ is small and no gain is expected.

### 4.2 Negative type: which metrics the apparatus reaches after a transform

Schoenberg's theorem: a metric space (X, d) embeds isometrically in a Hilbert space exactly when d² is conditionally
negative definite, and d is **of negative type** when d itself is, in which case √d is a Hilbert distance. In the
notes' terms a metric of negative type is d(q, x) = k(q, q) + k(x, x) − 2k(q, x) for a positive definite kernel k, so a
threshold on d is a threshold on k and a half-width h for k is a half-width 2h for d: the transform costs nothing in
width. What it costs is the explicit lift.

- *Explicit lift, so table 3a applies.* Hamming distance (the squared Euclidean distance of binary vectors);
  Euclidean distance; the Hellinger distance (rows √x); ℓ₁ on coordinates quantised to L levels (a unary code of n·L
  bits, which is Hamming).
- *Negative type with no explicit lift.* ℓ_p for 1 ≤ p ≤ 2 on real coordinates; hyperbolic distance (Faraut and
  Harzallah), for which the Lorentz lift is the better route; the angle between unit vectors; Jaccard distance;
  the square root of the Jensen–Shannon divergence. These go through landmarks (cell A of table 3b), at the price of
  the term ρ_q ρ_x that no stored byte narrows. Jaccard does better through its own affine form (§3.2).
- *Not of negative type.* ℓ_p for p > 2 in dimension 3 and above, ℓ_∞, W₂ in dimension two and above, edit distance.
  Only the triangle inequality is left.

### 4.3 A norm against its dual: already answered by the floors track

The brief asks for the certificate in the language of a dual pair of normed spaces, and whether a non-Euclidean pair
ever beats the geometric-mean metric. `program/floors/CLAIMS.md` §§9 to 12 (B1 to B4, with a referee's report, not yet
in the chapters) answers most of it:

- B2a, B2b: for Gaussian Δ and r, no norm with its dual, and no bound of product form a(Δ)·b(r), has a smaller
  root-mean-square or a smaller mean than the M-ellipsoid, M = Σ_Q⁻¹ # Σ_R; B2c extends the statement for norms to
  scale mixtures of Gaussians. The argument is M·M* ≥ 1 after the change of variables that makes the two laws one.
  This also settles chapter 1's Editor's query 1: in the Gaussian model the dual pair does minimise the mean width
  itself.
- The counter-example for laws far from elliptical is there too: offsets on ±e₁, ±e₂ against residuals on
  ±(e₁ ± e₂)/√2, where ℓ₁ against ℓ_∞ certifies 1/√2 and every ellipsoid certifies 1.
- B4a: several stored norms are an intersection of bodies and the bound an infimal convolution. B4b: one metric for a
  mixture of query families.

Three things this proposal adds.

1. *The support table is the non-Euclidean half the index already has.* The extremes lo_c ≤ p̂·x ≤ hi_c are a slab, a
   polyhedral body, and Lemma 1.7.2 (ii) is the infimal-convolution split of B4a item 1 between that slab and the
   key's ball, taken at one value of β. Proposition S is its exact value.
2. *A key can force the pair.* For KL the stored divergence bounds ‖r‖₁, and the pair is ℓ₁ against the oscillation
   seminorm (§3.2, cell B).
3. *The exact optimum over all norm pairs, for laws that are not elliptical.* B2 leaves it open ("what is not
   claimed"). I believe it is a Hellinger–Kantorovich problem; this is direction D5.

Type, cotype, the ℓ-position and M-ellipsoids, which the brief mentions, enter only through M·M* ≥ 1 and its equality
case; I found no use for the rest.

### 4.4 Invariance: what plays the part of Haar measure

`program/rotations/CLAIMS.md` already has the general statement (H1: under Haar measure on a closed subgroup the
error given Ry is invariant under the stabiliser of y) and the classification (H5: the only proper connected subgroups
of SO(n) transitive on orthonormal pairs are G₂ at n = 7 and Spin(7) at n = 8, [cited, unchecked] there), and chapter
3, §3.11 has the exact condition and the case of finitely many rotations. For the geometries of the brief:

- *The group needed is that of the coding block, not of the score* (§2). For hyperbolic rows coded in the centre's
  frame the block is a Euclidean ℝⁿ, the rotations are orthogonal, and Lemma 3.2.1 holds as it stands.
- *The Lorentz group* is not compact and has no invariant probability measure, so there is no "random boost". Its
  part is deterministic: it moves the centre to the base point.
- *Permutations and sign flips*, the symmetries of ℓ₁, ℓ_∞ and the Hamming cube, are a finite group. Proposition
  3.11.2 applies: for almost every y the rotation is a function of Ry, so nothing is random given the code, and no
  law of Lemma 3.2.1's form holds for every codebook. Chapter 8, §8.5 records the failing inputs for sign–Hadamard
  rounds.

So no geometry in the brief's list has a second group that carries the guarantee, and for the affine class none is
needed.

## 5. Candidate directions, best first

### D1. Sharp Part II: the best β, and one key lemma for every quadric

**The idea.** Use Proposition S: replace the one value β = q·p̂ in the cluster cut and in the table-plus-remainder
bound by the best value, or by two or three values. State the sorted range once, as Theorem K, so that the same proof
serves cosine, Euclidean distance and hyperbolic distance.

**Statements.** Theorem K and Proposition S, both [proved, unrefereed] above. Target for a referee: Proposition S (b)
restated for the stored key and outward-rounded constants, as Lemma 1.7.4 was. An extension: with the j nearest
anchors in place of one, the exact range of q·x on the ball cut by j slabs and the key's hyperplane is concave in the
key by Theorem K, and it is a convex programme in j variables per cluster; each anchor's bound alone is already
sound, and the table already holds every (anchor, cluster) pair. Whether more than one anchor pays is not known.

**Why it would be new.** The mathematics is not: (a) is Schubert's inequality with an interval for x·p, and (b) is a
two-pivot simplex bound. What is new is that the notes' own statements contain both once β is freed, that the interval
data of a support table keeps the bound concave so that the sorted range survives, and Theorem K as the common form.
The survey of chapter 1, §1.10 judged the concave-above, convex-below lemma "possibly new and small"; Theorem K says
what it rests on.

**What it buys.** For cosine: fewer candidate rows and more clusters skipped unread for in-distribution queries, in
exact threshold and k-NN queries and wherever the approximate mode reads a cluster on the index path (chapter 6,
§6.8, step 5). For the wider class: the sorted range for Euclidean and hyperbolic rows with a support table, which the
stage 2 design has only for the triangle form.

**What the index stores or changes.** Nothing is stored. `support_pre` (q.rs line 3009) uses the β of (a).
`cut_params2` (line 923) computes two more (rm, rp) pairs and `sorted_range2` (line 942) intersects two more
`sup_set` and `inf_set` intervals.

**The prize.** Tied to chapter 1, §1.7, Measured: the table took the undecided share of item queries from
30.9 / 44.8 / 72.7 / 97.7% to 13.8 / 23.2 / 47.8 / 84.2% at answers of 0.01 / 0.1 / 1 / 5%. On synthetic data the sharp
form removes a further 26% to 40% of what the built form leaves in the regime of the first two columns and under 2% in
the regime of the last (§4.1). My guess for the real figures is 5% to 25% fewer candidate rows for in-distribution
queries at answers up to 0.1%, nothing for OOD queries, and a rise in the clusters skipped by the cut alone, which
saves the per-cluster set-up that the headroom audit ranks fourth. [conjecture]

**Prior art.** Schubert (SISAP 2021), [cited] in `theory/related-work.md` [38]. Thordsen and Schubert, "On projections
to linear subspaces" (SISAP 2022, arXiv:2209.12485): bounds from projection on the span of several pivots; they report
that more pivots do not always pay [search summary]. Connor, Vadicamo and Rabitti's n-simplex projection, and Connor,
Vadicamo, Cardillo and Rabitti on the four-point property; Hetland, Skopal, Lokoč and Beecks on Ptolemaic indexing.
TRIM (arXiv:2508.17828) and Tribase use triangle-inequality pruning in inverted files [title and abstract only].

**Cheapest falsification.** `research/groupings/scripts/measure.py` forms the table bound at β = q·p̂ (lines 99 to
101). Add the β of (a) and the midpoint, take the minimum of the upper bounds and the maximum of the lower, and rerun
the K = 1,000 table of `research/groupings/REPORT.md` §3.1. If the undecided share of item queries moves by less than
5% of itself at the 0.01% and 0.1% answers, drop D1. No build is needed.

**Risks.** The gain may be small on real embeddings, whose clusters overlap more than the synthetic ones. The cut and
the range are a small part of an approximate query's work. Three intervals per cluster cost three closed-form
solutions where there is one. The rounding bounds under the roots (§1.9, defect 2) must be recounted for ‖q − βp̂‖²
at β ≠ q·p̂, where the difference no longer cancels in the same way.

### D2. The transfer theorem: Euclidean distance and inner products first

**The idea.** State once what table 3a says: for a score affine in a lifted row, chapters 1 to 3 hold with the
offset q⁺ − αp, the residual of the lifted row and the stored bracket of cell A; Part II holds through Theorem K;
chapters 4 and 6 hold with the three changes of cells J, L and M. Then carry Euclidean distance and inner products
through, natively at the key.

**Statements.**

- *Transfer.* [proved, unrefereed, cell by cell in §3.2; to be written as one theorem and refereed] Every result of
  rows A, C, D, H, I and K of table 3a, and of row G when the residual has a density, holds with Δ = q⁺ − αp, r the
  residual of x⁺, and Σ_Q, Σ_R their second moments.
- *Keys.* [proved, unrefereed] Theorem K, with the table of cases.
- *The cost of the lift.* [proved, unrefereed] F of the lifted problem is at most F + √(E α²·ρ̄²·Var_c ρ_x).
  [conjecture] At B bits the water-filling floor of the lifted problem exceeds the native one by at most one term
  √min(γ_ρ, θ) with γ_ρ ≤ E α²·ρ̄²·Var_c ρ_x.
- *Shells for inner products.* [model] The statement of §3.2, cells I and J.

**Why it would be new.** For Euclidean distance it is not: the stage 2 design has the decomposition, the sorted
range by ‖r‖ and the list of places that use unit norm. New here: the decomposition as the Bregman three-point
identity with the offset in the dual space; Theorem K, which gives the Bregman and hyperbolic sorted ranges and the
two-key form for inner products; the hyperbolic case through the boost; the measured cost of the lift; the shell
statement for skewed norms.

**What it buys.** For cosine, nothing in work. It removes "Non-unit vectors and L2" from chapter 7's open list in
theory, and it shows that the lift to the sphere, which would let the built index serve the other scores unchanged, is
sound everywhere and expensive only at the key.

**What the index stores or changes.** Euclidean: one stored scalar per row, ‖r‖² (the stage 2 design puts it in level
0, 7 B in place of 3 B), rows sorted by it, and per cluster Cov_c(x, ‖x‖²) and Var_c(‖x‖²) for σ_c. Inner product: the
row norm, a norm bucket per row or per sub-range of a cluster, and R per bucket. The fixed-point allowances sized for
unit rows (stage 2 design, §1.8 d and e) must be re-derived relative to ‖q‖·max‖x‖.

**The prize.** Scope: two scores that every vector index is asked for. In work, a guess only: the per-row levels
cost what they cost for cosine, and Part II costs what the native columns of `lift_check.py` show.

**Prior art.** The stage 2 design; `research/design-review/REPORT.md` §2 item 12. Reductions: Bachrach and others
(RecSys 2014); Neyshabur and Srebro (ICML 2015); Shrivastava and Li (2014). Norm partitioning: LEMP, FEXIPRO ([cited]
in chapter 1, §1.10). Bregman: Banerjee and others (JMLR 2005); Cayton (ICML 2008); Nielsen, Boissonnat and Nock on
Bregman Voronoi diagrams. Hyperbolic: Nickel and Kiela (2017, 2018); Law and others (2019) on the Lorentzian distance;
Wu and Charikar (2020) on nearest-neighbour search for hyperbolic embeddings.

**Cheapest falsification.** On the sift-128-euclidean dump of chapter 6, §6.11, in numpy: (i) the share of rows
the native key bound and the lifted key bound leave, as in `lift_check.py`; (ii) F and the lifted F from the two
second-moment matrices of one group. If the lifted key bound is within 1.2 times the native one on real data, use the
lift and stop.

**Risks.** The re-derivation of the float allowances is the real work, and it is engineering, not mathematics. Norm
buckets interact with the cluster layout. The Gaussian model of the floors is less plausible for offsets with a
constant coordinate.

### D3. Late interaction: MaxSim as a sum of support functions

**The idea.** A late-interaction corpus is a corpus of unit token rows, each tagged with its document. Run the index
on the token rows, one threshold query per query token, and compose the certificates.

**Statements.** Let s(𝒬, 𝒟) = Σᵢ h_𝒟(qᵢ), and let [L_ℓ(i, x), U_ℓ(i, x)] be the level-ℓ interval for qᵢ·x.

- *M1, composition.* [proved, unrefereed] If every interval used is sound, then
  Σᵢ max_{x∈𝒟} L_ℓ(i, x) ≤ s(𝒬, 𝒟) ≤ Σᵢ max_{x∈𝒟} U_ℓ(i, x). *Proof.* max and sum are non-decreasing in each
  argument. ∎ A row whose upper bound for token i is below another row's lower bound in the same document can be
  dropped for that token.
- *M2, a certified centroid interaction.* [proved, unrefereed] If 𝒞(𝒟) is the set of clusters that hold a token of
  𝒟, then s(𝒬, 𝒟) ≤ Σᵢ max_{c∈𝒞(𝒟)} U_c(qᵢ), with U_c the cut's upper bound (Proposition 1.7.1, or S (a)).
  *Proof.* h_𝒟 ≤ max_c h_c. ∎ It needs only the list of clusters per document, which PLAID stores.
- *M3, completeness.* [proved, unrefereed] Run the exact threshold query of token i at tᵢ, and let vᵢ(𝒟) be h_𝒟(qᵢ)
  if it returned a token of 𝒟, and tᵢ if not. Then s(𝒬, 𝒟) ≤ Σᵢ vᵢ(𝒟) for every document, and a document that no
  query returned has s < Σᵢ tᵢ. So the
  top k are among the returned documents once Σᵢ tᵢ is at most the k-th best exact score found. *Proof.* A token row
  not returned for i scores below tᵢ. ∎ This is the threshold algorithm of Fagin, Lotem and Naor with a threshold
  query as sorted access, and it makes XTR's imputation a sound bound.
- *M4, the events to pay.* [proved, unrefereed, by the proof of Theorem 3.6.1] In the algorithm class of Theorem
  3.6.1 with documents as entities, a document dropped only by Σᵢ max_x U_ℓ(i, x) < t̂, and no randomised lower bound
  used, Pr_ω[result wrong] ≤ k·n_q·L·δ. *Proof.* If the upper bounds of the n_q rows that carry the maxima of a true
  top-k document all hold, its bound is at least its score, which is at least t̂. ∎ The union is over k·n_q rows, not
  over the token corpus. Against a single-vector k-NN it grows by the factor n_q, which at n_q = 32 adds about
  2·ln 32 ≈ 6.9 to c², or about 0.5 to a constant near 6 [computed from c² ≈ 2·ln(1/δ), not from chapter 3's exact
  tails].
- *M5, pooled offsets.* [proved, unrefereed] If one row carries the maximum for the query tokens of a set I, its
  contribution is (Σ_{i∈I} Δᵢ)·r, one pairing, and Proposition 1.2.1 and Lemma 3.2.1 apply to the summed offset, whose
  norm is at most Σ‖Δᵢ‖.
- *M6, no root-sum-square across rows under one rotation.* [proved, unrefereed] Two rows with equal blocks have equal
  codes and equal errors E, so their errors against offsets Δ₁, Δ₂ add to (Δ₁ + Δ₂)·E, which for parallel offsets has
  the spread of the linear sum. With rotations drawn independently for the two rows the two terms are independent
  given the stored scales, and chapter 3's constants for several blocks apply to the pair as to two blocks.
- *M7, how deep each token's query should go.* [model] Minimising Σᵢ N·F̄ᵢ(tᵢ) subject to Σᵢ tᵢ fixed gives
  fᵢ(tᵢ) equal for all i: equal densities at the thresholds, not equal counts. Under Gaussian tails with log-normal
  spreads, equal counts read 1.02, 1.08 and 1.18 times the rows of that optimum at log-spreads 0.2, 0.4 and 0.6
  (`maxsim_alloc.py`). The gain is small.

**Why it would be new.** The pieces are known: interval arithmetic, the threshold algorithm, imputation in XTR,
centroid interaction in PLAID. I found no late-interaction system whose answer is certified, and Col-Bandit
(arXiv:2602.02827), the nearest, prunes with statistical intervals and says of hard bounds that they are too loose
[search summary]. M4, M5 and M6 use chapter 3 and have no counterpart there. A cost law for documents (shells of
documents, work in token rows) and the order (Lemma 6.2.1 fails) are open.

**What it buys.** For cosine, nothing. For the wider class, an exact and certified late-interaction search on the
index as built, since tokens are unit vectors.

**What the index stores or changes.** A document identifier per token row and the list of clusters per document. If
M6's independent rotations are wanted, a rotation class per row and one rotation per class and block, which
multiplies the per-group set-up; I would not build that first.

**The prize.** A guess: no figure in the chapters bears on it. Half-widths add over query tokens (cell C), but so do
the gaps between documents, so the bytes per row should be near the single-vector case.

**Prior art.** ColBERT; PLAID; XTR; WARP; MUVERA; DESSERT; Col-Bandit; Fagin, Lotem and Naor (2001); Quick-Combine
(Güntzer, Balke and Kießling, 2000), which advances the list whose scores fall fastest and so anticipates M7.

**Cheapest falsification.** On any public ColBERT token dump, outside this container: for 100 queries compute the
exact per-token score tails, the thresholds tᵢ of M3 at k = 10, and the token rows returned, against the rows PLAID or
XTR score at equal recall. If M3 needs more than a few times those rows, exact late interaction is not competitive and
only M2 is worth keeping.

**Risks.** M3's thresholds may sit so low that every token query returns a large share of the corpus: a sum of n_q
maxima is less selective per term than one cosine. The order of chapter 6 does not carry over. The document-level
bookkeeping is a different engine from the row-level one.

### D4. Curved scores: certificates through the gradient at the centre

**The idea.** For a score that is not affine in a lift, keep the apparatus for its linear part at the cluster's
centre and pay for the curvature with a term the key bounds.

**Statements.** [proved, unrefereed] (i) *Lipschitz.* If |f(q, x) − f(q, x′)| ≤ L(q)·d(x, x′) for a metric d known at
build, then f(q, x) ∈ f(q, m) ± L(q)·d(x, m): a cluster-level bound, monotone in the stored d(x, m), so rows sorted by
it are decided in a prefix (the form of Proposition 1.7.5). (ii) *Lipschitz gradient.* The Taylor bound of §3.2, cell
A: the offset is ∇ₓf(q, m) − αp, every per-row result holds for it, and ½β‖r‖² is added to every half-width.
(iii) *Kernels.* The landmark bound of §3.2.

*Remark* (the least regularity). A bound from the centre that holds for every row of a cluster, and narrows as the
cluster does, is a modulus of continuity of f(q, ·) in the metric that measures the cluster. So uniform continuity in
x, in a metric known at build, is the least a cluster-level bound needs, and a Lipschitz constant per query is the
form in which it can be used: (i) is then the whole of Part II, and Part I needs (ii).

Target, [conjecture]: for a two-layer network f(q, x) = wᵀσ(W_q q + W_x x) with ReLU σ, the score is affine in x on
each activation region, and a row whose prefix code places it inside one region, with a certified margin, has an exact
affine certificate there.

**Why it would be new.** Lipschitz pruning is the oldest idea in metric search. The use of the gradient at the centre
as the offset, so that the dual basis, the floors and the error law apply to a non-bilinear score, I have not seen.

**What it buys.** For cosine, nothing. For the wider class, an entry for learned similarity functions and kernels.

**What the index stores or changes.** Per (query, cluster), one gradient evaluation of the model. Per row, d(x, m).
The curvature term ½β‖r‖² is about 0.07β at the rms residual 0.3765 of chapter 1, §1.8, so it needs small β or much
finer clusters.

**The prize.** A guess, and probably small where β is not small.

**Prior art.** Nyström approximation (Williams and Seeger, 2001); random features (Rahimi and Recht, 2007); mixture
of logits and other learned similarities in retrieval.

**Cheapest falsification.** Take one learned scorer that is in use, estimate β and L on sampled pairs, and compare
½β‖r‖² with the gap between the k-th and (k + 1)-th scores. If the curvature term exceeds the gap at the cluster sizes
of the notes, the direction is closed for that scorer.

**Risks.** It is a programme of its own, and the curvature floor may make it empty.

### D5. The best certificate over all norm pairs is a Hellinger–Kantorovich problem

**The idea.** Floors B2 shows that the ellipsoid is optimal for Gaussian laws and says nothing for laws far from
elliptical. The exact optimum over all norm pairs has a transport form, which would say for a given query set whether
a non-ellipsoidal certificate is worth building.

**Statement.** [sketch: gap named] Let μ̃_Q(A) = E[‖Δ‖²; the line of Δ in A] and μ̃_R(A) = E[‖r‖²; the line of r in A],
finite measures on the projective space of lines, with the angle as its metric. Then

    inf over 𝒦 of √(E‖Δ‖²_𝒦 · E‖r‖²_{𝒦°}) = ½(tr Σ_Q + tr Σ_R − HK²(μ̃_Q, μ̃_R)).

The left side equals ½·inf{∫a dμ̃_Q + ∫b dμ̃_R : a(Δ)·b(r) ≥ cos²∠(Δ, r)} over positive functions a, b of lines
[proved, unrefereed: scale a by λ and b by 1/λ to turn the product of the integrals into half their sum squared;
extend a and b to ℝⁿ as 2-homogeneous functions; replace b by sup_Δ cos²/a and a by the same transform of b, which
makes √a and √b a norm and its dual]. The right side equals the same infimum by the dual formula of the logarithmic
entropy-transport problem of Liero, Mielke and Savaré (Invent. Math. 2018), with potentials ξ = 1 − a, η = 1 − b. The
gap: I quote that dual formula from memory, a search did not confirm its exact form, and its hypotheses on the
potentials are unchecked. For two point masses both sides are ‖Δ‖‖r‖|cos ∠|. The value lies between the Wasserstein
and the Bures affinities:

    ½(tr Σ_Q + tr Σ_R − W₂²) ≤ the infimum ≤ F = ½(tr Σ_Q + tr Σ_R − d_Bures²),

the left by B2a and the right by the ellipsoid, and Gelbrich's inequality is the statement that the two ends are in
this order.

**Why it would be new.** The librarian found the Wasserstein end and the Bures end, and noted that the product form
must be compared with the same form on both sides (`program/library/theory.md` §2.2, item 4). The identification of
the product form's own dual with the Hellinger–Kantorovich problem is, as far as I know, not in the program's records
or the search literature.

**What it buys.** For cosine: a number, per group and query set, for what any single-norm certificate could gain on
the ellipsoid. If it is under 5% the question of other norms is closed for that data; if it is large for OOD queries
it says a body other than an ellipsoid (for example an ellipsoid cut by slabs along a few query directions, which is
the stored exact scalar of chapter 1, §1.2) is worth its bytes.

**What the index stores or changes.** Nothing, unless the number is large.

**The prize.** A guess: small. Floors B3 puts the gain of the best one-scalar certificate at 1% to 13% of F at the
measured kurtoses and shows the product form already has it.

**Prior art.** Liero, Mielke and Savaré; Chizat, Peyré, Schmitzer and Vialard on unbalanced transport and its
scaling algorithms; floors B1 to B4; Gelbrich (1990), [summary] in the library report.

**Cheapest falsification.** In 2 to 4 dimensions, compute both sides on random discrete laws by direct minimisation.
A mismatch refutes the statement. Then, in the 16 leading dual coordinates of one group, compute the three numbers for
the OOD offsets (text prompts) and the residuals.

**Risks.** Estimating a transport value from samples in high dimension is biased, so the number would be for a
projection. The result may only confirm that the ellipsoid is good enough.

## 6. Recommendation on scope

**First: Euclidean distance and inner products on rows of any norm.** They are what users of a vector index ask for
after cosine, and they change least. Chapters 2 and 3 need no change. Chapter 1 changes in Lemma 1.1.2 (two scalars,
or one for Euclidean distance at α = 1) and in §1.7 (Theorem K in place of Lemma 1.7.3; norm buckets for inner
products). Chapter 4 changes in one hypothesis and chapter 6 in σ_c. The repository has the Euclidean design already.
Carry them natively at the key: the lift to the sphere keeps every proof but, on the synthetic check, costs 1.2 to 2.3
times the candidate rows for inner products and up to 2.7 times for Euclidean distance. Use the lift only where a proof
is wanted before the native arithmetic is re-derived, and note that it changes what "exact" means for Euclidean
distance.

**Second: late interaction.** It is the fastest-growing use of a vector index, its tokens are unit vectors so the
index as built applies to them, and the new theory is in the composition (D3), where chapter 3 gives a union over
k·n_q rows. It needs a document-level layer that the notes do not have.

**Almost free, few users.** A fixed Mahalanobis metric (a change of variables). Bregman divergences in either argument
and hyperbolic distance in the Lorentz model are corollaries of D2 and worth a section each, not a programme.
Hamming distance is the cosine case in theory, but a binary corpus wants another engine and has no floor here.

**A programme of their own.** Kernels through landmarks and learned non-bilinear scores (D4): the linear part
transfers and the rest is a floor that bytes do not lower.

**Outside the theory.** ℓ₁, ℓ_p on real coordinates and Wasserstein distances keep the triangle-inequality form of
Part II and nothing of Part I, the floors or the randomised levels.

## 7. Ranking, and what I would do first

1. **D1, sharp Part II.** The only direction here with a gain for cosine. It is proved, costs nothing in bytes, and
   is falsified by one script change.
2. **D2, the transfer theorem, with Euclidean distance and inner products.** It answers the owner's question for the
   scores that matter most, mostly by reading the hypotheses the proofs already have.
3. **D3, late interaction.** New theory with a real use, and the largest uncertainty about cost.
4. **D5, the Hellinger–Kantorovich form.** A clean statement that would close the question of other norms; small
   prize.
5. **D4, curved scores.** Wide and probably shallow.

**What I would do first.** Run D1's test: add two values of β to `research/groupings/scripts/measure.py` and reread
the K = 1,000 table for item queries and for OOD queries. That is an hour, it uses data and scripts the repository
already has, and its result decides whether Proposition S goes to a referee or into chapter 8. In the same sitting I
would run D2's two numbers on the sift dump (the native against the lifted key bound, and F against the lifted F),
because they decide whether Euclidean distance is carried natively or by the lift. Then I would write the transfer
theorem as one statement with Theorem K and ask for a referee, since it is short and every later extension rests on
it. D3 I would start only after a token dump is at hand to test M3 on.

## 8. Checks run, points outside the lens, sources

### 8.1 Checks

The scripts are in the session's scratchpad,
`/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad/`, and are not part of the
repository. All are numpy, single thread, under a minute each.

| Script | What it checks | Result |
|---|---|---|
| `sharp_check.py` | Proposition S on 4,000 random instances, 160,000 rows | sound, dominant, attained to 4·10⁻¹⁵, concave [computed] |
| `beta_check.py` | (a) and (b) as the infimum over β of the built forms, 400 instances | agree to 10⁻¹⁰; the β of (a) to 2·10⁻¹⁶ [computed] |
| `sharp_effect.py` | effect on synthetic cone data, seeds 0 to 2, four shapes | the table of §4.1 [model: synthetic] |
| `quadric_check.py` | Theorem K's hyperbolic, Euclidean and KL rows; the three-point identity | no violation in 45,000 rows; identity to 7·10⁻¹⁶ [computed] |
| `lift_check.py` | native against lifted key bounds, inner product and Euclidean | the figures of §3.2, cell F [model: synthetic] |
| `maxsim_alloc.py` | M7 under Gaussian tails | 1.00, 1.02, 1.08, 1.18 at log-spreads 0, 0.2, 0.4, 0.6 [model] |

What was not checked: any figure on real data; the rounding of Proposition S's closed forms; the dual formula in D5;
the Bregman cell E; the claims about the literature, beyond four searches.

### 8.2 Points outside the lens

- **Chapter 1's Editor's query 1 has an answer in an unentered track.** Floors B2b shows that in the Gaussian model
  the dual pair minimises the mean width itself, over all norms. The chapter still says only the product of second
  moments is minimised.
- **One anchor per query.** The index picks the query's nearest anchor once and uses it for every cluster
  (chapter 1, §1.7, As built). The table holds every (anchor, cluster) pair, and each anchor gives a sound bound, so
  the minimum over the two or three nearest anchors is sound by the statements as they stand. Whether it pays is the
  same measurement as D1's.
- **The key at a statistical width was rejected because the key explains 4% to 20% of a cluster's score variance**
  (chapter 6, §6.12). U♯ uses the key and the anchor coordinate together. Whether a statistical form of U♯ explains
  enough to drop rows before the first level is not something this proposal tested; the headroom audit ranks that
  pass first.
- **Inner products on rows of skewed norm are not covered by Theorem 4.3.4**, and the shell law is more favourable
  there (§3.2, cells I and J). If the index is ever used for recommender-style data, chapter 4's conclusion "every
  fixed-slack level is asymptotically linear" should be stated with its hypothesis.

### 8.3 Sources read

`theory/README.md`, `00-notation.md`; `01-certificates.md` opening, §1.1 to §1.3, §1.7, §1.8, §1.10, Open;
`02-floors.md` opening, §2.1 to §2.3 (to Lemma 2.3.4); `03-randomised.md` opening, §3.1, §3.2, §3.6 (Theorem 3.6.1),
§3.11; `04-cost-laws.md` §4.2, §4.3; `06-approximate.md` opening, §6.1 to §6.6, §6.8, §6.11, §6.12, §6.23;
`07-open-problems.md` §7.1, §7.4; `08-ruled-out.md` table, §8.5; `program/library/theory.md` §1, §2;
`program/library/partition.md` §5; `program/floors/CLAIMS.md` §§9 to 12; `program/rotations/CLAIMS.md` (H1, H5, H6, by
search); `program/less-work/proposals/00-headroom-audit.md` §3; `research/design-studies/surge/stage2-design.txt` §1;
`crates/liminal/src/v2/q.rs` lines 923 to 970 and 3009 to 3028; `research/groupings/scripts/measure.py` lines 72 to
124. Web searches, four: Schubert's inequality and Thordsen and Schubert; exact MaxSim pruning (Col-Bandit); the
Hellinger–Kantorovich dual; projections on pivot subspaces.
