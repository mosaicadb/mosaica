import re, math, sys
F = "/home/user/liminal/research/visit-order/hierarchy/layered/results/kernel_tables.md"
secs, cur = {}, None
for ln in open(F):
    if ln.startswith("### "):
        m = re.match(r"### (\w+), visible set (\S+) ", ln)
        cur = (m.group(1), m.group(2)) if m else None
        if cur: secs[cur] = {}
        continue
    if cur and ln.startswith("| ") and not ln.startswith("| psi") and not ln.startswith("|---"):
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        psi, mode, rec, cl, gr = float(c[0]), c[1], float(c[2]), float(c[3]), float(c[4])
        lv = [float(x.replace(",", "")) for x in c[5].split("/")]
        sv = float(c[6].replace(",", ""))
        mb = [float(x) for x in c[7].split("/")]
        tot = float(c[8])
        secs[cur].setdefault(mode, []).append((psi, rec, cl, gr, lv, sv, mb, tot))
def li(a, b, w, log=True):
    if log and a > 0 and b > 0: return math.exp(math.log(a)*(1-w) + math.log(b)*w)
    return a*(1-w) + b*w
want = sys.argv[1:] or ["none"]
for (ds, vs), modes in secs.items():
    if vs not in want: continue
    print(f"## {ds}, {vs}")
    for mode, pts in modes.items():
        for r in (0.9, 0.95, 0.99):
            for i, p in enumerate(pts):
                if p[1] >= r:
                    if i == 0: q, w = p, 1.0
                    else:
                        q = pts[i-1]; w = (r - q[1]) / (p[1] - q[1])
                    nl = min(len(q[4]), len(p[4]))
                    lv = [li(q[4][j], p[4][j], w) for j in range(nl)]
                    mb = [li(q[6][j], p[6][j], w) for j in range(4)]
                    print(f"  {mode:24s} r {r}: psi {li(q[0],p[0],w,False):.2f} clusters {li(q[2],p[2],w):.1f} groups {li(q[3],p[3],w):.1f} levels {' / '.join(f'{x:,.0f}' for x in lv)} vectors {li(q[5],p[5],w):,.0f} MB codes/vec/grp/tab {' / '.join(f'{x:.2f}' for x in mb)} total {li(q[7],p[7],w):.2f}")
                    break
            else:
                print(f"  {mode:24s} r {r}: -")
