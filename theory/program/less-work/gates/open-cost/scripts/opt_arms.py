# Applies the open-cost study's switchable arms (Part 2) to an instrumented copy (instrument.py first):
#   q::OPT, a bit mask read per query, set from Python with Index.set_opt(mask):
#     bit 0  O_CUT   the sorted range and q.m the path choice computed are handed to the visit (not recomputed)
#     bit 1  O_STEP  the integer levels' step from the units' range bounds (group tables' extremes + |alpha| x the
#                    centre tables' largest entry), not from a pass over every combined unit (det_spans)
#     bit 2  O_PF    the next window cluster's opening data prefetched while the current one is read
#     bit 3  O_BUF   the candidate list in a buffer kept by the reader (no allocation a visit)
#   and Adaptive::open_probe (binding open_probe): per sampled cluster, its index-path visit at the query's final
#   k-th best, first and warm (min over reps), and its opening alone (open, width, level-0 table) warm.
# Usage: python3 opt_arms.py SRC
import sys
SRC = sys.argv[1]
Q = f"{SRC}/crates/liminal/src/v2/q.rs"
A = f"{SRC}/crates/liminal/src/v2/adaptive.rs"
L = f"{SRC}/python/src/lib.rs"


def sub(path, old, new, count=1):
    s = open(path).read()
    n = s.count(old)
    assert n == count, f"{path}: {n} matches for {old[:90]!r}"
    open(path, "w").write(s.replace(old, new))


assert "O_CUT" not in open(Q).read()
sub(Q, "pub const X_VPRE: usize = 0;", """pub static OPT: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(0);
pub const O_CUT: u32 = 1;
pub const O_STEP: u32 = 2;
pub const O_PF: u32 = 4;
pub const O_BUF: u32 = 8;
#[inline(always)]
pub fn opt(b: u32) -> bool {
    OPT.load(std::sync::atomic::Ordering::Relaxed) & b != 0
}
pub const X_VPRE: usize = 0;""")

# ---- O_STEP: enable_int from bounds
sub(Q, """        let sigma = if self.gtab {
            let ts: Vec<&GTab> = (0..ndl).map(|l| gq.gtab[l].get_or_init(|| unsafe { group_tab(&gq.wq, &gp.levels[l], &ix.etab) })).collect();
            let (s, m) = unsafe { det_spans(&ts, &ix.ctab[ci][..ndl], &gp.levels[..ndl], self.alr) };""", """        let sigma = if self.gtab {
            let ts: Vec<&GTab> = (0..ndl).map(|l| gq.gtab[l].get_or_init(|| unsafe { group_tab(&gq.wq, &gp.levels[l], &ix.etab) })).collect();
            let (s, m) = if opt(O_STEP) { det_span_bound(&ts, &ix.ctab[ci][..ndl], &gp.levels[..ndl], self.alr) } else { unsafe { det_spans(&ts, &ix.ctab[ci][..ndl], &gp.levels[..ndl], self.alr) } };""")
sub(Q, """/// f32 dot product (four 16-lane accumulators)""", """/// An upper bound on det_spans' sum and largest of the combined units' ranges, from the group tables' extremes and
/// the centre tables' largest entries alone: a unit's values are v_e = Tq_e - alpha s theta_e with theta_e in
/// [0, tmax], so max v - min v <= (tmax(Tq) - tmin(Tq)) + |alpha s| tmax. Reads 6 bytes a unit, not 48. The bound
/// is above det_spans' value by at most the f32 rounding of v that det_spans sees (a few ulps of a unit's range,
/// far inside the 1/512 margin enable_int adds), so the step it gives is at least the exact one's up to that.
pub fn det_span_bound(gts: &[&GTab], cts: &[CTab], levels: &[LevelPlan], alpha: f32) -> (f64, f64) {
    let (mut s, mut m) = (0f64, 0f64);
    for ((gt, ct), lp) in gts.iter().zip(cts).zip(levels) {
        let mut u = 0;
        for (p, part) in lp.parts.iter().enumerate() {
            let am = (alpha as f64 * ct.step[p] as f64).abs();
            for _ in 0..part.units() {
                let r = (gt.tmax[u] as f64 - gt.tmin[u] as f64) + am * ct.tmax[u] as f64;
                let r = r * (1.0 + 1e-6);
                s += r;
                m = m.max(r);
                u += 1;
            }
        }
    }
    (s, m)
}

/// f32 dot product (four 16-lane accumulators)""")

