# Item 2 at 4.82M LAION: the group count, timed (26 November 2026)

Handover item 2 ("Measure at 10M before fixing the cap"): what does today's group rule cost at large N, and does it
need a cap? The owner moved the large check to **4.82M** (`laion-p10-5m`, the leaves study's middle size; PLAN.md
section A). Tags as in `../../README.md`.

## Setup

- Population `prep/laion5m`: 4,823,354 LAION-400M CLIP image embeddings (nested half of parts 0 to 9, as the leaves
  study), 1,000 text queries (out of distribution) and 1,000 held-out images of part 10 (in distribution), exact top
  100 on the stored values. `prep10m.py`.
- Library: branch head 5c0951b built outside the repository (fingerprint afee90436cb425d4; CLI, fit.py and a pyliminal
  wheel in `venv/laion5m`).
- Today's rules: 2,196 rows a cluster, **K = 2,196**; by-n groups **G = 37** (130k rows, 59 clusters a group).
- Arms (one fit seed: the same partition; only `--groups` differs): **G = 37** (today), **19** (half), **10** (a
  quarter). 19 and 10 are fitted with fit.py, then re-ordered to the 37 arm's cluster order (`reorder.py`), so all three
  share one stored-vectors file (byte-identical, hard-linked) and one page cache copy; glove stage V showed the re-order
  leaves recall, clusters and groups equal within 0.3% and the other counts within 0.6% (PLAN.md A).
- **Cost constants shared**: all three arms open with the 37 arm's measured constants (`constants.py`), so the
  direct / index path choice differs between arms only through G, not through timing noise at first open (two indexes
  of the same vectors had differed by 47% in `cl_us`). Arm constants: cl_us 6.31, grp_us 36.1, dir_us 1.11, rot_us 8.98.
- Timing: `lw.py time` (TIMING.md protocol), one thread on core 3, 1,000 queries a slot, interleaved, **5 passes
  kept, 6 discarded** (calibration tolerance 20%: the host moved the calibration by 24 to 45% in the discarded
  passes, with nothing else running). All three indexes stayed fully resident (`resident.py`: 4.94 + 3 × 1.52 GB).
- **A/A' self-test** (37 against itself, 5 passes kept of 6): ratios 0.994 / 1.026 / 1.022 (image) and 0.988 / 1.001 /
  1.010 (text) at 0.9 / 0.95 / 0.99; per-pass ranges up to 0.88 to 1.08 on image at 0.9. So differences under ~3% are
  noise. Output: `/home/user/liminal-data/bench/timings/laion5m_selftest_g37*`.

## Result [measured, one seed, same partition]

Time to recall, ratio to G = 37 (robust mean; per-pass range in brackets), with counts (per query, interpolated at
the recall). Output: `/home/user/liminal-data/bench/timings/laion5m_groups_37-19-10*`.

