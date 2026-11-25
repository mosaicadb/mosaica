# The self-correcting order under a region set

Why d999606's k-NN needs more rows than f528836's under region-25, and what to change. Everything here is counted in
rows and clusters; nothing was timed.


> **Code.** The study's test hooks (`STUDY_POOL`, `STUDY_CENTRES` in `adaptive.rs`) and its two ignored tests
> (`e2e::study_region_order`, `e2e::study_region_probe`) are not in the library: they were written against d999606's
> k-NN loop, which the approximate k-NN speed-up (`research/ann-speedup/`) has since rewritten, pooling the moments
> over every cluster read directly, as recommended here.
> They are on the branch `study/region25-order` at 76f3b9f, which reproduces these numbers.

## Summary

**Cause.** The order is not at fault; the stop is. d999606 estimates delta and rho once, from the clusters read
directly while fewer than k items are held. With k = 10 that is one cluster (and none at all for a fifth to a third of
the queries under region-25, whose ten come from small clusters first). One cluster stands for the others only when the
clusters' visible rows sit alike, and under a region set they do not: the shift of a cluster's visible rows is near 0
on average with a spread of 0.3 to 0.5 sigma, and about 90% of that variance lies between the clusters of one query.
So the frozen delta is one draw of that noise (p10 to p90 of −0.9 to +0.3) and the frozen rho is one cut cluster's
(0.71 to 1.16). The stop's multiplier delta + psi rho then differs from query to query (at psi 7: 4.5 to 8.3), some
queries stop early and lose recall, others read on, and the mean rows at a given mean recall rise 1.2 to 3.3 times
over the same order with a plain stop (on five of the six datasets of 384 dimensions and more; bioclip, where most
queries form no estimate, is within 0.95 to 1.19).

**Fix.** Do not freeze the estimate. Pool the moments over every cluster read directly for the whole query, as
PLAN.md's first self-correcting order did. Through the library's own reads this takes region-25 to 0.33 to 0.92 of
d999606's rows on those six datasets (iNaturalist at recall 0.9 alone is at 1.06), keeps the in-cluster bottom sets
as they are, and leaves the other sets within about 10% either way but for region-1 (up to 18% more rows). It costs no session state.

**A second step, measured and left open.** A per-cluster visible centre (the mean of each cut cluster's visible rows,
computed once when the visible set is set) makes each cluster's shift exact, so delta is 0 by construction and the
query estimates only rho. On top of pooling it needs 0.76 to 1.02 of the rows under region-25 at recall 0.9 to 0.95 and 0.63 to
1.00 under random-1, for one pass over the visible rows per session (70 to 400 queries to pay back under region-25).

## What was run

`study_region_order` (`crates/liminal/src/v2/e2e.rs`) replays the probe with every cluster read whole: the stream by centre +
lambda rad s, the window of 8, the read of the window's largest order key, the stop on the window's largest stop key,
and clusters of at most 16 visible rows read as they leave the stream. Truth is brute force over the stored vectors;
k 10; 100 queries. It reports each rule twice:

- **order alone:** the same number of clusters read for every query, a query reading nothing after its last true
  hit (the earlier studies' measure);
- **with the stop:** psi swept from 0 to 24, mean rows at the mean recall, interpolated.

The visible sets are the prep's (none, random-1, random-25, region-1, region-25); a region set at 60% made as the suite
makes its own; the top and bottom quarter of all rows along the mean query (a fixed set that correlates with every
query's scores); and per query each cluster's bottom 25%, bottom 1% and top 25% by score.

`study_region_probe` runs the library's own `knn` with two test-only switches added to `adaptive.rs` (pooled
moments; a per-cluster centre replacing mu_c in the keys), `fixed_costs` pricing the reads, so that the path choice
and the direct batch are the real ones.

The replay of d999606's rule agrees with the library at psi 3, 4 and 5 under every filtered set on all eight datasets
(recall equal to three places, clusters within 1.5%; `logs/*.log`, the `check` lines). Unfiltered it differs by up
to 25% in clusters, because the library's first cluster is sometimes read on the index path and then no estimate is
made.

Datasets: yahoo (384), LAION (512), arxiv, landmark and bioclip (768), iNaturalist (2048); glove and SIFT as
guardrails. Fits at the pinned group rule.

## 1. The order against the stop, region-25

Rows to recall 0.9/0.95/0.98/0.99 (`summary-replay-order-rows.md`, `summary-replay-stop-rows.md`; clusters in the
`-clusters` files and `tables/`).

**Order alone.**

| Order | yahoo | LAION | arxiv | landmark | bioclip | iNaturalist |
|---|---|---|---|---|---|---|
| Oracle (hits per row) | 3210/3744/4139/4294 | 4079/4765/5261/5445 | 3101/3677/4133/4306 | 2732/3127/3421/3553 | 2610/3066/3410/3536 | 2444/2844/3162/3288 |
| mu + z(1, v) sigma (f528836) | 7914/10777/14497/17013 | 22699/31202/42223/48213 | 6882/9883/11996/12658 | 4062/5406/6647/7367 | 4986/5702/6457/7448 | 4083/4923/5736/6638 |
| mu + 3 sigma | 7171/9996/13228/14721 | 15312/24818/30767/34324 | 6635/8759/10271/11778 | 4189/5199/6079/6796 | 4421/5246/6199/6452 | 3772/4477/5307/5758 |
| Self-correcting, frozen (d999606) | 7525/9958/12980/14687 | 15506/23560/30795/34629 | 6795/8770/10368/11757 | 4188/5240/6077/6783 | 4463/5232/6416/6999 | 3782/4599/5283/5876 |

d999606's order is within 5% of mu + 3 sigma (8% on bioclip at 0.99) and needs fewer rows than f528836's on all six
but for landmark at 0.9.

**With the stop.**

| Order and stop | yahoo | LAION | arxiv | landmark | bioclip | iNaturalist |
|---|---|---|---|---|---|---|
| f528836: mu + z(1, v) sigma, stop mu + psi sigma | 9397/16209/30098/44707 | 32404/57937/106825/143674 | 9362/16716/27164/38186 | 5944/10189/18416/24215 | 6696/9569/13898/20323 | 5331/8743/17242/28503 |
| mu + 3 sigma, stop mu + psi sigma | 8109/14783/25888/37270 | 27703/50231/100813/127875 | 7989/13336/22064/31119 | 4627/8502/16974/22670 | 5144/6992/11585/17856 | 5109/9853/16966/26895 |
| d999606: frozen order, frozen stop | 11206/24622/50392/72224 | 45338/89137/149362/181000 | 12240/22259/54830/104514 | 5630/11430/23370/33258 | 5162/8219/14555/19787 | 6377/13353/23255/36529 |
| d999606's order, plain stop mu + psi sigma | 8415/14484/26550/38129 | 26979/45493/95530/124468 | 8030/13239/22325/31349 | 4663/8494/16626/22559 | 5462/7527/12264/17789 | 5238/9043/16979/28021 |
| mu + 3 sigma order, d999606's stop | 11918/24713/55165/78110 | 49189/91186/155620/192983 | 12640/23342/60531/104289 | 5644/11582/27069/36134 | 5359/8114/11891/18432 | 6494/13371/23278/37473 |
| Pooled order and stop | 8614/15072/28443/35053 | 20974/38131/72919/92603 | 8506/13971/22625/33151 | 4932/8294/16817/23572 | 5040/7042/11883/14873 | 6574/11145/20821/30771 |
| Visible centres, pooled | 7390/13009/24001/33632 | 18096/33695/61085/87776 | 6987/13283/21836/30456 | 4575/7459/15187/21112 | 4718/6863/11074/15382 | 5073/9364/18756/26678 |

Swapping the stops moves the loss with the stop: d999606's order with a plain stop is as good as mu + 3 sigma, and
mu + 3 sigma with d999606's stop is as bad as d999606. Against f528836, d999606 needs 1.2 to 1.7 times the rows on
yahoo, 1.3 to 1.5 on LAION, 1.3 to 2.7 on arxiv, 0.9 to 1.4 on landmark and 1.2 to 1.5 on iNaturalist, which is the
size of the timed regression. On bioclip it does not lose: there only 0.41 clusters a query stand behind the frozen estimate, so most queries run
on the prior.

The other sets, d999606 against f528836 with their stops (`summary-replay-stop.md`): unfiltered and random-25 on
LAION d999606 needs 0.6 to 0.9 of the rows (the per-query rho is real there, section 2); on yahoo, arxiv and landmark
random-25 it needs up to 1.15 times the rows at 0.9 to 0.95 and up to 1.25 at 0.99. region-1 is level with mu + 3
sigma, because the frozen estimate never forms there.

## 2. What the order assumes, measured

Per query and visible set, the first 48 clusters by mu + 3 sigma with more than 16 visible rows; for each, the shift
d_c = (mean visible score − mu_c) / sigma_c and the scale r_c = (spread of the visible scores) / sigma_c
(`shift-summary.md`, `shift/*.txt`).

| Set | Dataset | Shift d_c: mean, sd | Share of its variance between clusters of one query | Scale r_c: mean, sd | Share between clusters of one query | Frozen delta p10/p50/p90 | Frozen rho p10/p50/p90 | delta + 7 rho, p10/p90 |
|---|---|---|---|---|---|---|---|---|
| none | yahoo | −0.00, 0.00 | 98% | 1.11, 0.04 | 86% | −0.00/−0.00/+0.00 | 1.04/1.08/1.15 | 7.3/8.0 |
| none | LAION | −0.00, 0.05 | 98% | 0.92, 0.11 | 18% | −0.06/−0.01/+0.04 | 0.82/0.97/1.06 | 5.7/7.5 |
| random-25 | yahoo | +0.00, 0.05 | 98% | 1.11, 0.06 | 90% | −0.06/+0.00/+0.06 | 1.03/1.09/1.14 | 7.2/8.0 |
| random-25 | LAION | −0.01, 0.06 | 98% | 0.92, 0.12 | 23% | −0.08/−0.02/+0.05 | 0.81/0.96/1.08 | 5.6/7.6 |
| region-25 | yahoo | −0.03, 0.34 | 92% | 1.09, 0.14 | 91% | −0.87/−0.02/+0.25 | 0.81/1.00/1.15 | 4.9/8.2 |
| region-25 | LAION | −0.10, 0.31 | 90% | 0.91, 0.15 | 51% | −0.59/−0.02/+0.10 | 0.71/0.94/1.03 | 4.5/7.3 |
| region-25 | arxiv | −0.08, 0.42 | 89% | 1.09, 0.15 | 92% | −0.67/+0.00/+0.24 | 0.86/1.00/1.16 | 5.5/8.3 |
| region-25 | landmark | −0.03, 0.41 | 91% | 1.07, 0.14 | 87% | −0.63/+0.00/+0.31 | 0.89/1.00/1.16 | 5.8/8.0 |
| region-25 | bioclip | −0.07, 0.48 | 93% | 1.04, 0.18 | 91% | −0.46/+0.00/+0.08 | 0.91/1.00/1.05 | 6.2/7.3 |
| region-25 | iNaturalist | +0.03, 0.40 | 88% | 1.09, 0.18 | 87% | −0.67/+0.00/+0.26 | 0.84/1.00/1.12 | 5.6/8.1 |
| bottom-25 | yahoo | −1.35, 0.07 | 87% | 0.46, 0.05 | 85% | −1.44/−1.33/−1.21 | 0.37/0.45/0.54 | 1.4/2.3 |
| bottom-25 | LAION | −1.16, 0.15 | 26% | 0.45, 0.07 | 50% | −1.36/−1.21/−1.07 | 0.37/0.45/0.55 | 1.5/2.5 |

- **Under a region set the shift is a property of the cluster, not of the query.** Its mean over a query's clusters
  is near 0 and 88 to 93% of its variance is between the clusters of one query. One number per query cannot carry it:
  the error of a cluster's shift is 0.32 to 0.49 against 0, 0.29 to 0.47 against the query's own mean shift (the best
  one number could do), and 0.42 to 0.64 against the frozen delta, which is worse than assuming 0.
- **It grows as the visible share falls.** Every cluster the queries reach is cut (among the first 48 a query, 17 of
  4,800 are wholly visible on bioclip and none elsewhere: the 300 regions and the index's clusters are two
  partitions of about the same grain). By nv / n_c on yahoo, LAION and arxiv: under 0.1 the shift's sd is 0.39 to
  0.53; 0.1 to 0.5, 0.25 to 0.36; 0.5 to 0.9, 0.11 to 0.15; above 0.9, 0.03 to 0.06. Under region-60 it is 0.12 to
  0.13 overall on yahoo and LAION, which is why that set shows no regression.
- **Under random-25 the shift is the sampling error** (0.04 to 0.06, about 1 / sqrt(nv)), and unfiltered it is 0.
- **The scale is a property of the query on LAION** (text queries against images): unfiltered 82% of its variance is
  between queries, sd 0.11. That is what the self-correcting stop gains there, and why d999606 is better than
  f528836 unfiltered. On the in-distribution sets the scale is 1.07 to 1.11 with a spread of 0.04 to 0.07.
- **The frozen estimate is from one cluster or none.** Clusters behind it per query: 1.00 unfiltered and under
  random-25; 0.69 to 0.83 under region-25 (0.41 on bioclip); 0 to 0.14 under region-1 and 0.03 to 0.34 under
  random-1 (the ten come from the batched small clusters first); 0.06 to 0.45 under bottom-1, where d999606
  therefore reads 90 to 420 clusters at psi 4.5 against 12 to 50 pooled.
- **Under the in-cluster sets one cluster is enough**, because every cluster is shifted alike (bottom-25: −1.35 with
  sd 0.07). That is the case the freeze was checked on.
- **The visible rows' radius does not predict the scale.** The ratio of the visible rows' RMS radius to the
  cluster's is 0.98 to 1.03 under region-25 while r_c varies by 0.14 to 0.18; the cut narrows the cluster along one
  direction of several hundred.

## 3. Candidates, in rows to recall

Replay, with the stop, rows over d999606's at 0.9/0.95/0.98/0.99 (`summary-replay-stop.md`, every set and rule).

| Set | Rule | yahoo | LAION | arxiv | landmark | bioclip | iNaturalist | glove | SIFT |
|---|---|---|---|---|---|---|---|---|---|
| none | pooled | 0.98/0.96/1.00/1.04 | 0.92/1.00/0.91/1.11 | 1.04/1.08/0.99/0.68 | 1.01/0.98/0.90/0.92 | 1.00/1.00/1.07/0.92 | 1.00/1.03/0.98/0.90 | 1.01/1.02/1.03/1.08 | 0.93/1.03/1.05/1.02 |
| random-1 | pooled | 0.99/0.94/1.07/1.03 | 0.87/0.81/0.76/0.75 | 1.03/1.08/0.95/0.91 | 0.99/0.99/0.86/0.91 | 0.98/1.02/0.94/1.03 | 1.02/1.04/1.03/1.09 | 0.99/1.00/0.95/0.83 | 1.00/1.06/0.99/0.98 |
| random-1 | visible centres, pooled | 0.79/0.83/0.88/0.73 | 0.66/0.59/0.62/0.66 | 0.80/0.81/0.60/0.62 | 0.93/0.87/0.67/0.76 | 0.98/1.00/0.89/0.91 | 0.94/0.91/0.87/0.76 | 0.88/0.84/0.69/0.72 | 0.94/0.99/0.96/0.92 |
| random-25 | pooled | 0.94/0.94/1.04/1.00 | 0.95/0.98/1.10/0.84 | 0.99/0.93/1.00/0.83 | 1.01/1.00/1.04/0.82 | 1.01/0.99/1.00/0.91 | 1.02/0.95/0.96/0.97 | 1.04/0.96/0.87/0.78 | 1.02/1.01/1.01/0.86 |
| random-25 | visible centres, pooled | 0.92/0.92/1.05/1.03 | 0.99/0.91/1.12/0.87 | 0.94/0.96/0.98/0.77 | 0.99/0.93/1.07/0.85 | 1.00/1.00/1.02/0.87 | 1.03/0.94/0.91/0.90 | 1.08/0.98/0.91/0.84 | 0.98/0.96/1.01/0.84 |
| region-1 | pooled | 1.04/1.05/1.07/1.18 | 0.94/0.86/0.91/0.91 | 1.12/1.07/1.05/0.97 | 1.13/1.16/1.13/1.03 | 1.08/1.12/1.05/1.02 | 0.99/0.98/0.97/0.98 | 1.08/0.99/1.08/1.07 | 1.19/1.09/1.06/1.05 |
| region-1 | visible centres, pooled | 0.99/0.99/1.01/1.04 | 0.85/0.78/0.86/0.85 | 1.12/1.08/1.10/1.10 | 1.02/0.99/0.99/0.97 | 1.05/1.06/1.05/1.06 | 0.95/0.92/0.95/0.99 | 0.93/0.90/0.89/0.95 | 1.09/1.00/1.02/1.03 |
| region-25 | pooled | 0.77/0.61/0.56/0.49 | 0.46/0.43/0.49/0.51 | 0.69/0.63/0.41/0.32 | 0.88/0.73/0.72/0.71 | 0.98/0.86/0.82/0.75 | 1.03/0.83/0.90/0.84 | 0.61/0.44/0.42/0.50 | 0.79/0.92/0.71/0.70 |
| region-25 | visible centres, pooled | 0.66/0.53/0.48/0.47 | 0.40/0.38/0.41/0.48 | 0.57/0.60/0.40/0.29 | 0.81/0.65/0.65/0.63 | 0.91/0.84/0.76/0.78 | 0.80/0.70/0.81/0.73 | 0.59/0.43/0.39/0.43 | 0.75/0.80/0.58/0.62 |
| region-25 | pooled, moments only of sure direct reads | 0.90/0.66/0.66/0.56 | 0.60/0.56/0.47/0.56 | 0.79/0.80/0.59/0.49 | 1.23/1.06/0.86/0.94 | 1.01/1.03/0.97/0.95 | 1.04/1.03/1.14/1.07 | 0.70/0.59/0.50/0.86 | 1.23/1.18/1.10/0.91 |
| region-60 | pooled | 0.98/1.01/1.09/0.84 | 0.91/0.73/0.73/0.55 | 0.93/0.99/0.95/0.86 | 0.95/0.80/0.83/0.87 | 0.89/0.89/0.90/0.74 | 0.89/0.86/0.82/0.79 | 0.94/0.90/0.90/0.99 | 0.87/0.95/0.83/0.92 |
| mean-query top 25% | pooled | 0.91/0.84/0.96/0.87 | 0.70/0.81/0.77/0.79 | 0.85/0.78/0.84/0.72 | 0.97/1.03/0.81/0.77 | 0.94/0.87/0.74/0.47 | 1.21/0.95/0.93/0.94 | 0.93/0.88/0.85/0.93 | 0.80/0.91/0.66/0.80 |
| mean-query bottom 25% | pooled | 0.88/0.91/0.98/0.98 | 0.57/0.66/0.61/0.61 | 0.49/0.66/0.65/0.60 | 0.78/0.74/0.59/0.59 | 0.78/0.75/0.76/0.54 | 0.93/0.93/0.80/1.05 | 0.55/0.70/0.69/0.61 | 0.89/0.96/0.83/1.01 |
| mean-query bottom 25% | visible centres, pooled | 0.74/0.92/0.93/0.98 | 0.57/0.58/0.60/0.61 | 0.46/0.59/0.62/0.54 | 0.56/0.55/0.48/0.48 | 0.66/0.70/0.58/0.50 | 0.72/0.64/0.63/0.77 | 0.45/0.52/0.50/0.52 | 0.76/0.72/0.68/0.66 |
| bottom-25 | pooled | 1.00/1.01/1.03/1.03 | 0.99/1.00/1.00/1.05 | 1.00/1.00/1.01/1.01 | 1.00/1.01/1.01/1.02 | 1.01/0.98/1.01/1.02 | 1.00/1.00/1.08/1.06 | 0.99/0.99/0.99/0.99 | 1.00/1.00/0.99/0.98 |
| top-25 | pooled | 0.95/0.90/0.99/1.11 | 0.56/0.51/0.56/0.59 | 0.83/0.74/0.75/0.57 | 0.97/0.88/0.79/0.90 | 0.96/0.53/0.43/0.35 | 0.92/0.97/0.97/0.74 | 0.82/0.82/0.82/0.80 | 1.01/0.93/0.95/1.07 |

Under bottom-1 d999606 reads 1,900 to 8,700 rows at psi 4.5 (recall 1.0) and the pooled rule 290 to 1,200 on the six
datasets of 384 dimensions and more.

**Through the library's reads** (`study_region_probe`; `summary-probe.md`, rows touched over d999606's; absolute rows
and clusters in `summary-probe-rows.md` and `summary-probe-clusters.md`).

