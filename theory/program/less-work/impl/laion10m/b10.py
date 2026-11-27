#!/usr/bin/env python3
# Library indexes of the LAION ~10M population (prep10m.py) for the less-work checks, built as impl/bench/lw.py builds
# them (fit.py --basis dual --seed 1000+S --query-sample qtrain_text.npy, then `liminal --v2 --index DIR --rebuild`),
# with the fit's Xs.npy dropped and regenerated exactly when an encode needs it, so that at most one 9.9 GB copy of the
# vectors besides the indexes is ever on disk. lw.py's own `build` takes only --data glove|yahoo|laion; this writes the
# same build.json (data = the prep name), so `lw.py counts|time|exact` run on these indexes unchanged.
#
#   b10.py fit    --groups G [--seed S] [--data laion10m] [--keep-xs] [--check-from SRC]   (runs fit.py under `heavy`)
#   b10.py xs     NAME --from SRC [--out PATH]                         (re-executes itself under `heavy`)
#   b10.py encode NAME [--cli PATH] [--keep-xs] [--share-with REF]     (runs the CLI under `heavy`)
#   b10.py sum NAME                                                    (b2sum of encoded/vectors.bin, recorded)
#   b10.py vectors NAME --from SRC                                     (rewrite a removed vectors.bin exactly)
#   b10.py fpcheck [--cli PATH] [--python PY] [--data laion10m]        (a 20,000-row fit and encode under `heavy`)
#   b10.py status
# NAME: an index directory under /home/user/liminal-data/idx (default name <data>_pcby-n_g<G>_s<S>).
# SRC for xs: an index directory with encoded/ (its vectors.bin and ent_row.bin), a fit directory with Xs.npy and
# perm.npy, or a corpus .npy in entity order (f16 or f32: fit.py's renormalisation is applied, `T`).
#
# Why Xs.npy can be dropped: every fit of one corpus stores the same f16 value for an entity (fit.py's `Rows`, a
# per-row function of the corpus row) and the index stores exactly those values (encoded/vectors.bin, rows in index
# order; row of entity e = ent_row[e]); fit row r is entity perm[r]. So any fit's Xs.npy is, byte for byte,
# Xs[r] = vectors_S[ent_row_S[perm[r]]] for ANY index S of the same corpus, whatever its groups (checked: PLAN.md §3).
# Do not regenerate Xs.npy beside a saved index that is to be opened: an open refuses a fit's vectors file whose length
# or modification time changed since the build (store.rs check_file); a missing one is only a warning.
#
# Locks: never run this under `heavy` yourself; it wraps each heavy step. Never wrap lw.py counts/time/exact in heavy
# (they take TIME.lock and BUILD.lock themselves: nesting the BUILD.lock flock deadlocks).
import argparse
import json
import os
import resource
import shutil
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *[".."] * 5))
DATA = "/home/user/liminal-data"
PREP = f"{DATA}/prep"
IDX = f"{DATA}/idx"
WORK = f"{DATA}/work/laion10m"
HEAVY = f"{DATA}/heavy"
FIT = f"{REPO}/crates/liminal/tools/fit.py"
CLI = f"{REPO}/target/release/liminal"
CHUNK = 262_144
LAST = {}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def T(x):
    """tools/fit.py's `Rows` (f32, divided by the f32 norm, zero rows kept zero) and its f16 cast."""
    x = np.asarray(x, np.float32)
    nr = np.linalg.norm(x, axis=1, keepdims=True)
    return np.where(nr > 0, x / np.where(nr > 0, nr, 1), 0).astype(np.float16)


def path_of(name):
    return name if os.path.isabs(name) else os.path.join(IDX, name)


def free_gb(p=DATA):
    return shutil.disk_usage(p).free / 1e9


