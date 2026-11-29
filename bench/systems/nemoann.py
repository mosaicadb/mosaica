# NemoANN (Lee, Cho, Park and Kim, SoCC 2026; github.com/GyuyeongKim/NemoANN-public, a modified PipeANN): an SSD
# graph index whose filter is a label check made in memory before each read. A candidate that fails is not read; the
# search moves on through it with an in-memory copy of its first R_max neighbours and the PQ codes ("graph
# tunneling"). Built and served through NemoANN's own tools and ../native/nemoann_bench.cpp (install/nemoann.sh). The
# directory: params["dir"], else $NEMOANN_DIR.
#
# Visible sets are labels: one label per visible set the prep holds, the rows' memberships written as a .spmat (a set
# of labels a row), and a filtered query names its set's label, so one index serves every set. The labels are a file
# read at load, not part of the index. Unfiltered queries run PipeANN's pipelined search with no label.
#
# The build is the authors' prepare.sh: a Vamana disk index (R 96, build list L 128, L2 over the unit vectors, the
# order of inner product) with PQ codes, the in-memory navigation graph from a 1% sample (R 32, L 64, alpha 1.2), and
# the neighbour store (R_max 32). With params["index_from"] = "diskann" the graph and full vectors are DiskANN 0.7's
# index in the sibling work directory (systems/diskann.py; its disk layout is NemoANN's, read as it is), linked rather
# than built, and NemoANN writes its own PQ codes, navigation graph, labels and neighbour store beside it.
#
# Held in memory: the PQ codes, the neighbour store (4 (R_max + 1) bytes a row; install/nemoann.patch reads it into
# anonymous memory, where upstream maps it), the navigation graph, the labels, and two row maps (8 bytes a row). The
# graph and the full f32 vectors stay on disk, read with io_uring (O_DIRECT). PQ size: params["pq_bytes"] (default
# 32, as the authors), or, given a tier's budget (params["budget_gb"], base.budget_bytes), what remains of it after
# the rest by the measured model below (MEM_*), up to min(d, 256); "does not fit" when less than a byte a vector
# remains.
#
# One search thread, pinned to the timing core; its io_uring ring's kernel polling thread (SQPOLL) is pinned to
# base.aux_core (another physical core, by default the first build core), since a poller sharing the search thread's
# core spins against it (measured: 40 times slower on glove-100). Beam width W 32 and mem_L 10, as the paper.
# Approximate k-NN over the grid's search list L; the time is the search call's own, as diskann_bench reports.
import json
import os
import subprocess

import numpy as np

from .base import PipeServer, Unavailable, aux_core, budget_bytes, check_disk, prep_filters, write_f32_bin


