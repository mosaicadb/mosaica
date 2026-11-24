"""Item 4: the exponent of rows read in N at 2,000 rows a cluster, LAION nested subsamples.
Reads out/laionscale_<N>/replay.csv and, for the full corpus, out/laion_pc2000/replay.csv. OLS of log rows on log N
over every (N, seed) point; the slope's standard error; the difference of an arm's slope from static best's by the
paired regression of log(arm / static best) on log N. Writes out/exponent.md. Idealised reader."""
import csv, glob, os
import numpy as np

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
NFULL = 999_448


def load():
    pts = []
    for f in glob.glob(os.path.join(D, "laionscale_*", "replay.csv")):
        N = int(f.split("laionscale_")[1].split("/")[0])
        pts += [(N, r) for r in csv.DictReader(open(f))]
    f = os.path.join(D, "laion_pc2000", "replay.csv")
    pts += [(NFULL, r) for r in csv.DictReader(open(f))]
    return pts


def ols(x, y):
    X = np.vstack([np.ones_like(x), x]).T
    b, res, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b
    s2 = r @ r / max(len(x) - 2, 1)
    cov = s2 * np.linalg.inv(X.T @ X)
    return b[1], np.sqrt(cov[1, 1])


def main():
    pts = load()
    arms = ["static_mu", "static_best", "oracle_J8", "oracle_J32", "list_J8", "list_J32", "clair"]
    out = ["| kind | recall | reader | rows at N = " + " / ".join(f"{n // 1000}k" for n in sorted(set(p[0] for p in pts)))
           + " (mean of seeds) | exponent ± s.e. | exponent − static best's ± s.e. |", "|---|---|---|---|---|---|"]
    for kind in ("image", "text"):
        for tgt in (0.9, 0.95, 0.99):
            sel = [(N, r) for N, r in pts if r["kind"] == kind and abs(float(r["recall"]) - tgt) < 1e-9]
            if not sel:
                continue
            base = {(N, r["seed"]): float(r["rows"]) for N, r in sel if r["reader"] == "static_best"}
            for a in arms:
                pp = [(N, r["seed"], float(r["rows"])) for N, r in sel if r["reader"] == a and r["rows"] not in ("nan", "")]
                if len(pp) < 3:
                    continue
                Ns = sorted(set(p[0] for p in pp))
                means = [np.mean([p[2] for p in pp if p[0] == n]) for n in Ns]
                x = np.log([p[0] for p in pp]); y = np.log([p[2] for p in pp])
                e, se = ols(x, y)
                d = ""
                if a != "static_best":
                    yy = np.log([p[2] / base[(p[0], p[1])] for p in pp])
                    de, dse = ols(x, yy)
                    d = f"{de:+.3f} ± {dse:.3f}"
                out.append(f"| {kind} | {tgt} | {a} | " + " / ".join(f"{m:,.0f}" for m in means)
                           + f" | {e:.3f} ± {se:.3f} | {d} |")
    open(os.path.join(D, "exponent.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
