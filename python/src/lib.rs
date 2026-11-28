//! Python bindings over the fast-scan index for ANN-Benchmarks, VIBE and `bench`: open a directory written by
//! `crates/liminal/tools/fit.py` and answer k-NN queries (exact or approximate) and threshold queries one at a time, on one thread.
use numpy::{PyArray1, PyReadonlyArray1, PyReadonlyArray2};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use roaring::RoaringBitmap;
use liminal::index::Params;
use std::sync::atomic::Ordering::Relaxed;
use liminal::v2::adaptive::{measured_constants, Adaptive, AdaptiveInfo, CalOpts, PSI};
use liminal::v2::q::{disk_constants, knn2, knn2_fast, prep2, query_ok, threshold2, threshold_ok, to_bitmap2, Approx, KnnOut2, Opts2, Plan, PlanMode, Vis2};
use liminal::v2::{disk, open, saved_options, BuildOptions, Full2, Index2, OpenOptions};

#[pyclass(module = "pyliminal")]
struct Index {
    _p: Params,
    ix: Index2,
    plan: Plan,
    /// The legacy approximate order (`spread`, by nprobe), kept as the comparison arm until the owner's benchmark has
    /// run.
    approx: Approx,
    vis: Option<Vis2>,
    pool: rayon::ThreadPool,
    /// The approximate queries (`v2::adaptive`) with this machine's measured constants (timed at the first open on
    /// this machine and cached in the index directory), or why they cannot run.
    adaptive: Result<Adaptive, String>,
    /// The index directory (the one-price stop's calibration is stored there).
    dir: String,
}

/// The query's length against the index's, the query itself (`query_ok`), and k at least 1 (k-NN), as errors to raise.
fn check_query(ix: &Index2, q: &[f32], k: Option<usize>) -> PyResult<()> {
    if q.len() != ix.n() {
        return Err(PyValueError::new_err(format!("the query has {} values, the index {}", q.len(), ix.n())));
    }
    query_ok(q).map_err(PyValueError::new_err)?;
    if k == Some(0) {
        return Err(PyValueError::new_err("k must be at least 1"));
    }
    Ok(())
}

/// What an approximate query did, as a dict.
fn info_dict<'py>(py: Python<'py>, i: &AdaptiveInfo) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let d = pyo3::types::PyDict::new(py);
    d.set_item("path", i.path)?;
    for (key, x) in [("visited", i.read.len()), ("direct", i.direct), ("index", i.index), ("groups", i.groups), ("spreads", i.spreads)] {
        d.set_item(key, x)?;
    }
    d.set_item("rekeys", i.rekeys)?;
    d.set_item("batched", i.batched)?;
    // the clusters read (in order) and, for today's k-NN, those read straight into the direct batch
    d.set_item("read", i.read.clone())?;
    d.set_item("batch", i.batch.clone())?;
    // k-NN's index-path clusters whose survivors' gate decided, and those read through the randomised levels
    d.set_item("gated", i.gated)?;
    d.set_item("rand", i.rand)?;
    // the one-price stop (run by a usable stored calibration): tau-hat, its Newton steps, the clusters in the cut, and the cycles of
    // the tau-hat solve and of the whole query (path "oneprice" only)
    d.set_item("tau", i.tau)?;
    d.set_item("tau_steps", i.tau_steps)?;
    d.set_item("cut", i.cut)?;
    d.set_item("tau_cyc", i.tau_cyc)?;
    d.set_item("query_cyc", i.query_cyc)?;
    // approximate k-NN: why today's stop answered instead of the one-price stop ("" when the stop ran): "no calibration",
    // "too few queries", "empty calibration", "visible set", "switched off"
    d.set_item("fallback", i.fallback)?;
    // the one-price stop: the gamma it read with and the k it was read at (a calibration across k reads it off its curve)
    d.set_item("gamma", i.gamma)?;
    d.set_item("k_eff", i.k_eff)?;
    for (key, x) in [("cost", i.cost), ("direct_cost", i.direct_cost), ("index_cost", i.index_cost), ("sigma_cost", i.sigma_cost), ("scan_cost", i.scan_cost), ("delta", i.delta), ("rho", i.rho)] {
        d.set_item(key, x)?;
    }
    Ok(d)
}

