# crates/liminal/tools/fit.py with the partition's centres taken from a file (or recorded to one), unchanged otherwise.
#
#   python3 fit_custom.py VECTORS.npy OUTDIR [fit.py options] --centres C.npz [--rng-state S.json]
#   python3 fit_custom.py VECTORS.npy OUTDIR [fit.py options] --dump-centres C.npz [--dump-rng-state S.json]
#
# fit.py makes its partition with one call of k-means (core.kmeans) on a 200,000-row sample and then assigns every row
# to its best centre by inner product. This wrapper imports fit.py as it is in the tree and replaces that first k-means
# call only (the second, which groups the clusters, runs as before):
#   --centres C.npz      the call returns the array C (K x n0 or K x n, unit rows; an .npz with key "C", as prep.py's
#                        part_pc<M>_s<seed>.npz, or a .npy). Rows are still assigned to their best centre, by fit.py.
#                        --per-cluster is set to 1 so that fit.py's remap table (size K = N) holds every centre; the
#                        cluster count is len(C) less any centre no row picks (fit.py drops those, as it always does).
#   --rng-state S.json   then sets the fit's random generator to the state recorded after the original k-means, so
#                        everything downstream (groups, profile samples, qi) draws as the original build did. Without
#                        it the generator carries on from after the sample draw, as if k-means drew nothing.
#   --dump-centres C.npz records the centres the fit's own k-means returned (key "C"), and --dump-rng-state S.json the
#                        generator's state after it.
# Nothing under crates/ is edited. The assignment is always nearest-centre: a partition whose rows are not each at
# their best centre (balanced, capped, ...) cannot be passed this way (fit.py computes the assignment inline).
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *[".."] * 5))
sys.path.insert(0, os.path.join(REPO, "crates", "liminal", "tools"))
import fit  # noqa: E402


def take(flag):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        v = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        return v
    return None


def main():
    centres, state = take("--centres"), take("--rng-state")
    dump, dump_state = take("--dump-centres"), take("--dump-rng-state")
    if centres and dump:
        sys.exit("give --centres or --dump-centres, not both")
    if state and not centres:
        sys.exit("--rng-state goes with --centres")
    real = fit.kmeans
    calls = [0]

    def kmeans(S, K, rng, iters=12):
        calls[0] += 1
        if calls[0] > 1:  # the groups' k-means: unchanged
            return real(S, K, rng, iters)
        if centres:
            C = np.load(centres)
            C = C["C"] if hasattr(C, "files") else C
            C = np.asarray(C, np.float32)
            if C.shape[1] > S.shape[1]:
                sys.exit(f"centres have {C.shape[1]} columns, the fit's rows {S.shape[1]}")
            C = np.pad(C, ((0, 0), (0, S.shape[1] - C.shape[1])))
            # rows not already unit are normalised; unit rows are left bit for bit as given (renormalising a fit's
            # own centres moves their last bits and flips rows that are near-ties between two centres)
            nr = np.linalg.norm(C, axis=1, keepdims=True)
            off = np.abs(nr[:, 0] - 1) > 1e-5
            C[off] = C[off] / np.where(nr[off] > 0, nr[off], 1)
            if state:
                rng.bit_generator.state = json.load(open(state))
            fit.log(f"[fit_custom] {len(C)} centres from {centres}" + (f", generator state from {state}" if state else ""))
            return C
        C = real(S, K, rng, iters)
        if dump:
            np.savez(dump, C=C)
        if dump_state:
            json.dump(rng.bit_generator.state, open(dump_state, "w"))
        return C

    fit.kmeans = kmeans
    if centres:
        args = sys.argv[1:]
        if "--per-cluster" in args:
            i = args.index("--per-cluster")
            del args[i:i + 2]
        sys.argv = [sys.argv[0]] + args + ["--per-cluster", "1"]
    fit.main()
    with open(os.path.join(sys.argv[2], "meta.json")) as f:
        meta = json.load(f)
    meta["harness_partition"] = dict(centres=os.path.abspath(centres) if centres else None,
                                     rng_state=os.path.abspath(state) if state else None,
                                     dumped=os.path.abspath(dump) if dump else None)
    if centres and "clusters" in meta:  # fit.py saw --per-cluster 1, which the wrapper set; say what was used
        meta["clusters"]["per_cluster"] = f"centres from file ({meta['K']} clusters)"
    with open(os.path.join(sys.argv[2], "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)


if __name__ == "__main__":
    main()
