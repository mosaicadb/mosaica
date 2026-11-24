# p08 toy 2 [model: synthetic corpora, idealised reader]. Free nested cells (per-parent k-means, exact means) against
# composed cells (a residual codebook shared by all parents or by groups of parents; the key is mu_c + q.w_j), on
# corpora that BRACKET the question and do not answer it: S and G give every parent nearly the same residual law (best
# case for sharing), P gives every parent its own random subspace (worst case), PM a common subspace with a private
# orientation. Also: the variance ledger (Identity 2.4), a noisy key (Proposition 2.2), leave-out keys (Lemma 2.5).
#   taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 composed.py <model> [seed]
import sys, math, numpy as np
sys.path.insert(0, ".")
from floors import bleaf
model = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
rng = np.random.default_rng(seed)
N, n, NQ, K1, KANS = 200_000, 64, 400, 100, 10

def unit(X): return X / np.linalg.norm(X, axis=1, keepdims=True)

def draw(m, comp=None):
    if model == "S":      # single-scale sphere in 20 dims plus a private part of 44
        z = unit(rng.standard_normal((m, 20))); xi = rng.standard_normal((m, 44)) / math.sqrt(44)
        return unit(np.hstack([math.sqrt(.7) * z, math.sqrt(.3) * xi])).astype(np.float32)
    if model == "G":      # one Gaussian with a graded spectrum
        lam = np.arange(1, n + 1) ** -1.2
        return unit(rng.standard_normal((m, n)) * np.sqrt(lam)).astype(np.float32)
    # pancakes: 100 components, centre in a 12-dim sphere, an 8-dim local subspace
    c = rng.integers(0, 100, m)
    g = rng.standard_normal((m, 8)) / math.sqrt(8)
    loc = np.einsum("mk,mkn->mn", g, PAN_U[c])
    xi = rng.standard_normal((m, n)) / math.sqrt(n)
    return unit(PAN_M[c] + 0.6 * loc + 0.3 * xi).astype(np.float32)

if model in ("P", "PM"):
    PAN_M = np.zeros((100, n)); PAN_M[:, :12] = unit(rng.standard_normal((100, 12)))
    PAN_U = np.zeros((100, 8, n))
    for c in range(100):
        if model == "P":
            PAN_U[c] = np.linalg.qr(rng.standard_normal((n, 8)))[0].T
        else:              # a common 16-dim subspace (coordinates 12..27), private orientation inside it
            PAN_U[c][:, 12:28] = np.linalg.qr(rng.standard_normal((16, 8)))[0].T

X = draw(N); Q = draw(NQ)

def skmeans(X, K, it=10):
    C = X[rng.choice(len(X), K, replace=False)].copy()
    for _ in range(it):
        a = (X @ C.T).argmax(1)
        M = np.zeros_like(C); np.add.at(M, a, X); cnt = np.bincount(a, minlength=K)
        e = cnt == 0; M[e] = X[rng.choice(len(X), int(e.sum()))]
        C = unit(M)
    return (X @ C.T).argmax(1)

def ekmeans(R, K, it=10):
    C = R[rng.choice(len(R), K, replace=False)].copy()
    for _ in range(it):
        a = (R @ C.T - .5 * (C * C).sum(1)).argmax(1)
        M = np.zeros_like(C); np.add.at(M, a, R); cnt = np.bincount(a, minlength=K)
        e = cnt == 0; M[~e] /= cnt[~e, None]; M[e] = R[rng.choice(len(R), int(e.sum()))]
        C = M
    return C, (R @ C.T - .5 * (C * C).sum(1)).argmax(1)

par = skmeans(X, K1)
Mp = np.zeros((K1, n), np.float32); np.add.at(Mp, par, X); Mp /= np.bincount(par, minlength=K1)[:, None]
R = X - Mp[par]
S = Q @ X.T                                           # NQ x N exact scores
top = np.argpartition(-S, KANS, axis=1)[:, :KANS]
isans = np.zeros(S.shape, bool); np.put_along_axis(isans, top, True, axis=1)
Vtot = ((S - S.mean(1, keepdims=True)) ** 2).mean()

