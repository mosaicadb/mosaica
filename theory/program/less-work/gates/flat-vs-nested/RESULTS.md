# Flat against nested: results

**Status: complete** (25 November 2026, 13:30 machine clock). Three seeds of all four query sets, both arms; the
bill under both price lists; a calibration of the bill against the leaves study's library timings (§6). The own
library timing of a 500-row LAION build was not run (made optional by the coordinator once the leaves study's timings
arrived; §6).

**Verdict: the direction closes for the approximate mode.** Under the cheap-open price list, with F given its stored
level, N's best compact design is 0.93 (0.87–0.99) of F's best on LAION image queries and 0.99 (0.97–1.01) on LAION
text queries at recall 0.95: it does not beat F at all, let alone by the 1.3 the bar asks [model on measured counts;
LAION 999,448 × 512, seeds 0–2; `arm_flat.py`, `arm_nest.py`, `bill.py`].

## The question

For approximate k-NN (k = 10, cosine, unit rows), which reads less and costs less at equal mean recall: **(F)** plain
smaller flat clusters with one stored routing level over their centres, or **(N)** small sub-cells nested inside
2,000-row parent clusters, each described compactly (a stored int8 sub-centre, or a 32-byte code), scored only inside
the parents a query opens? The referee's first count (`referee/referee-small-cells.md`, §4 F5: one seed, assumed unit
costs) had N within about 20% of F once F has a stored level, and losing at today's costs. This is that count done
like for like: three seeds, four query sets, the stored level built and measured, priced with the open-cost study's
measured constants.

**Bar (fixed before the measurement).** The direction closes for the approximate mode if, under the cheap-open price
list and with F given its stored level, N's best compact design (int8 or 32 B code, not the exact reference) does
not beat F's best size by a factor of at least 1.3 in the bill on both LAION image and LAION text queries at recall
0.95 (three-seed mean). It stays open if it does.

## Method

**Data** (read only, `/home/user/liminal-data/prep/`): glove (1,183,514 × 100, item queries, in-distribution), yahoo
(677,305 × 384, item queries, in-distribution), LAION (999,448 × 512; image queries in-distribution; text queries
OOD: captions against images). 1,000 test queries a set, exact top 10 by cosine. Seeds 0, 1, 2 throughout.

**The reader** is the small-cells gate's idealised one: whole cells read, exact scores inside a read cell, the same
number of cells read for every query, rows and recall averaged over the 1,000 queries and interpolated linearly to
mean recall@10 of 0.9, 0.95 and 0.99. **Leave-out keys throughout**: for each query, every cell (flat cell, parent or
sub-cell) that holds some of its true ten has its mean, its spread and any description of it recomputed without those
rows before a key or a code is formed (the gate's S3; the referee's F3). Groups of the stored level take their
statistics from their cells' leave-out sums, so they are leave-out too.

