//! The cheap opening (less-work handover item 5; `theory/program/less-work/referee/referee-cheap-open.md`): a cluster
//! opened on the index path reads its group's tables (quantised once per (query, group, level), `q::GQ2::clut`) and
//! these per-row constants of the centre's part, instead of tables and an integer step of its own. Behind the runtime
//! switch `opts::CHEAP_OPEN`; nothing here is stored in the index: the constants are computed when the index is opened
//! (or built), from the centre's f32 weights (`Cl2::wm`) and the codebooks (`ExpTab::e`) in f64, never from the stored
//! 16-bit centre tables (`Index2::ctab`), which is the referee's mandatory repair.
//!
//! A unit's ideal entry is linear in the weights and a cluster's weights are w_q - alpha w_m, so a part's table sum
//! splits as S^q_P(x) - alpha S^m_P(x), S^m_P(x) = sum over the part's units u of sum_f w_m,f E_f(v_u(x)) (Lemma C1).
//!
//! - **Deterministic levels** (Lemma C1 (a), Theorem C3 and Proposition C4 (b)): est = q.m + alpha varpi_l(x) +
//!   eta S^q_l(x), with varpi_l(x) = m.r - eta S^m_l(x) the centre's remainder through level l, m.r and eta the reader's
//!   f32 values from the row's key. `wd[l]` holds varpi^_l(x), the f32 nearest to its f64 value, so the reader takes it
//!   where it took m.r (the integer thresholds and the float estimate alike); its error, at most `ewv` per cluster
//!   (eps_varpi of Proposition C4 (b), the largest over the deterministic levels), enters every interval and
//!   threshold as |alpha| ewv, unscaled by the dial.
//! - **Randomised levels** (Proposition C5): each part value becomes fl32(P^g - alpha b^_P(x)), one fused operation,
//!   with b^_P(x) the f32 nearest to S^m_P(x) (`br`), and its bound err'_P = err^g_P + 2^-23 P^g_max + 3 2^-24 |alpha| A_P;
//!   A_P (`ap`) bounds sum_u sum_f |w_m,f E_f(v)| over the part (the largest per unit, summed: at least the largest over
//!   the cluster's rows).
//!
//! The constants are functions of a row's codes and its cluster's centre: an index whose rows change (compaction to a
//! visible set, `Index2::compact`) has none (`Index2::cheap` is None) and its clusters open as before, switch or not.
//!
//! They are computed only when the switch is on as the index is opened or built (`when_on`): set `opts::CHEAP_OPEN`
//! before the open for the cheap opening to take effect. With the switch off then, the index has none, holds nothing
//! for them on the heap and reads no codes for them, and its clusters open as before whatever the switch says later.
use super::*;
use rayon::prelude::*;

/// 2^-24 and 2^-40 (the f32 rounding of a constant, and a bound on the f64 sums' relative error with room to spare:
/// a part's sum has at most 1,028 products, a deterministic remainder at most 256, Proposition C4).
const U24: f64 = 1.0 / 16777216.0;
const U40: f64 = 1.0 / 1099511627776.0;

/// The per-row constants of every cluster, computed when the index is opened.
pub struct Cheap {
    /// Per deterministic level l: varpi^_l(x) for every row, in row order, then 64 entries of padding (a block read in
    /// place may run past the last row).
    pub wd: Vec<Vec<f32>>,
    /// Per randomised level lr (level ndl + lr): b^_P(x) by cluster, part and row: cluster ci's part p, row i (from the
    /// cluster's first) at `boff[lr][ci] + p * rows + i`; 64 entries of padding at the end.
    pub br: Vec<Vec<f32>>,
    pub boff: Vec<Vec<usize>>,
    /// Per cluster: eps_varpi, the largest over its deterministic levels (score units; the reader adds |alpha| ewv).
    pub ewv: Vec<f64>,
    /// Per cluster, randomised level and part: A_P, rounded up.
    pub ap: Vec<Vec<Vec<f64>>>,
    /// Seconds the computation took (wall, on the calling pool's threads).
    pub secs: f64,
}

impl Cheap {
    /// Bytes held: one f32 per (row, level, part).
    pub fn bytes(&self) -> usize {
        self.wd.iter().chain(&self.br).map(|v| v.len() * 4).sum()
    }
}

/// One cluster's constants, before they are laid out.
struct One {
    wd: Vec<Vec<f32>>,      // [ndl][rows]
    br: Vec<Vec<Vec<f32>>>, // [nr][part][rows]
    ewv: f64,
    ap: Vec<Vec<f64>>,
}

