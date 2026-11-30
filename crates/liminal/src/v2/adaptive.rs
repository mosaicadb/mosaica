//! The approximate queries: adaptive k-NN and threshold queries over the clusters, with one raw knob psi >= 0.
//!
//! Each cluster holding a visible row has the key u_c = mu_c + psi sigma_c(q): mu_c its centre score (the int8
//! centres), sigma_c(q) = sqrt(q' S_c q) the spread of its rows' scores along the query, S_c the cluster's covariance
//! as its stored principal directions (`order::OrderState`) and an isotropic rest. u_c is an optimistic estimate of the
//! cluster's best score, on the score scale, and psi says how optimistic (theory: the best multiplier is 3 to 4 at
//! every unit size and dataset, `hierarchy/theory.md` 3.4). Every sigma is at most sqrt(top_c) |q|, top_c the
//! cluster's largest variance along a direction, so b_c = mu_c + psi sqrt(top_c) |q| bounds u_c from above.
//!
//! - k-NN is the exact query (`knn2`) when psi is infinite. Otherwise it reads the clusters in an order that does not
//!   depend on psi, and psi moves only where it stops. The order is by o_c = mu_c + lambda sigma_c(q), lambda = delta +
//!   `ORDER_C` rho, where delta and rho are the mean and spread of the visible rows' scores in each cluster's own
//!   units, z = (s - mu_c) / sigma_c, over the rows of every cluster the probe has read directly so far: 0 and 1 when
//!   the visible rows sit in their clusters as all rows do, other values when the visible set favours some part of
//!   each cluster. Until two rows have been scored they are 0 and 1. Under a visible set made of regions the shift
//!   differs from cluster to cluster, so one cluster's says little of the next's, and the estimate pools them all.
//!   The clusters come from a stream by mu_c + lambda rad_c sqrt(q' C q / tr C) (the lower cluster first among equal
//!   values; re-keyed at the current lambda each time the rows behind the estimate have doubled), rad_c the cluster's
//!   RMS radius and C the
//!   pooled
//!   within-cluster covariance (`order::Pooled`, sum_c n_c S_c / N as its top directions and an isotropic rest): the
//!   spread the cluster would have if it were shaped as the clusters are on average. A part of q along which no
//!   cluster varies leaves it unchanged (it moves every mu_c alike when the centres agree along it), where
//!   rad_c |q| / sqrt(n0) would grow with it. The next `LOOKAHEAD` of the stream are priced (sigma computed) in a
//!   window; the probe reads the window's cluster of largest o_c, and stops when the window's largest
//!   mu_c + (delta + psi rho) sigma_c is below the running k-th best (minus infinity until k items are held: k items
//!   are returned whenever k are visible). So a
//!   smaller psi reads and prices the first of what a larger one does. The stop is a heuristic: a cluster further
//!   down the stream, not yet priced, may still have a u above the k-th best; ruling that out exactly prices every
//!   cluster on real data (the bound b_c is about 5 times the spread). A cluster gets its sigma only when the direct
//!   read it may save costs more than twice the sigma; else rad_c s stands for it in both keys. A sigma saves the read
//!   only if it leaves the cluster unread, which is not known when it is priced: computing it loses at most its cost
//!   (the cluster is read all the same), not computing it at most the read less the sigma (the sigma would have left
//!   it unread), and the rule takes the smaller of the two worst losses. A cluster of at most r visible rows (r
//!   the stored directions: its sigma would cost about as much as reading it) takes no sigma, window slot or pricing:
//!   it is read into the direct batch as it leaves the stream, unless its stop key with rad_c s is below the running
//!   k-th best. Each cluster is read directly or on the
//!   index path, whichever the measured constants price lower: the index path as k-NN reads it (`Measured::kindex`:
//!   `kcl_us`, `kcut_row_us`) at the rows its sorted range at the running k-th best leaves; a new group's setup is
//!   bought once the savings its clusters read directly would have had reach its cost (set up when that cluster is
//!   read). k-NN's index path reads the deterministic levels at their level width and scores the rows they leave from
//!   their stored vectors, unless its gate (`KnnReader::gated`, `q::RandGate`) sends those rows through the
//!   randomised levels at the dial first: after the deterministic levels, when the stored vectors they would spare
//!   cost more than the levels' tables and rows (`rcl_us`, `rrow_us`) plus what the group's rotations still cost
//!   (`rot_us`, bought as a group's setup is: the savings its clusters forwent while it was not rotated are summed).
//!   There is no race: with direct reads batched, the worst a
//!   probe does on a sparse visible set is reading the visible rows cluster by cluster, about a scan.
//! - a threshold query at t reads the clusters whose u reaches t, after the support table has dropped those wholly
//!   below t and taken in those wholly above it without a read; each is read exactly as the exact query reads it. The
//!   decision comes first from the bounds sqrt(low_c) |q| <= sigma_c <= sqrt(top_c) |q| (low_c the cluster's least
//!   variance along a direction it holds): a cluster whose key's lower bound reaches t is read, one whose upper bound
//!   does not is not, and only the rest get their sigmas (the largest bound first). With psi infinite every open
//!   cluster is read, which is the exact answer. On a visible set the exact query scans before
//!   anything else (`Plan::threshold_scans_first`: the scan costs no more than the anchor search with every cluster
//!   holding a visible row at the cheaper of its rows and its cut) the query is the exact one from the start, before
//!   the centre scores (path "sparse"): there every cluster
//!   read costs more than its rows' share of that scan, and the bounds decide too little for the fixed work and the
//!   sigmas to pay off (the paired runs at 1% visible: 1.04 to 1.29 times the exact query's time to recall 0.9 and
//!   0.95, but for yahoo random-1). It is decided from the visible set alone, so every query on it hands over.
//! - both queries price a read by one small model (`Measured`): a direct read a fixed cost and a cost per visible row,
//!   the index path a cost for the sorted range, a fixed cost and a cost per row the range leaves, the row costs at
//!   the cluster's visible share; a group's setup; a sigma. A threshold query prices the index path as it reads it
//!   (`Measured::index`: every level at the certified widths) at the rows its sorted range at t leaves, and the group's
//!   setup and rotations when the group is new; k-NN prices it as k-NN reads it (`Measured::kindex`), and its gate the
//!   randomised levels. A threshold query's paths give the same answers, so the constants do not change its answer.
//!   They change k-NN's through which clusters get a sigma (and so the order's moments), through which path reads a
//!   cluster (the index path's deterministic levels at their level width), and through each index-path cluster's gate
//!   (whether its rows pass through the randomised levels, at the dial). They are timed on this index at open and
//!   cached with it (`measured_constants`).
//! - under the runtime switch `opts::MEASURE_PRICED` (off by default), k-NN prices its paths by a second set of the
//!   constants (`Measured::priced`, `measure_priced`: the reads timed as a query meets the clusters, a new group's
//!   setup divided by the clusters a query reads per group, `group_share`), but keeps the first `Z_DIRECT` direct
//!   reads today's prices make (the moments' rows). Both sets are timed and cached together, so the switch can be flipped
//!   between queries; with it off k-NN is as before, and the threshold query and the exact ones never read it.

use super::q::*;
use super::*;
use super::opts;
use crate::kernel::Stats;
use roaring::RoaringBitmap;
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::time::Instant;

/// psi by default, from the grid the paired runs swept (2 to 7): the recall it gives on each dataset and visible set
/// is to be measured on the re-timed runs.
pub const PSI: f64 = 4.5;
/// The k-NN order's multiplier of the visible rows' spread: the order is mu + (delta + `ORDER_C` rho) sigma. Rows to
/// recall are flat in it from 2.5 to 3.5 over k 1 to 1000, three datasets and their visible sets
/// (`research/visit-order/results/order-stress/`).
pub const ORDER_C: f64 = 3.0;
/// How far ahead of the probe k-NN looks: the clusters next in the stream that have their sigma, among which the probe
/// reads the largest order key and whose largest key the stop compares with the running k-th best. A structural choice, not
/// fitted: it costs this many sigmas beyond those of the clusters read, and a cluster can overtake by its spread only
/// within it.
pub const LOOKAHEAD: usize = 8;
/// Under `opts::MEASURE_PRICED`, the direct reads k-NN keeps from today's prices: until this many window clusters have
/// been read directly, a cluster today's prices (`Adaptive::m`) would read directly is read directly whatever the
/// switched prices say. Their rows give the order and the stop their moments (delta, rho; `KnnReader::visit_z`), which
/// the index path's rows cannot (they are the rows above a cut, not a sample of the cluster). Today's prices read 1.4
/// to 2.1 clusters directly a query on LAION at 1,000 rows (text) and the index path for the others; with none read
/// directly the reader opened 40 to 50% more clusters for the same recall (open-cost study §2). Where today's prices
/// read none directly (glove since the k-NN index path has its own constants), none is added.
pub const Z_DIRECT: usize = 2;
/// With the centres' own code (`ccode`), the multiple of its spread each centre's estimate is widened by in the k-NN
/// stream, whatever the query's psi: the least of those tried on LAION 9.65M (the query's psi, 2, 2.5, 3, 4) that kept
/// the first cluster read and recall as today's at every psi from 1.5 to 6, the code's errors having heavier tails
/// than a normal law there (research/centre-own-codes).
pub const CENTRE_PSI: f64 = 4.0;
/// With the centres' own code, the share of the centres past which a set of clusters to score at once is scored by
/// today's scan of every centre (in row order, read ahead by the hardware) rather than one by one (each a cold read):
/// about the ratio of the two per-centre costs on LAION 9.65M (25 ns in the scan, 70 to 90 ns alone, cold).
pub const BATCH_SHARE: f64 = 0.3;

/// The visible shares the cost model is timed at (one row in s): a cluster's read is priced at its own visible share
/// nv / S, between the two nearest of these (linear in log s).
pub const SHARES: [u64; 4] = [1, 4, 16, 64];

/// The cost model of the approximate queries, in microseconds on the calling thread, timed on this index at open
/// (`measure`), each constant a cost of one thing the reads do:
/// - `dir_us`: a cluster read directly, beyond its rows (its visible rows found and batched);
/// - `row_us[s]`: one visible row read directly (its stored vector scored), at visible share 1 / `SHARES[s]`;
/// - `cl_us`: a cluster opened on the index path as the threshold query reads it (certified widths, every level), its
///   setup, tables and levels' fixed work, beyond its rows;
/// - `cut_row_us[s]`: one visible row its sorted range leaves, through those levels and, where it survives them, its
///   stored vector, at visible share 1 / `SHARES[s]`;
/// - `kcl_us`, `kcut_row_us[s]`: the same as the approximate k-NN reads a cluster when its gate keeps it off the
///   randomised levels (`KnnReader::lean`): the deterministic levels at their level width for `PSI`
///   (`KnnReader::with_width`), then the stored vectors of the rows they leave (k-NN's index path,
///   `Measured::kindex`; the randomised levels, where the gate sends the rows through them, are `rcl_us` and `rrow_us`);
/// - `cut_us`: a cluster's sorted range at a k-th best (its centre score in f64, the range, the visible rows in it);
/// - `grp_us`: a group's setup as k-NN's index path pays it (`KnnReader`: the query's projections on the group's
///   basis and what follows from them, `get_gq2`; no rotation);
/// - `rot_us`: a group's rotations alone (`get_rot`), which a randomised level needs: threshold queries charge
///   `grp_us + rot_us` per group (`Charges`), though `run_planned` sets their groups up together (`setup_groups`, each
///   rotation's rows read once for the batch, `q::rot_block`), whose cost per group it does not time; k-NN buys
///   them per group when its clusters' randomised levels pay (`KnnReader::gated`);
/// - `rcl_us`, `rrow_us`: the randomised levels on the rows k-NN's deterministic levels leave, at the query's dial for
///   `PSI` (the group rotated) and the k-th best a query meets each cluster at: their fixed cost per cluster and their
///   cost per row entering them, the stored vectors of the rows they keep included (`q::RandGate`);
/// - `sig_us`: one cluster's sigma (its r directions' products with the query);
/// - `anc_us`: the search for the query's nearest anchor (the support table's and the cuts'), and `seed_us`: exact
///   k-NN's seed at k = 10 after it (`q::seed_rows`);
/// - the exact query's own reads, as `q::plan2` and `q::run_planned` make them: `xcut_us`, a cluster's cut (its centre
///   score in f64, the sorted range, the visible rows in it); `xcl_us` and `xcut_row_us[s]`, a cluster run on the index
///   path from its candidates (their list, the cluster opened, its levels, the rows they leave decided from their
///   stored vectors), fixed and per candidate at visible share 1 / `SHARES[s]`; `crow_us`, one row of a scan of a
///   visible set held in the cache (scanned again while it is).
///
/// `anc_us`, `seed_us`, `dir_us`, `row_us` and the exact query's are the exact planner's prices in memory
/// (`q::MemPrices`).
///
/// A second set prices approximate k-NN under the runtime switch `opts::MEASURE_PRICED` (`Measured::priced`; timed by
/// `measure_priced`, after the reads above, which it leaves as they were):
/// - `prow_us[s]`, `pkcl_us`, `pkcut_row_us[s]`: `row_us`, `kcl_us` and `kcut_row_us` timed as a k-NN query meets the
///   clusters: each cluster read once, on one path, at the running k-th best of the clusters before it in k-NN's order;
/// - `share`: the clusters a query reads per group it touches (at least 1), by which a new group's setup is divided
///   when the switch is on (`grp_us / share`), instead of being charged whole to the cluster that first needs it.
///
/// Every `row_us`, `prow_us`, `crow_us` and `xcut_us` is above 0, `share` at least 1, the others at least 0, all finite
/// (`check`).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Measured {
    pub dir_us: f64,
    pub row_us: [f64; 4],
    pub cl_us: f64,
    pub cut_row_us: [f64; 4],
    pub cut_us: f64,
    pub grp_us: f64,
    pub sig_us: f64,
    pub rot_us: f64,
    pub kcl_us: f64,
    pub kcut_row_us: [f64; 4],
    pub rcl_us: f64,
    pub rrow_us: f64,
    pub prow_us: [f64; 4],
    pub pkcl_us: f64,
    pub pkcut_row_us: [f64; 4],
    pub share: f64,
    pub anc_us: f64,
    pub seed_us: f64,
    pub xcut_us: f64,
    pub xcl_us: f64,
    pub xcut_row_us: [f64; 4],
    pub crow_us: f64,
}

/// The constants the exact planner prices with when none were timed (`q::Plan::cost` None): measured on 1M
/// BioCLIP-2 (one thread of a Ryzen 9 5900X, AVX2), rounded.
pub const FIXED: Measured = Measured { dir_us: 0.48, row_us: [0.058, 0.055, 0.048, 0.035], cl_us: 2.0, cut_row_us: [0.0114, 0.027, 0.042, 0.1], cut_us: 0.97, grp_us: 24.0, sig_us: 0.77,
                                       rot_us: 11.0, kcl_us: 2.6, kcut_row_us: [0.0041, 0.011, 0.03, 0.037], rcl_us: 6.8, rrow_us: 0.063,
                                       prow_us: [0.058, 0.055, 0.048, 0.035], pkcl_us: 2.6, pkcut_row_us: [0.0041, 0.011, 0.03, 0.037], share: 1.0, anc_us: 158.0, seed_us: 268.0,
                                       xcut_us: 0.87, xcl_us: 1.39, xcut_row_us: [0.0074, 0.023, 0.054, 0.16], crow_us: 0.055 };

/// The number of constants (`NAMES`).
pub const NCONST: usize = 40;
const NAMES: [&str; NCONST] = ["dir_us", "row_us_1", "row_us_4", "row_us_16", "row_us_64", "cl_us", "cut_row_us_1", "cut_row_us_4", "cut_row_us_16", "cut_row_us_64", "cut_us", "grp_us", "sig_us",
                               "rot_us", "kcl_us", "kcut_row_us_1", "kcut_row_us_4", "kcut_row_us_16", "kcut_row_us_64", "rcl_us", "rrow_us",
                               "prow_us_1", "prow_us_4", "prow_us_16", "prow_us_64", "pkcl_us", "pkcut_row_us_1", "pkcut_row_us_4", "pkcut_row_us_16", "pkcut_row_us_64", "share",
                               "anc_us", "seed_us", "xcut_us", "xcl_us", "xcut_row_us_1", "xcut_row_us_4", "xcut_row_us_16", "xcut_row_us_64", "crow_us"];

impl Measured {
    fn values(&self) -> [f64; NCONST] {
        let (r, c, kc, pr, pkc, xc) = (self.row_us, self.cut_row_us, self.kcut_row_us, self.prow_us, self.pkcut_row_us, self.xcut_row_us);
        [self.dir_us, r[0], r[1], r[2], r[3], self.cl_us, c[0], c[1], c[2], c[3], self.cut_us, self.grp_us, self.sig_us, self.rot_us, self.kcl_us, kc[0], kc[1], kc[2], kc[3],
         self.rcl_us, self.rrow_us, pr[0], pr[1], pr[2], pr[3], self.pkcl_us, pkc[0], pkc[1], pkc[2], pkc[3], self.share,
         self.anc_us, self.seed_us, self.xcut_us, self.xcl_us, xc[0], xc[1], xc[2], xc[3], self.crow_us]
    }

    fn from_values(v: [f64; NCONST]) -> Measured {
        Measured { dir_us: v[0], row_us: [v[1], v[2], v[3], v[4]], cl_us: v[5], cut_row_us: [v[6], v[7], v[8], v[9]], cut_us: v[10], grp_us: v[11], sig_us: v[12],
                   rot_us: v[13], kcl_us: v[14], kcut_row_us: [v[15], v[16], v[17], v[18]], rcl_us: v[19], rrow_us: v[20], prow_us: [v[21], v[22], v[23], v[24]],
                   pkcl_us: v[25], pkcut_row_us: [v[26], v[27], v[28], v[29]], share: v[30], anc_us: v[31], seed_us: v[32], xcut_us: v[33], xcl_us: v[34],
                   xcut_row_us: [v[35], v[36], v[37], v[38]], crow_us: v[39] }
    }

    /// Whether the constants can price a query: every one finite and at least 0, a row read (directly or from the
    /// cache) and the exact query's cut above 0 (a model in which reading or cutting costs nothing has no choice to
    /// make), and a group shared by at least one cluster.
    pub fn check(&self) -> Result<(), String> {
        for (k, v) in NAMES.iter().zip(self.values()) {
            let pos = k.starts_with("row_us") || k.starts_with("prow_us") || *k == "crow_us" || *k == "xcut_us";
            let one = *k == "share";
            if !v.is_finite() || v < 0.0 || (pos && v <= 0.0) || (one && v < 1.0) {
                return Err(format!("{k}={v} is not a number {}", if pos { "above 0" } else if one { "of at least 1" } else { "of at least 0" }));
            }
        }
        Ok(())
    }

    /// The constants approximate k-NN prices with under `opts::MEASURE_PRICED`: the direct rows (`prow_us`) and the
    /// index path (`pkcl_us`, `pkcut_row_us`) as `measure_priced` times them, and a new group's setup divided by its
    /// expected sharing (`grp_us / share`); the rest as they are. The threshold query and the exact planner's rule
    /// (`rule`) never read it.
    pub fn priced(&self) -> Measured {
        Measured { row_us: self.prow_us, kcl_us: self.pkcl_us, kcut_row_us: self.pkcut_row_us, grp_us: self.grp_us / self.share.max(1.0), ..*self }
    }

    /// The constants approximate k-NN prices with under `opts::MEASURE_SHARE` (item 3's sharing alone): today's, with a
    /// new group's setup divided by its expected sharing (`grp_us / share`).
    pub fn shared(&self) -> Measured {
        Measured { grp_us: self.grp_us / self.share.max(1.0), ..*self }
    }

    /// The constants as `name=value` lines.
    pub fn to_kv(&self) -> String {
        NAMES.iter().zip(self.values()).map(|(k, v)| format!("{k}={v}\n")).collect()
    }

    /// The constants of `name=value` lines (as `to_kv` writes them), checked (`check`).
    pub fn from_kv(text: &str) -> Result<Measured, String> {
        let mut v = [f64::NAN; NCONST];
        for (i, k) in NAMES.iter().enumerate() {
            let x = text.lines().find_map(|l| l.strip_prefix(k).and_then(|r| r.strip_prefix('='))).ok_or_else(|| format!("no {k}"))?;
            v[i] = x.trim().parse::<f64>().map_err(|_| format!("{k}={x} is not a number"))?;
        }
        let m = Measured::from_values(v);
        m.check()?;
        Ok(m)
    }

    /// A per-row cost of `by_share` at a cluster's visible share nv / rows: between the two nearest timed shares,
    /// linear in log share; the end ones beyond them.
    pub fn row_at_share(by_share: &[f64; 4], nv: usize, rows: usize) -> f64 {
        let x = ((rows.max(1) as f64 / nv.max(1) as f64).ln() / 4f64.ln()).clamp(0.0, 3.0);
        let i = (x as usize).min(2);
        by_share[i] + (by_share[i + 1] - by_share[i]) * (x - i as f64)
    }

    /// A cluster of `rows` rows read directly, `nv` of them visible.
    pub fn direct(&self, nv: usize, rows: usize) -> f64 {
        self.dir_us + Self::row_at_share(&self.row_us, nv, rows) * nv as f64
    }

    /// A cluster of `rows` rows, `nv` of them visible, on the index path when its sorted range leaves `c` of them (its
    /// group set up): the range, and the cluster opened only when the range leaves a row.
    pub fn index(&self, c: usize, nv: usize, rows: usize) -> f64 {
        self.cut_us + if c == 0 { 0.0 } else { self.cl_us + Self::row_at_share(&self.cut_row_us, nv, rows) * c as f64 }
    }

    /// `index` as the approximate k-NN reads the cluster (`kcl_us`, `kcut_row_us`).
    pub fn kindex(&self, c: usize, nv: usize, rows: usize) -> f64 {
        self.cut_us + if c == 0 { 0.0 } else { self.kcl_us + Self::row_at_share(&self.kcut_row_us, nv, rows) * c as f64 }
    }
}

