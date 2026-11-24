# Chapter 1: a map (draft for review)

This is a working draft. Once agreed, parts 1, 2 and 5 become the chapter's introduction, part 7 is the plan for the
rewrite, and part 8 is the concordance that the restructured chapter will carry. The draft changes no mathematics and
no status tag. Numbers below are the **new** numbers, with the old ones in brackets where it helps.

## 1. The question the chapter answers

A query is a unit vector q and a threshold t. For every stored row x the index must decide whether q·x ≥ t, and it
must never decide wrongly. Rows are not stored as full vectors that the query reads in one go. They are grouped into
clusters, each with a stored centre, and each row is stored as a sequence of progressively finer descriptions of how
it differs from its centre. Reading each description costs bytes. The aim is to decide each row after reading as
little of it as possible.

Every step of the query works in the same way. From what it has read so far, it computes an interval
[lower, upper] that is guaranteed to contain q·x. Then:

- if lower ≥ t, the row is **in** (it certainly belongs to the answer);
- if upper < t, the row is **out** (it certainly does not);
- otherwise the row is **undecided**, and the query reads more.

Such an interval is a **certificate**. The certificates in this chapter are **deterministic**: when one says a row is
in or out, that is true for every query and every row, without exception. Chapter 3 covers the later levels, which
code each row after a random rotation chosen when the index is built. Their certificates are **randomised**: for a
given query they can be wrong, but only with a small probability ε, taken over that random choice.

**Two kinds of query.** A query is **in-distribution** if it is drawn from the same distribution as the stored rows,
and **out-of-distribution (OOD)** if it is not. The distinction matters throughout, because OOD queries are where the
bounds are widest and the index reads most. In the experiments, in-distribution queries are rows drawn from the corpus
("item queries" in the sources). The OOD queries are embeddings of species prompts searched against image embeddings
("text queries" in the sources). All the evidence on OOD queries therefore comes from one kind of OOD, the gap between
text and image embeddings. The chapter's arguments speak of in-distribution and OOD queries, and its measurements name
the query set they used.

## 2. Two ways to decide a row

The chapter has two parts, because there are two sources of information a certificate can draw on.

**Part I: the per-row certificate (§1.1–1.6).** This part reads a row's own stored code, a few bytes at a time, and
bounds the part of the score that has not yet been read. This is where almost all the work is done. It answers
three questions:

- How can a few stored numbers bound the unread part of the score at all?
- Which coordinates make that bound tightest?
- Can the index evaluate the bound in fast integer arithmetic without losing soundness?

**Part II: deciding rows without reading their codes (§1.7–1.8).** This part uses information shared by a whole
cluster, together with a 16-bit key per row, to decide some rows before any of their code is read. It is a cheap
filter that the query runs first. It answers two questions:

- What can be decided this cheaply?
- Why can it never do much more?

The second answer is the link between the parts. Information shared across a cluster is provably worth only a few
bits per row (§1.8), so the real investment has to go into per-row codes. The measurements agree. At a 1% answer, the
Part II steps leave about 95% of rows undecided for OOD queries (the text prompts) and about half for in-distribution
ones. The in-distribution figure is 47–48% in three sources, but `design/system.md` gives 22%; Editor's query 3 records
the disagreement.

OOD queries are hard for both parts, for different reasons, and only one of those reasons can be fixed:

- **Part I.** The weights and the basis are fitted at build time to a profile of query offsets, and a query cannot
  re-weight afterwards (Proposition 1.7). An OOD query's offsets fall outside a profile fitted to the rows, so its
  bound is wider. Fitting the profile to include a sample of the expected queries recovers much of the loss.
- **Part II.** The cut and the range depend on how close the query is to some centre or anchor (Proposition 1.24). An
  OOD query is far from all of them. No fit changes that: the measured share of rows undecided is the same in every
  basis.

So, with a fitted profile, an OOD query can be in-distribution as far as Part I is concerned while staying OOD as far
as Part II is concerned.

Part I comes first even though the query runs Part II first. The per-row certificate is the central idea, and the
cluster-level steps make most sense once the reader knows what they save. The two parts share one stored quantity,
the **key** â = x·m̂, a row's component along its centre's direction m̂ = m/‖m‖. Part II sorts rows by it, and Part I
uses it to recover the centre term of the score exactly.

