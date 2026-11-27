# Theory program: state

Kept by the PI. Written 21 November 2026 at the end of the first pass, which the owner closed that day; the branch
`research/theory-program` was merged into `research/exact-vector-search`. The running log of that pass, with the
measurements the chapters cite, is `LOG-2026-11-21.md`. Statuses use the tags of `../README.md`.

## What entered the chapters

| Chapter | What | Status |
|---|---|---|
| 1, §1.7 | The cluster cut, the sorted range for the stored key (Lemmas 1.7.2, 1.7.3, 1.7.4) and the norm sort, restated by a referee | [proved, unrefereed]: the referee wrote the statements and proofs; no second reader |
| 1, §1.6 | The integer kernel as built: 1.6.4, 1.6.7 (proof to 64 units; 127 units tested, a sketch), 1.6.8, the f64 thresholds and margins | [proved, unrefereed], as above; since 24 November 2026 the thresholds (1.6.2) and margins (1.6.3 (i), (ii)) are [proved, refereed] by the `soundness-det` proofs (row below), and 1.6.3 (iii) stays unrefereed |
| 1, §1.9 | Eight open defects of the build | [model] or [measured]; none reproduced in a binary |
| 1, §§1.2, 1.6, 1.9 | `soundness-det` (24 November 2026, referee report 1): the floating-point allowances of 1.2.3 (Theorem A, under C1–C8, of which C4, C5, C7, C8 are not asserted); the hypotheses of Theorem 1.6.4 (Lemmas 1.6.2, 1.6.3 (i), (ii) to every order; need_ℓ ≤ δ°_ℓ; (1) with the built B_ℓ and with δ°_ℓ under the straddle condition C9); integer decisions against the score; the full-vector bound for `dot_f16` and `dot_f16_x4`, on AVX-512 under (R); the `ewdet` comment's reach with own tables; defects 1, 2 and 5's counts proved; defect 7 analysed; r_max ≥ ‖r‖ | [proved, refereed]: 1.6.2, 1.6.3 (i), (ii), the slack (need_ℓ ≤ δ°_ℓ), the `ewdet` counts, `dot_f16` on AVX2, the key, m·r, the roots with the counts the referee read, defect 7's bound. [proved, unrefereed]: Theorem A, the count after 1.6.1 and with it (1) at δ°_ℓ, the integer decisions, `dot_f16_x4` and AVX-512, r_max, the sharper counts for the roots, the fixed term's cover of defect 7 (restated or extended after the referee, or resting on Theorem A). 1.2.3 stays [sketch: gap named] for the unasserted conditions; one constant of the track corrected to the referee's, which the code supports (chapter 1, query 30) |
| 2, §2.3 | The water-filling floor (Theorem 2.3.6, settling Conjecture 2.9.1), Theorem 2.3.7, Corollary 2.3.8 | [proved, refereed] |
| 3, §3.3, §3.5, §3.11 | The rounded-rotation allowance; what a seed promises; the seed as built | 3.3.1 to 3.11.3 |
| 3, §3.17 | R9 as worded refuted; the quantile form; the union over N attained for the plain rule, one block, a random code | 3.17.2 to 3.17.6 |
| 3, §§3.12–3.16 | A lower bound for the confidence constant in a restricted class; the confidence tax | 3.12.1 to 3.16.1; of 3.3.1 to 3.16.1, 14 refereed and 12 unrefereed |
| 3, §3.10 | `soundness-rand` (24 November 2026, referee report 1) and its open items (referee report 1): the randomised levels as built are evaluated in f32, not integers; the f32 interval contains the real one (Theorem 3.10.8), the events F⁺, F⁻ and the budget as built (3.10.10′, 3.10.11); `ewj` is chapter 3's and the slot's factor is repair 1 (query 21 settled); the stored tan φ at HEAD (3.10.2′, 3.10.12, 3.10.13 refuted), overflow (3.10.14), the rotation in floating point (3.10.15, 3.10.16), the f32 prefix (3.10.4′) | [proved, refereed]: 3.10.1–3.10.10 except 3.10.2′, 3.10.4′, 3.10.5′ and 3.10.10′; 3.10.12, 3.10.14, 3.10.15, 3.10.16. [proved, unrefereed]: 3.10.2′, 3.10.4′ (b) (its referee found it correct given two unrefereed counts), 3.10.5′, 3.10.10′, 3.10.11, Remark 3.10.14′. [sketch: gap named]: 3.10.4′ (a). The encoder repair (open Part B) is not in the code and not in the chapter beyond a pointer in Open |
| 5 | The hand-over, the rate–margin law and its dump test, the price of a stored scalar, the optimum with scalars charged | [model], [computed], [measured] |
| 6, §6.9 | The stop on expected misses dropped; the fixed-cluster-count replay | [measured] |
| 6, §6.13 | The level width as a measured rule with a stated condition | [measured]; one lemma [proved, unrefereed] |
| 6, §6.18 | The levels' dial against the stop's: the shape and the criterion stand; the derived formula is not to be built | [model], [measured]; one statement [refuted] |
| 6, §6.20 | The tree as a random energy model; two leaf floors | revised after a referee, not re-read |
| 8 | Eight things tried and ruled out | carried from the tracks |
| 3, §3.19 | After the pass: the per-match guarantee (Proposition 3.19.1), its constants, why no data-statistical width enters the whole-answer guarantee, how exact reads and bytes scale with d, and the two together | 3.19.1 [proved, unrefereed]; the savings [measured] for d, [model] for the combination |
| 6, §6.26 | After the pass: what the k-NN results give the approximate threshold query, and how it compares with Proposition 3.19.1 | [model], with readings of Theorems 6.21.2, 6.20.2 and 6.20.3 [proved, unrefereed] |
| 5, §5.2 | After the pass (27 November 2026): the index with no rotated level (ε = 0) and the hand-over at 16 and 24 B, measured end to end at 1M (`research/eps0-deterministic/`, `research/handover/`) | [measured]; no referee |
| 7, §7.4; `theory/related-work.md` item 11; `research/origins/DESIGN.md` §8 | After the pass: range-query prior art and benchmarks (`library/range-search.md`) | [cited], [cited, unchecked] |

