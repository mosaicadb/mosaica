# scale-size-test: query time against corpus size

Milliseconds per query (median over the kind's 100 queries of each query's median of 5 repetitions), one thread on one pinned core. Approximate k-NN: each system's fastest grid point whose mean recall@10 over those queries reaches the target; `n/r (0.97)` = not reached, best mean recall in brackets. The slope is d log(time) / d log(N) between the smallest and the largest size (1 = linear in N).

![scale_size](scale_size.png)

| query kind | measure | system | 0.02M | 0.05M | slope (log-log, first to last) |
|---|---|---|---|---|---|
| text | approximate k-NN, recall 0.9 | LIMINAL | 0.163 | 0.168 | 0.03 |
| text | approximate k-NN, recall 0.9 | faiss HNSW | 0.0786 | 0.101 | 0.27 |
| text | approximate k-NN, recall 0.9 | pynndescent | 0.0445 | 0.0509 | 0.15 |
| text | approximate k-NN, recall 0.9 | faiss IVF-PQ fast scan | 0.0943 | 0.118 | 0.25 |
| text | approximate k-NN, recall 0.95 | LIMINAL | 0.163 | 0.231 | 0.38 |
| text | approximate k-NN, recall 0.95 | faiss HNSW | 0.128 | 0.134 | 0.05 |
| text | approximate k-NN, recall 0.95 | pynndescent | 0.0751 | 0.0791 | 0.06 |
| text | approximate k-NN, recall 0.95 | faiss IVF-PQ fast scan | 0.121 | 0.153 | 0.25 |
| text | approximate k-NN, recall 0.99 | LIMINAL | 0.245 | 0.347 | 0.38 |
| text | approximate k-NN, recall 0.99 | faiss HNSW | 0.491 | 0.559 | 0.14 |
| text | approximate k-NN, recall 0.99 | pynndescent | 0.268 | 0.356 | 0.31 |
| text | approximate k-NN, recall 0.99 | faiss IVF-PQ fast scan | 0.199 | 0.233 | 0.17 |
| text | exact k-NN, k = 10 | LIMINAL | 0.834 | 1.62 | 0.72 |
| text | threshold, 0.01% answer | LIMINAL | 0.52 | 1.11 | 0.82 |
| text | threshold, 1% answer | LIMINAL | 0.705 | 1.71 | 0.97 |
| image | approximate k-NN, recall 0.9 | LIMINAL | 0.0914 | 0.103 | 0.13 |
| image | approximate k-NN, recall 0.9 | faiss HNSW | 0.0366 | 0.0522 | 0.39 |
| image | approximate k-NN, recall 0.9 | pynndescent | 0.0209 | 0.0244 | 0.17 |
| image | approximate k-NN, recall 0.9 | faiss IVF-PQ fast scan | 0.064 | 0.0869 | 0.34 |
| image | approximate k-NN, recall 0.95 | LIMINAL | 0.102 | 0.142 | 0.36 |
| image | approximate k-NN, recall 0.95 | faiss HNSW | 0.0558 | 0.0609 | 0.09 |
| image | approximate k-NN, recall 0.95 | pynndescent | 0.0265 | 0.031 | 0.17 |
| image | approximate k-NN, recall 0.95 | faiss IVF-PQ fast scan | 0.0757 | 0.112 | 0.43 |
| image | approximate k-NN, recall 0.99 | LIMINAL | 0.155 | 0.271 | 0.61 |
| image | approximate k-NN, recall 0.99 | faiss HNSW | 0.119 | 0.127 | 0.07 |
| image | approximate k-NN, recall 0.99 | pynndescent | 0.0643 | 0.0687 | 0.07 |
| image | approximate k-NN, recall 0.99 | faiss IVF-PQ fast scan | 0.143 | 0.172 | 0.20 |
| image | exact k-NN, k = 10 | LIMINAL | 0.585 | 1.06 | 0.65 |
| image | threshold, 0.01% answer | LIMINAL | 0.347 | 0.763 | 0.86 |
| image | threshold, 1% answer | LIMINAL | 0.547 | 1.22 | 0.87 |

## Builds

Per system and size: build seconds on 8 threads (cores 0-7) / the build's peak RSS in GiB (the larger of the process's and its children's, vexact's fit.py; it includes the pages of the memory-mapped corpus file the build read, about 1 GiB per million rows) / the memory the query process holds once its queries have run, GiB: anonymous memory plus the resident pages of files mapped from its work directory (vexact maps its saved index), the mapped corpus excluded (for rows from before that was recorded, the same just after the build) / the index's size, GiB (vexact: its work directory on disk, the fit's Xs.npy and the saved index; faiss: vectors and graph or codes, computed; pynndescent: its f32 vectors and search graph).

| system | build | 0.02M | 0.05M |
|---|---|---|---|
| faiss-hnsw | default | 1 / 0.12 / 0.05 / 0.02 | 2 / 0.24 / 0.08 / 0.05 |
| faiss-ivfpqfs | default | 0 / 0.14 / 0.06 / 0.02 | 2 / 0.27 / 0.1 / 0.05 |
| pynndescent | NN-40 | 21 / 0.70 / 0.34 / 0.04 | 21 / 0.87 / 0.41 / 0.10 |
| pynndescent | NN-80-accurate | 21 / 1.08 / 0.34 / 0.04 | 24 / 1.27 / 0.43 / 0.11 |
| vexact | default | 13 / 0.56 / 0.14 / 0.04 | 15 / 0.68 / 0.16 / 0.11 |
