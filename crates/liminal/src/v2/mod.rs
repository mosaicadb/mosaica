//! The fast-scan code: every level is a list of self-contained 4-bit units, so a level is scored with 16-entry tables
//! over 32-item blocks with transposed nibbles.
//!
//! Deterministic levels: coordinate c of the local basis is coded additively, one bit per stage: at depth b its
//! normalised value is v = sum_{d<=b} delta_{c,d} t_d, t_d = +-1, so each new bit adds +-delta independently of the
//! earlier bits. The deltas are fitted per bit trajectory (which depth the coordinate has at each level) and the
//! encoder picks the bit pattern minimising a weighted sum of the errors of every prefix. The stored weighted error
//! norm makes any code sound.
//!
//! Randomised levels: each rotated position is a nested uniform binary expansion (delta_d = 2^-d) of y_p / (lambda rms), lambda chosen per item and block;
//! the estimator scale kappa = |y|^2 / <c, y> is stored per rise (8 bits relative to the stored |y|), so |c| never has
//! to be decoded; tan(phi) is stored per rise as before.
//!
//! The basis of each group is stored in int8 (one scale per basis vector). The encoder codes z = V_q^-1 r, so
//! q.r = (V_q^T q).z + q.eps with |eps| <= e_inv |r|, and V_q^T q is computed exactly in integers.
pub mod ccode;
pub mod cheap;
pub mod disk;
#[cfg(test)]
mod e2e;
pub mod kern;
pub mod oneprice;
pub mod opts;
pub mod order;
pub mod q;
pub mod adaptive;
pub mod setup;
pub mod store;
pub mod tail;
pub mod wrule;

/// How an index is made: the partition and the fit (`create` only), the support table's anchors (`create`, and
/// `rebuild` when given) and the encoding (`create` and `rebuild`). The default is the build design/system.md describes.
#[derive(Clone, Debug)]
pub struct BuildOptions {
    /// Items per cluster on average, the partition's `--per-cluster` (create only; the default the rule by N).
    pub per_cluster: PerCluster,
    /// The partition's coarse cells and the cells each row is checked against (`partition::PartitionOptions` `cells`
    /// and `cross`; create only; the default one cell).
    pub cells: usize,
    pub cross: usize,
    /// Keep the partition `create` made (create only). By default it is removed once the index is saved, with the
    /// fit's row lists into it (`ord{c}.u32`): the index's `vectors.bin` is then the only copy of the vectors, and a
    /// rebuild reads the rows from it and links it into the new index (`SavedRows`), as long as the rows keep their
    /// order.
    pub keep_partition: bool,
    /// How the fit groups the clusters (create only).
    pub groups: crate::fit::Groups,
    /// The fit's basis, "dual" (the default) or "pca" (create only).
    pub basis: String,
    /// Queries that shape the dual basis's Sigma_Q with the corpus items (create only).
    pub query_sample: Option<String>,
    /// The query sample's weight in Sigma_Q, 0 to 0.5 (`fit::FitOptions::query_weight`; create only).
    pub query_weight: f64,
    /// The seed of the partition, the fit and the anchors.
    pub seed: u64,
    /// Seconds the fit may take to certify the randomised levels' constant when the shipped table has none for its
    /// layout (`certify`; create only; 0: not certified, the build then uses the larger closed-form bounds).
    pub cert_time: f64,
    /// The support table's anchors (`fit::write_anchors`). None: `create` writes the default ones (`Anchors::default`)
    /// and `rebuild` keeps the fit's anchors.npy as it is, except that a fit with none and more than `KK_MAX` clusters
    /// takes the default ones; given (or taken so), `rebuild` builds with them and writes them into the fit as it
    /// installs the index (never before, so a failed rebuild leaves the fit's anchors as they were).
    pub anchors: Option<Anchors>,
    /// The query profile, in place of the directory's profile.npy.
    pub profile: Option<String>,
    /// Build only the first this many clusters (a quick check on a subset).
    pub clusters: Option<usize>,
    /// Another randomised level schedule (cumulative bytes, rising from above the last deterministic level); the union
    /// bound's constant follows the number of levels.
    pub rlv: Option<Vec<usize>>,
    /// The deterministic level schedule (cumulative bytes, rising, below the first randomised level), in place of the
    /// fit's DLV (None: the fit's); its length is the index's number of deterministic levels (1 to NDL_MAX). The
    /// randomised levels' budgets start after its last level, and no constant changes (research/levels-clusters'
    /// `--dlv`, as a build option: the codes are built for it). The default is `DLV`, two levels at 16 and 32 bytes.
    pub dlv: Option<Vec<usize>>,
    /// Design the randomised rates with the exact-law constant of each set of coded blocks, not the sub-Gaussian one.
    pub design_exact: bool,
    /// Sort each cluster's rows by their residual norm (the norm sort) instead of by key.
    pub nusort: bool,
    /// Build no support table: no anchors, and every cluster cut and sorted range from its centre's bound alone (chapter
    /// 1, Lemma 1.7.2 (i)). The query then takes beta = 0, so the table's bound (ii) is bound (i) again. Saves the table
    /// (16 bytes per anchor and cluster), the build's product of every row with every anchor, and the anchor search.
    /// The table pays in exact k-NN on in-distribution queries (about a fifth of their time, through bound (ii)); timed,
    /// threshold and approximate queries gained nothing beyond noise (research/anchors-from-centres). So this suits an
    /// index that will never serve exact k-NN.
    pub no_table: bool,
    /// N in the randomised levels' budget, in place of the row count rounded up to a power of two.
    pub nguar: Option<f64>,
    /// Keep the sub-Gaussian constant at every randomised level instead of the exact-law constants of `tail`.
    pub csg_plain: bool,
    /// Items of each group the encoder's calibration samples, spread evenly over up to CAL_CLUSTERS of its clusters.
    pub cal_items: usize,
    /// Fix glibc's mmap threshold at 1 MB for the rest of the process when a build starts (util::fix_mmap_threshold),
    /// which keeps a large build's memory from growing with its row count (38 bytes a row at 4M rows otherwise). The
    /// setting is process-wide and is never undone, so the default is false: set it only in a process that does
    /// nothing but build (the liminal binary does, for a create or a rebuild run with no experiment). Not part of the
    /// key: it does not change what is built.
    pub tune_malloc: bool,
    /// Code the clusters' centres with the index's own nested code at this many bytes a centre (`ccode`; even, 2 to
    /// 128; `ccode::DEFAULT_BYTES` by default): the approximate queries (k-NN by today's stop and by the one-price
    /// stop, the threshold query) then read the centres through the code and score exactly only the clusters a
    /// decision needs (`adaptive::CentreView`). None: no code, every centre scored as before; the exact queries never
    /// read it.
    pub centre_code: Option<usize>,
}
impl Default for BuildOptions {
    fn default() -> BuildOptions {
        let f = crate::fit::FitOptions::default();
        let po = crate::partition::PartitionOptions::default();
        BuildOptions {
            per_cluster: PerCluster::ByN,
            cells: po.cells,
            cross: po.cross,
            keep_partition: false,
            groups: f.groups,
            basis: f.basis,
            query_sample: None,
            query_weight: f.query_weight,
            seed: f.seed,
            cert_time: f.cert_time,
            anchors: None,
            profile: None,
            clusters: None,
            rlv: None,
            dlv: Some(DLV.to_vec()),
            design_exact: false,
            nusort: false,
            no_table: false,
            nguar: None,
            csg_plain: false,
            cal_items: CAL_ITEMS,
            tune_malloc: false,
            centre_code: Some(ccode::DEFAULT_BYTES),
        }
    }
}
impl BuildOptions {
    /// The options that decide what is encoded from a fit (the others make the fit), as a saved index records them in
    /// its index.json ("options"), from which `open` derives its key again. The profile's path is made absolute.
    pub fn encoding_json(&self) -> serde_json::Value {
        let profile = self.profile.as_ref().map(|p| std::fs::canonicalize(p).map_or(p.clone(), |c| c.display().to_string()));
        let mut v = serde_json::json!({
            "profile": profile, "clusters": self.clusters, "rlv": self.rlv, "dlv": self.dlv, "design_exact": self.design_exact,
            "nusort": self.nusort, "nguar": self.nguar, "csg_plain": self.csg_plain, "cal_items": self.cal_items,
            "centre_code": self.centre_code,
        });
        // recorded only when set, so that the indexes saved before the option keep their keys
        if self.no_table {
            v["no_table"] = serde_json::Value::Bool(true);
        }
        v
    }
    /// The options `encoding_json` recorded (the others at their defaults).
    pub fn from_encoding_json(v: &serde_json::Value) -> Result<BuildOptions, String> {
        use serde_json::Value;
        if !v.is_object() {
            return Err("it records no build options".into());
        }
        let bad = |k: &str| format!("its recorded build option {k} is {}", v[k]);
        let us = |x: &Value| x.as_u64().map(|y| y as usize);
        let list = |k: &str| -> Result<Option<Vec<usize>>, String> {
            match &v[k] {
                Value::Null => Ok(None),
                Value::Array(a) => a.iter().map(us).collect::<Option<Vec<_>>>().map(Some).ok_or(bad(k)),
                _ => Err(bad(k)),
            }
        };
        let flag = |k: &str| v[k].as_bool().ok_or(bad(k));
        Ok(BuildOptions {
            profile: match &v["profile"] {
                Value::Null => None,
                x => Some(x.as_str().ok_or(bad("profile"))?.to_string()),
            },
            clusters: match &v["clusters"] {
                Value::Null => None,
                x => Some(us(x).ok_or(bad("clusters"))?),
            },
            rlv: list("rlv")?,
            dlv: list("dlv")?,
            design_exact: flag("design_exact")?,
            nusort: flag("nusort")?,
            no_table: match &v["no_table"] {
                Value::Null => false,
                x => x.as_bool().ok_or(bad("no_table"))?,
            },
            nguar: match &v["nguar"] {
                Value::Null => None,
                x => Some(x.as_f64().ok_or(bad("nguar"))?),
            },
            csg_plain: flag("csg_plain")?,
            cal_items: us(&v["cal_items"]).ok_or(bad("cal_items"))?,
            // absent from an index saved before the option: no code
            centre_code: match &v["centre_code"] {
                Value::Null => None,
                x => Some(us(x).ok_or(bad("centre_code"))?),
            },
            ..BuildOptions::default()
        })
    }
}

/// Items per cluster on average (the partition's `--per-cluster`, as tools/partition.py's).
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum PerCluster {
    /// About this many items per cluster.
    Items(usize),
    /// max(1000, isqrt(N)) items per cluster (`fit::per_cluster_by_n`, tools/rules.py `per_cluster`).
    ByN,
}
impl PerCluster {
    /// A positive number or by-n.
    pub fn parse(s: &str) -> Result<PerCluster, String> {
        match s {
            "by-n" => Ok(PerCluster::ByN),
            _ => s.parse::<usize>().ok().filter(|&m| m > 0).map(PerCluster::Items).ok_or(format!("the cluster size is a positive number of items or by-n, not {s}")),
        }
    }
    /// As the partition's command line (and tools/partition.py) takes it.
    pub fn arg(&self) -> String {
        match self {
            PerCluster::Items(m) => m.to_string(),
            PerCluster::ByN => "by-n".into(),
        }
    }
}

/// The support table's anchors (`fit::write_anchors`): about `image` of the centres (k-means of their directions,
/// snapped to the nearest centre; all of them when `image` >= K), and `text_count` from the prompts in `text` (rows of
/// the vectors' dimension or fewer).
#[derive(Clone, Debug, PartialEq)]
pub struct Anchors {
    pub image: usize,
    pub text: Option<String>,
    pub text_count: usize,
}
impl Default for Anchors {
    fn default() -> Anchors {
        let f = crate::fit::FitOptions::default();
        Anchors { image: f.image, text: None, text_count: f.text_count }
    }
}
impl Anchors {
    /// These anchors for the fit in `dir`, not written (`fit::make_anchors`: None when they are the centres).
    fn make(&self, dir: &str, seed: u64) -> Result<Option<Vec<f64>>, String> {
        crate::fit::make_anchors(dir, self.image, self.text.as_deref(), self.text_count, seed)
    }
}

/// How a saved index is opened. Nothing here changes what is stored, so none of it is in the key.
#[derive(Clone, Debug)]
pub struct OpenOptions {
    /// Threshold queries decide at deterministic level l only when bit l is set (u32::MAX: at every level, the
    /// default). A level that does not decide still reads its codes and advances the sums; the bound of a later level
    /// does not depend on it. Nothing stored changes, so one saved index opens under any value; it is the index's
    /// default (`Meta2::ddec`, `Index2::set_ddec`), which a query's plan overrides (`q::Plan::ddec`).
    pub ddec: u32,
    /// Open a saved index although the fit's vectors file, perm.npy or partition has changed length or modification
    /// time since it was built (the index holds its own vectors and row-to-entity map): a warning instead of an error.
    pub keep_index: bool,
    /// The parts held in memory (`Index2::hold`: read in and locked); the others stay mapped, read from their files as
    /// queries touch them, and the kernel keeps what it chooses. An error when a lock is refused (`store::lock`). Where
    /// bytes live, never what a query reads: answers and work are the same under any choice.
    pub hold: Vec<StoredPart>,
}
impl Default for OpenOptions {
    fn default() -> OpenOptions {
        OpenOptions { ddec: u32::MAX, keep_index: false, hold: Vec::new() }
    }
}

/// The parts of a saved index by when a query reads them, each a set of its mapped files (`Index2::hold`,
/// `Index2::part_bytes`). The rest of an opened index is on the heap (`Index2::heap_bytes`).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum StoredPart {
    /// What a query reads before any level, for every row of a cluster it opens: the 16-bit keys (`ahat.bin`) and the
    /// norm keys under the norm sort (`nukey.bin`).
    Keys,
    /// The row and entity maps: row-to-entity (`row_ent.bin`, read for answers and ties, and by approximate k-NN's
    /// sampling) and entity-to-row (`ent_row.bin`, read when a visible set is made).
    Maps,
    /// The deterministic levels' codes and scalars (`code{l}.bin`, `scal{l}.bin` for l below `Meta2::ndl`).
    Det,
    /// The randomised levels' codes and scalars (the other levels' `code{l}.bin`, `scal{l}.bin`).
    Rand,
    /// The stored f16 vectors (`vectors.bin`).
    Vectors,
    /// The per-cluster tables an open maps: the support table's bounds (`hi.bin`, `lo.bin`, anchors x clusters) and
    /// approximate k-NN's order state (`order_*.bin`).
    Clusters,
}
impl StoredPart {
    pub const ALL: [StoredPart; 6] = [StoredPart::Keys, StoredPart::Maps, StoredPart::Det, StoredPart::Rand, StoredPart::Vectors, StoredPart::Clusters];
    pub fn name(self) -> &'static str {
        match self {
            StoredPart::Keys => "keys",
            StoredPart::Maps => "maps",
            StoredPart::Det => "det",
            StoredPart::Rand => "rand",
            StoredPart::Vectors => "vectors",
            StoredPart::Clusters => "clusters",
        }
    }
    /// keys, maps, det, rand, vectors or clusters.
    pub fn parse(s: &str) -> Result<StoredPart, String> {
        StoredPart::ALL.into_iter().find(|p| p.name() == s).ok_or(format!("a part is keys, maps, det, rand, vectors or clusters, not {s:?}"))
    }
}

use crate::derive;
use crate::index::{item_scale, key_of, Params, DA, SEED};
use crate::util::*;
use rayon::prelude::*;
use std::collections::HashMap;
use std::sync::Arc;
pub use store::Arr;

/// The default deterministic levels (`BuildOptions::dlv`): two, ending at 16 and 32 bytes (the owner's choice with
/// the cluster size by N, REPORT_BUILD's levels-clusters decision). A fit's own DLV (tools/fit.py, `fit::fit`) is the
/// six levels 4 / 8 / 12 / 16 / 24 / 32 B, which `dlv: None` builds.
pub const DLV: [usize; 2] = [16, 32];
/// The most deterministic levels an index can have. An index has `Meta2::ndl` of them: the fit's DLV, or
/// `BuildOptions::dlv`; the per-level arrays below are this long, of which the first ndl are used.
pub const NDL_MAX: usize = 10;
pub const J: usize = 4;
pub const BLK: usize = 32;
pub const LAMS: [f64; 6] = [2.0, 2.3, 2.6, 3.0, 3.5, 4.2];
pub const OFF: [i32; 15] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 18];
pub const QUANTUM: usize = 16;
/// Calibration: items per group (BuildOptions::cal_items' default), and the most clusters of a group they are spread over.
pub const CAL_ITEMS: usize = 8192;
pub const CAL_CLUSTERS: usize = 256;
/// The most clusters a build gives one support-table anchor each (a K x K table). A fit with no anchors.npy and more
/// clusters is built with the default anchors (`Anchors::default`).
pub const KK_MAX: usize = 4096;

// ---------------- the deterministic code ----------------

