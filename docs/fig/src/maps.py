"""Draws approx-knn-map.svg and approx-threshold-map.svg: the approximate queries run on random clusters in two
dimensions, closeness to q standing for score. python3 maps.py OUTDIR"""
import sys, math, random

F = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
T, S, B, G, A, L = "#1f2328", "#57606a", "#0969da", "#8c959f", "#d4a72c", "#d0d7de"
PSI, LOOK = 4.5, 8
KSEED = 19
TSEED = 3
SLACK = 50
REGIONS = [(170,240,140),(520,470,150),(560,120,90)]




MW, MH = 680, 560


# the stage that decided a row: (label, colour, dot radius); a row no stage read is drawn UNREAD
STAGES = [("the key", "#b6bdc5", 2.4), ("16 and 32 B", "#e3b341", 2.8), ("56 to 256 B", "#d4782c", 3.2), ("full vector", "#cf222e", 3.6)]
UNREAD = "#d8dde3"
# modelled half-widths of each stage's bound, in map units: the key's scales with the cluster, the levels' are fixed
KEY_W, DET_W, RAND_W = 0.9, 4, 0.8


def dot(w, r, st):
    _, col, rad = STAGES[st]
    w(f'  <circle cx="{r[0]:.1f}" cy="{r[1]:.1f}" r="{rad}" fill="{col}"/>')


def stage_legend(w, x, y, counts=None, stages=(0, 1, 2, 3), step=24, width=250):
    for st in stages:
        lab, col, rad = STAGES[st]
        w(f'  <circle cx="{x+14}" cy="{y-4}" r="{rad}" fill="{col}"/>')
        w(f'  <text x="{x+36}" y="{y}" font-size="12.5" fill="{T}">{lab}</text>')
        if counts is not None: w(f'  <text x="{x+width}" y="{y}" font-size="12.5" fill="{T}" text-anchor="end">{counts[st]} rows</text>')
        y += step
    return y


def threshold_stage(r, c, q, rt):
    """The first stage whose bound clears the threshold circle, with the modelled widths."""
    g = abs(dist(r, q) - rt)
    if g > KEY_W * max(c[2], c[3]): return 0
    if g > DET_W: return 1
    if g > RAND_W: return 2
    return 3


def clusters(seed, q, n=24, near=None):
    rnd = random.Random(seed)
    cl = [near] if near else []
    tries = 0
    while len(cl) < n and tries < 5000:
        tries += 1
        cx, cy = rnd.uniform(70, MW - 70), rnd.uniform(60, MH - 60)
        a = rnd.uniform(14, 34); b = rnd.uniform(7, a * 0.6); ang = rnd.uniform(0, math.pi)
        if math.hypot(cx - q[0], cy - q[1]) < 70: continue
        if any(math.hypot(cx - c[0], cy - c[1]) < 1.8 * (a + c[2]) for c in cl): continue
        cl.append((cx, cy, a, b, ang))
    rows = []
    for i, (cx, cy, a, b, ang) in enumerate(cl):
        for _ in range(14):
            z1, z2 = rnd.gauss(0, 1), rnd.gauss(0, 1)
            while z1 * z1 + z2 * z2 > 3.6: z1, z2 = rnd.gauss(0, 1), rnd.gauss(0, 1)
            u, v = z1 * a, z2 * b
            rows.append((cx + u * math.cos(ang) - v * math.sin(ang), cy + u * math.sin(ang) + v * math.cos(ang), i))
    return cl, rows


def spread(c, q):
    """sigma of the cluster's scores along q (its sd in the direction of q), the unit vector to q, the centre's distance."""
    cx, cy, a, b, ang = c
    ux, uy = q[0] - cx, q[1] - cy; d = math.hypot(ux, uy); ux /= d; uy /= d
    p = ux * math.cos(ang) + uy * math.sin(ang); r = -ux * math.sin(ang) + uy * math.cos(ang)
    return math.sqrt((a * p) ** 2 + (b * r) ** 2), (ux, uy), d


def dist(r, q): return math.hypot(r[0] - q[0], r[1] - q[1])


