
### T1. The pooled law of z = (s − μ_c)/σ_c (2,000 rows a cluster, seed means)

| queries | ranks | P2/normal | P3/normal | P4/normal | P5/normal | P6/normal | decay_3_4 | decay_3_6 | decay_5_6 | seeds |
|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 1-10 | 1.28 | 2.62 | 13.56 | 231.74 | 12.7k | 2.11 | 1.88 | 1.67 | 1.00 |
| yahoo item | 101+ | 1.31 | 3.35 | 20.77 | 349.93 | 16.3k | 1.93 | 1.88 | 1.83 | 1.00 |
| yahoo item | 11-100 | 1.36 | 3.29 | 17.82 | 263.82 | 11.4k | 2.06 | 1.99 | 1.90 | 1.00 |
| yahoo item | all | 1.32 | 3.31 | 19.78 | 323.91 | 14.9k | 1.96 | 1.90 | 1.84 | 1.00 |

### T2. Re-standardised by a per-row scale: tails and decay, clusters ranked 1–100

| queries | variant | P3/normal | P4/normal | P5/normal | P6/normal | decay_3_6 | decay_min | decay_max |
|---|---|---|---|---|---|---|---|---|
| yahoo item | gauss | 3.22 | 17.39 | 260.54 | 11.6k | 1.98 | 1.98 | 1.98 |
| yahoo item | key | 3.29 | 17.16 | 245.79 | 10.5k | 2.02 | 2.02 | 2.02 |
| yahoo item | p16 | 2.79 | 18.20 | 356.91 | 19.9k | 1.75 | 1.75 | 1.75 |
| yahoo item | qmetric | 2.97 | 14.51 | 216.49 | 10.4k | 1.99 | 1.99 | 1.99 |
| yahoo item | res | 3.20 | 15.98 | 216.19 | 8.6k | 2.08 | 2.08 | 2.08 |

### T3. How the tail varies between clusters (pairs with the cluster in the query's 100 best)

| queries | variant | sd_between_P3 | sd_between_P4 | sd_between_P5 | scalefit_expl_P4 | scalefit_expl_P5 | between_cluster_share_z3 | between_cluster_share_z4 |
|---|---|---|---|---|---|---|---|---|
| yahoo item | gauss | 0.12 | 0.22 | 0.34 | 0.79 | 0.53 | 0.08 | 0.06 |
| yahoo item | key | 0.13 | 0.24 | 0.37 | 0.81 | 0.57 | 0.09 | 0.07 |
| yahoo item | qmetric | 0.14 | 0.28 | 0.43 | 0.80 | 0.51 | 0.10 | 0.06 |

### T4. Where true neighbours sit in their cluster's scale order (seed means)

| queries | scale | ranks | share_of_answers | outer_quartile | top_fifth | median_quantile | inner_quartile |
|---|---|---|---|---|---|---|---|
| yahoo item | key | first | 0.56 | 0.10 | 0.08 | 0.29 | 0.46 |
| yahoo item | key | 2-3 | 0.24 | 0.19 | 0.14 | 0.44 | 0.29 |
| yahoo item | key | 4-10 | 0.14 | 0.30 | 0.25 | 0.60 | 0.17 |
| yahoo item | key | 11+ | 0.06 | 0.53 | 0.44 | 0.77 | 0.06 |
| yahoo item | key | not first | 0.44 | 0.28 | 0.22 | 0.54 | 0.22 |
| yahoo item | p16 | first | 0.56 | 0.07 | 0.05 | 0.23 | 0.53 |
| yahoo item | p16 | 2-3 | 0.24 | 0.15 | 0.11 | 0.36 | 0.37 |
| yahoo item | p16 | 4-10 | 0.14 | 0.26 | 0.21 | 0.53 | 0.22 |
| yahoo item | p16 | 11+ | 0.06 | 0.49 | 0.42 | 0.74 | 0.08 |
| yahoo item | p16 | not first | 0.44 | 0.23 | 0.19 | 0.46 | 0.28 |
| yahoo item | qmetric | first | 0.56 | 0.15 | 0.12 | 0.36 | 0.38 |
| yahoo item | qmetric | 2-3 | 0.24 | 0.23 | 0.18 | 0.49 | 0.26 |
| yahoo item | qmetric | 4-10 | 0.14 | 0.35 | 0.28 | 0.63 | 0.15 |
| yahoo item | qmetric | 11+ | 0.06 | 0.51 | 0.41 | 0.75 | 0.08 |
| yahoo item | qmetric | not first | 0.44 | 0.31 | 0.24 | 0.58 | 0.20 |
| yahoo item | res | first | 0.56 | 0.10 | 0.08 | 0.28 | 0.47 |
| yahoo item | res | 2-3 | 0.24 | 0.19 | 0.14 | 0.45 | 0.30 |
| yahoo item | res | 4-10 | 0.14 | 0.31 | 0.25 | 0.59 | 0.17 |
| yahoo item | res | 11+ | 0.06 | 0.52 | 0.46 | 0.77 | 0.05 |
| yahoo item | res | not first | 0.44 | 0.28 | 0.22 | 0.54 | 0.22 |

