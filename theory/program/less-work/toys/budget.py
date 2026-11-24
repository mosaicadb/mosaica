import re, sys, math, glob, os
D = "/home/user/liminal/research/visit-order/results/stop-and-width/timing/"
dsets = ["bioclip2-768","laion-clip-512-normalized","yahoo-minilm-384-normalized","glove-100-angular",
         "inaturalist-resnet-2048-cosine","arxiv-nomic-768-normalized","landmark-dino-768-cosine","sift-128-euclidean"]
pat_a = re.compile(r"^(\S+)\s+adaptive\s+psi=([\d.]+):\s+([\d.]+)\s+(\d+) rows\s+([\d.]+) us.*visited ([\d.]+) direct ([\d.]+) index ([\d.]+) groups ([\d.]+) spreads (\d+)")
pat_s = re.compile(r"^(\S+)\s+spread\s+nprobe=(\d+):\s+([\d.]+)\s+(\d+) rows\s+([\d.]+) us")
def parse(f):
    A, S, head = {}, {}, None
    for ln in open(f):
        if head is None: head = ln.strip()
        m = pat_a.match(ln)
        if m:
            A.setdefault(m.group(1), []).append(tuple(float(x) for x in m.groups()[1:]))
        m = pat_s.match(ln)
        if m:
            S.setdefault(m.group(1), []).append(tuple(float(x) for x in m.groups()[1:]))
    return head, A, S
def interp(pts, target, ridx, cols):
    # pts sorted by dial; first crossing of recall >= target; log-linear in the columns against recall
    for i, p in enumerate(pts):
        if p[ridx] >= target:
            if i == 0 or p[ridx] == target: return [p[c] for c in cols], True
            q = pts[i-1]
            w = (target - q[ridx]) / (p[ridx] - q[ridx])
            out = []
            for c in cols:
                a, b = q[c], p[c]
                out.append(math.exp(math.log(max(a,1e-9)) * (1-w) + math.log(max(b,1e-9)) * w) if a > 0 and b > 0 else a*(1-w)+b*w)
            return out, False
    return None, False
build = sys.argv[1] if len(sys.argv) > 1 else "b87f151"
filt = sys.argv[2] if len(sys.argv) > 2 else "none"
for d in dsets:
    f = D + f"ab-knn-{d}-{build}.txt"
    if not os.path.exists(f): print(d, "missing"); continue
    head, A, S = parse(f)
    K = int(re.search(r"(\d+) clusters", head).group(1))
    print(f"## {d} [{build}, {filt}] {head}")
    for r in (0.9, 0.95, 0.99):
        a, _ = interp(A.get(filt, []), r, 1, [0,2,3,4,5,6,7,8])
        s, _ = interp(S.get(filt, []), r, 1, [0,2,3])
        if a:
            print(f"  recall {r}: adaptive psi {a[0]:.2f} rows {a[1]:,.0f} us {a[2]:,.0f} clusters {a[3]:.1f} of {K} (direct {a[4]:.1f}, index {a[5]:.1f}) groups {a[6]:.1f} spreads {a[7]:.0f}", end="")
        else: print(f"  recall {r}: adaptive -", end="")
        if s: print(f" | spread fixed nprobe {s[0]:.1f} rows {s[1]:,.0f} us {s[2]:,.0f}" + (f" | fixed/adaptive rows {s[1]/a[1]:.2f}" if a else ""))
        else: print(" | spread -")
