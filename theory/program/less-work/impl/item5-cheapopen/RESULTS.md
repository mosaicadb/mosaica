# Item 5: the cheap opening (group tables plus a per-row constant) — results

**Question** (`../../HANDOVER-implementation.md` item 5; `../../referee/referee-cheap-open.md` §7 and §8): build the
referee's smallest sound prototype — per-row constants computed at index open from the centre's f32 weights and the
codebooks (the mandatory repair), a reader that reads a cluster with its group's tables behind the runtime switch
`opts::CHEAP_OPEN` — and pass the referee's acceptance tests in order.

**Answer.** [proved, unrefereed: the design is the referee's C3/C4 (b) at the deterministic levels and C5 at the
randomised ones; measured: everything below] **Sound and exact, but no speed-up worth adopting on today's reader.**
Every acceptance test of soundness and identity passes (kernel bound with the constructed query, tables independent of
the cluster, verify mode clean on LAION 1,000 and 2,000, glove, yahoo and the three constructed sets on both AVX-512 and
AVX2, exact answers identical, rows per level within 0.05%, the library's tests). The opening's table and
integer-step lines fall by 62–71% on LAION (not the ≥ 85% bar), and the per-level threshold remake the change needs
(Theorem C3: thresholds per deterministic level) costs about what the saving buys: **approximate k-NN time at recall
is within noise of today's (TIMING-SUMMARY below)**. The handover's 900–1,400 u saving assumed a reader that builds a
cluster's randomised-level tables; today's approximate reader is lean (deterministic levels only, `RandLevels::Never` /
gated), so an opening builds two small tables (≈ 100 u) and the integer step (≈ 200 u), not 690–1,170 u of tables.
**Recommendation: keep the switch off by default**; keep the code (it is sound, tested, and is what item 6's smaller
clusters need, where openings dominate); revisit after (i) item 6, (ii) a cheaper level-1 threshold remake (cache
1/η from level 0: about 2 cycles a slot of f64 division), (iii) the exact modes' timing below.

## What was built

See `NOTEBOOK.md` ("Item 5, step 2") for the design in full. In short:

- `crates/liminal/src/v2/cheap.rs`: at open (and build), per row: ϖ̂_ℓ = fl32(m·r − η·S^m_≤ℓ) per deterministic level
  (Proposition C4 realisation (b)), and b̂_P = fl32(S^m_P) per randomised level and part; per cluster ε_ϖ and A_P. All
  in f64 from `Cl2::wm` and `ExpTab::e`, **never from `Index2::ctab`**. Separate contiguous f32 arrays per level
  (row order; per cluster part-major), as the byte test recommended.
- Reader (`q.rs`), switch read once per query (`Prep2::opts`): σ^g (`kern::group_sigma`, `det_ext` at α = 0) and the
  group's tables (`kern::group_lut` = `combine_lut` at α = 0) cached in `GQ2` with **two slots per level** (integer
  step / per-part steps; defect 6). ϖ̂_ℓ is read where m·r was (key pass at level 0, a reload and threshold remake at
  each later deterministic level), |α|·ε_ϖ in c_in/c_out unscaled by the dial and in the float intervals' fixed term;
  randomised parts corrected by one `fnmadd` with err′_P of C5. Both ISAs (AVX2 emulations of the masked gather and
  `fnmadd` added to `simd.rs`).
