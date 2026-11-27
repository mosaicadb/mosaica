# Ablation study: design

This document designs a study that isolates each major component of LIMINAL and measures how much of the query time
it accounts for, for threshold queries, exact k-NN and approximate k-NN. Nothing here has been run. The results are
meant to explain in public where the speed comes from, so every "component off" arm is the natural simpler alternative
and every exact arm must still give exact answers.

The code read is main at fdbae778a, and file and line references are to that commit. `design/system.md` as committed
there describes an earlier build in places, and where it and the code disagree the code is followed: the build's
default is two deterministic levels (16 and 32 B), not six; groups are set by N and the dimension, not fixed at 64;
and the planner in memory is a rule in rows, with nothing timed at open. That document was being revised in the
working tree while this one was written, so its section numbers cited here are the committed ones.

Section 1 fixes what "the full system" means, because three different configurations are in play. Section 2 lists the
components and their off arms. Section 3 lists the code each arm needs. Sections 4 to 8 are the design, the metrics,
the workload, the reuse of earlier rows, and the cost. Section 9 is fairness. Section 10 holds the decisions that are
Joe's.

## 1. What is being ablated

**Terms.** An *arm* is one configuration of the index that is timed. The *full arm* is the system as shipped. An *off
arm* is the full arm with one component replaced by its simpler alternative. A *cell* is one dataset, query type,
filter and parameter (an answer share, or k). A *build arm* needs an index of its own; a *runtime arm* is a switch on
an opened index.

**Three configurations exist, and they differ.**

| | Cluster size | Groups | Query sample at build | Where it is |
|---|---|---|---|---|
| Main's defaults (fdbae778a) | max(1000, isqrt N): 1,000 at 1M | by N and dimension, N / (0.5 n²): 8 on LAION, 3 on BioCLIP, 237 on glove | none | `crates/liminal/src/fit.rs:27-67`, `v2/mod.rs:86-103` |
| The compare report's rows | 2,000 | 64 (iNaturalist 12, landmark 49) | yes on LAION and BioCLIP | fits under `~/code/vexact-data/suite/fit/`, library at ce07b42 |
| The unmerged ref | as main | the smaller of main's rule and N / 50,000: 24 on glove | as main | `liminal/claude/youthful-babbage-fposcj`, `fit.rs` |

The reader's code has not changed between ce07b42 and main: the eleven commits to `crates/liminal` and `python` since
then are the reorganisation, the tests and the two default rules above. So the compare rows are valid measurements of
the compare configuration, and they are not measurements of today's defaults. Which of the three is "the full system"
is decision D1. The rest of this document assumes the recommendation: main's defaults with a fit from the data alone,
and the compare configuration as one named arm.

**Out of scope.** The approximate threshold query, vectors on disk and memory caps, more than one thread, and scale
above about 1.3M rows. Each changes which component matters (the gate to the randomised levels, for one, pays only
with vectors on disk), so the results will say "in memory, one thread, about a million rows".

## 2. The components

Each table gives what the component does, which query types it can affect (T threshold, K exact k-NN, A approximate
k-NN), what "off" means, how the off arm is reached today, and what is already measured. "Flag" means a plan flag of
the `liminal` binary (`--flags`, or a variant given to `e2e` or `dbcmp`); "build" means a build or fit option, so an
index of its own; "code" means a change listed in section 3.

Two things about reach apply to every row. Plan flags exist only in the binary (`crates/liminal-cli/src/run2.rs:393`);
of the plan, the Python bindings take only the planner's mode, `ddec` and a choice of rule, when an index is opened.
And there is no runtime switch mask on main: `v2/opts.rs` exists only on the unmerged ref (section 2.7).

### 2.1 Build and layout

| Component | What it does | Affects | Off arm | Reach | Already measured |
|---|---|---|---|---|---|
| Clusters | Rows are partitioned by k-means and stored cluster by cluster. Each row is coded as its residual from an 8-bit centre. Everything below hangs on this. | T K A | Not removable alone. It appears as the first rung of the ladder (section 4) and as a size arm: 2,000 rows per cluster against the default. | build: `--per-cluster` | 2,000 against 1,000 at 1M BioCLIP: exact queries 5 to 18% faster (`research/native-prototype/REPORT_BUILD.md:430-540`, time, AVX-512 machine). Across N: `REPORT_SCALING.md:209-397`. |
| Learned basis per group (dual basis) | Clusters are grouped, and each group has a basis fitted to the residuals and to query offsets, stored in int8. The query's product with it is exact in integers. A better basis makes every level's interval narrower for the same bytes. | T K A | A plain PCA basis of the residuals. An identity basis is the plainer alternative and is optional (D6). | build: `--basis pca` (`fit.rs:412`, `tools/fit.py:173`); identity: code | Data-only dual against PCA, native, 1M BioCLIP: bytes 9 to 30% fewer on items and 6 to 10% on text; time 18 to 24% faster on items at 1% and 5% answers, inside the ±15% noise elsewhere (`research/dual-basis-prototype/REPORT.md:19-29`). The PCA arm also changes the profile (section 9, risk 8). |
| Number of groups | How many bases there are. More groups fit better and cost a set-up each per query. | T K A | One group (a single global basis); and 64 groups, the compare configuration. | build: `--groups 1`, `--groups 64` | The rule against 64, timed, eight datasets: exact 0.66 to 1.18, approximate 0.64 to 1.31, by dimension (`research/visit-order/PLAN.md:904-930`). One group has not been timed. |
| Query sample at build | Optional. Mixes a sample of expected queries into the query side of the fit. Off by default (ruled). | T K A, OOD queries | This one is an "on" arm: the default is without it. Run on LAION and BioCLIP only. | build: `--query-sample` | OOD bytes a further 20 to 22% fewer at 1 to 75% answers (`design/system.md` section 2.1). Against PCA, with the sample: text bytes 25 to 34% fewer and text time 12 to 26% faster (dual-basis report, arm (c)). |
| Level schedule | Two deterministic levels ending at 16 and 32 B, then randomised levels ending at 56, 96, 160 and 256 B. | T K A | Not a component: a tuning. One optional arm, the fit's six deterministic levels. | build: `--dlv fit`; in the bindings `dlv=[]` | Six against two: two are 4 to 16% faster (`REPORT_DETLEVELS.md:95-125`). Fourteen randomised levels against four: the change made threshold queries 6 to 35% faster, most of it from the schedule (`REPORT_RAND.md:8-30`). Reuse; do not rerun. |
| Certified constant | The randomised levels' half-width uses a constant from a stored certificate (6.9 to 8.0 at 1M) in place of the larger sub-Gaussian one. | T K | The sub-Gaussian constant. | build: `--csg-plain` | Bytes 1.5 to 2% fewer, time within noise (`REPORT_CONST.md:128-146`). Low priority: cite, and run on one dataset only. |
| Row and code layout | Rows sorted by key within a cluster; a level's bits packed as 4-bit units in blocks of 32 rows; f16 vectors in row order. | T K A | No off arm. The kernel is written for this layout, and any other layout would be a second, untuned implementation. Named in the write-up as not separable. | | The column store was tried and rejected (`design/system.md` section 7). |

