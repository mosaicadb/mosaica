# Within-cluster score laws at the cluster level: log F-bar_c(zeta), the log share of cluster c's rows scoring at
# least mu_c + zeta*sigma_c(q). Every law's parameters come from the build (the cluster's rows and keys) or from
# TRAINING queries; none from test queries. [model] wherever a law is used to predict.
import numpy as np
from scipy.special import log_ndtr
from common import ZLO, ZW, ZNB

TS = [2, 3, 4, 5, 6]
EDGES = ZLO + ZW * np.arange(ZNB)


class EmpTail:
    """A pooled empirical tail from a histogram of standardised scores, log-linear between bins, extrapolated beyond
    the last bin with at least 20 counts above it at the mean decay of the last two spreads."""

    def __init__(self, h):
        c = np.cumsum(h[::-1])[::-1].astype(np.float64)
        sf = c / c[0]
        good = c >= 20
        zmax = EDGES[good][-1]
        self.z = EDGES[good]
        self.lsf = np.log(sf[good])
        j2 = np.searchsorted(self.z, zmax - 2)
        self.slope = (self.lsf[-1] - self.lsf[j2]) / max(zmax - self.z[j2], 1e-9)
        self.zmax = zmax

    def logsf(self, z):
        z = np.asarray(z, np.float64)
        out = np.interp(z, self.z, self.lsf, left=0.0)
        hi = z > self.zmax
        out = np.where(hi, self.lsf[-1] + self.slope * (z - self.zmax), out)
        return np.minimum(out, 0.0)

    def decay(self, a=3, b=6):
        return float((self.logsf(a) - self.logsf(b)) / (b - a))


def lse_mean(terms):
    """log of the mean of exp(terms) over the first axis."""
    m = terms.max(0)
    return m + np.log(np.exp(terms - m).mean(0))


class Law:
    """kind: 'normal' | 'common' (one empirical shape) | 'mix' (scale mixture over 16 stored bins of the cluster's row
    scales, base shape normal or empirical) | 'scale' (per-cluster scale a_c on the common shape) | 'nonpar'
    (per-cluster tail from training pairs, shrunk to the common shape)."""

    def __init__(self, kind, base=None, nu16=None, a_c=None, cl_logsf=None):
        if nu16 is not None:      # clusters of fewer than 16 rows have empty scale bins (NaN): fill with the row's mean
            m = np.nanmean(nu16, axis=1, keepdims=True)
            nu16 = np.where(np.isnan(nu16), np.where(np.isnan(m), 1.0, m), nu16)
        self.kind, self.base, self.nu16, self.a_c, self.cl = kind, base, nu16, a_c, cl_logsf

    def _base(self, z):
        return log_ndtr(-z) if self.base is None else self.base.logsf(z)

    def logsf(self, zeta, cols=None):
        """zeta: (nQ, K') standardised gaps; cols: the clusters of the columns (default all)."""
        if self.kind in ("normal", "common"):
            return self._base(zeta)
        if self.kind == "mix":
            nu = self.nu16[None, :, :] if cols is None else self.nu16[cols]     # (1, K, 16) or cols.shape + (16,)
            return lse_mean(np.stack([self._base(zeta / nu[..., j]) for j in range(nu.shape[-1])]))
        if self.kind == "scale":
            a = self.a_c if cols is None else self.a_c[cols]
            return self._base(zeta / a)
        if self.kind == "nonpar":
            cl = self.cl[None, :, :] if cols is None else self.cl[cols]     # (1, K, len(TS)) log tail at TS
            zz = np.asarray(TS, np.float64)
            base = self._base(zeta)
            corr = np.zeros_like(zeta)
            # log ratio of the cluster's tail to the common one, interpolated in z, held constant outside [2, 6]
            ratio = cl - self.base.logsf(zz)
            for i in range(len(TS) - 1):
                lo, hi = zz[i], zz[i + 1]
                w = np.clip((zeta - lo) / (hi - lo), 0, 1)
                seg = (zeta >= lo) & ((zeta < hi) | (i == len(TS) - 2))
                corr = np.where(seg, ratio[..., i] * (1 - w) + ratio[..., i + 1] * w, corr)
            corr = np.where(zeta < zz[0], ratio[..., 0] * np.clip(zeta - zz[0] + 1, 0, 1), corr)
            corr = np.where(zeta >= zz[-1], ratio[..., -1], corr)
            return np.minimum(base + corr, 0.0)
        raise ValueError(self.kind)


def tau_hat(law, mu, sig, nc, kappa, k=10, it=36):
    """Plug-in threshold: sum_c n_c F-bar_c((t - mu_c)/sig_c) = kappa k, per query."""
    s = np.maximum(sig, 1e-9)
    lo = mu.min(1); hi = (mu + 30 * s).max(1)
    ln = np.log(nc)[None, :]
    for _ in range(it):
        t = (lo + hi) / 2
        lf = law.logsf((t[:, None] - mu) / s) + ln
        m = lf.max(1)
        f = m + np.log(np.exp(lf - m[:, None]).sum(1)) - np.log(kappa * k)
        lo = np.where(f > 0, t, lo); hi = np.where(f > 0, hi, t)
    return (lo + hi) / 2


def fit_scale(base, cnt, rowsK, agrid=np.linspace(0.6, 2.0, 141)):
    """Per-cluster scale a_c on a common shape: least squares on log(counts + 0.5) over z = 3, 4, 5 from training
    pairs. cnt: (len(TS), K) exceedance counts, rowsK: (K,) rows over those pairs."""
    zz = np.array([3, 4, 5.0])
    idx = [TS.index(3), TS.index(4), TS.index(5)]
    pred = np.exp(base.logsf(zz[None, :] / agrid[:, None]))          # A x 3
    obs = np.log(cnt[idx].T + 0.5)                                    # K x 3
    best = np.ones(cnt.shape[1])
    for c in range(cnt.shape[1]):
        if rowsK[c] <= 0:
            continue
        e = ((np.log(pred * rowsK[c] + 0.5) - obs[c][None, :]) ** 2).sum(1)
        best[c] = agrid[np.argmin(e)]
    return best


def fit_nonpar(base, cnt, rowsK, prior_rows=2e5):
    """Per-cluster log tail at TS, shrunk to the common shape with a prior of prior_rows pseudo-rows."""
    p0 = np.exp(base.logsf(np.asarray(TS, np.float64)))
    return np.log((cnt.T + prior_rows * p0[None, :]) / (rowsK[:, None] + prior_rows))


class TabLaw:
    """A common law tabulated as the stop sees it: the per-row rate of rows above t^ in clusters still unread, by
    zeta_c(t^), fitted on TRAINING queries (stops.py). Log-linear between bins, monotone, extrapolated beyond the last
    bin with at least 20 rows at the decay of its last two spreads."""

    def __init__(self, zc, rows, rowsn):
        good = rows >= 20                                     # bins with at least 20 realised rows
        rate = rows[good] / np.maximum(rowsn[good], 1)
        self.z = zc[good] + (zc[1] - zc[0]) / 2
        self.l = np.minimum.accumulate(np.log(np.maximum(rate, 1e-300)))
        j2 = np.searchsorted(self.z, self.z[-1] - 2)
        self.slope = (self.l[-1] - self.l[j2]) / max(self.z[-1] - self.z[j2], 1e-9)

    def logsf(self, zeta, cols=None):
        out = np.interp(zeta, self.z, self.l)
        return np.minimum(np.where(zeta > self.z[-1], self.l[-1] + self.slope * (zeta - self.z[-1]), out), 0.0)
