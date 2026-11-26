import sys
import numpy as np
sys.path.insert(0, "/home/user/liminal/.claude/worktrees/agent-a29eb29cfc6a8134e/theory/program/less-work/impl/item4-onestop")
from common4 import *

for name, iname in [("glove", "item4-glove-pcby-n-s0"), ("yahoo", "item4-yahoo-pcby-n-s0"), ("laion", "item4-laion-pcby-n-s0")]:
    E = f"{IDX}/{iname}/encoded"
    rad = np.fromfile(f"{E}/order_rad.bin", np.float64); K = len(rad)
    D = np.load(f"{WORK}/{name}/{iname}/stats.npz"); names = [str(x) for x in D["names"]]; nc = D["nc"].astype(float)
    ecl = D["ecl"].astype(np.int64)
    X = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r")
    # pooled within-cluster covariance from a 200k sample of rows, centred on their cluster means
    rng = np.random.default_rng(0); idx = np.sort(rng.choice(len(X), 200000, replace=False))
    Xs = np.asarray(X[idx], np.float64)
    means = np.zeros((K, Xs.shape[1])); np.add.at(means, ecl[idx], Xs); cnt = np.bincount(ecl[idx], minlength=K)
    means /= np.maximum(cnt, 1)[:, None]
    R = Xs - means[ecl[idx]]
    C = R.T @ R / len(R); trC = np.trace(C)
    for kind in (["image", "text"] if name == "laion" else ["item"]):
        m = D["sid"] == names.index(f"test_{kind}"); MU, SD = D["MU_L"][m], D["SD_L"][m]
        Q = np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float64)
        s = np.sqrt(np.einsum("ij,jk,ik->i", Q, C, Q) / trC)
        P = rad[None] * s[:, None]
        t = tau_bisect(MU, SD, nc, 16)[:, None]
        top = np.zeros(MU.shape, bool); np.put_along_axis(top, np.argsort(-(MU + 3 * SD), 1)[:, :30], True, 1)
        r = np.log(SD / P)
        rr = r - r.mean(1, keepdims=True)
        print(name, kind, "log(sig/proxy): mean %.3f sd within query %.3f top30 sd %.3f" % (r.mean(), rr.std(), rr[top].std()))
        np.save(f"{WORK}/{name}/{iname}/proxy_{kind}.npy", P)
