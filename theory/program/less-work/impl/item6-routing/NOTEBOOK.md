# Item 6: notebook (what was run, dead ends)

## 26 Nov, step A setup

- Worktree branch started at `main` (3bb3974); fast-forwarded to the orchestrator's branch (e735d44, item 5 merged)
  before any change.
- Instrumentation (library, read-only for every result): `Stats::cyc2` slots `Q_STREAM` (cycles of the k-NN stream's
  heap over the clusters: its build and each re-key's heapify; inside `P_ORDER`), `Q_NSTREAM` (keys heaped) and
  `Q_NCENTRES` (centres scored), set in `Adaptive::knn_by`. `profile_approx` returns them at 36..38. No reader change.
- Why these two lines: in today's k-NN reader the work that grows with K is (a) `Approx::centre_scores`, the int8
  gemv over all K centres (`P_PLAN`), and (b) the stream: a `BinaryHeap` built over every live cluster's key
  mu + lam rad s, rebuilt (heapified) at each re-key. The spreads (`P_SPREAD`) are computed only for the clusters that
  enter the 8-wide window (about visited + 8), so they grow with the clusters read, not with K: a routing level does
  not remove them. The rest of `P_ORDER` (window, stop, heap pops at log K each) is per visited cluster.
- Own venv `/home/user/liminal-data/venv/item6`, own CLI (`target/release/liminal` in this worktree), indexes
  `item6-*`, logs under `/home/user/liminal-data/work/item6/`.

## 26 Nov, step A runs

- Build: CLI `cargo build --release` and wheel `maturin build --release` via `heavy`; fingerprint 405bf83ec1b005ba.
  The build queue (other agents' timings and the 10M fit) held it ~20 min.
- Indexes (`lw.py build`, seed 0): `item6-laion_pc1000_s0` (K 999, fit 681 s, encode 1,061 s), `item6-glove_pcby-n_s0`
  (K 1,089, G 237), `item6-laion_pc2000_s0` (K 500; deleted after profiling to keep under 4 GB),
  `item6-laion_pc500_s0` (K 1,999, fit 257 s, encode 216 s). Disk was 22 GB free (the 5M index being built).
- Dead end: `lw.py counts` refuses arms of two datasets in one call; ran LAION and glove separately.
- `lw.py counts` per index (first open on the quiet machine), then `scripts/run_prof.sh INDEX DATA KIND 1000 3`
  (psis bracketing 0.9/0.95/0.99 from the counts cache, `scripts/brackets.py`); summary `scripts/sumprof.py` →
  `out/stepA_profile.md`; raw `out/*.json` (copies of `/home/user/liminal-data/work/item6/prof/`).
- Observed: the centre-score time per query depends on what the previous (same) query read: ~50 µs for 999 centres
  at low psi, 105–125 µs at text 0.99 (eviction). So the gemv is memory-bound on this VM; timings of a level will
  depend on the workload's cache state. The heap is rebuilt at each re-key: LAION 1,000 text re-keys 0.5–1.6 a
  query, glove 0.7–3.0, LAION 2,000 none (no direct reads there, so no moments to re-key on).
- 4.82M extrapolation: this VM's slowdown against the scale-size suite's machine at 0.965M, 2,000 rows, median
  times interpolated to the recall: image 2.90 / 2.84, text 3.33 / 3.02 (0.9 / 0.95).

## 26 Nov, after the orchestrator's GO (scoped, gated)

- Merged claude/youthful-babbage-fposcj (items 2-5; item 4's one-price stop behind ONE_PRICE_STOP) into this branch.
- Step 1: `adaptive::TopStream` replaces the k-NN stream's heap (default, no switch needed for answers: same order);
  the old heap kept as `HeapStream` behind `opts::HEAP_STREAM` (bit 9) only so the two can be timed interleaved on one
  index. Test `top_stream_is_the_heaps_order` (300 random sets, ties, -0.0/0.0, re-keys at random points). One-price
  plan counters: `Q_STREAM` there = the selection of the m over all K plus the screen's comparisons (sigma calls
  excluded), `Q_SIGMA` = its sigmas. Build fingerprint dca43d0493fc4a19. `cargo test --release`: 144 + 4 passed, 17
  ignored (the CLI tests first failed for want of `make_synth.py`'s synth4k in this worktree: ran it).
- 4.82M copy `item6-laion5m_g37_s0`: fit files copied from `laion5m_g37_s0` (76 MB), Xs.npy regenerated from the
  original's own vectors.bin (`b10.py xs ... --from <original>`, 25 s), encoded with this build (`b10.py encode`, 417 s,
  6.46 GB, peak +11.4 GB with Xs), then vectors.bin compared with `cmp` (identical) and replaced by a hard link to the
  original's (the original untouched; now 2 names). At rest 1.5 GB of my own.
- The 1M indexes re-encoded from their own fits (`scripts/reencode.sh`: Xs regenerated from the index's vectors, no
  refit; same partition).
- Design check before any level code (`scripts/bound_replay.py`, `out/bound_*.json`): a SOUND bound on the members'
  centre scores (Cauchy-Schwarz, or a shared 16/32/64-direction basis plus a residual) expands 126-130 of 137 groups
  at 4.82M (centres scored 2,300 of 2,196: more than without a level). Only a heuristic group key cuts centres
  (psi_g 3: 3.3-4.3x on image, 2.1x on text; psi_g 4: 1.9-2.4x / 1.35x), and it leaves needed clusters unexpanded in
  2-50% of queries. So a level that never skips a cluster the order or the stop would reach saves nothing here.

## 26 Nov, step 1 iterations (the stream)

- Gate result sent to the orchestrator (no level; finish step 1). My 4.82M copy deleted after its profiles.
- Stream v1 (min-heap of the best m, m doubling, never reset): 4.82M text showed 57-281 µs of stream with re-keys.
- Stream v2 (sample threshold + select of the next m, m reset at re-keys; build 40232a4976942cd5): identical answers
  (lw.py exact: knn10, thr10, thr100, approx at psi 3.5 / 4.5 / 6, 200/200 on LAION 1,000 and 500 rows, glove), but
  the counters showed it SLOWER than the heap: LAION 1,000 image 9.0 → 11.0 µs (0.9), 37 → 54 µs (0.99). Its timing
  runs (3-5 passes, noisy machine: 1-8 passes discarded) gave 0.94-1.03, nothing resolved. Kept as `out/v2sel_*`.
  Cause (micro-benchmark `stream_bench`, ignored test): with s = n / (16 m) the "sample" was the whole array at
  n = 1,000, so each refill was a full select; after a re-key m restarted, giving many refills.
- Stream v3 (final): keys spread by value into n/2 equal-width buckets (one counting sort, no comparisons), a bucket
  sorted when reached; exact because the bucket is a monotone function of the value and equal values share a bucket;
  non-finite keys fall back to one sorted bucket. Micro-benchmark (random keys, 400 reps): 0.49-0.83 of the heap's
  time at K 1,000 / 2,196 with 25-420 pops and 0-3 re-keys. The order test passes.
- Every source change makes all indexes stale (fingerprint): each iteration meant rebuilding CLI and wheel and
  re-encoding the three 1M indexes from their fits (`reencode.sh`, ~25 min with the lock queue).
- A background chain hit the 2-hour task limit during profiles (restarted with 500 queries, 2 passes).

## 27 Nov, step 1 finished (after a container restart)

- Build d4f11ac3414cbd44 (bucketed stream; commit 2e54fe5). `cargo test --release`: 144 passed, 18 ignored, + 4 CLI.
- `time_stream.sh` (counts, exact, time) on LAION 1,000 and 500 rows finished on 26 Nov; glove re-run on 27 Nov
  with this build. 5 passes kept everywhere (1-6 discarded, tolerance 20%). The LAION 1,000-row image 0.99 cell
  (1.155 [1.00, 1.26]) was repeated alone: 0.964 [0.89, 1.04], so noise.
- Stream counters (`run_prof.sh ... 0|512 500 2`, `sumstream.py` -> `out/step1_stream.md`): 0.45-0.89 of the heap's
  cycles at K ~ 1,000; 0.69-1.20 at K ~ 2,000. The LAION 500-row image profile run was disturbed (0.9 slower than
  0.95), treat its row as noise.
- Deleted the 1M indexes (`item6-laion_pc1000_s0`, `item6-laion_pc500_s0`, `item6-glove_pcby-n_s0`) after the
  timing, as the orchestrator asked. The 4.82M copy was deleted on 26 Nov. Counts caches and timings stay under
  `/home/user/liminal-data/bench/`.
