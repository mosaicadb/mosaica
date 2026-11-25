# Part 1's size of the prize: the reader run with cl_us and grp_us at 0 ("zero") or halved ("half") (cf.sh) against
# the library's constants (anatomy runs). For each: what the reader then does (clusters opened / read directly,
# groups, candidates, stored vectors), its measured time, and the time left once the fixed costs it pays are removed
# (zero) or halved (half): profiled query minus opening and group set-up (or minus half of them), scaled to the
# unprofiled time. The library's arm gives the "delete the lines" figure for comparison.
#   python3 prize.py   (reads out/anatomy_*.json and out/cf_*.json; writes out/prize_tables.md)
import json, os, subprocess, sys, tempfile, glob
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = ["open_prelude", "open_centre_q2w", "open_int_step", "open_width", "open_tables", "open_lvsetup", "open_runcl_other", "open_recycle"]
G = ["group_basis", "group_rot", "group_tabs"]
def summ(files):
    tmp = tempfile.mktemp(suffix=".json")
    subprocess.run([sys.executable, os.path.join(H, "scripts", "analyse.py"), *files, "--md", tmp + ".md", "--json", tmp], check=True, capture_output=True)
    return json.load(open(tmp))
rows = []
for idx, kind in [("glove_pc1000_s0", "item"), ("glove_pc2000_s0", "item"), ("laion_pc1000_s0", "text"), ("laion_pc2000_s0", "text"),
                  ("laion_pc1000_s0", "image"), ("laion_pc2000_s0", "image")]:
    arms = [("library", f"{H}/out/anatomy_{idx}_{kind}.json"), ("half", f"{H}/out/cf_half_{idx}_{kind}.json"), ("zero", f"{H}/out/cf_zero_{idx}_{kind}.json")]
    arms = [(a, f) for a, f in arms if os.path.exists(f)]
    for a, f in arms:
        s = list(summ([f]).values())[0]
        for t in sorted(s["targets"], key=float):
            T = s["targets"][t]
            c, n = T["c"], T["n"]
            q = c["query"]
            op, gr = sum(c[k] for k in O), sum(c[k] for k in G)
            tus = T["t_min_mean_us"]
            if a == "library":
                left = [(q - op - gr) / q, (q - (op + gr) / 2) / q]
            elif a == "zero":
                left = [(q - op - gr) / q]
            else:
                left = [(q - (op + gr) / 2) / q]
            rows.append((idx, kind, float(t), a, tus, n, op / q, gr / q, [x * tus for x in left]))
out = ["| index, queries | recall | constants | time µs (this machine) | opened / direct / groups | candidates / stored vectors | opening + group set-up, % | time left µs: fixed costs gone (zero) or halved (half); library row: gone / halved by deleting the lines |", "|---|---|---|---|---|---|---|---|"]
for idx, kind, t, a, tus, n, o, g, left in rows:
    out.append(f"| {idx.replace('_s0','')} {kind} | {t:.2f} | {a} | {tus:.0f} | {n['opened']:.1f} / {n['direct']:.1f} / {n['groups']:.1f} | {n['cands']:,.0f} / {n['full_reads']:,.0f} | {100*o:.0f} + {100*g:.0f} | " + " / ".join(f"{x:.0f}" for x in left) + " |")
open(f"{H}/out/prize_tables.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
