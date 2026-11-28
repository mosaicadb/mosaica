# filt2: the one-price stop across k and under visible sets

**Question.** The one-price stop (item 4) answers only unfiltered queries at its calibration's k: any other k, and
any visible set, fall back to today's stop. filt1 found that under visible sets it over-reads at the unfiltered dial
(stage 1), and that the dial misses badly at k other than 10. Can one calibration serve every k, and can it carry
the stop to filtered queries without a calibration per filter?

**Answer.** [measured, replay; library numbers below where marked]
1. **Across k, yes** (the owner's added direction, (a) and (b)). gamma is nearly linear in ln k. One calibration
   stores gamma and the level width at k = 1, 3, 10, 30, 100, 300 and 1,000. It holds kappa k at its k = 10 value past
   k = 10 (kappa >= 1), and it also stores the knee where kappa reaches 1. Read piecewise linearly in ln k, it meets
   every target at every held-out k (2, 5, 20, 50, 200, 500) on glove, LAION image and LAION text, at 0.48 to 0.95 of
   today's rows at its psi re-fitted for that k. Today's stop at its k = 10 psi, which is what a user has at any k,
   delivers recall@1 of only 0.78 to 0.82 for a target of 0.9, and over-reads 1.9 to 2.9 times at k >= 100.
2. **Filters through the same curve, for sets spread like a random draw** ((c), direction 1). For a visible set with
   share p, the stop reads the visible rows at the effective k = k / p. random-25 and random-1 then meet every target
   at k = 10 on all three query sets, with no per-filter fitting, at 0.41 to 1.00 of today's rows at the set's
   re-fitted psi. random-25 at k = 100 does too; at k = 1 it misses two cells. Correlated sets (300-centre regions,
   the 1% around one row) do not hold: the effective k misses them by 0.05 to 0.36 at 0.9. They are recognised by how
   their rows spread over the clusters and keep today's stop.
3. **The reader is changed** (commit at the end; switch: the calibration itself). A calibration across k
   (`calibrate_one_price(..., ks=curve_ks())`) turns on:
   - **the stop at any k from 1 to 1,000** (5% slack at the top). Timed at 0.47 to 1.02 of today's time at its
     re-fitted psi (k 1, 50, 100);
   - **the stop under a visible set at the effective k**, when the set's dispersion over the clusters is at most 10
     and it holds at least 64 visible rows a cluster on average. random-25 at k = 10 timed at 0.75 to 1.02;
   - **a guard** that sends a query to today's stop when the visible rows of its first cluster sit far below their
     cluster's centre.

   Everything else keeps today's stop with a `fallback` reason. 1% sets were timed 1.10 to 2.07 times slower, though
   they touch fewer rows, hence the 64-row condition. A calibration of one k behaves exactly as before. LAION image at
   k = 1 to 5 falls short of its targets at the dial (0.85 to 0.89 for 0.9) because its example queries are corpus rows.
   Its calibration's cost is the open issue: 7 to 17.5 times the k = 10 calibration (58 min on LAION text).
4. **Directions 2 and 3 were not built.** Per-cluster visible-row statistics fix region-25 on glove but not on LAION.
   Per-set gamma from 200 example queries works on some correlated sets but costs a calibration per filter. The
   per-query tau correction failed.

## How it was measured

- **Replays** [measured, idealised reader on the library's partition]: whole clusters read, exact scores inside them,
  the library's mu_c, sigma_c(q) and cheap spread rad_c s (filt1's exports; the filt2 indexes have filt1's partition
  and statistics to 1e-9, `check_part.py`), one build seed (fit seed 1000), 1,000 test queries, recall@k against exact
  truth among the visible rows. The rule (kappa, m, f) is the one each index's k = 10 calibration chose (glove 1 / 16 /
  1.0, LAION image 16 / 8 / 1.0, text 16 / 16 / 1.15; the library's calibration on the filt2 indexes reproduces
  filt1's gammas). gamma at each k is the idealised calibration on 1,000 training queries of the served kind (glove
  `qtrain_item`, text `qtrain_text`, image 1,000 corpus rows, each excluded from its answers), truth to depth 1,000.
- **Today's stop**: the library's own reader (`ONE_PRICE_OFF`, `today2.py`), psi swept 0 to 12 under every set and k,
  counted the same way over the clusters it read. "Today@set" is at the psi that meets the target on that set's (or
  that k's) test queries: the bar's baseline. "Today unf" is at the psi that meets it unfiltered at k = 10 on the
  training queries: what a user has today at any k and under any filter.