**Arm F** (`arm_flat.py`). Flat spherical k-means cells of 250, 500, 1,000 and 2,000 rows: prep's partitions at 1,000
and 2,000 rows; at 250 and 500 rows the gate's `fit_flat.py` recipe (rng(1000·size + seed), K = N/size, a
200,000-row sample, 12 iterations), the gate's fits for seed 0 (and yahoo seed 1), `fit.py` here for the rest. Key
μ_c + ψσ_c, ψ on the grid 0 to 6. Two readers:
- *every centre scored* (K centres);
- *a stored level over the centres, built here*: the cells' centres (their unit mean rows) clustered by prep's
  spherical k-means (rng(1000·K_top + seed), 12 iterations) into K_top = round(√K) or round(K/16) groups; every group
  centre scored, groups ranked by μ_g + ψ_gσ_g (the mean and spread of the scores of the group's rows, ψ_g in 0 to 6),
  and only the cells of the best G groups scored, keyed and read (G on a grid from 1 to 192). Centres scored = K_top
  + the cells of the G groups opened, per query, averaged.

**Arm N** (`arm_nest.py`). Sub-cells of 125 and 31 rows inside prep's 2,000-row parents (the gate's `fit_nested.py`
partitions). Best-P policy: the P best parents by μ_p + 3σ_p (leave-out) are opened, every sub-cell of an opened
parent gets a key, the cells are read in decreasing key, nothing else is read; P on a grid from 2 to 256, and all
parents. Sub-cell key = the description's score + ψσ_p, the parent's own spread (the referee's arm in `r7_spread.py`),
ψ on 0 to 5. Descriptions:
- *int8*: the sub-centre (the cell's mean row) in int8 with one scale a vector: n bytes a cell;
- *32 B code, 256 words*: a product quantiser of the offset from the parent's mean row after a random rotation, 32
  sub-vectors of 8 bits (codebooks fitted on all offsets of the partition, as the referee's r3/r5/r7 and the gate's
  `subq.py`); key μ_p + q·ô; its per-query table is counted as 256 centre scores;
- *32 B code, 16 words*: the same 256 bits as 64 sub-vectors of 4 bits; table = 16 centre scores;
- *exact* (reference): the exact leave-out sub-centre mean score, the room any better code has.
ψ_p = 3 is fixed: 2, 3 and 4 were tried on yahoo, 125 rows, seed 0, every description, and differ by under 2% in
rows (NOTEBOOK).

**Counts recorded** for every setting at each recall (`out/F_<corpus>_s<seed>.csv`, `out/N_<corpus>_s<seed>_<size>.csv`):
rows read; cells read (F) or sub-cells read and distinct parents read (N); keys formed (N: the sub-cells of the P
opened parents); centres scored (F: all levels; N: the parents plus the code's table).

**The bill** [model] (`bill.py`), in u, one first-level row read, the open-cost study's unit. Constants from
`gates/open-cost/RESULTS.md` §1 at the index nearest the parents (LAION and glove 2,000 rows a cluster, yahoo 1,000:
its 2,000-row build was lost), the mean of recall 0.9 and 0.95, per query set:

| constant | from | LAION image | LAION text | yahoo | glove |
|---|---|---|---|---|---|
| a candidate row | Table 1A (candidates + level rows) / Table 1B candidates | 4.18 | 4.00 | 4.94 | 2.72 |
| a centre scored and ordered | Table 1C centre score + Table 1A order / K | 14.4 | 18.2 | 9.2 | 11.5 |
| a key formed: int8 (and exact) / 32 B code 256 words / 16 words | int8: as a centre; code: Table 1A order / K + 0.2 u a look-up (§5.1) × 32 or 64 | 14.4 / 11.6 / 18.0 | 18.2 / 15.8 / 22.2 | 9.2 / 11.0 / 17.4 | 11.5 / 16.0 / 22.4 |
| opening a cluster or parent, today | Table 1C | 1,760 | 1,888 | 1,774 | 1,091 |
| a further run of a sub-cell in an opened parent, today | §5.1 (sum of measured lines) | 300 | 300 | 300 | 300 |
| cheap-open list: opening / run | §5.4, the cheap parent's target (not built) | 600 / 50 | 600 / 50 | 600 / 50 | 600 / 50 |

F's bill = row × rows + opening × cells read + centre × centres scored. N's bill = row × rows + opening × parents read
+ run × (sub-cells read − parents read) + centre × (parents + table entries) + key × keys formed. A flat cell read is
an opening; a parent opened by the policy but never read pays no opening (its sub-cells' keys come from stored
descriptions). Not priced (the same or nearly on both sides, or not measurable here): stored vectors, group set-up,
query set-up. Spreads are not priced in the main bill; a sensitivity line prices one spread (Table 1A spreads /
Table 1B clusters visited: 717, 444, 394, 129 u) per flat cell read and per parent opened. Per query set, recall,
seed and price list, each side takes its cheapest setting (size, level, groups, ψ, ψ_g for F; size, description, P,
ψ for N), chosen on the test queries for both sides alike.

**Checks against earlier figures** [measured]: yahoo seed 0, flat 250 rows, leave-out μ + ψσ at recall 0.9: 4,136 rows,
the gate's `lo_all.csv` exactly; LAION text 250 rows: 11,441 (gate 11,441). Nested 125 rows on yahoo with a 256-bit
code and the parent's spread, every parent open: 6,001 rows (the referee's r7, code of the mean with its memory:
5,967). LAION image, 31-row exact leave-out sub-centre with the parent's spread: 2,721 (r7: 2,678).

## 1. Rows read at equal recall

[measured; seed mean of three; the fewest rows over every setting; F with every centre scored (the stored level
only adds rows), N with the best P including every parent open; `out/rows_only.csv`]

| query set | recall | F 2,000 | F 1,000 | F 500 | F 250 | N 125 exact | N 125 int8 | N 125 32 B, 256 words | N 125 32 B, 16 words | N 31 exact | N 31 int8 | N 31 32 B, 256 words | N 31 32 B, 16 words |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LAION image | 0.9 | 10,844 | 7,623 | 4,876 | 3,648 | 4,209 | 4,221 | 5,001 | 5,345 | 2,724 | 2,721 | 3,600 | 4,033 |
| LAION image | 0.95 | 20,725 | 15,232 | 9,933 | 7,547 | 9,353 | 9,420 | 10,983 | 11,572 | 6,205 | 6,217 | 8,047 | 8,849 |
| LAION image | 0.99 | 67,723 | 52,413 | 39,628 | 31,169 | 42,128 | 42,032 | 44,938 | 46,713 | 28,806 | 28,659 | 33,449 | 34,681 |
| LAION text | 0.9 | 27,700 | 20,144 | 15,092 | 12,067 | 14,336 | 14,562 | 18,315 | 19,233 | 10,105 | 10,162 | 15,081 | 16,302 |
| LAION text | 0.95 | 53,867 | 41,583 | 31,686 | 26,194 | 30,893 | 31,130 | 39,460 | 39,555 | 23,324 | 23,290 | 34,327 | 35,154 |
| LAION text | 0.99 | 158,768 | 135,068 | 109,418 | 97,205 | 112,282 | 113,595 | 133,454 | 138,784 | 102,992 | 102,624 | 132,336 | 135,721 |
| yahoo item | 0.9 | 14,012 | 8,759 | 5,810 | 4,186 | 5,366 | 5,350 | 6,275 | 7,046 | 3,206 | 3,211 | 4,055 | 4,700 |
| yahoo item | 0.95 | 26,982 | 18,302 | 12,467 | 9,643 | 12,283 | 12,290 | 14,095 | 15,272 | 8,020 | 8,042 | 9,509 | 11,049 |
| yahoo item | 0.99 | 98,537 | 71,068 | 56,992 | 46,022 | 56,019 | 55,931 | 61,764 | 66,151 | 38,766 | 38,851 | 46,284 | 50,133 |
| glove item | 0.9 | 54,509 | 44,880 | 39,673 | 35,478 | 34,518 | 34,582 | 34,333 | 36,012 | 28,760 | 28,781 | 29,481 | 30,857 |
| glove item | 0.95 | 122,877 | 101,545 | 96,344 | 84,337 | 80,197 | 79,976 | 80,706 | 83,353 | 69,610 | 69,637 | 70,626 | 74,039 |
| glove item | 0.99 | 345,424 | 318,091 | 313,880 | 279,436 | 264,005 | 264,421 | 260,811 | 271,474 | 237,857 | 237,282 | 241,484 | 241,475 |

- **int8 sub-centres are the exact sub-centre** to this reader: within 1% in rows everywhere (relative error of the
  stored vector 1.3% of the offset's norm on yahoo, 7% on LAION). So the "room any better code has" over int8 is nil.
- **32 B codes cost rows**: at 31 rows 1.18 to 1.32 times the exact sub-centre's on LAION image and yahoo, 1.47 to 1.51
  on LAION text (OOD), and nothing on glove (n = 100, where 256 bits leave a relative error of 0.25 against 0.67 to
  0.74 on yahoo and LAION).
- **In rows alone, nesting at 31 rows beats the best flat size**: N 31 int8 against F 250 reads 1.34, 1.21, 1.09 times
  fewer rows on LAION image (0.9, 0.95, 0.99), 1.18, 1.12, 0.94 on LAION text, 1.30, 1.20, 1.18 on yahoo, 1.23, 1.21,
  1.18 on glove (seed means; ranges in `out/tables.md`). A 31-row nested cell reads about what a flat cell of 150 to
  200 rows would (between the 250 column and an extrapolation), as the referee found.

## 2. What the stored level does for F

[measured counts, priced with the cheap-open list to pick the setting; `out/level_effect.csv`; seed mean (range)]

The level built here (k-means over the cells' centres; K_top = √K or K/16, the cheaper one chosen) cuts the centres
scored by **5 to 8 times at 250 rows and recall 0.9** (LAION image 7.65, LAION text 5.06, yahoo 5.36; glove 3.66),
**3 to 5 times at 0.95** (5.41, 3.26, 3.24; glove 2.21) and 1.2 to 2.8 times at 0.99, at a cost of **2 to 8% more rows**
(0.9: 1.08, 1.05, 1.04, 1.02; 0.95: 1.04, 1.03, 1.03, 1.02; 0.99: 1.00). At 500 rows: 2.3 to 5.8 times fewer centres at
0.9, for 1 to 7% more rows; at 1,000 and 2,000 rows the saving falls to 1.2 to 3 times and is worth 0 to 9% of the
bill. That is chapter 6 §6.19's "3.6 to 10 times fewer centres at up to 5% more rows", and better than the referee's
assumed quarter of the centres. The K/16 level wins at 250 and 500 rows, √K at 1,000 to 2,000 (glove: K/16 throughout).

The level makes the 250 and 500-row flat sizes pay: under the cheap-open list it lowers their bill by 1.25 to 2.5
times (250 rows, 0.9 to 0.95, LAION and yahoo) and moves F's best size from 500–1,000 rows (no level) to 250–500 rows.

## 3. The bill: N's best over F's best

[model on measured counts; `bill.py`, `out/bill_*.csv`, `out/tables.md`. Each entry is F's bill over N's, so above 1
N is cheaper; seed mean (range over the three seeds). "compact N" = int8 or 32 B code; "exact N" = the leave-out exact
sub-centre at an int8 key's price.]

| query set | recall | rows: best F / best compact N | cheap-open, F with level: compact N | exact N | cheap-open, F without level: compact N | today, F with level: compact N | exact N | today, F without level: compact N |
|---|---|---|---|---|---|---|---|---|
| LAION image | 0.9 | 1.34 (1.28–1.41) | 0.95 (0.91–1.02) | 0.96 (0.92–1.02) | 1.53 (1.47–1.62) | 0.91 (0.85–0.98) | 0.91 (0.86–0.98) | 1.26 (1.21–1.34) |
| LAION image | **0.95** | 1.21 (1.13–1.32) | **0.93 (0.87–0.99)** | 0.93 (0.87–1.00) | 1.27 (1.23–1.31) | 0.88 (0.86–0.91) | 0.89 (0.86–0.91) | 1.09 (1.06–1.12) |
| LAION image | 0.99 | 1.09 (0.95–1.31) | 0.91 (0.79–1.04) | 0.90 (0.78–1.03) | 1.00 (0.93–1.11) | 0.87 (0.81–0.93) | 0.86 (0.81–0.92) | 0.89 (0.83–0.95) |
| LAION text | 0.9 | 1.18 (1.12–1.25) | 0.97 (0.96–0.99) | 0.98 (0.96–0.99) | 1.19 (1.13–1.23) | 0.89 (0.85–0.91) | 0.89 (0.86–0.92) | 0.96 (0.91–1.00) |
| LAION text | **0.95** | 1.12 (1.09–1.18) | **0.99 (0.97–1.01)** | 1.00 (0.99–1.01) | 1.10 (1.08–1.12) | 0.90 (0.89–0.91) | 0.91 (0.89–0.92) | 0.93 (0.91–0.94) |
| LAION text | 0.99 | 0.94 (0.90–0.97) | 1.00 (0.89–1.13) | 1.00 (0.89–1.11) | 1.02 (0.90–1.15) | 0.84 (0.80–0.90) | 0.85 (0.80–0.88) | 0.85 (0.81–0.91) |
| yahoo item | 0.9 | 1.30 (1.28–1.34) | 0.91 (0.90–0.92) | 0.91 (0.90–0.92) | 1.21 (1.17–1.26) | 0.88 (0.83–0.93) | 0.88 (0.83–0.93) | 1.02 (0.97–1.08) |
| yahoo item | 0.95 | 1.20 (1.14–1.28) | 0.95 (0.91–1.03) | 0.95 (0.91–1.02) | 1.06 (1.01–1.11) | 0.88 (0.84–0.93) | 0.88 (0.84–0.93) | 0.93 (0.90–0.99) |
| yahoo item | 0.99 | 1.18 (1.12–1.22) | 1.00 (0.93–1.03) | 0.99 (0.94–1.03) | 1.00 (0.95–1.03) | 0.90 (0.86–0.94) | 0.90 (0.86–0.94) | 0.90 (0.86–0.95) |
| glove item | 0.9 | 1.23 (1.16–1.28) | 1.09 (1.02–1.15) | 1.08 (1.02–1.16) | 1.12 (1.04–1.19) | 0.80 (0.76–0.84) | 0.80 (0.76–0.84) | 0.82 (0.77–0.86) |
| glove item | 0.95 | 1.21 (1.17–1.23) | 1.07 (0.99–1.12) | 1.07 (0.99–1.12) | 1.08 (1.00–1.13) | 0.80 (0.74–0.84) | 0.79 (0.74–0.83) | 0.80 (0.75–0.84) |
| glove item | 0.99 | 1.18 (1.12–1.23) | 1.06 (1.05–1.07) | 1.06 (1.05–1.07) | 1.06 (1.05–1.07) | 0.74 (0.73–0.74) | 0.74 (0.73–0.75) | 0.74 (0.73–0.74) |

The designs that win (seed 0; full table in `out/tables.md`): **F** is 250 or 500 rows under the K/16 level, opening
12 to 48 groups of 125 to 250 at recall 0.9 to 0.95 (cheap-open), 500 rows under the level at today's prices; on glove
1,000 to 2,000 rows. **N** is, in every LAION, yahoo and glove entry at 0.9 and 0.95, **125-row sub-cells with int8
sub-centres** and P = 8 to 48 parents (on glove P = 32 to 96); 31-row sub-cells win only at 0.99 on LAION image and
yahoo under cheap-open, where they read 800 to 1,200 sub-cells; 32 B codes win only on glove at 0.99. At LAION image
0.95, cheap-open: F 250 rows under a 250-group level reads 7,582 rows in 24.5 cells with 693 centres scored (bill
58,980 u); N 125 rows int8 reads 9,633 rows in 65.9 sub-cells of 14.5 parents, with 407 keys and 500 parent centres
(bill 63,556 u).

**Sensitivity: a spread priced** (one per flat cell read, one per parent opened; 717, 444, 394, 129 u): the cheap-open
ratios at 0.95 move to 0.98 (LAION image), 1.04 (LAION text), 0.97 (yahoo), 1.07 (glove); at today's prices to 0.90,
0.91, 0.88, 0.80. No entry reaches 1.2.

**The run cost at which N ties F** (F with its level; seed mean of the ratio; `bill.py --tie`):

| query set | recall | opening 600 u: run to tie | today's opening: run to tie |
|---|---|---|---|
| LAION image | 0.9 / 0.95 / 0.99 | N loses even at a free run / loses even at a free run / 12 u | 123 / 99 / 122 u |
| LAION text | 0.9 / 0.95 / 0.99 | 18 / 43 / 51 u | 128 / 171 / 114 u |
| yahoo item | 0.9 / 0.95 / 0.99 | 4 / 23 / 48 u | 84 / 107 / 159 u |
| glove item | 0.9 / 0.95 / 0.99 | 105 / 96 / 85 u | 111 / 102 / 75 u |

A cheaper opening helps F more than N (F reads 25 to 60 cells, N opens 14 to 40 parents and reads its remaining
sub-cells as runs), so at the cheap-open list N needs a run of 0 to 50 u on LAION to *tie*, and at today's opening a
run of about 100 to 170 u. No run cost gives N the 1.3: with a free run at the cheap-open list the ratios at 0.95 are 0.97 (LAION image), 1.05
(LAION text), 1.08 (yahoo) and 1.16 (glove) [model].

## 4. Verdict against the bar

The bar: under the cheap-open price list, F with its stored level, recall 0.95, three-seed mean, N's best compact
design must beat F's best size by at least 1.3 on both LAION image and LAION text.

| | LAION image | LAION text |
|---|---|---|
| F's bill / N's bill (compact), cheap-open, F with level, 0.95 | **0.93 (0.87–0.99)** | **0.99 (0.97–1.01)** |
| the same with the exact sub-centre (the room any code has) | 0.93 (0.87–1.00) | 1.00 (0.99–1.01) |
| in rows alone (best F / best compact N) | 1.21 (1.13–1.32) | 1.12 (1.09–1.18) |

**The bar is missed on both, by a factor of 1.3 to 1.4: the direction closes for the approximate mode.** N ties F at
best (text, within seed noise) and loses by 7% on image queries. Because int8 is exact to this reader, no better code
can move the bill: the exact sub-centre at an int8 key's price gives the same ratios. The bar's further clause
(today's prices, yahoo and glove) applies only if the direction stayed open; for the record N loses at today's prices
everywhere (0.74 to 0.91 with F's level), ties on yahoo under cheap-open (0.91 to 1.00), and wins by 1.06 to 1.09 on
glove under cheap-open, below the bar and at the edge of seed noise.

## 5. Where this contradicts or sharpens the referee's first count

1. **The stored level is worth more than the referee assumed** (it assumed a quarter of the centres scored above
   2,000 centres): measured, 5 to 8 times fewer centres at 250 rows and recall 0.9 for 2 to 8% more rows, so F's
   small sizes become the best flat sizes once the level exists, and the referee's tie (0.84 to 1.19 "with a stored
   level and a lean run") becomes 0.93 to 1.00 on LAION at 0.95.
2. **The winning nested design is 125-row sub-cells with stored int8 sub-centres, not 31-row coded cells.** The
   referee priced 31-row cells with a 256-bit code; here 31-row cells read the fewest rows (1.1 to 1.3 times fewer
   than flat 250) but pay about 2.5 times the sub-cell reads and 4 times the keys of 125-row cells (LAION image, 0.99, seed 0: 803
   against 324 reads, 3,273 against 812 keys), and lose in the bill except at
   recall 0.99. The 32 B code never wins on LAION or yahoo: with leave-out it costs 1.2 to 1.5 times the rows of int8
   at 31 rows, and int8 costs n bytes a cell, 4 B a row at 125 rows.
3. **Without the level the referee is confirmed**: N beats F by 1.10 to 1.53 under cheap-open on LAION at 0.9 to
   0.95 (referee: 1.3 to 1.5 in distribution, 1.06 on text), so the whole of N's advantage was in scanning fewer
   centres, which a stored level gives F as well.
4. **At today's prices N loses everywhere** (0.74 to 0.91 with F's level; 0.80 to 1.26 without it, a win only on
   LAION image at 0.9 to 0.95 without a level), as the referee said.
5. **Glove** (not in the referee's count): N's rows prize is 1.2 there, and in the bill N wins by 1.06 to 1.09 under
   cheap-open only because glove's opening is already cheap (1,091 u today) and its rows cheap (2.7 u).

## 6. How far the bill can be trusted: calibration against the real library

[bill: model, `calib.py`, `out/calib.md`; library: leaves study, 25 November 2026, [measured] by that session on its
machine, one pinned thread, about 3 build seeds, ±2–5% (±10% at 0.99); not checked by this track]. F under today's
prices with every centre scored (the library's reader), each size at its cheapest ψ, ratio to the cheapest of 250 /
500 / 1,000 / 2,000 rows; the library's ratio to its best of 500 or 700 to 8,000. The stopping rules differ (this
reader's fixed count interpolated in recall against the library's own stop over a ψ grid): compare shapes and optima.

| query set, recall | bill: 250 / 500 / 1,000 / 2,000 rows (seed mean) | library: 500 / 700 / 1,000 / 1,500 / 2,000 rows |
|---|---|---|
| LAION text, 0.95 | 1.45 / 1.08 / **1.00** / 1.04 | – / 1.16 / **1.00** / 1.02 / 1.05 |
| LAION image, 0.95 | 1.31 / **1.00** / 1.02 / 1.10 | – / 1.04 / **1.00** / 1.06 / 1.14 |
| glove, 0.95 | 1.45 / 1.19 / **1.00** / 1.05 | 1.16 / 1.03 / **1.00** / 1.00 / 1.06 |
| LAION text, 0.99 | 1.53 / 1.14 / 1.04 / **1.01** | – / 1.45 / 1.28 / 1.11 / 1.06 (best 2,356) |
| LAION image, 0.99 | 1.21 / 1.02 / 1.02 / 1.10 | – / **1.00** / 1.03 / 1.14 / 1.30 |
| glove, 0.99 | 1.62 / 1.33 / 1.06 / **1.00** | 1.15 / 1.03 / **1.00** / 1.03 / 1.13 |

- **At recall 0.95 the bill agrees with the library within its noise**: optimum at 1,000 rows on LAION text and
  glove, a tie of 500 and 1,000 on LAION image (library: 700 at 1.04, 1,000 best); the 2,000-row penalty 1.04, 1.10,
  1.05 against 1.05, 1.14, 1.06; glove's 500-row penalty 1.19 against 1.16. The trade the verdict turns on (openings
  against rows, with centres the third term: 10 to 44% of the bill at 250 rows without a level, 3 to 14% at 1,000) is priced right at today's opening.
- **At 0.99 it disagrees by more than the noise**: on LAION text it under-penalises small cells (1,000 rows: 1.04
  against 1.28), on LAION image and glove it under-penalises 2,000 rows (1.10 against 1.30) and over-penalises 500 on
  glove (1.33 against 1.15) while putting glove's optimum at 2,000 against 1,000. The term that would have to change
  is the per-cell one: on glove the library reads most clusters directly at 60 to 290 u (open-cost §1.1), not
  through a 1,091 u opening, so the bill's opening is too dear there; on LAION text at 0.99 a row costs more as ψ
  grows (rows go deeper in the levels; harness §6: text rows 1.8 times image rows), which a flat c_row misses.
- **Caveat on the verdict**: the verdict is at recall 0.95, where the bill matches the library's shape at today's
  prices. The cheap-open list is not built and cannot be calibrated; the bar's ratio is far enough from 1.3 (0.93 and
  0.99) that a 10 to 15% error in either the opening or the row term would not reach it. A smaller opening favours F
  (§3, the tie table).

The harness's own anchor (a 500-row LAION build timed against 1,000 and 2,000) was not run: the coordinator made it
optional once these timings arrived, and the verdict did not need it. Nothing was built in the harness directory.

## 7. Conclusion

Nesting small cells inside 2,000-row parents does read fewer rows than the best plain flat size, by 1.1 to 1.3 times
at 31 rows. But once the flat side gets a stored level over its centres, which costs it 2 to 8% in rows and saves 3 to
8 times the centres scored, that row saving is used up by the sub-cell reads and keys of the nested reader. Priced
with measured costs, N ties or loses to F on LAION and yahoo under the cheap-open target and loses everywhere today.
The best nested key is a stored int8 sub-centre, which is exact to this reader, so no better code can help. **For the
approximate mode, the direction "very small cells with a compact description" closes: plain smaller flat clusters
under a stored level, with a cheaper opening, do as well.** What stays worth building is what helps F: the stored
level (which makes 250 to 500-row clusters the best flat size under a cheap opening) and the cheap opening itself.

## Files

Scripts (this directory): `fvn_common.py` (paths, reader, leave-out), `fit.py` (missing flat fits), `acc.py` (per-cell
statistics), `arm_flat.py` (F), `arm_nest.py` (N), `runq.py` (the job runner), `bill.py` (prices, tables; `--tie` for
the run-cost line), `calib.py` (§6). Outputs `out/`: `F_<corpus>_s<seed>.csv`, `N_<corpus>_s<seed>_<size>.csv` (every
setting's counts at each recall), `N_*.codes.json` (code errors), `rows_only.csv`, `bill_{cheap,today}[_spread].csv`,
`level_effect.csv`, `calib.csv`, `calib.md`, `tables.md` (every table above, generated). Scratch:
`/home/user/liminal-data/work/flat-vs-nested/` (3.3 GB: flat fits and per-cell statistics; deletable).
