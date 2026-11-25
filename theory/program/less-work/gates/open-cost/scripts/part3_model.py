# Part 3 [model]: small-cell designs priced with this study's measured unit costs (u, one first-level row read) and
# the small-cells gate's counts. Anchor: the measured anatomy of LAION at 2,000 rows a cluster (text and image, recall
# 0.9 and 0.95; out/part1_summary.json); every design keeps today's stored vectors, groups, query set-up and spreads
# and changes centres + order, clusters opened, runs read, keys formed and candidates, by these rules:
#   candidates = today's (2,000 rows) / f(b), f(b) the gate's leave-out mu+psi*sigma row factor of b-row cells over
#     2,000-row clusters (LAION nested: text 0.9 2.6 / 3.4 at 125 / 31, 0.95 2.2 / 2.6; image 0.9 3.4 / 5.1,
#     0.95 2.9 / 4.0); flat cells x1.4 (125) / x1.6 (31) more (yahoo's flat over nested, leave-out); composed keys
#     (design b) /2.2 (yahoo, add G_lim raw against exact nested at 125; 31 assumed the same)
#   a candidate costs what it costs today (levels and candidate list over candidates, 3.5 to 5.5 u)
#   parents opened = today's opened x the gate's best-P parents over the flat order's (yahoo: 2.5 / 1.9 at 125, 3.7 /
#     3.9 at 31, recall 0.9 / 0.95); flat clusters read = today's opened x (2,000 / b) / f_flat(b)
#   runs read in parents = candidates / b; keys = parents opened x F (F = 2,000 / b, every cell of an opened parent)
#   centre scan + order: today's lines x K / 500, /4 with a stored level above them wherever K > 2,000 (chapter 6,
#     6.19: 3.6 to 10 times fewer centres at up to 5% more rows)
# Costs per occurrence (u): opening today O (Table 1C, 1,670 to 2,140 on LAION 2,000) or cheaper; a further run of an
# opened parent 300 (prelude + level set-up + run_cluster fixed, Table 1C); a key 8 (stored sub-centre: a centre score,
# Table 1C) or 0.2 (composed: a table entry and an add) plus 8 (an entry in the order, today's order line / K).
#   python3 part3_model.py out/part1_summary.json
import json, sys
SCALE = int(sys.argv[2]) if len(sys.argv) > 2 else 1
S = json.load(open(sys.argv[1]))
F_NEST = {("text", 0.9): {125: 2.6, 31: 3.4}, ("text", 0.95): {125: 2.2, 31: 2.6},
          ("image", 0.9): {125: 3.4, 31: 5.1}, ("image", 0.95): {125: 2.9, 31: 4.0}}
F_FLAT_X = {125: 1.4, 31: 1.6}
COMPOSED = 2.2
PAR = {0.9: {125: 2.5, 31: 3.7}, 0.95: {125: 1.9, 31: 3.9}}
C_RUN, C_KEY_STORED, C_KEY_COMP, C_ORD = 300.0, 8.0, 0.2, 8.0
V10 = {"text": 0.37, "image": 0.30}   # rows ~ N^v at a fixed cell size (proposal 08, 4.4, recall 0.95)
out = []
rows = []
for kind in ("text", "image"):
    for t in ("0.9", "0.95"):
        T = S[f"laion_pc2000_s0 {kind}"]["targets"][t]
        T1 = S[f"laion_pc1000_s0 {kind}"]["targets"][t]
        c, n, u = T["c"], T["n"], T["u_cyc"]
        U = lambda x: x / u
        cand_cost = U(c["open_cands"] + c["open_init"] + sum(v for k, v in c.items() if k.startswith("rows_l"))) / n["cands"]
        o_today = U(sum(c[k] for k in ["open_prelude", "open_centre_q2w", "open_int_step", "open_width", "open_tables", "open_lvsetup", "open_runcl_other", "open_recycle"])) / n["opened"]
        route = U(c["centres"] + c["order"])
        fixed = U(c["query"]) - route - o_today * n["opened"] - cand_cost * n["cands"]
        today = U(c["query"]); today1000 = T1["c"]["query"] / T1["u_cyc"]
        if SCALE == 10:
            today1000 = float('nan')
        best_flat = min(today, today1000)
        tt = float(t)
        grp = U(sum(c[k] for k in ["group_basis", "group_rot", "group_tabs"]))
        def price(name, b, cands, opened, runs, keys, ckey, route_x, copen):
            # at 10M (SCALE): rows, clusters, runs and keys x 10^v; centres x 10 (parents too: K0 = 5,000), with a stored
            # level above any scan of more than 2,000 centres (/4); groups set up x 1.5 (G = 76 by the rule)
            if SCALE == 10:
                g = 10 ** V10[kind]
                cands, opened, runs, keys = cands * g, opened * g, runs * g, keys * g
            route_x = route_x * SCALE
            # a stored level of centres above any scan of more than 2,000 centres: 4 times fewer scored (chapter 6, 6.19)
            if 500 * route_x > 2000:
                route_x /= 4
            r = route * route_x
            q = fixed + (0.5 * grp if SCALE == 10 else 0) + r + opened * copen + runs * crun + keys * (ckey + C_ORD) + cands * cand_cost
            return q
        for copen_lab, copen, crun in (("today's opening; a run 300 u", o_today, 300.0), ("today's opening; a run 50 u", o_today, 50.0), ("opening halved; a run 150 u", o_today / 2, 150.0), ("opening 300 u; a run 50 u", 300.0, 50.0)):
            res = {}
            # (a) flat b-row clusters, a stored level above them
            for b in (1000, 500, 125):
                f = {1000: 1.3 * 1.1, 500: (1.7 if tt == 0.9 else 1.5) * 1.3}.get(b) or F_NEST[(kind, tt)][b] * F_FLAT_X[b]
                cands = n["cands"] / f
                opened = n["opened"] * (2000 / b) / f
                res[f"(a) flat {b}"] = price("a", b, cands, opened, 0, 0, 0, 2000 / b, copen)
            # (b) composed residual-prefix cells and (c) nested sub-cells with stored sub-centres, in 2,000-row parents
            for b in (125, 31):
                f = F_NEST[(kind, tt)][b]
                for lab, ff, ck in (("(b) composed", f / COMPOSED, C_KEY_COMP), ("(c) sub-centres", f, C_KEY_STORED)):
                    cands = n["cands"] / ff
                    opened = n["opened"] * PAR[tt][b]
                    runs = max(cands / b - opened, 0)
                    keys = opened * 2000 / b
                    res[f"{lab} {b}"] = price("b", b, cands, opened, runs, keys, ck, 1.0, copen)
            if SCALE == 10:
                today = price("today", 2000, n["cands"], n["opened"], 0, 0, 0, 1.0, o_today)
            rows.append((kind, t, copen_lab, today, today1000, res))
for kind, t, lab, today, t1000, res in rows:
    best = today if SCALE == 10 else min(today, t1000)
    out.append(f"| LAION {kind} {t} | {lab} | {t1000:,.0f} / {today:,.0f} | " + " | ".join(f"{v:,.0f} ({best / v:.2f})" for v in res.values()) + " |")
hdr = f"| {SCALE}M rows, recall | opening priced at | today, u: 1,000 / 2,000 rows (measured) | " + " | ".join(rows[0][5].keys()) + " |"
print(hdr); print("|---" * (3 + len(rows[0][5])) + "|"); print("\n".join(out))
