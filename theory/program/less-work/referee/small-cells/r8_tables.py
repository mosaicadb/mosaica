# Referee: F5's tables from the JSON outputs of r3, r5 (with R5_SPREAD=1) and r7 and from the gate's out/lo_all.csv.
#   python3 r8_tables.py
import json, os, csv
import numpy as np
from rcommon import OUT
LO = "/home/user/liminal/theory/program/less-work/gates/small-cells/out/lo_all.csv"
flat = {}
for r in csv.DictReader(open(LO)):
    if (r["seed"], r["arrangement"], r["keys"]) == ("0", "flat", "leaveout"):
        flat[(r["dataset"], r["kind"], int(r["size"]), float(r["recall"]))] = (float(r["rows_mupsi"]), float(r["cells_mupsi"]), float(r["rows_mu"]))
print("### rows at recall 0.9 (0.95): parents, flat cells, and nested cells with coded sub-centres\n")
print("| corpus, queries, rows a cell | parents whole: μ; μ + ψσ | flat 500: leave-out μ + ψσ | flat 250 | leave-out exact sub-centre: no spread; + ψσ_parent | 256-bit code: no spread; + ψσ_parent | 128-bit code: no spread; + ψσ_parent | parents' μ + ψσ over the 256-bit code with spread | flat 500 over it |")
print("|---|---|---|---|---|---|---|---|---|")
for d, k, b in (("yahoo", "item", 31), ("yahoo", "item", 125), ("laion", "image", 31), ("laion", "image", 125), ("laion", "text", 31), ("laion", "text", 125)):
    f = f"{OUT}/r7_{d}_{k}_{b}.json"
    if not os.path.exists(f):
        continue
    R = json.load(open(f)); K = R["keys"]
    pm, pp = R["parents_mu"], R["parents_mupsi"]
    f5 = flat[(d, k, 500, 0.9)]; f5b = flat[(d, k, 500, 0.95)]; f2 = flat[(d, k, 250, 0.9)]; f2b = flat[(d, k, 250, 0.95)]
    def cell(kn):
        r = K[kn]; return f"{r[0]:,.0f}; {r[1]:,.0f} ({r[4]:,.0f}; {r[5]:,.0f})"
    c = K["256-bit code"]
    print(f"| {d} {k} {b} | {pm['0.9'][0]:,.0f}; {pp['0.9'][0]:,.0f} ({pm['0.95'][0]:,.0f}; {pp['0.95'][0]:,.0f}) | {f5[0]:,.0f} ({f5b[0]:,.0f}) | {f2[0]:,.0f} ({f2b[0]:,.0f}) |"
          f" {cell('leave-out exact mean')} | {cell('256-bit code')} | {cell('128-bit code')} | {pp['0.9'][0] / c[1]:.2f} ({pp['0.95'][0] / c[5]:.2f}) | {f5[0] / c[1]:.2f} ({f5b[0] / c[5]:.2f}) |")
print("\n### parents opened\n")
print("| corpus, queries, rows a cell | flat order of parents: parents read | lazy reader, 256-bit codes: rows, parents opened, keys formed | best-P reader, 256-bit codes with the parent's spread: rows at P = 6 / 8 / 12 / 16 / 24 / all |")
print("|---|---|---|---|")
for d, k, b in (("yahoo", "item", 31), ("yahoo", "item", 125), ("laion", "image", 31), ("laion", "image", 125), ("laion", "text", 31)):
    f3 = f"{OUT}/r3_{d}_{k}.json"; f5 = f"{OUT}/r5_{d}_{k}_{b}_spread.json"; f7 = f"{OUT}/r7_{d}_{k}_{b}.json"
    if not (os.path.exists(f5) and os.path.exists(f7)):
        continue
    lz = ""
    if os.path.exists(f3):
        R3 = json.load(open(f3))
        if str(b) in R3:
            c = [x for x in R3[str(b)]["codes"] if x["words"] == 256 and x["bits"] == 256][0]
            lz = f"{c['lazy_rows']:,.0f}, {c['lazy_parents']:.0f}, {c['lazy_keys']:,.0f}"
    C = {x[0]: x[1] for x in json.load(open(f5))["curves"]["256-bit code, 256 words a sub-vector"]}
    Ps = sorted(C); allP = Ps[-1]
    pp = json.load(open(f7))["parents_mupsi"]["0.9"]
    print(f"| {d} {k} {b} | {pp[1]:.1f} | {lz} | " + " / ".join("–" if C[P] != C[P] else f"{C[P]:,.0f}" for P in (6, 8, 12, 16, 24, allP)) + " |")
