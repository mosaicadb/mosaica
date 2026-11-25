#!/usr/bin/env python3
# The LAION ~10M population for the less-work checks at scale, in the layout of the harness (impl/bench/lw.py,
# worker.py): /home/user/liminal-data/prep/<name>/ with corpus.npy, q_text.npy, q_image.npy, truth_q_<kind>.npz (ids,
# scores: each query's exact top 100), qtrain_text.npy / qtrain_image.npy (+ truth_qtrain_<kind>.npz for the first
# rows), query_ids.npz and meta.json (with "kinds", which lw.py reads).
#
# usage (CPU-heavy: through /home/user/liminal-data/heavy; see PLAN.md):
#   heavy python3 -I prep10m.py [--fractions 1.0[,0.5]] [--names laion10m[,laion5m]]
#   python3 -I prep10m.py --test OUTROOT        # light end-to-end test on part 0 (no download)
#
# The rows are bench/prep_scale.py's (the size suite's laion-p10-*, bench/datasets.py): the first 10 parts of LAION-400M's
# released CLIP ViT-B/32 image embeddings; with fraction f, each part's rows perm_i[:round(f n_i)] of
# default_rng(SEED + i).permutation(n_i), kept in row order, so 1.0 is all 9,646,707 rows (laion-p10-10m) and 0.5 is
# laion-p10-5m's 4,823,354, nested. Rows are normalised in f32 and stored as f16 (as prep_scale), corpus.npy is that
# f16 matrix: the input of tools/fit.py (which reads f16 through a memory map; never load it whole in f32, 40 GB).
#
# Queries (as prep_scale with suite `queries` / `learn`, so the size suite's 100 + 100 are a subset of these):
#   text:  rows sort(pick[:1000]) of text_emb_0, pick = default_rng(SEED).permutation(n); captions of part 0, out of
#          distribution (each caption's own image is in the corpus); qtrain_text = sort(pick[1000:21000]) (20,000:
#          the fit's --query-sample and the gamma calibration of item 4), truth for its first 2,000.
#   image: part 10 (outside the population), pick = default_rng(SEED + 1).permutation(n); q_image = sort(pick[:1000]),
#          qtrain_image = sort(pick[1000:3000]) (in distribution), truth for all 2,000.
# Queries are normalised in f64 and stored f32.
#
# Truth: exact top 100 per query by f32 inner product with the vectors THE INDEX STORES: tools/fit.py renormalises each
# f16 row once more (f32 norm, then f16; `Rows` in fit.py), which changes about 1.3% of LAION rows by an f16 step, and the
# encoded index holds those values (encoded/vectors.bin = Xs.npy's rows). The truth uses exactly that transform (`T`
# below, fit.py's), so the exact modes' answers can match it bit for bit. Ties at the 100th place are cut by id.
#
# Raw parts: part 0's img_emb and text_emb are read from /home/user/liminal-data/dl/ when present (read only; they
# are shared); other parts are downloaded one at a time into DL (a directory of this check's own) and removed once read.
# Disk: the corpora (N x 1,024 B each) + one part (1.02 GB) at peak.
import argparse
import json
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *[".."] * 5))
sys.path.insert(0, os.path.join(REPO, "bench"))
from datasets import LAION_URL  # noqa: E402
from prep_scale import SEED, download, npy_header  # noqa: E402  (SEED = 20261117, as the size suite)

DATA = "/home/user/liminal-data"
SHARED_DL = f"{DATA}/dl"            # part 0's img_emb_0.npy and text_emb_0.npy (shared, read only)
DL = f"{DATA}/dl/laion10m"          # this check's downloads, one part at a time
PARTS = 10
IMAGE_PART = 10
NQ = 1000
LEARN = dict(text=20_000, image=2_000)
TRUTH_TRAIN = dict(text=2_000, image=2_000)
DEPTH = 100
BLOCK = 16_384      # rows per similarity block (6,000 queries x 16k x 4 B = 0.4 GB)
D = 512


def log(*a):
    print(f"[prep10m {time.strftime('%H:%M:%S')}]", *a, flush=True)


