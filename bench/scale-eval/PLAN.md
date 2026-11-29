# Plan: LIMINAL at 20M and 50M, and out of memory (2026-11-28)

This is a plan for the evaluation, not the evaluation. It sets what will be measured, what has to be built before the
first long run, the order of the work, and the decisions still open (the last section). This machine (12 cores, 47 GB
RAM, 438 GB free on its one disk, WSL2) is for development and for our own picture. The numbers for a paper are rerun
on known EC2 instances, so every step is scripted and records the machine with its results (`bench/machine.py`
already does), and nothing here may depend on this box. Disk timings taken here are provisional because Windows
caches the virtual disk; we note that and do not work around it.

## What is measured

LIMINAL against its competitors at **20M and 50M** vectors on **three datasets**, for **exact k-NN, approximate k-NN
and threshold queries**, each **unfiltered and under filters**, in two memory regimes: everything in memory, and
three tiers of what LIMINAL keeps in memory while the rest stays on disk. LAION and MS MARCO stop at 50M; Deep1B goes
on to 100M, 200M and 1B (its own section below). Nothing in the code may stop at a fixed size (see "Limits past 50M").

Queries follow the suite's existing protocol: one query in flight for every system, on one pinned core, warm figures as the median of 5
repetitions, and under a memory cap one cold query first. Per type:

- exact k-NN at k = 10 and 100;
- threshold queries answering 0.01% and 1% of the visible set;
- approximate k-NN at k = 10, each system at its fastest setting that reaches recall 0.8, 0.9, 0.95 and 0.99.

Filters are none, random 25%, random 1% and region 25%. Region 1% runs only where it is cheap, because small
slowdowns there are not blockers.

## Datasets

