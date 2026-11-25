# Small-cells gate: results

Written as results come; the theorist reads it while the gate runs. **Status: in progress** (yahoo seed 0 flat and nested so far;
seeds 1, 2, glove and LAION running).

Every count here is of an **idealised reader**, not the library's: whole cells read, the exact per-cell mean score
μ_c = q·m_c (m_c the cell's mean row) and the exact spread σ_c (sd of q·x over the cell's rows), exact scores inside a
read cell, the same number of cells for every query (gate A's "fixed count"), linear interpolation to a mean recall@10
over the 1,000 test queries. The clairvoyant order ranks cells by true neighbours per row (ties by μ_c + 3σ_c), as gate
A does. Tags: all figures [measured] with the dataset, size and script named, except those of measurement 2, which go
through a cost model and are [model].

Scripts (this directory): `fit_flat.py`, `fit_nested.py` (partitions), `accum.py` (μ, σ, means), `analyse_m1.py`
(measurement 1), `compose.py` (3), `subq.py` (4), `variance.py` (5), `tables.py`. Full tables in `out/`.

## Measurement 1: the prize curve

**Yahoo (677,305 × 384, item queries held out, in-distribution), seed 0, nested cells** [measured; `analyse_m1.py`].
Nested = each 2,000-row cluster of prep's partition split by k-means into round(n_c/size) sub-cells. "Centres" counts
the 339 parents plus every sub-centre.

| rows/cell | cells | recall 0.9: μ / μ+ψσ / clairvoyant | 0.95 | 0.99 |
|---|---|---|---|---|
| 2,000 (whole clusters) | 339 | 15,780 / 13,271 / 6,661 | 30,079 / 24,898 / 8,979 | 120,984 / 92,993 / 13,053 |
| 1,000 | 688 | 12,400 / 9,658 / 3,890 | 25,996 / 19,474 / 5,048 | 99,453 / 74,853 / 7,107 |
| 500 | 1,347 | 9,073 / 6,602 / 2,277 | 18,787 / 14,050 / 2,895 | 84,321 / 53,640 / 3,930 |
| 250 | 2,712 | 6,979 / 4,580 / 1,280 | 14,633 / 9,345 / 1,590 | 67,592 / 38,763 / 2,086 |
| 125 | 5,423 | 4,850 / 2,819 / 724 | 11,195 / 6,035 / 886 | 55,224 / 25,016 / 1,126 |
| 62 | 10,928 | 3,430 / 1,620 / 399 | 8,549 / 3,342 / 479 | 36,014 / 12,851 / 602 |
| 31 | 21,852 | 2,368 / 951 / 232 | 5,784 / 1,774 / 275 | 28,395 / 5,721 / 329 |

First reading (one seed; flat cells and seeds 1, 2 running):

- **Static rows keep falling as cells shrink, all the way to 31 rows**: μ+ψσ over 31-row nested cells reads 14, 14
  and 16 times fewer rows than over whole 2,000-row clusters at recall 0.9, 0.95, 0.99. With μ alone (no spreads) the
  factor is 6.7, 5.2, 4.3. **Corrected by S3 below: most of the extra worth of the exact spread at small cells is
  memory of the answer rows; with leave-out keys the factor at 31 rows is 4.9, 3.8, 2.8 (nested) and 8.0, 6.2, 4.3
  (flat).** The exact-key μ+ψσ rows at b ≤ 125 in the tables of this section are not a reachable prize.
- **The clairvoyant gap keeps growing**: μ+ψσ over clairvoyant is 2.0 → 4.1 at recall 0.9, 2.8 → 6.4 at 0.95 and
  7.1 → 17 at 0.99 from 2,000- to 31-row cells.
- **The audit's 21 to 36 times reproduces on yahoo**: clairvoyant over whole clusters / clairvoyant over 31-row nested
  cells = 28.7 at recall 0.9 (the audit's yahoo figure is 1.06 % / 0.04 % ≈ 26), 32.6 at 0.95, 39.7 at 0.99.
- **Routing need not score every sub-centre**: opening parents best-first (parent key μ_p + ψ_p σ_p, ψ_p = 6) keeps the
  rows within 1 to 8 % of scoring all 21,852 sub-centres while scoring about 2,500 centres at recall 0.9 and 0.95
  and 9,200 at 0.99 (table `out/tables_m1.md`, T1b).

**Yahoo seed 0, flat cells** (k-means at K = N/size; sizes ≤ 62 fitted on min(N, 20·K) rows, 8 iterations)
[measured; `analyse_m1.py`]: μ / μ+ψσ / clairvoyant rows.

| rows/cell | K | recall 0.9 | 0.95 | 0.99 |
|---|---|---|---|---|
| 2,000 | 339 | 15,780 / 13,271 / 6,661 | 30,079 / 24,898 / 8,979 | 120,984 / 92,993 / 13,053 |
| 1,000 | 677 | 10,382 / 8,046 / 3,702 | 21,216 / 16,640 / 4,961 | see `out/tables_m1.md` |
| 500 | 1,355 | 7,201 / 5,088 / 2,065 | 14,950 / 11,093 / 2,723 | |
| 250 | 2,709 | 4,570 / 3,368 / 1,209 | 10,903 / 7,172 / 1,556 | |
| 125 | 5,418 | 3,505 / 2,254 / 724 | 8,499 / 5,004 / 899 | |
| 62 | 10,924 | 2,444 / 1,475 / 426 | 5,796 / 2,980 / 517 | 37,852 / 13,992 / 640 |
| 31 | 21,849 | 1,508 / 794 / 230 | 3,467 / 1,624 / 274 | 20,075 / 5,645 / 331 |

- Flat cells read 10 to 20 % fewer rows than nested cells of the same size with μ+ψσ (794 against 951 at 31 rows,
  recall 0.9), and 30 to 40 % fewer with μ alone. Nesting costs rows, as the leaves study found in time.
- Flat 31-row cells read 17, 15 and 16 times fewer rows than flat 2,000-row clusters (μ+ψσ, recall 0.9, 0.95, 0.99).

## Measurement 2: where routing eats the gain [model]

The harness is not ready (no `gates/harness/READY`), so this uses a **provisional** model, to be redone with the
harness's constants. Unit: one row read. time = rows + c·(centres scored) + c·(spreads formed, one per scored cell,
for the μ+ψσ order) + e·(cells read). c = n/18.5 ("parity": an 8-bit centre against an 18.5 B first-level row,
proposal 04) or n/100 ("stream": int8 centres streamed at about 5 GB/s against the library's 0.022 µs a row, harness
glove constants and a matrix–vector timing in NOTEBOOK 00:05); e = 0 or 20 (the library's 0.44 µs a cluster read
directly). The spread at the cost of one centre is optimistic: the library's σ costs 0.58 µs, about 26 rows.

Yahoo, seed 0 (`model_m2.py`, `out/tables_m2.md`):

| model (c, e) | recall | flat optimum: size, time | routing-free at 125 / 31 | prize (flat optimum / routing-free) at 125 / 62 / 31 | nested lazy best: size, time |
|---|---|---|---|---|---|
| parity (20.8, 0) | 0.9 | 2,000, 22,816 | 2,254 / 794 | 10 / 16 / 29 | 500, 22,606 |
| parity (20.8, 0) | 0.95 | 1,000, 35,269 | 5,004 / 1,624 | 7.0 / 12 / 22 | 500, 31,332 |
| parity (20.8, 0) | 0.99 | 1,000, 90,655 | 25,389 / 5,645 | 3.6 / 6.5 / 16 | 250, 76,899 |
| stream (3.8, 20) | 0.9 | 500, 12,671 | 2,600 / 1,293 | 4.9 / 6.5 / 9.8 | 125, 8,080 |
| stream (3.8, 20) | 0.95 | 500, 20,725 | 5,807 / 2,714 | 3.6 / 5.2 / 7.6 | 125, 12,639 |
| stream (3.8, 20) | 0.99 | 250, 55,724 | 29,569 / 9,645 | 1.9 / 3.0 / 5.8 | 62, 38,165 |

- Under flat routing the time-optimal cell is 1,000 to 2,000 rows at parity cost and 250 to 500 rows at stream cost.
- The routing-free bound at 31 rows is 6 to 29 times below the flat optimum on yahoo: that is the prize for free
  routing. The nested lazy reader already takes 1.2 to 1.6 times of it under the stream model.

## Test S3 first: is a small cell's exact mean and spread memory of its answers?

For each query, every cell holding a of its true ten gets its mean and spread recomputed without those a rows (exact
truth scores); cells are re-ranked [measured; `extras.py`, yahoo seed 0, nested cells, 1,000 item queries].

| rows/cell | recall | μ: exact → leave-out (ratio) | μ+ψσ: exact → leave-out (ratio) | shift of an answer cell's key, in sd of μ_cell − μ_parent (mean, median) |
|---|---|---|---|---|
| 31 | 0.9 | 2,368 → 3,150 (1.33) | 951 → 2,801 (2.94) | 0.31, 0.22 |
| 31 | 0.95 | 5,784 → 7,735 (1.34) | 1,774 → 6,775 (3.82) | 0.31, 0.22 |
| 62 | 0.9 | 3,430 → 3,993 (1.16) | 1,620 → 3,401 (2.10) | 0.21, 0.15 |
| 125 | 0.9 | 4,850 → 5,272 (1.09) | 2,819 → 4,407 (1.56) | 0.13, 0.10 |
| 125 | 0.95 | 11,195 → 12,092 (1.08) | 6,035 → 10,548 (1.75) | 0.13, 0.10 |
| 500 | 0.9 | 9,073 → 9,376 (1.03) | 6,602 → 7,623 (1.15) | 0.07, 0.04 |

**Verdict against S3's bar (fixed before): failed on yahoo** (one of the two corpora it needs; LAION follows): the
leave-out keys read 1.33 times the rows of the exact means at 31 rows (bar 1.25), and **2.9 to 3.8 times with the
exact spread**. So most of the spread's worth at small cells is memory of the answer row: with leave-out keys μ+ψσ
at 31 rows reads 2,801 rows at recall 0.9, barely better than μ alone (3,150), where the exact-key curve said 951.
The measured shift (0.31 sd at 31 rows, 0.13 at 125, 0.07 at 500) sits at the top of Lemma 2.5's predicted 0.2 to
0.3 and 0.05 to 0.1. **Measurement 1's μ+ψσ rows at b ≤ 125 are therefore not a prize any index can reach; quote
the leave-out curve** (being computed for flat and nested cells at every size: `leaveout.py`).

**The leave-out prize curve, yahoo seed 0** [measured; `leaveout.py`, `out/tables_m3_m6.md` T1-LO]: rows read with
keys that carry no memory of the query's own answers, and in brackets the factor below flat 2,000-row clusters with
the same kind of key.

| rows/cell | recall | flat μ+ψσ: exact → leave-out | nested μ+ψσ: exact → leave-out | flat μ leave-out | nested μ leave-out |
|---|---|---|---|---|---|
| 2,000 | 0.9 | 13,271 → 13,833 | – | 15,894 | – |
| 500 | 0.9 | 5,088 → 5,830 (2.4×) | 6,602 → 7,623 (1.8×) | 7,387 (2.2×) | 9,376 (1.7×) |
| 125 | 0.9 | 2,254 → 3,246 (4.3×) | 2,819 → 4,407 (3.1×) | 3,853 (4.1×) | 5,272 (3.0×) |
| 62 | 0.9 | 1,475 → 2,486 (5.6×) | 1,620 → 3,401 (4.1×) | 2,802 (5.7×) | 3,993 (4.0×) |
| 31 | 0.9 | 794 → 1,740 (7.9×) | 951 → 2,801 (4.9×) | 1,983 (8.0×) | 3,150 (5.0×) |
| 31 | 0.95 | 1,624 → 4,143 (6.2×) | 1,774 → 6,775 (3.8×) | 4,643 (6.5×) | 7,735 (3.9×) |
| 31 | 0.99 | 5,645 → 22,868 (4.3×) | 5,721 → 35,275 (2.8×) | 25,722 (4.7×) | 39,168 (3.1×) |

- **The honest prize at 31 rows on yahoo is 8 times at recall 0.9, 6 at 0.95 and 4.3 at 0.99 (flat cells), not 14
  to 17.** With leave-out keys the spread adds almost nothing below 125 rows (flat 31: 1,740 against μ's 1,983).
- **Flat cells beat nested cells by 1.6 times at 31 rows** once memory is removed (1,740 against 2,801), where the
  exact keys said 1.2. Nested sub-cells inherit their parent's boundary; that costs more than it looked.
- Exact keys are not wrong for an index that stores each cell's own exact statistics: such an index has the memory.
  But a 31-row cell's exact spread can only be stored as something about as large as the cell, so for any compact
  cell description the leave-out curve is the one to plan with.

**LAION (999,448 × 512; image queries held out, in-distribution; text queries OOD), seed 0, nested cells**
[measured; `leaveout.py`]: rows, exact → leave-out keys (factor below 2,000-row clusters with the same key).

| rows/cell | recall | image μ | image μ+ψσ | text μ | text μ+ψσ |
|---|---|---|---|---|---|
| 2,000 | 0.9 | 21,315 → 21,604 | 10,616 → 10,780 | 59,374 → 59,964 | 26,758 → 28,297 |
| 125 | 0.9 | 5,396 → 5,876 (3.7×) | 2,394 → 3,157 (3.4×) | 20,843 → 23,130 (2.6×) | 6,659 → 10,774 (2.6×) |
| 31 | 0.9 | 2,672 → 3,349 (6.5×) | 1,143 → 2,109 (5.1×) | 11,183 → 15,058 (4.0×) | 2,651 → 8,436 (3.4×) |
| 31 | 0.95 | 7,152 → 9,189 (5.2×) | 2,324 → 5,117 (4.0×) | 29,330 → 40,278 (3.1×) | 5,301 → 21,034 (2.6×) |
| 31 | 0.99 | 43,791 → 54,182 (3.5×) | 8,499 → 22,541 (3.0×) | 151,786 → 204,653 (2.1×) | 19,545 → 103,341 (1.5×) |

**S3 verdict: failed on two of two corpora** (leave-out μ over exact μ at 31 rows, recall 0.9: yahoo 1.33, LAION
image 1.25, LAION text 1.35; bar 1.25). With the spread, memory is two thirds or more of the exact-key gain:
μ+ψσ at 31 rows reads 1.8 (LAION image), 3.2 (LAION text) and 2.9 (yahoo) times more rows once the answers are left
out. For OOD text queries at recall 0.99 the leave-out gain of 31-row cells over 2,000-row clusters is only 1.5
times. The honest prize curve is the leave-out one; full tables `out/tables_m3_m6.md` T1-LO and S3.

## Measurement 3: composed centres (with tests S1, S2, S5)

Cells (c, j) inside prep's 2,000-row parents with key μ_c + q·w_j (`add`: a residual codebook shared by the parents
of each of G groups; `rvq`, `tree`: two shared stages; `imi`: inverted multi-index with OPQ, PCA-balanced and random
rotations, no parent). Cells read in decreasing composed score, no spread; "exact mean, same cells" re-ranks the same
cells by their exact means (separating membership from key). Comparator: exact nested sub-centres (free per-parent
k-means) and exact flat centres at the same cell count, μ order [measured; `compose.py`, yahoo seed 0].

**Yahoo, recall 0.9, rows** (ratio to exact nested μ; codewords + parents scored, as a share of flat K):

| rows/cell | exact nested μ (leave-out) / flat μ | best composed: add G64 raw | add G = G_lim (9) raw | rvq / tree G_lim | imi OPQ | add G_lim raw, exact mean of same cells |
|---|---|---|---|---|---|---|
| 500 | 9,073 (9,376) / 7,201 | 11,937 (1.32; 0.44 of K) | 13,321 (1.47; 0.28) | 14,196 / 13,606 (1.56 / 1.50) | 33,957 (3.7) | 11,835 |
| 125 | 4,850 (5,272) / 3,505 | 8,340 (1.72; 0.25) | 10,254 (2.11; 0.089) | 12,181 / 12,362 (2.5) | 19,912 (4.1) | 7,924 |

Parents alone (μ) read 15,780 rows. **Verdict against measurement 3's bar** (≤ 1.25 times the rows of exact centres
at the same cell count with ≤ a tenth of the centre scores, at some size ≤ 250): **failed by every arm on yahoo at
125 rows** (the only arm under a tenth of K, add G_lim raw, reads 2.1 times nested and 2.9 times flat). The 31-row
size, seeds 1 and 2 and LAION are running; full table `out/tables_m3_m6.md` T3.

