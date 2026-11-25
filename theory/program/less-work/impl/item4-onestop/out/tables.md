### item4-glove-pc2000-s0: rows at equal mean recall on test (kappa and psi chosen on training queries)

| queries | recall | fixed rows (exact / lib) | cut/fixed exact | cut/fixed lib | lib cut / exact fixed | mu-only lib / fixed lib | cut exact / gate baseline (normal order) | saving ratio (own baselines) | saving ratio (exact fixed baseline) | gate (published) |
|---|---|---|---|---|---|---|---|---|---|---|
| glove item | 0.900 | 52,802 / 53,538 | 0.713 | 0.711 | 0.721 | 0.760 | 0.727 | 1.008 | 0.973 | 0.710 |
| glove item | 0.950 | 112,599 / 117,463 | 0.643 | 0.624 | 0.651 | 0.682 | 0.647 | 1.055 | 0.979 | 0.640 |
| glove item | 0.990 | 350,386 / 364,839 | 0.586 | 0.587 | 0.611 | 0.619 | 0.604 | 0.997 | 0.939 | 0.590 |

### item4-glove-pc2000-s0: one-price cut over the same arm's fixed count, by where mu and sigma come from

| queries | recall | exact | libmu_exsd | exmu_libsd | lib |
|---|---|---|---|---|---|
| glove item | 0.900 | 0.713 | 0.707 | 0.715 | 0.711 |
| glove item | 0.950 | 0.643 | 0.639 | 0.616 | 0.624 |
| glove item | 0.990 | 0.586 | 0.588 | 0.590 | 0.587 |

### item4-glove-pc2000-s0: library arm, tau-hat summed over the top M clusters by mu + 4 sigma only (calibrated the same way), rows over the full tau-hat's

| queries | recall | top32 / full | top64 / full |
|---|---|---|---|
| glove item | 0.900 | 1.019 | 0.997 |
| glove item | 0.950 | 0.979 | 0.983 |
| glove item | 0.990 | 0.962 | 0.983 |

### item4-glove-pc2000-s0: gamma (and kappa) chosen on training queries, carried to test

| queries | arm | recall | param | delivered | rows | clusters | rows over own fixed at target |
|---|---|---|---|---|---|---|---|
| glove item | exact | 0.900 | 1.000 | 0.906 | 40014.609 | 17.959 | 0.758 |
| glove item | exact | 0.950 | 4.000 | 0.952 | 74893.346 | 34.284 | 0.665 |
| glove item | exact | 0.990 | 16.000 | 0.990 | 211083.789 | 100.198 | 0.602 |
| glove item | lib | 0.900 | 4.000 | 0.906 | 40224.875 | 17.871 | 0.751 |
| glove item | lib | 0.950 | 4.000 | 0.952 | 74817.822 | 34.203 | 0.637 |
| glove item | lib | 0.990 | 4.000 | 0.990 | 212162.461 | 101.637 | 0.582 |

### item4-glove-pcby-n-s0: rows at equal mean recall on test (kappa and psi chosen on training queries)

| queries | recall | fixed rows (exact / lib) | cut/fixed exact | cut/fixed lib | lib cut / exact fixed | mu-only lib / fixed lib | cut exact / gate baseline (normal order) | saving ratio (own baselines) | saving ratio (exact fixed baseline) | gate (published) |
|---|---|---|---|---|---|---|---|---|---|---|
| glove item | 0.900 | 42,354 / 43,135 | 0.688 | 0.709 | 0.723 | 0.728 | 0.695 | 0.932 | 0.890 | 0.710 |
| glove item | 0.950 | 96,552 / 99,029 | 0.618 | 0.608 | 0.624 | 0.676 | 0.623 | 1.026 | 0.985 | 0.640 |
| glove item | 0.990 | 296,878 / 305,402 | 0.545 | 0.565 | 0.581 | 0.596 | 0.551 | 0.956 | 0.920 | 0.590 |

### item4-glove-pcby-n-s0: one-price cut over the same arm's fixed count, by where mu and sigma come from

| queries | recall | exact | libmu_exsd | exmu_libsd | lib |
|---|---|---|---|---|---|
| glove item | 0.900 | 0.688 | 0.685 | 0.712 | 0.709 |
| glove item | 0.950 | 0.618 | 0.619 | 0.608 | 0.608 |
| glove item | 0.990 | 0.545 | 0.552 | 0.563 | 0.565 |

### item4-glove-pcby-n-s0: library arm, tau-hat summed over the top M clusters by mu + 4 sigma only (calibrated the same way), rows over the full tau-hat's

| queries | recall | top32 / full | top64 / full |
|---|---|---|---|
| glove item | 0.900 | 0.995 | 0.995 |
| glove item | 0.950 | 1.032 | 1.014 |
| glove item | 0.990 | 0.944 | 0.982 |

### item4-glove-pcby-n-s0: gamma (and kappa) chosen on training queries, carried to test

| queries | arm | recall | param | delivered | rows | clusters | rows over own fixed at target |
|---|---|---|---|---|---|---|---|
| glove item | exact | 0.900 | 1.000 | 0.909 | 33126.832 | 27.100 | 0.782 |
| glove item | exact | 0.950 | 16.000 | 0.954 | 64662.154 | 52.971 | 0.670 |
| glove item | exact | 0.990 | 4.000 | 0.991 | 170550.845 | 150.970 | 0.574 |
| glove item | lib | 0.900 | 4.000 | 0.910 | 34249.337 | 27.568 | 0.794 |
| glove item | lib | 0.950 | 4.000 | 0.955 | 65572.232 | 55.007 | 0.662 |
| glove item | lib | 0.990 | 16.000 | 0.990 | 173564.527 | 151.059 | 0.568 |

### item4-laion-pc2000-s0: rows at equal mean recall on test (kappa and psi chosen on training queries)

| queries | recall | fixed rows (exact / lib) | cut/fixed exact | cut/fixed lib | lib cut / exact fixed | mu-only lib / fixed lib | cut exact / gate baseline (normal order) | saving ratio (own baselines) | saving ratio (exact fixed baseline) | gate (published) |
|---|---|---|---|---|---|---|---|---|---|---|
| laion image | 0.900 | 10,512 / 11,380 | 0.761 | 0.759 | 0.822 | 0.892 | 0.774 | 1.009 | 0.746 | 0.750 |
| laion image | 0.950 | 19,355 / 20,801 | 0.679 | 0.707 | 0.759 | 0.810 | 0.677 | 0.915 | 0.750 | 0.690 |
| laion image | 0.990 | 64,372 / 70,318 | 0.597 | 0.623 | 0.681 | 0.713 | 0.598 | 0.935 | 0.792 | 0.590 |
| laion text | 0.900 | 26,081 / 28,227 | 0.826 | 0.852 | 0.922 | 1.407 | 0.827 | 0.850 | 0.447 | 0.830 |
| laion text | 0.950 | 50,425 / 54,544 | 0.816 | 0.818 | 0.885 | 1.451 | 0.824 | 0.990 | 0.627 | 0.810 |
| laion text | 0.990 | 148,847 / 159,679 | 0.814 | 0.889 | 0.953 | 1.427 | 0.809 | 0.598 | 0.251 | 0.810 |

### item4-laion-pc2000-s0: one-price cut over the same arm's fixed count, by where mu and sigma come from

| queries | recall | exact | libmu_exsd | exmu_libsd | lib |
|---|---|---|---|---|---|
| laion image | 0.900 | 0.761 | 0.753 | 0.751 | 0.759 |
| laion image | 0.950 | 0.679 | 0.681 | 0.685 | 0.707 |
| laion image | 0.990 | 0.597 | 0.619 | 0.633 | 0.623 |
| laion text | 0.900 | 0.826 | 0.821 | 0.849 | 0.852 |
| laion text | 0.950 | 0.816 | 0.825 | 0.802 | 0.818 |
| laion text | 0.990 | 0.814 | 0.834 | 0.858 | 0.889 |

