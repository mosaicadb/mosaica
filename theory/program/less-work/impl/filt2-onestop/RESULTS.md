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
4. **The calibration across k now costs less than the k = 10 calibration did** ("Calibration cost"). As first built
   it took 7 to 17.5 times the k = 10 calibration (58 min on LAION text). The library's calibration now measures only
   the own k and the largest k and carries the refinement to the rest; it keeps the reader's default width line
   instead of searching today's psi. Across k it takes 43 s on glove, 34 s on LAION image and 129 s on LAION text,
   single-threaded (k = 10 alone, as before: 76, 51 and 222 s). Every held-out k stays within the bar, at 0.79 to
   0.96 of today's re-fitted rows. LAION image at k = 1 to 2 still misses, as it did before (0.0105 to 0.015 at the
   worst, against 0.027 to 0.048 for the full curve).
5. **Scope (the owner's ruling).** The reader uses a stored calibration when it is there and fits the query, and
   otherwise takes today's stop with a reason. Nothing is carried between queries. So directions 2 and 3, the live
   stop, the tuning across queries (D, D2), per-set calibration and filling the curve from served queries stay
   replay findings and were not built. Per-cluster visible-row statistics fix region-25 on glove but not on LAION.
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

(As first built. The library has since been cleaned up: see "Cleanup" below, which corrects this section.)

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

**Calibration cost, as first built** [measured, this machine, one thread, 1,000 example queries with their 1,000
true nearest; superseded by the section "Calibration cost" below, which brought the curve to 43 / 34 / 129 s]:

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

## Live stop (the owner's second phase): replayed, not built

**Question.** filt1's stage 2 and this study's per-query correction fitted the shift once. Does a stop that updates
as it reads, like today's, reach the clustered sets while keeping the one-price order and pricing?

**Answer.** Not cleanly. The in-query live stop (A, with B's local shift) meets region-25 at every target on LAION
image and text, at the plain k = 10 dial with no per-set fitting: 0.63 to 0.78 of today's rows, modelled time 0.67 to
0.93. But:
- it fails glove's region-25 at 0.9 / 0.95 (1.09 / 1.32 times the rows);
- it fails region-1 and cap-1 on all three query sets;
- it over-reads the random and tilted 25% sets 1.2 to 2.5 times (it needs the effective k there, and with it, it
  under-reads the regions);
- its live moments break top-25 (0.60 to 0.90), as stage 2's did.

The expected-miss budget (C) does not transfer from unfiltered queries. The across-query loop (D) as specified
cannot steer, because its signal is too rare. A variant of D that uses a deep read of sampled queries as its truth
(D2) does reach region-25 and the tilted sets, but it is direction 3 with cheaper truth and needs per-set state in
the reader. Nothing was built; "visible set clustered" stays.

**How** (`live.py`, `live_eval.py`, `dloop.py`, `live_sum.py`; `out/live.md`) [measured, replay: idealised reader as
above, 200 test queries a set at k = 10, dials fitted on 200 unfiltered training queries at k = 10 (and 40)].
- **Per query, one sequential run.** It reads the unread cluster of least live zeta next. After each read:
  - delta-hat and rho-hat are the visible rows' z moments so far: global, or local to each unread cluster from the 8
    read clusters of most similar centroid, shrunk to the global ones with 50 rows' weight (lead B);
  - tau-hat is re-solved with the read first-priced clusters' exact counts above t and the unread ones' shifted model
    terms, floored by the running k-th best (lead A);
  - zeta = (tau - mu - delta sigma) / (rho sigma).
- **One run gives every dial**, because the order does not depend on it:
  - the stop at gamma (A) is the first step whose least unread zeta exceeds gamma;
  - the expected-miss stop (C) is the first step where sum_unread n^vis Phi-bar((kth - mu - delta sigma) / (rho
    sigma)) <= B k.
- **Modelled time** counts 3.5 us a cluster, 0.03 us a row and the re-solves (40 bisection steps over the unread
  first-priced clusters, 0.02 us a term); today's counts 0.3 us a sigma instead of the re-solves.

Delivered (rows over today's at the set's psi / modelled time over today's) at 0.9 / 0.95 / 0.99; bold meets the bar.

| set | A, local shift, k = 10 dial: glove | LAION image | LAION text |
|---|---|---|---|
| unfiltered | 0.918 (1.00 / 1.08) / **0.957 (0.90 / 0.94)** / **0.992 (0.81 / 0.82)** | 0.888 (1.06 / 1.18) / 0.946 (1.17 / 1.27) / 0.990 (1.04 / 1.09) | **0.891 (0.69 / 0.82)** / 0.938 (0.53 / 0.59) / **0.993 (0.49 / 0.51)** |
| random-25 | 0.959 (2.20 / 2.47) / 0.987 (1.81 / 1.93) / 0.995 (1.33 / 1.37) | 0.936 (1.83 / 2.24) / 0.975 (1.96 / 2.26) / 0.991 (1.12 / 1.21) | 0.945 (1.36 / 1.81) / 0.971 (1.10 / 1.34) / 0.997 (0.95 / 1.02) |
| region-25 | 0.944 (1.09 / 1.17) / 0.974 (1.32 / 1.36) / **0.983 (0.68 / 0.69)** | **0.892 (0.78 / 0.91)** / **0.946 (0.78 / 0.87)** / **0.984 (0.63 / 0.67)** | **0.913 (0.75 / 0.93)** / **0.957 (0.64 / 0.74)** / **0.991 (0.64 / 0.69)** |
| region-1 | 0.968 (1.26 / 1.38) / 0.971 (1.13 / 1.28) / 0.973 (0.80 / 0.97) | 0.915 (1.04 / 1.21) / 0.977 (1.18 / 1.31) / 0.999 (1.27 / 1.37) | 0.966 (1.29 / 1.50) / 0.991 (1.24 / 1.41) / 1.000 (1.17 / 1.33) |
| cap-1 | 0.982 (2.24 / 2.56) / 0.983 (1.56 / 1.76) / 0.984 (0.98 / 1.05) | 0.925 (1.45 / 1.41) / 0.967 (1.60 / 1.60) / 0.987 (1.14 / 1.19) | 0.949 (2.09 / 2.22) / 0.974 (1.93 / 1.94) / 0.993 (1.61 / 1.59) |
| top-25 | 0.653 / 0.705 / 0.854 | 0.708 / 0.771 / 0.875 | 0.723 / 0.778 / 0.899 |
| bottom-25 | 1.000 at 43 to 73 times | 1.000 at 6 to 8 times | 1.000 at 7 times |
| tilt-1 (D 300) | 0.967 (2.38 / 2.65) / 0.985 (1.90 / 2.01) / 0.991 (1.24 / 1.26) | 0.947 (1.74 / 2.14) / 0.974 (1.72 / 2.01) / 0.991 (1.54 / 1.71) | 0.951 (1.52 / 2.00) / 0.976 (1.31 / 1.57) / 0.995 (0.99 / 1.07) |

- **A, live tau-hat.**
  - Unfiltered, the live stop reads more than the static one: glove 1.00 / 0.90 / 0.81 against the static 0.74 /
    0.70 / 0.60, image 1.04 to 1.17 against 0.54 to 0.72. Once the k-th best floors tau-hat, the live zeta grows
    more slowly than the static cut's, and the dial that meets the target on training reads further.
  - At the k = 40 dial (the quarter sets' effective k) random-25 and the tilted sets come near par (0.64 to 1.16).
    region-25 then misses (0.82 to 0.86 at 0.9), so no single dial serves both.
- **B, local shift.** It changes rows by -0.07 to +0.08 against the global shift. On image region-25 at 0.9 it is
  the difference between 0.884 and 0.892. region-25's visible rows shift smoothly, but not enough to matter in a
  few reads: the read clusters are few and near one another.
- **C, expected miss.** B fitted unfiltered at k = 10 (0.27 / 0.09 / 0.001 expected misses per k on glove)
  over-reads random-25 1.1 to 2.2 times. It misses region-1 (0.69 to 0.81 at 0.9) and cap-1 (0.67 to 0.76). It
  under-reads text at 0.99 even unfiltered (0.959). The budget does not carry across filters, so it saves no
  calibration either.
- **Live moments break top-25** (0.60 to 0.90; today's stop at its unfiltered psi 0.67 to 0.93, the same
  mechanism). Its visible rows give delta-hat ~ +1.3 and a small rho-hat, and the modelled tail is too thin. The
  static stop, which does not learn the shift, meets top-25. A live stop would need a guard on that side too.
- **The per-set bound** (the live rule's dial fitted on each set's own test queries) is 0.75 to 0.98 of today's rows
  on region-25 and 0.82 to 1.40 on region-1 and cap-1. The live order alone does not get the 1% correlated sets under
  today's stop, even with the right dial.

**D, gamma tuned across queries for a reused set.**
- **As specified** (every 20th query reads 4 more clusters; the true neighbours they add drive a step on gamma toward
  the rate the target gives unfiltered), the loop fails. Unfiltered, the gain rate at the target's gamma is
  0.0007 to 0.04 neighbours a query, so 1 query in 20 sees a gain only every few hundred queries at 0.95 / 0.99. gamma
  random-walks (to 7 to 52 on some sets: 15 times today's rows) or does not move. At 0.9 it does not find region-25's
  gamma (image 2.69 -> 2.59, against 3.05 needed: recall 0.84). Its extra reads are cheap (0.1 to 9% of a query's).
- **D2 (added).** A sampled query reads on to a deep reference dial (the curve's 0.99 gamma at k_eff + 1). Its proxy
  recall at any gamma is 1 - (true items the deeper read adds) / k, so each sampled query gives a whole recall curve
  instead of one rare event. The proxy is biased high by only 0.0004 to 0.0014 unfiltered, corrected for. Fitted on
  200 sampled queries a set (5 draws):

| set at 0.9 / 0.95 / 0.99: delivered [worst draw] (rows over today's) | glove | LAION image | LAION text |
|---|---|---|---|
| region-25 | **0.900 [0.893] (0.85)** / 0.953 (1.04) / **0.986 (0.82)** | **0.904 [0.888] (0.89)** / **0.942 (0.70)** / **0.985 (0.56)** | **0.902 (0.91)** / **0.949 (0.84)** / **0.989 (0.69)** |
| region-1 | 0.911 (1.21) / 0.952 (1.20) / 0.992 (1.08) | 0.911 (1.21) / 0.948 (1.02) / **0.987 (0.93)** | 0.894 (1.03) / **0.947 (0.99)** / **0.988 (0.97)** |
| cap-1 | 0.906 (1.18) / 0.949 (1.04) / **0.990 (0.97)** | 0.899 (1.24) / 0.947 (1.10) / **0.988 (0.89)** | 0.900 (1.24) / 0.947 (1.20) / 0.988 (1.11) |
| tilt-1 | 0.905 (1.12) / **0.950 (0.85)** / **0.991 (0.85)** | **0.903 (0.94)** / **0.954 (0.91)** / **0.990 (0.72)** | **0.898 (0.83)** / **0.948 (0.80)** / **0.989 (0.69)** |
| top-25 | 0.901 (1.05) / **0.951 (0.95)** / **0.989 (0.75)** | **0.908 (0.86)** / **0.951 (0.79)** / **0.991 (0.68)** | **0.902 (0.84)** / **0.949 (0.81)** / **0.988 (0.57)** |
| bottom-25 | 0.903 (2.40) / ... | 0.874 (2.48) / ... | 0.848 (33) / ... |

  - **Cost.** A sampled query reads 6 to 17 times today's rows at 0.9 and 1.1 to 2.6 times at 0.99. 200 of them cost
    about as much as 1,300 to 3,400 queries' reading at 0.9, the same order as direction 3's 200 exact queries (an
    exact query over a 25% set reads about 10 times today's rows).
  - With 50 sampled queries the worst draws miss by up to 0.04.
  - It reaches region-25, the tilted sets and top-25 within the bar but not region-1 / cap-1. Those are the static
    rule's own limit: its per-set bound is 0.88 to 2.11 there.
  - It is not built: it needs per-visible-set state carried across queries in the reader, a sampling policy and
    deep reads, which is not a clean change. It is the most promising lead for correlated 25% sets.

**What the live ideas mean for calibration cost.**
- C's budget does not transfer across filters or k, so it would not remove stored points.
- A needs a dial per k as the static stop does (its k = 10 and k = 40 dials differ by 0.3 to 0.5).
- D2's deep-read proxy is the one that bears on cost. Truth for any k can be taken from a deep read of queries at
  that k instead of exact queries and per-k refinement, so the curve could be filled in live, k by k, as queries at
  other k arrive. That is the cost phase's idea 7 with live tuning.

## Calibration cost (the owner's third phase)

The owner called the calibration across k's cost a blocker: about an hour on LAION text. The aim was within about
twice the k = 10 calibration, and a cheaper k = 10 calibration too. Under the owner's later ruling, every saving
had to happen inside the one calibration call; filling the curve lazily or from served queries (idea 7) was out.

**How measured** [measured, this machine, one thread unless marked]. The calibration records its time and reader
passes per phase (`Calibration::timing`, not stored). Each variant was calibrated on the 1,000 training queries
with their 1,000 true nearest supplied (`calprof.py`). It was then checked on the 1,000 test queries at the held-out k
2, 5, 20, 50, 200 and 500, at the ends 1 and 1,000, and at k = 10, each target at its dial (`costchk.py`). The bar's
rows are today's stop at its psi re-fitted on the test queries at that k (from `today2.py`'s sweep of the library's
reader). The table is `out/cost.md` (`costsum.py`). Times vary by about 10% between identical runs on this shared
machine; reader passes do not.

**Where the time goes** (the curve as first built, "base"):

| | glove | LAION image | LAION text |
|---|---:|---:|---:|
| k = 10 (the calibration of one k), s | 76 | 51 | 222 |
| of which the 0.99 target (width search + refinement), s | 45 | 28 | 174 |
| reader passes at k = 10 (width 29 to 34, refinement 21 to 24) | 50 | 56 | 56 |
| seconds a pass at 0.99 (width search) | 3.3 | 1.4 | 9.6 |
| the other 7 or 8 stored k, s | 615 | 430 | 2,783 |
| of which k = 1 at 0.99, s | 35 | 38 | 898 |
| truth by exact query, 1,000 queries at k = 10 / 1,000 (when not supplied), s | 18 / 43 | 16 / 35 | 36 / 65 |

The rows and the idealised gammas take a few seconds; the rest is reader passes over all 1,000 queries. Each target
costs a width search for today's psi (0.5 steps up from the previous target's psi, then 5 bisections: 8 to 17
passes) and a refinement of gamma (0.125 steps, then 5 bisections: usually 7 passes). The last target dominates
because each pass there reads the most.

**Why LAION text's k = 10 takes 222 s and image's 51 s.** Both make the same number of passes (56). A text pass at
0.99 takes 9.6 s against 1.4 s for image: text queries need 3.4 times the rows at 0.99 (152,515 a query against
44,675), at a wider psi. Text's curve was then dominated by k = 1 at 0.99: a width search to psi 11 (335 s) and a
refinement that climbed 24 steps, from gamma 5.1 to 7.35 (563 s).

**The variants** [measured; held-out k = 2, 5, 20, 50, 200, 500; "today re-fit." = rows against today's stop at its
psi re-fitted for that k; the bar is a miss of at most 0.01 and a ratio of at most 1]:

| query set | variant | time s | passes | stored B | worst miss, held-out | rows / today re-fit., held-out max | ends 1, 1,000: worst miss; rows / today re-fit. | k = 10: worst miss; rows / today re-fit. |
|---|---|---:|---:|---:|---|---:|---|---|
| glove | base (as first built) | 691 | 341 | 2,490 | 0.0025 | 0.963 | 0.008; 1.056 | -0.0002; 0.745 |
| | warm start, 3 bisections | 516 | 211 | 2,722 | 0.0035 | 0.956 | 0.008; 1.051 | |
| | + 200 queries at k >= 100 | 246 | 183 | 2,720 | 0.0035 | 0.955 | 0.008; 1.047 | |
| | carry + line | 79 | 50 | 2,674 | 0.0028 | 0.963 | 0.008; 1.056 | |
| | refined at the largest k ("high") + line + 200 | 84 | 59 | 2,669 | 0.0026 | 0.963 | 0.008; 1.056 | |
| | **library: high + line + 200, default width** | **43** | **24** | **2,697** | **0.0025** | **0.959** | **0.008; 1.047** | **-0.0002; 0.745** |
| LAION image | base | 480 | 445 | 2,692 | 0.0270 | 0.915 | 0.048; 0.981 | 0.0117; 0.689 |
| | warm start, 3 bisections | 298 | 253 | 2,993 | 0.0270 | 0.912 | 0.048; 0.978 | |
| | carry + line | 51 | 56 | 2,909 | 0.0105 | **1.010** | 0.014; **1.160** | |
| | refined at both ends + line | 135 | 90 | 2,910 | 0.0170 | 0.914 | 0.026; 0.957 | |
| | high + line + 200 | 53 | 65 | 2,906 | 0.0105 | 0.911 | 0.014; 0.952 | |
| | **library** | **34** | **36** | **2,952** | **0.0105** | **0.931** | **0.015; 0.952** | **0.0114; 0.732** |
| LAION text | base | 3,005 | 460 | 2,709 | 0.0028 | **1.060** | 0.001; **1.460** | 0.0010; 0.734 |
| | carry + line | 238 | 56 | 2,930 | 0.0004 | 0.819 | -0.001; 0.872 | |
| | refined at both ends + line | 1,087 | 115 | 2,933 | 0.0020 | **1.381** | 0.001; **1.460** | |
| | high + line + 200 | 272 | 77 | 2,931 | 0.0020 | 0.799 | 0.001; 0.848 | |
| | **library** | **129** | **43** | **2,949** | **0.0025** | **0.794** | **0.0015; 0.841** | **0.0001; 0.740** |

Every row of every variant is in `out/cost.md`, with rows against the base curve and against today's stop at the
base curve's width as well.

What each idea gave:
1. **One pass for all k.** The rows, sigmas and idealised gammas were already shared across k, and they cost
   seconds. The cost is reader passes at each k, which a shared pass cannot replace.
2. **Skip the refinement away from the own k** (carry the own k's refined − idealised gamma). This is the big
   saving. Carried unchanged it over-reads LAION image at k >= 200: its own refinement at 0.99, 0.39, is 0.08 at
   k = 1,000 (1.01 of today's re-fitted rows held out, 1.16 at k = 1,000). Refining at k = 1 as well cost LAION text
   563 s again and over-fitted it: gamma 7.35 at k = 1, 1.46 times today's rows on the test queries, the same as the
   base curve's own overshoot there. Kept: refine at the largest k only, on 200 queries; interpolate in ln k between
   the own k and it; carry the own k's refinement below.
3. **Width without measuring today's psi.** At the other k, the width read off the own k's line changes nothing that
   matters: on glove the rows are identical and recall moves by 0.001. On LAION text at small k the line is wider
   than today's psi, and the stop then needs a lower gamma (k = 1 at 0.99: 0.41 of today's rows instead of 1.46). At
   the own k, keeping the reader's default line (2 gamma − 1.6) and letting the refinement raise gamma saves the
   whole width search, about half of the k = 10 calibration. It reads 0 to 16% more rows at k = 10 (worst: image at
   0.99), still 0.73 to 0.75 of today's.
4. **Fewer example queries at large k.** 200 queries at k >= 100 kept every check (glove 0.955 / image 0.865 of
   today's re-fitted rows, misses unchanged). In the library only the largest k's refinement runs on 200. A query's
   recall@1,000 is a mean over 1,000 items, so 200 queries pin the mean recall to about +-0.001.
5. **Cheaper truth** was not built. An exact query per example query costs 35 to 65 s at k = 1,000 when the caller
   supplies no truth (18 to 36 s at k = 10). Next to the library's 34 to 129 s that matters: a batched brute force
   (one matrix product) is the next saving if it is wanted.
6. **Fewer stored k.** Once the other k are carried they cost about 0.1 s each, so dropping k saves nothing. The
   stored size grew from 2.5 to 2.7 KB to 2.7 to 2.95 KB (more digits in the carried gammas).
7. **Staged or lazy filling** is out under the owner's ruling (state between queries).
8. **Threads.** The reader passes run on a thread pool when asked (`threads`). With 3 threads the library's
   calibration takes 45 s on LAION text and 16 s on image instead of 129 and 34, and gives the same calibration. Not
   counted in the numbers above.

Also tried and dropped: **warm starts** (each search starting at a guess). On glove they made the own k slower (91
against 76 s): the guess from the default line sat above the answer, and passes above it are the expensive ones.
**Three bisection steps instead of five** cut the own k's passes by 25% (text 216 → 162 s within "high") but read 1
to 3% more rows. It is a small saving for a coarser calibration, so it was not kept.

**The library** (commit after 9494114). `calibrate_curve` now takes `CalOpts::default()`: the own k at the reader's
default width, the largest k refined on 200 queries, the rest carried. `calibrate_curve_with(..., &CalOpts::full())`
is the curve as first built. In the bindings, `calibrate_one_price` gains `measure_every_k` (the full curve) and
`threads`, and `fit_width` now defaults to false. That makes k = 10 alone 41 s on glove (was 76), 25 s on image
(51) and 75 s on text (222). With `fit_width=True` the own k is searched and fitted as before. The calibration
across k then costs 1.05 to 1.7 times the k = 10 calibration with the same settings: 43 / 41, 34 / 25 and 129 / 75 s.
The library's calibration reproduces the variant measured above exactly. The miss and rows of every check are the
same, which confirms that the simplified code is that variant.
- **Tests**: `the_cheaper_curve_measures_the_own_and_the_largest_k` (e2e). Its own k equals a calibration of one k
  without a fitted width. It makes no reader pass below the own k and refines at the largest. It makes under half
  the passes of the full curve at the other k. On its queries it delivers each target at the own and the largest k,
  and within 0.01 at the carried k. `the_one_price_curve_delivers_at_each_k` now runs `CalOpts::full()`. `cargo test
  --release`: 150 + 4 passed (was 149 + 4).
- **Unchanged**: the reader. A stored calibration answers as before; only how a new one is made changed. A curve's
  own k now equals the calibration of one k made with the same `fit_width`.
- **Caveat**: LAION image at k = 1 to 2 misses by up to 0.015 (k = 1, 0.9), better than the full curve's 0.048 but
  still past the bar. The cause is as before: its example queries are corpus rows.

**Live-stop implications** (from the live phase): none were built. Under the ruling, the cost reduction had to stay
inside the up-front call. The carried refinement does what D2's deep reads would have done (fill the other k
cheaply), without state between queries.

## Cleanup

The owner's settled design, as the library now has it (corrects "Library" above):
- **No `K_SLACK`.** A k, or an effective k under a visible set, outside the stored range takes today's stop ("k out
  of range"); nothing past the last stored k is read off the curve.
- **No "other k", and the own k is not special.** A calibration of a single k (a curve of fewer than two stored k, or
  a file without its k) is never used: fallback "no k range", and a warning when it is loaded. Every k in range,
  the calibration's own included, reads by `Calibration::op_at` through the one reader `Adaptive::knn_oneprice`,
  its first-priced clusters always grown to 2 kappa k rows; the calibration refines the own k on that same path. At
  the own k answers can therefore differ slightly from the old single-k stop (owner's decision D1).
- **`CalOpts` is gone** (and `calibrate_curve_with`, `measure_every_k`, `fit_width`, `Calibration::timing`). The one
  public `Adaptive::calibrate(..., ks, ..., threads)` is the cheaper curve described under "Calibration cost": the
  default width line at the own k, refined at the own and the largest k (the latter on 200 queries), carried to the
  rest.
- Fallback reasons: "switched off", "no calibration" (with or without a visible set; was also "visible set"),
  "empty calibration", "too few queries", "no k range" (was also "no k stored"), "visible set clustered", "visible set
  sparse", "k out of range", "visible rows skewed".
- `AdaptiveInfo::batch` and `Index.stream_spreads` (study read-outs) are gone.

Research scripts that no longer run against the cleaned-up bindings (not fixed): `filt2-onestop/calprof.py`
(`fit_width`, `measure_every_k`, the `timing` key), `item4-onestop/calib.py` (`fit_width`),
`filt1-onestop/export_f.py` and `filt2-onestop/check_part.py` (`stream_spreads`), `filt1-onestop/today_f.py` and
`filt2-onestop/today2.py` (`explain_approx`'s "batch"). Already not running before the cleanup, since calibrations are
always across k (truth must reach the largest stored k): `filt1-onestop/calib_f.py`, `filt2-onestop/calib2.py`,
`item4-onestop/mincount.py`, `item7-patches/calib7.py` with their k = 10 truth.

## What this does not cover

- One build seed; an idealised reader in the replays. The library numbers below are the built reader on the same
  indexes.
- The visible sets are synthetic. Real attribute filters are likely to be correlated with the space somewhere
  between the tilted sets and the regions. The threshold of 10 rests on the tilted sets (held to 108) and on cap-1
  (failed at 42). The guard's -0.5 rests on the per-query quarter sets.
- k_eff past 1,000 (sets under 1% at k = 10) falls back ("k out of range").
- yahoo was not run: it has no prep on this machine.
