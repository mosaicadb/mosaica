# Gate B: rows as routers on real data. Notebook

Less-work track, gate B, 24 November 2026. What was run, in order, and what went wrong. Results are in `RESULTS.md`.
Every count here is of an **idealised reader** (whole clusters read with exact float32 scores, exact σ_c(q) from the
cluster's own scores, recall read off the curve "the same number of clusters for every query"), not of the library's
reader.

## 0. The bars, quoted before the runs

From `proposals/05-proximity-colocation.md` §1.7 and §2.7, copied before any full run:

- Coverage (§1.7, item 1): "**Bar: the list's coverage is at least 1.3 times the static order's at J = 8 and J = 32 on
  held-out in-distribution queries of two of the three datasets.** If it is below 1.0, the direction is dead for that
  data and Direction 2's model does not describe it."
- Oracle replay (§1.7, item 2): "**Bar: at least 1.25 times fewer rows at recall 0.95**, above the 8 to 15% that three
  seeds and 1,000 queries resolve." The coordinator applies the same bar to the causal replay, which is the one that
  counts.
- Exponent (§2.7, item 2): "**Bar: its fitted exponent is below the static order's by at least 0.1 on two datasets**".

The causal policy was fixed before the full runs and is not tuned afterwards (variants are reported, all of them):

- *main causal policy* `list_J{J}`: the running best 10 rows R of the clusters read (exact). Every row of R is followed:
  its list is looked up once (one lookup) and votes, for each unread cluster, the number of its J nearest rows in that
  cluster (clusters other than its own). Votes of rows that leave R are withdrawn. The next read is the unread cluster
  with most votes if it has at least one vote (ties by static rank), else the next unread cluster of the static order
  μ_c + ψ*σ_c, ψ* the best static ψ at recall 0.95 on the same partition. J = 8, 16, 32.
- *oracle* `oracle_J{J}`: the same, but only rows of R that are true answers are followed (a found true answer is
  always in R).
- *variants* at J = 32 (pc 2000 only): `v2`, `v3` (a named cluster jumps the static order only with at least 2 or 3
  votes: the "switch back" rule); `m1`, `m3` (follow only the best 1 or 3 rows of R); `E2` (each row stores only its
  2 most-named foreign clusters with counts; also `list_J8_E2`); `alt` (alternate: named cluster on odd steps, static
  on even); `mixb1`, `mixb3` (the toy's rule of `coloc_sim2.py`: (static share + β·normalised votes)/n_c).
- *static*: μ_c (ψ = 0) and μ_c + ψσ_c for ψ ∈ {0, 1, 2, 3, 4, 6}; "static best" is the best ψ at each recall target.
- *clairvoyant*: N_c/n_c.

## 1. The engine (`routers_test.py`)

Written once and used for every measurement here, so the portable script the owner asked for is the code that produced
these numbers. Per query kind it makes one pass over the corpus per batch of queries and stores, per partition, μ_c
and σ_c(q) of every cluster (exact, from the cluster's own scores) and the 10 best rows of every cluster with their
scores; the running best 10 of any set of read clusters is exact from these. Lists are the 32 exact nearest rows
(brute force), seeded from prep's `nbr.npz` and computed lazily for the rows the readers follow (replay, collect
missing rows, compute, replay those queries again until none is missing).

Checks before the full runs (glove, pc 2000 seed 0, queries 0, 7, 42): per-cluster best 10, μ_c and σ_c equal brute
force; my truth equals prep's on 100 queries; my exact lists equal prep's `nbr.npz` on 5 rows.

A first smoke run (glove, 100 queries, pc 2000, seed 0) was killed by the kernel for memory: the brute-force list
search concatenated full score blocks (about 4 GB with prep's LAION job also resident). Fixed by keeping only each
block's best 33 before merging and by `--mem-gb 1.5`. The second smoke run worked (18 s); its numbers (100 queries,
one seed) are not used.

## 2. Runs

### 2.1 Glove (1,183,514 x 100, 1,000 held-out item queries), all cluster sizes, three seeds

`run_main.sh glove item=...`: pc 2000 with every variant, then pc 1000, 4000, 8000 with the main arms. The first
attempt died after seed 0 because the output directory was not created after I split `--work` from `--out`; fixed,
rerun from the cached scoring pass. A clean negative on every arm (RESULTS.md). The oracle at J = 8 ties the static
order (1.01 to 1.05); every other list arm reads more rows.

### 2.2 The portable script `routers_test.py` (owner's deliverable) — exists, tested

The engine above is the portable script: one file, numpy only (faiss is not needed: truth and lists are numpy matrix
products in chunks), no imports from the repository and no paths of this machine. Options as requested: `--corpus`
(f16 or f32, memory-mapped, normalised by the script in chunks into `--work`), `--queries label=path` (repeatable),
`--truth label=path` (ids, e.g. the bench's `order*.npy`; ignored with `--rows`), `--rows N` (prefix, or with
`--rows-seed` the first N of one seeded permutation, so sizes are nested), `--per-cluster` (default 2000, repeatable),
`--seeds` (3), `--list-len` (8,16,32), `--k` (10), `--threads` (1; set before numpy is imported), `--mem-gb`,
`--out`. The k-means is the library's `kmeans` copied verbatim, fitted on a 200,000-row sample with the rng seeded
`1000·pc + seed`, as prep.py does. The causal policy's parameters are options (`--vmin`, `--m`, `--E`;
`--variants` runs the whole variant set); `--list-source local:P` builds lists from the row's P nearest clusters only.
Lists are computed lazily for the rows the readers follow (stated in the header). Outputs: `replay.csv` (one row per
query kind, cluster size, seed, reader and recall target: rows, clusters, centres scored, list lookups, footprint,
κ_co), `coverage.csv`, `timing.csv` (reference reader, arms interleaved, 3 passes, ratio to static best with
min–max) and `summary.txt` with the two bars and pass/fail.

Tests, all from the command line:

1. **Clean directory, yahoo, defaults** (the acceptance test). In an empty directory holding only a copy of the script:

       taskset -c 1 python3 routers_test.py --corpus /home/user/liminal-data/prep/yahoo/corpus.npy \
           --queries item=/home/user/liminal-data/prep/yahoo/q_item.npy --out yahoo_clean --mem-gb 1.5

   13 min 11 s wall on a core shared with two other jobs (4 min 5 s user). Its own k-means reproduced prep's
   partitions: seeds 0 and 1 identical, seed 2 with 99.6% of rows in the same cluster (prep ran 4 BLAS threads; the
   difference is rounding). Its numbers agree with the main yahoo run below. Full log and output:
   `out/portable_yahoo_clean_run.log`, `out/portable_yahoo_clean_summary.txt`, `out/portable_yahoo_clean_replay.csv`.
2. f16 corpus (100k rows of yahoo times 3, stored f16), f64 queries times 2, `--rows 60000 --rows-seed 5`, two
   cluster sizes, two seeds, `--mem-gb 0.5` and `0.1` (the second puts the timing copy on disk): ran, 35 s.
3. `--truth item=order_test.npy` (prep's ids for 100 queries): ran.

Header gives what it tests, the idealised reader, the measured cost terms and the extrapolation to 10M (6 to 8 hours
on one core with exact lazy lists, two kinds and three seeds), and an example in the bench layout. After the test I
changed only the header text, the timing copy (in the corpus dtype, memory-mapped when large: a float32 copy of 10M x
512 would not fit) and reran test 2.

### 2.3 Yahoo (677,305 x 384, 1,000 held-out item queries), all cluster sizes, three seeds

`run_main.sh yahoo item=...`, as glove. No failures. Lists lose or tie at recall 0.9 and 0.95; at recall 0.99 every
list arm gains 1.2 to 1.5 times (the alternating variant 1.49). Not the bar's recall, but recorded.

### 2.4 LAION (999,448 x 512, 1,000 held-out images and 1,000 captions), all cluster sizes, three seeds

`run_main.sh laion image=... text=...`. Exact lists for about 9,800 answer rows per kind (126 s each, about 13 ms a
row on an idle core) plus 2,000 to 3,000 followed rows per seed. The reference-reader timings of this run have wide
min–max (down to 0.4 in single passes): something else ran on core 1 during some passes; the medians are kept, the
ranges reported.

### 2.5 Extras (`extras.py`)

- `pairs`: per dataset and kind, the mean cosine of two answer rows against τ_k² (Proposition 1.3), D4's least cosine
  from the top 1 to the rest of the top 10 and the rows within it (200 queries), the own-cluster share of an answer
  row's 10 nearest rows at pc 2000, the share of the other 9 answers inside the top-1's 32 nearest rows, and ϱ_c(q, x)
  (x the top-1 answer, c the other footprint clusters, pc 2000 seed 0, 200 queries).
- `storage`: exact lists of 2,000 random corpus rows (not answer rows: storage is paid by every row); distinct foreign
  clusters named at each J and cluster size; bytes a row under a stated layout; the exact list cost a row.
- `localrecall`: lists from the row's own and nearest P − 1 clusters (P = 2, 4, 8, pc 2000 seed 0) against exact.
- `steer`: `sim_planted.py`'s rule on the real partitions (pc 2000, 3 seeds, all queries).

### 2.6 Local lists (item 6)

`routers_test.py --list-source local:P` (P = 2, 4, 8 on glove and yahoo; 4, 8 on LAION images; pc 2000, three seeds,
J = 8 and 32, no timing), sharing the main runs' scoring pass. Each partition gets its own local lists (the P nearest
clusters of that partition). On LAION each P took about 25 min: the local search gathers P x 2,000 rows from the
memory-mapped corpus for every row; acceptable, not optimised. Table by `local_table.py` (`out/local_lists.md`).
Local lists lose *less* than exact ones in most cells, because they name fewer and nearer clusters, so they override
the static order less often: the same pattern as the variants (§2.3 of RESULTS).

### 2.7 Exponent (item 4)

`run_scale.sh`: LAION, nested subsamples of 125k, 250k, 500k (first N of one seeded permutation of the corpus), with
the full 999,448 taken from the main run (prep's partitions are the same k-means at that N). Truth recomputed by
the scoring pass, k-means by `fit_partition` (prep's rule: K = round(N/2000), 200,000-row sample, seed 1000·pc + s);
at 125k the k-means sample is the whole corpus. Lists exact within each subsample, computed lazily. Fit by
`fit_exponent.py`.
