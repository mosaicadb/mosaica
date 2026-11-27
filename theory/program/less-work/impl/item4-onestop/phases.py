# Where a query's time goes, today's reader against the one-price stop at the same recall (cycle counters,
# `Index.explain_profile`): mean cycles per phase over test queries, and the counts. Run under the timing protocol.
#   python3 phases.py <name> <index> <kind> <psi today> <gamma> [nq]
import sys
import numpy as np
from common4 import PREP, IDX, log

import pyliminal

name, iname, kind, psi, gamma = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
nq = int(sys.argv[6]) if len(sys.argv) > 6 else 300
PH = {"anchor": 0, "cut": 1, "basis": 2, "rot": 3, "clsetup": 4, "tables": 5, "repack": 6, "decode": 7, "bounds": 8,
      "full": 9, "init": 10, "plan": 11, "spread": 12, "runcl": 13, "cluster": 14, "query": 15, "lvsetup": 18,
      "gpost": 19, "rotlate": 24, "order": 25, "choice": 30}
ix = pyliminal.Index(f"{IDX}/{iname}", rebuild=False)
Q = np.load(f"{PREP}/{name}/q_{kind}.npy")[:nq].astype(np.float32)
Qp = np.zeros((len(Q), ix.dim), np.float32); Qp[:, :Q.shape[1]] = Q
for lab, mask, p in [("today", 0, psi), ("oneprice", 2, gamma)] * 2:  # two rounds: the first warms the page cache
    pyliminal.set_opts(mask)
    for q in Qp[:30]:
        ix.knn_approx(q, 10, p)
    cyc = np.zeros(32); acc = {}
    for q in Qp:
        d = ix.explain_profile(q, 10, p)
        c = np.array(d["cyc"], float)
        cyc[:len(c)] += c[:32]
        for k in ("visited", "direct", "index", "spreads", "groups", "cut", "tau_cyc"):
            acc[k] = acc.get(k, 0.0) + float(d[k])
    cyc /= len(Qp)
    tot = cyc[PH["query"]]
    log(lab, f"psi {p}", {k: round(v / len(Qp), 1) for k, v in acc.items()}, f"query {tot / d['hz'] * 1e6:.0f} us")
    log("   ", ", ".join(f"{k} {cyc[i] / tot * 100:.1f}%" for k, i in PH.items() if cyc[i] / tot > 0.005 and k != "query"))
pyliminal.set_opts(0)
