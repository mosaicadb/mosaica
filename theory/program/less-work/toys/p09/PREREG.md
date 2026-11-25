# Proposal 09: what was fixed before the held-out arrangements were computed

Written 25 November 2026, after the development run and before any output of `chain1.sh` or `seeds.py` was read.

**Development data (looked at).** Yahoo, seed 0, 125 rows a cell: free nested cells, flat cells, shared-codebook cells
(`add`, G = 9, raw) and the 2,000-row parents; test queries and 5,000 corpus rows as queries
(`run_arr.py yahoo 0 125 nest,flat,add9,parent`, `summ.py`, `decomp.py`, `split.py`). Everything in the gates'
RESULTS files (rows and variance shares of all arrangements) had been read.

**The functionals, fixed.** For an arrangement (cells, key y_c(q)) and build pairs (q, x), q a corpus row removed
from its own cell's mean and from its own answers (or a training query), x one of its ten nearest rows:

1. a(q, x) = y_{c(x)}(q), the answer cell's key; G_q the law of the keys over cells weighted by rows;
   U(q, x) = Ḡ_q(a(q, x)); Λ_q(β) = ln Σ_c η_c exp(β y_c(q)); rate(q, x) = sup_β [β a − Λ_q(β)] over the grid
   β = 0, 4, …, 240.
2. **Ξ_r = the lower (1 − r)-quantile over build pairs of rate(q, x)** (primary, new). Prediction: arrangements of
   one corpus at one cell count rank in rows as they rank in −Ξ_r, and rows_A / rows_B ≈ exp(Ξ_r(B) − Ξ_r(A)).
3. N·M_r on the build pairs (the known functional of proposal 01, Conjecture 1.5 (c)), as the comparator that the
   structural functional must not fall far behind.
4. The structural claim (**field invariance**): between arrangements of one corpus with the same number of cells, the
   field G_q of one arrangement evaluated at the answer keys of the other reproduces the other's N·M_r within 15 %;
   the difference in rows is in the answer keys, not in the field.
5. The comparator that should fail: the share of score variance explained, per query then averaged (ϑ).

**Predictions on arrangements not yet computed.**

- P-a (shared codebook, LAION seed 0, 31 rows, image queries; then text, and 125 rows): Ξ_0.9 and N·M_0.9 on the
  build pairs rank free nested cells ahead of shared-codebook cells (`add`, G = 8, exact means of the composed
  cells), with exp(ΔΞ) within a factor 1.35 of the measured ratio of test rows (the gate measured about 2.1 for the
  same cells with exact means), while ϑ ranks them the other way on image queries. Field invariance holds (item 4).
- P-b (flat against nested, yahoo seed 0, 31 rows, leave-out keys and exact keys): Ξ_0.9 ranks flat ahead of nested
  with exp(ΔΞ) within a factor 1.35 of the measured ratio (the gate measured 1.6), and ϑ differs between the two by
  less than 0.01. (At 125 rows the development run gave ϑ = 0.5322 for both, rows 3,505 against 4,850, exp(ΔΞ) 1.44.)
- P-c (ten seeds, LAION, 2,000 rows a cluster, μ key): first the ceiling, the split-half reliability of the seed
  effect in the test rows (Spearman between rows on queries 0–499 and 500–999 across the ten seeds). Prediction: no
  functional correlates with rows above that ceiling; Ξ_0.95 and N·M_0.95 on 5,000 build queries have the right sign
  (negative for Ξ, positive for M) on both query kinds. If the ceiling is below 0.5 the ten-seed table cannot rank
  any functional and the measured −0.83 for the queries'-metric share is not evidence for it.

**Failure.** If on P-a or P-b the primary functional ranks the two arrangements the wrong way on build pairs, or is
off by more than 1.35, it is not the functional and the proposal says so.

## Addendum, 08:40 UTC: candidate partitions (`cand.py`), written while the first run was fitting, before any of its rows were read

Predictions for the candidates of `cand.py` at 2,000 rows a cluster (yahoo; LAION image and text), mean key, three
seeds:

- P-d (the functional on partitions never seen). Across the candidates of one seed, Ξ_0.9 on the build pairs
  (gate A's 5,000 corpus rows as queries) ranks the candidates as their in-distribution test rows at recall 0.9 rank
  them: Spearman at least 0.8 in each seed. The variance share ϑ does not (in particular `qmet`, which maximises ϑ in
  the queries' metric by construction, has the highest ϑ and not the fewest rows).
- `qmet` in distribution: ϑ above `base`, rows not below `base` by more than 10 %.
- `ib`: no gain above 10 % in distribution (the Gaussian model's optimum is not the data's: gate A refuted the model).
- `aniso`: within ±10 % of `base`.
- `smooth`: 5 to 20 % fewer rows than `base` at recall 0.9 and 0.95 in distribution; a higher share of a row's
  neighbours in its own cell.
- `route` (base's cells, fitted routing vectors): 10 to 30 % fewer rows than `base`'s mean key in distribution.
- For OOD text I make no prediction for `smooth` (its graph is in-distribution); `qmet_text` and `ib_text` are the
  candidates that could gain there, and whether they do is the test.

## Addendum, 09:04 UTC: the neighbour weight λ (Identity 6.2), before `cand_pc2000_lam.csv` existed

Seen so far: yahoo, 2,000 rows, three seeds: `smooth` (λ = 1) reads the same rows as `base` with the mean key (0.999
at recall 0.9) and 0.88 to 0.90 with μ + ψσ; its isotropic share is lower (0.272 against 0.279) and its share of
neighbours in the own cell higher (0.72 against 0.61 to 0.67). Identity 6.2 says λ trades the radial part against
the directional part. Prediction: at λ = 0.1 and 0.3 the mean-key rows fall below `base` by 2 to 8 % (a gain that λ
= 1 gave away on the radial side), and the μ + ψσ gain is between `base`'s and λ = 1's. If the mean-key rows at both
λ are within 2 % of `base`, the trade-off of Identity 6.2 is not what limits `smooth`.

## Addendum, 09:46 UTC: LAION, the neighbour weight; written after LAION seed 0 of `cand.py` (λ = 1) was read

Seen: on LAION seed 0, `smooth` at λ = 1 is neutral (image, μ + ψσ: +0.5 %, +3 %, −5.5 % at recall 0.9, 0.95, 0.99;
text −5 %, −5 %, +2 %) where yahoo gave −10 to −12 %. Prediction for λ = 0.1 and 0.3 on LAION, three seeds: no
better than λ = 1 by more than 5 % on images (the gain on yahoo does not transfer: LAION's cells already hold 0.70
of a row's neighbours against yahoo's 0.61). If λ = 0.3 gives 8 % or more on LAION images with μ + ψσ, `smooth` is a
recommendation for both corpora; otherwise it is a yahoo result to be tested on glove.

## Addendum, 09:58 UTC: the neighbour-graph refinement (`graphlp.py`), before it ran

A hard form of `smooth`: three sweeps of label propagation on the approximate 10-neighbour graph from prep's cells.
Prediction: the share of neighbours in the own cell rises above `smooth`'s (0.72 on yahoo); with μ + ψσ it reads
within 5 % of `smooth` (0.85 to 0.95 of `base` on yahoo, 0.95 to 1.05 on LAION images); with the mean key it is no
better than `base` (it gives up radial key as `smooth` at λ = 1 does). If it reads under 0.8 of `base` on either
corpus, co-location is worth more than `smooth` showed and a proper graph partition becomes the first arm of T3.
