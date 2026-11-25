"""Compact tables from study_region_order's log: per visible set and rule, rows to recall 0.9/0.95/0.98/0.99 by the
order alone and with the stop (a leading < where the smallest psi already passes the recall), and each as a ratio to a reference rule. Usage: table.py LOG [--ref NAME] [--clusters]"""
import re, sys

log = sys.argv[1]
ref = sys.argv[sys.argv.index("--ref") + 1] if "--ref" in sys.argv else "mu+3sigma"
clusters = "--clusters" in sys.argv
blocks, cur, mode = {}, None, None
for line in open(log):
    m = re.match(r"== \S+ (\S+): rows", line)
    if m:
        cur = blocks.setdefault(m.group(1), {"order": {}, "stop": {}})
        continue
    if cur is None or line.startswith("check"):
        continue
    if "order alone" in line:
        mode = "order"
    elif "with the stop" in line:
        mode = "stop"
    elif line.startswith("    ") and mode:
        name, rest = line[4:38].strip(), line[38:].split("|")[0].split()
        at = re.search(r"at psi [\d.]+: recall ([\d.]+) rows (\d+) clusters ([\d.]+)", line)
        cells = []
        for c in rest:
            m = re.match(r"(<?)(\d+)/([\d.]+)", c)
            cells.append((float(m.group(2)), float(m.group(3)), m.group(1)) if m else None)
        cur[mode][name] = cells + [None] * (4 - len(cells))
        if at:
            cur.setdefault("at", {})[name] = at.groups()

i = 1 if clusters else 0
fmt = lambda c: "-" if c is None else f"{c[2]}{c[i]:.0f}"
for fname, b in blocks.items():
    print(f"\n{fname} ({'clusters' if clusters else 'rows'} to recall 0.9/0.95/0.98/0.99; in brackets over {ref})")
    for mode in ("order", "stop"):
        print(f"  {'order alone' if mode == 'order' else 'with the stop'}")
        base = b[mode].get(ref)
        for name, cells in b[mode].items():
            ratio = "/".join("-" if c is None or base is None or base[j] is None else f"{c[i] / base[j][i]:.2f}" for j, c in enumerate(cells))
            at = b.get("at", {}).get(name) if mode == "stop" else None
            tail = f"  psi 4.5: recall {at[0]} rows {at[1]} clusters {at[2]}" if at else ""
            print(f"    {name:<34} {'/'.join(fmt(c) for c in cells):<28} [{ratio}]{tail}")
