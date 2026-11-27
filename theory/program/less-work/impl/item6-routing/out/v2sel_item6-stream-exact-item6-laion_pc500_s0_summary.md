# item6-stream-exact-item6-laion_pc500_s0: exact modes, laion, 3 passes kept, 200 queries a slot

Identity with heap: top|image|knn10 200/200, top|image|thr10 200/200, top|image|thr100 200/200, top|image|approx3.5 200/200, top|image|approx4.5 200/200, top|image|approx6 200/200, top|text|knn10 200/200, top|text|thr10 200/200, top|text|thr100 200/200, top|text|approx3.5 200/200, top|text|approx4.5 200/200, top|text|approx6 200/200

| kind | mode | arm | ms (robust) | time / heap [per-pass range] |
|---|---|---|---|---|
| image | knn10 | heap | 24.2480 | 1.000 [1.000, 1.000] |
| image | knn10 | top | 23.9257 | 0.987 [0.992, 1.001] |
| image | thr10 | heap | 22.0680 | 1.000 [1.000, 1.000] |
| image | thr10 | top | 22.0437 | 0.999 [0.931, 1.057] |
| image | thr100 | heap | 27.3901 | 1.000 [1.000, 1.000] |
| image | thr100 | top | 27.3052 | 0.997 [0.977, 0.989] |
| text | knn10 | heap | 49.3905 | 1.000 [1.000, 1.000] |
| text | knn10 | top | 49.1854 | 0.996 [0.949, 1.012] |
| text | thr10 | heap | 43.8333 | 1.000 [1.000, 1.000] |
| text | thr10 | top | 43.7493 | 0.998 [0.946, 1.028] |
| text | thr100 | heap | 50.5148 | 1.000 [1.000, 1.000] |
| text | thr100 | top | 49.3877 | 0.978 [0.881, 1.028] |
