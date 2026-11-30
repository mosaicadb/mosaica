//! Queries on the fast-scan index: exact integer basis products, per-group and per-cluster setup, the threshold query
//! (cluster cut, sorted range, then breadth-first levels over compacted survivors with re-packed blocks), the planner,
//! intervals and exact k-NN, and synthetic items for the scale test.
use super::kern::*;
use super::*;
use crate::kernel::Stats;
use crate::query::Cut;
use roaring::RoaringBitmap;
use crate::simd::*;
use std::sync::OnceLock;

pub const U: f64 = 1.0 / 16777216.0;

/// Phases of the time breakdown (Stats::cyc), counted only when PROF is set.
pub const P_ANCHOR: usize = 0;
pub const P_CUT: usize = 1;
pub const P_BASIS: usize = 2;
pub const P_ROT: usize = 3;
pub const P_CLSETUP: usize = 4;
pub const P_TABLES: usize = 5;
pub const P_REPACK: usize = 6;
pub const P_DECODE: usize = 7;
pub const P_BOUNDS: usize = 8;
pub const P_FULL: usize = 9;
pub const P_INIT: usize = 10;
pub const P_PLAN: usize = 11;
/// Enclosing totals, from which the breakdown derives the time between the phases above: all of run_cluster, all of
/// one cluster's work in run_planned, all of a query (set by the caller), and the merge of the clusters' outputs.
pub const P_RUNCL: usize = 13;
pub const P_CLUSTER: usize = 14;
pub const P_QUERY: usize = 15;
pub const P_MERGE: usize = 16;
/// Compaction of the survivors' state after each block and level (held-in-place holes or moved lanes).
pub const P_COMPACT: usize = 17;
/// Per (cluster, level) work outside the tables and blocks: the move to the randomised levels, the integer levels'
/// thresholds, the scalar steps.
pub const P_LVSETUP: usize = 18;
/// The group setup after the basis product: weights, norms and the per-level and per-block query vectors.
pub const P_GPOST: usize = 19;
/// Rotations done when a randomised level first reads them (get_rot, inside run_cluster); P_ROT holds those done at
/// setup (setup_groups).
pub const P_ROTLATE: usize = 24;
/// Counts kept in Stats::cyc after the phases: (cluster, level) tables built, their units, the survivors entering the
/// levels whose tables were built, and the tables built for at most 8 survivors.
pub const C_TABLES: usize = 20;
pub const C_UNITS: usize = 21;
pub const C_TSURV: usize = 22;
pub const C_TSMALL: usize = 23;
/// The adaptive approximate queries (`v2::adaptive`): the cycles of the clusters' spreads, of the order (keys, heap
/// and stop) and of the path choice (with the anchor search and the race's accounting); the spreads' directions
/// projected (rows of n), the clusters read directly and on the index path, the groups set up and the clusters
/// visited.
pub const P_SPREAD: usize = 12;
pub const P_ORDER: usize = 25;
pub const P_CHOICE: usize = 30;
pub const C_SPREADS: usize = 26;
pub const C_DIRECT: usize = 27;
pub const C_INDEX: usize = 28;
pub const C_GROUPS: usize = 29;
pub const C_VISITED: usize = 31;
// `Stats::cyc2`: the cheap opening's lines (`opts::CHEAP_OPEN`), timed with PROF on
/// cycles of the integer step (`CQ2::enable_int`), per cluster or (cheap opening) the group's on its first cluster
pub const Q_INTSTEP: usize = 0;
/// cycles of the group's quantised tables (`GQ2::clut`), built once per (query, group, level, kind of step)
pub const Q_GLUT: usize = 1;
/// how many of them were built
pub const Q_NGLUT: usize = 2;
/// cycles of the per-level work the cheap opening adds: the centre's remainders read into the survivors' state and
/// the integer thresholds made again at each deterministic level after the first
pub const Q_LVCONST: usize = 3;
// `Stats::cyc2` from 4: approximate k-NN's routing work that grows with the clusters (item 6; cycles with PROF on, the
// counts always)
/// cycles of the k-NN stream over the clusters (its keys, its refills and each re-key: `adaptive::TopStream`), inside
/// P_ORDER
pub const Q_STREAM: usize = 4;
/// keys computed by the stream (its build and every re-key)
pub const Q_NSTREAM: usize = 5;
/// centres scored (the clusters' int8 centres, and under a routing level its group centres too)
pub const Q_NCENTRES: usize = 6;
/// the one-price stop's sigmas (its m priced clusters and those its screen takes in), inside P_ORDER
pub const Q_SIGMA: usize = 7;
// `Stats::cyc2` from 8: the centres' own code (`ccode`; cycles with PROF on, the counts always)
/// cycles of approximate k-NN's centre code: the query's setup (basis product, tables) and the scan of every centre,
/// inside P_PLAN
pub const Q_CCODE: usize = 8;
/// centres the code scanned
pub const Q_NCCODE: usize = 9;
/// cycles of the exact scores of the clusters the code's stream reached (their count in Q_NCENTRES), inside P_ORDER
pub const Q_CEXACT: usize = 10;
pub static PROF: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
/// In verify mode, record (true - estimate) / half-width of the checked intervals of items in the answer (true score
/// at least the threshold) in Stats::errs.
pub static ERRS: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
/// Study only (VEXACT_DUMP): in verify mode, one record per (item, randomised level) checked, tagged with DUMP_TAG.
pub static DUMP: std::sync::Mutex<Option<std::io::BufWriter<std::fs::File>>> = std::sync::Mutex::new(None);
pub static DUMP_TAG: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);

/// Study only (tests): what `WIDTH_HOOK` sees of an index-path cluster as k-NN opens it: the cluster, its group's and
/// its own setup, the query's coefficients on its order directions, psi, the running k-th best t, and tau^2 per level.
#[cfg(test)]
pub struct WidthCall<'a> {
    pub ix: &'a Index2,
    pub pr: &'a Prep2,
    pub ci: usize,
    pub gq: &'a GQ2,
    pub cq: &'a CQ2,
    pub a: &'a [f32],
    pub psi: f64,
    pub t: f64,
    pub tau2: [f64; NDL_MAX],
}

/// Study only (tests): when set (and `WIDTH_HOOK_ON`), the factor on each deterministic level's upper half-width of
/// every index-path cluster k-NN opens at its level width, in place of `wrule::factor`'s.
#[cfg(test)]
pub type WidthHook = dyn Fn(&WidthCall) -> [f32; NDL_MAX] + Send + Sync;
#[cfg(test)]
pub static WIDTH_HOOK: std::sync::RwLock<Option<Box<WidthHook>>> = std::sync::RwLock::new(None);
#[cfg(test)]
pub static WIDTH_HOOK_ON: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
#[inline(always)]
pub fn tick() -> u64 {
    if PROF.load(std::sync::atomic::Ordering::Relaxed) { unsafe { core::arch::x86_64::_rdtsc() } } else { 0 }
}

pub struct GQ2 {
    // V_q^T q (in the units of the query's Prep2) to one rounding (qv_exact); when group_q2r splits the query, its
    // two products and their sum round, within about u (2 |q| + 2 sqrt n) of the exact value, far inside the
    // 1e-12 |qv| the bounds allow
    pub qv: Vec<f64>,
    pub qv32: Vec<f32>, // qv in f32 (the W2 forms' T, `w2_tau2`)
    pub qvd2: Vec<f32>,    // ndl x n: qv * D_l^2
    pub qdt2: Vec<f32>,    // J x n: qv * dt^2 on the coordinates of block j, else 0
    pub wq: Vec<f32>,      // qv*sig by coordinate (the deterministic levels' weights)
    pub cq: [f64; NDL_MAX],    // sum qv^2 D_l^2
    pub qvt_pos: Vec<f64>, // qv*dt in position order
    pub a2: [f64; J],
    pub l1det: f64,        // |wq| sums (weight rounding bound)
    pub rot: OnceLock<Rot2>, // the randomised levels' weights: set by setup_groups, else when first read (get_rot)
    pub cyc: (u64, u64),   // basis product, the rest of the group setup (rotations included when done per group)
    pub gtab: Vec<OnceLock<GTab>>,     // f32 tables of the weights per level, combined per cluster with the centre's
    /// The cheap opening (`opts::CHEAP_OPEN`): the group's integer step sigma^g (`enable_int`'s rule at alpha = 0), and
    /// per level the group's quantised tables (`combine_lut` at alpha = 0), in two slots: [0] on sigma^g (the integer
    /// deterministic levels), [1] on a step per part (the float path and the randomised levels). The cache is shared
    /// by every cluster and every mode of the query, so a table is kept by its kind of step (referee defect 6).
    pub sig_g: OnceLock<f32>,
    pub clut: Vec<[OnceLock<LevelLut>; 2]>,
}

/// A group's weights for every level: `wq` is GQ2::wq followed by R~_j (qv*dt) by position (2n, as the levels' fields
/// index them; R~_j the f32 copy of the rotation, `Rots32`), `l1j` the |.| sums of each block's rotated weights (before
/// their f32 cast), `ewr` each block's allowance for reading R~_j in place of R_j, per unit of kappa
/// (`Rots32::slot[j] * ||x_j||`, x_j = qv*dt on the block's positions).
pub struct Rot2 {
    pub wq: Vec<f32>,
    pub l1j: [f64; J],
    pub ewr: [f64; J],
}

pub struct Prep2 {
    pub q16: Vec<u16>,
    pub q32: Vec<f32>,
    pub q64: Vec<f64>,
    pub qn: f64,
    /// q16 2^24 in 13-bit halves for qv_exact. The high half wraps from |x| = 16 on, and qv_exact's i32 sums hold
    /// |x| < 2 only: group_q2r reads them only then and splits a larger query (the qv timing bench in run2.rs reads
    /// them as they are).
    pub qhi: Vec<i16>,
    pub qlo: Vec<i16>,
    /// The nearest anchor, found on first use: a plan that scans never reads the anchors.
    anc: OnceLock<Anc>,
    /// q.m of the clusters asked for on first use (`qms`), NaN for the rest.
    qm: OnceLock<Vec<f64>>,
    /// q.p of the anchors the anchor search ranked, in f32 (`anc_among`), NaN for the rest.
    anc32: OnceLock<Vec<f32>>,
    pub gq: Vec<OnceLock<GQ2>>,
    /// held while groups are rotated on first read (get_rot), so that each is rotated once
    rotating: std::sync::Mutex<()>,
    pub dial: Vec<f32>, // per level, factor on the item intervals' upper half-width (1: certified; below: approximate)
    /// q16 is 2^sh times the query the other fields describe, so this query's scores and thresholds are 2^-sh times
    /// the caller's (0 from prep2; `unit` scales the query).
    pub sh: i32,
    /// The scaled query (`unit`) of a query left unscaled, made on first use and kept with its group setups.
    unit_of: OnceLock<Option<Box<Prep2>>>,
    /// The runtime switches (`opts::get`), read once when the query is prepared (`prep2`).
    pub opts: u64,
}

/// 2^e, exactly (|e| < 1022).
fn pow2(e: i32) -> f64 {
    f64::from_bits(((1023 + e) as u64) << 52)
}

/// The anchor p with the largest q.p, beta = q.p exactly, and rho the norm of the rest of q (rounded up).
#[derive(Clone, Copy, Debug)]
pub struct Anc {
    pub a: usize,
    pub beta: f64,
    pub rho: f64,
}

impl Prep2 {
    /// A score or threshold of the caller's in this query's units, and back (exact: powers of two).
    pub fn to_w(&self, v: f64) -> f64 {
        v * pow2(-self.sh)
    }
    pub fn from_w(&self, v: f64) -> f64 {
        v * pow2(self.sh)
    }
    /// A caller's threshold in this query's units. Scores on stored vectors are multiples of 2^-48 (`exact_dot`), so t
    /// is first raised to that grid, which keeps the answer and keeps a t below it from scaling to 0.
    pub fn thr_w(&self, ix: &Index2, t: f64) -> f64 {
        let t = if matches!(ix.full, Full2::Real { .. }) { (t * pow2(48)).ceil() * pow2(-48) } else { t };
        self.to_w(t)
    }
    /// The query scaled by a power of two to a norm in [2^-1/2, 2^1/2], the scale the bounds' absolute margins are
    /// sized for; itself when it is there. Its answers at to_w(t) are the caller's at t, exactly.
    pub fn unit(self) -> Prep2 {
        self.scaled().unwrap_or(self)
    }
    fn scaled(&self) -> Option<Prep2> {
        let k = self.qn.log2().round() as i32;
        if k == 0 {
            return None;
        }
        let s = pow2(-k);
        let q32: Vec<f32> = self.q32.iter().map(|&x| (x as f64 * s) as f32).collect();
        let q64 = q32.iter().map(|&x| x as f64).collect();
        let gq = (0..self.gq.len()).map(|_| OnceLock::new()).collect();
        let (q16, qhi, qlo, dial) = (self.q16.clone(), self.qhi.clone(), self.qlo.clone(), self.dial.clone());
        Some(Prep2 { q16, q32, q64, qn: self.qn * s, qhi, qlo, anc: OnceLock::new(), qm: OnceLock::new(), anc32: OnceLock::new(), gq, rotating: Default::default(), dial, sh: self.sh + k, unit_of: OnceLock::new(), opts: self.opts })
    }
    /// The exact scores and intervals of `out`, found for this query, in the caller's units.
    pub fn back(&self, out: &mut ThrOut2) {
        let s = pow2(self.sh);
        out.exact.iter_mut().for_each(|x| x.1 *= s);
        out.iv.iter_mut().for_each(|x| (x.1, x.2) = (x.1 * s as f32, x.2 * s as f32));
    }

    /// The nearest anchor (searched over every anchor on the first call).
    pub fn anc(&self, ix: &Index2) -> Anc {
        self.anc_among(ix, None)
    }
    /// The nearest anchor; on the first call with `among` (clusters, when anchor a is cluster a's centre: anc_centres), the
    /// nearest of those clusters' anchors. Any anchor gives sound bounds, and a query over a few clusters needs the
    /// one nearest to them. The search ranks the anchors by q.p in f32 (kept: `anc_scores`) and takes q.p in f64 of
    /// each within the ranking's error of the best, so the anchor is the one with the largest f64 q.p (the first of
    /// equals).
    pub fn anc_among(&self, ix: &Index2, among: Option<&[usize]>) -> Anc {
        *self.anc.get_or_init(|| {
            let n = ix.n();
            if ix.nanch == 0 {
                // no support table (BuildOptions::no_table, or the norm sort): beta = 0 and rho >= |q|, so the table's
                // terms vanish (`table_of`) and bound (ii) is bound (i)
                let _ = self.anc32.set(Vec::new());
                return anc_of(self.qn, n, 0, 0.0);
            }
            // among the clusters given, the anchors that are their centres (`Index2::cl_anc`: every centre, or the
            // default subset); all anchors when none of them is one, or with no clusters given
            let among_anc: Vec<usize> = among.map_or(Vec::new(), |c| c.iter().filter_map(|&ci| ix.cl_anc.get(ci).copied().filter(|&a| a != u32::MAX).map(|a| a as usize)).collect());
            let all: Vec<usize>;
            let cand: &[usize] = if !among_anc.is_empty() {
                &among_anc
            } else {
                all = (0..ix.nanch).collect();
                &all
            };
            let mut s32 = vec![f32::NAN; ix.nanch];
            for &a in cand {
                s32[a] = unsafe { dot32(&self.q32, &ix.anchors32[a * n..(a + 1) * n]) } as f32;
            }
            // the ranking's error bound on each score: the f32 product of the rounded anchor (64 u for the sum, 2^-24
            // for the rounding, relative to |q| |p| = |q|), and its rounding to f32
            let err = 71.0 * U * self.qn + 1e-300;
            let top = cand.iter().map(|&a| s32[a] as f64).fold(f64::NEG_INFINITY, f64::max);
            let (mut best, mut ba) = (f64::NEG_INFINITY, 0);
            for &a in cand {
                if s32[a] as f64 >= top - 2.0 * err {
                    let b = unsafe { dot64v(&self.q64, &ix.anchors[a * n..(a + 1) * n]) };
                    if b > best {
                        best = b;
                        ba = a;
                    }
                }
            }
            let _ = self.anc32.set(s32);
            anc_of(self.qn, n, ba, best)
        })
    }

    /// q.p in f32 of the anchors the anchor search ranked (NaN for the rest), once it has run.
    pub fn anc_scores(&self) -> Option<&[f32]> {
        self.anc32.get().map(|v| v.as_slice())
    }

    /// q.m of every cluster of `among` (every cluster when None), computed on the first call (in parallel; NaN for the
    /// clusters left out); later calls return the same, whatever they ask for, so `qm` falls back for the rest.
    pub fn qms(&self, ix: &Index2, among: Option<&[usize]>) -> &[f64] {
        self.qm.get_or_init(|| {
            let mut v = vec![f64::NAN; ix.k()];
            match among {
                None => v.par_iter_mut().enumerate().for_each(|(ci, x)| *x = ix.qm(&self.q64, ci)),
                Some(c) => {
                    let got: Vec<f64> = c.par_iter().map(|&ci| ix.qm(&self.q64, ci)).collect();
                    for (&ci, x) in c.iter().zip(got) {
                        v[ci] = x;
                    }
                }
            }
            v
        })
    }

    /// q.m of cluster ci (from `qms` when it holds it).
    #[inline]
    pub fn qm(&self, ix: &Index2, ci: usize) -> f64 {
        match self.qm.get().map(|v| v[ci]) {
            Some(x) if !x.is_nan() => x,
            _ => ix.qm(&self.q64, ci),
        }
    }
}

/// u = 2^-53, the unit roundoff of f64.
const U64: f64 = f64::EPSILON / 2.0;

/// sqrt(d) rounded up, where d is a difference of squares computed in f64 and `slack` bounds its rounding error.
fn root_up(d: f64, slack: f64) -> f64 {
    (d.max(0.0) + slack).sqrt() * (1.0 + 1e-12)
}

/// rho >= |q - beta p| for the computed beta = q . p and qn = |q| over n dimensions: qn^2 - beta^2 carries
/// (n + 2) u qn^2 from qn^2, 2 n u qn^2 from beta's error, 4 u qn^2 from beta^2, the difference and the slack's
/// addition, and beta^2 (|p|^2 - 1) <= (2e-12 + (n + 2) u) beta^2 for an anchor whose norm is 1 within 1e-12.
fn anc_of(qn: f64, n: usize, a: usize, beta: f64) -> Anc {
    Anc { a, beta, rho: root_up(qn * qn - beta * beta, (4 * n + 16) as f64 * U64 * qn * qn + 2e-12 * beta * beta) }
}

/// Integers as the 13-bit halves qv_exact takes (high: v >> 13, low: v mod 2^13).
fn halves(fx: impl Iterator<Item = i64>) -> (Vec<i16>, Vec<i16>) {
    fx.map(|v| ((v >> 13) as i16, (v & 8191) as i16)).unzip()
}

fn round_f16(q: &[f32]) -> (Vec<u16>, Vec<f32>, f64) {
    let q16: Vec<u16> = q.iter().map(|&x| f32_to_f16(x)).collect();
    let q32: Vec<f32> = q16.iter().map(|&h| f16_to_f32(h)).collect();
    let qn = q32.iter().map(|&x| x as f64 * x as f64).sum::<f64>().sqrt();
    (q16, q32, qn)
}

fn query_norm_ok(qn: f64) -> Result<(), String> {
    if qn > 0.0 && qn.is_finite() {
        return Ok(());
    }
    Err(format!("the query has norm {qn} once rounded to f16; give a nonzero vector of finite values within f16's range (|x| <= 65504; scale it, which changes no ranking)"))
}

/// Why the index cannot answer query q, if it cannot: it is zero or not finite once rounded to f16.
pub fn query_ok(q: &[f32]) -> Result<(), String> {
    query_norm_ok(round_f16(q).2)
}

/// The query rounded to f16, as f16 and as f32, and its norm. Refuses a query `query_ok` refuses.
pub fn query_f16(q: &[f32]) -> (Vec<u16>, Vec<f32>, f64) {
    let r = round_f16(q);
    if let Err(e) = query_norm_ok(r.2) {
        panic!("{e}");
    }
    r
}

pub fn prep2(ix: &Index2, q: &[f32]) -> Prep2 {
    let (q16, q32, qn) = query_f16(q);
    let q64: Vec<f64> = q32.iter().map(|&x| x as f64).collect();
    let (qhi, qlo) = halves(q16.iter().map(|&h| f16_fixed(h)));
    Prep2 { q16, q32, q64, qn, qhi, qlo, anc: OnceLock::new(), qm: OnceLock::new(), anc32: OnceLock::new(), gq: (0..ix.groups.len()).map(|_| OnceLock::new()).collect(), rotating: Default::default(), dial: vec![1.0; ix.meta.nl()], sh: 0, unit_of: OnceLock::new(), opts: super::opts::get() }
}

/// A query prepared for no index: no groups to set up and no levels (the centre code's tests, `ccode`).
#[cfg(test)]
pub fn prep2_bare(q: &[f32]) -> Prep2 {
    let (q16, q32, qn) = query_f16(q);
    let q64: Vec<f64> = q32.iter().map(|&x| x as f64).collect();
    let (qhi, qlo) = halves(q16.iter().map(|&h| f16_fixed(h)));
    Prep2 { q16, q32, q64, qn, qhi, qlo, anc: OnceLock::new(), qm: OnceLock::new(), anc32: OnceLock::new(), gq: Vec::new(), rotating: Default::default(), dial: Vec::new(), sh: 0, unit_of: OnceLock::new(), opts: super::opts::get() }
}

/// V_q^T q exactly: int8 basis x (q * 2^24 split into 13-bit halves), i32 sums (VNNI), then one rounding to f64.
/// Four basis vectors at a time share the query loads; the basis about 6 KB ahead is prefetched meanwhile
/// (setup::qv_exact_vt).
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vnni"))]
pub unsafe fn qv_exact(v8t: &[i8], vsc: &[f64], n: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    super::setup::qv_exact_vt(v8t, vsc, n, qhi, qlo, out)
}

/// `qv_exact` over the first m rows of the basis (m a multiple of 4).
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vnni"))]
pub unsafe fn qv_exact_m(v8t: &[i8], vsc: &[f64], n: usize, m: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    super::setup::qv_exact_vtm(v8t, vsc, n, m, qhi, qlo, out)
}

/// f64 dot product, two 8-lane accumulators.
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl")]
pub unsafe fn dot64v(a: &[f64], b: &[f64]) -> f64 {
    let n = a.len().min(b.len());
    let (mut s0, mut s1) = (_mm512_setzero_pd(), _mm512_setzero_pd());
    let mut i = 0;
    while i + 16 <= n {
        s0 = _mm512_fmadd_pd(_mm512_loadu_pd(a.as_ptr().add(i)), _mm512_loadu_pd(b.as_ptr().add(i)), s0);
        s1 = _mm512_fmadd_pd(_mm512_loadu_pd(a.as_ptr().add(i + 8)), _mm512_loadu_pd(b.as_ptr().add(i + 8)), s1);
        i += 16;
    }
    let mut r = _mm512_reduce_add_pd(_mm512_add_pd(s0, s1));
    while i < n {
        r += a[i] * b[i];
        i += 1;
    }
    r
}

/// f64 lanes per vector: 8 on AVX-512, 4 on AVX2.
#[cfg(target_feature = "avx512f")]
pub const ROT_W: usize = 8;
#[cfg(not(target_feature = "avx512f"))]
pub const ROT_W: usize = 4;
/// The products' register tile on a batch of groups (`setup_groups`): ROT_BV vectors of rows (rows widened to f64 once
/// for the batch) times ROT_BG groups. AVX-512: 16 rows x 8 groups, 16 sums, 2 row vectors and a broadcast in 19 of the
/// 32 registers. AVX2: 8 rows x 6 groups, 12 sums, 2 row vectors and a broadcast in 15 of the 16. Each row chunk serves
/// ROT_BG groups and each group's entry ROT_BV * ROT_W rows.
pub const ROT_BV: usize = 2;
#[cfg(target_feature = "avx512f")]
pub const ROT_BG: usize = 8;
#[cfg(not(target_feature = "avx512f"))]
pub const ROT_BG: usize = 6;

/// The f64 vector `rot_panel` sums in (ROT_W lanes) and the operations it takes.
#[cfg(target_feature = "avx512f")]
mod rotv {
    use crate::simd::*;
    pub type V = __m512d;
    #[inline(always)] pub unsafe fn zero() -> V { _mm512_setzero_pd() }
    #[inline(always)] pub unsafe fn splat(x: f64) -> V { _mm512_set1_pd(x) }
    #[inline(always)] pub unsafe fn fmadd(a: V, b: V, c: V) -> V { _mm512_fmadd_pd(a, b, c) }
    #[inline(always)] pub unsafe fn load(p: *const f64) -> V { _mm512_loadu_pd(p) }
    #[inline(always)] pub unsafe fn widen(p: *const f32) -> V { _mm512_cvtps_pd(_mm256_loadu_ps(p)) }
    #[inline(always)] pub unsafe fn store(p: *mut f64, v: V) { _mm512_storeu_pd(p, v) }
}
#[cfg(not(target_feature = "avx512f"))]
mod rotv {
    use crate::simd::*;
    pub type V = __m256d;
    #[inline(always)] pub unsafe fn zero() -> V { _mm256_setzero_pd() }
    #[inline(always)] pub unsafe fn splat(x: f64) -> V { _mm256_set1_pd(x) }
    #[inline(always)] pub unsafe fn fmadd(a: V, b: V, c: V) -> V { _mm256_fmadd_pd(a, b, c) }
    #[inline(always)] pub unsafe fn load(p: *const f64) -> V { _mm256_loadu_pd(p) }
    #[inline(always)] pub unsafe fn widen(p: *const f32) -> V { _mm256_cvtps_pd(_mm_loadu_ps(p)) }
    #[inline(always)] pub unsafe fn store(p: *mut f64, v: V) { _mm256_storeu_pd(p, v) }
}

/// The entries of a panel `rot_panel` reads: f32 (the rotation's copy, widened as read and streamed from memory, so
/// requested `PF_AHEAD` bytes ahead) or f64 (rows widened beforehand, read from L1).
trait PanelEntry: Copy {
    const STREAM: bool;
    /// ROT_W entries from p, as f64
    unsafe fn lanes(p: *const Self) -> rotv::V;
}
impl PanelEntry for f32 {
    const STREAM: bool = true;
    #[inline(always)] unsafe fn lanes(p: *const f32) -> rotv::V { rotv::widen(p) }
}
impl PanelEntry for f64 {
    const STREAM: bool = false;
    #[inline(always)] unsafe fn lanes(p: *const f64) -> rotv::V { rotv::load(p) }
}

/// One panel's products, y[(v * ROT_W + l) * m + g] = (row v * ROT_W + l of the panel) . xs[g] for V vectors of rows
/// and G groups: the panel's columns c (f32, widened as read; or f64, widened beforehand: the same values), column k's
/// V vectors at c + k * stride, and each sum the f64 products added one column after the other, k = 0 to n - 1, from
/// 0, by fused multiply-adds (each lane's own chain). Every output is that chain whatever V, G and the entries (and on
/// AVX2 and AVX-512 alike, and as `rot_scalar` gives it), so a group's rotated weights do not depend on the groups
/// rotated with it nor on the path (`get_rot` alone, `setup_groups` in batches). Within gamma_n sum |r_k x_k| of the
/// exact value, as any order of f64 sums of n products (`Rots32`).
#[cfg_attr(target_feature = "avx512f", target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl"))]
#[cfg_attr(not(target_feature = "avx512f"), target_feature(enable = "avx2,fma"))]
unsafe fn rot_panel<E: PanelEntry, const V: usize, const G: usize>(c: *const E, stride: usize, xs: [*const f64; G], n: usize, y: *mut f64, m: usize) {
    let mut s = [[rotv::zero(); G]; V];
    let mut rv = [rotv::zero(); V];
    for k in 0..n {
        if E::STREAM {
            // the panel PF_AHEAD bytes ahead (its columns are contiguous: stride entries each)
            prefetch_lines((c.wrapping_add(k * stride) as *const u8).wrapping_add(PF_AHEAD), 128);
        }
        for v in 0..V {
            rv[v] = E::lanes(c.add(k * stride + v * ROT_W));
        }
        for g in 0..G {
            let xb = rotv::splat(*xs[g].add(k));
            for v in 0..V {
                s[v][g] = rotv::fmadd(rv[v], xb, s[v][g]);
            }
        }
    }
    let mut t = [0f64; ROT_W];
    for v in 0..V {
        for g in 0..G {
            rotv::store(t.as_mut_ptr(), s[v][g]);
            for (l, &x) in t.iter().enumerate() {
                *y.add((v * ROT_W + l) * m + g) = x;
            }
        }
    }
}

/// One row's product as `rot_panel` computes each lane: column after column from 0, by fused multiply-adds (`mul_add`
/// is one rounding, as the vector form's).
#[inline]
fn rot_scalar(c: &[f32], stride: usize, n: usize, x: &[f64]) -> f64 {
    let mut t = 0f64;
    for k in 0..n {
        t = (c[k * stride] as f64).mul_add(x[k], t);
    }
    t
}

/// `rot_panel` for v vectors of f32 rows (one group, v from 1 to ROT_PANEL / ROT_W: 4 with AVX-512, 8 with AVX2;
/// outputs m apart).
unsafe fn panel_one(v: usize, c: *const f32, stride: usize, x: *const f64, n: usize, y: *mut f64, m: usize) {
    macro_rules! go {
        ($($v:literal)*) => {
            match v {
                $($v => rot_panel::<f32, $v, 1>(c, stride, [x], n, y, m),)*
                _ => unreachable!("{v} vectors of rows for one group"),
            }
        };
    }
    // the arms below are every width a panel can have
    const _: () = assert!(ROT_PANEL / ROT_W == if cfg!(target_feature = "avx512f") { 4 } else { 8 });
    #[cfg(target_feature = "avx512f")]
    go!(1 2 3 4);
    #[cfg(not(target_feature = "avx512f"))]
    go!(1 2 3 4 5 6 7 8);
}

/// `rot_panel` for v (1 or ROT_BV) vectors of widened rows and ROT_BG groups.
unsafe fn panel_wide(v: usize, c: *const f64, stride: usize, xs: &[&[f64]], n: usize, y: *mut f64, m: usize) {
    debug_assert!(xs.len() == ROT_BG);
    let xp: [*const f64; ROT_BG] = std::array::from_fn(|i| xs[i].as_ptr());
    match v {
        1 => rot_panel::<f64, 1, ROT_BG>(c, stride, xp, n, y, m),
        ROT_BV => rot_panel::<f64, ROT_BV, ROT_BG>(c, stride, xp, n, y, m),
        _ => unreachable!("{v} vectors of widened rows"),
    }
}

/// V_q^T q exactly: int8 basis x (q * 2^24 split into 13-bit halves), i32 sums (vpmaddwd), then one rounding to f64.
/// Four basis vectors at a time share the query loads; the basis about 6 KB ahead is prefetched meanwhile
/// (setup::qv_exact_t; AVX2, and AVX-512 without VNNI).
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vnni")))]
pub unsafe fn qv_exact(v8t: &[i8], vsc: &[f64], n: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    super::setup::qv_exact_t(v8t, vsc, n, qhi, qlo, out)
}

/// `qv_exact` over the first m rows of the basis (m a multiple of 4).
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vnni")))]
pub unsafe fn qv_exact_m(v8t: &[i8], vsc: &[f64], n: usize, m: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    super::setup::qv_exact_tm(v8t, vsc, n, m, qhi, qlo, out)
}

#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
unsafe fn hsum_pd(v: __m256d) -> f64 {
    let x = _mm_add_pd(_mm256_castpd256_pd128(v), _mm256_extractf128_pd::<1>(v));
    _mm_cvtsd_f64(_mm_add_sd(x, _mm_unpackhi_pd(x, x)))
}

/// f64 dot product, four 4-lane accumulators.
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma")]
pub unsafe fn dot64v(a: &[f64], b: &[f64]) -> f64 {
    let n = a.len().min(b.len());
    let mut s = [_mm256_setzero_pd(); 4];
    let mut i = 0;
    while i + 16 <= n {
        for k in 0..4 {
            s[k] = _mm256_fmadd_pd(_mm256_loadu_pd(a.as_ptr().add(i + 4 * k)), _mm256_loadu_pd(b.as_ptr().add(i + 4 * k)), s[k]);
        }
        i += 16;
    }
    let mut r = hsum_pd(_mm256_add_pd(_mm256_add_pd(s[0], s[1]), _mm256_add_pd(s[2], s[3])));
    while i < n {
        r += a[i] * b[i];
        i += 1;
    }
    r
}

/// f32 dot product (eight 8-lane accumulators); |result - exact| <= 64 u sum |a_i b_i| for n <= 4096.
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma")]
pub unsafe fn dot32(a: &[f32], b: &[f32]) -> f64 {
    let n = a.len();
    let mut acc = [_mm256_setzero_ps(); 8];
    let mut i = 0;
    while i + 64 <= n {
        for k in 0..8 {
            acc[k] = _mm256_fmadd_ps(_mm256_loadu_ps(a.as_ptr().add(i + 8 * k)), _mm256_loadu_ps(b.as_ptr().add(i + 8 * k)), acc[k]);
        }
        i += 64;
    }
    while i + 16 <= n {
        acc[0] = _mm256_fmadd_ps(_mm256_loadu_ps(a.as_ptr().add(i)), _mm256_loadu_ps(b.as_ptr().add(i)), acc[0]);
        acc[1] = _mm256_fmadd_ps(_mm256_loadu_ps(a.as_ptr().add(i + 8)), _mm256_loadu_ps(b.as_ptr().add(i + 8)), acc[1]);
        i += 16;
    }
    let mut t = [_mm256_setzero_ps(); 4];
    for k in 0..4 {
        t[k] = _mm256_add_ps(acc[k], acc[k + 4]);
    }
    let a8 = _mm256_add_ps(_mm256_add_ps(t[0], t[1]), _mm256_add_ps(t[2], t[3]));
    let mut r = hsum_pd(_mm256_add_pd(_mm256_cvtps_pd(_mm256_castps256_ps128(a8)), _mm256_cvtps_pd(_mm256_extractf128_ps::<1>(a8))));
    while i < n {
        r += a[i] as f64 * b[i] as f64;
        i += 1;
    }
    r
}

