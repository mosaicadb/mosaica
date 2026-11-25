# Leave-out version of the prize curve (test S3 extended to flat and nested cells at every size, and to recall 0.99):
# for a query, every cell holding a of its true ten gets mu' and sigma' computed without those a rows (exact truth
# scores), so no key carries memory of the answer rows themselves. Rows to recall with mu', mu' + psi sigma' (best psi)
# against the exact keys. IDEALISED READER, not the library's.
#   python3 leaveout.py <name> <seed> -> WORK/<name>/lo_s<seed>.csv
import csv, os, sys
import numpy as np
from common import WORK, PREP, SIZES, RECALLS, PSIS, K_ANS, log, test_sets, curves, at, neighbour_counts

name, seed = sys.argv[1], int(sys.argv[2])
ts = test_sets(name); kinds = list(ts)
out = []
for arr in ("flat", "nest"):
    for size in SIZES:
        f = f"{WORK}/{name}/acc_{arr}_pc{size}_s{seed}.npz"
        if not os.path.exists(f):
            continue
        A = np.load(f); nc = A["nc"]
        if arr == "nest":
            assign = np.load(f"{WORK}/{name}/nest_pc{size}_s{seed}.npz")["sub"]
        else:
            assign = np.load(f"{PREP}/{name}/part_pc{size}_s{seed}.npz" if size >= 1000 else
                             f"{WORK}/{name}/flat_pc{size}_s{seed}.npz")["assign"]
        o = 0
        for kind in kinds:
            Q, T = ts[kind]; nq = len(Q)
            sc = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["scores"][:, :K_ANS].astype(np.float32)
            mu, sig = A["mu"][o:o + nq], A["sig"][o:o + nq]
            o += nq
            Nc = neighbour_counts(assign, T, len(nc))
            L = assign[T[:, :K_ANS]]; qi = np.repeat(np.arange(nq), K_ANS)
            S1 = np.zeros_like(mu); S2 = np.zeros_like(mu)
            np.add.at(S1, (qi, L.ravel()), sc.ravel()); np.add.at(S2, (qi, L.ravel()), (sc ** 2).ravel())
            n_ = nc[None, :].astype(np.float32) - Nc
            safe = n_ > 0
            mu2 = np.where(safe, (nc[None, :] * mu - S1) / np.maximum(n_, 1), -1.0).astype(np.float32)
            m2 = np.where(safe, (nc[None, :] * (sig ** 2 + mu ** 2) - S2) / np.maximum(n_, 1), 0)
            sig2 = np.sqrt(np.maximum(m2 - mu2 ** 2, 0)).astype(np.float32)
            del S1, S2, m2
            for keyname, kmu, ksig in (("exact", mu, sig), ("leaveout", mu2, sig2)):
                cur = {p: curves(kmu + p * ksig, nc, Nc)[:2] for p in PSIS}
                for r in RECALLS:
                    b = min((at(*cur[p], r) + (p,) for p in PSIS), key=lambda x: (np.nan_to_num(x[0], nan=np.inf)))
                    m0 = at(*cur[0], r)
                    out.append(dict(dataset=name, kind=kind, seed=seed, arrangement=arr, size=size, keys=keyname,
                                    recall=r, rows_mu=m0[0], rows_mupsi=b[0], cells_mupsi=b[1], psi=b[2], K=len(nc)))
            log(name, seed, arr, size, kind, [round(x["rows_mupsi"]) for x in out[-6:]])
with open(f"{WORK}/{name}/lo_s{seed}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