- **Rows**: visible rows in the clusters read. **Bar**: delivered >= target - 0.01 and rows (where timed, also time)
  <= today@set.
- **Visible sets** as filt1's (`vis_sets.py`; random-1/25, region-1/25 with 300 centres, cap-1, and per query each
  cluster's bottom / top quarter), plus smoothly tilted 25% sets (`tilt.py`: cluster c's share proportional to
  exp(alpha z_c), z_c its centroid's projection on one random direction; dispersion 1.3 to 330).
- Scripts, runs and dead ends: `NOTEBOOK.md`. Every cell of every arm: `out/tables.md`; the summary tables below:
  `out/summary.md` (`summary2.py`).

## Across k (the owner's direction; direction 1's backbone)

**(a) Separate calibrations per k, nearest or interpolated.** gamma per target falls steadily with k. At 0.9 it goes
from 4.44 to 2.65 on glove between k 1 and 1,000, from 3.38 to 0.33 on image and from 3.83 to 0.62 on text (kappa fixed).
- Nearest stored k (of 1, 10, 100, 1,000) misses held-out k by up to 0.07 (glove k 5: 0.855 at 0.9) and over-reads
  by up to 1.3 times on the other side.
- Linear in ln k through 1, 10, 100, 1,000 holds glove to within 0.005. On LAION image it misses 2, 3, 20 and 50 by up
  to 0.016: the curve bends.
- Through 1, 3, 10, 30, 100, 300, 1,000 it holds every held-out k. Extrapolating past the last stored k does not
  hold: through 1, 10, 100, the k = 500 and 1,000 cells over-read with gamma held, or miss by up to 0.13 with a
  quadratic.

**(b) One curve with kappa as a function of k.** With kappa fixed at the k = 10 rule's 16 (LAION), gamma solved for
k >= 200 still meets every target but reads 1.04 to 1.27 times today's rows. tau-hat then sits at the 16k-th
expected row, deep in the tail. With kappa 1 the same k read 0.74 to 0.99. Holding kappa k at its k = 10 value
(kappa(k) = clamp(kappa 10 / k, 1, kappa)) gives a kink at k = 160 where kappa reaches 1. Read between 100 and 300,
the curve missed k = 200 by 0.011 to 0.019 until the knee was stored as well.

**Direction 4 (the clusters priced first grown to 2 kappa k rows) is required past k ~ 200.** Without it LAION
image's tau-hat has no root on 23% of queries at k = 500 and on all of them at 1,000: 8 clusters of ~1,000 rows hold
fewer than 16,000 rows. gamma is then -inf and the stop reads every priced cluster (17 to 49 times today's rows).

The reader's rule [measured, replay]: delivered recall@k (rows over today's at its psi re-fitted at that k) at 0.9 /
0.95 / 0.99; bold meets the bar. Last column: today's stop at its k = 10 psi.

