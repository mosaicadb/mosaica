# The index (crates/liminal/) through the bindings in python/ (install their wheel into the Python that runs the
# suite). Built by pyliminal.Index.create (v2::create: the partition, the fit with --basis dual's default and, on
# out-of-distribution sets, the learn sample as its query sample, and the encoding, all in Rust), which saves the index
# in the work directory. Queries run on the index's own one-thread pool, pinned to the timing core.
import json
import os
import shutil
import time

import numpy as np

from .base import System, Unavailable

MIN_DIM = 64  # the randomised levels need at least 50 dimensions; narrower vectors get zero columns


class Liminal(System):
    name = "liminal"
    types = ("exact", "threshold", "approx")
    rounding = "f16"

    def build(self, threads):
        try:
            import pyliminal
        except ImportError as e:
            raise Unavailable(f"pyliminal is not installed ({e}); build python with maturin")
        os.makedirs(self.work, exist_ok=True)
        d = self.prep.d
        self.dp = max(d, MIN_DIM)
        src = self.prep.corpus_path()
        tmp = []
        if self.dp != d:
            src = self._padded("train.npy", self.prep.corpus())
            tmp.append(src)
        out = os.path.join(self.work, "index")
        if self.params.get("fit_from"):
            return self._from_fit(out)
        # the build options (Index.create's): `basis`; the cluster size and groups (`per_cluster`, `groups`; unset,
        # the library's defaults, by N); the partition's `cells` and `cross` (unset, one cell); `anchors` (the support
        # table's from the centre directions; unset, the library's default); `query_weight`; the deterministic levels
        # (`dlv`, index_opts). The dual basis is fitted with the learn sample's queries (out-of-distribution sets),
        # unless `query_sample` is False: then from the corpus alone, as the library does by default. The fit pads the
        # sample to the vectors' width itself.
        basis = self.params.get("basis", "dual")
        learn = self.prep.f("learn.npy") if self.params.get("query_sample", True) and os.path.exists(self.prep.f("learn.npy")) else None
        sample = learn if basis == "dual" else None
        opts = {k: self.params[k] for k in ("per_cluster", "groups", "cells", "cross", "anchors", "query_weight") if self.params.get(k) is not None}
        shutil.rmtree(out, ignore_errors=True)
        t = time.time()
        self.ix = pyliminal.Index.create(src, out, threads=threads, core=self.core, basis=basis, query_sample=sample, **opts,
                                         **self.index_opts())
        self.create_s = time.time() - t
        for f in tmp:
            os.remove(f)
        reopen_s = None
        if self.params.get("disk_mode"):
            # at scale: reopen the saved index with its vectors read from their file (load), not held
            self.ix = None
            info = self.load()
            self.disk_info = info
        elif self.params.get("reopen"):
            # serve from the saved index as a later process opens it (v2::open maps it and encodes nothing), not
            # from the one the build left in this process: at 9.6M rows the latter crashed twice in
            # v2::q::run_cluster (a segfault, out-of-bounds read) and the opened one did not
            t = time.time()
            self.ix = None
            self.ix = pyliminal.Index(out, core=self.core, **self.index_opts())
            reopen_s = round(time.time() - t, 1)
        # the index takes queries zero-padded to its width (the vectors' dimension rounded up to a multiple of 32)
        if not self.params.get("disk_mode"):
            self.qbuf = np.zeros(self.ix.dim, np.float32)
        self.ids = None
        return dict(create_s=round(self.create_s, 1), sample=sample is not None,
                    clusters=self._clusters(out), groups=self._groups(out),
                    **({} if reopen_s is None else dict(reopen_s=reopen_s)))

    def _from_fit(self, out):
        """The index from a fit made beforehand, not refitted: params["fit_from"] names a directory beside prep/ in the
        data directory that holds one fit per dataset (as fit/<dataset>). Its large arrays are hard-linked, the rest
        copied, and the index is encoded here."""
        import shutil
        import pyliminal
        src = os.path.join(os.path.dirname(os.path.dirname(self.prep.path)), self.params["fit_from"],
                           os.path.basename(self.prep.path))
        if not os.path.exists(os.path.join(src, "meta.json")):
            raise Unavailable(f"no fit at {src}")
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        for f in os.listdir(src):
            p = os.path.join(src, f)
            if os.path.isfile(p) and f.endswith(".npy") and os.path.getsize(p) >= 1 << 26:
                os.link(p, os.path.join(out, f))
            elif os.path.isfile(p):
                shutil.copy2(p, os.path.join(out, f))
        t = time.time()
        self.ix = pyliminal.Index(out, core=self.core, **self.index_opts())
        self.encode_s = time.time() - t
        reopen_s = None
        if self.params.get("reopen"):
            # serve from the saved index as a later process opens it, as `build` does with `reopen`
            t = time.time()
            self.ix = None
            self.ix = pyliminal.Index(out, core=self.core, **self.index_opts())
            reopen_s = round(time.time() - t, 1)
        self.qbuf = np.zeros(self.ix.dim, np.float32)
        self.ids = None
        return dict(fit_from=src, encode_s=round(self.encode_s, 1), clusters=self._clusters(out),
                    **({} if reopen_s is None else dict(reopen_s=reopen_s)))

    @staticmethod
    def _clusters(out):
        """The number of clusters the fit in out chose (its meta.json's K)."""
        with open(os.path.join(out, "meta.json")) as f:
            return json.load(f)["K"]

    @staticmethod
    def _groups(out):
        """The number of groups of clusters the fit in out chose (its meta.json's G)."""
        with open(os.path.join(out, "meta.json")) as f:
            return json.load(f)["G"]

    disk = True

    def load(self):
        """Opens the saved index (v2::open maps it; nothing is encoded) with its vectors read from their own file,
        vectors.bin, in disk mode (params["disk"]: advice, read, willneed, direct_min, dontcache_min; the defaults are
        those of ../threshold-db/REPORT_CAPPED.md's runs: random advice, io_uring reads priced by the planner,
        willneed, O_DIRECT from 8 KiB). Until 2026-11-28 the vectors were first copied to a file of their own
        (full_file)."""
        import pyliminal
        dk = dict(advice="random", read="uring", willneed=True, direct_min=8192, dontcache_min=None)
        dk.update(self.params.get("disk", {}))
        if dk["read"] == "uring" and not pyliminal.Index.uring_available():
            dk["read"] = "mmap"
        self.disk_opts = dk
        # the parts held in memory (params["hold"]: keys, maps, det, rand, vectors, clusters; unset, none: every part mapped)
        self.ix = pyliminal.Index(os.path.join(self.work, "index"), core=self.core, disk=True, hold=self.params.get("hold"), **dk,
                                  **self.index_opts())
        self.qbuf = np.zeros(self.ix.dim, np.float32)
        return dict(dk, full_resident=self.ix.full_resident(), hold=self.params.get("hold"),
                    part_bytes={k: b for k, (b, _) in self.ix.part_bytes().items()})

    def index_opts(self):
        # the deterministic levels (`dlv`, cumulative bytes): None, the library's default (two, at 16 and 32 bytes);
        # [] the fit's six
        dlv = self.params.get("dlv")
        o = {} if dlv is None else dict(dlv=list(dlv))
        # the support table: none (`no_table`), or anchors from this many k-means centres of the centre directions
        # (`anchors`); unset, the fit's (one per cluster up to 4,096 clusters)
        if self.params.get("no_table"):
            o["no_table"] = True
        if self.params.get("anchors") is not None:
            o["anchors"] = int(self.params["anchors"])
        return o

    def counters(self):
        # the reader's reads (io_uring, disk mode): count, bytes, and the time spent waiting for them
        import pyliminal
        n, b, w = pyliminal.Index.io_counters()
        return dict(reads=n, read_kb=b / 1024, wait_us=w / 1e3)

    def evict_cold(self, cg):
        # the full vectors only: the codes and the rest of the index stay where they are
        self.ix.evict_full()

    def _padded(self, name, X):
        p = os.path.join(self.work, name)
        out = np.lib.format.open_memmap(p, mode="w+", dtype=np.float32, shape=(X.shape[0], self.dp))
        for i in range(0, X.shape[0], 65536):
            out[i:i + 65536, :X.shape[1]] = X[i:i + 65536]
        out.flush()
        return p

    def index_bytes(self):
        tot = 0
        for root, _, files in os.walk(self.work):
            tot += sum(os.path.getsize(os.path.join(root, f)) for f in files)
        return tot

    def settings(self, qtype, filtered):
        # the approximate k-NN's arms to compare (`orders`), one setting each: "adaptive" (the library's approximate
        # k-NN, `knn_approx`, over psi; grid `adaptive`) and "spread" (the legacy order by nprobe, kept as the
        # comparison arm; grid `approx`)
        return list(self.params.get("orders", ["default"])) if qtype == "approx" else ["default"]

    def use(self, setting):
        self.setting = setting

    def approx_grid_for(self, setting):
        if setting == "adaptive":
            return self.params.get("adaptive", [])
        return self.approx_grid()

    def set_visible(self, ids, name=None):
        self.vis = ids
        self.ix.set_visible(None if ids is None else ids.astype(np.int64))

    def q(self, v):
        self.qbuf[:len(v)] = v
        return self.qbuf

    def knn(self, q, k):
        return self.ix.knn(self.q(q), k)

    def range(self, q, t):
        return self.ix.threshold(self.q(q), t)

    def approx(self, q, k, p):
        # a grid point with psi is the approximate k-NN, one with nprobe the legacy arm
        if "psi" in p:
            return self.ix.knn_approx(self.q(q), k, p["psi"])
        if hasattr(self.ix, "knn_nprobe"):
            return self.ix.knn_nprobe(self.q(q), k, p["nprobe"])
        # a library before the approximate k-NN took knn_approx's name has the legacy arm (and its dial) under it
        return self.ix.knn_approx(self.q(q), k, p["nprobe"], p.get("eps", 0.0))

    def approx_grid(self):
        g = self.params.get("approx", [])
        if any(p.get("eps", 0) > 0 for p in g):
            if not hasattr(self.ix, "fit_dial"):
                raise ValueError("eps (the legacy arm's dial) was taken out of the library; drop it from the grid")
            for k in (10, 100):
                self.ix.fit_dial(k)
        return g

    def close(self):
        self.ix = None



# Variants of the same index for paired arms in one suite (research/anchors-from-centres, phase 3): each its own work
# directory and index, its build options from its own params (`no_table`, `anchors`).
class LiminalNoTable(Liminal):
    name = "liminal-notable"


class LiminalAnchors(Liminal):
    name = "liminal-anchors"
