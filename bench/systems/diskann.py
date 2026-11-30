# DiskANN's SSD index (Subramanya et al., NeurIPS 2019), from microsoft/DiskANN's C++ release 0.7.0 (the code the
# diskannpy 0.7.0 wheel wraps) through ../native/diskann_bench.cpp; install/diskann.sh builds it. The binary:
# params["bin"], else $DISKANN_BENCH, else diskann_bench on PATH.
#
# The index keeps PQ codes in memory and the graph with the full f32 vectors on disk, read with Linux AIO (O_DIRECT);
# L2 over the unit vectors (the order of inner product). R 64 and build list L 100, as
# ../threshold-db/capped/diskann_capped.py. What it holds in memory is sized in one of three ways (recorded with the
# build): params["pq_bytes"] a vector; or to fill a tier's memory budget, params["budget_gb"] less params["reserve_gb"]
# (base.budget_bytes), by the measured model below: the PQ codes as large as the budget allows up to d bytes, and what
# is left over (once the codes are d bytes) filled with DiskANN's node cache (vectors and neighbour lists of the nodes
# nearest the medoid, at most 10% of them; params["node_cache"] False turns it off), "does not fit" below a byte a
# vector; or else, for the synthetic cap axis, params["pq_fraction"] (0.05) of the dataset's size (N x d x 4 bytes),
# half the 10% cap, so that one index serves every cap. Approximate k-NN with search list L from the grid, beam width 2,
# unfiltered only (the suite's visible sets are given at query time, which the SSD index does not take).
import json
import os
import shutil
import subprocess

from .base import PipeServer, Unavailable, budget_bytes, check_disk, write_f32_bin