/// The group setup after the basis product qv, for L deterministic levels, in two passes:
/// - by coordinate: the weights wq = qv sig, their |.| sum l1det (in coordinate order), qv in f32, and per level
///   qvd2 = qv D_l^2 with cq[l] = sum qv^2 D_l^2 in four partial sums (lane c mod 4, joined as (0 + 1) + (2 + 3));
/// - by position: qvt_pos = qv dt, each block's a2 = sum qvt_pos^2 (in position order; the blocks' sums advance side by
///   side) and qdt2 = qv dt^2 on the block's coordinates.
///
/// Every sum keeps its terms and their order (and its starting zero: `Iterator::sum`'s -0.0 where the per-quantity
/// passes summed with it), so each value is the one those passes gave, bit for bit; only independent sums share a loop
/// (checked against them, `post_lib`, by `run2::tests::gsetup_candidates_give_the_librarys_values`).
fn group_post<const L: usize>(ix: &Index2, gp: &GroupPlan2, qv: Vec<f64>) -> GQ2 {
    let n = ix.n();
    debug_assert_eq!(L, ix.meta.ndl());
    let mut wq = vec![0f32; n];
    let mut qv32 = vec![0f32; n];
    let mut qvd2 = vec![0f32; L * n];
    let d: [&[f32]; L] = core::array::from_fn(|l| &gp.d[l][..n]);
    let (sig, qvs) = (&gp.sig[..n], &qv[..n]);
    let mut acc = [[0f64; 4]; L];
    let mut l1det = -0.0f64;
    for c4 in (0..n).step_by(4) {
        for k in 0..4 {
            let c = c4 + k;
            let x = qvs[c];
            let w = (x * sig[c] as f64) as f32;
            wq[c] = w;
            l1det += w.abs() as f64;
            qv32[c] = x as f32;
            for l in 0..L {
                let d2 = (d[l][c] as f64) * (d[l][c] as f64);
                acc[l][k] += x * x * d2;
                qvd2[l * n + c] = (x * d2) as f32;
            }
        }
    }
    let mut cq = [0f64; NDL_MAX];
    for l in 0..L {
        cq[l] = (acc[l][0] + acc[l][1]) + (acc[l][2] + acc[l][3]);
    }
    let mut qvt_pos = vec![0f64; n];
    let mut qdt2 = vec![0f32; J * n];
    let mut a2 = [-0.0f64; J];
    let len: [usize; J] = core::array::from_fn(|j| gp.boff[j + 1] - gp.boff[j]);
    let lmax = len.iter().copied().max().unwrap_or(0);
    for t in 0..lmax {
        for j in 0..J {
            if t < len[j] {
                let pp = gp.boff[j] + t;
                let c = gp.ridx[pp] as usize;
                let x = qvs[c] * gp.dt[c] as f64;
                qvt_pos[pp] = x;
                a2[j] += x * x;
                qdt2[j * n + c] = (qvs[c] * (gp.dt[c] as f64).powi(2)) as f32;
            }
        }
    }
    GQ2 { qv, qv32, qvd2, qdt2, wq, cq, qvt_pos, a2, l1det, rot: OnceLock::new(), cyc: (0, 0), gtab: (0..ix.meta.nl()).map(|_| OnceLock::new()).collect(), sig_g: OnceLock::new(), clut: (0..ix.meta.nl()).map(|_| Default::default()).collect() }
}

/// Every cache line of `v` prefetched.
#[inline(always)]
fn prefetch_all<T>(v: &[T]) {
    prefetch_lines(v.as_ptr() as *const u8, std::mem::size_of_val(v));
}

/// What a group's setup reads besides the basis, requested before the basis product so that it arrives while the
/// basis streams: the basis's scales, the post-processing's per-coordinate arrays (sig, D_l, dt, ridx) and the
/// deterministic levels' plans, whose group tables follow at the group's first cluster (`CQ2::enable_int`). In a query
/// these are as cold as the basis; read after it, each missed line waited in turn.
fn prefetch_group(ix: &Index2, gp: &GroupPlan2) {
    let ndl = ix.meta.ndl();
    prefetch_all(&gp.vsc);
    prefetch_all(&gp.sig);
    for d in &gp.d[..ndl] {
        prefetch_all(d);
    }
    prefetch_all(&gp.dt);
    prefetch_all(&gp.ridx);
    for lp in &gp.levels[..ndl] {
        for part in &lp.parts {
            prefetch_all(&part.fields);
            prefetch_all(&part.ufields);
        }
    }
}

/// The query's products with the first m rows of an int8 basis (`v8t`, scales `vsc`), each exact to one rounding, in
/// the units of the query's other fields (q16 scaled by 2^-sh): a group's V_q^T q (`group_q2r`, m = n) or the
/// centres' code's (`ccode`, m of its coded directions). qv_exact's i32 sums hold the integers v = q16 2^24 below 2^25
/// in magnitude; a larger query is taken as a + b 2^-24 with a = v >> 24 and b = v mod 2^24, each part's product
/// rounded once.
pub fn basis_product(v8t: &[i8], vsc: &[f64], n: usize, m: usize, pr: &Prep2) -> Vec<f64> {
    let mut qv = vec![0f64; m];
    if pr.q16.iter().all(|&h| f16_fixed(h).abs() < 1 << 25) {
        unsafe { qv_exact_m(v8t, vsc, n, m, &pr.qhi, &pr.qlo, &mut qv) };
    } else {
        let fx: Vec<i64> = pr.q16.iter().map(|&h| f16_fixed(h)).collect();
        let mut hi = vec![0f64; m];
        let (ah, al) = halves(fx.iter().map(|v| v >> 24));
        let (bh, bl) = halves(fx.iter().map(|v| v & ((1 << 24) - 1)));
        unsafe {
            qv_exact_m(v8t, vsc, n, m, &ah, &al, &mut hi);
            qv_exact_m(v8t, vsc, n, m, &bh, &bl, &mut qv);
        }
        qv.iter_mut().zip(&hi).for_each(|(v, h)| *v += h * 16777216.0);
    }
    if pr.sh != 0 {
        qv.iter_mut().for_each(|v| *v *= pow2(-pr.sh));
    }
    qv
}

/// The group setup; with rot = false the rotated weights are left for a batched product (setup_groups) or for when
/// they are first read (get_rot).
pub fn group_q2r(ix: &Index2, g: usize, pr: &Prep2, rot: bool) -> GQ2 {
    let n = ix.n();
    let gp = &ix.groups[g];
    let t0 = tick();
    prefetch_group(ix, gp);
    let qv = basis_product(&gp.v8t, &gp.vsc, n, n, pr);
    let t1 = tick();
    // an index has 1 to NDL_MAX deterministic levels (`prepare`)
    let gq = match ix.meta.ndl() {
        1 => group_post::<1>(ix, gp, qv),
        2 => group_post::<2>(ix, gp, qv),
        3 => group_post::<3>(ix, gp, qv),
        4 => group_post::<4>(ix, gp, qv),
        5 => group_post::<5>(ix, gp, qv),
        6 => group_post::<6>(ix, gp, qv),
        7 => group_post::<7>(ix, gp, qv),
        8 => group_post::<8>(ix, gp, qv),
        9 => group_post::<9>(ix, gp, qv),
        10 => group_post::<10>(ix, gp, qv),
        l => panic!("{l} deterministic levels, not 1 to NDL_MAX = {NDL_MAX}"),
    };
    if rot {
        let _ = gq.rot.set(rotate(ix, &[&gq]).pop().unwrap());
    }
    let t3 = tick();
    GQ2 { cyc: (t1 - t0, t3 - t1), ..gq }
}

/// Block j's rotated weights of m groups, y[a * m + i] = R~_j row a . x_i (`rot_rows`), x_i group i's qv dt on the
/// block's positions (`GQ2::qvt_pos`).
pub fn rot_block(ix: &Index2, j: usize, gqs: &[&GQ2]) -> Vec<f64> {
    // the blocks are the index's, the same in every group
    let (b0, nbj) = (ix.groups[0].boff[j], ix.groups[0].nb[j]);
    let xs: Vec<&[f64]> = gqs.iter().map(|gq| &gq.qvt_pos[b0..b0 + nbj]).collect();
    rot_rows(&ix.rots32.p[j], nbj, &xs)
}

/// y[a * m + i] = row a of the nbj x nbj f32 matrix packed in p (`Rots32::p`) . xs[i], each in f64 sums of the widened
/// entries (`rot_panel`), the matrix read once: panel after panel of ROT_PANEL rows, each column by column. One group:
/// each panel's rows as vectors, widened as read. Several: the panel's rows ROT_BV vectors at a time widened once into
/// a small f64 buffer, which every ROT_BG groups then read (the panel stays in L1 or L2 meanwhile). A group's values do
/// not depend on the groups rotated with it, nor on whether k-NN (`get_rot`, one group) or a threshold query
/// (`setup_groups`, a batch) rotates it.
pub fn rot_rows(p: &[f32], nbj: usize, xs: &[&[f64]]) -> Vec<f64> {
    let m = xs.len();
    assert!(p.len() == nbj * nbj && xs.iter().all(|x| x.len() == nbj));
    let mut y = vec![0f64; nbj * m];
    let mut wb = if m >= ROT_BG { vec![0f64; ROT_BV * ROT_W * nbj] } else { Vec::new() };
    for a0 in (0..nbj).step_by(ROT_PANEL) {
        let w = ROT_PANEL.min(nbj - a0);
        // the panel: column k's w entries at c[k * w..]
        let c = &p[a0 * nbj..(a0 + w) * nbj];
        // the groups of whole tiles through the widened rows, the others each alone through the f32 panel (from L1 or
        // L2: the panel was just read)
        let full = m / ROT_BG * ROT_BG;
        let v = w / ROT_W;
        if v > 0 {
            for i in full..m {
                unsafe { panel_one(v, c.as_ptr(), w, xs[i].as_ptr(), nbj, y.as_mut_ptr().add(a0 * m + i), m) };
            }
        }
        let mut r = 0;
        if full > 0 {
            while r + ROT_W <= w {
                let v = if r + ROT_BV * ROT_W <= w { ROT_BV } else { 1 };
                let pw = v * ROT_W;
                for k in 0..nbj {
                    for (d, &s) in wb[k * pw..(k + 1) * pw].iter_mut().zip(&c[k * w + r..k * w + r + pw]) {
                        *d = s as f64;
                    }
                }
                for c0 in (0..full).step_by(ROT_BG) {
                    unsafe { panel_wide(v, wb.as_ptr(), pw, &xs[c0..c0 + ROT_BG], nbj, y.as_mut_ptr().add((a0 + r) * m + c0), m) };
                }
                r += pw;
            }
        } else {
            r = v * ROT_W;
        }
        // rows short of a vector, one at a time
        for a in a0 + r..a0 + w {
            for i in 0..m {
                y[a * m + i] = rot_scalar(&c[a - a0..], w, nbj, xs[i]);
            }
        }
    }
    y
}

/// The groups' rotated weights (`rot_block`, block by block).
pub fn rotate(ix: &Index2, gqs: &[&GQ2]) -> Vec<Rot2> {
    let ys: Vec<Vec<f64>> = (0..J).map(|j| rot_block(ix, j, gqs)).collect();
    (0..gqs.len()).map(|i| rot2(ix, gqs[i], &ys, gqs.len(), i)).collect()
}

/// Group i's Rot2 from the rotated weights of m groups, block j's in ys[j][a * m + i].
fn rot2(ix: &Index2, gq: &GQ2, ys: &[Vec<f64>], m: usize, i: usize) -> Rot2 {
    let n = ix.n();
    let gp0 = &ix.groups[0];
    let mut wq = Vec::with_capacity(2 * n);
    wq.extend_from_slice(&gq.wq[..n]);
    wq.resize(2 * n, 0.0);
    // ||x_j|| from a2 (its f64 sum of squares, rounded up)
    let ewr = std::array::from_fn(|j| ix.rots32.slot[j] * gq.a2[j].sqrt() * (1.0 + 1e-6));
    let mut r = Rot2 { wq, l1j: [0.0; J], ewr };
    for j in 0..J {
        for a in 0..gp0.nb[j] {
            let v = ys[j][a * m + i];
            r.wq[n + gp0.boff[j] + a] = v as f32;
            r.l1j[j] += v.abs();
        }
    }
    r
}

/// Set up several groups at once: exact basis products in parallel, then each randomised block's rotation of all the
/// groups' query weights, the blocks in parallel (`rot_block`: each block's matrix read and widened once for the
/// batch).
pub fn setup_groups(ix: &Index2, pr: &Prep2, gs: &[usize], st: &mut Stats) {
    setup_groups_r(ix, pr, gs, st, true)
}

/// `setup_groups`, rotating the groups only when `rotate` (a plan that reads no randomised level needs no rotation).
pub fn setup_groups_r(ix: &Index2, pr: &Prep2, gs: &[usize], st: &mut Stats, rotate: bool) {
    let gs: Vec<usize> = gs.iter().copied().filter(|&g| pr.gq[g].get().is_none()).collect();
    if gs.is_empty() {
        return;
    }
    let gqs: Vec<GQ2> = gs.par_iter().map(|&g| group_q2r(ix, g, pr, false)).collect();
    for gq in &gqs {
        st.cyc[P_BASIS] += gq.cyc.0;
        st.cyc[P_GPOST] += gq.cyc.1;
    }
    let t0 = tick();
    let m = gs.len();
    if rotate {
        let refs: Vec<&GQ2> = gqs.iter().collect();
        let ys: Vec<Vec<f64>> = (0..J).into_par_iter().map(|j| rot_block(ix, j, &refs)).collect();
        for (i, gq) in gqs.iter().enumerate() {
            let _ = gq.rot.set(rot2(ix, gq, &ys, m, i));
        }
    }
    st.cyc[P_ROT] += tick() - t0;
    st.groups += m as u64;
    for (g, gq) in gs.into_iter().zip(gqs) {
        let _ = pr.gq[g].set(gq);
    }
}

/// Tests only: get_gq2 rotates a group as it sets it up (and a cluster opened then takes ewj and w whole), as before
/// rotations waited for their first read; read on every thread.
#[cfg(test)]
pub static ROTATE_AT_SETUP: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

/// Group g's setup without its rotations (get_rot).
pub fn get_gq2<'a>(ix: &Index2, pr: &'a Prep2, g: usize, st: &mut Stats) -> &'a GQ2 {
    pr.gq[g].get_or_init(|| {
        st.groups += 1;
        #[cfg(test)]
        let gq = group_q2r(ix, g, pr, ROTATE_AT_SETUP.load(std::sync::atomic::Ordering::Relaxed));
        #[cfg(not(test))]
        let gq = group_q2r(ix, g, pr, false);
        st.cyc[P_BASIS] += gq.cyc.0;
        st.cyc[P_GPOST] += gq.cyc.1;
        gq
    })
}

/// gq's weights for every level (gq one of pr's groups), rotated on its first read (`rotate`); one thread rotates it
/// while any other that reads it waits. Each group is rotated alone, so that a group's rotations cost what approximate
/// k-NN's choice prices them at (`adaptive::Measured::rot_us`).
pub fn get_rot<'a>(ix: &Index2, pr: &Prep2, gq: &'a GQ2, st: &mut Stats) -> &'a Rot2 {
    if let Some(r) = gq.rot.get() {
        return r;
    }
    let _claim = pr.rotating.lock().unwrap_or_else(|e| e.into_inner());
    if gq.rot.get().is_none() {
        let t0 = tick();
        assert!(pr.gq.iter().filter_map(|x| x.get()).any(|x| std::ptr::eq(x, gq)), "get_rot reads a group of the query's, already set up");
        let _ = gq.rot.set(rotate(ix, &[gq]).pop().unwrap());
        st.cyc[P_ROTLATE] += tick() - t0;
    }
    gq.rot.get().unwrap()
}

/// Per query, per opened cluster.
pub struct CQ2 {
    pub qm: f32,
    pub alr: f32,
    pub dwa: [f32; NDL_MAX],
    pub nd: [f32; J],
    pub fixed: f32,
    pub ewdet: f32, // weight-rounding bound, det (times s)
    pub ewj: [f32; J], // per block (times kappa), from the first randomised level on (enter_rand)
    pub w: Vec<f32>, // the deterministic levels' weights; the randomised levels' follow from the first of them on
    pub rand: bool,  // ewj and w's randomised weights are in (enter_rand)
    pub luts: Vec<Option<LevelLut>>,
    pub gtab: bool,   // tables combined from the group's and the centre's
    pub repack: f32,  // compact by the index's per-level occupancy thresholds times this (0: at 0.6)
    pub tol: f64,     // threshold queries take an item in once its lower bound reaches t - tol (0: exact)
    pub ddec: u32,    // threshold queries decide at deterministic level l only when bit l is set (the plan's, else the index's Meta2::ddec)
    pub int: Option<IntDet>,
    /// per deterministic level, the factor on the item intervals' upper half-width: the query's (`Prep2::dial`), or
    /// the cluster's level width (`set_width`)
    pub ddial: [f32; NDL_MAX],
    /// which randomised levels Thr mode reads
    pub rand_levels: RandLevels,
    /// The cheap opening (`opts::CHEAP_OPEN`, `v2::cheap`): the levels read the group's tables (`GQ2::clut`) and the
    /// rows' constants, with |alpha| eps_varpi (`ewv`) added to every interval and threshold.
    pub cheap: bool,
    pub ewv: f64,
}

/// The randomised levels a threshold read of a cluster (`Mode2::Thr`) reads: every one (the default); none, the rows
/// the deterministic levels leave going to `RunOut::pend` (approximate k-NN's lean reader, `KnnReader::lean`); or every
/// one when the gate says they pay on the rows the deterministic levels leave, decided once those are read
/// (`RandGate::enters`; the decision in `RunOut::gated`), else none (`KnnReader::gated`).
#[derive(Clone, Copy, Debug)]
pub enum RandLevels {
    All,
    Never,
    Gated(RandGate),
}

/// What reading the randomised levels costs a cluster of approximate k-NN against scoring the rows its deterministic
/// levels leave from their stored vectors, each a measured cost (`adaptive::Measured`) in microseconds: a stored
/// vector scored at a cluster's visible share (`row_us`, `Measured::direct`'s per-row cost) and, where the reads are
/// priced, read from the device (`io_us`); the randomised levels' fixed cost per cluster (`rcl_us`: their tables and
/// inputs) and their cost per row entering them, the stored vectors of the rows they keep included (`rrow_us`); and what
/// the group's rotations still cost (`rot_us`, 0 once rotated).
#[derive(Clone, Copy, Debug)]
pub struct RandGate {
    pub row_us: [f64; 4],
    pub io_us: f64,
    pub rcl_us: f64,
    pub rrow_us: f64,
    pub rot_us: f64,
}

impl RandGate {
    /// What reading the randomised levels saves on `live` rows past the deterministic levels of a cluster of `rows`
    /// rows, before the rotations: their stored vectors against the randomised levels' rows and tables.
    pub fn saving(&self, live: usize, rows: usize) -> f64 {
        let v = crate::v2::adaptive::Measured::row_at_share(&self.row_us, live, rows) + self.io_us;
        live as f64 * (v - self.rrow_us) - self.rcl_us
    }

    /// Whether the randomised levels are read on `live` rows of a cluster of `rows` rows: when they save more than the
    /// rotations still cost.
    pub fn enters(&self, live: usize, rows: usize) -> bool {
        live > 0 && self.saving(live, rows) > self.rot_us
    }

    /// Whether they can save anything on any rows: when a stored vector at some visible share costs more than a row
    /// through the randomised levels. When not, the reader is plain lean (no decision to make).
    pub fn can_pay(&self) -> bool {
        self.row_us.iter().any(|&v| v + self.io_us > self.rrow_us)
    }
}

/// The integer deterministic levels of one (query, cluster): the common table step, and per level the margins and
/// the sums through that level of the units' minima (B) and of the tables' error bounds (e).
pub struct IntDet {
    pub sigma: f32,
    pub rt: Vec<Option<RTab>>,
    pub b: [f64; NDL_MAX],
    pub e: [f64; NDL_MAX],
    pub q: [f64; NDL_MAX], // bound on the largest Theta through each level
    /// with combined tables: every deterministic unit's smallest and largest combined value (`det_ext`, level by
    /// level, then 8 entries of scratch), from which the levels' tables are made (`combine_lut_ext`)
    pub ext: Option<DetExt>,
}

/// The extremes of the deterministic levels' combined units, in unit order (and 8 more entries of scratch).
pub struct DetExt {
    pub lo: [f32; DET_UNITS_MAX + 8],
    pub hi: [f32; DET_UNITS_MAX + 8],
}

impl CQ2 {
    /// The deterministic levels read at the level width for `psi` (`wrule::factor`): `tau2` cluster ci's predicted
    /// spread squared per level (`w2_tau2`), `zeta` the running k-th best's height in the cluster, (t - mu) / sigma, and
    /// `sigma` its spread along the query.
    pub fn set_width(&mut self, ix: &Index2, ci: usize, psi: f64, tau2: &[f64], zeta: f64, sigma: f64) {
        let ndl = ix.meta.ndl();
        let wf = ix.wforms.as_ref().expect("the level width reads the index's W2 forms");
        for (l, &t2) in tau2.iter().enumerate().take(ndl) {
            self.ddial[l] = super::wrule::factor(psi, t2, zeta, sigma, self.dwa[l] as f64, wf.u(ndl, ci, l));
        }
    }

    /// What the randomised levels read beyond the deterministic ones, brought in once: the rotated weights of the
    /// cluster's group gq (`get_rot`), their rounding bounds ewj and, where w is kept, its randomised weights.
    pub fn enter_rand<'a>(&mut self, ix: &Index2, ci: usize, gq: &'a GQ2, pr: &Prep2, st: &mut Stats) -> &'a Rot2 {
        let rot = get_rot(ix, pr, gq, st);
        if !self.rand {
            self.fill_rand(ix, ci, rot);
        }
        rot
    }

    fn fill_rand(&mut self, ix: &Index2, ci: usize, rot: &Rot2) {
        let c = &ix.cl[ci];
        let a = self.alr as f64;
        for j in 0..J {
            // the f32 casts of the rotated weights and of the centre's, and reading R~_j for R_j (`Rots32`)
            self.ewj[j] = (4.0 * U * (rot.l1j[j] + a.abs() * c.l1m[1 + j] as f64) + rot.ewr[j] + 1e-30) as f32;
        }
        if !self.w.is_empty() {
            let al = self.alr;
            self.w.extend(rot.wq[ix.n()..].iter().zip(c.wmr.iter()).map(|(&q, &m)| q - al * m));
        }
        self.rand = true;
    }

    /// Decide the deterministic levels of threshold queries on the integer path.
    /// With combined tables (set `gtab` first), the common step comes from the units' range bounds: the group's sum
    /// and largest plus |alpha| times the centre's.
    /// With the cheap opening, the step is the group's, sigma^g, found on the group's first cluster (Proposition C2:
    /// `det_ext` at alpha = 0 reads no value of the centre's tables it is given).
    pub fn enable_int(&mut self, ix: &Index2, ci: usize, gq: &GQ2) {
        let gp = &ix.groups[ix.cl[ci].g];
        // the levels the integer kernel decides (`Meta2::nint`); later deterministic levels take the float path
        let ndl = ix.meta.nint();
        assert!(ndl > 0, "no deterministic level ends within the integer kernel's {} bytes", DET_UNITS_MAX / 2);
        let (sigma, ext) = if self.cheap {
            let sg = *gq.sig_g.get_or_init(|| {
                static NONE: GTab = GTab { t: Vec::new(), tmin: Vec::new(), tmax: Vec::new(), err: Vec::new() };
                let mut ts: [&GTab; NDL_MAX] = [&NONE; NDL_MAX];
                for (l, t) in ts.iter_mut().enumerate().take(ndl) {
                    *t = gq.gtab[l].get_or_init(|| unsafe { group_tab(&gq.wq, &gp.levels[l], &ix.etab) });
                }
                unsafe { group_sigma(&ts[..ndl], &ix.ctab[ci][..ndl], &gp.levels[..ndl]) }
            });
            (sg, None)
        } else if self.gtab {
            let units = det_units(&gp.levels[..ndl]);
            static NONE: GTab = GTab { t: Vec::new(), tmin: Vec::new(), tmax: Vec::new(), err: Vec::new() };
            let mut ts: [&GTab; NDL_MAX] = [&NONE; NDL_MAX];
            for (l, t) in ts.iter_mut().enumerate().take(ndl) {
                *t = gq.gtab[l].get_or_init(|| unsafe { group_tab(&gq.wq, &gp.levels[l], &ix.etab) });
            }
            // the units' extremes, kept for the levels' tables (`combine_lut_ext`), and their ranges' sum and largest
            let mut x = DetExt { lo: [0.0; DET_UNITS_MAX + 8], hi: [0.0; DET_UNITS_MAX + 8] };
            let (s, m) = unsafe { det_ext(&ts[..ndl], &ix.ctab[ci][..ndl], &gp.levels[..ndl], self.alr, &mut x.lo, &mut x.hi) };
            let budget = (256 * IHMAX - 3 * units as i64) as f64;
            (((s * (1.0 + 1.0 / 512.0) / budget).max(m * (1.0 + 1.0 / 512.0) / 65533.0) as f32).max(1e-30), Some(x))
        } else {
            (int_sigma(&self.w, &gp.levels[..ndl], &ix.etab), None)
        };
        self.int = Some(IntDet { sigma, rt: vec![None; ndl], b: [0.0; NDL_MAX], e: [0.0; NDL_MAX], q: [0.0; NDL_MAX], ext });
    }
}

/// f32 dot product (four 16-lane accumulators); |result - exact| <= 64 u sum |a_i b_i| for n <= 4096.
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl")]
pub unsafe fn dot32(a: &[f32], b: &[f32]) -> f64 {
    let n = a.len();
    let mut acc = [_mm512_setzero_ps(); 4];
    let mut i = 0;
    while i + 64 <= n {
        for k in 0..4 {
            acc[k] = _mm512_fmadd_ps(_mm512_loadu_ps(a.as_ptr().add(i + 16 * k)), _mm512_loadu_ps(b.as_ptr().add(i + 16 * k)), acc[k]);
        }
        i += 64;
    }
    while i + 16 <= n {
        acc[0] = _mm512_fmadd_ps(_mm512_loadu_ps(a.as_ptr().add(i)), _mm512_loadu_ps(b.as_ptr().add(i)), acc[0]);
        i += 16;
    }
    let a4 = _mm512_add_ps(_mm512_add_ps(acc[0], acc[1]), _mm512_add_ps(acc[2], acc[3]));
    let lo = _mm512_cvtps_pd(_mm512_castps512_ps256(a4));
    let hi = _mm512_cvtps_pd(_mm256_castpd_ps(_mm512_extractf64x4_pd(_mm512_castps_pd(a4), 1)));
    let mut r = _mm512_reduce_add_pd(_mm512_add_pd(lo, hi));
    while i < n {
        r += a[i] as f64 * b[i] as f64;
        i += 1;
    }
    r
}

pub fn cluster_q2(ix: &Index2, ci: usize, gq: &GQ2, pr: &Prep2, qm: f64) -> CQ2 {
    cluster_q2w(ix, ci, gq, pr, qm, true)
}

/// As cluster_q2; without `want_w` the combined weights w are left empty (tables combined from the group's and the
/// centre's, `gtab`, never read them).
pub fn cluster_q2w(ix: &Index2, ci: usize, gq: &GQ2, pr: &Prep2, qm: f64, want_w: bool) -> CQ2 {
    let c = &ix.cl[ci];
    let n = ix.n();
    let gp = &ix.groups[c.g];
    // f32 products of f32-rounded factors: each sum is within (n/64 + 8) u sqrt(sum a^2 sum b^2) of the exact one
    let e = ((n / 64 + 8) as f64).max(70.0) * U;
    let mut ab = [0f64; J];
    for j in 0..J {
        ab[j] = unsafe { dot32(&c.mv32, &gq.qdt2[j * n..(j + 1) * n]) };
    }
    let alr = (ab.iter().sum::<f64>() / c.btot) as f32;
    let a = alr as f64;
    let ndl = ix.meta.ndl();
    let mut dwa = [0f32; NDL_MAX];
    for l in 0..ndl {
        let aqm = unsafe { dot32(&c.mv32, &gq.qvd2[l * n..(l + 1) * n]) };
        let dw2 = gq.cq[l] - 2.0 * a * aqm + a * a * c.bm[l] + 2.0 * a.abs() * e * (c.bm[l] * gq.cq[l]).sqrt();
        dwa[l] = ((dw2.max(0.0) + 1e-12 * gq.cq[l]).sqrt() * (1.0 + 1e-7)) as f32;
    }
    let mut nd = [0f32; J];
    for j in 0..J {
        let v = gq.a2[j] - 2.0 * a * ab[j] + a * a * c.b2[j] + 2.0 * a.abs() * e * (gq.a2[j] * c.b2[j]).sqrt();
        nd[j] = ((v.max(0.0) + 1e-12 * gq.a2[j]).sqrt() * (1.0 + 1e-7)) as f32;
    }
    let al = alr;
    let mut w = Vec::with_capacity(if want_w { 2 * n } else { 0 });
    if want_w {
        w.extend(gq.wq.iter().zip(c.mv32.iter()).zip(&gp.sig).map(|((&q, &m), &sg)| q - al * (m * sg)));
    }
    // |v_c| < DECODED_MAX = 3.5 for a deterministic coordinate (asserted by DetTab::new)
    let ewdet = (12.0 * U * (gq.l1det + a.abs() * c.l1m[0] as f64) + 1e-30) as f32;
    let fixed = a.abs() * c.mn * c.da() + gp.e_inv * (pr.qn + a.abs() * c.mn) * c.rmax + 4e-6;
    // ewj is NaN until the randomised levels' inputs are in, so that an interval read before them is no interval
    let mut cq = CQ2 { qm: qm as f32, alr, dwa, nd, fixed: fixed as f32, ewdet, ewj: [f32::NAN; J], w, rand: false, luts: (0..ix.meta.nl()).map(|_| None).collect(), gtab: false, repack: 0.0, tol: 0.0, ddec: ix.meta.ddec, int: None, ddial: std::array::from_fn(|l| pr.dial.get(l).copied().unwrap_or(1.0)), rand_levels: RandLevels::All, cheap: false, ewv: 0.0 };
    if let Some(rot) = gq.rot.get() {
        cq.fill_rand(ix, ci, rot);
    }
    cq
}

// ---------------- cut and range (as the tree index) ----------------

fn sup_set(p: f64, r: f64, rr: f64, t: f64) -> Option<(f64, f64)> {
    let qn = (p * p + r * r).sqrt();
    if qn == 0.0 {
        return if t <= 0.0 { Some((-rr, rr)) } else { None };
    }
    let tau = t / (qn * rr);
    if tau > 1.0 {
        return None;
    }
    if tau <= -1.0 {
        return Some((-rr, rr));
    }
    let phi = r.atan2(p);
    let psi = tau.acos();
    let lo = (phi - psi).max(0.0);
    let hi = (phi + psi).min(std::f64::consts::PI);
    if lo > hi {
        return None;
    }
    Some((rr * hi.cos(), rr * lo.cos()))
}
fn inf_set(p: f64, r: f64, rr: f64, t: f64) -> Option<(f64, f64)> {
    let qn = (p * p + r * r).sqrt();
    if qn == 0.0 {
        return if 0.0 < t { Some((-rr, rr)) } else { None };
    }
    let tau = t / (qn * rr);
    if tau > 1.0 {
        return Some((-rr, rr));
    }
    if tau <= -1.0 {
        return None;
    }
    let phi = r.atan2(p);
    let psi = tau.acos();
    let lo = (psi - phi).max(0.0);
    let hi = (2.0 * std::f64::consts::PI - psi - phi).min(std::f64::consts::PI);
    if lo >= hi {
        return None;
    }
    Some((rr * hi.cos(), rr * lo.cos()))
}
fn isect(a: Option<(f64, f64)>, b: Option<(f64, f64)>) -> Option<(f64, f64)> {
    match (a, b) {
        (Some(x), Some(y)) => {
            let lo = x.0.max(y.0);
            let hi = x.1.min(y.1);
            if lo <= hi { Some((lo, hi)) } else { None }
        }
        _ => None,
    }
}

/// The norm-sort bound of one cluster: q.x = q.m + alpha m.r + (qv - alpha mv).z + (q - alpha m).eps with |eps| <=
/// e_inv |r|, so for alpha in {qv.mv / |mv|^2, q.m / |m|^2, 0}, with b = m.r in [bmin, bmax] and nu >= |z|:
/// q.m + alpha b - D nu - E <= q.x <= q.m + alpha b + D nu + E, D >= |qv - alpha mv|, E >= e_inv (|q| + |alpha| |m|) rmax.
/// Both ends are monotone in nu, so the items decided in or out form a prefix of the cluster in sort order.
pub struct NuCut {
    pub qm: f64,
    pub al: [(f64, f64, f64); 3], // (alpha, D, E)
    pub bmin: f64,
    pub bmax: f64,
    pub numax: f64,
}
impl NuCut {
    pub fn new(ix: &Index2, ci: usize, pr: &Prep2, gq: &GQ2, qm: f64) -> NuCut {
        let c = &ix.cl[ci];
        let gp = &ix.groups[c.g];
        let qq: f64 = gq.qv.iter().map(|x| x * x).sum();
        let qmv: f64 = gq.qv.iter().zip(c.mv32.iter()).map(|(a, &b)| a * b as f64).sum();
        let mm: f64 = c.mv32.iter().map(|&x| x as f64 * x as f64).sum();
        let al = [qmv / mm.max(1e-300), qm / (c.mn * c.mn), 0.0].map(|a: f64| {
            // mv32 is mv rounded to f32: |mv - mv32| <= 2^-24 |mv| per coordinate
            let d = (qq - 2.0 * a * qmv + a * a * mm).max(0.0).sqrt() * (1.0 + 1e-12) + 1e-12 * qq.sqrt() + a.abs() * c.mvn * 2f64.powi(-22);
            let e = gp.e_inv * (pr.qn + a.abs() * c.mn) * c.rmax + 1e-9;
            (a, d, e)
        });
        NuCut { qm, al, bmin: c.bmin, bmax: c.bmax, numax: c.numax }
    }
    /// (lower, upper) bound of q.x for an item with |z| <= nu.
    pub fn bounds(&self, nu: f64) -> (f64, f64) {
        let (mut lo, mut hi) = (f64::NEG_INFINITY, f64::INFINITY);
        for &(a, d, e) in &self.al {
            let (b0, b1) = (a * self.bmin, a * self.bmax);
            hi = hi.min(self.qm + b0.max(b1) + d * nu + e);
            lo = lo.max(self.qm + b0.min(b1) - d * nu - e);
        }
        (lo, hi)
    }
    /// The norms below which items are decided out (upper < t) and at or below which they are decided in (lower >= t).
    pub fn cutoffs(&self, t: f64) -> (f64, f64) {
        let (mut co, mut cin) = (f64::NEG_INFINITY, f64::NEG_INFINITY);
        for &(a, d, e) in &self.al {
            let (b0, b1) = (a * self.bmin, a * self.bmax);
            co = co.max((t - self.qm - b0.max(b1) - e) / d.max(1e-300));
            cin = cin.max((self.qm + b0.min(b1) - e - t) / d.max(1e-300));
        }
        (co, cin)
    }
    #[inline]
    pub fn nu_of(&self, code: u16) -> f64 {
        self.numax * code as f64 / 65535.0
    }
}

/// The norm-sort cut and range of a cluster, as sorted_range2 returns them: rows [r0, u0) and [u1, r1) out, [u0, d0)
/// and [d1, u1) in, [d0, d1) undecided.
pub fn nu_range(ix: &Index2, ci: usize, nc: &NuCut, t: f64) -> (usize, usize, usize, usize) {
    let c = &ix.cl[ci];
    let key = &ix.nukey[c.r0..c.r1];
    let (co, cin) = nc.cutoffs(t);
    // a margin for the f64 evaluation of the cutoffs
    let kout = key.partition_point(|&k| nc.nu_of(k) < co - 1e-9 * (1.0 + co.abs()));
    if kout > 0 {
        return (c.r0 + kout, c.r1, c.r0 + kout, c.r1);
    }
    let kin = key.partition_point(|&k| nc.nu_of(k) <= cin - 1e-9 * (1.0 + cin.abs()));
    (c.r0, c.r1, c.r0 + kin, c.r1)
}

/// The support table's (hi, lo) for anchor a and cluster ci; (0, 0) for an index with no table, whose anchor has beta
/// = 0 (`Prep2::anc_among`), so that the table's terms vanish and its bounds are the centre's.
#[inline]
pub(super) fn table_of(ix: &Index2, a: usize, ci: usize) -> (f64, f64) {
    if ix.nanch == 0 {
        return (0.0, 0.0);
    }
    let k = ix.k();
    (ix.hi[a * k + ci] as f64, ix.lo[a * k + ci] as f64)
}