### 2.2 Cluster level

| Component | What it does | Affects | Off arm | Reach | Already measured |
|---|---|---|---|---|---|
| Support table (the cluster cut) | For the query's nearest anchor, stored extremes bound every score in a cluster. A cluster wholly below t is skipped and one wholly above is taken in, without reading its centre. The same extremes tighten the sorted range. | T K | Bounds from the cluster's own centre only: every cluster holding a visible row has its centre scored and its range found, and is skipped only when that range is empty. | code (`q.rs:3393`, `1184-1231`) | Counts only. Rows touched without the table: 1.00 to 1.11 times (`REPORT_BUILD.md:222-229`). Numpy prototype, bytes: items 3 to 37% fewer with the table, text 0 to 6% (`research/combined-design/REPORT.md`, ablation). Never timed. |
| Sorted range on the key | Rows are sorted by a 16-bit key. The key alone decides the rows at both ends of the order, so the undecided rows are one range found by binary search. | T K A | Every visible row of an opened cluster is a candidate. The cluster is still skipped or taken whole when the range says so. | code (`q.rs:3415`) | Numpy prototype, bytes: items 34, 16, 4 and 0% fewer at 0.01, 0.1, 1 and 5% answers; text 0 to 2% (same ablation). Never timed natively. |
| Planner | In memory, a rule in rows: scan the visible set when it is small; score a sparse cluster's visible rows directly; otherwise the index path. | T K, under filters | The index path on every opened cluster. | flag: `mode=index` | Forced index path against the rule and against a scan, timed (`REPORT_BUILD.md:585-761`), one machine and one corpus. Unfiltered, the rule sends every cluster to the index path, so the arm is a no-op there. |

### 2.3 Row level

| Component | What it does | Affects | Off arm | Reach | Already measured |
|---|---|---|---|---|---|
| Deterministic levels | The first 32 B of a row's code, read at 16 and at 32 B. Each level gives an interval that can never be wrong, from one stored error norm. | T K A | (a) The levels are read and decide nothing, so the randomised levels decide alone. They must still be read: the randomised levels code what the prefix leaves. (b) With the randomised levels also off, the whole row level is off: see "both" below. | flag: `ddec=none` | (a) at 1M BioCLIP, timed: level with deciding on items, and on text from 1% answers up; 6 to 10 points slower on text at 0.01% and 0.1%; bytes 30 to 150% more at small answers (`REPORT_DETLEVELS.md:95-140`). |
| Randomised levels | Four further levels up to 256 B. Each block is rotated at random at build, so its error has a known law and the interval is 1.4 to 2.1 times narrower, wrong with probability at most 10⁻⁹ over the whole answer. | T K; A through the gate | The deterministic levels, then the full vector. | code: the reader already has the branch (`q.rs:1996`), used only by the approximate reader; a plan flag must reach it (`q.rs:3685`, `3708`) | Numpy prototype, bytes: text 5 to 13% fewer, items 0 to 3% more (combined-design ablation). Never timed natively as on against off. |
| Both level kinds | | T K | The cut and the sorted range, then the full vector of every candidate. | flag: `mode=flat` | None as a single arm. |
| Integer evaluation | The deterministic decisions are integer sums of table look-ups compared with integer thresholds, 32 rows at a time; no bound is computed in floating point per row. | T K A | The same bounds in floating point. | flag: `noint` | No on-against-off timing on record. |
| Combined tables | A cluster's look-up tables are made from its group's tables and tables stored per centre, not built from nothing. | T K A | Tables built per cluster. | flag: `nogtab` | None alone. |
| Re-packing survivors | Survivors are re-packed into dense blocks of 32 when a level's occupancy falls below a threshold. | T K A | Compaction at a fixed occupancy of 0.6. | flag: `norepack` | Occupancy counts only (`REPORT2.md:12`). |

The last three are how the levels are evaluated, not what is stored. Their off arms are the earlier implementations,
which have had less tuning (section 9, risk 1). They cost minutes, so they are run, and D7 asks how to publish them.

### 2.4 The final full-vector step

A row still undecided is scored from its f16 vector in float32, with an exact integer product when the score is
within rounding of t. This step is what makes the answer exact, so it has no off arm. It is in every arm, and the
number of rows that reach it is a headline counter. Exact k-NN adds two components around it.

