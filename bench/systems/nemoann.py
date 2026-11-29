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
# the rest, up to min(d, 256); "does not fit" when less than a byte a vector remains.
#
# One search thread, pinned to the timing core; its io_uring ring's kernel polling thread (SQPOLL) is pinned to
# base.aux_core (another physical core, by default the first build core), since a poller sharing the search thread's
# core spins against it (measured: 40 times slower on glove-100). Beam width W 32 and mem_L 10, as the paper.
# Approximate k-NN over the grid's search list L; the time is the search call's own, as diskann_bench reports.
import json
import os
import shutil
import subprocess

import numpy as np

from .base import System, Unavailable, aux_core, budget_bytes, prep_filters, write_f32_bin


class NemoANN(System):
    name = "nemoann"
    types = ("approx",)
    disk = True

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

    def pq_bytes(self, nnz):
        """The PQ code size: explicit, or what a tier's budget leaves after the rest of what NemoANN holds."""
        N, d = self.prep.N, self.prep.d
        b = budget_bytes(self.params)
        if b is None:
            return min(int(self.params.get("pq_bytes", 32)), d, 256)
        r_max = self.params.get("R_max", 32)
        nav = 0.01 * N * (4 * d + 4 * (self.params.get("nav_R", 32) + 1) + 8)  # the 1% graph with its vectors
        rest = N * (4 * (r_max + 1) + 8 + 8) + 4 * nnz + nav  # neighbour store, row maps, labels, navigation graph
        pq = int((b - rest) // N)
        if pq < 1:
            floor = (rest + N) / 1e9 + float(self.params["budget_gb"]) - b / 1e9
            raise Unavailable(f"does not fit: a budget of {self.params['budget_gb']} GB is below NemoANN's floor of "
                              f"{floor:.2f} GB (neighbour store, labels, navigation graph, 1-byte codes, the reserve)")
        return min(pq, d, 256)

    def build(self, threads):
        self._dir()
        os.makedirs(self.work, exist_ok=True)
        p, N, d = self.params, self.prep.N, self.prep.d
        labels, nnz = self.write_labels()
        pq = self.pq_bytes(nnz)
        binf = os.path.join(self.work, "corpus32.bin")
        R, L = p.get("R", 96), p.get("L", 128)
        # the build is long (a quarter of an hour at 1.2M rows on 4 cores): an index kept from an earlier run with
        # --keep-work, for the same corpus and parameters, is reused, as ACORN's is
        tag = dict(N=N, d=d, R=R, L=L, pq_bytes=pq, R_max=p.get("R_max", 32), index_from=p.get("index_from"),
                   nav=[p.get("nav_sample", 0.01), p.get("nav_R", 32), p.get("nav_L", 64)], labels=labels)
        bj = os.path.join(self.work, "build.json")
        old = json.load(open(bj)) if os.path.exists(bj) else {}
        if old.get("tag") == tag:
            return dict(old, reused=True)
        info = dict(pq_bytes=pq, R_max=p.get("R_max", 32), labels=labels, label_entries=nnz, tag=tag,
                    **{k: p[k] for k in ("budget_gb", "reserve_gb") if k in p})
        # the same index with another PQ size (a memory tier's): the PQ codes alone are rewritten
        if {k: v for k, v in old.get("tag", {}).items() if k != "pq_bytes"} == \
                {k: v for k, v in tag.items() if k != "pq_bytes"}:
            write_f32_bin(self.prep, binf)
            self._run([self._tool("nemoann_bench"), "pq", self.prefix(), binf, str(pq)], "PQ build")
            os.remove(binf)
            info.update({k: old[k] for k in ("R", "L", "index_from") if k in old}, pq_only=True)
            with open(bj, "w") as f:
                json.dump(info, f)
            return info
        if p.get("index_from") == "diskann":
            src = os.path.join(os.path.dirname(self.work), "diskann")
            dj = os.path.join(src, "build.json")
            if not os.path.exists(os.path.join(src, "disk_disk.index")) or not os.path.exists(dj):
                raise Unavailable(f"index_from diskann: no DiskANN index in {src} (build it first, kept with "
                                  "--cap build)")
            dst = self.prefix() + "_disk.index"
            if os.path.lexists(dst):
                os.remove(dst)
            os.symlink(os.path.join(src, "disk_disk.index"), dst)
            info.update(index_from="diskann", **{k: v for k, v in json.load(open(dj)).items() if k in ("R", "L")})
            write_f32_bin(self.prep, binf)
            self._run([self._tool("nemoann_bench"), "pq", self.prefix(), binf, str(pq)], "PQ build")
        else:
            node = d * 4 + 4 * (R + 1)
            need = N * d * 4 + N * (4096 if node > 2048 else node) * 1.05
            free = shutil.disk_usage(self.work).free + (os.path.getsize(binf) if os.path.exists(binf) else 0)
            if need > free:
                raise Unavailable(f"does not fit on disk: the build needs about {need / 1e9:.1f} GB, "
                                  f"{free / 1e9:.1f} GB free")
            write_f32_bin(self.prep, binf)
            self._run([self._tool("build_disk_index"), "float", binf, self.prefix(), str(R), str(L), str(pq),
                       str(p.get("build_ram_gb", 8)), str(threads), "l2", "pq"], "disk index build")
            info.update(R=R, L=L)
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
        cmd = [self._tool("nemoann_bench"), "serve", self.prefix(), self.prep.f("queries.npy"), self.labels_path(),
               str(info["R_max"]), str(p.get("mem_L", 10))]
        if self.core is not None:
            cmd = ["taskset", "-c", str(self.core)] + cmd
        env = dict(os.environ, OMP_NUM_THREADS="1")
        self.sq_core = aux_core(p, self.core, self.cores)
        if self.core is not None and self.sq_core is None:
            raise Unavailable(f"no core for NemoANN's io_uring poller apart from the timing core {self.core} and its "
                              "sibling: give params aux_core or $SUITE_AUX_CORE")
        if self.sq_core is not None:
            env["NEMO_SQPOLL_CPU"] = str(self.sq_core)
        self.srv = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    env=env)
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

    def io_pids(self):
        return [os.getpid()] + ([self.srv.pid] if getattr(self, "srv", None) else [])

    def single_thread(self):
        if getattr(self, "srv", None) is None:
            self.load()

    def index_bytes(self):
        return sum(os.path.getsize(os.path.join(self.work, f)) for f in os.listdir(self.work))

    def set_visible(self, ids, name=None):
        self.vis = ids
        if ids is None:
            self.label = -1
            return
        if name not in self.labels:
            raise RuntimeError(f"nemoann: no label for the visible set {name} (the build saw {list(self.labels)})")
        self.label = self.labels[name]

    def approx(self, q, k, p):
        self.srv.stdin.write(f"q {self.qi} {k} {max(p['L'], k)} {p.get('W', 32)} {self.label}\n".encode())
        self.srv.stdin.flush()
        head = self.srv.stdout.read(16)
        if len(head) < 16:
            raise RuntimeError("nemoann_bench stopped")
        self.own_ms = float(np.frombuffer(head[:8], np.float64)[0])
        n = int(np.frombuffer(head[8:], np.int64)[0])
        ids = np.frombuffer(self.srv.stdout.read(8 * n), np.int64)
        st = np.frombuffer(self.srv.stdout.read(48), np.float64)
        # NemoANN's own counters for this search: SSD reads and their bytes, nodes tunnelled through, PQ distances,
        # the time polling I/O and tunnelling (us)
        self.qstats = dict(reads=int(st[0]), read_kb=round(float(st[1]) / 1024, 1), tunnels=int(st[2]),
                           cmps=int(st[3]), io_us=round(float(st[4]), 1), tunnel_us=round(float(st[5]), 1))
        return ids

    def query_stats(self):
        return getattr(self, "qstats", None)

    def close(self):
        if getattr(self, "srv", None):
            self.srv.stdin.close()
            self.srv.wait()
            self.srv = None
