//! The centres' own code (`BuildOptions::centre_code`): the clusters' centres coded as one more group of the index's
//! nested deterministic code, so that the clusters are ordered with the code, the kernel and the decision rule that
//! read the rows.
//!
//! What is coded is each centre's offset from the centres' mean, x_c = m_c - mu (mu weighted by the clusters' rows,
//! so the data's mean), in the centres' own principal basis (the eigenvectors of their covariance, weighted the same
//! way). The basis is truncated: the greedy nested allocation (`det_alloc_tree`) gives the code's bits over the first
//! `pcap` principal directions with an isotropic profile, and the p directions up to the last one it gives a bit (p a
//! multiple of 4) are kept as int8 rows V~ (one scale per row, as a group's basis), so that a query's basis product is
//! p x n, not n x n. A centre's coordinates are z = (V~ V~')^-1 V~ x (least squares), and its rest r = x - V~' z is
//! orthogonal to the rows' span; the rest is one more coordinate that never gets a bit. As for a row, each coordinate
//! is coded as z_i / (sig_i s) (sig_i^2 its variance, s the centre's item scale |x| / sqrt(sum lam)), one level of
//! `bytes` bytes, its fields packed into 4-bit units in blocks of 32 centres (`det_levels`, `encode_det`), with the
//! weighted error norm |(z - s sig val) / D| (the rest's |r| / D_p included) stored as a 4-bit code on the level's grid
//! and rounded up.
//!
//! A query scores every centre with the fast-scan kernel (`kern::build_lut`, `kern::part_sums2`) on the weights
//! qv sig, qv = V~ q (exact to one rounding, `q::basis_product`):
//!
//!     q.m_c ~ q.mu + s_c (off + scale S_c)
//!
//! with the certified half-width h_c = |D qv'| nu_c + s_c (err + ewdet) + fixed (weighted Cauchy-Schwarz, qv' = qv
//! and the rest's |P_perp q| <= sqrt(|q|^2 - |qv|^2 / gmax), gmax a bound on V~ V~''s largest eigenvalue; nu_c the
//! stored norm; err the tables' rounding; ewdet the weights' f32 rounding; fixed the least squares' residual and the
//! products' rounding), and the spread of its error, tau_c = sqrt(T / U) nu_c, the rows' rule (`wrule`: the predicted
//! spread T = sum_i qv_i^2 E e_i^2 + E |r|^2 / (n - p) |P_perp q|^2 at the mean stored norm sqrt(U), scaled by the
//! centre's own stored norm, `layered.md` 4.2).
//!
//! Approximate k-NN (today's stop) keys each cluster by its estimate plus psi tau_c in place of q.m and scores exactly
//! (today's int8 centres) only the clusters whose widened key reaches the stream (`adaptive::Refined`); the exact
//! queries take the interval [est - h, est + h] to settle a cluster's cut without its f64 product
//! (`q::cut_settles`). The approximate threshold query and the one-price stop score every centre as before.
//!
//! Stored in the saved index's `centre_code.bin` (`FILE`); the plan (allocation, weights, fields) is derived again from
//! the stored variances when the index is opened (`derive`).

use super::kern::{build_lut, part_sums2, LevelLut};
use super::q::{basis_product, Prep2, U};
use super::store::{Rd, Wr};
use super::*;
use crate::simd::*;

/// The file of a saved index that holds the code.
pub const FILE: &str = "centre_code.bin";
/// The file's format: changed whenever what it holds changes, so that an older file is refused (rebuild the index).
const MAGIC: u64 = 0x4c49_4d43_4343_0001;
/// The most principal directions the allocation may give bits to (the query's basis product is at most this many rows
/// of n), unless the build gives another.
pub const P_CAP: usize = 128;

/// u = 2^-53, the unit roundoff of f64.
const U64: f64 = f64::EPSILON / 2.0;