### item4-laion-pc2000-s0: library arm, tau-hat summed over the top M clusters by mu + 4 sigma only (calibrated the same way), rows over the full tau-hat's

| queries | recall | top32 / full | top64 / full |
|---|---|---|---|
| laion image | 0.900 | 0.987 | 0.994 |
| laion image | 0.950 | 0.981 | 0.992 |
| laion image | 0.990 | 0.989 | 0.996 |
| laion text | 0.900 | 1.013 | 0.998 |
| laion text | 0.950 | 1.014 | 1.003 |
| laion text | 0.990 | 1.013 | 0.999 |

### item4-laion-pc2000-s0: gamma (and kappa) chosen on training queries, carried to test

| queries | arm | recall | param | delivered | rows | clusters | rows over own fixed at target |
|---|---|---|---|---|---|---|---|
| laion image | exact | 0.900 | 16.000 | 0.893 | 7612.483 | 3.577 | 0.724 |
| laion image | exact | 0.950 | 16.000 | 0.952 | 13371.386 | 6.330 | 0.691 |
| laion image | exact | 0.990 | 16.000 | 0.991 | 39602.859 | 19.263 | 0.615 |
| laion image | lib | 0.900 | 16.000 | 0.895 | 8276.702 | 3.923 | 0.727 |
| laion image | lib | 0.950 | 16.000 | 0.950 | 14753.870 | 7.063 | 0.709 |
| laion image | lib | 0.990 | 16.000 | 0.991 | 47675.115 | 23.721 | 0.678 |
| laion text | exact | 0.900 | 4.000 | 0.907 | 23012.357 | 11.104 | 0.882 |
| laion text | exact | 0.950 | 4.000 | 0.955 | 44838.858 | 21.883 | 0.889 |
| laion text | exact | 0.990 | 16.000 | 0.992 | 136380.830 | 68.336 | 0.916 |
| laion text | lib | 0.900 | 16.000 | 0.906 | 25260.773 | 12.270 | 0.895 |
| laion text | lib | 0.950 | 16.000 | 0.957 | 50421.322 | 24.814 | 0.924 |
| laion text | lib | 0.990 | 16.000 | 0.992 | 156394.991 | 79.649 | 0.979 |

### item4-laion-pcby-n-s0: rows at equal mean recall on test (kappa and psi chosen on training queries)

| queries | recall | fixed rows (exact / lib) | cut/fixed exact | cut/fixed lib | lib cut / exact fixed | mu-only lib / fixed lib | cut exact / gate baseline (normal order) | saving ratio (own baselines) | saving ratio (exact fixed baseline) | gate (published) |
|---|---|---|---|---|---|---|---|---|---|---|
| laion image | 0.900 | 6,993 / 7,451 | 0.765 | 0.761 | 0.811 | 0.916 | 0.776 | 1.016 | 0.805 | 0.750 |
| laion image | 0.950 | 13,573 / 14,454 | 0.720 | 0.746 | 0.795 | 0.863 | 0.717 | 0.905 | 0.732 | 0.690 |
| laion image | 0.990 | 49,159 / 52,861 | 0.554 | 0.667 | 0.718 | 0.749 | 0.552 | 0.746 | 0.633 | 0.590 |
| laion text | 0.900 | 19,190 / 20,838 | 0.807 | 0.807 | 0.876 | 1.289 | 0.817 | 1.001 | 0.642 | 0.830 |
| laion text | 0.950 | 39,492 / 42,960 | 0.766 | 0.793 | 0.863 | 1.316 | 0.768 | 0.886 | 0.588 | 0.810 |
| laion text | 0.990 | 125,760 / 140,290 | 0.767 | 0.838 | 0.934 | 1.326 | 0.767 | 0.696 | 0.281 | 0.810 |

### item4-laion-pcby-n-s0: one-price cut over the same arm's fixed count, by where mu and sigma come from

| queries | recall | exact | libmu_exsd | exmu_libsd | lib |
|---|---|---|---|---|---|
| laion image | 0.900 | 0.765 | 0.751 | 0.758 | 0.761 |
| laion image | 0.950 | 0.720 | 0.714 | 0.742 | 0.746 |
| laion image | 0.990 | 0.554 | 0.575 | 0.656 | 0.667 |
| laion text | 0.900 | 0.807 | 0.809 | 0.818 | 0.807 |
| laion text | 0.950 | 0.766 | 0.780 | 0.804 | 0.793 |
| laion text | 0.990 | 0.767 | 0.793 | 0.833 | 0.838 |

### item4-laion-pcby-n-s0: library arm, tau-hat summed over the top M clusters by mu + 4 sigma only (calibrated the same way), rows over the full tau-hat's

| queries | recall | top32 / full | top64 / full |
|---|---|---|---|
| laion image | 0.900 | 0.973 | 0.990 |
| laion image | 0.950 | 0.999 | 1.000 |
| laion image | 0.990 | 0.992 | 0.999 |
| laion text | 0.900 | 1.039 | 1.019 |
| laion text | 0.950 | 1.041 | 1.026 |
| laion text | 0.990 | 1.043 | 1.027 |

### item4-laion-pcby-n-s0: gamma (and kappa) chosen on training queries, carried to test

| queries | arm | recall | param | delivered | rows | clusters | rows over own fixed at target |
|---|---|---|---|---|---|---|---|
| laion image | exact | 0.900 | 16.000 | 0.897 | 5175.375 | 4.769 | 0.740 |
| laion image | exact | 0.950 | 16.000 | 0.948 | 9396.366 | 8.747 | 0.692 |
| laion image | exact | 0.990 | 16.000 | 0.989 | 26384.173 | 25.177 | 0.537 |
| laion image | lib | 0.900 | 16.000 | 0.898 | 5552.969 | 5.180 | 0.745 |
| laion image | lib | 0.950 | 16.000 | 0.949 | 10645.517 | 10.092 | 0.737 |
| laion image | lib | 0.990 | 16.000 | 0.989 | 33103.645 | 32.335 | 0.626 |
| laion text | exact | 0.900 | 4.000 | 0.903 | 16152.545 | 16.011 | 0.842 |
| laion text | exact | 0.950 | 16.000 | 0.953 | 31928.006 | 31.745 | 0.808 |
| laion text | exact | 0.990 | 16.000 | 0.991 | 104263.777 | 106.086 | 0.829 |
| laion text | lib | 0.900 | 16.000 | 0.905 | 17715.713 | 17.524 | 0.850 |
| laion text | lib | 0.950 | 16.000 | 0.953 | 35552.188 | 35.823 | 0.828 |
| laion text | lib | 0.990 | 16.000 | 0.990 | 121601.499 | 125.682 | 0.867 |

### item4-yahoo-pc2000-s0: rows at equal mean recall on test (kappa and psi chosen on training queries)

| queries | recall | fixed rows (exact / lib) | cut/fixed exact | cut/fixed lib | lib cut / exact fixed | mu-only lib / fixed lib | cut exact / gate baseline (normal order) | saving ratio (own baselines) | saving ratio (exact fixed baseline) | gate (published) |
|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 0.900 | 13,666 / 14,256 | 0.768 | 0.743 | 0.775 | 0.911 | 0.775 | 1.108 | 0.969 | 0.770 |
| yahoo item | 0.950 | 26,371 / 27,736 | 0.720 | 0.717 | 0.754 | 0.930 | 0.718 | 1.011 | 0.878 | 0.730 |
| yahoo item | 0.990 | 86,516 / 91,605 | 0.643 | 0.714 | 0.756 | 0.825 | 0.632 | 0.800 | 0.683 | 0.630 |

### item4-yahoo-pc2000-s0: one-price cut over the same arm's fixed count, by where mu and sigma come from

