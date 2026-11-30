# A compressed code over the cluster centres, against the sketch

Date: 2026-11-29. Scripts, logs and results are in this directory; `run.sh` reruns everything. Every count below
comes from a numpy replay [measured]; every time is a count multiplied by a rate already measured elsewhere in the
repository [modelled]. Nothing was timed, because the machine was busy preparing the scale benchmarks.

## The short answer

No code over the centres clearly beats the sketch. Under modelled rates that lean towards the sketch (see
Simplifications), the best setting of the index's own nested scalar code lands within about ±15% of the best sketch
in every cell, sometimes ahead and sometimes behind, so on this evidence it is not worth building. On the real fit of
LAION 9.65M (K = 3,107, 1,000 image and text queries) it costs 15.7 µs a query in the centre stage at 16 B a centre,
against the sketch's 16.2 µs at r = 32: 3% less at the low rates and 10% less at the high ones. When the survivors
must hold 99.9% of the clusters the exact order reads, rather than 99%, the sketch at r = 64 is ahead instead
(26.7 µs against 27.8). Over all 22 cells (11 partitions or query kinds, two criteria) our code ranges from 9% cheaper
to 16% dearer than the best sketch, and it is cheaper in 6: LAION 9.65M with all queries at 99%, its image queries at
99.9%, LAION text at K = 4,002 at 99%, both yahoo cells at K = 2,698 and yahoo at K = 674 at 99.9% [modelled].

