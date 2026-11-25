
### T1. The pooled law of z = (s − μ_c)/σ_c (2,000 rows a cluster, seed means)

| queries | ranks | P2/normal | P3/normal | P4/normal | P5/normal | P6/normal | decay_3_4 | decay_3_6 | decay_5_6 | seeds |
|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 1-10 | 1.27 | 2.61 | 13.22 | 218.65 | 11.8k | 2.13 | 1.90 | 1.68 | 3.00 |
| yahoo item | 101+ | 1.31 | 3.34 | 20.73 | 347.98 | 16.1k | 1.93 | 1.88 | 1.84 | 3.00 |
| yahoo item | 11-100 | 1.36 | 3.30 | 17.80 | 261.52 | 11.3k | 2.07 | 2.00 | 1.91 | 3.00 |
| yahoo item | all | 1.32 | 3.31 | 19.74 | 321.55 | 14.7k | 1.97 | 1.91 | 1.85 | 3.00 |

### T2. Re-standardised by a per-row scale: tails and decay, clusters ranked 1–100

| queries | variant | P3/normal | P4/normal | P5/normal | P6/normal | decay_3_6 | decay_min | decay_max |
|---|---|---|---|---|---|---|---|---|
| yahoo item | gauss | 3.23 | 17.33 | 257.10 | 11.4k | 1.99 | 1.98 | 2.00 |
| yahoo item | key | 3.29 | 17.11 | 243.45 | 10.5k | 2.02 | 2.02 | 2.03 |
| yahoo item | p16 | 2.79 | 18.13 | 356.00 | 19.9k | 1.75 | 1.75 | 1.75 |
| yahoo item | qmetric | 2.97 | 14.43 | 213.92 | 10.3k | 1.99 | 1.99 | 1.99 |
| yahoo item | res | 3.21 | 15.94 | 213.58 | 8.5k | 2.08 | 2.08 | 2.09 |

### T3. How the tail varies between clusters (pairs with the cluster in the query's 100 best)

| queries | variant | sd_between_P3 | sd_between_P4 | sd_between_P5 | scalefit_expl_P4 | scalefit_expl_P5 | between_cluster_share_z3 | between_cluster_share_z4 |
|---|---|---|---|---|---|---|---|---|
| yahoo item | gauss | 0.12 | 0.21 | 0.34 | 0.80 | 0.48 | 0.08 | 0.05 |
| yahoo item | key | 0.12 | 0.24 | 0.37 | 0.82 | 0.53 | 0.09 | 0.06 |
| yahoo item | qmetric | 0.14 | 0.27 | 0.43 | 0.81 | 0.51 | 0.10 | 0.06 |

### T4. Where true neighbours sit in their cluster's scale order (seed means)

| queries | scale | ranks | share_of_answers | outer_quartile | top_fifth | median_quantile | inner_quartile |
|---|---|---|---|---|---|---|---|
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
| yahoo item | 0.11 | 0.06 | 0.13 | 1.16 |

### T6. The order: rows over the normal-law order's rows at a fixed cluster count (parameters chosen on training queries, seed means)

