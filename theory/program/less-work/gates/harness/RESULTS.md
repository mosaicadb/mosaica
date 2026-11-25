# Harness results: the real library on this machine

Written as results arrive (the container has restarted once already). Every time below is a **ratio between arms
timed in one session** unless marked "this machine". Library: the head of this branch, bindings and CLI built with
`-C target-cpu=native` (NOTEBOOK.md). Data: LAION-400M part 0, 999,448 x 512 (prep.py), 1,000 image queries
(in-distribution) and 1,000 text queries (captions, out-of-distribution), k = 10. Protocol: TIMING.md.

## 1. Noise floor of this machine

[measured, LAION 999,448 x 512, `laion_pc2000_s0` (500 clusters), `run_lib.py time laion_pc2000_s0 laion_pc2000_s0
--passes 5`, 25 November 01:26–01:49 UTC; raw: `raw/noise_laion.md`]

The same index opened twice in one process and timed against itself, slot by slot (A A' for each kind and psi),
5 passes kept, 2 discarded by the calibration (it moved 7.0% and 8.5% across those passes).

- **The machine is noisy at the scale of seconds.** A short compute probe (20 in-cache matrix products) taken after
  every slot varied by 9 to 40% within a pass of about 3 minutes; once a whole slot (1,000 queries at 0.5 ms) ran
  6.5 times slower. Steal time in `/proc/stat` stays near zero, so this is not visible to the guest.
- **Per pass, plain means are not good enough:** the within-pass ratio A'/A of mean time per query has a standard
  deviation over the 5 passes of 1 to 10% at psi 4 to 8 (40% at psi 3 image, the 0.5-second slot with the stall).
- **The robust mean fixes most of it:** each query's median over passes, then the mean over queries. A'/A at the
  recall targets:

  | kind | recall 0.9 | 0.95 | 0.99 |
  |---|---|---|---|
  | image | 0.997 | 1.019 | 1.007 |
  | text | 1.000 | 1.023 | 1.006 |

  At the 18 grid points (2 kinds x 9 psi) the robust A'/A lies in 0.989–1.031.
- **Resolution.** For one build timed under this protocol (3 to 5 passes, slot-interleaved, robust mean), a time
  ratio within about **±3%** of 1 is not resolved; ±5% is resolved. A part of the floor may be the opening itself:
  text at 0.95 sat at 1.019–1.046 in every pass, as if the second opening of the same files were 2% slower
  throughout. Between configurations, build-to-build (seed) variance is larger than this floor (section 2), so a
  comparison of configurations needs several seeds, as the leaves study found (3 seeds resolve about 8 to 15%).
- Absolute (this machine): pc2000 at recall 0.95, 1.08 ms per image query and 3.8 ms per text query.
