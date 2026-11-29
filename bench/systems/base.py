# The adapter interface. A system builds over the prepared corpus and answers, one query at a time on one thread:
#   knn(q, k)              exact k-NN, entity ids best first                      (type "exact")
#   range(q, t)            every entity id with q.x >= t                          (type "threshold")
#   approx(q, k, param)    approximate k-NN at one of the grid's settings        (type "approx")
# all under the visible set last given to set_visible(ids) (None: everything). `types` says which it supports;
# `settings(qtype, filtered)` lists variants run as separate rows (e.g. a flat index under a visible set through an
# id selector and over a compacted copy), chosen with use(setting) before the queries.
# `rounding` is the precision of the stored vectors and of the query as the system computes with them, for the check's
# rounding allowance: "f16" (vectors and query rounded to f16, products accumulated exactly) or "f32" (f32 vectors and
# query, f32 accumulation).
#
# Under a memory cap (capmem.py, runsys.py --cap): a system with `disk = True` builds in one uncapped process
# (build(), leaving its index in the work directory), then each capped process calls load() inside its cgroup, which
# opens that index without rebuilding. data_files() are the files that hold its data (dropped from the page cache before
# the cap is set), and evict_cold() drops what a cold query must read again (default: the cgroup's page cache).
# A system that keeps its data in anonymous memory (`disk = False`) is built inside each capped process and the cap set
# after, so a cap below what it holds is refused: it does not fit. `filters = False`: the system takes no visible set; `unfiltered = False`: it runs the
# filtered cells only.
import os
import time

import numpy as np


class Unavailable(Exception):
    """The system cannot run here (a library missing or not built); the message says why."""


class System:
    name = ""
    types = ()
    rounding = "f32"
    disk = False
    filters = True
    unfiltered = True
    # the Python that runs this system ("" this one); e.g. DiskANN's own venv
    python_env = ""

    def __init__(self, prep, work, params, core=None):
        self.prep, self.work, self.params, self.core = prep, work, params, core
        # the cores this process may use, taken before runsys pins its thread to the timing core
        self.cores = sorted(os.sched_getaffinity(0))
        self.vis = None
        self.setting = None

    # ---- build (several threads allowed) ----
    def build(self, threads):
        raise NotImplementedError

    def single_thread(self):
        """Called after the build, before any timed query: one thread from here on."""

    def load(self):
        """Opens the index build() left in the work directory (disk systems)."""
        raise NotImplementedError

    def data_files(self):
        return [self.work]

    def counters(self):
        """The system's own cumulative counters, read before and after a query under a cap (numbers only)."""
        return {}

    def query_stats(self):
        """Statistics of the last query the system reports itself (a dict), or None."""
        return None

    def io_pids(self):
        """The processes whose storage reads count as this system's (a server it drives, too)."""
        return [os.getpid()]

    def server_kib(self):
        """The resident memory (VmRSS, kB) of the servers this system drives (its io_pids other than this process),
        added to what the run records as held."""
        tot = 0
        for pid in self.io_pids():
            if pid != os.getpid():
                try:
                    for l in open(f"/proc/{pid}/status"):
                        if l.startswith("VmRSS:"):
                            tot += int(l.split()[1])
                except OSError:
                    pass
        return tot

    def evict_cold(self, cg):
        cg.reclaim()

    def index_bytes(self):
        return 0

    # ---- queries ----
    def set_visible(self, ids, name=None):
        """ids: sorted int32 entity ids, or None; name: the visible set's name (its file is prep's vis_<name>.npy)."""
        self.vis = ids

    def settings(self, qtype, filtered):
        return ["default"]

    def use(self, setting):
        self.setting = setting

    def knn(self, q, k):
        raise NotImplementedError

    def range(self, q, t):
        raise NotImplementedError

    def approx(self, q, k, param):
        raise NotImplementedError

    def approx_grid(self):
        return self.params.get("approx", [])

    def approx_grid_for(self, setting):
        """The approximate grid run under `setting` (a setting with a dial of its own sweeps that)."""
        return self.approx_grid()

    # a system that times its own queries (a server, say) sets this after each call, in ms
    own_ms = None

    def close(self):
        pass


def pin_thread(core):
    """Pins the calling thread to one core (Linux: pid 0 is the calling thread)."""
    if core is not None:
        os.sched_setaffinity(0, {core})


def aux_core(params, core, cores):
    """A second core for a system's helper thread that must not share the timing core (NemoANN's io_uring polling
    thread): params["aux_core"], else $SUITE_AUX_CORE, else the first of `cores` (the process's cores before its thread
    was pinned: the build cores, idle while the queries run) on another physical core than `core`. None when there is
    no such core."""
    if params.get("aux_core") is not None:
        return int(params["aux_core"])
    if os.environ.get("SUITE_AUX_CORE"):
        return int(os.environ["SUITE_AUX_CORE"])
    if core is None:
        return None
    try:
        with open(f"/sys/devices/system/cpu/cpu{core}/topology/thread_siblings_list") as f:
            sib = set()
            for part in f.read().strip().split(","):
                a, _, b = part.partition("-")
                sib |= set(range(int(a), int(b or a) + 1))
    except OSError:
        sib = {core}
    free = sorted(set(cores) - sib)
    return free[0] if free else None


def write_f32_bin(prep, path):
    """The corpus in DiskANN's binary format (i32 N, i32 d, then N x d f32), as DiskANN's and NemoANN's builds read
    it; a file already in place with the right size is kept (written ahead, it lets corpus32.npy go first)."""
    N, d = prep.N, prep.d
    if os.path.exists(path) and os.path.getsize(path) == 8 + 4 * N * d:
        return
    X = prep.corpus()
    with open(path + ".part", "wb") as f:
        f.write(np.array([N, d], "<i4").tobytes())
        for i in range(0, N, 100_000):
            f.write(np.ascontiguousarray(X[i:i + 100_000], dtype="<f4").tobytes())
    os.replace(path + ".part", path)


def prep_filters(prep):
    """The names of the visible sets the prep holds (vis_<name>.npy), in the prep's order."""
    return list(prep.meta.get("filters", {}))


def budget_bytes(params):
    """A tier's total memory budget for a disk system (params["budget_gb"], in 1e9 bytes) less what the process needs
    besides its index (params["reserve_gb"], default 0.3: the runner, the driver's buffers, the queries), or None when
    no budget is given. The system sizes the part it holds in memory (its compressed codes) to what remains."""
    if params.get("budget_gb") is None:
        return None
    return float(params["budget_gb"]) * 1e9 - float(params.get("reserve_gb", 0.3)) * 1e9


def faiss_bitmap(ids, N):
    import faiss
    mask = np.zeros(N, bool)
    mask[ids] = True
    bits = np.packbits(mask, bitorder="little")
    return faiss.IDSelectorBitmap(N, faiss.swig_ptr(bits)), bits


class Timer:
    def __init__(self):
        self.t = time.time()

    def s(self):
        return time.time() - self.t
