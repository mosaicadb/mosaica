# item6-stream-exact-item6-glove_pcby-n_s0: exact modes, glove, 3 passes kept, 200 queries a slot

Identity with heap: top|item|knn10 200/200, top|item|thr10 200/200, top|item|thr100 200/200, top|item|approx3.5 200/200, top|item|approx4.5 200/200, top|item|approx6 200/200

| kind | mode | arm | ms (robust) | time / heap [per-pass range] |
|---|---|---|---|---|
| item | knn10 | heap | 22.4943 | 1.000 [1.000, 1.000] |
| item | knn10 | top | 22.6539 | 1.007 [0.943, 1.050] |
| item | thr10 | heap | 20.9129 | 1.000 [1.000, 1.000] |
| item | thr10 | top | 20.3637 | 0.974 [0.940, 0.974] |
| item | thr100 | heap | 24.1933 | 1.000 [1.000, 1.000] |
| item | thr100 | top | 23.9877 | 0.992 [0.925, 1.028] |
