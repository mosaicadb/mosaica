"""Markdown tables of evaluate.py's results.   usage: python3 -I tables.py results/*.json > results/tables.md"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import codes  # noqa: E402


def total(row, n, t="0.95", depth="D"):
    if row["label"].startswith("int8"):
        return dict(row["cost"])
    sv = codes.survivors_cost(row[t][depth], n - row["info"].get("r", 0))
    return {k: row["cost"].get(k, 0) + sv.get(k, 0) for k in set(row["cost"]) | {"int8_bytes"}}


def at999(row, n):
    """Modelled ns (low, high) with D999 survivors in place of D."""
    tot = total(row, n, depth="D999")
    return codes.price(tot, 0), codes.price(tot, 1)


# the low rates, with a fast-scan nibble byte as cheap as an int8 byte (a sensitivity, not a measurement)
PARITY = dict(codes.RATES, nib_B=(codes.RATES["int8_B"][0],) * 2)


def us(x):
    return f"{x / 1e3:.1f}"


def family(label):
    return label.split(" ")[0]


def main():
    heads = []
    for path in sys.argv[1:]:
        R = json.load(open(path))
        for sname, S in R["subsets"].items():
            full = S["rows"][0]
            assert full["label"] == "int8 full scan"
            title = f"{R['name']}" + ("" if sname == "all" else f", {sname} queries")
            print(f"\n### {title} (K {R['K']:,}, n {R['n']}, N {R['N']:,}, {S['nq']} queries)\n")
            ex = S["exact"]
            print(f"Exact order (stored int8 centres, key mu + 3 sigma): m = {ex['0.95']['m']:.1f} clusters and "
                  f"{ex['0.95']['rows']:,.0f} rows to recall 0.95, {ex['0.9']['m']:.1f} and {ex['0.9']['rows']:,.0f} "
                  f"to 0.9 [measured]. Full int8 scan of the centres: {full['0.95']['bytes'] / 1e6:.2f} MB, "
                  f"{us(full['0.95']['ns_low'])} to {us(full['0.95']['ns_high'])} us [modelled].\n")
            print("| first stage | B / centre | score error (share of between-centre variance) | D / K, 0.95 | D / K, 0.9 "
                  "| bytes, 0.95 (MB) | centre stage, 0.95 (us) [modelled] | / full scan | rows / exact, 0.95 | rows / exact, 0.9 "
                  "| 99.9%: D / K, 0.95 | 99.9%: centre stage (us) | 99.9%: rows / exact |")
            print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
            fl = full["0.95"]["ns_low"]
            fh = full["0.95"]["ns_high"]
            for row in S["rows"]:
                lab = row["label"]
                c = row["cost"]
                if lab.startswith("sketch"):
                    Bc = row["info"]["r"]
                elif lab.startswith("int8"):
                    Bc = R["n"]
                else:
                    Bc = int(lab.split()[1])
                a, b = row["0.95"], row["0.9"]
                t9 = at999(row, R["n"])
                rr = lambda x: "-" if x["rows_ratio"] is None else f"{x['rows_ratio']:.3f}"
                print(f"| {lab} | {Bc} | {row['err_rel']:.3f} | {a['share']:.3f} | {b['share']:.3f} | {a['bytes'] / 1e6:.2f} "
                      f"| {us(a['ns_low'])} - {us(a['ns_high'])} | {a['ns_low'] / fl:.2f} - {a['ns_high'] / fh:.2f} "
                      f"| {rr(a)} | {rr(b)} | {a['D999'] / R['K']:.3f} | {us(t9[0])} - {us(t9[1])} "
                      f"| {'-' if a.get('rows_ratio999') is None else format(a['rows_ratio999'], '.3f')} |")
            # the best of each family at 0.95 by modelled time (low rates)
            best = {}
            for row in S["rows"][1:]:
                if "(float)" in row["label"]:
                    continue
                f = family(row["label"])
                if f not in best or row["0.95"]["ns_low"] < best[f]["0.95"]["ns_low"]:
                    best[f] = row
            heads.append((title, R["K"], fl, fh, best, R["n"], S["rows"]))
    print("\n### Headline: the cheapest of each family at recall 0.95 (modelled time, low - high rates, and its D / K)\n")
    fams = ["sketch", "ours", "pq4", "pq8"]
    print("| data | K | full int8 scan (us) | " + " | ".join(fams) + " |")
    print("|---|---|---|" + "---|" * len(fams))
    for title, K, fl, fh, best, n, rows in heads:
        cells = []
        for f in fams:
            r = best.get(f)
            if r is None:
                cells.append("-")
                continue
            a = r["0.95"]
            cells.append(f"{r['label']}: {us(a['ns_low'])} - {us(a['ns_high'])} (D/K {a['share']:.2f})")
        print(f"| {title} | {K:,} | {us(fl)} - {us(fh)} | " + " | ".join(cells) + " |")
    sensitivity(heads)
    breakeven(heads)
    rows_spread(sys.argv[1:])



def sensitivity(heads):
    print("\n### Sensitivity: the cheapest of each family, low rates, 99% and 99.9% depths, and with a nibble byte priced "
          "as an int8 byte (parity)\n")
    fams = ["sketch", "ours", "pq4", "pq8"]
    print("| data | K | full scan | " + " | ".join(f"{f}: 99% / 99.9% / parity 99.9%" for f in fams) + " |")
    print("|---|---|---|" + "---|" * len(fams))
    for title, K, fl, fh, best, n, rows in heads:
        cells = []
        for f in fams:
            cand = [r for r in rows if r["label"].split(" ")[0] == f and "(float)" not in r["label"]]
            if not cand:
                cells.append("-")
                continue
            b99 = min(cand, key=lambda r: codes.price(total(r, n), 0))
            b999 = min(cand, key=lambda r: codes.price(total(r, n, depth="D999"), 0))
            bp = min(cand, key=lambda r: codes.price(total(r, n, depth="D999"), 0, PARITY))
            short = lambda r: r["label"].replace(" (", "/").replace(")", "").replace(f + " ", "")
            cells.append(f"{us(codes.price(total(b99, n), 0))} ({short(b99)}) / {us(codes.price(total(b999, n, depth='D999'), 0))} "
                         f"({short(b999)}) / {us(codes.price(total(bp, n, depth='D999'), 0, PARITY))} ({short(bp)})")
        print(f"| {title} | {K:,} | {us(fl)} | " + " | ".join(cells) + " |")



def compact(paths):
    """One table per dataset, rows = partitions (or query kinds), in the shape of layered.md section 6's sketch table:
    today's sketch (r = 32) and the cheapest of each family by modelled time (low rates, 99% depth)."""
    groups = {}
    for path in paths:
        R = json.load(open(path))
        groups.setdefault(R["name"].split("-S")[0], []).append(R)
    fams = ["sketch", "ours", "pq4", "pq8"]
    for g, Rs in groups.items():
        print(f"\n#### {g}\n")
        print("| K (queries) | full int8 scan, us | sketch r = 32 (today's rule) | " +
              " | ".join(f"cheapest {f}" for f in fams) + " |")
        print("|---|---|---|" + "---|" * len(fams))
        for R in sorted(Rs, key=lambda R: -R["K"]):
            n = R["n"]
            for sname, S in R["subsets"].items():
                rows = S["rows"]
                full = rows[0]

                def cell(r):
                    a = r["0.95"]
                    t = total(r, n)
                    t9 = total(r, n, depth="D999")
                    lab = r["label"].replace("sketch ", "").replace("ours ", "").replace("pq4 ", "").replace("pq8 ", "")
                    rr = "-" if a["rows_ratio"] is None else f"{a['rows_ratio']:.3f}"
                    return (f"{lab}: D/K {a['share']:.3f}, {us(codes.price(t, 0))} - {us(codes.price(t, 1))} us, rows x{rr}; "
                            f"99.9%: D/K {a['D999'] / R['K']:.3f}, {us(codes.price(t9, 0))} us")
                sk = next(r for r in rows if r["label"] == "sketch r=32")
                cells = []
                for f in fams:
                    cand = [r for r in rows if r["label"].split(" ")[0] == f and "(float)" not in r["label"]]
                    cells.append(cell(min(cand, key=lambda r: codes.price(total(r, n), 0))))
                lab = f"{R['K']:,}" + ("" if sname == "all" else f" ({sname})")
                print(f"| {lab} | {us(full['0.95']['ns_low'])} - {us(full['0.95']['ns_high'])} | {cell(sk)} | " + " | ".join(cells) + " |")