| queries | order | 0.9 | 0.95 | 0.99 |
|---|---|---|---|---|
| glove item | clairvoyant | 0.23 | 0.13 | 0.06 |
| glove item | common | 0.99 | 0.99 | 1.01 |
| glove item | mix_key | 1.09 | 1.09 | 1.08 |
| glove item | mix_key_emp | 1.08 | 1.09 | 1.08 |
| glove item | mix_qmetric | 1.26 | 1.28 | 1.22 |
| glove item | mix_qmetric_emp | 1.25 | 1.26 | 1.19 |
| glove item | mupsi | 1.01 | 1.01 | 1.03 |
| glove item | mupsi_ac_key | 1.05 | 1.04 | 1.08 |
| glove item | mupsi_ac_qmetric | 1.05 | 1.05 | 1.08 |
| glove item | nonpar_fit | 0.91 | 0.92 | 1.02 |
| glove item | normal | 1.00 | 1.00 | 1.00 |
| glove item | scale_fit | 1.02 | 1.05 | 1.13 |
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
| yahoo item | oneprice:common | 0.78 | 0.76 | 0.66 |
| yahoo item | oneprice:mix_key | 0.77 | 0.74 | 0.63 |
| yahoo item | oneprice:mix_key_emp | 0.79 | 0.76 | 0.65 |
| yahoo item | oneprice:mix_qmetric | 0.78 | 0.74 | 0.63 |
| yahoo item | oneprice:mix_qmetric_emp | 0.79 | 0.76 | 0.65 |
| yahoo item | oneprice:nonpar_fit | 0.78 | 0.74 | 0.64 |
| yahoo item | oneprice:normal | 0.77 | 0.73 | 0.64 |
| yahoo item | oneprice:scale_fit | 0.78 | 0.73 | 0.63 |
| yahoo item | scale_fit | 0.99 | 0.98 | 0.97 |

### T7. The stop: mean rows at equal mean recall (over the fixed count's; seed range)

| queries | name | 0.9 | 0.95 | 0.99 |
|---|---|---|---|---|
| glove item | each query >= r | 46.8k (0.92; 0.92–0.92) | 98.9k (0.86; 0.86–0.86) | 98.9k (0.30; 0.30–0.30) |
| glove item | expected unread: built_psi | 47.7k (0.94; 0.94–0.94) | 103.7k (0.91; 0.91–0.91) | 323.4k (0.97; 0.97–0.97) |
| glove item | expected unread: common | 116.2k (2.28; 2.28–2.28) | 235.8k (2.06; 2.06–2.06) | 590.5k (1.78; 1.78–1.78) |
| glove item | expected unread: mix_key | 94.9k (1.86; 1.86–1.86) | 180.0k (1.57; 1.57–1.57) | 449.4k (1.35; 1.35–1.35) |
| glove item | expected unread: mix_key_emp | 111.7k (2.20; 2.20–2.20) | 219.9k (1.92; 1.92–1.92) | 571.8k (1.72; 1.72–1.72) |
| glove item | expected unread: mix_qmetric | 132.4k (2.60; 2.60–2.60) | 242.5k (2.12; 2.12–2.12) | 527.8k (1.59; 1.59–1.59) |
| glove item | expected unread: mix_qmetric_emp | 132.0k (2.59; 2.59–2.59) | 244.7k (2.14; 2.14–2.14) | 544.7k (1.64; 1.64–1.64) |
| glove item | expected unread: nonpar_fit | 122.0k (2.40; 2.40–2.40) | 248.6k (2.17; 2.17–2.17) | 589.9k (1.78; 1.78–1.78) |
| glove item | expected unread: normal | 86.0k (1.69; 1.69–1.69) | 167.3k (1.46; 1.46–1.46) | 428.1k (1.29; 1.29–1.29) |
| glove item | expected unread: oracle_pairs | 40.1k (0.79; 0.79–0.79) | 61.8k (0.54; 0.54–0.54) | 91.6k (0.28; 0.28–0.28) |
| glove item | expected unread: scale_fit | 121.2k (2.38; 2.38–2.38) | 248.3k (2.17; 2.17–2.17) | 580.0k (1.75; 1.75–1.75) |
| glove item | expected unread: stopfit | 80.8k (1.59; 1.59–1.59) | 176.3k (1.54; 1.54–1.54) | 479.1k (1.44; 1.44–1.44) |
| glove item | fixed count | 50.9k (1.00; 1.00–1.00) | 114.6k (1.00; 1.00–1.00) | 332.3k (1.00; 1.00–1.00) |
| glove item | per-query oracle (LP) | 20.5k (0.40; 0.40–0.40) | 34.0k (0.30; 0.30–0.30) | 66.3k (0.20; 0.20–0.20) |
| yahoo item | each query >= r | 14.3k (1.06; 1.04–1.07) | 30.0k (1.14; 1.11–1.17) | 30.0k (0.31; 0.30–0.32) |
| yahoo item | expected unread: built_psi | 12.8k (0.94; 0.94–0.94) | 25.6k (0.95; 0.94–0.96) | 79.3k (0.84; 0.83–0.85) |
| yahoo item | expected unread: common | 19.4k (1.43; 1.37–1.49) | 36.7k (1.40; 1.36–1.44) | 104.6k (1.10; 1.07–1.12) |
| yahoo item | expected unread: mix_key | 13.8k (1.02; 0.99–1.03) | 26.7k (1.02; 0.99–1.04) | 84.0k (0.88; 0.88–0.89) |
| yahoo item | expected unread: mix_key_emp | 19.3k (1.43; 1.39–1.48) | 36.4k (1.39; 1.35–1.42) | 103.6k (1.09; 1.06–1.11) |
| yahoo item | expected unread: mix_qmetric | 14.3k (1.05; 1.02–1.09) | 27.1k (1.03; 1.01–1.05) | 85.9k (0.90; 0.88–0.93) |
| yahoo item | expected unread: mix_qmetric_emp | 19.5k (1.44; 1.40–1.50) | 37.2k (1.42; 1.38–1.46) | 105.9k (1.11; 1.07–1.14) |
| yahoo item | expected unread: nonpar_fit | 19.6k (1.45; 1.41–1.49) | 36.8k (1.40; 1.37–1.44) | 104.9k (1.10; 1.08–1.14) |
| yahoo item | expected unread: normal | 13.6k (1.01; 0.98–1.02) | 26.6k (1.01; 0.98–1.04) | 82.9k (0.87; 0.86–0.88) |
| yahoo item | expected unread: oracle_pairs | 11.2k (0.83; 0.81–0.85) | 17.8k (0.68; 0.66–0.70) | 27.5k (0.29; 0.28–0.30) |
| yahoo item | expected unread: scale_fit | 19.7k (1.45; 1.41–1.51) | 36.9k (1.41; 1.37–1.45) | 105.2k (1.11; 1.08–1.13) |
| yahoo item | expected unread: stopfit | 16.7k (1.26; 1.26–1.26) | 35.2k (1.34; 1.34–1.34) | 100.7k (1.08; 1.08–1.08) |
| yahoo item | fixed count | 13.5k (1.00; 1.00–1.00) | 26.3k (1.00; 1.00–1.00) | 95.2k (1.00; 1.00–1.00) |
| yahoo item | per-query oracle (LP) | 6.9k (0.51; 0.50–0.52) | 10.4k (0.40; 0.39–0.40) | 19.2k (0.20; 0.19–0.21) |

