# Arm N: sub-cells of 125 or 31 rows nested inside prep's 2,000-row parents (the small-cells gate's fit_nested.py
# partitions), read by the best-P policy: the P best parents by mu_p + psi_p sigma_p (leave-out parent statistics) are
# opened, every sub-cell of an opened parent gets a key, cells are read in decreasing key, nothing else is read.
# Sub-cell key = the description's score + psi sigma_parent (the referee's arm in r7_spread.py; the parent's spread
# costs nothing new). Descriptions, all with LEAVE-OUT for the cells that hold some of the query's true ten (the
# description is formed from the cell's mean without those rows):
#   exact : the exact leave-out sub-centre mean score (reference; the room any code has)
#   int8  : the sub-centre (the cell's mean row) stored in int8 with one scale a vector (n bytes a cell)
#   pq256 : a 256-bit product-quantiser code of the offset from the parent's mean, after a random rotation: 32
#           sub-vectors of 256 words (32 B a cell; the per-query table is 256 centre scores)
#   pq16  : the same 256 bits as 64 sub-vectors of 16 words (the per-query table is 16 centre scores)
# Codebooks are fitted on all offsets of the partition (as the referee's r3/r5/r7 and the gate's subq.py); a code key
# is mu_p(leave-out) + q.o_hat.
# IDEALISED READER, as the gate's. For each setting (description, psi_p, P, psi): rows, cells read, distinct parents
# read, keys formed (sub-cells of the P opened parents) at recall 0.9 / 0.95 / 0.99.
#   python3 arm_nest.py <name> <seed> <size>   -> out/N_<name>_s<seed>_<size>.csv
import csv, os, sys
import numpy as np
from fvn_common import *

name, seed, size = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
outf = f"{OUT}/N_{name}_s{seed}_{size}.csv"
if os.path.exists(outf):
    log("exists", outf); sys.exit(0)
PSIS = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5]
PSI_P = [3]          # 2, 3 and 4 tried on yahoo 125 rows seed 0: within 2% in rows (NOTEBOOK)
PGRID = [2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256]
TABLE = dict(exact=0, int8=0, pq256=256, pq16=16)
mm = np.load(f"{PREP}/{name}/corpus.npy", mmap_mode="r"); n = mm.shape[1]
Ap = np.load(acc_path(name, "flat_pc2000", seed)); Mp = Ap["m"].astype(np.float32); ncp = Ap["nc"]; K1 = len(ncp)
a1 = np.load(f"{PREP}/{name}/part_pc2000_s{seed}.npz")["assign"]
A = np.load(acc_path(name, f"nest_pc{size}", seed))
nc, par, m = A["nc"], A["parent"].astype(np.int64), A["m"].astype(np.float32)
sub = np.load(nest_part_path(name, size, seed))["sub"]
S = len(nc)
assert np.all(np.diff(par) >= 0) and len(np.unique(par)) == K1
starts = np.searchsorted(par, np.arange(K1))
nsub = np.bincount(par, minlength=K1).astype(np.float64)

# ---- descriptions of every sub-cell (query-independent): int8 sub-centres, PQ codebooks
def q8(X):
    s = np.abs(X).max(1, keepdims=True) / 127.0
    s[s == 0] = 1
    return (np.round(X / s).clip(-127, 127) * s).astype(np.float32)


