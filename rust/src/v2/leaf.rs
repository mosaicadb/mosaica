//! Leaves: a cluster of more than a leaf's rows stored as runs of about that many rows (`BuildOptions::leaves`), each
//! run one k-means part of the cluster's rows in key order, with its own centre and order state (radius, directions
//! and their variances) as a cluster has. The codes, keys and per-cluster records stay the cluster's: a leaf is the
//! cluster's rows in another order, so every bound the cluster stores holds for each of its rows as before.
//!
//! The approximate k-NN reads leaves (`adaptive`): it streams the clusters, expands a cluster into its leaves when the
//! cluster's stream key passes the next leaf's, and reads leaves. The exact and threshold queries keep the cluster as
//! their unit and search its sorted range in each run (`q::Pre::Runs`).

use super::*;
use rand::{Rng, SeedableRng};

/// Lloyd's iterations of the leaves' k-means at most.
pub const KM_ITERS: usize = 20;

/// The saved index's files of the leaves (`Leaves`): the row offsets, each cluster's first leaf, the centres, and the
/// leaves' order state as `order::FILES` holds the clusters'.
pub const FILES: [&str; 9] = ["leaf_off.bin", "leaf_first.bin", "leaf_cen.bin", "leaf_rad.bin", "leaf_lam.bin", "leaf_dsc.bin", "leaf_dirs.bin", "leaf_hi.bin", "leaf_lo.bin"];

/// The leaves of an index: leaf l holds rows off[l]..off[l + 1], cluster ci's leaves are first[ci]..first[ci + 1], and
/// `state` holds what does not depend on which rows a leaf holds (shared by a compaction).
#[derive(Clone)]
pub struct Leaves {
    pub off: Vec<u32>,
    pub first: Vec<u32>,
    pub parent: Vec<u32>,
    pub state: Arc<LeafState>,
}

/// Each leaf's centre (L x n, int8 times a scale per leaf, held as f32, as the fit stores the clusters' centres), its
/// order state about that centre, and its support bounds: nanch x L, leaf l's largest and smallest x . anchor a at
/// [a * L + l], rounded outward, as `Index2::hi` and `lo` hold the clusters' (empty without anchors).
pub struct LeafState {
    pub centres: Vec<f32>,
    pub order: order::OrderState,
    pub hi: Vec<f32>,
    pub lo: Vec<f32>,
}

impl Leaves {
    /// The leaves of the clusters' row offsets `off` and first leaves `first`.
    pub fn new(off: Vec<u32>, first: Vec<u32>, state: Arc<LeafState>) -> Leaves {
        let parent = (0..first.len() - 1).flat_map(|ci| std::iter::repeat_n(ci as u32, (first[ci + 1] - first[ci]) as usize)).collect();
        Leaves { off, first, parent, state }
    }
    pub fn len(&self) -> usize {
        self.off.len() - 1
    }
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }
    /// Leaf l's (cluster, first row, end row).
    #[inline]
    pub fn unit(&self, l: usize) -> (usize, usize, usize) {
        (self.parent[l] as usize, self.off[l] as usize, self.off[l + 1] as usize)
    }
}

/// Routing parents over an index's clusters (a fit made by `results/leaves/scripts/leaf_fit.py`, whose clusters are
/// k-means parts of a coarser fit's clusters): parent p's clusters are first[p]..first[p + 1], and its centre (int8
/// times a scale, held as f32) is centres[p * n..]. The approximate k-NN streams the parents and reads the clusters
/// (`adaptive`); nothing else reads them. From the fit's routing_first.npy, routing_mq8.npy and routing_msc.npy.
pub struct Routing {
    pub first: Vec<u32>,
    pub centres: Vec<f32>,
}

