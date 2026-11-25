# Applies the open-cost study's instrumentation (Stats::cyx phases) to a copy of the source tree.
# Usage: python3 instrument.py SRC   (SRC = the copy's root). Idempotent: refuses to apply twice.
import sys, re
SRC = sys.argv[1]
Q = f"{SRC}/crates/liminal/src/v2/q.rs"
A = f"{SRC}/crates/liminal/src/v2/adaptive.rs"
L = f"{SRC}/python/src/lib.rs"

def sub(path, old, new, count=1):
    s = open(path).read()
    n = s.count(old)
    assert n == count, f"{path}: {n} matches for {old[:80]!r}"
    open(path, "w").write(s.replace(old, new))

q = open(Q).read()
assert "X_VPRE" not in q, "already instrumented"
sub(Q, "pub static PROF: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n",
"""pub static PROF: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
/// Open-cost study (Stats::cyx), see the study's NOTEBOOK.
pub const X_VPRE: usize = 0;
pub const X_CANDS: usize = 1;
pub const X_Q2W: usize = 2;
pub const X_ENINT: usize = 3;
pub const X_GTAB: usize = 4;
pub const X_WIDTH: usize = 5;
pub const X_RECYC: usize = 6;
pub const X_RTAB: usize = 7;
pub const X_FULLIX: usize = 8;
pub const XC_CANDS: usize = 9;
pub const XC_FULLIX: usize = 10;
pub const X_VISITIX: usize = 11;
pub const X_PREP: usize = 12;
pub const XC_OPENED: usize = 13;
pub const X_GETGQ: usize = 14;
pub const X_RUNCL: usize = 15;
pub const X_LTAB: usize = 16;
pub const XC_LTAB: usize = 24;
""")
# --- the index-path visit
sub(Q, """        self.flush();
        let t = self.top.kth();
        self.rows_in.clear();
        self.pend.clear();
        let qm = pr.qm(ix, ci);""", """        self.flush();
        let tv0 = tick();
        let t = self.top.kth();
        self.rows_in.clear();
        self.pend.clear();
        let qm = pr.qm(ix, ci);""")
sub(Q, """        // the visible rows of [d0, d1) from the sorted list, not by testing every row
        let mut cands: Vec<u32> = match vis {""", """        let tv1 = tick();
        self.st.cyx[X_VPRE] += tv1 - tv0;
        // the visible rows of [d0, d1) from the sorted list, not by testing every row
        let mut cands: Vec<u32> = match vis {""")
sub(Q, """        let t = self.top.kth();
        self.st.range_in += self.pend.len() as u64;""", """        let t = self.top.kth();
        self.st.cyx[X_CANDS] += tick() - tv1;
        self.st.range_in += self.pend.len() as u64;""")
sub(Q, """                self.st.clusters_open += 1;
                let gq = get_gq2(ix, pr, c.g, &mut self.st);
                let tq = tick();
                let mut cq = open_cluster(ix, ci, gq, pr, qm, self.plan, self.plan.int_det);
                if let Some(psi) = self.width {
                    self.width(ci, gq, &mut cq, psi, coef, t);
                }
                self.st.cyc[P_CLSETUP] += tick() - tq;
                let mut out = RunOut { rows_in: &mut self.rows_in, pend: &mut self.pend, iv: None };
                unsafe { run_cluster(ix, ci, pr, gq, &mut cq, &cands, t, Mode2::Thr, false, &mut self.sv, &mut self.st, &mut out) };
                self.sv.recycle(&mut cq);""", """                self.st.clusters_open += 1;
                self.st.cyx[XC_OPENED] += 1;
                self.st.cyx[XC_CANDS] += cands.len() as u64;
                let tg = tick();
                let gq = get_gq2(ix, pr, c.g, &mut self.st);
                let tq = tick();
                self.st.cyx[X_GETGQ] += tq - tg;
                let mut cq = open_cluster_st(ix, ci, gq, pr, qm, self.plan, self.plan.int_det, &mut self.st);
                let tw = tick();
                if let Some(psi) = self.width {
                    self.width(ci, gq, &mut cq, psi, coef, t);
                }
                let tw1 = tick();
                self.st.cyx[X_WIDTH] += tw1 - tw;
                self.st.cyc[P_CLSETUP] += tw1 - tq;
                let mut out = RunOut { rows_in: &mut self.rows_in, pend: &mut self.pend, iv: None };
                unsafe { run_cluster(ix, ci, pr, gq, &mut cq, &cands, t, Mode2::Thr, false, &mut self.sv, &mut self.st, &mut out) };
                let tr = tick();
                self.st.cyx[X_RUNCL] += tr - tw1;
                self.sv.recycle(&mut cq);
                self.st.cyx[X_RECYC] += tick() - tr;""")
sub(Q, """        let tf = tick();
        self.top.score(ix, pr, &self.rows_in, &mut self.st);
        self.top.score(ix, pr, &self.pend, &mut self.st);
        self.st.cyc[P_FULL] += tick() - tf;
    }

    /// The running k-th best score (-inf until k are held), with the batched rows scored first.""", """        let tf = tick();
        self.top.score(ix, pr, &self.rows_in, &mut self.st);
        self.top.score(ix, pr, &self.pend, &mut self.st);
        let te = tick();
        self.st.cyc[P_FULL] += te - tf;
        self.st.cyx[X_FULLIX] += te - tf;
        self.st.cyx[XC_FULLIX] += (self.rows_in.len() + self.pend.len()) as u64;
        self.st.cyx[X_VISITIX] += te - tv0;
    }

    /// The running k-th best score (-inf until k are held), with the batched rows scored first.""")
