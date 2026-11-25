
### glove_pc1000_s0 item (K = 1184)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 3.3 | 135 | 0.2 | 4.1 | 163 | 0.1 |
| centres | 17.4 | 715 | 1.0 | 23.4 | 937 | 0.6 |
| order | 64.8 | 2659 | 3.6 | 101.1 | 4054 | 2.6 |
| spreads | 38.0 | 1561 | 2.1 | 82.4 | 3304 | 2.1 |
| choice | 75.5 | 3099 | 4.2 | 170.4 | 6837 | 4.4 |
| group_basis | 0.0 | 0 | 0.0 | 0.0 | 1 | 0.0 |
| group_rot | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| group_tabs | 0.0 | 0 | 0.0 | 0.0 | 2 | 0.0 |
| open_prelude | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| open_cands | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| open_centre_q2w | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| open_int_step | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| open_width | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| open_tables | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| open_lvsetup | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| open_init | 0.0 | 0 | 0.0 | 0.1 | 3 | 0.0 |
| open_runcl_other | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| open_recycle | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| rows_l0 | 0.0 | 0 | 0.0 | 0.1 | 3 | 0.0 |
| rows_l1 | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| rows_l2 | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| rows_l3 | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| full_ix | 0.0 | 0 | 0.0 | 0.0 | 0 | 0.0 |
| full_direct | 1557.6 | 63929 | 86.6 | 3467.8 | 139100 | 88.8 |
| query | 1798.3 | 73809 | 100.0 | 3905.0 | 156637 | 100.0 |
| unaccounted | 34.6 | 1421 | 1.9 | 53.2 | 2135 | 1.4 |
| unit u (first-level row) | 24.36 ns | |  | 24.93 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 0.0 | 0.0 |
| cands | 0.0 | 3.0 |
| direct | 32.7 | 74.7 |
| index | 0.0 | 0.0 |
| visited | 32.7 | 74.7 |
| groups | 0.0 | 0.0 |
| spreads | 653.4 | 1319.1 |
| full_reads | 38708.7 | 84133.7 |
| full_ix | 0.0 | 0.0 |
| touched | 38709.8 | 84136.9 |
| tables | 0.0 | 0.0 |
| enter_l0 | 0.0 | 3.0 |
| enter_l1 | 0.0 | 0.0 |
| enter_l2 | 0.0 | 0.0 |
| enter_l3 | 0.0 | 0.0 |
| enter_l4 | 0.0 | 0.0 |
| tables_l0 | 0.0 | 0.0 |
| tables_l1 | 0.0 | 0.0 |
| tables_l2 | 0.0 | 0.0 |
| tables_l3 | 0.0 | 0.0 |
| ltab_cyc_l0 | 0.0 | 11.3 |
| ltab_cyc_l1 | 0.0 | 0.0 |
| ltab_cyc_l2 | 0.0 | 0.0 |
| ltab_cyc_l3 | 0.0 | 0.0 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 11 / 0 / 0 / 0 / 87 / 0 | 0 / 10 / 0 / 0 / 0 / 89 / 0 |
| opening per opened cluster (u; µs) | 19; 0.5 | 568; 14.2 |
|   its lines (u) | prelude 2, centre_q2w 3, int_step 4, width 5, tables 0, lvsetup 2, runcl_other 1, recycle 1 | prelude 54, centre_q2w 99, int_step 126, width 192, tables 0, lvsetup 46, runcl_other 26, recycle 26 |
| group set-up per group (u; µs) | 23; 0.6 | 1315; 32.8 |
| a cluster's table per level (u) | 3, 0, 0, 0 | 108, 0, 0, 0 |
| row cost per level (u) | 0.28, 0.02, 0.02, 0.02 | 1.00, 0.02, 0.02, 0.02 |
| init + candidate list per candidate (u) | 0.26 | 1.15 |
| stored vector read (u) | 1.7 | 1.7 |
| centre score per centre (u) | 0.60 | 0.79 |
| time unprofiled, mean of per-query minima (µs) | 1580 | 3439 |

### glove_pc2000_s0 item (K = 592)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 3.0 | 445 | 0.2 | 3.3 | 481 | 0.1 |
| centres | 7.1 | 1045 | 0.4 | 8.6 | 1257 | 0.3 |
| order | 30.9 | 4529 | 1.8 | 47.0 | 6840 | 1.4 |
| spreads | 20.7 | 3032 | 1.2 | 38.3 | 5581 | 1.1 |
| choice | 48.8 | 7148 | 2.8 | 100.3 | 14611 | 3.0 |
| group_basis | 41.6 | 6092 | 2.4 | 80.3 | 11696 | 2.4 |
| group_rot | 22.9 | 3357 | 1.3 | 42.5 | 6192 | 1.3 |
| group_tabs | 41.9 | 6147 | 2.4 | 76.6 | 11160 | 2.3 |
| open_prelude | 4.3 | 632 | 0.2 | 9.5 | 1381 | 0.3 |
| open_cands | 10.8 | 1585 | 0.6 | 21.5 | 3135 | 0.6 |
| open_centre_q2w | 7.7 | 1124 | 0.4 | 15.6 | 2270 | 0.5 |
| open_int_step | 15.5 | 2273 | 0.9 | 30.7 | 4470 | 0.9 |
| open_width | 11.2 | 1646 | 0.6 | 22.8 | 3325 | 0.7 |
| open_tables | 13.0 | 1901 | 0.7 | 23.8 | 3463 | 0.7 |
| open_lvsetup | 8.4 | 1233 | 0.5 | 16.0 | 2337 | 0.5 |
| open_init | 146.7 | 21494 | 8.4 | 265.3 | 38645 | 7.8 |
| open_runcl_other | 5.9 | 863 | 0.3 | 9.3 | 1355 | 0.3 |
| open_recycle | 0.4 | 59 | 0.0 | 0.8 | 114 | 0.0 |
| rows_l0 | 176.4 | 25848 | 10.1 | 356.8 | 51968 | 10.6 |
| rows_l1 | 82.7 | 12116 | 4.7 | 162.0 | 23601 | 4.8 |
| rows_l2 | 56.1 | 8216 | 3.2 | 83.1 | 12101 | 2.5 |
| rows_l3 | 28.7 | 4213 | 1.6 | 36.6 | 5334 | 1.1 |
| full_ix | 32.8 | 4802 | 1.9 | 34.2 | 4978 | 1.0 |
| full_direct | 855.7 | 125398 | 49.0 | 1788.9 | 260593 | 52.9 |
| query | 1744.7 | 255683 | 100.0 | 3379.9 | 492350 | 100.0 |
| unaccounted | 58.1 | 8517 | 3.3 | 99.5 | 14491 | 2.9 |
| unit u (first-level row) | 6.82 ns | |  | 6.86 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 8.6 | 17.8 |
| cands | 25847.8 | 51968.0 |
| direct | 13.3 | 28.8 |
| index | 8.6 | 17.8 |
| visited | 21.9 | 46.6 |
| groups | 5.3 | 10.3 |
| spreads | 476.7 | 868.7 |
| full_reads | 24667.2 | 51261.9 |
| full_ix | 525.6 | 531.5 |
| touched | 49912.6 | 102648.1 |
| tables | 31.0 | 60.1 |
| enter_l0 | 25847.8 | 51968.0 |
| enter_l1 | 2760.9 | 4402.4 |
| enter_l2 | 945.6 | 1037.9 |
| enter_l3 | 583.7 | 620.2 |
| enter_l4 | 155.9 | 161.7 |
| tables_l0 | 8.6 | 17.8 |
| tables_l1 | 8.6 | 17.7 |
| tables_l2 | 7.8 | 15.1 |
| tables_l3 | 5.9 | 9.3 |
| ltab_cyc_l0 | 14100.8 | 27299.6 |
| ltab_cyc_l1 | 18157.1 | 37559.0 |
| ltab_cyc_l2 | 47997.1 | 90855.3 |
| ltab_cyc_l3 | 34712.6 | 54339.1 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 6 / 6 / 4 / 9 / 51 / 20 | 0 / 6 / 6 / 4 / 8 / 54 / 19 |
| opening per opened cluster (u; µs) | 1130; 7.7 | 1052; 7.2 |
|   its lines (u) | prelude 73, centre_q2w 130, int_step 264, width 191, tables 221, lvsetup 143, runcl_other 100, recycle 7 | prelude 78, centre_q2w 128, int_step 251, width 187, tables 195, lvsetup 131, runcl_other 76, recycle 6 |
| group set-up per group (u; µs) | 2939; 20.1 | 2832; 19.4 |
| a cluster's table per level (u) | 114, 148, 428, 410 | 107, 147, 418, 404 |
| row cost per level (u) | 1.00, 4.39, 8.69, 7.22 | 1.00, 5.36, 11.66, 8.60 |
| init + candidate list per candidate (u) | 0.89 | 0.80 |
| stored vector read (u) | 5.3 | 5.2 |
| centre score per centre (u) | 1.77 | 2.12 |
| time unprofiled, mean of per-query minima (µs) | 1510 | 2923 |

