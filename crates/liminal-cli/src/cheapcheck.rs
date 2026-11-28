//! The cheap opening's acceptance on a real index (less-work item 5; referee-cheap-open §8, tests 3 to 5): the
//! library's verify mode with the switch on, and the exact answers and rows per level with the switch on against off.
//!
//! `liminal --v2 --index DIR --opts 4 [--item-queries Q.npy] [--queries T.npy] --no-approx cheapcheck [--nq N] [--vcheck C]
//! [--cheap-built K]`: per query set (items, texts, and the three constructed sets of the referee's §6 on K clusters:
//! a centre's direction, a corpus row, and a centre with its group's deterministic coordinates projected out, which
//! makes the group's deterministic tables vanish up to the query's f16 rounding while alpha stays), N queries, each
//! against its exact scores (`exact_value2` on every row): threshold queries at answer sizes 10, 100, 1,000 and
//! 10,000, as planned and on the forced index path, tol 0 and 1e-3, with and without the taken-in rows' intervals;
//! with the switch off and on (`opts::CHEAP_OPEN`), verify on for the first C queries of each set. Exact k-NN at k 10
//! and 100 with the switch off and on. Prints one summary line per set (`CHEAPCHECK`).
use crate::run2::{arg_str, arg_usize, Ctx2};
use liminal::kernel::Stats;
use liminal::v2::q::*;
use liminal::v2::{opts, Index2};
use rayon::prelude::*;
use roaring::RoaringBitmap;

/// The queries of the referee's three constructed sets, on `k` clusters spread over the index.
fn constructed(ix: &Index2, k: usize) -> [Vec<Vec<f32>>; 3] {
    let (n, ndl) = (ix.n(), ix.meta.ndl());
    let unit = |v: Vec<f64>| {
        let s = v.iter().map(|x| x * x).sum::<f64>().sqrt();
        v.into_iter().map(|x| (x / s) as f32).collect::<Vec<f32>>()
    };
    let mut out: [Vec<Vec<f32>>; 3] = Default::default();
    for i in 0..k {
        let ci = i * ix.k() / k;
        let c = &ix.cl[ci];
        let m: Vec<f64> = ix.centres32[ci * n..(ci + 1) * n].iter().map(|&x| x as f64).collect();
        out[0].push(unit(m.clone()));
        let r = c.r0 + (i * 7919) % (c.r1 - c.r0).max(1);
        out[1].push(unit(ix.full_row_f16(r).iter().map(|&h| liminal::util::f16_to_f32(h) as f64).collect()));
        // the group's basis vectors of the coordinates its deterministic levels code (qv_c = vsc_c v8t_c . q),
        // projected out of the centre by least squares: B^T (B B^T)^-1 B m
        let gp = &ix.groups[c.g];
        let mut dc: Vec<usize> = gp.levels[..ndl].iter().flat_map(|lp| lp.parts.iter().flat_map(|p| p.fields.iter().map(|f| f.widx as usize))).filter(|&w| w < n).collect();
        dc.sort_unstable();
        dc.dedup();
        let b: Vec<Vec<f64>> = dc.iter().map(|&cc| gp.v8t[cc * n..(cc + 1) * n].iter().map(|&x| x as f64 * gp.vsc[cc]).collect()).collect();
        let d = b.len();
        let dot = |x: &[f64], y: &[f64]| x.iter().zip(y).map(|(a, b)| a * b).sum::<f64>();
        // Cholesky of B B^T (with a tiny ridge), then solve for y in (B B^T) y = B m
        let mut g = vec![0f64; d * d];
        for a in 0..d {
            for bb in 0..=a {
                g[a * d + bb] = dot(&b[a], &b[bb]);
            }
            g[a * d + a] *= 1.0 + 1e-12;
        }
        let mut l = vec![0f64; d * d];
        for a in 0..d {
            for bb in 0..=a {
                let s = g[a * d + bb] - (0..bb).map(|k| l[a * d + k] * l[bb * d + k]).sum::<f64>();
                l[a * d + bb] = if a == bb { s.max(1e-300).sqrt() } else { s / l[bb * d + bb] };
            }
        }
        let rhs: Vec<f64> = b.iter().map(|bv| dot(bv, &m)).collect();
        let mut y = vec![0f64; d];
        for a in 0..d {
            y[a] = (rhs[a] - (0..a).map(|k| l[a * d + k] * y[k]).sum::<f64>()) / l[a * d + a];
        }
        for a in (0..d).rev() {
            y[a] = (y[a] - (a + 1..d).map(|k| l[k * d + a] * y[k]).sum::<f64>()) / l[a * d + a];
        }
        let mut q = m.clone();
        for (a, bv) in b.iter().enumerate() {
            for (qq, &x) in q.iter_mut().zip(bv) {
                *qq -= y[a] * x;
            }
        }
        out[2].push(unit(q));
    }
    out
}

