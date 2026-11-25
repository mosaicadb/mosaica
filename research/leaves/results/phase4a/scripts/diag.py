import os
# diag.py FITDIR LEAVES QFROM QTO PSI...: per psi, the mean of explain_approx's counters over queries QFROM..QTO of
# laion-p10-1m, and the mean recall@10 against the prep's truth. Opens (or encodes) the index in FITDIR.
import json, sys, time
import numpy as np
import vexact_py

fit, leaves, q0, q1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
psis = [float(x) for x in sys.argv[5:]]
prep = (os.path.expanduser("~") + "/code/liminal-leaves-env/data/prep/") + (sys.argv[0] and __import__("os").environ.get("DS", "laion-p10-1m"))
Q = np.load(prep + "/queries.npy").astype(np.float32)
order = np.load(prep + "/order.npy")
ix = vexact_py.Index(fit, core=int(__import__("os").environ.get("CORE", "11")), leaves=leaves)
print("clusters", ix.clusters, "units", ix.units)
keys = ["visited", "direct", "index", "expanded", "spreads", "batched", "touched", "full_reads", "past_det", "clusters_open", "ms"]
for psi in psis:
    acc = {k: [] for k in keys}
    rec = []
    for qi in range(q0, min(q1, len(Q))):
        q = Q[qi]
        d = ix.explain_approx(q, 10, psi)
        d = ix.explain_approx(q, 10, psi)
        for k in keys:
            acc[k].append(d.get(k, 0))
        got = ix.knn_approx(q, 10, psi)
        rec.append(len(set(got.tolist()) & set(order[qi, :10].tolist())) / 10)
    print(f"psi {psi}: recall {np.mean(rec):.3f} " + " ".join(f"{k} {np.mean(v):.1f}" if k != "ms" else f"ms(median) {np.median(v):.4f}" for k, v in acc.items()), flush=True)