# ---- O_CUT and O_BUF in the reader
sub(Q, """    /// the next cluster's coefficients on its order directions when the caller has them (`visit` takes them)
    pub coef: Option<[f32; super::order::R_MAX]>,
    pub st: Stats,
}""", """    /// the next cluster's coefficients on its order directions when the caller has them (`visit` takes them)
    pub coef: Option<[f32; super::order::R_MAX]>,
    /// O_CUT: the next cluster's (ci, running k-th best, q.m, sorted range) when the caller computed them
    pub hint: Option<(usize, f64, f64, (usize, usize, usize, usize))>,
    /// O_BUF: the candidate list's buffer
    cbuf: Vec<u32>,
    pub st: Stats,
}""")
sub(Q, """        KnnReader { ix, pr, vis, kk, plan, top, sv: State::default(), rows_in: Vec::new(), pend: Vec::new(), flat: Vec::new(), zcl: Vec::new(), z: (0.0, 0.0, 0.0), width: None, qq: None, coef: None, st }""",
    """        KnnReader { ix, pr, vis, kk, plan, top, sv: State::default(), rows_in: Vec::new(), pend: Vec::new(), flat: Vec::new(), zcl: Vec::new(), z: (0.0, 0.0, 0.0), width: None, qq: None, coef: None, hint: None, cbuf: Vec::new(), st }""")
sub(Q, """    fn width(&mut self, ci: usize, gq: &GQ2, cq: &mut CQ2, psi: f64, coef""", """    pub(crate) fn width(&mut self, ci: usize, gq: &GQ2, cq: &mut CQ2, psi: f64, coef""")
sub(Q, """        let coef = self.coef.take();
        let c = &ix.cl[ci];""", """        let coef = self.coef.take();
        let hint = self.hint.take().filter(|h| h.0 == ci);
        let c = &ix.cl[ci];""")
sub(Q, """        let qm = pr.qm(ix, ci);
        let (u0, u1, d0, d1) = if self.top.full() && ix.nukey.is_empty() { sorted_range2(ix, ci, &cut_params2(ix, ci, pr, qm), t) } else { (c.r0, c.r1, c.r0, c.r1) };""",
    """        let qm = match hint {
            Some(h) => h.2,
            None => pr.qm(ix, ci),
        };
        let (u0, u1, d0, d1) = if self.top.full() && ix.nukey.is_empty() {
            match hint {
                Some(h) if h.1 == t => h.3,
                _ => sorted_range2(ix, ci, &cut_params2(ix, ci, pr, qm), t),
            }
        } else {
            (c.r0, c.r1, c.r0, c.r1)
        };""")
sub(Q, """        let mut cands: Vec<u32> = match vis {
            None => (0..(d1 - d0) as u32).map(|i| i + (d0 - c.r0) as u32).collect(),
            Some(_) => self.vis_rows(d0, d1).iter().map(|&r| r - c.r0 as u32).collect(),
        };""", """        let mut cands: Vec<u32> = if opt(O_BUF) { std::mem::take(&mut self.cbuf) } else { Vec::new() };
        cands.clear();
        match vis {
            None => cands.extend((0..(d1 - d0) as u32).map(|i| i + (d0 - c.r0) as u32)),
            Some(_) => cands.extend(self.vis_rows(d0, d1).iter().map(|&r| r - c.r0 as u32)),
        };""")
sub(Q, """        self.st.cyx[X_VISITIX] += te - tv0;
    }""", """        self.st.cyx[X_VISITIX] += te - tv0;
        if opt(O_BUF) {
            self.cbuf = cands;
        }
    }""")

# ---- adaptive: O_CUT at the choice, O_PF on the window
sub(A, """                let c = cut_rows(ix, &pr, vis, ci, pr.qm(ix, ci), kth);
                (m.index(c, nv, rows), c > 0 && new_group(g))""", """                let c = if opt(O_CUT) {
                    let qmc = pr.qm(ix, ci);
                    let rg = sorted_range2(ix, ci, &cut_params2(ix, ci, &pr, qmc), kth);
                    hint = Some((ci, kth, qmc, rg));
                    match vis {
                        None => rg.1 - rg.0,
                        Some(v) => v.rows.partition_point(|&r| (r as usize) < rg.1) - v.rows.partition_point(|&r| (r as usize) < rg.0),
                    }
                } else {
                    cut_rows(ix, &pr, vis, ci, pr.qm(ix, ci), kth)
                };
                (m.index(c, nv, rows), c > 0 && new_group(g))""")