Rr = np.linalg.qr(np.random.default_rng(3).standard_normal((n, n)))[0].astype(np.float32)
O = m - Mp[par]; Or = O @ Rr
books = {}
for desc, words, nsv in (("pq256", 256, 32), ("pq16", 16, 64)):
    rng = np.random.default_rng(31 + seed)
    parts = np.array_split(np.arange(n), nsv)
    Cs = [ekmeans(Or[:, p], min(words, S // 2), rng, 15) for p in parts]
    books[desc] = (parts, Cs)
    log(name, seed, size, desc, "codebooks fitted")


def encode(desc, Xr):
    parts, Cs = books[desc]
    Y = np.zeros_like(Xr)
    for p, C in zip(parts, Cs):
        Y[:, p] = C[nearest(Xr[:, p], C)]
    return Y


Ohat = {d: encode(d, Or) @ Rr.T for d in books}
rel = {d: float(np.linalg.norm(O - Ohat[d], axis=1).mean() / np.linalg.norm(O, axis=1).mean()) for d in books}
M8 = q8(m)
log("relative error of the codes", rel, "int8", float(np.linalg.norm(m - M8, axis=1).mean() / np.linalg.norm(O, axis=1).mean()))

rows_out = []
for kind in kinds(name):
    ks = kind_slice(name, kind)
    Q = np.load(f"{PREP}/{name}/q_{kind}.npy").astype(np.float32); nq = len(Q)
    T, SC = truth(name, kind)
    mup2, sigp2, _, _ = leaveout_stats(Ap["mu"][ks], Ap["sig"][ks], ncp, a1, T, SC)
    mu2, _, n_, Nc = leaveout_stats(A["mu"][ks], A["sig"][ks], nc, sub, T, SC)
    # leave-out mean rows of the answer-holding cells
    L = sub[T]
    pk = (np.repeat(np.arange(nq), K_ANS) * S + L.ravel())
    upk, inv = np.unique(pk, return_inverse=True)
    hq, hc = upk // S, upk % S
    ids = T.ravel(); uid, iinv = np.unique(ids, return_inverse=True)
    XA = np.asarray(mm[uid]).astype(np.float64)
    ssum = np.zeros((len(upk), n)); np.add.at(ssum, inv, XA[iinv])
    a_ = np.bincount(inv, minlength=len(upk))
    left = nc[hc] - a_; ok = left > 0
    lo = ((nc[hc, None] * m[hc].astype(np.float64) - ssum) / np.maximum(left, 1)[:, None]).astype(np.float32)
    sp = sigp2[:, par]
    base = {}
    base["exact"] = mu2
    k8 = Q @ M8.T
    v8 = np.einsum("tn,tn->t", Q[hq], q8(lo)); v8[~ok] = -1; k8[hq, hc] = v8
    base["int8"] = k8
    for d in books:
        kd = mup2[:, par] + Q @ Ohat[d].T
        olo = encode(d, (lo - Mp[par[hc]]) @ Rr) @ Rr.T
        vd = mup2[hq, par[hc]] + np.einsum("tn,tn->t", Q[hq], olo); vd[~ok] = -1; kd[hq, hc] = vd
        base[d] = kd.astype(np.float32)
    del k8
    for desc, key0 in base.items():
        cen = K1 + TABLE[desc]
        best = {}; orders = {}
        for psi in PSIS:
            order = np.argsort(-(key0 + np.float32(psi) * sp), axis=1, kind="stable").astype(np.int32)
            cur = read_curve(order, None, nc, Nc, parent=par, starts=starts)
            for r in RECALLS:
                rw, cl, pr = at_all(cur, r)
                if rw == rw:
                    rows_out.append(dict(dataset=name, kind=kind, seed=seed, arm="N", size=size, desc=desc, psi_p=-1, P=K1, psi=psi,
                                         recall=r, rows=rw, cells=cl, parents=pr, keys=S, centres=cen, table=TABLE[desc]))
                    if rw < best.get(r, (np.inf,))[0]:
                        best[r] = (rw, psi)
            orders[psi] = order
        cand = set()
        for r, (_, p) in best.items():
            i = PSIS.index(p); cand.update(PSIS[max(0, i - 1):i + 2])
        orders = {p: o for p, o in orders.items() if p in cand}
        log(name, seed, size, kind, desc, "all parents:", {r: (round(v[0]), v[1]) for r, v in best.items()}, "cand", sorted(cand))
        for psi_p in PSI_P:
            prank = np.argsort(np.argsort(-(mup2 + psi_p * sigp2), 1, kind="stable"), 1).astype(np.int32)
            rankc = prank[:, par]
            for P in [p for p in PGRID if p < K1]:
                pok = prank < P
                elig = rankc < P
                keys = float((pok * nsub[None, :]).sum(1).mean())
                for psi, order in orders.items():
                    cur = read_curve(order, elig, nc, Nc, parent=par, starts=starts, par_ok=pok)
                    for r in RECALLS:
                        rw, cl, pr = at_all(cur, r)
                        if rw == rw:
                            rows_out.append(dict(dataset=name, kind=kind, seed=seed, arm="N", size=size, desc=desc, psi_p=psi_p, P=P,
                                                 psi=psi, recall=r, rows=rw, cells=cl, parents=pr, keys=keys, centres=cen, table=TABLE[desc]))
            del rankc
        log(name, seed, size, kind, desc, "best-P done")
        del orders
    del base, mu2, n_, Nc, sp
tmp = outf + ".tmp"
with open(tmp, "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows_out[0])); w.writeheader(); w.writerows(rows_out)
os.replace(tmp, outf)
json.dump(dict(rel_err=rel), open(f"{OUT}/N_{name}_s{seed}_{size}.codes.json", "w"))
log("wrote", outf, len(rows_out))