/// Acklam's inverse normal CDF (relative error ~1e-9).
pub fn inv_norm(p: f64) -> f64 {
    let a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00];
    let b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01];
    let c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00];
    let d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00];
    let pl = 0.02425;
    if p < pl {
        let q = (-2.0 * p.ln()).sqrt();
        (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
    } else if p <= 1.0 - pl {
        let q = p - 0.5;
        let r = q * q;
        (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
    } else {
        -inv_norm(1.0 - p)
    }
}

/// The deterministic code's tables: nested tree centroids to depth 4 (a field re-stores a coordinate's full index, so
/// the step from depth j to k, cent_k[i] - cent_j[i >> (k - j)], depends on the field alone) and 1-bit residual stages
/// after a tree depth (+-delta, delta = E|residual|), with model distortions on N(0,1).
pub struct DetTab {
    pub cent: Vec<Vec<f32>>,  // depth 0..=4
    pub edges: Vec<Vec<f64>>, // depth 0..=4
    pub delta: [[f32; 4]; 5], // [tree depth][stage]
    pub d: [[f64; 5]; 5],     // [tree depth][stages done] distortion
}
pub const TREE_DEPTHS: [usize; 3] = [1, 2, 4];
pub const MAX_STAGES: usize = 4;
/// The largest magnitude a deterministic coordinate decodes to (a tree centroid plus every residual stage), which the
/// weights' rounding bound `ewdet` assumes.
pub const DECODED_MAX: f64 = 3.5;

impl DetTab {
    pub fn new(p: &Params) -> DetTab {
        let mut cent = vec![vec![0f32]];
        let mut edges = vec![Vec::new()];
        for b in 1..=4 {
            cent.push((0..1usize << b).map(|i| p.tree_cent[b * 256 + i] as f32).collect());
            edges.push((0..(1usize << b) - 1).map(|i| p.tree_edges[b * 256 + i]).collect());
        }
        let ns = 200000;
        let xs: Vec<f64> = (0..ns).map(|i| inv_norm((i as f64 + 0.5) / ns as f64)).collect();
        let mut delta = [[0f32; 4]; 5];
        let mut d = [[1f64; 5]; 5];
        for &j in &TREE_DEPTHS {
            let mut r: Vec<f64> = xs.iter().map(|&x| x - cent[j][edges[j].partition_point(|&e| e < x)] as f64).collect();
            d[j][0] = r.iter().map(|v| v * v).sum::<f64>() / ns as f64;
            for st in 0..MAX_STAGES {
                let dl = (r.iter().map(|v| v.abs()).sum::<f64>() / ns as f64) as f32;
                delta[j][st] = dl;
                for v in r.iter_mut() {
                    *v -= if *v >= 0.0 { dl as f64 } else { -(dl as f64) };
                }
                d[j][st + 1] = r.iter().map(|v| v * v).sum::<f64>() / ns as f64;
            }
        }
        let top = TREE_DEPTHS.iter().map(|&j| cent[j].iter().map(|v| v.abs() as f64).fold(0.0, f64::max) + delta[j].iter().map(|v| v.abs() as f64).sum::<f64>()).fold(0.0, f64::max);
        assert!(top < DECODED_MAX, "the fit's tree tables decode a coordinate to {top}, past the {DECODED_MAX} the deterministic levels' rounding bound assumes; refit them");
        DetTab { cent, edges, delta, d }
    }
    #[inline]
    pub fn index(&self, b: usize, u: f64) -> usize {
        self.edges[b].partition_point(|&e| e < u)
    }
}

/// A deterministic move of the nested allocation.
#[derive(Clone, Copy, Debug)]
pub enum Move {
    Tree { c: usize, from: u8, to: u8 },
    Resid { c: usize, j: u8, r: u8 },
}

/// Greedy nested allocation on sum sqrt(lam Q D(state)): a tree field to depth k in {1, 2, 4} (costs k bits, re-stores
/// the full index; not after residual stages) or a 1-bit residual stage; largest gain per bit, first maximum on ties.
/// Returns the moves of each level and the state (tree depth, stages) of every coordinate after each level.
pub fn det_alloc_tree(lam: &[f64], q: &[f64], t: &DetTab, dlv: &[usize]) -> (Vec<Vec<Move>>, Vec<Vec<(u8, u8)>>) {
    let n = lam.len();
    let a: Vec<f64> = (0..n).map(|c| (q[c] * lam[c]).sqrt()).collect();
    let mut st = vec![(0u8, 0u8); n];
    let sd = |s: (u8, u8)| t.d[s.0 as usize][s.1 as usize].sqrt();
    let mut used = 0;
    let mut moves = Vec::new();
    let mut states = Vec::new();
    for &lb in dlv {
        let mut mv = Vec::new();
        while used < 8 * lb {
            let rem = 8 * lb - used;
            let mut best: Option<(f64, Move, usize)> = None;
            for &k in &TREE_DEPTHS {
                if k > rem {
                    continue;
                }
                for c in 0..n {
                    let s = st[c];
                    if s.0 as usize >= k || s.1 > 0 {
                        continue;
                    }
                    let gpb = a[c] * (sd(s) - t.d[k][0].sqrt()) / k as f64;
                    if best.map_or(true, |b| gpb > b.0) {
                        best = Some((gpb, Move::Tree { c, from: s.0, to: k as u8 }, k));
                    }
                }
            }
            for c in 0..n {
                let s = st[c];
                if s.0 == 0 || s.1 as usize >= MAX_STAGES {
                    continue;
                }
                let gpb = a[c] * (sd(s) - sd((s.0, s.1 + 1)));
                if best.map_or(true, |b| gpb > b.0) {
                    best = Some((gpb, Move::Resid { c, j: s.0, r: s.1 }, 1));
                }
            }
            let (_, m, k) = best.expect("no deterministic move fits");
            match m {
                Move::Tree { c, to, .. } => st[c] = (to, 0),
                Move::Resid { c, .. } => st[c].1 += 1,
            }
            used += k;
            mv.push(m);
        }
        moves.push(mv);
        states.push(st.clone());
    }
    (moves, states)
}

/// The deterministic levels' weights and norm predictions for coordinates of variances `lam` under the profile `pq`
/// in the allocation's states (`det_alloc_tree`) of each level: D_l^4 = lam g_l / pq (g_l the coordinate's
/// distortion at level l, 1 with no bits) and pconst_l = sqrt(sum lam g_l / D_l^2 / lamsum), the expected weighted
/// error norm of an item of unit scale (the encoder's prediction of its stored norm, `encode_det`). A group's
/// (`GroupPlan2::new`), and the centres' code's with the rest of their space as one more coordinate (`ccode`).
pub fn det_weights(lam: &[f64], pq: &[f64], states: &[Vec<(u8, u8)>], dt_: &DetTab, lamsum: f64) -> (Vec<Vec<f32>>, Vec<f32>) {
    let n = lam.len();
    let gc = |l: usize, c: usize| -> f64 {
        let s = states[l][c];
        dt_.d[s.0 as usize][s.1 as usize]
    };
    let d: Vec<Vec<f32>> = (0..states.len()).map(|l| (0..n).map(|c| (((lam[c] * gc(l, c) + 1e-10) / (pq[c] + 1e-10)).powf(0.25)) as f32).collect()).collect();
    let pconst = (0..states.len()).map(|l| {
        let mut s = 0.0;
        for c in 0..n {
            let dd = d[l][c] as f64;
            s += lam[c] * gc(l, c) / (dd * dd);
        }
        (s / lamsum).sqrt() as f32
    }).collect();
    (d, pconst)
}

/// The deterministic levels' plans from the allocation's moves (`det_alloc_tree`): each level's new fields (a tree
/// field's step from its earlier depth, a residual stage's +-delta) packed into 4-bit units, their codebooks in `et`.
/// A group's (`GroupPlan2::new`) and the centres' code's (`ccode`).
pub fn det_levels(moves: &[Vec<Move>], dt_: &DetTab, et: &mut ExpTab) -> Vec<LevelPlan> {
    moves.iter().map(|mv| {
        let fv: Vec<(Field, [f32; 16])> = mv.iter().map(|mv| match *mv {
            Move::Tree { c, from, to } => {
                let mut exp = [0f32; 16];
                for i in 0..1usize << to {
                    exp[i] = dt_.cent[to as usize][i] - dt_.cent[from as usize][i >> (to - from)];
                }
                (Field { widx: c as u16, nb: to, unit: 0, off: 0, kind: FK::Tree { to }, eid: 0 }, exp)
            }
            Move::Resid { c, j, r } => {
                let dl = dt_.delta[j as usize][r as usize];
                let mut exp = [0f32; 16];
                exp[0] = -dl;
                exp[1] = dl;
                (Field { widx: c as u16, nb: 1, unit: 0, off: 0, kind: FK::Resid, eid: 0 }, exp)
            }
        }).collect();
        let (fields, vals): (Vec<Field>, Vec<[f32; 16]>) = fv.into_iter().unzip();
        let part = Part::pack(None, fields, vals, et);
        let units = part.units();
        LevelPlan { parts: vec![part], units, srows: 1 }
    }).collect()
}

// ---------------- the randomised code ----------------

/// The randomised code's tables: `VALUE[depth][code]` is the decoded value of a code's first `depth` bits, and
/// `CODE[depth][cell]` the code of the greedy expansion that ends in `cell` (cells numbered from -1 upwards, each
/// 2^(1 - depth) wide; the expansion's first step is the cell index's top bit and the code's bit 0).
static RAND_TABLES: std::sync::LazyLock<([[f64; 256]; 9], [[u8; 256]; 9])> = std::sync::LazyLock::new(|| {
    let mut value = [[0f64; 256]; 9];
    let mut code = [[0u8; 256]; 9];
    for d in 0..9 {
        for p in 0..256usize {
            value[d][p] = (0..d).map(|b| if p >> b & 1 == 1 { 0.5f64.powi(b as i32 + 1) } else { -0.5f64.powi(b as i32 + 1) }).sum();
        }
        for cell in 0..1usize << d {
            code[d][cell] = if d == 0 { 0 } else { (cell as u8).reverse_bits() >> (8 - d) };
        }
    }
    (value, code)
});

/// Greedy nested binary expansion of v (already divided by lambda rms) to `depth` bits; bit d set: t_d = +1. The
/// expansion's decisions compare v with dyadic points exactly, so it is the cell of v on the grid of step 2^(1 - depth).
#[inline]
pub fn rand_encode(v: f64, depth: usize) -> u8 {
    if depth == 0 {
        return 0;
    }
    let half = (1u32 << (depth - 1)) as f64;
    let cell = ((v * half).floor() + half).clamp(0.0, 2.0 * half - 1.0) as usize;
    RAND_TABLES.1[depth][cell]
}
#[inline]
pub fn rand_value(p: u8, depth: usize) -> f64 {
    RAND_TABLES.0[depth][p as usize & ((1usize << depth) - 1)]
}

/// The most rises a block can have: one per randomised level.
pub const MAX_RISES: usize = 16;

/// Encode a block: positions to their final depth `maxd`, with the encoder scale (in units of the rms) chosen per block
/// from LAMS to minimise the sum over the block's rises of log tan^2 (any scale is sound: kappa is stored). Writes the
/// chosen code to `out` and, per rise, the decoded estimate's dot product with y and squared norm to `dc`.
pub fn rand_choose(y: &[f64], maxd: &[usize], rises: &[&[u8]], out: &mut [u8], tmp: &mut [u8], dc: &mut [(f64, f64)]) {
    let m = y.len();
    let nr = rises.len();
    assert!(nr <= MAX_RISES, "a block rises at {nr} levels; at most {MAX_RISES} are supported");
    let yn2: f64 = y.iter().map(|v| v * v).sum();
    let rms = (yn2 / m as f64).sqrt().max(1e-300);
    let mut best = f64::INFINITY;
    let value = &RAND_TABLES.0;
    for &lam in LAMS.iter() {
        for p in 0..m {
            tmp[p] = rand_encode(y[p] / (lam * rms), maxd[p]);
        }
        // every rise's sums in one pass over the positions, each summed in position order
        let mut dot = [0f64; MAX_RISES];
        let mut cn = [0f64; MAX_RISES];
        for p in 0..m {
            let (t, yp) = (tmp[p] as usize, y[p]);
            for k in 0..nr {
                let d = rises[k][p] as usize;
                let v = value[d][t & ((1 << d) - 1)];
                dot[k] += v * yp;
                cn[k] += v * v;
            }
        }
        let mut obj = 0.0;
        for k in 0..nr {
            obj += ((cn[k] * yn2 - dot[k] * dot[k]).max(1e-300) / (dot[k] * dot[k]).max(1e-300)).ln();
        }
        if obj < best {
            best = obj;
            out[..m].copy_from_slice(&tmp[..m]);
            for k in 0..nr {
                dc[k] = (dot[k], cn[k]);
            }
        }
    }
}

/// Mean tan^2 of the randomised code at each integer rate (simulated on Gaussian vectors), for the rate design.
pub fn rand_tan2() -> [f64; 9] {
    use rand::SeedableRng;
    use rand_distr::{Distribution, StandardNormal};
    let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(11);
    let m = 128;
    let mut out = [0f64; 9];
    let nv = 2000;
    for _ in 0..nv {
        let y: Vec<f64> = (0..m).map(|_| StandardNormal.sample(&mut rng)).collect();
        let rms = (y.iter().map(|v| v * v).sum::<f64>() / m as f64).sqrt();
        let yn = rms * (m as f64).sqrt();
        let mut pats = Vec::new();
        for fin in 5..9 {
            // a block whose final rate is `fin` is encoded for its rises 1..=fin
            let maxd = vec![fin; m];
            let deps: Vec<Vec<u8>> = (1..=fin).map(|b| vec![b as u8; m]).collect();
            let rises: Vec<&[u8]> = deps.iter().map(|v| v.as_slice()).collect();
            let mut pat = vec![0u8; m];
            let mut tmp = vec![0u8; m];
            let mut dc = [(0f64, 0f64); MAX_RISES];
            rand_choose(&y, &maxd, &rises, &mut pat, &mut tmp, &mut dc);
            pats.push(pat);
        }
        for b in 1..9 {
            let pat = &pats[b.max(5) - 5];
            let c: Vec<f64> = pat.iter().map(|&p| rand_value(p, b)).collect();
            let dot: f64 = c.iter().zip(&y).map(|(a, b)| a * b).sum();
            let cn = c.iter().map(|v| v * v).sum::<f64>().sqrt();
            let cs = dot / (cn * yn);
            out[b] += (1.0 - cs * cs) / (cs * cs) / nv as f64;
        }
    }
    out
}

// ---------------- plans ----------------

/// A field: a coordinate's (det) or a position's (rand) new bits at one level, packed at bit offset `off` of nibble
/// `unit`; `exp[k]` is the field's value for nibble value k.
#[derive(Clone, Copy, Debug)]
pub struct Field {
    pub widx: u16, // det: coordinate; rand: n + position
    pub nb: u8,
    pub unit: u16,
    pub off: u8,
    pub kind: FK,
    pub eid: u16, // the field's values by nibble value, in the shared ExpTab
}

/// Distinct expanded field codebooks: values by nibble value, and their extremes.
#[derive(Default)]
pub struct ExpTab {
    pub e: Vec<[f32; 16]>,
    pub lo: Vec<f32>,
    pub hi: Vec<f32>,
    /// the largest magnitude, max(|lo|, |hi|)
    pub amax: Vec<f32>,
    map: HashMap<[u32; 16], u16>,
}
impl ExpTab {
    pub fn id(&mut self, v: [f32; 16], nb: u8) -> u16 {
        let key = v.map(|x| x.to_bits());
        if let Some(&i) = self.map.get(&key) {
            return i;
        }
        let i = self.e.len() as u16;
        self.e.push(v);
        let (lo, hi) = (v.iter().cloned().fold(f32::INFINITY, f32::min), v.iter().cloned().fold(f32::NEG_INFINITY, f32::max));
        self.lo.push(lo);
        self.hi.push(hi);
        self.amax.push(hi.abs().max(lo.abs()));
        let _ = nb;
        self.map.insert(key, i);
        i
    }
}
#[derive(Clone, Copy, Debug)]
pub enum FK {
    Tree { to: u8 },
    Resid,
    Rand { d: u8 },
}

/// One part of a level: the deterministic code (j = None) or randomised block j. Fields in encoding order; units list
/// the fields of each nibble.
#[derive(Clone, Debug)]
pub struct Part {
    pub j: Option<usize>,
    pub fields: Vec<Field>,
    pub ufields: Vec<[u16; 4]>, // field indices of each unit (u16::MAX: none)
}
impl Part {
    pub fn units(&self) -> usize {
        self.ufields.len()
    }
    /// Pack fields of 1, 2 and 4 bits exactly into nibbles.
    /// `vals[i]`: field i's values by field value (2^nb entries).
    pub fn pack(j: Option<usize>, mut fields: Vec<Field>, vals: Vec<[f32; 16]>, et: &mut ExpTab) -> Part {
        let total: usize = fields.iter().map(|f| f.nb as usize).sum();
        assert!(total % 16 == 0, "a part has {total} bits");
        let mut by: [Vec<usize>; 5] = Default::default();
        for (i, f) in fields.iter().enumerate() {
            by[f.nb as usize].push(i);
        }
        assert!(by[3].is_empty());
        let mut ufields: Vec<Vec<u16>> = Vec::new();
        for &i in &by[4] {
            ufields.push(vec![i as u16]);
        }
        let (twos, ones) = (&by[2], &by[1]);
        let mut oi = 0;
        let mut k = 0;
        while k + 1 < twos.len() {
            ufields.push(vec![twos[k] as u16, twos[k + 1] as u16]);
            k += 2;
        }
        if k < twos.len() {
            ufields.push(vec![twos[k] as u16, ones[oi] as u16, ones[oi + 1] as u16]);
            oi += 2;
        }
        while oi < ones.len() {
            ufields.push(ones[oi..oi + 4].iter().map(|&x| x as u16).collect());
            oi += 4;
        }
        for (u, fs) in ufields.iter().enumerate() {
            let mut off = 0u8;
            for &fi in fs {
                let f = &mut fields[fi as usize];
                f.unit = u as u16;
                f.off = off;
                off += f.nb;
            }
            assert_eq!(off, 4);
        }
        for (f, v) in fields.iter_mut().zip(&vals) {
            let mask = (1usize << f.nb) - 1;
            f.eid = et.id(core::array::from_fn(|k| v[(k >> f.off) & mask]), f.nb);
        }
        let ufields: Vec<[u16; 4]> = ufields.iter().map(|v| core::array::from_fn(|i| if i < v.len() { v[i] } else { u16::MAX })).collect();
        // part_sums2 adds the units' table bytes (at most 255 each) in 16 bits
        // whole groups of 4 units: the centre tables (kern::centre_tab) hold units / 4 * 4 per part, the queries read
        // all of them (total % 16 == 0 and 4 bits per unit already imply it)
        assert!(ufields.len() % 4 == 0, "a part of {} units, not a multiple of 4", ufields.len());
        assert!(ufields.len() <= 257, "a part of {} units can overflow its 16-bit table sums; split it into parts of at most 257 units", ufields.len());
        Part { j, fields, ufields }
    }
}

pub struct LevelPlan {
    pub parts: Vec<Part>,
    pub units: usize,
    pub srows: usize, // scalar nibble rows
}

pub struct GroupPlan2 {
    pub sig: Vec<f32>,
    pub lamsum: f32,
    pub d: Vec<Vec<f32>>,
    pub pconst: [f32; NDL_MAX],
    pub kmin: [i32; NDL_MAX],
    pub ntab: [[f32; 16]; NDL_MAX],
    pub dt: Vec<f32>,
    pub ridx: Vec<u16>,
    pub nb: [usize; J],
    pub boff: [usize; J + 1],
    pub ypredw: [f32; J],
    pub ytab: Vec<[f32; 256]>,
    /// per randomised level: the bound's constant for this group's coded blocks there (`tail`)
    pub csgl: Vec<f32>,
    /// ytab[c] = yhl[1][c >> 4] * yhl[0][c & 15] in f32, so a code is decoded with two 16-entry permutes
    pub yhl: [[[f32; 16]; 2]; J],
    pub rates: Vec<[f64; J]>,
    pub thchg: Vec<Vec<usize>>,
    /// per randomised level, bit j: block j's first rise (its sum starts from 0 there)
    pub fresh: Vec<u32>,
    pub ttab: Vec<[[f32; 16]; J]>,
    pub ktab: Vec<[[f32; 256]; J]>,
    /// 8-bit kappa codes: ktab[c] = khl[1][c >> 4] * khl[0][c & 15] in f32 (4-bit codes read ktab[..16])
    pub khl: Vec<[[[f32; 16]; 2]; J]>,
    pub kstep: Vec<[f64; J]>, // kappa code steps per octave, per rise
    /// per randomised level and block, a decoded kappa's relative rounding bound from its grid (`kdmx_of`)
    pub kdmx: Vec<[f32; J]>,
    pub kbits: Vec<[u8; J]>,  // kappa code bits (4 or 8), per rise
    pub rrow: Vec<Vec<usize>>, // per rand level, per rising block (thchg order): first scalar row of that rise
    pub ystep: [f64; J],
    pub rdepth: Vec<Vec<u8>>,   // per rand level, per position: depth
    pub levels: Vec<LevelPlan>,
    pub e_inv: f64,
    pub v8t: Vec<i8>,  // row c = basis vector c (int8)
    pub vsc: Vec<f64>, // scale of basis vector c
    pub vinv: Vec<f64>, // V_q^-1 (build only)
    pub vq: Vec<f64>,   // V_q row-major n x n (build only)
    pub cal: Option<CalIn>, // the calibration the scalar grids were set from (none for a group with no items)
}

/// The scalar grids' calibration: the deterministic norm codes' offsets, the |y| grids (start and steps per octave in
/// log2), the tan(phi) levels, and the kappa grids (start, steps per octave, bits) per randomised level and block.
#[derive(Clone, Debug)]
pub struct CalIn {
    pub kmin: [i32; NDL_MAX],
    pub y0: [f64; J],
    pub ys: [f64; J],
    pub tq: Vec<[[f32; 15]; J]>,
    pub k0: Vec<[f64; J]>,
    pub ks: Vec<[f64; J]>,
    pub kb: Vec<[u8; J]>,
}

fn rate_depth(r: f64, k: usize, nb: usize) -> u8 {
    if r < 1.0 {
        if k < derive::bits_of(r, nb, QUANTUM) { 1 } else { 0 }
    } else {
        r as u8
    }
}

/// Inverse of a row-major n x n matrix by Gauss-Jordan elimination with partial pivoting.
fn gauss_jordan_inverse(a: &[f64], n: usize) -> Vec<f64> {
    let w = 2 * n;
    let mut m = vec![0f64; n * w];
    for i in 0..n {
        m[i * w..i * w + n].copy_from_slice(&a[i * n..(i + 1) * n]);
        m[i * w + n + i] = 1.0;
    }
    for col in 0..n {
        let piv = (col..n).max_by(|&p, &q| m[p * w + col].abs().partial_cmp(&m[q * w + col].abs()).unwrap()).unwrap();
        assert!(m[piv * w + col].abs() > 1e-300, "the int8 basis is singular; refit the index");
        if piv != col {
            for k in 0..w {
                m.swap(piv * w + k, col * w + k);
            }
        }
        let inv = 1.0 / m[col * w + col];
        for k in 0..w {
            m[col * w + k] *= inv;
        }
        let prow: Vec<f64> = m[col * w..(col + 1) * w].to_vec();
        for r in 0..n {
            let f = m[r * w + col];
            if r != col && f != 0.0 {
                for (x, &p) in m[r * w..(r + 1) * w].iter_mut().zip(&prow) {
                    *x -= f * p;
                }
            }
        }
    }
    (0..n * n).map(|i| m[(i / n) * w + n + i % n]).collect()
}

/// The int8 basis: one scale per basis vector (column); row c of `v8t` is basis vector c in int8, `vsc[c]` its scale.
pub fn int8_basis(v: &[f32], n: usize) -> (Vec<i8>, Vec<f64>) {
    int8_basis_cols(v, n, n)
}

/// `int8_basis` of the m basis vectors that are the columns of `v` (n x m, row-major): m rows of n int8 values.
pub fn int8_basis_cols(v: &[f32], n: usize, m: usize) -> (Vec<i8>, Vec<f64>) {
    let mut vsc = vec![0f64; m];
    let mut v8t = vec![0i8; m * n];
    for c in 0..m {
        let mx = (0..n).map(|i| (v[i * m + c] as f64).abs()).fold(0.0, f64::max);
        vsc[c] = mx / 127.0;
        for i in 0..n {
            v8t[c * n + i] = (v[i * m + c] as f64 / vsc[c]).round().clamp(-127.0, 127.0) as i8;
        }
    }
    (v8t, vsc)
}

/// The int8 basis and its inverse by Newton-Schulz, started from the transpose when the basis is near orthogonal and
/// from a Gauss-Jordan inverse otherwise (the dual basis); also the basis as f64 and a bound on the inverse's defect.
fn quant_basis(v: &[f32], n: usize) -> (Vec<i8>, Vec<f64>, Vec<f64>, Vec<f64>, f64) {
    let (v8t, vsc) = int8_basis(v, n);
    let mut vq = vec![0f64; n * n];
    for i in 0..n {
        for c in 0..n {
            vq[i * n + c] = v8t[c * n + i] as f64 * vsc[c];
        }
    }
    // X = V_q^T, X <- X (2I - V_q X)
    let mut x = vec![0f64; n * n];
    for i in 0..n {
        for c in 0..n {
            x[c * n + i] = vq[i * n + c];
        }
    }
    let mm = |a: &[f64], b: &[f64], out: &mut [f64]| unsafe {
        matrixmultiply::dgemm(n, n, n, 1.0, a.as_ptr(), n as isize, 1, b.as_ptr(), n as isize, 1, 0.0, out.as_mut_ptr(), n as isize, 1);
    };
    let mut t = vec![0f64; n * n];
    let mut t2 = vec![0f64; n * n];
    let defect = |t: &[f64]| -> f64 {
        let mut s = 0.0;
        for i in 0..n {
            for k in 0..n {
                let e = t[i * n + k] - if i == k { 1.0 } else { 0.0 };
                s += e * e;
            }
        }
        s.sqrt()
    };
    mm(&vq, &x, &mut t);
    if defect(&t) > 0.5 {
        x = gauss_jordan_inverse(&vq, n);
    }
    for _ in 0..8 {
        mm(&vq, &x, &mut t);
        if defect(&t) < 1e-13 {
            break;
        }
        for i in 0..n {
            for k in 0..n {
                t[i * n + k] = if i == k { 2.0 } else { 0.0 } - t[i * n + k];
            }
        }
        mm(&x, &t, &mut t2);
        std::mem::swap(&mut x, &mut t2);
    }
    mm(&vq, &x, &mut t);
    let e_inv = defect(&t) * (1.0 + 1e-6) + 1e-12;
    (v8t, vsc, x, vq, e_inv)
}

/// Per randomised level and block, the relative rounding bound of a kappa decoded from its grid of `kstep` steps per
/// octave (eta / (1 - eta), eta = `eta_steps`) plus 1e-6, as the reader's bounds take it.
fn kdmx_of(kstep: &[[f64; J]]) -> Vec<[f32; J]> {
    kstep.iter().map(|r| std::array::from_fn(|j| {
        let e = eta_steps(r[j]);
        (e / (1.0 - e) + 1e-6) as f32
    })).collect()
}

impl GroupPlan2 {
    fn new(p: &Params, prof: &[f64], g: usize, dt_: &DetTab, et: &mut ExpTab, tof: &dyn Fn(f64) -> f64, design_c: Option<&[f64]>) -> GroupPlan2 {
        let m = &p.meta;
        let n = m.n;
        let lam = &p.lam[g * n..(g + 1) * n];
        let pq = &prof[g * n..(g + 1) * n];
        let sig: Vec<f32> = lam.iter().map(|&l| l.sqrt() as f32).collect();
        // the item scale divides |r|^2 by its group mean, which is the sum of the coordinates' variances only in an
        // orthogonal basis
        let lamsum = p.r2.as_ref().map_or(lam.iter().sum::<f64>(), |r| r[g]) as f32;
        let (moves, states) = det_alloc_tree(lam, pq, dt_, &m.dlv);
        let ndl = m.dlv.len();
        let gc = |l: usize, c: usize| -> f64 {
            let s = states[l][c];
            dt_.d[s.0 as usize][s.1 as usize]
        };
        let (d, pc) = det_weights(lam, pq, &states, dt_, lamsum as f64);
        let mut pconst = [0f32; NDL_MAX];
        pconst[..ndl].copy_from_slice(&pc);
        // randomised design on the fitted final distortion
        let lres: Vec<f64> = (0..n).map(|c| lam[c] * gc(ndl - 1, c)).collect();
        let dt: Vec<f32> = (0..n).map(|c| (((lres[c] + 1e-10) / (pq[c] + 1e-10)).powf(0.25)) as f32).collect();
        let ai: Vec<f64> = (0..n).map(|c| (lres[c] * pq[c]).sqrt()).collect();
        let mut order: Vec<usize> = (0..n).collect();
        order.sort_by(|&a, &b| ai[b].partial_cmp(&ai[a]).unwrap());
        let ridx: Vec<u16> = order.iter().map(|&c| c as u16).collect();
        let mut nb = [0; J];
        let mut boff = [0; J + 1];
        for j in 0..J {
            boff[j] = m.bounds[j];
            nb[j] = m.bounds[j + 1] - m.bounds[j];
        }
        boff[J] = n;
        let sj: Vec<f64> = (0..J).map(|j| order[boff[j]..boff[j + 1]].iter().map(|&c| ai[c]).sum()).collect();
        let budgets: Vec<usize> = m.rlv.iter().map(|&b| 8 * (b - m.dlv[ndl - 1])).collect();
        let rv = match design_c {
            Some(cs) => derive::design_by(&sj, &nb, &budgets, &|set| cs[set as usize], tof, QUANTUM),
            None => derive::design(&sj, &nb, &budgets, m.csg, tof, QUANTUM),
        };
        let rates: Vec<[f64; J]> = rv.iter().map(|r| core::array::from_fn(|j| r[j])).collect();
        let nr = rates.len();
        let mut ypredw = [0f32; J];
        for j in 0..J {
            let s: f64 = (boff[j]..boff[j + 1]).map(|pp| {
                let c = ridx[pp] as usize;
                lres[c] / (dt[c] as f64).powi(2)
            }).sum();
            ypredw[j] = (s.max(1e-30) / lamsum as f64).sqrt() as f32;
        }
        // levels: deterministic parts
        let mut levels = det_levels(&moves, dt_, et);
        let mut thchg = vec![Vec::new(); nr];
        let mut rdepth = vec![vec![0u8; n]; nr];
        for lr in 0..nr {
            let mut parts = Vec::new();
            for j in 0..J {
                let ro = if lr == 0 { 0.0 } else { rates[lr - 1][j] };
                let rn = rates[lr][j];
                let mut fields = Vec::new();
                let mut vals = Vec::new();
                for k in 0..nb[j] {
                    let pos = boff[j] + k;
                    let bo = rate_depth(ro, k, nb[j]) as usize;
                    let bn = rate_depth(rn, k, nb[j]) as usize;
                    rdepth[lr][pos] = bn as u8;
                    for dd in bo..bn {
                        let dl = 0.5f32.powi(dd as i32 + 1);
                        let mut exp = [0f32; 16];
                        exp[0] = -dl;
                        exp[1] = dl;
                        fields.push(Field { widx: (n + pos) as u16, nb: 1, unit: 0, off: 0, kind: FK::Rand { d: dd as u8 }, eid: 0 });
                        vals.push(exp);
                    }
                }
                if rn > ro {
                    thchg[lr].push(j);
                    assert!(!fields.is_empty(), "rise of block {j} at rand level {lr} without bits");
                    parts.push(Part::pack(Some(j), fields, vals, et));
                }
            }
            let units = parts.iter().map(|p| p.units()).sum();
            levels.push(LevelPlan { parts, units, srows: 0 });
        }
        let fresh = (0..nr).map(|lr| thchg[lr].iter().filter(|&&j| !thchg[..lr].iter().any(|t| t.contains(&j))).fold(0u32, |m, &j| m | 1 << j)).collect();
        let (v8t, vsc, vinv, vq, e_inv) = (Vec::new(), Vec::new(), Vec::new(), Vec::new(), 0.0);
        let mut gp = GroupPlan2 {
            sig,
            lamsum,
            d,
            pconst,
            kmin: [0; NDL_MAX],
            ntab: [[0.0; 16]; NDL_MAX],
            dt,
            ridx,
            nb,
            boff,
            ypredw,
            ytab: vec![[0.0; 256]; J],
            csgl: vec![p.meta.csg as f32; nr],
            yhl: [[[0.0; 16]; 2]; J],
            ystep: [256.0; J],
            rates,
            thchg,
            fresh,
            ttab: vec![[[0.0; 16]; J]; nr],
            ktab: vec![[[0.0; 256]; J]; nr],
            khl: vec![[[[0.0; 16]; 2]; J]; nr],
            kstep: vec![[256.0; J]; nr],
            kdmx: kdmx_of(&vec![[256.0; J]; nr]),
            kbits: vec![[8; J]; nr],
            rrow: Vec::new(),
            rdepth,
            levels,
            e_inv,
            v8t,
            vsc,
            vinv,
            vq,
            cal: None,
        };
        gp.set_rows();
        gp
    }
    /// Scalar rows of each randomised level: |y| (2 rows per block) at the first, then per rise kappa (1 or 2 rows)
    /// and tan(phi) (1 row).
    pub fn set_rows(&mut self) {
        let nr = self.rates.len();
        let ndl = self.levels.len() - nr;
        self.rrow = vec![Vec::new(); nr];
        for lr in 0..nr {
            let mut r = if lr == 0 { 2 * J } else { 0 };
            for &j in &self.thchg[lr] {
                self.rrow[lr].push(r);
                r += self.kbits[lr][j] as usize / 4 + 1;
            }
            self.levels[ndl + lr].srows = r;
        }
    }
    /// Scalar code tables from calibration: deterministic norms (offset), |y| and kappa (geometric grids with an
    /// origin and a step per octave), tan(phi) (15 values, rounded up to).
    pub fn set_calibration(&mut self, cal: CalIn) {
        let CalIn { kmin, y0, ys, tq, k0, ks, kb } = cal.clone();
        self.cal = Some(cal);
        self.kmin = kmin;
        for l in 0..self.levels.len() - self.rates.len() {
            self.ntab[l] = norm_grid(kmin[l]);
        }
        for j in 0..J {
            self.ystep[j] = ys[j];
            for x in 0..16 {
                self.yhl[j][0][x] = 2f64.powf(x as f64 / ys[j]) as f32;
                self.yhl[j][1][x] = 2f64.powf(y0[j] + (16 * x) as f64 / ys[j]) as f32;
            }
            for c in 0..256 {
                self.ytab[j][c] = self.yhl[j][1][c >> 4] * self.yhl[j][0][c & 15];
            }
        }
        for lr in 0..tq.len() {
            for j in 0..J {
                for c in 0..15 {
                    self.ttab[lr][j][c] = tq[lr][j][c];
                }
                self.kstep[lr][j] = ks[lr][j];
                if kb[lr][j] == 8 {
                    for x in 0..16 {
                        self.khl[lr][j][0][x] = 2f64.powf(x as f64 / ks[lr][j]) as f32;
                        self.khl[lr][j][1][x] = 2f64.powf(k0[lr][j] + (16 * x) as f64 / ks[lr][j]) as f32;
                    }
                    for c in 0..256 {
                        self.ktab[lr][j][c] = self.khl[lr][j][1][c >> 4] * self.khl[lr][j][0][c & 15];
                    }
                } else {
                    for c in 0..256 {
                        self.ktab[lr][j][c] = 2f64.powf(k0[lr][j] + c as f64 / ks[lr][j]) as f32;
                    }
                }
            }
        }
        // the kappa bounds follow the grids set here
        self.kdmx = kdmx_of(&self.kstep);
        self.kbits = kb;
        self.set_rows();
    }
}

/// `k` values that round up the samples `v` at or below their `top` quantile with the least mean square ratio of the
/// rounded value to the sample, the largest being that quantile (the rest escape): dynamic programming over up to
/// 1,024 candidate values at quantiles of `v`.
pub fn roundup_levels(v: &mut Vec<f64>, k: usize, top: f64) -> Vec<f64> {
    v.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let hi = quantile(v, top);
    let xs: Vec<f64> = v.iter().copied().filter(|&x| x <= hi && x > 0.0).collect();
    let m = xs.len().min(1024);
    if m < k {
        return (0..k).map(|c| quantile(v, top * (c + 1) as f64 / k as f64)).collect();
    }
    // candidate b is the largest sample of the b-th of m equal-count runs; prefix sums of 1/x^2 and counts by candidate
    let ends: Vec<usize> = (1..=m).map(|b| b * xs.len() / m).collect();
    let mut cand: Vec<f64> = ends.iter().map(|&e| xs[e - 1]).collect();
    cand[m - 1] = hi;
    let mut pinv = vec![0f64; m + 1];
    let mut cnt = vec![0f64; m + 1];
    for b in 0..m {
        let a = if b == 0 { 0 } else { ends[b - 1] };
        pinv[b + 1] = pinv[b] + xs[a..ends[b]].iter().map(|x| 1.0 / (x * x)).sum::<f64>();
        cnt[b + 1] = ends[b] as f64;
    }
    // cost of rounding the samples of runs a..=b (a = 0: from the bottom) up to cand[b]
    let cost = |a: usize, b: usize| cand[b] * cand[b] * (pinv[b + 1] - pinv[a]) - (cnt[b + 1] - cnt[a]);
    let mut f: Vec<f64> = (0..m).map(|b| cost(0, b)).collect();
    let mut from = vec![vec![usize::MAX; m]; k];
    for l in 1..k {
        let mut g = vec![f64::INFINITY; m];
        for b in l..m {
            for a in l - 1..b {
                let c = f[a] + cost(a + 1, b);
                if c < g[b] {
                    g[b] = c;
                    from[l][b] = a;
                }
            }
        }
        f = g;
    }
    let mut out = vec![0f64; k];
    let mut b = m - 1;
    for l in (0..k).rev() {
        out[l] = cand[b];
        if l > 0 {
            b = from[l][b];
        }
    }
    out
}

#[cfg(test)]
mod rand_code_tests {
    use super::*;

    /// The greedy expansion and its decoder as first written: one decision per bit against the running estimate.
    fn greedy(v: f64, depth: usize) -> u8 {
        let (mut c, mut p) = (0.0, 0u8);
        for d in 0..depth {
            let dl = 0.5f64.powi(d as i32 + 1);
            if v - c >= 0.0 {
                p |= 1 << d;
                c += dl;
            } else {
                c -= dl;
            }
        }
        p
    }
    fn value(p: u8, depth: usize) -> f64 {
        (0..depth).map(|d| if p >> d & 1 == 1 { 0.5f64.powi(d as i32 + 1) } else { -0.5f64.powi(d as i32 + 1) }).sum()
    }

    #[test]
    fn tables_match_the_greedy_expansion() {
        let mut vs: Vec<f64> = (-3000..=3000).map(|i| i as f64 / 1024.0).collect();
        // every cell edge at every depth, and the values either side of it
        for d in 1..=8 {
            for k in -(1i64 << d)..=(1i64 << d) {
                let e = k as f64 / (1u64 << (d - 1)) as f64;
                vs.extend([e, e.next_down(), e.next_up()]);
            }
        }
        vs.extend([f64::INFINITY, f64::NEG_INFINITY, f64::NAN, 1e300, -1e300, 0.0, -0.0]);
        for &v in &vs {
            for d in 0..=8 {
                let p = greedy(v, d);
                assert_eq!(rand_encode(v, d), p, "v {v} depth {d}");
                for e in 0..=d {
                    assert_eq!(rand_value(p, e).to_bits(), value(p, e).to_bits(), "prefix {e} of v {v} depth {d}");
                }
            }
        }
    }
}

#[cfg(test)]
mod roundup_tests {
    use super::*;
    #[test]
    fn optimal_levels_round_up_no_worse_than_equal_mass_quantiles() {
        use rand::SeedableRng;
        use rand_distr::{Distribution, LogNormal};
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(5);
        let d = LogNormal::new(-1.0, 0.25).unwrap();
        let mut v: Vec<f64> = (0..20_000).map(|_| d.sample(&mut rng)).collect();
        let lv = roundup_levels(&mut v, 15, 0.998);
        assert!(lv.windows(2).all(|w| w[0] < w[1]) && lv[14] == quantile(&mut v, 0.998));
        let q: Vec<f64> = (0..15).map(|c| quantile(&mut v, 0.002 + 0.996 * c as f64 / 14.0)).collect();
        let ex = |l: &[f64]| v.iter().filter(|&&x| x <= l[14]).map(|&x| (l[l.partition_point(|&y| y < x)] / x).powi(2) - 1.0).sum::<f64>();
        assert!(ex(&lv) < 0.8 * ex(&q), "{} {}", ex(&lv), ex(&q));
    }
}

/// largest relative error of a kappa decoded from its nearest code on a grid of `steps` per octave, with f32 slack
/// A deterministic level's stored-norm grid from its offset `kmin` (`CalIn::kmin`): code c < 15 decodes to
/// 2^((OFF[c] + kmin) / 16) times the item's predicted norm; code 15 is an escape (0 here). A group's
/// (`GroupPlan2::set_calibration`) and the centres' code's (`ccode`).
pub fn norm_grid(kmin: i32) -> [f32; 16] {
    let mut t = [0f32; 16];
    for c in 0..15 {
        t[c] = 2f64.powf((OFF[c] + kmin) as f64 / 16.0) as f32;
    }
    t
}

/// The quantile of the items' raw grid positions a level's norm grid starts at (`norm_kmin`).
pub const NORM_GRID_Q: f64 = 0.003;

/// A level's norm grid offset from the calibration items' raw grid positions (`encode_det`'s kpool): their
/// `NORM_GRID_Q` quantile, rounded down. Positions that are not finite (an item predicted a zero norm) are left out,
/// and the offset is kept within +-2^20 (none at all: 0), so that OFF[c] + kmin cannot overflow.
pub fn norm_kmin(pool: &mut Vec<f64>) -> i32 {
    pool.retain(|x| x.is_finite());
    if pool.is_empty() {
        return 0;
    }
    quantile(pool, NORM_GRID_Q).floor().clamp(-1048576.0, 1048576.0) as i32
}

pub fn eta_steps(steps: f64) -> f64 {
    2f64.powf(0.5 / steps) * (1.0 + 1e-6) - 1.0
}

// ---------------- the index ----------------

#[derive(Clone)]
pub struct Meta2 {
    pub n: usize,
    pub dlv: Vec<usize>,
    pub rlv: Vec<usize>,
    /// The randomised levels' constants are for an index of 2^npow items (all rows, whatever any viewer sees, rounded
    /// up, unless `--nguar` gave N). Every result carries it; a result cache must not mix constants inside one result
    /// and must drop its results when npow rises (a fall is safe). The budget is one-sided, so a result is valid for
    /// its own (query, threshold) or its own k-NN query only: reusing an item's intervals for another threshold, or a
    /// threshold's intervals for a later k-NN query, needs the two-sided budget (ln(1/delta) larger by ln 2).
    pub npow: u32,
    /// Threshold queries decide at deterministic level l only when bit l is set (`BuildOptions::ddec`, set when the
    /// index is built or opened; not stored), unless the query's plan gives its own (`q::Plan::ddec`); a level that
    /// does not decide still reads its codes and advances the sums.
    pub ddec: u32,
}
impl Meta2 {
    /// The number of deterministic levels (at most NDL_MAX).
    #[inline]
    pub fn ndl(&self) -> usize {
        self.dlv.len()
    }
    pub fn nl(&self) -> usize {
        self.dlv.len() + self.rlv.len()
    }
    /// The leading deterministic levels the integer kernel decides: those ending at most DET_UNITS_MAX / 2 bytes in,
    /// the most its 16-bit sums hold. Deterministic levels past them are decided on the float path.
    #[inline]
    pub fn nint(&self) -> usize {
        self.dlv.iter().take_while(|&&b| 2 * b <= kern::DET_UNITS_MAX).count()
    }
    pub fn level_bytes(&self, l: usize) -> usize {
        if l < self.ndl() { self.dlv[l] } else { self.rlv[l - self.ndl()] }
    }
}

#[derive(Clone)]
pub struct Cl2 {
    pub g: usize,
    pub r0: usize,
    pub r1: usize,
    pub nblk: usize,
    pub mn: f64,
    pub mn32: f32,
    pub mhat: Arc<Vec<f64>>,
    pub mv32: Arc<Vec<f32>>, // V_q^T m
    pub wmr: Arc<Vec<f32>>,  // R_j (mv*dt) by position
    pub bm: [f64; NDL_MAX],
    pub b2: [f64; J],
    pub l1m: [f32; J + 1], // |wm| sums: det, then per block
    pub btot: f64,
    pub mvn: f64,
    pub rmax: f64,
    pub kx: f64,         // the largest clamp excess of a key in the cluster (`da`)
    pub numax: f64,      // norm sort: the largest |z|, the grid of the stored codes (nu = numax code / 65535)
    pub bmin: f64,       // norm sort: bounds of m.r over the cluster
    pub bmax: f64,
}

#[repr(C, align(64))]
#[derive(Clone, Copy)]
struct Line([u16; 32]);

/// f16 values starting on a cache line, so that rows of a multiple of 32 values each start on one (a row that does not
/// costs a scan about a third more).
#[derive(Default)]
pub struct F16Rows {
    lines: Vec<Line>,
    len: usize,
}
impl F16Rows {
    pub fn zeroed(len: usize) -> F16Rows {
        F16Rows { lines: vec![Line([0; 32]); (len + 31) / 32], len }
    }
}
impl std::ops::Deref for F16Rows {
    type Target = [u16];
    fn deref(&self) -> &[u16] {
        unsafe { std::slice::from_raw_parts(self.lines.as_ptr() as *const u16, self.len) }
    }
}
impl std::ops::DerefMut for F16Rows {
    fn deref_mut(&mut self) -> &mut [u16] {
        unsafe { std::slice::from_raw_parts_mut(self.lines.as_mut_ptr() as *mut u16, self.len) }
    }
}

/// Full vectors: `Real` holds them in index row order (a copy the build fills, or the saved index's file), so a scan of
/// the rows in order reads memory in order. A compacted index shares its parent's copy (through `Index2::vrow`) or holds
/// its own.
pub enum Full2 {
    Real { rows: Arc<disk::Rows> },
    Synth(q::Synth2),
}

/// Escaped scalars, (level, slot, row) -> value: det norm (slot 0), yh (1 + j), kappa (8 + j), tan (16 + j). Sorted by
/// row, then level and slot, with the first entry of every 32 rows, so a lookup searches the few entries of its block.
#[derive(Clone, Default)]
pub struct Esc {
    key: Vec<u64>,
    val: Vec<f32>,
    blk: Vec<u32>,
}
impl Esc {
    #[inline(always)]
    fn pack(l: u8, slot: u8, row: u32) -> u64 {
        (row as u64) << 16 | (l as u64) << 8 | slot as u64
    }
    pub fn bytes(&self) -> usize {
        self.key.len() * 12 + self.blk.len() * 4
    }
    pub fn iter(&self) -> impl Iterator<Item = ((u8, u8, u32), f32)> + '_ {
        self.key.iter().zip(&self.val).map(|(&k, &v)| (((k >> 8) as u8, k as u8, (k >> 16) as u32), v))
    }
    /// The value of an escape the codes say is there.
    #[inline]
    pub fn get(&self, l: u8, slot: u8, row: u32) -> f32 {
        let b = row as usize >> 5;
        let (lo, hi) = (self.blk[b] as usize, self.blk[b + 1] as usize);
        let k = Self::pack(l, slot, row);
        let i = lo + self.key[lo..hi].partition_point(|&x| x < k);
        assert!(i < hi && self.key[i] == k, "no escape for level {l} slot {slot} row {row}");
        self.val[i]
    }
}
impl FromIterator<((u8, u8, u32), f32)> for Esc {
    fn from_iter<I: IntoIterator<Item = ((u8, u8, u32), f32)>>(it: I) -> Self {
        let mut e: Vec<(u64, f32)> = it.into_iter().map(|((l, s, r), v)| (Esc::pack(l, s, r), v)).collect();
        e.sort_unstable_by_key(|x| x.0);
        let key: Vec<u64> = e.iter().map(|x| x.0).collect();
        let nb = key.last().map_or(0, |&k| (k >> 21) as usize + 1);
        let blk = (0..=nb).map(|b| key.partition_point(|&k| (k >> 21) < b as u64) as u32).collect();
        Esc { key, val: e.iter().map(|x| x.1).collect(), blk }
    }
}

