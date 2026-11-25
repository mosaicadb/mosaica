# The anatomy tables from anatomy.py's outputs: per query, each component in microseconds (THIS MACHINE, profiled)
# and in units of one first-level row read u = lcyc[0] / enter[0] of the same run; per opened cluster, the opening's
# lines. Interpolated to recall targets between the two psi of the grid that bracket them (linear in recall,
# geometric in the quantity), as the harness does.
#
#   python3 analyse.py OUT1.json [OUT2.json ...] [--md TABLES.md] [--json SUMMARY.json]
import argparse, json, math, os
import numpy as np

PH = dict(anchor=0, cut=1, basis=2, rot=3, clsetup=4, tables=5, repack=6, decode=7, bounds=8, full=9, init=10, plan=11,
          spread=12, runcl=13, cluster=14, query=15, merge=16, compact=17, lvsetup=18, gpost=19, c_tables=20,
          c_units=21, c_tsurv=22, c_tsmall=23, rotlate=24, order=25, c_spreads=26, c_direct=27, c_index=28,
          c_groups=29, choice=30, c_visited=31)
PX = dict(vpre=0, cands=1, q2w=2, enint=3, gtab=4, width=5, recyc=6, rtab=7, fullix=8, c_cands=9, c_fullix=10,
          visitix=11, prep=12, c_opened=13, getgq=14, runcl_all=15)
TARGETS = [0.9, 0.95]


def comps(r):
    """One psi's components: cycles per query, and counts."""
    c, x, lc, en = r["cyc"], r["cyx"], r["lcyc"], r["enter"]
    g = lambda k: c[PH[k]]
    h = lambda k: x[PX[k]]
    nl = len(lc) - 1
    ltab = x[16:16 + nl]
    nltab = x[24:24 + nl]
    lev = sum(lc[:nl])
    runcl_res = h("runcl_all") - g("init") - g("tables") - g("lvsetup") - lev
    open_lines = dict(prelude=h("vpre"), cands=h("cands"), centre_q2w=h("q2w"), int_step=h("enint"), width=h("width"),
                      tables=g("tables") - 0.0, lvsetup=g("lvsetup"), init=g("init"), runcl_other=runcl_res,
                      recycle=h("recyc"))
    out = dict(
        prep=h("prep"),
        centres=g("plan"), order=g("order"), spreads=g("spread"), choice=g("choice"),
        group_basis=g("basis") + g("gpost"), group_rot=g("rot") + g("rotlate"), group_tabs=h("gtab"),
        **{"open_" + k: v for k, v in open_lines.items()},
        **{f"rows_l{l}": lc[l] for l in range(nl)},
        full_ix=h("fullix"), full_direct=g("full") - h("fullix"),
    )
    out["query"] = g("query")
    out["unaccounted"] = out["query"] - sum(v for k, v in out.items() if k != "query")
    cnt = dict(opened=h("c_opened"), cands=h("c_cands"), direct=g("c_direct"), index=g("c_index"),
               visited=g("c_visited"), groups=r["misc"][3], spreads=g("c_spreads"), full_reads=r["misc"][0],
               full_ix=h("c_fullix"), touched=r["misc"][1], tables=g("c_tables"),
               **{f"enter_l{l}": en[l] for l in range(nl + 1)}, **{f"tables_l{l}": nltab[l] for l in range(nl)},
               **{f"ltab_cyc_l{l}": ltab[l] for l in range(nl)})
    u = lc[0] / max(en[0], 1)
    return out, cnt, u, nl


def interp(rows, key, target):
    rs = sorted(rows, key=lambda r: r["psi"])
    for a, b in zip(rs, rs[1:]):
        if a["recall"] <= target <= b["recall"]:
            f = (target - a["recall"]) / max(b["recall"] - a["recall"], 1e-12)
            va, vb = key(a), key(b)
            if va > 0 and vb > 0:
                return math.exp(math.log(va) + f * (math.log(vb) - math.log(va)))
            return va + f * (vb - va)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()
    md, summ = [], {}
    for fn in a.files:
        d = json.load(open(fn))
        rows = d["rows"]
        for r in rows:
            r["_c"], r["_n"], r["_u"], nl = comps(r)
        name = f"{os.path.basename(d['index'])} {d['kind']}"
        hz = np.median([r["hz"] for r in rows])
        s = dict(name=name, K=d["K"], hz=hz, mc=d["measured_costs"], targets={})
        for t in TARGETS:
            if interp(rows, lambda r: r["_u"], t) is None:
                continue
            u = interp(rows, lambda r: r["_u"], t)
            keys = list(rows[0]["_c"].keys())
            cv = {k: interp(rows, lambda r, k=k: max(r["_c"][k], 1e-9), t) for k in keys}
            nv = {k: interp(rows, lambda r, k=k: max(r["_n"][k], 1e-9), t) for k in rows[0]["_n"]}
            tm = interp(rows, lambda r: r["t_min_mean_us"], t)
            tmean = interp(rows, lambda r: r["t_mean_us"], t)
            s["targets"][t] = dict(u_cyc=u, u_us=u / hz * 1e6, c=cv, n=nv, t_min_mean_us=tm, t_mean_us=tmean)
        summ[name] = s
        # markdown
        md.append(f"\n### {name} (K = {d['K']})\n")
        ts = sorted(s["targets"])
        if not ts:
            md.append("no target bracketed\n")
            continue
        md.append("| component | " + " | ".join(f"µs @{t} | u @{t} | % @{t}" for t in ts) + " |")
        md.append("|---" * (1 + 3 * len(ts)) + "|")
        keys = list(s["targets"][ts[0]]["c"].keys())
        for k in keys:
            cells = []
            for t in ts:
                T = s["targets"][t]
                v = T["c"][k]
                cells.append(f"{v / hz * 1e6:.1f} | {v / T['u_cyc']:.0f} | {100 * v / T['c']['query']:.1f}")
            md.append(f"| {k} | " + " | ".join(cells) + " |")
        cells = []
        for t in ts:
            T = s["targets"][t]
            cells.append(f"{T['u_us'] * 1e3:.2f} ns | | ")
        md.append("| unit u (first-level row) | " + " | ".join(cells) + " |")
        md.append("")
        md.append("| count | " + " | ".join(f"@{t}" for t in ts) + " |")
        md.append("|---" * (1 + len(ts)) + "|")
        for k in s["targets"][ts[0]]["n"]:
            md.append(f"| {k} | " + " | ".join(f"{s['targets'][t]['n'][k]:.1f}" for t in ts) + " |")
        md.append("| time unprofiled, mean of per-query minima (µs) | " + " | ".join(f"{s['targets'][t]['t_min_mean_us']:.0f}" for t in ts) + " |")
    if a.md:
        open(a.md, "w").write("\n".join(md) + "\n")
    else:
        print("\n".join(md))
    if a.json:
        json.dump(summ, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