## 3. Part I: the per-row certificate

**§1.1 The decomposition of the score.** The score splits into a part that is known and a part that is not.

- *Lemma 1.1.* For any number α, put Δ = q − αm. Then q·x = q·m + α·m·r + Δ·r, where r = x − m is the row's
  **residual**, its offset from the centre.
- *Lemma 1.2.* Each row stores a **key**, â = x·m̂, the length of its component along its centre's direction
  m̂ = m/‖m‖, in 16 bits. The key determines m·r exactly: m·r = ‖m‖â − ‖m‖². So once the key is read, only Δ·r is
  unknown. (Part II reuses the same key to sort each cluster's rows.)
- *Proposition 1.3.* α affects only the width of later bounds, never their soundness. Part (b) gives the α that makes
  the bound narrowest. Part (a) gives the α that makes Δ orthogonal to m, which is the choice chapter 3 needs.

**§1.2 One stored number bounds the unread part [old §1.3].** The deterministic levels code r more and more finely,
ending at 4, 8, 12, 16, 24 and 32 bytes per row. Each level also stores a 4-bit code for the size of the error e that
it leaves.

- *Proposition 1.4 (weighted Cauchy–Schwarz) [1.8].* For any positive diagonal weights D, |Δ·e| ≤ ‖DΔ‖·‖D⁻¹e‖. The
  query computes the first factor once per cluster, and the second is the stored code. So one stored number bounds
  the whole unread part.
- *Lemma 1.5 [1.9].* The coding basis is stored in int8, which adds a small, explicitly bounded error term.
- *1.6, the certificate as built [1.10].* Putting these together gives the interval the index actually uses. Its
  algebra is proved. Its floating-point allowances are justified only in code comments, so it is tagged
  [sketch: gap named].
- *Proposition 1.7 [1.11].* With one stored norm, the weights are fixed when the index is built, and a query cannot
  change them afterwards. This is why the fit of the weights to likely queries matters, above all for OOD queries.
- *Proposition 1.8 [1.12].* Storing a second norm narrows the bound by only a few per cent, which does not repay its
  bytes.
- *A model at the end of §1.2.* Deterministic bounds add per-coordinate errors linearly, and randomised ones add them
  in quadrature. The randomised gain is therefore negligible for short codes, which is why the first levels are
  deterministic.

**§1.3 The best coordinates: the dual basis [old §1.4].** Cauchy–Schwarz holds in any norm:
|Δ·r| ≤ ‖Δ‖_M·‖r‖_{M⁻¹}. The question is which M makes this tightest on average.

- *Proposition 1.9 [1.13].* The M that minimises the product of the two expected squared norms gives the minimum
  (Σ√γ_i)². It is the matrix geometric mean of Σ_Q⁻¹ and Σ_R, a published result. That matrix defines the
  **dual basis**, the basis the index codes in. In it, the query side and the row side both have uncorrelated
  coordinates with equal second moments, so every certificate written for an orthonormal basis carries over unchanged.
- *Corollary 1.10 [1.14].* With no bits read, the dual-basis bound is within the arithmetic-to-geometric-mean ratio of
  the √γ_i of the best possible certificate (chapter 2's floor).

**§1.4 The codes as built [old §1.6]** describes the deterministic and randomised codes and the stored scalars.

**§1.5 How far the codes are from optimal [old §1.7]** compares them with chapter 2's floors. After the latest
changes, the deterministic levels sit at about 1.2 times the conjectured floor and 1.4–1.7 times the proved one, and
the section says where the remaining gap comes from.

**§1.6 Evaluating the certificate in integers [old §1.8].** The index does not evaluate the certificate 1.6 in
floating point for each row. It decodes 32 rows at a time with byte shuffles and 16-bit additions, then compares
integer sums with per-row integer thresholds. Theorem 1.14 [1.19] shows that every integer **in** or **out** implies
the real-valued certificate. Its ingredients each cover one place where integers stand in for real numbers:

- the table sums (Lemma 1.11 [1.18]);
- the thresholds (Lemma 1.12 [1.18a]);
- the margins (Lemma 1.13 [1.18b]);
- the 16-bit two-word compare (Lemma 1.15 [1.20]);
- overflow and saturation (1.16 [1.21], which is refuted, and Proposition 1.17 [1.21′], which replaces it).

Proposition 1.18 [1.22] extends the argument to the tables the default path builds by combining group and centre
tables. The section ends with the last step of all, the full f16 vector, whose float32 rounding bound has no written
proof [sketch: gap named].

## 4. Part II: deciding rows without reading their codes

**§1.7 The cluster cut and the sorted range [old §1.2].**

- *Proposition 1.19, the cluster cut [1.4].* For each cluster and each of a set of fixed directions p̂, called
  anchors, the build stores the smallest and largest values of p̂·x over the cluster's rows. Split q into a part along
  the anchor nearest to it and a remainder. The stored extremes bound the first part, and Cauchy–Schwarz bounds the
  second. The result is one interval that holds for every row of the cluster, so the whole cluster may be in or out.
- *Lemmas 1.20, 1.21, 1.22, the sorted range [1.5a, 1.5b, 1.5].* The rows of a cluster are sorted by key, and the key
  alone bounds each row. Geometrically, x lies at height â along m̂, and its remaining part has length at most
  √(1 − â²).
  - Lemma 1.20 turns this into an upper bound U(â) and a lower bound L(â).
  - Lemma 1.21 shows that, as functions of the key, U is concave and L is convex, so each of {U ≥ t} and {L < t} is
    a single interval of keys.
  - Lemma 1.22 concludes that, in key order, the undecided rows form one contiguous run, with the decided rows at its
    two ends.

  A query therefore reads one run of each cluster and nothing else.
- *Proposition 1.23, sorting by the residual's norm [1.6].* This is an alternative ordering that borrows Part I's
  stored norm. It is implemented but not used in the measured index.

**§1.8 Why cluster-level information cannot do much more [old §1.5, with old Proposition 1.7].**

- *Proposition 1.24 [1.7].* Any bound that knows only the angles of q and of x to one representative direction has
  width 2 sin φ_q sin φ_x. That width is small only when both the query and the row are close to the representative,
  which an OOD query never is.
- *Proposition 1.25 [1.15].* Knowing which of K cells a row lies in is worth at most log₂K bits of that row's code,
  however the cells are chosen. B_s bits shared by N_g rows with independent residuals are worth at most B_s/N_g bits
  per row (from Corollary 2.4).
- *Proposition 1.26 [1.16].* If the query may choose which of A summaries to read, it gains at most a term growing
  like √(2 ln A).
- *Remark 1.27 [1.17].* To decide a whole group, its most extreme member must clear the threshold, whereas each member
  needs only its own score to clear. Certifying groups is therefore the harder target.

**After the two parts.**

- §1.9, the open defects of the build [old §1.8a]. It covers both parts: defects 1–2 are in Part II's steps, defects
  3–7 are in the integer kernel and the basis, and defect 8 is in the grouping.
- §1.10, prior work [old §1.9].
- Open questions.
- Editor's queries.
- The concordance.

## 5. How a query uses the two parts

```
query q, threshold t
  │
  ├─ cluster cut ................... Proposition 1.19   (Part II, §1.7)
  │    whole clusters in or out
  │
  ├─ sorted range on the key ....... Lemmas 1.20–1.22   (Part II, §1.7)
  │    one contiguous run of undecided rows per cluster
  │
  ├─ deterministic levels, 4–32 B .. §1.1–1.2, certificate 1.6   (Part I)
  │    evaluated in integers ....... Theorem 1.14       (Part I, §1.6)
  │
  ├─ randomised levels, 56–256 B ... chapter 3
  │
  └─ full f16 vector ............... end of §1.6
```

## 6. Results from elsewhere that the chapter uses

These are the cited statements, each in one line. In the rewrite, each will be stated in the same way where it is used.

| Result | Used in | Statement |
|---|---|---|
| Cauchy–Schwarz | 1.4, 1.5, 1.19, 1.20, 1.23 | \|u·v\| ≤ ‖u‖‖v‖ |
| Cauchy–Schwarz for traces | 1.9 | tr(XᵀY) ≤ √tr(XᵀX)·√tr(YᵀY) |
| Support function of an ellipsoid | 1.7, 1.8 | max of Δ·e over {e : ‖W⁻¹e‖ ≤ ν} is ν‖WΔ‖ |
| Jensen | 1.10 | E‖Δ‖_M·E‖r‖_{M⁻¹} ≤ √(E‖Δ‖²_M·E‖r‖²_{M⁻¹}) |
| Gaussian concentration | 1.26 | a function of a standard Gaussian that is L-Lipschitz stays within about L of its mean, and the largest shortfall below the mean among A such functions is on average at most L√(2 ln A) |
| Theorem 2.2 (the floor) | 1.25 | any sound certificate has mean half-width at least E‖g_k‖·ω_k^(−1/k)·exp((H_S − H(**c**))/k): less entropy in the code means a wider interval |
| Corollary 2.3 | 1.10 | the same for Gaussian residuals and B bits: E h ≥ κ_k·(γ₁⋯γ_k)^(1/2k)·2^(−B/k) |
| Corollary 2.4 | 1.25 | bits shared by N_g independent rows count as B_s/N_g bits per row in Corollary 2.3 |
| Lemma 3.1 | §1.4 | after a Haar rotation, a block's coding error points in a uniformly random direction orthogonal to the block |
| Theorem 3.18 | §1.4 | rounding a stored error scale up only widens the randomised bound |
| Bhatia–Jain–Lim, Theorem 2 | 1.9 | Proposition 1.9 is this published result |

## 7. The plan for the rewrite

**Fixed:**

- Statements keep their content, and status tags are not changed.
- Every source, referee verdict and editor's query stays in the chapter.

**Changed:**

1. **Structure and numbering.** Sections and results are reordered into the two parts above and renumbered in order.
   The draft concordance in part 8 becomes the last section of the chapter.
2. **Updating citations.** The files that cite chapter 1 by number and are kept current are updated to the new
   numbers in the same commit:
   - chapters 0 and 2–7;
   - `LEDGER.md` and `README.md`;
   - `program/STATE.md`.

   The files under `program/` that are records of work done are not edited, apart from one line at the head of each
   saying that its chapter 1 numbers are the old ones and pointing to the concordance. Those files are the referee
   reports, the notebooks and `LOG-2026-11-21.md`.
3. **Introduction.** Parts 1, 2 and 5 of this map, condensed, replace the current opening paragraph. Each part also
   opens with a short summary drawn from parts 3 and 4.
4. **Symbols.** The 45-row table at the head shrinks to the dozen symbols used throughout the chapter. Each section
   declares its own symbols where it first uses them, and the full table moves to an appendix.
5. **Each section** opens with a paragraph saying what the step does and why. Its results follow, then an *As built*
   block (the code's departures, f32 allowances and line numbers), then a *Measured* block that leads with a
   one-sentence summary of the effect.
6. **Each result** follows one template:
   - *What it's for*: one or two sentences.
   - *Statement*.
   - *Idea*: one sentence, where it helps.
   - *Proof*.
   - *Status and sources*: a short note collecting the tag, the source paths and the referee's verdict, which now
     come before the statement.
7. **Results cited from elsewhere** are stated in one line where they are used (part 6 above).
8. **Figures** are SVGs in `theory/fig/`. The first two are the geometry of the annulus bound (Lemma 1.20) and the
   shapes of U and L against the key, with the undecided run marked (Lemma 1.21). The README gains a line allowing
   figures.
9. **§1.6** opens with a plain overview of how its lemmas combine into Theorem 1.14 before the detail. The proofs are
   kept in full.
10. **§1.9** gains a summary table at its head: each defect, what it can break, and whether it was seen on a real
    index. The entries stay as they are.
11. **Query kinds.** "Text" and "item" are replaced in chapter 1 as follows:
    - Where the text is an argument or a statement, they become "OOD" and "in-distribution".
    - Where it reports a measurement, the query set is named, e.g. "OOD (text prompts)" and "in-distribution (corpus
      rows)".
    - Where "text" names data rather than a kind of query, it stays, e.g. "the text training prompts" of the mixed
      fit.

    The definition goes into chapter 0, so that the other chapters can follow the same rule when their turn comes.

**Proposed order of work:**

1. Restructure and renumber the chapter as it stands, with no rewording, and update the citing files. This is one
   commit, so the renumbering can be checked on its own.
2. Rewrite the introduction and §1.1–1.2, then stop for your review.
3. Rewrite the rest of Part I.
4. Rewrite Part II.
5. Rewrite §1.9.

## 8. Concordance (draft)

| Old | New | Content |
|---|---|---|
| §1.1 | §1.1 | The decomposition of the score |
| Lemma 1.1, Lemma 1.2, Proposition 1.3 | unchanged | Δ decomposition; the key gives m·r; the centre correction |
| §1.3 | §1.2 | Weighted Cauchy–Schwarz with a stored norm |
| Proposition 1.8 | Proposition 1.4 | weighted Cauchy–Schwarz |
| Lemma 1.9 | Lemma 1.5 | a quantised basis |
| 1.10 | 1.6 | the certificate as built |
| Proposition 1.11 | Proposition 1.7 | one stored norm fixes the weights |
| Proposition 1.12 | Proposition 1.8 | two stored norms |
| §1.4 | §1.3 | The best norm: the dual basis |
| Proposition 1.13 | Proposition 1.9 | the best norm for a representative bound |
| Corollary 1.14 | Corollary 1.10 | the zero-bit ball against the floor |
| §1.6 | §1.4 | The codes as built |
| §1.7 | §1.5 | How far the codes are from optimal |
| §1.8 | §1.6 | Soundness of rounding in the integer kernel |
| Lemma 1.18 | Lemma 1.11 | the accumulators |
| Lemma 1.18a | Lemma 1.12 | the thresholds in f64 |
| Lemma 1.18b | Lemma 1.13 | the margins in f64 |
| Theorem 1.19 | Theorem 1.14 | integer decisions are implied by the real bound |
| Lemma 1.20 | Lemma 1.15 | the two-word compare |
| 1.21 | 1.16 | saturation (the design) [refuted] |
| Proposition 1.21′ | Proposition 1.17 | saturation as built |
| Proposition 1.22 | Proposition 1.18 | centre tables as built |
| §1.2 | §1.7 | The cluster cut and the sorted range |
| Proposition 1.4 | Proposition 1.19 | the cluster cut |
| Lemma 1.5a | Lemma 1.20 | two bounds from the key |
| Lemma 1.5b | Lemma 1.21 | the shape of the bounds |
| Lemma 1.5 | Lemma 1.22 | one contiguous undecided range |
| Proposition 1.6 | Proposition 1.23 | sorting by the residual's norm |
| Proposition 1.7 | Proposition 1.24 | one representative |
| §1.5 | §1.8 | What a grouping and a group summary can buy |
| Proposition 1.15 | Proposition 1.25 | a grouping is worth at most log₂K bits per item |
| Proposition 1.16 | Proposition 1.26 | summaries the query chooses |
| Remark 1.17 | Remark 1.27 | why cluster extremes are the wrong target |
| §1.8a | §1.9 | Open defects of the build (the defects keep their numbers 1–8) |
| §1.9 | §1.10 | Prior work |

Editor's queries keep their numbers.

## Points to settle

1. **Old and new numbers collide.** Many numbers mean different things before and after: old Lemma 1.5 is the sorted
   range, new Lemma 1.5 is the quantised basis, and the same happens with §1.2. A historical file that cites "Lemma
   1.5" would point a reader to the wrong lemma unless they see the header note. I think the header note plus the
   concordance is enough. The collision-free alternative is three-level numbering (for example Lemma 1.7.3 for the
   third result of §1.7), at the cost of differing from the other chapters.
2. **An outline of the index in chapter 0.** The stored layout (clusters and centres, the support table, the key, the
   levels, the full vector) is design, not argument, so chapter 1 introduces each item only where a step uses it. A
   short "the index in outline" section in `00-notation.md`, which chapters 3–5 could also point to, would give a
   reader the whole picture in one place.
3. **Renaming the norm code.** In §1.6 and §1.9, n is the 4-bit norm code as well as the dimension. The proposal is to
   give the norm code its own letter.
4. **Where provenance sits.** The plan puts each result's sources and referee verdict in a "Status and sources" note
   just after its proof. The alternative is one block per section, just before *As built*.