### glove_pc4000_s0 item (K = 296)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 3.2 | 484 | 0.2 | 4.2 | 630 | 0.1 |
| centres | 5.5 | 844 | 0.3 | 7.3 | 1099 | 0.2 |
| order | 15.2 | 2331 | 0.8 | 25.2 | 3779 | 0.7 |
| spreads | 18.0 | 2767 | 0.9 | 33.6 | 5045 | 0.9 |
| choice | 41.0 | 6289 | 2.0 | 87.6 | 13142 | 2.3 |
| group_basis | 111.3 | 17084 | 5.5 | 238.4 | 35775 | 6.2 |
| group_rot | 45.0 | 6905 | 2.2 | 94.4 | 14165 | 2.4 |
| group_tabs | 114.9 | 17634 | 5.7 | 230.4 | 34567 | 6.0 |
| open_prelude | 7.8 | 1199 | 0.4 | 17.6 | 2642 | 0.5 |
| open_cands | 31.2 | 4786 | 1.5 | 65.9 | 9890 | 1.7 |
| open_centre_q2w | 13.5 | 2075 | 0.7 | 29.2 | 4376 | 0.8 |
| open_int_step | 27.5 | 4227 | 1.4 | 59.6 | 8935 | 1.5 |
| open_width | 25.9 | 3980 | 1.3 | 51.3 | 7692 | 1.3 |
| open_tables | 2.5 | 386 | 0.1 | 0.0 | 0 | 0.0 |
| open_lvsetup | 16.3 | 2496 | 0.8 | 32.0 | 4795 | 0.8 |
| open_init | 357.2 | 54819 | 17.7 | 689.0 | 103374 | 17.8 |
| open_runcl_other | 9.7 | 1481 | 0.5 | 17.7 | 2657 | 0.5 |
| open_recycle | 0.6 | 86 | 0.0 | 1.2 | 181 | 0.0 |
| rows_l0 | 452.4 | 69423 | 22.4 | 969.0 | 145389 | 25.0 |
| rows_l1 | 225.1 | 34541 | 11.1 | 463.0 | 69460 | 12.0 |
| rows_l2 | 155.2 | 23822 | 7.7 | 236.3 | 35448 | 6.1 |
| rows_l3 | 83.4 | 12805 | 4.1 | 106.0 | 15904 | 2.7 |
| full_ix | 117.5 | 18031 | 5.8 | 132.9 | 19943 | 3.4 |
| full_direct | 14.3 | 2192 | 0.7 | 38.1 | 5710 | 1.0 |
| query | 2020.1 | 310027 | 100.0 | 3870.4 | 580683 | 100.0 |
| unaccounted | 108.1 | 16585 | 5.3 | 219.1 | 32868 | 5.7 |
| unit u (first-level row) | 6.52 ns | |  | 6.67 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 15.4 | 33.2 |
| cands | 69422.9 | 145389.5 |
| direct | 0.2 | 0.5 |
| index | 15.4 | 33.2 |
| visited | 15.6 | 33.7 |
| groups | 13.5 | 28.5 |
| spreads | 371.6 | 663.5 |
| full_reads | 2142.6 | 2760.1 |
| full_ix | 1779.0 | 1799.2 |
| touched | 69752.7 | 146243.3 |
| tables | 57.0 | 115.9 |
| enter_l0 | 69422.9 | 145389.5 |
| enter_l1 | 7978.2 | 12701.4 |
| enter_l2 | 3134.3 | 3439.6 |
| enter_l3 | 1957.1 | 2075.4 |
| enter_l4 | 520.8 | 540.7 |
| tables_l0 | 15.4 | 33.2 |
| tables_l1 | 15.4 | 33.1 |
| tables_l2 | 14.7 | 30.2 |
| tables_l3 | 11.5 | 19.1 |
| ltab_cyc_l0 | 20672.3 | 43327.8 |
| ltab_cyc_l1 | 29478.6 | 64422.3 |
| ltab_cyc_l2 | 115782.5 | 237967.5 |
| ltab_cyc_l3 | 80656.6 | 136117.7 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 4 / 13 / 5 / 19 / 7 / 45 | 0 / 4 / 15 / 5 / 20 / 4 / 46 |
| opening per opened cluster (u; µs) | 1034; 6.7 | 943; 6.3 |
|   its lines (u) | prelude 78, centre_q2w 135, int_step 274, width 258, tables 25, lvsetup 162, runcl_other 96, recycle 6 | prelude 80, centre_q2w 132, int_step 269, width 232, tables 0, lvsetup 145, runcl_other 80, recycle 5 |
| group set-up per group (u; µs) | 3074; 20.0 | 2966; 19.8 |
| a cluster's table per level (u) | 98, 140, 578, 514 | 93, 139, 563, 510 |
| row cost per level (u) | 1.00, 4.33, 7.60, 6.54 | 1.00, 5.47, 10.31, 7.66 |
| init + candidate list per candidate (u) | 0.86 | 0.78 |
| stored vector read (u) | 9.4 | 9.3 |
| centre score per centre (u) | 2.85 | 3.71 |
| time unprofiled, mean of per-query minima (µs) | 1642 | 3014 |