/// The largest of the centre's upper bound (Lemma 1.7.2 (i)) over cluster ci's stored keys, widened by its key error:
/// an upper bound on q.x over the cluster from q.m alone.
pub(super) fn centre_cap(ix: &Index2, pr: &Prep2, ci: usize) -> f64 {
    let c = &ix.cl[ci];
    let n = ix.n();
    let rr = ix.x2.sqrt();
    let cm = pr.qm(ix, ci) / c.mn;
    let s1 = root_up(pr.qn * pr.qn - cm * cm, (4 * n + 16) as f64 * U64 * pr.qn * pr.qn);
    let (lo, hi) = ((ix.ahat[c.r0] as f64 / 32767.0 - c.da()).max(-rr), (ix.ahat[c.r1 - 1] as f64 / 32767.0 + c.da()).min(rr));
    let qn = (cm * cm + s1 * s1).sqrt().max(1e-300);
    let a = (cm * rr / qn).clamp(lo, hi);
    cm * a + s1 * (rr * rr - a * a).max(0.0).sqrt() + 1e-9
}

pub fn cut_params2(ix: &Index2, ci: usize, pr: &Prep2, qm: f64) -> Cut {
    let n = ix.n();
    let c = &ix.cl[ci];
    let k = ix.k();
    let cm = qm / c.mn;
    // qn^2 carries (n + 2) u qn^2 and cm = q.m / |m| is within (1.5 n + 2) u qn of q . mhat, so cm^2 within
    // (3 n + 4) u qn^2 of its square; 4 u qn^2 more for cm^2, the difference and the slack's addition
    let s1 = root_up(pr.qn * pr.qn - cm * cm, (4 * n + 16) as f64 * U64 * pr.qn * pr.qn);
    // with the timing arm TABLE_NO_RANGE, the anchor of an index with no table: beta = 0, so bound (ii) is bound (i)
    let Anc { a, beta: b, rho } = if pr.opts & super::opts::TABLE_NO_RANGE != 0 { anc_of(pr.qn, n, 0, 0.0) } else { pr.anc(ix) };
    let (hi, lo) = if b == 0.0 { (0.0, 0.0) } else { table_of(ix, a, ci) };
    let (bh, bl) = if b >= 0.0 { (b * hi, b * lo) } else { (b * lo, b * hi) };
    let pm = if ix.nanch == 0 || b == 0.0 { 0.0 } else if ix.apm.is_empty() { dot64(&ix.anchors[a * n..(a + 1) * n], &c.mhat) } else { ix.apm[a * k + ci] };
    let rm = cm - b * pm;
    // rm is within (2.5 n + 4) u qn of q_perp . mhat (cm's error, n u |beta| from pm, three roundings), so the exact
    // rm^2 is at least rm^2 - 2 |rm| (3 n + 8) u qn; 6 u (rho^2 + rm^2) covers rounding the squares and the sums
    let rp = root_up(rho * rho - rm * rm, 2.0 * rm.abs() * (3 * n + 8) as f64 * U64 * pr.qn + 6.0 * U64 * (rho * rho + rm * rm));
    Cut { cm, s1, bh, bl, rm, rp, da: c.da() }
}

pub fn sorted_range2(ix: &Index2, ci: usize, cu: &Cut, t: f64) -> (usize, usize, usize, usize) {
    let c = &ix.cl[ci];
    let rr = ix.x2.sqrt();
    let eps = 1e-9 + cu.da;
    let uset = isect(sup_set(cu.cm, cu.s1, rr, t - 1e-9), sup_set(cu.rm, cu.rp, rr, t - cu.bh - 1e-9));
    let lset = isect(inf_set(cu.cm, cu.s1, rr, t + 1e-9), inf_set(cu.rm, cu.rp, rr, t - cu.bl + 1e-9));
    let ah = &ix.ahat[c.r0..c.r1];
    let rows = |iv: (f64, f64)| -> (usize, usize) {
        let (lo, hi) = (iv.0 - eps, iv.1 + eps);
        let a = ah.partition_point(|&x| (x as f64 / 32767.0) < lo);
        let b = ah.partition_point(|&x| (x as f64 / 32767.0) <= hi);
        (c.r0 + a, c.r0 + b.max(a))
    };
    match uset {
        None => (c.r0, c.r0, c.r0, c.r0),
        Some(u) => {
            let (u0, u1) = rows(u);
            match lset {
                None => (u0, u1, u0, u0),
                Some(l) => {
                    let (l0, l1) = rows(l);
                    let d0 = l0.max(u0);
                    let d1 = l1.min(u1);
                    if d0 >= d1 { (u0, u1, u0, u0) } else { (u0, u1, d0, d1) }
                }
            }
        }
    }
}

pub fn key_interval2(ix: &Index2, cu: &Cut, row: usize) -> (f64, f64) {
    let rr = ix.x2.sqrt();
    let a = ix.ahat[row] as f64 / 32767.0;
    let (lo, hi) = ((a - cu.da).max(-rr), (a + cu.da).min(rr));
    let f = |p: f64, r: f64, off: f64, sgn: f64| -> f64 {
        let qn = (p * p + r * r).sqrt().max(1e-300);
        let astar = sgn * p * rr / qn;
        let aa = astar.clamp(lo, hi);
        off + p * aa + sgn * r * (rr * rr - aa * aa).max(0.0).sqrt()
    };
    let ub = f(cu.cm, cu.s1, 0.0, 1.0).min(f(cu.rm, cu.rp, cu.bh, 1.0)) + 1e-9;
    let lb = f(cu.cm, cu.s1, 0.0, -1.0).max(f(cu.rm, cu.rp, cu.bl, -1.0)) - 1e-9;
    (lb, ub)
}

// ---------------- visibility ----------------

pub struct Vis2 {
    pub bits: Vec<u64>,
    pub cl_cnt: Vec<u32>,
    pub rows: Vec<u32>, // the visible rows, ascending
}
/// The visible rows of cluster ci (every row without a visible set).
pub fn visible_in(ix: &Index2, vis: Option<&Vis2>, ci: usize) -> usize {
    vis.map_or(ix.cl[ci].r1 - ix.cl[ci].r0, |v| v.cl_cnt[ci] as usize)
}

/// Whether `ix`'s own rows are on file with their reads priced (`disk::ReadPolicy::priced`): not a compacted copy in
/// memory, nor a parent's rows reached through vrow.
pub fn reads_priced(ix: &Index2) -> bool {
    ix.own_rows().is_some_and(|r| r.priced())
}

impl Vis2 {
    pub fn new(ix: &Index2, bm: &RoaringBitmap) -> Vis2 {
        let mut bits = vec![0u64; (ix.nrows + 64) / 64 + 1];
        for e in bm.iter() {
            let r = ix.row_of_ent(e);
            bits[r / 64] |= 1 << (r % 64);
        }
        let cl_cnt = ix.cl.iter().map(|c| count_bits(&bits, c.r0, c.r1) as u32).collect();
        let mut rows: Vec<u32> = bm.iter().map(|e| ix.row_of_ent(e) as u32).collect();
        rows.sort_unstable();
        Vis2 { bits, cl_cnt, rows }
    }
    #[inline]
    pub fn has(&self, r: usize) -> bool {
        self.bits[r / 64] >> (r % 64) & 1 == 1
    }
    /// The visible rows of [a, b), ascending, from the sorted list.
    #[inline]
    pub fn rows_in(&self, a: usize, b: usize) -> &[u32] {
        let i = self.rows.partition_point(|&r| (r as usize) < a);
        &self.rows[i..i + self.rows[i..].partition_point(|&r| (r as usize) < b)]
    }
    /// Calls `f` with every visible row of [a, b), ascending, a word of the bit set at a time: the cost follows the
    /// visible rows and the words, not every row of the range.
    #[inline]
    pub fn each(&self, a: usize, b: usize, mut f: impl FnMut(usize)) {
        if a >= b {
            return;
        }
        let (wa, wb) = (a / 64, (b - 1) / 64);
        for w in wa..=wb {
            let mut x = self.bits[w];
            if w == wa {
                x &= !0u64 << (a % 64);
            }
            if w == wb {
                x &= !0u64 >> (63 - (b - 1) % 64);
            }
            while x != 0 {
                f(w * 64 + x.trailing_zeros() as usize);
                x &= x - 1;
            }
        }
    }
}
fn count_bits(bits: &[u64], a: usize, b: usize) -> usize {
    if a >= b {
        return 0;
    }
    let (wa, wb) = (a / 64, (b - 1) / 64);
    let lo = !0u64 << (a % 64);
    let hi = !0u64 >> (63 - (b - 1) % 64);
    if wa == wb {
        return (bits[wa] & lo & hi).count_ones() as usize;
    }
    let mut n = (bits[wa] & lo).count_ones() as usize + (bits[wb] & hi).count_ones() as usize;
    for w in wa + 1..wb {
        n += bits[w].count_ones() as usize;
    }
    n
}

// ---------------- exact full-vector decisions ----------------

pub fn full_err2(ix: &Index2, pr: &Prep2) -> f64 {
    full_err_qn(ix, pr.qn)
}
/// Bound on |f32 product - exact product| of a stored vector and a query of norm qn (the dimensions past the last
/// multiple of 16 are added one at a time).
pub fn full_err_qn(ix: &Index2, qn: f64) -> f64 {
    ((ix.n() / 16 + 6 + ix.n() % 16) as f64) * U * qn * ix.x2.sqrt() * 1.01 + 1e-12
}
pub fn exact_value2(ix: &Index2, pr: &Prep2, row: usize) -> f64 {
    match &ix.full {
        Full2::Real { .. } => pr.to_w(exact_to_f64(exact_dot(&pr.q16, ix.full_row_f16(row)))),
        Full2::Synth(s) => s.exact_score(ix, pr, row),
    }
}
/// Exact decision s(q, x) >= t from the full vector (f32 dot, exact integer product near the threshold).
pub fn exact_ge2(ix: &Index2, pr: &Prep2, row: usize, t: f64, st: &mut Stats) -> bool {
    st.full_reads += 1;
    match &ix.full {
        Full2::Real { .. } => {
            let s = unsafe { crate::kernel::dot_f16(&pr.q32, ix.full_row_f16(row)) } as f64;
            let e = full_err2(ix, pr);
            if s >= t + e {
                true
            } else if s < t - e {
                false
            } else {
                st.exact_fallbacks += 1;
                exact_ge(exact_dot(&pr.q16, ix.full_row_f16(row)), pr.from_w(t))
            }
        }
        Full2::Synth(s) => s.exact_score(ix, pr, row) >= t,
    }
}

// ---------------- the level loop ----------------

#[derive(Clone, Copy, PartialEq)]
pub enum Mode2 {
    Thr,
    Interval(usize),
    /// decide at every level up to this one but keep every candidate (timing of the decision kernel)
    Sweep(usize),
}

/// Survivor state, compacted after every level (structure of arrays, padded to whole blocks).
#[derive(Default)]
pub struct State {
    pub idx: Vec<u32>,
    pub s: Vec<f32>,
    pub mr: Vec<f32>,
    pub adet: Vec<f32>,
    /// From the first randomised level on, in place of s, mr and adet: the estimate's constant part
    /// qm + alr mr + s adet, and the half-width's (fixed + s (edet + ewdet) + 16 u (|qm + alr mr| + |s adet|)).
    pub c0: Vec<f32>,
    pub h0: Vec<f32>,
    pub aj: [Vec<f32>; J],
    pub yh: [Vec<f32>; J],
    pub kap: [Vec<f32>; J],
    /// The block's variance term at its latest rise: (|y| tan (1 + 1e-6) nd)^2 / (nb - 1).
    pub var: [Vec<f32>; J],
    pub truth: Vec<f64>,
    pub ist: Vec<i16>,     // integer levels, by block (kern::ip): Hs, Ls, TinH, TinL, ToutH, ToutL
    pub a64: Vec<f64>,     // verify: the real deterministic table sum
    pub tmp: Vec<u8>,
    pub stmp: Vec<u8>,
    pub luts: Vec<LevelLut>, // tables of finished clusters, their storage reused by the next
}
impl State {
    /// A table to build into (storage of an earlier one when there is one).
    pub fn lut(&mut self) -> LevelLut {
        self.luts.pop().unwrap_or_default()
    }
    /// Keep a finished cluster's tables for reuse.
    pub fn recycle(&mut self, cq: &mut CQ2) {
        self.luts.extend(cq.luts.iter_mut().filter_map(|x| x.take()));
    }
    /// A state from this thread's finished ones (`give`), its storage kept, else a new one.
    pub fn take() -> State {
        STATES.with(|s| s.borrow_mut().pop()).unwrap_or_default()
    }
    /// Keep a finished state's storage for the next `take` on this thread (a few at most).
    pub fn give(self) {
        STATES.with(|s| {
            let mut v = s.borrow_mut();
            if v.len() < 4 {
                v.push(self);
            }
        });
    }
    /// Room for `cap` candidates, lanes past the candidates empty; zeroed, the accumulators that are read before they
    /// are written: the integer levels' sums with `int`, else the float deterministic sum, and the f64 sum when
    /// `verify`. Everything else is written before it is read (a randomised block's sum starts from 0 at its first
    /// rise, `RandLv::fresh`).
    pub fn reset_for(&mut self, cap: usize, int: bool, verify: bool) {
        let full = (cap + 2 * BLK) / BLK * BLK;
        let grow = |v: &mut Vec<f32>| {
            if v.len() < full {
                v.resize(full, 0.0);
            }
        };
        if self.idx.len() < full {
            self.idx.resize(full, u32::MAX);
        }
        grow(&mut self.s);
        grow(&mut self.mr);
        grow(&mut self.adet);
        grow(&mut self.c0);
        grow(&mut self.h0);
        for j in 0..J {
            grow(&mut self.aj[j]);
            grow(&mut self.yh[j]);
            grow(&mut self.kap[j]);
            grow(&mut self.var[j]);
        }
        if self.truth.len() < full {
            self.truth.resize(full, 0.0);
            self.a64.resize(full, 0.0);
        }
        if self.ist.len() < full / BLK * IBLK {
            self.ist.resize(full / BLK * IBLK, 0);
        }
        let used = (cap + BLK - 1) / BLK * BLK + BLK;
        if int {
            for b in 0..used / BLK {
                self.ist[b * IBLK..b * IBLK + 2 * ISTRIDE].fill(0);
            }
        } else {
            self.adet[..used].fill(0.0);
        }
        if verify {
            self.a64[..used].fill(0.0);
        }
        self.idx[cap..used].fill(u32::MAX);
    }
}

thread_local! {
    /// Finished readers' survivor states on this thread (`State::give`), whose storage the next reader takes.
    static STATES: std::cell::RefCell<Vec<State>> = const { std::cell::RefCell::new(Vec::new()) };
}

pub struct RunOut<'a> {
    pub rows_in: &'a mut Vec<u32>,
    pub pend: &'a mut Vec<u32>,
    pub iv: Option<&'a mut Vec<(u32, f32, f32, u8)>>,
    /// what the gate decided (`RandLevels::Gated`), once the deterministic levels are read
    pub gated: Option<Gated>,
}