| kind | recall | G | time ratio | clusters opened | groups set up | candidates | stored vectors | ms (this machine) |
|---|---|---|---|---|---|---|---|---|
| image | 0.9 | 37 | 1 | 9.7 | 2.6 | 26.3k | 1.75k | 0.81 |
| | | 19 | **0.957** [0.85, 1.00] | 9.5 | 2.2 | 25.7k | 1.85k | |
| | | 10 | **0.937** [0.86, 0.99] | 9.6 | 2.0 | 26.0k | 1.94k | |
| image | 0.95 | 37 | 1 | 20.3 | 3.8 | 54.4k | 2.06k | 1.14 |
| | | 19 | **0.967** [0.88, 1.00] | 20.0 | 3.0 | 53.4k | 2.19k | |
| | | 10 | **0.949** [0.87, 1.01] | 20.0 | 2.6 | 53.5k | 2.33k | |
| image | 0.99 | 37 | 1 | 91.3 | 8.9 | 234k | 3.59k | 3.40 |
| | | 19 | **1.030** [1.00, 1.06] | 96.2 | 6.3 | 246k | 4.13k | |
| | | 10 | **1.095** [1.05, 1.12] | 102.3 | 4.7 | 261k | 4.74k | |
| text | 0.9 | 37 | 1 | 35.3 | 7.0 | 81.7k | 6.50k | 2.38 |
| | | 19 | **0.970** [0.94, 0.99] | 35.2 | 5.3 | 81.2k | 6.93k | |
| | | 10 | **0.991** [0.97, 1.02] | 35.3 | 4.2 | 81.4k | 7.42k | |
| text | 0.95 | 37 | 1 | 90.6 | 12.3 | 204k | 13.8k | 5.35 |
| | | 19 | **0.997** [0.98, 1.02] | 90.2 | 8.4 | 203k | 15.0k | |
| | | 10 | **1.039** [1.00, 1.06] | 91.7 | 6.2 | 207k | 16.7k | |
| text | 0.99 | 37 | 1 | 432 | 25.1 | 947k | 66.7k | 23.9 |
| | | 19 | **0.992** [0.97, 1.02] | 427 | 14.8 | 937k | 71.9k | |
| | | 10 | **1.153** [1.14, 1.18] | 474 | 8.9 | 1,037k | 91.5k | |

Reading:

- **Fewer groups save little.** Halving G (37 → 19) cuts the groups a query sets up by 15 to 40%, but at
  grp_us ≈ 36 µs that is 0.01 to 0.4 ms against 0.8 to 24 ms: 3 to 4% at recall 0.9 / 0.95 on image, ≤3% on text, i.e. at
  the edge of the A/A' noise; nothing at 0.99.
- **Too few groups cost at high recall.** With G = 10 the group bases fit the clusters less well: at 0.99 the reader
  opens 6 to 10% more clusters and reads 32 to 37% more stored vectors, and time rises **9.5% (image) and 15% (text)**.
  At 0.9 / 0.95 image still gains 5 to 6%, text breaks even to 4% slower.
- **Today's rule is not the 20–30% loss the 1M evidence suggested.** At 1M, 32 groups (31k rows a group) cost 1.22 to
  1.31 against the rule's 8 (open-cost §4.5). At 4.82M the rule's 37 groups have 130k rows each (the rule keeps rows a
  group constant), and they are within ~4% of the best arm at every target, and at 0.99 no smaller G is faster by more than 1%.

## Recommendation for the cap

**Do not cap G at large N on this evidence; keep G = round(N / (0.5 n²)) at n = 512.** A cap is not free: at G = 10
(482k rows a group) recall 0.99 costs 10 to 15%, so a cap fixed near the 1M count (8 to 16) would be wrong at 4.82M,
while halving G gains at most 3 to 4% at 0.9 to 0.95 and nothing at 0.99. What made 32 groups slow at 1M was too few
rows a group (31k), which the rule already prevents (130k); the proposed 50,000-row floor matters only below
n ≈ 316 (glove, yahoo; item 2's 1M work). Open: 9.65M (74 groups by the rule) was not timed; the groups a query sets
up grow with the clusters it opens (here up to 25 of 37), so a check there would count groups set up per query at the
rule's G before anyone adds a cap; counts at 9.65M are not I/O-sensitive and could be taken one arm at a time
(PLAN.md, history section). Seeds: one fit seed; the partition is shared, so the handover allows one build, but the
G = 19 vs 37 differences are within 1.5 × the A/A' spread and should be read as "no material difference".

## Cost and disk

Fits (wall, mostly lock waits): 1,669 / 529 / 689 s; the 37 arm's fit took 453 s of compute (fit.log), peak RSS
8 to 9.5 GB including the mapped corpus pages. Encodes: 254 / 274 / 248 s of compute (rebuild.log), anonymous memory
at most 366 MB. Disk held by this check now: 14 GB (prep 4.99 incl. the 4.94 GB corpus; three indexes 4.94 shared +
3 × 1.52), 19 GB free on the machine.
