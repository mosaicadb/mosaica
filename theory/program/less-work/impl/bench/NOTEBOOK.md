# Foundation agent notebook (switch mechanism, data prep, harness)

## 2026-11-25 phase 1

### Runtime switch
- `crates/liminal/src/v2/opts.rs`: `pub static OPTS: AtomicU64` (default 0), `get() -> u64`, `set(u64)`, `on(bit) -> bool`
  (all Relaxed). Bits reserved: `MEASURE_PRICED` 1<<0 (item 3), `ONE_PRICE_STOP` 1<<1 (item 4), `CHEAP_OPEN` 1<<2
  (item 5), `ROUTING_LEVEL` 1<<3 (item 6). Nothing reads them yet, so a zero mask is today's reader by construction.
- Rule for users: load the mask once per query (`let o = opts::get();`) and test bits on the copy; never per row.
- Python: module functions `pyliminal.set_opts(mask: int)`, `pyliminal.get_opts() -> int` (process-global; not per
  Index, unlike the open-cost study's instrumented `Index.set_opt`, which set `q::OPT` (u32) per call).
- Environment fixes needed: `pip install scipy` (make_synth/fit.py needs it), `pip install maturin`.
- pyliminal build: `cd python && taskset -c 0-2 maturin build --release -o /home/user/liminal-data/wheels`, then
  `pip install --force-reinstall --no-deps /home/user/liminal-data/wheels/pyliminal-*.whl` (system python 3.13).
  Release build of pyliminal ~5 min on 3 shared cores.

### Data prep
- Chain script `/home/user/liminal-data/prep/scripts/prep_chain.sh`: glove, then yahoo, then (after `dl/DL.done`)
  laion; each `THREADS=3 taskset -c 0-2 python3 -I gates/prep.py <name>`, log `/home/user/liminal-data/prep/<name>.log`
  ending in `exit <code>`.
- glove: done in 554 s (exit 0).
- cargo build --release OK; cargo test --release: 132 passed, 17 ignored, 0 failed (+4 in another target); pyliminal set_opts/get_opts checked.
- All four downloads complete (DL.done; img/text_emb_0 both (1000448, 512) f16). yahoo running at 19:43; laion queued in the chain.

## 2026-11-25 phase 2: harness (`lw.py`, `worker.py`, README.md)

- Design: a controller (system python, pinned to core 3 under `flock TIME.lock`) and one worker process per
  interpreter (JSON lines over pipes; the worker's stdout is a private dup so library prints cannot corrupt it). The
  controller sequences every call, so arms in different processes interleave slot by slot like arms of one process.
- Bindings additions (python/src/lib.rs, read-only): `explain_approx` now also returns `enter` (Stats::enter, rows
  entering each level), `blocks` (Stats::blocks), `st_groups` (Stats::groups); `Index(..., rebuild=True)` kwarg
  (False: a stale/missing index is an error, not a re-encode in place); `pyliminal.lib_fingerprint()`.
- Found: **a saved index is stale under any other library build** (build.rs fingerprint over every src/*.rs). The
  old bindings silently re-encode a stale index in place on `Index(dir)`. With several agents building their own
  pyliminal, opening someone else's index would re-encode it; the harness therefore opens with rebuild=False.
  Same-build switch arms on one index are the main design; cross-build arms need one index per build.
- Found: k-NN's `enter` is filled for the deterministic levels only (entries after `past_det` are 0 on glove;
  stored vectors read are `full_reads`).
- Counts cost: glove 1.18M, one kind, 11 psi x 1,000 queries x (knn_approx + explain_approx): 2.5 min.
- Machine: during the first debug timing (20:08) load average was 17 (three agents' cargo builds, an index encode,
  laion prep, all on cores 0-2); the calibration's compute part moved 7 to 30% between before and after a 6 s pass,
  so both passes were discarded. Core 3 is not isolated from load on cores 0-2 (shared L3 / memory, possibly SMT
  siblings on this VM). Expect discarded passes while builds run.
- Glove baseline counts (glove_pcby-n_s0, K 1089, G 237): recall 0.9 at psi 3.81 (30 clusters, 1.4 direct),
  0.95 at 4.17 (69), 0.99 at 4.96 (284); recall saturates at 0.9987 (psi 8).

### Baseline indexes (seed 0, fit seed 1000, today's default rules; main build, lib fingerprint 6ffe781042ecb34a)

Under `/home/user/liminal-data/idx/`; counts tables in `/home/user/liminal-data/bench/counts_<index>.md`.

| index | N | K | G | fit s | encode s | kind | psi @0.9 / 0.95 / 0.99 | clusters read @0.9 / 0.95 / 0.99 | read directly @0.95 |
|---|---|---|---|---|---|---|---|---|---|
| glove_pcby-n_s0 (1087 rows) | 1,183,514 | 1089 | 237 | 336 | 328 | item | 3.81 / 4.17 / 4.96 | 30.1 / 69.0 / 284 | 3.9 |
| glove_pc2000_s0 | 1,183,514 | 592 | 237 | 625 | 327 | item | 3.82 / 4.16 / 4.96 | 22.1 / 47.2 / 179 | 0.0 |
| yahoo_pcby-n_s0 (1000) | 677,305 | 677 | 9 | 425 | 390 | item | 4.78 / 5.70 / 7.79 | 8.3 / 18.2 / 67.3 | 0.1 |
| laion_pcby-n_s0 (1000) | 999,448 | 999 | 8 | 568 | 665 | image | 3.91 / 4.58 / 7.00 | 7.4 / 15.6 / 110 | 0.1 |
| | | | | | | text | 4.48 / 5.33 / 7.56 | 27.5 / 64.6 / 362 | 1.1 |
| laion_pc2000_s0 | 999,448 | 500 | 8 | 518 | 448 | image | 4.05 / 4.80 / 7.24 | 6.1 / 13.2 / 86.5 | 0.0 |
| | | | | | | text | 4.33 / 4.87 / 6.00 | 25.8 / 52.1 / 157 | 0.0 |

(Build times: this machine, cores 0-2 shared with three other agents' builds.) Glove saturates at recall 0.9987.
Note: at 2,000 rows this machine's measured constants send almost nothing to direct reads (glove 0.0 direct at
2,000), unlike the open-cost study's machine-time constants; the item-3 agent should check `measured_costs`.

### Self-test: A vs A' (same index, same process), LAION 1M default, text, 1,000 queries a slot

- Run 1 (`selftest_laion_text`, default tol 5%, max-redo 4): only 1 of 3 passes kept, 6 discarded (calibration moved
  3 to 27% within 70 s passes; load average ~15 from other agents' builds). Incomplete.
- Run 2 (`selftest_laion_text_tol20`, `--tol 0.2 --max-redo 6`): 3 kept, 2 discarded. Robust ratios A'/A at recall
  0.9 / 0.95 / 0.99: **1.021 [0.987, 1.090] / 1.016 [0.957, 1.631] / 0.992 [0.965, 1.028]** (per-pass range in
  brackets; the 1.631 is one pass hit by a stall, which the per-query median removes). So under the current load the
  harness resolves about +-2 to 3% on robust means with 3 passes, while single passes swing by up to 60%. Use >= 5
  passes and read the robust ratio, not one pass.
- While other agents build on cores 0-2, the 5% calibration gate rejects most passes; use `--tol 0.2` (or wait for a
  quiet machine) and report the tolerance used.
