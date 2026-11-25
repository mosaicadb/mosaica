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
    # inside run_cluster, the group's late rotation (get_rot, P_ROTLATE) and the group tables first built at a
    # randomised level (inside P_TABLES) are the group's: taken out of the opening (the deterministic levels' group
    # tables, built in open_cluster_st, are also in X_GTAB and not in P_TABLES, so this over-corrects by them: small)
    runcl_res = h("runcl_all") - g("init") - g("tables") - g("lvsetup") - lev - g("rotlate")
    open_lines = dict(prelude=h("vpre"), cands=h("cands"), centre_q2w=h("q2w"), int_step=h("enint"), width=h("width"),
                      tables=max(g("tables") - h("gtab"), 0.0), lvsetup=g("lvsetup"), init=g("init"), runcl_other=runcl_res,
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
        # categories and per-unit summaries
        CAT = dict(query_setup=["prep"], routing=["centres", "order", "spreads", "choice"],
                   group_setup=["group_basis", "group_rot", "group_tabs"],
                   opening=["open_prelude", "open_centre_q2w", "open_int_step", "open_width", "open_tables",
                            "open_lvsetup", "open_runcl_other", "open_recycle"],
                   per_row_prep=["open_cands", "open_init"], stored_vectors=["full_ix", "full_direct"])
        for t, T in s["targets"].items():
            c, n = T["c"], T["n"]
            T["cat"] = {k: sum(c[x] for x in v) for k, v in CAT.items()}
            T["cat"]["level_rows"] = sum(v for k, v in c.items() if k.startswith("rows_l"))
            T["per_open_u"] = T["cat"]["opening"] / max(n["opened"], 1e-9) / T["u_cyc"]
            T["per_open_us"] = T["cat"]["opening"] / max(n["opened"], 1e-9) / hz * 1e6
            T["per_open_lines_u"] = {k: c[k] / max(n["opened"], 1e-9) / T["u_cyc"] for k in CAT["opening"]}
            T["per_group_u"] = T["cat"]["group_setup"] / max(n["groups"], 1e-9) / T["u_cyc"]
            T["per_group_us"] = T["cat"]["group_setup"] / max(n["groups"], 1e-9) / hz * 1e6
            T["per_table_u"] = {l: n[f"ltab_cyc_l{l}"] / max(n[f"tables_l{l}"], 1e-9) / T["u_cyc"] for l in range(nl)}
            T["per_row_u"] = {l: c[f"rows_l{l}"] / max(n[f"enter_l{l}"], 1e-9) / T["u_cyc"] for l in range(nl)}
            T["init_per_row_u"] = c["open_init"] / max(n["cands"], 1e-9) / T["u_cyc"]
            T["vec_u"] = (c["full_ix"] + c["full_direct"]) / max(n["full_reads"], 1e-9) / T["u_cyc"]
            T["route_per_centre_u"] = c["centres"] / d["K"] / T["u_cyc"]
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
        for lab, f in [("category share of query: " + ", ".join(CAT) + ", level_rows", lambda T: " / ".join(f"{100 * v / T['c']['query']:.0f}" for v in T["cat"].values())),
                       ("opening per opened cluster (u; µs)", lambda T: f"{T['per_open_u']:.0f}; {T['per_open_us']:.1f}"),
                       ("  its lines (u)", lambda T: ", ".join(f"{k[5:]} {v:.0f}" for k, v in T["per_open_lines_u"].items())),
                       ("group set-up per group (u; µs)", lambda T: f"{T['per_group_u']:.0f}; {T['per_group_us']:.1f}"),
                       ("a cluster's table per level (u)", lambda T: ", ".join(f"{v:.0f}" for v in T["per_table_u"].values())),
                       ("row cost per level (u)", lambda T: ", ".join(f"{v:.2f}" for v in T["per_row_u"].values())),
                       ("init + candidate list per candidate (u)", lambda T: f"{T['init_per_row_u'] + T['c']['open_cands'] / max(T['n']['cands'], 1e-9) / T['u_cyc']:.2f}"),
                       ("stored vector read (u)", lambda T: f"{T['vec_u']:.1f}"),
                       ("centre score per centre (u)", lambda T: f"{T['route_per_centre_u']:.2f}")]:
            md.append(f"| {lab} | " + " | ".join(f(s["targets"][t]) for t in ts) + " |")
        md.append("| time unprofiled, mean of per-query minima (µs) | " + " | ".join(f"{s['targets'][t]['t_min_mean_us']:.0f}" for t in ts) + " |")
    if a.md:
        open(a.md, "w").write("\n".join(md) + "\n")
    else:
        print("\n".join(md))
    if a.json:
        json.dump(summ, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
