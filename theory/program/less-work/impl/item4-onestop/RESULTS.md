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
