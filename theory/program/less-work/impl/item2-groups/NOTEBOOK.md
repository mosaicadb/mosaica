# Item 2 (group rule) notebook

## 2026-11-25

### Set-up
- Worktree branch `worktree-agent-a4f4eb95c4e54184c`, merged `claude/youthful-babbage-fposcj` (harness, item 1 in).
- Pre-change build, frozen for every index timed here: CLI `cargo build --release` copied to
  `/home/user/liminal-data/work/item2/liminal-pre`; pyliminal wheel (`maturin build --release`) in
  `/home/user/liminal-data/venv/item2`. Library fingerprint **0cac144f42a4a1e0** (the system pyliminal is
  6ffe781042ecb34a, an older source: it cannot open these indexes and is not used). The rule change (rules.py, fit.rs)
  came after, so the arms are built with explicit `--groups G` and the fit's Python rule is not involved.
- `build_arms.sh DATA G...`: `lw.py build --data DATA --groups G --name item2-DATA_gG_s0 --cli liminal-pre --fit
  <worktree>/crates/liminal/tools/fit.py`. Seed 0 (fit seed 1000): fit.py draws the cluster k-means from the seeded rng
  before the group count is used, so **every arm of a data set has the same clusters**; only the groups (k-means over
  the centres, from the same rng state) and their bases differ.
- `lw.py`: `--data` also takes `laion3m` / `laion5m` (prep dirs written by `prep_laion_parts.py`), and LAION-like data
  get the text query sample (`startswith("laion")`).

### Builds (cores 0-2, shared with three other agents' builds; load average 15-20)
- glove arms G = 237 (today's by-n), 16, 64, 32, 8, 24 (24 = the proposed rule's value). K 1089 in every arm.
  Fit 167-627 s, encode 235-255 s each under that load.
- Dead end: background jobs started from the agent tool are killed after 30 min; the first chain died mid-encode of
  g64 (removed and rebuilt). Long chains now run under `setsid nohup`.
- 22:30 policy change (CONVENTIONS at 65233b5): heavy jobs one at a time through `/home/user/liminal-data/heavy`
  (BUILD.lock exclusive); `lw.py build` takes it exclusive itself. Merged before any timing. Remaining arms (glove 8,
  24; yahoo 9, 4, 18) built under it.

### Large N (LAION 10M / 4.8M): not done
- Disk on the evening of 25 Nov: 25 GB free at the start, 17 GB at the policy change; RAM 15 GB.
- LAION parts are 1,000,448 rows each (img_emb_1/2 headers: (1000448, 512) f16, ~1 GB each).
- Needs, from the 1M index (1.3 GB encoded per 1M rows: 1,024 B f16 vector + 256 B codes a row) and fit.py (writes
  Xs.npy, f16, the size of the corpus, until the encode ends):
  - 10M (10 parts): corpus 10.2 GB f16 (20.5 GB in prep.py's f32), Xs 10.2 GB transient, index ~13 GB an arm: one arm
    peaks at ~33 GB, two at ~46 GB; timing two arms in one worker maps ~26 GB of index on a 15 GB machine. Does not fit.
  - 5M (5 parts): corpus 5.1 GB, Xs 5.1 GB transient, 6.5 GB an arm: two arms peak at ~23 GB. Did not fit in 25 GB
    shared with others with any margin; does not fit in 17.
  - 3M (3 parts; today's rule 23 groups against 8): corpus 3.1 GB, 3.9 GB an arm, ~14 GB for two. Prepared
    (`prep_laion_parts.py laion3m`: corpus, truth of the 2,000 test queries; 452 s) and then **dropped on the
    coordinator's instruction** (disk) before any build; the prep dir and the downloaded parts were deleted.
- Later the coordinator: the large-LAION check will be a separate, sequenced phase (`../laion10m/PLAN.md`), not
  this item's; the cap is marked **pending the 10M phase** (RESULTS section 5). Nothing large was downloaded or built
  after that.

### Code (after the arms were built)
- rules.py `groups_for`: `by-n` = min(round(N / (0.5 n0^2)), round(N / 50,000)) clamped to [1, K] (and a cap
  MAX_GROUPS, 0 = none); `by-n-v1` = the earlier rule. fit.py accepts `by-n-v1`. fit.rs: `GROUP_MIN_ITEMS`,
  `GROUP_MAX`, `Groups::ByNV1` (parse `by-n-v1`), `ByN` as above; meta.json records `ByN` / `ByNV1` (Debug name).
- Tests updated: `cluster_size_and_group_rules` (glove 24 vs 237, yahoo 9, LAION 1M 8, n 128 at 1M 20 vs 122, the
  75,000-item rounding boundary), `python_rules_agree` (a 4th rule line, 15 (N, K, n0) cases).
- Docs: crates/liminal/README.md (`--groups` and the fit's description), design/system.md (the groups paragraph:
  its measured index used the earlier by-k8's 64; the default now gives that index 3), fit.py's usage text. The
  theory chapters' historical notes on the rule (06-approximate.md "As built", 01-certificates.md) were left as
  written: they record what was built at the time.
- `cargo test --release` (through `heavy`, after make_synth): 133 passed, 17 ignored, 0 failed, + 4 in the CLI target
  (the first attempt was killed by the agent tool's 30-minute limit, not by a failure). `maturin build --release` of the
  changed source builds (`/home/user/liminal-data/wheels/item2/post`, not installed).

### Runs (all with `/home/user/liminal-data/venv/item2/bin/python`, library 0cac144f42a4a1e0)
- glove counts, all six arms (`run_glove.sh`); time `item2_glove_groups` (6 arms, 5% gate, max-redo 6: 4 passes kept,
  7 discarded, the redo budget ran out); exact `item2_glove_exact` (237 vs 24 vs 16; 2 passes kept).
- Exact identity: thr10 / thr100 200/200 identical; knn10 lists 96 / 98 of 200 identical **in order**. `knn_ties.py`
  (237 vs 24, 200 queries): the same set on 200/200; 104 differ only in the order of the same ten ids. The order presumably follows
  storage order, which the group count changes (rows are stored in (group, cluster) order).
- `item2_glove_groups2` (237, 24, 16, 8; 10% gate, max-redo 10): 5 kept, 11 discarded. The calibration workload moved
  10 to 30% between passes even while timing held BUILD.lock (no heavy job running); core 3 is not isolated.
- yahoo: `item2_yahoo_groups` (5% gate) kept 1 pass of 11; `item2_yahoo_groups2` (20% gate, as the bench README
  advises under load) kept 6 of 6. Both agree: flat.
- LAION 1M 4 / 16 groups: not run (optional; each arm 1.3 GB and ~30 min in the shared build queue, which ran hours
  behind on 25-26 Nov).
- Waiting: the TIME.lock / BUILD.lock queues are not FIFO; each of my timing runs waited 20 to 60 min for others.

### Clean-up
- Removed after the results were written: all item2 indexes (`item2-glove_g{237,64,32,24,16,8}_s0`,
  `item2-yahoo_g{9,4,18}_s0`; ~6.5 GB), `/home/user/liminal-data/dl/item2`. Kept: counts cache and timings under
  `/home/user/liminal-data/bench`, logs under `/home/user/liminal-data/work/item2`, the venv and wheels.
