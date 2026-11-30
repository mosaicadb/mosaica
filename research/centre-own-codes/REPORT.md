# The cluster centres coded with the index's own code, LAION 9.65M

Date: 2026-11-29. Branch `perf/centre-own-codes`. Every number below was measured on LAION 9.65M (K = 3,107,
n = 512), rebuilt from the suite's fit by this branch. Queries ran single-threaded on core 6, warm, in an exclusive
slot, over the suite's 100 queries (50 image and 50 text) at k = 10. Today's path and the code were timed interleaved
on the same index, switched by `opts::CENTRE_CODE_OFF`.

There were two slots:

- **The first** (`run.sh`, `results/`) compared code lengths and two widenings: the query's psi, and a fixed 3.
- **The second** (`run2.sh`, `results2/`) timed the design as it now stands. That design is the code on by default
  at 32 bytes a centre over at most 128 directions, widened by a fixed 4 spreads, on a psi grid fine enough to
  compare the two arms at equal recall.

`tables.py` and `tables2.py` write `results/tables.txt` and `results2/tables.txt` from the CSV files.

## The short answer

With the code at its default widening of 4, approximate k-NN gives the same recall as today's path at every psi from
1.5 to 6.5, on both sets. The clusters it reads are also today's, to within 0.4 of a cluster on average (80.1 against 79.7 unfiltered at psi 6).

At matched recall, the median query is faster by:

- 11% at recall 0.9 unfiltered, and 20% at random-25;
- 1% and 10% at 0.95;
- 5% and 6% at 0.97.

p90 is level, between 4% faster and 2% slower.

The gain is largest where the stage that orders the centres is the larger part of the query:

- At psi 1.5 the whole query is 45% faster unfiltered (216 to 119 us) and 51% faster at random-25 (160 to 78 us).
- At psi 3 it is 30% and 39% faster.

At the high-recall settings the reads dominate. The stream there scores 500 to 900 clusters exactly, about 80 ns
each because the int8 centres are cold, so the ordering stage's p90 is worse than today's. Its median is lower than
today's up to psi 5.5, 6% higher at psi 5.75 (175 against 165 us unfiltered) and 16-29% higher at psi 6.5 (301
against 259 us unfiltered, 455 against 353 at random-25).

The exact-path stage, which certified an interval on each centre score, settled no cluster's cut on either set.
Following Joe's ruling it was removed from the branch.

## Recall-matched time (us, median and p90 over the 100 queries of each query's median of 3 runs)

The times at a target recall are interpolated linearly along psi between the two grid points that bracket it. The
grid was psi 1.5, 3, 4, 4.5, 5, 5.25, 5.5, 5.75, 6 and 6.5. Both arms reach each target at the same psi, since their
recall is the same at every grid point.

| set | recall | psi | query median, today / code | query p90, today / code | order stage median, today / code | order stage p90, today / code |
|---|---|---|---|---|---|---|
| unfiltered | 0.90 | 4.79 | 724 / 641 (-11%) | 1836 / 1878 (+2%) | 123 / 72 | 192 / 212 |
| unfiltered | 0.95 | 5.38 | 1194 / 1180 (-1%) | 4243 / 4338 (+2%) | 146 / 113 | 263 / 352 |
| unfiltered | 0.97 | 5.87 | 2001 / 1892 (-5%) | 7371 / 7437 (+1%) | 175 / 181 | 358 / 521 |
| random-25 | 0.90 | 4.28 | 488 / 391 (-20%) | 988 / 944 (-4%) | 130 / 78 | 184 / 180 |
| random-25 | 0.95 | 4.88 | 741 / 667 (-10%) | 2304 / 2233 (-3%) | 154 / 114 | 283 / 317 |
| random-25 | 0.97 | 5.25 | 1008 / 945 (-6%) | 3828 / 3696 (-3%) | 171 / 157 | 329 / 495 |

The noise between passes, measured by repeating today's arm six times in the first slot, was 3-10% for the query
median and 2-4% for the stage. So the differences of 1-6% at 0.95 and 0.97 unfiltered are within noise. The 10-20%
at random-25 and the 11% at 0.9 unfiltered are not.

