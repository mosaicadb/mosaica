# Prior art: approximate and exact range (threshold) queries

Written 21 November 2026 by the PI, after the owner's decision on the threshold query's parameters (`../STATE.md`,
"The threshold query's parameters"). It records what the published work says about the guarantees that decision uses:
a per-match miss probability δ over the seed, a whole-answer ε, a tolerance d and a data-statistical ψ. Sources marked
[read] were read in full text (by a reader agent or by the PI); [summary] means through a search or fetch summary only.
The chapters carry the results: chapter 3, §3.18 and §3.20; chapter 6, §6.26; chapter 7, §7.4;
`theory/related-work.md`, item 11 and references 56 to 63; `research/origins/DESIGN.md` §8. Section and result numbers
here are those of the chapters as renumbered on 24 and 25 November 2026.

## The closest work: PQR-Search

Loh and Lee, "Per-Query Recall Guarantees for Approximate Nearest Neighbor Search in Dynamic Vector Databases",
arXiv:2611.07579 (extended version of an ICDE 2027 submission). [read: the PI extracted the PDF's text; the HTML
versions stop after §2.2.] The earlier library note is `research/design-studies/surge2/literature.txt`, which read a
cruder extraction.

- **Setting.** IVF with 1-bit (and 2-bit, prefix) codes of residuals after a random orthogonal transformation P, with
  exact Beta quantiles of the error. Vectors in unvisited partitions are still tested against their codes, so the
  guarantee does not depend on nprobe: no cluster is skipped on statistics. Euclidean distance. The seed of P is to be
  kept secret from whoever issues queries (§1, §2.2, §5.1).
- **Guarantees, every one per fixed query, over P alone** (§2.2, Eq. (2); §3.2):
  - (τ, δ)-recall: Pr[Recall(q) < τ] ≤ δ, from a per-neighbour budget β = δ(m + 1)/k and Markov's inequality on the
    number missed (Theorem 3); exact search is τ = 1, β = δ/k (Theorem 2).
  - Expected recall: E[Recall(q)] ≥ τ for every query, from a per-neighbour budget β = 1 − τ (Theorem 4). In their
    setting (τ = 0.9, two test stages) this needs a slack of 1.65 error spreads against 3.08 to 3.26 for the
    (τ, δ)-recall guarantee.
  - Per-neighbour: every true neighbour is missed with probability at most β, in every mode (Corollary 3, Appendix
    C.3), which subsumes PUFFINN's (k, δ)-NN problem.
  - A per-query bound on CTR's loss E[max(0, τ − Recall(q))] (§3.2).
  - Range queries (§3.2, after Theorem 4): "The same reasoning applies to range queries ... setting Σ_ℓ G_D(−ε_{0,ℓ})
    ≤ δ/n makes the probability of missing even one vector within the radius at most δ", by the union over the
    unvisited vectors within the radius, at most n (its n is the number of vectors, N in these notes, and its δ a
    whole-query probability). Only this whole-answer form, on the exclude side, is stated for range queries.
- **Range experiment** (§6.6). Image copy detection on the Big-ANN'21 SSNPP range ground truth (squared L2 radius
  96,237), Pr[missing any copy] ≤ 0.01: over 40,000 trials at 1M and 10,000 at 10M (1,850 trials on queries with
  copies), no copy missed and no vector outside the radius returned, mAP 1. Against FAISS IndexFlatL2 range search
  at 10M: 20× faster at one thread, 132 to 133× at 32 threads, 54× in batch. HNSW32 missed copies for 16.7% of the
  10M queries that have copies, even at efSearch 4,096 (average recall 0.97); IVF tuned to an average recall of 0.99
  missed copies for 5.7% of the queries (the paper does not name the base).
- **Against ConANN** (§6.3, k = 10, SIFT, GIST, arxiv): ConANN's average false-negative rate met its target where
  calibration and test queries share a distribution and exceeded it otherwise, 0.11 to 0.19 at α = 0.1 on query
  subsets (0.26 for the top 10%).

