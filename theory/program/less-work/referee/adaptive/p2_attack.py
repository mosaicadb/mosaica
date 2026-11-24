"""Referee's attack on Propositions 2.1 and 2.2 of proposal 05 in model C, by sampled clumps (h = 2 and 3).

Proposition 2.1 says no static rule beats B_leaf(r; thA), whatever the dependence between leaves. The attack: static
rules that use the membership table, which a static rule may: the key of leaf i is A_i + c * (largest parent value
among its clump-mates), for several c of both signs. Each rule's cost at recall r is read off its own threshold.

Proposition 2.2 says no reader beats B_leaf(r; thA + thB). The attack: a reader that is told every B_g and thresholds
A_i + B_g should sit exactly on that floor (so the floor is the cost of a reader told the clump values, not of a
reader who must find them); the adaptive rules of model_c_sim.py are far above it.

Targets found are counted by conditional expectation, as in model_c_sim.py.
usage: p2_attack.py thA thB r h
"""
import sys
import numpy as np
from scipy.special import ndtr, ndtri

thA, thB, r, h = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
N, k = 1e6, 10
thE = 1 - thA - thB
T = -ndtri(k / N)
rng = np.random.default_rng(3)
NCL = 3_000_000 // h * 2
A = rng.normal(size=(NCL, h)) * np.sqrt(thA)
B = rng.normal(size=(NCL, 1)) * np.sqrt(thB)
scale = (N / h) / NCL
p = ndtr(-(T - A) / np.sqrt(1 - thA))                 # chance given the parents only
pB = ndtr(-(T - A - B) / np.sqrt(thE))                # chance given the parents and the clump value
tot = p.sum() * scale


def cost_at(key, value):
    """Read leaves in decreasing key; the number read when the expected targets found reach r * (expected targets)."""
    o = np.argsort(-key.ravel())
    cs = np.cumsum(value.ravel()[o]) * scale
    j = int(np.searchsorted(cs, r * tot))
    return (j + 1) * scale


mates = np.stack([np.delete(A, i, axis=1).max(1) for i in range(h)], axis=1)
print(f"model C, thA {thA}, thB {thB}, h {h}, N {N:.0e}, recall {r}; expected targets {tot:.3f} (should be {k}); "
      f"{NCL:.1e} clumps sampled")
base = cost_at(A, p)
print(f"  static, key A_i (the rule of Theorem 6.20.2):          {base:10,.0f} leaves")
for c in (-0.5, -0.2, -0.05, 0.05, 0.2, 0.5):
    print(f"  static, key A_i + {c:+.2f} * (best mate's parent):      {cost_at(A + c * mates, p):10,.0f} leaves   "
          f"({cost_at(A + c * mates, p) / base:.3f} of the plain static rule)")
print(f"  told every B_g, key A_i + B_g (not a reader of model C): {cost_at(A + B, pB):10,.0f} leaves   "
      f"<- should equal B_leaf(r; thA + thB)")

# The sampled figure above is noisy: a few dozen leaves carry the targets of the told-B rule. A sharper one: the rule
# depends on (A_i, B_g) through S = A_i + B_g ~ N(0, thA + thB) only, so sample S alone, many more times.
tot2 = cost2 = 0.0
M = 40
grid = []
for _ in range(M):
    S = rng.normal(size=5_000_000) * np.sqrt(thA + thB)
    grid.append(np.sort(S)[-200_000:])
S = np.sort(np.concatenate(grid))[::-1]
val = ndtr(-(T - S) / np.sqrt(thE))
cs = np.cumsum(val) * (N / (M * 5_000_000))
j = int(np.searchsorted(cs, r * k))
print(f"  told every B_g, sharper sample ({M * 5_000_000:.0e} leaves, the top 4% kept; expected targets normalised to {k}): "
      f"{(j + 1) * N / (M * 5_000_000):10,.0f} leaves   (B_leaf(0.9; 0.45) = 20,735 by quadrature)")