## Per psi at widening 4 (`results2/tables.txt`)

| set | psi | recall today / code | query median today / code | order stage median today / code | clusters read | scored exactly |
|---|---|---|---|---|---|---|
| unfiltered | 1.5 | 0.416 / 0.416 | 215.6 / 118.8 | 102.7 / 32.7 | 1.0 | 91 |
| unfiltered | 3 | 0.571 / 0.571 | 241.6 / 169.7 | 104.0 / 35.9 | 2.4 | 107 |
| unfiltered | 4 | 0.807 / 0.805 | 390.9 / 310.9 | 109.0 / 47.0 | 9.6 | 171 |
| unfiltered | 4.5 | 0.867 / 0.865 | 570.0 / 473.1 | 114.7 / 58.7 | 15.7 | 229 |
| unfiltered | 5 | 0.924 / 0.924 | 836.7 / 756.6 | 129.1 / 81.2 | 28.2 | 337 |
| unfiltered | 5.25 | 0.942 / 0.942 | 1087.9 / 1015.2 | 138.6 / 98.7 | 37.3 | 409 |
| unfiltered | 5.5 | 0.957 / 0.957 | 1287.6 / 1325.1 | 152.8 / 126.2 | 52.0 | 519 |
| unfiltered | 5.75 | 0.964 / 0.964 | 1862.3 / 1763.6 | 164.8 / 175.3 | 63.0 | 580 |
| unfiltered | 6 | 0.976 / 0.976 | 2139.3 / 2020.3 | 184.4 / 186.2 | 80.1 | 667 |
| unfiltered | 6.5 | 0.986 / 0.986 | 3521.3 / 3480.5 | 259.0 / 300.6 | 140.4 | 908 |
| random-25 | 1.5 | 0.423 / 0.423 | 160.3 / 78.1 | 104.1 / 33.2 | 1.1 | 91 |
| random-25 | 3 | 0.675 / 0.676 | 202.8 / 123.3 | 105.6 / 37.6 | 3.5 | 112 |
| random-25 | 4 | 0.874 / 0.875 | 384.2 / 298.5 | 120.6 / 66.1 | 14.9 | 218 |
| random-25 | 4.5 | 0.920 / 0.920 | 567.7 / 465.5 | 137.6 / 87.8 | 28.5 | 324 |
| random-25 | 5 | 0.959 / 0.959 | 793.2 / 728.1 | 159.1 / 122.3 | 51.7 | 491 |
| random-25 | 5.25 | 0.970 / 0.970 | 1007.9 / 944.7 | 170.9 / 156.9 | 66.7 | 578 |
| random-25 | 5.5 | 0.973 / 0.973 | 1269.2 / 1158.1 | 189.0 / 180.9 | 85.0 | 659 |
| random-25 | 5.75 | 0.982 / 0.982 | 1629.8 / 1538.8 | 221.7 / 229.0 | 108.9 | 777 |
| random-25 | 6 | 0.984 / 0.984 | 1877.2 / 1834.9 | 254.1 / 304.7 | 137.0 | 882 |
| random-25 | 6.5 | 0.989 / 0.989 | 3615.1 / 3699.1 | 352.7 / 455.4 | 234.8 | 1,152 |

The order stage is P_PLAN + P_SPREAD + P_ORDER from the library's phase counters, so it holds the same work in both
arms.

- **Today** it is the int8 scan of every centre (73-82 us), the sigmas, and the stream.
- **With the code** it is the code's setup and scan, the sigmas, the stream, and the exact scores of the clusters the
  stream reaches.
  - The code's setup and scan take 9-17 us: the basis product over 128 rows, the tables, and 100 KB of nibbles plus
    12 KB of item scales. They take longer at high psi, where the rows read between queries evict them.
  - Each exact score costs 70-90 ns once the int8 centres are cold.
  - Above about 650 survivors (psi 6 and up) the stage costs more than today's whole scan of 3,107 centres, because
    the survivors are scored one at a time from memory that is no longer cached.