The product quantisers as I built them do worse in time. With 16 codewords per sub-block (pq4) the cheapest variant
costs 7 to 31% more than the sketch, except on yahoo, where it is 5 to 11% cheaper. With 256 codewords (pq8) it costs
1.6 to 3.2 times the sketch, because its 256·n table build and byte-table scan alone cost more than the sketch's whole
stage. In ranking, pq4 in the principal basis often needs fewer survivors than our code (section "Our code against
product quantisation"). It loses on time mainly because that variant is charged a full n × n rotation of the query.
A PQ over the top principal directions only was not tried.

At equal bytes our code ranks the centres better than the sketch: at 32 B it needs 0.25 to 0.6 of the full scores
the sketch needs at r = 32, and at 64 B 0.35 to 0.7 of those at r = 64 (sift excepted, where 64 principal coordinates
already hold 99% of the variance) [measured]. Two things take that advantage back in time. First, a byte of 4-bit
code costs 2 to 2.5 times an int8 byte in the dot product (0.108 to 0.22 ns against 0.043 to 0.112 ns). Second, our
code spreads its bits over many principal directions (39 to 250 on LAION 9.65M with the isotropic allocation, 29 to
250 with the profiles, and a projection depth up to 508), so the query must be projected onto all of them.

The answer turns on the fast-scan rate. Our code ties the best sketch at a fast-scan rate of 0.09 to 0.12 ns per code
byte on LAION 9.65M, and 0.04 to 0.15 over all cells (`results/tables.md`, break-even table). The cheapest rate the
repository has measured, 0.108 ns, includes IVF per-list overhead that a flat scan of the centres would not pay. If
fast-scan matched the int8 rate, our code would be 11 to 25% cheaper than the sketch at 99.9% on ten of the eleven
rows below, and level on LAION text at K = 1,000 [modelled]. Even then the stake is a few microseconds a query at
K = 3,107. A first stage that knew the exact order would cost about 4 µs there at the low rates, or about 10 µs at
the high assumed selection rate [modelled, selection assumed], against the sketch's 16 µs.

My recommendation: keep the sketch (rule 3) and do not build the parked code (layered.md section 3, last row) on
this evidence. Two things would reopen it. The first is a measured flat fast-scan rate below about 0.09 ns per code
byte. That would put our code ahead in most cells at K ≥ 2,700, though not on glove (which needs 0.067 to 0.088),
sift at K = 997 (0.073 to 0.078), LAION text at K = 1,000 (0.036 at 99.9%) or LAION 9.65M's text queries at 99.9%
(0.087). The second is K far above 5,000, where the first-stage scan rather than the survivors dominates.

## Headline table

Modelled time of the centre stage per query, in µs at the low rates: first-stage scan, table builds and
projections, selection, and the exact int8 scores of the survivors. Each cell gives the cost at the 99% criterion,
then the cost of the cheapest setting of that family at the 99.9% criterion. The high rates and every setting are in
`results/tables.md`.

| data | K | full int8 scan | sketch r = 32 (today) | best sketch | best ours | best pq4 | best pq8 |
|---|---|---|---|---|---|---|---|
| LAION 9.65M, all | 3,107 | 68.4 | 16.2 | 16.2 (r=32) / 26.7 (r=64) | 15.7 (16 B) / 27.8 (16 B) | 19.8 / 31.5 | 30.6 / 45.3 |
| LAION 9.65M, image | 3,107 | 68.4 | 10.8 | 10.8 (r=32) / 16.3 (r=64) | 10.8 (8 B) / 16.0 (16 B) | 14.2 / 21.0 | 27.2 / 33.4 |
| LAION 9.65M, text | 3,107 | 68.4 | 22.0 | 20.1 (r=64) / 31.7 (r=64) | 20.4 (16 B) / 33.8 (32 B) | 25.7 / 40.0 | 36.3 / 54.2 |
| LAION text 1M | 4,002 | 88.0 | 25.2 | 23.7 (r=64) / 35.8 (r=64) | 23.3 (16 B) / 37.7 (32 B) | 30.1 / 45.2 | 40.8 / 58.3 |
| LAION text 1M | 1,000 | 22.0 | 7.2 | 7.2 (r=32) / 10.1 (r=64) | 7.6 (16 B) / 11.4 (16 B) | 8.8 / 12.8 | 15.1 / 18.4 |
| yahoo | 2,698 | 44.5 | 9.4 | 9.4 (r=32) / 13.0 (r=32) | 8.5 (8 B) / 12.5 (16 B) | 8.8 / 11.5 | 21.3 / 22.8 |
| yahoo | 674 | 11.1 | 2.9 | 2.8 (r=16) / 3.6 (r=32) | 2.8 (8 B) / 3.6 (8 B) | 2.6 / 3.4 | 8.7 / 9.1 |
| glove | 4,734 | 20.3 | 15.5 | 15.5 (r=32) / 18.8 (r=32) | 16.3 (8 B) / 20.3 (16 B) | 16.6 / 21.3 | 33.3 / 37.1 |
| glove | 1,184 | 5.1 | 4.2 | 4.2 (r=32) / 5.0 (r=32) | 4.6 (8 B) / 5.8 (16 B) | 4.8 / 5.9 | 9.3 / 10.2 |
| sift (angular) | 3,988 | 21.9 | 10.4 | 9.1 (r=16) / 10.6 (r=16) | 9.6 (8 B) / 10.9 (8 B) | 10.3 / 11.6 | 25.8 / 27.2 |
| sift (angular) | 997 | 5.5 | 2.8 | 2.4 (r=16) / 2.7 (r=16) | 2.7 (8 B) / 3.0 (8 B) | 2.9 / 3.5 | 7.5 / 7.9 |

With a nibble priced like an int8 byte (0.043 ns, a sensitivity rather than a measurement), the best of our code at
99.9% falls to 21.4 µs on LAION 9.65M, 29.3 on LAION text at K = 4,002, 9.7 on yahoo at 2,698 and 14.4 on glove at
4,734. The sketch's figures do not move, since it reads no nibbles (`results/tables.md`, sensitivity table).

## The question and the criterion

Each query scores all K centres to order the clusters. From K = 2,000 the index's rule is the sketch
(`../visit-order/hierarchy/layered.md` section 6 and 8.3). It scores every centre on its first r = 32 int8
coordinates in the centres' principal basis and then scores in full only the centres whose sketch key can still
rank high enough. Section 3 of that document parks the alternative tested here: a compressed code per centre in
place of the sketch's prefix.

I used the criterion of the sketch table so that the results drop into it, and I imported the replay's machinery
from `scaling.py` (`kmeans`, `curve`, `at_targets`, `PSI`). For each query and cluster the key is μ_c + 3σ_c. Here
μ_c is the query's score against the stored int8 centre, and σ_c is the exact standard deviation of the query's
scores over the cluster's rows. The exact order reads the same number m of clusters for every query, and m is
chosen so that mean recall at k = 10 reaches 0.95 (or 0.9). A first stage ranks all K clusters by its own estimate
of μ_c plus the same 3σ_c. D is the 99th percentile of the first-stage rank, pooled over every pair of a query and
one of the ⌈m⌉ clusters the exact order reads first. D centres are then scored in full and ordered by the exact key.
I also report D at the 99.9th percentile. For the rows-read figure, the exact order is replayed through the D
survivors only, and the rows needed to reach the same recall are divided by the exact order's.

My sketch figures reproduce the table in section 6, in its own measure (r/n + D/K, in centre products): glove 0.62
and 0.67 at K = 4,734 and 1,184 (table 0.61 and 0.67), yahoo 0.14 and 0.15 (0.15 and 0.17), LAION text at r = 64
0.22 and 0.24 (0.23 and 0.25), and sift at r = 16 0.24 and 0.25 (0.26 and 0.26). On LAION 9.65M the same measure
gives 0.19 at r = 32 and 0.18 at r = 64.

## Tables per dataset

Each table has the shape of section 6's sketch table: one row per partition. The first column after the full scan
is today's sketch, r = 32. The other columns give the cheapest setting of each family by modelled time at 99%
(low rates). Each cell lists D/K at recall 0.95 [measured], the centre stage in µs at the low and high rates
[modelled], rows read against the exact order [measured], and D/K with its time at the 99.9% criterion. Recall 0.9
and every setting are in `results/tables.md`. Survivors under the sketch are charged n − r bytes, because the
sketch is meant to be a prefix of centres stored in the principal basis. Under every other code they are charged
the full n bytes.

#### LAION 9.65M, the real fit (n = 512, N = 9,646,707; 500 image and 500 text queries)

At recall 0.95 the exact order reads m = 38.2 clusters and 126,814 rows: 15 clusters for image queries and 75 for
text queries.

| K (queries) | full int8 scan, µs | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 3,107 | 68.4 - 178.1 | r=32: D/K 0.127, 16.2 - 43.5 µs, rows x1.035; 99.9%: D/K 0.355, 30.8 µs | r=32: as left | 16 B (iso): D/K 0.082, 15.7 - 39.1 µs, rows x1.027; 99.9%: D/K 0.259, 27.8 µs | 16 B: D/K 0.161, 19.8 - 49.8 µs, rows x1.108; 99.9%: D/K 0.445, 39.3 µs | 8 B: D/K 0.111, 30.6 - 65.2 µs, rows x1.040; 99.9%: D/K 0.325, 45.3 µs |
| 3,107 (image) | 68.4 - 178.1 | r=32: D/K 0.042, 10.8 - 29.4 µs, rows x1.044; 99.9%: D/K 0.133, 16.6 µs | r=32: as left | 8 B (qs): D/K 0.062, 10.8 - 27.8 µs, rows x1.029; 99.9%: D/K 0.194, 19.8 µs | 16 B: D/K 0.078, 14.2 - 35.0 µs, rows x1.013; 99.9%: D/K 0.178, 21.0 µs | 8 B: D/K 0.061, 27.2 - 56.3 µs, rows x1.021; 99.9%: D/K 0.152, 33.4 µs |
| 3,107 (text) | 68.4 - 178.1 | r=32: D/K 0.218, 22.0 - 58.7 µs, rows x1.017; 99.9%: D/K 0.453, 37.1 µs | r=64: D/K 0.118, 20.1 - 53.6 µs, rows x1.005; 99.9%: D/K 0.312, 31.7 µs | 16 B (iso): D/K 0.151, 20.4 - 51.4 µs, rows x0.993; 99.9%: D/K 0.366, 35.1 µs | 32 B: D/K 0.168, 25.7 - 61.9 µs, rows x0.993; 99.9%: D/K 0.378, 40.0 µs | 8 B: D/K 0.194, 36.3 - 80.0 µs, rows x0.989; 99.9%: D/K 0.455, 54.2 µs |

#### LAION text 1M (laion-clip-512-normalized, n = 512; 100 test + 900 learn queries, text)

| K | full int8 scan, µs | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 4,002 | 88.0 - 229.4 | r=32: D/K 0.182, 25.2 - 67.4 µs, rows x1.077; 99.9%: D/K 0.391, 42.5 µs | r=64: D/K 0.095, 23.7 - 63.4 µs, rows x1.014; 99.9%: D/K 0.252, 35.8 µs | 16 B (iso): D/K 0.121, 23.3 - 58.3 µs, rows x1.023; 99.9%: D/K 0.305, 39.5 µs | 32 B: D/K 0.135, 30.1 - 71.9 µs, rows x1.025; 99.9%: D/K 0.350, 49.0 µs | 8 B: D/K 0.145, 40.8 - 87.6 µs, rows x1.061; 99.9%: D/K 0.343, 58.3 µs |
| 1,000 | 22.0 - 57.3 | r=32: D/K 0.199, 7.2 - 19.1 µs, rows x1.013; 99.9%: D/K 0.429, 11.9 µs | r=32: as left | 16 B (iso): D/K 0.148, 7.6 - 19.2 µs, rows x1.017; 99.9%: D/K 0.322, 11.4 µs | 32 B: D/K 0.181, 8.8 - 21.3 µs, rows x1.000; 99.9%: D/K 0.365, 12.8 µs | 8 B: D/K 0.176, 15.1 - 34.7 µs, rows x0.996; 99.9%: D/K 0.324, 18.4 µs |

#### yahoo (n = 384; 100 test queries + 900 held-out corpus rows)

| K | full int8 scan, µs | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 2,698 | 44.5 - 116.0 | r=32: D/K 0.060, 9.4 - 25.5 µs, rows x1.051; 99.9%: D/K 0.148, 13.0 µs | r=32: as left | 8 B (iso): D/K 0.061, 8.5 - 21.9 µs, rows x1.074; 99.9%: D/K 0.157, 12.8 µs | 8 B: D/K 0.079, 8.8 - 22.7 µs, rows x1.033; 99.9%: D/K 0.160, 12.4 µs | 8 B: D/K 0.043, 21.3 - 42.7 µs, rows x1.052; 99.9%: D/K 0.078, 22.8 µs |
| 674 | 11.1 - 29.0 | r=32: D/K 0.071, 2.9 - 7.7 µs, rows x1.049; 99.9%: D/K 0.145, 3.6 µs | r=16: D/K 0.128, 2.8 - 7.5 µs, rows x1.047; 99.9%: D/K 0.251, 4.1 µs | 8 B (data): D/K 0.083, 2.8 - 7.3 µs, rows x1.029; 99.9%: D/K 0.151, 3.6 µs | 8 B: D/K 0.099, 2.6 - 6.8 µs, rows x1.022; 99.9%: D/K 0.191, 3.6 µs | 8 B: D/K 0.061, 8.7 - 19.4 µs, rows x1.005; 99.9%: D/K 0.102, 9.1 µs |

#### glove (n = 100; the first 1,000 non-zero ANN-Benchmarks test queries, as scaling.py)

| K | full int8 scan, µs | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 4,734 | 20.3 - 53.0 | r=32: D/K 0.300, 15.5 - 42.3 µs, rows x1.019; 99.9%: D/K 0.535, 18.8 µs | r=32: as left | 8 B (iso): D/K 0.358, 16.3 - 42.0 µs, rows x1.017; 99.9%: D/K 0.600, 21.3 µs | 8 B (pca): D/K 0.356, 16.6 - 42.7 µs, rows x1.025; 99.9%: D/K 0.588, 21.3 µs | 8 B: D/K 0.278, 33.3 - 64.6 µs, rows x1.016; 99.9%: D/K 0.464, 37.1 µs |
| 1,184 | 5.1 - 13.3 | r=32: D/K 0.348, 4.2 - 11.3 µs, rows x1.049; 99.9%: D/K 0.604, 5.0 µs | r=32: as left | 8 B (iso): D/K 0.424, 4.6 - 11.8 µs, rows x1.055; 99.9%: D/K 0.674, 5.8 µs | 8 B (pca): D/K 0.411, 4.8 - 12.4 µs, rows x1.024; 99.9%: D/K 0.635, 5.9 µs | 8 B: D/K 0.309, 9.3 - 18.8 µs, rows x1.028; 99.9%: D/K 0.480, 10.2 µs |

#### sift (the suite's unit-normalised copy, n = 128, run as angular; 100 test queries + 900 held-out corpus rows)

| K | full int8 scan, µs | sketch r = 32 (today's rule) | cheapest sketch | cheapest ours | cheapest pq4 | cheapest pq8 |
|---|---|---|---|---|---|---|
| 3,988 | 21.9 - 57.2 | r=32: D/K 0.044, 10.4 - 28.6 µs, rows x1.006; 99.9%: D/K 0.084, 11.0 µs | r=16: D/K 0.118, 9.1 - 25.2 µs, rows x1.059; 99.9%: D/K 0.197, 10.6 µs | 8 B (qs): D/K 0.083, 9.6 - 24.6 µs, rows x1.009; 99.9%: D/K 0.144, 10.9 µs | 8 B (pca): D/K 0.095, 10.3 - 26.4 µs, rows x1.077; 99.9%: D/K 0.156, 11.6 µs | 8 B: D/K 0.092, 25.8 - 48.4 µs, rows x1.001; 99.9%: D/K 0.155, 27.2 µs |
| 997 | 5.5 - 14.3 | r=32: D/K 0.054, 2.8 - 7.6 µs, rows x1.015; 99.9%: D/K 0.088, 2.9 µs | r=16: D/K 0.129, 2.4 - 6.6 µs, rows x1.056; 99.9%: D/K 0.202, 2.7 µs | 8 B (iso): D/K 0.113, 2.7 - 6.8 µs, rows x1.029; 99.9%: D/K 0.170, 3.0 µs | 8 B: D/K 0.181, 2.9 - 7.5 µs, rows x1.040; 99.9%: D/K 0.280, 3.5 µs | 8 B: D/K 0.101, 7.5 - 15.0 µs, rows x1.022; 99.9%: D/K 0.158, 7.9 µs |

## What the measurements say

**Where the time goes.** The sketch at r = 32 on LAION 9.65M spends its 16.2 µs as follows: 4.3 µs on the K·32
int8 bytes, 0.7 µs projecting the query onto 32 directions, 3.1 µs selecting over K keys (an assumed rate) and 8.1 µs
re-scoring 395 survivors on their remaining 480 coordinates. A first stage that knew the exact order would still pay
for the selection and for about 39 full scores, roughly 4 µs at the low rates [modelled, selection assumed; 3.1 µs
of it is the assumed 1 ns a centre, and at the high assumed 3 ns it is about 10 µs]. So at most about 6 to 12 µs
lies above that floor, and a better code can win it only by cutting survivors faster than it adds scan cost. Our
code at 16 B needs 0.64 of the sketch's survivors
(254 against 395) but scans 50 KB of nibbles at 0.108 ns a byte, which costs 5.4 µs against the sketch's 4.3 µs for
99 KB of int8. It also projects the query onto 75 directions rather than 32.

**Our code against product quantisation, on real centres.** The codes notebook
(`theory/program/codes/NOTEBOOK.md` entry 4, line 132) found that on uniform
directions a 16-codeword product codebook is 15 to 17% narrower than our code below one bit a position. On the centres the score errors do not show it. At 8 B a centre (0.125 to 0.64 bits a coordinate) the two
codes, both in the principal basis, have the same score error within 7%, except on sift, where ours is 19% lower.
From 16 B on, our code's error runs from 5% higher to 37% lower on LAION, yahoo and glove with all queries pooled,
the gap growing with the bytes, and 44 to 94% lower on sift [measured, `err_rel` in the JSON files]. The largest
gap outside sift, 48%, is LAION 9.65M's image queries at 64 B (isotropic allocation against PQ in the principal
basis).

Lower error did not mean fewer survivors. The survivor counts D, set beside the errors, often favour pq4. On LAION
9.65M with all queries pq4 needs 389, 230, 136 and 87 survivors at 8, 16, 32 and 64 B, against 448, 254, 141 and 90
for our code. It also needs fewer on LAION 9.65M's text queries and on LAION text 1M at every size and both K, and
on yahoo from 8 to 32 B. Our code needs fewer only on glove from 16 B, on sift from 16 B (and level at 8 B), and on
LAION 9.65M's image queries at 32 and 64 B. A mean-square error over all centres says little about the order of
the few near the top. Where our code's error is lower, the reason is the spectrum. The centres' variance falls
steeply across the principal directions: 32 directions hold 56 to 74% of it on LAION, yahoo and glove and 95 to 97% on
sift. Our greedy allocation follows that fall coordinate by coordinate, whereas a product code gives every
sub-block the same 16 codewords. Run on the raw coordinates instead, PQ avoids projecting the query but has 1.1 to 3.3
times the error up to 32 B; only at 64 B on glove and sift, where a sub-block holds one or two coordinates, is
the raw version the better one. Run in the principal basis, as built here, it rotates the query through the full n × n basis, which costs about
n centre scores (11.3 µs on LAION 9.65M) and dominates its time. A PQ over only the top principal directions,
charged p·n as our code is, would avoid most of that cost. I did not try one.

**pq8.** Training 256 codewords per sub-block on the K centres themselves fits them closely, so at 8 B its
ranking is the best of the four families on every set but sift. The brief's charge, 256·n multiply-adds per query for the
tables, is 5.6 µs on LAION 9.65M, about 256 centre scores. The byte-table scan at 0.58 ns a byte then costs 14 µs for
8 B a centre. Together they exceed the sketch's whole stage at every K tested.

**Image and text queries.** On LAION 9.65M, text queries (out of distribution) need 3 to 7 times the survivors of
image queries under every code. Text queries also make the sketch prefer r = 64 to r = 32, a 9% gain at 99% and 15%
at 99.9%. The order of the families is the same for both kinds of query.

**Profiles.** Weighting the allocation by a profile, either corpus rows as pseudo-queries (`data`) or 4,000 held-out
learn rows (`qs`), lowered the score error by 19 to 24% on LAION 9.65M at 8 to 32 B with all queries pooled. On the text
queries alone it raised the error. It did not lower D: the isotropic allocation (`iso`) needed 11 to 22% fewer
survivors at 8 to 32 B. On the other sets neither allocation was consistently
ahead. The error measured is the mean square over all centres, and the ranking depends only on
the centres near the top, which explains why the two measures disagree. A profile is no reason to prefer the code.

**For your attention: the 99% criterion costs rows.** Across all settings and partitions, reading only the D
survivors (99%) raises the rows read to recall 0.95 by a median of 1.5%, and by 6% at the 90th percentile. At 99.9%
the median rise is 0.09%, the 90th percentile 0.7% and the largest 2.8% [measured; 261 settings, all queries, the
float sketches left out: `results/tables.md`, last table]. On LAION 9.65M unfiltered, the sketch's 3.5% extra rows at
99% come to about 4,400 rows, roughly 100 µs at 22 ns a row (`theory.md` section 1), against 14.6 µs more centre
stage for the 99.9% depth. Unfiltered, the depth the rule aims at matters more than the code. Under sparse visible
sets the rows read shrink while the centre stage does not, and the balance tips back towards 99%. The library's
rule chooses survivors per query by a spread threshold, not a fixed depth, so this replay does not show which of the
two it behaves like. This does not change the answer above, since every family moves together.

## Method notes

- **Statistics.** `stats.py` computes, for every query and cluster, the exact mean and standard deviation of the
  query's scores over the cluster's rows and the cluster's share of the true top 10. On LAION 9.65M it streams the
  fit's `Xs.npy` (f16, 9.9 GB) in 65,536-row blocks with `pread` and drops each block from the page cache after
  use, keeping resident memory near 1.6 GB. The top 10 it finds agree with the suite's ground truth on 99.8% of
  test-query answers (ties of the f16 copy). On the 100 test queries the stored int8 centres differ from
  the exact means by at most 5.9·10⁻³ in any score. The other datasets use replay A's partitions: `scaling.kmeans` (faiss, 10 iterations, at
  most 128 points a centroid, seed 12) over the full corpus at S = 250 and 1,000 rows a cluster.