### laion_pc1000_s0 image (K = 999)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 3.9 | 564 | 0.6 | 4.1 | 594 | 0.4 |
| centres | 41.9 | 5979 | 6.1 | 43.9 | 6350 | 4.2 |
| order | 20.8 | 2976 | 3.1 | 25.8 | 3722 | 2.5 |
| spreads | 35.2 | 5031 | 5.2 | 58.1 | 8401 | 5.6 |
| choice | 20.6 | 2941 | 3.0 | 39.7 | 5733 | 3.8 |
| group_basis | 36.5 | 5211 | 5.3 | 51.6 | 7451 | 5.0 |
| group_rot | 38.9 | 5552 | 5.7 | 48.3 | 6979 | 4.6 |
| group_tabs | 20.8 | 2970 | 3.0 | 27.5 | 3973 | 2.6 |
| open_prelude | 3.6 | 521 | 0.5 | 8.3 | 1195 | 0.8 |
| open_cands | 5.5 | 787 | 0.8 | 9.2 | 1336 | 0.9 |
| open_centre_q2w | 9.3 | 1331 | 1.4 | 19.4 | 2800 | 1.9 |
| open_int_step | 11.4 | 1626 | 1.7 | 24.8 | 3577 | 2.4 |
| open_width | 9.8 | 1407 | 1.4 | 19.4 | 2803 | 1.9 |
| open_tables | 42.6 | 6077 | 6.2 | 74.8 | 10813 | 7.2 |
| open_lvsetup | 5.7 | 819 | 0.8 | 10.7 | 1553 | 1.0 |
| open_init | 53.8 | 7683 | 7.9 | 94.1 | 13603 | 9.1 |
| open_runcl_other | 4.1 | 585 | 0.6 | 6.2 | 897 | 0.6 |
| open_recycle | 0.6 | 82 | 0.1 | 1.1 | 156 | 0.1 |
| rows_l0 | 59.7 | 8518 | 8.7 | 126.5 | 18282 | 12.2 |
| rows_l1 | 23.4 | 3347 | 3.4 | 43.6 | 6299 | 4.2 |
| rows_l2 | 28.2 | 4033 | 4.1 | 43.4 | 6273 | 4.2 |
| rows_l3 | 33.2 | 4736 | 4.9 | 51.0 | 7362 | 4.9 |
| rows_l4 | 33.2 | 4742 | 4.9 | 44.4 | 6415 | 4.3 |
| rows_l5 | 28.6 | 4090 | 4.2 | 33.2 | 4801 | 3.2 |
| full_ix | 50.4 | 7197 | 7.4 | 52.0 | 7517 | 5.0 |
| full_direct | 31.6 | 4510 | 4.6 | 46.0 | 6643 | 4.4 |
| query | 683.4 | 97581 | 100.0 | 1040.1 | 150282 | 100.0 |
| unaccounted | 27.1 | 3867 | 4.0 | 32.7 | 4728 | 3.1 |
| unit u (first-level row) | 7.00 ns | |  | 6.92 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 7.3 | 15.7 |
| cands | 8518.0 | 18282.5 |
| direct | 0.4 | 0.6 |
| index | 7.3 | 15.7 |
| visited | 7.7 | 16.4 |
| groups | 1.7 | 2.2 |
| spreads | 237.6 | 373.8 |
| full_reads | 586.4 | 688.7 |
| full_ix | 323.4 | 329.6 |
| touched | 8785.5 | 18641.7 |
| tables | 31.8 | 59.8 |
| enter_l0 | 8518.0 | 18282.5 |
| enter_l1 | 1157.1 | 1702.0 |
| enter_l2 | 770.9 | 948.1 |
| enter_l3 | 765.0 | 941.8 |
| enter_l4 | 433.4 | 497.2 |
| enter_l5 | 204.9 | 222.6 |
| enter_l6 | 81.7 | 87.7 |
| tables_l0 | 7.3 | 15.7 |
| tables_l1 | 5.9 | 12.0 |
| tables_l2 | 5.2 | 9.7 |
| tables_l3 | 5.2 | 9.7 |
| tables_l4 | 4.6 | 7.8 |
| tables_l5 | 3.6 | 4.9 |
| ltab_cyc_l0 | 9901.8 | 21243.8 |
| ltab_cyc_l1 | 8855.8 | 17802.0 |
| ltab_cyc_l2 | 16600.9 | 29029.3 |
| ltab_cyc_l3 | 26384.7 | 43129.2 |
| ltab_cyc_l4 | 32446.0 | 50989.6 |
| ltab_cyc_l5 | 38750.3 | 52358.4 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 1 / 17 / 14 / 13 / 9 / 12 / 30 | 0 / 16 / 12 / 16 / 10 / 9 / 33 |
| opening per opened cluster (u; µs) | 1717; 12.0 | 1513; 10.5 |
|   its lines (u) | prelude 72, centre_q2w 184, int_step 224, width 194, tables 838, lvsetup 113, runcl_other 81, recycle 11 | prelude 76, centre_q2w 178, int_step 227, width 178, tables 688, lvsetup 99, runcl_other 57, recycle 10 |
| group set-up per group (u; µs) | 8212; 57.5 | 8295; 57.4 |
| a cluster's table per level (u) | 93, 102, 219, 348, 476, 728 | 93, 102, 207, 307, 450, 733 |
| row cost per level (u) | 1.00, 2.89, 5.23, 6.19, 10.94, 19.96 | 1.00, 3.70, 6.62, 7.82, 12.90, 21.57 |
| init + candidate list per candidate (u) | 0.99 | 0.82 |
| stored vector read (u) | 20.0 | 20.6 |
| centre score per centre (u) | 5.99 | 6.36 |
| time unprofiled, mean of per-query minima (µs) | 663 | 949 |

