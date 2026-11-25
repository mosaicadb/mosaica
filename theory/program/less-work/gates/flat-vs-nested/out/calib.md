# Calibration: the bill's flat sizes (today's prices, every centre scored) against the leaves study's library times

Ratios to the best size in each column. Bill [model], seed mean (range over seeds) of per-seed ratios to that seed's cheapest size among 250/500/1,000/2,000. Library: leaves study, 25 November 2026 [measured by that session], best size among 700 to 8,000 (LAION) or 500 to 3,000 (glove); its noise ±2–5% (±10% at 0.99). Terms: share of the bill at that size (rows / openings / centres), seed 0.

| query set | recall | size | bill / best (seed mean, range) | bill terms: rows / openings / centres (u, seed 0) | library / best |
|---|---|---|---|---|---|
| laion text | 0.95 | 250 | 1.45 (1.39–1.56) | 103,454 / 193,411 / 72,848 | – |
| laion text | 0.95 | 500 | 1.08 (1.04–1.11) | 124,523 / 115,183 / 36,424 | – |
| laion text | 0.95 | 1000 | 1.00 (1.00–1.00) | 167,384 / 79,441 / 18,203 | 1.0 |
| laion text | 0.95 | 2000 | 1.04 (1.00–1.07) | 220,556 / 49,378 / 9,110 | 1.05 |
| laion image | 0.95 | 250 | 1.31 (1.29–1.35) | 30,540 / 42,056 / 57,603 | – |
| laion image | 0.95 | 500 | 1.00 (1.00–1.00) | 40,375 / 30,232 / 28,802 | – |
| laion image | 0.95 | 1000 | 1.02 (1.01–1.02) | 62,464 / 23,998 / 14,394 | 1.0 |
| laion image | 0.95 | 2000 | 1.10 (1.06–1.14) | 85,084 / 16,314 / 7,204 | 1.14 |
| glove item | 0.95 | 250 | 1.44 (1.33–1.55) [2 seeds] | 215,973 / 261,295 / 54,664 | – |
| glove item | 0.95 | 500 | 1.17 (1.14–1.20) [2 seeds] | 261,241 / 168,559 / 27,332 | 1.16 |
| glove item | 0.95 | 1000 | 1.01 (1.00–1.01) [2 seeds] | 290,141 / 99,936 / 13,672 | 1.0 |
| glove item | 0.95 | 2000 | 1.04 (1.00–1.08) [2 seeds] | 334,474 / 58,418 / 6,836 | 1.06 |
| laion text | 0.99 | 250 | 1.53 (1.47–1.63) | 363,704 / 683,546 / 72,848 | – |
| laion text | 0.99 | 500 | 1.14 (1.06–1.22) | 448,499 / 431,465 / 36,424 | – |
| laion text | 0.99 | 1000 | 1.04 (1.00–1.07) | 529,662 / 254,914 / 18,203 | 1.28 |
| laion text | 0.99 | 2000 | 1.01 (1.00–1.03) | 602,613 / 140,863 / 9,110 | 1.06 |
| laion image | 0.99 | 250 | 1.21 (1.13–1.26) | 118,293 / 174,290 / 57,603 | – |
| laion image | 0.99 | 500 | 1.02 (1.00–1.06) | 159,706 / 121,474 / 28,802 | – |
| laion image | 0.99 | 1000 | 1.02 (1.00–1.05) | 212,675 / 82,744 / 14,394 | 1.03 |
| laion image | 0.99 | 2000 | 1.10 (1.02–1.17) | 280,788 / 55,896 / 7,204 | 1.3 |
| glove item | 0.99 | 250 | 1.62 (1.56–1.68) [2 seeds] | 784,803 / 1,039,723 / 54,664 | – |
| glove item | 0.99 | 500 | 1.30 (1.29–1.32) [2 seeds] | 860,028 / 586,958 / 27,332 | 1.15 |
| glove item | 0.99 | 1000 | 1.06 (1.05–1.07) [2 seeds] | 874,492 / 314,935 / 13,672 | 1.0 |
| glove item | 0.99 | 2000 | 1.00 (1.00–1.00) [2 seeds] | 936,061 / 177,833 / 6,836 | 1.13 |
