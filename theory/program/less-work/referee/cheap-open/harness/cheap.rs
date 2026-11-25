//! Referee harness for "the cheap parent" (theory/program/less-work/referee/referee-cheap-open.md).
//!
//! For sampled (query, cluster) pairs of a built index it compares, row by row and level by level,
//!   today's cluster tables (kern::combine_lut at the cluster's alpha), on the integer step and on the float steps,
//! with
//!   the proposal: the group's tables alone (kern::combine_lut at alpha = 0, so the kernel's own arithmetic and
//!   error bound), plus -alpha times a per-row constant B (the row's codes against the centre's weights).
//! The reference is the ideal table sum in f64 on the f32 weights wq - alpha wm (what verify mode calls the real
//! table sum). It records (a) the worst |computed - ideal| over the bound, for both; (b) the bounds themselves;
//! (c) each row's half-width under both, and the rows each level passes at the true k-th best score.
//! Nothing in the library is changed: this file only reads its public items.
//!
//! Use: liminal --v2 --index DIR --results OUTDIR --no-approx [--queries Q.npy] cheap --nq N, with the environment
//! CHEAP_OUT=records.jsonl (one line per (query, cluster) pair), CHEAP_CL=clusters per query (nearest by centre
//! score; two far ones are added), CHEAP_PSI (level width, default 4.5), CHEAP_K (default 10), CHEAP_ADV=1|2|3 for
//! the constructed query sets (a centre's direction; a corpus row; a centre with the deterministic coordinates
//! projected out), CHEAP_DEBUG to print the stored centre tables' bounds. Schemes in the records' `enter` and
//! `taken`: today exact, one-scalar exact, today approximate, one-scalar approximate, per-part exact, per-part
//! approximate. See theory/program/less-work/referee/cheap-open/summarise.py for the other fields.
use crate::run2::*;
use liminal::index::item_scale;
use liminal::kernel::Stats;
use liminal::util::Timer;
use liminal::v2::kern::*;
use liminal::v2::q::*;
use liminal::v2::*;
use std::io::Write;

const UF: f64 = 1.0 / 16777216.0;

/// Slot i's nibble in unit row u of block b of a level's codes (units rows of 16 bytes a block).
#[inline(always)]
fn nibble(codes: &[u8], units: usize, i: usize, u: usize) -> usize {
    let (b, s) = (i / 32, i % 32);
    let byte = codes[b * units * 16 + u * 16 + (s & 15)];
    (if s < 16 { byte & 15 } else { byte >> 4 }) as usize
}

fn entry(lut: &LevelLut, u: usize, e: usize) -> f64 {
    (((lut.hi[u * 16 + e] as u32) << 8) | lut.lo[u * 16 + e] as u32) as f64
}

/// f64 tables of f32 weights w over a level's units (verify mode's reference).
fn tab64(w: &[f32], lp: &LevelPlan, et: &ExpTab) -> Vec<[f64; 16]> {
    let mut out = Vec::with_capacity(lp.units);
    for part in &lp.parts {
        for fs in &part.ufields {
            let mut tv = [0f64; 16];
            for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
                let f = &part.fields[fi as usize];
                let wv = w[f.widx as usize] as f64;
                for e in 0..16 {
                    tv[e] += wv * et.e[f.eid as usize][e] as f64;
                }
            }
            out.push(tv);
        }
    }
    out
}

fn quant(v: &mut Vec<f64>, q: f64) -> f64 {
    if v.is_empty() {
        return f64::NAN;
    }
    v.sort_by(|a, b| a.partial_cmp(b).unwrap());
    v[((v.len() - 1) as f64 * q).round() as usize]
}
fn stats(v: &mut Vec<f64>) -> serde_json::Value {
    if v.is_empty() {
        return serde_json::json!({"n": 0});
    }
    let n = v.len();
    let mean = v.iter().sum::<f64>() / n as f64;
    serde_json::json!({"n": n, "mean": mean, "p50": quant(v, 0.5), "p90": quant(v, 0.9), "p99": quant(v, 0.99), "max": quant(v, 1.0)})
}