### T5. Spread of ln(scale) within a cluster (median over clusters) and 03's sd ratio

| queries | logsd_qmetric_median | logsd_key_median | logsd_p16_median | sdratio_outer_inner_median |
|---|---|---|---|---|
| yahoo item | 0.11 | 0.07 | 0.13 | 1.16 |

### T6. The order: rows over the normal-law order's rows at a fixed cluster count (parameters chosen on training queries, seed means)

| queries | order | 0.9 | 0.95 | 0.99 |
|---|---|---|---|---|
| yahoo item | clairvoyant | 0.50 | 0.36 | 0.14 |
| yahoo item | common | 1.01 | 1.02 | 1.02 |
| yahoo item | mix_key | 1.00 | 1.01 | 1.02 |
| yahoo item | mix_key_emp | 1.00 | 1.02 | 1.01 |
| yahoo item | mix_qmetric | 1.00 | 1.02 | 1.03 |
| yahoo item | mix_qmetric_emp | 1.00 | 1.03 | 1.00 |
| yahoo item | mupsi | 1.00 | 1.00 | 1.02 |
| yahoo item | mupsi_ac_key | 1.01 | 1.00 | 1.10 |
| yahoo item | mupsi_ac_qmetric | 1.00 | 1.00 | 1.11 |
| yahoo item | nonpar_fit | 0.99 | 1.00 | 1.05 |
| yahoo item | normal | 1.00 | 1.00 | 1.00 |
| yahoo item | scale_fit | 0.98 | 0.99 | 0.99 |

### T7. The stop: mean rows at equal mean recall (seed means)

| queries | name | 0.9 | 0.95 | 0.99 |
|---|---|---|---|---|
| yahoo item | each query >= r | 14.2k | 29.2k | 29.2k |
| yahoo item | expected unread: common | 19.8k | 36.0k | 103.5k |
| yahoo item | expected unread: mix_key | 13.7k | 26.0k | 85.2k |
| yahoo item | expected unread: mix_key_emp | 19.6k | 35.4k | 103.0k |
| yahoo item | expected unread: mix_qmetric | 14.4k | 26.2k | 85.3k |
| yahoo item | expected unread: mix_qmetric_emp | 19.9k | 36.4k | 104.2k |
| yahoo item | expected unread: nonpar_fit | 19.8k | 35.8k | 104.4k |
| yahoo item | expected unread: normal | 13.4k | 26.0k | 85.5k |
| yahoo item | expected unread: oracle_pairs | 11.0k | 17.5k | 26.8k |
| yahoo item | expected unread: scale_fit | 20.1k | 36.2k | 104.6k |
| yahoo item | fixed count | 13.3k | 24.9k | 97.0k |
| yahoo item | per-query oracle (LP) | 6.8k | 10.1k | 18.6k |

