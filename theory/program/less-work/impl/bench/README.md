# The less-work measurement harness (`lw.py`)

Builds indexes with the **current** library, counts what the approximate reader reads, times arms against each other
interleaved in one session (the protocol of `../../gates/harness/TIMING.md`), and checks the exact modes for identity.
It reuses the gates' design (`gates/harness/run_lib.py`: calibration, discarded passes, robust mean, interpolation;
`gates/open-cost/scripts/ab.py`: switch arms on one opened index) against the library as it is in the checkout.

Absolute times are this machine's (a shared 4-core VM) and are not to be cited; **ratios between arms of one session
are**.

## Arms

An arm is `[LABEL=]INDEX[+MASK][#GRID][%OP][@PYTHON]`:

- `OP` (optional; item 4): one-price settings for `Index.set_one_price`, `%kappa=16,m=8,f=1.0`, applied over the
  index's settings at open before each of the arm's calls; `cal=NAME` makes that stored calibration active
  (`Index.use_one_price`). They tag the counts cache name. The one-price stop runs where a usable calibration is
  active; bit `ONE_PRICE_OFF` (formerly `ONE_PRICE_STOP`, same bit) forces today's stop for a timing arm.

- `GRID` (optional; added for item 4): this arm's own grid of the psi argument, `#a:b:step` or `#x,y,z`, used by
  `counts` (no extension up or down: the grid must cover the targets) and by `time --psis auto`, which then times each
  arm only at its own bracketing points. Where the one-price stop is active (a stored calibration, bit `ONE_PRICE_OFF` clear) the psi argument
  is the one-price dial gamma (`v2::oneprice`), on another scale than today's psi, e.g. `IDX#1.5:6:0.25`. Without `#` nothing
  changes (the counts cache name gets a grid tag only for an arm with a grid of its own).

- `INDEX`: a directory, or a name under `/home/user/liminal-data/idx/`.
- `MASK`: the runtime switch mask (`pyliminal.set_opts`; `crates/liminal/src/v2/opts.rs`), an integer (`+4`, `+0x6`) or
  bit names joined by commas (`+CHEAP_OPEN,ONE_PRICE_OFF`). Default 0 (today's reader).
- `PYTHON`: the interpreter whose `pyliminal` runs the arm (default: the one running `lw.py`, i.e. the system
  python's pyliminal, the main checkout's build). Each distinct interpreter gets **one worker process**; the
  controller sequences every call, so slots of different workers are interleaved exactly like slots of one worker.

Examples: `laion_pc1000_s0` vs `laion_pc1000_s0+CHEAP_OPEN@/home/user/liminal-data/venv/item5/bin/python`.

## Commands

```bash
LW=/home/user/liminal/theory/program/less-work/impl/bench/lw.py
python3 $LW build --data glove [--pc by-n|M] [--groups by-n|by-k8|G] [--seed S] [--name NAME] \
                  [--cli YOUR/target/release/liminal] [--fit YOUR/crates/liminal/tools/fit.py] [-- more fit.py args]
python3 $LW counts ARM [ARM ...] [--kinds text]                 # recall + counts per psi (cached)
python3 $LW time   ARM [ARM ...] --out NAME [--passes 5] [--kinds text] [--psis auto|all|4,4.5] [--nq 1000]
python3 $LW exact  ARM [ARM ...] --out NAME [--passes 5] [--nq 200] [--modes knn10,thr10,thr100] [--approx-psi 4.5]
python3 $LW summary NAME
```

- **build** runs `fit.py` (`--basis dual --seed 1000+S`, LAION with `--query-sample prep/laion/qtrain_text.npy`, as
  the gates did) then `liminal --v2 --index DIR --rebuild`, on cores 0-2 with 3 threads, into
  `/home/user/liminal-data/idx/<name>` (default name `<data>_pc<pc>[_g<groups>]_s<seed>`). It writes `build.json`
  and deletes the fit's `Xs.npy` (the encoded index has its own copy). It never opens the index: the first open
  (which times the cost constants) is left to `counts` / `time` on core 3.
- **counts**: per (arm, kind): mean recall@10 against the exact truth and mean `explain_approx` counts on 1,000
  queries per psi, over the grid 2 to 8, extended up (10 ... 32) until recall >= 0.993 and down (1.5 ... 0) until
  recall <= 0.88. Cached in `/home/user/liminal-data/bench/counts/<index>__m<mask>__<fingerprint>__<kind>.json`
  (counts are deterministic for an index, mask and build). Prints a table and the counts interpolated at recall 0.9 /
  0.95 / 0.99.
- **time**: counts first (cached), then per pass: per kind a 200-query warm-up of every arm at psi 4.5, then per psi
  one slot (the 1,000 queries, each call timed) of every arm, the arm order rotated each pass; a calibration
  workload before and after each pass, the pass discarded and rerun (up to `--max-redo` 4) when it moves > 5%.
  `--psis auto` times only the grid points that bracket 0.9 / 0.95 / 0.99 for some arm. The summary gives per kind
  and target: psi, counts, the robust-mean time (per-query median over passes, mean over queries), interpolated
  linearly in recall and geometrically in time, and **the ratio to the first arm** with the range of per-pass ratios.
  Output: `/home/user/liminal-data/bench/timings/NAME.json`, `NAME_perq.npz`, `NAME_summary.{md,json}`.
- **exact**: identity of every arm's answers with the first arm's on `--nq` queries per kind: exact k-NN ids
  (`knn10`, also `knn100`) and the exact threshold's row sets at tol = 0 (`thr10` / `thr100`: t = the query's true
  rank-10 / rank-100 score); `--approx-psi` also compares `knn_approx` ids. Then the same modes timed as above (the
  "within 2%" bar). Any difference is logged with `<-- DIFFERENT`.