impl<'a> RunOut<'a> {
    pub fn new(rows_in: &'a mut Vec<u32>, pend: &'a mut Vec<u32>, iv: Option<&'a mut Vec<(u32, f32, f32, u8)>>) -> RunOut<'a> {
        RunOut { rows_in, pend, iv, gated: None }
    }
}

/// A gate's decision on a cluster (`RandLevels::Gated`): the rows its deterministic levels left undecided, and whether
/// it sent them through the randomised levels.
#[derive(Clone, Copy, Debug)]
pub struct Gated {
    pub live: usize,
    pub entered: bool,
}

#[inline(always)]
unsafe fn ld(v: &[f32], i: usize) -> __m512 {
    _mm512_loadu_ps(v.as_ptr().add(i))
}
/// Move the kept lanes of v[o..o+16] to v[w..]; a full 16-lane store, so lanes past the kept count are overwritten
/// (w <= o: only lanes already read).
#[inline(always)]
unsafe fn cs(v: &mut [f32], w: usize, m: u16, o: usize) {
    let x = _mm512_loadu_ps(v.as_ptr().add(o));
    compress_store_ps(v.as_mut_ptr().add(w), m, x);
}
#[inline(always)]
unsafe fn arr(v: __m512) -> [f32; 16] {
    let mut o = [0f32; 16];
    _mm512_storeu_ps(o.as_mut_ptr(), v);
    o
}

/// Append r0 + idx[i] for the lanes i of `m` (16 slots from `idx`), in order, with one compressed store.
#[inline(always)]
unsafe fn push_rows(v: &mut Vec<u32>, idx: *const u32, m: u16, r0: u32) {
    v.reserve(16);
    let x = _mm512_add_epi32(_mm512_loadu_si512(idx as *const _), _mm512_set1_epi32(r0 as i32));
    compress_store_epi32(v.as_mut_ptr().add(v.len()) as *mut i32, m, x);
    v.set_len(v.len() + m.count_ones() as usize);
}

/// Blocks ahead whose codes are prefetched on the aligned path.
const PF: usize = 8;

/// Cluster ci's W2 spread squared at each deterministic level, with the centre's term taken off as the reader's
/// estimate takes it (`wrule`): `gq` the query's group setup (qv in f32, `GQ2::qv32`), `alr` the cluster's centre
/// coefficient for the query (`CQ2::alr`), `a` the query's coefficients on the cluster's order directions. a' = a - alr
/// P'm (P'm stored at the end of the cluster's record, `WForms::pm`); T' = D'GD' with D' = (qv - alr mv) d_l (mv the
/// stored `Cl2::mv32`), that is sum_j (qv_j - alr mv_j)^2 h_lj (h_l = d_l^2 G_l, stored; two levels a pass,
/// `centred_sq2`); and tau^2 from a''s packed outer product and T' (`WForms::tau2_outer`).
pub fn w2_tau2(ix: &Index2, ci: usize, gq: &GQ2, alr: f64, a: &[f32]) -> [f64; NDL_MAX] {
    let (n, ndl, g) = (ix.n(), ix.meta.ndl(), ix.cl[ci].g);
    let wf = ix.wforms.as_ref().expect("the level width reads the index's W2 forms");
    let pm = wf.pm(ndl, ci);
    let mut ac = [0f32; super::order::R_MAX];
    for ((x, &aj), &y) in ac.iter_mut().zip(a).zip(pm) {
        *x = (aj as f64 - alr * y as f64) as f32;
    }
    let a = &ac[..wf.r];
    let mv = &ix.cl[ci].mv32;
    let mut t = [0f64; NDL_MAX];
    for l in (0..ndl).step_by(2) {
        let h1 = wf.h(n, ndl, g, (l + 1).min(ndl - 1));
        (t[l], t[(l + 1).min(NDL_MAX - 1)]) = unsafe { centred_sq2(&gq.qv32, mv, alr as f32, wf.h(n, ndl, g, l), h1) };
    }
    let o = super::wrule::outer(a);
    let mut tau2 = [0f64; NDL_MAX];
    for (l, x) in tau2.iter_mut().enumerate().take(ndl) {
        *x = wf.tau2_outer(ndl, ci, l, &o, t[l]);
    }
    tau2
}

/// sum_j (qv_j - alr mv_j)^2 h0_j and the same with h1, in one pass: f32 lanes (two 8-lane accumulators each), summed
/// in f64.
#[target_feature(enable = "avx2,fma")]
unsafe fn centred_sq2(qv: &[f32], mv: &[f32], alr: f32, h0: &[f32], h1: &[f32]) -> (f64, f64) {
    use std::arch::x86_64::*;
    let n = qv.len();
    let al = _mm256_set1_ps(alr);
    let (mut s0, mut s1) = ([_mm256_setzero_ps(); 2], [_mm256_setzero_ps(); 2]);
    let mut i = 0;
    while i + 16 <= n {
        for k in 0..2 {
            let o = i + 8 * k;
            let e = _mm256_fnmadd_ps(al, _mm256_loadu_ps(mv.as_ptr().add(o)), _mm256_loadu_ps(qv.as_ptr().add(o)));
            let e2 = _mm256_mul_ps(e, e);
            s0[k] = _mm256_fmadd_ps(e2, _mm256_loadu_ps(h0.as_ptr().add(o)), s0[k]);
            s1[k] = _mm256_fmadd_ps(e2, _mm256_loadu_ps(h1.as_ptr().add(o)), s1[k]);
        }
        i += 16;
    }
    let sum = |v: [__m256; 2]| -> f64 {
        let (mut a, mut b) = ([0f32; 8], [0f32; 8]);
        _mm256_storeu_ps(a.as_mut_ptr(), v[0]);
        _mm256_storeu_ps(b.as_mut_ptr(), v[1]);
        a.iter().chain(&b).map(|&x| x as f64).sum()
    };
    let (mut r0, mut r1) = (sum(s0), sum(s1));
    while i < n {
        let e = qv[i] as f64 - alr as f64 * mv[i] as f64;
        r0 += e * e * h0[i] as f64;
        r1 += e * e * h1[i] as f64;
        i += 1;
    }
    (r0, r1)
}

/// Row `row`'s stored norm at deterministic level l, in cluster ci: pconst_l s ntab_l[code] (s the row's scale), or its
/// escaped value (code 15). The row's half-width there is dwa_l times this (`CQ2::dwa`) plus the fixed terms.
pub fn det_norm(ix: &Index2, ci: usize, l: usize, row: usize) -> f64 {
    let (c, gp) = (&ix.cl[ci], &ix.groups[ix.cl[ci].g]);
    let ri = row - c.r0;
    let byte = ix.lscal[l][ix.soff[l][ci] + (ri / BLK) * gp.levels[l].srows * 16 + ((ri % BLK) & 15)];
    let code = (if ri % BLK < 16 { byte & 15 } else { byte >> 4 }) as usize;
    if code == 15 {
        ix.esc.get(l as u8, 0, row as u32) as f64
    } else {
        gp.pconst[l] as f64 * crate::index::item_scale(ix.ahat[row], c.mn32, gp.lamsum) as f64 * gp.ntab[l][code] as f64
    }
}
/// Compact the deterministic state of 16 slots: the integer accumulators and thresholds on the integer path, else the
/// float sum; in verify mode also the f64 sum.
#[inline(always)]
unsafe fn compact_det(sv: &mut State, int: bool, lazy: bool, verify: bool, w: usize, m: u16, o: usize) {
    if int && lazy {
        // the in thresholds are computed where a block needs them, not kept
        cs_int_rows::<false>(&mut sv.ist, w, m, o);
    } else if int {
        cs_int(&mut sv.ist, w, m, o);
    } else {
        cs(&mut sv.adet, w, m, o);
    }
    if verify {
        let mut k = w;
        for i in 0..16 {
            if m >> i & 1 == 1 {
                sv.a64[k] = sv.a64[o + i];
                k += 1;
            }
        }
    }
}

/// Which randomised-level arrays of the survivors' state a compaction keeps (bit j: block j).
#[derive(Default, Clone, Copy)]
struct RandNeed {
    aj: u32,
    kap: u32, // kappa and the variance term
    yh: bool,
    c0: bool, // the constant parts c0 and h0
}

/// Compact the randomised-level state of 16 slots that a later level reads.
#[inline(always)]
unsafe fn compact_rand(sv: &mut State, w: usize, m: u16, o: usize, need: RandNeed) {
    for j in 0..J {
        if need.aj >> j & 1 == 1 {
            cs(&mut sv.aj[j], w, m, o);
        }
        if need.yh {
            cs(&mut sv.yh[j], w, m, o);
        }
        if need.kap >> j & 1 == 1 {
            cs(&mut sv.kap[j], w, m, o);
            cs(&mut sv.var[j], w, m, o);
        }
    }
    if need.c0 {
        cs(&mut sv.c0, w, m, o);
        cs(&mut sv.h0, w, m, o);
    }
}

/// What the bounds of a randomised level read that is fixed for the level, and which of the survivors' state arrays
/// it writes (those a later level reads, all of them in verify mode).
struct RandLv<'a> {
    r0: usize, // the cluster's first row
    l: usize,
    lr: usize,
    coded: u32, // bit j: block j coded at this level
    rise: u32,  // bit j: block j rises here (its kappa and tan are decoded)
    fresh: u32, // bit j: block j's first rise (its sum starts from 0)
    row: [usize; J],
    kb8: u32, // bit j: an 8-bit kappa code
    ktab: [&'a [f32; 16]; J],
    khl: [&'a [[f32; 16]; 2]; J],
    ttab: [&'a [f32; 16]; J],
    yhl: &'a [[[f32; 16]; 2]; J],
    ypredw: [f32; J],
    nd: [f32; J],
    inb: [f32; J],   // 1 / (block size - 1)
    dk: [f32; J],    // kappa rounding bound and the estimate's 16 u
    ekw: [f32; J],   // table and weight error per unit decoded kappa
    csgl: f32,
    dial: f32,
    alr: f32,
    qm: f32,
    edw: f32, // edet + ewdet
    fixed: f32,
    st_aj: u32,
    st_kap: u32,
    st_yh: bool,
    st_c0: bool,
}

/// The lanes of half `H` of a block whose 4-bit code in row `p` is 15 (the low nibbles of the row's 16 bytes are
/// slots 0..16, the high nibbles slots 16..32).
#[inline(always)]
unsafe fn esc15<const H: usize>(r: __m128i) -> u16 {
    let m = _mm_set1_epi8(if H == 0 { 0x0f } else { 0xf0u8 as i8 });
    _mm_movemask_epi8(_mm_cmpeq_epi8(_mm_and_si128(r, m), m)) as u16
}
/// The 4-bit codes of half `H` of a block in row `r`, as table indices (only their low 4 bits are read).
#[inline(always)]
unsafe fn nibs<const H: usize>(r: __m128i) -> __m512i {
    let v = _mm512_cvtepu8_epi32(r);
    if H == 0 { v } else { _mm512_srli_epi32(v, 4) }
}
#[inline(always)]
unsafe fn row16(sp: *const u8, row: usize) -> __m128i {
    _mm_loadu_si128(sp.add(row * 16) as *const _)
}

/// A randomised level's bounds of the 16 slots of half `H` of a block (lanes `hm`, slots o..o+16): |y| decoded at the
/// first such level, kappa and tan at a block's rise, the accumulators advanced by the level's part values `pv`.
/// Returns (lower bound, upper bound, estimate, half-width's deterministic part, sd).
#[inline(always)]
unsafe fn rand_half<const H: usize>(ix: &Index2, rl: &RandLv, sv: &mut State, sp: *const u8, pv: &[[__m512; 2]; J + 1], o: usize, hm: u16) -> (__m512, __m512, __m512, __m512, __m512) {
    let fix = |v: __m512, em: u16, slot: usize, idx: &[u32]| {
        let mut r = arr(v);
        for i in 0..16 {
            if em >> i & 1 == 1 {
                r[i] = ix.esc.get(rl.l as u8, slot as u8, (rl.r0 + idx[o + i] as usize) as u32);
            }
        }
        _mm512_loadu_ps(r.as_ptr())
    };
    let mut yh = [_mm512_setzero_ps(); J];
    let first = rl.lr == 0;
    if first {
        let s = ld(&sv.s, o);
        for (j, yj) in yh.iter_mut().enumerate() {
            let (a, b) = (row16(sp, 2 * j), row16(sp, 2 * j + 1));
            let pr_ = _mm512_mul_ps(_mm512_set1_ps(rl.ypredw[j]), s);
            let tv = _mm512_mul_ps(_mm512_permutexvar_ps(nibs::<H>(b), _mm512_loadu_ps(rl.yhl[j][1].as_ptr())), _mm512_permutexvar_ps(nibs::<H>(a), _mm512_loadu_ps(rl.yhl[j][0].as_ptr())));
            let mut y = _mm512_mul_ps(pr_, tv);
            let em = esc15::<H>(_mm_and_si128(a, b)) & hm;
            if em != 0 {
                y = fix(y, em, 1 + j, &sv.idx);
            }
            if rl.st_yh {
                _mm512_storeu_ps(sv.yh[j].as_mut_ptr().add(o), y);
            }
            *yj = y;
        }
    }
    // the constant parts, once at the first randomised level (the same f32 operations as before)
    let (c0, h0) = if first {
        let s = ld(&sv.s, o);
        let alrmr = _mm512_fmadd_ps(_mm512_set1_ps(rl.alr), ld(&sv.mr, o), _mm512_set1_ps(rl.qm));
        let sa = _mm512_mul_ps(s, ld(&sv.adet, o));
        let c0 = _mm512_add_ps(alrmr, sa);
        let fl = _mm512_add_ps(_mm512_abs_ps(alrmr), _mm512_abs_ps(sa));
        let h0 = _mm512_fmadd_ps(_mm512_set1_ps((16.0 * U) as f32), fl, _mm512_fmadd_ps(s, _mm512_set1_ps(rl.edw), _mm512_set1_ps(rl.fixed)));
        if rl.st_c0 {
            _mm512_storeu_ps(sv.c0.as_mut_ptr().add(o), c0);
            _mm512_storeu_ps(sv.h0.as_mut_ptr().add(o), h0);
        }
        (c0, h0)
    } else {
        (ld(&sv.c0, o), ld(&sv.h0, o))
    };
    let mut e = c0;
    let mut hpar = h0;
    let mut var = _mm512_setzero_ps();
    for j in 0..J {
        let yv = if first { yh[j] } else { ld(&sv.yh[j], o) };
        if rl.coded >> j & 1 == 0 {
            hpar = _mm512_fmadd_ps(yv, _mm512_set1_ps(rl.nd[j]), hpar);
            continue;
        }
        let (kap, vj, aj);
        if rl.rise >> j & 1 == 1 {
            // the block's sum so far (0 at its first rise: nothing has written it)
            let a = _mm512_add_ps(if rl.fresh >> j & 1 == 1 { _mm512_setzero_ps() } else { ld(&sv.aj[j], o) }, pv[1 + j][H]);
            if rl.st_aj >> j & 1 == 1 {
                _mm512_storeu_ps(sv.aj[j].as_mut_ptr().add(o), a);
            }
            aj = a;
            // a 4-bit code reads the table's first 16 entries; an 8-bit one is the product of its nibbles' entries (an
            // escape's value is replaced below)
            let row = rl.row[j];
            let kl = row16(sp, row);
            let (kv, kx, tr) = if rl.kb8 >> j & 1 == 1 {
                let kh = row16(sp, row + 1);
                let v = _mm512_mul_ps(_mm512_permutexvar_ps(nibs::<H>(kh), _mm512_loadu_ps(rl.khl[j][1].as_ptr())), _mm512_permutexvar_ps(nibs::<H>(kl), _mm512_loadu_ps(rl.khl[j][0].as_ptr())));
                (v, _mm_and_si128(kl, kh), row16(sp, row + 2))
            } else {
                (_mm512_permutexvar_ps(nibs::<H>(kl), _mm512_loadu_ps(rl.ktab[j].as_ptr())), kl, row16(sp, row + 1))
            };
            let mut k = _mm512_mul_ps(yv, kv);
            let mut th = _mm512_permutexvar_ps(nibs::<H>(tr), _mm512_loadu_ps(rl.ttab[j].as_ptr()));
            let ek = esc15::<H>(kx) & hm;
            let et = esc15::<H>(tr) & hm;
            if ek != 0 {
                k = fix(k, ek, 8 + j, &sv.idx);
            }
            if et != 0 {
                th = fix(th, et, 16 + j, &sv.idx);
            }
            let ab = _mm512_mul_ps(_mm512_mul_ps(_mm512_mul_ps(yv, th), _mm512_set1_ps(1.0 + 1e-6)), _mm512_set1_ps(rl.nd[j]));
            let v = _mm512_mul_ps(_mm512_mul_ps(ab, ab), _mm512_set1_ps(rl.inb[j]));
            if rl.st_kap >> j & 1 == 1 {
                _mm512_storeu_ps(sv.kap[j].as_mut_ptr().add(o), k);
                _mm512_storeu_ps(sv.var[j].as_mut_ptr().add(o), v);
            }
            (kap, vj) = (k, v);
        } else {
            (kap, vj, aj) = (ld(&sv.kap[j], o), ld(&sv.var[j], o), ld(&sv.aj[j], o));
        }
        let eb = _mm512_mul_ps(kap, aj);
        e = _mm512_add_ps(e, eb);
        // the kappa rounding bound and the estimate's 16 u share of |eb| in one product
        hpar = _mm512_fmadd_ps(_mm512_set1_ps(rl.dk[j]), _mm512_abs_ps(eb), hpar);
        hpar = _mm512_fmadd_ps(kap, _mm512_set1_ps(rl.ekw[j]), hpar);
        var = _mm512_add_ps(var, vj);
    }
    let sdv = _mm512_sqrt_ps(var);
    let hh = _mm512_mul_ps(_mm512_fmadd_ps(_mm512_set1_ps(rl.csgl), sdv, hpar), _mm512_set1_ps(1.0 + 1e-6));
    (_mm512_sub_ps(e, hh), _mm512_add_ps(e, _mm512_mul_ps(hh, _mm512_set1_ps(rl.dial))), e, hpar, sdv)
}

/// Verify mode, a deterministic level of one block (bit i: slot k0 + i): count the decisions (in, out) that the
/// real-valued certificate, evaluated in f64 from the f64 table sum, does not imply, and the active lanes whose exact
/// score it does not contain.
unsafe fn check_det(ix: &Index2, ci: usize, cq: &CQ2, l: usize, t: f64, sv: &State, k0: usize, sp: *const u8, act: u32, inm: u32, outm: u32, st: &mut Stats) {
    let c = &ix.cl[ci];
    let gp = &ix.groups[c.g];
    let (qm, alr, fixed, ew, dwa, d) = (cq.qm as f64, cq.alr as f64, cq.fixed as f64, cq.ewdet as f64, cq.dwa[l] as f64, cq.ddial[l] as f64);
    for i in 0..32 {
        if act >> i & 1 == 0 {
            continue;
        }
        let k = k0 + i;
        let s = sv.s[k] as f64;
        let code = nib(sp, 0, i);
        let rho = if code == 15 { ix.esc.get(l as u8, 0u8, (c.r0 + sv.idx[k] as usize) as u32) as f64 } else { gp.pconst[l] as f64 * s * gp.ntab[l][code] as f64 };
        let hh = dwa * rho * (1.0 + 1e-6) + fixed + s * ew;
        // the cheap opening keeps the centre's remainder where m.r was: the certificate reads the key's
        let mr = if cq.cheap { key_mr(ix, c, c.r0 + sv.idx[k] as usize) } else { sv.mr[k] as f64 };
        let est = qm + alr * mr + s * sv.a64[k];
        let tr = sv.truth[k];
        if tr < est - hh - 1e-12 || tr > est + hh + 1e-12 {
            st.cert_viol += 1;
        }
        if tr >= t && ERRS.load(std::sync::atomic::Ordering::Relaxed) {
            st.errs.push((l as u8, ((tr - est) / hh.max(1e-30)) as f32));
        }
        if inm >> i & 1 == 1 {
            st.imp_checked += 1;
            if !(est - hh >= t - cq.tol) {
                st.imp_fail += 1;
            }
        }
        if outm >> i & 1 == 1 {
            st.imp_checked += 1;
            if !(est + d * hh < t) {
                st.imp_fail += 1;
            }
        }
    }
}

/// The inputs of a cluster's integer thresholds (`int_thresholds`): the in and out levels c (t less the fixed terms and
/// the centre score), alr, the bound on |t| + |fixed| + |qm| and the tables' step.
#[derive(Default, Clone, Copy)]
struct IntThr {
    cin: f64,
    cout: f64,
    alr: f64,
    mag: f64,
    sigma: f64,
}

/// The cheap opening's constants of 16 slots from a cluster's array `base` (the cluster's row i at base[i]): read in
/// place when the slots are held in place (slot k is row a0 + k; the arrays are padded past the last row), else
/// gathered at the slots' rows `iv` (lanes outside `m` read nothing and are 0).
#[inline(always)]
unsafe fn row_consts(base: *const f32, aligned: bool, a0: usize, k: usize, iv: __m512i, m: u16) -> __m512 {
    if aligned {
        _mm512_loadu_ps(base.add(a0 + k))
    } else {
        _mm512_mask_i32gather_ps::<4>(_mm512_setzero_ps(), m, iv, base as *const _)
    }
}

/// m.r of a row from its key, with the reader's f32 operations (`run_cluster`): what the cheap opening's centre
/// remainders take the place of, read again by verify mode's check.
#[inline]
fn key_mr(ix: &Index2, c: &Cl2, row: usize) -> f64 {
    let (mn, a) = (c.mn32, ix.ahat[row] as f32 / 32767.0f32);
    (mn * a - mn * mn) as f64
}

/// Run the index path for candidates `cands` (local item indices, ascending) of one cluster. Decisions in Thr mode;
/// in Interval(L) mode every candidate's interval at level L goes to out.iv.
#[target_feature(enable = "avx2,fma")]
pub unsafe fn run_cluster(ix: &Index2, ci: usize, pr: &Prep2, gq: &GQ2, cq: &mut CQ2, cands: &[u32], t: f64, mode: Mode2, verify: bool, sv: &mut State, st: &mut Stats, out: &mut RunOut) {
    let ti = tick();
    let c = &ix.cl[ci];
    let gp = &ix.groups[c.g];
    let nl = ix.meta.nl();
    let ndl = ix.meta.ndl();
    let n = ix.n();
    let nr = nl - ndl;
    // dense candidates keep their item positions (slot k = item a0 + k, holes for the rest), so blocks are source
    // blocks and need no re-packing; sparse ones are compacted
    let rp = cq.repack;
    let occ = |l: usize| if rp > 0.0 { (ix.repack[l] * rp).min(0.95) } else { 0.6 };
    let a0 = cands[0] / 32 * 32;
    let span = ((cands[cands.len() - 1] + 1 - a0) as usize + BLK - 1) / BLK * BLK;
    let mut aligned = cands.len() as f32 >= span as f32 * occ(0);
    let mut nsurv;
    // the integer deterministic levels (not where every interval is wanted)
    let intm = cq.int.is_some() && !matches!(mode, Mode2::Interval(_));
    // the deterministic levels the integer kernel decides; those after them take the float path
    let nint = ix.meta.nint();
    // the randomised levels' sums are zeroed when those levels are entered (for the slots left then)
    if aligned {
        sv.reset_for(span, intm, verify);
        let (first, last) = (cands[0], cands[cands.len() - 1]);
        if (last - first) as usize + 1 == cands.len() {
            // every item of [first, last] (cands ascending): in place, the slots around them empty
            let h = (first - a0) as usize;
            sv.idx[..h].fill(u32::MAX);
            sv.idx[h..h + cands.len()].copy_from_slice(cands);
            sv.idx[h + cands.len()..span].fill(u32::MAX);
        } else {
            sv.idx[..span].fill(u32::MAX);
            for &i in cands {
                sv.idx[(i - a0) as usize] = i;
            }
        }
        nsurv = span;
    } else {
        sv.reset_for(cands.len(), intm, verify);
        sv.idx[..cands.len()].copy_from_slice(cands);
        nsurv = cands.len();
    }
    let mut xbuf = vec![0f64; if verify { n } else { 0 }];
    // item scale and m.r from the stored key, with the encoder's f32 operations
    let ahp = ix.ahat.as_ptr().add(c.r0) as *const i32;
    let mn = _mm512_set1_ps(c.mn32);
    let one_mn2 = _mm512_set1_ps(1.0f32 + c.mn32 * c.mn32);
    let two_mn = _mm512_set1_ps(2.0f32 * c.mn32);
    let mn2 = _mm512_set1_ps(c.mn32 * c.mn32);
    // the cheap opening: the rows' constants (`v2::cheap`), and the first deterministic level's centre remainders in
    // place of m.r
    let ch = if cq.cheap { ix.cheap.as_deref() } else { None };
    let w0 = ch.map(|h| h.wd[0].as_ptr().add(c.r0));
    let mut k = 0;
    while k < nsurv {
        let m0: u16 = if nsurv - k >= 16 { 0xffff } else { ((1u32 << (nsurv - k)) - 1) as u16 };
        let iv0 = _mm512_maskz_loadu_epi32(m0, sv.idx.as_ptr().add(k) as *const _);
        let m = m0 & !_mm512_cmpeq_epi32_mask(iv0, _mm512_set1_epi32(-1));
        let iv = _mm512_maskz_mov_epi32(m, iv0);
        // 16-bit keys read as the low half of a 32-bit gather at a 2-byte stride (the key array is padded); slots
        // held in place are items a0 + k.., read in one load
        let r = c.r0 + a0 as usize + k;
        let raw = if aligned && r + 16 <= ix.ahat.len() {
            _mm512_maskz_mov_epi32(m, _mm512_cvtepi16_epi32(_mm256_loadu_si256(ix.ahat.as_ptr().add(r) as *const _)))
        } else {
            _mm512_mask_i32gather_epi32::<2>(_mm512_setzero_si512(), m, iv, ahp as *const _)
        };
        let ah = _mm512_srai_epi32(_mm512_slli_epi32(raw, 16), 16);
        let a = _mm512_div_ps(_mm512_cvtepi32_ps(ah), _mm512_set1_ps(32767.0));
        let s2 = _mm512_sub_ps(one_mn2, _mm512_mul_ps(two_mn, a));
        let sc = _mm512_sqrt_ps(_mm512_div_ps(_mm512_max_ps(s2, _mm512_set1_ps(1e-12)), _mm512_set1_ps(gp.lamsum)));
        _mm512_storeu_ps(sv.s.as_mut_ptr().add(k), sc);
        let mr = match w0 {
            Some(b) => row_consts(b, aligned, a0 as usize, k, iv, m),
            None => _mm512_sub_ps(_mm512_mul_ps(mn, a), mn2),
        };
        _mm512_storeu_ps(sv.mr.as_mut_ptr().add(k), mr);
        k += 16;
    }
    if verify {
        for k in 0..nsurv {
            let i = sv.idx[k];
            if i == u32::MAX {
                continue;
            }
            let row = c.r0 + i as usize;
            assert_eq!(sv.s[k], item_scale(ix.ahat[row], c.mn32, gp.lamsum));
            sv.truth[k] = match &ix.full {
                Full2::Real { .. } => {
                    ix.full_row_f64(row, &mut xbuf);
                    dot64(&pr.q64, &xbuf)
                }
                Full2::Synth(s) => s.exact_score(ix, pr, row),
            };
        }
    }
    // the integer thresholds' inputs, and whether the in thresholds wait until a block needs them (`lazy`)
    let mut thr = IntThr::default();
    let mut lazy = false;
    if intm {
        // Tout is shared by the deterministic levels, so the fixed term takes their largest factor; a larger factor
        // only lowers Tout. An item taken in must carry its interval (out.iv), which the integer levels do not give,
        // so with out.iv they take nothing in (Tin clamps to TMAX) and leave it to the randomised levels.
        let dmax = cq.ddial[..nint].iter().fold(0f32, |a, &d| a.max(d)) as f64;
        let (qm, alr, fixed) = (cq.qm as f64, cq.alr as f64, cq.fixed as f64);
        let sigma = cq.int.as_ref().unwrap().sigma as f64;
        // the cheap opening's |alpha| eps_varpi, unscaled by the dial (Theorem C3); 0 otherwise
        let ewv = cq.ewv;
        let cin = if out.iv.is_some() { f64::INFINITY } else { t - cq.tol + fixed + ewv - qm };
        thr = IntThr { cin, cout: t - dmax * fixed - ewv - qm, alr, mag: t.abs() + fixed.abs() + qm.abs(), sigma };
        // With cin >= cout every Tin >= Tout (the same rounded operations, monotone in c), so a slot is in only if
        // Theta - Rin >= Tout: the levels test that, and a block where some live slot passes gets its in thresholds
        // then (from s and mr, which move with the slots) and is decided again; most blocks never need them
        // (no slot's lower bound is near t). verify computes them all.
        lazy = cin >= thr.cout && !verify;
        if lazy {
            int_thresholds_sel::<false, true>(&sv.s, &sv.mr, nsurv, thr.cin, thr.cout, thr.alr, thr.mag, thr.sigma, &mut sv.ist);
        } else {
            int_thresholds(&sv.s, &sv.mr, nsurv, thr.cin, thr.cout, thr.alr, thr.mag, thr.sigma, &mut sv.ist);
        }
    }
    st.cyc[P_INIT] += tick() - ti;
    let t32 = t as f32;
    let tout = crate::query::next_up_if_below(t32, t);
    // in once the lower bound reaches t - tol, out once the upper bound is below t
    let tin = if cq.tol > 0.0 && mode == Mode2::Thr { crate::query::next_up_if_below((t - cq.tol) as f32, t - cq.tol) } else { tout };
    let stop = match mode {
        Mode2::Interval(l) | Mode2::Sweep(l) => l,
        Mode2::Thr => usize::MAX,
    };
    let interval = matches!(mode, Mode2::Interval(_));
    let sweep = matches!(mode, Mode2::Sweep(_));
    let one6 = _mm512_set1_ps(1.0 + 1e-6);
    let u16x = _mm512_set1_ps((16.0 * U) as f32);
    // the float intervals' fixed term, with the cheap opening's |alpha| eps_varpi added (rounded up)
    let fixedc = if cq.cheap {
        let x = cq.fixed as f64 + cq.ewv;
        let f = x as f32;
        if (f as f64) < x { f32::from_bits(f.to_bits() + 1) } else { f }
    } else {
        cq.fixed
    };
    let mut dmxj = [0f32; J]; // relative rounding bound of each block's latest kappa
    let mut edet = 0f32; // cumulative table error of the deterministic part
    let mut ej = [0f32; J];
    let mut g = Gather::new();
    // survivors entering the level (slots held in place may be holes)
    let mut live = cands.len();
    // the levels read: in Thr mode without the randomised levels (`CQ2::rand_levels`), the deterministic ones, whose
    // survivors then go to out.pend, or every level when the gate sends the survivors on (decided after them)
    let gate = match cq.rand_levels {
        RandLevels::Gated(g) if mode == Mode2::Thr => Some(g),
        _ => None,
    };
    let mut nrun = if mode == Mode2::Thr && matches!(cq.rand_levels, RandLevels::Never) { ndl } else { nl };
    for l in 0..nrun {
        if nsurv == 0 {
            break;
        }
        let lp = &gp.levels[l];
        // a deterministic level that does not decide (Meta2::ddec): its sums advance and nothing is decided, so every
        // live slot is kept (verify: its bounds are computed and checked, not used); a later level's bound does not
        // depend on whether an earlier one decided
        let dnodec = l < ndl && mode == Mode2::Thr && cq.ddec >> l & 1 == 0;
        let w = if l < ndl { &gq.wq[..] } else { &cq.enter_rand(ix, ci, gq, pr, st).wq[..] };
        // the tables below index w and cq.w without bounds checks
        let need = if l < ndl { n } else { 2 * n };
        assert!(w.len() >= need && (cq.gtab || cq.w.len() >= need), "level {l} read before its weights are in");
        let tl1 = tick();
        if let (Some(h), true) = (ch, l > 0 && l < ndl) {
            // the cheap opening: this level's centre remainders in place of the last level's, and the integer
            // thresholds made again from them for the slots live here (Theorem C3: thresholds per level)
            let tc = tick();
            let base = h.wd[l].as_ptr().add(c.r0);
            let mut k = 0;
            while k < nsurv {
                let iv0 = _mm512_loadu_si512(sv.idx.as_ptr().add(k) as *const _);
                let m = !_mm512_cmpeq_epi32_mask(iv0, _mm512_set1_epi32(-1));
                _mm512_storeu_ps(sv.mr.as_mut_ptr().add(k), row_consts(base, aligned, a0 as usize, k, _mm512_maskz_mov_epi32(m, iv0), m));
                k += 16;
            }
            if intm {
                if lazy {
                    int_thresholds_sel::<false, true>(&sv.s, &sv.mr, nsurv, thr.cin, thr.cout, thr.alr, thr.mag, thr.sigma, &mut sv.ist);
                } else {
                    int_thresholds(&sv.s, &sv.mr, nsurv, thr.cin, thr.cout, thr.alr, thr.mag, thr.sigma, &mut sv.ist);
                }
            }
            st.cyc2[Q_LVCONST] += tick() - tc;
        }
        if intm && l == nint {
            // past the integer levels (into the float deterministic levels or the randomised ones): the deterministic
            // sum as a float, within e plus its rounding to f32
            let id = cq.int.as_ref().unwrap();
            let (b, sg) = (id.b[nint - 1], id.sigma as f64);
            // four slots at a time (the rows of a block of 32 are contiguous; the state is padded to whole blocks)
            let (vb, vs, v256) = (_mm256_set1_pd(b), _mm256_set1_pd(sg), _mm256_set1_pd(256.0));
            let mut k = 0;
            while k < nsurv {
                let h = _mm256_cvtepi32_pd(_mm_cvtepi16_epi32(_mm_loadl_epi64(sv.ist.as_ptr().add(ip(k, 0)) as *const _)));
                let lo = _mm256_cvtepi32_pd(_mm_cvtepi16_epi32(_mm_loadl_epi64(sv.ist.as_ptr().add(ip(k, 1)) as *const _)));
                let v = _mm256_add_pd(vb, _mm256_mul_pd(vs, _mm256_add_pd(_mm256_mul_pd(v256, h), lo)));
                _mm_storeu_ps(sv.adet.as_mut_ptr().add(k), _mm256_cvtpd_ps(v));
                k += 4;
            }
            edet = ((id.e[nint - 1] + (b.abs() + sg * THETA_MAX as f64) * 2f64.powi(-23)) * (1.0 + 1e-6)) as f32;
        }
        let tt = tick();
        st.cyc[P_LVSETUP] += tt - tl1;
        let step = if intm && l < nint { Some(cq.int.as_ref().unwrap().sigma) } else { None };
        let lut: &LevelLut = if cq.cheap {
            // the group's tables, quantised once per (query, group, level) and kind of step (`GQ2::clut`), at
            // alpha = 0: what they read of the centre's table they are given is multiplied by 0 (Proposition C2)
            gq.clut[l][step.is_none() as usize].get_or_init(|| {
                let tg = tick();
                let gt = gq.gtab[l].get_or_init(|| group_tab(w, lp, &ix.etab));
                let mut lut = LevelLut::default();
                group_lut(gt, &ix.ctab[ci][l], lp, step, &mut lut);
                st.cyc2[Q_GLUT] += tick() - tg;
                st.cyc2[Q_NGLUT] += 1;
                lut
            })
        } else {
            if cq.luts[l].is_none() {
                st.cyc[C_TABLES] += 1;
                st.cyc[C_UNITS] += lp.units as u64;
                st.cyc[C_TSURV] += live as u64;
                st.cyc[C_TSMALL] += (live <= 8) as u64;
                let mut lut = sv.lut();
                if cq.gtab {
                    let gt = gq.gtab[l].get_or_init(|| group_tab(w, lp, &ix.etab));
                    match (step, cq.int.as_ref().and_then(|id| id.ext.as_ref())) {
                        // the integer levels' units' extremes, found when the step was
                        (Some(s), Some(x)) => {
                            let u0: usize = gp.levels[..l].iter().map(|lp| lp.units).sum();
                            combine_lut_ext(gt, &ix.ctab[ci][l], lp, cq.alr, s, &x.lo[u0..], &x.hi[u0..], &mut lut);
                        }
                        _ => combine_lut(gt, &ix.ctab[ci][l], lp, cq.alr, step, &mut lut),
                    }
                } else {
                    build_lut(&cq.w, lp, &ix.etab, step, &mut lut);
                }
                if l < ndl {
                } else {
                }
                cq.luts[l] = Some(lut);
            }
            cq.luts[l].as_ref().unwrap()
        };
        // tables are cached by level alone: the integer levels must not read ones built with another step
        assert!(step.map_or(true, |s| lut.parts.iter().all(|p| p.scale == s)), "level {l}'s cached tables have another step than the integer levels' {step:?}; open the cluster afresh for another mode");
        st.cyc[P_TABLES] += tick() - tt;
        let tls = tick();
        for (p, pl) in lut.parts.iter().enumerate() {
            match pl.j {
                None => edet += pl.err,
                // the cheap opening's part value carries 3 2^-24 |alpha| A_P more (Proposition C5)
                Some(j) => ej[j] += match ch {
                    Some(h) => ((pl.err as f64 + 3.0 * U * (cq.alr as f64).abs() * h.ap[ci][l - ndl][p]) * (1.0 + 1e-6)) as f32,
                    None => pl.err,
                },
            }
        }
        if intm && l < nint {
            let id = cq.int.as_mut().unwrap();
            let (b0, e0) = if l > 0 { (id.b[l - 1], id.e[l - 1]) } else { (0.0, 0.0) };
            id.q[l] = (if l > 0 { id.q[l - 1] } else { 0.0 }) + lut.qsum;
            assert!(id.q[l] <= (256 * IHMAX) as f64, "integer tables overflow the accumulators");
            id.b[l] = b0 + lut.parts.iter().map(|p| p.off as f64).sum::<f64>();
            id.e[l] = e0 + lut.parts.iter().map(|p| p.err as f64).sum::<f64>() * (1.0 + 1e-6);
            if id.rt[l].is_none() {
                let (b, e, sg, d) = (id.b[l], id.e[l], id.sigma as f64, cq.ddial[l] as f64);
                let dw = cq.dwa[l] as f64 * gp.pconst[l] as f64 * (1.0 + 1e-6);
                // per norm code n < 15, x = dw ntab[n] + ewdet; in (x + e - b) / sg, out (b + e + d x) / sg
                id.rt[l] = Some(rtab_det(dw, &gp.ntab[l], cq.ewdet as f64, b, e, d, sg));
            }
        }
        // verify: the level's tables in f64 from the same weights, unit by unit in row order
        let mut tab64: Vec<[f64; 16]> = Vec::new();
        let w64: Vec<f64> = if verify && l < ndl {
            if cq.gtab {
                let wm = c.wm(gp);
                gq.wq.iter().zip(&wm).map(|(&q, &m)| q as f64 - cq.alr as f64 * m as f64).collect()
            } else {
                cq.w.iter().map(|&x| x as f64).collect()
            }
        } else {
            Vec::new()
        };
        if verify && l < ndl {
            for part in &lp.parts {
                for fs in &part.ufields {
                    let mut tv = [0f64; 16];
                    for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
                        let f = &part.fields[fi as usize];
                        let w = w64[f.widx as usize];
                        for e in 0..16 {
                            tv[e] += w * ix.etab.e[f.eid as usize][e] as f64;
                        }
                    }
                    tab64.push(tv);
                }
            }
        }
        let tl0 = _rdtsc();
        st.cyc[P_LVSETUP] += tick() - tls;
        let nb = (nsurv + BLK - 1) / BLK;
        let mut kept_tot = 0usize;
        st.blocks[l] += nb as u64;
        let cbase = ix.lcode[l].as_ptr().add(ix.coff[l][ci]);
        let sbase = ix.lscal[l].as_ptr().add(ix.soff[l][ci]);
        let (units, srows) = (lp.units, lp.srows);
        if sv.tmp.len() < units * 16 + 64 {
            sv.tmp.resize(units * 16 + 64, 0);
        }
        if sv.stmp.len() < srows * 16 + 64 {
            sv.stmp.resize(srows * 16 + 64, 0);
        }
        let lr = l.wrapping_sub(ndl);
        if l >= ndl {
            let kd = &gp.kdmx[lr];
            for &j in &gp.thchg[lr] {
                dmxj[j] = kd[j];
            }
        }
        if aligned {
            let sb = a0 as usize / BLK;
            prefetch_lines(cbase.add(sb * units * 16), units * 16 * PF.min(nb));
        }
        // what a later level reads of the survivors' state: nothing after the last level but their slots; the
        // accumulators of blocks coded so far; kappa and tan of a coded block that does not rise at the next level
        // (a rise recomputes them before any use); |y| from the first randomised level on
        let last = l + 1 == nl;
        let mut need = RandNeed::default();
        if l >= ndl && !last {
            need.yh = true;
            need.c0 = true;
            for j in 0..J {
                if gp.rates[l - ndl][j] > 0.0 {
                    need.aj |= 1 << j;
                    if !gp.thchg[l + 1 - ndl].contains(&j) {
                        need.kap |= 1 << j;
                    }
                }
            }
        }
        let rl = (l >= ndl).then(|| {
            let bits = |f: &dyn Fn(usize) -> bool| (0..J).fold(0u32, |m, j| m | (f(j) as u32) << j);
            // a block's accumulator advances where it rises (rand_half): every part of the level must be of a block
            // that rises here
            let parts = lut.parts.iter().fold(0u32, |m, p| m | 1 << p.j.unwrap());
            assert_eq!(parts & !bits(&|j| gp.thchg[lr].contains(&j)), 0, "a randomised level has a part of a block that does not rise there");
            let mut row = [0; J];
            for (slot, &j) in gp.thchg[lr].iter().enumerate() {
                row[j] = gp.rrow[lr][slot];
            }
            RandLv {
                r0: c.r0,
                l,
                lr,
                coded: bits(&|j| gp.rates[lr][j] > 0.0),
                rise: bits(&|j| gp.thchg[lr].contains(&j)),
                fresh: gp.fresh[lr],
                row,
                kb8: bits(&|j| gp.kbits[lr][j] == 8),
                ktab: std::array::from_fn(|j| gp.ktab[lr][j][..16].try_into().unwrap()),
                khl: std::array::from_fn(|j| &gp.khl[lr][j]),
                ttab: std::array::from_fn(|j| &gp.ttab[lr][j]),
                yhl: &gp.yhl,
                ypredw: gp.ypredw,
                nd: cq.nd,
                inb: std::array::from_fn(|j| 1.0 / (gp.nb[j] - 1) as f32),
                dk: std::array::from_fn(|j| dmxj[j] + (16.0 * U) as f32),
                // ej and ewj bound the error per unit of the true kappa, which is at most the decoded one times 1 + dmxj
                ekw: std::array::from_fn(|j| (ej[j] + cq.ewj[j]) * (1.0 + dmxj[j])),
                csgl: gp.csgl[lr],
                dial: pr.dial[l],
                alr: cq.alr,
                qm: cq.qm,
                edw: edet + cq.ewdet,
                fixed: fixedc,
                st_aj: if verify { !0 } else { need.aj },
                st_kap: if verify { !0 } else { need.kap },
                st_yh: verify || need.yh,
                st_c0: verify || need.c0,
            }
        });
        // the next randomised level's centre tables (from memory), on their way while this level's blocks are read: a
        // share of their lines with each block, so that the misses overlap the blocks' work. Only for a level that is
        // read: not past the levels this read runs, nor the first randomised level while a gate is still to decide
        // whether it is read (it mostly is not)
        let ahead = (cq.gtab && !cq.cheap && l + 1 >= ndl && l + 1 < nrun && !(gate.is_some() && l + 1 == ndl)).then(|| {
            let th = &ix.ctab[ci][l + 1].th;
            let lines = (std::mem::size_of_val(&th[..]) + 63) / 64;
            (th.as_ptr() as *const i8, lines, (lines + nb - 1) / nb.max(1))
        });
        let mut wpos = 0usize;
        for b in 0..nb {
            let k0 = b * BLK;
            if let Some((p, lines, per)) = ahead {
                for x in b * per..((b + 1) * per).min(lines) {
                    _mm_prefetch::<_MM_HINT_T1>(p.add(x * 64));
                }
            }
            let t0 = tick();
            // the state arrays hold u32::MAX past the survivors, so a block can be read whole
            let l0 = _mm512_loadu_si512(sv.idx.as_ptr().add(k0) as *const _);
            let l1 = _mm512_loadu_si512(sv.idx.as_ptr().add(k0 + 16) as *const _);
            let none = _mm512_set1_epi32(-1);
            let act: u32 = (!_mm512_cmpeq_epi32_mask(l0, none)) as u32 | ((!_mm512_cmpeq_epi32_mask(l1, none)) as u32) << 16;
            st.enter[l] += act.count_ones() as u64;
            if act == 0 {
                continue;
            }
            if aligned {
                let sb = (a0 as usize + k0) / BLK;
                g.ident = Some(sb);
                // the level's codes of a cluster span a few pages, which the hardware prefetcher ramps up on late
                let k1 = k0 + PF * BLK;
                let live_ahead = || {
                    let (x0, x1) = (_mm512_loadu_si512(sv.idx.as_ptr().add(k1) as *const _), _mm512_loadu_si512(sv.idx.as_ptr().add(k1 + 16) as *const _));
                    _mm512_cmpeq_epi32_mask(x0, none) & _mm512_cmpeq_epi32_mask(x1, none) != 0xffff
                };
                if b + PF < nb && live_ahead() {
                    prefetch_lines(cbase.add((sb + PF) * units * 16), units * 16);
                    _mm_prefetch::<_MM_HINT_T0>(sbase.add((sb + PF) * srows * 16) as *const i8);
                }
            } else {
                let mut lanes = [u32::MAX; 32];
                _mm512_storeu_si512(lanes.as_mut_ptr() as *mut _, l0);
                _mm512_storeu_si512(lanes.as_mut_ptr().add(16) as *mut _, l1);
                plan_gather(&lanes, &mut g);
            }
            let (cp, sp) = match g.ident {
                Some(s) => (cbase.add(s * units * 16), sbase.add(s * srows * 16)),
                None => {
                    gather_rows(&g, cbase, units, sv.tmp.as_mut_ptr());
                    gather_rows(&g, sbase, srows, sv.stmp.as_mut_ptr());
                    (sv.tmp.as_ptr(), sv.stmp.as_ptr())
                }
            };
            let t1 = tick();
            st.cyc[P_REPACK] += t1 - t0;
            let mut keep = [0u16; 2];
            if verify && l < ndl {
                for i in 0..32 {
                    if act >> i & 1 == 1 {
                        sv.a64[k0 + i] += tab64.iter().enumerate().map(|(u, tv)| tv[nib(cp, u, i)]).sum::<f64>();
                    }
                }
            }
            if intm && l < nint {
                let rt = cq.int.as_ref().unwrap().rt[l].as_ref().unwrap();
                let (mut inm, mut outm) = int_level(cp, lut, sp, rt, sv.ist.as_mut_ptr().add(ip(k0, 0)), !dnodec || verify, !lazy);
                if lazy && inm & act & !outm != 0 {
                    // a slot may be in: the block's in thresholds, and the block decided on them
                    let (b0, b1) = (k0 / BLK * IBLK, (k0 / BLK + 1) * IBLK);
                    int_thresholds_sel::<true, false>(&sv.s[k0..], &sv.mr[k0..], BLK, thr.cin, thr.cout, thr.alr, thr.mag, thr.sigma, &mut sv.ist[b0..b1]);
                    (inm, outm) = int_decide(sp, rt, sv.ist.as_ptr().add(b0));
                }
                let t2 = tick();
                st.cyc[P_DECODE] += t2 - t1;
                let (inm, outm) = (inm & act, outm & act);
                if verify {
                    check_det(ix, ci, cq, l, t, sv, k0, sp, act, inm, outm, st);
                }
                let k = if sweep || dnodec { act } else { act & !(inm | outm) };
                if !dnodec {
                    st.dec_in[l] += inm.count_ones() as u64;
                    st.dec_out[l] += outm.count_ones() as u64;
                }
                if !sweep && !dnodec && inm != 0 {
                    for h in 0..2 {
                        let m = (inm >> (16 * h)) as u16;
                        if m != 0 {
                            push_rows(out.rows_in, sv.idx.as_ptr().add(k0 + 16 * h), m, c.r0 as u32);
                        }
                    }
                }
                keep = [k as u16, (k >> 16) as u16];
                st.cyc[P_BOUNDS] += tick() - t2;
            } else {
            let mut lbh = [_mm512_setzero_ps(); 2];
            let mut ubh = [_mm512_setzero_ps(); 2];
            // part values
            let mut pv: [[__m512; 2]; J + 1] = [[_mm512_setzero_ps(); 2]; J + 1];
            for (p, pl) in lut.parts.iter().enumerate() {
                let (s0, s1) = part_sums2(cp.add(pl.g0 * 64), lut.hi.as_ptr().add(pl.g0 * 64), lut.lo.as_ptr().add(pl.g0 * 64), pl.groups);
                let k = match pl.j {
                    None => 0,
                    Some(j) => 1 + j,
                };
                let (o, sc) = (_mm512_set1_ps(pl.off), _mm512_set1_ps(pl.scale));
                pv[k] = [_mm512_fmadd_ps(s0, sc, o), _mm512_fmadd_ps(s1, sc, o)];
                if let (Some(h), Some(_)) = (ch, pl.j) {
                    // the cheap opening: fl32(P^g - alpha b^_P) for the block's slots, one fused operation
                    let lr = l - ndl;
                    let base = h.br[lr].as_ptr().add(h.boff[lr][ci] + p * (c.r1 - c.r0));
                    let va = _mm512_set1_ps(cq.alr);
                    for hh in 0..2 {
                        let iv0 = _mm512_loadu_si512(sv.idx.as_ptr().add(k0 + 16 * hh) as *const _);
                        let m = (act >> (16 * hh)) as u16;
                        let b = row_consts(base, aligned, a0 as usize, k0 + 16 * hh, _mm512_maskz_mov_epi32(m, iv0), m);
                        pv[k][hh] = _mm512_fnmadd_ps(va, b, pv[k][hh]);
                    }
                }
            }
            let t2 = tick();
            st.cyc[P_DECODE] += t2 - t1;
            for h in 0..2 {
                let hm: u16 = (act >> (16 * h)) as u16;
                if hm == 0 {
                    continue;
                }
                let o = k0 + 16 * h;
                let (lb, ub, est, hn, sd);
                if l < ndl {
                    let s = ld(&sv.s, o);
                    let alrmr = _mm512_fmadd_ps(_mm512_set1_ps(cq.alr), ld(&sv.mr, o), _mm512_set1_ps(cq.qm));
                    let adet = _mm512_add_ps(ld(&sv.adet, o), pv[0][h]);
                    _mm512_storeu_ps(sv.adet.as_mut_ptr().add(o), adet);
                    let (n0, n1) = row_nibbles(sp);
                    let code = if h == 0 { n0 } else { n1 };
                    let ntab = _mm512_loadu_ps(gp.ntab[l].as_ptr());
                    let mut rho = _mm512_mul_ps(_mm512_mul_ps(_mm512_set1_ps(gp.pconst[l]), s), _mm512_permutexvar_ps(code, ntab));
                    let em = _mm512_cmpeq_epi32_mask(code, _mm512_set1_epi32(15)) & hm;
                    if em != 0 {
                        let mut r = arr(rho);
                        for i in 0..16 {
                            if em >> i & 1 == 1 {
                                let row = (c.r0 + sv.idx[o + i] as usize) as u32;
                                r[i] = ix.esc.get(l as u8, 0u8, row);
                            }
                        }
                        rho = _mm512_loadu_ps(r.as_ptr());
                    }
                    let sa = _mm512_mul_ps(s, adet);
                    est = _mm512_add_ps(alrmr, sa);
                    let fl = _mm512_mul_ps(u16x, _mm512_add_ps(_mm512_abs_ps(alrmr), _mm512_abs_ps(sa)));
                    let hh = _mm512_add_ps(_mm512_mul_ps(_mm512_mul_ps(_mm512_set1_ps(cq.dwa[l]), rho), one6), _mm512_add_ps(_mm512_set1_ps(fixedc), _mm512_fmadd_ps(s, _mm512_set1_ps(edet + cq.ewdet), fl)));
                    lb = _mm512_sub_ps(est, hh);
                    ub = _mm512_add_ps(est, _mm512_mul_ps(hh, _mm512_set1_ps(cq.ddial[l])));
                    hn = hh;
                    sd = _mm512_setzero_ps();
                } else {
                    let rl = rl.as_ref().unwrap();
                    (lb, ub, est, hn, sd) = if h == 0 { rand_half::<0>(ix, rl, sv, sp, &pv, o, hm) } else { rand_half::<1>(ix, rl, sv, sp, &pv, o, hm) };
                }
                lbh[h] = lb;
                ubh[h] = ub;
                if verify {
                    let (lbs, ubs, es, hs, sds) = (arr(lb), arr(ub), arr(est), arr(hn), arr(sd));
                    let collect = ERRS.load(std::sync::atomic::Ordering::Relaxed);
                    for i in 0..16 {
                        if hm >> i & 1 == 0 {
                            continue;
                        }
                        let sc = sv.truth[o + i];
                        if collect && sc >= t {
                            // the share of the half-width above the estimate an item in the answer needed
                            st.errs.push((l as u8, ((sc - es[i] as f64) / ((es[i] - lbs[i]) as f64).max(1e-30)) as f32));
                        }
                        st.checked += 1;
                        if sc < lbs[i] as f64 - 1e-12 || sc > ubs[i] as f64 + 1e-12 {
                            if l < ndl { st.viol_det += 1 } else { st.viol_rand += 1 }
                        }
                        if l >= ndl && sds[i] > 0.0 {
                            let zz = ((sc - es[i] as f64).abs() - hs[i] as f64) / sds[i] as f64;
                            if zz > st.max_sd {
                                st.max_sd = zz;
                            }
                        }
                    }
                }
                if verify && l >= ndl {
                    let mut dg = DUMP.lock().unwrap();
                    if let Some(f) = dg.as_mut() {
                        use std::io::Write;
                        let es = arr(est);
                        let (hs, sds) = (arr(hn), arr(sd));
                        let tag = DUMP_TAG.load(std::sync::atomic::Ordering::Relaxed);
                        for i in 0..16 {
                            if hm >> i & 1 == 0 {
                                continue;
                            }
                            let k = o + i;
                            let mut r = [0f32; 24];
                            r[0] = f32::from_bits(tag);
                            r[1] = f32::from_bits((c.r0 + sv.idx[k] as usize) as u32);
                            r[2] = lr as f32;
                            r[3] = t as f32;
                            r[4] = (sv.truth[k] - t) as f32;
                            r[5] = (es[i] as f64 - t) as f32;
                            r[6] = hs[i];
                            r[7] = sds[i];
                            for j in 0..J {
                                let nd = cq.nd[j];
                                r[8 + 4 * j] = if gp.rates[lr][j] > 0.0 { 1.0 } else { 0.0 };
                                r[9 + 4 * j] = if gp.rates[lr][j] > 0.0 { (sv.var[j][k] * (gp.nb[j] - 1) as f32).sqrt() } else { 0.0 };
                                r[10 + 4 * j] = sv.yh[j][k] * nd;
                                r[11 + 4 * j] = if gp.rates[lr][j] > 0.0 { sv.kap[j][k] * sv.aj[j][k] } else { 0.0 };
                            }
                            let b: Vec<u8> = r.iter().flat_map(|x| x.to_le_bytes()).collect();
                            f.write_all(&b).unwrap();
                        }
                    }
                }
                if interval && l == stop {
                    if let Some(iv) = out.iv.as_deref_mut() {
                        let (lbs, ubs) = (arr(lb), arr(ub));
                        for i in 0..16 {
                            if hm >> i & 1 == 1 {
                                iv.push(((c.r0 + sv.idx[o + i] as usize) as u32, lbs[i], ubs[i], l as u8));
                            }
                        }
                    }
                    continue;
                }
                let inm = _mm512_cmp_ps_mask::<_CMP_GE_OQ>(lb, _mm512_set1_ps(tin)) & hm;
                let outm = _mm512_cmp_ps_mask::<_CMP_LT_OQ>(ub, _mm512_set1_ps(tout)) & hm;
                if verify && l < ndl {
                    let sh = 16 * h;
                    check_det(ix, ci, cq, l, t, sv, k0, sp, (hm as u32) << sh, (inm as u32) << sh, (outm as u32) << sh, st);
                }
                if dnodec {
                    keep[h] = hm;
                    continue;
                }
                if sweep {
                    st.dec_in[l] += inm.count_ones() as u64;
                    st.dec_out[l] += outm.count_ones() as u64;
                    keep[h] = hm;
                    continue;
                }
                if inm != 0 {
                    st.dec_in[l] += inm.count_ones() as u64;
                    push_rows(out.rows_in, sv.idx.as_ptr().add(o), inm, c.r0 as u32);
                    if let Some(iv) = out.iv.as_deref_mut() {
                        let (lbs, ubs) = (arr(lb), arr(ub));
                        for i in 0..16 {
                            if inm >> i & 1 == 1 {
                                iv.push(((c.r0 + sv.idx[o + i] as usize) as u32, lbs[i], ubs[i], l as u8));
                            }
                        }
                    }
                }
                st.dec_out[l] += outm.count_ones() as u64;
                keep[h] = hm & !(inm | outm);
            }
            let _ = (lbh, ubh);
            st.cyc[P_BOUNDS] += tick() - t2;
            }
            if interval && l == stop {
                continue;
            }
            let tc = tick();
            if aligned {
                // decided lanes become holes
                for h in 0..2 {
                    let hm: u16 = (act >> (16 * h)) as u16;
                    let gone = hm & !keep[h];
                    if gone != 0 {
                        _mm512_mask_storeu_epi32(sv.idx.as_mut_ptr().add(k0 + 16 * h) as *mut _, gone, _mm512_set1_epi32(-1));
                    }
                    kept_tot += keep[h].count_ones() as usize;
                }
                st.cyc[P_COMPACT] += tick() - tc;
                continue;
            }
            // compact the survivors' state (writes never pass the block being read)
            for h in 0..2 {
                let m = keep[h];
                if m == 0 {
                    continue;
                }
                let o = k0 + 16 * h;
                let w = wpos;
                if w == o && m == 0xffff {
                    wpos += 16;
                    continue;
                }
                compress_store_epi32(sv.idx.as_mut_ptr().add(w) as *mut i32, m, _mm512_loadu_si512(sv.idx.as_ptr().add(o) as *const _));
                // after the last level read, only the slots are read
                if l < ndl && l + 1 < nrun {
                    cs(&mut sv.s, w, m, o);
                    cs(&mut sv.mr, w, m, o);
                    compact_det(sv, intm && l < nint, lazy, verify, w, m, o);
                }
                compact_rand(sv, w, m, o, need);
                if verify {
                    let mut k = w;
                    for i in 0..16 {
                        if m >> i & 1 == 1 {
                            sv.truth[k] = sv.truth[o + i];
                            k += 1;
                        }
                    }
                }
                wpos += m.count_ones() as usize;
            }
            st.cyc[P_COMPACT] += tick() - tc;
        }
        if l == stop {
            st.lcyc[l] += _rdtsc() - tl0;
            st.cyc[P_RUNCL] += tick() - ti;
            return;
        }
        let tc = tick();
        live = if aligned { kept_tot } else { wpos };
        if aligned {
            if kept_tot == 0 {
                nsurv = 0;
            } else if l + 1 < nrun && (kept_tot as f32) < nsurv as f32 * occ((l + 1).min(nl - 1)) {
                // occupancy fell: compact once, then re-pack from here on
                let mut w = 0;
                let mut o = 0;
                while o < nsurv {
                    let iv = _mm512_loadu_si512(sv.idx.as_ptr().add(o) as *const _);
                    let m = !_mm512_cmpeq_epi32_mask(iv, _mm512_set1_epi32(-1));
                    if m != 0 {
                        compress_store_epi32(sv.idx.as_mut_ptr().add(w) as *mut i32, m, iv);
                        if l < ndl {
                            cs(&mut sv.s, w, m, o);
                            cs(&mut sv.mr, w, m, o);
                            compact_det(sv, intm && l < nint, lazy, verify, w, m, o);
                        }
                        compact_rand(sv, w, m, o, need);
                        if verify {
                            let mut kk = w;
                            for i in 0..16 {
                                if m >> i & 1 == 1 {
                                    sv.truth[kk] = sv.truth[o + i];
                                    kk += 1;
                                }
                            }
                        }
                        w += m.count_ones() as usize;
                    }
                    o += 16;
                }
                nsurv = w;
                aligned = false;
                for k in nsurv..(nsurv + BLK).min(sv.idx.len()) {
                    sv.idx[k] = u32::MAX;
                }
            }
        } else {
            nsurv = wpos;
            for k in nsurv..(nsurv + BLK).min(sv.idx.len()) {
                sv.idx[k] = u32::MAX;
            }
        }
        st.cyc[P_COMPACT] += tick() - tc;
        st.lcyc[l] += _rdtsc() - tl0;
        let _ = nr;
        if let Some(g) = gate.filter(|_| l + 1 == ndl) {
            let entered = g.enters(live, c.r1 - c.r0);
            out.gated = Some(Gated { live, entered });
            if !entered {
                nrun = ndl;
                break;
            }
        }
    }
    let mut np = 0;
    for k in 0..nsurv {
        if sv.idx[k] != u32::MAX {
            out.pend.push((c.r0 + sv.idx[k] as usize) as u32);
            np += 1;
        }
    }
    st.enter[nrun] += np;
    st.cyc[P_RUNCL] += tick() - ti;
}

/// The occupancy of slots held in place (with holes) below which they are compacted before each level, from timings on
/// this index's largest cluster: a level of one block in place, against one assembled from two source blocks at half
/// occupancy plus the compaction of the survivors' state. In place, every live item costs the block's decode over the
/// occupancy f; gathered, the gather and decode of a full block plus its compaction. Compacting pays when f is below
/// their ratio. The decisions' cost per block is the same either way and is left out.
pub fn calibrate_repack(ix: &Index2) -> Vec<f32> {
    let ci = (0..ix.k()).max_by_key(|&c| ix.cl[c].nblk).unwrap();
    let c = &ix.cl[ci];
    let gp = &ix.groups[c.g];
    let ndl = ix.meta.ndl();
    let nb = c.nblk & !1;
    let mut out = Vec::new();
    // the least of 9 short windows: interference (another process, an interrupt) only adds time, so the least is the
    // steadiest estimate of the work itself (one 2 ms window gave an outlier now and then, 0.77 against 0.13 to 0.18)
    let time = |f: &mut dyn FnMut()| -> f64 {
        f();
        (0..9).map(|_| {
            let t = Timer::new();
            let mut reps = 0;
            while t.ms() < 0.25 {
                f();
                reps += 1;
            }
            t.ms() * 1e6 / reps as f64
        }).fold(f64::INFINITY, f64::min)
    };
    for l in 0..ix.meta.nl() {
        let lp = &gp.levels[l];
        let mut lut = LevelLut::default();
        lut.hi = vec![1; lp.units * 16];
        lut.lo = vec![1; lp.units * 16];
        let mut g0 = 0;
        for p in &lp.parts {
            lut.parts.push(PartLut { j: p.j, g0, groups: p.units() / 4, off: 0.0, scale: 1.0, err: 0.0 });
            g0 += p.units() / 4;
        }
        let (units, srows) = (lp.units, lp.srows);
        let cbase = unsafe { ix.lcode[l].as_ptr().add(ix.coff[l][ci]) };
        let sbase = unsafe { ix.lscal[l].as_ptr().add(ix.soff[l][ci]) };
        let decode = |cp: *const u8| unsafe {
            let mut acc = _mm512_setzero_ps();
            for pl in &lut.parts {
                let (a, b) = part_sums2(cp.add(pl.g0 * 64), lut.hi.as_ptr().add(pl.g0 * 64), lut.lo.as_ptr().add(pl.g0 * 64), pl.groups);
                acc = _mm512_add_ps(acc, _mm512_add_ps(a, b));
            }
            std::hint::black_box(arr(acc));
        };
        let t_ip = time(&mut || {
            for b in 0..nb {
                decode(unsafe { cbase.add(b * units * 16) });
            }
        }) / nb as f64;
        let (mut tmp, mut stmp) = (vec![0u8; units * 16 + 64], vec![0u8; srows * 16 + 64]);
        let mut g = Gather::new();
        let t_pk = time(&mut || unsafe {
            for d in 0..nb / 2 {
                let lanes: [u32; 32] = core::array::from_fn(|i| (64 * d + 2 * i) as u32);
                plan_gather(&lanes, &mut g);
                gather_rows(&g, cbase, units, tmp.as_mut_ptr());
                gather_rows(&g, sbase, srows, stmp.as_mut_ptr());
                decode(tmp.as_ptr());
            }
        }) / (nb / 2) as f64;
        // the survivors' state: 6 integer rows on the integer deterministic levels, 3 + 4 J float arrays after
        let narr = if l < ndl { 4 } else { 3 + 4 * J };
        let mut st = vec![vec![0f32; 64 * nb + 32]; narr];
        let t_c = time(&mut || unsafe {
            let mut w = 0;
            for o in (0..32 * nb).step_by(16) {
                for v in st.iter_mut() {
                    cs(v, w, 0x5555, o);
                }
                w += 8;
            }
        }) / (16 * nb) as f64;
        out.push((t_ip / (t_pk + 32.0 * t_c)).clamp(0.05, 0.95) as f32);
    }
    out
}

// ---------------- the threshold query with the planner ----------------

#[derive(Clone, Copy, Debug)]
pub enum PlanMode {
    /// The rule (vectors in memory) or the cost model (vectors on file, their reads priced): see `plan2`.
    Auto,
    /// Every cluster the support table leaves open is cut and run on the index path.
    Index,
    /// Every cluster the support table leaves open is cut and its candidates decided from their full vectors.
    Flat,
    /// Every query scans the visible set (every row without one); for experiments.
    Scan,
}

/// The planner's choices. Under `Auto` the planner prices each path in microseconds and takes the cheapest: a scan of
/// the visible set, or per cluster the support table's verdict, its visible rows scored directly, or its cut followed
/// by the index path or by its candidates' stored vectors (`plan2_priced`). In memory (reads not priced,
/// `disk::ReadPolicy::priced` unset; vectors mapped from a file that are not resident count as in memory too) the
/// prices are `cost`'s, the constants `adaptive::measure` times on the index, or `adaptive::FIXED` without them; with
/// the full vectors on file and their reads priced, the reads are priced by `io_us` and `io_gbps`, timed once per
/// machine and device (`disk_constants`), and the compute by the fixed `COSTS`.
#[derive(Clone, Copy, Debug)]
pub struct Plan {
    pub mode: PlanMode,
    /// The prices in memory (`adaptive::Measured`, timed on this index by `adaptive::measured_constants`); None:
    /// `adaptive::FIXED`.
    pub cost: Option<super::adaptive::Measured>,
    pub int_det: bool,     // threshold queries decide the deterministic levels on the integer path
    pub gtab: bool,        // tables per (group, level), combined per cluster with the centre's stored tables
    pub repack: bool,      // per-level occupancy thresholds for compacting survivors held in place (Index2::repack)
    pub repack_mul: f32,   // their factor: the decisions' cost per block, which the timing leaves out, raises them
    pub tol: f64,          // the tolerance d: an item whose lower bound reaches t - d is taken in (0: exact)
    pub pscan: bool,       // a scan of the visible set copies their vectors into a buffer, a block at a time, and scans that
    // Full vectors on file with their reads priced: one read with QD reads in flight, per read (us), and the bandwidth
    // of large reads (GB/s). `Plan::default`'s are placeholders from another machine: where reads are priced, take
    // this machine's from `disk_constants` (or a plan file); `v2::open` does not, since pricing is set after the open.
    pub io_us: f64,
    pub io_gbps: f64,
    /// Threshold queries decide at deterministic level l only when bit l is set (u32::MAX: every level); None: the
    /// index's own choice (`Meta2::ddec`, from `BuildOptions::ddec`). A per-query choice: plans with different values
    /// run on one opened index. `Plan::check` refuses a level the index does not have.
    pub ddec: Option<u32>,
    /// Threshold queries read the randomised levels (the default). Off, the rows the deterministic levels leave are
    /// decided from their full vectors and no group is rotated: every decision is then deterministic (eps = 0).
    pub rand: bool,
}
impl Default for Plan {
    fn default() -> Self {
        Plan { mode: PlanMode::Auto, cost: None, int_det: true, gtab: true, repack: true, repack_mul: 1.0, tol: 0.0, pscan: false, io_us: 5.7, io_gbps: 3.3, ddec: None, rand: true }
    }
}

/// The compute costs of the cost model for vectors on file, and of `knn2_fast`'s choice per cluster, in microseconds on
/// one thread: fixed, as timed on 1M BioCLIP-2 (n = 768, AVX-512) by the calibration this planner replaced. With the
/// vectors on file the reads (`Plan::io_us`, `io_gbps`, timed per machine) dominate them.
#[derive(Clone, Copy, Debug)]
pub struct Costs {
    pub full_us: f64,  // exact decision from a full vector, per candidate
    pub item_us0: f64, // index path per candidate: item_us0 + item_us1 * d
    pub item_us1: f64,
    pub cl_us0: f64,   // index path per cluster (setup and tables): cl_us0 + cl_us1 * d
    pub cl_us1: f64,
    pub grp_us: f64,   // index path per group (exact basis product, rotated weights)
    pub scan_us: f64,  // scan of a visible set's rows, scattered over the index, per visible item
    pub cscan_us: f64, // scan of rows in order (every row of an index), per row
    pub anc_us: f64,   // the search for the query's nearest anchor, per query
    pub dir_us: f64,   // a cluster scored directly from its visible rows, per cluster (beyond its rows at scan cost)
    pub cut_us: f64,   // cluster cut and sorted range, per cluster holding a visible item
    pub seed_us: f64,  // exact k-NN's seed from the levels (`seed2`, as with priced reads), the anchor search included, per query: 1.18-1.45 ms at k 10 and 100, the lower end
}
pub const COSTS: Costs = Costs { full_us: 0.19, item_us0: 0.0133, item_us1: 0.053, cl_us0: 2.67, cl_us1: 13.3, grp_us: 93.0, scan_us: 0.19, cscan_us: 0.18, anc_us: 430.0, dir_us: 1.08, cut_us: 2.45, seed_us: 1140.0 };
impl Costs {
    /// Modelled index-path cost of one cluster with `ncand` candidates (group setup not included). d is the fraction
    /// of the visible items of opened clusters that the cut and the sorted range leave undecided.
    pub fn index_us(&self, ncand: usize, d: f64) -> f64 {
        ncand as f64 * (self.item_us0 + self.item_us1 * d) + self.cl_us0 + self.cl_us1 * d
    }
    /// Modelled cost of a scan, per row: of a visible set's rows (`filtered`), or of every row in order.
    pub fn scan_cost_us(&self, filtered: bool) -> f64 {
        if filtered { self.scan_us } else { self.cscan_us }
    }
}

impl Plan {
    /// This plan's choices against the index `ix`: an error when its prices could not price a query
    /// (`adaptive::Measured::check`) or `ddec` names a deterministic level beyond `ix`'s.
    pub fn check(&self, ix: &Index2) -> Result<(), String> {
        if let Some(m) = self.cost {
            m.check().map_err(|e| format!("the plan's prices: {e}"))?;
        }
        match self.ddec {
            Some(d) if d != u32::MAX && d >> ix.meta.ndl() != 0 => {
                Err(format!("ddec {d:#b} names a deterministic level beyond this index's {} (levels 0 to {})", ix.meta.ndl(), ix.meta.ndl() - 1))
            }
            _ => Ok(()),
        }
    }
    /// The planner's disk constants as `name=value` lines.
    pub fn to_kv(&self) -> String {
        format!("io_us={}\nio_gbps={}\n", self.io_us, self.io_gbps)
    }
    /// `base` with the constants of `name=value` lines (as `to_kv` writes them); an error names a line that is not one,
    /// or a value that is not a number above 0.
    pub fn from_kv(base: Plan, text: &str) -> Result<Plan, String> {
        let mut p = base;
        for line in text.lines().filter(|l| !l.trim().is_empty()) {
            let (k, v) = line.split_once('=').ok_or_else(|| format!("plan line {line:?} is not name=value"))?;
            let (k, v) = (k.trim(), v.trim());
            let num = || match v.parse::<f64>() {
                Ok(x) if x.is_finite() && x > 0.0 => Ok(x),
                _ => Err(format!("{k}={v}: the disk constant is a number above 0")),
            };
            match k {
                "io_us" => p.io_us = num()?,
                "io_gbps" => p.io_gbps = num()?,
                k => return Err(format!("{k}={v} is not a plan constant (io_us, io_gbps); the planner's compute prices are timed on the index and cached in its directory (compute-constants.txt), not given in a plan file")),
            }
        }
        Ok(p)
    }
    /// Whether `name=value` lines (as `to_kv` writes them) give both disk constants, so that none need be timed.
    pub fn kv_gives_disk(text: &str) -> bool {
        let has = |name: &str| text.lines().any(|l| l.split_once('=').is_some_and(|(k, _)| k.trim() == name));
        has("io_us") && has("io_gbps")
    }

    /// Full vectors on disk: rows this many bytes apart or closer are read with one read, the gap included, because
    /// reading the gap costs less than another read.
    pub fn io_gap(&self) -> usize {
        (self.io_us * self.io_gbps * 1e3) as usize
    }

    /// Modelled cost of reading `ncand` full vectors (of `rb` bytes) lying in a span of `span` rows from file: one read
    /// each, or the span in one sequential read when that is cheaper.
    pub fn disk_us(&self, ncand: usize, span: usize, rb: usize) -> f64 {
        if ncand == 0 {
            return 0.0;
        }
        (ncand as f64 * self.io_us).min(self.io_us + (span * rb) as f64 / (self.io_gbps * 1e3))
    }

    /// The disk constants (io_us, io_gbps) timed through the reader on `ix`'s full-vector file, from an empty cache:
    /// `io_us` from 4,096 single rows spread over the file, `io_gbps` from 32 MiB of consecutive rows, each the fastest
    /// of three timings. The file's pages are dropped from the cache before each and after (`disk::Rows::evict`), so
    /// timing leaves the vectors file out of the page cache: the first queries after it read their vectors from the
    /// device. None in memory, when the rows are not read through io_uring (`disk::ReadPolicy::uring`), or when no
    /// io_uring can be set up here.
    pub fn calibrate_disk(ix: &Index2) -> Option<(f64, f64)> {
        let rows = ix.own_rows()?;
        let n = ix.n();
        let time1 = |sel: Vec<u32>, gap: usize| -> Option<(f64, u64)> {
            rows.evict();
            let mut rd = super::disk::Reader::<()>::new(rows, n, gap)?;
            let tm = Timer::new();
            rd.push((), sel);
            let b = rd.pop().unwrap();
            let el = tm.ms() * 1e3;
            std::hint::black_box(b.row(0, n)[0]);
            rd.recycle(b);
            Some((el, rd.bytes))
        };
        let time = |sel: Vec<u32>, gap: usize| -> Option<(f64, u64)> {
            (0..3).map(|_| time1(sel.clone(), gap)).try_fold((f64::MAX, 0), |a, x| x.map(|x| if x.0 < a.0 { x } else { a }))
        };
        const NR: usize = 4096;
        let spread: Vec<u32> = (0..NR).map(|i| ((i as u64 * 2 + 1) * ix.nrows as u64 / (2 * NR as u64)) as u32).collect();
        let (t_rand, _) = time(spread, 0)?;
        let nseq = ((32usize << 20) / (2 * n)).min(ix.nrows);
        let (t_seq, bytes) = time((0..nseq as u32).collect(), usize::MAX / 2)?;
        rows.evict();
        Some((t_rand / NR as f64, bytes as f64 / t_seq / 1e3))
    }

    /// Exact k-NN for the `kk` best on `ix`, before anything is read: a scan of the visible set (every row without one)
    /// when it costs no more than the seed with every cluster holding a visible row at the cheaper of its rows and its
    /// cut (`Prices::floor`; always under `Scan`, never under `Index` or `Flat`).
    pub fn scan_first(&self, ix: &Index2, vis: Option<&Vis2>, kk: usize) -> bool {
        match self.mode {
            PlanMode::Scan => true,
            PlanMode::Auto => self.with_prices(ix, vis, |p| p.scan_first(ix, p.seed(kk))),
            _ => false,
        }
    }

    /// The exact threshold query on `ix` scans the visible set (every row without one) before anything else: always
    /// under `Scan`; under `Auto` when the scan costs no more than the anchor search with every cluster holding a
    /// visible row at the cheaper of its rows and its cut (`Prices::floor`); never under `Index` or `Flat`.
    pub fn threshold_scans_first(&self, ix: &Index2, vis: Option<&Vis2>) -> bool {
        match self.mode {
            PlanMode::Scan => true,
            PlanMode::Auto => self.with_prices(ix, vis, |p| p.scan_first(ix, p.anchor())),
            _ => false,
        }
    }

    /// `f` of the prices this plan's `Auto` charges on `ix` under `vis`: the disk planner's where `ix`'s own rows are
    /// on file with their reads priced, else the measured ones in memory (`cost`, else `adaptive::FIXED`).
    pub(super) fn with_prices<R>(&self, ix: &Index2, vis: Option<&Vis2>, f: impl FnOnce(&dyn Prices) -> R) -> R {
        if reads_priced(ix) {
            f(&DiskPrices::new(ix, vis, *self))
        } else {
            f(&MemPrices::new(ix, vis, self.cost.unwrap_or(super::adaptive::FIXED), self.rand))
        }
    }
}

/// What `plan2_priced` charges for a query's paths, in microseconds on one thread.
pub(super) trait Prices {
    /// The visible rows of cluster ci (every row without a visible set).
    fn nv(&self, ci: usize) -> usize;
    /// One visible row of cluster ci read and scored, by a scan or directly.
    fn row(&self, ci: usize) -> f64;
    /// The least and the most `row` can be.
    fn row_range(&self) -> (f64, f64);
    /// A cluster scored directly, beyond its rows.
    fn dir(&self) -> f64;
    /// A cluster's cut and sorted range.
    fn cut(&self) -> f64;
    /// The search for the query's nearest anchor.
    fn anchor(&self) -> f64;
    /// Exact k-NN's seed for the k best, the anchor search included.
    fn seed(&self, kk: usize) -> f64;
    /// Cluster ci on the index path beyond its cut, with `nc` candidates; d is the share of the open clusters'
    /// visible rows the cut leaves.
    fn index(&self, ci: usize, nc: usize, d: f64) -> f64;
    /// Cluster ci's `nc` candidates, lying in a span of `span` rows, decided from their stored vectors beyond its cut.
    fn full(&self, ci: usize, nc: usize, span: usize) -> f64;
    /// A group's setup for the index path.
    fn group(&self) -> f64;
    /// Cluster ci's visible rows as part of a scan of the visible set.
    fn scan(&self, ci: usize) -> f64 {
        self.row(ci) * self.nv(ci) as f64
    }
    /// Cluster ci's visible rows scored directly, without a cut.
    fn direct(&self, ci: usize) -> f64 {
        self.dir() + self.scan(ci)
    }
    /// The least a cluster holding a visible row costs unless the support table decides it: the cheaper of its rows
    /// and its cut.
    fn floor(&self, ci: usize) -> f64 {
        self.cut().min(self.direct(ci))
    }
    /// Whether a scan costs no more than `fixed` and every cluster holding a visible row at its `floor`, or no more
    /// than cutting every such cluster. Bounds on the rows' price (`row_range`) decide first, in one pass over the
    /// clusters' visible counts; each cluster's own price only where they do not.
    fn scan_first(&self, ix: &Index2, fixed: f64) -> bool {
        let (lo, hi) = self.row_range();
        let (cut, dir) = (self.cut(), self.dir());
        let (mut live, mut nvis, mut floor_lo) = (0usize, 0usize, 0f64);
        for ci in 0..ix.k() {
            let nv = self.nv(ci);
            if nv > 0 {
                live += 1;
                nvis += nv;
                floor_lo += cut.min(dir + lo * nv as f64);
            }
        }
        let (most, least, cuts) = (nvis as f64 * hi, nvis as f64 * lo, live as f64 * cut);
        if most <= cuts || most <= fixed + floor_lo {
            return true;
        }
        if least > fixed + cuts {
            return false;
        }
        let (mut scan, mut floor) = (0f64, 0f64);
        for ci in (0..ix.k()).filter(|&ci| self.nv(ci) > 0) {
            let r = self.scan(ci);
            scan += r;
            floor += cut.min(dir + r);
        }
        scan <= cuts || scan <= fixed + floor
    }
}

/// The prices with the full vectors on file and their reads priced: the compute at the fixed `COSTS`, the reads at
/// the plan's `io_us` and `io_gbps`. A row scored directly or by a scan is scattered under a visible set and in order
/// without one, and is read in order.
pub(super) struct DiskPrices<'a> {
    ix: &'a Index2,
    vis: Option<&'a Vis2>,
    pl: Plan,
    row_us: f64,
    full_us: f64,
    rb: usize,
}

impl<'a> DiskPrices<'a> {
    pub(super) fn new(ix: &'a Index2, vis: Option<&'a Vis2>, pl: Plan) -> DiskPrices<'a> {
        let rb = 2 * ix.n();
        let row_us = COSTS.scan_cost_us(vis.is_some()) + rb as f64 / (pl.io_gbps * 1e3);
        // a candidate's vector read: scattered over the index under a visible set, like a scan's
        let full_us = if vis.is_some() { COSTS.full_us.max(COSTS.scan_us) } else { COSTS.full_us };
        DiskPrices { ix, vis, pl, row_us, full_us, rb }
    }
}