## Which widening (first slot, `results/`)

Each cell gives recall / the share of queries whose first cluster read is today's / the clusters scored exactly. The
code is 32 bytes over 128 directions, unfiltered; random-25 behaves the same. Today's recall is 0.416, 0.571, 0.924,
0.957 and 0.976.

| widening | psi 1.5 | psi 3 | psi 5 | psi 5.5 | psi 6 |
|---|---|---|---|---|---|
| the query's psi | 0.390 / 0.84 / 12 | 0.557 / 0.94 / 45 | 0.924 / 1.00 / 555 | 0.957 / 1.00 / 903 | 0.976 / 1.00 / 1,203 |
| 2 | 0.398 / 0.86 / 16 | 0.541 / 0.86 / 20 | 0.914 / 0.86 / 83 | 0.953 / 0.86 / 152 | 0.966 / 0.86 / 227 |
| 3 | 0.416 / 0.94 / 38 | 0.557 / 0.94 / 45 | 0.915 / 0.94 / 177 | 0.953 / 0.94 / 298 | 0.973 / 0.94 / 413 |
| 4 (the default) | 0.416 / 1.00 / 91 | 0.571 / 1.00 / 107 | 0.924 / 1.00 / 337 | 0.957 / 1.00 / 516 | 0.976 / 1.00 / 662 |

The rows' rule widens by the query's psi, and it fails at both ends:

- At psi 1.5 a widening of 1.5 spreads changes the first cluster read in 16% of queries, and recall falls 2.6 points.
- At psi 5 and above it scores 550 to 1,200 clusters exactly. At psi 5.5 and 6 that made the query level or 5-8%
  slower than today (first slot).

A fixed 3 keeps recall within 0.9 points. A fixed 4 is the least widening tried that keeps both recall and the first
cluster read as today's at every psi, so it became the default (`adaptive::CENTRE_PSI`). The reason a widening of 4
spreads is needed, rather than the 2 or 3 a normal law would suggest, is the tails of the code's error at 9.65M,
pooled over the 100 queries and the 3,107 centres:

| code | rms of error / spread | P(\|z\| > 2) | P(\|z\| > 3) | P(\|z\| > 4) | largest \|z\| |
|---|---|---|---|---|---|
| 16 B, 64 directions | 1.03 | 0.056 | 0.011 | 0.0026 | 9.2 |
| 32 B, 128 directions | 1.00 | 0.051 | 0.0097 | 0.0022 | 9.7 |
| 64 B, 128 directions | 0.97 | 0.046 | 0.010 | 0.0030 | 8.7 |

A normal law gives 0.046, 0.0027 and 0.00006. The spread is calibrated in its body (rms 1.00), but 1% of centres
lie beyond 3 spreads and 0.2-0.3% beyond 4. On the 1M LAION text index (K = 500) the tails were lighter, with
0.05-0.1% beyond 4, and a widening of 3 was enough there.

## The code length

I chose 32 bytes over at most 128 principal directions (`ccode::DEFAULT_BYTES`, `ccode::P_CAP`) from the first
slot's counts and timings over 16 B / 32 directions up to 64 B / 128 directions:

- **Against 16 B over 64 directions**, 32 B needs 30-45% fewer exact scores at every psi and widening, and keeps the
  first cluster read more often. Its scan costs 3-6 us more, and its order stage is level or better at every psi.
- **64 B over 128 directions** scores 15-20% fewer clusters again, but its scan costs 5-7 us more, and recall and
  stage came out the same within noise.
- **16 B over 32 directions** has the heaviest tails (1.8% of centres beyond 3 spreads) and loses recall at every
  widening.

## What was built