| Component | What it does | Affects | Off arm | Reach | Already measured |
|---|---|---|---|---|---|
| Seed | Reads the 16-byte prefixes of up to 2,000 visible rows in the 64 most promising clusters and scores the best 2k + 8 exactly. That gives a first k-th best score, and the threshold query runs at it. | K | The visible rows of the single best cluster, scored from their vectors. With no seed at all the query would be a scan, which is a straw man. | code (`q.rs:4235-4262`) | None. |
| Selection by intervals | After the sweep, a candidate is dropped or certified from the others' intervals, and the rest are refined a level at a time. | K | Every survivor of the sweep is scored from its vector and the k best kept. | code (`q.rs:4741-4756`) | None. `KnnOut2` already reports the seed's, the sweep's and the selection's time. |

### 2.5 Approximate k-NN: order, stop, widths

All of this is `Adaptive::knn` (`crates/liminal/src/v2/adaptive.rs:959`). It takes one number, ψ: larger reads more.
Every arm here is compared at a fixed recall, never at a fixed ψ.

| Component | What it does | Affects | Off arm | Reach | Already measured |
|---|---|---|---|---|---|
| Cluster order | Clusters are read in the order of centre score plus a multiple of the spread of the cluster's scores along the query. The spread comes from 16 stored directions per cluster. | A | Order by centre score only. A second arm keeps the form and replaces the stored directions by the cluster's radius. | code (`adaptive.rs:1008-1013`, `1068`, `1089`) | Rows only: the spread term is worth 1.2 to 1.9 times in rows over the centre score, and the radius stand-in needs 1.06 to 1.46 times the rows of the stored directions (`theory/06-approximate.md` §6.7, §6.11). Timed only as a whole: today's design against the earlier order by cluster count, 0.51 to 0.83 unfiltered (`research/visit-order/PLAN.md:213-225`). |
| Stop | The query stops when the best optimistic score among the next eight clusters is below the running k-th best. | A | A fixed number of clusters for every query, the count being the recall dial (what IVF does). | code (`adaptive.rs:1049`, `1084`) | Rows only, unfiltered: the fixed count reads 0.73 to 0.89 of the stop's rows on arxiv and glove, 1.05 to 1.11 on LAION, and 1.42 to 1.87 on yahoo, landmark and BioCLIP. Under filters the stop wins nearly everywhere (`theory/06-approximate.md` §6.9). Never timed. |
| Path choice | Each cluster is read directly (its visible rows' vectors) or on the index path (sorted range at the running k-th best, then the levels), whichever a cost model timed at open prices lower. | A | (a) Direct only: with the two arms above off as well, this is IVF-flat on LIMINAL's partition. (b) The index path always. | code (`adaptive.rs:1097-1123`) | Cost model against none, timed, each relative to the earlier order: within noise unfiltered, 0.35 against 0.73 on yahoo random-25 (`PLAN.md:293-319`). |
| Statistical level width | On the index path the deterministic levels drop a row at ψ estimated spreads of the remaining error, not at the certified width, which is 4 to 10 times wider. | A | Certified widths. | code (`adaptive.rs:996`, `1026`): two lines, behind a switch | Timed: 0.61 to 0.90 on yahoo, LAION and BioCLIP, level on arxiv and landmark, 1.18 to 1.75 on iNaturalist with an earlier rule (`PLAN.md:933-937`). |
| Gate to the randomised levels | After the deterministic levels, survivors go through the randomised levels only when the cost model says that is cheaper than their vectors. | A | Always enter. Never entering is what the full arm already does in memory. | code (`adaptive.rs:1026`) | In memory the gate never enters, on four datasets and every filter (`research/ann-speedup/REPORT.md`, "The gate in practice"). So in memory the randomised levels contribute nothing to approximate k-NN, and the write-up should say so. |
| Visible-set estimate | The order and the stop use the mean and spread of the visible rows' scores inside their clusters, pooled as the query reads. | A, under filters | The values for an unfiltered corpus, 0 and 1. | code (`adaptive.rs:1037-1048`) | Timed: time to recall 0.95 and 0.99 on region sets 0.45 and 0.58 with the estimate against 1.03 and 1.36 without, relative to the earlier order on LAION (`PLAN.md:892-901`). |
| The earlier reader | `knn_nprobe`: an earlier order, a fixed cluster count, certified widths, every randomised level. | A | Not a single-component arm. It is the only approximate alternative reachable today, so it serves the pilot. | bindings today | `bench/results/order/REPORT.md`. |

### 2.6 Filter handling

| Component | What it does | Affects | Off arm | Reach | Already measured |
|---|---|---|---|---|---|
| Visible set in row order | A viewer's bitmap is turned once per session into row order, with a count per cluster. Clusters with no visible row cost nothing, and candidates are taken from the visible rows only. | T K A | Filter afterwards: run the query unfiltered and intersect the answer with the bitmap. This is exact for a threshold query, because each row is decided alone. Exact k-NN has no exact form of it, so it gets no such arm. | today, from Python, for T | None. The session set-up (0.5 ms at 1% visible, 8 to 9 ms at 50%) is reported apart from query time, as the suite does. |
| Planner under a filter | Section 2.2. | T K | `mode=index` | flag | As above. |
| Visible-set estimate | Section 2.5. | A | | code | As above. |
| Session compaction and the packed scan | Built, and off in the benchmarked path: the bindings do not compact a session. | T K | These are "on" arms. | `dbcmp`'s `cindex` and `cvindex`; flag `pscan` | `design/roadmap.md`, "Exact path": at random 1%, the planned query on a compacted session takes 0.44 to 0.62 ms against 1.07 to 1.25 for LIMINAL's own scan. |

### 2.7 Switches that exist only on the unmerged ref

`liminal/claude/youthful-babbage-fposcj` adds `crates/liminal/src/v2/opts.rs`, a process-wide mask read once per
query, with `pyliminal.set_opts`. A zero mask is main's reader. None of its bits is one of the components above; each
is a proposed replacement.

| Bit | What it changes | The ref's own result |
|---|---|---|
| `MEASURE_PRICED` | Approximate k-NN's path choice priced by constants re-timed as the query meets them. | 0.99 to 1.07: drop. |
| `MEASURE_SHARE` | The same with a group's set-up shared out, on today's constants. | Within ±5%: not a default. |
| `ONE_PRICE_STOP` | Another order and stop for unfiltered queries. | 0.64 to 1.00 of today's time: adopt, with conditions. It would replace the order and the stop of section 2.5 for unfiltered queries (D3). |
| `CHEAP_OPEN` | A cheaper cluster open from the group's tables. | Within noise on LAION, 3 to 7% slower on glove: stays off. |
| `ROUTING_LEVEL` | Reserved. No code reads it. | |

The ref's harness (`theory/program/less-work/impl/bench/lw.py`) times arms interleaved on one opened index, with a
calibration workload around each pass. It is built for unfiltered approximate k-NN at k = 10, and its paths are those
of the machine it ran on. Its protocol is reused in section 5; the script itself would need the filters and the exact
queries added, so section 3 proposes a driver on the suite's code.

### 2.8 Not components

`theory/08-ruled-out.md` and the reports list what was tried and dropped. None of it is proposed: block norms for OOD
queries, other codes for the randomised levels, a stop on expected misses, other partitions, structured rotations, a
shared dither, sub-clusters, a tree of centres, the column store, the `bail`, `jump`, `alpha0` and `rdec` switches,
per-block rotation on demand, a gate that chooses a depth. The tolerance d is a caller's option and stays at 0.

## 3. Code changes

Every change is a switch whose default leaves the reader as it is. Each must show identical answers on the exact
paths, in the end-to-end test (`crates/liminal/src/v2/e2e.rs`), before it is timed. Sizes are rough.

| # | Change | Where | Size | Arms it gives |
|---|---|---|---|---|
| 1 | Move the plan-flag parser from the binary into the library, and give the bindings `Index.set_plan(flags)`. | `crates/liminal-cli/src/run2.rs:393-429` moved beside `Plan` (`v2/q.rs:2695`); `python/src/lib.rs:87` | 40 lines moved, 20 new | Every flag arm, through the suite's protocol. |
| 2 | Plan field: support table off. `support_pre` decides only clusters with no visible row; the range uses the centre's bounds only; the anchor is not searched. | `v2/q.rs:3393-3412`, `1184-1231`, `3481` | 25 lines | Support table off. |
| 3 | Plan field: sorted range off. `cut_pre` keeps the skip and the take-whole and makes every visible row a candidate. | `v2/q.rs:3415-3437` | 10 lines | Sorted range off. |
| 4 | Plan field: randomised levels off for exact queries. `open_cluster` sets `RandLevels::Never`; `run_planned` sets its groups up without rotating them, so the arm does not pay for rotations it never reads. | `v2/q.rs:3685-3698`, `3708-3713` | 20 lines | Randomised levels off. |
| 5 | Plan fields for the seed's clusters, rows and level, and for selection without refinement. | `v2/q.rs:4235-4262`, `4741-4756` | 25 lines | Simple seed; selection off. |
| 6 | Counters out of the bindings: an `explain` for threshold and exact k-NN returning `Stats` (rows entering each level, decided in and out per level, clusters skipped, taken and opened, rows the range decides, rows touched, full vectors, groups) and bytes read. `bytes_read2` moves from the binary into the library. | `python/src/lib.rs:345`; `crates/liminal-cli/src/run2.rs:663` | 60 lines | The explaining metrics for every exact arm. |
| 7 | Approximate arms as switches read once per query: order without the spread; radius for the directions; the visible-set estimate frozen; a fixed cluster count; certified widths; the gate always or never; direct only or index always. | `v2/adaptive.rs:996-1123` | 70 lines | Section 2.5's arms and the approximate ladder. |
| 8 | The switch mask for change 7: `opts.rs` and `set_opts` taken from the ref (83 lines, no change at a zero mask), with new bits (D3). | new file; `python/src/lib.rs` | 100 lines taken | |
| 9 | The bindings open an index as saved, whatever options it was built with. The ref has it as `rebuild=False`. | `python/src/lib.rs:103-108` | 15 lines | Build arms made by the binary (`--csg-plain`, `--rlv`). |
| 10 | Optional: an identity basis in the fit. Both fits must agree. | `fit.rs:581`, `tools/fit.py:263` | 20 lines each | Identity basis (D6). |
| 11 | The driver `bench/ablation/ablate.py`: arms interleaved per pass, on the suite's prep, adapter and check. It imports them and copies nothing. Rows in the suite's columns plus `arm`, `pass` and `stats`. | new; uses `bench/prep.py`, `systems/liminal.py`, `check.py` | 300 lines | |
| 12 | The report script: ratios, the ladder, the pair tables. | new | 200 lines | |

Changes 1 to 6 are about 200 lines in the library and the bindings. Change 7 is small but touches the loop that
decides approximate plans, so it needs the review the reader's changes usually get.

**Reachable today with no change:** `mode=scan`, `mode=flat`, `mode=index`, `ddec=none`, `noint`, `nogtab`,
`norepack`, `pscan` and the compacted sessions, through the binary's `dbcmp` (threshold) and `e2e` (threshold and
exact k-NN); `knn_nprobe` and ψ = ∞ through the bindings; and every build option (`--basis`, `--groups`,
`--per-cluster`, `--query-sample`, `--dlv`, `--csg-plain`).

