# Item 3: path choice priced in place (`measure_once`), notebook

25 November 2026, 19:47 to 21:30 UTC. Handover item 3; evidence `../../gates/open-cost/RESULTS.md` §0, §2, §4.4.
Code: `crates/liminal/src/v2/adaptive.rs`, `opts.rs` (bit `MEASURE_PRICED`), tests in `adaptive.rs` and `e2e.rs`.
Counts only here (no timing); every constant below was timed on a machine at load 12 to 17 and is noisy.

## What the evidence was about, and what had changed since

The open-cost study ran on a copy of the library from before the ann-speedup merge (fe14fc0, 25 Nov 14:32; cache key
v9). At that time k-NN priced its index path with `cl_us` / `cut_row_us`, the threshold query's constants, timed
without the level width. **The merge added `kcl_us` / `kcut_row_us`: k-NN's index path timed with
`KnnReader::with_width(PSI)` and `lean()`, which `knn` already uses.** So cause (a) of the handover is already fixed for
k-NN in today's code. `cl_us` / `cut_row_us` price the threshold query, which reads at the certified widths, so timing
them with k-NN's width would misprice it; they are left as they are.

Today's reader on my glove indexes already reads nearly everything on the index path (table below: at psi 4, 45 of 50
clusters at 1,000 rows, 33.1 of 33.2 at 2,000), unlike the study's 0 of 33 at 1,000 rows. The study's glove prize
(17 to 27% from taking the index path) is not available from the path any more; what is left of item 3 is the group's
price and how the constants are timed.

## What was changed (all behind `MEASURE_PRICED`, default off)

1. **A second set of constants, timed and cached with the first** (`Measured`: `prow_us[4]`, `pkcl_us`,
   `pkcut_row_us[4]`, `share`; 31 lines in `compute-constants.txt`; key version 15). `measure_once` times today's
   constants exactly as before; then `measure_priced` runs, so today's set is not perturbed. With the switch on, k-NN
   prices with `Measured::priced()`: `row_us := prow_us`, `kcl_us := pkcl_us`, `kcut_row_us := pkcut_row_us`,
   `grp_us := grp_us / share`; everything else (and the threshold query, the exact planner's rule) uses today's.
   `Adaptive` holds both (`m`, `mp`); `knn` reads the mask once per query and calls `knn_with(.., priced)`.
2. **(a) as it applies now: the k-NN reads timed as a query meets them** (`measure_priced`). `measure_once` reads
   every sampled cluster six times per pseudo-query and share (three paths at two k-th bests), so all but the first
   read find the cluster's rows in cache, and its second k-th best (the 100th) is lower than any a k = 10 query
   meets. The priced pass: 32 pseudo-queries (corpus rows halfway between `measure_once`'s 8), each at one visible
   share (j mod 4); for each, the first 32 clusters of k-NN's order (mu + 3 sigma), each at the running k-th best
   (k = 10) of those before it, read once, on one path, the paths alternating along the order; the index path with the
   width at `PSI`, its coefficients, its sorted range and its group set up beforehand (as `measure_once`'s k-NN
   path). Fits as in `measure_once` (index: relative LSQ of intercept + rows the range leaves; direct: per share, less
   `dir_us`). A share without a read keeps today's value.
3. **(b) a group priced by its expected sharing** (`group_share`): over 64 corpus-row pseudo-queries, unfiltered,
   `Adaptive::knn_with(.., PSI, priced = false)` with the constants just timed; share = Σ|clusters read| /
   Σ|distinct groups of those clusters|, at least 1. Derivation (also in the code): if a query's m read clusters were
   spread at random over G groups of K/G clusters, it would touch G(1 − (1 − 1/G)^m) groups, a share of about
   1 + m/(2G) for m small against G: **1.06 on glove at 1,000 rows (m ≈ 30, G = 237), against 2.3 to 2.6 found in
   place by the study**. Groups are fitted on the centres and a query's clusters are neighbours, so sharing lies
   between that and K/G (5 on glove 1,000, 2.5 at 2,000, 125 on LAION 1M) and depends on how many clusters a query
   reads; both are measured by reading. The clusters read stand for those opened (the sharing of a reader that opens
   what it reads, which is what the price is for). Corpus rows read fewer clusters than out-of-distribution queries, so
   the share is if anything low (group priced high, as today). Measured: **glove 1,000: 3.24; glove 2,000: 1.81;
   LAION 1M 1,000: 5.88.** The ski-rental purchase rule (`lost[g]`) is kept, at the divided price.
4. **The stop's samples (the caution): remedy "keep a minimum of direct reads", in its narrow form** (`Z_DIRECT` = 2).
   While fewer than 2 window clusters have been read directly (`visit_z`, whose rows give delta and rho), a cluster
   that *today's* prices read directly is read directly whatever the switched prices say. It adds no direct read where
   today has none (glove), and keeps today's 0.4 to 1.5 a query on LAION text. Not chosen: sampling `visit_z` from the
   index path's survivors, which are the rows above a cut (a truncated sample: its z moments are biased up and would
   need a truncation correction per cluster). A first version forced the first 2 window clusters direct
   unconditionally; it added direct reads where today's prices read none (glove 1,000 at psi 3: 0.3 → 2.3 a query;
   `out/*_v1forced.*`), so it was narrowed.

