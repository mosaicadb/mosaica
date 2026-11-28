# How often stage 1's tau-hat has no root (the visible rows of the m clusters priced first number at most kappa k, so
# tau = -inf and every cluster holding a visible row is read): share of test queries, per set and k.
#   python3 tau_inf.py  ->  out/tau_inf.json
import json
import numpy as np
from common_f import WORK, HERE, SETS

out = {}
for name, kind in (("glove", "item"), ("laion", "image"), ("laion", "text")):
    St = np.load(f"{WORK}/{name}/stats_{kind}.npz"); Tr = np.load(f"{WORK}/{name}/truth_{kind}.npz")
    R = json.load(open(f"{HERE}/out/replay_{name}_{kind}.json"))["rule"]
    key = St["MU_test"] + 4 * St["RS_test"]
    for f in SETS:
        nv = Tr[f"nvis_{f}"]
        kk = np.where(nv[None, :] > 0, key, -np.inf)
        M = np.argsort(-kk, 1, kind="stable")[:, :R["m"]]
        tot = np.where(np.isfinite(np.take_along_axis(kk, M, 1)), nv[M], 0).sum(1)
        for k in (10, 100):
            out[f"{name} {kind} {f} k{k}"] = float((tot <= R["kappa"] * k).mean())
    print(name, kind, {k.split(' ', 2)[2]: round(v, 3) for k, v in out.items() if k.startswith(f"{name} {kind}")})
json.dump(out, open(f"{HERE}/out/tau_inf.json", "w"), indent=1)