#[pymethods]
impl Index {
    /// Open the index saved in the fitted directory `dir` (from `crates/liminal/tools/fit.py`) when it was built with these options
    /// (`v2::saved_options`) and is not stale (`v2::open`, which maps it and encodes nothing); else encode the fit and
    /// save the index there (`v2::rebuild`). Queries run on one thread, pinned to `core` when given. The approximate
    /// queries' cost model is read from the index directory's cache, or timed there on that core (a few seconds, once
    /// per machine, library and index: `adaptive::measured_constants`).
    /// `plan`: "auto" (the planner: in memory, the support table and the rule in rows; nothing is timed), "index" (every
    /// cluster the support table leaves open on the index path), "flat" (decided from full vectors) or "scan".
    /// `dlv`: the deterministic levels' cumulative bytes (a build input, e.g. [16, 32]); None: the library's default
    /// (`BuildOptions::default()`, two levels at 16 and 32 B); [] (empty): the fit's six levels (4 / 8 / 12 / 16 / 24 /
    /// 32 B), the bindings' default before the benchmarks moved to the library's.
    /// One directory holds one index (`dir/encoded`): two `Index(dir)` with different `dlv` replace each other's saved
    /// index, each rebuilding it; give each variant a directory of its own (`cp -al` of the fit).
    /// `ddec`: the deterministic levels that decide in threshold queries, as a bit mask (None: all).
    ///
    /// Disk mode, for runs under a memory cap (as `crates/liminal-cli/src/run2.rs` `--full-file` and its options): `full_file` writes
    /// the full vectors to a new file there (`Rows::to_file`: never inside a saved index's `encoded-*` directory, never
    /// over the fit's vectors or a file this process maps) and maps it with `advice` (normal, random, sequential),
    /// evicted from the page cache. `read` "uring" reads the rows the index path leaves with pread through io_uring (and
    /// the planner prices those reads: its disk constants are read from the index directory's cache or timed once,
    /// `disk_constants`), "mmap" through the mapping (not priced). `willneed` asks the kernel to start reading a batch's
    /// pages before it is decided; `direct_min` (bytes; None: never) reads extents at least that large with O_DIRECT;
    /// `dontcache_min` (bytes; None: never) reads extents from that size up to `direct_min` with RWF_DONTCACHE.
    /// `priced` overrides whether the planner prices the reads. Without `full_file` an opened index reads its vectors
    /// through the saved index's own mapping (normal advice, not priced).
    /// `rebuild`: when False, an index that is missing, saved with other options or stale (another fit or another build of
    /// the library) is an error instead of being re-encoded in place (the benchmark harness opens shared indexes so).
    /// `rule`: the exact planner's rule in rows in memory, "fixed" (`Plan::default`'s R0 and kappa) or "measured"
    /// (from this machine's measured constants, `adaptive::Measured::rule` at the index's typical cluster size).
    #[new]
    #[pyo3(signature = (dir, core=None, plan="auto", dlv=None, ddec=None, full_file=None, advice="random",
                        read="uring", willneed=true, direct_min=Some(8192), dontcache_min=None, priced=None, rule="fixed",
                        rebuild=true))]
    #[allow(clippy::too_many_arguments)]
    fn new(py: Python<'_>, dir: String, core: Option<usize>, plan: &str, dlv: Option<Vec<usize>>, ddec: Option<u32>,
           full_file: Option<String>, advice: &str, read: &str, willneed: bool, direct_min: Option<usize>, dontcache_min: Option<usize>,
           priced: Option<bool>, rule: &str, rebuild: bool) -> PyResult<Index> {
        if rule != "fixed" && rule != "measured" {
            return Err(PyValueError::new_err(format!("rule is fixed or measured, not {rule:?}")));
        }
        if read != "uring" && read != "mmap" {
            return Err(PyValueError::new_err(format!("read is uring or mmap, not {read:?}")));
        }
        let mode = match plan {
            "auto" => PlanMode::Auto,
            "index" => PlanMode::Index,
            "flat" => PlanMode::Flat,
            "scan" => PlanMode::Scan,
            _ => return Err(PyValueError::new_err(format!("plan is auto, index, flat or scan, not {plan:?}"))),
        };
        py.detach(|| {
            let dlv = match dlv {
                None => BuildOptions::default().dlv,
                Some(v) if v.is_empty() => None,
                v => v,
            };
            let o = BuildOptions { dlv, ..BuildOptions::default() };
            let mut log = |s: String| eprintln!("{s}");
            let same = saved_options(&dir).is_ok_and(|s| s.encoding_json() == o.encoding_json());
            let (p, mut ix) = match same.then(|| open(&dir, &OpenOptions::default(), &mut log)) {
                Some(Ok(x)) => x,
                Some(Err(e)) if !rebuild => return Err(PyValueError::new_err(format!("rebuild=False and the index cannot be opened as saved: {e}"))),
                None if !rebuild => return Err(PyValueError::new_err(format!("rebuild=False and no index with these options is saved in {dir}"))),
                _ => liminal::v2::rebuild(&dir, &o, &mut log).map_err(PyValueError::new_err)?,
            };
            let mut plan = Plan { mode, ddec, ..Plan::default() };
            plan.check(&ix).map_err(PyValueError::new_err)?;
            if let Some(ff) = &full_file {
                let Full2::Real { rows } = &mut ix.full else { return Err(PyValueError::new_err("full_file needs stored vectors")) };
                let rows = std::sync::Arc::get_mut(rows).ok_or_else(|| PyValueError::new_err("the full vectors are shared; cannot move them to a file"))?;
                rows.to_file(ff, advice, &p.vector_files().iter().map(|s| s.as_str()).collect::<Vec<_>>()).map_err(PyValueError::new_err)?;
                let pol = rows.policy().ok_or_else(|| PyValueError::new_err("the full vectors were not mapped from the file"))?;
                pol.willneed.store(willneed, Relaxed);
                pol.uring.store(read == "uring", Relaxed);
                pol.priced.store(priced.unwrap_or(read == "uring"), Relaxed);
                pol.direct_min.store(direct_min.unwrap_or(usize::MAX), Relaxed);
                pol.dontcache_min.store(dontcache_min.unwrap_or(usize::MAX), Relaxed);
                if pol.priced.load(Relaxed) {
                    plan = disk_constants(&ix, plan, &dir, &mut log);
                }
            }
            let approx = Approx::spread(&ix);
            let pool = rayon::ThreadPoolBuilder::new().num_threads(1).build().map_err(|e| PyValueError::new_err(e.to_string()))?;
            if let Some(cpu) = core {
                pool.install(|| liminal::util::pin(cpu));
            }
            let mut adaptive = pool.install(|| measured_constants(&ix, &dir, &mut log)).and_then(|m| Adaptive::new(&ix, m));
            // the index's stored one-price calibration ("default"), which turns the stop on where it is usable
            if let Ok(ad) = adaptive.as_mut() {
                ad.cal = load_cal(&dir, "default").map_err(|e| log(format!("[oneprice] {e}"))).ok().flatten();
            }
            if rule == "measured" {
                let ad = adaptive.as_ref().map_err(|e| PyValueError::new_err(format!("the measured rule: {e}")))?;
                (plan.r_rows, plan.r_kappa) = ad.m.rule().unwrap_or((usize::MAX, 0.0));
            }
            Ok(Index { _p: p, ix, plan, approx, vis: None, pool, adaptive, dir: dir.clone() })
        })
    }

    /// Restrict every later query to these entity ids (any order); None lifts the restriction.
    #[pyo3(signature = (ids=None))]
    fn set_visible(&mut self, ids: Option<PyReadonlyArray1<'_, i64>>) -> PyResult<()> {
        self.vis = match ids {
            None => None,
            Some(a) => {
                let n = self.ix.nrows as i64;
                let a = a.as_slice()?;
                if let Some(&bad) = a.iter().find(|&&e| e < 0 || e >= n) {
                    return Err(PyValueError::new_err(format!("entity id {bad} is outside 0..{n}")));
                }
                let bm: RoaringBitmap = a.iter().map(|&e| e as u32).collect();
                Some(Vis2::new(&self.ix, &bm))
            }
        };
        Ok(())
    }

    /// The approximate k nearest (`v2::adaptive`): the exact query (`knn`) when psi is inf or when the exact planner
    /// scans the visible rows first (sparse visible sets); else the clusters holding a visible row read in an order that
    /// does not depend on psi, by mu + (delta + 3 rho) sigma (centre score plus a multiple of the spread of the
    /// cluster's scores along the query; delta and rho the mean and spread of the scored visible rows in their
    /// clusters' own units, 0 and 1 until two are scored), the next 8 of a stream priced ahead; psi moves only the
    /// stop, when the largest mu + (delta + psi rho) sigma of those 8 is below the running k-th best (minus infinity
    /// until k items are held). The stop is a heuristic: a cluster not yet priced may still have a key above the k-th
    /// best. Each cluster is read directly or on the index path, whichever the index's measured costs price lower.
    /// `psi` is the knob, a number of at least 0: larger reads more; 4.5 by
    /// default, the recall it gives to be measured. Where the index holds a usable one-price calibration (from at
    /// least 500 example queries; `calibrate_one_price`), queries without a visible set stop by it instead and `psi`
    /// is its dial gamma: `one_price_dial(recall)` gives a target recall's. Returns k ids whenever k items are visible
    /// (-1 only where fewer are).
    #[pyo3(signature = (q, k, psi=PSI))]
    fn knn_approx<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>, k: usize, psi: f64) -> PyResult<Bound<'py, PyArray1<i64>>> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, Some(k), psi)?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        let ents = py.detach(|| self.pool.install(|| ad.knn(ix, q, k, vis, psi, plan).0.ents));
        Ok(ids(py, &ents, k))
    }

    /// The approximate threshold query (`v2::adaptive`): the visible entity ids, ascending, scoring at least t among the
    /// clusters the support table takes in and those whose mu + psi sigma reaches t, read exactly; a subset of
    /// `threshold`'s answer, and all of it when the query hands over (to a scan, or to the exact query, when either costs
    /// no more than those reads), when psi is inf, and on a visible set the exact query scans first (`threshold` itself
    /// from the start). `psi` as for `knn_approx`.
    #[pyo3(signature = (q, t, psi=PSI))]
    fn threshold_approx<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>, t: f64, psi: f64) -> PyResult<Bound<'py, PyArray1<i64>>> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, None, psi)?;
        threshold_ok(t).map_err(PyValueError::new_err)?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        let ents = py.detach(|| self.pool.install(|| {
            let r = ad.threshold(ix, q, t, vis, psi, plan).0;
            to_bitmap2(ix, &r.rows).iter().map(|e| e as i64).collect::<Vec<i64>>()
        }));
        Ok(PyArray1::from_vec(py, ents))
    }

    /// What one approximate query did, as a dict: its path ("probe", "scan", "exact", "sparse", "empty"), the clusters
    /// visited, read directly and on the index path, the groups set up, the clusters given a spread, the modelled
    /// costs (the order's, the whole query's, and for a threshold query a scan's); and rows touched,
    /// full vectors read, clusters on the index path and the time in ms; for k-NN also the rows past the deterministic
    /// levels (`past_det`). With `t`, the threshold query at t, else k-NN at k.
    #[pyo3(signature = (q, k=10, psi=PSI, t=None))]
    fn explain_approx<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>, k: usize, psi: f64, t: Option<f64>) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, if t.is_none() { Some(k) } else { None }, psi)?;
        t.map_or(Ok(()), threshold_ok).map_err(PyValueError::new_err)?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        let tm = std::time::Instant::now();
        let (i, st, ents) = py.detach(|| self.pool.install(|| match t {
            Some(t) => {
                let (r, i) = ad.threshold(ix, q, t, vis, psi, plan);
                (i, r.st, Vec::new())
            }
            None => {
                let (r, i) = ad.knn(ix, q, k, vis, psi, plan);
                (i, r.st, r.ents)
            }
        }));
        let ms = tm.elapsed().as_secs_f64() * 1e3;
        let d = info_dict(py, &i)?;
        if t.is_none() {
            d.set_item("past_det", st.enter.get(ix.meta.ndl()).copied().unwrap_or(0))?;
            // the k-NN answer (as `knn_approx` returns it)
            d.set_item("ids", ids(py, &ents, k))?;
        }
        d.set_item("touched", st.touched)?;
        d.set_item("full_reads", st.full_reads)?;
        d.set_item("clusters_open", st.clusters_open)?;
        // rows entering each level (the last entry: full vectors) and blocks processed per level (`Stats::enter`,
        // `Stats::blocks`), and the groups the reader set up (`Stats::groups`)
        d.set_item("enter", st.enter.clone())?;
        d.set_item("blocks", st.blocks.clone())?;
        d.set_item("st_groups", st.groups)?;
        d.set_item("ms", ms)?;
        Ok(d)
    }

    /// Where one approximate query spends its time, as `profile`: the cycles of each phase (`Stats::cyc`; `P_PLAN` the
    /// centre scores, `P_SPREAD` the spreads, `P_ORDER` the order (keys, heap, stop), `P_CHOICE` the path choice, the
    /// anchor search and the race's accounting (a threshold query's support verdicts and pricing), `P_QUERY` the whole
    /// call; the counts C_SPREADS (directions projected), C_DIRECT, C_INDEX, C_GROUPS, C_VISITED) and the time stamp
    /// counter's cycles per second. With `t`, the threshold query at t.
    #[pyo3(signature = (q, k=10, psi=PSI, t=None))]
    fn profile_approx(&self, py: Python<'_>, q: PyReadonlyArray1<'_, f32>, k: usize, psi: f64, t: Option<f64>) -> PyResult<(Vec<u64>, f64)> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, if t.is_none() { Some(k) } else { None }, psi)?;
        t.map_or(Ok(()), threshold_ok).map_err(PyValueError::new_err)?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        Ok(py.detach(|| self.pool.install(|| {
            liminal::v2::q::PROF.store(true, Relaxed);
            let (tm, c0) = (std::time::Instant::now(), unsafe { core::arch::x86_64::_rdtsc() });
            let mut st = match t {
                Some(t) => ad.threshold(ix, q, t, vis, psi, plan).0.st,
                None => ad.knn(ix, q, k, vis, psi, plan).0.st,
            };
            let c1 = unsafe { core::arch::x86_64::_rdtsc() };
            liminal::v2::q::PROF.store(false, Relaxed);
            st.cyc[liminal::v2::q::P_QUERY] = c1 - c0;
            // then the cheap opening's lines (`Stats::cyc2`, `v2::q::Q_*`) at 32..40
            (st.cyc.iter().chain(&st.cyc2).copied().collect(), (c1 - c0) as f64 / tm.elapsed().as_secs_f64())
        })))
    }

    /// `explain_approx` (k-NN) with the cycle counters on (`PROF`, as `profile_approx`): the dict of `explain_approx`'s
    /// reader fields, plus `cyc` (cycles per phase, `Stats::cyc`, `P_QUERY` the whole call) and `hz` (cycles a second).
    /// For the one-price stop, its `tau_cyc` (the tau-hat solve) and `query_cyc` are then counted.
    fn explain_profile<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>, k: usize, psi: f64) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, Some(k), psi)?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        let (i, cyc, hz) = py.detach(|| self.pool.install(|| {
            liminal::v2::q::PROF.store(true, Relaxed);
            let (tm, c0) = (std::time::Instant::now(), unsafe { core::arch::x86_64::_rdtsc() });
            let (r, i) = ad.knn(ix, q, k, vis, psi, plan);
            let c1 = unsafe { core::arch::x86_64::_rdtsc() };
            liminal::v2::q::PROF.store(false, Relaxed);
            let mut st = r.st;
            st.cyc[liminal::v2::q::P_QUERY] = c1 - c0;
            (i, st.cyc.to_vec(), (c1 - c0) as f64 / tm.elapsed().as_secs_f64())
        }));
        let d = info_dict(py, &i)?;
        d.set_item("cyc", cyc)?;
        d.set_item("hz", hz)?;
        Ok(d)
    }

    /// The one-price stop's settings (`v2::oneprice::OnePrice`), as a dict: kappa (expected rows above tau-hat in
    /// units of k; 16), m (clusters priced first, over which tau-hat is solved; 16), f (the screen's margin; 1.15),
    /// width_slope and width_offset (the index path's level widths at psi = width_slope gamma + width_offset; 2 and
    /// -1.6), width_psi (the fixed width's psi when width_slope is 0; 4.5). These are the base a calibration starts from
    /// (`calibrate_one_price`); queries run by the active calibration's own settings. Where the index holds a usable
    /// calibration (`one_price_calibration`), approximate k-NN without a visible set runs the one-price stop and its
    /// psi argument is the dial gamma (read every cluster with zeta = (tau - mu) / sigma <= gamma; `one_price_dial`
    /// gives a target's gamma); otherwise today's stop answers (`explain_approx`'s "fallback" says why).
    #[getter]
    fn one_price<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
        let o = self.adaptive()?.op;
        let d = pyo3::types::PyDict::new(py);
        d.set_item("kappa", o.kappa)?;
        d.set_item("m", o.m)?;
        d.set_item("f", o.f)?;
        d.set_item("width_psi", o.width_psi)?;
        d.set_item("width_slope", o.width_slope)?;
        d.set_item("width_offset", o.width_offset)?;
        Ok(d)
    }

    /// Changes the one-price stop's settings (those given; see `one_price`).
    #[pyo3(signature = (kappa=None, m=None, f=None, width_psi=None, width_slope=None, width_offset=None))]
    #[allow(clippy::too_many_arguments)]
    fn set_one_price(&mut self, kappa: Option<f64>, m: Option<usize>, f: Option<f64>, width_psi: Option<f64>, width_slope: Option<f64>,
                     width_offset: Option<f64>) -> PyResult<()> {
        let ad = self.adaptive.as_mut().map_err(|e| PyValueError::new_err(e.clone()))?;
        let mut o = ad.op;
        o.kappa = kappa.unwrap_or(o.kappa);
        o.m = m.unwrap_or(o.m);
        o.f = f.unwrap_or(o.f);
        o.width_psi = width_psi.unwrap_or(o.width_psi);
        o.width_slope = width_slope.unwrap_or(o.width_slope);
        o.width_offset = width_offset.unwrap_or(o.width_offset);
        o.check().map_err(PyValueError::new_err)?;
        ad.op = o;
        Ok(())
    }

    /// Calibrates the one-price stop on example queries `queries` (n x dim, the index's dimension; queries of the kind
    /// that will be served): per target recall the rule (kappa, m, f, the least modelled cost) and its gamma, the least
    /// whose idealised mean recall reaches the target, raised with `refine` until the reader itself delivers it on
    /// these queries; with `fit_width` the level width fitted to this index (today's reader's psi at each target, a
    /// line in gamma). `truth` (n x >= k entity ids): the true k nearest; None: found by the exact query. `exclude`: one
    /// entity id per query not to count among the reader's answers (corpus rows used as queries: themselves).
    /// The calibration records how many queries made it; it becomes the active one (`name`), and is saved to the
    /// index directory when `save` ("default" is loaded at every open). It turns the stop on only when made from at
    /// least `min_queries()` queries; from fewer it is stored but queries keep today's stop. Returns it as a dict.
    /// `ks` (e.g. `curve_ks()`): a calibration across k (`Adaptive::calibrate_curve`), at `k` and at each of `ks` (truth
    /// then needs at least max(ks) ids a query); queries at any k from min(ks) to max(ks) then run the stop, the psi
    /// argument staying the dial of `k` (`one_price_dial`) and the stop reading its gamma at the query's k off the
    /// curve (`one_price_at`). Without `ks`, a calibration of one k: other k take today's stop ("other k").
    /// `opts`: how the calibration spends its reader passes (`adaptive::CalOpts`), comma-separated: "warm", "bisect=N",
    /// "sub=K:N" (at k >= K on the first N queries), "carry" (the own k's refinement carried to the other k), "low" /
    /// "high" / "ends" (carried, but refined at the least / largest / both k and interpolated in ln k), "line" (the other k's width off the
    /// own k's line), "nowidth" (the own k's width the default line, not searched), "threads=N"; None: the library's default.
    #[pyo3(signature = (queries, recalls=vec![0.9, 0.95, 0.99], k=10, truth=None, source="example queries".to_string(), save=true, refine=true, exclude=None,
                        fit_width=true, name="default".to_string(), ks=None, opts=None))]
    #[allow(clippy::too_many_arguments)]
    fn calibrate_one_price<'py>(&mut self, py: Python<'py>, queries: PyReadonlyArray2<'py, f32>, recalls: Vec<f64>, k: usize, truth: Option<PyReadonlyArray2<'py, i64>>,
                                source: String, save: bool, refine: bool, exclude: Option<PyReadonlyArray1<'py, i64>>, fit_width: bool, name: String,
                                ks: Option<Vec<usize>>, opts: Option<String>) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
        let o = match &opts {
            Some(s) => cal_opts(s).map_err(PyValueError::new_err)?,
            None => CalOpts::default(),
        };
        let ad = self.adaptive()?;
        let qa = queries.as_array();
        if qa.ncols() != self.ix.n() {
            return Err(PyValueError::new_err(format!("the queries have {} values, the index {}", qa.ncols(), self.ix.n())));
        }
        let qs: Vec<Vec<f32>> = qa.rows().into_iter().map(|r| r.to_vec()).collect();
        for q in &qs {
            query_ok(q).map_err(PyValueError::new_err)?;
        }
        let ex: Option<Vec<u32>> = match exclude {
            Some(e) => {
                let v: Vec<u32> = e.as_slice()?.iter().map(|&x| x as u32).collect();
                if v.len() != qs.len() {
                    return Err(PyValueError::new_err("exclude needs one entity id per query"));
                }
                Some(v)
            }
            None => None,
        };
        let kt = ks.as_ref().map_or(k, |v| v.iter().copied().chain([k]).max().unwrap_or(k));
        let tr: Option<Vec<Vec<u32>>> = truth.map(|t| t.as_array().rows().into_iter().map(|r| r.iter().take(kt).map(|&e| e as u32).collect()).collect());
        if let Some(t) = &tr {
            if t.len() != qs.len() || t.iter().any(|r| r.len() < kt) {
                return Err(PyValueError::new_err(format!("truth needs a row of at least {kt} ids per query")));
            }
        }
        let cal = py.detach(|| self.pool.install(|| match &ks {
            Some(ks) => ad.calibrate_curve_with(&self.ix, &qs, tr.as_deref(), k, ks, &recalls, &source, refine, ex.as_deref(), &o),
            None => ad.calibrate_with(&self.ix, &qs, tr.as_deref(), k, &recalls, &source, refine, ex.as_deref(), fit_width, &o),
        })).map_err(PyValueError::new_err)?;
        if save {
            let path = std::path::Path::new(&self.dir).join(liminal::v2::oneprice::cal_file(&name));
            std::fs::write(&path, cal.to_json()).map_err(|e| PyValueError::new_err(format!("{}: {e}", path.display())))?;
        }
        let d = cal_dict(py, &cal, &name)?;
        self.adaptive.as_mut().map_err(|e| PyValueError::new_err(e.clone()))?.cal = Some(cal);
        Ok(d)
    }

    /// Makes the calibration stored under `name` (`calibrate_one_price(..., name=...)`) the active one, or with None no
    /// calibration (queries keep today's stop). Returns it as a dict (None for None).
    #[pyo3(signature = (name=None))]
    fn use_one_price<'py>(&mut self, py: Python<'py>, name: Option<String>) -> PyResult<Option<Bound<'py, pyo3::types::PyDict>>> {
        let cal = match &name {
            None => None,
            Some(n) => Some(load_cal(&self.dir, n).map_err(PyValueError::new_err)?.ok_or_else(|| PyValueError::new_err(format!("no one-price calibration named {n:?} in {}", self.dir)))?),
        };
        let d = match (&cal, &name) {
            (Some(c), Some(n)) => Some(cal_dict(py, c, n)?),
            _ => None,
        };
        self.adaptive.as_mut().map_err(|e| PyValueError::new_err(e.clone()))?.cal = cal;
        Ok(d)
    }

    /// The active one-price calibration as a dict (targets, rules, the width, the queries it was made from, and
    /// whether it is usable), or None.
    #[getter]
    fn one_price_calibration<'py>(&self, py: Python<'py>) -> PyResult<Option<Bound<'py, pyo3::types::PyDict>>> {
        match &self.adaptive()?.cal {
            Some(c) => Ok(Some(cal_dict(py, c, "")?)),
            None => Ok(None),
        }
    }

    /// The fewest example queries a calibration must be made from to turn the one-price stop on.
    #[staticmethod]
    fn min_queries() -> usize {
        liminal::v2::oneprice::MIN_QUERIES
    }

    /// The active calibration's (gamma, kappa, m, f) for a target recall (that target's, or the next higher one), or
    /// None. Pass gamma as psi to `knn_approx`.
    fn one_price_dial(&self, recall: f64) -> PyResult<Option<(f64, f64, usize, f64)>> {
        Ok(self.adaptive()?.cal.as_ref().and_then(|c| c.dial_rule(recall)))
    }

    /// The gamma, level width (psi) and kappa the active calibration's stop reads with at (effective) k `k` for the dial
    /// `psi` (a gamma of the calibration's own k): `psi` itself, its width and kappa at the calibration's own k, else
    /// read off a calibration across k's curve (`Calibration::op_at`); None when no calibration is active or it covers
    /// no such k. Under a visible set the stop reads at k_eff = k N / N_vis.
    fn one_price_at(&self, psi: f64, k: f64) -> PyResult<Option<(f64, f64, f64)>> {
        Ok(self.adaptive()?.cal.as_ref().and_then(|c| {
            if (k - c.k as f64).abs() < 1e-12 {
                let o = c.op_for(psi);
                Some((psi, o.width(psi), o.kappa))
            } else {
                c.op_at(psi, k).ok().map(|(g, o)| (g, o.width_psi, o.kappa))
            }
        }))
    }

    /// The k a calibration across k stores by default (`calibrate_one_price(..., ks=...)`).
    #[staticmethod]
    fn curve_ks() -> Vec<usize> {
        liminal::v2::oneprice::CURVE_KS.to_vec()
    }

    /// The approximate queries' measured constants (`adaptive::Measured`, microseconds), with the exact planner's rule
    /// in rows they give (r_rows, r_kappa; None where every cluster would be scored directly) and the plan's own.
    #[getter]
    fn measured_costs<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
        let m = self.adaptive()?.m;
        let d = pyo3::types::PyDict::new(py);
        for line in m.to_kv().lines() {
            if let Some((key, x)) = line.split_once('=') {
                d.set_item(key, x.parse::<f64>().unwrap_or(f64::NAN))?;
            }
        }
        d.set_item("rule", m.rule())?;
        d.set_item("plan_rule", (self.plan.r_rows, self.plan.r_kappa))?;
        Ok(d)
    }

    /// The exact k nearest entity ids by cosine, best first (-1 where fewer than k are visible).
    fn knn<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>, k: usize) -> PyResult<Bound<'py, PyArray1<i64>>> {
        let q = q.as_slice()?;
        check_query(&self.ix, q, Some(k))?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        let ents = py.detach(|| self.pool.install(|| knn2(ix, q, k, vis, plan).ents));
        Ok(ids(py, &ents, k))
    }

    /// Legacy comparison arm, kept until the owner's benchmark has run: the approximate k nearest in the `spread` order
    /// by nprobe (`knn2_fast`), exact search of the visible items of the first `nprobe` clusters.
    fn knn_nprobe<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>, k: usize, nprobe: usize) -> PyResult<Bound<'py, PyArray1<i64>>> {
        let q = q.as_slice()?;
        check_query(&self.ix, q, Some(k))?;
        let (ix, ap, plan, vis) = (&self.ix, &self.approx, self.plan, self.vis.as_ref());
        let ents = py.detach(|| self.pool.install(|| knn2_fast(ix, ap, q, k, vis, nprobe, None, plan).ents));
        Ok(ids(py, &ents, k))
    }

    /// The threshold query: every visible entity id whose stored vector x has q.x >= t, ascending (int64). `q` is taken
    /// as given (pass a unit vector for cosine thresholds); the index stores unit vectors. The answer is exact: items the
    /// index's bounds cannot decide are checked on their full vectors, as `threshold2` does through the planner
    /// (as in `run2.rs` dbcmp's `index`). `verify` also checks every decided item's bounds against its full vector
    /// (slow; for tests): a bound that failed raises an error.
    #[pyo3(signature = (q, t, verify=false))]
    fn threshold<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>, t: f64, verify: bool) -> PyResult<Bound<'py, PyArray1<i64>>> {
        let q = q.as_slice()?;
        check_query(&self.ix, q, None)?;
        threshold_ok(t).map_err(PyValueError::new_err)?;
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        let (ents, viol) = py.detach(|| {
            self.pool.install(|| {
                let pr = prep2(ix, q);
                let r = threshold2(ix, &pr, t, &Opts2 { vis, verify, want_iv: false, plan });
                let ents: Vec<i64> = to_bitmap2(ix, &r.rows).iter().map(|e| e as i64).collect();
                (ents, (r.st.viol_det, r.st.viol_rand))
            })
        });
        if verify && viol != (0, 0) {
            return Err(PyValueError::new_err(format!("bounds violated: {} deterministic, {} randomised", viol.0, viol.1)));
        }
        Ok(PyArray1::from_vec(py, ents))
    }

    /// Exact k-NN of every row of `qs` on all threads (for checks, not for timing).
    fn knn_batch<'py>(&self, py: Python<'py>, qs: PyReadonlyArray2<'py, f32>, k: usize) -> PyResult<Vec<Bound<'py, PyArray1<i64>>>> {
        use rayon::prelude::*;
        let a = qs.as_array();
        let rows: Vec<Vec<f32>> = a.outer_iter().map(|r| r.to_vec()).collect();
        for q in &rows {
            check_query(&self.ix, q, Some(k))?;
        }
        let (ix, plan, vis) = (&self.ix, self.plan, self.vis.as_ref());
        let out: Vec<Vec<(f64, u32)>> = py.detach(|| rows.par_iter().map(|q| knn2(ix, q, k, vis, plan).ents).collect());
        Ok(out.iter().map(|e| ids(py, e, k)).collect())
    }

    /// The planner's constants, one `name=value` per line (the rule in rows; the disk constants are unused in memory).
    #[getter]
    fn plan(&self) -> String {
        self.plan.to_kv()
    }

    /// What one query did: rows touched, full vectors read, clusters opened on the index path, and the time in ms,
    /// exact (nprobe None) or by the legacy arm (`knn_nprobe`).
    #[pyo3(signature = (q, k, nprobe=None))]
    fn explain(&self, py: Python<'_>, q: PyReadonlyArray1<'_, f32>, k: usize, nprobe: Option<usize>) -> PyResult<(u64, u64, u64, f64)> {
        let q = q.as_slice()?;
        check_query(&self.ix, q, Some(k))?;
        let (ix, ap, plan, vis) = (&self.ix, &self.approx, self.plan, self.vis.as_ref());
        let t = std::time::Instant::now();
        let o: KnnOut2 = py.detach(|| self.pool.install(|| match nprobe {
            None => knn2(ix, q, k, vis, plan),
            Some(np) => knn2_fast(ix, ap, q, k, vis, np, None, plan),
        }));
        Ok((o.st.touched, o.st.full_reads, o.st.clusters_open, t.elapsed().as_secs_f64() * 1e3))
    }

    /// Where one query of the legacy arm (`knn_nprobe`) spends its time: the time-stamp-counter cycles of each phase
    /// (`Stats::cyc`, indexed by the `P_*` constants of `v2::q`; `P_QUERY` is the whole call), with the time stamp
    /// counter's cycles per second.
    fn profile(&self, py: Python<'_>, q: PyReadonlyArray1<'_, f32>, k: usize, nprobe: usize) -> PyResult<(Vec<u64>, f64)> {
        let q = q.as_slice()?;
        check_query(&self.ix, q, Some(k))?;
        let (ix, ap, plan, vis) = (&self.ix, &self.approx, self.plan, self.vis.as_ref());
        let (cyc, hz) = py.detach(|| self.pool.install(|| {
            liminal::v2::q::PROF.store(true, Relaxed);
            let (t, c0) = (std::time::Instant::now(), unsafe { core::arch::x86_64::_rdtsc() });
            let mut o = knn2_fast(ix, ap, q, k, vis, nprobe, None, plan);
            let c1 = unsafe { core::arch::x86_64::_rdtsc() };
            liminal::v2::q::PROF.store(false, Relaxed);
            o.st.cyc[liminal::v2::q::P_QUERY] = c1 - c0;
            (o.st.cyc.to_vec(), (c1 - c0) as f64 / t.elapsed().as_secs_f64())
        }));
        Ok((cyc, hz))
    }

    /// Drops the full vectors (when on file, from `full_file`) from this process's mappings and from the page cache;
    /// the codes stay. Returns the bytes still resident afterwards.
    fn evict_full(&self) -> usize {
        match self.ix.own_rows() {
            Some(r) => {
                r.evict();
                r.resident()
            }
            None => 0,
        }
    }

    /// Bytes of the full vectors resident in the page cache (0 when they are in memory, not on file).
    fn full_resident(&self) -> usize {
        self.ix.own_rows().map_or(0, |r| r.resident())
    }

    /// The file the full vectors are mapped from, if any.
    #[getter]
    fn full_path(&self) -> Option<String> {
        self.ix.own_rows().and_then(|r| r.file_path()).map(|p| p.to_string_lossy().to_string())
    }

    /// The process-wide counters of full-vector reads through the reader (disk mode, read="uring"): reads issued,
    /// bytes read, and nanoseconds spent waiting for them (`disk::NREADS`, `NBYTES`, `WAIT_NS`). Reads through the
    /// mapping (faults) are not counted here.
    #[staticmethod]
    fn io_counters() -> (u64, u64, u64) {
        (disk::NREADS.load(Relaxed), disk::NBYTES.load(Relaxed), disk::WAIT_NS.load(Relaxed))
    }

    /// Whether io_uring can be used here.
    #[staticmethod]
    fn uring_available() -> bool {
        disk::uring_available()
    }

    /// Read-only export for offline studies (nothing on the query path changes): for the query `q`, every cluster's
    /// centre score mu_c (the int8 centres), its sigma_c(q) from the 16 stored directions and rest, both as
    /// approximate k-NN computes them (`Adaptive::centre_spreads`), and its rows n_c; three arrays of length K.
    fn centre_stats<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>) -> PyResult<(Bound<'py, PyArray1<f64>>, Bound<'py, PyArray1<f64>>, Bound<'py, PyArray1<i64>>)> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, None, 0.0)?;
        let (mu, sg) = py.detach(|| self.pool.install(|| ad.centre_spreads(&self.ix, q)));
        let nc: Vec<i64> = self.ix.cl.iter().map(|c| (c.r1 - c.r0) as i64).collect();
        Ok((PyArray1::from_vec(py, mu), PyArray1::from_vec(py, sg), PyArray1::from_vec(py, nc)))
    }

    /// Read-only export for offline studies: for the query `q`, every cluster's cheap spread rad_c sqrt(q' C q / tr C)
    /// (`Adaptive::stream_spreads`: the k-NN stream's and the one-price screen's stand-in for sigma_c), on
    /// `centre_stats`' scale; length K.
    fn stream_spreads<'py>(&self, py: Python<'py>, q: PyReadonlyArray1<'py, f32>) -> PyResult<Bound<'py, PyArray1<f64>>> {
        let q = q.as_slice()?;
        let ad = self.adaptive_args(q, None, 0.0)?;
        let v = py.detach(|| self.pool.install(|| ad.stream_spreads(&self.ix, q)));
        Ok(PyArray1::from_vec(py, v))
    }

    /// Read-only export: the cluster of every entity id (length `n`; -1 for an id no row holds).
    fn entity_clusters<'py>(&self, py: Python<'py>) -> Bound<'py, PyArray1<i32>> {
        let mut out = vec![-1i32; self.ix.nent.max(self.ix.nrows)];
        for (ci, c) in self.ix.cl.iter().enumerate() {
            for r in c.r0..c.r1 {
                out[self.ix.row_ent[r] as usize] = ci as i32;
            }
        }
        PyArray1::from_vec(py, out)
    }

    /// The dimension the index takes queries in (the fit's, padded to a multiple of 32).
    #[getter]
    fn dim(&self) -> usize {
        self.ix.n()
    }

    #[getter]
    fn n(&self) -> usize {
        self.ix.nrows
    }

    #[getter]
    fn clusters(&self) -> usize {
        self.ix.k()
    }
}