## 4. The design of the study

**Both shapes are needed, because they answer different questions and each fails where the other holds.**

*Leave one out* starts from the full arm and switches one component off. It answers "what would be lost without
this", it does not depend on any ordering, and it is what a reader can check by flipping one switch. It under-credits
a component that another can stand in for. The support table and the sorted range are such a pair: without the table,
the range still empties most far clusters. The two kinds of level are another: REPORT_DETLEVELS already shows that
with the deterministic decisions off the randomised levels absorb most of the work.

*A ladder* starts from a plain scan and adds one component at a time. It answers "how does a scan become this", and it
gives the one figure that explains the system to a newcomer. Its shares depend on the order: whatever is added first
takes the credit for the rows it removes.

So leave-one-out is the primary result and the source of every "component X accounts for Y" sentence. The ladder is
the narrative figure, drawn with its order stated. A third piece covers interactions: for each pair known to
substitute, the arm with both off, which makes a two-by-two table. The interaction is the both-off loss less the two
single losses, in log time. Where it is large, the write-up gives the pair's joint figure and does not split it.

**Pairs run as two-by-two tables.**

| Pair | Why they interact | Both off is |
|---|---|---|
| Support table × sorted range | Both decide rows from cluster data before any code is read. | Every visible row of every cluster holding one goes to the levels. |
| Deterministic × randomised levels | Either can decide a row the other would have. | `mode=flat`. |
| Order × stop (approximate) | A better order lets any stop end sooner. | Centre order with a fixed count. |
| Statistical width × path choice (approximate) | The width only acts on the index path, and it changes that path's price. | Direct only. |
| Basis × groups | One good global basis may replace many local ones. | PCA with one group. |

