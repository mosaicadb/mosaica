# Input: cluster size against time, by N (25 November 2026)

Carried verbatim from a report by another session (the leaves study, the same session as
`cluster-size-2026-11-24.md`), handed over by the owner on 25 November 2026. Nothing here was measured or checked by
the less-work track. Every figure is that session's, [measured] by it on its own machine (one thread pinned to a core,
LAION-400M CLIP parts and GloVe). Cite it as "leaves study, 25 November 2026".

---

Each number below is the time relative to the best cluster size for that dataset and size, so 1.00 is the best and 1.20 is 20% slower. LAION cells show text queries / image queries. Columns are ordered by N. Every setting was built with several random seeds (mostly 3), and the uncertainty is about ±2–5%, rising to ±10% at recall 0.99.

## Approximate k-NN, time to reach recall 0.95

| Rows per cluster | GloVe 0.1M | GloVe 0.3M | LAION 0.96M | GloVe 1.18M | LAION 4.82M | LAION 9.65M |
|---|---|---|---|---|---|---|
| 200 | 1.00 | – | – | – | – | – |
| 300 | 1.01 | – | – | – | – | – |
| 500 | 1.09 | 1.02 | – | 1.16 | – | – |
| 700 | 1.19 | 1.00 | 1.16 / 1.04 | 1.03 | – | – |
| 1,000 | 1.27 | 1.04 | 1.00 / 1.00 | 1.00 | 1.17 / 1.25 | – |
| 1,500 | 1.33 | 1.09 | 1.02 / 1.06 | 1.00 | 1.10 / 1.04 | 1.09 / 1.12 † |
| 2,000 | 1.41 | 1.17 | 1.05 / 1.14 | 1.06 | 1.00 / 1.02 | 1.14 / 1.16 † |
| 2,356 | – | – | 1.07 / 1.23 | – | 1.03 / 1.00 | 1.00 / 1.00 |
| 3,000 | 1.81 | 1.31 | 1.23 / 1.36 | 1.16 | 1.05 / 1.05 | 1.08 / 1.02 |
| 4,000 | – | – | 1.41 / 1.59 | – | 1.06 / 1.17 | 1.12 / 1.08 |
| 8,000 | – | – | 2.16 / 2.72 | – | 1.29 / 1.81 | 1.15 / 1.56 |

## Approximate k-NN, time to reach recall 0.99

| Rows per cluster | GloVe 0.1M | GloVe 0.3M | LAION 0.96M | GloVe 1.18M | LAION 4.82M | LAION 9.65M |
|---|---|---|---|---|---|---|
| 200 | 1.00 | – | – | – | – | – |
| 300 | 1.05 | – | – | – | – | – |
| 500 | 1.17 | 1.02 | – | 1.15 | – | – |
| 700 | 1.22 | 1.00 | 1.45 / 1.00 | 1.03 | – | – |
| 1,000 | 1.33 | 1.03 | 1.28 / 1.03 | 1.00 | 1.19 / 1.16 | – |
| 1,500 | 1.52 | 1.13 | 1.11 / 1.14 | 1.03 | 1.15 / 1.07 | 1.14 / 1.03 † |
| 2,000 | 1.67 | 1.20 | 1.06 / 1.30 | 1.13 | 1.00 / 1.00 | 1.09 / 1.16 † |
| 2,356 | – | – | 1.00 / 1.34 | – | 1.07 / 1.09 | 1.09 / 1.00 |
| 3,000 | 1.91 | 1.46 | 1.16 / 1.59 | 1.26 | 1.03 / 1.17 | 1.02 / 1.00 |
| 4,000 | – | – | 1.21 / 1.90 | – | 1.12 / 1.38 | 1.03 / 1.11 |
| 8,000 | – | – | 1.61 / 3.55 | – | 1.17 / 2.15 | 1.00 / 1.59 |

## Exact and threshold queries

Each cell averages exact k-NN and two threshold queries (and, for LAION, text and image), relative to the fastest size.

| Rows per cluster | GloVe 0.1M | GloVe 0.3M | LAION 0.96M | GloVe 1.18M | LAION 4.82M | LAION 9.65M |
|---|---|---|---|---|---|---|
| 200 | 1.80 | – | – | – | – | – |
| 300 | 1.52 | – | – | – | – | – |
| 500 | 1.28 | 1.35 | – | 1.41 | – | – |
| 700 | 1.17 | 1.21 | 1.36 | 1.27 | – | – |
| 1,000 | 1.10 | 1.12 | 1.17 | 1.16 | 1.43 | – |
| 1,500 | 1.05 | 1.05 | 1.10 | 1.08 | 1.16 | 1.09 † |
| 2,000 | 1.02 | 1.01 | 1.06 | 1.04 | 1.07 | 1.17 † |
| 2,356 | – | – | 1.04 | – | 1.05 | 1.06 |
| 3,000 | 1.00 | 1.00 | 1.03 | 1.00 | 1.06 | 1.03 |
| 4,000 | – | – | 1.01 | – | 1.00 | 1.00 |
| 8,000 | – | – | 1.01 | – | 1.03 | 1.05 |

## Which sizes the rules pick

| | GloVe 0.1M | GloVe 0.3M | LAION 0.96M | GloVe 1.18M | LAION 4.82M | LAION 9.65M |
|---|---|---|---|---|---|---|
| New rule, max(1,000, √N) | 1,000 | 1,000 | 1,000 | 1,086 | 2,195 | 3,106 |
| Today's rule | 2,000 | 2,000 | 2,000 | 2,000 | 4,000 | 8,000 |

† These builds used anchors. The 2,000-row exact and threshold figure at 9.65M is the unexplained slow set of builds.

What the tables show:

- Approximate queries: the best size grows with √N, from about 200 rows at 0.1M to 2,356–3,000 at 9.65M.
- Image queries suffer more from large clusters than text queries.
- Text at recall 0.99 leans larger: 8,000 rows ties for best at 9.65M.
- Exact and threshold queries always prefer large clusters, 3,000 or more. Below about 1,000 rows they slow down sharply.
