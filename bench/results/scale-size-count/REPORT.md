# scale-size-count: threshold queries with a fixed answer size

LIMINAL (default fit, in memory, the saved index reopened), milliseconds per query: the median over the kind's 100 queries of each query's median of 5 repetitions, one thread on one pinned core. Each query's threshold is the midpoint between its m-th and (m+1)-th similarity over the corpus (`prep_scale.add_counts`), so it answers m rows at every size; `n/a` where the corpus holds no more than m rows. The fixed-share rows are the scale-size suite's, for comparison. The slope is d log(time) / d log(N) between the first and last size a line has (1 = linear in N).

![scale_size_count](scale_size_count.png)

| query kind | answer | 0.482M | 0.965M | 1.93M | 4.82M | 9.65M | slope (log-log, first to last size) |
|---|---|---|---|---|---|---|---|
| text | 1,000 rows | 13.7 | 25.7 | 47.8 | 103 | 194 | 0.89 |
| text | 25,000 rows | 21.8 | 37.8 | 65.2 | 136 | 249 | 0.81 |
| text | 50,000 rows | 26.1 | 43.7 | 73.5 | 148 | 267 | 0.78 |
| text | 100,000 rows | 31.3 | 50.9 | 83.9 | 171 | 293 | 0.75 |
| text | 500,000 rows | n/a | 71.6 | 123 | 237 | 389 | 0.73 (from 0.965M) |
| text | 0.01% of the corpus | 11.2 | 22.5 | 44.2 | 102 | 200 | 0.96 |
| text | 1% of the corpus | 16.5 | 34.1 | 66 | 154 | 301 | 0.97 |
| image | 1,000 rows | 7.99 | 15.1 | 24.6 | 46.5 | 76.9 | 0.76 |
| image | 25,000 rows | 15.5 | 26.7 | 45.7 | 84.6 | 142 | 0.74 |
| image | 50,000 rows | 18.1 | 31.2 | 51.8 | 98.4 | 164 | 0.74 |
| image | 100,000 rows | 20.1 | 36.2 | 59.3 | 113 | 192 | 0.75 |
| image | 500,000 rows | n/a | 47.6 | 84.4 | 163 | 273 | 0.76 (from 0.965M) |
| image | 0.01% of the corpus | 5.22 | 10.8 | 18.8 | 42.6 | 78 | 0.90 |
| image | 1% of the corpus | 11.8 | 23.2 | 44.2 | 102 | 198 | 0.94 |

## Builds

LIMINAL per size: build seconds on 8 threads / the build's peak RSS, GiB / the memory the query process holds after its queries, GiB / the index's size on disk, GiB (as in results/scale-size/REPORT.md).

| system | 0.482M | 0.965M | 1.93M | 4.82M | 9.65M |
|---|---|---|---|---|---|
| vexact | 56 / 1.69 / 0.91 / 1.06 | 85 / 2.77 / 1.59 / 2.13 | 145 / 5.02 / 2.97 / 4.27 | 315 / 11.69 / 6.55 / 10.62 | 612 / 22.65 / 12.84 / 21.17 |