/// The visible rows of cluster ci that its sorted range at a running k-th best `t` leaves (`sorted_range2`; `qm` its
/// centre score in f64), the anchor found: the rows its index path reads, the rest dropped unread.
pub fn cut_rows(ix: &Index2, pr: &Prep2, vis: Option<&Vis2>, ci: usize, qm: f64, t: f64) -> usize {
    range_rows(vis, sorted_range2(ix, ci, &cut_params2(ix, ci, pr, qm), t))
}

/// The visible rows of a sorted range's rows [u0, u1) (the rows its cluster's index path reads).
pub fn range_rows(vis: Option<&Vis2>, (u0, u1, _, _): (usize, usize, usize, usize)) -> usize {
    match vis {
        None => u1 - u0,
        Some(v) => v.rows_in(u0, u1).len(),
    }
}

/// The visible rows of [a, b), ascending.
fn visible_rows(vis: Option<&Vis2>, a: usize, b: usize) -> Vec<u32> {
    match vis {
        None => (a as u32..b as u32).collect(),
        Some(v) => v.rows_in(a, b).to_vec(),
    }
}

/// sigma_c(q) of cluster ci from the stored directions `st` and its rest `rest` (`OrderState::rest`), the query's f32
/// values and |q|^2 (`p` scratch of r values).
pub fn sigma_of(st: &super::order::OrderState, rest: f64, n: usize, ci: usize, q32: &[f32], qq: f64, p: &mut [f32]) -> f64 {
    let r = st.r;
    unsafe { crate::kernel::gemv_i8(q32, st.dirs(ci, r, n), n, &mut p[..r]) };
    let (mut v, mut pp) = (0f64, 0f64);
    for ((&pj, &sc), &l) in p[..r].iter().zip(&st.dsc[ci * r..(ci + 1) * r]).zip(&st.lam[ci * r..(ci + 1) * r]) {
        let x = pj as f64 * sc as f64;
        v += l as f64 * x * x;
        pp += x * x;
    }
    (v + rest * (qq - pp).max(0.0)).max(0.0).sqrt()
}

/// The timing procedure (`measure`), structural choices rather than tuned values: `T_QUERIES` pseudo-queries (corpus
/// rows spread over the index), and for each, under every visible share of `SHARES` (one row in s, by a hash of the
/// row), the `T_CLUSTERS` clusters with the largest centre scores and `T_CLUSTERS` more spread evenly over the rest,
/// each read at two running k-th bests (the 10th and the 100th best of the first clusters' visible rows) directly, on
/// the index path as the threshold query reads it, and on it as approximate k-NN reads it (its level width at `PSI`, no
/// randomised level, its groups not rotated). Each path reads every (k-th best, cluster) in a pass of its own, the
/// passes in an order rotated by (query, share), so that no read follows another path's read of the same cluster: each
/// is timed as a query reads a cluster, once, after other clusters. The fixed cost of a direct read (`dir_us`) is timed
/// alone, on one visible row a cluster (its middle row), and each share's cost per row is fitted to the direct reads
/// less it; the index paths' costs are fitted to their reads (relative least squares, weights at least 0). The
/// randomised levels (`rcl_us`, `rrow_us`): the rows k-NN's index path leaves are read again on the index path through
/// every level (at the query's dial for `PSI`, the group rotated) with the rows they keep scored, against the same rows
/// through the deterministic levels alone, the two in an order alternating by read; their difference is fitted in
/// microseconds (least squares, weights at least 0). Each
/// cluster is read once a pass, at the k-th best a query meets it at: the first `T_CLUSTERS` of the order k-NN starts
/// in (mu + `ORDER_C` sigma), the first of them against the k-th best (k = 10) of its own k rows of largest key, as
/// k-NN reads its first cluster, the others at the running k-th best of those before them; then the sampled clusters
/// past them at the last k-th best. (At the last k-th best alone the randomised levels leave about 3% of the rows
/// entering them, about ten a cluster; a query's first cluster, where the gate decides on most rows, is read against
/// the k-th best of its own k nearest rows, and there they leave 40-60% of over a thousand.) The
/// sorted ranges and sigmas, the anchor search and exact k-NN's seed after it (each query under each share, on a fresh
/// query), and `T_GROUPS` group setups and then their rotations on fresh queries, are medians. The exact query's reads
/// are timed beside them: its cut of each sampled cluster before the approximate queries' (cold, as a query meets
/// it), each (k-th best, cluster) run as `q::run_planned` runs it in a fourth pass (fitted as the index paths are), and
/// a scan of about `CACHED_ROWS` rows of the first sampled clusters three times, its fastest repeat per row (median).
const T_QUERIES: usize = 8;
const T_CLUSTERS: usize = 16;
const T_GROUPS: usize = 4;
/// The rows of the visible set whose scan from the cache is timed (`Measured::crow_us`).
const CACHED_ROWS: usize = 4096;

/// Weights a and b >= 0 with sum_j a_j x_ij close to t_i in relative terms: least squares on (a.x_i - t_i) / t_i,
/// dropping the most negative weight (set to 0) until none is, or a weight the samples do not determine.
fn fit_rel(x: &[Vec<f64>], t: &[f64]) -> Vec<f64> {
    fit_scaled(x, t, t)
}

/// `fit_rel` with each sample's error relative to its own scale s_i: least squares on (a.x_i - t_i) / s_i.
fn fit_scaled(x: &[Vec<f64>], t: &[f64], s: &[f64]) -> Vec<f64> {
    let m = x.first().map_or(0, |r| r.len());
    let mut on: Vec<bool> = vec![true; m];
    loop {
        let idx: Vec<usize> = (0..m).filter(|&j| on[j]).collect();
        let p = idx.len();
        if p == 0 {
            return vec![0.0; m];
        }
        // normal equations of the weighted problem, solved by elimination with partial pivoting
        let mut a = vec![vec![0f64; p + 1]; p];
        for ((xi, &ti), &si) in x.iter().zip(t).zip(s) {
            let w = 1.0 / (si * si).max(1e-30);
            for (r, &jr) in idx.iter().enumerate() {
                for (c, &jc) in idx.iter().enumerate() {
                    a[r][c] += w * xi[jr] * xi[jc];
                }
                a[r][p] += w * xi[jr] * ti;
            }
        }
        let scale: Vec<f64> = (0..p).map(|r| a[r][r].abs().max(1e-300)).collect();
        let mut singular = None;
        for c in 0..p {
            let piv = (c..p).max_by(|&i, &j| a[i][c].abs().total_cmp(&a[j][c].abs())).unwrap();
            a.swap(c, piv);
            if a[c][c].abs() <= 1e-10 * scale[c] {
                singular = Some(idx[c]);
                break;
            }
            let pivot = a[c].clone();
            for (r, row) in a.iter_mut().enumerate() {
                if r != c {
                    let f = row[c] / pivot[c];
                    for (x, y) in row[c..].iter_mut().zip(&pivot[c..]) {
                        *x -= f * y;
                    }
                }
            }
        }
        if let Some(j) = singular {
            on[j] = false;
            continue;
        }
        let w: Vec<f64> = (0..p).map(|r| a[r][p] / a[r][r]).collect();
        match (0..p).filter(|&r| w[r] < 0.0).min_by(|&i, &j| w[i].total_cmp(&w[j])) {
            Some(r) => on[idx[r]] = false,
            None => {
                let mut out = vec![0f64; m];
                for (r, &j) in idx.iter().enumerate() {
                    out[j] = w[r];
                }
                return out;
            }
        }
    }
}

/// One of `measure_once`'s timed reads: cluster ci, `nv` of its rows visible, read at the running k-th best t, its
/// sorted range there (`cut`, when the index is not norm-sorted) leaving `c` visible rows.
struct TimedRead {
    t: f64,
    ci: usize,
    nv: usize,
    c: usize,
    cut: Option<Cut2>,
}

/// Microseconds since t.
fn us(t: Instant) -> f64 {
    t.elapsed().as_secs_f64() * 1e6
}

/// One read of cluster ci by `r` on `path` at the running k-th best t (k items scoring t held, as a query meets the
/// cluster), its batched rows scored: its time in microseconds.
fn timed_visit(mut r: KnnReader, ci: usize, path: KnnPath, t: f64) -> f64 {
    r.prime(t);
    let t0 = Instant::now();
    r.visit(ci, path);
    r.kth();
    us(t0)
}

/// The randomised levels' reads (`rcl_us`, `rrow_us`; `measure_once`): each of `jobs` (a running k-th best t, a
/// cluster, and the rows the read takes when they are not its sorted range's at t) read on k-NN's index path (`prk`:
/// its groups set up, not rotated), and the rows its deterministic levels leave read again (`prr`: its groups rotated,
/// the randomised levels' dial) through every level with the rows they keep scored, and through the deterministic
/// levels alone, the two in an order alternating by read. Per read, (1, the rows read again) into x and the
/// difference of the two times in microseconds into tr. The sorted ranges are `pr`'s (its anchor found).
fn time_rand(ix: &Index2, pr: &Prep2, prk: &Prep2, prr: &Prep2, vis: Option<&Vis2>, jobs: &[(f64, usize, Option<&[u32]>)], x: &mut Vec<Vec<f64>>, tr: &mut Vec<f64>) {
    let (n, nl, plan) = (ix.n(), ix.meta.nl(), Plan::default());
    let coef = |ci: usize| ix.order.as_ref().map(|st| st.coefs_of(ci, n, &prk.q32));
    for (jn, &(t, ci, own)) in jobs.iter().enumerate() {
        let (qm, r0) = (ix.qm(&pr.q64, ci), ix.cl[ci].r0);
        // the rows the read takes: the first cluster's own (no sorted range before k items are held), else those of
        // its sorted range at t, or every row of a norm-sorted cluster (whose rows are not in key order), as k-NN's
        // reader takes them
        let cands: Vec<u32> = match own {
            Some(x) => x.to_vec(),
            None => {
                let (a, b) = if ix.nukey.is_empty() {
                    let r = Cut2::new(ix, pr, ci, t).range;
                    (r.2, r.3)
                } else {
                    (r0, ix.cl[ci].r1)
                };
                visible_rows(vis, a, b).iter().map(|&r| r - r0 as u32).collect()
            }
        };
        if cands.is_empty() {
            continue;
        }
        let (mut rows_in, mut pend, mut sv) = (Vec::new(), Vec::new(), State::default());
        let mut rk = KnnReader::new(ix, prk, vis, 10, plan, Stats::new(nl)).with_width(PSI).lean();
        let (mut cq, gq) = rk.open_at_width(ci, qm, coef(ci), t);
        unsafe { run_cluster(ix, ci, prk, gq, &mut cq, &cands, t, Mode2::Thr, false, &mut sv, &mut Stats::new(nl), &mut RunOut::new(&mut rows_in, &mut pend, None)) };
        if pend.is_empty() {
            continue;
        }
        let left: Vec<u32> = pend.iter().map(|&r| r - r0 as u32).collect();
        let mut rr = KnnReader::new(ix, prr, vis, 10, plan, Stats::new(nl)).with_width(PSI);
        let mut ta = 0.0;
        let mut tb = 0.0;
        for side in [jn % 2, 1 - jn % 2] {
            let (mut cq, gq) = rr.open_at_width(ci, qm, coef(ci), t);
            cq.rand_levels = if side == 0 { RandLevels::All } else { RandLevels::Never };
            let (mut rows_in, mut pend, mut st) = (Vec::new(), Vec::new(), Stats::new(nl));
            // through every level the rows they keep are scored, into k best held at t
            let mut top = (side == 0).then(|| KnnReader::new(ix, prr, vis, 10, plan, Stats::new(nl)));
            if let Some(r) = top.as_mut() {
                r.prime(t);
            }
            let t0 = Instant::now();
            unsafe { run_cluster(ix, ci, prr, gq, &mut cq, &left, t, Mode2::Thr, false, &mut sv, &mut st, &mut RunOut::new(&mut rows_in, &mut pend, None)) };
            match top.as_mut() {
                Some(r) => {
                    r.score_rows(&rows_in);
                    r.score_rows(&pend);
                    ta = us(t0);
                }
                None => tb = us(t0),
            }
        }
        x.push(vec![1.0, left.len() as f64]);
        tr.push(ta - tb);
    }
}

/// One timing of the cost model's constants on `ix` (`T_QUERIES` and the rest above). None when no pseudo-query holds
/// enough visible rows to time.
fn measure_once(ix: &Index2) -> Option<Measured> {
    let (n, k, nl) = (ix.n(), ix.k(), ix.meta.nl());
    let queries: Vec<Vec<f32>> = spread(ix.nrows, T_QUERIES).into_iter().filter_map(|row| {
        let x: Vec<f64> = ix.full_row_f16(row).iter().map(|&h| f16_to_f32(h) as f64).collect();
        let xn = x.iter().map(|v| v * v).sum::<f64>().sqrt();
        (xn >= 0.5).then(|| x.iter().map(|v| (v / xn) as f32).collect())
    }).collect();
    // the visible sets: every row, then one in s by a hash of the row
    let sets: Vec<Option<Vis2>> = SHARES.iter().map(|&s| {
        (s > 1).then(|| {
            let bm: RoaringBitmap = (0..ix.nrows).filter(|&r| ((r as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15) >> 32).is_multiple_of(s)).map(|r| ix.row_ent[r]).collect();
            Vis2::new(ix, &bm)
        })
    }).collect();
    // one visible row a cluster (its middle row): a direct read of it is the read's fixed cost and one row
    let one = Vis2::new(ix, &(0..k).map(|c| ix.row_ent[(ix.cl[c].r0 + ix.cl[c].r1) / 2]).collect::<RoaringBitmap>());
    let plan = Plan::default();
    let med = |v: &mut Vec<f64>| -> f64 {
        v.sort_by(|a, b| a.total_cmp(b));
        v.get(v.len() / 2).copied().unwrap_or(0.0)
    };
    let (mut xd, mut td, mut xi, mut ti, mut xk, mut tk) = (Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new());
    let (mut xr, mut trd) = (Vec::new(), Vec::new());
    let (mut d1, mut grp, mut rot, mut cut, mut sig, mut anc, mut seed) = (Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new());
    let (mut xcut, mut xx, mut tx, mut crow) = (Vec::new(), Vec::new(), Vec::new(), Vec::new());
    // k-NN's level width reads the clusters' order directions and the W2 forms; without them k-NN cannot run
    // (`Adaptive::new`), and its reads are priced as the threshold query's
    let kpath = ix.order.is_some() && ix.wforms.is_some();
    let rdial = dial_of(&inv_c_of(ix), ix.meta.ndl(), PSI);
    for (qi, q) in queries.iter().enumerate() {
        for (si, vis) in sets.iter().enumerate() {
            let vis = vis.as_ref();
            let nv_of = |ci: usize| vis.map_or(ix.cl[ci].r1 - ix.cl[ci].r0, |v| v.cl_cnt[ci] as usize);
            let pr = prep2(ix, q);
            let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
            let mut live: Vec<(f64, usize)> = (0..k).filter(|&ci| nv_of(ci) > 0).map(|ci| (ix.qm(&pr.q64, ci), ci)).collect();
            live.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
            let top: Vec<usize> = live.iter().take(T_CLUSTERS).map(|x| x.1).collect();
            let mut rd = KnnReader::new(ix, &pr, vis, 100, plan, Stats::new(nl));
            for &ci in &top {
                rd.visit(ci, KnnPath::Direct);
            }
            let best = rd.finish().0;
            let ts: Vec<f64> = [9, 99].iter().filter_map(|&i| best.get(i).map(|x| x.0)).collect();
            if ts.is_empty() {
                continue;
            }
            // the first T_CLUSTERS of the order a k-NN query starts in (mu + ORDER_C sigma, before its moments are in;
            // centre scores without the order state), each with the k-th best (k = 10) the query meets it at: the
            // first one's own k rows of largest key, the rest of its rows read against them (`KnnReader::visit` with
            // fewer than k items held); the others the running k-th best of those before them
            let mut first: Vec<(f64, usize)> = match ix.order.as_ref() {
                Some(st) => {
                    let mut p = vec![0f32; st.r];
                    live.iter().map(|&(mu, ci)| (mu + ORDER_C * sigma_of(st, st.rest(ci), n, ci, &pr.q32, qq, &mut p), ci)).collect()
                }
                None => live.clone(),
            };
            first.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
            first.truncate(T_CLUSTERS);
            let mut run = KnnReader::new(ix, &pr, vis, 10, plan, Stats::new(nl));
            let met: Vec<(f64, usize, Option<Vec<u32>>)> = first.iter().enumerate().map(|(i, &(_, ci))| {
                let c = &ix.cl[ci];
                let (mut t, mut own) = (run.kth(), None);
                if i == 0 {
                    let rows = visible_rows(vis, c.r0, c.r1);
                    if rows.len() > 10 {
                        let mut r = KnnReader::new(ix, &pr, vis, 10, plan, Stats::new(nl));
                        r.score_rows(&rows[rows.len() - 10..]);
                        t = r.kth();
                        own = Some(rows[..rows.len() - 10].iter().map(|&x| x - c.r0 as u32).collect());
                    }
                }
                run.visit(ci, KnnPath::Direct);
                (t, ci, own)
            }).collect();
            let rest = &live[top.len()..];
            let mut sample = top;
            sample.extend(spread(rest.len(), T_CLUSTERS).into_iter().map(|i| rest[i].1));
            if let Some(st) = ix.order.as_ref() {
                let mut p = vec![0f32; st.r];
                let t = Instant::now();
                for &ci in &sample {
                    std::hint::black_box(sigma_of(st, st.rest(ci), n, ci, &pr.q32, qq, &mut p));
                }
                sig.push(us(t) / sample.len() as f64);
            }
            let cuts = ix.nukey.is_empty();
            if cuts {
                pr.anc_among(ix, Some(&sample[..T_CLUSTERS.min(sample.len())]));
                // the exact query's cut, first (as it meets each cluster, once), then the approximate queries'
                let t = Instant::now();
                for &ci in &sample {
                    std::hint::black_box(cut_pre(ix, &pr, ts[0], vis, ci, false));
                }
                xcut.push(us(t) / sample.len() as f64);
                let t = Instant::now();
                for &ci in &sample {
                    std::hint::black_box(cut_rows(ix, &pr, vis, ci, ix.qm(&pr.q64, ci), ts[0]));
                }
                cut.push(us(t) / sample.len() as f64);
            }
            // the anchor search over the clusters holding a visible row, then exact k-NN's seed, on a fresh query
            {
                let pa = prep2(ix, q).unit();
                let among: Vec<usize> = live.iter().map(|x| x.1).collect();
                let t = Instant::now();
                pa.anc_among(ix, Some(&among));
                let a = us(t);
                let t = Instant::now();
                std::hint::black_box(seed_rows(ix, &pa, 10, vis, &mut Stats::new(nl)));
                anc.push(a);
                seed.push(a + us(t));
            }
            let gs = setup_live_groups(ix, &pr, &sample, &mut Stats::new(nl));
            if !cuts {
                // the exact query's cut under the norm sort, which needs the groups set up
                let t = Instant::now();
                for &ci in &sample {
                    std::hint::black_box(cut_pre(ix, &pr, ts[0], vis, ci, true));
                }
                xcut.push(us(t) / sample.len() as f64);
            }
            // k-NN's own query, its groups set up as its index path sets them up (no rotation); and one with its groups
            // rotated and the randomised levels' dial, for the randomised levels' reads
            let prk = prep2(ix, q);
            for &g in &gs {
                get_gq2(ix, &prk, g, &mut Stats::new(nl));
            }
            let mut prr = prep2(ix, q);
            prr.dial = rdial.clone();
            setup_groups(ix, &prr, &gs, &mut Stats::new(nl));
            // the timed reads: each (running k-th best, cluster); its sorted range as k-NN's choice finds it (cut_us)
            // and hands it to the read
            let jobs: Vec<TimedRead> = ts.iter().flat_map(|&t| sample.iter().map(move |&ci| (t, ci))).map(|(t, ci)| {
                let nv = nv_of(ci);
                let cut = cuts.then(|| Cut2::new(ix, &pr, ci, t));
                TimedRead { t, ci, nv, c: cut.map_or(nv, |x| range_rows(vis, x.range)), cut }
            }).collect();
            let onehot = |x: f64| -> Vec<f64> { (0..SHARES.len()).map(|s| if s == si { x } else { 0.0 }).collect() };
            let coef = |ci: usize| ix.order.as_ref().map(|st| st.coefs_of(ci, n, &prk.q32));
            let mut xsv = State::default();
            let mut read = |path: usize, &TimedRead { t, ci, nv, c, cut }: &TimedRead| match path {
                0 => {
                    td.push(timed_visit(KnnReader::new(ix, &pr, vis, 10, plan, Stats::new(nl)), ci, KnnPath::Direct, t).max(1e-3));
                    xd.push(onehot(nv as f64));
                }
                1 if c > 0 => {
                    let mut r = KnnReader::new(ix, &pr, vis, 10, plan, Stats::new(nl));
                    r.cut = cut;
                    ti.push(timed_visit(r, ci, KnnPath::Index, t).max(1e-3));
                    xi.push([vec![1.0], onehot(c as f64)].concat());
                }
                2 if c > 0 && kpath => {
                    // as `Adaptive::knn` reads it: its coefficients on the order directions come with its sigma
                    let mut r = KnnReader::new(ix, &prk, vis, 10, plan, Stats::new(nl)).with_width(PSI).lean();
                    (r.coef, r.cut) = (coef(ci), cut);
                    tk.push(timed_visit(r, ci, KnnPath::Index, t).max(1e-3));
                    xk.push([vec![1.0], onehot(c as f64)].concat());
                }
                3 if c > 0 => {
                    // as the exact query runs it (`q::run_planned`), its cut made: the candidates listed, the index
                    // path, the rows it leaves decided from their stored vectors
                    if let Pre::Open { qm, d0, d1, ncand, .. } = cut_pre(ix, &pr, t, vis, ci, !cuts) {
                        if ncand > 0 {
                            let o = Opts2 { vis, verify: false, want_iv: false, plan };
                            let (mut acc, mut pend) = (ThrOut2 { st: Stats::new(nl), npow: ix.meta.npow, ..Default::default() }, Vec::new());
                            let t0 = Instant::now();
                            let cands = cands_of(ix, ci, d0, d1, vis);
                            run_index(ix, &pr, t, &o, ci, qm, &cands, &mut acc, &mut xsv, &mut pend);
                            decide_full(ix, &pr, t, &pend, false, &mut acc);
                            tx.push(us(t0).max(1e-3));
                            xx.push([vec![1.0], onehot(ncand as f64)].concat());
                        }
                    }
                }
                _ => {}
            };
            let rot0 = (qi * SHARES.len() + si) % 4;
            for p in [0, 1, 2, 3].iter().cycle().skip(rot0).take(4) {
                jobs.iter().for_each(|j| read(*p, j));
            }
            // a scan of a visible set held in the cache: the rows of the first sampled clusters, about `CACHED_ROWS`,
            // scanned three times, the fastest of the last two
            if si == 0 {
                let mut bm = RoaringBitmap::new();
                for &ci in &sample {
                    bm.extend((ix.cl[ci].r0..ix.cl[ci].r1).map(|r| ix.row_ent[r]));
                    if bm.len() as usize >= CACHED_ROWS {
                        break;
                    }
                }
                let small = Vis2::new(ix, &bm);
                let mut best = f64::INFINITY;
                for pass in 0..3 {
                    let t = Instant::now();
                    std::hint::black_box(scan_knn(ix, &pr.q16, &pr.q32, pr.qn, 10, Some(&small)));
                    if pass > 0 {
                        best = best.min(us(t));
                    }
                }
                crow.push(best / small.rows.len().max(1) as f64);
            }
            // the fixed cost of a direct read, on one visible row of each sampled cluster
            if si == 0 {
                for &ci in &sample {
                    d1.push(timed_visit(KnnReader::new(ix, &pr, Some(&one), 10, plan, Stats::new(nl)), ci, KnnPath::Direct, ts[0]));
                }
            }
            // the randomised levels on the rows k-NN's index path leaves: through every level with the rows they keep
            // scored (a), against the deterministic levels alone (b); each cluster once, at the k-th best a query meets
            // it at: the first of k-NN's order at the running k-th best (those read before k items are held, which no
            // gate decides, left out), then the sampled clusters past them at the last one
            if kpath {
                let rjobs: Vec<(f64, usize, Option<&[u32]>)> = met.iter().filter(|x| x.0 > f64::NEG_INFINITY).map(|x| (x.0, x.1, x.2.as_deref()))
                    .chain(sample.iter().filter(|&&ci| !met.iter().any(|x| x.1 == ci)).map(|&ci| (ts[0], ci, None))).collect();
                time_rand(ix, &pr, &prk, &prr, vis, &rjobs, &mut xr, &mut trd);
            }
            if vis.is_none() {
                for &g in gs.iter().take(T_GROUPS) {
                    // as the index path sets a group up: its projections, then its rotations once a randomised
                    // level reads them
                    let (p2, mut st) = (prep2(ix, q), Stats::new(nl));
                    let t = Instant::now();
                    let gq = get_gq2(ix, &p2, g, &mut st);
                    grp.push(us(t));
                    let t = Instant::now();
                    get_rot(ix, &p2, gq, &mut st);
                    rot.push(us(t));
                }
            }
        }
    }
    if td.is_empty() {
        return None;
    }
    // the direct reads less their fixed cost, one weight per share, relative to the reads' times (the shares' columns
    // one-hot, so each weight is sum w x (t - dir) / sum w x^2, w = 1 / t^2, at least 0)
    let dir_us = med(&mut d1);
    let r = fit_scaled(&xd, &td.iter().map(|&t| t - dir_us).collect::<Vec<_>>(), &td);
    let row_us = [r[0], r[1], r[2], r[3]];
    let i = if xi.is_empty() { vec![0.0; 1 + SHARES.len()] } else { fit_rel(&xi, &ti) };
    let kn = if kpath && !xk.is_empty() { fit_rel(&xk, &tk) } else { i.clone() };
    // the randomised levels' difference in microseconds (the gate weighs microseconds saved against microseconds
    // spent, and the difference of a read of a few rows can be about 0)
    let rl = if xr.is_empty() { vec![0.0; 2] } else { fit_scaled(&xr, &trd, &vec![1.0; trd.len()]) };
    let xe = if xx.is_empty() { i.clone() } else { fit_rel(&xx, &tx) };
    let (kcl_us, kcut_row_us) = (kn[0], [kn[1], kn[2], kn[3], kn[4]]);
    let mut m = Measured {
        dir_us,
        row_us,
        cl_us: i[0],
        cut_row_us: [i[1], i[2], i[3], i[4]],
        cut_us: med(&mut cut),
        grp_us: med(&mut grp),
        sig_us: med(&mut sig),
        rot_us: med(&mut rot),
        kcl_us,
        kcut_row_us,
        rcl_us: rl[0],
        rrow_us: rl[1],
        prow_us: row_us,
        pkcl_us: kcl_us,
        pkcut_row_us: kcut_row_us,
        share: 1.0,
        anc_us: med(&mut anc),
        seed_us: med(&mut seed),
        xcut_us: med(&mut xcut),
        xcl_us: xe[0],
        xcut_row_us: [xe[1], xe[2], xe[3], xe[4]],
        crow_us: med(&mut crow),
    };
    // the second set, after every read above (which it leaves as they were timed)
    if kpath {
        measure_priced(ix, &mut m);
    }
    Some(m)
}

