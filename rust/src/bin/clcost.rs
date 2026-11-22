//! Study (Track C): the fixed cost of a cluster opened on the approximate k-NN's index path.
//!
//! Environment: CL_INDEX (index directory), CL_QUERIES (npy, f32 or f64 rows), CL_NQ (queries, default all),
//! CL_PSIS (comma-separated, default 4.5), CL_SHARE (visible share of the entities, 1 = all; a share below 1 is a
//! random set by a hash of the entity id), CL_K (10), CL_REPS (timed passes, 3), CL_MEASURE (times the cost model is
//! timed and printed, 0), CL_CONSTS (the Measured constants as `name=value` lines: read when the file exists, else
//! timed and written there, so that two builds price the same plans), CL_TRUTH (the exact answers' ids, read when the
//! file exists, else computed and written), CL_OUT (prefix of the files of answers and work, one per psi), CL_PROF (1:
//! the profiled pass, default 1), CL_CORE (pin the thread).
use std::io::Write;
use std::time::Instant;
use vexact::v2::adaptive::{measure, Adaptive, Measured};
use vexact::v2::q::*;
use vexact::v2::{open, OpenOptions};

fn env(k: &str, d: &str) -> String {
    std::env::var(k).unwrap_or_else(|_| d.to_string())
}

fn hash64(mut x: u64) -> u64 {
    x = x.wrapping_add(0x9E37_79B9_7F4A_7C15);
    x = (x ^ (x >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    x ^ (x >> 31)
}

fn fnv(h: &mut u64, b: &[u8]) {
    for &x in b {
        *h ^= x as u64;
        *h = h.wrapping_mul(0x100_0000_01b3);
    }
}

fn main() {
    let dir = env("CL_INDEX", "");
    if let Ok(c) = env("CL_CORE", "").parse::<usize>() {
        vexact::util::pin(c);
    }
    // an index saved by another build of the library is stale: encoded again (deterministic) and saved in its place
    let (_p, ix) = match open(&dir, &OpenOptions::default(), &mut |_| {}) {
        Ok(x) => x,
        Err(e) => {
            println!("rebuilding: {e}");
            vexact::v2::rebuild(&dir, &vexact::v2::BuildOptions::default(), &mut |_| {}).unwrap()
        }
    };
    println!("code hash {:016x}", ix.code_hash());
    // the re-pack thresholds are timed at every open: fixed here so that two builds lay their blocks out alike
    let mut ix = ix;
    if let Ok(r) = std::env::var("CL_REPACK") {
        ix.repack = r.split(',').map(|x| x.parse().unwrap()).collect();
        assert_eq!(ix.repack.len(), ix.meta.nl());
    }
    let ix = ix;
    let (n, nl) = (ix.n(), ix.meta.nl());
    let kk: usize = env("CL_K", "10").parse().unwrap();
    let reps: usize = env("CL_REPS", "3").parse().unwrap();
    let share: f64 = env("CL_SHARE", "1").parse().unwrap();
    let psis: Vec<f64> = env("CL_PSIS", "4.5").split(',').map(|s| s.parse().unwrap()).collect();
    let prof = env("CL_PROF", "1") == "1";
    let hz = {
        let (t, c0) = (Instant::now(), unsafe { core::arch::x86_64::_rdtsc() });
        while t.elapsed().as_secs_f64() < 0.2 {}
        (unsafe { core::arch::x86_64::_rdtsc() } - c0) as f64 / t.elapsed().as_secs_f64()
    };
    println!("index {dir}: n {n}, rows {}, clusters {}, groups {}, levels {nl} ({} deterministic); tsc {:.3} GHz", ix.nrows, ix.k(), ix.groups.len(), ix.meta.ndl(), hz / 1e9);

    // the cost model, timed R times
    let nmeas: usize = env("CL_MEASURE", "0").parse().unwrap();
    for i in 0..nmeas {
        let t = Instant::now();
        let m = measure(&ix).unwrap();
        println!("measure {i}: cl_us {:.3} cut_us {:.3} dir_us {:.3} row_us {:?} cut_row_us {:?} grp_us {:.2} sig_us {:.3} ({:.1}s)", m.cl_us, m.cut_us, m.dir_us,
                 m.row_us.map(|x| (x * 1e4).round() / 1e4), m.cut_row_us.map(|x| (x * 1e4).round() / 1e4), m.grp_us, m.sig_us, t.elapsed().as_secs_f64());
    }
    // the breakdown of the cost model's index-path reads (each on a fresh reader, as measure_once reads them)
    #[cfg(feature = "fine")]
    if nmeas > 0 && prof {
        let _ = vexact::v2::q::fine::take();
        PROF.store(true, std::sync::atomic::Ordering::Relaxed);
        let _ = measure(&ix).unwrap();
        PROF.store(false, std::sync::atomic::Ordering::Relaxed);
        print_fine("measure's index-path reads", &vexact::v2::q::fine::take(), hz, nl);
    }

    if env("CL_TABLES", "0") == "1" {
        tables_bench(&ix, &env("CL_QUERIES", ""), hz);
    }

    if env("CL_NQ", "1") == "0" {
        return;
    }
    let cpath = env("CL_CONSTS", "");
    let m = match std::fs::read_to_string(&cpath) {
        Ok(s) => Measured::from_kv(&s).unwrap(),
        Err(_) => {
            let m = measure(&ix).unwrap();
            if !cpath.is_empty() {
                std::fs::write(&cpath, m.to_kv()).unwrap();
            }
            m
        }
    };
    println!("constants: {}", m.to_kv().trim().replace('\n', " "));
    let ad = Adaptive::new(&ix, m).unwrap();
    let plan = Plan::default();

    let qn = vexact::util::read_npy(&env("CL_QUERIES", ""));
    let (qs, d) = qn.rows_f32("queries").unwrap();
    let nq = env("CL_NQ", "1000000").parse::<usize>().unwrap().min(qs.len() / d);
    let queries: Vec<Vec<f32>> = (0..nq).map(|i| {
        let mut q = vec![0f32; n];
        q[..d].copy_from_slice(&qs[i * d..(i + 1) * d]);
        q
    }).collect();
    let vis = (share < 1.0).then(|| {
        let bm: roaring::RoaringBitmap = (0..ix.nrows as u32).filter(|&e| (hash64(e as u64 ^ 0x5eed) % 1_000_000) < (share * 1e6) as u64).collect();
        Vis2::new(&ix, &bm)
    });
    let vis = vis.as_ref();

    // the exact answers
    let tpath = env("CL_TRUTH", "");
    let truth: Vec<Vec<u32>> = match std::fs::read(&tpath) {
        Ok(b) if b.len() == nq * kk * 4 => b.chunks_exact(kk * 4).map(|c| c.chunks_exact(4).map(|x| u32::from_le_bytes(x.try_into().unwrap())).collect()).collect(),
        _ => {
            let t = Instant::now();
            let tr: Vec<Vec<u32>> = queries.iter().map(|q| {
                let mut e: Vec<u32> = ad.knn(&ix, q, kk, vis, f64::INFINITY, plan).0.ents.iter().map(|x| x.1).collect();
                e.resize(kk, u32::MAX);
                e
            }).collect();
            if !tpath.is_empty() {
                std::fs::write(&tpath, tr.iter().flatten().flat_map(|x| x.to_le_bytes()).collect::<Vec<u8>>()).unwrap();
            }
            println!("exact answers of {nq} queries in {:.1}s", t.elapsed().as_secs_f64());
            tr
        }
    };

    for &psi in &psis {
        // warm, then timed passes (the profiler off), then the profiled pass
        let mut sig = 0xcbf2_9ce4_8422_2325u64;
        let mut work = String::new();
        let mut hits = 0usize;
        let mut ents_all = Vec::new();
        for (qi, q) in queries.iter().enumerate() {
            let (o, info) = ad.knn(&ix, q, kk, vis, psi, plan);
            for &(s, e) in &o.ents {
                fnv(&mut sig, &s.to_bits().to_le_bytes());
                fnv(&mut sig, &e.to_le_bytes());
            }
            let st = &o.st;
            let w = format!("{qi} touched {} full {} open {} enter {:?} in {:?} out {:?} read {:?} index {} direct {}\n", st.touched, st.full_reads, st.clusters_open, st.enter, st.dec_in, st.dec_out, info.read, info.index, info.direct);
            fnv(&mut sig, w.as_bytes());
            work.push_str(&w);
            let tr = &truth[qi];
            hits += o.ents.iter().filter(|x| tr.contains(&x.1)).count();
            ents_all.push(o.ents);
        }
        let out = env("CL_OUT", "");
        if !out.is_empty() {
            let mut f = std::fs::File::create(format!("{out}.psi{psi}.txt")).unwrap();
            for (qi, e) in ents_all.iter().enumerate() {
                writeln!(f, "{qi} {:?}", e.iter().map(|x| (x.0.to_bits(), x.1)).collect::<Vec<_>>()).unwrap();
            }
            f.write_all(work.as_bytes()).unwrap();
        }
        let mut times = Vec::new();
        for _ in 0..reps {
            let t = Instant::now();
            for q in &queries {
                std::hint::black_box(ad.knn(&ix, q, kk, vis, psi, plan));
            }
            times.push(t.elapsed().as_secs_f64() * 1e6 / nq as f64);
        }
        times.sort_by(f64::total_cmp);
        println!("psi {psi}: recall@{kk} {:.4}, us/query median of {reps} passes {:.1} (all {:?}); answers+work signature {sig:016x}", hits as f64 / (nq * kk) as f64, times[reps / 2], times.iter().map(|x| x.round()).collect::<Vec<_>>());
        if prof {
            PROF.store(true, std::sync::atomic::Ordering::Relaxed);
            #[cfg(feature = "fine")]
            let _ = vexact::v2::q::fine::take();
            let mut cyc = [0u64; 32];
            let mut open = 0u64;
            for q in &queries {
                let (o, _) = ad.knn(&ix, q, kk, vis, psi, plan);
                for (a, b) in cyc.iter_mut().zip(o.st.cyc) {
                    *a += b;
                }
                open += o.st.clusters_open;
            }
            PROF.store(false, std::sync::atomic::Ordering::Relaxed);
            let us = |c: u64| c as f64 / hz * 1e6 / nq as f64;
            let names = [(P_PLAN, "PLAN"), (P_SPREAD, "SPREAD"), (P_ORDER, "ORDER"), (P_CHOICE, "CHOICE"), (P_BASIS, "BASIS"), (P_GPOST, "GPOST"), (P_ROTLATE, "ROTLATE"), (P_CLSETUP, "CLSETUP"), (P_INIT, "INIT"), (P_LVSETUP, "LVSETUP"), (P_TABLES, "TABLES"), (P_REPACK, "REPACK"), (P_DECODE, "DECODE"), (P_BOUNDS, "BOUNDS"), (P_COMPACT, "COMPACT"), (P_FULL, "FULL"), (P_QUERY, "QUERY")];
            println!("  profiled: clusters opened {:.1}/query; us/query: {}", open as f64 / nq as f64, names.iter().map(|(i, s)| format!("{s} {:.1}", us(cyc[*i]))).collect::<Vec<_>>().join(" "));
            println!("  per opened cluster (us): CLSETUP {:.2} INIT {:.2} LVSETUP {:.2} TABLES {:.2} DECODE {:.2} BOUNDS {:.2} REPACK {:.2} COMPACT {:.2}", us(cyc[P_CLSETUP]) * nq as f64 / open.max(1) as f64,
                     us(cyc[P_INIT]) * nq as f64 / open.max(1) as f64, us(cyc[P_LVSETUP]) * nq as f64 / open.max(1) as f64, us(cyc[P_TABLES]) * nq as f64 / open.max(1) as f64,
                     us(cyc[P_DECODE]) * nq as f64 / open.max(1) as f64, us(cyc[P_BOUNDS]) * nq as f64 / open.max(1) as f64, us(cyc[P_REPACK]) * nq as f64 / open.max(1) as f64, us(cyc[P_COMPACT]) * nq as f64 / open.max(1) as f64);
            #[cfg(feature = "fine")]
            print_fine(&format!("psi {psi} in-query index-path visits"), &vexact::v2::q::fine::take(), hz, nl);
        }
    }
}

/// The tables' pieces timed alone: per level, its units; group_tab, then combine_lut for every cluster of the group
/// (each once, in cluster order: centre tables from memory) and for one cluster repeatedly (in cache), in TSC ticks
/// per unit.
fn tables_bench(ix: &vexact::v2::Index2, qpath: &str, hz: f64) {
    use vexact::v2::kern::*;
    let (n, nl) = (ix.n(), ix.meta.nl());
    let qn = vexact::util::read_npy(qpath);
    let (qs, d) = qn.rows_f32("queries").unwrap();
    let mut q = vec![0f32; n];
    q[..d].copy_from_slice(&qs[..d]);
    let pr = prep2(ix, &q).unit();
    let g = 0;
    let gp = &ix.groups[g];
    let mut st = vexact::kernel::Stats::new(nl);
    let gq = get_gq2(ix, &pr, g, &mut st);
    let rot = get_rot(ix, &pr, gq, &mut st);
    let cls: Vec<usize> = (0..ix.k()).filter(|&c| ix.cl[c].g == g).collect();
    let t = |c0: u64| unsafe { core::arch::x86_64::_rdtsc() } - c0;
    let now = || unsafe { core::arch::x86_64::_rdtsc() };
    println!("tables: group {g}, {} clusters; per level: units, parts, fields; ticks per unit: group_tab, combine (each cluster once), combine (one cluster, hot)", cls.len());
    for l in 0..nl {
        let lp = &gp.levels[l];
        let w = if l < ix.meta.ndl() { &gq.wq[..] } else { &rot.wq[..] };
        let nf: usize = lp.parts.iter().map(|p| p.fields.len()).sum();
        let c0 = now();
        let reps = 20;
        for _ in 0..reps {
            std::hint::black_box(unsafe { group_tab(w, lp, &ix.etab) });
        }
        let gt_t = t(c0) as f64 / reps as f64;
        let gt = unsafe { group_tab(w, lp, &ix.etab) };
        let mut lut = LevelLut::default();
        let c0 = now();
        let alphas: Vec<f32> = cls.iter().map(|&ci| cluster_q2w(ix, ci, gq, &pr, pr.qm(ix, ci), false).alr).collect();
        let cq_t = t(c0) as f64 / cls.len() as f64;
        let c0 = now();
        for (&ci, &alpha) in cls.iter().zip(&alphas) {
            unsafe { combine_lut(&gt, &ix.ctab[ci][l], lp, alpha, None, &mut lut) };
        }
        let cold = t(c0) as f64 / cls.len() as f64 + cq_t;
        let ci = cls[0];
        let alpha = cluster_q2w(ix, ci, gq, &pr, pr.qm(ix, ci), false).alr;
        let c0 = now();
        for _ in 0..reps {
            unsafe { combine_lut(&gt, &ix.ctab[ci][l], lp, alpha, None, &mut lut) };
        }
        let hot = t(c0) as f64 / reps as f64;
        let u = lp.units as f64;
        println!("  level {l}: {} units, {} parts, {nf} fields, {} scalar rows; group_tab {:.1}, combine cold {:.1} (cluster_q2w {:.0} ticks a cluster taken off), hot {:.1} ticks/unit; combine hot {:.2} us a table", lp.units, lp.parts.len(), lp.srows, gt_t / u, (cold - cq_t) / u, cq_t, hot / u, hot / hz * 1e6);
    }
}

#[cfg(feature = "fine")]
fn print_fine(what: &str, f: &[u64; vexact::v2::q::fine::N], hz: f64, nl: usize) {
    use vexact::v2::q::fine::*;
    let ncl = f[FC_CL].max(1) as f64;
    let nvis = f[FC_VIS].max(1) as f64;
    println!("  fine, {what}: {} visits, {} opened, {:.0} candidates per opened; tables per level {:?}", f[FC_VIS], f[FC_CL], f[FC_CANDS] as f64 / ncl, (0..nl).map(|l| f[FC_TAB + l]).collect::<Vec<_>>());
    let mut sum = 0u64;
    let mut s = String::new();
    for (i, name) in NAMES.iter().enumerate() {
        if i == F_VISIT {
            continue;
        }
        sum += f[i];
        // pre, cut and cands are paid by every index-path visit; the rest by the opened ones
        let per = if i <= F_CANDS { nvis } else { ncl };
        s.push_str(&format!("{name} {:.0} ({:.2} us); ", f[i] as f64 / per, f[i] as f64 / per / hz * 1e6));
    }
    println!("  cycles per visit / opened cluster: {s}");
    println!("  VISIT total {:.0} cycles ({:.2} us) per visit, marks' sum {:.0}", f[F_VISIT] as f64 / nvis, f[F_VISIT] as f64 / nvis / hz * 1e6, sum as f64 / nvis);
}