### T8. The stop with theta chosen on training queries: delivered mean recall and rows on test; share of test queries below r at the theta that gives mean recall r

| queries | law | recall | delivered | dl_rows | below |
|---|---|---|---|---|---|
| yahoo item | common | 0.90 | 0.91 | 21.4k | 0.23 |
| yahoo item | common | 0.95 | 0.96 | 41.8k | 0.26 |
| yahoo item | common | 0.99 | 0.99 | 111.8k | 0.07 |
| yahoo item | mix_key | 0.90 | 0.90 | 13.9k | 0.25 |
| yahoo item | mix_key | 0.95 | 0.96 | 29.8k | 0.28 |
| yahoo item | mix_key | 0.99 | 0.99 | 96.0k | 0.08 |
| yahoo item | mix_key_emp | 0.90 | 0.90 | 20.2k | 0.24 |
| yahoo item | mix_key_emp | 0.95 | 0.96 | 43.9k | 0.26 |
| yahoo item | mix_key_emp | 0.99 | 0.99 | 115.1k | 0.07 |
| yahoo item | mix_qmetric | 0.90 | 0.90 | 14.7k | 0.25 |
| yahoo item | mix_qmetric | 0.95 | 0.96 | 30.2k | 0.28 |
| yahoo item | mix_qmetric | 0.99 | 0.99 | 97.9k | 0.08 |
| yahoo item | mix_qmetric_emp | 0.90 | 0.90 | 20.7k | 0.25 |
| yahoo item | mix_qmetric_emp | 0.95 | 0.96 | 46.6k | 0.26 |
| yahoo item | mix_qmetric_emp | 0.99 | 0.99 | 116.0k | 0.07 |
| yahoo item | nonpar_fit | 0.90 | 0.91 | 21.4k | 0.24 |
| yahoo item | nonpar_fit | 0.95 | 0.96 | 41.8k | 0.26 |
| yahoo item | nonpar_fit | 0.99 | 0.99 | 111.9k | 0.07 |
| yahoo item | normal | 0.90 | 0.90 | 13.9k | 0.25 |
| yahoo item | normal | 0.95 | 0.96 | 28.7k | 0.28 |
| yahoo item | normal | 0.99 | 0.99 | 94.3k | 0.08 |
| yahoo item | oracle_pairs | 0.90 | 0.89 | 10.4k | 0.00 |
| yahoo item | oracle_pairs | 0.95 | 1.00 | 29.2k | 0.00 |
| yahoo item | oracle_pairs | 0.99 | 1.00 | 29.2k | 0.00 |
| yahoo item | scale_fit | 0.90 | 0.91 | 21.4k | 0.24 |
| yahoo item | scale_fit | 0.95 | 0.96 | 42.0k | 0.26 |
| yahoo item | scale_fit | 0.99 | 0.99 | 112.4k | 0.07 |

### T9. Calibration and dependence by decile of the prediction (pairs of query and step with 0.01 ≤ M̂ ≤ 10)

