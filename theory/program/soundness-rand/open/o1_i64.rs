fn main() {
    let kappa: f64 = std::hint::black_box(0.0) * 0.0 / 1e-300f64.max(1e-300);
    let yd32: f32 = std::hint::black_box(0.5);
    let base = (((kappa / yd32 as f64).log2() - (0.25f64).log2()) * 256.0).round() as i64;
    println!("base = {base}");
    for cand in [base, base - 1, base + 1] { println!("{cand}"); }
}
