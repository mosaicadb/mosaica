
### T1. The pooled law of z = (s − μ_c)/σ_c (2,000 rows a cluster, seed means)

| queries | ranks | P2/normal | P3/normal | P4/normal | P5/normal | P6/normal | decay_3_4 | decay_3_6 | decay_5_6 | seeds |
|---|---|---|---|---|---|---|---|---|---|---|
| glove item | 1-10 | 0.74 | 0.55 | 1.68 | 28.16 | 1.4k | 2.63 | 2.09 | 1.76 | 3.00 |
| glove item | 101+ | 0.89 | 0.69 | 0.64 | 2.53 | 69.06 | 3.82 | 3.17 | 2.37 | 3.00 |
| glove item | 11-100 | 0.79 | 0.49 | 0.57 | 5.25 | 226.02 | 3.61 | 2.67 | 1.91 | 3.00 |
| glove item | all | 0.87 | 0.65 | 0.65 | 3.50 | 121.90 | 3.75 | 2.97 | 2.12 | 3.00 |
| laion image | 1-10 | 0.69 | 0.66 | 1.93 | 21.51 | 710.72 | 2.68 | 2.39 | 2.18 | 3.00 |
| laion image | 101+ | 0.79 | 0.78 | 2.04 | 21.09 | 755.70 | 2.79 | 2.42 | 2.09 | 3.00 |
| laion image | 11-100 | 0.68 | 0.64 | 1.70 | 17.65 | 594.08 | 2.77 | 2.43 | 2.16 | 3.00 |
| laion image | all | 0.76 | 0.75 | 1.97 | 20.45 | 724.11 | 2.78 | 2.42 | 2.10 | 3.00 |
| laion text | 1-10 | 1.04 | 1.49 | 4.61 | 55.07 | 2.5k | 2.62 | 2.23 | 1.84 | 3.00 |
| laion text | 101+ | 1.10 | 1.92 | 7.30 | 76.01 | 2.2k | 2.42 | 2.35 | 2.29 | 3.00 |
| laion text | 11-100 | 1.08 | 1.75 | 5.76 | 48.49 | 1.3k | 2.56 | 2.50 | 2.36 | 3.00 |
| laion text | all | 1.09 | 1.88 | 6.96 | 70.44 | 2.1k | 2.44 | 2.37 | 2.29 | 3.00 |
| yahoo item | 1-10 | 1.27 | 2.61 | 13.22 | 218.65 | 11.8k | 2.13 | 1.90 | 1.68 | 3.00 |
| yahoo item | 101+ | 1.31 | 3.34 | 20.73 | 347.98 | 16.1k | 1.93 | 1.88 | 1.84 | 3.00 |
| yahoo item | 11-100 | 1.36 | 3.30 | 17.80 | 261.52 | 11.3k | 2.07 | 2.00 | 1.91 | 3.00 |
| yahoo item | all | 1.32 | 3.31 | 19.74 | 321.55 | 14.7k | 1.97 | 1.91 | 1.85 | 3.00 |

### T2. Re-standardised by a per-row scale: tails and decay, clusters ranked 1–100

| queries | variant | P3/normal | P4/normal | P5/normal | P6/normal | decay_3_6 | decay_min | decay_max |
|---|---|---|---|---|---|---|---|---|
| glove item | gauss | 0.50 | 0.69 | 7.74 | 353.71 | 2.52 | 2.51 | 2.54 |
| glove item | key | 0.96 | 1.38 | 13.65 | 656.99 | 2.53 | 2.50 | 2.57 |
| glove item | p16 | 0.91 | 0.92 | 5.48 | 187.54 | 2.93 | 2.89 | 2.96 |
| glove item | qmetric | 0.79 | 1.09 | 8.63 | 301.50 | 2.73 | 2.71 | 2.77 |
| glove item | res | 0.94 | 1.08 | 7.15 | 201.52 | 2.92 | 2.90 | 2.95 |
| laion image | gauss | 0.64 | 1.72 | 18.04 | 605.93 | 2.43 | 2.40 | 2.45 |
| laion image | key | 2.45 | 9.87 | 120.71 | 5.3k | 2.15 | 2.14 | 2.17 |
| laion image | p16 | 1.79 | 7.92 | 131.47 | 7.2k | 1.94 | 1.93 | 1.95 |
| laion image | qmetric | 1.86 | 8.64 | 123.38 | 5.5k | 2.04 | 2.03 | 2.06 |
| laion image | res | 1.22 | 2.44 | 17.41 | 464.63 | 2.73 | 2.70 | 2.80 |
| laion text | gauss | 1.72 | 5.64 | 49.16 | 1.5k | 2.46 | 2.46 | 2.47 |
| laion text | key | 2.00 | 6.32 | 47.05 | 1.0k | 2.63 | 2.61 | 2.67 |
| laion text | p16 | 2.08 | 8.04 | 84.66 | 2.6k | 2.34 | 2.32 | 2.35 |
| laion text | qmetric | 2.00 | 7.28 | 77.14 | 2.8k | 2.30 | 2.28 | 2.32 |
| laion text | res | 2.10 | 6.47 | 48.90 | 1.2k | 2.59 | 2.57 | 2.61 |
| yahoo item | gauss | 3.23 | 17.33 | 257.10 | 11.4k | 1.99 | 1.98 | 2.00 |
| yahoo item | key | 3.29 | 17.11 | 243.45 | 10.5k | 2.02 | 2.02 | 2.03 |
| yahoo item | p16 | 2.79 | 18.13 | 356.00 | 19.9k | 1.75 | 1.75 | 1.75 |
| yahoo item | qmetric | 2.97 | 14.43 | 213.92 | 10.3k | 1.99 | 1.99 | 1.99 |
| yahoo item | res | 3.21 | 15.94 | 213.58 | 8.5k | 2.08 | 2.08 | 2.09 |

### T3. How the tail varies between clusters (pairs with the cluster in the query's 100 best)

| queries | variant | sd_between_P3 | sd_between_P4 | sd_between_P5 | scalefit_expl_P4 | scalefit_expl_P5 | between_cluster_share_z3 | between_cluster_share_z4 |
|---|---|---|---|---|---|---|---|---|
| glove item | gauss | 0.47 | 0.66 | – | 0.35 | – | 0.24 | 0.13 |
| glove item | key | 0.24 | 0.44 | – | 0.38 | – | 0.12 | 0.08 |
| glove item | qmetric | 0.32 | 0.47 | – | 0.52 | – | 0.20 | 0.15 |
| laion image | gauss | 0.55 | 0.72 | 0.78 | 0.80 | 0.51 | 0.17 | 0.05 |
| laion image | key | 0.24 | 0.49 | 0.82 | 0.78 | 0.47 | 0.16 | 0.09 |
| laion image | qmetric | 0.42 | 0.69 | 1.00 | 0.87 | 0.63 | 0.22 | 0.14 |
| laion text | gauss | 0.23 | 0.41 | 0.57 | 0.78 | 0.49 | 0.13 | 0.07 |
| laion text | key | 0.21 | 0.45 | 0.66 | 0.74 | 0.55 | 0.15 | 0.10 |
| laion text | qmetric | 0.21 | 0.45 | 0.76 | 0.68 | 0.36 | 0.11 | 0.08 |
| yahoo item | gauss | 0.12 | 0.21 | 0.34 | 0.80 | 0.48 | 0.08 | 0.05 |
| yahoo item | key | 0.12 | 0.24 | 0.37 | 0.82 | 0.53 | 0.09 | 0.06 |
| yahoo item | qmetric | 0.14 | 0.27 | 0.43 | 0.81 | 0.51 | 0.10 | 0.06 |

### T4. Where true neighbours sit in their cluster's scale order (seed means)

| queries | scale | ranks | share_of_answers | outer_quartile | top_fifth | median_quantile | inner_quartile |
|---|---|---|---|---|---|---|---|
| glove item | key | first | 0.44 | 0.05 | 0.03 | 0.17 | 0.61 |
| glove item | key | 2-3 | 0.22 | 0.08 | 0.06 | 0.25 | 0.50 |
| glove item | key | 4-10 | 0.17 | 0.12 | 0.09 | 0.29 | 0.44 |
| glove item | key | 11+ | 0.17 | 0.20 | 0.16 | 0.40 | 0.33 |
| glove item | key | not first | 0.56 | 0.13 | 0.10 | 0.30 | 0.43 |
| glove item | p16 | first | 0.44 | 0.03 | 0.02 | 0.15 | 0.66 |
| glove item | p16 | 2-3 | 0.22 | 0.07 | 0.05 | 0.24 | 0.52 |
| glove item | p16 | 4-10 | 0.17 | 0.11 | 0.08 | 0.31 | 0.42 |
| glove item | p16 | 11+ | 0.17 | 0.22 | 0.18 | 0.46 | 0.28 |
| glove item | p16 | not first | 0.56 | 0.13 | 0.10 | 0.32 | 0.42 |
| glove item | qmetric | first | 0.44 | 0.20 | 0.16 | 0.33 | 0.43 |
| glove item | qmetric | 2-3 | 0.22 | 0.22 | 0.18 | 0.42 | 0.34 |
| glove item | qmetric | 4-10 | 0.17 | 0.26 | 0.21 | 0.51 | 0.25 |
| glove item | qmetric | 11+ | 0.17 | 0.32 | 0.26 | 0.60 | 0.18 |
| glove item | qmetric | not first | 0.56 | 0.26 | 0.21 | 0.51 | 0.26 |
| glove item | res | first | 0.44 | 0.05 | 0.03 | 0.17 | 0.61 |
| glove item | res | 2-3 | 0.22 | 0.08 | 0.06 | 0.25 | 0.50 |
| glove item | res | 4-10 | 0.17 | 0.11 | 0.09 | 0.29 | 0.44 |
| glove item | res | 11+ | 0.17 | 0.20 | 0.16 | 0.40 | 0.33 |
| glove item | res | not first | 0.56 | 0.13 | 0.10 | 0.31 | 0.43 |
| laion image | key | first | 0.59 | 0.05 | 0.04 | 0.19 | 0.59 |
| laion image | key | 2-3 | 0.24 | 0.09 | 0.07 | 0.30 | 0.43 |
| laion image | key | 4-10 | 0.12 | 0.15 | 0.11 | 0.40 | 0.33 |
| laion image | key | 11+ | 0.05 | 0.25 | 0.20 | 0.48 | 0.27 |
| laion image | key | not first | 0.41 | 0.13 | 0.10 | 0.35 | 0.38 |
| laion image | p16 | first | 0.59 | 0.03 | 0.02 | 0.17 | 0.63 |
| laion image | p16 | 2-3 | 0.24 | 0.08 | 0.05 | 0.26 | 0.48 |
| laion image | p16 | 4-10 | 0.12 | 0.15 | 0.11 | 0.39 | 0.34 |
| laion image | p16 | 11+ | 0.05 | 0.27 | 0.22 | 0.50 | 0.25 |
| laion image | p16 | not first | 0.41 | 0.12 | 0.09 | 0.32 | 0.41 |
| laion image | qmetric | first | 0.59 | 0.21 | 0.16 | 0.45 | 0.31 |
| laion image | qmetric | 2-3 | 0.24 | 0.26 | 0.20 | 0.51 | 0.25 |
| laion image | qmetric | 4-10 | 0.12 | 0.30 | 0.24 | 0.57 | 0.18 |
| laion image | qmetric | 11+ | 0.05 | 0.38 | 0.32 | 0.64 | 0.15 |
| laion image | qmetric | not first | 0.41 | 0.29 | 0.23 | 0.55 | 0.21 |
| laion image | res | first | 0.59 | 0.05 | 0.04 | 0.19 | 0.59 |
| laion image | res | 2-3 | 0.24 | 0.09 | 0.07 | 0.30 | 0.44 |
| laion image | res | 4-10 | 0.12 | 0.15 | 0.11 | 0.40 | 0.33 |
| laion image | res | 11+ | 0.05 | 0.25 | 0.20 | 0.48 | 0.27 |
| laion image | res | not first | 0.41 | 0.13 | 0.09 | 0.35 | 0.38 |
| laion text | key | first | 0.45 | 0.17 | 0.13 | 0.41 | 0.32 |
| laion text | key | 2-3 | 0.24 | 0.23 | 0.18 | 0.50 | 0.23 |
| laion text | key | 4-10 | 0.18 | 0.30 | 0.24 | 0.58 | 0.18 |
| laion text | key | 11+ | 0.12 | 0.39 | 0.33 | 0.67 | 0.12 |
| laion text | key | not first | 0.55 | 0.29 | 0.23 | 0.57 | 0.19 |
| laion text | p16 | first | 0.45 | 0.16 | 0.12 | 0.40 | 0.33 |
| laion text | p16 | 2-3 | 0.24 | 0.23 | 0.17 | 0.49 | 0.24 |
| laion text | p16 | 4-10 | 0.18 | 0.30 | 0.23 | 0.58 | 0.18 |
| laion text | p16 | 11+ | 0.12 | 0.42 | 0.35 | 0.70 | 0.11 |
| laion text | p16 | not first | 0.55 | 0.29 | 0.23 | 0.57 | 0.19 |
| laion text | qmetric | first | 0.45 | 0.22 | 0.18 | 0.45 | 0.29 |
| laion text | qmetric | 2-3 | 0.24 | 0.25 | 0.20 | 0.51 | 0.23 |
| laion text | qmetric | 4-10 | 0.18 | 0.30 | 0.24 | 0.57 | 0.18 |
| laion text | qmetric | 11+ | 0.12 | 0.38 | 0.30 | 0.65 | 0.12 |
| laion text | qmetric | not first | 0.55 | 0.30 | 0.24 | 0.56 | 0.19 |
| laion text | res | first | 0.45 | 0.17 | 0.13 | 0.41 | 0.32 |
| laion text | res | 2-3 | 0.24 | 0.23 | 0.18 | 0.51 | 0.23 |
| laion text | res | 4-10 | 0.18 | 0.30 | 0.24 | 0.58 | 0.18 |
| laion text | res | 11+ | 0.12 | 0.39 | 0.33 | 0.67 | 0.12 |
| laion text | res | not first | 0.55 | 0.29 | 0.24 | 0.57 | 0.19 |
| yahoo item | key | first | 0.56 | 0.10 | 0.07 | 0.28 | 0.46 |
| yahoo item | key | 2-3 | 0.24 | 0.19 | 0.14 | 0.44 | 0.28 |
| yahoo item | key | 4-10 | 0.13 | 0.32 | 0.26 | 0.61 | 0.16 |
| yahoo item | key | 11+ | 0.07 | 0.52 | 0.44 | 0.76 | 0.07 |
| yahoo item | key | not first | 0.44 | 0.28 | 0.22 | 0.54 | 0.21 |
| yahoo item | p16 | first | 0.56 | 0.07 | 0.05 | 0.23 | 0.53 |
| yahoo item | p16 | 2-3 | 0.24 | 0.16 | 0.12 | 0.36 | 0.37 |
| yahoo item | p16 | 4-10 | 0.13 | 0.27 | 0.22 | 0.53 | 0.22 |
| yahoo item | p16 | 11+ | 0.07 | 0.46 | 0.40 | 0.72 | 0.09 |
| yahoo item | p16 | not first | 0.44 | 0.24 | 0.19 | 0.46 | 0.28 |
| yahoo item | qmetric | first | 0.56 | 0.15 | 0.12 | 0.36 | 0.38 |
| yahoo item | qmetric | 2-3 | 0.24 | 0.23 | 0.19 | 0.49 | 0.25 |
| yahoo item | qmetric | 4-10 | 0.13 | 0.37 | 0.30 | 0.64 | 0.14 |
| yahoo item | qmetric | 11+ | 0.07 | 0.52 | 0.44 | 0.76 | 0.08 |
| yahoo item | qmetric | not first | 0.44 | 0.31 | 0.26 | 0.58 | 0.19 |
| yahoo item | res | first | 0.56 | 0.10 | 0.07 | 0.28 | 0.47 |
| yahoo item | res | 2-3 | 0.24 | 0.19 | 0.14 | 0.45 | 0.28 |
| yahoo item | res | 4-10 | 0.13 | 0.33 | 0.26 | 0.61 | 0.16 |
| yahoo item | res | 11+ | 0.07 | 0.52 | 0.45 | 0.76 | 0.06 |
| yahoo item | res | not first | 0.44 | 0.28 | 0.23 | 0.54 | 0.21 |

