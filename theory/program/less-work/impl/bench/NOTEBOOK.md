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