def knn(cl, rows, q, k, vis):
    """The approximate k-NN order and stop: key d - (delta + 3 rho) sigma, stop when the window's best
    d - (delta + psi rho) sigma is past the k-th best; delta, rho from the visible rows of the clusters read."""
    live = {r[2] for r in rows if vis(r)}
    sp = {i: spread(cl[i], q) for i in live}
    read, zs, against = [], [], {}
    delta, rho, kth = 0.0, 1.0, float('inf')
    while True:
        lam = delta + 3 * rho
        order = sorted((i for i in live if i not in read), key=lambda i: sp[i][2] - lam * sp[i][0])
        win = order[:LOOK]
        if not win: break
        if kth < float('inf') and min(sp[i][2] - (delta + PSI * rho) * sp[i][0] for i in win) > kth: break
        i = win[0]; read.append(i); against[i] = kth
        s, u, d = sp[i]
        zs += [(d - dist(r, q)) / s for r in rows if r[2] == i and vis(r)]
        if len(zs) >= 2:
            delta = sum(zs) / len(zs); rho = math.sqrt(max(sum(z * z for z in zs) / len(zs) - delta * delta, 0))
        ds = sorted(dist(r, q) for r in rows if r[2] in read and vis(r))
        kth = ds[k - 1] if len(ds) >= k else float('inf')
    found = sorted((r for r in rows if r[2] in read and vis(r)), key=lambda r: dist(r, q))[:k]
    true = sorted((r for r in rows if vis(r)), key=lambda r: dist(r, q))[:k]
    return read, win, kth, delta, rho, found, true, sp, against


def knn_stage(r, c, q, kb):
    """k-NN's index path: the key and the 16 and 32 B levels drop rows that cannot beat the k-th best the cluster is
    read against; every other row is scored from its stored vector (all of them before k rows are held)."""
    if kb == float('inf'): return 3
    g = dist(r, q) - kb
    if g > KEY_W * max(c[2], c[3]): return 0
    if g > DET_W: return 1
    return 3


def star(w, q):
    x, y = q
    pts = [(0, -9), (2.6, -3), (9, -3), (4, 1.5), (6, 8), (0, 4), (-6, 8), (-4, 1.5), (-9, -3), (-2.6, -3)]
    w(f'  <path d="M{" L".join(f"{x+a:.1f} {y+b:.1f}" for a, b in pts)} z" fill="{T}"/>')
    w(f'  <text x="{x-14}" y="{y+5}" font-size="13" font-style="italic" fill="{T}" text-anchor="end">q</text>')


def ellipse(w, c, fill, stroke, dash=False):
    cx, cy, a, b, ang = c
    d = ' stroke-dasharray="4 3"' if dash else ""
    w(f'  <ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{2*a:.1f}" ry="{2*b:.1f}" transform="rotate({math.degrees(ang):.1f} {cx:.1f} {cy:.1f})" fill="{fill}" stroke="{stroke}" stroke-width="1.2"{d}/>')