- **Encoding** (`v2/ccode.rs`).
  - The offsets of the centres from their row-weighted mean are coded in the centres' own principal basis, the
    eigenvectors of their row-weighted covariance.
  - The greedy nested allocation of the rows (`det_alloc_tree`, with an isotropic profile) spends the code's bits over
    the first `P_CAP` = 128 principal directions.
  - The directions up to the last one given a bit are kept as int8 rows, as a group's basis is. At 32 B there are 128
    of them.
  - A centre's coordinates are least-squares coefficients on those rows. The rest of the space is one more coordinate
    that never gets bits; its norm enters the stored error norm.
  - Each centre has the row code's item scale and one deterministic level, packed in 4-bit units in blocks of 32. It
    also has the weighted error norm, stored as a 4-bit code on the level's grid and rounded up, with escapes off the
    grid. Building it takes 0.3 s at K = 3,107.
- **Query.**
  - Every centre is scored with the existing fast-scan kernel: est = q.mu + s (off + scale S).
  - The spread of each centre's error follows the rows' level-width rule: the predicted error variance T at the mean
    stored norm sqrt(U), scaled by the centre's own stored norm.
  - The part of q outside the basis rows is bounded through the rows' Gram matrix.
- **Approximate order** (`adaptive::Refined`, today's stop).
  - Each cluster streams by today's key, with est + 4 tau in place of q.m.
  - A cluster is scored exactly with today's int8 kernel when it reaches the front of that stream, and is given out
    once its exact key is at least every widened key not yet scored.
  - The window, the stop, the batching of small clusters and the re-keys read only clusters scored that way.
  - The bucketed `TopStream` is fed as before.
- **Reused, moved or generalised, rather than copied.**
  - Used as they are: `det_alloc_tree`, `kern::build_lut`, `kern::part_sums2`.
  - Moved out so that groups and the centre code share them: `det_weights` and `det_levels` from `GroupPlan2::new`;
    `encode_det` with `DetCoder` from `encode_cluster`; `q::basis_product` from `group_q2r`.
  - Generalised: `int8_basis` to m columns (`int8_basis_cols`); the exact basis product to m rows
    (`setup::qv_exact_tm` and `vtm`, `q::qv_exact_m`).
  - Opened to the crate: `fit::eigh_desc` and the store's `Wr` and `Rd`.
  - The rows' encoding is unchanged: the code and store hash tests hold.
- **Format and option.**
  - The code is built by default (`BuildOptions::centre_code`, default 32; CLI `--centre-code BYTES`, 0 for none).
  - It is saved as `centre_code.bin` (format version 2), with the option recorded in index.json's options and in the
    build key.
  - It enters the plan hash, and so the measured constants' key, only when it is present, so an index built without
    it hashes as before.
  - An index.json saved before the option existed reads as no code. A missing file is refused with a message to
    rebuild.
  - `opts::CENTRE_CODE_OFF` gives today's scan on an index that has the code; it exists for tests and timing.
  - With the code, the build took 7 min 45 s on 10 threads, peak RSS 15.0 GB.
- **Tests.**
  - The spread is calibrated, and the file round-trips (`ccode::tests`).
  - With the widening at 1e9, the coded order reads today's clusters and gives today's answers and work
    (`the_centre_code_orders_as_today_when_widened`).
  - The code is saved, opened and on by default, and old options read as none (`the_centre_code_is_saved_and_opened`).
  - The approximate path's brute-force checks all run with the code on, since the fixture now has it.
  - The window test checks the stream against exact centre scores, so it runs with the switch off.

## The exact-path stage (removed)

The first slot built a certified interval on each q.m from the code's deterministic bound. A cluster was settled out
when the cut's row bound, taken over the whole interval, was below t. The test checked exact answers on every plan
and visible set.

At 9.65M the interval settled no cluster in exact k-NN, at random-25 (100 queries) or unfiltered (5):

- The support table leaves 2,800-2,940 of the 3,107 clusters open.
- The cut narrows each cluster's sorted range but almost never rules a whole cluster out.
- A cluster that is read needs q.m for its range and for its rows' estimates.

Exact times were unchanged: 157.6 against 157.1 ms at random-25, 100.7 against 100.1 ms unfiltered. The stage and
its interval code were removed, as Joe ruled.

## What is left

- **Not built: folding the interval into the sorted range and the row bounds.** Folding it into both would let the
  clusters that are read skip the f64 product too; that is the only form in which the interval could pay.
- **A norm grid fitted to the centres.** 290 of 3,107 centres escape the rows' 15-step grid at 32 B, and every escape
  is a scalar fix-up per query.
- **Survivors at high psi.** At psi 6 and up, 650 to 1,150 clusters are scored exactly from cold int8 centres at about
  80 ns each, which is why the order stage's p90 is worse than today's there. Two steps of the same rule could cut
  it: a second, finer level of the code read before the int8 centre, or a prefetch of the next survivors.
- **A 50M fit**, when the scale runs produce one. K grows faster than the clusters read, so the code should gain more
  there.

## Files

- `run.sh`, `results/`: the first slot. Code lengths and widenings in counts (`counts.*`), timings of three codes at
  the query's psi and at 3 (`time.approx.csv.gz`), exact k-NN (`time.exact.csv`, `exact-none.exact.csv`).
  `tables.py` writes `results/tables.txt`.
- `run2.sh`, `results2/`: the second slot, the defaults against today on the fine psi grid. `tables2.py` writes
  `results2/tables.txt`, the per-psi and recall-matched tables above.
- `run3.sh`, `results3/`: the third slot, the approximate threshold query and the one-price stop (below).
  `tables3.py` writes `results3/tables.txt`. `results3/paths.cal-today.json` and `paths.cal-code.json` are the two
  arms' calibrations. The harness is `v2::e2e::centre_code_paths`.
- The harness is `v2::e2e::centre_code_profile` (an `#[ignore]`d test). Its options are in its comment.

## The approximate threshold query and the one-price stop (third slot, `results3/`)

Joe ruled that the code ships only if it is part of the default query everywhere it can be. The two other
approximate paths now read the centres through the code as well (commit 066953ec8):

- **The approximate threshold query.** A cluster the support table leaves open is scored exactly only when its
  widened estimate could still put its key's upper bound at t. Every other cluster is out, as today's own bound would
  put it. At psi infinite every open cluster is scored, which gives the exact answer.
- **The one-price stop.** Its first priced clusters come from the same coded stream as k-NN's (`Refined`, keyed
  mu + 4 rad s). Its screen scores a cluster only when the widened estimate passes, and its rare top-up (a cut holding
  fewer than k rows) scores every remaining visible cluster.