print("\n### the count with an opening, a run and the centre scan priced (recall 0.9; seed 0; every nested key with the parent's spread; one key formed = one row)\n")
print("Costs in candidate rows. A flat cell read is an opening. A nested reader pays an opening per parent opened, a run per cell read and a row per key formed. "
      "A centre scored costs 4 rows. Three treatments of the scan: left out on both sides; counted, with a stored level above any partition of more than 2,000 centres "
      "(a quarter of them scored, the open-cost study's assumption); counted with no such level. Each cell: best flat size and its total; nested total (P); nested over flat.\n")
print("| corpus, queries | nested design | opening, run | scan left out: flat; nested; ratio | scan with a stored level: flat; nested; ratio | scan with no level: flat; nested; ratio |")
print("|---|---|---|---|---|---|")
def best(curve, c_open, c_run, c_key=1.0):
    cand = [(rw + c_open * P + c_key * kf + c_run * cr, P, rw, cr, kf) for P, rw, kf, cr in curve if rw == rw]
    return min(cand)
C_C = 4.0
for d, k in (("yahoo", "item"), ("laion", "image"), ("laion", "text")):
    J = {}
    for b in (31, 125):
        f5 = f"{OUT}/r5_{d}_{k}_{b}_spread.json"
        if os.path.exists(f5):
            J[b] = json.load(open(f5))
    if 31 not in J:
        continue
    fl = {int(b): v for b, v in J[31]["flat"].items()}
    K1 = fl[2000][2]
    for b, kn, lab in ((31, "256-bit code, 256 words a sub-vector", "31 rows, 256-bit code"), (31, "leave-out exact mean", "31 rows, leave-out exact sub-centre"),
                       (125, "256-bit code, 256 words a sub-vector", "125 rows, 256-bit code"), (125, "leave-out exact mean", "125 rows, leave-out exact sub-centre")):
        if b not in J:
            continue
        for c_open, c_run in ((130, 0), (130, 11), (400, 11), (400, 65)):
            t = best(J[b]["curves"][kn], c_open, c_run)
            cells = []
            for mode in ("none", "level", "flat"):
                def scan(K):
                    return 0.0 if mode == "none" else C_C * (K / 4 if (mode == "level" and K > 2000) else K)
                bf = min((v[0] + c_open * v[1] + scan(v[2]), bb) for bb, v in fl.items())
                tn = t[0] + scan(K1)
                cells.append(f"{bf[1]}: {bf[0]:,.0f}; {tn:,.0f} (P = {t[1]}); {tn / bf[0]:.2f}")
            print(f"| {d} {k} | {lab} | {c_open}, {c_run} | " + " | ".join(cells) + " |")

print("\n### the same count, ratios only: nested total over the best flat size's total (scan left out / scan with a stored level above flat centres / scan with no level)\n")
SC = ((130, 0), (130, 11), (400, 11), (400, 65))
print("| corpus, queries | nested design | " + " | ".join(f"opening {a}, run {b}" for a, b in SC) + " | best flat size (rows a cell) in those twelve counts |")
print("|---|---|" + "---|" * (len(SC) + 1))
for d, k in (("yahoo", "item"), ("laion", "image"), ("laion", "text")):
    J = {}
    for b in (31, 125):
        f5 = f"{OUT}/r5_{d}_{k}_{b}_spread.json"
        if os.path.exists(f5):
            J[b] = json.load(open(f5))
    if 31 not in J:
        continue
    fl = {int(b): v for b, v in J[31]["flat"].items()}
    K1 = fl[2000][2]
    for b, kn, lab in ((31, "256-bit code, 256 words a sub-vector", "31 rows, 256-bit code"), (31, "256-bit code, 16 words a sub-vector", "31 rows, 256-bit code, 16-word tables"),
                       (31, "leave-out exact mean", "31 rows, exact sub-centre (leave-out), a key priced as one row"),
                       (125, "256-bit code, 256 words a sub-vector", "125 rows, 256-bit code"), (125, "leave-out exact mean", "125 rows, exact sub-centre (leave-out), a key priced as one row")):
        if b not in J:
            continue
        cells = []; sizes = set()
        for c_open, c_run in SC:
            t = best(J[b]["curves"][kn], c_open, c_run)
            rr = []
            for mode in ("none", "level", "flat"):
                def scan(K):
                    return 0.0 if mode == "none" else C_C * (K / 4 if (mode == "level" and K > 2000) else K)
                bf = min((v[0] + c_open * v[1] + scan(v[2]), bb) for bb, v in fl.items())
                rr.append(f"{(t[0] + scan(K1)) / bf[0]:.2f}"); sizes.add(bf[1])
            cells.append(" / ".join(rr) + f" (P = {t[1]})")
        print(f"| {d} {k} | {lab} | " + " | ".join(cells) + f" | {min(sizes):,} to {max(sizes):,} |")
