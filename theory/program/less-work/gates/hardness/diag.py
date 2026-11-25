# Diagnostic: how good must a pre-read prediction of the LP oracle's allocation be to beat the static one-price cut?
# A synthetic predictor y_hat = y + noise (y = log(1 + LP allocation at recall r), noise normal and independent of y,
# scaled so that R^2 = 1 - var(noise)/var(y) takes given values) is used as a predict-then-read stop on the test
# queries; rows at equal mean recall (dial interpolated on test). Also: how many of the LP oracle's clusters the
# query has already read when the after-j features become available. [measured; test queries; 2,000 rows a cluster]
#   python3 diag.py <name> <kind> <seed>  -> out/diag_<name>_<kind>_s<seed>.csv
import csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run as R  # noqa: E402

name, kind, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
S, nc = R.load(name, seed)
K = len(nc); J = min(K, R.JCAP)
te, tr = S[f"test_{kind}"], S[f"train_{kind}"]
for s_ in (te, tr):
    s_["sgu"] = s_["sg"]
psi = R.choose_psi(tr["mu"], tr["sg"], tr["Nc"], nc)
st = R.build(te, nc, psi, J, te["sg"])
out = []
sgrid = np.exp(np.linspace(np.log(0.03), np.log(40), 300))
rng = np.random.default_rng(0)
fx = np.arange(1, J + 1)[:, None].repeat(len(te["mu"]), 1)
fxr = R.eval_prefix(fx, st)
for r in R.RECALLS:
    a, x, c = R.lp_alloc(st["found"], st["cumrows"], r)
    y = np.log1p(a)
    for r2 in (0.0, 0.25, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0):
        res = []
        for rep in range(3 if r2 < 1 else 1):
            yh = y + rng.normal(0, np.sqrt(max(1 - r2, 0) * y.var()), len(y))
            js = np.clip(np.ceil(sgrid[:, None] * np.maximum(np.expm1(yh), 0.5)[None, :]), 1, J).astype(np.int64)
            res.append(R.eval_prefix(js, st)[r]["rows"])
        out.append(dict(dataset=name, kind=kind, seed=seed, recall=r, r2=r2, rows=float(np.nanmean(res)),
                        fixed=fxr[r]["rows"], lp=x, lp_mean_alloc=float(a.mean()),
                        share_alloc_le1=float((a <= 1).mean()), share_alloc_le2=float((a <= 2).mean()),
                        share_alloc_le4=float((a <= 4).mean())))
        print(out[-1], flush=True)
with open(f"{HERE}/out/diag_{name}_{kind}_s{seed}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