**The exact ladder**, for threshold queries and exact k-NN. Each rung adds one thing and gives exact answers.

| Rung | Configuration | Reach |
|---|---|---|
| 0 | LIMINAL's own scan of the visible rows' f16 vectors | `mode=scan` |
| 1 | Clusters: skip or take a whole cluster from its centre's bounds, full vectors for every visible row of the rest | `mode=flat` with changes 2 and 3 |
| 2 | and the sorted range | `mode=flat` with change 2 |
| 3 | and the support table | `mode=flat` |
| 4 | and the deterministic levels | `mode=index` with change 4 |
| 5 | and the randomised levels | `mode=index` |
| 6 | and the planner: the full arm | default |

The order follows what each step depends on. The range needs clusters, and the levels code residuals from centres.
The table is placed after the range because it is the smaller and the more optional of the two (it needs anchors
chosen and a table stored). Unfiltered, rungs 5 and 6 are the same arm, since the planner sends every cluster to the
index path. Exact k-NN uses the same rungs with the seed and the selection at their defaults from rung 1; those two
are measured leave-one-out only. The basis, the groups and the cluster size stay at their defaults on every rung:
they change how good a level is, not whether it exists, so they are leave-one-out arms.

**The approximate ladder**, at recall 0.9 and 0.95.

| Rung | Configuration |
|---|---|
| 0 | Exact k-NN (ψ = ∞), the reference with recall 1 |
| 1 | IVF-flat on LIMINAL's partition: centre order, a fixed cluster count, direct reads |
| 2 | and the spread in the order |
| 3 | and the stop in place of the fixed count |
| 4 | and the index path at certified widths, chosen by the cost model |
| 5 | and the statistical level width: the full arm in memory |

Every rung is a combination of the switches of change 7: rung 3 is the direct-only arm and rung 4 the certified-width
arm. The visible-set estimate is leave-one-out only and is judged on the region filter, where it acts.

**The arms, counted.**

| Set | Arms |
|---|---|
| Exact, runtime (17) | the full arm; the scan; `mode=flat`; `mode=index`; support table off; sorted range off; both off; `mode=flat` with the table off; `mode=flat` with the table and the range off; randomised levels off, under the planner and under `mode=index`; `ddec=none`; `noint`; `nogtab`; `norepack`; for k-NN only, the simple seed and selection off |
| Exact, filtered cells only (4) | filter afterwards (threshold); sessions compacted to codes, and to codes and vectors; the packed scan |
| Approximate, runtime (13) | the full arm; ψ = ∞; centre order; radius for the directions; the estimate frozen; a fixed count; certified widths; the gate always open; direct only; index always; ladder rungs 1 and 2; the earlier reader |
| Build (6 to 8 per dataset) | PCA; one group; PCA with one group; 64 groups; 2,000 per cluster; the compare configuration; identity (D6); the query sample (two datasets) |

An arm that equals the default on a dataset is skipped there: one group on iNaturalist, for one, where the rule
already gives one.

**How a share is stated.** For a ladder, step i's share of the gain is ln(T(i−1) / T(i)) / ln(T(0) / T(full)), per
cell, then the geometric mean over datasets with the range, as the compare report's summary charts do. For
leave-one-out the figure is T(off) / T(full). A ratio whose range over passes spans 1, or which is under 5% from
1, is reported as not resolved, not as zero.

## 5. Metrics

**Time is primary, by the suite's protocol**: one thread pinned to one core, warm, each (query, parameter) five times,
a query's figure the median of its five, a cell's the median over queries, with the p90 over the same per-query
medians. Times are taken in Python around the call, from the query vector to the ids.

One departure, for the ratios only (D5). In the suite a query's five repetitions run back to back and the settings run
one after another. For an ablation that is a risk. Earlier studies saw about ±5% between sessions on this machine
(`research/native-prototype/REPORT_CONST.md`), and on another machine treated a single-cell difference under 15% from
one run as not real (`research/ann-speedup/REPORT.md`, "How it was measured"). Most component effects are that size.

