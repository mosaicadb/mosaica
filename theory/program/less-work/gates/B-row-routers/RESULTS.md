# Gate B: rows as routers on real data. Results

Less-work track, gate B, 24–25 November 2026. Tests of proposal 05, Direction 1 (with the exponent of Direction 2 and
the unit of Direction 3), on glove, yahoo and LAION. Notebook: `NOTEBOOK.md`. Scripts: `routers_test.py` (the engine,
also the owner's portable test), `run_main.sh`, `run_scale.sh`, `extras.py`, `tables.py`, `fit_exponent.py`. Tables
generated from the CSVs: `out/tables.md`, `out/exponent.md`; counts for the cost model: `out/counts.csv`.

**Every count below is of an idealised reader** [measured, of that reader]: whole k-means clusters read with exact
float32 scores, σ_c(q) the exact spread of the cluster's scores, k = 10, recall read off the curve "the same number of
clusters for every query" (mean recall and mean rows after j clusters, interpolated), 1,000 test queries per kind,
three k-means seeds (the build's k-means, prep.py). It is not the library's reader and none of these rows is the
library's count. Datasets: glove 1,183,514 x 100 with held-out item queries; yahoo 677,305 x 384 with held-out item
queries; LAION 999,448 x 512 with 1,000 held-out images (in-distribution) and 1,000 captions (OOD: text prompts
against image embeddings). pc = rows a cluster on average.

The arms, fixed before the full runs (NOTEBOOK §0): **static** μ_c (ψ = 0) and μ_c + ψσ_c, ψ ∈ {0, 1, 2, 3, 4, 6},
"static best" the best ψ at each target; **oracle_J** the list policy following only found true answers; **list_J**
the causal policy (follow every row of the running best 10; read the unread cluster with most votes, ties by static
rank, else the next static cluster); **clair** N_c/n_c.

## Verdict in one paragraph

Every pre-stated bar fails, on every dataset, query kind, cluster size and seed. The coverage of a found answer's list
is **below** that of the same number of further static clusters everywhere (ratio 0.76 to 0.93 against a bar of 1.3,
and below the proposal's own "dead" line of 1.0). Even the oracle replay, the ceiling of every list policy, does not
read fewer rows than the static order at recall 0.95 (0.77 to 1.02 times as few); the causal lists read 5 to 33%
more. No variant passes; the best (alternating list and static reads) reaches 1.01 to 1.14. The lists help only at
recall 0.99 on yahoo and LAION images (1.1 to 1.4 times). OOD text loses more than images, as predicted. Answer rows
on LAION images are as clumped as the toy's (mean pairwise cosine 0.78 = τ_k), so clumping, the statistic the proposal
offered to predict success, does not predict it. The direction does not survive at recall 0.9 to 0.95.

## 1. Coverage test (§1.7, item 1)

**Bar, quoted before the run:** "the list's coverage is at least 1.3 times the static order's at J = 8 and J = 32 on
held-out in-distribution queries of two of the three datasets. If it is below 1.0, the direction is dead for that
data."

Definition as the proposal's toy computes it (`coloc_sim2.py`, `router_roc`): x is the true answer row whose cluster
comes first in the static order (μ_c + ψ*σ_c, ψ* the best static ψ at recall 0.95 on that partition); "list coverage"
is the mean share of the answer's rows outside c(x) whose cluster is among the f foreign clusters of x's J nearest
rows; "static coverage" the share in the f clusters following c(x) in the static order. Queries whose whole answer is
in c(x) are not counted (they are 20 to 45% of queries).

[measured; `routers_test.py`, `run_main.sh`; pc 2000; mean of 3 seeds, range over seeds]

| dataset | kind | J | clusters named | list coverage | static coverage | ratio | bar 1.3 |
|---|---|---|---|---|---|---|---|
| glove | item | 8 | 2.2 | 0.290 | 0.357 | 0.81 (0.77–0.83) | fail |
| glove | item | 32 | 6.1 | 0.485 | 0.581 | 0.83 (0.81–0.86) | fail |
| yahoo | item | 8 | 1.8 | 0.386 | 0.448 | 0.86 (0.83–0.88) | fail |
| yahoo | item | 32 | 4.8 | 0.617 | 0.704 | 0.88 (0.86–0.89) | fail |
| LAION | image | 8 | 1.7 | 0.411 | 0.445 | 0.93 (0.90–0.94) | fail |
| LAION | image | 32 | 4.0 | 0.644 | 0.696 | 0.93 (0.92–0.93) | fail |
| LAION | text (OOD) | 8 | 1.6 | 0.228 | 0.296 | 0.77 (0.74–0.79) | (OOD, not in the bar) |
| LAION | text (OOD) | 32 | 4.0 | 0.397 | 0.519 | 0.76 (0.75–0.78) | |

J = 16 lies between (0.83, 0.87, 0.93, 0.75). By cluster size the ratio rises slowly with the cluster and stays below
1 (J = 8 / 32): glove 0.79/0.83, 0.81/0.83, 0.88/0.87, 0.90/0.89 at pc 1,000, 2,000, 4,000, 8,000; yahoo
0.83/0.87 to 0.91/0.92; LAION images 0.92/0.92 to 0.99/0.98; LAION text 0.79/0.77 to 0.90/0.88.

**Verdict: fails on all three datasets; below 1.0 everywhere, so by the proposal's own criterion the direction is dead
for this data.** In the toy the same statistic was 0.72 against 0.44 (filament) and 0.38 against 0.57 (smooth
control); the real datasets sit on the control's side.

## 2. Replays

### 2.1 Main table, recall 0.95, pc 2000

**Bar (§1.7 item 2, applied by the coordinator to the causal replay):** at least 1.25 times fewer rows than the static
order at recall 0.95, on three seeds and 1,000 queries.

Rows read (mean of 3 seeds) and, in brackets, static best / arm over seeds (above 1 is a gain).
[measured; `routers_test.py`; pc 2000]

| dataset | kind | static μ_c | static best (ψ) | oracle J = 8 | oracle J = 32 | causal J = 8 | causal J = 16 | causal J = 32 | clairvoyant |
|---|---|---|---|---|---|---|---|---|---|
| glove | item | 160,994 (0.70–0.72) | 113,734 (3–4) | 111,177 (1.01–1.05) | 147,722 (0.76–0.78) | 129,204 (0.87–0.89) | 146,133 (0.77–0.79) | 167,255 (0.67–0.70) | 14,547 (7.79–7.86) |
| yahoo | item | 31,768 (0.81–0.83) | 26,077 (2–3) | 26,228 (0.96–1.05) | 28,124 (0.92–0.93) | 27,297 (0.94–0.99) | 27,326 (0.93–0.99) | 27,842 (0.92–0.95) | 9,103 (2.77–3.03) |
| LAION | image | 46,291 (0.42–0.45) | 20,334 (3) | 21,072 (0.91–1.03) | 22,404 (0.87–0.96) | 21,544 (0.87–1.05) | 22,195 (0.84–1.01) | 22,882 (0.82–0.96) | 8,332 (2.37–2.57) |
| LAION | text (OOD) | 124,546 (0.39–0.42) | 51,221 (3–4) | 50,706 (0.99–1.02) | 63,502 (0.78–0.83) | 56,072 (0.90–0.93) | 63,016 (0.80–0.83) | 69,575 (0.72–0.75) | 11,421 (4.40–4.59) |

Clusters read at recall 0.95 (and list lookups a query): glove static best 51.2, oracle J = 8 49.6 (9.5 lookups),
causal J = 32 74.8 (20.1 lookups), clairvoyant 6.3; yahoo 12.9, 12.8 (9.5), 13.6 (15.6), 4.4; LAION images 9.5, 9.6
(9.5), 10.3 (15.4), 3.8; LAION text 24.6, 23.9 (9.5), 32.3 (19.5), 5.3. Centres scored: all K (592, 339, 500, 500)
for every arm. Full tables at 0.9 and 0.99: `out/tables.md`.

**Verdict: the causal replay fails the bar on every dataset and seed (best seed 1.05). The oracle replay, the ceiling,
also fails (best seed 1.05).** The gap to the clairvoyant order is large (2.4 to 7.8 times), so there is room; the
lists do not find it.

### 2.2 Recall 0.9 and 0.99, pc 2000 (static best / arm, mean of seeds)

| dataset | kind | target | oracle J = 8 | oracle J = 32 | causal J = 8 | causal J = 32 | clairvoyant |
|---|---|---|---|---|---|---|---|
| glove | item | 0.90 | 0.92 | 0.73 | 0.76 | 0.62 | 4.6 |
| glove | item | 0.99 | 1.02 | 0.96 | 1.00 | 0.91 | 17.0 |
| yahoo | item | 0.90 | 0.93 | 0.87 | 0.91 | 0.88 | 2.0 |
| yahoo | item | 0.99 | 1.42 | 1.23 | 1.38 | 1.29 | 7.0 |
| LAION | image | 0.90 | 0.95 | 0.87 | 0.87 | 0.82 | 1.8 |
| LAION | image | 0.99 | 1.18 | 1.08 | 1.18 | 1.09 | 5.1 |
| LAION | text | 0.90 | 0.87 | 0.71 | 0.77 | 0.66 | 3.0 |
| LAION | text | 0.99 | 1.06 | 1.04 | 1.06 | 1.00 | 9.7 |

The one place lists gain is the last answer row at recall 0.99 on yahoo (1.3 to 1.4 times, every seed above 1.2 for
J = 8) and LAION images (1.1 to 1.2): when the static order has found nine answers, the tenth is often in a cluster
the found answers name and the static key puts far down. No bar was stated at 0.99; this is an observation, not a
pass.

### 2.3 Every causal variant tried (pc 2000; static best / variant at recall 0.9 / 0.95 / 0.99, mean of seeds; worst seed at 0.95 in brackets)

None was tuned after seeing results; all were fixed in NOTEBOOK §0 before the full runs.

| variant | glove item | yahoo item | LAION image | LAION text (OOD) |
|---|---|---|---|---|
| list J = 8 (main) | 0.76 / 0.88 / 1.00 (0.87) | 0.91 / 0.96 / 1.38 (0.94) | 0.87 / 0.95 / 1.18 (0.87) | 0.77 / 0.91 / 1.06 (0.90) |
| list J = 16 (main) | 0.69 / 0.78 / 0.97 (0.77) | 0.90 / 0.95 / 1.33 (0.93) | 0.86 / 0.92 / 1.16 (0.84) | 0.71 / 0.81 / 1.07 (0.80) |
| list J = 32 (main) | 0.62 / 0.68 / 0.91 (0.67) | 0.88 / 0.94 / 1.29 (0.92) | 0.82 / 0.89 / 1.09 (0.82) | 0.66 / 0.74 / 1.00 (0.72) |
| J = 32, need 2 votes (v2) | 0.72 / 0.86 / 1.00 (0.85) | 0.89 / 0.95 / 1.38 (0.93) | 0.83 / 0.89 / 1.15 (0.82) | 0.70 / 0.83 / 1.05 (0.80) |
| J = 32, need 3 votes (v3) | 0.81 / 0.95 / 1.01 (0.95) | 0.90 / 0.98 / 1.36 (0.96) | 0.83 / 0.91 / 1.23 (0.83) | 0.76 / 0.92 / 1.04 (0.91) |
| J = 32, follow best 1 row (m1) | 0.86 / 0.98 / 1.01 (0.96) | 0.84 / 0.98 / 1.24 (0.96) | 0.83 / 0.93 / 1.18 (0.87) | 0.82 / 0.96 / 1.03 (0.95) |
| J = 32, follow best 3 rows (m3) | 0.72 / 0.83 / 0.99 (0.82) | 0.85 / 0.94 / 1.34 (0.93) | 0.81 / 0.86 / 1.12 (0.82) | 0.71 / 0.86 / 1.05 (0.85) |
| J = 32, store 2 clusters (E2) | 0.80 / 0.92 / 0.99 (0.91) | 0.77 / 0.86 / 1.09 (0.85) | 0.76 / 0.83 / 1.17 (0.77) | 0.74 / 0.91 / 1.00 (0.89) |
| J = 8, store 2 clusters (E2) | 0.83 / 0.95 / 1.00 (0.94) | 0.84 / 0.93 / 1.22 (0.88) | 0.83 / 0.91 / 1.17 (0.85) | 0.80 / 0.97 / 1.03 (0.95) |
| J = 32, alternate list and static (alt) | 0.99 / 1.01 / 0.98 (1.00) | 1.03 / 1.14 / 1.49 (1.12) | 0.98 / 1.09 / 1.32 (1.04) | 0.98 / 1.05 / 1.06 (1.05) |
| J = 32, toy's mixed key β = 1 | 0.67 / 0.69 / 0.91 (0.68) | 1.00 / 1.01 / 1.25 (1.00) | 0.98 / 1.02 / 1.11 (1.00) | 0.79 / 0.80 / 1.01 (0.79) |
| J = 32, toy's mixed key β = 3 | 0.59 / 0.64 / 0.90 (0.63) | 0.93 / 0.93 / 1.19 (0.91) | 0.88 / 0.93 / 1.06 (0.89) | 0.69 / 0.74 / 0.99 (0.72) |
| oracle J = 8 | 0.92 / 1.02 / 1.02 (1.01) | 0.93 / 0.99 / 1.42 (0.96) | 0.95 / 0.97 / 1.18 (0.91) | 0.87 / 1.01 / 1.06 (0.99) |
| oracle J = 32 | 0.73 / 0.77 / 0.96 (0.76) | 0.87 / 0.93 / 1.23 (0.92) | 0.87 / 0.91 / 1.08 (0.87) | 0.71 / 0.81 / 1.04 (0.78) |

The pattern is the same in every column: the less the lists are allowed to override the static order (fewer votes
needed → more, longer lists → worse; v3, m1, E2, alt → nearer 1), the less they lose. Alternation is the only variant
above 1 at 0.95 on three of four sets, by 5 to 14%, inside the 8 to 15% the leaves study says three seeds resolve, and
it beats the oracle with strict list-first priority, which says the loss comes from the priority rule's cost, not from
missing information about which rows are answers.

## 3. Where it fails: OOD, and the clumping statistic

### 3.1 In-distribution against OOD on LAION (one corpus, pc 2000)

| | coverage ratio J = 8 / 32 | oracle J = 32 at 0.95 | causal J = 8 / 32 at 0.95 | answer rows' mean pairwise cosine | τ_k | τ_k² |
|---|---|---|---|---|---|---|
| images (in-distribution) | 0.93 / 0.93 | 0.91 | 0.95 / 0.89 | 0.784 | 0.782 | 0.621 |
| captions (OOD) | 0.77 / 0.76 | 0.81 | 0.91 / 0.74 | 0.691 | 0.324 | 0.106 |

[measured; `routers_test.py`, `extras.py pairs`] The proposal predicted a loss on OOD and there is one: the causal
J = 32 list reads 35% more rows than the static order on captions and 12% more on images. Relative to images, OOD
costs the lists a further 10 to 20%. The toy's OOD class prompts lost 4 to 16% [model]; the real loss is larger.

### 3.2 The clumping statistic (Proposition 1.3) and its neighbours

[measured; `extras.py pairs`; 1,000 queries; the D4 cap on 200 queries; own-cluster share and ϱ_c at pc 2000 seed 0]

| dataset | kind | τ_k | τ_k² | answer pair cosine | least cosine top-1 to the other 9 (median; 10%) | rows within it of the top-1 (median, share) | own-cluster share of an answer's 10 nearest | other answers in top-1's 32 nearest | ϱ_c(q, x) mean (10–90%) |
|---|---|---|---|---|---|---|---|---|---|
| glove | item | 0.601 | 0.368 | 0.537 | 0.431; 0.258 | 3,801 (0.32%) | 0.55 | 0.30 | 0.67 (0.54–0.83) |
| yahoo | item | 0.557 | 0.314 | 0.519 | 0.422; 0.234 | 606 (0.09%) | 0.62 | 0.47 | 0.74 (0.60–0.87) |
| LAION | image | 0.782 | 0.621 | 0.784 | 0.753; 0.566 | 332 (0.03%) | 0.68 | 0.49 | 0.83 (0.72–0.94) |
| LAION | text | 0.324 | 0.106 | 0.691 | 0.591; 0.416 | 8,866 (0.89%) | 0.62 | 0.23 | 0.56 (0.42–0.70) |

Check of Proposition 1.3: the product law predicts answer pairs near τ_k² when there is no structure beyond the
dimension. On every set they sit far above it: glove and yahoo at 1.46 and 1.65 τ_k², LAION images exactly at τ_k
(the toy's filament data had 0.82 against τ_k² = 0.67, i.e. near τ_k, and gained), LAION text at 6.5 τ_k² (an OOD
answer is a tight group of images far from the query). **So the data are clumped in the proposal's sense, most of all
LAION images, and the lists still lose there.** The statistic does not say in advance on which data the lists help.
What does track the loss is the coverage ratio itself (0.76 text < 0.81 glove < 0.86 yahoo < 0.93 images), and the
share of the other answers that are among the top answer's 32 nearest rows (0.23, 0.30, 0.47, 0.49): fewer than half
of the answer is in the first answer's neighbourhood even on the most clumped set, and most of that half is already
in the same cluster (own-cluster share 0.55 to 0.68), where the static order reads it anyway.

For D4 (proposal 03), the bar to reopen was "least cosine within the true top 10 of OOD queries at least 0.9 of its
in-distribution value, and rows within it of the best row under 0.5% of the corpus". On LAION: 0.591/0.753 = 0.78 and
0.89% of the corpus. **D4 stays closed.**

## 4. The exponent in N (Direction 2, §2.7)

PENDING

## 5. The unit of a read (Direction 3): footprint and list gain by cluster size

[measured; `routers_test.py`; recall 0.95, mean of 3 seeds; gains are static best / arm]

| dataset | kind | pc | footprint (clusters holding the answer) | κ_co | clairvoyant clusters at 0.95 | static best rows | static best clusters | oracle J = 32 | causal J = 8 | causal J = 32 | clairvoyant |
|---|---|---|---|---|---|---|---|---|---|---|---|
| glove | item | 1,000 | 5.13 | 0.321 | 6.76 | 90,643 | 78.7 | 0.82 | 0.92 | 0.68 | 10.75 |
| glove | item | 2,000 | 4.72 | 0.359 | 6.27 | 113,734 | 51.2 | 0.77 | 0.88 | 0.68 | 7.82 |
| glove | item | 4,000 | 4.28 | 0.402 | 5.71 | 141,738 | 32.4 | 0.75 | 0.85 | 0.69 | 5.53 |
| glove | item | 8,000 | 3.88 | 0.443 | 5.02 | 186,278 | 21.2 | 0.82 | 0.86 | 0.76 | 4.19 |
| yahoo | item | 1,000 | 3.88 | 0.429 | 4.71 | 16,978 | 16.8 | 0.94 | 0.96 | 0.93 | 3.45 |
| yahoo | item | 2,000 | 3.62 | 0.462 | 4.42 | 26,077 | 12.9 | 0.93 | 0.96 | 0.94 | 2.87 |
| yahoo | item | 4,000 | 3.37 | 0.499 | 4.06 | 41,776 | 10.4 | 0.98 | 0.99 | 0.99 | 2.50 |
| yahoo | item | 8,000 | 3.11 | 0.539 | 3.73 | 62,712 | 7.7 | 0.95 | 1.01 | 0.99 | 2.05 |
| LAION | image | 1,000 | 3.42 | 0.501 | 4.32 | 14,623 | 13.4 | 0.90 | 0.92 | 0.87 | 3.02 |
| LAION | image | 2,000 | 3.08 | 0.546 | 3.80 | 20,334 | 9.5 | 0.91 | 0.95 | 0.89 | 2.44 |
| LAION | image | 4,000 | 2.84 | 0.581 | 3.45 | 33,242 | 7.6 | 0.96 | 1.01 | 0.96 | 2.19 |
| LAION | image | 8,000 | 2.56 | 0.626 | 3.02 | 53,442 | 5.9 | 0.97 | 0.98 | 0.96 | 1.93 |
| LAION | text | 1,000 | 4.83 | 0.323 | 5.87 | 37,668 | 37.7 | 0.83 | 0.94 | 0.75 | 6.02 |
| LAION | text | 2,000 | 4.39 | 0.368 | 5.33 | 51,221 | 24.6 | 0.81 | 0.91 | 0.74 | 4.48 |
| LAION | text | 4,000 | 3.99 | 0.413 | 4.79 | 74,395 | 17.5 | 0.85 | 0.92 | 0.80 | 3.59 |
| LAION | text | 8,000 | 3.61 | 0.456 | 4.32 | 110,436 | 12.4 | 0.88 | 0.93 | 0.85 | 2.84 |

Conjecture 3.2 (footprint F_r ∝ n̄^(−b), 0.1 ≤ b ≤ 0.35, b < 1 − u): fitted over pc 1,000 to 8,000 only (one octave
of the five sizes the conjecture names), the clairvoyant clusters give b = 0.14 / 0.18 (glove, recall 0.95 / 0.9),
0.11 / 0.14 (yahoo), 0.17 / 0.17 (LAION images), 0.15 / 0.18 (LAION text), and the static order's rows grow as n̄^u
with u = 0.34 / 0.40, 0.63 / 0.71, 0.63 / 0.72, 0.52 / 0.59. So b < 1 − u holds on all four and b is in the
conjectured range [measured, over a factor 8 in n̄ only]. The order gap (static over clairvoyant rows) grows as units
shrink, as the conjecture says (glove 4.2 → 10.8 from 8,000 to 1,000 rows). But the lists recover none of it at any
size: their loss is smallest at the largest clusters, where there is least to gain.

## 6. Cost of the lists

PENDING

## 7. Why the two toys disagree

PENDING

## 8. Timings

PENDING

## Running the portable script

PENDING

## What this changes

PENDING
