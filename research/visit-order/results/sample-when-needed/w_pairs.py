"""The W rules' pair-level checks from study_w_rule's tables (crates/liminal/src/v2/e2e.rs), and the midpoint scalar.
Per level, over the benchmark queries' (query, cluster) pairs holding a true neighbour (and over all pairs of the first
20 clusters): actual over predicted spread, sqrt(D'SD / tau^2), p10 / median / p90 for W1, W2, W2d; the share of pairs
whose actual exceeds tau by more than 20%; the bounds over the actual (p10 / median / p90) and the share below it.
Midpoint scalar k per group and level: sqrt(sum of the midpoints' mean squared error / sum of D'SD) over the corpus-row
queries' pairs; with it, the midpoint error over k tau.
usage: python3 -I w_pairs.py NAME TEST_TABLE DATA_TABLE OUT_K.json
"""
import json
import sys

import numpy as np

name, tf, df, kout = sys.argv[1:5]
C = "qi c g l nc hit a_ref a_du dn2 uh T w1 w2 w2d b1 b2 gamma".split()
t = dict(zip(C, np.loadtxt(tf, comments="#").T))
dd = dict(zip(C, np.loadtxt(df, comments="#").T))
ng = int(max(t["g"].max(), dd["g"].max())) + 1
ndl = int(t["l"].max()) + 1
k = np.ones((ng, ndl))
for g in range(ng):
    for l in range(ndl):
        s = (dd["g"] == g) & (dd["l"] == l)
        if s.any():
            k[g, l] = np.sqrt(dd["a_ref"][s].sum() / dd["a_du"][s].sum())
json.dump({"k": k.tolist()}, open(kout, "w"))
q = lambda v: f"{np.quantile(v, 0.1):.2f} / {np.median(v):.2f} / {np.quantile(v, 0.9):.2f}"
print(f"## {name}: {len(np.unique(t['qi']))} queries; pairs holding a true neighbour {int(((t['hit'] == 1) & (t['l'] == 0)).sum())}, "
      f"all {int((t['l'] == 0).sum())}; midpoint scalar k per group, p10 / median / p90 by level: "
      + ", ".join(q(k[:, l]) for l in range(ndl)))
for l in range(ndl):
    for lab, sel in (("true-neighbour pairs", (t["hit"] == 1) & (t["l"] == l)), ("all pairs", t["l"] == l)):
        act = np.sqrt(t["a_du"][sel])
        mid = np.sqrt(t["a_ref"][sel])
        kk = k[t["g"][sel].astype(int), l]
        print(f"  level {l}, {lab}: actual over predicted (p10 / median / p90); share of actual > 1.2 tau; midpoint error over k tau")
        for w in ("w1", "w2", "w2d"):
            tau = np.sqrt(np.maximum(t[w][sel], 1e-300))
            print(f"    {w.upper():<4} {q(act / tau)}   {np.mean(act > 1.2 * tau):.3f}   {q(mid / (kk * tau))}")
        for b in ("b1", "b2"):
            r = t[b][sel] / act
            print(f"    bound {b[1]} ({'W1' if b == 'b1' else 'W2'} split) over actual {q(r)}, below actual in {np.mean(r < 1):.3f}")
        print(f"    gamma p10 / median / p90 {q(t['gamma'][sel])}; midpoint over D.u {q(mid / act)}")