/// Unit tables of a part of a level for the centre's weights: per unit the 16 f64 entries sum_f w_f E_f(v) (each
/// product of two f32 exact in f64), and the largest sum_f |w_f E_f(v)|.
pub fn unit_tabs(wm: &[f32], part: &Part, et: &ExpTab) -> (Vec<[f64; 16]>, f64) {
    let mut tabs = Vec::with_capacity(part.units());
    let mut amax = 0f64;
    for fs in &part.ufields {
        let mut t = [0f64; 16];
        let mut a = [0f64; 16];
        for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
            let f = &part.fields[fi as usize];
            let w = wm[f.widx as usize] as f64;
            for v in 0..16 {
                let p = w * et.e[f.eid as usize][v] as f64;
                t[v] += p;
                a[v] += p.abs();
            }
        }
        amax += a.iter().cloned().fold(0.0, f64::max);
        tabs.push(t);
    }
    (tabs, amax)
}

/// Adds to `acc` (one entry per row of the cluster) the sums over units u0..u0 + tabs.len() of the level's code rows
/// (`code`: the cluster's blocks of `units` rows of 16 bytes) through the unit tables.
fn add_rows(code: &[u8], units: usize, u0: usize, tabs: &[[f64; 16]], acc: &mut [f64]) {
    let rows = acc.len();
    for (b, blk) in acc.chunks_mut(BLK).enumerate() {
        let base = b * units * 16;
        for (k, t) in tabs.iter().enumerate() {
            let r = &code[base + (u0 + k) * 16..base + (u0 + k) * 16 + 16];
            for (i, x) in blk.iter_mut().enumerate() {
                let v = if i < 16 { r[i] & 15 } else { r[i - 16] >> 4 };
                *x += t[v as usize];
            }
        }
        let _ = rows;
    }
}

fn one(ix: &Index2, ci: usize) -> One {
    let c = &ix.cl[ci];
    let gp = &ix.groups[c.g];
    let (nl, ndl) = (ix.meta.nl(), ix.meta.ndl());
    let rows = c.r1 - c.r0;
    let wm = c.wm(gp);
    // the reader's eta and m.r from the key (run_cluster's f32 operations; `item_scale` is the reader's eta, which
    // verify mode checks)
    let mn = c.mn32;
    let mn2 = mn * mn;
    let (mut eta, mut mr) = (vec![0f64; rows], vec![0f64; rows]);
    for i in 0..rows {
        let ah = ix.ahat[c.r0 + i];
        let a = ah as f32 / 32767.0f32;
        eta[i] = crate::index::item_scale(ah, mn, gp.lamsum) as f64;
        mr[i] = (mn * a - mn2) as f64;
    }
    let mut sdet = vec![0f64; rows];
    let mut adet = 0f64;
    let mut out = One { wd: Vec::with_capacity(ndl), br: Vec::with_capacity(nl - ndl), ewv: 0.0, ap: Vec::with_capacity(nl - ndl) };
    for l in 0..nl {
        let lp = &gp.levels[l];
        let code = &ix.lcode[l][ix.coff[l][ci]..ix.coff[l][ci] + c.nblk * lp.units * 16];
        let mut u0 = 0;
        if l < ndl {
            for part in &lp.parts {
                let (tabs, a) = unit_tabs(&wm, part, &ix.etab);
                add_rows(code, lp.units, u0, &tabs, &mut sdet);
                adet += a;
                u0 += part.units();
            }
            // varpi^_l = fl32(m.r - eta S^m_l) from the f64 values; eps_varpi (Proposition C4 (b)):
            // 2^-24 max |varpi^| (taken as 2^-23 of the f32 value, which bounds the f64 one's rounding) and
            // 2^-40 max (|m.r| + eta A) for the f64 sums and operations
            let w: Vec<f32> = (0..rows).map(|i| (mr[i] - eta[i] * sdet[i]) as f32).collect();
            let wmax = w.iter().map(|&x| (x as f64).abs()).fold(0.0, f64::max);
            let rmax = (0..rows).map(|i| mr[i].abs() + eta[i] * adet).fold(0.0, f64::max);
            out.ewv = out.ewv.max((2.0 * U24 * wmax + U40 * rmax) * (1.0 + 1e-6) + 1e-300);
            out.wd.push(w);
        } else {
            let mut parts = Vec::with_capacity(lp.parts.len());
            let mut aps = Vec::with_capacity(lp.parts.len());
            for part in &lp.parts {
                let (tabs, a) = unit_tabs(&wm, part, &ix.etab);
                let mut s = vec![0f64; rows];
                add_rows(code, lp.units, u0, &tabs, &mut s);
                parts.push(s.iter().map(|&x| x as f32).collect::<Vec<f32>>());
                aps.push(a * (1.0 + 1e-12));
                u0 += part.units();
            }
            out.br.push(parts);
            out.ap.push(aps);
        }
    }
    out
}

/// The constants of `ix` when the switch `opts::CHEAP_OPEN` is on now, as the index is opened or built; else none.
pub fn when_on(ix: &Index2, log: &mut dyn FnMut(String)) -> Option<Arc<Cheap>> {
    if !super::opts::on(super::opts::CHEAP_OPEN) {
        return None;
    }
    let ch = build(ix);
    log(format!("cheap-open constants {:.3}s, {:.0} MB", ch.secs, ch.bytes() as f64 / 1e6));
    Some(Arc::new(ch))
}

