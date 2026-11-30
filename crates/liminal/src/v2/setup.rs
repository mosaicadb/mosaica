//! Per-query setup kernels: the exact int8 basis products of several groups, and a microbenchmark of their variants.
use crate::simd::*;

#[inline(always)]
unsafe fn hsum_epi32(v: __m256i) -> i32 {
    let x = _mm_add_epi32(_mm256_castsi256_si128(v), _mm256_extracti128_si256::<1>(v));
    let x = _mm_add_epi32(x, _mm_shuffle_epi32::<0x4e>(x));
    let x = _mm_add_epi32(x, _mm_shuffle_epi32::<0xb1>(x));
    _mm_cvtsi128_si32(x)
}

/// The prefetch offset of `qv_exact_t` and `qv_exact_vt`, how far ahead of the block of four rows they sum they read
/// the basis: whole blocks of four rows, at least `PF_AHEAD` bytes. A block is 4n bytes, so this is 4 blocks at
/// n = 384, 3 at 512, 2 at 768 and 1 from 1,536 on.
#[inline(always)]
fn pf_offset(n: usize) -> usize {
    PF_AHEAD.div_ceil(4 * n) * 4 * n
}

/// The eight i32 lane sums of a block's accumulators (four rows' high and low halves) as [h0 h1 h2 h3] and
/// [l0 l1 l2 l3]: one transpose-and-add tree. The sums wrap modulo 2^32 as any order of i32 additions does; the true
/// sums fit (`qv_exact_r`'s bound), so they are the same integers.
#[inline(always)]
pub unsafe fn sums4(ah: &[__m256i; 4], al: &[__m256i; 4]) -> (__m128i, __m128i) {
    let pair = |a: __m256i, b: __m256i| _mm256_add_epi32(_mm256_unpacklo_epi32(a, b), _mm256_unpackhi_epi32(a, b));
    let (t0, t1, t2, t3) = (pair(ah[0], ah[1]), pair(ah[2], ah[3]), pair(al[0], al[1]), pair(al[2], al[3]));
    let u0 = _mm256_add_epi32(_mm256_unpacklo_epi64(t0, t1), _mm256_unpackhi_epi64(t0, t1));
    let u1 = _mm256_add_epi32(_mm256_unpacklo_epi64(t2, t3), _mm256_unpackhi_epi64(t2, t3));
    (_mm_add_epi32(_mm256_castsi256_si128(u0), _mm256_extracti128_si256::<1>(u0)), _mm_add_epi32(_mm256_castsi256_si128(u1), _mm256_extracti128_si256::<1>(u1)))
}

/// Four outputs vsc (h 2^13 + l) 2^-24 from the rows' half sums: h 2^13 + l is exact in f64 (below 2^53), then the
/// same two products, in the same order, as `qv_exact_r`'s scalar ones.
#[inline(always)]
pub unsafe fn scale4(h: __m128i, l: __m128i, vsc: *const f64, out: *mut f64) {
    let s = _mm256_add_pd(_mm256_mul_pd(_mm256_cvtepi32_pd(h), _mm256_set1_pd(8192.0)), _mm256_cvtepi32_pd(l));
    _mm256_storeu_pd(out, _mm256_mul_pd(_mm256_mul_pd(_mm256_loadu_pd(vsc), s), _mm256_set1_pd(1.0 / 16777216.0)));
}

/// What `qv_exact_t` and `qv_exact_vt` do first: check the sizes (n a multiple of 32, and at most 2,048, past which
/// the i32 sums overflow; m rows, a multiple of 4) and request the basis's first `pf_offset` bytes; the basis's start
/// and end and that offset.
#[inline(always)]
fn qv_lead(v8t: &[i8], vsc: &[f64], n: usize, m: usize, qhi: &[i16], qlo: &[i16], out: &[f64]) -> (*const i8, *const i8, usize) {
    assert!(n % 32 == 0 && m % 4 == 0 && v8t.len() >= m * n && vsc.len() >= m && qhi.len() >= n && qlo.len() >= n && out.len() >= m);
    assert!(n <= 2048, "the exact basis product sums in i32 and overflows past n = 2048; this index has n = {n}");
    let (base, pfo) = (v8t.as_ptr(), pf_offset(n));
    prefetch_lines(base as *const u8, pfo.min(m * n));
    (base, base.wrapping_add(m * n), pfo)
}

