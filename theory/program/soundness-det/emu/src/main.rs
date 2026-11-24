//! Falsification harness of theory/program/soundness-det. It calls the library's own (compiled) functions and compares
//! them with references taken in exact integers or in double-double arithmetic. Subcommands:
//!   e2e <vectors.npy> <index dir> <dlv, e.g. 16,32> [nq]   build a small index and attack the deterministic levels
//!   dotf16                                                the full-vector step's f32 product against exact_dot
//!   tables <vectors.npy> <index dir> <dlv>                build_lut and combine_lut against their error bounds
//!   weights                                               the rounding of the weights against ewdet's count
//!   basis                                                 e_inv against the true basis error (replica of quant_basis)
mod dd;
use dd::DD;
use liminal::index::*;
use liminal::util::*;
use liminal::v2::kern::*;
use liminal::v2::q::*;
use liminal::v2::*;
use roaring::RoaringBitmap;

const U: f64 = 1.0 / 16777216.0;

struct Rng(u64);
impl Rng {
    fn u(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn f(&mut self) -> f64 {
        (self.u() >> 11) as f64 / (1u64 << 53) as f64
    }
    fn n(&mut self) -> f64 {
        let (a, b) = (self.f().max(1e-300), self.f());
        (-2.0 * a.ln()).sqrt() * (2.0 * std::f64::consts::PI * b).cos()
    }
    fn below(&mut self, k: usize) -> usize {
        (self.u() % k as u64) as usize
    }
}

fn open_or_create(vectors: &str, dir: &str, dlv: &[usize]) -> (Params, Index2) {
    let mut o = BuildOptions::default();
    o.dlv = Some(dlv.to_vec());
    o.per_cluster = PerCluster::Items(150);
    o.cert_time = 0.0;
    let mut log = |s: String| {
        if s.contains("error") || s.contains("warn") {
            eprintln!("{s}")
        }
    };
    let made = std::fs::read_dir(dir).map(|mut d| d.next().is_some()).unwrap_or(false);
    if made {
        build(dir, &o, &mut log).unwrap()
    } else {
        create(vectors, dir, &o, &mut log).unwrap();
        // build in memory: keeps the inverse basis (vinv) that the audit of e_inv reads
        build(dir, &o, &mut log).unwrap()
    }
}

fn row_f32(ix: &Index2, row: usize) -> Vec<f32> {
    ix.full_row_f16(row).iter().map(|&h| f16_to_f32(h)).collect()
}

fn unit(v: Vec<f32>) -> Vec<f32> {
    let s = v.iter().map(|&x| x as f64 * x as f64).sum::<f64>().sqrt();
    v.into_iter().map(|x| (x as f64 / s) as f32).collect()
}

fn queries(ix: &Index2, rng: &mut Rng, nq: usize) -> Vec<(String, Vec<f32>)> {
    let n = ix.n();
    let mut qs: Vec<(String, Vec<f32>)> = Vec::new();
    for i in 0..nq {
        let row = rng.below(ix.nrows);
        let ci = rng.below(ix.k());
        let x = row_f32(ix, row);
        let m: Vec<f32> = ix.centre(ci).to_vec();
        let rnd: Vec<f32> = (0..n).map(|_| rng.n() as f32).collect();
        let (name, q): (&str, Vec<f32>) = match i % 10 {
            0 => ("a stored row", x),
            1 => ("a centre", m),
            2 => ("random unit", unit(rnd)),
            3 => ("0.9 centre + 0.1 random", unit(m.iter().zip(&unit(rnd)).map(|(&a, &b)| 0.9 * a + 0.1 * b).collect())),
            4 => ("a stored row x 37.5", x.iter().map(|&v| v * 37.5).collect()),
            5 => ("a stored row x 2^-9 x 1.3", x.iter().map(|&v| v * 1.3 / 512.0).collect()),
            6 => ("minus a centre", m.iter().map(|&v| -v).collect()),
            7 => {
                let mut v = vec![0f32; n];
                for _ in 0..3 {
                    v[rng.below(n)] = rng.n() as f32;
                }
                ("three coordinates", unit(v))
            }
            8 => ("row + 1e-3 random", unit(x.iter().zip(&rnd).map(|(&a, &b)| a + 1e-3 * b / (n as f32).sqrt()).collect())),
            _ => ("centre + 1e-4 random", unit(m.iter().zip(&rnd).map(|(&a, &b)| a + 1e-4 * b / (n as f32).sqrt()).collect())),
        };
        qs.push((name.to_string(), q));
    }
    qs
}

fn next_up(x: f64) -> f64 {
    f64::from_bits(if x >= 0.0 { x.to_bits() + 1 } else { x.to_bits() - 1 })
}
fn next_down(x: f64) -> f64 {
    -next_up(-x)
}

fn e2e(vectors: &str, dir: &str, dlv: &[usize], nq: usize) {
    let (_p, ix) = open_or_create(vectors, dir, dlv);
    let (n, k, ndl) = (ix.n(), ix.k(), ix.meta.ndl());
    println!("index: n {n}, N {}, K {k}, groups {}, deterministic levels {:?}, x2 - 1 = {:.3e}", ix.nrows, ix.groups.len(), ix.meta.dlv, ix.x2 - 1.0);
    println!("  largest centre norm {:.6}, largest key-clamp excess xi_c {:.3e}, e_inv per group {:?}", ix.cl.iter().map(|c| c.mn).fold(0.0, f64::max), ix.cl.iter().map(|c| c.kx).fold(0.0, f64::max), ix.groups.iter().map(|g| g.e_inv).collect::<Vec<_>>());
    let mut rng = Rng(0x9E3779B97F4A7C15 ^ (n as u64 * 7919 + ix.nrows as u64));
    let qs = queries(&ix, &mut rng, nq);
    // ---- part 1: threshold queries in verify mode on every path, thresholds on exact scores and one ulp either side
    let float_own = Plan { int_det: false, gtab: false, repack: false, mode: PlanMode::Index, ..Plan::default() };
    let float_gtab = Plan { int_det: false, gtab: true, mode: PlanMode::Index, ..Plan::default() };
    let int_own = Plan { int_det: true, gtab: false, mode: PlanMode::Index, ..Plan::default() };
    let int_gtab = Plan { mode: PlanMode::Index, ..Plan::default() };
    let all_levels = |p: Plan| Plan { ddec: Some((1u32 << ndl) - 1), ..p };
    let plans: Vec<(&str, Plan)> = vec![
        ("f32 path, own tables", all_levels(float_own)),
        ("f32 path, combined tables", all_levels(float_gtab)),
        ("integer path, own tables", all_levels(int_own)),
        ("integer path, combined tables (default kernel)", all_levels(int_gtab)),
        ("full vectors only", Plan { mode: PlanMode::Flat, ..Plan::default() }),
        ("default plan", Plan::default()),
    ];
    let mut tot: Vec<[u64; 10]> = vec![[0; 10]; plans.len()];
    let mut wrong = vec![0u64; plans.len()];
    let mut runs = 0u64;
    for (_, q) in &qs {
        let pr = prep2(&ix, q);
        let mut truth: Vec<(f64, u32)> = (0..ix.nrows).map(|r| (exact_value2(&ix, &pr, r), ix.row_ent[r])).collect();
        truth.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
        let nn = truth.len();
        let mut ts = Vec::new();
        for &i in &[0usize, 1, 9, nn / 100, nn / 10, nn / 2, nn - 1] {
            let s = truth[i.min(nn - 1)].0;
            ts.extend([s, next_up(s), next_down(s)]);
        }
        ts.push(truth[0].0 + 1e-6);
        for &t in &ts {
            let want: RoaringBitmap = truth.iter().filter(|x| x.0 >= t).map(|x| x.1).collect();
            for (pi, (_, plan)) in plans.iter().enumerate() {
                let r = threshold2(&ix, &pr, t, &Opts2 { vis: None, verify: true, want_iv: false, plan: *plan });
                runs += 1;
                if to_bitmap2(&ix, &r.rows) != want {
                    wrong[pi] += 1;
                }
                let s = &r.st;
                let a = &mut tot[pi];
                a[0] += s.checked;
                a[1] += s.viol_det;
                a[2] += s.viol_rand;
                a[3] += s.imp_checked;
                a[4] += s.imp_fail;
                a[5] += s.cert_viol;
                a[6] += s.dec_in[..ndl].iter().sum::<u64>();
                a[7] += s.dec_out[..ndl].iter().sum::<u64>();
                a[8] += s.full_reads;
                a[9] += s.exact_fallbacks;
            }
        }
    }
    println!("part 1: {} queries, {runs} threshold runs in verify mode (thresholds on exact scores and one ulp either side)", qs.len());
    println!("  {:<48} {:>10} {:>9} {:>9} {:>11} {:>8} {:>9} {:>10} {:>10} {:>9} {:>9} {:>6}", "plan", "checked", "viol_det", "viol_rnd", "imp_checked", "imp_fail", "cert_viol", "det in", "det out", "full", "fallback", "wrong");
    for (pi, (name, _)) in plans.iter().enumerate() {
        let a = tot[pi];
        println!("  {:<48} {:>10} {:>9} {:>9} {:>11} {:>8} {:>9} {:>10} {:>10} {:>9} {:>9} {:>6}", name, a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9], wrong[pi]);
    }
    // ---- part 2: every row's f32 interval at every deterministic level against its exact score
    let mut st = liminal::kernel::Stats::new(ix.meta.nl());
    for (pname, plan) in [("own tables", float_own), ("combined tables", float_gtab)] {
        let (mut cnt, mut bad) = (0u64, 0u64);
        let mut tight = vec![f64::INFINITY; ndl]; // least (distance to the nearer end) / half-width, per level
        let mut used = vec![0f64; ndl]; // largest |score - mid| / half-width
        for (_, q) in &qs {
            let pr = prep2(&ix, q).unit();
            for ci in 0..k {
                let c = &ix.cl[ci];
                let nr = c.r1 - c.r0;
                if nr == 0 {
                    continue;
                }
                let gq = get_gq2(&ix, &pr, c.g, &mut st);
                let qm = pr.qm(&ix, ci);
                let cands: Vec<u32> = (0..nr as u32).collect();
                for l in 0..ndl {
                    let mut cq = open_cluster(&ix, ci, gq, &pr, qm, plan, false);
                    let (mut sv, mut rin, mut pend, mut iv) = (State::default(), Vec::new(), Vec::new(), Vec::new());
                    let mut ro = RunOut { rows_in: &mut rin, pend: &mut pend, iv: Some(&mut iv) };
                    unsafe { run_cluster(&ix, ci, &pr, gq, &mut cq, &cands, f64::NAN, Mode2::Interval(l), false, &mut sv, &mut st, &mut ro) };
                    for x in &iv {
                        let s = exact_value2(&ix, &pr, x.0 as usize);
                        let (lb, ub) = (x.1 as f64, x.2 as f64);
                        cnt += 1;
                        if !(lb <= s && s <= ub) {
                            bad += 1;
                            if bad <= 5 {
                                println!("    VIOLATION {pname} level {l} cluster {ci} row {}: [{lb:e}, {ub:e}] score {s:e}", x.0);
                            }
                        }
                        let h = (ub - lb) / 2.0;
                        if h > 0.0 && h.is_finite() {
                            tight[l] = tight[l].min((s - lb).min(ub - s) / h);
                            used[l] = used[l].max((s - (lb + ub) / 2.0).abs() / h);
                        }
                    }
                }
            }
        }
        println!("part 2, f32 path, {pname}: {cnt} intervals (every row of every cluster, every deterministic level, {} queries); exact score outside its interval: {bad}", qs.len());
        println!("    largest |score - midpoint| / half-width per level: {:?}", used.iter().map(|x| format!("{x:.4}")).collect::<Vec<_>>());
    }
    weights_on_index(&ix, &qs);
    basis_on_index(&ix);
}