/// Sets `ix.routing` from the fit in `dir` when it holds routing parents (routing_first.npy), checked against the
/// index's clusters.
pub fn attach_routing(ix: &mut Index2, dir: &str) -> Result<(), String> {
    let f = |k: &str| format!("{dir}/routing_{k}.npy");
    if !std::path::Path::new(&f("first")).exists() {
        return Ok(());
    }
    let first: Vec<u32> = crate::util::try_read_npy(&f("first"))?.i64s().iter().map(|&x| x as u32).collect();
    let mq8 = crate::util::try_read_npy(&f("mq8"))?.i8s();
    let msc = crate::util::try_read_npy(&f("msc"))?.f64s();
    let (n, k, p) = (ix.n(), ix.k(), first.len().saturating_sub(1));
    if p == 0 || first[0] != 0 || first[p] as usize != k || !first.windows(2).all(|w| w[0] < w[1]) || mq8.len() != p * n || msc.len() != p {
        return Err(format!("{dir}: the routing parents do not cover the {k} clusters in order, or their centres are not {p} x {n}; make the leaf fit again"));
    }
    let centres = (0..p * n).map(|i| (mq8[i] as f64 * msc[i / n]) as f32).collect();
    ix.routing = Some(Arc::new(Routing { first, centres }));
    Ok(())
}

/// The leaves a cluster of m rows is split into for leaves of about `leaf` rows: m / leaf rounded, at least 1, at most 255.
pub fn count(m: usize, leaf: usize) -> usize {
    ((m + leaf / 2) / leaf.max(1)).clamp(1, 255)
}

/// Labels in 0..s of the m rows `x` (m x n, f32) by k-means: k-means++ seeding from a generator seeded by `seed`, then
/// at most `KM_ITERS` of Lloyd's iterations, the distances from one f32 product of the rows with the centres; a centre
/// left with no row keeps its place. Deterministic for the same rows in the same order. With m <= s, row i is label i.
pub fn kmeans(x: &[f32], n: usize, s: usize, seed: u64) -> Vec<u8> {
    assert!((1..=255).contains(&s), "1 to 255 leaves, not {s}");
    let m = if n == 0 { 0 } else { x.len() / n };
    if m <= s {
        return (0..m).map(|i| i as u8).collect();
    }
    let row = |i: usize| &x[i * n..(i + 1) * n];
    let d2 = |a: &[f32], b: &[f32]| a.iter().zip(b).map(|(&u, &v)| (u as f64 - v as f64) * (u as f64 - v as f64)).sum::<f64>();
    let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ 0x5b);
    let mut cen = vec![0f32; s * n];
    let i0 = rng.gen_range(0..m);
    cen[..n].copy_from_slice(row(i0));
    let mut near: Vec<f64> = (0..m).map(|i| d2(row(i), &cen[..n])).collect();
    for j in 1..s {
        let tot: f64 = near.iter().sum();
        let pick = if tot > 0.0 {
            let u = rng.gen::<f64>() * tot;
            let mut acc = 0.0;
            near.iter().position(|&d| {
                acc += d;
                acc >= u
            }).unwrap_or(m - 1)
        } else {
            rng.gen_range(0..m)
        };
        cen[j * n..(j + 1) * n].copy_from_slice(row(pick));
        for (i, d) in near.iter_mut().enumerate() {
            *d = d.min(d2(row(i), &cen[j * n..(j + 1) * n]));
        }
    }
    let mut lab = vec![u8::MAX; m];
    let mut dots = vec![0f32; m * s];
    for _ in 0..KM_ITERS {
        let cn: Vec<f32> = cen.chunks_exact(n).map(|c| c.iter().map(|&v| v * v).sum()).collect();
        // SAFETY: x is m x n, cen s x n (read as its n x s transpose) and dots m x s, row-major with the strides given
        unsafe {
            matrixmultiply::sgemm(m, n, s, 1.0, x.as_ptr(), n as isize, 1, cen.as_ptr(), 1, n as isize, 0.0, dots.as_mut_ptr(), s as isize, 1);
        }
        let mut changed = false;
        for i in 0..m {
            let d = &dots[i * s..(i + 1) * s];
            let mut best = 0;
            for j in 1..s {
                if cn[j] - 2.0 * d[j] < cn[best] - 2.0 * d[best] {
                    best = j;
                }
            }
            if lab[i] != best as u8 {
                lab[i] = best as u8;
                changed = true;
            }
        }
        if !changed {
            break;
        }
        let mut sum = vec![0f64; s * n];
        let mut cnt = vec![0usize; s];
        for i in 0..m {
            let j = lab[i] as usize;
            cnt[j] += 1;
            for (o, &v) in sum[j * n..(j + 1) * n].iter_mut().zip(row(i)) {
                *o += v as f64;
            }
        }
        for j in 0..s {
            if cnt[j] > 0 {
                for (o, &v) in cen[j * n..(j + 1) * n].iter_mut().zip(&sum[j * n..(j + 1) * n]) {
                    *o = (v / cnt[j] as f64) as f32;
                }
            }
        }
    }
    lab
}