The three sets differ where it matters to LIMINAL: dimension (96, 512, 1,024) and how far the queries sit from the
data. Deep1B is where the codes buy least, and it is in the suite for that reason. Deep1B also goes to 100M: it is cheap
there (19 GB of f16, NemoANN's index 82 GB), and NemoANN publishes DEEP-100M results, so our run of NemoANN can be
checked against its authors' numbers before we trust it on the other sets.

| | LAION | Deep1B | MS MARCO v2.1 |
|---|---|---|---|
| vectors | CLIP ViT-B/32 images, 512 dims | GoogLeNet features, 96 dims | Cohere embed-english-v3 passages, 1,024 dims |
| queries | CLIP text (unlike the data) and held-out images | the public 10K query set (like the data) | the 1,677 TREC Deep Learning 2021–23 queries, each with its published top 1,000 over the full corpus (query and passage embeddings differ) |
| source | `deploy.laion.ai`, the first 100 parts, as `prep_scale.py` takes them now | big-ann-benchmarks `base.1B.fbin`; only the first 100M rows are downloaded (38 GB of f32) | Hugging Face `Cohere/msmarco-v2.1-embed-english-v3` (Apache 2.0 embeddings) |
| sizes | 20M and 50M: 20% and 50% of every part's rows, nested | 20M, 50M and 100M: prefixes, nested | a random subset stratified by file, nested |
| f16 corpus at 50M | 51 GB | 10 GB (19 GB at 100M) | 102 GB |
| to check at prep | none | checked 2026-11-29: unit length to f32 rounding | checked 2026-11-29: 113,520,750 rows (the npy headers and the parquet agree; the viewer's 53.2M is stale) |

BigANN (SIFT, 128 dimensions, uint8, L2) is left out. Its value would be comparing with published disk-index numbers
(NemoANN reports BigANN-100M too), but those are L2 results on unnormalised data, and LIMINAL takes angular data only (the fit's only metric). Normalising SIFT would give a
different problem whose numbers compare with nothing published. Its profile (low dimension, queries like the data)
is also Deep1B's. It becomes worth adding if LIMINAL gains L2.

The fit uses the data alone, as by default. A query sample is optional: LAION has its learn sample, but MS MARCO's
queries are too few to split off a fit sample, so it gets none.

The prep generalises `prep_scale.py` to the three sources. It streams each corpus once, writes the f16 corpus, and
keeps per query and per visible set the running top K. That one pass gives the k-NN truth and the thresholds for every
filter (today it computes random 1% only). There is no f64 truth at this scale, so exactness is checked as the scale
suite checks it now: against the streaming f32 truth with the rounding allowance. Correctness is also checked in full
at small scale in phase A.

## Systems

| system | queries | filters | memory | where it runs |
|---|---|---|---|---|
| LIMINAL | all three | any visible set | in memory, or the three tiers | everywhere |
| faiss flat f16, mapped (+ id selector) | exact, threshold | any | mapped file | everywhere (a scan reads 100 GB at 50M on MS MARCO: a few queries only) |
| faiss HNSW f16 + bitmap; ACORN-γ | approximate | any | in memory | where they fit in RAM: Deep at both sizes, LAION at 20M; otherwise "does not fit" |
| faiss IVF-PQ fast scan | approximate | none | in memory | where it fits |
| DiskANN (C++ 0.7, SSD index) | approximate | none | compressed (PQ) codes in memory, graph and vectors on disk | where its index fits on disk (below) |
| NemoANN | approximate | labels named at query time: each visible set is a label on its rows, so one index serves every set | 32-byte PQ codes, a neighbour store (132 B a vector at R_max 32) and a 1% navigation graph in memory; graph and vectors on disk | as DiskANN |
| Qdrant (server, Rust) | approximate | any: each visible set is a value in a payload field with a keyword index, matched in the query, inside its filterable HNSW | vectors (f16) and graph on disk (`on_disk`), quantised vectors in memory, results rescored from the vectors on disk | where its build fits |
| faiss IVF on disk (+ id selector) | approximate | any | centroids in memory, lists on disk | everywhere |

NemoANN (github.com/GyuyeongKim/NemoANN-public, MIT, SoCC 2026) is new to the suite and is the main disk-plus-filter
competitor. It is a modified PipeANN (C++, io_uring) and compares itself against PipeANN with post-filtering,
PipeANN-Filter and filtered DiskANN: at 10% selectivity and recall 0.9 on BigANN-100M it reports 8.0 and 5.0 times
their throughput at 32 threads. PipeANN-Filter needs an index per label set (about 820 GB at 100M), so NemoANN
replaces both. Its filter is a label check made in memory before any read ("graph tunneling"); its README describes
label predicates only, given as files (`.spmat`: a set of labels per row), and a query passes when a row has every
query label. Our visible sets map onto that directly: one label per set, set membership as the rows' labels, and the
query names its set. That costs a small label file, not another index, which is why NemoANN stays although the
label-based filters that need an index per label set (filtered DiskANN, PipeANN-Filter, pgvectorscale) are out
(Joe, 2026-11-28: their extra disk is prohibitive).

Qdrant is the database in the set (Joe, 2026-11-28). It is timed by the search time it reports for each request, as
ACORN's is, so the client round trip is left out. It runs with one search thread pinned to its own core. Its disk
configuration is its documented one for data larger than memory: vectors and graph on disk, quantised vectors in
memory (int8, or binary where the int8 copy exceeds the tier's budget), and rescoring from the vectors on disk. Phase A
checks its build time: an HNSW build at 50M on 12 cores may take many hours.

Its README states L2 only. Our corpora and queries are unit length, where L2 and cosine rank identically, so float
input needs no change; threshold queries it does not serve. Phase A checks:

- whether its Vamana disk index (built by its `prepare.sh`: R 96, L 128, 32-byte PQ at 100M) is one DiskANN 0.7 can
  share, which would halve the disk and the build time. **Measured 2026-11-29: yes**, DiskANN 0.7's disk index loads
  in NemoANN as it is; only the PQ is regenerated (seconds);
- whether its neighbour store is held in memory. **Measured 2026-11-29:** upstream maps it from its file (page cache);
  our patch reads it into anonymous memory. The measured floor is about 195 + 0.04·d bytes a vector plus ~45 MB (PQ
  codes, row maps, navigation graph, labels, a 132 B neighbour store): ~199 B on Deep, 215 B on LAION (10.8 GB at
  50M), 236 B on MS MARCO, ~40 GB at Deep 200M. A tier budget below that is "does not fit" for it;
- our NemoANN run against its published DEEP-100M numbers.

Not in the first pass, and listed so the choice is explicit:

- Starling and SPANN (disk, unfiltered). PipeANN and PipeANN-Filter, which NemoANN's own comparison covers.
- The other databases with disk indexes and filters: LanceDB and Milvus's DiskANN with bitsets.
- Label-based filters that need build-time labels or an index per label set: filtered DiskANN, PipeANN-Filter,
  pgvectorscale's labels (Joe, 2026-11-28: dropped for their extra disk).

## Out of memory: the tiers

LIMINAL's saved index is made of parts (`part_bytes()` names them): keys (row scales), maps (row and entity maps),
the deterministic levels, the randomised levels, the per-cluster tables (clusters), and the full f16 vectors. A tier says which of those parts are held in memory; the rest stay in their files.

| tier | held in memory (locked) | read from disk | memory cap |
|---|---|---|---|
| 0 | everything | nothing | none (the reference) |
| 1 | nothing locked: every part is mapped and the kernel keeps what it chooses | whatever the kernel evicts | run twice, at the tier 2 and tier 3 caps |
| 2 | keys, deterministic levels and clusters | randomised levels and full vectors | the locked bytes plus the heap plus the allowance |
| 3 | keys, deterministic and randomised levels and clusters | full vectors | the locked bytes plus the heap plus the allowance |

Running tier 1 at the tier 2 and 3 caps tests two things at equal memory: whether choosing what to hold beats leaving
it to the kernel, and whether the vectors are truly read from the mapping.

**A cap is a total memory budget, the same for every system.** Each system spends it as it would in deployment, and
the cgroup counts anonymous memory and page cache together:

- DiskANN and NemoANN size their compressed codes (and DiskANN its node cache) to fill it. Their O_DIRECT reads gain
  nothing from the page cache, so they get the budget as memory they hold.
- Qdrant chooses its quantisation to fit, as above.
- Measured memory models (2026-11-29, in `bench/README.md`): DiskANN 15 MB + PQ bytes (+400 B per cached node);
  NemoANN 65 MB + 202 B a row + 1.05 × PQ bytes; Qdrant 20 MB + 158 B a row + 1.16 × codes (d bytes int8, d/8
  binary). At 50M LAION Qdrant's int8 floor is ~38 GB, so at the tier budgets it runs binary. faiss IVF on disk maps
  its lists with MADV_RANDOM, without which a tight cap made it read ~100 GB per ten queries.
- faiss IVF on disk runs under it unchanged.
- The in-memory systems are "does not fit".

**The allowance is 5% of the dataset's raw f16 vectors (N × d × 2 bytes).** It is set before any run, depends on the
dataset alone and not on any system's layout, and at 50M is 2.6 GB on LAION, 0.5 GB on Deep1B and 5.1 GB on MS
MARCO. Because a budget is a total that every system spends its own way, the allowance changes how much memory a tier
has, not who gets the page cache. A sensitivity sweep (20M LAION, allowances of 0%, 1%, 5% and 20%, every system at
each) would show the figure does not favour LIMINAL. It is low priority (Joe, 2026-11-28): run it only after phase D,
if time allows.

Each cell reports:

- milliseconds per query at the recall targets;
- the bytes and the number of reads per query;
- the bytes held in memory;
- the cold first query.

Measured on small synthetic indexes (phase A, 2026-11-28), bytes per row at the default levels:

| part | 96 dims | 512 dims | 1,024 dims |
|---|---|---|---|
| keys (row scales) | 2 | 2 | 2 |
| maps (row and entity maps) | 8 | 8 | 8 |
| deterministic levels (16 and 32 bytes) | 33 | 33 | 33 |
| randomised levels | 53 | 232 | 235 |
| full f16 vectors | 192 | 1,024 | 2,048 |
| heap built at open (always held) | ~48 | ~51 | ~71 |

The maps are read once per answer, 9 to 15 times k by unfiltered approximate k-NN, once per visible row under a sparse
filter, and once per visible entity when a filter is made. So the tiers leave them to the page cache unless a filtered
run shows faults on them. The per-cluster tables (support table and order state) are mapped too and are held in tiers 2 and 3; they are about
74 MB at 20M on LAION. At 50M on LAION the parts come to keys 0.5 GB, deterministic 1.65 GB, randomised 11.6 GB and
heap about 2.6 GB, so tier 3 fits; MS MARCO at 50M is about 14 GB for tier 3. The bench reads the sizes from
`part_bytes()` at each run rather than from this table. Locking needs the memory-lock limit raised (`ulimit -l`
is 64 MiB on this machine; EC2 setups need the same). Indexes sharing one `vectors.bin` (a linked rebuild) share its
page cache, so tier runs use one index at a time.

The library needs one addition for tiers 2 and 3: an open option naming the parts to hold, which reads them into
memory and locks them, exposed through the bindings. Tier 1 needs none, since opening a saved index already maps every
part. The planner prices reads of the full vectors only, so a tier in which code pages fault is unpriced; we note it
and do not fix it for this evaluation.

## Build work before any 20M run

1. **All-Rust build in the bench.** The bench and the ANN-Benchmarks adapter still call `tools/fit.py` and then the
   bindings' rebuild. The Rust path, `v2::create` (partition, fit, encode), exists but the bindings do not expose it.
   Add a create call to the bindings and use it in the bench; Python remains only in the bench harness.
2. **Two-level clustering at scale.** `partition.rs` already has it: coarse cells, fine centres inside each from up to
   200 sample rows per centre, and each row checked against its `cross` nearest cells. Its default is one cell. Set a
   rule for cells and cross by N (around √K cells and 2-3 cells checked), after comparing recall at a fixed psi against
   one level at 1M and 5M.
   **Measured 2026-11-29 (LAION 5M):** the existing two-level scheme cuts the partition from 63 s to 12 s but loses 3-5
   points of recall at psi 3.5, from centres fitted inside each cell (clusters split at cell boundaries). **Agreed with
   Joe:** keep one level's centres (k-means on the same sample, affordable to 1B) and speed up only the assignment:
   group the K centres into ~√K groups, assign each row among its 2-3 nearest groups' centres in one pass, each group
   a cell. Joe: no misassignment tolerated (one stray row widens its cluster's bounds and weakens pruning), so the
   assignment is exact: a cap bound per unchecked group, with a search of any group it cannot rule out; accepted
   only if every row's cluster equals one level's, ties within rounding apart.
   **Outcome (measured 2026-11-29):** the grouped mode was exact but its cap bound pruned almost no groups (rows
   searched ~31 of 32), so it was slower than one level and was removed. Exact k = 1 with a LIMINAL index over the
   centres (Joe's idea) also lost to brute force at every point: 4-5x at K 2,000, 1.5x (LAION) to 5x (Deep) at
   K 7,000-31,600, opening nearly every cluster of centres. **One level stays, exact, at every size.** Measured pass 2
   runs at ~550-580 GFLOP/s on six cores; projected partitions: LAION 50M ~18 min, MS MARCO 50M ~38 min, Deep 200M
   ~22 min, Deep 1B ~3.5 h.
3. **Parallel streaming.** Profile each build phase at 5M (partition read, assignment, cell-file writes; the fit's
   passes; encode; the write of the vectors) and move what is serial onto rayon. The target is a build that grows
   about linearly in N with every core busy. Record the peak memory, which must not grow with N beyond the centres and
   the per-cell sample.
4. **One copy of the vectors.** The index's `vectors.bin`, in row order, is LIMINAL's only lasting copy. The
   partition's cell files are scratch, deleted once the encode is done. The out-of-memory mode reads `vectors.bin`
   directly, so its separate file goes. The corpus file stays while the competitors need it.
5. **The open option for the tiers** (above).

### Limits past 50M

These are recorded here, and are not work for this plan:

- ~~A cluster holds at most 65,536 rows~~: checked 2026-11-29 (branch scale/cluster), there is no such limit. Positions
  inside a cluster are 32-bit everywhere in the library (the 16-bit positions were the sub-clustered prototype's of
  2026-11-15, never adopted). What binds first is the io_uring reader's batch: its buffer offsets are 32-bit and its
  read tags hold 2^24 reads, so one batch reads at most 4 GiB (2.8M rows at 768 dimensions, 22M at 96) in at most
  2^24 reads, and a batch past either stops the query with a message rather than read wrong rows. The index path
  reads one cluster's undecided rows a batch, far below that at 1B (largest cluster ~150,000 rows). A test and
  1M-row runs with clusters past 65,536 rows check it.
- Groups have no cap by N yet.
- More than 4,096 clusters need anchors, which the build supplies by default.

## Disk on this machine

One system's index is on disk at a time, and each work directory is removed after its run. These are estimates;
LIMINAL's sizes are measured in phase A, and DiskANN's are scaled from its measured 6 GB per million at 512
dimensions.

| at 50M | corpus | LIMINAL | DiskANN or NemoANN |
|---|---|---|---|
| Deep1B | 10 GB | ~20 GB | ~41 GB (82 GB at 100M, its README's figure) |
| LAION | 51 GB | ~75 GB | ~300 GB index, ~420 GB while building: at the disk's limit, so run last and alone |
| MS MARCO | 102 GB | ~140 GB | does not fit; 20M only (~200 GB) |

## Order of work

**A. Small scale (1M to 5M, each dataset)**

- the all-Rust bench build;
- the partition rule;
- the parallel profile and fixes;
- one copy of the vectors;
- the open option for the tiers;
- the NemoANN install and adapter, the Qdrant adapter (server under the cgroup, payload index for the sets), faiss
  IVF on disk with the id selector;
- the prep for the three sources, run on small slices;
- full exactness checks against f64 truth.

Gate: build time and peak memory measured at 5M, and the cost per part known.

**B. 20M, each dataset**

Prep, then:

1. in memory;
2. the tiers;
3. the disk competitors;
4. the filters throughout.

**C. 50M**

Deep and LAION in full. MS MARCO without DiskANN and NemoANN. Then Deep at 100M, the run that meets NemoANN's
published numbers.

**D. Report**

Per dataset:

- recall against time;
- time against N;
- the tier figures with bytes read;
- build time, memory and disk.

The same scripts then go to EC2.

## Deep1B past 100M (agreed with Joe, 2026-11-28)

- **200M with competitors, on this machine.** The disk holds it with one index at a time: 38 GB of f16 corpus, LIMINAL
  ~60 GB, NemoANN's index ~165 GB. NemoANN's measured in-memory floor is ~40 GB of the 47 GB (very tight beside the runner).
  Its largest clusters pass 65,536 rows (from about 170M), once thought a limit and not one ("Limits past 50M").
- **1B as LIMINAL alone, on this machine.** It proves the build at scale; the competitors' 1B runs go to EC2.
  - Only LIMINAL fits. NemoANN's Deep-1B index is ~820 GB and its in-memory part ~155 GB. The mapped faiss scan reads
    192 GB a query.
  - Only tier 1 fits. The deterministic levels alone are 32 GB at 1B.
  - The claim that only LIMINAL fits is tested, not assumed. A faiss IVF-PQ index with 16-byte codes (~16 GB at 1B)
    fits in memory and runs beside LIMINAL, approximate only, with its recall ceiling reported. The mapped faiss scan
    runs a few exact queries as the exact reference.
  - It needs the vectors on disk once for the whole build: the download streams f32 straight into the partition's f16
    cell files, and those files become the index's vector store. Disk then needs ~192 GB plus the codes. Today's
    corpus, partition and `vectors.bin` copies would need ~600 GB.
  - Clusters average ~31,600 rows at 1B; there is no 16-bit position limit ("Limits past 50M").
  - Truth: the two-pass binned truth (`bench/scale_truth.py`), cross-checked unfiltered against big-ann-benchmarks'
    published ground truth (L2 on unit vectors ranks as cosine does). Two things are owed before 1B (found by the prep
    agent, 2026-11-29): the truth reads a 192 GB `corpus16.npy` today, which with LIMINAL's vectors would not fit, so
    at 1B it must read LIMINAL's vector store (or the cells) instead; and its single-threaded work outside the
    products would take ~10 h at 1,000 queries, so the queries are split across processes.

## Parked: support-table anchors

Joe, 2026-11-28: anchors should be a representative subset of the cluster centres (ranked free from the query's
q·m), plus anchors from known queries where a query sample is given. This is not part of this campaign; the scale runs
use the library's default anchors. Written up as a proposal and paired experiment in
`research/anchors-from-centres/PROPOSAL.md` on liminal main (5efebc731), for Joe to run in parallel.

## Decisions (Joe, 2026-11-28)

1. Competitors: as in "Systems", with Qdrant added. LanceDB and Milvus are not in this pass.
2. Filtered DiskANN and the other label-based filters that need build-time labels or extra indexes are dropped for
   their disk cost. NemoANN stays: its labels are a small file read at query time.
3. One query in flight for every system; throughput across cores is not measured in this pass. NemoANN runs one
   search thread, and its io_uring polling thread (SQPOLL) gets a second core so the two do not share one.
4. The page-cache allowance is 5% of the raw f16 vectors. The sensitivity sweep is optional, after the report.

## Decisions (Joe, 2026-11-29)

5. MS MARCO sizes are random blocks of 1,000 consecutive rows (stratified by file, nested), not single rows: single
   rows would mean streaming all 232 GB for any size. A block holds runs of passages from the same documents, as
   prefix subsets of Deep1B hold runs of its file.
6. DiskANN and NemoANN share one disk graph, built once per dataset and size at NemoANN's published settings (R 96,
   L 128); NemoANN regenerates only its PQ and neighbour store from it. DiskANN's graph is denser than its usual R 64.