def cellstats(cell):
    """per (query, cell): mean, sd, answers; cell sizes. cell = integer label per row."""
    o = np.argsort(cell, kind="stable"); lab, start, cnt = np.unique(cell[o], return_index=True, return_counts=True)
    So = S[:, o]
    s1 = np.add.reduceat(So, start, axis=1); s2 = np.add.reduceat(So * So, start, axis=1)
    na = np.add.reduceat(isans[:, o].astype(np.float32), start, axis=1)
    mu = s1 / cnt; sd = np.sqrt(np.maximum(s2 / cnt - mu * mu, 0))
    return lab, cnt, mu, sd, na, s1

def rows_at(key, cnt, na, r):
    o = np.argsort(-key, axis=1)
    rows = np.cumsum(cnt[o], axis=1).mean(0); rec = np.cumsum(np.take_along_axis(na, o, 1), axis=1).mean(0) / KANS
    i = int(np.searchsorted(rec, r))
    if i == 0: return rows[0] * r / rec[0]
    return rows[i - 1] + (rows[i] - rows[i - 1]) * (r - rec[i - 1]) / (rec[i] - rec[i - 1])

def best_psi(mu, sd, cnt, na, r):
    return min(rows_at(mu + p * sd, cnt, na, r) for p in (0, 1, 2, 3, 4))

def share(mu, cnt):            # between-cell share of score variance, pooled over queries
    m = (mu * cnt).sum(1, keepdims=True) / cnt.sum()
    return float((((mu - m) ** 2) * cnt).sum(1).mean() / cnt.sum() / Vtot)

labp, cntp, mup, sdp, nap, _ = cellstats(par)
th_c = share(mup, cntp)
print(f"model {model} seed {seed}: N={N} n={n} K1={K1}; parents' share theta_c={th_c:.3f}")
for r in (0.9,):
    rp0 = rows_at(mup, cntp, nap, r); rp = best_psi(mup, sdp, cntp, nap, r)
    print(f"  parents: rows to recall {r}: centre order {rp0:,.0f}; mu+psi*sigma {rp:,.0f}; B_leaf(theta_c) {bleaf(N, KANS, r, th_c):,.0f}")

