# Less-work track: index

**Question** (the owner, 24 November 2026): reduce the work an approximate k-NN query does in LIMINAL, by reading fewer
clusters or fewer rows. Embedding-specific structure may be used; other distance metrics are in scope. Run 24 to 25
November 2026 as idea proposals, referee reports and gates (pre-registered tests on real data).

**Status of everything here.** Nothing in this directory has entered a chapter. Tags are those of `../../README.md`. A
proof written in a proposal is [proved, unrefereed] unless a referee report below says it was checked. A proof a referee
wrote is [proved, unrefereed] too, until someone else reads it. Gate counts are [measured] on the named data, but they
come from an **idealised reader**: whole clusters read, exact scores inside a read cluster, exact μ_c and σ_c(q), a dial
interpolated to mean recall@10 over 1,000 test queries. They are not the library's counts. Times are either [model]
(the harness cost model, `gates/harness/`, fitted on LAION only, ratios ±7% image and ±13% text rms) or [measured]
ratios from an instrumented copy of the library on a shared 4-core VM (`gates/open-cost/`). No absolute time from that
machine should be cited.

**Data** (not in the repository; `prep.py` builds it): glove 1,183,514 × 100 (item queries), yahoo 677,305 × 384
(item queries), LAION-400M part 0 999,448 × 512 (1,000 image queries, in distribution; 1,000 text prompts, out of
distribution). k = 10, cosine, unit rows; partitions are the build's spherical k-means, three seeds.

**What to build**: `HANDOVER-implementation.md`, in order, with evidence and acceptance tests.

## Outcome in brief

| Direction | Outcome | Where |
|---|---|---|
| Static one-price stop (Theorem 6.2.4 at the plug-in threshold τ̂, normal law) | **adopt**: 0.71 to 0.83 of a fixed count's rows at 0.9, 0.59 to 0.81 at 0.99; LAION time 0.83 to 0.89 [model]. Needs the library's σ checked and text queries to set its dial | `gates/cluster-law/` M3b, `gates/hardness/` |
| Fewer groups where n is small | **adopt**: glove 24 to 29% faster at 16 groups for 237 [measured, one seed] | `gates/open-cost/` §4.1 |
| Path choice priced in place | **adopt**: glove 7 to 27% faster [measured via counterfactual constants] | `gates/open-cost/` §2, §4.4 |
| Cheap open (group tables plus a stored per-row constant) | **adopt after a repair** and a first-level byte test; sound [proved, unrefereed, by the referee]; 3 to 8% on LAION [model] | `gates/open-cost/` §4.3, `referee/referee-cheap-open.md` |
| Smaller flat clusters under a stored level over the centres | **adopt after the cheap open**; best size 250 to 500 rows at 1M [model on measured counts] | `gates/flat-vs-nested/` |
| Nested, composed, multi-index and two-stage sub-cells | **closed** | `gates/small-cells/`, `referee/referee-small-cells.md`, `gates/flat-vs-nested/` |
| Learned or per-query-hardness stops | **closed**: 0.94 to 1.01 of the static cut's rows | `gates/hardness/` |
| Stops on expected unread neighbours; richer per-cluster laws | **closed**: 1.0 to 2.4 times a fixed count's rows; laws move order and cut by under 10% | `gates/cluster-law/` |
| Rows as routers (proposal 05) | **closed**: every bar fails, oracle replay included | `gates/B-row-routers/`, `referee/referee-adaptive.md` |
| The static-floor law of proposal 01 | the floor theorem survives its referee; the law as a predictor of rows **fails** on all four query sets | `referee/referee-static-floor.md`, `gates/A-static-floor/` |
| Partitions other than k-means | **keep k-means**: queries' metric 1.2 to 3.6 times its rows, bottleneck metric 1.15 to 13; a smoothed variant 0.90 to 0.98 is untested beyond one replay | `proposals/09-what-predicts-rows.md` |

## Files

### Proposals (`proposals/`): ideas and theory; none refereed unless a report below names it

