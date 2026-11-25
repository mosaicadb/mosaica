# Proposed change to the encoder: stored tan φ ≥ true tan φ for every input

Track `soundness-rand/open`, 24 November 2026. This is a proposal. **Nothing under `crates/` was changed.** The diff is
against `crates/liminal/src/v2/mod.rs` at HEAD `52736f1` (the file is the same at `91f0520`). The statement it makes
true is Claim O4 of `CLAIMS.md`; the query's behaviour on the new stored values is Claim O5. The Python transcription
that was tested is `repaired_tan` and `rand_choose` in `o1_tan.py`.

**Status of the diff.** The track did not compile it. The referee did (`referee/referee-1.md` §4,
`referee/out_rust_checks.txt`), in scratch copies outside the repository:

- `git apply --check` accepts all four hunks against mod.rs at HEAD with no offset;
- `cargo check` on the patched crate finishes with no warning;
- the crate's library tests give the same results patched and unpatched: 60 passed and 61 failed on both as the
  repository stands (the 61 need the `synth4k` fixture, whose fitted files are not in the repository), and 103 passed
  and 19 failed on both with a fitted directory put in the fixture's place (the 19 are tied to `synth4k` itself);
- on three fitted directories of 6,000 rows and 64 dimensions the patched build's `store_hash` and `code_hash` equal
  HEAD's: the same index bit for bit. These indexes hold no zero and no degenerate rise, so this confirms the
  regular path only. Equality is not guaranteed in general: the regular tan differs from HEAD's by rounding (10⁻¹³
  typically), which can move a table value or a code by one step;
- `rand_choose` copied verbatim and compiled shows the stale code at HEAD and its absence with the diff
  (`referee/out_stale_rs.txt`).

**Not verified by anyone:** a build with the repository's own fixture and flags (`synth4k`, `.cargo/config.toml`'s
`target-cpu=native`; the test `synth4k_reference_hashes` will say whether that index is unchanged), and an index that
actually contains a zero or a degenerate rise, queried end to end.

## What is wrong at HEAD

The encoder computes tan φ from a clamped cosine (mod.rs:1829–1830) and asserts the stored value against that
computed number (mod.rs:1855). Four kinds of input store a value below the true tan φ (Claim O3):

1. cos φ < 10⁻⁹: the clamp replaces the cosine, and the stored tan is 10⁹ whatever the true one is;
2. tan φ below about 10⁻³: 1 − cos² cancels. The computed tan can be exactly 0; failures were seen up to
   tan φ = 8·10⁻⁵ (the referee: 6.2·10⁻⁵ at 96 positions), never at or above τ₀(n_j);
3. every |y_p| below 2⁻⁵³⁷ = 2·10⁻¹⁶²: ‖y‖² underflows to 0 and the computed tan is 0 (up to about 10⁻¹⁵⁴ the squares
   are subnormal and the computed tan is wrong without being 0);
