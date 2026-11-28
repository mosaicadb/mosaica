# Export, for every test and training query of a dataset, every cluster's statistics as the library's readers see
# them on a filt1 index: mu_c and sigma_c(q) (`Index.centre_stats`: the int8 centres, 16 stored directions and the
# rest) and the cheap spread rad_c s (`Index.stream_spreads`: what the one-price stop ranks its first clusters by and
# screens the rest with), all on the scores' scale; n_c and every entity's cluster.
#   python3 export_f.py <name>  ->  WORK/<name>/stats_<kind>.npz (MU, SD, RS for test and train, nc, ecl)
import os, sys
import numpy as np
from common_f import WORK, IDX, INDEX, log, query_sets, pad

import pyliminal

name = sys.argv[1]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
dim, K = ix.dim, ix.clusters
ecl = np.asarray(ix.entity_clusters(), np.int32)
log("index", INDEX[name], "K", K, "dim", dim, "rows", ix.n)
assert (ecl >= 0).all()
for kind, d in query_sets(name).items():
    out = {}
    for role in ("test", "train"):
        Q = pad(d[role][0], dim)
        MU = np.empty((len(Q), K)); SD = np.empty((len(Q), K)); RS = np.empty((len(Q), K))
        for i, q in enumerate(Q):
            mu, sg, nc = ix.centre_stats(q)
            MU[i], SD[i] = mu, sg
            RS[i] = ix.stream_spreads(q)
        out.update({f"MU_{role}": MU, f"SD_{role}": SD, f"RS_{role}": RS})
        log(kind, role, len(Q))
    nc = np.asarray(nc, np.int64)
    assert (np.bincount(ecl, minlength=K) == nc).all()
    np.savez(f"{WORK}/{name}/stats_{kind}.npz", nc=nc, ecl=ecl, train_src=d["train_src"], **out)
    log("written", kind)
