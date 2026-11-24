"""Second run: small radial cv, and radial laws that differ between clusters (the cluster-level use). numpy only."""
import math, sys
import numpy as np
sys.path.insert(0, "/tmp/claude-0/-home-user-liminal/1ee09fe3-a599-5a8e-883c-07d4696f1d4e/scratchpad")
import ladder_sim_lib as L

targets = (0.8, 0.9, 0.95)
for cv in (0.04, 0.08):
    L.run(1000, 1000, 10, 1.75, cv, 0.2, 40, (2,), targets, f"radial mixture cv {cv}, OOD-like")

# heterogeneous radial laws: cv_c uniform on [0.02, 0.35]
rng = np.random.default_rng(7)
def run_het(K, n, k, sb, Q):
    out = {"zeta (2 moments)": [], "radial law per cluster (row scales, no scores)": [], "clairvoyant": [],
           "rows by radial index": []}
    for _ in range(Q):
        mu = sb * rng.standard_normal(K)
        sig = np.exp(0.2 * rng.standard_normal(K))
        cvc = rng.uniform(0.02, 0.35, K)
        s2 = np.log(1 + cvc ** 2)[:, None]
        rho = np.exp(-s2 + np.sqrt(s2) * rng.standard_normal((K, n)))
        rho /= np.sqrt(np.mean(rho ** 2, axis=1, keepdims=True))
        S = mu[:, None] + sig[:, None] * rho * rng.standard_normal((K, n))
        tau = np.partition(S.ravel(), -k)[-k]
        counts = (S >= tau).sum(axis=1).astype(float)
        sizes = np.full(K, n, float)
        m, sd = S.mean(axis=1), S.std(axis=1)
        zt = (tau - m) / sd
        out["zeta (2 moments)"].append(L.rows_to_recall(np.argsort(zt), counts, sizes, k, targets))
        pr = L.phibar((tau - mu)[:, None] / (sig[:, None] * rho))
        out["radial law per cluster (row scales, no scores)"].append(
            L.rows_to_recall(np.argsort(-pr.mean(axis=1)), counts, sizes, k, targets))
        out["clairvoyant"].append(L.rows_to_recall(np.argsort(-counts / sizes, kind="stable"), counts, sizes, k, targets))
        flat = np.argsort(-pr.ravel())
        hit = np.cumsum((S.ravel() >= tau)[flat])
        out["rows by radial index"].append([np.searchsorted(hit, t * k - 1e-9) + 1 for t in targets])
    base = np.mean(out["zeta (2 moments)"], axis=0)
    print(f"\n--- radial cv differing by cluster, uniform on [0.02, 0.35]; K={K}, n_c={n}, k={k}, between sd {sb}, {Q} queries")
    for name, v in out.items():
        mean = np.mean(v, axis=0)
        print("   " + name.ljust(49) + "".join(f"{x:12.0f}" for x in mean) + "   " + " ".join(f"{b/x:5.2f}" for b, x in zip(base, mean)))
run_het(1000, 1000, 10, 1.75, 40)
run_het(1000, 1000, 10, 4.0, 40)