### laion_pc1000_s0 text (K = 999)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 4.5 | 599 | 0.2 | 4.9 | 673 | 0.1 |
| centres | 47.1 | 6301 | 2.1 | 61.1 | 8368 | 1.6 |
| order | 41.0 | 5481 | 1.8 | 60.3 | 8256 | 1.6 |
| spreads | 79.8 | 10678 | 3.5 | 148.9 | 20388 | 3.8 |
| choice | 63.9 | 8544 | 2.8 | 118.3 | 16200 | 3.1 |
| group_basis | 103.1 | 13781 | 4.6 | 130.5 | 17869 | 3.4 |
| group_rot | 88.5 | 11838 | 3.9 | 118.0 | 16160 | 3.1 |
| group_tabs | 48.7 | 6514 | 2.2 | 68.9 | 9439 | 1.8 |
| open_prelude | 12.4 | 1660 | 0.6 | 26.6 | 3648 | 0.7 |
| open_cands | 15.8 | 2115 | 0.7 | 26.3 | 3608 | 0.7 |
| open_centre_q2w | 36.5 | 4886 | 1.6 | 65.6 | 8981 | 1.7 |
| open_int_step | 37.0 | 4947 | 1.6 | 75.0 | 10278 | 1.9 |
| open_width | 30.1 | 4028 | 1.3 | 62.4 | 8546 | 1.6 |
| open_tables | 186.1 | 24894 | 8.3 | 379.6 | 51981 | 9.8 |
| open_lvsetup | 22.2 | 2962 | 1.0 | 47.6 | 6520 | 1.2 |
| open_init | 136.4 | 18239 | 6.1 | 245.6 | 33641 | 6.4 |
| open_runcl_other | 13.0 | 1733 | 0.6 | 22.7 | 3103 | 0.6 |
| open_recycle | 1.2 | 165 | 0.1 | 2.6 | 358 | 0.1 |
| rows_l0 | 185.8 | 24847 | 8.3 | 386.6 | 52943 | 10.0 |
| rows_l1 | 158.7 | 21228 | 7.1 | 295.5 | 40469 | 7.6 |
| rows_l2 | 150.4 | 20110 | 6.7 | 310.0 | 42452 | 8.0 |
| rows_l3 | 186.5 | 24936 | 8.3 | 395.5 | 54168 | 10.2 |
| rows_l4 | 183.4 | 24531 | 8.2 | 321.5 | 44031 | 8.3 |
| rows_l5 | 91.6 | 12248 | 4.1 | 116.6 | 15968 | 3.0 |
| full_ix | 168.4 | 22523 | 7.5 | 162.9 | 22307 | 4.2 |
| full_direct | 106.6 | 14256 | 4.7 | 140.1 | 19183 | 3.6 |
| query | 2250.7 | 300988 | 100.0 | 3868.0 | 529730 | 100.0 |
| unaccounted | 49.2 | 6577 | 2.2 | 70.5 | 9656 | 1.8 |
| unit u (first-level row) | 7.48 ns | |  | 7.30 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 23.1 | 50.0 |
| cands | 24847.0 | 52943.3 |
| direct | 1.4 | 2.1 |
| index | 23.1 | 50.0 |
| visited | 24.5 | 52.2 |
| groups | 3.2 | 4.4 |
| spreads | 504.8 | 949.7 |
| full_reads | 1341.7 | 1630.5 |
| full_ix | 626.6 | 643.0 |
| touched | 25563.3 | 53942.8 |
| tables | 126.9 | 265.6 |
| enter_l0 | 24847.0 | 52943.3 |
| enter_l1 | 6814.5 | 14828.3 |
| enter_l2 | 2876.1 | 5369.3 |
| enter_l3 | 2874.2 | 5367.3 |
| enter_l4 | 1618.8 | 2549.7 |
| enter_l5 | 595.1 | 658.4 |
| enter_l6 | 247.9 | 264.2 |
| tables_l0 | 23.1 | 50.0 |
| tables_l1 | 23.1 | 49.9 |
| tables_l2 | 22.8 | 49.1 |
| tables_l3 | 22.8 | 49.1 |
| tables_l4 | 21.8 | 46.3 |
| tables_l5 | 13.4 | 21.1 |
| ltab_cyc_l0 | 30541.7 | 63696.7 |
| ltab_cyc_l1 | 34104.8 | 75936.5 |
| ltab_cyc_l2 | 64803.7 | 131488.1 |
| ltab_cyc_l3 | 99241.9 | 198049.6 |
| ltab_cyc_l4 | 130705.7 | 256652.3 |
| ltab_cyc_l5 | 133110.2 | 212743.0 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 10 / 11 / 15 / 7 / 12 / 42 | 0 / 10 / 8 / 18 / 7 / 8 / 47 |
| opening per opened cluster (u; µs) | 1959; 14.6 | 1868; 13.6 |
|   its lines (u) | prelude 72, centre_q2w 211, int_step 214, width 174, tables 1077, lvsetup 128, runcl_other 75, recycle 7 | prelude 73, centre_q2w 180, int_step 206, width 171, tables 1040, lvsetup 130, runcl_other 62, recycle 7 |
| group set-up per group (u; µs) | 9971; 74.6 | 9844; 71.9 |
| a cluster's table per level (u) | 84, 94, 182, 278, 382, 635 | 83, 99, 175, 264, 362, 658 |
| row cost per level (u) | 1.00, 3.12, 6.99, 8.68, 15.15, 20.58 | 1.00, 2.73, 7.91, 10.09, 17.27, 24.25 |
| init + candidate list per candidate (u) | 0.82 | 0.70 |
| stored vector read (u) | 27.4 | 25.4 |
| centre score per centre (u) | 6.31 | 8.38 |
| time unprofiled, mean of per-query minima (µs) | 1911 | 3321 |

