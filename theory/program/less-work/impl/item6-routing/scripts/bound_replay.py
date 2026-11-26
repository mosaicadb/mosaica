# Item 6, design check before the Rust level: how many centres a stored level over the centres lets a query skip when
# an unexpanded group is ruled out by a BOUND on its members' centre scores mu_c = q.m_c (sound: no cluster the order
# or the stop would reach is skipped), against a heuristic group key (the gate's kind: may skip some).
#
# The level: spherical k-means over the K centres into G = round(K / 16) groups (12 iterations), group centre g_j =
# the mean of its members' centres (not normalised, so offsets o_c = m_c - g_j are small). Bounds on max_c mu_c in
# group j, for a unit query q:
#   cs      q.g_j + |q| R_j,  R_j = max |o_c|                                    (Cauchy-Schwarz; one score a group)
#   basis r q.g_j + sum_i |a_i| M_ji + |q_perp| E_j,  a = U^T q (U: the top r directions of all offsets, shared),
#           M_ji = max_c |u_i . o_c|, E_j = max_c |o_c - U U^T o_c|, |q_perp| = sqrt(|q|^2 - |a|^2)     (sound too)
#   heur psi  q.g_j + psi * s_j(q), s_j(q)^2 = sum_i a_i^2 var_j(u_i . o) + |q_perp|^2 mean_j |o_perp|^2 / (n - r)
#           (an estimate of the spread of the members' scores; not a bound)
# The clusters a query needs: the top V + 8 by mu (V the clusters the reader visits at the recall, 8 its window), as a
# stand-in for the stream's order (mu + lam rad s) and the stop. theta = the least mu among them. A group is expanded
# when its bound (key) >= theta, and always when it holds a needed cluster under a sound bound (automatic). Centres
# scored = G + the members of expanded groups. For the heuristic, `miss` = needed clusters left in unexpanded groups.
#   bound_replay.py IDXDIR PREPDIR KIND V [NQ]
import json
import sys

import numpy as np


def kmeans_sph(x, g, seed, iters=12):
    rng = np.random.default_rng(seed)
    xn = x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    c = xn[rng.choice(len(x), g, replace=False)].copy()
    for _ in range(iters):
        a = np.argmax(xn @ c.T, axis=1)
        for j in range(g):
            m = xn[a == j]
            if len(m):
                v = m.sum(0)
                c[j] = v / max(np.linalg.norm(v), 1e-12)
    return np.argmax(xn @ c.T, axis=1)


def main():
    d, prep, kind, V = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
    nq = int(sys.argv[5]) if len(sys.argv) > 5 else 1000
    C = np.load(f"{d}/mq8.npy").astype(np.float64) * np.load(f"{d}/msc.npy")[:, None]
    K, n = C.shape
    G = max(1, round(K / 16))
    a = kmeans_sph(C, G, 1000 + K)
    used = np.unique(a)
    remap = -np.ones(G, int)
    remap[used] = np.arange(len(used))
    a, G = remap[a], len(used)
    gc = np.stack([C[a == j].mean(0) for j in range(G)])
    O = C - gc[a]
    size = np.bincount(a, minlength=G)
    R = np.zeros(G)
    np.maximum.at(R, a, np.linalg.norm(O, axis=1))
    q = np.load(f"{prep}/q_{kind}.npy").astype(np.float64)[:nq]
    qp = np.zeros((len(q), n))
    qp[:, :q.shape[1]] = q
    qp /= np.linalg.norm(qp, axis=1, keepdims=True)
    mu = qp @ C.T
    gs = qp @ gc.T
    need = int(round(V)) + 8
    theta = -np.sort(-mu, axis=1)[:, need - 1]
    top = np.argsort(-mu, axis=1)[:, :need]
    out = dict(K=K, G=G, kind=kind, V=V, need=need, group_size_mean=float(size.mean()), group_size_max=int(size.max()),
               R_mean=float(R.mean()), mu_sd=float(mu.std(1).mean()), rows={})

    def account(key, name, sound):
        exp = key >= theta[:, None]
        if sound:
            assert np.all(exp[np.arange(len(qp))[:, None], a[top]]), f"{name}: a bound below a needed cluster's mu"
        scored = G + (exp * size[None, :]).sum(1)
        miss = (~exp[np.arange(len(qp))[:, None], a[top]]).sum(1)
        out["rows"][name] = dict(scored=float(scored.mean()), r=float(K / scored.mean()), groups=float(exp.sum(1).mean()),
                                 miss=float(miss.mean()), miss_any=float((miss > 0).mean()))

    account(gs + R[None, :], "cs", True)
    _, sv, vt = np.linalg.svd(O, full_matrices=False)
    for r in (16, 32, 64):
        U = vt[:r].T
        B = O @ U
        Op = O - B @ U.T
        M = np.zeros((G, r))
        for i in range(r):
            np.maximum.at(M[:, i], a, np.abs(B[:, i]))
        E = np.zeros(G)
        np.maximum.at(E, a, np.linalg.norm(Op, axis=1))
        aq = qp @ U
        qperp = np.sqrt(np.maximum(1 - (aq ** 2).sum(1), 0))
        account(gs + np.abs(aq) @ M.T + qperp[:, None] * E[None, :], f"basis{r}", True)
        # heuristic spread of the members' scores
        var = np.stack([B[a == j].var(0) for j in range(G)])
        w = np.array([(np.linalg.norm(Op[a == j], axis=1) ** 2).mean() for j in range(G)]) / max(n - r, 1)
        s = np.sqrt((aq ** 2) @ var.T + (qperp ** 2)[:, None] * w[None, :])
        for psi in (2.0, 3.0, 4.0):
            account(gs + psi * s, f"heur{r}_psi{psi:g}", False)
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
