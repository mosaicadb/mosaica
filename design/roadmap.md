# Next steps

What is open on LIMINAL as of 17 November 2026, in rough order. design/system.md describes the index as it stands; each item
names the branch or report that holds its evidence.

## Soundness: code changes the proofs point to (added 24 November 2026)

The theory program's soundness tracks (theory/program/soundness-det/ for chapter 1's deterministic levels,
theory/program/soundness-rand/ for chapter 3's randomised levels) prove the build's floating-point allowances under
conditions the code does not all assert. Each item below would turn such a condition into a guarantee, or fix a defect
the tracks found. None is applied; the chapters record each as an open condition until it is decided.

- **The tan φ encoder repair** (theory/program/soundness-rand/open/CODE-REPAIR.md; refereed: the diff applies,
  compiles without warnings and gives the same test results and stored bytes as HEAD on the regular path; a build with
  the repository's own fixture and an index with a degenerate rise queried end to end are not yet verified). Stored tan φ can fall below the true value at HEAD in four ways: the clamp of cos φ at 10⁻⁹,
  cancellation in 1 − cos² for tan φ below about 10⁻³, ‖y‖² underflowing, and `rand_choose` (mod.rs ~437) keeping the
  previous row's code when its objective is +∞ for every scale. The repair computes tan φ without cancellation and classes
  degenerate rises so the query decides nothing for them. It also removes an `i64::MIN − 1` that panics with overflow
  checks for a zero block (mod.rs ~1861). Under the Haar model each failure is at most 1.05·10⁻⁷⁴ per (row, block, rise) (chapter 3,
  Proposition 3.10.12), but the code does not rule
  them out.
- **A cheaper, partial alternative:** assert at fit that every tan-table value is at least τ₀(n_j) (chapter 3,
  Lemma 3.10.2′). It closes the cancellation case only, not the clamp, underflow or `rand_choose` cases.
- **Clamp α** (`alr`), which nothing bounds today: any α is sound, and a clamp secures the size condition (S) the
  f32 certificate 1.2.3 needs (soundness-det, Theorem A).
- **Assert that every deterministic table field straddles zero** on the integer path with own tables, which the
  no-clamp argument of Lemma 1.6.1 and Proposition 1.6.7 needs. The shipped `tree_tables.json` has it; nothing asserts it.
- **Correct the comment on `ewdet`** (q.rs ~790): with own tables it covers the weights' rounding only for decoded
  values up to 3.003 (6.006 with combined tables), not 6 and 24. Shipped tables decode to at most 2.778, so no shipped
  index is affected; the asserted limit is 3.5. Either lower the limit or widen `ewdet`.
- **Defect 7:** add the rounding of z̃ = fl(X·r) to e_inv at build. The 10⁻⁹ margin of `NuCut` is not proved to cover it.
- **Guard `select_knn` against a NaN bound** (q.rs ~4293): it panics on one, and a degenerate rise meeting a query block
  of norm exactly 0 produces one.
- **Check how `_mm512_reduce_add_ps` is lowered** in the AVX-512 build (hypothesis (R) of soundness-det's Lemma C1): the
  full-vector bound of `dot_f16_x4` has two rounding units to spare and needs a reduction of depth 4.
- **Assert the two remaining size conditions of chapter 1's Theorem A**: the sum of each deterministic field's largest
  decoded value at most 8.3 (condition C4; `DetTab::new` asserts only the largest decoded value, below 3.5), and row
  norms at most 41 (C5; nothing asserts a row's norm). Both hold for the shipped fits and unit rows.
- **Optional:** a query-side guard against overflow, which needs two terms of the estimate of at least 2¹⁰⁰ ≈ 10³⁰
  (chapter 3, Proposition 3.10.14; soundness-rand/open, O7).

Theory: the refereed results of both tracks are in chapters 1 and 3 (24 November 2026). Owed: a second reader for the
results tagged [proved, unrefereed] there, and a section of its own for chapter 1's Theorem A (chapter 1, query 31).

## Checks the consolidation could not run

research/native-prototype/REPORT_CONSOLIDATION.md records what was checked; these were not.
- **A run under a memory cap** with the current planner, through research/early-benchmarks/threshold-db/capped/run_ours.sh at one answer
  share, its answers compared with the uncapped dumps. Plan files now carry only the disk constants (`io_us`,
  `io_gbps`); without one the open measures them once per machine and device and caches them (research/native-prototype/REPORT_BUILD.md).
- **Out-of-distribution queries:** the 50k check (research/native-prototype/results/const/check.sh) with the BioCLIP-2 text prompts, which
  need the text encoder.

## Exact path

- **Never slower than a plain scan under a filter: mostly done**
  (research/early-benchmarks/threshold-db/results/planner/REPORT_PLANNER.md; times from a loaded machine, interleaved). With
  the visible set compacted per session (codes and vectors), the planned query beats LIMINAL's own scan at every answer
  share under random 1%, 10% and 50% visible (0.44–0.62 against 1.07–1.25 ms; 9.7–10.4 against 11.5–12.5 ms; 20–46
  against 47–52 ms), and under 241 genera up to answers of 1% and 964 genera up to 30%. Uncompacted, the planner alone fixes only
  random 1%. Answers equal the scan's bit for bit. Still open:
  - **Small, cache-warm genus sets** (19 genera, 1%): 1.28–1.96 times slower than the plain scan (0.65–0.98 against 0.44–0.66 ms). The cost model
    prices a cached scan at 0.10 µs per row against 0.06–0.08 actual, so it picks the index on 345 of 525 runs.
  - **The plain scan beats the compacted scan by about 20% under genus sets,** unexplained: both read contiguous rows
    with the same kernel.
  - **The largest answers under 241 and 964 genera:** 241 genera is 16–19% behind the scan at the 50% and 75% shares.
  - **A session switch for compaction.** It is opt-in through `Index2::compact` with no session-level setting. Ruled:
    a session compacts its codes by default, and codes and vectors is an option the caller states. It costs 22 ms and
    24 MB at random 1%, 120 ms and 186 MB at 10%, and 576 ms and 913 MB at 50% (codes alone: 12 ms and 9 MB, 38 ms and
    33 MB, 162 ms and 147 MB).
  - **The uncompacted index path over sparse clusters** costs more than the model predicts (22 ms forced at random 1%).
- **Item queries at 4 threads on a Rust-partitioned index** (research/native-prototype/REPORT_BUILD.md, "The partition in Rust"): over
  three seeds a side at 1M BioCLIP-2, item queries at 0.1% and 1% answers on four threads take about 1.08 times as
  long on indexes made by `create` (the Rust partition) as on indexes from tools/partition.py's partition; text, and
  one thread, are level (0.97–1.00). Not the largest cluster (ruled out across seeds) and not more work (bytes and full
  reads per item the same or lower). Next: how the item 0.1% query's work splits across the four threads on each
  index, and the partition.py side rebuilt by a binary with `create`'s compile flags (it was not).
- **Clusters by N above 10M.** The default cluster size is max(1000, isqrt(N)) items (3,162 at 10M, 10,000 at 100M,
  31,622 at 1B), with deterministic levels at 16 and 32 B. Before relying on it above 10M: time 10,000 per cluster
  there, give the approximate mode u32 positions for clusters of 65,536 rows or more, and grow the k-means sample
  with K. The largest cluster is 4 to 5 times the mean, so some clusters pass 65,536 rows from about 170M to 270M
  items.
- **A hot-row cache over O_DIRECT,** only if repeated small queries under a memory cap matter: direct reads miss the
  page cache, so a warm repeat at 1% answers costs 65 ms against 48–50 through the mapping. RWF_DONTCACHE was tried and
  lost (REPORT_DISK.md on research/disk-reads).
- **Bring research/origins/DESIGN.md up to date with the code** (anchors, constants, level schedule); design/system.md is current.
- **Delete the side branches and worktrees** whose work is merged.
- **`dot_i8` has no tail** past a multiple of 32 dimensions (harmless while n % 32 == 0, which fit.py's padding keeps).

## Approximate path

- **Approximate threshold, as IVF range search means it** (faiss `range_search`): probe the `nprobe` best clusters in
  the approximate mode's order and return every visible item in them scoring at least t, decided exactly, so the answer
  holds no false positives and misses only items in clusters not probed. There is no entry point for it yet; dbknn
  measures the approximate mode as top-m instead.
- **The caller asks for a recall target, not for `nprobe` and a dial** (ruled). Today the approximate mode takes two
  internal knobs, the clusters probed and the dial (per-level factors on the upper half-widths, fitted for a miss rate
  eps), and only the benchmarks' ladder turns a recall target into them. Design, with the single API below:
  `knn(q, k, Path::Approx { recall })` and `threshold(q, t, Path::Approx { recall })`. At open, or at the first
  approximate query, the index fits a table from (k band, recall target) to the cheapest (nprobe, eps) on
  pseudo-queries (the ladder's search, at k = 1, 10, 100 and 1,000, interpolated); a query looks its setting up and
  reports the setting it ran. Benchmarks keep explicit nprobe and eps in the binary; the library offers only the
  target. Present it as what it is: an expected recall on corpus-like queries, not a guarantee (`tol` is the
  guarantee), and an approximate answer never holds a wrong item, because the dial cuts only upper bounds.
- **The dial on the integer levels.** At levels 0-5 the integer path scales only the code term of the upper half-width
  (the table error is unscaled and the fixed term takes the largest factor), while the float path scales all of it and
  `Dial::fit` assumes that. Every measured approximate row ran with `--int`, so the reports already reflect it. Decide
  by recall per unit of time, as an internal choice under the recall target above.

- **The three steps in research/design-studies/annideas/NEXT.md:** cheaper group setup, sub-clusters (row order ruled: rows stay sorted
  by key and the approximate mode gathers each sub-cluster's rows; research/design-studies/annideas/REPORT.md), and a fused fast-scan
  pass over levels 0–3.
- **Hand over to the exact path at large answers.** Under filters the approximate mode loses to the exact index by up to
  three times once answers pass about 10% of the visible set; the planner should switch.
- **Fit the dial above k = 1,000.** Larger answers currently reuse the k = 1,000 dial.
- **Low finding from the merge review:** ties between equal scores can differ from the exact path's order.

## Costs the planner gets wrong (the planner chooses; answers do not change)

In memory the planner no longer times anything (research/native-prototype/REPORT_BUILD.md, "The planner without timing"): unfiltered
queries take the support table and the index path; under a visible set a rule in rows (64 + 0.186 x cluster rows)
picks scan, direct scoring or the index path. `Plan::calibrate`, `--calib` and `--plan-default` are gone. Still open,
from research/design-review/REVIEW_2026-11-15_merges.md, on the priced (vectors on disk) path:
- **The index path's survivor reads are never priced on file** (no disk term in `index_us`), while the full-vector
  path's are, so the index path looks cheaper than it is at large answers under a cap.
- Reads priced as sequential where execution faults pages: direct scoring, filtered scans, `knn2`'s scan; codes-only
  compaction's faults are not priced; pricing ignores what is cached.
- **A capped rerun is not REPORT_CAPPED's run:** reads through io_uring are priced, and every session's compacted
  copies are built before the cap.
- **The rows rule was measured on one machine** (1M BioCLIP-2; with AVX-512 the crossover at 1,000 rows a cluster is
  221 rows on one thread and 308 on four; the owner set 250); compacted sessions of about 10% lean to the index path
  (1.4-1.6 times a scan).

## Scaling to 1B (on hold)

The build now keeps memory flat up to 4M rows (research/native-prototype/REPORT_BUILD.md: 469 MB peak at 4M with the new defaults; the
assembled phase holds what still grows). Before a billion-row build, in rough order:
1. **Map `perm` and the per-cluster records** (`Cl2`, the centre tables) at build and open instead of reading them
   onto the heap. They are what still grows with N (about 18 KB a cluster, plus 4 bytes a row for `perm`).
2. **No per-row work at open:** the escapes are now a sorted array with the first entry of every 32 rows (d6adf05,
   no longer a `HashMap`), but open still builds it from the codes; it should be stored at build and mapped, so opening
   stays proportional to the clusters.
3. **Bound the per-cluster build buffers:** with clusters growing with N (about 31,600 rows a cluster at 1B), the
   support table's `px` and the encoder's per-cluster rows must be processed in bounded chunks.
4. **A stored `pm` table,** mapped at open rather than computed.
5. **The partition's cell count at scale:** the partition is now Rust (`crates/liminal/src/partition.rs`, `create` runs it in
   the process; no Python): it reads the vectors through a mapping and holds one cell's training sample in f16, and
   at 4M it takes 18 s and 111 MB at the new defaults (partition.py: 72 s, 466 MB in the same session). `create`
   still uses one cell, so the fine k-means trains K centres on 200 K rows of one cell; at 1B (K = 31,624, a 6.3M-row
   sample, 9.7 GB in f16 at 768 dimensions) the cells must be set from N and memory (`vexact ... partition --cells C
   --cross T` runs the experiments): the question of the cell count remains. Open files grow with the cells: pass 1
   keeps 2 per cell open and pass 2 up to 3, each with a 64 KiB buffer, so the partition refuses more cells than
   `ulimit -n` allows (3 C + 32 files; about 330 cells at the usual 1,024). Many cells need the limit raised, or the
   passes rewritten to write a bounded number of cells at a time.
6. **Then the gates at scale:** 20M BioCLIP-2, 100M synthetic, peak memory and build time per phase, open time.

## Restructuring

From research/design-review/CODE_REVIEW.md; each step keeps dbcmp's answers bit for bit, checked by the end-to-end test and answer
dumps before and after. Still to rule: keep or drop the norm sort.

1. **Move verification, profiling and dumps out of the level loop** behind an observer type: `PROF`, `ERRS` (which
   `Dial::fit` sets around a parallel loop, so it is unsafe beside other queries) and `DUMP`, and the process-wide read
   counters. Then split q.rs, and give full-vector scoring one owner.
2. **One `threshold` and one `knn`**, each with a path (scan, exact, approximate) and one planner. With it, split `Plan`
   into a cost model (timed, saved in plan files), tuning (defaults the measured configuration) and per-query arguments
   (`tol`, the forced path), and give the approximate path its recall target.
3. **The correctness findings:** a visible set naming an unknown entity panics; k-NN returns certified items with +inf
   scores in entity order; k = 0 panics; a non-power-of-two `--nguar` overstates `npow`.
4. **The performance findings,** measured one at a time: k-NN selection rebuilds a cluster's tables per refined row;
   sparse-cluster gathers and the full vectors the index path reads are unpriced; the scan constant is timed out of
   cache; the K x K support table, now built only when the anchors given are the centres, cannot reach a billion
   items.

## Benchmarks

Rule: rerun only the rows whose system, settings, data or machine changed; keep built indexes.

- **The rest of the capped comparison:** faiss flat from a memory-mapped file, DiskANN (diskannpy 0.7.0, its build needs
  four threads on a quiet machine; its static disk index has no filter), four-thread runs.
- **Panorama:** a four-thread run (the 4-thread plot shows its 1-thread figures, labelled), and its k-NN search, flat
  and IVF-Panorama, against LIMINAL's.
- **Split results by query kind:** in-distribution (held-out images) against out-of-distribution (text prompts).
- **A tolerance curve** for threshold sets: time and bytes against the caller's tolerance d.
- **A fairer cache test:** rotate between many viewers' visible sets, so small sets do not all sit in L3.
- **Scale and breadth:** 20M BioCLIP-2 with the lean set (LIMINAL, ClickHouse bfloat16, faiss exact in half precision,
  IVF), then 100M+, and two or three more datasets including a 1,536-dimension text-embedding set and one with
  in-distribution queries.
- **Filtered baselines people use:** Qdrant's filter-aware HNSW (in Docker), beside ACORN-γ (built from the reference
  repository with three fixes, acorn.patch on research/filter-sweep).
- DuckDB is dropped from comparisons; faiss runs in half precision beside single precision.