impl Index {
    /// The approximate queries' state, or why they cannot run.
    fn adaptive(&self) -> PyResult<&Adaptive> {
        self.adaptive.as_ref().map_err(|e| PyValueError::new_err(e.clone()))
    }

    /// The approximate queries' state after checking the query, k (k-NN) and psi.
    fn adaptive_args(&self, q: &[f32], k: Option<usize>, psi: f64) -> PyResult<&Adaptive> {
        check_query(&self.ix, q, k)?;
        if psi.is_nan() || psi < 0.0 {
            return Err(PyValueError::new_err(format!("psi is a number of at least 0 (inf reads every cluster), not {psi}")));
        }
        self.adaptive()
    }
}

/// The one-price calibration stored under `name` in the index directory `dir`, if there is one.
fn load_cal(dir: &str, name: &str) -> Result<Option<liminal::v2::oneprice::Calibration>, String> {
    let path = std::path::Path::new(dir).join(liminal::v2::oneprice::cal_file(name));
    match std::fs::read_to_string(&path) {
        Ok(s) => liminal::v2::oneprice::Calibration::from_json(&s).map(Some).map_err(|e| format!("{}: {e}", path.display())),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(e) => Err(format!("{}: {e}", path.display())),
    }
}

/// A one-price calibration as a dict.
fn cal_dict<'py>(py: Python<'py>, cal: &liminal::v2::oneprice::Calibration, name: &str) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    let d = pyo3::types::PyDict::new(py);
    d.set_item("name", name)?;
    d.set_item("targets", cal.targets.clone())?;
    // per target the rule chosen with its gamma and kappa: (m, f, sigmas a query, modelled cost in us)
    d.set_item("rules", cal.rules.clone())?;
    // the level width fitted (today's psi at each target; the line width_slope gamma + width_offset, or width_psi)
    d.set_item("psi_today", cal.psi_today.clone())?;
    if let Some(o) = cal.op {
        d.set_item("width_slope", o.width_slope)?;
        d.set_item("width_offset", o.width_offset)?;
        d.set_item("width_psi", o.width_psi)?;
    }
    d.set_item("source", cal.source.clone())?;
    d.set_item("queries", cal.queries)?;
    d.set_item("k", cal.k)?;
    // a calibration across k: per stored k, (k, gammas, psis) a target each
    d.set_item("curve", cal.curve.iter().map(|p| (p.k, p.gammas.clone(), p.psi_today.clone())).collect::<Vec<_>>())?;
    // where the calibration's time went (phase, seconds or reader passes), when it was just made
    d.set_item("timing", cal.timing.clone())?;
    d.set_item("refined", cal.refined)?;
    d.set_item("usable", cal.usable().is_ok())?;
    d.set_item("unusable_because", cal.usable().err())?;
    Ok(d)
}