impl Prices for DiskPrices<'_> {
    fn nv(&self, ci: usize) -> usize {
        visible_in(self.ix, self.vis, ci)
    }
    fn row(&self, _ci: usize) -> f64 {
        self.row_us
    }
    fn row_range(&self) -> (f64, f64) {
        (self.row_us, self.row_us)
    }
    fn dir(&self) -> f64 {
        COSTS.dir_us
    }
    fn cut(&self) -> f64 {
        COSTS.cut_us
    }
    fn anchor(&self) -> f64 {
        COSTS.anc_us
    }
    fn seed(&self, kk: usize) -> f64 {
        // timed at k 10, its 2k + 8 exact products growing with k
        COSTS.seed_us + (2 * kk.saturating_sub(10)) as f64 * COSTS.full_us
    }
    fn index(&self, _ci: usize, nc: usize, d: f64) -> f64 {
        COSTS.index_us(nc, d)
    }
    fn full(&self, _ci: usize, nc: usize, span: usize) -> f64 {
        nc as f64 * self.full_us + self.pl.disk_us(nc, span, self.rb)
    }
    fn group(&self) -> f64 {
        COSTS.grp_us
    }
}

/// The prices in memory, from measured constants (`adaptive::Measured`): each cluster's rows at its own visible share
/// (`Measured::row_at_share`), or from the cache where the visible set fits in it (`crow_us`); the cut and the index
/// path as the exact query makes them (`xcut_us`, `xcl_us` and `xcut_row_us` at the cluster's visible share); a group's
/// setup, with its rotations where the plan reads the randomised levels (`Plan::rand`).
pub(super) struct MemPrices<'a> {
    ix: &'a Index2,
    vis: Option<&'a Vis2>,
    m: super::adaptive::Measured,
    /// whether the threshold query reads the randomised levels (`Plan::rand`), for which a group is also rotated
    rand: bool,
    /// whether the visible rows' stored vectors fit in half the last-level cache (`cache_bytes`), where a query's reads
    /// of them find them from the earlier queries on the set: priced at `crow_us`
    cached: bool,
    /// per cluster holding a visible row, a row read directly and a candidate on the index path at its visible share,
    /// found on first use
    at_share: OnceLock<Vec<(f64, f64)>>,
}

impl<'a> MemPrices<'a> {
    pub(super) fn new(ix: &'a Index2, vis: Option<&'a Vis2>, m: super::adaptive::Measured, rand: bool) -> MemPrices<'a> {
        let bytes = vis.map_or(ix.nrows, |v| v.rows.len()) * 2 * ix.n();
        MemPrices { ix, vis, m, rand, cached: 2 * bytes <= cache_bytes(), at_share: OnceLock::new() }
    }
    fn rows(&self, ci: usize) -> usize {
        self.ix.cl[ci].r1 - self.ix.cl[ci].r0
    }
    fn at_share(&self, ci: usize) -> (f64, f64) {
        self.at_share.get_or_init(|| (0..self.ix.k()).map(|c| {
            let (nv, rows) = (self.nv(c), self.rows(c));
            if nv == 0 {
                return (0.0, 0.0);
            }
            let row = if self.cached { self.m.crow_us } else { super::adaptive::Measured::row_at_share(&self.m.row_us, nv, rows) };
            (row, super::adaptive::Measured::row_at_share(&self.m.xcut_row_us, nv, rows))
        }).collect())[ci]
    }
}

impl Prices for MemPrices<'_> {
    fn nv(&self, ci: usize) -> usize {
        visible_in(self.ix, self.vis, ci)
    }
    fn row(&self, ci: usize) -> f64 {
        self.at_share(ci).0
    }
    fn row_range(&self) -> (f64, f64) {
        if self.cached {
            return (self.m.crow_us, self.m.crow_us);
        }
        self.m.row_us.iter().fold((f64::INFINITY, 0f64), |(lo, hi), &r| (lo.min(r), hi.max(r)))
    }
    fn dir(&self) -> f64 {
        self.m.dir_us
    }
    fn cut(&self) -> f64 {
        self.m.xcut_us
    }
    fn anchor(&self) -> f64 {
        self.m.anc_us
    }
    fn seed(&self, kk: usize) -> f64 {
        // timed at k 10; past `SEED_ROWS` the rows read grow as 4 k
        self.m.seed_us + (4 * kk).saturating_sub(SEED_ROWS) as f64 * self.m.row_us[0]
    }
    fn index(&self, ci: usize, nc: usize, _d: f64) -> f64 {
        if nc == 0 { 0.0 } else { self.m.xcl_us + self.at_share(ci).1 * nc as f64 }
    }
    fn full(&self, ci: usize, nc: usize, _span: usize) -> f64 {
        if nc == 0 { 0.0 } else { self.m.dir_us + self.row(ci) * nc as f64 }
    }
    fn group(&self) -> f64 {
        self.m.grp_us + if self.rand { self.m.rot_us } else { 0.0 }
    }
}

/// The last-level cache's size in bytes on this machine (the largest level sysfs lists for CPU 0), else 8 MiB.
pub fn cache_bytes() -> usize {
    static BYTES: OnceLock<usize> = OnceLock::new();
    *BYTES.get_or_init(|| {
        let size = |i: usize| -> Option<(u32, usize)> {
            let d = format!("/sys/devices/system/cpu/cpu0/cache/index{i}");
            let level = std::fs::read_to_string(format!("{d}/level")).ok()?.trim().parse().ok()?;
            let s = std::fs::read_to_string(format!("{d}/size")).ok()?;
            let s = s.trim();
            let (num, mul) = match s.strip_suffix('K') {
                Some(x) => (x, 1 << 10),
                None => s.strip_suffix('M').map_or((s, 1), |x| (x, 1 << 20)),
            };
            Some((level, num.parse::<usize>().ok()? * mul))
        };
        (0..8).filter_map(size).max().map_or(8 << 20, |x| x.1)
    })
}

/// The disk-constant cache's file in an index directory.
pub const DISK_CACHE: &str = "disk-constants.txt";
/// The version of the disk-constant cache's key: changed when the timing or the key changes, so older caches are timed
/// again.
pub const DISK_KEY_VERSION: u32 = 2;

/// The machine (/etc/machine-id, else the host name) and the CPU (its model name, or on machines whose /proc/cpuinfo
/// has none, such as aarch64, its implementer, part, variant and revision), as cache keys name them.
pub fn machine_and_cpu() -> (String, String) {
    let clean = |s: &str| s.split_whitespace().collect::<Vec<_>>().join(" ");
    let read = |p: &str| std::fs::read_to_string(p).ok().map(|s| clean(&s)).filter(|s| !s.is_empty());
    let machine = read("/etc/machine-id").map(|m| format!("id {m}")).or_else(|| read("/proc/sys/kernel/hostname").map(|h| format!("host {h}"))).unwrap_or_else(|| "unknown".into());
    let info = std::fs::read_to_string("/proc/cpuinfo").unwrap_or_default();
    let field = |name: &str| info.lines().find(|l| l.split(':').next().is_some_and(|k| k.trim() == name)).and_then(|l| l.split_once(':')).map(|x| clean(x.1)).filter(|v| !v.is_empty());
    let cpu = field("model name").or_else(|| {
        let parts: Vec<String> = ["CPU implementer", "CPU architecture", "CPU variant", "CPU part", "CPU revision"].iter().filter_map(|f| field(f).map(|v| format!("{} {v}", f.trim_start_matches("CPU ")))).collect();
        (!parts.is_empty()).then(|| parts.join(" "))
    }).or_else(|| field("Hardware")).or_else(|| field("Processor")).unwrap_or_else(|| "unknown".into());
    (machine, cpu)
}

/// The key the disk constants are cached under: the key's version; the machine (/etc/machine-id, else the host name);
/// the CPU (its model name, or on machines whose /proc/cpuinfo has none, such as aarch64, its implementer, part,
/// variant and revision); the device of the file `file` lies on (major:minor, its name, and the model and serial of
/// the device, or of the whole disk for a partition, where /sys gives them); the file system's type; and the read
/// policy the timing reads with (`policy`: reads in flight, the O_DIRECT and RWF_DONTCACHE thresholds). One line.
pub fn disk_key(file: &std::fs::File, policy: &super::disk::ReadPolicy) -> Result<String, String> {
    use std::os::unix::fs::MetadataExt;
    use std::os::unix::io::AsRawFd;
    use std::sync::atomic::Ordering::Relaxed;
    let clean = |s: &str| s.split_whitespace().collect::<Vec<_>>().join(" ");
    let read = |p: &str| std::fs::read_to_string(p).ok().map(|s| clean(&s)).filter(|s| !s.is_empty());
    let (machine, cpu) = machine_and_cpu();
    let dev = file.metadata().map_err(|e| format!("the vectors file: {e}"))?.dev();
    let (maj, min) = (libc::major(dev), libc::minor(dev));
    let sys = format!("/sys/dev/block/{maj}:{min}");
    let name = std::fs::read_to_string(format!("{sys}/uevent")).ok().and_then(|s| s.lines().find_map(|l| l.strip_prefix("DEVNAME=").map(|x| x.to_string())));
    // a partition's model and serial are its disk's
    let disk = if std::path::Path::new(&format!("{sys}/partition")).exists() {
        std::fs::canonicalize(&sys).ok().and_then(|p| p.parent().map(|q| q.to_string_lossy().into_owned())).unwrap_or(sys.clone())
    } else {
        sys.clone()
    };
    let model = read(&format!("{disk}/device/model"));
    let serial = read(&format!("{disk}/device/serial")).or_else(|| read(&format!("{disk}/serial")));
    let mut st: libc::statfs = unsafe { std::mem::zeroed() };
    let fs = if unsafe { libc::fstatfs(file.as_raw_fd(), &mut st) } == 0 { format!("{:#x}", st.f_type as u64) } else { "unknown".into() };
    let lim = |x: usize| if x == usize::MAX { "none".to_string() } else { x.to_string() };
    Ok(format!(
        "v{DISK_KEY_VERSION}; machine {machine}; cpu {cpu}; device {maj}:{min}{}{}{}; fs {fs}; read qd {} direct {} dontcache {}",
        name.map_or(String::new(), |n| format!(" ({n})")),
        model.map_or(String::new(), |m| format!(" model {m}")),
        serial.map_or(String::new(), |m| format!(" serial {m}")),
        policy.qd.load(Relaxed),
        lim(policy.direct_min.load(Relaxed)),
        lim(policy.dontcache_min.load(Relaxed)),
    ))
}

