# 00. Headroom audit: where an approximate k-NN query's work goes, and how far each part is from an oracle

24 November 2026. A reading pass over the recorded measurements. Nothing was built or run against data; the only
computations are interpolations and arithmetic on recorded figures, and one evaluation of a proved floor (§2.5). The
scripts are in the session's scratchpad (`budget.py`, `kernel.py`, `derive.py`, `floor.py`) and are not part of the
repository.

**The question.** Before new mathematics is proposed for "fewer clusters" or "fewer rows", where does the work of an
approximate k-NN query go, and how far is each part from the best any method could do?

**The answer in five lines.**

1. At 1M rows a query to recall 0.9 to 0.95 at k = 10 reads 4 to 75 clusters of about 2,000 rows, that is 8,000 to
   163,000 rows (0.8% to 14% of the corpus), to find 10. Every row of every cluster read is touched at the first level
   or scored outright.
2. The **clairvoyant order** over whole clusters (which no policy can compute) needs 1.7 to 5.5 times fewer rows at
   recall 0.9 and 2.6 to 8.8 times fewer at 0.95. The built order and stop sit within 0.96 to 1.18 of the best that a
   (μ_c, σ_c) order with a fixed count reaches, so what is left at the cluster level is information the mean and spread
   do not carry, not tuning.
3. The same clairvoyant order over cells of about 31 rows needs a further 21 to 36 times fewer rows. So by its ceiling,
   **"fewer rows per cluster read" is a larger prize than "fewer clusters"**, and it is the one that grows with N,
   because the build rule grows the cluster as √N while the answer stays in a handful of small cells.
4. **"Fewer bytes per row" has mostly been taken**: statistical widths cut bytes 5 to 10 times unfiltered. After them
   the stored vectors are 2% to 17% of a query's bytes at 1M, and the first-level pass over every row of a read
   cluster is what remains (60% to 87% of bytes at 1B in the model).
5. At recall 0.9 to 0.95 the built stop reads between 1.2 times more and 1.9 times fewer rows than a fixed cluster
   count, depending on the dataset, and no oracle for a mean recall is on record. At 0.98 to 0.99 a per-query oracle
   stop reads 1.4 to 4.4 times fewer rows in the idealised replay. High recall is where the stop has headroom.

The headline table is §2.1. The ranking is §3, the scaling §4, the missing measurements §5, and the places where two
sources disagree §6.

## 0. Conventions

**Tags.** Every figure carries the tag its source gives it ([measured], [model], [computed], [conjecture], and so on,
as `theory/README.md` defines them). No tag is upgraded. Three marks of mine are added where I did something to a
recorded figure. They are not status tags, and a figure that carries one is no stronger than its inputs:

- ‹interp.›: I interpolated between the grid points of the source (log-linear in the counts against recall, between
  the two dial values that bracket the target recall).
- ‹arith.›: arithmetic of mine on recorded figures (a ratio, a product with a recorded size).
- ‹inferred›: a reading of mine that the source does not state.

**Symbols** are those of `theory/00-notation.md`: N rows, n dimensions, K clusters, G groups, n̄ = N/K, μ_c, σ_c(q),
τ_k the true k-th best score, t̂ the running k-th best, ψ the caller's multiplier, ϑ the share of a cluster's score
variance that a level explains, u and v the exponents of the law of the read (rows ∝ n̄^u·N^v).

**Recall** is mean recall@10 over the query set unless said. **Rows read** means the rows of the clusters visited
(every one of them is either scored from its stored vector or scanned at the first level).

**The instruments.** The figures come from different builds, datasets and query sets, and they are not
interchangeable. Each is named by its number below.

| | Instrument | Source | Data | Build / date | Tag |
|---|---|---|---|---|---|
| I1 | The library's own approximate k-NN, timed: recall, rows, µs, clusters visited (direct / index path), groups opened, spreads computed, per ψ | `research/visit-order/results/stop-and-width/timing/ab-knn-<dataset>-<build>.txt` (summarised in `stop-and-width/summary.txt`; `PLAN.md`, Progress) | eight datasets, 100 queries, k = 10, five visible sets | `b87f151` (pooled stop, certified widths), `370580d` (rule 1: derived ρ) | [measured] |
| I2 | The reader study: the library's `KnnReader` forced onto the index path, rows entering each level, bytes by part | `research/visit-order/hierarchy/layered/results/kernel_tables.md`; `hierarchy/layered.md` §5.4 | glove, yahoo, LAION with OOD queries (text prompts); 100 queries | 20 November, two deterministic levels (16, 32 B) | [measured] |
| I3 | Replay B: a replay on per-row dumps with a running k-th best; rows per stage, bytes by part | `hierarchy/layered/results/cascade_tables.md`; `hierarchy/layered.md` §5.2 | the same three | 20 November | [measured] |
| I4 | Replay A: rows to a recall on nested subsamples, exact σ_c, the same number of clusters for every query | `hierarchy/layered.md` §2; `theory/06-approximate.md` §6.11 | glove, yahoo, LAION text, sift; 1,000 queries | - | [measured] |
| I5 | The order replay with a clairvoyant arm: share of rows to a mean recall, every query the same number of rows, exact search inside | `research/visit-order/hierarchy/theory/out_<dataset>.txt` (`hier.py`); `hierarchy/theory.md` §3.5, §4.1, §7.1 | glove (K 592), yahoo (K 339), LAION text (K 500); 100 queries | - | [measured] |
| I6 | The idealised stop replay: whole clusters, order μ_c + 3σ_c with exact σ_c, every unread cluster priced | `theory/program/approximate/out/tables.md` T7; `program/approximate/CLAIMS.md` A2.6; `scripts/replay_np.py` | yahoo, LAION text, glove; 100 queries | - | [measured] |
| I7 | The width dumps: a replay against the final k-th best over each query's first 20 or 30 clusters | `theory/program/LOG-2026-11-21.md` (four sections on the level width); `program/approximate/dial_laws_*.txt`, `dial_replay_*.txt` | iNaturalist (12 groups, 1 group), yahoo, LAION text (64, 8 groups) | 21 November | [measured, by the visit-order session] |
| I8 | The exact path on nested subsamples | `theory/04-cost-laws.md` §4.4 | 1M BioCLIP-2, n = 768, K = N/1,000; 369 OOD and 100 item queries (held out) | - | [measured] |
| I9 | The earlier approximate mode, counted | `research/design-studies/annideas/REPORT.md` | 1M BioCLIP-2, 1,000 clusters, 150 queries | 14 November, six deterministic levels | [measured] |
| I10 | The compare suite, timed against other systems | `bench/results/compare/REPORT.md` | eight datasets | 23 November | timings, generated by `report.py` |
| I11 | A phase profile of the approximate reader | `research/visit-order/results/consolidated-final/profile-<dataset>.txt` | glove, yahoo, LAION | an earlier build (see §6, item 2) | [measured] ‹inferred: the file carries no tag› |

Two points about the instruments matter throughout.

- **The worked example of the notes (BioCLIP-2, K = 999, G = 64, six deterministic levels) is not the index the
  approximate measurements were made on.** The suite's fits have K = 500 (BioCLIP, LAION, sift), 339 (yahoo), 592
  (glove), 250 (iNaturalist), 672 (arxiv), 380 (landmark), all near 2,000 rows a cluster, and the builds measured in
  I1 to I3 have **two** deterministic levels ending at 16 and 32 B (`hierarchy/layered.md` §5.1), not the six of
  `00-notation.md` §0.2. A budget "per level" below is therefore a budget for the 16 / 32 B schedule.
- **BioCLIP's suite queries mix kinds**: 50 held-out images, 50 text prompts and 50 text prompts "in sample"
  (`bench/bioclip/prep.py`, header), and I1's logs do not split them. BioCLIP's figures below are for that mixture.
  The only clean OOD case in the approximate measurements is LAION with text prompts.

## 1. The work budget

### 1.1 Clusters and rows, eight datasets (I1)

Unfiltered, k = 10, the pooled stop with certified level widths (`b87f151`). All figures [measured] ‹interp.› from
the per-ψ rows of each log. "Path" is the share of the clusters visited that were read directly (every row scored
from its stored vector) rather than on the index path.