### T8. The stop with theta chosen on training queries: delivered mean recall and rows on test; share of test queries below r at the theta that gives mean recall r

| queries | law | recall | delivered | dl_rows | below |
|---|---|---|---|---|---|
| glove item | built_psi | 0.90 | 0.93 | 72.7k | 0.25 |
| glove item | built_psi | 0.95 | 0.95 | 106.1k | 0.29 |
| glove item | built_psi | 0.99 | 0.99 | 341.5k | 0.07 |
| glove item | common | 0.90 | 0.92 | 142.0k | 0.21 |
| glove item | common | 0.95 | 0.96 | 256.3k | 0.20 |
| glove item | common | 0.99 | 0.99 | 590.5k | 0.05 |
| glove item | mix_key | 0.90 | 0.91 | 102.9k | 0.22 |
| glove item | mix_key | 0.95 | 0.95 | 194.2k | 0.24 |
| glove item | mix_key | 0.99 | 0.99 | 456.6k | 0.06 |
| glove item | mix_key_emp | 0.90 | 0.92 | 137.7k | 0.21 |
| glove item | mix_key_emp | 0.95 | 0.96 | 240.3k | 0.20 |
| glove item | mix_key_emp | 0.99 | 0.99 | 555.9k | 0.05 |
| glove item | mix_qmetric | 0.90 | 0.91 | 146.4k | 0.20 |
| glove item | mix_qmetric | 0.95 | 0.96 | 277.6k | 0.21 |
| glove item | mix_qmetric | 0.99 | 0.99 | 529.3k | 0.05 |
| glove item | mix_qmetric_emp | 0.90 | 0.91 | 146.9k | 0.20 |
| glove item | mix_qmetric_emp | 0.95 | 0.96 | 267.8k | 0.22 |
| glove item | mix_qmetric_emp | 0.99 | 0.99 | 540.8k | 0.04 |
| glove item | nonpar_fit | 0.90 | 0.91 | 143.9k | 0.23 |
| glove item | nonpar_fit | 0.95 | 0.96 | 274.1k | 0.20 |
| glove item | nonpar_fit | 0.99 | 0.99 | 584.8k | 0.05 |
| glove item | normal | 0.90 | 0.91 | 96.4k | 0.23 |
| glove item | normal | 0.95 | 0.95 | 173.7k | 0.24 |
| glove item | normal | 0.99 | 0.99 | 446.9k | 0.06 |
| glove item | oracle_pairs | 0.90 | 0.93 | 50.2k | 0.00 |
| glove item | oracle_pairs | 0.95 | 1.00 | 98.8k | 0.00 |
| glove item | oracle_pairs | 0.99 | 1.00 | 98.8k | 0.00 |
| glove item | scale_fit | 0.90 | 0.91 | 150.0k | 0.22 |
| glove item | scale_fit | 0.95 | 0.95 | 256.5k | 0.22 |
| glove item | scale_fit | 0.99 | 0.99 | 574.3k | 0.05 |
| glove item | stopfit | 0.90 | 0.91 | 93.1k | 0.24 |
| glove item | stopfit | 0.95 | 0.96 | 195.9k | 0.24 |
| glove item | stopfit | 0.99 | 0.99 | 485.9k | 0.05 |
| yahoo item | built_psi | 0.90 | 0.91 | 13.6k | 0.24 |
| yahoo item | built_psi | 0.95 | 0.95 | 27.5k | 0.28 |
| yahoo item | built_psi | 0.99 | 0.99 | 99.9k | 0.07 |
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
| yahoo item | stopfit | 0.90 | 0.92 | 20.2k | 0.25 |
| yahoo item | stopfit | 0.95 | 0.96 | 41.2k | 0.27 |
| yahoo item | stopfit | 0.99 | 0.99 | 111.4k | 0.08 |

