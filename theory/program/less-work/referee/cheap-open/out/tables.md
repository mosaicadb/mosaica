**Table R1. Soundness of the table sums: worst |computed − ideal| / bound over every row (≤ 1 is sound).**

| query set | pairs; rows × levels checked | today, integer step | proposal, integer step (C2, C4) | as listed in §4.3 (centre part from the stored tables, no \|α\|·err_m) | pairs with a row outside, as listed | today, per-part steps (all levels) | proposal, per-part steps |
|---|---|---|---|---|---|---|---|
| LAION, OOD (text prompts) | 18,000; 122,334,618 | 0.42 | 0.47 | 1.31 | 9 | 0.68 | 0.72 |
| LAION, image queries (held out) | 18,000; 131,778,858 | 0.42 | 0.55 | 0.81 | 0 | 0.66 | 0.72 |
| glove, item queries (held out) | 18,000; 180,088,080 | 0.42 | 0.50 | 0.85 | 0 | 0.83 | 0.90 |
| LAION, corpus rows as queries | 1,836; 12,440,322 | 0.36 | 0.46 | 0.79 | 0 | 0.60 | 0.67 |
| glove, corpus rows as queries | 1,848; 16,997,612 | 0.38 | 0.47 | 0.68 | 0 | 0.82 | 0.90 |
| LAION, a centre's direction | 1,804; 12,507,018 | 0.44 | 0.54 | 0.65 | 0 | 0.61 | 0.74 |
| glove, a centre's direction | 1,801; 16,864,052 | 0.44 | 0.50 | 0.71 | 0 | 0.82 | 0.90 |
| LAION, constructed (det. coordinates projected out) | 1,834; 10,798,614 | 0.33 | 0.83 | 18,152.75 | 936 | 0.69 | 0.85 |
| glove, constructed | 2,016; 17,531,636 | 0.41 | 0.51 | 1,355.47 | 50 | 0.85 | 0.89 |

**Table R2. The proposal's integer rule (the library's `int_thresholds` and `rtab` on the group's Θ and ϖ̂) against the real certificate.**

| query set | decisions in | decisions out | not implied (in / out) | decisions within 10⁻³·hh of the certificate's edge |
|---|---|---|---|---|
| LAION, OOD (text prompts) | 607,604,010 | 676,734,919 | 0 / 0 | 5,367,048 |
| LAION, image queries (held out) | 661,566,105 | 774,068,162 | 0 / 0 | 3,357,965 |
| glove, item queries (held out) | 1,376,147,371 | 1,635,205,502 | 0 / 0 | 4,540,345 |
| LAION, corpus rows as queries | 62,744,380 | 72,103,903 | 0 / 0 | 329,877 |
| glove, corpus rows as queries | 134,021,735 | 152,580,280 | 0 / 0 | 438,922 |
| LAION, a centre's direction | 71,595,321 | 85,737,746 | 0 / 0 | 155,164 |
| glove, a centre's direction | 156,271,507 | 171,709,036 | 0 / 0 | 222,817 |
| LAION, constructed (det. coordinates projected out) | 32,225,590 | 34,658,900 | 0 / 0 | 438,898 |
| glove, constructed | 134,168,190 | 153,479,036 | 0 / 0 | 497,869 |

**Table R3. Steps and table-error bounds, proposal over today (per (query, cluster) pair).**