## Owed

- A second reader for the referee-written proofs of chapter 1 and the twelve unrefereed results of chapter 3, and for
  the `soundness-det` restatements in chapter 1 (Theorem A, r_max ≥ ‖r‖, the count after Lemma 1.6.1, the integer
  decisions against the score, `dot_f16_x4`), and for chapter 3 §3.10's unrefereed results (3.10.2′, 3.10.4′ (b),
  3.10.5′, 3.10.10′, 3.10.11, Remark 3.10.14′) and the open items' repaired text; a derivation of the sketch
  3.10.4′ (a).
- Chapter 1, §1.2 carries Theorem A in outline: a section of its own after §1.6, with numbered lemmas, the full proof,
  a table of the conditions and a concordance from the track's names, is owed (chapter 1, Editor's query 31).
- The Editor's queries opened in this pass: chapter 1, 15 to 21 and 28 to 31; chapter 3, 13 to 20 and 22 to 31 (28 settled); chapter 4, 21 to 27; chapter 6,
  14 to 26.
- Floors: the extensions and the transport claims have a referee's report (`floors/referee/referee-extensions.md`) and
  have not entered the chapters.
- Confidence: the general decoder (G1), fixed δ (G2), the built code (G3), the factor L, the union for other rules and
  for several blocks, k-NN.
- Level width: a derivation of the slope; filters that select on the coded part of a row; the plain rule at equal
  rows.
- Threshold parameters (the owner's decision of 21 November below): a referee for the per-match guarantee, now
  Proposition 3.19.1 in chapter 3, §3.19 (the decision's δ is the chapter's ε_item); the tie of δ to ψ fitted for
  threshold queries, whose heights move with the answer size, so k-NN's offset of 1.5 does not carry over; the level
  widths of chapter 6 carried to the approximate threshold query, which today reads every level at certified widths.
- Less work (`less-work/README.md`, 24 to 25 November 2026): nothing has entered the chapters. Owed: a fold-in to
  chapter 6 (the static one-price cut at the plug-in threshold, measured against a fixed count and against learned
  stops; the stored level over centres measured; the cluster-law results on order and stop), chapter 8 (rows as
  routers, learned and per-query-hardness stops, stops on expected unread neighbours, composed, multi-index, two-stage
  and nested sub-cells, partitions in the queries' metric), and possibly chapter 4 (proposal 09's functional). Second
  readers for the referee-written results (Lemma C1 to Proposition C7 of `referee-cheap-open.md`; Theorem A of
  `referee-adaptive.md`; the repairs of `referee-small-cells.md`). Proposals 03, 04, 06, 07 and 09 have no referee.

## Needs the machine or a binary

- The encoder repair of `soundness-rand/open/CODE-REPAIR.md`, if the owner takes it: a build with the repository's own
  fixture and flags (`synth4k_reference_hashes`), and an index with a degenerate rise queried end to end, neither of
  which anyone has run.
- The build defects of chapter 1, §1.9: a count at build of rows with |x·m̂| > 1 + DA; the two unit tests the range
  referee describes; the kernel tests on AVX-512 and on AVX2 alone. With the implementing session.
- The first randomised level: one wider block at the same 24 B, two blocks, and the `--design-exact` layout with
  phases recorded, so that the cost of a scalar read is measured and not inferred (chapter 5).
- Deferred: the data-only fit against the fits at query weight 0.2 and 0.5, on both query sets (floors B4d).
- The exclude constant and d together, counted on the local-basis stream (`research/threshold-sets/lb_run.py`, five
  answer shares), in place of the PI's estimate from the window model (δ = 10⁻³ alone saves 1 to 16% of bytes, with
  d = 0.005 1.5 to 27%). Then where the randomised levels should start for a range of δ: at a constant of about 4 the
  model of chapter 5, §5.2 puts it at 8 B or less, against 32 to 40 B at 8.
