# scale-size-test: query time against corpus size

Milliseconds per query (median over the kind's 100 queries of each query's median of 5 repetitions), one thread on one pinned core. Approximate k-NN: each system's fastest grid point whose mean recall@10 over those queries reaches the target; `n/r (0.97)` = not reached, best mean recall in brackets. The slope is d log(time) / d log(N) between the smallest and the largest size (1 = linear in N).

![scale_size](scale_size.png)

| query kind | measure | system | 0.02M | 0.05M | slope (log-log, first to last) |
|---|---|---|---|---|---|
| text | approximate k-NN, recall 0.9 | LIMINAL | 0.163 | 0.169 | 0.04 |
| text | approximate k-NN, recall 0.9 | faiss HNSW | 0.0665 | 0.097 | 0.41 |
| text | approximate k-NN, recall 0.9 | pynndescent | 0.0522 | 0.0478 | -0.10 |
| text | approximate k-NN, recall 0.9 | faiss IVF-PQ fast scan | 0.0957 | 0.119 | 0.24 |
| text | approximate k-NN, recall 0.95 | LIMINAL | 0.163 | 0.23 | 0.38 |
| text | approximate k-NN, recall 0.95 | faiss HNSW | 0.116 | 0.131 | 0.13 |
| text | approximate k-NN, recall 0.95 | pynndescent | 0.0679 | 0.0786 | 0.16 |
| text | approximate k-NN, recall 0.95 | faiss IVF-PQ fast scan | 0.121 | 0.151 | 0.25 |
| text | approximate k-NN, recall 0.99 | LIMINAL | 0.234 | 0.362 | 0.48 |
| text | approximate k-NN, recall 0.99 | faiss HNSW | 0.446 | 0.561 | 0.25 |
| text | approximate k-NN, recall 0.99 | pynndescent | 0.136 | 0.177 | 0.29 |
| text | approximate k-NN, recall 0.99 | faiss IVF-PQ fast scan | 0.197 | 0.239 | 0.21 |
| text | exact k-NN, k = 10 | LIMINAL | 0.843 | 1.69 | 0.76 |
| text | threshold, 0.01% answer | LIMINAL | 0.526 | 1.13 | 0.84 |
| text | threshold, 1% answer | LIMINAL | 0.696 | 1.76 | 1.01 |
| image | approximate k-NN, recall 0.9 | LIMINAL | 0.09 | 0.105 | 0.17 |
| image | approximate k-NN, recall 0.9 | faiss HNSW | 0.0411 | 0.0478 | 0.16 |
| image | approximate k-NN, recall 0.9 | pynndescent | 0.0244 | 0.0248 | 0.02 |
| image | approximate k-NN, recall 0.9 | faiss IVF-PQ fast scan | 0.0792 | 0.0851 | 0.08 |
| image | approximate k-NN, recall 0.95 | LIMINAL | 0.102 | 0.141 | 0.36 |
| image | approximate k-NN, recall 0.95 | faiss HNSW | 0.0509 | 0.0573 | 0.13 |
| image | approximate k-NN, recall 0.95 | pynndescent | 0.0269 | 0.0293 | 0.09 |
| image | approximate k-NN, recall 0.95 | faiss IVF-PQ fast scan | 0.0805 | 0.113 | 0.37 |
| image | approximate k-NN, recall 0.99 | LIMINAL | 0.151 | 0.284 | 0.69 |
| image | approximate k-NN, recall 0.99 | faiss HNSW | 0.104 | 0.123 | 0.19 |
| image | approximate k-NN, recall 0.99 | pynndescent | 0.0544 | 0.0619 | 0.14 |
| image | approximate k-NN, recall 0.99 | faiss IVF-PQ fast scan | 0.139 | 0.171 | 0.22 |
| image | exact k-NN, k = 10 | LIMINAL | 0.583 | 1.08 | 0.68 |
| image | threshold, 0.01% answer | LIMINAL | 0.35 | 0.774 | 0.87 |
| image | threshold, 1% answer | LIMINAL | 0.547 | 1.27 | 0.92 |

## Builds

Build time on 8 threads (cores 0-7); peak RSS of the build process (and its children: vexact's fit.py); index: what the system holds to answer (vexact: its work directory on disk, fit and saved index; faiss: vectors and graph or codes; pynndescent: f32 vectors and search graph); resident: the query process's RSS after the build.

| system | build | 0.02M: s / peak GiB / index GiB / resident GiB | 0.05M: s / peak GiB / index GiB / resident GiB |
|---|---|---|---|
| faiss-hnsw | default | 1 / 0.12 / 0.021 / 0.08 | 2 / 0.24 / 0.054 / 0.15 |
| faiss-ivfpqfs | default | 1 / 0.14 / 0.021 / 0.1 | 1 / 0.26 / 0.054 / 0.17 |
| pynndescent | n_neighbors=40,leaf_size=25,pruning_degree_multiplier=1.5,diversify_prob=1.0 | 22 / 0.70 / 0.040 / 0.47 | 22 / 0.87 / 0.100 / 0.57 |
| pynndescent | n_neighbors=80,leaf_size=30,pruning_degree_multiplier=2.0,diversify_prob=0.25 | 21 / 1.08 / 0.045 / 0.47 | 25 / 1.27 / 0.113 / 0.6 |
| vexact | default | 12 / 0.56 / 0.045 / 0.22 | 15 / 0.68 / 0.111 / 0.33 |