| queries | recall | exact | libmu_exsd | exmu_libsd | lib |
|---|---|---|---|---|---|
| yahoo item | 0.900 | 0.768 | 0.764 | 0.744 | 0.743 |
| yahoo item | 0.950 | 0.720 | 0.717 | 0.720 | 0.717 |
| yahoo item | 0.990 | 0.643 | 0.646 | 0.718 | 0.714 |

### item4-yahoo-pc2000-s0: library arm, tau-hat summed over the top M clusters by mu + 4 sigma only (calibrated the same way), rows over the full tau-hat's

| queries | recall | top32 / full | top64 / full |
|---|---|---|---|
| yahoo item | 0.900 | 1.000 | 1.000 |
| yahoo item | 0.950 | 1.007 | 1.001 |
| yahoo item | 0.990 | 1.003 | 1.001 |

### item4-yahoo-pc2000-s0: gamma (and kappa) chosen on training queries, carried to test

| queries | arm | recall | param | delivered | rows | clusters | rows over own fixed at target |
|---|---|---|---|---|---|---|---|
| yahoo item | exact | 0.900 | 16.000 | 0.897 | 10131.806 | 4.971 | 0.741 |
| yahoo item | exact | 0.950 | 16.000 | 0.947 | 17683.463 | 8.797 | 0.671 |
| yahoo item | exact | 0.990 | 16.000 | 0.990 | 55480.790 | 28.247 | 0.641 |
| yahoo item | lib | 0.900 | 16.000 | 0.897 | 10382.700 | 5.096 | 0.728 |
| yahoo item | lib | 0.950 | 16.000 | 0.946 | 18641.082 | 9.285 | 0.672 |
| yahoo item | lib | 0.990 | 16.000 | 0.989 | 61833.444 | 31.503 | 0.675 |

### item4-yahoo-pcby-n-s0: rows at equal mean recall on test (kappa and psi chosen on training queries)

| queries | recall | fixed rows (exact / lib) | cut/fixed exact | cut/fixed lib | lib cut / exact fixed | mu-only lib / fixed lib | cut exact / gate baseline (normal order) | saving ratio (own baselines) | saving ratio (exact fixed baseline) | gate (published) |
|---|---|---|---|---|---|---|---|---|---|---|
| yahoo item | 0.900 | 8,311 / 8,600 | 0.794 | 0.809 | 0.838 | 0.976 | 0.802 | 0.923 | 0.786 | 0.770 |
| yahoo item | 0.950 | 17,630 / 18,608 | 0.718 | 0.745 | 0.786 | 0.990 | 0.714 | 0.906 | 0.759 | 0.730 |
| yahoo item | 0.990 | 67,033 / 74,687 | 0.634 | 0.648 | 0.722 | 0.777 | 0.637 | 0.962 | 0.760 | 0.630 |

### item4-yahoo-pcby-n-s0: one-price cut over the same arm's fixed count, by where mu and sigma come from

| queries | recall | exact | libmu_exsd | exmu_libsd | lib |
|---|---|---|---|---|---|
| yahoo item | 0.900 | 0.794 | 0.790 | 0.801 | 0.809 |
| yahoo item | 0.950 | 0.718 | 0.719 | 0.747 | 0.745 |
| yahoo item | 0.990 | 0.634 | 0.629 | 0.650 | 0.648 |

### item4-yahoo-pcby-n-s0: library arm, tau-hat summed over the top M clusters by mu + 4 sigma only (calibrated the same way), rows over the full tau-hat's

| queries | recall | top32 / full | top64 / full |
|---|---|---|---|
| yahoo item | 0.900 | 0.998 | 0.997 |
| yahoo item | 0.950 | 0.994 | 1.002 |
| yahoo item | 0.990 | 1.003 | 1.002 |

### item4-yahoo-pcby-n-s0: gamma (and kappa) chosen on training queries, carried to test

| queries | arm | recall | param | delivered | rows | clusters | rows over own fixed at target |
|---|---|---|---|---|---|---|---|
| yahoo item | exact | 0.900 | 16.000 | 0.903 | 6815.385 | 6.611 | 0.820 |
| yahoo item | exact | 0.950 | 16.000 | 0.951 | 12889.887 | 12.795 | 0.731 |
| yahoo item | exact | 0.990 | 16.000 | 0.989 | 40749.947 | 41.464 | 0.608 |
| yahoo item | lib | 0.900 | 16.000 | 0.902 | 7061.674 | 6.887 | 0.821 |
| yahoo item | lib | 0.950 | 16.000 | 0.951 | 13918.113 | 13.899 | 0.748 |
| yahoo item | lib | 0.990 | 16.000 | 0.990 | 48086.429 | 49.051 | 0.644 |

### The bar at 0.95: library-sigma saving over exact-sigma saving

| index | queries | recall | cut/fixed exact | cut/fixed lib | lib cut / exact fixed | saving ratio (own baselines) | saving ratio (exact fixed baseline) |
|---|---|---|---|---|---|---|---|
| item4-glove-pc2000-s0 | glove item | 0.950 | 0.643 | 0.624 | 0.651 | 1.055 | 0.979 |
| item4-glove-pcby-n-s0 | glove item | 0.950 | 0.618 | 0.608 | 0.624 | 1.026 | 0.985 |
| item4-laion-pc2000-s0 | laion image | 0.950 | 0.679 | 0.707 | 0.759 | 0.915 | 0.750 |
| item4-laion-pcby-n-s0 | laion image | 0.950 | 0.720 | 0.746 | 0.795 | 0.905 | 0.732 |
| item4-laion-pc2000-s0 | laion text | 0.950 | 0.816 | 0.818 | 0.885 | 0.990 | 0.627 |
| item4-laion-pcby-n-s0 | laion text | 0.950 | 0.766 | 0.793 | 0.863 | 0.886 | 0.588 |
| item4-yahoo-pc2000-s0 | yahoo item | 0.950 | 0.720 | 0.717 | 0.754 | 1.011 | 0.878 |
| item4-yahoo-pcby-n-s0 | yahoo item | 0.950 | 0.718 | 0.745 | 0.786 | 0.906 | 0.759 |

### Library statistics against exact ones (test queries; top30: each query's 30 clusters of largest exact mu + 3 sigma)