- The hand-over in time, on a quiet machine, and below 16 B (a todo, not scheduled: the owner kept 32 B, below): in bytes 16 B beats the build's 32 B by 1–6%; on a shared
  VM the time did not resolve (chapter 5 §5.2, Measured).
- The 24-scale encoder. Low priority: about one point of the last level's width, an encode loop four times longer,
  and the stored κ grid under a wider range of scales unchecked.
- Less work: the implementation list is `less-work/HANDOVER-implementation.md` (group rule, path-choice pricing, the
  static one-price stop, the cheap open, then a stored level over smaller clusters). Before building: the static cut
  replayed with the library's 16-direction σ in place of the exact σ the gates used, and the first-level scan timed
  with the cheap open's extra 2 to 4 B a row. Every time in that track is [model] or a ratio from a shared machine.

## Decisions taken by the owner (21 November 2026)

- The build defects are repaired now, with no separate step to confirm them first: the key clamp by adding each
  cluster's largest clamp excess to its key allowance, the root in the cut by putting the slack under the root, and an
  assert of at most 64 deterministic units. With the implementing session.
- The seed stays a constant for now. The guarantee is not offered against adversarial queries; it holds for queries
  chosen without regard to the seed.
- The first randomised level stays as built. The native run listed above (one wider block at the same 24 B, two
  blocks, the exact-design layout with phases recorded) is a todo, not scheduled.

- The basis is fitted to the data. A query sample is an optional input at build, mixed in with a configurable query
  weight from 0 to 0.5 on the trace-normalised covariances as `crates/liminal/tools/fit.py` forms them. The default stays 0.5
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
  build that into the reader, and it is replaying beside it the PI's rule from Proposition 6.13.1 (the cluster's error
  second moment in the 16 directions σ_c(q) uses; unrefereed). In that replay the rule passes fewer rows than the
  stored ratio and needs no query set (`LOG-2026-11-21.md`, "The query-dependent width W, replayed"). The owner's
  decision (21 November): finish and time the stored ratio first, then decide whether to build the free form of the
  rule. Untested: filters, and the randomised levels' dial.
- The threshold query's parameters (21 November, option (b) of the PI's three). The query takes ψ, δ, d and ε. ψ
  chooses the clusters read and is ∞ for the exact query. δ is the probability over the seed that one match is lost at
  the randomised levels; at ψ = ∞ it is the caller's, and it defaults to the whole-answer rate, so that the default is
  today's exact query. At finite ψ, δ is tied to ψ, as the approximate k-NN reads its randomised levels at about ψ
  spreads (chapter 3 §3.19), because one price across clusters and levels is the optimum for a threshold query
  (chapter 6, Theorems 6.2.4 and 6.21.2). d and ε act on precision in every mode: nothing below t − d is returned,
  except with probability ε. The reasons against the other two options: four free knobs let a caller set δ at finite
  ψ, where it promises nothing about the clusters not read; two separate modes either keep certified widths in the
  approximate one, giving up its randomised-level savings, or are (b) with a different interface. The per-match
  constant is independent of N (3.47 at δ = 10⁻³, n = 768, four levels, chapter 3 §3.19) and depends on one row only,
  so a result masked per viewer stays correct. With δ above the whole-answer rate, Theorem 3.5.1 (adaptive clients)
  gives only n_q·δ·|S(t)|; with d > 0 the answer is in addition not unique.

## Decision taken by the owner (27 November 2026)

- The index keeps both kinds of level as built: deterministic levels through 32 B, then randomised levels from 56 B.
  No rotated level (ε = 0) costs up to 2.3 times the time at 1M; a hand-over at 16 B saves 1–6% of bytes with no time
  gain resolved (chapter 5 §5.2, Measured). The hand-over in time and below 16 B, listed above, is a todo, not
  scheduled. The study switches (`--dlv` past 32 B, `norand`) stay in the code, off by default.

## Rules for agents on this machine

Every job goes through `run-limited.sh` (cores, threads, address-space cap): one thread, nice 10, under 100 MB
resident unless the brief says otherwise, no command that walks the disk, no pass over a large data file, no builds,
no git changes. Ask the other running session which cores are free before any timing.
