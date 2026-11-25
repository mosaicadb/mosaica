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