/// The disk constants cached at `path` under `key`, when it holds them.
fn read_disk_cache(path: &std::path::Path, key: &str) -> Result<(f64, f64), String> {
    let Ok(s) = std::fs::read_to_string(path) else { return Err(format!("no cache at {}", path.display())) };
    let get = |name: &str| s.lines().find_map(|l| l.strip_prefix(name).and_then(|v| v.strip_prefix('='))).map(|v| v.trim().to_string());
    let parsed = (|| {
        let (us, gb) = (get("io_us")?.parse::<f64>().ok()?, get("io_gbps")?.parse::<f64>().ok()?);
        (us.is_finite() && us > 0.0 && gb.is_finite() && gb > 0.0).then_some(())?;
        Some((get("key")?, us, gb))
    })();
    match parsed {
        Some((k, us, gb)) if k == key => Ok((us, gb)),
        Some((k, ..)) => Err(format!("{} was for another machine, device or read policy ({k})", path.display())),
        None => Err(format!("{} is not a cache of disk constants", path.display())),
    }
}

/// An exclusive lock (flock) on the file `path`, created if need be, held until the result is dropped; None when the
/// file cannot be created or locked.
pub(super) fn lock_file(path: &std::path::Path) -> Option<std::fs::File> {
    use std::os::unix::io::AsRawFd;
    let f = std::fs::OpenOptions::new().create(true).truncate(false).write(true).open(path).ok()?;
    (unsafe { libc::flock(f.as_raw_fd(), libc::LOCK_EX) } == 0).then_some(f)
}

/// Writes `text` to `path` through a temporary file of a name of its own (the process id and the time in nanoseconds)
/// in the same directory, synced, then renamed over `path`: a reader sees the old file or the new one, whole.
pub(super) fn write_atomic(path: &std::path::Path, text: &str) -> std::io::Result<()> {
    use std::io::Write;
    let ns = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_nanos());
    let name = path.file_name().map_or("cache".into(), |n| n.to_string_lossy().into_owned());
    let tmp = path.with_file_name(format!(".{name}.{}.{ns}.tmp", std::process::id()));
    let r = (|| {
        let mut f = std::fs::File::create(&tmp)?;
        f.write_all(text.as_bytes())?;
        f.sync_all()?;
        std::fs::rename(&tmp, path)
    })();
    if r.is_err() {
        let _ = std::fs::remove_file(&tmp);
    }
    r
}

/// The disk constants (io_us, io_gbps) cached at `path` under `key`, else `time()`'s, saved there under `key`; and
/// how they were found. A cache that is missing, unreadable or under another key is timed again, under an exclusive
/// lock on `path` with the extension `lock`, so that two opens do not time at once (each would skew the other's
/// timing): one that waited for the lock reads what the other saved. The cache is written whole (`write_atomic`). One
/// that cannot be locked or written is reported and the timed constants are used all the same. None when they could
/// be neither read nor timed.
pub fn cached_disk_constants(path: &std::path::Path, key: &str, time: impl FnOnce() -> Option<(f64, f64)>) -> (Option<(f64, f64)>, String) {
    cached_disk_constants_or(path, None, key, time)
}

/// `cached_disk_constants`, saving to `fallback` (the per-user cache) when `path`'s directory refuses the write
/// (permission, a read-only file system, not a directory), so that the next open reads them instead of timing again.
pub fn cached_disk_constants_or(path: &std::path::Path, fallback: Option<&std::path::Path>, key: &str, time: impl FnOnce() -> Option<(f64, f64)>) -> (Option<(f64, f64)>, String) {
    let why = match read_disk_cache(path, key) {
        Ok(c) => return (Some(c), format!("read from {} (key {key})", path.display())),
        Err(e) => e,
    };
    let lock = lock_file(&path.with_extension("lock"));
    // another open may have timed them while this one waited for the lock
    if lock.is_some() {
        if let Ok(c) = read_disk_cache(path, key) {
            return (Some(c), format!("read from {} (key {key}), saved by another open while this one waited", path.display()));
        }
    }
    let why = if why.starts_with("no cache") { format!("timed: {why}") } else { format!("timed again: {why}") };
    let why = if lock.is_none() { format!("{why} (not locked)") } else { why };
    let Some((us, gb)) = time() else { return (None, format!("{why}; but they cannot be timed here (no io_uring reader)")) };
    let text = format!("key={key}\nio_us={us}\nio_gbps={gb}\n");
    let why = match write_atomic(path, &text) {
        Ok(()) => format!("{why}; saved under key {key}"),
        Err(e) => match fallback.filter(|_| matches!(e.raw_os_error(), Some(libc::EACCES) | Some(libc::EPERM) | Some(libc::EROFS) | Some(libc::ENOTDIR))) {
            Some(f) => {
                if let Some(d) = f.parent() {
                    let _ = std::fs::create_dir_all(d);
                }
                match write_atomic(f, &text) {
                    Ok(()) => format!("{why}; not saved in {} ({e}), saved in {} under key {key}", path.display(), f.display()),
                    Err(e2) => format!("{why}; not saved ({e}; nor in {}: {e2})", f.display()),
                }
            }
            None => format!("{why}; not saved ({e})"),
        },
    };
    drop(lock);
    (Some((us, gb)), why)
}

/// FNV-1a, 64 bits: a hash that is the same in every build, for a cache file's name.
pub(super) fn fnv1a64(b: &[u8]) -> u64 {
    b.iter().fold(0xcbf29ce484222325u64, |h, &x| (h ^ x as u64).wrapping_mul(0x100000001b3))
}

/// The per-user cache directory for disk constants: $XDG_CACHE_HOME/liminal, else ~/.cache/liminal.
pub fn user_cache_dir() -> Option<std::path::PathBuf> {
    let base = std::env::var_os("XDG_CACHE_HOME").filter(|v| !v.is_empty()).map(std::path::PathBuf::from).or_else(|| std::env::var_os("HOME").filter(|v| !v.is_empty()).map(|h| std::path::PathBuf::from(h).join(".cache")))?;
    Some(base.join("liminal"))
}

/// The per-user cache file for disk constants under `key` in the directory `user`.
pub fn user_cache_file(user: &std::path::Path, key: &str) -> std::path::PathBuf {
    user.join(format!("disk-constants-{:016x}.txt", fnv1a64(key.as_bytes())))
}

/// Whether a file can be created in `dir`: a probe file created and removed (the permission that matters for the
/// cache's atomic write, which a lock file opened for writing does not show).
pub(super) fn dir_writable(dir: &std::path::Path) -> bool {
    let ns = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |d| d.as_nanos());
    let probe = dir.join(format!(".liminal-probe.{}.{ns}", std::process::id()));
    match std::fs::OpenOptions::new().write(true).create_new(true).open(&probe) {
        Ok(_) => {
            let _ = std::fs::remove_file(&probe);
            true
        }
        Err(_) => false,
    }
}

/// Where the disk constants under `key` are cached: `DISK_CACHE` in the index directory `dir`, unless it does not hold
/// them under `key` and either the per-user directory `user` (when given) does, or `dir` cannot be written (a
/// read-only index); then the per-user directory, in a file named by the key.
pub fn disk_cache_path(dir: &str, key: &str, user: Option<&std::path::Path>) -> std::path::PathBuf {
    let main = std::path::Path::new(dir).join(DISK_CACHE);
    match user {
        Some(u) if read_disk_cache(&main, key).is_err() => {
            let uf = user_cache_file(u, key);
            if read_disk_cache(&uf, key).is_ok() || !dir_writable(std::path::Path::new(dir)) {
                let _ = std::fs::create_dir_all(u);
                uf
            } else {
                main
            }
        }
        _ => main,
    }
}

/// Restores an atomic flag when dropped (also on a panic).
struct RestoreFlag<'a>(&'a std::sync::atomic::AtomicBool, bool);
impl Drop for RestoreFlag<'_> {
    fn drop(&mut self) {
        self.0.store(self.1, std::sync::atomic::Ordering::Relaxed);
    }
}

/// `base` with the disk constants of this machine and the device of `ix`'s vectors file: read from `DISK_CACHE` in
/// `dir` (the index directory), or timed (`Plan::calibrate_disk`, a few seconds, reading through io_uring whatever the
/// rows' policy, and leaving the vectors file out of the page cache) and saved there when it is missing or its key
/// differs (`disk_key`). Where `dir` cannot be written (a read-only index), the per-user cache (`user_cache_dir`) is
/// used instead, under a file named by the key. `base` unchanged when the vectors are not on file or cannot be timed;
/// never an error. Logged.
///
/// A library user who sets `disk::ReadPolicy::priced` calls this (or sets `Plan::io_us` and `io_gbps`): the plan's
/// own are `Plan::default`'s placeholders.
pub fn disk_constants(ix: &Index2, base: Plan, dir: &str, log: &mut dyn FnMut(String)) -> Plan {
    disk_constants_in(ix, base, dir, user_cache_dir().as_deref(), log)
}

/// `disk_constants` with the per-user cache directory `user` (None: none).
pub fn disk_constants_in(ix: &Index2, base: Plan, dir: &str, user: Option<&std::path::Path>, log: &mut dyn FnMut(String)) -> Plan {
    let Some(super::disk::Rows::Map { file, policy, .. }) = ix.own_rows() else { return base };
    let key = match disk_key(file, policy) {
        Ok(k) => k,
        Err(e) => {
            log(format!("[plan] disk constants not timed ({e}); io_us={} io_gbps={} as given", base.io_us, base.io_gbps));
            return base;
        }
    };
    let t = Timer::new();
    let path = disk_cache_path(dir, &key, user);
    // the index directory's cache, falling back to the per-user one when the index directory refuses the write
    let fallback = user.filter(|_| path == std::path::Path::new(dir).join(DISK_CACHE)).map(|u| user_cache_file(u, &key));
    let (got, why) = cached_disk_constants_or(&path, fallback.as_deref(), &key, || {
        let _restore = RestoreFlag(&policy.uring, policy.uring.swap(true, std::sync::atomic::Ordering::Relaxed));
        Plan::calibrate_disk(ix)
    });
    let p = got.map_or(base, |(io_us, io_gbps)| Plan { io_us, io_gbps, ..base });
    log(format!("[plan] disk constants io_us={:.3} io_gbps={:.3} (rows up to {} bytes apart read together): {why}, in {:.1}s", p.io_us, p.io_gbps, p.io_gap(), t.s()));
    p
}

pub struct Opts2<'a> {
    pub vis: Option<&'a Vis2>,
    pub verify: bool,
    pub want_iv: bool,
    pub plan: Plan,
}

#[derive(Default)]
pub struct ThrOut2 {
    pub rows: Vec<u32>,
    pub st: Stats,
    pub iv: Vec<(u32, f32, f32, u8)>,
    pub exact: Vec<(u32, f64)>,
    pub idx_clusters: u64,
    pub flat_clusters: u64,
    pub flat_items: u64,
    pub scanned: bool, // the visible set was scanned directly
    pub npow: u32,     // the index's guarantee N, as 2^npow (Meta2::npow)
}

const SCAN_ROWS: usize = 1024;
/// Scan chunks whose full vectors are requested ahead of the one being scanned (`--willneed`).
const SCAN_AHEAD: usize = 4;

/// Number of scan chunks over the visible rows (all rows when vis is None), SCAN_ROWS each.
fn scan_chunks(ix: &Index2, vis: Option<&Vis2>) -> usize {
    (vis.map_or(ix.nrows, |v| v.rows.len()) + SCAN_ROWS - 1) / SCAN_ROWS
}
/// Appends the visible rows of scan chunk `ch`, ascending.
fn scan_rows(ix: &Index2, vis: Option<&Vis2>, ch: usize, out: &mut Vec<u32>) {
    let nr = vis.map_or(ix.nrows, |v| v.rows.len());
    let (a, b) = (ch * SCAN_ROWS, ((ch + 1) * SCAN_ROWS).min(nr));
    match vis {
        None => out.extend(a as u32..b as u32),
        Some(v) => out.extend_from_slice(&v.rows[a..b]),
    }
}

/// Certified scan of the visible set (every row when vis is None): every visible row's full vector, exact near the
/// threshold.
pub fn scan_visible(ix: &Index2, pr: &Prep2, t: f64, vis: Option<&Vis2>, want_exact: bool, packed: bool) -> ThrOut2 {
    check_threshold(t);
    let nl = ix.meta.nl();
    let nch = scan_chunks(ix, vis);
    // every row's full vector on file: read through io_uring, each thread's chunks read while it decides the earlier
    // ones (a filtered scan's scattered rows are read faster by madvise(WILLNEED) on the mapping, and stay cached)
    let fr = match ix.own_rows() {
        Some(fr @ super::disk::Rows::Map { .. }) if vis.is_none() && !packed && fr.uring() => Some(fr),
        _ => None,
    };
    let parts: Vec<ThrOut2> = if let Some(fr) = fr {
        let decide = |acc: &mut ThrOut2, rd: &mut super::disk::Reader<()>| {
            let b = rd.pop().unwrap();
            assert!(ix.vrow.is_empty(), "a reader batch holds file rows, which are answer rows only on an index that reads its own vectors (Index2::own_rows)");
            decide_full_from(ix, pr, t, &b.rows, want_exact, acc, |k| b.row(k, ix.n()));
            rd.recycle(b);
        };
        (0..nch).into_par_iter().fold(
            // no reader where io_uring cannot be set up: the rows are read through the mapping
            || (ThrOut2 { st: Stats::new(nl), npow: ix.meta.npow, ..Default::default() }, super::disk::Reader::<()>::new(fr, ix.n(), 0)),
            |(mut acc, mut rd), ch| {
                let mut rows = Vec::new();
                scan_rows(ix, vis, ch, &mut rows);
                match rd.as_mut() {
                    Some(r) if !fr.cached(&rows, ix.n()) => {
                        r.push((), rows);
                        while r.full() {
                            decide(&mut acc, r);
                        }
                    }
                    _ => decide_full(ix, pr, t, &rows, want_exact, &mut acc),
                }
                (acc, rd)
            },
        ).map(|(mut acc, rd)| {
            if let Some(mut rd) = rd {
                while !rd.is_empty() {
                    decide(&mut acc, &mut rd);
                }
            }
            acc
        }).collect()
    } else {
        (0..nch).into_par_iter().map(|ch| {
            let mut acc = ThrOut2 { st: Stats::new(nl), npow: ix.meta.npow, ..Default::default() };
            let mut rows = Vec::with_capacity(4096);
            // with willneed in the read policy, reading runs SCAN_AHEAD chunks ahead of the scan
            if let Some(fr) = ix.own_rows() {
                if fr.willneed_on() {
                    let lo = if ch == 0 { 1 } else { ch + SCAN_AHEAD };
                    for c2 in lo..=(ch + SCAN_AHEAD).min(nch - 1) {
                        scan_rows(ix, vis, c2, &mut rows);
                        fr.willneed(&rows, ix.n());
                        rows.clear();
                    }
                }
            }
            scan_rows(ix, vis, ch, &mut rows);
            if packed && vis.is_some() {
                decide_full_packed(ix, pr, t, &rows, want_exact, &mut acc);
            } else {
                decide_full(ix, pr, t, &rows, want_exact, &mut acc);
            }
            acc
        }).collect()
    };
    let mut out = ThrOut2 { st: Stats::new(nl), npow: ix.meta.npow, scanned: true, ..Default::default() };
    for p in parts {
        out.rows.extend(p.rows);
        out.st.add(&p.st);
        out.exact.extend(p.exact);
    }
    out.flat_items = out.st.full_reads;
    out
}

/// Exact k-NN by a scan of the visible set's stored vectors (every row when vis is None): (score, entity), best first.
pub fn scan_knn(ix: &Index2, q16: &[u16], q32: &[f32], qn: f64, kk: usize, vis: Option<&Vis2>) -> Vec<(f64, u32)> {
    crate::query::topk_f16(q16, q32, kk, full_err_qn(ix, qn), scan_chunks(ix, vis), |ch, out| scan_rows(ix, vis, ch, out),
                           |r| ix.full_row_f16(r as usize), |r| ix.row_ent[r as usize])
}

/// Exact decisions from full vectors (four rows per pass of the query; exact integer products only near t).
pub fn decide_full(ix: &Index2, pr: &Prep2, t: f64, pend: &[u32], want_exact: bool, acc: &mut ThrOut2) {
    if let Full2::Real { .. } = &ix.full {
        if let Some(rows) = ix.own_rows() {
            rows.willneed(pend, ix.n());
        }
        decide_full_from(ix, pr, t, pend, want_exact, acc, |k| ix.full_row_f16(pend[k] as usize));
        return;
    }
    for &r in pend {
        if exact_ge2(ix, pr, r as usize, t, &mut acc.st) {
            acc.rows.push(r);
            if want_exact {
                acc.exact.push((r, exact_value2(ix, pr, r as usize)));
            }
        }
    }
}

/// decide_full over stored vectors given by `get(k)` for row `pend[k]`.
pub fn decide_full_from<'a>(ix: &Index2, pr: &Prep2, t: f64, pend: &[u32], want_exact: bool, acc: &mut ThrOut2, get: impl Fn(usize) -> &'a [u16]) {
    let e = full_err2(ix, pr);
    let mut k = 0;
    while k < pend.len() {
        let m = (pend.len() - k).min(4);
        let sc = unsafe { crate::kernel::dot_f16_x4(&pr.q32, core::array::from_fn(|q| get(k + q.min(m - 1)))) };
        for q in 0..m {
            acc.st.full_reads += 1;
            let s = sc[q] as f64;
            let x = get(k + q);
            let inn = if s >= t + e {
                true
            } else if s < t - e {
                false
            } else {
                acc.st.exact_fallbacks += 1;
                exact_ge(exact_dot(&pr.q16, x), pr.from_w(t))
            };
            if inn {
                acc.rows.push(pend[k + q]);
                if want_exact {
                    acc.exact.push((pend[k + q], pr.to_w(exact_to_f64(exact_dot(&pr.q16, x)))));
                }
            }
        }
        k += m;
    }
}

/// decide_full over scattered rows by blocks of 32: each block's vectors are copied into a contiguous buffer (the next
/// block's rows prefetched meanwhile) and scored there.
pub fn decide_full_packed(ix: &Index2, pr: &Prep2, t: f64, rows: &[u32], want_exact: bool, acc: &mut ThrOut2) {
    const B: usize = 32;
    let n = ix.n();
    let e = full_err2(ix, pr);
    if let Some(fr) = ix.own_rows() {
        fr.willneed(rows, n);
    }
    let mut buf = vec![0u16; B * n];
    let pf = |r: u32| unsafe {
        let p = ix.full_row_f16(r as usize).as_ptr() as *const i8;
        for x in (0..2 * n).step_by(64) {
            _mm_prefetch::<_MM_HINT_T0>(p.add(x));
        }
    };
    for &r in rows.iter().take(B) {
        pf(r);
    }
    for (bi, blk) in rows.chunks(B).enumerate() {
        for &r in rows.iter().skip((bi + 1) * B).take(B) {
            pf(r);
        }
        for (i, &r) in blk.iter().enumerate() {
            buf[i * n..(i + 1) * n].copy_from_slice(ix.full_row_f16(r as usize));
        }
        let mut k = 0;
        while k < blk.len() {
            let m = (blk.len() - k).min(4);
            let rr: [&[u16]; 4] = core::array::from_fn(|q| &buf[(k + q.min(m - 1)) * n..(k + q.min(m - 1) + 1) * n]);
            let sc = unsafe { crate::kernel::dot_f16_x4(&pr.q32, rr) };
            for q in 0..m {
                acc.st.full_reads += 1;
                let s = sc[q] as f64;
                let row = blk[k + q];
                let inn = if s >= t + e {
                    true
                } else if s < t - e {
                    false
                } else {
                    acc.st.exact_fallbacks += 1;
                    exact_ge(exact_dot(&pr.q16, ix.full_row_f16(row as usize)), pr.from_w(t))
                };
                if inn {
                    acc.rows.push(row);
                    if want_exact {
                        acc.exact.push((row, exact_value2(ix, pr, row as usize)));
                    }
                }
            }
            k += m;
        }
    }
}

#[derive(Clone, Copy)]
pub enum Pre {
    Skip,
    In,
    /// every visible row scored from its vector, without a cut
    Direct,
    Open { qm: f64, u0: usize, u1: usize, d0: usize, d1: usize, ncand: usize },
}

/// What the planner chose for a threshold query: a scan of the visible set, or per cluster the index path or full
/// vectors after the cut.
pub enum Planned {
    Scan,
    Run { pre: Vec<Pre>, use_idx: Vec<bool>, cut_cyc: u64 },
}

/// The visible rows of [d0, d1) as offsets in cluster `ci`, ascending (from the bit set a word at a time).
pub(super) fn cands_of(ix: &Index2, ci: usize, d0: usize, d1: usize, vis: Option<&Vis2>) -> Vec<u32> {
    let c = &ix.cl[ci];
    match vis {
        None => ((d0 - c.r0) as u32..(d1 - c.r0) as u32).collect(),
        Some(v) => {
            let mut out = Vec::new();
            v.each(d0, d1, |r| out.push((r - c.r0) as u32));
            out
        }
    }
}

/// A cluster decided by the support table alone, from the certified bounds of the query's anchor: wholly below t
/// (skipped) or wholly above (taken in); None when neither, or under the norm sort, whose cut decides both. A cluster
/// with no visible row is skipped.
pub(super) fn support_pre(ix: &Index2, pr: &Prep2, t: f64, nvis: usize, ci: usize, nusort: bool) -> Option<Pre> {
    if nvis == 0 {
        return Some(Pre::Skip);
    }
    if nusort || pr.opts & super::opts::TABLE_NO_CUT != 0 {
        return None;
    }
    let rr = ix.x2.sqrt();
    let Anc { a, beta: b, rho } = pr.anc(ix);
    let (hi, lo) = table_of(ix, a, ci);
    let (bh, bl) = if b >= 0.0 { (b * hi, b * lo) } else { (b * lo, b * hi) };
    if bh + rho * rr < t - 1e-9 {
        return Some(Pre::Skip);
    }
    if bl - rho * rr >= t + 1e-9 {
        return Some(Pre::In);
    }
    None
}

/// The cluster's cut and sorted range (under the norm sort, its groups set up first).
pub(super) fn cut_pre(ix: &Index2, pr: &Prep2, t: f64, vis: Option<&Vis2>, ci: usize, nusort: bool) -> Pre {
    let c = &ix.cl[ci];
    let qm = pr.qm(ix, ci);
    let (u0, u1, d0, d1) = if nusort {
        let nc = NuCut::new(ix, ci, pr, pr.gq[c.g].get().unwrap(), qm);
        let (u0, u1, d0, d1) = nu_range(ix, ci, &nc, t);
        if u0 == c.r1 {
            return Pre::Skip;
        }
        if d0 == c.r1 && u0 == c.r0 {
            return Pre::In;
        }
        (u0, u1, d0, d1)
    } else {
        sorted_range2(ix, ci, &cut_params2(ix, ci, pr, qm), t)
    };
    open_pre(vis, qm, (u0, u1, d0, d1))
}

/// A cluster's `Pre::Open` from its centre score and its range (`sorted_range2` or `nu_range`): what `cut_pre` returns
/// for it, from a range found before (the approximate threshold's path choice: `adaptive::Charges`).
pub(super) fn open_pre(vis: Option<&Vis2>, qm: f64, (u0, u1, d0, d1): (usize, usize, usize, usize)) -> Pre {
    let ncand = match vis {
        None => d1 - d0,
        Some(v) => count_bits(&v.bits, d0, d1),
    };
    Pre::Open { qm, u0, u1, d0, d1, ncand }
}

/// The planner's choice for a threshold query. Which path decides a row never changes the answer. Under `Auto` the
/// paths are priced (`plan2_priced`): in memory by the measured constants (`Plan::cost`, else `adaptive::FIXED`), with
/// the full vectors on file and their reads priced by the disk planner's. `Index` and `Flat` cut every cluster the
/// support table leaves open (the index path, or full vectors); `Scan` scans.
pub fn plan2(ix: &Index2, pr: &Prep2, t: f64, o: &Opts2) -> Planned {
    let pl = o.plan;
    match pl.mode {
        PlanMode::Scan => return Planned::Scan,
        PlanMode::Auto => return pl.with_prices(ix, o.vis, |p| plan2_priced(ix, pr, t, o, p)),
        PlanMode::Index | PlanMode::Flat => {}
    }
    let k = ix.k();
    let nvis_cl = |ci: usize| visible_in(ix, o.vis, ci);
    let live: Vec<usize> = (0..k).filter(|&ci| nvis_cl(ci) > 0).collect();
    let tc0 = tick();
    let nusort = !ix.nukey.is_empty();
    if nusort {
        setup_live_groups(ix, pr, &live, &mut Stats::new(ix.meta.nl()));
    }
    pr.anc_among(ix, Some(&live));
    let pre: Vec<Pre> = (0..k).into_par_iter().map(|ci| support_pre(ix, pr, t, nvis_cl(ci), ci, nusort).unwrap_or_else(|| cut_pre(ix, pr, t, o.vis, ci, nusort))).collect();
    let cut_cyc = tick() - tc0;
    let flat = matches!(pl.mode, PlanMode::Flat);
    let use_idx: Vec<bool> = pre.iter().map(|p| matches!(p, Pre::Open { ncand, .. } if *ncand > 0) && !flat).collect();
    Planned::Run { pre, use_idx, cut_cyc }
}

/// The groups of the clusters `live`, set up together (the norm sort's cuts need them); returns them, ascending.
pub(super) fn setup_live_groups(ix: &Index2, pr: &Prep2, live: &[usize], st: &mut Stats) -> Vec<usize> {
    let mut gs: Vec<usize> = live.iter().map(|&ci| ix.cl[ci].g).collect();
    gs.sort_unstable();
    gs.dedup();
    setup_groups(ix, pr, &gs, st);
    gs
}

/// The planner under `Auto`, pricing each path by `p`. The whole query scans the visible rows when that costs no more
/// than the rest: before the anchor search, when it and every cluster holding a visible row at its `Prices::floor`
/// would; after the support table, when the clusters it leaves open would; and after a sample of one open cluster in
/// `SAMPLE` is cut, when every open cluster at its cheapest path at the sample's share d of visible rows left as
/// candidates would. Each open cluster is then scored directly from its visible rows when those cost no more than its
/// cut and the cheaper of its candidates' stored vectors and the index path at share d; the rest are cut, and each
/// runs on the index path where that saves on its candidates' stored vectors, a group's setup only if its clusters'
/// savings pay for it. A last check prices what was chosen against the scan.
fn plan2_priced(ix: &Index2, pr: &Prep2, t: f64, o: &Opts2, p: &dyn Prices) -> Planned {
    let k = ix.k();
    let nvis_cl = |ci: usize| p.nv(ci);
    if p.scan_first(ix, p.anchor()) {
        return Planned::Scan;
    }
    let live: Vec<usize> = (0..k).filter(|&ci| nvis_cl(ci) > 0).collect();
    let scan_cost: f64 = live.iter().map(|&ci| p.scan(ci)).sum();
    let tc0 = tick();
    let nusort = !ix.nukey.is_empty();
    if nusort {
        setup_live_groups(ix, pr, &live, &mut Stats::new(ix.meta.nl()));
    }
    let cut = |ci: usize| cut_pre(ix, pr, t, o.vis, ci, nusort);
    pr.anc_among(ix, Some(&live));
    let mut pre: Vec<Option<Pre>> = (0..k).map(|ci| support_pre(ix, pr, t, nvis_cl(ci), ci, nusort)).collect();
    let open: Vec<usize> = live.iter().copied().filter(|&ci| pre[ci].is_none()).collect();
    if scan_cost <= open.iter().map(|&ci| p.floor(ci)).sum::<f64>() {
        return Planned::Scan;
    }
    // a sample of one open cluster in SAMPLE is cut first: the share d of their visible rows left as candidates
    // stands in for the rest
    const SAMPLE: usize = 8;
    let (mut nc_s, mut nv_s) = (0usize, 0usize);
    let sampled = open.len() >= 8 * SAMPLE;
    if sampled {
        for &ci in open.iter().step_by(SAMPLE) {
            let pc = cut(ci);
            nv_s += nvis_cl(ci);
            if let Pre::Open { ncand, .. } = pc {
                nc_s += ncand;
            }
            pre[ci] = Some(pc);
        }
    }
    // a cluster's candidates at share d lie in about d of its rows
    let span_d = |ci: usize, d: f64| (d * (ix.cl[ci].r1 - ix.cl[ci].r0) as f64).ceil() as usize;
    // a cluster scored directly: when its rows cost no more than its cut and the candidates the cut would leave
    let direct = |ci: usize, d: f64| {
        let nc = (d * nvis_cl(ci) as f64).round() as usize;
        p.direct(ci) <= p.cut() + p.full(ci, nc, span_d(ci, d)).min(p.index(ci, nc, d))
    };
    if sampled {
        let d = nc_s as f64 / nv_s.max(1) as f64;
        // every open cluster at its cheapest path (direct, or the cut and the cheaper of full vectors and the index,
        // with the setup of each group the index path opens), or at its cheapest without the index path
        let mut groups = vec![false; ix.groups.len()];
        let (mut est, mut est_flat) = (0.0, 0.0);
        for &ci in &open {
            let nc = (d * nvis_cl(ci) as f64).round() as usize;
            let (dir, full, idx) = (p.direct(ci), p.cut() + p.full(ci, nc, span_d(ci, d)), p.cut() + p.index(ci, nc, d));
            est_flat += dir.min(full);
            if idx < dir.min(full) {
                est += idx;
                groups[ix.cl[ci].g] = true;
            } else {
                est += dir.min(full);
            }
        }
        let est = est_flat.min(est + groups.iter().filter(|&&g| g).count() as f64 * p.group());
        if scan_cost <= est {
            return Planned::Scan;
        }
        for &ci in &open {
            if pre[ci].is_none() && direct(ci, d) {
                pre[ci] = Some(Pre::Direct);
            }
        }
    } else {
        // no estimate of d: direct only where the rows cost no more than the cut alone
        for &ci in &open {
            if direct(ci, 0.0) {
                pre[ci] = Some(Pre::Direct);
            }
        }
    }
    let pre: Vec<Pre> = pre.into_par_iter().enumerate().map(|(ci, pc)| pc.unwrap_or_else(|| cut(ci))).collect();
    let cut_cyc = tick() - tc0;
    // per cluster the index path or full vectors, a group's setup only if its clusters' gains pay for it
    let mut use_idx = vec![false; k];
    let (mut ncand_all, mut nvis_all) = (0usize, 0usize);
    for (ci, pc) in pre.iter().enumerate() {
        if let Pre::Open { ncand, .. } = pc {
            ncand_all += ncand;
            nvis_all += nvis_cl(ci);
        }
    }
    let d = ncand_all as f64 / nvis_all.max(1) as f64;
    let mut grp_gain = vec![0f64; ix.groups.len()];
    let mut full_all = 0f64;
    for (ci, pc) in pre.iter().enumerate() {
        if let Pre::Open { ncand, d0, d1, .. } = pc {
            if *ncand == 0 {
                continue;
            }
            let full = p.full(ci, *ncand, d1 - d0);
            full_all += full;
            let gain = full - p.index(ci, *ncand, d);
            use_idx[ci] = gain > 0.0;
            if use_idx[ci] {
                grp_gain[ix.cl[ci].g] += gain;
            }
        }
    }
    for ci in 0..k {
        if use_idx[ci] && grp_gain[ix.cl[ci].g] < p.group() {
            use_idx[ci] = false;
        }
    }
    // what remains costs every candidate's and direct cluster's stored vectors less the kept gains; a scan may be
    // cheaper
    let gains: f64 = (0..ix.groups.len()).filter(|&g| grp_gain[g] >= p.group()).map(|g| grp_gain[g] - p.group()).sum();
    let direct_all: f64 = (0..k).filter(|&ci| matches!(pre[ci], Pre::Direct)).map(|ci| p.direct(ci)).sum();
    if full_all + direct_all - gains > scan_cost {
        return Planned::Scan;
    }
    Planned::Run { pre, use_idx, cut_cyc }
}

/// An interval [lb, ub] as f32, rounded outward.
fn f32_outward(lb: f64, ub: f64) -> (f32, f32) {
    use crate::query::next_up_if_below as up;
    (-up(-lb as f32, -lb), up(ub as f32, ub))
}

/// Why a threshold cannot be answered, if it cannot: NaN, which no score reaches and which the paths' comparisons
/// would not all treat alike.
pub fn threshold_ok(t: f64) -> Result<(), String> {
    if t.is_nan() {
        return Err("the threshold is NaN; give a number (+inf for an empty answer, -inf for every visible item)".into());
    }
    Ok(())
}

/// Refuses a threshold `threshold_ok` refuses.
pub fn check_threshold(t: f64) {
    if let Err(e) = threshold_ok(t) {
        panic!("{e}");
    }
}

pub fn threshold2(ix: &Index2, pr: &Prep2, t: f64, o: &Opts2) -> ThrOut2 {
    check_threshold(t);
    let run = |pr: &Prep2, t: f64| match plan2(ix, pr, t, o) {
        Planned::Scan => scan_visible(ix, pr, t, o.vis, o.want_iv, o.plan.pscan),
        Planned::Run { pre, use_idx, cut_cyc } => run_planned(ix, pr, t, o, &pre, &use_idx, cut_cyc),
    };
    // the scaled query kept with pr, unless pr's dial has changed since it was made
    let fresh;
    let w = match pr.unit_of.get_or_init(|| pr.scaled().map(Box::new)).as_deref() {
        None => return run(pr, t),
        Some(w) if w.dial == pr.dial => w,
        Some(_) => {
            fresh = pr.scaled().unwrap();
            &fresh
        }
    };
    let mut out = run(w, w.thr_w(ix, t));
    w.back(&mut out);
    out
}

/// A cluster's per-query setup for a threshold query under plan `pl`, on the integer deterministic levels when `int`.
pub fn open_cluster(ix: &Index2, ci: usize, gq: &GQ2, pr: &Prep2, qm: f64, pl: Plan, int: bool) -> CQ2 {
    open_cluster_st(ix, ci, gq, pr, qm, pl, int, None)
}

/// `open_cluster`, the integer step's cycles booked to `st` (`Q_INTSTEP`).
#[allow(clippy::too_many_arguments)]
pub fn open_cluster_st(ix: &Index2, ci: usize, gq: &GQ2, pr: &Prep2, qm: f64, pl: Plan, int: bool, st: Option<&mut Stats>) -> CQ2 {
    let gt = pl.gtab;
    let mut cq = cluster_q2w(ix, ci, gq, pr, qm, !gt);
    cq.gtab = gt;
    cq.repack = if pl.repack { pl.repack_mul } else { 0.0 };
    cq.tol = pl.tol;
    if let Some(d) = pl.ddec {
        cq.ddec = d;
    }
    // the cheap opening on combined tables, where the index has the rows' constants (not after a compaction) and
    // every deterministic level is an integer level (`Meta2::nint`; it was built for those alone)
    if gt && pr.opts & super::opts::CHEAP_OPEN != 0 && ix.meta.nint() == ix.meta.ndl() {
        if let Some(ch) = ix.cheap.as_ref() {
            cq.cheap = true;
            cq.ewv = (cq.alr as f64).abs() * ch.ewv[ci];
        }
    }
    if !pl.rand {
        cq.rand_levels = RandLevels::Never;
    }
    // the integer path needs a deterministic level within its 32 bytes (`Meta2::nint`)
    if int && ix.meta.nint() > 0 {
        let t0 = tick();
        cq.enable_int(ix, ci, gq);
        if let Some(st) = st {
            st.cyc2[Q_INTSTEP] += tick() - t0;
        }
    }
    cq
}