| index | queries | reader | p10 | median | p90 |
|---|---|---|---|---|---|
| item4-glove-pc2000-s0 | glove item | mu_err_in_sigmas all | -0.006 | -0.000 | 0.006 |
| item4-glove-pc2000-s0 | glove item | mu_err_in_sigmas top30 | -0.006 | 0.000 | 0.006 |
| item4-glove-pc2000-s0 | glove item | sigma_ratio all | 0.980 | 1.002 | 1.028 |
| item4-glove-pc2000-s0 | glove item | sigma_ratio top30 | 0.976 | 0.997 | 1.020 |
| item4-glove-pcby-n-s0 | glove item | mu_err_in_sigmas all | -0.006 | 0.000 | 0.006 |
| item4-glove-pcby-n-s0 | glove item | mu_err_in_sigmas top30 | -0.006 | 0.000 | 0.006 |
| item4-glove-pcby-n-s0 | glove item | sigma_ratio all | 0.977 | 1.003 | 1.032 |
| item4-glove-pcby-n-s0 | glove item | sigma_ratio top30 | 0.973 | 0.996 | 1.021 |
| item4-laion-pc2000-s0 | laion image | mu_err_in_sigmas all | -0.027 | -0.001 | 0.025 |
| item4-laion-pc2000-s0 | laion image | mu_err_in_sigmas top30 | -0.024 | -0.001 | 0.022 |
| item4-laion-pc2000-s0 | laion image | sigma_ratio all | 0.877 | 0.939 | 0.977 |
| item4-laion-pc2000-s0 | laion image | sigma_ratio top30 | 0.873 | 0.934 | 0.970 |
| item4-laion-pc2000-s0 | laion text | mu_err_in_sigmas all | -0.076 | -0.001 | 0.073 |
| item4-laion-pc2000-s0 | laion text | mu_err_in_sigmas top30 | -0.064 | -0.001 | 0.063 |
| item4-laion-pc2000-s0 | laion text | sigma_ratio all | 0.969 | 1.104 | 1.342 |
| item4-laion-pc2000-s0 | laion text | sigma_ratio top30 | 0.936 | 1.039 | 1.244 |
| item4-laion-pcby-n-s0 | laion image | mu_err_in_sigmas all | -0.027 | 0.000 | 0.027 |
| item4-laion-pcby-n-s0 | laion image | mu_err_in_sigmas top30 | -0.024 | -0.000 | 0.024 |
| item4-laion-pcby-n-s0 | laion image | sigma_ratio all | 0.878 | 0.941 | 0.979 |
| item4-laion-pcby-n-s0 | laion image | sigma_ratio top30 | 0.874 | 0.936 | 0.973 |
| item4-laion-pcby-n-s0 | laion text | mu_err_in_sigmas all | -0.075 | -0.001 | 0.074 |
| item4-laion-pcby-n-s0 | laion text | mu_err_in_sigmas top30 | -0.064 | -0.002 | 0.062 |
| item4-laion-pcby-n-s0 | laion text | sigma_ratio all | 0.972 | 1.103 | 1.341 |
| item4-laion-pcby-n-s0 | laion text | sigma_ratio top30 | 0.934 | 1.029 | 1.223 |
| item4-yahoo-pc2000-s0 | yahoo item | mu_err_in_sigmas all | -0.004 | 0.000 | 0.004 |
| item4-yahoo-pc2000-s0 | yahoo item | mu_err_in_sigmas top30 | -0.003 | 0.000 | 0.003 |
| item4-yahoo-pc2000-s0 | yahoo item | sigma_ratio all | 0.848 | 0.902 | 0.949 |
| item4-yahoo-pc2000-s0 | yahoo item | sigma_ratio top30 | 0.854 | 0.908 | 0.945 |
| item4-yahoo-pcby-n-s0 | yahoo item | mu_err_in_sigmas all | -0.005 | 0.000 | 0.005 |
| item4-yahoo-pcby-n-s0 | yahoo item | mu_err_in_sigmas top30 | -0.003 | -0.000 | 0.003 |
| item4-yahoo-pcby-n-s0 | yahoo item | sigma_ratio all | 0.849 | 0.905 | 0.954 |
| item4-yahoo-pcby-n-s0 | yahoo item | sigma_ratio top30 | 0.858 | 0.911 | 0.948 |

### tau-hat: cheap solves against the full bisection, tau_item4-glove-pc2000-s0.csv (worst over query sets and kappa; evals and times means)

| index | rule | start_a | maxit | max_abs_err | within_1e4 | cut_flips | iters | tail_evals | tail_evals_max | full_evals | us_numpy | us_full_numpy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| item4-glove-pc2000-s0 | all | 2.000 | 3 | 0.015 | 0.920 | 0.000 | 3.000 | 1776.000 | 1776 | 21312 | 318.715 | 2984.033 |
| item4-glove-pc2000-s0 | all | 2.000 | 4 | 0.000 | 0.998 | 0.000 | 3.998 | 2367.013 | 2368 | 21312 | 410.010 | 2984.033 |
| item4-glove-pc2000-s0 | all | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.645 | 2750.037 | 4144 | 21312 | 469.126 | 2984.033 |
| item4-glove-pc2000-s0 | all | 4.000 | 3 | 0.014 | 0.987 | 0.000 | 2.999 | 1775.605 | 1776 | 21312 | 297.488 | 2984.033 |
| item4-glove-pc2000-s0 | all | 4.000 | 4 | 0.000 | 0.999 | 0.000 | 3.820 | 2261.440 | 2368 | 21312 | 372.405 | 2984.033 |
| item4-glove-pc2000-s0 | all | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 3.867 | 2289.067 | 3552 | 21312 | 347.282 | 2984.033 |
| item4-glove-pc2000-s0 | top128 | 2.000 | 3 | 0.016 | 0.266 | 0.000 | 3.000 | 384.000 | 384 | 21312 | 151.871 | 2984.033 |
| item4-glove-pc2000-s0 | top128 | 2.000 | 4 | 0.007 | 0.293 | 0.000 | 3.998 | 511.744 | 512 | 21312 | 217.556 | 2984.033 |
| item4-glove-pc2000-s0 | top128 | 2.000 | 8 | 0.007 | 0.293 | 0.000 | 4.725 | 604.843 | 896 | 21312 | 271.658 | 2984.033 |
| item4-glove-pc2000-s0 | top128 | 4.000 | 3 | 0.014 | 0.292 | 0.000 | 2.999 | 383.829 | 384 | 21312 | 179.546 | 2984.033 |
| item4-glove-pc2000-s0 | top128 | 4.000 | 4 | 0.007 | 0.293 | 0.000 | 3.830 | 490.240 | 512 | 21312 | 206.526 | 2984.033 |
| item4-glove-pc2000-s0 | top128 | 4.000 | 8 | 0.007 | 0.293 | 0.000 | 3.877 | 496.213 | 768 | 21312 | 199.421 | 2984.033 |
| item4-glove-pc2000-s0 | top32 | 2.000 | 3 | 0.040 | 0.139 | 0.001 | 3.000 | 96.000 | 96 | 21312 | 124.078 | 2984.033 |
| item4-glove-pc2000-s0 | top32 | 2.000 | 4 | 0.027 | 0.166 | 0.001 | 3.998 | 127.936 | 128 | 21312 | 156.235 | 2984.033 |
| item4-glove-pc2000-s0 | top32 | 2.000 | 8 | 0.027 | 0.167 | 0.001 | 4.826 | 154.443 | 224 | 21312 | 171.791 | 2984.033 |
| item4-glove-pc2000-s0 | top32 | 4.000 | 3 | 0.027 | 0.166 | 0.001 | 2.998 | 95.925 | 96 | 21312 | 129.164 | 2984.033 |
| item4-glove-pc2000-s0 | top32 | 4.000 | 4 | 0.027 | 0.167 | 0.001 | 3.854 | 123.339 | 128 | 21312 | 157.694 | 2984.033 |
| item4-glove-pc2000-s0 | top32 | 4.000 | 8 | 0.027 | 0.167 | 0.001 | 3.947 | 126.293 | 192 | 21312 | 155.026 | 2984.033 |
| item4-glove-pc2000-s0 | top64 | 2.000 | 3 | 0.023 | 0.193 | 0.001 | 3.000 | 192.000 | 192 | 21312 | 136.053 | 2984.033 |
| item4-glove-pc2000-s0 | top64 | 2.000 | 4 | 0.016 | 0.220 | 0.001 | 4.000 | 255.979 | 256 | 21312 | 164.768 | 2984.033 |
| item4-glove-pc2000-s0 | top64 | 2.000 | 8 | 0.016 | 0.220 | 0.001 | 4.779 | 305.877 | 448 | 21312 | 183.902 | 2984.033 |
| item4-glove-pc2000-s0 | top64 | 4.000 | 3 | 0.016 | 0.219 | 0.001 | 2.999 | 191.936 | 192 | 21312 | 131.243 | 2984.033 |
| item4-glove-pc2000-s0 | top64 | 4.000 | 4 | 0.016 | 0.220 | 0.001 | 3.844 | 246.037 | 256 | 21312 | 174.123 | 2984.033 |
| item4-glove-pc2000-s0 | top64 | 4.000 | 8 | 0.016 | 0.220 | 0.001 | 3.893 | 249.131 | 384 | 21312 | 156.251 | 2984.033 |
| item4-glove-pc2000-s0 | z6 | 2.000 | 3 | 0.015 | 0.920 | 0.000 | 3.000 | 1750.581 | 1776 | 21312 | 335.282 | 2984.033 |
| item4-glove-pc2000-s0 | z6 | 2.000 | 4 | 0.000 | 0.998 | 0.000 | 3.998 | 2333.123 | 2368 | 21312 | 452.381 | 2984.033 |
| item4-glove-pc2000-s0 | z6 | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.645 | 2707.176 | 4018 | 21312 | 477.461 | 2984.033 |
| item4-glove-pc2000-s0 | z6 | 4.000 | 3 | 0.014 | 0.987 | 0.000 | 4.530 | 1976.702 | 2875 | 21312 | 408.724 | 2984.033 |
| item4-glove-pc2000-s0 | z6 | 4.000 | 4 | 0.000 | 0.999 | 0.000 | 5.350 | 2303.798 | 3440 | 21312 | 440.307 | 2984.033 |
| item4-glove-pc2000-s0 | z6 | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 5.397 | 2318.790 | 3440 | 21312 | 454.748 | 2984.033 |

