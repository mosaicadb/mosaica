# Open-cost study: results

**Status: complete (second agent, 02:00 to 03:00 on 25 November 2026).** Parts 1, 2 and 3 as asked; what was not
done is listed at the end. The first agent's text as it stood at hand-over is kept in `out/RESULTS_first_agent.md`;
where this file corrects it, it says so ("corrects the first agent").

Question (the owner, through the track's coordinator): what it costs the approximate k-NN reader to open a cluster,
what can be done about it, and what that means for small cells. Every time is THIS MACHINE's (a shared 4-core VM,
core 1 alone, one thread), profiled with the time-stamp counter; the unit that travels is **u, one first-level row
read**: the cycles of level 0's blocks over the rows entering level 0, in the same run.

## 0. Where the 8.1 µs came from, and what it is

[measured by the harness, glove, 1.18M × 100, 2,000 rows a cluster, `compute-constants.txt`; read from the code,
`crates/liminal/src/v2/adaptive.rs` `measure_once`]

The figure is the library's cost-model constant `cl_us`, not a measurement of an opening. `measure_once` visits 32
clusters per pseudo-query (8 corpus rows, 4 visible shares), each once on the index path with a fresh reader primed at
the 10th and 100th best score, and fits time = `cl_us` + `cut_row_us[s]` × (rows the sorted range leaves) by relative
least squares. So:

- `cl_us` is an **intercept**: whatever does not scale with the rows the range leaves, *including* the sorted range
  (q·m in f64, the cut, the two binary searches), the candidate list, the opening, the stored-vector call; and
  whatever curvature the line leaves (rows of the best clusters go deeper than rows of far ones), with a relative
  weighting that favours the short visits.
- It is timed **without the level width** (k-NN sets `with_width(psi)`; the timing does not), with its group already
  set up, and it is cold for the first visit and warm for the second threshold.
- The "300 row reads" divides it by `cut_row_us_1` (0.022 to 0.031 µs), the fitted slope per row the range leaves
  (each row's whole path: levels and, if it survives, its stored vector), which is not a first-level row read.
- On LAION the same constant is 5.2 to 10.3 µs across sizes and seeds (8.9 / 9.7 at 1,000 rows, 5.2 / 5.6 / 8.6 at
  2,000, 10.3 / 7.9 at 4,000): its seed-to-seed spread is as large as its size trend.
- What it leaves out matters most on glove: G = round(N / (0.5 n²)) gives **237 groups for 592 clusters**, so nearly
  every opening on glove is also its group's first, and pays `grp_us` (7.6 µs in glove's cached constants, against 19 to 20 µs
  measured in place, §1 (corrects the first agent, who had it as not timed on glove); 35 to 55 µs on LAION at
  n = 512, 8 groups).

The instrumented reader below measures the opening in place instead.

## 1. Anatomy (Part 1)

[measured; 1,000 queries per kind for time (mean over queries of the least of 2 runs, unprofiled), phases summed over
500 profiled queries; arm 0 of `src-opt` = the library's reader with time-stamp counters (`patches/00-instrumentation.diff`);
`scripts/battery.sh`, `anatomy.py`, `analyse.py`, `part1_tables.py`; outputs `out/anatomy_*.json`, tables
`out/part1_tables.md`, per-component detail `out/part1_detail.md`; interpolated to recall 0.9 and 0.95 between the
bracketing psi (linear in recall, geometric in the quantity). Indexes: glove (1,183,514 × 100, padded to 128; 2
deterministic + 2 randomised levels), LAION (999,448 × 512; 2 + 4 levels; text queries out of distribution, image
in), yahoo (677,305 × 384; 2 + 4 levels), seed 0, at 1,000, 2,000 and 4,000 rows a cluster (yahoo 1,000 only: its
2,000 build was lost in a restart). Profiling adds 15 to 20% to a query; shares are of the profiled query; 1 to 6%
is unattributed (loop overhead, timer reads).]

Component definitions. *Centre scores*: the int8 centres against the query (`plan`). *Order*: the stream, window and
stop of `knn_approx` net of spreads. *Spreads*: the clusters' sigma. *Path choice*: pricing each visited cluster
(including a first computation of its sorted range). *Group set-up*: the basis product (`group_q2r`), the rotation
of the randomised blocks (`rotate`, at the first randomised level read) and the group's f32 tables (`group_tab`).
*Opening*: everything a cluster on the index path pays before and around its rows that does not scale with them: the
visit's prelude (the sorted range again, candidate bounds), the centre products (`cluster_q2w`), the integer step
(`enable_int`, `det_spans`), the level width, the cluster's level tables (`combine_lut`, net of group tables), the
levels' set-up and run_cluster's fixed part. *Candidates*: the candidate list and per-row initialisation.
*Level rows*: the levels' blocks. *Stored vectors*: f16 rows scored, from the index path or a direct read.

**Table 1A. Components of a query: u / µs (this machine) / % of the profiled query.**

| index (rows a cluster), queries | recall | time µs, unprofiled (this machine) | query, u | centre scores | order | spreads | path choice | group set-up | opening | candidates | level rows | stored vectors | query set-up | unattributed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| glove 1000 item | 0.90 | 1580 | 266,467* | 2,582 / 17 / 1 | 9,600 / 65 / 4 | 5,635 / 38 / 2 | 11,187 / 75 / 4 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 230,800 / 1558 / 87 | 488 / 3 / 0 | 5,131 / 35 / 2 |
| glove 1000 item | 0.95 | 3439 | 578,636* | 3,461 / 23 / 1 | 14,976 / 101 / 3 | 12,204 / 82 / 2 | 25,256 / 170 / 4 | 10 / 0 / 0 | 4 / 0 / 0 | 13 / 0 / 0 | 11 / 0 / 0 | 513,853 / 3468 / 89 | 601 / 4 / 0 | 7,886 / 53 / 1 |
| glove 2000 item | 0.90 | 1510 | 255,683 | 1,045 / 7 / 0 | 4,529 / 31 / 2 | 3,032 / 21 / 1 | 7,148 / 49 / 3 | 15,595 / 106 / 6 | 9,731 / 66 / 4 | 23,079 / 157 / 9 | 50,393 / 344 / 20 | 130,199 / 888 / 51 | 445 / 3 / 0 | 8,517 / 58 / 3 |
| glove 2000 item | 0.95 | 2923 | 492,350 | 1,257 / 9 / 0 | 6,840 / 47 / 1 | 5,581 / 38 / 1 | 14,611 / 100 / 3 | 29,048 / 199 / 6 | 18,715 / 128 / 4 | 41,780 / 287 / 8 | 93,004 / 638 / 19 | 265,571 / 1823 / 54 | 481 / 3 / 0 | 14,491 / 99 / 3 |
| glove 4000 item | 0.90 | 1642 | 310,027 | 844 / 5 / 0 | 2,331 / 15 / 1 | 2,767 / 18 / 1 | 6,289 / 41 / 2 | 41,622 / 271 / 13 | 15,931 / 104 / 5 | 59,606 / 388 / 19 | 140,591 / 916 / 45 | 20,223 / 132 / 7 | 484 / 3 / 0 | 16,585 / 108 / 5 |
| glove 4000 item | 0.95 | 3014 | 580,683 | 1,099 / 7 / 0 | 3,779 / 25 / 1 | 5,045 / 34 / 1 | 13,142 / 88 / 2 | 84,507 / 563 / 15 | 31,279 / 208 / 5 | 113,264 / 755 / 20 | 266,201 / 1774 / 46 | 25,653 / 171 / 4 | 630 / 4 / 0 | 32,868 / 219 / 6 |
| laion 1000 image | 0.90 | 663 | 97,581 | 5,979 / 42 / 6 | 2,976 / 21 / 3 | 5,031 / 35 / 5 | 2,941 / 21 / 3 | 13,733 / 96 / 14 | 12,448 / 87 / 13 | 8,470 / 59 / 9 | 29,465 / 206 / 30 | 11,707 / 82 / 12 | 564 / 4 / 1 | 3,867 / 27 / 4 |
| laion 1000 image | 0.95 | 949 | 150,282 | 6,350 / 44 / 4 | 3,722 / 26 / 2 | 8,401 / 58 / 6 | 5,733 / 40 / 4 | 18,403 / 127 / 12 | 23,794 / 165 / 16 | 14,939 / 103 / 10 | 49,432 / 342 / 33 | 14,160 / 98 / 9 | 594 / 4 / 0 | 4,728 / 33 / 3 |
| laion 1000 text | 0.90 | 1911 | 300,988 | 6,301 / 47 / 2 | 5,481 / 41 / 2 | 10,678 / 80 / 4 | 8,544 / 64 / 3 | 32,133 / 240 / 11 | 45,275 / 339 / 15 | 20,354 / 152 / 7 | 127,900 / 956 / 42 | 36,779 / 275 / 12 | 599 / 4 / 0 | 6,577 / 49 / 2 |
| laion 1000 text | 0.95 | 3321 | 529,730 | 8,368 / 61 / 2 | 8,256 / 60 / 2 | 20,388 / 149 / 4 | 16,200 / 118 / 3 | 43,468 / 317 / 8 | 93,415 / 682 / 18 | 37,249 / 272 / 7 | 250,030 / 1826 / 47 | 41,491 / 303 / 8 | 673 / 5 / 0 | 9,656 / 71 / 2 |
| laion 2000 image | 0.90 | 732 | 136,914 | 4,951 / 37 / 4 | 2,521 / 19 / 2 | 5,372 / 40 / 4 | 3,280 / 24 / 2 | 18,636 / 138 / 14 | 13,283 / 99 / 10 | 14,626 / 109 / 11 | 51,661 / 383 / 38 | 17,043 / 126 / 12 | 668 / 5 / 0 | 4,597 / 34 / 3 |
| laion 2000 image | 0.95 | 1045 | 189,024 | 4,281 / 29 / 2 | 2,657 / 18 / 1 | 7,616 / 51 / 4 | 5,606 / 38 / 3 | 21,710 / 146 / 11 | 22,429 / 151 / 12 | 25,252 / 170 / 13 | 77,283 / 519 / 41 | 15,890 / 107 / 8 | 635 / 4 / 0 | 5,188 / 35 / 3 |
| laion 2000 text | 0.90 | 2159 | 376,111 | 3,875 / 26 / 1 | 3,712 / 25 / 1 | 12,334 / 84 / 3 | 9,581 / 65 / 3 | 35,725 / 244 / 9 | 49,774 / 339 / 13 | 39,990 / 273 / 11 | 177,562 / 1210 / 47 | 33,674 / 230 / 9 | 790 / 5 / 0 | 7,560 / 52 / 2 |
| laion 2000 text | 0.95 | 3732 | 654,671 | 5,001 / 35 / 1 | 5,634 / 39 / 1 | 22,060 / 153 / 3 | 18,357 / 127 / 3 | 51,472 / 357 / 8 | 96,782 / 671 / 15 | 75,404 / 523 / 12 | 331,623 / 2299 / 51 | 34,189 / 237 / 5 | 884 / 6 / 0 | 11,426 / 79 / 2 |
| laion 4000 image | 0.90 | 1021 | 198,109 | 2,242 / 14 / 1 | 1,824 / 11 / 1 | 4,935 / 30 / 2 | 3,159 / 19 / 2 | 20,702 / 125 / 10 | 12,620 / 76 / 6 | 27,177 / 164 / 14 | 87,588 / 529 / 44 | 32,121 / 194 / 16 | 715 / 4 / 0 | 4,149 / 25 / 2 |
| laion 4000 image | 0.95 | 1466 | 284,878 | 2,403 / 15 / 1 | 2,399 / 15 / 1 | 6,972 / 43 / 2 | 5,998 / 37 / 2 | 26,764 / 164 / 9 | 21,767 / 133 / 8 | 47,508 / 291 / 17 | 131,401 / 806 / 46 | 33,121 / 203 / 12 | 739 / 5 / 0 | 5,652 / 35 / 2 |
| laion 4000 text | 0.90 | 2789 | 518,128 | 2,897 / 19 / 1 | 3,114 / 21 / 1 | 10,396 / 69 / 2 | 9,690 / 64 / 2 | 40,827 / 271 / 8 | 44,830 / 298 / 9 | 66,280 / 441 / 13 | 268,700 / 1787 / 52 | 62,461 / 415 / 12 | 756 / 5 / 0 | 7,747 / 52 / 1 |
| laion 4000 text | 0.95 | 4298 | 825,912 | 3,582 / 24 / 0 | 4,534 / 31 / 1 | 17,199 / 117 / 2 | 16,156 / 110 / 2 | 56,008 / 382 / 7 | 80,474 / 548 / 10 | 114,399 / 780 / 14 | 455,661 / 3106 / 55 | 64,569 / 440 / 8 | 878 / 6 / 0 | 11,626 / 79 / 1 |
| yahoo 1000 item | 0.90 | 851 | 99,410 | 2,931 / 26 / 3 | 2,749 / 25 / 3 | 3,518 / 31 / 4 | 3,033 / 27 / 3 | 10,633 / 95 / 11 | 11,729 / 105 / 12 | 6,967 / 62 / 7 | 28,382 / 253 / 29 | 24,995 / 223 / 25 | 479 / 4 / 0 | 3,933 / 35 / 4 |
| yahoo 1000 item | 0.95 | 1262 | 179,571 | 3,274 / 29 / 2 | 3,493 / 31 / 2 | 6,088 / 54 / 3 | 8,142 / 72 / 5 | 16,200 / 144 / 9 | 24,620 / 219 / 14 | 12,836 / 114 / 7 | 60,332 / 536 / 34 | 37,576 / 334 / 21 | 508 / 5 / 0 | 5,714 / 51 / 3 |

