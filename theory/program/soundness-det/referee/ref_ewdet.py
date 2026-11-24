"""Referee's check of Finding A2 (the `ewdet` comment, q.rs 790-791), own transcription, exact rationals.
Per coordinate (q.rs 479, 788; mod.rs 1898, 1921, 1925):
  wq  = f32(f64(qv*sig));  mv32 = f32(mv);  wm = f32(mv32*sig);  p = f32(alr*wm);  w = f32(wq - p)     (own tables)
  wm1 = f32(f64(mv*sig))   (what l1m[0] sums, then *1.001 and one f32 cast)
  exact weight  D = (qv - alr*mv)*sig     (qv, mv taken as the exact numbers the code holds)
  ewdet's share for the coordinate: A = 12 u (|wq| + |alr| * 1.001 * |wm1|)       (q.rs 791, before its casts)
The comment at q.rs 790 says |v_c| < 3.5 is what 12 u assumes, so it needs 3.5 |w - D| <= A."""
import sys, random
from fractions import Fraction as Fr
from rnd import f32, f64, U

def coord(qv, mv, sig, alr):
    qv, mv, sig, alr = Fr(qv), Fr(mv), Fr(sig), Fr(alr)
    wq = Fr(f32(Fr(f64(qv * sig))))
    mv32 = Fr(f32(mv))
    wm = Fr(f32(mv32 * sig))
    p = Fr(f32(alr * wm))
    w = Fr(f32(wq - p))
    wm1 = Fr(f32(Fr(f64(mv * sig))))
    D = (qv - alr * mv) * sig
    A = 12 * U * (abs(wq) + abs(alr) * Fr(1001, 1000) * abs(wm1))
    own = abs(w - D)
    comb = abs(wq - alr * wm - D)
    return own, comb, A, (wq, wm, p, w, wm1, D)

# 1. the claimed counterexample
qv = float.fromhex('0x1.200adc0f10921p-19'); mv = float.fromhex('-0x1.0011b6f634bf9p-3')
sig = float.fromhex('0x1.002b2ap-5'); alr = float.fromhex('-0x1.002e2cp+5')
assert f32(Fr(sig)) == sig and f32(Fr(alr)) == alr, "sig and alr must be f32 values"
own, comb, A, (wq, wm, p, w, wm1, D) = coord(qv, mv, sig, alr)
print("claimed counterexample (CLAIMS.md, Finding A2):")
print(f"  wq = {float(wq)!r}  wm = {float(wm)!r}  fl(alr*wm) = {float(p)!r}  w = {float(w)!r}")
print(f"  exact weight D = {float(D)!r};  |w - D| = {float(own):.6e} = {float(own / (U * abs(alr * wm))):.4f} u |alr wm|")
print(f"  3.5 |w - D| / A = {float(Fr(7, 2) * own / A):.6f}   (claimed 1.1413; > 1 means ewdet's share is short at |v_c| = 3.5)")
print(f"  largest |v_c| this coordinate's share covers: {float(A / own):.4f}   (comment assumes 3.5)")
print(f"  combined tables, same inputs: 3.5 |wq - alr wm - D| / A = {float(Fr(7, 2) * comb / A):.6f}")

# 2. referee's own search: every factor just above a power of two (each rounding loses nearly u), |wq| << |alr wm|
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 20261124)
def jp2(spread=2.0 ** -9, emin=-6, emax=6):
    return (1.0 + rng.uniform(0, spread)) * 2.0 ** rng.randrange(emin, emax + 1) * rng.choice([-1.0, 1.0])
best = (0, None); bestc = 0; n = 0; above = 0
for it in range(300000):
    mv = jp2(); sig = abs(f32(Fr(jp2()))); alr = f32(Fr(jp2()))
    qv = mv * alr * 2.0 ** -rng.randrange(18, 30) * rng.uniform(1, 2) * rng.choice([-1, 1])
    own, comb, A, _ = coord(qv, mv, sig, alr)
    r = float(Fr(7, 2) * own / A); n += 1; above += r > 1
    bestc = max(bestc, float(Fr(7, 2) * comb / A))
    if r > best[0]:
        best = (r, (qv.hex(), mv.hex(), sig.hex(), alr.hex()))
print(f"referee's search: {n} coordinates; ratio above 1 in {above}; largest own-table ratio {best[0]:.6f} at {best[1]}")
print(f"  largest combined-table ratio in the same search {bestc:.6f};  bound from the count 4u: 14/12.012 = {14/12.012:.4f}; from 2u: 7/12.012 = {7/12.012:.4f}")

# 3. a whole weight vector: does eta*ewdet fail to bound eta*|sum (D_c - w_c) v_c| with |v_c| <= 3.5?
#    Take n coordinates of the adversarial kind with all errors given the sign of v_c = +-3.4999 (allowed by DECODED_MAX).
n_c = 64; num = Fr(0); l1q = Fr(0); l1m = Fr(0)
rows = []
tries = 0
while len(rows) < n_c:
    tries += 1
    mv = jp2(); sig = abs(f32(Fr(jp2()))); alr0 = f32(Fr(-32.0 * (1 + 2.0 ** -10 * 0.7)))  # one alpha for the cluster
    qv = mv * alr0 * 2.0 ** -rng.randrange(18, 30) * rng.uniform(1, 2) * rng.choice([-1, 1])
    own, comb, A, (wq, wm, p, w, wm1, D) = coord(qv, mv, sig, alr0)
    if Fr(7, 2) * own / A > Fr(108, 100):
        rows.append((own, wq, wm1))
v = Fr(34999, 10000)
num = sum(v * o for o, _, _ in rows)
l1det = Fr(f64(sum(abs(wq) for _, wq, _ in rows)))
l1m0 = Fr(f32(Fr(f64(sum(abs(wm1) for _, _, wm1 in rows))) * Fr(1.001)))
ewdet = Fr(f32(Fr(f64(12 * Fr(2.0 ** -24) * (l1det + abs(Fr(alr0)) * l1m0))) + Fr(1e-30)))
print(f"vector of {n_c} such coordinates under one alr = {alr0!r} ({tries} draws), v_c = +-3.4999 signed with the error:")
print(f"  sum |D_c - w_c| |v_c| / ewdet (as coded, with its casts) = {float(num / ewdet):.6f}   (> 1: the comment's inequality fails for the vector)")