| Dataset (n, K) | Recall 0.9: clusters, rows, µs | Recall 0.95: clusters, rows, µs | Recall 0.99: clusters, rows, µs | Groups opened, σ_c computed at 0.95 | Path at 0.95 |
|---|---|---|---|---|---|
| BioCLIP-2 (768, 500), mixed queries | 4.2; 8,145; 440 | 6.2; 11,947; 624 | 14.9; 26,698; 1,091 | 1.1; 13 | 30% direct |
| LAION text (512, 500), OOD | 14.0; 29,395; 1,141 | 26.3; 54,337; 1,974 | 110.6; 219,517; 6,831 | 8.7; 33 | 11% direct |
| yahoo (384, 339) | 6.3; 12,883; 555 | 11.9; 24,119; 808 | 35.6; 71,261; 1,732 | 5.9; 19 | 4% direct |
| glove (100, 592) | 34.5; 77,897; 600 | 74.9; 163,082; 1,200 | 228.6; 476,510; 6,119 | 0; 83 | all direct |
| iNaturalist (2,048, 250) | 4.0; 9,171; 1,033 | 6.4; 14,626; 1,532 | 15.5; 34,764; 2,798 | 0.5; 14 | 63% direct |
| arxiv (768, 672) | 7.0; 14,455; 819 | 12.9; 26,798; 1,299 | 40.4; 82,817; 3,134 | 3.0; 20 | 28% direct |
| landmark (768, 380) | 4.2; 10,155; 555 | 6.5; 16,104; 719 | 23.8; 56,248; 2,102 | 1.4; 14 | 35% direct |
| sift (128, 500), L2 | 7.4; 16,585; 204 | 14.1; 31,240; 360 | 46.6; 98,218; 1,113 | 0; 22 | all direct |

Read as shares: at recall 0.95 the query reads 1.2% (BioCLIP), 5.4% (LAION text), 3.6% (yahoo), 13.8% (glove) and
3.1% (sift) of the corpus ‹arith., with N = 1,000,448, 677,305, 1,183,514 and 1,000,000 from I5 and
`hierarchy/layered.md`; BioCLIP taken as 1M›. At 0.99, glove reads 40% and LAION text 22%.

With rule 1 (`370580d`, the derived ρ at the levels) the same logs give, at recall 0.95: BioCLIP 6.5 clusters and
517 µs; LAION 30.8 and 1,395 µs; yahoo 12.7 and 541 µs; iNaturalist 10.3 and 2,101 µs; arxiv 24.3 and 1,344 µs;
landmark 9.8 and 813 µs; glove and sift unchanged (they are read directly) [measured] ‹interp.›. Rule 1 lowers the
time on LAION, yahoo and BioCLIP and **raises the clusters read**, because the levels now miss neighbours and one dial
buys the recall back with clusters: 1.17 times the clusters on LAION, 1.6 on iNaturalist, 1.9 on arxiv ‹arith.›.

Under the suite's visible sets (`b87f151`, recall 0.95) [measured] ‹interp.›:

| Dataset | random-25: clusters, visible rows read | region-25 | random-1 | region-1 |
|---|---|---|---|---|
| BioCLIP-2 | 5.7; 2,715 | 9.1; 7,097 | 3.6; 212 | 5.1; 3,321 |
| LAION text | 36.8; 18,791 | 70.7; 36,495 | 46.4; 1,511 | 24.9; 4,755 |
| yahoo | 14.0; 7,152 | 32.2; 16,053 | 24.8; 675 | 13.5; 3,606 |
| glove | 62.8; 34,402 | 88.8; 49,993 | 74.9; 2,484 | 35.1; 6,304 |

Under random-1 the query visits as many clusters as unfiltered or more (BioCLIP excepted) and reads about 30 to 60
visible rows in each ‹arith.›.

### 1.2 Rows surviving each level (I2, I3)

The reader study (I2) puts every cluster on the index path, so it shows what the levels do. Unfiltered, recall 0.95,
[measured] ‹interp.›. "Rows entering" is per query; the levels end at 16, 32, 56, 80 B on glove and at 16, 32, 56, 96,
160, 256 B on LAION and yahoo.

| Dataset, widths | Clusters | Rows entering 16 B / 32 B / 56 B / next / … | Stored vectors |
|---|---|---|---|
| glove, certified | 85.1 | 198,685 / 150,171 / 18,452 / 2,214 | 1,166 |
| glove, statistical (rule 1) | 87.7 | 204,362 / 4,871 / 1,973 / 1,205 | 1,053 |
| LAION text, certified | 46.7 | 95,596 / 95,431 / 94,462 / 88,019 / 15,332 / 1,623 | 1,629 |
| LAION text, statistical | 95.9 | 194,465 / 5,387 / 3,213 / 2,744 / 1,682 / 900 | 1,381 |
| yahoo, certified | 12.0 | 24,695 / 22,787 / 16,982 / 8,937 / 1,728 / 569 | 1,089 |
| yahoo, statistical | 13.8 | 28,296 / 2,477 / 2,045 / 1,824 / 1,034 / 369 | 1,037 |

Four readings.

- **Certified widths drop almost nothing before the randomised levels on OOD queries.** On LAION text 99.8% of the
  rows offered enter the 32 B level and 92% enter the 96 B level. `theory/06-approximate.md` §6.12 gives the cause:
  the certified half-width is 4.3, 6.2 and 10.0 times σ_c (glove, yahoo, LAION text) [measured].
- **Statistical widths stop most rows at the first level.** The share entering the 32 B level at recall 0.95 is 2.4%
  (glove), 2.8% (LAION) and 8.8% (yahoo) ‹arith.›, the first cluster included; in the marginal clusters read at recall
  0.99 "97 to 99.5% of their rows stop at the first level" (`hierarchy/layered.md` §5.4) [measured].
- **About 1,000 to 1,600 stored vectors are a floor that does not depend on the dial.** It is the reader's handling of
  the first cluster, "which leaves about 1,000 rows of the first cluster to score" (`hierarchy/layered.md` §5.1)
  ‹inferred that this is the whole floor›. Replay B's rule seeds from 2k + 8 = 28 rows instead (§4.5 there), and its
  stored vectors at recall 0.95 are 397, 328 and 1,802 (glove, yahoo, LAION) [measured].
- **The 16-bit key removes no row in the approximate mode.** In replay B "rows offered", "in the key's range" and
  "scanned at 16 B" are equal at every dial on LAION and yahoo, and differ by 2 rows in 208,304 on glove at ψ = 4.5
  (`cascade_tables.md`, the per-ψ tables) [measured] ‹inferred from the columns›. At a k-NN threshold the certified
  key range is the whole cluster.

### 1.3 Bytes by phase (I3, I2)