**Table 1B. Counts per query.**

| index, queries | recall | clusters visited | opened (index path) | read directly | groups set up | candidates | rows entering level 0, 1, … | stored vectors |
|---|---|---|---|---|---|---|---|---|
| glove 1000 item | 0.90 | 32.7 | 0.0 | 32.7 | 0.0 | 0 | 0, 0, 0, 0 | 38,709 (0 from the index path) |
| glove 1000 item | 0.95 | 74.7 | 0.0 | 74.7 | 0.0 | 3 | 3, 0, 0, 0 | 84,134 (0 from the index path) |
| glove 2000 item | 0.90 | 21.9 | 8.6 | 13.3 | 5.3 | 25,848 | 25,848, 2,761, 946, 584 | 24,667 (526 from the index path) |
| glove 2000 item | 0.95 | 46.6 | 17.8 | 28.8 | 10.3 | 51,968 | 51,968, 4,402, 1,038, 620 | 51,262 (532 from the index path) |
| glove 4000 item | 0.90 | 15.6 | 15.4 | 0.2 | 13.5 | 69,423 | 69,423, 7,978, 3,134, 1,957 | 2,143 (1,779 from the index path) |
| glove 4000 item | 0.95 | 33.7 | 33.2 | 0.5 | 28.5 | 145,389 | 145,389, 12,701, 3,440, 2,075 | 2,760 (1,799 from the index path) |
| laion 1000 image | 0.90 | 7.7 | 7.3 | 0.4 | 1.7 | 8,518 | 8,518, 1,157, 771, 765, 433, 205 | 586 (323 from the index path) |
| laion 1000 image | 0.95 | 16.4 | 15.7 | 0.6 | 2.2 | 18,282 | 18,282, 1,702, 948, 942, 497, 223 | 689 (330 from the index path) |
| laion 1000 text | 0.90 | 24.5 | 23.1 | 1.4 | 3.2 | 24,847 | 24,847, 6,815, 2,876, 2,874, 1,619, 595 | 1,342 (627 from the index path) |
| laion 1000 text | 0.95 | 52.2 | 50.0 | 2.1 | 4.4 | 52,943 | 52,943, 14,828, 5,369, 5,367, 2,550, 658 | 1,630 (643 from the index path) |
| laion 2000 image | 0.90 | 6.2 | 6.2 | 0.0 | 1.8 | 13,536 | 13,536, 2,061, 1,490, 1,480, 879, 427 | 649 (637 from the index path) |
| laion 2000 image | 0.95 | 13.4 | 13.4 | 0.0 | 2.4 | 29,606 | 29,606, 2,870, 1,788, 1,778, 1,005, 466 | 662 (650 from the index path) |
| laion 2000 text | 0.90 | 25.9 | 25.9 | 0.0 | 3.5 | 51,875 | 51,875, 8,017, 3,898, 3,897, 2,513, 1,198 | 1,298 (1,284 from the index path) |
| laion 2000 text | 0.95 | 53.6 | 53.6 | 0.0 | 4.8 | 106,802 | 106,802, 15,437, 6,016, 6,016, 3,244, 1,281 | 1,324 (1,311 from the index path) |
| laion 4000 image | 0.90 | 5.5 | 5.4 | 0.0 | 1.8 | 24,196 | 24,196, 3,794, 2,853, 2,833, 1,730, 833 | 1,266 (1,243 from the index path) |
| laion 4000 image | 0.95 | 11.5 | 11.5 | 0.0 | 2.5 | 51,185 | 51,185, 4,779, 3,284, 3,264, 1,949, 906 | 1,297 (1,268 from the index path) |
| laion 4000 text | 0.90 | 19.7 | 19.6 | 0.0 | 3.4 | 79,818 | 79,818, 11,836, 6,390, 6,389, 4,480, 2,274 | 2,572 (2,528 from the index path) |
| laion 4000 text | 0.95 | 36.2 | 36.1 | 0.0 | 4.5 | 146,344 | 146,344, 20,437, 8,815, 8,814, 5,361, 2,394 | 2,615 (2,571 from the index path) |
| yahoo 1000 item | 0.90 | 8.0 | 6.3 | 1.8 | 1.5 | 6,861 | 6,861, 1,429, 748, 746, 410, 147 | 1,679 (292 from the index path) |
| yahoo 1000 item | 0.95 | 17.5 | 14.7 | 2.8 | 2.2 | 15,506 | 15,506, 2,894, 1,028, 1,025, 468, 159 | 2,495 (295 from the index path) |

**Table 1C. Fixed costs per occurrence, u (µs, this machine).**

| index, queries | recall | u, ns | opening a cluster | its lines: prelude (sorted range), centre products, integer step, width, tables, level set-up, run_cluster fixed | group set-up: basis product + rotation + group tables | a cluster's table per level | stored vector | centre score |
|---|---|---|---|---|---|---|---|---|
| glove 1000 item | 0.90 | 6.7* | – | – | – | – | 6.0 | 2.18 |
| glove 1000 item | 0.95 | 6.7* | – | – | – | – | 6.1 | 2.92 |
| glove 2000 item | 0.90 | 6.8 | 1,130 (7.7) | 73, 130, 264, 191, 221, 143, 100 | 2,939 (20.1): 1,148 + 632 + 1,158 | 114, 148, 428, 410 | 5.3 | 1.77 |
| glove 2000 item | 0.95 | 6.9 | 1,052 (7.2) | 78, 128, 251, 187, 195, 131, 76 | 2,832 (19.4): 1,140 + 604 + 1,088 | 107, 147, 418, 404 | 5.2 | 2.12 |
| glove 4000 item | 0.90 | 6.5 | 1,034 (6.7) | 78, 135, 274, 258, 25, 162, 96 | 3,074 (20.0): 1,262 + 510 + 1,302 | 98, 140, 578, 514 | 9.4 | 2.85 |
| glove 4000 item | 0.95 | 6.7 | 943 (6.3) | 80, 132, 269, 232, 0, 145, 80 | 2,966 (19.8): 1,255 + 497 + 1,213 | 93, 139, 563, 510 | 9.3 | 3.71 |
| laion 1000 image | 0.90 | 7.0 | 1,717 (12.0) | 72, 184, 224, 194, 838, 113, 81 | 8,212 (57.5): 3,116 + 3,320 + 1,776 | 93, 102, 219, 348, 476, 728 | 20.0 | 5.99 |
| laion 1000 image | 0.95 | 6.9 | 1,513 (10.5) | 76, 178, 227, 178, 688, 99, 57 | 8,295 (57.4): 3,358 + 3,146 + 1,791 | 93, 102, 207, 307, 450, 733 | 20.6 | 6.36 |
| laion 1000 text | 0.90 | 7.5 | 1,959 (14.6) | 72, 211, 214, 174, 1077, 128, 75 | 9,971 (74.6): 4,277 + 3,673 + 2,021 | 84, 94, 182, 278, 382, 635 | 27.4 | 6.31 |
| laion 1000 text | 0.95 | 7.3 | 1,868 (13.6) | 73, 180, 206, 171, 1040, 130, 62 | 9,844 (71.9): 4,047 + 3,660 + 2,138 | 83, 99, 175, 264, 362, 658 | 25.4 | 8.38 |
| laion 2000 image | 0.90 | 7.4 | 2,143 (15.9) | 82, 189, 279, 239, 1045, 162, 128 | 10,323 (76.6): 3,870 + 4,210 + 2,243 | 123, 135, 300, 459, 622, 963 | 26.3 | 9.90 |
| laion 2000 image | 0.95 | 6.7 | 1,669 (11.2) | 82, 177, 242, 195, 766, 120, 76 | 8,954 (60.1): 3,534 + 3,460 + 1,960 | 103, 127, 240, 361, 526, 851 | 24.0 | 8.56 |
| laion 2000 text | 0.90 | 6.8 | 1,922 (13.1) | 80, 177, 233, 195, 1004, 129, 96 | 10,140 (69.1): 3,915 + 4,006 + 2,219 | 95, 122, 207, 309, 438, 738 | 26.0 | 7.75 |
| laion 2000 text | 0.95 | 6.9 | 1,804 (12.5) | 83, 169, 230, 188, 927, 125, 75 | 10,821 (75.0): 4,395 + 4,065 + 2,361 | 91, 119, 191, 281, 408, 689 | 25.8 | 10.00 |
| laion 4000 image | 0.90 | 6.0 | 2,320 (14.0) | 81, 223, 291, 256, 1086, 202, 163 | 11,342 (68.5): 4,651 + 4,253 + 2,437 | 128, 168, 378, 524, 704, 1052 | 25.4 | 8.97 |
| laion 4000 image | 0.95 | 6.1 | 1,899 (11.6) | 94, 215, 272, 218, 821, 150, 114 | 10,751 (65.9): 4,421 + 3,995 + 2,336 | 111, 157, 308, 444, 647, 1030 | 25.5 | 9.61 |
| laion 4000 text | 0.90 | 6.6 | 2,283 (15.2) | 90, 229, 259, 232, 1168, 173, 121 | 11,916 (79.2): 5,093 + 4,146 + 2,677 | 104, 146, 255, 368, 515, 860 | 24.3 | 11.59 |
| laion 4000 text | 0.95 | 6.8 | 2,227 (15.2) | 93, 223, 279, 225, 1132, 163, 103 | 12,465 (85.0): 5,183 + 4,499 + 2,783 | 102, 142, 231, 357, 487, 811 | 24.7 | 14.33 |
| yahoo 1000 item | 0.90 | 8.9 | 1,869 (16.7) | 67, 168, 221, 196, 983, 123, 99 | 7,235 (64.5): 2,818 + 2,207 + 2,210 | 94, 104, 223, 365, 480, 752 | 14.9 | 4.33 |
| yahoo 1000 item | 0.95 | 8.9 | 1,679 (14.9) | 67, 207, 230, 178, 798, 107, 84 | 7,483 (66.5): 2,851 + 2,516 + 2,116 | 84, 98, 199, 306, 433, 708 | 15.1 | 4.84 |

\* glove at 1,000 rows a cluster reads every cluster directly (below), so no first-level row is read and u is
glove's median u from its other runs (6.7 ns).

### 1.1 What the numbers say

