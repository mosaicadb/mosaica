## Coverage (section 1.7 item 1), pc 2000; ratio mean over 3 seeds (min-max)

| dataset | kind | J | clusters named | list coverage | static coverage | ratio | bar 1.3 |
|---|---|---|---|---|---|---|---|
| glove | item | 8 | 2.2 | 0.290 | 0.357 | 0.81 (0.77-0.83) | fail |
| glove | item | 16 | 3.6 | 0.390 | 0.468 | 0.83 (0.80-0.87) | fail |
| glove | item | 32 | 6.1 | 0.485 | 0.581 | 0.83 (0.81-0.86) | fail |
| yahoo | item | 8 | 1.8 | 0.386 | 0.448 | 0.86 (0.83-0.88) | fail |
| yahoo | item | 16 | 3.0 | 0.500 | 0.577 | 0.87 (0.85-0.89) | fail |
| yahoo | item | 32 | 4.8 | 0.617 | 0.704 | 0.88 (0.86-0.89) | fail |

Coverage ratio by cluster size (J = 8 / 32, mean of seeds):

| dataset | kind | pc 1000 | pc 2000 | pc 4000 | pc 8000 |
|---|---|---|---|---|---|
| glove | item | 0.79 / 0.83 | 0.81 / 0.83 | 0.88 / 0.87 | 0.90 / 0.89 |
| yahoo | item | 0.83 / 0.87 | 0.86 / 0.88 | 0.91 / 0.91 | 0.91 / 0.92 |

## Replay at recall 0.9, pc 2000: rows read (mean of 3 seeds); in brackets static best / arm, min-max over seeds

| dataset | kind | static_mu | static_best | oracle_J8 | oracle_J16 | oracle_J32 | list_J8 | list_J16 | list_J32 | clair |
|---|---|---|---|---|---|---|---|---|---|---|
| glove | item | 73,314 (0.70-0.72) | 51,879 (1.00-1.00) | 56,545 (0.90-0.93) | 64,567 (0.79-0.83) | 70,689 (0.70-0.77) | 68,352 (0.74-0.78) | 75,001 (0.68-0.71) | 83,610 (0.60-0.65) | 11,217 (4.53-4.77) |
| yahoo | item | 16,151 (0.82-0.85) | 13,489 (1.00-1.00) | 14,520 (0.88-0.98) | 14,834 (0.86-0.94) | 15,440 (0.83-0.91) | 14,836 (0.86-0.95) | 14,915 (0.87-0.93) | 15,257 (0.85-0.91) | 6,695 (1.94-2.10) |

## Replay at recall 0.95, pc 2000: rows read (mean of 3 seeds); in brackets static best / arm, min-max over seeds

| dataset | kind | static_mu | static_best | oracle_J8 | oracle_J16 | oracle_J32 | list_J8 | list_J16 | list_J32 | clair |
|---|---|---|---|---|---|---|---|---|---|---|
| glove | item | 160,994 (0.70-0.72) | 113,734 (1.00-1.00) | 111,177 (1.01-1.05) | 125,010 (0.90-0.92) | 147,722 (0.76-0.78) | 129,204 (0.87-0.89) | 146,133 (0.77-0.79) | 167,255 (0.67-0.70) | 14,547 (7.79-7.86) |
| yahoo | item | 31,768 (0.81-0.83) | 26,077 (1.00-1.00) | 26,228 (0.96-1.05) | 26,972 (0.95-1.00) | 28,124 (0.92-0.93) | 27,297 (0.94-0.99) | 27,326 (0.93-0.99) | 27,842 (0.92-0.95) | 9,103 (2.77-3.03) |

## Replay at recall 0.99, pc 2000: rows read (mean of 3 seeds); in brackets static best / arm, min-max over seeds

