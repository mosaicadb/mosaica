# Chapter 1: a map (draft for review)

This is a working draft. Once agreed, its first three parts become the chapter's introduction, and its last part is the
plan for the rewrite. It changes no mathematics and no status tag.

## 1. The question the chapter answers

A query is a unit vector q and a threshold t. For every stored row x the index must decide whether q·x ≥ t, and it
must never decide wrongly. Rows are not stored as full vectors that the query reads in one go. Each row is stored as a
sequence of progressively finer descriptions, and reading each one costs bytes. The aim is to decide each row after
reading as little of it as possible.

Every step of the query works in the same way. From what it has read so far, it computes an interval
[lower, upper] that is guaranteed to contain q·x. Then:

- if lower ≥ t, the row is **in** (it certainly belongs to the answer);
- if upper < t, the row is **out** (it certainly does not);
- otherwise the row is **undecided**, and the query reads the next, finer description.

Such an interval is a **certificate**. This chapter covers the **deterministic** certificates, which hold whatever the
build's random seed ω was. Chapter 3 covers the randomised ones, which fail with small probability over ω. Almost
every result here does one of three jobs:

1. **Soundness.** A step's interval really contains q·x.
2. **Efficiency.** The step can be carried out cheaply, for example on one contiguous run of rows or in integer
   arithmetic.
3. **Design.** A choice is the best available, or no alternative could do much better.

## 2. What is stored

The chapter's examples use the index of `design/system.md`: 1M BioCLIP-2 image embeddings, n = 768, K = 999 clusters,
G = 64 groups.

- **Clusters.** Rows are grouped into K clusters. Cluster c has a centre m, stored at 8 bits per dimension, and each
  row is written x = m + r, with r its **residual**. Clusters are themselves grouped into G groups, and each group has
  its own basis for coding residuals (§1.4).
- **The support table.** For each cluster and each anchor direction p̂ (the index uses the centre directions as
  anchors), the build stores the smallest and largest values lo_c and hi_c of p̂·x over the cluster's rows.
- **The key.** Each row stores â = x·m̂, its component along its own centre's direction m̂ = m/‖m‖, in 16 bits. Rows
  are sorted by key within their cluster.
- **Deterministic levels** at 4, 8, 12, 16, 24 and 32 bytes per row. Each codes the residual more finely than the one
  before and stores a 4-bit code ν for the size of the error that remains (§1.3, §1.6).
- **Randomised levels** at 56, 96, 160 and 256 bytes (chapter 3).
- **The full vector** in f16, read last.

## 3. What a query does, and which result justifies each step

```
query q, threshold t
  │
  ├─ 1. cluster cut ................ Proposition 1.4
  │     whole clusters in or out, nothing read per row
  │
  ├─ 2. sorted range on the key .... Lemmas 1.5a, 1.5b, 1.5
  │     rows at either end of the sorted cluster in or out;
  │     the undecided rows are one contiguous run
  │
  ├─ 3. deterministic levels ....... §1.1 and §1.3, assembled in 1.10
  │     read 4 … 32 B of each undecided row
  │     evaluated in integers ...... §1.8, Theorem 1.19
  │
  ├─ 4. randomised levels .......... chapter 3
  │
  └─ 5. full f16 vector ............ end of §1.8
```

**Step 1: the cluster cut (§1.2, Proposition 1.4).** Split q into a part along the anchor p̂ and a remainder q_⊥. The
support table bounds the first part, and Cauchy–Schwarz (|u·v| ≤ ‖u‖‖v‖) bounds the second by ‖q_⊥‖·‖x‖. Together
they give one interval that holds for every row of the cluster. If that interval lies wholly above t, the whole
cluster is in; if it lies wholly below t, the whole cluster is out.

**Step 2: the sorted range (§1.2, Lemmas 1.5a, 1.5b and 1.5).** Inside a surviving cluster, the key alone bounds each
row. Geometrically, x lies at height â along m̂, and its remaining part has length at most √(1 − â²). Lemma 1.5a turns
this into an upper bound U(â) and a lower bound L(â). Lemma 1.5b shows that, as functions of the key, U is concave
and L is convex, so each of {U ≥ t} and {L < t} is a single interval of keys. Lemma 1.5 concludes that, in key order,
the undecided rows form one contiguous run, and the decided rows lie at its two ends. A query therefore reads one run
of each cluster and nothing else. Proposition 1.6 offers an alternative ordering, by the size of the coded residual.
It is implemented but not used in the measured index.

**Step 3: the deterministic levels (§1.1, §1.3).** The score splits into a known part and an unknown part.