/// The clusters a group's setup is shared by (`Measured::share`): over `T_SHARE` pseudo-queries (corpus rows spread
/// over the index), unfiltered, the clusters approximate k-NN at `PSI` reads (k = 10, the switches off, the constants
/// `m`) per group they fall in, sum |read| / sum |groups of read|; at least 1.
///
/// Why this and not a formula. A query reading m of K clusters spread over G groups of K / G would, were its clusters
/// drawn at random, touch G (1 - (1 - 1 / G)^m) groups, sharing each by about 1 + m / (2 G) clusters when m is small
/// against G: 1.05 on glove at 1,000 rows (K 1,184, G 237, m about 30), where the open-cost study found 2.3 to 2.6
/// in place. The clusters a query reads are neighbours, and so are the clusters of a group (the groups are fitted on
/// the centres), so they share groups far more than chance; the sharing is between that and K / G (5 on glove, 125 on
/// LAION 1M). It depends on the index's groups (their clusters, how compact) and on how many clusters a query reads,
/// both of which the reads themselves give. The clusters read stand for those opened: the sharing priced is that of a
/// reader that opens what it reads, which is what the price is to let it do. Corpus rows read fewer clusters than
/// out-of-distribution queries, so the share is, if anything, low (the setup priced high, as before).
fn group_share(ix: &Index2, m: &Measured) -> f64 {
    let Ok(ad) = Adaptive::new(ix, *m) else { return 1.0 };
    let (mut read, mut groups) = (0usize, 0usize);
    let mut seen = vec![false; ix.groups.len()];
    for row in spread(ix.nrows, T_SHARE) {
        let x: Vec<f64> = ix.full_row_f16(row).iter().map(|&h| f16_to_f32(h) as f64).collect();
        let xn = x.iter().map(|v| v * v).sum::<f64>().sqrt();
        if xn < 0.5 {
            continue;
        }
        let q: Vec<f32> = x.iter().map(|v| (v / xn) as f32).collect();
        let info = ad.knn_with(ix, &q, 10, None, PSI, Plan::default(), false).1;
        seen.iter_mut().for_each(|s| *s = false);
        for &ci in &info.read {
            let g = ix.cl[ci as usize].g;
            groups += !seen[g] as usize;
            seen[g] = true;
        }
        read += info.read.len();
    }
    if groups == 0 { 1.0 } else { (read as f64 / groups as f64).max(1.0) }
}

/// The pseudo-queries `group_share` reads (corpus rows): at most about 1 ms each on a million rows.
const T_SHARE: usize = 64;

/// The second set of constants (`Measured::priced`, for approximate k-NN under `opts::MEASURE_PRICED`) on `m`, timed
/// after `measure_once`'s reads so that those stay as they were:
/// - why: `measure_once` reads each cluster six times a pseudo-query and share (three paths at two k-th bests), so all
///   but the first read of a cluster find its rows in the caches, and the second k-th best (the 100th) is lower than
///   any a k = 10 query meets. A query reads a cluster once, at the running k-th best of the clusters before it.
/// - pseudo-queries: `T_QUERIES` x `SHARES.len()` corpus rows, each between two of `measure_once`'s (whose reads would
///   have left their clusters' rows in the caches), query j under visible share j mod 4;
/// - for each, the first 2 `T_CLUSTERS` clusters of the order k-NN starts in (mu + `ORDER_C` sigma), each met at the
///   running k-th best (k = 10) of those before it. Each is read once, on one path, the paths alternating along the
///   order (from a parity by query): on k-NN's index path as `measure_once` reads it (the level width at `PSI`, the
///   coefficients from its sigma, no randomised level, its sorted range at that k-th best, its group set up
///   beforehand), or directly; then read again, untimed, to move the running k-th best on. A cluster met before k
///   items are held is left out (k-NN reads it directly whatever its prices);
/// - the fits are `measure_once`'s: the index path's fixed cost and cost per row its range leaves (relative least
///   squares) give `pkcl_us` and `pkcut_row_us`, the direct reads less `dir_us` per share `prow_us` (a share without a
///   read, or whose fit is 0, keeps `row_us`; no read on the index path keeps `kcl_us` and `kcut_row_us`);
/// - `share` from `group_share`.
fn measure_priced(ix: &Index2, m: &mut Measured) {
    let (n, k, nl) = (ix.n(), ix.k(), ix.meta.nl());
    let Some(st) = ix.order.as_ref() else { return };
    let plan = Plan::default();
    let nq = T_QUERIES * SHARES.len();
    let sets: Vec<Option<Vis2>> = SHARES.iter().map(|&s| {
        (s > 1).then(|| {
            let bm: RoaringBitmap = (0..ix.nrows).filter(|&r| ((r as u64).wrapping_mul(0x9E37_79B9_7F4A_7C15) >> 32).is_multiple_of(s)).map(|r| ix.row_ent[r]).collect();
            Vis2::new(ix, &bm)
        })
    }).collect();
    let (mut xd, mut td, mut xk, mut tk) = (Vec::new(), Vec::new(), Vec::new(), Vec::new());
    let mut p = vec![0f32; st.r];
    let cuts = ix.nukey.is_empty();
    for j in 0..nq {
        // halfway between two of measure_once's rows (spread over T_QUERIES), and between each other
        let row = ((2 * j + 1) * ix.nrows / (2 * nq)).min(ix.nrows - 1);
        let x: Vec<f64> = ix.full_row_f16(row).iter().map(|&h| f16_to_f32(h) as f64).collect();
        let xn = x.iter().map(|v| v * v).sum::<f64>().sqrt();
        if xn < 0.5 {
            continue;
        }
        let q: Vec<f32> = x.iter().map(|v| (v / xn) as f32).collect();
        let si = j % SHARES.len();
        let vis = sets[si].as_ref();
        let nv_of = |ci: usize| vis.map_or(ix.cl[ci].r1 - ix.cl[ci].r0, |v| v.cl_cnt[ci] as usize);
        let pr = prep2(ix, &q);
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        let mut order: Vec<(f64, usize)> = (0..k).filter(|&ci| nv_of(ci) > 0).map(|ci| (ix.qm(&pr.q64, ci) + ORDER_C * sigma_of(st, st.rest(ci), n, ci, &pr.q32, qq, &mut p), ci)).collect();
        order.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
        order.truncate(2 * T_CLUSTERS);
        let first: Vec<usize> = order.iter().map(|x| x.1).collect();
        if cuts {
            pr.anc_among(ix, Some(&first[..T_CLUSTERS.min(first.len())]));
        }
        let mut gs: Vec<usize> = first.iter().map(|&ci| ix.cl[ci].g).collect();
        gs.sort_unstable();
        gs.dedup();
        for &g in &gs {
            get_gq2(ix, &pr, g, &mut Stats::new(nl));
        }
        let onehot = |x: f64| -> Vec<f64> { (0..SHARES.len()).map(|s| if s == si { x } else { 0.0 }).collect() };
        let mut run = KnnReader::new(ix, &pr, vis, 10, plan, Stats::new(nl));
        for (i, &ci) in first.iter().enumerate() {
            let t = run.kth();
            let nv = nv_of(ci);
            if t > f64::NEG_INFINITY {
                if (i + j) % 2 == 0 {
                    td.push(timed_visit(KnnReader::new(ix, &pr, vis, 10, plan, Stats::new(nl)), ci, KnnPath::Direct, t).max(1e-3));
                    xd.push(onehot(nv as f64));
                } else {
                    let cut = cuts.then(|| Cut2::new(ix, &pr, ci, t));
                    let c = cut.map_or(nv, |x| range_rows(vis, x.range));
                    if c > 0 {
                        let mut r = KnnReader::new(ix, &pr, vis, 10, plan, Stats::new(nl)).with_width(PSI).lean();
                        (r.coef, r.cut) = (Some(st.coefs_of(ci, n, &pr.q32)), cut);
                        tk.push(timed_visit(r, ci, KnnPath::Index, t).max(1e-3));
                        xk.push([vec![1.0], onehot(c as f64)].concat());
                    }
                }
            }
            run.visit(ci, KnnPath::Direct);
        }
    }
    if !xd.is_empty() {
        let r = fit_scaled(&xd, &td.iter().map(|&t| t - m.dir_us).collect::<Vec<_>>(), &td);
        for s in 0..SHARES.len() {
            if r[s] > 0.0 {
                m.prow_us[s] = r[s];
            }
        }
    }
    if !xk.is_empty() {
        let w = fit_rel(&xk, &tk);
        m.pkcl_us = w[0];
        for s in 0..SHARES.len() {
            if xk.iter().any(|x| x[1 + s] > 0.0) {
                m.pkcut_row_us[s] = w[1 + s];
            }
        }
    }
    m.share = group_share(ix, m);
}

/// The cost model's constants timed on `ix`, on the calling thread's pool (one thread in the bindings): `measure_once`,
/// timed again once when its constants fail `Measured::check`. A few seconds on a million rows. An error says why
/// they could not be timed (no stored vectors, too few rows) or what the timing gave.
pub fn measure(ix: &Index2) -> Result<Measured, String> {
    if !matches!(ix.full, Full2::Real { .. }) || ix.k() == 0 || ix.nrows < 2 {
        return Err("the cost model is timed on stored vectors, and this index has none (or fewer than 2 rows)".into());
    }
    let mut why = String::new();
    for _ in 0..2 {
        match measure_once(ix) {
            None => return Err("no pseudo-query found 10 visible rows to time the reads at; the index is too small".into()),
            Some(m) => match m.check() {
                Ok(()) => return Ok(m),
                Err(e) => why = format!("the timing gave {e} ({})", m.to_kv().trim().replace('\n', " ")),
            },
        }
    }
    Err(format!("{why}, twice; the machine may be too busy to time on: time it again when it is not"))
}

/// The cache of the measured constants in an index directory.
pub const COMPUTE_CACHE: &str = "compute-constants.txt";
/// The version of its key: changed when the timing or the key changes, so older caches are timed again.
pub const COMPUTE_KEY_VERSION: u32 = 17;

/// The key the measured constants are cached under: the key's version; the machine and CPU (`machine_and_cpu`) and the
/// instruction set the library was built for; the library (`store::LIB_FINGERPRINT`); the index (its shape and its
/// plan, `Index2::plan_hash`, which follows the build options that set the encoding, and whether it is norm-sorted);
/// and where its vectors are read from (in memory, or a file and its read policy). One line.
pub fn compute_key(ix: &Index2) -> String {
    let (machine, cpu) = machine_and_cpu();
    let isa = if cfg!(target_feature = "avx512f") { "avx512" } else if cfg!(target_feature = "avx2") { "avx2" } else { "base" };
    let rows = match ix.own_rows() {
        Some(r) => match r.file_path() {
            Some(p) => format!("file {} uring {} priced {}", p.display(), r.uring(), r.priced()),
            None => "memory".into(),
        },
        None => "parent's".into(),
    };
    format!("v{COMPUTE_KEY_VERSION}; machine {machine}; cpu {cpu}; isa {isa}; lib {}; n {}; rows {}; clusters {}; groups {}; plan {:016x}; nusort {}; vectors {rows}",
            super::store::LIB_FINGERPRINT, ix.n(), ix.nrows, ix.k(), ix.groups.len(), ix.plan_hash(), !ix.nukey.is_empty())
}

fn read_cache(path: &std::path::Path, key: &str) -> Result<Measured, String> {
    let s = std::fs::read_to_string(path).map_err(|_| format!("no cache at {}", path.display()))?;
    let k = s.lines().find_map(|l| l.strip_prefix("key=")).ok_or_else(|| format!("{} is not a cache of measured constants", path.display()))?;
    if k != key {
        return Err(format!("{} was for another machine, build or index ({k})", path.display()));
    }
    Measured::from_kv(&s).map_err(|e| format!("{}: {e}", path.display()))
}

/// The constants cached at `path` under `key`, else `time()`'s, saved there under `key` (written whole, under an
/// exclusive lock on `path` with the extension `lock`, so that two opens do not time at once: one that waited reads
/// what the other saved); and how they were found. Constants that fail `Measured::check` are never saved: an error
/// says why.
pub fn cached_measured(path: &std::path::Path, key: &str, time: impl FnOnce() -> Result<Measured, String>) -> Result<(Measured, String), String> {
    let why = match read_cache(path, key) {
        Ok(m) => return Ok((m, format!("read from {}", path.display()))),
        Err(e) => e,
    };
    let lock = lock_file(&path.with_extension("lock"));
    if lock.is_some() {
        if let Ok(m) = read_cache(path, key) {
            return Ok((m, format!("read from {}, saved by another open while this one waited", path.display())));
        }
    }
    let why = if why.starts_with("no cache") { format!("timed: {why}") } else { format!("timed again: {why}") };
    let m = time().and_then(|m| m.check().map(|_| m)).map_err(|e| format!("{why}; but they could not be timed: {e}"))?;
    let why = match write_atomic(path, &format!("key={key}\n{}", m.to_kv())) {
        Ok(()) => format!("{why}; saved in {}", path.display()),
        Err(e) => format!("{why}; not saved in {} ({e})", path.display()),
    };
    drop(lock);
    Ok((m, why))
}

/// The measured constants of this machine for `ix`: from `COMPUTE_CACHE` in the index directory `dir`, else from the
/// per-user cache (`user_cache_dir`, a file named by the key) when `dir` cannot be written, else timed (`measure`)
/// and saved there. Logged. An error says why they could be neither read nor timed.
pub fn measured_constants(ix: &Index2, dir: &str, log: &mut dyn FnMut(String)) -> Result<Measured, String> {
    let key = compute_key(ix);
    let main = std::path::Path::new(dir).join(COMPUTE_CACHE);
    let path = match user_cache_dir() {
        Some(u) if read_cache(&main, &key).is_err() && !dir_writable(std::path::Path::new(dir)) => {
            let _ = std::fs::create_dir_all(&u);
            u.join(format!("compute-constants-{:016x}.txt", fnv1a64(key.as_bytes())))
        }
        _ => main,
    };
    let t = Timer::new();
    match cached_measured(&path, &key, || measure(ix)) {
        Ok((m, why)) => {
            log(format!("[approx] measured constants {}: {why}, in {:.1}s", m.to_kv().trim().replace('\n', " "), t.s()));
            Ok(m)
        }
        Err(e) => {
            log(format!("[approx] no measured constants: {e}"));
            Err(e)
        }
    }
}

/// What one approximate query did. `path`: "probe" (k-NN stopped by its knob; a threshold query's clusters read),
/// "scan" (k-NN with no more visible rows than k, scanned), "exact" (k-NN at psi infinite: the exact query), "sparse"
/// (a threshold query that is the exact one from
/// the start, on a visible set the exact query scans first; nothing else done), "empty". `read`: the clusters the
/// probe read, in order; `priced`: the clusters given a sigma, in order; k-NN's `lam_read` and `lam_priced`: the order's
/// lambda when each read was chosen and the stream's when each priced cluster left it, `rekeys`: the stream's re-keyings,
/// `delta` and `rho`: the estimates at the end, `batched`: the clusters of at most r visible rows read straight into the
/// direct batch (not in `read`). Costs are modelled (`Measured`): `cost`
/// what the query paid in all; k-NN's `direct_cost`, `index_cost` (its groups' setups included) and `sigma_cost`;
/// a threshold query's `scan_cost` (every visible cluster read directly).
#[derive(Clone, Debug, Default)]
pub struct AdaptiveInfo {
    pub path: &'static str,
    pub read: Vec<u32>,
    pub priced: Vec<u32>,
    pub direct: usize,
    pub index: usize,
    pub groups: usize,
    pub spreads: usize,
    pub cost: f64,
    pub direct_cost: f64,
    pub index_cost: f64,
    pub sigma_cost: f64,
    pub scan_cost: f64,
    pub lam_read: Vec<f64>,
    pub lam_priced: Vec<f64>,
    pub rekeys: usize,
    pub delta: f64,
    pub rho: f64,
    pub batched: usize,
    /// with the centres' own code (`ccode`): the clusters the stream scored exactly (today's int8 centres)
    pub scored: usize,
    /// k-NN's index-path clusters whose gate decided (rows past their deterministic levels), and of those, the ones
    /// read through the randomised levels (`KnnReader::gated`)
    pub gated: usize,
    pub rand: usize,
    /// the one-price stop (`knn_oneprice`): tau-hat, its Newton steps, the clusters in the read set, and the cycles
    /// (`tick`) of the tau-hat solve and of the whole query
    pub tau: f64,
    pub tau_steps: usize,
    pub cut: usize,
    pub tau_cyc: u64,
    pub query_cyc: u64,
    /// approximate k-NN only: why today's stop answered rather than the one-price stop ("" when the stop ran, or for an
    /// exact query), in the order `Adaptive::knn` checks: "switched off" (`opts::ONE_PRICE_OFF`), "no calibration",
    /// "empty calibration" (no target), "stale calibration" (a file older than `oneprice::CAL_FORMAT`), "target not
    /// reached" (the refinement stopped at its ceiling), "too few queries" (fewer than `oneprice::MIN_QUERIES`), "no k range" (no curve
    /// across k: a calibration of one k, or a file written before calibrations stored their k; never used),
    /// "visible set clustered" (`oneprice::VIS_DISP_MAX`), "visible set sparse" (fewer than `oneprice::VIS_ROWS_MIN`
    /// visible rows a cluster holding one, on average), "k out of range" (k, or the effective k under a visible set,
    /// outside the calibration's stored k: only that range was validated), "visible rows skewed" (the stop's guard
    /// handed the query back after its first cluster, `oneprice::GUARD_DELTA`)
    pub fallback: &'static str,
    /// the one-price stop: the gamma it read with (read off the calibration's curve at `k_eff` for the dial, the psi
    /// argument), and the k it was read at (the query's k, or under a visible set the effective k = k N / N_vis). On
    /// the fallback "visible rows skewed", `gamma` holds today's psi the query ran at (the curve's level width at k)
    pub gamma: f64,
    pub k_eff: f64,
}