### tau-hat: cheap solves against the full bisection, tau_item4-glove-pcby-n-s0.csv (worst over query sets and kappa; evals and times means)

| index | rule | start_a | maxit | max_abs_err | within_1e4 | cut_flips | iters | tail_evals | tail_evals_max | full_evals | us_numpy | us_full_numpy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| item4-glove-pcby-n-s0 | all | 2.000 | 3 | 0.010 | 0.950 | 0.000 | 3.000 | 3267.000 | 3267 | 39204 | 429.149 | 3808.514 |
| item4-glove-pcby-n-s0 | all | 2.000 | 4 | 0.000 | 0.999 | 0.000 | 3.993 | 4348.740 | 4356 | 39204 | 488.029 | 3808.514 |
| item4-glove-pcby-n-s0 | all | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.493 | 4892.514 | 6534 | 39204 | 545.053 | 3808.514 |
| item4-glove-pcby-n-s0 | all | 4.000 | 3 | 0.007 | 0.988 | 0.000 | 2.999 | 3265.911 | 3267 | 39204 | 388.501 | 3808.514 |
| item4-glove-pcby-n-s0 | all | 4.000 | 4 | 0.000 | 1.000 | 0.000 | 3.893 | 4239.114 | 4356 | 39204 | 479.981 | 3808.514 |
| item4-glove-pcby-n-s0 | all | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 3.941 | 4292.112 | 6534 | 39204 | 479.328 | 3808.514 |
| item4-glove-pcby-n-s0 | top128 | 2.000 | 3 | 0.013 | 0.233 | 0.000 | 3.000 | 384.000 | 384 | 39204 | 116.213 | 3808.514 |
| item4-glove-pcby-n-s0 | top128 | 2.000 | 4 | 0.013 | 0.245 | 0.000 | 3.999 | 511.829 | 512 | 39204 | 164.729 | 3808.514 |
| item4-glove-pcby-n-s0 | top128 | 2.000 | 8 | 0.013 | 0.245 | 0.000 | 4.616 | 590.848 | 768 | 39204 | 230.286 | 3808.514 |
| item4-glove-pcby-n-s0 | top128 | 4.000 | 3 | 0.013 | 0.244 | 0.000 | 2.999 | 383.829 | 384 | 39204 | 167.377 | 3808.514 |
| item4-glove-pcby-n-s0 | top128 | 4.000 | 4 | 0.013 | 0.245 | 0.000 | 3.901 | 499.285 | 512 | 39204 | 177.573 | 3808.514 |
| item4-glove-pcby-n-s0 | top128 | 4.000 | 8 | 0.013 | 0.245 | 0.000 | 3.969 | 508.075 | 768 | 39204 | 163.272 | 3808.514 |
| item4-glove-pcby-n-s0 | top32 | 2.000 | 3 | 0.036 | 0.106 | 0.002 | 3.000 | 96.000 | 96 | 39204 | 117.947 | 3808.514 |
| item4-glove-pcby-n-s0 | top32 | 2.000 | 4 | 0.036 | 0.120 | 0.002 | 3.999 | 127.957 | 128 | 39204 | 148.700 | 3808.514 |
| item4-glove-pcby-n-s0 | top32 | 2.000 | 8 | 0.036 | 0.120 | 0.002 | 4.718 | 150.965 | 224 | 39204 | 145.382 | 3808.514 |
| item4-glove-pcby-n-s0 | top32 | 4.000 | 3 | 0.036 | 0.119 | 0.002 | 2.999 | 95.968 | 96 | 39204 | 112.763 | 3808.514 |
| item4-glove-pcby-n-s0 | top32 | 4.000 | 4 | 0.036 | 0.120 | 0.002 | 3.912 | 125.173 | 128 | 39204 | 135.549 | 3808.514 |
| item4-glove-pcby-n-s0 | top32 | 4.000 | 8 | 0.036 | 0.120 | 0.002 | 4.110 | 131.520 | 192 | 39204 | 134.217 | 3808.514 |
| item4-glove-pcby-n-s0 | top64 | 2.000 | 3 | 0.022 | 0.178 | 0.001 | 3.000 | 192.000 | 192 | 39204 | 116.908 | 3808.514 |
| item4-glove-pcby-n-s0 | top64 | 2.000 | 4 | 0.022 | 0.190 | 0.001 | 3.998 | 255.893 | 256 | 39204 | 139.099 | 3808.514 |
| item4-glove-pcby-n-s0 | top64 | 2.000 | 8 | 0.022 | 0.190 | 0.001 | 4.670 | 298.901 | 448 | 39204 | 178.630 | 3808.514 |
| item4-glove-pcby-n-s0 | top64 | 4.000 | 3 | 0.022 | 0.189 | 0.001 | 2.999 | 191.936 | 192 | 39204 | 110.089 | 3808.514 |
| item4-glove-pcby-n-s0 | top64 | 4.000 | 4 | 0.022 | 0.190 | 0.001 | 3.906 | 250.005 | 256 | 39204 | 142.690 | 3808.514 |
| item4-glove-pcby-n-s0 | top64 | 4.000 | 8 | 0.022 | 0.190 | 0.001 | 4.043 | 258.773 | 384 | 39204 | 176.493 | 3808.514 |
| item4-glove-pcby-n-s0 | z6 | 2.000 | 3 | 0.010 | 0.950 | 0.000 | 3.000 | 3152.862 | 3267 | 39204 | 410.963 | 3808.514 |
| item4-glove-pcby-n-s0 | z6 | 2.000 | 4 | 0.000 | 0.999 | 0.000 | 3.993 | 4196.617 | 4356 | 39204 | 468.944 | 3808.514 |
| item4-glove-pcby-n-s0 | z6 | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.493 | 4704.507 | 6534 | 39204 | 521.629 | 3808.514 |
| item4-glove-pcby-n-s0 | z6 | 4.000 | 3 | 0.007 | 0.988 | 0.000 | 4.713 | 3322.142 | 5156 | 39204 | 422.681 | 3808.514 |
| item4-glove-pcby-n-s0 | z6 | 4.000 | 4 | 0.000 | 1.000 | 0.000 | 5.607 | 3869.579 | 6152 | 39204 | 497.297 | 3808.514 |
| item4-glove-pcby-n-s0 | z6 | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 5.657 | 3889.787 | 6152 | 39204 | 551.624 | 3808.514 |

### tau-hat: cheap solves against the full bisection, tau_item4-laion-pc2000-s0.csv (worst over query sets and kappa; evals and times means)