### laion_pc2000_s0 image (K = 500)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 5.0 | 668 | 0.5 | 4.3 | 635 | 0.3 |
| centres | 36.7 | 4951 | 3.6 | 28.7 | 4281 | 2.3 |
| order | 18.7 | 2521 | 1.8 | 17.8 | 2657 | 1.4 |
| spreads | 39.9 | 5372 | 3.9 | 51.1 | 7616 | 4.0 |
| choice | 24.3 | 3280 | 2.4 | 37.7 | 5606 | 3.0 |
| group_basis | 51.8 | 6986 | 5.1 | 57.5 | 8569 | 4.5 |
| group_rot | 56.4 | 7600 | 5.6 | 56.3 | 8389 | 4.4 |
| group_tabs | 30.0 | 4050 | 3.0 | 31.9 | 4752 | 2.5 |
| open_prelude | 3.8 | 510 | 0.4 | 7.4 | 1099 | 0.6 |
| open_cands | 8.8 | 1189 | 0.9 | 12.3 | 1834 | 1.0 |
| open_centre_q2w | 8.7 | 1171 | 0.9 | 16.0 | 2378 | 1.3 |
| open_int_step | 12.8 | 1730 | 1.3 | 21.8 | 3249 | 1.7 |
| open_width | 11.0 | 1480 | 1.1 | 17.6 | 2615 | 1.4 |
| open_tables | 48.0 | 6475 | 4.7 | 69.2 | 10302 | 5.5 |
| open_lvsetup | 7.4 | 1004 | 0.7 | 10.9 | 1616 | 0.9 |
| open_init | 99.7 | 13436 | 9.8 | 157.3 | 23418 | 12.4 |
| open_runcl_other | 5.9 | 794 | 0.6 | 6.8 | 1015 | 0.5 |
| open_recycle | 0.9 | 118 | 0.1 | 1.0 | 154 | 0.1 |
| rows_l0 | 100.4 | 13536 | 9.9 | 198.8 | 29606 | 15.7 |
| rows_l1 | 38.9 | 5243 | 3.8 | 57.9 | 8622 | 4.6 |
| rows_l2 | 51.5 | 6947 | 5.1 | 63.6 | 9477 | 5.0 |
| rows_l3 | 63.1 | 8502 | 6.2 | 73.7 | 10978 | 5.8 |
| rows_l4 | 65.1 | 8775 | 6.4 | 67.8 | 10093 | 5.3 |
| rows_l5 | 64.2 | 8658 | 6.3 | 57.1 | 8507 | 4.5 |
| full_ix | 125.6 | 16929 | 12.4 | 105.8 | 15748 | 8.3 |
| full_direct | 0.8 | 114 | 0.1 | 1.0 | 143 | 0.1 |
| query | 1015.9 | 136914 | 100.0 | 1269.4 | 189024 | 100.0 |
| unaccounted | 34.1 | 4597 | 3.4 | 34.8 | 5188 | 2.7 |
| unit u (first-level row) | 7.42 ns | |  | 6.72 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 6.2 | 13.4 |
| cands | 13535.6 | 29605.9 |
| direct | 0.0 | 0.0 |
| index | 6.2 | 13.4 |
| visited | 6.2 | 13.4 |
| groups | 1.8 | 2.4 |
| spreads | 211.9 | 329.0 |
| full_reads | 648.7 | 662.5 |
| full_ix | 636.6 | 650.4 |
| touched | 13547.8 | 29618.3 |
| tables | 27.4 | 51.2 |
| enter_l0 | 13535.6 | 29605.9 |
| enter_l1 | 2060.6 | 2869.9 |
| enter_l2 | 1489.7 | 1788.1 |
| enter_l3 | 1479.7 | 1777.6 |
| enter_l4 | 879.5 | 1005.2 |
| enter_l5 | 426.9 | 465.9 |
| enter_l6 | 172.6 | 186.0 |
| tables_l0 | 6.2 | 13.4 |
| tables_l1 | 5.0 | 10.1 |
| tables_l2 | 4.4 | 8.1 |
| tables_l3 | 4.4 | 8.1 |
| tables_l4 | 4.1 | 6.8 |
| tables_l5 | 3.4 | 4.6 |
| ltab_cyc_l0 | 11878.2 | 19439.2 |
| ltab_cyc_l1 | 10497.8 | 17983.8 |
| ltab_cyc_l2 | 20445.3 | 27304.0 |
| ltab_cyc_l3 | 31219.5 | 41063.6 |
| ltab_cyc_l4 | 39422.6 | 50423.5 |
| ltab_cyc_l5 | 50199.5 | 55563.8 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 12 / 14 / 10 / 11 / 12 / 38 | 0 / 11 / 11 / 12 / 13 / 8 / 41 |
| opening per opened cluster (u; µs) | 2143; 15.9 | 1669; 11.2 |
|   its lines (u) | prelude 82, centre_q2w 189, int_step 279, width 239, tables 1045, lvsetup 162, runcl_other 128, recycle 19 | prelude 82, centre_q2w 177, int_step 242, width 195, tables 766, lvsetup 120, runcl_other 76, recycle 11 |
| group set-up per group (u; µs) | 10323; 76.6 | 8954; 60.1 |
| a cluster's table per level (u) | 123, 135, 300, 459, 622, 963 | 103, 127, 240, 361, 526, 851 |
| row cost per level (u) | 1.00, 2.54, 4.66, 5.75, 9.98, 20.28 | 1.00, 3.00, 5.30, 6.18, 10.04, 18.26 |
| init + candidate list per candidate (u) | 1.08 | 0.85 |
| stored vector read (u) | 26.3 | 24.0 |
| centre score per centre (u) | 9.90 | 8.56 |
| time unprofiled, mean of per-query minima (µs) | 732 | 1045 |