/// Rows of a rotation's f32 copy per packed panel (`Rots32::p`).
pub const ROT_PANEL: usize = 32;

/// The query side's rotations of the randomised blocks: each block's Haar matrix R_j (f64, regenerated from the seed,
/// `plans`) rounded to f32, and per block the allowance its use costs (`theory/03-randomised.md` Proposition 3.25, the
/// rotations track's E1). Every item is encoded against R_j itself (the build rule: the codeword, kappa and tan phi are
/// functions of R_j y alone); a query rotates its weights by the copy R~_j, in f64 sums of the widened f32 entries
/// (`q::rot_block`), and the levels add to the f32-cast slot `CQ2::ewj` the term `slot[j] * ||x_j||` per (group,
/// block), x_j the query's block weights (`Rot2::ewr`). Derivation, per unit of kappa, with o the codeword (|o_p| <= 1),
/// x~ the computed product, N = R~_j - R_j:
///
///   |sum_p o_p (x~ - R_j x_j)_p| <= ||x~ - R_j x_j||_1 <= sqrt(n_j) (||N x_j|| + ||x~ - R~_j x_j||)
///                                <= sqrt(n_j) (rho_j + eta_j) ||x_j||,
///
/// with rho_j = ||N||_F >= ||N||_2 (computed from the two matrices; |N_ik| <= 2^-24 |R_ik| gives rho_j <= 2^-24
/// sqrt(n_j), the referee's item 7) and eta_j = gamma_{n_j} ||R~_j||_F, gamma_m = m u / (1 - m u), u = 2^-53, the bound
/// of any order of f64 sums of m products (each row: gamma_m sum_k |R~_ik x_k|; over rows by Cauchy-Schwarz). The term
/// is against ||x_j||, not ||x_j - alpha m_j||: the stored rotated centres (`Cl2::wmr`, `l1m`, the centre tables) were
/// computed with R_j (the referee's item 5). Both norms are rounded up (factors 1 + 1e-6). The slot is per unit of the
/// true kappa: the levels multiply it by the decoded kappa times 1 + dmxj and the half-width by 1 + 1e-6, which covers
/// the referee's item 1 (the factor 1 + dk_j = 1 + dmxj + 16u). The product sums in f64 (item 3: eta_j about 1e-12 of
/// ||x_j||). As a share of the random half-width c sd this is the referee's item 7 (rho_j <= 2^-24 sqrt(n_j): 0.07% at
/// depth 8, n_j = 768) times sqrt(n_j)/||o|| (2 to 4, item 2) and ||x_j||/||x_j - alpha m_j||: about 0.1 to 0.3% at
/// depth 8 and 0.001% at depth 1, at the rms tan phi.
pub struct Rots32 {
    /// Per block, R_j rounded to nearest f32 and packed for the products (`q::rot_rows`): its rows in panels of
    /// `ROT_PANEL` (the last panel the rows left), each panel column by column, so that a product reads each panel's
    /// columns in turn, contiguous. Entry (a, k) of block j is at `p[j][a0 * n_j + k * w + a - a0]`, a0 = a - a %
    /// ROT_PANEL the panel's first row and w its width (`Rots32::get`).
    pub p: Vec<Vec<f32>>,
    /// rho_j >= ||R~_j - R_j||_2 (its Frobenius norm)
    pub rho: [f64; J],
    /// sqrt(n_j) (rho_j + eta_j): the slot's allowance per unit of ||x_j||
    pub slot: [f64; J],
}

