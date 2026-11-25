# Part 2 (b, c): how much of a fixed cost is cold memory. Each query profiled twice back to back
# (profile_approx2): the first call as anatomy.py sees it (cold), the second with whatever the first left in cache
# (warm: the group's basis, rotations, centre tables, codes). The per-group and per-opening lines of both, in u of the
# cold call. Same answers both times, so the counts are equal and only the cycles differ.
#   python3 warm.py IDX DATA KIND PSI OUT.json [--nq 300]
import argparse, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse import comps
from anatomy import load

ap = argparse.ArgumentParser()
ap.add_argument("idx"); ap.add_argument("data"); ap.add_argument("kind"); ap.add_argument("psi", type=float); ap.add_argument("out")
ap.add_argument("--nq", type=int, default=300)
a = ap.parse_args()
import pyliminal
ix = pyliminal.Index(a.idx, core=None)
Q, T = load(a.data, a.kind, ix.dim)
for q in Q[-100:]:
    ix.knn_approx(q, 10, a.psi)
acc = [None, None]
for q in Q[:a.nq]:
    for k in range(2):
        cyc, cyx, lcyc, enter, blocks, din, dout, misc, hz = ix.profile_approx2(q, 10, a.psi)
        v = [np.array(x, float) for x in (cyc, cyx, lcyc, enter, misc)]
        acc[k] = v if acc[k] is None else [x + y for x, y in zip(acc[k], v)]
res = dict(index=a.idx, kind=a.kind, psi=a.psi, nq=a.nq)
for k, lab in enumerate(("cold", "warm")):
    cyc, cyx, lcyc, enter, misc = [x / a.nq for x in acc[k]]
    r = dict(cyc=cyc.tolist(), cyx=cyx.tolist(), lcyc=lcyc.tolist(), enter=enter.tolist(), misc=misc.tolist())
    c, n, u, nl = comps(r)
    res[lab] = dict(c=c, n=n, u=u)
u = res["cold"]["u"]
def line(lab, keys, per):
    return {k: sum(res[k]["c"][x] for x in keys) / max(res[k]["n"].get(per, 1.0), 1e-9) / u for k in ("cold", "warm")}
G = ["group_basis", "group_rot", "group_tabs"]
O = ["open_prelude", "open_centre_q2w", "open_int_step", "open_width", "open_tables", "open_lvsetup", "open_runcl_other"]
out = {}
for lab, keys, per in [("group set-up", G, "groups"), ("  basis product", ["group_basis"], "groups"), ("  rotation", ["group_rot"], "groups"),
                       ("  group tables", ["group_tabs"], "groups"), ("opening", O, "opened")] + [("  " + k[5:], [k], "opened") for k in O] + \
                      [("level rows", [f"rows_l{l}" for l in range(nl)], "cands"), ("stored vectors", ["full_ix", "full_direct"], "full_reads"),
                       ("centre scores", ["centres"], "visited"), ("query (per query)", ["query"], "one")]:
    out[lab] = line(lab, keys, per)
res["lines_u"] = out
res["u_warm_over_cold"] = res["warm"]["u"] / u
json.dump(res, open(a.out, "w"), indent=1)
print(os.path.basename(a.idx), a.kind, a.psi, "u warm/cold %.2f" % res["u_warm_over_cold"])
for k, v in out.items():
    print(f"  {k:22s} cold {v['cold']:10.1f}  warm {v['warm']:10.1f}  warm/cold {v['warm'] / max(v['cold'], 1e-9):.2f}")