- **Queries.** There are 1,000 per partition. LAION 9.65M uses its 100 test queries (50 image, 50 text) plus 450
  image and 450 text rows of the learn sample, split by the modality gap (a learn row is an image when it lies
  nearer the mean of the image test queries than the text ones). The query sample for the `qs` profile is 4,000
  other learn rows. LAION text 1M uses 100 test queries plus 900 learn rows. yahoo and sift use 100 test queries
  plus 900 corpus rows held out of the partition, with 2,000 more held out as the query sample. glove uses the
  first 1,000 non-zero ANN-Benchmarks test queries, and the next 2,000 as the sample.
- **Space.** The principal basis is that of the centres, count-weighted as in scaling.py. Its mean (the data mean)
  is subtracted before coding: q·μ is the same for every cluster, so the ranking does not change.
- **Codes** (`codes.py`).
  - *sketch*: the first r principal coordinates in int8, one scale per coordinate and no per-centre scalar.
  - *ours*: z_i = (m − μ)·v_i / √λ_i, coded additively. First a field of depth 1, 2 or 4 on Lloyd-Max centroids for
    the unit Gaussian; a 3-bit coordinate is a 2-bit field plus one stage. Then 1-bit residual stages, each adding
    ±δ_j with δ_j the mean |residual| over the centres. Bits go one at a time (or two, for a 2-to-4-bit field) to the
    coordinate with the largest gain per bit in Σ λ_i Q_i D_i(b_i), until B bytes are spent.
  - *pq4 / pq8*: `faiss.ProductQuantizer` with 2B or B sub-blocks, 25 iterations, trained on the K centres, either
    on raw coordinates or in the principal basis with coordinates dealt round-robin to the sub-blocks.