pub struct CentreCode {
    // ---- stored ----
    /// code bytes per centre (one level)
    pub bytes: usize,
    /// the most directions the allocation could use, and the directions kept (basis rows, a multiple of 4)
    pub pcap: usize,
    pub p: usize,
    pub n: usize,
    pub k: usize,
    /// the centres' mean (weighted by rows)
    pub mu: Vec<f64>,
    /// the variances the allocation ran on (pcap principal variances)
    pub lam_alloc: Vec<f64>,
    /// the coordinates' variances (p), then the rest's (mean |r|^2)
    pub lam: Vec<f64>,
    /// the basis rows in int8 (p x n) and their scales
    pub v8t: Vec<i8>,
    pub vsc: Vec<f64>,
    /// an upper bound on the largest eigenvalue of V~ V~'
    pub gmax: f64,
    /// the least squares' residual inside the span and the rounding of the rest, per unit of |q| |x_c|
    pub e_res: f64,
    /// the stored norms' grid offset
    pub kmin: i32,
    /// per centre its item scale (padded with zeros to whole blocks)
    pub eta: Vec<f32>,
    /// the level's codes (blocks x units x 16 bytes) and the norm codes (blocks x 16 bytes)
    pub codes: Vec<u8>,
    pub scal: Vec<u8>,
    /// the norms off the grid: (centre, value), ascending
    pub esc: Vec<(u32, f32)>,
    /// per coordinate the mean squared coding error over the centres, then the rest's per dimension
    pub ev: Vec<f64>,
    /// the mean squared stored norm
    pub u2: f64,
    // ---- derived (`derive`) ----
    pub mu_norm: f64,
    pub lamsum: f64,
    pub sig: Vec<f32>,
    pub d: Vec<Vec<f32>>,
    pub pconst: Vec<f32>,
    pub ntab: [f32; 16],
    pub levels: Vec<LevelPlan>,
    pub et: ExpTab,
    pub nblk: usize,
}

/// A query's setup for the code: q.mu, the basis product, the rest's norm bound, the weighted norm |D qv'|, the
/// spread per unit of stored norm sqrt(T / U), the level's tables and the weights' rounding bound.
pub struct CentreQuery {
    pub qmu: f64,
    pub qmu_err: f64,
    pub qn: f64,
    pub qv: Vec<f64>,
    pub perp: f64,
    pub dwa: f64,
    pub tau_u: f64,
    pub ewdet: f64,
    pub lut: LevelLut,
}