/// The centre in the group's coordinates as cluster_info computes it (f64).
fn mv_of(ix: &Index2, ci: usize) -> Vec<f64> {
    let n = ix.n();
    let gp = &ix.groups[ix.cl[ci].g];
    let m = ix.centre(ci);
    (0..n).map(|c| gp.vsc[c] * gp.v8t[c * n..(c + 1) * n].iter().zip(m).map(|(&v, &x)| v as f64 * x as f64).sum::<f64>()).collect()
}

/// The largest magnitude a coordinate decodes to through the deterministic levels, from the level plans: per
/// coordinate, the sum of its fields' largest magnitudes (an upper bound of the decoded magnitude, M_max of CLAIMS.md),
/// and the coordinates that carry a field.
fn decoded_bound(ix: &Index2, g: usize) -> (Vec<f64>, f64) {
    let n = ix.n();
    let gp = &ix.groups[g];
    let mut m = vec![0f64; n];
    for l in 0..ix.meta.ndl() {
        for part in &gp.levels[l].parts {
            for f in &part.fields {
                let e = f.eid as usize;
                m[f.widx as usize] += (ix.etab.hi[e].abs().max(ix.etab.lo[e].abs())) as f64;
            }
        }
    }
    let top = m.iter().cloned().fold(0.0, f64::max);
    (m, top)
}

