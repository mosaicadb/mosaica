# Phase 4a: the LAION validation run

- `predictions.md` and `predictions.json` were written by `scripts/model.py fit` from the counts at 0.48M, 0.96M,
  1.93M and 4.82M (seeds 0 and 1). They were committed before any arm was built or timed at 2.5M, 7.5M or 9.65M.
- The model is layered.md's law of the read, log count = c + eta log N + gamma log(S / 2,000), fitted per arm family,
  query kind, recall (0.9, 0.95) and count (rows touched, stored vectors read). S is the rows a cluster under today's
  rule (2,000 up to 2M rows, 4,000 up to 8M, 8,000 beyond). For phase 3's leaves (lf), S / 2,000 is the leaves a
  parent. For plain 2,000-row clusters (p2k), S is fixed. The counts are the means over each kind's 100 queries of the
  200-query subset, at the recall taken log-linearly between psi grid points.
- Limits stated before the check:
  - eta for def and lf rests on the three sizes where S = 2,000;
  - gamma rests on 4.82M alone (S = 4,000, F = 2);
  - at 9.65M the prediction carries S = 8,000 (F = 4) from F = 2.