pub fn run(c: &Ctx2, nq: usize) {
    let ix = &c.ix;
    let (nl, ndl, n) = (ix.meta.nl(), ix.meta.ndl(), ix.n());
    let env = |k: &str, d: f64| std::env::var(k).ok().and_then(|v| v.parse::<f64>().ok()).unwrap_or(d);
    let ncl = env("CHEAP_CL", 16.0) as usize;
    let psi = env("CHEAP_PSI", 4.5);
    let kk = env("CHEAP_K", 10.0) as usize;
    let qskip = env("CHEAP_QSKIP", 0.0) as usize;
    let outp = std::env::var("CHEAP_OUT").expect("CHEAP_OUT=path of the jsonl output");
    let mut outf = std::io::BufWriter::new(std::fs::File::create(&outp).unwrap());
    let fl = c.flat();
    let plan = Plan::default();
    // CHEAP_ADV=1: queries a cluster's own centre direction; =2: rows of the corpus (each against its own cluster first)
    let adv = env("CHEAP_ADV", 0.0) as usize;
    let advq: Vec<Vec<f32>> = (0..if adv > 0 { nq } else { 0 }).map(|s| {
        let ci = ((s + qskip) * 101 + 11) % ix.k();
        if adv == 1 {
            let m = &ix.centres32[ci * n..(ci + 1) * n];
            let nm = m.iter().map(|&x| x as f64 * x as f64).sum::<f64>().sqrt();
            m.iter().map(|&x| (x as f64 / nm) as f32).collect()
        } else if adv == 3 {
            // the centre with the basis vectors of the deterministic levels' coordinates projected out (modified
            // Gram-Schmidt, twice): V^T q vanishes on those coordinates up to the query's f16 rounding, so the group's
            // deterministic tables are nearly zero while alpha is not
            let gp = &ix.groups[ix.cl[ci].g];
            let mut used: Vec<usize> = gp.levels[..ndl].iter().flat_map(|lp| lp.parts.iter().flat_map(|p| p.fields.iter().map(|f| f.widx as usize))).collect();
            used.sort_unstable();
            used.dedup();
            let mut basis: Vec<Vec<f64>> = Vec::new();
            for &cc in &used {
                let mut v: Vec<f64> = gp.v8t[cc * n..(cc + 1) * n].iter().map(|&x| x as f64).collect();
                for _ in 0..2 {
                    for b in &basis {
                        let d: f64 = v.iter().zip(b).map(|(a, b)| a * b).sum();
                        v.iter_mut().zip(b).for_each(|(a, b)| *a -= d * b);
                    }
                }
                let nv = v.iter().map(|x| x * x).sum::<f64>().sqrt();
                if nv > 1e-9 {
                    v.iter_mut().for_each(|x| *x /= nv);
                    basis.push(v);
                }
            }
            let mut q: Vec<f64> = ix.centres32[ci * n..(ci + 1) * n].iter().map(|&x| x as f64).collect();
            for _ in 0..2 {
                for b in &basis {
                    let d: f64 = q.iter().zip(b).map(|(a, b)| a * b).sum();
                    q.iter_mut().zip(b).for_each(|(a, b)| *a -= d * b);
                }
            }
            let nq_ = q.iter().map(|x| x * x).sum::<f64>().sqrt();
            q.iter().map(|&x| (x / nq_) as f32).collect()
        } else {
            let cl = &ix.cl[ci];
            let mut x = vec![0f64; n];
            ix.full_row_f64(cl.r0 + (s * 7919) % (cl.r1 - cl.r0).max(1), &mut x);
            x.iter().map(|&v| v as f32).collect()
        }
    }).collect();
    let qs: Vec<&Vec<f32>> = if adv > 0 { advq.iter().collect() } else { c.texts.iter().skip(qskip).take(nq).collect() };
    println!("[cheap] {} queries, {} clusters each, psi {psi}, k {kk}; n {n}, levels {ndl} + {}; kstep {:?} kbits {:?}", qs.len(), ncl, nl - ndl, ix.groups[0].kstep, ix.groups[0].kbits);
    println!("[cheap] rates g0 {:?}; thchg {:?}; csgl {:?}; units {:?}", ix.groups[0].rates, ix.groups[0].thchg, ix.groups[0].csgl, ix.groups[0].levels.iter().map(|l| (l.units, l.parts.iter().map(|p| (p.j, p.units())).collect::<Vec<_>>())).collect::<Vec<_>>());
    for (l, lp) in ix.groups[0].levels.iter().enumerate() {
        let mut ws: Vec<usize> = lp.parts.iter().flat_map(|p| p.fields.iter().map(|f| f.widx as usize)).collect();
        ws.sort_unstable();
        ws.dedup();
        let sig: Vec<f32> = ws.iter().take(6).map(|&w| if w < n { ix.groups[0].sig[w] } else { f32::NAN }).collect();
        println!("[cheap] level {l}: {} fields over {} distinct weights, from {} to {}; sig of the first {:?}; sig range over all coords [{:.3e}, {:.3e}]", lp.parts.iter().map(|p| p.fields.len()).sum::<usize>(), ws.len(), ws[0], ws[ws.len() - 1], sig,
            ix.groups[0].sig.iter().cloned().fold(f32::INFINITY, f32::min), ix.groups[0].sig.iter().cloned().fold(0f32, f32::max));
    }
    let ost = ix.order.as_ref().expect("order state");
    let mut sv = State::default();
    let tm = Timer::new();
    for (qi, q) in qs.iter().enumerate() {
        let pr = prep2(ix, q).unit();
        // the true k-th best score, in the scaled query's units
        let mut sc = fl.scores(&pr.q32);
        sc.sort_by(|a, b| b.partial_cmp(a).unwrap());
        let t = sc[kk - 1] as f64;
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        let qms: Vec<f64> = (0..ix.k()).map(|ci| pr.qm(ix, ci)).collect();
        let mut order: Vec<usize> = (0..ix.k()).collect();
        order.sort_by(|&a, &b| qms[b].partial_cmp(&qms[a]).unwrap());
        // the nearest clusters by centre score, and two far ones for the regime where alpha is small
        let mut cls: Vec<usize> = order[..ncl.min(order.len())].to_vec();
        if adv > 0 {
            // the cluster the query was made from, first
            let src = ((qi + qskip) * 101 + 11) % ix.k();
            cls.retain(|&x| x != src);
            cls.insert(0, src);
        }
        cls.push(order[order.len() / 4]);
        cls.push(order[order.len() / 2]);
        for (rank, &ci) in cls.iter().enumerate() {
            let cl = &ix.cl[ci];
            let gp = &ix.groups[cl.g];
            let nc = cl.r1 - cl.r0;
            if nc == 0 {
                continue;
            }
            let mut st = Stats::new(nl);
            let gq = get_gq2(ix, &pr, cl.g, &mut st);
            let qm = qms[ci];
            // the cluster as a threshold query opens it: integer deterministic levels, combined tables
            let mut cq = open_cluster(ix, ci, gq, &pr, qm, plan, true);
            let alr = cq.alr;
            let a64 = alr as f64;
            let sigma_c = cq.int.as_ref().unwrap().sigma;
            let rot = cq.enter_rand(ix, ci, gq, &pr, &mut st);
            // the level width of approximate k-NN at psi and the running k-th best t (KnnReader::width)
            let coef = ost.coefs_of(ci, n, &pr.q32);
            let tau2 = w2_tau2(ix, ci, gq, a64, &coef[..ost.r]);
            let lam = &ost.lam[ci * ost.r..(ci + 1) * ost.r];
            let (v, pp) = coef[..ost.r].iter().zip(lam).fold((0f64, 0f64), |(v, pp), (&x, &l)| (v + l as f64 * x as f64 * x as f64, pp + x as f64 * x as f64));
            let sig_cl = (v + ost.rest(ci) * (qq - pp).max(0.0)).max(0.0).sqrt();
            cq.set_width(ix, ci, psi, &tau2, (t - cq.qm as f64) / sig_cl, sig_cl);
            let ddial: Vec<f64> = (0..ndl).map(|l| cq.ddial[l] as f64).collect();
            let dmax = ddial.iter().cloned().fold(0f64, f64::max);
            let (dwa, fixed, ewdet, qmf) = (cq.dwa, cq.fixed as f64, cq.ewdet as f64, cq.qm as f64);
            let ewj = cq.ewj;
            let nd = cq.nd;
            // tables: the group's f32 tables, the centre's stored ones
            let gts: Vec<&GTab> = (0..nl).map(|l| gq.gtab[l].get_or_init(|| unsafe { group_tab(&rot.wq, &gp.levels[l], &ix.etab) })).collect();
            let cts = &ix.ctab[ci];
            if std::env::var("CHEAP_DEBUG").is_ok() {
                // the stored centre tables' bound per level: its grid part n_p sigma_m / 2 against the whole
                for l in 0..nl {
                    let grid: f64 = gp.levels[l].parts.iter().zip(&cts[l].step).map(|(p, &s)| p.units() as f64 * s as f64 * 0.5).sum();
                    println!("[cheap-debug] q {qi} cluster {ci} level {l}: centre-table bound err_m {:.3e}, of which grid {:.3e} ({:.2})", cts[l].err.iter().sum::<f64>(), grid, grid / cts[l].err.iter().sum::<f64>());
                }
            }
            // the group's integer step: the units' ranges of the group's tables alone (det_spans at alpha = 0)
            let (s_c, m_c) = unsafe { det_spans(&gts[..ndl], &cts[..ndl], &gp.levels[..ndl], alr) };
            let (s_g, m_g) = unsafe { det_spans(&gts[..ndl], &cts[..ndl], &gp.levels[..ndl], 0.0) };
            let units_det = det_units(&gp.levels[..ndl]);
            let budget = (256 * IHMAX - 3 * units_det as i64) as f64;
            let sigma_g = ((s_g * (1.0 + 1.0 / 512.0) / budget).max(m_g * (1.0 + 1.0 / 512.0) / 65533.0) as f32).max(1e-30);
            let mk = |l: usize, alpha: f32, step: Option<f32>| {
                let mut lut = LevelLut::default();
                unsafe { combine_lut(gts[l], &cts[l], &gp.levels[l], alpha, step, &mut lut) };
                lut
            };
            let lut_ci: Vec<LevelLut> = (0..ndl).map(|l| mk(l, alr, Some(sigma_c))).collect();
            let lut_gi: Vec<LevelLut> = (0..ndl).map(|l| mk(l, 0.0, Some(sigma_g))).collect();
            let lut_cf: Vec<LevelLut> = (0..nl).map(|l| mk(l, alr, None)).collect();
            let lut_gf: Vec<LevelLut> = (0..nl).map(|l| mk(l, 0.0, None)).collect();
            let wm = cl.wm(gp);
            let tq: Vec<Vec<[f64; 16]>> = (0..nl).map(|l| tab64(&rot.wq, &gp.levels[l], &ix.etab)).collect();
            let tmm: Vec<Vec<[f64; 16]>> = (0..nl).map(|l| tab64(&wm, &gp.levels[l], &ix.etab)).collect();
            // per row: sums by (level, part)
            let np: Vec<usize> = (0..nl).map(|l| gp.levels[l].parts.len()).collect();
            let poff: Vec<usize> = (0..nl).scan(0, |a, l| { let o = *a; *a += np[l]; Some(o) }).collect();
            let npt: usize = np.iter().sum();
            // ideal query part, ideal centre part, centre part from the stored tables, integer sums of the four tables
            let mut aq = vec![0f64; nc * npt];
            let mut bm = vec![0f64; nc * npt];
            let mut bth = vec![0f64; nc * npt];
            let mut sci = vec![0f64; nc * npt];
            let mut sgi = vec![0f64; nc * npt];
            let mut scf = vec![0f64; nc * npt];
            let mut sgf = vec![0f64; nc * npt];
            let mut max_th_g = 0f64;
            let mut babs = vec![0f64; nc * ndl]; // sum of |centre entries| a row reads at each deterministic level
            for l in 0..nl {
                let lp = &gp.levels[l];
                let nblk = (nc + 31) / 32;
                let codes = &ix.lcode[l][ix.coff[l][ci]..ix.coff[l][ci] + nblk * lp.units * 16];
                for i in 0..nc {
                    let mut u = 0;
                    for (p, part) in lp.parts.iter().enumerate() {
                        let o = i * npt + poff[l] + p;
                        let sm = cts[l].step[p] as f64;
                        for _ in 0..part.units() {
                            let e = nibble(codes, lp.units, i, u);
                            aq[o] += tq[l][u][e];
                            bm[o] += tmm[l][u][e];
                            if l < ndl {
                                babs[i * ndl + l] += tmm[l][u][e].abs();
                            }
                            bth[o] += sm * cts[l].th[u][e] as f64;
                            scf[o] += entry(&lut_cf[l], u, e);
                            sgf[o] += entry(&lut_gf[l], u, e);
                            if l < ndl {
                                sci[o] += entry(&lut_ci[l], u, e);
                                sgi[o] += entry(&lut_gi[l], u, e);
                            }
                            u += 1;
                        }
                        bth[o] += cts[l].off[p];
                    }
                }
            }
            // ---- soundness of the table sums ----
            // deterministic, integer step, cumulative through each level
            let (mut dc, mut dg) = (vec![0f64; ndl], vec![0f64; ndl]);
            let (mut bc, mut bg) = (vec![0f64; ndl], vec![0f64; ndl]);
            let (mut erm, mut qsum_g) = (vec![0f64; ndl], 0f64);
            for l in 0..ndl {
                let prev = if l > 0 { (dc[l - 1], dg[l - 1], bc[l - 1], bg[l - 1], erm[l - 1]) } else { (0.0, 0.0, 0.0, 0.0, 0.0) };
                dc[l] = prev.0 + lut_ci[l].parts.iter().map(|p| p.err as f64).sum::<f64>() * (1.0 + 1e-6);
                dg[l] = prev.1 + lut_gi[l].parts.iter().map(|p| p.err as f64).sum::<f64>() * (1.0 + 1e-6);
                bc[l] = prev.2 + lut_ci[l].parts.iter().map(|p| p.off as f64).sum::<f64>();
                bg[l] = prev.3 + lut_gi[l].parts.iter().map(|p| p.off as f64).sum::<f64>();
                erm[l] = prev.4 + cts[l].err.iter().sum::<f64>();
                qsum_g += lut_gi[l].qsum;
            }
            let mut rs_c = vec![0f64; ndl]; // worst |computed - ideal| / bound, today
            let mut rs_g = vec![0f64; ndl]; // proposal, B exact (f32-rounded), bound dg + |alpha| u |B|
            let mut rs_gt = vec![0f64; ndl]; // proposal with B from the stored centre tables, bound dg alone (the accounting of RESULTS 4.3)
            let mut rs_gt2 = vec![0f64; ndl]; // the same, bound dg + |alpha| err_m
            // per row cumulative deterministic sums (kept for the cascade)
            let mut adet_c = vec![0f64; nc * ndl];
            let mut adet_g = vec![0f64; nc * ndl];
            let mut bdet = vec![0f64; nc * ndl]; // B (f32-rounded), cumulative
            let mut b64 = vec![0f64; nc * ndl]; // B in f64, cumulative
            let mut idl = vec![0f64; nc * ndl]; // the ideal table sum, cumulative
            let mut thg = vec![0i64; nc * ndl]; // Theta of the group's integer tables, cumulative
            for i in 0..nc {
                let (mut ideal, mut ac, mut ag, mut b, mut bt, mut th) = (0f64, 0f64, 0f64, 0f64, 0f64, 0f64);
                for l in 0..ndl {
                    for p in 0..np[l] {
                        let o = i * npt + poff[l] + p;
                        ideal += aq[o] - a64 * bm[o];
                        ac += sigma_c as f64 * sci[o];
                        ag += sigma_g as f64 * sgi[o];
                        th += sgi[o];
                        b += bm[o];
                        bt += bth[o];
                    }
                    let b32 = b as f32 as f64;
                    let vc = bc[l] + ac;
                    let vg = bg[l] + ag;
                    rs_c[l] = rs_c[l].max((vc - ideal).abs() / dc[l]);
                    rs_g[l] = rs_g[l].max((vg - a64 * b32 - ideal).abs() / (dg[l] + a64.abs() * UF * b32.abs()));
                    rs_gt[l] = rs_gt[l].max((vg - a64 * bt - ideal).abs() / dg[l]);
                    rs_gt2[l] = rs_gt2[l].max((vg - a64 * bt - ideal).abs() / (dg[l] + a64.abs() * erm[l]));
                    adet_c[i * ndl + l] = vc;
                    adet_g[i * ndl + l] = vg - a64 * b32;
                    bdet[i * ndl + l] = b32;
                    b64[i * ndl + l] = b;
                    idl[i * ndl + l] = ideal;
                    thg[i * ndl + l] = th as i64;
                    max_th_g = max_th_g.max(th);
                }
            }
            // float steps, per (level, part), and cumulative per block for the randomised levels
            let mut rf_c = vec![0f64; nl];
            let mut rf_g = vec![0f64; nl];
            for l in 0..nl {
                for p in 0..np[l] {
                    let (pc, pg) = (&lut_cf[l].parts[p], &lut_gf[l].parts[p]);
                    for i in 0..nc {
                        let o = i * npt + poff[l] + p;
                        let ideal = aq[o] - a64 * bm[o];
                        let b32 = bm[o] as f32 as f64;
                        rf_c[l] = rf_c[l].max((pc.off as f64 + pc.scale as f64 * scf[o] - ideal).abs() / pc.err as f64);
                        rf_g[l] = rf_g[l].max((pg.off as f64 + pg.scale as f64 * sgf[o] - a64 * b32 - ideal).abs() / (pg.err as f64 + a64.abs() * UF * b32.abs()));
                    }
                }
            }
            // ---- the widths and the rows each level passes ----
            // per row: scale, m.r
            let mut srow = vec![0f64; nc];
            let mut mrow = vec![0f64; nc];
            for i in 0..nc {
                let ah = ix.ahat[cl.r0 + i];
                srow[i] = item_scale(ah, cl.mn32, gp.lamsum) as f64;
                let a = ah as f32 / 32767.0f32;
                mrow[i] = (cl.mn32 * a - cl.mn32 * cl.mn32) as f64;
            }
            // ---- the proposal's integer decisions, with the library's own thresholds (int_thresholds) and margins (rtab):
            // the group's Theta against per-level thresholds computed from varpi = m.r - eta B in place of m.r, the fixed
            // term widened by |alpha| eps_varpi; each decision checked against the real certificate in f64
            // (est = qm + alpha m.r + eta s_ideal, hh = dwa rho (1 + 1e-6) + fixed + eta ewdet, as check_det has them);
            // c_in = t - tol + fixed + |alpha| eps - qm, c_out = t - psi_max fixed - |alpha| eps - qm (Theorem C3)
            let mut dchk = [0u64; 6]; // decisions in, out; not implied in, out; within 1e-3 hh of the boundary; unused
            {
                let pad = (nc + 63) / 32 * 32;
                let mut s32 = vec![1f32; pad];
                let mut mr32 = vec![0f32; pad];
                for i in 0..nc {
                    s32[i] = srow[i] as f32;
                    mr32[i] = mrow[i] as f32;
                }
                let mut ist = vec![0i16; pad * IROWS];
                let mut eps_v = 0f64;
                let mut vp = vec![vec![0f32; pad]; ndl];
                for i in 0..nc {
                    let mut cum = 0f64;
                    for l in 0..ndl {
                        cum += babs[i * ndl + l];
                        let v = mrow[i] - srow[i] * b64[i * ndl + l];
                        vp[l][i] = v as f32;
                        eps_v = eps_v.max(UF * (vp[l][i] as f64).abs() + 2f64.powi(-44) * (mrow[i].abs() + srow[i] * cum));
                    }
                }
                let fixed2 = fixed + a64.abs() * eps_v;
                for l in 0..ndl {
                    let lp_dw = dwa[l] as f64 * gp.pconst[l] as f64 * (1.0 + 1e-6);
                    let (bgl, egl, sg) = (bg[l], dg[l], sigma_g as f64);
                    let rho: Vec<f64> = (0..nc).map(|i| det_norm(ix, ci, l, cl.r0 + i)).collect();
                    let code: Vec<usize> = (0..nc).map(|i| {
                        let byte = ix.lscal[l][ix.soff[l][ci] + (i / 32) * gp.levels[l].srows * 16 + ((i % 32) & 15)];
                        (if i % 32 < 16 { byte & 15 } else { byte >> 4 }) as usize
                    }).collect();
                    for (mode, dl, dmx_) in [(0, 1.0f64, 1.0f64), (1, ddial[l], dmax)] {
                        let mut rin = [None; 16];
                        let mut rout = [None; 16];
                        for nn in 0..15 {
                            let x = lp_dw * gp.ntab[l][nn] as f64 + ewdet;
                            rin[nn] = Some((x + egl - bgl) / sg);
                            rout[nn] = Some((bgl + egl + dl * x) / sg);
                        }
                        let rt = rtab(&rin, &rout);
                        let marg = |cd: usize| -> Option<(i64, i64)> {
                            if rt.sent >> cd & 1 == 1 || rt.sent >> (16 + cd) & 1 == 1 {
                                return None;
                            }
                            Some((256 * rt.w[0][cd] as i64 + rt.w[1][cd] as i64, 256 * rt.w[2][cd] as i64 + rt.w[3][cd] as i64))
                        };
                        // thresholds: the true k-th best, then, for a few rows, the values of t at which the row's own
                        // integer decision flips (in and out), and their neighbours
                        let mut ts: Vec<(f64, f64)> = vec![(t, 0.0), (t, 1e-3)];
                        for pick in 0..3 {
                            let i = (pick * 389 + 7 * (qi + l)) % nc;
                            if let Some((ri, ro)) = marg(code[i]) {
                                let base = qmf + a64 * vp[l][i] as f64;
                                let ti = base + srow[i] * sg * (thg[i * ndl + l] - ri) as f64 - fixed2;
                                let to = base + srow[i] * sg * (thg[i * ndl + l] + ro) as f64 + dmx_ * fixed + a64.abs() * eps_v;
                                for k in [-4i32, -1, 0, 1, 4] {
                                    ts.push((ti * (1.0 + k as f64 * 2f64.powi(-51)), 0.0));
                                    ts.push((to * (1.0 + k as f64 * 2f64.powi(-51)), 0.0));
                                }
                            }
                        }
                        for &(tt, tol) in &ts {
                            let cin = tt - tol + fixed2 - qmf;
                            let cout = tt - dmx_ * fixed - a64.abs() * eps_v - qmf;
                            unsafe { int_thresholds(&s32, &vp[l], nc, cin, cout, a64, tt.abs() + fixed2.abs() + qmf.abs(), sg, &mut ist) };
                            for i in 0..nc {
                                let Some((ri, ro)) = marg(code[i]) else { continue };
                                let tin = 256 * ist[ip(i, 2)] as i64 + ist[ip(i, 3)] as i64;
                                let tout = 256 * ist[ip(i, 4)] as i64 + ist[ip(i, 5)] as i64;
                                let th = thg[i * ndl + l];
                                let (inn, out) = (th - ri >= tin, th + ro < tout);
                                if !inn && !out {
                                    continue;
                                }
                                let est = qmf + a64 * mrow[i] + srow[i] * idl[i * ndl + l];
                                let hh = dwa[l] as f64 * rho[i] * (1.0 + 1e-6) + fixed + srow[i] * ewdet;
                                if inn {
                                    dchk[0] += 1;
                                    if !(est - hh >= tt - tol) {
                                        dchk[2] += 1;
                                    }
                                    if (est - hh - (tt - tol)).abs() < 1e-3 * hh {
                                        dchk[4] += 1;
                                    }
                                }
                                if out {
                                    dchk[1] += 1;
                                    // what check_det asks of an out decision, at any dial (the rounding of varpi is not scaled by it)
                                    if !(est + dl * hh < tt) {
                                        dchk[3] += 1;
                                    }
                                    if (est + dl * hh - tt).abs() < 1e-3 * hh {
                                        dchk[4] += 1;
                                    }
                                }
                            }
                        }
                        let _ = mode;
                    }
                }
                let _ = mr32;
            }
            // the candidates the sorted range leaves at t
            let (_u0, _u1, d0, d1) = sorted_range2(ix, ci, &cut_params2(ix, ci, &pr, qm), t);
            // cascades: [scheme c/g][mode exact/approx]: live flags
            // schemes: today; the proposal with one scalar a row and level; the proposal with a scalar per part
            let mut live = [[vec![false; nc], vec![false; nc]], [vec![false; nc], vec![false; nc]], [vec![false; nc], vec![false; nc]]];
            for s in 0..3 {
                for m in 0..2 {
                    for i in d0 - cl.r0..d1 - cl.r0 {
                        live[s][m][i] = true;
                    }
                }
            }
            let mut enter = vec![[[0u64; 2]; 3]; nl + 1];
            let mut taken = vec![[[0u64; 2]; 3]; nl];
            let mut wrel: Vec<serde_json::Value> = Vec::new();
            let mut wrel_all: Vec<serde_json::Value> = Vec::new();
            let mut wrel_out: Vec<serde_json::Value> = Vec::new();
            let mut share: Vec<serde_json::Value> = Vec::new();
            for l in 0..ndl {
                let (mut v_ex, mut v_all, mut v_out, mut v_sh_c, mut v_sh_g) = (Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new());
                for s in 0..3 {
                    for m in 0..2 {
                        enter[l][s][m] = live[s][m].iter().filter(|&&x| x).count() as u64;
                    }
                }
                for i in 0..nc {
                    let row = cl.r0 + i;
                    let s = srow[i];
                    let rho = det_norm(ix, ci, l, row);
                    let esc = {
                        let byte = ix.lscal[l][ix.soff[l][ci] + (i / 32) * gp.levels[l].srows * 16 + ((i % 32) & 15)];
                        (if i % 32 < 16 { byte & 15 } else { byte >> 4 }) == 15
                    };
                    let hvar = dwa[l] as f64 * rho * (1.0 + 1e-6) + s * ewdet;
                    let dgl = dg[l] + a64.abs() * UF * bdet[i * ndl + l].abs();
                    let hh = [hvar + s * dc[l] + fixed, hvar + s * dgl + fixed, hvar + s * dgl + fixed];
                    let est = [qmf + a64 * mrow[i] + s * adet_c[i * ndl + l], qmf + a64 * mrow[i] + s * adet_g[i * ndl + l], qmf + a64 * mrow[i] + s * adet_g[i * ndl + l]];
                    let rel = hh[1] / hh[0] - 1.0;
                    v_all.push(rel);
                    if live[0][0][i] {
                        v_ex.push(rel);
                        v_sh_c.push(s * dc[l] / hh[0]);
                        v_sh_g.push(s * dgl / hh[1]);
                    }
                    // the out side at the level width: psi_l on the stored-norm term, the table error whole, psi_max on the fixed term
                    let wo = [ddial[l] * hvar + s * dc[l] + dmax * fixed, ddial[l] * hvar + s * dgl + dmax * fixed, ddial[l] * hvar + s * dgl + dmax * fixed];
                    if live[0][1][i] {
                        v_out.push(wo[1] / wo[0] - 1.0);
                    }
                    for sch in 0..3 {
                        for m in 0..2 {
                            if !live[sch][m][i] || esc {
                                continue;
                            }
                            let out = if m == 0 { est[sch] + hh[sch] < t } else { est[sch] + wo[sch] < t };
                            let inn = est[sch] - hh[sch] >= t;
                            if inn {
                                taken[l][sch][m] += 1;
                            }
                            if out || inn {
                                live[sch][m][i] = false;
                            }
                        }
                    }
                }
                wrel.push(stats(&mut v_ex));
                wrel_all.push(stats(&mut v_all));
                wrel_out.push(stats(&mut v_out));
                share.push(serde_json::json!({"today": stats(&mut v_sh_c), "prop": stats(&mut v_sh_g)}));
            }
            // the hand-over to the randomised levels: the deterministic sum as an f32
            let ed_f = lut_cf[..ndl].iter().flat_map(|l| l.parts.iter()).map(|p| p.err as f64).sum::<f64>();
            let ed_ic = (dc[ndl - 1] + (bc[ndl - 1].abs() + sigma_c as f64 * THETA_MAX as f64) * 2f64.powi(-23)) * (1.0 + 1e-6);
            let ed_ig = (dg[ndl - 1] + (bg[ndl - 1].abs() + sigma_g as f64 * THETA_MAX as f64) * 2f64.powi(-23)) * (1.0 + 1e-6);
            // randomised levels: the library's own intervals and state (Interval mode, verify, nothing decided)
            let mut cqf = open_cluster(ix, ci, gq, &pr, qm, plan, false);
            let cands: Vec<u32> = (0..nc as u32).collect();
            let mut dmx = [0f64; J];
            let mut ejc = [0f64; J];
            let mut ejg = [0f64; J];
            let mut ejr: Vec<serde_json::Value> = Vec::new();
            let mut acc_a = vec![[0f64; J]; nc]; // the proposal's block accumulators A_j (query part)
            let mut acc_b = vec![[0f64; J]; nc]; // B_j
            let mut acc_i = vec![[0f64; J]; nc]; // ideal a_j
            let mut acc_babs = vec![[0f64; J]; nc]; // sum over the block's parts so far of |B of the part|
            let mut acc_pmax = [0f64; J]; // sum over the block's parts so far of the largest |group part value|
            let mut rr_c = vec![0f64; nl - ndl];
            let mut rr_g = vec![0f64; nl - ndl];
            let mut viol = 0u64;
            for l in ndl..nl {
                let lr = l - ndl;
                let (mut rows_in, mut pend, mut iv) = (Vec::new(), Vec::new(), Vec::new());
                let mut st2 = Stats::new(nl);
                {
                    let mut out = RunOut { rows_in: &mut rows_in, pend: &mut pend, iv: Some(&mut iv) };
                    unsafe { run_cluster(ix, ci, &pr, gq, &mut cqf, &cands, f64::NAN, Mode2::Interval(l), true, &mut sv, &mut st2, &mut out) };
                }
                viol += st2.viol_det + st2.viol_rand;
                for &j in &gp.thchg[lr] {
                    let e = eta_steps(gp.kstep[lr][j]);
                    dmx[j] = (e / (1.0 - e) + 1e-6) as f32 as f64;
                }
                for p in 0..np[l] {
                    let j = gp.levels[l].parts[p].j.unwrap();
                    ejc[j] += lut_cf[l].parts[p].err as f64;
                    ejg[j] += lut_gf[l].parts[p].err as f64;
                    let (pg, _pc) = (&lut_gf[l].parts[p], &lut_cf[l].parts[p]);
                    let mut pmax = 0f64;
                    for i in 0..nc {
                        let o = i * npt + poff[l] + p;
                        let pv = pg.off as f64 + pg.scale as f64 * sgf[o];
                        pmax = pmax.max(pv.abs());
                        acc_a[i][j] += pv;
                        acc_b[i][j] += bm[o];
                        acc_babs[i][j] += bm[o].abs();
                        acc_i[i][j] += aq[o] - a64 * bm[o];
                    }
                    acc_pmax[j] += pmax;
                }
                ejr.push(serde_json::json!({"c": ejc.to_vec(), "g": ejg.to_vec(), "dmx": dmx.to_vec(), "scale_c": lut_cf[l].parts.iter().map(|p| p.scale).collect::<Vec<_>>(), "scale_g": lut_gf[l].parts.iter().map(|p| p.scale).collect::<Vec<_>>(), "scale_m_alpha": cts[l].step.iter().map(|&s| (s as f64 * a64).abs()).collect::<Vec<_>>()}));
                let coded: Vec<usize> = (0..J).filter(|&j| gp.rates[lr][j] > 0.0).collect();
                let dial = (psi / gp.csgl[lr] as f64).min(1.0);
                let mut ivm = vec![(f32::NAN, f32::NAN); nc];
                for &(r, lb, ub, _) in &iv {
                    ivm[r as usize - cl.r0] = (lb, ub);
                }
                for s in 0..3 {
                    for m in 0..2 {
                        enter[l][s][m] = live[s][m].iter().filter(|&&x| x).count() as u64;
                    }
                }
                let (mut v_ex, mut v_all, mut v_out, mut v_tab_c, mut v_tab_g, mut v_dk_c, mut v_dk_g, mut v_ex2) = (Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new());
                for i in 0..nc {
                    assert_eq!(sv.idx[i], i as u32);
                    let (lb, ub) = (ivm[i].0 as f64, ivm[i].1 as f64);
                    let (e, hh0) = (0.5 * (lb + ub), 0.5 * (ub - lb));
                    let s = srow[i];
                    let (mut tab_c, mut tab_g, mut dk_c, mut dk_g, mut brnd, mut ppx) = (0f64, 0f64, 0f64, 0f64, 0f64, 0f64);
                    for &j in &coded {
                        let kap = sv.kap[j][i] as f64;
                        let ajc = sv.aj[j][i] as f64;
                        let b32 = acc_b[i][j] as f32 as f64;
                        // soundness of the block's table sums, cumulative through this level
                        rr_c[lr] = rr_c[lr].max((ajc - acc_i[i][j]).abs() / (ejc[j] + 4.0 * UF * ajc.abs() + 1e-30));
                        rr_g[lr] = rr_g[lr].max((acc_a[i][j] - a64 * b32 - acc_i[i][j]).abs() / (ejg[j] + a64.abs() * UF * b32.abs()));
                        let dk = dmx[j] + 16.0 * UF;
                        tab_c += kap * (ejc[j] + ewj[j] as f64) * (1.0 + dmx[j]);
                        tab_g += kap * (ejg[j] + ewj[j] as f64) * (1.0 + dmx[j]);
                        dk_c += dk * (kap * ajc).abs();
                        dk_g += dk * ((kap * acc_a[i][j]).abs() + a64.abs() * (kap * b32).abs());
                        brnd += kap * a64.abs() * UF * acc_babs[i][j];
                        ppx += kap * (1.0 + dmx[j]) * UF * acc_pmax[j];
                    }
                    let bdr = a64.abs() * UF * bdet[i * ndl + ndl - 1].abs();
                    // today on the integer deterministic path; the proposal with one stored scalar (the kappa-rounding
                    // term bounded by parts); the proposal with the blocks' B kept apart (that term as today)
                    let hh_c = hh0 + (1.0 + 1e-6) * s * (ed_ic - ed_f);
                    let hh_g = hh0 + (1.0 + 1e-6) * (s * (ed_ig + bdr - ed_f) + (tab_g - tab_c) + (dk_g - dk_c) + brnd);
                    let hh_g2 = hh0 + (1.0 + 1e-6) * (s * (ed_ig + bdr - ed_f) + (tab_g - tab_c) + 4.0 * brnd + ppx);
                    let rel = hh_g / hh_c - 1.0;
                    v_all.push(rel);
                    if live[0][0][i] {
                        v_ex.push(rel);
                        v_ex2.push(hh_g2 / hh_c - 1.0);
                        v_tab_c.push(tab_c / hh_c);
                        v_tab_g.push(tab_g / hh_c);
                        v_dk_c.push(dk_c / hh_c);
                        v_dk_g.push(dk_g / hh_c);
                    }
                    if live[0][1][i] {
                        v_out.push(rel);
                    }
                    let hhs = [hh_c, hh_g, hh_g2];
                    for sch in 0..3 {
                        for m in 0..2 {
                            if !live[sch][m][i] {
                                continue;
                            }
                            let out = if m == 0 { e + hhs[sch] < t } else { e + dial * hhs[sch] < t };
                            let inn = e - hhs[sch] >= t;
                            if inn {
                                taken[l][sch][m] += 1;
                            }
                            if out || inn {
                                live[sch][m][i] = false;
                            }
                        }
                    }
                    let _ = nd;
                }
                wrel.push(stats(&mut v_ex));
                wrel_all.push(stats(&mut v_all));
                wrel_out.push(stats(&mut v_out));
                share.push(serde_json::json!({"tab_today": stats(&mut v_tab_c), "tab_prop": stats(&mut v_tab_g), "dk_today": stats(&mut v_dk_c), "dk_prop": stats(&mut v_dk_g), "rel_blocks_kept": stats(&mut v_ex2)}));
            }
            sv.recycle(&mut cqf);
            for s in 0..3 {
                for m in 0..2 {
                    enter[nl][s][m] = live[s][m].iter().filter(|&&x| x).count() as u64;
                }
            }
            let rec = serde_json::json!({
                "qi": qi + qskip, "rank": rank, "ci": ci, "g": cl.g, "nc": nc, "cands": d1 - d0, "t": t, "qm": qm, "alr": a64, "fixed": fixed, "ewdet": ewdet,
                "sigma_c": sigma_c, "sigma_g": sigma_g, "s_c": s_c, "m_c": m_c, "s_g": s_g, "m_g": m_g, "qsum_g": qsum_g, "max_theta_g": max_th_g,
                "dc": dc, "dg": dg, "erm": erm, "bc": bc, "bg": bg, "ddial": ddial, "dwa": dwa[..ndl].to_vec(),
                "ed_f": ed_f, "ed_ic": ed_ic, "ed_ig": ed_ig,
                "rs_c": rs_c, "rs_g": rs_g, "rs_gt": rs_gt, "rs_gt2": rs_gt2, "rf_c": rf_c, "rf_g": rf_g, "rr_c": rr_c, "rr_g": rr_g, "viol": viol, "dchk": dchk.to_vec(),
                "ej": ejr, "wrel": wrel, "wrel_all": wrel_all, "wrel_out": wrel_out, "share": share,
                "enter": enter.iter().map(|e| vec![e[0][0], e[1][0], e[0][1], e[1][1], e[2][0], e[2][1]]).collect::<Vec<_>>(),
                "taken": taken.iter().map(|e| vec![e[0][0], e[1][0], e[0][1], e[1][1], e[2][0], e[2][1]]).collect::<Vec<_>>(),
            });
            writeln!(outf, "{rec}").unwrap();
        }
        outf.flush().unwrap();
        if qi % 5 == 0 {
            println!("[cheap] query {qi} done at {:.0}s", tm.s());
        }
    }
}