def heavy(args, logf=None):
    """Run args through the heavy wrapper (BUILD.lock exclusive, cores 0-2, 3 threads)."""
    log("heavy:", " ".join(args))
    fh = open(logf, "w") if logf else None
    r = subprocess.run([HEAVY] + args, stdout=fh or None, stderr=subprocess.STDOUT if fh else None)
    if fh:
        fh.close()
    # peak resident set of the largest finished descendant so far (KB; includes mapped file pages)
    LAST["maxrss_gb"] = round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1e6, 2)
    return r.returncode


# ------------------------------------------------------------------ regenerate a fit's Xs.npy
class Source:
    """Unit f16 rows by entity id."""

    def __init__(self, src):
        if os.path.isdir(os.path.join(src, "encoded")):
            n = json.load(open(os.path.join(src, "encoded", "index.json")))["n"]
            self.v = np.memmap(os.path.join(src, "encoded", "vectors.bin"), dtype=np.float16, mode="r")
            self.map = np.fromfile(os.path.join(src, "encoded", "ent_row.bin"), np.uint32).astype(np.int64)
            self.v = self.v[:len(self.map) * n].reshape(len(self.map), n)
            self.kind, self.raw = "index", False
        elif os.path.exists(os.path.join(src, "Xs.npy")):
            self.v = np.load(os.path.join(src, "Xs.npy"), mmap_mode="r")
            p = np.load(os.path.join(src, "perm.npy"))
            self.map = np.empty(len(p), np.int64)
            self.map[p] = np.arange(len(p))
            self.kind, self.raw = "fit", False
        else:
            self.v = np.load(src, mmap_mode="r")
            self.map, self.kind, self.raw = None, "corpus", True

    def rows(self, ents, n):
        s = ents if self.map is None else self.map[ents]
        o = np.argsort(s, kind="stable")
        x = np.asarray(self.v[s[o]])
        if self.raw:
            x = T(x)
        out = np.zeros((len(ents), n), np.float16)
        out[o, :x.shape[1]] = x
        return out


def cmd_xs(a):
    if os.environ.get("B10_HEAVY") != "1":  # re-execute under the heavy wrapper
        os.execvpe(HEAVY, [HEAVY, sys.executable, "-I", os.path.abspath(__file__)] + sys.argv[1:], dict(os.environ, B10_HEAVY="1"))
    d = path_of(a.name)
    out = a.out or os.path.join(d, "Xs.npy")
    if not a.out and os.path.isdir(os.path.join(d, "encoded")):
        sys.exit(f"{d} holds a saved index: an Xs.npy written beside it now would make its open fail (another mtime); "
                 f"give --out, or remove {d}/encoded first if it is to be re-encoded")
    meta = json.load(open(os.path.join(d, "meta.json")))
    perm = np.load(os.path.join(d, "perm.npy"))
    N, n = len(perm), meta["n"]
    need = N * n * 2 / 1e9
    if free_gb(os.path.dirname(os.path.abspath(out))) < need + 1:
        sys.exit(f"{need:.1f} GB needed for {out}, {free_gb():.1f} GB free")
    src = Source(a.src)
    log(f"Xs.npy of {d} ({N} x {n}) from {a.src} ({src.kind}) into {out}")
    t0 = time.time()
    x = np.lib.format.open_memmap(out + ".part", mode="w+", dtype=np.float16, shape=(N, n))
    for i in range(0, N, CHUNK):
        x[i:i + CHUNK] = src.rows(perm[i:i + CHUNK], n)
    x.flush()
    del x
    os.replace(out + ".part", out)
    log(f"written in {time.time() - t0:.0f} s")