### T5. Spread of ln(scale) within a cluster (median over clusters) and 03's sd ratio

| queries | logsd_qmetric_median | logsd_key_median | logsd_p16_median | sdratio_outer_inner_median |
|---|---|---|---|---|
| glove item | 0.13 | 0.07 | 0.13 | 1.19 |
| laion image | 0.32 | 0.11 | 0.18 | 1.30 |
| laion text | 0.17 | 0.11 | 0.18 | 1.28 |
| yahoo item | 0.11 | 0.06 | 0.13 | 1.16 |

### T6. The order: rows over the normal-law order's rows at a fixed cluster count (parameters chosen on training queries, seed means)

| queries | order | 0.9 | 0.95 | 0.99 |
|---|---|---|---|---|
| glove item | clairvoyant | 0.22 | 0.13 | 0.06 |
| glove item | common | 1.00 | 1.00 | 1.00 |
| glove item | mix_key | 1.10 | 1.09 | 1.08 |
| glove item | mix_key_emp | 1.10 | 1.09 | 1.07 |
| glove item | mix_qmetric | 1.30 | 1.28 | 1.25 |
| glove item | mix_qmetric_emp | 1.30 | 1.26 | 1.22 |
| glove item | mupsi | 1.01 | 1.01 | 1.02 |
| glove item | mupsi_ac_key | 1.07 | 1.05 | 1.06 |
| glove item | mupsi_ac_qmetric | 1.06 | 1.07 | 1.06 |
| glove item | nonpar_fit | 0.91 | 0.93 | 0.99 |
| glove item | normal | 1.00 | 1.00 | 1.00 |
| glove item | oneprice:common | 0.72 | 0.64 | 0.59 |
| glove item | oneprice:mix_key | 0.81 | 0.71 | 0.66 |
| glove item | oneprice:mix_key_emp | 0.82 | 0.71 | 0.65 |
| glove item | oneprice:mix_qmetric | 1.01 | 0.87 | 0.80 |
| glove item | oneprice:mix_qmetric_emp | 1.00 | 0.86 | 0.78 |
| glove item | oneprice:nonpar_fit | 0.65 | 0.59 | 0.57 |
| glove item | oneprice:normal | 0.73 | 0.65 | 0.60 |
| glove item | oneprice:scale_fit | 0.73 | 0.65 | 0.63 |
| glove item | scale_fit | 1.03 | 1.06 | 1.09 |
| laion image | clairvoyant | 0.57 | 0.42 | 0.19 |
| laion image | common | 1.00 | 0.99 | 0.98 |
| laion image | mix_key | 1.05 | 1.07 | 1.10 |
| laion image | mix_key_emp | 1.09 | 1.11 | 1.15 |
| laion image | mix_qmetric | 1.45 | 1.64 | 1.81 |
| laion image | mix_qmetric_emp | 1.53 | 1.79 | 1.93 |
| laion image | mupsi | 1.01 | 1.00 | 0.99 |
| laion image | mupsi_ac_key | 1.04 | 1.03 | 1.05 |
| laion image | mupsi_ac_qmetric | 1.02 | 1.03 | 1.01 |
| laion image | nonpar_fit | 0.95 | 0.93 | 0.86 |
| laion image | normal | 1.00 | 1.00 | 1.00 |
| laion image | oneprice:common | 0.75 | 0.68 | 0.58 |
| laion image | oneprice:mix_key | 0.81 | 0.75 | 0.66 |
| laion image | oneprice:mix_key_emp | 0.90 | 0.81 | 0.71 |
| laion image | oneprice:mix_qmetric | 1.35 | 1.30 | 1.19 |
| laion image | oneprice:mix_qmetric_emp | 1.51 | 1.45 | 1.30 |
| laion image | oneprice:nonpar_fit | 0.72 | 0.63 | 0.54 |
| laion image | oneprice:normal | 0.76 | 0.69 | 0.60 |
| laion image | oneprice:scale_fit | 0.75 | 0.67 | 0.53 |
| laion image | scale_fit | 1.00 | 0.96 | 0.90 |
| laion text | clairvoyant | 0.34 | 0.23 | 0.10 |
| laion text | common | 1.01 | 1.00 | 1.01 |
| laion text | mix_key | 1.06 | 1.06 | 1.07 |
| laion text | mix_key_emp | 1.04 | 1.04 | 1.04 |
| laion text | mix_qmetric | 1.07 | 1.11 | 1.15 |
| laion text | mix_qmetric_emp | 1.06 | 1.09 | 1.11 |
| laion text | mupsi | 1.01 | 1.01 | 1.00 |
| laion text | mupsi_ac_key | 1.05 | 1.04 | 1.04 |
| laion text | mupsi_ac_qmetric | 1.07 | 1.07 | 1.06 |
| laion text | nonpar_fit | 0.98 | 1.00 | 0.97 |
| laion text | normal | 1.00 | 1.00 | 1.00 |
| laion text | oneprice:common | 0.82 | 0.81 | 0.80 |
| laion text | oneprice:mix_key | 0.87 | 0.85 | 0.84 |
| laion text | oneprice:mix_key_emp | 0.86 | 0.83 | 0.82 |
| laion text | oneprice:mix_qmetric | 0.88 | 0.89 | 0.90 |
| laion text | oneprice:mix_qmetric_emp | 0.88 | 0.87 | 0.86 |
| laion text | oneprice:nonpar_fit | 0.81 | 0.78 | 0.80 |
| laion text | oneprice:normal | 0.83 | 0.82 | 0.81 |
| laion text | oneprice:scale_fit | 0.80 | 0.77 | 0.79 |
| laion text | scale_fit | 0.98 | 0.97 | 0.97 |
| yahoo item | clairvoyant | 0.49 | 0.35 | 0.14 |
| yahoo item | common | 1.00 | 1.01 | 1.02 |
| yahoo item | mix_key | 1.01 | 1.01 | 1.00 |
| yahoo item | mix_key_emp | 1.00 | 1.01 | 1.01 |
| yahoo item | mix_qmetric | 1.01 | 1.01 | 1.01 |
| yahoo item | mix_qmetric_emp | 1.00 | 1.02 | 1.00 |
| yahoo item | mupsi | 1.00 | 1.00 | 1.01 |
| yahoo item | mupsi_ac_key | 1.01 | 1.00 | 1.03 |
| yahoo item | mupsi_ac_qmetric | 1.01 | 1.00 | 1.04 |
| yahoo item | nonpar_fit | 0.99 | 0.99 | 0.99 |
| yahoo item | normal | 1.00 | 1.00 | 1.00 |
| yahoo item | oneprice:common | 0.79 | 0.76 | 0.65 |
| yahoo item | oneprice:mix_key | 0.78 | 0.74 | 0.63 |
| yahoo item | oneprice:mix_key_emp | 0.80 | 0.76 | 0.65 |
| yahoo item | oneprice:mix_qmetric | 0.78 | 0.75 | 0.62 |
| yahoo item | oneprice:mix_qmetric_emp | 0.80 | 0.76 | 0.64 |
| yahoo item | oneprice:nonpar_fit | 0.79 | 0.74 | 0.63 |
| yahoo item | oneprice:normal | 0.78 | 0.73 | 0.64 |
| yahoo item | oneprice:scale_fit | 0.79 | 0.74 | 0.62 |
| yahoo item | scale_fit | 0.99 | 0.98 | 0.97 |

### T7. The stop: mean rows at equal mean recall (over the fixed count's; seed range)