Replay B, unfiltered, recall 0.95, k = 10, MB per query (`hierarchy/layered.md` §5.2, "Parts of the statistical
rule's bytes") [measured]. The sources' parts are centres, σ_c ("sigmas"), codes (the 16 and 32 B levels; a first-level
row is 18.5 B and holds the 2-byte key), stored vectors, group setups and per-cluster tables. The randomised levels are
not read by this rule.

| | Centres and σ_c (the ordering) | Codes: key and deterministic levels | Stored vectors | Group setups | Tables | Total | Direct reads, total | Certified levels, total |
|---|---|---|---|---|---|---|---|---|
| glove (n 128 padded) | 0.08 + 0.17 | 3.46 | 0.10 | 0.33 | 0.47 | 4.61 | 46.52 | 10.68 |
| yahoo (n 384) | 0.13 + 0.16 | 0.67 | 0.25 | 1.23 | 0.11 | 2.54 | 23.32 | 9.74 |
| LAION text (n 512) | 0.26 + 0.58 | 2.53 | 1.85 | 5.23 | 0.39 | 10.83 | 78.90 | 81.16 |

As shares ‹arith.›: the ordering is 5%, 11% and 8% of the statistical rule's bytes; the codes 75%, 26% and 23%; the
stored vectors 2%, 10% and 17%; the group setups 7%, 48% and 48%. So at 1M and n ≥ 384 **the largest single term is
neither rows nor clusters but the n² bytes of each group's basis product**, as `hierarchy/layered.md` §5.2 says.

The reader study (I2) at the same recall, with the randomised levels read ("statistical") and with stored vectors
after the 32 B level ("two levels"), MB as codes / vectors / group setups / tables, [measured] ‹interp.›:

| | Direct | Certified | Statistical | Statistical, two levels |
|---|---|---|---|---|
| glove | 51.1 | 6.78 / 0.30 / 0.74 / 1.31 = 9.41 | 3.96 / 0.27 / 0.75 / 1.35 = 6.63 | 3.86 / 0.51 / 0.33 / 0.54 = 5.54 |
| LAION text | 98.9 | 11.01 / 1.67 / 8.06 / 2.30 = 23.80 | 4.10 / 1.41 / 13.93 / 4.72 = 25.27 | 3.69 / 3.29 / 6.34 / 0.59 = 15.02 |
| yahoo | 19.2 | 1.88 / 0.84 / 2.00 / 0.59 = 5.58 | 0.81 / 0.80 / 2.25 / 0.68 = 4.80 | 0.56 / 1.57 / 1.03 / 0.08 = 3.52 |

(The totals include centres and σ_c.) On LAION text the statistical rule at one dial reads **more** bytes than the
certified one at recall 0.95 (25.3 against 23.8 MB), because it needs twice the clusters and so twice the groups; only
the two-level form, which skips the rotations, gains.

### 1.4 Time by phase (I11)

An earlier build, unfiltered, ψ = 4.5 (between recall 0.9 and 0.95 on LAION in that build), median µs over 100
queries [measured]:

| | Total | Centres | σ_c | Order and choice | Groups | Stored vectors | Rest (index-path rows) |
|---|---|---|---|---|---|---|---|
| glove | 2,634 | 7.9 | 39.8 | 33.7 | 0 | 2,528 | 25 |
| yahoo | 565 | 10.7 | 8.5 | 10.7 | 30.3 | 318 | 187 |
| LAION text | 2,822 | 21.7 | 45.3 | 26.0 | 186 | 1,288 | 1,255 |

The ordering (centres, σ_c, order, choice) is 3% to 5% of the time unfiltered and the rows 89% to 97% ‹arith.; the
medians of the phases do not sum to the median total›. Under random-1 at the same ψ the ordering is 116 of 499 µs on
glove and 526 of 1,217 µs on LAION ‹arith.›, which is the regime where `theory/06-approximate.md` §6.11 says the
centre scan and per-cluster overhead dominate.

A whole cluster read on the index path costs about 40 µs on LAION and 31 µs on yahoo in the merged build
(`program/LOG-2026-11-21.md`, "The offset dial, timed") [measured, by the visit-order session], about 20 and 16 ns a
row ‹arith. at 2,000 rows›.

### 1.5 What the sources do not have

Stated plainly, since a list of missing figures is a result:

- **No per-level row counts and no byte split for BioCLIP-2, iNaturalist, arxiv, landmark or sift** in the
  approximate mode at any current build. I1 has rows, clusters and µs only. The only BioCLIP per-level counts are I9's,
  on an older mode with six deterministic levels (k = 100, 64 clusters: 54,282 rows touched, 34,344 reach 66 B, 3,548
  stored vectors) [measured].
- **No per-level row counts for the builds after 20 November** (`370580d`, the sampled width, the width W), except
  "rows past the deterministic levels" in I7's replays, which cover each query's first 20 or 30 clusters only.
- **No budget for the six-level schedule of the notes' worked example** in the approximate mode.
- **No split of BioCLIP's approximate figures by query kind.**
- **No count of the clusters that hold a true neighbour** (§2.2 infers it).
- **No count of the rows whose true score reaches the running t̂ when they are read**, which is what a level with exact
  widths would pass.

## 2. Oracle gaps

### 2.1 The headline table

Unfiltered, k = 10, about 2,000 rows a cluster, 1M rows. "Factor" is built over oracle.

| Component | Built | Oracle or reference | Factor | Source, tag |
|---|---|---|---|---|
| Cluster order, recall 0.9 | exact-σ order μ_c + ψσ_c at its best ψ: 5.86%, 1.82%, 2.67% of rows (glove, yahoo, LAION text) | clairvoyant order: 1.07%, 1.06%, 0.85% | 5.5, 1.7, 3.1 | I5 [measured]; ratios ‹arith.› |
| Cluster order, recall 0.95 | 11.66%, 3.71%, 5.17% | 1.33%, 1.45%, 1.11% | 8.8, 2.6, 4.7 | I5 [measured]; ‹arith.› |
| The library against the exact-σ order at a fixed count | 77,897 / 12,883 / 29,395 rows at 0.9; 163,082 / 24,119 / 54,337 at 0.95 (I1) | 69,354 / 12,327 / 26,712; 137,998 / 25,128 / 51,723 (I5) | 1.12, 1.05, 1.10; 1.18, 0.96, 1.05 | [measured] ‹interp., arith., two instruments› |
| The stored rank-16 Σ_c against the exact one, ζ-order, recall at 1.6% of rows scanned | .856 (LAION text), .906 (LAION images, held out) | .862, .929 | 0.006 and 0.023 of recall; no figure in rows is on record | `06-approximate.md` §6.7; `research/visit-order/README.md`, finding 3 [measured] |
| Stop, recall 0.9 to 0.95, real reader | the pooled stop | the same number of clusters for every query | 0.73 to 1.87 (fixed count's rows over the stop's; below 1 on arxiv, iNaturalist, glove, sift) | `program/LOG-2026-11-21.md`; `06-approximate.md` §6.9 [measured, by the visit-order session] |
| Stop, recall 0.99, idealised replay | 55,629 / 172,053 / 515,945 rows (yahoo, LAION, glove) | a per-query stop at the cluster where the query holds all ten: 28,553 / 54,652 / 118,228 (and it delivers recall 1.0) | 1.9, 3.1, 4.4 | I6, T7 [measured]; ‹arith.› |
| Answer's footprint | 4 to 75 clusters read at recall 0.9 to 0.95 (I1) | about 4 to 8 clusters' worth of rows hold the answer (§2.2) | 1.5 to 10 | ‹inferred› from I5 |
| Rows per cluster read, recall 0.9 | the whole cluster, 2,000 rows | clairvoyant over 125-row cells: 0.10%, 0.13%, 0.10% of N; over 31-row cells: 0.03%, 0.04%, 0.04% | 8 to 11, then 21 to 36 against the clairvoyant over clusters | I5; `hierarchy/theory.md` §4.1 [measured]; ‹arith.› |
| Level widths, rows entering the 32 B level, recall 0.95 | certified: 150,171 / 22,787 / 95,431 (glove, yahoo, LAION) | statistical (rule 1): 4,871 / 2,477 / 5,387 | 31, 9, 18 (taken by `370580d`) | I2 [measured] ‹interp., arith.› |
| Level widths, rows past the deterministic levels at 0.9 of the true ten kept | derived ρ: 253, 1,144, 81, 518, 890; width W1: 125, 428, 75, 363, 670 | exact widths at the final threshold: the 9 kept neighbours | 8 to 74 for W1 | I7 [measured, by the visit-order session]; the oracle is by the replay's definition ‹inferred› |
| Bytes per row, recall 0.95 | direct reads 46.5 / 23.3 / 78.9 MB | statistical widths 4.61 / 2.54 / 10.83 MB | 10.1, 9.2, 7.3 (taken) | I3 [measured] |
| Exact path, first pass, 1M BioCLIP-2 | range and table leave 69.1% (OOD) and 9.3% (item) of rows undecided | exact cluster extremes: 0.30% and 0.32% | 230 and 29 | I8 [measured]; ‹arith.› |

### 2.2 The cluster order, and the answer's footprint

**The clairvoyant order** ranks clusters by the realised N_c/n_c. It is a ceiling "which no policy can compute"
(`06-approximate.md` §6.1). I5 measures it with every query reading the same share of rows, exact search inside:

| Share of rows (%) to mean recall 0.8 / 0.9 / 0.95, k = 10 | glove | yahoo | LAION text (OOD) |
|---|---|---|---|
| centre score μ_c | 3.34 / 8.51 / 15.49 | 1.12 / 2.35 / 4.28 | 2.27 / 6.13 / 11.40 |
| `spread`, ξ′ = 0.4 | 2.25 / 6.51 / 12.56 | 1.06 / 2.49 / 4.27 | 1.77 / 4.06 / 7.45 |
| μ_c + ψσ_c, exact σ_c, best ψ | 2.26 / 5.86 / 11.66 | 0.88 / 1.82 / 3.71 | 1.32 / 2.67 / 5.17 |
| ζ-order, exact σ_c, true τ_k | 2.20 / 5.93 / 11.61 | 0.93 / 1.83 / 3.76 | 1.33 / 2.75 / 5.54 |
| clairvoyant | 0.72 / 1.07 / 1.33 | 0.63 / 1.06 / 1.45 | 0.58 / 0.85 / 1.11 |
| the same at k = 100: exact σ_c, then clairvoyant | 3.31 / 8.54 / 15.94, then 2.10 / 4.17 / 6.15 | 1.35 / 2.96 / 5.41, then 1.16 / 2.19 / 3.48 | 1.73 / 4.12 / 7.94, then 1.29 / 2.51 / 3.90 |

[measured] (`hierarchy/theory/out_<dataset>.txt`, section A).

- **The gap widens with recall**: 3.1 / 5.5 / 8.8 (glove), 1.4 / 1.7 / 2.6 (yahoo), 2.3 / 3.1 / 4.7 (LAION text) at
  0.8 / 0.9 / 0.95 ‹arith.›. The clairvoyant order reaches recall 0.985, 0.966 and 0.989 at 1.6% of the rows (same
  files), so at recall 0.99 the gap is of the order of 10 to 25 times on LAION text and glove against I1's 22% and 40%
  ‹arith., coarse: the files do not print the clairvoyant share at 0.99›.
- **It shrinks with k**: 2.0, 1.35 and 1.6 at recall 0.9 for k = 100 ‹arith.›.
- **Telling the order τ_k buys nothing** (the ζ-order row), and model, running and true τ_k are within 0.005 in recall
  (`06-approximate.md` §6.7) [measured].
- **Every (μ, σ) order is about equally far from it**: "Every order built from (μ, σ) stays about as far from the
  clairvoyant order (.97 to .99 at 1.6%)" (`06-approximate.md` §6.7) [measured].
- **The library is at the (μ, σ) limit.** Its rows at recall 0.9 and 0.95 are 0.96 to 1.18 of the exact-σ order's
  with a fixed count (§2.1), within or close to the 10% noise of 100 queries.

**In the Gaussian tree model the built order is already at or below the best static rule.** With the three fits'
measured variance shares (ϑ = 0.36 to 0.45 at the cluster level), the least expected rows of a rule that knows every
centre value and not τ_k are 29,600, 29,900 and 67,700 at recall 0.9 (yahoo, LAION, glove) [computed], against
13,800, 29,400 and 67,500 measured for μ + 3σ with a fixed count [measured] (`program/approximate/CLAIMS.md` A1.9;
`out/topk_model_fits.txt`). The data are easier than the model on yahoo and equal to it on LAION and glove. So the
model offers no further gain from centre values and spreads at the cluster level: what the clairvoyant has is the
realisation, which the model treats as noise.

**How much of the clairvoyant gap is attainable is not known.** `hierarchy/policy.md` §11.5 splits it into the
realisation (which units happen to hold the k rows; irreducible), the shape of a unit's tail towards q, and effects
of the unit. In a simulation with independent rows the clairvoyant plan is 0.88 of the plan with true rates at recall
0.9 [model], and that note judges the realistic target to be "1.4 to 2 times fewer rows than the sub-cluster arms'
cheap spreads give, … not the 3 to 7 times of the clairvoyant". That judgement is the source's, not a measurement.
`06-approximate.md`, Open, item 2 ("the size of the adaptivity gap on real data") and item 3 are this question.

**The answer's footprint.** No source counts the clusters that hold a true neighbour unfiltered. Three figures bound it.

- The clairvoyant order reaches mean recall 0.9 at 12,664, 7,179 and 8,504 rows and 0.95 at 15,741, 9,821 and 11,105
  rows (glove, yahoo, LAION text) ‹arith. on I5›, that is 3.6 to 6.3 and 4.9 to 7.9 clusters' worth of rows ‹inferred:
  clusters are near 2,000 rows but not equal›.
- Under the visible sets I5 prints the count: the clairvoyant order probes 7, 6 and 7 clusters at recall 0.9 under
  random 1% and 6, 4 and 5 under random 25%, where the `spread` order probes 108, 23, 48 and 46, 12, 26 [measured]
  (`out_<dataset>.txt`, section F, "units probed at .9").
- On 1M BioCLIP-2 with 1,000-row clusters "at k = 10 the matches sit in 2 or 3 clusters of 1,000 at every N", and the
  rows in clusters holding both a match and a non-match are 0.30% (OOD) and 0.32% (item) of the corpus
  (`04-cost-laws.md` §4.4) [measured].

So the footprint is about 3 to 8 clusters, against 4 to 75 read at recall 0.9 to 0.95 (I1): a factor from about 1.5
(BioCLIP, iNaturalist, landmark) to about 10 (glove) ‹inferred, across datasets and instruments›.

### 2.3 The stop

- **On the real reader** the pooled stop against the same number of clusters for every query, in the library's own
  order, k = 10, 100 queries: the fixed count's rows over the stop's at recall 0.9 / 0.95 / 0.98 / 0.99 are 1.07 / 1.05
  / 1.11 / 1.06 on LAION, 1.42 to 1.87 on yahoo, landmark and BioCLIP, 0.82 / 0.83 / 0.75 / 0.73 on arxiv and 0.82 to
  0.89 on glove, with iNaturalist and SIFT also below 1 (`program/LOG-2026-11-21.md`, "The fixed-cluster-count
  replay on the real reader") [measured, by that session; the logs are outside this repository].
- **In the idealised replay** (I6, unfiltered, rows at mean recall 0.9 / 0.95 / 0.98 / 0.99) [measured]:

  | | Built stop, idealised | Fixed count | Oracle per-query stop (every query ≥ target) |
  |---|---|---|---|
  | yahoo | 10,842 / 24,542 / 39,194 / 55,629 | 12,551 / 23,368 / 51,890 / 91,734 | 14,573 / 28,553 / 28,553 / 28,553 |
  | LAION text | 26,169 / 50,340 / 122,721 / 172,053 | 27,658 / 48,331 / 94,075 / 138,601 | 25,684 / 54,652 / 54,652 / 54,652 |
  | glove | 91,257 / 170,370 / 356,695 / 515,945 | 69,380 / 137,944 / 242,548 / 372,863 | 58,163 / 118,228 / 118,228 / 118,228 |

  The oracle stops each query at the first cluster where its own recall reaches the target
  (`program/approximate/scripts/replay_np.py`, lines 399 to 405), so for targets above 0.9 it reads until the query
  holds all ten and delivers recall 1.0. It is **not** the best stop for a mean recall: at 0.9 it reads more than the
  built stop on yahoo. Two things follow ‹arith.›. A stop that knew when each query was complete would deliver recall
  1.0 for about what the built stop pays for 0.95 (1.16, 1.09 and 0.69 of it). And at 0.98 and 0.99 it reads 1.4 to
  3.0 and 1.9 to 4.4 times fewer rows than the built stop, and 2.5 to 3.2 times fewer than a fixed count at 0.99.
- **In the model the stop is worth about a tenth.** The static optimum is 0.89 to 0.93 of the same-count rule's rows
  at recall 0.9 and 0.95 on the three fits' trees [computed] ‹arith.› (`out/topk_model_fits.txt`, "static" against
  "same count").
- **On 1M BioCLIP-2** (I9, 16-way sub-clusters, recall 0.99, items read): fixed probe count 25,889, a fitted stop
  21,944, a per-query oracle 5,886 at k = 10 (4.4 times); 36,997 / 23,298 / 18,207 at k = 100 (2.0 times) [measured].

So at recall 0.9 to 0.95 the stop's headroom is not established: on the real reader the built stop reads between 1.2
times more and 1.9 times fewer rows than a fixed count ‹arith. on the ratios above›, and the oracle on record is not
the right reference for a mean recall. At recall 0.98 and above the per-query oracle is 1.4 to 4.4 times below the
built stop on three datasets (and 4.4 times below a fixed count on BioCLIP at k = 10), in idealised replays.

### 2.4 Rows per cluster read

Every row of a read cluster is touched. Splitting clusters is the measured way to touch fewer.

| Share of rows (%) to recall 0.9, k = 10 (I5; `hierarchy/theory.md` §4.1) | glove | yahoo | LAION text |
|---|---|---|---|
| clusters: `spread`, then exact σ | 6.51, 5.86 | 2.49, 1.82 | 4.06, 2.67 |
| 16 cells a cluster (about 125 rows): `spread`, then exact σ of the cell | 2.87, 2.05 | 0.70, 0.48 | 1.89, 0.93 |
| 64 cells a cluster (about 31 rows): `spread`, then exact σ | 2.63, 1.15 | 0.43, 0.22 | 1.23, 0.36 |
| clairvoyant over clusters / 16 cells / 64 cells | 1.07 / 0.10 / 0.03 | 1.06 / 0.13 / 0.04 | 0.85 / 0.10 / 0.04 |

[measured]. In rows per query ‹arith.›: the clairvoyant over 125-row cells reads about 1,200, 900 and 1,000 rows and
over 31-row cells about 360, 270 and 400, against 69,400, 12,300 and 26,700 for the cluster order with exact σ.

- **Demonstrated**: 16 cells a cluster cut rows 2.3, 3.6 and 2.1 times with a key that needs no new state and 2.9 to
  3.8 times with the cell's exact spread (`06-approximate.md` §6.23) [measured]; 1.9 to 3.7 times on BioCLIP-2 (I9)
  [measured]. With 64 cells and the exact spread, 5.1, 8.3 and 7.4 times ‹arith.›.
- **Ceiling**: the clairvoyant order over 16 cells needs 8 to 11 times fewer rows than the clairvoyant over clusters,
  and over 64 cells 21 to 36 times fewer ‹arith.›. "The practical keys realise a fifth to two fifths of that"
  (`hierarchy/theory.md` §4.1).
- **Finer cells and a better cluster order are one prize at two grains.** The cell order with exact spreads at 16
  cells reads 0.45 to 1.9 times the rows of the clairvoyant order over whole clusters ‹arith.›
  (`hierarchy/policy.md` §11.5 says the same in words). The two factors must not be multiplied as if independent.
- **What it costs.** Clusters and groups opened rise by up to 1.7 and 1.6 times (`06-approximate.md` §6.23)
  [measured]. In time only the contiguous layout gains, 0.65 to 0.82 of the library's time on dense sets, and it costs
  the exact queries 2% to 17% (same section) [measured]. Sub-clusters are shelved at 1M.
- **In the model**, 125-row leaves lower the static optimum 2.1 to 2.4 times and 31-row leaves a further 1.4 to 2.1
  times (`program/approximate/CLAIMS.md` A1.9) [model]; measured, the rows fall more than the model on all three.

### 2.5 Level widths, and bytes per row

Three references, from loosest to tightest.

1. **Certified against statistical** (taken). Rows entering the 32 B level fall 9 to 31 times (§2.1), bytes 5 to 10
   times unfiltered from recall 0.9 to 0.995, 2.2 to 7 times under 25% sets and not at all under random 1% sets
   (`06-approximate.md` §6.12) [measured]. In time on the pooled stop, rule 1 is 0.71 / 0.67 / 0.66 (yahoo), 0.78 /
   0.68 / 0.61 (LAION) and 0.90 / 0.83 / 0.79 (BioCLIP) at recall 0.9 / 0.95 / 0.99, level on arxiv and landmark, and
   1.18 / 1.34 / 1.75 on iNaturalist (`research/visit-order/PLAN.md`, Progress, "Rule 1") [measured].
2. **Statistical as derived against the best width on record.** At 0.9 of the true ten kept, rows past the
   deterministic levels a query over the first 20 clusters: derived ρ 253, 1,144, 81, 518, 890; a ratio stored per
   cluster 144, 494, 77, 428, 849; W1 125, 428, 75, 363, 670 (iNaturalist at 12 groups and at 1, yahoo, LAION at 64
   and 8 groups) (`program/LOG-2026-11-21.md`, "The query-dependent width W, replayed") [measured, by the visit-order
   session; a replay, rows counted, nothing timed]. W1 passes 1.1 to 2.7 times fewer rows than the derived width
   ‹arith.›.
3. **The best width against exact widths.** In that replay the threshold is the final k-th best, so a level with
   exact widths passes the 9 kept neighbours and nothing else ‹inferred›. W1 is 8 to 74 times above that. In a causal
   reader more rows pass legitimately, those above the running t̂ when read; that count is not on record.

**What those rows are worth in bytes.** After rule 1 the stored vectors are 2%, 10% and 17% of a query's bytes in
replay B, and the 32 B level's rows cost 16.5 B each, a few per cent of the codes ‹arith.›. So a perfect width, on top of
rule 1, could save at most about a fifth of the bytes at 1M at n = 512 and a tenth or less at n ≤ 384, before the
first-cluster floor of §1.2 is counted. In the model at 1B the stored vectors are 12% to 34% of the "levels" design's
bytes with 1% of first-level rows passing (§4) [model].

**A model floor for a level** (computed here, not in the sources). Theorem 6.20.2 of `06-approximate.md` holds with
one leaf per parent, where it "is a floor on the stored vectors read given the 16-byte or 32-byte level, with ϑ the
share those levels explain" [proved, unrefereed]. Evaluating it for a 2,000-row cluster with normal scores, by
numerical integration of the bivariate normal (`floor.py`) [computed, by me; not refereed, not checked by anyone]:

| ϑ of the level | Threshold 3 σ_c above the cluster's mean: rows that must pass to keep 0.9 / 0.95 of the rows above it | Threshold 4 σ_c above |
|---|---|---|
| 0.72 (LAION text, 16 B) | 40 / 63 of 2,000 | 4.1 / 7.5 |
| 0.81 to 0.84 (glove, yahoo, 16 B) | 15 to 20 / 23 to 31 | 0.9 to 1.4 / 1.6 to 2.4 |
| 0.91 to 0.94 (32 B) | 5.7 to 7.9 / 7.8 to 11 | 0.2 to 0.3 / 0.3 to 0.5 |
| 0.20 (the key on glove) | 755 / 1,012 | 461 / 681 |

The floor is in a model the data do not obey: the within-cluster tail is close to exponential, not normal
(`06-approximate.md` §6.9), and a neighbour's error follows its height with slope near 1 where the normal account
gives 0.28 to 0.57 (§6.14, where that account is [refuted]). Both make the true requirement larger. Read it as an
order of magnitude: in a neighbour's home cluster (threshold 2.8 to 3.6 σ_c up, §6.18) a 16 B level must pass of
the order of 1% to 2% of the rows, which is about what rule 1 passes over all clusters (1.6% to 2.8%, §1.2 and replay
B's per-ψ tables ‹arith.›); in the far clusters that make up most of the read it could pass of the order of ten times
fewer. The last row is why the key cannot take a statistical
width (§6.12, Model 6.12.2).

### 2.6 Fixed costs that are neither clusters nor rows

- **Group setups**: 48% of the statistical rule's bytes at recall 0.95 on yahoo and LAION (§1.3) [measured]; 5% to 7%
  of the time unfiltered in I11's profile ‹arith.›. On BioCLIP-2 (n = 768) I9 calls it "the floor": 20 to 40 of 64
  groups at 55 µs each at recall 0.99 [measured]. An order that charges for opening a group opens 15% to 29% fewer
  groups for −5% to +6% rows (`06-approximate.md` §6.24) [measured counts].
- **The first cluster**: about 1,000 to 1,600 stored vectors a query in the reader (§1.2), against a seed of 28.
- **The ordering**: 5% to 11% of bytes and 3% to 5% of time unfiltered at 1M (§1.3, §1.4); 31% to 42% of bytes under
  random 1% sets (`hierarchy/layered.md` §6) [measured].

### 2.7 In-distribution against OOD

The evidence on OOD queries comes from one kind (text prompts against image embeddings), and the approximate
measurements have only one clean pair on one corpus.

| Quantity | In-distribution | OOD | Source, tag |
|---|---|---|---|
| Recall at 1.6% of rows scanned, LAION 1M, O2 with ξ′ = 0.4 / H r16 / ζ-order with exact Σ | .931 / .935 / .929 (held-out images) | .812 / .854 / .862 (text) | `06-approximate.md` §6.7 [measured] |
| Clairvoyant recall at 1.6% | ".97 to .99" on all five replay datasets | the same | §6.7 [measured] |
| Items to recall 0.99 at k = 10, BioCLIP-2, 16-way sub-clusters | 3,680 (image queries) | 30,947 (text queries) | I9 [measured] |
| Certified half-width over σ_c at 16 B; ϑ | 4.3 and 6.2; 0.81 and 0.84 (glove, yahoo) | 10.0; 0.72 (LAION text) | §6.12 [measured] |
| Recall lost by rule 1 at the same ψ | 0.2 points or less (glove); 1.2 / 0.7 / 0.2 at ψ = 5 / 6 / 7 (yahoo) | 6.5 / 3.5 / 0.7 / 0.2 at ψ = 4 / 5 / 6 / 7 (LAION text) | §6.12 [measured] |
| Clusters read by rule 1 at one dial against direct reads, recall 0.95 (replay B) | 75 → 77 (glove), 15 → 17 (yahoo) | 36 → 63; 40 with the best pair of dials (LAION text) | `hierarchy/layered.md` §5.2; `cascade_tables.md` [measured] |
| One ψ against the best pair of ψ, in bytes | within 0% to 4% (glove, yahoo) | 14% to 17% worse (LAION text) | §6.12 [measured] |
| Pooled tail from corpus rows used as queries | within 12% of the test queries' up to 5 spreads (yahoo, glove) | 3.3 times too light at 4 spreads (LAION text) | `CLAIMS.md` A2.4 [measured] |
| Exact path, first pass at 1M BioCLIP-2: rows undecided by range and table; exponent in N | 9.3%; 0.49 | 69.1%; 0.91 | `04-cost-laws.md` §4.4 [measured] |
| Exact path, oracle with exact cluster extremes | 0.32%; 0.22 | 0.30%; 0.12 | the same [measured] |

- **OOD costs at every stage where a pair exists**: 0.07 to 0.12 of recall at a fixed share scanned on LAION, 8.4
  times the items on BioCLIP-2 at recall 0.99 with sub-clusters ‹arith.›, about twice the half-width in σ_c units
  (against other corpora, not a pair), and a rule-1 penalty in clusters of 1.1 to 1.75 times that glove and yahoo
  do not pay ‹arith.›.
- **But the clairvoyant gap is not an OOD effect.** It is largest on glove (5.5 and 8.8 at recall 0.9 and 0.95), which
  is in-distribution and low-dimensional, and LAION text sits between glove and yahoo. The answer's footprint is the
  same size in and out of distribution on BioCLIP (0.32% and 0.30%). What OOD changes is how well centre scores find
  that footprint: the spread of μ_c over clusters falls from 0.075 to 0.021 (§6.7) [measured].
- **Missing**: the clairvoyant gap for an in-distribution and an OOD query set on one corpus (I5 has LAION text only;
  the LAION image queries were run in the earlier replay at a fixed scan share, not to a recall).

### 2.8 Filtered

- **Random sets are subsamples** (§6.11) [measured]: the same share of the visible rows in the same share of the
  clusters. At 1% the clairvoyant order reads 168, 113 and 151 visible rows in 7, 6 and 7 clusters at recall 0.9 where
  the `spread` order reads 2,150, 450 and 988 in 108, 23 and 48 (I5, section F) [measured], a factor 13, 4.0 and 6.5
  in rows and 15, 3.8 and 6.9 in clusters ‹arith.›. Here the count of clusters is the cost, because each holds about
  20 visible rows, and rule 1 does not engage (ratio 1.0, §6.12).
- **At 25% random** the factors are 6.8, 2.9 and 5.0 in rows ‹arith. on I5, section F›.
- **Correlated sets** (the 1% of rows nearest one corpus row): every order from whole-cluster centres reads 35% to
  48% of the visible rows for recall 0.9, and the clairvoyant order needs 3 to 5 times fewer (§6.26) [measured].
- **Region sets**: per-cluster visible centres need 0.76 to 1.02 of the pooled stop's rows under region-25 at recall
  0.9 to 0.95, measured in rows, not built (§6.8) [measured].

### 2.9 The exact modes, for comparison

- **Order and stop have almost no headroom in exact k-NN.** An exact k-NN must hold an upper bound below τ_k for every
  other row (Proposition 4.3.5 [proved, unrefereed; in the interval model]), and the overshoot of the seed threshold
  cost 5% to 22% of an oracle's bytes on 1M BioCLIP-2 [measured] (`04-cost-laws.md` §4.3).
- **All of the exact path's headroom is in the bounds.** At p near 10⁻⁵ the OOD shells hold 65% of rows at 6 sd of
  slack, 14% at 4, 4.5% at 3 and 1.1% at 2 (§4.4) [measured]: each standard deviation of slack removed cuts the rows a
  certificate leaves by 3 to 4 times. The first pass leaves 69.1% (OOD) and 9.3% (item) undecided where exact cluster
  extremes would leave 0.30% and 0.32%, and extremes known to ±0.02 leave 1.2% for OOD queries (§4.4) [measured].
- **So a result carries from the approximate mode to the exact one only if it tightens a bound.** A better order or
  stop does not carry. A better description of where a cluster's rows lie relative to q (the tail towards q, the
  extremes, finer cells with their own bounds) could carry, if it can be made sound.

### 2.10 Against other systems (time, not rows)

In the compare suite's "At a glance" table (`bench/results/compare/REPORT.md`, 23 November; each cell is the other
system's time over LIMINAL's, at the fastest grid point that reaches the recall), unfiltered, the fastest other
system takes at recall 0.9 / 0.95 / 0.99: 0.34 / 0.46 / 0.87 of LIMINAL's time on BioCLIP-2, 0.53 / 0.32 / 0.29 on
LAION, 0.69 / 0.37 / 0.17 on glove, 0.20 / 0.18 / 0.13 on yahoo, 0.24 / 0.27 / 0.25 on landmark, 0.12 / 0.10 / 0.11 on
arxiv, 0.10 / 0.12 / 0.27 on iNaturalist and 0.13 / 0.15 / 0.09 on sift. The fastest are graph indexes (pynndescent,
glass) and, on glove at 0.9 and 0.95, faiss-ivfpqfs. Under random-25, HNSW takes 0.38 to 18 times LIMINAL's time
depending on the dataset and recall, and under the 1% sets the fastest other system takes about 5 to 20 times
LIMINAL's on the rows I read (arxiv, BioCLIP-2, LAION).