/// Every cluster's constants (in parallel over the clusters, on the calling pool).
pub fn build(ix: &Index2) -> Cheap {
    let t = std::time::Instant::now();
    let (nl, ndl, k) = (ix.meta.nl(), ix.meta.ndl(), ix.k());
    let per: Vec<One> = (0..k).into_par_iter().map(|ci| one(ix, ci)).collect();
    let mut wd: Vec<Vec<f32>> = (0..ndl).map(|_| Vec::with_capacity(ix.nrows + 64)).collect();
    for o in &per {
        for (l, w) in o.wd.iter().enumerate() {
            wd[l].extend_from_slice(w);
        }
    }
    for w in &mut wd {
        w.resize(ix.nrows + 64, 0.0);
    }
    let nr = nl - ndl;
    let mut br: Vec<Vec<f32>> = vec![Vec::new(); nr];
    let mut boff: Vec<Vec<usize>> = vec![Vec::with_capacity(k); nr];
    for o in &per {
        for lr in 0..nr {
            boff[lr].push(br[lr].len());
            for p in &o.br[lr] {
                br[lr].extend_from_slice(p);
            }
        }
    }
    for b in &mut br {
        b.resize(b.len() + 64, 0.0);
    }
    let ewv = per.iter().map(|o| o.ewv).collect();
    let ap = per.into_iter().map(|o| o.ap).collect();
    Cheap { wd, br, boff, ewv, ap, secs: t.elapsed().as_secs_f64() }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The constants are the f64 sums of the centre's weights through the codebooks at each row's codes, rounded once:
    /// on synth4k, every row, level and part against a sum taken nibble by nibble.
    #[test]
    fn the_constants_are_the_centre_sums_at_the_rows_codes() {
        let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/testdata/synth4k");
        let (_, ix) = build2_for_test(dir);
        let ch = ix.cheap.as_ref().expect("an index built in memory has the constants");
        let (nl, ndl) = (ix.meta.nl(), ix.meta.ndl());
        for (ci, c) in ix.cl.iter().enumerate() {
            let gp = &ix.groups[c.g];
            let wm = c.wm(gp);
            let mut sdet = vec![0f64; c.r1 - c.r0];
            for l in 0..nl {
                let lp = &gp.levels[l];
                let mut u0 = 0;
                for (p, part) in lp.parts.iter().enumerate() {
                    for i in 0..c.r1 - c.r0 {
                        let mut s = 0f64;
                        for (k, fs) in part.ufields.iter().enumerate() {
                            let u = u0 + k;
                            let byte = ix.lcode[l][ix.coff[l][ci] + (i / BLK) * lp.units * 16 + u * 16 + (i % BLK) % 16];
                            let v = if i % BLK < 16 { byte & 15 } else { byte >> 4 } as usize;
                            for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
                                let f = &part.fields[fi as usize];
                                s += wm[f.widx as usize] as f64 * ix.etab.e[f.eid as usize][v] as f64;
                            }
                        }
                        if l < ndl {
                            sdet[i] += s;
                        } else {
                            let got = ch.br[l - ndl][ch.boff[l - ndl][ci] + p * (c.r1 - c.r0) + i];
                            assert!((got as f64 - s).abs() <= 2.0 * U24 * s.abs() + 1e-12 * ch.ap[ci][l - ndl][p], "cluster {ci} level {l} part {p} row {i}: {got} against {s}");
                        }
                    }
                    u0 += part.units();
                }
                if l < ndl {
                    for i in 0..c.r1 - c.r0 {
                        let ah = ix.ahat[c.r0 + i];
                        let (mn, a) = (c.mn32, ah as f32 / 32767.0f32);
                        let mr = (mn * a - mn * mn) as f64;
                        let eta = crate::index::item_scale(ah, mn, gp.lamsum) as f64;
                        let want = mr - eta * sdet[i];
                        let got = ch.wd[l][c.r0 + i] as f64;
                        assert!((got - want).abs() <= ch.ewv[ci], "cluster {ci} level {l} row {i}: varpi {got} against {want}, allowance {}", ch.ewv[ci]);
                    }
                }
            }
        }
        // compaction drops them: its clusters open as before
        let sub = ix.compact(&(0..ix.nrows as u32).step_by(3).collect::<Vec<_>>(), true);
        assert!(sub.cheap.is_none());
    }

    fn build2_for_test(dir: &str) -> (crate::index::Params, Index2) {
        let (p, mut ix) = crate::v2::opts::with_local(crate::v2::opts::CHEAP_OPEN, || super::super::build(dir, &BuildOptions::default(), &mut |_| {})).unwrap();
        // none with the switch off (`when_on`), as an open or build with it off makes them
        let ch = ix.cheap.take();
        assert!(when_on(&ix, &mut |_| {}).is_none());
        ix.cheap = ch;
        (p, ix)
    }
}