| queries | name | 0.9 | 0.95 | 0.99 |
|---|---|---|---|---|
| glove item | each query >= r | 47.0k (0.90; 0.88–0.92) | 100.3k (0.87; 0.85–0.90) | 100.3k (0.30; 0.30–0.31) |
| glove item | expected unread: built_psi | 47.6k (0.91; 0.87–0.94) | 101.9k (0.89; 0.83–0.92) | 342.9k (1.04; 0.97–1.18) |
| glove item | expected unread: common | 114.7k (2.19; 2.11–2.28) | 245.0k (2.13; 2.02–2.32) | 580.9k (1.76; 1.76–1.78) |
| glove item | expected unread: mix_key | 95.8k (1.83; 1.77–1.86) | 185.2k (1.61; 1.55–1.72) | 464.6k (1.41; 1.35–1.50) |
| glove item | expected unread: mix_key_emp | 111.5k (2.13; 2.06–2.20) | 227.0k (1.98; 1.86–2.15) | 563.6k (1.71; 1.70–1.72) |
| glove item | expected unread: mix_qmetric | 132.3k (2.53; 2.43–2.60) | 250.0k (2.18; 2.09–2.32) | 529.7k (1.61; 1.57–1.67) |
| glove item | expected unread: mix_qmetric_emp | 132.0k (2.52; 2.41–2.59) | 251.7k (2.19; 2.10–2.34) | 545.8k (1.66; 1.64–1.69) |
| glove item | expected unread: nonpar_fit | 117.3k (2.24; 2.10–2.40) | 255.2k (2.22; 2.10–2.39) | 580.3k (1.76; 1.73–1.78) |
| glove item | expected unread: normal | 86.9k (1.66; 1.59–1.70) | 168.9k (1.47; 1.40–1.55) | 447.5k (1.36; 1.29–1.45) |
| glove item | expected unread: oracle_pairs | 40.4k (0.77; 0.76–0.79) | 62.5k (0.54; 0.53–0.56) | 92.7k (0.28; 0.28–0.29) |
| glove item | expected unread: scale_fit | 119.3k (2.28; 2.17–2.38) | 250.5k (2.18; 2.04–2.33) | 580.4k (1.76; 1.72–1.82) |
| glove item | expected unread: stopfit | 82.0k (1.57; 1.49–1.62) | 176.9k (1.54; 1.48–1.60) | 465.7k (1.41; 1.33–1.47) |
| glove item | fixed count | 52.4k (1.00; 1.00–1.00) | 115.0k (1.00; 1.00–1.00) | 329.4k (1.00; 1.00–1.00) |
| glove item | per-query oracle (LP) | 20.5k (0.39; 0.38–0.40) | 34.1k (0.30; 0.29–0.30) | 68.1k (0.21; 0.20–0.21) |
| laion image | each query >= r | 11.3k (1.07; 1.06–1.08) | 22.2k (1.11; 1.10–1.13) | 22.2k (0.33; 0.32–0.34) |
| laion image | expected unread: built_psi | 11.7k (1.10; 1.08–1.11) | 25.4k (1.27; 1.23–1.37) | 102.9k (1.53; 1.47–1.58) |
| laion image | expected unread: common | 23.2k (2.18; 2.11–2.24) | 47.3k (2.37; 2.29–2.43) | 152.8k (2.28; 2.23–2.30) |
| laion image | expected unread: mix_key | 20.6k (1.94; 1.91–1.96) | 38.9k (1.95; 1.92–1.98) | 132.5k (1.98; 1.92–2.03) |
| laion image | expected unread: mix_key_emp | 31.1k (2.93; 2.79–3.02) | 60.0k (3.01; 2.92–3.18) | 170.4k (2.54; 2.45–2.60) |
| laion image | expected unread: mix_qmetric | 131.2k (12.36; 12.31–12.44) | 131.2k (6.59; 6.35–6.80) | 200.7k (3.00; 2.85–3.11) |
| laion image | expected unread: mix_qmetric_emp | 230.3k (21.68; 21.36–21.91) | 230.3k (11.57; 11.01–11.91) | 232.1k (3.47; 3.38–3.65) |
| laion image | expected unread: nonpar_fit | 21.1k (1.99; 1.90–2.06) | 44.5k (2.23; 2.14–2.34) | 141.4k (2.11; 2.06–2.15) |
| laion image | expected unread: normal | 15.9k (1.50; 1.46–1.54) | 30.6k (1.53; 1.53–1.54) | 108.6k (1.62; 1.55–1.68) |
| laion image | expected unread: oracle_pairs | 8.2k (0.77; 0.76–0.78) | 11.9k (0.60; 0.58–0.62) | 20.1k (0.30; 0.29–0.31) |
| laion image | expected unread: scale_fit | 21.8k (2.05; 1.92–2.14) | 45.9k (2.31; 2.22–2.47) | 139.3k (2.08; 1.98–2.21) |
| laion image | expected unread: stopfit | 17.5k (1.65; 1.55–1.71) | 36.7k (1.84; 1.71–1.98) | 135.8k (2.03; 1.94–2.12) |
| laion image | fixed count | 10.6k (1.00; 1.00–1.00) | 19.9k (1.00; 1.00–1.00) | 67.1k (1.00; 1.00–1.00) |
| laion image | per-query oracle (LP) | 5.5k (0.52; 0.52–0.52) | 7.8k (0.39; 0.38–0.40) | 13.6k (0.20; 0.20–0.21) |
| laion text | each query >= r | 23.6k (0.89; 0.87–0.92) | 53.6k (1.04; 0.98–1.09) | 53.6k (0.36; 0.35–0.36) |
| laion text | expected unread: built_psi | 25.4k (0.96; 0.91–0.99) | 50.3k (0.98; 0.95–1.01) | 155.2k (1.03; 0.98–1.09) |
| laion text | expected unread: common | 33.7k (1.28; 1.24–1.31) | 63.2k (1.23; 1.17–1.26) | 175.3k (1.17; 1.11–1.23) |
| laion text | expected unread: mix_key | 30.3k (1.15; 1.11–1.17) | 57.7k (1.12; 1.09–1.15) | 164.9k (1.10; 1.04–1.17) |
| laion text | expected unread: mix_key_emp | 34.8k (1.32; 1.29–1.34) | 64.1k (1.25; 1.18–1.29) | 176.7k (1.18; 1.10–1.26) |
| laion text | expected unread: mix_qmetric | 34.5k (1.31; 1.28–1.33) | 62.9k (1.22; 1.17–1.25) | 176.0k (1.17; 1.10–1.26) |
| laion text | expected unread: mix_qmetric_emp | 39.6k (1.50; 1.46–1.55) | 70.5k (1.37; 1.31–1.40) | 182.2k (1.21; 1.16–1.27) |
| laion text | expected unread: nonpar_fit | 33.8k (1.28; 1.25–1.32) | 62.6k (1.22; 1.18–1.24) | 178.5k (1.19; 1.15–1.24) |
| laion text | expected unread: normal | 27.8k (1.05; 1.01–1.08) | 53.4k (1.04; 0.99–1.08) | 155.9k (1.04; 0.99–1.09) |
| laion text | expected unread: oracle_pairs | 20.5k (0.78; 0.75–0.80) | 32.9k (0.64; 0.61–0.66) | 49.5k (0.33; 0.32–0.34) |
| laion text | expected unread: scale_fit | 34.0k (1.29; 1.25–1.31) | 62.2k (1.21; 1.18–1.23) | 174.3k (1.16; 1.10–1.24) |
| laion text | expected unread: stopfit | 33.7k (1.28; 1.24–1.31) | 63.8k (1.24; 1.19–1.27) | 171.4k (1.14; 1.08–1.20) |
| laion text | fixed count | 26.4k (1.00; 1.00–1.00) | 51.4k (1.00; 1.00–1.00) | 150.4k (1.00; 1.00–1.00) |
| laion text | per-query oracle (LP) | 12.4k (0.47; 0.46–0.48) | 19.3k (0.38; 0.37–0.38) | 36.5k (0.24; 0.24–0.25) |
| yahoo item | each query >= r | 14.3k (1.06; 1.04–1.07) | 30.0k (1.14; 1.11–1.17) | 30.0k (0.31; 0.30–0.32) |
| yahoo item | expected unread: built_psi | 12.7k (0.94; 0.94–0.94) | 25.5k (0.97; 0.94–1.01) | 81.0k (0.85; 0.83–0.87) |
| yahoo item | expected unread: common | 19.4k (1.43; 1.37–1.49) | 36.7k (1.40; 1.36–1.44) | 104.6k (1.10; 1.07–1.12) |
| yahoo item | expected unread: mix_key | 13.8k (1.02; 0.99–1.03) | 26.7k (1.02; 0.99–1.04) | 84.0k (0.88; 0.88–0.89) |
| yahoo item | expected unread: mix_key_emp | 19.3k (1.43; 1.39–1.48) | 36.4k (1.39; 1.35–1.42) | 103.6k (1.09; 1.06–1.11) |
| yahoo item | expected unread: mix_qmetric | 14.3k (1.05; 1.02–1.09) | 27.1k (1.03; 1.01–1.05) | 85.9k (0.90; 0.88–0.93) |
| yahoo item | expected unread: mix_qmetric_emp | 19.5k (1.44; 1.40–1.50) | 37.2k (1.42; 1.38–1.46) | 105.9k (1.11; 1.07–1.14) |
| yahoo item | expected unread: nonpar_fit | 19.6k (1.45; 1.41–1.49) | 36.8k (1.40; 1.37–1.44) | 104.9k (1.10; 1.08–1.14) |
| yahoo item | expected unread: normal | 13.6k (1.01; 0.98–1.02) | 26.6k (1.01; 0.98–1.04) | 82.9k (0.87; 0.86–0.88) |
| yahoo item | expected unread: oracle_pairs | 11.2k (0.83; 0.81–0.85) | 17.8k (0.68; 0.66–0.70) | 27.5k (0.29; 0.28–0.30) |
| yahoo item | expected unread: scale_fit | 19.7k (1.45; 1.41–1.51) | 36.9k (1.41; 1.37–1.45) | 105.2k (1.11; 1.08–1.13) |
| yahoo item | expected unread: stopfit | 17.9k (1.32; 1.26–1.38) | 35.5k (1.35; 1.31–1.41) | 103.9k (1.09; 1.03–1.17) |
| yahoo item | fixed count | 13.5k (1.00; 1.00–1.00) | 26.3k (1.00; 1.00–1.00) | 95.2k (1.00; 1.00–1.00) |
| yahoo item | per-query oracle (LP) | 6.9k (0.51; 0.50–0.52) | 10.4k (0.40; 0.39–0.40) | 19.2k (0.20; 0.19–0.21) |

### T8. The stop with theta chosen on training queries: delivered mean recall and rows on test; share of test queries below r at the theta that gives mean recall r

