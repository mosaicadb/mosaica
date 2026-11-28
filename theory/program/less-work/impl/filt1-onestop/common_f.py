# The filtered one-price study (stage 1 and its variants), offline: shared paths and helpers. The query sets and the
# training queries are item 4's (`../item4-onestop/common4.py` `query_sets`: glove qtrain_item[:1000], LAION text
# qtrain_text[:1000], LAION image 1,000 corpus rows each excluded from its own answers, `train_sample.py`).
import os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "item4-onestop"))
from common4 import query_sets  # noqa: E402,F401

PREP = "/home/user/liminal-data/prep"
WORK = "/home/user/liminal-data/work/filt1"
IDX = "/home/user/liminal-data/idx"
INDEX = {"glove": "filt1-glove-pcby-n-s0", "laion": "filt1-laion-pcby-n-s0"}
# the visible sets, in the order of the tables; "none" is the unfiltered index
SETS = ["none", "random-25", "random-1", "region-25", "region-1", "bottom-25", "top-25", "cap-1"]
FIXED = ["random-25", "random-1", "region-25", "region-1", "cap-1"]
INCL = {"bottom-25": False, "top-25": True}   # in-cluster sets: per query, each cluster's quarter of lowest / highest
DEPTH = 100                                    # truth depth (k up to 100)
TARGETS = [0.9, 0.95, 0.99]
# the planner's rule in rows (crates/liminal/src/v2/q.rs R_ROWS, R_KAPPA, R_SEED; Plan::scan_first)
R_ROWS, R_KAPPA, R_SEED = 64, 0.186, 6000
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def scan_first(nvis_c, nc):
    """Plan::scan_first under Auto in memory: the exact k-NN scans the visible rows first when they number at most the
    rule's rows summed over the clusters holding one, plus the seed's."""
    live = nvis_c > 0
    lim = (R_ROWS + np.floor(R_KAPPA * nc[live])).sum() + R_SEED
    return bool(nvis_c.sum() <= lim), int(nvis_c.sum()), int(lim)


def incl_count(nc):
    """Visible rows a cluster holds under an in-cluster quarter set: ceil(0.25 n_c)."""
    return np.minimum(np.ceil(0.25 * nc), nc).astype(np.int64)


def kinds(name):
    return ["image", "text"] if name == "laion" else ["item"]


def pad(Q, dim):
    o = np.zeros((len(Q), dim), np.float32)
    o[:, :Q.shape[1]] = Q
    return o
