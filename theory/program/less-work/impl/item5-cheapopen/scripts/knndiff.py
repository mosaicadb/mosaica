# The exact k-NN answers that differ between switch off and on (lw.py exact compares ordered lists): id sets, and
# the exact scores of the ids that differ. python -I knndiff.py INDEX DATA KIND [NQ] [K]
import sys

import numpy as np
import pyliminal

path, data, kind = sys.argv[1], sys.argv[2], sys.argv[3]
nq = int(sys.argv[4]) if len(sys.argv) > 4 else 200
k = int(sys.argv[5]) if len(sys.argv) > 5 else 10
# the switch on as the index opens, so it makes the cheap opening's constants; the mask then picks the reader per query
pyliminal.set_opts(4)
ix = pyliminal.Index(path, core=None, rebuild=False)
pyliminal.set_opts(0)
q = np.load(f"/home/user/liminal-data/prep/{data}/q_{kind}.npy").astype(np.float32)[:nq]
qp = np.zeros((len(q), ix.dim), np.float32)
qp[:, :q.shape[1]] = q
corpus = np.load(f"/home/user/liminal-data/prep/{data}/corpus.npy", mmap_mode="r")
for i in range(nq):
    pyliminal.set_opts(0)
    a = ix.knn(qp[i], k)
    pyliminal.set_opts(4)
    b = ix.knn(qp[i], k)
    pyliminal.set_opts(0)
    if list(a) != list(b):
        x = qp[i, :q.shape[1]].astype(np.float16).astype(np.float64)
        x /= 1.0
        def sc(ids):
            return [float(np.dot(np.asarray(corpus[j], np.float64), x) / np.linalg.norm(np.asarray(corpus[j], np.float64))) for j in ids]
        print(f"query {i}: same set {set(a) == set(b)}")
        print("  off", list(a), [f"{s:.9f}" for s in sc(a)])
        print("  on ", list(b), [f"{s:.9f}" for s in sc(b)])
