# Theory program: state

Kept by the PI. Written 21 November 2026 at the end of the first pass, which the owner closed that day; the branch
`research/theory-program` was merged into `research/exact-vector-search`. The running log of that pass, with the
measurements the chapters cite, is `LOG-2026-11-21.md`. Statuses use the tags of `../README.md`.

## What entered the chapters

| Chapter | What | Status |
|---|---|---|
| 1, §1.2 | The cluster cut, the sorted range for the stored key (Lemmas 1.5a, 1.5b, 1.5) and the norm sort, restated by a referee | [proved, unrefereed]: the referee wrote the statements and proofs; no second reader |
| 1, §1.8 | The integer kernel as built: 1.19, 1.21′ (proof to 64 units; 127 units tested, a sketch), 1.22, the f64 thresholds and margins | [proved, unrefereed], as above |
| 1, §1.8a | Eight open defects of the build | [model] or [measured]; none reproduced in a binary |
| 2, §2.9a | The water-filling floor (Theorem 2.24, settling Conjecture 2.14), Theorem 2.25, Corollary 2.26 | [proved, refereed] |
| 3, §3.2a, §3.4 | The rounded-rotation allowance; what a seed promises; the seed as built | 3.25 to 3.28 |
| 3, §3.6a | R9 as worded refuted; the quantile form; the union over N attained for the plain rule, one block, a random code | 3.29 to 3.33 |
| 3, §3.7a | A lower bound for the confidence constant in a restricted class; the confidence tax | 3.34 to 3.50; of 3.25 to 3.50, 14 refereed and 12 unrefereed |
| 4, §4.9 | The hand-over, the rate–margin law and its dump test, the price of a stored scalar, the optimum with scalars charged | [model], [computed], [measured] |
| 5, §5.8a | The stop on expected misses dropped; the fixed-cluster-count replay | [measured] |
| 5, §5.9a | The level width as a measured rule with a stated condition | [measured]; one lemma [proved, unrefereed] |
| 5, §5.9a.8 | The levels' dial against the stop's: the shape and the criterion stand; the derived formula is not to be built | [model], [measured]; one statement [refuted] |
| 5, §5.10.1a | The tree as a random energy model; two leaf floors | revised after a referee, not re-read |
| 7 | Eight things tried and ruled out | carried from the tracks |
| 3, §3.6b | After the pass: the per-match guarantee (Proposition 3.51), its constants, why no data-statistical width enters the whole-answer guarantee, how exact reads and bytes scale with d, and the two together | 3.51 [proved, unrefereed]; the savings [measured] for d, [model] for the combination |
| 5, §5.11a | After the pass: what the k-NN results give the approximate threshold query, and how it compares with Proposition 3.51 | [model], with readings of Theorems 5.20, 5.34 and 5.35 [proved, unrefereed] |
| 6 §6.4, `lit/REPORT.md` item 11, `DESIGN.md` §8 | After the pass: range-query prior art and benchmarks (`library/range-search.md`) | [cited], [cited, unchecked] |

## Owed

- A second reader for the referee-written proofs of chapter 1 and the twelve unrefereed results of chapter 3.
- The Editor's queries opened in this pass: chapter 1, 15 to 21; chapter 3, 13 to 20; chapter 4, 21 to 27; chapter 5,
  14 to 26.
- Floors: the extensions and the transport claims have a referee's report (`floors/referee/referee-extensions.md`) and
  have not entered the chapters.
- Confidence: the general decoder (G1), fixed δ (G2), the built code (G3), the factor L, the union for other rules and
  for several blocks, k-NN.
- Level width: a derivation of the slope; filters that select on the coded part of a row; the plain rule at equal
  rows.
- Threshold parameters (the owner's decision of 21 November below): a referee for the per-match guarantee, now
  Proposition 3.51 in chapter 3, §3.6b (the decision's δ is the chapter's ε_item); the tie of δ to ψ fitted for
  threshold queries, whose heights move with the answer size, so k-NN's offset of 1.5 does not carry over; the level
  widths of chapter 5 carried to the approximate threshold query, which today reads every level at certified widths.

## Needs the machine or a binary

- The build defects of chapter 1, §1.8a: a count at build of rows with |x·m̂| > 1 + DA; the two unit tests the range
  referee describes; the kernel tests on AVX-512 and on AVX2 alone. With the implementing session.
- The first randomised level: one wider block at the same 24 B, two blocks, and the `--design-exact` layout with
  phases recorded, so that the cost of a scalar read is measured and not inferred (chapter 4, §4.9).
- Deferred: the data-only fit against the fits at query weight 0.2 and 0.5, on both query sets (floors B4d).
- The exclude constant and d together, counted on the local-basis stream (`threshold/lb_run.py`, five answer shares),
  in place of the PI's estimate from the window model (δ = 10⁻³ alone saves 1 to 16% of bytes, with d = 0.005 1.5 to
  27%). Then where the randomised levels should start for a range of δ: at a constant of about 4 the model of
  chapter 4, §4.9.2 puts it at 8 B or less, against 32 to 40 B at 8.