**What follows for this program.** The per-match δ of the owner's decision is PQR-Search's expected-recall mode
(Theorem 4, Corollary 3) carried to threshold queries; the paper states the range case only in its whole-answer form,
but the per-match form is the same argument in one line. The whole-answer union over N for threshold queries (chapter
3, Theorem 3.7.1) is its §3.2 remark. Neither is new. What the paper does not have, as far as a search of its text
shows (the PI and the auditor read §1, §2.1, §2.2, §3.2 around Theorem 4, §5.1, §6.3, §6.6 and Appendix C.3, not the
proofs): a tolerance d or any
treatment of precision beyond returning only vectors verified inside the radius; certify-in from codes; count-based
constants (chapter 3, T1(c), T3, T4); the union over N shown to be attained (Theorem 3.17.6); cluster skipping on
statistics (ψ); inner-product scores; range queries under a filter (its Corollary 2 filters k-NN by a deletion bitmap);
masking one shared result per viewer. Its range experiment on SSNPP is the comparison a
reader will ask for.

## Approximate range search on graph indices

Manohar, Kim and Blelloch, "Range Retrieval with Graph-Based Indices", arXiv:2502.13245 (v3, 10 September 2025; no
venue on the abstract page). Code: ParlayANN, branch `rangetest2`. [read, HTML v3, by a reader agent; formulas
reconstructed from a garbled extraction]

- **Problem.** All points within radius r, L2 or negative inner product; no cosine. Radii chosen per dataset by
  inspecting the share of the dataset captured as r grows (§3.1); no formula.
- **Algorithms.** Beam search filtered to the radius; doubling search (from Starling, Wang et al. 2024), which doubles
  the beam while the beam is full of in-range points; greedy search, which expands only neighbours within r; an
  early stop for queries likely to have no result, from the distance of the point visited at a fixed step. All are
  heuristics; no recall bound is given.
- **Baselines.** FAISS-IVF range search, sweeping the cells probed and the centroid graph's efSearch, Pareto frontier.
- **Data** (Table 1): BIGANN, DEEP, MSTuring, GIST, SSNPP, OpenAI (ada-002, 1,536), Text2Image (IP), Wikipedia (Cohere,
  IP, 768), MSMARCO-WebSearch (IP, 768); 1M for all, 10M and 100M for some, 1B for BIGANN and SSNPP. Result sizes are
  heavily skewed: 67 to 99% of queries have no result, most of the rest 1 to 10, a few up to 10⁵ (Table 2). The
  ground truth is computed by the authors and not published as files, as far as read.
- **Metric.** "Average precision" pooled over queries, Σ_q |K_q ∩ K′_q| / Σ_q |K_q|, which is pooled recall since only
  verified in-range points are returned; empty queries drop out.
- **Findings.** Near 100× over FAISS-IVF and plain beam search on DEEP, BIGANN and MSTuring; 10× on OpenAI; modest on
  Wikipedia, MSMARCO and Text2Image; 5 to 10× in most cases. FAISS-IVF is "more intrinsically suited to range search
  than the beam search baseline". Range search at 90% recall ran at about twice the throughput of top-10 search on
  OpenAI-1M and over three times on MSTuring-1M.

## Other work

- Szilvasy, Mazaré and Douze, "Vector search with small radiuses", arXiv:2403.10746: a value model for range results
  (RSM); IVF settings tuned for top-k do not maximise it; binary codes are relatively competitive. [summary]