/// The weights' rounding against ewdet on a built index: sum_c |g_c sig_c - w_c| M_c with g = qv - alpha mv the f64
/// weights and w the f32 weights the tables are built from, over ewdet (per unit of the item scale).
fn weights_on_index(ix: &Index2, qs: &[(String, Vec<f32>)]) {
    let n = ix.n();
    let mut st = liminal::kernel::Stats::new(ix.meta.nl());
    let (mut r_own, mut r_own_net, mut r_gtab, mut top_all, mut amax) = (0f64, 0f64, 0f64, 0f64, 0f64);
    let mut cnt = 0u64;
    for (_, q) in qs {
        let pr = prep2(ix, q).unit();
        for ci in 0..ix.k() {
            let c = &ix.cl[ci];
            if c.r1 == c.r0 {
                continue;
            }
            let gp = &ix.groups[c.g];
            let gq = get_gq2(ix, &pr, c.g, &mut st);
            let cq = cluster_q2w(ix, ci, gq, &pr, pr.qm(ix, ci), true);
            let a = cq.alr as f64;
            if !a.is_finite() {
                continue;
            }
            let mv = mv_of(ix, ci);
            let wmc = c.wm(gp);
            let (mc, top) = decoded_bound(ix, c.g);
            top_all = f64::max(top_all, top);
            amax = amax.max(a.abs());
            let (mut s_own, mut s_net, mut s_gt) = (0f64, 0f64, 0f64);
            for cc in 0..n {
                if mc[cc] == 0.0 {
                    continue;
                }
                let sg = gp.sig[cc] as f64;
                // g sig = (qv - a mv) sig in double-double
                let gs = DD::prod(gq.qv[cc], sg).sub(DD::prod(a, mv[cc]).mulf(sg));
                let d_own = gs.sub(DD::from(cq.w[cc] as f64)).abs().f();
                let wg = DD::from(gq.wq[cc] as f64).sub(DD::prod(a, wmc[cc] as f64));
                let d_gt = gs.sub(wg).abs().f();
                s_own += d_own * mc[cc];
                s_net += (d_own - U * (cq.w[cc] as f64).abs()).max(0.0) * mc[cc];
                s_gt += d_gt * mc[cc];
            }
            let ew = cq.ewdet as f64;
            r_own = r_own.max(s_own / ew);
            r_own_net = r_own_net.max(s_net / ew);
            r_gtab = r_gtab.max(s_gt / ew);
            cnt += 1;
        }
    }
    println!("weights on the index: {cnt} (query, cluster) pairs; largest |alpha| {amax:.3}; M_max (sum of a coordinate's field maxima) {top_all:.4}");
    println!("    sum_c |g_c sig_c - w_c| M_c / ewdet, largest: own tables {r_own:.4} (net of u |w_c|, charged to the tables: {r_own_net:.4}); combined tables {r_gtab:.4}   (each must be <= 1)");
}

