# Research archive

The studies that led to LIMINAL, kept as the record of how each result was reached. Nothing here is maintained: the
scripts use absolute paths from the machines they ran on, and their raw data is not in the repository. Read a study for
its evidence; read [`../theory/`](../theory/) for the mathematics as it now stands and [`../design/`](../design/) for
the index as built.

Each study's `REPORT.md` (or `REPORT.txt`) summarises it; the scripts and logs beside it are the evidence. Many reports
were saved by a coordinating session from a research agent's returned text and are condensed; each says so at its head.
Folders were renamed in the November 2026 reorganisation; the old name is given so that older commits and notes can be
followed.

## Where it started

| Folder | Was | What |
|---|---|---|
| [`origins/`](origins/) | `FINDINGS.md`, `DESIGN.md`, `PROOFS.md` at the root | The original problem statement and metric, the early measurements and dead list (`FINDINGS.md`); the first end-to-end design, measured in a numpy prototype (`DESIGN.md`); the first proofs as submitted (`PROOFS.md`) |
| [`early-experiments/`](early-experiments/) | `exp*.py`, `two.py`, `wide.py`, `mih.py`, `kurt.py`, `report*.py`, `results*.json` at the root | Cluster pruning, codes, bounds, tolerance, two codes, wide sparse features, multi-index hashing |

## Round 1: the code and its bounds (numpy, byte counts)

| Folder | Was | What |
|---|---|---|
| [`code-tightening/`](code-tightening/) | `agent1/` | Tightening the code: escape code, floor theorems, nested streams |
| [`text-queries/`](text-queries/) | `agent2/` | Real text queries (BioCLIP-2 text tower) and the split-bound allocation |
| [`guarantees-per-bit/`](guarantees-per-bit/) | `agent3a/` | Adaptivity, class-uniform bounds, the deterministic floor, sub-bit sketches |
| [`reading-less/`](reading-less/) | `agent3b/` | Entropy lower bound, sorted ranges, the support table, LSH |
| [`combined-design/`](combined-design/) | `combined/` | The combined design built once and measured under one accounting, with an ablation |
| [`embedding-entropy/`](embedding-entropy/) | `entropy/` | How far real embeddings are from Gaussian, across six datasets |
| [`knn-numpy/`](knn-numpy/) | `knn/` | k-NN on the same index, against HNSW and IVF-PQ, filtered and unfiltered |
| [`proofcheck/`](proofcheck/) | `proofcheck/`, `site/` | Referee report, consolidated proofs, numerical checks; `site/` builds the proofs page. Superseded by [`../theory/`](../theory/) |

## Round 2: making it cheaper

| Folder | Was | What |
|---|---|---|
| [`groupings/`](groupings/) | `groups/` | What a grouping can buy (at most log₂K bits per item); the geometric-mean metric; tolerance bands |
| [`bulk-cost/`](bulk-cost/) | `bulk/` | Query-chosen column order, a columnar kernel, dithered cells, which assumptions of the floors can be escaped |
| [`per-item-code/`](per-item-code/) | `quant/` | A finer schedule for the randomised levels and cheaper stored scalars |
| [`threshold-sets/`](threshold-sets/) | `threshold/` | Threshold queries at n = 768: local-basis stream against a flat global-rotation code; the mixed rule and constants |
| [`data-only-build/`](data-only-build/) | `dataonly/` | The cost of a build fitted to the data alone, without example queries |
| [`sublinear/`](sublinear/) | `sublinear/` | Whether a query's work can grow sublinearly in N: lower bounds, the shell law, exponents from 31k to 1M items |
| [`borrow-or-build/`](borrow-or-build/) | `borrow/` | Whether an existing library (RaBitQ, Panorama, …) could be borrowed instead of built |
| [`design-studies/`](design-studies/) | `reports/` | Confidence constants (`bounds3/`), the integer kernel and level designs (`surge/`, `surge2/`), cluster probing (`clusters/`), speed proposals (`ideas/`, `annideas/`), YFCC filtered sets (`yfcc/`) |

## The native prototype

