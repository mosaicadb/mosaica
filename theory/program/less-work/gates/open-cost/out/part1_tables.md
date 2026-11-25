| index, queries | recall | time µs (u = ns) | opened / direct / groups | candidates / vectors | routing / group_setup / opening / per_row_prep / level_rows / stored_vectors (% of query) | opening a cluster: u (µs) | group set-up: u (µs) | opening's lines, u: centre products, integer step, width, tables, level set-up, run_cluster fixed, prelude |
|---|---|---|---|---|---|---|---|---|
| glove_pc2000_s0 item | 0.90 | 1510 (6.8) | 8.6 / 13.3 / 5.3 | 25848 / 24667 | 6 / 6 / 4 / 9 / 20 / 51 | 1130 (7.7) | 2939 (20.1) | 130, 264, 191, 221, 143, 100, 73 |
| glove_pc2000_s0 item | 0.95 | 2923 (6.9) | 17.8 / 28.8 / 10.3 | 51968 / 51262 | 6 / 6 / 4 / 8 / 19 / 54 | 1052 (7.2) | 2832 (19.4) | 128, 251, 187, 195, 131, 76, 78 |
| laion_pc1000_s0 image | 0.90 | 663 (7.0) | 7.3 / 0.4 / 1.7 | 8518 / 586 | 17 / 14 / 13 / 9 / 30 / 12 | 1717 (12.0) | 8212 (57.5) | 184, 224, 194, 838, 113, 81, 72 |
| laion_pc1000_s0 image | 0.95 | 949 (6.9) | 15.7 / 0.6 / 2.2 | 18282 / 689 | 16 / 12 / 16 / 10 / 33 / 9 | 1513 (10.5) | 8295 (57.4) | 178, 227, 178, 688, 99, 57, 76 |
| laion_pc1000_s0 text | 0.90 | 1911 (7.5) | 23.1 / 1.4 / 3.2 | 24847 / 1342 | 10 / 11 / 15 / 7 / 42 / 12 | 1959 (14.6) | 9971 (74.6) | 211, 214, 174, 1077, 128, 75, 72 |
| laion_pc1000_s0 text | 0.95 | 3321 (7.3) | 50.0 / 2.1 / 4.4 | 52943 / 1630 | 10 / 8 / 18 / 7 / 47 / 8 | 1868 (13.6) | 9844 (71.9) | 180, 206, 171, 1040, 130, 62, 73 |
| laion_pc2000_s0 image | 0.90 | 732 (7.4) | 6.2 / 0.0 / 1.8 | 13536 / 649 | 12 / 14 / 10 / 11 / 38 / 12 | 2143 (15.9) | 10323 (76.6) | 189, 279, 239, 1045, 162, 128, 82 |
| laion_pc2000_s0 image | 0.95 | 1045 (6.7) | 13.4 / 0.0 / 2.4 | 29606 / 662 | 11 / 11 / 12 / 13 / 41 / 8 | 1669 (11.2) | 8954 (60.1) | 177, 242, 195, 766, 120, 76, 82 |
| laion_pc2000_s0 text | 0.90 | 2159 (6.8) | 25.9 / 0.0 / 3.5 | 51875 / 1298 | 8 / 9 / 13 / 11 / 47 / 9 | 1922 (13.1) | 10140 (69.1) | 177, 233, 195, 1004, 129, 96, 80 |
| laion_pc2000_s0 text | 0.95 | 3732 (6.9) | 53.6 / 0.0 / 4.8 | 106802 / 1324 | 8 / 8 / 15 / 12 / 51 / 5 | 1804 (12.5) | 10821 (75.0) | 169, 230, 188, 927, 125, 75, 83 |

Per-unit costs (u): rows by level, a cluster's table by level, a stored vector, a centre score, per candidate (item scale, thresholds, list):

- glove_pc2000_s0 item @0.90: rows 1.0, 4.4, 8.7, 7.2; tables 114, 148, 428, 410; vector 5.3; centre 1.77; candidate 0.89
- glove_pc2000_s0 item @0.95: rows 1.0, 5.4, 11.7, 8.6; tables 107, 147, 418, 404; vector 5.2; centre 2.12; candidate 0.80
- laion_pc1000_s0 image @0.90: rows 1.0, 2.9, 5.2, 6.2, 10.9, 20.0; tables 93, 102, 219, 348, 476, 728; vector 20.0; centre 5.99; candidate 0.99
- laion_pc1000_s0 image @0.95: rows 1.0, 3.7, 6.6, 7.8, 12.9, 21.6; tables 93, 102, 207, 307, 450, 733; vector 20.6; centre 6.36; candidate 0.82
- laion_pc1000_s0 text @0.90: rows 1.0, 3.1, 7.0, 8.7, 15.2, 20.6; tables 84, 94, 182, 278, 382, 635; vector 27.4; centre 6.31; candidate 0.82
- laion_pc1000_s0 text @0.95: rows 1.0, 2.7, 7.9, 10.1, 17.3, 24.3; tables 83, 99, 175, 264, 362, 658; vector 25.4; centre 8.38; candidate 0.70
- laion_pc2000_s0 image @0.90: rows 1.0, 2.5, 4.7, 5.7, 10.0, 20.3; tables 123, 135, 300, 459, 622, 963; vector 26.3; centre 9.90; candidate 1.08
- laion_pc2000_s0 image @0.95: rows 1.0, 3.0, 5.3, 6.2, 10.0, 18.3; tables 103, 127, 240, 361, 526, 851; vector 24.0; centre 8.56; candidate 0.85
- laion_pc2000_s0 text @0.90: rows 1.0, 3.1, 6.5, 8.4, 11.2, 12.5; tables 95, 122, 207, 309, 438, 738; vector 26.0; centre 7.75; candidate 0.77
- laion_pc2000_s0 text @0.95: rows 1.0, 3.2, 8.1, 10.0, 14.8, 14.6; tables 91, 119, 191, 281, 408, 689; vector 25.8; centre 10.00; candidate 0.71
