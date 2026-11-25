# The fixed count against the stop, from study_region_order's logs: per dataset, set and rule, the rows to recall
# 0.9/0.95/0.98/0.99 of reading the same number of clusters for every query (the rule's order read past the true ten)
# over the rows of the rule's own stop (psi swept). Below 1: the fixed count reads fewer rows to that recall.
# usage: python3 -I fixed_table.py LOG... [--rules "SC frozen [d999606],SC running, stream at doublings"]
import argparse
import os
import re

ap = argparse.ArgumentParser()
ap.add_argument("logs", nargs="+")
ap.add_argument("--rules", default="mu+z(1,v)sigma [f528836];SC frozen [d999606];SC running, stream at doublings")
ap.add_argument("--sets", default="none,random-1,random-25,region-1,region-25")
a = ap.parse_args()
rules = a.rules.split(";")
sets = a.sets.split(",")


def rows(cells):
    out = []
    for c in cells:
        m = re.match(r"^<?(\d+)/", c)
        out.append(None if c == "-" or not m or c.startswith("<") else float(m.group(1)))
    return out


for log in a.logs:
    name = os.path.basename(log).split(".")[0]
    table, cur, sec = {}, None, None
    for line in open(log):
        m = re.match(r"^== \S+ (\S+): rows/clusters", line)
        if m:
            cur = m.group(1)
            continue
        if line.startswith("  fixed count:"):
            sec = "fixed"
            continue
        if line.startswith("  with the stop"):
            sec = "stop"
            continue
        if line.startswith("  order alone:"):
            sec = "alone"
            continue
        if line.startswith("check ") or not line.startswith("    "):
            continue
        body = line[4:].rstrip("\n")
        rule, rest = body[:35].strip(), body[35:]
        cells = rest.split("|")[0].split()
        table[(cur, sec, rule)] = rows(cells)
    print(f"## {name}: fixed count over the stop, rows to recall 0.9/0.95/0.98/0.99")
    for st in sets:
        parts = []
        for r in rules:
            f, s = table.get((st, "fixed", r)), table.get((st, "stop", r))
            if not f or not s:
                continue
            parts.append(r.split(" [")[-1].rstrip("]").replace("SC running, stream at doublings", "pooled") + " " +
                         "/".join("-" if x is None or y is None else f"{x / y:.2f}" for x, y in zip(f, s)))
        print(f"{st:<10} " + " | ".join(parts))
