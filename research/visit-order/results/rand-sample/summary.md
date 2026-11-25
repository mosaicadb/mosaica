# Randomised-level sample (ef8ae58), timed against 1fc22a5 and d999606

Time-to-recall runs: four arms back to back on core 11 per dataset (machine quiet), unfiltered and four sets:
d999606, 1fc22a5, ef8ae58 at level_psi 3 (`-lp3`), ef8ae58 at level_psi max(0, psi - 1.5) (`-lo15`). Tables in
`../level-psi-r/<dataset>-table.txt` and `../level-psi-r/1fc22a5-over-d999606.txt`; recall at psi 4/5/6/7/9 and the
counts at psi 5 in `summary-recall.txt`.

Phase profile (`phases-split.txt`, `diag.py`, `profile_split.sh`): LAION and yahoo, unfiltered, psi 5 and 6, 100 queries x
3, means in us. ef8ae58's arms were profiled with 98cf71c, the same library plus `Stats::sample_cyc` (SAMPLE: all of a
sample's work, in no other phase). The sample does the query's first rotations and builds the randomised levels' tables
that the run then takes, so ROTLATE and part of TABLES move from the run into SAMPLE.

ef8ae58 over 1fc22a5, mean query time, split (us):

| | LAION psi 6, lp3 | LAION psi 6, lo15 | yahoo psi 6, lp3 | yahoo psi 6, lo15 |
|---|---|---|---|---|
| total | 5852 - 4114 = +1738 | 6738 - 4114 = +2624 | 1065 - 643 = +422 | 1149 - 643 = +506 |
| (1) the sample (SAMPLE, less the rotations and tables it took over) | +2375 - 230 - 168 = +1977 | +2412 - 230 - 138 = +2044 | +356 - 33 - 6 = +317 | +351 - 33 - 10 = +308 |
| (2) the run's randomised and deterministic level work (REPACK, DECODE, BOUNDS, COMPACT) | -396 | +250 | +45 | +112 |
| (3) the caps' thresholds (LVSETUP) | +129 | +175 | +26 | +33 |
| (3) stored vectors read (FULL) | +34 | +40 | +7 | +7 |
| (3) the rest: other phases and time in none (residual) | -6 | +115 | +27 | +46 |

Rows past the deterministic levels at psi 6: LAION 7,815 (lp3), 20,512 (lo15); yahoo 2,697 (lp3), 3,598 (lo15).
Rows sampled: LAION 9,487, yahoo 1,796 (128 per sampled cluster); about 32 us per sampled cluster on LAION and 25 us
on yahoo, against about 40 us and 31 us for a whole index-path read of a cluster in 1fc22a5 (RUNCL per cluster).
