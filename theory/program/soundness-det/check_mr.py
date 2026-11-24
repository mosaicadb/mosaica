#!/usr/bin/env python3
"""Item 5 (a): the f32 evaluation of m.r from the stored key, every key against many centre norms.
Code (q.rs run_cluster, the same operations as index.rs item_scale's a): a = fl32(ah / 32767), mr = fl32(fl32(mn32 a) - fl32(mn32 mn32)),
mn32 = fl32(mn). Reference: mn (ah/32767) - mn^2 in f64 from the f64 norm mn (its own rounding, about 4e-16, is far below
what is measured). Claim E1: |mr - ref| <= 4 u (1 + mn) mn (1 + 3u), u = 2^-24, and so <= 5e-7 mn for mn <= 1.09."""
import numpy as np
u = 2.0 ** -24
keys = np.arange(-32767, 32768, dtype=np.int32)
a32 = keys.astype(np.float32) / np.float32(32767.0)
a64 = keys.astype(np.float64) / 32767.0
rng = np.random.default_rng(11)
norms = np.concatenate([
    rng.uniform(0.0, 1.09, 6000), rng.uniform(0.99, 1.09, 6000), rng.uniform(1.0, 1.0001, 2000),
    1.09 - rng.uniform(0, 1e-6, 500), 2.0 ** -rng.uniform(0, 30, 1500),
    (1.0 + rng.uniform(0, 4e-7, 2000)) * 2.0 ** -rng.integers(0, 3, 2000),      # just above powers of two
    np.nextafter(np.float32(1.0), np.float32(2.0)).astype(np.float64) * np.ones(1), [1.0, 1.09, 0.5, 0.75]])
norms = norms[(norms > 0) & (norms <= 1.09)]
worst_rel = worst_cnt = worst_da = 0.0
arg = None
viol = 0
for mn in norms:
    m32 = np.float32(mn)
    mr = (m32 * a32 - m32 * m32).astype(np.float64)       # numpy float32 arithmetic: one rounding per operation, no FMA
    err = np.abs(mr - (mn * a64 - mn * mn))
    e = err.max()
    viol += int((err > 4 * u * (1 + mn) * mn * (1 + 3 * u) + 1e-22).sum())
    if e / mn > worst_rel:
        worst_rel, arg = e / mn, (mn, int(keys[err.argmax()]))
    worst_cnt = max(worst_cnt, e / (4 * u * (1 + mn) * mn))
    worst_da = max(worst_da, e / (5e-7 * mn))
print(f"{len(norms)} centre norms in (0, 1.09] x 65535 keys = {len(norms) * 65535} cases")
print(f"largest error / |m|: {worst_rel:.4e} at (|m|, key) = {arg}")
print(f"largest error / (4 u (1 + |m|) |m|): {worst_cnt:.4f}; largest error / (5e-7 |m|): {worst_da:.4f}; cases above the bound of Lemma E1: {viol}")
print(f"spare of DA's 5e-7 at |m| = 1.09 by the lemma: {5e-7 - 4 * u * 2.09 * (1 + 3 * u):.3e}; at |m| = 1: {5e-7 - 8 * u * (1 + 3 * u):.3e}")
