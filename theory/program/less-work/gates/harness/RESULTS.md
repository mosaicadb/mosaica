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

## 2. Validation against the leaves study (LAION, 1,000 / 2,000 / 4,000 rows a cluster)

[measured, LAION 999,448 x 512, seeds 0, 1 and 2, `run_lib.py time laion_pc2000_sS laion_pc1000_sS
laion_pc4000_sS --passes 3` (slot-interleaved; 3 passes kept for seeds 0 and 1, seed 1 after 6 tries; **seed 2 kept
only 2 passes** of 7 tries, the other 5 discarded by the calibration, so it is below protocol and marked),
`validate.py valid_s0 valid_s1 valid_s2`; full tables with ranges: `raw/validation_3seeds.md` (all three),
`raw/validation.md` (seeds 0 and 1 only), per seed `raw/valid_s{0,1,2}.md`]

Time relative to the same seed's 2,000-row build at mean recall@10: mean over the 3 seeds (range over seeds), and in
brackets the mean over the two full-protocol seeds; beside it the leaves study's 0.96M figures (3 seeds, its own
interpolation; library ce07b42, a stratified sample of ten LAION parts; ours is part 0 and this branch's head):

| rows/cluster | kind | 0.9 | 0.95 | 0.99 | leaves study 0.9 / 0.95 / 0.99 |
|---|---|---|---|---|---|
| 1,000 | text | 0.86 (0.84–0.88) [0.87] | 0.96 (0.95–0.97) [0.97] | 1.26 (1.11–1.55) [1.34] | 0.80 / 0.83 / 1.35 |
| 4,000 | text | 1.26 (1.22–1.28) [1.27] | 1.18 (1.15–1.22) [1.17] | 1.05 (0.98–1.17) [1.08] | 1.30 / 1.20 / 1.07 |
| 1,000 | image | 0.93 (0.91–0.98) [0.95] | 0.85 (0.77–0.89) [0.83] | 1.00 (0.98–1.03) [1.01] | 0.92 / 0.84 / 0.72 |
| 4,000 | image | 1.40 (1.38–1.42) [1.41] | 1.35 (1.33–1.38) [1.34] | 1.20 (1.15–1.24) [1.22] | 1.36 / 1.40 / 1.45 |

Counts relative to 2,000 rows a cluster (deterministic; mean over the 3 seeds built, from `counts.json`):

| rows/cluster | kind | rows touched 0.9 / 0.95 / 0.99 | clusters read 0.9 / 0.95 / 0.99 | stored vectors 0.9 / 0.95 / 0.99 |
|---|---|---|---|---|
| 1,000 | text | 0.53 / 0.59 / 0.81 | 1.02 / 1.14 / 1.59 | 0.72 / 0.81 / 1.03 |
| 4,000 | text | 1.52 / 1.42 / 1.25 | 0.74 / 0.69 / 0.61 | 1.86 / 1.85 / 1.82 |
| 1,000 | image | 0.59 / 0.58 / 0.70 | 1.16 / 1.15 / 1.36 | 0.66 / 0.70 / 0.90 |
| 4,000 | image | 1.77 / 1.72 / 1.60 | 0.89 / 0.86 / 0.81 | 1.83 / 1.83 / 1.81 |

At 2,000 rows a cluster (this machine, robust mean): text 2.3 / 3.9 / 10–11 ms, image 0.8 / 1.2 / 3.8–4.1 ms per
query at 0.9 / 0.95 / 0.99; rows touched 51k / 101k / 343k (text), 14k / 29k / 167k (image).

**Agreement.** At 4,000 rows every figure but image at 0.99 is within 0.05 of the leaves study (text 1.26 / 1.18 /
1.05 against 1.30 / 1.20 / 1.07; image 1.40 / 1.35 against 1.36 / 1.40). At 1,000 rows text at 0.9 and 0.99 and
image at 0.9 and 0.95 agree within 0.09; the sign pattern (smaller clusters faster, except text at 0.99) is the same.

**Disagreements, and what explains them.**
- *Text at 0.95, 1,000 rows:* 0.96 here, 0.83 there. Our counts at that point: rows 0.59, clusters 1.14, stored
  vectors 0.81. The rows saving is there; the extra clusters (each costs about 30 µs here, section 3) eat most of it.
  A constants difference (our per-cluster cost relative to per-row cost) is the likely cause, not a counts one.
- *Image at 0.99:* 1.00 (1,000) and 1.20 (4,000) here, 0.72 and 1.45 there: our ratios are compressed towards 1.
  Our rows ratios at 0.99 (0.70 and 1.60) are as large as at 0.95, so the counts do not explain it; at 0.99 our image
  reader is at psi 7 to 7.5, where per-cluster and per-group set-up grow (clusters read 1.36x at 1,000 rows). Also
  the leaves study marks its 0.96M row preliminary and interpolated, and reaching 0.99 on image queries is at the
  edge of both grids (our psi 8 gives 0.992–0.993).