/// V_q^T q exactly, as `qv_exact_r::<4, _>` gives it (the same integers and the same two f64 products per row): four
/// basis rows at a time sharing the query loads, one line of the block `pf_offset` bytes ahead prefetched per 16
/// columns (and the first ones before the loop), and each block's eight sums reduced in one tree and scaled four rows
/// at a time (`sums4`, `scale4`).
#[target_feature(enable = "avx2,fma")]
pub unsafe fn qv_exact_t(v8t: &[i8], vsc: &[f64], n: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    qv_exact_tm(v8t, vsc, n, n, qhi, qlo, out)
}

/// `qv_exact_t` over the first m rows of the basis (m a multiple of 4): the products with m basis vectors (the
/// centres' code's, `ccode`, has fewer than n).
#[target_feature(enable = "avx2,fma")]
pub unsafe fn qv_exact_tm(v8t: &[i8], vsc: &[f64], n: usize, m: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    let (base, end, pfo) = qv_lead(v8t, vsc, n, m, qhi, qlo, out);
    let mut c = 0;
    while c < m {
        let rows = base.add(c * n);
        let pf = rows.wrapping_add(pfo);
        let mut ah = [_mm256_setzero_si256(); 4];
        let mut al = [_mm256_setzero_si256(); 4];
        let mut i = 0;
        while i < n {
            // the block ahead is 4n bytes, n / 16 lines: one per step of 16 columns
            let p = pf.wrapping_add(4 * i);
            if p < end {
                _mm_prefetch::<_MM_HINT_T0>(p);
            }
            let h = _mm256_loadu_si256(qhi.as_ptr().add(i) as *const _);
            let l = _mm256_loadu_si256(qlo.as_ptr().add(i) as *const _);
            for r in 0..4 {
                let x = _mm256_cvtepi8_epi16(_mm_loadu_si128(rows.add(r * n + i) as *const _));
                ah[r] = _mm256_add_epi32(ah[r], _mm256_madd_epi16(x, h));
                al[r] = _mm256_add_epi32(al[r], _mm256_madd_epi16(x, l));
            }
            i += 16;
        }
        let (h, l) = sums4(&ah, &al);
        scale4(h, l, vsc.as_ptr().add(c), out.as_mut_ptr().add(c));
        c += 4;
    }
}

/// `qv_exact_t` in 512-bit registers with VNNI (as `qv_exact_v::<4, _>` gives it): four rows by 32 coordinates at a
/// time, two lines of the block ahead prefetched per step, each accumulator's halves added before the tree.
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vnni"))]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl,avx512vnni")]
pub unsafe fn qv_exact_vt(v8t: &[i8], vsc: &[f64], n: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    qv_exact_vtm(v8t, vsc, n, n, qhi, qlo, out)
}

/// `qv_exact_vt` over the first m rows of the basis (m a multiple of 4).
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vnni"))]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl,avx512vnni")]
pub unsafe fn qv_exact_vtm(v8t: &[i8], vsc: &[f64], n: usize, m: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    let (base, end, pfo) = qv_lead(v8t, vsc, n, m, qhi, qlo, out);
    let mut c = 0;
    while c < m {
        let rows = base.add(c * n);
        let pf = rows.wrapping_add(pfo);
        let mut ah = [_mm512_setzero_si512(); 4];
        let mut al = [_mm512_setzero_si512(); 4];
        let mut i = 0;
        while i < n {
            for k in 0..2 {
                let p = pf.wrapping_add(4 * i + 64 * k);
                if p < end {
                    _mm_prefetch::<_MM_HINT_T0>(p);
                }
            }
            let h = _mm512_loadu_si512(qhi.as_ptr().add(i) as *const _);
            let l = _mm512_loadu_si512(qlo.as_ptr().add(i) as *const _);
            for r in 0..4 {
                let x = _mm512_cvtepi8_epi16(_mm256_loadu_si256(rows.add(r * n + i) as *const _));
                ah[r] = _mm512_dpwssd_epi32(ah[r], x, h);
                al[r] = _mm512_dpwssd_epi32(al[r], x, l);
            }
            i += 32;
        }
        let half = |a: __m512i| _mm256_add_epi32(_mm512_castsi512_si256(a), _mm512_extracti64x4_epi64::<1>(a));
        let (h, l) = sums4(&ah.map(half), &al.map(half));
        scale4(h, l, vsc.as_ptr().add(c), out.as_mut_ptr().add(c));
        c += 4;
    }
}