impl Rots32 {
    pub fn new(rots: &[Vec<f64>]) -> Rots32 {
        let up = 1.0 + 1e-6;
        let u = f64::EPSILON / 2.0;
        let mut out = Rots32 { p: Vec::with_capacity(J), rho: [0.0; J], slot: [0.0; J] };
        for (j, r) in rots.iter().enumerate() {
            let m = (r.len() as f64).sqrt().round() as usize;
            assert_eq!(m * m, r.len(), "a rotation that is not square");
            let r32: Vec<f32> = r.iter().map(|&x| x as f32).collect();
            // the differences are exact (f32(x) and x within a factor 2); the sums carry far less than 1e-6
            let rho = r32.iter().zip(r).map(|(&a, &b)| (a as f64 - b).powi(2)).sum::<f64>().sqrt() * up;
            let fro = r32.iter().map(|&a| (a as f64).powi(2)).sum::<f64>().sqrt() * up;
            let gamma = m as f64 * u / (1.0 - m as f64 * u);
            out.rho[j] = rho;
            out.slot[j] = (m as f64).sqrt() * (rho + gamma * fro) * up;
            let mut p = vec![0f32; m * m];
            for a0 in (0..m).step_by(ROT_PANEL) {
                let w = ROT_PANEL.min(m - a0);
                for k in 0..m {
                    for a in a0..a0 + w {
                        p[a0 * m + k * w + a - a0] = r32[a * m + k];
                    }
                }
            }
            out.p.push(p);
        }
        out
    }

    /// n_j, block j's size.
    pub fn n(&self, j: usize) -> usize {
        (self.p[j].len() as f64).sqrt().round() as usize
    }

    /// Entry (a, k) of block j's f32 copy, row a and column k.
    pub fn get(&self, j: usize, a: usize, k: usize) -> f32 {
        let m = self.n(j);
        let a0 = a - a % ROT_PANEL;
        self.p[j][a0 * m + k * ROT_PANEL.min(m - a0) + a - a0]
    }

    /// A line for the open's log: the copy's bytes and each block's size, rho and slot.
    pub fn describe(&self) -> String {
        let bytes: usize = self.p.iter().map(|r| 4 * r.len()).sum();
        let blocks: Vec<String> = (0..self.p.len()).map(|j| format!("{} rho {:.2e} slot {:.2e}", self.n(j), self.rho[j], self.slot[j])).collect();
        format!("rotations: the f32 copy, {:.2} MB (the f64 matrices dropped); blocks {}", bytes as f64 / 1e6, blocks.join(", "))
    }
}

/// The query-independent parts that do not depend on which rows a cluster holds are shared (Arc) with the indexes
/// compacted from this one (`Index2::compact`).
pub struct Index2 {
    pub meta: Meta2,
    pub groups: Arc<Vec<GroupPlan2>>,
    pub codes: Arc<DetTab>,
    pub etab: Arc<ExpTab>,
    pub cl: Vec<Cl2>,
    /// The stored centres (K x n), whose values are f32: q.m reads them widened (`Index2::qm`).
    pub centres32: Arc<Vec<f32>>,
    /// The rotations the queries read (`Rots32`); no query reads the f64 matrices, which only the build encodes with,
    /// so an open derives this copy and drops them (their hash is in `plan_h`).
    pub rots32: Arc<Rots32>,
    /// `plan_hash`, taken when the index was assembled, while the f64 rotations it covers were at hand.
    pub plan_h: u64,
    pub anchors: Arc<Vec<f64>>,
    /// The anchors rounded to f32, for the search of a query's nearest (whose beta is then taken from `anchors`).
    pub anchors32: Arc<Vec<f32>>,
    /// nanch x k: anchor a . (cluster c's centre direction) at [a * k + c], as dot64 gives it; query-independent.
    pub apm: Arc<Vec<f64>>,
    // nanch x k: cluster c's largest and smallest x . anchor a at [a * k + c], rounded outward; on the heap after a
    // build, mapped from hi.bin and lo.bin after an open (so an open reads none of it)
    pub hi: Arc<Arr<f32>>,
    pub lo: Arc<Arr<f32>>,
    pub nanch: usize,
    /// Anchor a is cluster a's centre direction, one per cluster (the support table built without the fit's
    /// anchors.npy): the planner may then find a query's anchor among the clusters it visits, or from its q.m. With
    /// other anchors their count can equal K by coincidence, so this is recorded, not inferred from the count.
    pub anc_centres: bool,
    /// k: the anchor that is cluster c's centre direction (`anchor_clusters`), u32::MAX for a cluster that is not one;
    /// empty with no table. Lets the anchor search run among the clusters a query visits whenever the anchors are
    /// centres (all of them, or the default subset past `KK_MAX`), at no cost beyond those clusters.
    pub cl_anc: Arc<Vec<u32>>,
    // the per-row arrays: on the heap after a build, mapped from the files of a saved index after an open
    pub ahat: Arr<i16>,
    pub row_ent: Arr<u32>,
    pub ent_row: Arr<u32>,
    pub lcode: Vec<Arr<u8>>, // per level: code rows, clusters concatenated
    pub lscal: Vec<Arr<u8>>, // per level: scalar rows
    pub coff: Vec<Vec<usize>>, // per level per cluster: byte offset into lcode
    pub soff: Vec<Vec<usize>>,
    pub esc: Esc,
    pub x2: f64,
    pub full: Full2,
    pub nrows: usize,
    pub ctab: Arc<Vec<Vec<kern::CTab>>>, // per cluster, per level: the centre's tables (query-independent)
    pub repack: Vec<f32>,
    pub vrow: Vec<u32>,  // a compacted index sharing its parent's vectors: each row's row in Full2::Real (empty: the row itself)
    pub nent: usize,     // entity ids are below this
    pub nukey: Arr<u16>, // norm sort: per row, |z| as a code on its cluster's grid, rounded up (empty without the sort)            // per level: occupancy of slots held in place below which they are compacted first
    /// The approximate mode's cluster-order state, from every row of each cluster (a compaction shares its parent's);
    /// None for an index without stored vectors.
    pub order: Option<Arc<order::OrderState>>,
    /// The W2 forms, the level width's tau (`wrule::WForms`; a compaction shares its parent's); None for an index without
    /// stored vectors.
    pub wforms: Option<Arc<wrule::WForms>>,
    /// The cheap opening's per-row constants (`cheap`, switch `opts::CHEAP_OPEN`), computed when the index is opened or
    /// built with the switch on; None with it off then, and on an index whose rows changed since (`compact`), whose
    /// clusters then open as before.
    pub cheap: Option<Arc<cheap::Cheap>>,
    /// The centres' own code (`BuildOptions::centre_code`, `ccode`; a compaction shares its parent's); None without it.
    pub ccode: Option<Arc<ccode::CentreCode>>,
}

/// For each cluster, the anchor that is its centre direction (`Index2::cl_anc`): the anchor a whose a . mhat_c is 1 to
/// within 1e-9 (an anchor made from a centre is that centre's direction as the index computes it, so its product is 1
/// to rounding); u32::MAX for the others. Empty with no anchors.
pub fn anchor_clusters(apm: &[f64], nanch: usize, k: usize) -> Vec<u32> {
    if nanch == 0 {
        return Vec::new();
    }
    let mut out = vec![u32::MAX; k];
    for a in 0..nanch {
        let row = &apm[a * k..(a + 1) * k];
        let (c, v) = row.iter().enumerate().fold((0, f64::NEG_INFINITY), |b, (c, &v)| if v > b.1 { (c, v) } else { b });
        if v >= 1.0 - 1e-9 && out[c] == u32::MAX {
            out[c] = a as u32;
        }
    }
    out
}

/// anchor . mhat for every (anchor, cluster), nanch x k (`Index2::apm`).
pub fn anchor_mhat(anchors: &[f64], cl: &[Cl2], n: usize) -> Vec<f64> {
    if n == 0 {
        return Vec::new();
    }
    anchors.par_chunks(n).flat_map_iter(|a| cl.iter().map(move |c| dot64(a, &c.mhat))).collect()
}

/// The format of the encoded index (codes, scalars, centre tables), which this build derives when it opens a fitted
/// directory.
pub const INDEX_FORMAT: u32 = 3;

impl Cl2 {
    /// The bound on |stored key - x . mhat| in this cluster: DA and the cluster's clamp excess.
    #[inline]
    pub fn da(&self) -> f64 {
        DA + self.kx
    }
    /// The centre's weights, as the query side combines them: det by coordinate mv sig (f32), rand by position.
    pub fn wm(&self, gp: &GroupPlan2) -> Vec<f32> {
        let mut w: Vec<f32> = self.mv32.iter().zip(&gp.sig).map(|(&m, &s)| m * s).collect();
        w.extend_from_slice(&self.wmr);
        w
    }
}

impl Index2 {
    /// Which deterministic levels decide threshold queries by default (`OpenOptions::ddec`): an error names a level
    /// this index does not have.
    pub fn set_ddec(&mut self, ddec: u32) -> Result<(), String> {
        let ndl = self.meta.ndl() as u32;
        if ddec != u32::MAX && ddec.checked_shr(ndl).unwrap_or(0) != 0 {
            return Err(format!("ddec {ddec:#b} names a deterministic level beyond this index's {ndl} (levels 0 to {})", ndl - 1));
        }
        self.meta.ddec = ddec;
        Ok(())
    }
    /// A hash of what the encoder writes per row: the codes and scalars of every level, the 16-bit keys (`ahat`), the
    /// row-to-entity map (`row_ent`, which fixes the row order) and the escapes. It does not cover the norm keys
    /// (`nukey`), the entity-to-row map (`ent_row`), the stored vectors, the `x2` bound, the per-cluster records and
    /// centre tables, the plans or the calibration; `store_hash` covers everything. It uses `DefaultHasher`, whose values
    /// may change between Rust releases; it is kept as it is because reference hashes were recorded with it.
    pub fn code_hash(&self) -> u64 {
        use std::hash::{Hash, Hasher};
        let mut h = std::collections::hash_map::DefaultHasher::new();
        // hashed as the build's vectors were before the arrays could be mapped: lengths, then elements
        for v in [&self.lcode, &self.lscal] {
            v.len().hash(&mut h);
            for a in v {
                a[..].hash(&mut h);
            }
        }
        self.ahat[..].hash(&mut h);
        self.row_ent[..].hash(&mut h);
        let mut e: Vec<(u8, u8, u32, u32)> = self.esc.iter().map(|(k, v)| (k.0, k.1, k.2, v.to_bits())).collect();
        e.sort_unstable();
        e.hash(&mut h);
        h.finish()
    }
    pub fn n(&self) -> usize {
        self.meta.n
    }
    pub fn k(&self) -> usize {
        self.cl.len()
    }
    /// cumulative stored bytes per item by level: code, scalars and the 2-byte key (with the norm sort, also the
    /// 2-byte norm code)
    pub fn stored_bytes_per_item(&self) -> Vec<f64> {
        let nl = self.meta.nl();
        let mut out = vec![0.0; nl];
        let mut tot = if self.nukey.is_empty() { 2.0 } else { 4.0 } * self.nrows as f64;
        for l in 0..nl {
            let mut b = 0.0;
            for c in &self.cl {
                let lp = &self.groups[c.g].levels[l];
                b += (c.r1 - c.r0) as f64 * (lp.units as f64 + lp.srows as f64) / 2.0;
            }
            tot += b;
            out[l] = tot / self.nrows as f64;
        }
        out
    }
    /// Cluster ci's stored centre.
    pub fn centre(&self, ci: usize) -> &[f32] {
        let n = self.n();
        &self.centres32[ci * n..(ci + 1) * n]
    }
    /// Cluster ci's stored centre as f64.
    pub fn centre_f64(&self, ci: usize) -> Vec<f64> {
        self.centre(ci).iter().map(|&x| x as f64).collect()
    }
    /// q.m of cluster ci (dot64 of q and the centre).
    #[inline]
    pub fn qm(&self, q64: &[f64], ci: usize) -> f64 {
        dot64_32(q64, self.centre(ci))
    }
    /// The stored vectors, when this index's row ids address them directly: not when it shares a parent's through
    /// `vrow`, whose rows the reader and the page-cache hints would then miss.
    pub fn own_rows(&self) -> Option<&disk::Rows> {
        match &self.full {
            Full2::Real { rows, .. } if self.vrow.is_empty() => Some(rows),
            _ => None,
        }
    }
    /// Whether the stored vectors of `rows` are most likely in memory (always, unless they are on file).
    pub fn full_cached(&self, rows: &[u32]) -> bool {
        self.own_rows().is_none_or(|fr| fr.cached(rows, self.n()))
    }
    pub fn full_row_f16(&self, row: usize) -> &[u16] {
        match &self.full {
            Full2::Real { rows, .. } => {
                let n = self.n();
                let row = if self.vrow.is_empty() { row } else { self.vrow[row] as usize };
                rows.row(row, n)
            }
            Full2::Synth(_) => panic!("synthetic rows have no stored f16 vector"),
        }
    }
    /// The index restricted to the rows `rows` (ascending; the visible rows of a session): each cluster keeps those of
    /// its rows, in their order, with their keys, codes, scalars and escapes copied into blocks of their own, and with
    /// `vectors` their f16 vectors too (without, a row reads its parent's vector). Everything that does not depend on
    /// which rows a cluster holds is shared, and every bound a cluster stores holds for any subset of its rows, so each
    /// row is decided as it is in the parent. Row i of the result is row rows[i] of this index.
    pub fn compact(&self, rows: &[u32], vectors: bool) -> Index2 {
        assert!(rows.windows(2).all(|w| w[0] < w[1]), "compact needs ascending rows");
        let Full2::Real { rows: frows } = &self.full else { panic!("a synthetic index cannot be compacted") };
        let nl = self.meta.nl();
        let n = self.n();
        let k = self.k();
        let start: Vec<usize> = (0..=k).map(|ci| rows.partition_point(|&r| (r as usize) < if ci < k { self.cl[ci].r0 } else { self.nrows })).collect();
        let cl: Vec<Cl2> = (0..k).map(|ci| {
            let mut c = self.cl[ci].clone();
            c.r0 = start[ci];
            c.r1 = start[ci + 1];
            c.nblk = (c.r1 - c.r0 + BLK - 1) / BLK;
            c
        }).collect();
        // one level's nibble rows of a cluster: item i of the source to item j of the copy
        let copy = |src: &[u8], dst: &mut [u8], nr: usize, i: usize, j: usize| {
            let (sb, sl, db, dl) = (i / BLK * nr * 16 + i % 16, i % BLK >= 16, j / BLK * nr * 16 + j % 16, j % BLK >= 16);
            for r in 0..nr {
                let v = src[sb + r * 16];
                let v = if sl { v >> 4 } else { v & 15 };
                dst[db + r * 16] |= if dl { v << 4 } else { v };
            }
        };
        let per: Vec<Vec<(Vec<u8>, Vec<u8>)>> = (0..k).into_par_iter().map(|ci| {
            let (c, d) = (&self.cl[ci], &cl[ci]);
            let gp = &self.groups[c.g];
            (0..nl).map(|l| {
                let (u, sr) = (gp.levels[l].units, gp.levels[l].srows);
                let mut lc = vec![0u8; d.nblk * u * 16];
                let mut ls = vec![0u8; d.nblk * sr * 16];
                let (cs, ss) = (&self.lcode[l][self.coff[l][ci]..], &self.lscal[l][self.soff[l][ci]..]);
                for (j, &r) in rows[d.r0..d.r1].iter().enumerate() {
                    let i = r as usize - c.r0;
                    copy(cs, &mut lc, u, i, j);
                    copy(ss, &mut ls, sr, i, j);
                }
                (lc, ls)
            }).collect()
        }).collect();
        let (mut lcode, mut lscal, mut coff, mut soff) = (vec![Vec::new(); nl], vec![Vec::new(); nl], vec![Vec::new(); nl], vec![Vec::new(); nl]);
        for l in 0..nl {
            for ci in 0..k {
                coff[l].push(lcode[l].len());
                lcode[l].extend_from_slice(&per[ci][l].0);
                soff[l].push(lscal[l].len());
                lscal[l].extend_from_slice(&per[ci][l].1);
            }
            lcode[l].extend_from_slice(&[0u8; 128]);
            lscal[l].extend_from_slice(&[0u8; 128]);
        }
        drop(per);
        let mut ahat: Vec<i16> = rows.iter().map(|&r| self.ahat[r as usize]).collect();
        ahat.extend_from_slice(&[0i16; 32]);
        let esc = self.esc.iter().filter_map(|((l, slot, r), v)| rows.binary_search(&r).ok().map(|i| ((l, slot, i as u32), v))).collect();
        let (full, vrow) = if vectors {
            let mut v = F16Rows::zeroed(rows.len() * n);
            v.par_chunks_mut(n).zip(rows.par_iter()).for_each(|(d, &r)| d.copy_from_slice(self.full_row_f16(r as usize)));
            (Full2::Real { rows: Arc::new(disk::Rows::Mem(v)) }, Vec::new())
        } else {
            let vr = rows.iter().map(|&r| if self.vrow.is_empty() { r } else { self.vrow[r as usize] }).collect();
            (Full2::Real { rows: frows.clone() }, vr)
        };
        Index2 {
            meta: self.meta.clone(),
            groups: self.groups.clone(),
            codes: self.codes.clone(),
            etab: self.etab.clone(),
            cl,
            centres32: self.centres32.clone(),
            rots32: self.rots32.clone(),
            plan_h: self.plan_h,
            anchors: self.anchors.clone(),
            anchors32: self.anchors32.clone(),
            apm: self.apm.clone(),
            hi: self.hi.clone(),
            lo: self.lo.clone(),
            nanch: self.nanch,
            anc_centres: self.anc_centres,
            cl_anc: self.cl_anc.clone(),
            ahat: ahat.into(),
            row_ent: rows.iter().map(|&r| self.row_ent[r as usize]).collect(),
            ent_row: Arr::default(),
            lcode: lcode.into_iter().map(Arr::from).collect(),
            lscal: lscal.into_iter().map(Arr::from).collect(),
            coff,
            soff,
            esc,
            x2: self.x2,
            full,
            nrows: rows.len(),
            ctab: self.ctab.clone(),
            repack: self.repack.clone(),
            vrow,
            nent: self.nent,
            nukey: if self.nukey.is_empty() { Arr::default() } else { rows.iter().map(|&r| self.nukey[r as usize]).collect() },
            order: self.order.clone(),
            wforms: self.wforms.clone(),
            // the constants are per row of the clusters as encoded: a compaction has none (its clusters open as before)
            cheap: None,
            ccode: self.ccode.clone(),
        }
    }
    /// Bytes this index holds of its own (codes, scalars, keys, ids, escapes and its own vectors), not the parts it
    /// shares with the index it was compacted from.
    pub fn own_bytes(&self) -> usize {
        let full = match &self.full {
            Full2::Real { rows, .. } if self.vrow.is_empty() => match &**rows {
                disk::Rows::Mem(v) => v.len() * 2,
                disk::Rows::Map { .. } => 0,
            },
            _ => 0,
        };
        self.lcode.iter().chain(&self.lscal).map(|v| v.len()).sum::<usize>() + self.ahat.len() * 2 + self.row_ent.len() * 4
            + self.vrow.len() * 4 + self.nukey.len() * 2 + self.esc.bytes() + self.cl.len() * std::mem::size_of::<Cl2>() + full
    }
    /// The row of entity e. A compacted index has no entity-to-row map (it would cost 4 bytes per entity of the
    /// parent): map an entity through the index it was compacted from, then to the compacted row by the row list.
    pub fn row_of_ent(&self, e: u32) -> usize {
        assert!(!self.ent_row.is_empty() || self.nrows == 0, "this index is compacted to a visible set and has no entity-to-row map; map entity ids through the index it was compacted from");
        self.ent_row[e as usize] as usize
    }
    /// The mapped arrays of `part`, each with a name for messages.
    fn part_arrays(&self, part: StoredPart) -> Vec<(String, &dyn store::Hold)> {
        let ndl = self.meta.ndl();
        let levels = |det: bool| -> Vec<(String, &dyn store::Hold)> {
            (0..self.meta.nl()).filter(|&l| (l < ndl) == det).flat_map(|l| {
                [(format!("level {l}'s codes"), &self.lcode[l] as &dyn store::Hold), (format!("level {l}'s scalars"), &self.lscal[l] as &dyn store::Hold)]
            }).collect()
        };
        match part {
            StoredPart::Keys => vec![("the keys".into(), &self.ahat as &dyn store::Hold), ("the norm keys".into(), &self.nukey)],
            StoredPart::Maps => vec![("the row-to-entity map".into(), &self.row_ent as &dyn store::Hold), ("the entity-to-row map".into(), &self.ent_row)],
            StoredPart::Det => levels(true),
            StoredPart::Rand => levels(false),
            StoredPart::Vectors => self.own_rows().map(|r| ("the stored vectors".to_string(), r as &dyn store::Hold)).into_iter().collect(),
            StoredPart::Clusters => {
                let mut v: Vec<(String, &dyn store::Hold)> = vec![("the support table's upper bounds".into(), &*self.hi), ("the support table's lower bounds".into(), &*self.lo)];
                if let Some(o) = &self.order {
                    v.extend([("the order state's radii".into(), &o.rad as &dyn store::Hold), ("the order state's variances".into(), &o.lam), ("the order state's scales".into(), &o.dsc), ("the order state's directions".into(), &o.dirs8)]);
                }
                v
            }
        }
    }
    /// Hold `parts` in memory: their mapped files read in and locked (`store::lock`); an error names the lock limit
    /// when a lock is refused. Nothing a query reads changes, only where its bytes live.
    pub fn hold(&self, parts: &[StoredPart]) -> Result<(), String> {
        for &part in parts {
            for (what, a) in self.part_arrays(part) {
                a.hold(&what)?;
            }
        }
        Ok(())
    }
    /// Each part's bytes (its mapped files, `StoredPart`) and whether all of them are held in memory; a part this
    /// index has none of (the vectors of an index that reads another's) is 0 bytes and not held.
    pub fn part_bytes(&self) -> Vec<(StoredPart, usize, bool)> {
        StoredPart::ALL.into_iter().map(|part| {
            let a = self.part_arrays(part);
            (part, a.iter().map(|x| x.1.bytes()).sum(), !a.is_empty() && a.iter().all(|x| x.1.held()))
        }).collect()
    }
    /// Bytes an opened index holds on the heap whatever is held: the arrays an open reads or computes (the cheap
    /// opening's per-row constants, the escapes, the offsets, the per-cluster records and centre tables, the centres,
    /// anchors and their products with the centres, the W2 forms, the rotations). An estimate from the arrays' lengths,
    /// without the allocator's overhead.
    pub fn heap_bytes(&self) -> usize {
        let cheap = self.cheap.as_ref().map_or(0, |c| c.bytes() + c.boff.iter().map(|b| b.len() * 8).sum::<usize>() + c.ewv.len() * 8 + c.ap.iter().flatten().map(|a| a.len() * 8).sum::<usize>());
        let offs: usize = self.coff.iter().chain(&self.soff).map(|o| o.len() * 8).sum();
        let cl: usize = self.cl.iter().map(|c| std::mem::size_of::<Cl2>() + c.mhat.len() * 8 + c.mv32.len() * 4 + c.wmr.len() * 4).sum();
        let ctab: usize = self.ctab.iter().flatten().map(|t| t.th.len() * 32 + t.tmax.len() * 2 + t.step.len() * 4 + t.off.len() * 8 + t.err.len() * 8).sum();
        let wf = self.wforms.as_ref().map_or(0, |w| (w.h.len() + w.c.len()) * 4);
        let rots: usize = self.rots32.p.iter().map(|r| r.len() * 4).sum();
        cheap + self.esc.bytes() + offs + cl + ctab + wf + rots + self.centres32.len() * 4 + self.anchors.len() * 8 + self.anchors32.len() * 4 + self.apm.len() * 8
    }
    /// Whether this index was compacted to a visible set (Index2::compact).
    pub fn compacted(&self) -> bool {
        self.ent_row.is_empty()
    }
    pub fn full_row_f64(&self, row: usize, out: &mut [f64]) {
        match &self.full {
            Full2::Real { .. } => {
                for (o, &h) in out.iter_mut().zip(self.full_row_f16(row)) {
                    *o = f16_to_f32(h) as f64;
                }
            }
            Full2::Synth(s) => s.x_f64(self, row, out),
        }
    }
}

