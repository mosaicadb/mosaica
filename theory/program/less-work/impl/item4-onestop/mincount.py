# How many example queries a calibration needs: the one-price calibration made from N training queries (random draws
# of N from the 2,000 with exact truth), then carried to the 1,000 test queries; delivered mean recall@10 against each
# target, per draw. Run with the 26 Nov follow-ups' build (venv/item4 before the width work: width 2 gamma - 1.3, the
# rule chosen per target, gamma refined by the reader on the N queries); the miss as N falls is a property of the
# refinement on few queries, which the later builds keep.
#   python3 mincount.py <name> <index> <kind> [N ...]  ->  out/mincount_<index>_<kind>.json
import json, os, sys, time
import numpy as np
from common4 import PREP, IDX, HERE, log

import pyliminal

name, iname, kind = sys.argv[1], sys.argv[2], sys.argv[3]
NS = [int(x) for x in sys.argv[4:]] or [50, 100, 200, 500, 1000]
DRAWS = {50: 5, 100: 5, 200: 5, 500: 3, 1000: 2}
ix = pyliminal.Index(f"{IDX}/{iname}", rebuild=False)
pyliminal.set_opts(2)
dim = ix.dim


def pad(Q):
    o = np.zeros((len(Q), dim), np.float32); o[:, :Q.shape[1]] = Q
    return o


Qt = pad(np.load(f"{PREP}/{name}/qtrain_{kind}.npy")[:2000].astype(np.float32))
Tt = np.load(f"{PREP}/{name}/truth_qtrain_{kind}.npz")["ids"][:2000, :10].astype(np.int64)
Qe = pad(np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float32))
Te = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["ids"][:, :10]
OP0 = dict(ix.one_price)
rng = np.random.default_rng(20261127)
out = []
for n in NS:
    for d in range(DRAWS.get(n, 2)):
        sel = np.sort(rng.choice(len(Qt), n, replace=False))
        t0 = time.time()
        cal = ix.calibrate_one_price(Qt[sel], truth=Tt[sel], save=False)
        row = dict(n=n, draw=d, cal_s=round(time.time() - t0, 1), targets=[])
        for (r, g, kap, rows), (m, f, sig, us) in zip(cal["targets"], cal["rules"]):
            ix.set_one_price(**{**OP0, "kappa": kap, "m": m, "f": f})
            rec = np.mean([len(np.intersect1d(ix.knn_approx(q, 10, g), t)) / 10 for q, t in zip(Qe, Te)])
            row["targets"].append(dict(target=r, gamma=g, kappa=kap, m=m, f=f, delivered=float(rec), miss=float(rec - r)))
        ix.set_one_price(**OP0)
        out.append(row)
        log(kind, n, d, [(t["target"], round(t["delivered"], 4)) for t in row["targets"]], f"{row['cal_s']}s")
pyliminal.set_opts(0)
os.makedirs(f"{HERE}/out", exist_ok=True)
json.dump(out, open(f"{HERE}/out/mincount_{iname}_{kind}.json", "w"), indent=1)
for n in NS:
    rs = [x for x in out if x["n"] == n]
    for i, tg in enumerate((0.9, 0.95, 0.99)):
        m = [x["targets"][i]["miss"] for x in rs]
        log(kind, f"N {n} target {tg}: miss mean {np.mean(m):+.4f}, worst {min(m):+.4f} over {len(m)} draws")