| index | rule | start_a | maxit | max_abs_err | within_1e4 | cut_flips | iters | tail_evals | tail_evals_max | full_evals | us_numpy | us_full_numpy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| item4-laion-pc2000-s0 | all | 2.000 | 3 | 0.012 | 0.785 | 0.000 | 3.000 | 1500.000 | 1500 | 18000 | 184.963 | 1810.469 |
| item4-laion-pc2000-s0 | all | 2.000 | 4 | 0.000 | 0.997 | 0.000 | 3.992 | 1996.167 | 2000 | 18000 | 213.196 | 1810.469 |
| item4-laion-pc2000-s0 | all | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.593 | 2296.250 | 3500 | 18000 | 232.624 | 1810.469 |
| item4-laion-pc2000-s0 | all | 4.000 | 3 | 0.010 | 0.974 | 0.000 | 2.994 | 1497.000 | 1500 | 18000 | 166.588 | 1810.469 |
| item4-laion-pc2000-s0 | all | 4.000 | 4 | 0.000 | 0.999 | 0.000 | 3.716 | 1858.250 | 2000 | 18000 | 200.334 | 1810.469 |
| item4-laion-pc2000-s0 | all | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 3.787 | 1893.667 | 3000 | 18000 | 199.023 | 1810.469 |
| item4-laion-pc2000-s0 | top128 | 2.000 | 3 | 0.012 | 0.781 | 0.000 | 3.000 | 384.000 | 384 | 18000 | 115.449 | 1810.469 |
| item4-laion-pc2000-s0 | top128 | 2.000 | 4 | 0.001 | 0.846 | 0.000 | 3.992 | 511.019 | 512 | 18000 | 148.696 | 1810.469 |
| item4-laion-pc2000-s0 | top128 | 2.000 | 8 | 0.001 | 0.846 | 0.000 | 4.614 | 590.571 | 896 | 18000 | 156.895 | 1810.469 |
| item4-laion-pc2000-s0 | top128 | 4.000 | 3 | 0.010 | 0.846 | 0.000 | 2.994 | 383.211 | 384 | 18000 | 107.818 | 1810.469 |
| item4-laion-pc2000-s0 | top128 | 4.000 | 4 | 0.001 | 0.846 | 0.000 | 3.720 | 476.117 | 512 | 18000 | 137.079 | 1810.469 |
| item4-laion-pc2000-s0 | top128 | 4.000 | 8 | 0.001 | 0.846 | 0.000 | 3.791 | 485.184 | 768 | 18000 | 146.221 | 1810.469 |
| item4-laion-pc2000-s0 | top32 | 2.000 | 3 | 0.012 | 0.336 | 0.000 | 3.000 | 96.000 | 96 | 18000 | 101.951 | 1810.469 |
| item4-laion-pc2000-s0 | top32 | 2.000 | 4 | 0.006 | 0.352 | 0.000 | 3.998 | 127.931 | 128 | 18000 | 114.392 | 1810.469 |
| item4-laion-pc2000-s0 | top32 | 2.000 | 8 | 0.006 | 0.352 | 0.000 | 4.765 | 152.469 | 224 | 18000 | 137.721 | 1810.469 |
| item4-laion-pc2000-s0 | top32 | 4.000 | 3 | 0.010 | 0.353 | 0.000 | 2.993 | 95.792 | 96 | 18000 | 83.233 | 1810.469 |
| item4-laion-pc2000-s0 | top32 | 4.000 | 4 | 0.006 | 0.352 | 0.000 | 3.736 | 119.547 | 128 | 18000 | 104.101 | 1810.469 |
| item4-laion-pc2000-s0 | top32 | 4.000 | 8 | 0.006 | 0.352 | 0.000 | 3.808 | 121.845 | 192 | 18000 | 108.482 | 1810.469 |
| item4-laion-pc2000-s0 | top64 | 2.000 | 3 | 0.012 | 0.554 | 0.000 | 3.000 | 192.000 | 192 | 18000 | 100.013 | 1810.469 |
| item4-laion-pc2000-s0 | top64 | 2.000 | 4 | 0.003 | 0.565 | 0.000 | 3.995 | 255.669 | 256 | 18000 | 118.132 | 1810.469 |
| item4-laion-pc2000-s0 | top64 | 2.000 | 8 | 0.003 | 0.565 | 0.000 | 4.673 | 299.072 | 448 | 18000 | 153.815 | 1810.469 |
| item4-laion-pc2000-s0 | top64 | 4.000 | 3 | 0.010 | 0.565 | 0.000 | 2.993 | 191.573 | 192 | 18000 | 108.617 | 1810.469 |
| item4-laion-pc2000-s0 | top64 | 4.000 | 4 | 0.003 | 0.565 | 0.000 | 3.725 | 238.389 | 256 | 18000 | 127.296 | 1810.469 |
| item4-laion-pc2000-s0 | top64 | 4.000 | 8 | 0.003 | 0.565 | 0.000 | 3.796 | 242.923 | 384 | 18000 | 111.549 | 1810.469 |
| item4-laion-pc2000-s0 | z6 | 2.000 | 3 | 0.012 | 0.785 | 0.000 | 3.000 | 1250.733 | 1500 | 18000 | 169.777 | 1810.469 |
| item4-laion-pc2000-s0 | z6 | 2.000 | 4 | 0.000 | 0.997 | 0.000 | 3.992 | 1664.061 | 2000 | 18000 | 234.903 | 1810.469 |
| item4-laion-pc2000-s0 | z6 | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.593 | 1893.919 | 2970 | 18000 | 239.606 | 1810.469 |
| item4-laion-pc2000-s0 | z6 | 4.000 | 3 | 0.010 | 0.974 | 0.000 | 4.115 | 779.872 | 2223 | 18000 | 169.902 | 1810.469 |
| item4-laion-pc2000-s0 | z6 | 4.000 | 4 | 0.000 | 0.999 | 0.000 | 4.838 | 892.406 | 2634 | 18000 | 182.131 | 1810.469 |
| item4-laion-pc2000-s0 | z6 | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 4.909 | 900.394 | 2634 | 18000 | 202.417 | 1810.469 |

### tau-hat: cheap solves against the full bisection, tau_item4-laion-pcby-n-s0.csv (worst over query sets and kappa; evals and times means)

