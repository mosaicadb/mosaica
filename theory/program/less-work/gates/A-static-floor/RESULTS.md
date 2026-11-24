# Gate A results: static cluster reading against data

24 November 2026. Data: glove (1,183,514 × 100, item queries held out), yahoo (677,305 × 384, item queries held
out), LAION (999,448 × 512: 1,000 held-out images, in-distribution; 1,000 captions, OOD, text against images).
Partitions: prep's (the build's own spherical k-means), 1,000 / 2,000 / 4,000 / 8,000 rows a cluster, three seeds
each, plus seven more seeds on LAION at 2,000. k = 10, 1,000 test queries per kind, exact truth.

**Every count here is of an idealised static reader, not the library's.** Clusters are read whole, in an order fixed
before any row is read; μ_c = q·m_c with m_c the mean of the cluster's rows and σ_c(q) the exact spread of q·x over
its rows; exact search inside a read cluster; the same number of clusters for every query (linear-interpolated to a
fractional last cluster) unless a stop is named. μ+ψσ uses the best ψ of a grid chosen on the test queries themselves
(optimistic for that order). All figures are [measured] on the dataset and size named, by the scripts of this
directory (`accum.py`, `analyse.py`, `tables.py`, `model_vs_data.py`), unless tagged [model]. Seed means; "±" is the
seed standard deviation in % of the mean. Full tables: `out/tables.md`, `out/model_vs_data.md`. What was run, in
order, and what went wrong: `NOTEBOOK.md`.

## What contradicts the proposals, first

1. **Proposal 01's pair model is not the description of these data** (its own test 1 says so in its own words).
   The standardised keys over cells are heavy-tailed (0.2% to 1.7% of row mass at ≥ 3 sd against 0.135% for a
   normal; 0.04% to 0.6% at ≥ 4 sd against 0.003%), s_Z ≥ 0.86 everywhere and above 1 in 28 of 32 cells, so the two
   estimates of ρ̂ differ by 0.47 or more against a bar of 0.03 (in 28 cells s_Z gives no ρ̂ at all), and the nothing-fitted rows miss by ×0.15 to ×3.
2. **Law (1.2) fails its one-ρ bar on all four query sets** (worst 1.20× to 1.40× against 10%). It fits the size
   dependence at one recall and gets the recall dependence wrong: too high at 0.9, too low at 0.95, 0.36 to 0.70 of
   the rows at 0.99. Proposal 02's two-radius law passes on glove only (1 of 4).
3. **The gap is larger than chance placement in the fitted model predicts**: μ-order over clairvoyant is 1.1 to 2.0
   times the model's at recall 0.95, and the answers are far more concentrated than the model's (footprint 0.52
   to 0.74 of the model's). That excess is mostly on the clairvoyant side, not the μ side.
4. **But none of it is reachable by any order or summary tried.** The best (16 sub-centres a cluster, 16 times the
   centres scored) reads 0.71 to 0.97 of μ+ψσ's rows; cluster-level alternatives, hub propensity (also on OOD text)
   and a learned order gain nothing; and knowing the cells of ten of the twenty nearest rows finds the other ten no
   better than μ+ψσ at recall ≥ 0.9. So the proposals' *conclusion* (≤ about 1.5 times from orders and summaries at
   whole-cluster reads) survives, while the *mechanism* they give for it (independent placement in a Gaussian pair
   model) is wrong in detail.
5. **Seeds: M_r does not predict rows** (Spearman −0.31 and +0.04 over ten seeds, bar 0.7). The only functional
   with signal is the explained share in the queries' metric (−0.83, p = 0.003, on images; −0.54, p = 0.11, on text).
6. **On one corpus the clairvoyant gap is partly an OOD effect** (the audit inferred it was not, from three corpora):
   LAION text 4.5 against images 2.4 at 2,000 rows and recall 0.95, 9.6 against 5.1 at 0.99.

## M1. The idealised static reader and the clairvoyant gap

Rows read at a fixed cluster count, and μ+ψσ over clairvoyant. Rows/cluster 1,000 → 8,000 left to right in each cell.
[measured; `analyse.py`, `tables.py` T1]

