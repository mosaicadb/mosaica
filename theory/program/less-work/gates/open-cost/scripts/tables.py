# Compact Part 1 tables for RESULTS.md from anatomy outputs (via analyse.py's summary).
#   python3 tables.py out/anatomy_*.json > out/part1_tables.md
import json, subprocess, sys, os, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
files = sys.argv[1:]
tmp = tempfile.mktemp(suffix=".json")
subprocess.run([sys.executable, os.path.join(HERE, "analyse.py"), *files, "--md", tmp + ".md", "--json", tmp], check=True)
S = json.load(open(tmp))
CATS = ["routing", "group_setup", "opening", "per_row_prep", "level_rows", "stored_vectors"]
print("| index, queries | recall | time µs (u = ns) | opened / direct / groups | candidates / vectors | " +
      " / ".join(CATS) + " (% of query) | opening a cluster: u (µs) | group set-up: u (µs) | opening's lines, u: centre products, integer step, width, tables, level set-up, run_cluster fixed, prelude |")
print("|---|---|---|---|---|---|---|---|---|")
for name, s in S.items():
    for t, T in sorted(s["targets"].items()):
        n, c = T["n"], T["c"]
        cat = T["cat"]
        q = c["query"]
        L = T["per_open_lines_u"]
        lines = ", ".join(f"{L[k]:.0f}" for k in ["open_centre_q2w", "open_int_step", "open_width", "open_tables", "open_lvsetup", "open_runcl_other", "open_prelude"])
        print(f"| {name} | {float(t):.2f} | {T['t_min_mean_us']:.0f} ({T['u_us'] * 1e3:.1f}) | {n['opened']:.1f} / {n['direct']:.1f} / {n['groups']:.1f} | "
              f"{n['cands']:.0f} / {n['full_reads']:.0f} | " + " / ".join(f"{100 * cat[k] / q:.0f}" for k in CATS) +
              f" | {T['per_open_u']:.0f} ({T['per_open_us']:.1f}) | {T['per_group_u']:.0f} ({T['per_group_us']:.1f}) | {lines} |")
print()
print("Per-unit costs (u): rows by level, a cluster's table by level, a stored vector, a centre score, per candidate (item scale, thresholds, list):")
print()
for name, s in S.items():
    for t, T in sorted(s["targets"].items()):
        print(f"- {name} @{float(t):.2f}: rows {', '.join(f'{v:.1f}' for v in T['per_row_u'].values())}; tables "
              f"{', '.join(f'{v:.0f}' for v in T['per_table_u'].values())}; vector {T['vec_u']:.1f}; centre {T['route_per_centre_u']:.2f}; "
              f"candidate {T['init_per_row_u'] + T['c']['open_cands'] / max(T['n']['cands'], 1e-9) / T['u_cyc']:.2f}")
