# Flat against nested: notebook

25 November 2026 (machine clock). One agent. Times are the machine's clock.

## Set-up (10:56 to 11:15)

- Read: the referee's report on small cells (§4 F5, "What I would ask for" item 1) and its scripts `rcommon.py`,
  `r3_codedmemory.py`, `r5_bill.py`, `r7_spread.py`, `r8_tables.py`; the gate's `RESULTS.md` (method, S3), `common.py`,
  `fit_flat.py`, `fit_nested.py`, `accum.py`, `leaveout.py`, `subq.py`; the open-cost study's §1 and §5.1–5.2;
  chapter 6, §6.19; the harness's `TIMING.md`, `RESULTS.md` and `run_lib.py`.
- Inventory of the gate's working files: nested partitions (125, 31 rows) exist for seeds 0–2 on all three corpora;
  flat 250/500 fits exist for seed 0 everywhere and seed 1 on yahoo; per-cell statistics (`acc_*`) exist for seed 0 of
  glove and yahoo (all sizes) and for LAION seed 0 nested only (its flat 250/500/1,000 accumulations were not kept).
  Reused as they are; everything missing is computed into `/home/user/liminal-data/work/flat-vs-nested/`.
- Fitted (`fit.py`, the gate's recipe): glove 250/500 seeds 1, 2; yahoo 250/500 seed 2; LAION 250/500 seeds 1, 2.
  Two to nine minutes each on one core.
- `acc.py` = the gate's `accum.py` in float64 for the missing tags, one corpus pass per (corpus, seed). glove seed 1:
  4 minutes.
- Check of `arm_flat.py` against the gate: yahoo seed 0, flat 250, leave-out μ + ψσ, recall 0.9: 4,136 rows at
  ψ = 2, the gate's `lo_all.csv` figure exactly.
- Check of `arm_nest.py` against the referee: yahoo seed 0, 125-row sub-cells, 256-bit code (256 words) with the
  parent's spread, every parent open: 6,001 rows at 0.9 (the referee's r7: 5,967). int8 sub-centres read what the
  exact leave-out sub-centre reads (5,081 against 5,080): int8 is exact to this reader.
- ψ_p (the parent's multiplier in the best-P policy) 2, 3, 4 on yahoo 125 rows seed 0, every description: at the P
  that keeps rows within 10% of all parents open, rows differ by under 2% and ψ_p = 3 is best or level. Fixed at 3
  for the full run (the referee's r5 used 3) to cut the run time by three.
- The stored level on yahoo seed 0 (first look): at 250 rows, K/16 = 169 groups cut the centres scored from 2,709 to
  554 at 4% more rows (recall 0.9), √K = 52 groups to 1,301; at 2,000 rows, 339 to 157–166 at 4–5% more rows. In the
  range of chapter 6 §6.19 (3.6 to 10 times fewer at up to 5% more rows). ψ_g hit the top of its grid (4) in some
  settings, so the grid was extended to 6 before the full run.
- 11:14: `queue.py` started: per-cell statistics, then N and F arms, three cores (0, 1, 2), one thread each.
