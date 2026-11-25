# Handover: what to implement from the less-work track

**Written 25 November 2026, for an implementing agent.** This is the track's recommendation list, in the order to
build. The evidence for each item is in the files named beside it; read the named section before changing code. The
track's results come from two places: gates that count rows and clusters with an idealised reader (whole clusters
read, exact scores; tagged [measured] on counts), and an instrumented copy of the library timed on a shared 4-core VM
(open-cost study). **Absolute times from that machine are not to be trusted; ratios measured interleaved on one pinned
core are.** Nothing in this list has been built in the library yet.

Repository paths below are relative to `theory/program/less-work/` unless they start with `crates/`.

## How to measure every change

- **Time, not just rows.** Report time to mean recall@10 of 0.9, 0.95 and 0.99 (interpolate ψ or the dial between
  bracketing settings), as a ratio to today's reader on the same build, interleaved arms, ≥5 passes, one thread
  pinned to a core. Five passes of 1,000 queries resolve about 5% on a shared machine (open-cost §3).
- **Also report counts**: clusters opened, clusters read directly, groups set up, candidates (rows entering level 0),
  rows per level, stored vectors. A time change with no count change is suspect.
- **Query sets**: LAION 1M (text prompts, out of distribution; image queries, in distribution), glove 1.18M (item
  queries), yahoo 0.68M. Text and image behave differently on almost everything; always report both.
- **Seeds.** Anything that changes the partition (cluster size, k-means variant) needs ≥3 build seeds: seed-to-seed
  spread is 2 to 9% in counts and 8 to 15% in time (leaves study). Changes that keep the partition (reader changes,
  group count on the same fit seed) can be judged on one build.
- **Exact modes.** Any reader change must leave exact k-NN ids and tol = 0 threshold row sets identical, and their
  time within 2%, unless it is switched on for the approximate reader only.

## 1. Cluster size: adopt max(1,000, √N) rows per cluster