So unfiltered there is a demonstrated factor of 1.1 to about 11 in time between the built system and another method
‹arith.›, largest at high recall and on the datasets where LIMINAL reads clusters directly. It is a timing, on a
build later than those of I1 to I3, and it says nothing about rows: a graph index reads no clusters at all.

## 3. Where the prize is

Ranked by ceiling, with what has been demonstrated and my confidence. "Confidence" is in the factor as a description
of the recorded measurements at their sizes, not in its attainability.

| Rank | Lever | Regime where it leads | Ceiling | Demonstrated | Confidence |
|---|---|---|---|---|---|
| 1 | **Fewer rows per cluster read** (finer cells with their own keys; anything that avoids the first-level pass over every row of a read cluster) | unfiltered and 25% sets, every recall; grows with N because n̄ ∝ √N | 21 to 36 times in rows at 1M (clairvoyant over 31-row cells against clairvoyant over clusters); larger at larger n̄ | 2.1 to 3.8 times in rows at 1M with 16 cells; 0.65 to 0.82 in time with a layout that costs the exact queries 2% to 17%; 4 to 9 times at 1M in the shape of a large index; 3.3 to 5.5 times in bytes at 1B [model] | direction high (three datasets, two studies, BioCLIP besides); the 1M factors medium; the 1B factor low |
| 2 | **Fewer clusters, through the order** (information beyond μ_c and σ_c) | unfiltered at 1M; 1% sets, where a cluster is the unit of cost | 1.7 to 5.5 at recall 0.9, 2.6 to 8.8 at 0.95, of the order of 10 to 25 at 0.99; 4 to 15 in clusters under random 1% | none: every (μ, σ) order is equally far, the library is at the (μ, σ) limit, and the Gaussian tree model predicts no gain | ceiling medium (one replay, 100 queries, three datasets); attainability unknown, and the source's own judgement is 1.4 to 2 |
| 3 | **Fewer clusters, through the stop** | recall 0.98 and above | 1.4 to 4.4 in rows against a per-query oracle (idealised replay); 4.4 on BioCLIP at k = 10 and 0.99 | a fixed count already beats the built stop by up to 1.37 on arxiv, iNaturalist, glove, sift | medium at 0.99; at 0.9 to 0.95 the headroom is not established (the reference on record is not an oracle for mean recall) |
| 4 | **Fixed costs** (group setups, first cluster, tables) | 1M, n ≥ 384 | about half the bytes of the statistical rule on yahoo and LAION | 8 groups never slower than 64 at 1M; 15% to 29% fewer groups for an order that charges for them | high that it is large at 1M in bytes; it recedes with N in the model |
| 5 | **Fewer bytes per row** (level widths) | iNaturalist and other cases with few groups for the dimension; OOD | on top of rule 1, at most about a fifth of bytes at n = 512 and less below; 8 to 74 in rows past the levels | W1: 1.1 to 2.7 times fewer rows past the levels than the derived width; 5 to 10 in bytes already taken by rule 1 | high that little is left in bytes unfiltered at 1M; low on time, where the level kernel and the sample's fixed cost decide |

