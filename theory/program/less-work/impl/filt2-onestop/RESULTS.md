# filt2: the one-price stop across k and under visible sets

(draft: numbers being filled in)

## How it was measured

- **Replays** [measured, idealised reader on the library's partition]: whole clusters read, exact scores inside them,
  the library's mu_c, sigma_c(q) and cheap spread rad_c s (filt1's exports; the filt2 indexes have filt1's partition
  and statistics to 1e-9, `check_part.py`), one build seed (fit seed 1000), 1,000 test queries, recall@k against exact
  truth among the visible rows. The rule (kappa, m, f) is the one each index's k = 10 calibration chose (glove 1 / 16 /
  1.0, LAION image 16 / 8 / 1.0, text 16 / 16 / 1.15). gamma is the idealised calibration on 1,000 training queries of
  the served kind (glove `qtrain_item`, text `qtrain_text`, image 1,000 corpus rows, each excluded from its answers).
- **Today's stop**: the library's own reader (`ONE_PRICE_OFF`, `today2.py`), psi swept 0 to 12 under every set and k,
  counted the same way over the clusters it read. "today@set": at the psi that meets the target on that set's (or
  that k's) test queries, the bar's baseline; "today unf": at the psi that meets it unfiltered at k = 10 on the
  training queries, what a user has today at any k and under any filter.
- **Rows**: visible rows in the clusters read. **Bar**: delivered >= target - 0.01 and rows (and, where timed, time)
  <= today@set.
- **Library**: the reader built here, timed with `lw.py` (extended with `--k`, `--vis`, `--truth`): today's stop
  (`ONE_PRICE_OFF`) and the stop under the calibration across k interleaved on one opened index, core 3, 5 passes
  kept, calibration tolerance 20%, 300 queries a slot, counts over all 1,000 test queries, each arm interpolated to the
  target recall (so today's at its re-fitted psi).