/// Items of one cluster in sort order with z = V_q^-1 r.
pub struct Items2 {
    pub ah: Vec<i16>,
    pub z: Vec<f64>,
    pub ent: Vec<u32>,
    pub ext: Vec<u32>,
    pub x2max: f64, // largest |x|^2 - 1 (the bounds need |x| from above only)
    pub kx: f64,    // largest clamp excess of a key (`index::key_of`)
    pub nu: Vec<f64>, // with the norm sort: |z|, the residual's norm in the metric, rounded up
    pub x16: Vec<u16>, // the f16 vectors in the same order (empty for a source without stored vectors)
}

impl Items2 {
    /// The items in ascending order of |z| (z = V_q^-1 r, the residual in the metric of the dual pair), with nu set.
    pub fn sort_by_nu(self, n: usize) -> Items2 {
        let nc = self.ah.len();
        let nu: Vec<f64> = (0..nc).map(|i| self.z[i * n..(i + 1) * n].iter().map(|v| v * v).sum::<f64>().sqrt() * (1.0 + 1e-9) + 1e-12).collect();
        let mut o: Vec<usize> = (0..nc).collect();
        o.sort_by(|&a, &b| nu[a].partial_cmp(&nu[b]).unwrap());
        let mut z = vec![0f64; nc * n];
        for (i, &k) in o.iter().enumerate() {
            z[i * n..(i + 1) * n].copy_from_slice(&self.z[k * n..(k + 1) * n]);
        }
        let x16 = if self.x16.is_empty() { Vec::new() } else { o.iter().flat_map(|&k| self.x16[k * n..(k + 1) * n].iter().copied()).collect() };
        Items2 { ah: o.iter().map(|&k| self.ah[k]).collect(), z, ent: o.iter().map(|&k| self.ent[k]).collect(), ext: o.iter().map(|&k| self.ext[k]).collect(), x2max: self.x2max, kx: self.kx, nu: o.iter().map(|&k| nu[k]).collect(), x16 }
    }
}

/// min(k, len) indices spread evenly over 0..len.
fn spread(len: usize, k: usize) -> Vec<usize> {
    let k = k.min(len);
    (0..k).map(|i| i * len / k).collect()
}

pub trait Source2: Sync {
    fn items(&self, c: usize, p: &Params, gp: &GroupPlan2, mhat: &[f64]) -> Items2;
    /// The saved index's `vectors.bin` the rows come from, if they do (`crate::bucket::FitRows::saved_file`).
    fn saved_file(&self) -> Option<&str> {
        None
    }
    /// About `k` of cluster c's items, spread over it, for calibration, in key order and without f16 vectors. Each
    /// item's data is what `items` gives it.
    fn sample(&self, c: usize, p: &Params, gp: &GroupPlan2, mhat: &[f64], k: usize) -> Items2 {
        let it = self.items(c, p, gp, mhat);
        let n = it.z.len() / it.ah.len().max(1);
        let keep = spread(it.ah.len(), k);
        Items2 {
            ah: keep.iter().map(|&i| it.ah[i]).collect(),
            z: keep.iter().flat_map(|&i| it.z[i * n..(i + 1) * n].iter().copied()).collect(),
            ent: keep.iter().map(|&i| it.ent[i]).collect(),
            ext: keep.iter().map(|&i| it.ext[i]).collect(),
            x2max: it.x2max,
            kx: it.kx,
            nu: Vec::new(),
            x16: Vec::new(),
        }
    }
    /// The number of items of cluster c (what `items` returns for it).
    fn size(&self, c: usize, p: &Params) -> usize {
        p.cstart[c + 1] - p.cstart[c]
    }
    /// The number of rows the build encodes from this source.
    fn rows(&self, p: &Params) -> usize {
        p.cstart[p.meta.k]
    }
}

/// The items of a fit whose rows are read through `FitRows`: its Xs.npy (`RealSource`), its partition (`Buckets`), or,
/// where the partition is gone, the saved index's vectors.bin (`SavedRows`).
pub struct Real2<R: crate::bucket::FitRows> {
    pub src: R,
}
impl<R: crate::bucket::FitRows> Source2 for Real2<R> {
    fn items(&self, c: usize, p: &Params, gp: &GroupPlan2, mhat: &[f64]) -> Items2 {
        self.rows_of(c, p.cstart[c]..p.cstart[c + 1], p, gp, mhat, true)
    }
    fn saved_file(&self) -> Option<&str> {
        self.src.saved_file()
    }
    fn sample(&self, c: usize, p: &Params, gp: &GroupPlan2, mhat: &[f64], k: usize) -> Items2 {
        let r0 = p.cstart[c];
        self.rows_of(c, spread(p.cstart[c + 1] - r0, k).into_iter().map(|i| r0 + i), p, gp, mhat, false)
    }
}
impl<R: crate::bucket::FitRows> Real2<R> {
    /// The items of cluster c at the given rows, in key order; with `x16`, their f16 vectors too.
    fn rows_of(&self, c: usize, rows: impl Iterator<Item = usize>, p: &Params, gp: &GroupPlan2, mhat: &[f64], x16: bool) -> Items2 {
        let n = self.src.n();
        let m = &p.centres[c * n..(c + 1) * n];
        let mut kx = 0f64;
        let mut key: Vec<(i16, usize)> = rows.map(|r| {
            let x = self.src.row(r);
            let (ah, ex) = key_of(x.iter().zip(mhat).map(|(&h, &mh)| f16_to_f32(h) as f64 * mh).sum());
            kx = kx.max(ex);
            (ah, r)
        }).collect();
        key.sort();
        let nc = key.len();
        let mut rmat = vec![0f64; nc * n];
        let mut x2max = 0f64;
        for (i, &(_, r)) in key.iter().enumerate() {
            let x = self.src.row(r);
            let mut nx = 0.0;
            for k in 0..n {
                let xv = f16_to_f32(x[k]) as f64;
                nx += xv * xv;
                rmat[i * n + k] = xv - m[k] as f64;
            }
            x2max = x2max.max(nx - 1.0);
        }
        // z^T = r^T M^T: z_i = M r_i
        let mut z = vec![0f64; nc * n];
        unsafe {
            matrixmultiply::dgemm(nc, n, n, 1.0, rmat.as_ptr(), n as isize, 1, gp.vinv.as_ptr(), 1, n as isize, 0.0, z.as_mut_ptr(), n as isize, 1);
        }
        let x16 = if x16 { key.iter().flat_map(|k| self.src.row(k.1).iter().copied()).collect() } else { Vec::new() };
        Items2 { ah: key.iter().map(|k| k.0).collect(), z, ent: key.iter().map(|k| p.perm[k.1] as u32).collect(), ext: key.iter().map(|k| k.1 as u32).collect(), x2max, kx, nu: Vec::new(), x16 }
    }
}

/// A fit's rows read from the index saved for it (`edir/vectors.bin`), for a fit whose partition is gone
/// (`Params::partition_gone`): fit row r is the index row of its entity (`perm.npy`, then `ent_row.bin`). They are the
/// rows the partition held, the same f16 unit vectors zero-padded to n, since the build copies its source's rows into
/// `vectors.bin` unchanged; only their order differs (the index's is by cluster, then key). A build into a new index
/// links that file (`link_into`, `store::OutRows::linked`) and must keep its row order (`same_rows`).
pub struct SavedRows {
    rows: disk::Rows,
    n: usize,
    /// fit row -> index row
    of_fit: Vec<u32>,
    /// the saved index's row -> entity, to which a new index's must be equal
    row_ent: Arr<u32>,
    path: String,
}
impl SavedRows {
    /// The rows of the fit `p` (its perm.npy read) in the index saved in `edir`, for a build with the options `o`.
    /// That index must be of this store format, this fit's width and rows, built from these entities
    /// (`check_perm_hash`), and sorted as `o` sorts (the norm sort or not: another sort orders the rows otherwise, which
    /// is refused here rather than after the encode); else an error that says to create the index again.
    pub fn open(p: &Params, edir: &str, o: &BuildOptions) -> Result<SavedRows, String> {
        let again = format!("the fit's partition {} is gone (create removes it once the index is saved), so its rows are read from the saved index in {edir}", p.partition);
        let create = "create the index again from its vectors (or keep the partition when creating it)";
        let v = index_json(edir).map_err(|e| format!("{again}, but {e}; {create}"))?;
        let (n, nrows) = (v["n"].as_u64().unwrap_or(0) as usize, v["nrows"].as_u64().unwrap_or(0) as usize);
        let rows = p.cstart[p.meta.k];
        if v["format"].as_u64() != Some(store::STORE_FORMAT) || n != p.meta.n || nrows != rows {
            return Err(format!("{again}, but that index is of format {} with {nrows} rows of {n} dimensions, where this library reads format {} and the fit has {rows} rows of {}; {create}", v["format"], store::STORE_FORMAT, p.meta.n));
        }
        check_perm_hash(p, &v, edir).map_err(|e| format!("{again}, but {e}; {create}"))?;
        let saved = BuildOptions::from_encoding_json(&v["options"]).map_err(|e| format!("{again}, but {e}; {create}"))?;
        if saved.nusort != o.nusort {
            return Err(format!("{again}, but that index's rows are sorted {}, and this rebuild sorts them {}, which would order them otherwise than its vectors.bin; {create}",
                if saved.nusort { "by norm (the norm sort)" } else { "by key" }, if o.nusort { "by norm (the norm sort)" } else { "by key" }));
        }
        let (ent_row, row_ent): (Arr<u32>, Arr<u32>) = (Arr::map(&format!("{edir}/ent_row.bin"))?, Arr::map(&format!("{edir}/row_ent.bin"))?);
        // every fit row's entity has a row there, and that row is the entity's (O(rows), in parallel: small beside the
        // encode)
        let of_fit: Vec<u32> = p.perm.par_iter().map(|&e| ent_row.get(e as usize).copied().filter(|&r| (r as usize) < nrows && row_ent.get(r as usize) == Some(&(e as u32))).unwrap_or(u32::MAX)).collect();
        if let Some(r) = of_fit.par_iter().position_any(|&x| x == u32::MAX) {
            return Err(format!("{again}, but its row and entity maps do not hold fit row {r}'s entity {}; {create}", p.perm[r]));
        }
        let path = format!("{edir}/vectors.bin");
        Ok(SavedRows { rows: disk::Rows::open(&path, nrows * n, "normal")?, n, of_fit, row_ent, path })
    }
    /// Link the saved vectors.bin into the new index's directory `dir` (before the build, which then writes none). An
    /// error, and nothing copied instead, where the file system refuses the link (another file system, one without hard
    /// links, protected_hardlinks): a copy would hold a second copy of the vectors.
    fn link_into(&self, dir: &str, edir: &str) -> Result<(), String> {
        let to = format!("{dir}/vectors.bin");
        std::fs::hard_link(&self.path, &to).map_err(|e| format!("cannot link {} into the new index as {to} ({e}): a rebuild of a fit whose partition is gone shares the saved index's vectors rather than copy them, so the new index must be on the same file system as {edir}, one that allows hard links; nothing was copied, and the index saved in {edir} is unchanged", self.path))
    }
    /// An error unless the index `ix` built from these rows has them in the saved index's order, the order of the
    /// `vectors.bin` it links.
    fn same_rows(&self, ix: &Index2) -> Result<(), String> {
        if ix.row_ent[..] != self.row_ent[..] {
            return Err(format!("the rebuild orders the rows otherwise than the saved index whose {} it would reuse (another fit, or options that sort the rows another way), and the partition they came from is gone; create the index again from its vectors (or keep the partition when creating it)", self.path));
        }
        Ok(())
    }
}
impl crate::bucket::FitRows for SavedRows {
    fn n(&self) -> usize {
        self.n
    }
    fn row(&self, r: usize) -> &[u16] {
        self.rows.row(self.of_fit[r] as usize, self.n)
    }
    fn saved_file(&self) -> Option<&str> {
        Some(&self.path)
    }
}

struct Calib {
    kpool: Vec<Vec<f64>>,
    ypool: Vec<Vec<f64>>,
    tpool: Vec<Vec<Vec<f64>>>,
    kapool: Vec<Vec<Vec<f64>>>,
}

pub struct ClusterCode2 {
    codes: Vec<Vec<u8>>,
    scal: Vec<Vec<u8>>,
    esc: Vec<(u8, u8, u32, f32)>, // (level, slot, local row, value)
    items: Items2,
    calib: Option<Calib>,
}

#[inline]
fn setnib(buf: &mut [u8], nrows: usize, i: usize, row: usize, val: u8) {
    let blk = i / BLK;
    let lane = i % BLK;
    let byte = blk * nrows * 16 + row * 16 + (lane % 16);
    if lane < 16 {
        buf[byte] |= val & 15;
    } else {
        buf[byte] |= (val & 15) << 4;
    }
}

fn roundup_abs(v: f64, steps: f64, floor_log: f64) -> f64 {
    let lv = v.max(2f64.powf(floor_log)).log2();
    let mut r = 2f64.powf((lv * steps).ceil() / steps);
    while r < v {
        r *= 2f64.powf(1.0 / steps);
    }
    r
}

/// What the deterministic levels' encoder reads of a plan: the levels (the deterministic ones first), the
/// coordinates' scales sig = sqrt(lam), and per deterministic level the weights D_l, the norm prediction pconst_l and
/// the stored norm's grid (kmin_l, ntab_l); the tree tables and the fields' codebooks. A group's (`GroupPlan2::det_coder`)
/// or the centres' code's (`ccode`).
pub struct DetCoder<'a> {
    pub levels: &'a [LevelPlan],
    pub sig: &'a [f32],
    pub d: &'a [Vec<f32>],
    pub pconst: &'a [f32],
    pub kmin: &'a [i32],
    pub ntab: &'a [[f32; 16]],
    pub codes: &'a DetTab,
    pub et: &'a ExpTab,
}

impl GroupPlan2 {
    /// The group's plan as the deterministic levels' encoder reads it.
    pub fn det_coder<'a>(&'a self, codes: &'a DetTab, et: &'a ExpTab) -> DetCoder<'a> {
        DetCoder { levels: &self.levels, sig: &self.sig, d: &self.d, pconst: &self.pconst, kmin: &self.kmin, ntab: &self.ntab, codes, et }
    }
}

/// One item's deterministic levels (`dc.d.len()` of them), item `i` of its block layout: z its coordinates (each
/// coordinate c coded as z_c / (sig_c s), s = `s32` the item scale), each level's fields chosen and packed into `lc[l]`
/// (`setnib`), its weighted error norm |(z - s sig val) / D_l| stored as a 4-bit code on the level's grid in `ls[l]`,
/// rounded up, or escaped to `esc` as (level, 0, i, value) when off the grid. `val` (decoded values, normalised) and
/// `uvec` are scratch of z's length, `val` left holding the item's decoded values after the last level. With `kpool`
/// (calibration) each level's raw grid position is pushed instead and no norm code is written; `w2` takes each level's
/// weighted error vector (`wrule::Sums`).
#[allow(clippy::too_many_arguments)]
pub fn encode_det(dc: &DetCoder, z: &[f64], s32: f32, i: usize, val: &mut [f64], uvec: &mut [f64], lc: &mut [Vec<u8>], ls: &mut [Vec<u8>], esc: &mut Vec<(u8, u8, u32, f32)>,
                  mut kpool: Option<&mut [Vec<f64>]>, mut w2: Option<&mut wrule::Sums>) {
    let n = z.len();
    let s = s32 as f64;
    val.iter_mut().for_each(|v| *v = 0.0);
    for l in 0..dc.d.len() {
        let lp = &dc.levels[l];
        for f in &lp.parts[0].fields {
            let c = f.widx as usize;
            let u = z[c] / (dc.sig[c] as f64 * s);
            let code = match f.kind {
                FK::Tree { to, .. } => dc.codes.index(to as usize, u),
                _ => (u - val[c] >= 0.0) as usize,
            };
            val[c] += dc.et.e[f.eid as usize][code << f.off] as f64;
            setnib(&mut lc[l], lp.units, i, f.unit as usize, (code << f.off) as u8);
        }
        let mut rho2 = 0.0;
        let mut usq = w2.as_deref_mut().map(|w| w.usq_mut(l));
        for c in 0..n {
            let e = z[c] - s * dc.sig[c] as f64 * val[c];
            let q = e / dc.d[l][c] as f64;
            uvec[c] = q;
            rho2 += q * q;
            if let Some(u) = usq.as_deref_mut() {
                u[c] += q * q;
            }
        }
        if let Some(w) = w2.as_deref_mut() {
            w.add(l, uvec);
        }
        let rho = rho2.sqrt();
        let need = rho * (1.0 + 1e-6) + 1e-12;
        let pred = dc.pconst[l] * s32;
        let kraw = ((rho.max(1e-30) / pred as f64).log2() * 16.0).ceil();
        if let Some(kp) = kpool.as_deref_mut() {
            kp[l].push(kraw);
            continue;
        }
        let k = (kraw.max(-1e6) as i64 - dc.kmin[l] as i64) as i32;
        let mut code = 15usize;
        if k <= OFF[14] {
            let mut cc = OFF.iter().position(|&o| o >= k).unwrap();
            while cc < 15 && ((pred * dc.ntab[l][cc]) as f64) < need {
                cc += 1;
            }
            code = cc;
        }
        if code == 15 {
            let mut v = roundup_abs(need, 16.0, -60.0) as f32;
            while (v as f64) < need {
                v *= 1.0001;
            }
            esc.push((l as u8, 0, i as u32, v));
        }
        setnib(&mut ls[l], 1, i, 0, code as u8);
    }
}

