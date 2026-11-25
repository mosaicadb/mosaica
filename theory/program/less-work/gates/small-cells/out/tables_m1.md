## T1. Prize curve: rows read (mean over seeds ± seed sd as % of mean), cells read, centres scored


### yahoo item, recall 0.9

| arrangement | rows/cell | cells | μ | μ+ψσ | clairvoyant | gap (μ+ψσ / clair.) | cells read μ+ψσ, clair. | centres scored |
|---|---|---|---|---|---|---|---|---|
| flat | 2000 | 339 | 15,780 (1 seed) | 13,271 (1 seed) | 6,661 (1 seed) | 2.0 | 6.5, 3.3 | 339 |
| nest_all | 31 | 21,852 | 2,368 (1 seed) | 951 (1 seed) | 232 (1 seed) | 4.1 | 30.6, 6.3 | 22,191 |
| nest_all | 62 | 10,928 | 3,430 (1 seed) | 1,620 (1 seed) | 399 (1 seed) | 4.1 | 26.0, 5.9 | 11,267 |
| nest_all | 125 | 5,423 | 4,850 (1 seed) | 2,819 (1 seed) | 724 (1 seed) | 3.9 | 22.4, 5.6 | 5,762 |
| nest_all | 250 | 2,712 | 6,979 (1 seed) | 4,580 (1 seed) | 1,280 (1 seed) | 3.6 | 18.2, 5.1 | 3,051 |
| nest_all | 500 | 1,347 | 9,073 (1 seed) | 6,602 (1 seed) | 2,277 (1 seed) | 2.9 | 13.0, 4.5 | 1,686 |
| nest_all | 1000 | 688 | 12,400 (1 seed) | 9,658 (1 seed) | 3,890 (1 seed) | 2.5 | 9.7, 3.9 | 1,027 |

### yahoo item, recall 0.95

| arrangement | rows/cell | cells | μ | μ+ψσ | clairvoyant | gap (μ+ψσ / clair.) | cells read μ+ψσ, clair. | centres scored |
|---|---|---|---|---|---|---|---|---|
| flat | 2000 | 339 | 30,079 (1 seed) | 24,898 (1 seed) | 8,979 (1 seed) | 2.8 | 12.4, 4.4 | 339 |
| nest_all | 31 | 21,852 | 5,784 (1 seed) | 1,774 (1 seed) | 275 (1 seed) | 6.4 | 58.9, 7.4 | 22,191 |
| nest_all | 62 | 10,928 | 8,549 (1 seed) | 3,342 (1 seed) | 479 (1 seed) | 7.0 | 54.8, 7.0 | 11,267 |
| nest_all | 125 | 5,423 | 11,195 (1 seed) | 6,035 (1 seed) | 886 (1 seed) | 6.8 | 48.8, 6.7 | 5,762 |
| nest_all | 250 | 2,712 | 14,633 (1 seed) | 9,345 (1 seed) | 1,590 (1 seed) | 5.9 | 37.3, 6.2 | 3,051 |
| nest_all | 500 | 1,347 | 18,787 (1 seed) | 14,050 (1 seed) | 2,895 (1 seed) | 4.9 | 27.7, 5.7 | 1,686 |
| nest_all | 1000 | 688 | 25,996 (1 seed) | 19,474 (1 seed) | 5,048 (1 seed) | 3.9 | 19.6, 5.1 | 1,027 |

### yahoo item, recall 0.99

| arrangement | rows/cell | cells | μ | μ+ψσ | clairvoyant | gap (μ+ψσ / clair.) | cells read μ+ψσ, clair. | centres scored |
|---|---|---|---|---|---|---|---|---|
| flat | 2000 | 339 | 120,984 (1 seed) | 92,993 (1 seed) | 13,053 (1 seed) | 7.1 | 47.2, 6.4 | 339 |
| nest_all | 31 | 21,852 | 28,395 (1 seed) | 5,721 (1 seed) | 329 (1 seed) | 17.4 | 192.5, 8.9 | 22,191 |
| nest_all | 62 | 10,928 | 36,014 (1 seed) | 12,851 (1 seed) | 602 (1 seed) | 21.3 | 217.7, 8.7 | 11,267 |
| nest_all | 125 | 5,423 | 55,224 (1 seed) | 25,016 (1 seed) | 1,126 (1 seed) | 22.2 | 202.0, 8.5 | 5,762 |
| nest_all | 250 | 2,712 | 67,592 (1 seed) | 38,763 (1 seed) | 2,086 (1 seed) | 18.6 | 155.3, 8.1 | 3,051 |
| nest_all | 500 | 1,347 | 84,321 (1 seed) | 53,640 (1 seed) | 3,930 (1 seed) | 13.7 | 106.5, 7.7 | 1,686 |
| nest_all | 1000 | 688 | 99,453 (1 seed) | 74,853 (1 seed) | 7,107 (1 seed) | 10.5 | 75.5, 7.1 | 1,027 |

