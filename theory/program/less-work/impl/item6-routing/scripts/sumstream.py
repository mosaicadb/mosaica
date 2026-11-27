# Step 1: the stream's own cycles, partial selection (mask 0) against the heap (mask 512, opts::HEAP_STREAM), from
# prof6.py outputs `<index>__m0__<kind>.json` and `<index>__m512__<kind>.json`, at recall 0.9 / 0.95 / 0.99.
# Both arms' Q_STREAM hold the whole stream: keys, (re)heapify or refills, and pops (the heap's pops are timed; the
# selection's are buffer pops, not timed, a few cycles each).
#   sumstream.py OUT.md PROFDIR INDEX:KIND [INDEX:KIND ...]
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sumprof import at  # noqa: E402


def main():
    out, d = sys.argv[1], sys.argv[2]
    L = ["| index | kind | recall | query µs (unprofiled, top) | stream µs: heap → top | top / heap | saved, share of the query | keys computed (heap / top) |",
         "|---|---|---|---|---|---|---|---|"]
    for spec in sys.argv[3:]:
        ix, kind = spec.split(":")
        h = json.load(open(os.path.join(d, f"{ix}__m512__{kind}.json")))["rows"]
        t = json.load(open(os.path.join(d, f"{ix}__m0__{kind}.json")))["rows"]
        for tg in (0.9, 0.95, 0.99):
            sh = at(h, tg, lambda r: r["us"]["Q_STREAM"])
            st = at(t, tg, lambda r: r["us"]["Q_STREAM"])
            q = at(t, tg, lambda r: r["unprof_us_mean"])
            kh = at(h, tg, lambda r: r["counts"]["Q_NSTREAM"])
            kt = at(t, tg, lambda r: r["counts"]["Q_NSTREAM"])
            if None in (sh, st, q):
                continue
            L.append(f"| {ix} | {kind} | {tg} | {q:.0f} | {sh:.1f} → {st:.1f} | {st / sh:.2f} | {100 * (sh - st) / q:.1f}% | {kh:.0f} / {kt:.0f} |")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