*Source*: the leaves study (the owner's other session), `inputs/cluster-size-timings-2026-11-25.md` and
`inputs/cluster-size-2026-11-24.md`. Not the track's own result; carried because it sets the baseline for the rest.

- Today's rule (2,000 rows up to 2M, 4,000 to 8M, 8,000 beyond) is too large for approximate queries at both ends:
  at 0.1M glove 2,000 rows is 1.41 of the best time at recall 0.95; at 9.65M LAION 8,000 rows is 1.15 (text) / 1.56
  (image). The best approximate size grows as about √N.
- Exact and threshold queries prefer ≥3,000 rows and slow sharply below 1,000 (1.10 to 1.43 at 1,000). The floor of
  1,000 is what protects them; the rule costs them at most about 10% where it shrinks clusters.
- Why √N: every query scores all N/n centres while the rows it reads grow with n, so the optimum is n ∝ √N. Item 6
  (a stored level over the centres, with item 5's cheaper opening) relaxes that constraint and is modelled to move the
  approximate optimum to 250–500 rows at 1M; do not tune the floor further until both are built and measured.

## 2. Group rule: fewer groups where the dimension is small

*Source*: `gates/open-cost/RESULTS.md` §4.1 and §4.5. [measured, one seed, same partition per arm]

- Today: G = round(N / (0.5 n²)). For glove (n = 100, padded 128) that is 237 groups for 592 clusters, so nearly
  every cluster opened is also its group's first and pays group set-up (2,800 to 3,100 u, ~20 µs on that machine).
- glove at 2,000 rows: **16 groups 0.76 / 0.71 of today's time at recall 0.9 / 0.95; 64 groups 0.82 / 0.78.** Rows
  past level 1 rise only 6 to 10%.
- LAION 1M (n = 512): the rule's 8 groups are about right. 2 groups: 0.94 to 0.96 on text, 1.00 on image.
  **32 groups: 1.22 to 1.31 (slower).** At 10M the current rule gives LAION 76 groups, which on this evidence would
  cost 20 to 30% unless the rule changes.
- **Proposed form** (needs checking, not measured as a rule): keep at least about 50,000 rows a group, i.e.
  G = max(1, min(round(N / (0.5 n²)), round(N / 50,000))), and consider a cap on G for large N, since what costs time
  is the number of groups a query touches (3 to 5 on LAION 1M). Measure at 10M before fixing the cap.
- Work: a fit parameter (`fit.py`); no reader change. **Do this before item 4**: the cheap open's gain on glove
  depends on it (referee-cheap-open §9).

## 3. Path choice priced in place (`measure_once`)

*Source*: `gates/open-cost/RESULTS.md` §0, §2 (glove rows), §4.4. [measured via counterfactual constants]

- On glove the cost model sends the reader to direct reads when the index path is cheaper. With the cost constants
  `cl_us` and `grp_us` set to zero (so it always takes the index path but still pays every real cost) glove is
  **17 to 27% faster at 1,000 rows and 7 to 13% at 2,000**. LAION is unchanged or slightly worse.
- Two causes, both in `crates/liminal/src/v2/adaptive.rs` `measure_once`: (a) the index path is timed without the
  level width that k-NN reads at (`with_width(psi)` is not set); (b) a group's set-up is charged whole to the first
  cluster that needs it, while on average 2.6 opened clusters share it. Fix: time `cut_row_us` / `cl_us` with the
  width set, and price a group by its expected sharing.
- **Caution**: on LAION 1,000-row text, the 1.4 to 2.1 clusters a query reads directly feed the stop's δ and ρ
  (`visit_z`). Removing them made the reader open 40 to 50% more clusters for the same recall. Either keep some direct
  reads or let `visit_z` take samples from the index path's survivors. (This caution disappears if item 4 replaces
  the stop.)

## 4. Static one-price stop (replaces the fixed-ψ / streaming stop for approximate k-NN)

*Sources*: `../../06-approximate.md` Theorem 6.2.4 (one price for all queries); `gates/cluster-law/RESULTS.md` M3b and
Timings; `gates/hardness/RESULTS.md` (which also shows no learned or per-query stop beats it); code
`gates/cluster-law/laws.py` (`tau_hat`) and `orders.py` (`oneprice`).

**The rule.** Per query, before any row is read:

1. Score every centre: μ_c = q·m_c, and σ_c(q), the spread of the cluster's scores for this query.
2. Plug-in threshold τ̂: solve Σ_c n_c · Φ̄((τ̂ − μ_c)/σ_c) = κ·k for τ̂ (Φ̄ the normal upper tail, n_c cluster
   size, k = 10, κ a constant chosen per target recall from {1, 4, 16}). The gate solved it by 36 bisection steps
   over all K clusters.
3. Read every cluster with ζ_c = (τ̂ − μ_c)/σ_c ≤ γ, where γ is **one threshold shared by all queries**, chosen for
   the target recall on a training query sample. Read them in ascending ζ_c (or μ_c + ψσ_c) order so the running k-th
   best rises early for level pruning. No stop after reading starts.

Equivalent statement: read every cluster whose expected neighbours per row at τ̂ exceed one price. Under any
common within-cluster shape the cut is the same; better per-cluster laws move it by at most 5 to 10%, so use the normal.

**What it saves** [measured, idealised reader, 2,000 rows a cluster, seeds 0–2; rows over today's fixed cluster count
at the same mean recall, 0.9 / 0.95 / 0.99]:

| query set | rows | modelled time (LAION only, harness) |
|---|---|---|
| yahoo | 0.77 / 0.73 / 0.63 | – |
| LAION image | 0.75 / 0.69 / 0.59 | 0.88 / 0.83 / 0.71 |
| LAION text | 0.83 / 0.81 / 0.81 | 0.89 / 0.85 / 0.84 |
| glove | 0.71 / 0.64 / 0.59 | – |

Clusters opened fall by about the same ratio as rows. At 1,000 rows a cluster on LAION the ratios are the same within
noise. The dial chosen on training queries delivers its recall on test within 0.012.

**Risks to check, in this order:**

1. **The library's σ is not the gate's σ.** The gates used the exact σ_c(q) = √(qᵀ Σ_c q). The library estimates it
   from 16 stored directions per cluster. Without σ the cut loses most of its value (μ-only static cut: 1.19 times the
   exact cut's rows on yahoo and images, 1.76 on text). **Before building, replay the cut offline with the library's
   own σ estimate** (export μ_c and the library's σ_c for each test query, apply steps 2 and 3, count rows to recall
   against exact truth). Bar: it keeps at least two thirds of the exact-σ saving on each query set at 0.95. If not,
   the 16-direction sketch is the thing to improve first.
2. **Cost of τ̂.** Bisection over all K is 36·K tail evaluations: tens of µs at K = 500 and a large share of an
   image query (~0.7 to 1 ms) at K in the thousands. Restrict the sum to the clusters with the top μ_c + 4σ_c (the
   rest contribute nothing at these scales), start from the k-th best μ_c + 2σ_c and use a few Newton steps. Check τ̂
   against the full solve to 10⁻⁴ and keep the solve under 2% of a query. The cut itself needs no tail evaluation (it
   is a comparison of ζ_c with γ).
3. **Setting the dial needs queries of the right kind.** For in-distribution queries, corpus rows used as queries set
   γ correctly (within 0.007 of the target). **For out-of-distribution text they do not** (a target of 0.9 delivers 0.77
   to 0.83). The API therefore needs a calibration step that takes a sample of real queries and stores γ (and κ) per
   target recall. A corpus-row default is acceptable only with a warning for out-of-distribution use.
4. **Not tested under filters** (visible sets) or at k other than 10. Keep the old stop for filtered queries until
   checked.
5. **The real reader prunes inside a cluster** (levels), the idealised reader does not. The saving in time should be
   measured, not assumed. The harness model (±7% image, ±13% text rms on ratios) predicts 0.83 to 0.85 at 0.95.

## 5. Cheaper cluster opening (group tables plus a per-row constant)

*Sources*: `gates/open-cost/RESULTS.md` §1 (anatomy), §4.3, §5.3 (d), §5.4; **`referee/referee-cheap-open.md`**: §7
is the build list and §8 the acceptance tests. Read both before starting.

**What and why.** Opening a cluster on the index path costs 940 to 1,130 u on glove and 1,510 to 2,320 u on LAION
(u = one first-level row read, 6 to 9 ns on that machine). The largest lines are the cluster's own level tables (690
to 1,170 u on LAION) and the per-cluster integer step (210 to 290 u). A row's level sum splits exactly into a part that
depends only on the query and the group (the group's table) and −α·B_r, where B_r depends only on the row and its
cluster's centre. Store B_r and the cluster no longer needs its own tables or step. The referee found the identity
correct and the scheme sound, **after one repair**.

**The repair (mandatory).** B_r must be computed in f64 from the centre's weights (`Cl2::wm`) and the codebooks
(`ExpTab::e`), stored as f32, **not read off the stored 16-bit centre tables (`Index2::ctab`)**. The error accounting
as first written breaks on real queries (9 of 18,000 LAION text pairs outside the interval, worst 1.31 times the bound;
a constructed query 18,153 times). With the repair the bound held over 5.2·10⁸ pairs (worst 0.90 of the bound) and
6.99·10⁹ integer decisions.

**Smallest sound prototype** (referee §7): no index format change. Compute the constants when the index is opened, one
f32 per (row, level, part), keep them in memory, and put the reader change behind a plan switch, off by default.
Deterministic levels need **two cache slots per level** (one per kind of step) because the cache is shared across
clusters and modes; see the referee's defect 6.

**Memory and bytes per row.** One f32 per (row, level, part): **52 B a row on LAION** (6 levels in 1, 1, 1, 3, 3, 4
parts) and **28 B on glove** (4 levels in 1, 1, 3, 2 parts). Against today's row: LAION codes are 256 B (levels end at
16, 32, 56, 96, 160, 256 B) plus a 1,024 B f16 vector, so +20% of the codes and about +4% of the row; glove +35% of its
80 B of codes. **On the first level, which every row of every opened cluster reads, it adds 4 B to 16 B (+25%)**, or
2 B (+12.5%) at 16-bit storage. That cost is not in the modelled saving.

**Measure first, before building the rest** (a half-day test): time the level-0 scan with the extra 4 B (and 2 B)
per row beside the codes, interleaved against today's, on LAION 1,000 and 2,000 rows. The trade is roughly: a quarter
more bytes on about 2,000 level-0 rows (~500 u if the scan is bandwidth-bound) against 900 to 1,400 u saved per
opening. Lighter variants, each [proved, unrefereed] by the referee but unmeasured in time:

- 16-bit constants: halves the bytes; the allowance is carried by Theorem C3 and Proposition C5.
- One scalar per (row, level) instead of per part (Proposition C6): 40 B LAION, 24 B glove; rows passing rise by at
  most 0.44%.
- Keep today's per-cluster path for level 0 only and use the constants from level 1 on.

**Expected gain** [model]: 3 to 8% of a LAION query at today's cluster sizes; more as clusters get smaller (item 6).
On glove the gain depends on item 2 first (with 237 groups most of the table line stays, booked to group set-up).
Openings still cost about 600 to 940 u after the change, not the 600 u target RESULTS §5.4 named; the referee asks
for that bar to be restated as "the table and integer-step lines fall by at least 85%".

**Acceptance** (referee §8, in order): the kernel bound as a unit test (including the constructed query); tables
independent of the cluster; verify mode clean on all four data sets and the constructed sets, AVX-512 and AVX2; exact
answers identical (compare id sets; with tol > 0 test the two inclusions, not equality); rows per level within 0.5% in
exact mode; approximate time at recall over ≥5 interleaved passes; the opening's lines measured in place; the
library's tests on both builds.

**Not covered**: inserts, deletes and compaction must rewrite the constants wherever codes change. Index-open time
rises by about one table look-up per stored code unit (about 512 a row on LAION); measure it.

## 6. After item 5: smaller flat clusters under a stored routing level

*Source*: `gates/flat-vs-nested/RESULTS.md` (complete, three seeds, four query sets; bills [model] on [measured]
counts). **Verdict: build plain smaller flat clusters with a stored level over their centres; do not build nested
sub-cells for approximate mode.**

- **Nested loses or ties once flat has its level.** Under cheap-open prices (opening 600 u, run 50 u) at recall 0.95,
  flat's bill over nested's best (125-row sub-cells, stored int8 sub-centres): LAION image 0.93 (0.87–0.99), LAION
  text 0.99 (0.97–1.01), yahoo 0.95, glove 1.07. The bar for keeping nested was 1.3 on both LAION sets. At today's
  prices nested loses everywhere (0.74 to 0.91). int8 sub-centres already read what exact sub-centres read, so no
  better code helps, and 32 B codes are worse than int8.
- **The stored level** (k-means over the cluster centres, √K or K/16 groups, query scores the group centres then the
  centres of its best groups): at 250-row clusters it scores 5 to 8 times fewer centres at recall 0.9 and 3 to 5 times
  fewer at 0.95, for 2 to 8% more rows; at 500 rows 2.3 to 5.8 times fewer; at 1,000 to 2,000 rows only 1.2 to 3.
  Chapter 6 §6.19 has the design.
- **Where flat's best size moves** [model]: with cheap opening and the level, from 500–1,000 rows to 250–500 rows on
  LAION at 1M. Without item 5 the level alone does not move it much: at today's opening cost the bill's optimum stays
  at about 1,000 rows, matching the leaves study's measured optimum at recall 0.95 (the bill is within noise of the
  library there; it disagrees by 0.1 to 0.25 at recall 0.99, `RESULTS.md` §6).