fn ids<'py>(py: Python<'py>, ents: &[(f64, u32)], k: usize) -> Bound<'py, PyArray1<i64>> {
    let mut v = vec![-1i64; k];
    for (o, &(_, e)) in v.iter_mut().zip(ents) {
        *o = e as i64;
    }
    PyArray1::from_vec(py, v)
}

/// Sets the process-global runtime switch mask (`liminal::v2::opts`; 0, the default, is today's reader).
#[pyfunction]
fn set_opts(mask: u64) {
    liminal::v2::opts::set(mask)
}

/// The library's source fingerprint (`v2::store::LIB_FINGERPRINT`): a saved index opens only under the build that
/// saved it.
#[pyfunction]
fn lib_fingerprint() -> &'static str {
    liminal::v2::store::LIB_FINGERPRINT
}

/// The process-global runtime switch mask (`liminal::v2::opts`).
#[pyfunction]
fn get_opts() -> u64 {
    liminal::v2::opts::get()
}

#[pymodule]
fn pyliminal(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<Index>()?;
    m.add_function(wrap_pyfunction!(set_opts, m)?)?;
    m.add_function(wrap_pyfunction!(get_opts, m)?)?;
    m.add_function(wrap_pyfunction!(lib_fingerprint, m)?)?;
    Ok(())
}