/// e_inv against the true basis error of the rows as encoded: z = fl(X r) by the build's dgemm call, eps = r - V z in
/// double-double with V = int8 x scale exactly.
fn basis_on_index(ix: &Index2) {
    let n = ix.n();
    for (g, gp) in ix.groups.iter().enumerate() {
        let (xinv, e_rep) = inv_of(&gp.v8t, &gp.vsc, n);
        let xr: &[f64] = if gp.vinv.is_empty() { &xinv } else { &gp.vinv };
        if gp.vinv.is_empty() {
            println!("basis: group {g}: inverse recomputed by the replica of quant_basis (e_inv replica {e_rep:.6e}, stored {:.6e})", gp.e_inv);
        }
        let (nv, nx, nvx) = basis_norms(&gp.v8t, &gp.vsc, xr, n);
        let chi = (n as f64 + 2.0) * f64::EPSILON / 2.0 * (nvx + 2.0 * nv * nx);
        let mut worst = 0f64;
        let mut rows = 0;
        for ci in (0..ix.k()).filter(|&ci| ix.cl[ci].g == g) {
            let c = &ix.cl[ci];
            let m = ix.centre(ci);
            for row in (c.r0..c.r1).step_by(7) {
                let r: Vec<f64> = ix.full_row_f16(row).iter().zip(m).map(|(&h, &mm)| f16_to_f32(h) as f64 - mm as f64).collect();
                worst = worst.max(basis_err(&gp.v8t, &gp.vsc, xr, n, &r));
                rows += 1;
            }
        }
        println!("basis, group {g}: e_inv {:.3e}; |V|_F {nv:.3}, |X|_F {nx:.3}, | |V||X| |_F {nvx:.3}; worst-case bound of the excess (n+2) u (| |V||X| |_F + 2 |V|_F |X|_F) = {chi:.3e}; largest |r - V z| / |r| over {rows} rows {worst:.3e} ({})", gp.e_inv, if worst <= gp.e_inv { "within e_inv" } else { "ABOVE e_inv" });
    }
}

fn basis_norms(v8t: &[i8], vsc: &[f64], x: &[f64], n: usize) -> (f64, f64, f64) {
    let mut nv = 0.0;
    for c in 0..n {
        for i in 0..n {
            let v = v8t[c * n + i] as f64 * vsc[c];
            nv += v * v;
        }
    }
    let nx = x.iter().map(|a| a * a).sum::<f64>().sqrt();
    // | |V| |X| |_F: V[i][c] = v8t[c n + i] vsc[c], X row-major (c, k)
    let mut s = 0.0;
    for i in 0..n {
        let mut row = vec![0f64; n];
        for c in 0..n {
            let v = (v8t[c * n + i] as f64 * vsc[c]).abs();
            if v != 0.0 {
                for k2 in 0..n {
                    row[k2] += v * x[c * n + k2].abs();
                }
            }
        }
        s += row.iter().map(|a| a * a).sum::<f64>();
    }
    (nv.sqrt(), nx, s.sqrt())
}