- **Cost per query** (`codes.price`):
  - full scan: K·n int8 bytes.
  - sketch: K·r int8 bytes, r·n multiply-adds for the projection, K selections, and D·(n − r) int8 bytes.
  - ours: K·B nibble bytes, p·n multiply-adds for the projection (p the deepest principal direction with any bits)
    plus 16 per 4-bit unit for the tables, K selections, and D·n int8 bytes.
  - pq4: K·B nibble bytes, 16·n multiply-adds for the tables (plus n² in the principal basis), K selections, and
    D·n int8 bytes.
  - pq8: as pq4 with byte-table bytes and 256·n table multiply-adds.
  - The bytes column also counts the stored tables a query reads: basis rows, codebooks in f32, and 4 B of scale per
    full-scored centre.
  - Every multiply-add, in the projection or in a table build, is priced at the int8 per-byte rate.

## Simplifications

- **Our code differs from the row code** (`theory/01-certificates.md` section 1.4) in these ways:
  - There is no per-row item scale η: one scale per coordinate is shared by every centre.
  - The fields of depth 1, 2 and 4 are independent Lloyd-Max quantisers, not one nested tree.
  - The residual steps are fitted per coordinate rather than taken from a fixed schedule.
  - The allocation minimises the mean square score error, not the bound width Σ√(λ_i Q_i g(b_i)).
  - It stores no norm codes.
  - Packing the bits into 4-bit units is assumed perfect. Fields of 1, 2 and 4 bits plus 1-bit stages always fill
    whole nibbles when the total is a multiple of 4, but the layout was not built.
  - Centres need no nesting, so I did not test it.