/// V_q^T q exactly, as q::qv_exact (int8 basis rows times the query's 13-bit halves, i32 sums, one rounding to f64), R
/// basis rows at a time sharing the query loads; PFD 1 to 4: the block PFD blocks ahead is prefetched meanwhile, line by
/// line; larger: the bytes PFD ahead in each row's stream.
#[target_feature(enable = "avx2,fma")]
pub unsafe fn qv_exact_r<const R: usize, const PFD: usize>(v8t: &[i8], vsc: &[f64], n: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    assert!(n % 32 == 0 && n % R == 0 && v8t.len() >= n * n && vsc.len() >= n && qhi.len() >= n && qlo.len() >= n && out.len() >= n);
    assert!(n <= 2048, "the exact basis product sums in i32 and overflows past n = 2048; this index has n = {n}");
    let base = v8t.as_ptr();
    let end = base.add(n * n);
    let mut c = 0;
    while c < n {
        let mut ah = [_mm256_setzero_si256(); R];
        let mut al = [_mm256_setzero_si256(); R];
        let rows = base.add(c * n);
        let mut i = 0;
        while i < n {
            if PFD > 0 && i % 64 == 0 {
                // a later block, or the bytes PFD ahead in each row
                for r in 0..R {
                    let p = if PFD <= 4 { rows.wrapping_add((PFD * R + r) * n + i) } else { rows.wrapping_add(r * n + i + PFD) };
                    if p < end {
                        _mm_prefetch::<_MM_HINT_T0>(p as *const i8);
                    }
                }
            }
            let h = _mm256_loadu_si256(qhi.as_ptr().add(i) as *const _);
            let l = _mm256_loadu_si256(qlo.as_ptr().add(i) as *const _);
            for r in 0..R {
                let x = _mm256_cvtepi8_epi16(_mm_loadu_si128(rows.add(r * n + i) as *const _));
                ah[r] = _mm256_add_epi32(ah[r], _mm256_madd_epi16(x, h));
                al[r] = _mm256_add_epi32(al[r], _mm256_madd_epi16(x, l));
            }
            i += 16;
        }
        for r in 0..R {
            let h = hsum_epi32(ah[r]) as i64;
            let l = hsum_epi32(al[r]) as i64;
            *out.get_unchecked_mut(c + r) = vsc[c + r] * ((h * 8192 + l) as f64) * (1.0 / 16777216.0);
        }
        c += R;
    }
}

/// qv_exact_r in 512-bit registers with VNNI: R rows by 32 coordinates at a time, with the same prefetch schemes.
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vnni"))]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl,avx512vnni")]
pub unsafe fn qv_exact_v<const R: usize, const PFD: usize>(v8t: &[i8], vsc: &[f64], n: usize, qhi: &[i16], qlo: &[i16], out: &mut [f64]) {
    assert!(n % 32 == 0 && n % R == 0 && v8t.len() >= n * n && vsc.len() >= n && qhi.len() >= n && qlo.len() >= n && out.len() >= n);
    assert!(n <= 2048, "the exact basis product sums in i32 and overflows past n = 2048; this index has n = {n}");
    let base = v8t.as_ptr();
    let end = base.add(n * n);
    let mut c = 0;
    while c < n {
        let mut ah = [_mm512_setzero_si512(); R];
        let mut al = [_mm512_setzero_si512(); R];
        let rows = base.add(c * n);
        let mut i = 0;
        while i < n {
            if PFD > 0 && i % 64 == 0 {
                for r in 0..R {
                    let p = if PFD <= 4 { rows.wrapping_add((PFD * R + r) * n + i) } else { rows.wrapping_add(r * n + i + PFD) };
                    if p < end {
                        _mm_prefetch::<_MM_HINT_T0>(p as *const i8);
                    }
                }
            }
            let h = _mm512_loadu_si512(qhi.as_ptr().add(i) as *const _);
            let l = _mm512_loadu_si512(qlo.as_ptr().add(i) as *const _);
            for r in 0..R {
                let x = _mm512_cvtepi8_epi16(_mm256_loadu_si256(rows.add(r * n + i) as *const _));
                ah[r] = _mm512_dpwssd_epi32(ah[r], x, h);
                al[r] = _mm512_dpwssd_epi32(al[r], x, l);
            }
            i += 32;
        }
        for r in 0..R {
            let h = _mm512_reduce_add_epi32(ah[r]) as i64;
            let l = _mm512_reduce_add_epi32(al[r]) as i64;
            *out.get_unchecked_mut(c + r) = vsc[c + r] * ((h * 8192 + l) as f64) * (1.0 / 16777216.0);
        }
        c += R;
    }
}

