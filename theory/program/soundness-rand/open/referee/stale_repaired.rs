// rand tables, rand_encode, rand_value, rand_choose copied verbatim from mod.rs with CODE-REPAIR.md's diff applied (sed -n 372,445p / 372,447p), plus a driver
pub const LAMS: [f64; 6] = [2.0, 2.3, 2.6, 3.0, 3.5, 4.2];

/// The randomised code's tables: `VALUE[depth][code]` is the decoded value of a code's first `depth` bits, and
/// `CODE[depth][cell]` the code of the greedy expansion that ends in `cell` (cells numbered from -1 upwards, each
/// 2^(1 - depth) wide; the expansion's first step is the cell index's top bit and the code's bit 0).
static RAND_TABLES: std::sync::LazyLock<([[f64; 256]; 9], [[u8; 256]; 9])> = std::sync::LazyLock::new(|| {
    let mut value = [[0f64; 256]; 9];
    let mut code = [[0u8; 256]; 9];
    for d in 0..9 {
        for p in 0..256usize {
            value[d][p] = (0..d).map(|b| if p >> b & 1 == 1 { 0.5f64.powi(b as i32 + 1) } else { -0.5f64.powi(b as i32 + 1) }).sum();
        }
        for cell in 0..1usize << d {
            code[d][cell] = if d == 0 { 0 } else { (cell as u8).reverse_bits() >> (8 - d) };
        }
    }
    (value, code)
});

/// Greedy nested binary expansion of v (already divided by lambda rms) to `depth` bits; bit d set: t_d = +1. The
/// expansion's decisions compare v with dyadic points exactly, so it is the cell of v on the grid of step 2^(1 - depth).
#[inline]
pub fn rand_encode(v: f64, depth: usize) -> u8 {
    if depth == 0 {
        return 0;
    }
    let half = (1u32 << (depth - 1)) as f64;
    let cell = ((v * half).floor() + half).clamp(0.0, 2.0 * half - 1.0) as usize;
    RAND_TABLES.1[depth][cell]
}
#[inline]
pub fn rand_value(p: u8, depth: usize) -> f64 {
    RAND_TABLES.0[depth][p as usize & ((1usize << depth) - 1)]
}

/// The most rises a block can have: one per randomised level.
pub const MAX_RISES: usize = 16;

/// Encode a block: positions to their final depth `maxd`, with the encoder scale (in units of the rms) chosen per block
/// from LAMS to minimise the sum over the block's rises of log tan^2 (any scale is sound: kappa is stored). Writes the
/// chosen code to `out` and, per rise, the decoded estimate's dot product with y and squared norm to `dc`.
pub fn rand_choose(y: &[f64], maxd: &[usize], rises: &[&[u8]], out: &mut [u8], tmp: &mut [u8], dc: &mut [(f64, f64)]) {
    let m = y.len();
    let nr = rises.len();
    assert!(nr <= MAX_RISES, "a block rises at {nr} levels; at most {MAX_RISES} are supported");
    let yn2: f64 = y.iter().map(|v| v * v).sum();
    let rms = (yn2 / m as f64).sqrt().max(1e-300);
    let mut best = f64::INFINITY;
    let value = &RAND_TABLES.0;
    for (li, &lam) in LAMS.iter().enumerate() {
        for p in 0..m {
            tmp[p] = rand_encode(y[p] / (lam * rms), maxd[p]);
        }
        // every rise's sums in one pass over the positions, each summed in position order
        let mut dot = [0f64; MAX_RISES];
        let mut cn = [0f64; MAX_RISES];
        for p in 0..m {
            let (t, yp) = (tmp[p] as usize, y[p]);
            for k in 0..nr {
                let d = rises[k][p] as usize;
                let v = value[d][t & ((1 << d) - 1)];
                dot[k] += v * yp;
                cn[k] += v * v;
            }
        }
        let mut obj = 0.0;
        for k in 0..nr {
            obj += ((cn[k] * yn2 - dot[k] * dot[k]).max(1e-300) / (dot[k] * dot[k]).max(1e-300)).ln();
        }
        // the first scale is always taken: when the objective is +inf or NaN for every scale the row must still get
        // its own code and sums, not the previous row's
        if li == 0 || obj < best {
            best = obj;
            out[..m].copy_from_slice(&tmp[..m]);
            for k in 0..nr {
                dc[k] = (dot[k], cn[k]);
            }
        }
    }
}
fn main() {
    let m = 32;
    let d1: Vec<u8> = (0..m).map(|p| if p < 16 { 1 } else { 0 }).collect();
    let d2: Vec<u8> = vec![2; m];
    let rises: Vec<&[u8]> = vec![&d1, &d2];
    let maxd = vec![2usize; m];
    let mut out = vec![0u8; m];
    let mut tmp = vec![0u8; m];
    let mut dc = [(0f64, 0f64); MAX_RISES];
    // row A: an ordinary row
    let a: Vec<f64> = (0..m).map(|p| ((p * 37 + 11) % 17) as f64 / 8.0 - 1.0).collect();
    rand_choose(&a, &maxd, &rises, &mut out, &mut tmp, &mut dc);
    println!("row A: code {:?}", out);
    println!("row A: dc {:?} {:?}", dc[0], dc[1]);
    // row B: the 16 positions of the part-block rise are 0, the rest are large (norm 4e4 > 6708)
    let b: Vec<f64> = (0..m).map(|p| if p < 16 { 0.0 } else { 1e4 * (if p % 3 == 0 { -1.0 } else { 1.0 }) * (1.0 + p as f64 / 64.0) }).collect();
    rand_choose(&b, &maxd, &rises, &mut out, &mut tmp, &mut dc);
    println!("row B: code {:?}", out);
    println!("row B: dc {:?} {:?}", dc[0], dc[1]);
    let own: f64 = (0..m).map(|p| rand_value(out[p], 2) * b[p]).sum();
    println!("row B: <decoded stored code at depth 2, y_B> = {own:e}, |y_B|^2 = {:e}", b.iter().map(|v| v * v).sum::<f64>());
    println!("NaN.max(1e-300) = {:e}; (inf - inf).max(1e-300) = {:e}; NaN.clamp(1e-9, 1.0) = {}", f64::NAN.max(1e-300), (f64::INFINITY - f64::INFINITY).max(1e-300), f64::NAN.clamp(1e-9, 1.0));
    // |y|^2 overflows: is the objective NaN (as open/CLAIMS.md O3.4 says) or not?
    let c: Vec<f64> = (0..m).map(|p| 1e160 * (1.0 + p as f64)).collect();
    let mut out2 = vec![77u8; m];
    rand_choose(&c, &maxd, &rises, &mut out2, &mut tmp, &mut dc);
    println!("row C (|y|^2 = inf): code changed from the sentinel 77: {}; dc {:?} {:?}", out2.iter().all(|&v| v != 77), dc[0], dc[1]);
}