impl CentreCode {
    /// The code of the K centres `centres` (K x n, as the index stores them), weighted by their clusters' rows `sizes`,
    /// at `bytes` bytes a centre (even, at most 128), the allocation over at most `pcap` principal directions (a
    /// multiple of 4), with the index's tree tables `dt`.
    pub fn build(centres: &[f32], sizes: &[usize], n: usize, bytes: usize, pcap: usize, dt: &DetTab) -> Result<CentreCode, String> {
        let k = sizes.len();
        if k == 0 || centres.len() != k * n {
            return Err(format!("the centre code needs K x n centres, not {} values for {k} clusters of {n}", centres.len()));
        }
        if bytes < 2 || bytes % 2 != 0 || bytes > 128 {
            return Err(format!("the centre code's bytes per centre are even, 2 to 128, not {bytes}"));
        }
        if pcap < 4 || pcap % 4 != 0 {
            return Err(format!("the centre code's directions are a multiple of 4, not {pcap}"));
        }
        let pcap = pcap.min(n / 4 * 4);
        let w: Vec<f64> = sizes.iter().map(|&s| s as f64).collect();
        let wt: f64 = w.iter().sum();
        let (w, wt) = if wt > 0.0 { (w, wt) } else { (vec![1.0; k], k as f64) };
        // the weighted mean and covariance
        let mut mu = vec![0f64; n];
        for c in 0..k {
            for j in 0..n {
                mu[j] += w[c] * centres[c * n + j] as f64;
            }
        }
        mu.iter_mut().for_each(|x| *x /= wt);
        let x: Vec<f64> = (0..k * n).map(|i| centres[i] as f64 - mu[i % n]).collect();
        let xw: Vec<f64> = (0..k * n).map(|i| x[i] * (w[i / n] / wt).sqrt()).collect();
        let mut cov = vec![0f64; n * n];
        unsafe { matrixmultiply::dgemm(n, k, n, 1.0, xw.as_ptr(), 1, n as isize, xw.as_ptr(), n as isize, 1, 0.0, cov.as_mut_ptr(), n as isize, 1) };
        drop(xw);
        let (vals, vecs) = crate::fit::eigh_desc(&cov, n)?;
        let lam_alloc: Vec<f64> = vals[..pcap].iter().map(|&v| v.max(0.0)).collect();
        // the directions the allocation gives bits to, rounded up to whole blocks of four rows
        let (_, states) = det_alloc_tree(&lam_alloc, &vec![1.0; pcap], dt, &[bytes]);
        let last = states[0].iter().rposition(|&s| s != (0, 0)).map_or(0, |c| c + 1);
        let p = last.div_ceil(4).max(1) * 4;
        // the int8 rows of the first p eigenvectors, as a group's basis
        let vcols: Vec<f32> = (0..n * p).map(|i| vecs[(i / p) * n + i % p] as f32).collect();
        let (v8t, vsc) = int8_basis_cols(&vcols, n, p);
        let vt: Vec<f64> = (0..p * n).map(|i| v8t[i] as f64 * vsc[i / n]).collect();
        // G = V~ V~', a bound on its largest eigenvalue (Gershgorin) and on the smallest from below
        let mut g = vec![0f64; p * p];
        unsafe { matrixmultiply::dgemm(p, n, p, 1.0, vt.as_ptr(), n as isize, 1, vt.as_ptr(), 1, n as isize, 0.0, g.as_mut_ptr(), p as isize, 1) };
        let gmax = (0..p).map(|r| (0..p).map(|c| g[r * p + c].abs()).sum::<f64>()).fold(0.0, f64::max) * (1.0 + 1e-10);
        let gmin = (0..p).map(|r| g[r * p + r] - (0..p).filter(|&c| c != r).map(|c| g[r * p + c].abs()).sum::<f64>()).fold(f64::INFINITY, f64::min) * (1.0 - 1e-10);
        if !(gmin > 0.25) {
            return Err(format!("the centre code's int8 basis rows are far from orthonormal (smallest eigenvalue bound {gmin})"));
        }
        let ginv = gauss_jordan_inverse(&g, p);
        // the coordinates z = X V~' G^-1 and the rest r = X - z V~
        let mut y = vec![0f64; k * p];
        unsafe { matrixmultiply::dgemm(k, n, p, 1.0, x.as_ptr(), n as isize, 1, vt.as_ptr(), 1, n as isize, 0.0, y.as_mut_ptr(), p as isize, 1) };
        let mut z = vec![0f64; k * p];
        unsafe { matrixmultiply::dgemm(k, p, p, 1.0, y.as_ptr(), p as isize, 1, ginv.as_ptr(), p as isize, 1, 0.0, z.as_mut_ptr(), p as isize, 1) };
        let mut zv = vec![0f64; k * n];
        unsafe { matrixmultiply::dgemm(k, p, n, 1.0, z.as_ptr(), p as isize, 1, vt.as_ptr(), n as isize, 1, 0.0, zv.as_mut_ptr(), n as isize, 1) };
        let rest: Vec<f64> = (0..k * n).map(|i| x[i] - zv[i]).collect();
        drop(zv);
        // V~ r, which least squares leaves at rounding: the rest's part inside the span
        let mut vr = vec![0f64; k * p];
        unsafe { matrixmultiply::dgemm(k, n, p, 1.0, rest.as_ptr(), n as isize, 1, vt.as_ptr(), 1, n as isize, 0.0, vr.as_mut_ptr(), p as isize, 1) };
        let norm = |v: &[f64]| v.iter().map(|a| a * a).sum::<f64>().sqrt();
        let rn: Vec<f64> = (0..k).map(|c| norm(&rest[c * n..(c + 1) * n]) * (1.0 + 1e-12)).collect();
        let xn: Vec<f64> = (0..k).map(|c| norm(&x[c * n..(c + 1) * n])).collect();
        // |q.r| <= |P_perp q| |r| + |q' V~' G^-1 V~ r| <= |P_perp q| |r| + |q| sqrt(gmax) / gmin |V~ r|, and the rest's
        // and the coordinates' rounding (1e-12 of |x| + sum |z| |v~|)
        let mut e_res = 0f64;
        for c in 0..k {
            let zs: f64 = z[c * p..(c + 1) * p].iter().map(|a| a.abs()).sum();
            let e = gmax.sqrt() / gmin * norm(&vr[c * p..(c + 1) * p]) + 1e-12 * (xn[c] + zs * gmax.sqrt());
            e_res = e_res.max(e / xn[c].max(1e-300));
        }
        let e_res = e_res * 2.0 + 1e-15;
        // the coordinates' variances (weighted) and the rest's
        let mut lam = vec![0f64; p + 1];
        for c in 0..k {
            for i in 0..p {
                lam[i] += w[c] / wt * z[c * p + i] * z[c * p + i];
            }
            lam[p] += w[c] / wt * rn[c] * rn[c];
        }
        let mut cc = CentreCode {
            bytes, pcap, p, n, k, mu, lam_alloc, lam, v8t, vsc, gmax, e_res, kmin: 0, eta: Vec::new(), codes: Vec::new(), scal: Vec::new(), esc: Vec::new(),
            ev: vec![0.0; p + 1], u2: 0.0, mu_norm: 0.0, lamsum: 0.0, sig: Vec::new(), d: Vec::new(), pconst: Vec::new(), ntab: [0.0; 16], levels: Vec::new(),
            et: ExpTab::default(), nblk: 0,
        };
        cc.derive(dt)?;
        // each centre's coordinates with its rest as one more, and its item scale
        let ze: Vec<Vec<f64>> = (0..k).map(|c| z[c * p..(c + 1) * p].iter().copied().chain([rn[c]]).collect()).collect();
        let nblk = cc.nblk;
        cc.eta = vec![0f32; nblk * BLK];
        for c in 0..k {
            let s2: f64 = ze[c].iter().map(|a| a * a).sum();
            cc.eta[c] = ((s2 / cc.lamsum).sqrt().max(1e-12)) as f32;
        }
        let units = cc.levels[0].units;
        let (mut val, mut uvec) = (vec![0f64; p + 1], vec![0f64; p + 1]);
        // the norms' grid from the centres themselves (as a group's from its calibration sample): its bottom at their
        // 0.3% quantile
        {
            let mut lc = vec![vec![0u8; nblk * units * 16]];
            let mut ls = vec![vec![0u8; nblk * 16]];
            let mut kp = vec![Vec::new()];
            let mut esc = Vec::new();
            let dc = cc.coder(dt);
            for c in 0..k {
                encode_det(&dc, &ze[c], cc.eta[c], c, &mut val, &mut uvec, &mut lc, &mut ls, &mut esc, Some(&mut kp), None);
            }
            let kmin = crate::util::quantile(&mut kp[0], 0.003).floor() as i32;
            cc.set_kmin(kmin);
        }
        let mut lc = vec![vec![0u8; nblk * units * 16]];
        let mut ls = vec![vec![0u8; nblk * 16]];
        let mut esc = Vec::new();
        let mut ev = vec![0f64; p + 1];
        let mut u2 = 0f64;
        {
            let dc = cc.coder(dt);
            for c in 0..k {
                let ne = esc.len();
                encode_det(&dc, &ze[c], cc.eta[c], c, &mut val, &mut uvec, &mut lc, &mut ls, &mut esc, None, None);
                let s = cc.eta[c] as f64;
                for i in 0..p {
                    let e = ze[c][i] - s * cc.sig[i] as f64 * val[i];
                    ev[i] += e * e / k as f64;
                }
                ev[p] += rn[c] * rn[c] / (n - p).max(1) as f64 / k as f64;
                let code = nib(&ls[0], c);
                let nu = if esc.len() > ne { esc[ne].3 as f64 } else { ((cc.pconst[0] * cc.eta[c]) * cc.ntab[code]) as f64 };
                u2 += nu * nu / k as f64;
            }
        }
        cc.codes = lc.pop().unwrap();
        cc.scal = ls.pop().unwrap();
        cc.esc = esc.into_iter().map(|(_, _, i, v)| (i, v)).collect();
        cc.ev = ev;
        cc.u2 = u2;
        Ok(cc)
    }