### laion_pc2000_s0 text (K = 500)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 5.4 | 790 | 0.2 | 6.1 | 884 | 0.1 |
| centres | 26.4 | 3875 | 1.0 | 34.7 | 5001 | 0.8 |
| order | 25.3 | 3712 | 1.0 | 39.1 | 5634 | 0.9 |
| spreads | 84.1 | 12334 | 3.3 | 152.9 | 22060 | 3.4 |
| choice | 65.3 | 9581 | 2.5 | 127.3 | 18357 | 2.8 |
| group_basis | 94.0 | 13794 | 3.7 | 144.9 | 20905 | 3.2 |
| group_rot | 96.2 | 14114 | 3.8 | 134.1 | 19338 | 3.0 |
| group_tabs | 53.3 | 7817 | 2.1 | 77.9 | 11230 | 1.7 |
| open_prelude | 14.0 | 2059 | 0.5 | 30.8 | 4440 | 0.7 |
| open_cands | 19.7 | 2883 | 0.8 | 35.6 | 5135 | 0.8 |
| open_centre_q2w | 31.3 | 4585 | 1.2 | 62.7 | 9040 | 1.4 |
| open_int_step | 41.1 | 6033 | 1.6 | 85.5 | 12336 | 1.9 |
| open_width | 34.5 | 5062 | 1.3 | 69.9 | 10084 | 1.5 |
| open_tables | 177.2 | 25987 | 6.9 | 344.8 | 49729 | 7.6 |
| open_lvsetup | 22.7 | 3332 | 0.9 | 46.6 | 6728 | 1.0 |
| open_init | 253.0 | 37107 | 9.9 | 487.2 | 70269 | 10.7 |
| open_runcl_other | 17.0 | 2493 | 0.7 | 28.0 | 4033 | 0.6 |
| open_recycle | 1.5 | 222 | 0.1 | 2.7 | 393 | 0.1 |
| rows_l0 | 353.7 | 51875 | 13.8 | 740.5 | 106802 | 16.3 |
| rows_l1 | 167.7 | 24593 | 6.5 | 341.2 | 49216 | 7.5 |
| rows_l2 | 173.3 | 25421 | 6.8 | 337.5 | 48682 | 7.4 |
| rows_l3 | 222.1 | 32575 | 8.7 | 418.5 | 60358 | 9.2 |
| rows_l4 | 191.3 | 28060 | 7.5 | 331.8 | 47853 | 7.3 |
| rows_l5 | 102.5 | 15037 | 4.0 | 129.7 | 18713 | 2.9 |
| full_ix | 227.7 | 33400 | 8.9 | 233.8 | 33716 | 5.2 |
| full_direct | 1.9 | 274 | 0.1 | 3.3 | 473 | 0.1 |
| query | 2564.1 | 376111 | 100.0 | 4538.9 | 654671 | 100.0 |
| unaccounted | 51.5 | 7560 | 2.0 | 79.2 | 11426 | 1.7 |
| unit u (first-level row) | 6.82 ns | |  | 6.93 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 25.9 | 53.6 |
| cands | 51875.3 | 106801.7 |
| direct | 0.0 | 0.0 |
| index | 25.9 | 53.6 |
| visited | 25.9 | 53.6 |
| groups | 3.5 | 4.8 |
| spreads | 531.4 | 974.6 |
| full_reads | 1297.6 | 1324.5 |
| full_ix | 1284.4 | 1310.6 |
| touched | 51889.2 | 106816.1 |
| tables | 125.4 | 253.6 |
| enter_l0 | 51875.3 | 106801.7 |
| enter_l1 | 8017.3 | 15437.1 |
| enter_l2 | 3897.8 | 6016.2 |
| enter_l3 | 3897.5 | 6015.8 |
| enter_l4 | 2513.4 | 3243.9 |
| enter_l5 | 1198.5 | 1280.7 |
| enter_l6 | 514.1 | 540.1 |
| tables_l0 | 25.9 | 53.6 |
| tables_l1 | 24.1 | 50.5 |
| tables_l2 | 22.0 | 45.7 |
| tables_l3 | 22.0 | 45.7 |
| tables_l4 | 20.0 | 40.6 |
| tables_l5 | 11.3 | 17.3 |
| ltab_cyc_l0 | 35117.6 | 71045.4 |
| ltab_cyc_l1 | 41967.6 | 87244.0 |
| ltab_cyc_l2 | 65131.7 | 126766.0 |
| ltab_cyc_l3 | 97491.4 | 187304.1 |
| ltab_cyc_l4 | 125072.1 | 240782.4 |
| ltab_cyc_l5 | 119426.3 | 173354.8 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 8 / 9 / 13 / 11 / 9 / 47 | 0 / 8 / 8 / 15 / 12 / 5 / 51 |
| opening per opened cluster (u; µs) | 1922; 13.1 | 1804; 12.5 |
|   its lines (u) | prelude 80, centre_q2w 177, int_step 233, width 195, tables 1004, lvsetup 129, runcl_other 96, recycle 9 | prelude 83, centre_q2w 169, int_step 230, width 188, tables 927, lvsetup 125, runcl_other 75, recycle 7 |
| group set-up per group (u; µs) | 10140; 69.1 | 10821; 75.0 |
| a cluster's table per level (u) | 95, 122, 207, 309, 438, 738 | 91, 119, 191, 281, 408, 689 |
| row cost per level (u) | 1.00, 3.07, 6.52, 8.36, 11.16, 12.55 | 1.00, 3.19, 8.09, 10.03, 14.75, 14.61 |
| init + candidate list per candidate (u) | 0.77 | 0.71 |
| stored vector read (u) | 26.0 | 25.8 |
| centre score per centre (u) | 7.75 | 10.00 |
| time unprofiled, mean of per-query minima (µs) | 2159 | 3732 |

### laion_pc4000_s0 image (K = 250)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 4.3 | 715 | 0.4 | 4.5 | 739 | 0.3 |
| centres | 13.5 | 2242 | 1.1 | 14.7 | 2403 | 0.8 |
| order | 11.0 | 1824 | 0.9 | 14.7 | 2399 | 0.8 |
| spreads | 29.8 | 4935 | 2.5 | 42.7 | 6972 | 2.4 |
| choice | 19.1 | 3159 | 1.6 | 36.8 | 5998 | 2.1 |
| group_basis | 51.3 | 8490 | 4.3 | 67.5 | 11004 | 3.9 |
| group_rot | 46.9 | 7763 | 3.9 | 61.0 | 9945 | 3.5 |
| group_tabs | 26.9 | 4449 | 2.2 | 35.7 | 5815 | 2.0 |
| open_prelude | 2.7 | 439 | 0.2 | 6.6 | 1081 | 0.4 |
| open_cands | 9.5 | 1569 | 0.8 | 16.0 | 2608 | 0.9 |
| open_centre_q2w | 7.3 | 1214 | 0.6 | 15.1 | 2461 | 0.9 |
| open_int_step | 9.6 | 1582 | 0.8 | 19.1 | 3119 | 1.1 |
| open_width | 8.4 | 1390 | 0.7 | 15.3 | 2499 | 0.9 |
| open_tables | 35.7 | 5907 | 3.0 | 57.7 | 9415 | 3.3 |
| open_lvsetup | 6.6 | 1101 | 0.6 | 10.6 | 1724 | 0.6 |
| open_init | 154.7 | 25608 | 12.9 | 275.3 | 44900 | 15.8 |
| open_runcl_other | 5.3 | 884 | 0.4 | 8.0 | 1305 | 0.5 |
| open_recycle | 0.6 | 104 | 0.1 | 1.0 | 163 | 0.1 |
| rows_l0 | 146.1 | 24196 | 12.2 | 313.8 | 51185 | 18.0 |
| rows_l1 | 57.3 | 9494 | 4.8 | 92.0 | 15000 | 5.3 |
| rows_l2 | 65.5 | 10838 | 5.5 | 86.3 | 14076 | 4.9 |
| rows_l3 | 82.0 | 13581 | 6.9 | 107.8 | 17587 | 6.2 |
| rows_l4 | 90.3 | 14943 | 7.5 | 108.7 | 17725 | 6.2 |
| rows_l5 | 87.8 | 14536 | 7.3 | 97.0 | 15828 | 5.6 |
| full_ix | 192.1 | 31809 | 16.1 | 199.9 | 32603 | 11.4 |
| full_direct | 1.9 | 312 | 0.2 | 3.2 | 518 | 0.2 |
| query | 1196.6 | 198109 | 100.0 | 1746.5 | 284878 | 100.0 |
| unaccounted | 25.1 | 4149 | 2.1 | 34.7 | 5652 | 2.0 |
| unit u (first-level row) | 6.04 ns | |  | 6.13 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 5.4 | 11.5 |
| cands | 24196.4 | 51184.6 |
| direct | 0.0 | 0.0 |
| index | 5.4 | 11.5 |
| visited | 5.5 | 11.5 |
| groups | 1.8 | 2.5 |
| spreads | 201.0 | 296.0 |
| full_reads | 1265.8 | 1296.8 |
| full_ix | 1243.4 | 1268.4 |
| touched | 24219.2 | 51213.0 |
| tables | 23.7 | 42.3 |
| enter_l0 | 24196.4 | 51184.6 |
| enter_l1 | 3793.5 | 4778.6 |
| enter_l2 | 2853.3 | 3284.3 |
| enter_l3 | 2833.0 | 3264.5 |
| enter_l4 | 1730.3 | 1949.4 |
| enter_l5 | 833.3 | 906.1 |
| enter_l6 | 334.6 | 359.4 |
| tables_l0 | 5.4 | 11.5 |
| tables_l1 | 4.2 | 8.1 |
| tables_l2 | 3.8 | 6.5 |
| tables_l3 | 3.8 | 6.5 |
| tables_l4 | 3.5 | 5.7 |
| tables_l5 | 2.9 | 4.0 |
| ltab_cyc_l0 | 8809.6 | 16365.0 |
| ltab_cyc_l1 | 9038.8 | 16339.5 |
| ltab_cyc_l2 | 18013.9 | 25785.3 |
| ltab_cyc_l3 | 24884.5 | 37112.1 |
| ltab_cyc_l4 | 31274.2 | 47362.4 |
| ltab_cyc_l5 | 39210.8 | 52735.8 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 6 / 10 / 6 / 14 / 16 / 44 | 0 / 6 / 9 / 8 / 17 / 12 / 46 |
| opening per opened cluster (u; µs) | 2320; 14.0 | 1899; 11.6 |
|   its lines (u) | prelude 81, centre_q2w 223, int_step 291, width 256, tables 1086, lvsetup 202, runcl_other 163, recycle 19 | prelude 94, centre_q2w 215, int_step 272, width 218, tables 821, lvsetup 150, runcl_other 114, recycle 14 |
| group set-up per group (u; µs) | 11342; 68.5 | 10751; 65.9 |
| a cluster's table per level (u) | 128, 168, 378, 524, 704, 1052 | 111, 157, 308, 444, 647, 1030 |
| row cost per level (u) | 1.00, 2.50, 3.80, 4.79, 8.64, 17.44 | 1.00, 3.14, 4.29, 5.39, 9.09, 17.47 |
| init + candidate list per candidate (u) | 1.12 | 0.93 |
| stored vector read (u) | 25.4 | 25.5 |
| centre score per centre (u) | 8.97 | 9.61 |
| time unprofiled, mean of per-query minima (µs) | 1021 | 1466 |

