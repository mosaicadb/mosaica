// Temporary: the threshold queries of thrrepro.py on a saved index, outside Python, for a sanitiser run.
use vexact::v2::q::{prep2, threshold2, Opts2, Plan};
use vexact::v2::{open, OpenOptions};

fn npy(path: &str) -> (Vec<usize>, Vec<u8>, String) {
    let b = std::fs::read(path).unwrap();
    let hl = u16::from_le_bytes([b[8], b[9]]) as usize;
    let h = String::from_utf8_lossy(&b[10..10 + hl]).to_string();
    let descr = h.split("'descr': '").nth(1).unwrap().split('\'').next().unwrap().to_string();
    let shape: Vec<usize> = h.split("'shape': (").nth(1).unwrap().split(')').next().unwrap().split(',').filter_map(|s| s.trim().parse().ok()).collect();
    (shape, b[10 + hl..].to_vec(), descr)
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (dir, prep) = (&a[1], &a[2]);
    let mut log = |s: String| eprintln!("{s}");
    let (_p, ix) = open(dir, &OpenOptions::default(), &mut log).unwrap();
    let (qs, qb, qd) = npy(&format!("{prep}/queries.npy"));
    let (ts, tb, td) = npy(&format!("{prep}/thresholds.npy"));
    assert_eq!(td, "<f8");
    let d = qs[1];
    let q: Vec<f32> = match qd.as_str() {
        "<f4" => qb.chunks_exact(4).map(|c| f32::from_le_bytes(c.try_into().unwrap())).collect(),
        "<f8" => qb.chunks_exact(8).map(|c| f64::from_le_bytes(c.try_into().unwrap()) as f32).collect(),
        x => panic!("queries {x}"),
    };
    let t: Vec<f64> = tb.chunks_exact(8).map(|c| f64::from_le_bytes(c.try_into().unwrap())).collect();
    let pool = rayon::ThreadPoolBuilder::new().num_threads(1).build().unwrap();
    let plan = Plan::default();
    let mut v = vec![0f32; ix.n()];
    let reps: usize = a.get(3).map_or(1, |s| s.parse().unwrap());
    for _ in 0..reps {
        for j in 0..ts[1] {
            for qi in (0..100).chain(1000..1100) {
                v[..d].copy_from_slice(&q[qi * d..(qi + 1) * d]);
                eprintln!("{j} {qi}");
                let n = pool.install(|| {
                    let pr = prep2(&ix, &v);
                    threshold2(&ix, &pr, t[qi * ts[1] + j], &Opts2 { vis: None, verify: false, want_iv: false, plan }).rows.len()
                });
                std::hint::black_box(n);
            }
        }
    }
    eprintln!("all done");
}
