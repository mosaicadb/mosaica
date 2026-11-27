# Item 7 (small, sound, optional): notebook

Handover §7: port `01-reuse-sorted-range`, `05-reciprocal-step` and `04-candidate-buffer` from
`gates/open-cost/patches/` onto the branch with items 2 to 6 (base 9369f4a). Not ported: `02-integer-step-bound`
(changes answers), `03-prefetch`.

## 27 November

- **Base.** The worktree was created at the older merge base (3bb3974); moved to 9369f4a (no own commits).
- **What the base already had.** Reading `q.rs` against the patches: `KnnReader` already holds `cut: Option<Cut2>`
  (the centre score and sorted range the path choice found, taken by `visit` when ci and the k-th best match, bit for
  bit) and `cands: Vec<u32>` (the candidate list kept between visits). Both are in the shallow history's root
  (68fd78c, 22 Nov), and both stops (today's, `knn_with`, and item 4's one-price stop, `knn_oneprice_op`) set
  `rd.cut`. So 01 for approximate k-NN and all of 04 were already the library's; the open-cost study's patches were
  written against an older copy (`gen_patches.py` matches `coef: None, st }`, which the base no longer has).
- **What was left of 01.** The approximate threshold query's probe priced each index-path cluster at its sorted range
  (`Charges::choose` → `cut_rows`) and then found the same range again for the read (`cut_pre`). Ported: `choose`
  returns the `Cut2` on the index path, the read builds its `Pre::Open` from it (`q::open_pre`, now also `cut_pre`'s
  tail). Same inputs (q.m, the anchor is a OnceLock, t), so the same range.
- **05.** `combine_lut` has been restructured since the patch (two passes, the error terms four units at a time in
  f64 vectors). Ported as `vmulpd` by a broadcast 1/sc in place of the two `vdivpd` per four units (mag and qsum),
  in `part_quant`, which also serves `combine_lut_ext` (integer deterministic levels) and the cheap opening's
  `group_lut`. The test reference `combine_lut_unitwise` follows (the bit-exact test compares the two).
  `liminal-cli`'s `clcost` study tool calls `combine_lut` too (fixed; found when building the CLI).
- **Timing arms.** One opened index cannot hold two builds, and each build times its own constants at first open,
  so the before/after comparisons need switches: bits 10 `RCP_OFF`, 11 `CUT_AGAIN`, 12 `CAND_ALLOC`, each restoring
  the reader before that patch (for 04 and k-NN's 01: before the code the base already had). `lw.py` knows them by
  name. The k-NN visit's prelude (centre score, sorted range, candidate list) is now ticked into `P_CUT` (PROF only),
  so 01 and 04 have a line of their own; `P_TABLES` already held 05's.
- **Test** `item7_timing_arms_keep_the_answers` (synth4k, the three cost sets of `adaptives`, three visible sets, the
  six queries): every arm alone and all three, with and without `CHEAP_OPEN`, give the same approximate k-NN (both
  stops, answers and clusters read), approximate threshold rows, exact k-NN and exact threshold rows. Passes.
- Builds: CLI and pyliminal (venv `item7`, wheel `wheels/item7`, fingerprint 3ba9cf14c2e88131); indexes
  `item7-laion_pcby-n_s0`, `item7-glove_pcby-n_s0` (seed 0, default rules) by `lw.py build` with this CLI.
- Indexes built in 2 min (LAION: fit 104 s, encode 125 s) and 9 min (glove). `cargo test --release` on the
  measurement build: 145 passed, 0 failed (lib), the other targets ok.
- **stage1.sh** (first open under the timing protocol, `calib7.py` through heavy, `lw.py counts` of four arms):
  calibrations from 1,000 example queries a kind (LAION text: `qtrain_text[:1000]`; LAION image: item 4's 1,000 corpus
  rows, self excluded; glove: `qtrain_item[:1000]`), all usable. γ at 0.9 / 0.95 / 0.99: text 2.98 / 3.35 / 4.17
  (κ 16, m 16, f 1.15), image 2.61 / 3.01 / 3.96 (κ 16, m 8, f 1.0), glove 3.92 / 4.18 / 4.71 (κ 1, m 16, f 1.0).
  Today's ψ at the targets from the counts: text 4.47 / 5.31 / 7.48, image 3.91 / 4.58 / 7.0, glove 3.8 / 4.2 / 5.0.
  The counts of every arm equal the library's at every ψ (as they must with identical answers).
- **stage2.sh** per kind: `lw.py exact` identity (five arms, 1,000 queries, exact modes and approximate k-NN at five
  ψ, then at five γ with the kind's calibration), `ident_thr.py` (approximate threshold), `prof.py` (cycles).
- **The first `lw.py time` (four arms: today's stop and the one-price stop, each with and without item 7) took 11 min
  a pass and the calibration workload moved 16 to 37% between passes (host noise; the machine was otherwise idle),
  discarding 2 of 3 tries at 20%.** Stopped at 18:48 and rerun with two arms (today's stop, with and without all
  three patches) at tolerance 30%: 75 s a pass. The prof.py cycles cover both stops; the wall-time run only has to show
  that nothing got slower.
- **05 at query level is below resolution in cycles** (P_TABLES is 1.5% of a LAION query at these settings, 22 to 24
  cycles a unit: the kernel has been rewritten since the study's 52 to 93). An ignored bench (`combine_lut_speed`,
  commit 5018227, run pinned on core 3 under the locks, n 128, 96 units, 20,000 calls a round, 21 rounds alternating):
  15.01 against 15.32 cycles a unit on a step per part (0.980), 18.30 against 18.44 on the integer levels' common step
  (0.993). About 0.3 and 0.14 cycles a unit, which at 1,800 to 24,000 units a query is 0.01 to 0.03% of it. Kept as the
  three-line change it is (a product for a quotient); its switch and the bench were removed (the `div` parameter
  threaded through three kernels and the reader was the only complication).
- The bench's run at n 512 waited for TIME.lock behind the stage runs and was stopped by the session's time limit.
- Wall time rerun (two arms, today's stop, tolerance 30%): text 5 kept / 1 discarded, image 5 / 1, glove 5 / 0, about
  75 s a pass. Nothing slower (RESULTS.md).
- **Exact modes' time.** `lw.py exact` base against all three arms (200 queries, 5 passes; then glove base against
  RCP_OFF alone, 1,000 queries) put glove thr10 at 0.954 and 0.962 (arm without / library), the calibration workload
  moving 30 to 95% between passes. The exact path differs only by a product for a quotient in the table kernel, so
  this was drift: `abq.py` alternates the two arms query by query (order flipped each query and repeat) and gives
  0.999 to 1.003 on glove and LAION text, every mode.
- Indexes deleted (1.7 GB); calibrations lived in them. Then, on the final code (RCP_OFF and the bench removed):
  `cargo test --release`, the workspace build and the bindings (wheel `wheels/item7-final`, installed in venv item7).
