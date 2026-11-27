# Where to hand over: the randomised levels from 16, 24 or 32 B at 1M

The index as built hands over from deterministic to randomised levels at 32 B. Chapter 5 §5.2's model puts the
hand-over between 32 and 40 B with the built codes. `research/eps0-deterministic/` found that at 56 B a randomised
level decides 1.25–2× as many entrants as a deterministic one, which points earlier. This study moves the hand-over
to 24 B and to 16 B on the same data, queries, machine and binary.

**Answer.** Handing over at 16 B reads 1–6% fewer bytes than at 32 B in every one of the 12 cells. At 24 B the bytes
are within ±4%, more in some cells and fewer in others. Neither moves the time by more than this machine's noise:
across three runs the time ratios per cell range from 0.81 to 1.33, and their medians from 0.90 to 1.12. If anything,
the 16-byte hand-over is slower: its median ratio is above 1 in 8 of 12 cells. Its randomised level at 32 B decides
more rows than the deterministic level there, but it reads 22 B of code and scalars per entrant against 16.5 B, and it
runs on the float path, not the integer kernel. The build's 32 B stays: the earlier hand-over saves bytes, and no time
gain from it was measured.

## Setup

The data, queries, machine, binary and timing are those of `research/eps0-deterministic/REPORT.md`: the 1M BioCLIP-2
set (999,000 rows), 20 held-out item queries and 20 OOD text-prompt queries, a 4-core Intel Xeon VM with AVX-512, one
pinned thread, and the study binary of that report (`--dlv` past 32 B and `norand`, neither used here). One fit,
hard-linked into one directory per variant and re-encoded:

| Variant | Deterministic levels | Randomised levels | L | Constants | Stored B/item by level |
|---|---|---|---|---|---|
| H32, as built | 16, 32 | 56, 96, 160, 256 | 4 | 6.931, 7.963 | 18.5, 35.0, 64.5, 105.5, 174.5, 275.5 |
| H24 | 16, 24 | 56, 96, 160, 256 | 4 | 7.679, 7.963 | 18.5, 27.0, 65.5, 108.0, 175.0, 273.2 |
| H16 | 16 | 32, 56, 96, 160, 256 | 5 | 7.907, 7.988 | 18.5, 40.5, 62.5, 108.0, 172.0, 274.0 |

H16 keeps the build's level boundaries and makes the level at 32 B randomised. Its group 0 codes block 0 at 1 bit and
block 2 at ⅛ bit there. H24 keeps the build's four randomised levels, so its first one codes 32 B instead of 24 B.

The variant that would keep every boundary with a hand-over at 24 B (deterministic 16 and 24, randomised 32 to 256)
is degenerate. The rate design gives its 8-byte randomised level at 32 B no coded bit in any group, so it would store
scalars and decide nothing (`results/build_c1m_h24r.log`). It was not timed.

**Constants.** With five randomised levels the budget is ln(1/δ) = ln(2²⁰·5/10⁻⁹) = 36.196. The fit's certificate was
for 35.973 (L = 4), so it would not cover the new budget, and the build would fall back to a looser closed form. The
four-block layout was therefore certified at 36.1957 (`liminal certify-layout`, X = 7.988 in 4 s,
`results/cert_L5.log`), and that certificate was added to H16's fit. Each level takes the smallest of the
certificate, the exact one-block tail, the convex-order bound and Chernoff's, as built; H24's first level, with
blocks 0 and 1 coded, takes the convex-order bound, 7.679, which is below the certificate's 7.963.

**Correctness.** At 50k (N = 2¹⁶), 200 item and 200 OOD queries at 7 answer sizes, with filtered sets and k-NN,
H24 and H16 each gave 0 wrong items and 0 violations. That was 60.0M and 82.9M interval checks; the largest
randomised errors were 4.89 and 4.71 sd (`results/v50k_*.log`).

**Runs.** Three interleaved runs of `e2e --nq 20 --runs 3`: two with H32 first, and one with H16 first and H32 last.
Bytes, rows touched and full reads are the same in every run, so only times vary. `summarise.py` gives the per-cell
ratios.

## Results

Ratios are to H32 in the same run. Bytes include full vectors; "code" is bytes less 1,536 B per full read.