So the driver runs five passes. In a pass every arm answers every query once, with the arm order rotated from pass to
pass, and a short calibration workload runs before and after: one part a scan, which is bound by memory bandwidth,
and one part an index query, which is bound by compute. A pass whose calibration moves more than 5% is discarded and
run again, and the tolerance used is reported with the results. This is the ref harness's protocol. The statistic is
unchanged: a query's figure is still the median of its five timings. The full arm is also run once the suite's way,
to tie it to the compare rows (section 7).

**Counters explain the time. They are never the result.** Joe's rule stands: no change is called free from bytes or
counts, because every stored scalar read and decoded costs time. Each arm's counters are taken in one further pass
that is not timed, since the profiler's stamps inflate time by up to a factor of two.

| Counter | Source |
|---|---|
| Clusters skipped, taken whole, opened; clusters read directly and on the index path | `Stats::clusters_out`, `clusters_in`, `clusters_open`; `AdaptiveInfo::direct`, `index` |
| Rows the sorted range decides; rows touched | `Stats::range_in`, `range_out`, `touched` |
| Rows entering each level, and decided in and out there | `Stats::enter`, `dec_in`, `dec_out` |
| Rows reaching the full vector | `Stats::full_reads` |
| Bytes read per row of N | `bytes_read2` (`run2.rs:663`) |
| Groups set up; spreads computed; clusters past the gate | `Stats::groups`; `AdaptiveInfo::spreads`, `gated`, `rand` |
| Time by phase, from a profiled pass, as shares only | `Stats::cyc`; `KnnOut2::t_seed`, `t_sweep`, `t_sel` |

**Exactness.** Every exact arm's answer must equal the full arm's, id for id, and pass `check.py` against the f64
truth with the f16 allowance. A difference is a bug in the arm, and the arm is not reported until it is fixed.

**Approximate k-NN at fixed recall.** Recall@10 against the suite's truth. Targets 0.9 and 0.95, and 0.99 where the
arm's grid reaches it for under twice the cost of 0.95. Two figures per arm and target: the compare report's (the
fastest grid point whose mean recall reaches the target), so the full arm matches the published number; and the time
interpolated on the recall-time curve (linear in recall, geometric in time), which is what the ratios use, because
the grid's steps alone move a single cell by up to half (`bench/README.md`, the scale-size note). The ψ grid is 1.5
to 9 in steps of 0.25. The fixed-count arm has no ψ for its stop, so it sweeps the count (doubling) against four
level widths (ψ 3.5, 4.5, 6 and certified) and takes its fastest point at each target, as every system's grid is
treated in the compare report.

## 6. Workload

**Datasets: five of the compare suite's eight** (D4), each for a reason.

| Dataset | Rows × dimension | Queries | Why |
|---|---|---|---|
| bioclip2-768 | 1.0M × 768 | 50 held-out images (in-distribution) and 100 text prompts (OOD) on one corpus | The only set with both kinds on one index. Every figure is split by kind. |
| laion-clip-512-normalized | 1.0M × 512 | 100 text prompts against images (OOD) | The second OOD set, and the public one. |
| yahoo-minilm-384-normalized | 0.68M × 384 | 100, in-distribution | Mid dimension; the cheapest to build, so also the pilot. |
| inaturalist-resnet-2048-cosine | 0.5M × 2,048 | 100, in-distribution | High dimension: one group under the default rule, six randomised levels, and the set where the level width has lost before. |
| glove-100-angular | 1.18M × 100 (padded to 128) | 100, in-distribution | Low dimension, where the index is near a scan at 1% answers and the randomised levels have two levels only. It shows where components do not help. |

Left out: arxiv, landmark and SIFT, which repeat a dimension already covered. Arxiv is the first to add if the
approximate results need a second 768-dimension set.