| Set | Rule | yahoo | LAION | arxiv | landmark | bioclip | iNaturalist | glove | SIFT |
|---|---|---|---|---|---|---|---|---|---|
| none | pooled | 0.97/0.99/0.90/1.07 | 0.75/0.84/0.94/0.79 | 1.09/1.16/0.85/0.75 | 1.03/0.85/0.99/1.05 | 0.99/1.00/0.97/0.90 | 0.99/1.02/1.03/1.04 | 0.97/0.98/0.98/0.94 | 1.00/0.98/0.96/1.00 |
| random-1 | pooled | 0.99/0.94/1.07/1.03 | 0.87/0.81/0.79/0.73 | 1.03/1.08/0.95/0.91 | 0.99/0.99/0.86/0.91 | 0.98/1.02/0.94/1.03 | 1.02/1.04/1.03/1.09 | 0.99/1.00/0.95/0.83 | 1.00/1.06/0.99/0.98 |
| random-1 | visible centres, pooled | 0.79/0.83/0.88/0.73 | 0.66/0.60/0.65/0.66 | 0.80/0.81/0.60/0.62 | 0.93/0.87/0.67/0.76 | 0.98/1.00/0.89/0.91 | 0.94/0.91/0.87/0.76 | 0.88/0.84/0.69/0.72 | 0.94/0.99/0.96/0.92 |
| random-25 | pooled | 0.94/0.94/1.04/1.00 | 0.98/0.97/0.95/0.82 | 0.99/0.93/1.00/0.82 | 1.00/0.99/1.04/0.82 | 1.00/0.99/1.00/0.91 | 1.02/0.96/0.96/0.97 | 1.03/0.96/0.87/0.78 | 1.01/1.01/1.01/0.86 |
| region-1 | pooled | 1.04/1.05/1.07/1.18 | 0.93/0.89/0.91/0.96 | 1.09/1.07/1.02/1.00 | 1.13/1.13/1.10/1.03 | 1.07/1.11/1.04/1.01 | 0.99/0.98/0.97/0.98 | 1.05/0.96/1.09/1.06 | 1.18/1.09/1.06/1.05 |
| region-1 | visible centres, pooled | 0.99/0.99/1.01/1.04 | 0.85/0.82/0.86/0.90 | 1.05/0.98/0.99/1.06 | 1.02/1.01/1.00/1.00 | 1.05/1.06/1.04/1.05 | 0.95/0.92/0.95/0.99 | 0.93/0.89/0.87/0.93 | 1.08/0.99/1.01/1.02 |
| region-25 | pooled | 0.79/0.64/0.58/0.49 | 0.44/0.40/0.49/0.51 | 0.70/0.63/0.45/0.33 | 0.90/0.76/0.72/0.70 | 0.92/0.86/0.86/0.83 | 1.06/0.84/0.89/0.85 | 0.63/0.46/0.44/0.53 | 0.77/0.94/0.76/0.71 |
| region-25 | visible centres, frozen | 0.82/0.70/0.74/0.91 | 0.66/0.70/0.69/0.79 | 0.83/0.90/0.74/0.74 | 0.91/0.83/0.75/0.68 | 0.95/0.82/0.87/0.88 | 0.88/0.83/1.00/0.94 | 0.68/0.67/0.59/0.81 | 0.90/0.88/0.74/0.63 |
| region-25 | visible centres, pooled | 0.67/0.55/0.48/0.47 | 0.39/0.37/0.42/0.49 | 0.56/0.64/0.42/0.29 | 0.82/0.67/0.69/0.66 | 0.90/0.78/0.93/0.92 | 0.81/0.70/0.81/0.74 | 0.58/0.43/0.40/0.47 | 0.75/0.82/0.57/0.63 |
| bottom-25 | pooled | 1.00/1.01/1.03/1.03 | 0.99/1.00/1.00/1.05 | 1.00/1.00/1.01/1.01 | 1.00/1.01/1.01/1.02 | 1.01/0.98/1.03/1.04 | 1.00/1.00/1.08/1.06 | 0.99/0.99/0.99/0.99 | 1.00/1.00/0.99/0.98 |
| bottom-25 | visible centres, pooled | 1.06/1.05/1.11/1.20 | 0.90/0.93/1.08/1.05 | 0.91/0.91/0.90/0.90 | 0.92/0.93/0.92/0.92 | 0.95/0.97/0.96/1.18 | 0.90/1.00/1.06/0.98 | 0.93/0.93/0.93/0.93 | 0.80/0.81/0.78/0.82 |

