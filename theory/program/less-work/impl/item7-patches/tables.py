# Item 7: RESULTS.md's tables from the runs' outputs (lw.py exact / time summaries, ident_thr.json, prof/*.json).
#   python3 tables.py  ->  out/tables.md
import glob, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TIM = "/home/user/liminal-data/bench/timings"
PROF = "/home/user/liminal-data/work/item7/prof"
SETS = [("item7-laion_pcby-n_s0", "text", "LAION 1M text"), ("item7-laion_pcby-n_s0", "image", "LAION 1M image"),
        ("item7-glove_pcby-n_s0", "item", "glove")]
ARMS = [("cut", "01 (CUT_AGAIN)"), ("buf", "04 (CAND_ALLOC)"), ("rcp", "05 (RCP_OFF)"), ("all", "all three")]
out = []

# identity
out += ["## Identity (queries with the same answer as the library, of 1,000, at every setting checked)", "",
        "| set | arm | exact knn10 / thr10 / thr100 | approximate k-NN, today's stop (psi) | approximate k-NN, one-price stop (gamma) | approximate threshold, ranks 10 / 100 (psi 1, 2, 4.5, 8) |",
        "|---|---|---|---|---|---|"]
thr = json.load(open(f"{HERE}/out/ident_thr.json")) if os.path.exists(f"{HERE}/out/ident_thr.json") else []
for ix, kind, nm in SETS:
    a = f"{TIM}/item7_ident_today_{ix}_{kind}.json"
    b = f"{TIM}/item7_ident_stop_{ix}_{kind}.json"
    if not os.path.exists(a):
        continue
    ia = json.load(open(a))["identity"]
    ib = json.load(open(b))["identity"] if os.path.exists(b) else {}
    t = [r for r in thr if r["index"] == ix and r["kind"] == kind]
    t = t[-1]["res"] if t else {}
    for lb, desc in ARMS:
        ex = " / ".join(f"{ia[f'{lb}|{kind}|{m}']['same']}" for m in ("knn10", "thr10", "thr100"))
        ap = ", ".join(f"{k.split('|')[2][6:]}: {v['same']}" for k, v in ia.items() if k.startswith(f"{lb}|") and "approx" in k)
        st = ", ".join(f"{k.split('|')[2][6:]}: {v['same']}" for k, v in ib.items() if k.startswith(f"{lb}|") and "approx" in k)
        th = ", ".join(f"{v['same']}" for k, v in t.items() if k.endswith(f"|{lb}"))
        out.append(f"| {nm} | {desc} | {ex} | {ap} | {st} | {th} |")

# cycles
C = dict(cut=0, tables=1, full=2, query=3, n_tables=4, n_units=5, n_index=6, choice=7)
out += ["", "## Each patch's own line, in cycles (PROF on; the arm without the patch minus the library, same queries, 5 passes interleaved)", "",
        "Per slot: the line's cycles a query in the library; the patch's saving on its line (arm minus library) in cycles a "
        "query, in cycles an index-path read (k-NN) or a table unit (05), and as a share of the library's whole query: "
        "median over passes [range]. 01 and 04 are on P_CUT (the read's prelude), 05 on P_TABLES.", "",
        "| set | reader | slot | patch | line, cyc a query (library) | saving, cyc a query | per read / unit | % of the query [range over passes] |",
        "|---|---|---|---|---|---|---|---|"]
for ix, kind, nm in SETS:
    for rd in ("today", "stop", "thr"):
        p = f"{PROF}/prof_{rd}_{ix}_{kind}.json"
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        for s in d["slots"]:
            b = np.array(d["sums"][f"base|{s[0]}|{s[1]}"], float) / d["nq"]
            for lb, desc in ARMS:
                x = np.array(d["sums"][f"{lb}|{s[0]}|{s[1]}"], float) / d["nq"]
                col = "tables" if lb == "rcp" else "cut"
                dif = x[:, C[col]] - b[:, C[col]]
                if lb == "all":
                    dif = x[:, C["cut"]] + x[:, C["tables"]] - b[:, C["cut"]] - b[:, C["tables"]]
                per = dif / (b[:, C["n_units"]] if lb == "rcp" else b[:, C["n_index"]]).clip(1e-9)
                pct = dif / b[:, C["query"]] * 100
                slot = f"{s[0]:g}" + ("" if s[1] is None else f" r{s[1]}")
                line = b[:, C[col]].mean() if lb != "all" else (b[:, C["cut"]] + b[:, C["tables"]]).mean()
                out.append(f"| {nm} | {rd} | {slot} | {desc} | {line:.0f} | {np.median(dif):.0f} | {np.median(per):.{1 if lb == 'rcp' else 0}f} | "
                           f"{np.median(pct):+.2f}% [{pct.min():+.2f}, {pct.max():+.2f}] |")

# time
out += ["", "## Wall time, all three together against the reader without them (lw.py time, today's stop, interleaved)", "",
        "| set | recall | psi | with / without item 7 [per-pass range] | passes kept / discarded (tolerance) |", "|---|---|---|---|---|"]
for ix, kind, nm in SETS:
    p = f"{TIM}/item7_time_{ix}_{kind}.json"
    if not os.path.exists(p):
        continue
    rec = json.load(open(p))
    s = json.load(open(f"{TIM}/item7_time_{ix}_{kind}_summary.json"))
    md = open(f"{TIM}/item7_time_{ix}_{kind}_summary.md").read()
    for x in s:
        if x["arm"] == "today7off" and x["ok"]:
            psi = [l.split("|")[4].strip() for l in md.splitlines() if l.startswith(f"| {kind} | {x['target']} | today |")][0]
            out.append(f"| {nm} | {x['target']} | {psi} | {1 / x['ratio']:.3f} [{1 / x['hi']:.3f}, {1 / x['lo']:.3f}] | "
                       f"{len(rec['passes'])} / {len(rec['discarded'])} ({rec['tol'] * 100:.0f}%) |")
os.makedirs(f"{HERE}/out", exist_ok=True)
open(f"{HERE}/out/tables.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