| queries | recall | rows, μ+ψσ | rows, clairvoyant | gap μ+ψσ / clairvoyant | clusters read μ+ψσ / clairvoyant |
|---|---|---|---|---|---|
| glove | 0.9 | 40.7k / 51.6k / 69.3k / 94.1k | 6.7k / 11.3k / 19.4k / 33.1k | 6.0 / 4.6 / 3.6 / 2.8 | 33.5 / 22.4 / 15.3 / 10.5 ; 5.5 / 4.9 / 4.4 / 3.8 |
| glove | 0.95 | 90.2k / 113.7k / 141.3k / 186.3k | 8.5k / 14.7k / 25.7k / 44.6k | 10.6 / 7.8 / 5.5 / 4.2 | 78 / 51 / 32 / 21 ; 6.8 / 6.3 / 5.7 / 5.0 |
| glove | 0.99 | 294k / 328k / 392k / 468k | 11.1k / 19.6k / 35.7k / 64.7k | 26.5 / 16.8 / 11.0 / 7.2 | 273 / 155 / 93 / 54 ; 8.6 / 8.2 / 7.8 / 7.2 |
| yahoo | 0.9 | 8.2k / 13.4k / 22.3k / 35.7k | 3.7k / 6.7k / 12.1k / 22.3k | 2.2 / 2.0 / 1.8 / 1.6 | 7.9 / 6.6 / 5.4 / 4.4 ; 3.6 / 3.3 / 2.9 / 2.7 |
| yahoo | 0.95 | 16.9k / 26.0k / 41.6k / 62.6k | 4.9k / 9.1k / 16.7k / 30.6k | 3.4 / 2.9 / 2.5 / 2.0 | 16.8 / 12.9 / 10.3 / 7.7 ; 4.7 / 4.4 / 4.1 / 3.7 |
| yahoo | 0.99 | 64.4k / 93.1k / 129k / 167k | 7.1k / 13.3k / 25.0k / 47.2k | 9.0 / 7.0 / 5.2 / 3.5 | 65 / 47 / 32 / 21 ; 6.8 / 6.5 / 6.1 / 5.8 |
| LAION image | 0.9 | 7.3k / 10.6k / 17.9k / 32.0k | 3.5k / 6.0k / 10.8k / 19.8k | 2.1 / 1.8 / 1.7 / 1.6 | 6.6 / 4.8 / 4.1 / 3.5 ; 3.1 / 2.7 / 2.5 / 2.2 |
| LAION image | 0.95 | 14.4k / 19.9k / 32.5k / 53.4k | 4.8k / 8.3k / 15.0k / 27.6k | 3.0 / 2.4 / 2.2 / 1.9 | 13.0 / 9.1 / 7.5 / 5.9 ; 4.3 / 3.8 / 3.5 / 3.0 |
| LAION image | 0.99 | 48.0k / 65.9k / 91.2k / 139k | 7.3k / 12.9k / 23.7k / 44.4k | 6.6 / 5.1 / 3.9 / 3.1 | 45 / 31 / 21 / 16 ; 6.6 / 5.9 / 5.5 / 4.9 |
| LAION text (OOD) | 0.9 | 18.4k / 26.3k / 40.6k / 61.9k | 5.1k / 8.9k / 15.9k / 29.3k | 3.6 / 3.0 / 2.5 / 2.1 | 18.1 / 12.6 / 9.4 / 6.9 ; 4.7 / 4.2 / 3.7 / 3.3 |
| LAION text (OOD) | 0.95 | 37.3k / 51.2k / 74.2k / 110k | 6.3k / 11.5k / 20.9k / 39.2k | 5.9 / 4.5 / 3.6 / 2.8 | 37 / 25 / 17 / 12 ; 5.9 / 5.3 / 4.8 / 4.3 |
| LAION text (OOD) | 0.99 | 120k / 150k / 197k / 254k | 8.4k / 15.5k / 29.4k / 56.2k | 14.3 / 9.6 / 6.7 / 4.5 | 121 / 73 / 47 / 30 ; 7.7 / 7.2 / 6.7 / 6.1 |

