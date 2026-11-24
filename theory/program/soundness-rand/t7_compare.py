"""T7: the f32 compares of a randomised level against the real threshold (q.rs:1627-1630, 2039-2040;
query.rs:27-36).

tout = next_up_if_below(t as f32, t);  tin = tout, or next_up_if_below(tt as f32, tt) with tt = fl64(t - tol).
The code takes a row in when lb >= tin and leaves it out when ub < tout (f32 compares, ordered: NaN decides nothing).
Claim: for every f32 x,  x >= tin  <=>  x >= tt  and  x < tout  <=>  x < t  (as reals).
Checked for x among the 9 f32 values nearest the threshold, over random and special t.
Usage: python3 t7_compare.py <thresholds> <seed>
"""
import sys
import numpy as np

f32 = np.float32


def next_up_if_below(t32, t):
    up = np.where(t32 >= 0, (t32.view(np.uint32) + 1), (t32.view(np.uint32) - 1)).astype(np.uint32).view(f32)
    return np.where(t32.astype(np.float64) >= t, t32, up)


def neighbours(x, k):
    out = [x]
    a = x.copy()
    b = x.copy()
    for _ in range(k):
        a = np.nextafter(a, f32(np.inf))
        b = np.nextafter(b, f32(-np.inf))
        out += [a, b]
    return out


if __name__ == "__main__":
    n = int(sys.argv[1])
    rng = np.random.default_rng(int(sys.argv[2]))
    t = rng.standard_normal(n) * 10.0 ** rng.uniform(-8, 2, n)
    # special: exact f32 values, midpoints between f32 values, just off them, zero and tiny
    k = n // 5
    base = t[:k].astype(f32)
    t[:k] = base.astype(np.float64)
    mid = (base.astype(np.float64) + np.nextafter(base, f32(np.inf)).astype(np.float64)) / 2
    t[k:2 * k] = mid
    t[2 * k:3 * k] = np.nextafter(mid, np.where(rng.random(k) < 0.5, np.inf, -np.inf))
    t[3 * k:3 * k + 6] = [0.0, -0.0, 1e-46, -1e-46, 7e-46, -7e-46]
    tol = np.where(rng.random(n) < 0.5, 0.0, 10.0 ** rng.uniform(-9, -1, n))
    tt = t - tol
    tout = next_up_if_below(t.astype(f32), t).astype(f32)
    tin = next_up_if_below(tt.astype(f32), tt).astype(f32)
    bad_in = bad_out = chk = 0
    with np.errstate(over='ignore'):
        for x in neighbours(tt.astype(f32), 4):
            xd = x.astype(np.float64)
            bad_in += int(np.sum((x >= tin) != (xd >= tt)))
            chk += n
        for x in neighbours(t.astype(f32), 4):
            xd = x.astype(np.float64)
            bad_out += int(np.sum((x < tout) != (xd < t)))
            chk += n
    nan = f32(np.nan)
    print(f"thresholds {n}, compares checked {chk}: in-compare mismatches {bad_in}, out-compare mismatches {bad_out}; "
          f"NaN bound decides in: {bool(nan >= f32(0.5))}, out: {bool(nan < f32(0.5))}")
