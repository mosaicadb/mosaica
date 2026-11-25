# 08. Small cells: tests for the gate, beyond the obvious arms

24 November 2026, version 1 (written before `gates/small-cells/RESULTS.md` existed; §"Changes" at the end records
every later edit). For the gate agent at `theory/program/less-work/gates/small-cells/`. The theory these tests decide
is `08-small-cells.md`; statement numbers below refer to it. Every bar was fixed before any small-cells measurement
was seen. Counts are of the gate's idealised reader unless a test says otherwise.

The gate's own arms (the prize curve flat and nested; composed centres `add`, `rvq`, `tree`, `imi` against exact
means over the same cells; the precision a sub-centre needs) are taken as given. The tests below are ordered by cost.
Each names what it reuses.

**Shared definitions.** A **parent** is a 2,000-row cluster c of prep's partition with mean m_c. A **cell** (c, j) is
a part of a parent; b is the mean number of rows a cell and F = 2,000/b the cells a parent. For a query q and a cell,
μ_cell = q·(mean row of the cell) is its **exact key**; a **composed key** is μ_c + q·w_j with w_j a codeword shared
by the parents of a group. For a set of test queries write, with weights the cells' row counts and the mean taken
over queries and cells,

    V_tot = mean over rows of (q·x − q·m̄)²           (m̄ the corpus mean; the gate may instead centre per query)
    ϑ_c    = Var(μ_c) / V_tot                         the parents' share
    ϑ_ex   = Var(μ_cell) / V_tot                      the cells' share with exact keys
    ϑ_comp = 1 − mean (μ_cell − key)²-adjusted: see S1 the share a composed key delivers

All shares are per query and then averaged (also report the share pooled over queries).

---

## S1. The variance ledger of a composed system (minutes; reuses `compose.py`'s systems and `accum.py`'s cell means)

*Decides:* Identity 2.4 (ϑ_ex = ϑ_comp + ϑ_het for least-squares codewords) and whether sharing a codebook is where
the loss is. No order is run.

For each composed system of measurement 3 (`add` at G = 1, 4, 16, G_lim, 64, raw and white; `rvq`; `tree`), at
b = 31, 125 and 500, and for each query kind, report five numbers per (system, b):

1. ϑ_c, the parents' share.
2. ϑ_ex(free): the share of the *free* nested cells (per-parent k-means, exact means) at the same F.
3. ϑ_ex(sys): the share of the system's *own* cells with their exact means (membership only).
4. ϑ_key(sys) = the squared correlation, over cells weighted by rows and averaged over queries, between the composed
   key and the row scores' cell means, times ϑ_ex(sys); equivalently the share explained by the best affine function
   of the composed key. Also report the regression slope of μ_cell − μ_c on q·w_j (1 means calibrated).
5. ϑ_het = ϑ_ex(sys) − ϑ_key(sys).

**Bars.**

- (a) *Sharing.* At b = 31 and G = G_lim, (ϑ_key(sys) − ϑ_c)/(ϑ_ex(free) − ϑ_c) ≥ 0.6 on at least two of the three
  corpora, in distribution and OOD. This ratio is the λ of Proposition 2.2. **Below 0.4 on two corpora, composed
  centres from a codebook shared by a group are closed**; between, the recommendation falls back to G larger (and
  the storage and codebook products of §4.3 grow in proportion).
- (b) *Where the loss is.* Report (ϑ_ex(sys) − ϑ_c)/(ϑ_ex(free) − ϑ_c) (membership) and ϑ_key(sys)/ϑ_ex(sys) (key).
  Prediction [model]: the membership ratio is the smaller of the two at G ≤ 16 and rises with G.
- (c) *Prediction of rows from the ledger.* With S2's rows: the ratio rows(composed key)/rows(parents) is within a
  factor 1.5 of B_leaf(r; ϑ_key)/B_leaf(r; ϑ_c) (`toys/p08/floors.py`, function `bleaf`, with N and k = 10), at
  recall 0.9. If it is not, the ledger is not the right summary and Proposition 2.2's use on data is withdrawn.

## S2. Composed keys with a spread (reuses measurement 3; one more key per system)

Measurement 3 reads cells in decreasing composed score with no spread. The exact-σ order is worth 1.4 to 3.4 times
in rows at these sizes (chapter 6, §6.23), so the comparison that matters has a spread on both sides. For `add` at
G = G_lim (raw and white) and the best `rvq`/`tree`, at b = 31 and 125, rows to recall 0.9 and 0.95 with the key
κ + ψσ, best ψ on the grid, for:

