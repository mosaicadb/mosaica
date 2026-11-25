# A larger LAION corpus for the group rule at large N: prep/laion's corpus (part 0 less its 1,000 held-out images)
# followed by whole parts 1 .. P-1 of LAION-400M's img_emb (unit rows), stored as f16 (as the scale suites store it;
# the index stores f16 vectors too). The queries are prep/laion's: the same 1,000 held-out part-0 images (image, in
# distribution) and 1,000 part-0 captions (text, OOD), and the 20,000 training captions for the dual fit. The truth is
# each query's 100 best rows by f32 products of the stored f16 rows (exact, not a sample).
# usage: python3 -I prep_laion_parts.py OUTNAME DLDIR P     (DLDIR holds img_emb_1.npy .. img_emb_{P-1}.npy)
# writes /home/user/liminal-data/prep/OUTNAME/{corpus.npy, q_*.npy, qtrain_text.npy, truth_q_*.npz, meta.json}
import json, os, shutil, sys, time
import numpy as np

PREP = "/home/user/liminal-data/prep"
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def main():
    name, dl, P = sys.argv[1], sys.argv[2], int(sys.argv[3])
    out = f"{PREP}/{name}"
    os.makedirs(out, exist_ok=True)
    base = np.load(f"{PREP}/laion/corpus.npy", mmap_mode="r")
    parts = [np.load(f"{dl}/img_emb_{p}.npy", mmap_mode="r") for p in range(1, P)]
    N = len(base) + sum(len(x) for x in parts)
    n = base.shape[1]
    log(name, "N", N, "n", n)
    cp = f"{out}/corpus.npy"
    if not os.path.exists(cp):
        C = np.lib.format.open_memmap(cp + ".tmp", mode="w+", dtype=np.float16, shape=(N, n))
        o = 0
        for src in [base] + parts:
            for i in range(0, len(src), 200_000):
                a = np.asarray(src[i:i + 200_000], dtype=np.float32)
                nrm = np.linalg.norm(a, axis=1, keepdims=True)
                C[o:o + len(a)] = (a / np.where(nrm == 0, 1, nrm)).astype(np.float16)
                o += len(a)
            log("rows written", o)
        assert o == N
        C.flush()
        del C
        os.rename(cp + ".tmp", cp)
    for f in ("q_image.npy", "q_text.npy", "qtrain_text.npy"):
        shutil.copy(f"{PREP}/laion/{f}", f"{out}/{f}")
    X = np.load(cp, mmap_mode="r")
    Qs = {k: np.load(f"{out}/q_{k}.npy").astype(np.float32) for k in ("image", "text")}
    Q = np.concatenate([Qs["image"], Qs["text"]])
    bestS = np.full((len(Q), 100), -np.inf, np.float32)
    bestI = np.zeros((len(Q), 100), np.int64)
    for i in range(0, N, 100_000):
        S = Q @ np.asarray(X[i:i + 100_000], dtype=np.float32).T
        allS = np.concatenate([bestS, S], 1)
        allI = np.concatenate([bestI, np.arange(i, i + S.shape[1])[None, :].repeat(len(Q), 0)], 1)
        top = np.argpartition(-allS, 99, axis=1)[:, :100]
        bestS = np.take_along_axis(allS, top, 1)
        bestI = np.take_along_axis(allI, top, 1)
        if i % 1_000_000 == 0:
            log("truth rows", i)
    o = np.argsort(-bestS, axis=1)
    bestS, bestI = np.take_along_axis(bestS, o, 1), np.take_along_axis(bestI, o, 1)
    for j, k in enumerate(("image", "text")):
        sl = slice(j * 1000, (j + 1) * 1000)
        np.savez(f"{out}/truth_q_{k}.npz", ids=bestI[sl].astype(np.int32), scores=bestS[sl])
        log(k, "tau_10 mean", float(bestS[sl, 9].mean()))
    m = json.load(open(f"{PREP}/laion/meta.json"))
    json.dump(dict(name=name, N=int(N), n=int(n), kinds=m["kinds"], train=m["train"],
                   source=f"prep/laion corpus (part 0 less 1,000 held-out images) + img_emb parts 1..{P - 1}, unit, f16"),
              open(f"{out}/meta.json", "w"), indent=1)
    log("done")


if __name__ == "__main__":
    main()