**Filters.** Judged: none, random-25 and region-25 (Joe's ruling). random-1 and region-1 are run for the
filter-handling arms and for the full arm, reported in an appendix table, and not judged: a small slowdown there is
not a blocker, and at 1% visible the scan fits in cache (section 9, risk 5).

**Parameters**, all from the compare suite's prep, so no truth is recomputed.

| Query type | Unfiltered | Under a filter |
|---|---|---|
| Threshold | answer shares 0.01%, 1%, 10% | 1% of the visible set |
| Exact k-NN | k = 10 and k = 100 | k = 10 |
| Approximate k-NN | k = 10 | k = 10 |

The three shares show the components at their different strengths. At 0.01% the cluster-level components and the
fixed costs dominate; at 10% almost every row is read some way in, and the levels dominate. An optional extension is
50% on yahoo and LAION, which needs their prep run again for the deeper thresholds (minutes); the randomised levels
and the full-vector step matter most there.

**The fit.** Every arm is fitted from the data alone, by default (ruled). The query sample is an arm on BioCLIP and
LAION, at the fit's default weight of 0.5.

**Which arms run where.** Not a full grid.

| Arms | Datasets | Filters |
|---|---|---|
| Exact ladder and exact leave-one-out (runtime) | all five | none, random-25, region-25 |
| Filter-handling arms (planner off, filter afterwards, compaction, the visible-set estimate) | all five | all five filters |
| Approximate ladder and leave-one-out | all five | none, random-25, region-25; the estimate also on the 1% sets |
| Build arms: PCA, one group, 64 groups, 2,000 per cluster, the compare configuration | all five | none, random-25 |
| Query sample | BioCLIP, LAION | none, random-25 |
| Six deterministic levels; the sub-Gaussian constant | yahoo only | none |
| Build variance: three seeds of the default fit | yahoo only | none |

## 7. Reuse of the compare rows

The compare report's raw rows are not in this tree: `bench/results/compare/` keeps `REPORT.md` and the figures only
(`bench/README.md`, "Results"). The rows are in `~/code/vexact-comp/bench/suite/results/compare/<dataset>/`, with
LIMINAL as `vexact.csv`, one row per query. Those files have uncommitted changes there, which should be the 23
November rerun; that is to be checked before any row is used.

| Rows | Reuse? | Why |
|---|---|---|
| Other systems (faiss flat and its compacted form, Panorama, PDX-BOND, HNSW, ACORN, IVF-Panorama) | Reuse as they are. | Nothing changed. They are reference lines beside the ladder: faiss flat for rung 0, IVF-Panorama for the approximate rung 1. They are not arms. |
| LIMINAL, compare configuration, in-distribution sets | Reuse as the "compare configuration" arm, after a check. | Same reader, same fits, same machine. The check: rebuild from the kept fit and time the unfiltered cells the suite's way. If they are within 5% of the CSV, the remaining cells are reused. If not, the machine has moved and the arm is rerun. |
| LIMINAL, compare configuration, LAION and BioCLIP | Reuse as the "with a query sample, 2,000 per cluster, 64 groups" arm, after the same check. | Those fits used the query sample. |
| The full arm at today's defaults | Must run. | New fits (1,000 per cluster, groups by the rule, no query sample). No row exists. |
| The full arm inside every ablation session | Must run every time. | The ratios are paired. A full row from another day would put the session drift into every ratio. It costs about two minutes a session. |

BioCLIP's rows can be split by query kind from the existing CSV, because the rows are per query and the prep records
each query's kind.

## 8. Cost and order of work

These are estimates from the compare report's cell times and the suite's build logs, not measurements. One query set
is 100 queries and five passes.

| Item | Machine time |
|---|---|
| One runtime arm, threshold and exact k-NN, one dataset (up to 13 cells) | 1.5 min near the full arm; 5 min for scan-like arms |
| One runtime arm, approximate k-NN, one dataset (5 filters, about 30 ψ points) | 2 to 3 min; 8 min for the fixed-count grid |
| Counters pass, calibration and discarded passes | add about half |
| One build: fit and encode on cores 0 to 7 | 1 to 7 min (fit 20 s on glove to 4 min on iNaturalist; encode 15 s to 2.5 min) |
| One build arm with its paired full arm, all query types | about 12 min |

| Block | Per dataset | Five datasets (BioCLIP has 150 queries) |
|---|---|---|
| Exact runtime arms: 17, and 4 on filtered cells only | 1.1 h | 6 h |
| Approximate runtime arms: 13 | 1.1 h | 6 h |
| Build arms: 6 to 8 | 1.3 h | 7 h |
| Extras on yahoo: schedule, constant, three seeds | | 1 h |
| A second session of the cells in the published figures, on another day | | 4 h |
| Pilot | | 1.5 h |
| **Total** | | **about 26 h**, of which about 3 h is builds |

Builds and timing must not overlap (section 9, risk 4), and other sessions use this machine, so in wall-clock terms
this is three or four quiet nights.

**Disk.** 44 GB is free. An index is 0.6 to 4.4 GB, and a fit's cluster-ordered copy of the vectors is 0.3 to 2 GB,
which can be deleted once the index is encoded. Build one variant at a time, time it, delete it and keep its fit's
small files. With the default index kept per dataset, the peak is about 10 GB plus the release build's target. The
driver checks free space before each build and stops under 15 GB.

**Order of work.**

1. **Pilot, with no code change.** Yahoo, then LAION. Build the binary and the bindings at main; make the default fit
   and the index. Then (a) time the full arm the suite's way and compare with the CSV, on a rebuild of the compare
   fit; (b) run the arms that exist today through `dbcmp`, interleaved, with its check that every variant's answer
   equals the first: the planner, the forced index path, `mode=flat`, the scan, `ddec=none`, `noint`, `nogtab`,
   `norepack` and the compacted sessions, unfiltered and under the four filters (the suite's visible sets need
   converting to sorted int32 for it); (c) the earlier approximate reader and ψ = ∞ through the bindings. This gives
   the noise floor on this machine, four rungs of the exact ladder, and three of the four cells of the levels'
   two-by-two.
2. Changes 1 and 6 (plan flags and counters in the bindings), then the driver (11). Repeat the pilot's arms through
   the driver and require the same ratios as `dbcmp` gave.
3. Changes 2 to 5. The exact ladder and the exact leave-one-out on yahoo, then on all five.
4. Build arms on all five. They need no library change, so they can run on nights while step 5 is in review.
5. Changes 7 and 8, after D3. The approximate arms on yahoo and LAION, then on all five.
6. The second session of the headline cells; the report (12).

## 9. Risks to fairness

1. **An off arm that is slower only because its code is less tuned.** `noint` and `nogtab` are the earlier paths, and
   they have not had the kernel work the default path has. They are reported as implementation, with that stated,
   and they stay out of the headline figure (D7). The arms of changes 2 to 5 remove work from the tuned path and add
   no second path. The scan, `mode=flat` and direct reads are tuned paths that the planner uses every day.
2. **An off arm that pays for what it does not use.** Without the randomised levels, groups must not be rotated
   (change 4). Without the support table, the anchor must not be searched (change 2). Each arm's phase profile is
   read once to confirm that the removed component's phases are at zero.
3. **Parameters tuned for the full system.** The planner's rule in rows and the approximate cost model were fitted to
   the full reader. Each off arm is therefore given its best available setting, and so is the full arm. For exact
   arms that is the faster of the planner and the forced index path, per cell. For the arm without randomised levels
   it is the better of the two deterministic schedules that fit under 32 B (16 and 32; the fit's six). For
   approximate arms that change what a read costs (certified widths, the gate always open), the cost constants are
   re-timed with that arm's reader. Arms on one index otherwise share one set of constants, because the constants can
   differ by a factor of 1.5 between opens and that alone moves plans (`research/ann-speedup/REPORT.md`).
4. **Machine state.** A scan is bound by memory bandwidth and the index path mostly by compute, so a build on other
   cores slows the scan more and flatters every ratio against it. No build runs during a timing pass. The calibration
   has a scan part for this reason. The timing core is 11 with its sibling idle, as in the compare run.
5. **Warm cache.** Five back-to-back repetitions keep a small query's clusters in cache, which favours an arm that
   reads little; and at 1% visible the visible vectors (about 15 MB at 768 dimensions) fit in the last-level cache,
   which favours the scan. The pass-wise order removes the first effect. The second is why the 1% filters are not
   judged.
6. **f16 rounding.** Every arm, the scan included, scores the same f16 vectors with the query rounded to f16, so the
   arms agree to the id and the ladder's baseline is LIMINAL's own scan. faiss flat reads f32 vectors, twice the
   bytes, and is shown only as a reference line with that noted.
7. **Build variance.** Arms with another partition (cluster size) differ from the default by the k-means draw as well
   as by the component. Three seeds of the default on yahoo size that, and a cluster-size effect inside the seed
   spread is reported as not resolved. Basis and group arms keep the default's seed and so its partition; the
   driver checks that the cluster sizes match.
8. **The PCA arm changes two things.** `--basis pca` also switches the profile that weights the bit allocation, from
   the query-offset profile to the data-only one (`fit.rs:709`). The earlier study had the same confound. The arm is
   named "PCA basis and data-only profile", which is the plain alternative as shipped. A pure swap needs the profile
   computed in the PCA basis (D6).
9. **Approximate comparisons.** Arms are compared at equal recall, with the interpolated curve and with the grid
   point, on the same queries, as paired ratios. With 100 queries one missed neighbour is 0.001 of recall, so 0.99 is
   reported only where the curve is well above it at the next grid point.
10. **Counters taken while timing.** They are not: the counters pass is separate and untimed.
11. **Known crashes.** `run_cluster` has segfaulted a few times on this machine. A crashed run is repeated, and the
    crash is logged with the arm and the cell.
12. **One machine, one thread, one scale.** The results hold for AVX2, in memory, about a million rows. The write-up
    says so, and says that the gate and the randomised levels matter more with vectors on disk, where this study
    does not look.

## 10. Open decisions for Joe

**Decided by Joe, 27 November 2026.** D1 (c): the full system is the defaults of the unmerged ref
(`claude/youthful-babbage-fposcj`) once merged. D3 (c): merge that ref first, then run every query type on it. D4 (c)
for now, three datasets (BioCLIP, LAION, yahoo), and (b), all eight, later. D6 (b): PCA and an identity basis. D8 (c):
session compaction is left out. D2, D5 and D7 are not yet decided; the recommendations below stand until they are.

That ref is still in progress and sets the intended defaults when it is done, so the study's runs wait for it to
finish and merge.

**D1. Which configuration is "the full system"?**
(a) Main's defaults today, fitted from the data alone. The compare configuration runs as one extra arm.
(b) The compare report's fits (2,000 per cluster, 64 groups, the query sample on LAION and BioCLIP). Today's
defaults run as arms.
(c) Wait for the unmerged ref, then its defaults.
Recommendation: (a). It is what `create` gives a user, and it follows the data-only ruling. The cost is that the
headline numbers will not be the compare report's; the extra arm shows the difference, and its rows are mostly
reused.

**D2. The shape of the study.**
(a) Leave-one-out only. (b) A ladder only. (c) Leave-one-out as the result, a ladder as the figure, and two-by-two
tables for five pairs.
Recommendation: (c). Most both-off arms are ladder rungs already, so the pairs add well under a tenth to the
machine time.

**D3. The approximate part, given the unmerged one-price stop.** That change replaces the order and the stop for
unfiltered queries, which are two of the components to be ablated.
(a) Run the approximate arms on main's reader now.
(b) Run threshold and exact k-NN now; hold the approximate arms until the one-price stop is adopted or dropped; take
`opts.rs` from the ref for the switches either way.
(c) Merge the ref first, then run everything on it.
Recommendation: (b). The exact results do not depend on the ref, and an approximate ablation of a stop that is about
to be replaced would be out of date as soon as the replacement merged.

**D4. Datasets.**
(a) Five: BioCLIP, LAION, yahoo, iNaturalist, glove. (b) All eight, about 12 hours more. (c) Three: BioCLIP, LAION,
yahoo, about 8 hours less.
Recommendation: (a).

**D5. Timing order for the ratios.**
(a) The suite's: each query five times back to back, arms one after another.
(b) Five passes, arms rotated within each, a calibration around each; the same statistic.
Recommendation: (b), with the full arm also timed as (a) once per dataset to tie it to the compare rows.

**D6. The "no learned basis" arm.**
(a) PCA with the data-only profile, as shipped. (b) Also an identity basis, a small change to both fits. (c) Also a
PCA arm with the query-offset profile, so that the basis is swapped alone.
Recommendation: (a) and (b). Identity is the baseline a reader expects, and PCA is the one a simpler system would
ship. (c) answers a finer question than the write-up needs.

**D7. Integer evaluation, combined tables, re-packing.** Their off arms are older, less tuned code.
(a) Publish each as a component. (b) Publish one line, "how the levels are evaluated", with the caveat. (c) Keep
them internal.
Recommendation: (b).

**D8. Session compaction.** It is ruled a default for sessions and is not wired into the bindings, so the benchmarked
system does not have it.
(a) Measure it as an "on" arm through `dbcmp`, and report it as built and not yet the default. (b) Wire it in first
and make it part of the full arm. (c) Leave it out.
Recommendation: (a).
