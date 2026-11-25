## T3. Composed centres against exact centres at the same cell count (μ order, no spread; seed means)

rows ratio = composed rows / exact nested-μ rows (in brackets: / exact flat-μ rows); scored ratio = codewords and parents scored / flat K. Bar: rows ratio ≤ 1.25 and scored ratio ≤ 0.1 at some size ≤ 250.

| dataset, queries | rows/cell | recall | system | cells | composed rows | exact mean, same cells | rows ratio (flat) | scored (ratio) | B/row | bar |
|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 500 | 0.9 | add G16_raw | 1,356 | 12,733 | 11,700 | 1.40 (1.77) | 403 (0.297) | 0.23 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G16_white | 1,226 | 15,518 | 15,082 | 1.71 (2.15) | 403 (0.297) | 0.23 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G1_raw | 1,356 | 14,086 | 13,413 | 1.55 (1.96) | 343 (0.253) | 0.19 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G1_white | 1,356 | 14,865 | 13,767 | 1.64 (2.06) | 343 (0.253) | 0.19 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G4_raw | 1,356 | 13,703 | 12,840 | 1.51 (1.90) | 355 (0.262) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G4_white | 1,356 | 14,904 | 14,216 | 1.64 (2.07) | 355 (0.262) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G64_raw | 1,355 | 11,937 | 10,958 | 1.32 (1.66) | 595 (0.439) | 0.34 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G64_white | 1,225 | 15,729 | 15,744 | 1.73 (2.18) | 595 (0.439) | 0.34 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G9_raw | 1,356 | 13,321 | 11,835 | 1.47 (1.85) | 375 (0.277) | 0.21 | fail (1 seed) |
| yahoo item | 500 | 0.9 | add G9_white | 1,303 | 14,776 | 14,279 | 1.63 (2.05) | 375 (0.277) | 0.21 | fail (1 seed) |
| yahoo item | 500 | 0.9 | imi opq_37x37 | 1,368 | 33,957 | 26,670 | 3.74 (4.72) | 74 (0.055) | 0.02 | fail (1 seed) |
| yahoo item | 500 | 0.9 | imi pca_37x37 | 1,369 | 64,241 | 57,191 | 7.08 (8.92) | 74 (0.055) | 0.02 | fail (1 seed) |
| yahoo item | 500 | 0.9 | imi rand_37x37 | 1,321 | 41,812 | 40,166 | 4.61 (5.81) | 74 (0.055) | 0.02 | fail (1 seed) |
| yahoo item | 500 | 0.9 | rvq G1_2x2 | 1,356 | 13,946 | 13,317 | 1.54 (1.94) | 343 (0.253) | 0.19 | fail (1 seed) |
| yahoo item | 500 | 0.9 | rvq G9_2x2 | 1,356 | 14,196 | 12,965 | 1.56 (1.97) | 359 (0.265) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.9 | tree G1_2x2 | 1,356 | 14,123 | 13,570 | 1.56 (1.96) | 345 (0.255) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.9 | tree G9_2x2 | 1,356 | 13,606 | 12,827 | 1.50 (1.89) | 361 (0.266) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.9 | *exact nested μ / flat μ* | | 9,073 / 7,201 | | | 1,355 flat | | |
| yahoo item | 500 | 0.95 | add G16_raw | 1,356 | 26,341 | 24,788 | 1.40 (1.76) | 403 (0.297) | 0.23 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G16_white | 1,226 | 29,407 | 28,745 | 1.57 (1.97) | 403 (0.297) | 0.23 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G1_raw | 1,356 | 28,079 | 27,262 | 1.49 (1.88) | 343 (0.253) | 0.19 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G1_white | 1,356 | 29,275 | 27,394 | 1.56 (1.96) | 343 (0.253) | 0.19 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G4_raw | 1,356 | 26,916 | 25,856 | 1.43 (1.80) | 355 (0.262) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G4_white | 1,356 | 28,975 | 27,107 | 1.54 (1.94) | 355 (0.262) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G64_raw | 1,355 | 24,206 | 23,100 | 1.29 (1.62) | 595 (0.439) | 0.34 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G64_white | 1,225 | 29,804 | 29,919 | 1.59 (1.99) | 595 (0.439) | 0.34 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G9_raw | 1,356 | 26,444 | 25,075 | 1.41 (1.77) | 375 (0.277) | 0.21 | fail (1 seed) |
| yahoo item | 500 | 0.95 | add G9_white | 1,303 | 28,906 | 27,715 | 1.54 (1.93) | 375 (0.277) | 0.21 | fail (1 seed) |
| yahoo item | 500 | 0.95 | imi opq_37x37 | 1,368 | 59,168 | 48,756 | 3.15 (3.96) | 74 (0.055) | 0.02 | fail (1 seed) |
| yahoo item | 500 | 0.95 | imi pca_37x37 | 1,369 | 108,612 | 97,823 | 5.78 (7.27) | 74 (0.055) | 0.02 | fail (1 seed) |
| yahoo item | 500 | 0.95 | imi rand_37x37 | 1,321 | 71,752 | 70,705 | 3.82 (4.80) | 74 (0.055) | 0.02 | fail (1 seed) |
| yahoo item | 500 | 0.95 | rvq G1_2x2 | 1,356 | 27,399 | 26,370 | 1.46 (1.83) | 343 (0.253) | 0.19 | fail (1 seed) |
| yahoo item | 500 | 0.95 | rvq G9_2x2 | 1,356 | 27,686 | 26,056 | 1.47 (1.85) | 359 (0.265) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.95 | tree G1_2x2 | 1,356 | 28,028 | 26,554 | 1.49 (1.87) | 345 (0.255) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.95 | tree G9_2x2 | 1,356 | 27,081 | 25,765 | 1.44 (1.81) | 361 (0.266) | 0.20 | fail (1 seed) |
| yahoo item | 500 | 0.95 | *exact nested μ / flat μ* | | 18,787 / 14,950 | | | 1,355 flat | | |