| query set | k | reader | today at k = 10's psi |
|---|---|---|---|
| glove | 1 | **0.893 (0.59)** / **0.951 (0.51)** / **0.991 (0.43)** | 0.785 (0.32) / 0.862 (0.27) / 0.956 (0.30) |
| glove | 2 (held out) | **0.900 (0.60)** / **0.947 (0.61)** / **0.988 (0.48)** | 0.825 (0.43) / 0.894 (0.45) / 0.970 (0.46) |
| glove | 5 (held out) | **0.901 (0.76)** / **0.948 (0.64)** / **0.989 (0.57)** | 0.872 (0.81) / 0.928 (0.71) / 0.984 (0.75) |
| glove | 20 (held out) | **0.904 (0.78)** / **0.952 (0.87)** / **0.991 (0.72)** | 0.927 (1.41) / 0.965 (1.57) / 0.994 (1.31) |
| glove | 50 (held out) | **0.903 (0.95)** / **0.951 (0.77)** / **0.991 (0.78)** | 0.950 (2.31) / 0.980 (1.82) / 0.997 (1.70) |
| glove | 100 | **0.901 (0.87)** / **0.949 (0.77)** / **0.990 (0.76)** | 0.963 (2.53) / 0.987 (2.11) / 0.999 (1.83) |
| glove | 200 (held out) | **0.899 (0.84)** / **0.949 (0.89)** / **0.990 (0.88)** | 0.974 (2.82) / 0.992 (2.69) / 0.999 (2.14) |
| glove | 500 (held out) | **0.898 (0.90)** / **0.948 (0.89)** / **0.990 (0.88)** | 0.984 (3.39) / 0.996 (2.87) / 1.000 (2.09) |
| glove | 1,000 | 0.899 (1.05) / **0.950 (0.88)** / **0.990 (0.88)** | 0.990 (3.95) / 0.997 (2.77) / 1.000 (1.95) |
| LAION image | 1 | **0.891 (0.65)** / **0.945 (0.56)** / **0.998 (0.81)** | 0.784 (0.43) / 0.883 (0.42) / 0.978 (0.51) |
| LAION image | 2 (held out) | **0.892 (0.68)** / **0.944 (0.58)** / **0.994 (0.50)** | 0.819 (0.52) / 0.903 (0.52) / 0.973 (0.44) |
| LAION image | 5 (held out) | **0.899 (0.77)** / **0.946 (0.70)** / **0.988 (0.54)** | 0.869 (0.76) / 0.933 (0.78) / 0.984 (0.69) |
| LAION image | 20 (held out) | **0.893 (0.85)** / **0.946 (0.74)** / **0.989 (0.60)** | 0.913 (1.23) / 0.956 (1.16) / 0.990 (0.98) |
| LAION image | 50 (held out) | **0.895 (0.84)** / **0.947 (0.79)** / **0.989 (0.62)** | 0.936 (1.51) / 0.968 (1.47) / 0.992 (1.16) |
| LAION image | 100 | **0.897 (0.88)** / **0.948 (0.83)** / **0.989 (0.72)** | 0.949 (1.87) / 0.974 (1.76) / 0.994 (1.51) |
| LAION image | 200 (held out) | **0.894 (0.90)** / **0.947 (0.89)** / **0.989 (0.74)** | 0.958 (2.21) / 0.979 (2.11) / 0.996 (1.66) |
| LAION image | 500 (held out) | **0.894 (0.91)** / **0.948 (0.88)** / **0.989 (0.81)** | 0.966 (2.53) / 0.984 (2.36) / 0.997 (2.04) |
| LAION image | 1,000 | **0.897 (0.99)** / **0.947 (0.91)** / **0.990 (0.83)** | 0.972 (2.85) / 0.987 (2.55) / 0.998 (2.24) |
| LAION text | 1 | **0.911 (0.84)** / **0.952 (0.81)** / **0.994 (0.69)** | 0.824 (0.46) / 0.908 (0.53) / 0.981 (0.48) |
| LAION text | 2 (held out) | **0.907 (0.77)** / **0.957 (0.75)** / **0.993 (0.73)** | 0.850 (0.61) / 0.927 (0.68) / 0.988 (0.83) |
| LAION text | 5 (held out) | **0.905 (0.71)** / **0.954 (0.69)** / **0.991 (0.51)** | 0.883 (0.81) / 0.944 (0.90) / 0.989 (0.90) |
| LAION text | 20 (held out) | **0.903 (0.71)** / **0.952 (0.65)** / **0.990 (0.49)** | 0.917 (1.19) / 0.959 (1.27) / 0.993 (1.21) |
| LAION text | 50 (held out) | **0.903 (0.79)** / **0.951 (0.67)** / **0.990 (0.51)** | 0.934 (1.68) / 0.968 (1.59) / 0.995 (1.45) |
| LAION text | 100 | **0.901 (0.75)** / **0.950 (0.68)** / **0.989 (0.54)** | 0.943 (1.88) / 0.973 (1.89) / 0.996 (1.64) |
| LAION text | 200 (held out) | **0.899 (0.76)** / **0.949 (0.72)** / **0.990 (0.59)** | 0.950 (2.11) / 0.978 (2.19) / 0.997 (1.75) |
| LAION text | 500 (held out) | **0.896 (0.80)** / **0.948 (0.70)** / **0.990 (0.66)** | 0.960 (2.63) / 0.985 (2.40) / 0.999 (1.93) |
| LAION text | 1,000 | **0.898 (0.84)** / **0.949 (0.79)** / **0.990 (0.70)** | 0.970 (2.90) / 0.989 (2.75) / 0.999 (1.94) |

(LAION image's training queries are corpus rows, about 0.006 easier than its test images, as in item 4. Its cells
sit just under the target and within the bar.)

## Under visible sets