Both reuse `Adaptive::centres_for`, the code-or-scan setup moved out of `knn_by`, with `CentreView`. On the synth
fixture, with the widening huge, both give today's answers and clusters on every visible set. At the default
widening the threshold query answers only items at or above t, and all of them at psi infinite.

**Paths that still score every centre:**

- the exact queries, which take an f64 q.m per cut cluster;
- the one-price calibration's offline replay, which is training (its refinement runs the coded reader);
- the legacy `spread` comparison arm (`knn2_fast`);
- the measured-constants timing;
- study and test helpers.

The run (`run3.sh`, 13:45-14:57 GMT on 2026-11-29):

- LAION 9.65M was rebuilt with the defaults.
- Each arm got its own one-price calibration, made as the binding makes one by default: recalls 0.9, 0.95 and 0.99 at
  k = 10, the curve's k 1 to 1,000, refined. It used 600 learn rows, half nearest each test kind's mean, with their
  exact 1,000 nearest, on 10 threads. The calibration took 1,174 s for today's arm and 1,216 s for the code's.
- The two calibrations are the same at their own k and at every target's gamma there (6.538, 6.889 and 7.649). They
  differ only in the 0.99 target's gamma at k = 30 and above, by at most 0.004.
- The arms were then interleaved on core 6, three timed runs each after one untimed:
  - the threshold query at the prep's 1% thresholds, on 40 queries (20 image, 20 text);
  - the one-price stop and the repeat of today's stop, on the 100 queries.
- The run hit the slot's 70-minute limit 1.5 minutes late. It stopped during the last section, today's stop at
  random-25, after 30 of its 100 queries (all image queries), so those rows are a partial cross-check only.