Machine load: core 3 is not isolated from cores 0-2 (shared cache / memory / host). While other agents build, the
5% calibration gate discards most passes; `--tol 0.2 --max-redo 6` with >= 5 passes and the robust ratio is what
worked (A vs A' self-test: robust ratios within 0.99 to 1.02 with 3 passes; NOTEBOOK.md). Report the tolerance.

Baseline indexes (seed 0, today's rules, main build): `glove_pcby-n_s0`, `glove_pc2000_s0`, `yahoo_pcby-n_s0`,
`laion_pcby-n_s0`, `laion_pc2000_s0` (opened only by the main build's pyliminal, fingerprint 6ffe781042ecb34a).

`counts`, `time` and `exact` re-execute themselves as `flock /home/user/liminal-data/TIME.lock taskset -c 3`, with
BLAS / OpenMP / Rayon at one thread (workers inherit it). They wait while another timing run holds the lock.

## Counts: what the bindings give

From `Index.explain_approx` (one query): `visited` (clusters read), `direct` (read directly), `index` (on the index
path), `groups` (groups set up, the reader's count) and `st_groups` (`Stats::groups`), `spreads` (clusters priced),
`touched` (rows touched), `full_reads` (stored vectors read), `past_det` (rows past the deterministic levels),
`clusters_open`, `gated`, `rand`, `batched`, `rekeys`; added for this harness: `enter` (rows entering each level, the
last entry the full vectors; `candidates` = `enter[0]`, rows entering level 0; the k-NN reader fills only the
deterministic levels, so later entries are 0 and stored vectors read are `full_reads`) and `blocks` (32-row blocks per
level). Not available: the time per phase is only via `profile_approx` (cycles, `PROF` on), not collected by default;
the open-cost study's per-open phase cycles (`profile_approx2`) exist only in its instrumented copy.

## Other agents' builds (IMPORTANT)

- Build your own pyliminal in your own venv; the system pyliminal stays the main checkout's build:
  ```bash
  python3 -m venv --system-site-packages /home/user/liminal-data/venv/<name>
  cd <your checkout>/python && taskset -c 0-2 /home/user/liminal-data/venv/<name>/bin/python -m maturin build --release -o /home/user/liminal-data/wheels/<name>
  /home/user/liminal-data/venv/<name>/bin/pip install --force-reinstall --no-deps /home/user/liminal-data/wheels/<name>/pyliminal-*.whl
  ```
  (`.cargo/config.toml` gives `-C target-cpu=native` when maturin runs inside the checkout.)
- **A saved index opens only under the library build that saved it**: the index key includes the library's source
  fingerprint (`crates/liminal/build.rs`; any edit to `crates/liminal/src` changes it). `pyliminal.lib_fingerprint()`
  gives a build's. The harness opens with `Index(..., rebuild=False)`, so a stale index is an **error**, never a
  silent re-encode of someone else's index. So: build your own indexes with **your** CLI (`build --cli
  <checkout>/target/release/liminal --fit <checkout>/crates/liminal/tools/fit.py --name <yours>`), and compare
  switch arms of **your** build on **your** index in one process (`IDX` vs `IDX+BIT`). That is the main design.
- A cross-build arm (your build with mask 0 against the main build) needs two indexes (same fit options and seed,
  each encoded by its own build) and two workers; the harness supports it, but note that each build times its own
  cost constants at first open (`compute-constants.txt`), which steer the path choice, so counts can differ between
  builds for that reason alone. Check `counts` before reading a time ratio.
- Builds older than `Index(rebuild=...)` / `set_opts` / `lib_fingerprint` (before the harness commit) are refused.

## Files

- `lw.py`: the controller. `worker.py`: the query worker (stdlib + numpy + pyliminal; one JSON line each way).
- `NOTEBOOK.md`: what was run, baselines, the self-test.
- Data and results stay outside git: `/home/user/liminal-data/{idx,bench}`.
