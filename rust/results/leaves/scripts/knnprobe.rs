// knnprobe FITDIR QUERIES.npy Q0 Q1 [REPS]: exact k-NN (k 10) on the index saved in FITDIR (opened, nothing encoded),
// pinned to the calling CPU: per query the median ms and the seed, sweep and selection times, rows touched, full reads,
// rows past each level and the clusters opened; then their means.
use vexact::v2::*;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (dir, qf, q0, q1) = (&a[1], &a[2], a[3].parse::<usize>().unwrap(), a[4].parse::<usize>().unwrap());
    let reps: usize = a.get(5).map_or(3, |x| x.parse().unwrap());
    let (_, ix) = open(dir, &OpenOptions::default(), &mut |_| {}).unwrap();
    let npy = vexact::util::read_npy(qf);
    let d = npy.shape[1];
    let qs: Vec<f64> = npy.data.chunks_exact(8).map(|b| f64::from_le_bytes(b.try_into().unwrap())).collect();
    let n = ix.n();
    let plan = q::Plan::default();
    let mut tot = [0f64; 8];
    for qi in q0..q1 {
        let mut q = vec![0f32; n];
        for j in 0..d { q[j] = qs[qi * d + j] as f32; }
        let mut ts = Vec::new();
        let mut last = None;
        for _ in 0..reps {
            let t = std::time::Instant::now();
            let o = q::knn2(&ix, &q, 10, None, plan);
            ts.push(t.elapsed().as_secs_f64() * 1e3);
            last = Some(o);
        }
        ts.sort_by(f64::total_cmp);
        let o = last.unwrap();
        let v = [ts[reps / 2], o.t_seed, o.t_sweep, o.t_sel, o.st.touched as f64, o.st.full_reads as f64, o.st.enter.get(1).copied().unwrap_or(0) as f64, o.st.clusters_open as f64];
        for (t, x) in tot.iter_mut().zip(v) { *t += x; }
    }
    let m = (q1 - q0) as f64;
    println!("ms {:.2} seed {:.2} sweep {:.2} sel {:.2} touched {:.0} full {:.0} past_l0 {:.0} open {:.1} ({} clusters, {} units)",
             tot[0] / m, tot[1] / m, tot[2] / m, tot[3] / m, tot[4] / m, tot[5] / m, tot[6] / m, tot[7] / m, ix.k(), ix.units());
}