- Seed spread of rows: 0% to 6% (μ+ψσ), 0% to 3% (clairvoyant); the gap's range over seeds is within about ±10%.
- The μ order alone reads 1.11 to 1.55 times μ+ψσ on glove and yahoo and 1.81 to 3.58 times on LAION [T1].
- The gap falls as clusters grow (from 1,000 to 8,000 rows the clairvoyant's rows grow as about n̄^0.8 to n̄^0.9,
  μ+ψσ's as n̄^0.35 to n̄^0.65, recall 0.95) and rises
  steeply with recall. At 2,000 rows it agrees with the audit's interpolated I5 figures (glove 5.5 / 8.8, yahoo 1.7 /
  2.6, LAION text 3.1 / 4.7 at 0.9 / 0.95, 100 queries): here 4.6 / 7.8, 2.0 / 2.9, 3.0 / 4.5.

**Stops** (T1b; μ+ψσ order, rows at 2,000 rows a cluster, recall 0.9 / 0.95 / 0.99):

| queries | fixed count | each query ≥ r (as I6) | per-query oracle for a mean recall (LP fill over queries) |
|---|---|---|---|
| glove | 51.6k / 114k / 328k | 47.2k / 100k / 100k | 20.3k / 34.3k / 68.2k |
| yahoo | 13.4k / 26.0k / 93.1k | 14.3k / 30.2k / 30.0k | 6.9k / 10.4k / 19.3k |
| LAION image | 10.6k / 19.9k / 65.9k | 11.5k / 22.2k / 22.0k | 5.5k / 7.8k / 13.8k |
| LAION text | 26.3k / 51.2k / 150k | 23.6k / 53.6k / 53.6k | 12.4k / 19.3k / 36.4k |

A stop that stops each query when it holds all ten reads 2.8 to 3.3 times fewer rows than a fixed count at 0.99 at
2,000 rows a cluster (2.6 to 3.5 over all sizes), and the LP oracle for a mean recall is 2.5 to 3.3 times below a
fixed count at 0.95 (it gets there partly by abandoning hard queries). This is the stop's headroom, not the order's;
all sizes are in T1b.

## M2. The answer's footprint

Clusters holding at least one of the true 10 (seed means; rows/cluster 1,000 → 8,000) [T2]:

| queries | mean footprint | median | 90th percentile | share of queries with 1 / 2–3 / 4–6 / 7–10 clusters (at 2,000) | most of the 10 in one cluster (mean) |
|---|---|---|---|---|---|
| glove | 5.1 / 4.7 / 4.3 / 3.9 | 5 / 4 / 4 / 3.7 | 9 / 8 / 8 / 7 | 0.11 / 0.27 / 0.35 / 0.27 | 4.9 → 6.0 |
| yahoo | 3.9 / 3.6 / 3.4 / 3.1 | 4 / 3 / 3 / 3 | 7 / 6 / 6 / 6 | 0.14 / 0.40 / 0.38 / 0.09 | 6.0 → 6.8 |
| LAION image | 3.4 / 3.1 / 2.8 / 2.6 | 3 / 3 / 2 / 2 | 6.3 / 6 / 5 / 5 | 0.22 / 0.42 / 0.30 / 0.06 | 6.5 → 7.4 |
| LAION text | 4.8 / 4.4 / 4.0 / 3.6 | 5 / 4 / 4 / 3 | 8 / 7 / 7 / 6 | 0.08 / 0.29 / 0.44 / 0.18 | 5.0 → 6.2 |

Each doubling of the cluster size removes 0.25 to 0.45 clusters from the footprint, so the footprint's rows
grow nearly as n̄. Proposal 01's model predicted 7.4 to 7.7 (glove), 5.0 to 5.2 (yahoo) and 6.2 to 6.4 (LAION text)
at its K; measured 4.7, 3.6 and 4.4: the model over-predicts the footprint by 1.4 to 1.6 times, and its "most in one
cluster" is 2.4 to 5.3 against 4.9 to 7.4 measured [`out/model_vs_data.md`]. The audit's inferred "3 to 8 clusters"
holds, at the low end.