/// A cluster's key in a max-heap, the lower cluster first among equal keys.
#[derive(PartialEq)]
struct Key(f64, Reverse<usize>);
impl Eq for Key {}
impl PartialOrd for Key {
    fn partial_cmp(&self, o: &Self) -> Option<std::cmp::Ordering> {
        Some(self.cmp(o))
    }
}
impl Ord for Key {
    fn cmp(&self, o: &Self) -> std::cmp::Ordering {
        self.0.total_cmp(&o.0).then(self.1.cmp(&o.1))
    }
}

/// The stream as it was: a max-heap of every key, heapified again at each re-key (`opts::HEAP_STREAM`, a timing arm
/// only; the same order as `TopStream`).
pub(crate) struct HeapStream {
    h: BinaryHeap<Key>,
    pub cyc: u64,
}

impl HeapStream {
    pub(crate) fn new(ids: &[usize], f: impl Fn(usize) -> f64) -> HeapStream {
        let t = tick();
        let h = ids.iter().map(|&c| Key(f(c), Reverse(c))).collect();
        HeapStream { h, cyc: tick() - t }
    }
    pub(crate) fn len(&self) -> usize {
        self.h.len()
    }
    pub(crate) fn rekey(&mut self, f: impl Fn(usize) -> f64) {
        let t = tick();
        self.h = std::mem::take(&mut self.h).into_vec().into_iter().map(|Key(_, Reverse(c))| Key(f(c), Reverse(c))).collect();
        self.cyc += tick() - t;
    }
    pub(crate) fn pop(&mut self) -> Option<usize> {
        let t = tick();
        let c = self.h.pop().map(|Key(_, Reverse(c))| c);
        self.cyc += tick() - t;
        c
    }
    /// The next cluster's key, None when none is left.
    pub(crate) fn peek(&mut self) -> Option<f64> {
        self.h.peek().map(|k| k.0)
    }
}

/// Either stream (`opts::HEAP_STREAM` picks the heap).
pub(crate) enum Stream {
    Top(TopStream),
    Heap(HeapStream),
}

impl Stream {
    pub(crate) fn new(heap: bool, ids: &[usize], f: impl Fn(usize) -> f64) -> Stream {
        if heap { Stream::Heap(HeapStream::new(ids, f)) } else { Stream::Top(TopStream::new(ids, f)) }
    }
    pub(crate) fn len(&self) -> usize {
        match self { Stream::Top(s) => s.len(), Stream::Heap(s) => s.len() }
    }
    pub(crate) fn rekey(&mut self, f: impl Fn(usize) -> f64) {
        match self { Stream::Top(s) => s.rekey(f), Stream::Heap(s) => s.rekey(f) }
    }
    #[inline]
    pub(crate) fn pop(&mut self) -> Option<usize> {
        match self { Stream::Top(s) => s.pop(), Stream::Heap(s) => s.pop() }
    }
    /// The next cluster's key, None when none is left.
    #[inline]
    pub(crate) fn peek(&mut self) -> Option<f64> {
        match self { Stream::Top(s) => s.peek(), Stream::Heap(s) => s.peek() }
    }
    pub(crate) fn cyc(&self) -> u64 {
        match self { Stream::Top(s) => s.cyc, Stream::Heap(s) => s.cyc }
    }
}

/// The k-NN stream: clusters given out in decreasing `Key` order (the lower cluster first among equal values), the
/// order a max-heap of their keys pops them in, without comparing all K keys. The keys are spread by value into
/// about K / 2 buckets of equal width, the top bucket first (one counting sort, no comparison); a bucket is sorted when
/// the stream reaches it. The bucket of a key is a monotone function of its value (a subtraction, a product by a
/// positive scale and a floor, each monotone in floating point), and equal values share a bucket, so the order given
/// out is exactly the heap's. With a key that is not finite the stream falls back to sorting every key. A re-key
/// (`rekey`) recomputes the keys of every cluster not yet given out and spreads them again. `cyc` holds the cycles of
/// the build, the bucket sorts and the re-keys (`tick`).
pub(crate) struct TopStream {
    /// the clusters not yet spread out of: (key, cluster) in bucket order from `start[b]` on
    ent: Vec<(f64, usize)>,
    /// bucket starts into `ent` (one more than the buckets)
    start: Vec<u32>,
    /// the next bucket
    b: usize,
    /// the bucket being given out, ascending: the next cluster is the last
    buf: Vec<Key>,
    pub cyc: u64,
}

impl TopStream {
    pub(crate) fn new(ids: &[usize], f: impl Fn(usize) -> f64) -> TopStream {
        let t = tick();
        let mut s = TopStream { ent: Vec::new(), start: Vec::new(), b: 0, buf: Vec::new(), cyc: 0 };
        let kv: Vec<(f64, usize)> = ids.iter().map(|&c| (f(c), c)).collect();
        s.spread(kv);
        s.cyc = tick() - t;
        s
    }

    /// `kv` spread into buckets, top first.
    fn spread(&mut self, kv: Vec<(f64, usize)>) {
        let n = kv.len();
        self.b = 0;
        self.buf.clear();
        let (mut lo, mut hi) = (f64::INFINITY, f64::NEG_INFINITY);
        let mut finite = true;
        for &(v, _) in &kv {
            lo = lo.min(v);
            hi = hi.max(v);
            finite &= v.is_finite();
        }
        let nb = (n / 2).max(1);
        if !finite || n < 2 || !(hi > lo) || !((hi - lo) * (nb as f64)).is_finite() {
            // one bucket: sorted when first reached
            self.ent = kv;
            self.start = vec![0, n as u32];
            return;
        }
        let scale = (nb as f64) / (hi - lo);
        let bucket = |v: f64| (((hi - v) * scale) as usize).min(nb - 1);
        let bks: Vec<u32> = kv.iter().map(|&(v, _)| bucket(v) as u32).collect();
        let mut cnt = vec![0u32; nb + 1];
        for &bk in &bks {
            cnt[bk as usize + 1] += 1;
        }
        for i in 0..nb {
            cnt[i + 1] += cnt[i];
        }
        let mut pos = cnt.clone();
        let mut ent = vec![(0f64, 0usize); n];
        for (&e, &bk) in kv.iter().zip(&bks) {
            ent[pos[bk as usize] as usize] = e;
            pos[bk as usize] += 1;
        }
        self.ent = ent;
        self.start = cnt;
    }

    /// The clusters not yet given out.
    pub(crate) fn len(&self) -> usize {
        self.buf.len() + self.ent.len() - self.start[self.b] as usize
    }

    /// Every remaining cluster's key recomputed by `f`.
    pub(crate) fn rekey(&mut self, f: impl Fn(usize) -> f64) {
        let t = tick();
        let from = self.start[self.b] as usize;
        let kv: Vec<(f64, usize)> = self.buf.iter().map(|&Key(_, Reverse(c))| c).chain(self.ent[from..].iter().map(|&(_, c)| c)).map(|c| (f(c), c)).collect();
        self.spread(kv);
        self.cyc += tick() - t;
    }

    /// The bucket being given out filled from the next buckets until it holds a cluster (sorted as it is reached);
    /// false when none is left.
    #[inline]
    fn fill(&mut self) -> bool {
        while self.buf.is_empty() {
            if self.b + 1 >= self.start.len() {
                return false;
            }
            let (a, z) = (self.start[self.b] as usize, self.start[self.b + 1] as usize);
            self.b += 1;
            if z > a {
                let t = tick();
                self.buf.extend(self.ent[a..z].iter().map(|&(v, c)| Key(v, Reverse(c))));
                self.buf.sort_unstable();
                self.cyc += tick() - t;
            }
        }
        true
    }

    /// The next cluster, None when none is left.
    pub(crate) fn pop(&mut self) -> Option<usize> {
        if !self.fill() {
            return None;
        }
        self.buf.pop().map(|Key(_, Reverse(c))| c)
    }

    /// The next cluster's key, None when none is left.
    pub(crate) fn peek(&mut self) -> Option<f64> {
        if !self.fill() {
            return None;
        }
        self.buf.last().map(|k| k.0)
    }
}

/// The k-NN stream (today's stop) and the one-price stop's first selection: the clusters not yet given out stream by
/// their widened keys (`up`: with the centres' own code, `ccode`, the code's estimate of q.m plus `CENTRE_PSI` times its
/// spread in place of q.m; without it, q.m itself), and a cluster whose q.m is not yet known is scored exactly (today's
/// int8 centre) when it reaches the front of that stream; the clusters at the front stream by their exact keys (`ex`).
/// A cluster is given out when its exact key is at least every widened key left, so the order is the exact keys'
/// wherever no estimate's error exceeds its widening (and always without the code, the two keys then being one).
pub(crate) struct Refined {
    up: Stream,
    ex: BinaryHeap<Key>,
    /// clusters scored exactly, and the cycles of their scores (`tick`)
    pub scored: usize,
    pub cyc: u64,
}

impl Refined {
    pub(crate) fn new(heap: bool, ids: &[usize], f: impl Fn(usize) -> f64) -> Refined {
        Refined { up: Stream::new(heap, ids, f), ex: BinaryHeap::new(), scored: 0, cyc: 0 }
    }
    pub(crate) fn len(&self) -> usize {
        self.up.len() + self.ex.len()
    }
    /// The next cluster: `score(c)` gives a cluster's exact q.m when it reaches the front of the widened stream and
    /// `qm` does not hold it yet (NaN; kept there), `key(c, q.m)` its exact key.
    pub(crate) fn pop(&mut self, qm: &mut [f64], score: impl Fn(usize) -> f64, key: impl Fn(usize, f64) -> f64) -> Option<usize> {
        loop {
            let next = self.up.peek();
            match (self.ex.peek(), next) {
                (Some(&Key(v, _)), Some(u)) if v >= u => return self.ex.pop().map(|Key(_, Reverse(c))| c),
                (Some(_), None) => return self.ex.pop().map(|Key(_, Reverse(c))| c),
                (_, Some(_)) => {
                    let c = self.up.pop().unwrap();
                    if qm[c].is_nan() {
                        let t = tick();
                        qm[c] = score(c);
                        self.cyc += tick() - t;
                        self.scored += 1;
                    }
                    self.ex.push(Key(key(c, qm[c]), Reverse(c)));
                }
                (None, None) => return None,
            }
        }
    }
    /// Every remaining cluster's key recomputed: `upper(c)` for those not yet scored, `key(c, q.m)` for those scored.
    pub(crate) fn rekey(&mut self, qm: &[f64], upper: impl Fn(usize) -> f64, key: impl Fn(usize, f64) -> f64) {
        self.up.rekey(upper);
        self.ex = std::mem::take(&mut self.ex).into_vec().into_iter().map(|Key(_, Reverse(c))| Key(key(c, qm[c]), Reverse(c))).collect();
    }
    pub(crate) fn cyc(&self) -> u64 {
        self.up.cyc()
    }
}

/// The centres as an approximate query reads them (`Adaptive::centres_for`): q.m of every cluster scored so far (every
/// cluster without the centres' own code), and with the code each centre's estimate widened by `CENTRE_PSI` spreads
/// (`up`), a cluster being scored exactly (today's int8 centre, `score`) only when a decision needs its q.m. The
/// clusters so scored and their cycles (`tick`).
pub(crate) struct CentreView {
    pub qm: Vec<f64>,
    pub up: Option<Vec<f32>>,
    pub scored: usize,
    pub cyc: u64,
}

impl CentreView {
    /// Cluster c's widened estimate while it is not scored; its q.m once it is, and always without the code. An upper
    /// bound on q.m wherever the code's error is within its widening.
    #[inline]
    pub(crate) fn upper(&self, c: usize) -> f64 {
        match &self.up {
            Some(u) if self.qm[c].is_nan() => u[c] as f64,
            _ => self.qm[c],
        }
    }
    /// `upper` of cluster c from the code's widened estimates `up` (None: no code) and the scores `qm` (for a caller
    /// holding `qm` apart from its view).
    #[inline]
    pub(crate) fn widened(up: &Option<Vec<f32>>, qm: &[f64], c: usize) -> f64 {
        match up {
            Some(u) if qm[c].is_nan() => u[c] as f64,
            _ => qm[c],
        }
    }
    /// The clusters `cs` scored, those not yet: one at a time in row order with the next rows read ahead, or, when they
    /// are at least `BATCH_SHARE` of all, with today's scan of every centre (its cost then at most today's plus the
    /// code's).
    pub(crate) fn score_all(&mut self, ad: &Adaptive, ix: &Index2, q32: &[f32], cs: &[usize]) {
        let mut todo: Vec<usize> = cs.iter().copied().filter(|&c| self.qm[c].is_nan()).collect();
        if todo.is_empty() {
            return;
        }
        let t = tick();
        if todo.len() as f64 >= BATCH_SHARE * ix.k() as f64 {
            let all = ad.centres.centre_scores(ix, q32);
            for &c in &todo {
                self.qm[c] = all[c];
            }
        } else {
            todo.sort_unstable();
            for (i, &c) in todo.iter().enumerate() {
                if let Some(&nx) = todo.get(i + 4) {
                    ad.centres.prefetch_centre(ix, nx);
                }
                self.qm[c] = ad.centres.centre_score(ix, q32, c);
            }
        }
        self.cyc += tick() - t;
        self.scored += todo.len();
    }
    /// The scored clusters and their cycles booked to `st` (`Q_NCENTRES`, `Q_CEXACT`), with the code.
    fn book(&self, st: &mut Stats) {
        if self.up.is_some() {
            st.cyc2[Q_NCENTRES] += self.scored as u64;
            st.cyc2[Q_CEXACT] += self.cyc;
        }
    }
}



/// Per randomised level, the spread of a row's error as a share of its certified half-width: the median over the groups
/// of 1 / c (its half-width is c times the spread, c the certified constant `GroupPlan2::csgl`).
fn inv_c_of(ix: &Index2) -> Vec<f64> {
    let ndl = ix.meta.ndl();
    (ndl..ix.meta.nl()).map(|l| {
        let mut r: Vec<f64> = ix.groups.iter().filter(|gp| gp.cal.is_some()).map(|gp| 1.0 / gp.csgl[l - ndl] as f64).collect();
        r.sort_by(f64::total_cmp);
        r.get(r.len() / 2).copied().unwrap_or(1.0)
    }).collect()
}

/// Each level's factor on its half-width at psi (`Prep2::dial`): 1 at a deterministic level, min(1, psi / c) at a
/// randomised one (`inv_c` its 1 / c); 1 (certified) at psi infinite.
fn dial_of(inv_c: &[f64], ndl: usize, psi: f64) -> Vec<f32> {
    (0..ndl).map(|_| 1.0).chain(inv_c.iter().map(|&r| if psi.is_finite() { (psi * r).min(1.0) as f32 } else { 1.0 })).collect()
}

/// Which constants approximate k-NN prices its paths with: today's (`Adaptive::m`), item 3's (`opts::MEASURE_PRICED`,
/// `Measured::priced`), or item 3's sharing alone (`opts::MEASURE_SHARE`, `Measured::shared`). The last two keep
/// today's first `Z_DIRECT` direct reads.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Pricing {
    Today,
    Priced,
    Shared,
}

/// The example queries a calibration across k refines its largest k on (the first of them): a query's recall at a
/// large k is a mean over many items, so 200 pin the mean to about +-0.001 (`impl/filt2-onestop`).
const TOP_QUERIES: usize = 200;

/// How far the calibration's refinement raises a gamma (`refine_gamma`): `REFINE_STEPS` steps of `REFINE_STEP`, 3 in
/// all. A target not reached there is recorded (`oneprice::Calibration::unreached`), never stored as if it were.
const REFINE_STEP: f64 = 0.125;
const REFINE_STEPS: usize = 24;

/// The least x (from `from`, by `step`, at most `steps` steps, then 5 bisection steps in the last) with `ok(x)`, `ok`
/// rising in x; None when no x up to `from + steps step` is ok.
fn least_ok(ok: &dyn Fn(f64) -> bool, from: f64, step: f64, steps: usize) -> Option<f64> {
    if ok(from) {
        return Some(from);
    }
    let mut lo = from;
    for _ in 0..steps {
        let hi = lo + step;
        if ok(hi) {
            let (mut a, mut b) = (lo, hi);
            for _ in 0..5 {
                let m = 0.5 * (a + b);
                if ok(m) { b = m } else { a = m }
            }
            return Some(b);
        }
        lo = hi;
    }
    None
}

/// The approximate queries' state for one index.
pub struct Adaptive {
    pub m: Measured,
    /// `m.priced()`: k-NN's constants under `opts::MEASURE_PRICED`
    pub mp: Measured,
    /// `m.shared()`: k-NN's constants under `opts::MEASURE_SHARE`
    pub ms: Measured,
    /// the int8 centres
    centres: Approx,
    st: std::sync::Arc<super::order::OrderState>,
    /// per cluster, the variance its directions leave per other spanned dimension, and the largest variance along any
    /// direction (sigma <= sqrt(top |q|^2))
    rest: Vec<f64>,
    top: Vec<f64>,
    /// per cluster, the least variance along a direction it holds (sigma >= sqrt(low |q|^2))
    low: Vec<f64>,
    /// the pooled within-cluster covariance, whose share of its trace along the query scales the stream's radii
    pooled: super::order::Pooled,
    /// per randomised level, 1 / c (`inv_c_of`): k-NN at psi reads a randomised level, where its cluster's survivors
    /// enter them (`KnnReader::gated`), at psi / c of its half-width, at most the certified width
    inv_c: Vec<f64>,
    ndl: usize,
    /// the base settings a calibration starts from (`calibrate`: the rules' widths, the width line); queries run by the
    /// calibration's own settings (`Calibration::op_at`)
    pub op: super::oneprice::OnePrice,
    /// the index's one-price calibration, if one is stored and loaded: approximate k-NN runs the stop by it where it is
    /// usable and covers the query's k or effective k (`knn`), else today's stop
    pub cal: Option<super::oneprice::Calibration>,
    /// the fewest visible rows a cluster holding one must hold on average for the stop to run under a visible set
    /// (`oneprice::VIS_ROWS_MIN` by default)
    pub(crate) vis_rows_min: f64,
    /// With the centres' own code (`ccode`): the multiple of a centre's spread its estimate is widened by before the
    /// stream reaches it; None (the default): `CENTRE_PSI`.
    pub centre_psi: Option<f64>,
}

/// Per cluster, the path a threshold query reads it on and its cost, as k-NN prices it: the index path at the rows
/// its sorted range at t leaves (found only when the index path could be the cheaper) and its group's setup when the
/// group is new to the query, against the direct read; marks the groups the index path sets up.
struct Charges<'a> {
    m: &'a Measured,
    ix: &'a Index2,
    pr: &'a Prep2,
    vis: Option<&'a Vis2>,
    gset: Vec<bool>,
}

impl<'a> Charges<'a> {
    fn new(m: &'a Measured, ix: &'a Index2, pr: &'a Prep2, vis: Option<&'a Vis2>) -> Charges<'a> {
        Charges { m, ix, pr, vis, gset: vec![false; ix.groups.len()] }
    }

    /// The path for cluster ci, `nv` of its rows visible, at threshold t, its cost, whether it sets up a group, and on
    /// the index path the centre score and sorted range found here (none on a norm-sorted index), which the read takes.
    fn choose(&mut self, ci: usize, nv: usize, t: f64) -> (KnnPath, f64, bool, Option<Cut2>) {
        let (m, ix, pr) = (self.m, self.ix, self.pr);
        let rows = ix.cl[ci].r1 - ix.cl[ci].r0;
        let g = ix.cl[ci].g;
        let gnew = !self.gset[g] && pr.gq[g].get().is_none();
        let grp = if gnew { m.grp_us + m.rot_us } else { 0.0 };
        let dir = m.direct(nv, rows);
        if dir <= m.cut_us + m.cl_us + grp {
            return (KnnPath::Direct, dir, false, None);
        }
        // the rows the sorted range leaves (every one on a norm-sorted index, whose ranges need the group set up)
        let cut = ix.nukey.is_empty().then(|| Cut2::new(ix, pr, ci, t));
        let c = cut.map_or(nv, |x| range_rows(self.vis, x.range));
        let idx = m.index(c, nv, rows) + if c > 0 { grp } else { 0.0 };
        if idx < dir {
            self.gset[g] |= c > 0;
            (KnnPath::Index, idx, gnew && c > 0, cut)
        } else {
            (KnnPath::Direct, dir, false, None)
        }
    }
}

impl Adaptive {
    /// The state for `ix` with the constants `m` (checked, `Measured::check`): the int8 centres, and each cluster's
    /// spread's rest and bound from its stored directions.
    pub fn new(ix: &Index2, m: Measured) -> Result<Adaptive, String> {
        if !matches!(ix.full, Full2::Real { .. }) {
            return Err("the approximate queries read stored vectors, and this index has none; query it exactly (knn2, threshold2)".into());
        }
        m.check().map_err(|e| format!("the cost model cannot price a query: {e}"))?;
        let st = ix.order.clone().ok_or("this index holds no order state (the clusters' directions the approximate queries read); rebuild it")?;
        if ix.wforms.is_none() {
            return Err("this index holds no W2 forms (the approximate k-NN's width per cluster); rebuild it".into());
        }
        let r = st.r;
        let rest: Vec<f64> = (0..ix.k()).map(|c| st.rest(c)).collect();
        let top = (0..ix.k()).map(|c| st.lam.get(c * r).map_or(0.0, |&l| l as f64).max(rest[c])).collect();
        let low = (0..ix.k()).map(|c| st.lam[c * r..(c + 1) * r].iter().fold(rest[c], |a, &l| a.min(l as f64)) * (1.0 - 1e-9)).collect();
        let sizes: Vec<usize> = ix.cl.iter().map(|c| c.r1 - c.r0).collect();
        let pooled = super::order::Pooled::new(&st, &sizes, ix.n());
        Ok(Adaptive { m, mp: m.priced(), ms: m.shared(), centres: Approx::centres(ix), st, rest, top, low, pooled, inv_c: inv_c_of(ix), ndl: ix.meta.ndl(), op: Default::default(), cal: None, vis_rows_min: super::oneprice::VIS_ROWS_MIN, centre_psi: None })
    }

