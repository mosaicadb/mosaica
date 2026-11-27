# What the randomised levels buy: the index with ε = 0 at 1M

Does LIMINAL gain anything from its randomised levels, or would deterministic certificates all the way do as well? This
study builds an index whose every level is deterministic, so that no decision depends on the seed (ε = 0), and times it
against the index as built on the same data, queries, machine and binary.

**Answer.** The randomised levels pay for themselves at every answer size. Deterministic-only
costs 1.1–1.2× the time at 0.01% answers and 2.0–2.3× at 10–75%. It reads 1.3–3.9× the bytes and needs 6–21× as many
full vectors. At 50–75% answers it is no faster than a plain f16 scan of every row (173–191 ms against 178–190 ms),
where the index as built is 2.2–2.4× faster than a scan at 50%. Even at the first hand-over level, 56 B, a randomised level
decides 1.25–2× as many of the same entrants as a deterministic one.

## Setup

**Data.** The 1M BioCLIP-2 set as the native-prototype studies use it: 20 row groups fetched by
`bench/bioclip/fetch.py` (seed 7), split by `research/native-prototype/results/detlevels/assemble.py` into 999,000
rows and 1,000 held-out item queries. The OOD queries are the 369 prompts of `research/text-queries/text_q.json`,
encoded with the BioCLIP-2 text tower (`encode_q.py`, the encoding of `research/text-queries/encode_text.py`). The first
20 queries of each class are timed.

**Indexes.** One fit (`liminal create`, the defaults: dual basis from the data alone, 999 clusters, 64 groups),
hard-linked into two directories and re-encoded by the study binary:

| Variant | Deterministic levels | Randomised levels | Stored code and scalars, B/item | Flags |
|---|---|---|---|---|
| a: as built | 16, 32 B | 56, 96, 160, 256 B | 275.5 | `repack` |
| b: deterministic only | 16, 32, 56, 96, 160, 256 B | one at 264 B, never read | 261.0 (+4 for the unread level) | `repack,norand` |
| c: as built, randomised levels skipped | 16, 32 B | not read | 275.5 | `repack,norand` |

Variant b's levels end at the same code bytes as a's. Its levels beyond 32 B are the index's own deterministic code
continued: the greedy allocation of tree fields and 1-bit residual stages, and a 4-bit norm code per level. They store
no scalars, so b reads fewer bytes per level than a does. Variant c reads the levels through 32 B and decides
everything left from full vectors. It shows what dropping the randomised levels costs when nothing replaces them.

**Machine and timing.** A 4-core Intel Xeon VM at 2.1 GHz with AVX-512. The process ran on cores 1–3 and timing was
pinned to core 2, with one thread. `liminal ... e2e --nq 20 --runs 3 --knn 0` ran the three variants interleaved in one
process (`run_e2e.sh`). Each time is the median over 3 runs of the median over 20 queries. Bytes are read per item of
N and include full vectors (1,536 B each). These are not the Ryzen figures of `design/system.md`. The index as built
here also reads more than those (316 against 276 B/item at item 50%), because the current defaults are two
deterministic levels and clusters of max(1000, √N) rows. Every comparison below is within one run.

## Code change

These are research switches; the defaults are unchanged.

- `NDL_MAX` goes from 6 to 10 deterministic levels. They may now end past 32 B (`--dlv`). The integer kernel decides
  the leading levels that end within its 16-bit sums (`Meta2::nint`, levels ending at most 32 B in). Later
  deterministic levels go to the float path, which converts the integer sum once, as the randomised levels already did.
- A plan switch `rand` / `norand` (`Plan::rand`). With `norand`, threshold queries read no randomised level
  (`RandLevels::Never`), decide what the deterministic levels leave from full vectors, and rotate no group
  (`setup_groups_r`).

- `fewer_deterministic_levels_and_decisions_answer_exactly` now builds deterministic levels past 32 B on the
  synth4k fixture. One variant has seven levels, the last two past 32 B; the other has a single level at 40 B, which
  makes no use of the integer kernel. Each runs every plan with and without `norand`, against brute force, with verify
  and k-NN. The test still refuses schedules past `NDL_MAX`, schedules reaching the first randomised level, and
  levels past the dimension.

