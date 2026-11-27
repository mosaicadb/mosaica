# Item 4, first step: the one-price stop replayed with the library's σ, and the cheap τ̂

**Every count here is of an idealised reader on the library's own partition, with the library's μ and σ deciding the
cut** [measured, idealised reader with library σ]: whole clusters read, exact scores inside them, mean recall@10 over
1,000 test queries against exact truth, one build seed (fit seed 1000). The library's μ_c and σ_c(q) come from the
library itself (`Index.centre_stats`: int8 centres; 16 stored directions and a rest), exported per query. Nothing is
timed except the τ̂ solve in numpy (an indication only). Scripts and what was run: `NOTEBOOK.md`; all tables:
`out/tables.md`.

Training queries (κ, ψ and, where carried, γ): glove `qtrain_item[:1000]`; LAION text `qtrain_text[:1000]`; yahoo and
LAION image 1,000 corpus rows, each excluded from its own answers (`train_sample.py`).

## Risk 1: the library's σ keeps the cut's saving

Rows of the one-price cut over today's fixed cluster count (μ + ψσ order, ψ from training), at equal mean recall on
test, κ from training. "Own baselines": each arm's cut over the same arm's fixed count (the library's cut against the
library's fixed count, which is what the library would see); "exact baseline": the library's cut over the exact-σ
fixed count. Saving ratio = (1 − library ratio) / (1 − exact ratio). Bar: ≥ 2/3 at 0.95.

| query set (index) | exact σ: cut / fixed, 0.9 / 0.95 / 0.99 | library σ: cut / fixed | saving ratio at 0.95, own baselines | at 0.95, exact baseline | bar (own) |
|---|---|---|---|---|---|
| yahoo (2,000 rows) | 0.77 / 0.72 / 0.64 | 0.74 / 0.72 / 0.71 | **1.01** | 0.88 | met |
| yahoo (by-n, 1,000) | 0.79 / 0.72 / 0.63 | 0.81 / 0.75 / 0.65 | **0.91** | 0.76 | met |
| LAION image (2,000) | 0.76 / 0.68 / 0.60 | 0.76 / 0.71 / 0.62 | **0.92** | 0.75 | met |
| LAION image (by-n, 1,000) | 0.77 / 0.72 / 0.55 | 0.76 / 0.75 / 0.67 | **0.91** | 0.73 | met |
| LAION text (2,000) | 0.83 / 0.82 / 0.81 | 0.85 / 0.82 / 0.89 | **0.99** | 0.63 | met (own); not on exact baseline |
| LAION text (by-n, 1,000) | 0.81 / 0.77 / 0.77 | 0.81 / 0.79 / 0.84 | **0.89** | 0.59 | met (own); not on exact baseline |
| glove (2,000) | 0.71 / 0.64 / 0.59 | 0.71 / 0.62 / 0.59 | **1.06** | 0.98 | met |
| glove (by-n, 1,087) | 0.69 / 0.62 / 0.55 | 0.71 / 0.61 / 0.57 | **1.03** | 0.99 | met |

**The bar is met on every query set at 0.95**: the library's cut keeps 0.89 to 1.06 of the exact cut's saving over
its own fixed count. Two qualifications:

1. **The library's σ costs both readers about the same 5 to 11%.** Its fixed count reads 1.03 to 1.09 times the exact
   fixed count's rows at 0.95 (yahoo 1.05, LAION image 1.07, text 1.08 to 1.09, glove 1.03 to 1.04; up to 1.11 at
   0.99), and its cut 1.01 to 1.13 times the exact cut's. Measured against the exact fixed count, the library's cut keeps 0.73 to 0.99
   of the saving, except LAION text (0.63 at 2,000 rows, 0.59 at 1,000). So the one-price cut is worth building
   on today's σ (it saves 0.18 to 0.39 of the library's own rows at 0.95), and a better σ would be worth about as
   much again on text, separately.
