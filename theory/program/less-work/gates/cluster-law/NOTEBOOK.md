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
