# filt2: the one-price stop across k and under visible sets: notebook

What was run, in order, and the dead ends. Results: `RESULTS.md`; tables: `out/tables.md` (`tables2.py`), per-arm
numbers in `out/*.json`.

## 2026-11-28

### Setup
- Worktree fast-forwarded to `claude/youthful-babbage-fposcj` (82c9045: filt1 and the "other k" fallback); it had
  been created at the merge base.
- Own venv `/home/user/liminal-data/venv/filt2` (`--system-site-packages`), wheel in `wheels/filt2`, this worktree's
  CLI. Every build, test, index build and long numpy step through `/home/user/liminal-data/heavy`.
- Indexes rebuilt as filt1's (`build_idx2.sh`: fit.py `--basis dual --per-cluster by-n --seed 1000`, LAION with
  `--query-sample qtrain_text.npy`): `filt2-glove-pcby-n-s0`, `filt2-laion-pcby-n-s0` (LAION: fit 394 s, encode
  273 s). `check_part.py`: every entity in the same cluster as filt1's index, and mu_c, sigma_c, rad s on 20 test
  queries equal to filt1's export to 1e-9, so filt1's work files (`work/filt1/<name>/stats_*`, `truth_*`, `vis_*`)
  serve filt2's replays unchanged. The library's k = 10 calibration on glove reproduces filt1's exactly (kappa 1, m 16,
  f 1.0; gamma 3.92 / 4.18 / 4.71).
- yahoo left out: no prep on this machine (only the raw download), so not cheap.

### Offline data (`truth2.py`, `tilt.py`)
- `truth2.py`: unfiltered truth to depth 1,000 (test and training queries; agreement with filt1's top 100: 1.0 /
  0.9999 / 0.9999), the training queries' visible top 100 under every set, each (query, cluster)'s visible-row
  score mean and sd under every set (the oracle of direction 2), the trace ratio tr C_vis / tr C per cluster for the
  fixed sets, and the 100 best visible scores among the 16 first clusters. 6 to 8 min a query set.
- `tilt.py`: 25% sets between random and region: cluster c's share proportional to exp(alpha z_c), z_c the cluster
  centroid's projection on one random direction (standardised), alpha 0.03 .. 1; dispersion 1.3 / 2.4 / 6.3 / 25 /
  108 / 328 (glove), 1.4 / 2.1 / 6.0 / 26 / 108 / 301 (LAION).