### T9. Calibration and dependence by decile of the prediction (pairs of query and step with 0.01 ≤ M̂ ≤ 10)

| queries | law | decile | pred | real_rows_above | real_unread_nb | dispersion | p_zero | poisson_p_zero |
|---|---|---|---|---|---|---|---|---|
| glove item | common | 1.00 | 0.02 | 0.01 | 0.01 | 1.24 | 0.99 | 0.98 |
| glove item | common | 3.00 | 0.15 | 0.01 | 0.01 | 2.54 | 1.00 | 0.86 |
| glove item | common | 5.00 | 0.42 | 0.02 | 0.02 | 1.60 | 0.99 | 0.66 |
| glove item | common | 7.00 | 1.01 | 0.06 | 0.05 | 1.49 | 0.96 | 0.37 |
| glove item | common | 9.00 | 2.77 | 0.23 | 0.21 | 1.48 | 0.84 | 0.07 |
| glove item | common | 10.00 | 5.86 | 0.89 | 0.75 | 1.46 | 0.53 | 0.01 |
| glove item | mix_key | 1.00 | 0.02 | 0.01 | 0.01 | 1.47 | 0.99 | 0.98 |
| glove item | mix_key | 3.00 | 0.07 | 0.02 | 0.02 | 1.49 | 0.99 | 0.93 |
| glove item | mix_key | 5.00 | 0.25 | 0.04 | 0.03 | 1.39 | 0.97 | 0.78 |
| glove item | mix_key | 7.00 | 0.81 | 0.08 | 0.08 | 1.36 | 0.93 | 0.45 |
| glove item | mix_key | 9.00 | 2.96 | 0.26 | 0.23 | 1.45 | 0.81 | 0.06 |
| glove item | mix_key | 10.00 | 6.48 | 0.57 | 0.50 | 1.41 | 0.65 | 0.00 |
| glove item | mix_key_emp | 1.00 | 0.03 | 0.01 | 0.01 | 1.06 | 1.00 | 0.97 |
| glove item | mix_key_emp | 3.00 | 0.24 | 0.00 | 0.00 | 2.17 | 1.00 | 0.79 |
| glove item | mix_key_emp | 5.00 | 0.69 | 0.01 | 0.01 | 1.73 | 0.99 | 0.50 |
| glove item | mix_key_emp | 7.00 | 1.60 | 0.04 | 0.03 | 1.47 | 0.97 | 0.21 |
| glove item | mix_key_emp | 9.00 | 4.02 | 0.11 | 0.10 | 1.50 | 0.91 | 0.02 |
| glove item | mix_key_emp | 10.00 | 7.21 | 0.28 | 0.25 | 1.47 | 0.81 | 0.00 |
| glove item | mix_qmetric | 1.00 | 0.03 | 0.00 | 0.00 | 1.47 | 1.00 | 0.98 |
| glove item | mix_qmetric | 3.00 | 0.21 | 0.00 | 0.00 | 1.79 | 1.00 | 0.81 |
| glove item | mix_qmetric | 5.00 | 0.81 | 0.02 | 0.01 | 1.81 | 0.99 | 0.45 |
| glove item | mix_qmetric | 7.00 | 2.15 | 0.03 | 0.02 | 1.51 | 0.98 | 0.12 |
| glove item | mix_qmetric | 9.00 | 5.12 | 0.05 | 0.05 | 1.59 | 0.96 | 0.01 |
| glove item | mix_qmetric | 10.00 | 8.00 | 0.10 | 0.09 | 1.54 | 0.92 | 0.00 |
| glove item | mix_qmetric_emp | 1.00 | 0.03 | 0.00 | 0.00 | 1.00 | 1.00 | 0.97 |
| glove item | mix_qmetric_emp | 3.00 | 0.24 | 0.00 | 0.00 | 1.50 | 1.00 | 0.79 |
| glove item | mix_qmetric_emp | 5.00 | 0.81 | 0.01 | 0.01 | 1.94 | 0.99 | 0.45 |
| glove item | mix_qmetric_emp | 7.00 | 2.05 | 0.02 | 0.02 | 1.59 | 0.98 | 0.13 |
| glove item | mix_qmetric_emp | 9.00 | 4.93 | 0.05 | 0.05 | 1.54 | 0.96 | 0.01 |
| glove item | mix_qmetric_emp | 10.00 | 7.88 | 0.11 | 0.10 | 1.55 | 0.92 | 0.00 |
| glove item | nonpar_fit | 1.00 | 0.03 | 0.01 | 0.01 | 1.18 | 0.99 | 0.97 |
| glove item | nonpar_fit | 3.00 | 0.19 | 0.01 | 0.01 | 2.51 | 1.00 | 0.83 |
| glove item | nonpar_fit | 5.00 | 0.49 | 0.02 | 0.02 | 1.55 | 0.99 | 0.61 |
| glove item | nonpar_fit | 7.00 | 1.14 | 0.05 | 0.04 | 1.51 | 0.96 | 0.32 |
| glove item | nonpar_fit | 9.00 | 2.85 | 0.23 | 0.21 | 1.49 | 0.84 | 0.06 |
| glove item | nonpar_fit | 10.00 | 5.83 | 0.92 | 0.78 | 1.44 | 0.52 | 0.01 |
| glove item | normal | 1.00 | 0.01 | 0.01 | 0.01 | 1.27 | 0.99 | 0.99 |
| glove item | normal | 3.00 | 0.05 | 0.03 | 0.03 | 1.47 | 0.97 | 0.95 |
| glove item | normal | 5.00 | 0.17 | 0.05 | 0.05 | 1.49 | 0.96 | 0.84 |
| glove item | normal | 7.00 | 0.58 | 0.12 | 0.12 | 1.38 | 0.90 | 0.56 |
| glove item | normal | 9.00 | 2.31 | 0.41 | 0.37 | 1.35 | 0.72 | 0.11 |
| glove item | normal | 10.00 | 5.85 | 1.02 | 0.87 | 1.40 | 0.48 | 0.01 |
| glove item | oracle_pairs | 1.00 | – | – | – | – | – | – |
| glove item | oracle_pairs | 3.00 | – | – | – | – | – | – |
| glove item | oracle_pairs | 5.00 | – | – | – | – | – | – |
| glove item | oracle_pairs | 7.00 | – | – | – | – | – | – |
| glove item | oracle_pairs | 9.00 | 3.37 | 3.37 | 2.72 | 0.18 | 0.00 | 0.04 |
| glove item | oracle_pairs | 10.00 | 6.68 | 6.68 | 4.00 | 0.30 | 0.00 | 0.00 |
| glove item | scale_fit | 1.00 | 0.03 | 0.01 | 0.01 | 1.13 | 0.99 | 0.97 |
| glove item | scale_fit | 3.00 | 0.21 | 0.01 | 0.00 | 2.25 | 1.00 | 0.82 |
| glove item | scale_fit | 5.00 | 0.59 | 0.02 | 0.02 | 1.41 | 0.99 | 0.55 |
| glove item | scale_fit | 7.00 | 1.34 | 0.04 | 0.04 | 1.55 | 0.97 | 0.27 |
| glove item | scale_fit | 9.00 | 3.29 | 0.21 | 0.19 | 1.47 | 0.85 | 0.04 |
| glove item | scale_fit | 10.00 | 6.33 | 0.78 | 0.67 | 1.41 | 0.56 | 0.00 |
| glove item | stopfit | 1.00 | 0.01 | 0.01 | 0.01 | 1.49 | 0.99 | 0.99 |
| glove item | stopfit | 3.00 | 0.03 | 0.03 | 0.03 | 1.36 | 0.98 | 0.97 |
| glove item | stopfit | 5.00 | 0.07 | 0.05 | 0.05 | 1.44 | 0.96 | 0.94 |
| glove item | stopfit | 7.00 | 0.19 | 0.13 | 0.12 | 1.44 | 0.90 | 0.83 |
| glove item | stopfit | 9.00 | 0.67 | 0.55 | 0.49 | 1.32 | 0.64 | 0.52 |
| glove item | stopfit | 10.00 | 2.92 | 2.63 | 1.78 | 1.56 | 0.25 | 0.14 |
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
| yahoo item | stopfit | 5.00 | 0.03 | 0.00 | 0.00 | 1.00 | 1.00 | 0.97 |
| yahoo item | stopfit | 7.00 | 0.05 | 0.01 | 0.01 | 0.99 | 0.99 | 0.96 |
| yahoo item | stopfit | 9.00 | 0.16 | 0.11 | 0.10 | 1.49 | 0.92 | 0.86 |
| yahoo item | stopfit | 10.00 | 1.21 | 0.96 | 0.69 | 2.30 | 0.65 | 0.47 |

### T10. Partial reads: rows, and whole-cluster rows over the reader's (gain; min and max over seeds), parameters chosen on training queries

| queries | method | recall | rows | gain | gmin | gmax | clusters | seeds |
|---|---|---|---|---|---|---|---|---|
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