| dataset | kind | static_mu | static_best | oracle_J8 | oracle_J16 | oracle_J32 | list_J8 | list_J16 | list_J32 | clair |
|---|---|---|---|---|---|---|---|---|---|---|
| glove | item | 428,367 (0.76-0.78) | 329,115 (1.00-1.00) | 323,134 (1.01-1.03) | 328,695 (0.99-1.01) | 343,376 (0.94-0.99) | 329,571 (1.00-1.00) | 339,932 (0.94-1.00) | 361,998 (0.88-0.95) | 19,376 (16.48-17.63) |
| yahoo | item | 117,833 (0.77-0.81) | 93,287 (1.00-1.00) | 65,963 (1.33-1.55) | 67,196 (1.34-1.47) | 75,580 (1.21-1.27) | 67,583 (1.33-1.43) | 70,092 (1.32-1.35) | 72,330 (1.23-1.34) | 13,356 (6.80-7.12) |

## Clusters read and list lookups at recall 0.95, pc 2000 (mean of seeds)

| dataset | kind | static_mu | static_best | oracle_J8 | oracle_J16 | oracle_J32 | list_J8 | list_J16 | list_J32 | clair |
|---|---|---|---|---|---|---|---|---|---|---|
| glove | item | 66.7 | 51.2 | 49.6 / 9.5 | 55.7 / 9.5 | 66.0 / 9.5 | 57.6 / 20.0 | 65.2 / 20.0 | 74.8 / 20.1 | 6.3 |
| yahoo | item | 15.5 | 12.9 | 12.8 / 9.5 | 13.2 / 9.5 | 13.7 / 9.5 | 13.3 / 15.6 | 13.3 / 15.6 | 13.6 / 15.6 | 4.4 |

## Every causal variant, pc 2000: static best / variant in rows at recall 0.9 / 0.95 / 0.99 (mean of seeds; min over seeds at 0.95 in brackets)

| variant | glove item | yahoo item |
|---|---|---|
| list_J16 | 0.69 / 0.78 / 0.97 (0.77) | 0.90 / 0.95 / 1.33 (0.93) |
| list_J32 | 0.62 / 0.68 / 0.91 (0.67) | 0.88 / 0.94 / 1.29 (0.92) |
| list_J32_E2 | 0.80 / 0.92 / 0.99 (0.91) | 0.77 / 0.86 / 1.09 (0.85) |
| list_J32_alt | 0.99 / 1.01 / 0.98 (1.00) | 1.03 / 1.14 / 1.49 (1.12) |
| list_J32_m1 | 0.86 / 0.98 / 1.01 (0.96) | 0.84 / 0.98 / 1.24 (0.96) |
| list_J32_m3 | 0.72 / 0.83 / 0.99 (0.82) | 0.85 / 0.94 / 1.34 (0.93) |
| list_J32_mixb1 | 0.67 / 0.69 / 0.91 (0.68) | 1.00 / 1.01 / 1.25 (1.00) |
| list_J32_mixb3 | 0.59 / 0.64 / 0.90 (0.63) | 0.93 / 0.93 / 1.19 (0.91) |
| list_J32_v2 | 0.72 / 0.86 / 1.00 (0.85) | 0.89 / 0.95 / 1.38 (0.93) |
| list_J32_v3 | 0.81 / 0.95 / 1.01 (0.95) | 0.90 / 0.98 / 1.36 (0.96) |
| list_J8 | 0.76 / 0.88 / 1.00 (0.87) | 0.91 / 0.96 / 1.38 (0.94) |
| list_J8_E2 | 0.83 / 0.95 / 1.00 (0.94) | 0.84 / 0.93 / 1.22 (0.88) |
| oracle_J8 | 0.92 / 1.02 / 1.02 (1.01) | 0.93 / 0.99 / 1.42 (0.96) |
| oracle_J32 | 0.73 / 0.77 / 0.96 (0.76) | 0.87 / 0.93 / 1.23 (0.92) |

## By cluster size at recall 0.95 (Direction 3): footprint, kappa_co, static-best rows, gains (static best / arm, mean of seeds)