Clusters read to recall 0.9/0.95/0.98/0.99 under region-25, through the library: d999606 23/51/105/149 on yahoo and
92/178/297/359 on LAION; pooled 18/32/61/75 and 41/72/148/187; f528836 in the replay 14/24/44/66 and 37/70/145/212.
f528836's order reads fewer and larger clusters, so the pooled rule's gain over it in time will be smaller than in
rows.

## Recommendation

**1. Pool the estimate over the whole query.** delta and rho become the mean and spread of z = (s − mu_c) / sigma_c
over every row the query has scored in full, whenever that was. The window's order and stop keys take the current
values at each read, as now. This removes the freeze, a rule added on evidence from sets where one cluster stands for
all (none, random-25, the in-cluster sets), and it is the estimate PLAN.md first described.

- It needs each directly read cluster's own sum and sum of squares after the fill too. The direct batch scores rows of
  several clusters together once k are held; a cluster's rows are contiguous in the sorted batch, so the scorer can
  return the sums per cluster. The study's switch scores each cluster alone instead, which gives the same rows.
- The stream need not be re-keyed at each read. Re-keying only when the rows behind the estimate have doubled gives
  the same rows to within 2% in all but a handful of cells (`SC running, stream at doublings` in
  `summary-replay-stop.md`), so a query re-keys at most about 17 times.
