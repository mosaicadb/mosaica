# Ten seeds, second look: is a build-time functional itself reproducible across seeds?  Each functional is computed
# on two disjoint halves of the 5,000 build queries; its split-half correlation across the ten seeds says whether the
# seeds differ in it by more than its sampling noise.  Also theta against each half of the test queries' rows.
#   python3 seeds_rel.py     (reads W9/laion/seeds_acc.npz, seeds.csv)
import os, csv
import numpy as np
from scipy.stats import spearmanr
from p09lib import *

name = "laion"
parts = []
for seed in range(10):
    f = f"{PREP}/{name}/part_pc2000_s{seed}.npz"
    if not os.path.exists(f):
        f = f"{GA}/{name}/part_pc2000_s{seed}.npz"
    parts.append(np.load(f)["assign"])
sn = np.load(f"{GA}/{name}/sample_nn.npz"); t = np.load(f"{PREP}/{name}/truth_qtrain_text.npz")
sets = {"trainrows": (sn["nn"], sn["sc"], sn["rows"], slice(2000, 7000), 2.5),
        "traintext": (t["ids"][:5000, :10], t["scores"][:5000, :10], None, slice(7000, 12000), 4.0)}
A = np.load(f"{W9}/{name}/seeds_acc.npz")
R = list(csv.DictReader(open(f"{W9}/{name}/seeds.csv"))); g = lambda k: np.array([float(r[k]) for r in R])
res = {}
for i, a in enumerate(parts):
    nc = np.bincount(a).astype(np.float64); N = nc.sum()
    mu = (A[f"s1_{i}"] / nc[:, None]).T.astype(np.float64); sig = np.sqrt(np.maximum((A[f"s2_{i}"] / nc[:, None]).T - mu ** 2, 0))
    for nm, (ids, sc, selfr, sl, psi) in sets.items():
        for key, p in (("mu", 0.0), ("mupsi", psi)):
            Y = mu[sl] + p * sig[sl]
            for h, hs in (("A", slice(0, 2500)), ("B", slice(2500, 5000))):
                ev = evaluate(None, nc, a, None, ids[hs], sc[hs], Ypre=Y[hs])
                Rt, _ = rate(ev)
                res.setdefault((nm, key, h), []).append((np.quantile(Rt, 0.05), N * np.quantile(ev["U"], 0.95), np.log(ev["U"]).mean(),
                                                         np.quantile(Rt, 0.1), Rt.mean()))
    log("seed", i)
print("build set,key,functional,split-half Spearman of the functional across the ten seeds,Spearman of half A with test rows 0.95 (+ is right),half B")
for nm, kind in (("trainrows", "image"), ("traintext", "text")):
    for key in ("mu", "mupsi"):
        y = g(f"test_{kind}_{key}_rows95")
        a_ = np.array(res[(nm, key, "A")]); b_ = np.array(res[(nm, key, "B")])
        for j, (fn, sgn) in enumerate((("Xi_0.95", -1), ("N*M_0.95", 1), ("E ln U", 1), ("Xi_0.9", -1), ("mean rate", -1))):
            print(f"{nm},{key},{fn},{spearmanr(a_[:, j], b_[:, j])[0]:+.2f},{spearmanr(sgn * a_[:, j], y)[0]:+.2f},{spearmanr(sgn * b_[:, j], y)[0]:+.2f}")
print("theta (queries' metric, build queries) against the two halves of the test queries' rows at 0.95 (+ is right):")
for kind, nm in (("image", "trainrows"), ("text", "traintext")):
    for key in ("mu", "mupsi"):
        th = -g(f"theta_{nm}")
        print(f"  {kind} {key}: half 1 {spearmanr(th, g(f'test_{kind}_{key}_rows95_h1'))[0]:+.2f}, half 2 {spearmanr(th, g(f'test_{kind}_{key}_rows95_h2'))[0]:+.2f}; "
              f"E ln U (build): half 1 {spearmanr(g(f'{nm}_{key}_ElnU'), g(f'test_{kind}_{key}_rows95_h1'))[0]:+.2f}, half 2 {spearmanr(g(f'{nm}_{key}_ElnU'), g(f'test_{kind}_{key}_rows95_h2'))[0]:+.2f}")