| dataset | kind | pc | footprint (clusters) | kappa_co | static best rows | static best clusters | oracle_J32 | list_J8 | list_J32 | clair |
|---|---|---|---|---|---|---|---|---|---|---|
| glove | item | 1000 | 5.13 | 0.321 | 90,643 | 78.7 | 0.82 | 0.92 | 0.68 | 10.75 |
| glove | item | 2000 | 4.72 | 0.359 | 113,734 | 51.2 | 0.77 | 0.88 | 0.68 | 7.82 |
| glove | item | 4000 | 4.28 | 0.402 | 141,738 | 32.4 | 0.75 | 0.85 | 0.69 | 5.53 |
| glove | item | 8000 | 3.88 | 0.443 | 186,278 | 21.2 | 0.82 | 0.86 | 0.76 | 4.19 |
| yahoo | item | 1000 | 3.88 | 0.429 | 16,978 | 16.8 | 0.94 | 0.96 | 0.93 | 3.45 |
| yahoo | item | 2000 | 3.62 | 0.462 | 26,077 | 12.9 | 0.93 | 0.96 | 0.94 | 2.87 |
| yahoo | item | 4000 | 3.37 | 0.499 | 41,776 | 10.4 | 0.98 | 0.99 | 0.99 | 2.50 |
| yahoo | item | 8000 | 3.11 | 0.539 | 62,712 | 7.7 | 0.95 | 1.01 | 0.99 | 2.05 |

## Reference-reader time over static best (python + numpy, one thread; NOT the library), median over 3 passes (min-max), seed 0, 200 queries