- *Text at 0.99, 1,000 rows* swings 1.11 to 1.55 between seeds: recall 0.99 lies between psi 6 and 7 for pc1000
  (recall 0.976 to 0.990), where time doubles; seed-to-seed spread in rows at 0.99 is 7.5% even at 2,000 rows.
  Text ratios at 0.99 are not resolved to better than about 20% with 3 seeds.
- Counts alone overstate the gain of smaller clusters: rows touched fall to 0.53–0.59 at 1,000 rows, time only to
  0.83–0.97, because clusters read (and their per-cluster costs) rise.


## 3. Cost model for arms the library cannot run (`timing.py`)

[model, fitted to the measured LAION timings of section 2 (seeds 0 and 1, 3 cluster sizes, 2 kinds, 9 psi each:
54 points per kind); `python3 timing.py fit` writes `model.json`]

Per dataset and query kind, time per query in microseconds (this machine):

    t = c0 + c_route * centres + c_cluster * clusters + c_row * rows + c_vec * vectors + c_group * groups

| kind | c0 | c_route (fixed) | c_cluster | c_row | c_vec | c_group (fixed) | in-sample rms |
|---|---|---|---|---|---|---|---|
| image | 291 | 0.029 | 17.8 | 0.0100 | 0.295 | 41.8 | 4.9% |
| text | 314 | 0.029 | 29.7 | 0.0176 | 0.193 | 41.8 | 5.9% |

- **Fixed terms.** c_route is measured on its own: the centre-scoring phase of `profile_approx` (P_PLAN) per centre,
  0.026–0.033 µs over the 9 builds (the library scores all K centres, 8-bit, 512-d). c_group is the library's own
  measured group set-up constant `grp_us`, 35–55 µs over the 9 builds, median 41.8. As `gates/open-cost` found, the
  library's `cl_us` is a fitted intercept, not an opening cost, and contains no group set-up; it is therefore not used.
  Fitting c_group freely instead gave 6 to 180 µs depending on the other terms (it trades with c0): not identifiable
  from these runs, so it is fixed.
- **Why per kind.** One model for both kinds has 16% in-sample rms error: a text query's rows go much deeper into the
  levels (rows past the deterministic levels: 90k of 815k at psi 8 for text, 5.6k of 279k for image), so its row
  costs 1.8 times an image row's. Adding that count (`past_det`) as a term brings one joint model to 6.6% (8% left
  out), but other gates cannot count it; the per-kind constants absorb it.
- **Error on configurations left out of the fit** (fit without one cluster size, every seed of it; predict the time
  ratio to the same seed's 2,000-row build at recall 0.9 / 0.95 / 0.99; 12 cases per kind):
  - image: rms **7.5%**, worst 12% (it under-predicts 4,000 rows at 0.9 by 11–12%, over-predicts 0.99 by 2–9%);
  - text: rms **12.8%**, worst 15%, and **biased**: every one of the 12 cases is too low by 10–15% (the 2,000-row
    build is about 12% faster on text than any smooth function of these counts says; not explained by the counts).
  - points (time at a grid point, left-out size): 7.6% rms image, 11.3% text; leaving out a seed instead: 6.3% and
    7.6% rms.
- **Error bar to quote:** a ratio from `timing.py` is good to about **±10% (image) and ±15% (text)** when the arm's
  cluster sizes are inside 1,000–4,000 rows and its counts are of the same order as the library's; it is not tested
  outside that, nor on GloVe or Yahoo (no model is fitted for them yet).

### How another agent calls it

    import sys; sys.path.insert(0, "/home/user/liminal/theory/program/less-work/gates/harness")
    from timing import relative, baselines, error_bar
    r = relative({"centres": 500, "clusters": 40, "rows": 80_000, "vectors": 1_300, "groups": 4.5},
                 "laion:text:pc2000:0.95")     # [model] time of that reader / the library's pc2000 build at recall 0.95
    baselines()["laion:text:pc2000:0.95"]      # the library's own mean counts and robust ms there

Baselines are named `laion:<text|image>:pc<1000|2000|4000>:<0.9|0.95|0.99>`. `vectors` defaults to the baseline's
vectors-per-row, `groups` to the baseline's own; say so when quoting. Quote results as [model], with the error bar.

## 4. Custom-partition build (for gate C)

**It works without changing the library**: passing the fit's own centres (and generator state) back gives the same
index (equal code and store hashes) and identical counts once the cost constants are the same.

`fit_custom.py` is `crates/liminal/tools/fit.py` imported unchanged with its first k-means call replaced: `--centres
C.npz` (key `C`, K x d, unit rows; prep.py's `part_pc<M>_s<seed>.npz` works as is) makes that call return the given
centres, and fit.py then assigns every row to its best centre, as always. `--rng-state S.json` restores the fit's
random generator to its state after the original k-means, so the groups, profile samples and verification rows are
drawn as the original build drew them. `--dump-centres` / `--dump-rng-state` record both from a normal fit
(`run_lib.py build --dump-centres` does it). Nothing under `crates/`, `python/` or `bench/` is edited.

Through the runner: `python3 run_lib.py build --data laion --pc 2000 --seed 0 --tag NAME --centres C.npz` (the `--pc`
then only names the directory; the cluster count is the number of centres any row picks).

- **Bit-for-bit, fit arrays** [measured, LAION, 2,000 rows a cluster, seed 0; fit-only run, 24 November 23:50]: with
  the fit's own centres and generator state passed back, `perm, cstart, mq8, msc, grp, V, lam, profile, qi, r2` are
  byte-identical to the original fit's. (The first attempt renormalised the given centres, which moved their last
  bits, flipped one near-tie row and changed every downstream array; unit rows are now passed through as given.)
- **Counts, generator not restored** (`laion_pc2000_s0_custns`: same centres, so the same 500 clusters and sizes, but
  the 8 groups and the profile samples drawn afresh): recall within 0.0013 and rows touched within 0.6% of the
  original at every one of the 18 (kind, psi) points; clusters read within 0.7%, stored vectors within 0.3%.
  Groups came out differently (sizes 52,971–193,782 against 18,299–220,852), so the group draw matters little to
  counts at this size.
- **Whole index, generator restored** [measured, `laion_pc2000_s0_cust`, built 25 November 03:12 on core 3]: the
  encoded index is the same: code hash `7e090ed52334b53e` and store hash `fbb9e21665c0966d`, both equal to the
  original's (`V.npy` and `lam.npy` differ in their last bits, from a one-thread instead of a two-thread BLAS, which
  the int8 encoding absorbs).