/// |r - V fl(X r)| / |r| with z computed by the build's dgemm call (rows_of) and the rest in double-double.
fn basis_err(v8t: &[i8], vsc: &[f64], x: &[f64], n: usize, r: &[f64]) -> f64 {
    let mut z = vec![0f64; n];
    unsafe {
        matrixmultiply::dgemm(1, n, n, 1.0, r.as_ptr(), n as isize, 1, x.as_ptr(), 1, n as isize, 0.0, z.as_mut_ptr(), n as isize, 1);
    }
    let mut e2 = DD::ZERO;
    for i in 0..n {
        let mut s = DD::from(r[i]);
        for c in 0..n {
            let v = v8t[c * n + i];
            if v != 0 {
                s = s.sub(DD::prod(v as f64, vsc[c]).mulf(z[c]));
            }
        }
        e2 = e2.add(s.mul(s));
    }
    let rn = r.iter().map(|a| a * a).sum::<f64>().sqrt();
    e2.sqrt().f() / rn
}

// ---------------- item 3: the full-vector step ----------------

fn dotf16() {
    let mut rng = Rng(0x1234567887654321);
    println!("dot_f16 (the compiled kernel) against exact_dot; bound as coded: (n/16 + 6 + n%16) u |q| |x| 1.01 + 1e-12; bound as proved: (ceil((n/16)/2) + 5 + n%16) u sum |q_i x_i| / (1 - h u)");
    for &n in &[16usize, 31, 32, 33, 47, 48, 63, 64, 79, 100, 128, 255, 256, 257, 768, 783, 1000, 1024, 2048, 4096] {
        let (mut worst_code, mut worst_proved, mut cnt) = (0f64, 0f64, 0u64);
        let trials = if n <= 128 { 400000 } else if n <= 1024 { 60000 } else { 15000 };
        for t in 0..trials {
            // regimes: random; one sign; values just above a power of two (largest relative rounding); alternating
            // cancellation; a large head and a small tail; a query scaled to the ends of the unit range
            let regime = t % 6;
            let scale = match (t / 6) % 3 {
                0 => 1.0,
                1 => 0.70710678,
                _ => 1.41421356,
            };
            let mut q = vec![0f32; n];
            let mut x = vec![0u16; n];
            let nrm = 1.0 / (n as f64).sqrt();
            for i in 0..n {
                let (a, b) = match regime {
                    0 => (rng.n() * nrm, rng.n() * nrm),
                    1 => (rng.f() * nrm + 1e-3, rng.f() * nrm + 1e-3),
                    2 => ((1.0 + rng.f() * 3e-3) * nrm, (1.0 + rng.f() * 3e-3) * nrm),
                    3 => (if i % 2 == 0 { nrm } else { -nrm } * (1.0 + rng.f() * 1e-3), nrm * (1.0 + rng.f() * 1e-3)),
                    4 => (if i < 4 { 0.5 } else { rng.n() * 1e-4 }, if i < 4 { 0.5 } else { rng.n() * 1e-4 }),
                    _ => (rng.n() * nrm * (10f64).powf(-3.0 * rng.f()), rng.n() * nrm * (10f64).powf(-3.0 * rng.f())),
                };
                q[i] = f16_to_f32(f32_to_f16((a * scale) as f32));
                x[i] = f32_to_f16(b as f32);
            }
            let q16: Vec<u16> = q.iter().map(|&v| f32_to_f16(v)).collect();
            let s = unsafe { liminal::kernel::dot_f16(&q, &x) } as f64;
            let ex = exact_dot(&q16, &x);
            // error in units of 2^-48, exactly: s is a multiple of 2^-149 at worst; compare in double-double
            let exd = DD::from((ex >> 40) as f64).mulf(1099511627776.0).addf((ex & ((1i128 << 40) - 1)) as f64).mulf(1.0 / 281474976710656.0);
            let err = exd.sub(DD::from(s)).abs().f();
            let qn = q.iter().map(|&v| v as f64 * v as f64).sum::<f64>().sqrt();
            let xn = x.iter().map(|&h| (f16_to_f32(h) as f64).powi(2)).sum::<f64>().sqrt();
            let sabs: f64 = q.iter().zip(&x).map(|(&a, &h)| (a as f64 * f16_to_f32(h) as f64).abs()).sum();
            let code = (n / 16 + 6 + n % 16) as f64 * U * qn * xn * 1.01 + 1e-12;
            let h = ((n / 16 + 1) / 2 + 5 + n % 16) as f64;
            let proved = h * U / (1.0 - h * U) * sabs;
            worst_code = worst_code.max(err / code);
            if proved > 0.0 {
                worst_proved = worst_proved.max(err / proved);
            }
            cnt += 1;
            if err > code || err > proved * (1.0 + 1e-9) {
                println!("  BREAK n {n} trial {t}: error {err:e}, coded bound {code:e}, proved bound {proved:e}");
            }
        }
        println!("  n {n:>5}: {cnt} cases; largest error / coded bound {worst_code:.4}; largest error / proved bound {worst_proved:.4}");
    }
}