Four cautions on reading the table.

- **Ranks 1 and 2 overlap.** A cell order at 16 cells with good spreads is about where the cluster-level clairvoyant
  is (§2.4). A proposal that claims both factors must show they compound.
- **The ceilings of ranks 1 and 2 are clairvoyant**, and part of each is the realisation, which nothing stored can
  remove. No measurement on record says how large that part is on real data.
- **Bytes are an upper bound on time.** `hierarchy/layered.md` §5.4: the certified path already reads 4 to 6 times
  fewer bytes than direct reads, and the library still reads glove and yahoo directly at 1M because its time is no
  better.
- **OOD** raises every count (§2.7) but does not change the ranking, except that rule 1's misses then cost clusters,
  so on OOD data a better width (rank 5) is paid back at rank 2's rate.

**By regime.**

- *Recall 0.9 to 0.95, 1M, unfiltered, in distribution*: rank 1 by ceiling and by demonstration; rank 4 by bytes at
  n ≥ 384; the stop is not the place.
- *Recall 0.98 to 0.99, unfiltered*: the read at 0.99 is 3% (BioCLIP) to 40% (glove) of the corpus (I1). The stop (rank 3) and the order
  (rank 2) both have a factor of several, and the law's exponent in N is at its worst there (§4).
- *100M to 1B, unfiltered or 25%*: rank 1, because the first-level pass over read clusters is 60% to 87% of the
  bytes in the model and n̄ is 16,000 to 64,000.