| query set | α: median (range) | integer step σᵍ/σ: median, p99, max | δᵍ/δ at each det level: median (max) | block bound eᵍ_j/e_j at the last level: median (max) over blocks | largest Σ of largest entries (limit 2,080,768) |
|---|---|---|---|---|---|
| LAION, OOD (text prompts) | 0.20 (-0.09 to 0.76) | 1.23, 2.32, 4.27 | 0.68 (1.00); 0.85 (1.42) | 0.92 (1.000) | 1,962,393 |
| LAION, image queries (held out) | 0.62 (-0.06 to 1.37) | 1.87, 4.76, 10.61 | 0.87 (1.00); 1.13 (1.67) | 0.78 (0.999) | 1,298,841 |
| glove, item queries (held out) | 0.63 (-0.31 to 1.72) | 1.36, 2.78, 7.26 | 0.74 (1.00); 0.90 (1.55) | 0.81 (1.000) | 2,076,617 |
| LAION, corpus rows as queries | 0.66 (-0.02 to 1.38) | 1.81, 5.45, 8.51 | 0.85 (1.00); 1.07 (1.62) | 0.78 (0.999) | 1,575,756 |
| glove, corpus rows as queries | 0.64 (-0.18 to 1.67) | 1.28, 2.81, 4.16 | 0.74 (1.00); 0.90 (1.36) | 0.82 (0.999) | 2,024,384 |
| LAION, a centre's direction | 0.76 (0.10 to 1.72) | 2.20, 17384.80, 66,280.55 | 0.92 (1.00); 1.19 (1.86) | 0.71 (0.977) | 826,739 |
| glove, a centre's direction | 1.02 (-0.36 to 2.25) | 1.68, 16238.42, 63,992.98 | 0.85 (1.00); 1.03 (1.78) | 0.78 (0.999) | 1,805,906 |
| LAION, constructed (det. coordinates projected out) | 0.22 (-0.04 to 1.41) | 0.34, 1.71, 2.28 | 0.16 (1.00); 0.22 (1.17) | 0.90 (0.999) | 2,076,623 |
| glove, constructed | 0.42 (-0.57 to 1.29) | 1.03, 2.43, 4.26 | 0.75 (1.00); 0.85 (1.36) | 0.87 (1.000) | 2,076,620 |

**Table R4. A row's half-width, proposal / today − 1, in per cent, over the rows entering each level in today's exact cascade: mean (largest row). First line of each set: a scalar per part; second: one scalar a row and level.**

| query set | form | level 0 | level 1 | level 2 | level 3 | level 4 | level 5 |
|---|---|---|---|---|---|---|---|
| LAION, OOD (text prompts) | per part | -0.0014 (-0.000) | -0.0013 (+0.003) | -0.0020 (+0.004) | -0.0057 (+0.009) | -0.0160 (+0.019) | -0.0608 (+0.045) |
| | one scalar | -0.0014 (-0.000) | -0.0013 (+0.003) | -0.0006 (+0.070) | +0.0164 (+0.620) | +0.0007 (+0.353) | +0.0083 (+1.783) |
| LAION, image queries (held out) | per part | -0.0017 (-0.000) | +0.0028 (+0.029) | +0.0026 (+0.038) | +0.0029 (+0.097) | -0.0014 (+0.200) | -0.0085 (+0.503) |
| | one scalar | -0.0017 (-0.000) | +0.0028 (+0.029) | +0.0079 (+0.366) | +0.0818 (+2.989) | +0.0705 (+2.425) | +0.3571 (+7.732) |
| glove, item queries (held out) | per part | -0.0033 (-0.000) | -0.0031 (+0.099) | -0.0107 (+0.234) | -0.0441 (+0.902) | – | – |
| | one scalar | -0.0033 (-0.000) | -0.0031 (+0.099) | +0.0305 (+2.850) | +0.0646 (+4.947) | – | – |
| LAION, corpus rows as queries | per part | -0.0020 (-0.000) | +0.0025 (+0.022) | +0.0020 (+0.029) | +0.0011 (+0.072) | -0.0073 (+0.147) | -0.0249 (+0.389) |
| | one scalar | -0.0020 (-0.000) | +0.0025 (+0.022) | +0.0086 (+0.287) | +0.1048 (+2.482) | +0.0759 (+1.554) | +0.3719 (+5.104) |
| glove, corpus rows as queries | per part | -0.0034 (-0.000) | -0.0038 (+0.046) | -0.0130 (+0.166) | -0.0557 (+0.513) | – | – |
| | one scalar | -0.0034 (-0.000) | -0.0038 (+0.046) | +0.0360 (+1.929) | +0.0676 (+4.303) | – | – |
| LAION, a centre's direction | per part | -0.0043 (-0.000) | +0.0233 (+8.324) | +0.0401 (+15.860) | +0.1401 (+25.693) | +1.7979 (+32.164) | +7.8245 (+41.788) |
| | one scalar | -0.0043 (-0.000) | +0.0233 (+8.324) | +0.1161 (+106.817) | +1.9453 (+605.799) | +9.7327 (+204.663) | +53.7469 (+511.317) |
| glove, a centre's direction | per part | -0.0074 (-0.000) | +0.0090 (+15.569) | +0.1047 (+41.557) | +2.1462 (+47.844) | – | – |
| | one scalar | -0.0074 (-0.000) | +0.0090 (+15.569) | +1.0841 (+296.461) | +13.3865 (+395.532) | – | – |
| LAION, constructed (det. coordinates projected out) | per part | -0.0034 (-0.000) | -0.0056 (+0.001) | -0.0078 (+0.001) | -0.0185 (+0.002) | -0.0510 (+0.003) | -0.1527 (+0.004) |
| | one scalar | -0.0034 (-0.000) | -0.0056 (+0.001) | -0.0059 (+0.189) | +0.0148 (+1.676) | -0.0298 (+0.783) | -0.0565 (+2.986) |
| glove, constructed | per part | -0.0031 (-0.000) | -0.0053 (+0.030) | -0.0172 (+0.070) | -0.0713 (+0.242) | – | – |
| | one scalar | -0.0031 (-0.000) | -0.0053 (+0.030) | +0.0155 (+1.058) | +0.0026 (+2.531) | – | – |

