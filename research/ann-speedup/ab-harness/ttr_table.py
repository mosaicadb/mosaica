# Time-to-recall table from ab.sh outputs: per dataset and filter, the geomean (range) of B/A at recall 0.9 / 0.95 / 0.99
# over the runs ab-<ds>-1.txt and -2.txt, the 15-cell geomean, and cells worse than 1.10. usage: python3 ttr_table.py DIR
import re, sys, math, glob
d = sys.argv[1]
DS = ["yahoo-minilm-384-normalized", "laion-clip-512-normalized", "arxiv-nomic-768-normalized", "inaturalist-resnet-2048-cosine", "glove-100-angular"]
F = ["none", "random-1", "random-25", "region-1", "region-25"]
gm = lambda xs: math.exp(sum(map(math.log, xs)) / len(xs))
def parse(p):
    out, f = {}, None
    for line in open(p):
        m = re.match(r"-- (\S+)", line)
        if m: f = m.group(1)
        if "time to recall (A / B ms" in line and f:
            out[f] = {float(a): float(b) for a, b in re.findall(r"(0\.\d+): [\d.]+ / [\d.]+ ms x([\d.]+)", line)}
    return out
allds = {}
for ds in DS:
    runs = [parse(p) for p in sorted(glob.glob(f"{d}/ab-{ds}-[12].txt"))]
    if not runs: continue
    row, cells = [], []
    for f in F:
        v = [r[f][t] for r in runs for t in (0.9, 0.95, 0.99) if f in r and t in r[f]]
        row.append(f"{gm(v):.2f} ({min(v):.2f}-{max(v):.2f})" if v else "-")
        cells += v
    per_run = [gm([r[f][t] for f in F for t in (0.9, 0.95, 0.99) if f in r and t in r[f]]) for r in runs]
    allds[ds] = gm(cells)
    print(f"| {ds.split('-')[0]} | " + " | ".join(row) + f" | **{gm(cells):.3f}** ({' / '.join(f'{x:.3f}' for x in per_run)}) |")
four = [allds[x] for x in DS[:4] if x in allds]
print(f"4-ds geomean {gm(four):.3f}; with glove {gm(list(allds.values())):.3f}")
# cells worse than 1.10 at 0.8-0.99
for ds in DS:
    for p in sorted(glob.glob(f"{d}/ab-{ds}-[12].txt")):
        r = parse(p)
        bad = [(f, t, x) for f in F if f in r for t, x in r[f].items() if x > 1.10]
        if bad: print(p.split('/')[-1], bad)