- *1% visible, random*: the count of clusters and the centre scan (ranks 2 and 4): about 20 visible rows a cluster,
  ordering at 31% to 42% of bytes, and a clairvoyant factor of 4 to 15 in clusters.
- *1% visible, correlated or region*: the order from whole-cluster centres is itself wrong (3 to 5 times in rows).
- *Exact modes*: only what tightens a bound (§2.9).

## 4. How the gaps scale

**The law** (`06-approximate.md` §6.11) [measured on four datasets, 62k to 1.2M rows]: rows ∝ n̄^u·N^v with
(u, v) = (0.41 to 0.62, 0.29 to 0.52) at recall 0.95 and (0.29 to 0.47, 0.50 to 0.70) at 0.99, k = 10. Everything
below is that law carried beyond its range ‹arith.›, so it is [model] at best, and "±0.1 in v is a factor of 2 at 1B"
(§6.11).

Under the build rule (n̄ ∝ √N; K = 6,250 at 100M and 15,625 at 1B), from 1M to 1B:

| | Recall 0.9 | Recall 0.95 | Recall 0.99 |
|---|---|---|---|
| Exponent of rows read, u/2 + v (§6.11's ranges) | 0.55 to 0.64 | 0.60 to 0.72 | 0.71 to 0.85 |
| Rows read grow by | 43 to 89 times | 63 to 150 | 140 to 343 |
| Exponent of clusters read, v − (1 − u)/2 | 0.05 to 0.15 | 0.10 to 0.23 | 0.22 to 0.35 |
| Clusters read grow by | 1.4 to 2.8 times | 2.0 to 4.7 | 4.4 to 10.8 |
| Rows per cluster grow by | 32 | 32 | 32 |
| Rows with leaves of a fixed size grow by (N^v) | 4 to 17 | 7 to 36 | 32 to 126 |
| What 2,000-row leaves save in rows at 1B (32^u) | 5.1 to 10.9 | 4.1 to 8.6 | 2.7 to 5.1 |

(Ranges over glove, yahoo, LAION text and sift. The growth factors are computed from §6.11's u and v as printed, to
two decimals, so they differ in the last digit from factors computed from the first row.)

What this says about each gap.

1. **Rows per cluster read is the term that grows.** A query at 1B reads 30 to 266 clusters of 64,000 rows at recall
   0.95 in Model 6.11.1 [model], against 15 to 58 clusters of 2,000 at 1M in the same model. Most of the growth
   in rows (70% to 85% of it, in logarithms) is the growth of the cluster ‹arith.›. The answer does not grow with it: the exact path's oracle, the rows in
   clusters that hold a match, has exponent 0.12 (OOD) and 0.22 (item) in N at a fixed cluster size on BioCLIP-2
   (`04-cost-laws.md` §4.4) [measured]. So the ceiling of rank 1 grows roughly as n̄, 32 times from 1M to 1B
   ‹inferred, across datasets›, and the law's own estimate of what fixed-size leaves recover is the last row above.
2. **The clairvoyant gap at a fixed cell size probably widens slowly.** Built rows at a fixed cluster size grow as N^v
   (v = 0.2 to 0.5 at recall 0.9 to 0.95), the footprint as N^0.1 to N^0.2 on a different dataset, so the ratio grows
   as about N^0.0 to N^0.4: between nothing and about 14 times over three decades ‹inferred; two datasets, two instruments,
   low confidence›. Nobody has measured the clairvoyant order across N.
3. **The stop.** "The library's stop reads 1.3 to 3 times more clusters at recall 0.99" than the nprobe curve with
   exact spreads that the law is fitted on (§6.11) [measured]. Whether that ratio changes with N is not measured.
4. **Level widths.** In Model 6.11.1 at 1B the "levels" design reads 56 to 362 MB a query at recall 0.95, of which
   codes are 60% to 87% and stored vectors 12% to 34% ‹arith. on the table of `hierarchy/layered.md` §8.1›, with 1%
   of first-level rows assumed to pass [model]. So at scale a perfect width is worth at most a third, and the first
   level's 18.5 B over every row of a read cluster is the cost. A finer first level did not pay at 1M on yahoo (2.48
   to 2.63 MB against 2.54) and is "to re-measure where codes dominate" (`hierarchy/layered.md` §3) [measured].
