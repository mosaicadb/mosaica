"""Training query sets for the build-time width correction, as prep directories study_layered_dump reads (queries.npy):
- DS-data: 400 corpus rows as queries (query_rows.npy their entities, left out of their own clusters by the replay),
  drawn from the rows outside the real queries' 100 nearest neighbours;
- DS-real: 400 held-out real queries: the source's test set less the 100 benchmark queries (iNaturalist, yahoo), or
  LAION's learn sample (its out-of-distribution text queries).
usage: python3 -I train_preps.py HDF5_DIR OUT_DIR   (run with an interpreter that has h5py)
"""
import os
import sys

import numpy as np

H, OUT = sys.argv[1], sys.argv[2]
PREP = (os.path.expanduser("~") + "/code/vexact-data/suite/prep")
NT = 400
for name in ("inaturalist-resnet-2048-cosine", "yahoo-minilm-384-normalized", "laion-clip-512-normalized"):
    rng = np.random.default_rng(20261121)
    pd = f"{PREP}/{name}"
    X = np.load(f"{pd}/corpus32.npy", mmap_mode="r")
    near = np.unique(np.load(f"{pd}/order.npy", mmap_mode="r")[:, :100])
    ok = np.setdiff1d(np.arange(X.shape[0]), near)
    rows = np.sort(rng.choice(ok, NT, replace=False))
    os.makedirs(f"{OUT}/{name}-data", exist_ok=True)
    np.save(f"{OUT}/{name}-data/queries.npy", np.asarray(X[rows], np.float64))
    np.save(f"{OUT}/{name}-data/query_rows.npy", rows)
    if name.startswith("laion"):
        L = np.load(f"{pd}/learn.npy", mmap_mode="r")
        Q = np.asarray(L[np.sort(rng.choice(L.shape[0], NT, replace=False))], np.float64)
        src = f"learn.npy ({L.shape[0]} rows)"
    else:
        import h5py
        with h5py.File(f"{H}/{name}.hdf5", "r") as f:
            T = f["test"][:]
        held = np.setdiff1d(np.arange(len(T)), np.load(f"{pd}/query_ids.npy"))
        Q = np.asarray(T[np.sort(rng.choice(held, NT, replace=False))], np.float64)
        src = f"test set ({len(T)} rows, {len(held)} not benchmark queries)"
    Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    os.makedirs(f"{OUT}/{name}-real", exist_ok=True)
    np.save(f"{OUT}/{name}-real/queries.npy", Q)
    print(f"{name}: {NT} corpus rows of {len(ok)} eligible; {NT} real queries from the {src}")
