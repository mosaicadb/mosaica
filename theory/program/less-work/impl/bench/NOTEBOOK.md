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
