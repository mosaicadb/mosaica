# One query worker of the less-work harness (lw.py): opens indexes with the pyliminal of the interpreter it runs
# under and answers the controller's commands, one JSON line each way. Self-contained (stdlib + numpy + pyliminal) so
# that any build's interpreter can run it: `<python> -I worker.py`. The controller pins it (it inherits core 3 and one
# thread) and sequences every call, so no two workers ever run a query at the same time.
#
# Commands ({"cmd": ...}): hello, open, slot, warm, counts, answers, quit. See lw.py for their use.
import json
import os
import sys
import time

import numpy as np

PREP = "/home/user/liminal-data/prep"
K = 10

# the protocol's channel is a private copy of stdout; fd 1 goes to stderr, so nothing printed by a library can corrupt it
_OUT = os.fdopen(os.dup(1), "w", buffering=1)
os.dup2(2, 1)

import pyliminal  # noqa: E402

IX = {}      # path -> Index
OP0 = {}     # path -> the index's one-price settings at open (restored for an arm without its own)
Q = {}       # (data, kind, dim) -> (Q padded, truth ids, truth scores)
HAS_OPTS = hasattr(pyliminal, "set_opts")


def set_op(c):
    """The arm's one-price settings (`op`: a dict for Index.set_one_price over the index's own at open; `cal`: the name of
    the stored calibration to make active, Index.use_one_price), else the index's own settings at open."""
    ix = IX.get(c.get("path"))
    op = dict(c.get("op") or {})
    cal = op.pop("cal", None)
    if ix is None or not hasattr(ix, "set_one_price"):
        if op or cal:
            raise RuntimeError("this pyliminal has no set_one_price; an arm with one-price settings needs it")
        return
    ix.set_one_price(**{**OP0[c["path"]], **op})
    if cal is not None:
        ix.use_one_price(cal)


VIS = {}     # path -> the visible-set file now set on that index (None: none)
VIS_IDS = {}  # file -> ids


def set_vis(c):
    """The run's visible set (`vis`: a .npy of entity ids; lw.py --vis) on the arm's index, or none; set only when it
    changes (outside any timed call)."""
    ix = IX.get(c.get("path"))
    v = c.get("vis")
    if ix is None or VIS.get(c["path"]) == v:
        return
    if v is not None and v not in VIS_IDS:
        VIS_IDS[v] = np.load(v).astype(np.int64)
    ix.set_visible(None if v is None else VIS_IDS[v])
    VIS[c["path"]] = v


def set_mask(m):
    if HAS_OPTS:
        pyliminal.set_opts(int(m))
    elif m:
        raise RuntimeError("this pyliminal has no set_opts; mask must be 0")


def queries(data, kind, dim):
    key = (data, kind, dim)
    if key not in Q:
        q = np.load(os.path.join(PREP, data, f"q_{kind}.npy")).astype(np.float32)
        qp = np.zeros((len(q), dim), np.float32)
        qp[:, :q.shape[1]] = q
        z = np.load(os.path.join(PREP, data, f"truth_q_{kind}.npz"))
        Q[key] = (qp, z["ids"], z["scores"])
    return Q[key]


def ix_of(path):
    return IX[path]


def cmd_hello(_):
    return dict(python=sys.executable, pyliminal=pyliminal.__file__, has_opts=HAS_OPTS,
                fingerprint=pyliminal.lib_fingerprint() if hasattr(pyliminal, "lib_fingerprint") else None, pid=os.getpid())


def cmd_open(c):
    p = c["path"]
    if p not in IX:
        t = time.time()
        try:
            IX[p] = pyliminal.Index(p, core=None, rebuild=False)
            if hasattr(IX[p], "one_price"):
                OP0[p] = {k: v for k, v in IX[p].one_price.items()}
        except TypeError:  # a build older than Index(rebuild=...): refuse, it would re-encode a stale shared index
            if not c.get("allow_rebuild"):
                raise RuntimeError("this pyliminal has no Index(rebuild=False); rebuild it from a checkout at or after the harness commit")
            IX[p] = pyliminal.Index(p, core=None)
        open_s = time.time() - t
    else:
        open_s = 0.0
    ix = IX[p]
    return dict(dim=ix.dim, n=ix.n, clusters=ix.clusters, measured_costs={k: v for k, v in ix.measured_costs.items()}, open_s=open_s)


def run_one(ix, mode, q, k, psi, t):
    if mode == "approx":
        return ix.knn_approx(q, k, psi)
    if mode == "knn":
        return ix.knn(q, k)
    if mode == "threshold":
        return ix.threshold(q, t)
    if mode == "threshold_approx":
        return ix.threshold_approx(q, t, psi)
    raise ValueError(mode)


def thresholds(c, scores, n):
    """A threshold per query: the score of the query's rank-`trank` true neighbour (rank 10: about 10 rows)."""
    if "trank" not in c:
        return [None] * n
    return [float(s) for s in scores[:n, int(c["trank"]) - 1]]