| File | Lens | Tested by | Outcome |
|---|---|---|---|
| `00-headroom-audit.md` | where a query's work goes, against oracles; recorded figures only | – | the map the other proposals start from |
| `01-cluster-geometry.md` | partition geometry; a static floor (Theorem 1.3) | `referee-static-floor.md`, gate A | floor theorem sound by its referee; its law fails as a predictor |
| `02-intrinsic-dimension.md` | complexity measures of the data | `referee-static-floor.md` (Directions 1 to 3) | Lemma 1.1 is Proposition 1.2 of 01; sound |
| `03-embedding-structure.md` | what is special about learned embeddings | – | not refereed, not gated |
| `04-adaptive-collective-rows.md` | deciding rows adaptively and collectively | partly by cluster-law M3c (partial reads) | nothing free found; not refereed |
| `05-proximity-colocation.md` | rows as routers; the crossed tree model | `referee-adaptive.md`, gate B | propositions stand; the two conjectures carrying the exponent do not; gate fails |
| `06-moments-tails.md` | moments and tails of the within-cluster score law | cluster-law gate (mixture laws) | richer laws do not help order or stop |
| `07-other-metrics.md` | scores other than the cosine | – | not refereed, not gated |
| `08-small-cells.md`, `08-small-cells-TESTS.md` | small cells whose routing does not scale with their number; the tests, fixed in advance | small-cells gate, `referee-small-cells.md`, flat-vs-nested gate | proofs correct after repairs; nothing new as theorems; direction closed in favour of flat clusters |
| `09-what-predicts-rows.md` | which functional of the partition predicts rows read; partition candidates | its own pre-registered toys (`toys/p09/PREREG.md`) | Ξ_r predicts row ratios within 0.85 to 1.19 (18 pairs) [measured, pre-registered]; keep k-means |

### Referee reports (`referee/`)

| File | Read | Verdict |
|---|---|---|
| `referee-static-floor.md` | proposals 01 (Directions 1, 2, Lemma 5.1) and 02 (Directions 1 to 3) | the inequalities and Theorem 1.3 are right; attacked on more than 50 partitions without a counterexample |
| `referee-adaptive.md` | proposal 05 | propositions stand; Conjecture 2.4 false in model C; the referee's own floor (Theorem A) is [proved, unrefereed] |
| `referee-small-cells.md` | proposal 08 and the small-cells gate | proofs correct with repairs; negative verdict supported with its mechanism; asked for the flat-vs-nested count |
| `referee-cheap-open.md` | `gates/open-cost/RESULTS.md` §4.3, §5.3 (d), §5.4 | the identity is true; the error accounting as written is unsound on real queries; repaired (Lemma C1 to Proposition C7, all [proved, unrefereed]); build list §7, acceptance tests §8 |

### Gates (`gates/`): each has `RESULTS.md` (the result), `NOTEBOOK.md` (what was run, dead ends) and its scripts

| Gate | Question | Verdict |
|---|---|---|
| `A-static-floor/` | does proposal 01's law predict rows on real data | fail on all four query sets |
| `B-row-routers/` | do a found answer's neighbour lists route better than further static clusters | fail everywhere |
| `harness/` | the real library on this machine: timing protocol (`TIMING.md`) and the cost model (`timing.py`, `model.json`) | infrastructure; LAION only |
| `cluster-law/` | does a better within-cluster law improve order, stop or partial reads | no; the static one-price cut is what beats a fixed count |
| `open-cost/` | what opening a cluster costs and what can be done; small cells priced | anatomy measured; group rule, path choice and cheap open recommended; patches in `patches/` |
| `small-cells/` | do small cells read fewer rows, and which description pays | rows fall 2.3 to 8 times at 31 rows; composed, multi-index and two-stage cells fail; the memory effect is real |
| `hardness/` | can per-query hardness be predicted and used to stop | kill: no stop beats the static cut |
| `flat-vs-nested/` | flat clusters under a stored level against coded sub-cells, like for like | flat ties or wins (0.93 to 1.07 under cheap-open prices); direction closes |

### Other

- `inputs/`: reports handed over by the owner from another session (the leaves study), kept verbatim and not checked
  here: cluster size and build-to-build variance (24 November), cluster size against time by N (25 November).
- `toys/`: proposals' scripts and outputs (`toys/p08/`, `toys/p09/`, …).
- `prep.py`: builds the data and partitions the gates read.
- `HANDOVER-implementation.md`: the implementation list.

## Owed

- **Chapters.** Nothing has been folded in. Candidates: chapter 6 (the static one-price cut measured; the stored level
  over centres measured; the cluster-law results on order and stop), chapter 8 (rows as routers, learned stops,
  composed and nested sub-cells, partitions in the query metric), chapter 4 (proposal 09's functional). Each enters at
  the tag it has here; a referee's finding that a proof is right does not by itself change a tag in transcription.
- **Second readers** for the referee-written results: Lemma C1 to Proposition C7 (`referee-cheap-open.md`), Theorem A
  of `referee-adaptive.md`, the repairs in `referee-small-cells.md`.
- **Not refereed at all**: proposals 03, 04, 06, 07 and 09.
- **Needs the library** (see the handover): the static cut replayed with the library's 16-direction σ; the cheap open's
  first-level byte cost; every [model] time above.
