# Item 5 (cheap open), step 1: the level-0 byte test — notebook

25 November 2026. The handover's half-day test (`../../HANDOVER-implementation.md` item 5, "Measure first"): what
one stored constant per row beside the level-0 codes costs the level-0 scan. Result in `RESULTS-bytetest.md`.

## What level 0 is in the code (read, not changed)

- Layout (`v2/mod.rs` `Index2::lcode/lscal/coff/soff`, `kern.rs` header): per level, per cluster, blocks of 32 rows;
  a block holds the level's code rows, one 16-byte row per 4-bit unit (byte p = row p low nibble, row 16 + p high
  nibble). LAION level 0 = 32 units = 512 B a block = 16 B a row, one part of 8 groups of 4 units; one scalar row
  (16 B a block: the norm-code nibbles); and a 16-bit key a row (`ahat`).
- Approximate k-NN reads level 0 on the integer path (`plan.int_det`, `CQ2::enable_int`). `run_cluster` (`q.rs`
  1862–2470): init (candidate slots, `State::reset_for`'s zeroing of the integer sums, item scale `s` and `m.r` from
  the keys, `int_thresholds_sel::<false, true>` — out thresholds only, the in ones lazily), then per block: idx load,
  live mask, software prefetch 8 blocks ahead (codes + scalar row), `int_level` (AVX-512: 8 × [load, 2 nibble masks,
  2 table loads, 4 byte shuffles, 8 adds/shifts], `order32`, two-word compare against thresholds and margins by norm
  code), lazy in-thresholds + `int_decide` for a block with a possible in, decided lanes marked as holes (dense
  candidates are held in place: an opened 1,000/2,000-row cluster whose rows all enter level 0 takes this path).
  AVX2 (`cfg(not(avx512f))`): `sums16::<2>`, `order16`, `look16`, `cmp2w` on 16-lane halves.
- Where the cheap-open constant would enter at level 0: the referee's integer form (§7 step 7, Theorem C3) puts it in
  the per-row thresholds, a = alr·(m.r − s·b̂) in f64 inside the threshold routine; the handover asks for the kernel
  form "acc − α·B_r". Both are measured.

## The bench (`bytetest/`)

A standalone cargo package (own `[workspace]`, path dependency on `crates/liminal`, the library's release profile),
not part of the library. `src/main.rs`:

- Data: synthetic codes and tables in the real layout (no LAION index existed: `/home/user/liminal-data/idx/` was
  absent and the LAION prep was still running). The kernel is data-oblivious (shuffles and adds), so code values do not
  change its cost; what does — the decisions — is set from the codes' own sums: thresholds and margins chosen so that
  level 0 decides 85–88% of rows out, about 10% of blocks take the lazy in-threshold branch, and nothing is taken in
  (LAION text 2,000 rows at recall 0.95: 14.5% of candidates reach level 1, Table 1B). A scalar check confirms the
  kernel's sums equal the table sums.
- Arms (all in one process, one opened `Data`): `lib` (the library's `int_level`, `int_thresholds_sel`,
  `int_decide`, in a replica of `run_cluster`'s aligned level-0 loop with its prefetches); `copy` (this file's copy of
  `int_level`, the control for the kernel variants); `i32`/`s32` (the copy also loads one f32 per row and adds
  round(B·α/σ) to Θ, split as Θ is, from 128 B after each block's codes — block stride 640 B — or from a separate
  contiguous array); `i16`/`s16` (the same with f16: stride 576 B, or a separate array; `vcvtph2ps`); `t0` (the library
  loop with this file's copy of `int_thresholds_sel`, control); `t32`/`t16` (the referee's form: the constant read in
  the threshold routine, separate f32/f16 array, no change to the blocks); `st16`/`st20` (a plain read of the block
  bytes, 16 or 20 B a row, same prefetches: the bandwidth floor). Constants are tiny nonzero values (f32 1e-9, f16
  0x0001) whose correction rounds to 0, so every arm decides every row exactly as `lib` (checked: counts identical),
  and no array is a zero page.
- Regimes: `hot` (one cluster, in L1/L2), `l3` (32 MB of today's codes cycled; the other layouts beside it), `dram`
  (512 MB of today's codes per layout, ~2.1 GB in all, clusters in a fixed random order; each cluster is read once a
  pass by one arm, so it is cold whatever the arm).
- Timing: `flock /home/user/liminal-data/TIME.lock taskset -c 3`, one thread, `rdtsc` around init and around the
  blocks of every cluster visit (TSC 2.100 GHz, constant). Builds on cores 0–2 (`taskset -c 0-2`, AVX2 with
  `RUSTFLAGS="-C target-cpu=x86-64-v3"`), target dirs under `/home/user/liminal-data/work/item5-bytetest/`.

## Runs

1. **Abandoned protocol** (`out/avx512_run1_abandoned.jsonl`, 7 passes): each arm ran a whole pass alone (0.1–0.4 s)
   in rotated order. The machine was loaded (load average 15–17: other agents' fits, prep and builds on cores 0–2), and
   the within-pass ratios spread 0.6 to 1.9, controls included (`copy`/`lib` 0.90–1.35). Unusable; kept for the record.
2. **Per-visit interleave**: visit j of pass p goes to arm (j + p) mod 11, so arms alternate every 3–20 µs and over 11
   passes each arm visits every entry of the sequence. A first try summed cycles over visits: a stall lands in a few
   visits of one arm and still threw quartiles to 0.15–6 on the contended core 2 (sanity run). Final statistic, as the
   harness does with per-query medians: per pass, each arm's **median visit** (clusters are statistically identical);
   per arm, the median over 55 passes of the within-pass ratio to `lib`, with quartiles. Quartile half-widths are
   0.1–1% — far tighter than the effects. `out/avx512_run2.jsonl`, `out/avx2_run2.jsonl`, rates in
   `out/run2_rates.txt`, all tables in `out/tables_run2.md` (`python3 -I bytetest/summarise.py out/*_run2.jsonl`).

## Observations along the way

- `copy` is 1–7% faster than `lib` (the library's `int_level` is an out-of-crate call; the copy is inlined), so each
  variant is charged against its own control (`copy` or `t0`), not against `lib`.
- The `l3` and `dram` regimes are within a few % of each other on this VM (both ~10–11 GB/s per core for the plain
  stream: 16 B in 3.1–3.5 cycles). What matters is in-L2 versus beyond-L2.
- The threshold arms' cost is almost all in init and almost all a cold, un-prefetched read of the separate constant
  array there (hot: +0.2–0.4 cycles a row; out of cache: +1.2–1.5). Fusing that read into the key pass with a prefetch
  would probably bring it near `s32`; not tried.
- Interleaving the constant with the codes costs more than a separate array (f32 +0.67–1.01 vs +0.43–0.65 cycles a
  row out of cache). Not investigated; a guess is that a second, independent stream gives the L2 streamer more misses
  in flight than a longer stride in one stream.

## Not done

- Real LAION codes (no index); sparse candidates (the gather path, where the constants must be gathered and compacted
  with the survivors); the levels after 0, and the per-level threshold recomputation of the integer form at level 1.
- The in-kernel integer correction (round(α·b̂/σ) added to Θ) is a cost stand-in: its soundness needs its rounding
  (≤ σ/2 a row) carried in the margins like the table's grid, which no referee has checked. The referee's sound form at
  level 0 is `t32`.
- Index-open time to compute the constants (handover item 5, "Not covered").