/// Times the basis-product kernels on `g` random n x n int8 bases (cold: more bytes than the last-level cache).
pub fn qvbench(n: usize, g: usize, reps: usize) {
    use crate::util::Timer;
    let mut s = 0x9E3779B97F4A7C15u64;
    let mut rnd = || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        s
    };
    let bases: Vec<Vec<i8>> = (0..g).map(|_| (0..n * n).map(|_| (rnd() % 255) as i64 as i8).map(|x| x.max(-127)).collect()).collect();
    let vsc = vec![1.0f64; n];
    let qhi: Vec<i16> = (0..n).map(|_| ((rnd() % 4096) as i64 - 2048) as i16).collect();
    let qlo: Vec<i16> = (0..n).map(|_| (rnd() % 8192) as i16).collect();
    let mut out = vec![0f64; n];
    let mut refo = vec![vec![0f64; n]; g];
    // passes in the first second or so can run several times slower, whichever kernel makes them
    let warm = Timer::new();
    while warm.ms() < 2000.0 {
        for (gi, b) in bases.iter().enumerate() {
            unsafe { qv_exact_r::<4, 0>(b, &vsc, n, &qhi, &qlo, &mut refo[gi]) };
        }
    }
    // r: rows per step; a variant whose r does not divide n is skipped
    let run = |name: &str, r: usize, f: &dyn Fn(&[i8], &mut [f64])| {
        if n % r != 0 {
            println!("qvbench {name}: skipped (n % {r} != 0)");
            return;
        }
        let mut ts = Vec::new();
        let mut o = vec![0f64; n];
        for _ in 0..reps {
            let t = Timer::new();
            for b in &bases {
                f(b, &mut o);
                std::hint::black_box(&o);
            }
            ts.push(t.ms());
        }
        for (gi, b) in bases.iter().enumerate() {
            f(b, &mut o);
            assert_eq!(o, refo[gi], "{name} differs from qv_exact");
        }
        ts.sort_by(|a, b| a.partial_cmp(b).unwrap());
        println!("qvbench {name}: {:.3} ms for {g} groups ({:.1} MB)", ts[ts.len() / 2], (g * n * n) as f64 / 1e6);
    };
    let _ = &mut out;
    run("q::qv_exact", 4, &|b, o| unsafe { crate::v2::q::qv_exact(b, &vsc, n, &qhi, &qlo, o) });
    run("t (tree, 6 KB ahead)", 4, &|b, o| unsafe { qv_exact_t(b, &vsc, n, &qhi, &qlo, o) });
    run("r4 (the earlier kernel)", 4, &|b, o| unsafe { qv_exact_r::<4, 0>(b, &vsc, n, &qhi, &qlo, o) });
    run("r4 pf512", 4, &|b, o| unsafe { qv_exact_r::<4, 512>(b, &vsc, n, &qhi, &qlo, o) });
    run("r4 pf1024", 4, &|b, o| unsafe { qv_exact_r::<4, 1024>(b, &vsc, n, &qhi, &qlo, o) });
    run("r8", 8, &|b, o| unsafe { qv_exact_r::<8, 0>(b, &vsc, n, &qhi, &qlo, o) });
    run("r8 pf512", 8, &|b, o| unsafe { qv_exact_r::<8, 512>(b, &vsc, n, &qhi, &qlo, o) });
    run("r8 pf2048", 8, &|b, o| unsafe { qv_exact_r::<8, 2048>(b, &vsc, n, &qhi, &qlo, o) });
    run("r6 pf1024", 6, &|b, o| unsafe { qv_exact_r::<6, 1024>(b, &vsc, n, &qhi, &qlo, o) });
    run("r4 next", 4, &|b, o| unsafe { qv_exact_r::<4, 1>(b, &vsc, n, &qhi, &qlo, o) });
    run("r4 next2", 4, &|b, o| unsafe { qv_exact_r::<4, 2>(b, &vsc, n, &qhi, &qlo, o) });
    run("r4 next3", 4, &|b, o| unsafe { qv_exact_r::<4, 3>(b, &vsc, n, &qhi, &qlo, o) });
    run("r8 next", 8, &|b, o| unsafe { qv_exact_r::<8, 1>(b, &vsc, n, &qhi, &qlo, o) });
    run("r2", 2, &|b, o| unsafe { qv_exact_r::<2, 0>(b, &vsc, n, &qhi, &qlo, o) });
    #[cfg(all(target_feature = "avx512f", target_feature = "avx512vnni"))]
    {
        run("v4", 4, &|b, o| unsafe { qv_exact_v::<4, 0>(b, &vsc, n, &qhi, &qlo, o) });
        run("v4 next", 4, &|b, o| unsafe { qv_exact_v::<4, 1>(b, &vsc, n, &qhi, &qlo, o) });
        run("v4 next2", 4, &|b, o| unsafe { qv_exact_v::<4, 2>(b, &vsc, n, &qhi, &qlo, o) });
        run("v8 next", 8, &|b, o| unsafe { qv_exact_v::<8, 1>(b, &vsc, n, &qhi, &qlo, o) });
        run("v2 next4", 2, &|b, o| unsafe { qv_exact_v::<2, 4>(b, &vsc, n, &qhi, &qlo, o) });
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use rand::{Rng, SeedableRng};

    /// The basis product's kernel (`q::qv_exact`: `qv_exact_t`, or `qv_exact_vt` with AVX-512 VNNI) gives the earlier
    /// kernels' values bit for bit (`qv_exact_r::<4, 1>`, and `qv_exact_v::<4, 1>` with VNNI), at every n the
    /// indexes take a multiple of 32 up to 2,048 (spot sizes), on random bases and halves and at the extremes the
    /// i32 sums are sized for (|v| = 127 or 128 everywhere, the high half at its largest, -4096 and 4095, the low
    /// half at 8191), where the lanes' partial sums wrap and the rows' totals do not.
    #[test]
    fn the_basis_kernel_gives_the_earlier_kernels_values() {
        let mut rng = rand_chacha::ChaCha8Rng::seed_from_u64(11);
        for n in [32usize, 64, 96, 128, 160, 384, 512, 768, 1024, 2048] {
            let vsc: Vec<f64> = (0..n).map(|_| rng.gen_range(1e-4..1e-1)).collect();
            let mut cases: Vec<(Vec<i8>, Vec<i16>, Vec<i16>)> = Vec::new();
            for _ in 0..3 {
                let v: Vec<i8> = (0..n * n).map(|_| rng.gen_range(-127i16..=127) as i8).collect();
                let h: Vec<i16> = (0..n).map(|_| rng.gen_range(-4096i16..=4095)).collect();
                let l: Vec<i16> = (0..n).map(|_| rng.gen_range(0i16..=8191)).collect();
                cases.push((v, h, l));
            }
            cases.push((vec![127; n * n], vec![4095; n], vec![8191; n]));
            cases.push((vec![-128; n * n], vec![4095; n], vec![8191; n]));
            cases.push((vec![127; n * n], vec![-4096; n], vec![0; n]));
            cases.push(((0..n * n).map(|i| if i % 3 == 0 { -127 } else { 127 }).collect(), (0..n).map(|i| if i % 2 == 0 { -4096 } else { 4095 }).collect(), vec![8191; n]));
            for (ci, (v, h, l)) in cases.iter().enumerate() {
                let (mut a, mut b) = (vec![0f64; n], vec![0f64; n]);
                unsafe {
                    qv_exact_r::<4, 1>(v, &vsc, n, h, l, &mut a);
                    crate::v2::q::qv_exact(v, &vsc, n, h, l, &mut b);
                }
                assert!(a.iter().zip(&b).all(|(x, y)| x.to_bits() == y.to_bits()), "n {n}, case {ci}: q::qv_exact differs from qv_exact_r");
                unsafe { qv_exact_t(v, &vsc, n, h, l, &mut b) };
                assert!(a.iter().zip(&b).all(|(x, y)| x.to_bits() == y.to_bits()), "n {n}, case {ci}: qv_exact_t differs from qv_exact_r");
                #[cfg(all(target_feature = "avx512f", target_feature = "avx512vnni"))]
                {
                    let mut c = vec![0f64; n];
                    unsafe {
                        qv_exact_v::<4, 1>(v, &vsc, n, h, l, &mut c);
                        qv_exact_vt(v, &vsc, n, h, l, &mut b);
                    }
                    assert!(a.iter().zip(&c).all(|(x, y)| x.to_bits() == y.to_bits()), "n {n}, case {ci}: qv_exact_v differs from qv_exact_r");
                    assert!(a.iter().zip(&b).all(|(x, y)| x.to_bits() == y.to_bits()), "n {n}, case {ci}: qv_exact_vt differs from qv_exact_r");
                }
            }
        }
    }
}