### Time at matched quality (us, median / p90 over the queries of each query's median of 3 runs)

Quality is answer recall against the true 1% for the threshold query, and recall@10 for k-NN. Times are
interpolated linearly along each arm's grid between the two points that bracket the target.

| path | set | quality | setting | today | code |
|---|---|---|---|---|---|
| threshold (1% share) | unfiltered | 0.90 | psi 2.09 | 39,168 / 120,924 | 39,227 / 120,724 |
| | | 0.95 | psi 2.47 | 53,114 / 172,699 | 53,163 / 179,635 |
| | | 0.97 | psi 2.77 | 71,369 / 222,225 | 71,530 / 221,833 |
| | | 0.99 | psi 3.51 | 125,515 / 319,454 | 125,889 / 311,363 |
| | random-25 | 0.90 | psi 2.09 | 17,709 / 45,093 | 17,672 / 45,433 |
| | | 0.95 | psi 2.47 | 25,029 / 69,778 | 24,732 / 70,710 |
| | | 0.97 | psi 2.77 | 36,797 / 98,619 | 36,821 / 98,534 |
| | | 0.99 | psi 3.52 | 77,812 / 156,684 | 77,411 / 156,205 |
| one-price stop | unfiltered | 0.90, 0.95 | - | not reached (0.967 at the lowest gamma tried) | not reached |
| | | 0.97 | 0.95 dial - 2.88 | 1,918 / 8,883 | 1,817 / 8,974 |
| | random-25 | 0.90 | 0.95 dial - 2.44 | 761 / 2,885 | 694 / 2,901 |
| | | 0.95 | 0.95 dial - 2.13 | 1,002 / 4,213 | 949 / 4,307 |
| | | 0.97 | 0.95 dial - 2.00 | 1,099 / 4,745 | 1,051 / 4,870 |
| today's stop (repeat) | unfiltered | 0.90 | psi 4.87 | 793 / 2,365 | 756 / 2,411 |
| | | 0.95 | psi 5.42 | 1,214 / 4,110 | 1,192 / 4,221 |
| | | 0.97 | psi 5.95 | 2,266 / 7,908 | 2,214 / 8,052 |
| | random-25, 30 image queries only | 0.90 | psi 4.03 | 457 / 1,022 | 382 / 935 |
| | | 0.95 | psi 4.37 | 498 / 1,136 | 422 / 1,046 |
| | | 0.97 | psi 4.50 | 515 / 1,182 | 438 / 1,090 |

Recall is the same in both arms at every setting of every path, to within 0.002. The clusters read are the same to
within one, with one exception: today's stop at random-25 and psi 6.5 read 174.7 clusters a query today against 156.5
with the code, but over 30 queries against 29, since the run stopped during that section, so the two are not over the
same queries.

- **Threshold query: level, a centre code that saves nothing.** At the 1% share the threshold is low enough that
  nearly every open cluster's widened estimate passes, so the code scores 2,770-3,100 of the 3,107 clusters exactly
  anyway. The code's scan is added on top. Against queries of 10-160 ms, all of that is about 0.1%, invisible in the
  times. The code saves nothing here and costs nothing measurable.
- **One-price stop: level to 5-9% faster.**
  - At random-25 the code is 9%, 5% and 4% faster at recall 0.9, 0.95 and 0.97. p90 is level, 1-3% slower.
  - Unfiltered at 0.97 it is 5% faster, with p90 level.
  - These gains are within the 3-10% noise between passes, except perhaps the 9% at 0.9.
  - The code scores 240-880 clusters exactly at those settings, because the one-price stop's screen admits many
    clusters.
- **Today's stop, repeated:** unfiltered at 0.9 / 0.95 / 0.97 the code is 5%, 2% and 2% faster. Commit 8ab96ccb7
  measured 11%, 1% and 5% on the same grid points, so the high-recall gains are within noise. At psi 1.5 the query
  falls from 185 to 122 us (34%); 8ab96ccb7 measured 216 to 119 us.