#[derive(Default)]
struct Tally {
    queries: usize,
    verified: usize,
    checked: u64,
    imp_checked: u64,
    viol_det: u64,
    viol_rand: u64,
    cert_viol: u64,
    imp_fail: u64,
    exact_diff: u64,  // tol 0 answers: switch-on set != switch-off set or != the exact set
    incl_fail: u64,   // tol > 0: outside S(t) .. S(t - tol)
    iv_fail: u64,     // a taken-in row's interval misses its score
    knn_diff: u64,    // exact k-NN id sets, on against off
    enter_off: Vec<u64>,
    enter_on: Vec<u64>,
    glut: u64,
    opened: u64,
}

pub fn run(c: &Ctx2) {
    let ix = &c.ix;
    let nl = ix.meta.nl();
    let nq = arg_usize("--nq", 50);
    let nchk = arg_usize("--vcheck", 10);
    let kcl = arg_usize("--cheap-built", 50);
    assert!(ix.cheap.is_some(), "the index has no cheap-open constants: open it with the switch on (--opts 4, opts::CHEAP_OPEN)");
    let con = constructed(ix, kcl);
    let sets: Vec<(&str, &[Vec<f32>])> = vec![("items", &c.items[..c.items.len().min(nq)]), ("texts", &c.texts[..c.texts.len().min(nq)]), ("centre", &con[0][..]), ("row", &con[1][..]), ("constructed", &con[2][..])];
    let plans = [("auto", c.plan), ("index", Plan { mode: PlanMode::Index, ..c.plan })];
    let sizes = [10usize, 100, 1000, 10000];
    let t0 = std::time::Instant::now();
    for (sname, qs) in sets {
        if qs.is_empty() {
            continue;
        }
        let mut ty = Tally { enter_off: vec![0; nl + 1], enter_on: vec![0; nl + 1], ..Default::default() };
        for (qi, q) in qs.iter().enumerate() {
            let pr0 = prep2(ix, q);
            let mut sc: Vec<(f64, u32)> = (0..ix.nrows).into_par_iter().map(|r| (exact_value2(ix, &pr0, r), r as u32)).collect();
            sc.sort_unstable_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
            let set_at = |t: f64| -> RoaringBitmap { sc.iter().take_while(|x| x.0 >= t).map(|x| x.1).collect() };
            let verify = qi < nchk;
            ty.queries += 1;
            ty.verified += verify as usize;
            for &sz in sizes.iter().filter(|&&s| s <= ix.nrows) {
                let t = sc[sz - 1].0;
                let exact = set_at(t);
                for (pname, plan) in plans {
                    for tol in [0.0, 1e-3] {
                        for want_iv in [false, true] {
                            let plan = Plan { tol, ..plan };
                            let run = |mask: u64, verify: bool| {
                                opts::set(mask);
                                let pr = prep2(ix, q);
                                let r = threshold2(ix, &pr, t, &Opts2 { vis: None, verify, want_iv, plan });
                                opts::set(0);
                                r
                            };
                            let off = run(0, false);
                            let on = run(opts::CHEAP_OPEN, verify);
                            let rows = |r: &ThrOut2| -> RoaringBitmap { r.rows.iter().copied().collect() };
                            let (a, b) = (rows(&off), rows(&on));
                            if tol == 0.0 {
                                if a != b || b != exact {
                                    ty.exact_diff += 1;
                                    println!("DIFF {sname} q{qi} size {sz} plan {pname} iv {want_iv}: on {} off {} exact {}", b.len(), a.len(), exact.len());
                                }
                            } else if !(exact.is_subset(&b) && b.is_subset(&set_at(t - tol))) {
                                ty.incl_fail += 1;
                                println!("INCL {sname} q{qi} size {sz} plan {pname} iv {want_iv}");
                            }
                            for &(r, lb, ub, _) in &on.iv {
                                let s = exact_value2(ix, &pr0, r as usize);
                                if !(lb as f64 <= s && s <= ub as f64) {
                                    ty.iv_fail += 1;
                                }
                            }
                            let st = &on.st;
                            ty.checked += st.checked;
                            ty.imp_checked += st.imp_checked;
                            ty.viol_det += st.viol_det;
                            ty.viol_rand += st.viol_rand;
                            ty.cert_viol += st.cert_viol;
                            ty.imp_fail += st.imp_fail;
                            ty.glut += st.cyc2[Q_NGLUT];
                            if tol == 0.0 && !want_iv && pname == "index" {
                                for l in 0..=nl {
                                    ty.enter_off[l] += off.st.enter[l];
                                    ty.enter_on[l] += st.enter[l];
                                }
                                ty.opened += st.clusters_open;
                            }
                        }
                    }
                }
            }
            for k in [10, 100] {
                for (_, plan) in plans {
                    let ids = |mask: u64| {
                        opts::set(mask);
                        let r = knn2(ix, q, k, None, plan);
                        opts::set(0);
                        r.ents.iter().map(|x| x.1).collect::<std::collections::BTreeSet<u32>>()
                    };
                    let (a, b) = (ids(0), ids(opts::CHEAP_OPEN));
                    let want: std::collections::BTreeSet<u32> = sc[..k].iter().map(|x| ix.row_ent[x.1 as usize]).collect();
                    // ties at the k-th score may be broken either way: compare with the exact set where the k-th and
                    // (k+1)-th scores differ
                    let tie = sc.len() > k && sc[k - 1].0 == sc[k].0;
                    if a != b || (!tie && b != want) {
                        ty.knn_diff += 1;
                        println!("KNN {sname} q{qi} k {k}: on {:?} off {:?}", b.len(), a.len());
                    }
                }
            }
        }
        let rel: Vec<String> = (0..nl).map(|l| format!("{:+.3}%", (ty.enter_on[l] as f64 / ty.enter_off[l].max(1) as f64 - 1.0) * 100.0)).collect();
        println!(
            "CHEAPCHECK {sname}: {} queries ({} verified), {:.0}s; verify: {} intervals checked, viol_det {}, viol_rand {}, {} decisions checked, imp_fail {}, cert_viol {}; tol 0 answers differing {}; tol > 0 outside S(t)..S(t-tol) {}; intervals missing {}; exact k-NN id sets differing {}; group tables built {}; rows entering each level (index path, tol 0): off {:?} on {:?} ({}); clusters opened {}",
            ty.queries, ty.verified, t0.elapsed().as_secs_f64(), ty.checked, ty.viol_det, ty.viol_rand, ty.imp_checked, ty.imp_fail, ty.cert_viol, ty.exact_diff, ty.incl_fail, ty.iv_fail, ty.knn_diff, ty.glut, ty.enter_off, ty.enter_on, rel.join(", "), ty.opened
        );
    }
    let _ = Stats::new(1);
    let _ = arg_str("--results", "");
}