class DiskANN(PipeServer):
    name = "diskann"
    types = ("approx",)
    filters = False
    nstats = 6
    budgeted = True
    # the driver's anonymous memory, measured (bench/README.md, "A memory tier's budget"): a fixed part, a part a row,
    # each PQ byte a row, and each cached node beyond its vector (aligned to 8 floats) and neighbour list
    MEM_FIXED = 15e6
    MEM_ROW = 0.0
    MEM_PQ = 1.0
    MEM_NODE_EXTRA = 400

    def _bin(self):
        b = self.params.get("bin") or os.environ.get("DISKANN_BENCH") or shutil.which("diskann_bench")
        if not b or not os.path.exists(b):
            raise Unavailable("diskann_bench is not built (install/diskann.sh) or not given ($DISKANN_BENCH)")
        return b

    def prefix(self):
        return os.path.join(self.work, "disk")

    def node_bytes(self):
        d, R = self.prep.d, self.params.get("R", 64)
        return 4 * (-(-d // 8) * 8) + 4 * (R + 1) + self.MEM_NODE_EXTRA

    def model_bytes(self, pq, nodes=0):
        """What the driver is expected to hold with `pq` code bytes a vector and `nodes` cached."""
        return self.MEM_FIXED + self.prep.N * (self.MEM_ROW + self.MEM_PQ * pq) + nodes * self.node_bytes()

    def mem_size(self):
        """(PQ bytes a vector, or 0 to let DiskANN derive it; the budget in GiB DiskANN is given; nodes to cache)."""
        N, d = self.prep.N, self.prep.d
        b = budget_bytes(self.params)
        if self.params.get("pq_bytes"):
            return min(int(self.params["pq_bytes"]), d), min(int(self.params["pq_bytes"]), d) * N / 2 ** 30, 0
        if b is None:
            return 0, self.params.get("pq_fraction", 0.05) * self.prep.dataset_bytes() / 1e9, 0
        pq = min(int((b - self.model_bytes(0)) // (N * self.MEM_PQ)), d, 512)
        if pq < 1:
            floor = self.model_bytes(1) + float(self.params["budget_gb"]) * 1e9 - b
            raise Unavailable(f"does not fit: a budget of {self.params['budget_gb']} GB is below DiskANN's floor of "
                              f"{floor / 1e9:.2f} GB (1-byte codes and the reserve, by the measured model)")
        nodes = 0
        if self.params.get("node_cache", True):
            nodes = int(min(0.1 * N, max(0, b - self.model_bytes(pq)) // self.node_bytes()))
        return pq, pq * N / 2 ** 30, nodes

    def build(self, threads):
        b = self._bin()
        os.makedirs(self.work, exist_ok=True)
        N, d = self.prep.N, self.prep.d
        binf = os.path.join(self.work, "corpus32.bin")
        pq_bytes, pq_gb, nodes = self.mem_size()
        R, L = self.params.get("R", 64), self.params.get("L", 100)
        # a graph kept from an earlier build (--keep-work, or the cap axis's build) of the same corpus, R and L is
        # reused when the PQ size is given (pq_bytes or budget_gb): as it is for the same size, and for another (a
        # memory tier's) after rewriting the PQ codes alone (diskann_bench pq: minutes, where the graph takes hours
        # at scale)
        graph = dict(N=N, d=d, R=R, L=L)
        bj = os.path.join(self.work, "build.json")
        old = json.load(open(bj)) if os.path.exists(bj) else {}
        same_graph = bool(pq_bytes) and old.get("graph") == graph and os.path.exists(self.prefix() + "_disk.index")
        info = dict(R=R, L=L, graph=graph, pq_bytes=pq_bytes or None, pq_ram_gb=round(pq_gb, 4), cache_nodes=nodes,
                    pq_only=same_graph,
                    **{k: self.params[k] for k in ("pq_fraction", "budget_gb", "reserve_gb") if k in self.params})
        if same_graph and old.get("pq_bytes") == pq_bytes:
            info.update(pq_only=False)
            with open(bj, "w") as f:
                json.dump(info, f)
            return dict(info, reused=True)
        if not same_graph:
            # the f32 corpus file, the graph build's own copy of it, and the index (a node per 4 KiB sector or less)
            node = d * 4 + 4 * (R + 1)
            check_disk(self.work, 2 * N * d * 4 + N * (4096 if node > 2048 else node) * 1.05, [binf])
        # no build.json while the index changes, so that a failed build or PQ rewrite leaves none naming the old codes
        if os.path.exists(bj):
            os.remove(bj)
        # a corpus file already in place is used as it is: written ahead, it lets corpus32.npy go before a build that
        # needs the disk (about 2 + 2 + 4 GB at a million 512-d vectors: this file, the graph build's copy, the index)
        write_f32_bin(self.prep, binf)
        if same_graph:
            cmd = [b, "pq", binf, self.prefix(), str(pq_bytes)]
        else:
            cmd = [b, "build", binf, self.prefix(), str(R), str(L), f"{pq_gb:.6f}",
                   str(self.params.get("build_ram_gb", 4)), str(threads)] + ([str(pq_bytes)] if pq_bytes else [])
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        os.remove(binf)
        if r.returncode:
            raise Unavailable(f"diskann_bench {cmd[1]} failed ({r.returncode}): {r.stderr[-2000:]}")
        with open(bj, "w") as f:
            json.dump(info, f)
        return info

    def load(self):
        b = self._bin()
        info = json.load(open(os.path.join(self.work, "build.json")))
        # the node cache is filled at load, from the budget, so one graph and its codes serve every budget that
        # chooses them
        nodes = self.mem_size()[2]
        self._serve([b, "serve", self.prefix(), self.prep.f("queries.npy")] + ([str(nodes)] if nodes else []))
        # one search before returning, so that the index is loaded (in this process's cgroup) before a cap is set
        self.qi = 0
        self.approx(None, 1, dict(L=10, beam=1))
        self.own_ms = None
        return dict(info, cache_nodes=nodes, model_bytes=int(self.model_bytes(info.get("pq_bytes") or 0, nodes)))

    def approx(self, q, k, p):
        ids, st = self._ask(f"q {self.qi} {k} {max(p['L'], k)} {p.get('beam', 2)}\n")
        # DiskANN's own counters for this search: reads, rounds (each waits for its beam's reads), distances, the
        # time in I/O and in CPU (us), the bytes read
        self.qstats = dict(reads=int(st[0]), rounds=int(st[1]), cmps=int(st[2]), io_us=round(float(st[3]), 1),
                           cpu_us=round(float(st[4]), 1), read_kb=round(float(st[5]) / 1024, 1))
        return ids