/// Cluster ci (centre score `qm`) on the index path at t, its candidates `cands` (offsets in the cluster, ascending):
/// rows decided in go to `acc`, rows left to their stored vectors to `pend`.
#[allow(clippy::too_many_arguments)]
pub(super) fn run_index(ix: &Index2, pr: &Prep2, t: f64, o: &Opts2, ci: usize, qm: f64, cands: &[u32], acc: &mut ThrOut2, sv: &mut State, pend: &mut Vec<u32>) {
    let pl = o.plan;
    acc.idx_clusters += 1;
    let gq = get_gq2(ix, pr, ix.cl[ci].g, &mut acc.st);
    let tq = tick();
    let mut cq = open_cluster_st(ix, ci, gq, pr, qm, pl, pl.int_det, Some(&mut acc.st));
    acc.st.cyc[P_CLSETUP] += tick() - tq;
    let mut ivv = Vec::new();
    let mut out = RunOut::new(&mut acc.rows, pend, if o.want_iv { Some(&mut ivv) } else { None });
    unsafe { run_cluster(ix, ci, pr, gq, &mut cq, cands, t, Mode2::Thr, o.verify, sv, &mut acc.st, &mut out) };
    sv.recycle(&mut cq);
    acc.iv.extend(ivv);
}

/// The threshold query over the clusters as planned.
pub fn run_planned(ix: &Index2, pr: &Prep2, t: f64, o: &Opts2, pre: &[Pre], use_idx: &[bool], cut_cyc: u64) -> ThrOut2 {
    check_threshold(t);
    let nl = ix.meta.nl();
    let k = ix.k();
    let rr = ix.x2.sqrt();
    let pl = o.plan;
    let mut gst = Stats::new(nl);
    {
        let mut need: Vec<usize> = (0..k).filter(|&ci| use_idx[ci]).map(|ci| ix.cl[ci].g).collect();
        need.sort_unstable();
        need.dedup();
        setup_groups_r(ix, pr, &need, &mut gst, pl.rand);
    }
    let reader = || ix.own_rows().and_then(|rows| super::disk::Reader::<()>::new(rows, ix.n(), pl.io_gap()));
    // with a reader, the rows of a cluster that need full vectors are read while the next clusters run their index path
    let decide_batch = |acc: &mut ThrOut2, rd: &mut super::disk::Reader<()>| {
        let b = rd.pop().unwrap();
        assert!(ix.vrow.is_empty(), "a reader batch holds file rows, which are answer rows only on an index that reads its own vectors (Index2::own_rows)");
        let tf = tick();
        decide_full_from(ix, pr, t, &b.rows, o.want_iv, acc, |k| b.row(k, ix.n()));
        acc.st.cyc[P_FULL] += tick() - tf;
        rd.recycle(b);
    };
    let parts: Vec<ThrOut2> = (0..k).into_par_iter().fold(
        || (ThrOut2 { st: Stats::new(nl), npow: ix.meta.npow, ..Default::default() }, State::default(), reader()),
        |(mut acc, mut sv, mut rd), ci| {
            let tcl = tick();
            let c = &ix.cl[ci];
            // the visible rows of [r0, r1), ascending
            let each = |r0: usize, r1: usize, f: &mut dyn FnMut(usize)| match o.vis {
                None => (r0..r1).for_each(|r| f(r)),
                Some(v) => v.each(r0, r1, f),
            };
            let push = |acc: &mut ThrOut2, r0: usize, r1: usize, iv: Option<(f64, f64)>| {
                if o.vis.is_none() && iv.is_none() {
                    acc.rows.extend(r0 as u32..r1 as u32);
                    return;
                }
                each(r0, r1, &mut |r| {
                    acc.rows.push(r as u32);
                    if let Some(x) = iv {
                        let (lb, ub) = f32_outward(x.0, x.1);
                        acc.iv.push((r as u32, lb, ub, 255));
                    }
                });
            };
            let nvis_in = |r0: usize, r1: usize| o.vis.map_or(r1 - r0, |v| count_bits(&v.bits, r0, r1));
            match pre[ci] {
                Pre::Skip => {
                    acc.st.clusters_out += 1;
                }
                Pre::In => {
                    acc.st.clusters_in += 1;
                    let iv = if o.want_iv { Some((-1.0, 1.0)) } else { None };
                    push(&mut acc, c.r0, c.r1, iv);
                    if o.want_iv && !ix.nukey.is_empty() {
                        let qm = pr.qm(ix, ci);
                        let (lb, ub) = NuCut::new(ix, ci, pr, get_gq2(ix, pr, c.g, &mut acc.st), qm).bounds(c.numax);
                        let (lb, ub) = f32_outward(lb, ub);
                        let nn = acc.iv.len();
                        let cnt = nvis_in(c.r0, c.r1);
                        for x in &mut acc.iv[nn - cnt..] {
                            (x.1, x.2) = (lb, ub);
                        }
                    } else if o.want_iv {
                        // interval from the table alone
                        let Anc { a, beta: b, rho } = pr.anc(ix);
                        let (hi, lo) = table_of(ix, a, ci);
                        let (bh, bl) = if b >= 0.0 { (b * hi, b * lo) } else { (b * lo, b * hi) };
                        let (lb, ub) = f32_outward(bl - rho * rr, bh + rho * rr);
                        let nn = acc.iv.len();
                        let cnt = nvis_in(c.r0, c.r1);
                        for x in &mut acc.iv[nn - cnt..] {
                            (x.1, x.2) = (lb, ub);
                        }
                    }
                }
                Pre::Direct => {
                    acc.st.clusters_open += 1;
                    let pend: Vec<u32> = match o.vis {
                        None => (c.r0 as u32..c.r1 as u32).collect(),
                        Some(v) => v.rows[v.rows.partition_point(|&r| (r as usize) < c.r0)..v.rows.partition_point(|&r| (r as usize) < c.r1)].to_vec(),
                    };
                    acc.flat_clusters += 1;
                    acc.flat_items += pend.len() as u64;
                    acc.st.touched += pend.len() as u64;
                    let tf = tick();
                    decide_full(ix, pr, t, &pend, o.want_iv, &mut acc);
                    acc.st.cyc[P_FULL] += tick() - tf;
                }
                Pre::Open { qm, u0, u1, d0, d1, .. } => {
                    acc.st.clusters_open += 1;
                    acc.st.range_out += ((u0 - c.r0) + (c.r1 - u1)) as u64;
                    acc.st.range_in += ((d0 - u0) + (u1 - d1)) as u64;
                    if o.want_iv {
                        let nc = if ix.nukey.is_empty() { None } else { Some(NuCut::new(ix, ci, pr, get_gq2(ix, pr, c.g, &mut acc.st), qm)) };
                        let cu = if nc.is_none() { Some(cut_params2(ix, ci, pr, qm)) } else { None };
                        let mut take = |r: usize| {
                            acc.rows.push(r as u32);
                            let (lb, ub) = match &nc {
                                Some(nc) => nc.bounds(nc.nu_of(ix.nukey[r])),
                                None => key_interval2(ix, cu.as_ref().unwrap(), r),
                            };
                            let (lb, ub) = f32_outward(lb, ub);
                            acc.iv.push((r as u32, lb, ub, 254));
                        };
                        each(u0, d0, &mut take);
                        each(d1, u1, &mut take);
                    } else {
                        push(&mut acc, u0, d0, None);
                        push(&mut acc, d1, u1, None);
                    }
                    if d0 < d1 {
                        let cands = cands_of(ix, ci, d0, d1, o.vis);
                        acc.st.touched += cands.len() as u64;
                        let mut pend = Vec::new();
                        if use_idx[ci] {
                            run_index(ix, pr, t, o, ci, qm, &cands, &mut acc, &mut sv, &mut pend);
                        } else {
                            acc.flat_clusters += 1;
                            acc.flat_items += cands.len() as u64;
                            pend.extend(cands.iter().map(|&i| (c.r0 + i as usize) as u32));
                        }
                        // rows already in the page cache are decided from the mapping, without reads
                        match rd.as_mut() {
                            Some(r) if !pend.is_empty() && !ix.full_cached(&pend) => {
                                r.push((), pend);
                                while r.full() {
                                    decide_batch(&mut acc, r);
                                }
                            }
                            _ => {
                                let tf = tick();
                                decide_full(ix, pr, t, &pend, o.want_iv, &mut acc);
                                acc.st.cyc[P_FULL] += tick() - tf;
                            }
                        }
                    }
                }
            }
            acc.st.cyc[P_CLUSTER] += tick() - tcl;
            (acc, sv, rd)
        },
    ).map(|(mut acc, _, rd)| {
        if let Some(mut r) = rd {
            while !r.is_empty() {
                decide_batch(&mut acc, &mut r);
            }
        }
        acc
    }).collect();
    let tm = tick();
    let mut out = ThrOut2 { st: Stats::new(nl), npow: ix.meta.npow, ..Default::default() };
    out.st.cyc[P_CUT] += cut_cyc;
    out.st.add(&gst);
    for p in parts {
        out.rows.extend(p.rows);
        out.st.add(&p.st);
        out.iv.extend(p.iv);
        out.exact.extend(p.exact);
        out.idx_clusters += p.idx_clusters;
        out.flat_clusters += p.flat_clusters;
        out.flat_items += p.flat_items;
    }
    out.st.cyc[P_MERGE] += tick() - tm;
    out
}

pub fn to_bitmap2(ix: &Index2, rows: &[u32]) -> RoaringBitmap {
    // many rows: set the entities' bits in a plain bitset and build the bitmap from its bytes (no sort)
    if rows.len() * 64 >= ix.nent {
        let mut bits = vec![0u64; ix.nent / 64 + 1];
        for &r in rows {
            let e = ix.row_ent[r as usize] as usize;
            bits[e / 64] |= 1 << (e % 64);
        }
        let bytes = unsafe { std::slice::from_raw_parts(bits.as_ptr() as *const u8, bits.len() * 8) };
        return RoaringBitmap::from_lsb0_bytes(0, bytes);
    }
    let mut e: Vec<u32> = rows.iter().map(|&r| ix.row_ent[r as usize]).collect();
    e.sort_unstable();
    RoaringBitmap::from_sorted_iter(e.into_iter()).unwrap()
}

// ---------------- exact k-NN ----------------

pub struct KnnOut2 {
    pub ents: Vec<(f64, u32)>,
    pub st: Stats,
    pub t_seed: f64,
    pub t_sweep: f64,
    pub t_sel: f64,
    pub npow: u32, // the index's guarantee N, as 2^npow (Meta2::npow)
}

/// Intervals of rows at levels for the k-NN selection: per call, the rows grouped by cluster and level, each
/// (cluster, level) run once over its rows; each cluster set up once, its tables kept for later calls. At level nl and
/// beyond, a row's exact score (lower = upper).
pub struct Refiner<'a> {
    ix: &'a Index2,
    pr: &'a Prep2,
    cqs: std::collections::HashMap<usize, CQ2>,
    sv: State,
}
impl<'a> Refiner<'a> {
    pub fn new(ix: &'a Index2, pr: &'a Prep2) -> Refiner<'a> {
        Refiner { ix, pr, cqs: Default::default(), sv: State::default() }
    }
    /// The interval of each (row, level) of `req`, in its order.
    pub fn refine(&mut self, req: &[(u32, usize)], st: &mut Stats) -> Vec<(f64, f64)> {
        let (ix, pr) = (self.ix, self.pr);
        let nl = ix.meta.nl();
        let mut out = vec![(0.0, 0.0); req.len()];
        // (cluster, level, row, position in req), so that a (cluster, level) is one run over ascending rows
        let mut by: Vec<(usize, usize, u32, usize)> = Vec::with_capacity(req.len());
        for (i, &(r, lv)) in req.iter().enumerate() {
            if lv >= nl {
                st.full_reads += 1;
                let v = exact_value2(ix, pr, r as usize);
                out[i] = (v, v);
            } else {
                by.push((ix.cl.partition_point(|c| c.r1 <= r as usize), lv, r, i));
            }
        }
        by.sort_unstable();
        let mut iv = Vec::new();
        for g in by.chunk_by(|a, b| (a.0, a.1) == (b.0, b.1)) {
            let (ci, lv) = (g[0].0, g[0].1);
            let c = &ix.cl[ci];
            let gq = get_gq2(ix, pr, c.g, st);
            let cq = self.cqs.entry(ci).or_insert_with(|| cluster_q2(ix, ci, gq, pr, pr.qm(ix, ci)));
            let cands: Vec<u32> = g.iter().map(|x| x.2 - c.r0 as u32).collect();
            let (mut rin, mut pend) = (Vec::new(), Vec::new());
            iv.clear();
            let mut o = RunOut::new(&mut rin, &mut pend, Some(&mut iv));
            unsafe { run_cluster(ix, ci, pr, gq, cq, &cands, f64::NAN, Mode2::Interval(lv), false, &mut self.sv, st, &mut o) };
            // nothing is decided at a threshold of NaN, so every row's interval comes back, in row order
            assert_eq!(iv.len(), g.len(), "an interval for every row refined");
            for (x, y) in g.iter().zip(&iv) {
                debug_assert_eq!(x.2, y.0);
                out[x.3] = (y.1 as f64, y.2 as f64);
            }
        }
        out
    }
}

/// Clusters in descending order of q.m^ (their centre direction).
pub fn by_centre(ix: &Index2, pr: &Prep2, clusters: Vec<usize>) -> Vec<usize> {
    let mut byc: Vec<(f64, usize)> = clusters.into_iter().map(|ci| (pr.qm(ix, ci) / ix.cl[ci].mn, ci)).collect();
    byc.sort_by(|x, y| y.0.partial_cmp(&x.0).unwrap());
    byc.into_iter().map(|x| x.1).collect()
}

/// Intervals at `level` of the visible items of `clusters`, taken in order until `budget` items are read; sorted by
/// descending midpoint.
pub fn probe(ix: &Index2, pr: &Prep2, clusters: Vec<usize>, vis: Option<&Vis2>, level: usize, budget: usize, st: &mut Stats) -> Vec<(u32, f32, f32, u8)> {
    let mut iv: Vec<(u32, f32, f32, u8)> = Vec::new();
    let mut nvis = 0;
    let mut sv = State::default();
    for ci in clusters {
        let c = &ix.cl[ci];
        let cands = cands_of(ix, ci, c.r0, c.r1, vis);
        if cands.is_empty() {
            continue;
        }
        nvis += cands.len();
        st.touched += cands.len() as u64;
        let gq = get_gq2(ix, pr, c.g, st);
        let qm = pr.qm(ix, ci);
        let mut cq = cluster_q2(ix, ci, gq, pr, qm);
        let (mut rin, mut pend) = (Vec::new(), Vec::new());
        let mut out = RunOut::new(&mut rin, &mut pend, Some(&mut iv));
        unsafe { run_cluster(ix, ci, pr, gq, &mut cq, &cands, f64::NAN, Mode2::Interval(level), false, &mut sv, st, &mut out) };
        if nvis >= budget {
            break;
        }
    }
    iv.sort_by(|x, y| ((y.1 + y.2) as f64).partial_cmp(&((x.1 + x.2) as f64)).unwrap());
    iv
}

#[cfg(test)]
mod int8_centre_tests {
    use super::int8_centres;
    use rand::{Rng, SeedableRng};

    /// Centres stored as fit.py stores them (int8 times max|m| / 127, as f32) come back exactly; others are refused.
    #[test]
    fn fit_style_centres_come_back_as_int8_and_others_do_not() {
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(11);
        let n = 64;
        let (mut q, mut c) = (Vec::new(), Vec::new());
        for _ in 0..20 {
            let mut row: Vec<i8> = (0..n).map(|_| rng.gen_range(-127i8..=127)).collect();
            row[rng.gen_range(0..n)] = if rng.gen() { 127 } else { -127 };
            let msc: f64 = rng.gen_range(1e-4..1e-1);
            c.extend(row.iter().map(|&v| (v as f64 * msc) as f32));
            q.extend(row);
        }
        let (got, _) = int8_centres(&c, n).expect("fit-style centres");
        assert_eq!(got, q);
        let mut off = c.clone();
        off[5] *= 1.0 + 1e-3;
        assert!(int8_centres(&off, n).is_none());
    }
}

/// The legacy approximate order of `knn2_fast` (`spread`), kept as the comparison arm of the adaptive approximate k-NN
/// (`adaptive`): clusters by descending q.m + b(q) rad, the centre score plus a bonus for the cluster's RMS radius about
/// its centre, b(q) = f sd(q) / sd(rad), sd(q) the standard deviation of q.m over the clusters; it does not change
/// when the query is scaled or moved along a direction in which the centres do not vary, as out-of-distribution
/// queries are (research/visit-order). f by default: chosen by leave-one-dataset-out over five datasets, in
/// and out of distribution (research/visit-order, `loo_summary.txt`).
pub const SPREAD_F: f64 = 0.4;

#[derive(Clone)]
pub struct Approx {
    pub f: f64,
    pub rad: Vec<f64>,
    /// The standard deviation of rad over the clusters.
    pub sd_rad: f64,
    /// The centres as the fit stored them, int8 times a scale per cluster (`fit.py`: mq8, msc), recovered from
    /// `Index2::centres32`; empty when a centre is not of that form, and the order then reads `centres32`.
    cen8: Vec<i8>,
    csc: Vec<f32>,
}

/// The int8 rows and scales of centres that are int8 times a scale per cluster with 127 the largest magnitude (as
/// `fit.py` stores them), or None when one is not.
pub(super) fn int8_centres(c: &[f32], n: usize) -> Option<(Vec<i8>, Vec<f32>)> {
    let k = c.len() / n.max(1);
    let (mut q, mut sc) = (Vec::with_capacity(k * n), Vec::with_capacity(k));
    for row in c.chunks_exact(n) {
        let s = row.iter().fold(0f64, |m, &x| m.max((x as f64).abs())) / 127.0;
        for &x in row {
            let v = if s > 0.0 { (x as f64 / s).round() } else { 0.0 };
            if v.abs() > 127.0 || ((v * s) as f32 - x).abs() > 4.0 * f32::EPSILON * x.abs() {
                return None;
            }
            q.push(v as i8);
        }
        sc.push(s as f32);
    }
    Some((q, sc))
}

/// Corpus rows used as pseudo-queries (spread over the index, near-zero rows left out), as unit queries, with their
/// exact k nearest other rows.
pub fn pseudo_queries(ix: &Index2, nq: usize, kk: usize) -> Vec<(usize, Vec<f32>, Vec<u32>)> {
    let rows: Vec<usize> = (0..ix.nrows).filter(|&r| (r as u64 ^ 0x5bd1e995).wrapping_mul(0x9E3779B97F4A7C15) % ix.nrows as u64 * 2 < 3 * nq as u64).collect();
    let mut out: Vec<(usize, Vec<f32>, Vec<u32>)> = rows.par_iter().filter_map(|&row| {
        let q: Vec<f32> = ix.full_row_f16(row).iter().map(|&h| f16_to_f32(h)).collect();
        let qn = q.iter().map(|&x| x as f64 * x as f64).sum::<f64>().sqrt();
        if qn < 0.5 {
            return None;
        }
        let q: Vec<f32> = q.iter().map(|&x| (x as f64 / qn) as f32).collect();
        let (q16, q32, qn) = query_f16(&q);
        let me = ix.row_ent[row];
        let gt: Vec<u32> = scan_knn(ix, &q16, &q32, qn, kk + 1, None).into_iter().map(|x| x.1).filter(|&e| e != me).take(kk).collect();
        Some((row, q, gt))
    }).collect();
    out.truncate(nq);
    out
}

impl Approx {
    /// Every cluster's RMS radius about its stored centre over all its rows: as the build stored it
    /// (`order::OrderState`), else from the stored vectors.
    pub fn radii(ix: &Index2) -> Vec<f64> {
        if let Some(st) = &ix.order {
            return st.rad.to_vec();
        }
        let n = ix.n();
        (0..ix.k()).into_par_iter().map(|ci| {
            let c = &ix.cl[ci];
            let m = ix.centre_f64(ci);
            let mut x = vec![0f64; n];
            let mut s = 0.0;
            for r in c.r0..c.r1 {
                ix.full_row_f64(r, &mut x);
                s += x.iter().zip(&m).map(|(a, b)| (a - b) * (a - b)).sum::<f64>();
            }
            (s / (c.r1 - c.r0).max(1) as f64).sqrt()
        }).collect()
    }

    /// The order with radius weight f over the radii `rad`.
    pub fn new(ix: &Index2, f: f64, rad: Vec<f64>) -> Approx {
        let k = rad.len().max(1) as f64;
        let mean = rad.iter().sum::<f64>() / k;
        let sd_rad = (rad.iter().map(|r| (r - mean) * (r - mean)).sum::<f64>() / k).sqrt();
        let (cen8, csc) = int8_centres(&ix.centres32, ix.n()).unwrap_or_default();
        Approx { f, rad, sd_rad, cen8, csc }
    }

    /// The `spread` order at its default f over the radii the index stores.
    pub fn spread(ix: &Index2) -> Approx {
        Approx::new(ix, SPREAD_F, Approx::radii(ix))
    }

    /// The order with no radius bonus: by centre score alone.
    pub fn centres(ix: &Index2) -> Approx {
        Approx::new(ix, 0.0, vec![0.0; ix.k()])
    }

    /// q.m of every cluster in f32 (`q32` the query's f32 values): the order's centre scores.
    pub fn centre_scores(&self, ix: &Index2, q32: &[f32]) -> Vec<f64> {
        let n = ix.n();
        if self.cen8.is_empty() {
            return (0..ix.k()).map(|ci| unsafe { dot32(q32, &ix.centres32[ci * n..(ci + 1) * n]) }).collect();
        }
        let mut out = vec![0f32; ix.k()];
        unsafe { crate::kernel::gemv_i8(q32, &self.cen8, n, &mut out) };
        out.iter().zip(&self.csc).map(|(&x, &s)| x as f64 * s as f64).collect()
    }

    /// Cluster ci's centre requested into the cache (its int8 row, or its f32 one), ahead of `centre_score`.
    #[inline]
    pub fn prefetch_centre(&self, ix: &Index2, ci: usize) {
        let n = ix.n();
        if self.cen8.is_empty() {
            prefetch_lines(ix.centres32[ci * n..].as_ptr() as *const u8, 4 * n);
        } else {
            prefetch_lines(self.cen8[ci * n..].as_ptr() as *const u8, n);
        }
    }

    /// q.m of cluster ci as `centre_scores` gives it (the same products, the same value).
    #[inline]
    pub fn centre_score(&self, ix: &Index2, q32: &[f32], ci: usize) -> f64 {
        let n = ix.n();
        if self.cen8.is_empty() {
            return unsafe { dot32(q32, &ix.centres32[ci * n..(ci + 1) * n]) };
        }
        let mut out = [0f32; 1];
        unsafe { crate::kernel::gemv_i8(q32, &self.cen8[ci * n..(ci + 1) * n], n, &mut out) };
        out[0] as f64 * self.csc[ci] as f64
    }

    /// The bonus per unit of radius for a query with these centre scores (q.m of every cluster).
    pub fn bonus(&self, qm: &[f64]) -> f64 {
        self.f * self.sd_ratio(qm)
    }

    /// sd(q) / sd(rad), sd(q) the standard deviation of the centre scores over the clusters.
    pub fn sd_ratio(&self, qm: &[f64]) -> f64 {
        if self.sd_rad <= 0.0 || qm.is_empty() {
            return 0.0;
        }
        let k = qm.len() as f64;
        let mean = qm.iter().sum::<f64>() / k;
        (qm.iter().map(|x| (x - mean) * (x - mean)).sum::<f64>() / k).sqrt() / self.sd_rad
    }

    /// The first `take` clusters of the order (all when `take` is 0) holding a visible row, from q.m of every cluster:
    /// only those are sorted (by descending key, the lower index first among equal keys).
    pub fn order_qm(&self, ix: &Index2, qm: &[f64], vis: Option<&Vis2>, take: usize) -> Vec<usize> {
        let b = self.bonus(qm);
        let by = |x: &(f64, usize), y: &(f64, usize)| y.0.partial_cmp(&x.0).unwrap().then(x.1.cmp(&y.1));
        let mut keys: Vec<(f64, usize)> = (0..qm.len())
            .filter(|&ci| vis.map_or(ix.cl[ci].r1 > ix.cl[ci].r0, |v| v.cl_cnt[ci] > 0))
            .map(|ci| (qm[ci] + b * self.rad[ci], ci))
            .collect();
        if take > 0 && take < keys.len() {
            keys.select_nth_unstable_by(take - 1, by);
            keys.truncate(take);
        }
        keys.sort_unstable_by(by);
        keys.into_iter().map(|x| x.1).collect()
    }

    /// Clusters holding a visible item, in order.
    pub fn order(&self, ix: &Index2, pr: &Prep2, vis: Option<&Vis2>) -> Vec<usize> {
        let qm: Vec<f64> = (0..ix.k()).map(|ci| ix.qm(&pr.q64, ci)).collect();
        self.order_qm(ix, &qm, vis, 0)
    }
}

/// The confidence dial, fitted on corpus pseudo-queries. It cuts only the upper side of each item interval, the side
/// that prunes; lower bounds stay certified. Each level's factor for a miss rate eps is the (1 - eps) quantile of
/// (true - estimate) / half-width over the intervals that level computed, in a verified threshold query (index path),
/// for the items scoring at least the threshold, clipped to [0, 1]; eps = 0 gives 1 everywhere, the exact mode.
/// A pseudo-query whose row is past the index is a held-out query, not a stored row.
/// The fit is for knn2_fast at k = kk: the threshold is the pseudo-query's max(kk, 10)-th best score, every level gets
/// a factor, and with `recall_too` each eps's recall@kk is that of knn2_fast over every cluster.
pub struct Dial {
    pub eps: Vec<f64>,
    pub factors: Vec<Vec<f32>>, // per eps, per level
    pub recall: Vec<f64>,       // per eps, on the pseudo-queries
}
impl Dial {
    pub fn for_eps(&self, e: f64) -> &[f32] {
        let i = self.eps.iter().position(|&x| (x - e).abs() <= 1e-12 * e.max(1e-12)).expect("no dial fitted for that eps");
        &self.factors[i]
    }
    pub fn fit(ix: &Index2, pseudo: &[(usize, Vec<f32>, Vec<u32>)], plan: Plan, recall_too: bool, kk: usize, ap: &Approx) -> Dial {
        let nl = ix.meta.nl();
        let pidx = Plan { mode: PlanMode::Index, ..plan };
        let kthr = kk.max(10);
        // per pseudo-query: its errors and its kk nearest other rows
        ERRS.store(true, std::sync::atomic::Ordering::Relaxed);
        let per: Vec<(Vec<(u8, f32)>, Vec<u32>)> = pseudo.par_iter().map(|(row, q, _)| {
            let pr = prep2(ix, q);
            let best = scan_knn(ix, &pr.q16, &pr.q32, pr.qn, kthr.max(kk + 1), None);
            let t = best[kthr - 1].0;
            let me = ix.row_ent.get(*row).copied().unwrap_or(u32::MAX);
            let gt: Vec<u32> = best.iter().map(|x| x.1).filter(|&e| e != me).take(kk).collect();
            let o = Opts2 { vis: None, verify: true, want_iv: false, plan: pidx };
            (threshold2(ix, &pr, t, &o).st.errs, gt)
        }).collect();
        ERRS.store(false, std::sync::atomic::Ordering::Relaxed);
        let mut by_level: Vec<Vec<f32>> = vec![Vec::new(); nl];
        for (errs, _) in &per {
            for e in errs {
                by_level[e.0 as usize].push(e.1);
            }
        }
        for v in &mut by_level {
            v.sort_by(|a, b| a.partial_cmp(b).unwrap());
        }
        let eps = vec![0.0, 1e-5, 1e-4, 1e-3, 3e-3, 1e-2, 3e-2, 0.1, 0.2];
        let factors: Vec<Vec<f32>> = eps.iter().map(|&e| by_level.iter().map(|v| {
            if e == 0.0 || v.is_empty() { 1.0 } else { v[(((1.0 - e) * v.len() as f64) as usize).min(v.len() - 1)].clamp(0.0, 1.0) }
        }).collect()).collect();
        // recall over every cluster, per eps, when asked
        let mut recall = Vec::new();
        for f in factors.iter().filter(|_| recall_too) {
            let rec: f64 = pseudo.par_iter().zip(&per).map(|((row, q, _), (_, gt))| {
                let me = ix.row_ent.get(*row).copied().unwrap_or(u32::MAX);
                let out = knn2_fast(ix, ap, q, kk + 1, None, ix.k(), Some(f), plan);
                let got: Vec<u32> = out.ents.iter().map(|x| x.1).filter(|&e| e != me).take(kk).collect();
                got.iter().filter(|e| gt.contains(e)).count() as f64 / gt.len() as f64
            }).sum::<f64>() / pseudo.len() as f64;
            recall.push(rec);
        }
        Dial { eps, factors, recall }
    }
}

/// The level the seed reads: the deepest that ends within 16 bytes an item, else the first.
pub fn seed_level(ix: &Index2) -> usize {
    (0..ix.meta.nl()).rev().find(|&l| ix.meta.level_bytes(l) <= 16).unwrap_or(0)
}

/// A first k-th best score: the visible items of the 64 clusters with the largest bound, taken by centre score until
/// 2,000 are read at the seed's level (`seed_level`), and the best 2k + 8 of those by interval midpoint scored exactly.
pub fn seed2(ix: &Index2, pr: &Prep2, kk: usize, vis: Option<&Vis2>, st: &mut Stats) -> f64 {
    let k = ix.k();
    let rr = ix.x2.sqrt();
    let live: Vec<usize> = (0..k).filter(|&ci| vis.map_or(ix.cl[ci].r1 > ix.cl[ci].r0, |v| v.cl_cnt[ci] > 0)).collect();
    let mut cand: Vec<(f64, usize)> = if ix.nukey.is_empty() && (ix.nanch == 0 || pr.opts & super::opts::TABLE_NO_SEED != 0) {
        // no support table: each cluster's largest upper bound from its centre
        pr.qms(ix, Some(&live));
        live.iter().map(|&ci| (centre_cap(ix, pr, ci), ci)).collect()
    } else if ix.nukey.is_empty() {
        let Anc { a, beta, rho } = pr.anc(ix);
        live.iter().map(|&ci| {
            let (hi, lo) = table_of(ix, a, ci);
            let bh = if beta >= 0.0 { beta * hi } else { beta * lo };
            (bh + rho * rr, ci)
        }).collect()
    } else {
        setup_live_groups(ix, pr, &live, st);
        live.iter().map(|&ci| {
            let qm = pr.qm(ix, ci);
            (NuCut::new(ix, ci, pr, pr.gq[ix.cl[ci].g].get().unwrap(), qm).bounds(ix.cl[ci].numax).1, ci)
        }).collect()
    };
    cand.sort_by(|x, y| y.0.partial_cmp(&x.0).unwrap());
    cand.truncate(64);
    let clusters: Vec<usize> = cand.iter().map(|&(_, ci)| ci).collect();
    let seed_iv = probe(ix, pr, by_centre(ix, pr, clusters), vis, seed_level(ix), 2000, st);
    let take = (2 * kk + 8).min(seed_iv.len());
    let mut ex: Vec<f64> = seed_iv[..take].iter().map(|x| exact_value2(ix, pr, x.0 as usize)).collect();
    st.full_reads += take as u64;
    ex.sort_by(|a, b| b.partial_cmp(a).unwrap());
    if ex.len() >= kk { ex[kk - 1] } else { f64::NEG_INFINITY }
}


/// The rows `seed_rows` scores at least: the visible rows of whole clusters, taken until this many (or 4 k) are read.
pub const SEED_ROWS: usize = 1024;

/// A first k-th best score from stored vectors: the visible rows of the clusters of largest q.m / |m| (the anchor
/// search's ranking in f32, among the 64 largest), whole clusters until `SEED_ROWS` or 4 k rows are read, scored in f32; the
/// k-th best of those less twice the f32 products' error bound (`full_err2`), so that k visible items score at least
/// it. Minus infinity when fewer than k are read.
pub fn seed_rows(ix: &Index2, pr: &Prep2, kk: usize, vis: Option<&Vis2>, st: &mut Stats) -> f64 {
    let live: Vec<usize> = (0..ix.k()).filter(|&ci| visible_in(ix, vis, ci) > 0).collect();
    pr.anc_among(ix, Some(&live));
    // q.m / |m|: the anchor search's f32 products where the anchors are the centres' directions
    let s32 = pr.anc_scores().filter(|_| ix.anc_centres && ix.nanch == ix.k());
    let mut by: Vec<(f64, usize)> = live.iter().map(|&ci| (s32.map_or_else(|| pr.qm(ix, ci) / ix.cl[ci].mn, |s| s[ci] as f64), ci)).collect();
    let top = by.len().min(64);
    if top < by.len() {
        by.select_nth_unstable_by(top - 1, |a, b| b.0.total_cmp(&a.0));
        by.truncate(top);
    }
    by.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
    let want = SEED_ROWS.max(4 * kk);
    let mut rows: Vec<u32> = Vec::with_capacity(want + 1024);
    for &(_, ci) in &by {
        let c = &ix.cl[ci];
        match vis {
            None => rows.extend(c.r0 as u32..c.r1 as u32),
            Some(v) => rows.extend_from_slice(v.rows_in(c.r0, c.r1)),
        }
        if rows.len() >= want {
            break;
        }
    }
    st.touched += rows.len() as u64;
    let mut best = TopK { kk, h: std::collections::BinaryHeap::with_capacity(kk + 1) };
    best.score(ix, pr, &rows, st);
    if best.full() { best.kth() - 2.0 * full_err2(ix, pr) } else { f64::NEG_INFINITY }
}

/// The k best (score, entity) seen so far, as a min-heap on score.
struct TopK {
    kk: usize,
    h: std::collections::BinaryHeap<std::cmp::Reverse<Scored>>,
}
#[derive(PartialEq)]
struct Scored(f64, u32);
impl Eq for Scored {}
impl PartialOrd for Scored {
    fn partial_cmp(&self, o: &Self) -> Option<std::cmp::Ordering> {
        Some(self.cmp(o))
    }
}
impl Ord for Scored {
    fn cmp(&self, o: &Self) -> std::cmp::Ordering {
        self.0.total_cmp(&o.0).then(o.1.cmp(&self.1))
    }
}
impl TopK {
    fn full(&self) -> bool {
        self.h.len() >= self.kk
    }
    /// The k-th best score, or -inf until k are held.
    fn kth(&self) -> f64 {
        if self.full() { self.h.peek().unwrap().0 .0 } else { f64::NEG_INFINITY }
    }
    fn push(&mut self, s: f64, e: u32) {
        if !self.full() {
            self.h.push(std::cmp::Reverse(Scored(s, e)));
        } else if s > self.kth() {
            self.h.pop();
            self.h.push(std::cmp::Reverse(Scored(s, e)));
        }
    }
    /// Scores `rows` from their stored vectors (f32 products) and keeps the k best.
    fn score(&mut self, ix: &Index2, pr: &Prep2, rows: &[u32], st: &mut Stats) {
        self.score_sums::<false>(ix, pr, rows, st);
    }

