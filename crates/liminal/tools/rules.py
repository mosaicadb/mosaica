# The cluster-size and group rules, shared by tools/fit.py and tools/partition.py (and checked against the Rust fit's
# `fit::per_cluster_by_n` and `fit::Groups::count` by a test of the liminal crate). Only the standard library.
import math


def per_cluster(N):
    """Items per cluster for N items: max(1000, isqrt(N)). That is 1,000 up to 1,002,000 items and isqrt(N) above it
    (2,195 at 4.82M, 31,622 at 1B)."""
    return max(1000, math.isqrt(int(N)))


KAPPA = 0.5  # items per group in units of n0^2 for by-n and by-n-v1 (fit::GROUP_KAPPA)
MIN_ITEMS = 50_000  # by-n: at least about this many items a group (fit::GROUP_MIN_ITEMS)
MAX_GROUPS = 0  # by-n: at most this many groups (fit::GROUP_MAX; 0: no cap, pending the 10M measurement)


def _round(x):
    return math.floor(x + 0.5)


def groups_for(rule, N, K, n0):
    """Groups of clusters: by-n (the default: min(round(N / (KAPPA n0^2)), round(N / MIN_ITEMS)), from 1 to K),
    by-n-v1 (the earlier default, round(N / (KAPPA n0^2)), from 1 to K), by-k8 (enough items per group for a basis,
    20 n, at most 64 groups and 8 clusters per group on average; the default before by-n-v1), or a number (at most K)."""
    if rule == "by-k8":
        return int(max(1, min(64, K // 8, N // (20 * n0))))
    if rule == "by-n-v1":
        return int(min(max(_round(N / (KAPPA * (n0 * n0))), 1), max(K, 1)))
    if rule == "by-n":
        g = min(_round(N / (KAPPA * (n0 * n0))), _round(N / MIN_ITEMS))
        if MAX_GROUPS:
            g = min(g, MAX_GROUPS)
        return int(min(max(g, 1), max(K, 1)))
    return max(1, min(int(rule), K))
