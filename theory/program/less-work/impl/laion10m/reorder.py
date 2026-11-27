#!/usr/bin/env python3
# Put a fit's clusters in the order of another fit of the same partition (same corpus, fit seed and cluster size; only
# --groups differs), so that the two encoded indexes store byte-identical vectors (encoded/vectors.bin) and one copy can
# be hard-linked into both (PLAN.md section 3).
#
#   python3 -I reorder.py TARGET_FIT REF_FIT OUT_DIR
#
# Why it works: tools/fit.py numbers clusters group-major (rows sorted by (group, cluster), clusters renumbered in that
# order), so arms with other --groups hold the same clusters in another order; inside a cluster the rows are in entity
# order in both, and the encoder's own order inside a cluster does not depend on the groups (checked on the glove pair
# item2-glove_g16_s0 / _g64_s0: all 1,089 clusters hold the same rows in the same order). This writes TARGET's fit with
# its clusters renumbered in REF's order: cstart (then equal to REF's), perm (row -> entity), grp, mq8, msc (per
# cluster) and qi (verification rows, renumbered); the per-group files (V, lam, r2, profile), the tree tables and
# meta.json are TARGET's unchanged (meta records no order). Xs.npy is not written: make it with b10.py xs OUT_DIR --from
# SRC (any index or fit of the corpus). The groups are then no longer contiguous in row order; the library does not
# require it (index.rs checks only cstart ascending and grp < G), but whether the layout moves query time must be
# measured before arms built this way are compared (PLAN.md section 5, stage V).
# Light: per-cluster arrays and two N-row permutations.
import json
import os
import shutil
import sys

import numpy as np

COPY = ["V.npy", "lam.npy", "r2.npy", "profile.npy", "tree_edges.npy", "tree_cent.npy", "gtree.npy", "meta.json"]


def labels(perm, cs):
    lab = np.empty(len(perm), np.int64)
    for c in range(len(cs) - 1):
        lab[perm[cs[c]:cs[c + 1]]] = c
    return lab


def main():
    tgt, ref, out = sys.argv[1:4]
    L = lambda d, f: np.load(os.path.join(d, f))
    pt, ct = L(tgt, "perm.npy"), L(tgt, "cstart.npy")
    pr, cr = L(ref, "perm.npy"), L(ref, "cstart.npy")
    mt, mr = json.load(open(os.path.join(tgt, "meta.json"))), json.load(open(os.path.join(ref, "meta.json")))
    assert (mt["N"], mt["n"], mt["K"]) == (mr["N"], mr["n"], mr["K"]), "not fits of one corpus with one cluster count"
    K = len(ct) - 1
    lab_r = labels(pr, cr)
    # target cluster c -> its place in REF's order; the same members, in the same order inside the cluster
    to_ref = np.array([lab_r[pt[ct[c]]] for c in range(K)])
    assert np.array_equal(np.sort(to_ref), np.arange(K)), "the clusters do not map one to one: not the same partition"
    order = np.argsort(to_ref)  # new cluster j = target cluster order[j]
    perm = np.concatenate([pt[ct[c]:ct[c + 1]] for c in order])
    if not np.array_equal(perm, pr):
        sys.exit("the re-ordered rows differ from REF's: the clusters' members or their order inside differ")
    sizes = np.diff(ct)[order]
    cs = np.r_[0, np.cumsum(sizes)].astype(np.int64)
    assert np.array_equal(cs, cr)
    newrow = np.empty(len(pt), np.int64)  # target fit row -> re-ordered fit row
    for j, c in enumerate(order):
        newrow[ct[c]:ct[c + 1]] = np.arange(cs[j], cs[j + 1])
    os.makedirs(out, exist_ok=True)
    np.save(os.path.join(out, "cstart.npy"), cs)
    np.save(os.path.join(out, "perm.npy"), perm.astype(pt.dtype))
    for f in ("grp", "mq8", "msc"):
        a = L(tgt, f + ".npy")
        np.save(os.path.join(out, f + ".npy"), np.ascontiguousarray(a[order]))
    np.save(os.path.join(out, "qi.npy"), np.sort(newrow[L(tgt, "qi.npy")]).astype(np.int64))
    for f in COPY:
        shutil.copy2(os.path.join(tgt, f), os.path.join(out, f))
    if os.path.exists(os.path.join(tgt, "fit.json")):  # b10.py's record of the fit, for b10.py encode
        fi = json.load(open(os.path.join(tgt, "fit.json")))
        fi.pop("xs_check", None)
        json.dump(dict(fi, reordered_as=os.path.abspath(ref)), open(os.path.join(out, "fit.json"), "w"), indent=1)
    json.dump(dict(target=os.path.abspath(tgt), ref=os.path.abspath(ref), K=K, G=mt["G"],
                   note="clusters renumbered in REF's order (reorder.py); Xs.npy to be regenerated (b10.py xs)"),
              open(os.path.join(out, "reorder.json"), "w"), indent=1)
    print(f"{out}: {K} clusters of {tgt} in the order of {ref}; groups {mt['G']}, now in "
          f"{int((np.diff(L(out, 'grp.npy')) != 0).sum()) + 1} runs (were {mt['G']})")


if __name__ == "__main__":
    main()
