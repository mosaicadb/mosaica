# Small-cells gate: results

Written as results came; the theorist read it while the gate ran. **Status: complete for this round** (25 November,
10:40 UTC). Done: yahoo (flat and nested seed 0; nested, leave-out and composed seeds 0 to 2), LAION (flat, nested,
composed and exact modes seed 0; nested, leave-out and composed seeds 1, 2), glove (flat and nested seed 0,
leave-out), measurement 5 and S4 on yahoo and LAION. Not done: measurement 4 on LAION (stopped, over 2 h), glove's
composed systems and clairvoyant figures, S7 to S10. A container restart at 01:15 UTC cost the first queue (NOTEBOOK).

Every count here is of an **idealised reader**, not the library's: whole cells read, the exact per-cell mean score
μ_c = q·m_c (m_c the cell's mean row) and the exact spread σ_c (sd of q·x over the cell's rows), exact scores inside a
read cell, the same number of cells for every query (gate A's "fixed count"), linear interpolation to a mean recall@10
over the 1,000 test queries. The clairvoyant order ranks cells by true neighbours per row (ties by μ_c + 3σ_c), as gate
A does. Tags: all figures [measured] with the dataset, size and script named, except those of measurement 2, which go
through a cost model and are [model].

Scripts (this directory): `fit_flat.py`, `fit_nested.py` (partitions), `accum.py` (μ, σ, means), `analyse_m1.py`
(measurement 1 with routing policies), `leaveout.py` (S3 and the leave-out prize curve), `model_m2.py` (2),
`compose.py` (3 with S1, S2, S5), `subq.py` (4), `variance.py` (5), `exact.py` (6), `extras.py` (S3, S4),
`tables.py`, `tables2.py`; `queue*.sh`, `q1.txt`, `q2.txt`, `cleanup.sh`, `check.py` ran them. Full tables and the
small CSVs are in `out/`.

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
- Flat 31-row cells read 17, 15 and 16 times fewer rows than flat 2,000-row clusters with exact keys (μ+ψσ, recall
  0.9, 0.95, 0.99); with leave-out keys 8.1, 6.5 and 4.3 (S3 below).

**LAION seed 0, flat and nested** [measured; `analyse_m1.py`, `leaveout.py`]: rows at recall 0.9, image / text
queries; μ+ψσ exact → leave-out; clairvoyant (nested).

| rows/cell | flat μ+ψσ image | flat μ+ψσ text | nested μ+ψσ image | nested μ+ψσ text | clairvoyant nested image / text |
|---|---|---|---|---|---|
| 2,000 | 10,616 → 10,780 | 26,758 → 28,297 | – | – | 6,030 / 9,002 (whole clusters) |
| 500 | 4,324 → 4,656 | 12,792 → 15,097 | 5,281 → 5,800 | 14,418 → 16,984 | 2,008 / 2,850 |
| 125 | 2,330 → 2,774 | 6,510 → 9,945 | 2,394 → 3,157 | 6,659 → 10,774 | 705 / 861 |
| 31 | 944 → 1,585 | 2,157 → 6,328 | 1,143 → 2,109 | 2,651 → 8,436 | 257 / 290 |

- With leave-out keys flat 31-row cells read 6.8 (image) and 4.5 (text) times fewer rows than 2,000-row clusters
  at recall 0.9, 5.9 and 3.6 at 0.95, 3.6 and 1.6 at 0.99. Out-of-distribution text gains least, and least of all
  at high recall.
- **The audit's 21 to 36 times reproduces** (clairvoyant over whole 2,000-row clusters / clairvoyant over 31-row
  nested cells, recall 0.9): yahoo 28.7, LAION image 23.4, LAION text 31.0 (32.6, 27.6, 35.0 at 0.95). But the
  clairvoyant reads about 6 to 7 cells whatever their size, so this ratio is the cell size itself (2,000/31 = 65
  times, less the answers' spread over cells) and says nothing about what a router can reach; the static order
  without memory reaches a fifth to a third of it.

**Glove (1,183,514 × 100, held-out item queries, in-distribution), seed 0** [measured; `leaveout.py`]: rows at
recall 0.9 / 0.95 / 0.99, exact → leave-out keys (factor below 2,000-row clusters with leave-out keys).

| rows/cell | flat μ+ψσ | flat μ (leave-out) | nested μ+ψσ |
|---|---|---|---|
| 2,000 | 50,903 → 53,594 / 113,892 → 123,010 / 328,242 → 344,390 | 72,102 / 160,082 / 433,674 | – |
| 500 | 33,322 → 39,769 (1.3×) / 79,023 → 96,114 / 244,939 → 311,937 | 53,742 / 124,329 / 350,590 | 32,254 → 39,554 / 76,255 → 93,003 / 248,660 → 291,747 |
| 125 | 21,159 → 31,927 (1.7×) / 48,260 → 76,391 (1.6×) / 155,949 → 286,382 (1.2×) | 39,113 / 90,967 / 329,815 | 18,563 → 32,950 / 45,064 → 80,502 / 143,256 → 266,962 |
| 31 | 8,319 → 23,103 (2.3×) / 17,829 → 62,896 (2.0×) / 61,945 → 241,566 (1.4×) | 26,652 / 70,948 / 263,850 | 8,288 → 28,384 / 19,578 → 72,448 / 65,743 → 251,841 |

- **On glove small cells are worth little once memory is removed**: 2.3, 2.0 and 1.4 times at 31 rows (exact keys
  said 6.1, 6.4, 5.3). S3 fails here too (leave-out μ over exact μ at 31 rows: 1.34 flat, 1.37 nested; μ+ψσ 2.8
  and 3.4).
- Gate A's glove figure at 1,000 rows (μ+ψσ 40,722, seed mean) matches this instrument's seed 0 (41,906).

## Measurement 2: where routing eats the gain

**Counts first** (for the bill to be made with the harness's constants once `gates/harness/READY` exists; the
coordinator notes that the library's 8.1 µs "opening cost" is its cost model's intercept, not a measured opening, so
nothing here rests on it). Flat cells, leave-out keys, μ+ψσ, recall 0.9, seed 0 [measured; `leaveout.py`]: centres
scored K, rows read, cells read.

| rows/cell | yahoo: K, rows, cells | LAION image: K, rows, cells | LAION text: K, rows, cells |
|---|---|---|---|
| 2,000 | 339, 13,833, 7 | 500, 10,780, 5 | 500, 28,297, 13 |
| 1,000 | 677, 8,746, 8 | 999, 7,502, 7 | 999, 21,067, 21 |
| 500 | 1,355, 5,830, 11 | 1,999, 4,656, 8 | 1,999, 15,097, 30 |
| 250 | 2,709, 4,136, 15 | 3,998, 3,575, 12 | 3,998, 11,441, 45 |
| 125 | 5,418, 3,246, 24 | 7,996, 2,774, 17 | 7,996, 9,945, 86 |
| 62 | 10,924, 2,486, 36 | 16,120, 2,100, 24 | 16,120, 7,849, 125 |
| 31 | 21,849, 1,740, 50 | 32,240, 1,585, 37 | 32,240, 6,328, 193 |

Glove (K, rows, cells): 2,000: 592, 53,594, 23; 500: 2,367, 39,769, 62; 125: 9,468, 31,927, 152; 31: 38,178,
23,103, 482.

Nested readers (exact keys; measurement 1, T1b): the lazy best-first reader at 31 rows scores about 2,500 centres
(339 parents + the sub-centres of about 34 opened parents) at recall 0.9 on yahoo, the best-P reader 1,876 (24
parents); composed readers (S5) open 20 to 81 parents at 31 rows. These parent counts are the inputs S10 needs.

**Time under a provisional model** [model; `model_m2.py`, `out/tables_m2.md`]. Unit: one row read. time = rows +
c·K (+ c·K more for the μ+ψσ order: one spread per scored cell, optimistic; the library's σ costs about 26 rows) +
e·(cells read). c = n/18.5 ("parity": an 8-bit centre against an 18.5 B first-level row, proposal 04) or n/100
("stream": int8 centres streamed at about 5 GB/s against 0.022 µs a row, NOTEBOOK 00:05); e = 0 or 20 (the
library model's 0.44 µs for a cluster read directly; a model constant, not a measurement). Leave-out rows
throughout, so the bound is reachable by a compact cell description.

| dataset, queries | model (c, e) | recall | flat optimum: size, time | routing-free at 125 / 31 | prize (flat optimum / routing-free) at 125 / 62 / 31 |
|---|---|---|---|---|---|
| yahoo item | parity (20.8, 0) | 0.9 | 2,000, 23,282 | 3,246 / 1,740 | 7.2 / 9.4 / 13.4 |
| yahoo item | parity (20.8, 0) | 0.99 | 1,000, 96,391 | 43,343 / 22,868 | 2.2 / 2.7 / 4.2 |
| yahoo item | stream (3.8, 20) | 0.9 | 500, 12,590 | 3,730 / 2,730 | 3.4 / 3.9 / 4.6 |
| yahoo item | stream (3.8, 20) | 0.95 | 500, 20,497 | 8,944 / 6,679 | 2.3 / 2.7 / 3.1 |
| yahoo item | stream (3.8, 20) | 0.99 | 250, 61,125 | 50,463 / 37,538 | 1.2 / 1.3 / 1.6 |
| LAION image | parity (27.7, 0) | 0.9 | 2,000, 35,442 | 2,774 / 1,585 | 12.8 / 16.9 / 22.4 |
| LAION image | stream (5.1, 20) | 0.9 | 2,000, 15,998 | 3,110 / 2,320 | 5.1 / 6.2 / 6.9 |
| LAION image | stream (5.1, 20) | 0.99 | 500, 60,056 | 25,265 / 27,932 | 2.4 / 2.5 / 2.2 |
| LAION text | parity (27.7, 0) | 0.9 | 2,000, 55,972 | 9,945 / 6,328 | 5.6 / 7.1 / 8.8 |
| LAION text | stream (5.1, 20) | 0.9 | 1,000, 31,710 | 11,658 / 10,198 | 2.7 / 3.1 / 3.1 |
| LAION text | stream (5.1, 20) | 0.99 | 500, 137,097 | 112,765 / 154,143 | 1.2 / 1.2 / 0.9 |
| glove item | parity (5.4, 0) | 0.9 | 1,000, 59,522 | 31,927 / 23,103 | 1.9 / 2.2 / 2.6 |
| glove item | stream (1.0, 20) | 0.9 | 250, 44,909 | 34,977 / 32,743 | 1.3 / 1.4 / 1.4 |
| glove item | stream (1.0, 20) | 0.99 | 62, 268,243 | 323,942 / 363,466 | 0.8 / 1.0 / 0.7 |

- **Under flat routing the time-optimal cell is 500 to 2,000 rows** (2,000 or 1,000 at parity cost, 250 to 1,000 at
  stream cost). Below it the centre scan dominates: at 31 rows yahoo scores 21,849 centres to read 1,740 rows.
- **The routing-free prize**, at the stream cost with 20 rows a cell read: 3.4 to 4.6 times (yahoo), 5 to 7 (LAION
  image), 2.7 to 3.1 (LAION text) and 1.3 to 1.4 (glove, where n = 100 makes centres cheap) at recall 0.9, falling to 1.2 to 2.5 at 0.99 (and below 1 for OOD text at 31
  rows, where the cells read cost more than they save). At parity cost it is 7 to 22 times at recall 0.9, because
  flat routing is then so expensive.
- Most of that prize is already there at 125 rows (3.4 of 4.6 on yahoo, 5.1 of 6.9 on LAION image at stream cost).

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

**Three seeds, yahoo nested cells** [measured; `leaveout.py`, seeds 0, 1, 2]: leave-out over exact rows, μ and μ+ψσ,
per seed at recall 0.9: 31 rows 1.33 / 1.36 / 1.32 and 2.94 / 2.89 / 2.86; 125 rows 1.09 / 1.10 / 1.08 and
1.56 / 1.56 / 1.55; 500 rows 1.03 / 1.02 / 1.03 and 1.15 / 1.17 / 1.15. The seeds agree to 0.05: the effect is not
noise.

**Three seeds, LAION nested cells** [measured; `leaveout.py`, seeds 0, 1, 2, recall 0.9]: leave-out over exact,
μ and μ+ψσ: image 31 rows 1.25 / 1.27 / 1.27 and 1.85 / 1.87 / 1.84; image 125 rows 1.09 / 1.09 / 1.08 and 1.32 /
1.32 / 1.29; text 31 rows 1.35 / 1.33 / 1.33 and 3.18 / 3.40 / 3.39; text 125 rows 1.11 / 1.10 / 1.07 and 1.62 /
1.70 / 1.65. **S3 fails on both corpora on every seed** (μ ratio at 31 rows ≥ 1.25; with the spread far above).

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

**LAION, 31 rows, seed 0, recall 0.9** [measured; `compose.py`, run per query kind with `COMPOSE_LIGHT`]: exact
nested μ: image 2,672 (leave-out 3,349), text 11,183 (15,058); parents' μ 21,315 and 59,374.

| system | scored | image rows (ratio to nested μ) | text rows (ratio) | image, exact mean of same cells | λ image / text (S1) | membership ratio image / text |
|---|---|---|---|---|---|---|
| add G1 raw | 565 | 12,665 (4.7) | 43,196 (3.9) | 6,268 | 0.85 / 0.44 | 1.08 / 0.73 |
| add G = G_lim (8) raw | 1,020 | 9,974 (3.7) | 35,959 (3.2) | 5,631 | 0.82 / 0.49 | 1.03 / 0.75 |
| add G16 raw | 1,540 | 9,128 (3.4) | 36,347 (3.3) | 5,622 | 0.81 / 0.50 | 1.01 / 0.76 |
| add G64 raw | 4,660 | 7,902 (3.0) | 29,864 (2.7) | 5,516 | 0.77 / 0.57 | 0.94 / 0.78 |
| rvq / tree G_lim 16×4 | 632 / 692 | 14,442 / 14,580 (5.4) | 49,784 / 50,165 (4.5) | 7,161 / 7,631 | 0.87 / 0.43, 0.90 / 0.44 | 1.09 / 0.70 |
| imi OPQ 180×180 | 360 | 25,409 (9.5) | 66,558 (6.0) | 13,217 | 0.15 / −0.02 | 0.56 / 0.40 |

- **Fails measurement 3's bar on LAION at 31 rows too** (3 to 4.7 times the exact nested centres' rows at a tenth of
  the centre scores or fewer).
- **The ledger and the rows disagree outright on LAION image**: the shared-codebook cells explain *more* of the score
  variance than the free cells (membership ratio 1.03 to 1.11, λ 0.82 to 0.90), yet read 3.7 to 5.4 times their
  rows, and even re-ranked by their own exact means read 2.1 times. Variance share is a statement about all cells;
  rows depend on whether the answers' cell stands out, and per-parent k-means cells isolate dense groups of rows
  that a codebook shared across parents cuts through. **S1 (c) fails** (the ledger does not predict rows), and
  **S1 (a)** at b = 31, G = G_lim gives λ = 0.58 (yahoo), 0.82 (LAION image), 0.49 (LAION text): not ≥ 0.6 on two
  corpora in and out of distribution; not below 0.4 on two either (the "fall back to larger G" band).
- S2 at 31 rows (add G_lim, recall 0.9): (iii) rank 16 over the parents' exact μ+ψσ = 0.82 (image), 1.13 (text);
  with yahoo's 0.49, **S2 (a) is killed** (above 0.7 on two of three). The parent's own spread (arm (ii)) is again
  the useful one (image 6,046, text 18,524 rows).
- S5 (add G_lim, 31 rows, recall 0.9): image 25.0 parents opened (flat order 4.8), 3.5 groups, 1,626 keys for 8,692
  rows; text 80.7 parents (12.7), 6.8 groups, 5,243 keys for 30,205 rows. (a) met (0.19 and 0.17 keys a row), (b)
  failed on both (5 to 6 times the flat order's parents), (c) met.

**Three seeds, yahoo, add G = G_lim raw** [measured; seeds 0, 1, 2; `COMPOSE_GS=9`]: composed rows over exact nested
μ rows of the same seed (over leave-out nested μ in brackets), recall 0.9: 31 rows 2.89 / 2.69 / 2.74 (2.17 / 1.98 /
2.07); 125 rows 2.11 / 2.25 / 1.94 (1.94 / 2.05 / 1.79). At 0.95: 31 rows 2.46 / 2.41 / 2.40; 125 rows 1.89 / 1.88 /
1.75. The bar (1.25) is missed by a factor 1.5 to 2.3 on every seed, far outside the 8 to 15 % that three seeds
resolve.

**Three seeds, LAION, add G = G_lim raw** [measured; `COMPOSE_GS=8`]: composed rows over exact nested μ of the same
seed (over leave-out nested μ), recall 0.9: image 31 rows 3.73 / 3.96 / 3.79 (2.98 / 3.13 / 2.98), image 125 rows
2.65 / 2.87 / 2.90 (2.43 / 2.63 / 2.69); text 31 rows 3.22 / 2.99 / 3.17 (2.39 / 2.24 / 2.37), text 125 rows 2.42 /
2.30 / 2.31 (2.18 / 2.10 / 2.16). The bar fails on every seed of both corpora.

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

## Measurement 4: how precise must a sub-centre be?

Nested cells, every sub-centre's offset from its parent's mean product-quantised at b bits in total (random
rotation, then b/8 sub-vectors of 256 Euclidean k-means codewords each, trained on all the offsets of the
partition); cells read in decreasing q·m_parent + q·ô (μ order, no spread) [measured; `subq.py`, yahoo seed 0].

| rows/cell | b = 0 (parent) | 8 | 16 | 32 | 64 | 128 | 256 | exact | relative offset error at 64 / 256 bits |
|---|---|---|---|---|---|---|---|---|---|
| 31 | 15,621 | 9,189 | 8,614 | 7,474 | 6,206 | 4,857 | 3,485 | 2,368 | 0.85 / 0.67 |
| 125 | 15,590 | 11,211 | 10,520 | 9,786 | 8,877 | 7,583 | 6,297 | 4,850 | 0.81 / 0.63 |
| 500 | 15,525 | 13,012 | 12,354 | 11,974 | 11,222 | 10,756 | 10,004 | 9,073 | 0.75 / 0.56 |

(recall 0.9; 0.95 and 0.99 in `out/tables_m3_m6.md` T4.) Rows fall steadily with bits and are still 1.5 times the
exact sub-centre's at 256 bits; even 8 bits (one codeword index) takes 40 % of the gain at 31 rows. The exact keys
include memory (S3: leave-out exact μ reads 3,150 at 31 rows), and a 256-bit code reads 3,485, close to that.

**When does a stored sub-centre stop paying** [model: bytes, not time]: charge each sub-centre scored at b/8 bytes
against an 18.5 B first-level row, with the sub-centres scored by the lazy reader of measurement 1 (2,214 at 31
rows, 642 at 125, 237 at 500, recall 0.9). Rows-equivalent at b = 128 / 256 / exact (8 bits a dimension = 384 B):
31 rows 6,771 / 7,315 / 48,326; 125 rows 8,138 / 7,408 / 18,174; 500 rows 10,962 / 10,415 / 13,999; parents alone
15,600. So **an exact 8-bit sub-centre stops paying between 500 and 125 rows** (the positional budget's "near 100
rows", here a little earlier because the lazy reader scores 3 to 4 times the sub-centres the budget assumed), while
**a 128- to 256-bit coded sub-centre pays at every size and is best near 31 to 125 rows** (2.1 to 2.3 times below
the parents in this bytes count). Per row of a cell, 256 bits is 1.0 B at 31 rows and 0.26 B at 125, beside the
row's own 18.5 B first level.

## Measurement 5: why sub-centres helped so little in gate A

[measured; `variance.py`, yahoo seed 0.] Share of a 2,000-row cluster's within-cluster variance of q·x explained by
its sub-cells (Σ n_s(μ_s − μ_p)² / (n_p σ_p²)), and where the answers that set the cost sit (the hardest 10 % and 2 %
of (query, answer) pairs by rows read before their sub-cell under the all-sub-centres μ+3σ order).

| rows/cell | share: answer clusters / clusters read to 0.95 / all | answer's sub-cell rank in its parent (0 best): all / hardest 10 % / 2 % | in the parent's top quarter: all / 10 % / 2 % | parent among those read to 0.95: all / 10 % / 2 % | parent's rank (median): all / 2 % |
|---|---|---|---|---|---|
| 31 | 0.43 / 0.39 / 0.28 | 0.03 / 0.09 / 0.11 | 0.99 / 0.91 / 0.85 | 0.95 / 0.76 / 0.43 | 0 / 16 |
| 125 | 0.33 / 0.29 / 0.18 | 0.06 / 0.17 / 0.18 | 0.94 / 0.76 / 0.76 | 0.95 / 0.63 / 0.17 | 0 / 32 |
| 500 | 0.20 / 0.17 / 0.09 | 0.11 / 0.27 / 0.29 | 0.81 / 0.57 / 0.55 | 0.95 / 0.56 / 0.05 | 0 / 46 |
| 1,000 | 0.11 / 0.09 / 0.04 | 0.13 / 0.27 / 0.31 | 0.85 / 0.69 / 0.65 | 0.95 / 0.54 / 0.02 | 0 / 46 |

- Sub-cells of 125 rows (gate A's 16 a cluster at 2,000) explain a third of the within-cluster variance in the
  clusters that hold answers, and a fifth over all clusters: most of the within-cluster spread is not between
  sub-cells.
- **The costly answers sit in sub-cells that rank well inside their parent but in parents that rank badly**: the
  hardest 2 % of answers are in their parent's top quarter 76 to 85 % of the time (sub-cells of 31 to 125 rows),
  yet their parent is outside the set read to recall 0.95 in 57 to 83 % of cases (median parent rank 16 to 46).
  Gate A used sub-centres only to reorder *whole* clusters, so a good sub-cell could lift its parent by at most what
  that sub-cell's key adds to the parent's: the order of parents, which sets the cost at high recall, barely moves.
  Reading the sub-cell alone (measurement 1) is what turns the sub-centre's information into fewer rows. These
  shares are of exact sub-cell means and include S3's memory.

**LAION, seed 0** [measured; `variance.py`], same columns, image / text:

| rows/cell | share: answer / read / all | rank in parent: all / 10 % / 2 % | top quarter: all / 10 % / 2 % | parent read to 0.95: all / 10 % / 2 % | parent rank median: all / 2 % |
|---|---|---|---|---|---|
| 31 image | 0.43 / 0.41 / 0.34 | 0.04 / 0.11 / 0.12 | 0.98 / 0.89 / 0.88 | 0.95 / 0.76 / 0.42 | 0 / 13 |
| 125 image | 0.33 / 0.31 / 0.24 | 0.06 / 0.18 / 0.20 | 0.94 / 0.73 / 0.71 | 0.95 / 0.67 / 0.26 | 0 / 18 |
| 31 text | 0.40 / 0.36 / 0.28 | 0.04 / 0.11 / 0.13 | 0.98 / 0.87 / 0.85 | 0.95 / 0.71 / 0.34 | 1 / 42 |
| 125 text | 0.30 / 0.26 / 0.19 | 0.08 / 0.18 / 0.19 | 0.91 / 0.73 / 0.71 | 0.95 / 0.63 / 0.17 | 1 / 56 |

The same pattern on LAION, more strongly for OOD text (the hardest 2 % of answers' parents rank 42 to 56th).

## Tests S4: noisy and coded sub-centre keys (chapter 6's open item 10)

[measured; `extras.py`, yahoo seed 0, recall 0.9; nested cells; share of the log gain kept,
ln(rows_parents/rows)/ln(rows_parents/rows_exact).]

| b | ρ_e | 0.1 | 0.25 | 0.5 | 1 | 2 | 4 |
|---|---|---|---|---|---|---|---|
| 31 | shrunk / unshrunk | 0.95 / 0.97 | 0.88 / 0.92 | 0.80 / 0.88 | 0.63 / 0.74 | 0.44 / 0.47 | 0.28 / 0.12 |
| 125 | shrunk / unshrunk | 0.96 / 0.98 | 0.87 / 0.91 | 0.76 / 0.85 | 0.61 / 0.65 | 0.49 / 0.47 | 0.29 / 0.02 |
| | predicted 1/(1+ρ_e) | 0.91 | 0.80 | 0.67 | 0.50 | 0.33 | 0.20 |

- S4 (a): at ρ_e = 1 (error as large as the spread) **0.61 to 0.63 of the log gain is kept** (bar: at least 0.35):
  the conjecture "a sub-centre coded as a row cannot rank" is false as a statement about ranking. The "within ±0.12
  of 1/(1 + ρ_e) at every ρ_e" bar is missed narrowly (kept is 0.07 to 0.16 *above* the prediction from ρ_e = 0.25
  to 2): data keep more than Proposition 2.2 says.
- S4 (b)(iii) (no access to the index's coder, so (iii) alone): a scalar quantiser on the top 16 or 32 principal
  coordinates of the pooled offsets reaches ρ_e = 0.38 at 128 bits (top 32 × 4 bits) at 31 rows and 0.35 at 125,
  keeping 0.50 and 0.55 of the log gain; no arm ≤ 128 bits reaches ρ_e ≤ 0.25 ("false in the usable regime" not
  shown), and arm (i) was not run, so "true as stated" cannot be decided. Coded error is worth less than independent
  noise of the same ρ_e (0.50 kept against 0.75 to 0.8 for noise at ρ_e ≈ 0.4): its error is shared across cells.

**LAION, seed 0, recall 0.9** [measured; `extras.py`]: share of the log gain kept with the shrunk noisy key, image /
text: ρ_e = 0.25: 0.80 / 0.86 (31 rows), 0.81 / 0.84 (125); ρ_e = 1: 0.51 / 0.60 and 0.52 / 0.60; ρ_e = 4: 0.19 /
0.28 and 0.22 / 0.26 (prediction 0.80, 0.50, 0.20). On LAION image the noise law 1/(1 + ρ_e) holds to ±0.02 at
every ρ_e; on text the data again keep a little more (up to +0.12). **S4 (a) passes on LAION** (≥ 0.35 kept at
ρ_e = 1, and within ±0.12 everywhere). S4 (b)(iii): the scalar quantiser on the top 32 principal coordinates at 4
bits (128 bits a cell) reaches ρ_e = 0.11 (31 rows) and 0.10 (125) on image queries but 0.46 and 0.42 on text, and
keeps only 0.49 to 0.56 (image) and 0.35 to 0.41 (text) of the log gain: "false in the usable regime" holds in
distribution and not for OOD, so the test is undecided; and **a coded error keeps much less than independent noise
of the same ρ_e** (0.49 against 0.9 at ρ_e = 0.11): the error of a shared quantiser falls on the cells that matter.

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
  shortens only modestly.

**LAION (image queries held out, in-distribution; text queries OOD), seed 0, all 1,000 queries of each kind**
[measured; `exact.py`]: share of the 999,448 rows undecided, table + range (range only).

| reference point | cells | image k-NN | image 0.01 % | image 1 % | text k-NN | text 0.01 % / 1 % | image k-NN: cells cut / with no undecided row / key ranges |
|---|---|---|---|---|---|---|---|
| parent, 2,000 | 500 | 82.7 % (94.6) | 90.1 % | 99.5 % | 100.0 % | 100.0 % / 100.0 % | 6 / 15 / 494 |
| sub-cell, 500 | 2,004 | 72.7 % (89.6) | 83.0 % | 98.5 % | 99.9 % | 99.9 % / 100.0 % | 33 / 122 / 1,971 |
| sub-cell, 125 | 7,992 | 61.8 % (83.7) | 74.4 % | 96.6 % | 99.8 % | 99.9 % / 99.9 % | 249 / 1,222 / 7,743 |
| sub-cell, 31 | 32,239 | 50.5 % (76.2) | 64.5 % | 93.3 % | 99.5 % | 99.6 % / 99.7 % | 1,747 / 11,056 / 30,492 |
| composed, 500 | 1,935 | 76.0 % (93.4) | 85.4 % | 98.7 % | 100.0 % | 100.0 % / 100.0 % | 48 / 138 / 1,887 |
| composed, 125 | 7,256 | 69.3 % (91.9) | 80.5 % | 97.7 % | 100.0 % | 100.0 % / 100.0 % | 283 / 1,006 / 6,973 |
| composed, 31 | 24,809 | 63.0 % (89.7) | 75.6 % | 96.7 % | 100.0 % | 100.0 % / 100.0 % | 1,321 / 5,761 / 23,488 |

- **For in-distribution LAION image queries the effect is not small**: 31-row sub-cells as reference points decide
  49.5 % of rows for exact k-NN against 17.3 % with the 2,000-row parent (undecided rows down 1.6 times), and 35.5 %
  against 9.9 % at a 0.01 % answer; a third of the 31-row cells hold no undecided row and 1,747 are cut whole. Most
  of the gain needs the support table (range only: 76 % undecided at 31 rows against 95 %). It shrinks fast with the
  answer size (6.7 % decided against 0.5 % at a 1 % answer) and with the cell size (125 rows: 38 % decided).
- **For OOD text queries, and for yahoo, the cut and the range decide nothing at any reference point** (≤ 0.5 % of
  rows at 31 rows): the expectation (a small effect because a sound bound scales with the whole residual) holds there.
- Composed centres keep about half the sub-cells' gain on LAION image (37 % decided at 31 rows) and a third on yahoo.
- **The layout cost is the number of ranges**: a query must locate a key range in every cell not cut, 30,492 at 31
  rows on LAION against 494 with parents, and 21,843 against 339 on yahoo. Per row decided that is about one binary
  search per 16 rows decided (LAION image, k-NN, 31 rows), and for text queries it buys nothing.

## Verdicts against the bars

| Bar | Fixed by | Verdict | Evidence |
|---|---|---|---|
| Measurement 3: composed ≤ 1.25 × the rows of exact centres at the same cell count, ≤ 1/10 of the centre scores, at some size ≤ 250 | brief | **fail**, every arm, every corpus | best arm under 1/10 of K: 1.9 to 2.3 × (yahoo 125), 2.4 to 2.9 × (yahoo 31, 3 seeds), 2.3 to 2.9 × (LAION 125, 3 seeds), 3.0 to 4.0 × (LAION 31, 3 seeds) |
| S1 (a): λ ≥ 0.6 at b = 31, G_lim, two corpora in and out of distribution | 08-TESTS | not met (between the bands) | λ = 0.58 yahoo, 0.82 LAION image, 0.49 LAION text |
| S1 (b): membership ratio the smaller | 08-TESTS | holds | membership 0.71 to 0.87 against key 0.92 to 0.97 (LAION image membership ≥ 1) |
| S1 (c): rows ratio within 1.5 of the ledger's | 08-TESTS | **fail** | ledger keeps 0.5 to 0.9 of the free cells' share, rows are 2 to 5 × theirs |
| S2 (a): composed + rank-16 spread ≤ 0.5 × the parents' μ+ψσ rows; kill above 0.7 on two of three | 08-TESTS | **killed** | 0.49 yahoo 31, 0.77 yahoo 125; 0.82 / 1.13 LAION image / text 31; 1.13 / 1.63 at 125 |
| S2 (b): ≤ 1.6 × free cells | 08-TESTS | **fail** (> 2.5) | 3.6 to 11 × |
| S2 (c): pooled spread within 1.25 of the cell's own | 08-TESTS | fail | 2.2 to 4.5 × (the cell's own spread is largely memory, S3) |
| S3: leave-out ≤ 1.25 × exact at 31 rows | 08-TESTS | **fail** on all three corpora (3 seeds each on yahoo and LAION) | μ: 1.32 to 1.36 yahoo, 1.25 to 1.27 LAION image, 1.33 to 1.35 LAION text, 1.34 to 1.37 glove; μ+ψσ: 1.8 to 3.4 |
| S4 (a): ≥ 0.35 of the log gain kept at ρ_e = 1 | 08-TESTS | **pass** (yahoo 0.61 to 0.63, LAION 0.51 to 0.60) | within ±0.12 of 1/(1+ρ_e): LAION yes (image ±0.02), yahoo missed by up to 0.04 (data keep more) |
| S4 (b)(iii) | 08-TESTS | undecided | ρ_e ≤ 0.25 at 128 bits on LAION image only (0.11); 0.35 to 0.46 on yahoo and LAION text; arm (i) not run |
| S5 (a) keys ≤ 0.25 a row | 08-TESTS | pass (0.04 to 0.20) | composed readers, 31 and 125 rows |
| S5 (b) parents opened ≤ 2 × the flat order's | 08-TESTS | **fail** at 31 rows everywhere, mixed at 125 | 3 to 6 × at 31 rows |
| S5 (c) groups × F ≤ K₁ | 08-TESTS | pass | |
| S6: two stages ≤ 1.2 × one stage | 08-TESTS | **fail** at 31 rows (1.36 yahoo, 1.45 LAION image), edge at 125 (1.19) | |
| S7, S8, S9, S10 | 08-TESTS | not run (S7 needs the leaf-floor fit; S8 nested corpus sizes; S9, S10 need the harness) | counts for S9, S10 in measurement 2 |

## What this means for the question

*Can very small cells be used if routing does not score one stored centre per cell, and how much is that worth?*
All figures are of the idealised reader, not the library's.

1. **The prize is real but a third to a half of what the exact-key curves say.** Once a cell's statistics carry no
   memory of the query's own answers, flat 31-row cells read 8.1, 6.5 and 4.3 times fewer rows than 2,000-row
   clusters on yahoo (recall 0.9, 0.95, 0.99), 6.8, 5.9, 3.6 on LAION image, 4.5, 3.6, 1.6 on LAION text (OOD) and
   only 2.3, 2.0, 1.4 on glove, against 6 to 17 times with exact spreads. Most of it is already there at 125 rows (4.3, 3.9, 2.8 at recall 0.9).
   The audit's 21 to 36 times reproduces exactly (23 to 31 at recall 0.9) and is irrelevant to routing: it is the
   clairvoyant reading about 6 cells whatever their size.
2. **Flat routing eats that prize.** Under any provisional cost of a centre the time-optimal flat cell is 500 to 2,000
   rows. A free router would win 3 to 7 times in rows at recall 0.9 in distribution on yahoo and LAION (stream cost),
   2.7 to 3.1 for OOD text, 1.3 to 1.4 on glove, and 0.7 to 2.5 at recall 0.99.
3. **The obvious cheap routers reach little of it.** Composed keys from a codebook shared by a group of parents read
   2 to 4.7 times the rows of exact cells of the same size, on three seeds and both corpora; per scored centre they
   are worth 1.2 to 1.35 times flat clusters scoring as many centres (yahoo add G_lim at 31 rows reads 6,834 rows
   with 924 scores, where flat clusters with 924 centres read about 8,980; LAION image 9,974 against about 13,400;
   text 35,959 against about 41,900), and they open 3 to 6 times as many parents as the flat order, whose cost (S10)
   is unmeasured. The inverted multi-index is 4 to 16 times worse than exact cells. A private codebook per parent
   (G = K₁) comes within 1.24 of exact cells, so it is the sharing, not the construction, that fails; the variance
   ledger does not see this (S1 (c)).
4. **What does work is a short private code per cell.** A sub-centre coded at 128 to 256 bits (16 to 32 B, 0.5 to
   1 B a row at 31 rows) keeps half to two thirds of the exact sub-centre's gain (S4: 0.5 to 0.63 of the log gain
   at ρ_e 0.4 to 1), and in a bytes count pays at every size, 2.1 to 2.3 times below the parents; an exact 8-bit
   sub-centre stops paying between 500 and 125 rows. This is proposal 04's "summary that costs like a row", and
   chapter 6's open item 10 is false as a statement about ranking.
5. **Exact modes**: small reference cells help only in-distribution queries with tight clusters (LAION image: rows
   decided for exact k-NN 17 % → 49 % at 31 rows), nothing on yahoo or OOD text, at the price of one key range per
   cell.

**Plain verdict.** Cheap routing over small cells is **not worth building in the forms tested**: shared-codebook
(composed) cells, product (multi-index) cells and two-stage residual trees all fail their bars by factors of 2 or
more, and what they buy over plainly smaller flat clusters is 1.2 to 1.35 times in rows before the cost of opening
3 to 6 times more parents. The prize that remains for a router that does not score a centre per cell is 3 to 7 times
in rows at recall 0.9 in distribution on yahoo and LAION, 2 to 3 for OOD, 1.3 on glove, and under 2.5 at recall
0.99; the only description found to
reach a useful part of it is a private 16 to 32 B code per cell, read lazily inside opened parents, whose time
depends on the parent-opening cost that S10 must measure.
