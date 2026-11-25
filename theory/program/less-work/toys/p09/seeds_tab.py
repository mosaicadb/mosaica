# Table for the ten seeds (seeds.py): the seed effect in the test rows, its split-half reliability, and the rank
# correlation of each build-time functional with the rows.   python3 seeds_tab.py
import csv
import numpy as np
from scipy.stats import spearmanr, pearsonr
from p09lib import *

R = list(csv.DictReader(open(f"{W9}/laion/seeds.csv")))
g = lambda k: np.array([float(r[k]) for r in R])
for kind, build in (("image", "trainrows"), ("text", "traintext")):
    print(f"== LAION {kind} queries; build pairs: {build}")
    for key in ("mu", "mupsi"):
        for rr in ("90", "95"):
            y = g(f"test_{kind}_{key}_rows{rr}")
            h1 = g(f"test_{kind}_{key}_rows{rr}_h1"); h2 = g(f"test_{kind}_{key}_rows{rr}_h2")
            rs = spearmanr(h1, h2)[0]; rp = pearsonr(np.log(h1), np.log(h2))[0]
            sb = 2 * rp / (1 + rp) if rp > -1 else np.nan
            print(f" key {key:5s} recall 0.{rr}: rows mean {y.mean():8.0f} sd {100 * y.std(ddof=1) / y.mean():4.1f}%  best/worst {y.min() / y.max():.2f}; "
                  f"split-half Spearman {rs:+.2f}, Pearson of logs {rp:+.2f}, reliability of the full set (Spearman-Brown) {sb:+.2f}")
            fn = {"Xi (build, same key)": -g(f"{build}_{key}_Xi{rr}"), "N*M_r (build, same key)": g(f"{build}_{key}_NM{rr}"),
                  "E ln U (build, same key)": g(f"{build}_{key}_ElnU"),
                  "theta, queries' metric (build queries)": -g(f"theta_{build}"), "theta, test queries": -g(f"theta_test_{kind}"),
                  "isotropic share (k-means objective)": -g("iso"), "size cv": g("size_cv")}
            for nm, v in fn.items():
                s = spearmanr(v, y)
                print(f"      {nm:42s} Spearman with rows (sign set so that + is right) {s[0]:+.2f} (p {s[1]:.2f})")
print("seed,iso,theta_trainrows,theta_traintext," + ",".join(f"test_{k}_{key}_rows95" for k in ("image", "text") for key in ("mu", "mupsi"))
      + ",trainrows_mu_Xi95,trainrows_mu_NM95,traintext_mu_Xi95,traintext_mu_NM95,trainrows_mupsi_psi,traintext_mupsi_psi")
for r in R:
    print(",".join([r["seed"], f"{float(r['iso']):.5f}", f"{float(r['theta_trainrows']):.4f}", f"{float(r['theta_traintext']):.4f}"]
                   + [f"{float(r[f'test_{k}_{key}_rows95']):.0f}" for k in ("image", "text") for key in ("mu", "mupsi")]
                   + [f"{float(r['trainrows_mu_Xi95']):.3f}", f"{float(r['trainrows_mu_NM95']):.0f}", f"{float(r['traintext_mu_Xi95']):.3f}",
                      f"{float(r['traintext_mu_NM95']):.0f}", r["trainrows_mupsi_psi"], r["traintext_mupsi_psi"]]))