/// `calibrate_one_price`'s `opts` string as `CalOpts`.
fn cal_opts(s: &str) -> Result<CalOpts, String> {
    let mut o = CalOpts::default();
    let num = |v: &str| v.parse::<usize>().map_err(|e| format!("opts {s:?}: {v:?}: {e}"));
    for part in s.split(',').map(str::trim).filter(|x| !x.is_empty()) {
        let (key, val) = part.split_once('=').map_or((part, ""), |(a, b)| (a, b));
        match key {
            "full" => o = CalOpts::full(),
            "warm" => o.warm = true,
            "bisect" => o.bisect = num(val)?,
            "sub" => {
                let (a, b) = val.split_once(':').ok_or_else(|| format!("opts {s:?}: sub=K:N"))?;
                o.sub_k = num(a)?;
                o.sub_n = num(b)?;
            }
            "carry" => o.refine_other = false,
            "low" | "high" | "ends" => {
                o.refine_other = false;
                o.refine_low |= key != "high";
                o.refine_high |= key != "low";
            }
            "line" => o.width_other = false,
            "nowidth" => o.width_own = false,
            "threads" => o.threads = num(val)?.max(1),
            _ => return Err(format!("opts {s:?}: unknown {key:?}")),
        }
    }
    Ok(o)
}