- **Training is in-sample.** Every code, PQ included, is trained on the centres it encodes, as a build would.
- **σ_c is exact.** It is the true per-cluster spread, as in scaling.py, and its cost is not counted: it is the same
  for every first stage. The library estimates it from per-cluster order directions, and that estimate is not
  modelled here.
- **Survivors are a fixed depth.** All queries use the same depth D, which is the table's criterion. The library's
  threshold rule decides per query.
- **sift is angular.** The suite's copy is unit-normalised, so sift ran as angular, where scaling.py had run it as
  L2. Its sketch numbers still match the table's.
- **Short rows are priced linearly, which leans towards the sketch.** Every int8 row is priced at the per-byte rate
  of a full 512- or 768-byte centre dot, with no fixed cost per centre. That makes the sketch's 16- to 64-byte
  first stage cheap: the model scores a 100-dimension int8 centre in 4.3 ns, where
  `research/design-studies/clusters/REPORT.txt` (lines 19 and 20) measured about 10 ns per 100-dimension centre
  score. The same holds for the full scan on glove (n = 100) and sift (n = 128).
- **The fast-scan rate includes overhead a flat scan would not pay.** The low nibble rate (0.108 ns a byte) comes
  from faiss IVF-PQ times, including per-list overhead. A flat scan of K centres would pay less. Both this and the
  item above favour the sketch over the 4-bit codes, so the codes' modelled times are pessimistic, if anything.