4. `rand_choose` takes no scale when its objective is +∞ for all six, and the row keeps the previous row's code and
   the previous block's sums. (A NaN does not arise: Rust's `f64::max` drops a NaN operand, so an overflowing ‖y‖²
   gives a finite objective. The first version of this file said otherwise.)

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
row whose objective is +∞ is then degenerate (Claim O4's proof). For a finite objective the scale chosen is HEAD's.

**What does not change.** The file format: escapes are raw f32 values (store.rs:526–529), so 0 and +∞ need nothing
new. The query's code. The procedure of the calibration. The choice of scale and the stored code of every row whose
objective is finite. The κ of a regular rise, bit for bit (a regular rise has dot ≥ 4·10⁻⁴² > 10⁻³⁰⁰, so the removed
`.max(1e-300)` did nothing there).

**What changes, beyond the four failures.**

- *The fitted tables, on data that has zero or degenerate rises.* The calibration pools no longer receive those
  rises. At HEAD they received tan = 10⁹ (or 0) and log₂ κ = ±∞ for them. The quantiles, and so the tan and κ tables,
  move on such data. An empty pool is handled as at HEAD (mod.rs:2100, 2121).
- *A zero block's decisions.* It stores the table's first tan value in place of the clamp's 10⁹: one escape fewer
  per rise, and the row is no longer widened by ȳ_j·10⁹·Δ̄_j. Such a row can now be decided at a level where HEAD left
  it open. This is sound (the block's error is 0), but it is a change in decisions.
- *A degenerate rise's row* (cos φ < 10⁻⁹, or ‖y_j‖ outside [10⁻³⁰, 10²⁵]) is undecided at every level that uses the
  rise's scalars and goes on to a later rise or to its exact score. At HEAD it was decided with scalars that did not
  bound its error.
- *A row in the stale-code case* gets its own code.
- *A regular rise's tan* differs from HEAD's by rounding where HEAD's was right, and is larger where HEAD's was low.
- *Saved indexes.* `build.rs` puts every library source in the key of a saved index, so an index saved before the
  change is stale after it and is rebuilt without further action (the referee's reading).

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

- The diff is left exactly as the referee applied and compiled it. One comment in it is inaccurate: in
  `rand_choose`, "+inf or NaN for every scale" should read "+inf for every scale" (a NaN cannot arise there, see
  above). Correct the comment when applying; no code changes.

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
  not sound: 561 of 3,000 rows near a code point then compute a need below the true tan (`o1_tan.out`, mutant
  `nofma`; the referee: 1,425 and 1,389 rises). The workspace builds with `target-cpu=native`, so it is one
  instruction; without that flag it is a call into libm per position.
- The constant `1e-100` is needed: on a block that sits exactly on a code with a residual of 10⁻²⁰⁰ to 10⁻¹⁶⁵
  elsewhere, the need without it is 0 in 3,000 of 3,000 rows (the referee's input, now in `o1_tan.py`).

## What it was tested on

By the track, `o1_tan.py` (its own transcription of `rand_choose` with Rust's `max` and the previous row's state
kept, and of the changed lines), 3,000 items per population, seed 11, the true tan in exact rationals: the
16-position breaking input of `t5_scalars.out`; uniform directions; within 10⁻¹⁷ to 10⁻² of a code point, in blocks of
16, 64 and 96; on a code point and one ulp off it; the clamp population and its neighbourhood; cos φ within 10⁻⁶
(relative) of 10⁻⁹ on both sides; ‖y‖ at and beyond both ends of the regular range; zero blocks; one non-zero
coordinate; the referee's underflow input; the stale-code rows; outliers, coordinates 10⁻³⁰⁰ of the rest, −0; 4,096
positions. **101,606 rises: at HEAD 18,917 stored values are below the true tan φ (or belong to a code with no κ);
with the change 0 are**, and 0 of the 46,017 regular needs are (the test that does not depend on the table). Table
in `CLAIMS.md`, O4. By the referee, on its own transcription: 0 of 86,668 regular needs; and on the Rust: the list
under "Status of the diff".

## Cost

- Width: none measurable. For every regular rise with tan φ > 10⁻⁹ the need is tan φ·(1 + 10⁻⁷) to nine digits.
- Build: n_j fused operations more per row, block and rise.
- Rows sent on undecided: the degenerate rises. Under the model, at most 10⁻¹¹² per rise for the rises the build
  makes (Claim O1). On data outside the model (blocks of norm below 10⁻³⁰ or above 10²⁵, blocks that vanish on the
  coded positions) every such row goes to a later rise or to its exact score.

## The alternative of one line (the referee's R3)

Keep the formula and assert, where the calibration is set, that every value of a block's tan table is at least
τ₀(n_j) = √(10⁷·(2n_j + 8)·2⁻⁵³). It closes case 2 without a probability, because a stored value is then never
below τ₀ and C2 (b) covers tan φ ≥ τ₀. It leaves cases 1, 3 and 4 as conditions (case 1 with the probability of
Claim O1), and it refuses an uncalibrated table. It is compatible with the change above and not needed with it.

## Three optional changes (not needed for O4 or O5; none was compiled)

**A. A floor on the block norm (query).** `nd[j]` (q.rs:783) is 0 when the query's and the centre's weights on a
block both vanish. Then a degenerate rise gives 0·∞ = NaN in place of +∞. A NaN decides nothing, but `select_knn`
sorts bounds with `partial_cmp(..).unwrap()` (q.rs:4293) and would panic on a NaN in a candidate's first interval;
that hazard exists at HEAD for any NaN bound. Replacing line 783's value by its maximum with `f32::MIN_POSITIVE`
keeps it an upper bound of ‖Δ_j‖ and makes the bounds ±∞. `nd` is read only at q.rs:1446, 1477 and 2017 (the
referee's reading).

**B. No decision on an infinite estimate (query).** After q.rs:2040, clear from `inm` and `outm` the lanes where the
estimate `est` is not finite (one ordered compare of |est| against +∞). Fewer decisions are always sound. With it,
Claim O7 needs no condition at all.

**C. A floor of 2⁻⁴⁰ on the stored tan (encoder; the referee's suggestion).** In the diff, write
`let tneed = (tanf * (1.0 + 1e-7)).max(2f64.powi(-40));` in place of `tanf * (1.0 + 1e-7) + 1e-100`. It is sound for
O4 (proof in `CLAIMS.md`, O7 (c′): when the need is the floor, tan φ is below it; the underflow that `1e-100` paid
for is below the floor's margin). Every stored tan, from a table or an escape, is then at least 2⁻⁴⁰, and Claim
O7 (c′) holds whatever the tables contain: no decision at an overflow while |c0| + Σ_j κ̂_j·ekw_j ≤ 3·10³⁸. Without
it the same holds for escapes and for tables whose values are at least 2⁻⁴⁰, which fitted tables are. It changes no
stored value on ordinary data (the escape's floor is already 2⁻⁴⁰; for tanf above 10⁻⁸⁴ the constant added nothing).
Tested on the need only, in Python: 0 of 46,017 regular needs below the true tan (`o1_tan.out`, last line). The diff
the referee compiled and hashed is the one above with `+ 1e-100`; this variant has not been through that.
