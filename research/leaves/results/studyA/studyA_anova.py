# studyA_anova.py: study A's variance breakdown. Per open (studyA/<arm>-s<seed>-<r|f><i>.csv): time to recall 0.9 /
# 0.95 / 0.99 per kind (mean recall per psi over the kind's 1,000 queries; the median over queries of each query's
# median ms, or of its min ms; log-linear between psi points) and the counts at the same recalls (means over queries,
# log-linear). Variance components of the log, per arm: build (between seeds), constants (the re-timed opens' spread
# within a build beyond the fixed opens'), and residual (the fixed opens' spread within a build: the machine).
import csv, glob, json, math, os, re, statistics as st
from collections import defaultdict
import numpy as np

D = (os.path.expanduser("~") + "/code/liminal-leaves-env/studyA")
KINDS = {"text": (0, 1000), "image": (1000, 2000)}
TARGETS = [0.9, 0.95, 0.99]
MEASURES = ["median_ms", "min_ms", "touched", "full_reads", "visited"]


def per_open(path):
    g = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(path)):
        q = int(r["query"])
        for kind, (a, b) in KINDS.items():
            if a <= q < b:
                g[kind][float(r["psi"])].append(r)
    out = {}
    for kind, byp in g.items():
        pts = []
        for psi in sorted(byp):
            rs = byp[psi]
            pts.append((np.mean([float(r["recall"]) for r in rs]),
                        {m: (st.median([float(r[m]) for r in rs]) if m.endswith("ms") else np.mean([float(r[m]) for r in rs])) for m in MEASURES}))
        for t in TARGETS:
            for (r0, v0), (r1, v1) in zip(pts, pts[1:]):
                if r0 < t <= r1:
                    w = (t - r0) / (r1 - r0)
                    for m in MEASURES:
                        out[(kind, t, m)] = math.exp(math.log(max(v0[m], 1e-9)) + w * (math.log(max(v1[m], 1e-9)) - math.log(max(v0[m], 1e-9))))
                    break
    return out


def main():
    opens = defaultdict(dict)  # (arm, seed) -> {(mode, i): values}
    consts = defaultdict(list)
    for f in sorted(glob.glob(os.path.join(D, "*-s*-[rf][0-9].csv"))):
        m = re.match(r"(\w+)-s(\d)-([rf])(\d)\.csv", os.path.basename(f))
        arm, seed, mode, i = m.group(1), int(m.group(2)), m.group(3), int(m.group(4))
        opens[(arm, seed)][(mode, i)] = per_open(f)
        lg = f[:-4] + ".log"
        if mode == "r" and os.path.exists(lg):
            for line in open(lg):
                if line.startswith("[approx] measured constants "):
                    kv = re.findall(r"(\w+)=([-\d.e]+)", line.split(":")[0])
                    consts[(arm, seed)].append({k: float(v) for k, v in kv})
    lines = ["| arm | kind | recall | measure | mean | sd build | sd constants | sd residual (machine) | builds x opens |",
             "|---|---|---|---|---|---|---|---|---|"]
    for arm in sorted({a for a, _ in opens}):
        seeds = sorted(s for a, s in opens if a == arm)
        for kind in KINDS:
            for t in TARGETS:
                for m in MEASURES:
                    fixed_var, retime_var, means, n = [], [], [], 0
                    for s in seeds:
                        o = opens[(arm, s)]
                        lf = [math.log(v[(kind, t, m)]) for (md, _), v in o.items() if md == "f" and (kind, t, m) in v]
                        lr = [math.log(v[(kind, t, m)]) for (md, _), v in o.items() if md == "r" and (kind, t, m) in v]
                        if len(lf) > 1:
                            fixed_var.append(np.var(lf, ddof=1))
                        if len(lr) > 1:
                            retime_var.append(np.var(lr, ddof=1))
                        allv = lf + lr
                        if allv:
                            means.append(np.mean(allv))
                            n = len(allv)
                    if len(means) < 2 or not fixed_var:
                        continue
                    res = float(np.mean(fixed_var))
                    con = max(0.0, float(np.mean(retime_var)) - res) if retime_var else float("nan")
                    within = (res + (res + con)) / 2
                    build = max(0.0, float(np.var(means, ddof=1)) - within / n)
                    pct = lambda v: f"{100 * (math.exp(math.sqrt(v)) - 1):.1f}%"  # noqa: E731
                    mean = math.exp(np.mean(means))
                    lines.append(f"| {arm} | {kind} | {t} | {m} | {mean:,.3g} | {pct(build)} | {pct(con)} | {pct(res)} | {len(means)} x {n} |")
    print("\n".join(lines))
    print()
    print("Constants across the re-timed opens: coefficient of variation within a build (mean over builds) and between builds")
    print()
    print("| arm | constant | mean | CV within build | CV between builds |")
    print("|---|---|---|---|---|")
    for arm in sorted({a for a, _ in consts}):
        keys = [k for k, v in next(c for (a, _), c in consts.items() if a == arm)[0].items() if isinstance(v, (int, float))]
        for k in keys:
            per = [[float(c[k]) for c in cs] for (a, _), cs in consts.items() if a == arm]
            allv = [x for p in per for x in p]
            if not allv or np.mean(allv) == 0:
                continue
            within = np.mean([np.std(p, ddof=1) / np.mean(p) for p in per if len(p) > 1 and np.mean(p)])
            between = np.std([np.mean(p) for p in per], ddof=1) / np.mean(allv) if len(per) > 1 else float("nan")
            lines2 = f"| {arm} | {k} | {np.mean(allv):.4g} | {100 * within:.1f}% | {100 * between:.1f}% |"
            print(lines2)


main()