| dataset | kind | pc | recall | reader | clusters | time ratio |
|---|---|---|---|---|---|---|
| glove | item | 2000 | 0.9 | static_best | 23 | 1.00 (1.00-1.00) |
| glove | item | 2000 | 0.9 | list_J32 | 36 | 1.60 (1.42-1.72) |
| glove | item | 2000 | 0.9 | oracle_J32 | 31 | 1.33 (1.30-1.42) |
| glove | item | 2000 | 0.9 | clair | 5 | 0.25 (0.24-0.26) |
| glove | item | 2000 | 0.95 | static_best | 52 | 1.00 (1.00-1.00) |
| glove | item | 2000 | 0.95 | list_J32 | 73 | 1.27 (1.24-1.47) |
| glove | item | 2000 | 0.95 | oracle_J32 | 66 | 1.09 (1.07-1.16) |
| glove | item | 2000 | 0.95 | clair | 7 | 0.15 (0.14-0.15) |
| glove | item | 1000 | 0.9 | static_best | 35 | 1.00 (1.00-1.00) |
| glove | item | 1000 | 0.9 | list_J32 | 55 | 1.48 (1.35-1.48) |
| glove | item | 1000 | 0.9 | oracle_J32 | 49 | 1.26 (1.14-1.41) |
| glove | item | 1000 | 0.9 | clair | 6 | 0.19 (0.19-0.19) |
| glove | item | 1000 | 0.95 | static_best | 82 | 1.00 (1.00-1.00) |
| glove | item | 1000 | 0.95 | list_J32 | 119 | 1.24 (1.15-1.41) |
| glove | item | 1000 | 0.95 | oracle_J32 | 96 | 0.94 (0.91-1.06) |
| glove | item | 1000 | 0.95 | clair | 7 | 0.09 (0.09-0.09) |
| glove | item | 4000 | 0.9 | static_best | 16 | 1.00 (1.00-1.00) |
| glove | item | 4000 | 0.9 | list_J32 | 24 | 1.34 (1.19-1.41) |
| glove | item | 4000 | 0.9 | oracle_J32 | 21 | 1.19 (1.09-1.41) |
| glove | item | 4000 | 0.9 | clair | 5 | 0.30 (0.29-0.35) |
| glove | item | 4000 | 0.95 | static_best | 33 | 1.00 (1.00-1.00) |
| glove | item | 4000 | 0.95 | list_J32 | 47 | 1.23 (1.13-1.33) |
| glove | item | 4000 | 0.95 | oracle_J32 | 44 | 1.18 (0.97-1.19) |
| glove | item | 4000 | 0.95 | clair | 6 | 0.18 (0.15-0.19) |
| glove | item | 8000 | 0.9 | static_best | 11 | 1.00 (1.00-1.00) |
| glove | item | 8000 | 0.9 | list_J32 | 15 | 1.39 (1.31-1.53) |
| glove | item | 8000 | 0.9 | oracle_J32 | 13 | 1.14 (1.08-1.48) |
| glove | item | 8000 | 0.9 | clair | 4 | 0.39 (0.31-0.47) |
| glove | item | 8000 | 0.95 | static_best | 22 | 1.00 (1.00-1.00) |
| glove | item | 8000 | 0.95 | list_J32 | 28 | 1.23 (0.86-1.29) |
| glove | item | 8000 | 0.95 | oracle_J32 | 26 | 1.12 (0.65-1.40) |
| glove | item | 8000 | 0.95 | clair | 6 | 0.32 (0.18-0.35) |
| yahoo | item | 2000 | 0.9 | static_best | 7 | 1.00 (1.00-1.00) |
| yahoo | item | 2000 | 0.9 | list_J32 | 8 | 1.38 (1.29-1.51) |
| yahoo | item | 2000 | 0.9 | oracle_J32 | 8 | 1.23 (1.15-1.24) |
| yahoo | item | 2000 | 0.9 | clair | 4 | 0.61 (0.61-0.68) |
| yahoo | item | 2000 | 0.95 | static_best | 13 | 1.00 (1.00-1.00) |
| yahoo | item | 2000 | 0.95 | list_J32 | 14 | 1.12 (1.09-1.16) |
| yahoo | item | 2000 | 0.95 | oracle_J32 | 14 | 1.11 (1.01-1.23) |
| yahoo | item | 2000 | 0.95 | clair | 5 | 0.38 (0.37-0.43) |
| yahoo | item | 1000 | 0.9 | static_best | 8 | 1.00 (1.00-1.00) |
| yahoo | item | 1000 | 0.9 | list_J32 | 10 | 1.43 (0.90-1.59) |
| yahoo | item | 1000 | 0.9 | oracle_J32 | 10 | 1.28 (0.78-1.42) |
| yahoo | item | 1000 | 0.9 | clair | 4 | 0.54 (0.35-0.67) |
| yahoo | item | 1000 | 0.95 | static_best | 17 | 1.00 (1.00-1.00) |
| yahoo | item | 1000 | 0.95 | list_J32 | 17 | 1.07 (0.87-1.08) |
| yahoo | item | 1000 | 0.95 | oracle_J32 | 18 | 0.89 (0.83-1.34) |
| yahoo | item | 1000 | 0.95 | clair | 5 | 0.45 (0.28-0.46) |
| yahoo | item | 4000 | 0.9 | static_best | 6 | 1.00 (1.00-1.00) |
| yahoo | item | 4000 | 0.9 | list_J32 | 6 | 1.05 (0.89-1.10) |
| yahoo | item | 4000 | 0.9 | oracle_J32 | 6 | 1.01 (0.90-1.11) |
| yahoo | item | 4000 | 0.9 | clair | 3 | 0.47 (0.47-0.48) |
| yahoo | item | 4000 | 0.95 | static_best | 10 | 1.00 (1.00-1.00) |
| yahoo | item | 4000 | 0.95 | list_J32 | 11 | 1.01 (0.94-1.19) |
| yahoo | item | 4000 | 0.95 | oracle_J32 | 11 | 1.09 (0.96-1.14) |
| yahoo | item | 4000 | 0.95 | clair | 5 | 0.47 (0.43-0.50) |
| yahoo | item | 8000 | 0.9 | static_best | 5 | 1.00 (1.00-1.00) |
| yahoo | item | 8000 | 0.9 | list_J32 | 5 | 1.02 (1.01-1.05) |
| yahoo | item | 8000 | 0.9 | oracle_J32 | 5 | 1.03 (0.98-1.08) |
| yahoo | item | 8000 | 0.9 | clair | 3 | 0.65 (0.62-0.66) |
| yahoo | item | 8000 | 0.95 | static_best | 8 | 1.00 (1.00-1.00) |
| yahoo | item | 8000 | 0.95 | list_J32 | 8 | 1.02 (0.93-1.12) |
| yahoo | item | 8000 | 0.95 | oracle_J32 | 8 | 1.07 (1.05-1.08) |
| yahoo | item | 8000 | 0.95 | clair | 4 | 0.54 (0.52-0.56) |