## M3. The laws, against their pre-stated bars

**Proposal 01, test 1** — bar: "predicted rows within 15% of measured at recall 0.9 and 0.95 on the 1,000-query sets
with nothing fitted; the two estimates of ρ̂ within 0.03 of each other. If the keys' law over cells is far from
normal, or the two estimates differ by more than 0.05, the pair model is not the description and (1.2) is a curve
fit." Prediction N·Φ̄(m_Z − z_r·s_Z), Conjecture 1.5 (a); ρ̂ from m_Z = ρ̂·a_K and from s_Z² = 1 − ρ̂² (b). [T3a]

| queries, key | pred/meas at 0.9 (1,000 → 8,000) | at 0.95 | m_Z (a_K at 2,000) | s_Z | ρ̂ from m_Z, from s_Z |
|---|---|---|---|---|---|
| glove, μ | 2.06 / 1.96 / 1.82 / 1.65 | 2.09 / 1.88 / 1.78 / 1.53 | 2.97 (2.93) | 1.22–1.47 | 1.00–1.02, none |
| glove, μ+ψσ | 2.49 / 2.31 / 2.01 / 1.74 | 2.96 / 2.58 / 2.24 / 1.81 | 3.36 | 1.41–1.69 | 1.12–1.17, none |
| yahoo, μ | 0.15 / 0.25 / 0.40 / 0.53 | 0.41 / 0.55 / 0.70 / 0.78 | 4.53 (2.75) | 1.30–1.66 | 1.55–1.66, none |
| yahoo, μ+ψσ | 0.31 / 0.33 / 0.48 / 0.54 | 0.68 / 0.68 / 0.82 / 0.77 | 4.37 | 1.20–1.53 | 1.52–1.59, none |
| LAION image, μ | 2.71 / 2.33 / 1.97 / 1.59 | 2.50 / 2.08 / 1.62 / 1.35 | 2.84 (2.88) | 0.86–0.97 | 0.98–0.99, 0.22–0.51 |
| LAION image, μ+ψσ | 1.91 / 1.82 / 1.68 / 1.40 | 2.52 / 2.34 / 2.03 / 1.74 | 3.42 | 1.01–1.11 | 1.17–1.24, 0–0.06 |
| LAION text, μ | 0.89 / 0.97 / 1.06 / 1.05 | 1.03 / 1.07 / 1.12 / 1.04 | 3.21 (2.88) | 1.11–1.31 | 1.04–1.13, none |
| LAION text, μ+ψσ | 0.62 / 0.72 / 0.80 / 0.82 | 0.88 / 0.99 / 1.07 / 1.00 | 3.60 | 1.11–1.21 | 1.23–1.27, none |

("none": s_Z > 1, so s_Z² = 1 − ρ̂² has no solution.) **Verdict: fail.** The ρ̂ bar fails in every cell (by 0.47 or
more). The rows bar passes in one place only, LAION text with the μ key (0.89 to 1.12), which with (b) failing there
too is a coincidence of two errors, not the model. The keys' law over cells is far from normal (T3a, last column:
row mass at ≥ 3 sd 0.0020 to 0.0174, at ≥ 4 sd 0.0004 to 0.0062; normal 0.00135 and 0.00003). By the proposal's
own rule the pair model is not the description and (1.2) is a curve fit.

