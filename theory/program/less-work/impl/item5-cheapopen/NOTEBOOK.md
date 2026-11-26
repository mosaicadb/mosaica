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

---

# Item 5, step 2: the §7 prototype (behind `opts::CHEAP_OPEN`) — notebook

25 November 2026, second agent. Worktree branch `worktree-agent-a50388fcacbf52641`, fast-forwarded to
`claude/youthful-babbage-fposcj` (f39adeb: the harness, the opts mask, the byte test) before starting.

## Design as built (read with `../../referee/referee-cheap-open.md` §4 and §7)

- **Constants at open** (`crates/liminal/src/v2/cheap.rs`, `Index2::cheap`): computed by `v2::open` (store.rs) and by
  `build2`, never stored (no format change). Per cluster: unit tables of the centre's weights `Cl2::wm` through the
  codebooks `ExpTab::e` (entries as f64 sums of exact f32×f32 products), then each row's sum by one table look-up per
  stored code unit (`add_rows`). **Never from `Index2::ctab`** (the mandatory repair).
  - Deterministic levels: one f32 per (row, det level), **ϖ̂_ℓ(x) = fl32(m·r − η·Σ_{ℓ'≤ℓ} S^m_ℓ'(x))**, m·r and η the
    reader's own f32 values from the key (`item_scale`; `mn·a − mn²`, the init loop's f32 operations). This is
    Proposition C4 **realisation (b)** (ε_b = 0, ε_ϖ in the thresholds), the one the referee's binary-level check
    (Table R2) exercised with the library's own routines. The reader takes ϖ̂_ℓ exactly where it took m·r: the integer
    thresholds are the library's `int_thresholds` unchanged (ϖ̂_ℓ in the `mr` slot), the margins are `rtab_det` on
    (B^g, δ^g, σ^g) unchanged (H3 with ε_b = 0), and the float deterministic estimate is est = q·m + α·ϖ̂_ℓ + η·ŝ^q
    (Lemma C1 (a)), its float term 16u(|q·m + α·ϖ̂| + |η·ŝ^q|) fed the operands actually combined (M5). Thresholds per
    level (M3): at each deterministic level after the first the reader loads ϖ̂_ℓ for the live slots and makes the
    integer thresholds again (out thresholds; the in ones stay lazy as today). ε_ϖ per cluster = the largest over the
    det levels of (2⁻²³·max|ϖ̂_ℓ| + 2⁻⁴⁰·max(|m·r| + η·ΣA_P))·(1 + 10⁻⁶) — C4 (b) with a factor 2 and 4 of room. The
    reader adds |α|·ε_ϖ to c_in and takes it off c_out, unscaled by the dial (C3's K^ϖ), and adds it (rounded up) to
    the fixed term of the float intervals (the float det path and the randomised levels' h0).
  - Why (b) and not the per-part form (a) at the deterministic levels: LAION and glove's deterministic levels are one
    part each, so (a) and (b) store the same count (4 B per row and det level); (b) needs no new threshold kernel and no
    per-row f64 sum in the threshold routine (the byte test's costliest arm, t32, was the (a) form read cold), and its
    integer path is the one Table R2 checked bit for bit.
  - Randomised levels: one f32 per (row, level, part), b̂_P(x) = fl32(S^m_P(x)) (C4), and per (cluster, level, part)
    A_P = Σ_u max_v Σ_f |w_f E_f(v)| (≥ the largest over the rows). Reader: each part value becomes fl32(P^g − α·b̂_P)
    by one `fnmadd`; its bound err′_P = err^g_P + 2⁻²³·P^g_max + 3·2⁻²⁴·|α|·A_P (C5): the P^g_max term is folded into
    the group's table (`kern::group_lut`, P^g_max = |off| + step·Σ_u θ^max_u from the built table), the |α| term added
    per cluster in `run_cluster`. Nothing else in `rand_half` changes: c₀ = q·m + α·ϖ̂_{n_d−1} + η·ŝ^q is what the
    code computes with ϖ̂ in the m·r slot (C6's c₀^q).
  - Hand-over to the randomised levels on the integer path: today's formula, fl32(B^g + σ^g·Θ^g) with the allowance
    δ^g + (|B^g| + σ^g·THETA_MAX)·2⁻²³: the centre's part is not added there (it is in ϖ̂), so M6 does not arise.
  - Layout (the byte test's recommendation): separate contiguous arrays, `wd[l]` one f32 per row in row order (padded
    by 64), `br[lr]` per cluster, part-major (`boff[lr][ci] + p·rows + i`). Read in place (slot k = row a0 + k) by
    plain loads, else gathered (`_mm512_mask_i32gather_ps`; its AVX2 emulation, and `_mm512_fnmadd_ps`'s, added to
    `simd.rs`). The level-0 constant is read in the key pass (`run_cluster`'s init loop), in place of computing m·r.
- **Reader** (`q.rs`): the mask is read once per query into `Prep2::opts` (`prep2`; `unit` copies it).
  `open_cluster` sets `CQ2::cheap` when the bit is set, the plan uses combined tables (`Plan::gtab`, the default) and
  the index has constants. `enable_int` then takes the group's step σ^g (`kern::group_sigma`: `det_ext` at α = 0, the
  cluster's `ctab` read times 0; cached in `GQ2::sig_g`), and the levels read the group's quantised tables
  `GQ2::clut[l][slot]`: **slot 0 on σ^g (integer deterministic levels), slot 1 on per-part steps** (the float path and
  the randomised levels). Two slots per level, so the cache, shared by every cluster and every mode of a query, can
  never hand a level a table of the other step (defect 6). `kern::group_lut` = `combine_lut` at α = 0 with the opening
  cluster's `ctab` as the ignored argument (Proposition C2; test 2 checks bit identity for two different centre
  tables). Still per cluster: the centre products (α, dwa, nd), the margins, the level width. The prefetch of the next
  level's centre tables is skipped when cheap.
- **Fallbacks**: `Index2::compact` (the library's only mutation: this library has no inserts or deletes) gives an index
  without constants (`Index2::cheap` None), whose clusters open as before with the bit set (tested on synth4k).
  Clusters on per-cluster tables (`Plan::gtab` false; `Refiner` and `probe`, which use `cluster_q2`) are untouched.
- **Counters**: `Stats::cyc2` (new, 8 entries): `Q_INTSTEP` (cycles of `enable_int`), `Q_GLUT`/`Q_NGLUT` (group tables
  built: cycles, count), `Q_LVCONST` (the per-level ϖ̂ loads and threshold remake). `profile_approx` (python) returns
  `cyc ++ cyc2` (40 entries). With the bit, `P_TABLES` holds the group tables' builds (= `Q_GLUT`); the clusters'
  own table line is `P_TABLES − Q_GLUT` = ~0.
- Tests only: `opts::with_local` — a thread-local mask that `opts::get` prefers, so one test's switch cannot reach
  the tests running beside it (`prep2` reads it on the caller's thread).
- CLI (not the library): `--opts MASK` (process-wide, for any run) and mode `cheapcheck`
  (`crates/liminal-cli/src/cheapcheck.rs`: verify and exact identity on a real index; items, texts, and the referee's
  three constructed sets: a centre's direction, a corpus row, a centre with its group's deterministic coordinates
  projected out by least squares on the int8 basis rows).

## Tests (synth4k; `cargo test --release`)

- `v2::kern::tests::cheap_open_kernel_bound` (acceptance 1, 2): 600 trials × 64 rows × 2 parts in 8 regimes (uniform
  at 3 scales, heavy-tailed, sparse, w_q = α·w_m(1 ± 10⁻³), w_q × 10⁻⁴ and × 10⁻¹² with α ≈ ±1, |α| ≤ 30), rows
  with every unit at each of the 16 codes and random rows. Worst |error|/bound: **per-part 0.485, integer step 0.493**
  (76,800 part values). Group tables and σ^g bit-identical for two different centre tables; Σ largest entries ≤
  256·IHMAX. **Control** (b̂ from the stored 16-bit centre tables, no |α|·err_m): broken 18,346 times, worst 51× the
  bound — the test fails if the repair is undone.
- `v2::cheap::tests::the_constants_are_the_centre_sums_at_the_rows_codes`: every row, level, part of synth4k against
  a nibble-by-nibble f64 sum; ϖ̂ within ε_ϖ of m·r − η·S^m; a compaction has no constants.
- `v2::e2e::the_cheap_opening_is_sound_and_exact` (acceptance 3–5 on synth): plain, norm-sorted, 3 and 6 det levels;
  20 queries × 6 thresholds × {index int, index float on combined tables, default} × tol {0, 1e-3} × intervals
  {off, on}: verify clean (viol_det, viol_rand, cert_viol, imp_fail = 0), tol 0 sets = brute force = switch-off,
  tol > 0 within S(t)..S(t − tol), taken-in intervals hold, exact k-NN (k 1, 10, 100) ids = switch-off; rows entering
  each level (index path, tol 0): e.g. plain off [273664, 162514, 132992, 33545] vs on [273664, 162513, 132991,
  33541] (≤ 0.012%). Compacted index with the bit: exact, no group tables built.

## Runs (real data)

- **Indexes** (`/home/user/liminal-data/idx/item5-*`): LAION fits by `fit.py` with lw.py's arguments (pc 1000 and
  2000, seed 1000, `--query-sample qtrain_text.npy`; 507 s and 469 s on cores 0–1 under load); glove pc 2000 and yahoo
  pc 2000 fits copied (read only) from item 3's and item 4's fit directories. Encoded by this build's CLI
  (`liminal --v2 --index D --rebuild`), fingerprint 4f8b6411658cb03b; `build.json` written by hand
  (`/home/user/liminal-data/work/item5/buildjson.py`). The fits' `Xs.npy` deleted afterwards (disk).
- Merge note: the coordinator asked for the BUILD.lock convention (fde8b8f, then 65233b5). A full merge of the branch
  would have brought item 3's library change (adaptive.rs, opts.rs) into this worktree and changed the library
  fingerprint, staling the four encoded indexes; so both convention commits were **cherry-picked** instead (they
  touch only CONVENTIONS.md and lw.py). Item 3's and this item's edits to `opts.rs` (the table of bits) will need a
  trivial merge.
- **cheapcheck** (acceptance 3–5): LAION 1,000 AVX-512 with 30 queries a set (10 verified), every other run 20 (8);
  the AVX2 CLI (`RUSTFLAGS=-C target-cpu=x86-64-v3`, own target dir) opens the AVX-512-encoded indexes (same
  fingerprint and plans). All clean (RESULTS). The first runs used the shared lock, the rest `heavy`.
- **openprof** (acceptance 7), under TIME.lock + BUILD.lock on core 3, one thread: result in RESULTS. Finding: the
  level-1 threshold remake (`Q_LVCONST`) costs 1,100–2,500 cycles an opening; most of it is `int_thresholds`' f64
  division by η over every slot of the span when the survivors stay in place (occupancy above 0.3), ~2 cycles a slot.
  The tables line today is small because the approximate reader is lean (2 deterministic tables an opening).
- **Index open** (acceptance 8), CLI on core 3, one thread, 3 opens each (warm page cache after the first): constants
  LAION 1,000 0.59–0.66 s (first 1.09 s) of a 1.04–1.13 s open; LAION 2,000 0.58–0.64 of 0.79–0.86; glove 0.25–0.27
  of 0.47–0.58; yahoo 0.37–0.49 of 0.51–0.63. At build (3 threads): 0.46–1.24 s.
- **lw.py time** (acceptance 6): the machine was noisy even with both locks held (probe spreads 25–80% within a pass;
  most passes discarded at the 5% calibration tolerance): LAION 1,000 and 2,000 kept 2 passes of 9 tries, glove 3.
  Reruns with `--max-redo 25` queued (`times2.sh`).
- Tests (acceptance 9, through `heavy`): AVX-512 135 passed / 17 ignored (+ 4 CLI); AVX2 136 passed / 17 ignored
  (+ 4 CLI).

- **Timing reruns** (`times2.sh`, `--max-redo 25`): LAION 1,000 kept 5 of 24 tries, LAION 2,000 5 of 29. Exact-mode identity: LAION 1,000 all identical; glove exact k-NN 199/200 ordered lists, the one a reordering of the same ids (+inf scores of rows certified without their vectors; `scripts/knndiff.py`); glove exact timing: every pass discarded.