## S1. Variance ledger (shares of V_tot, per query then averaged; seed means)

| dataset, kinds | b | system | ϑ_c | ϑ_ex(free) | ϑ_ex(sys) | ϑ_key(sys) | ϑ_het | λ = (ϑ_key−ϑ_c)/(ϑ_free−ϑ_c) | membership ratio | key ratio ϑ_key/ϑ_ex | slope |
|---|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 500 | add G16_raw | 0.417 | 0.475 | 0.465 | 0.453 | 0.012 | 0.62 | 0.82 | 0.97 | 0.99 |
| yahoo item | 500 | add G16_white | 0.417 | 0.475 | 0.427 | 0.422 | 0.005 | 0.08 | 0.17 | 0.99 | 0.97 |
| yahoo item | 500 | add G1_raw | 0.417 | 0.475 | 0.460 | 0.447 | 0.012 | 0.53 | 0.73 | 0.97 | 1.00 |
| yahoo item | 500 | add G1_white | 0.417 | 0.475 | 0.436 | 0.425 | 0.011 | 0.14 | 0.33 | 0.98 | 1.00 |
| yahoo item | 500 | add G4_raw | 0.417 | 0.475 | 0.463 | 0.450 | 0.012 | 0.57 | 0.79 | 0.97 | 1.00 |
| yahoo item | 500 | add G4_white | 0.417 | 0.475 | 0.432 | 0.424 | 0.008 | 0.13 | 0.27 | 0.98 | 0.99 |
| yahoo item | 500 | add G64_raw | 0.417 | 0.475 | 0.467 | 0.455 | 0.012 | 0.66 | 0.87 | 0.97 | 0.98 |
| yahoo item | 500 | add G64_white | 0.417 | 0.475 | 0.423 | 0.420 | 0.003 | 0.05 | 0.10 | 0.99 | 0.87 |
| yahoo item | 500 | add G9_raw | 0.417 | 0.475 | 0.465 | 0.453 | 0.012 | 0.62 | 0.82 | 0.97 | 1.00 |
| yahoo item | 500 | add G9_white | 0.417 | 0.475 | 0.430 | 0.424 | 0.006 | 0.13 | 0.23 | 0.99 | 0.98 |
| yahoo item | 500 | imi opq_37x37 | 0.417 | 0.475 | 0.417 | 0.374 | 0.044 | -0.74 | 0.01 | 0.90 | nan |
| yahoo item | 500 | imi pca_37x37 | 0.417 | 0.475 | 0.316 | 0.298 | 0.018 | -2.02 | -1.71 | 0.94 | nan |
| yahoo item | 500 | imi rand_37x37 | 0.417 | 0.475 | 0.370 | 0.339 | 0.031 | -1.33 | -0.80 | 0.92 | nan |
| yahoo item | 500 | rvq G1_2x2 | 0.417 | 0.475 | 0.460 | 0.447 | 0.012 | 0.52 | 0.73 | 0.97 | 0.99 |
| yahoo item | 500 | rvq G9_2x2 | 0.417 | 0.475 | 0.459 | 0.447 | 0.011 | 0.53 | 0.72 | 0.98 | 1.00 |
| yahoo item | 500 | tree G1_2x2 | 0.417 | 0.475 | 0.458 | 0.446 | 0.011 | 0.51 | 0.70 | 0.97 | 1.00 |
| yahoo item | 500 | tree G9_2x2 | 0.417 | 0.475 | 0.461 | 0.450 | 0.012 | 0.56 | 0.76 | 0.97 | 1.00 |