    /// The plan from the stored values: the allocation (again, from `lam_alloc`), the weights and norm prediction (the
    /// rest as one more coordinate with no bits, its profile weight the n - p dimensions it spans), the level's fields
    /// and the norms' grid.
    fn derive(&mut self, dt: &DetTab) -> Result<(), String> {
        let (n, p) = (self.n, self.p);
        let (moves, states) = det_alloc_tree(&self.lam_alloc, &vec![1.0; self.lam_alloc.len()], dt, &[self.bytes]);
        let last = states[0].iter().rposition(|&s| s != (0, 0)).map_or(0, |c| c + 1);
        if last.div_ceil(4).max(1) * 4 != p || self.lam.len() != p + 1 {
            return Err(format!("the centre code's allocation gives {p} directions, its plan {last}"));
        }
        let st: Vec<(u8, u8)> = states[0][..p].iter().copied().chain([(0, 0)]).collect();
        let pq: Vec<f64> = (0..p).map(|_| 1.0).chain([(n - p) as f64]).collect();
        self.lamsum = self.lam.iter().sum::<f64>().max(1e-300);
        self.sig = self.lam.iter().map(|&l| (l.sqrt() as f32).max(1e-30)).collect();
        let (d, pconst) = det_weights(&self.lam, &pq, &[st], dt, self.lamsum);
        (self.d, self.pconst) = (d, pconst);
        self.et = ExpTab::default();
        self.levels = det_levels(&moves, dt, &mut self.et);
        self.nblk = self.k.div_ceil(BLK);
        self.mu_norm = self.mu.iter().map(|a| a * a).sum::<f64>().sqrt();
        self.set_kmin(self.kmin);
        Ok(())
    }