**Table R5. Shares of today's half-width (mean over the rows entering each level, exact cascade): the table-error term, and at randomised levels the κ-rounding term, today → one-scalar proposal.**

| query set | level 0 | level 1 | level 2 | level 3 | level 4 | level 5 |
|---|---|---|---|---|---|---|
| LAION, OOD (text prompts) | table 3.9e-05 → 2.6e-05 | table 7.4e-05 → 6.1e-05 | table 2.2e-05 → 1.9e-05; κ 9.7e-05 → 1.1e-04 | table 1.3e-04 → 1.2e-04; κ 2.7e-03 → 2.9e-03 | table 4.2e-04 → 3.7e-04; κ 1.2e-03 → 1.4e-03 | table 1.3e-03 → 1.1e-03; κ 5.6e-03 → 6.3e-03 |
| LAION, image queries (held out) | table 1.1e-04 → 9.7e-05 | table 2.0e-04 → 2.2e-04 | table 3.6e-05 → 2.6e-05; κ 1.1e-04 → 1.7e-04 | table 2.0e-04 → 1.5e-04; κ 2.7e-03 → 3.5e-03 | table 6.2e-04 → 4.6e-04; κ 1.9e-03 → 2.6e-03 | table 2.2e-03 → 1.6e-03; κ 1.1e-02 → 1.5e-02 |
| glove, item queries (held out) | table 1.2e-04 → 9.1e-05 | table 3.3e-04 → 3.0e-04 | table 1.5e-04 → 1.1e-04; κ 1.1e-03 → 1.5e-03 | table 7.5e-04 → 5.8e-04; κ 2.3e-03 → 3.4e-03 | – | – |
| LAION, corpus rows as queries | table 1.1e-04 → 9.3e-05 | table 1.9e-04 → 2.2e-04 | table 3.7e-05 → 2.6e-05; κ 1.2e-04 → 1.8e-04 | table 2.1e-04 → 1.5e-04; κ 2.7e-03 → 3.8e-03 | table 6.3e-04 → 4.6e-04; κ 1.8e-03 → 2.6e-03 | table 2.2e-03 → 1.6e-03; κ 1.0e-02 → 1.4e-02 |
| glove, corpus rows as queries | table 1.2e-04 → 8.8e-05 | table 3.4e-04 → 3.1e-04 | table 1.6e-04 → 1.2e-04; κ 1.1e-03 → 1.6e-03 | table 7.9e-04 → 5.9e-04; κ 2.3e-03 → 3.5e-03 | – | – |
| LAION, a centre's direction | table 3.6e-04 → 3.1e-04 | table 5.9e-04 → 8.1e-04 | table 1.2e-04 → 8.9e-05; κ 1.4e-04 → 9.0e-04 | table 7.8e-04 → 6.1e-04; κ 2.7e-03 → 2.1e-02 | table 9.8e-03 → 8.1e-03; κ 2.0e-03 → 8.1e-02 | table 5.0e-02 → 4.1e-02; κ 7.1e-03 → 4.7e-01 |
| glove, a centre's direction | table 3.1e-04 → 2.4e-04 | table 7.9e-04 → 8.7e-04 | table 6.7e-04 → 5.5e-04; κ 1.1e-03 → 1.1e-02 | table 1.1e-02 → 9.5e-03; κ 3.0e-03 → 1.2e-01 | – | – |
| LAION, constructed (det. coordinates projected out) | table 3.9e-05 → 4.5e-06 | table 6.7e-05 → 1.0e-05 | table 1.9e-05 → 1.5e-05; κ 9.1e-05 → 1.1e-04 | table 1.2e-04 → 9.7e-05; κ 2.6e-03 → 3.0e-03 | table 3.8e-04 → 3.2e-04; κ 1.1e-03 → 1.3e-03 | table 1.1e-03 → 9.2e-04; κ 4.4e-03 → 5.3e-03 |
| glove, constructed | table 1.1e-04 → 7.5e-05 | table 3.0e-04 → 2.5e-04 | table 1.4e-04 → 1.1e-04; κ 1.2e-03 → 1.5e-03 | table 6.8e-04 → 5.4e-04; κ 2.2e-03 → 3.0e-03 | – | – |

