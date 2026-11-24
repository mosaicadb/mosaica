# Chapter 1: a map (draft for review)

This is a working draft. Once agreed, parts 1, 2 and 5 become the chapter's introduction, part 7 is the plan for the
rewrite. The concordance of old and new numbers is at the end of the chapter itself. The draft changes no mathematics and
no status tag. Numbers below are the new, section-based numbers, with the old ones in brackets where it helps.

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
  re-weight afterwards (Proposition 1.2.4). An OOD query's offsets fall outside a profile fitted to the rows, so its
  bound is wider. Fitting the profile to include a sample of the expected queries recovers much of the loss.
- **Part II.** The cut and the range depend on how close the query is to some centre or anchor (Proposition 1.8.1). An
  OOD query is far from all of them. No fit changes that: the measured share of rows undecided is the same in every
  basis.

So, with a fitted profile, an OOD query can be in-distribution as far as Part I is concerned while staying OOD as far
as Part II is concerned.

Part I comes first even though the query runs Part II first. The per-row certificate is the central idea, and the
cluster-level steps make most sense once the reader knows what they save. The two parts share one stored quantity,
the **key** â = x·m̂, a row's component along its centre's direction m̂ = m/‖m‖. Part II sorts rows by it, and Part I
uses it to recover the centre term of the score exactly.

## 3. Part I: the per-row certificate

**What a row stores.** Row x of a cluster with centre m is written x = m + r, with r its **residual**. The row stores
a **key** â = x·m̂, its component along the centre's direction m̂ = m/‖m‖, in 16 bits. It then stores six
**deterministic levels**, ending at 4, 8, 12, 16, 24 and 32 bytes, which together code r in its group's basis (§1.3):

- each coordinate gets a sign and then 1-bit refinements;
- each level adds bits where they narrow the bound most;
- after level ℓ the query knows an approximation r̂_ℓ, and the error e_ℓ = r − r̂_ℓ is unknown;
- each level also stores a 4-bit upper bound ν_ℓ on ‖D⁻¹e_ℓ‖, the error's length under the level's **weights** D.

D is a positive weight per coordinate, fixed at build time: D_i = (v_i/Q_i)^(1/4), with v_i the variance of the level's
coding error in coordinate i and Q_i the mean square of query offsets there, estimated from a profile of queries.
Among diagonal weights, this choice minimises the average size of the bound in §1.2.

**§1.1 Known and unknown parts of the score.**

- *Lemma 1.1.1.* For every number α, with Δ = q − αm, q·x = q·m + α(m·r) + Δ·r.
- *Lemma 1.1.2.* For a unit row, m·r = ‖m‖â − ‖m‖². So the key gives the second term exactly, and only Δ·r is unknown.
- *Proposition 1.1.3.* (a) α = q·m/‖m‖² makes Δ orthogonal to m, which chapter 3 needs. (b) α = ⟨Dq, Dm⟩/‖Dm‖²
  minimises ‖DΔ‖, and so the width of the bound in §1.2; the index uses this one. Since Lemma 1.1.1 holds for every
  α, the choice affects width, never correctness.

**§1.2 Bounding the unread part.** After level ℓ, Δ·r = Δ·r̂_ℓ + Δ·e_ℓ. The query computes the first term from lookup
tables and bounds the second.

- *Proposition 1.2.1 (weighted Cauchy–Schwarz).* |Δ·e| ≤ ‖DΔ‖·‖D⁻¹e‖, so |Δ·e_ℓ| ≤ ‖DΔ‖·ν_ℓ. The query computes
  ‖DΔ‖ once per cluster, and the row supplies ν_ℓ.
- *Lemma 1.2.2.* Because the basis is stored in int8, the stored coordinates miss r by some ε with ‖ε‖ ≤ e_inv‖r‖.
  This adds e_inv‖Δ‖‖r‖ to the bound.
- *1.2.3, the certificate as built.* The interval the index uses at level ℓ has centre q·m + α(m·r) + Δ·r̂_ℓ and
  half-width ‖DΔ‖·ν_ℓ plus small allowances for the 16-bit key, the int8 basis and f32 arithmetic. Those allowances
  are argued only in code comments [sketch: gap named]. Verify mode found no violation in 1.8 billion checks.
- *Proposition 1.2.4.* Given only ν = ‖W⁻¹e‖, the worst case of Δ·e is exactly ν‖WΔ‖, and other weights give a
  bound at least as large. So the weights are fixed at build time, and fitting them to the expected queries matters.