### laion_pc4000_s0 text (K = 250)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 5.0 | 756 | 0.1 | 6.0 | 878 | 0.1 |
| centres | 19.3 | 2897 | 0.6 | 24.4 | 3582 | 0.4 |
| order | 20.7 | 3114 | 0.6 | 30.9 | 4534 | 0.5 |
| spreads | 69.1 | 10396 | 2.0 | 117.2 | 17199 | 2.1 |
| choice | 64.4 | 9690 | 1.9 | 110.1 | 16156 | 2.0 |
| group_basis | 116.0 | 17451 | 3.4 | 158.7 | 23287 | 2.8 |
| group_rot | 94.4 | 14204 | 2.7 | 137.8 | 20217 | 2.4 |
| group_tabs | 61.0 | 9172 | 1.8 | 85.2 | 12504 | 1.5 |
| open_prelude | 11.7 | 1763 | 0.3 | 22.8 | 3350 | 0.4 |
| open_cands | 27.2 | 4089 | 0.8 | 45.1 | 6618 | 0.8 |
| open_centre_q2w | 29.9 | 4500 | 0.9 | 55.0 | 8074 | 1.0 |
| open_int_step | 33.9 | 5095 | 1.0 | 68.7 | 10077 | 1.2 |
| open_width | 30.3 | 4551 | 0.9 | 55.3 | 8116 | 1.0 |
| open_tables | 152.5 | 22936 | 4.4 | 278.8 | 40912 | 5.0 |
| open_lvsetup | 22.6 | 3397 | 0.7 | 40.2 | 5898 | 0.7 |
| open_init | 413.5 | 62192 | 12.0 | 734.6 | 107781 | 13.0 |
| open_runcl_other | 15.7 | 2367 | 0.5 | 25.3 | 3714 | 0.4 |
| open_recycle | 1.5 | 222 | 0.0 | 2.3 | 333 | 0.0 |
| rows_l0 | 530.8 | 79818 | 15.4 | 997.4 | 146344 | 17.7 |
| rows_l1 | 243.9 | 36682 | 7.1 | 481.0 | 70571 | 8.5 |
| rows_l2 | 256.3 | 38551 | 7.4 | 447.4 | 65648 | 7.9 |
| rows_l3 | 316.6 | 47614 | 9.2 | 548.9 | 80537 | 9.8 |
| rows_l4 | 278.0 | 41813 | 8.1 | 446.1 | 65455 | 7.9 |
| rows_l5 | 161.1 | 24222 | 4.7 | 184.7 | 27106 | 3.3 |
| full_ix | 409.7 | 61615 | 11.9 | 433.2 | 63556 | 7.7 |
| full_direct | 5.6 | 846 | 0.2 | 6.9 | 1014 | 0.1 |
| query | 3445.3 | 518128 | 100.0 | 5628.9 | 825912 | 100.0 |
| unaccounted | 51.5 | 7747 | 1.5 | 79.2 | 11626 | 1.4 |
| unit u (first-level row) | 6.65 ns | |  | 6.82 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 19.6 | 36.1 |
| cands | 79818.4 | 146343.9 |
| direct | 0.0 | 0.0 |
| index | 19.6 | 36.1 |
| visited | 19.7 | 36.2 |
| groups | 3.4 | 4.5 |
| spreads | 427.5 | 692.0 |
| full_reads | 2571.6 | 2615.2 |
| full_ix | 2527.7 | 2570.9 |
| touched | 79862.4 | 146388.7 |
| tables | 98.8 | 179.1 |
| enter_l0 | 79818.4 | 146343.9 |
| enter_l1 | 11835.7 | 20437.0 |
| enter_l2 | 6390.1 | 8815.5 |
| enter_l3 | 6389.1 | 8814.4 |
| enter_l4 | 4480.3 | 5360.6 |
| enter_l5 | 2274.0 | 2393.7 |
| enter_l6 | 985.1 | 1028.1 |
| tables_l0 | 19.6 | 36.1 |
| tables_l1 | 18.7 | 34.8 |
| tables_l2 | 17.4 | 32.3 |
| tables_l3 | 17.4 | 32.3 |
| tables_l4 | 16.1 | 29.5 |
| tables_l5 | 9.6 | 14.2 |
| ltab_cyc_l0 | 28355.3 | 52528.7 |
| ltab_cyc_l1 | 38038.6 | 70529.0 |
| ltab_cyc_l2 | 61924.9 | 106525.0 |
| ltab_cyc_l3 | 89288.7 | 164610.5 |
| ltab_cyc_l4 | 115502.4 | 205122.4 |
| ltab_cyc_l5 | 114635.5 | 164164.8 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 5 / 8 / 9 / 13 / 12 / 52 | 0 / 5 / 7 / 10 / 14 / 8 / 55 |
| opening per opened cluster (u; µs) | 2283; 15.2 | 2227; 15.2 |
|   its lines (u) | prelude 90, centre_q2w 229, int_step 259, width 232, tables 1168, lvsetup 173, runcl_other 121, recycle 11 | prelude 93, centre_q2w 223, int_step 279, width 225, tables 1132, lvsetup 163, runcl_other 103, recycle 9 |
| group set-up per group (u; µs) | 11916; 79.2 | 12465; 85.0 |
| a cluster's table per level (u) | 104, 146, 255, 368, 515, 860 | 102, 142, 231, 357, 487, 811 |
| row cost per level (u) | 1.00, 3.10, 6.03, 7.45, 9.33, 10.65 | 1.00, 3.45, 7.45, 9.14, 12.21, 11.32 |
| init + candidate list per candidate (u) | 0.83 | 0.78 |
| stored vector read (u) | 24.3 | 24.7 |
| centre score per centre (u) | 11.59 | 14.33 |
| time unprofiled, mean of per-query minima (µs) | 2789 | 4298 |