/// A cluster's split into leaves of about `leaf` rows, from its f16 rows `x16` in key order: the rows by (leaf,
/// position), item j of the order being row perm[j], and each leaf's row count (no leaf empty).
pub fn split(x16: &[u16], n: usize, leaf: usize, seed: u64) -> (Vec<usize>, Vec<usize>) {
    let m = x16.len() / n.max(1);
    let s = count(m, leaf);
    if s == 1 {
        return ((0..m).collect(), vec![m]);
    }
    let x: Vec<f32> = x16.iter().map(|&h| f16_to_f32(h)).collect();
    let lab = kmeans(&x, n, s, seed);
    let mut cnt = vec![0usize; s];
    for &l in &lab {
        cnt[l as usize] += 1;
    }
    let mut perm: Vec<usize> = (0..m).collect();
    perm.sort_by_key(|&i| lab[i]);
    (perm, cnt.into_iter().filter(|&c| c > 0).collect())
}

/// The centre of the f16 rows `x16` (m x n) as int8 times a scale (127 the largest magnitude), held as f32.
pub fn centre_i8(x16: &[u16], n: usize) -> Vec<f32> {
    let m = (x16.len() / n.max(1)).max(1);
    let mut s = vec![0f64; n];
    for r in x16.chunks_exact(n) {
        for (o, &h) in s.iter_mut().zip(r) {
            *o += f16_to_f32(h) as f64;
        }
    }
    let mean: Vec<f64> = s.iter().map(|v| v / m as f64).collect();
    let sc = mean.iter().fold(0f64, |a, v| a.max(v.abs())) / 127.0;
    mean.iter().map(|&v| if sc > 0.0 { ((v / sc).round() * sc) as f32 } else { 0.0 }).collect()
}

/// The leaves' centres and order state of a cluster whose f16 rows `x16` are in leaf order, `cnt` rows a leaf (`r`
/// directions each; the seeds from `seed`).
pub fn leaf_parts(x16: &[u16], n: usize, cnt: &[usize], r: usize, seed: u64) -> (Vec<f32>, Vec<order::ClusterOrder>) {
    let (mut cen, mut parts) = (Vec::with_capacity(cnt.len() * n), Vec::with_capacity(cnt.len()));
    let mut a = 0;
    for (j, &c) in cnt.iter().enumerate() {
        let x = &x16[a * n..(a + c) * n];
        let m = centre_i8(x, n);
        let row = |i: usize, out: &mut [f32]| out.iter_mut().zip(&x[i * n..(i + 1) * n]).for_each(|(o, &h)| *o = f16_to_f32(h));
        parts.push(order::cluster(c, &row, &m, r, order::SAMPLE, order::PASSES, seed.wrapping_mul(256) + j as u64));
        cen.extend_from_slice(&m);
        a += c;
    }
    (cen, parts)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn split_orders_rows_by_leaf_and_keeps_every_row() {
        let n = 8;
        let m = 1000;
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(3);
        let x16: Vec<u16> = (0..m * n).map(|i| f32_to_f16(((i / n) % 4) as f32 + rng.gen::<f32>() * 0.1)).collect();
        let (perm, cnt) = split(&x16, n, 250, 7);
        assert_eq!(cnt.iter().sum::<usize>(), m);
        assert_eq!(cnt.len(), 4);
        let mut p = perm.clone();
        p.sort_unstable();
        assert_eq!(p, (0..m).collect::<Vec<_>>());
        // each leaf one of the four well-separated groups, its rows in their original order
        let mut a = 0;
        for &c in &cnt {
            let g: Vec<usize> = perm[a..a + c].iter().map(|&i| i % 4).collect();
            assert!(g.iter().all(|&x| x == g[0]));
            assert!(perm[a..a + c].windows(2).all(|w| w[0] < w[1]));
            a += c;
        }
        assert_eq!(split(&x16[..100 * n], n, 250, 7).1, vec![100]);
    }
}
