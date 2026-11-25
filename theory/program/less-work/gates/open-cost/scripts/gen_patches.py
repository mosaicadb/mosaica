# Writes Part 2's patch files: each arm of opt_arms.py made unconditional, applied to a clean copy of the
# repository's sources (no instrumentation), as a unified diff against the repository's files.
#   python3 gen_patches.py   -> ../patches/0N-*.diff
import os, shutil, subprocess, tempfile
REPO = "/home/user/liminal"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "patches")
Q = "crates/liminal/src/v2/q.rs"
A = "crates/liminal/src/v2/adaptive.rs"


def sub(root, path, old, new):
    p = os.path.join(root, path)
    s = open(p).read()
    assert s.count(old) == 1, f"{path}: {s.count(old)} matches for {old[:80]!r}"
    open(p, "w").write(s.replace(old, new))


def o_cut(r):
    sub(r, Q, """    pub coef: Option<[f32; super::order::R_MAX]>,
    pub st: Stats,
}""", """    pub coef: Option<[f32; super::order::R_MAX]>,
    /// the next cluster's (ci, running k-th best, q.m, sorted range) when the caller has computed them (the path
    /// choice prices the index path at that range): `visit` uses them for that cluster at that k-th best
    pub hint: Option<(usize, f64, f64, (usize, usize, usize, usize))>,
    pub st: Stats,
}""")
    sub(r, Q, "width: None, qq: None, coef: None, st }", "width: None, qq: None, coef: None, hint: None, st }")
    sub(r, Q, """        let coef = self.coef.take();
        let c = &ix.cl[ci];""", """        let coef = self.coef.take();
        let hint = self.hint.take().filter(|h| h.0 == ci);
        let c = &ix.cl[ci];""")
    sub(r, Q, """        let qm = pr.qm(ix, ci);
        let (u0, u1, d0, d1) = if self.top.full() && ix.nukey.is_empty() { sorted_range2(ix, ci, &cut_params2(ix, ci, pr, qm), t) } else { (c.r0, c.r1, c.r0, c.r1) };""",
        """        let qm = match hint {
            Some(h) => h.2,
            None => pr.qm(ix, ci),
        };
        // the range the caller computed at this same k-th best is this one (sorted_range2 is a function of ci, q.m
        // and t); at another t it is computed afresh
        let (u0, u1, d0, d1) = if self.top.full() && ix.nukey.is_empty() {
            match hint {
                Some(h) if h.1 == t => h.3,
                _ => sorted_range2(ix, ci, &cut_params2(ix, ci, pr, qm), t),
            }
        } else {
            (c.r0, c.r1, c.r0, c.r1)
        };""")
    sub(r, A, """                let c = cut_rows(ix, &pr, vis, ci, pr.qm(ix, ci), kth);
                (m.index(c, nv, rows), c > 0 && new_group(g))""", """                // the range at the running k-th best, handed to the visit so that it is not computed twice
                let qmc = pr.qm(ix, ci);
                let rg = sorted_range2(ix, ci, &cut_params2(ix, ci, &pr, qmc), kth);
                hint = Some((ci, kth, qmc, rg));
                let c = match vis {
                    None => rg.1 - rg.0,
                    Some(v) => v.rows.partition_point(|&r| (r as usize) < rg.1) - v.rows.partition_point(|&r| (r as usize) < rg.0),
                };
                (m.index(c, nv, rows), c > 0 && new_group(g))""")
    sub(r, A, """            let (nv, rows, g) = (nv_of(ci), rows_of(ci), ix.cl[ci].g);
            let direct = m.direct(nv, rows);""", """            let mut hint = None;
            let (nv, rows, g) = (nv_of(ci), rows_of(ci), ix.cl[ci].g);
            let direct = m.direct(nv, rows);""")
    sub(r, A, """                rd.coef = coef;
                rd.visit(ci, path);""", """                rd.coef = coef;
                rd.hint = hint;
                rd.visit(ci, path);""")