5. **Fixed costs recede.** Group setups and the centre scan are the largest terms at 1M for n ≥ 384 and under 1% sets;
   at 100M and 1B unfiltered they are not among the two largest terms in any row of the model's table, and the centre
   scan (2 to 8 MB at 1B) leads only at 1% visible [model].
6. **Recall.** v rises with the target on every dataset (0.20 to 0.41 at 0.9, 0.29 to 0.52 at 0.95, 0.50 to 0.70 at
   0.99), the clairvoyant gap widens with it (§2.2), and so does the stop's (§2.3). Whether v tends to 1 as recall
   tends to 1 is open (`06-approximate.md`, Open, item 19). The share of the corpus read at recall 0.99 at 1M is
   already 3% to 40% (I1).
7. **Against the exact path.** At a fixed cluster size the exact path's work grows as N^0.79 to N^0.93 for OOD
   queries and N^0.49 to N^0.64 in distribution on BioCLIP-2, and the approximate read as N^0.2 to N^0.5 at recall
   0.9 to 0.95 on four other datasets (`04-cost-laws.md` §4.7) [measured]. The two count different things on
   different data and cannot be subtracted (same section).

**The Gaussian tree model agrees on the direction** [model]: its local exponent under the build rule from 10⁶ to
1.6·10⁷ is 0.62 to 0.70 at recall 0.9 and 0.65 to 0.73 at 0.95 (`CLAIMS.md` A1.7, item 7), within 0.05 of the
measured u/2 + v on LAION and glove and 0.11 to 0.13 high on yahoo; and its floor's exponent tends to 1 − ϑ of the
finest cells (A1.3) [computed], 0.42 to 0.51 at 31-row cells on these profiles. That the profile stays fixed as N
grows is assumed there, not measured.