- **So**: build the level once item 5 is in, then re-measure the cluster-size optimum in the library with both. The
  exact and threshold modes still want ≥3,000-row clusters (item 1); the gate did not test nested designs for them,
  and the earlier small-cells gate found sub-cells help exact k-NN only on LAION image. If one build must serve both
  modes well, that question is open, not answered by this gate.

## 7. Small, sound, optional

From `gates/open-cost/patches/` (each applies cleanly and compiles alone; §3 and §4.3): `01-reuse-sorted-range`
(identical ids, 0.4 to 0.9% of a query), `05-reciprocal-step` (identical ids, 0.1 to 0.9%), `04-candidate-buffer`
(0.1 to 0.3%). None is resolved in wall time on that machine. `02-integer-step-bound` is sound but changes approximate
answers on 0.1 to 0.3% of queries for 0.4 to 1%: not worth it. Batching queries through the group basis product is a
throughput lever only (up to 3 to 6% of a LAION query at batch ≥ 8; §4.2).

## Do not build (tested and lost)

| idea | result | source |
|---|---|---|
| a learned or per-query-hardness stop | best learned stop 0.94 to 1.01 of the static cut's rows; would need R² ≈ 0.9 on the oracle allocation, 0.40 to 0.71 measured | `gates/hardness/RESULTS.md` |
| a stop on expected unread neighbours (any law) | 1.0 to 2.4 times a fixed count's rows; the better the law is calibrated, the worse | `gates/cluster-law/RESULTS.md` M3b |
| richer per-cluster score laws for order or stop | order within 0.86 to 1.09 of the normal law; the tail is 83 to 95% a property of the (query, cluster) pair | `gates/cluster-law/RESULTS.md` |
| rows as routers | failed its gate | `gates/B-row-routers/RESULTS.md` |
| shared-codebook / composed sub-cells | 1.9 to 4.0 times the rows of plain cells | `gates/small-cells/RESULTS.md`, `referee/referee-small-cells.md` |
| multi-index cells | 3.7 to 9.5 times the rows | same |
| two-stage cells | 1.36 times the rows | same |
| nested sub-cells in large parents (int8 sub-centre or 32 B code) | flat clusters with a stored level tie or win: 0.93 to 1.07 under cheap-open prices, 0.74 to 0.91 at today's | `gates/flat-vs-nested/RESULTS.md` |
| a partition in the queries' metric, or a bottleneck metric | 1.2 to 3.6 and 1.15 to 13 times k-means' rows | `proposals/09-what-predicts-rows.md` |
| caching group set-up across queries | no gain: the cost is arithmetic, the same warm as cold | `gates/open-cost/RESULTS.md` §4.0 |

Keep spherical k-means. The alternatives tried tie or lose; a smoothed variant (λ = 0.1) read 0.90 to 0.98 of its rows
in one replay and is a low-priority test, not a recommendation (`proposals/09-what-predicts-rows.md`).

## Order of work, in one list

1. Cluster-size rule max(1,000, √N) (owner's session).
2. Group rule (fit parameter; measure glove and LAION, then 10M).
3. `measure_once` pricing (width set, groups priced by sharing).
4. Static one-price stop: offline replay with the library's σ, then the cheap τ̂ solve, the calibration API, and a
   timed comparison at recall 0.9 / 0.95 / 0.99.
5. Cheap open: the level-0 byte test, then the referee's §7 prototype behind a switch, then §8's tests.
6. After item 5: a stored routing level over the centres, then re-measure the best cluster size with both in place.
   No nested sub-cells.