- κ = composed key, σ = (i) 0; (ii) σ_c·√(1 − ϑ_F), the parent's exact spread scaled by one number per corpus
  (ϑ_F the mean within-parent share of the cells); (iii) σ_{g,j}(q), the square root of qᵀΣ_{g,j}q with Σ_{g,j} the
  covariance of x − m_c − w_j pooled over the cells (c, j) of group g, exact and at rank 16; (iv) the cell's exact
  spread.
- κ = exact mean of the same cell, σ = (iv). And the free nested cells with exact mean and exact spread (the prize
  curve's own arm).

**Bars.**

- (a) *The construction is worth building* if composed key with spread (iii) at rank 16 reads at most **0.5** of
  the rows of the parents' μ_c + ψσ_c (exact σ_c) at recall 0.9 on two of three corpora, at b = 31 or b = 125.
  **Kill:** more than 0.7 on two of three.
- (b) *Against free cells.* Composed (iii) reads at most 1.6 times the rows of free cells with exact means and
  spreads. Above 2.5 the price of structure is too high for the 31-row size and the recommendation moves to 125.
- (c) *The spread is shareable* if (iii) at rank 16 is within 1.25 of (iv) with the same κ.

## S3. How much of an exact small-cell centre is memory of its own rows (minutes; reuses the nested cells)

*Decides:* Lemma 2.5 (the self-share) and the referee's R2 on real data: whether the prize curve with exact means
overstates what any description not fitted on the answer row can reach.

For the nested cells at b = 31, 62, 125 and 500: for each test query and each cell that holds one or more of its
true ten, replace the exact key μ_cell by the key of the cell's mean **without those rows**,
μ′ = (n_cell·μ_cell − Σ_{answers in cell} q·x)/(n_cell − a). Re-rank and report rows to recall 0.9 and 0.95 with
κ = μ′ and with κ = μ′ + ψσ′ (σ′ likewise without the answers), against the unmodified keys.

**Bar.** If the leave-out keys read more than **1.25 times** the rows of the exact keys at b = 31 (two of three
corpora), then a quarter or more of the 31-row prize with exact means is memory, which a shared description cannot
have; the prize curve must then be quoted with leave-out keys. Lemma 2.5 predicts the shift of an answer cell's
standardised key as ζ/(b·√ϑ_F) with ζ ≈ 3 to 4: 0.2 to 0.3 at b = 31, 0.05 to 0.1 at b = 125. Report the measured
shift.

## S4. The conjecture on sub-centres as coded rows (chapter 6, Open, item 10)

Two parts; (a) needs no code.

- (a) *Noise injection.* To each exact key μ_cell of the nested cells at b = 31 and 125 add independent normal noise
  of variance ρ_e·Var_cells(μ_cell − μ_c), ρ_e ∈ {0.1, 0.25, 0.5, 1, 2, 4}, fresh for every (query, cell). Rank by the
  shrunk key μ_c + (μ_cell + noise − μ_c)/(1 + ρ_e) and by the unshrunk key. Report rows to recall 0.9 and the
  share of the log gain kept, ln(rows_parents/rows)/ln(rows_parents/rows_exact).
  **Bar:** the share kept is within ±0.12 of 1/(1 + ρ_e) for the shrunk key at every ρ_e (Proposition 2.2 predicts
  0.90, 0.79, 0.65, 0.48, 0.32, 0.19; `floors.out`, part C). In particular **at ρ_e = 1, error as large as the
  spread, at least 0.35 of the log gain is kept**. If less than 0.2 is kept at ρ_e = 1, the conjecture stands as
  written and Proposition 2.2 does not describe data.
- (b) *The code itself.* Code each offset s − m_c (nested cells, b = 31 and 125) (i) with the index's 16 B and 32 B
  deterministic levels as if it were a row residual, at the scale of a row; (ii) the same after scaling the offset
  so that its norm equals the parent's root-mean-square residual norm (one scalar per parent), then unscaling; (iii)
  with a scalar quantiser at 1, 2 and 4 bits a coordinate on the top 16 and 32 principal coordinates of the pooled
  offsets (16 to 128 bits a cell). If the gate has no access to the index's coder, (iii) alone decides.
  Report ρ_e = E(q·e)²/Var(q·(s − m_c)) and rows.
  **Bar:** *false in the usable regime* if some arm at ≤ 128 bits a cell has ρ_e ≤ 0.25 (keeps ≥ 0.79 of the log
  gain) in distribution and OOD; *true as stated* if arm (i) has ρ_e ≥ 1 and no arm at ≤ 160 bits reaches
  ρ_e ≤ 0.5.

## S5. What routing costs when a cell key is a table entry (reuses `analyse_m1.py`'s lazy policy)

For the best composed system of S2 at b = 31 and 125 and the two-stage reader "parents in decreasing μ_c + ψσ_c,
opened lazily; inside an opened parent every cell key is formed; cells read in decreasing key over all opened
parents", report per query at recall 0.9 and 0.95: parents scored (always K₁), parents opened, groups whose codebook
is touched, cell keys formed (F × parents opened), cells read, rows read.

**Bars.** (a) cell keys formed ≤ 0.25 × rows read; (b) parents opened ≤ 2 × the parents the flat parent order reads
to the same recall; (c) groups touched × F ≤ K₁ (the codebook products cost no more than the centre scan). If (a)
fails at b = 31 and holds at b = 125, the size is 125. If (c) fails, use a codebook in the top 32 coordinates of
the group's basis and report the share it loses (S1's ledger with the codewords projected).