- *Proposition 1.2.5* [sketch: gap named]. A second stored norm, a ≥ ‖e‖², gives
  |Δ·e|² ≤ (a + kν²)·Σ_i Δ_i²/(1 + kW_i⁻²) for every k ≥ 0. The measured gain, 0–10%, does not repay its bytes.
- *A model, not a result.* With per-coordinate terms a_i, a deterministic bound grows like Σ_i a_i and a randomised
  one like c·√(Σ_i a_i²). So randomising pays only once many coordinates are coded, and the first levels are
  deterministic.

**§1.3 Choosing the coordinates.** Cauchy–Schwarz holds in any norm: |Δ·r| ≤ ‖Δ‖_M·‖r‖_{M⁻¹}. Which M is best?

- *Proposition 1.3.1.* Let Σ_Q and Σ_R be the second-moment matrices of Δ and r, and γ_i the eigenvalues of
  Σ_Q^½Σ_RΣ_Q^½. For every positive definite M, tr(MΣ_Q)·tr(M⁻¹Σ_R) ≥ (Σ_i √γ_i)². Equality holds at the matrix
  geometric mean M = Σ_Q⁻¹ # Σ_R, a published result. The index codes in the basis this M defines, the **dual
  basis**, where Δ and r both have uncorrelated coordinates of variance √γ_i.
- *Corollary 1.3.2.* For Gaussian r and Δ with nothing read, the dual-basis bound has mean half-width at most
  Σ_i √γ_i, and no sound certificate does better than n times the geometric mean of the √γ_i (chapter 2).

**§1.4–1.5 The codes.** §1.4 describes the code as built: the deterministic levels, then four randomised levels to
256 bytes (chapter 3), all scored by 16-entry table lookups on 4-bit units. §1.5 puts the deterministic levels at
about 1.2 times chapter 2's conjectured floor and 1.4–1.7 times its proved one.

**§1.6 Evaluating the certificate in integers.** Per cluster, the index converts the lookup tables to 16-bit
integers and the threshold to integer thresholds per row. Per row, it adds table entries, 32 rows at a time, and
compares the sum with those thresholds.

- *Theorem 1.6.4.* An integer **in** implies that the certificate's lower end is at least t − d. An integer **out**
  implies that its upper end is below t, provided the caller's dial ψ is at least 1. So integers may lose decisions,
  never make wrong ones.
- *What the theorem rests on.* Lemmas 1.6.1–1.6.3: the integer sums, thresholds and margins err only in the safe
  direction. Lemma 1.6.5 and Proposition 1.6.7: the saturating 16-bit compare is exact up to 64 units (127 tested).
  Proposition 1.6.8: the same holds for tables combined from group and centre tables.
- *The last step.* A row undecided after 256 bytes is scored from its f16 vector, whose float32 rounding bound is stated
  only in code [sketch: gap named].

## 4. Part II: deciding rows without reading their codes

**§1.7 The cluster cut and the sorted range.**

- *Proposition 1.7.1 (the cluster cut).* For each cluster and **anchor** direction p̂, the build stores the least and
  greatest p̂·x over the cluster, lo_c and hi_c. Writing q = βp̂ + q_⊥, every row has q·x within ‖q_⊥‖‖x‖ of
  [min(βlo_c, βhi_c), max(βlo_c, βhi_c)]. If that interval clears t, the whole cluster is decided unread.
- *Lemma 1.7.2.* A row with key â lies at height â along m̂, with the rest of it of length at most √(1 − â²). This
  gives an upper bound U(â) and a lower bound L(â) on q·x.
- *Lemma 1.7.3.* U is concave and L convex in â, so {U ≥ t} and {L < t} are each one interval of keys.
- *Lemma 1.7.4.* So, in key order, a cluster's undecided rows form one contiguous run, with the decided rows at its
  ends. A query reads that run and nothing else.
- *Proposition 1.7.5.* Sorting a cluster by the stored norm of each row's coded residual also works: the rows decided
  from the centre's score form a prefix. Implemented, but not used by the measured index.

**§1.8 What cluster-level information can buy.**

- *Proposition 1.8.1.* Knowing only the angles φ_q and φ_x of q and x to one direction p, the best interval for q·x
  has width 2 sin φ_q sin φ_x. It is narrow only if q and x are both near p, which an OOD query never is.
