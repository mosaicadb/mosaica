import sys
import numpy as np
sys.path.insert(0, "/home/user/liminal/.claude/worktrees/agent-a29eb29cfc6a8134e/theory/program/less-work/impl/item4-onestop")
from common4 import *

for name, iname, g in [("glove", "item4-glove-pcby-n-s0", 3.4), ("yahoo", "item4-yahoo-pcby-n-s0", 3.4), ("laion", "item4-laion-pcby-n-s0", 3.0)]:
    E = f"{IDX}/{iname}/encoded"
    rad = np.fromfile(f"{E}/order_rad.bin", np.float64); K = len(rad)
    lam = np.fromfile(f"{E}/order_lam.bin", np.float32).reshape(K, -1).astype(float)
    n0 = {"glove": 100, "yahoo": 384, "laion": 512}[name]
    rest = np.maximum(rad ** 2 - lam.sum(1), 0) / (n0 - 16)
    top = np.maximum(lam[:, 0], rest); low = np.minimum(lam.min(1), rest)
    D = np.load(f"{WORK}/{name}/{iname}/stats.npz"); names = [str(x) for x in D["names"]]; nc = D["nc"].astype(float)
    for kind in (["image", "text"] if name == "laion" else ["item"]):
        m = D["sid"] == names.index(f"test_{kind}"); MU, SD = D["MU_L"][m], D["SD_L"][m]
        hi = np.sqrt(top)[None]; lo = np.sqrt(low)[None]
        t = tau_bisect(MU, SD, nc, 16)[:, None]
        r = SD / hi
        print(name, kind, "K", K, "sig/hi med %.2f p10 %.2f" % (np.median(r), np.percentile(r, 10)), "sig/lo med %.2f" % np.median(SD / lo),
              "win6 exact %.0f" % ((MU + 6 * SD >= t).sum(1).mean()), "win6 hi %.0f" % ((MU + 6 * hi >= t).sum(1).mean()),
              "cut in %.1f" % ((MU + g * SD >= t).sum(1).mean()),
              "ambig %.1f" % (((MU + g * hi >= t) & (MU + g * lo < t)).sum(1).mean()),
              "mu+g*hi>=t %.1f" % ((MU + g * hi >= t).sum(1).mean()))