    fn set_kmin(&mut self, kmin: i32) {
        self.kmin = kmin;
        for c in 0..15 {
            self.ntab[c] = 2f64.powf((OFF[c] + kmin) as f64 / 16.0) as f32;
        }
    }

    fn coder<'a>(&'a self, dt: &'a DetTab) -> DetCoder<'a> {
        DetCoder { levels: &self.levels, sig: &self.sig, d: &self.d, pconst: &self.pconst, kmin: std::slice::from_ref(&self.kmin), ntab: std::slice::from_ref(&self.ntab), codes: dt, et: &self.et }
    }

    /// The bytes a query reads per centre: the code, its item scale (f32) and its norm code (half a byte).
    pub fn bytes_per_centre(&self) -> f64 {
        self.bytes as f64 + 4.5
    }

    /// The query's setup (`pr` the query as the order scores it, scaled or not).
    pub fn query(&self, pr: &Prep2) -> CentreQuery {
        let (n, p) = (self.n, self.p);
        let qn = pr.qn;
        let qmu = crate::util::dot64(&pr.q64, &self.mu);
        let qmu_err = (n + 4) as f64 * U64 * qn * self.mu_norm * 2.0;
        let qv = basis_product(&self.v8t, &self.vsc, n, p, pr);
        let qv2: f64 = qv.iter().map(|a| a * a).sum();
        let perp = ((qn * qn * (1.0 + 1e-12) - qv2 * (1.0 - 1e-12) / self.gmax).max(0.0)).sqrt() * (1.0 + 1e-12) + 1e-15 * qn;
        let mut dw2 = 0f64;
        let mut t = 0f64;
        let mut w = vec![0f32; p + 1];
        let mut l1 = 0f64;
        for i in 0..p {
            let d = self.d[0][i] as f64;
            dw2 += qv[i] * qv[i] * d * d;
            t += qv[i] * qv[i] * self.ev[i];
            w[i] = (qv[i] * self.sig[i] as f64) as f32;
            l1 += w[i].abs() as f64;
        }
        let dp = self.d[0][p] as f64;
        dw2 += perp * perp * dp * dp;
        t += perp * perp * self.ev[p];
        let dwa = (dw2 + 1e-12 * qn * qn).sqrt() * (1.0 + 1e-7);
        let mut lut = LevelLut::default();
        unsafe { build_lut(&w, &self.levels[0], &self.et, None, &mut lut) };
        CentreQuery { qmu, qmu_err, qn, qv, perp, dwa, tau_u: (t / self.u2.max(1e-300)).sqrt(), ewdet: 12.0 * U * l1 + 1e-30, lut }
    }