// ---------------- items 1 and 2: the tables ----------------

/// A level's worst error over all codes, per part: max over code assignments of |sum_u (scale theta_u(e_u)) + off -
/// sum_u L_u(e_u)| with L the real table of weights (wq, alpha, wm): L = L(wq) - alpha L(wm). Returns per part
/// (worst, err as coded, units, sum of the units' sa on the combined weights' magnitudes, clamped entries).
fn part_errors(lut: &LevelLut, lp: &LevelPlan, et: &ExpTab, wq: &[f32], alpha: f32, wm: Option<&[f32]>) -> Vec<(f64, f64, usize, f64, usize)> {
    let mut out = Vec::new();
    let mut u0 = 0;
    for (p, part) in lp.parts.iter().enumerate() {
        let pl = &lut.parts[p];
        let (mut hi_sum, mut lo_sum) = (DD::from(pl.off as f64), DD::from(pl.off as f64));
        let mut sabs = 0f64;
        let mut clamped = 0;
        for (k, fs) in part.ufields.iter().enumerate() {
            let gl = (pl.g0 + k / 4) * 64 + (k % 4) * 16;
            let (mut dmax, mut dmin) = (f64::NEG_INFINITY, f64::INFINITY);
            for e in 0..16 {
                let th = ((lut.hi[gl + e] as u32) << 8 | lut.lo[gl + e] as u32) as f64;
                if th >= 65535.0 {
                    clamped += 1;
                }
                let mut l = DD::ZERO;
                for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
                    let f = &part.fields[fi as usize];
                    let ev = et.e[f.eid as usize][e] as f64;
                    l = l.add(DD::prod(wq[f.widx as usize] as f64, ev));
                    if let Some(wm) = wm {
                        l = l.sub(DD::prod(alpha as f64, wm[f.widx as usize] as f64).mulf(ev));
                    }
                }
                let d = DD::prod(pl.scale as f64, th).sub(l).f();
                dmax = dmax.max(d);
                dmin = dmin.min(d);
            }
            hi_sum = hi_sum.addf(dmax);
            lo_sum = lo_sum.addf(dmin);
            for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
                let f = &part.fields[fi as usize];
                let em = (et.hi[f.eid as usize].abs().max(et.lo[f.eid as usize].abs())) as f64;
                let w = (wq[f.widx as usize] as f64).abs() + wm.map_or(0.0, |wm| (alpha as f64 * wm[f.widx as usize] as f64).abs());
                sabs += w * em;
            }
        }
        out.push((hi_sum.f().abs().max(lo_sum.f().abs()), pl.err as f64, part.units(), sabs, clamped));
        u0 += part.units();
    }
    let _ = u0;
    out
}

