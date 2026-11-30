# Qdrant (github.com/qdrant/qdrant, the Rust server; install/qdrant.sh fetches its static release binary), configured
# as its documentation sets it up for data larger than memory: the vectors on disk (`on_disk`, float16 datatype), the
# HNSW graph on disk (`hnsw_config.on_disk`), quantised vectors held in memory (`always_ram`), and each search rescored
# from the vectors on disk. Inner product (Dot) over the unit vectors. The binary: params["bin"], else $QDRANT_BIN,
# else qdrant on PATH. The adapter speaks REST with the standard library (orjson, when installed, only speeds up the
# upload).
#
# Visible sets: each is a value of the keyword payload field `vis` (a row holds the names of the sets it is in),
# indexed before the graph is built so that Qdrant adds its per-value links (payload_m); a filtered query matches its
# set's name, inside Qdrant's filterable HNSW (or its own exact pass over the payload index when the set is small,
# by Qdrant's planner). Unfiltered queries have no filter.
#
# Quantisation (the part held in memory), params["quantization"]: "int8" (scalar, quantile 0.99), "binary", "none",
# or "auto" (the default): given a tier's budget (params["budget_gb"], base.budget_bytes), int8 where the measured model
# of what the server holds with int8 codes (MEM_*) fits in it, else binary where that fits, else "does not fit"; with
# no budget, int8. Searches rescore with
# params oversampling (grid, default 2) from the vectors on disk.
#
# The server runs as this process's child, so under a cap (runsys.py --cap) it is inside the run's memory cgroup.
# Build: the server on the build cores (this process's), the collection created with indexing off, the rows uploaded
# in batches of 1,000 over `threads` connections, indexing switched on, and the build done when the collection is
# green with every vector indexed; then the server stops. Queries: the server restarted on the stored collection,
# pinned to the timing core with one search thread and one HTTP worker (taskset; its own thread pools then size
# themselves to one CPU). Each query's time is the server's own `time` (the handler's, without the client round trip),
# as ACORN's adapter reports its search call's; Qdrant's hardware counters for the request go to the query stats.
# Segments: params["segments"] (1), with no size limit below the collection, so one graph is searched.
import http.client
import json
import os
import shutil
import socket
import subprocess
import threading
import time

import numpy as np

from capmem import proc_status_kb

from .base import System, Unavailable, budget_bytes, prep_filters, spawn, stop

try:
    import orjson
except ImportError:
    orjson = None

COLL = "bench"