- *Proposition 1.8.2.* Knowing a row's cell, in any partition into K cells, lowers chapter 2's floor on the width by
  no more than log₂K extra bits of code would. B_s bits shared by N_g independent rows are worth at most B_s/N_g bits
  each.
- *Proposition 1.8.3.* Letting the query pick the best of A precomputed summaries beats the best fixed summary by at
  most ν√(2λ_max(Σ_Q)·ln A) in expected width.
- *Remark 1.8.4.* Deciding a whole group needs its most extreme member to clear t, whereas deciding a member needs
  only that member to clear t. So groups are the harder target.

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
  ├─ cluster cut ................... Proposition 1.7.1   (Part II, §1.7)
  │    whole clusters in or out
  │
  ├─ sorted range on the key ....... Lemmas 1.7.2–1.7.4   (Part II, §1.7)
  │    one contiguous run of undecided rows per cluster
  │
  ├─ deterministic levels, 4–32 B .. §1.1–1.2, certificate 1.2.3   (Part I)
  │    evaluated in integers ....... Theorem 1.6.4       (Part I, §1.6)
  │
  ├─ randomised levels, 56–256 B ... chapter 3
  │
  └─ full f16 vector ............... end of §1.6
```

## 6. Results from elsewhere that the chapter uses

These are the cited statements, each in one line. In the rewrite, each will be stated in the same way where it is used.

| Result | Used in | Statement |
|---|---|---|
| Cauchy–Schwarz | 1.2.1, 1.2.2, 1.7.1, 1.7.2, 1.7.5 | \|u·v\| ≤ ‖u‖‖v‖ |
| Cauchy–Schwarz for traces | 1.3.1 | tr(XᵀY) ≤ √tr(XᵀX)·√tr(YᵀY) |
| Support function of an ellipsoid | 1.2.4, 1.2.5 | max of Δ·e over {e : ‖W⁻¹e‖ ≤ ν} is ν‖WΔ‖ |
| Jensen | 1.3.2 | E‖Δ‖_M·E‖r‖_{M⁻¹} ≤ √(E‖Δ‖²_M·E‖r‖²_{M⁻¹}) |
| Gaussian concentration | 1.8.3 | a function of a standard Gaussian that is L-Lipschitz stays within about L of its mean, and the largest shortfall below the mean among A such functions is on average at most L√(2 ln A) |
| Theorem 2.2 (the floor) | 1.8.2 | any sound certificate has mean half-width at least E‖g_k‖·ω_k^(−1/k)·exp((H_S − H(**c**))/k): less entropy in the code means a wider interval |
| Corollary 2.3 | 1.3.2 | the same for Gaussian residuals and B bits: E h ≥ κ_k·(γ₁⋯γ_k)^(1/2k)·2^(−B/k) |
| Corollary 2.4 | 1.8.2 | bits shared by N_g independent rows count as B_s/N_g bits per row in Corollary 2.3 |
| Lemma 3.1 | §1.4 | after a Haar rotation, a block's coding error points in a uniformly random direction orthogonal to the block |
| Theorem 3.18 | §1.4 | rounding a stored error scale up only widens the randomised bound |
| Bhatia–Jain–Lim, Theorem 2 | 1.3.1 | Proposition 1.3.1 is this published result |

## 7. The plan for the rewrite

**Fixed:**

- Statements keep their content, and status tags are not changed.
- Every source, referee verdict and editor's query stays in the chapter.

**Changed:**

1. **Structure and numbering.** Sections and results are reordered into the two parts above and renumbered in order.
   Done: the concordance is the last section of the chapter.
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
   The tag stays beside the statement. The source paths and referee verdicts that now come before each statement
   move to one *Status and sources* block per section, just before *As built*.
7. **Results cited from elsewhere** are stated in one line where they are used (part 6 above).
8. **Figures** are SVGs in `theory/fig/`. The first two are the geometry of the annulus bound (Lemma 1.7.2) and the
   shapes of U and L against the key, with the undecided run marked (Lemma 1.7.3). The README gains a line allowing
   figures.
9. **§1.6** opens with a plain overview of how its lemmas combine into Theorem 1.6.4 before the detail. The proofs are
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

## Points to settle

1. **Numbering** (settled: by section, with a concordance at the end of the chapter).
2. **An outline of the index in chapter 0** (settled: yes). It goes into `00-notation.md` with the definition of
   in-distribution and OOD queries.
3. **The norm code** (settled: it gets its own letter, in the rewrite of §1.6 and §1.9).
4. **Where provenance sits** (settled: one block per section, just before *As built*).
