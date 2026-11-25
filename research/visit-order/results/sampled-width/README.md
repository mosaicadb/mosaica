# The sampled level width: results

The runs of the branch `research/sampled-width` (21 November 2026, last commit 5dd425a), which built and timed a
per-cluster statistical width for approximate k-NN's deterministic levels, estimated from a sample of the cluster's
rows. Five folders hold them:

| Folder | Build | What |
|---|---|---|
| `sampled-width/` | 7ac09e9 against 1fc22a5 | the sampled width timed on the eight datasets, its phase profile, integer against float levels |
| `level-psi/` | 0a4a009 against 1fc22a5 | the levels' psi set apart from the stop's (`level_psi`) |
| `rand-sample/`, `level-psi-r/` | ef8ae58 against 1fc22a5 and d999606 | the sample read at a randomised level; its time split by phase (`rand-sample/summary.md`) |
| `sample-when-needed/` | 67cf29f, 5dd425a | the build-time ratio, first-K samples, the derived width's decomposition, and the query-dependent rule W (W1, W2, W2d) replayed |

The write-up is in the theory notes: [`theory/program/LOG-2026-11-21.md`](../../../../theory/program/LOG-2026-11-21.md)
and [`theory/06-approximate.md`](../../../../theory/06-approximate.md) (§6.17 and §6.18), with the claims in
[`theory/LEDGER.md`](../../../../theory/LEDGER.md). The outcome: the sampled width was too slow against the derived
width; W2, a per-query width from stored second-moment forms (branch `research/w-rule`), replaced it, and the height
width later replaced W2 (`../w-principled/`).

The branch's code (the sampled width, the `level_psi` knob, the sample's counters, and `ab_orders.py`'s
`--level-psi` flags) is not in the library, which keeps only the height width; it is on the branch at 5dd425a, which
reproduces these runs.