- Clusters read on the index path give no moments. That matters little where it could: the shift is large where the
  visible share is small, and there the planner reads directly. Counting only the reads that are direct whatever the
  k-th best (the pessimistic bound, "sure direct reads" above) still recovers most of the loss on yahoo, LAION and
  arxiv, though not on landmark, bioclip and iNaturalist; the library's own path choice under `fixed_costs` gives
  the full gain on all six.

Cost per query: two adds and a multiply per row scored directly (as in the fill today), one update of delta and rho
per direct read, at most about 17 heapifies of the clusters left in the stream. Cost per session: none.

What it costs: region-1 is 0 to 13% worse than d999606 on yahoo, arxiv, landmark and bioclip (18% on yahoo at
0.99), 100 to 800 rows a query. There d999606 never forms an estimate and so runs on the prior, and a pooled estimate
from the few clusters of more than 16 visible rows is noisy in delta. On LAION and iNaturalist region-1 improves.

**2. Per-cluster visible centres, if the session cost is acceptable.** When the visible set is set, each cut
cluster's visible rows are averaged: m_c^vis, stored as the centres are (K x n int8 and a scale). mu_c^vis = q . m_c^vis
replaces mu_c in the stream, order and stop keys, and in z. The shift of every cluster is then exact, delta is 0 by
construction, and the query estimates one number, rho. That matches what section 2 measures: the shift belongs to the
cluster, the scale to the query.

