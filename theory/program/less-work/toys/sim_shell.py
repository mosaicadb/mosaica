"""How much does a row's residual norm (known from its key) say about the spread of its score offset D.r ?
Cluster residuals r = kappa * g, g ~ N(0, diag(lam)), lam_i ~ i^-a (anisotropic), kappa lognormal with CV cv.
Offsets D: 'in-dist' ~ N(0, diag(lam)) (same spectrum as the residuals), 'flat' ~ N(0, I) restricted to the
tail coordinates (the OOD case of research/text-queries: energy where the cluster has little variance).
Reports sd(D.r) in the outer quartile of |r| over the inner quartile, and the rows the row rule reads over the
cluster rule at one cluster gap (zeta=4, both tuned to keep 90% of rows above the threshold)."""
import numpy as np
rng = np.random.default_rng(0)
n, m, nq = 256, 20000, 200
for a in (1.0, 0.5):
    lam = np.arange(1, n + 1.0) ** -a; lam /= lam.sum()
    pr = lam.sum() ** 2 / (lam ** 2).sum()
    for cv in (0.0, 0.15, 0.30):
        sl = np.sqrt(np.log(1 + cv * cv)) if cv else 0.0
        kap = np.exp(rng.standard_normal(m) * sl - sl * sl) if cv else np.ones(m)
        r = kap[:, None] * rng.standard_normal((m, n)) * np.sqrt(lam)
        nr = np.linalg.norm(r, axis=1); o = np.argsort(nr)
        inner, outer = o[: m // 4], o[-m // 4:]
        out = []
        for kind in ('in-dist', 'flat-tail'):
            if kind == 'in-dist':
                D = rng.standard_normal((nq, n)) * np.sqrt(lam)
            else:
                D = np.zeros((nq, n)); D[:, n // 4:] = rng.standard_normal((nq, n - n // 4))
            P = r @ D.T                                        # (m, nq)
            P = P / P.std(0)
            ratio = (P[outer].std(0) / P[inner].std(0)).mean()
            # tail: share of the rows above 3.5 cluster spreads that lie in the outer quartile / inner quartile
            hi = P > 3.5
            sh_out = hi[outer].sum() / max(hi.sum(), 1); sh_in = hi[inner].sum() / max(hi.sum(), 1)
            out.append(f"{kind}: sd outer/inner quartile={ratio:.2f}, of rows above 3.5 sd {100*sh_out:.0f}% are in the outer quartile, {100*sh_in:.0f}% in the inner")
        print(f"spectrum i^-{a} (participation ratio {pr:.0f}), scale cv={cv:.2f}, cv of |r|={nr.std()/nr.mean():.3f}\n   " + "\n   ".join(out))