    /// The decoded stored norm of centre c, for norm code `code`.
    #[inline]
    fn nu(&self, c: usize, code: usize) -> f64 {
        if code < 15 {
            ((self.pconst[0] * self.eta[c]) * self.ntab[code]) as f64
        } else {
            let i = self.esc.partition_point(|e| (e.0 as usize) < c);
            self.esc[i].1 as f64
        }
    }

    /// Every centre's estimate of q.m widened by `psi` times its spread, est_c + psi tau_c (f32, padded to whole
    /// blocks): the key the approximate order streams before it scores a centre exactly.
    pub fn upper(&self, cq: &CentreQuery, psi: f64, out: &mut Vec<f32>) {
        out.clear();
        out.resize(self.nblk * BLK, 0.0);
        let pl = &cq.lut.parts[0];
        let units = self.levels[0].units;
        let c = psi * cq.tau_u;
        // the spread per norm code, c pconst ntab[code] (0 for an escape, added below)
        let mut tw = [0f32; 16];
        for j in 0..15 {
            tw[j] = (c * (self.pconst[0] * self.ntab[j]) as f64) as f32;
        }
        unsafe {
            let (o, sc, mu) = (_mm512_set1_ps(pl.off), _mm512_set1_ps(pl.scale), _mm512_set1_ps(cq.qmu as f32));
            let twv = _mm512_loadu_ps(tw.as_ptr());
            for b in 0..self.nblk {
                let (s0, s1) = part_sums2(self.codes.as_ptr().add(b * units * 16), cq.lut.hi.as_ptr(), cq.lut.lo.as_ptr(), units / 4);
                let (n0, n1) = kern::row_nibbles(self.scal.as_ptr().add(b * 16));
                for (h, (s, nb)) in [(s0, n0), (s1, n1)].into_iter().enumerate() {
                    let at = b * BLK + 16 * h;
                    let eta = _mm512_loadu_ps(self.eta.as_ptr().add(at));
                    let inner = _mm512_add_ps(_mm512_fmadd_ps(s, sc, o), _mm512_permutexvar_ps(nb, twv));
                    _mm512_storeu_ps(out.as_mut_ptr().add(at), _mm512_fmadd_ps(eta, inner, mu));
                }
            }
        }
        for &(i, v) in &self.esc {
            out[i as usize] += (c * v as f64) as f32;
        }
    }

    /// Every centre's certified interval on q.m, [lo, hi] (K values each): the estimate less and plus its
    /// deterministic half-width.
    pub fn intervals(&self, cq: &CentreQuery, lo: &mut Vec<f64>, hi: &mut Vec<f64>) {
        lo.clear();
        hi.clear();
        let pl = &cq.lut.parts[0];
        let units = self.levels[0].units;
        let (off, scale) = (pl.off as f64, pl.scale as f64);
        let tab = pl.err as f64 + cq.ewdet;
        let fixed = cq.qmu_err + 1e-12 * cq.qn;
        let rest = self.e_res * cq.qn * self.lamsum.sqrt() * (1.0 + 1e-6);
        let mut sv = [0f32; 32];
        for b in 0..self.nblk {
            unsafe {
                let (s0, s1) = part_sums2(self.codes.as_ptr().add(b * units * 16), cq.lut.hi.as_ptr(), cq.lut.lo.as_ptr(), units / 4);
                _mm512_storeu_ps(sv.as_mut_ptr(), s0);
                _mm512_storeu_ps(sv.as_mut_ptr().add(16), s1);
            }
            for (i, &s) in sv.iter().enumerate() {
                let c = b * BLK + i;
                if c >= self.k {
                    break;
                }
                let eta = self.eta[c] as f64;
                let part = off + scale * s as f64;
                let est = cq.qmu + eta * part;
                let fl = 1e-12 * (cq.qmu.abs() + eta * (off.abs() + scale * s as f64));
                let h = cq.dwa * self.nu(c, nib(&self.scal, c)) * (1.0 + 1e-6) + eta * tab + eta * rest + fixed + fl;
                lo.push(est - h);
                hi.push(est + h);
            }
        }
    }

