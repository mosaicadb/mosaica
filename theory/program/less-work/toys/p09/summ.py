# Summaries of ev_*.npz files (run_arr.py): rows, the tautological functional N*M_r, the variance share, and the
# candidate structural functionals of proposal 09.   python3 summ.py <name> <pattern substrings...>
import glob, sys
import numpy as np
from p09lib import *


def summarise(f):
    E = np.load(f); N = float(E["rows_curve"][-1]); a = E["a"].astype(np.float64); s = E["s"].astype(np.float64)
    U = E["U"].astype(np.float64); ok = np.isfinite(a)
    ybar = E["ybar"][:, None]; ysd = E["ysd"][:, None]
    Z = (a - ybar) / ysd
    ret = (a - ybar) / (s - ybar)                                  # retention of the answer's centred score
    R, bstar = rate(E)
    c = ce(E)
    lnU = np.log(U)
    d = dict(K=int(E["K"]), theta=float(E["theta"].mean()),
             rows90=rows_at(E, 0.9), rows95=rows_at(E, 0.95),
             NM90=N * np.quantile(U, 0.9), NM95=N * np.quantile(U, 0.95),
             ElnU=lnU.mean(), mZ=Z[ok].mean(), sZ=Z[ok].std(), ret=ret[ok].mean(), ret_q10=np.quantile(ret[ok], 0.1),
             zN=((s - ybar) / ysd).mean(), ysd=float(E["ysd"].mean()),
             rate_mean=R[ok].mean(), rate_q10=np.quantile(np.where(ok, R, 0), 0.1), rate_q05=np.quantile(np.where(ok, R, 0), 0.05),
             ce_min=c.min(), beta_ce=BETAS[c.argmin()], bstar=np.median(bstar),
             slack=(-lnU - R)[ok].mean())
    return d


if __name__ == "__main__":
    name = sys.argv[1]
    fs = sorted(glob.glob(f"{W9}/{name}/ev_*.npz"))
    for sub in sys.argv[2:]:
        fs = [f for f in fs if sub in f]
    keys = None
    for f in fs:
        d = summarise(f)
        if keys is None:
            keys = list(d); print("file," + ",".join(keys))
        print(f.split("/ev_")[1][:-4] + "," + ",".join(f"{d[k]:.4g}" for k in keys))