| queries | law | decile | pred | real_rows_above | real_unread_nb | dispersion | p_zero | poisson_p_zero |
|---|---|---|---|---|---|---|---|---|
| yahoo item | common | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| yahoo item | common | 3.00 | 0.03 | 0.01 | 0.01 | 1.03 | 0.99 | 0.97 |
| yahoo item | common | 5.00 | 0.09 | 0.03 | 0.03 | 1.22 | 0.97 | 0.91 |
| yahoo item | common | 7.00 | 0.27 | 0.07 | 0.06 | 1.45 | 0.95 | 0.76 |
| yahoo item | common | 9.00 | 1.13 | 0.23 | 0.20 | 1.78 | 0.86 | 0.34 |
| yahoo item | common | 10.00 | 4.01 | 0.98 | 0.74 | 1.97 | 0.61 | 0.05 |
| yahoo item | mix_key | 1.00 | 0.01 | 0.87 | 0.70 | 1.75 | 0.60 | 0.99 |
| yahoo item | mix_key | 3.00 | 0.02 | 1.16 | 0.89 | 1.78 | 0.53 | 0.98 |
| yahoo item | mix_key | 5.00 | 0.05 | 1.42 | 1.07 | 1.63 | 0.43 | 0.95 |
| yahoo item | mix_key | 7.00 | 0.17 | 2.46 | 1.66 | 1.78 | 0.32 | 0.85 |
| yahoo item | mix_key | 9.00 | 0.87 | 5.54 | 3.01 | 1.52 | 0.11 | 0.43 |
| yahoo item | mix_key | 10.00 | 3.88 | 11.66 | 4.63 | 1.24 | 0.03 | 0.07 |
| yahoo item | mix_key_emp | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| yahoo item | mix_key_emp | 3.00 | 0.03 | 0.01 | 0.01 | 1.03 | 0.99 | 0.97 |
| yahoo item | mix_key_emp | 5.00 | 0.09 | 0.03 | 0.03 | 1.22 | 0.98 | 0.92 |
| yahoo item | mix_key_emp | 7.00 | 0.27 | 0.06 | 0.05 | 1.41 | 0.96 | 0.77 |
| yahoo item | mix_key_emp | 9.00 | 1.14 | 0.21 | 0.18 | 1.70 | 0.87 | 0.33 |
| yahoo item | mix_key_emp | 10.00 | 4.05 | 0.90 | 0.69 | 1.98 | 0.63 | 0.05 |
| yahoo item | mix_qmetric | 1.00 | 0.01 | 0.45 | 0.37 | 1.63 | 0.77 | 0.99 |
| yahoo item | mix_qmetric | 3.00 | 0.02 | 0.62 | 0.50 | 1.91 | 0.70 | 0.98 |
| yahoo item | mix_qmetric | 5.00 | 0.06 | 0.95 | 0.75 | 1.69 | 0.57 | 0.95 |
| yahoo item | mix_qmetric | 7.00 | 0.15 | 1.47 | 1.10 | 1.67 | 0.43 | 0.86 |
| yahoo item | mix_qmetric | 9.00 | 0.76 | 3.71 | 2.26 | 1.75 | 0.21 | 0.48 |
| yahoo item | mix_qmetric | 10.00 | 3.50 | 8.66 | 3.90 | 1.39 | 0.06 | 0.09 |
| yahoo item | mix_qmetric_emp | 1.00 | 0.01 | 0.00 | 0.00 | 1.00 | 1.00 | 0.99 |
| yahoo item | mix_qmetric_emp | 3.00 | 0.03 | 0.01 | 0.01 | 1.02 | 0.99 | 0.97 |
| yahoo item | mix_qmetric_emp | 5.00 | 0.09 | 0.02 | 0.02 | 1.14 | 0.98 | 0.92 |
| yahoo item | mix_qmetric_emp | 7.00 | 0.26 | 0.05 | 0.05 | 1.32 | 0.96 | 0.77 |
| yahoo item | mix_qmetric_emp | 9.00 | 1.13 | 0.19 | 0.17 | 1.69 | 0.88 | 0.34 |
| yahoo item | mix_qmetric_emp | 10.00 | 4.00 | 0.86 | 0.66 | 1.99 | 0.64 | 0.05 |
| yahoo item | nonpar_fit | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| yahoo item | nonpar_fit | 3.00 | 0.03 | 0.01 | 0.01 | 1.04 | 0.99 | 0.97 |
| yahoo item | nonpar_fit | 5.00 | 0.09 | 0.03 | 0.03 | 1.25 | 0.98 | 0.91 |
| yahoo item | nonpar_fit | 7.00 | 0.27 | 0.06 | 0.06 | 1.44 | 0.95 | 0.76 |
| yahoo item | nonpar_fit | 9.00 | 1.13 | 0.22 | 0.19 | 1.74 | 0.86 | 0.34 |
| yahoo item | nonpar_fit | 10.00 | 4.01 | 0.98 | 0.74 | 1.97 | 0.60 | 0.05 |
| yahoo item | normal | 1.00 | 0.01 | 1.18 | 0.90 | 1.76 | 0.51 | 0.99 |
| yahoo item | normal | 3.00 | 0.02 | 1.36 | 1.05 | 1.68 | 0.46 | 0.98 |
| yahoo item | normal | 5.00 | 0.06 | 2.05 | 1.43 | 1.78 | 0.38 | 0.94 |
| yahoo item | normal | 7.00 | 0.19 | 3.14 | 1.99 | 1.81 | 0.26 | 0.83 |
| yahoo item | normal | 9.00 | 0.95 | 7.06 | 3.51 | 1.40 | 0.07 | 0.40 |
| yahoo item | normal | 10.00 | 4.10 | 13.29 | 4.94 | 1.16 | 0.02 | 0.06 |
| yahoo item | oracle_pairs | 1.00 | – | – | – | – | – | – |
| yahoo item | oracle_pairs | 3.00 | – | – | – | – | – | – |
| yahoo item | oracle_pairs | 5.00 | – | – | – | – | – | – |
| yahoo item | oracle_pairs | 7.00 | – | – | – | – | – | – |
| yahoo item | oracle_pairs | 9.00 | 3.40 | 3.40 | 2.62 | 0.23 | 0.00 | 0.04 |
| yahoo item | oracle_pairs | 10.00 | 6.85 | 6.85 | 4.23 | 0.26 | 0.00 | 0.00 |
| yahoo item | scale_fit | 1.00 | 0.01 | 0.01 | 0.01 | 0.99 | 0.99 | 0.99 |
| yahoo item | scale_fit | 3.00 | 0.03 | 0.01 | 0.01 | 1.03 | 0.99 | 0.97 |
| yahoo item | scale_fit | 5.00 | 0.09 | 0.03 | 0.03 | 1.24 | 0.98 | 0.91 |
| yahoo item | scale_fit | 7.00 | 0.27 | 0.07 | 0.06 | 1.46 | 0.95 | 0.76 |
| yahoo item | scale_fit | 9.00 | 1.13 | 0.22 | 0.19 | 1.72 | 0.86 | 0.34 |
| yahoo item | scale_fit | 10.00 | 4.00 | 0.98 | 0.74 | 1.98 | 0.61 | 0.05 |