    /// The code as `FILE` holds it.
    pub fn to_bytes(&self) -> Vec<u8> {
        let mut w = Wr::default();
        w.put(MAGIC);
        for x in [self.bytes, self.pcap, self.p, self.n, self.k] {
            w.put(x as u64);
        }
        w.put(self.kmin as f64);
        for x in [self.gmax, self.e_res, self.u2] {
            w.put(x);
        }
        w.arr(&self.mu);
        w.arr(&self.lam_alloc);
        w.arr(&self.lam);
        w.arr(&self.v8t);
        w.arr(&self.vsc);
        w.arr(&self.eta);
        w.arr(&self.codes);
        w.arr(&self.scal);
        w.arr(&self.esc.iter().map(|e| e.0).collect::<Vec<u32>>());
        w.arr(&self.esc.iter().map(|e| e.1).collect::<Vec<f32>>());
        w.arr(&self.ev);
        w.0
    }

    /// The code read from `FILE`'s bytes, its plan derived with the index's tree tables `dt`, checked against an index
    /// of K clusters of n dimensions.
    pub fn from_bytes(b: &[u8], dt: &DetTab, k: usize, n: usize) -> Result<CentreCode, String> {
        let bad = |e: String| format!("{FILE}: {e}; rebuild the index");
        let mut r = Rd(b);
        if r.get::<u64>().map_err(&bad)? != MAGIC {
            return Err(bad("not a centre code of this format".into()));
        }
        let mut u = [0usize; 5];
        for x in u.iter_mut() {
            *x = r.get::<u64>().map_err(&bad)? as usize;
        }
        let [bytes, pcap, p, nn, kk] = u;
        let kmin = r.get::<f64>().map_err(&bad)? as i32;
        let (gmax, e_res, u2) = (r.get::<f64>().map_err(&bad)?, r.get::<f64>().map_err(&bad)?, r.get::<f64>().map_err(&bad)?);
        let mut cc = CentreCode {
            bytes, pcap, p, n: nn, k: kk, kmin, gmax, e_res, u2,
            mu: r.arr().map_err(&bad)?, lam_alloc: r.arr().map_err(&bad)?, lam: r.arr().map_err(&bad)?, v8t: r.arr().map_err(&bad)?, vsc: r.arr().map_err(&bad)?,
            eta: r.arr().map_err(&bad)?, codes: r.arr().map_err(&bad)?, scal: r.arr().map_err(&bad)?, esc: Vec::new(), ev: Vec::new(),
            mu_norm: 0.0, lamsum: 0.0, sig: Vec::new(), d: Vec::new(), pconst: Vec::new(), ntab: [0.0; 16], levels: Vec::new(), et: ExpTab::default(), nblk: 0,
        };
        let (ei, ev): (Vec<u32>, Vec<f32>) = (r.arr().map_err(&bad)?, r.arr().map_err(&bad)?);
        cc.ev = r.arr().map_err(&bad)?;
        if !r.0.is_empty() {
            return Err(bad("data past the code".into()));
        }
        if kk != k || nn != n || p > n || p % 4 != 0 || pcap > n || cc.lam_alloc.len() != pcap || cc.mu.len() != n || cc.v8t.len() != p * n || cc.vsc.len() != p || cc.ev.len() != p + 1 || ei.len() != ev.len() {
            return Err(bad(format!("a code of {kk} centres of {nn} dimensions does not fit an index of {k} of {n}, or its arrays do not fit it")));
        }
        cc.esc = ei.into_iter().zip(ev).collect();
        cc.derive(dt).map_err(bad)?;
        let units = cc.levels[0].units;
        if cc.eta.len() != cc.nblk * BLK || cc.codes.len() != cc.nblk * units * 16 || cc.scal.len() != cc.nblk * 16 || cc.esc.iter().any(|e| e.0 as usize >= k) || !cc.esc.windows(2).all(|w| w[0].0 < w[1].0) {
            return Err(bad("its codes do not fit its plan".into()));
        }
        Ok(cc)
    }
}

/// Item i's nibble of a level's norm codes (one 16-byte row per block of 32).
#[inline]
fn nib(scal: &[u8], i: usize) -> usize {
    let (blk, lane) = (i / BLK, i % BLK);
    let b = scal[blk * 16 + lane % 16];
    (if lane < 16 { b & 15 } else { b >> 4 }) as usize
}

