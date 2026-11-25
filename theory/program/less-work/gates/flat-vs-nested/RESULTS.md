# Flat against nested: results

**Status: running** (25 November 2026). Results are written here as they come; the verdict is at the end once all
three seeds of every query set are in.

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