### yahoo_pc1000_s0 item (K = 677)

| component | µs @0.9 | u @0.9 | % @0.9 | µs @0.95 | u @0.95 | % @0.95 |
|---|---|---|---|---|---|---|
| prep | 4.3 | 479 | 0.5 | 4.5 | 508 | 0.3 |
| centres | 26.2 | 2931 | 2.9 | 29.1 | 3274 | 1.8 |
| order | 24.5 | 2749 | 2.8 | 31.0 | 3493 | 1.9 |
| spreads | 31.4 | 3518 | 3.5 | 54.1 | 6088 | 3.4 |
| choice | 27.1 | 3033 | 3.1 | 72.4 | 8142 | 4.5 |
| group_basis | 36.9 | 4141 | 4.2 | 54.9 | 6172 | 3.4 |
| group_rot | 28.9 | 3243 | 3.3 | 48.4 | 5447 | 3.0 |
| group_tabs | 29.0 | 3248 | 3.3 | 40.7 | 4581 | 2.6 |
| open_prelude | 3.8 | 421 | 0.4 | 8.8 | 987 | 0.5 |
| open_cands | 5.4 | 602 | 0.6 | 10.9 | 1228 | 0.7 |
| open_centre_q2w | 9.4 | 1052 | 1.1 | 26.9 | 3030 | 1.7 |
| open_int_step | 12.4 | 1386 | 1.4 | 30.0 | 3380 | 1.9 |
| open_width | 11.0 | 1233 | 1.2 | 23.2 | 2610 | 1.5 |
| open_tables | 55.0 | 6169 | 6.2 | 104.0 | 11697 | 6.5 |
| open_lvsetup | 6.9 | 770 | 0.8 | 13.9 | 1567 | 0.9 |
| open_init | 56.8 | 6365 | 6.4 | 103.2 | 11608 | 6.5 |
| open_runcl_other | 5.6 | 623 | 0.6 | 10.9 | 1226 | 0.7 |
| open_recycle | 0.7 | 75 | 0.1 | 1.1 | 124 | 0.1 |
| rows_l0 | 61.2 | 6861 | 6.9 | 137.8 | 15506 | 8.6 |
| rows_l1 | 38.2 | 4285 | 4.3 | 87.7 | 9865 | 5.5 |
| rows_l2 | 39.3 | 4402 | 4.4 | 85.7 | 9638 | 5.4 |
| rows_l3 | 50.0 | 5602 | 5.6 | 113.7 | 12791 | 7.1 |
| rows_l4 | 36.7 | 4113 | 4.1 | 69.3 | 7801 | 4.3 |
| rows_l5 | 27.8 | 3119 | 3.1 | 42.0 | 4730 | 2.6 |
| full_ix | 45.5 | 5104 | 5.1 | 49.2 | 5539 | 3.1 |
| full_direct | 177.5 | 19891 | 20.0 | 284.7 | 32037 | 17.8 |
| query | 886.9 | 99410 | 100.0 | 1596.0 | 179571 | 100.0 |
| unaccounted | 35.1 | 3933 | 4.0 | 50.8 | 5714 | 3.2 |
| unit u (first-level row) | 8.92 ns | |  | 8.89 ns | |  |

| count | @0.9 | @0.95 |
|---|---|---|
| opened | 6.3 | 14.7 |
| cands | 6861.1 | 15506.4 |
| direct | 1.8 | 2.8 |
| index | 6.3 | 14.7 |
| visited | 8.0 | 17.5 |
| groups | 1.5 | 2.2 |
| spreads | 241.1 | 394.4 |
| full_reads | 1678.9 | 2494.7 |
| full_ix | 291.6 | 295.1 |
| touched | 8249.9 | 17714.5 |
| tables | 32.4 | 69.3 |
| enter_l0 | 6861.1 | 15506.4 |
| enter_l1 | 1429.4 | 2894.1 |
| enter_l2 | 748.2 | 1027.6 |
| enter_l3 | 746.0 | 1025.3 |
| enter_l4 | 409.7 | 467.5 |
| enter_l5 | 146.7 | 159.4 |
| enter_l6 | 39.5 | 42.6 |
| tables_l0 | 6.3 | 14.7 |
| tables_l1 | 6.3 | 14.6 |
| tables_l2 | 5.9 | 13.4 |
| tables_l3 | 5.9 | 13.4 |
| tables_l4 | 4.9 | 9.1 |
| tables_l5 | 3.1 | 4.1 |
| ltab_cyc_l0 | 11042.5 | 22924.4 |
| ltab_cyc_l1 | 12148.2 | 26699.6 |
| ltab_cyc_l2 | 24736.6 | 49650.4 |
| ltab_cyc_l3 | 40494.7 | 76400.8 |
| ltab_cyc_l4 | 44413.6 | 73218.3 |
| ltab_cyc_l5 | 43131.8 | 53802.7 |
| category share of query: query_setup, routing, group_setup, opening, per_row_prep, stored_vectors, level_rows | 0 / 12 / 11 / 12 / 7 / 25 / 29 | 0 / 12 / 9 / 14 / 7 / 21 / 34 |
| opening per opened cluster (u; µs) | 1869; 16.7 | 1679; 14.9 |
|   its lines (u) | prelude 67, centre_q2w 168, int_step 221, width 196, tables 983, lvsetup 123, runcl_other 99, recycle 12 | prelude 67, centre_q2w 207, int_step 230, width 178, tables 798, lvsetup 107, runcl_other 84, recycle 8 |
| group set-up per group (u; µs) | 7235; 64.5 | 7483; 66.5 |
| a cluster's table per level (u) | 94, 104, 223, 365, 480, 752 | 84, 98, 199, 306, 433, 708 |
| row cost per level (u) | 1.00, 3.00, 5.88, 7.51, 10.04, 21.27 | 1.00, 3.41, 9.38, 12.48, 16.69, 29.67 |
| init + candidate list per candidate (u) | 1.02 | 0.83 |
| stored vector read (u) | 14.9 | 15.1 |
| centre score per centre (u) | 4.33 | 4.84 |
| time unprofiled, mean of per-query minima (µs) | 851 | 1262 |
