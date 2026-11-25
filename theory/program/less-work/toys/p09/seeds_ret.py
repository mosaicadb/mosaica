# Ten seeds, third look: the answers' mean retention (section 2) on the build pairs, mean key, against the test rows.
#   python3 seeds_ret.py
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
sets = {"trainrows": (sn["nn"], sn["sc"].astype(np.float64), slice(2000, 7000)),
        "traintext": (t["ids"][:5000, :10], t["scores"][:5000, :10].astype(np.float64), slice(7000, 12000))}
for kind in ("image", "text"):
    tt = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    sets[f"test_{kind}"] = (tt["ids"][:, :10], tt["scores"][:, :10].astype(np.float64), slice(0, 1000) if kind == "image" else slice(1000, 2000))
A = np.load(f"{W9}/{name}/seeds_acc.npz")
R = list(csv.DictReader(open(f"{W9}/{name}/seeds.csv"))); g = lambda k: np.array([float(r[k]) for r in R])
out = {k: [] for k in sets}; out2 = {k: [] for k in sets}; out3 = {k: [] for k in sets}
for i, a in enumerate(parts):
    nc = np.bincount(a).astype(np.float64); eta = nc / nc.sum()
    mu = (A[f"s1_{i}"] / nc[:, None]).T.astype(np.float64)
    for nm, (ids, sc, sl) in sets.items():
        Y = mu[sl]; yb = (Y @ eta)[:, None]
        akey = np.take_along_axis(Y, a[ids], 1)
        out[nm].append(((akey - yb).mean() / (sc - yb).mean()))
        out2[nm].append(np.quantile(((akey - yb) / (sc - yb)), 0.1))
        out3[nm].append((akey - yb).mean())
print("answers' retention on the mean key (ratio of means), per seed:")
for nm in sets:
    print(f"  {nm}: " + " ".join(f"{v:.4f}" for v in out[nm]))
print("Spearman with the test rows (+ is right: higher retention, fewer rows), and with theta:")
for kind, nm in (("image", "trainrows"), ("text", "traintext")):
    for src in (nm, f"test_{kind}"):
        r = -np.array(out[src]); r2 = -np.array(out2[src])
        line = f"  {kind}, retention on {src}:"
        for key in ("mu", "mupsi"):
            for rr in ("90", "95"):
                line += f"  {key} 0.{rr}: {spearmanr(r, g(f'test_{kind}_{key}_rows{rr}'))[0]:+.2f} (lower decile {spearmanr(r2, g(f'test_{kind}_{key}_rows{rr}'))[0]:+.2f})"
        line += f";  with theta_{nm}: {spearmanr(np.array(out[src]), g(f'theta_{nm}'))[0]:+.2f}"
        print(line)
