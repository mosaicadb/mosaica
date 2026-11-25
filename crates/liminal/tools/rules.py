# The cluster-size and group rules, shared by tools/fit.py and tools/partition.py (and checked against the Rust fit's
# `fit::per_cluster_by_n` and `fit::Groups::count` by a test of the liminal crate). Only the standard library.
import math


def per_cluster(N):
    """Items per cluster for N items: max(1000, isqrt(N)). That is 1,000 up to 1,002,000 items and isqrt(N) above it
    (2,195 at 4.82M, 31,622 at 1B)."""
    return max(1000, math.isqrt(int(N)))


KAPPA = 0.5  # items per group in units of n0^2 for by-n (fit::GROUP_KAPPA)


def groups_for(rule, N, K, n0):
    """Groups of clusters: by-k8 (enough items per group for a basis, 20 n, at most 64 groups and 8 clusters per group
    on average; the earlier default), by-n (round(N / (KAPPA n0^2)), from 1 to K), or a number (at most K)."""
    if rule == "by-k8":
        return int(max(1, min(64, K // 8, N // (20 * n0))))
    if rule == "by-n":
        return int(min(max(math.floor(N / (KAPPA * (n0 * n0)) + 0.5), 1), max(K, 1)))
    return max(1, min(int(rule), K))
