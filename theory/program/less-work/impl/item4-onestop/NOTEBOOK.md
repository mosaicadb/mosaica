# Item 4, first step: offline replay of the static one-price stop with the library's σ (risk 1), and the cheap τ̂ (risk 2)

What was run, in order, and the dead ends. Results: `RESULTS.md`; full tables: `out/tables.md` (from `tables.py`).

## 2026-11-25

### Setup
- Worktree branch `worktree-agent-a29eb29cfc6a8134e` had been created from `main`; moved (no commits of its own) to the
  work branch's head `03cd794` (`claude/youthful-babbage-fposcj`), where `impl/` and the handover live.
- **Library export (read only, nothing on the query path changes).** `crates/liminal/src/v2/adaptive.rs`:
  `Adaptive::centre_spreads(ix, q) -> (mu, sigma)`, every cluster's μ_c (the int8 centres, `Approx::centre_scores`) and
  σ_c(q) (`sigma_of`: 16 stored directions and the isotropic rest), computed on the scaled query (`Prep2::unit`) as
  approximate k-NN computes them, scaled back by 2^sh. `python/src/lib.rs`: `Index.centre_stats(q) -> (mu, sigma, n_c)`
  and `Index.entity_clusters() -> cluster of every entity id`. No existing function changed.
- Builds on cores 0–2: `cargo build --release -p liminal-cli` (9 min on a loaded machine), `maturin build --release`
  (12.5 min) into `/home/user/liminal-data/wheels/item4/`, installed with `--force-reinstall --no-deps` into the venv
  `/home/user/liminal-data/venv/item4` (`--system-site-packages`; the system python's pyliminal is untouched).
  The CLI and the wheel come from the same source, so the CLI's saved indexes open in the wheel without a rebuild
  (the library's source fingerprint matches); checked on glove (opened in 2 s, no encode).
- `cargo test --release -p liminal-index` after `make_synth.py`: 132 passed, 0 failed, 17 ignored (1,488 s on the
  loaded machine).

### Indexes (`build_idx.sh`, as `gates/open-cost/scripts/build_idx.sh`: fit.py --basis dual --seed 1000, LAION with
`--query-sample qtrain_text.npy`, then `liminal --v2 --index DIR --rebuild`), under `/home/user/liminal-data/idx/`:

| index | K | groups | fit / encode (s, shared loaded machine) |
|---|---|---|---|
| item4-glove-pc2000-s0 | 592 | 237 | 59 / 622 |
| item4-glove-pcby-n-s0 (1,087 rows) | 1,089 | 237 | 87 / 325 |
| item4-yahoo-pc2000-s0 | 339 | 9 | 156 / 401 |
| item4-yahoo-pcby-n-s0 (1,000 rows) | 677 | 9 | 203 / 380 |
| item4-laion-pc2000-s0 | 500 | 8 | 265 / 549 |
| item4-laion-pcby-n-s0 (1,000 rows) | 1,000 | | 261 / 507 |

`Xs.npy` is kept in each (pyliminal would rebuild from it if it ever found the saved index stale); delete when done.
The partition is the library's own k-means (fit seed 1000), not prep's `part_pc*_s0.npz`, so the replay's exact arm
is a re-run of the gate on another partition, not a copy of its numbers.

### Training queries
- glove item: `qtrain_item[:1000]`; LAION text: `qtrain_text[:1000]` (as the gate).
- yahoo item and LAION image: no separate training queries in prep, and gate A's corpus-row sample
  (`work/gateA/<name>/sample_nn.npz`) is not on this machine. `train_sample.py` draws 1,000 corpus rows (seed
  20261125) and finds each one's exact top 10 with itself excluded (faiss flat IP). Unlike the gate, the row stays in
  its own cluster's μ and σ (a small optimism on the training side only; both arms share it).

### Replay (`export.py`, `replay.py`)
- `export.py`: per query (test and training), library μ_c, σ_c from `centre_stats` (query zero-padded to the index
  dimension), and the exact μ_c = q·(cluster mean), σ_c = √(qᵀΣ_c q) (Σ_c about the mean, 1/n_c) from the corpus
  rows in the library's clusters (`entity_clusters`). Library μ is the cluster mean's score (not a unit centre's):
  median error 0.000σ, p10–p90 within ±0.03σ (±0.07σ LAION text).
- `replay.py`: four arms (exact; lib; lib μ + exact σ; exact μ + lib σ), each with the gate's fixed count in μ+ψσ order
  (ψ from training), the gate's own normal-order fixed count (cross-check), the one-price cut (τ̂ by 36-step bisection
  over all K, κ ∈ {1, 4, 16} from training; one cut ζ_c ≤ γ over all queries, rows at equal mean recall on test, as
  `orders.py` `oneprice` counts it), the same with γ carried from training (delivered recall), and the μ-only cut
  (σ replaced by each cluster's mean σ over training queries, the hardness gate's variant). Plus τ̂ restricted to the
  top 32/64 clusters by μ + 4σ, calibrated the same way (risk 2: does the cut care?).
- Cross-check against the gate (exact arm, 2,000 rows, one seed, rows over the normal-order fixed count at 0.95):
  yahoo 0.718 (gate 0.73), LAION image 0.677 (0.69), text 0.824 (0.81), glove 0.647 (0.64). The replay reproduces
  the gate on the library's partition.
- First tables used μ_lib/μ_exact as a diagnostic; meaningless where μ ≈ 0 (yahoo). Replaced by (μ_lib − μ_exact)/σ_exact.

### τ̂ (`tau_cheap.py`)
- First version of Newton had a bug: a converged iterate equal to the bracket end fell back to a 0.05 jump, so 6 steps
  did worse than 4. Fixed (closed bracket test, stop on a step < 1e-7).
- **The handover's restriction (top clusters by μ+4σ) is not an approximation of the full τ̂ on these data.** At τ̂
  the best clusters sit at z ≈ 3.5–4.5, and hundreds of clusters at z 4–6 each add 10⁻³–10⁻² expected rows, together
  10–30% of κk (glove κ=1: 15 clusters within z ≤ 4 of τ̂, 155 within 5, 375 within 6, of 592). So top-M sums miss
  1e-3 to 4e-2 of τ̂. A sound restriction is S = {c: μ_c + 6σ_c ≥ τ}, grown after the solve until no cluster within 6σ
  is missing (a comparison per cluster, no tail evaluation): errors < 4e-7.
- But the cut does not care which τ̂ is used, as long as γ is calibrated with the same rule: the top-32/64 τ̂ reads
  0.94–1.04 (top 64: 0.98–1.03) of the full τ̂'s rows at every recall (all six indexes' replay tables).
