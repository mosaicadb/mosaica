# Prepare the study's data (common.py's layout).
# usage: python3 -I prep.py laion RAW_DIR      (RAW_DIR: img_emb_0..10.npy, text_emb_0.npy from LAION's release)
#        python3 -I prep.py glove HDF5
#
# laion: the scale-size suite's population (bench/datasets.py laion-p10-*, bench/prep_scale.py): parts 0-9's images,
# normalised in f32 and stored f16, with the nested sizes 0.48M in 0.96M in 1.93M in 4.82M in 9.65M chosen exactly as
# prep_scale.py chooses them (permutation seeded SEED + part, the first round(f n_i) rows). Queries: 500 text rows of
# text_emb_0 and 500 image rows of part 10 (outside the population), from the same permutations as prep_scale.py, so the
# suite's 100 + 100 are among them; the learn samples (query-sample anchors) are the next 50,000 rows of each
# permutation, disjoint from these queries (they overlap the suite's learn sample, which no result here depends on).
#
# glove: glove-100-angular's 1,183,514 train rows (normalised, f16) and its 10,000 test rows: the first 500 are the
# queries, the last 5,000 the learn sample (in distribution: one kind, "words"). Low-dimensional (100): a test of the
# pipeline and a contrast, not evidence on its own.
# arxiv: VIBE's arxiv-nomic-768-normalized (in distribution, 768 dimensions): its 1,000 test rows are the queries, and
# 20,000 random train rows (seed 7) are held out of the corpus as the learn sample (one kind, "text").
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

SEED = 20261117  # bench/prep_scale.py
FRACTIONS = [("laion-p10-500k", 0.05), ("laion-p10-1m", 0.1), ("laion-p10-2m", 0.2), ("laion-p10-5m", 0.5),
             ("laion-p10-10m", 1.0)]
NQ, NL = 500, 50_000


def laion(raw):
    out = C.ds_dir("laion")
    os.makedirs(out, exist_ok=True)
    T = np.load(os.path.join(raw, "text_emb_0.npy"), mmap_mode="r")
    pick = np.random.default_rng(SEED).permutation(T.shape[0])
    Qt, Lt = C.unit(T[np.sort(pick[:NQ])]), C.unit(T[np.sort(pick[NQ:NQ + NL])])
    I = np.load(os.path.join(raw, "img_emb_10.npy"), mmap_mode="r")
    pick = np.random.default_rng(SEED + 1).permutation(I.shape[0])
    Qi, Li = C.unit(I[np.sort(pick[:NQ])]), C.unit(I[np.sort(pick[NQ:NQ + NL])])
    np.save(os.path.join(out, "queries.npy"), np.concatenate([Qt, Qi]))
    json.dump(["text"] * NQ + ["image"] * NQ, open(os.path.join(out, "query_kinds.json"), "w"))
    np.save(os.path.join(out, "learn_text.npy"), Lt.astype(np.float32))
    np.save(os.path.join(out, "learn_image.npy"), Li.astype(np.float32))
    parts = [np.load(os.path.join(raw, f"img_emb_{i}.npy"), mmap_mode="r") for i in range(10)]
    counts = [p.shape[0] for p in parts]
    d = parts[0].shape[1]
    N = sum(counts)
    X = np.lib.format.open_memmap(os.path.join(out, "corpus16.npy.part"), mode="w+", dtype=np.float16, shape=(N, d))
    level = np.empty(N, np.uint8)
    o = 0
    for i, P in enumerate(parts):
        perm = np.random.default_rng(SEED + i).permutation(counts[i])
        rank = np.empty(counts[i], np.int64)
        rank[perm] = np.arange(counts[i])
        takes = np.array([int(round(f * counts[i])) for _, f in FRACTIONS])
        # the smallest size whose take exceeds the row's rank
        level[o:o + counts[i]] = np.searchsorted(takes, rank, side="right")
        for b in range(0, counts[i], C.CHUNK):
            A = np.asarray(P[b:b + C.CHUNK], dtype=np.float32)
            A /= np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-12)
            X[o + b:o + b + len(A)] = A.astype(np.float16)
        o += counts[i]
        print(f"part {i}: {counts[i]} rows", flush=True)
    X.flush()
    del X
    os.replace(os.path.join(out, "corpus16.npy.part"), os.path.join(out, "corpus16.npy"))
    np.save(os.path.join(out, "level.npy"), level)
    C.save_json(os.path.join(out, "sizes.json"),
                [dict(name=nm, N=int((level <= j).sum())) for j, (nm, _) in enumerate(FRACTIONS)])
    print(json.load(open(os.path.join(out, "sizes.json"))))


def glove(path):
    import h5py
    out = C.ds_dir("glove")
    os.makedirs(out, exist_ok=True)
    with h5py.File(path, "r") as f:
        tr, te = np.asarray(f["train"]), np.asarray(f["test"])
    np.save(os.path.join(out, "corpus16.npy"), C.unit(tr).astype(np.float16))
    np.save(os.path.join(out, "queries.npy"), C.unit(te[:NQ]))
    json.dump(["words"] * NQ, open(os.path.join(out, "query_kinds.json"), "w"))
    np.save(os.path.join(out, "learn_words.npy"), C.unit(te[-5000:]).astype(np.float32))
    C.save_json(os.path.join(out, "sizes.json"), [dict(name="glove-100", N=len(tr))])


def arxiv(path):
    import h5py
    out = C.ds_dir("arxiv")
    os.makedirs(out, exist_ok=True)
    with h5py.File(path, "r") as f:
        tr, te = f["train"], np.asarray(f["test"])
        held = np.zeros(tr.shape[0], bool)
        held[np.random.default_rng(7).choice(tr.shape[0], 20_000, replace=False)] = True
        keep = np.flatnonzero(~held)
        X = np.lib.format.open_memmap(os.path.join(out, "corpus16.npy"), mode="w+", dtype=np.float16,
                                      shape=(len(keep), tr.shape[1]))
        for b in range(0, tr.shape[0], C.CHUNK):  # in blocks: the f64 copy of the whole set would not fit
            A = np.asarray(tr[b:b + C.CHUNK])
            k = ~held[b:b + C.CHUNK]
            o = int((~held[:b]).sum())
            X[o:o + k.sum()] = C.unit(A[k]).astype(np.float16)
        X.flush()
        L = C.unit(tr[np.flatnonzero(held)]).astype(np.float32)
    np.save(os.path.join(out, "queries.npy"), C.unit(te))
    json.dump(["text"] * len(te), open(os.path.join(out, "query_kinds.json"), "w"))
    np.save(os.path.join(out, "learn_text.npy"), L)
    C.save_json(os.path.join(out, "sizes.json"), [dict(name="arxiv-nomic-768", N=len(keep))])


if __name__ == "__main__":
    {"laion": laion, "glove": glove, "arxiv": arxiv}[sys.argv[1]](sys.argv[2])