| Cell | H32 ms (3 runs) | H24 time, median of 3 | H24 bytes | H24 code | H16 time, median of 3 | H16 bytes | H16 code |
|---|---|---|---|---|---|---|---|
| item 0.01% | 1.29 / 1.22 / 1.40 | 0.93 | 1.009 | 1.019 | 1.02 | 0.943 | 0.929 |
| item 0.1% | 1.82 / 1.81 / 2.36 | 1.04 | 0.976 | 1.006 | 1.12 | 0.968 | 0.960 |
| item 1% | 6.16 / 5.59 / 7.48 | 1.00 | 0.995 | 1.019 | 1.07 | 0.977 | 0.969 |
| item 10% | 51.8 / 48.6 / 49.4 | 1.02 | 0.994 | 0.996 | 1.06 | 0.965 | 0.957 |
| item 50% | 79.6 / 79.3 / 88.8 | 0.97 | 0.987 | 0.983 | 0.97 | 0.979 | 0.981 |
| item 75% | 72.7 / 72.7 / 75.2 | 0.98 | 0.986 | 0.984 | 1.02 | 0.975 | 0.977 |
| OOD 0.01% | 14.7 / 12.3 / 13.9 | 0.95 | 1.044 | 1.044 | 0.90 | 0.986 | 0.985 |
| OOD 0.1% | 17.5 / 16.9 / 15.6 | 1.00 | 1.041 | 1.044 | 1.03 | 0.958 | 0.957 |
| OOD 1% | 33.0 / 32.8 / 33.4 | 1.02 | 1.011 | 1.016 | 1.04 | 0.940 | 0.930 |
| OOD 10% | 59.2 / 61.4 / 59.4 | 1.06 | 1.002 | 0.997 | 1.06 | 0.979 | 0.965 |
| OOD 50% | 87.2 / 86.2 / 88.3 | 1.01 | 1.008 | 0.988 | 1.01 | 0.991 | 0.984 |
| OOD 75% | 81.2 / 79.6 / 79.7 | 1.02 | 1.008 | 0.989 | 1.06 | 0.988 | 0.979 |

**The level at 32 B.** H32 and H16 are identical through 16 B, so the same rows enter the level at 32 B. The table
gives the share of those entrants decided there:

| Cell | H32, deterministic 16 → 32 B | H16, randomised at 32 B |
|---|---|---|
| item 1% | 42.0% | 45.8% |
| item 50% | 1.7% | 2.3% |
| OOD 1% | 20.1% | 25.4% |
| OOD 50% | 0.6% | 1.0% |

The randomised level decides 1.1–1.6× as many entrants. It reads 16 B of code and about 6 B of scalars per entrant
(‖y_j‖ for four blocks, κ_j and tan φ_j for two coded blocks), against 16 B of code and a 0.5 B norm code. The net gain in
bytes, 1–6% of the query, is spread over this level and the next: at item 1% the shares of N entering 56 B and 96 B
fall from 7.08% and 3.48% to 6.60% and 2.28%; at OOD 1% from 60.5% and 34.3% to 56.6% and 22.9%.

## Reading

1. **In bytes the hand-over belongs at 16 B or earlier, not at 32–40 B.** That refutes in direction the model's
   built-curve hand-over (chapter 5 §5.2, between 32 and 40 B). It agrees with the model's ideal-curve hand-over
   (at most 16 B). The referee had warned that the built-curve figure is driven by the constant deterministic factor
   1.19 (chapter 5 §5.1, omission 2).
2. **In time the hand-over is undecided** on this machine, as chapter 5 §5.2 found it to be in the model. A
   randomised level reads more stored bytes per entrant than a deterministic one and decodes scalars on the float
   path. Here that costs about what the extra decisions save.
3. **24 B as tried changes nothing.** H24 differs from H32 by moving 8 B of code from the deterministic prefix into
   the first randomised level, not by adding a level. The extra rows its 24-byte prefix leaves undecided cost about
   what the larger first randomised level saves.

## Limits

- One dataset, dimension 768, one shared VM. Its timing noise (single-run ratios 0.81–1.33) hides any time effect
  under about 5–10%. A quiet machine and more queries are needed to settle time.
- Hand-overs below 16 B were not tried, nor a randomised level at 24 B after a 16 B prefix.
- The rate design is the build's (`CSG`, quantum 16 bits). A design tuned for a randomised level at 32 B, for example
  one coded block at a higher rate, was not tried.
- Unfiltered threshold queries only for timing. Filtered sets and k-NN were checked for correctness at 50k.

## Files

- `results/e2e2_ho_*.csv` and `results/ho_*.log`: the three runs.
- `summarise.py`: the ratios.
- `results/v50k_*.log`: verify at 50k.
- `results/build_c1m_*.log`: the encodings.
- `results/cert_L5.log`: the certificate at L = 5.

The runs use `research/eps0-deterministic/run_e2e.sh`. The variants were rebuilt with
`--rebuild --dlv 16,24` (H24) and `--rebuild --dlv 16 --rlv 32,56,96,160,256` (H16, after adding the certificate to
its `meta.json`).