- **u is 6.0 to 7.5 ns on glove and LAION and 8.9 ns on yahoo** (corrects the first agent's "6.7 to 7.5 on every
  dataset"; yahoo and LAION at 4,000 rows were not in at hand-over). Level 0 is 16 B a row whatever n.
- **Opening a cluster** on the index path costs **940 to 1,130 u on glove** (7 µs this machine), **1,510 to 2,320 u on
  LAION** (10.5 to 16 µs) and **1,680 to 1,870 u on yahoo** (15 to 17 µs). The cluster's level tables are the largest
  line on LAION and yahoo (690 to 1,170 u); the other lines are each 60 to 290 u: integer step 210 to 290, width 170
  to 260, centre products 130 to 230, level set-up 100 to 200, run_cluster's fixed part 60 to 160, prelude 70 to 95.
  On glove the table line is small (0 to 220 u) only because nearly every opening is its group's first there and the
  instrument books the group's table into group set-up.
- **Group set-up** costs **2,800 to 3,100 u on glove** (19 to 20 µs), **7,200 to 7,500 u on yahoo** (65 µs) and
  **8,200 to 12,500 u on LAION** (57 to 85 µs). Its parts are *not* a third each (corrects the first agent): on LAION
  the basis product is 38 to 43%, the rotation 35 to 40%, the group tables 19 to 23%; on glove 39 to 41%, 17 to 22%
  and 37 to 42%; on yahoo 39%, 30 to 34%, 28 to 31%.
- **Where they are paid.** LAION at 1,000 and 2,000 rows: opening 10 to 18% of the query and group set-up 8 to 14%,
  together **22 to 28%** (confirms the first agent); at 4,000 rows 16 to 17%. yahoo: 23%. glove at 2,000: 10%
  (opening 4%, group set-up 6%); at 4,000 **18 to 20%** (group set-up 13 to 15%: 28.5 groups set up for 33 clusters
  opened, since G = round(N / (0.5 n²)) with n = 100 gives glove 237 groups at every cluster size: for 1,184, 592
  and 296 clusters); at 1,000 rows **nothing**: the reader prices every cluster cheaper to read directly (at its cached constants
  about 59 µs on the index path for a typical 1,000-row cluster with its group, against 40 µs direct; §2), reads 33 to 75 clusters whole and spends 87 to 89% of the query on 39,000 to
  84,000 stored vectors.
- **Glove avoids the fixed costs rather than paying them** at 2,000 rows (confirms the first agent): 28.8 of 46.6
  visited clusters read directly at recall 0.95, and stored vectors are 51 to 54% of the query.
- **Rows are the bulk on LAION**: level rows 30 to 55% and candidates 7 to 17%. Stored vectors are 5 to 16%.

### 1.2 How the fixed costs scale

[measured, the tables above; the regressions in words are by eye over 3 datasets and 3 sizes, not fitted]

| fixed cost | with the dimension n (glove 128 → yahoo 384 → LAION 512) | with the levels a cluster's rows reach | with the cluster size (LAION 1,000 → 2,000 → 4,000) |
|---|---|---|---|
| opening, all lines but tables | ~800 → 850 → 800 to 1,150 u: flat in n | flat | rises 10 to 20% a doubling (run_cluster fixed part and level set-up: more candidates to lay out) |
| a cluster's level tables | per table: deterministic levels 85 to 170 u on all three; randomised levels 175 to 1,050 u, rising with the level (more units: 38 a table on glove, 71 to 73 on LAION and yahoo) | **additive per level reached**: tables are already built lazily, when a row first reaches a level (the code builds `cq.luts[l]` on demand); the share of opened clusters whose rows reach the last level is 0.3 to 0.75, the deterministic levels 0.75 to 1.0; a cluster that reaches every level pays 2,000 to 3,400 u of tables on LAION, one that stops at level 1 about 250 | rises 20 to 45% from 1,000 to 4,000 rows at the same level, unexplained: a table has the same units whatever the cluster's size, and the same cost warm as cold (§4.0) |
| group set-up | 2,900 → 7,300 → 8,200 to 12,500 u: about n^0.9 (the basis product is an n × n int8 product in two exact halves, the rotation f64 products over the randomised blocks, the tables a level's units × 16 entries) | the rotation and the randomised levels' group tables only when a row reaches a randomised level | none expected (G = 8 at every size on LAION); measured +10 to 25% from 1,000 to 4,000 rows, in µs as well as in u, unexplained (the same work, and the same cost warm as cold, §4.0) |
| per query | | | opened clusters per query fall as clusters grow (LAION text 0.95: 50, 54, 36 at 1,000, 2,000, 4,000), groups set up 4.4 to 4.8 at every size; so opening's share falls with size (18, 15, 10%) and group set-up's barely moves (8, 8, 7%) |

A cluster costs, on the index path, about **opening + tables of the levels reached ≈ 1,000 u + 100 to 1,000 u a
level**, against a **direct read at `dir_us`, 60 to 290 u** (0.42 to 1.96 µs in the cached constants) plus 5 to 26 u a
stored vector. That is the trade the path choice makes, and why glove (5 u a vector) prefers direct reads.

### 1.3 Routing in the owner's sense, against opening and group set-up

The leaves study defines routing as "scoring centres plus ordering". In this anatomy at 1M rows [measured]:

| index | centre scores + order, % of query | + spreads + path choice (everything before a cluster is read) | opening + group set-up |
|---|---|---|---|
| glove 1,000 / 2,000 / 4,000 | 4 to 5 / 2 / 1 | 10 to 11 / 5 to 6 / 4 | 0 / 10 / 18 to 20 |
| LAION 1,000 (image; text) | 7 to 9; 4 | 15 to 16; 10 to 11 | 26 to 27; 24 to 26 |
| LAION 2,000 (image; text) | 4 to 6; 2 | 10 to 12; 7 to 8 | 23 to 24; 22 to 23 |
| LAION 4,000 (image; text) | 2; 1 | 6; 5 | 16; 17 |
| yahoo 1,000 | 5 to 6 | 12 | 23 |

**So at 1M rows routing proper is 1 to 9% of a query and opening plus group set-up 3 to 10 times as much (16 to
28%) wherever the index path is used.** What the owner's 14 to 34% at 9.65M is made of cannot be read from here (the
study's method and data are on the owner's machine). Carried to 9.65M with this anatomy's unit costs [model: centre
score 8 to 10 u and order 7 to 11 u per cluster (LAION 2,000, per centre), K = 4,823, query rows grown as N^0.42 to
0.55 from the leaves study's slopes], centre scores plus order come to about 70,000 to 100,000 u, **4 to 22% of a
2,000-row query at 9.65M** (image queries at recall 0.9 at the top, text at 0.95 at the bottom): the lower half of
the owner's range, and about half of it at its top. Two readings, which the owner can tell apart from the
study's profile: (i) if its routing was timed as the phases before rows are read, the rest of the 14 to 34% is
spreads and path choice (another 3 to 8% here) and cache effects of a 2.5 MB centre table; (ii) if it was timed as
what remains after rows are priced, opening and group set-up are in it, and on this anatomy they are the larger
part. Either way, at 9.65M the group rule gives G = round(N / (0.5 n²)) = 74 groups, so a query's groups, and their
set-up, grow with N where the opening per cluster does not.

## 2. The size of the prize (Part 1, counterfactual)

[measured; `scripts/cf.sh` (the reader with `cl_us` and `grp_us` set to 0, "zero", or halved, "half", in the index's
`compute-constants.txt`, the original restored after each run), `anatomy.py` for what it then does, `scripts/prize.py`
for the table, `out/cf_*.json`, `out/prize_tables.md`; core 1 alone, other jobs of mine paused. "Time left" is the
profiled query minus the opening and group set-up lines the run paid (zero) or minus half of them (half), scaled to
the unprofiled time; on the library's row it is the same subtraction with the library's own path ("delete the
lines"). The LAION text runs under zero and half were repeated over a wider psi grid to bracket recall 0.9.]

| index, queries | recall | constants | time µs (this machine) | opened / direct / groups | candidates / stored vectors | opening + group set-up, % | time left µs: fixed costs gone (zero) or halved (half); library row: gone / halved by deleting the lines |
|---|---|---|---|---|---|---|---|
| glove_pc1000 item | 0.90 | library | 1580 | 0.0 / 32.7 / 0.0 | 0 / 38,709 | 0 + 0 | 1580 / 1580 |
| glove_pc1000 item | 0.95 | library | 3439 | 0.0 / 74.7 / 0.0 | 3 / 84,134 | 0 + 0 | 3439 / 3439 |
| glove_pc1000 item | 0.90 | half | 1580 | 1.9 / 30.8 / 0.9 | 4,185 / 34,536 | 1 + 1 | 1561 |
| glove_pc1000 item | 0.95 | half | 3341 | 3.8 / 70.7 / 1.7 | 8,285 / 75,693 | 1 + 1 | 3302 |
| glove_pc1000 item | 0.90 | zero | 1307 | 32.0 / 0.9 / 14.2 | 38,674 / 911 | 14 + 15 | 935 |
| glove_pc1000 item | 0.95 | zero | 2521 | 72.4 / 3.2 / 27.7 | 84,086 / 1,666 | 15 + 14 | 1778 |
| glove_pc2000 item | 0.90 | library | 1510 | 8.6 / 13.3 / 5.3 | 25,848 / 24,667 | 4 + 6 | 1360 / 1435 |
| glove_pc2000 item | 0.95 | library | 2923 | 17.8 / 28.8 / 10.3 | 51,968 / 51,262 | 4 + 6 | 2640 / 2781 |
| glove_pc2000 item | 0.90 | half | 1339 | 18.9 / 3.0 / 11.8 | 46,375 / 4,657 | 8 + 13 | 1199 |
| glove_pc2000 item | 0.95 | half | 2495 | 40.2 / 7.0 / 22.9 | 95,813 / 9,335 | 8 + 13 | 2225 |
| glove_pc2000 item | 0.90 | zero | 1407 | 22.3 / 0.0 / 14.2 | 50,713 / 984 | 9 + 16 | 1062 |
| glove_pc2000 item | 0.95 | zero | 2557 | 47.4 / 0.0 / 27.8 | 104,061 / 996 | 10 + 16 | 1905 |
| laion_pc1000 text | 0.90 | library | 1911 | 23.1 / 1.4 / 3.2 | 24,847 / 1,342 | 15 + 11 | 1419 / 1665 |
| laion_pc1000 text | 0.95 | library | 3321 | 50.0 / 2.1 / 4.4 | 52,943 / 1,630 | 18 + 8 | 2463 / 2892 |
| laion_pc1000 text | 0.90 | half | 2036 | 32.0 / 0.4 / 3.6 | 32,776 / 781 | 19 + 10 | 1740 |
| laion_pc1000 text | 0.95 | half | 3525 | 65.2 / 0.7 / 4.8 | 66,728 / 831 | 21 + 8 | 3006 |
| laion_pc1000 text | 0.90 | zero | 2186 | 35.2 / 0.1 / 3.8 | 35,357 / 723 | 18 + 10 | 1577 |
| laion_pc1000 text | 0.95 | zero | 3806 | 74.2 / 0.3 / 4.9 | 74,458 / 747 | 21 + 8 | 2702 |
| laion_pc2000 text | 0.90 | library | 2159 | 25.9 / 0.0 / 3.5 | 51,875 / 1,298 | 13 + 9 | 1668 / 1914 |
| laion_pc2000 text | 0.95 | library | 3732 | 53.6 / 0.0 / 4.8 | 106,802 / 1,324 | 15 + 8 | 2887 / 3310 |
| laion_pc2000 text | 0.90 | half | 2214 | 26.2 / 0.0 / 3.5 | 52,420 / 1,294 | 13 + 9 | 1963 |
| laion_pc2000 text | 0.95 | half | 3636 | 54.2 / 0.0 / 4.8 | 107,789 / 1,321 | 15 + 8 | 3216 |
| laion_pc2000 text | 0.90 | zero | 2205 | 26.2 / 0.0 / 3.5 | 52,420 / 1,294 | 14 + 10 | 1678 |
| laion_pc2000 text | 0.95 | zero | 3945 | 54.2 / 0.0 / 4.8 | 107,789 / 1,321 | 15 + 8 | 3042 |
| laion_pc1000 image | 0.90 | library | 663 | 7.3 / 0.4 / 1.7 | 8,518 / 586 | 13 + 14 | 485 / 574 |
| laion_pc1000 image | 0.95 | library | 949 | 15.7 / 0.6 / 2.2 | 18,282 / 689 | 16 + 12 | 682 / 816 |
| laion_pc1000 image | 0.90 | half | 674 | 7.6 / 0.0 / 1.8 | 8,695 / 396 | 13 + 15 | 579 |
| laion_pc1000 image | 0.95 | half | 966 | 15.9 / 0.1 / 2.3 | 18,316 / 409 | 15 + 13 | 830 |
| laion_pc1000 image | 0.90 | zero | 680 | 7.5 / 0.0 / 1.8 | 8,635 / 382 | 13 + 14 | 496 |
| laion_pc1000 image | 0.95 | zero | 971 | 15.9 / 0.0 / 2.3 | 18,222 / 390 | 16 + 12 | 696 |
| laion_pc2000 image | 0.90 | library | 732 | 6.2 / 0.0 / 1.8 | 13,536 / 649 | 10 + 14 | 561 / 646 |
| laion_pc2000 image | 0.95 | library | 1045 | 13.4 / 0.0 / 2.4 | 29,606 / 662 | 12 + 11 | 801 / 923 |
| laion_pc2000 image | 0.90 | half | 731 | 6.2 / 0.0 / 1.8 | 13,552 / 647 | 10 + 14 | 642 |
| laion_pc2000 image | 0.95 | half | 1136 | 13.4 / 0.0 / 2.4 | 29,594 / 661 | 12 + 11 | 1002 |
| laion_pc2000 image | 0.90 | zero | 766 | 6.2 / 0.0 / 1.8 | 13,552 / 647 | 10 + 13 | 584 |
| laion_pc2000 image | 0.95 | zero | 1088 | 13.4 / 0.0 / 2.4 | 29,594 / 661 | 12 + 11 | 830 |

**Reading.**

- **LAION: the path does not change and the prize is the deleted lines.** The library already opens every cluster
  (0 to 2 read directly), so zero and half constants leave rows, vectors and clusters as they were (to within 1%),
  except that on LAION 1,000 text the 1.4 to 2.1 clusters no longer read directly cost the stop rule its samples (the
  stream's δ and ρ are updated from clusters read directly, `visit_z`), and the zero and half arms then open 35 / 74
  and 32 / 65 clusters instead of 23 / 50 for the same recall and are 6 to 15% slower: **a cheaper opening should not take the direct reads that feed the stop
  away**. Time left with the fixed costs gone: **0.72 to 0.77 of today** (text 0.95: 2,463 of 3,321 µs at 1,000
  rows, 2,887 of 3,732 at 2,000; image 0.72 to 0.77); halved: **0.86 to 0.89**.
- **glove: the path changes, and the library's path choice is wrong at today's costs.** With zero constants the
  reader opens every cluster it visits and, *still paying the real opening and group set-up*, is **17 to 27% faster
  at 1,000 rows** (1,307 against 1,580 µs at recall 0.9, 2,521 against 3,439 at 0.95) and 7 to 13% faster at 2,000
  (1,407 / 2,557 against 1,510 / 2,923); with halved constants 11 to 15% faster at 2,000 (1,339 / 2,495). Stored
  vectors fall from 25,000 to 84,000 to 900 to 9,300 a query, candidates double. So on glove the constants misprice
  the two paths. In place [measured, Table 1C and the zero arm] a candidate on the index path costs about 2.8 u (19
  ns), an opening 7 to 8 µs and a group 19 to 20 µs shared by 2.6 opened clusters on average, and a direct read 36 to
  40 ns a row; the cached constants say 20 ns (2,000 rows) and 35 ns (1,000 rows) a candidate, 7.0 and 11.0 µs an
  opening, 7.6 and 10.7 µs a group charged in full to the cluster that first needs it (the deferral rule of
  `knn_approx` waits for savings of a whole `grp_us` within one group), and 26 and 40 ns a direct row. At 1,000 rows
  the index path is overpriced by about 70% (59 µs modelled against about 35 in place for a typical cluster of 1,000
  rows), at 2,000 rows the direct path is underpriced by about a third: both push the reader to direct reads.
  `measure_once` times the index path without the level width k-NN reads at (§0) and prices groups per cluster;
  those are the two places to fix. Time left with the fixed costs gone: **0.59 / 0.52 of today at
  1,000 rows, 0.70 / 0.65 at 2,000** (recall 0.9 / 0.95); with them halved and the path re-chosen, **about 0.79 / 0.76
  at 2,000** (the half arm's own run) and about 0.71 / 0.63 at 1,000 (the zero arm's path with half its fixed lines
  removed; the half arm itself barely changes path at 1,000 rows, because `grp_us` halved still exceeds most
  clusters' saving).
- **The figure to carry**: if opening and group set-up cost nothing, a query to recall 0.9 to 0.95 would take
  **0.72 to 0.77 of today's time on LAION and 0.52 to 0.70 on glove** (the best of the paths); half of them gone,
  0.86 to 0.89 and 0.63 to 0.79. On glove most of the gain is the path, which needs no cheaper opening: it is
  available today by pricing the index path correctly (§4).

## 3. The four reader options, timed (Part 2)

[measured; `scripts/ab.py` via `part2.sh` (first agent), analysed by `scripts/ab_analyse.py` and `ab_lines.py`
(second agent); `out/ab_*.json`, `out/part2.log`, `out/part2_tables.md`, `out/part2_lines.md`. Arms behind
`Index.set_opt` in `src-opt`: 1 = O_CUT (the visit takes the sorted range and centre score the path choice already
computed), 2 = O_STEP (integer step from a bound, 6 bytes a unit, instead of `det_spans`' pass over every combined
unit), 4 = O_PF (prefetch the likeliest next opening's data), 8 = O_BUF (no candidate-list allocation a visit), 15 =
all four. One opened index per run; per pass every arm in a rotated order, each arm every query (1,000) at every psi;
5 passes; time at recall 0.9 and 0.95 interpolated per pass; ratio to arm 0 in the same pass.]

**Wall time** (ratio to the library; median over 5 passes, range, and the 95% half-width of the mean log ratio,
which is the smallest effect the passes resolve; by mean and by median time per query):

| index, queries | arm | recall @0.9: ratio to arm 0, median (range) [95% half-width] by mean time; by median time | @0.95: same | ids identical to arm 0 (of 1,000, per psi) | arm 0 time @0.9 / @0.95, µs (this machine) |
|---|---|---|---|---|---|
| glove_pc1000_s0 item | 0 library | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) | 1585 / 3304 |
| glove_pc1000_s0 item | 1 O_CUT | 1.028 (0.986–1.106) [±5.5%]; 1.036 (0.977–1.099) [±5.6%] | 1.012 (0.983–1.076) [±5.1%]; 1.017 (0.982–1.080) [±5.8%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc1000_s0 item | 2 O_STEP | 0.999 (0.981–1.039) [±3.2%]; 0.991 (0.975–1.049) [±3.6%] | 1.021 (0.995–1.059) [±3.0%]; 1.013 (1.009–1.053) [±2.2%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc1000_s0 item | 4 O_PF | 1.027 (0.949–1.127) [±8.1%]; 1.040 (0.963–1.146) [±7.9%] | 1.024 (0.997–1.128) [±6.0%]; 1.032 (1.000–1.148) [±6.5%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc1000_s0 item | 8 O_BUF | 0.975 (0.946–1.076) [±7.3%]; 0.975 (0.934–1.102) [±7.9%] | 1.013 (0.960–1.068) [±4.8%]; 1.000 (0.963–1.079) [±5.3%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc1000_s0 item | 15 all four | 1.048 (0.966–1.127) [±7.0%]; 1.048 (0.967–1.148) [±7.9%] | 1.035 (1.006–1.106) [±4.9%]; 1.031 (1.024–1.134) [±5.4%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc2000_s0 item | 0 library | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) | 1702 / 3372 |
| glove_pc2000_s0 item | 1 O_CUT | 0.986 (0.928–1.019) [±4.4%]; 0.984 (0.914–1.032) [±5.4%] | 0.994 (0.959–1.023) [±3.5%]; 0.994 (0.952–1.022) [±3.3%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc2000_s0 item | 2 O_STEP | 0.970 (0.944–1.073) [±6.6%]; 0.986 (0.952–1.112) [±7.5%] | 1.006 (0.943–1.042) [±5.3%]; 1.024 (0.960–1.113) [±7.0%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc2000_s0 item | 4 O_PF | 0.983 (0.929–1.068) [±6.5%]; 0.965 (0.958–1.051) [±5.2%] | 1.005 (0.928–1.035) [±5.3%]; 0.994 (0.951–1.061) [±5.0%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc2000_s0 item | 8 O_BUF | 0.977 (0.918–1.043) [±6.5%]; 0.974 (0.927–1.062) [±6.4%] | 0.979 (0.944–0.999) [±3.4%]; 0.977 (0.948–1.041) [±4.5%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| glove_pc2000_s0 item | 15 all four | 0.989 (0.968–1.043) [±3.6%]; 0.993 (0.961–1.050) [±4.0%] | 1.001 (0.954–1.024) [±3.5%]; 1.000 (0.968–1.047) [±3.9%] | 1000, 1000, 1000 (psi 3.5, 4, 4.5) |  |
| laion_pc1000_s0 image | 0 library | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1000, 1000, 1000, 1000 (psi 3.5, 4, 4.5, 5) | 691 / 1009 |
| laion_pc1000_s0 image | 1 O_CUT | 1.008 (0.937–1.038) [±4.9%]; 1.004 (0.953–1.051) [±4.3%] | 0.990 (0.884–1.133) [±12.1%]; 0.994 (0.913–1.122) [±9.9%] | 1000, 1000, 1000, 1000 (psi 3.5, 4, 4.5, 5) |  |
| laion_pc1000_s0 image | 2 O_STEP | 0.982 (0.958–1.091) [±6.7%]; 0.985 (0.958–1.078) [±5.7%] | 0.981 (0.946–1.143) [±9.1%]; 0.981 (0.965–1.096) [±6.5%] | 999, 997, 1000, 999 (psi 3.5, 4, 4.5, 5) |  |
| laion_pc1000_s0 image | 4 O_PF | 0.996 (0.932–1.023) [±5.2%]; 0.990 (0.944–1.017) [±4.3%] | 1.034 (0.894–1.129) [±12.8%]; 1.004 (0.882–1.084) [±9.9%] | 1000, 1000, 1000, 1000 (psi 3.5, 4, 4.5, 5) |  |
| laion_pc1000_s0 image | 8 O_BUF | 1.017 (1.002–1.024) [±1.1%]; 1.018 (0.968–1.040) [±3.3%] | 0.969 (0.952–1.030) [±4.1%]; 0.984 (0.942–1.013) [±3.4%] | 1000, 1000, 1000, 1000 (psi 3.5, 4, 4.5, 5) |  |
| laion_pc1000_s0 image | 15 all four | 0.998 (0.959–1.062) [±5.0%]; 0.998 (0.957–1.058) [±4.5%] | 0.922 (0.831–1.127) [±13.7%]; 0.930 (0.843–1.125) [±13.0%] | 999, 997, 1000, 999 (psi 3.5, 4, 4.5, 5) |  |
| laion_pc1000_s0 text | 0 library | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1000, 1000, 1000 (psi 4.5, 5, 5.5) | 1994 / 3519 |
| laion_pc1000_s0 text | 1 O_CUT | 0.969 (0.945–1.041) [±5.1%]; 0.964 (0.953–1.041) [±4.5%] | 0.988 (0.951–1.014) [±2.9%]; 0.994 (0.970–1.004) [±1.8%] | 1000, 1000, 1000 (psi 4.5, 5, 5.5) |  |
| laion_pc1000_s0 text | 2 O_STEP | 1.050 (0.945–1.093) [±7.4%]; 1.030 (0.964–1.081) [±5.1%] | 1.013 (0.983–1.056) [±3.6%]; 1.028 (0.988–1.041) [±2.7%] | 1000, 1000, 1000 (psi 4.5, 5, 5.5) |  |
| laion_pc1000_s0 text | 4 O_PF | 0.977 (0.963–1.061) [±5.0%]; 1.004 (0.929–1.055) [±5.8%] | 0.964 (0.906–1.039) [±6.7%]; 0.973 (0.924–1.050) [±6.1%] | 1000, 1000, 1000 (psi 4.5, 5, 5.5) |  |
| laion_pc1000_s0 text | 8 O_BUF | 1.003 (0.910–1.062) [±7.9%]; 0.998 (0.928–1.042) [±5.7%] | 0.994 (0.979–1.024) [±2.2%]; 1.001 (0.992–1.026) [±1.6%] | 1000, 1000, 1000 (psi 4.5, 5, 5.5) |  |
| laion_pc1000_s0 text | 15 all four | 0.989 (0.961–1.004) [±2.1%]; 0.996 (0.979–1.015) [±1.7%] | 0.987 (0.951–1.058) [±5.3%]; 0.971 (0.962–1.040) [±4.2%] | 1000, 1000, 1000 (psi 4.5, 5, 5.5) |  |
| laion_pc2000_s0 image | 0 library | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1000, 1000, 1000 (psi 4, 4.5, 5) | 785 / 1143 |
| laion_pc2000_s0 image | 1 O_CUT | 1.020 (0.936–1.271) [±14.7%]; 1.009 (0.949–1.257) [±13.8%] | 1.020 (0.982–1.074) [±4.1%]; 1.010 (0.980–1.060) [±3.6%] | 1000, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 image | 2 O_STEP | 1.006 (0.920–1.135) [±10.0%]; 1.002 (0.930–1.115) [±8.8%] | 0.967 (0.956–1.001) [±2.4%]; 0.978 (0.960–0.995) [±1.7%] | 998, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 image | 4 O_PF | 1.063 (0.913–1.119) [±9.8%]; 1.050 (0.927–1.082) [±7.9%] | 0.981 (0.884–1.076) [±9.0%]; 0.965 (0.903–1.066) [±7.6%] | 1000, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 image | 8 O_BUF | 1.002 (0.881–1.069) [±10.0%]; 0.998 (0.909–1.053) [±7.2%] | 1.005 (0.971–1.083) [±5.3%]; 0.998 (0.967–1.046) [±3.6%] | 1000, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 image | 15 all four | 0.941 (0.882–1.081) [±11.4%]; 0.939 (0.920–1.073) [±9.8%] | 0.969 (0.935–1.014) [±3.9%]; 0.963 (0.938–1.009) [±3.6%] | 998, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 text | 0 library | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1.000 (1.000–1.000) [±0.0%]; 1.000 (1.000–1.000) [±0.0%] | 1000, 1000, 1000 (psi 4, 4.5, 5) | 2277 / 3950 |
| laion_pc2000_s0 text | 1 O_CUT | 0.987 (0.966–1.050) [±3.9%]; 1.001 (0.977–1.033) [±3.1%] | 0.992 (0.953–1.051) [±4.9%]; 0.997 (0.947–1.058) [±5.8%] | 1000, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 text | 2 O_STEP | 1.005 (0.944–1.030) [±4.6%]; 0.992 (0.966–1.024) [±3.2%] | 1.009 (0.934–1.023) [±5.4%]; 1.007 (0.934–1.039) [±6.1%] | 999, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 text | 4 O_PF | 0.981 (0.951–1.088) [±6.6%]; 0.977 (0.968–1.067) [±5.1%] | 0.982 (0.943–1.029) [±4.7%]; 0.989 (0.944–1.030) [±4.1%] | 1000, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 text | 8 O_BUF | 1.021 (0.937–1.042) [±5.4%]; 1.019 (0.952–1.042) [±4.4%] | 0.984 (0.966–1.015) [±2.5%]; 0.968 (0.950–1.057) [±5.1%] | 1000, 1000, 1000 (psi 4, 4.5, 5) |  |
| laion_pc2000_s0 text | 15 all four | 1.005 (0.963–1.043) [±3.7%]; 1.005 (0.976–1.066) [±4.2%] | 1.001 (0.980–1.015) [±1.6%]; 0.998 (0.991–1.021) [±1.4%] | 999, 1000, 1000 (psi 4, 4.5, 5) |  |

- **No option has a resolved effect.** The 95% half-widths are 1 to 15%, typically 3 to 7%: five passes of 1,000
  queries on this shared machine resolve about **5%** of a query, and no option is near that. Of 120 interval tests
  (5 arms, 6 index-and-kind pairs, 2 recalls, 2 statistics) three exclude 1.0, in both directions (O_BUF 1.7%
  slower on LAION 1,000 image at 0.9; O_STEP 2 to 3% faster on LAION 2,000 image at 0.95), which is what chance
  gives at that many tests. All four together: 0.92 to 1.05, unresolved.
- **What each option saves on its own line** [measured, the profiled run of each arm (300 queries) against arm 0's, at
  the same psi; saving × arm 0's count, as a share of arm 0's query]:

| index, queries | O_CUT: line saving, % of query (per psi) | O_STEP: line saving, % of query (per psi) | O_PF: line saving, % of query (per psi) | O_BUF: line saving, % of query (per psi) | all four: line saving, % of query (per psi) |
|---|---|---|---|---|---|
| glove_pc1000_s0 item | -0.2, +0.0, +1.2 (median +0.0) | +0.0, +0.0, +0.0 (median +0.0) | -0.8, -0.2, +0.8 (median -0.2) | +0.0, -0.0, -0.0 (median -0.0) | -1.0, -0.0, +0.3 (median -0.0) |
| glove_pc2000_s0 item | +1.0, +0.1, +0.4 (median +0.4) | +1.5, +1.0, +0.3 (median +1.0) | +12.2, -1.2, +2.2 (median +2.2) | +0.2, +0.3, +0.4 (median +0.3) | +12.8, +3.4, +2.0 (median +3.4) |
| laion_pc1000_s0 image | +0.2, +0.5, -0.3, +0.6 (median +0.4) | +0.4, +0.5, +0.6, +0.6 (median +0.5) | -1.0, -1.1, +2.8, -2.0 (median -1.0) | +0.0, +0.3, -0.0, +0.1 (median +0.1) | -5.4, +0.1, +1.0, +2.0 (median +0.5) |
| laion_pc1000_s0 text | +1.0, +0.3, +0.9 (median +0.9) | +0.5, +0.6, +0.5 (median +0.5) | +7.4, +3.8, +2.0 (median +3.8) | +0.2, +0.2, +0.2 (median +0.2) | +3.3, +0.2, -1.8 (median +0.2) |
| laion_pc2000_s0 image | +0.4, +0.4, +0.3 (median +0.4) | +0.5, +0.5, +0.6 (median +0.5) | -6.7, +4.1, +3.9 (median +3.9) | +0.1, +0.2, +0.2 (median +0.2) | +2.3, -4.7, -11.1 (median -4.7) |
| laion_pc2000_s0 text | +0.2, +0.5, +0.8 (median +0.5) | +0.2, +0.4, +0.5 (median +0.4) | +10.8, -6.9, +6.9 (median +6.9) | +0.2, +0.3, +0.3 (median +0.3) | -0.5, +3.0, +10.1 (median +3.0) |

  O_CUT removes 94 to 97% of the visit's prelude (the second sorted range): **0.4 to 0.9%** of a query. O_STEP cuts the
  integer-step line by 18 to 28% on LAION and 35 to 75% on glove: **0.4 to 1.0%**. O_BUF cuts the candidate list by
  25 to 60%: **0.1 to 0.3%**. O_PF moves misses rather than removing them: the integer-step line falls 30 to 40% and
  the path choice (where the prefetches are issued) rises 15 to 35%; its net is lost in one profiled pass (−1 to +7%).
  Together the lines predict **1.5 to 3%**, below what the passes resolve, and consistent with them.
- **Answers.** Arms 1, 4 and 8 return the same ten ids as the library on every query at every psi on all six
  index-and-kind pairs (18,000 query-psi pairs each on LAION, 6,000 on glove). Arms 2 and 15 do too on glove, and on
  LAION differ on 1 to 3 queries of 1,000 at some psi (998 to 999), never with lower recall (+0.0001 to +0.0003).
- **Why O_STEP changes answers, and whether it is acceptable** [read from the code: `q.rs` `CQ2::enable_int`,
  `run_cluster` lines 1660 to 1720; `kern.rs` `combine_lut`, `det_spans`]. The integer deterministic levels quantise
  every combined table entry v = Tq − α·s·θ to 16 bits at one step σ per (query, cluster), σ = max(S / budget,
  M / 65,533) with S and M the sum and the largest of the units' ranges. The library computes the exact ranges
  (`det_spans`, a pass over 16 entries of every unit); O_STEP uses the bound range(v) ≤ (tmax(Tq) − tmin(Tq)) +
  |α s|·tmax(θ), valid because θ ≥ 0 (u16) and the two terms are bounded separately. The bound is larger, so σ is
  larger and every entry is rounded more coarsely. The per-level error terms are computed **with the step used**
  (`id.e[l]` sums the parts' `err`, which include σ·(units/2 + ey); `edet` adds σ·THETA_MAX·2⁻²³), and the
  accumulator budget holds a fortiori (the true sum is below the bound, and `run_cluster` asserts it). So **every
  row's interval remains a valid bound: O_STEP is sound, for the exact modes as for k-NN**. But the approximate
  reader prunes a row when its interval at the level width misses the running k-th best, and a wider interval
  (larger e) and a differently rounded centre decide differently for the rows nearest the k-th best: hence a few
  different answers, slightly more rows kept, recall up by 1 to 3 in 10,000. **Verdict: not wrong, and acceptable
  for approximate k-NN only if judged by time at recall rather than by identical answers; for the exact modes it
  changes no answer and costs a little pruning. It is not worth taking**: its saving is 0.4 to 1.0% of a query and it
  gives up the property that a reader change returns the library's answers, which is how every other option here is
  checked.
- **Patch files** [checked; `scripts/check_patches.sh`, `out/patchcheck.log`, `out/patchcheck2.log`]: each patch applied
  alone to a clean copy of the repository's `crates/`, `python/src` and Cargo files, then `cargo build --release -p
  liminal-index` (core 1, native CPU). `01-reuse-sorted-range`, `02-integer-step-bound`, `03-prefetch-next-opening`
  and `04-candidate-buffer`: **apply cleanly and compile** on their own, and so do `00-instrumentation` (which also changes
  `python/src/lib.rs`; the first check copied no `python/` and reported it as not applying) and
  `05-reciprocal-step` (§4.3). The option patches are written without
  the study's switches (each change always on); `src-opt` has them behind `Index.set_opt`.

## 4. The real levers (Part 2)

### 4.0 First, what kind of cost these are: compute, not cache misses

[measured; `scripts/warm.py`: each of 300 queries profiled twice back to back, the second call finding whatever the
first left in cache (this machine: 2 MB L2 a core, 260 MB shared L3), `out/warm_*.json`; core 1 alone]

| line, u (cold → warm) | glove 2,000 | glove 4,000 | LAION 1,000 text | LAION 2,000 text | LAION 2,000 image | yahoo 1,000 |
|---|---|---|---|---|---|---|
| group set-up | 3,235 → 3,111 | 3,040 → 2,924 | 10,733 → 10,173 | 12,263 → 11,907 | 10,788 → 10,349 | 7,295 → 6,958 |
| of which basis product | 1,409 → 1,182 | 1,270 → 1,235 | 4,130 → 4,160 | 5,156 → 4,806 | 4,091 → 4,080 | 3,003 → 2,804 |
| rotation | 639 → 620 | 557 → 506 | 4,310 → 3,786 | 4,455 → 4,456 | 4,232 → 3,929 | 2,199 → 2,164 |
| group tables | 1,187 → 1,309 | 1,214 → 1,183 | 2,293 → 2,227 | 2,652 → 2,646 | 2,465 → 2,340 | 2,093 → 1,990 |
| opening a cluster | 1,072 → 979 | 954 → 902 | 1,851 → 1,808 | 1,935 → 1,891 | 1,899 → 2,070 | 1,849 → 1,425 |
| of which its tables | 161 → 72 | 0 → 5 | 997 → 994 | 970 → 981 | 849 → 825 | 889 → 722 |
| a stored vector | 6 → 5 | 87 → 8 | 156 → 19 | 98 → 22 | 144 → 22 | 98 → 13 |

**Group set-up and opening run at the same speed with their data in cache** (0.9 to 1.0 of the cold cost; yahoo's
opening 0.77). They are arithmetic and short dependency chains, not misses: on LAION the basis product is 51,000
cycles a group for an exact two-pass VNNI product of a 512 × 512 int8 basis plus 15,000 of scalar post-processing
(`group_q2r`), the rotation 60,000 cycles for 78,000 f64 multiply-adds (`row64`, one horizontal reduction per output),
the group tables 35,000 cycles, and a cluster's table 52 to 93 cycles a 16-entry unit (`combine_lut`: two passes over the units,
eight-way reductions and scalar error bookkeeping per unit; §4.3). Only stored vectors are misses (warm 0.1 to 0.2 of cold; the cold
call here is colder than the anatomy's, whose repeated passes had already faulted the pages in). A caveat: this machine's
260 MB L3 holds every basis, rotation and centre table of these indexes, so "cold" here means out of L2, not out
of memory; on a machine with a small last-level cache, or a busy one, the cold costs can only be higher. Consequences:
caching a group's set-up across queries buys nothing unless the arithmetic itself is shared, **batching queries**
helps only by amortising arithmetic (several queries through one basis product, a matrix product instead of a vector
one: a throughput lever for batch search, not a latency one), and the remedies are fewer occurrences (groups,
openings) or less arithmetic per occurrence.

### 4.1 (a) Groups

[measured; glove rebuilt at 2,000 rows a cluster with 16 and 64 groups instead of the rule's 237
(`NGROUPS=16|64 scripts/build_idx.sh glove 2000 0`: same fit seed, so the same 592 clusters; only the groups and
their bases differ), constants timed at first open, anatomy as Part 1; `out/anatomy_glove_pc2000_s0_g{16,64}_item.json`,
`out/groups_glove_summary.json`. Note: `build_idx.sh` took `GROUPS=` from the first agent, which bash treats as its
own read-only array, so it never reached the fit; it now reads `NGROUPS=`.]

| glove, 2,000 rows | recall | time µs (this machine), ratio | opened / direct / groups set up | candidates / stored vectors | group set-up / opening / level rows / stored vectors, % | a group, u | an opening, u |
|---|---|---|---|---|---|---|---|
| 237 groups (the rule) | 0.90 | 1,510 (1.00) | 8.6 / 13.3 / 5.3 | 25,848 / 24,667 | 6 / 4 / 20 / 51 | 2,939 | 1,130 |
| 64 groups | 0.90 | 1,232 (0.82) | 20.0 / 1.8 / 7.0 | 47,611 / 3,061 | 8 / 10 / 43 / 13 | 2,469 | 1,079 |
| 16 groups | 0.90 | 1,141 (0.76) | 20.2 / 1.8 / 3.6 | 47,796 / 3,102 | 4 / 11 / 46 / 10 | 2,415 | 1,183 |
| 237 groups (the rule) | 0.95 | 2,923 (1.00) | 17.8 / 28.8 / 10.3 | 51,968 / 51,262 | 6 / 4 / 19 / 54 | 2,832 | 1,052 |
| 64 groups | 0.95 | 2,276 (0.78) | 43.4 / 3.7 / 12.2 | 99,654 / 5,158 | 7 / 11 / 44 / 10 | 2,428 | 1,050 |
| 16 groups | 0.95 | 2,073 (0.71) | 44.1 / 3.5 / 5.2 | 100,788 / 4,983 | 3 / 13 / 48 / 9 | 2,402 | 1,117 |

- **16 groups make glove 24 to 29% faster, 64 groups 18 to 22%**, at recall 0.9 and 0.95. The partition is the same,
  so this is not the seed-to-seed spread the leaves study warns of (8 to 15% across seeds); the timing passes resolve
  about 5%. One build per arm, one seed.
- **Where it comes from.** Fewer groups make an opening rarely a group's first, so the path choice stops charging
  `grp_us` to nearly every cluster and takes the index path (20 / 44 clusters opened instead of 8.6 / 17.8, 3,000 to
  5,000 stored vectors instead of 25,000 to 51,000), and the group set-ups paid fall from 10.3 to 5.2 a query at 0.95.
  Against the library's own index path at 237 groups (the zero-constants arm of §2, which opens every cluster and still
  pays its real costs: 1,407 / 2,557 µs), 16 groups are still **19% faster**, which is the group set-ups saved.
- **What it costs in rows: almost nothing on glove** [measured, like for like: every arm on the index path]. The
  share of candidates surviving level 1 rises from 0.110 / 0.088 (237 groups, zero arm) to 0.117 / 0.097 (16 groups),
  +6 to 10%; levels 2 and 3 and the stored vectors per candidate are unchanged or lower (0.0192 → 0.0183 at 0.9);
  the level cost per candidate is 2.05 / 1.86 u against 2.00 / 1.83. The group's tables per level are even cheaper
  (83 to 258 u against 107 to 428), the bases being fitted on more rows.

**LAION at 1,000 rows a cluster (999 clusters; 8 groups by the rule) with 2 and 32 groups** [measured; same fit
seed, so the same clusters; `out/anatomy_laion_pc1000_s0_g{2,32}_{text,image}.json`, `out/groups_laion_summary.json`]:

| LAION 1,000 rows | recall | text: time µs (ratio) | opened / direct / groups | candidates; level-1 survivors | stored vectors | group set-up % | image: time µs (ratio) | opened / direct / groups | stored vectors |
|---|---|---|---|---|---|---|---|---|---|
| 8 groups (the rule) | 0.90 | 1,911 (1.00) | 23.1 / 1.4 / 3.2 | 24,847; 27.4% | 1,342 | 11 | 663 (1.00) | 7.3 / 0.4 / 1.7 | 586 |
| 2 groups | 0.90 | 1,797 (0.94) | 24.1 / 1.8 / 1.6 | 25,616; 30.4% | 1,556 | 5 | 664 (1.00) | 6.8 / 1.0 / 1.1 | 1,023 |
| 32 groups | 0.90 | 2,511 (1.31) | 20.5 / 3.1 / 5.0 | 22,816; 24.2% | 2,411 | 14 | 808 (1.22) | 6.9 / 0.9 / 2.2 | 865 |
| 8 groups (the rule) | 0.95 | 3,321 (1.00) | 50.0 / 2.1 / 4.4 | 52,943; 28.0% | 1,630 | 8 | 949 (1.00) | 15.7 / 0.6 / 2.2 | 689 |
| 2 groups | 0.95 | 3,179 (0.96) | 54.0 / 2.4 / 1.8 | 56,404; 30.8% | 1,716 | 3 | 947 (1.00) | 16.1 / 1.1 / 1.3 | 1,122 |
| 32 groups | 0.95 | 4,116 (1.24) | 48.6 / 5.5 / 8.6 | 52,760; 23.9% | 3,678 | 13 | 1,173 (1.24) | 14.9 / 1.3 / 3.4 | 1,160 |

- **On LAION the rule's 8 groups are near the best; 2 groups gain 4 to 6% on text (at the edge of what the passes
  resolve) and nothing on image; 32 groups lose 22 to 31%.** A LAION query touches only 3 to 4 of 8 groups, so
  there is little set-up left to save, while 32 groups set up 5 to 9 a query and push 3 to 6 clusters to direct
  reads (group charges again), whose stored vectors cost 25 to 35 u each.
- **Both sides of the basis**: 2 groups let 30 to 31% of candidates past level 1 against 27 to 28% (+10%) and read
  3% more candidates; 32 groups let 24% past (−12%) and read up to 8% fewer. So on LAION a group's basis is worth
  about ±10% at level 1 per factor 4 in groups, and the set-ups and path changes it brings outweigh it in both
  directions. Deeper levels move less (level 4: 3.9% with 2 groups against 6.5% with 8, so the coarser basis even
  stops more rows there; the randomised levels' rotations are the index's, shared by all groups).
- **Reading across the two corpora**: the rule G = round(N / (0.5 n²)) is about right at n = 512 (8 groups for 1M
  rows) and far too many at n = 100 (237 for 1.2M rows: 5,000 rows, two and a half 2,000-row clusters, a
  group). A rule that bounds the groups a query touches, or rows a group of at least about 50,000 (glove at 16
  groups: 74,000), fits both measurements; at 10M rows the rule gives LAION 76 groups, which on this evidence would
  cost a query 20 to 30% unless the rule changes.

### 4.2 (b) The group basis product, batched or cached across queries

Not prototyped, on the evidence of §4.0: the product is arithmetic (51,000 cycles a group on LAION, the same warm),
already an exact VNNI kernel (`setup::qv_exact_v`, 16-bit query halves against int8 rows), and nothing about it is
shared between queries except the basis itself, which is already in cache. **Caching across queries: no gain.
Batching B queries** (one int8 matrix product per group for B queries) would raise the arithmetic intensity: [model]
at most the product's share of group set-up (38 to 43% on LAION, 39% on glove and yahoo) divided by up to B, that
is up to 3 to 6% of a LAION query at B ≥ 8 for a batch API; it does nothing for single-query latency. The
**rotation** (35 to 40% of a LAION group set-up) is the larger target for latency: its matrices are the index's, the
same in every group, and are already read once for all pending groups (`rotate`); a kernel computing eight outputs
at once without horizontal reductions would cut it severalfold, but it changes the f64 summation order, so the
rotated f32 weights can differ in their last bit and answers can differ (soundness is untouched: `ewj` bounds the
f32 rounding with 4U, while any order's f64 error is about 10⁻¹⁴ relative). Not prototyped.

### 4.3 (c) Level tables

[read from the code: `q.rs` `run_cluster` (the table at level l is built when `cq.luts[l]` is first needed),
`kern.rs` `group_tab`, `combine_lut`, `centre_tab`; measured: Table 1C, §4.0]

- **Built lazily per level: already so.** `run_cluster` builds a level's table only when a row of the cluster first
  reaches that level, and the group's f32 tables (`gq.gtab[l]`) are built once per group and level on first use. The
  counts confirm it: tables are built for 30 to 75% of opened clusters at the last level and 75 to 100% at the
  deterministic ones (§1.2). Nothing to gain.
- **Shared across the clusters of a group: sound, with a different decomposition, and not as the tables stand.** A
  cluster's table entry is v = Tq − α·s·θ (`unit_v`): Tq the group's table (shared by the group's clusters), θ the
  cluster's stored centre table (query-independent), α = `alr` and s a part's step, both per (query, cluster). Then
  quantised to 16 bits at a step chosen for this cluster (`combine_lut`), each unit shifted by its own minimum. The
  combined table cannot be shared, since α and θ are the cluster's. But a row's level sum splits exactly:
  Σ_u v_u(c_u) = Σ_u Tq_u(c_u) − α·Σ_u s_u θ_u(c_u) = A_r(q) − α·B_r, and **B_r is a constant of the row** (its codes
  against its own cluster's centre tables), which can be stored once per row and level, or computed at open of the
  index. The reader would then read every cluster of a group with the group's table alone, quantised once per (query,
  group) at a step chosen from the group's ranges, and add −α·B_r per surviving row. *Soundness*, as the certificates
  need it: the identity is exact in real arithmetic; the computed estimate differs from it by (i) the group table's
  f32 error, bounded today per part by `gt.err`; (ii) its quantisation at the group's step, bounded by half a step a
  unit (as `combine_lut` bounds its own); (iii) B_r's storage rounding, bounded at build (|B_r − B̂_r| ≤ ε_B), times
  |α|; (iv) the f32 multiply-add of α·B̂_r, 2U(|α B̂_r| + |A|). Each is an a-priori bound computable before the row is
  read, so the row's interval widened by their sum contains its true level sum, which is all a level's test needs; the
  exact modes keep their guarantee with these e terms in place of the per-cluster ones. Cost: 2 to 4 B a row and
  level (12 to 24 B over 6 levels, against 16 B of level 0) and a multiply-add a surviving row a level; saving: the
  cluster's tables, 690 to 1,170 u an opening on LAION and yahoo, and the per-cluster integer step (210 to 290 u),
  [model] about 900 to 1,400 u an opening, less 0.2 to 0.4 u a candidate (2,000 a cluster on LAION 2,000: 400 to 800
  u), **net 500 to 1,000 u an opening, 3 to 8% of a LAION query**, and much more for small cells (§5), where it is
  what makes a run of a parent cheap. It changes the index format (B_r), the integer path's step rule and every table
  consumer, so it is a build-and-reader project, not a switch; not prototyped here.
- **Made smaller or cheaper: one sound change prototyped.** `combine_lut` spends 52 to 93 cycles a unit (16 entries),
  several times its vector arithmetic; per unit it computes two f64 quotients by the step (`(hi − lo) / sc` for the
  accumulator bound `qsum`, `mag / sc` for the error `ey`). O_RCP (bit 16 in `src-opt`, `patches/05-reciprocal-step.diff`)
  multiplies by 1/sc instead. *Soundness*: x·fl(1/sc) is within 2⁻⁵² relative of x/sc; `qsum` carries a factor
  (1 + 10⁻⁶) and a +1 per unit, and `ey` is 4U32·mag + 3U32·65,536 with U32 = 2⁻²⁴, so both remain upper bounds by
  ten orders of magnitude; no table entry changes (entries use the f32 `inv` as before). 
  *Result* [measured; `scripts/ab.py` arms 0 and 16, 5 passes, `out/abrcp_*.json`, `out/part2_rcp.md`]: **identical ids
  on every query at every psi** (glove 2,000, LAION 2,000 text, LAION 1,000 image); the table line falls by 0 to 17%
  a table (median about 9%; the profiled runs), **0.1 to 0.9% of a query**; wall time 0.97 to 1.03 of the library,
  unresolved (half-widths 2.4 to 8.6%). So the divisions are not what makes a table cost 52 to 93 cycles a unit; the
  two passes over the units, the eight-way reductions and the scalar error bookkeeping per unit are, and a table
  kernel written for the cost per unit would have to restructure all three. Kept as `patches/05-reciprocal-step.diff`
  (sound, identical answers, small).


### 4.4 (d) What else the anatomy points to

- **The path choice's prices** (§2): on glove the cost model sends the reader to direct reads when the index path is
  cheaper in place; with the constants set to zero the reader is 17 to 27% faster at 1,000 rows and 7 to 13% at
  2,000, paying every real cost. Two causes are in `measure_once`: the index path is timed without the level width
  k-NN reads at, and a group's set-up is charged whole to the cluster that first needs it while 2.6 opened clusters
  share it on average. No code was prototyped here: the measured effect is that of the zero and half constants, and
  the fix is to time `cut_row_us` and `cl_us` with `with_width(psi)` set and to price a group by its expected
  sharing. A fix must keep some direct reads where the stop needs them (LAION 1,000 text, §2).
- **The stop's samples.** On LAION 1,000 text the clusters read directly (1.4 to 2.1 a query) feed the stream's δ
  and ρ; without them the reader opens 40 to 50% more clusters for the same recall. Any change that removes direct
  reads (cheaper openings, fewer groups) must give the stop another source of samples (the index path's own survivors'
  scores, which `visit_z` does not take today).
- **The level width and the integer step** (170 to 260 u and 210 to 290 u an opening) are each larger than the prelude
  and the candidate list; O_STEP takes 18 to 75% off the step at the price of identical answers (§3); the width is a
  small quadratic form a level (`w2_tau2`) plus coefficients when the window did not supply them, and was not
  examined further.
- **Rows dominate where clusters are large**: level rows and candidates are 40 to 70% of a LAION query. Nothing here
  changes them; they are the leaves study's and the small-cells gate's subject.

### 4.5 Ranking

| lever | measured gain (time to recall 0.9 / 0.95) | risk | effort | patch or evidence |
|---|---|---|---|---|
| a group rule with fewer groups where n is small | **glove 24 to 29% faster** at 16 groups for 237 (64: 18 to 22%); LAION: 2 groups for 8, 4 to 6% (text) and 0 (image); 32 groups 22 to 31% slower; rows within ±10% at level 1 | low: a fit parameter; one seed | a rule change in `fit.py` | §4.1 |
| path choice priced in place | **glove 17 to 27% faster** at 1,000 rows, 7 to 15% at 2,000 (zero / half constants), paying today's real costs; LAION 0 or worse | medium: must keep the stop's samples | change `measure_once` (width, group sharing) | §2, §4.4 |
| group tables + per-row constant B_r (cluster tables and step gone) | [model] 3 to 8% on LAION today; the enabler of §5 | medium: index format, integer path, a soundness review | weeks | §4.3, not prototyped |
| batch queries through the basis product | [model] up to 3 to 6% of a LAION query at B ≥ 8, throughput only | low | days | §4.2 |
| O_CUT (`01`) | 0.4 to 0.9% (its line); wall time unresolved | none: identical ids | done | `patches/01-reuse-sorted-range.diff` |
| O_STEP (`02`) | 0.4 to 1.0% (its line); unresolved | low: sound, answers change on 0.1 to 0.3% of queries | done | `patches/02-integer-step-bound.diff` |
| O_RCP (`05`) | 0.1 to 0.9% (its line); unresolved | none: identical ids | done | `patches/05-reciprocal-step.diff` |
| O_BUF (`04`) | 0.1 to 0.3% (its line); unresolved | none | done | `patches/04-candidate-buffer.diff` |
| O_PF (`03`) | unresolved, moves misses (−30 to −40% on the step, +15 to 35% on the path choice) | none | done | `patches/03-prefetch-next-opening.diff` |
| caching group set-up across queries | none: the costs are the same warm | | | §4.0 |
| lazy per-level tables | none: already lazy | | | §4.3 |

## 5. Small cells priced with these costs (Part 3)

### 5.1 The model and its weakest inputs

[model; `scripts/part3_model.py`, `out/part3_model_1M.md`, `out/part3_model_10M.md`] Unit: u. **Anchor**: the
measured anatomy of LAION at 2,000 rows a cluster (§1), text and image, recall 0.9 and 0.95. A design keeps today's
stored vectors, groups, query set-up, spreads and path choice, and changes five counts:

- *candidates* = today's / f(b), with f(b) the small-cells gate's leave-out μ+ψσ row factor of b-row cells over
  2,000-row clusters (LAION nested, one seed: text 2.6 / 3.4 at 125 / 31 rows and recall 0.9, 2.2 / 2.6 at 0.95; image
  3.4 / 5.1 and 2.9 / 4.0); flat cells read 1.4 (125) and 1.6 (31) times fewer rows than nested ones (yahoo, leave-out);
  composed keys (design b) read 2.2 times more than exact sub-centres (yahoo, `add` at G_lim raw, 125 rows; assumed
  at 31); a candidate costs today's 3.5 to 5.5 u (levels and candidate list);
- *parents opened* = today's × the gate's best-P count over the flat order's (yahoo T1b: 2.5 / 1.9 at 125 rows, 3.7
  / 3.9 at 31, recall 0.9 / 0.95); flat clusters read = today's × (2,000 / b) / f;
- *runs* (cells read inside an already-opened parent) = candidates / b, each at a run cost (prelude, level set-up,
  run_cluster's fixed part: 300 u today from Table 1C; 50 u if made lean);
- *keys* = parents opened × F (every cell of an opened parent; F = 2,000 / b), each at 8 u (a stored int8
  sub-centre: Table 1C's centre score) or 0.2 u (composed: a table entry and an add), plus 8 u to enter the order;
- *centre scan and order* = today's lines × K / 500, divided by 4 wherever more than 2,000 centres are scanned (a
  stored level above them, chapter 6, §6.19: 3.6 to 10 times fewer centres at up to 5% more rows).

At **10M** rows: candidates, clusters, runs and keys × 10^v (v = 0.37 text, 0.30 image, the law's exponents at a
fixed cell size, proposal 08 §4.4), centres × 10 (2,000-row parents: K₀ = 5,000, behind the same stored level),
group set-up × 1.5 (G = 76 by the rule; how many a query touches at 10M is not measured). Today's flat rule at 10M is
taken as 2,000 rows (the leaves study's best at 9.65M), priced by the same model.

**Calibration and weakest input.** The model's one checkable prediction is the measured step from 2,000 to 1,000-row
clusters on LAION at 1M: it predicts 0.89 to 0.95 of the 2,000-row time where the library measures 0.71 to 0.81
(Table 1A), so it is **pessimistic about smaller cells by 12 to 33%** at one halving. The cause is its weakest input:
the gate's idealised row factor (whole cells, exact scores, a fixed cell count) carried to the library's reader,
which gains more from smaller clusters than the idealised reader does (its candidates fall 2.1 times from 2,000 to
1,000 rows on LAION text where the gate's rows fall 1.3 times). Next weakest: the parents opened per query (yahoo's
best-P counts carried to LAION) and the run cost (300 u is the sum of measured lines, not a measured run).

### 5.2 Predicted time (ratio to today's best flat: 1,000 rows at 1M, measured; 2,000 at 10M, modelled)

| 1M rows, recall | opening priced at | today, u: 1,000 / 2,000 rows (measured) | (a) flat 1000 | (a) flat 500 | (a) flat 125 | (b) composed 125 | (c) sub-centres 125 | (b) composed 31 | (c) sub-centres 31 |
|---|---|---|---|---|---|---|---|---|---|
| LAION text 0.9 | today's opening; a run 300 u | 300,988 / 376,111 | 338,120 (0.89) | 320,075 (0.94) | 410,099 (0.73) | 511,721 (0.59) | 361,930 (0.83) | 780,496 (0.39) | 574,743 (0.52) |
| LAION text 0.9 | today's opening; a run 50 u | 300,988 / 376,111 | 338,120 (0.89) | 320,075 (0.94) | 410,099 (0.73) | 440,116 (0.68) | 338,210 (0.89) | 533,751 (0.56) | 475,651 (0.63) |
| LAION text 0.9 | opening halved; a run 150 u | 300,988 / 376,111 | 303,314 (0.99) | 275,031 (1.09) | 300,706 (1.00) | 406,541 (0.74) | 285,481 (1.05) | 540,368 (0.56) | 423,207 (0.71) |
| LAION text 0.9 | opening 300 u; a run 50 u | 300,988 / 376,111 | 279,372 (1.08) | 244,047 (1.23) | 225,460 (1.33) | 335,103 (0.90) | 233,196 (1.29) | 378,332 (0.80) | 320,231 (0.94) |
| LAION text 0.95 | today's opening; a run 300 u | 529,730 / 654,671 | 581,491 (0.91) | 590,026 (0.90) | 817,684 (0.65) | 980,897 (0.54) | 631,788 (0.84) | 1,795,186 (0.30) | 1,235,565 (0.43) |
| LAION text 0.95 | today's opening; a run 50 u | 529,730 / 654,671 | 581,491 (0.91) | 590,026 (0.90) | 817,684 (0.65) | 792,771 (0.67) | 560,173 (0.95) | 1,118,686 (0.47) | 956,591 (0.55) |
| LAION text 0.95 | opening halved; a run 150 u | 529,730 / 654,671 | 513,811 (1.03) | 490,762 (1.08) | 566,301 (0.94) | 776,078 (0.68) | 496,876 (1.07) | 1,200,561 (0.44) | 879,455 (0.60) |
| LAION text 0.95 | opening 300 u; a run 50 u | 529,730 / 654,671 | 468,636 (1.13) | 424,506 (1.25) | 398,509 (1.33) | 639,458 (0.83) | 406,860 (1.30) | 803,991 (0.66) | 641,896 (0.83) |
| LAION image 0.9 | today's opening; a run 300 u | 97,581 / 136,914 | 129,748 (0.75) | 133,796 (0.73) | 138,335 (0.71) | 151,847 (0.64) | 118,920 (0.82) | 196,844 (0.50) | 161,968 (0.60) |
| LAION image 0.9 | today's opening; a run 50 u | 97,581 / 136,914 | 129,748 (0.75) | 133,796 (0.73) | 138,335 (0.71) | 138,205 (0.71) | 114,832 (0.85) | 155,490 (0.63) | 146,299 (0.67) |
| LAION image 0.9 | opening halved; a run 150 u | 97,581 / 136,914 | 120,459 (0.81) | 121,775 (0.80) | 116,010 (0.84) | 127,058 (0.77) | 99,864 (0.98) | 147,458 (0.66) | 127,993 (0.76) |
| LAION image 0.9 | opening 300 u; a run 50 u | 97,581 / 136,914 | 113,772 (0.86) | 113,120 (0.86) | 99,937 (0.98) | 109,647 (0.89) | 86,275 (1.13) | 113,225 (0.86) | 104,033 (0.94) |
| LAION image 0.95 | today's opening; a run 300 u | 150,282 / 189,024 | 174,070 (0.86) | 183,463 (0.82) | 198,518 (0.76) | 234,053 (0.64) | 165,410 (0.91) | 377,513 (0.40) | 287,179 (0.52) |
| LAION image 0.95 | today's opening; a run 50 u | 150,282 / 189,024 | 174,070 (0.86) | 183,463 (0.82) | 198,518 (0.76) | 195,518 (0.77) | 151,377 (0.99) | 259,301 (0.58) | 240,595 (0.62) |
| LAION image 0.95 | opening halved; a run 150 u | 150,282 / 189,024 | 158,385 (0.95) | 160,459 (0.94) | 154,323 (0.97) | 189,625 (0.79) | 135,683 (1.11) | 262,850 (0.57) | 215,492 (0.70) |
| LAION image 0.95 | opening 300 u; a run 50 u | 150,282 / 189,024 | 148,340 (1.01) | 145,727 (1.03) | 126,019 (1.19) | 160,565 (0.94) | 116,423 (1.29) | 187,555 (0.80) | 168,848 (0.89) |

| 10M rows, recall | opening priced at | today, u: 1,000 / 2,000 rows (measured) | (a) flat 1000 | (a) flat 500 | (a) flat 125 | (b) composed 125 | (c) sub-centres 125 | (b) composed 31 | (c) sub-centres 31 |
|---|---|---|---|---|---|---|---|---|---|
| LAION text 0.9 | today's opening; a run 300 u | nan / 764,700 | 676,823 (1.13) | 636,884 (1.20) | 1,075,534 (0.71) | 1,082,602 (0.71) | 731,456 (1.05) | 1,712,671 (0.45) | 1,230,338 (0.62) |
| LAION text 0.9 | today's opening; a run 50 u | nan / 764,700 | 676,823 (1.13) | 636,884 (1.20) | 1,075,534 (0.71) | 914,743 (0.84) | 675,851 (1.13) | 1,134,245 (0.67) | 998,044 (0.77) |
| LAION text 0.9 | opening halved; a run 150 u | nan / 764,700 | 595,228 (1.28) | 531,290 (1.44) | 819,094 (0.93) | 836,036 (0.91) | 552,242 (1.38) | 1,149,756 (0.67) | 875,103 (0.87) |
| LAION text 0.9 | opening 300 u; a run 50 u | nan / 764,700 | 539,103 (1.42) | 458,657 (1.67) | 642,699 (1.19) | 668,568 (1.14) | 429,676 (1.78) | 769,906 (0.99) | 633,705 (1.21) |
| LAION text 0.95 | today's opening; a run 300 u | nan / 1,373,593 | 1,203,699 (1.14) | 1,227,021 (1.12) | 2,079,746 (0.66) | 2,138,341 (0.64) | 1,319,950 (1.04) | 4,047,221 (0.34) | 2,735,342 (0.50) |
| LAION text 0.95 | today's opening; a run 50 u | nan / 1,373,593 | 1,203,699 (1.14) | 1,227,021 (1.12) | 2,079,746 (0.66) | 1,697,331 (0.81) | 1,152,068 (1.19) | 2,461,351 (0.56) | 2,081,362 (0.66) |
| LAION text 0.95 | opening halved; a run 150 u | nan / 1,373,593 | 1,045,042 (1.31) | 994,323 (1.38) | 1,490,447 (0.92) | 1,658,199 (0.83) | 1,003,685 (1.37) | 2,653,283 (0.52) | 1,900,538 (0.72) |
| LAION text 0.95 | opening 300 u; a run 50 u | nan / 1,373,593 | 939,142 (1.46) | 839,004 (1.64) | 1,097,105 (1.25) | 1,337,930 (1.03) | 792,668 (1.73) | 1,723,634 (0.80) | 1,343,645 (1.02) |
| LAION image 0.9 | today's opening; a run 300 u | nan / 236,633 | 226,107 (1.05) | 241,726 (0.98) | 474,944 (0.50) | 266,428 (0.89) | 200,731 (1.18) | 356,209 (0.66) | 286,623 (0.83) |
| LAION image 0.9 | today's opening; a run 50 u | nan / 236,633 | 226,107 (1.05) | 241,726 (0.98) | 474,944 (0.50) | 239,208 (0.99) | 192,575 (1.23) | 273,698 (0.86) | 255,358 (0.93) |
| LAION image 0.9 | opening halved; a run 150 u | nan / 236,633 | 207,573 (1.14) | 217,741 (1.09) | 430,401 (0.55) | 216,968 (1.09) | 162,709 (1.45) | 257,672 (0.92) | 218,834 (1.08) |
| LAION image 0.9 | opening 300 u; a run 50 u | nan / 236,633 | 194,230 (1.22) | 200,473 (1.18) | 398,331 (0.59) | 182,228 (1.30) | 135,594 (1.75) | 189,366 (1.25) | 171,027 (1.38) |
| LAION image 0.95 | today's opening; a run 300 u | nan / 334,657 | 308,320 (1.09) | 334,065 (1.00) | 572,228 (0.58) | 424,501 (0.79) | 287,541 (1.16) | 710,741 (0.47) | 530,501 (0.63) |
| LAION image 0.95 | today's opening; a run 50 u | nan / 334,657 | 308,320 (1.09) | 334,065 (1.00) | 572,228 (0.58) | 347,614 (0.96) | 259,540 (1.29) | 474,878 (0.70) | 437,553 (0.76) |
| LAION image 0.95 | opening halved; a run 150 u | nan / 334,657 | 277,026 (1.21) | 288,167 (1.16) | 484,048 (0.69) | 335,855 (1.00) | 228,227 (1.47) | 481,958 (0.69) | 387,467 (0.86) |
| LAION image 0.95 | opening 300 u; a run 50 u | nan / 334,657 | 256,984 (1.30) | 258,771 (1.29) | 427,574 (0.78) | 277,873 (1.20) | 189,799 (1.76) | 331,725 (1.01) | 294,401 (1.14) |

### 5.3 The designs

**(a) Plain smaller clusters, with a cheaper opening and two-level routing over centres.**
*Fit*: k-means at K = N/b (above 4,096 clusters the library requires anchors, which cost about nothing: in study B's
paired test at 9.65M, three seeds on one partition, every query type came within about 3% of the build without them,
research/leaves/REPORT.md "Anchors"; the 11 to 20% once quoted here was one arm's anomaly, not the anchors, ibid.
"2,000a at 9.65M"); the group rule unchanged or, after §4.1, fewer groups. *Build*: unchanged; a stored level of
centres above them (chapter 6, §6.19) for K > 2,000. *Layout*: unchanged. *Reader*: the level above the centres,
and the cheaper opening (§4.3's shared tables, or a trimmed opening). *Time*: at 1M with today's opening, 500 rows
is 0.73 to 0.94 of 1,000 rows (the model; it is pessimistic, and the leaves study measured 1,000 as best at 0.96M);
at 10M, 1,000 and 500 rows are 0.98 to 1.20 of 2,000 with today's opening and 1.18 to 1.67 with a 300 u opening;
125-row flat clusters lose on image (the scan of 80,000 centres) and need both a cheap opening and the level.
*Exact modes*: the leaves study measured 1,000-row clusters at 1.08 to 1.11 of 2,000 for exact and threshold
queries; more clusters mean more key ranges to locate. *Filters*: under a 1% set a 500-row cluster holds 5 visible
rows, so clusters are read directly and the centre scan, K-fold, is the cost. *Work*: none in the fit and build;
the stored level and the cheaper opening in the reader.

**(b) Residual-prefix cells inside large parents** (proposal 08 §4: cell (c, j) a run of the parent's rows in
codeword order, key μ_c + q·w_j from a group's codebook). *Fit*: per group a codebook W of F words in the top k̃
coordinates of its basis, fitted on residuals. *Build*: rows of each parent sorted by codeword, then by key within a
cell; F + 1 offsets of 2 B a parent; W per group. *Layout*: the parent's rows permuted; nothing else. *Reader*: per
group touched, T = W·(Vᵀq)[1..k̃], F·k̃ multiply-adds on the product group set-up already made (512 to 2,048: a few
hundred u at most). **Reading a run of 31 to 125 rows without a full opening** needs the parent's opened state kept
alive: its CQ2 (tables of the levels reached so far, integer step, level width, centre products: 14 KB a parent on
LAION) cached by the reader across the parent's runs, and `run_cluster` entered on a slice [offset_j, offset_j+1)
with its per-call set-up made proportional to the slice (today about 300 u: the prelude's sorted range, level
set-up, candidate layout). **A run can share its parent's tables exactly**: a cluster's table depends on the query,
the group, the parent's centre (α and θ) and the step, all of which are the parent's, and the levels code each row
against the parent's centre, so a cell is a set of the parent's rows and reads with the parent's tables unchanged.
The level width can be reused across runs at the older k-th best (a lower t gives a wider width, so more rows kept:
safe for recall). The first run of a parent still pays the whole opening. *Time*: composed keys read 2.2 times the
rows of exact sub-centres (yahoo), which no cheaper key recovers: (b) loses to (c) at every opening price, and
beats today only at 10M with a 300 u opening and 50 u runs (1.03 to 1.30 at 125 rows). *Exact modes*: one sorted
range a cell instead of one a cluster (F binary searches, F short runs): the leaves study's 5 to 11% for
sub-clusters, and the gate's measurement 6 found sub-cells decide few more rows for exact k-NN. *Filters*: as
proposal 08 §4.5: nothing under 1% sets, little under correlated ones. *Work*: fit, build, layout and reader, and
the exact modes' range per cell: the largest of the four.

**(c) Sub-cells that reuse the parent's opening outright** (stored int8 sub-centres of a nested k-means, rows of a
parent sorted by sub-cell then key). Same layout and reader as (b); keys are centre scores (8 u at n = 512) against
(b)'s 0.2 u, which at 125 rows is 2 to 4% of the query (16 keys a parent opened), and the rows are the exact
sub-centres' (2.2 to 3.4 times fewer than the parents' at 125 rows on LAION, leave-out). Storage: n bytes a cell, 4
B a row at 125 rows. **The best design in the model at 125 rows**: 0.82 to 0.91 of today's best flat at 1M with
today's opening (a loss), 1.04 to 1.18 at 10M; with today's opening and lean runs, 0.85 to 0.99 at 1M and 1.13 to
1.29 at 10M; with a 300 u opening and 50 u runs, **1.13 to 1.30 at 1M and 1.73 to 1.78 at 10M**. At 31 rows every
variant loses at 1M and at best ties at 10M: 64 keys and 3.7 to 3.9 times the parents a query, with 31 rows read per
opening, make opening and keying the bill whatever a run costs (S10's bar, a quarter of the rows read per opened
parent, about 10 rows, is failed by 100 to 200 times by today's 1,500 to 2,300 u opening). *Exact modes and
filters*: as (b). *Work*: the build's nested k-means and permutation (the gate has the partition), the stored
sub-centres, and the run reader.

**(d) Better: make the parent cheap, not the cell.** Every design above is priced by two numbers this study
measured, the opening (1,500 to 2,300 u on LAION) and the run (about 300 u), and none pays at 1M while they stand.
The decomposition of §4.3 (a row's level sum as the group's table plus −α·B_r, B_r a stored constant of the row)
removes the cluster's tables (690 to 1,170 u) and the per-cluster integer step (210 to 290 u) from every opening,
so that an opening costs its remaining lines (prelude, centre products, width, level set-up: about 500 to 800 u)
and a further run of an opened parent only its level set-up and fixed part. It pays on today's index by itself
([model] 3 to 8% on LAION), and it is what turns (c)'s 0.82 to 0.91 into 1.13 to 1.30 at 1M. A cluster that needs
no tables of its own also removes the reason for large parents: (a) and (c) then converge on "small clusters keyed
cheaply, read with their group's tables".

### 5.4 Recommendation

**Build first the cheap parent: reading a cluster with its group's tables and a stored per-row constant (§4.3), so
that opening a cluster costs at most about 600 u and a further run of an opened cluster at most 50 u.** In its
smallest form that gives a real timing it needs no format change: compute B_r for every row and level at index open
(query-independent, from the codes and the stored centre tables), keep it in memory, and switch the reader's level
tables to the group's (quantised once per query and group) with the four error terms of §4.3 added to each row's
interval; time it on LAION 1M at 1,000 and 2,000 rows and glove at 2,000 (where cheaper openings also re-route the
path). **Bar**: (i) an opening measured in place ≤ 600 u on LAION (today 1,500 to 2,300); (ii) time to recall 0.9 and 0.95
≤ 0.95 of today's on LAION text and image at 1,000 rows (the model's 3 to 8%; 5 passes resolve 5% within one build,
and the change keeps the partition, so seeds are not needed for this bar); (iii) the exact modes' answers unchanged
on the library's tests and their time within 2%. Only if it clears (i), build (c) at 125 rows inside 2,000-row
parents from the gate's nested partition, with the parent's opened state kept across its cells, and hold it to a
run ≤ 50 u in place, 0.87 of today's best flat at 1M (a 13% gain is what 3 seeds resolve) and the exact modes to
1.05.

Two measured levers come before either, need no new code in the reader, and are the largest found here (§4.1 and §2):
a group rule that does not give small-n corpora a group per two or three clusters (glove 24 to 29% faster at 16
groups for 237; LAION's 8 are about right, and 32 cost 22 to 31%, which is what the rule would give it near 4M rows),
and a path choice priced in place (glove 7 to 27%).

## Not done

- One seed throughout (seed 0), and one build per group count: the group results compare builds of the same
  partition, which the timing resolves to about 5%, but they are not yet repeated on other seeds or at other sizes.
- yahoo at 2,000 rows (lost in the first agent's restart) was not rebuilt; yahoo enters Part 1 at 1,000 rows only.
- The cost-model fix of §4.4 (constants timed with the level width, groups priced by their sharing) and the shared
  group tables of §4.3 were not prototyped: the first is measured through the zero and half constants, the second
  is argued and priced [model].
- Part 3's predictions are [model] throughout; the small-cells gate's LAION composed counts and LAION parents-opened
  counts were not available, so yahoo's ratios stand in for them.