**For your attention (not a decision for this change): the default calibration misses badly at 9.65M.** At its own
dial for recall 0.95, the one-price stop reached recall 0.998 unfiltered and 0.997 at random-25. There it reads
1,187 and 697 clusters and takes 81 ms and 18 ms a query, in both arms. Today's stop reaches 0.957 in 1.3 ms. To land
near the targets the dial has to come down by 2 to 3 gammas, and even 3 below still gave 0.967 unfiltered.

The calibration's 600 learn rows were chosen by distance to each kind's mean, as the test queries are split. Either
they behave unlike the test queries, or the refined gammas overshoot at this size. Calibrating the stop at this size
is a separate question; it affects both arms alike.

### What the three slots say for the ship rule

With the code on everywhere it can be (approximate k-NN's today's stop, the one-price stop, the approximate threshold
query), no measured path is slower at matched quality beyond the noise:

- **k-NN's today's stop** gains most where the centre stage is a large share of the query. That is 34-51% at psi 1.5,
  30-39% at psi 3, and 5-20% at recall 0.9 depending on the set. At 0.95 and 0.97 the gain is within noise.
- **The one-price stop** is level to a few percent faster.
- **The threshold query** is level.
- **p90** is level everywhere: from 4% faster to 3% slower.
- **The order stage's own p90 is higher at high recall,** because the stream scores 500-1,150 clusters exactly from
  cold int8 centres. This is a part of the query, not the whole.
- **Cost:** 36.5 bytes a centre (113 KB at K = 3,107), 64 KB of basis, and 0.3 s of build.

## Review fixes before merge (30 November 2026)

An independent review asked for fixes before the merge; they change the hot path, so `run4.sh` times the result again
(below, once run).

- **The centre scores the screens need, scored together.** The threshold query scored its screen's survivors one at a
  time: 2,770-3,100 clusters at 70-90 ns each when cold, against about 25 ns a centre in today's batched scan, or about
  +180 us a query (+0.4-1.1% of the median, +2.4-2.7% of p90 at psi 1.5 in `results3/`). Now a screen collects its
  survivors first and scores them together (`CentreView::score_all`): with today's scan of every centre when they are
  at least `adaptive::BATCH_SHARE` (0.3) of the centres, so that the cost is at most today's scan plus the code's
  (about 75 + 9 us at K = 3,107); else one at a time in row order with the next rows read ahead. The one-price stop's
  screen and top-up do the same. The k-NN stream scores one at a time as before: it scores what reaches its front,
  91 to 1,150 clusters a query, and a stream cannot batch what it has not yet reached.
- **One stream for both arms.** The k-NN stream is now `Refined` with the code on or off; off, its widened keys are the
  exact scores, so it gives the clusters out in today's order (the tests check it). The one-price stop's first
  selection is the same stream (one implementation for both arms, where there were two). Without the code this adds
  a small heap of the clusters at the front to today's stream; `run4.sh` times today's arm through it.
- **Shared code:** the key bound (`Adaptive::bound_at`), the norm grid (`norm_grid`) and its offset (`norm_kmin`,
  which also keeps the offset finite and in range for one centre or many alike), and one nibble reader (`kern::nib`).
