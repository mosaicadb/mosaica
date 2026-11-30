# The sources the scale prep streams (prep_scale.py): where each corpus is read from, which of its rows each size of a
# population keeps, and its queries. A population is every size of one source that a suite names; one pass over the
# source writes all of them, and the sizes are nested.
#
#   laion-scale  LAION-400M's CLIP ViT-B/32 embeddings (datasets.py: LAION_URL), whole 1 GB parts downloaded one at a
#                time; a size keeps a uniform random fraction of every part's rows (seeded by part), smaller sizes a
#                prefix of the same per-part permutation.
#   deep1b       big-ann-benchmarks' Deep1B (`base.1B.fbin`, f32, 96 dimensions); a size is a prefix of the file, read
#                with HTTP range requests, so only the rows the largest size needs are downloaded.
#   msmarco      Cohere's embeddings of the MS MARCO v2.1 passages (TREC RAG 2024), 60 f16 .npy files on Hugging Face;
#                a size keeps a uniform random fraction of every file's blocks of `unit` consecutive rows (seeded by
#                file), smaller sizes a prefix of the same per-file permutation, read with range requests.
#
# Each source gives the population's sizes (N), the dimension, the queries (f64 unit vectors, their kinds and where
# they came from), an optional learn sample, and blocks of raw rows in output order with, per size, which rows it
# keeps. prep_scale.stream normalises and writes them.
import ast
import gzip
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datasets import DATASETS, DEEP_URL, LAION_URL, MSMARCO_URL  # noqa: E402
import prep as P  # noqa: E402

SEED = 20261117  # prep_scale's: LAION's per-part permutations depend on it
BLOCK = 65536


def log(*a):
    print(f"[prep-scale {time.strftime('%H:%M:%S')}]", *a, flush=True)


class NoRange(Exception):
    """The server answered a range request with something other than that range (206): it ignored the Range."""