**Table R6. Rows entering the levels, summed over the pairs, in cascades simulated at the true k-th best score: today's count, then the ratio to it of the per-part form and of the one-scalar form. 'Levels' gives the range of the ratio over the levels after the first; 'vectors' the rows left for their stored vectors. Exact cascade (certified widths) and approximate cascade (level width at ψ = 4.5, randomised dial min(1, ψ/c_ℓ)).**

| query set | candidates | exact: rows entering the last level today | exact, levels: per part; one scalar | exact, vectors: today; per part; one scalar | approx., levels: per part; one scalar | approx., vectors: today; per part; one scalar |
|---|---|---|---|---|---|---|
| LAION, OOD (text prompts) | 20,194,712 | 233,260 | 0.9994 to 1.0000; 1.0000 to 1.0005 | 32,341; 0.9993; 1.0004 | 0.9994 to 0.9998; 0.9997 to 1.0003 | 16,774; 0.9995; 1.0001 |
| LAION, image queries (held out) | 20,906,619 | 43,036 | 1.0000 to 1.0001; 1.0000 to 1.0027 | 12,322; 0.9995; 1.0036 | 0.9997 to 1.0003; 0.9997 to 1.0020 | 8,015; 0.9998; 1.0044 |
| glove, item queries (held out) | 44,807,772 | 250,316 | 0.9997 to 0.9999; 0.9999 to 1.0012 | 15,047; 0.9995; 1.0011 | 0.9997 to 0.9998; 0.9997 to 1.0007 | 10,139; 0.9991; 1.0006 |
| LAION, corpus rows as queries | 1,921,474 | 10,085 | 1.0000 to 1.0002; 1.0000 to 1.0029 | 2,889; 0.9990; 1.0024 | 0.9997 to 1.0004; 0.9997 to 1.0026 | 1,934; 1.0000; 1.0021 |
| glove, corpus rows as queries | 4,224,733 | 37,142 | 0.9997 to 0.9999; 0.9999 to 1.0015 | 2,710; 0.9996; 1.0015 | 0.9995 to 0.9998; 0.9995 to 1.0008 | 1,864; 0.9989; 1.0011 |
| LAION, a centre's direction | 146,899 | 1,076 | 1.0000 to 1.0006; 1.0000 to 1.0046 | 535; 1.0150; 1.0299 | 0.9999 to 1.0010; 0.9999 to 1.0051 | 467; 1.0021; 1.0086 |
| glove, a centre's direction | 483,990 | 2,553 | 0.9992 to 1.0002; 0.9998 to 1.0051 | 648; 1.0031; 1.0139 | 0.9997 to 1.0022; 0.9997 to 1.0066 | 537; 1.0037; 1.0093 |
| LAION, constructed (det. coordinates projected out) | 1,799,202 | 305,358 | 0.9985 to 1.0000; 0.9990 to 1.0001 | 31,682; 0.9958; 0.9990 | 0.9984 to 0.9997; 0.9991 to 0.9999 | 11,008; 0.9977; 1.0003 |
| glove, constructed | 4,372,307 | 53,434 | 0.9997 to 1.0000; 0.9998 to 1.0005 | 3,192; 0.9997; 1.0000 | 0.9994 to 0.9997; 0.9996 to 0.9999 | 2,070; 0.9986; 1.0000 |