## S2. Composed keys with a spread: rows to recall (best ψ; seed means)

| dataset, queries | b | recall | system | κ composed, σ: 0 / (ii) / (iii) exact / (iii) rank 16 / (iv) | κ exact, σ (iv) | parents μ+ψσ | free cells μ+ψσ | (a) iii16 / parents | (b) iii16 / free | (c) iii16 / iv |
|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 500 | 0.9 | add G9_raw | 13,321 / 11,290 / 13,225 / 13,321 / 8,884 | 8,826 | 13,271 | 6,602 | 1.00 | 2.02 | 1.50 |
| yahoo item | 500 | 0.9 | add G9_white | 14,776 / 12,726 / 14,752 / 14,776 / 10,975 | 10,845 | 13,271 | 6,602 | 1.11 | 2.24 | 1.35 |
| yahoo item | 500 | 0.9 | rvq G9_2x2 | 14,196 / 11,979 / 14,055 / 14,183 / 9,820 | 9,433 | 13,271 | 6,602 | 1.07 | 2.15 | 1.44 |
| yahoo item | 500 | 0.9 | tree G9_2x2 | 13,606 / 11,658 / 13,606 / 13,606 / 9,502 | 9,432 | 13,271 | 6,602 | 1.03 | 2.06 | 1.43 |
| yahoo item | 500 | 0.95 | add G9_raw | 26,444 / 22,206 / 26,331 / 26,441 / 17,488 | 17,580 | 24,898 | 14,050 | 1.06 | 1.88 | 1.51 |
| yahoo item | 500 | 0.95 | add G9_white | 28,906 / 24,039 / 28,641 / 28,677 / 21,259 | 21,325 | 24,898 | 14,050 | 1.15 | 2.04 | 1.35 |
| yahoo item | 500 | 0.95 | rvq G9_2x2 | 27,686 / 22,633 / 27,657 / 27,686 / 19,504 | 19,508 | 24,898 | 14,050 | 1.11 | 1.97 | 1.42 |
| yahoo item | 500 | 0.95 | tree G9_2x2 | 27,081 / 22,464 / 27,006 / 27,081 / 19,296 | 18,944 | 24,898 | 14,050 | 1.09 | 1.93 | 1.40 |
| yahoo item | 500 | 0.99 | add G9_raw | 96,600 / 79,192 / 96,600 / 96,600 / 61,318 | 60,932 | 92,993 | 53,640 | 1.04 | 1.80 | 1.58 |
| yahoo item | 500 | 0.99 | add G9_white | 118,422 / 89,754 / 110,423 / 115,366 / 77,162 | 77,807 | 92,993 | 53,640 | 1.24 | 2.15 | 1.50 |
| yahoo item | 500 | 0.99 | rvq G9_2x2 | 102,161 / 82,038 / 97,937 / 100,128 / 67,263 | 68,880 | 92,993 | 53,640 | 1.08 | 1.87 | 1.49 |
| yahoo item | 500 | 0.99 | tree G9_2x2 | 112,351 / 82,403 / 102,129 / 105,250 / 69,128 | 69,151 | 92,993 | 53,640 | 1.13 | 1.96 | 1.52 |

## S5. Lazy two-stage reader with composed keys (κ + ψσ rank 16): the setting with fewest cell keys whose rows are within 10% of forming every key (seed means)

