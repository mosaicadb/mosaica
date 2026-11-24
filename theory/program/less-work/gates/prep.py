# Shared preparation for the less-work gating tests. Run once per dataset:
#   python3 prep.py glove|yahoo|laion
# Reads the public files under DL and writes, under OUT/<name>/:
#   corpus.npy            unit rows, f32 (row i is entity i)
#   q_<kind>.npy          1,000 test queries of each kind, unit, f32
#   qtrain_<kind>.npy     a separate sample of queries for fitting (never the test queries), where the source has one
#   truth_<q>.npz         ids and scores of each query's 100 best rows by f32 inner product (faiss IndexFlatIP)
#   part_pc<M>_s<seed>.npz  a partition at M rows a cluster on average: unit centres C and each row's cluster,
#                         by the build's own k-means (crates/liminal/tools/core.py `kmeans`: spherical, 12 iterations,
#                         fitted on a 200,000-row sample, as crates/liminal/tools/fit.py does)
#   nbr.npz               for every row in the 30 best of any test query: its 32 nearest corpus rows other than itself
#   meta.json             sizes and what each query kind is (written before nbr.npz, which is the slow step and comes last)
# Nothing here touches the library's reader; counts made from these files are of an idealised reader.
import json, os, sys, time
import numpy as np, h5py, faiss

DL = "/home/user/liminal-data/dl"
OUT = "/home/user/liminal-data/prep"
PCS = [1000, 2000, 4000, 8000]
SEEDS = [0, 1, 2]
NBR_TOP = int(os.environ.get("NBR_TOP", "30"))  # neighbour lists for rows among this many best of a test query
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def unit(a):
    a = np.asarray(a, dtype=np.float32)
    nrm = np.linalg.norm(a, axis=1, keepdims=True)
    return a / np.where(nrm == 0, 1, nrm), (nrm[:, 0] > 0)


def kmeans(S, K, rng, iters=12):  # crates/liminal/tools/core.py, verbatim
    C = S[rng.choice(len(S), K, replace=False)].copy()
    for _ in range(iters):
        a = np.concatenate([(S[i:i + 50_000] @ C.T).argmax(1) for i in range(0, len(S), 50_000)])
        M = np.zeros_like(C); np.add.at(M, a, S)
        cnt = np.bincount(a, minlength=K); empty = cnt == 0
        M[empty] = S[rng.choice(len(S), int(empty.sum()))]
        C = M / np.linalg.norm(M, axis=1, keepdims=True)
    return C


def load(name):
    """corpus, {kind: test queries}, {kind: training queries}, description of the kinds"""
    if name == "glove":
        h = h5py.File(f"{DL}/glove-100-angular.hdf5", "r")
        X, ok = unit(h["train"][:]); X = X[ok]
        Q, okq = unit(h["test"][:]); Q = Q[okq]
        return X, {"item": Q[:1000]}, {"item": Q[1000:]}, {"item": "ANN-Benchmarks test vectors, held out of the corpus (in-distribution)"}
    if name == "yahoo":
        h = h5py.File(f"{DL}/yahoo-minilm-384-normalized.hdf5", "r")
        X, ok = unit(h["train"][:]); X = X[ok]
        Q, _ = unit(h["test"][:])
        return X, {"item": Q[:1000]}, {}, {"item": "VIBE test vectors, held out of the corpus (in-distribution)"}
    if name == "laion":
        img, _ = unit(np.load(f"{DL}/img_emb_0.npy"))
        txt = np.load(f"{DL}/text_emb_0.npy", mmap_mode="r")
        rng = np.random.default_rng(7)
        perm = rng.permutation(len(img))
        held = np.sort(perm[:1000])            # images held out of the corpus: the in-distribution queries
        tq = np.sort(perm[1000:2000])          # captions used as test text queries (their images stay in the corpus)
        tt = np.sort(perm[2000:22000])         # captions used as training text queries
        keep = np.ones(len(img), bool); keep[held] = False
        Qi = img[held].copy(); X = img[keep]
        Qt, _ = unit(txt[tq]); Qtt, _ = unit(txt[tt])
        return X, {"image": Qi, "text": Qt}, {"text": Qtt}, {
            "image": "1,000 images of LAION-400M part 0 held out of the corpus (in-distribution)",
            "text": "1,000 captions of part 0 (OOD: text against images); each caption's own image is in the corpus"}
    sys.exit("name is glove, yahoo or laion")


def main():
    name = sys.argv[1]
    out = f"{OUT}/{name}"; os.makedirs(out, exist_ok=True)
    faiss.omp_set_num_threads(int(os.environ.get("THREADS", "4")))
    X, Qs, Qtr, kinds = load(name)
    N, n = X.shape
    log(name, "corpus", X.shape)
    if not os.path.exists(f"{out}/corpus.npy"):
        np.save(f"{out}/corpus.npy", X)
    index = faiss.IndexFlatIP(n); index.add(X)
    for tag, group in (("q", Qs), ("qtrain", Qtr)):
        for kind, Q in group.items():
            if os.path.exists(f"{out}/truth_{tag}_{kind}.npz"):   # a resumed run keeps what is already written
                continue
            np.save(f"{out}/{tag}_{kind}.npy", Q)
            S, I = index.search(Q, 100)
            np.savez(f"{out}/truth_{tag}_{kind}.npz", ids=I.astype(np.int32), scores=S)
            log(tag, kind, Q.shape, "tau_10 mean", float(S[:, 9].mean()))
    for pc in PCS:
        for seed in SEEDS:
            rng = np.random.default_rng(1000 * pc + seed)
            K = max(1, round(N / pc))
            sub = X[rng.choice(N, min(N, 200_000), replace=False)]
            C = kmeans(sub, K, rng)
            assign = np.concatenate([(X[i:i + 50_000] @ C.T).argmax(1) for i in range(0, N, 50_000)])
            keep = np.unique(assign)
            remap = -np.ones(K, np.int64); remap[keep] = np.arange(len(keep))
            np.savez(f"{out}/part_pc{pc}_s{seed}.npz", C=C[keep], assign=remap[assign].astype(np.int32))
            cnt = np.bincount(remap[assign])
            log(f"partition pc {pc} seed {seed}: K {len(keep)}, sizes min {cnt.min()} median {int(np.median(cnt))} max {cnt.max()}")
    json.dump(dict(name=name, N=int(N), n=int(n), kinds=kinds, train={k: int(len(v)) for k, v in Qtr.items()},
                   per_cluster=PCS, seeds=SEEDS), open(f"{out}/meta.json", "w"), indent=1)
    # neighbour lists of the rows that are among the 30 best of any test query
    rows = np.unique(np.concatenate([np.load(f"{out}/truth_q_{k}.npz")["ids"][:, :NBR_TOP].ravel() for k in Qs]))
    S, I = index.search(X[rows], 33)
    nb = np.empty((len(rows), 32), np.int32)
    for j, r in enumerate(rows):
        row = I[j][I[j] != r][:32]
        nb[j] = row
    np.savez(f"{out}/nbr.npz", rows=rows.astype(np.int32), nbr=nb)
    log("neighbour lists for", len(rows), "rows")
    log("done")


if __name__ == "__main__":
    main()