*What does work, without the normal form* (not a pre-stated bar): N·M_r, with M_r the 0.95-quantile functional of
Conjecture 1.5 computed on held-out training pairs, predicts the test queries' rows at recall 0.95 within 0.86 to
1.14 on all four sets, all sizes, both keys [T3a']. The functional is right; its two-number normal summary is not.

**Proposal 01, test 2** — bar: "one ρ per query kind fits rows touched at 1,000 to 8,000 rows a cluster within 10%
at recall 0.9 and 0.95." ρ fitted by least squares on the log share over the eight (size, recall) points, seed means.
[T3b]

| queries, order | ρ | law/meas at 0.9 (1,000 → 8,000) | at 0.95 | worst | at 0.99, not fitted |
|---|---|---|---|---|---|
| glove, μ | 0.775 | 1.04 / 1.17 / 1.28 / 1.33 | 0.73 / 0.80 / 0.94 / 0.97 | 1.36× | 0.54–0.70 |
| glove, μ+ψσ | 0.811 | 1.06 / 1.19 / 1.27 / 1.33 | 0.75 / 0.82 / 0.91 / 0.95 | 1.34× | 0.48–0.66 |
| yahoo, μ | 0.896 | 1.17 / 1.21 / 1.17 / 1.17 | 0.84 / 0.88 / 0.86 / 0.88 | 1.21× | 0.39–0.55 |
| yahoo, μ+ψσ | 0.912 | 1.20 / 1.19 / 1.16 / 1.17 | 0.83 / 0.86 / 0.86 / 0.89 | 1.20× | 0.42–0.54 |
| LAION image, μ | 0.878 | 1.33 / 1.30 / 1.19 / 1.01 | 0.90 / 0.88 / 0.79 / 0.72 | 1.40× | 0.36–0.44 |
| LAION image, μ+ψσ | 0.933 | 1.06 / 1.23 / 1.23 / 1.15 | 0.76 / 0.91 / 0.92 / 0.91 | 1.31× | 0.42–0.57 |
| LAION text, μ | 0.786 | 1.28 / 1.19 / 1.12 / 1.02 | 0.89 / 0.86 / 0.85 / 0.80 | 1.28× | 0.52–0.57 |
| LAION text, μ+ψσ | 0.869 | 1.10 / 1.18 / 1.17 / 1.17 | 0.82 / 0.89 / 0.92 / 0.91 | 1.22× | 0.52–0.68 |

**Verdict: fail on all four query sets** (worst 1.20× to 1.40×). How it fails: not mainly across cluster sizes but
across recall. Fitted at 0.95 alone (the proposal's own fit), one ρ holds within 10% across the four sizes for μ+ψσ on
yahoo (0.98 to 1.01), LAION text (0.95 to 1.03) and LAION images from 2,000 rows (1.02 to 1.05; 0.90 at 1,000),
and on glove within 11% (0.89 to 1.11 for μ); carried to 0.9 the same ρ is 1.16 to 1.64 times high; with the joint
fit, 0.99 is 0.36 to 0.70 of the measured rows. The law's z_r·√(1 − ρ²) term is too small: the measured rows climb faster with recall than the
law allows, which is the heavy tail of T3a seen from the other side. The ρ values themselves reproduce the
proposal's fit to §6.11 (glove 0.775 against 0.777, yahoo 0.896 against 0.896 for the μ order). Where the law fails
worst on size is the μ order on LAION images (1.33 to 1.01 at 0.9, 0.90 to 0.72 at 0.95, falling with size).

**Proposal 02, the two-radius law (general form)** — bar (a): "Across the grid the prediction is within 25% of the
count after one common factor is allowed." Nothing fitted per query: ϑ (explained share of the query's score
variance), z_N (height of τ_10), the empirical law of standardised centre scores, a neighbour's standardised centre
score N(√ϑ·z_N, 1 − ϑ); centre order μ; recall 0.9 and 0.95, four sizes, three seeds. [T3c]

| queries | raw pred/meas, 0.9 (1,000 → 8,000) | 0.95 | common factor | worst after it | verdict |
|---|---|---|---|---|---|
| glove | 0.94 / 0.92 / 0.92 / 0.87 | 0.80 / 0.79 / 0.86 / 0.84 | 0.87 | 1.16× | pass |
| yahoo | 0.70 / 0.61 / 0.54 / 0.52 | 0.47 / 0.43 / 0.38 / 0.38 | 0.49 | 1.45× | fail |
| LAION image | 0.35 / 0.31 / 0.26 / 0.27 | 0.28 / 0.24 / 0.20 / 0.21 | 0.26 | 1.38× | fail |
| LAION text | 0.29 / 0.26 / 0.25 / 0.25 | 0.21 / 0.20 / 0.20 / 0.22 | 0.23 | 1.33× | fail |

**Verdict: passes on glove, fails on three of four.** It under-predicts the rows everywhere, by 3 to 5 times on LAION,
and the failure after the common factor is again across recall (0.95 lower than 0.9 in every row). Bars (b) and (c)
need nested corpus sizes, which prep does not make: **not tested.**

## M4. Is the gap realisation?

The claim under test (proposal 01 §1.2, "what follows", item 1): "by any order, key or cluster summary over this
partition, a factor of at most about 1.5; the rest is which cells happen to hold the k rows." Four tests.

**(a) Orders and summaries available before reading rows** (seed 0, rows over μ+ψσ's rows at a fixed count) [T4a]:

| order | what it uses | glove | yahoo | LAION image | LAION text |
|---|---|---|---|---|---|
| normal-tail rate | expected true neighbours per row if each cluster's scores were N(μ_c, σ_c), τ estimated from the clusters | 0.98–1.02 | 0.98–1.03 | 0.99–1.06 | 0.98–1.01 |
| + hub propensity | training queries' answers per row in the cluster, best weight | 1.00–1.01 | 1.00–1.01 | 1.00–1.04 | 1.00–1.03 |
| learned (Poisson regression, two-fold) on μ, σ, size, rate | 7 features | 0.97–1.01 | 1.00–1.04 | 0.99–1.08 | 0.99–1.02 |
| the same + propensity | | 0.92–1.00 | 0.99–1.03 | 0.98–1.08 | 0.98–1.02 |
| max over 16 sub-centres of μ+ψσ | 16 × K centres | 0.94–1.09 | 0.80–1.03 | 0.91–0.99 | 0.94–1.13 |
| 16 sub-cells' normal-tail rates, summed | 16 × K centres | 0.79–0.95 | 0.71–0.97 | 0.71–0.89 | 0.77–0.96 |
| learned, with propensity and sub-cells | 16 × K centres | 0.86–1.00 | 0.77–0.96 | 0.84–0.95 | 0.79–0.94 |
| clairvoyant (for scale) | the answer | 0.04–0.34 | 0.12–0.61 | 0.15–0.62 | 0.07–0.47 |

The best summary found is worth 1.03 to 1.41 times (0.71 to 0.97 of the rows), and it scores 16 times the centres.
Nothing at the cluster level beyond (μ, σ) helps: propensity is worth nothing even on OOD text, where proposal 02
expected the hub term to live.

**(b) Split-half.** The true top 20 split by rank parity. In the pair model the answers are independent given q, so
one half's cells cannot find the other half better than the best q-based order; simulated, split/μ = 1.00 to 1.17
[model; `model_sim.py`]. Measured [T4c], split over μ+ψσ for one half's ten answers:

| queries | recall 0.9 | 0.95 | 0.99 | share of the log gap closed, at 0.95 |
|---|---|---|---|---|
| glove | 1.00–1.03 | 0.99–1.01 | 0.98–0.99 | 0.00 |
| yahoo | 1.10–1.12 | 0.99–1.03 | 0.98–0.99 | −0.04 to 0.01 |
| LAION image | 0.98–1.09 | 0.93–0.96 | 0.91–0.93 | 0.04 to 0.09 |
| LAION text | 0.99–1.01 | 0.94–0.98 | 0.97–0.99 | 0.02 to 0.06 |

Knowing ten of the twenty nearest rows' clusters finds the other ten no better than μ+ψσ. The reason is direct:
only 63% to 91% of one half's answers share a cluster with any answer of the other half (`out/coverage.csv`), and it
is the remaining, isolated answers that set the read at recall ≥ 0.9.

**(c) The model's own account of chance placement** [`out/model_vs_data.md`; model: `model_sim.py`, the pair model
at the ρ of the μ order (T3b), D = 32 and 128, 100 rows a cell, 2,000 queries, 20 answers each — [model]]:

| queries | μ/clairvoyant at 0.95, model → data (1,000 / 2,000 / 4,000 / 8,000) | data over model | of which μ side, clairvoyant side |
|---|---|---|---|
| glove | 10.8–14.0 → 15.5; 7.5–9.3 → 11.0; 5.2–6.1 → 7.1; 3.8–4.2 → 5.2 | 1.11–1.47 | 0.94–1.25, 0.69–1.03 |
| yahoo | 3.1–3.5 → 4.4; 2.6–2.9 → 3.5; 2.2–2.3 → 3.0; 1.9 → 2.5 | 1.22–1.42 | 0.95–1.06, 0.71–0.81 |
| LAION image | 4.0–4.8 → 6.2; 3.4–3.8 → 5.6; 2.8–3.0 → 5.2; 2.3–2.4 → 4.7 | 1.30–2.03 | 0.93–1.29, 0.57–0.71 |
| LAION text | 8.8–11.8 → 14.0; 6.3–7.4 → 10.8; 4.8–5.2 → 8.0; 3.5–3.6 → 6.1 | 1.19–1.76 | 0.93–1.21, 0.62–0.78 |

At 0.99 the excess is 1.3 to 2.5 times. So **the gap is larger than chance placement predicts**, by 1.1 to 2 at
recall 0.95. The excess is mostly on the clairvoyant's side (it reads 0.57 to 1.03 of the model's rows, above 0.81 only
on glove at 1,000 to 4,000 rows; the μ side is 0.93 to 1.29) because real answers clump: the footprint is 0.52 to 0.74 of the
model's, the most answers in one cluster 1.3 to 2.0 times the model's, and the split coverage 0.64 to 0.91 against
0.33 to 0.81.

