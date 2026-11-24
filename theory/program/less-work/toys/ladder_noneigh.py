"""The ladder with the true neighbours taken out of the moments: what the bulk law alone tells. numpy only.
Each row at or above tau_k is replaced, for the moments only, by a fresh draw of the same row below tau_k."""
import math, sys
import numpy as np
sys.path.insert(0, "/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad")
import ladder_sim_lib as L
rng = np.random.default_rng(99)
targets = (0.8, 0.9, 0.95)

def run(K, n, k, sb, cv, Q, hetero=False):
    out = {}
    for _ in range(Q):
        mu = sb * rng.standard_normal(K)
        sig = np.exp(0.2 * rng.standard_normal(K))
        if hetero:
            cvc = rng.uniform(0.02, 0.35, K)[:, None]
        else:
            cvc = np.full((K, 1), cv)
        s2 = np.log(1 + cvc ** 2)
        rho = np.exp(-s2 + np.sqrt(s2) * rng.standard_normal((K, n)))
        rho /= np.sqrt(np.mean(rho ** 2, axis=1, keepdims=True))
        S = mu[:, None] + sig[:, None] * rho * rng.standard_normal((K, n))
        tau = np.partition(S.ravel(), -k)[-k]
        counts = (S >= tau).sum(axis=1).astype(float)
        sizes = np.full(K, n, float)
        S2 = S.copy()
        idx = np.argwhere(S >= tau)
        for (c, i) in idx:
            while True:
                v = mu[c] + sig[c] * rho[c, i] * rng.standard_normal()
                if v < tau:
                    break
            S2[c, i] = v
        for name, X in (("with the neighbours", S), ("neighbours replaced", S2)):
            m, sd = X.mean(axis=1), X.std(axis=1)
            Z = (X - m[:, None]) / sd[:, None]
            zt = (tau - m) / sd
            out.setdefault(f"zeta, {name}", []).append(L.rows_to_recall(np.argsort(zt), counts, sizes, k, targets))
            for p in (2, 4):
                ix = L.cms_index(Z, zt, p)
                out.setdefault(f"cms {2*p} moments, {name}", []).append(
                    L.rows_to_recall(np.argsort(-ix, kind="stable"), counts, sizes, k, targets))
        out.setdefault("clairvoyant", []).append(L.rows_to_recall(np.argsort(-counts / sizes, kind="stable"), counts, sizes, k, targets))
    base = np.mean(out["zeta, neighbours replaced"], axis=0)
    print(f"\n--- K={K}, n_c={n}, centres spread {sb}, cv {'uniform 0.02-0.35 by cluster' if hetero else cv}, {Q} queries; ratios to 'zeta, neighbours replaced'")
    for name, v in out.items():
        mean = np.mean(v, axis=0)
        print("   " + name.ljust(42) + "".join(f"{x:10.0f}" for x in mean) + "   " + " ".join(f"{b/x:5.2f}" for b, x in zip(base, mean)))

run(1000, 1000, 10, 1.75, 0.0, 30)
run(1000, 1000, 10, 1.75, 0.30, 30)
run(1000, 1000, 10, 1.75, 0.0, 30, hetero=True)