    /// Each level's factor on its half-width for a query at psi (`Prep2::dial`): 1 at a deterministic level (k-NN sets
    /// it cluster by cluster, `KnnReader::with_width`), min(1, psi / c) at a randomised one; 1 (certified) at psi
    /// infinite.
    pub fn dial(&self, psi: f64) -> Vec<f32> {
        dial_of(&self.inv_c, self.ndl, psi)
    }

    /// sigma_c(q) of cluster ci from its stored directions (`p` scratch of r values), the query's f32 values and |q|^2.
    pub(crate) fn sigma(&self, ix: &Index2, ci: usize, q32: &[f32], qq: f64, p: &mut [f32]) -> f64 {
        sigma_of(&self.st, self.rest[ci], ix.n(), ci, q32, qq, p)
    }

    /// The upper bound of cluster ci's key (sigma <= sqrt(top |q|^2)).
    fn bound(&self, ci: usize, qm: &[f64], psi: f64, qq: f64) -> f64 {
        self.bound_at(ci, qm[ci], psi, qq)
    }

    /// The upper bound of cluster ci's key for centre score `mu`.
    fn bound_at(&self, ci: usize, mu: f64, psi: f64, qq: f64) -> f64 {
        mu + psi * (self.top[ci] * qq).sqrt()
    }

    /// Read-only export for offline studies (no query reads it): every cluster's centre score mu_c (the int8 centres)
    /// and sigma_c(q) (its stored directions and rest), computed as approximate k-NN computes them, on the scaled
    /// query (`Prep2::unit`), then scaled back to the query's own units.
    pub fn centre_spreads(&self, ix: &Index2, q: &[f32]) -> (Vec<f64>, Vec<f64>) {
        let pr = prep2(ix, q).unit();
        let s = 2f64.powi(pr.sh);
        let qm = self.centres.centre_scores(ix, &pr.q32);
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        let mut p = vec![0f32; self.st.r];
        let sg = (0..ix.k()).map(|ci| self.sigma(ix, ci, &pr.q32, qq, &mut p) * s).collect();
        (qm.iter().map(|&x| x * s).collect(), sg)
    }

    /// Every cluster's key mu + psi sigma for the query `q` (for tests).
    #[cfg(test)]
    pub(crate) fn keys(&self, ix: &Index2, q: &[f32], psi: f64) -> Vec<f64> {
        let pr = prep2(ix, q);
        let qm = self.centres.centre_scores(ix, &pr.q32);
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        let mut p = vec![0f32; self.st.r];
        (0..ix.k()).map(|ci| qm[ci] + psi * self.sigma(ix, ci, &pr.q32, qq, &mut p)).collect()
    }

    /// The stream's scale of the radii for the query's f32 values `q32` (`p` scratch of r values):
    /// sqrt(q' C q / tr C), C the pooled within-cluster covariance.
    pub(crate) fn stream_scale(&self, q32: &[f32], p: &mut [f32]) -> f64 {
        let qq: f64 = q32.iter().map(|&x| x as f64 * x as f64).sum();
        if self.pooled.tr > 0.0 { (self.pooled.quad(q32, qq, p) / self.pooled.tr).sqrt() } else { 0.0 }
    }

    /// Every cluster's value in the k-NN stream at the order's `lam`, mu + lam rad sqrt(q' C q / tr C), for the query
    /// `q` (for tests).
    #[cfg(test)]
    pub(crate) fn stream_keys(&self, ix: &Index2, q: &[f32], lam: f64) -> Vec<f64> {
        let pr = prep2(ix, q);
        let qm = self.centres.centre_scores(ix, &pr.q32);
        let s = self.stream_scale(&pr.q32, &mut vec![0f32; self.st.r]);
        (0..ix.k()).map(|ci| qm[ci] + lam * self.st.rad[ci] * s).collect()
    }

    /// The studies' reference keys, mu + z(1, v) rad s (`sigma` false) or mu + z(1, v) sigma, z(1, v) =
    /// Phi^-1(v / (v + 1)) of each cluster's v visible rows (for tests).
    #[cfg(test)]
    pub(crate) fn z_keys(&self, ix: &Index2, q: &[f32], vis: Option<&Vis2>, sigma: bool) -> Vec<f64> {
        let pr = prep2(ix, q);
        let qm = self.centres.centre_scores(ix, &pr.q32);
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        let mut p = vec![0f32; self.st.r];
        let s = self.stream_scale(&pr.q32, &mut p);
        (0..ix.k()).map(|ci| {
            let v = vis.map_or(ix.cl[ci].r1 - ix.cl[ci].r0, |v| v.cl_cnt[ci] as usize) as f64;
            let z = if v == 0.0 { 0.0 } else { inv_norm(v / (v + 1.0)) };
            qm[ci] + z * if sigma { self.sigma(ix, ci, &pr.q32, qq, &mut p) } else { self.st.rad[ci] * s }
        }).collect()
    }

    /// The centres as an approximate query `pr` reads them (`CentreView`): with the index's centre code (`ccode`;
    /// unless `opts::CENTRE_CODE_OFF`) every centre's estimate widened by `CENTRE_PSI` spreads (`Adaptive::centre_psi`
    /// when set) and no q.m yet; else today's int8 scores of every centre. Its cycles go to `P_PLAN` (the code's also
    /// to `Q_CCODE`), its centres to `Q_NCCODE` or `Q_NCENTRES`.
    pub(crate) fn centres_for(&self, ix: &Index2, pr: &Prep2, st: &mut Stats) -> CentreView {
        let (k, tc) = (ix.k(), tick());
        let view = match ix.ccode.as_deref().filter(|_| pr.opts & opts::CENTRE_CODE_OFF == 0) {
            Some(cc) => {
                let cq = cc.query(pr);
                let mut up = Vec::new();
                cc.upper(&cq, self.centre_psi.unwrap_or(CENTRE_PSI), &mut up);
                st.cyc2[Q_CCODE] += tick() - tc;
                st.cyc2[Q_NCCODE] += k as u64;
                CentreView { qm: vec![f64::NAN; k], up: Some(up), scored: 0, cyc: 0 }
            }
            None => {
                st.cyc2[Q_NCENTRES] += k as u64;
                CentreView { qm: self.centres.centre_scores(ix, &pr.q32), up: None, scored: 0, cyc: 0 }
            }
        };
        st.cyc[P_PLAN] += tick() - tc;
        view
    }

    /// The cost of one sigma (measured, `Measured::sig_us`).
    fn sigma_cost(&self) -> f64 {
        self.m.sig_us
    }

    /// Approximate k-NN with knob `psi` (at least 0; `PSI` by default), as the module's comment says: the exact query
    /// (`knn2`) when psi is infinite; else the clusters in the order of mu + lambda sigma (lambda = delta + `ORDER_C`
    /// rho, from the rows of every cluster read directly so far; the stream by mu + lambda rad s, `LOOKAHEAD`
    /// priced ahead), whatever psi, psi moving only the stop, when the window's largest mu + (delta + psi rho) sigma is
    /// below the running k-th best (a heuristic). A cluster gets its sigma when
    /// the direct read it may save costs more than twice the sigma, else rad s stands for it. Each cluster is read directly or on the
    /// index path, whichever the measured constants price lower (`Measured::direct`, `Measured::kindex` at the rows its
    /// sorted range at the running k-th best leaves; a new group bought once its clusters' foregone savings reach its
    /// setup's cost); on the index path, its gate decides whether the rows the deterministic levels leave pass through
    /// the randomised levels (`KnnReader::gated`). Returns k items whenever
    /// k are visible. `plan` is the index path's and the exact query's.
    ///
    /// Under the runtime switch `opts::MEASURE_PRICED` (read once a query) the paths are priced by `Measured::priced`
    /// (the reads timed as a query meets the clusters, a new group's setup divided by its expected sharing), except that
    /// the first `Z_DIRECT` window clusters today's prices read directly are still read directly, so that the order and
    /// the stop have their moments (delta, rho) from the rows they had before.
    ///
    /// With a finite psi, where the index holds a usable one-price calibration across k (`cal`,
    /// `oneprice::Calibration::usable`), the query runs the one-price stop instead (`knn_oneprice`), psi being the dial:
    /// a gamma of the calibration's own k (`Calibration::dial_rule` gives a target recall's). Without a visible set it
    /// runs at any k from the calibration's first stored k to its last, at the gamma and settings the curve gives there
    /// (`Calibration::op_at`). Under a visible set it runs at the effective k = k N / N_vis when the visible rows spread
    /// over the clusters as a random draw does (`oneprice::dispersion` at most `oneprice::VIS_DISP_MAX`) and are not
    /// sparse (at least `vis_rows_min` visible rows a cluster holding one, on average); its first cluster is then read
    /// directly and, where its visible rows score far below their cluster's centre (the guard,
    /// `oneprice::GUARD_DELTA`), today's stop answers at the level width the curve gives for the same dial at k
    /// ("visible rows skewed"). Everything else takes today's stop, the info's `fallback` saying why
    /// (`oneprice_route`; `AdaptiveInfo::fallback`). Nothing is kept between queries, and exact queries (psi infinite)
    /// never consult the calibration.
    pub fn knn(&self, ix: &Index2, q: &[f32], kk: usize, vis: Option<&Vis2>, psi: f64, plan: Plan) -> (KnnOut2, AdaptiveInfo) {
        let o = opts::get();
        if !psi.is_finite() {
            return self.today(ix, q, kk, vis, psi, plan, o, "");
        }
        let (g, op, keff) = match self.oneprice_route(ix, kk, vis, psi, o) {
            Ok(x) => x,
            Err(why) => return self.today(ix, q, kk, vis, psi, plan, o, why),
        };
        let (out, mut info, handed_back) = self.knn_oneprice(ix, q, kk, g, plan, o & opts::MEASURE_PRICED != 0, &op, vis);
        (info.gamma, info.k_eff) = (g, keff);
        if !handed_back {
            return (out, info);
        }
        // the guard handed the query back: today's stop at the psi the calibration found for the same target at this k
        // (its level width there), the guard's reads counted in
        let (w, why) = match self.cal.as_ref().map(|c| c.op_at(psi, kk as f64)) {
            Some(Ok((_, t))) => (t.width_psi, "visible rows skewed"),
            // k itself below the stored k (only its effective k inside): no psi of today's is stored for it
            Some(Err(e)) => (PSI, e),
            None => (PSI, "no calibration"),
        };
        let (mut out2, mut info2) = self.today(ix, q, kk, vis, w, plan, o, why);
        out2.st.touched += out.st.touched;
        out2.st.full_reads += out.st.full_reads;
        out2.st.cyc[P_QUERY] += out.st.cyc[P_QUERY];
        info2.cost += info.direct_cost + info.sigma_cost;
        (info2.gamma, info2.k_eff) = (w, keff);
        (out2, info2)
    }