## T1b. Nested routing policies (μ+ψσ on sub-cells): the cheapest setting whose rows are within 10% of scoring every sub-centre

| dataset, queries | rows/cell | recall | all sub-centres: rows, centres | lazy: rows, centres (ψ_p) | best P: rows, centres (P) | flat same size: rows, centres |
|---|---|---|---|---|---|---|
| yahoo item | 31 | 0.9 | 951, 22,191 | 961, 2,553 (6) | 1,004, 1,876 (24) | nan, nan |
| yahoo item | 31 | 0.95 | 1,774, 22,191 | 1,915, 2,447 (6) | 1,877, 3,400 (48) | nan, nan |
| yahoo item | 31 | 0.99 | 5,721, 22,191 | 5,791, 9,161 (8) | 6,121, 8,477 (128) | nan, nan |
| yahoo item | 62 | 0.9 | 1,620, 11,267 | 1,636, 1,302 (6) | 1,674, 1,108 (24) | nan, nan |
| yahoo item | 62 | 0.95 | 3,342, 11,267 | 3,532, 1,325 (6) | 3,611, 1,361 (32) | nan, nan |
| yahoo item | 62 | 0.99 | 12,851, 11,267 | 14,086, 2,528 (8) | 13,813, 3,391 (96) | nan, nan |
| yahoo item | 125 | 0.9 | 2,819, 5,762 | 2,818, 981 (6) | 2,936, 595 (16) | nan, nan |
| yahoo item | 125 | 0.95 | 6,035, 5,762 | 6,055, 1,559 (8) | 6,392, 721 (24) | nan, nan |
| yahoo item | 125 | 0.99 | 25,016, 5,762 | 25,042, 2,584 (6) | 25,778, 1,854 (96) | nan, nan |
| yahoo item | 250 | 0.9 | 4,580, 3,051 | 4,574, 601 (6) | 4,828, 435 (12) | nan, nan |
| yahoo item | 250 | 0.95 | 9,345, 3,051 | 9,362, 752 (6) | 9,834, 530 (24) | nan, nan |
| yahoo item | 250 | 0.99 | 38,763, 3,051 | 40,827, 869 (6) | 40,747, 1,095 (96) | nan, nan |
| yahoo item | 500 | 0.9 | 6,602, 1,686 | 7,032, 375 (4) | 6,875, 387 (12) | nan, nan |
| yahoo item | 500 | 0.95 | 14,050, 1,686 | 14,493, 406 (4) | 15,363, 403 (16) | nan, nan |
| yahoo item | 500 | 0.99 | 53,640, 1,686 | 57,132, 562 (4) | 53,180, 715 (96) | nan, nan |
| yahoo item | 1000 | 0.9 | 9,658, 1,027 | 10,353, 353 (4) | 10,082, 355 (8) | nan, nan |
| yahoo item | 1000 | 0.95 | 19,474, 1,027 | 19,584, 379 (4) | 19,550, 371 (16) | nan, nan |
| yahoo item | 1000 | 0.99 | 74,853, 1,027 | 74,867, 525 (6) | 78,598, 467 (64) | nan, nan |

## T1c. The audit's ratio: clairvoyant over whole 2,000-row clusters / clairvoyant over nested cells (per seed, then mean)

| dataset, queries | recall | 1,000 | 500 | 250 | 125 | 62 | 31 | flat 31 (clair. flat 2,000 / clair. flat 31) |
|---|---|---|---|---|---|---|---|---|
| yahoo item | 0.9 | 1.7 | 2.9 | 5.2 | 9.2 | 16.7 | 28.7 | – |
| yahoo item | 0.95 | 1.8 | 3.1 | 5.6 | 10.1 | 18.8 | 32.6 | – |
| yahoo item | 0.99 | 1.8 | 3.3 | 6.3 | 11.6 | 21.7 | 39.7 | – |