fn tables(vectors: &str, dir: &str, dlv: &[usize]) {
    let (_p, ix) = open_or_create(vectors, dir, dlv);
    let (n, ndl) = (ix.n(), ix.meta.ndl());
    let et = &ix.etab;
    let mut rng = Rng(0xDEADBEEFCAFEF00D);
    println!("tables on the level plans of the index ({} groups, deterministic levels {:?}, units per level {:?})", ix.groups.len(), ix.meta.dlv, ix.groups[0].levels[..ndl].iter().map(|l| l.units).collect::<Vec<_>>());
    // straddle check (H_T of CLAIMS.md): every deterministic field's values take both signs or zero
    let mut straddle = true;
    let mut ratio = 0f64; // largest max|value| / (hi - lo) over the fields
    for gp in ix.groups.iter() {
        for l in 0..ndl {
            for part in &gp.levels[l].parts {
                for f in &part.fields {
                    let (lo, hi) = (et.lo[f.eid as usize] as f64, et.hi[f.eid as usize] as f64);
                    straddle &= lo <= 0.0 && hi >= 0.0;
                    ratio = ratio.max(lo.abs().max(hi.abs()) / (hi - lo));
                }
            }
        }
    }
    println!("  every deterministic field's values straddle zero: {straddle}; largest max|value| / range over the fields: {ratio:.4}");
    for own in [true, false] {
        for stepped in [true, false] {
            let (mut worst, mut used, mut cases, mut sat, mut qbad) = (0f64, 0f64, 0u64, 0usize, 0u64);
            for trial in 0..4000 {
                let g = trial % ix.groups.len();
                let gp = &ix.groups[g];
                let regime = (trial / ix.groups.len()) % 8;
                let wm: Vec<f32> = (0..n).map(|_| (rng.n() * 0.3) as f32).collect();
                let alpha = (rng.n() * [1.0, 30.0, 0.01][trial % 3]) as f32;
                let wq: Vec<f32> = (0..n).map(|c| match regime {
                    0 => rng.n(),
                    1 => rng.n() * 10f64.powf(-6.0 * rng.f()),
                    2 => if c == 0 { 1.0 } else { rng.n() * 1e-7 },
                    3 => if rng.f() < 0.5 { 1.0 } else { -1.0 },
                    4 => (1.0 + rng.f() * 1e-6) * 2f64.powi(rng.below(5) as i32) * if rng.f() < 0.5 { 1.0 } else { -1.0 },
                    5 => alpha as f64 * wm[c] as f64 * (1.0 + 1e-3 * rng.n()),
                    6 => alpha as f64 * wm[c] as f64 * (1.0 + 1e-6 * rng.n()),
                    _ => rng.n() * 1e-20,
                } as f32).collect();
                let levels = &gp.levels[..ndl];
                let (step, luts): (Option<f32>, Vec<LevelLut>) = unsafe {
                    if own {
                        let st = stepped.then(|| int_sigma(&wq, levels, et));
                        (st, levels.iter().map(|lp| { let mut o = LevelLut::default(); build_lut(&wq, lp, et, st, &mut o); o }).collect())
                    } else {
                        let gts: Vec<GTab> = levels.iter().map(|lp| group_tab(&wq, lp, et)).collect();
                        let cts: Vec<CTab> = levels.iter().map(|lp| centre_tab(&wm, lp, et)).collect();
                        let st = stepped.then(|| {
                            let (s, m) = det_spans(&gts.iter().collect::<Vec<_>>(), &cts, levels, alpha);
                            let units = det_units(levels);
                            let budget = (256 * IHMAX - 3 * units as i64) as f64;
                            ((s * (1.0 + 1.0 / 512.0) / budget).max(m * (1.0 + 1.0 / 512.0) / 65533.0) as f32).max(1e-30)
                        });
                        (st, (0..ndl).map(|l| { let mut o = LevelLut::default(); combine_lut(&gts[l], &cts[l], &levels[l], alpha, st, &mut o); o }).collect())
                    }
                };
                for (l, lut) in luts.iter().enumerate() {
                    let pe = part_errors(lut, &levels[l], et, &wq, alpha, if own { None } else { Some(&wm) });
                    for (w, err, nu, sabs, cl) in pe {
                        cases += 1;
                        sat += cl;
                        if err > 0.0 && err.is_finite() {
                            worst = worst.max(w / err);
                            let grid = nu as f64 * lut.parts[0].scale as f64 * 0.5;
                            if sabs > 0.0 {
                                used = used.max((w - grid) / (U * sabs));
                            }
                            if w > err {
                                println!("  BREAK own {own} stepped {stepped} regime {regime} level {l}: worst error {w:e} above the bound {err:e}");
                            }
                        }
                    }
                    if step.is_some() {
                        // qsum must bound the sum of the units' largest entries
                        let mut tot = 0f64;
                        for u in 0..levels[l].units {
                            let gl = (u / 4) * 64 + (u % 4) * 16;
                            tot += (0..16).map(|e| (lut.hi[gl + e] as u32) << 8 | lut.lo[gl + e] as u32).max().unwrap() as f64;
                        }
                        if tot > lut.qsum {
                            qbad += 1;
                        }
                    }
                }
            }
            println!("  {} tables, {}: {cases} parts; largest (worst error over all codes) / err {worst:.4}; float share used, in units of u * sum|w| max|E|, at most {used:.2}; entries at 65535: {sat}; levels whose largest entries exceed qsum: {qbad}", if own { "own" } else { "combined" }, if stepped { "common step" } else { "a step per part" });
        }
    }
}