- Over pooling alone, through the library, on the six datasets: region-25 0.76 to 1.02 of the rows at recall 0.9 to
  0.95, and 0.83 to 0.96 at 0.98 to 0.99 but for bioclip (1.08 to 1.11); random-1 0.63 to 1.00; region-1 0.88 to
  1.06 (it removes most of pooling's loss there); the mean-query bottom quarter 0.69 to 1.01 in the replay;
  unfiltered nothing changes (no cluster is cut).
- Cost per session: one pass over the visible rows of the cut clusters, n adds a row (about what scoring them once
  costs), and K x n bytes. Under region-25 that is 125k to 336k rows, against 0.7k to 2.5k rows saved per query at
  recall 0.95 on five of the six (nothing on arxiv, whose gain is at 0.9): 70 to 400 queries to pay back. Under
  random-1 it is 5k to 13k rows against 30 to 400 saved (nothing on bioclip): 25 to 190 queries.
- Cost per query: none (the centre scores are one int8 product over K centres either way).

Step 1 fixes the regression and should be timed first. Step 2 is the cleaner statement of the order, but its gain
over step 1 is modest and its cost is paid by every session, so it is worth building only if sessions are long.

## Ruled out

- **The order as the cause.** Order alone, d999606's is within 5% of mu + 3 sigma under region-25 (section 1).
- **A per-cluster shift estimated from rows read, shrunk toward the query's estimate (b).** A cluster's shift is
  known only once the cluster is read, when its order and stop keys no longer matter, and one cluster's shift says
  nothing of the next (90% of the variance is between clusters).
- **Dropping the shift from the stop.** The plain stop recovers region-25 but reads 27k to 290k rows under bottom-25
  at psi 4.5 where the shifted stop reads 5k to 21k, as PLAN.md found.
- **Visible centres without the estimate** (mu^vis + 3 sigma, stop mu^vis + psi sigma). Good under region-25 (0.9
  of mu + 3 sigma), but under bottom-25 it reads 14k to 185k rows at psi 4.5, 2.5 to 9 times the shifted stop's: the
  centre is right and the width about twice too large.
- **Visible centres with the frozen rho.** One cut cluster's rho is as noisy as its delta: 0.63 to 1.00 of d999606
  under region-25 against 0.29 to 0.93 pooled.
- **A centre from a sample of the visible rows.** From 64 rows it needs up to 17% more rows than the exact centre
  under region-25, which is most of the gain, and up to 25% more unfiltered if applied to whole clusters; from 16
  rows it is worse (`VC16`, `VC64`).
- **Scaling sigma by the visible rows' radius.** Within 7% of the plain visible centre in nearly every cell, either
  way (`VC+radius`).
- **Waiting for two clusters, or widening rho by the between-cluster spread of the shifts times (m + 1) / (m − 1)**
  (the spread predicted for a cluster not yet read). Neither differs from plain pooling under the region sets, and
  both cost 13 to 57% under bottom-25, where the second cluster is already beyond recall 0.9.

Headroom: the visible rows' own spread along q per cluster (an oracle, `visible moments`) would need 0.5 to 0.7 of
the visible-centre rows on LAION under region-25 and region-60, and 0.65 to 1.2 elsewhere. No session-level statistic
tried here reaches it; the pooled rho takes most of it on LAION.

## Limits

- Rows and clusters, not time. The library reads used `fixed_costs`, not constants timed on this machine, so the
  split between direct and index-path reads may differ from a benchmark's.
- k = 10, 100 queries, one region set per share. Cells differ by 5 to 10% from noise alone; the unfiltered and
  random-25 columns should be read that way.
- Under random-25 d999606 needs up to 1.15 times f528836's rows at 0.9 to 0.95 on yahoo, arxiv and landmark, and
  pooling takes back only part of that (to about 1.05 on yahoo). The timed 5 to 25% there is not fully explained
  in rows.
- The study branch changes `adaptive.rs` (two `#[cfg(test)]` switches), so its fingerprint is not d999606's. Do not
  benchmark from it.

## Files

- `crates/liminal/src/v2/e2e.rs`: `study_region_order` (the replay, every rule and set, and the dump behind section 2),
  `study_region_probe` (the library's reads). `crates/liminal/src/v2/adaptive.rs`: `STUDY_POOL`, `STUDY_CENTRES`.
- `run.sh`, `all.sh`: how the studies were run (hard-linked copies of the fits, nice 19, cores 0 to 7).
- `logs/`: each dataset's output. `tables/`: per dataset, every set and rule, rows and clusters (`table.py`).
- `summary-*.md`: across datasets (`summary.py`). `shift/`, `shift-summary.md`: section 2 (`shift_stats.py`,
  `stats_table.py`). `make_tables.sh` rebuilds all of these.