/// Cluster `it` encoded; `w2`, when given, takes each row's error vector at each deterministic level (`wrule::Sums`).
#[allow(clippy::too_many_arguments)]
fn encode_cluster(it: Items2, gp: &GroupPlan2, codes: &DetTab, et: &ExpTab, meta: &Meta2, rots: &[Vec<f64>], mn32: f32, calib: bool, mut w2: Option<&mut wrule::Sums>) -> ClusterCode2 {
    let n = meta.n;
    let nc = it.ah.len();
    let nblk = (nc + BLK - 1) / BLK;
    let nl = meta.nl();
    let nr = meta.rlv.len();
    let ndl = meta.ndl();
    let mut lc: Vec<Vec<u8>> = (0..nl).map(|l| vec![0u8; nblk * gp.levels[l].units * 16]).collect();
    let mut ls: Vec<Vec<u8>> = (0..nl).map(|l| vec![0u8; nblk * gp.levels[l].srows * 16]).collect();
    let mut esc = Vec::new();
    let mut cal = if calib {
        Some(Calib { kpool: vec![Vec::new(); ndl], ypool: vec![Vec::new(); J], tpool: vec![vec![Vec::new(); J]; nr], kapool: vec![vec![Vec::new(); J]; nr] })
    } else {
        None
    };
    // which (coordinate or position, stage) bit sits at which (level, unit, bit)
    let svec: Vec<f32> = it.ah.iter().map(|&a| item_scale(a, mn32, gp.lamsum)).collect();
    let mut wmat = vec![0f64; nc * n];
    let mut val = vec![0f64; n];
    let mut uvec = vec![0f64; n];
    let dc = gp.det_coder(codes, et);
    for i in 0..nc {
        let z = &it.z[i * n..(i + 1) * n];
        let s = svec[i] as f64;
        encode_det(&dc, z, svec[i], i, &mut val, &mut uvec, &mut lc, &mut ls, &mut esc, cal.as_mut().map(|c| c.kpool.as_mut_slice()), w2.as_deref_mut());
        for pp in 0..n {
            let k = gp.ridx[pp] as usize;
            let e = z[k] - s * gp.sig[k] as f64 * val[k];
            wmat[i * n + pp] = e / gp.dt[k] as f64;
        }
    }
    let mut ymat = vec![0f64; nc * n];
    for j in 0..J {
        let nbj = gp.nb[j];
        let o = gp.boff[j];
        unsafe {
            matrixmultiply::dgemm(nc, nbj, nbj, 1.0, wmat.as_ptr().add(o), n as isize, 1, rots[j].as_ptr(), 1, nbj as isize, 0.0, ymat.as_mut_ptr().add(o), n as isize, 1);
        }
    }
    drop(wmat);
    let maxd: Vec<usize> = (0..n).map(|pp| gp.rdepth.iter().map(|r| r[pp] as usize).max().unwrap_or(0)).collect();
    let mut rp = vec![0u8; n];
    let mut rtmp = vec![0u8; n];
    // per block: the randomised levels at which it rises, and their depths over the block
    let rise_lr: Vec<Vec<usize>> = (0..J).map(|j| (0..nr).filter(|&lr| gp.thchg[lr].contains(&j)).collect()).collect();
    let rises: Vec<Vec<&[u8]>> = (0..J).map(|j| rise_lr[j].iter().map(|&lr| &gp.rdepth[lr][gp.boff[j]..gp.boff[j + 1]]).collect()).collect();
    // per (block, randomised level): the chosen code's dot product with y and squared norm
    let mut rdc = vec![(0f64, 0f64); J * nr];
    let mut dc = [(0f64, 0f64); MAX_RISES];
    for i in 0..nc {
        let s = svec[i];
        let y = &ymat[i * n..(i + 1) * n];
        let mut yn = [0f64; J];
        let mut yhv = [0f64; J];
        for j in 0..J {
            yn[j] = y[gp.boff[j]..gp.boff[j + 1]].iter().map(|v| v * v).sum::<f64>().sqrt();
            let (b0, b1) = (gp.boff[j], gp.boff[j + 1]);
            rand_choose(&y[b0..b1], &maxd[b0..b1], &rises[j], &mut rp[b0..b1], &mut rtmp, &mut dc);
            for (k, &lr) in rise_lr[j].iter().enumerate() {
                rdc[j * nr + lr] = dc[k];
            }
            let pr = gp.ypredw[j] * s;
            let need = yn[j] * (1.0 + 1e-7);
            if let Some(cal) = cal.as_mut() {
                cal.ypool[j].push((yn[j].max(1e-30) / pr as f64).log2());
                yhv[j] = roundup_abs(need, 4096.0, -60.0) as f32 as f64;
                continue;
            }
            // smallest grid value at or above |y| (values below the grid take its first value)
            let mut code = (((yn[j].max(1e-30) / pr as f64).log2() - (gp.ytab[j][0] as f64).log2()) * gp.ystep[j]).ceil().max(0.0) as i64;
            while code <= 254 && ((pr * gp.ytab[j][code as usize]) as f64) < need {
                code += 1;
            }
            if code <= 254 {
                setnib(&mut ls[ndl], gp.levels[ndl].srows, i, 2 * j, (code & 15) as u8);
                setnib(&mut ls[ndl], gp.levels[ndl].srows, i, 2 * j + 1, (code >> 4) as u8);
                yhv[j] = (pr * gp.ytab[j][code as usize]) as f64;
            } else {
                let mut v = roundup_abs(need + 1e-30, 4096.0, -60.0) as f32;
                while (v as f64) < need {
                    v *= 1.0 + 2e-7;
                }
                setnib(&mut ls[ndl], gp.levels[ndl].srows, i, 2 * j, 15);
                setnib(&mut ls[ndl], gp.levels[ndl].srows, i, 2 * j + 1, 15);
                esc.push((ndl as u8, 1 + j as u8, i as u32, v));
                yhv[j] = v as f64;
            }
        }
        for lr in 0..nr {
            let l = ndl + lr;
            let lp = &gp.levels[l];
            let mut ubase = 0;
            for part in &lp.parts {
                for f in &part.fields {
                    let pp = f.widx as usize - n;
                    if let FK::Rand { d } = f.kind {
                        if rp[pp] >> d & 1 == 1 {
                            setnib(&mut lc[l], lp.units, i, ubase + f.unit as usize, 1 << f.off);
                        }
                    }
                }
                ubase += part.units();
            }
            for (slot, &j) in gp.thchg[lr].iter().enumerate() {
                let (dot, cn) = rdc[j * nr + lr];
                let cosf = (dot / (cn.sqrt() * yn[j] + 1e-300)).clamp(1e-9, 1.0);
                let tanf = (1.0 - cosf * cosf).max(0.0).sqrt() / cosf;
                let kappa = yn[j] * yn[j] / dot.max(1e-300);
                let yd32 = yhv[j] as f32;
                if let Some(cal) = cal.as_mut() {
                    cal.tpool[lr][j].push(tanf);
                    cal.kapool[lr][j].push((kappa / yd32 as f64).log2());
                    continue;
                }
                let row = gp.rrow[lr][slot];
                let kb = gp.kbits[lr][j] as usize;
                let kmaxc: i64 = if kb == 4 { 14 } else { 254 };
                let tneed = tanf * (1.0 + 1e-7);
                let tc = match (0..15).find(|&c| gp.ttab[lr][j][c] as f64 >= tneed) {
                    Some(c) => c as u8,
                    None => {
                        let mut v = roundup_abs(tneed, 20.0, -40.0) as f32;
                        while (v as f64) < tneed {
                            v *= 1.0 + 2e-7;
                        }
                        esc.push((l as u8, 16 + j as u8, i as u32, v));
                        15
                    }
                };
                // the decoded scale must bound the true one: tan(phi) here, |y| at the first randomised level
                let tdec = if tc < 15 { gp.ttab[lr][j][tc as usize] } else { esc.last().unwrap().3 };
                assert!(tdec as f64 >= tanf && yhv[j] >= yn[j], "item {i} block {j} level {l}: decoded scale below the true one (tan {tdec} < {tanf} or |y| {} < {})", yhv[j], yn[j]);
                setnib(&mut ls[l], lp.srows, i, row + kb / 4, tc);
                // kappa, nearest on the grid; decoded as yh_decoded * ktab[code] in f32
                let ks = gp.kstep[lr][j];
                let eta = eta_steps(ks);
                let mut kc = kmaxc as u8 + 1;
                let base = (((kappa / yd32 as f64).log2() - (gp.ktab[lr][j][0] as f64).log2()) * ks).round() as i64;
                for cand in [base, base - 1, base + 1] {
                    if (0..=kmaxc).contains(&cand) {
                        let v = (yd32 * gp.ktab[lr][j][cand as usize]) as f64;
                        if (v / kappa - 1.0).abs() <= eta * 0.999 {
                            kc = cand as u8;
                            break;
                        }
                    }
                }
                if kc as i64 == kmaxc + 1 {
                    esc.push((l as u8, 8 + j as u8, i as u32, kappa as f32));
                }
                setnib(&mut ls[l], lp.srows, i, row, kc & 15);
                if kb == 8 {
                    setnib(&mut ls[l], lp.srows, i, row + 1, kc >> 4);
                }
            }
        }
    }
    let mut it = it;
    it.z = Vec::new();
    ClusterCode2 { codes: lc, scal: ls, esc, items: it, calib: cal }
}

/// Query-independent per-cluster data.
fn cluster_info(gp: &GroupPlan2, m: &[f32], rots: &[Vec<f64>], ah: &[i16], kx: f64, x2: f64, n: usize) -> Cl2 {
    let mn = m.iter().map(|&x| x as f64 * x as f64).sum::<f64>().sqrt();
    let mhat: Vec<f64> = m.iter().map(|&x| x as f64 / mn).collect();
    // mv = V_q^T m
    let mut mv = vec![0f64; n];
    for c in 0..n {
        let row = &gp.v8t[c * n..(c + 1) * n];
        mv[c] = gp.vsc[c] * row.iter().zip(m).map(|(&v, &x)| v as f64 * x as f64).sum::<f64>();
    }
    let mut wm = vec![0f32; 2 * n];
    for c in 0..n {
        wm[c] = (mv[c] * gp.sig[c] as f64) as f32;
    }
    let mvt: Vec<f64> = (0..n).map(|c| mv[c] * gp.dt[c] as f64).collect();
    let mvt_pos: Vec<f64> = (0..n).map(|pp| mvt[gp.ridx[pp] as usize]).collect();
    let mut b2 = [0f64; J];
    for j in 0..J {
        let nbj = gp.nb[j];
        for a in 0..nbj {
            let s: f64 = (0..nbj).map(|b| rots[j][a * nbj + b] * mvt_pos[gp.boff[j] + b]).sum();
            wm[n + gp.boff[j] + a] = s as f32;
        }
        b2[j] = (gp.boff[j]..gp.boff[j + 1]).map(|pp| mvt_pos[pp].powi(2)).sum();
    }
    let mut bm = [0f64; NDL_MAX];
    for l in 0..gp.d.len() {
        for c in 0..n {
            let dd = gp.d[l][c] as f64;
            bm[l] += mv[c] * mv[c] * dd * dd;
        }
    }
    let mn32 = mn as f32;
    let nc = ah.len();
    let mut l1m = [0f32; J + 1];
    l1m[0] = (wm[..n].iter().map(|x| x.abs() as f64).sum::<f64>() * 1.001) as f32;
    for j in 0..J {
        l1m[1 + j] = (wm[n + gp.boff[j]..n + gp.boff[j + 1]].iter().map(|x| x.abs() as f64).sum::<f64>() * 1.001) as f32;
    }
    let mv32: Vec<f32> = mv.iter().map(|&x| x as f32).collect();
    let wmr = wm[n..].to_vec();
    let mut c = Cl2 { g: 0, r0: 0, r1: nc, nblk: (nc + BLK - 1) / BLK, mn, mn32, mhat: Arc::new(mhat), mv32: Arc::new(mv32), wmr: Arc::new(wmr), bm, b2, l1m, btot: b2.iter().sum(), mvn: mv.iter().map(|x| x * x).sum::<f64>().sqrt(), rmax: 0.0, kx, numax: 0.0, bmin: 0.0, bmax: 0.0 };
    c.rmax = ah.iter().map(|&a| {
        let al = a as f64 / 32767.0 - c.da();
        (x2 + mn * mn - 2.0 * mn * al).max(0.0).sqrt()
    }).fold(0f64, f64::max);
    c
}

/// What the build and the opening of a saved index both derive from the fit: the level metadata, the rotations, the
/// code tables and every group's plan with its int8 basis, for an index of `rows` rows. With `inverse` (the build) also
/// each basis's inverse and its defect; an open reads the defect from the saved index instead.
pub struct Plans {
    pub meta: Meta2,
    pub rots: Vec<Vec<f64>>,
    pub codes: DetTab,
    pub et: ExpTab,
    pub groups: Vec<GroupPlan2>,
    /// the guarantee's N
    pub nguar: f64,
}

pub fn plans(p: &Params, prof: &[f64], rows: usize, o: &BuildOptions, design_c: Option<&[f64]>, inverse: bool, log: &mut dyn FnMut(String)) -> Plans {
    let n = p.meta.n;
    // the guarantee's N: the item count rounded up to a power of two, or as given
    let nguar = o.nguar.unwrap_or_else(|| (rows.max(1) as f64).log2().ceil().exp2());
    if nguar < rows as f64 {
        log(format!("the guarantee's N, {nguar}, is below the {rows} rows built: the guarantee covers only {nguar} rows"));
    }
    let meta = Meta2 { n, dlv: p.meta.dlv.clone(), rlv: p.meta.rlv.clone(), npow: nguar.log2().ceil() as u32, ddec: u32::MAX };
    let rots: Vec<Vec<f64>> = (0..J).map(|j| haar_rotation(p.meta.bounds[j + 1] - p.meta.bounds[j], SEED, j as u64)).collect();
    let t2 = rand_tan2();
    log(format!("randomised code tan^2 by rate {:?}", t2.iter().map(|x| (x * 1e4).round() / 1e4).collect::<Vec<_>>()));
    let tof = move |r: f64| -> f64 {
        if r == 0.0 { f64::INFINITY } else if r < 1.0 { std::f64::consts::PI / (2.0 * r) - 1.0 } else { t2[r as usize] }
    };
    let codes = DetTab::new(p);
    let mut et = ExpTab::default();
    let mut groups: Vec<GroupPlan2> = Vec::new();
    for g in 0..p.meta.g {
        groups.push(GroupPlan2::new(p, prof, g, &codes, &mut et, &tof, design_c));
    }
    groups.par_iter_mut().enumerate().for_each(|(g, gp)| {
        let v = &p.v[g * n * n..(g + 1) * n * n];
        if inverse {
            let (v8t, vsc, vinv, vq, e) = quant_basis(v, n);
            gp.v8t = v8t;
            gp.vsc = vsc;
            gp.vinv = vinv;
            gp.vq = vq;
            gp.e_inv = e;
        } else {
            (gp.v8t, gp.vsc) = int8_basis(v, n);
        }
    });
    Plans { meta, rots, codes, et, groups, nguar }
}

/// Build the fast-scan index from `src`: in memory, or, with `dir`, straight into the files of a saved index there
/// (sealed afterwards by `store::seal`). `prof` is the G x n profile. With `nusort`, each cluster is sorted by the
/// residual's norm in the metric instead of by x.m^ (see Items2::sort_by_nu).
/// A cluster's support-table bounds against every anchor: its largest and smallest x . a over its rows `x16` (f16, n
/// each), rounded outward to 2^-15, exactly as from x . a in f64. The products are taken in f32 (the f16 rows are exact
/// in f32), anchor by anchor over the rows (`px[a * nc + i]`); each extreme is then recomputed in f64 over the rows
/// whose f32 value lies within m2 of the f32 extreme, twice the f32 error bound, so the true extreme is among them.
/// Bound: |fl32(x . a32) - x . a| <= (n + 4) 2^-24 |x| for unit a (the products' rounding, the sum's, and a rounded to
/// f32), with |x| the cluster's largest row norm.
fn support_bounds(x16: &[u16], n: usize, anchors: &[f64], anchors32: &[f32]) -> (Vec<f32>, Vec<f32>) {
    let nanch = anchors.len() / n;
    let nc = x16.len() / n;
    let x: Vec<f32> = x16.iter().map(|&h| f16_to_f32(h)).collect();
    let xn = x.chunks(n).map(|r| r.iter().map(|&v| (v as f64) * (v as f64)).sum::<f64>().sqrt()).fold(0.0, f64::max);
    let m2 = 2.0 * (n as f64 + 4.0) * 2f64.powi(-24) * xn * (1.0 + 1e-6);
    let mut px = vec![0f32; nc * nanch];
    // SAFETY: anchors32 is nanch x n, x is nc x n and px nanch x nc, all row-major with the strides given
    unsafe {
        matrixmultiply::sgemm(nanch, n, nc, 1.0, anchors32.as_ptr(), n as isize, 1, x.as_ptr(), 1, n as isize, 0.0, px.as_mut_ptr(), nc as isize, 1);
    }
    let exact = |i: usize, a: usize| -> f64 { x[i * n..(i + 1) * n].iter().zip(&anchors[a * n..(a + 1) * n]).map(|(&u, &v)| u as f64 * v).sum() };
    let (mut hi, mut lo) = (vec![0f32; nanch], vec![0f32; nanch]);
    for a in 0..nanch {
        let row = &px[a * nc..(a + 1) * nc];
        let (fx, fi) = row.iter().fold((f32::NEG_INFINITY, f32::INFINITY), |(x, i), &v| (x.max(v), i.min(v)));
        let (mut mx, mut mi) = (f64::NEG_INFINITY, f64::INFINITY);
        for (i, &v) in row.iter().enumerate() {
            let v = v as f64;
            if v >= fx as f64 - m2 {
                mx = mx.max(exact(i, a));
            }
            if v <= fi as f64 + m2 {
                mi = mi.min(exact(i, a));
            }
        }
        hi[a] = bound_up(mx);
        lo[a] = bound_down(mi);
    }
    (hi, lo)
}

/// An upper bound stored in the support table: v + 1e-9 rounded up to 2^-15, as an f32 not below it. Below 256 in
/// magnitude every multiple of 2^-15 is an f32, so this is the plain cast there (unit vectors give |x . a| <= ~1);
/// beyond, the cast can round down, and the f32 above is taken.
pub(crate) fn bound_up(v: f64) -> f32 {
    let g = ((v + 1e-9) * 32768.0).ceil() / 32768.0;
    let h = g as f32;
    if (h as f64) < g { h.next_up() } else { h }
}

/// The lower bound of `bound_up`: v - 1e-9 rounded down to 2^-15, as an f32 not above it.
pub(crate) fn bound_down(v: f64) -> f32 {
    let g = ((v - 1e-9) * 32768.0).floor() / 32768.0;
    let l = g as f32;
    if (l as f64) > g { l.next_down() } else { l }
}

