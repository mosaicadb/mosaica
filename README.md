# LIMINAL: research

**LIMINAL: A Level-wise Interval Membership Index for Nearness Above a Limit** — exact, per-viewer
threshold retrieval over billions of vectors. Use the name LIMINAL for the index and the system in
reports, code and the planned whitepaper. Package names: `liminaldb` or `liminal-index` (free on
crates.io, PyPI and npm when checked in November 2026; bare `liminal` is taken on crates.io and
npm).

Research into exact, filter-aware vector search at billion scale: return every item whose
similarity to a query meets a threshold (and, from the same index, the exact k nearest), computed
only over the items a viewer may see, reading a small fraction of the data. It started as a
possible feature for Mosaica and may become its own project.

This branch holds no Mosaica code and shares no history with it.

## Start here

- [`research/origins/DESIGN.md`](research/origins/DESIGN.md) — the design as it stands: requirements, what is stored, query paths,
  write path, measured costs, open problems, what was ruled out.
- [`research/origins/FINDINGS.md`](research/origins/FINDINGS.md) — the original problem statement and metric, the early
  measurements, the dead list with reasons (section 7), and the owner's decisions (section 10).
- [`research/proofcheck/CONSOLIDATED_PROOFS.md`](research/proofcheck/CONSOLIDATED_PROOFS.md) — refereed proofs of
  the certification floors, level-by-level optimality and the randomised guarantees.
  [`research/proofcheck/REFEREE.md`](research/proofcheck/REFEREE.md) is the referee report;
  [`research/origins/PROOFS.md`](research/origins/PROOFS.md) the proofs as originally submitted.

## Layout

| Path | What |
|---|---|
| `exp*.py`, `research/early-experiments/two.py`, `research/early-experiments/wide.py`, `research/early-experiments/mih.py`, `research/early-experiments/kurt.py`, `report*.py`, `results*.json` | Early experiments: cluster pruning, codes, bounds, tolerance, two codes, wide sparse features, multi-index hashing |
| `research/code-tightening/` | Tightening the code: escape code, floor theorems, nested streams |
| `research/text-queries/` | Real text queries (BioCLIP-2 text tower) and the split-bound allocation |
| `research/guarantees-per-bit/` | Guarantees per bit: adaptivity, class-uniform bounds, the deterministic floor, sub-bit sketches |
| `research/reading-less/` | Reading less: entropy lower bound, sorted ranges, the support table, LSH |
| `research/combined-design/` | The combined design built once and measured under one accounting, with an ablation |
| `research/embedding-entropy/` | How far real embeddings are from Gaussian, across six datasets |
| `research/knn-numpy/` | k-nearest-neighbour on the same index, against HNSW and IVF-PQ, filtered and unfiltered |
| `research/proofcheck/` | Referee report, consolidated proofs, numerical checks |
| `research/groupings/` | What a grouping can buy (at most log₂K bits per item); the geometric-mean metric for the per-item bound; where the cost goes by distance from the threshold; tolerance bands |
| `research/bulk-cost/` | Making the bulk cheaper: query-chosen column order, a columnar kernel, dithered cells, and which assumptions of the floors can be escaped |
| `research/dual-basis-prototype/` | The dual basis in the native version 2 prototype: bytes, timings, correctness, the code changes, and why `research/early-experiments/exp5.py` lost |
| `research/sublinear/` | Whether a query's work can grow sublinearly in N: lower bounds, the shell law of cost, exponents measured from 31k to 1M items, caching |
| `research/proofcheck/site/` | Builds the published proofs page from `research/proofcheck/CONSOLIDATED_PROOFS.md` (`python3 build.py` in `research/proofcheck/site/`) |

Each directory's `REPORT.md` summarises its results; the scripts and logs beside it are the
evidence. Reports from agents were saved from their returned text and are condensed.

## Data (not committed)

The scripts expect data that is not in this branch:

- BioCLIP-2 image embeddings (768 dimensions): `imageomics/TreeOfLife-200M-Embeddings` on Hugging
  Face, folder `bioclip-2_float16`; `research/early-experiments/fetch.py` takes 20 random row groups (1M vectors) into `data/`.
- BioCLIP-2.5 (1,024 dimensions): same dataset, `research/reading-less/fetch1024.py`.
- BioCLIP-2 text tower and prompts: `research/text-queries/fetch_text_tower.py`, `research/text-queries/encode_text.py`.
- GloVe-100 and NYTimes-256: `https://ann-benchmarks.com/` HDF5 files.
- OpenAI DBpedia embeddings: `KShivendu/dbpedia-entities-openai-1M` and a Qdrant repository on
  Hugging Face (`entropy/scripts/fetch*.sh`).

Scripts use absolute paths from the machine they ran on; adjust them to rerun.

## Status

A native Rust prototype exists (`crates/liminal/`, results in `research/native-prototype/REPORT2.md`); most other figures are
byte or coordinate counts from numpy prototypes. `research/origins/DESIGN.md` section 9 lists findings made after the
design and not yet adopted.

Next (November 2026): the query-chosen column order of `research/bulk-cost/REPORT.md` and the sort key of
`research/groupings/REPORT.md` section 3.3 in the native prototype; neither has been run there.