Exact k-NN (psi = ∞ goes to `knn2` before the switch is read), the threshold queries (they use `m` only) and the exact
planner's rule are untouched. With the switch off the code path is today's with today's constants.

## Tests

- `cargo test --release` (after `make_synth.py`): 132 passed, 1 failed, 17 ignored on the first run; the failure was
  my new test's own assertion at psi = ∞ on the empty visible set (path "empty", not "exact"); fixed to compare the
  answer with `knn2` and rerun with the other two constants tests: 3 passed. The CLI crate's tests: 4 passed. So
  133 passed, 0 failed, 17 ignored in the library.
- New: `adaptive::tests::degenerate_constants_are_refused` extended (the new constants checked, `priced()` arithmetic);
  `e2e::the_priced_switch_keeps_the_first_direct_reads_and_prices_the_rest`: on synth4k, every query, visible set,
  k ∈ {1, 10, 100}, psi ∈ {0, 1, 2, 4.5, ∞}: switch off = `knn` (ids, path, reads); with today's index path dear and
  the switched set cheap, off never takes the index path, on reads exactly min(read, `Z_DIRECT`) clusters directly and
  the rest on the index path; with equal sets the switch changes nothing; at psi = ∞ the answer is `knn2`'s.
- `e2e::measured_constants_are_cached_and_read_again` checks 31 lines round-trip.
- Python bindings build (maturin, wheel in `/home/user/liminal-data/wheels/item3/`, venv
  `/home/user/liminal-data/venv/item3`).

## Sanity counts (`sanity.py`; 1,000 test queries, k = 10, means per query; no timing)

Indexes built with `fit.py --basis dual --seed 1000` and the library's default encode, under
`/home/user/liminal-data/idx/item3-*` (glove 1,000 and 2,000 rows a cluster, LAION 1M 1,000 rows with the text
query sample). Columns: off / on. "groups" = groups set up by the index path; "vectors" = stored vectors read.
Exact k-NN ids identical with the switch on and off on 200 queries in all four runs.

**glove, 1,000 rows** (K 1,184, G 237, share 3.24):

| psi | recall | visited | direct | index | groups | vectors |
|---|---|---|---|---|---|---|
| 3.5 | 0.843 / 0.843 | 15.0 / 14.9 | 1.1 / 2.8 | 13.9 / 12.1 | 6.9 / 6.2 | 1,474 / 2,517 |
| 4 | 0.933 / 0.934 | 50.2 / 51.5 | 5.2 / 13.5 | 45.0 / 38.0 | 18.1 / 16.3 | 3,443 / 8,498 |
| 4.5 | 0.980 / 0.980 | 146.5 / 148.7 | 18.0 / 46.5 | 128.5 / 102.2 | 41.7 / 36.9 | 8,997 / 26,146 |
| 5 | 0.992 / 0.991 | 318.2 / 320.3 | 41.2 / 107.0 | 277.0 / 213.2 | 75.2 / 66.3 | 18,514 / 57,998 |

**glove, 2,000 rows** (K 592, G 237, share 1.81):

| psi | recall | visited | direct | index | groups | vectors |
|---|---|---|---|---|---|---|
| 3.5 | 0.831 / 0.829 | 10.0 / 9.7 | 0.0 / 0.2 | 10.0 / 9.5 | 6.9 / 6.6 | 1,625 / 1,770 |
| 4 | 0.935 / 0.933 | 33.2 / 31.9 | 0.1 / 0.9 | 33.1 / 30.9 | 20.3 / 18.9 | 1,916 / 2,638 |
| 4.5 | 0.978 / 0.977 | 91.9 / 90.3 | 0.3 / 3.4 | 91.6 / 86.9 | 49.9 / 47.0 | 2,391 / 5,038 |
| 5 | 0.991 / 0.991 | 187.1 / 186.7 | 0.5 / 7.9 | 186.5 / 178.8 | 90.9 / 86.4 | 3,044 / 9,083 |

**LAION 1M, 1,000 rows, text** (K 999, G 8, share 5.88; 0.2 to 0.7 clusters batched in both arms):

| psi | recall | visited | direct | index | groups | vectors |
|---|---|---|---|---|---|---|
| 4 | 0.848 / 0.848 | 15.7 / 15.4 | 0.4 / 0.4 | 15.3 / 15.0 | 2.8 / 2.8 | 2,145 / 2,152 |
| 4.5 | 0.901 / 0.901 | 27.1 / 26.6 | 0.6 / 0.7 | 26.4 / 25.9 | 3.6 / 3.6 | 3,146 / 3,161 |
| 5 | 0.937 / 0.936 | 46.9 / 46.3 | 0.9 / 1.0 | 46.0 / 45.3 | 4.5 / 4.5 | 4,966 / 4,993 |
| 5.5 | 0.958 / 0.960 | 76.5 / 76.0 | 1.4 / 1.5 | 75.2 / 74.5 | 5.4 / 5.4 | 7,982 / 8,034 |