| queries | law | recall | delivered | dl_rows | below |
|---|---|---|---|---|---|
| glove item | built_psi | 0.90 | 0.92 | 65.1k | 0.25 |
| glove item | built_psi | 0.95 | 0.95 | 103.5k | 0.27 |
| glove item | built_psi | 0.99 | 0.99 | 333.5k | 0.06 |
| glove item | common | 0.90 | 0.91 | 131.0k | 0.21 |
| glove item | common | 0.95 | 0.95 | 262.0k | 0.20 |
| glove item | common | 0.99 | 0.99 | 587.1k | 0.05 |
| glove item | mix_key | 0.90 | 0.91 | 103.6k | 0.21 |
| glove item | mix_key | 0.95 | 0.95 | 190.6k | 0.24 |
| glove item | mix_key | 0.99 | 0.99 | 448.4k | 0.06 |
| glove item | mix_key_emp | 0.90 | 0.91 | 127.4k | 0.21 |
| glove item | mix_key_emp | 0.95 | 0.95 | 242.6k | 0.21 |
| glove item | mix_key_emp | 0.99 | 0.99 | 567.7k | 0.05 |
| glove item | mix_qmetric | 0.90 | 0.91 | 148.8k | 0.21 |
| glove item | mix_qmetric | 0.95 | 0.96 | 267.9k | 0.20 |
| glove item | mix_qmetric | 0.99 | 0.99 | 527.9k | 0.05 |
| glove item | mix_qmetric_emp | 0.90 | 0.91 | 148.6k | 0.21 |
| glove item | mix_qmetric_emp | 0.95 | 0.95 | 263.2k | 0.21 |
| glove item | mix_qmetric_emp | 0.99 | 0.99 | 549.8k | 0.05 |
| glove item | nonpar_fit | 0.90 | 0.91 | 137.9k | 0.22 |
| glove item | nonpar_fit | 0.95 | 0.95 | 258.3k | 0.20 |
| glove item | nonpar_fit | 0.99 | 0.99 | 588.6k | 0.05 |
| glove item | normal | 0.90 | 0.91 | 94.3k | 0.23 |
| glove item | normal | 0.95 | 0.95 | 174.2k | 0.24 |
| glove item | normal | 0.99 | 0.99 | 428.7k | 0.06 |
| glove item | oracle_pairs | 0.90 | 0.94 | 51.5k | 0.00 |
| glove item | oracle_pairs | 0.95 | 1.00 | 100.0k | 0.00 |
| glove item | oracle_pairs | 0.99 | 1.00 | 100.0k | 0.00 |
| glove item | scale_fit | 0.90 | 0.91 | 136.8k | 0.21 |
| glove item | scale_fit | 0.95 | 0.95 | 260.6k | 0.21 |
| glove item | scale_fit | 0.99 | 0.99 | 578.5k | 0.05 |
| glove item | stopfit | 0.90 | 0.91 | 91.1k | 0.23 |
| glove item | stopfit | 0.95 | 0.95 | 187.8k | 0.24 |
| glove item | stopfit | 0.99 | 0.99 | 454.0k | 0.05 |
| laion image | built_psi | 0.90 | 0.91 | 13.7k | 0.21 |
| laion image | built_psi | 0.95 | 0.95 | 27.6k | 0.25 |
| laion image | built_psi | 0.99 | 0.99 | 118.9k | 0.05 |
| laion image | common | 0.90 | 0.91 | 24.8k | 0.23 |
| laion image | common | 0.95 | 0.96 | 52.8k | 0.23 |
| laion image | common | 0.99 | 0.99 | 159.6k | 0.06 |
| laion image | mix_key | 0.90 | 0.90 | 21.1k | 0.24 |
| laion image | mix_key | 0.95 | 0.96 | 42.9k | 0.24 |
| laion image | mix_key | 0.99 | 0.99 | 124.9k | 0.06 |
| laion image | mix_key_emp | 0.90 | 0.91 | 33.4k | 0.23 |
| laion image | mix_key_emp | 0.95 | 0.96 | 67.5k | 0.23 |
| laion image | mix_key_emp | 0.99 | 0.99 | 182.8k | 0.06 |
| laion image | mix_qmetric | 0.90 | 0.97 | 131.2k | 0.06 |
| laion image | mix_qmetric | 0.95 | 0.97 | 131.2k | 0.13 |
| laion image | mix_qmetric | 0.99 | 0.99 | 214.4k | 0.05 |
| laion image | mix_qmetric_emp | 0.90 | 0.99 | 230.3k | 0.02 |
| laion image | mix_qmetric_emp | 0.95 | 0.99 | 230.3k | 0.05 |
| laion image | mix_qmetric_emp | 0.99 | 0.99 | 255.8k | 0.04 |
| laion image | nonpar_fit | 0.90 | 0.91 | 22.7k | 0.23 |
| laion image | nonpar_fit | 0.95 | 0.95 | 44.8k | 0.23 |
| laion image | nonpar_fit | 0.99 | 0.99 | 155.5k | 0.06 |
| laion image | normal | 0.90 | 0.90 | 16.0k | 0.24 |
| laion image | normal | 0.95 | 0.95 | 30.7k | 0.25 |
| laion image | normal | 0.99 | 0.99 | 111.4k | 0.06 |
| laion image | oracle_pairs | 0.90 | 0.92 | 9.0k | 0.25 |
| laion image | oracle_pairs | 0.95 | 0.95 | 12.1k | 0.48 |
| laion image | oracle_pairs | 0.99 | 1.00 | 22.2k | 0.00 |
| laion image | scale_fit | 0.90 | 0.90 | 23.0k | 0.23 |
| laion image | scale_fit | 0.95 | 0.95 | 46.4k | 0.23 |
| laion image | scale_fit | 0.99 | 0.99 | 151.7k | 0.06 |
| laion image | stopfit | 0.90 | 0.90 | 17.8k | 0.23 |
| laion image | stopfit | 0.95 | 0.95 | 39.6k | 0.24 |
| laion image | stopfit | 0.99 | 0.99 | 132.8k | 0.06 |
| laion text | built_psi | 0.90 | 0.91 | 28.5k | 0.22 |
| laion text | built_psi | 0.95 | 0.96 | 59.2k | 0.29 |
| laion text | built_psi | 0.99 | 0.99 | 179.3k | 0.07 |
| laion text | common | 0.90 | 0.91 | 36.9k | 0.22 |
| laion text | common | 0.95 | 0.95 | 66.6k | 0.29 |
| laion text | common | 0.99 | 0.99 | 185.4k | 0.07 |
| laion text | mix_key | 0.90 | 0.91 | 33.0k | 0.24 |
| laion text | mix_key | 0.95 | 0.96 | 62.6k | 0.29 |
| laion text | mix_key | 0.99 | 0.99 | 173.1k | 0.08 |
| laion text | mix_key_emp | 0.90 | 0.91 | 38.9k | 0.23 |
| laion text | mix_key_emp | 0.95 | 0.96 | 69.3k | 0.28 |
| laion text | mix_key_emp | 0.99 | 0.99 | 181.0k | 0.07 |
| laion text | mix_qmetric | 0.90 | 0.90 | 35.8k | 0.24 |
| laion text | mix_qmetric | 0.95 | 0.96 | 70.9k | 0.28 |
| laion text | mix_qmetric | 0.99 | 0.99 | 186.6k | 0.07 |
| laion text | mix_qmetric_emp | 0.90 | 0.92 | 45.8k | 0.22 |
| laion text | mix_qmetric_emp | 0.95 | 0.96 | 82.9k | 0.28 |
| laion text | mix_qmetric_emp | 0.99 | 0.99 | 194.5k | 0.07 |
| laion text | nonpar_fit | 0.90 | 0.91 | 36.0k | 0.23 |
| laion text | nonpar_fit | 0.95 | 0.96 | 73.6k | 0.29 |
| laion text | nonpar_fit | 0.99 | 0.99 | 188.0k | 0.07 |
| laion text | normal | 0.90 | 0.91 | 29.5k | 0.24 |
| laion text | normal | 0.95 | 0.96 | 58.9k | 0.30 |
| laion text | normal | 0.99 | 0.99 | 165.6k | 0.08 |
| laion text | oracle_pairs | 0.90 | 0.93 | 25.4k | 0.00 |
| laion text | oracle_pairs | 0.95 | 1.00 | 53.6k | 0.00 |
| laion text | oracle_pairs | 0.99 | 1.00 | 53.6k | 0.00 |
| laion text | scale_fit | 0.90 | 0.91 | 37.1k | 0.23 |
| laion text | scale_fit | 0.95 | 0.96 | 72.3k | 0.30 |
| laion text | scale_fit | 0.99 | 0.99 | 187.9k | 0.08 |
| laion text | stopfit | 0.90 | 0.91 | 37.9k | 0.23 |
| laion text | stopfit | 0.95 | 0.95 | 68.2k | 0.28 |
| laion text | stopfit | 0.99 | 0.99 | 178.5k | 0.07 |
| yahoo item | built_psi | 0.90 | 0.90 | 13.2k | 0.24 |
| yahoo item | built_psi | 0.95 | 0.96 | 28.7k | 0.28 |
| yahoo item | built_psi | 0.99 | 0.99 | 99.8k | 0.07 |
| yahoo item | common | 0.90 | 0.91 | 20.9k | 0.24 |
| yahoo item | common | 0.95 | 0.96 | 40.9k | 0.26 |
| yahoo item | common | 0.99 | 0.99 | 110.6k | 0.07 |
| yahoo item | mix_key | 0.90 | 0.90 | 13.9k | 0.25 |
| yahoo item | mix_key | 0.95 | 0.95 | 28.3k | 0.29 |
| yahoo item | mix_key | 0.99 | 0.99 | 96.7k | 0.08 |
| yahoo item | mix_key_emp | 0.90 | 0.91 | 21.4k | 0.24 |
| yahoo item | mix_key_emp | 0.95 | 0.96 | 41.5k | 0.27 |
| yahoo item | mix_key_emp | 0.99 | 0.99 | 111.0k | 0.07 |
| yahoo item | mix_qmetric | 0.90 | 0.90 | 14.5k | 0.25 |
| yahoo item | mix_qmetric | 0.95 | 0.95 | 29.2k | 0.29 |
| yahoo item | mix_qmetric | 0.99 | 0.99 | 98.8k | 0.08 |
| yahoo item | mix_qmetric_emp | 0.90 | 0.91 | 21.9k | 0.25 |
| yahoo item | mix_qmetric_emp | 0.95 | 0.96 | 43.9k | 0.26 |
| yahoo item | mix_qmetric_emp | 0.99 | 0.99 | 113.1k | 0.07 |
| yahoo item | nonpar_fit | 0.90 | 0.91 | 20.9k | 0.24 |
| yahoo item | nonpar_fit | 0.95 | 0.96 | 40.9k | 0.26 |
| yahoo item | nonpar_fit | 0.99 | 0.99 | 110.5k | 0.07 |
| yahoo item | normal | 0.90 | 0.90 | 13.8k | 0.25 |
| yahoo item | normal | 0.95 | 0.95 | 27.7k | 0.29 |
| yahoo item | normal | 0.99 | 0.99 | 94.3k | 0.08 |
| yahoo item | oracle_pairs | 0.90 | 0.89 | 10.4k | 0.00 |
| yahoo item | oracle_pairs | 0.95 | 1.00 | 30.0k | 0.00 |
| yahoo item | oracle_pairs | 0.99 | 1.00 | 30.0k | 0.00 |
| yahoo item | scale_fit | 0.90 | 0.91 | 21.0k | 0.24 |
| yahoo item | scale_fit | 0.95 | 0.96 | 41.1k | 0.26 |
| yahoo item | scale_fit | 0.99 | 0.99 | 111.3k | 0.07 |
| yahoo item | stopfit | 0.90 | 0.91 | 19.2k | 0.24 |
| yahoo item | stopfit | 0.95 | 0.96 | 41.7k | 0.27 |
| yahoo item | stopfit | 0.99 | 0.99 | 109.4k | 0.07 |

### T9. Calibration and dependence by decile of the prediction (pairs of query and step with 0.01 ≤ M̂ ≤ 10)

