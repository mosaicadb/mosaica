# Cluster-law gate: notebook

In order of doing. Wall-clock times are on the shared VM, one pinned core (`taskset -c 0`, one BLAS thread).
Everything counted here is an **idealised reader** (exact scores, exact μ_c and σ_c(q) from every row of a cluster,
exact per-pair statistics of every re-standardisation), not the library's reader.

## 25 November 2026

**Read.** `theory/README.md`; `00-notation.md` §0.7; `06-approximate.md` §6.1–§6.3, §6.8–§6.9, §6.14–§6.15;
`08-ruled-out.md` §8.3; proposals 06 (Direction 1), 03 (D1), 01 (Direction 3); gate A's `RESULTS.md`, `NOTEBOOK.md`,
`common.py`, `accum.py`, `analyse.py` (copied here as `common.py` (extended), `gateA_accum.py`, `gateA_analyse.py`).
The harness has no `READY` file and no `model.json`.

Two things in the notes fix what a better law can do before anything is run:

- Proposition 6.3.2: under M3 (one shape Γ̄ for every cluster, shifted by μ_c and scaled by σ_c) the row-cost order is
  the ζ-order *for every shape*; a common heavier tail changes the order only through the plug-in τ*. So a better law
  can move the order only if the shape differs between clusters (proposal 06's a_c), and a stored per-cluster
  correction can carry only the cluster-level part of that difference.
- §8.3 / A2.4: the within-cluster tail is near exponential (decay 1.97 to 2.77 between 3 and 6 spreads against 4.7
  for the normal), and the stop on expected misses was dropped because its tail was estimated per query from the
  rows read (off by 2 to 4 times at the decision, one shape for all queries over-predicting by 2.2 to 2.5, the first
  clusters over-predicting the rest by 1.7 to 3.1, and the stop selecting its own low estimates).

**Bars, quoted before running** (verbatim):

- 06 §1.7 test 1 (Conjecture 1.3): "For each candidate scale, standardise each row's score by loc_i and ν_i·ς_c(q)
  and repeat A2.4's table. *Bar*: a mean decay rate of at least 3.5 between 3 and 6 on LAION text and yahoo for a
  scale available before the row's code is read. Below 2.8 for every candidate, Conjecture 1.3 is dead."
- 06 §1.7 test 2: "For each true neighbour outside the query's first cluster, its quantile by scale within its
  cluster. *Bar*: a median in the top fifth. A median below the 60th percentile kills the row-level use."
- 06 §1.7 test 3: "The order μ_c + ψ·a_c·σ_c with exact σ_c against μ_c + ψσ_c, and replay B with the statistical
  key range. *Bars*: 1.2 times fewer rows at recall 0.9 to 0.95 on LAION text on the 1,000-query sets; 30% of
  first-level rows removed at a cost of 0.5 points of recall."
- 03 D1 §8 item 1: "**Bar: at least 50% of the true top 10 outside the home cluster lie in the outer quartile of their
  cluster** (chance 25%) … Below 35% for both kinds, D1 is dead." (Its statistic is the outer quartile of ‖r_⊥‖,
  which for unit rows is √(1 − â²), i.e. the lowest-key quartile.)
- 03 D1 §8 item 2: "rows entering the first level under the row rule against whole clusters, each dial tuned to the
  same mean recall, 1,000 queries per kind. **Bar: 25% fewer rows at recall 0.9 and 0.95, on each of 3 builds.**"
  The recorded null it cites: key ranges as sub-clusters (sixteen equal-count shells) at 0.97 to 1.13 of the
  library's time on glove, yahoo and LAION text (`research/visit-order/subclusters.md`, layout (b)).
- 01 §3.7: "(a) Compute s per cluster on the 200k sample; *bar* s ≥ 0.06 (median). (b) The share of true neighbours
  outside the query's first cluster that lie in the top quarter of their cluster by υ; *bar* at least 0.5 (0.25 is no
  information). (c) A replay with 8 shells against whole clusters on 1,000 queries; *bar* 1.2 times fewer rows at
  recall 0.9 and 0.95, which paired counts on 1,000 queries resolve." (s is the spread of ln υ within a cluster,
  υ(x) = √(rᵀΣ_Q r).) The coordinator's bar for partial reads: 1.2 times fewer rows at recall 0.95 on three seeds.

**Design decisions.**