- **Counts:** with the original's cost constants (copied into the new index's `compute-constants.txt`), every count
  at all 18 (kind, psi) points (recall, clusters visited, direct and index, groups, spreads, rows touched, stored
  vectors, rows past the deterministic levels) is **identical** to the original. With constants timed afresh at its
  own first open (as any new build gets them), recall moved by at most 0.0006 and clusters, rows and stored vectors by
  at most 0.7%: the constants alone move counts by that much, which is the floor for any comparison of two builds.
  (`raw/counts/laion_pc2000_s0_cust.counts*.json`)
- Limitation: the assignment is nearest-centre by inner product. A partition whose rows are not each at their best
  centre (balanced or capped clusters, or a learned assignment) cannot be passed this way, because fit.py computes the
  assignment inline; it would need a patched copy of fit.py (a few lines) taking `assign` from the file too.

## 5. How to call the runner

    cd /home/user/liminal/theory/program/less-work/gates/harness
    python3 run_lib.py build --data laion --pc 2000 --seed 0           # fit + encode under WORK/idx/laion_pc2000_s0
    python3 run_lib.py build --data laion --pc 2000 --seed 0 --tag mine --centres C.npz   # your partition (section 4)
    python3 run_lib.py counts laion_pc2000_s0 [...]                    # recall and counts per kind and psi (core 3)
    python3 run_lib.py time A B C --passes 3 --out NAME                # slot-interleaved timing session (core 3)
    python3 run_lib.py summary WORK/timings/NAME.json --baseline A     # ratios at recall 0.9 / 0.95 / 0.99

Builds and timing share core 3 now (both take a lock; never run them at once). A LAION build takes 10–14 minutes,
`counts` about 5 minutes an index, a 3-arm 3-pass session about 15–30 minutes (more when passes are discarded).

## 6. Things about the library that surprised me

- **Stored vectors read barely depend on psi**: about 650–730 per image query and 1,250–1,480 per text query at 2,000
  rows a cluster from psi 3 to 8, while rows touched grow 70-fold; they scale with cluster size instead (1.8 to 1.9
  times at 4,000 rows, 0.7 to 0.9 at 1,000).
- **Text rows cost 1.8 times image rows**: text (out-of-distribution) queries carry 2 to 16 times as many rows past
  the deterministic levels (more at larger psi), so a count of rows alone does not price a text query like an image one.
- **The cost constants are part of the result**: they are timed at each index's first open and steer the per-cluster
  path; two opens of the same encoded index with different constants differ by up to 0.7% in counts. To compare
  builds by counts alone, give them the same `compute-constants.txt` (first line kept, the rest copied).
- **Opening the same index twice** in one process gave a persistent 2% time difference on text at recall 0.95
  (section 1): part of the floor may be where the mapping lands, not noise.
- The encoded index keeps its own copy of the vectors: the fit's 1 GB `Xs.npy` can be deleted after the encode.