## Rates used

| what | low | high | source |
|---|---|---|---|
| an int8 byte in a centre dot, also every multiply-add of a projection or table build | 0.043 ns (22 ns for an int8 centre at d = 512) | 0.112 ns (86 ns for an int8 centre dot, n = 768) | `research/visit-order/hierarchy/theory.md` section 1 (line 90); `research/design-review/REPORT.md` table 1.1 (line 40) |
| a byte of 4-bit fast-scan code | 0.108 ns (2.7 ns per 25-byte code with per-list overhead, faiss IVF-PQ fast scan) | 0.219 ns (7.0 ns per 32-byte nibble-table code) | `research/design-studies/clusters/REPORT.txt` (line 19); `research/design-review/REPORT.md` table 1.1 |
| a byte of 8-bit byte-table code (pq8) | 0.575 ns (18.4 ns per 32-byte code) | 0.863 ns (× 1.5 for tables past L1: assumed) | `research/design-review/REPORT.md` table 1.1 |
| selecting over K first-stage keys | 1 ns a centre | 3 ns a centre | no measurement; assumed |
| a row of the cascade (only for the rows-read remark) | 22 ns | - | `research/visit-order/hierarchy/theory.md` section 1 |

## What I did not do

- I timed nothing, by instruction, and every time above is modelled. Whether the codes win at all turns on one
  rate, a fast-scan byte against an int8 byte, so that is the measurement to make first if the question comes back.
