# item4w3_exact_glove: exact modes, glove, 5 passes kept, 200 queries a slot

Identity with today: stop|item|knn10 200/200, stop|item|thr10 200/200, stop|item|thr100 200/200

| kind | mode | arm | ms (robust) | time / today [per-pass range] |
|---|---|---|---|---|
| item | knn10 | today | 20.3882 | 1.000 [1.000, 1.000] |
| item | knn10 | stop | 20.9126 | 1.026 [0.977, 1.088] |
| item | thr10 | today | 17.9171 | 1.000 [1.000, 1.000] |
| item | thr10 | stop | 17.9009 | 0.999 [0.895, 1.063] |
| item | thr100 | today | 21.7559 | 1.000 [1.000, 1.000] |
| item | thr100 | stop | 21.5191 | 0.989 [0.870, 1.161] |