pub fn build2(p: &Params, prof: &[f64], src: &dyn Source2, full: Full2, o: &BuildOptions, design_c: Option<&[f64]>, dir: Option<&str>, log: &mut dyn FnMut(String)) -> Index2 {
    let nusort = o.nusort;
    let t = Timer::new();
    let n = p.meta.n;
    let k = p.meta.k;
    let rows = src.rows(p);
    let Plans { meta, rots, codes, et, mut groups, nguar } = plans(p, prof, rows, o, design_c, true, log);
    {
        // the randomised levels' constants, one per distinct set of coded blocks
        let tc = Timer::new();
        let set = |gp: &GroupPlan2, lr: usize| -> Vec<usize> { (0..J).filter(|&j| gp.rates[lr][j] > 0.0).map(|j| gp.nb[j] - 1).collect() };
        let mut sets: Vec<Vec<usize>> = groups.iter().flat_map(|gp| (0..gp.rates.len()).map(move |lr| set(gp, lr))).collect();
        sets.sort();
        sets.dedup();
        let plain = o.csg_plain;
        // one event per (item, level), on the side that would make the item's decision wrong: delta = eps / (N L)
        let l1 = (nguar * meta.rlv.len() as f64 / p.meta.eps).ln();
        log(format!("query budget: N = {nguar:.0} (2^{}; {} items), L = {}, eps = {:e}, one side per event: ln(1/delta) = {l1:.4}", meta.npow, rows, meta.rlv.len(), p.meta.eps));
        let vals: HashMap<Vec<usize>, (f64, tail::Source)> = sets.par_iter().map(|s| (s.clone(), if plain { ((2.0 * l1).sqrt(), tail::Source::SubGaussian) } else { tail::level_constant(s, l1, &p.meta.certs) })).collect();
        for gp in groups.iter_mut() {
            for lr in 0..gp.rates.len() {
                gp.csgl[lr] = vals[&set(gp, lr)].0 as f32;
            }
        }
        log(format!("randomised constants {:.1}s (sub-Gaussian c = {:.3}): {:?}", tc.s(), (2.0 * l1).sqrt(), sets.iter().map(|s| (s.clone(), (vals[s].0 * 1000.0).round() / 1000.0, vals[s].1)).collect::<Vec<_>>()));
    }
    log(format!("plans {:.1}s; residual-stage distortion / tree {:?}; largest inverse defect {:.2e}; rates g0 {:?}", t.s(), TREE_DEPTHS.iter().map(|&j| (1..=MAX_STAGES).map(|r| (codes.d[j][r] / p.gtree[j + r] * 1000.0).round() / 1000.0).collect::<Vec<_>>()).collect::<Vec<_>>(), groups.iter().map(|g| g.e_inv).fold(0.0, f64::max), groups[0].rates));
    let mhats: Vec<Vec<f64>> = (0..k).map(|c| {
        let m = &p.centres[c * n..(c + 1) * n];
        let mn = m.iter().map(|&x| x as f64 * x as f64).sum::<f64>().sqrt();
        m.iter().map(|&x| x as f64 / mn).collect()
    }).collect();
    let mn32: Vec<f32> = (0..k).map(|c| p.centres[c * n..(c + 1) * n].iter().map(|&x| x as f64 * x as f64).sum::<f64>().sqrt() as f32).collect();
    let nr = meta.rlv.len();
    // calibration on about o.cal_items items of each group, spread over up to CAL_CLUSTERS of its clusters
    let mut calc = Vec::new();
    for g in 0..p.meta.g {
        let ks: Vec<usize> = (0..k).filter(|&c| p.grp[c] == g).collect();
        let step = ks.len().div_ceil(CAL_CLUSTERS).max(1);
        let chosen: Vec<usize> = ks.iter().copied().step_by(step).collect();
        let per = o.cal_items.max(1).div_ceil(chosen.len().max(1));
        calc.extend(chosen.into_iter().map(|c| (c, per)));
    }
    let cals: Vec<(usize, Calib)> = calc.par_iter().map(|&(c, per)| {
        let g = p.grp[c];
        let it = src.sample(c, p, &groups[g], &mhats[c], per);
        (g, encode_cluster(it, &groups[g], &codes, &et, &meta, &rots, mn32[c], true, None).calib.unwrap())
    }).collect();
    log(format!("calibration sample {} items from {} clusters", cals.iter().map(|c| c.1.ypool[0].len()).sum::<usize>(), calc.len()));
    // each group's grids from its own pool (groups in parallel), set in group order
    let cal_in: Vec<Option<CalIn>> = (0..p.meta.g).into_par_iter().map(|g| {
        let mine: Vec<&Calib> = cals.iter().filter(|x| x.0 == g).map(|x| &x.1).collect();
        if mine.is_empty() {
            return None;
        }
        let pool = |f: &dyn Fn(&Calib) -> &Vec<f64>| -> Vec<f64> { mine.iter().flat_map(|c| f(c).iter().copied()).collect() };
        let kmin: [i32; NDL_MAX] = core::array::from_fn(|l| if l < meta.ndl() { norm_kmin(&mut pool(&|c| &c.kpool[l])) } else { 0 });
        // a geometric grid covering [q_lo, q_hi] of log2 values with at most 254 steps, at most `smax` per octave
        let grid = |v: &mut Vec<f64>, smax: f64| -> (f64, f64) {
            if v.is_empty() {
                return (0.0, smax);
            }
            let lo = quantile(v, 0.001);
            let hi = quantile(v, 0.999);
            let st = (253.0 / (hi - lo).max(1e-9)).min(smax).floor().max(1.0);
            (lo - 0.5 / st, st)
        };
        let mut y0 = [0f64; J];
        let mut ys = [256f64; J];
        for j in 0..J {
            let (a, b) = grid(&mut pool(&|c| &c.ypool[j]), 256.0);
            y0[j] = a;
            ys[j] = b;
        }
        let mut tq = vec![[[1e30f32; 15]; J]; nr];
        let mut k0 = vec![[0f64; J]; nr];
        let mut ksv = vec![[256f64; J]; nr];
        let mut kbv = vec![[8u8; J]; nr];
        for lr in 0..nr {
            for j in 0..J {
                let mut v = pool(&|c| &c.tpool[lr][j]);
                if !v.is_empty() {
                    let lv = roundup_levels(&mut v, 15, 0.998);
                    for cc in 0..15 {
                        tq[lr][j][cc] = (lv[cc] * (1.0 + 1e-6)) as f32;
                    }
                }
                let (a, b) = grid(&mut pool(&|c| &c.kapool[lr][j]), 256.0);
                k0[lr][j] = a;
                ksv[lr][j] = b;
                // 4 bits when 14 steps over the spread round kappa to within 5% of a low quantile of tan(phi)
                let mut kv = pool(&|c| &c.kapool[lr][j]);
                if !v.is_empty() && !kv.is_empty() {
                    let lo = quantile(&mut kv, 0.001);
                    let hi = quantile(&mut kv, 0.999);
                    let s4 = 13.0 / (hi - lo).max(1e-9);
                    if eta_steps(s4) <= 0.05 * quantile(&mut v, 0.05) {
                        kbv[lr][j] = 4;
                        k0[lr][j] = lo - 0.5 / s4;
                        ksv[lr][j] = s4;
                    }
                }
            }
        }
        Some(CalIn { kmin, y0, ys, tq, k0, ks: ksv, kb: kbv })
    }).collect();
    for (g, ci) in cal_in.into_iter().enumerate() {
        if let Some(ci) = ci {
            groups[g].set_calibration(ci);
        }
    }
    log(format!("calibrated {:.1}s; anon {:.0} MB", t.s(), crate::util::anon_mb()));
    let nl = meta.nl();
    let real = matches!(full, Full2::Real { .. });
    if let Some(d) = dir {
        assert!(real, "a synthetic index has no stored vectors and is built in memory only, not in {d}");
    }
    // every cluster's place in every array, from its size and its group's plan, before anything is encoded
    let sizes: Vec<usize> = (0..k).map(|c| src.size(c, p)).collect();
    let mut row0 = vec![0usize; k + 1];
    for c in 0..k {
        row0[c + 1] = row0[c] + sizes[c];
    }
    let nrows = row0[k];
    let (mut coff, mut soff) = (vec![vec![0usize; k]; nl], vec![vec![0usize; k]; nl]);
    let (mut ctot, mut stot) = (vec![0usize; nl], vec![0usize; nl]);
    for l in 0..nl {
        for c in 0..k {
            let (nb, lp) = (sizes[c].div_ceil(BLK), &groups[p.grp[c]].levels[l]);
            (coff[l][c], soff[l][c]) = (ctot[l], stot[l]);
            ctot[l] += nb * lp.units * 16;
            stot[l] += nb * lp.srows * 16;
        }
    }
    // 128 bytes of slack after each level and 32 keys after the last row, so masked and full vector loads past an
    // array's end stay inside it
    let lcode: Vec<store::Out<u8>> = (0..nl).map(|l| store::Out::new(dir, &format!("code{l}.bin"), ctot[l] + 128)).collect();
    let lscal: Vec<store::Out<u8>> = (0..nl).map(|l| store::Out::new(dir, &format!("scal{l}.bin"), stot[l] + 128)).collect();
    let mut ahat = store::Out::<i16>::new(dir, "ahat.bin", nrows + 32);
    let row_ent = store::Out::<u32>::new(dir, "row_ent.bin", nrows);
    let nukey = store::Out::<u16>::new(dir, "nukey.bin", if nusort { nrows } else { 0 });
    // rows read from a saved index's vectors.bin are linked into the new one, not written again
    let vecs = match (dir, src.saved_file()) {
        (Some(d), Some(_)) if real => store::OutRows::linked(d, "vectors.bin", nrows * n),
        _ => store::OutRows::new(dir, "vectors.bin", if real { nrows * n } else { 0 }),
    };
    let ext = store::Out::<u32>::new(None, "", if real { 0 } else { nrows });
    // the support table: every cluster's extremes of x . a against every anchor a, from its f16 rows as they are
    // encoded; against the fit's anchors (`anchors.npy`), else one per cluster, its centre's direction. None for the
    // norm sort, and none for a synthetic source (scale.rs builds its own).
    let anc_centres = !nusort && !o.no_table && real && p.anchors.is_empty();
    let anchors: Vec<f64> = if nusort || o.no_table || !real { Vec::new() } else if p.anchors.is_empty() { mhats.concat() } else { p.anchors.clone() };
    assert_eq!(anchors.len() % n, 0, "the fit's anchors have rows of another width than n = {n}");
    let nanch = anchors.len() / n;
    let anchors32: Vec<f32> = anchors.iter().map(|&v| v as f32).collect();
    let (thi, tlo) = (store::Out::<f32>::new(dir, "hi.bin", nanch * k), store::Out::<f32>::new(dir, "lo.bin", nanch * k));
    // the approximate mode's order state (`order`), from each cluster's f16 rows as they are encoded; none for a
    // synthetic source
    let (ord_r, kr) = (order::r_of(n), if real { k } else { 0 });
    let ord_rad = store::Out::<f64>::new(dir, order::FILES[0], kr);
    let ord_lam = store::Out::<f32>::new(dir, order::FILES[1], kr * ord_r);
    let ord_dsc = store::Out::<f32>::new(dir, order::FILES[2], kr * ord_r);
    let ord_dirs = store::Out::<i8>::new(dir, order::FILES[3], kr * ord_r * n);
    // what each cluster leaves for the assembly: its escapes (local rows), largest |x|^2 - 1, the norm sort's grid,
    // the seconds its order state took and its W2 sums
    struct Done {
        esc: Vec<(u8, u8, u32, f32)>,
        x2max: f64,
        kx: f64,
        numax: f64,
        ord_s: f64,
        w2: Option<wrule::Summed>,
        usq: Option<Vec<Vec<f64>>>,
    }
    let encode_one = |c: usize| -> Done {
        let gp = &groups[p.grp[c]];
        let it = src.items(c, p, gp, &mhats[c]);
        let it = if nusort { it.sort_by_nu(n) } else { it };
        assert_eq!(it.ah.len(), sizes[c], "cluster {c} gave {} items where the source gave its size as {}", it.ah.len(), sizes[c]);
        // the order state, from the rows as they are encoded, first: the W2 sums are taken during the encoding along
        // its directions
        let to = Timer::new();
        let co = real.then(|| {
            assert_eq!(it.x16.len(), sizes[c] * n, "cluster {c}: the source gave no f16 vectors for a real index");
            let row = |i: usize, out: &mut [f32]| out.iter_mut().zip(&it.x16[i * n..(i + 1) * n]).for_each(|(o, &h)| *o = f16_to_f32(h));
            order::cluster(sizes[c], &row, &p.centres[c * n..(c + 1) * n], ord_r, order::SAMPLE, order::PASSES, c as u64)
        });
        let ord_s = to.s();
        let mut w2 = co.as_ref().map(|co| wrule::Sums::new(gp, &co.dirs8, &co.dsc, n, meta.ndl()));
        let cc = encode_cluster(it, gp, &codes, &et, &meta, &rots, mn32[c], false, w2.as_mut());
        let (w2, usq) = match w2.map(|w| w.done()) {
            Some((s, u)) => (Some(s), Some(u)),
            None => (None, None),
        };
        let r0 = row0[c];
        // SAFETY (each put below): cluster c writes only its own ranges, fixed above from the sizes before encoding
        // (rows row0[c]..row0[c + 1], level bytes coff/soff[l][c] for its blocks), so concurrent writes are disjoint
        for l in 0..nl {
            unsafe {
                lcode[l].put(coff[l][c], &cc.codes[l]);
                lscal[l].put(soff[l][c], &cc.scal[l]);
            }
        }
        let it = &cc.items;
        unsafe {
            ahat.put(r0, &it.ah);
            row_ent.put(r0, &it.ent);
        }
        let numax = if nusort { (it.nu.iter().cloned().fold(0.0, f64::max) * (1.0 + 1e-12)).max(1e-30) } else { 0.0 };
        if nusort {
            // codes rounded up on the cluster's grid: nondecreasing in sort order
            let key: Vec<u16> = it.nu.iter().map(|&v| ((v / numax * 65535.0).ceil() as u32).min(65535) as u16).collect();
            unsafe { nukey.put(r0, &key) };
        }
        if let Some(co) = co {
            unsafe { vecs.put(r0 * n, &it.x16) };
            if nanch > 0 {
                let (hi, lo) = support_bounds(&it.x16, n, &anchors, &anchors32);
                // SAFETY: cluster c writes only entries [a * k + c], disjoint from every other cluster's
                for a in 0..nanch {
                    unsafe {
                        thi.put(a * k + c, &hi[a..a + 1]);
                        tlo.put(a * k + c, &lo[a..a + 1]);
                    }
                }
            }
            // SAFETY: cluster c writes only its own entries of each array
            unsafe {
                ord_rad.put(c, &[co.rad]);
                ord_lam.put(c * ord_r, &co.lam);
                ord_dsc.put(c * ord_r, &co.dsc);
                ord_dirs.put(c * ord_r * n, &co.dirs8);
            }
            Done { esc: cc.esc, x2max: it.x2max, kx: it.kx, numax, ord_s, w2, usq }
        } else {
            unsafe { ext.put(r0, &it.ext) };
            Done { esc: cc.esc, x2max: it.x2max, kx: it.kx, numax, ord_s: 0.0, w2: None, usq: None }
        }
    };
    // the clusters in blocks: after each, its clusters' sums of u_t^2 go into their groups' in cluster order (so that G
    // does not depend on the threads) and are dropped, rather than every cluster's held until the end
    let mut gsums = real.then(|| wrule::GroupSums::new(groups.len(), meta.ndl(), n));
    let mut done: Vec<Done> = Vec::with_capacity(k);
    for c0 in (0..k).step_by(ENCODE_BLOCK) {
        let c1 = (c0 + ENCODE_BLOCK).min(k);
        let part = largest_first(&sizes[c0..c1], &|i| encode_one(c0 + i));
        for (c, mut d) in (c0..).zip(part) {
            if let (Some(gs), Some(w), Some(u)) = (gsums.as_mut(), d.w2.as_ref(), d.usq.take()) {
                gs.add(p.grp[c], w, &u);
            }
            done.push(d);
        }
    }
    log(format!("encoded {:.1}s, with it the support table of {nanch} anchors and the order state ({ord_r} directions per cluster from up to {} of its rows: {:.1} thread-seconds); anon {:.0} MB",
                t.s(), order::SAMPLE, done.iter().map(|d| d.ord_s).sum::<f64>(), crate::util::anon_mb()));
    let order = real.then(|| Arc::new(order::OrderState {
        r: ord_r,
        n0: order::spanned(&p.centres[..k * n], n),
        rad: ord_rad.finish(),
        lam: ord_lam.finish(),
        dsc: ord_dsc.finish(),
        dirs8: ord_dirs.finish(),
    }));
    let x2 = 1.0 + done.iter().map(|d| d.x2max).fold(0.0, f64::max) * (1.0 + 1e-9) + 1e-12;
    // the per-cluster records, from the written keys
    let ah_all = ahat.get();
    let cl: Vec<Cl2> = (0..k).into_par_iter().map(|c| {
        let ah = &ah_all[row0[c]..row0[c + 1]];
        let mut info = cluster_info(&groups[p.grp[c]], &p.centres[c * n..(c + 1) * n], &rots, ah, done[c].kx, x2, n);
        (info.g, info.r0, info.r1) = (p.grp[c], row0[c], row0[c + 1]);
        if nusort {
            // m.r = mn a - mn^2 from the key, within mn da
            info.numax = done[c].numax;
            let mr = |a: i16| info.mn * (a as f64 / 32767.0) - info.mn * info.mn;
            info.bmax = ah.iter().map(|&a| mr(a)).fold(f64::NEG_INFINITY, f64::max) + info.mn * info.da() + 1e-12;
            info.bmin = ah.iter().map(|&a| mr(a)).fold(f64::INFINITY, f64::min) - info.mn * info.da() - 1e-12;
        }
        info
    }).collect();
    log(format!("per-cluster records {:.1}s", t.s()));
    let esc = done.iter().zip(&row0).flat_map(|(d, &r0)| d.esc.iter().map(move |&(l, slot, i, v)| ((l, slot, (r0 + i as usize) as u32), v))).collect();
    let w2sums: Option<Vec<wrule::Summed>> = done.iter_mut().map(|d| d.w2.take()).collect();
    drop(done);
    for gp in groups.iter_mut() {
        gp.vinv = Vec::new();
        gp.vq = Vec::new();
    }
    let row_ent = row_ent.finish();
    let maxent = row_ent.iter().copied().max().unwrap_or(0) as usize;
    let mut ent_row = store::Out::<u32>::new(dir, "ent_row.bin", maxent + 1);
    ent_row.put_mut(0, &vec![u32::MAX; maxent + 1]);
    for (r, &e) in row_ent.iter().enumerate() {
        // k-NN counts rows, which is exact only with one row per entity
        assert!(ent_row.get()[e as usize] == u32::MAX, "entity {e} has two rows; the index needs one row per entity");
        ent_row.put_mut(e as usize, &[r as u32]);
    }
    let full = match full {
        Full2::Real { .. } => Full2::Real { rows: Arc::new(vecs.finish()) },
        Full2::Synth(mut sy) => {
            sy.ext = ext.finish().to_vec();
            sy.row_cl = (0..k).flat_map(|c| std::iter::repeat(c as u32).take(sizes[c])).collect();
            Full2::Synth(sy)
        }
    };
    log(format!("entity map and vectors.bin synced {:.1}s", t.s()));
    let ctab: Vec<Vec<kern::CTab>> = cl.par_iter().map(|c| {
        let gp = &groups[c.g];
        let wm = c.wm(gp);
        gp.levels.iter().map(|lp| kern::centre_tab(&wm, lp, &et)).collect()
    }).collect();
    let apm = anchor_mhat(&anchors, &cl, n);
    let cl_anc = anchor_clusters(&apm, nanch, k);
    // the centres' own code, from the centres as the index stores them, weighted by their clusters' rows
    let ccode = o.centre_code.map(|b| {
        let tc = Timer::new();
        let cc = ccode::CentreCode::build(&p.centres[..k * n], &sizes, n, b, ccode::P_CAP, &codes).unwrap_or_else(|e| panic!("{e}"));
        log(format!("centre code: {b} bytes a centre over {} principal directions, {} escapes, {:.1}s", cc.p, cc.esc.len(), tc.s()));
        Arc::new(cc)
    });
    let mut ix = Index2 {
        order,
        nukey: nukey.finish(),
        repack: vec![0.6; meta.nl()],
        ctab: Arc::new(ctab),
        meta,
        groups: Arc::new(groups),
        codes: Arc::new(codes),
        etab: Arc::new(et),
        cl,
        centres32: Arc::new(p.centres[..k * n].to_vec()),
        rots32: Arc::new(Rots32::new(&rots)),
        plan_h: 0,
        anchors32: Arc::new(anchors.iter().map(|&x| x as f32).collect()),
        apm: Arc::new(apm),
        anchors: Arc::new(anchors),
        hi: Arc::new(thi.finish()),
        lo: Arc::new(tlo.finish()),
        vrow: Vec::new(),
        nent: maxent + 1,
        nanch,
        anc_centres,
        cl_anc: Arc::new(cl_anc),
        ahat: ahat.finish(),
        row_ent,
        ent_row: ent_row.finish(),
        lcode: lcode.into_iter().map(|o| o.finish()).collect(),
        lscal: lscal.into_iter().map(|o| o.finish()).collect(),
        coff,
        soff,
        esc,
        x2,
        full,
        nrows,
        wforms: None,
        cheap: None,
        ccode,
    };
    ix.plan_h = ix.plan_hash_with(&rots);
    drop(rots);
    if let (Some(sums), Some(gs)) = (w2sums, gsums) {
        let tw = Timer::new();
        let secs: f64 = sums.iter().map(|s| s.secs).sum();
        ix.wforms = Some(Arc::new(wrule::finish(&ix, &sums, gs)));
        log(format!("W2 forms: {secs:.1} thread-seconds of sums during the encoding, then {:.1}s", tw.s()));
    }
    if let Some(d) = dir {
        store::save_rest(&ix, d);
        log(format!("the rest saved {:.1}s", t.s()));
    }
    ix.cheap = cheap::when_on(&ix, log);
    let mut ek = [0usize; 4];
    for (key, _) in ix.esc.iter() {
        ek[match key.1 { 0 => 0, 1..=7 => 1, 8..=15 => 2, _ => 3 }] += 1;
    }
    log(format!("assembled {:.1}s; anon {:.0} MB; x2 bound {:.3e}; escapes: det norms {}, |y| {}, kappa {}, tan {}; code hash {:016x}", t.s(), crate::util::anon_mb(), x2 - 1.0, ek[0], ek[1], ek[2], ek[3], ix.code_hash()));
    ix
}


/// The fit in `dir` with the options `o` applied, and the profile: the inputs of a build, and of the key of the index
/// they build.
pub fn prepare(dir: &str, o: &BuildOptions) -> Result<(Params, Vec<f64>), String> {
    prepare_with(dir, o, None)
}

/// `prepare` with the anchors `anchors` in place of the fit's anchors.npy when given (`fit::make_anchors`: None for
/// one anchor per cluster, its centre), which is then not read.
fn prepare_with(dir: &str, o: &BuildOptions, anchors: Option<&Option<Vec<f64>>>) -> Result<(Params, Vec<f64>), String> {
    // every build and open starts here
    crate::simd::cpu_check()?;
    if o.no_table && o.anchors.is_some() {
        return Err("anchors were given for a build with no support table (no_table); give one or the other".into());
    }
    if o.no_table && o.nusort {
        return Err("the norm sort builds no support table already; give it without no_table".into());
    }
    let mut p = crate::index::load_params(dir)?;
    p.anchors = match anchors {
        Some(a) => a.clone().unwrap_or_default(),
        None => crate::index::load_anchors(dir, p.meta.n, p.meta.k, &p.centres)?,
    };
    if let Some(nv) = o.nguar {
        if !(nv > 0.0) {
            return Err(format!("the guarantee's N is {nv}; give the number of rows the guarantee should cover, or none to use the row count"));
        }
    }
    if let Some(new) = &o.dlv {
        let first_r = o.rlv.as_ref().unwrap_or(&p.meta.rlv).first().copied().unwrap_or(usize::MAX);
        if new.is_empty() || new.len() > NDL_MAX || new[0] == 0 || !new.windows(2).all(|w| w[0] < w[1]) || new[new.len() - 1] >= first_r || new[new.len() - 1] > p.meta.n {
            return Err(format!("the deterministic levels {new:?} must be 1 to {NDL_MAX} rising byte counts, from 1, below the first randomised level ({first_r}) and at most one byte per dimension ({})", p.meta.n));
        }
        p.meta.dlv = new.clone();
    }
    if p.meta.dlv.is_empty() || p.meta.dlv.len() > NDL_MAX {
        return Err(format!("the fit's deterministic levels {:?} are not 1 to {NDL_MAX} levels; give others with BuildOptions::dlv (--dlv)", p.meta.dlv));
    }
    // 8 bits a byte, 4 a unit: the integer kernel's 16-bit sums hold the levels through DET_UNITS_MAX / 2 bytes
    // (`Meta2::nint`); deterministic levels past them are decided on the float path
    if let Some(new) = &o.rlv {
        let top = p.meta.dlv.last().copied().unwrap_or(0);
        if new.is_empty() || !new.windows(2).all(|w| w[0] < w[1]) || new[0] <= top {
            return Err(format!("the randomised levels {new:?} must rise from above the last deterministic level, {top}"));
        }
        let l1 = p.meta.csg * p.meta.csg / 2.0 + (new.len() as f64 / p.meta.rlv.len() as f64).ln();
        p.meta.csg = (2.0 * l1).sqrt();
        p.meta.rlv = new.clone();
    }
    if let Some(kk) = o.clusters.filter(|&kk| kk < p.meta.k) {
        let n = p.meta.n;
        p.meta.k = kk;
        p.cstart.truncate(kk + 1);
        p.grp.truncate(kk);
        p.centres.truncate(kk * n);
    }
    let ppath = o.profile.clone().unwrap_or(format!("{dir}/profile.npy"));
    let prof = crate::util::try_read_npy(&ppath)?.f64s();
    if Some(prof.len()) != p.meta.g.checked_mul(p.meta.n) {
        return Err(format!("{ppath} does not hold a profile of {} groups by {} dimensions", p.meta.g, p.meta.n));
    }
    Ok((p, prof))
}

/// The randomised levels' design constants by coded set when `o` designs the rates with the exact-law constants.
pub fn design_constants(p: &Params, o: &BuildOptions, log: &mut dyn FnMut(String)) -> Option<Vec<f64>> {
    o.design_exact.then(|| {
        let b = &p.meta.bounds;
        let l1 = p.meta.csg * p.meta.csg / 2.0;
        let cs: Vec<f64> = (0..1u32 << (b.len() - 1)).into_par_iter().map(|set| {
            let ds: Vec<usize> = (0..b.len() - 1).filter(|&j| set >> j & 1 == 1).map(|j| b[j + 1] - b[j] - 1).collect();
            tail::level_constant(&ds, l1, &[]).0
        }).collect();
        log(format!("[design] constants by coded set {:?}", cs.iter().map(|x| (x * 1000.0).round() / 1000.0).collect::<Vec<_>>()));
        cs
    })
}

/// The name of the saved index inside an index directory (`DIR/encoded`).
pub const ENCODED: &str = "encoded";

/// Where the index of the index directory `dir` is saved: `dir/encoded`.
pub fn saved_dir(dir: &str) -> String {
    format!("{dir}/{ENCODED}")
}

