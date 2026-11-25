# Hardness gate: notebook

In order of doing. Every computation pinned to core 2 (`taskset -c 2`), one BLAS thread. Everything counted is the
**idealised reader** of the cluster-law gate (whole clusters, exact scores inside a read cluster, exact μ_c and σ_c(q)),
not the library's reader.

## 25 November 2026

**Read.** `cluster-law/RESULTS.md` (M3a, M3b, "A static stop does better than all of these", Timings),
`cluster-law/{common,laws,orders,stops,timings,pass}.py`; `A-static-floor/RESULTS.md` T1b; `harness/timing.py`,
`model.json`; `open-cost/RESULTS.md` §1; `06-approximate.md` Theorem 6.2.4; `theory/README.md` (status tags).

**What is reused.** No row is re-read for the 2,000-row partitions: the cluster-law pass files
(`/home/user/liminal-data/work/cluster-law/<name>/pass_pc2000_s<seed>.npz`) hold, for every test and training query
and every cluster, exact μ_c, σ_c(q) and the cluster's 10 best scores (corpus-row queries already exclude themselves).
From these the whole idealised reader is replayed: the order μ_c + ψσ_c, the running 10th best t̂_j after j clusters,
which cluster each of the current top 10 came from, and true neighbours found (truth and assignment from `prep`). The
cluster-law helpers (`query_sets`, `found_matrix`, `gauss_tau`) are imported, not copied; gate A's LP oracle
(`stops.py: qstop`) is re-implemented to also return each query's allocation; the one-price cut is `orders.py:
oneprice` with the normal law, κ ∈ {1, 4, 16} chosen on training per recall.

**Training sets.** As the earlier gates: glove `qtrain_item`, LAION `qtrain_text`; yahoo and LAION images 1,000 corpus
rows (gate A's `sample_nn`, truth excluding the row itself). Transfer: LAION text with the corpus-row set (the image
training set) instead of its own text training queries; LAION images with 5-fold cross-validation over the test
queries (flagged; everything, including ψ, κ and the cut thresholds, is then chosen on the test queries).

**Honest protocol.** Every model is fitted on training queries; dials are chosen on training with *out-of-fold*
predictions (5 folds by query), so the training curve has no in-sample optimism; the chosen dial (interpolated between
two grid points as gate A interpolates) is carried to test and the delivered recall reported. Separately the dial is
interpolated on test to equal mean recall, as the other gates do.

**Stops built** (`run.py`):

- references: fixed count; static one-price cut (normal law); `built_psi` (stop when no unread μ_c + ψσ_c... in
  the cluster-law form: least unread ζ_c(t̂) ≥ θ); the normal-law expected-unread stop of cluster-law M3b; LP oracle;
  each query ≥ r; all-ten.
- predict-then-read: a model on pre-read features predicts log clusters (target: all ten held, or the LP oracle's
  allocation at the recall in question); the query reads ⌈s·prediction⌉ clusters, s the dial.
- learned one-price: a Poisson model on pre-read pair features predicts true neighbours in each (query, cluster) pair
  among the first J = min(K, 400) of the order; read every pair whose predicted gain per row is above one price.
- sequential marginal gain: after j clusters a Poisson model predicts true neighbours in the next cluster; stop when
  predicted gain per row < λ (Theorem 6.2.4's form). Two feature sets: "cheap" (O(1) per decision given the reader's
  state) and "full" (adds the normal-law expected unread count and the least unread ζ, O(K) a decision).
- sequential learned remaining: the same, predicting unread true neighbours; stop when ≤ θ (a learned M3b).
- cheap baselines: patience (stop after p clusters that add nothing to the top 10); one feature (ζ of the next
  cluster at t̂ ≥ θ).

Models: ridge / Poisson GLM (standardised, clipped at 5 sd) and LightGBM (100 trees, 15 leaves for step and pair
models; 200 trees, 7 leaves for the 1,000-row query-level models). Training rows for step and pair models: every
step/position to 40, then every 4th.

**First run, yahoo seed 0 (2 min).** Works. Static one-price 18.2k rows at 0.95 against the fixed count's 24.9k (0.73);
the best learned stop 18.3k; LP oracle 10.1k. R² of log(clusters for all ten) from pre-read features 0.51 to 0.54.

**Dead end / bug 1.** `K > J` (LAION, glove) broke the one-feature rule's slicing; fixed (`mu_o[:, 1:J]`).

**Dead end / bug 2.** On LAION images the unclipped Poisson GLM diverged (lbfgs, exp overflow from a few heavy-tailed
standardised features): its out-of-fold training predictions differed from the full-data fit, and the dial carried
from training delivered 0.968 for a target of 0.9. Fixed by clipping standardised features at ±5 sd and a larger
ridge (α = 10⁻³); all configurations re-run from scratch with the fix (the first outputs are kept in
`/home/user/liminal-data/work/hardness/old_v1/`, not used).

**Runs** (`chain.sh`, in this order, each 2–3 minutes at the machine's load of 5–6): yahoo exact ×3, LAION image and
text exact ×3, glove exact ×3, LAION text with corpus-row training ×3 and LAION image 5-fold CV ×3, μ-only for all four
sets ×3, then `light.py` for LAION at 1,000 rows a cluster (2.5 min a seed) and the exact runs there ×3 per kind. 54
runs, no failures after the two fixes above. LAION pc1000 checked against gate A (fixed count 7.10k vs 7.27k, LP oracle
3.39k vs 3.48k rows at 0.9, seed 0 against gate A's mean).

**First reading (after the 12 exact runs).** Every learned stop lands on the static one-price cut: best 0.94–1.01 of
its rows at 0.9 and 0.95. The kill bar is met on the main runs; nothing in the later runs (transfer, μ only, 1,000 rows)
changes that.

**Diagnostic added (`diag.py`)** to say *why*: how good would a pre-read prediction of the LP allocation have to be?
With independent normal error at a set R², predict-then-read needs R² ≈ 0.9 to reach 0.85 of the static cut at 0.95;
measured R² is 0.43–0.61. And the single best pre-read feature (the one-price cut's own cluster count or the entropy
of the expected-neighbour profile) has nearly the model's rank correlation: the model learns the static cut back.

**Findings that were not expected.**

- GBM never beats ridge/GLM on the query-level targets (1,000 queries), and is no better as a stop; with its
  evaluations charged it is worse (the learned one-price cut with a GBM costs 1.27 × the fixed count's modelled time at
  0.95 on images).
- Patience and the one-feature rule, which need no model, are 1.1–1.5 times the static cut (worse than the static cut,
  though better than the fixed count): they spend early clusters on every query that a static cut spends only on hard ones.
- Corpus rows as training queries fail for OOD text in a way that matters even for the static cut: its dial chosen on
  corpus rows delivers 0.77–0.78 for a target of 0.9.
- In the μ-only reader the learned stop gains 11–16% over the μ-only static cut (yahoo, text): there the plug-in
  profile is poorer (σ̄_c, not σ_c(q)), and the after-read features make up part of it. Still well above the exact
  static cut.

**Not done.** No wall-clock timing (as instructed); time is the harness model only, LAION only. A sequential stop that
re-scores every unread cluster after each read (a dynamic one-price cut) was considered and not built: the sequential
marginal-gain stop already sees the next cluster's ζ at t̂, the expected unread count and the least unread ζ, and its
per-step gain R² is 0.42–0.49; nothing suggested re-ordering would add more than cluster-law M3a's order results allow
(≤ 10%).

`tables.py` → `out/tables.md`; RESULTS.md assembled from it and from `out/best_per_family.csv`.