2. **At 0.99 the library's σ loses more of the saving**: own-baseline ratios 0.80 (yahoo 2,000), 0.75 (image by-n),
   0.60 / 0.70 (text), 0.93 to 1.0 elsewhere. The mixed arms place it mostly in σ, not μ (`out/tables.md`: exact μ
   with the library's σ reads about what the library arm reads; library μ with exact σ about what the exact arm reads).

Why, from the exported statistics (test queries, each query's 30 clusters of largest exact μ + 3σ): the library's μ is
the cluster mean's score to within ±0.03σ (±0.07σ on text, p10 to p90); its σ is low by 6 to 10% on yahoo and images
(median 0.91 and 0.94, p10 0.85 to 0.87) and high on text (median 1.03 to 1.04, p90 1.22 to 1.24): text queries carry
much of their weight outside a cluster's 16 directions, where the isotropic rest is a poor stand-in. glove (100
dimensions) is within ±3%.

**Cross-check against the gate** (exact arm over the gate's own baseline order, 2,000 rows, at 0.95; gate's published
seed means in brackets): yahoo 0.72 (0.73), LAION image 0.68 (0.69), text 0.82 (0.81), glove 0.65 (0.64); every recall
within 0.02. The replay reproduces the gate on the library's partition.

**Without σ** (σ replaced by each cluster's mean σ over training queries; library μ): 0.68 (glove), 0.81 (image),
0.93 (yahoo) and 1.45 (text) of the library's fixed count at 0.95. The library's σ is what makes the cut pay on
yahoo, images and above all text.

**Carrying the dial.** With κ and γ both chosen on training queries and carried to test, the library arm delivers
0.895 to 0.910 for a target of 0.9, 0.946 to 0.957 for 0.95 and 0.989 to 0.992 for 0.99 on every query set (|Δ| ≤
0.010), with text set from `qtrain_text` (risk 3 not re-tested with corpus rows here). κ = 16 is chosen almost
everywhere.

## Risk 2: τ̂

Checked on every test query, library μ and σ, κ ∈ {1, 4, 16}, all six indexes (`tau_cheap.py`, `out/tau_*.csv`):

| solve | max abs error against the 36-step bisection | tail evaluations a query (mean; max) against 36 K |
|---|---|---|
| Newton over all K, from the k-th best μ + 4σ, to a step < 1e-7 | < 4e-9 (all queries within 1e-4) | 3.8 to 4.0 iterations: 1,366 to 4,292 (max 8 iterations) of 12,204 to 39,204 |
| same, 4 iterations at most | 0.18 (99.5% within 1e-4) | – |
| sum over clusters with μ + 6σ ≥ τ (grown until none is missing), Newton | < 4e-7 (all within 1e-4) | 310 (yahoo 2,000) to 3,890 (glove by-n); LAION 900 / 1,430 (mean) |
| **the handover's restriction**: top 32 / 64 / 128 clusters by μ + 4σ | **fails**: 2e-4 to 3.6e-2 (top 32: 12 to 87% of queries within 1e-4) | 4 × M |

- **The handover's premise that the clusters outside the top μ + 4σ contribute nothing does not hold**: at τ̂ the best
  clusters sit at z ≈ 3.5 to 4.5 and hundreds of others at z 4 to 6 add 10 to 30% of κk between them. A sound
  restriction keeps every cluster within 6σ of τ̂ (a comparison per cluster, then tail evaluations only on those), and
  saves 9 to 39 times the bisection's tail evaluations, least on glove, where most clusters are within 6σ.
- **But the cut does not need the full τ̂.** Using the top-32 or top-64 τ̂ as the rule itself, with γ calibrated on
  training queries under the same rule, reads 0.94 to 1.04 of the full τ̂'s rows at every recall on every set
  (top 64: 0.98 to 1.03; the extremes on glove at 0.99 and LAION text). So the cheapest form (128 to 256 tail evaluations) is a different but equally good rule, not
  an approximation; whichever is built must be the one the calibration uses.
- Time in numpy, one query at a time (overhead-dominated, an indication only): bisection 1.8 to 3.8 ms, Newton over
  all K 0.2 to 0.5 ms, top-64 0.11 to 0.19 ms. Rust is to be measured.

## What this does not cover

One build seed; idealised reader (no level pruning inside a cluster, risk 5); no filters or k ≠ 10 (risk 4); text's
dial was set with text queries only. The library's own fixed count is the idealised reader's in μ + ψσ order, not the
library's streaming stop.

## Library build (26 November)

**What was built** (`crates/liminal/src/v2/oneprice.rs`, `Adaptive::knn_oneprice`, behind `opts::ONE_PRICE_STOP`;
approximate k-NN without a visible set only, filtered queries keep today's stop; k ≠ 10 runs the same rule, untested):
per query, before any row is read, the 16 clusters of largest μ + 4·rad·s (rad·s: the stream's cheap spread) get
their σ and give τ̂ (Newton, κ k rows above it, κ = 16); every other cluster with μ + γ·1.15·ρ·rad·s ≥ τ̂ (ρ: σ / rad·s
over the 16, per query) gets its σ; every cluster so priced with ζ = (τ̂ − μ)/σ ≤ γ is read, in increasing ζ, with no
stop. The dial γ is the query's psi argument. The index path's level widths follow the dial, at today's ψ for the same
recall (ψ = 2γ − 1.3). The σ bounds √(low)|q| ≤ σ ≤ √(top)|q| the handover suggested decide nothing (σ/σ_hi has a median of 0.19
to 0.55; 85 to 100% of clusters stay ambiguous), so a cheap stand-in screens instead (NOTEBOOK, `design_screen.py`:
1.0 to 1.1 times the full rule's rows offline).

**Time over today's reader** [measured, library, one build seed, default cluster size; `lw.py time`, 5 passes kept,
interleaved, core 3, calibration tolerance 20%, today's reader swept over ψ and the stop over γ on one opened index;
interpolated to mean recall@10 over 1,000 test queries; per-pass range in brackets]:

| query set | 0.9 | 0.95 | 0.99 | rows read over today's (0.9 / 0.95 / 0.99) |
|---|---|---|---|---|
| glove (1,089 clusters) | 0.95 [0.92–0.97] | 0.89 [0.85–0.92] | 0.66 [0.61–0.67] | 0.85 / 0.79 / 0.59 |
| yahoo (677) | 0.89 [0.77–0.97] | 0.87 [0.69–1.09] | 0.85 [0.77–0.95] | 0.86 / 0.77 / 0.74 |
| LAION image (999) | 1.03 [0.89–1.14] | 0.94 [0.91–0.98] | 0.69 [0.64–0.77] | 0.79 / 0.74 / 0.50 |
| LAION text (999) | 0.94 [0.84–1.03] | 0.85 [0.83–0.88] | 0.59 [0.58–0.59] | 0.69 / 0.63 / 0.45 |

Clusters opened fall like rows (0.71 to 0.86 at 0.9, 0.65 to 0.79 at 0.95, 0.47 to 0.75 at 0.99). The machine was
noisy (calibration probes spread up to 100% within a pass; 1 to 5 passes discarded per run): the yahoo ranges are wide.
The rows saved at 0.9 and 0.95 are about the replay's (0.7 to 0.85), but only part of them shows in time: the plan
(σ's, τ̂, screen) costs, and at 0.9 the clusters dropped are the cheap last ones. At 0.99 the gain is larger than in
the replay because today's streaming stop reads far more than the idealised fixed count there.

**σ computed per query** (today's reader / one-price stop, at 0.9 / 0.95 / 0.99): glove 38 / 77 / 291 against 89 /
170 / 412; yahoo 15 / 25 / 74 against 19 / 34 / 200; LAION image 15 / 23 / 117 against 18 / 27 / 132; text 35 / 72 /
361 against 60 / 137 / 480. Today's reader prices about the clusters it reads plus its window of 8; the stop prices
the 16 for τ̂ plus what its screen admits, 1.2 to 2.7 times as many.

**τ̂ solve** [measured, cycle counters, 300 test queries at the calibrated dial; `tau_share.py`]: 0.6 / 0.4 / 0.1%
of the query (glove), 1.3 / 1.0 / 0.3% (yahoo), 1.1 / 1.1 / 0.4% (LAION image), 0.6 / 0.3 / 0.1% (text), at 0.9 /
0.95 / 0.99: **under 2% everywhere** (about 4 to 5 Newton steps over 16 clusters). The whole plan (centre scores, σ's,
τ̂, screen, sort) is 6 to 9% of the query on glove, 13 to 18% on yahoo and 12 to 22% on LAION. The centre scores are in
that share, and today's reader pays them too.

**Calibration** (`Index.calibrate_one_price`: the reader's own rule, idealised count over κ ∈ {1, 4, 16}, then γ raised
until the reader itself delivers the target on the training queries; κ = 16 chosen everywhere). Delivered on test
[measured]:

| query set (training queries) | target 0.9 | 0.95 | 0.99 |
|---|---|---|---|
| glove (qtrain_item) | 0.907 | 0.950 | 0.991 |
| yahoo (1,000 corpus rows) | 0.899 | 0.949 | 0.990 |
| LAION image (1,000 corpus rows) | 0.890 | 0.940 | 0.988 |
| LAION text (qtrain_text) | 0.902 | 0.952 | 0.990 |
| LAION text, corpus-row default | 0.796 | 0.893 | 0.978 |

With training queries of the served kind, delivered is −0.001 to +0.007 off the target. LAION image falls 0.010 short because its
training queries are corpus rows (easier than held-out images). Text calibrated on corpus rows misses by 0.10 at
0.9, which is risk 3: the default is stored with a warning, and text needs its own sample.

**Checks.** `cargo test --release` on the final source: 140 passed, 0 failed (17 ignored). The stop's 7 tests are among them (τ̂ against the 36-step bisection to 1e-4 on 400 random sets; the read set is exactly
the cut in ζ order; a larger γ reads a superset; γ above every ζ with certified widths answers exactly; the
calibration delivers on its own queries). Exact modes (`lw.py exact`, glove, the stop's bit on against off): knn10,
thr10 and thr100 identical on 200/200 queries, time 1.005 / 0.988 / 0.991.

**Without coupling the width to the dial** (first build, ψ_w fixed at 4.5; `_w45` files): LAION image cannot pass
recall 0.976 and text 0.989, whatever γ. At 0.9 / 0.95 it timed 1.02 / 0.99 (image), 0.91 / 0.74 (text), 1.01 / 0.89
(glove), 0.88 / 0.83 (yahoo).

**Recommendation.** Adopt the stop for unfiltered approximate k-NN, with the calibration API, and keep today's stop
behind it until two things are done. (1) Price fewer σ: the screen prices 1.2 to 2.7 times today's σ's, and the plan
is up to a fifth of an image query. A better cheap spread (the replay found the stand-in off by 6 to 17% within a
query) would let the stop keep the rows it saves at 0.9, where image breaks even. (2) Time it on ≥ 3 build seeds on a
quiet machine. The gain is clear at 0.99 (0.59 to 0.85) and at 0.95 (0.85 to 0.94), and absent at 0.9 on LAION image.

## Follow-ups (26 November, afternoon): fewer σ, three seeds, LAION 4.82M

Build: the merged tree (1eee1f0: items 2, 3 and 5), this worktree's CLI and pyliminal through `heavy`; `cargo test --release`
143 passed, 0 failed on the final source. Every time
below is [measured, library]: `lw.py time`, 5 passes kept, interleaved on one opened index, core 3, calibration
tolerance 20% (0 to 5 passes discarded a run; the machine is shared with the item 6 agent). Each is interpolated to
mean recall@10 over 1,000 test queries, with today's reader swept over ψ and the stop over γ.

### Fewer σ

Offline, no cheap stand-in for σ is good enough to drop the screen's margin (NOTEBOOK: pooled directions, a cluster's
first j directions). So instead of one rule for all, the rule is now part of the dial: the calibration chooses m (the
clusters priced first, 8 or 16) and f (the screen's margin, 1.0 / 1.15 / 1.3) as well as κ and γ, per target. It takes
the rule with the fewest σ among those within 3% of the fewest rows. Two fixed rules were timed against today's
reader (`op16`: m 16, f 1.15, the 25 Nov default; `op8`: m 8, f 1.0, the lean screen):

| LAION 1M, 3 seeds | σ a query, today → op16 → op8 (0.9 / 0.95 / 0.99) | time / today, op16 | op8 |
|---|---|---|---|
| image | 14 → 17 → 9 / 22 → 25 → 16 / 105 → 134 → 82 | 0.99 / 0.96 / 0.78 | **0.92 / 0.94 / 0.72** |
| text | 36 → 61 → 36 / 69 → 139 → 84 / 310 → 488 → 328 | **0.89 / 0.93 / 0.75** | 0.99 / 1.06 / 0.80 |

The lean screen fixes LAION image at 0.9 (0.99 → 0.92): it prices fewer σ than today's reader for the same rows.
On text it reads 1.2 to 1.3 times op16's rows and loses. The calibration picks accordingly. On LAION 1M seed 0 it
chose m 8 for image at every target and m 16 (f 1.15 or 1.3) for text. On 4.82M it chose m 8 / f 1.0 for image at
0.9 / 0.95 and m 16 / f 1.15 for text. One choice is wrong: text at 0.95 on 1M took f 1.3, with 284 σ a query,
because it read the fewest rows. A cost-based choice (rows at about 0.03 µs a row, as op8 against op16 timed on
text, plus σ at `sig_us`) would avoid that. It is not built.

### Three build seeds, default size [measured; `out/seeds_table.md`, timings `item4seed_*`]

Time over today's reader, per seed 0 / 1 / 2, and the mean; rows and clusters over today's at the same recall (means):

| query set | recall | op16 (per seed; mean) | op8 (per seed; mean) | rows / today (op16, op8) | clusters / today |
|---|---|---|---|---|---|
| glove | 0.9 | 0.92 / 0.98 / 0.94; **0.95** | 0.94 / 0.98 / 0.94; 0.96 | 0.84, 0.92 | 0.86, 0.95 |
| glove | 0.95 | 0.86 / 0.89 / 0.88; **0.88** | 0.87 / 0.88 / 0.90; 0.88 | 0.78, 0.83 | 0.79, 0.85 |
| glove | 0.99 | 0.65 / 0.74 / 0.69; **0.69** | 0.67 / 0.76 / 0.70; 0.71 | 0.63, 0.66 | 0.62, 0.66 |
| yahoo | 0.9 | 0.91 / 0.92 / 0.95; **0.93** | 0.95 / 0.91 / 0.94; 0.94 | 0.83, 0.86 | 0.83, 0.86 |
| yahoo | 0.95 | 0.87 / 0.90 / 0.89; 0.89 | 0.85 / 0.91 / 0.89; **0.88** | 0.78, 0.81 | 0.79, 0.81 |
| yahoo | 0.99 | 0.89 / 0.89 / 0.98; 0.92 | 0.88 / 0.86 / 0.95; **0.89** | 0.79, 0.77 | 0.80, 0.77 |
| LAION image | 0.9 | 0.96 / 1.03 / 0.98; 0.99 | 0.91 / 0.96 / 0.91; **0.92** | 0.79, 0.80 | 0.82, 0.81 |
| LAION image | 0.95 | 0.92 / 1.06 / 0.90; 0.96 | 0.88 / 1.04 / 0.90; **0.94** | 0.73, 0.74 | 0.76, 0.75 |
| LAION image | 0.99 | 0.70 / 0.88 / 0.76; 0.78 | 0.64 / 0.79 / 0.73; **0.72** | 0.56, 0.52 | 0.60, 0.54 |
| LAION text | 0.9 | 0.92 / 0.89 / 0.86; **0.89** | 1.03 / 0.99 / 0.95; 0.99 | 0.67, 0.85 | 0.68, 0.87 |
| LAION text | 0.95 | 0.86 / 0.93 / 0.99; **0.93** | 0.97 / 1.04 / 1.19; 1.06 | 0.66, 0.85 | 0.68, 0.88 |
| LAION text | 0.99 | 0.61 / 0.82 / 0.83; **0.75** | 0.66 / 0.85 / 0.89; 0.80 | 0.54, 0.62 | 0.56, 0.64 |

With the better of the two rules per query set (the calibration's choice), the stop takes **0.89 to 0.95** of
today's time at 0.9, **0.88 to 0.94** at 0.95 and **0.69 to 0.89** at 0.99, on every seed except LAION image seed 1
at 0.95 (1.04). Seed-to-seed spread is 2 to 18%, as the leaves study found for anything that changes the partition.
σ computed, today → better rule: glove 38 → 35 / 77 → 71 / 278 → 220; yahoo 15 → 11 / 25 → 21 / 70 → 108; image 14
→ 9 / 22 → 16 / 105 → 82; text 36 → 61 / 69 → 139 / 310 → 488.

**τ̂ solve** (cycle counters, seed 0, at the calibrated rule): 0.08 to 0.8% of a query on LAION 1M, 0.15 to 1.0%
glove and yahoo; the whole plan (centre scores included) 4 to 21%. **Calibration** (seed 0, the chosen rules)
delivers glove 0.906 / 0.953 / 0.991, yahoo 0.899 / 0.948 / 0.989, LAION text 0.902 / 0.950 / 0.990 and image 0.888 /
0.939 / 0.988. Image is about 0.01 short because its training queries are corpus rows; at 4.82M, with held-out image
queries, it is 0.900 / 0.944 / 0.989.

### LAION 4.82M (K 2,196, G 37; `item4-laion5m_g37_s0`, one seed) [measured]

The index is a copy of `laion5m_g37_s0`'s fit (that index was not touched), re-encoded by this build: Xs.npy from the
corpus, then dropped. The index is 6.46 GB and is kept. The dial was calibrated on `qtrain_image` / `qtrain_text`
(1,000 each).

| kind | recall | today ψ | op16: time / today (rows, clusters / today) | op8 |
|---|---|---|---|---|
| image | 0.9 | 4.20 | 0.90 (0.64, 0.68) | **0.86** (0.63, 0.64) |
| image | 0.95 | 4.86 | 0.91 (0.62, 0.66) | **0.89** (0.60, 0.62) |
| image | 0.99 | 6.54 | 0.74 (0.49, 0.53) | **0.64** (0.43, 0.45) |
| text | 0.9 | 4.84 | **1.00** (0.69, 0.73) | 1.12 (0.92, 0.99) |
| text | 0.95 | 5.69 | **0.90** (0.60, 0.64) | 1.08 (0.78, 0.84) |
| text | 0.99 | 7.14 | **0.76** (0.46, 0.49) | 0.92 (0.59, 0.63) |

Calibrated on the training queries, the stop delivers image 0.900 / 0.944 / 0.989 and text 0.900 / 0.949 / 0.993.
The corpus-row default gives text 0.781 / 0.876 / 0.973 (risk 3, again). τ̂ is 0.05 to 0.3% of a query. At 4.82M the
stop reads 0.43 to 0.73 of today's rows, more saving than at 1M, but time gains less at 0.9 on text (1.00). It reads
more stored vectors than today there (8,106 against 6,397): γ is higher at 4.82M (3.37 against 2.97 for text at 0.9),
and the level width tied to it (2γ − 1.3 = 5.4) is wider than today's ψ (4.84). The width line was fitted at 1M and
does not carry to 4.82M. Tying the width to today's ψ at the same recall, rather than to γ, is the next fix.

### Should ONE_PRICE_STOP become the default for unfiltered approximate k-NN?

**Yes, with the calibrated rule, two conditions and one known gap.**
- **Measured gains.** On 1M sets over three seeds it takes 0.89 to 0.95 of today's time at 0.9, 0.88 to 0.94 at
  0.95 and 0.69 to 0.89 at 0.99. At 4.82M it takes 0.86 / 0.89 / 0.64 on image and 1.00 / 0.90 / 0.76 on text.
- **Condition 1: a calibration of the served query kind is stored.** Corpus rows set the dial right for in-distribution
  queries (within about 0.01) but text then delivers 0.78 for a target of 0.9.
- **Condition 2: filtered queries keep today's stop.** They are untested.
- **Known gap: the level-width line does not scale.** It was fitted at 1M and makes text at 4.82M merely break even at
  0.9. Fit it per index, or tie it to today's ψ at the same recall, before relying on large indexes.
- **Smaller fix, not blocking:** a cost-based rule choice would avoid the one bad pick seen (text 0.95 on 1M, f 1.3).

## The stop runs by a stored calibration (27 November)

**Design (the owner's decision).** Approximate k-NN without a visible set runs the one-price stop only where the
index holds a calibration made from at least `MIN_QUERIES` = 500 example queries. Otherwise today's stop answers,
and the query's info says why: `fallback` is "no calibration", "too few queries", "visible set" or "switched off".
- **What a calibration stores** (`Index.calibrate_one_price(queries, truth, name=...)`): per target recall, γ (refined
  until the reader delivers the target on the example queries) and the query count. It also stores one rule (κ, m, f)
  for all targets, chosen by modelled cost summed over the targets, so γ is one dial rising with recall. And it stores
  the level width fitted to the index: today's reader's ψ at each target on the same queries, with a line in γ through
  them. "default" is loaded at every open; an index serving two kinds of queries keeps one each (`use_one_price(name)`).
- **What was removed:** the corpus-row default, and the per-target rule (glove chose κ 1 / 4 / 16, and its γ then fell
  as the target rose).
- **The runtime switch is kept, inverted.** It is now `opts::ONE_PRICE_OFF` (the same bit as `ONE_PRICE_STOP`), and it
  forces today's stop. Only the harness needs it, to time both readers interleaved on one opened index.
- **Tests:** `the_one_price_stop_runs_by_its_calibration` covers no calibration, too few queries, a visible set, the
  switch, and a stored calibration (read back from JSON) being used at its settings.
  `the_one_price_calibration_delivers` covers one rule and γ rising with the target.

**How many example queries** [measured; `mincount.py`; LAION 4.82M; calibrations from N of the 2,000 training queries
of each kind, carried to the 1,000 test queries]. The table gives delivered minus target, mean (worst draw), at 0.9 /
0.95 / 0.99:

| N (draws) | text | image |
|---|---|---|
| 50 (5) | −0.013 (−0.030) / −0.013 (−0.024) / −0.003 (−0.014) | −0.020 (−0.050) / −0.018 (−0.033) / −0.010 (−0.017) |
| 100 (5) | −0.000 (−0.027) / −0.000 (−0.014) / +0.001 (+0.001) | −0.000 (−0.012) / +0.000 (−0.007) / −0.000 (−0.008) |
| 200 (5) | −0.002 (−0.015) / +0.002 (−0.004) / −0.000 (−0.003) | −0.003 (−0.016) / −0.003 (−0.011) / −0.001 (−0.006) |
| 500 (3) | +0.001 (−0.005) / +0.003 (−0.003) / +0.002 (+0.001) | −0.003 (−0.005) / −0.005 (−0.009) / −0.001 (−0.002) |
| 1,000 (2) | +0.002 / −0.001 / +0.002 | −0.005 / −0.007 / +0.001 |

From 500 queries, the worst draw misses by less than 0.01 on both kinds. At 200 it misses by up to 0.016, at 100 by
up to 0.027. Image keeps a bias of about −0.005 even at 1,000, from the training images being a different sample from
the test images. Hence `MIN_QUERIES = 500`.

**Re-check: today's reader against the stop at its stored calibration** [measured, library; one build seed; `lw.py
time`, 5 passes kept, interleaved; example queries: 1,000 of the served kind, except LAION 1M image and yahoo, which
use 1,000 corpus rows]:

| query set | rule κ / m / f; width fitted (today's ψ at 0.9 / 0.95 / 0.99) | time / today, 0.9 / 0.95 / 0.99 [per-pass range] | rows / today | delivered on test |
|---|---|---|---|---|
| LAION 4.82M image | 16 / 8 / 1.0; 1.95γ − 1.71 (4.09 / 4.83 / 6.39) | 0.87 [0.84–0.88] / 0.78 [0.66–0.91] / 0.60 [0.52–0.71] | 0.69 / 0.65 / 0.50 | 0.897 / 0.945 / 0.988 |
| LAION 4.82M text | 16 / 16 / 1.15; 1.68γ − 0.73 (4.83 / 5.62 / 6.95) | 0.92 [0.76–1.06] / 0.86 [0.71–0.99] / 0.60 [0.52–0.73] | 0.72 / 0.62 / 0.47 | 0.900 / 0.948 / 0.993 |
| LAION 1M image | 16 / 8 / 1.0; 2.23γ − 1.93 (3.78 / 4.48 / 6.23) | 0.93 [0.86–1.03] / 0.95 [0.82–1.06] / 0.64 [0.58–0.65] | 0.81 / 0.72 / 0.44 | 0.887 / 0.939 / 0.988 |
| LAION 1M text | 16 / 16 / 1.15; 2.78γ − 3.80 (4.50 / 5.33 / 7.38) | 0.97 [0.80–1.18] / 0.87 [0.86–0.94] / 0.65 [0.61–0.70] | 0.71 / 0.63 / 0.44 | 0.902 / 0.952 / 0.990 |
| glove | 1 / 16 / 1.0; 1.34γ − 1.47 (3.80 / 4.12 / 4.81) | 0.90 [0.82–0.96] / 0.82 [0.76–0.88] / 0.61 [0.59–0.65] | 0.83 / 0.78 / 0.60 | 0.906 / 0.952 / 0.990 |
| yahoo | 16 / 16 / 1.0; 1.71γ − 0.23 (4.72 / 5.67 / 7.59) | 0.94 [0.87–1.09] / 0.93 [0.79–1.01] / 0.84 [0.78–0.90] | 0.84 / 0.80 / 0.74 | 0.899 / 0.948 / 0.989 |

**Reading the table:**
- **Times.** The stop is faster than today's reader at every target, and the 1M wins hold: they match the three-seed
  means of 26 Nov within the per-pass noise.
- **Width.** The width fitted per index replaces the 1M line, and at 4.82M the text gap is closed. A first round
  (`*_r1` files: per-target rules, three arms) timed fitted against the 26 Nov 1M line (2γ − 1.3), each with its own
  calibration. Text: fitted 0.97 / 0.78 / 0.55 against 1.03 / 0.90 / 0.69. Image: 0.93 / 0.83 / 0.65 against
  0.89 / 0.87 / 0.62, the same within noise. At 4.82M the fitted text width at 0.9 is 4.9, where the 1M line gave 5.4.
- **Cost-based rule.** It no longer takes f 1.3 for text at 0.95: 141 σ a query on LAION 1M, against 284 on 26 Nov.
- **σ computed a query** at 0.9 / 0.95 / 0.99: LAION 4.82M image 10 / 18 / 61, text 93 / 225 / 925; LAION 1M image
  9 / 13 / 56, text 61 / 141 / 477; glove 37 / 75 / 230; yahoo 16 / 21 / 86.
- **τ̂ solve:** 0.05 to 1.4% of a query. The whole plan (centre scores included) is 4.6 to 22%.
- **Fallbacks:** none at any calibrated target (every query ran the stop).
- **Checks.** Exact modes on glove are identical (knn10, thr10, thr100: 200/200). Their time was 1.07 / 1.05 / 0.96 in a
  noisy session (4 of 9 passes discarded). The exact query's code path is the same in both arms, and the 26 Nov run gave
  1.03 / 1.00 / 0.99. `cargo test --release`: 143 passed, 0 failed.

**Recommendation.** Turn the one-price stop on through stored calibrations, as built, with the switch kept only as
`ONE_PRICE_OFF` for timing. With a calibration from ≥ 500 example queries of the served kind it took 0.87 to 0.97 of
today's time at 0.9, 0.78 to 0.95 at 0.95 and 0.60 to 0.84 at 0.99 on every set re-checked, delivering its targets
within −0.005 to +0.006 (−0.013 where the example queries were corpus rows, LAION 1M image). Without one, nothing changes.