def breakeven(heads):
    """The fast-scan rate per code byte at which the cheapest setting of our code costs what the cheapest sketch costs
    (low rates otherwise), at the 99% and 99.9% depths: below it our code wins."""
    print("\n### Break-even fast-scan rate: ns per byte of 4-bit code at which our best setting ties the best sketch "
          "(all other rates low)\n")
    print("| data | K | 99% | 99.9% |")
    print("|---|---|---|---|")
    for title, K, fl, fh, best, n, rows in heads:
        cells = []
        for dep in ("D", "D999"):
            sk = min(codes.price(total(r, n, depth=dep), 0) for r in rows
                     if r["label"].startswith("sketch") and "(float)" not in r["label"])
            x, lab = 0.0, "-"
            for r in rows:
                if not r["label"].startswith("ours"):
                    continue
                t = total(r, n, depth=dep)
                nb = t.pop("nib_bytes")
                v = (sk - codes.price(t, 0)) / nb
                if v > x:
                    x, lab = v, r["label"].replace("ours ", "")
            cells.append(f"{x:.3f} ({lab})")
        print(f"| {title} | {K:,} | " + " | ".join(cells) + " |")


def rows_spread(paths):
    """Rows read to recall 0.95 through the survivors, against the exact order: the spread over every first stage
    (int8 and float sketches left out) and every partition, all queries."""
    import statistics
    r99, r999 = [], []
    for path in paths:
        R = json.load(open(path))
        for row in R["subsets"]["all"]["rows"]:
            if row["label"].startswith("int8") or "(float)" in row["label"]:
                continue
            a = row["0.95"]
            if a["rows_ratio"] is not None:
                r99.append(a["rows_ratio"])
            if a.get("rows_ratio999") is not None:
                r999.append(a["rows_ratio999"])
    print("\n### Rows read to recall 0.95 through the survivors, against the exact order (every setting, every partition, all queries)\n")
    print("| depth | settings | median | 90th percentile | largest |")
    print("|---|---|---|---|---|")
    for name, v in (("99%", r99), ("99.9%", r999)):
        q = statistics.quantiles(v, n=10)
        print(f"| {name} | {len(v)} | {statistics.median(v):.4f} | {q[8]:.4f} | {max(v):.4f} |")


if __name__ == "__main__":
    if sys.argv[1] == "--compact":
        compact(sys.argv[2:])
    else:
        main()