- Data: gate A's partitions, query sets and per-(query, cluster) μ_c and σ_c (`work/gateA/<name>/acc_*.npz`, read
  only; recomputed here and checked against them). Training sets as gate A: glove `qtrain_item[:1000]`, LAION
  `qtrain_text[:1000]`; yahoo and LAION images have none, so 1,000 corpus rows serve as queries (gate A's
  `sample_nn.npz`), each excluded from its own answers and, here, from its own cluster's scores (its self score is
  replaced by the cluster mean of the others before anything is computed).
- `pass.py` scores every row of every cluster against all queries of a dataset (test and training) and keeps, per
  variant of the per-row standardisation (gauss, key, res, qmetric, p16; definitions in its header), the pooled
  histogram of z by query set and by the cluster's static rank (μ + 3σ; strata 1, 2–3, 4–10, 11–30, 31–100, 101+),
  per-pair tail counts at z ≥ 2…6, the pair's mean and spread of each re-standardised variable, each cluster's 10 best
  scores (for a running k-th best), 8 key-shell means and spreads, and every true neighbour's z and row gap.
- What a reader could know without the row's code: the key â (stored and sorted), so `key` and `res`
  (‖x − m_c‖² = 1 + ‖m_c‖² − 2x·m_c, nearly a function of â) are free; `qmetric` (υ) needs one stored scalar per row
  computed at build with Σ_Q from training queries, and to be usable as a range the rows sorted by it instead of the
  key; `p16` needs 16 coordinates of the row (upper reference only).

**00:00. `pass.py yahoo 2000 0`** (232 s alone; 9 min for seed 1 while sharing the core). The test-set μ_c and σ_c
agree with gate A's to 6e-8 and 1.5e-7; the training pseudo-queries differ by up to 2e-3 in σ_c because their own row
is now removed from their cluster (intended). The chain of the remaining 2,000-row passes runs in the background
(`chain_pass.sh`).

**First look, yahoo seed 0** (`shape.py`, `orders.py`, `stops.py`, `partial.py`):

- The pooled law of z is heavy-tailed everywhere, also in clusters ranked beyond 100: decay between 3 and 6 spreads
  1.88 (best ten clusters), 1.99 (ranks 11–100), 1.88 (101+), as A2.4 recorded (1.96–1.98). P(z ≥ 5) is 230 to 350
  times the normal's.
- Re-standardising by any per-row scale changes nothing: key 2.02, residual norm 2.08, υ 1.99, and even the upper
  reference with 16 coordinates of the row (p16) 1.75. Conjecture 1.3's bar is 3.5, its death line 2.8. So on yahoo the
  tail is not a scale mixture over rows.
