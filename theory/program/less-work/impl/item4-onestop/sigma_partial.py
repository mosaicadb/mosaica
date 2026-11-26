# Follow-up 2, offline: sigma from a cluster's first j stored directions only (j n bytes read instead of 16 n), the
# variance its other directions and rest leave spread evenly: sigma_j^2 = sum_{i<=j} lam_i a_i^2 + rest_j (|q|^2 -
# sum_{i<=j} a_i^2), rest_j = (rad^2 - sum_{i<=j} lam_i) / (n0 - j). Its error against the library's sigma (all 16).
#   python3 sigma_partial.py <name> <index>
import sys
import numpy as np
from common4 import WORK, IDX, log, query_sets

name, iname = sys.argv[1], sys.argv[2]
E = f"{IDX}/{iname}/encoded"
rad = np.fromfile(f"{E}/order_rad.bin", np.float64); K = len(rad)
lam = np.fromfile(f"{E}/order_lam.bin", np.float32).reshape(K, -1).astype(np.float64); r = lam.shape[1]
dsc = np.fromfile(f"{E}/order_dsc.bin", np.float32).reshape(K, r).astype(np.float64)
d8 = np.fromfile(f"{E}/order_dirs.bin", np.int8)
n = d8.size // (K * r)
U = d8.reshape(K, r, n).astype(np.float32) * dsc[:, :, None].astype(np.float32)
n0 = int((np.abs(U).sum((0, 1)) > 0).sum())
D = np.load(f"{WORK}/{name}/{iname}/stats.npz"); names = [str(x) for x in D["names"]]
for kind, d in query_sets(name).items():
    m = D["sid"] == names.index(f"test_{kind}")
    MU, SD = D["MU_L"][m][:300], D["SD_L"][m][:300]
    Q = d["test"][0][:300]
    Qp = np.zeros((len(Q), n), np.float32); Qp[:, :Q.shape[1]] = Q
    qq = (Qp.astype(np.float64) ** 2).sum(1)[:, None]
    A = np.einsum("qn,cjn->qcj", Qp, U).astype(np.float64)        # coefficients, 300 x K x 16
    full = np.sqrt(np.maximum((lam[None] * A ** 2).sum(2) + np.maximum(rad ** 2 - lam.sum(1), 0)[None] / (n0 - r) * (qq - (A ** 2).sum(2)), 0))
    top = np.zeros(SD.shape, bool); np.put_along_axis(top, np.argsort(-(MU + 3 * SD), 1)[:, :30], True, 1)
    log(kind, "check: recomputed sigma / exported, median %.4f" % np.median(full / SD))
    for j in (1, 2, 4, 8):
        rest_j = np.maximum(rad ** 2 - lam[:, :j].sum(1), 0) / (n0 - j)
        sj = np.sqrt(np.maximum((lam[None, :, :j] * A[:, :, :j] ** 2).sum(2) + rest_j[None] * (qq - (A[:, :, :j] ** 2).sum(2)), 0))
        lr = np.log(full / sj)
        c = lr - lr.mean(1, keepdims=True)
        log(kind, f"j {j}: log(sigma/sigma_j) mean {lr.mean():.3f}, sd within query {c.std():.3f} (top30 {c[top].std():.3f}), p95 |.| {np.percentile(np.abs(lr), 95):.3f}")
