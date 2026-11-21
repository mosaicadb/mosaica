"""Across datasets: each rule's rows to recall 0.9/0.95/0.98/0.99 over a reference rule's, per visible set, from
study_region_order's logs (the replay) or study_region_probe's (the library's own reads).
With --clusters the clusters read stand for the rows.
Usage: summary.py [--probe] [--order] [--ref NAME] [--abs] [--clusters] LOG_DIR NAME..."""
import re, sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if "--ref" in sys.argv:
    ref = sys.argv[sys.argv.index("--ref") + 1]
    args.remove(ref)
else:
    ref = None
probe, order, absolute = "--probe" in sys.argv, "--order" in sys.argv, "--abs" in sys.argv
ci = 2 if "--clusters" in sys.argv else 0
logdir, names = args[0], args[1:]
ref = ref or ("as built [d999606]" if probe else "SC frozen [d999606]")
cell = re.compile(r"(<?)(\d+)/([\d.]+)")
at = re.compile(r"at psi [\d.]+: recall ([\d.]+) rows (\d+) clusters ([\d.]+)")
data = {}  # set -> rule -> dataset -> (cells, at)
for ds in names:
    cur, mode = None, None
    for line in open(f"{logdir}/{ds}{'-probe' if probe else ''}.log"):
        if probe:
            if not line.startswith("probe "):
                continue
            s, rule, rest = line[6:16].strip(), line[17:43].strip(), line[43:]
        else:
            m = re.match(r"== \S+ (\S+): rows", line)
            if m:
                cur = m.group(1)
                continue
            if "order alone" in line:
                mode = "order"
            elif "with the stop" in line:
                mode = "stop"
            if cur is None or not line.startswith("    ") or mode != ("order" if order else "stop"):
                continue
            s, rule, rest = cur, line[4:38].strip(), line[38:]
        cells = [(float(m.group(2)), m.group(1), float(m.group(3))) for m in cell.finditer(rest.split("|")[0])]
        cells += [None] * (4 - len(cells))
        a = at.search(rest)
        data.setdefault(s, {}).setdefault(rule, {})[ds] = (cells, a.groups() if a else None)

for s, rules in data.items():
    print(f"\n### {s}\n")
    print("| Rule | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(names))
    for rule, by in rules.items():
        out = []
        for ds in names:
            if ds not in by:
                out.append("")
                continue
            cells, a = by[ds]
            base = rules.get(ref, {}).get(ds, ([None] * 4, None))[0]
            if any(c and c[1] for c in cells) or all(c is None for c in cells):
                # the smallest psi already passes: the default psi's rows instead
                out.append(f"psi 4.5: {a[1]} rows, recall {a[0]}" if a else "-")
            elif absolute or rule == ref:
                out.append("/".join("-" if c is None else f"{c[ci]:.0f}" for c in cells))
            else:
                out.append("/".join("-" if c is None or b is None or b[1] else f"{c[ci] / b[ci]:.2f}" for c, b in zip(cells, base)))
        print(f"| {rule} | " + " | ".join(out) + " |")
