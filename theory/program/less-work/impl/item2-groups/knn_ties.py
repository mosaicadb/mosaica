# Why exact k-NN lists differ between two group counts while threshold sets agree: compare the k = 10 lists as ordered
# lists, as sets, and as sets once rows tied at the 10th score are allowed to swap (scores recomputed in f32 from the
# f16 vectors the index stores, i.e. the prepared corpus rounded to f16).
# usage: python3 knn_ties.py INDEX_A INDEX_B [nq]   (run with this item's pyliminal: /home/user/liminal-data/venv/item2)
import sys
import numpy as np
import pyliminal

IDX = "/home/user/liminal-data/idx/"
a, b = (pyliminal.Index(IDX + x, core=None, rebuild=False) for x in sys.argv[1:3])
nq = int(sys.argv[3]) if len(sys.argv) > 3 else 200
X = np.load("/home/user/liminal-data/prep/glove/corpus.npy", mmap_mode="r")
Q = np.load("/home/user/liminal-data/prep/glove/q_item.npy")[:nq].astype(np.float32)
same_list = same_set = tie_only = other = 0
qp = np.zeros((len(Q), a.dim), np.float32)
qp[:, :Q.shape[1]] = Q
for i, q in enumerate(Q):
    ia, ib = np.asarray(a.knn(qp[i], 10)), np.asarray(b.knn(qp[i], 10))
    if list(ia) == list(ib):
        same_list += 1
        continue
    if set(ia) == set(ib):
        same_set += 1
        continue
    ids = np.union1d(ia, ib)
    s = {int(j): float(np.asarray(X[j], np.float16).astype(np.float32) @ q.astype(np.float16).astype(np.float32)) for j in ids}
    kth = min(min(s[int(j)] for j in ia), min(s[int(j)] for j in ib))
    diff = set(ia.tolist()) ^ set(ib.tolist())
    if all(abs(s[j] - kth) <= 1e-3 * max(1.0, abs(kth)) for j in diff):
        tie_only += 1
    else:
        other += 1
        if other <= 3:
            print("query", i, "A", [(int(j), round(s[int(j)], 5)) for j in ia], "B", [(int(j), round(s[int(j)], 5)) for j in ib])
print(f"{nq} queries: same list {same_list}, same set in another order {same_set}, "
      f"differ only in rows tied (within 1e-3) at the 10th score {tie_only}, otherwise {other}")