| dataset, queries | b | recall | system | ψ_p | rows (all keys) | parents opened (flat order reads) | groups touched | cell keys formed | cells read | (a) keys ≤ 0.25 rows | (b) opened ≤ 2× | (c) groups·F ≤ K₁ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 500 | 0.9 | add G9_raw | 0 | 14,112 (13,321) | 8.5 (6.5) | 2.6 | 34 | 27.0 | yes | yes | yes |
| yahoo item | 500 | 0.9 | add G9_white | 0 | 15,448 (14,776) | 8.2 (6.5) | 2.5 | 33 | 27.9 | yes | yes | yes |
| yahoo item | 500 | 0.9 | rvq G9_2x2 | 0 | 15,198 (14,183) | 8.1 (6.5) | 2.5 | 32 | 29.2 | yes | yes | yes |
| yahoo item | 500 | 0.9 | tree G9_2x2 | 0 | 14,422 (13,606) | 8.3 (6.5) | 2.5 | 33 | 27.6 | yes | yes | yes |
| yahoo item | 500 | 0.95 | add G9_raw | 0 | 28,895 (26,441) | 15.2 (12.4) | 3.5 | 61 | 56.3 | yes | yes | yes |
| yahoo item | 500 | 0.95 | add G9_white | 0 | 30,172 (28,677) | 15.4 (12.4) | 3.6 | 61 | 56.5 | yes | yes | yes |
| yahoo item | 500 | 0.95 | rvq G9_2x2 | 0 | 27,789 (27,686) | 15.9 (12.4) | 3.6 | 64 | 54.3 | yes | yes | yes |
| yahoo item | 500 | 0.95 | tree G9_2x2 | 0 | 27,725 (27,081) | 16.0 (12.4) | 3.6 | 64 | 54.0 | yes | yes | yes |
| yahoo item | 500 | 0.99 | add G9_raw | 1 | 96,600 (96,600) | 175.4 (47.2) | 8.9 | 702 | 192.0 | yes | no | yes |
| yahoo item | 500 | 0.99 | add G9_white | 0 | 122,914 (115,366) | 61.9 (47.2) | 7.6 | 247 | 234.5 | yes | yes | yes |
| yahoo item | 500 | 0.99 | rvq G9_2x2 | 1 | 98,771 (100,128) | 85.4 (47.2) | 8.1 | 342 | 198.0 | yes | yes | yes |
| yahoo item | 500 | 0.99 | tree G9_2x2 | 0 | 114,976 (105,250) | 59.2 (47.2) | 7.5 | 237 | 229.0 | yes | yes | yes |

## T4. Sub-centre precision: rows to recall with all sub-centres scored, offset product-quantised at b bits (μ order; seed means)

| dataset, queries | rows/cell | recall | b = 0 | 8 | 16 | 32 | 64 | 128 | 256 | exact | rel. error at 64 / 256 bits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 31 | 0.9 | 15,621 | 9,189 | 8,614 | 7,474 | 6,206 | 4,857 | 3,485 | 2,368 | 0.85 / 0.67 |
| yahoo item | 31 | 0.95 | 30,070 | 19,638 | 16,802 | 16,414 | 14,415 | 11,121 | 8,524 | 5,784 | 0.85 / 0.67 |
| yahoo item | 31 | 0.99 | 120,929 | 86,320 | 80,354 | 73,220 | 62,325 | 49,190 | 38,452 | 28,396 | 0.85 / 0.67 |
| yahoo item | 62 | 0.9 | 15,641 | 9,838 | 9,499 | 8,436 | 7,521 | 6,315 | 4,964 | 3,430 | 0.83 / 0.65 |
| yahoo item | 62 | 0.95 | 29,815 | 20,534 | 19,466 | 17,884 | 15,979 | 14,097 | 10,651 | 8,549 | 0.83 / 0.65 |
| yahoo item | 62 | 0.99 | 119,969 | 84,727 | 81,683 | 78,667 | 68,672 | 65,155 | 54,324 | 36,014 | 0.83 / 0.65 |
| yahoo item | 125 | 0.9 | 15,590 | 11,211 | 10,520 | 9,786 | 8,877 | 7,583 | 6,297 | 4,850 | 0.81 / 0.63 |
| yahoo item | 125 | 0.95 | 29,963 | 22,896 | 20,597 | 20,381 | 18,690 | 16,624 | 13,901 | 11,195 | 0.81 / 0.63 |
| yahoo item | 125 | 0.99 | 120,503 | 97,170 | 89,710 | 86,186 | 84,665 | 76,552 | 63,980 | 55,224 | 0.81 / 0.63 |
| yahoo item | 250 | 0.9 | 15,588 | 12,092 | 11,481 | 10,915 | 10,360 | 9,475 | 8,085 | 6,979 | 0.79 / 0.61 |
| yahoo item | 250 | 0.95 | 29,926 | 23,807 | 23,588 | 22,009 | 20,230 | 18,709 | 16,060 | 14,633 | 0.79 / 0.61 |
| yahoo item | 250 | 0.99 | 121,180 | 96,306 | 90,604 | 93,853 | 87,748 | 82,597 | 75,045 | 67,592 | 0.79 / 0.61 |
| yahoo item | 500 | 0.9 | 15,525 | 13,012 | 12,354 | 11,974 | 11,222 | 10,756 | 10,004 | 9,073 | 0.75 / 0.56 |
| yahoo item | 500 | 0.95 | 30,040 | 25,128 | 24,079 | 23,700 | 22,832 | 21,836 | 20,369 | 18,787 | 0.75 / 0.56 |
| yahoo item | 500 | 0.99 | 119,792 | 108,339 | 101,789 | 100,585 | 96,212 | 95,759 | 90,222 | 84,321 | 0.75 / 0.56 |

## T5. Share of a 2,000-row cluster's within variance of q·x explained by its sub-cells, and where the costly answers sit (seed means)