Two changes came after the timed runs: the guard that gives an index with no level within 32 B no integer path, and the
study binary's `post_fused_any` for more than 6 levels. Neither touches the paths timed here.

**Unchanged default path.** On the index as built, the unmodified binary and this one give byte-identical bytes read,
rows touched and full reads in all 12 cells (`results/e2e2_base_binary.csv` against variant a of
`results/e2e2_mix_det_norand.csv`). `cargo test --release` passes.

**Correctness** (`verify`, every interval checked against the f64 score):

- At 50k, 200 item and 200 OOD queries at 7 answer sizes, plus filtered sets and k-NN, each variant gave 0 wrong items.
  The interval checks were 60.3M for a, 79.4M for b and 0 for c (c builds no interval beyond the integer levels).
  There were no violations.
- At 1M, variant b with 20 + 20 queries gave 0 wrong items and 0 violations in 1.11 × 10⁹ interval checks.
  Every deterministic decision was implied by the f64 certificate (`results/v_*.log`, `results/v1m_det.log`).

## Results

### End to end, 1M, one thread

| Class | Answer | a: as built, ms | B/item | full % | b: ε = 0, ms | B/item | full % | b / a: time | bytes | full reads |
|---|---|---|---|---|---|---|---|---|---|---|
| item | 0.01% | 1.32 | 1.8 | 0.01 | 1.47 | 3.2 | 0.09 | 1.11× | 1.75× | 8.7× |
| item | 0.1% | 1.92 | 4.2 | 0.06 | 2.85 | 10.2 | 0.41 | 1.48× | 2.43× | 7.1× |
| item | 1% | 6.09 | 14.1 | 0.19 | 9.96 | 35.5 | 1.45 | 1.64× | 2.52× | 7.5× |
| item | 10% | 48.8 | 149.0 | 3.07 | 100.2 | 563.2 | 27.3 | 2.05× | 3.78× | 8.9× |
| item | 50% | 78.7 | 316.4 | 10.1 | 176.4 | 1,203 | 64.0 | 2.24× | 3.80× | 6.3× |
| item | 75% | 74.5 | 277.8 | 8.40 | 173.2 | 1,075 | 56.6 | 2.33× | 3.87× | 6.7× |
| OOD | 0.01% | 10.8 | 19.9 | 0.02 | 12.4 | 26.1 | 0.34 | 1.15× | 1.31× | 21× |
| OOD | 0.1% | 15.6 | 30.7 | 0.08 | 19.0 | 48.3 | 1.01 | 1.22× | 1.57× | 12× |
| OOD | 1% | 32.1 | 80.2 | 0.73 | 56.0 | 253.7 | 10.4 | 1.74× | 3.16× | 14× |
| OOD | 10% | 57.5 | 209.9 | 5.52 | 125.2 | 790.4 | 40.0 | 2.18× | 3.77× | 7.2× |
| OOD | 50% | 86.7 | 369.5 | 12.5 | 190.5 | 1,349 | 72.3 | 2.20× | 3.65× | 5.8× |
| OOD | 75% | 79.4 | 323.1 | 10.3 | 183.6 | 1,229 | 65.1 | 2.31× | 3.80× | 6.3× |

A plain f16 scan of every row (`mode=scan`) takes 177.6–189.7 ms on this machine (`results/e2e2_scan.csv`).
Variant c, with the randomised levels skipped and nothing in their place, takes 2.0–22.5 ms at 0.01% and 185–195 ms
at 50–75%. It reads full vectors for 79–99% of rows at answers of 10% and above.

**Code bytes alone** (bytes read less 1,536 B per full read): b reads 1.06–1.20× a's at answers of 1% or less, 1.36×
at OOD 1%, and 1.35–1.41× at 10–75%. So the extra full vectors cost more than the extra code. b's deep levels let
6–21× as many rows through to their full vectors, and each of those costs 1,536 B and about 100 ns.

### Where the difference arises

The two variants are identical through 32 B, so the same rows enter the level at 56 B. The table gives the share of
each level's entrants decided there, in %:

| Cell | Variant | 16 B | 32 B | 56 B | 96 B | 160 B | 256 B |
|---|---|---|---|---|---|---|---|
| item 1% | a | 47.9 | 42.0 | 50.8 | 67.7 | 59.6 | 57.3 |
| | b | 47.9 | 41.8 | 40.7 | 38.6 | 30.6 | 19.4 |
| item 50% | a | 1.1 | 1.7 | 7.4 | 39.0 | 52.5 | 60.4 |
| | b | 1.1 | 1.7 | 3.6 | 8.9 | 13.4 | 11.6 |
| OOD 1% | a | 20.9 | 20.1 | 43.3 | 79.8 | 71.5 | 62.7 |
| | b | 20.8 | 20.1 | 29.6 | 40.6 | 40.8 | 30.4 |
| OOD 50% | a | 0.2 | 0.6 | 4.1 | 34.4 | 51.3 | 58.8 |
| | b | 0.2 | 0.6 | 2.0 | 6.1 | 11.0 | 10.9 |

The share is computed from `enter_frac_by_level`. The deterministic levels' power falls with depth; the randomised
levels' rises. This is the ℓ1-against-c·ℓ2 behaviour that `research/origins/FINDINGS.md` §5 and `theory/05-bytes.md`
§5.2 describe. At the hand-over level (56 B), the randomised level decides 1.25–2× as many of the same entrants as a
deterministic level of the same code bytes, while reading 29.5 B per entrant against 24.5 B.

## Reading

1. **ε = 0 does not pay at large answers or OOD.** At 10–75% answers the deterministic-only index costs about what a
   scan does. A planner would scan instead, and the index would give up its large-answer advantage. At the smallest
   item answers the gap is 11–48% in time, because most rows there are decided by the cut, the sorted range and the
   first two levels, and those are deterministic in both variants.
2. **The hand-over at 32 B is not too early, and may be too late.** Chapter 5 §5.2's model (built curves, c = 8) puts
   the first randomised level 3% on the losing side of a deterministic level at the same bits. Measured at 1M, it
   decides 1.25–2× as many entrants at 56 B. That points the other way, so a hand-over at 24 B or earlier deserves the
   test that `theory/07-open-problems.md` lists as owed. `research/handover/` has since run it at 16 and 24 B: 16 B
   reads 1–6% fewer bytes than 32 B, and no time difference resolved.
3. **What ε buys in guarantees** is unchanged by this study. With ε = 0 every answer is exact for every seed, including
   against a party that reads the seed (chapter 3 §3.5). The price measured here is up to 2.3× in time at large
   answers.

## Limits

- Variant b's deep levels are the index's deterministic code continued, not one designed for deep levels.
  `research/per-item-code/REPORT.md` measures the built deterministic code at 1.19× its floor up to 296 bits. Chapter 5
  §5.2's model puts the best layouts found at 1.2–1.9× narrower than the built deterministic code at 56–256 B. A better
  deep deterministic code could close part of the gap; none was tried.
- Variant b's levels beyond 32 B run on the float path, as the randomised levels do, because the integer kernel holds
  32 B. An integer kernel for deep levels would cut decode time but not bytes or full reads.
- One dataset, one dimension (768), one VM with 4 cores. Unfiltered threshold queries only: visible sets and k-NN were
  checked for correctness at 50k and 1M, not timed. Approximate k-NN was not run with deterministic levels past 32 B.
- The planner is the same rule in both variants. At large answers it keeps b on the index path even where a scan is no
  slower.

## Files

- `run_e2e.sh`: the timing run (paths of the machine it ran on).
- `encode_q.py`: the OOD query encoding.
- `results/e2e2_mix_det_norand.csv` and `results/e2e_1.log`: variants a, b and c.
- `results/e2e2_scan.csv`: the scan reference.
- `results/e2e2_base_binary.csv`: the unmodified binary.
- `results/v_*.log` and `results/v1m_det.log`: verify at 50k and 1M.
- `results/build_c1m_*.log`: the two encodings.

The command for the main run:

```bash
IDX=~/idx/c1m_mix run_e2e.sh liminal e2e_1 --index-b ~/idx/c1m_det --b repack,norand --c repack,norand \
  e2e --nq 20 --runs 3 --knn 0 --sizes 0.0001,0.001,0.01,0.1,0.5,0.75
# the deterministic-only index: liminal --v2 --index c1m_det --rebuild --dlv 16,32,56,96,160,256 --rlv 264
```
