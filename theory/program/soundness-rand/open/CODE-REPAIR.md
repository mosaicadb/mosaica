# Proposed change to the encoder: stored tan φ ≥ true tan φ for every input

Track `soundness-rand/open`, 24 November 2026. This is a proposal. **Nothing under `crates/` was changed.** The diff is
against `crates/liminal/src/v2/mod.rs` at HEAD `52736f1` (the file is the same at `91f0520`). The statement it makes
true is Claim O4 of `CLAIMS.md`; the query's behaviour on the new stored values is Claim O5. The Python transcription
that was tested is `repaired_tan` and `rand_choose` in `o1_tan.py`. The Rust below was not compiled.

## What is wrong at HEAD

The encoder computes tan φ from a clamped cosine (mod.rs:1829–1830) and asserts the stored value against that
computed number (mod.rs:1855). Four kinds of input store a value below the true tan φ (Claim O3):

1. cos φ < 10⁻⁹: the clamp replaces the cosine, and the stored tan is 10⁹ whatever the true one is;
2. tan φ below about 10⁻³: 1 − cos² cancels. The computed tan can be exactly 0; failures were seen up to
   tan φ = 8·10⁻⁵ (the referee: 6.2·10⁻⁵ at 96 positions), never at or above τ₀(n_j);
3. ‖y‖ below 10⁻¹⁵⁴: ‖y‖² underflows and the computed tan is 0;
4. `rand_choose` takes no scale when its objective is +∞ or NaN for all six, and the row keeps the previous row's
   code and the previous block's sums.

Also, for a block that is exactly zero, `base - 1` at mod.rs:1862 is computed from `base = i64::MIN` (log₂ 0 cast to
i64). It wraps harmlessly with the release profile and panics with overflow checks (`o1_i64.rs`, `o1_i64.out`).

## The change

**In `encode_cluster`.** Class each rise of each block of each row:

- *zero*: every y_p is 0. The error is 0. Store κ = 0 (escape) and tan from a need of 10⁻¹⁰⁰ (the table's first
  value).
- *regular*: the computed cosine is at least 10⁻⁹ and 10⁻³⁰ ≤ ‖y‖ ≤ 10²⁵. Compute κ as before, and tan φ as
  ‖κ·ō − y‖/‖y‖ with one fused multiply–add per position. By identity (1) of Claim O4 this is at least
  tan φ·(1 − |θ|), θ the relative error of κ, for every size of tan φ: nothing cancels. Add 10⁻¹⁰⁰ for f64 underflow.
- *degenerate*: anything else. Store κ = 0 and tan = +∞, both as escapes. The query then computes an infinite
  half-width for the row at every level that uses these scalars and decides nothing (Claim O5); the row goes on to a
  later rise, or to its exact score.