- ConANN (Horchidan, Zeiher, Boström, Carbone, PVLDB 2025): conformal risk control of the false-negative rate by a
  per-query nprobe in IVF; a guarantee over the query distribution, not per query. [summary, and PQR-Search's account]
- Ahle, Aumüller and Pagh, "Parameter-free Locality Sensitive Hashing for Spherical Range Reporting", SODA 2017
  (arXiv:1605.02673): output-sensitive LSH range reporting, expected time O(t(n/t)^ρ). Each close point reported with
  a probability over the hash functions is the LSH norm, not checked in this paper's statement. [summary]
- PUFFINN (Aumüller, Christiani, Pagh, Vesterli): each true neighbour found with probability ≥ 1 − δ, the per-neighbour
  form, cosine and Jaccard. [through PQR-Search, Appendix C.3]
- Arya and Mount, "Approximate range searching", Computational Geometry 2000: points within ε of the range's boundary
  may or may not be reported (relative or absolute ε). This is chapter 0's tolerance d, except that their band lies on
  both sides of the boundary and d's only below t. [summary]
- Chazelle, Liu and Magen, "Approximate range searching in higher dimension", Computational Geometry 39(1), 2008.
  [cited by Manohar et al.; not read]
- Li et al., "Index-Based, High-Dimensional, Cosine Threshold Querying with Optimality Guarantees", ICDT 2019: exact.
  [in `theory/related-work.md`]
- Products: FAISS range search (flat and IVF); OpenSearch radial search since 2.14 (`max_distance`, `min_score`).
  [summary]

## Benchmarks

From a benchmark survey by a reader agent on 21 November 2026, which downloaded the files and recomputed ground truth
where marked [measured]; its downloads (about 1.9 GB) are in the session scratchpad and will not survive a cleanup.
No public suite that the survey found has range ground truth on unit vectors with large answers; ANN-Benchmarks, the big-ann 2023 tracks,
VectorDBBench and VIBE have no radius workload.

1. **Manohar et al.'s unit-norm datasets** (ParlayANN `rangetest2`, `dataset_evaluation/dataset_info.py`). DEEP-1M
   (squared L2 ≤ 0.02, so cos ≥ 0.99), MSTuring-1M (≤ 0.3, cos ≥ 0.85) and OpenAI-arXiv-1M (ada-002, ≤ 0.2,
   cos ≥ 0.90) have unit vectors on both sides, so the threshold converts exactly; the agent recomputed DEEP-1M and
   MSTuring-1M by brute force and the L2 and inner-product sets agree for every query [measured]. The ground truth is
   not published but is cheap to recompute. Answers are tiny: 70% (OpenAI) to 99% (DEEP) of queries are empty. The
   comparators are ParlayANN's beam, greedy and doubling searches and FAISS-IVF range search, scored by pooled recall.
2. **SSN++ (SimSearchNet++), big-ann-benchmarks NeurIPS'21.** 1B × 256 uint8, squared L2 < 96,237, 100k public
   queries, CC BY-NC. Ground truth published at 10M, 100M and 1B (`dl.fbaipublicfiles.com/billion-scale-ann-benchmarks/`),
   not at 1M; a subset is the first N vectors. Empty queries: 92% at 10M, 81% at 100M, 62% at 1B; the top 1% of queries
   hold about 75% of the pairs [measured]. Metric: the challenge's AP over 100 distance thresholds, which is pooled
   recall when only verified in-radius rows are returned. Not cosine: no single cosine threshold reproduces the set
   [measured]; it needs L2 scores, as the suite runs SIFT. Published numbers: the challenge's tracks, Starling (16M
   segment), Manohar et al. (10M to 1B) and PQR-Search §6.6 (1M and 10M, per-query guarantee), the one published range
   result with a guarantee that the search found.
3. **OpenSearch `cohere-10m-radial`** (opensearch-benchmark-workloads, `vectorsearch`). 10M × 768, inner product
   ≥ 159.29 on vectors that are not unit length; ground truth published (padded to 10,000, 150 queries truncated). The
   widest spread of answer sizes found: 18% empty, median 38, mean 686 [measured]. Its recall scores an empty query 1
   whatever is returned.

Other protocols: Szilvasy et al.'s YFCC set (512-d, unit, positives from geometric verification, not released);
Knowhere's sift-128-euclidean-range (radius 186², internal); similarity-join papers that set ε for a mean neighbour
count. Report, to compare cleanly: pooled recall, mean recall over non-empty queries, results returned on empty queries,
and, for the seed guarantees, the share of queries with any miss and the per-match miss rate.