| dataset, queries | rows/cell | share: answer clusters / read clusters / all | within-parent rank of answer's sub-cell (0 best): all / hardest 10% / hardest 2% | share in top quarter: all / hard 10% / hard 2% | parent in the read set: all / hard 10% / hard 2% | parent rank median: all / hard 2% |
|---|---|---|---|---|---|---|
| yahoo item | 31 | 0.43 / 0.39 / 0.28 | 0.03 / 0.09 / 0.11 | 0.99 / 0.91 / 0.85 | 0.95 / 0.76 / 0.43 | 0 / 16 |
| yahoo item | 62 | 0.38 / 0.34 / 0.23 | 0.04 / 0.13 / 0.14 | 0.97 / 0.83 / 0.82 | 0.95 / 0.69 / 0.27 | 0 / 26 |
| yahoo item | 125 | 0.33 / 0.29 / 0.18 | 0.06 / 0.17 / 0.18 | 0.94 / 0.76 / 0.76 | 0.95 / 0.63 / 0.17 | 0 / 32 |
| yahoo item | 250 | 0.27 / 0.23 / 0.14 | 0.09 / 0.22 / 0.24 | 0.89 / 0.66 / 0.65 | 0.95 / 0.59 / 0.12 | 0 / 42 |
| yahoo item | 500 | 0.20 / 0.17 / 0.09 | 0.11 / 0.27 / 0.29 | 0.81 / 0.57 / 0.55 | 0.95 / 0.56 / 0.05 | 0 / 46 |
| yahoo item | 1000 | 0.11 / 0.09 / 0.04 | 0.13 / 0.27 / 0.31 | 0.85 / 0.69 / 0.65 | 0.95 / 0.54 / 0.02 | 0 / 46 |

## T6. Exact modes: share of rows undecided after the cut and the sorted range (seed 0; exact arithmetic)

| dataset, queries | threshold | reference point | cells | undecided: table+range / range only | cells cut | cells with no undecided row (table) | key ranges to locate (table) |
|---|---|---|---|---|---|---|---|
| yahoo item | knn_tau10 | parent 2000 | 339 | 99.46% / 99.59% | 0 | 0 | 339 |
| yahoo item | t0.01% | parent 2000 | 339 | 99.94% / 99.96% | 0 | 0 | 339 |
| yahoo item | t1% | parent 2000 | 339 | 100.00% / 100.00% | 0 | 0 | 339 |
| yahoo item | knn_tau10 | nest 500 | 1,347 | 97.58% / 98.37% | 0 | 0 | 1,347 |
| yahoo item | t0.01% | nest 500 | 1,347 | 99.54% / 99.71% | 0 | 0 | 1,347 |
| yahoo item | t1% | nest 500 | 1,347 | 100.00% / 100.00% | 0 | 0 | 1,347 |
| yahoo item | knn_tau10 | nest 125 | 5,423 | 92.96% / 95.83% | 0 | 14 | 5,423 |
| yahoo item | t0.01% | nest 125 | 5,423 | 98.10% / 98.99% | 0 | 6 | 5,423 |
| yahoo item | t1% | nest 125 | 5,423 | 99.99% / 99.99% | 0 | 5 | 5,423 |
| yahoo item | knn_tau10 | nest 31 | 21,852 | 83.84% / 91.06% | 9 | 852 | 21,843 |
| yahoo item | t0.01% | nest 31 | 21,852 | 94.27% / 97.33% | 0 | 408 | 21,852 |
| yahoo item | t1% | nest 31 | 21,852 | 99.92% / 99.93% | 0 | 179 | 21,852 |
| yahoo item | knn_tau10 | comp 500 | 1,356 | 98.87% / 99.41% | 0 | 0 | 1,356 |
| yahoo item | t0.01% | comp 500 | 1,356 | 99.85% / 99.94% | 0 | 0 | 1,356 |
| yahoo item | t1% | comp 500 | 1,356 | 100.00% / 100.00% | 0 | 0 | 1,356 |
| yahoo item | knn_tau10 | comp 125 | 5,412 | 97.60% / 99.12% | 0 | 8 | 5,412 |
| yahoo item | t0.01% | comp 125 | 5,412 | 99.61% / 99.90% | 0 | 1 | 5,412 |
| yahoo item | t1% | comp 125 | 5,412 | 100.00% / 100.00% | 0 | 0 | 5,412 |
| yahoo item | knn_tau10 | comp 31 | 21,032 | 94.85% / 98.36% | 12 | 227 | 21,020 |
| yahoo item | t0.01% | comp 31 | 21,032 | 98.96% / 99.77% | 1 | 39 | 21,031 |
| yahoo item | t1% | comp 31 | 21,032 | 100.00% / 100.00% | 0 | 0 | 21,032 |