### T10. Partial reads: rows, and whole-cluster rows over the reader's (gain; min and max over seeds), parameters chosen on training queries

| queries | method | recall | rows | gain | gmin | gmax | clusters | seeds |
|---|---|---|---|---|---|---|---|---|
| yahoo item | keyshell_exact | 0.90 | 10.0k | 1.33 | 1.33 | 1.33 | – | 1.00 |
| yahoo item | law_global[key] | 0.90 | 11.4k | 1.17 | 1.17 | 1.17 | 6.85 | 1.00 |
| yahoo item | law_global[p16] | 0.90 | 698.03 | 19.01 | 19.01 | 19.01 | 11.28 | 1.00 |
| yahoo item | law_global[qmetric] | 0.90 | 11.5k | 1.15 | 1.15 | 1.15 | 29.13 | 1.00 |
| yahoo item | law_inorder[key] | 0.90 | 11.9k | 1.11 | 1.11 | 1.11 | 6.69 | 1.00 |
| yahoo item | law_inorder[p16] | 0.90 | 1.2k | 11.34 | 11.34 | 11.34 | 8.59 | 1.00 |
| yahoo item | law_inorder[qmetric] | 0.90 | 10.8k | 1.23 | 1.23 | 1.23 | 11.04 | 1.00 |
| yahoo item | outer_f[key] | 0.90 | 13.1k | 1.01 | 1.01 | 1.01 | 7.86 | 1.00 |
| yahoo item | outer_f[qmetric] | 0.90 | 13.2k | 1.01 | 1.01 | 1.01 | 8.66 | 1.00 |
| yahoo item | shells8[key] | 0.90 | 12.8k | 1.03 | 1.03 | 1.03 | 8.91 | 1.00 |
| yahoo item | shells8[qmetric] | 0.90 | 12.7k | 1.04 | 1.04 | 1.04 | 11.73 | 1.00 |
| yahoo item | whole | 0.90 | 13.3k | 1.00 | 1.00 | 1.00 | 6.51 | 1.00 |
| yahoo item | whole_global[normal] | 0.90 | 10.6k | 1.25 | 1.25 | 1.25 | 5.26 | 1.00 |
| yahoo item | keyshell_exact | 0.95 | 18.8k | 1.33 | 1.33 | 1.33 | – | 1.00 |
| yahoo item | law_global[key] | 0.95 | 20.6k | 1.21 | 1.21 | 1.21 | 12.63 | 1.00 |
| yahoo item | law_global[p16] | 0.95 | 1.5k | 16.13 | 16.13 | 16.13 | 18.09 | 1.00 |
| yahoo item | law_global[qmetric] | 0.95 | 20.0k | 1.25 | 1.25 | 1.25 | 47.53 | 1.00 |
| yahoo item | law_inorder[key] | 0.95 | 20.2k | 1.23 | 1.23 | 1.23 | 13.83 | 1.00 |
| yahoo item | law_inorder[p16] | 0.95 | 3.4k | 7.43 | 7.43 | 7.43 | 13.83 | 1.00 |
| yahoo item | law_inorder[qmetric] | 0.95 | 20.7k | 1.20 | 1.20 | 1.20 | 13.77 | 1.00 |
| yahoo item | outer_f[key] | 0.95 | 23.7k | 1.05 | 1.05 | 1.05 | 14.45 | 1.00 |
| yahoo item | outer_f[qmetric] | 0.95 | 29.6k | 0.84 | 0.84 | 0.84 | 21.36 | 1.00 |
| yahoo item | shells8[key] | 0.95 | 22.6k | 1.10 | 1.10 | 1.10 | 15.91 | 1.00 |
| yahoo item | shells8[qmetric] | 0.95 | 23.2k | 1.07 | 1.07 | 1.07 | 20.44 | 1.00 |
| yahoo item | whole | 0.95 | 24.9k | 1.00 | 1.00 | 1.00 | 12.40 | 1.00 |
| yahoo item | whole_global[normal] | 0.95 | 19.4k | 1.29 | 1.29 | 1.29 | 9.77 | 1.00 |
| yahoo item | keyshell_exact | 0.99 | 59.2k | 1.64 | 1.64 | 1.64 | – | 1.00 |
| yahoo item | law_global[key] | 0.99 | 62.8k | 1.55 | 1.55 | 1.55 | 45.72 | 1.00 |
| yahoo item | law_global[p16] | 0.99 | 7.5k | 13.00 | 13.00 | 13.00 | 49.39 | 1.00 |
| yahoo item | law_global[qmetric] | 0.99 | 57.9k | 1.68 | 1.68 | 1.68 | 108.92 | 1.00 |
| yahoo item | outer_f[key] | 0.99 | 85.0k | 1.14 | 1.14 | 1.14 | 50.50 | 1.00 |
| yahoo item | outer_f[qmetric] | 0.99 | 86.9k | 1.12 | 1.12 | 1.12 | 59.75 | 1.00 |
| yahoo item | shells8[key] | 0.99 | 79.6k | 1.22 | 1.22 | 1.22 | 53.17 | 1.00 |
| yahoo item | shells8[qmetric] | 0.99 | 81.6k | 1.19 | 1.19 | 1.19 | 70.50 | 1.00 |
| yahoo item | whole | 0.99 | 97.0k | 1.00 | 1.00 | 1.00 | 49.00 | 1.00 |
| yahoo item | whole_global[normal] | 0.99 | 60.6k | 1.60 | 1.60 | 1.60 | 30.91 | 1.00 |
