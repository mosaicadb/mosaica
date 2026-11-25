# The prediction tests P-a (shared codebook against free cells) and P-b (flat against nested) of PREREG.md:
# measured ratio of test rows against the ratio predicted from BUILD pairs by exp(delta Xi_r) and by N*M_r, and the
# variance share.   python3 anomalies.py   (reads the ev_*.npz of run_arr.py)
import os, glob
import numpy as np
from p09lib import *
from summ import summarise

CASES = [("yahoo", 0, 125, "test_item", "trainrows"), ("yahoo", 0, 31, "test_item", "trainrows"),
         ("laion", 0, 31, "test_image", "trainrows"), ("laion", 0, 31, "test_text", "traintext"),
         ("laion", 0, 125, "test_image", "trainrows"), ("laion", 0, 125, "test_text", "traintext")]
PAIRS = [("add", "nest"), ("nest", "flat"), ("add", "flat")]
print("dataset,size,test set,keys,worse/better,theta worse,theta better,ret worse,ret better,"
      "rows ratio 0.9,pred Xi 0.9,pred NM 0.9,rows ratio 0.95,pred Xi 0.95,pred NM 0.95,pred/meas Xi 0.9,pred/meas Xi 0.95")
for name, seed, size, tq, bq in CASES:
    arrs = {}
    for f in glob.glob(f"{W9}/{name}/ev_*_pc{size}_s{seed}_{tq}_exact.npz"):
        arrs[os.path.basename(f).split("_")[1]] = 1
    for mode in ("exact", "lo"):
        S = {}
        for a in arrs:
            ft = f"{W9}/{name}/ev_{a}_pc{size}_s{seed}_{tq}_{mode}.npz"; fb = f"{W9}/{name}/ev_{a}_pc{size}_s{seed}_{bq}_{mode}.npz"
            if os.path.exists(ft) and os.path.exists(fb):
                S[a] = (summarise(ft), summarise(fb))
        for w, b in PAIRS:
            wa = [a for a in S if a.startswith(w)]; ba = [a for a in S if a.startswith(b)]
            if not wa or not ba:
                continue
            (tw, bw), (tb, bb) = S[wa[0]], S[ba[0]]
            m90 = tw["rows90"] / tb["rows90"]; m95 = tw["rows95"] / tb["rows95"]
            x90 = np.exp(bb["rate_q10"] - bw["rate_q10"]); x95 = np.exp(bb["rate_q05"] - bw["rate_q05"])
            print(f"{name},{size},{tq},{mode},{wa[0]}/{ba[0]},{tw['theta']:.4f},{tb['theta']:.4f},{tw['ret']:.3f},{tb['ret']:.3f},"
                  f"{m90:.2f},{x90:.2f},{bw['NM90'] / bb['NM90']:.2f},{m95:.2f},{x95:.2f},{bw['NM95'] / bb['NM95']:.2f},"
                  f"{x90 / m90:.2f},{x95 / m95:.2f}")
