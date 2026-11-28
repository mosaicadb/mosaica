# filt2: the one-price stop across k and under visible sets, offline. Shared paths and helpers. Builds on filt1
# (`../filt1-onestop/common_f.py`: query sets, visible sets, the scan hand-over rule) and reuses its work files where
# the partition is the same (checked by `check_part.py`: filt2's indexes are rebuilt as filt1's, fit seed 1000).
import os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "filt1-onestop"))
from common_f import (PREP, IDX, SETS, FIXED, INCL, TARGETS, query_sets, scan_first, incl_count, kinds, pad)  # noqa: E402,F401

W1 = "/home/user/liminal-data/work/filt1"
W2 = "/home/user/liminal-data/work/filt2"
INDEX = {"glove": "filt2-glove-pcby-n-s0", "laion": "filt2-laion-pcby-n-s0"}
DEEP = 1000            # unfiltered truth depth (the k-curve runs to k = 1,000)
KGRID = [1, 2, 3, 5, 10, 20, 30, 50, 100, 200, 300, 500, 1000]   # every k the replay evaluates unfiltered
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def runs(name):
    return [(name, k) for k in kinds(name)]