    /// Whether approximate k-NN at k = `kk` (finite `psi`) runs the one-price stop, checked in this order: the runtime
    /// switch `opts::ONE_PRICE_OFF` ("switched off"), a calibration ("no calibration"), its `Calibration::usable`, the
    /// effective k (k itself, or under a visible set k N / N_vis once the set is spread as a random draw, "visible set
    /// clustered" past `oneprice::VIS_DISP_MAX`, and not sparse, "visible set sparse" under `vis_rows_min` visible rows
    /// a cluster holding one), then the settings there (`Calibration::op_at`: "k out of range" outside the stored k).
    /// Returns (gamma, settings, effective k), or why not.
    fn oneprice_route(&self, ix: &Index2, kk: usize, vis: Option<&Vis2>, psi: f64, o: u64)
                      -> Result<(f64, super::oneprice::OnePrice, f64), &'static str> {
        if o & opts::ONE_PRICE_OFF != 0 {
            return Err("switched off");
        }
        let c = self.cal.as_ref().ok_or("no calibration")?;
        c.usable()?;
        let keff = match vis {
            None => kk as f64,
            Some(v) => {
                let n: Vec<usize> = ix.cl.iter().map(|x| x.r1 - x.r0).collect();
                let cnt: Vec<usize> = v.cl_cnt.iter().map(|&x| x as usize).collect();
                let (nvis, disp) = super::oneprice::dispersion(&n, &cnt);
                let held = cnt.iter().filter(|&&x| x > 0).count().max(1);
                if disp > super::oneprice::VIS_DISP_MAX {
                    return Err("visible set clustered");
                }
                if (nvis as f64) < self.vis_rows_min * held as f64 {
                    return Err("visible set sparse");
                }
                kk as f64 * n.iter().sum::<usize>() as f64 / nvis.max(1) as f64
            }
        };
        let (g, op) = c.op_at(psi, keff)?;
        Ok((g, op, keff))
    }

    /// The constants today's stop prices its paths with under the runtime switches `o` (`opts::MEASURE_SHARE`,
    /// `opts::MEASURE_PRICED`).
    fn pricing(o: u64) -> Pricing {
        if o & opts::MEASURE_SHARE != 0 {
            Pricing::Shared
        } else if o & opts::MEASURE_PRICED != 0 {
            Pricing::Priced
        } else {
            Pricing::Today
        }
    }

    /// Today's stop at `psi` (`knn_by`, priced as the switches `o` say), its info saying why it answered (`fallback`).
    #[allow(clippy::too_many_arguments)]
    fn today(&self, ix: &Index2, q: &[f32], kk: usize, vis: Option<&Vis2>, psi: f64, plan: Plan, o: u64, why: &'static str) -> (KnnOut2, AdaptiveInfo) {
        let (out, mut info) = self.knn_by(ix, q, kk, vis, psi, plan, Self::pricing(o));
        info.fallback = why;
        (out, info)
    }

    /// `knn` with the switch `opts::MEASURE_PRICED` given (`priced`).
    #[allow(clippy::too_many_arguments)]
    pub fn knn_with(&self, ix: &Index2, q: &[f32], kk: usize, vis: Option<&Vis2>, psi: f64, plan: Plan, priced: bool) -> (KnnOut2, AdaptiveInfo) {
        self.knn_by(ix, q, kk, vis, psi, plan, if priced { Pricing::Priced } else { Pricing::Today })
    }

    /// `knn` priced by `mode`.
    #[allow(clippy::too_many_arguments)]
    pub fn knn_by(&self, ix: &Index2, q: &[f32], kk: usize, vis: Option<&Vis2>, psi: f64, plan: Plan, mode: Pricing) -> (KnnOut2, AdaptiveInfo) {
        assert!(kk > 0, "approximate k-NN needs k of at least 1");
        assert!(psi >= 0.0, "psi is at least 0 (infinity is the exact query), not {psi}");
        let tm = Timer::new();
        let t0 = tick();
        let priced = mode != Pricing::Today;
        let (k, nl, m) = (ix.k(), ix.meta.nl(), match mode { Pricing::Today => &self.m, Pricing::Priced => &self.mp, Pricing::Shared => &self.ms });
        // under the switch, the window clusters read directly so far (their rows' moments taken), against Z_DIRECT
        let mut zdirect = 0usize;
        let rows_of = |ci: usize| ix.cl[ci].r1 - ix.cl[ci].r0;
        let nv_of = |ci: usize| vis.map_or(rows_of(ci), |v| v.cl_cnt[ci] as usize);
        let live: Vec<usize> = (0..k).filter(|&ci| nv_of(ci) > 0).collect();
        let nvis: usize = live.iter().map(|&ci| nv_of(ci)).sum();
        let mut info = AdaptiveInfo::default();
        let out = |ents: Vec<(f64, u32)>, mut st: Stats| {
            st.cyc[P_QUERY] += tick() - t0;
            KnnOut2 { ents, st, t_seed: 0.0, t_sweep: tm.ms(), t_sel: 0.0, npow: ix.meta.npow }
        };
        if nvis == 0 {
            info.path = "empty";
            return (out(Vec::new(), Stats::new(nl)), info);
        }
        if psi == f64::INFINITY {
            info.path = "exact";
            let mut o = knn2(ix, q, kk, vis, plan);
            // a scan counts its rows as read, not touched
            o.st.touched = o.st.touched.max(o.st.full_reads);
            return (o, info);
        }
        let pr = prep2(ix, q);
        let mut st = Stats::new(nl);
        if nvis <= kk {
            info.path = "scan";
            st.full_reads += nvis as u64;
            st.touched += nvis as u64;
            return (out(scan_knn(ix, &pr.q16, &pr.q32, pr.qn, kk, vis), st), info);
        }
        // scores below are the scaled query's (Prep2::unit), scaled back on the way out; the index path's deterministic
        // levels are read at each cluster's level width (`KnnReader::with_width`), its randomised ones at the dial
        let mut pr = pr.unit();
        pr.dial = self.dial(psi);
        // the centres scored (today's int8 centres), or, with the centres' own code, every centre's estimate widened by
        // its spread (`up`), the exact scores made as the stream reaches them (`centres_for`)
        let CentreView { mut qm, up, .. } = self.centres_for(ix, &pr, &mut st);
        let ts = tick();
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        let mut p = vec![0f32; self.st.r];
        // the visible rows' scores in their clusters' units, z = (s - mu) / sigma, over every cluster of the window read
        // directly (count, sum, sum of squares), and from them delta, rho and the order's lambda (0, 1 and ORDER_C until
        // two rows are in); the stream is re-keyed at the current lambda each time the rows behind it have doubled
        let (mut zn, mut zs, mut zss) = (0f64, 0f64, 0f64);
        let (mut delta, mut rho) = (0.0, 1.0);
        let mut lam = ORDER_C;
        let (mut lam_stream, mut zn_stream) = (ORDER_C, 0f64);
        // the stream by mu + lambda rad s, s the pooled covariance's share along the query, and the window of priced
        // clusters with their sigmas; the order key mu + lambda sigma, the stop key mu + (delta + psi rho) sigma
        let s = self.stream_scale(&pr.q32, &mut p);
        let rad = &self.st.rad;
        // the stream by its widened keys (q.m itself without the code) and its exact keys (`Refined`)
        let upper_key = |ci: usize, lam: f64, qm: &[f64]| CentreView::widened(&up, qm, ci) + lam * rad[ci] * s;
        let heap = opts::get() & opts::HEAP_STREAM != 0;
        let mut stream = Refined::new(heap, &live, |ci| upper_key(ci, lam, &qm));
        st.cyc2[Q_NSTREAM] += live.len() as u64;
        let mut window: Vec<(usize, f64)> = Vec::with_capacity(LOOKAHEAD);
        let stop_key = |w: &[(usize, f64)], delta: f64, rho: f64, qm: &[f64]| w.iter().map(|&(ci, sg)| qm[ci] + (delta + psi * rho) * sg).fold(f64::NEG_INFINITY, f64::max);
        let score = |c: usize| self.centres.centre_score(ix, &pr.q32, c);
        st.cyc[P_ORDER] += tick() - ts;
        let mut sig = 0;
        let mut anchored = !ix.nukey.is_empty();
        // a group new to this query, and the least the index path can cost a cluster beyond its rows
        let new_group = |g: usize| pr.gq[g].get().is_none();
        // a new group's setup is bought as skis are: while it is not set up, the savings the index path would have
        // given its clusters read directly are summed (`lost`), and the cluster whose saving takes the sum to the
        // setup's cost sets it up (at most twice the best purchase)
        let mut lost = vec![0f64; ix.groups.len()];
        let mut rd = KnnReader::new(ix, &pr, vis, kk, plan, st).with_width(psi).gated(m);
        // each window cluster's coefficients on its directions, from its sigma (none: the reader computes them)
        let mut wcoef: Vec<Option<[f32; order::R_MAX]>> = Vec::with_capacity(LOOKAHEAD);
        loop {
            let ts = tick();
            // the running k-th best (the batched direct rows scored first; their time is the reads'), the moments of
            // the clusters read directly among them, the stop, the window filled from the stream, the stop again
            let kth = rd.kth();
            let (n, a, b) = rd.take_z();
            if n > 0.0 {
                (zn, zs, zss) = (zn + n, zs + a, zss + b);
                if zn >= 2.0 {
                    delta = zs / zn;
                    rho = (zss / zn - delta * delta).max(0.0).sqrt();
                    lam = delta + ORDER_C * rho;
                    if zn >= 2.0 * zn_stream && lam != lam_stream {
                        // the stream re-keyed at the new lambda (every cluster left in it)
                        (lam_stream, zn_stream) = (lam, zn);
                        rd.st.cyc2[Q_NSTREAM] += stream.len() as u64;
                        stream.rekey(&qm, |c| upper_key(c, lam, &qm), |c, q| q + lam * rad[c] * s);
                        info.rekeys += 1;
                    }
                }
            }
            if !window.is_empty() && kth > stop_key(&window, delta, rho, &qm) {
                rd.st.cyc[P_ORDER] += tick() - ts;
                break;
            }
            while window.len() < LOOKAHEAD {
                let Some(ci) = stream.pop(&mut qm, score, |c, q| q + lam_stream * rad[c] * s) else { break };
                // a cluster of at most r visible rows (a sigma would cost about as much as reading it) takes no sigma, no
                // window slot and no pricing: it goes straight into the direct batch, in stream order, unless its stop
                // key with the stream's spread is below the k-th best
                if nv_of(ci) <= self.st.r {
                    if kth <= qm[ci] + (delta + psi * rho) * self.st.rad[ci] * s {
                        rd.visit(ci, KnnPath::Direct);
                        info.batched += 1;
                    }
                    continue;
                }
                // its sigma when the direct read it may save costs more than twice the sigma, else the stream's spread:
                // computing it loses at most the sigma (the cluster read all the same), not computing it at most the
                // read less the sigma (the sigma would have left it unread); the smaller worst loss is taken
                let sg = if 2.0 * m.sig_us < m.direct(nv_of(ci), rows_of(ci)) {
                    let tsp = tick();
                    let sg = self.sigma(ix, ci, &pr.q32, qq, &mut p);
                    sig += tick() - tsp;
                    info.spreads += 1;
                    info.sigma_cost += m.sig_us;
                    info.priced.push(ci as u32);
                    info.lam_priced.push(lam_stream);
                    wcoef.push(Some(self.st.coefs(ci, &p[..self.st.r])));
                    sg
                } else {
                    wcoef.push(None);
                    self.st.rad[ci] * s
                };
                window.push((ci, sg));
            }
            if window.is_empty() || kth > stop_key(&window, delta, rho, &qm) {
                rd.st.cyc[P_ORDER] += tick() - ts;
                break;
            }
            // the window's largest order key (the lower cluster first among equal keys)
            let key = |&(ci, sg): &(usize, f64)| Key(qm[ci] + lam * sg, Reverse(ci));
            let i = (0..window.len()).max_by(|&a, &b| key(&window[a]).cmp(&key(&window[b]))).unwrap();
            let (ci, sg) = window.swap_remove(i);
            let coef = wcoef.swap_remove(i);
            info.lam_read.push(lam);
            rd.st.cyc[P_ORDER] += tick() - ts;
            let tch = tick();
            let (nv, rows, g) = (nv_of(ci), rows_of(ci), ix.cl[ci].g);
            let direct = m.direct(nv, rows);
            // the sorted range found here, which the index path's read takes rather than finding it again
            let mut cut = None;
            // the index path, unless it cannot be cheaper: at the rows the sorted range at the running k-th best
            // leaves (every visible row before k items are held), and whether it needs its group set up
            // (the index path's price under constants m: the rows it reads, and whether its sorted range is found)
            let mut ranged = None;
            let (index0, need) = if direct <= m.cut_us + m.kcl_us {
                (f64::INFINITY, false)
            } else if kth > f64::NEG_INFINITY && ix.nukey.is_empty() {
                if !anchored {
                    // the anchor the sorted ranges need, the nearest of the clusters read
                    let among: Vec<usize> = info.read.iter().map(|&c| c as usize).collect();
                    pr.anc_among(ix, Some(&among));
                    anchored = true;
                }
                let x = Cut2::new(ix, &pr, ci, kth);
                let c = range_rows(vis, x.range);
                cut = Some(x);
                ranged = Some((c, true));
                (m.kindex(c, nv, rows), c > 0 && new_group(g))
            } else {
                ranged = Some((nv, false));
                (m.kindex(nv, nv, rows) - m.cut_us, new_group(g))
            };
            let save = direct - index0;
            let mut take = save > 0.0 && (!need || lost[g] + save >= m.grp_us);
            if priced && take && zdirect < Z_DIRECT {
                // under the switch, a cluster today's prices read directly while fewer than Z_DIRECT window clusters
                // have been is still read directly: its rows are the moments' (the group's forgone savings as this
                // reader keeps them)
                let (m0, d0) = (&self.m, self.m.direct(nv, rows));
                let i0 = match ranged {
                    _ if d0 <= m0.cut_us + m0.kcl_us => f64::INFINITY,
                    Some((c, true)) => m0.kindex(c, nv, rows),
                    _ => m0.kindex(nv, nv, rows) - m0.cut_us,
                };
                take = d0 - i0 > 0.0 && (!need || lost[g] + d0 - i0 >= m0.grp_us);
            }
            if need && save > 0.0 && !take {
                lost[g] += save;
            }
            let index = index0 + if need { m.grp_us } else { 0.0 };
            info.read.push(ci as u32);
            let path = if take {
                info.index += 1;
                info.index_cost += index;
                if !anchored {
                    let among: Vec<usize> = info.read.iter().map(|&c| c as usize).collect();
                    pr.anc_among(ix, Some(&among));
                    anchored = true;
                }
                // a new group is set up by the read itself, when its first cluster is read
                info.groups += new_group(g) as usize;
                KnnPath::Index
            } else {
                info.direct += 1;
                info.direct_cost += direct;
                KnnPath::Direct
            };
            rd.st.cyc[P_CHOICE] += tick() - tch;
            // a cluster of the window read directly gives its rows' moments once they are scored
            if path == KnnPath::Direct {
                zdirect += 1;
                rd.visit_z(ci, qm[ci], sg);
            } else {
                rd.coef = coef;
                rd.cut = cut;
                rd.visit(ci, path);
            }
        }
        (info.delta, info.rho) = (delta, rho);
        (info.gated, info.rand) = (rd.gated_cl, rd.rand_cl);
        rd.st.cyc[P_SPREAD] += sig;
        rd.st.cyc[P_ORDER] -= sig.min(rd.st.cyc[P_ORDER]);
        rd.st.cyc[C_SPREADS] += (info.spreads * self.st.r) as u64;
        rd.st.cyc[C_DIRECT] += info.direct as u64;
        rd.st.cyc[C_INDEX] += info.index as u64;
        rd.st.cyc[C_GROUPS] += info.groups as u64;
        rd.st.cyc[C_VISITED] += info.read.len() as u64;
        rd.st.cyc2[Q_STREAM] += stream.cyc();
        if up.is_some() {
            rd.st.cyc2[Q_NCENTRES] += stream.scored as u64;
            rd.st.cyc2[Q_CEXACT] += stream.cyc;
            info.scored = stream.scored;
        }
        info.path = "probe";
        info.cost = info.direct_cost + info.index_cost + info.sigma_cost;
        let (ents, st) = rd.finish();
        (out(ents.into_iter().map(|(v, e)| (pr.from_w(v), e)).collect(), st), info)
    }

    /// The one-price stop's decision before any row is read (the one plan, for queries and the calibration alike), for
    /// the scaled query `pr` (`Prep2::unit`) with centre scores `qm`, at expected rows `kappa` k above tau-hat (`op` its
    /// other settings): the clusters priced first, the `op.m` of largest mu + 4 rad s (s the stream's scale,
    /// `stream_scale`; rad s is a cluster's spread were it shaped as the clusters are on average), grown in decreasing
    /// mu + 4 rad s while their rows number less than 2 kappa k (else a large k, or a sparse visible set, leaves tau-hat
    /// without a root: rows of LAION image at k = 1,000, every query; `impl/filt2-onestop`), each with its sigma and
    /// coefficients; tau-hat over them (`oneprice::tau_newton` from the k-th best mu + 4 sigma among them, to
    /// convergence); and rho, the geometric mean of sigma / (rad s) over them, which scales the cheap spread of the
    /// clusters not priced. Under a visible set `vis` a cluster's n_c is its visible rows, and clusters holding none
    /// are left out. Returns (priced clusters (cluster, sigma, coefficients), tau, its steps, rho, s, the solve's
    /// cycles), and adds to `cyc` the cycles (`tick`) of the selection over every cluster and of the sigmas.
    #[allow(clippy::too_many_arguments)]
    #[allow(clippy::type_complexity)]
    pub(crate) fn oneprice_plan(&self, ix: &Index2, pr: &Prep2, cv: &mut CentreView, kk: usize, kappa: f64, op: &super::oneprice::OnePrice, p: &mut [f32],
                     cyc: &mut [u64; 2], vis: Option<&Vis2>) -> (Vec<(usize, f64, [f32; order::R_MAX])>, f64, usize, f64, f64, u64) {
        let k = ix.k();
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        let s = self.stream_scale(&pr.q32, p);
        let rad = &self.st.rad;
        let nv_of = |c: usize| vis.map_or(ix.cl[c].r1 - ix.cl[c].r0, |v| v.cl_cnt[c] as usize);
        let ts = tick();
        let mut idx: Vec<usize> = (0..k).filter(|&c| nv_of(c) > 0).collect();
        let mm = op.m.min(idx.len());
        let need = 2.0 * kappa * kk as f64;
        // the clusters in the order of mu + 4 rad s (the stream over the widened keys, `Refined`: with the centres'
        // own code each cluster scored exactly as it reaches the front), the first mm and then on while their rows
        // are fewer than 2 kappa k
        let mut rs = Refined::new(false, &idx, |c| CentreView::widened(&cv.up, &cv.qm, c) + 4.0 * rad[c] * s);
        let mut take = Vec::with_capacity(mm);
        let mut have = 0f64;
        while take.len() < mm || have < need {
            let Some(c) = rs.pop(&mut cv.qm, |c| self.centres.centre_score(ix, &pr.q32, c), |c, q| q + 4.0 * rad[c] * s) else { break };
            have += nv_of(c) as f64;
            take.push(c);
        }
        (cv.scored, cv.cyc) = (cv.scored + rs.scored, cv.cyc + rs.cyc);
        idx = take;
        idx.sort_unstable();
        let qm = &cv.qm;
        cyc[0] += tick() - ts;
        let ts = tick();
        let mut pri = Vec::with_capacity(mm);
        let mut lr = (0f64, 0usize);
        for &c in &idx {
            let sg = self.sigma(ix, c, &pr.q32, qq, p);
            if sg > 0.0 && rad[c] * s > 0.0 {
                lr = (lr.0 + (sg / (rad[c] * s)).ln(), lr.1 + 1);
            }
            pri.push((c, sg, self.st.coefs(c, &p[..self.st.r])));
        }
        let rho = if lr.1 > 0 { (lr.0 / lr.1 as f64).exp() } else { 1.0 };
        cyc[1] += tick() - ts;
        let tt = tick();
        // the sum over the priced clusters of positive sigma (a cluster of zero spread holds rows all at mu: a step,
        // not a normal tail; it is read when mu >= tau, as zeta = -inf or +inf says)
        let (mut mu, mut sg, mut n) = (Vec::with_capacity(mm), Vec::with_capacity(mm), Vec::with_capacity(mm));
        for &(c, g, _) in &pri {
            if g > 0.0 {
                mu.push(qm[c]);
                sg.push(g);
                n.push(nv_of(c) as f64);
            }
        }
        let (tau, steps) = if mu.is_empty() {
            (f64::NEG_INFINITY, 0)
        } else {
            let mut u: Vec<f64> = mu.iter().zip(&sg).map(|(&m, &g)| m + 4.0 * g).collect();
            let j = kk.min(u.len()) - 1;
            let t0 = *u.select_nth_unstable_by(j, |a, b| b.total_cmp(a)).1;
            super::oneprice::tau_newton(&mu, &sg, &n, kappa * kk as f64, t0, 60)
        };
        (pri, tau, steps, rho, s, tick() - tt)
    }

    /// Approximate k-NN by the one-price stop (handover item 4) at gamma with the settings `op` (`knn` routes here at
    /// the calibration's gamma and settings for the query's k or effective k, `Calibration::op_at`; the calibration's
    /// refinement runs it too): every cluster is decided before any row is read. The clusters of largest mu + 4 rad s
    /// are priced (sigma) and give tau-hat (`oneprice_plan`: `op.m` of them, grown to 2 kappa k rows, kappa
    /// `op.kappa`); every other cluster with mu + gamma f rho rad s >= tau (f = `op.f`: a margin on the cheap spread)
    /// is priced too; the read set is every priced cluster with zeta = (tau - mu) / sigma <= gamma, read in increasing
    /// zeta, all of it (no stop once reading starts). Should its rows be fewer than k, the clusters of largest
    /// mu + 4 rad s are added until they are not, so k items are returned whenever k are visible. Each cluster is read
    /// directly or on the index path as today's reader chooses (the measured constants; `priced`:
    /// `opts::MEASURE_PRICED`'s), the index path's level widths and randomised levels at `op.width(gamma)`. `gamma` is
    /// any finite number; larger reads more. Under a visible set `vis` (n_c in tau-hat a cluster's visible rows, clusters holding none
    /// never priced or read, the top-up counting visible rows) its first cluster is read directly and its visible
    /// rows' mean z (`info.delta`) taken; below `oneprice::GUARD_DELTA` over at least `GUARD_ROWS` rows it stops
    /// there, returning no items, path "skewed" and the flag (the third value) true: `knn` then hands the query to
    /// today's stop.
    #[allow(clippy::too_many_arguments)]
    pub fn knn_oneprice(&self, ix: &Index2, q: &[f32], kk: usize, gamma: f64, plan: Plan, priced: bool, op: &super::oneprice::OnePrice,
                        vis: Option<&Vis2>) -> (KnnOut2, AdaptiveInfo, bool) {
        assert!(kk > 0, "approximate k-NN needs k of at least 1");
        assert!(gamma.is_finite(), "the one-price dial gamma is a finite number, not {gamma}");
        let tm = Timer::new();
        let t0 = tick();
        let (k, nl, m, op) = (ix.k(), ix.meta.nl(), if priced { &self.mp } else { &self.m }, *op);
        let rows_of = |ci: usize| ix.cl[ci].r1 - ix.cl[ci].r0;
        let nv_of = |ci: usize| vis.map_or(rows_of(ci), |v| v.cl_cnt[ci] as usize);
        let mut info = AdaptiveInfo::default();
        let out = |ents: Vec<(f64, u32)>, mut st: Stats| {
            st.cyc[P_QUERY] += tick() - t0;
            KnnOut2 { ents, st, t_seed: 0.0, t_sweep: tm.ms(), t_sel: 0.0, npow: ix.meta.npow }
        };
        let nall: usize = (0..k).map(nv_of).sum();
        if nall == 0 {
            info.path = "empty";
            return (out(Vec::new(), Stats::new(nl)), info, false);
        }
        let pr = prep2(ix, q);
        let mut st = Stats::new(nl);
        if nall <= kk {
            info.path = "scan";
            st.full_reads += nall as u64;
            st.touched += nall as u64;
            return (out(scan_knn(ix, &pr.q16, &pr.q32, pr.qn, kk, vis), st), info, false);
        }
        let mut pr = pr.unit();
        let wpsi = op.width(gamma);
        pr.dial = self.dial(wpsi);
        // the centres (`centres_for`): with the code, a cluster is scored exactly when the selection reaches it or its
        // widened estimate could pass the screen
        let mut cv = self.centres_for(ix, &pr, &mut st);
        let ts = tick();
        let mut p = vec![0f32; self.st.r];
        // the K-bound work (the selection, the screen's comparisons) and the sigmas, timed apart (`Q_STREAM`, `Q_SIGMA`)
        let mut pc = [0u64; 2];
        let (mut pri, tau, steps, rho, s, tau_cyc) = self.oneprice_plan(ix, &pr, &mut cv, kk, op.kappa, &op, &mut p, &mut pc, vis);
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        // the screen: every cluster not priced whose cheap spread, scaled and with the margin, could put it in the cut
        let tsc = tick();
        let mut sgc = 0;
        let mut is_pri = vec![false; k];
        pri.iter().for_each(|x| is_pri[x.0] = true);
        let gf = gamma * op.f * rho * s;
        // the clusters the screen may admit (with the code, at their widened estimates), scored together
        let pass: Vec<usize> = (0..k).filter(|&c| !is_pri[c] && nv_of(c) > 0 && cv.upper(c) + gf * self.st.rad[c] >= tau).collect();
        cv.score_all(self, ix, &pr.q32, &pass);
        for c in pass {
            if cv.qm[c] + gf * self.st.rad[c] >= tau {
                let t1 = tick();
                let sg = self.sigma(ix, c, &pr.q32, qq, &mut p);
                pri.push((c, sg, self.st.coefs(c, &p[..self.st.r])));
                is_pri[c] = true;
                sgc += tick() - t1;
            }
        }
        st.cyc2[Q_STREAM] += pc[0] + (tick() - tsc - sgc);
        st.cyc2[Q_SIGMA] += pc[1] + sgc;
        st.cyc2[Q_NSTREAM] += 2 * k as u64;
        info.spreads = pri.len();
        info.sigma_cost = pri.len() as f64 * m.sig_us;
        // the cut, in increasing zeta (the lower cluster first among equal values)
        let qm = &cv.qm;
        let zeta = |c: usize, sg: f64| if sg > 0.0 { (tau - qm[c]) / sg } else if qm[c] >= tau { f64::NEG_INFINITY } else { f64::INFINITY };
        let mut cut: Vec<(f64, usize, Option<[f32; order::R_MAX]>)> = pri.iter().filter(|&&(c, sg, _)| zeta(c, sg) <= gamma).map(|&(c, sg, a)| (zeta(c, sg), c, Some(a))).collect();
        cut.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        info.cut = cut.len();
        // at least k rows
        let mut have: usize = cut.iter().map(|x| nv_of(x.1)).sum();
        if have < kk {
            let mut inc = vec![false; k];
            cut.iter().for_each(|x| inc[x.1] = true);
            let mut rest: Vec<usize> = (0..k).filter(|&c| !inc[c] && nv_of(c) > 0).collect();
            // (with the code, every such cluster scored, together: a rare path, a query whose cut holds fewer than k
            // rows)
            cv.score_all(self, ix, &pr.q32, &rest);
            let qm = &cv.qm;
            rest.sort_by(|&a, &b| (qm[b] + 4.0 * self.st.rad[b] * s).total_cmp(&(qm[a] + 4.0 * self.st.rad[a] * s)).then(a.cmp(&b)));
            for c in rest {
                if have >= kk {
                    break;
                }
                have += nv_of(c);
                cut.push((f64::INFINITY, c, None));
            }
        }
        st.cyc[P_ORDER] += tick() - ts;
        cv.book(&mut st);
        info.scored = cv.scored;
        let qm = cv.qm;
        let mut anchored = !ix.nukey.is_empty();
        let new_group = |g: usize| pr.gq[g].get().is_none();
        let mut lost = vec![0f64; ix.groups.len()];
        let mut rd = KnnReader::new(ix, &pr, vis, kk, plan, st).with_width(wpsi).gated(m);
        for (i, &(_, ci, coef)) in cut.iter().enumerate() {
            let tch = tick();
            let (nv, rows, g) = (nv_of(ci), rows_of(ci), ix.cl[ci].g);
            let direct = m.direct(nv, rows);
            // under a visible set, the guard (`oneprice::GUARD_ROWS`, `GUARD_DELTA`): the first cluster read directly, its
            // visible rows' mean z; far below 0, the visible rows sit low in their clusters and the query is handed back
            // (`knn` then runs today's stop)
            if vis.is_some() && i == 0 {
                let sg = pri.iter().find(|x| x.0 == ci).map_or(0.0, |x| x.1);
                info.read.push(ci as u32);
                info.direct += 1;
                info.direct_cost += direct;
                rd.st.cyc[P_CHOICE] += tick() - tch;
                rd.visit_z(ci, qm[ci], sg);
                rd.kth();
                let (zn, zs, _) = rd.take_z();
                info.delta = if zn > 0.0 { zs / zn } else { 0.0 };
                if zn >= super::oneprice::GUARD_ROWS && info.delta < super::oneprice::GUARD_DELTA {
                    info.path = "skewed";
                    let (_, st) = rd.finish();
                    return (out(Vec::new(), st), info, true);
                }
                continue;
            }
            let kth = rd.kth();
            let mut xcut = None;
            // the index path's price as `knn_with` finds it
            let (index0, need) = if direct <= m.cut_us + m.kcl_us {
                (f64::INFINITY, false)
            } else if kth > f64::NEG_INFINITY && ix.nukey.is_empty() {
                if !anchored {
                    let among: Vec<usize> = info.read.iter().map(|&c| c as usize).collect();
                    pr.anc_among(ix, Some(&among));
                    anchored = true;
                }
                let x = Cut2::new(ix, &pr, ci, kth);
                let c = range_rows(vis, x.range);
                xcut = Some(x);
                (m.kindex(c, nv, rows), c > 0 && new_group(g))
            } else {
                (m.kindex(nv, nv, rows) - m.cut_us, new_group(g))
            };
            let save = direct - index0;
            let take = save > 0.0 && (!need || lost[g] + save >= m.grp_us);
            if need && save > 0.0 && !take {
                lost[g] += save;
            }
            let index = index0 + if need { m.grp_us } else { 0.0 };
            info.read.push(ci as u32);
            if take {
                info.index += 1;
                info.index_cost += index;
                if !anchored {
                    let among: Vec<usize> = info.read.iter().map(|&c| c as usize).collect();
                    pr.anc_among(ix, Some(&among));
                    anchored = true;
                }
                info.groups += new_group(g) as usize;
                rd.st.cyc[P_CHOICE] += tick() - tch;
                rd.coef = coef;
                rd.cut = xcut;
                rd.visit(ci, KnnPath::Index);
            } else {
                info.direct += 1;
                info.direct_cost += direct;
                rd.st.cyc[P_CHOICE] += tick() - tch;
                rd.visit(ci, KnnPath::Direct);
            }
        }
        (info.gated, info.rand) = (rd.gated_cl, rd.rand_cl);
        rd.st.cyc[C_SPREADS] += (info.spreads * self.st.r) as u64;
        rd.st.cyc[C_DIRECT] += info.direct as u64;
        rd.st.cyc[C_INDEX] += info.index as u64;
        rd.st.cyc[C_GROUPS] += info.groups as u64;
        rd.st.cyc[C_VISITED] += info.read.len() as u64;
        info.path = "oneprice";
        info.rho = rho;
        (info.tau, info.tau_steps, info.tau_cyc) = (pr.from_w(tau), steps, tau_cyc);
        info.cost = info.direct_cost + info.index_cost + info.sigma_cost;
        let (ents, st) = rd.finish();
        info.query_cyc = tick() - t0;
        (out(ents.into_iter().map(|(v, e)| (pr.from_w(v), e)).collect(), st), info, false)
    }

    /// The calibration's own k `kk` (`calibrate`): for each rule of kappa in `oneprice::KAPPAS`, m in `MS` and f in
    /// `FS` (with `self.op`'s width line), per example query the least gamma at which the reader's rule reads each
    /// cluster and at which it computes its sigma (`cal_rows`, from the shared centre scores and sigmas `pre` and the
    /// true neighbours' clusters `cls`); per target recall, for each rule the least gamma whose idealised mean recall
    /// reaches it, and one rule for all targets; then, with `refine`, each target's gamma raised until the reader
    /// delivers it (`refine_gamma`), kept rising with the target. Returns the calibration (targets, rules, the widths
    /// at the refined gammas) and each target's idealised gamma.
    #[allow(clippy::too_many_arguments)]
    #[allow(clippy::type_complexity)]
    fn calibrate_own(&self, ix: &Index2, qs: &[Vec<f32>], pre: &[(Prep2, Vec<f64>, Vec<f64>)], cls: &[Vec<usize>], all: &[Vec<u32>], cost: &[f64],
                     kk: usize, targets: &[f64], source: &str, refine: bool, exclude: Option<&[u32]>, pool: Option<&rayon::ThreadPool>)
                     -> Result<(super::oneprice::Calibration, Vec<f64>), String> {
        use super::oneprice::{cost_at, gamma_for, CalQuery, Calibration, OnePrice, FS, KAPPAS, MS};
        let k = ix.k();
        let rules: Vec<OnePrice> = KAPPAS.iter().flat_map(|&kappa| MS.iter().flat_map(move |&m| FS.iter().map(move |&f| (kappa, m, f))))
            .map(|(kappa, m, f)| OnePrice { kappa, m, f, ..self.op }).collect();
        let mut per: Vec<Vec<CalQuery>> = vec![Vec::new(); rules.len()];
        let all_ids: Vec<Vec<u32>> = all.iter().map(|r| r[..kk].to_vec()).collect();
        let mut p = vec![0f32; self.st.r];
        for ((pr, qm, sig), c) in pre.iter().zip(cls) {
            let mut found = vec![0f64; k];
            c[..kk].iter().for_each(|&c| found[c] += 1.0);
            for (j, cq) in self.cal_rows(ix, pr, qm, sig, &found, kk, &rules, cost, &mut p).into_iter().enumerate() {
                per[j].push(cq);
            }
        }
        let mut cal = Calibration { source: source.into(), queries: qs.len(), k: kk, op: Some(self.op), ..Default::default() };
        let mut targets: Vec<f64> = targets.to_vec();
        targets.sort_by(f64::total_cmp);
        // one rule for every target (so that gamma rises with the recall it gives and is one dial): the rule of least
        // modelled cost (clusters read, rows, sigmas) at each target's idealised gamma, summed over the targets each
        // relative to the least cost any rule has there. (Rules chosen target by target mixed kappas on glove, 1 / 4 /
        // 16, whose gammas then fell as the target rose.)
        let mut at: Vec<Vec<Option<(f64, f64, f64, f64)>>> = Vec::with_capacity(rules.len());
        for j in 0..rules.len() {
            at.push(targets.iter().map(|&r| gamma_for(&per[j], kk, r).map(|(g, rows)| {
                let (sig, us) = cost_at(&per[j], g, self.m.sig_us);
                (us, rows, sig, g)
            })).collect());
        }
        let least: Vec<f64> = (0..targets.len()).map(|t| at.iter().filter_map(|a| a[t].map(|x| x.0)).fold(f64::INFINITY, f64::min)).collect();
        if let Some(t) = least.iter().position(|x| !x.is_finite()) {
            return Err(format!("no gamma reaches mean recall {} on these queries", targets[t]));
        }
        let score = |j: usize| at[j].iter().zip(&least).map(|(x, l)| x.unwrap().0 / l.max(1e-12)).sum::<f64>();
        let j = (0..rules.len()).filter(|&j| at[j].iter().all(|x| x.is_some()))
            .min_by(|&a, &b| score(a).total_cmp(&score(b)))
            .ok_or("no single rule reaches every target on these queries")?;
        let chosen: Vec<(f64, (f64, f64, f64, f64, OnePrice))> = targets.iter().zip(&at[j]).map(|(&r, x)| {
            let (us, rows, sig, g) = x.unwrap();
            (r, (us, rows, sig, g, rules[j]))
        }).collect();
        // the level width: the base settings' line (`OnePrice::width`), the refinement raising gamma until the reader
        // delivers at it
        let width = self.op;
        cal.op = Some(width);
        let mut ideal = Vec::new();
        for (r, (us, rows, sig, g, op)) in chosen {
            let op = OnePrice { width_psi: width.width_psi, width_slope: width.width_slope, width_offset: width.width_offset, ..op };
            ideal.push(g);
            let g = if !refine { g } else {
                self.refine_gamma(ix, qs, &all_ids, exclude, kk, r, g, &op, pool).unwrap_or_else(|ceil| {
                    cal.unreached.push((kk, r));
                    ceil
                })
            };
            // kept rising with the target, as at every other k (the dial's place among the targets is one at every k)
            let g = cal.targets.last().map_or(g, |t: &(f64, f64, f64, f64)| t.1.max(g));
            cal.targets.push((r, g, op.kappa, rows));
            cal.rules.push((op.m, op.f, sig, us));
        }
        cal.refined = refine;
        // the own k's widths: the width line at each refined gamma
        cal.psi_today = cal.targets.iter().map(|t| width.width(t.1)).collect();
        Ok((cal, ideal))
    }

    /// The calibration's modelled cost of reading each cluster: the index path's fixed cost and a per-row cost halfway
    /// between the direct read's and the index path's (the reader's level work and stored-vector reads sit between
    /// them: timed on LAION 1M at about 0.03 us a row touched, against 0.073 and 0.004 for the two).
    fn cal_cost(&self, ix: &Index2) -> Vec<f64> {
        (0..ix.k()).map(|c| {
            let n = ix.cl[c].r1 - ix.cl[c].r0;
            let row = 0.5 * (Measured::row_at_share(&self.m.row_us, n, n) + Measured::row_at_share(&self.m.kcut_row_us, n, n));
            self.m.kcl_us + row * n as f64
        }).collect()
    }

    /// One calibration query's part under each rule of `rules` at k = `kk` (`oneprice::CalQuery`): per cluster the least
    /// gamma at which the rule reads it and at which it prices it, its rows, its cost (`cost`) and the query's true
    /// neighbours it holds (`found`), for the scaled query `pr` with centre scores `qm` and every cluster's sigma `sig`;
    /// the clusters priced first grown as the reader grows them (`oneprice_plan`). Gammas above 12 are not stored (no target needs
    /// them; it bounds the calibration's memory).
    #[allow(clippy::too_many_arguments)]
    fn cal_rows(&self, ix: &Index2, pr: &Prep2, qm: &[f64], sig: &[f64], found: &[f64], kk: usize, rules: &[super::oneprice::OnePrice], cost: &[f64],
                p: &mut [f32]) -> Vec<super::oneprice::CalQuery> {
        const GCAP: f64 = 12.0;
        let k = ix.k();
        let mut plans: Vec<((f64, usize), (Vec<bool>, f64, f64, f64))> = Vec::new();
        let mut out = Vec::with_capacity(rules.len());
        // the replay's centres: today's scores of every centre (a calibration's training, not a query)
        let mut cv = CentreView { qm: qm.to_vec(), up: None, scored: 0, cyc: 0 };
        for op in rules {
            // the plan depends on kappa and m only; f only moves the screen
            let key = (op.kappa, op.m);
            if !plans.iter().any(|x| x.0 == key) {
                let (pri, tau, _, rho, s, _) = self.oneprice_plan(ix, pr, &mut cv, kk, op.kappa, op, p, &mut [0; 2], None);
                let mut is_pri = vec![false; k];
                pri.iter().for_each(|x| is_pri[x.0] = true);
                plans.push((key, (is_pri, tau, rho, s)));
            }
            let (is_pri, tau, rho, s) = &plans.iter().find(|x| x.0 == key).unwrap().1;
            let (tau, rho, s) = (*tau, *rho, *s);
            let mut cq = super::oneprice::CalQuery::default();
            for c in 0..k {
                let rows = (ix.cl[c].r1 - ix.cl[c].r0) as f64;
                if rows == 0.0 {
                    continue;
                }
                let z = if sig[c] > 0.0 { (tau - qm[c]) / sig[c] } else if qm[c] >= tau { f64::NEG_INFINITY } else { f64::INFINITY };
                // not priced first: priced by the screen once gamma f rho rad s >= tau - mu
                let zs = if is_pri[c] { f64::NEG_INFINITY } else {
                    let d = op.f * rho * s * self.st.rad[c];
                    if d > 0.0 { (tau - qm[c]) / d } else if qm[c] >= tau { f64::NEG_INFINITY } else { f64::INFINITY }
                };
                let g = z.max(zs);
                if zs <= GCAP {
                    cq.gamma_c.push(if g <= GCAP { g } else { f64::INFINITY });
                    cq.rows.push(rows);
                    cq.found.push(found[c]);
                    cq.gamma_s.push(zs);
                    cq.cost.push(cost[c]);
                }
            }
            out.push(cq);
        }
        out
    }

    /// The one-price stop's calibration across k (`oneprice::Calibration`), from example queries `qs` (each of the
    /// index's dimension; queries of the kind that will be served) with their true nearest entity ids `truth` (at least
    /// the largest k each, the first that many being the true nearest in any order; None: found here by the exact
    /// query, `knn2`). Either way they are put in true score order (`cal_truth`), so that every k reads its true k
    /// nearest off the front. Each query's centre scores and sigmas are computed once, every cluster's (a calibration
    /// may spend what a query may not), and shared by every k.
    ///
    /// At the own k `kk` (`calibrate_own`): for each rule of kappa in `oneprice::KAPPAS`, m in `MS` and f in `FS`, the
    /// least gamma at which the reader's rule reads each cluster; per target recall the least gamma whose idealised mean
    /// recall (true neighbours in the clusters read) reaches it; one rule for all targets, of least modelled cost summed
    /// over them (each target's cost relative to the least there: a cluster read at the index path's fixed cost plus
    /// its rows at a per-row cost halfway between the direct read's and the index path's, plus the sigmas at the
    /// measured `sig_us`). The level width is the base settings' line (`self.op`, `OnePrice::width`).
    ///
    /// At every other k of `ks` (`oneprice::CURVE_KS` by default) and at the knee of the kappa scaling (kappa `kk`,
    /// when inside the range): the same rule, its kappa scaled down past the own k (`Calibration::kappa_at`); per
    /// target, the least idealised gamma, and the width line at that gamma.
    ///
    /// The idealised recall ignores what the levels lose inside a cluster, so with `refine` each target's gamma is
    /// raised until the reader itself (`knn_oneprice`, today's prices) delivers the target on the example queries
    /// (`refine_gamma`): at the own k on all of them, at the largest k on the first `TOP_QUERIES`. Every other k carries
    /// the refinement (refined - idealised gamma): below the own k the own k's, above it interpolated in ln k between
    /// the own k's and the largest k's. At every k the gammas are kept rising with the target, so that a dial's place
    /// among the targets is one at every k. A target the refinement does not reach within 3 of its idealised gamma is
    /// stored at that ceiling and recorded (`Calibration::unreached`, with a `warning`); such a calibration never turns
    /// the stop on (`Calibration::usable`).
    ///
    /// `ks` must hold a k besides `kk`: a calibration of one k is never used. `source` names the queries; the
    /// calibration records how many there were, and turns the stop on only from `oneprice::MIN_QUERIES`
    /// (`Calibration::usable`). `exclude`: per query an entity not to count among the reader's answers (a corpus row
    /// used as a query is its own nearest; its truth leaves it out, and so does the refinement, from k + 1 answers).
    /// `threads`: the reader passes' threads, on one pool for the whole calibration.
    #[allow(clippy::too_many_arguments)]
    pub fn calibrate(&self, ix: &Index2, qs: &[Vec<f32>], truth: Option<&[Vec<u32>]>, kk: usize, ks: &[usize], targets: &[f64], source: &str,
                     refine: bool, exclude: Option<&[u32]>, threads: usize) -> Result<super::oneprice::Calibration, String> {
        use super::oneprice::{gamma_for, KPoint, OnePrice};
        if qs.is_empty() {
            return Err("a calibration needs training queries".into());
        }
        if let Some((i, q)) = qs.iter().enumerate().find(|(_, q)| q.len() != ix.n()) {
            return Err(format!("training query {i} has {} values, the index {}", q.len(), ix.n()));
        }
        let mut ks: Vec<usize> = ks.iter().copied().chain([kk]).collect();
        ks.sort_unstable();
        ks.dedup();
        if ks[0] == 0 {
            return Err("every k of a calibration across k is at least 1".into());
        }
        if ks.len() < 2 {
            return Err("ks needs at least one k besides k: the stop runs only by a calibration across k".into());
        }
        let kmax = *ks.last().unwrap();
        let k = ix.k();
        // the reader passes' threads, one pool for the calibration
        let pool = if threads > 1 { rayon::ThreadPoolBuilder::new().num_threads(threads).build().ok() } else { None };
        let pool = pool.as_ref();
        // the truth's and exclude's shapes before the sigmas' work
        Self::cal_shapes(qs.len(), truth, kmax, exclude)?;
        let mut p = vec![0f32; self.st.r];
        // every query's centre scores and sigmas, computed once and shared by every k
        let pre: Vec<(Prep2, Vec<f64>, Vec<f64>)> = qs.iter().map(|q| {
            let pr = prep2(ix, q).unit();
            let qm = self.centres.centre_scores(ix, &pr.q32);
            let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
            let sig = (0..k).map(|c| self.sigma(ix, c, &pr.q32, qq, &mut p)).collect();
            (pr, qm, sig)
        }).collect();
        let all = Self::cal_truth(ix, qs, pre.iter().map(|x| &x.0), truth, kmax, exclude, Plan::default())?;
        let cl_of_row = |r: usize| ix.cl.partition_point(|c| c.r1 <= r);
        let rows_of: Vec<Vec<usize>> = all.iter().map(|ids| ids.iter().map(|&e| cl_of_row(ix.row_of_ent(e))).collect()).collect();
        // a cluster read at the index path's fixed cost and a per-row cost halfway between the direct read's and the
        // index path's
        let cost = self.cal_cost(ix);
        let (mut cal, own_ideal) = self.calibrate_own(ix, qs, &pre, &rows_of, &all, &cost, kk, targets, source, refine, exclude, pool)?;
        let base = cal.op.unwrap_or(self.op);
        let (_, _, kappa, _) = cal.targets[0];
        // the knee of kappa_at (kappa k where kappa reaches 1) is stored too when inside the range: gamma bends there,
        // and the curve read between 100 and 300 without it missed k = 200 by up to 0.019 on LAION (kappa 16)
        let knee = (kappa * kk as f64).round() as usize;
        if knee > ks[0] && knee < kmax && !ks.contains(&knee) {
            ks.push(knee);
            ks.sort_unstable();
        }
        let (m, f, _, _) = cal.rules[0];
        let rule = OnePrice { kappa, m, f, ..base };
        let rtargets: Vec<f64> = cal.targets.iter().map(|t| t.0).collect();
        let mut curve = vec![KPoint { k: kk, gammas: cal.targets.iter().map(|t| t.1).collect(), psi_today: cal.psi_today.clone() }];
        // the refinement carried to the other k: the own k's per target (refined - idealised gamma), above the own k
        // interpolated in ln k towards the largest k's (refined there first)
        let own_off: Vec<f64> = cal.targets.iter().zip(&own_ideal).map(|(t, i)| t.1 - i).collect();
        let top = (refine && kmax > kk).then_some(kmax);
        let mut top_off: Option<Vec<f64>> = None;
        let carried = |top_off: &Option<Vec<f64>>, kq: usize, ti: usize| -> f64 {
            let v = match top_off {
                Some(t) if kq > kk => own_off[ti] + (kq as f64 / kk as f64).ln() / (kmax as f64 / kk as f64).ln() * (t[ti] - own_off[ti]),
                _ => own_off[ti],
            };
            v.max(0.0)
        };
        let mut order: Vec<usize> = ks.iter().copied().filter(|&x| x != kk && Some(x) != top).collect();
        order.splice(0..0, top);
        for kq in order {
            // the own rule with kappa scaled past the own k (`Calibration::kappa_at`)
            let rule = OnePrice { kappa: cal.kappa_at(kq as f64), ..rule };
            let ids: Vec<Vec<u32>> = all.iter().map(|r| r[..kq].to_vec()).collect();
            // the largest k refined on the first `TOP_QUERIES` example queries
            let ns = TOP_QUERIES.min(qs.len());
            let (qs_s, ids_s, ex_s) = (&qs[..ns], &ids[..ns], exclude.map(|e| &e[..ns]));
            let per: Vec<super::oneprice::CalQuery> = pre.iter().zip(&rows_of).map(|((pr, qm, sig), cls)| {
                let mut found = vec![0f64; k];
                cls[..kq].iter().for_each(|&c| found[c] += 1.0);
                self.cal_rows(ix, pr, qm, sig, &found, kq, std::slice::from_ref(&rule), &cost, &mut p).pop().unwrap()
            }).collect();
            let (mut gammas, mut psis, mut koff) = (Vec::new(), Vec::new(), Vec::new());
            let mut psi0 = 0.0;
            for (ti, &r) in rtargets.iter().enumerate() {
                let g = gamma_for(&per, kq, r).ok_or_else(|| format!("no gamma reaches mean recall {r} at k {kq} on these queries"))?.0;
                // the own k's width line at this k's gamma (with the refinement carried to it)
                let psi = base.width(g + carried(&top_off, kq, ti)).max(psi0);
                psi0 = psi;
                let op = OnePrice { width_psi: psi, width_slope: 0.0, width_offset: 0.0, ..rule };
                let gi = g;
                let g = if !refine {
                    g
                } else if Some(kq) == top {
                    self.refine_gamma(ix, qs_s, ids_s, ex_s, kq, r, g, &op, pool).unwrap_or_else(|ceil| {
                        cal.unreached.push((kq, r));
                        ceil
                    })
                } else {
                    g + carried(&top_off, kq, ti)
                };
                koff.push(g - gi);
                // kept rising with the target, so that the dial's place among the targets is one at every k
                gammas.push(gammas.last().map_or(g, |&x: &f64| x.max(g)));
                psis.push(psi);
            }
            if Some(kq) == top {
                top_off = Some(koff);
            }
            curve.push(KPoint { k: kq, gammas, psi_today: psis });
        }
        curve.sort_by_key(|p| p.k);
        cal.curve = curve;
        if !cal.unreached.is_empty() {
            let at: Vec<String> = cal.unreached.iter().map(|(k, r)| format!("recall {r} at k {k}")).collect();
            cal.warning = Some(format!("the refinement did not reach {} within {} of the idealised gamma; the truth or the \
                                        queries are likely wrong, and the stop stays off by this calibration", at.join(", "), REFINE_STEP * REFINE_STEPS as f64));
        }
        Ok(cal)
    }

    /// The shapes `calibrate` takes, checked before any work: a truth row a query of at least `kmax` ids, and an
    /// `exclude` entity a query.
    fn cal_shapes(nq: usize, truth: Option<&[Vec<u32>]>, kmax: usize, exclude: Option<&[u32]>) -> Result<(), String> {
        if let Some(t) = truth {
            if t.len() != nq || t.iter().any(|r| r.len() < kmax) {
                return Err(format!("a calibration across k needs a truth row of at least {kmax} true neighbours a query"));
            }
        }
        if exclude.is_some_and(|e| e.len() != nq) {
            return Err("exclude needs one entity a query".into());
        }
        Ok(())
    }

    /// Each calibration query's true `kmax` nearest in true score order (`order_by_score`), so that the first k of
    /// them are its true k nearest at every k of the curve, each query's `exclude` entity left out: from `truth` (each
    /// row's first `kmax` once the excluded entity is left out: the true `kmax` nearest in any order) or, with None,
    /// from exact k-NN at `kmax` (`kmax` + 1 with an excluded entity, then ordered and cut to `kmax`, so that an
    /// excluded entity absent from the answer costs no true neighbour) under `plan`. `prs`: each query's scaled form
    /// (`Prep2::unit`, as `calibrate` holds it). Ordering costs one stored vector read and scored an id, `kmax` (+ 1)
    /// a query; exact k-NN's answer is not in score order (`order_by_score`), and a caller's truth need not be.
    pub(crate) fn cal_truth<'a>(ix: &Index2, qs: &[Vec<f32>], prs: impl IntoIterator<Item = &'a Prep2>, truth: Option<&[Vec<u32>]>, kmax: usize,
                                exclude: Option<&[u32]>, plan: Plan) -> Result<Vec<Vec<u32>>, String> {
        Self::cal_shapes(qs.len(), truth, kmax, exclude)?;
        let prs: Vec<&Prep2> = prs.into_iter().collect();
        if prs.len() != qs.len() {
            return Err(format!("{} scaled queries for {} queries", prs.len(), qs.len()));
        }
        let me = |i: usize| exclude.map(|x| x[i]);
        let mut all: Vec<Vec<u32>> = match truth {
            Some(t) => t.iter().enumerate().map(|(i, r)| {
                let r: Vec<u32> = r.iter().copied().filter(|&e| Some(e) != me(i)).take(kmax).collect();
                if r.len() < kmax {
                    return Err(format!("truth row {i} holds fewer than {kmax} true neighbours besides its excluded entity"));
                }
                Ok(r)
            }).collect::<Result<_, String>>()?,
            None => qs.iter().enumerate().map(|(i, q)| {
                knn2(ix, q, kmax + me(i).is_some() as usize, None, plan).ents.iter().map(|x| x.1).filter(|&e| Some(e) != me(i)).collect()
            }).collect(),
        };
        for (ids, pr) in all.iter_mut().zip(prs) {
            order_by_score(ix, pr, ids);
            ids.truncate(kmax);
        }
        Ok(all)
    }

    /// Mean recall@k of `run` (the answer to a query with k + 1 asked for when an entity is excluded) on the queries
    /// `qs` with true ids `ids`, each query's `exclude` entity not counted; on `pool` when given.
    fn recall_of(qs: &[Vec<f32>], ids: &[Vec<u32>], exclude: Option<&[u32]>, kk: usize, pool: Option<&rayon::ThreadPool>,
                 run: &(dyn Fn(&[f32], usize) -> KnnOut2 + Sync)) -> f64 {
        let one = |i: usize| {
            let me = exclude.map(|x| x[i]);
            let o = run(&qs[i], kk + me.is_some() as usize);
            o.ents.iter().filter(|e| Some(e.1) != me).take(kk).filter(|e| ids[i].contains(&e.1)).count()
        };
        let found: usize = match pool {
            Some(pool) => {
                use rayon::prelude::*;
                pool.install(|| (0..qs.len()).into_par_iter().map(one).sum())
            }
            None => (0..qs.len()).map(one).sum(),
        };
        found as f64 / (qs.len() * kk) as f64
    }

    /// The least gamma (to 1/256) from `g0` up at which the reader, with the settings `op`, delivers mean recall `target`
    /// on the queries `qs` with true ids `ids` (`calibrate`'s refinement); Err(the ceiling, `g0` + 3) when none up to
    /// it does: then the truth or the queries are wrong, or the reader cannot deliver the target, and the caller records
    /// it (`Calibration::unreached`).
    #[allow(clippy::too_many_arguments)]
    fn refine_gamma(&self, ix: &Index2, qs: &[Vec<f32>], ids: &[Vec<u32>], exclude: Option<&[u32]>, kk: usize, target: f64, g0: f64, op: &super::oneprice::OnePrice,
                    pool: Option<&rayon::ThreadPool>) -> Result<f64, f64> {
        let op = *op;
        let ok = |g: f64| Self::recall_of(qs, ids, exclude, kk, pool, &|q, k| self.knn_oneprice(ix, q, k, g, Plan::default(), false, &op, None).0) >= target - 1e-12;
        least_ok(&ok, g0, REFINE_STEP, REFINE_STEPS).ok_or(g0 + REFINE_STEP * REFINE_STEPS as f64)
    }

    /// The approximate threshold query at t with knob `psi` (at least 0; `PSI` by default), as the module's comment
    /// says: the visible rows scoring at least t of the clusters the support table takes in and of those whose key
    /// reaches t, ascending; a subset of the exact answer, and the exact answer when psi is infinite or the query
    /// hands over (`AdaptiveInfo::path` "sparse": on a visible set `plan`'s exact query scans first). `plan` is the
    /// reads' (and the exact query's on a hand-over).
    pub fn threshold(&self, ix: &Index2, q: &[f32], t: f64, vis: Option<&Vis2>, psi: f64, plan: Plan) -> (ThrOut2, AdaptiveInfo) {
        assert!(psi >= 0.0, "psi is at least 0 (infinity reads every cluster), not {psi}");
        check_threshold(t);
        let t0 = tick();
        let (k, nl, m) = (ix.k(), ix.meta.nl(), &self.m);
        let pr = prep2(ix, q);
        let mut st = Stats::new(nl);
        let nv_of = |ci: usize| vis.map_or(ix.cl[ci].r1 - ix.cl[ci].r0, |v| v.cl_cnt[ci] as usize);
        let live: Vec<usize> = (0..k).filter(|&ci| nv_of(ci) > 0).collect();
        let nvis: usize = live.iter().map(|&ci| nv_of(ci)).sum();
        let all = psi == f64::INFINITY;
        let nusort = !ix.nukey.is_empty();
        let scan_cost = live.iter().map(|&ci| m.direct(nv_of(ci), ix.cl[ci].r1 - ix.cl[ci].r0)).sum();
        let mut info = AdaptiveInfo { scan_cost, ..AdaptiveInfo::default() };
        let opts = Opts2 { vis, verify: false, want_iv: false, plan };
        let done = |mut out: ThrOut2, st: &Stats| {
            out.st.add(st);
            out.st.cyc[P_QUERY] += tick() - t0;
            out
        };
        if nvis == 0 {
            info.path = "empty";
            return (done(ThrOut2 { st: Stats::new(nl), npow: ix.meta.npow, ..Default::default() }, &st), info);
        }
        // a visible set the exact query scans first: the exact query, before anything else
        if plan.threshold_scans_first(ix, vis) {
            info.path = "sparse";
            info.cost = info.scan_cost;
            let out = threshold2(ix, &pr, t, &opts);
            return (done(out, &st), info);
        }
        // the scaled query (Prep2::unit) and t in its units; its answer's scores are scaled back on the way out
        let pr = pr.unit();
        let t = pr.thr_w(ix, t);
        // the centres (`centres_for`): with the code, an open cluster is scored exactly only when its widened estimate
        // could still put its key's upper bound at t
        let mut cv = self.centres_for(ix, &pr, &mut st);
        // the support table's verdicts: wholly below t (dropped), wholly above (taken in), or open
        let tch = tick();
        if !nusort {
            pr.anc_among(ix, Some(&live));
        }
        let mut pre = vec![Pre::Skip; k];
        let mut open = Vec::new();
        for &ci in &live {
            match support_pre(ix, &pr, t, nv_of(ci), ci, nusort) {
                Some(p) => pre[ci] = p,
                None => open.push(ci),
            }
        }
        st.cyc[P_CHOICE] += tick() - tch;
        // the decision first from the bounds: sqrt(low |q|^2) <= sigma <= sqrt(top |q|^2) puts each open cluster
        // surely in (its key's lower bound reaches t), surely out (its upper bound does not), or undecided
        let ts = tick();
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        let (sc, mut p, mut sig) = (self.sigma_cost(), vec![0f32; self.st.r], 0);
        let (mut sure, mut undecided) = (Vec::new(), Vec::new());
        // the open clusters whose key's upper bound may reach t (with the code, at their widened estimates), scored
        // together (`CentreView::score_all`)
        let pass: Vec<usize> = open.iter().copied().filter(|&ci| all || self.bound_at(ci, cv.upper(ci), psi, qq) >= t).collect();
        cv.score_all(self, ix, &pr.q32, &pass);
        for &ci in &pass {
            let qm = &cv.qm;
            if all || qm[ci] + psi * (self.low[ci] * qq).sqrt() >= t {
                sure.push(ci);
            } else if self.bound(ci, qm, psi, qq) >= t {
                undecided.push((self.bound(ci, qm, psi, qq), ci));
            }
        }
        cv.book(&mut st);
        info.scored = cv.scored;
        let qm = cv.qm;
        undecided.sort_by(|a, b| b.0.total_cmp(&a.0).then(a.1.cmp(&b.1)));
        st.cyc[P_ORDER] += tick() - ts;
        // each read's path and cost (as k-NN prices it, at the rows the sorted range at t leaves)
        let tch = tick();
        let mut ch = Charges::new(m, ix, &pr, vis);
        let mut paths: Vec<(usize, KnnPath, bool, Option<Cut2>)> = Vec::new();
        let mut cp = 0.0;
        for &ci in &sure {
            let (path, cost, gnew, cut) = ch.choose(ci, nv_of(ci), t);
            cp += cost;
            paths.push((ci, path, gnew, cut));
        }
        st.cyc[P_CHOICE] += tick() - tch;
        // the undecided clusters' sigmas, the largest bound first
        let mut spent = 0.0;
        let mut take = sure;
        let ts = tick();
        for &(_, ci) in &undecided {
            let tsp = tick();
            let s = self.sigma(ix, ci, &pr.q32, qq, &mut p);
            sig += tick() - tsp;
            spent += sc;
            info.spreads += 1;
            if qm[ci] + psi * s >= t {
                take.push(ci);
                let (path, cost, gnew, cut) = ch.choose(ci, nv_of(ci), t);
                cp += cost;
                paths.push((ci, path, gnew, cut));
            }
        }
        st.cyc[P_SPREAD] += sig;
        st.cyc[P_ORDER] += tick() - ts - sig;
        info.path = "probe";
        info.cost = spent + cp;
        info.read = take.iter().map(|&c| c as u32).collect();
        let tc = tick();
        if nusort {
            let mut gs: Vec<usize> = paths.iter().filter(|x| x.1 == KnnPath::Index).map(|x| ix.cl[x.0].g).collect();
            gs.sort_unstable();
            gs.dedup();
            setup_groups(ix, &pr, &gs, &mut st);
        }
        let mut use_idx = vec![false; k];
        let flat = matches!(plan.mode, PlanMode::Flat);
        for &(ci, path, gnew, cut) in &paths {
            if path == KnnPath::Index {
                info.index += 1;
                info.groups += gnew as usize;
                // the sorted range the path choice found at t (found again under the timing arm `opts::CUT_AGAIN`)
                let pc = match cut.filter(|_| pr.opts & opts::CUT_AGAIN == 0) {
                    Some(x) => open_pre(vis, x.qm, x.range),
                    None => cut_pre(ix, &pr, t, vis, ci, nusort),
                };
                use_idx[ci] = !flat && matches!(pc, Pre::Open { ncand, .. } if ncand > 0);
                pre[ci] = pc;
            } else {
                info.direct += 1;
                pre[ci] = Pre::Direct;
            }
        }
        st.cyc[C_SPREADS] += (info.spreads * self.st.r) as u64;
        st.cyc[C_DIRECT] += info.direct as u64;
        st.cyc[C_INDEX] += info.index as u64;
        st.cyc[C_GROUPS] += info.groups as u64;
        st.cyc[C_VISITED] += info.read.len() as u64;
        let mut out = run_planned(ix, &pr, t, &opts, &pre, &use_idx, tick() - tc);
        pr.back(&mut out);
        (done(out, &st), info)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Timing only (`cargo test --release -p liminal-index --lib stream_bench -- --ignored --nocapture`): the heap
    /// against the partial selection on random keys, K clusters, `pops` taken, `rekeys` re-keys spread over them.
    #[test]
    #[ignore]
    fn stream_bench() {
        use rand::{Rng, SeedableRng};
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(5);
        for &(k, pops, rekeys) in &[(1000, 25, 0), (1000, 75, 1), (1000, 360, 2), (2196, 30, 0), (2196, 100, 1), (2196, 420, 3)] {
            let ids: Vec<usize> = (0..k).collect();
            let reps = 400;
            let tabs: Vec<Vec<f64>> = (0..reps).map(|_| (0..k).map(|_| rng.gen_range(-1.0..1.0)).collect()).collect();
            let run = |heap: bool| {
                let t = Instant::now();
                let mut sink = 0usize;
                for tab in &tabs {
                    let mut st = Stream::new(heap, &ids, |c| tab[c]);
                    for p in 0..pops {
                        if rekeys > 0 && p > 0 && p % (pops / (rekeys + 1)).max(1) == 0 && p / (pops / (rekeys + 1)).max(1) <= rekeys {
                            st.rekey(|c| tab[c] * 0.9 + 0.01 * (c % 7) as f64);
                        }
                        sink += st.pop().unwrap_or(0);
                    }
                }
                (t.elapsed().as_nanos() as f64 / reps as f64 / 1e3, sink)
            };
            let (h, a) = run(true);
            let (s, b) = run(false);
            let (h2, _) = run(true);
            let (s2, _) = run(false);
            assert_eq!(a, b);
            println!("K {k} pops {pops} rekeys {rekeys}: heap {:.1} us, selection {:.1} us ({:.2})", h.min(h2), s.min(s2), s.min(s2) / h.min(h2));
        }
    }

    /// `Refined` on made-up keys, widened >= exact: it gives the clusters out in the exact keys' order (the lower cluster
    /// first among equal keys), across re-keys at a new lambda, and when it gives one out it has scored every cluster
    /// whose widened key is above that one's exact key and none whose widened key is below it; a q.m already known is
    /// not scored again.
    #[test]
    fn refined_gives_the_exact_order_and_scores_only_what_it_must() {
        use rand::{Rng, SeedableRng};
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(17);
        for trial in 0..400 {
            let k = [1, 2, 5, 33, 64, 200, 700][trial % 7];
            let ids: Vec<usize> = (0..k).filter(|_| rng.gen_range(0..8) > 0).collect();
            // exact scores, a few tied; widened estimates at or above them (some exactly on them); a bonus per cluster
            // that the key adds at lambda
            let q: Vec<f64> = (0..k).map(|_| if trial % 3 == 0 { rng.gen_range(0..4) as f64 * 0.25 } else { rng.gen_range(-1.0..1.0) }).collect();
            let up: Vec<f64> = q.iter().map(|&x| if rng.gen_range(0..4) == 0 { x } else { x + rng.gen_range(0.0..0.5) }).collect();
            let b: Vec<f64> = (0..k).map(|_| rng.gen_range(0.0..0.3)).collect();
            let known: Vec<bool> = (0..k).map(|_| rng.gen_range(0..10) == 0).collect();
            let mut qm: Vec<f64> = (0..k).map(|c| if known[c] { q[c] } else { f64::NAN }).collect();
            let mut lam = 1.0;
            let mut rs = Refined::new(trial % 2 == 0, &ids, |c| up[c] + lam * b[c]);
            let mut left: Vec<usize> = ids.clone();
            let scored_calls = std::cell::Cell::new(0usize);
            let rekey_at = if trial % 4 == 0 { ids.len() / 3 } else { usize::MAX };
            for step in 0.. {
                if step == rekey_at {
                    lam = 2.5;
                    rs.rekey(&qm, |c| up[c] + lam * b[c], |c, v| v + lam * b[c]);
                }
                let got = rs.pop(&mut qm, |c| { scored_calls.set(scored_calls.get() + 1); q[c] }, |c, v| v + lam * b[c]);
                let want = left.iter().copied().max_by(|&x, &y| (q[x] + lam * b[x]).total_cmp(&(q[y] + lam * b[y])).then(y.cmp(&x)));
                assert_eq!(got, want, "trial {trial}, step {step}: not the exact keys' order");
                let Some(c) = got else { break };
                left.retain(|&x| x != c);
                let v = q[c] + lam * b[c];
                for &x in &left {
                    let (w, scored) = (up[x] + lam * b[x], !qm[x].is_nan());
                    assert!(!(w > v) || scored, "trial {trial}: cluster {x} (widened {w}) not scored before {c} (exact {v}) was given out");
                    // (under the lambda it was scored at: a re-key moves the widened keys of the clusters scored before it)
                    assert!(!(scored && !known[x] && w < v && step < rekey_at), "trial {trial}: cluster {x} (widened {w}) scored though below {v}");
                }
            }
            assert_eq!(scored_calls.get(), rs.scored);
            assert!(ids.iter().all(|&c| !known[c] || qm[c] == q[c]));
            assert_eq!(rs.scored, ids.iter().filter(|&&c| !known[c]).count(), "trial {trial}: every unknown cluster given out is scored once");
        }
    }

    /// The stream gives the clusters out in exactly a max-heap's order of their keys (the lower cluster first among
    /// equal keys), with re-keys at any point, many ties, -0.0 against 0.0, and sizes around its refill sizes.
    #[test]
    fn top_stream_is_the_heaps_order() {
        use rand::{Rng, SeedableRng};
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(11);
        for trial in 0..300 {
            let k = [1, 2, 7, 31, 32, 33, 64, 65, 200, 999, 2000][trial % 11];
            let ids: Vec<usize> = (0..k).filter(|_| rng.gen_range(0..10) > 0).collect();
            // keys from a few values only when trial is odd (ties), else continuous
            let mut tab: Vec<f64> = (0..k).map(|_| if trial % 2 == 1 { [-0.0, 0.0, 1.0, -2.5][rng.gen_range(0..4)] } else { rng.gen_range(-1.0..1.0) }).collect();
            let mut heap: BinaryHeap<Key> = ids.iter().map(|&c| Key(tab[c], Reverse(c))).collect();
            let mut st = TopStream::new(&ids, |c| tab[c]);
            loop {
                if rng.gen_range(0..40) == 0 {
                    for x in tab.iter_mut() {
                        *x = if trial % 2 == 1 { [-0.0, 0.0, 1.0][rng.gen_range(0..3)] } else { rng.gen_range(-1.0..1.0) };
                    }
                    heap = heap.into_vec().into_iter().map(|Key(_, Reverse(c))| Key(tab[c], Reverse(c))).collect();
                    st.rekey(|c| tab[c]);
                }
                assert_eq!(st.len(), heap.len());
                let want = heap.pop().map(|Key(_, Reverse(c))| c);
                assert_eq!(st.pop(), want, "trial {trial}, k {k}");
                if want.is_none() {
                    break;
                }
            }
        }
    }

    /// The fit recovers weights from exact samples, sets a weight that would be negative to 0, and one the samples do
    /// not determine (a column always 0) too.
    #[test]
    fn fit_rel_recovers_the_weights() {
        let x: Vec<Vec<f64>> = (0..40).map(|i| vec![1.0, (i % 7) as f64 * 100.0, (i * 37 % 11) as f64 * 50.0, 0.0]).collect();
        let t: Vec<f64> = x.iter().map(|r| 3.0 + 0.02 * r[1] + 0.5 * r[2]).collect();
        let w = fit_rel(&x, &t);
        for (a, b) in w.iter().zip([3.0, 0.02, 0.5, 0.0]) {
            assert!((a - b).abs() < 1e-9 * (1.0 + b), "{w:?}");
        }
        let t: Vec<f64> = x.iter().map(|r| 3.0 + 0.01 * r[1]).collect();
        let w = fit_rel(&x, &t);
        assert!(w.iter().all(|&a| a >= 0.0) && (w[1] - 0.01).abs() < 1e-9, "{w:?}");
        let t: Vec<f64> = x.iter().map(|r| (1.0 + r[1] - 0.001 * r[2]).max(1.0)).collect();
        assert!(fit_rel(&x, &t).iter().all(|&a| a >= 0.0));
    }

    /// On one-hot columns (`measure_once`'s direct reads: a column per visible share) `fit_scaled` is each column's own
    /// fit, bit for bit: sum w x t / sum w x^2 (w = 1 / s^2), at least 0, and 0 for a column without a sample.
    #[test]
    fn fit_scaled_on_one_hot_columns_is_each_columns_own_fit() {
        let mut x = 0x2545F4914F6CDD1Du64;
        let mut rnd = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            (x >> 11) as f64 / (1u64 << 53) as f64
        };
        for trial in 0..300 {
            // in odd trials the last column has no sample
            let rows: Vec<(usize, f64, f64)> = (0..1 + trial % 50).map(|i| ((i * 7 + trial) % (4 - trial % 2), (1.0 + 300.0 * rnd()).round(), 1e-3 + 50.0 * rnd())).collect();
            let xs: Vec<Vec<f64>> = rows.iter().map(|&(s, v, _)| (0..4).map(|j| if j == s { v } else { 0.0 }).collect()).collect();
            let ts: Vec<f64> = rows.iter().map(|r| r.2).collect();
            let dir = 3.0 * rnd();
            let got = fit_scaled(&xs, &ts.iter().map(|&t| t - dir).collect::<Vec<_>>(), &ts);
            for s in 0..4 {
                let (mut a, mut b) = (0f64, 0f64);
                for (x, &t) in xs.iter().zip(&ts) {
                    let w = 1.0 / (t * t);
                    a += w * x[s] * (t - dir);
                    b += w * x[s] * x[s];
                }
                let want = if b > 0.0 { (a / b).max(0.0) } else { 0.0 };
                assert_eq!(got[s].to_bits(), want.to_bits(), "trial {trial}, column {s}: {got:?}");
            }
        }
    }

    /// Constants that would price nothing (a row read for free, a value not a number or below 0) are refused, from a
    /// cache's text too; a read is priced at its cluster's visible share, between the timed ones.
    #[test]
    fn degenerate_constants_are_refused() {
        let m = Measured { dir_us: 1.2, row_us: [0.05, 0.06, 0.08, 0.1], cl_us: 15.0, cut_row_us: [0.02, 0.03, 0.05, 0.08], cut_us: 0.5, grp_us: 56.0, sig_us: 0.4, rot_us: 20.0, kcl_us: 12.0, kcut_row_us: [0.01, 0.015, 0.02, 0.03], rcl_us: 8.0, rrow_us: 0.02,
                           prow_us: [0.07, 0.08, 0.09, 0.11], pkcl_us: 6.0, pkcut_row_us: [0.012, 0.016, 0.022, 0.032], share: 2.5, anc_us: 80.0, seed_us: 250.0, xcut_us: 0.4, xcl_us: 2.0,
                           xcut_row_us: [0.01, 0.02, 0.04, 0.08], crow_us: 0.04 };
        assert!(m.check().is_ok() && Measured::from_kv(&m.to_kv()).unwrap() == m);
        for bad in [Measured { row_us: [0.05, 0.0, 0.08, 0.1], ..m }, Measured { cl_us: -1.0, ..m }, Measured { grp_us: f64::NAN, ..m }, Measured { sig_us: f64::INFINITY, ..m },
                    Measured { rot_us: -1.0, ..m }, Measured { kcut_row_us: [0.01, f64::NAN, 0.02, 0.03], ..m }, Measured { prow_us: [0.0, 0.08, 0.09, 0.11], ..m },
                    Measured { share: 0.5, ..m }, Measured { pkcl_us: f64::NAN, ..m }, Measured { seed_us: -1.0, ..m }, Measured { xcut_us: 0.0, ..m }, Measured { crow_us: 0.0, ..m }] {
            assert!(bad.check().is_err(), "{bad:?}");
            assert!(Measured::from_kv(&bad.to_kv()).is_err(), "{bad:?}");
        }
        // every row visible, one in 4, one in 8 (halfway between 4 and 16 in log share), one in 1,000 (beyond 64)
        assert!((m.direct(2000, 2000) - (1.2 + 0.05 * 2000.0)).abs() < 1e-9);
        assert!((m.direct(500, 2000) - (1.2 + 0.06 * 500.0)).abs() < 1e-9);
        assert!((m.direct(250, 2000) - (1.2 + 0.07 * 250.0)).abs() < 1e-9);
        assert!((m.direct(2, 2000) - (1.2 + 0.1 * 2.0)).abs() < 1e-9);
        assert!((m.index(0, 500, 2000) - 0.5).abs() < 1e-9 && (m.index(100, 500, 2000) - (0.5 + 15.0 + 0.03 * 100.0)).abs() < 1e-9);
        assert!((m.kindex(0, 500, 2000) - 0.5).abs() < 1e-9 && (m.kindex(100, 500, 2000) - (0.5 + 12.0 + 0.015 * 100.0)).abs() < 1e-9);
        // the switched set: its direct rows, its index path, a group's setup over its sharing; the rest as they are
        let p = m.priced();
        assert!((p.direct(500, 2000) - (1.2 + 0.08 * 500.0)).abs() < 1e-9 && (p.kindex(100, 500, 2000) - (0.5 + 6.0 + 0.016 * 100.0)).abs() < 1e-9);
        assert!((p.grp_us - 56.0 / 2.5).abs() < 1e-12 && p.cl_us == m.cl_us && p.cut_row_us == m.cut_row_us && p.rot_us == m.rot_us && p.index(100, 500, 2000) == m.index(100, 500, 2000));
        assert_eq!(Measured { share: 1.0, ..m }.priced().grp_us, 56.0);
        assert_eq!(m.shared(), Measured { grp_us: 56.0 / 2.5, ..m });
    }
}