### Replays (`rp.py` the rule; `kcurve.py`, `keff.py`, `tiltrep.py`)
- `rp.plan` generalises filt1's `replay_f.plan`: the first-priced set grown to 2 kappa k visible rows (`grow`), any
  (mu, sigma) per (query, cluster) (direction 2), the screen on the library's mu (`screen_lib`), a per-query shift of
  tau-hat (direction 3's correction).
- First k-curve (glove): gamma is close to linear in log k (4.44 / 3.91 / 3.32 / 2.65 at k 1 / 10 / 100 / 1,000 for
  0.9); piecewise linear through 1, 10, 100, 1,000 delivers every held-out k within 0.005; the nearest stored k misses
  by up to 0.07. LAION image: without growth tau-hat has no root on 23% of queries at k = 500 and on all at 1,000
  (kappa 16, m 8: 8 clusters of ~1,000 rows hold fewer than 16,000), so growth is required; with it the curve bends
  (flatter past k 200) and 1, 10, 100, 1,000 missed held-out k by up to 0.016: the stored k became 1, 3, 10, 30, 100,
  300, 1,000 (`s7`), held out 2, 5, 20, 50, 200, 500.
- First filter replay (glove, k = 10, today's baselines from filt1's sweep): the effective k = k N / N_vis meets every
  target on random-25 and random-1 at 0.80 to 0.99 of today's rows at the set's psi; it misses region-25 (0.854),
  region-1 (0.851) and cap-1 (0.865) at 0.9; top-25 over-reads at 0.9 / 0.95; bottom-25 reads 14 to 56 times today's.
  The visible centroid and trace ratio (d2c) fix region-25 on glove (0.901 / 0.950 / 0.991 at 0.82 / 0.94 / 0.80) but
  not on LAION image (0.874 at 0.9).
- Dispersion of each fixed set over the clusters (`oneprice::dispersion`): random 0.98 to 1.0, region-25 450 / 533,
  region-1 380 / 439, cap-1 42 / 312, top/bottom-25 0 (glove / LAION). Hence the routing rule: a set spread as a random
  draw goes to the stop, others keep today's stop. top/bottom-25 cannot be told from random by counts.
- Added after the first LAION results: d2p (direction 2 with the screen on the library's mu, cheaper in a reader),
  d2m for the in-cluster sets (their visible mean with the library's sigma: what d2c would see if such a set were
  fixed), the per-query correction (`corr2`, `corr4`), and the tilted sets (`tiltrep.py`) to place the dispersion
  threshold.

### Today's stop swept (`today2.py`)
- As filt1's `today_f.py` (psi 0 .. 12, the clusters read incl. the direct batch, idealised recall), over: every set
  at k 10; unfiltered at k 1, 2, 5, 10, 20, 50, 100, 200, 500, 1,000; random-25, region-25, top-25, bottom-25 at k 1
  and 100; the training queries at k 10 (the unfiltered psi of each target, what a user has today at any k).
- The first version also swept the training queries at every k; at about 3 min a run and 37 runs a query set that was
  ~2.5 h a query set, so it was stopped and restructured: training at k 10 only, k 3 dropped, the runs sharded over
  three single-thread processes in one heavy command (`today_shards.sh`; within the lane's three cores).

### Reader (uncommitted until tested; WIP commit b54d042)
- `oneprice::Calibration::curve` (`KPoint`: k, a gamma and today's psi per target), written to JSON only when
  present (a calibration of one k is byte-identical to before); `dial_at(dial, k)`: the dial's place among the own
  k's target gammas, the same place on each stored k, piecewise linear in ln k; `K_SLACK` 1.05 past the last k
  (a 1% set at k 10 has k_eff 1,000.01).
- `Adaptive::calibrate_curve`: `calibrate` at the own k, then at each other k with that rule, the clusters priced
  first grown (`oneprice_plan_at`), today's psi at that k (the level width) and gamma refined on the reader at that
  width, kept rising with the target. `cal_rows` / `cal_cost` factored out of `calibrate` (same arithmetic).
- `knn`: own k unfiltered exactly as before; any other k inside the curve: `knn_oneprice_vis` at the curve's gamma
  and width with growth; a visible set with dispersion <= `VIS_DISP_MAX` (2): the same at k_eff = k N / N_vis over
  the visible rows; else today's stop with `fallback` "k out of range" / "visible set clustered" / "visible set" (a
  calibration of one k).
- lw.py / worker.py: `--k`, `--vis`, `--truth` for counts and time (defaults unchanged, cache names unchanged).

### After the restart (09:00 onwards)
- `make_synth.py` re-run; `cargo test --release`: 148 passed, 1 failed (a unit-test line of mine: `usable_at` on a
  2-query calibration says "too few queries" first; fixed).
- LAION chain: partition and statistics identical to filt1's (`check_part.py` ok), calibration identical (image
  2.61 / 3.01 / 3.96, text 2.98 / 3.35 / 4.17; kappa 16, m 8 / 16, f 1.0 / 1.15). Today's sweeps sharded: ~25 min a
  query set (one shard's k = 1,000 run the longest).
- Tilted sets on LAION image: the effective k holds to dispersion 108; at 301 rows 1.08 / 1.09 at 0.9 / 0.95. Glove
  the same (328: 1.12 at 0.9). So dispersion alone does not break the effective k; sets in islands do (cap-1 fails at
  42). `VIS_DISP_MAX` set to 10 (was 2).
- The per-query correction (`corr2`, `corr4`): fails (random-1 0.82, top-25 0.78 to 0.86, bottom-25 300 times).
- **kappa at large k.** The LAION image curve with kappa 16 read 1.04 to 1.27 times today's rows at k >= 200 while
  meeting its targets; kappa 1 read 0.74 to 0.99 there. Variant `gk` in `kcurve.py`: kappa(k) = clamp(kappa 10 / k, 1,
  kappa). It held the rows everywhere, but k = 200 (held out) missed by 0.011 to 0.019: the curve bends at the knee
  k = 160 where kappa reaches 1. Storing the knee (`s7k`) fixed it: every held-out k on every query set within the bar.
  Built into `calibrate_curve` (`Calibration::kappa_at`, the knee added to the stored k), and under visible sets at
  k_eff (`keff_glob_gk`): random-1 on image now 0.41 / 0.60 / 0.72 of today's rows (0.52 / 0.76 / 0.88 with kappa
  fixed).
- **bottom-25 under the routing.** Its dispersion is 0, so the reader would route it to the stop, which misses on
  LAION (image 0.87 to 0.94, text 0.71 to 0.86). The first cluster's visible mean z (filt1's moments) separates it:
  bottom-25 -1.2 to -1.4 median (under -0.5 on 99.8 to 100% of queries), random-25 within +-0.12, top-25 +1.2 to +1.3,
  random-1 noisy (about 12 rows, 5 to 8% under -0.5). The guard (`GUARD_ROWS` 30, `GUARD_DELTA` -0.5) went into
  `knn_oneprice_vis`. Replayed: hands over all bottom-25 and no random, top or cap query. The e2e test needed sets
  with at least 30 rows in the first cluster; synth4k's sigma runs wide (its lowest half: mean z -0.50), so the test
  checks that `knn` follows the stop's own guard decision and that some query triggers it.
- Build sequencing. An edit to `e2e.rs` landed while the bindings compiled. The library's fingerprint covers
  `crates/liminal/src`, so the CLI and the wheel could have differed: the build was stopped and redone from one
  source. Fingerprint 59846301e015f218 for both, indexes re-encoded with it (glove 40 s, LAION 3 min).
- **Library calibration** (`calib_curve.py`, glove): k = 10 alone 72 s, 964 bytes; across k (7 stored) 591 s, 2,485
  bytes. Its gammas per k match the replay's idealised ones to 0.01.

- LAION calibrations: image k = 10 alone 37 s / across k 417 s; text 197 s / 3,455 s (single thread; the k = 1 and
  0.99 refinement raised gamma from 5.15 to 7.35 at a width of 13.4, and k = 300 / 1,000 reader passes are long).
- `check_lib.py`: the reader at each target's dial. glove and text meet every target at every k; image k = 1 to 5
  falls short (0.852 to 0.887 for 0.9) — its example queries are corpus rows (item 4's risk 3), the gap widening as k
  falls (-0.012 at k = 10). Own-k answers identical to the one-k calibration on 1,000 / 1,000 queries, every set.
- Timings (`time_chain.sh`, `timesum.py` -> `out/timing.md`). The first attempt failed in a minute: the arm string
  had `%cal=...` before `#grid` (lw.py reads `INDEX#GRID%OP`), so the grid was taken into the calibration's name.
  Fixed and re-run: 15 runs in 63 min, then `lw.py exact` (identical 200 / 200, time 0.991 to 1.007).
- **random-1 timed slower (1.10 to 2.07) though it touches fewer rows**: it visits 5 to 14 times today's clusters of
  ~10 visible rows, which today's stop batches unpriced. Added `VIS_ROWS_MIN` (64 mean visible rows a cluster
  holding one; field `Adaptive::vis_rows_min`), fallback "visible set sparse". e2e test: the fixture's random 10%
  (~12 rows a cluster) now falls back; the test lowers the field to run the stop and the guard on synth4k. Rebuilt
  (fingerprint d931bb56ddd31bad), re-encoded both indexes, `cargo test --release` 149 + 4 passed; on glove's real
  index random-25 runs the stop, random-1 "visible set sparse", region-25 "visible set clustered" (50 / 50 each). The
  unfiltered and random-25 timings stand: their code path did not change.

### Live stop (the owner's second phase; `live.py`, `live_eval.py`, `dloop.py`, `live_sum.py`)
- One sequential replay per (query, set, rule) yields every dial: the stop at the first step where the running max of
  the unread clusters' least z passes gamma (A, B) or where the expected miss falls under B k (C). Re-solving tau over
  the unread clusters after each read is counted in the modelled time.
- live.py was slow at first: tilted sets' truth was mapped through positions instead of entity ids (fixed), then
  capped (z up to 7, 400 clusters, 64 candidates per re-solve).
- A (local tau, k = 10 dial) passes region-25 on LAION image and text (rows 0.63 to 0.78 of today's), fails glove
  region-25 at 0.9 / 0.95, region-1 and cap-1 everywhere; over-reads random and tilted sets 1.2 to 2.5 times and
  breaks top-25 (0.60 to 0.90). B (local delta / rho shrunk to the global) moves little. C's budget fitted unfiltered
  does not carry to the sets. D's gain loop does not converge: misses are rare events at 1 query in 20.
- D2 (200 sampled queries read deep, proxy truth at the 0.99 dial + 1) passes region-25 (bar glove 0.95, rows 1.04),
  the tilts and top-25; region-1 and cap-1 read 1.0 to 1.24. The sampled queries read 6 to 17 times today's rows at
  0.9. Not built: no rule is clean across the sets. Written up in RESULTS "Live stop".

### Calibration cost (the owner's third phase; `calprof.py`, `costchk.py`, `costsum.py`, `truthcost.py`, `cost*.sh`)
- Instrumented first: `Calibration::timing` (seconds and reader passes per phase, not stored) and `CalOpts` behind
  `calibrate_with` / `calibrate_curve_with`, the bindings' `opts` string (commit 9494114 has every option tried).
  Each options string: calprof.py (the calibration, single thread, saved as `cost-<kind>-<tag>`), then costchk.py
  (the test queries at k 1, 2, 5, 20, 50, 200, 500, 1,000; "today" at the base curve's width), costsum.py the table
  (`out/cost.md`), with today's stop re-fitted on the test queries from today2.py's sweep.
- Timings vary +-10% between identical settings (own-k part 76 to 93 s on glove): other agents' light processes.
  Reader passes are exact.
- Profile: every search's last target dominates (0.99: glove 45 of 76 s, image 28 of 51, text 174 of 222). A width
  search is 8 to 15 passes (0.5 steps from the last target's psi, then 5 bisections), a refinement 7 (24 at text
  k = 1 0.99: gamma 5.1 -> 7.35, 562 s). Text's 0.99 pass is 9.6 s against image's 1.4 s: its queries need 3.4 times
  the rows at 0.99 (152,515 against 44,675 a query at k = 10) at a wider psi.
- warm starts hurt glove's own k (guess from the default line too high: the passes above the answer are the
  expensive ones). bisect 3: 25% fewer own-k passes, rows +1 to 3%. Neither kept.
- carry + line: other k cost nothing, but image over-reads at k >= 200 (1.30 to 1.37 of the base curve's rows, 1.02
  of today's re-fitted at held-out k): the own k's refinement (0.39 at 0.99) is too much there (0.08 at k = 1,000).
  Refining at k = 1 as well ("ends") re-ran text's 562 s and over-fitted it (k = 1 0.99 read 1.46 times today's). So:
  refine at the largest k only ("high", on 200 queries), interpolate in ln k above the own k, carry the own k's below.
- The width: read off the line at the other k it changes recall a little and rows not at all on glove; on text at
  k = 1 it is wider than today's psi and the stop then needs a lower gamma (0.41 of today's rows at 0.99 instead of
  1.46). At the own k the default line (no width search, "nowidth") costs 0 to 16% more rows at k = 10, within the bar.
- Kept as the library default: nowidth + high + line + 200 queries (`CalOpts::default`); `CalOpts::full` the old one.
  `calibrate_one_price` dropped `opts` for `measure_every_k` and `threads`, and `fit_width` now defaults to false.
- threads=3: text 130 -> 45 s, image 34 -> 16 s, same calibration.
- A cost_chain3 waiter hung: cost.sh waits while `pgrep -f queue2.sh` matches, and its parent's command line named
  queue2.sh. Chains now run from script files.

### Machine
- The container restarted at about 08:58 and killed every job: `make_synth.py` (mid-write: the test data was left
  with meta.json only), the LAION chain after its build, the LAION-text tilt set, two k-curve re-runs. Re-run through
  `queue.sh` (one sequential runner, each step through heavy).