- *Lemma 1.1.* For any number α, put Δ = q − αm. Then q·x = q·m + α·m·r + Δ·r.
- *Lemma 1.2.* The key determines m·r exactly, so after the key only Δ·r is unknown.
- *Proposition 1.3.* α affects only the width of the bound, never its soundness. Part (b) gives the α that makes the
  bound narrowest. Part (a) gives the α that makes Δ orthogonal to m, which is the choice chapter 3 needs.
- *Proposition 1.8 (weighted Cauchy–Schwarz).* After a level, r is known up to an error e. For any positive diagonal
  weights D, |Δ·e| ≤ ‖DΔ‖·‖D⁻¹e‖. The second factor is the stored 4-bit norm code, so one stored number bounds the
  whole unread part.
- *Lemma 1.9.* The coding basis is stored in int8, which adds a small extra error term.
- *1.10.* Putting these together gives the certificate the index actually uses. Its algebra is proved. Its
  floating-point allowances are justified only in code comments, so it is tagged [sketch: gap named].

**Step 3, in integers (§1.8).** The index does not evaluate 1.10 in floating point for each row. It decodes 32 rows at
a time with byte shuffles and 16-bit additions, then compares integer sums with per-row integer thresholds.
Theorem 1.19 shows that every integer **in** or **out** implies the real-valued certificate of 1.10. It is built from
five lemmas, each covering one place where integers stand in for real numbers:

- the table sums (Lemma 1.18);
- the thresholds (Lemma 1.18a);
- the margins (Lemma 1.18b);
- the 16-bit two-word compare (Lemma 1.20);
- overflow and saturation (Proposition 1.21′).

Proposition 1.22 extends the argument to the tables the default path builds by combining group and centre tables.

**Steps 4 and 5.** The randomised levels are chapter 3. The full-vector step is described at the end of §1.8, and its
float32 rounding bound has no written proof [sketch: gap named].

## 4. The design results: why these choices

These results do not decide any row. They explain why the steps above are built as they are, and how much better any
alternative could do.

**Limits of the cluster-level steps.**

- *Proposition 1.7 (§1.2).* Any bound that knows only the angles of q and of x to one representative direction has
  width 2 sin φ_q sin φ_x. That width is small only when both the query and the row are close to the representative.
  This is why steps 1 and 2 leave most rows undecided for text queries.
- *Proposition 1.15 (§1.5).* Knowing which of K cells a row lies in is worth at most log₂K bits of that row's code,
  however the cells are chosen.
- *A summary shared by many rows (§1.5, from Corollary 2.4).* B_s bits shared by N_g rows with independent residuals
  are worth at most B_s/N_g bits per row.
- *Proposition 1.16 (§1.5).* If the query may choose which of A summaries to read, it gains at most a term growing
  like √(2 ln A).
- *Remark 1.17 (§1.5).* To decide a whole group, its most extreme member must clear the threshold, whereas each member
  needs only its own score to clear. Certifying groups is therefore the harder target.

Together these are the reason the design decides rows one by one.

**The weights and the stored norm (§1.3).**

- *Proposition 1.11.* With one stored norm, the weights D are fixed when the index is built, and a query cannot change
  them afterwards. This is why the fit of the weights to likely queries matters.
- *Proposition 1.12.* Storing a second norm narrows the bound by only a few per cent, which does not repay its bytes.
- *A model in §1.3.* Deterministic bounds add per-coordinate errors linearly, and randomised ones add them in
  quadrature. The randomised gain is therefore negligible for short codes, which is why the first levels are
  deterministic.

**The best coordinates (§1.4).** Cauchy–Schwarz holds in any norm: |Δ·r| ≤ ‖Δ‖_M·‖r‖_{M⁻¹}.

- *Proposition 1.13* finds the M that minimises the product of the two expected squared norms. The minimum is
  (Σ√γ_i)², reached at the matrix geometric mean of Σ_Q⁻¹ and Σ_R. That matrix defines the **dual basis**, the basis
  the index codes in.
- *The coordinates paragraph after it.* In the dual basis, the query side and the row side both have uncorrelated
  coordinates with equal second moments. As a result, every certificate written for an orthonormal basis carries over
  unchanged.