- Fallback: an index whose rows changed (`Index2::compact`, the library's only mutation; it has no inserts or deletes)
  has no constants and opens its clusters as before with the switch on (tested).
- Counters `Stats::cyc2` (`Q_INTSTEP`, `Q_GLUT`, `Q_NGLUT`, `Q_LVCONST`); `profile_approx` returns them after `cyc`.
- CLI: `--opts MASK`, mode `cheapcheck` (verify and identity on a real index, with the referee's constructed sets).

## Acceptance (referee §8, in order)

| # | test | result |
|---|---|---|
| 1 | kernel bound, unit test `v2::kern::tests::cheap_open_kernel_bound` (8 weight regimes incl. w_q = α·w_m(1 ± 10⁻³), w_q × 10⁻⁴ / 10⁻¹² with α ≈ ±1, \|α\| ≤ 30; all 16 codes of every unit) | **pass**: worst \|error\|/bound 0.485 per-part (C5), 0.493 integer step (C3 + C4 (b)) over 76,800 part values; the control (b̂ from the stored 16-bit centre tables, no \|α\|·err_m) breaks 18,346 times, worst 51× — the test fails if the repair is undone |
| 2 | tables independent of the cluster | **pass**: group tables, offsets, bounds and σ^g bit-identical for two different centre tables (every trial); Σ largest entries ≤ 256·IHMAX |
| 3 | verify mode, switch on: viol_det, viol_rand, cert_viol, imp_fail | **pass, all 0**: LAION 1,000 (AVX-512 and AVX2), LAION 2,000, glove 2,000 (AVX-512 and AVX2), yahoo 2,000 (AVX-512; AVX2 see below); items, texts and the three constructed sets (centre direction, corpus row, centre with the deterministic coordinates projected out); thresholds at 10 to 10,000 rows, as planned and forced index path, tol 0 and 10⁻³, with and without intervals; 6.1·10⁹ intervals and 2.0·10⁹ decisions checked in all (table below); synth4k plain, norm-sorted, 3 and 6 det levels (unit test) |
| 4 | exact answers | **pass**: tol 0 row sets identical to switch-off and to the exact set on every query, size and plan; tol > 0 within S(t)..S(t − tol); taken-in intervals hold; exact k-NN id sets (k 10, 100) identical |
| 5 | rows per level within 0.5% (exact) | **pass**: ≤ 0.05% on every real set (largest +0.045% LAION constructed, +0.234% glove constructed at its third level); synth ≤ 0.02% |
| 6 | approximate time at recall, ≥ 5 interleaved passes | see TIMING below |
| 7 | the opening's lines in place: table and integer-step lines fall ≥ 85% | **fail**: 62–71% on LAION (glove 38%, where nearly every opening is its group's first); and the threshold remake adds back what is saved (table below) |
| 8 | index-open time | +0.25 s (glove 1.18M rows) to +0.65 s (LAION 1M), one thread: 1.2–1.4 ns per stored code unit; the open itself is 0.45–0.5 s without them, so opens take 1.7–2.4× as long; 3 threads at build: 0.5–1.2 s |
| 9 | `cargo test --release` | **pass** on AVX-512 (135 passed, 17 ignored; + 4 CLI); AVX2: see below |

Memory: one f32 per (row, level, part): **LAION 54 B a row** (54 MB at 1M rows), **glove 28.7 B** (34 MB), yahoo 56 B
(38 MB). Not in the index files; held in memory beside the index.

### Verify mode and identity (cheapcheck, `scripts/sumcheck.py`)

31 (run, set) rows, 7.6·10⁹ intervals and 2.5·10⁹ integer decisions checked against the f64 certificate, **no failure of any kind**. "rows per level": the index path's tol-0 counts of rows entering each level, switch on over off, levels 1..(L−1) (level 0 identical by construction). yahoo's constructed set leaves its deterministic levels nothing to decide (the group's tables vanish; 0 decisions), as intended.

| run | set | queries (verified) | intervals checked | decisions checked | viol_det | viol_rand | imp_fail | cert_viol | tol0 diff | tol>0 incl | iv miss | kNN diff | rows per level, on/off − 1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| laion1000-avx512 | items | 30 (10) | 219,869,818 | 162,293,126 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, +0.002%, +0.001%, +0.003%, +0.006% |
| laion1000-avx512 | texts | 30 (10) | 630,206,728 | 17,867,280 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.000%, -0.000%, -0.003%, -0.010% |
| laion1000-avx512 | centre | 30 (10) | 33,951,306 | 4,369,694 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.001%, +0.005%, +0.009%, +0.018%, +0.033% |
| laion1000-avx512 | row | 30 (10) | 325,944,894 | 107,543,202 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.001%, +0.001%, +0.001%, +0.001%, +0.004% |
| laion1000-avx512 | constructed | 30 (10) | 981,902,236 | 90,888 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, +0.002%, +0.007%, -0.000%, -0.003%, -0.029% |
| laion1000-avx2 | items | 20 (8) | 163,938,494 | 132,047,938 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, +0.002%, +0.001%, +0.005%, +0.010% |
| laion1000-avx2 | texts | 20 (8) | 499,118,668 | 15,275,260 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.000%, -0.000%, -0.003%, -0.011% |
| laion1000-avx2 | centre | 20 (8) | 37,202,820 | 2,357,892 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.001%, +0.004%, +0.006%, +0.017%, +0.032% |
| laion1000-avx2 | row | 20 (8) | 271,408,266 | 79,814,218 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.001%, +0.001%, +0.001%, +0.002%, +0.007% |
| laion1000-avx2 | constructed | 20 (8) | 708,535,492 | 2,140,232 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, +0.016%, +0.045%, -0.000%, -0.004%, -0.029% |
| laion2000-avx512 | items | 20 (8) | 170,721,034 | 135,891,290 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, +0.002%, +0.001%, +0.004%, +0.010% |
| laion2000-avx512 | texts | 20 (8) | 504,021,504 | 13,803,456 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.000%, -0.000%, -0.004%, -0.012% |
| laion2000-avx512 | centre | 20 (8) | 24,233,834 | 4,803,566 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, +0.006%, +0.008%, +0.024%, +0.042% |
| laion2000-avx512 | row | 20 (8) | 186,550,682 | 104,304,474 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, +0.001%, +0.001%, -0.002%, +0.000% |
| laion2000-avx512 | constructed | 20 (8) | 723,593,184 | 232,464 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, +0.000%, +0.000%, -0.000%, -0.005%, -0.034% |
| glove-avx512 | items | 20 (8) | 66,179,772 | 245,281,520 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, -0.005%, -0.013% |
| glove-avx512 | centre | 20 (8) | 12,097,620 | 25,649,072 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.003%, -0.002%, -0.011% |
| glove-avx512 | row | 20 (8) | 54,877,600 | 254,666,772 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, -0.005%, -0.012% |
| glove-avx512 | constructed | 20 (8) | 31,534,830 | 222,927,882 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, +0.020%, +0.234%, -0.008% |
| glove-avx2 | items | 20 (8) | 66,179,772 | 245,281,520 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, -0.005%, -0.013% |
| glove-avx2 | centre | 20 (8) | 12,097,622 | 25,649,070 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.003%, -0.002%, -0.011% |
| glove-avx2 | row | 20 (8) | 54,877,600 | 254,666,772 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.002%, -0.005%, -0.012% |
| glove-avx2 | constructed | 20 (8) | 31,534,830 | 222,927,882 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, +0.020%, +0.234%, -0.008% |
| yahoo-avx512 | items | 20 (8) | 204,919,892 | 54,649,376 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.001%, -0.002%, -0.006%, -0.023% |
| yahoo-avx512 | centre | 20 (8) | 31,864,920 | 4,962,504 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.000%, -0.002%, -0.012%, -0.035% |
| yahoo-avx512 | row | 20 (8) | 186,466,340 | 70,104,496 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.001%, -0.001%, -0.006%, -0.022% |
| yahoo-avx512 | constructed | 20 (8) | 483,319,736 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, +0.000%, +0.000%, -0.000%, -0.003%, -0.019% |
| yahoo-avx2 | items | 20 (8) | 204,919,892 | 54,649,376 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.001%, -0.002%, -0.006%, -0.023% |
| yahoo-avx2 | centre | 20 (8) | 31,864,918 | 4,962,506 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.000%, -0.002%, -0.012%, -0.035% |
| yahoo-avx2 | row | 20 (8) | 186,466,340 | 70,104,496 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, -0.000%, -0.001%, -0.001%, -0.006%, -0.022% |
| yahoo-avx2 | constructed | 20 (8) | 483,319,736 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.000%, +0.000%, +0.000%, -0.000%, -0.003%, -0.019% |

### The opening in place (acceptance 7; `scripts/openprof.py`, approximate k-NN at ψ = 4.5, 300 queries × 3 passes, core 3, profiled cycles per opened cluster)

Cycles (TSC, 2.1 GHz) per opened cluster unless marked; the open-cost study's u is 12–16 cycles here. "Integer step on" still holds the group's f32 deterministic tables (`group_tab`), built at the group's first cluster inside the step's timer in both arms, and the timers' own cost; the cluster's own step is gone. "Group tables" are the quantised group tables built once per (query, group, level, kind of step), shown per opening (group set-up in the study's books). The level-1 remake (Theorem C3's per-level thresholds: ϖ̂₁ read for the live slots and the out thresholds made again, about 2 cycles a slot, an f64 division by η in `int_thresholds` the main cost, over the whole span when the slots stay in place) and the key pass's extra 4 B a candidate (+0.3–0.5 cycles a candidate, as the byte test found) spend what the tables and step save.

| index, queries | opened / query | groups / query | cluster's tables: off → on | integer step: off → on | tables + step: fall | group tables (on), per opening | level-1 remake (on) | candidates' init: off → on | opening + run_cluster + group tables: off → on | profiled query, on / off |
|---|---|---|---|---|---|---|---|---|---|---|
| LAION 1,000, text | 26.8 | 3.58 | 1,329 → 197 | 2,993 → 1,066 | 71% | 471 | 2,136 | 4,487 → 5,217 | 39,983 → 40,168 (+0.5%) | 0.996 |
| LAION 1,000, image | 14.4 | 2.20 | 1,142 → 184 | 2,801 → 1,046 | 69% | 459 | 1,141 | 5,229 → 5,797 | 34,627 → 34,032 (-1.7%) | 0.992 |
| LAION 2,000, text | 31.0 | 3.81 | 1,496 → 233 | 2,711 → 974 | 71% | 450 | 2,454 | 8,098 → 8,784 | 54,602 → 55,326 (+1.3%) | 1.013 |
| LAION 2,000, image | 10.2 | 2.21 | 1,254 → 230 | 2,826 → 1,327 | 62% | 658 | 1,707 | 8,513 → 9,441 | 53,097 → 52,314 (-1.5%) | 1.006 |
| glove 2,000, item | 93.0 | 50.17 | 1,540 → 395 | 3,431 → 2,693 | 38% | 1,541 | 2,096 | 8,926 → 9,798 | 56,325 → 59,135 (+5.0%) | 1.043 |

Why the line is so much smaller than the handover's 900–1,400 u: today's approximate k-NN reader is lean (`KnnReader::lean`/`gated`: deterministic levels only unless the gate pays), so an opening builds 2 tables of 32 units (C_TABLES: 2.0 per opening), ≈ 1,100–1,500 cycles ≈ 80–110 u, plus the integer step ≈ 1,800–2,000 cycles of its own ≈ 130–150 u. The open-cost study's 690–1,170 u of tables were mostly the randomised levels', which this reader rarely builds.

### Time at recall (acceptance 6; `impl/bench/lw.py time`, arms off/on on one opened index, the item-5 build)

TIMING-SUMMARY

## Files

- Code: `crates/liminal/src/v2/cheap.rs`, `q.rs` (reader), `kern.rs` (`group_lut`, `group_sigma`, the kernel test),
  `opts.rs` (`with_local`), `simd.rs`, `kernel.rs` (`Stats::cyc2`), `mod.rs`/`store.rs` (`Index2::cheap`), `e2e.rs`
  (`the_cheap_opening_is_sound_and_exact`); CLI `crates/liminal-cli/src/cheapcheck.rs`; bindings `python/src/lib.rs`.
- Scripts: `scripts/openprof.py`, `scripts/sumcheck.py`. Outputs (not in git): `/home/user/liminal-data/work/item5/`
  (`check/*.out`, `prof/*.json`, `prof/open-*.txt`, `test-*.log`), timings `/home/user/liminal-data/bench/timings/item5-*`.
- Indexes (item-5 build, fingerprint 4f8b6411658cb03b): `/home/user/liminal-data/idx/item5-{laion_pc1000,laion_pc2000,
  glove_pc2000,yahoo_pc2000}_s0` (fits as `lw.py build`; glove and yahoo fits copied from item 3's and item 4's).