| queries | law | decile | pred | real_rows_above | real_unread_nb | dispersion | p_zero | poisson_p_zero |
|---|---|---|---|---|---|---|---|---|
| glove item | common | 1.00 | 0.02 | 0.01 | 0.01 | 1.33 | 0.99 | 0.98 |
| glove item | common | 3.00 | 0.15 | 0.01 | 0.01 | 2.26 | 0.99 | 0.86 |
| glove item | common | 5.00 | 0.44 | 0.02 | 0.02 | 1.51 | 0.98 | 0.65 |
| glove item | common | 7.00 | 1.05 | 0.06 | 0.05 | 1.58 | 0.96 | 0.35 |
| glove item | common | 9.00 | 2.82 | 0.23 | 0.21 | 1.46 | 0.84 | 0.07 |
| glove item | common | 10.00 | 5.89 | 0.90 | 0.74 | 1.43 | 0.53 | 0.01 |
| glove item | mix_key | 1.00 | 0.02 | 0.02 | 0.01 | 1.45 | 0.99 | 0.98 |
| glove item | mix_key | 3.00 | 0.07 | 0.02 | 0.02 | 1.50 | 0.98 | 0.93 |
| glove item | mix_key | 5.00 | 0.25 | 0.04 | 0.04 | 1.55 | 0.97 | 0.78 |
| glove item | mix_key | 7.00 | 0.82 | 0.09 | 0.08 | 1.46 | 0.93 | 0.45 |
| glove item | mix_key | 9.00 | 2.98 | 0.26 | 0.23 | 1.46 | 0.82 | 0.06 |
| glove item | mix_key | 10.00 | 6.52 | 0.59 | 0.51 | 1.41 | 0.64 | 0.00 |
| glove item | mix_key_emp | 1.00 | 0.03 | 0.00 | 0.00 | 1.02 | 1.00 | 0.97 |
| glove item | mix_key_emp | 3.00 | 0.25 | 0.00 | 0.00 | 2.50 | 1.00 | 0.78 |
| glove item | mix_key_emp | 5.00 | 0.71 | 0.02 | 0.02 | 1.58 | 0.99 | 0.49 |
| glove item | mix_key_emp | 7.00 | 1.64 | 0.04 | 0.04 | 1.57 | 0.97 | 0.20 |
| glove item | mix_key_emp | 9.00 | 4.07 | 0.12 | 0.11 | 1.52 | 0.91 | 0.02 |
| glove item | mix_key_emp | 10.00 | 7.24 | 0.27 | 0.24 | 1.47 | 0.81 | 0.00 |
| glove item | mix_qmetric | 1.00 | 0.03 | 0.00 | 0.00 | 1.22 | 1.00 | 0.98 |
| glove item | mix_qmetric | 3.00 | 0.22 | 0.01 | 0.01 | 1.68 | 1.00 | 0.81 |
| glove item | mix_qmetric | 5.00 | 0.82 | 0.02 | 0.02 | 1.61 | 0.99 | 0.44 |
| glove item | mix_qmetric | 7.00 | 2.17 | 0.03 | 0.03 | 1.67 | 0.98 | 0.12 |
| glove item | mix_qmetric | 9.00 | 5.16 | 0.06 | 0.05 | 1.65 | 0.96 | 0.01 |
| glove item | mix_qmetric | 10.00 | 8.03 | 0.09 | 0.09 | 1.63 | 0.93 | 0.00 |
| glove item | mix_qmetric_emp | 1.00 | 0.03 | 0.00 | 0.00 | 1.00 | 1.00 | 0.97 |
| glove item | mix_qmetric_emp | 3.00 | 0.24 | 0.00 | 0.00 | 2.25 | 1.00 | 0.79 |
| glove item | mix_qmetric_emp | 5.00 | 0.82 | 0.01 | 0.01 | 1.63 | 0.99 | 0.44 |
| glove item | mix_qmetric_emp | 7.00 | 2.09 | 0.03 | 0.03 | 1.61 | 0.98 | 0.13 |
| glove item | mix_qmetric_emp | 9.00 | 4.98 | 0.06 | 0.05 | 1.60 | 0.96 | 0.01 |
| glove item | mix_qmetric_emp | 10.00 | 7.92 | 0.10 | 0.09 | 1.64 | 0.93 | 0.00 |
| glove item | nonpar_fit | 1.00 | 0.03 | 0.01 | 0.01 | 1.29 | 0.99 | 0.97 |
| glove item | nonpar_fit | 3.00 | 0.18 | 0.01 | 0.01 | 2.22 | 0.99 | 0.84 |
| glove item | nonpar_fit | 5.00 | 0.50 | 0.02 | 0.02 | 1.58 | 0.98 | 0.61 |
| glove item | nonpar_fit | 7.00 | 1.16 | 0.05 | 0.05 | 1.59 | 0.96 | 0.32 |
| glove item | nonpar_fit | 9.00 | 2.88 | 0.23 | 0.21 | 1.47 | 0.84 | 0.06 |
| glove item | nonpar_fit | 10.00 | 5.85 | 0.94 | 0.78 | 1.42 | 0.51 | 0.01 |
| glove item | normal | 1.00 | 0.01 | 0.02 | 0.02 | 1.36 | 0.98 | 0.99 |
| glove item | normal | 3.00 | 0.05 | 0.03 | 0.03 | 1.55 | 0.98 | 0.95 |
| glove item | normal | 5.00 | 0.17 | 0.05 | 0.05 | 1.46 | 0.96 | 0.84 |
| glove item | normal | 7.00 | 0.58 | 0.13 | 0.12 | 1.38 | 0.90 | 0.56 |
| glove item | normal | 9.00 | 2.33 | 0.42 | 0.37 | 1.39 | 0.72 | 0.11 |
| glove item | normal | 10.00 | 5.88 | 1.04 | 0.86 | 1.34 | 0.46 | 0.01 |
| glove item | oracle_pairs | 1.00 | – | – | – | – | – | – |
| glove item | oracle_pairs | 3.00 | – | – | – | – | – | – |
| glove item | oracle_pairs | 5.00 | – | – | – | – | – | – |
| glove item | oracle_pairs | 7.00 | – | – | – | – | – | – |
| glove item | oracle_pairs | 9.00 | 3.37 | 3.37 | 2.64 | 0.19 | 0.00 | 0.04 |
| glove item | oracle_pairs | 10.00 | 6.70 | 6.70 | 3.99 | 0.32 | 0.00 | 0.00 |
| glove item | scale_fit | 1.00 | 0.03 | 0.01 | 0.00 | 1.04 | 1.00 | 0.97 |
| glove item | scale_fit | 3.00 | 0.21 | 0.01 | 0.01 | 2.22 | 1.00 | 0.81 |
| glove item | scale_fit | 5.00 | 0.61 | 0.02 | 0.02 | 1.54 | 0.98 | 0.54 |
| glove item | scale_fit | 7.00 | 1.38 | 0.05 | 0.04 | 1.62 | 0.97 | 0.26 |
| glove item | scale_fit | 9.00 | 3.33 | 0.21 | 0.19 | 1.45 | 0.85 | 0.04 |
| glove item | scale_fit | 10.00 | 6.36 | 0.79 | 0.67 | 1.39 | 0.56 | 0.00 |
| glove item | stopfit | 1.00 | 0.01 | 0.01 | 0.01 | 1.40 | 0.99 | 0.99 |
| glove item | stopfit | 3.00 | 0.02 | 0.03 | 0.03 | 1.40 | 0.98 | 0.98 |
| glove item | stopfit | 5.00 | 0.05 | 0.05 | 0.04 | 1.50 | 0.96 | 0.95 |
| glove item | stopfit | 7.00 | 0.16 | 0.12 | 0.11 | 1.45 | 0.91 | 0.85 |
| glove item | stopfit | 9.00 | 0.63 | 0.52 | 0.46 | 1.35 | 0.66 | 0.54 |
| glove item | stopfit | 10.00 | 2.84 | 2.57 | 1.71 | 1.56 | 0.26 | 0.15 |
| laion image | common | 1.00 | 0.01 | 0.00 | 0.00 | 0.33 | 1.00 | 0.99 |
| laion image | common | 3.00 | 0.03 | 0.00 | 0.00 | 0.74 | 1.00 | 0.97 |
| laion image | common | 5.00 | 0.06 | 0.00 | 0.00 | 1.17 | 1.00 | 0.94 |
| laion image | common | 7.00 | 0.15 | 0.01 | 0.01 | 1.25 | 0.99 | 0.86 |
| laion image | common | 9.00 | 0.57 | 0.05 | 0.04 | 1.66 | 0.97 | 0.57 |
| laion image | common | 10.00 | 2.61 | 0.41 | 0.30 | 2.75 | 0.85 | 0.17 |
| laion image | mix_key | 1.00 | 0.01 | 0.01 | 0.01 | 1.28 | 0.99 | 0.99 |
| laion image | mix_key | 3.00 | 0.03 | 0.02 | 0.01 | 1.39 | 0.99 | 0.97 |
| laion image | mix_key | 5.00 | 0.08 | 0.03 | 0.03 | 1.36 | 0.98 | 0.92 |
| laion image | mix_key | 7.00 | 0.25 | 0.04 | 0.04 | 1.57 | 0.97 | 0.78 |
| laion image | mix_key | 9.00 | 1.18 | 0.17 | 0.14 | 2.18 | 0.91 | 0.32 |
| laion image | mix_key | 10.00 | 4.36 | 0.57 | 0.43 | 2.58 | 0.79 | 0.04 |
| laion image | mix_key_emp | 1.00 | 0.02 | 0.00 | 0.00 | 0.00 | 1.00 | 0.98 |
| laion image | mix_key_emp | 3.00 | 0.08 | 0.00 | 0.00 | 0.33 | 1.00 | 0.92 |
| laion image | mix_key_emp | 5.00 | 0.25 | 0.00 | 0.00 | 1.17 | 1.00 | 0.78 |
| laion image | mix_key_emp | 7.00 | 0.73 | 0.00 | 0.00 | 1.29 | 1.00 | 0.48 |
| laion image | mix_key_emp | 9.00 | 2.54 | 0.02 | 0.02 | 1.57 | 0.99 | 0.09 |
| laion image | mix_key_emp | 10.00 | 6.05 | 0.05 | 0.04 | 1.69 | 0.97 | 0.01 |
| laion image | mix_qmetric | 1.00 | 0.03 | 0.00 | 0.00 | 0.00 | 1.00 | 0.97 |
| laion image | mix_qmetric | 3.00 | 0.20 | 0.00 | 0.00 | 0.33 | 1.00 | 0.82 |
| laion image | mix_qmetric | 5.00 | 0.70 | 0.00 | 0.00 | 0.67 | 1.00 | 0.50 |
| laion image | mix_qmetric | 7.00 | 1.94 | 0.00 | 0.00 | 2.31 | 1.00 | 0.15 |
| laion image | mix_qmetric | 9.00 | 4.93 | 0.00 | 0.00 | 1.28 | 1.00 | 0.01 |
| laion image | mix_qmetric | 10.00 | 7.92 | 0.01 | 0.01 | 1.35 | 0.99 | 0.00 |
| laion image | mix_qmetric_emp | 1.00 | 0.12 | 0.00 | 0.00 | 0.00 | 1.00 | 0.89 |
| laion image | mix_qmetric_emp | 3.00 | 0.74 | 0.00 | 0.00 | 0.00 | 1.00 | 0.48 |
| laion image | mix_qmetric_emp | 5.00 | 1.84 | 0.00 | 0.00 | 0.33 | 1.00 | 0.16 |
| laion image | mix_qmetric_emp | 7.00 | 3.65 | 0.00 | 0.00 | 0.67 | 1.00 | 0.03 |
| laion image | mix_qmetric_emp | 9.00 | 6.60 | 0.00 | 0.00 | 1.90 | 1.00 | 0.00 |
| laion image | mix_qmetric_emp | 10.00 | 8.74 | 0.00 | 0.00 | 2.05 | 1.00 | 0.00 |
| laion image | nonpar_fit | 1.00 | 0.01 | 0.00 | 0.00 | 0.33 | 1.00 | 0.99 |
| laion image | nonpar_fit | 3.00 | 0.03 | 0.00 | 0.00 | 0.99 | 1.00 | 0.97 |
| laion image | nonpar_fit | 5.00 | 0.07 | 0.00 | 0.00 | 1.25 | 1.00 | 0.93 |
| laion image | nonpar_fit | 7.00 | 0.15 | 0.01 | 0.01 | 1.29 | 0.99 | 0.86 |
| laion image | nonpar_fit | 9.00 | 0.56 | 0.05 | 0.04 | 1.66 | 0.97 | 0.58 |
| laion image | nonpar_fit | 10.00 | 2.55 | 0.40 | 0.30 | 2.63 | 0.84 | 0.18 |
| laion image | normal | 1.00 | 0.01 | 0.03 | 0.03 | 1.32 | 0.98 | 0.99 |
| laion image | normal | 3.00 | 0.03 | 0.04 | 0.04 | 1.38 | 0.97 | 0.97 |
| laion image | normal | 5.00 | 0.06 | 0.05 | 0.05 | 1.38 | 0.96 | 0.94 |
| laion image | normal | 7.00 | 0.18 | 0.13 | 0.11 | 1.86 | 0.92 | 0.84 |
| laion image | normal | 9.00 | 0.86 | 0.40 | 0.33 | 2.18 | 0.81 | 0.44 |
| laion image | normal | 10.00 | 3.78 | 1.35 | 0.92 | 2.68 | 0.61 | 0.07 |
| laion image | oracle_pairs | 1.00 | – | – | – | – | – | – |
| laion image | oracle_pairs | 3.00 | – | – | – | – | – | – |
| laion image | oracle_pairs | 5.00 | – | – | – | – | – | – |
| laion image | oracle_pairs | 7.00 | – | – | – | – | – | – |
| laion image | oracle_pairs | 9.00 | 3.37 | 3.37 | 2.70 | 0.18 | 0.00 | 0.04 |
| laion image | oracle_pairs | 10.00 | 6.81 | 6.81 | 4.40 | 0.36 | 0.00 | 0.00 |
| laion image | scale_fit | 1.00 | 0.01 | 0.00 | 0.00 | 0.33 | 1.00 | 0.99 |
| laion image | scale_fit | 3.00 | 0.03 | 0.00 | 0.00 | 0.67 | 1.00 | 0.97 |
| laion image | scale_fit | 5.00 | 0.06 | 0.00 | 0.00 | 0.84 | 1.00 | 0.94 |
| laion image | scale_fit | 7.00 | 0.15 | 0.01 | 0.01 | 1.21 | 0.99 | 0.86 |
| laion image | scale_fit | 9.00 | 0.57 | 0.04 | 0.04 | 1.65 | 0.97 | 0.57 |
| laion image | scale_fit | 10.00 | 2.55 | 0.39 | 0.29 | 2.61 | 0.85 | 0.18 |
| laion image | stopfit | 1.00 | 0.01 | 0.00 | 0.00 | 1.20 | 1.00 | 0.99 |
| laion image | stopfit | 3.00 | 0.02 | 0.01 | 0.01 | 1.13 | 0.99 | 0.98 |
| laion image | stopfit | 5.00 | 0.02 | 0.02 | 0.02 | 1.31 | 0.99 | 0.98 |
| laion image | stopfit | 7.00 | 0.05 | 0.04 | 0.03 | 1.49 | 0.97 | 0.95 |
| laion image | stopfit | 9.00 | 0.18 | 0.15 | 0.13 | 2.10 | 0.92 | 0.84 |
| laion image | stopfit | 10.00 | 1.30 | 1.30 | 0.81 | 3.08 | 0.67 | 0.45 |
| laion text | common | 1.00 | 0.01 | 0.00 | 0.00 | 1.00 | 1.00 | 0.99 |
| laion text | common | 3.00 | 0.03 | 0.01 | 0.01 | 0.99 | 0.99 | 0.97 |
| laion text | common | 5.00 | 0.07 | 0.01 | 0.01 | 1.13 | 0.99 | 0.93 |
| laion text | common | 7.00 | 0.18 | 0.04 | 0.04 | 1.22 | 0.96 | 0.84 |
| laion text | common | 9.00 | 0.65 | 0.22 | 0.20 | 1.46 | 0.85 | 0.53 |
| laion text | common | 10.00 | 2.85 | 1.11 | 0.84 | 1.93 | 0.55 | 0.14 |
| laion text | mix_key | 1.00 | 0.01 | 0.10 | 0.09 | 1.36 | 0.92 | 0.99 |
| laion text | mix_key | 3.00 | 0.02 | 0.16 | 0.15 | 1.40 | 0.88 | 0.98 |
| laion text | mix_key | 5.00 | 0.05 | 0.25 | 0.23 | 1.42 | 0.83 | 0.95 |
| laion text | mix_key | 7.00 | 0.15 | 0.48 | 0.42 | 1.56 | 0.72 | 0.86 |
| laion text | mix_key | 9.00 | 0.71 | 1.28 | 0.99 | 1.68 | 0.47 | 0.50 |
| laion text | mix_key | 10.00 | 3.33 | 3.73 | 2.21 | 1.81 | 0.22 | 0.11 |
| laion text | mix_key_emp | 1.00 | 0.01 | 0.00 | 0.00 | 1.00 | 1.00 | 0.99 |
| laion text | mix_key_emp | 3.00 | 0.03 | 0.00 | 0.00 | 1.00 | 1.00 | 0.97 |
| laion text | mix_key_emp | 5.00 | 0.09 | 0.01 | 0.01 | 1.11 | 0.99 | 0.91 |
| laion text | mix_key_emp | 7.00 | 0.25 | 0.04 | 0.03 | 1.25 | 0.97 | 0.78 |
| laion text | mix_key_emp | 9.00 | 1.03 | 0.18 | 0.17 | 1.44 | 0.87 | 0.37 |
| laion text | mix_key_emp | 10.00 | 3.86 | 0.76 | 0.61 | 1.81 | 0.64 | 0.06 |
| laion text | mix_qmetric | 1.00 | 0.01 | 0.01 | 0.01 | 1.13 | 0.99 | 0.99 |
| laion text | mix_qmetric | 3.00 | 0.03 | 0.01 | 0.01 | 1.16 | 0.99 | 0.97 |
| laion text | mix_qmetric | 5.00 | 0.08 | 0.03 | 0.03 | 1.20 | 0.97 | 0.93 |
| laion text | mix_qmetric | 7.00 | 0.22 | 0.09 | 0.08 | 1.29 | 0.93 | 0.80 |
| laion text | mix_qmetric | 9.00 | 0.95 | 0.33 | 0.30 | 1.55 | 0.79 | 0.40 |
| laion text | mix_qmetric | 10.00 | 3.72 | 1.26 | 0.95 | 1.87 | 0.51 | 0.07 |
| laion text | mix_qmetric_emp | 1.00 | 0.02 | 0.00 | 0.00 | 0.67 | 1.00 | 0.98 |
| laion text | mix_qmetric_emp | 3.00 | 0.09 | 0.00 | 0.00 | 1.00 | 1.00 | 0.92 |
| laion text | mix_qmetric_emp | 5.00 | 0.26 | 0.00 | 0.00 | 1.00 | 1.00 | 0.77 |
| laion text | mix_qmetric_emp | 7.00 | 0.74 | 0.01 | 0.01 | 1.18 | 0.99 | 0.48 |
| laion text | mix_qmetric_emp | 9.00 | 2.41 | 0.08 | 0.08 | 1.31 | 0.93 | 0.10 |
| laion text | mix_qmetric_emp | 10.00 | 5.75 | 0.29 | 0.26 | 1.61 | 0.82 | 0.01 |
| laion text | nonpar_fit | 1.00 | 0.01 | 0.00 | 0.00 | 1.00 | 1.00 | 0.99 |
| laion text | nonpar_fit | 3.00 | 0.03 | 0.00 | 0.00 | 1.00 | 1.00 | 0.97 |
| laion text | nonpar_fit | 5.00 | 0.07 | 0.01 | 0.01 | 1.09 | 0.99 | 0.93 |
| laion text | nonpar_fit | 7.00 | 0.18 | 0.04 | 0.04 | 1.26 | 0.97 | 0.84 |
| laion text | nonpar_fit | 9.00 | 0.62 | 0.20 | 0.18 | 1.41 | 0.86 | 0.55 |
| laion text | nonpar_fit | 10.00 | 2.71 | 1.08 | 0.82 | 1.94 | 0.56 | 0.16 |
| laion text | normal | 1.00 | 0.01 | 0.41 | 0.37 | 1.44 | 0.74 | 0.99 |
| laion text | normal | 3.00 | 0.02 | 0.58 | 0.51 | 1.50 | 0.66 | 0.98 |
| laion text | normal | 5.00 | 0.05 | 0.82 | 0.70 | 1.57 | 0.57 | 0.95 |
| laion text | normal | 7.00 | 0.16 | 1.42 | 1.10 | 1.53 | 0.41 | 0.85 |
| laion text | normal | 9.00 | 0.78 | 3.16 | 2.07 | 1.57 | 0.21 | 0.47 |
| laion text | normal | 10.00 | 3.62 | 7.82 | 3.66 | 1.46 | 0.09 | 0.09 |
| laion text | oracle_pairs | 1.00 | – | – | – | – | – | – |
| laion text | oracle_pairs | 3.00 | – | – | – | – | – | – |
| laion text | oracle_pairs | 5.00 | – | – | – | – | – | – |
| laion text | oracle_pairs | 7.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.37 |
| laion text | oracle_pairs | 9.00 | 3.24 | 3.24 | 2.59 | 0.18 | 0.00 | 0.04 |
| laion text | oracle_pairs | 10.00 | 6.42 | 6.42 | 3.96 | 0.31 | 0.00 | 0.00 |
| laion text | scale_fit | 1.00 | 0.01 | 0.00 | 0.00 | 1.00 | 1.00 | 0.99 |
| laion text | scale_fit | 3.00 | 0.03 | 0.01 | 0.00 | 1.00 | 1.00 | 0.97 |
| laion text | scale_fit | 5.00 | 0.07 | 0.01 | 0.01 | 1.11 | 0.99 | 0.94 |
| laion text | scale_fit | 7.00 | 0.17 | 0.04 | 0.04 | 1.21 | 0.96 | 0.85 |
| laion text | scale_fit | 9.00 | 0.62 | 0.21 | 0.19 | 1.44 | 0.85 | 0.54 |
| laion text | scale_fit | 10.00 | 2.76 | 1.12 | 0.85 | 1.93 | 0.55 | 0.15 |
| laion text | stopfit | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| laion text | stopfit | 3.00 | 0.02 | 0.01 | 0.01 | 1.13 | 0.99 | 0.98 |
| laion text | stopfit | 5.00 | 0.05 | 0.03 | 0.03 | 1.22 | 0.97 | 0.95 |
| laion text | stopfit | 7.00 | 0.13 | 0.09 | 0.08 | 1.28 | 0.93 | 0.88 |
| laion text | stopfit | 9.00 | 0.49 | 0.35 | 0.31 | 1.54 | 0.78 | 0.62 |
| laion text | stopfit | 10.00 | 2.27 | 1.87 | 1.26 | 2.07 | 0.43 | 0.22 |
| yahoo item | common | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| yahoo item | common | 3.00 | 0.03 | 0.01 | 0.01 | 1.00 | 0.99 | 0.97 |
| yahoo item | common | 5.00 | 0.09 | 0.03 | 0.03 | 1.25 | 0.98 | 0.92 |
| yahoo item | common | 7.00 | 0.26 | 0.07 | 0.06 | 1.40 | 0.95 | 0.77 |
| yahoo item | common | 9.00 | 1.11 | 0.24 | 0.21 | 1.67 | 0.85 | 0.34 |
| yahoo item | common | 10.00 | 3.97 | 0.98 | 0.76 | 1.88 | 0.59 | 0.06 |
| yahoo item | mix_key | 1.00 | 0.01 | 0.91 | 0.74 | 1.68 | 0.58 | 0.99 |
| yahoo item | mix_key | 3.00 | 0.02 | 1.17 | 0.93 | 1.75 | 0.51 | 0.98 |
| yahoo item | mix_key | 5.00 | 0.06 | 1.58 | 1.18 | 1.60 | 0.40 | 0.94 |
| yahoo item | mix_key | 7.00 | 0.17 | 2.60 | 1.77 | 1.75 | 0.30 | 0.84 |
| yahoo item | mix_key | 9.00 | 0.90 | 5.63 | 3.04 | 1.55 | 0.12 | 0.42 |
| yahoo item | mix_key | 10.00 | 3.84 | 11.94 | 4.69 | 1.26 | 0.04 | 0.07 |
| yahoo item | mix_key_emp | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| yahoo item | mix_key_emp | 3.00 | 0.03 | 0.01 | 0.01 | 1.00 | 0.99 | 0.97 |
| yahoo item | mix_key_emp | 5.00 | 0.08 | 0.03 | 0.02 | 1.24 | 0.98 | 0.92 |
| yahoo item | mix_key_emp | 7.00 | 0.26 | 0.06 | 0.06 | 1.36 | 0.95 | 0.77 |
| yahoo item | mix_key_emp | 9.00 | 1.13 | 0.23 | 0.20 | 1.64 | 0.86 | 0.34 |
| yahoo item | mix_key_emp | 10.00 | 4.04 | 0.92 | 0.72 | 1.87 | 0.60 | 0.05 |
| yahoo item | mix_qmetric | 1.00 | 0.01 | 0.50 | 0.43 | 1.57 | 0.72 | 0.99 |
| yahoo item | mix_qmetric | 3.00 | 0.02 | 0.66 | 0.55 | 1.73 | 0.66 | 0.98 |
| yahoo item | mix_qmetric | 5.00 | 0.06 | 0.98 | 0.80 | 1.66 | 0.55 | 0.95 |
| yahoo item | mix_qmetric | 7.00 | 0.16 | 1.59 | 1.20 | 1.65 | 0.41 | 0.86 |
| yahoo item | mix_qmetric | 9.00 | 0.78 | 3.66 | 2.29 | 1.64 | 0.20 | 0.47 |
| yahoo item | mix_qmetric | 10.00 | 3.56 | 8.99 | 3.98 | 1.44 | 0.06 | 0.09 |
| yahoo item | mix_qmetric_emp | 1.00 | 0.01 | 0.00 | 0.00 | 1.00 | 1.00 | 0.99 |
| yahoo item | mix_qmetric_emp | 3.00 | 0.03 | 0.01 | 0.01 | 1.00 | 0.99 | 0.97 |
| yahoo item | mix_qmetric_emp | 5.00 | 0.08 | 0.02 | 0.02 | 1.16 | 0.98 | 0.92 |
| yahoo item | mix_qmetric_emp | 7.00 | 0.26 | 0.05 | 0.05 | 1.32 | 0.96 | 0.77 |
| yahoo item | mix_qmetric_emp | 9.00 | 1.11 | 0.20 | 0.18 | 1.63 | 0.87 | 0.34 |
| yahoo item | mix_qmetric_emp | 10.00 | 3.96 | 0.87 | 0.69 | 1.89 | 0.62 | 0.06 |
| yahoo item | nonpar_fit | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| yahoo item | nonpar_fit | 3.00 | 0.03 | 0.01 | 0.01 | 1.00 | 0.99 | 0.97 |
| yahoo item | nonpar_fit | 5.00 | 0.09 | 0.03 | 0.03 | 1.27 | 0.98 | 0.92 |
| yahoo item | nonpar_fit | 7.00 | 0.26 | 0.07 | 0.06 | 1.39 | 0.95 | 0.77 |
| yahoo item | nonpar_fit | 9.00 | 1.11 | 0.24 | 0.21 | 1.66 | 0.85 | 0.34 |
| yahoo item | nonpar_fit | 10.00 | 3.97 | 0.99 | 0.77 | 1.88 | 0.58 | 0.06 |
| yahoo item | normal | 1.00 | 0.01 | 1.14 | 0.91 | 1.69 | 0.50 | 0.99 |
| yahoo item | normal | 3.00 | 0.03 | 1.49 | 1.15 | 1.61 | 0.42 | 0.98 |
| yahoo item | normal | 5.00 | 0.06 | 2.18 | 1.51 | 1.75 | 0.35 | 0.94 |
| yahoo item | normal | 7.00 | 0.19 | 3.16 | 2.06 | 1.70 | 0.24 | 0.83 |
| yahoo item | normal | 9.00 | 0.97 | 6.92 | 3.47 | 1.47 | 0.08 | 0.39 |
| yahoo item | normal | 10.00 | 4.04 | 13.80 | 5.05 | 1.15 | 0.02 | 0.06 |
| yahoo item | oracle_pairs | 1.00 | – | – | – | – | – | – |
| yahoo item | oracle_pairs | 3.00 | – | – | – | – | – | – |
| yahoo item | oracle_pairs | 5.00 | – | – | – | – | – | – |
| yahoo item | oracle_pairs | 7.00 | – | – | – | – | – | – |
| yahoo item | oracle_pairs | 9.00 | 3.39 | 3.39 | 2.67 | 0.20 | 0.00 | 0.04 |
| yahoo item | oracle_pairs | 10.00 | 6.75 | 6.75 | 4.22 | 0.29 | 0.00 | 0.00 |
| yahoo item | scale_fit | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| yahoo item | scale_fit | 3.00 | 0.03 | 0.01 | 0.01 | 1.00 | 0.99 | 0.97 |
| yahoo item | scale_fit | 5.00 | 0.09 | 0.03 | 0.03 | 1.26 | 0.98 | 0.92 |
| yahoo item | scale_fit | 7.00 | 0.26 | 0.07 | 0.06 | 1.40 | 0.95 | 0.77 |
| yahoo item | scale_fit | 9.00 | 1.11 | 0.24 | 0.21 | 1.65 | 0.85 | 0.34 |
| yahoo item | scale_fit | 10.00 | 3.97 | 0.98 | 0.76 | 1.89 | 0.59 | 0.06 |
| yahoo item | stopfit | 1.00 | 0.01 | 0.00 | 0.00 | 1.00 | 1.00 | 0.99 |
| yahoo item | stopfit | 3.00 | 0.02 | 0.00 | 0.00 | 1.00 | 1.00 | 0.98 |
| yahoo item | stopfit | 5.00 | 0.03 | 0.01 | 0.01 | 1.03 | 0.99 | 0.97 |
| yahoo item | stopfit | 7.00 | 0.06 | 0.03 | 0.03 | 1.20 | 0.97 | 0.94 |
| yahoo item | stopfit | 9.00 | 0.23 | 0.15 | 0.14 | 1.55 | 0.90 | 0.80 |
| yahoo item | stopfit | 10.00 | 1.47 | 1.21 | 0.85 | 2.29 | 0.59 | 0.40 |