- *Corollary 1.14.* With no bits read, the dual-basis ball is within the arithmetic-to-geometric-mean ratio of the
  √γ_i of the best possible certificate (chapter 2's floor).

**The codes (§1.6, §1.7).** §1.6 describes the codes as built. §1.7 compares them with chapter 2's floors. After the
latest changes the deterministic levels sit at about 1.2 times the conjectured floor and 1.4–1.7 times the proved
one, and §1.7 says where the remaining gap comes from.

**§1.8a** lists eight open defects in the code at commit 8c0b316f9: what each breaks, an input that breaks it, the
proposed repair and how to confirm it.

## 5. Results from elsewhere that the chapter uses

These are the cited statements, each in one line. In the rewrite, each will be stated in the same way where it is used.

| Result | Used in | Statement |
|---|---|---|
| Cauchy–Schwarz | 1.4, 1.5a, 1.6, 1.8, 1.9 | \|u·v\| ≤ ‖u‖‖v‖ |
| Cauchy–Schwarz for traces | 1.13 | tr(XᵀY) ≤ √tr(XᵀX)·√tr(YᵀY) |
| Support function of an ellipsoid | 1.11, 1.12 | max of Δ·e over {e : ‖W⁻¹e‖ ≤ ν} is ν‖WΔ‖ |
| Jensen | 1.14 | E‖Δ‖_M·E‖r‖_{M⁻¹} ≤ √(E‖Δ‖²_M·E‖r‖²_{M⁻¹}) |
| Gaussian concentration | 1.16 | a function of a standard Gaussian that is L-Lipschitz stays within about L of its mean, and the largest shortfall below the mean among A such functions is on average at most L√(2 ln A) |
| Theorem 2.2 (the floor) | 1.15 | any sound certificate has mean half-width at least E‖g_k‖·ω_k^(−1/k)·exp((H_S − H(**c**))/k): less entropy in the code means a wider interval |
| Corollary 2.3 | 1.14 | the same for Gaussian residuals and B bits: E h ≥ κ_k·(γ₁⋯γ_k)^(1/2k)·2^(−B/k) |
| Corollary 2.4 | §1.5 | bits shared by N_g independent rows count as B_s/N_g bits per row in Corollary 2.3 |
| Lemma 3.1 | §1.6 | after a Haar rotation, a block's coding error points in a uniformly random direction orthogonal to the block |
| Theorem 3.18 | §1.6 | rounding a stored error scale up only widens the randomised bound |
| Bhatia–Jain–Lim, Theorem 2 | 1.13 | Proposition 1.13 is this published result |

## 6. The plan for the rewrite

**Fixed:**

- Section and result numbers stay as they are, because about 30 files cite them.
- Statements keep their content, and status tags are not changed.
- Every source, referee verdict and editor's query stays in the chapter.

**Changed:**

1. **Introduction.** Parts 1–4 of this map, condensed, replace the current opening paragraph.
2. **Symbols.** The 45-row table at the head shrinks to the dozen symbols used throughout the chapter. Each section
   declares its own symbols where it first uses them, and the full table moves to an appendix.
3. **Each section** opens with a paragraph saying what the step does and why. Its results follow, then an *As built*
   block (the code's departures, f32 allowances and line numbers), then a *Measured* block that leads with a
   one-sentence summary of the effect.
4. **Each result** follows one template:
   - *What it's for*: one or two sentences.
   - *Statement*.
   - *Idea*: one sentence, where it helps.
   - *Proof*.
   - *Status and sources*: a short note collecting the tag, the source paths and the referee's verdict, which now
     come before the statement.
5. **Results cited from elsewhere** are stated in one line where they are used (part 5 above).
6. **Notation.** Symbols get letters that are not overloaded where the chapter allows it: n stays the dimension, and the
   4-bit norm code gets another letter. The changes are recorded in the symbol table.
7. **§1.8** opens with a plain overview (the chain of five lemmas into Theorem 1.19) before the detail. The proofs are
   kept in full.
8. **§1.8a** gains a summary table at its head: each defect, what it can break, and whether it was seen on a real index.
   The entries stay as they are.
9. **Open questions and Editor's queries** stay at the end. Settled queries keep their text.

Proposed order of work: §1.1–1.2 first, then stop for your review, then §1.3–1.7, then §1.8–1.8a.

## Points to settle

1. **Figures.** The README asks for plain Unicode in Markdown. Two pictures would help a reader a great deal:
   - the geometry of the annulus bound (Lemma 1.5a);
   - the shapes of U and L against the key, with the undecided run marked (Lemma 1.5b).

   They could be small SVGs in `theory/fig/`, or ASCII sketches if the house style must hold.
2. **Renaming the norm code.** Renaming n where it means the 4-bit norm code is the only notation change proposed. It
   affects §1.8 and §1.8a only.
3. **Where provenance sits.** The plan above puts each result's sources and referee verdict in a "Status and sources"
   note just after its proof. The alternative is to gather them per section, just before *As built*.
