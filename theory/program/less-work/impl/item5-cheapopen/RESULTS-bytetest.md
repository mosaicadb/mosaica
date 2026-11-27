# Item 5, step 1: the level-0 byte test — results

**Question** (`../../HANDOVER-implementation.md` item 5): the cheap opening stores one constant per row and level;
on level 0, which every candidate of every opened cluster reads, that is 4 B (f32) or 2 B (f16) beside today's 16 B.
What does it cost the level-0 scan, against the 900–1,400 u an opening saves? The handover's bound: "~500 u if the
scan is bandwidth-bound" for ~2,000 level-0 rows.

**Answer** [measured; synthetic codes in LAION's real level-0 layout, the library's own kernel; AVX-512 and AVX2;
55 interleaved passes, core 3, timing lock; ratios only, as the conventions require]: **go.** Stored in a separate
contiguous array and applied in the kernel, the constant adds **+0.34 to +0.47 cycles a row (f16) or +0.43 to +0.65
(f32)** out of cache, **5–8% (f16) or 8–12% (f32) of level 0's block time**. At 14 cycles a u (the open-cost study's
u, 6.7 ns at 2.1 GHz), that is **about 50 u (f16) or 65 u (f32) per 2,000-row opening** and 30 / 45 u per 1,000-row
opening: **3–7% of the 900–1,400 u saved**, a tenth to an eighth of the handover's 500 u bound. Level 0 is **not
bandwidth-bound**: in cache it is compute-bound (5–10 times the time of reading its bytes); out of L2 a plain read of
its bytes takes 54–60% of its time, and 25% more bytes raise that read by 21–26% but the scan by only 5–12%.

## How it was measured

`NOTEBOOK.md` has the details. A bench outside the library (`bytetest/`) runs `run_cluster`'s level-0 loop on the
integer path (dense candidates held in place, the library's prefetches, lazy in-thresholds) over clusters of 1,000
and 2,000 rows: LAION level 0 (32 units, 16 B a row, one scalar nibble row, 16-bit keys), thresholds set so that level
0 decides 86% of rows out and 10% of blocks take the lazy in branch. Each arm decides every row exactly as the
library does (checked); only bytes and operations differ. Regimes: **hot** (one cluster, L1/L2), **L3** (32 MB of
codes cycled), **DRAM** (512 MB of codes per layout, random order, every cluster cold). On this VM, L3 and DRAM come
out within a few % of each other: beyond L2 is one regime here. A cluster's level 0 is read once a query, so
**beyond-L2 is the regime that counts**; hot is the lower bound.

Units. *cycles a row*: TSC cycles per row entering level 0. *Blocks*: the level-0 block loop (what the study's u
measures, unprofiled here: 5.1–6.4 cycles a row beyond L2, against the study's profiled 13–16). *Init*: the per-row
set-up before it (slots, scale and m.r from the key, thresholds). Each variant is compared with its control (the same
code without the constant: the kernel copy, or the threshold-routine copy), which runs 1–7% faster than the library's
out-of-crate call.

## Results

**Table 1. Added cost of the constant at level 0, beyond L2 (DRAM regime; L3 within ±0.15 cycles a row), against its
control.** Quartile half-widths over 55 passes are 0.1–1% of a row's cost.

| variant | where the constant is | AVX-512, 2,000 rows: cycles a row added (blocks ratio) | AVX2, 2,000 rows | AVX-512 / AVX2, 1,000 rows | an opening, study u (2,000 / 1,000 rows) |
|---|---|---|---|---|---|
| **s16** | separate f16 array, applied in the kernel | **+0.35** (1.067) | **+0.34** (1.054) | +0.47 / +0.42 | **48–49 / 30–34** |
| **s32** | separate f32 array, in the kernel | **+0.44** (1.091) | **+0.44** (1.078) | +0.64 / +0.62 | **62–63 / 45–46** |
| i16 | after each block's codes (stride 576 B), f16 | +0.63 (1.137) | +0.58 (1.095) | +0.69 / +0.57 | 82–91 / 41–50 |
| i32 | after each block's codes (stride 640 B), f32 | +0.84 (1.173) | +0.67 (1.116) | +0.90 / +0.72 | 95–120 / 51–64 |
| t16 | separate f16 array, in the thresholds (referee §7 step 7) | +0.89 (blocks 0.996) | +1.23 (1.012) | +1.14 / +1.50 | 127–176 / 82–107 |
| t32 | separate f32 array, in the thresholds | +1.21 (0.991) | +1.45 (1.007) | +1.26 / +1.44 | 174–207 / 90–103 |

Blocks ratio: the variant's level-0 block time over its control's. For t16 and t32 the cost is in init.

**Table 2. Bandwidth- or compute-bound: today's scan against a plain read of its bytes (cycles a row, 2,000 rows;
1,000 rows alike).**

| ISA, regime | today's level 0: blocks (+ init) | read 16 B a row | read 20 B a row | read / scan | constant's cost in cache (any layout) |
|---|---|---|---|---|---|
| AVX-512 hot | 3.40 (+3.48) | 0.74 | 0.93 | 0.22 | +0.27 to +0.32 |
| AVX-512 beyond L2 | 5.07–5.12 (+3.9) | 3.08–3.12 | 3.79–3.88 | 0.60 | — |
| AVX2 hot | 4.11 (+3.35) | 0.69 | 0.87 | 0.17 | +0.28 to +0.32 |
| AVX2 beyond L2 | 5.59–5.79 (+3.8–3.9) | 3.05–3.23 | 3.77–3.93 | 0.55 | — |

- **In cache the scan is compute-bound**: its bytes take a fifth of its time to read. The constant then costs its
  operations (~10 cycles a block of 32: load or convert, multiply, convert to integer, split, add), +0.3 cycles a row
  in every layout.
- **Beyond L2 it is partly bandwidth-bound.** The kernel takes 1.6–1.9 times a plain read of its bytes: about 3.4
  cycles of arithmetic, overlapped with about 3.1 of memory, plus 1.7–2.6 not hidden. Four more bytes a row cost a plain
  read +0.67–0.80 cycles (+21–26%, linear in bytes) but the scan only +0.34–0.65 (separate) or +0.58–0.84
  (interleaved): the extra bytes mostly hide behind the arithmetic, more so as a second stream than in a longer stride.

## The trade, restated

| per opening of 2,000 rows (LAION), out of cache | cycles | study u (14 cycles) |
|---|---|---|
| saved by the cheap opening (handover, [model]) | 12,600–19,600 | 900–1,400 |
| handover's bound for the level-0 bytes, if bandwidth-bound | — | ~500 |
| measured, s16 / s32 | 690 / 880 | 49 / 63 |
| measured, i16 / i32 | 1,160–1,260 / 1,340–1,680 | 82–91 / 95–120 |
| measured, t16 / t32 (threshold form, as written) | 1,780–2,460 / 2,420–2,900 | 127–176 / 174–207 |
| keeping today's per-cluster path for level 0 instead | forfeits the level-0 table (91–123 u) and the integer step (210–290 u), shared by the deterministic levels | −300 to −410 of the saving |

Measured in the bench's own unprofiled scan units (today's level 0 = 5.1 cycles a row), s32 is +175 and s16 +137
"u" per 2,000-row opening: still a third of the 500 u bound, the remainder being what the arithmetic hides.