- I did not replay visible sets: every figure is for the unfiltered order. Under sparse sets the centre stage is a
  larger share of the query, but the comparison between first stages should hold, since D/K does not depend on how
  much of each cluster is visible.
- deep-10m has no fit, and its prep was still being written (`corpus16.npy.part`), so it is not included.
- I tried no other PQ designs: no PQ over only the top principal directions (charged p·n like our code, which
  would remove most of the rotation that makes the principal-basis pq4 slow), no OPQ rotation, no unequal sub-blocks
  sized by variance, no additive or residual quantisers. pq4 already ranks as well as our code or better on several
  sets, so a top-directions PQ is the design most likely to change the verdict among the codes.
- I did not combine a code with the sketch (an int8 prefix plus a code on the next coordinates), nor with the
  library's per-query spread threshold.

## Files

- `stats.py`: per-partition statistics (cached as `.npz` in `$CC_CACHE`, default a directory under `$TMPDIR`; not
  committed).
- `codes.py`: the first stages and the price model.
- `evaluate.py`: the criterion, writing `results/<name>.json`.
- `tables.py`: `results/tables.md` (every setting, the rate sensitivity, the break-even fast-scan rates and the
  rows-read spread) and `results/compact.md` (the tables above).
- `run.sh`: the whole study (`PYTHON=... sh run.sh`; the Python needs numpy 2 and faiss).
- `logs/`: the runs.
