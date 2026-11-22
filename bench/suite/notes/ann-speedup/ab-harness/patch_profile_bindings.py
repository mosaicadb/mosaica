# Adds two profiling methods to bench/annb/vexact-py/src/lib.rs of a worktree (bindings only; the library, and so its
# fingerprint and every saved index, are unchanged):
#   Index.profile_threshold(q, t) -> (cyc, hz): the exact threshold query (threshold2 through the planner, as
#       Index.threshold) with v2::q::PROF set: Stats::cyc by phase (P_* of rust/src/v2/q.rs; P_QUERY the whole call,
#       prep2 included) and the time stamp counter's cycles per second.
#   Index.profile_knn(q, k) -> (cyc, hz): the same for the exact k-NN (knn2, as Index.knn).
# usage: python3 patch_profile_bindings.py WORKTREE        (idempotent; revert with git checkout of that file)
import sys

p = sys.argv[1].rstrip("/") + "/bench/annb/vexact-py/src/lib.rs"
s = open(p).read()
if "fn profile_threshold" in s:
    print(f"{p}: already patched")
    sys.exit(0)
mark = "    /// Drops the full vectors"
assert s.count(mark) == 1, "marker not found once"
add = '''    /// Infra profiling (not upstream): the exact threshold query at t with `v2::q::PROF` set: `Stats::cyc` by phase and
    /// the time stamp counter's cycles per second (P_QUERY: the whole call, prep2 included).
    fn profile_threshold(&self, py: Python<'_>, q: PyReadonlyArray1<'_, f32>, t: f64) -> PyResult<(Vec<u64>, f64)> {
        let q = q.as_slice()?;
        check_query(&self.ix, q, None)?;
        threshold_ok(t).map_err(PyValueError::new_err)?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        Ok(py.detach(|| self.pool.install(|| {
            vexact::v2::q::PROF.store(true, Relaxed);
            let (tm, c0) = (std::time::Instant::now(), unsafe { core::arch::x86_64::_rdtsc() });
            let pr = prep2(ix, q);
            let mut r = threshold2(ix, &pr, t, &Opts2 { vis, verify: false, want_iv: false, plan });
            let c1 = unsafe { core::arch::x86_64::_rdtsc() };
            vexact::v2::q::PROF.store(false, Relaxed);
            r.st.cyc[vexact::v2::q::P_QUERY] = c1 - c0;
            (r.st.cyc.to_vec(), (c1 - c0) as f64 / tm.elapsed().as_secs_f64())
        })))
    }

    /// Infra profiling (not upstream): the exact k-NN (knn2) with `v2::q::PROF` set, as `profile_threshold`.
    fn profile_knn(&self, py: Python<'_>, q: PyReadonlyArray1<'_, f32>, k: usize) -> PyResult<(Vec<u64>, f64)> {
        let q = q.as_slice()?;
        check_query(&self.ix, q, Some(k))?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        Ok(py.detach(|| self.pool.install(|| {
            vexact::v2::q::PROF.store(true, Relaxed);
            let (tm, c0) = (std::time::Instant::now(), unsafe { core::arch::x86_64::_rdtsc() });
            let mut o = knn2(ix, q, k, vis, plan);
            let c1 = unsafe { core::arch::x86_64::_rdtsc() };
            vexact::v2::q::PROF.store(false, Relaxed);
            o.st.cyc[vexact::v2::q::P_QUERY] = c1 - c0;
            (o.st.cyc.to_vec(), (c1 - c0) as f64 / tm.elapsed().as_secs_f64())
        })))
    }

'''
s = s.replace(mark, add + mark)
open(p, "w").write(s)
print(f"{p}: patched")