**(d) The floor.** Theorem 1.3's floor Sh_fl at the fitted ρ (μ+ψσ) against the best static order of (a) [T4b]:
best static / floor is 0.99 to 1.27 at recall 0.9, 1.25 to 1.63 at 0.95 and 1.83 to 2.75 at 0.99; μ+ψσ / floor
1.13 to 3.35. No static order went below the floor. The clairvoyant is below it in every cell (0.11 to 0.84).

**Answer.** In the operational sense the programme needs, **yes**: on all four query sets, no order or summary of a
cluster that we could construct gets more than 1.41 times (median 1.16) over μ+ψσ at whole-cluster reads,
nothing at the cluster level beyond (μ, σ) gets more than 1.09, and even ten of the twenty true neighbours do not
locate the other ten. The proposals' bound of "about 1.5" holds against everything tried here. In the model's sense,
**no**: the gap exceeds the fitted pair model's chance placement by 1.1 to 2 times, because real answers are
concentrated in fewer clusters than independent draws would be. That excess is a property of the realisation (which
rows exist near q), not of anything a cluster summary carries, so it is not headroom for orders; it is headroom only
for a reader that reads less than whole clusters (the audit's rank 1) or stops per query (M1, stops). Caveat: "any
summary" was tested with the summaries above, not all summaries; a summary that stored the cluster's rows near
every direction is the cluster itself.

## M5. What makes a good seed

Target: rows at recall 0.95, μ+ψσ, fixed count, test queries. Functionals use no test query: M_r, m_Z, s_Z and the
explained share in the queries' metric use 1,000 held-out training queries (`qtrain` for glove and LAION text; for
yahoo and LAION images, corpus rows used as queries, themselves excluded); the rest use no queries. [T5]