def get_range(url, a, b, timeout=120):
    """Bytes a to b - 1 of a remote file, and the address that served them (after redirects). Anything but a 206
    answer is refused unread, so a server ignoring Range never sends the whole file."""
    req = urllib.request.Request(url, headers={"Range": f"bytes={a}-{b - 1}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if r.status != 206 or not (r.headers.get("Content-Range") or "").startswith(f"bytes {a}-{b - 1}/"):
            raise NoRange(f"{url}: HTTP {r.status}, Content-Range {r.headers.get('Content-Range')!r} "
                          f"for bytes {a}-{b - 1}")
        data = r.read(b - a + 1)
        return data, r.geturl()


def npy_header(url, descr="<f2"):
    """Shape of a remote .npy file and the byte offset of its data, from its first 256 bytes (a range request). The
    file must hold `descr` (little-endian f16 by default) in C order."""
    b, _ = get_range(url, 0, 256)
    hl = int.from_bytes(b[8:10], "little")
    h = ast.literal_eval(b[10:10 + hl].decode())
    if h["descr"] != descr or h["fortran_order"]:
        sys.exit(f"{url} holds {h['descr']} (fortran_order {h['fortran_order']}); expected {descr} in C order")
    return tuple(h["shape"]), 10 + hl


def download(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for attempt in range(5):
        r = subprocess.run(["curl", "-sSfL", "--retry", "3", "-o", path + ".part", url])
        if r.returncode == 0:
            os.replace(path + ".part", path)
            return path
        time.sleep(2 ** (attempt + 2))
    sys.exit(f"could not download {url}")


class RangeReader:
    """Byte ranges of one remote file, fetched by `workers` threads, `ahead` ranges in flight, returned in order.
    A redirecting address (Hugging Face's resolve) is followed, the address it serves from kept for the next ranges
    and dropped when it is refused (its signature expires). A range answered with anything but itself is retried."""

    def __init__(self, url, workers=8, ahead=16):
        self.url, self.workers, self.ahead = url, workers, ahead
        self.lock = threading.Lock()
        self.served = None

    def _get(self, a, b):
        for attempt in range(8):
            with self.lock:
                u = self.served or self.url
            try:
                data, served = get_range(u, a, b)
                if len(data) == b - a:
                    with self.lock:
                        self.served = served
                    return data
                err = f"{len(data)} bytes of {b - a}"
            except NoRange as e:
                err = str(e)
            except urllib.error.HTTPError as e:
                err = f"HTTP {e.code}"
                if e.code in (401, 403, 410):
                    with self.lock:
                        self.served = None
            except (urllib.error.URLError, OSError) as e:
                err = str(e)
            log(f"range {a}-{b} of {self.url}: {err}; retrying")
            time.sleep(2 ** min(attempt + 1, 6))
        sys.exit(f"could not read bytes {a}-{b} of {self.url}")

    def read(self, ranges):
        """Yields the bytes of each (start, end) range, end exclusive, in the order given."""
        it = iter(ranges)
        with ThreadPoolExecutor(self.workers) as ex:
            futs = deque()
            for r in it:
                futs.append(ex.submit(self._get, *r))
                if len(futs) >= self.ahead:
                    break
            while futs:
                data = futs.popleft().result()
                r = next(it, None)
                if r is not None:
                    futs.append(ex.submit(self._get, *r))
                yield data


def pick(n, m, seed):
    """m of n rows, sorted, drawn with `seed` (the same rows for every size of a population)."""
    return np.sort(np.random.default_rng(seed).permutation(n)[:m])


class Laion:
    """The LAION scale sets: a population is the first P parts (datasets.py)."""
    name = "laion-scale"

    def __init__(self, suite, sizes, a):
        self.suite, self.sizes, self.a = suite, sizes, a
        self.parts = DATASETS[sizes[0]]["parts"]
        self.dl = a.download or os.path.join(a.data, "download", "laion")
        self.counts, self.d = [], None
        for i in range(self.parts):
            shape, _ = npy_header(LAION_URL.format(kind="img", part=i))
            self.counts.append(shape[0])
            self.d = shape[1]
        self.take = {s: [int(round(DATASETS[s]["fraction"] * c)) for c in self.counts] for s in sizes}
        self.N = {s: sum(self.take[s]) for s in sizes}
        self.offsets = np.concatenate([[0], np.cumsum(self.counts)])
        log(f"LAION population of {self.parts} parts ({sum(self.counts)} rows, {self.d} dimensions); sizes {self.N}")

    @staticmethod
    def query_spec(suite):
        """The queries and learn sample a suite asks for, as prep_scale.recorded_spec reads them back."""
        nq = suite["nq"]
        qs = suite.get("queries", dict(text=nq, image=0))
        ls = suite.get("learn", dict(text=100_000, image=0))
        return dict(kinds={k: qs[k] for k in ("text", "image") if qs[k]},
                    image_part=qs.get("image_part") if qs["image"] else None,
                    learn=dict(text=ls["text"], image=ls["image"]))

    def queries(self):
        """Text embeddings of part 0, then (the suite's `queries` and `learn`, when they name images) image
        embeddings of a part outside the population, in distribution; queries and learn rows are disjoint."""
        nq, dl = self.suite["nq"], self.dl
        qs = self.suite.get("queries", dict(text=nq, image=0))
        ls = self.query_spec(self.suite)["learn"]
        assert qs["text"] + qs["image"] == nq, (qs, nq)
        tf = download(LAION_URL.format(kind="text", part=0), os.path.join(dl, "text_emb_0.npy"))
        T = np.load(tf, mmap_mode="r")
        rng = np.random.default_rng(SEED)
        p = rng.permutation(T.shape[0])[:qs["text"] + ls["text"]]
        qids = [np.sort(p[:qs["text"]])]
        Q = [np.asarray(T[qids[0]], dtype=np.float64)]
        L = [np.asarray(T[np.sort(p[qs["text"]:])], dtype=np.float32)]
        del T
        os.remove(tf)
        if qs["image"] or ls["image"]:
            ip = qs["image_part"]
            if ip < self.parts:
                sys.exit(f"the image queries' part {ip} is inside the population of {self.parts} parts")
            imf = download(LAION_URL.format(kind="img", part=ip), os.path.join(dl, f"img_emb_{ip}.npy"))
            I = np.load(imf, mmap_mode="r")
            p = np.random.default_rng(SEED + 1).permutation(I.shape[0])[:qs["image"] + ls["image"]]
            qids.append(np.sort(p[:qs["image"]]))
            Q.append(np.asarray(I[qids[1]], dtype=np.float64))
            L.append(np.asarray(I[np.sort(p[qs["image"]:])], dtype=np.float32))
            del I
            os.remove(imf)
        Q = P.unit(np.concatenate(Q))
        L = np.concatenate(L)
        L /= np.linalg.norm(L, axis=1, keepdims=True)
        kinds = ["text"] * qs["text"] + ["image"] * qs["image"]
        qsrc = dict(text=dict(file="text_emb_0.npy", rows=qids[0].tolist()))
        if qs["image"]:
            qsrc["image"] = dict(file=f"img_emb_{qs['image_part']}.npy", rows=qids[1].tolist())
        learn = dict(text=ls["text"], image=ls["image"])
        return Q, np.concatenate(qids), kinds, qsrc, L, learn

    def blocks(self):
        big = self.sizes[0]
        for i in range(self.parts):
            tp = time.time()
            pf = download(LAION_URL.format(kind="img", part=i), os.path.join(self.dl, f"img_emb_{i}.npy"))
            A = np.load(pf, mmap_mode="r")
            assert A.shape == (self.counts[i], self.d), (A.shape, self.counts[i])
            perm = np.random.default_rng(SEED + i).permutation(self.counts[i])
            rows = np.sort(perm[:self.take[big][i]])  # the largest size's rows of this part; the others are subsets
            rank = np.empty(self.counts[i], np.int64)  # a row's place in the permutation: kept by a size iff below its take
            rank[perm] = np.arange(self.counts[i])
            for b0 in range(0, len(rows), BLOCK):
                r = rows[b0:b0 + BLOCK]
                yield A[r], {s: rank[r] < self.take[s][i] for s in self.sizes}, self.offsets[i] + r
            del A
            os.remove(pf)
            log(f"part {i}: {self.counts[i]} rows, {len(rows)} kept for {big}, in {time.time() - tp:.0f} s")

    def meta(self, s):
        return dict(parts=self.parts, fraction=DATASETS[s]["fraction"])


class Deep:
    """Deep1B: a size is the first N rows of base.1B.fbin (8-byte header: rows and dimension as uint32, then f32 rows)."""
    name = "deep1b"
    PIECE = 1 << 18  # rows per range request (96 MiB)

    def __init__(self, suite, sizes, a):
        self.suite, self.sizes, self.a = suite, sizes, a
        self.dl = os.path.join(a.data, "download", "deep1b")
        h, _ = get_range(DEEP_URL.format(file="base.1B.fbin"), 0, 8)
        self.total, self.d = (int(x) for x in np.frombuffer(h, np.uint32))
        self.N = {s: DATASETS[s]["N"] for s in sizes}
        assert max(self.N.values()) <= self.total, (self.N, self.total)
        log(f"Deep1B: {self.total} rows of {self.d} dimensions; sizes (prefixes) {self.N}")

    @staticmethod
    def query_spec(suite):
        return dict(kinds={"query": suite["nq"]}, image_part=None, learn=None)

    def queries(self):
        nq = self.suite["nq"]
        f = os.path.join(self.dl, "query.public.10K.fbin")
        if not os.path.exists(f):
            download(DEEP_URL.format(file="query.public.10K.fbin"), f)
        n, d = (int(x) for x in np.fromfile(f, np.uint32, 2))
        assert d == self.d, (d, self.d)
        A = np.fromfile(f, np.float32, offset=8).reshape(n, d)
        qids = pick(n, nq, SEED)
        qsrc = dict(query=dict(file="query.public.10K.fbin", rows=qids.tolist()))
        return P.unit(A[qids]), qids, ["query"] * nq, qsrc, None, None

    def blocks(self):
        big = max(self.N.values())
        rb = self.d * 4
        rd = RangeReader(DEEP_URL.format(file="base.1B.fbin"))
        starts = list(range(0, big, self.PIECE))
        t0, tl = time.time(), time.time()
        for r0, data in zip(starts, rd.read([(8 + r0 * rb, 8 + min(r0 + self.PIECE, big) * rb) for r0 in starts])):
            X = np.frombuffer(data, np.float32).reshape(-1, self.d)
            g = np.arange(r0, r0 + len(X))
            for b0 in range(0, len(X), BLOCK):
                gb = g[b0:b0 + BLOCK]
                yield X[b0:b0 + BLOCK], {s: gb < n for s, n in self.N.items()}, gb
            if time.time() - tl > 60 or r0 + len(X) == big:
                tl = time.time()
                done = r0 + len(X)
                log(f"Deep1B: {done} of {big} rows ({done * rb / (tl - t0) / 1e6:.1f} MB/s)")

    def meta(self, s):
        return dict(prefix=True)


class MsMarco:
    """MS MARCO v2.1 (Cohere embed-english-v3): every file's rows in blocks of `unit`; a size keeps the first
    round(fraction x blocks) of a per-file permutation of its blocks."""
    name = "msmarco"
    FILES = 60
    MAX_RANGE = 8 << 20  # adjacent blocks are read in one request up to this many bytes

    def __init__(self, suite, sizes, a):
        self.suite, self.sizes, self.a = suite, sizes, a
        self.dl = os.path.join(a.data, "download", "msmarco")
        units = {DATASETS[s]["unit"] for s in sizes}
        assert len(units) == 1, units
        self.unit = units.pop()
        self.counts, self.hdr, self.d = [], [], None
        for i in range(self.FILES):
            shape, off = npy_header(MSMARCO_URL.format(path=f"passages_npy/msmarco_v2.1_doc_segmented_{i:02d}.npy"))
            self.counts.append(shape[0])
            self.hdr.append(off)
            self.d = shape[1]
        self.offsets = np.concatenate([[0], np.cumsum(self.counts)])
        self.nblocks = [(c + self.unit - 1) // self.unit for c in self.counts]
        self.take = {s: [int(round(DATASETS[s]["fraction"] * nb)) for nb in self.nblocks] for s in sizes}
        self.N = {}
        for s in sizes:
            n = 0
            for i in range(self.FILES):
                b = self.chosen(i, s)
                n += len(b) * self.unit - (self.unit * self.nblocks[i] - self.counts[i] if self.nblocks[i] - 1 in b else 0)
            self.N[s] = n
        log(f"MS MARCO v2.1: {self.FILES} files, {sum(self.counts)} rows of {self.d} dimensions, blocks of "
            f"{self.unit} rows; sizes {self.N}")

    def perm(self, i):
        return np.random.default_rng(SEED + i).permutation(self.nblocks[i])

    def chosen(self, i, s):
        """File i's blocks size s keeps, sorted."""
        return set(self.perm(i)[:self.take[s][i]].tolist())

    @staticmethod
    def query_spec(suite):
        return dict(kinds={"query": suite["nq"]}, image_part=None, learn=None)

    def queries(self):
        nq = self.suite["nq"]
        f = os.path.join(self.dl, "queries.jsonl.gz")
        if not os.path.exists(f):
            download(MSMARCO_URL.format(path="queries_jsonl/queries.jsonl.gz"), f)
        rows = [json.loads(line) for line in gzip.open(f, "rt")]
        qids = pick(len(rows), nq, SEED)
        Q = P.unit([rows[i]["emb"] for i in qids])
        assert Q.shape[1] == self.d, Q.shape
        qsrc = dict(query=dict(file="queries.jsonl.gz", rows=qids.tolist(), ids=[rows[i]["_id"] for i in qids],
                               trec_year=[rows[i]["trec-year"] for i in qids]))
        return Q, qids, ["query"] * nq, qsrc, None, None

    def blocks(self):
        big = self.sizes[0]
        rb = self.d * 2
        for i in range(self.FILES):
            tp = time.time()
            perm = self.perm(i)
            rank = np.empty(self.nblocks[i], np.int64)
            rank[perm] = np.arange(self.nblocks[i])
            blocks = np.sort(perm[:self.take[big][i]])
            # runs of adjacent blocks, each read in requests of at most MAX_RANGE bytes
            runs, per = [], max(1, self.MAX_RANGE // (self.unit * rb))
            for b in blocks.tolist():
                if runs and runs[-1][1] == b and runs[-1][1] - runs[-1][0] < per:
                    runs[-1][1] = b + 1
                else:
                    runs.append([b, b + 1])
            rows_of = [(b0 * self.unit, min(b1 * self.unit, self.counts[i])) for b0, b1 in runs]
            url = MSMARCO_URL.format(path=f"passages_npy/msmarco_v2.1_doc_segmented_{i:02d}.npy")
            rd = RangeReader(url)
            ranges = [(self.hdr[i] + r0 * rb, self.hdr[i] + r1 * rb) for r0, r1 in rows_of]
            n = 0
            for (r0, r1), data in zip(rows_of, rd.read(ranges)):
                X = np.frombuffer(data, np.float16).reshape(r1 - r0, self.d)
                r = np.arange(r0, r1)
                yield X, {s: rank[r // self.unit] < self.take[s][i] for s in self.sizes}, self.offsets[i] + r
                n += r1 - r0
            log(f"file {i}: {self.counts[i]} rows, {n} kept for {big} in {len(ranges)} requests, "
                f"in {time.time() - tp:.0f} s ({n * rb / max(time.time() - tp, 1e-9) / 1e6:.1f} MB/s)")

    def meta(self, s):
        return dict(unit=self.unit, fraction=DATASETS[s]["fraction"])


SOURCES = {c.name: c for c in (Laion, Deep, MsMarco)}


def population(suite, name, only=None):
    """The sizes of `name`'s population (the same source, and for LAION the same parts) among the suite's datasets,
    or among `only` when given (run.py's --datasets), largest first."""
    ds = DATASETS[name]
    same = [d for d in (only or suite["datasets"]) if DATASETS[d].get("source") == ds["source"]
            and DATASETS[d].get("parts") == ds.get("parts")]
    if name not in same:
        same.append(name)
    return sorted(same, key=lambda d: -DATASETS[d]["N"])