/// Encode the fit in `p` (from `prepare`): the codes and, without the norm sort, the support table, in memory or, with
/// `dir`, into the files of a saved index there (not yet sealed).
/// The fit's rows come from its Xs.npy (tools/fit.py), else from its partition through the fit's row order (`fit_dir`,
/// fit::fit); an error when the partition does not hold them. When the partition is gone, from the index saved in
/// `saved` (`SavedRows`), whose vectors.bin a build into `dir` links and whose row order it must keep.
#[allow(clippy::too_many_arguments)]
fn encode(p: &Params, prof: &[f64], design_c: Option<&[f64]>, o: &BuildOptions, fit_dir: &str, dir: Option<&str>, saved: Option<&str>, log: &mut dyn FnMut(String)) -> Result<Index2, String> {
    // past KK_MAX clusters only anchors given as all the centres get here (`default_anchors` takes the others)
    if kk_past_max(p, o) {
        return Err(format!("the anchors given are all {} centres, and past {KK_MAX} clusters that support table (K x K) would take {:.1} GB; give fewer anchors than clusters (--anchors A with A below {}, BuildOptions::anchors), or leave --anchors out for the default anchors", p.meta.k, (p.meta.k * p.meta.k * 8) as f64 / 1e9, p.meta.k));
    }
    let full = Full2::Real { rows: Default::default() };
    let mut lg = |s| log(format!("[build2] {s}"));
    let rows = p.cstart[p.meta.k];
    let ix = if p.partition_gone() {
        let Some(edir) = saved else { return Err(partition_gone_message(p, fit_dir)) };
        let src = SavedRows::open(p, edir, o)?;
        if let Some(d) = dir {
            src.link_into(d, edir)?;
        }
        lg(format!("the partition {} is gone: the rows are read from {} and that file is linked into the new index, not copied", p.partition, src.path));
        let real = Real2 { src };
        let ix = build2(p, prof, &real, full, o, design_c, dir, &mut lg);
        if dir.is_some() {
            real.src.same_rows(&ix)?;
        }
        ix
    } else if p.xs_path.is_empty() {
        // the partition must be the one fitted (a partition written again into its directory is another), hold rows
        // of the fit's width, and give every fit row the entity the fit's perm.npy lists for it
        let now = crate::bucket::partition_id(&p.partition).map_err(|e| format!("{e}; then create the index again (liminal --vectors V --index DIR create) from its vectors"))?;
        if now != p.partition_id {
            return Err(format!("the partition {} changed since the fit (identity {} when fitted, {now} now); create the index again from its vectors (liminal --vectors V --index {fit_dir} create)", p.partition, if p.partition_id.is_empty() { "unrecorded" } else { &p.partition_id }));
        }
        // the same content: a manifest copied, moved or chmodded since the fit is only worth a warning
        if let (Some(was), Ok(id)) = (p.partition_file, store::XsId::of(&format!("{}/manifest.json", p.partition))) {
            if was != id {
                lg(format!("WARNING: the partition {} holds what was fitted, but its manifest.json is another file than at the fit (modified {:?} -> {:?}, ctime {:?} -> {:?}, device {} -> {}, inode {} -> {}: a copy, a move or a chmod); building from it", p.partition, was.mtime, id.mtime, was.ctime, id.ctime, was.dev, id.dev, was.ino, id.ino));
            }
        }
        let src = crate::bucket::Buckets::open(&p.partition, fit_dir)?;
        if src.part.n != p.meta.n {
            return Err(format!("the partition {} holds vectors of {} dimensions, the fit {}; refit it", p.partition, src.part.n, p.meta.n));
        }
        if src.rows() < rows {
            return Err(format!("the partition {} lists {} rows, the fit {rows}; refit it", p.partition, src.rows()));
        }
        if let Some(r) = (0..rows).into_par_iter().find_first(|&r| src.id(r) != p.perm[r] as u64) {
            return Err(format!("fit row {r} is entity {} in the partition {} but {} in the fit's perm.npy; refit it", src.id(r), p.partition, p.perm[r]));
        }
        build2(p, prof, &Real2 { src }, full, o, design_c, dir, &mut lg)
    } else {
        let src = crate::index::RealSource::try_open(&p.xs_path)?;
        if src.n != p.meta.n || src.map.len().saturating_sub(src.off) / 2 / src.n.max(1) < rows {
            return Err(format!("{} does not hold the fit's {rows} rows of {} dimensions; refit it", p.xs_path, p.meta.n));
        }
        build2(p, prof, &Real2 { src }, full, o, design_c, dir, &mut lg)
    };
    if let Some(w) = &ix.wforms {
        w.check(ix.groups.len(), ix.k(), ix.meta.ndl(), ix.n()).map_err(|e| format!("the build made W2 forms it cannot use ({e}): a fault in the library, not in the fit; report it"))?;
    }
    Ok(ix)
}

/// Why the fit `p` (in `dir`), whose partition is gone (`Params::partition_gone`), cannot be encoded without a saved
/// index to read its rows from.
fn partition_gone_message(p: &Params, dir: &str) -> String {
    format!("the fit's partition {} is gone (create removes it once the index is saved, unless asked to keep it) and no saved index is given to read the rows from; create the index again from its vectors (liminal --vectors V --index {dir} create)", p.partition)
}

/// The clusters a build encodes at once (`build2`): each block's W2 sums of u_t^2 are folded into their groups' and
/// dropped before the next; a structural size, not tuned (large enough to keep the threads busy).
const ENCODE_BLOCK: usize = 256;

/// The repack thresholds, timed on this machine (they choose how the query side packs slots, not what it reads).
fn set_repack(ix: &mut Index2, log: &mut dyn FnMut(String)) {
    let t = Timer::new();
    ix.repack = q::calibrate_repack(ix);
    log(format!("[repack] occupancy thresholds by level {:?} (timed in {:.1}s)", ix.repack.iter().map(|x| (x * 100.0).round() / 100.0).collect::<Vec<_>>(), t.s()));
}

/// The fitted directory `dir` built into a queryable index in memory (codes, repack thresholds and, without the norm
/// sort, the support table), with the parameters it was built from. Nothing is saved, and nothing is written into the
/// fit: the anchors are the fit's, or the default ones for a fit with none and more than `KK_MAX` clusters
/// (`default_anchors`; `o.anchors` given is an error; `rebuild` writes them).
pub fn build(dir: &str, o: &BuildOptions, log: &mut dyn FnMut(String)) -> Result<(Params, Index2), String> {
    if o.anchors.is_some() {
        return Err("a build in memory writes nothing into the fit, so it takes the fit's anchors; give anchors to a rebuild (v2::rebuild), which writes them".into());
    }
    if o.tune_malloc {
        crate::util::fix_mmap_threshold(1 << 20);
    }
    let (mut p, prof) = prepare(dir, o)?;
    default_anchors(dir, &mut p, o, log)?;
    p.load_perm()?;
    let design_c = design_constants(&p, o, log);
    let mut ix = encode(&p, &prof, design_c.as_deref(), o, dir, None, Some(&saved_dir(dir)), log)?;
    set_repack(&mut ix, log);
    Ok((p, ix))
}

/// Make the index directory `dir` from the vectors file `vectors` (N x n0 npy, f16, f32 or f64; row i is entity i):
/// partition the vectors into `dir/partition` (`partition::partition`, in this process, at its defaults with the
/// options' cluster size, cells, cross and seed), fit them into `dir` (`fit::fit`, with the support table's anchors),
/// encode the fit and save the index in `dir/encoded` (`rebuild`, given the same anchors, so it refuses what a rebuild
/// refuses); then remove the partition, unless `o.keep_partition` (`remove_partition`).
/// `dir` must be missing or empty. Returns the index, with the parameters it was built from; `open` opens it again.
pub fn create(vectors: &str, dir: &str, o: &BuildOptions, log: &mut dyn FnMut(String)) -> Result<(Params, Index2), String> {
    match std::fs::read_dir(dir).map(|mut rd| rd.next().is_some()) {
        Ok(true) => return Err(format!("{dir} is not empty: create makes a new index directory (an existing fit is re-encoded by v2::rebuild, liminal --v2 --index {dir} --rebuild)")),
        Ok(_) => {}
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => {}
        Err(e) => return Err(format!("cannot read {dir}: {e}")),
    }
    std::fs::create_dir_all(dir).map_err(|e| format!("cannot create {dir}: {e}"))?;
    if o.tune_malloc {
        crate::util::fix_mmap_threshold(1 << 20);
    }
    let t = Timer::new();
    // the partition (partition::partition, in this process), as tools/partition.py makes it at its defaults
    let part = format!("{dir}/partition");
    let po = crate::partition::PartitionOptions { per_cluster: o.per_cluster, cells: o.cells, cross: o.cross, seed: o.seed, ..Default::default() };
    log(format!("[create] partition {vectors} into {part}"));
    crate::partition::partition(vectors, &part, &po, &mut |s| log(format!("[partition] {s}")))?;
    log(format!("[create] partitioned in {:.1}s", t.s()));
    let a = o.anchors.clone().unwrap_or_default();
    let fo = crate::fit::FitOptions {
        basis: o.basis.clone(),
        query_sample: o.query_sample.clone(),
        query_weight: o.query_weight,
        seed: o.seed,
        cert_time: o.cert_time,
        image: a.image,
        text_anchors: a.text,
        text_count: a.text_count,
        groups: o.groups,
    };
    crate::fit::fit(dir, &part, &fo, &mut |s| log(format!("[fit] {s}")))?;
    log(format!("[create] fitted in {:.1}s", t.s()));
    // the fit wrote the anchors; those given go to the rebuild too, so a stated choice meets the rebuild's checks
    let made = rebuild(dir, o, log)?;
    if !o.keep_partition {
        // the index holds its own copy of the vectors (vectors.bin); a partition left behind is a warning, not an error
        if let Err(e) = remove_partition(dir, &part) {
            log(format!("[create] WARNING: {e}"));
        }
    }
    Ok(made)
}

/// Remove the partition `part` that `create` made for the fit in `dir`, and the fit's row lists into its cells
/// (`ord{c}.u32`): after the encode they are scratch, since the saved index holds its own vectors. An open then finds
/// the partition gone (`store::check_partition`), and a rebuild reads the rows from the saved index (`SavedRows`).
fn remove_partition(dir: &str, part: &str) -> Result<(), String> {
    std::fs::remove_dir_all(part).map_err(|e| format!("cannot remove the partition {part}: {e}"))?;
    let ord = |name: &str| name.strip_prefix("ord").and_then(|r| r.strip_suffix(".u32")).is_some_and(|c| !c.is_empty() && c.bytes().all(|b| b.is_ascii_digit()));
    for e in std::fs::read_dir(dir).map_err(|e| format!("cannot read {dir}: {e}"))?.flatten() {
        if e.file_name().to_str().is_some_and(ord) {
            std::fs::remove_file(e.path()).map_err(|x| format!("cannot remove {}: {x}", e.path().display()))?;
        }
    }
    Ok(())
}

/// The index saved in the index directory `dir` (`dir/encoded`), opened without encoding anything, with the
/// parameters it was built from. The index records the build options it was built with; the fit and those options
/// must still give the key it was saved under (`store::build_key`: the fit, the profile, the options and the library's
/// version). A missing index, or a stale one (another fit or another version of the library), is an error that says
/// to rebuild it (`rebuild`). An open reads the fit's parameters and the index's per-cluster records, never its rows
/// (`store::open`).
pub fn open(dir: &str, oo: &OpenOptions, log: &mut dyn FnMut(String)) -> Result<(Params, Index2), String> {
    open_in(dir, &saved_dir(dir), oo, log)
}

/// The build options the index saved in the index directory `dir` records (those that decide the encoding; the others
/// at their defaults), for a caller that wants to know whether `rebuild` with its own options would save another index.
pub fn saved_options(dir: &str) -> Result<BuildOptions, String> {
    let json = format!("{}/index.json", saved_dir(dir));
    let v: serde_json::Value = serde_json::from_slice(&std::fs::read(&json).map_err(|e| format!("cannot read {json}: {e}"))?).map_err(|e| format!("{json}: {e}"))?;
    BuildOptions::from_encoding_json(&v["options"]).map_err(|e| format!("{json}: {e}"))
}

/// The fit's perm.npy (fit row -> entity) read into `p.perm` for a caller that needs the fit's rows after an open (which
/// reads none), checked against the hash the index saved in `edir` recorded when it was built (index.json "perm"):
/// O(rows), never part of an open. An error, and `p.perm` left empty, when they differ.
pub fn load_perm_checked(p: &mut Params, edir: &str) -> Result<(), String> {
    let v = index_json(edir)?;
    p.load_perm()?;
    check_perm_hash(p, &v, edir).inspect_err(|_| p.perm = Vec::new())
}

/// The index.json of the index saved in `edir`, parsed.
fn index_json(edir: &str) -> Result<serde_json::Value, String> {
    let json = format!("{edir}/index.json");
    serde_json::from_slice(&std::fs::read(&json).map_err(|e| format!("cannot read {json}: {e}"))?).map_err(|e| format!("{json}: {e}"))
}

/// An error unless the fit's entities (`p.perm`, read) hash as those the index in `edir` (its index.json `v`) was built
/// from.
fn check_perm_hash(p: &Params, v: &serde_json::Value, edir: &str) -> Result<(), String> {
    let want = v["perm"]["hash"].as_str().ok_or(format!("{edir}/index.json records no hash of the fit's perm.npy; rebuild the index"))?;
    let got = format!("{:016x}", store::perm_hash(&p.perm));
    if got != want {
        return Err(format!("{}: its entities (hash {got}) are not those the index in {edir} was built from ({want}); refit and --rebuild", p.perm_path));
    }
    Ok(())
}

/// `open` of the fit in `dir` from the index saved in `edir` (the tests keep a fit read-only and save beside it).
pub(crate) fn open_in(dir: &str, edir: &str, oo: &OpenOptions, log: &mut dyn FnMut(String)) -> Result<(Params, Index2), String> {
    // the fit and index.json are read before the open takes the install lock (shared), so an open that overlaps a
    // rebuild's install (new anchors written, then the index swapped) can find them out of step; once more under the
    // lock, where no install runs, before an error is returned
    let (p, ix) = match open_once(dir, edir, oo, log) {
        Ok(x) => x,
        Err(first) => {
            let _held = store::Lock::install(&store::parent_of(edir), false).map_err(|e| format!("{first} ({e})"))?;
            open_once(dir, edir, oo, log)?
        }
    };
    // held once opened, outside the retry: a refused lock is not retried (it would read the parts in twice)
    ix.hold(&oo.hold)?;
    Ok((p, ix))
}

/// One attempt of `open_in`.
fn open_once(dir: &str, edir: &str, oo: &OpenOptions, log: &mut dyn FnMut(String)) -> Result<(Params, Index2), String> {
    let t = Timer::new();
    let json = format!("{edir}/index.json");
    let text = std::fs::read_to_string(&json).map_err(|e| format!("no index is saved in {dir} ({json}: {e}); create it (v2::create; liminal --vectors VECTORS.npy --index {dir} create), or rebuild it from its fit (v2::rebuild; liminal --v2 --index {dir} --rebuild)"))?;
    let v: serde_json::Value = serde_json::from_str(&text).map_err(|e| format!("{json}: {e}; rebuild the index"))?;
    let o = BuildOptions::from_encoding_json(&v["options"]).map_err(|e| format!("the index in {edir}: {e}; rebuild it (v2::rebuild; liminal --v2 --index {dir} --rebuild)"))?;
    let (p, prof) = prepare(dir, &o).map_err(|e| format!("{e} (the fit in {dir} under the options the index in {edir} was built with); rebuild the index (v2::rebuild; liminal --v2 --index {dir} --rebuild)"))?;
    let t_fit = t.s();
    let key = store::build_key(&p, &prof, &o);
    let t_key = t.s();
    store::log_stale(&store::parent_of(edir), edir, &mut |s| log(format!("[open] {s}")));
    let design_c = design_constants(&p, &o, log);
    let t_map = t.s();
    let mut ix = store::open(&p, &prof, &o, oo, design_c.as_deref(), &key, edir, &mut |s| log(format!("[open] {s}")))?;
    ix.set_ddec(oo.ddec)?;
    let t_open = t.s();
    set_repack(&mut ix, log);
    log(format!("[open] {:.3}s in all: fit read {t_fit:.3}s, key {:.3}s, index opened {:.3}s, repack timed {:.3}s; anon {:.0} MB", t.s(), t_key - t_fit, t_open - t_map, t.s() - t_open, crate::util::anon_mb()));
    Ok((p, ix))
}

/// Re-encode the fit in the index directory `dir` with `o` and save the index in `dir/encoded`, replacing the one
/// saved there; returns it, with the parameters it was built from. `o.anchors`, when given, are made first
/// (`fit::make_anchors`) and the index is built with them, as it is with the default ones when the fit has no
/// anchors.npy and more than `KK_MAX` clusters (`default_anchors`); either are written into the fit (`fit::put_anchors`, each
/// file through a new one renamed over it, so a `cp -al` copy's other directory keeps its own) only as the index is
/// installed, under both locks: a rebuild that fails, or one still running, leaves the fit's anchors and its saved
/// index as they were, and openable. The options that make the fit (cluster size, groups, basis, ...) are `create`'s
/// and are not used here. The rebuild holds `encoded.lock` in `dir` for its whole run (a second rebuild waits, and if the
/// first just saved the index it was going to build, opens that instead of encoding again), writes into a scratch
/// directory of its own beside the index and swaps it into place once complete and synced (`store::install`). An
/// error when the fit's vectors cannot be read.
pub fn rebuild(dir: &str, o: &BuildOptions, log: &mut dyn FnMut(String)) -> Result<(Params, Index2), String> {
    let anchors = o.anchors.as_ref().map(|a| a.make(dir, o.seed)).transpose()?;
    rebuild_with(dir, &saved_dir(dir), o, anchors, log)
}

/// Whether a build of `p` with `o` would make a support table of one anchor per cluster (the centres, `p.anchors`
/// empty), K x K, past `KK_MAX` clusters: K^2 x 8 bytes, and nc x K f32 per cluster in flight. The norm sort builds
/// no table.
fn kk_past_max(p: &Params, o: &BuildOptions) -> bool {
    !o.nusort && !o.no_table && p.anchors.is_empty() && p.meta.k > KK_MAX
}

/// For a fit in `dir` with no anchors.npy (`p.anchors` empty) and more than `KK_MAX` clusters, built with the support
/// table: the default anchors (`Anchors::default`), set into `p` and returned for a rebuild to write into the fit.
/// None, and `p` as it was, otherwise.
fn default_anchors(dir: &str, p: &mut Params, o: &BuildOptions, log: &mut dyn FnMut(String)) -> Result<Option<Option<Vec<f64>>>, String> {
    if !kk_past_max(p, o) {
        return Ok(None);
    }
    let a = Anchors::default().make(dir, o.seed)?;
    p.anchors = a.clone().unwrap_or_default();
    log(format!("[build2] the fit has {} clusters and no anchors.npy: building with the default anchors, {} of them", p.meta.k, p.anchors.len() / p.meta.n));
    Ok(Some(a))
}

/// `rebuild` of the fit in `dir` into `edir` (the tests keep a fit read-only and save beside it); `o.anchors` is not
/// read.
#[cfg(test)]
pub(crate) fn rebuild_in(dir: &str, edir: &str, o: &BuildOptions, log: &mut dyn FnMut(String)) -> Result<(Params, Index2), String> {
    rebuild_with(dir, edir, o, None, log)
}

/// `rebuild_in`, built with `anchors` (from `fit::make_anchors`) when given, else as `default_anchors` decides; the
/// anchors it builds with are written into the fit at install.
fn rebuild_with(dir: &str, edir: &str, o: &BuildOptions, anchors: Option<Option<Vec<f64>>>, log: &mut dyn FnMut(String)) -> Result<(Params, Index2), String> {
    if o.tune_malloc {
        crate::util::fix_mmap_threshold(1 << 20);
    }
    let parent = store::parent_of(edir);
    std::fs::create_dir_all(&parent).map_err(|e| format!("cannot create {parent}: {e}"))?;
    // the saved index's index.json before waiting (none, or its device, inode and modification time)
    let ident = || {
        use std::os::unix::fs::MetadataExt;
        std::fs::metadata(format!("{edir}/index.json")).ok().map(|m| (m.dev(), m.ino(), m.mtime(), m.mtime_nsec()))
    };
    let before = ident();
    // the fit is read under the lock: a rebuild waited for may have written new anchors into it
    let (lock, _) = store::Lock::take(&parent, &mut |s| log(format!("[build2] {s}")));
    let (mut p, prof) = prepare_with(dir, o, anchors.as_ref())?;
    let anchors = match anchors {
        None => default_anchors(dir, &mut p, o, log)?,
        given => given,
    };
    // perm.npy's identity before its rows are read, as the vectors file's
    let perm_id = store::XsId::of(&p.perm_path).map_err(|e| format!("{e}; a rebuild reads the fit's perm.npy"))?;
    p.load_perm()?;
    let perm = Some((store::perm_hash(&p.perm), perm_id));
    log(format!("[build2] fit loaded; anon {:.0} MB", crate::util::anon_mb()));
    // a fit whose partition is gone is encoded from the saved index's own vectors (`SavedRows`), with no file of its
    // vectors to record
    let xs = if p.partition_gone() { None } else { Some(store::XsId::of(&p.vectors_id_path()).map_err(|e| format!("{e}; a rebuild reads the fit's vectors"))?) };
    let key = store::build_key(&p, &prof, o);
    let design_c = design_constants(&p, o, log);
    {
        // another rebuild may have saved an index here meanwhile: if it is this one (it opens with this key), use it
        let now = ident();
        if now.is_some() && now != before {
            if let Ok(mut ix) = store::open(&p, &prof, o, &OpenOptions::default(), design_c.as_deref(), &key, edir, &mut |s| log(format!("[open] {s}"))) {
                drop(lock);
                log(format!("[build2] another rebuild just produced this index ({edir}); opened it instead of encoding again"));
                set_repack(&mut ix, log);
                return Ok((p, ix));
            }
        }
    }
    store::log_stale(&parent, edir, &mut |s| log(format!("[build2] {s}")));
    // built into the files of a scratch directory of this rebuild's own, sealed with its key and options, then moved
    // into place
    let tmp = store::scratch_dir(edir);
    let mut ix = match encode(&p, &prof, design_c.as_deref(), o, dir, Some(&tmp), Some(edir), log) {
        Ok(ix) => ix,
        Err(e) => {
            let _ = std::fs::remove_dir_all(&tmp);
            return Err(e);
        }
    };
    let h = store::seal(&ix, &tmp, &key, &o.encoding_json(), xs, perm);
    // the new anchors go into the fit inside the install lock, just before the swap (an open checks them against the
    // index it maps); if they cannot be written, the old index and anchors stay
    let mut wrote = None;
    let mut put = || {
        if let Some(a) = &anchors {
            wrote = Some(crate::fit::put_anchors(dir, a.as_deref())?);
        }
        Ok(())
    };
    if let Err(e) = store::install_with(&tmp, edir, &mut put, &mut |s| log(format!("[build2] {s}"))) {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err(format!("{e}; the index saved in {edir} is as it was"));
    }
    drop(lock);
    if let Some(s) = wrote {
        log(format!("[build2] anchors: {s}"));
    }
    log(format!("[build2] saved to {edir}; store hash {h:016x}"));
    set_repack(&mut ix, log);
    Ok((p, ix))
}
