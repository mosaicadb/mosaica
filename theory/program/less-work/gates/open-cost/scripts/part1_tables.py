# Part 1's tables for RESULTS.md, from analyse.py's summary (python3 analyse.py out/anatomy_*.json --json S.json):
# per index, query kind and recall, (A) each component in u, µs (this machine) and % of the query; (B) the counts
# behind them; (C) the fixed costs per occurrence. Where an index reads no row on the index path (glove at 1,000 rows
# a cluster reads every cluster directly) u cannot be measured in the run: u is then the median u (in cycles) of the
# same dataset's other runs, marked *.
#   python3 part1_tables.py S.json
import json, sys
import numpy as np
S = json.load(open(sys.argv[1]))
ucyc_by_data = {}
for name, s in S.items():
    for t, T in s["targets"].items():
        if T["n"]["opened"] >= 1:
            ucyc_by_data.setdefault(name.split("_")[0], []).append(T["u_cyc"])
COMP = [("centre scores", ["centres"]), ("order", ["order"]), ("spreads", ["spreads"]), ("path choice", ["choice"]),
        ("group set-up", ["group_basis", "group_rot", "group_tabs"]),
        ("opening", ["open_prelude", "open_centre_q2w", "open_int_step", "open_width", "open_tables", "open_lvsetup", "open_runcl_other", "open_recycle"]),
        ("candidates", ["open_cands", "open_init"]), ("level rows", None), ("stored vectors", ["full_ix", "full_direct"]),
        ("query set-up", ["prep"]), ("unattributed", ["unaccounted"])]
rowsA, rowsB, rowsC = [], [], []
for name, s in S.items():
    hz = s["hz"]
    for t in sorted(s["targets"], key=float):
        T = s["targets"][t]
        c, n = T["c"], T["n"]
        star = ""
        u = T["u_cyc"]
        if n["opened"] < 1:
            u = float(np.median(ucyc_by_data[name.split("_")[0]]))
            star = "*"
        q = c["query"]
        vals = []
        for lab, keys in COMP:
            v = sum(val for k, val in c.items() if k.startswith("rows_l")) if keys is None else sum(c[k] for k in keys)
            vals.append(v)
        nm = name.replace("_s0", "").replace("_pc", " ")
        rowsA.append(f"| {nm} | {float(t):.2f} | {T['t_min_mean_us']:.0f} | {q / u:,.0f}{star} | " +
                     " | ".join(f"{v / u:,.0f} / {v / hz * 1e6:.0f} / {100 * v / q:.0f}" for v in vals) + " |")
        nl = len([k for k in n if k.startswith("enter_l")]) - 1
        rows = ", ".join(f"{n[f'enter_l{l}']:,.0f}" for l in range(nl))
        rowsB.append(f"| {nm} | {float(t):.2f} | {n['visited']:.1f} | {n['opened']:.1f} | {n['direct']:.1f} | {n['groups']:.1f} | {n['cands']:,.0f} | {rows} | {n['full_reads']:,.0f} ({n['full_ix']:,.0f} from the index path) |")
        gb, gr, gt = (c[k] / max(n["groups"], 1e-9) / u for k in ("group_basis", "group_rot", "group_tabs"))
        per_tab = ", ".join(f"{v:.0f}" for v in T["per_table_u"].values())
        lines = T["per_open_lines_u"]
        rowsC.append(f"| {nm} | {float(t):.2f} | {u / hz * 1e9:.1f}{star} | " +
                     (f"{T['per_open_u'] * T['u_cyc'] / u:,.0f} ({T['per_open_us']:.1f})" if n['opened'] >= 1 else "–") + " | " +
                     (", ".join(f"{lines[k] * T['u_cyc'] / u:.0f}" for k in ["open_prelude", "open_centre_q2w", "open_int_step", "open_width", "open_tables", "open_lvsetup", "open_runcl_other"]) if n['opened'] >= 1 else "–") + " | " +
                     (f"{(gb + gr + gt):,.0f} ({T['per_group_us']:.1f}): {gb:,.0f} + {gr:,.0f} + {gt:,.0f}" if n['groups'] >= 0.5 else "–") + " | " +
                     (per_tab if n['opened'] >= 1 else "–") + f" | {T['vec_u'] * T['u_cyc'] / u:.1f} | {T['route_per_centre_u'] * T['u_cyc'] / u:.2f} |")
print("**Table 1A. Components of a query: u / µs (this machine) / % of the profiled query.**\n")
print("| index (rows a cluster), queries | recall | time µs, unprofiled (this machine) | query, u | " + " | ".join(l for l, _ in COMP) + " |")
print("|---" * (4 + len(COMP)) + "|")
print("\n".join(rowsA))
print("\n**Table 1B. Counts per query.**\n")
print("| index, queries | recall | clusters visited | opened (index path) | read directly | groups set up | candidates | rows entering level 0, 1, … | stored vectors |")
print("|---" * 9 + "|")
print("\n".join(rowsB))
print("\n**Table 1C. Fixed costs per occurrence, u (µs, this machine).**\n")
print("| index, queries | recall | u, ns | opening a cluster | its lines: prelude (sorted range), centre products, integer step, width, tables, level set-up, run_cluster fixed | group set-up: basis product + rotation + group tables | a cluster's table per level | stored vector | centre score |")
print("|---" * 9 + "|")
print("\n".join(rowsC))
