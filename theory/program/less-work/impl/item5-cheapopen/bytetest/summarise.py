"""Tables of the level-0 byte test from the bench's JSON lines (l0-bytetest out=...).

usage: python3 -I summarise.py run.jsonl [run2.jsonl ...]

Per (isa, rows, regime): each arm's level-0 block cycles a row (median over passes), init cycles a row, the ratio of
its blocks and of blocks + init to `lib` (per pass the median visit; median over passes of the within-pass ratio, with the quartiles over passes), and the added
cost of an opening that reads `rows` rows at level 0, against the arm's control (`copy` for the kernel variants, `t0`
for the threshold ones: the same code without the constant), in two units:
  bench u  = the `lib` arm's block cycles a row in the same regime (today's scan, unprofiled);
  study u  = 14.0 cycles (6.7 ns at the 2.1 GHz TSC: the open-cost study's u on LAION 2,000, profiled reader),
             the unit of its "900 to 1,400 u saved per opening".
"""
import json
import sys

STUDY_U = 14.0
ORDER = ["lib", "copy", "i32", "s32", "i16", "s16", "t0", "t32", "t16", "st16", "st20"]
CTRL = {"i32": "copy", "s32": "copy", "i16": "copy", "s16": "copy", "t32": "t0", "t16": "t0"}


def main():
    rows = []
    for f in sys.argv[1:]:
        rows += [json.loads(l) for l in open(f) if l.startswith("{")]
    keys = sorted({(r["isa"], r["rows"], r["regime"]) for r in rows}, key=lambda k: (k[0], k[1], ["hot", "l3", "dram"].index(k[2])))
    for k in keys:
        rs = {r["arm"]: r for r in rows if (r["isa"], r["rows"], r["regime"]) == k}
        lib = rs["lib"]
        print(f"\n### {k[0]}, {k[1]} rows, {k[2]}  (lib: blocks {lib['blk_cyc_row']:.2f} + init {lib['init_cyc_row']:.2f} cycles a row)\n")
        print("| arm | blocks, cyc/row | init, cyc/row | blocks / lib (quartiles) | blocks+init / lib (quartiles) | blocks+init / its control | added a row vs control, cyc | an opening of %d rows, added: study u / bench u |" % k[1])
        print("|---|---|---|---|---|---|---|---|")
        for a in ORDER:
            if a not in rs:
                continue
            r = rs[a]
            tot = r["tot_cyc_row"]
            ctl = add = op = ""
            if a in CTRL and CTRL[a] in rs:
                c = rs[CTRL[a]]
                ctl = f"{tot / c['tot_cyc_row']:.3f}"
                d = tot - c["tot_cyc_row"]
                add = f"{d:+.2f}"
                op = f"{d * k[1] / STUDY_U:+.0f} / {d * k[1] / lib['blk_cyc_row']:+.0f}"
            print(f"| {a} | {r['blk_cyc_row']:.2f} | {r['init_cyc_row']:.2f} | {r['ratio_blk']:.3f} ({r['ratio_blk_q25']:.3f}–{r['ratio_blk_q75']:.3f}) | {r['ratio_tot']:.3f} ({r['ratio_tot_q25']:.3f}–{r['ratio_tot_q75']:.3f}) | {ctl} | {add} | {op} |")

if __name__ == "__main__":
    main()