def reach(w, c, sp, mult, col, dotted=False):
    s, u, d = sp
    Ln = max(0.0, min(mult * s, d - 12))
    cx, cy = c[0], c[1]
    ex, ey = cx + u[0] * Ln, cy + u[1] * Ln
    da = ' stroke-dasharray="2 3"' if dotted else ""
    w(f'  <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{col}" stroke-width="1.6"{da}/>')
    if not dotted:
        px, py = -u[1] * 5, u[0] * 5
        w(f'  <line x1="{ex-px:.1f}" y1="{ey-py:.1f}" x2="{ex+px:.1f}" y2="{ey+py:.1f}" stroke="{col}" stroke-width="1.6"/>')
        w(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="3" fill="{col}"/>')


def badge(w, c, sp, n):
    s, u, d = sp
    lx, ly = c[0] - u[0] * 16, c[1] - u[1] * 16
    w(f'  <circle cx="{lx:.1f}" cy="{ly:.1f}" r="9" fill="{T}"/>')
    w(f'  <text x="{lx:.1f}" y="{ly+4:.1f}" font-size="11" font-weight="600" fill="#ffffff" text-anchor="middle">{n}</text>')


def knn_panel(w, cl, rows, q, k, vis, filtered, regions=()):
    read, win, kth, delta, rho, found, true, sp, against = knn(cl, rows, q, k, vis)
    print(f"knn {'filtered' if filtered else 'all'}: read {len(read)}, recall {len(set(found) & set(true))}/{k}, delta {delta:.2f}, rho {rho:.2f}", file=sys.stderr)
    w(f'  <rect x="0" y="0" width="{MW}" height="{MH}" rx="8" fill="#ffffff" stroke="{L}"/>')
    w(f'  <clipPath id="clip{len(regions)}"><rect x="0" y="0" width="{MW}" height="{MH}" rx="8"/></clipPath>')
    for x, y, rr in regions:
        w(f'  <circle clip-path="url(#clip{len(regions)})" cx="{x}" cy="{y}" r="{rr}" fill="#f3f8fd" stroke="#b6d4f2" stroke-dasharray="3 3"/>')
    for i, c in enumerate(cl):
        if i in read: ellipse(w, c, "#eef1f4", T)
        elif i in win: ellipse(w, c, "#ffffff", A, True)
        else: ellipse(w, c, "#ffffff", L)
    for r in rows:
        if not vis(r): w(f'  <circle cx="{r[0]:.1f}" cy="{r[1]:.1f}" r="2.2" fill="none" stroke="{L}"/>')
        elif r[2] not in read: w(f'  <circle cx="{r[0]:.1f}" cy="{r[1]:.1f}" r="2.2" fill="{UNREAD}"/>')
    for r in sorted((r for r in rows if vis(r) and r[2] in read), key=lambda r: knn_stage(r, cl[r[2]], q, against[r[2]])):
        dot(w, r, knn_stage(r, cl[r[2]], q, against[r[2]]))
    for i in read + win:
        reach(w, cl[i], sp[i], delta + PSI * rho, S if i in read else A)
    for n, i in enumerate(read): badge(w, cl[i], sp[i], n + 1)
    w(f'  <circle cx="{q[0]}" cy="{q[1]}" r="{kth:.1f}" fill="none" stroke="{B}" stroke-width="1.6" stroke-dasharray="6 4"/>')
    for r in found: w(f'  <circle cx="{r[0]:.1f}" cy="{r[1]:.1f}" r="6" fill="none" stroke="{B}" stroke-width="1.6"/>')
    star(w, q)
    return delta, rho


def legend_item(w, x, y, kind, lab, col=None):
    if kind == "read": w(f'  <ellipse cx="{x+14}" cy="{y-4}" rx="13" ry="8" fill="#eef1f4" stroke="{T}" stroke-width="1.2"/>')
    if kind == "win": w(f'  <ellipse cx="{x+14}" cy="{y-4}" rx="13" ry="8" fill="#ffffff" stroke="{A}" stroke-width="1.2" stroke-dasharray="4 3"/>')
    if kind == "rest": w(f'  <ellipse cx="{x+14}" cy="{y-4}" rx="13" ry="8" fill="#ffffff" stroke="{L}" stroke-width="1.2"/>')
    if kind == "in": w(f'  <ellipse cx="{x+14}" cy="{y-4}" rx="13" ry="8" fill="#ddf4ff" stroke="{B}" stroke-width="1.2"/>')
    if kind == "line": w(f'  <line x1="{x+2}" y1="{y-4}" x2="{x+26}" y2="{y-4}" stroke="{col}" stroke-width="1.6"/><line x1="{x+26}" y1="{y-9}" x2="{x+26}" y2="{y+1}" stroke="{col}" stroke-width="1.6"/>')
    if kind == "dots": w(f'  <line x1="{x+2}" y1="{y-4}" x2="{x+26}" y2="{y-4}" stroke="{G}" stroke-width="1.6" stroke-dasharray="2 3"/>')
    if kind == "found": w(f'  <circle cx="{x+14}" cy="{y-4}" r="6" fill="none" stroke="{B}" stroke-width="1.6"/>')
    if kind == "unread": w(f'  <circle cx="{x+14}" cy="{y-4}" r="2.2" fill="{UNREAD}"/>')
    if kind == "row": w(f'  <circle cx="{x+14}" cy="{y-4}" r="2.3" fill="{G}"/>')
    if kind == "hidden": w(f'  <circle cx="{x+14}" cy="{y-4}" r="2.2" fill="none" stroke="{G}"/>')
    if kind == "circle": w(f'  <line x1="{x+2}" y1="{y-4}" x2="{x+26}" y2="{y-4}" stroke="{B}" stroke-width="1.6" stroke-dasharray="6 4"/>')
    w(f'  <text x="{x+36}" y="{y}" font-size="12.5" fill="{T}">{lab}</text>')


def header(w, W, H, aria):
    w(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" font-family="{F}" aria-label="{aria}">')
    w(f'  <rect width="{W}" height="{H}" fill="#ffffff"/>')


def knn_figure(path):
    q, k = (330, 300), 5
    cl, rows = clusters(KSEED, q)
    regions = REGIONS
    vis_f = lambda r: any(math.hypot(r[0] - x, r[1] - y) < rr for x, y, rr in regions)
    W, H = 1420, 816
    o = []; w = o.append
    header(w, W, H, "Approximate k-NN drawn in two dimensions, closeness standing for score, without and with a visible set. Each cluster's line toward the query is how close its rows may come; the query reads clusters in order, keeps the k best rows found as a circle around the query, and stops when none of the next 8 clusters reaches inside it. With a visible set, clusters holding no visible row are never considered, and the lines are rescaled by how the visible rows read so far sit in their clusters.")
    w(f'  <text x="20" y="36" font-size="19" font-weight="600" fill="{T}">Approximate k-NN (k = {k}): read the clusters whose rows may come closest, stop when the next 8 cannot compete</text>')
    w(f'  <text x="20" y="60" font-size="13" fill="{S}">Drawn in two dimensions, closeness to q standing for score. The clusters, the order and the stop are computed, with ψ = 4.5.</text>')
    w(f'  <g transform="translate(20 110)">')
    d0, r0 = knn_panel(w, cl, rows, q, k, lambda r: True, False)
    w('  </g>')
    w(f'  <text x="20" y="98" font-size="15" font-weight="600" fill="{T}">Every row visible</text>')
    w(f'  <g transform="translate(720 110)">')
    delta, rho = knn_panel(w, cl, rows, q, k, vis_f, True, regions)
    w('  </g>')
    w(f'  <text x="720" y="98" font-size="15" font-weight="600" fill="{T}">A visible set: three regions of the map</text>')
    y = 700
    for x, kind, lab, col in [(20, "read", "read, numbered in reading order", None), (300, "win", "the next 8: σ computed, not read", None),
                              (580, "rest", "never priced", None), (760, "found", "the k best visible rows found", None),
                              (1040, "circle", "running k-th best", None)]:
        legend_item(w, x, y, kind, lab, col)
    y = 728
    for x, kind, lab, col in [(20, "line", "how close its rows may come: (δ + ψρ)σ toward q", S), (420, "unread", "row not read", None),
                              (560, "hidden", "row the viewer may not see", None)]:
        legend_item(w, x, y, kind, lab, col)
    w(f'  <text x="800" y="{y}" font-size="12.5" font-weight="600" fill="{T}">row decided by</text>')
    for x, st in [(910, 0), (1030, 1), (1170, 3)]:
        stage_legend(w, x, y, stages=(st,))
    w(f'  <text x="20" y="764" font-size="12.5" fill="{T}">σ is a cluster\'s spread along the direction of q. δ and ρ are the mean and spread, in units of σ, of how far the visible rows read so far sit toward q from their centres,</text>')
    w(f'  <text x="20" y="782" font-size="12.5" fill="{T}">here {d0:.2f} and {r0:.2f} on the left and {delta:.2f} and {rho:.2f} on the right. Clusters are read in order of (δ + 3ρ)σ, and a cluster with no visible row never enters the order. A cluster\'s</text>')
    w(f'  <text x="20" y="800" font-size="12.5" fill="{T}">key and 16 and 32 B levels drop the rows that cannot beat the k-th best it is read against, and the rest are scored from their vectors: every row of the first cluster, as no k-th best is held yet.</text>')
    w('</svg>')
    open(path, "w").write("\n".join(o) + "\n")


def threshold_figure(path):
    q, rt = (330, 300), 118
    cl, rows = clusters(TSEED, q, near=(352, 282, 7, 5, 0.6))
    sp = {i: spread(c, q) for i, c in enumerate(cl)}
    state = {}
    for i in range(len(cl)):
        ds = [dist(r, q) for r in rows if r[2] == i]
        lo, hi = min(ds) - SLACK, max(ds) + SLACK
        if hi <= rt: state[i] = "in"
        elif lo > rt: state[i] = "skip"
        elif sp[i][2] - PSI * sp[i][0] <= rt: state[i] = "read"
        else: state[i] = "priced"
    match = [r for r in rows if dist(r, q) <= rt]
    got = [r for r in match if state[r[2]] in ("in", "read")]
    print(f"threshold: matches {len(match)}, returned {len(got)}, read {sum(v == 'read' for v in state.values())}, priced {sum(v == 'priced' for v in state.values())}, in {sum(v == 'in' for v in state.values())}", file=sys.stderr)
    W, H = 1000, 600
    o = []; w = o.append
    header(w, W, H, "The approximate threshold query drawn in two dimensions, closeness standing for score. The threshold is a circle around the query. The support table takes in clusters wholly inside it and skips those wholly outside, unread; of the rest, a cluster is read only if its line toward the query, how close its rows may come, reaches the circle.")
    w(f'  <rect x="20" y="20" width="{MW}" height="{MH}" rx="8" fill="#ffffff" stroke="{L}"/>')
    w('  <g transform="translate(20 20)">')
    for i, c in enumerate(cl):
        st = state[i]
        if st == "in": ellipse(w, c, "#ddf4ff", B)
        elif st == "read": ellipse(w, c, "#eef1f4", T)
        elif st == "priced": ellipse(w, c, "#ffffff", A, True)
        else: ellipse(w, c, "#ffffff", L)
    w(f'  <circle cx="{q[0]}" cy="{q[1]}" r="{rt}" fill="none" stroke="{B}" stroke-width="1.6" stroke-dasharray="6 4"/>')
    counts = [0, 0, 0, 0]
    for r in rows:
        if state[r[2]] != "read": w(f'  <circle cx="{r[0]:.1f}" cy="{r[1]:.1f}" r="2.2" fill="{UNREAD}"/>')
        else: counts[threshold_stage(r, cl[r[2]], q, rt)] += 1
    for r in sorted((r for r in rows if state[r[2]] == "read"), key=lambda r: threshold_stage(r, cl[r[2]], q, rt)):
        dot(w, r, threshold_stage(r, cl[r[2]], q, rt))
    for r in match:
        if r not in got: w(f'  <circle cx="{r[0]:.1f}" cy="{r[1]:.1f}" r="6" fill="none" stroke="#cf222e" stroke-width="1.6"/>')
    for i, c in enumerate(cl):
        if state[i] in ("read", "priced"): reach(w, c, sp[i], PSI, S if state[i] == "read" else A)
    star(w, q)
    w('  </g>')
    x0 = 725
    w(f'  <text x="{x0}" y="44" font-size="17" font-weight="600" fill="{T}">Approximate threshold</text>')
    w(f'  <text x="{x0}" y="64" font-size="12" fill="{S}">closer to q is a higher score</text>')
    y = 100
    for kind, lab, col in [("in", "taken in by the support table", None), ("rest", "skipped by the support table", None),
                           ("read", "read, as the exact query reads it", None), ("win", "σ computed, not read", None),
                           ("line", "how close its rows may come: ψσ", S), ("circle", "the threshold t", None)]:
        legend_item(w, x0, y, kind, lab, col); y += 28
    y += 6
    w(f'  <text x="{x0}" y="{y}" font-size="12.5" font-weight="600" fill="{T}">a row in a read cluster, decided by</text>')
    y = stage_legend(w, x0, y + 24, counts)
    legend_item(w, x0, y, "unread", "not read"); w(f'  <text x="{x0+250}" y="{y}" font-size="12.5" fill="{S}" text-anchor="end">{len(rows) - sum(counts)} rows</text>')
    y += 22
    para = ["Of the clusters the support table leaves", "open, one is read only if its line reaches",
            "the circle. Every row returned matches;", "a match in a cluster not read is missed.", "Here none is.", "",
            "Drawn in two dimensions with ψ = 4.5; the", "clusters are computed, the bounds' widths", "modelled as in the exact map."]
    for i, l in enumerate(para):
        w(f'  <text x="{x0}" y="{y+12+i*17}" font-size="12.5" fill="{T if i < len(para) - 3 else S}">{l}</text>')
    w('</svg>')
    open(path, "w").write("\n".join(o) + "\n")


def exact_threshold_figure(path):
    q, rt = (330, 300), 118
    cl, rows = clusters(TSEED, q, near=(352, 282, 7, 5, 0.6))
    state, near = {}, {}
    for i in range(len(cl)):
        ds = [dist(r, q) for r in rows if r[2] == i]
        lo, hi = min(ds) - SLACK, max(ds) + SLACK
        near[i] = lo
        state[i] = "in" if hi <= rt else ("skip" if lo > rt else "open")
    stage = lambda r: threshold_stage(r, cl[r[2]], q, rt)
    n = [0, 0, 0, 0]; table = 0
    for r in rows:
        if state[r[2]] == "open": n[stage(r)] += 1
        else: table += 1
    print(f"exact threshold: rows {len(rows)}, support table {table}, stages {n}", file=sys.stderr)
    W, H = 1000, 600
    o = []; w = o.append
    header(w, W, H, "The exact threshold query drawn in two dimensions, closeness standing for score, on the same clusters as the approximate map. The support table takes in clusters wholly inside the threshold circle and skips those wholly outside, unread, and every other cluster is opened. Inside an opened cluster each row is decided by the first stage whose bound clears the circle: most by the key, fewer by the 16 and 32 byte levels, fewer still by the randomised levels, and only rows almost on the circle by their full vectors.")
    w(f'  <rect x="20" y="20" width="{MW}" height="{MH}" rx="8" fill="#ffffff" stroke="{L}"/>')
    w('  <g transform="translate(20 20)">')
    for i, c in enumerate(cl):
        st = state[i]
        if st == "in": ellipse(w, c, "#ddf4ff", B)
        elif st == "open": ellipse(w, c, "#eef1f4", T)
        else: ellipse(w, c, "#ffffff", L)
    w(f'  <circle cx="{q[0]}" cy="{q[1]}" r="{rt}" fill="none" stroke="{B}" stroke-width="1.6" stroke-dasharray="6 4"/>')
    for r in sorted(rows, key=lambda r: stage(r) if state[r[2]] == "open" else -1):
        if state[r[2]] != "open":
            w(f'  <circle cx="{r[0]:.1f}" cy="{r[1]:.1f}" r="2.2" fill="{UNREAD}"/>')
        else:
            dot(w, r, stage(r))
    for i, c in enumerate(cl):
        s_, u, d = spread(c, q)
        col = {"in": B, "open": S, "skip": "#b6bdc5"}[state[i]]
        reach(w, c, (1.0, u, d), d - near[i], col)
    star(w, q)
    w('  </g>')
    x0 = 725
    w(f'  <text x="{x0}" y="44" font-size="17" font-weight="600" fill="{T}">Exact threshold</text>')
    w(f'  <text x="{x0}" y="64" font-size="12" fill="{S}">closer to q is a higher score; the same</text>')
    w(f'  <text x="{x0}" y="80" font-size="12" fill="{S}">clusters as the approximate threshold map</text>')
    y = 112
    for kind, lab in [("in", "taken in by the support table"), ("rest", "skipped by the support table"), ("read", "opened"), ("circle", "the threshold t")]:
        legend_item(w, x0, y, kind, lab); y += 28
    legend_item(w, x0, y, "line", "how close its rows can come:", S)
    w(f'  <text x="{x0+36}" y="{y+16}" font-size="12.5" fill="{T}">the support table\'s guaranteed bound</text>')
    y += 44
    y += 8
    w(f'  <text x="{x0}" y="{y}" font-size="12.5" font-weight="600" fill="{T}">a row in an opened cluster, decided by</text>')
    y = stage_legend(w, x0, y + 26, n)
    legend_item(w, x0, y, "unread", "support table, unread")
    w(f'  <text x="{x0+250}" y="{y}" font-size="12.5" fill="{S}" text-anchor="end">{table} rows</text>')
    y += 34
    para = ["A cluster bounded wholly outside the circle", "is skipped, one bounded wholly inside is",
            "taken in, and every other is read. Inside,", "a row stops at the first stage whose bound",
            "clears the circle; only rows close to it go", "deep, and the answer is exact.", "",
            "Schematic: computed clusters, bound widths", "modelled to match the funnel's shares."]
    for i, l in enumerate(para):
        w(f'  <text x="{x0}" y="{y+i*17}" font-size="12.5" fill="{T if i < len(para) - 2 else S}">{l}</text>')
    w('</svg>')
    open(path, "w").write("\n".join(o) + "\n")


if __name__ == "__main__":
    knn_figure(f"{sys.argv[1]}/approx-knn-map.svg")
    threshold_figure(f"{sys.argv[1]}/approx-threshold-map.svg")
    exact_threshold_figure(f"{sys.argv[1]}/exact-threshold-map.svg")