def cmd_slot(c):
    """Time `mode` on the first nq queries of a kind, one call each (perf_counter_ns); returns ns per query."""
    ix = ix_of(c["path"])
    set_mask(c["mask"])
    set_op(c)
    set_vis(c)
    qs, _, sc = queries(c["data"], c["kind"], ix.dim)
    nq = min(c.get("nq", len(qs)), len(qs))
    ts = thresholds(c, sc, nq)
    mode, k, psi = c["mode"], c.get("k", K), c.get("psi", 4.5)
    out = np.empty(nq, np.int64)
    pc = time.perf_counter_ns
    for i in range(nq):
        q = qs[i]
        s = pc()
        run_one(ix, mode, q, k, psi, ts[i])
        out[i] = pc() - s
    return dict(ns=out.tolist())


def cmd_warm(c):
    ix = ix_of(c["path"])
    set_mask(c["mask"])
    set_op(c)
    set_vis(c)
    qs, _, sc = queries(c["data"], c["kind"], ix.dim)
    n = min(c.get("n", 200), len(qs))
    ts = thresholds(c, sc, n)
    for i in range(n):
        run_one(ix, c.get("mode", "approx"), qs[i], c.get("k", K), c.get("psi", 4.5), ts[i])
    return {}


EXPLAIN = ["visited", "direct", "index", "groups", "spreads", "touched", "full_reads", "past_det", "clusters_open",
           "st_groups", "gated", "rand", "batched", "rekeys",
           # the one-price stop (item 4; NaN on builds without it): clusters in the cut, Newton steps, cycles of the
           # tau-hat solve and of the whole query
           "cut", "tau_steps", "tau_cyc", "query_cyc"]


def cmd_counts(c):
    """Recall@10 and the mean explain_approx counts at each psi, extending the grid upward until recall reaches
    `hi` and downward until it is at most `lo` (where the grid allows)."""
    ix = ix_of(c["path"])
    set_mask(c["mask"])
    set_op(c)
    set_vis(c)
    qs, tids, _ = queries(c["data"], c["kind"], ix.dim)
    kk = c.get("k", K)
    if c.get("truth"):
        tids = np.load(c["truth"])
    nq = min(c.get("nq", len(qs)), len(qs))
    lo, hi = c.get("lo", 0.88), c.get("hi", 0.993)
    grid = list(c["grid"])
    up, down = list(c["up"]), list(c["down"])
    rows = {}

    def one(psi):
        acc = {k: 0.0 for k in EXPLAIN}
        enter = None
        blocks = None
        rec, ms, paths, fallbacks = 0.0, 0.0, {}, {}
        for i in range(nq):
            r = ix.knn_approx(qs[i], kk, psi)
            t = tids[i, :kk]
            rec += len(np.intersect1d(r, t[t >= 0])) / kk
            d = ix.explain_approx(qs[i], kk, psi)
            for k in EXPLAIN:
                acc[k] += float(d.get(k, float("nan")))
            if "enter" in d:
                e = np.array(d["enter"], float)
                b = np.array(d["blocks"], float)
                enter = e if enter is None else enter + e
                blocks = b if blocks is None else blocks + b
            ms += d["ms"]
            paths[d["path"]] = paths.get(d["path"], 0) + 1
            fb = d.get("fallback")
            if fb:
                fallbacks[fb] = fallbacks.get(fb, 0) + 1
        row = dict(psi=psi, recall=rec / nq, explain_ms=ms / nq, paths=paths, fallbacks=fallbacks, **{k: v / nq for k, v in acc.items()})
        if enter is not None:
            row["enter"] = (enter / nq).tolist()  # rows entering each level, the last entry the full vectors
            row["blocks"] = (blocks / nq).tolist()
            row["candidates"] = row["enter"][0]
        return row

    for psi in grid:
        rows[psi] = one(psi)
    while up and rows[max(rows)]["recall"] < hi:
        p = up.pop(0)
        rows[p] = one(p)
    while down and rows[min(rows)]["recall"] > lo:
        p = down.pop(0)
        rows[p] = one(p)
    return dict(rows=[rows[p] for p in sorted(rows)], nq=nq)


def cmd_answers(c):
    """The answers of `mode` on the first nq queries, as lists of ids."""
    ix = ix_of(c["path"])
    set_mask(c["mask"])
    set_op(c)
    set_vis(c)
    qs, _, sc = queries(c["data"], c["kind"], ix.dim)
    nq = min(c.get("nq", len(qs)), len(qs))
    ts = thresholds(c, sc, nq)
    return dict(ids=[run_one(ix, c["mode"], qs[i], c.get("k", K), c.get("psi", 4.5), ts[i]).tolist() for i in range(nq)])


def main():
    for line in sys.stdin:
        c = json.loads(line)
        if c["cmd"] == "quit":
            break
        try:
            r = globals()["cmd_" + c["cmd"]](c)
            r["ok"] = True
        except Exception as e:  # reported to the controller, which stops
            r = dict(ok=False, error=f"{type(e).__name__}: {e}")
        _OUT.write(json.dumps(r) + "\n")
    set_mask(0)


if __name__ == "__main__":
    main()