**Three seeds per size** (16 groups): mean Spearman between −0.31 and +0.19 for every functional, and the
functional's best seed is the best seed in 25% to 50% of groups (chance: 33%). Nothing predicts.

**Ten seeds, LAION, 2,000 rows a cluster.** Rows vary with sd 3.5% (images) and 3.6% (text); best over worst 0.90
and 0.89 (μ order: sd 4.6% and 3.9%, 0.85 and 0.87). Spearman (p) with rows, expected sign in brackets:

| functional | images | text |
|---|---|---|
| M_r, μ+ψσ key (+) | −0.31 (0.38) | +0.04 (0.91) |
| M_r, μ key (+) | +0.45 (0.19) | −0.24 (0.51) |
| ρ̂ = m_Z/a_K (−) | −0.58 (0.08) | +0.30 (0.40) |
| explained share, queries' metric (−) | **−0.83 (0.003)** | −0.54 (0.11) |
| explained share, no queries (−) | +0.26 (0.47) | −0.55 (0.10) |
| share of a row's 10 nearest rows in its own cluster (−) | +0.04 (0.91) | −0.15 (0.68) |
| k-means objective, SSE (+) | −0.26 (0.47) | +0.55 (0.10) |
| cluster-size CV (+) | −0.52 (0.13) | +0.28 (0.43) |

