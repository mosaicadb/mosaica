# Training queries made of corpus rows, for query sets whose source has no separate training queries (yahoo item,
# LAION image): 1,000 corpus rows drawn with a fixed seed, each with its exact top 10 by f32 inner product over the
# corpus, itself excluded (faiss IndexFlatIP, as gates/prep.py). The cluster-law gate used gate A's sample of 1,000
# corpus rows the same way (also excluding each from its own cluster's statistics; here the row stays in its cluster's
# mu and sigma, a small optimism on the training side only).
#   python3 train_sample.py <name>   ->  WORK/<name>/train_corpus.npz (rows, Q, T)
import os, sys
import numpy as np
import faiss
from common4 import PREP, WORK, log

name = sys.argv[1]
X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
rng = np.random.default_rng(20261125)
rows = np.sort(rng.choice(len(X), 1000, replace=False))
Q = np.asarray(X[rows], dtype=np.float32)
faiss.omp_set_num_threads(int(os.environ.get("THREADS", "3")))
ix = faiss.IndexFlatIP(X.shape[1])
B = 200_000
S_all, I_all = [], []
for b in range(0, len(X), B):
    ix.reset(); ix.add(np.asarray(X[b:b + B], dtype=np.float32))
    S, I = ix.search(Q, 11)
    S_all.append(S); I_all.append(I + b)
    log("block", b)
S = np.concatenate(S_all, 1); I = np.concatenate(I_all, 1)
S[I == rows[:, None]] = -np.inf                     # itself excluded
o = np.argsort(-S, 1, kind="stable")[:, :10]
T = np.take_along_axis(I, o, 1)
os.makedirs(f"{WORK}/{name}", exist_ok=True)
np.savez(f"{WORK}/{name}/train_corpus.npz", rows=rows, Q=Q, T=T.astype(np.int64))
log("written", T.shape)
