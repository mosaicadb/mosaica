# Gate A notebook: static cluster reading against data

In order of doing. Times are wall-clock on the shared VM, one pinned core (`taskset -c 0`, one BLAS thread). Everything
counted here is an **idealised static reader** (whole clusters, exact per-cluster mean score and exact spread from
every row, exact search inside a read cluster), not the library's reader.

## 24 November 2026

**22:39. Read** `theory/README.md`, `00-notation.md`, proposal 01 §0–§1.9, proposal 02 §0–§2.9, the audit §0, §2.1–§2.4,
§2.7, §5, the leaves-study input, and `gates/prep.py`. Prep had finished glove and yahoo; LAION was running.

**Bars quoted before running** (verbatim from the proposals):

- 01 §1.7 test 1: "predicted rows within 15% of measured at recall 0.9 and 0.95 on the 1,000-query sets with nothing
  fitted; the two estimates of ρ̂ within 0.03 of each other. If the keys' law over cells is far from normal, or the two
  estimates differ by more than 0.05, the pair model is not the description and (1.2) is a curve fit." The
  nothing-fitted prediction is Conjecture 1.5 (a): rows ≈ N·Φ̄(m_Z − z_r·s_Z); the two estimates are (b):
  m_Z = ρ̂·a_K and s_Z² = 1 − ρ̂².
- 01 §1.7 test 2: "one ρ per query kind fits rows touched at 1,000 to 8,000 rows a cluster within 10% at recall 0.9
  and 0.95."
- 01 §1.7 test 3: "Conjecture 1.5 (c) as stated, with a rank correlation of at least 0.7 between M_r on held-out
  pairs and rows read." 1.5 (c) also says "(m_Z, s_Z) explain at least half of its variance across seeds while the
  k-means objective explains less than a fifth."
- 02 §2.7: "(a) Across the grid the prediction is within 25% of the count after one common factor is allowed …
  (b) The predicted local v between 0.96M and 9.65M at 2,000 rows is within 0.08 of the measured row exponent. (c) ϑ at
  a fixed K moves by less than 0.03 across the nested sizes." (b) and (c) need nested corpus sizes, which prep does not
  make; they are not tested here.
- 01 §1.2 "what follows", item 1: "by any order, key or cluster summary over this partition, a factor of at most
  about 1.5; the rest is which cells happen to hold the k rows."
- 02 §1.7's bar (exp(IB − E_km) for text prompts) needs the canonical-correlation estimate, which is not in this
  gate's brief; not tested.

**Design decisions.**

- Query sets: the 1,000 test queries of each kind are used for every reported count. Build-time functionals that need
  a query sample use a disjoint training sample of 1,000: glove `qtrain_item[:1000]`, LAION `qtrain_text[:1000]`;
  where prep has none (yahoo, LAION images) 1,000 corpus rows used as queries with themselves excluded from their
  answers (`knn_sample.py`, 5,000 random rows, exact 10-NN). Propensity ("hub") counts come from a further disjoint
  sample (training rows 1,000 onwards).
- Fixed count: every query reads its first m clusters; mean recall and mean rows are linear-interpolated between
  integer m (a fractional last cluster, as Proposition 1.1). Recall is the mean share of the exact top 10 (by prep's
  f32 inner product) found.
- Per-query oracle stop for a mean recall: the least mean rows over per-query stopping points, by the greedy fill of
  each query's concave (rows, recall) hull (the LP relaxation of the knapsack the audit's §5 item 1 asks for). It is a
  lower bound on any stop with that order, attainable with one fractional query.
- The clairvoyant order ranks clusters by true neighbours per row, N_c/n_c (as I5).
- μ_c + ψσ_c: ψ from {0, 0.5, …, 4, 5, 6, 8}, best ψ chosen per recall target on the test queries themselves
  (optimistic for this order, which only strengthens a finding that it is far from the clairvoyant).
- Sub-cells for Measurement 4: every cluster of the seed-0 partitions split into up to 16 sub-cells by the build's
  own spherical k-means (`subcells.py`). Rows are still read in whole clusters; only the order uses the sub-centres.