sub(A, """            let tch = tick();
            let (nv, rows, g) = (nv_of(ci), rows_of(ci), ix.cl[ci].g);""", """            let tch = tick();
            let mut hint = None;
            if opt(O_PF) {
                // the window's next best by the order key is the likeliest next read: its opening data, ahead
                if let Some(j) = (0..window.len()).max_by(|&a, &b| key(&window[a]).cmp(&key(&window[b]))) {
                    prefetch_open(ix, window[j].0);
                }
            }
            let (nv, rows, g) = (nv_of(ci), rows_of(ci), ix.cl[ci].g);""")
sub(A, """            } else {
                rd.coef = coef;
                rd.visit(ci, path);
            }""", """            } else {
                rd.coef = coef;
                rd.hint = hint;
                rd.visit(ci, path);
            }""")
sub(A, """/// The cache of the measured constants in an index directory.""", """/// O_PF: prefetch what opening cluster ci reads first: its stored centre (q.m), its f32 mean (cluster_q2w), its
/// keys around the middle (the sorted range's search), its deterministic levels' centre tables, and the first lines
/// of its first level's codes and scalars.
pub fn prefetch_open(ix: &Index2, ci: usize) {
    use std::arch::x86_64::{_mm_prefetch, _MM_HINT_T0};
    let pf = |p: *const u8, bytes: usize| {
        let mut o = 0;
        while o < bytes {
            unsafe { _mm_prefetch::<_MM_HINT_T0>(p.add(o) as *const i8) };
            o += 64;
        }
    };
    let c = &ix.cl[ci];
    let ce = ix.centre(ci);
    pf(ce.as_ptr() as *const u8, std::mem::size_of_val(ce));
    pf(c.mv32.as_ptr() as *const u8, c.mv32.len() * 4);
    let mid = (c.r0 + c.r1) / 2;
    pf(ix.ahat[mid..].as_ptr() as *const u8, 64);
    for t in ix.ctab[ci].iter().take(ix.meta.ndl()) {
        pf(t.th.as_ptr() as *const u8, t.th.len() * 32);
        pf(t.tmax.as_ptr() as *const u8, t.tmax.len() * 2);
    }
    let code = unsafe { ix.lcode[0].as_ptr().add(ix.coff[0][ci]) } as *const u8;
    pf(code, 1024);
}

/// The cache of the measured constants in an index directory.""")
# the probe
sub(A, """    /// The approximate threshold query at t with knob `psi`""", """    /// Open-cost study: for query q at psi, its final k-th best t (k-NN as `knn`), then for `ns` clusters (the best
    /// by centre score, then spread over the rest) their index-path visit at t: the first visit's cycles, the least
    /// over `reps` more, the candidates the range leaves and the rows entering level 0 and 1; and the opening alone
    /// (open_cluster, width, level 0's table) least over `reps`. Groups are set up (and rotated, their tables built)
    /// before. Rows: [ci, first, warm, cands, enter0, enter1, open_warm, cl_rank].
    pub fn open_probe(&self, ix: &Index2, q: &[f32], kk: usize, psi: f64, plan: Plan, ns: usize, reps: usize) -> Vec<[f64; 8]> {
        let (ents, _) = self.knn(ix, q, kk, None, psi, plan);
        if ents.ents.len() < kk {
            return Vec::new();
        }
        let mut pr = prep2(ix, q).unit();
        pr.dial = self.dial(psi);
        let t = pr.to_w(ents.ents[kk - 1].0);
        let nl = ix.meta.nl();
        let qm = self.centres.centre_scores(ix, &pr.q32);
        let mut order: Vec<usize> = (0..ix.k()).collect();
        order.sort_by(|&a, &b| qm[b].total_cmp(&qm[a]));
        let half = ns / 2;
        let mut sample: Vec<(usize, usize)> = order.iter().take(half).copied().enumerate().map(|(r, c)| (c, r)).collect();
        let rest = &order[half.min(order.len())..];
        sample.extend(spread(rest.len(), ns - half).into_iter().map(|i| (rest[i], half + i)));
        pr.anc_among(ix, Some(&order[..16.min(order.len())]));
        let mut gs: Vec<usize> = sample.iter().map(|&(c, _)| ix.cl[c].g).collect();
        gs.sort_unstable();
        gs.dedup();
        let mut st0 = Stats::new(nl);
        for &g in &gs {
            let gq = get_gq2(ix, &pr, g, &mut st0);
            get_rot(ix, &pr, gq, &mut st0);
            for l in 0..nl {
                let w = if l < ix.meta.ndl() { &gq.wq[..] } else { &get_rot(ix, &pr, gq, &mut st0).wq[..] };
                let _ = gq.gtab[l].get_or_init(|| unsafe { super::kern::group_tab(w, &ix.groups[g].levels[l], &ix.etab) });
            }
        }
        let p_was = PROF.swap(true, std::sync::atomic::Ordering::Relaxed);
        let mut out = Vec::new();
        let mut p = vec![0f32; self.st.r];
        let qq: f64 = pr.q32.iter().map(|&x| x as f64 * x as f64).sum();
        for &(ci, rank) in &sample {
            let one = |coef: Option<[f32; order::R_MAX]>| -> (u64, Stats) {
                let mut rd = KnnReader::new(ix, &pr, None, kk, plan, Stats::new(nl)).with_width(psi);
                rd.prime(t);
                rd.coef = coef;
                let t0 = unsafe { core::arch::x86_64::_rdtsc() };
                rd.visit(ci, KnnPath::Index);
                let t1 = unsafe { core::arch::x86_64::_rdtsc() };
                (t1 - t0, rd.finish().1)
            };
            let _ = self.sigma(ix, ci, &pr.q32, qq, &mut p);
            let coef = Some(self.st.coefs(ci, &p[..self.st.r]));
            let (first, s) = one(coef);
            let mut warm = u64::MAX;
            for _ in 0..reps {
                warm = warm.min(one(coef).0);
            }
            // the opening alone, warm
            let gq = get_gq2(ix, &pr, ix.cl[ci].g, &mut st0);
            let qmc = pr.qm(ix, ci);
            let mut ow = u64::MAX;
            let mut sv = State::default();
            for _ in 0..reps.max(1) {
                let mut rd = KnnReader::new(ix, &pr, None, kk, plan, Stats::new(nl)).with_width(psi);
                let t0 = unsafe { core::arch::x86_64::_rdtsc() };
                let mut cq = open_cluster(ix, ci, gq, &pr, qmc, plan, plan.int_det);
                rd.width(ci, gq, &mut cq, psi, coef, t);
                let mut lut = sv.lut();
                let step = cq.int.as_ref().map(|i| i.sigma);
                unsafe { super::kern::combine_lut(gq.gtab[0].get().unwrap(), &ix.ctab[ci][0], &ix.groups[ix.cl[ci].g].levels[0], cq.alr, step, &mut lut) };
                std::hint::black_box(&lut);
                let t1 = unsafe { core::arch::x86_64::_rdtsc() };
                ow = ow.min(t1 - t0);
            }
            out.push([ci as f64, first as f64, warm as f64, s.cyx[XC_CANDS] as f64, s.enter[0] as f64, s.enter.get(1).copied().unwrap_or(0) as f64, ow as f64, rank as f64]);
        }
        PROF.store(p_was, std::sync::atomic::Ordering::Relaxed);
        out
    }

    /// The approximate threshold query at t with knob `psi`""")
# bindings
sub(L, """    /// Open-cost study: profile_approx with the finer phases""", """    /// Open-cost study: the switchable arms (liminal::v2::q::OPT bit mask), process-wide.
    #[staticmethod]
    fn set_opt(mask: u32) {
        liminal::v2::q::OPT.store(mask, Relaxed);
    }

    /// Open-cost study: Adaptive::open_probe (rows [ci, first, warm, cands, enter0, enter1, open_warm, rank], cycles).
    #[pyo3(signature = (q, k=10, psi=PSI, ns=32, reps=10))]
    fn open_probe(&self, py: Python<'_>, q: PyReadonlyArray1<'_, f32>, k: usize, psi: f64, ns: usize, reps: usize) -> PyResult<Vec<[f64; 8]>> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, Some(k), psi)?;
        let (ix, plan) = (&self.ix, self.plan);
        Ok(py.detach(|| self.pool.install(|| ad.open_probe(ix, q, k, psi, plan, ns, reps))))
    }

    /// Open-cost study: profile_approx with the finer phases""")
print("arms applied")
