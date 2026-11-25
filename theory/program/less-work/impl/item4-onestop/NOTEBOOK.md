# Item 4, first step: offline replay of the static one-price stop with the library's σ (risk 1), and the cheap τ̂ (risk 2)

What was run, in order, and the dead ends. Results: `RESULTS.md`; full tables: `out/tables.md` (from `tables.py`).

## 2026-11-25

### Setup
- Worktree branch `worktree-agent-a29eb29cfc6a8134e` had been created from `main`; moved (no commits of its own) to the
  work branch's head `03cd794` (`claude/youthful-babbage-fposcj`), where `impl/` and the handover live.
- **Library export (read only, nothing on the query path changes).** `crates/liminal/src/v2/adaptive.rs`:
  `Adaptive::centre_spreads(ix, q) -> (mu, sigma)`, every cluster's μ_c (the int8 centres, `Approx::centre_scores`) and
  σ_c(q) (`sigma_of`: 16 stored directions and the isotropic rest), computed on the scaled query (`Prep2::unit`) as
  approximate k-NN computes them, scaled back by 2^sh. `python/src/lib.rs`: `Index.centre_stats(q) -> (mu, sigma, n_c)`
  and `Index.entity_clusters() -> cluster of every entity id`. No existing function changed.
- Builds on cores 0–2: `cargo build --release -p liminal-cli` (9 min on a loaded machine), `maturin build --release`
  (12.5 min) into `/home/user/liminal-data/wheels/item4/`, installed with `--force-reinstall --no-deps` into the venv
  `/home/user/liminal-data/venv/item4` (`--system-site-packages`; the system python's pyliminal is untouched).
  The CLI and the wheel come from the same source, so the CLI's saved indexes open in the wheel without a rebuild
  (the library's source fingerprint matches); checked on glove (opened in 2 s, no encode).
- `cargo test --release -p liminal-index` after `make_synth.py`: 132 passed, 0 failed, 17 ignored (1,488 s on the
  loaded machine).

### Indexes (`build_idx.sh`, as `gates/open-cost/scripts/build_idx.sh`: fit.py --basis dual --seed 1000, LAION with
`--query-sample qtrain_text.npy`, then `liminal --v2 --index DIR --rebuild`), under `/home/user/liminal-data/idx/`:

| index | K | groups | fit / encode (s, shared loaded machine) |
|---|---|---|---|
| item4-glove-pc2000-s0 | 592 | 237 | 59 / 622 |
| item4-glove-pcby-n-s0 (1,087 rows) | 1,089 | 237 | 87 / 325 |
| item4-yahoo-pc2000-s0 | 339 | 9 | 156 / 401 |
| item4-yahoo-pcby-n-s0 (1,000 rows) | 677 | 9 | 203 / 380 |
| item4-laion-pc2000-s0 | 500 | 8 | 265 / 549 |
| item4-laion-pcby-n-s0 (1,000 rows) | 1,000 | | 261 / 507 |

`Xs.npy` is kept in each (pyliminal would rebuild from it if it ever found the saved index stale); delete when done.
The partition is the library's own k-means (fit seed 1000), not prep's `part_pc*_s0.npz`, so the replay's exact arm
is a re-run of the gate on another partition, not a copy of its numbers.

### Training queries
- glove item: `qtrain_item[:1000]`; LAION text: `qtrain_text[:1000]` (as the gate).
- yahoo item and LAION image: no separate training queries in prep, and gate A's corpus-row sample
  (`work/gateA/<name>/sample_nn.npz`) is not on this machine. `train_sample.py` draws 1,000 corpus rows (seed
  20261125) and finds each one's exact top 10 with itself excluded (faiss flat IP). Unlike the gate, the row stays in
  its own cluster's μ and σ (a small optimism on the training side only; both arms share it).

### Replay (`export.py`, `replay.py`)
- `export.py`: per query (test and training), library μ_c, σ_c from `centre_stats` (query zero-padded to the index
  dimension), and the exact μ_c = q·(cluster mean), σ_c = √(qᵀΣ_c q) (Σ_c about the mean, 1/n_c) from the corpus
  rows in the library's clusters (`entity_clusters`). Library μ is the cluster mean's score (not a unit centre's):
  median error 0.000σ, p10–p90 within ±0.03σ (±0.07σ LAION text).
- `replay.py`: four arms (exact; lib; lib μ + exact σ; exact μ + lib σ), each with the gate's fixed count in μ+ψσ order
  (ψ from training), the gate's own normal-order fixed count (cross-check), the one-price cut (τ̂ by 36-step bisection
  over all K, κ ∈ {1, 4, 16} from training; one cut ζ_c ≤ γ over all queries, rows at equal mean recall on test, as
  `orders.py` `oneprice` counts it), the same with γ carried from training (delivered recall), and the μ-only cut
  (σ replaced by each cluster's mean σ over training queries, the hardness gate's variant). Plus τ̂ restricted to the
  top 32/64 clusters by μ + 4σ, calibrated the same way (risk 2: does the cut care?).
- Cross-check against the gate (exact arm, 2,000 rows, one seed, rows over the normal-order fixed count at 0.95):
  yahoo 0.718 (gate 0.73), LAION image 0.677 (0.69), text 0.824 (0.81), glove 0.647 (0.64). The replay reproduces
  the gate on the library's partition.
- First tables used μ_lib/μ_exact as a diagnostic; meaningless where μ ≈ 0 (yahoo). Replaced by (μ_lib − μ_exact)/σ_exact.

### τ̂ (`tau_cheap.py`)
- First version of Newton had a bug: a converged iterate equal to the bracket end fell back to a 0.05 jump, so 6 steps
  did worse than 4. Fixed (closed bracket test, stop on a step < 1e-7).
- **The handover's restriction (top clusters by μ+4σ) is not an approximation of the full τ̂ on these data.** At τ̂
  the best clusters sit at z ≈ 3.5–4.5, and hundreds of clusters at z 4–6 each add 10⁻³–10⁻² expected rows, together
  10–30% of κk (glove κ=1: 15 clusters within z ≤ 4 of τ̂, 155 within 5, 375 within 6, of 592). So top-M sums miss
  1e-3 to 4e-2 of τ̂. A sound restriction is S = {c: μ_c + 6σ_c ≥ τ}, grown after the solve until no cluster within 6σ
  is missing (a comparison per cluster, no tail evaluation): errors < 4e-7.
- But the cut does not care which τ̂ is used, as long as γ is calibrated with the same rule: the top-32/64 τ̂ reads
  0.94–1.04 (top 64: 0.98–1.03) of the full τ̂'s rows at every recall (all six indexes' replay tables).
- Start point: the k-th best μ + 4σ is closer to τ̂ than μ + 2σ (τ̂ − t0 is 0.06–0.19 above the μ+2σ start on glove);
  Newton from it converges in about 4 iterations.
- Numpy times per query are overhead-dominated (an indication only, as the brief says).

### Machine
Load average 16–17 on 4 cores during the LAION builds (other agents' fits and encodes); only counts are cited.
After every run here had finished, the coordinator's convention update (CONVENTIONS fde8b8f) arrived: heavy commands
under `flock -s /home/user/liminal-data/BUILD.lock`. `build_idx.sh` and `run_one.sh` now take it per command; the runs
recorded above ran before it (they held no lock).

### Order of runs
`build_idx.sh` glove 2000, yahoo 2000, glove by-n, yahoo by-n (chain 1); `run_one.sh` on each; `chain2.sh`: LAION 2000
and by-n built and run. `replay.py` was re-run on glove/yahoo 2000 after adding the restricted-τ̂ arms and the new
diagnostics; `tables.py` last.