**LAION 1M, 1,000 rows, image**: identical within 0.2 clusters at every psi (3.5 to 5: recall 0.856 / 0.911 /
0.947 / 0.967 both arms; direct 0.1 to 0.2; visited 4.7 / 8.4 / 14.6 / 23.3).

**Ablation, glove 1,000, sharing alone** (`ablate_share.sh`: the switched set's timed constants replaced by today's
in the cache file, so only `grp_us / share` and the kept direct reads differ): direct 1.1 → 0.9, 5.2 → 3.7,
18.0 → 12.9 at psi 3.5 / 4 / 4.5; stored vectors 1,474 → 1,360, 3,443 → 2,622, 8,997 → 6,186; groups set up
6.9 → 7.0, 18.1 → 19.0, 41.7 → 44.3; recall unchanged (0.843 / 0.933 / 0.979).

**The constants** (µs; today / switched; at share 1 for the row costs):

| index | kcl_us | kcut_row_us_1 | row_us_1 | row_us_4 / 16 / 64 | grp_us (÷ share) |
|---|---|---|---|---|---|
| glove 1,000 | 5.11 / 8.42 | 0.0057 / 0.0110 | 0.0235 / 0.0257 | 0.037 0.017 0.010 / 0.060 0.081 0.116 | 4.21 / 1.30 |
| glove 2,000 | 4.95 / 11.17 | 0.0069 / 0.0091 | 0.0240 / 0.0245 | 0.033 0.025 0.014 / 0.055 0.073 0.094 | 4.70 / 2.59 |
| LAION 1,000 | 5.32 / 8.46 | 0.0040 / 0.0084 | 0.0690 / 0.0764 | 0.081 0.078 0.029 / 0.126 0.154 0.173 | 25.07 / 4.26 |

## Reading

- **LAION**: the switch changes nothing material (text and image within 0.5 clusters, the same recall); the direct
  reads that feed the stop are kept (0.4 to 1.5 a query, as today), so no 40 to 50% blow-up of clusters opened.
- **glove**: the two halves pull apart. Sharing alone moves glove further to the index path (direct reads −18 to
  −29%, stored vectors −8 to −31%). The re-timed reads move it back towards direct reads (2.6 times today's at 1,000
  rows; from under 1 a query to 0.9 to 7.9 at 2,000), because timed once each, at the k-th bests a query meets, k-NN's
  index path costs 1.6 to 2.3 times today's constant per opening and 1.3 to 2.1 times per row, while a direct row at
  share 1 costs only 2 to 11% more (a plausible reading: rows read in order prefetch well, the index path's codes and
  survivors' vectors do not; at sparse shares the direct rows rise 1.5 to 11 times). Recall is unchanged at every
  psi. Whether the re-timing is the truth in wall time is for the timed harness: counts cannot say.
- For timing, three arms are available on one opened index without rebuilding: off; on (both halves); on with the
  cache's `prow_us`, `pkcl_us`, `pkcut_row_us` lines set to today's values (`ablate_share.sh`, sharing alone). Note
  the switched constants were timed under load 12 to 17; re-time them (delete `compute-constants.txt`) on a quiet
  machine before timing.

## Files

- `sanity.py`, `ablate_share.sh`; outputs `out/sanity_*.{log,json}`, `out/ablate_share_glove_pc1000.*`,
  `out/sanity_glove_pc1000_v1forced.*` (the first, unconditional `Z_DIRECT` version, on its own constants).
- Indexes: `/home/user/liminal-data/idx/item3-glove_pc1000_s0`, `item3-glove_pc2000_s0`, `item3-laion_pc1000_s0`
  (each with its `compute-constants.txt`; the fit's `Xs.npy` still there).

## 26 November: timing (see RESULTS.md)

- Merged the shared branch (harness, conventions); added `MEASURE_SHARE` (bit 8, sharing alone with today's timed
  constants) so the ablation is a switch arm on one index, not an edited cache. `cargo test --release`: 133 passed,
  0 failed, 17 ignored; CLI 4 passed. Rebuilt CLI and venv pyliminal (fingerprint d50450276fb91474).
- Indexes rebuilt with this CLI via `lw.py build`: item3-glove_pcby-n_s0, item3-glove_pcby-n_g24_s0,
  item3-laion_pcby-n_s0 (glove 2,000 rows built and then deleted unused, after the coordinator's policy change;
  the old item3-* indexes deleted). First opens (both constant sets) by `lw.py counts` on the quiet machine.
- `time_all.sh` ran glove default (time + exact) and G = 24 (time); its G = 24 `exact` was stopped in the queue (the
  exact paths do not read the mask, glove's exact run suffices) and LAION was timed alone (`out/time_laion.log`).
- Queue waits for TIME.lock / BUILD.lock were 20 to 70 min per run.