for F in (16, 64):
    print(f"\n F={F} cells a parent (about {2000 // F} rows)")
    # free nested cells
    free = np.zeros(N, np.int64)
    for c in range(K1):
        idx = np.flatnonzero(par == c)
        _, a = ekmeans(R[idx], min(F, max(2, len(idx) // 4)))
        free[idx] = c * F + a
    lab, cnt, mu, sd, na, s1 = cellstats(free)
    th_free = share(mu, cnt)
    r0 = rows_at(mu, cnt, na, .9); r1 = best_psi(mu, sd, cnt, na, .9)
    print(f"  free cells, exact means : share {th_free:.3f} | rows .9: key only {r0:,.0f} (x{rp0 / r0:.2f} fewer than parents' centre order), with exact spread {r1:,.0f} (x{rp / r1:.2f}) | B_leaf ratio predicts x{bleaf(N, KANS, .9, th_c) / bleaf(N, KANS, .9, th_free):.2f}")
    # leave-out keys (Lemma 2.5): the cell's mean without the query's own answers
    cq = np.broadcast_to(cnt, mu.shape)
    sa = np.add.reduceat((S * isans)[:, np.argsort(free, kind="stable")], np.r_[0, np.cumsum(cnt)[:-1]], axis=1)
    mu_lo = (s1 - sa) / np.maximum(cq - na, 1)
    shift = ((mu - mu_lo)[na > 0] / np.sqrt(((mu - mup[:, lab // F]) ** 2 * cnt).sum() / cnt.sum() / NQ)).mean()
    s2a = np.add.reduceat((S * S * isans)[:, np.argsort(free, kind="stable")], np.r_[0, np.cumsum(cnt)[:-1]], axis=1)
    s2 = (sd * sd + mu * mu) * cnt
    sd_lo = np.sqrt(np.maximum((s2 - s2a) / np.maximum(cq - na, 1) - mu_lo ** 2, 0))
    r_lo = best_psi(mu_lo, sd_lo, cnt, na, .9)
    print(f"  free cells, leave-out   : rows .9 key only {rows_at(mu_lo, cnt, na, .9):,.0f} (x{rows_at(mu_lo, cnt, na, .9) / r0:.2f} of exact means); with leave-out spread {r_lo:,.0f} (x{r_lo / r1:.2f} of exact mean and spread; x{rp / r_lo:.2f} fewer than parents); mean shift of an answer cell's key {shift:.2f} sd of the offsets' scores")
    # noisy key (Proposition 2.2)
    off = mu - mup[:, lab // F]; vs = (off ** 2 * cnt).sum() / cnt.sum() / NQ
    line = []
    for rho_e in (0.25, 1.0, 4.0):
        noisy = mup[:, lab // F] + (off + rng.standard_normal(off.shape) * math.sqrt(rho_e * vs)) / (1 + rho_e)
        rr = rows_at(noisy, cnt, na, .9)
        lam = 1 / (1 + rho_e)
        pred = math.log(bleaf(N, KANS, .9, th_c) / bleaf(N, KANS, .9, th_c + lam * (th_free - th_c))) / math.log(bleaf(N, KANS, .9, th_c) / bleaf(N, KANS, .9, th_free))
        line.append(f"rho_e={rho_e}: rows {rr:,.0f}, keeps {math.log(rp0 / rr) / math.log(rp0 / r0):.2f} of the log gain (model {pred:.2f})")
    print("  free cells, noisy key   : " + "; ".join(line))
    # composed cells: codebook shared by all parents (G=1) or by G=10 groups of parents
    for G in (1, 10):
        grp = np.zeros(K1, np.int64) if G == 1 else skmeans(unit(Mp), G)
        comp = np.zeros(N, np.int64); W = np.zeros((G, F, n), np.float32)
        for g in range(G):
            idx = np.flatnonzero(grp[par] == g)
            sub = idx if len(idx) <= 60_000 else rng.choice(idx, 60_000, replace=False)
            C, _ = ekmeans(R[sub], F)
            a = (R[idx] @ C.T - .5 * (C * C).sum(1)).argmax(1)
            for j in range(F):                       # least-squares codeword: the members' mean residual
                if (a == j).any(): C[j] = R[idx[a == j]].mean(0)
            W[g] = C; comp[idx] = par[idx] * F + a
        lab, cnt, mu, sd, na, _ = cellstats(comp)
        key = mup[:, lab // F] + np.einsum("qn,cn->qc", Q, W[grp[lab // F], lab % F])
        th_mem = share(mu, cnt)
        # share explained by the composed key: 1 - E(cell mean - key)^2-part; rows scored against the row scores
        m = (mu * cnt).sum(1, keepdims=True) / cnt.sum()
        th_key = th_mem - float((((mu - key) ** 2) * cnt).sum(1).mean() / cnt.sum() / Vtot)
        lamb = (th_key - th_c) / (th_free - th_c)
        rk = rows_at(key, cnt, na, .9); rm = rows_at(mu, cnt, na, .9)
        rks = best_psi(key, sdp[:, lab // F], cnt, na, .9); rms = best_psi(mu, sd, cnt, na, .9)
        # a spread shared by the cells of one codeword in one group: sqrt(q' Sigma_{g,j} q), Sigma pooled over parents
        E = R - W[grp[par], comp % F]; gj = grp[par] * F + comp % F
        sig = np.zeros((NQ, G * F), np.float32)
        for t in np.unique(gj):
            Et = E[gj == t]; sig[:, t] = np.sqrt(np.maximum(((Q @ (Et.T @ Et / len(Et))) * Q).sum(1), 0))
        rkp = best_psi(key, sig[:, grp[lab // F] * F + lab % F], cnt, na, .9)
        print(f"  composed, G={G:2d}, pooled spread per (group, codeword): rows .9 {rkp:,.0f} (x{rp / rkp:.2f} fewer than parents with spread)")
        print(f"  composed, G={G:2d}          : membership share {th_mem:.3f}, key share {th_key:.3f}, heterogeneity {th_mem - th_key:.3f}, lambda {lamb:.2f} | rows .9: composed key {rk:,.0f} (x{rp0 / rk:.2f}), same cells exact mean {rm:,.0f} (x{rp0 / rm:.2f}); composed key + parent's spread {rks:,.0f} (x{rp / rks:.2f}), exact mean + exact spread {rms:,.0f} (x{rp / rms:.2f}) | B_leaf at key share predicts x{bleaf(N, KANS, .9, th_c) / bleaf(N, KANS, .9, max(th_key, 0.01)):.2f}")