def T(x16):
    """tools/fit.py's `Rows` on f16 rows: f32, divided by the f32 norm (zero rows stay zero), back to f16 as Xs.npy
    stores them."""
    x = np.asarray(x16, np.float32)
    nr = np.linalg.norm(x, axis=1, keepdims=True)
    return np.where(nr > 0, x / np.where(nr > 0, nr, 1), 0).astype(np.float16)


class Top:
    """Per query, the running top DEPTH (score desc, id asc)."""

    def __init__(self, nq):
        self.s = np.full((nq, 0), -np.inf, np.float32)
        self.i = np.zeros((nq, 0), np.int64)

    def add(self, sims, ids):
        s = np.concatenate([self.s, sims], 1)
        i = np.concatenate([self.i, np.broadcast_to(ids, sims.shape)], 1)
        if s.shape[1] > DEPTH:
            # keep everything tied with the DEPTH-th score (LAION has duplicate images), so that the final cut by id
            # is exact; rows with fewer such entries than the widest row are padded with -inf
            kth = -np.partition(-s, DEPTH - 1, axis=1)[:, DEPTH - 1:DEPTH]
            keep = s >= kth
            w = int(keep.sum(1).max())
            o = np.argpartition(~keep, w - 1, axis=1)[:, :w] if w < s.shape[1] else np.broadcast_to(np.arange(w), s.shape)
            s, i = np.take_along_axis(s, o, 1), np.take_along_axis(i, o, 1)
            s = np.where(np.take_along_axis(keep, o, 1), s, -np.inf)
        self.s, self.i = s, i

    def final(self):
        o = np.lexsort((self.i, -self.s), axis=1)[:, :DEPTH]
        return np.take_along_axis(self.i, o, 1).astype(np.int32), np.take_along_axis(self.s, o, 1).astype(np.float32)


def part_file(kind, part, dl, local):
    """(path, remove_after): the shared copy of part 0 when present, else a download into dl."""
    shared = os.path.join(SHARED_DL, f"{kind}_emb_{part}.npy")
    if local and os.path.exists(shared):
        return shared, False
    os.makedirs(dl, exist_ok=True)
    return download(LAION_URL.format(kind=kind, part=part), os.path.join(dl, f"{kind}_emb_{part}.npy")), True


