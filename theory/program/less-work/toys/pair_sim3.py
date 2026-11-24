import math, sys, numpy as np
import pair_sim2 as p2
for D, K, rho, N in [(64, 4096, 0.8, 300000), (64, 4096, 0.9, 300000)]:
    X = None
    res, cos2, coss = p2.run.__wrapped__(D, K, rho, N) if hasattr(p2.run, "__wrapped__") else p2.run(D, K, rho, N=N)
    fl = [p2.floor_share(K, rho, r)[0] for r in (0.5, 0.9, 0.95, 0.99)]
    fa = [p2.floor_share(K, rho, r)[1] for r in (0.5, 0.9, 0.95, 0.99)]
    print("RESULT D=%d K=%d rho=%.1f N=%d" % (D, K, rho, N))
    for nm in ("single", "second-nearest", "SOAR"):
        c = res[nm]; v = [c[int(r * len(c)) - 1] for r in (0.5, 0.9, 0.95, 0.99)]
        if nm == "single": vs = v
        print("RESULT   %-15s %s  ratio %s" % (nm, " / ".join("%.5f" % x for x in v), " / ".join("%.2f" % (x / y) for x, y in zip(v, vs))))
    print("RESULT   floor %s closed %s" % (" / ".join("%.5f" % x for x in fl), " / ".join("%.5f" % x for x in fa)))
    sys.stdout.flush()