**In `rand_choose`.** Take the first scale unconditionally, so that the code written is always the row's own. Every
row whose objective is not finite is then degenerate (Claim O4's proof).

The stored format, the tables, the calibration and the query are unchanged. Escapes are raw f32 values
(store.rs:526–529), so 0 and +∞ need nothing new. An index built before the change keeps the old values: rebuild.

```diff
--- a/crates/liminal/src/v2/mod.rs
+++ b/crates/liminal/src/v2/mod.rs
@@ -414,7 +414,7 @@ pub fn rand_choose(y: &[f64], maxd: &[usize], rises: &[&[u8]], out: &mut [u8], t
     let rms = (yn2 / m as f64).sqrt().max(1e-300);
     let mut best = f64::INFINITY;
     let value = &RAND_TABLES.0;
-    for &lam in LAMS.iter() {
+    for (li, &lam) in LAMS.iter().enumerate() {
         for p in 0..m {
             tmp[p] = rand_encode(y[p] / (lam * rms), maxd[p]);
         }
@@ -434,7 +434,9 @@ pub fn rand_choose(y: &[f64], maxd: &[usize], rises: &[&[u8]], out: &mut [u8], t
         for k in 0..nr {
             obj += ((cn[k] * yn2 - dot[k] * dot[k]).max(1e-300) / (dot[k] * dot[k]).max(1e-300)).ln();
         }
-        if obj < best {
+        // the first scale is always taken: when the objective is +inf or NaN for every scale the row must still get
+        // its own code and sums, not the previous row's
+        if li == 0 || obj < best {
             best = obj;
             out[..m].copy_from_slice(&tmp[..m]);
             for k in 0..nr {
@@ -1826,19 +1828,40 @@ fn encode_cluster(
             }
             for (slot, &j) in gp.thchg[lr].iter().enumerate() {
                 let (dot, cn) = rdc[j * nr + lr];
-                let cosf = (dot / (cn.sqrt() * yn[j] + 1e-300)).clamp(1e-9, 1.0);
-                let tanf = (1.0 - cosf * cosf).max(0.0).sqrt() / cosf;
-                let kappa = yn[j] * yn[j] / dot.max(1e-300);
+                let (b0, b1) = (gp.boff[j], gp.boff[j + 1]);
+                // zero: the block is 0 and so is its error (kappa = 0, tan = 0).
+                // regular: the code carries a usable share of the block and |y| is in range; kappa as before, and
+                // tan(phi) = |kappa o - y| / |y| with one fused operation per position, which does not cancel.
+                // otherwise: kappa = 0 and tan = +inf, so that the row's interval is infinite and decides nothing.
+                // (theory/program/soundness-rand/open/CLAIMS.md, O4 and O5)
+                let zero = y[b0..b1].iter().all(|&v| v == 0.0);
+                let regular = !zero && dot / (cn.sqrt() * yn[j] + 1e-300) >= 1e-9 && yn[j] >= 1e-30 && yn[j] <= 1e25;
+                let kappa = if regular { yn[j] * yn[j] / dot } else { 0.0 };
+                let tanf = if regular {
+                    let mut s = 0.0;
+                    for pp in b0..b1 {
+                        let d = kappa.mul_add(rand_value(rp[pp], gp.rdepth[lr][pp] as usize), -y[pp]);
+                        s += d * d;
+                    }
+                    s.sqrt() / yn[j]
+                } else if zero {
+                    0.0
+                } else {
+                    f64::INFINITY
+                };
                 let yd32 = yhv[j] as f32;
                 if let Some(cal) = cal.as_mut() {
-                    cal.tpool[lr][j].push(tanf);
-                    cal.kapool[lr][j].push((kappa / yd32 as f64).log2());
+                    // the pools are only quantiled (set_calibration): rises without a finite scale are left out
+                    if regular {
+                        cal.tpool[lr][j].push(tanf);
+                        cal.kapool[lr][j].push((kappa / yd32 as f64).log2());
+                    }
                     continue;
                 }
                 let row = gp.rrow[lr][slot];
                 let kb = gp.kbits[lr][j] as usize;
                 let kmaxc: i64 = if kb == 4 { 14 } else { 254 };
-                let tneed = tanf * (1.0 + 1e-7);
+                let tneed = tanf * (1.0 + 1e-7) + 1e-100;
                 let tc = match (0..15).find(|&c| gp.ttab[lr][j][c] as f64 >= tneed) {
                     Some(c) => c as u8,
                     None => {
@@ -1858,7 +1881,8 @@ fn encode_cluster(
                 let ks = gp.kstep[lr][j];
                 let eta = eta_steps(ks);
                 let mut kc = kmaxc as u8 + 1;
-                let base = (((kappa / yd32 as f64).log2() - (gp.ktab[lr][j][0] as f64).log2()) * ks).round() as i64;
+                // kappa = 0 (a zero or a degenerate rise) is not on the grid: no candidate, so it is stored as an escape
+                let base = if regular { (((kappa / yd32 as f64).log2() - (gp.ktab[lr][j][0] as f64).log2()) * ks).round() as i64 } else { -2 };
                 for cand in [base, base - 1, base + 1] {
                     if (0..=kmaxc).contains(&cand) {
                         let v = (yd32 * gp.ktab[lr][j][cand as usize]) as f64;
```

Notes on the diff, line by line.

- `rp[pp]` is the block's chosen code and `gp.rdepth[lr][pp]` the depth of position pp at this level, the same
  depths `rand_choose` was given for this rise (mod.rs:1768–1769), so `rand_value(..)` is ō_p. `y` is the row’s
  rotated vector (mod.rs:1775).
- With tanf = +∞, tneed is +∞: no table value is at least it, `roundup_abs(+∞, ..)` is +∞ (mod.rs:1662–1669; its
  loop ends because `r < v` is false), and the escape +∞ is pushed with code 15. With tanf = 0, tneed is 10⁻¹⁰⁰.
- The assertion at mod.rs:1855 stays. It now compares the stored value with a tanf that is itself proved to bound
  tan φ after the factor 1 + 10⁻⁷, and it holds for +∞ and for 0.
- With `base = -2` the candidates −2, −3, −1 are out of range, `kc` stays `kmaxc + 1` and mod.rs:1871–1873 pushes
  `kappa as f32` = 0. This also removes the `i64::MIN - 1` of a zero block.
- For a regular rise κ lies in [10⁻³⁰/√m, 2.6·10³⁶], inside f32's normal range, so the κ path is as at HEAD.
- `f64::mul_add` is a correctly rounded fused operation on every target. Written as `kappa * o - y` the change is
  not sound: 565 of 3,000 rows near a code point then compute a need below the true tan (`o1_tan.out`, mutant
  `nofma`).

## What it was tested on

`o1_tan.py` (the encoder's transcription of `t5_scalars.py`, with the changed lines), 3,000 items per population,
seed 11, the true tan in exact rationals: the 16-position breaking input of `t5_scalars.out`; uniform directions;
within 10⁻¹⁷ to 10⁻² of a code point, in blocks of 16, 64 and 96; on a code point and one ulp off it; the clamp
population and its neighbourhood; cos φ within 10⁻¹⁵ of 10⁻⁹ on both sides; ‖y‖ at and beyond both ends of the regular
range; zero blocks; one non-zero coordinate; outliers, coordinates 10⁻³⁰⁰ of the rest, −0; 4,096 positions.
**90,572 rises: at HEAD 14,289 stored values are below the true tan φ; with the change 0 are**, and 0 of the 38,079
regular needs are (the test that does not depend on the table). Table in `CLAIMS.md`, O4.

## Cost

- Width: none measurable. For every regular rise with tan φ > 10⁻⁹ the need is tan φ·(1 + 10⁻⁷) to nine digits.
- Build: n_j fused operations more per row, block and rise.
- Rows sent on undecided: the degenerate rises. Under the model, at most 10⁻¹¹² per rise for the rises the build
  makes (Claim O1).

## The alternative of one line (the referee's R3)

Keep the formula and assert, where the calibration is set, that every value of a block's tan table is at least
τ₀(n_j) = √(10⁷·(2n_j + 8)·2⁻⁵³). It closes case 2 without a probability, because a stored value is then never
below τ₀ and C2 (b) covers tan φ ≥ τ₀. It leaves cases 1, 3 and 4 as conditions (case 1 with the probability of
Claim O1), and it refuses an uncalibrated table. It is compatible with the change above and not needed with it.

## Two optional changes in the query (not needed for O4 or O5)

**A. A floor on the block norm.** `nd[j]` (q.rs:783) is 0 when the query's and the centre's weights on a block both
vanish. Then a degenerate rise gives 0·∞ = NaN in place of +∞. A NaN decides nothing, but `select_knn` sorts bounds
with `partial_cmp(..).unwrap()` (q.rs:4293) and would panic; that hazard exists at HEAD for any NaN bound. Replacing
line 783's value by its maximum with `f32::MIN_POSITIVE` keeps it an upper bound of ‖Δ_j‖ and makes the bounds
±∞.

**B. No decision on an infinite estimate.** After q.rs:2040, clear from `inm` and `outm` the lanes where the
estimate `est` is not finite (one ordered compare of |est| against +∞). Fewer decisions are always sound. With it,
Claim O7 needs no condition on the magnitudes of the inputs.