Conjecture 1.5 (c), second part, R² of ln(rows) across the ten seeds: on (m_Z, s_Z) 0.40 (images) and 0.08 (text);
on the k-means objective 0.21 and 0.27; on the explained share in the queries' metric 0.66 and 0.27.

**Verdict on proposal 01, test 3** (bar: "a rank correlation of at least 0.7 between M_r on held-out pairs and rows
read"; and (m_Z, s_Z) explaining at least half the variance, the objective less than a fifth): **fail** on both
parts. The proxy the proposal named in passing, tr(B_P Σ_qq)/tr(T Σ_qq), is the only functional with a correlation
past 0.7 (images; ten seeds is weak evidence, p = 0.003 before any correction for eight functionals). The seed spread
itself is small at 1M: picking the best of ten by an oracle would save 4% to 5% of rows over the mean seed.

## Timings

The harness's `READY` did not exist when the counts were finished. **Timing is pending.** The counts are in
`out/counts.csv` (one row per dataset, kind, rows per cluster, seed, order, stop and recall, with `centres_scored`,
`clusters_read` and `rows_read` as means per query), ready for `harness/timing.py`'s `relative(...)` against the
`<dataset>:<kind>:pc2000:<recall>` baselines. Two cautions for that conversion: these are idealised whole-cluster
counts with exact σ (the library touches every row of a read cluster too, but reads stored vectors for few), and the
sub-cell orders score about 16 K centres.

## What this changes

- **Proposal 01, Direction 1.** Proposition 1.1's Neyman–Pearson reading and the functional M_r survive: M_r on
  held-out pairs predicts rows within 15% with nothing fitted. Conjecture 1.5 (a), (b) are refuted on these data, and
  Law (1.2) should be carried as a one-recall fit [model, fitted], not a law in recall: it gets the size dependence at
  one recall and is 1.4 to 2.8 times low at 0.99. Theorem 1.3 is not contradicted (no static order beat it), but its
  model mis-states the footprint by 1.5 times, so "what follows" item 1 should cite this gate's direct tests, not the
  model, for the 1.5 bound. Conjecture 1.5 (c) fails; seed selection by M_r should not be built.
- **Proposal 02, Direction 2.** The two-radius general form fails on three of four query sets, by 2 to 5 times
  before the common factor; the closure "a neighbour's centre score is √ϑ·z_N" is the weak step (as its §2.9 feared
  for LAION text, and it fails as badly on LAION images). Direction 1's hub term (propensity) bought nothing, also on
  OOD text.
- **The audit.** Its missing measurements 1 to 4 now exist for four query sets at four sizes: the oracle stop for a
  mean recall, the footprint (counted: 2.6 to 5.1), the clairvoyant gap at 0.99 (3.1 to 26.5), and one
  in-distribution and one OOD set on one corpus (OOD nearly doubles the gap on LAION). Rank 2 ("fewer clusters
  through the order") should be marked: ceiling clairvoyant, attainable by orders and summaries ≤ 1.4 times. Rank 3
  (the stop) gains support: 2.8 to 3.3 times at 0.99 in this idealised reader.
- **For the programme.** Work on cluster orders and cluster summaries for whole-cluster reads should stop at the
  (μ, σ) order; the gap is in which rows exist near q, and only reading less than a whole cluster, or stopping per
  query, reaches it.