- Start point: the k-th best μ + 4σ is closer to τ̂ than μ + 2σ (τ̂ − t0 is 0.06–0.19 above the μ+2σ start on glove);
  Newton from it converges in about 4 iterations.
- Numpy times per query are overhead-dominated (an indication only, as the brief says).

### Machine
Load average 16–17 on 4 cores during the LAION builds (other agents' fits and encodes); only counts are cited.
After every run here had finished, the coordinator's convention update (CONVENTIONS fde8b8f) arrived: heavy commands
under `flock -s /home/user/liminal-data/BUILD.lock`. `build_idx.sh` and `run_one.sh` now take it per command; the runs
recorded above ran before it (they held no lock).

### Order of runs
`build_idx.sh` glove 2000, yahoo 2000, glove by-n, yahoo by-n (chain 1); `run_one.sh` on each; `chain2.sh`: LAION 2000
and by-n built and run. `replay.py` was re-run on glove/yahoo 2000 after adding the restricted-τ̂ arms and the new
diagnostics; `tables.py` last.

## 2026-11-25 (evening): the library build

### Merge and policy
- Merged `claude/youthful-babbage-fposcj` (ede2c9e: harness `impl/bench/lw.py`, item 3's MEASURE_PRICED, BUILD.lock),
  later 65233b5 (heavy jobs one at a time through `/home/user/liminal-data/heavy`). A first build chain under
  `flock -s` was stopped when the policy changed and rerun through `heavy`. The 2,000-row item4 indexes were deleted
  (disk); the three default-size ones were re-encoded by this build (`build_lib.sh`; fits unchanged).

### Why the σ bounds do not decide the cut (design check before writing the reader)
- The handover asked to classify clusters as surely in or out of the cut from √(low_c)|q| ≤ σ_c ≤ √(top_c)|q| and
  compute σ only for the ambiguous ones. Offline on the default-size indexes (script
  `bounds.py`, numbers here): σ/σ_hi has median 0.19 (text) to 0.55 (glove), σ/σ_lo 1.1 to 2.2. With them, 845 to
  996 clusters of about 1,000 are ambiguous for the cut at γ ≈ 3 and the whole index is inside the bound-based 6σ window
  (the exact window holds 140 to 913). The bounds decide nothing.
- σ costs `sig_us` = 0.45 (glove), 0.95 (yahoo), 1.49 µs (LAION) on this machine: σ for all K would be 0.5 to 1.5 ms,
  more than a whole query at 0.95 (today's reader: about 0.5 ms on LAION image). So σ must be computed for about as
  many clusters as are read.
- A cheap stand-in for σ exists in the reader already: the stream's rad_c·s, s = √(qᵀCq / tr C), C the pooled
  within-cluster covariance. Offline (C from 200,000 rows): log(σ / rad s) has within-query sd 0.06 (glove), 0.12
  (text), 0.17 (yahoo, image), plus a per-query offset (mean −0.13 to +0.10).
- `design_screen.py` (offline, library μ and σ, κ = 16; output `/home/user/liminal-data/work/item4/design_screen.txt`):
  τ̂ over the M clusters of largest μ + 4 rad s (exact σ for them), rad s rescaled per query by ρ = the geometric
  mean of σ / (rad s) over those M, and every other cluster with μ + γ f ρ rad s ≥ τ̂ priced; read the priced
  clusters with ζ ≤ γ. Rows over the full rule's at equal recall, and σ computed a query:
  M = 16, f = 1.15: glove 1.01 / 1.04 / 0.97 (87 / 169 / 384 σ at 0.9 / 0.95 / 0.99), yahoo 1.02 / 1.02 / 0.99
  (18 / 33 / 194), image 0.95 / 0.93 / 0.87 (17 / 22 / 63), text 1.11 / 1.11 / 1.09 (57 / 127 / 410).
  f = 1.0 is cheaper but costs text 1.3 times the rows; f = 1.3 costs about twice the σ for 3% on text. Chosen:
  M = 16, f = 1.15 (`OnePrice::default`), settable per index (`Index.set_one_price`).

### The reader (`v2::oneprice`, `Adaptive::knn_oneprice`)
- `knn` reads the mask once; ONE_PRICE_STOP and no visible set and a finite psi → `knn_oneprice` with γ = psi; else
  today's `knn_with` unchanged (mask 0 is the same code path as before; `the_one_price_stop_is_switched`).
- Plan before any read: centre scores (already computed), rad s for all K (K multiplies), the top M by μ + 4 rad s
  priced, τ̂ by Newton (`oneprice::tau_newton`, start the k-th best μ + 4σ among them, bracketed, to a step < 1e-10)
  over those M, ρ, the screen over all K (a comparison each), σ for the screened, the cut ζ ≤ γ sorted by ζ. Then every
  cluster of the cut is read, direct or index path by today's measured prices (MEASURE_PRICED's when that bit is
  also on), levels at `width_psi` (4.5), no stop. If the cut holds fewer than k rows, clusters by μ + 4 rad s are
  added until it does.
- Normal tail in Rust: Numerical Recipes' erfc fit (fractional error < 1.2e-7), whose log needs no exp for z ≥ 0.
- A Newton bug found by the test from an adverse start: on a flat tail the step was unbounded (to 1e56); steps toward
  an open side are now capped by the growing bracket step.
- Calibration (`Adaptive::calibrate`, `calibrate_corpus`; pyliminal `calibrate_one_price`, `calibrate_one_price_corpus`,
  `one_price_dial`): per training query and κ ∈ {1, 4, 16}, every cluster's least γ at which the reader's rule reads it
  (max of its ζ and, if not among the M, its screen threshold (τ̂ − μ)/(f ρ rad s)), σ for all K (a calibration can
  afford it); per target, the least γ whose idealised mean recall reaches it and the κ with the fewest rows there;
  stored as `oneprice-calibration.json` in the index directory (one calibration per index: the kind of queries it
  will serve). The corpus-row default stores a warning for out-of-distribution queries.
- Harness: `lw.py` arms take an optional own grid (`#a:b:step`), used by counts and by `time --psis auto` (each arm
  timed at its own bracketing points); the worker reports `cut`, `tau_steps`, `tau_cyc`, `query_cyc`.

### First library run: level width fixed at ψ 4.5 (outputs kept with the suffix `_w45`)
- `chain_lib.sh` (counts, calibration, `lw.py time`, 5 passes kept, tolerance 20%): time over today's reader at
  0.9 / 0.95 / 0.99: glove 1.01 / 0.89 / 0.59; yahoo 0.88 / 0.83 / 0.67 (4 passes kept, 7 discarded); LAION image
  1.02 / 0.99 / –, text 0.91 / 0.74 / –. LAION does not reach 0.99: with the widths fixed at ψ 4.5 the image recall
  stops at 0.976 and text at 0.989 whatever γ (rows read go on rising). Today's reader widens its levels with ψ (its
  ψ is 6.9 to 7.8 at 0.99). Part of the 0.99 gains on glove and yahoo above is the narrower width (yahoo: 1,338
  stored vectors read against today's 4,601), not the stop.
- Calibrated on training queries, the fixed-width reader delivered glove 0.906 / 0.949 / 0.990, yahoo 0.897 / 0.947
  / 0.988, LAION image 0.883 / 0.931 / 0.968, text 0.898 / 0.944 / 0.981: the idealised calibration ignores what the
  levels lose inside a cluster. The corpus-row default on LAION text delivered 0.783 / 0.876 / 0.965 (risk 3).
- τ̂ solve (`tau_share.py`, cycle counters, 300 queries): glove 0.6 / 0.4 / 0.2% of the query (whole plan incl. σ
  and screen 8 / 8 / 5%); yahoo in `out/tau_share_item4-yahoo-pcby-n-s0_w45.json`.
- A tail script waited for `^exit` in a log that carries per-index `exit 0` lines and ran early (installed the
  `explain_profile` wheel, from unchanged library source, mid-run; harmless, same fingerprint).

### Second build (`chain_w.sh`)
- `OnePrice::width(γ)` = 2γ − 1.3 by default: today's ψ at the same recall against the one-price γ on the four query
  sets is close to that line (image 3.9 / 4.6 / 6.9 at γ 2.6 / 3.1 / ~4.2; text 4.5 / 5.3 / 7.05 at 2.97 / 3.38 / ~4.3;
  yahoo 4.8 / 5.7 / 7.8 at 2.86 / 3.39 / 4.68; glove 3.8 / 4.2 / 4.95 at 2.9 / 3.1 / 3.6, glove the furthest off).
  So both arms read inside a cluster alike and differ in which clusters they read.
- Calibration refinement (`calibrate(..., refine)`, default on in pyliminal): after the idealised γ, raise it at its κ
  until the reader itself delivers the target on the training queries (steps of 0.125, then 5 bisection steps).

### Third build and the measurements reported (`chain_w3.sh`)
- The second chain stopped twice: the re-encode needs the fit's `Xs.npy`, which had been deleted after the first
  encode (refitted with the same seed, `chain_w2.sh`); then the refinement on corpus-row training queries ran to the
  end of its search because each row found itself (recall capped at 0.9). Fixed with `exclude` (one entity a query not
  counted; `calibrate_corpus` passes the rows themselves) and a test.
- Final build: stop tests (7) passed, CLI, wheel, the three indexes re-encoded, then per index `lw.py counts` (today's ψ grid,
  the stop's γ grid 1.5:6:0.25), `calib.py`, `lw.py time` (5 passes kept; 1 / 5 / 5 discarded on glove / yahoo /
  LAION; probes spread up to 100%+ within a pass while other agents' jobs ran), `tau_share.py`, `lw.py exact` on glove.
- Timing outputs: `/home/user/liminal-data/bench/timings/item4w_item4-*-pcby-n-s0*` (this build), `item4_item4-*`
  (fixed width), `item4w_exact_glove` and `item4_exact_glove`. Logs: `/home/user/liminal-data/work/item4/libw_*.log`,
  `lib_*_w45.log`. Calibration and τ̂-share JSON: `out/calib_*.json`, `out/tau_share_*.json` (`_w45`: first build).

## 2026-11-26: follow-ups (fewer σ, seeds, 4.82M)

Merged `claude/youthful-babbage-fposcj` at 1eee1f0 (items 2, 3, 5; the one-price branch in `Adaptive::knn` runs before
item 3's pricing modes).

### Fewer σ: offline
- Better cheap spreads (`proxy2.py`), from the index's own order state, against the library's σ (log error, sd within
  a query; LAION image / text / yahoo / glove): today's stream spread rad·s 0.18 / 0.12 / 0.17 / 0.06; on the pooled
  covariance's 16 directions with each cluster's diagonal there 0.16 / 0.11 / 0.16 / 0.05, with its full 16 × 16 block
  0.11 / 0.11 / 0.14 / 0.04. σ from a cluster's first j directions only (`sigma_partial.py`; j n bytes): j = 4 gives
  0.12 / 0.06 (image / text), j = 8 0.07 / 0.04, at a quarter and half of σ's cost. None is close enough to make the
  screen's margin unnecessary.
- `design_screen2.py` (output `work/item4/design_screen2_laion.txt`): fewer clusters priced first (E) with τ̂ from
  ρ-scaled stand-ins over M: image σ 16 → 7 at 0.9 for the same rows (E 4, f 1.0), but text then reads 1.28 times the
  rows; with f 1.15 text needs about as many σ as before. The two kinds want different rules.
- Where an image query's time goes (`phases.py`, cycle counters, 300 queries, second round): today 420 µs with order +
  spread 12%; the stop 392 µs with its plan (order) 17%. The plan's 16 σ cost about what the 2.3 fewer clusters save.

### Fewer σ: in the library
- The calibration now chooses the rule as well as γ: κ ∈ {1, 4, 16} × m ∈ {8, 16} × f ∈ {1.0, 1.15, 1.3}, each with
  its least γ reaching the target (idealised), then the rule computing the fewest σ among those within 3% of the
  fewest rows. A first version chose by a modelled cost (clusters at their measured read cost + σ at `sig_us`); it
  picked f 1.0 for text, and the timing (`item4lean_item4-laion-pcby-n-s0`) showed that rule 13% slower there (28% more
  rows for half the σ): the model undercounts what a row costs (levels and stored vectors), so it only reports now.
- Harness: arms take one-price settings (`%kappa=16,m=8,f=1.0`), the worker applies them before each call.
- LAION 1M, seed 0, three arms (`lean_item4-laion-pcby-n-s0.log`): see RESULTS "Follow-ups".
- LAION 1M seed 0, three arms (`lean_*.log`, timing `item4lean_item4-laion-pcby-n-s0`): image 0.9 op16 1.11, op8 1.02;
  text 0.9 op16 0.85, op8 0.97 (one seed, noisy; the three-seed runs below supersede it).

### Three seeds (`seeds.sh`, `chain_f.sh`) and 4.82M (`run5m.sh`)
- One data set at a time; per seed: build (seed 0 re-encoded from its kept fit), `Xs.npy` dropped, `lw.py counts`
  (three arms: today, op16, op8), on seed 0 `calib.py` and `tau_share.py`, `lw.py time`, the index deleted. 9 runs,
  all complete (5 passes kept; 0 to 5 discarded). Table: `out/seeds_table.md` (`seeds_table.py`).
- 4.82M: fit files copied from `laion5m_g37_s0` (not modified), Xs.npy from the corpus (b10.py xs, 4.9 GB, then
  dropped by b10.py encode), encode 272 s. Kept: `/home/user/liminal-data/idx/item4-laion5m_g37_s0` (6.46 GB). The
  peak during the encode was about 11.4 GB of mine (Xs + index), above the 6 GB guideline, for about 10 minutes.
- Observed: the calibration's rows-first choice took f 1.3 for LAION text at 0.95 (284 σ); at 4.82M the γ-tied width
  is wider than today's ψ at the same recall (text 0.9: 5.4 against 4.84), more stored vectors read, and the time
  gain shrinks to 1.00 there.

## 2026-11-27: the level width per index, the cost-based rule choice

- `Adaptive::calibrate` (with example queries): today's reader's ψ reaching each target on the queries (`today_psi`:
  steps of 0.5 from the previous target's ψ, then 5 bisection steps), and the width line `OnePrice::width` fitted
  through (idealised γ, that ψ) over the targets; the γ refinement runs with it. A first version started each search
  at the previous ψ − 1 and went down to 0 on the test fixture (ψ 1, 0, 0); the targets are now sorted and each
  search starts at the one before.
- The (κ, m, f) pick is by modelled cost again, with a per-row cost halfway between the direct read's and the index
  path's (about 0.04 µs on LAION against the 0.03 the 1M timing implies) plus the index path's fixed cost a cluster and
  σ at `sig_us`. The rows-within-3% rule it replaces took f 1.3 for text at 0.95.
- The owner's steer: fit the width only when example queries are given; otherwise a default that holds everywhere.
  `width_default.py` over the seed runs and 4.82M (84 points of today's ψ against the stop's γ at equal recall):
  refitted line ψ = 1.99 γ − 1.59 (rms 0.37 in ψ, −0.77 to +0.80); a fixed ψ (median 4.88) rms 1.29 and cannot
  reach 0.99 on LAION; the 1M line 2γ − 1.3 is 0.34 too wide on average. Default now 2γ − 1.6.
  `calibrate_corpus` (no example queries) keeps the default width.
- The worker now merges an arm's one-price settings onto the index's settings at open (before, an arm's settings were
  applied over the previous arm's; harmless so far, every arm gave the same keys).
- The container restarted mid-way; the half-run chain (`chain_w3b.sh`, still waiting for the build lock) was stopped for
  the steer and rerun with three arms a kind: today, the stop with the fitted width (`fit`), and with the default
  (`dflt`), both at the rule the calibration chose for 0.95.
- The owner's decision (later the same day) replaced the default-width question: the stop runs only by a stored
  calibration from ≥ `MIN_QUERIES` example queries, else today's stop (flag `fallback`). `mincount.py` on LAION 4.82M
  (with the 26 Nov build, before this change) set the minimum at 500. The corpus-row calibration was removed;
  `opts::ONE_PRICE_STOP` became `ONE_PRICE_OFF` (same bit), for the harness only; `lw.py` arms select a stored
  calibration with `%cal=NAME`, and the worker counts fallbacks.
- Round 1 (`*_r1` files) ran with rules chosen target by target, and on 4.82M also a calibration with the 1M width
  line. Glove then mixed κ 1 / 4 / 16 across targets (γ 3.92 / 3.73 / 3.63, falling), so a γ sweep crossed rules; the
  calibration now keeps one rule for all targets (least summed relative cost), and round 2 re-ran all four sets
  (`chain_w3b.sh`; 4.82M re-encoded from Xs.npy made again from the corpus, then deleted at the end).