def unit64(x):
    x = np.asarray(x, np.float64)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-300)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fractions", default="1.0", help="population fractions, largest first (1.0 = 9.65M, 0.5 = 4.82M)")
    ap.add_argument("--names", default="laion10m", help="prep directory name per fraction")
    ap.add_argument("--out", default=f"{DATA}/prep")
    ap.add_argument("--dl", default=DL)
    ap.add_argument("--nested", default="", help="FRACTION:NAME[,...]: sizes nested in the first whose truth is computed in "
                                                 "the same pass without writing a corpus; NAME/rows.npy lists their rows of "
                                                 "the first size's corpus.npy (slice it with --slice NAME)")
    ap.add_argument("--slice", default="", help="NAME: write NAME/corpus.npy as the rows NAME/rows.npy of its parent's "
                                                "corpus.npy (checks the disk; writes only with --write)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--test", default="", help="light test into this root: part 0 only, 2%% of its rows, image queries "
                                               "from part 0's rows outside that 2%%, 50 queries a kind, no download")
    a = ap.parse_args()
    if a.slice:
        return slice_corpus(os.path.join(a.out, a.slice), a.write)
    fr = [float(x) for x in a.fractions.split(",")]
    names = a.names.split(",")
    parts, image_part, nq, learn, ttrain, out = PARTS, IMAGE_PART, NQ, dict(LEARN), dict(TRUTH_TRAIN), a.out
    if a.test:
        fr, names, parts, image_part, nq, out = [0.02], ["laion-test"], 1, 0, 50, a.test
        learn, ttrain = dict(text=500, image=100), dict(text=100, image=100)
        a.nested = a.nested and "0.01:laion-test-half"
    write = [True] * len(fr)
    for x in filter(None, a.nested.split(",")):
        f, nm = x.split(":")
        fr.append(float(f))
        names.append(nm)
        write.append(False)
    assert len(fr) == len(names) and fr == sorted(fr, reverse=True), (fr, names)
    dirs = [os.path.join(out, nm) for nm in names]
    if all(os.path.exists(os.path.join(d, "meta.json")) for d in dirs):
        log("prepared already:", dirs)
        return
    t0 = time.time()

    # part sizes from the headers (part 0 from the shared copy when present)
    counts = []
    for i in range(parts):
        shared = os.path.join(SHARED_DL, f"img_emb_{i}.npy")
        shape = np.load(shared, mmap_mode="r").shape if os.path.exists(shared) else npy_header(LAION_URL.format(kind="img", part=i))[0]
        assert shape[1] == D, shape
        counts.append(shape[0])
    take = [[int(round(f * c)) for c in counts] for f in fr]
    N = [sum(t) for t in take]
    need = sum(n * D * 2 for n, w in zip(N, write) if w) + (0 if a.test else 1.1e9)
    os.makedirs(out, exist_ok=True)
    free = shutil.disk_usage(out).free
    log(f"population: {parts} parts, {sum(counts)} rows; sizes {dict(zip(names, N))}; disk needed {need / 1e9:.1f} GB, "
        f"free {free / 1e9:.1f} GB")
    if free < need + 2e9:
        sys.exit("not enough free disk (need the corpora, one part and 2 GB of margin)")

    # queries and training samples
    tf, rm = part_file("text", 0, a.dl, True)
    Tx = np.load(tf, mmap_mode="r")
    pick = np.random.default_rng(SEED).permutation(Tx.shape[0])[:nq + learn["text"]]
    ids = dict(q_text=np.sort(pick[:nq]), qtrain_text=np.sort(pick[nq:]))
    Q = dict(q_text=unit64(Tx[ids["q_text"]]), qtrain_text=unit64(Tx[ids["qtrain_text"]]))
    del Tx
    if rm:
        os.remove(tf)
    imf, rm = part_file("img", image_part, a.dl, image_part == 0)
    Im = np.load(imf, mmap_mode="r")
    cand = np.arange(Im.shape[0])
    if image_part < parts:  # test only: rows of the part outside the population (every size is a subset of the largest)
        assert a.test
        perm = np.random.default_rng(SEED + image_part).permutation(counts[image_part])
        cand = np.sort(perm[take[0][image_part]:])
    pick = cand[np.random.default_rng(SEED + 1).permutation(len(cand))[:nq + learn["image"]]]
    ids.update(q_image=np.sort(pick[:nq]), qtrain_image=np.sort(pick[nq:]))
    Q.update(q_image=unit64(Im[ids["q_image"]]), qtrain_image=unit64(Im[ids["qtrain_image"]]))
    del Im
    if rm:
        os.remove(imf)
    # the queries with a truth: all q_*, and the first rows of each training sample
    tq = [("q_text", nq), ("q_image", nq), ("qtrain_text", ttrain["text"]), ("qtrain_image", ttrain["image"])]
    Q32 = np.concatenate([Q[k][:m] for k, m in tq]).astype(np.float32)
    log("queries:", {k: v.shape for k, v in Q.items()}, "truth for", Q32.shape[0])

    outs, tops, offs, rowids = [], [], [], [[] for _ in fr]
    for d, n, w in zip(dirs, N, write):
        os.makedirs(d, exist_ok=True)
        outs.append(np.lib.format.open_memmap(os.path.join(d, "corpus.npy.part"), mode="w+", dtype=np.float16, shape=(n, D))
                    if w else None)
        tops.append(Top(len(Q32)))
        offs.append(0)
    for i in range(parts):
        tp = time.time()
        pf, rm = part_file("img", i, a.dl, i == 0)
        A = np.load(pf, mmap_mode="r")
        assert A.shape == (counts[i], D), (A.shape, counts[i])
        perm = np.random.default_rng(SEED + i).permutation(counts[i])
        rows = np.sort(perm[:take[0][i]])
        rank = np.empty(counts[i], np.int64)
        rank[perm] = np.arange(counts[i])
        for b0 in range(0, len(rows), BLOCK):
            r = rows[b0:b0 + BLOCK]
            X = np.asarray(A[r], dtype=np.float32)
            X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
            X16 = X.astype(np.float16)                      # corpus.npy (prep_scale's values)
            sims = Q32 @ T(X16).astype(np.float32).T        # on the values the index stores
            keep0 = rank[r] < take[0][i]
            pos0 = offs[0] + np.cumsum(keep0) - 1      # a row's place in the first size's corpus
            for s in range(len(fr)):
                keep = rank[r] < take[s][i]
                m = int(keep.sum())
                if m:
                    if outs[s] is not None:
                        outs[s][offs[s]:offs[s] + m] = X16[keep]
                    else:
                        rowids[s].append(pos0[keep])
                    tops[s].add(sims[:, keep], offs[s] + np.arange(m))
                    offs[s] += m
        del A
        if rm:
            os.remove(pf)
        log(f"part {i}: {counts[i]} rows, {len(rows)} kept, {time.time() - tp:.0f} s")

    for s, (d, nm) in enumerate(zip(dirs, names)):
        assert offs[s] == N[s]
        if outs[s] is not None:
            outs[s].flush()
            outs[s] = None
            os.replace(os.path.join(d, "corpus.npy.part"), os.path.join(d, "corpus.npy"))
        else:
            np.save(os.path.join(d, "rows.npy"), np.concatenate(rowids[s]).astype(np.int64))
        I, S = tops[s].final()
        o = 0
        for k, m in tq:
            np.savez(os.path.join(d, f"truth_{k}.npz"), ids=I[o:o + m], scores=S[o:o + m])
            log(f"{nm} {k}: tau_10 mean {float(S[o:o + m, 9].mean()):.4f}")
            o += m
        for k, v in Q.items():
            np.save(os.path.join(d, f"{k}.npy"), v.astype(np.float32))
        np.savez(os.path.join(d, "query_ids.npz"), **ids)
        meta = dict(
            name=nm, N=N[s], n=D, corpus_dtype="float16", fraction=fr[s], parts=parts, seed=SEED,
            rows=f"bench/prep_scale.py's: per part i, rows sort(perm_i[:round({fr[s]} n_i)]), perm_i = default_rng(SEED + i)"
                 f".permutation(n_i), in part order (as the size suite's laion-p10-*)",
            kinds={"image": f"{nq} images of LAION-400M part {image_part} (outside the population; in distribution)",
                   "text": f"{nq} captions of part 0 (out of distribution: text against images); each caption's own image is in the corpus"},
            train=dict(text=learn["text"], image=learn["image"], truth=ttrain),
            truth=f"exact top {DEPTH} per query (ids int32, scores f32): f32 products of the f32 queries with fit.py's "
                  "renormalised f16 rows (the values the encoded index stores); ties by id",
            source="LAION-400M img_emb / text_emb (bench/datasets.py LAION_URL)",
            prep=f"theory/program/less-work/impl/laion10m/prep10m.py, {time.strftime('%Y-%m-%d')}")
        if not write[s]:
            meta["corpus"] = (f"not written: rows.npy lists this size's rows of {names[0]}/corpus.npy (ascending; row j of "
                              f"this corpus is row rows[j] there); write it with prep10m.py --slice {nm} --write")
            meta["slice_of"] = names[0]
        with open(os.path.join(d, "meta.json"), "w") as f:
            json.dump(meta, f, indent=1)
        log(f"{nm}: N {N[s]} prepared in {d}")
    log(f"done in {time.time() - t0:.0f} s")


def slice_corpus(d, write):
    """NAME/corpus.npy = rows NAME/rows.npy of the parent's corpus.npy (f16 rows copied as they are)."""
    meta = json.load(open(os.path.join(d, "meta.json")))
    src = os.path.join(os.path.dirname(d), meta["slice_of"], "corpus.npy")
    rows = np.load(os.path.join(d, "rows.npy"))
    need = len(rows) * D * 2
    free = shutil.disk_usage(d).free
    log(f"{d}/corpus.npy: {len(rows)} rows of {src}, {need / 1e9:.2f} GB; free {free / 1e9:.1f} GB"
        + ("" if write else " (not written: --write)"))
    if not write:
        return
    if free < need + 2e9:
        sys.exit("not enough free disk")
    X = np.load(src, mmap_mode="r")
    out = np.lib.format.open_memmap(os.path.join(d, "corpus.npy.part"), mode="w+", dtype=np.float16, shape=(len(rows), D))
    for i in range(0, len(rows), 262_144):
        out[i:i + 262_144] = X[rows[i:i + 262_144]]
    out.flush()
    del out
    os.replace(os.path.join(d, "corpus.npy.part"), os.path.join(d, "corpus.npy"))
    log("written")


if __name__ == "__main__":
    main()