## Implication and recommendation

- **Go for the §7 prototype.** The level-0 bytes cost 3–7% of the modelled saving in the best layout and at most about
  a fifth to a quarter in the worst (t32, which is fixable); they do not threaten the 3–8% gain the handover models.
- **Layout: a separate contiguous array per (cluster, level, part) in row order, not interleaved with the codes.**
  The separate array is cheaper than interleaving on both ISAs and both sizes (by 0.1–0.4 cycles a row out of cache)
  and needs no change to the code layout or to `gather_rows`. It matches the prototype the referee asks for (constants
  computed at index open and kept in memory beside the index). Its lines must be prefetched with the codes' (the
  bench's s-arms add one prefetch per block, as `run_cluster` does for the scalar row).
- **Precision: f16 if its allowance (Theorem C3, Proposition C5) is carried; f32 costs only about 15 u more per
  2,000-row opening.** Build f32 first (the referee's sound form), with f16 as a later economy; at level 0 the
  difference is 0.1 cycles a row.
- **Where to apply it at level 0.** The referee's integer form puts it in the thresholds (t32/t16). As this bench
  wrote it (the constant read cold in the threshold routine, no prefetch) it is the costliest arm, +1.2–1.5 cycles a
  row out of cache, though in cache it costs what the in-kernel form does. So in the prototype, read the level-0
  constant where the row's other per-row data are already streamed (fuse it into the key pass with a prefetch) or apply
  it in the kernel; an in-kernel integer correction needs its rounding carried in the margins, which no referee has
  checked (NOTEBOOK, "Not done").
- **Do not keep the per-cluster path for level 0**: it would keep the integer step and level 0's table (300–410 u) to
  save 50–65 u.
- Out of scope here and still to measure in the prototype: the gather path (constants gathered with survivors), the
  per-level threshold recomputation at level 1, the deeper levels' per-part reads (§7 steps 7–10), and index-open time.

## Files

- `bytetest/Cargo.toml`, `bytetest/src/main.rs` (the bench), `bytetest/summarise.py` (tables).
- `out/avx512_run2.jsonl`, `out/avx2_run2.jsonl` (results), `out/run2_rates.txt` (decision rates per regime),
  `out/tables_run2.md` (every arm, regime and size), `out/avx512_run1_abandoned.jsonl` (the abandoned protocol).
- Binaries and build dirs: `/home/user/liminal-data/work/item5-bytetest/`.
- Rerun: `flock /home/user/liminal-data/TIME.lock taskset -c 3 ./l0-bytetest-avx512 rows=1000,2000
  regime=hot,l3,dram passes=55 mb=512 out=run.jsonl` (about 2 minutes, ~2.2 GB).
