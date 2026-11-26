# Item 2: the group rule — results

[measured, one build seed (fit seed 1000), the same partition in every arm of a data set; only the groups and their
bases differ.] Library build 0cac144f42a4a1e0 (this worktree before the rule change), timed with the harness
(`../bench/lw.py`): one thread on core 3, arms interleaved in one session, the arm order rotated each pass, ratios to
the first arm (today's rule). Absolute times are this machine's and are not to be cited. Counts are the harness's
(`explain_approx`, 1,000 queries per psi), interpolated at the recall targets like the times. Scripts: `build_arms.sh`,
`run_glove.sh`, `run_glove2.sh`, `run_yahoo.sh`, `run_yahoo2.sh`, `counts_table.py`, `knn_ties.py`; logs and data in
`/home/user/liminal-data/{work/item2,bench}`; what happened in `NOTEBOOK.md`.

## 1. glove 1.18M (n 100), 1,087 rows a cluster (K 1089)

Today's by-n gives 237 groups (4,994 rows a group). Arms: 237, 64 (18,492 rows a group), 32 (36,985), 24 (49,313;
the proposed rule's value), 16 (73,970), 8 (147,939).

**Time to recall** (`item2_glove_groups`: 4 passes kept, 7 discarded at the 5% calibration gate; per-pass range in
brackets):

| groups | 0.90 | 0.95 | 0.99 |
|---|---|---|---|
| 237 (today) | 1.000 | 1.000 | 1.000 |
| 64 | 0.906 [0.875, 0.929] | 0.908 [0.881, 0.926] | 0.835 [0.814, 0.872] |
| 32 | 0.885 [0.851, 0.989] | 0.902 [0.878, 1.021] | 0.824 [0.780, 0.877] |
| 24 | 0.864 [0.781, 0.916] | 0.869 [0.790, 0.939] | 0.789 [0.698, 0.828] |
| 16 | 0.859 [0.832, 0.884] | 0.850 [0.815, 0.883] | 0.781 [0.754, 0.823] |
| 8 | 0.830 [0.788, 0.890] | 0.841 [0.826, 0.884] | 0.778 [0.712, 0.802] |

A second session of the leading arms (`item2_glove_groups2`: 6 passes asked, 5 kept, 11 discarded at a 10% gate; the
machine's calibration moved 10 to 30% between passes even with every heavy job held off):

| groups | 0.90 | 0.95 | 0.99 |
|---|---|---|---|
| 237 (today) | 1.000 | 1.000 | 1.000 |
| 24 | 0.881 [0.849, 0.942] | 0.875 [0.824, 0.946] | 0.869 [0.821, 0.934] |
| 16 | 0.881 [0.846, 0.911] | 0.892 [0.821, 0.927] | 0.815 [0.761, 0.843] |
| 8 | 0.853 [0.831, 0.878] | 0.861 [0.841, 0.877] | 0.844 [0.724, 0.917] |

Across the two sessions, 8, 16 and 24 groups are within 1 to 5% of each other with no consistent order (24 beats 16 at
0.95 in the second session, 16 beats 24 at 0.99 in both); all three are **0.83 to 0.89 of today's time at 0.9 and
0.95 and 0.78 to 0.87 at 0.99**.

**Counts** (per query):

| groups | recall | groups set up | clusters opened (index path) | read directly | candidates (enter level 0) | enter level 1 | past level 1 | stored vectors |
|---|---|---|---|---|---|---|---|---|
| 237 | 0.90 | 12.4 | 25.4 | 4.7 | 35,669 | 3,893 | 1,083 | 3,962 |
| 64 | 0.90 | 7.8 | 28.1 | 2.0 | 37,350 | 4,245 | 1,118 | 2,166 |
| 32 | 0.90 | 5.6 | 29.1 | 1.1 | 37,979 | 4,374 | 1,132 | 1,692 |
| 24 | 0.90 | 5.0 | 28.4 | 1.5 | 37,432 | 4,327 | 1,121 | 1,858 |
| 16 | 0.90 | 4.2 | 29.4 | 0.6 | 38,009 | 4,442 | 1,131 | 1,416 |
| 8 | 0.90 | 3.0 | 30.0 | 0.4 | 38,471 | 4,515 | 1,134 | 1,301 |
| 237 | 0.95 | 23.8 | 55.3 | 12.3 | 75,288 | 6,793 | 1,236 | 8,058 |
| 64 | 0.95 | 13.3 | 62.2 | 5.1 | 79,395 | 7,586 | 1,277 | 3,652 |
| 32 | 0.95 | 8.9 | 66.2 | 3.0 | 82,643 | 8,016 | 1,302 | 2,579 |
| 24 | 0.95 | 7.5 | 62.7 | 4.0 | 79,294 | 7,731 | 1,276 | 2,975 |
| 16 | 0.95 | 6.0 | 66.7 | 1.8 | 82,448 | 8,144 | 1,299 | 1,994 |
| 8 | 0.95 | 3.9 | 68.0 | 1.1 | 83,431 | 8,328 | 1,304 | 1,694 |
| 237 | 0.99 | 73.7 | 228.3 | 58.3 | 293,872 | 23,367 | 1,782 | 31,597 |
| 64 | 0.99 | 30.8 | 253.8 | 23.3 | 304,085 | 26,155 | 1,804 | 11,122 |
| 32 | 0.99 | 18.0 | 276.6 | 14.6 | 323,457 | 28,494 | 1,868 | 6,942 |
| 24 | 0.99 | 13.9 | 266.7 | 21.3 | 317,446 | 27,935 | 1,814 | 9,614 |
| 16 | 0.99 | 10.0 | 271.0 | 10.3 | 314,684 | 28,408 | 1,842 | 5,027 |
| 8 | 0.99 | 5.6 | 273.6 | 6.7 | 315,041 | 29,135 | 1,846 | 3,714 |

(The clusters visited are the same in every arm within 3%: 30 / 68 / 280 at 0.9 / 0.95 / 0.99; psi within 0.02.)

- **Fewer groups are faster at every recall** down to about 24 groups, then flat: 64 groups 0.91 / 0.91 / 0.84, 32
  groups 0.89 / 0.90 / 0.82, and 8 to 24 groups 0.83 to 0.89 (0.9, 0.95) and 0.78 to 0.87 (0.99), with no resolved
  order among 8, 16 and 24 (two sessions). The proposed rule's 24 groups (49,000 rows a group) are on the plateau.
- **Where it comes from** (as the open-cost study found at 2,000 rows): groups set up fall from 12 / 24 / 74 a query to
  5 / 7.5 / 14 at 24 groups, and the path choice stops sending clusters to direct reads because of group charges
  (read directly 4.7 / 12.3 / 58.3 → 1.5 / 4.0 / 21.3; stored vectors 3,962 / 8,058 / 31,597 → 1,858 / 2,975 / 9,614).
- **What it costs in rows: little.** Candidates +5% / +5% / +8% at 24 groups (+8 / +11 / +7% at 8), rows entering
  level 1 +11 / +14 / +20% (8 groups: +16 / +23 / +25%), rows past level 1 +3.5 / +3 / +2% (8: +5 / +5.5 / +3.6%).
  A coarser basis lets more rows past level 0, but level 1 removes nearly all of them.
- **Exact modes** (`item2_glove_exact`, 200 queries; 2 passes kept, 9 discarded at the 5% gate): the tol = 0 threshold row
  sets at the rank-10 and rank-100 scores are identical in every arm (200/200). The exact k-NN *lists* match in order
  on 96 / 98 of 200 queries, and **as sets on 200 / 200** (`knn_ties.py`, 24 against 237; 16 not re-checked: the other 104 differ only in the order of the
  same ten ids, presumably in the rows' storage order, which the groups change). Exact times fall too: k-NN 10 0.835 (24 groups) / 0.787 (16),
  threshold rank 10 0.817 / 0.778, rank 100 0.900 / 0.902 of today's (only 2 passes kept: indicative, but no arm is slower).

## 2. yahoo 0.68M (n 384), 1,000 rows a cluster (K 677)

Today's by-n (and the new rule) gives 9 groups (75,256 rows a group). Arms 9, 4 (169,326), 18 (37,628). Timing
`item2_yahoo_groups2`: 6 passes kept of 6 at a 20% gate (a first session at the 5% gate kept 1 of 11 passes:
`item2_yahoo_groups`, 1.00 / 1.00 / 0.97 for 4 groups and 1.00 / 1.05 / 0.92 for 18, in line with the second).

| groups | 0.90 | 0.95 | 0.99 |
|---|---|---|---|
| 9 (today) | 1.000 | 1.000 | 1.000 |
| 4 | 0.995 [0.947, 1.028] | 1.006 [0.945, 1.062] | 1.010 [0.904, 1.096] |
| 18 | 1.019 [0.963, 1.082] | 1.006 [0.955, 1.021] | 0.964 [0.896, 1.069] |

| groups | recall | groups set up | opened | read directly | candidates | enter level 1 | past level 1 | stored vectors |
|---|---|---|---|---|---|---|---|---|
| 9 | 0.90 | 2.2 | 8.3 | 0.0 | 8,610 | 2,233 | 1,239 | 1,270 |
| 4 | 0.90 | 1.9 | 8.3 | 0.0 | 8,577 | 2,539 | 1,327 | 1,342 |
| 18 | 0.90 | 2.8 | 8.4 | 0.0 | 8,677 | 2,090 | 1,201 | 1,226 |
| 9 | 0.95 | 3.1 | 18.2 | 0.1 | 18,505 | 4,251 | 1,646 | 1,695 |
| 4 | 0.95 | 2.4 | 18.0 | 0.0 | 18,311 | 5,029 | 1,829 | 1,845 |
| 18 | 0.95 | 4.4 | 18.5 | 0.1 | 18,837 | 3,905 | 1,577 | 1,616 |
| 9 | 0.99 | 5.6 | 68.8 | 0.2 | 68,266 | 20,959 | 4,495 | 4,590 |
| 4 | 0.99 | 3.4 | 65.5 | 0.0 | 64,876 | 24,622 | 5,458 | 5,476 |
| 18 | 0.99 | 9.1 | 67.2 | 0.2 | 66,621 | 18,070 | 3,951 | 4,036 |

- **Flat**: every ratio within 0.96 to 1.02, inside the per-pass spread. At n = 384 a group's set-up is dearer and a
  query sets up only 2 to 9; the basis matters more than on glove (4 groups let 7 to 21% more rows past level 1, 18
  groups 3 to 12% fewer), and the two effects cancel between 38,000 and 170,000 rows a group.
- yahoo's rule is unchanged (min(9, 14) = 9), so the result says only that nothing is lost around it.

## 3. LAION 1M (n 512)

Not re-measured here: the rule keeps 8 groups (min(8, 20)), and the open-cost study's arms on the same partition
(`gates/open-cost/RESULTS.md` §4.1) stand: 2 groups 0.94 to 0.96 (text) / 1.00 (image), 32 groups 1.22 to 1.31. A 4 /
16 group check was optional and not run (each LAION arm is ~1.3 GB of disk and ~30 min of the shared build queue).

## 4. The rule

**Implemented as the default `by-n`** (tools/rules.py `groups_for`, src/fit.rs `Groups::ByN`, both with KAPPA /
`GROUP_KAPPA` 0.5, `MIN_ITEMS` / `GROUP_MIN_ITEMS` 50,000, `MAX_GROUPS` / `GROUP_MAX` 0 = no cap):

  G = max(1, min(round(N / (0.5 n²)), round(N / 50,000), K))

The earlier rule stays reachable as `--groups by-n-v1` (`Groups::ByNV1`): round(N / (0.5 n²)), from 1 to K.

| data | N | n | K | by-n-v1 | by-n (new) |
|---|---|---|---|---|---|
| glove | 1,183,514 | 100 | 1,089 | 237 | 24 |
| yahoo | 677,305 | 384 | 677 | 9 | 9 |
| LAION 1M | 999,448 | 512 | 999 | 8 | 8 |
| 1M at n = 128 | 1,000,000 | 128 | 500 | 122 | 20 |
| LAION 10M | 10,004,480 | 512 | 3,164 | 76 | 76 |

- **The floor of 50,000 is kept as proposed.** glove's measured optimum is a plateau from about 24 to 8 groups (49,000
  to 148,000 rows a group); 50,000 lands on its near edge. yahoo is flat from 38,000 to 170,000 rows a group; LAION 1M
  (open-cost study) is near-flat from 125,000 to 500,000 (2 groups 0.94 to 1.00) and loses below about 31,000 (32
  groups, 1.22 to 1.31). A larger floor (100,000: glove 12, yahoo 7, LAION 1M 8) is equally supported and was not
  separately timed; the measurements do not separate 50,000 from 150,000.
- Tests: `fit::tests::cluster_size_and_group_rules` (the table's rows, both rules, the rounding boundary at 75,000
  items) and `fit::tests::python_rules_agree` (rules.py against `Groups::count` for by-k8, by-n, by-n-v1 and a number,
  15 cases incl. glove at K 1089, LAION 3M and 10M). `cargo test --release`: 133 passed, 17 ignored, 0 failed (+4 in
  the CLI target); `maturin build --release` builds. Indexes already built keep their groups (the count is fixed at
  fit time); only new fits change.

## 5. Large N (the cap)

**Pending the 10M phase** (`../laion10m/PLAN.md`, a separate, sequenced phase). Nothing was built at large N here:
10M needs ~33 GB of disk for one arm (corpus 10.2 GB f16, the fit's Xs.npy 10.2 GB until the encode ends, ~13 GB of
index) and ~46 GB for two, against 17 to 25 GB free on a 15 GB-RAM machine; 5M needs ~23 GB for two arms. A 3M
corpus was prepared and then dropped (disk) before any build (`NOTEBOOK.md`). At 10M LAION the rule gives
min(76, 200) = 76 groups (the floor does not bind at n = 512), which the 1M evidence (32 groups 1.22 to 1.31) suggests
would cost 20 to 30% if the cost follows the groups a query sets up; on glove, 64 groups (18,500 rows a group) were about 5% slower than the 8-to-24-group plateau.
A cap (`GROUP_MAX`, 0 = none, in both rule files) is in place but **unset: pending the 10M phase**. The question for
that phase is whether time follows the number of groups (then a cap near 8 to 24, as at 1M) or rows a group (then the
floor alone suffices and 76 groups of 132,000 rows are fine). Arms to time there, on one partition: 76 (the rule), 24,
8.