- Both losses are large: membership by a shared codeword (exact means of the composed cells read 7,924 rows against
  the free cells' 4,850, 1.6 times) and the key itself (10,254 against 7,924, 1.3 times). Against the free cells'
  leave-out means (5,272), which carry no memory, composed keys still read 1.9 times.
- More groups help steadily (G = 1, 4, 9, 16, 64: 11,333, 11,267, 10,254, 9,406, 8,340 rows) but G = 64 already
  scores a quarter of K. Whitening the residuals before fitting the codebook is much worse at every G (λ 0.05 to
  0.18); a rotation alone is a no-op for a Euclidean codebook and was not run. Two stages (rvq, tree) are no better
  than one stage at the same F (S6: rvq/tree read 1.0 to 1.2 times add's rows at 500, 1.2 at 125, so S6's bar
  of 1.2 is met at 500 and on the edge at 125). The inverted multi-index without a parent is 4 to 9 times worse.

**S1, the variance ledger** (yahoo seed 0, shares of V_tot, per query then averaged):

| b | system | ϑ_c | ϑ_ex(free) | ϑ_ex(sys) | ϑ_key(sys) | λ | membership ratio | key ratio | slope |
|---|---|---|---|---|---|---|---|---|---|
| 500 | add G9 raw | 0.417 | 0.475 | 0.465 | 0.453 | 0.62 | 0.82 | 0.97 | 1.00 |
| 125 | add G9 raw | 0.417 | 0.532 | 0.512 | 0.487 | 0.61 | 0.83 | 0.95 | 1.00 |
| 125 | add G64 raw | 0.417 | 0.532 | 0.514 | 0.493 | 0.66 | 0.84 | 0.96 | 0.97 |
| 125 | rvq / tree G9 4×4 | 0.417 | 0.532 | 0.50 | 0.475 | 0.50 / 0.52 | 0.71 / 0.73 | 0.95 | 1.00 |

The ledger looks healthy (λ = 0.6 to 0.66, above S1 (a)'s 0.6 at G_lim; b = 31 pending), yet rows are 2 times worse.
**So S1 (c) is failing on yahoo**: a composed key that keeps 0.6 of the free cells' extra share reads twice their
rows; the variance share is not the summary that predicts rows at small cells. (S1 (b): the membership ratio, 0.71
to 0.87, is the smaller of the two at every G, as predicted.)

**S2, composed keys with a spread** (yahoo seed 0, recall 0.9, rows; the parents' exact μ+ψσ read 13,271 and the
free cells' 2,819 exact, 4,407 leave-out):

| b | system | σ = 0 | (ii) parent σ scaled | (iii) group-code exact | (iii) rank 16 | (iv) cell exact | exact mean, (iv) |
|---|---|---|---|---|---|---|---|
| 500 | add G9 raw | 13,321 | 11,290 | 13,225 | 13,321 | 8,884 | 8,826 |
| 125 | add G9 raw | 10,254 | 9,101 | 9,968 | 10,222 | 4,712 | 4,463 |

S2 (a): (iii) rank 16 over the parents' μ+ψσ = 1.00 (500) and 0.77 (125): **above the kill line of 0.7 on yahoo**.
(b): 3.6 times the free cells at 125 (kill above 2.5). (c): (iii) is 2.2 times (iv), but (iv) is a cell's own exact
spread and S3 shows that at 125 rows a good part of its worth is memory. A spread pooled over a group and a code
carries nothing (ψ = 0 is best); the useful spread is the parent's own (arm (ii), 0.89 of σ = 0's rows).

**S5, the lazy two-stage reader with composed keys** (yahoo, add G_lim raw, b = 125, recall 0.9 / 0.95): 9.4 / 26.5
parents opened (the flat order reads 6.5 / 12.4), 2.7 / 4.6 groups touched, 151 / 424 cell keys formed for 10,200 /
20,863 rows. Bars: (a) keys ≤ 0.25 a row: met; (b) opened ≤ 2 times the flat order: met at 0.9, failed at 0.95;
(c) groups·F ≤ K₁: met. These are counts; no opening cost is charged (coordinator's note: the 8.1 µs figure is the
cost model's intercept, not a measured opening).

**Yahoo, 31 rows, seed 0, recall 0.9 / 0.95** [measured; `compose.py`]: exact nested μ 2,368 / 5,784 (leave-out
3,150 / 7,735), exact flat μ 1,508 / 3,467 (leave-out 1,983 / 4,643), parents μ 15,780 / 30,079.

| system | scored (share of flat K = 21,849) | rows 0.9 (ratio to nested μ) | rows 0.95 | exact mean of same cells, 0.9 | λ (S1) |
|---|---|---|---|---|---|
| add G1 raw | 404 (0.018) | 8,091 (3.4) | 15,626 | 5,334 | 0.50 |
| add G = G_lim (9) raw | 924 (0.042) | 6,834 (2.9) | 14,232 | 4,371 | 0.58 |
| add G16 raw | 1,379 (0.063) | 6,593 (2.8) | 13,696 | 4,261 | 0.60 |
| add G64 raw | 4,499 (0.21) | 5,094 (2.2) | 11,485 | 4,064 | 0.65 |
| rvq / tree G_lim 16×4 | 487 / 547 | 9,325 / 9,314 (3.9) | 18,853 / 19,275 | 5,954 / 5,907 | 0.52 / – |
| imi OPQ 148×148 | 296 (0.014) | 13,084 (5.5) | 25,584 | 7,527 | 0.11 |

- **Fails measurement 3's bar at 31 rows too** (best arm under a tenth of K: G16, 2.8 times nested, 4.4 times flat).
  Against keys without memory the ratio is still 2.2 (G_lim over nested leave-out μ) and 3.4 (over flat leave-out μ).
  What the composed key does buy is a factor over its parents: 2.3 at 31 rows and 1.5 at 125 (μ order, recall 0.9).
- **S2 (a) at 31 rows on yahoo: passes** (composed key with the rank-16 group-code spread reads 6,520 rows, 0.49 of
  the parents' 13,271 exact μ+ψσ; bar 0.5), but (b) is 6.9 times the free cells (kill above 2.5) and (c) 3.0. With
  leave-out free cells (2,801) (b) is still 2.3.
- S6 (two stages): rvq and tree at 16×4 read 1.36 times one-stage add at 31 rows: **S6 fails** (bar 1.2).
- S5 (add G_lim, 31 rows, recall 0.9): 19.9 parents opened (flat order 6.5; (b) fails), 3.9 groups, 1,296 keys for
  6,462 rows ((a) met, 0.20 a row), (c) met.

**Control: one codebook a parent (G = K₁ = 339), yahoo 125 rows**: 6,002 rows at recall 0.9 (exact means of the
same cells 5,976) against the free nested cells' 4,850 and G = 9's 10,254. So the construction is not broken: with a
private codebook it comes within 1.24 of free cells (the rest is fitting on a 200,000-row sample with a Euclidean
codebook), and **sharing the codebook across a group is what costs the factor 1.7**.

**LAION, seed 0, 125 rows, recall 0.9** [measured; `compose.py`]: rows (ratio to exact nested μ: image 5,396, text
20,843; parents' μ alone 21,315 and 59,374).

| system | scored | image | text | image, exact mean of same cells | S2 (iii) rank 16, image / text | S2 (ii) parent σ scaled, image / text |
|---|---|---|---|---|---|---|
| add G = G_lim (8) raw | 628 | 14,293 (2.65) | 50,480 (2.42) | 9,562 | 11,964 / 43,639 | 8,205 / 23,654 |
| add G = 64 raw | 1,524 | 12,061 (2.24) | 42,784 (2.05) | 9,073 | – | – |
| rvq / tree G_lim 4×4 | 536 / 548 | 17,740 / 17,042 (3.3 / 3.2) | 58,407 / 57,354 (2.8) | 11,310 / 12,057 | 14,609 / 14,003 | 9,883 / 9,805 |
| imi OPQ 89×89 | 178 | 42,210 (7.8) | 110,524 (5.3) | 25,309 | – | – |

- **Measurement 3's bar fails on LAION too**, by a wider margin than on yahoo (2.4 to 2.7 times at G_lim). The ledger
  is again healthy (λ = 0.77 at G_lim, membership ratio 0.97, key ratio 0.97: S1 (a) passes at 125 rows on LAION),
  so S1 (c), the prediction of rows from the ledger, fails on both corpora.
- S2 (a) on LAION: (iii) rank 16 over the parents' exact μ+ψσ (10,616 image, 26,758 text) = 1.13 and 1.63: **killed
  on both corpora** (bar: kill above 0.7 on two of three). (b) 5.0 and 6.6 times the free cells. The parent's own
  spread scaled (arm (ii)) is the only spread that helps: 0.77 (image) and 0.88 (text) of the parents' rows.
- S5 on LAION (add G_lim, 125, recall 0.9): image 5.9 parents opened (flat order 4.8), 2.0 groups, 95 keys for 11,894
  rows; text 26.7 parents (12.7), 4.7 groups, 427 keys for 40,549 rows. (a) and (c) met; (b) met on image, failed on
  text. 31 rows and seeds 1, 2 are queued.

## Measurement 6: the exact modes

Rows left undecided by the cluster cut (Proposition 1.7.1) and the key's sorted range (Lemmas 1.7.2 to 1.7.4,
exact-key form (d)) of `01-certificates.md`, with each row's reference point its 2,000-row parent's centre, its
nested sub-cell's exact centre, or its composed centre (parent mean + shared codeword, `add` G = G_lim raw), the key
recomputed against that direction. **Idealised**: float64 from the f32 rows, no rounding allowances, R² = the
largest ‖x‖² of the corpus, a support table with exact per-cell extremes whose anchors are the 339 parents' centre
directions (the same for every arrangement; the query's anchor its nearest one); "range only" drops the table. Not
the library's kernel. [measured; `exact.py`, seed 0, all 1,000 queries]

**Yahoo (item queries, held out)**: share of the 677,305 rows undecided, table + range (range only).

| reference point | cells | k-NN (t = τ₁₀) | 0.01 % answer | 1 % answer | cells with no undecided row (k-NN) | key ranges to locate |
|---|---|---|---|---|---|---|
| parent, 2,000 | 339 | 99.46 % (99.59) | 99.94 % | 100.00 % | 0 | 339 |
| sub-cell, 500 | 1,347 | 97.58 % (98.37) | 99.54 % | 100.00 % | 0 | 1,347 |
| sub-cell, 125 | 5,423 | 92.96 % (95.83) | 98.10 % | 99.99 % | 14 | 5,423 |
| sub-cell, 31 | 21,852 | 83.84 % (91.06) | 94.27 % | 99.92 % | 852 | 21,843 |
| composed, 500 | 1,356 | 98.87 % (99.41) | 99.85 % | 100.00 % | 0 | 1,356 |
| composed, 125 | 5,412 | 97.60 % (99.12) | 99.61 % | 100.00 % | 8 | 5,412 |
| composed, 31 | 21,032 | 94.85 % (98.36) | 98.96 % | 100.00 % | 227 | 21,020 |

- On yahoo the cut and the range decide almost nothing at 2,000-row parents (0.5 % of rows for exact k-NN): the
  clusters are wide (the key bound is the cosine of the angle between query and row about m̂, and that angle range is
  wide), so this corpus is a hard case for the exact modes whatever the cells.
- Sub-cells help a little and only at the smallest size: at 31 rows, 16 % of rows decided for exact k-NN instead of
  0.5 %, 6 % instead of 0.06 % at a 0.01 % answer, nothing at 1 %; the cut itself decides 9 of 21,852 cells and the
  query must locate a key range in every other one (21,843 ranges, against 339). Composed centres keep about a third
  of the sub-cells' gain (5 % decided at 31 rows).
- The coordinator's expectation holds on yahoo: the sound bound scales with the residual angle, which a 31-row cell
  shortens only modestly. LAION (both kinds) follows.
