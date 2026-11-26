#!/usr/bin/env python3
# One set of measured cost constants for several arms of one partition (PLAN.md A, "constants").
#
# The library times its cost constants (compute-constants.txt in the index directory) at an index's first open, on that
# index, and caches them under a key of the machine, the library, the index's shape and group count, its plan hash and
# its vectors file (v2/adaptive.rs compute_key), so each arm gets its own timing. They are per-unit machine costs (a
# cluster opened, a group set up, a row read; same partition and n in every arm), and they steer the direct / index path
# choice, so timing noise between arms (glove: cl_us 5.27 against 3.58 us on two indexes of the same vectors) moves the
# arms' counts and times for no reason of their own. This writes REF's values under each ARM's own key line, which is
# what an open reads (adaptive.rs read_cache: the key line must match, the values are parsed); the arm's own timing is
# kept in compute-constants.own.txt. No library change; light.
#
#   python3 -I constants.py share REF ARM [ARM ...]     (each ARM opened once before, so that its key line exists)
#   python3 -I constants.py show INDEX [INDEX ...]
# INDEX: a directory or a name under /home/user/liminal-data/idx. Counts cached before a share were taken with the arm's
# own constants: rerun them (lw.py counts ... --force).
import os
import sys

IDX = "/home/user/liminal-data/idx"
F = "compute-constants.txt"
KEYS = ["cl_us", "grp_us", "dir_us", "cut_us", "kcl_us", "rcl_us", "pkcl_us", "sig_us", "rot_us", "share", "rule"]


def path(ix):
    return ix if os.path.isabs(ix) else os.path.join(IDX, ix)


def read(ix):
    lines = open(os.path.join(path(ix), F)).read().splitlines()
    key = [l for l in lines if l.startswith("key=")]
    assert len(key) == 1, f"{ix}: not a constants cache"
    return key[0], [l for l in lines if not l.startswith("key=")]


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "show":
        for ix in args:
            _, body = read(ix)
            kv = dict(l.split("=", 1) for l in body if "=" in l)
            print(path(ix), " ".join(f"{k}={kv[k][:6]}" for k in KEYS if k in kv))
        return
    ref, arms = args[0], args[1:]
    _, body = read(ref)
    for a in arms:
        key, own = read(a)
        d = path(a)
        if not os.path.exists(os.path.join(d, "compute-constants.own.txt")):
            os.replace(os.path.join(d, F), os.path.join(d, "compute-constants.own.txt"))
        tmp = os.path.join(d, F + ".tmp")
        open(tmp, "w").write("\n".join([key] + body) + "\n")
        os.replace(tmp, os.path.join(d, F))
        print(f"{d}: {F} now holds {path(ref)}'s values under its own key (own timing in compute-constants.own.txt)")


if __name__ == "__main__":
    main()