class NemoANN(PipeServer):
    name = "nemoann"
    types = ("approx",)
    nstats = 6
    budgeted = True
    # the driver's anonymous memory, measured (bench/README.md, "A memory tier's budget"): a fixed part, a part a row
    # (the neighbour store at R_max 32, the row maps, what the loads leave with the allocator), each PQ byte a row,
    # each dimension a row (the navigation graph's 1% sample) and each label entry
    MEM_FIXED = 65e6
    MEM_ROW = 202.0
    MEM_PQ = 1.05
    MEM_D = 0.052
    MEM_LABEL = 12.0

    def _dir(self):
        d = self.params.get("dir") or os.environ.get("NEMOANN_DIR")
        if not d or not os.path.exists(os.path.join(d, "nemoann_bench")):
            raise Unavailable("NemoANN is not built (install/nemoann.sh) or not given ($NEMOANN_DIR)")
        return d

    def _tool(self, name):
        d = self._dir()
        return os.path.join(d, "nemoann_bench") if name == "nemoann_bench" else os.path.join(d, "build", "tests", name)

    def prefix(self):
        return os.path.join(self.work, "nemo")

    def labels_path(self):
        return os.path.join(self.work, "labels.spmat")

    def _run(self, cmd, what):
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if r.returncode:
            raise Unavailable(f"NemoANN {what} failed ({r.returncode}): {r.stderr[-2000:]}")

    def write_labels(self):
        """The visible sets as labels (label l = the prep's l-th set): a .spmat of N rows, nnz entries, one per (row,
        set it is in): i64 nrow, ncol, nnz; i64 indptr[nrow + 1]; i32 indices[nnz]; f32 data[nnz] (ones)."""
        N = self.prep.N
        names = prep_filters(self.prep)
        sets = [self.prep.vis(n) for n in names]
        cnt = np.zeros(N, np.int64)
        for v in sets:
            cnt[v] += 1
        indptr = np.zeros(N + 1, np.int64)
        np.cumsum(cnt, out=indptr[1:])
        idx = np.empty(int(indptr[-1]), np.int32)
        pos = indptr[:-1].copy()
        for lab, v in enumerate(sets):
            idx[pos[v]] = lab
            pos[v] += 1
        with open(self.labels_path(), "wb") as f:
            f.write(np.array([N, len(names), len(idx)], "<i8").tobytes())
            f.write(indptr.astype("<i8").tobytes())
            f.write(idx.astype("<i4").tobytes())
            f.write(np.ones(len(idx), "<f4").tobytes())
        return {n: i for i, n in enumerate(names)}, len(idx)

    def model_bytes(self, pq, nnz):
        """What the driver is expected to hold with `pq` code bytes a vector and `nnz` label entries (R_max 32; the
        neighbour store's share scales with R_max + 1)."""
        N, d = self.prep.N, self.prep.d
        row = self.MEM_ROW + 4 * (self.params.get("R_max", 32) - 32)
        return self.MEM_FIXED + N * (row + self.MEM_PQ * pq + self.MEM_D * d) + self.MEM_LABEL * nnz

    def pq_bytes(self, nnz):
        """The PQ code size: explicit, or what a tier's budget leaves after the rest of what NemoANN holds."""
        N, d = self.prep.N, self.prep.d
        b = budget_bytes(self.params)
        if b is None:
            return min(int(self.params.get("pq_bytes", 32)), d, 256)
        pq = int((b - self.model_bytes(0, nnz)) // (N * self.MEM_PQ))
        if pq < 1:
            floor = self.model_bytes(1, nnz) + float(self.params["budget_gb"]) * 1e9 - b
            raise Unavailable(f"does not fit: a budget of {self.params['budget_gb']} GB is below NemoANN's floor of "
                              f"{floor / 1e9:.2f} GB (neighbour store, labels, navigation graph, 1-byte codes, the "
                              "reserve, by the measured model)")
        return min(pq, d, 256)

    def graph_identity(self):
        """What identifies the disk index NemoANN reads: its own build's parameters, or, on DiskANN's graph, DiskANN's
        graph parameters with the index file's size and modification time (a DiskANN rebuild changes them, and the
        neighbour store and navigation graph must then be rebuilt too)."""
        p = self.params
        if p.get("index_from") != "diskann":
            return dict(R=p.get("R", 96), L=p.get("L", 128))
        src = os.path.join(os.path.dirname(self.work), "diskann")
        dj, di = os.path.join(src, "build.json"), os.path.join(src, "disk_disk.index")
        if not os.path.exists(di) or not os.path.exists(dj):
            raise Unavailable(f"index_from diskann: no DiskANN index in {src} (build it first; runsys keeps it for "
                              "NemoANN, and the cap axis keeps its build)")
        st = os.stat(di)
        g = json.load(open(dj))
        return dict(index_from="diskann", R=g.get("R"), L=g.get("L"), graph=g.get("graph"), size=st.st_size,
                    mtime_ns=st.st_mtime_ns)

    def build(self, threads):
        self._dir()
        os.makedirs(self.work, exist_ok=True)
        p, N, d = self.params, self.prep.N, self.prep.d
        labels, nnz = self.write_labels()
        pq = self.pq_bytes(nnz)
        binf = os.path.join(self.work, "corpus32.bin")
        R, L = p.get("R", 96), p.get("L", 128)
        # the build is long (a quarter of an hour at 1.2M rows on 4 cores): an index kept from an earlier run with
        # --keep-work, for the same corpus, graph and parameters, is reused, as ACORN's is
        graph = self.graph_identity()
        tag = dict(N=N, d=d, graph=graph, pq_bytes=pq, R_max=p.get("R_max", 32),
                   nav=[p.get("nav_sample", 0.01), p.get("nav_R", 32), p.get("nav_L", 64)], labels=labels)
        bj = os.path.join(self.work, "build.json")
        old = json.load(open(bj)) if os.path.exists(bj) else {}
        if old.get("tag") == tag:
            return dict(old, reused=True)
        info = dict(pq_bytes=pq, R_max=p.get("R_max", 32), labels=labels, label_entries=nnz, tag=tag,
                    R=graph["R"], L=graph["L"], index_from=p.get("index_from"),
                    model_bytes=int(self.model_bytes(pq, nnz)),
                    **{k: p[k] for k in ("budget_gb", "reserve_gb") if k in p})
        same_index = {k: v for k, v in old.get("tag", {}).items() if k != "pq_bytes"} == \
            {k: v for k, v in tag.items() if k != "pq_bytes"}
        # no build.json while the index changes, so that a failed build or PQ rewrite leaves none naming the old codes
        if os.path.exists(bj):
            os.remove(bj)
        if same_index:
            # the same index with another PQ size (a memory tier's): the PQ codes alone are rewritten
            write_f32_bin(self.prep, binf)
            self._run([self._tool("nemoann_bench"), "pq", self.prefix(), binf, str(pq)], "PQ build")
            os.remove(binf)
            with open(bj, "w") as f:
                json.dump(dict(info, pq_only=True), f)
            return dict(info, pq_only=True)
        if p.get("index_from") == "diskann":
            dst = self.prefix() + "_disk.index"
            if os.path.lexists(dst):
                os.remove(dst)
            os.symlink(os.path.join(os.path.dirname(self.work), "diskann", "disk_disk.index"), dst)
            check_disk(self.work, N * d * 4, [binf])
            write_f32_bin(self.prep, binf)
            self._run([self._tool("nemoann_bench"), "pq", self.prefix(), binf, str(pq)], "PQ build")
        else:
            node = d * 4 + 4 * (R + 1)
            dst = self.prefix() + "_disk.index"
            if os.path.islink(dst):
                os.remove(dst)
            check_disk(self.work, N * d * 4 + N * (4096 if node > 2048 else node) * 1.05, [binf, dst])
            write_f32_bin(self.prep, binf)
            self._run([self._tool("build_disk_index"), "float", binf, self.prefix(), str(R), str(L), str(pq),
                       str(p.get("build_ram_gb", 8)), str(threads), "l2", "pq"], "disk index build")
        # the navigation graph: a Vamana graph over a 1% sample, as prepare.sh builds it
        self._run([self._tool("utils/gen_random_slice"), "float", binf, self.prefix() + "_sample",
                   str(p.get("nav_sample", 0.01))], "navigation sample")
        self._run([self._tool("build_memory_index"), "float", self.prefix() + "_sample_data.bin",
                   self.prefix() + "_sample_ids.bin", self.prefix() + "_mem.index", str(p.get("nav_R", 32)),
                   str(p.get("nav_L", 64)), "1.2", str(threads), "l2"], "navigation graph build")
        for f in ("corpus32.bin", "nemo_sample_data.bin", "nemo_sample_ids.bin"):
            if os.path.exists(os.path.join(self.work, f)):
                os.remove(os.path.join(self.work, f))
        # the neighbour store, read from the disk index once here so that a capped process only loads it (an older
        # store is removed first: the tool loads one it finds rather than rebuilding it)
        store = f"{self.prefix()}_nbr_store_R{info['R_max']}.bin"
        if os.path.exists(store):
            os.remove(store)
        self._run([self._tool("nemoann_bench"), "nbrstore", self.prefix(), str(info["R_max"])], "neighbour store")
        with open(os.path.join(self.work, "build.json"), "w") as f:
            json.dump(info, f)
        return info

    def load(self):
        info = json.load(open(os.path.join(self.work, "build.json")))
        self.labels = info["labels"]
        p = self.params
        self.sq_core = aux_core(p, self.core, self.cores)
        if self.core is not None and self.sq_core is None:
            raise Unavailable(f"no core for NemoANN's io_uring poller apart from the timing core {self.core} and its "
                              "sibling: give params aux_core or $SUITE_AUX_CORE")
        self._serve([self._tool("nemoann_bench"), "serve", self.prefix(), self.prep.f("queries.npy"),
                     self.labels_path(), str(info["R_max"]), str(p.get("mem_L", 10))],
                    {} if self.sq_core is None else dict(NEMO_SQPOLL_CPU=str(self.sq_core)))
        self.label = -1
        # one search before returning, so that the index and its ring are set up (in this process's cgroup) before a
        # cap is set
        self.qi = 0
        self.approx(None, 1, dict(L=10))
        self.own_ms = None
        info.update(sqpoll_core=self.sq_core, memory=self.memory())
        return info

    def memory(self):
        """What the driver holds, measured: its VmRSS and RssAnon after each stage of the load, and the parts' files."""
        self.srv.stdin.write(b"m\n")
        self.srv.stdin.flush()
        n = int(np.frombuffer(self.srv.stdout.read(8), np.int64)[0])
        m = np.frombuffer(self.srv.stdout.read(8 * n), np.float64)
        st = ("start", "index", "navigation", "labels", "neighbours")
        out = {f"anon_kb_{s}": int(m[2 * i + 1]) for i, s in enumerate(st)}
        out.update(rss_kb=int(m[8]), anon_kb=int(m[9]))
        out.update({f"{k}_bytes": int(v) for k, v in zip(("pq", "navigation", "labels", "neighbours", "disk_index"),
                                                           m[10:15])})
        return out

    def set_visible(self, ids, name=None):
        self.vis = ids
        if ids is None:
            self.label = -1
            return
        if name not in self.labels:
            raise RuntimeError(f"nemoann: no label for the visible set {name} (the build saw {list(self.labels)})")
        self.label = self.labels[name]

    def approx(self, q, k, p):
        ids, st = self._ask(f"q {self.qi} {k} {max(p['L'], k)} {p.get('W', 32)} {self.label}\n")
        # NemoANN's own counters for this search: SSD reads and their bytes, nodes tunnelled through, PQ distances,
        # the time polling I/O and tunnelling (us)
        self.qstats = dict(reads=int(st[0]), read_kb=round(float(st[1]) / 1024, 1), tunnels=int(st[2]),
                           cmps=int(st[3]), io_us=round(float(st[4]), 1), tunnel_us=round(float(st[5]), 1))
        return ids