def o_step(r):
    sub(r, Q, """            let (s, m) = unsafe { det_spans(&ts, &ix.ctab[ci][..ndl], &gp.levels[..ndl], self.alr) };""",
        """            let (s, m) = det_span_bound(&ts, &ix.ctab[ci][..ndl], &gp.levels[..ndl], self.alr);""")
    sub(r, Q, """/// f32 dot product (four 16-lane accumulators)""", """/// An upper bound on det_spans' sum and largest of the combined units' ranges, from the group tables' extremes and
/// the centre tables' largest entries alone: a unit's values are v_e = Tq_e - alpha s theta_e with theta_e in
/// [0, tmax], so max v - min v <= (tmax(Tq) - tmin(Tq)) + |alpha s| tmax. Reads 6 bytes a unit, not 48. A step from
/// a larger span is a larger step: every entry still fits 16 bits and the sum of the units' entries the budget
/// (run_cluster asserts it), and the tables' error terms are computed with the step used, so soundness does not
/// depend on which span gave it.
pub fn det_span_bound(gts: &[&GTab], cts: &[CTab], levels: &[LevelPlan], alpha: f32) -> (f64, f64) {
    let (mut s, mut m) = (0f64, 0f64);
    for ((gt, ct), lp) in gts.iter().zip(cts).zip(levels) {
        let mut u = 0;
        for (p, part) in lp.parts.iter().enumerate() {
            let am = (alpha as f64 * ct.step[p] as f64).abs();
            for _ in 0..part.units() {
                let r = ((gt.tmax[u] as f64 - gt.tmin[u] as f64) + am * ct.tmax[u] as f64) * (1.0 + 1e-6);
                s += r;
                m = m.max(r);
                u += 1;
            }
        }
    }
    (s, m)
}

/// f32 dot product (four 16-lane accumulators)""")


def o_pf(r):
    sub(r, A, """            let (nv, rows, g) = (nv_of(ci), rows_of(ci), ix.cl[ci].g);
            let direct = m.direct(nv, rows);""", """            // the window's next best by the order key is the likeliest next read: its opening data, ahead
            if let Some(j) = (0..window.len()).max_by(|&a, &b| key(&window[a]).cmp(&key(&window[b]))) {
                prefetch_open(ix, window[j].0);
            }
            let (nv, rows, g) = (nv_of(ci), rows_of(ci), ix.cl[ci].g);
            let direct = m.direct(nv, rows);""")
    sub(r, A, """/// The cache of the measured constants in an index directory.""", """/// Prefetch what opening cluster ci reads first: its stored centre (q.m), its f32 mean (cluster_q2w), its keys
/// around the middle (the sorted range's search), its deterministic levels' centre tables, and the first lines of
/// its first level's codes.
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


def o_buf(r):
    sub(r, Q, """    pub coef: Option<[f32; super::order::R_MAX]>,
    pub st: Stats,
}""", """    pub coef: Option<[f32; super::order::R_MAX]>,
    /// the candidate list's buffer, kept between visits
    cbuf: Vec<u32>,
    pub st: Stats,
}""")
    sub(r, Q, "width: None, qq: None, coef: None, st }", "width: None, qq: None, coef: None, cbuf: Vec::new(), st }")
    sub(r, Q, """        let mut cands: Vec<u32> = match vis {
            None => (0..(d1 - d0) as u32).map(|i| i + (d0 - c.r0) as u32).collect(),
            Some(_) => self.vis_rows(d0, d1).iter().map(|&r| r - c.r0 as u32).collect(),
        };""", """        let mut cands = std::mem::take(&mut self.cbuf);
        cands.clear();
        match vis {
            None => cands.extend((0..(d1 - d0) as u32).map(|i| i + (d0 - c.r0) as u32)),
            Some(_) => cands.extend(self.vis_rows(d0, d1).iter().map(|&r| r - c.r0 as u32)),
        };""")
    sub(r, Q, """        self.top.score(ix, pr, &self.pend, &mut self.st);
        self.st.cyc[P_FULL] += tick() - tf;
    }

    /// The running k-th best score""", """        self.top.score(ix, pr, &self.pend, &mut self.st);
        self.st.cyc[P_FULL] += tick() - tf;
        self.cbuf = cands;
    }

    /// The running k-th best score""")


ARMS = [("01-reuse-sorted-range", [o_cut]), ("02-integer-step-bound", [o_step]), ("03-prefetch-next-opening", [o_pf]),
        ("04-candidate-buffer", [o_buf])]
os.makedirs(OUT, exist_ok=True)
for name, fs in ARMS:
    t = tempfile.mkdtemp()
    for f in (Q, A):
        os.makedirs(os.path.dirname(os.path.join(t, f)), exist_ok=True)
        shutil.copy(os.path.join(REPO, f), os.path.join(t, f))
    for fn in fs:
        fn(t)
    out = ""
    for f in (Q, A):
        d = subprocess.run(["diff", "-u", "--label", f"a/{f}", "--label", f"b/{f}", os.path.join(REPO, f), os.path.join(t, f)],
                           capture_output=True, text=True).stdout
        out += d
    open(os.path.join(OUT, name + ".diff"), "w").write(out)
    shutil.rmtree(t)
    print(name, len(out.splitlines()), "lines")
