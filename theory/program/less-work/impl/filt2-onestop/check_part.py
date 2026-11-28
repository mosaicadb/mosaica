# Whether a filt2 index has filt1's partition (every entity in the same cluster) and statistics (mu_c, sigma_c, rad s
# on 20 test queries against filt1's export), so that filt1's work files (stats, truth) serve filt2's replays.
#   python3 check_part.py <name>
import sys
import numpy as np
from common2 import W1, IDX, INDEX, log, query_sets, pad, kinds
import pyliminal

name = sys.argv[1]
ix = pyliminal.Index(f"{IDX}/{INDEX[name]}", rebuild=False)
ecl = np.asarray(ix.entity_clusters(), np.int64)
ok = True
for kind in kinds(name):
    St = np.load(f"{W1}/{name}/stats_{kind}.npz")
    same = (ecl == St["ecl"]).mean()
    Q = pad(query_sets(name)[kind]["test"][0][:20], ix.dim)
    dm = ds = dr = 0.0
    for i, q in enumerate(Q):
        mu, sg, _ = ix.centre_stats(q)
        rs = ix.stream_spreads(q)
        dm = max(dm, np.abs(mu - St["MU_test"][i]).max()); ds = max(ds, np.abs(sg - St["SD_test"][i]).max())
        dr = max(dr, np.abs(rs - St["RS_test"][i]).max())
    log(name, kind, "same cluster", same, "max |d mu|", dm, "|d sigma|", ds, "|d rad s|", dr)
    ok &= same == 1.0 and dm < 1e-9 and ds < 1e-9 and dr < 1e-9
assert ok, "partition or statistics differ from filt1's"
log("ok")