#[cfg(test)]
mod tests {
    use super::*;
    use rand::{Rng, SeedableRng};
    use rand_distr::{Distribution, StandardNormal};

    /// Centres with a decaying spectrum about a mean, as int8 times a scale per centre (as a fit stores them).
    fn centres(k: usize, n: usize, seed: u64) -> Vec<f32> {
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(seed);
        let mean: Vec<f64> = (0..n).map(|_| StandardNormal.sample(&mut rng)).map(|x: f64| 0.05 * x).collect();
        let mut out = Vec::with_capacity(k * n);
        for _ in 0..k {
            let m: Vec<f64> = (0..n).map(|j| mean[j] + 0.3 / (1.0 + j as f64 / 6.0) * { let g: f64 = StandardNormal.sample(&mut rng); g }).collect();
            let s = m.iter().fold(0f64, |a, &x| a.max(x.abs())) / 127.0;
            out.extend(m.iter().map(|&x| ((x / s).round() * s) as f32));
        }
        out
    }

    /// The shipped tree tables, as a fit stores them.
    fn tables() -> DetTab {
        let p = crate::index::load_params(concat!(env!("CARGO_MANIFEST_DIR"), "/testdata/synth4k")).unwrap();
        DetTab::new(&p)
    }

    /// Every centre's exact q.m lies in its certified interval, for random and centre-like queries, at several sizes;
    /// and the estimate's error over the spread is about unit-sized.
    #[test]
    fn intervals_hold_and_the_spread_is_calibrated() {
        let dt = tables();
        for (k, n, bytes, pcap, seed) in [(300, 64, 16, 32, 1), (700, 128, 32, 64, 2), (100, 64, 8, 64, 3), (40, 64, 32, 128, 4)] {
            let cs = centres(k, n, seed);
            let sizes: Vec<usize> = (0..k).map(|c| 100 + c % 7).collect();
            let cc = CentreCode::build(&cs, &sizes, n, bytes, pcap, &dt).unwrap();
            assert!(cc.p <= n && cc.p % 4 == 0);
            let back = CentreCode::from_bytes(&cc.to_bytes(), &dt, k, n).unwrap();
            assert_eq!(back.to_bytes(), cc.to_bytes());
            let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(seed + 10);
            let (mut zs, mut cnt) = (0f64, 0usize);
            for qi in 0..40 {
                let q: Vec<f32> = if qi % 2 == 0 {
                    (0..n).map(|_| StandardNormal.sample(&mut rng)).map(|x: f64| x as f32).collect()
                } else {
                    let c = rng.gen_range(0..k);
                    (0..n).map(|j| cs[c * n + j] + 0.1 * { let g: f64 = StandardNormal.sample(&mut rng); g as f32 }).collect()
                };
                let pr = super::super::q::prep2_bare(&q).unit();
                let cq = back.query(&pr);
                let (mut lo, mut hi) = (Vec::new(), Vec::new());
                back.intervals(&cq, &mut lo, &mut hi);
                let mut up = Vec::new();
                back.upper(&cq, 0.0, &mut up);
                for c in 0..k {
                    let exact: f64 = (0..n).map(|j| pr.q64[j] * cs[c * n + j] as f64).sum();
                    assert!(lo[c] <= exact && exact <= hi[c], "k {k} n {n} query {qi} centre {c}: {exact} outside [{}, {}]", lo[c], hi[c]);
                    let mid = 0.5 * (lo[c] + hi[c]);
                    assert!((up[c] as f64 - mid).abs() <= 1e-4 * (1.0 + mid.abs()), "the f32 estimate {} against {mid}", up[c]);
                    let tau = cq.tau_u * back.nu(c, nib(&back.scal, c));
                    zs += ((exact - mid) / tau).powi(2);
                    cnt += 1;
                }
            }
            let rms = (zs / cnt as f64).sqrt();
            eprintln!("k {k} n {n} bytes {bytes} pcap {pcap}: p {}, {} escapes, error over spread rms {rms:.3}", back.p, back.esc.len());
            assert!(rms > 0.3 && rms < 3.0, "k {k} n {n}: error over spread has rms {rms}");
        }
    }
}
