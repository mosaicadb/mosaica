# item6-stream-exact-item6-laion_pc1000_s0: exact modes, laion, 3 passes kept, 200 queries a slot

Identity with heap: top|image|knn10 200/200, top|image|thr10 200/200, top|image|thr100 200/200, top|image|approx3.5 200/200, top|image|approx4.5 200/200, top|image|approx6 200/200, top|text|knn10 200/200, top|text|thr10 200/200, top|text|thr100 200/200, top|text|approx3.5 200/200, top|text|approx4.5 200/200, top|text|approx6 200/200

| kind | mode | arm | ms (robust) | time / heap [per-pass range] |
|---|---|---|---|---|
| image | knn10 | heap | 19.1975 | 1.000 [1.000, 1.000] |
| image | knn10 | top | 19.3185 | 1.006 [0.972, 1.074] |
| image | thr10 | heap | 16.7197 | 1.000 [1.000, 1.000] |
| image | thr10 | top | 16.5649 | 0.991 [0.959, 1.054] |
| image | thr100 | heap | 21.2023 | 1.000 [1.000, 1.000] |
| image | thr100 | top | 20.8420 | 0.983 [0.956, 1.013] |
| text | knn10 | heap | 41.4742 | 1.000 [1.000, 1.000] |
| text | knn10 | top | 41.2015 | 0.993 [0.953, 1.049] |
| text | thr10 | heap | 37.5528 | 1.000 [1.000, 1.000] |
| text | thr10 | top | 36.9139 | 0.983 [0.947, 1.017] |
| text | thr100 | heap | 39.1177 | 1.000 [1.000, 1.000] |
| text | thr100 | top | 39.1990 | 1.002 [0.961, 1.026] |