def _dumps(obj):
    if orjson is not None:
        return orjson.dumps(obj, option=orjson.OPT_SERIALIZE_NUMPY)
    return json.dumps(obj, default=lambda a: a.tolist()).encode()


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Qdrant(System):
    name = "qdrant"
    types = ("approx",)
    disk = True
    budgeted = True

    def _bin(self):
        b = self.params.get("bin") or os.environ.get("QDRANT_BIN") or shutil.which("qdrant")
        if not b or not os.path.exists(b):
            raise Unavailable("the qdrant binary is not fetched (install/qdrant.sh) or not given ($QDRANT_BIN)")
        return b

    # ---- the server ----
    def _start(self, cores, search_threads):
        """Starts the server on the stored collection (under `cores`, a taskset list, or the inherited affinity)."""
        self.port = _free_port()
        env = dict(os.environ,
                   QDRANT__SERVICE__HOST="127.0.0.1", QDRANT__SERVICE__HTTP_PORT=str(self.port),
                   QDRANT__SERVICE__GRPC_PORT=str(_free_port()), QDRANT__SERVICE__HARDWARE_REPORTING="true",
                   QDRANT__STORAGE__STORAGE_PATH=os.path.join(self.work, "storage"),
                   QDRANT__STORAGE__SNAPSHOTS_PATH=os.path.join(self.work, "snapshots"),
                   QDRANT__STORAGE__PERFORMANCE__MAX_SEARCH_THREADS=str(search_threads),
                   QDRANT__STORAGE__PERFORMANCE__ASYNC_SCORER=str(bool(self.params.get("async_scorer"))).lower(),
                   QDRANT__TELEMETRY_DISABLED="true", QDRANT__LOG_LEVEL="WARN")
        if search_threads == 1:
            env["QDRANT__SERVICE__MAX_WORKERS"] = "1"
        self.log = open(os.path.join(self.work, "qdrant.log"), "ab")
        # killed with the runner (base.spawn), so that no server outlives its run
        self.srv = spawn([self._bin()], cores, cwd=self.work, stdout=self.log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, env=env)
        self.conn = None
        for _ in range(600):
            self._alive("at start")
            try:
                if self._req("GET", "/readyz", raw=True):
                    break
            except (http.client.HTTPException, OSError):
                pass
            time.sleep(0.1)
        else:
            raise Unavailable("qdrant did not start in a minute")

    def _alive(self, when):
        if self.srv.poll() is not None:
            raise Unavailable(f"qdrant stopped {when} (exit {self.srv.returncode}); see {self.log.name}")

    def _wait(self, ok, what, timeout):
        """Polls the collection until ok(its info), the server alive, for at most `timeout` s."""
        t0 = time.time()
        while True:
            r = self._req("GET", f"/collections/{COLL}")["result"]
            if ok(r):
                return r
            self._alive(what)
            if time.time() - t0 > timeout:
                raise Unavailable(f"qdrant: {what} not done after {timeout} s (status {r.get('status')})")
            time.sleep(0.5)

    def _req(self, method, path, body=None, raw=False):
        """One REST request on a kept connection (reopened once if the server closed it)."""
        data = _dumps(body) if body is not None and not isinstance(body, bytes) else body
        for attempt in (0, 1):
            if self.conn is None:
                self.conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3600)
            try:
                self.conn.request(method, path, body=data, headers={"Content-Type": "application/json"})
                r = self.conn.getresponse()
                out = r.read()
                break
            except (http.client.HTTPException, OSError):
                self.conn.close()
                self.conn = None
                if attempt:
                    raise
        if raw:
            return r.status == 200
        res = json.loads(out)
        if r.status != 200:
            raise RuntimeError(f"qdrant {method} {path}: {r.status} {out[:500]!r}")
        return res

    def _stop(self):
        if getattr(self, "srv", None) is not None:
            if self.conn is not None:
                self.conn.close()
            stop(self.srv, timeout=120)  # terminated (it has no stdin to close), killed after 2 minutes
            self.srv = None
            self.log.close()

    # ---- build ----
    # the server's anonymous memory once settled, measured (bench/README.md, "A memory tier's budget"): a fixed part,
    # a part a row (its id tracker, payload index, graph bookkeeping and the allocator's share), and each byte of a
    # row's quantised vector
    MEM_FIXED = 20e6
    MEM_ROW = 158.0
    MEM_CODE = 1.16

    def model_bytes(self, q):
        N, d = self.prep.N, self.prep.d
        code = {"int8": d, "binary": -(-d // 8), "none": 0}[q]
        return self.MEM_FIXED + N * (self.MEM_ROW + self.MEM_CODE * code)

    def quantization(self):
        q = self.params.get("quantization", "auto")
        if q != "auto":
            return q
        b = budget_bytes(self.params)
        if b is None or self.model_bytes("int8") <= b:
            return "int8"
        if self.model_bytes("binary") <= b:
            return "binary"
        floor = self.model_bytes("binary") + float(self.params["budget_gb"]) * 1e9 - b
        raise Unavailable(f"does not fit: a budget of {self.params['budget_gb']} GB is below Qdrant's floor of "
                          f"{floor / 1e9:.2f} GB (binary quantisation and the reserve, by the measured model)")

    def build(self, threads):
        self._bin()
        if os.path.exists(self.work):
            shutil.rmtree(self.work)
        os.makedirs(self.work)
        q = self.quantization()
        self._start(None, threads)  # this process's cores: the build cores
        try:
            info = self._build(threads, q)
            # opened once more and closed: the first opening after the upload replays its write-ahead log, holding
            # about twice the anonymous memory of later openings (yahoo-minilm-384, binary: 253 MiB, then 136), so the
            # build ends with that done and the runs open a settled collection
            self._stop()
            self._start(None, threads)
            self._wait(lambda r: r["status"] in ("green", "grey"), "reopening the collection", 3600)
        finally:
            self._stop()
        info["disk_bytes"] = self.index_bytes()
        with open(os.path.join(self.work, "build.json"), "w") as f:
            json.dump(info, f)
        return info

    def _build(self, threads, q):
        p, N, d = self.params, self.prep.N, self.prep.d
        m = p.get("m", 16)
        quant = {"int8": {"scalar": {"type": "int8", "quantile": p.get("quantile", 0.99), "always_ram": True}},
                 "binary": {"binary": {"always_ram": True}}, "none": None}[q]
        seg = p.get("segments", 1)
        coll = {"vectors": {"size": d, "distance": "Dot", "on_disk": True, "datatype": "float16"},
                "hnsw_config": {"m": m, "ef_construct": p.get("ef_construct", 100), "on_disk": True,
                                "payload_m": p.get("payload_m", m), "max_indexing_threads": threads},
                "optimizers_config": {"indexing_threshold": 0, "default_segment_number": seg,
                                      # a size limit well above the collection's share (Qdrant's estimate of a
                                      # segment counts more than its f16 vectors), so that `segments` graphs result
                                      "max_segment_size": int(N * d * 4 * 4 / 1024 / seg) + 1024},
                "on_disk_payload": True}
        if quant:
            coll["quantization_config"] = quant
        self._req("PUT", f"/collections/{COLL}", coll)
        self._req("PUT", f"/collections/{COLL}/index?wait=true", {"field_name": "vis", "field_schema": "keyword"})
        # each row's payload: the names of the visible sets it is in
        names = prep_filters(self.prep)
        if len(names) > 63:
            raise Unavailable(f"qdrant adapter: {len(names)} visible sets, more than the 63 its row mask holds")
        mask = np.zeros(N, np.uint64)
        for b, n in enumerate(names):
            mask[self.prep.vis(n)] |= np.uint64(1 << b)
        X = self.prep.corpus()
        t = time.time()
        B = p.get("batch", 1000)
        starts = list(range(0, N, B))
        err = []

        def upload(chunk):
            s = Qdrant.__new__(Qdrant)  # a connection of its own
            s.port, s.conn = self.port, None
            try:
                for i in chunk:
                    j = min(i + B, N)
                    pay = [{"vis": [n for b, n in enumerate(names) if int(bits) >> b & 1]} if bits else {}
                           for bits in mask[i:j]]
                    s._req("PUT", f"/collections/{COLL}/points?wait=true",
                           {"batch": {"ids": np.arange(i, j), "vectors": np.asarray(X[i:j], dtype=np.float32),
                                      "payloads": pay}})
            except Exception as e:  # noqa: BLE001 (reported below)
                err.append(e)
            finally:
                if s.conn is not None:
                    s.conn.close()

        ts = [threading.Thread(target=upload, args=(starts[w::threads],)) for w in range(threads)]
        for x in ts:
            x.start()
        for x in ts:
            x.join()
        if err:
            raise Unavailable(f"qdrant upload failed: {err[0]}")
        upload_s = time.time() - t
        # indexing on; done when the collection is green, the optimiser idle and every vector indexed
        t = time.time()
        self._req("PATCH", f"/collections/{COLL}", {"optimizers_config": {"indexing_threshold": 1}})
        r = self._wait(lambda r: r["status"] == "green" and r.get("optimizer_status") == "ok"
                       and r.get("points_count") == N and r.get("indexed_vectors_count", 0) >= N,
                       "indexing", p.get("index_timeout_h", 48) * 3600)
        index_s = time.time() - t
        return dict(quantization=q, model_bytes=int(self.model_bytes(q)), m=m, ef_construct=p.get("ef_construct", 100),
                    segments=r.get("segments_count"),
                    upload_s=round(upload_s, 1), index_s=round(index_s, 1),
                    server_rss_after_build_kb=proc_status_kb("VmRSS", self.srv.pid),
                    **{k: p[k] for k in ("budget_gb", "reserve_gb") if k in p})

    # ---- queries ----
    def load(self):
        info = json.load(open(os.path.join(self.work, "build.json")))
        self._start(self.core, 1)
        # wait for the collection to load (green, or grey: optimisations Qdrant would start only on the next update,
        # such as the empty segment it adds on opening, so none runs on the timing core while the queries do), then
        # one search, so that it is set up before a cap is set
        self._wait(lambda r: r["status"] in ("green", "grey"), "opening the collection",
                   self.params.get("open_timeout_s", 3600))
        self.vis_name = None
        self.qi = 0
        self.approx(np.asarray(self.prep.queries()[0], dtype=np.float32), 1, dict(ef=16))
        self.own_ms = None
        # the server's allocator returns what opening the collection used over some seconds (measured on glove-100:
        # 404 MiB anonymous at once, 271 MiB 20 s later, in steps up to 5 s apart): wait until it holds steady (no
        # drop of 1% in 10 s, jemalloc's decay time; at most params settle_s, 90), so that a cap is set against what it
        # holds, not what it held while loading
        t0, last, since = time.time(), proc_status_kb("RssAnon", self.srv.pid), time.time()
        while time.time() - t0 < self.params.get("settle_s", 90) and time.time() - since < 10:
            time.sleep(0.5)
            now = proc_status_kb("RssAnon", self.srv.pid)
            if now < last * 0.99:
                last, since = now, time.time()
        info.update(settle_s=round(time.time() - t0, 1), server_rss_kb=proc_status_kb("VmRSS", self.srv.pid),
                    server_anon_kb=proc_status_kb("RssAnon", self.srv.pid),
                    server_file_kb=proc_status_kb("RssFile", self.srv.pid))
        return info

    def single_thread(self):
        if getattr(self, "srv", None) is None:
            self.load()

    def index_bytes(self):
        return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(os.path.join(self.work, "storage"))
                   for f in fs)

    def data_files(self):
        return [os.path.join(self.work, "storage")]

    def set_visible(self, ids, name=None):
        self.vis = ids
        self.vis_name = None if ids is None else name

    def approx(self, q, k, p):
        body = {"query": np.asarray(q, dtype=np.float32), "limit": k, "with_payload": False, "with_vector": False,
                "params": {"hnsw_ef": max(p["ef"], k),
                           "quantization": {"rescore": True, "oversampling": p.get("oversampling", 2.0)}}}
        if self.vis_name is not None:
            body["filter"] = {"must": [{"key": "vis", "match": {"value": self.vis_name}}]}
        r = self._req("POST", f"/collections/{COLL}/points/query", body)
        self.own_ms = float(r["time"]) * 1e3
        hw = (r.get("usage") or {}).get("hardware") or {}
        self.qstats = {k: v for k, v in hw.items() if isinstance(v, (int, float))}
        return np.array([x["id"] for x in r["result"]["points"]], dtype=np.int64)

    def query_stats(self):
        return getattr(self, "qstats", None)

    def close(self):
        self._stop()