# ------------------------------------------------------------------ fit, encode
def cmd_fit(a):
    name = a.name or f"{a.data}_pcby-n_g{a.groups}_s{a.seed}"
    d = path_of(name)
    if os.path.exists(os.path.join(d, "meta.json")):
        sys.exit(f"{d} is fitted already")
    corpus = os.path.join(PREP, a.data, "corpus.npy")
    N, n = np.load(corpus, mmap_mode="r").shape
    if free_gb() < N * n * 2 / 1e9 + 2:
        sys.exit(f"fit.py writes Xs.npy ({N * n * 2 / 1e9:.1f} GB); {free_gb():.1f} GB free")
    os.makedirs(d, exist_ok=True)
    qs = os.path.join(PREP, a.data, "qtrain_text.npy")
    qs = qs if a.data.startswith("laion") and os.path.exists(qs) else None  # as lw.py: LAION's text queries shape the dual basis
    args = [sys.executable, "-I", a.fit, corpus, d, "--metric", "angular", "--basis", "dual", "--per-cluster", "by-n",
            "--groups", str(a.groups), "--seed", str(1000 + a.seed)] + (["--query-sample", qs] if qs else [])
    t0 = time.time()
    if heavy(args, os.path.join(d, "fit.log")):
        sys.exit(f"fit failed: {d}/fit.log")
    fit_s = time.time() - t0
    m = json.load(open(os.path.join(d, "meta.json")))
    info = dict(data=a.data, pc="by-n", groups=str(a.groups), seed=a.seed, fit_seed=1000 + a.seed, K=m["K"], G=m["G"], N=m["N"],
                n=m["n"], query_sample=qs, fit=a.fit, fit_s=round(fit_s, 1), fit_maxrss_gb=LAST.get("maxrss_gb"),
                git=subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
    if a.check_from:  # the regeneration this plan relies on, checked on 100,000 rows of this fit before Xs.npy goes
        xs = np.load(os.path.join(d, "Xs.npy"), mmap_mode="r")
        perm = np.load(os.path.join(d, "perm.npy"))
        r = np.sort(np.random.default_rng(0).choice(len(perm), min(len(perm), 100_000), replace=False))
        ok = np.array_equal(np.asarray(xs[r]).view(np.uint16), Source(a.check_from).rows(perm[r], m["n"]).view(np.uint16))
        info["xs_check"] = dict(src=a.check_from, rows=len(r), identical=bool(ok))
        log(f"Xs.npy against {a.check_from} on {len(r)} rows: {'identical' if ok else 'DIFFERENT'}")
        if not ok:
            a.keep_xs = True
    if not a.keep_xs:
        info["xs_bytes_removed"] = os.path.getsize(os.path.join(d, "Xs.npy"))
        os.remove(os.path.join(d, "Xs.npy"))
    json.dump(info, open(os.path.join(d, "fit.json"), "w"), indent=1)
    log("fitted", d, json.dumps({k: info[k] for k in ("K", "G", "N", "fit_s")}))


def b2sum(path):
    """The BLAKE2 checksum of a file (b2sum under heavy: it reads 9.9 GB at 10M)."""
    r = subprocess.run([HEAVY, "b2sum", path], capture_output=True, text=True, check=True)
    return r.stdout.split()[0]


def vec_sum(d):
    """The recorded checksum of an index's vectors.bin (INDEX/vectors.b2), computed and recorded when missing."""
    f = os.path.join(d, "vectors.b2")
    if not os.path.exists(f):
        s = b2sum(os.path.join(d, "encoded", "vectors.bin"))
        open(f, "w").write(s + "\n")
    return open(f).read().strip()


def links_of(path):
    """Every name under IDX/*/encoded/vectors.bin of the same file as `path` (hard links), path included."""
    st = os.stat(path)
    out = []
    for nm in sorted(os.listdir(IDX)):
        p = os.path.join(IDX, nm, "encoded", "vectors.bin")
        try:
            s = os.stat(p)
        except FileNotFoundError:
            continue
        if (s.st_dev, s.st_ino) == (st.st_dev, st.st_ino):
            out.append(p)
    return out


def cmd_sum(a):
    d = path_of(a.name)
    print(vec_sum(d), d)


def cmd_vectors(a):
    """Write NAME's encoded/vectors.bin again (rows in its index order, f16, zero-padded to whole 4,096-byte pages, as
    the encoder writes it) from SRC, e.g. after its shared copy was removed and the share failed."""
    if os.environ.get("B10_HEAVY") != "1":
        os.execvpe(HEAVY, [HEAVY, sys.executable, "-I", os.path.abspath(__file__)] + sys.argv[1:], dict(os.environ, B10_HEAVY="1"))
    d = path_of(a.name)
    out = os.path.join(d, "encoded", "vectors.bin")
    if os.path.exists(out):
        sys.exit(f"{out} exists")
    n = json.load(open(os.path.join(d, "encoded", "index.json")))["n"]
    row_ent = np.fromfile(os.path.join(d, "encoded", "row_ent.bin"), np.uint32).astype(np.int64)
    src = Source(a.src)
    with open(out + ".part", "wb") as f:
        for i in range(0, len(row_ent), CHUNK):
            f.write(src.rows(row_ent[i:i + CHUNK], n).tobytes())
        f.truncate((f.tell() + 4095) // 4096 * 4096)
    os.replace(out + ".part", out)
    want = open(os.path.join(d, "vectors.b2")).read().strip() if os.path.exists(os.path.join(d, "vectors.b2")) else None
    got = b2sum(out)
    log(f"{out} written; checksum {got}" + ("" if want is None else (" = the recorded one" if got == want else f" != the recorded {want}")))
    if want is not None and got != want:
        sys.exit(1)


def cmd_encode(a):
    d = path_of(a.name)
    fi = json.load(open(os.path.join(d, "fit.json")))
    if not os.path.exists(os.path.join(d, "Xs.npy")):
        sys.exit(f"{d} has no Xs.npy: regenerate it first (b10.py xs {a.name} --from SRC)")
    est = fi["N"] * (fi["n"] * 2 + 312) / 1e9  # vectors + codes and row maps (LAION 1M: 340 B a row besides the vectors)
    shared = []
    if a.share_with:
        # one copy of the vectors for arms of one partition in one cluster order (reorder.py): the reference's copy
        # (and its other names) is removed for the encode and linked back to this arm's copy if the bytes agree
        ref = path_of(a.share_with)
        rv = os.path.join(ref, "encoded", "vectors.bin")
        if free_gb() + os.path.getsize(rv) / 1e9 < est + 1.5:
            sys.exit(f"the encode writes about {est:.1f} GB; {free_gb():.1f} GB free and {os.path.getsize(rv) / 1e9:.1f} to be freed")
        want = vec_sum(ref)
        shared = links_of(rv)
        json.dump(dict(ref=ref, b2=want, names=shared), open(os.path.join(d, "share.json"), "w"), indent=1)
        for p in shared:
            os.remove(p)
        log(f"removed {len(shared)} name(s) of the shared vectors (b2 {want[:16]}...): {shared}")
    elif free_gb() < est + 1.5:
        sys.exit(f"the encode writes about {est:.1f} GB; {free_gb():.1f} GB free")
    t0 = time.time()
    if heavy([a.cli, "--v2", "--index", d, "--rebuild", "--no-approx"], os.path.join(d, "rebuild.log")):
        sys.exit(f"rebuild failed: {d}/rebuild.log" + (f"; the shared vectors were removed from {shared}: restore each "
                                                         f"with b10.py vectors NAME --from {d}" if shared else ""))
    enc_s = time.time() - t0
    enc_rss = LAST.get("maxrss_gb")
    xs = os.path.join(d, "Xs.npy")
    xb = os.path.getsize(xs)
    if shared:
        got = vec_sum(d)
        if got != want:
            sys.exit(f"{d}/encoded/vectors.bin differs from the shared copy ({got} != {want}): NOT linked. Restore the "
                     f"removed copies with b10.py vectors NAME --from {d} (Xs.npy kept)")
        mine = os.path.join(d, "encoded", "vectors.bin")
        for p in shared:
            os.link(mine, p)
        log(f"vectors.bin identical to the shared copy: linked into {shared}")
    if not a.keep_xs:
        os.remove(xs)
    files = {}
    for f in sorted(os.listdir(os.path.join(d, "encoded"))):
        files[f] = os.path.getsize(os.path.join(d, "encoded", f))
    lib = json.load(open(os.path.join(d, "encoded", "index.json"))).get("lib")
    info = dict(fi, lib=lib, cli=a.cli, encode_s=round(enc_s, 1), encode_maxrss_gb=enc_rss, index_bytes=sum(files.values()), files=files,
                xs_bytes_removed=0 if a.keep_xs else xb, note="times: this machine, build on cores 0-2 with 3 threads (heavy); "
                "encode with --no-approx (the CLI's 1,000 dial pseudo-queries are not part of the saved index)")
    json.dump(info, open(os.path.join(d, "build.json"), "w"), indent=1)
    log("built", d, f"lib {lib}, {info['index_bytes'] / 1e9:.2f} GB, encode {enc_s:.0f} s")


def cmd_fpcheck(a):
    """The CLI's library fingerprint (from a 20,000-row encode) against the pyliminal that will open the indexes."""
    d = os.path.join(WORK, "fpcheck")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    np.save(os.path.join(d, "rows.npy"), np.arange(20_000))
    corpus = os.path.join(PREP, a.data, "corpus.npy")
    if heavy([sys.executable, "-I", a.fit, corpus, d, "--basis", "dual", "--rows", os.path.join(d, "rows.npy")], os.path.join(d, "fit.log")) or \
            heavy([a.cli, "--v2", "--index", d, "--rebuild", "--no-approx"], os.path.join(d, "rebuild.log")):
        sys.exit(f"fpcheck build failed: {d}")
    lib = json.load(open(os.path.join(d, "encoded", "index.json"))).get("lib")
    py = subprocess.run([a.python, "-I", "-c", "import pyliminal; print(pyliminal.lib_fingerprint())"], capture_output=True, text=True).stdout.strip()
    shutil.rmtree(d, ignore_errors=True)
    print(f"CLI {a.cli}: lib {lib}; {a.python} pyliminal: {py}: " + ("SAME" if lib == py else "DIFFERENT (the indexes would not open)"))
    if lib != py:
        sys.exit(1)


def cmd_status(a):
    print(f"free {free_gb():.1f} GB on {DATA}")
    for root in (PREP, IDX):
        for nm in sorted(os.listdir(root)):
            if nm.startswith(("laion10m", "laion5m")):
                p = os.path.join(root, nm)
                b = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs)
                print(f"  {p}: {b / 1e9:.2f} GB" + ("  [Xs.npy]" if os.path.exists(os.path.join(p, "Xs.npy")) else "")
                      + ("  [encoded]" if os.path.isdir(os.path.join(p, "encoded")) else ""))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--groups", required=True)
    f.add_argument("--seed", type=int, default=0)
    f.add_argument("--data", default="laion5m")
    f.add_argument("--name", default=None)
    f.add_argument("--fit", default=FIT)
    f.add_argument("--keep-xs", action="store_true")
    f.add_argument("--check-from", default="", help="check 100,000 rows of the new Xs.npy against this source first")
    x = sub.add_parser("xs")
    x.add_argument("name")
    x.add_argument("--from", dest="src", required=True)
    x.add_argument("--out", default="")
    e = sub.add_parser("encode")
    e.add_argument("name")
    e.add_argument("--cli", default=CLI)
    e.add_argument("--keep-xs", action="store_true")
    e.add_argument("--share-with", default="", help="an index of the same partition in the same cluster order (reorder.py)")
    s = sub.add_parser("sum")
    s.add_argument("name")
    v = sub.add_parser("vectors")
    v.add_argument("name")
    v.add_argument("--from", dest="src", required=True)
    p = sub.add_parser("fpcheck")
    p.add_argument("--cli", default=CLI)
    p.add_argument("--fit", default=FIT)
    p.add_argument("--python", default="/usr/bin/python3")
    p.add_argument("--data", default="laion5m")
    sub.add_parser("status")
    a = ap.parse_args()
    dict(fit=cmd_fit, xs=cmd_xs, encode=cmd_encode, sum=cmd_sum, vectors=cmd_vectors, fpcheck=cmd_fpcheck,
         status=cmd_status)[a.cmd](a)


if __name__ == "__main__":
    main()
