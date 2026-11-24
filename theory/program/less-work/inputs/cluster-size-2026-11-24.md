# Input: cluster size and build-to-build variance (24 November 2026)

Carried verbatim from a report by another session (the leaves study), handed over by the owner on 24 November 2026.
Nothing here was measured or checked by the less-work track: the branch, the write-up and the data it names
(`research/leaves`, `rust/REPORT_LEAVES.md`, `rust/results/leaves/`) are on the owner's machine and not in this
repository's tree at the time of writing. Every figure is that session's, [measured] by it, and several are marked
preliminary or interpolated by its author. Cite it as "leaves study, 24 November 2026".

---

# LIMINAL: cluster size and build-to-build variance — findings so far (2026-11-24)

## Setup
- Library: liminal ce07b42 (branch claude/sleepy-gauss-oxn4mm; v2 index). Work branch: research/leaves
  (worktree /home/joe/code/liminal-leaves), write-up rust/REPORT_LEAVES.md, data in rust/results/leaves/.
- Today's fit rule (rust/tools/fit.py, --per-cluster by-n): 2,000 rows per cluster up to 2M rows, 4,000 up to 8M,
  8,000 beyond. Groups: round(N / (0.5 d²)). The library refuses more than 4,096 clusters unless the fit has anchors.npy.
- Data: LAION-400M CLIP, first 10 parts (9,646,707 rows, 512-d, stored f16), nested sizes 0.48M–9.65M cut from one
  population. Queries: 1,000 text (part 0) and 1,000 image (part 10), k = 10.
- Metric: time to reach mean recall@10 of 0.9 / 0.95 / 0.99 over a psi grid (3–8), one thread pinned to a core.
  Exact k-NN and threshold queries on a 200-query subset.

## 1. Cluster size: today's rule is too coarse at scale
- Approximate k-NN time grows as about N^0.4–0.66 under today's rule. Exact and threshold queries grow as N^0.75–1.0;
  cluster size doesn't change that.
- Fixed ~2,000-row clusters lower the image-query slope (about 0.55 → 0.42, 0.96M–9.65M).
- At 9.65M (3 builds each), today's 8,000-row clusters take about 1.16 / 1.02 / 0.92 (text) and 1.18 / 1.33 / 1.35
  (image) of plain 2,000-row clusters' time at recall 0.9 / 0.95 / 0.99.
- Preliminary at 0.96M (3 seeds; 8,000 is one seed; my quick interpolation), time relative to 2,000-row clusters:

  | rows/cluster | text 0.9/0.95/0.99 | image 0.9/0.95/0.99 | exact & threshold |
  |---|---|---|---|
  | 1,000 | 0.80 / 0.83 / 1.35 | 0.92 / 0.84 / 0.72 | 1.08–1.11 |
  | 1,500 | 0.94 / 0.94 / 1.00 | 0.94 / 0.91 / 0.83 | 1.03 |
  | 2,356 | 1.05 / 1.00 / 0.95 | 1.03 / 1.10 / 1.02 | 0.97–0.98 |
  | 3,000 | 1.19 / 1.12 / 1.05 | 1.17 / 1.21 / 1.24 | 0.96–0.97 |
  | 4,000 | 1.30 / 1.20 / 1.07 | 1.36 / 1.40 / 1.45 | 0.94–0.95 |
  | 8,000 | 1.90 / 1.63 / 1.26 | 2.23 / 2.46 / 2.38 | 0.92–0.94 |

  Smaller clusters are faster for approximate k-NN (except text at recall 0.99 at 1,000 rows), and cost exact and
  threshold queries up to about 10%.
- At 9.65M, 2,000-row clusters need anchors (4,823 clusters). Anchors (1,024 fixed) cost threshold queries 11–20%.
  On one seed, 2,356-row clusters (no anchors) beat 2,000-row ones on image queries.
- Routing (scoring centres plus ordering) is 14–34% of a plain small-cluster query at 9.65M, so it becomes the next
  cost as clusters shrink.
- Still running: the same sweep at 4.82M and 9.65M, and 2,356 rows with and without anchors at 9.65M. A recommended
  rule by N comes at the end.

## 2. Leaves (sub-clusters inside big clusters): not worth pursuing now
- 2,000-row leaves inside today's clusters beat today's rule at 9.65M (0.69–0.95 of its time at recall 0.9–0.95). They
  tie with plain small clusters on text, and lose on image at recall 0.99 (1.11×).
- Leaves also cost exact k-NN 5–11%.
- An earlier "leaves win" from 100 queries and one build per arm didn't survive 1,000 queries and 3 builds.

## 3. Build-to-build variance: it is the partition (k-means seed)
- Study at 4.82M: 3 seeds × {2,000-row, 4,000-row}, each build opened 6 times (3 with cost constants re-timed,
  3 with them fixed). Standard deviation of time to recall, in %:
  - build (seed): 0–3% at recall 0.9, 1–7% at 0.95, 6–9% at 0.99;
  - re-timed cost constants: 0–2%;
  - machine: 0.7–1.8%.
- Counts (rows touched, stored vectors, clusters read) vary 2–9% between builds and are identical within a build when
  the constants are fixed. So different seeds give partitions that really read different amounts.
- The cost constants vary 4–20% between opens but move query time 2% at most. If that ever matters: time each
  constant as the median of several passes, or cache per machine instead of per index.
- At 9.65M, plain 2,000-row clusters ranged about ±10–15% across 3 seeds.
- Consequences: compare configurations on at least 3 seeds (that resolves about 8–15%), and with 1,000+ queries per
  kind. A single build or 100 queries gives misleading ratios.
- Open: what makes a good seed? Check whether partition quality (cluster-size balance, k-means objective, centre
  spread) predicts time to recall; if so, a build could pick the best of several seeds.

## Notes
- Rare segfaults on this machine are attributed to the CPU overclock: repeat the run, don't chase them.
- Background on the scaling law (rows ≈ N·φ(K)): bench/suite/notes/visit-order/hierarchy/layered.md in the liminal repo.
  Its model holds in N at a fixed cluster size, but under-predicts rows by 1.6–1.9× when carried from 4,000- to
  8,000-row clusters.
