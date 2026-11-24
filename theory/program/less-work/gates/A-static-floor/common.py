# Gate A: shared paths and helpers. An idealised static reader, not the library's.
import json, os, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
WORK = "/home/user/liminal-data/work/gateA"
HERE = os.path.dirname(os.path.abspath(__file__))
PCS = [1000, 2000, 4000, 8000]
SEEDS = [0, 1, 2]
K_ANS = 10
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def meta(name):
    return json.load(open(f"{PREP}/{name}/meta.json"))


def corpus_info(name):
    x = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
    return x.shape, x.offset if hasattr(x, "offset") else None


def corpus_chunks(name, chunk=20000):
    """Yield (start, rows) read with plain file reads, so the corpus is never resident as a whole."""
    path = f"{PREP}/{name}/corpus.npy"
    mm = np.load(path, mmap_mode="r")
    N, n = mm.shape
    off = mm.offset
    del mm
    with open(path, "rb") as f:
        for s in range(0, N, chunk):
            e = min(N, s + chunk)
            f.seek(off + 4 * n * s)
            yield s, np.fromfile(f, dtype=np.float32, count=(e - s) * n).reshape(e - s, n)


def rows(name, idx):
    mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
    return np.asarray(mm[np.sort(idx)])


def part_path(name, pc, seed):
    p = f"{PREP}/{name}/part_pc{pc}_s{seed}.npz"
    if os.path.exists(p):
        return p
    return f"{WORK}/{name}/part_pc{pc}_s{seed}.npz"   # extra seeds made by seeds10.py


def query_sets(name):
    """{set: (Q, truth ids (nq, >=10), kind, role)}. role 'test' or 'train'."""
    m = meta(name)
    out = {}
    for kind in m["kinds"]:
        Q = np.load(f"{PREP}/{name}/q_{kind}.npy")
        T = np.load(f"{PREP}/{name}/truth_q_{kind}.npz")["ids"]
        out[f"test_{kind}"] = (Q, T, kind, "test")
    samp = np.load(f"{WORK}/{name}/sample_nn.npz")
    for kind in m["kinds"]:
        p = f"{PREP}/{name}/qtrain_{kind}.npy"
        if os.path.exists(p):
            Q = np.load(p)[:1000]
            T = np.load(f"{PREP}/{name}/truth_qtrain_{kind}.npz")["ids"][:1000]
        else:  # in-distribution kind without a training set: corpus rows used as queries, self excluded
            Q = rows(name, samp["rows"][:1000])
            order = np.argsort(samp["rows"][:1000])  # rows() returns sorted; keep alignment
            Q = Q[np.argsort(order)]
            T = samp["nn"][:1000]
        out[f"train_{kind}"] = (Q.astype(np.float32), T, kind, "train")
    return out