| index | rule | start_a | maxit | max_abs_err | within_1e4 | cut_flips | iters | tail_evals | tail_evals_max | full_evals | us_numpy | us_full_numpy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| item4-laion-pcby-n-s0 | all | 2.000 | 3 | 0.019 | 0.863 | 0.000 | 3.000 | 2997.000 | 2997 | 35964 | 329.902 | 3812.388 |
| item4-laion-pcby-n-s0 | all | 2.000 | 4 | 0.001 | 0.993 | 0.000 | 3.982 | 3977.519 | 3996 | 35964 | 453.702 | 3812.388 |
| item4-laion-pcby-n-s0 | all | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.446 | 4441.887 | 6993 | 35964 | 524.008 | 3812.388 |
| item4-laion-pcby-n-s0 | all | 4.000 | 3 | 0.005 | 0.983 | 0.000 | 2.997 | 2994.169 | 2997 | 35964 | 363.006 | 3812.388 |
| item4-laion-pcby-n-s0 | all | 4.000 | 4 | 0.000 | 1.000 | 0.000 | 3.807 | 3803.193 | 3996 | 35964 | 452.364 | 3812.388 |
| item4-laion-pcby-n-s0 | all | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 3.866 | 3862.134 | 5994 | 35964 | 421.924 | 3812.388 |
| item4-laion-pcby-n-s0 | top128 | 2.000 | 3 | 0.020 | 0.625 | 0.000 | 3.000 | 384.000 | 384 | 35964 | 148.169 | 3812.388 |
| item4-laion-pcby-n-s0 | top128 | 2.000 | 4 | 0.002 | 0.637 | 0.000 | 3.989 | 510.549 | 512 | 35964 | 185.660 | 3812.388 |
| item4-laion-pcby-n-s0 | top128 | 2.000 | 8 | 0.002 | 0.637 | 0.000 | 4.481 | 573.547 | 896 | 35964 | 197.414 | 3812.388 |
| item4-laion-pcby-n-s0 | top128 | 4.000 | 3 | 0.005 | 0.637 | 0.000 | 2.997 | 383.659 | 384 | 35964 | 137.666 | 3812.388 |
| item4-laion-pcby-n-s0 | top128 | 4.000 | 4 | 0.002 | 0.637 | 0.000 | 3.810 | 487.723 | 512 | 35964 | 156.102 | 3812.388 |
| item4-laion-pcby-n-s0 | top128 | 4.000 | 8 | 0.002 | 0.637 | 0.000 | 3.870 | 495.424 | 768 | 35964 | 160.456 | 3812.388 |
| item4-laion-pcby-n-s0 | top32 | 2.000 | 3 | 0.029 | 0.243 | 0.001 | 3.000 | 96.000 | 96 | 35964 | 117.974 | 3812.388 |
| item4-laion-pcby-n-s0 | top32 | 2.000 | 4 | 0.012 | 0.260 | 0.001 | 3.996 | 127.861 | 128 | 35964 | 132.754 | 3812.388 |
| item4-laion-pcby-n-s0 | top32 | 2.000 | 8 | 0.012 | 0.261 | 0.001 | 4.625 | 148.000 | 224 | 35964 | 152.373 | 3812.388 |
| item4-laion-pcby-n-s0 | top32 | 4.000 | 3 | 0.012 | 0.261 | 0.001 | 2.997 | 95.909 | 96 | 35964 | 117.269 | 3812.388 |
| item4-laion-pcby-n-s0 | top32 | 4.000 | 4 | 0.012 | 0.261 | 0.001 | 3.825 | 122.405 | 128 | 35964 | 137.934 | 3812.388 |
| item4-laion-pcby-n-s0 | top32 | 4.000 | 8 | 0.012 | 0.261 | 0.001 | 3.920 | 125.435 | 192 | 35964 | 141.092 | 3812.388 |
| item4-laion-pcby-n-s0 | top64 | 2.000 | 3 | 0.024 | 0.411 | 0.000 | 3.000 | 192.000 | 192 | 35964 | 122.202 | 3812.388 |
| item4-laion-pcby-n-s0 | top64 | 2.000 | 4 | 0.005 | 0.424 | 0.000 | 3.991 | 255.456 | 256 | 35964 | 159.989 | 3812.388 |
| item4-laion-pcby-n-s0 | top64 | 2.000 | 8 | 0.005 | 0.424 | 0.000 | 4.536 | 290.325 | 448 | 35964 | 154.374 | 3812.388 |
| item4-laion-pcby-n-s0 | top64 | 4.000 | 3 | 0.005 | 0.424 | 0.000 | 2.997 | 191.829 | 192 | 35964 | 115.846 | 3812.388 |
| item4-laion-pcby-n-s0 | top64 | 4.000 | 4 | 0.005 | 0.424 | 0.000 | 3.816 | 244.192 | 256 | 35964 | 137.253 | 3812.388 |
| item4-laion-pcby-n-s0 | top64 | 4.000 | 8 | 0.005 | 0.424 | 0.000 | 3.884 | 248.544 | 384 | 35964 | 144.773 | 3812.388 |
| item4-laion-pcby-n-s0 | z6 | 2.000 | 3 | 0.019 | 0.863 | 0.000 | 3.000 | 2154.066 | 2982 | 35964 | 303.652 | 3812.388 |
| item4-laion-pcby-n-s0 | z6 | 2.000 | 4 | 0.001 | 0.993 | 0.000 | 3.982 | 2856.412 | 3976 | 35964 | 403.170 | 3812.388 |
| item4-laion-pcby-n-s0 | z6 | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.446 | 3144.109 | 6062 | 35964 | 453.859 | 3812.388 |
| item4-laion-pcby-n-s0 | z6 | 4.000 | 3 | 0.005 | 0.983 | 0.000 | 4.442 | 1252.721 | 3875 | 35964 | 295.154 | 3812.388 |
| item4-laion-pcby-n-s0 | z6 | 4.000 | 4 | 0.000 | 1.000 | 0.000 | 5.253 | 1421.374 | 4544 | 35964 | 334.770 | 3812.388 |
| item4-laion-pcby-n-s0 | z6 | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 5.312 | 1429.836 | 4544 | 35964 | 342.525 | 3812.388 |

### tau-hat: cheap solves against the full bisection, tau_item4-yahoo-pc2000-s0.csv (worst over query sets and kappa; evals and times means)

| index | rule | start_a | maxit | max_abs_err | within_1e4 | cut_flips | iters | tail_evals | tail_evals_max | full_evals | us_numpy | us_full_numpy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| item4-yahoo-pc2000-s0 | all | 2.000 | 3 | 0.410 | 0.594 | 0.000 | 3.000 | 1017.000 | 1017 | 12204 | 283.209 | 2640.057 |
| item4-yahoo-pc2000-s0 | all | 2.000 | 4 | 0.156 | 0.983 | 0.000 | 3.995 | 1354.418 | 1356 | 12204 | 364.859 | 2640.057 |
| item4-yahoo-pc2000-s0 | all | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.978 | 1687.429 | 2712 | 12204 | 426.554 | 2640.057 |
| item4-yahoo-pc2000-s0 | all | 4.000 | 3 | 0.356 | 0.946 | 0.000 | 2.995 | 1015.192 | 1017 | 12204 | 252.570 | 2640.057 |
| item4-yahoo-pc2000-s0 | all | 4.000 | 4 | 0.113 | 0.997 | 0.000 | 3.811 | 1291.929 | 1356 | 12204 | 304.480 | 2640.057 |
| item4-yahoo-pc2000-s0 | all | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 4.028 | 1365.605 | 2712 | 12204 | 306.666 | 2640.057 |
| item4-yahoo-pc2000-s0 | top128 | 2.000 | 3 | 0.398 | 0.594 | 0.000 | 3.000 | 384.000 | 384 | 12204 | 189.817 | 2640.057 |
| item4-yahoo-pc2000-s0 | top128 | 2.000 | 4 | 0.150 | 0.983 | 0.000 | 3.995 | 511.360 | 512 | 12204 | 227.352 | 2640.057 |
| item4-yahoo-pc2000-s0 | top128 | 2.000 | 8 | 0.000 | 0.998 | 0.000 | 4.977 | 637.099 | 1024 | 12204 | 277.175 | 2640.057 |
| item4-yahoo-pc2000-s0 | top128 | 4.000 | 3 | 0.356 | 0.946 | 0.000 | 2.995 | 383.317 | 384 | 12204 | 205.996 | 2640.057 |
| item4-yahoo-pc2000-s0 | top128 | 4.000 | 4 | 0.113 | 0.997 | 0.000 | 3.811 | 487.808 | 512 | 12204 | 231.493 | 2640.057 |
| item4-yahoo-pc2000-s0 | top128 | 4.000 | 8 | 0.000 | 0.998 | 0.000 | 4.028 | 515.627 | 1024 | 12204 | 232.240 | 2640.057 |
| item4-yahoo-pc2000-s0 | top32 | 2.000 | 3 | 0.222 | 0.535 | 0.000 | 3.000 | 96.000 | 96 | 12204 | 131.803 | 2640.057 |
| item4-yahoo-pc2000-s0 | top32 | 2.000 | 4 | 0.069 | 0.866 | 0.000 | 3.999 | 127.957 | 128 | 12204 | 169.848 | 2640.057 |
| item4-yahoo-pc2000-s0 | top32 | 2.000 | 8 | 0.006 | 0.874 | 0.000 | 5.024 | 160.757 | 256 | 12204 | 185.549 | 2640.057 |
| item4-yahoo-pc2000-s0 | top32 | 4.000 | 3 | 0.356 | 0.867 | 0.000 | 2.995 | 95.829 | 96 | 12204 | 118.298 | 2640.057 |
| item4-yahoo-pc2000-s0 | top32 | 4.000 | 4 | 0.113 | 0.873 | 0.000 | 3.811 | 121.941 | 128 | 12204 | 191.069 | 2640.057 |
| item4-yahoo-pc2000-s0 | top32 | 4.000 | 8 | 0.006 | 0.874 | 0.000 | 4.030 | 128.949 | 256 | 12204 | 185.258 | 2640.057 |
| item4-yahoo-pc2000-s0 | top64 | 2.000 | 3 | 0.347 | 0.580 | 0.000 | 3.000 | 192.000 | 192 | 12204 | 164.306 | 2640.057 |
| item4-yahoo-pc2000-s0 | top64 | 2.000 | 4 | 0.126 | 0.968 | 0.000 | 3.996 | 255.744 | 256 | 12204 | 225.439 | 2640.057 |
| item4-yahoo-pc2000-s0 | top64 | 2.000 | 8 | 0.001 | 0.975 | 0.000 | 4.986 | 319.125 | 512 | 12204 | 257.823 | 2640.057 |
| item4-yahoo-pc2000-s0 | top64 | 4.000 | 3 | 0.356 | 0.943 | 0.000 | 2.995 | 191.659 | 192 | 12204 | 171.658 | 2640.057 |
| item4-yahoo-pc2000-s0 | top64 | 4.000 | 4 | 0.113 | 0.974 | 0.000 | 3.811 | 243.904 | 256 | 12204 | 168.093 | 2640.057 |
| item4-yahoo-pc2000-s0 | top64 | 4.000 | 8 | 0.001 | 0.975 | 0.000 | 4.029 | 257.856 | 512 | 12204 | 186.146 | 2640.057 |
| item4-yahoo-pc2000-s0 | z6 | 2.000 | 3 | 0.410 | 0.594 | 0.000 | 3.000 | 683.481 | 1017 | 12204 | 291.262 | 2640.057 |
| item4-yahoo-pc2000-s0 | z6 | 2.000 | 4 | 0.156 | 0.983 | 0.000 | 3.995 | 910.112 | 1356 | 12204 | 324.724 | 2640.057 |
| item4-yahoo-pc2000-s0 | z6 | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.978 | 1125.832 | 2712 | 12204 | 367.297 | 2640.057 |
| item4-yahoo-pc2000-s0 | z6 | 4.000 | 3 | 0.356 | 0.946 | 0.000 | 3.581 | 248.346 | 1482 | 12204 | 212.288 | 2640.057 |
| item4-yahoo-pc2000-s0 | z6 | 4.000 | 4 | 0.113 | 0.997 | 0.000 | 4.398 | 297.482 | 1754 | 12204 | 262.970 | 2640.057 |
| item4-yahoo-pc2000-s0 | z6 | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 4.615 | 309.791 | 1754 | 12204 | 265.651 | 2640.057 |