| Folder | Was | What |
|---|---|---|
| [`native-prototype/`](native-prototype/) | `rust/REPORT*.md`, `rust/results/` | The reports on the Rust prototype as it was built: version 2 at 1M, bounds and constants of the randomised levels, the build, cluster size and scaling, deterministic levels, per-query setup, the consolidation. The scripts under `results/` drive the prototype's study binary (now `crates/liminal-cli`) |
| [`dual-basis-prototype/`](dual-basis-prototype/) | `dualproto/` | The dual basis in the native version 2 prototype: bytes, timings, correctness, the code changes |
| [`design-review/`](design-review/) | `review/` | An end-to-end review of the design, a code review, and a review of the 15 November merges |
| [`visit-order/`](visit-order/) | `bench/suite/notes/visit-order/` | Approximate k-NN's cluster visit order, read planning, sub-clusters and the level width; with the region-set study (`results/region25-order/`) and the sampled level width's runs (`results/sampled-width/`) |
| [`ann-speedup/`](ann-speedup/) | `bench/suite/notes/ann-speedup/` (branch `claude/sleepy-gauss-oxn4mm`) | The approximate k-NN speed-up now in the library (time to recall 0.68 of the baseline's, exact queries about 15% faster), its A/B harness, and the experiments not adopted |
| [`leaves/`](leaves/) | `rust/REPORT_LEAVES.md`, `rust/results/leaves/` (branch `research/leaves`) | Clusters stored as runs of k-means parts (leaves), 0.48M to 9.65M rows; build variance and the cluster-size rule against N. Not adopted: smaller plain clusters capture the gain, and the theory program closed nested sub-cells. A write-up: the leaves' code stays on the branch |
| [`eps0-deterministic/`](eps0-deterministic/) | (new, 27 November 2026) | The index with ε = 0: deterministic levels through 256 B against the randomised levels, at 1M. The randomised levels cut time 1.1–2.3× and bytes 1.3–3.9×; deterministic-only is no faster than a scan at 50–75% answers. Adds `--dlv` past 32 B and the `norand` plan switch |
| [`anchors-from-centres/`](anchors-from-centres/) | phases 0–3 (small) done, 29–30 November 2026 | What the support table is worth against A (from A = 0) and as N grows (`PLAN.md`, `REPORT.md`), counting first-pass rows, not time. With every centre as an anchor, the table decides 15% of the rows the centre bound leaves at k = 10 at 1M, and 28% at 9.65M (LAION image queries). Fixed A ≤ 256 levels off past 4.82M. No fixed A is enough. Out-of-distribution text queries gain nothing, with any anchors, so query-sample anchors are not worth adding. An 8-bit table keeps 95–97% of the value. Timed at 1.93M: the table pays only in exact k-NN on in-distribution queries (about 1.2× without it, from its within-cluster range bound); its whole-cluster cut is worth nothing measurable. Default anchors are now snapped centres; `no_table` for indexes that never serve exact k-NN |
| [`centre-codes/`](centre-codes/) | (new, 29 November 2026) | A compressed code over the cluster centres (the index's nested scalar code, 4- and 8-bit PQ) against the sketch as the centres' first stage, on LAION 9.65M (K = 3,107) and replay A at K = 674 to 4,734: within about ±15% of the sketch in modelled time, no clear win; not built |
| [`centre-own-codes/`](centre-own-codes/) | (new, 29-30 November 2026) | The centres coded with the index's own nested code (32 B over at most 128 principal directions, widened by 4 spreads), built and timed on LAION 9.65M against today's int8 centre scan: k-NN 34-51% faster at psi 1.5 and level to 20% faster at recall 0.9-0.97; the threshold query and one-price stop level; made the default |
| [`centre-scan-profile/`](centre-scan-profile/) | (new, 29 November 2026) | What share of an unfiltered approximate k-NN query on LAION 9.65M goes to ordering the clusters: the int8 centre scan is 42% of the query at psi 1.5, 5-9% at psi 5-5.5 |
| [`handover/`](handover/) | (new, 27 November 2026) | The hand-over from deterministic to randomised levels at 16, 24 and 32 B, at 1M: 16 B reads 1–6% fewer bytes than the build's 32 B in every cell; no time difference resolved on a shared VM |
| [`early-benchmarks/`](early-benchmarks/) | `bench/REPORT.md`, `bench/results/`, `bench/topk/`, `bench/threshold-db/` | Benchmarks before the suite in [`../bench/`](../bench/): ANN-Benchmarks stage 1b, top-k at 1M, the exact threshold filter against databases and ANN libraries, under a memory cap and with vectors on disk. Raw results removed; reports and plots kept |

Related work is in [`../theory/related-work.md`](../theory/related-work.md) (was `lit/REPORT.md`).

## Data (not committed)

The scripts expect data that is not in the repository:

- BioCLIP-2 image embeddings (768 dimensions): `imageomics/TreeOfLife-200M-Embeddings` on Hugging Face, folder
  `bioclip-2_float16`; [`early-experiments/fetch.py`](early-experiments/fetch.py) takes 20 random row groups (1M
  vectors) into `data/`.
- BioCLIP-2.5 (1,024 dimensions): same dataset, [`reading-less/fetch1024.py`](reading-less/fetch1024.py).
- BioCLIP-2 text tower and prompts: [`text-queries/fetch_text_tower.py`](text-queries/fetch_text_tower.py),
  [`text-queries/encode_text.py`](text-queries/encode_text.py).
- GloVe-100 and NYTimes-256: the HDF5 files of https://ann-benchmarks.com/.
- OpenAI DBpedia embeddings: `KShivendu/dbpedia-entities-openai-1M` and a Qdrant repository on Hugging Face
  ([`embedding-entropy/scripts/`](embedding-entropy/scripts/), `fetch*.sh`).