### T10. Partial reads: rows, and whole-cluster rows over the reader's (gain; min and max over seeds), parameters chosen on training queries

| queries | method | recall | rows | gain | gmin | gmax | clusters | seeds |
|---|---|---|---|---|---|---|---|---|
| glove item | keyshell_exact | 0.90 | 33.3k | 1.57 | 1.52 | 1.63 | – | 3.00 |
| glove item | law_global[key] | 0.90 | 56.1k | 0.67 | 0.63 | 0.69 | 44.66 | 3.00 |
| glove item | law_global[p16] | 0.90 | 10.1k | 3.70 | 3.55 | 3.96 | 157.25 | 3.00 |
| glove item | law_global[qmetric] | 0.90 | 100.3k | 0.37 | 0.37 | 0.38 | 538.73 | 3.00 |
| glove item | law_inorder[key] | 0.90 | 40.9k | 1.08 | 1.07 | 1.10 | 25.44 | 3.00 |
| glove item | law_inorder[p16] | 0.90 | 12.2k | 4.10 | 2.35 | 5.18 | 70.40 | 3.00 |
| glove item | law_inorder[qmetric] | 0.90 | 45.7k | 0.97 | 0.97 | 0.97 | 23.51 | 3.00 |
| glove item | outer_f[key] | 0.90 | 54.1k | 0.97 | 0.96 | 0.98 | 24.94 | 3.00 |
| glove item | outer_f[qmetric] | 0.90 | 51.7k | 1.01 | 1.00 | 1.03 | 25.67 | 3.00 |
| glove item | shells8[key] | 0.90 | 68.8k | 0.76 | 0.75 | 0.77 | 41.31 | 3.00 |
| glove item | shells8[qmetric] | 0.90 | 64.9k | 0.81 | 0.79 | 0.82 | 56.04 | 3.00 |
| glove item | whole | 0.90 | 52.4k | 1.00 | 1.00 | 1.00 | 22.93 | 3.00 |
| glove item | whole_global[normal] | 0.90 | 37.5k | 1.40 | 1.38 | 1.42 | 16.69 | 3.00 |
| glove item | whole_inorder[normal] | 0.90 | 44.3k | 1.18 | 1.18 | 1.19 | 23.93 | 3.00 |
| glove item | keyshell_exact | 0.95 | 76.3k | 1.51 | 1.42 | 1.56 | – | 3.00 |
| glove item | law_global[key] | 0.95 | 111.6k | 0.66 | 0.63 | 0.69 | 88.19 | 3.00 |
| glove item | law_global[p16] | 0.95 | 23.0k | 3.21 | 3.09 | 3.36 | 227.60 | 3.00 |
| glove item | law_global[qmetric] | 0.95 | 148.8k | 0.50 | 0.49 | 0.50 | 555.45 | 3.00 |
| glove item | law_inorder[key] | 0.95 | 79.8k | 1.02 | 1.01 | 1.04 | 63.35 | 3.00 |
| glove item | law_inorder[p16] | 0.95 | 31.6k | 2.57 | 2.51 | 2.62 | 57.09 | 3.00 |
| glove item | law_inorder[qmetric] | 0.95 | 88.5k | 0.92 | 0.91 | 0.93 | 54.62 | 3.00 |
| glove item | outer_f[key] | 0.95 | 183.3k | 0.63 | 0.61 | 0.66 | 106.22 | 3.00 |
| glove item | outer_f[qmetric] | 0.95 | 123.2k | 0.93 | 0.89 | 0.96 | 67.85 | 3.00 |
| glove item | shells8[key] | 0.95 | 144.7k | 0.79 | 0.79 | 0.80 | 89.20 | 3.00 |
| glove item | shells8[qmetric] | 0.95 | 140.1k | 0.82 | 0.81 | 0.84 | 126.41 | 3.00 |
| glove item | whole | 0.95 | 115.0k | 1.00 | 1.00 | 1.00 | 51.80 | 3.00 |
| glove item | whole_global[normal] | 0.95 | 73.7k | 1.56 | 1.50 | 1.60 | 33.95 | 3.00 |
| glove item | whole_inorder[normal] | 0.95 | 81.2k | 1.42 | 1.39 | 1.44 | 57.13 | 3.00 |
| glove item | keyshell_exact | 0.99 | 260.1k | 1.27 | 1.24 | 1.29 | – | 3.00 |
| glove item | law_global[key] | 0.99 | 324.6k | 0.63 | 0.59 | 0.65 | 239.06 | 3.00 |
| glove item | law_global[p16] | 0.99 | 110.4k | 1.85 | 1.72 | 1.99 | 390.64 | 3.00 |
| glove item | law_global[qmetric] | 0.99 | 267.9k | 0.76 | 0.75 | 0.78 | 573.68 | 3.00 |
| glove item | law_inorder[p16] | 0.99 | 65.7k | 3.37 | 3.26 | 3.44 | 249.33 | 3.00 |
| glove item | law_inorder[qmetric] | 0.99 | 217.1k | 1.02 | 0.98 | 1.05 | 213.83 | 3.00 |
| glove item | shells8[key] | 0.99 | 374.6k | 0.88 | 0.85 | 0.91 | 253.92 | 3.00 |
| glove item | shells8[qmetric] | 0.99 | 377.4k | 0.87 | 0.86 | 0.90 | 389.32 | 3.00 |
| glove item | whole | 0.99 | 329.4k | 1.00 | 1.00 | 1.00 | 155.50 | 3.00 |
| glove item | whole_global[normal] | 0.99 | 204.0k | 1.62 | 1.52 | 1.68 | 98.00 | 3.00 |
| glove item | whole_inorder[normal] | 0.99 | 221.5k | 1.49 | 1.45 | 1.54 | 167.00 | 3.00 |
| laion image | keyshell_exact | 0.90 | 7.3k | 1.45 | 1.39 | 1.49 | – | 3.00 |
| laion image | law_global[key] | 0.90 | 13.0k | 0.67 | 0.66 | 0.69 | 9.84 | 3.00 |
| laion image | law_global[p16] | 0.90 | 1.0k | 8.54 | 8.41 | 8.63 | 17.82 | 3.00 |
| laion image | law_global[qmetric] | 0.90 | 73.8k | 0.12 | 0.12 | 0.12 | 491.93 | 3.00 |
| laion image | law_inorder[key] | 0.90 | 8.2k | 1.08 | 1.05 | 1.10 | 6.44 | 3.00 |
| laion image | law_inorder[p16] | 0.90 | 1.6k | 5.69 | 5.58 | 5.85 | 6.68 | 3.00 |
| laion image | law_inorder[qmetric] | 0.90 | 9.8k | 0.90 | 0.89 | 0.91 | 5.54 | 3.00 |
| laion image | outer_f[key] | 0.90 | 10.6k | 1.00 | 1.00 | 1.00 | 4.84 | 3.00 |
| laion image | outer_f[qmetric] | 0.90 | 10.9k | 0.97 | 0.92 | 1.00 | 5.47 | 3.00 |
| laion image | shells8[key] | 0.90 | 14.9k | 0.71 | 0.70 | 0.73 | 11.74 | 3.00 |
| laion image | shells8[qmetric] | 0.90 | 16.2k | 0.66 | 0.65 | 0.67 | 13.39 | 3.00 |
| laion image | whole | 0.90 | 10.6k | 1.00 | 1.00 | 1.00 | 4.84 | 3.00 |
| laion image | whole_global[normal] | 0.90 | 8.8k | 1.21 | 1.20 | 1.23 | 4.23 | 3.00 |
| laion image | whole_inorder[normal] | 0.90 | 8.9k | 1.20 | 1.19 | 1.21 | 5.10 | 3.00 |
| laion image | keyshell_exact | 0.95 | 14.7k | 1.36 | 1.29 | 1.46 | – | 3.00 |
| laion image | law_global[key] | 0.95 | 25.2k | 0.61 | 0.58 | 0.63 | 17.34 | 3.00 |
| laion image | law_global[p16] | 0.95 | 2.2k | 6.94 | 6.69 | 7.43 | 30.26 | 3.00 |
| laion image | law_global[qmetric] | 0.95 | 99.9k | 0.15 | 0.15 | 0.16 | 495.11 | 3.00 |
| laion image | law_inorder[p16] | 0.95 | 3.5k | 4.29 | 4.02 | 4.75 | 13.44 | 3.00 |
| laion image | law_inorder[qmetric] | 0.95 | 20.7k | 0.73 | 0.70 | 0.78 | 15.53 | 3.00 |
| laion image | outer_f[key] | 0.95 | 19.9k | 1.00 | 1.00 | 1.00 | 9.11 | 3.00 |
| laion image | outer_f[qmetric] | 0.95 | 19.9k | 1.00 | 1.00 | 1.00 | 9.11 | 3.00 |
| laion image | shells8[key] | 0.95 | 27.3k | 0.73 | 0.72 | 0.74 | 22.59 | 3.00 |
| laion image | shells8[qmetric] | 0.95 | 31.4k | 0.63 | 0.61 | 0.66 | 38.96 | 3.00 |
| laion image | whole | 0.95 | 19.9k | 1.00 | 1.00 | 1.00 | 9.11 | 3.00 |
| laion image | whole_global[normal] | 0.95 | 15.3k | 1.30 | 1.30 | 1.30 | 7.48 | 3.00 |
| laion image | whole_inorder[normal] | 0.95 | 15.2k | 1.31 | 1.24 | 1.36 | 13.90 | 3.00 |
| laion image | keyshell_exact | 0.99 | 52.4k | 1.28 | 1.26 | 1.30 | – | 3.00 |
| laion image | law_global[key] | 0.99 | 89.2k | 0.54 | 0.46 | 0.64 | 58.92 | 3.00 |
| laion image | law_global[p16] | 0.99 | 11.1k | 4.31 | 3.97 | 4.95 | 91.78 | 3.00 |
| laion image | law_global[qmetric] | 0.99 | 176.0k | 0.27 | 0.26 | 0.29 | 497.59 | 3.00 |
| laion image | outer_f[key] | 0.99 | 80.5k | 0.83 | 0.82 | 0.85 | 43.13 | 3.00 |
| laion image | outer_f[qmetric] | 0.99 | 64.1k | 1.05 | 1.04 | 1.05 | 32.91 | 3.00 |
| laion image | shells8[key] | 0.99 | 90.8k | 0.74 | 0.68 | 0.78 | 83.44 | 3.00 |
| laion image | shells8[qmetric] | 0.99 | 111.7k | 0.60 | 0.58 | 0.63 | 116.67 | 3.00 |
| laion image | whole | 0.99 | 67.1k | 1.00 | 1.00 | 1.00 | 31.06 | 3.00 |
| laion image | whole_global[normal] | 0.99 | 47.6k | 1.41 | 1.39 | 1.44 | 23.97 | 3.00 |
| laion image | whole_inorder[normal] | 0.99 | 47.5k | 1.41 | 1.35 | 1.47 | 40.89 | 3.00 |
| laion text | keyshell_exact | 0.90 | 18.0k | 1.46 | 1.44 | 1.50 | – | 3.00 |
| laion text | law_global[key] | 0.90 | 27.9k | 0.81 | 0.78 | 0.82 | 23.30 | 3.00 |
| laion text | law_global[p16] | 0.90 | 2.9k | 7.62 | 7.46 | 7.74 | 51.82 | 3.00 |
| laion text | law_global[qmetric] | 0.90 | 41.6k | 0.54 | 0.54 | 0.54 | 364.58 | 3.00 |
| laion text | law_inorder[key] | 0.90 | 24.0k | 0.97 | 0.95 | 0.98 | 13.02 | 3.00 |
| laion text | law_inorder[p16] | 0.90 | 3.4k | 7.10 | 5.41 | 7.95 | 44.65 | 3.00 |
| laion text | law_inorder[qmetric] | 0.90 | 23.7k | 0.98 | 0.98 | 0.99 | 13.34 | 3.00 |
| laion text | outer_f[key] | 0.90 | 26.1k | 1.01 | 0.99 | 1.03 | 14.50 | 3.00 |
| laion text | outer_f[qmetric] | 0.90 | 26.3k | 1.00 | 0.98 | 1.02 | 15.65 | 3.00 |
| laion text | shells8[key] | 0.90 | 29.4k | 0.90 | 0.89 | 0.91 | 32.53 | 3.00 |
| laion text | shells8[qmetric] | 0.90 | 35.8k | 0.74 | 0.71 | 0.76 | 46.52 | 3.00 |
| laion text | whole | 0.90 | 26.4k | 1.00 | 1.00 | 1.00 | 12.68 | 3.00 |
| laion text | whole_global[normal] | 0.90 | 22.5k | 1.18 | 1.15 | 1.21 | 11.02 | 3.00 |
| laion text | whole_inorder[normal] | 0.90 | 23.3k | 1.13 | 1.12 | 1.15 | 14.07 | 3.00 |
| laion text | keyshell_exact | 0.95 | 35.7k | 1.44 | 1.40 | 1.49 | – | 3.00 |
| laion text | law_global[key] | 0.95 | 50.3k | 0.87 | 0.86 | 0.88 | 40.15 | 3.00 |
| laion text | law_global[p16] | 0.95 | 6.5k | 6.75 | 6.57 | 6.98 | 90.24 | 3.00 |
| laion text | law_global[qmetric] | 0.95 | 69.9k | 0.62 | 0.60 | 0.65 | 417.85 | 3.00 |
| laion text | law_inorder[key] | 0.95 | 42.5k | 1.06 | 1.05 | 1.06 | 27.63 | 3.00 |
| laion text | law_inorder[p16] | 0.95 | 9.6k | 4.66 | 4.56 | 4.79 | 30.75 | 3.00 |
| laion text | law_inorder[qmetric] | 0.95 | 43.4k | 1.04 | 1.02 | 1.07 | 30.72 | 3.00 |
| laion text | outer_f[key] | 0.95 | 49.2k | 1.04 | 1.02 | 1.06 | 27.41 | 3.00 |
| laion text | outer_f[qmetric] | 0.95 | 50.1k | 1.03 | 1.02 | 1.04 | 27.86 | 3.00 |
| laion text | shells8[key] | 0.95 | 52.1k | 0.99 | 0.97 | 1.01 | 57.00 | 3.00 |
| laion text | shells8[qmetric] | 0.95 | 69.2k | 0.74 | 0.72 | 0.77 | 90.15 | 3.00 |
| laion text | whole | 0.95 | 51.4k | 1.00 | 1.00 | 1.00 | 24.77 | 3.00 |
| laion text | whole_global[normal] | 0.95 | 43.6k | 1.18 | 1.13 | 1.22 | 21.63 | 3.00 |
| laion text | whole_inorder[normal] | 0.95 | 44.9k | 1.14 | 1.14 | 1.15 | 27.25 | 3.00 |
| laion text | keyshell_exact | 0.99 | 97.5k | 1.54 | 1.49 | 1.65 | – | 3.00 |
| laion text | law_global[key] | 0.99 | 140.6k | 0.93 | 0.91 | 0.95 | 111.50 | 3.00 |
| laion text | law_global[p16] | 0.99 | 23.4k | 5.56 | 5.53 | 5.59 | 205.45 | 3.00 |
| laion text | law_global[qmetric] | 0.99 | 164.5k | 0.79 | 0.78 | 0.80 | 475.51 | 3.00 |
| laion text | outer_f[key] | 0.99 | 169.7k | 0.89 | 0.87 | 0.90 | 104.17 | 3.00 |
| laion text | outer_f[qmetric] | 0.99 | 174.3k | 0.86 | 0.79 | 0.90 | 107.22 | 3.00 |
| laion text | shells8[key] | 0.99 | 142.9k | 1.05 | 1.03 | 1.08 | 156.25 | 3.00 |
| laion text | shells8[qmetric] | 0.99 | 179.0k | 0.84 | 0.77 | 0.90 | 244.91 | 3.00 |
| laion text | whole | 0.99 | 150.4k | 1.00 | 1.00 | 1.00 | 73.23 | 3.00 |
| laion text | whole_global[normal] | 0.99 | 130.2k | 1.15 | 1.08 | 1.20 | 66.03 | 3.00 |
| laion text | whole_inorder[normal] | 0.99 | 132.3k | 1.14 | 1.12 | 1.15 | 78.26 | 3.00 |
| yahoo item | keyshell_exact | 0.90 | 10.3k | 1.32 | 1.30 | 1.33 | – | 3.00 |
| yahoo item | law_global[key] | 0.90 | 11.6k | 0.94 | 0.93 | 0.97 | 6.94 | 3.00 |
| yahoo item | law_global[p16] | 0.90 | 700.61 | 15.63 | 15.15 | 16.55 | 11.38 | 3.00 |
| yahoo item | law_global[qmetric] | 0.90 | 11.6k | 0.95 | 0.92 | 0.98 | 29.18 | 3.00 |
| yahoo item | law_inorder[key] | 0.90 | 12.3k | 0.88 | 0.88 | 0.89 | 6.82 | 3.00 |
| yahoo item | law_inorder[p16] | 0.90 | 1.2k | 9.07 | 8.96 | 9.19 | 8.73 | 3.00 |
| yahoo item | law_inorder[qmetric] | 0.90 | 11.0k | 0.97 | 0.97 | 0.98 | 11.91 | 3.00 |
| yahoo item | outer_f[key] | 0.90 | 13.3k | 1.02 | 1.01 | 1.03 | 8.26 | 3.00 |
| yahoo item | outer_f[qmetric] | 0.90 | 13.2k | 1.03 | 1.01 | 1.07 | 9.39 | 3.00 |
| yahoo item | shells8[key] | 0.90 | 12.8k | 1.06 | 1.03 | 1.09 | 9.10 | 3.00 |
| yahoo item | shells8[qmetric] | 0.90 | 12.6k | 1.07 | 1.04 | 1.12 | 11.59 | 3.00 |
| yahoo item | whole | 0.90 | 13.5k | 1.00 | 1.00 | 1.00 | 6.62 | 3.00 |
| yahoo item | whole_global[normal] | 0.90 | 10.9k | 1.24 | 1.22 | 1.25 | 5.40 | 3.00 |
| yahoo item | whole_inorder[normal] | 0.90 | 10.5k | 1.25 | 1.24 | 1.27 | 10.37 | 3.00 |
| yahoo item | keyshell_exact | 0.95 | 19.4k | 1.35 | 1.33 | 1.37 | – | 3.00 |
| yahoo item | law_global[key] | 0.95 | 21.4k | 0.96 | 0.94 | 0.98 | 13.12 | 3.00 |
| yahoo item | law_global[p16] | 0.95 | 1.6k | 12.98 | 12.52 | 13.44 | 18.33 | 3.00 |
| yahoo item | law_global[qmetric] | 0.95 | 20.1k | 1.02 | 0.97 | 1.06 | 47.64 | 3.00 |
| yahoo item | law_inorder[key] | 0.95 | 21.5k | 0.94 | 0.94 | 0.94 | 15.05 | 3.00 |
| yahoo item | law_inorder[p16] | 0.95 | 3.4k | 5.89 | 5.69 | 6.08 | 14.85 | 3.00 |
| yahoo item | law_inorder[qmetric] | 0.95 | 21.6k | 0.94 | 0.92 | 0.95 | 14.50 | 3.00 |
| yahoo item | outer_f[key] | 0.95 | 25.0k | 1.05 | 1.01 | 1.09 | 15.26 | 3.00 |
| yahoo item | outer_f[qmetric] | 0.95 | 27.3k | 0.97 | 0.84 | 1.06 | 19.70 | 3.00 |
| yahoo item | shells8[key] | 0.95 | 24.0k | 1.10 | 1.09 | 1.10 | 16.47 | 3.00 |
| yahoo item | shells8[qmetric] | 0.95 | 23.6k | 1.11 | 1.07 | 1.14 | 21.69 | 3.00 |
| yahoo item | whole | 0.95 | 26.3k | 1.00 | 1.00 | 1.00 | 13.05 | 3.00 |
| yahoo item | whole_global[normal] | 0.95 | 20.4k | 1.29 | 1.28 | 1.29 | 10.25 | 3.00 |
| yahoo item | whole_inorder[normal] | 0.95 | 19.8k | 1.29 | 1.27 | 1.31 | 25.62 | 3.00 |
| yahoo item | keyshell_exact | 0.99 | 58.9k | 1.62 | 1.59 | 1.64 | – | 3.00 |
| yahoo item | law_global[key] | 0.99 | 61.2k | 1.06 | 0.96 | 1.11 | 44.32 | 3.00 |
| yahoo item | law_global[p16] | 0.99 | 7.3k | 8.92 | 8.11 | 9.93 | 48.22 | 3.00 |
| yahoo item | law_global[qmetric] | 0.99 | 59.5k | 1.08 | 1.05 | 1.11 | 110.92 | 3.00 |
| yahoo item | outer_f[key] | 0.99 | 86.3k | 1.10 | 1.07 | 1.14 | 54.25 | 3.00 |
| yahoo item | outer_f[qmetric] | 0.99 | 91.6k | 1.04 | 0.98 | 1.12 | 63.92 | 3.00 |
| yahoo item | shells8[key] | 0.99 | 77.8k | 1.22 | 1.20 | 1.25 | 52.92 | 3.00 |
| yahoo item | shells8[qmetric] | 0.99 | 80.9k | 1.18 | 1.16 | 1.19 | 68.68 | 3.00 |
| yahoo item | whole | 0.99 | 95.2k | 1.00 | 1.00 | 1.00 | 48.22 | 3.00 |
| yahoo item | whole_global[normal] | 0.99 | 64.5k | 1.48 | 1.37 | 1.60 | 32.83 | 3.00 |
| yahoo item | whole_inorder[normal] | 0.99 | 68.7k | 1.39 | 1.32 | 1.43 | 59.20 | 3.00 |