/// Replica of mod.rs quant_basis from the int8 basis on: the Newton-polished inverse and e_inv (same dgemm calls).
fn inv_of(v8t: &[i8], vsc: &[f64], n: usize) -> (Vec<f64>, f64) {
    let mut vq = vec![0f64; n * n];
    for i in 0..n {
        for c in 0..n {
            vq[i * n + c] = v8t[c * n + i] as f64 * vsc[c];
        }
    }
    let mut x = vec![0f64; n * n];
    for i in 0..n {
        for c in 0..n {
            x[c * n + i] = vq[i * n + c];
        }
    }
    let mm = |a: &[f64], b: &[f64], out: &mut [f64]| unsafe {
        matrixmultiply::dgemm(n, n, n, 1.0, a.as_ptr(), n as isize, 1, b.as_ptr(), n as isize, 1, 0.0, out.as_mut_ptr(), n as isize, 1);
    };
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
    let mut t = vec![0f64; n * n];
    let mut t2 = vec![0f64; n * n];
    mm(&vq, &x, &mut t);
    if defect(&t) > 0.5 {
        x = gj(&vq, n);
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
    (x, defect(&t) * (1.0 + 1e-6) + 1e-12)
}

/// Gauss-Jordan with partial pivoting, as mod.rs gauss_jordan_inverse.
fn gj(a: &[f64], n: usize) -> Vec<f64> {
    let w = 2 * n;
    let mut m = vec![0f64; n * w];
    for i in 0..n {
        m[i * w..i * w + n].copy_from_slice(&a[i * n..(i + 1) * n]);
        m[i * w + n + i] = 1.0;
    }
    for col in 0..n {
        let piv = (col..n).max_by(|&p, &q| m[p * w + col].abs().partial_cmp(&m[q * w + col].abs()).unwrap()).unwrap();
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

/// Synthetic bases of a given condition number: V = O1 diag(s) O2 with s log-spaced from 1 to 1/cond, stored in int8
/// with a scale per vector as int8_basis does; then e_inv against the true |r - V fl(X r)| / |r|.
fn basis(hunt: bool) {
    let mut rng = Rng(0x0123456789ABCDEF);
    let ns: &[usize] = if hunt { &[32, 32, 32, 32, 32, 32, 32, 32, 64, 64, 64, 64] } else { &[32, 64, 128, 256, 768] };
    let conds: &[f64] = if hunt { &[3e3, 1e4, 3e4, 1e5, 1e6] } else { &[1.0, 30.0, 227.0, 1e3, 1e4, 1e5] };
    println!("basis: e_inv (replica of quant_basis) against the true error of z = fl(X r), in double-double");
    println!("  {:>5} {:>8} {:>11} {:>11} {:>11} {:>12} {:>12} {:>10}", "n", "cond", "e_inv", "worst err", "err/e_inv", "bound chi", "(n+2)u|V||X|", "rows>e_inv");
    for &n in ns {
        for &cond in conds {
            if n == 768 && cond > 1e4 {
                continue;
            }
            let orth = |rng: &mut Rng| -> Vec<f64> {
                // Gram-Schmidt of a Gaussian matrix (rows orthonormal)
                let mut a: Vec<f64> = (0..n * n).map(|_| rng.n()).collect();
                for i in 0..n {
                    for j in 0..i {
                        let d: f64 = (0..n).map(|k| a[i * n + k] * a[j * n + k]).sum();
                        for k in 0..n {
                            a[i * n + k] -= d * a[j * n + k];
                        }
                    }
                    let nr = (0..n).map(|k| a[i * n + k] * a[i * n + k]).sum::<f64>().sqrt();
                    for k in 0..n {
                        a[i * n + k] /= nr;
                    }
                }
                a
            };
            let (o1, o2) = (orth(&mut rng), orth(&mut rng));
            let mut v = vec![0f32; n * n];
            for i in 0..n {
                for c in 0..n {
                    let mut s = 0.0;
                    for k in 0..n {
                        s += o1[k * n + i] * cond.powf(-(k as f64) / (n as f64 - 1.0)) * o2[k * n + c];
                    }
                    v[i * n + c] = s as f32;
                }
            }
            let (v8t, vsc) = int8_basis(&v, n);
            let (x, e_inv) = inv_of(&v8t, &vsc, n);
            let (nv, nx, nvx) = basis_norms(&v8t, &vsc, &x, n);
            let ub = f64::EPSILON / 2.0;
            let chi = (n as f64 + 2.0) * ub * (nvx + 2.0 * nv * nx);
            let (mut worst, mut above) = (0f64, 0);
            let rows = if n >= 256 { 200 } else { 2000 };
            for t in 0..rows {
                // rows: Gaussian; a basis vector's direction (z nearly one-hot); f16-like values
                let r: Vec<f64> = match t % 3 {
                    0 => (0..n).map(|_| rng.n() * 0.05).collect(),
                    1 => { let c = rng.below(n); (0..n).map(|i| v8t[c * n + i] as f64 * vsc[c] * 0.3 + rng.n() * 1e-6).collect() }
                    _ => (0..n).map(|_| f16_to_f32(f32_to_f16((rng.n() * 0.1) as f32)) as f64 - (rng.n() * 0.1) as f32 as f64).collect(),
                };
                let e = basis_err(&v8t, &vsc, &x, n, &r);
                worst = worst.max(e);
                if e > e_inv {
                    above += 1;
                }
            }
            println!("  {n:>5} {cond:>8.0} {e_inv:>11.3e} {worst:>11.3e} {:>11.3} {chi:>12.3e} {:>12.3e} {above:>6}/{rows}", worst / e_inv, (n as f64 + 2.0) * ub * nvx);
        }
    }
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let dlv = |s: &str| s.split(',').map(|x| x.parse().unwrap()).collect::<Vec<usize>>();
    match a.get(1).map(|s| s.as_str()) {
        Some("e2e") => e2e(&a[2], &a[3], &dlv(&a[4]), a.get(5).map_or(40, |s| s.parse().unwrap())),
        Some("dotf16") => dotf16(),
        Some("basis") => basis(false),
        Some("basis-hunt") => basis(true),
        Some("tables") => tables(&a[2], &a[3], &dlv(&a[4])),
        _ => eprintln!("usage: emu e2e|dotf16|tables ..."),
    }
}
