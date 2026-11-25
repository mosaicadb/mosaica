# Small-cells gate: results

Written as results come; the theorist reads it while the gate runs. **Status: in progress** (yahoo seed 0, nested
cells only, so far).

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
  factor is 6.7, 5.2, 4.3. The spread matters more, not less, as cells shrink.
- **The clairvoyant gap keeps growing**: μ+ψσ over clairvoyant is 2.0 → 4.1 at recall 0.9, 2.8 → 6.4 at 0.95 and
  7.1 → 17 at 0.99 from 2,000- to 31-row cells.
- **The audit's 21 to 36 times reproduces on yahoo**: clairvoyant over whole clusters / clairvoyant over 31-row nested
  cells = 28.7 at recall 0.9 (the audit's yahoo figure is 1.06 % / 0.04 % ≈ 26), 32.6 at 0.95, 39.7 at 0.99.
- **Routing need not score every sub-centre**: opening parents best-first (parent key μ_p + ψ_p σ_p, ψ_p = 6) keeps the
  rows within 1 to 8 % of scoring all 21,852 sub-centres while scoring about 2,500 centres at recall 0.9 and 0.95
  and 9,200 at 0.99 (table `out/tables_m1.md`, T1b).