## S6. Depth: do two short stages equal one long one

`rvq` and `tree` at F = 8 × 8 against `add` at F = 64, and 4 × 4 × 4 where built: ϑ_key (S1) and rows (S2, spread
(ii)). **Bar:** the two-stage system reads at most 1.2 times the rows of the one-stage system. If it holds, a
parent's 64 keys cost 8 + 8 codeword products and 64 additions, and a stage can be skipped (a sub-tree pruned by its
8-entry key); if it fails, the tree is one stage deep and "a subtree pruned by one lookup" is not available.

## S7. The leaf floor on data (no new run; arithmetic on the prize curve and S1)

For each corpus, recall 0.9 and 0.95, and b from 2,000 to 31: the measured rows of the best static order with exact
means and spreads, beside B_leaf(r; ϑ_ex(b)) and 1.2 to 1.9 times it (the static optimum's range in chapter 6,
§6.20).

**Bar (two-sided).** If measured rows fall **below 0.7·B_leaf** at b ≤ 125 on two corpora, the Gaussian leaf floor
is not a floor for this data (the within-cell tail is heavier than normal in the favourable direction, or the
cells' means carry memory, S3) and §3.4's cap is withdrawn. If measured rows exceed 4·B_leaf, the model is too
optimistic to plan with below the parents (chapter 6, §6.19 found 1.5 to 4 one level down).

## S8. The exponent at a fixed small cell (needs nested corpus sizes; the most expensive)

On N, N/4 and N/16 rows (random nested subsamples; partitions refitted at each size), rows to recall 0.9 and 0.95
for (i) flat 2,000-row parents, μ + ψσ; (ii) nested free cells at b = 31 and 125, exact means and spreads; (iii) the
best composed system with spread (iii) of S2, codebooks refitted at each size with G = G_lim(N).

**Bars.** (a) the local exponent v of (ii) and (iii) is no larger than that of (i) plus 0.05; (b) the ratio
rows(iii)/rows(i) does not rise by more than 15% from N/16 to N. If (b) fails the gain shrinks with N and the
construction is a constant-factor device at best; if (iii)/(i) falls with N, say by how much.

## S9. The bill (arithmetic; needs `gates/harness` constants when they exist)

Bytes touched per query at recall 0.9 and 0.95, for flat cells at the best size and for the construction of §4:
n per parent scored; F·k̃ per group touched (k̃ = 32) plus n for V_gᵀq if not already paid; 2 B per cell key formed;
18.5 B per row read; one cache line per cell read. Then the same in time with the harness's constants.

**Bar for asking for a build.** At 1M the construction touches at most 0.6 of the bytes of the best flat size on
two of three corpora, **and** S2 (a), S5 (a) and (b) hold. The time bar is the leaves study's: at least 20% less
time than plain clusters of the best size on three seeds and 1,000 queries of each kind, exact k-NN no slower than
3%.

---

## S10. The cost of opening a parent (added in v2, after the gate's first table; needs the harness)

The gate's readers open 24 to 35 parents to read about 1,000 rows at 31-row cells on yahoo: 30 to 40 rows a parent.
Measure, on the library, the cost of opening a cluster and reading none of its rows (its header, the set-up of its
level tables at its step, the first cache misses), in first-level row reads, at n = 100, 384 and 512.

**Bar.** The construction at a cell size b is viable in time only if that cost is under a quarter of the rows read
per opened parent at recall 0.9 (about 10 rows at b = 31 and 45 at b = 125 on yahoo's first table). Otherwise use
the "best P parents" policy with P chosen by cost, and report rows at that P.

## What each outcome means

| Outcome | Reading |
|---|---|
| S1 (a) and S2 (a) pass | composed prefix cells are worth a build; the size is set by S5 |
| S1 (a) fails, S2's exact-mean arm passes | membership is fine and the key is not: store a short per-cell correction (S4 (b) (iii) gives its bits) |
| S1 membership ratio low at every G | residual laws differ too much between parents for any shared codebook; the leaves result stands and the direction closes at "cells cost what they save" |
| S3 fails its bar | the prize curve with exact means is partly memory; quote leave-out keys |
| S4 (a) passes | chapter 6's open item 10 is false as a statement about ranking: a key with error equal to its spread keeps about half the gain |
| S7 below 0.7·B_leaf | the leaf floor does not cap the gain on data; small cells may be worth more than §4 predicts |

## Changes

- v1, 24 November 2026, 23:50 UTC: first version, before any small-cells measurement.
- v2, 25 November 2026, 00:12 UTC, after `RESULTS.md`'s first table (yahoo, seed 0, nested cells). **No bar was
  moved.** Recorded here so that the gate does not have to find it:
  - *S5 (a) and (b) are already failed on yahoo at 31 rows* by table T1b: 1,537 to 2,214 keys formed for 961 to
    1,004 rows (bar 0.25 a row), 24 to 35 parents opened where the flat order reads 6.5 (bar 2 times). At 125 rows
    (a) holds (256 to 642 keys for 2,818 to 2,936 rows) and (b) fails. I had set both from chapter 6, §6.23's "up to
    1.7 times", measured at 16 cells a parent. By the rule written under S5 the size is then 125 rows; S6 (a
    two-stage prefix that prunes 8-cell nodes) is what could restore 31. In bytes the failure costs under 3% at 2 B a
    key; in time it is S10's question.
  - *S7's lower bar is failed on yahoo at every size, the parents included* (parents at 0.52 to 0.62 of B_leaf),
    which the audit already knew at the cluster level. Keep S7 as written for the other corpora, and report in
    addition the **ratio** rows(2,000)/rows(b) for the centre order μ beside B_leaf's ratio. On yahoo the two are
    6.7 against 6.3 at 31 rows and 3.3 against 3.6 at 125 (recall 0.9). A bar set after seeing that, so not blind:
    within 1.3 on the other two corpora.
  - *S3 first.* The table shows μ/(μ + ψσ) rising from 1.19 at 2,000 rows to 2.49 at 31. Lemma 2.5 predicts that
    shape from memory alone, and so would a real private spread. Please run S3 before any arm with exact spreads at
    b ≤ 125 is read as a prize, and report the prize curve with leave-out keys beside the exact ones.
  - *S10 added*, and at 00:35 partly answered by the harness's glove constants in the gate's notebook (a cluster
    opened on the index path 8.1 µs, read directly 0.44 µs, a row 0.022 to 0.031 µs): about 300 and 16 row reads.
    Against S10's bar (a quarter of the rows read per opened parent: about 10 rows at b = 31, 45 at b = 125 on
    yahoo) the index path fails at both sizes and the direct path passes at 125 only. So in time the question for
    the gate's measurement 2 is no longer the cell key but the parent: please report every arm's time model with
    the opening cost as its own line, and for the nested and composed readers the "best P" curve (rows against P),
    so that the P that minimises P·c_open + rows can be read off.
  - The toys' numbers for S3 and S4, for comparison only [model; `toys/p08/composed_*.out`]: leave-out mean and
    spread read 1.2 to 2.4 times the rows of the exact ones at 31 rows and 1.04 to 1.28 at 125; a key with ρ_e = 1
    kept 0.27 to 0.50 of the log gain (bar 0.35; one of eight cells was below it).