- **Tests added:** `Refined` on made-up keys (exact order across re-keys, scoring every cluster above the one given
  out and none below it, nothing scored twice); the fixture at a finite widening covering every centre of each query
  (synth4k's largest error is 6 to 10 spreads, so the default 4 covers no query there), where k-NN, the threshold
  query and the one-price stop decide exactly as with the code off while skipping clusters; one centre and identical
  centres.

## The re-timing after the review's fixes (`run4.sh`, `results4/`)

The run took place on 30 November 2026, 00:32-00:44 GMT:

- LAION 9.65M rebuilt with the final code and default options: 7 min 42 s on 10 threads, peak RSS 23.3 GB.
- Today's path against the code, interleaved on core 6, 3 timed runs each after an untimed one.
- k-NN by today's stop on the 100 queries (`tables-knn.txt`).
- The threshold query at the 1% thresholds on 40 queries (`tables-threshold.txt`).
- Today's arm now runs through the same `Refined` stream, with the exact scores as its keys.

**k-NN at matched recall** (us, median / p90; linear in psi between the bracketing grid points; both arms reach each
recall at the same psi):

| set | recall | psi | query: today / code | order stage: today / code |
|---|---|---|---|---|
| unfiltered | 0.90 | 4.79 | 693 / 1,826 against 634 / 1,700 (-9% / -7%) | 116 / 171 against 69 / 177 |
| unfiltered | 0.95 | 5.39 | 1,220 / 3,955 against 1,153 / 3,948 (-5% / 0%) | 139 / 246 against 111 / 331 |
| unfiltered | 0.97 | 5.84 | 1,781 / 6,682 against 1,791 / 7,024 (+1% / +5%) | 167 / 305 against 158 / 467 |
| random-25 | 0.90 | 4.36 | 705 / 1,442 against 645 / 1,341 (-9% / -7%) | 133 / 193 against 86 / 194 |
| random-25 | 0.95 | 4.83 | 974 / 2,739 against 894 / 2,595 (-8% / -5%) | 151 / 257 against 118 / 300 |
| random-25 | 0.97 | 5.25 | 1,376 / 4,607 against 1,335 / 4,334 (-3% / -6%) | 180 / 343 against 166 / 453 |

**k-NN per psi** (query median, today against the code, with recall): the full table, with p90 and the stage, is in
`results4/tables-knn.txt`.

| psi | unfiltered | random-25 |
|---|---|---|
| 1.5 | 205 against 118 (-42%), recall 0.416 both | 173 against 89 (-48%), 0.423 |
| 3 | 241 against 170 (-29%), 0.571 | 232 against 152 (-34%), 0.678 / 0.679 |
| 4.5 | 531 against 470 (-11%), 0.867 / 0.865 | 754 against 697 (-8%), 0.923 |
| 5 | 811 against 747 (-8%), 0.924 | 1,088 against 997 (-8%), 0.964 |
| 5.5 | 1,330 against 1,262 (-5%), 0.957 | 1,665 against 1,674 (+1%), 0.976 |
| 6 | 1,989 against 2,035 (+2%), 0.976 | 2,946 against 2,806 (-5%), 0.985 |
| 6.5 | 3,361 against 3,374 (0%), 0.986 | 5,245 against 5,125 (-2%), 0.989 |

**The threshold query per psi** (ms, median / p90 over 40 queries; recall of the true 1%, the same in both arms):

| psi | answer recall | unfiltered: today / code | random-25: today / code |
|---|---|---|---|
| 1.5 | 0.761 | 21.57 / 43.21 against 21.22 / 43.00 | 9.41 / 13.65 against 9.44 / 13.60 |
| 2.5 | 0.954 | 53.17 / 177.72 against 53.13 / 176.24 | 24.31 / 64.53 against 24.70 / 65.80 |
| 3.5 | 0.993 | 126.82 / 333.35 against 126.84 / 335.23 | 70.90 / 150.53 against 70.80 / 149.95 |

The re-timing agrees with the earlier slots, within the 3-10% noise between passes:

- **k-NN.** The query is 42-48% faster at psi 1.5 and 29-34% faster at psi 3. At matched recall it is 9% faster at
  0.9 and 5-8% faster at 0.95. At 0.97 it is level unfiltered (+1%) and 3% faster at random-25. p90 runs from 7%
  faster to 5% slower.
- **Order stage.** Its median is lower everywhere at matched recall. Its p90 is higher at 0.95 and 0.97, by 17-53%,
  because the stream there scores 500-700 clusters one at a time from cold memory.
- **The threshold query.** With its screen's survivors batched into today's scan, it is level everywhere: within 1.6%
  at every psi on both sets. The code saves nothing there, and with the batching it now costs nothing measurable
  either.
- **Today's arm through the stream.** Its times match the earlier slots' today arms, for example 205 us at psi 1.5
  against 191-216 before. The extra heap is not visible.