- The 24-scale encoder. Low priority: about one point of the last level's width, an encode loop four times longer,
  and the stored κ grid under a wider range of scales unchecked.

## Decisions taken by the owner (21 November 2026)

- The build defects are repaired now, with no separate step to confirm them first: the key clamp by adding each
  cluster's largest clamp excess to its key allowance, the root in the cut by putting the slack under the root, and an
  assert of at most 64 deterministic units. With the implementing session.
- The seed stays a constant for now. The guarantee is not offered against adversarial queries; it holds for queries
  chosen without regard to the seed.
- The first randomised level stays as built. The native run listed above (one wider block at the same 24 B, two
  blocks, the exact-design layout with phases recorded) is a todo, not scheduled.

- The basis is fitted to the data. A query sample is an optional input at build, mixed in with a configurable query
  weight from 0 to 0.5 on the trace-normalised covariances as `rust/tools/fit.py` forms them. The default stays 0.5
  for now (the owner first chose 0.2 and then kept 0.5 until it is measured). Any weight gives a sound index; only
  widths move. The weight is a dial, not a share of traffic. Deferred: a native comparison of the data-only fit and
  the fits at 0.2 and 0.5 on both query sets (floors B4d has the figures by formula). With the implementing session.
- The levels' dial in approximate mode. The derivation of it from the stop's dial with nothing fitted did not succeed
  (`approximate/DIAL.md`; `approximate/referee/referee-3.md`: do not build the formula). What stands is the shape, an
  offset of the stop's dial, and the criterion, equal risk per row declined. ψ_ℓ = max(0, ψ − 1.5), the 1.5 fitted
  on three datasets of 100 queries, has been timed (`LOG-2026-11-21.md`, "The offset dial, timed"): level with a
  constant 3 at recall 0.9 and 0.95, and no ceiling at 0.99; but no dial closes the sampled width's gap to the derived
  width on LAION and yahoo (1.3 to 2.1 times). The later step, tail rates measured at build, would not change that;
  it is moot. The open question became where to sample, and a replay answered it (`LOG-2026-11-21.md`, "Where the
  derived width's error comes from"): a ratio stored per cluster and level, measured at build with corpus rows as
  queries and read with no sample, passes the fewest rows. The visit-order session reports that the owner chose to
  build that into the reader, and it is replaying beside it the PI's rule from Proposition 5.29 (the cluster's error
  second moment in the 16 directions σ_c(q) uses; unrefereed). In that replay the rule passes fewer rows than the
  stored ratio and needs no query set (`LOG-2026-11-21.md`, "The query-dependent width W, replayed"). The owner's
  decision (21 November): finish and time the stored ratio first, then decide whether to build the free form of the
  rule. Untested: filters, and the randomised levels' dial.
- - The threshold query's parameters (21 November, option (b) of the PI's three). The query takes ψ, δ, d and ε. ψ
  chooses the clusters read and is ∞ for the exact query. δ is the probability over the seed that one match is lost at
  the randomised levels; at ψ = ∞ it is the caller's, and it defaults to the whole-answer rate, so that the default is
  today's exact query. At finite ψ, δ is tied to ψ, as the approximate k-NN reads its randomised levels at about ψ
  spreads (chapter 3 §3.6b), because one price across clusters and levels is the optimum for a threshold query (Theorems
  5.4 and 5.20). d and ε act on precision in every mode: nothing below t − d is returned, except with probability ε. The
  reasons against the other two options: four free knobs let a caller set δ at finite ψ, where it promises nothing about
  the clusters not read; two separate modes either keep certified widths in the approximate one, giving up its
  randomised-level savings, or are (b) with a different interface. The per-match constant is independent of N (3.47 at δ
  = 10⁻³, n = 768, four levels, chapter 3 §3.6b) and depends on one row only, so a result masked per viewer stays
  correct. With δ above the whole-answer rate, Theorem 3.6 (adaptive clients) gives only n_q·δ·|S(t)|; with d > 0 the
  answer is in addition not unique.

## Rules for agents on this machine

Every job goes through `run-limited.sh` (cores, threads, address-space cap): one thread, nice 10, under 100 MB
resident unless the brief says otherwise, no command that walks the disk, no pass over a large data file, no builds,
no git changes. Ask the other running session which cores are free before any timing.
