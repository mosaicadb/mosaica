# Item 3: path choice priced in place: results

26 November 2026. Shared harness `../bench/lw.py time` (5 passes kept, calibration tolerance 20%, 1,000 queries a
slot, core 3, one thread, BUILD.lock exclusive), three arms on one opened index of one build (library fingerprint
d50450276fb91474, commit 4831acd): **today** (mask 0), **priced** (`MEASURE_PRICED`, bit 0: both halves of item 3),
**share** (`MEASURE_SHARE`, bit 8: the group's set-up divided by its sharing alone, today's timed constants; both
switched arms keep today's first `Z_DIRECT` direct reads). Indexes built with this build (`lw.py build --cli`), seed
0, today's rules; each one's cost constants (both sets) timed at its first open by `lw.py counts` on the quiet machine.
Times are ratios to today, interpolated to the recall (robust mean; per-pass range in brackets). [measured]

## Time to recall (ratio to today)

| index | arm | 0.90 | 0.95 | 0.99 |
|---|---|---|---|---|
| glove default (1,087 rows, K 1,089, G 237; share 2.57) | priced | 0.986 [0.92, 0.99] | 1.012 [0.94, 1.10] | 1.040 [0.96, 1.06] |
| | share | 0.965 [0.89, 1.04] | 0.987 [0.92, 1.07] | 0.963 [0.93, 1.00] |
| glove default, G = 24 (share 11.2) | priced | 1.065 [0.99, 1.14] | 1.056 [1.01, 1.12] | 1.052 [0.97, 1.12] |
| | share | 1.011 [0.86, 1.11] | 0.996 [0.95, 1.05] | 0.973 [0.93, 1.01] |
| LAION 1M default (1,000 rows, K 999, G 8; share 5.88), image | priced | 0.986 [0.94, 1.02] | 0.994 [0.95, 1.05] | 1.008 [0.95, 1.10] |
| | share | 1.007 [0.96, 1.07] | 0.985 [0.91, 1.01] | 1.036 [0.94, 1.14] |
| LAION 1M default, text | priced | 1.006 [0.94, 1.10] | 0.992 [0.95, 1.09] | 0.904 [0.86, 0.93] |
| | share | 0.999 [0.90, 1.16] | 1.005 [0.97, 1.09] | 0.992 [0.96, 1.03] |

## Counts at the same recall (per query: clusters visited / read directly / on the index path / groups set up / stored vectors)

| index | recall | today | priced | share |
|---|---|---|---|---|
| glove default | 0.90 | 30.1 / 2.9 / 27.1 / 13.4 / 2,713 | 30.1 / 4.2 / 25.9 / 13.3 / 3,444 | 30.0 / 2.1 / 27.8 / 13.9 / 2,183 |
| | 0.95 | 67.5 / 7.9 / 59.6 / 25.6 / 5,135 | 67.3 / 11.9 / 55.3 / 25.3 / 7,326 | 67.3 / 5.4 / 61.9 / 27.0 / 3,685 |
| | 0.99 | 275.8 / 36.4 / 239.4 / 76.9 / 18,145 | 280.3 / 61.6 / 218.7 / 76.6 / 31,493 | 277.6 / 25.9 / 251.8 / 82.0 / 11,916 |
| glove G = 24 | 0.90 | 30.2 / 0.5 / 29.7 / 5.1 / 1,366 | 29.8 / 4.8 / 24.9 / 4.9 / 3,869 | 30.2 / 0.5 / 29.7 / 5.2 / 1,332 |
| | 0.95 | 68.5 / 1.3 / 67.3 / 7.8 / 1,775 | 66.5 / 13.5 / 52.9 / 7.4 / 8,414 | 68.6 / 1.1 / 67.5 / 7.9 / 1,691 |
| | 0.99 | 290.6 / 6.1 / 284.5 / 14.2 / 3,585 | 280.8 / 71.3 / 209.5 / 13.7 / 37,808 | 287.8 / 5.5 / 282.3 / 14.2 / 3,316 |
| LAION image | 0.90 | 7.5 / 0.1 / 7.4 / 1.8 / 917 | 7.5 / 0.1 / 7.3 / 1.8 / 913 | 7.5 / 0.1 / 7.4 / 1.8 / 916 |
| | 0.95 | 15.7 / 0.2 / 15.5 / 2.3 / 1,131 | 15.5 / 0.2 / 15.3 / 2.3 / 1,119 | 15.7 / 0.2 / 15.5 / 2.3 / 1,129 |
| | 0.99 | 110.7 / 0.6 / 110.1 / 4.5 / 3,069 | 112.7 / 0.7 / 112.0 / 4.6 / 3,068 | 110.9 / 0.5 / 110.4 / 4.5 / 3,057 |
| LAION text | 0.90 | 26.4 / 0.8 / 25.6 / 3.5 / 3,224 | 25.9 / 0.8 / 25.0 / 3.5 / 3,219 | 26.7 / 0.7 / 25.9 / 3.5 / 3,210 |
| | 0.95 | 62.5 / 1.4 / 61.1 / 4.9 / 6,778 | 61.2 / 1.6 / 59.6 / 4.9 / 6,714 | 63.1 / 1.3 / 61.7 / 5.0 / 6,732 |
| | 0.99 | 328.9 / 4.1 / 324.7 / 7.3 / 42,535 | 311.9 / 5.2 / 306.8 / 7.3 / 38,718 | 334.0 / 3.8 / 330.2 / 7.3 / 42,793 |

## Exact modes (`lw.py exact`, glove default, 200 queries, 5 passes)

Identical answers with both switches on: exact k-NN ids 200/200, threshold rows at tol = 0 (t = rank-10 and rank-100
score) 200/200, for both arms. Times (ratio to today): knn10 1.052 [0.95, 1.13] / 1.056; thr10 1.019 / 1.035; thr100
0.975 / 0.982. The exact paths do not read the mask at all (`knn` and `threshold` never reach `Adaptive`; psi = ∞ in
`knn_approx` returns before it is read), so these spreads (±5% on 200 queries) are the harness's noise on this
workload, not an effect; the 2% bar cannot be resolved with 200 queries a slot here, and holds by construction.

## Reading

- **Background.** Item 3's evidence (open-cost §2) came from a library before `kcl_us` existed; today's k-NN index
  path is already timed at its level width, and today's reader already opens 87 to 99% of the clusters it reads on
  glove and LAION (counts above). The prize the study saw on glove (17 to 27% from the path) is not there to take.
- **The timed half (re-timed constants, `prow_us`, `pkcl_us`, `pkcut_row_us`) loses on glove.** Timed once per cluster
  at the k-th best a query meets, k-NN's index path comes out 2.1 to 3.3 times today's constant per opening (glove
  `pkcl_us` 10.3 against `kcl_us` 4.0 µs; G = 24: 12.1 against 3.7; LAION 12.6 against 6.1) while a direct row
  costs about the same, so the priced reader moves glove clusters to direct reads (0.95: 7.9 → 11.9; G = 24: 1.3 →
  13.5) and reads 1.3 to 10.5 times the stored vectors. The clock says the move is wrong: 1.01 to 1.04 of today on
  glove (0.99 at recall 0.9), 1.05 to 1.07 with G = 24 (per-pass ranges mostly above 1). Today's constants price the
  two paths better than the cold single-read timing.
- **On LAION** nothing moves at 0.9 and 0.95 (0.99 to 1.01 for both arms; direct reads 0.1 to 1.6 a query kept, so
  the stop's samples are intact). The one outlier, priced text at 0.99 (0.904 [0.86, 0.93], 5% fewer clusters at the
  same recall), comes from a recall curve interpolated between psi 7 and 8, where the arms' curves are flat; it is
  one seed and one point. The priced arm reads 1.1 more clusters directly there (5.2 against 4.1), whose rows feed
  the stop's moments, which could move the stop; but at 0.9 and 0.95 the same mechanism moves nothing. Not counted as
  an effect without a repeat on a finer psi grid.
- **Sharing alone** helps a little where groups are many: glove at G = 237, 0.965 / 0.987 / 0.963 (direct reads −28
  to −32%, stored vectors −20 to −34%, groups set up +4 to +7%), but only one of three per-pass ranges lies wholly at
  or below 1 (0.99: [0.93, 1.00]). With G = 24 (item 2's direction) a query sets up 5 to 14 groups and sharing changes
  nothing (1.01 / 1.00 / 0.97); on LAION (G = 8) it changes nothing (0.99 to 1.04).

## Recommendation

**Drop item 3; leave both switches off.** [measured, one seed]

- Do not adopt `MEASURE_PRICED`: its re-timed constants make glove up to 4% slower with 237 groups and 5 to 7% slower
  with 24, and change nothing on LAION at 0.9 / 0.95.
- Do not adopt sharing alone as a default either: at most 2 to 4% on glove with today's 237 groups, within the
  harness's ±5% per-pass noise, and nothing once item 2 cuts glove to ~24 groups, nor on LAION. If item 2 is not
  adopted, sharing alone could be re-timed with more passes (it is the one arm that never lost by more than noise).
- The code can stay behind its bits (off by default; exact modes untouched) until item 2 is settled, then be removed:
  the second constant set adds a second timing pass to an index's first open (`measure_priced`, `group_share`).

Build note: timed with the build of commit 4831acd (the switch commit). The later merge of the shared branch added
only an unused export (`Adaptive::centre_spreads`) to the library, so the indexes were not rebuilt for it.
Outputs: `/home/user/liminal-data/bench/timings/item3_*` (`_summary.md`, `.json`, per-query `.npz`); script
`time_all.sh`; logs `out/time_all.log`, `out/time_laion.log`.