### tau-hat: cheap solves against the full bisection, tau_item4-yahoo-pcby-n-s0.csv (worst over query sets and kappa; evals and times means)

| index | rule | start_a | maxit | max_abs_err | within_1e4 | cut_flips | iters | tail_evals | tail_evals_max | full_evals | us_numpy | us_full_numpy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| item4-yahoo-pcby-n-s0 | all | 2.000 | 3 | 0.022 | 0.712 | 0.000 | 3.000 | 2031.000 | 2031 | 24372 | 247.960 | 2609.146 |
| item4-yahoo-pcby-n-s0 | all | 2.000 | 4 | 0.001 | 0.992 | 0.000 | 3.996 | 2705.066 | 2708 | 24372 | 326.932 | 2609.146 |
| item4-yahoo-pcby-n-s0 | all | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.814 | 3259.078 | 4739 | 24372 | 557.852 | 2609.146 |
| item4-yahoo-pcby-n-s0 | all | 4.000 | 3 | 0.496 | 0.964 | 0.000 | 2.996 | 2028.292 | 2031 | 24372 | 247.143 | 2609.146 |
| item4-yahoo-pcby-n-s0 | all | 4.000 | 4 | 0.180 | 0.995 | 0.000 | 3.818 | 2584.560 | 2708 | 24372 | 332.147 | 2609.146 |
| item4-yahoo-pcby-n-s0 | all | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 3.984 | 2697.168 | 5416 | 24372 | 297.694 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top128 | 2.000 | 3 | 0.022 | 0.710 | 0.000 | 3.000 | 384.000 | 384 | 24372 | 126.458 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top128 | 2.000 | 4 | 0.001 | 0.984 | 0.000 | 3.996 | 511.445 | 512 | 24372 | 179.176 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top128 | 2.000 | 8 | 0.001 | 0.988 | 0.000 | 4.817 | 616.576 | 896 | 24372 | 153.322 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top128 | 4.000 | 3 | 0.496 | 0.964 | 0.000 | 2.996 | 383.488 | 384 | 24372 | 106.942 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top128 | 4.000 | 4 | 0.180 | 0.987 | 0.000 | 3.818 | 488.661 | 512 | 24372 | 129.771 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top128 | 4.000 | 8 | 0.001 | 0.988 | 0.000 | 3.984 | 509.995 | 1024 | 24372 | 131.714 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top32 | 2.000 | 3 | 0.024 | 0.616 | 0.000 | 3.000 | 96.000 | 96 | 24372 | 94.297 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top32 | 2.000 | 4 | 0.007 | 0.732 | 0.000 | 3.998 | 127.936 | 128 | 24372 | 104.367 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top32 | 2.000 | 8 | 0.007 | 0.736 | 0.000 | 4.867 | 155.755 | 224 | 24372 | 127.468 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top32 | 4.000 | 3 | 0.496 | 0.730 | 0.000 | 2.996 | 95.872 | 96 | 24372 | 90.720 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top32 | 4.000 | 4 | 0.180 | 0.735 | 0.000 | 3.819 | 122.197 | 128 | 24372 | 106.998 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top32 | 4.000 | 8 | 0.007 | 0.736 | 0.000 | 3.993 | 127.787 | 256 | 24372 | 108.617 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top64 | 2.000 | 3 | 0.022 | 0.694 | 0.000 | 3.000 | 192.000 | 192 | 24372 | 115.367 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top64 | 2.000 | 4 | 0.002 | 0.911 | 0.000 | 3.998 | 255.851 | 256 | 24372 | 131.768 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top64 | 2.000 | 8 | 0.002 | 0.915 | 0.000 | 4.832 | 309.269 | 448 | 24372 | 141.804 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top64 | 4.000 | 3 | 0.496 | 0.909 | 0.000 | 2.996 | 191.744 | 192 | 24372 | 92.411 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top64 | 4.000 | 4 | 0.180 | 0.914 | 0.000 | 3.818 | 244.352 | 256 | 24372 | 128.707 | 2609.146 |
| item4-yahoo-pcby-n-s0 | top64 | 4.000 | 8 | 0.002 | 0.915 | 0.000 | 3.986 | 255.104 | 512 | 24372 | 116.042 | 2609.146 |
| item4-yahoo-pcby-n-s0 | z6 | 2.000 | 3 | 0.022 | 0.712 | 0.000 | 3.000 | 960.042 | 2031 | 24372 | 190.108 | 2609.146 |
| item4-yahoo-pcby-n-s0 | z6 | 2.000 | 4 | 0.001 | 0.992 | 0.000 | 3.996 | 1278.182 | 2708 | 24372 | 248.748 | 2609.146 |
| item4-yahoo-pcby-n-s0 | z6 | 2.000 | 8 | 0.000 | 1.000 | 0.000 | 4.814 | 1521.164 | 4508 | 24372 | 304.452 | 2609.146 |
| item4-yahoo-pcby-n-s0 | z6 | 4.000 | 3 | 0.496 | 0.964 | 0.000 | 3.950 | 369.762 | 2230 | 24372 | 166.285 | 2609.146 |
| item4-yahoo-pcby-n-s0 | z6 | 4.000 | 4 | 0.180 | 0.995 | 0.000 | 4.774 | 430.856 | 2544 | 24372 | 185.804 | 2609.146 |
| item4-yahoo-pcby-n-s0 | z6 | 4.000 | 8 | 0.000 | 1.000 | 0.000 | 4.940 | 442.997 | 2544 | 24372 | 171.944 | 2609.146 |
