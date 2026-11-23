# scale-size: query time against corpus size

Milliseconds per query (median over the kind's 100 queries of each query's median of 5 repetitions), one thread on one pinned core. Approximate k-NN: each system's fastest grid point whose mean recall@10 over those queries reaches the target; `n/r (0.97)` = not reached, best mean recall in brackets. The slope is d log(time) / d log(N) between the smallest and the largest size (1 = linear in N).

![scale_size](scale_size.png)

| query kind | measure | system | 0.482M | 0.965M | 1.93M | 4.82M | 9.65M | slope (log-log, first to last) |
|---|---|---|---|---|---|---|---|---|
| text | approximate k-NN, recall 0.9 | LIMINAL | 0.297 | 0.392 | 0.469 | 0.637 | 1.05 | 0.42 |
| text | approximate k-NN, recall 0.9 | faiss HNSW | 0.169 | 0.213 | 0.417 | 1.03 | 1.13 | 0.63 |
| text | approximate k-NN, recall 0.9 | pynndescent | 0.127 | 0.138 | 0.285 | 0.507 | – |  |
| text | approximate k-NN, recall 0.9 | faiss IVF-PQ fast scan | 0.22 | 0.316 | 0.369 | 0.736 | 2.05 | 0.74 |
| text | approximate k-NN, recall 0.95 | LIMINAL | 0.643 | 0.692 | 0.762 | 1.04 | 1.99 | 0.38 |
| text | approximate k-NN, recall 0.95 | faiss HNSW | 0.377 | 0.389 | 0.876 | 2.4 | 7.91 | 1.02 |
| text | approximate k-NN, recall 0.95 | pynndescent | 0.2 | 0.22 | 0.3 | 0.729 | – |  |
| text | approximate k-NN, recall 0.95 | faiss IVF-PQ fast scan | 0.301 | 0.452 | 0.629 | 1.16 | 2.69 | 0.73 |
| text | approximate k-NN, recall 0.99 | LIMINAL | 1.91 | 2.74 | 6.2 | 8.83 | 13.8 | 0.66 |
| text | approximate k-NN, recall 0.99 | faiss HNSW | 5.71 | 5.41 | 13.5 | 37.2 | 105 | 0.97 |
| text | approximate k-NN, recall 0.99 | pynndescent | 1.3 | 3.97 | 3.5 | 5.59 | – |  |
| text | approximate k-NN, recall 0.99 | faiss IVF-PQ fast scan | 1.08 | 2.7 | 2.31 | 5.29 | 11.8 | 0.80 |
| text | exact k-NN, k = 10 | LIMINAL | 11.8 | 23 | 43 | 97.4 | 188 | 0.92 |
| text | threshold, 0.01% answer | LIMINAL | 11.2 | 22.5 | 44.2 | 102 | 200 | 0.96 |
| text | threshold, 1% answer | LIMINAL | 16.5 | 34.1 | 66 | 154 | 301 | 0.97 |
| image | approximate k-NN, recall 0.9 | LIMINAL | 0.142 | 0.203 | 0.236 | 0.412 | 0.656 | 0.51 |
| image | approximate k-NN, recall 0.9 | faiss HNSW | 0.0686 | 0.0723 | 0.0784 | 0.1 | 0.109 | 0.15 |
| image | approximate k-NN, recall 0.9 | pynndescent | 0.0289 | 0.0321 | 0.0374 | 0.0436 | – |  |
| image | approximate k-NN, recall 0.9 | faiss IVF-PQ fast scan | 0.168 | 0.245 | 0.256 | 0.477 | 1.26 | 0.67 |
| image | approximate k-NN, recall 0.95 | LIMINAL | 0.172 | 0.251 | 0.291 | 0.529 | 1.09 | 0.62 |
| image | approximate k-NN, recall 0.95 | faiss HNSW | 0.0788 | 0.105 | 0.114 | 0.13 | 0.139 | 0.19 |
| image | approximate k-NN, recall 0.95 | pynndescent | 0.0381 | 0.0386 | 0.0467 | 0.0578 | – |  |
| image | approximate k-NN, recall 0.95 | faiss IVF-PQ fast scan | 0.181 | 0.293 | 0.296 | 0.685 | 1.57 | 0.72 |
| image | approximate k-NN, recall 0.99 | LIMINAL | 0.618 | 0.733 | 0.856 | 2.06 | 3.59 | 0.59 |
| image | approximate k-NN, recall 0.99 | faiss HNSW | 0.153 | 0.343 | 0.393 | 0.459 | 0.49 | 0.39 |
| image | approximate k-NN, recall 0.99 | pynndescent | 0.0759 | 0.0935 | 0.109 | 0.118 | – |  |
| image | approximate k-NN, recall 0.99 | faiss IVF-PQ fast scan | 0.318 | 0.482 | 0.697 | 1.28 | 2.83 | 0.73 |
| image | exact k-NN, k = 10 | LIMINAL | 4.79 | 8.5 | 14.8 | 28.8 | 49.9 | 0.78 |
| image | threshold, 0.01% answer | LIMINAL | 5.22 | 10.8 | 18.8 | 42.6 | 78 | 0.90 |
| image | threshold, 1% answer | LIMINAL | 11.8 | 23.2 | 44.2 | 102 | 198 | 0.94 |

## Builds

Per system and size: build seconds on 8 threads (cores 0-7) / the build's peak RSS in GiB (the larger of the process's and its children's, vexact's fit.py; it includes the pages of the memory-mapped corpus file the build read, about 1 GiB per million rows) / the memory the query process holds once its queries have run, GiB: anonymous memory plus the resident pages of files mapped from its work directory (vexact maps its saved index), the mapped corpus excluded (for rows from before that was recorded, the same just after the build) / the index's size, GiB (vexact: its work directory on disk, the fit's Xs.npy and the saved index; faiss: vectors and graph or codes, computed; pynndescent: its f32 vectors and search graph).

| system | build | 0.482M | 0.965M | 1.93M | 4.82M | 9.65M |
|---|---|---|---|---|---|---|
| faiss-hnsw | default | 56 / 1.56 / 0.55 / 0.52 | 126 / 2.84 / 1.09 / 1.03 | 288 / 5.25 / 2.15 / 2.07 | 843 / 10.19 / 5.34 / 5.17 | 1940 / 19.96 / 10.61 / 10.35 |
| faiss-ivfpqfs | default | 11 / 1.64 / 0.61 / 0.52 | 27 / 2.99 / 1.16 / 1.03 | 36 / 5.60 / 2.27 / 2.07 | 138 / 11.73 / 5.61 / 5.17 | 534 / 23.07 / 11.17 / 10.35 |
| pynndescent | NN-40 | 44 / 3.47 / 1.55 / 0.97 | 68 / 6.38 / 2.74 / 1.93 | 123 / 12.21 / 5.2 / 3.87 | 313 / 29.71 / 12.58 / 9.67 | does not fit: killed (SIGKILL: the OOM killer) under a cap of 40G and 2G of swap |
| pynndescent | NN-80-accurate | 72 / 4.24 / 1.71 / 1.09 | 128 / 7.58 / 3.03 / 2.18 | 249 / 14.26 / 5.8 / 4.37 | 628 / 34.33 / 14.02 / 10.93 | does not fit: killed (SIGKILL: the OOM killer) under a cap of 40G and 2G of swap |
| vexact | default | 55 / 1.69 / 0.9 / 1.06 | 84 / 2.75 / 1.53 / 2.13 | 148 / 5.00 / 3.02 / 4.27 | 323 / 11.69 / 6.61 / 10.62 | 620 / 22.97 / 12.89 / 21.17 |