## S3. Leave-out keys on nested cells (seed means)

| dataset, queries | b | recall | rows μ exact → leave-out (ratio) | rows μ+ψσ exact → leave-out (ratio) | shift of answer cells' key (mean, median; units of sd of μ_cell − μ_p) |
|---|---|---|---|---|---|
| yahoo item | 31 | 0.9 | 2,368 → 3,150 (1.33) | 951 → 2,801 (2.94) | 0.31, 0.22 |
| yahoo item | 31 | 0.95 | 5,784 → 7,735 (1.34) | 1,774 → 6,775 (3.82) | 0.31, 0.22 |
| yahoo item | 62 | 0.9 | 3,430 → 3,993 (1.16) | 1,620 → 3,401 (2.10) | 0.21, 0.15 |
| yahoo item | 62 | 0.95 | 8,549 → 10,079 (1.18) | 3,342 → 8,530 (2.55) | 0.21, 0.15 |
| yahoo item | 125 | 0.9 | 4,850 → 5,272 (1.09) | 2,819 → 4,407 (1.56) | 0.13, 0.10 |
| yahoo item | 125 | 0.95 | 11,195 → 12,092 (1.08) | 6,035 → 10,548 (1.75) | 0.13, 0.10 |
| yahoo item | 500 | 0.9 | 9,073 → 9,376 (1.03) | 6,602 → 7,623 (1.15) | 0.07, 0.04 |
| yahoo item | 500 | 0.95 | 18,787 → 19,356 (1.03) | 14,050 → 16,497 (1.17) | 0.07, 0.04 |

## S4. Noisy and coded sub-centre keys, recall 0.9 (seed means): share of the log gain kept

| dataset, queries | b | arm | parameter | bits a cell | ρ_e | rows | share kept | predicted 1/(1+ρ_e) |
|---|---|---|---|---|---|---|---|---|
| yahoo item | 31 | noise unshrunk | 0.1 |  | 0.10 | 2,521 | 0.97 | 0.91 |
| yahoo item | 31 | noise shrunk | 0.1 |  | 0.10 | 2,599 | 0.95 | 0.91 |
| yahoo item | 31 | noise unshrunk | 0.25 |  | 0.25 | 2,755 | 0.92 | 0.80 |
| yahoo item | 31 | noise shrunk | 0.25 |  | 0.25 | 2,968 | 0.88 | 0.80 |
| yahoo item | 31 | noise unshrunk | 0.5 |  | 0.50 | 2,957 | 0.88 | 0.67 |
| yahoo item | 31 | noise shrunk | 0.5 |  | 0.50 | 3,436 | 0.80 | 0.67 |
| yahoo item | 31 | noise unshrunk | 1 |  | 1.00 | 3,872 | 0.74 | 0.50 |
| yahoo item | 31 | noise shrunk | 1 |  | 1.00 | 4,718 | 0.63 | 0.50 |
| yahoo item | 31 | noise unshrunk | 2 |  | 2.00 | 6,415 | 0.47 | 0.33 |
| yahoo item | 31 | noise shrunk | 2 |  | 2.00 | 6,779 | 0.44 | 0.33 |
| yahoo item | 31 | noise unshrunk | 4 |  | 4.00 | 12,413 | 0.12 | 0.20 |
| yahoo item | 31 | noise shrunk | 4 |  | 4.00 | 9,172 | 0.28 | 0.20 |
| yahoo item | 31 | scalar_top16 | 1 | 16.0 | 0.72 | 10,437 | 0.21 | 0.58 |
| yahoo item | 31 | scalar_top16 | 2 | 32.0 | 0.61 | 9,320 | 0.27 | 0.62 |
| yahoo item | 31 | scalar_top16 | 4 | 64.0 | 0.54 | 8,642 | 0.31 | 0.65 |
| yahoo item | 31 | scalar_top32 | 1 | 32.0 | 0.62 | 8,320 | 0.33 | 0.62 |
| yahoo item | 31 | scalar_top32 | 2 | 64.0 | 0.47 | 6,698 | 0.45 | 0.68 |
| yahoo item | 31 | scalar_top32 | 4 | 128.0 | 0.38 | 6,044 | 0.50 | 0.73 |
| yahoo item | 125 | noise unshrunk | 0.1 |  | 0.10 | 4,973 | 0.98 | 0.91 |
| yahoo item | 125 | noise shrunk | 0.1 |  | 0.10 | 5,095 | 0.96 | 0.91 |
| yahoo item | 125 | noise unshrunk | 0.25 |  | 0.25 | 5,417 | 0.91 | 0.80 |
| yahoo item | 125 | noise shrunk | 0.25 |  | 0.25 | 5,660 | 0.87 | 0.80 |
| yahoo item | 125 | noise unshrunk | 0.5 |  | 0.50 | 5,800 | 0.85 | 0.67 |
| yahoo item | 125 | noise shrunk | 0.5 |  | 0.50 | 6,399 | 0.76 | 0.67 |
| yahoo item | 125 | noise unshrunk | 1 |  | 1.00 | 7,260 | 0.65 | 0.50 |
| yahoo item | 125 | noise shrunk | 1 |  | 1.00 | 7,689 | 0.61 | 0.50 |
| yahoo item | 125 | noise unshrunk | 2 |  | 2.00 | 8,964 | 0.47 | 0.33 |
| yahoo item | 125 | noise shrunk | 2 |  | 2.00 | 8,768 | 0.49 | 0.33 |
| yahoo item | 125 | noise unshrunk | 4 |  | 4.00 | 15,292 | 0.02 | 0.20 |
| yahoo item | 125 | noise shrunk | 4 |  | 4.00 | 11,120 | 0.29 | 0.20 |
| yahoo item | 125 | scalar_top16 | 1 | 16.0 | 0.71 | 11,875 | 0.23 | 0.59 |
| yahoo item | 125 | scalar_top16 | 2 | 32.0 | 0.58 | 10,844 | 0.31 | 0.63 |
| yahoo item | 125 | scalar_top16 | 4 | 64.0 | 0.52 | 10,290 | 0.36 | 0.66 |
| yahoo item | 125 | scalar_top32 | 1 | 32.0 | 0.60 | 10,210 | 0.36 | 0.62 |
| yahoo item | 125 | scalar_top32 | 2 | 64.0 | 0.44 | 8,917 | 0.48 | 0.69 |
| yahoo item | 125 | scalar_top32 | 4 | 128.0 | 0.35 | 8,231 | 0.55 | 0.74 |

