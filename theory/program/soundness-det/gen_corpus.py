#!/usr/bin/env python3
"""Synthetic corpora for the end-to-end attack (e2e in emu/src/main.rs). Usage: gen_corpus.py <kind> <n> <N> <out.npy> [seed]
kinds:
  gauss   clustered unit vectors (centre + noise, normalised)
  dup     clusters of exact duplicates and near-duplicates along their centre, rows not renormalised after f16 rounding
  aniso   residuals with a fast-decaying spectrum (an ill-conditioned dual basis) around few centres
"""
import sys, numpy as np
kind, n, N, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 1
rng = np.random.default_rng(seed)
def unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)
if kind == "gauss":
    K = max(8, N // 150)
    c = unit(rng.standard_normal((K, n)))
    lab = rng.integers(0, K, N)
    x = unit(c[lab] + 0.35 * rng.standard_normal((N, n)) / np.sqrt(n) * np.sqrt(n) * 0.12)
elif kind == "dup":
    K = max(8, N // 150)
    c = unit(rng.standard_normal((K, n)))
    lab = rng.integers(0, K, N)
    x = unit(c[lab] + 0.05 * rng.standard_normal((N, n)))
    # a third of the clusters: exact duplicates of one row; another third: tiny perturbations
    for k in range(K):
        idx = np.where(lab == k)[0]
        if k % 3 == 0:
            x[idx] = x[idx[0]]
        elif k % 3 == 1:
            x[idx] = unit(x[idx[0]] + 1e-4 * rng.standard_normal((len(idx), n)))
    # rows with a few large coordinates, whose f16 rounding carries the norm past 1
    for i in rng.choice(N, N // 20, replace=False):
        v = np.zeros(n); j = rng.choice(n, 3, replace=False); v[j] = rng.standard_normal(3); x[i] = unit(v + 1e-3 * rng.standard_normal(n))
elif kind == "aniso":
    K = max(4, N // 400)
    c = unit(rng.standard_normal((K, n)))
    lab = rng.integers(0, K, N)
    spec = np.exp(-np.arange(n) * (8.0 / n))  # singular values down to e^-8
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    x = unit(c[lab] + 0.4 * (rng.standard_normal((N, n)) * spec) @ Q.T)
else:
    raise SystemExit("unknown kind")
np.save(out, x.astype(np.float32))
print(kind, x.shape, "max |norm-1|", np.abs(np.linalg.norm(x.astype(np.float16).astype(np.float64), axis=1) - 1).max())
