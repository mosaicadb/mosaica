# Per-pair quantities of proposal 09 for the cell arrangements of the small-cells gate.
#   python3 run_arr.py <name> <seed> <size> <arrs>      arrs: comma list of nest, flat, add<G>, parent
#   -> W9/<name>/ev_<arr>_pc<size>_s<seed>_<queryset>_<exact|lo>.npz and a line per run in W9/<name>/runs.csv
# Query sets: the test queries of each kind; "trainrows": 5,000 corpus rows as queries (gate A's sample_nn.npz), each
# removed from its own cell and from its own answers; LAION also "traintext": the first 5,000 training captions.
# IDEALISED READER (see p09lib.py).
import os, sys, json
import numpy as np
from p09lib import *

name, seed, size = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
arrs = sys.argv[4].split(",")
os.makedirs(f"{W9}/{name}", exist_ok=True)
meta = json.load(open(f"{PREP}/{name}/meta.json"))
a1 = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
assigns = {"parent": a1}
pm = f"{W9}/{name}/parent_means_s{seed}.npz"
if not os.path.exists(pm):
    r = cell_means(name, {"parent": a1})
    np.savez(pm, M=r["parent"][0], nc=r["parent"][1], xbar=r["xbar"], T=r["T"])
PM = np.load(pm); Mp = PM["M"]; xbar = PM["xbar"]; T = PM["T"]
for arr in arrs:
    if arr == "nest":
        assigns[arr] = np.load(f"{SC}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
    elif arr == "flat":
        assigns[arr] = np.load(f"{SC}/{name}/flat_pc{size}_s{seed}.npz")["assign"]
    elif arr.startswith("add"):
        f = f"{W9}/{name}/assign_{arr}_pc{size}_s{seed}.npy"
        if not os.path.exists(f):
            a, par, _ = build_add(name, seed, size, int(arr[3:]), Mp)
            np.save(f, a)
        assigns[arr] = np.load(f)
    log("arrangement", arr, "cells", int(assigns[arr].max()) + 1)
if "parent" not in arrs:
    del assigns["parent"]
means = cell_means(name, assigns)
log("means done")

qsets = {}
for kind in meta["kinds"]:
    t = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")
    qsets[f"test_{kind}"] = (np.load(f"{PREP}/{name}/q_{kind}.npy"), t["ids"], t["scores"], None)
sn = np.load(f"{GA}/{name}/sample_nn.npz")
qsets["trainrows"] = (corpus_rows(name, sn["rows"]), sn["nn"], sn["sc"], sn["rows"])
if name == "laion":
    t = np.load(f"{PREP}/{name}/truth_qtrain_text.npz")
    qsets["traintext"] = (np.load(f"{PREP}/{name}/qtrain_text.npy")[:5000], t["ids"][:5000], t["scores"][:5000], None)
only = os.environ.get("P09_QSETS")
if only:
    qsets = {k: v for k, v in qsets.items() if k in only.split(",")}

for arr in assigns:
    M, nc = means[arr]
    for qs, (Q, ids, sc, selfr) in qsets.items():
        th = theta(M, nc, Q, T, xbar)[0]
        for lo in (False, True):
            ev = evaluate(M, nc, assigns[arr], Q, ids, sc, self_rows=selfr, leaveout=lo)
            tag = f"{W9}/{name}/ev_{arr}_pc{size}_s{seed}_{qs}_{'lo' if lo else 'exact'}.npz"
            np.savez(tag, theta=th, K=len(nc), **{k: v.astype(np.float32) if v.ndim == 2 and k != "Lam" else v
                                                   for k, v in ev.items()})
            log(arr, qs, "lo" if lo else "exact", "K", len(nc), "theta", round(float(th.mean()), 4),
                "rows@0.9", round(rows_at(ev, 0.9)), "rows@0.95", round(rows_at(ev, 0.95)),
                "N*M_0.9", round(nc.sum() * np.quantile(ev["U"], 0.9)))
