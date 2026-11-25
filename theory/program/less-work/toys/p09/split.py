# The answer cell's key split into its radial and directional parts (proposal 09, identity (9.2)):
#   a = q.m_c = s (x.m_c) + sqrt(1 - s^2) (w.m_c),   q = s x + sqrt(1 - s^2) w,  w a unit vector orthogonal to x.
#   python3 split.py <name> <seed> <size> <arr> [queryset]     (means from decomp.py's cache or computed)
import sys, json, os, glob
import numpy as np
from p09lib import *

name, seed, size, arr = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
qs = sys.argv[5] if len(sys.argv) > 5 else None
meta = json.load(open(f"{PREP}/{name}/meta.json"))
kind = qs or f"test_{list(meta['kinds'])[0]}"
E = np.load(f"{W9}/{name}/ev_{arr}_pc{size}_s{seed}_{kind}_exact.npz")
if kind.startswith("test_"):
    Q = np.load(f"{PREP}/{name}/q_{kind[5:]}.npy"); ids = np.load(f"{PREP}/{name}/truth_q_{kind[5:]}.npz")["ids"][:, :10]
else:
    sn = np.load(f"{GA}/{name}/sample_nn.npz"); Q = corpus_rows(name, sn["rows"]); ids = sn["nn"]
for f in glob.glob(f"{W9}/{name}/means_*_pc{size}_s{seed}.npz"):
    R = np.load(f); tags = os.path.basename(f).split("_")[1:3]
    if arr in tags:
        M = R["MA"] if tags[0] == arr else R["MB"]; break
asg = (np.load(f"{SC}/{name}/nest_pc{size}_s{seed}.npz")["sub"] if arr == "nest" else
       np.load(f"{SC}/{name}/flat_pc{size}_s{seed}.npz")["assign"] if arr == "flat" else
       np.load(f"{W9}/{name}/assign_{arr}_pc{size}_s{seed}.npy"))
X = corpus_rows(name, ids.ravel()).reshape(len(Q), 10, -1)
Mc = M[asg[ids]]                                              # nq x 10 x n
rho = np.einsum("qtn,qtn->qt", X, Mc).astype(np.float64)        # the answer row's own radial key x.m_c
a = E["a"].astype(np.float64); s = E["s"].astype(np.float64); U = E["U"].astype(np.float64)
s = np.minimum(s, 0.9999); dirn = (a - s * rho) / np.sqrt(1 - s ** 2)
lnU = np.log(U)
hard = lnU >= np.quantile(lnU, 0.9)
print(f"{name} {arr} pc{size} s{seed} {kind}: pairs {a.size}")
print(f"  s mean {s.mean():.4f}; a mean {a.mean():.4f} = radial {np.mean(s * rho):.4f} + directional {np.mean(np.sqrt(1 - s ** 2) * dirn):.4f}")
print(f"  x.m_c mean {rho.mean():.4f} sd {rho.std():.4f};  w.m_c mean {dirn.mean():.4f} sd {dirn.std():.4f}")
va = a.var(); r1 = s * rho; r2 = np.sqrt(1 - s ** 2) * dirn
print(f"  var a {va:.5f}: radial {r1.var():.5f}, directional {r2.var():.5f}, 2cov {2 * np.cov(r1.ravel(), r2.ravel())[0, 1]:.5f}")
print(f"  corr(ln U, a) {np.corrcoef(lnU.ravel(), a.ravel())[0, 1]:.3f}; corr(ln U, radial) {np.corrcoef(lnU.ravel(), r1.ravel())[0, 1]:.3f}; "
      f"corr(ln U, directional) {np.corrcoef(lnU.ravel(), r2.ravel())[0, 1]:.3f}; corr(ln U, s) {np.corrcoef(lnU.ravel(), s.ravel())[0, 1]:.3f}")
print(f"  hardest 10% of pairs: radial {r1[hard].mean():.4f} (all {r1.mean():.4f}); directional {r2[hard].mean():.4f} (all {r2.mean():.4f}); "
      f"s {s[hard].mean():.4f}; x.m_c {rho[hard].mean():.4f}; cell rows {E['ncell'][hard].mean():.0f} (all {E['ncell'].mean():.0f})")
ybar = E["ybar"][:, None]
print(f"  centred: answers' score above the field mean {np.mean(s - ybar):.4f}; key above {np.mean(a - ybar):.4f}; field sd {E['ysd'].mean():.4f}")