**22:40.** `knn_sample.py` on glove and yahoo: 47 s and 41 s; each sampled row found itself in its top 11.
**22:45.** `subcells.py` glove (60 s), yahoo running. `accum.py glove` started (2,000 queries, 12 partitions, 4
sub-cell partitions).
**22:47.** `accum.py glove`: 145 s. Spot check: one cluster's mean and spread of q·x recomputed directly agree to
float precision; the training queries' truth reproduces prep's scores.

**22:50.** First `analyse.py glove`. Three things went wrong or surprised, in order:

1. The first Poisson-regression ("GLM") orders were *worse* than μ+ψσ (at 8,000 rows a cluster four times worse). The
   features included log-normal-tail rates of −10⁴ and the IRLS diverged. Fixed with clipping at −50, a ridge of 1 and
   step halving that never lowers the likelihood; after it the GLM on (μ, σ) alone reproduces μ+ψσ within 3%, which is
   the check that the fit works.
2. The "pseudo-rate" diagnostic (order clusters by the query's neighbours ranked 11 to 100 per row) is no better than
   μ+ψσ on glove: 13% of the top-10 rows sit in a cluster that holds none of ranks 11–100.
3. The per-query oracle stop for a *mean* recall (the LP fill over queries) is 3 to 3.5 times below a fixed count. It
   reaches mean recall by abandoning hard queries, so a second stop was added: "each query ≥ r" (as I6).

Added after the first look: `gauss_lograte` (expected true neighbours per row if each cluster's scores were normal,
with the query's τ estimated from the clusters alone: a likelihood-ratio order from (μ, σ)), the same summed over the
16 sub-cells, and the tail masses of the standardised keys over cells.

**22:58.** Floor check: `analyse_fns.floor_share(256, 0.8, 0.9)` gives 0.0597; proposal 01's table prints 0.0609
(and 0.0916 against 0.0934 at 0.95). A bivariate-normal CDF and a quadrature both confirm 0.0597 delivers recall
0.9003, so the proposal's floor is about 2% high; immaterial here. Law (1.2) reproduces the proposal's 0.0871, 0.1269
and 0.0680 exactly.

**23:00. First tables, glove and yahoo** (`tables.py`). Headline before LAION:

- Conjecture 1.5 (b) fails outright: s_Z is 1.2 to 1.7, above 1, so s_Z² = 1 − ρ̂² has no solution, and m_Z/a_K is
  1.00 to 1.66. The keys over cells are heavy-tailed: 0.4% to 1.7% of the row mass has a standardised key ≥ 3 (normal
  0.135%), 0.1% to 0.6% ≥ 4 (normal 0.003%). The nothing-fitted prediction is off by ×1.5 to ×3 on glove (high) and
  ×0.15 to ×0.8 on yahoo (low).
- M_r itself, the empirical quantile, predicts the same queries' rows within 6%: the functional is right, its
  normal summary is not. Added T3a': M_r from *held-out* training pairs against the test rows.
- One ρ per dataset fits glove within 1.34× and yahoo within 1.20× at 0.9 and 0.95 (bar 10%): the law's dependence on
  recall is too shallow; across sizes at one recall yahoo is flat.
- No summary tried closes more than a fifth of the gap (best: 16 sub-centres a cluster with normal-tail rates, 0.71
  to 0.97 of μ+ψσ's rows, scoring 16 times the centres).

Added the **split-half test** (T4c) and a split-half arm to `model_sim.py`: in the pair model the answers are
independent given q, so one half's cells cannot beat a q-based order on the other half (simulated: split/μ = 0.99
to 1.04 at K = 256, ρ = 0.8).

**23:05. Split-half, first look** (T4c). On glove and yahoo the other half's cells give split/μ+ψσ = 0.98 to 1.03
at recall 0.95 and 0.99, and 1.10 to 1.12 (worse) at 0.9 on yahoo. Checked by hand at lower recall: the split order
does help at recall 0.5 to 0.7 and then stalls, because only 63% to 78% (glove) and 78% to 86% (yahoo) of one half's
answers sit in a cluster holding any answer of the other half (`coverage.py`). The answers that set the read at
recall ≥ 0.9 are the isolated ones, and the other half says nothing about them.

**23:08.** `model_sim.py` (pair model at the fitted ρ of the μ order, glove 0.775 and yahoo 0.896, D = 32 and 128,
100 rows a cell, 2,000 queries): first run, then rerun with the split coverage added.

**23:15. LAION memory.** `knn_sample.py laion` reached 5.3 GB resident: a 5,000 × 50,000 score block, its negation and
int64 argpartition indices. Killed; chunk cut to 10,000 rows (and `accum.py`'s to 10,000) and restarted. The glove and
yahoo runs used the same code at 50,000 rows and n ≤ 384 without exceeding 4 GB; their outputs are unaffected. The
machine is shared with gates B and C and the harness from here on, so wall-clock times below are not comparable.

**23:16.** `knn_sample.py laion` done (136 s): 4,995 of 5,000 sampled images found themselves in their top 11; the
other 5 have more than ten exact duplicates (LAION holds duplicate images), and their "neighbours" are duplicates at
cosine 1. `seeds10.py laion` made seeds 3 to 9 at 2,000 rows a cluster (K = 500; seeds 3 to 5 leave a cluster of one
row, as the build's k-means can when it re-seeds an empty cluster in the last pass).

**23:16. LAION prep restarted by someone else** (its log restarts at 23:15:54; not by this gate). The corpus is
rewritten by the restarted job with identical content (the load is deterministic). The sample and the seven partitions
were made from the file before the restart; they are re-checked against the rewritten corpus below before use.

**23:35.** LAION prep finished (`meta.json`). Re-check against the final corpus: the seven extra partitions' stored
assignments equal argmax over their centres on 20,000 random rows (all seven: 1.0), and 100 sampled rows' neighbour
scores reproduce to 8·10⁻⁷. Prep's own LAION partitions at 1,000 and 2,000 rows a cluster also leave clusters of 1 to
21 rows, so seeds 3 to 5 are not unusual. `subcells.py`, `accum.py` and `analyse.py` on LAION started in sequence.
`model_vs_data.py` written (the pair model's chance placement against the data, T4d).

**23:38.** LAION `accum.py` (180 s) and `analyse.py` (300 s). One more GLM failure: on LAION text at 1,000 rows a
cluster the learned orders read 9 to 49 times μ+ψσ's rows. Cause: clusters of one row have σ_c = 0 and log σ = −∞
in a feature. Fixed by flooring σ at 10⁻⁶ inside the log; the LAION analysis was rerun (the glove and yahoo runs have
no zero-spread clusters at seed 0, and their GLM rows were checked to be sane, 0.77 to 1.04 of μ+ψσ).

**23:40.** `model_sim.py` on LAION at the fitted ρ of the μ order (images 0.878, text 0.786). `model_vs_data.py`
extended to split the model-over-data gap into its μ side and its clairvoyant side: the excess is mostly the
clairvoyant's (real answers clump).

**23:45.** Tables rebuilt (`out/tables.md`, `out/model_vs_data.md`, `out/coverage.csv`, `out/counts.csv`,
`out/rho_fits.csv`, the model's raw output `out/model_*.txt`). Ten-seed R² for Conjecture 1.5 (c) added to T5.
`RESULTS.md` written; every range quoted in it was re-derived from the CSVs by script before it was written, and
six ranges in the first draft were corrected that way (μ/μ+ψσ on LAION is 1.81 to 3.58, not "1.8 to 2.6"; s_Z > 1 in
28 cells, not 26; footprint ratio to the model 0.52 to 0.74; best-of-ten seed saving 4% to 5%, not 6%).

**Not done.** Proposal 02's bars (b) and (c) (nested corpus sizes) and its Direction 1 bar (canonical correlations,
exp(IB − E_km)); the timing conversion (the harness's `READY` was absent at 23:45; counts in `out/counts.csv`).
Duplicated code: `analyse_fns.py` repeats three closed forms of `analyse.py` so `tables.py` can import them without
running the analysis; `model_sim.py` repeats `curves`/`at`.