**Direction 1: the effective k.** The tau-hat solve over visible counts at kappa k equals the unfiltered one at
k / p, so the curve's gamma at k_eff = k N / N_vis (and kappa(k_eff)) should transfer to a set drawn at random. It
does, at every k and target on random-25 and random-1, except random-25 at k = 1: glove 0.886 at 0.9; text 1.02 /
1.04 of today's rows at 0.9 / 0.95. recall@1 on 1,000 queries has a sampling sd of about 0.01. Stage 1 (filt1: the
k = 10 gamma) read 1.3 to 20 times today's rows on the same sets. It also transfers to smoothly tilted sets, whose
cluster shares vary smoothly across the space:

| dispersion (glove / LAION image) | k_eff at 0.9 / 0.95 / 0.99: glove | LAION image |
|---|---|---|
| 1.3 / 1.4 | **0.902 (0.98)** / **0.949 (0.79)** / **0.990 (0.81)** | **0.888 (0.84)** / **0.940 (0.80)** / **0.988 (0.67)** |
| 6.3 / 6.0 | **0.903 (0.99)** / **0.952 (0.81)** / **0.990 (0.81)** | **0.889 (0.83)** / **0.941 (0.82)** / **0.989 (0.73)** |
| 25 / 26 | **0.899 (0.96)** / **0.950 (0.79)** / **0.990 (0.81)** | **0.899 (0.90)** / **0.946 (0.85)** / **0.988 (0.67)** |
| 108 / 108 | **0.897 (0.98)** / **0.949 (0.80)** / **0.991 (0.81)** | **0.892 (0.89)** / **0.944 (0.84)** / **0.987 (0.76)** |
| 328 / 301 | 0.905 (1.12) / **0.952 (0.87)** / **0.991 (0.83)** | 0.888 (1.08) / 0.949 (1.09) / **0.991 (0.91)** |

(kappa fixed, grown; `out/tables.md`.) It does not transfer to sets held in islands. At 0.9 the miss is region-25
0.82 to 0.87, region-1 0.64 to 0.85 and cap-1 0.86 to 0.87. The local share (visible / all rows of the first-priced
clusters) does worse, not better (region-25 0.76 to 0.82).

**Routing.** What the reader can see is the visible count per cluster (`Vis2::cl_cnt`). The dispersion of those
counts against a random draw of the same share (mean (v_c - p n_c)^2 / (p (1 - p) n_c), `oneprice::dispersion`)
measures 0.98 to 1.0 on random sets, 1.3 to 330 on the tilted sets, and 42 / 312 on cap-1 and 380 to 530 on the region
sets (glove / LAION). Every set at or below 108 held. The least that failed is 42. The reader runs the stop up to 10.

