# item4w3_exact_glove: exact modes, glove, 5 passes kept, 200 queries a slot

Identity with today: stop|item|knn10 200/200, stop|item|thr10 200/200, stop|item|thr100 200/200

| kind | mode | arm | ms (robust) | time / today [per-pass range] |
|---|---|---|---|---|
| item | knn10 | today | 18.4296 | 1.000 [1.000, 1.000] |
| item | knn10 | stop | 19.6694 | 1.067 [0.985, 1.125] |
| item | thr10 | today | 16.1902 | 1.000 [1.000, 1.000] |
| item | thr10 | stop | 16.9559 | 1.047 [0.989, 1.080] |
| item | thr100 | today | 20.0153 | 1.000 [1.000, 1.000] |
| item | thr100 | stop | 19.2866 | 0.964 [0.925, 1.122] |