# --- open_cluster with its parts timed
sub(Q, """/// The threshold query over the clusters as planned.
pub fn run_planned(""", """/// open_cluster with its parts timed (open-cost study): cluster_q2w, then enable_int.
pub fn open_cluster_st(ix: &Index2, ci: usize, gq: &GQ2, pr: &Prep2, qm: f64, pl: Plan, int: bool, st: &mut Stats) -> CQ2 {
    let t0 = tick();
    let gt = pl.gtab;
    let mut cq = cluster_q2w(ix, ci, gq, pr, qm, !gt);
    cq.gtab = gt;
    cq.repack = if pl.repack { pl.repack_mul } else { 0.0 };
    cq.tol = pl.tol;
    if let Some(d) = pl.ddec {
        cq.ddec = d;
    }
    let t1 = tick();
    st.cyx[X_Q2W] += t1 - t0;
    if int {
        // the group's deterministic tables first built here are the group's cost, not the cluster's
        let gp = &ix.groups[ix.cl[ci].g];
        if gt {
            for l in 0..ix.meta.ndl() {
                if gq.gtab[l].get().is_none() {
                    let tg = tick();
                    let _ = gq.gtab[l].get_or_init(|| unsafe { group_tab(&gq.wq, &gp.levels[l], &ix.etab) });
                    st.cyx[X_GTAB] += tick() - tg;
                }
            }
        }
        let t2 = tick();
        cq.enable_int(ix, ci, gq);
        st.cyx[X_ENINT] += tick() - t2;
    }
    cq
}

/// The threshold query over the clusters as planned.
pub fn run_planned(""")
# --- per-level tables in run_cluster
sub(Q, """                let mut lut = sv.lut();
                if cq.gtab {
                    let gt = gq.gtab[l].get_or_init(|| group_tab(w, lp, &ix.etab));""", """                let mut lut = sv.lut();
                if cq.gtab {
                    let gt = match gq.gtab[l].get() {
                        Some(g) => g,
                        None => {
                            let tg = tick();
                            let g = gq.gtab[l].get_or_init(|| group_tab(w, lp, &ix.etab));
                            st.cyx[X_GTAB] += tick() - tg;
                            g
                        }
                    };""")
sub(Q, """        st.cyc[P_TABLES] += tick() - tt;
        let tls = tick();""", """        let tte = tick();
        st.cyc[P_TABLES] += tte - tt;
        if l < 8 {
            st.cyx[X_LTAB + l] += tte - tt;
        }
        let tls = tick();""")
sub(Q, """            if id.rt[l].is_none() {
                let (b, e, sg, d) = (id.b[l], id.e[l], id.sigma as f64, cq.ddial[l] as f64);""", """            if id.rt[l].is_none() {
                let trt = tick();
                let (b, e, sg, d) = (id.b[l], id.e[l], id.sigma as f64, cq.ddial[l] as f64);""")
sub(Q, """                id.rt[l] = Some(rtab(&rin, &rout));""", """                id.rt[l] = Some(rtab(&rin, &rout));
                st.cyx[X_RTAB] += tick() - trt;""")
# count tables built per level
sub(Q, """                st.cyc[C_TABLES] += 1;""", """                st.cyc[C_TABLES] += 1;
                if l < 8 {
                    st.cyx[XC_LTAB + l] += 1;
                }""")
# --- adaptive: prep2 and unit
sub(A, """        let pr = prep2(ix, q);
        let mut st = Stats::new(nl);
        if nvis <= kk {""", """        let tp0 = tick();
        let pr = prep2(ix, q);
        let mut st = Stats::new(nl);
        st.cyx[X_PREP] += tick() - tp0;
        if nvis <= kk {""")
sub(A, """        let mut pr = pr.unit();
        pr.dial = self.dial(psi);""", """        let tp1 = tick();
        let mut pr = pr.unit();
        pr.dial = self.dial(psi);
        st.cyx[X_PREP] += tick() - tp1;""")
# --- binding: profile_approx2 returns cyc, cyx, lcyc, enter, blocks, dec_in, dec_out, full_reads, touched, hz
sub(L, """    /// The approximate queries' measured constants (`adaptive::Measured`, microseconds)""", """    /// Open-cost study: profile_approx with the finer phases (cyc, cyx, lcyc, enter, blocks, dec_in, dec_out,
    /// [full_reads, touched, clusters_open, groups], cycles per second).
    #[pyo3(signature = (q, k=10, psi=PSI))]
    #[allow(clippy::type_complexity)]
    fn profile_approx2(&self, py: Python<'_>, q: PyReadonlyArray1<'_, f32>, k: usize, psi: f64) -> PyResult<(Vec<u64>, Vec<u64>, Vec<u64>, Vec<u64>, Vec<u64>, Vec<u64>, Vec<u64>, Vec<u64>, f64)> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, Some(k), psi)?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        Ok(py.detach(|| self.pool.install(|| {
            liminal::v2::q::PROF.store(true, Relaxed);
            let (tm, c0) = (std::time::Instant::now(), unsafe { core::arch::x86_64::_rdtsc() });
            let mut st = ad.knn(ix, q, k, vis, psi, plan).0.st;
            let c1 = unsafe { core::arch::x86_64::_rdtsc() };
            liminal::v2::q::PROF.store(false, Relaxed);
            st.cyc[liminal::v2::q::P_QUERY] = c1 - c0;
            let misc = vec![st.full_reads, st.touched, st.clusters_open, st.groups];
            (st.cyc.to_vec(), st.cyx.to_vec(), st.lcyc.clone(), st.enter.clone(), st.blocks.clone(), st.dec_in.clone(), st.dec_out.clone(), misc, (c1 - c0) as f64 / tm.elapsed().as_secs_f64())
        })))
    }

    /// The approximate queries' measured constants (`adaptive::Measured`, microseconds)""")
print("instrumented")