**The guard (direction 5).** top-25 and bottom-25 (each cluster's highest or lowest quarter for the query) have
dispersion 0: no count statistic tells them from random-25. On top-25 the effective k always meets the target. Its
rows over today's (at its psi re-fitted on top-25) are 0.62 to 0.93 on LAION image at k = 1 and 10; 1.02 to 1.44 on
glove and text at 0.9 / 0.95 (k = 10); and 1.03 to 1.6 at k = 100 on all three. Today's stop at its unfiltered psi,
what a user has, misses top-25 by 0.02 to 0.41. On bottom-25 the effective k misses badly on LAION (image
0.87 to 0.94, text 0.71 to 0.86), where today's stop delivers 1.0 at 8 to 20 times its re-fitted rows. The stop
therefore reads its first cluster directly and takes the visible rows' mean z = (s - mu) / sigma. Below -0.5 over at
least 30 rows, the query goes to today's stop at the curve's psi for the target. On the first cluster (by mu + 4 rad
s) this mean is -0.9 to -1.6 (p5 to p95) on bottom-25 and +0.9 to +1.5 on top-25. On random-25 it stays within
-0.12 to +0.11. In the replay it hands over every bottom-25 query and no random, top-25 or cap-1 query, and bottom-25
gets today's result (recall 1.0) plus one cluster's read.

Reader's rule at k = 10 [measured, replay]: delivered (rows over today@set) at 0.9 / 0.95 / 0.99; last column today unf.

| set | glove | LAION image | LAION text | today unf (glove / image / text at 0.9) |
|---|---|---|---|---|
| random-25 (stop) | **0.900 (1.00)** / **0.952 (0.81)** / **0.991 (0.81)** | **0.892 (0.81)** / **0.945 (0.75)** / **0.990 (0.61)** | **0.904 (0.92)** / **0.950 (0.80)** / **0.990 (0.71)** | 0.949 (2.32) / 0.946 (1.77) / 0.936 (1.68) |
| random-1 (today, "sparse"; the stop replayed: rows pass, time failed) | **0.895 (0.93)** / **0.948 (0.85)** / **0.989 (0.88)** | **0.893 (0.41)** / **0.944 (0.60)** / **0.989 (0.72)** | **0.897 (0.74)** / **0.949 (0.76)** / **0.991 (0.79)** | 0.992 (3.79) / 0.988 (2.44) / 0.990 (4.34) |
| top-25 (stop) | 0.926 (1.44) / 0.965 (1.20) / **0.994 (0.99)** | **0.913 (0.93)** / **0.956 (0.86)** / **0.994 (0.80)** | 0.919 (1.02) / **0.960 (0.99)** / **0.992 (0.72)** | 0.670 (0.17) / 0.784 (0.42) / 0.742 (0.26) |
| bottom-25 (guard: today) | 1.000 (46.7) / 1.000 (54.1) / 1.000 (83.5) | 1.000 (8.45) / 1.000 (9.87) / 1.000 (10.8) | (as today unf) | 1.000 (46.2) / 1.000 (8.09) / 0.998 (10.2) |
| region-25 (today) | – | – | – | 0.916 (1.14) / 0.877 (0.79) / 0.888 (0.88) |
| region-1, cap-1 (today) | – | – | – | 0.93 to 0.99 at 1.2 to 4.3 times |

At k = 1 and 100 (random-25): k = 100 meets every cell (0.79 to 0.91 of today's rows). At k = 1, glove misses 0.9 by
0.014, and text's rows are 1.02 / 1.04 at 0.9 / 0.95. The other cells meet (`out/summary.md`).

## The other directions

Delivered (rows over today@set) at 0.9, k = 10 [measured, replay]; all targets in `out/summary.md`.

| set | k_eff (built) | d2c: visible centroid + trace ratio | d2x: exact visible moments | d3: gamma from 200 example queries under the set (worst of 5) | corr4: per-query correction | stage 3: gamma fitted on the test queries (bound) |
|---|---|---|---|---|---|---|
| region-25 glove / image / text | 0.855 / 0.818 / 0.865 | **0.902 (0.84)** / 0.874 (1.04) / 0.902 (1.01) | 0.911 / 0.876 / 0.902 | 0.905 / 0.884 / 0.904 (0.899 / 0.869 / 0.899) | 0.892 / 0.872 / 0.904 at 0.95 to 1.58 times | 0.85 / 1.07 / 1.02 times |
| region-1 | 0.851 / 0.635 / 0.737 | 0.937 (1.30) / 0.446 / 0.525 | 0.949 / 0.454 / 0.531 | 0.900 (1.16) / **0.894 (0.94)** / 0.904 (1.05) | 0.838 / 0.490 / 0.513 | 1.17 / 0.97 / 1.03 times |
| cap-1 | 0.865 / 0.860 / 0.863 | 0.909 (1.02) / 0.792 / 0.813 | 0.942 / 0.799 / 0.822 | 0.896 (1.10) / 0.889 (1.53) / 0.908 (2.23) | 0.733 / 0.669 / 0.704 | 1.13 / 1.66 / 2.02 times |
| top-25 | 0.926 / 0.913 / 0.919 | 0.930 / 0.920 / 0.921 | **0.846 / 0.887 / 0.852** | 0.899 (1.04) / **0.898 (0.84)** / **0.905 (0.93)** | 0.799 / 0.856 / 0.800 | 1.02 / 0.85 / 0.87 times |
| bottom-25 | 0.996 / 0.868 / 0.714 | 1.000 / 0.978 / 0.982 at 2.4 to 17 times | 1.000 at 2.1 to 6.9 times | 0.884 / 0.906 / 0.890 at 2.1 to 20 times | 1.000 at 96 to 353 times | 2.1 to 22 times |

- **Direction 2 (statistics of the visible rows per cluster).** The cheap form (each cluster's visible centroid,
  exact mean score q . c_vis, and sigma_c sqrt(tr C_vis / tr C)) fixes glove region-25 at every target (0.82 to 0.95
  of today's rows). On LAION it misses region-25 at 0.9 by 0.026 (image) and reads 1.01 to 1.04 times today's
  (text). It makes the 1% correlated sets worse on LAION. With the exact visible moments (an oracle), top-25 misses by
  0.05 to 0.11: the moment-matched normal of a truncated quarter has too thin a tail, as filt1's stage 2 found. Its
  set-up is one pass over the visible rows' vectors per set (about N_vis rows: 250,000 for a 25% set, the rows of 10 to
  40 queries). It needs a centroid dot product per priced cluster per query. It was not built: it clears the bar on
  one dataset's one kind of set, and that set is routed away anyway.
- **Direction 3 (calibrating on the set).** Per-set gamma from 200 example queries under the set (5 draws) is close
  to the bound everywhere. It meets region-1 on LAION image (0.894 at 0.94 times; worst draw 0.885) and is near par
  on region-25 (0.87 to 1.09 times, worst draws 0.869 to 0.899). It misses or over-reads on cap-1 and bottom-25. The
  price is 200 exact filtered queries per set and a calibration per set, so the stop for a filter would arrive only
  after that many queries. Not built (see "next"). The per-query alternative, shifting tau-hat by the observed minus
  predicted k-th best over the first 2 or 4 clusters read, failed everywhere: random-1 0.82 to 0.87, top-25 0.80 to
  0.86, bottom-25 96 to 353 times the rows.
- **Direction 4 (the first-priced clusters grown by visible rows)** is built: it is what makes large k and 1% sets
  work. LAION image random-1 at k = 10 reads 20 times today's rows without it and 0.41 to 0.72 with it.
- **Direction 5 (hybrids).** The guard above is the built one. The intermediate dispersions between 10 and 42 are
  untested on sets held in islands.

## Library

**What was built** (commit at the end; `crates/liminal/src/v2/oneprice.rs`, `adaptive.rs`, `python/src/lib.rs`):
- **`Calibration::curve`.** Per stored k, a gamma and today's psi per target. It is written to the calibration JSON as
  `curve` only when present: a calibration of one k is byte-identical to before and behaves as before ("other k").
  - `dial_at` gives the gamma and level width for a dial (the psi argument, a gamma of the calibration's own k) at
    any k inside the stored range, plus 5% slack (`K_SLACK`). It is piecewise linear between the targets and in ln k
    between stored k.
  - `kappa_at` holds kappa k at its own-k value past the own k, with kappa >= 1. `op_at` gives the full settings.
- **`Adaptive::calibrate_curve`** (Python `calibrate_one_price(..., ks=Index.curve_ks())`) runs `calibrate` at the
  own k, then at 1, 3, 30, 100, 300, 1,000 and the kappa knee. Each k uses the own rule with `kappa_at`, today's psi at
  that k (the width) and gamma refined on the reader at that width.
- **`knn_oneprice_vis`**: the stop over a visible set's rows, with the first-priced clusters grown to 2 kappa k rows
  (direction 4) and the guard (direction 5). `knn_oneprice_op` is unchanged: it is `knn_oneprice_vis` without either.
- **`knn` routing.**
  - At the own k, unfiltered: as before.
  - Any other k in range: the curve.
  - Under a visible set with `dispersion` <= 10 (`VIS_DISP_MAX`) and at least 64 visible rows a cluster holding one
    (`VIS_ROWS_MIN`, the field `Adaptive::vis_rows_min`): the curve at k_eff = k N / N_vis, with the guard.
  - Otherwise today's stop, with `fallback`:
    - "k out of range": k, or k_eff, outside the curve;
    - "visible set clustered": dispersion over 10;
    - "visible set sparse": under 64 rows a cluster;
    - "visible rows skewed": the guard decided;
    - "visible set": a calibration of one k;
    - "other k", "no k stored", "no calibration", "too few queries", "switched off" as before.
- `AdaptiveInfo::gamma`, `k_eff`, Python `one_price_at(psi, k)` and `Index.curve_ks()` are read-outs.
- lw.py / worker.py: `--k`, `--vis`, `--truth` for counts and time.

**Checks.**
- `cargo test --release` through heavy: 149 + 4 passed, 0 failed, 18 ignored (was 145 + 4). The new tests:
  - `the_one_price_curve_covers_any_k` (e2e): own k identical to a calibration of one k; held-out k on the curve;
    past the range today's; exact queries untouched; random set at the effective k; clustered set today's; the guard;
  - `the_one_price_curve_delivers_at_each_k` (e2e);
  - `the_curve_reads_gamma_at_any_k` (unit): JSON, interpolation, slack, kappa;
  - `dispersion_tells_a_random_draw_from_a_clustered_set` (unit).
- **Unchanged answers.** At the own k unfiltered, the calibration across k answers exactly as the one of k = 10 alone
  on the real indexes: 1,000 / 1,000 test queries identical at each target on glove, LAION image and text
  (`check_lib.py`). Exact queries take the same path as before (psi infinite is routed before any calibration; e2e).

**Calibration cost** [measured, this machine, one thread, 1,000 example queries with their 1,000 true nearest]:

| query set | k = 10 alone: time, stored | across k: stored k, time, stored |
|---|---|---|
| glove | 72 s, 964 B | 7 (1 .. 1,000), 591 s (8.2 times), 2,485 B |
| LAION image | 37 s, 976 B | 8 (with the knee 160), 417 s (11 times), 2,700 B |
| LAION text | 197 s, 975 B | 8, 3,455 s (17.5 times), 2,713 B |

Most of the cost is the refinement and today's psi at k = 300 and 1,000, where every reader pass reads 10 to 30 times
more. The example queries need their 1,000 true nearest (an exact query each, or a supplied truth).

**What the library's reader delivers** [measured, library, the test queries, each target's dial as `one_price_dial`
gives it] (`out/check_lib_*.json`):
- **glove**: at every k from 1 to 1,000, 0.899 to 0.906 / 0.948 to 0.953 / 0.989 to 0.991. Rows touched are 0.28 to
  0.87 of today's stop at its k = 10 psi for k >= 10 (LAION image 0.25 to 0.80, text 0.29 to 0.71), where today's stop
  over-delivers. At k = 1 to 5, today's stop at that psi delivers only 0.78 to 0.87 for a target of 0.9.
  Under random-25 and random-1 at k = 10, and random-25 at k = 100: within 0.004 of every target. Under random-25 at
  k = 1: 0.886 at 0.9.
- **LAION text** (example queries of the served kind): at every k, 0.899 to 0.911 / 0.948 to 0.959 / 0.988 to 0.996.
  Under random-25 (k 1, 10, 100) and random-1: 0.897 to 0.910 / 0.948 to 0.955 / 0.988 to 0.991.
- **LAION image** (example queries are corpus rows, easier than held-out images): k >= 10, 0.888 to 0.898 / 0.940 to
  0.949 / 0.989 to 0.990, item 4's corpus-row gap. At k = 1 to 5 the gap widens: 0.852 to 0.887 / 0.923 to 0.943 /
  0.982 to 0.993, short of the bar at 0.9 and 0.95. Today's stop at its k = 10 psi delivers 0.773 at k = 1. Under
  random-25 and random-1 at k = 10 and 100: 0.895 to 0.896 / 0.945 to 0.948 / 0.989 to 0.990.
- **Clustered sets** (region-25, region-1, cap-1) all fall back ("visible set clustered") and get today's stop.

**Time** [measured, library; `lw.py time` extended with `--k` / `--vis` / `--truth`]. Today's stop (`ONE_PRICE_OFF`)
and the stop under the calibration across k were timed interleaved on one opened index, core 3, 5 passes kept (0 to 2
discarded, tolerance 20%), 300 queries a slot. Each arm is interpolated to the target recall on all 1,000 test
queries' counts, so today's stop is at its psi re-fitted for that k and set. The table gives time over today's
[per-pass range], then rows touched over today's (`out/timing.md`).

| query set | condition | 0.9 | 0.95 | 0.99 |
|---|---|---|---|---|
| glove | k = 1 | **0.76** [0.71, 0.91], 0.69 | **0.62** [0.51, 0.79], 0.57 | **0.47** [0.45, 0.51], 0.46 |
| glove | k = 50 (held out) | 1.00 [0.86, 1.12], 0.97 | **0.87** [0.75, 0.95], 0.87 | **0.83** [0.72, 0.94], 0.81 |
| glove | k = 100 | **0.94** [0.87, 1.00], 0.96 | **0.91** [0.87, 0.97], 0.89 | **0.83** [0.78, 0.91], 0.81 |
| glove | random-25, k = 10 | 1.02 [0.88, 1.13], 1.03 | **0.95** [0.76, 1.04], 0.90 | **0.88** [0.72, 0.99], 0.80 |
| glove | random-1, k = 10 | 1.13 [0.91, 1.41], 0.99 | 1.10 [0.90, 1.20], 0.95 | 1.10 [0.93, 1.28], 0.95 |
| LAION image | k = 1 (recall short, see above) | 0.85 [0.81, 0.92], 0.65 | 0.87 [0.74, 0.91], 0.69 | not bracketed |
| LAION image | k = 50 (held out) | **0.99** [0.91, 1.10], 0.94 | **0.92** [0.77, 0.97], 0.87 | **0.80** [0.73, 0.88], 0.69 |
| LAION image | k = 100 | **0.95** [0.87, 1.03], 0.95 | **0.94** [0.82, 0.98], 0.88 | **0.84** [0.67, 0.99], 0.71 |
| LAION image | random-25, k = 10 | **0.99** [0.93, 1.20], 0.89 | **0.93** [0.80, 1.07], 0.82 | **0.75** [0.69, 0.87], 0.62 |
| LAION image | random-1, k = 10 | 1.16 [0.92, 1.56], 0.44 | 1.21 [0.79, 1.37], 0.67 | 1.42 [1.23, 1.71], 0.81 |
| LAION text | k = 1 | **0.91** [0.71, 1.04], 0.83 | 1.00 [0.86, 1.16], 0.77 | **0.72** [0.70, 0.81], 0.55 |
| LAION text | k = 50 (held out) | **0.92** [0.70, 1.02], 0.75 | **0.91** [0.80, 1.13], 0.68 | **0.71** [0.67, 0.77], 0.49 |
| LAION text | k = 100 | **0.92** [0.81, 1.05], 0.76 | **0.87** [0.70, 1.04], 0.70 | **0.75** [0.65, 0.79], 0.53 |
| LAION text | random-25, k = 10 | **0.98** [0.90, 1.49], 0.88 | **0.93** [0.78, 1.21], 0.82 | **0.85** [0.79, 1.12], 0.75 |
| LAION text | random-1, k = 10 | 2.07 [1.84, 2.10], 0.78 | 1.84 [1.71, 1.94], 0.77 | 1.75 [1.58, 1.86], 0.82 |

- **Across k the stop is faster at every k timed**: 0.47 to 0.95 of today's time, with three cells at par (1.00 to
  1.02, per-pass ranges either side of 1). The win grows with the target and away from k = 10.
- **random-25 is at par to faster**: 0.75 to 1.02.
- **random-1 is slower, 1.10 to 2.07, though it touches fewer rows.** At k_eff ~1,000 the stop visits 5 to 14 times
  today's clusters, each holding about 10 visible rows. Today's stop reads such clusters straight into a batch,
  unpriced; the stop pays each cluster's fixed cost and prices it. The replay counted rows only and could not see
  this. **Hence a third routing condition** (`oneprice::VIS_ROWS_MIN` = 64 mean visible rows a cluster holding one,
  fallback "visible set sparse"). 25% sets hold 250 to 300 and pass; 1% sets hold about 10 and keep today's stop. In
  between is untested.
- **Exact modes** (`lw.py exact`, glove, the stop's calibration active against `ONE_PRICE_OFF`): knn10, thr10 and
  thr100 identical on 200 / 200 queries; time 1.007 / 0.995 / 0.991.
- The stop arm's grid was the dial at the own k (`#3:5.75`, `#1.75:4.5`, `#2.25:5`). At LAION image k = 1 the stop
  needs a dial above 4.5 for 0.99, outside the grid.

**Which conditions clear the bar** (delivered >= target - 0.01 at the calibrated dial, and time and rows <= today's at
its re-fitted psi):
- **Unfiltered, any k (curve):**
  - glove: all k timed.
  - LAION text: all k timed, k = 1 at 0.95 at par.
  - LAION image: k >= 10 (within the corpus-row gap). k = 1 to 5 deliver 0.85 to 0.89 for 0.9: faster than today at
    equal recall, but short of the target at its dial.
- **random-25 at k = 10:** every target on LAION image and text. glove at 0.95 and 0.99; at 0.9 it is at par (1.02).
- **Not routed:**
  - random-1: slower; "visible set sparse".
  - Clustered sets: "visible set clustered".
  - bottom-25-like sets: the guard sends them to today's stop.
  - top-25-like sets cannot be told from random ones. The stop meets their targets (today's stop at its unfiltered
    psi misses by up to 0.41), but at 1.02 to 1.6 times the rows of today's re-fitted psi on glove and text.

## What this does not cover

- One build seed; an idealised reader in the replays. The library numbers below are the built reader on the same
  indexes.
- The visible sets are synthetic. Real attribute filters are likely to be correlated with the space somewhere
  between the tilted sets and the regions. The threshold of 10 rests on the tilted sets (held to 108) and on cap-1
  (failed at 42). The guard's -0.5 rests on the per-query quarter sets.
- k_eff past 1,000 (sets under 1% at k = 10) falls back ("k out of range").
- yahoo was not run: it has no prep on this machine.