## 5. Measurements we lack, cheapest first

1. **The stop's true oracle at recall 0.9 and 0.95.** From the per-query recall curves that `replay_np.py` already
   builds (`per_q`), the least mean rows for a mean recall r over all per-query stopping points: a knapsack over
   queries. One script, no new data. It replaces the "every query ≥ target" row, which is not a bound for mean recall.
2. **The answer's footprint, counted.** For each query the number of clusters, groups and 125- and 31-row cells that
   hold at least one of the true k, as a histogram; k = 10 and 100; in distribution and OOD. `hier.py` has every
   quantity it needs. §2.2 infers 3 to 8 clusters; nothing states it.
3. **The clairvoyant order at recall 0.98 and 0.99**, and the same for the library's order, from the same files.
   §2.2's "10 to 25 times" is read off two columns that stop at 6.3% of rows.
4. **One in-distribution and one OOD query set on one corpus** through `hier.py` (LAION images against LAION text;
   BioCLIP's three query kinds split). It decides whether the clairvoyant gap is an OOD effect (§2.7 says not, from
   three different corpora).
5. **An attainable reference between the (μ, σ) limit and the clairvoyant.** `hierarchy/policy.md` §11.5 names one
   that needs no build: the order by centre score against the query's true nearest neighbour (the ceiling of its
   feature F4). A second: leave-one-query-out per-cluster effects (its F2). Either says how much of rank 2's ceiling
   is information and how much is realisation.
6. **The rows a level with exact widths would pass in the causal reader**: rows whose true score reaches the running
   t̂ when their cluster is read, per cluster rank. From the dumps of I7. With it, the floor of §2.5 can be evaluated
   with the measured within-cluster tail and the measured slope in place of the normal model.
7. **One work-budget table for the current build on all eight datasets**: rows entering each level, stored vectors
   split into first cluster and the rest, bytes and µs by phase, at recall 0.9, 0.95 and 0.99, unfiltered and
   random-1. The reader already counts all of it (`study_layered_kernel`); it was printed for three datasets on 20
   November only. Needs the machine.
8. **The clairvoyant gap and the footprint across N**, as two more columns of replay A (`scaling.py`) on its nested
   subsamples. §4, item 2 is an inference across datasets until this exists.
9. **The fixed-count comparison's rows**, per dataset and recall, in the repository. The logs are in
   `/home/joe/code/vexact-data/sc-study/out-fixed2/`; the notes hold ratios only.
10. **u and v at 10M to 100M** (Deep1B or BigANN slices, LAION-100M), at the build rule's n̄ and at 2,000
    (`06-approximate.md`, Open, item 17). The most expensive, and the one every 1B figure here rests on.

## 6. Where sources disagree, and other cautions

1. **LAION text, direct reads at recall 0.95, replay B.** `hierarchy/layered.md` §1 says "LAION 64 MB (61k in 29)",
   and `06-approximate.md` §6.11 copies it. The same note's §5.2 table and `cascade_tables.md` give 78.90 MB, 76,449
   stored vectors, 36 clusters, and §6.12 copies that. Glove and yahoo agree between the two places (47 MB, 181k in
   75; 23 MB, 30k in 15). I could not find the source of the 64 MB figure.
2. **Three instruments, three reads for "the library's stop" on LAION text at recall 0.95**: 36 clusters and 76,449
   rows (replay B, 20 November); 46.7 clusters and 95,607 rows (the reader study, ‹interp.›); 26.3 clusters and 54,337
   rows (the library at `b87f151`, ‹interp.›); and 104,736 rows in the earlier build of I11
   (`results/consolidated-final/summary.txt`). The stop changed between them (frozen, then pooled). Factors in this
   audit are taken within one instrument wherever possible, and §2.1 says where they are not.
3. **The stop against a fixed count** reverses between the idealised replay and the real reader on LAION
   (`06-approximate.md`, Editor's query 14). Replay B adds a third reading: its "direct, same clusters for every
   query" row reads 28,795 and 54,656 rows at recall 0.9 and 0.95 on LAION against 45,093 and 76,449 for "the
   library's stop" (`cascade_tables.md`) [measured], 1.4 to 1.6 times fewer, on the stop of 20 November.
4. **I1's `spread` arm is another order as well as another stop** (O2 with a fixed probe count), so its rows against
   the adaptive arm's (0.5 to 1.9 unfiltered over the two builds, 3 to 10 on sift) are not a measure of the stop. The audit does
   not use them.
5. **Rule 1's headline bytes** were measured with ρ "measured", not derived (`06-approximate.md`, Editor's query 11),
   and replay B's rule seeds the first cluster from 28 rows where the reader scores about 1,000 (§1.2). Replay B's
   totals (4.61, 2.54, 10.83 MB) are therefore below the reader study's (5.54, 3.52, 15.02 MB, two levels).
6. **K and the level schedule** differ between the notes' worked example and every approximate measurement (§0).
7. **100 queries.** I1, I2, I3, I5, I6 and I7 use 100 queries; the sources put the noise at about 10% in rows
   (`CLAIMS.md` A2.6) and 0.01 in recall (`research/visit-order/README.md`). Ratios near 1 in this audit are within it.
8. **The clairvoyant figures of I5 give every query the same share of rows**, while the library's figures of I1 let
   each query stop on its own. The cross-instrument ratio "library over clairvoyant" (6.2, 1.8, 3.5 at recall 0.9 and
   10.4, 2.5, 4.9 at 0.95 ‹arith.›) mixes the two and is given here only for completeness.
9. **Tags I could not confirm.** I11's profile files and I10's report carry no status tag; I have called them
   measured because they are timings printed by the suite's scripts.

## 7. What was verified and what was inferred

**Read in the source by me** (file opened, figure seen): every figure of §1.1 to §1.4 before interpolation; the
tables of §2.2, §2.3 and §2.4; the T7 rows; the oracle's definition in `replay_np.py`; the width replays of
`LOG-2026-11-21.md`; the law's exponents and Model 6.11.1's table; the exact path's first-pass table; the model's
static optimum in `topk_model_fits.txt`; the compare suite's "At a glance" rows; BioCLIP's query mixture in
`bench/bioclip/prep.py`.

**Interpolated by me** (‹interp.›): every figure "at recall 0.9 / 0.95 / 0.99" in §1.1, §1.2 and the second table of
§1.3. The sources print per-ψ rows; replay B's own "to a recall" figures (§1.3, first table) are the source's.

**Arithmetic by me** (‹arith.›): every ratio in §2.1; rows from shares of N; shares of bytes; the growth factors of
§4; the clusters' exponent v − (1 − u)/2.

**Inferred by me** (‹inferred›): the footprint of 3 to 8 clusters; that the stored-vector floor is the first cluster;
that the key removes no row (read off three equal columns); that exact widths would pass 9 rows in I7's replay; the
scaling of the clairvoyant gap with N; the ceiling of rank 1 growing as n̄.

**Computed by me and checked by nobody**: the level floor of §2.5.

**Not opened**: `/home/joe/...` paths cited by the notes (the dumps, the fixed-count logs, `width_checks.py`), which
are outside this repository; the JSON replays under `program/approximate/out/` hold aggregates only, so no per-query
figure could be recomputed from them.