- Neighbours outside the first cluster: 28% in the outer key quartile (03's bar 50%, dead below 35%); median scale
  quantile 0.54 (06's kill line 0.6). But the stragglers (clusters ranked 11+, 6% of answers) are 53% in the outer
  key quartile, median 0.77.
- Between clusters the tail differs (sd of ln P(z ≥ 4) about 0.22 beyond Poisson noise) and a per-cluster scale on one
  shape explains 79% of that at z = 4 and 53% at z = 5; but between clusters is only 6% to 8% of the variance of a
  pair's tail count. The tail is mostly a property of the (query, cluster) pair.
- Order: every law within 0.98 to 1.02 of the normal-law order. Stop: the normal-law stop reads what a fixed count
  reads; laws with the heavy common tail read 1.4 to 1.5 times more at 0.9 and 0.95; the common law over-predicts the
  rows above t̂ in unread clusters 2 to 4 times (the selection that §8.3 / A2.5 recorded).
- Bugs on the way: the laws' per-column evaluation (`cols=`) broadcast wrongly for the mixture and non-parametric laws
  (crash in `stops.py`, fixed; `orders.py` does not use it, so its first output stands); the θ grid stopped at 1e-4,
  too high for the normal law to reach recall 0.99 (widened to 1e-9); replay B's interpolation to "−0.5 points" fell
  off the γ grid (now reports the best grid point within 0.5 points, and what γ = 5 removes and costs).
- Added `tailsrc.py` (seed 0): z standardised within 8 key shells, within gate A's 16 k-means sub-cells, after the
  top-64 principal directions as location, and with each query's 100 nearest rows removed, to locate the tail if it is
  not radial. Added a perfect-law stop (`oracle_pairs`: the realised rows above t̂ in unread clusters) as the ceiling for
  any stop of this form.

**00:25. Where the yahoo tail is not** (`tailsrc.py yahoo 2000`, seed 0, test queries; decay of ln P between 3 and 6
spreads, strata best 10 / 11–100 / 101+):

| standardised within | 1–10 | 11–100 | 101+ |
|---|---|---|---|
| the cluster (gauss) | 1.88 | 1.99 | 1.88 |
| 8 key shells, each its own mean and spread | 2.00 | 2.23 | 2.19 |
| gate A's 16 k-means sub-cells, each its own | 2.24 | 2.26 | 2.15 |
| after the top-64 principal directions as location | 1.29 | 1.43 | 1.44 |
| the cluster, the query's 100 nearest rows removed | **3.28** | 2.19 | 1.89 |

So in the query's best ten clusters the tail is the query's own neighbourhood (removing its 100 nearest rows takes the
decay from 1.88 to 3.28), while in the clusters that are read late (11+) the tail is as heavy as ever and is not
removed by a radial scale, by contiguous key ranges, by directional sub-cells or by a 64-dimensional location. Its
weight is outside the cluster's principal subspace (the remainder after 64 directions is heavier-tailed still).
Added to `tailsrc.py`: per-row counts of the queries that put a row at z ≥ 3 and z ≥ 4 (a learned per-row propensity
when counted over training queries), to test whether the far tail is carried by a stable set of rows.

Other things on the way: `stops.py` gained the per-ζ calibration of each law over unread clusters after 5, 10, 20 and
40 clusters (`out/zcal_*.csv`), and the built stop in idealised form (`built_psi`: every unread cluster priced, stop
when no unread μ_c + ψσ_c reaches t̂, ψ swept). `partial.py` gained `whole_inorder[normal]`, the whole-cluster
counterpart of the law-driven in-order key range (first m clusters, each read whole iff ζ_c(t̂) ≤ γ), so that the
partial-read gain is not confused with the per-query selection that a statistical threshold also makes.

**00:50. The stop, yahoo seeds 0 to 2.** The per-ζ calibration (`zcal`, seed 1) explains the first look: over the
clusters still unread after 5 to 40 clusters, the realised rows above t̂ are 3.5 times the normal law's prediction at
ζ = 3–4, 15 times at 4–5, 290 times at 5–6 and 10⁴ times at 6–8; and 0.2 to 0.34 of the heavy common law's at every
ζ from 3 to 8 (that law is fitted on all pairs ranked ≤ 100, which include the clusters holding the query's own
neighbourhood). So the common law has the right ζ-shape and a level about three times high for the clusters a stop
is deciding about. Added `stopfit`: a law fitted on the training queries to exactly that situation (rows above t̂ per
row of the clusters still unread, by ζ_c(t̂), over the steps of the stop). On seed 2 it reads 16.7k / 35.2k / 101k
rows at 0.9 / 0.95 / 0.99 against the normal law's 12.9k / 25.8k / 81.6k and the fixed count's 13.2k / 26.2k / 93.5k.
A better-calibrated law makes this stop worse. The idealised built stop (`built_psi`) is the best law-free
cluster-level stop: 12.4k / 24.6k / 77.8k.

Also seen: the whole-cluster one-price rule of Theorem 6.2.4 with the normal law and the plug-in τ̂ (read every cluster
with ζ_c(τ̂) ≤ γ, γ one value for all queries; `partial.py`'s `whole_global[normal]`) reads 10.6k / 20.4k / 63.7k: a
static per-query cluster count, decided before any row is read, that beats every running-threshold stop here by 1.2
to 1.3 times. Since a common shape leaves that rule unchanged except through τ̂ (the cut is ζ_c ≤ γ for every query
whatever the shape), only per-cluster laws can change it; `orders.py` now also writes the one-price rule for every law
(`oneprice:<law>`). Rerun for yahoo (`rerun_yahoo.sh`).

**01:15. Container restart.** Every process died (the chains `chain_pass.sh`, `chain_analyse.sh`, `chain_sizes.sh`,
`rerun_yahoo.sh`, and an `orders.py glove` in flight). Survived and checked whole: the yahoo passes (3 seeds), glove
passes (seeds 0 and 1), every CSV under `out/`. Lost: nothing finished; glove seed 2's pass, the LAION passes and the
other sizes had not started. Coordinator's new order: shape and tail source on yahoo and LAION first; then the stop
and partial reads; then order, dependence, glove. Disk is tight: `pass.py` now writes compressed npz. The other cluster
sizes are dropped unless time remains. New chain: `chain_after_restart.sh` (log `work/cluster-law/chain_after.log`).
`shape.py` rerun on yahoo seeds 0–2 together (the seed-0-only CSVs removed so tables do not double count); M1 and M2
for yahoo written into RESULTS.md.

**01:43–01:55. LAION seed 0** (pass 23 min on the core alone, compressed 355 MB). `shape.py`, `tailsrc.py`, `prop.py`.
The surprise: on LAION images the not-first neighbours sit in the *inner* key quartile (39% inner, 13% outer), and
re-standardising by the key's radial scale makes the image tail heavier (2.14 against 2.45). LAION text's best
candidate reaches 2.61 (2.79 beyond rank 100): Conjecture 1.3 dead on both sets its bar names. With the query's 100
nearest rows removed, nothing is left beyond 5 spreads in the image queries' best ten clusters. The per-row
propensity is stable on LAION (top 10% of rows hold 66% / 50% of the test z ≥ 3 events) but its partial reader never
reaches 0.95 (the propensity is zero for 70% of image rows and the answers are not among the hubs). M1 and M2 for LAION
seed 0 written into RESULTS.md.

**02:15–02:36.** LAION seeds 1–2 passes done (22 and 18 min); `shape.py` over LAION's three seeds; M1 and M2 updated
to three seeds. A bug found in LAION's first stop run: three clusters of fewer than 16 rows (one of 2 rows) gave empty
scale bins (NaN) in the mixture laws, so `mix_*` stopped at the first cluster; `laws.Law` now fills an empty bin with
the cluster's mean bin, the bad output kept aside (`work/cluster-law/stops_laion_pc2000_s0_nanmix.csv`) and LAION
seed 0's stops rerun. Yahoo and glove have no cluster under 467 rows (unaffected). M3b, M4 and M3c written into
RESULTS.md from yahoo (3 seeds) and LAION and glove seed 0; LAION seeds 1–2 follow.

**02:40–02:46.** LAION seeds 1–2 stops and partial reads done; RESULTS updated to three seeds. The harness is now
`READY` (model fitted on LAION only): `timings.py` converts LAION counts into time over this gate's fixed-count reader
at 2,000 rows [model]; Timings section written. yahoo's stops (seeds 0, 1) and partial reads (0–2) rerun with the final
code (stopfit, built_psi, whole_inorder). Next in the chain: the order (orders.py) on LAION, then glove.

**03:00–04:20.** The order on LAION (13 min a seed) and yahoo seed 2; glove seed 2's pass, `tailsrc.py glove`,
glove's stops, partial reads and orders (seeds 0–2); `shape.py glove`. RESULTS updated per measurement as each landed.

**A bug in `tables.py`, found at 04:15**: it wrote `out/orders_all.csv` and `out/partial_all.csv` and then, on the next
run, read them back through its own `orders_*` / `partial_*` globs, so every later table averaged in stale copies of
earlier runs (glove's order still showed its 01:09 seed-0 run; LAION's partial gains were pulled towards seed 0's first
run). Fixed (the globs skip `*_all.csv`), both files regenerated, and every M3a, M3c and timing figure in RESULTS.md
re-copied from the corrected tables; the changes were at most 0.05 in a ratio, no verdict moved. The stop tables
(`stops_*`) were never affected.

**Variants tried, all reported in RESULTS.md (none tuned on test queries):** order laws normal, common, mix_key,
mix_key_emp, mix_qmetric, mix_qmetric_emp, scale_fit, nonpar_fit, μ + ψσ, μ + ψ·a_c·σ (key, υ), each with κ ∈ {1, 4,
16} chosen on training; the same laws as one-price rules; stop laws the same plus stopfit, built_psi and the perfect-law
reference, θ swept and also chosen on training; partial readers outer_f (key, υ; 6 × 10 grid), shells8 (υ, key; ψ
grid), law_inorder (key, υ, p16; 12 γ × R ∈ {0, 1}), law_global (key, υ, p16), keyshell_exact (reference),
outer_f by a learned propensity (`prop.py`), replay B. **Not done:** the other cluster sizes (1,000, 4,000, 8,000 rows)
were dropped after the restart to keep the coordinator's order; a dispersion-aware stop that varies by query.
**Limits to keep in mind:** the γ grid of the law-driven key range stops at 5, so "not reached" means the widest
range tried still drops too many answers; for in-order partial readers `clusters_read` is the number scanned in order,
an upper bound; p16 readers (16 coordinates of every row known) are references only and their row counts exclude that
cost.
