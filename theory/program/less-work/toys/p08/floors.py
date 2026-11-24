# p08 toy 1 [computed, in model T]: the leaf floor B_leaf (Theorem 6.20.2) and the static optimum for the k best
# (the attainable rule of Theorem 6.20.3's remark) as functions of the share theta that the finest key explains,
# and what a noisy (coded or composed) key keeps of it (Proposition 2.2 of 08-small-cells.md).
#   taskset -c 2 env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 floors.py
import math, numpy as np
from scipy.stats import norm
from scipy.optimize import brentq

def bleaf(N, k, r, th, n=200001):
    """K_D * P(A > theta_r), with P(A > theta_r, U >= T) = r P(U >= T); unit total variance, leaves = N."""
    T = norm.isf(k / N)
    a = np.linspace(-9, 9, n) * math.sqrt(th); da = a[1] - a[0]
    dens = norm.pdf(a / math.sqrt(th)) / math.sqrt(th)
    p = norm.sf((T - a) / math.sqrt(1 - th))
    joint = np.cumsum((dens * p)[::-1])[::-1] * da
    i = np.searchsorted(-joint, -r * k / N)
    return N * norm.sf(a[i] / math.sqrt(th))

def static_opt(N, k, r, th, n=200001):
    """Rows of the best rule that knows every parent value and not tau_k, in the Poisson form: leaves i.i.d. given
    parents, cell = parent with n_bar leaves; the count of targets is fixed by T (fixed-level form). The gap to the
    k-best form is the table of 6.20; here we report the fixed-level floor only and quote that table's ratios."""
    return bleaf(N, k, r, th, n)

if __name__ == "__main__":
    N, k = 1_000_000, 10
    print("check against chapter 6, 6.20 (85,084 / 20,735 / 4,198 at theta .30/.45/.60, r=.9):",
          [round(bleaf(N, k, .9, t)) for t in (.30, .45, .60)])
    print("\nA. B_leaf(r; theta), N=1e6, k=10")
    print(" theta :   r=0.9     r=0.95    r=0.99")
    for th in (.30, .36, .40, .45, .50, .55, .60, .65, .70, .80, .90):
        print("  %.2f : %8.0f  %8.0f  %8.0f" % (th, bleaf(N, k, .9, th), bleaf(N, k, .95, th), bleaf(N, k, .99, th)))

    # profile theta(K) = 1 - K^(-2/kq) (proposal 02, 2.2: one n_quant per corpus, 22.4-22.7 and 30.7)
    print("\nB. profile theta(K)=1-K^(-2/kq); cells of b rows at N=1e6; B_leaf(0.9) and ratio to 2,000-row cells")
    for kq in (22.5, 30.7):
        base = None
        for b in (8000, 2000, 500, 125, 31, 8):
            th = 1 - (N / b) ** (-2 / kq)
            v = bleaf(N, k, .9, th)
            if b == 2000: base = v
            print("  kq=%.1f b=%5d theta=%.3f  B_leaf=%8.0f %s" % (kq, b, th, v, "" if base is None else "(x%.1f fewer than b=2000)" % (base / v)))

    # C. a noisy key: fine cells explain theta_f, parents theta_c; the key of a fine cell is known with error variance
    # v_e against a signal variance v_s = theta_f - theta_c; the key is then a level of share theta_c + lam*(theta_f-theta_c)
    print("\nC. noisy key (Prop. 2.2): theta_c -> theta_f with lam = v_s/(v_s+v_e); B_leaf(0.9) and the part of the log-gain kept")
    for (thc, thf) in ((.43, .61), (.36, .52), (.45, .60), (.30, .45)):
        b0 = bleaf(N, k, .9, thc); b1 = bleaf(N, k, .9, thf)
        row = []
        for ratio in (0, .1, .25, .5, 1, 2, 4):
            lam = 1 / (1 + ratio)
            b = bleaf(N, k, .9, thc + lam * (thf - thc))
            row.append("ve/vs=%.2g lam=%.2f rows=%6.0f keeps %.2f" % (ratio, lam, b, math.log(b0 / b) / math.log(b0 / b1)))
        print("  theta_c=%.2f theta_f=%.2f: parents %6.0f, exact fine %6.0f (x%.1f)" % (thc, thf, b0, b1, b0 / b1))
        for s in row: print("      " + s)

    # D. bits a description of an offset needs (isotropic k-dim Gaussian offset): lam <= 1 - 4^(-b/k)
    print("\nD. least bits for a description of a k-dim Gaussian offset to keep a share lam (rate-distortion)")
    for kk in (10, 20, 30):
        print("  k=%d: " % kk + ", ".join("lam=%.2f: %.0f bits" % (lam, kk / 2 * math.log2(1 / (1 - lam))) for lam in (.5, .75, .9, .97)))
    # E. exponents in N at a fixed cell size b, profile theta(N/b), recall 0.9: local slope of log B_leaf in log N
    print("\nE. local exponent d ln B_leaf / d ln N at fixed cell size, profile kq=22.5 and 30.7, r=0.9 and 0.95")
    for kq in (22.5, 30.7):
        for b in (2000, 125, 31):
            out = []
            for r in (.9, .95):
                vals = [bleaf(Nn, k, r, 1 - (Nn / b) ** (-2 / kq)) for Nn in (1e6, 1e7, 1e8, 1e9)]
                sl = [math.log(vals[i + 1] / vals[i]) / math.log(10) for i in range(3)]
                out.append("r=%.2f rows %s slopes %s" % (r, [int(v) for v in vals], ["%.2f" % s for s in sl]))
            print("  kq=%.1f b=%4d: " % (kq, b) + " | ".join(out))
