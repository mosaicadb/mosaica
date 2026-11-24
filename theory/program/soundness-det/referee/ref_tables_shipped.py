"""Referee: the shipped tree tables (crates/liminal/src/tree_tables.json, which fit.rs line 740 and tools/fit.py write
into every fit) against the conditions of CLAIMS.md that concern them:
  H3  as the code asserts it (mod.rs 296-297): top = max_j (max|cent_j| + sum_st |delta_j,st|) < 3.5
  H3  as CLAIMS states it: M' = the largest, over the field histories a coordinate can have (det_alloc_tree: tree moves
      0 -> k1 -> k2 ..., then residual stages at the last depth), of the sum over its fields of the largest |field value|
  H4b's sufficient condition: every deterministic field's 16 values straddle zero (min <= 0 <= max)
The residual stages' delta are recomputed as DetTab::new does (mod.rs 280-294) with the standard normal quantile of
Python's statistics module in place of the crate's inv_norm, so their last digits are [model]."""
import json, itertools
from statistics import NormalDist
import numpy as np
from rnd import f32, sub32
J = json.load(open("../../../../crates/liminal/src/tree_tables.json"))
tc, te = J["tree_cent"], J["tree_edges"]
cent = {0: [0.0]}; edges = {0: []}
for b in (1, 2, 4):
    cent[b] = [f32(tc[b][i]) for i in range(1 << b)]
    edges[b] = [te[b][i] for i in range((1 << b) - 1)]
print("cent[1] =", cent[1]); print("cent[2] =", cent[2]); print("cent[4] =", [round(v, 4) for v in cent[4]])
nd = NormalDist(); ns = 200000
xs = np.array([nd.inv_cdf((i + 0.5) / ns) for i in range(ns)])
delta = {}
for j in (1, 2, 4):
    idx = np.searchsorted(np.array(edges[j]), xs, side="left")
    r = xs - np.array(cent[j])[idx]; delta[j] = []
    for st in range(4):
        dl = f32(float(np.abs(r).mean())); delta[j].append(dl)
        r = r - np.where(r >= 0, dl, -dl)
    print(f"delta[{j}] =", [round(v, 5) for v in delta[j]])
top = max(max(abs(v) for v in cent[j]) + sum(delta[j]) for j in (1, 2, 4))
print(f"asserted quantity top = {top:.6f}  (< DECODED_MAX = 3.5: {top < 3.5});  12.012/4 = 3.003 (own tables, Finding A2): top is {'above' if top > 3.003 else 'below'} it")
# fields: tree steps and stages
def step(frm, to): return [sub32(cent[to][i], cent[frm][i >> (to - frm)]) for i in range(1 << to)]
worst = 0.0; nostraddle = []
for frm, to in [(0, 1), (0, 2), (0, 4), (1, 2), (1, 4), (2, 4)]:
    v = step(frm, to)
    if not (min(v) <= 0 <= max(v)): nostraddle.append((frm, to))
    print(f"tree field {frm} -> {to}: values in [{min(v):+.4f}, {max(v):+.4f}], largest |value| {max(abs(x) for x in v):.4f}, range/largest = {(max(v) - min(v)) / max(abs(x) for x in v):.3f}")
paths = [[1], [2], [4], [1, 2], [1, 4], [2, 4], [1, 2, 4]]
for p in paths:
    s = 0.0; prev = 0
    for k in p:
        s += max(abs(x) for x in step(prev, k)); prev = k
    for nst in range(5):
        tot = s + sum(delta[p[-1]][:nst])
        worst = max(worst, tot)
    # largest |decoded value| on this path with all stages: exact maximum over leaves
    dec = max(abs(sum(step(a, b)[i >> (p[-1] - b)] for a, b in zip([0] + p[:-1], p))) for i in range(1 << p[-1])) + sum(delta[p[-1]])
    print(f"history 0 -> {' -> '.join(map(str, p))} + 4 stages: sum of the fields' largest |value| = {s + sum(delta[p[-1]]):.6f}; largest |decoded value| = {dec:.6f}; fields {len(p) + 4}")
print(f"M' (sum of field maxima, the quantity CLAIMS' H3 and Lemma A3 (c) use) = {worst:.6f}; the code asserts top = {top:.6f} < 3.5, not M'")
print("every tree field straddles zero:", not nostraddle, nostraddle, "; a stage field is (-delta, +delta) and always does")
print("most fields one coordinate can have: 3 tree moves + 4 stages = 7 (CLAIMS, Lemma A4 (b), counts 'at most five f32 increments')")