## T1-LO. Prize curve with leave-out keys beside exact keys (rows; seed means; ratio to the same arrangement's 2,000-row figure in brackets)

| dataset, queries | arrangement | rows/cell | recall | μ exact | μ leave-out | μ+ψσ exact | μ+ψσ leave-out | seeds |
|---|---|---|---|---|---|---|---|---|
| yahoo item | flat | 31 | 0.9 | 1,508 (10.5×) | 1,983 (8.0×) | 794 (16.7×) | 1,740 (7.9×) | 1 |
| yahoo item | flat | 31 | 0.95 | 3,467 (8.7×) | 4,643 (6.5×) | 1,624 (15.3×) | 4,143 (6.2×) | 1 |
| yahoo item | flat | 31 | 0.99 | 20,075 (6.0×) | 25,722 (4.7×) | 5,645 (16.5×) | 22,868 (4.3×) | 1 |
| yahoo item | flat | 62 | 0.9 | 2,444 (6.5×) | 2,802 (5.7×) | 1,475 (9.0×) | 2,486 (5.6×) | 1 |
| yahoo item | flat | 62 | 0.95 | 5,796 (5.2×) | 6,678 (4.5×) | 2,980 (8.4×) | 5,883 (4.4×) | 1 |
| yahoo item | flat | 62 | 0.99 | 37,852 (3.2×) | 43,747 (2.8×) | 13,992 (6.6×) | 36,276 (2.7×) | 1 |
| yahoo item | flat | 125 | 0.9 | 3,505 (4.5×) | 3,853 (4.1×) | 2,254 (5.9×) | 3,246 (4.3×) | 1 |
| yahoo item | flat | 125 | 0.95 | 8,499 (3.5×) | 9,227 (3.3×) | 5,004 (5.0×) | 7,729 (3.3×) | 1 |
| yahoo item | flat | 125 | 0.99 | 42,460 (2.8×) | 47,427 (2.6×) | 25,389 (3.7×) | 43,343 (2.3×) | 1 |
| yahoo item | flat | 250 | 0.9 | 4,570 (3.5×) | 4,784 (3.3×) | 3,368 (3.9×) | 4,136 (3.3×) | 1 |
| yahoo item | flat | 250 | 0.95 | 10,903 (2.8×) | 11,406 (2.7×) | 7,172 (3.5×) | 9,713 (2.7×) | 1 |
| yahoo item | flat | 250 | 0.99 | 48,042 (2.5×) | 50,723 (2.4×) | 32,279 (2.9×) | 42,575 (2.3×) | 1 |
| yahoo item | flat | 500 | 0.9 | 7,201 (2.2×) | 7,387 (2.2×) | 5,088 (2.6×) | 5,830 (2.4×) | 1 |
| yahoo item | flat | 500 | 0.95 | 14,950 (2.0×) | 15,294 (2.0×) | 11,093 (2.2×) | 12,579 (2.0×) | 1 |
| yahoo item | flat | 500 | 0.99 | 67,440 (1.8×) | 69,402 (1.8×) | 44,258 (2.1×) | 55,994 (1.8×) | 1 |
| yahoo item | flat | 1000 | 0.9 | 10,382 (1.5×) | 10,531 (1.5×) | 8,046 (1.6×) | 8,746 (1.6×) | 1 |
| yahoo item | flat | 1000 | 0.95 | 21,216 (1.4×) | 21,609 (1.4×) | 16,640 (1.5×) | 18,426 (1.4×) | 1 |
| yahoo item | flat | 1000 | 0.99 | 88,041 (1.4×) | 89,702 (1.4×) | 62,551 (1.5×) | 68,286 (1.5×) | 1 |
| yahoo item | flat | 2000 | 0.9 | 15,780 (1.0×) | 15,894 (1.0×) | 13,271 (1.0×) | 13,833 (1.0×) | 1 |
| yahoo item | flat | 2000 | 0.95 | 30,079 (1.0×) | 30,295 (1.0×) | 24,898 (1.0×) | 25,748 (1.0×) | 1 |
| yahoo item | flat | 2000 | 0.99 | 120,984 (1.0×) | 121,807 (1.0×) | 92,993 (1.0×) | 99,144 (1.0×) | 1 |
| yahoo item | nest | 31 | 0.9 | 2,368 (6.7×) | 3,150 (5.0×) | 951 (13.9×) | 2,801 (4.9×) | 1 |
| yahoo item | nest | 31 | 0.95 | 5,784 (5.2×) | 7,735 (3.9×) | 1,774 (14.0×) | 6,775 (3.8×) | 1 |
| yahoo item | nest | 31 | 0.99 | 28,395 (4.3×) | 39,168 (3.1×) | 5,721 (16.3×) | 35,275 (2.8×) | 1 |
| yahoo item | nest | 62 | 0.9 | 3,430 (4.6×) | 3,993 (4.0×) | 1,620 (8.2×) | 3,401 (4.1×) | 1 |
| yahoo item | nest | 62 | 0.95 | 8,549 (3.5×) | 10,079 (3.0×) | 3,342 (7.4×) | 8,530 (3.0×) | 1 |
| yahoo item | nest | 62 | 0.99 | 36,014 (3.4×) | 45,560 (2.7×) | 12,851 (7.2×) | 41,470 (2.4×) | 1 |
| yahoo item | nest | 125 | 0.9 | 4,850 (3.3×) | 5,272 (3.0×) | 2,819 (4.7×) | 4,407 (3.1×) | 1 |
| yahoo item | nest | 125 | 0.95 | 11,195 (2.7×) | 12,092 (2.5×) | 6,035 (4.1×) | 10,548 (2.4×) | 1 |
| yahoo item | nest | 125 | 0.99 | 55,224 (2.2×) | 60,082 (2.0×) | 25,016 (3.7×) | 51,814 (1.9×) | 1 |
| yahoo item | nest | 250 | 0.9 | 6,979 (2.3×) | 7,251 (2.2×) | 4,580 (2.9×) | 5,786 (2.4×) | 1 |
| yahoo item | nest | 250 | 0.95 | 14,633 (2.1×) | 15,303 (2.0×) | 9,345 (2.7×) | 12,868 (2.0×) | 1 |
| yahoo item | nest | 250 | 0.99 | 67,592 (1.8×) | 72,585 (1.7×) | 38,763 (2.4×) | 58,410 (1.7×) | 1 |
| yahoo item | nest | 500 | 0.9 | 9,073 (1.7×) | 9,376 (1.7×) | 6,602 (2.0×) | 7,623 (1.8×) | 1 |
| yahoo item | nest | 500 | 0.95 | 18,787 (1.6×) | 19,356 (1.6×) | 14,050 (1.8×) | 16,497 (1.6×) | 1 |
| yahoo item | nest | 500 | 0.99 | 84,321 (1.4×) | 86,072 (1.4×) | 53,640 (1.7×) | 66,980 (1.5×) | 1 |
| yahoo item | nest | 1000 | 0.9 | 12,400 (1.3×) | 12,558 (1.3×) | 9,658 (1.4×) | 10,452 (1.3×) | 1 |
| yahoo item | nest | 1000 | 0.95 | 25,996 (1.2×) | 26,338 (1.2×) | 19,474 (1.3×) | 20,900 (1.2×) | 1 |
| yahoo item | nest | 1000 | 0.99 | 99,453 (1.2×) | 101,409 (1.2×) | 74,853 (1.2×) | 83,329 (1.2×) | 1 |