    /// `score`, returning with SUMS the sum of the scores and of their squares (else zeros). Rows are scored four at
    /// a time, the next four (or the rows past the last four) read ahead meanwhile (`kernel::dot_f16_x4_next`), the
    /// first four before; the products are those of `kernel::dot_f16_x4`.
    fn score_sums<const SUMS: bool>(&mut self, ix: &Index2, pr: &Prep2, rows: &[u32], st: &mut Stats) -> (f64, f64) {
        st.full_reads += rows.len() as u64;
        let (mut a, mut b) = (0f64, 0f64);
        let row = |r: u32| ix.full_row_f16(r as usize);
        for &r in &rows[..rows.len().min(4)] {
            crate::kernel::prefetch_row(row(r));
        }
        let mut ch = rows.chunks_exact(4);
        let tail = rows.len() / 4 * 4;
        for (g, r) in (&mut ch).enumerate() {
            // the next four, or the rows past the last four (repeated to make four), or these again
            let nx = 4 * g + 4;
            let next: [&[u16]; 4] = core::array::from_fn(|i| row(if nx < tail { rows[nx + i] } else if tail < rows.len() { rows[tail + i % (rows.len() - tail)] } else { r[i] }));
            let sc = unsafe { crate::kernel::dot_f16_x4_next(&pr.q32, [0, 1, 2, 3].map(|i| row(r[i])), next) };
            for i in 0..4 {
                let x = sc[i] as f64;
                if SUMS {
                    a += x;
                    b += x * x;
                }
                self.push(x, ix.row_ent[r[i] as usize]);
            }
        }
        for &r in ch.remainder() {
            let x = unsafe { crate::kernel::dot_f16(&pr.q32, ix.full_row_f16(r as usize)) } as f64;
            if SUMS {
                a += x;
                b += x * x;
            }
            self.push(x, ix.row_ent[r as usize]);
        }
        (a, b)
    }
}

/// Approximate k-NN, best-first over the first `nprobe` clusters in the order of `ap`, reading only visible rows.
/// Until k items are held, a cluster's visible items are scored from their stored vectors. After that, each cluster
/// runs as a threshold query at the running k-th best score: the key range and the levels drop an item once its upper
/// bound falls below it, each level's half-width scaled by `dial`, and the items left (or taken in by a certified
/// lower bound) are scored from their stored vectors into the k best. A cluster with too few visible items to pay for
/// the index path's per-cluster setup, by the fixed `COSTS` (at most about 129 visible items), has every visible item
/// scored, batched with other such clusters in row order. That cut-off was about 240 under the timed constants this
/// replaced, so clusters of 130-240 visible items now take the index path, where `dial` applies: approximate results
/// with a dial can differ from before (without one they are exact up to the f32 products either way). No dial and every
/// cluster is exact up to the f32 products.
pub fn knn2_fast(ix: &Index2, ap: &Approx, q: &[f32], kk: usize, vis: Option<&Vis2>, nprobe: usize, dial: Option<&[f32]>, plan: Plan) -> KnnOut2 {
    assert!(kk > 0, "knn2_fast needs k of at least 1");
    let tm = Timer::new();
    let nl = ix.meta.nl();
    let t0 = tick();
    let mut pr = prep2(ix, q).unit();
    if let Some(d) = dial {
        pr.dial = d.to_vec();
    }
    // the order ranks every cluster by f32 products (`Approx::centre_scores`); q.m in f64, which the bounds take, is computed for the probed
    // clusters only (and for every centre when a cluster on the index path first asks for the anchor)
    let qmo = ap.centre_scores(ix, &pr.q32);
    let mut st = Stats::new(nl);
    let order = ap.order_qm(ix, &qmo, vis, nprobe);
    pr.qms(ix, Some(&order));
    st.cyc[P_PLAN] += tick() - t0;
    // the groups of the probed clusters with too many visible rows to be scored directly, set up together: each
    // rotation is read once for all of them, not once per group
    let mut gs: Vec<usize> = order.iter().filter(|&&ci| {
        let nv = vis.map_or(ix.cl[ci].r1 - ix.cl[ci].r0, |v| v.cl_cnt[ci] as usize);
        nv as f64 * COSTS.full_us > COSTS.index_us(nv, 1.0)
    }).map(|&ci| ix.cl[ci].g).collect();
    gs.sort_unstable();
    gs.dedup();
    setup_groups(ix, &pr, &gs, &mut st);
    let mut rd = KnnReader::new(ix, &pr, vis, kk, plan, st);
    for ci in order {
        rd.visit(ci, KnnPath::Rule);
    }
    let (ents, mut st) = rd.finish();
    st.cyc[P_QUERY] += tick() - t0;
    let ents = ents.into_iter().map(|(v, e)| (pr.from_w(v), e)).collect();
    KnnOut2 { ents, st, t_seed: 0.0, t_sweep: tm.ms(), t_sel: 0.0, npow: ix.meta.npow }
}

/// How `KnnReader::visit` reads a cluster: by `knn2_fast`'s rule (its visible rows scored directly when the fixed
/// `COSTS` say the index path's setup would not pay, at most about 129 of them), or as a plan chose. Whatever the path,
/// a cluster whose visible rows all fit among the k best not yet held is scored directly.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum KnnPath {
    Rule,
    /// every visible row scored from its stored vector
    Direct,
    /// the index path at the running k-th best once k items are held (before, the visible rows fill the k best directly)
    Index,
}

/// Approximate k-NN over clusters given one at a time (`visit`), reading only visible rows, the k best kept from
/// stored vectors. Until k items are held, a cluster's visible items are scored from their stored vectors. After that,
/// a cluster on the index path runs as a threshold query at the running k-th best score: the key range and the levels
/// drop an item once its upper bound falls below it, each level's half-width scaled by the query's dial
/// (`Prep2::dial`), and the items left (or taken in by a certified lower bound) are scored from their stored vectors
/// into the k best. Directly scored clusters are batched in row order.
pub struct KnnReader<'a> {
    ix: &'a Index2,
    pr: &'a Prep2,
    vis: Option<&'a Vis2>,
    kk: usize,
    plan: Plan,
    top: TopK,
    sv: State,
    rows_in: Vec<u32>,
    pend: Vec<u32>,
    flat: Vec<u32>,
    /// the batched clusters whose rows' moments are kept (`visit_z`): first row, end row, mu and sigma
    zcl: Vec<(usize, usize, f64, f64)>,
    /// over those clusters' rows once scored, z = (s - mu) / sigma: count, sum and sum of squares (`take_z`)
    z: (f64, f64, f64),
    /// psi of the deterministic levels' width (`with_width`)
    width: Option<f64>,
    /// the randomised levels the index path reads (`lean`, `gated`); gated, per group the savings its clusters forwent
    /// while it was not rotated
    rand: RandLevels,
    lost: Vec<f64>,
    /// the clusters whose gate decided, and of those, sent their survivors through the randomised levels
    pub gated_cl: usize,
    pub rand_cl: usize,
    /// |q|^2 of the query's f32 values, once a rule needs it
    qq: Option<f64>,
    /// the next cluster's coefficients on its order directions when the caller has them (`visit` takes them)
    pub coef: Option<[f32; super::order::R_MAX]>,
    /// a cluster's candidates (local indices), the storage kept from cluster to cluster
    cands: Vec<u32>,
    /// the next cluster's centre score and sorted range at a running k-th best when the caller has them (`Cut2`):
    /// `visit` takes them for that cluster at that k-th best instead of finding them again
    pub cut: Option<Cut2>,
    pub st: Stats,
}

/// A cluster's centre score in f64 (`Prep2::qm`) and its sorted range (`sorted_range2`) at a running k-th best t.
#[derive(Clone, Copy, Debug)]
pub struct Cut2 {
    pub ci: usize,
    pub t: f64,
    pub qm: f64,
    pub range: (usize, usize, usize, usize),
}

impl Cut2 {
    /// Cluster ci's centre score and sorted range at t (the anchor found).
    pub fn new(ix: &Index2, pr: &Prep2, ci: usize, t: f64) -> Cut2 {
        let qm = pr.qm(ix, ci);
        Cut2 { ci, t, qm, range: sorted_range2(ix, ci, &cut_params2(ix, ci, pr, qm), t) }
    }
}

/// The survivor state goes back to its thread for the next reader (`State::give`).
impl Drop for KnnReader<'_> {
    fn drop(&mut self) {
        std::mem::take(&mut self.sv).give();
    }
}

impl<'a> KnnReader<'a> {
    pub fn new(ix: &'a Index2, pr: &'a Prep2, vis: Option<&'a Vis2>, kk: usize, plan: Plan, st: Stats) -> KnnReader<'a> {
        assert!(matches!(ix.full, Full2::Real { .. }), "approximate k-NN scores from stored vectors");
        let top = TopK { kk, h: std::collections::BinaryHeap::with_capacity(kk + 1) };
        KnnReader { ix, pr, vis, kk, plan, top, sv: State::take(), rows_in: Vec::new(), pend: Vec::new(), flat: Vec::new(), zcl: Vec::new(), z: (0.0, 0.0, 0.0), width: None, rand: RandLevels::All, lost: Vec::new(), gated_cl: 0, rand_cl: 0, qq: None, coef: None, cands: Vec::new(), cut: None, st }
    }

    /// The reader with the index path ending at the deterministic levels: the rows they leave are scored from their
    /// stored vectors, with no randomised level read, so no group is rotated (`RandLevels::Never`).
    pub fn lean(mut self) -> KnnReader<'a> {
        self.rand = RandLevels::Never;
        self
    }

    /// The lean reader with each index-path cluster's survivors sent through the randomised levels (at the query's
    /// dial) when the measured costs `m` say they pay (`RandGate::enters`): their stored vectors against the
    /// randomised levels' rows and tables, plus the group's rotations while it is not rotated. A group's rotations are
    /// bought as skis are (as `adaptive::Adaptive::knn` buys its setup): while it is not rotated, the savings its
    /// clusters would have had are summed, and the cluster whose saving takes the sum to the rotations' cost rotates it.
    pub fn gated(mut self, m: &crate::v2::adaptive::Measured) -> KnnReader<'a> {
        let io_us = if reads_priced(self.ix) { self.plan.io_us } else { 0.0 };
        let g = RandGate { row_us: m.row_us, io_us, rcl_us: m.rcl_us, rrow_us: m.rrow_us, rot_us: m.rot_us };
        self.rand = if g.can_pay() { RandLevels::Gated(g) } else { RandLevels::Never };
        self.lost = vec![0.0; self.ix.groups.len()];
        self
    }

    /// Scores `rows` from their stored vectors into the k best (for timing the reads).
    pub(crate) fn score_rows(&mut self, rows: &[u32]) {
        self.top.score(self.ix, self.pr, rows, &mut self.st);
    }

    /// Cluster ci opened on the index path as this reader opens it, and its group's setup (made when new): at its level
    /// width when the reader has one, reading the randomised levels as the reader does (a gated reader's gate pricing
    /// the group's rotations at what they still cost: nothing once rotated, else less the savings its clusters forwent).
    pub(crate) fn open_at_width(&mut self, ci: usize, qm: f64, coef: Option<[f32; super::order::R_MAX]>, t: f64) -> (CQ2, &'a GQ2) {
        let (ix, pr, g) = (self.ix, self.pr, self.ix.cl[ci].g);
        let gq = get_gq2(ix, pr, g, &mut self.st);
        let tq = tick();
        let mut cq = open_cluster_st(ix, ci, gq, pr, qm, self.plan, self.plan.int_det, Some(&mut self.st));
        if let Some(psi) = self.width {
            self.width(ci, gq, &mut cq, psi, coef, t);
        }
        cq.rand_levels = match self.rand {
            RandLevels::Gated(gt) => RandLevels::Gated(RandGate { rot_us: if gq.rot.get().is_some() { 0.0 } else { (gt.rot_us - self.lost[g]).max(0.0) }, ..gt }),
            r => r,
        };
        self.st.cyc[P_CLSETUP] += tick() - tq;
        (cq, gq)
    }

    /// The reader with each cluster's deterministic levels on the index path read at its level width for `psi` (at
    /// least 0; infinity is the certified width; `CQ2::set_width`), not at the query's dial.
    pub fn with_width(mut self, psi: f64) -> KnnReader<'a> {
        assert!(psi >= 0.0, "the level width needs a psi of at least 0, not {psi}");
        self.width = Some(psi);
        self
    }

    /// Cluster ci's level width on `cq` (its group's setup `gq`) at the running k-th best t, from its coefficients on
    /// its order directions (given by the caller, else computed as its sigma computes them): tau^2 from the W2 forms
    /// (`w2_tau2`) and sigma_c(q) from the same coefficients, as `adaptive::sigma_of` computes it.
    fn width(&mut self, ci: usize, gq: &GQ2, cq: &mut CQ2, psi: f64, coef: Option<[f32; super::order::R_MAX]>, t: f64) {
        let (ix, st) = (self.ix, self.ix.order.as_ref().unwrap());
        let a = coef.unwrap_or_else(|| st.coefs_of(ci, ix.n(), &self.pr.q32));
        let tau2 = w2_tau2(ix, ci, gq, cq.alr as f64, &a[..st.r]);
        #[cfg(test)]
        if WIDTH_HOOK_ON.load(std::sync::atomic::Ordering::Relaxed) {
            if let Some(h) = WIDTH_HOOK.read().unwrap().as_ref() {
                let d = h(&WidthCall { ix, pr: self.pr, ci, gq, cq, a: &a[..st.r], psi, t, tau2 });
                cq.ddial[..ix.meta.ndl()].copy_from_slice(&d[..ix.meta.ndl()]);
                return;
            }
        }
        let qq = *self.qq.get_or_insert_with(|| self.pr.q32.iter().map(|&x| x as f64 * x as f64).sum());
        let (r, lam) = (st.r, &st.lam[ci * st.r..(ci + 1) * st.r]);
        let (v, pp) = a[..r].iter().zip(lam).fold((0f64, 0f64), |(v, pp), (&x, &l)| (v + l as f64 * x as f64 * x as f64, pp + x as f64 * x as f64));
        let sigma = (v + st.rest(ci) * (qq - pp).max(0.0)).max(0.0).sqrt();
        cq.set_width(ix, ci, psi, &tau2, (t - cq.qm as f64) / sigma, sigma);
    }

    /// The batched directly scored rows, scored in row order; the rows of the clusters given by `visit_z` (contiguous
    /// in row order) add their moments.
    fn flush(&mut self) {
        let tf = tick();
        self.flat.sort_unstable();
        self.zcl.sort_unstable_by_key(|x| x.0);
        let mut i = 0;
        for &(r0, r1, mu, sg) in &self.zcl {
            let a = i + self.flat[i..].partition_point(|&r| (r as usize) < r0);
            let b = a + self.flat[a..].partition_point(|&r| (r as usize) < r1);
            self.top.score(self.ix, self.pr, &self.flat[i..a], &mut self.st);
            let (s1, s2) = self.top.score_sums::<true>(self.ix, self.pr, &self.flat[a..b], &mut self.st);
            let n = (b - a) as f64;
            self.z.0 += n;
            self.z.1 += (s1 - n * mu) / sg;
            self.z.2 += (s2 - 2.0 * mu * s1 + n * mu * mu) / (sg * sg);
            i = b;
        }
        self.top.score(self.ix, self.pr, &self.flat[i..], &mut self.st);
        self.zcl.clear();
        self.flat.clear();
        self.st.cyc[P_FULL] += tick() - tf;
    }

    /// The moments of z = (s - mu) / sigma over the rows of the clusters read by `visit_z` and scored since the last
    /// call (count, sum, sum of squares), and starts them again.
    pub fn take_z(&mut self) -> (f64, f64, f64) {
        std::mem::take(&mut self.z)
    }

    /// `visit` cluster ci directly, its visible rows' z = (s - mu) / sigma added to the moments (`take_z`) once they are
    /// scored; mu and sigma are the cluster's centre score and spread along the query.
    pub fn visit_z(&mut self, ci: usize, mu: f64, sigma: f64) {
        let c = &self.ix.cl[ci];
        if sigma > 0.0 {
            self.zcl.push((c.r0, c.r1, mu, sigma));
        }
        self.visit(ci, KnnPath::Direct);
    }

    /// Reads cluster ci's visible rows by `path`.
    pub fn visit(&mut self, ci: usize, path: KnnPath) {
        let (ix, pr, vis, kk) = (self.ix, self.pr, self.vis, self.kk);
        let coef = self.coef.take();
        let given = self.cut.take();
        let c = &ix.cl[ci];
        let nv = vis.map_or(c.r1 - c.r0, |v| v.cl_cnt[ci] as usize);
        let fits = !self.top.full() && self.top.h.len() + self.flat.len() + nv <= kk;
        let direct = match path {
            KnnPath::Rule => (self.top.full() && nv as f64 * COSTS.full_us <= COSTS.index_us(nv, 1.0)) || fits,
            KnnPath::Direct => true,
            KnnPath::Index => fits,
        };
        if direct {
            match vis {
                None => self.flat.extend(c.r0 as u32..c.r1 as u32),
                Some(v) => self.flat.extend_from_slice(v.rows_in(c.r0, c.r1)),
            }
            self.st.touched += nv as u64;
            if self.flat.len() >= 256 || !self.top.full() {
                self.flush();
            }
            return;
        }
        self.flush();
        // the visit's prelude (its centre score, sorted range and candidates) is P_CUT's
        let tc = tick();
        let t = self.top.kth();
        self.rows_in.clear();
        self.pend.clear();
        // the caller's centre score and sorted range when they are this cluster's at this k-th best (found again under
        // the timing arm `opts::CUT_AGAIN`)
        let given = given.filter(|g| g.ci == ci && g.t.to_bits() == t.to_bits() && pr.opts & super::opts::CUT_AGAIN == 0);
        let qm = given.map_or_else(|| pr.qm(ix, ci), |g| g.qm);
        let (u0, u1, d0, d1) = if self.top.full() && ix.nukey.is_empty() { given.map_or_else(|| sorted_range2(ix, ci, &cut_params2(ix, ci, pr, qm), t), |g| g.range) } else { (c.r0, c.r1, c.r0, c.r1) };
        // the key alone takes these in
        if u0 < d0 || d1 < u1 {
            match vis {
                None => self.pend.extend((u0 as u32..d0 as u32).chain(d1 as u32..u1 as u32)),
                Some(v) => {
                    let pend = &mut self.pend;
                    v.each(u0, d0, |r| pend.push(r as u32));
                    v.each(d1, u1, |r| pend.push(r as u32));
                }
            }
        }
        // the visible rows of [d0, d1) from the sorted list, not by testing every row (into the reader's storage; into a
        // list allocated afresh under the timing arm `opts::CAND_ALLOC`)
        let mut cands = if pr.opts & super::opts::CAND_ALLOC != 0 { Vec::new() } else { std::mem::take(&mut self.cands) };
        cands.clear();
        match vis {
            None => cands.extend((0..(d1 - d0) as u32).map(|i| i + (d0 - c.r0) as u32)),
            Some(v) => cands.extend(v.rows_in(d0, d1).iter().map(|&r| r - c.r0 as u32)),
        }
        self.st.cyc[P_CUT] += tick() - tc;
        if !self.top.full() && cands.len() > kk - self.top.h.len() {
            // enough here to fill the k best: score the items nearest the centre direction (largest key), then run the
            // rest against the k-th of those
            let keep = cands.len() - (kk - self.top.h.len());
            let rows: Vec<u32> = cands[keep..].iter().map(|&i| (c.r0 + i as usize) as u32).collect();
            cands.truncate(keep);
            self.st.touched += rows.len() as u64;
            self.top.score(ix, pr, &rows, &mut self.st);
        }
        let t = self.top.kth();
        self.st.range_in += self.pend.len() as u64;
        self.st.range_out += ((u0 - c.r0) + (c.r1 - u1)) as u64;
        self.st.touched += (cands.len() + self.pend.len()) as u64;
        if !cands.is_empty() {
            let d = cands.len() as f64 / nv.max(1) as f64;
            // the group's setup is left out: charged to the first cluster of each group, it sends that cluster's items
            // to their full vectors, which reads far more and saves no time
            if self.top.full() && (path == KnnPath::Index || cands.len() as f64 * COSTS.full_us > COSTS.index_us(cands.len(), d)) {
                self.st.clusters_open += 1;
                let (mut cq, gq) = self.open_at_width(ci, qm, coef, t);
                let rotated = gq.rot.get().is_some();
                let mut out = RunOut::new(&mut self.rows_in, &mut self.pend, None);
                unsafe { run_cluster(ix, ci, pr, gq, &mut cq, &cands, t, Mode2::Thr, false, &mut self.sv, &mut self.st, &mut out) };
                if let (RandLevels::Gated(g), Some(d)) = (cq.rand_levels, out.gated.filter(|d| d.live > 0)) {
                    self.gated_cl += 1;
                    self.rand_cl += d.entered as usize;
                    // a cluster of a group not rotated whose randomised levels would have saved adds to its group's sum
                    if !rotated && !d.entered {
                        self.lost[c.g] += g.saving(d.live, c.r1 - c.r0).max(0.0);
                    }
                }
                self.sv.recycle(&mut cq);
            } else {
                self.pend.extend(cands.iter().map(|&i| (c.r0 + i as usize) as u32));
            }
        }
        self.cands = cands;
        let tf = tick();
        self.top.score(ix, pr, &self.rows_in, &mut self.st);
        self.top.score(ix, pr, &self.pend, &mut self.st);
        self.st.cyc[P_FULL] += tick() - tf;
    }

    /// The running k-th best score (-inf until k are held), with the batched rows scored first.
    pub fn kth(&mut self) -> f64 {
        self.flush();
        self.top.kth()
    }

    /// Holds k placeholder items scoring `t` (entity u32::MAX), as if k had been found at t: for timing a cluster's
    /// read at a given running k-th best.
    pub(super) fn prime(&mut self, t: f64) {
        while !self.top.full() {
            self.top.push(t, u32::MAX);
        }
    }

    /// The k best (score, entity), best first (the lower entity first among equal scores), and the work done.
    pub fn finish(mut self) -> (Vec<(f64, u32)>, Stats) {
        self.flush();
        let mut ents: Vec<(f64, u32)> = std::mem::take(&mut self.top.h).into_iter().map(|x| (x.0 .0, x.0 .1)).collect();
        ents.sort_by(answer_order);
        (ents, std::mem::take(&mut self.st))
    }
}

/// The order of a k-NN answer's (score, entity): the higher score first, the lower entity among equal scores.
pub fn answer_order(a: &(f64, u32), b: &(f64, u32)) -> std::cmp::Ordering {
    b.0.partial_cmp(&a.0).unwrap().then(a.1.cmp(&b.1))
}

/// The entities `ents` in true score order for the query `pr` (`answer_order` on each one's exact score,
/// `exact_value2`): the order exact k-NN's answer would have if it scored every item. Exact k-NN does not (`knn2`
/// returns an item certified among the k best without its score as +inf, ahead of the rest in no particular order),
/// so a prefix of its answer is not the true answer at a smaller k until ordered here. One stored vector read and
/// scored an entity (n f16 values each, as `knn2` scores a finalist), and a sort.
pub fn order_by_score(ix: &Index2, pr: &Prep2, ents: &mut Vec<u32>) {
    let mut s: Vec<(f64, u32)> = ents.iter().map(|&e| (exact_value2(ix, pr, ix.row_of_ent(e)), e)).collect();
    s.sort_by(answer_order);
    ents.clear();
    ents.extend(s.into_iter().map(|x| x.1));
}

/// Exact k-NN. The planner may send the query to a scan of the visible set (every row without one) before anything
/// else (`Plan::scan_first`), or after the seed (`plan2` at the seed's k-th score); otherwise the threshold query at
/// the seed's k-th score runs as planned and the selection refines the survivors' intervals until the k best are
/// certain. The seed is `seed_rows` with the stored vectors in memory, else `seed2`.
pub fn knn2(ix: &Index2, q: &[f32], kk: usize, vis: Option<&Vis2>, plan: Plan) -> KnnOut2 {
    let tm = Timer::new();
    let nl = ix.meta.nl();
    let stored = matches!(ix.full, Full2::Real { .. });
    let scan = |st: Stats, t_seed: f64| {
        let (q16, q32, qn) = query_f16(q);
        let ents = scan_knn(ix, &q16, &q32, qn, kk, vis);
        let mut st = st;
        st.full_reads += vis.map_or(ix.nrows, |v| v.rows.len()) as u64;
        KnnOut2 { ents, st, t_seed, t_sweep: tm.ms() - t_seed, t_sel: 0.0, npow: ix.meta.npow }
    };
    if stored && plan.scan_first(ix, vis, kk) {
        return scan(Stats::new(nl), 0.0);
    }
    let pr = prep2(ix, q).unit();
    let mut st = Stats::new(nl);
    // the seed from stored vectors in memory; from the levels where there are none, or where their reads are priced
    let rows_seed = stored && !reads_priced(ix);
    let tau1 = if rows_seed { seed_rows(ix, &pr, kk, vis, &mut st) } else { seed2(ix, &pr, kk, vis, &mut st) };
    let t_seed = tm.ms();
    let o = Opts2 { vis, verify: false, want_iv: true, plan };
    let sw = match plan2(ix, &pr, tau1, &o) {
        Planned::Scan if stored => return scan(st, t_seed),
        Planned::Scan => scan_visible(ix, &pr, tau1, vis, true, plan.pscan),
        Planned::Run { pre, use_idx, cut_cyc } => run_planned(ix, &pr, tau1, &o, &pre, &use_idx, cut_cyc),
    };
    st.add(&sw.st);
    let t_sweep = tm.ms() - t_seed;
    let mut cands: Vec<(u32, f64, f64, usize, bool)> = Vec::new();
    let mut seen = std::collections::HashSet::new();
    for &(r, v) in &sw.exact {
        if seen.insert(r) {
            cands.push((r, v, v, nl, true));
        }
    }
    for &(r, lb, ub, lv) in &sw.iv {
        if !seen.insert(r) {
            continue;
        }
        let next = if lv >= 254 { 0usize } else { lv as usize + 1 };
        cands.push((r, lb as f64, ub as f64, next, false));
    }
    let mut rf = Refiner::new(ix, &pr);
    let mut fin: Vec<(f64, u32)> = select_knn(cands, kk, nl, |req| rf.refine(req, &mut st), |r| exact_value2(ix, &pr, r as usize))
        .into_iter().map(|(v, r)| (pr.from_w(v), ix.row_ent[r as usize])).collect();
    fin.sort_by(answer_order);
    fin.truncate(kk);
    let t_sel = tm.ms() - t_seed - t_sweep;
    KnnOut2 { ents: fin, st, t_seed, t_sweep, t_sel, npow: ix.meta.npow }
}

/// The k best of `cands` (row, lower bound, upper bound, next level, exact), refining intervals a level at a time:
/// `refine` takes the (row, level) pairs of a round and gives each row's interval at that level, its exact score
/// (lower = upper) at level `nl`. A candidate
/// is dropped when at least k other candidates have a lower bound above its upper bound, and certified when at most
/// k - 1 others have an upper bound at or above its lower bound; an exact score replaces the interval. Intervals are
/// intersected across levels. Returns the survivors with their exact scores, or +inf where certified without one; the
/// caller keeps the k largest. The answer is exact when every upper bound of the true k best holds and every lower bound of every
/// other candidate holds, whatever the other sides do; the candidates must contain the k best.
pub fn select_knn(mut cands: Vec<(u32, f64, f64, usize, bool)>, kk: usize, nl: usize, mut refine: impl FnMut(&[(u32, usize)]) -> Vec<(f64, f64)>, mut exact: impl FnMut(u32) -> f64) -> Vec<(f64, u32)> {
    let desc = |v: &mut Vec<f64>| v.sort_by(|a, b| b.partial_cmp(a).unwrap());
    // the candidate's own bound is left out of each count
    let certified = |c: &(u32, f64, f64, usize, bool), ubs: &[f64]| ubs.partition_point(|&u| u >= c.1) - ((c.2 >= c.1) as usize) < kk;
    loop {
        if cands.len() <= kk {
            break;
        }
        let mut lbs: Vec<f64> = cands.iter().map(|c| c.1).collect();
        desc(&mut lbs);
        cands.retain(|c| lbs.partition_point(|&l| l > c.2) - ((c.1 > c.2) as usize) < kk);
        if cands.len() <= kk {
            break;
        }
        let mut ubs: Vec<f64> = cands.iter().map(|c| c.2).collect();
        desc(&mut ubs);
        let todo: Vec<usize> = (0..cands.len()).filter(|&i| !cands[i].4 && !certified(&cands[i], &ubs)).collect();
        if todo.is_empty() {
            break;
        }
        let got = refine(&todo.iter().map(|&i| (cands[i].0, cands[i].3)).collect::<Vec<_>>());
        for (&i, (l, h)) in todo.iter().zip(got) {
            let c = &mut cands[i];
            *c = if c.3 >= nl { (c.0, l, h, c.3 + 1, true) } else { (c.0, l.max(c.1), h.min(c.2), c.3 + 1, false) };
        }
    }
    let mut ubs: Vec<f64> = cands.iter().map(|c| c.2).collect();
    desc(&mut ubs);
    cands.iter().map(|c| {
        let v = if c.4 { c.1 } else if certified(c, &ubs) { f64::INFINITY } else { exact(c.0) };
        (v, c.0)
    }).collect()
}

#[cfg(test)]
mod knn_tests {
    use super::select_knn;
    use rand::{Rng, SeedableRng};
    use rand_distr::{Distribution, StandardNormal};

    /// research/design-studies/bounds3/knn_onesided.py: random scores, L levels of intervals of half-width 0.6 x 0.45^l around a
    /// shifted centre; with `harmful_only` the true k best have valid upper bounds and invalid lower bounds as often as
    /// not, and every other item the reverse. Returns the number of wrong answers.
    fn wrong_answers(harmful_only: bool, trials: usize, seed: u64) -> usize {
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(seed);
        let mut bad = 0;
        for _ in 0..trials {
            let n = rng.gen_range(8..40usize);
            let k = rng.gen_range(1..6usize);
            let l = rng.gen_range(1..5usize);
            let s: Vec<f64> = (0..n).map(|_| StandardNormal.sample(&mut rng)).collect();
            let mut ord: Vec<usize> = (0..n).collect();
            ord.sort_by(|&a, &b| s[b].partial_cmp(&s[a]).unwrap());
            let mut top: Vec<u32> = ord[..k].iter().map(|&i| i as u32).collect();
            top.sort();
            let iv: Vec<Vec<(f64, f64)>> = (0..n).map(|i| (0..l).map(|lv| {
                let h = 0.6 * 0.45f64.powi(lv as i32);
                let e = if !harmful_only {
                    rng.gen_range(-h..h)
                } else if top.contains(&(i as u32)) {
                    rng.gen_range(-h..3.0 * h)
                } else {
                    rng.gen_range(-3.0 * h..h)
                };
                (s[i] + e - h, s[i] + e + h)
            }).collect()).collect();
            let cands = (0..n).map(|i| (i as u32, iv[i][0].0, iv[i][0].1, 1, false)).collect();
            let refine = |req: &[(u32, usize)]| req.iter().map(|&(r, lv)| if lv >= l { (s[r as usize], s[r as usize]) } else { iv[r as usize][lv] }).collect();
            let mut fin = select_knn(cands, k, l, refine, |r| s[r as usize]);
            fin.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
            let mut got: Vec<u32> = fin[..k.min(fin.len())].iter().map(|x| x.1).collect();
            got.sort();
            bad += (got != top) as usize;
        }
        bad
    }

    #[test]
    fn exact_when_only_the_harmful_side_of_each_interval_holds() {
        assert_eq!(wrong_answers(false, 4000, 1), 0);
        assert_eq!(wrong_answers(true, 4000, 2), 0);
    }
}

// ---------------- synthetic items (scale test) ----------------

/// Synthetic items defined in the int8 basis: x = m + V_q z with z drawn per item from the group's spectrum and a real
/// residual norm, scaled so that |m|^2 + 2 t mv.z + t^2 |z|^2 = 1 (|V_q z|^2 differs from |z|^2 by at most e_G |z|^2,
/// which the stored norm bound covers). q.x = q.m + (V_q^T q).z with V_q^T q exact.
pub struct Synth2 {
    pub sizes: Vec<usize>,
    pub rnorms: Vec<Vec<f32>>,
    pub mv: Vec<Vec<f64>>,
    pub mn: Vec<f64>,
    pub lamsc: Vec<Vec<f64>>,
    pub eg: Vec<f64>,
    pub ext: Vec<u32>,
    pub row_cl: Vec<u32>,
    pub n: usize,
    pub coff: Vec<usize>,
    pub grp: Vec<usize>,
    pub vq: Vec<Vec<f64>>, // per group, row-major V_q (for item queries)
}
impl Synth2 {
    pub fn gen(&self, c: usize, sid: u32, z: &mut [f64]) -> (i16, f64, f64) {
        use rand::{Rng, SeedableRng};
        use rand_distr::StandardNormal;
        let g = self.grp[c];
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(0x5eed_0000_0000 ^ sid as u64);
        let rn = &self.rnorms[c];
        let r = rn[rng.gen_range(0..rn.len())] as f64;
        let ls = &self.lamsc[g];
        let (mut zz, mut mz) = (0.0, 0.0);
        let mv = &self.mv[c];
        for k in 0..self.n {
            let xi: f64 = rng.sample(StandardNormal);
            z[k] = r * ls[k] * xi;
            zz += z[k] * z[k];
            mz += mv[k] * z[k];
        }
        let mn = self.mn[c];
        let (a2, b, cc) = (zz, 2.0 * mz, mn * mn - 1.0);
        let t = (-b + (b * b - 4.0 * a2 * cc).max(0.0).sqrt()) / (2.0 * a2);
        let mut mz2 = 0.0;
        for k in 0..self.n {
            z[k] *= t;
            mz2 += mv[k] * z[k];
        }
        let a = (mn * mn + mz2) / mn;
        let (ah, ex) = crate::index::key_of(a);
        (ah, ex, self.eg[g] * zz * t * t)
    }
    pub fn exact_score(&self, ix: &Index2, pr: &Prep2, row: usize) -> f64 {
        let c = self.row_cl[row] as usize;
        let mut st = Stats::new(0);
        let gq = get_gq2(ix, pr, ix.cl[c].g, &mut st);
        let mut z = vec![0f64; self.n];
        self.gen(c, self.ext[row], &mut z);
        pr.qm(ix, c) + dot64(&gq.qv, &z)
    }
    pub fn x_f64(&self, ix: &Index2, row: usize, out: &mut [f64]) {
        let c = self.row_cl[row] as usize;
        let n = self.n;
        let mut z = vec![0f64; n];
        self.gen(c, self.ext[row], &mut z);
        let v = &self.vq[self.grp[c]];
        let m = ix.centre_f64(c);
        for i in 0..n {
            out[i] = m[i] + (0..n).map(|k| v[i * n + k] * z[k]).sum::<f64>();
        }
    }
}

pub struct SynthSrc<'a> {
    pub sy: &'a Synth2,
}
impl<'a> Source2 for SynthSrc<'a> {
    fn rows(&self, _p: &Params) -> usize {
        self.sy.sizes.iter().sum()
    }
    fn size(&self, c: usize, _p: &Params) -> usize {
        self.sy.sizes[c]
    }
    fn items(&self, c: usize, _p: &Params, _gp: &GroupPlan2, _mhat: &[f64]) -> Items2 {
        let n = self.sy.n;
        let nc = self.sy.sizes[c];
        let mut z = vec![0f64; nc * n];
        let mut key: Vec<(i16, u32, usize)> = Vec::with_capacity(nc);
        let (mut x2max, mut kx) = (0f64, 0f64);
        let mut tmp = vec![0f64; n];
        for i in 0..nc {
            let sid = (self.sy.coff[c] + i) as u32;
            let (ah, ex, dev) = self.sy.gen(c, sid, &mut tmp);
            x2max = x2max.max(dev + 1e-12);
            kx = kx.max(ex);
            z[i * n..(i + 1) * n].copy_from_slice(&tmp);
            key.push((ah, sid, i));
        }
        key.sort();
        let mut zs = vec![0f64; nc * n];
        for (j, k) in key.iter().enumerate() {
            zs[j * n..(j + 1) * n].copy_from_slice(&z[k.2 * n..(k.2 + 1) * n]);
        }
        Items2 { ah: key.iter().map(|k| k.0).collect(), z: zs, ent: key.iter().map(|k| k.1).collect(), ext: key.iter().map(|k| k.1).collect(), x2max, kx, nu: Vec::new(), x16: Vec::new() }
    }
}
