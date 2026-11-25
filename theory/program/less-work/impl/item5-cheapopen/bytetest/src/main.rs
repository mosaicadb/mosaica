//! Item 5, step 1 (the level-0 byte test): what one stored constant per row beside the level-0 codes costs the
//! level-0 scan of an opened cluster on the integer path.
//!
//! The cluster is LAION-shaped: level 0 is 32 four-bit units (16 B a row, one part of 8 groups), one scalar nibble row
//! (the norm codes), a 16-bit key per row, blocks of 32 rows, every row of the cluster a candidate (dense, held in
//! place: `run_cluster`'s aligned path, which is what an opened cluster of 1,000 or 2,000 rows takes when all its rows
//! enter level 0). Codes and tables are synthetic (the kernel is data-oblivious: shuffles and adds); the thresholds
//! are set from the codes' own sums so that level 0 decides about 86% of rows out, as on LAION text (Table 1B).
//!
//! Arms (each one pass over the same cluster sequence; arms interleaved, order rotated each pass):
//!   lib     the library's `int_level` / `int_thresholds_sel` / `int_decide`, in `run_cluster`'s level-0 loop
//!   copy    the same loop with this file's copy of `int_level` (control for the copy)
//!   i32/s32 the copy also loads one f32 per row and applies it (Theta += round(B alpha / sigma)), the f32s stored
//!           interleaved after each block's codes (block stride 640 B) or in a separate contiguous array
//!   i16/s16 the same with f16 constants (block stride 576 B, or a separate array)
//!   t0      the library loop with this file's copy of `int_thresholds_sel` (control)
//!   t32/t16 the referee's integer-path form (§7 step 7): the constant enters the per-row thresholds,
//!           a := alr (m.r - s B) in f64, from a separate f32 (f16) array; the block loop is the library's
//!   st16/st20 a plain stream of the block bytes (16 B or 20 B a row), with the same prefetches: the bandwidth floor
//! All constants are tiny nonzero values that round to a zero correction, so every arm decides every row as `lib`
//! does (checked), and only the extra bytes and operations differ.
use liminal::simd::*;
use liminal::v2::kern::{self, ip, rtab, LevelLut, PartLut, RTab, IBLK, ISTRIDE};
use std::time::Instant;

const UNITS: usize = 32; // LAION level 0: 16 B a row
const GROUPS: usize = UNITS / 4;
const CB: usize = UNITS * 16; // code bytes a block
const BLK: usize = 32;
const PF: usize = 8; // q.rs PF: blocks of prefetch ahead

struct ABuf {
    v: Vec<u8>,
    o: usize,
}
impl ABuf {
    fn new(n: usize) -> ABuf {
        let v = vec![0u8; n + 64 + 4096];
        let o = (64 - (v.as_ptr() as usize % 64)) % 64;
        ABuf { v, o }
    }
    fn p(&self, at: usize) -> *const u8 {
        unsafe { self.v.as_ptr().add(self.o + at) }
    }
    fn m(&mut self) -> &mut [u8] {
        let o = self.o;
        &mut self.v[o..]
    }
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
}

struct Data {
    rows: usize,
    nb: usize,
    k: usize,
    base: ABuf, // k nb 512: today's layout
    i32b: ABuf, // k nb 640: codes then 32 f32
    i16b: ABuf, // k nb 576: codes then 32 f16
    s32: ABuf,  // k nb 128: separate f32
    s16: ABuf,  // k nb 64: separate f16
    scal: ABuf, // k nb 16: norm-code nibbles
    keys: Vec<i16>,
    cands: Vec<u32>,
    lut: LevelLut,
    rt: RTab,
    cin: f64,
    cout: f64,
    alr: f64,
    mag: f64,
    kf: f32, // alpha / sigma
    mn32: f32,
    lamsum: f32,
}

const B32: f32 = 1e-9; // rounds to a zero correction
const B16: u16 = 1; // f16 5.96e-8

fn theta(codes: &[u8], lut: &LevelLut, i: usize) -> i64 {
    let mut s = 0i64;
    for u in 0..UNITS {
        let byte = codes[u * 16 + (i & 15)];
        let nib = if i < 16 { byte & 15 } else { byte >> 4 } as usize;
        let gl = (u / 4) * 64 + (u % 4) * 16 + nib;
        s += 256 * lut.hi[gl] as i64 + lut.lo[gl] as i64;
    }
    s
}

impl Data {
    fn new(rows: usize, base_mb: usize, seed: u64) -> Data {
        let nb = (rows + BLK - 1) / BLK;
        let k = (base_mb << 20) / (nb * CB);
        let nbt = k * nb;
        let mut r = Rng(seed | 1);
        let mut base = ABuf::new(nbt * CB);
        for x in base.m()[..nbt * CB].chunks_mut(8) {
            x.copy_from_slice(&r.next().to_le_bytes()[..x.len()]);
        }
        let mut i32b = ABuf::new(nbt * (CB + 128));
        let mut i16b = ABuf::new(nbt * (CB + 64));
        let mut s32 = ABuf::new(nbt * 128);
        let mut s16 = ABuf::new(nbt * 64);
        {
            let (bm, a, b2) = (&base.v[base.o..], i32b.m(), i16b.m());
            for bl in 0..nbt {
                a[bl * (CB + 128)..bl * (CB + 128) + CB].copy_from_slice(&bm[bl * CB..(bl + 1) * CB]);
                b2[bl * (CB + 64)..bl * (CB + 64) + CB].copy_from_slice(&bm[bl * CB..(bl + 1) * CB]);
                for i in 0..32 {
                    let p = bl * (CB + 128) + CB + 4 * i;
                    a[p..p + 4].copy_from_slice(&B32.to_le_bytes());
                    let p = bl * (CB + 64) + CB + 2 * i;
                    b2[p..p + 2].copy_from_slice(&B16.to_le_bytes());
                }
            }
        }
        for x in s32.m()[..nbt * 128].chunks_mut(4) {
            x.copy_from_slice(&B32.to_le_bytes());
        }
        for x in s16.m()[..nbt * 64].chunks_mut(2) {
            x.copy_from_slice(&B16.to_le_bytes());
        }
        let mut scal = ABuf::new(nbt * 16);
        for x in scal.m()[..nbt * 16].iter_mut() {
            *x = ((r.next() % 15) | (r.next() % 15) << 4) as u8;
        }
        let keys: Vec<i16> = (0..nbt * 32 + 64).map(|_| (r.next() % 6001) as i16 - 3000).collect();
        // the level's tables: high bytes up to 254 (32 units x 254 = IHMAX), low bytes any
        let mut lut = LevelLut { parts: vec![PartLut { j: None, g0: 0, groups: GROUPS, off: 0.0, scale: 1.0, err: 0.0 }], hi: vec![0; UNITS * 16], lo: vec![0; UNITS * 16], qsum: 0.0, ext: Vec::new() };
        for x in lut.hi.iter_mut() {
            *x = (r.next() % 255) as u8;
        }
        for x in lut.lo.iter_mut() {
            *x = (r.next() % 256) as u8;
        }
        // thresholds from the sums of a sample of clusters: 86% out, about 0.3% of rows pass the in test at Tout
        let mut th: Vec<i64> = Vec::new();
        let bm = &base.v[base.o..];
        for bl in (0..nbt).step_by((nbt / 4000).max(1)) {
            for i in 0..32 {
                th.push(theta(&bm[bl * CB..(bl + 1) * CB], &lut, i));
            }
        }
        th.sort();
        let q = |f: f64| th[((th.len() as f64 * f) as usize).min(th.len() - 1)] as f64;
        let rout = 1000.0;
        let tout = q(0.86) + rout;
        let rin = q(0.997) - tout;
        let sd = (q(0.8413) - q(0.1587)) / 2.0;
        let rt = rtab(&[Some(rin); 16], &[Some(rout); 16]);
        let cands: Vec<u32> = (0..rows as u32).collect();
        Data { rows, nb, k, base, i32b, i16b, s32, s16, scal, keys, cands, lut, rt, cin: tout + 4.0 * sd, cout: tout, alr: 0.37, mag: tout.abs(), kf: 0.37, mn32: 0.05, lamsum: 1.0 }
    }
}

struct Sv {
    idx: Vec<u32>,
    s: Vec<f32>,
    mr: Vec<f32>,
    ist: Vec<i16>,
}

#[derive(Default, Clone, Copy)]
struct St {
    enter: u64,
    out: u64,
    inn: u64,
    kept: u64,
    lazy: u64,
    x: u64,
}

// ---------------- copies of the library's kernels, with the constant ----------------

/// The correction words (high word, low byte) of the 32 rows' constants at `cst`: round(B kf) split as Theta is.
#[cfg(target_feature = "avx512f")]
#[inline(always)]
unsafe fn corr(f16: bool, cst: *const u8, kf: __m512) -> (__m512i, __m512i) {
    let (f0, f1) = if f16 {
        let v = _mm512_loadu_si512(cst as *const _);
        (_mm512_cvtph_ps(_mm512_castsi512_si256(v)), _mm512_cvtph_ps(_mm512_extracti64x4_epi64::<1>(v)))
    } else {
        (_mm512_loadu_ps(cst as *const f32), _mm512_loadu_ps((cst as *const f32).add(16)))
    };
    let c0 = _mm512_cvtps_epi32(_mm512_mul_ps(f0, kf));
    let c1 = _mm512_cvtps_epi32(_mm512_mul_ps(f1, kf));
    let w = |a: __m512i, b: __m512i| _mm512_inserti64x4::<1>(_mm512_castsi256_si512(_mm512_cvtepi32_epi16(a)), _mm512_cvtepi32_epi16(b));
    let m = _mm512_set1_epi32(255);
    (w(_mm512_srai_epi32::<8>(c0), _mm512_srai_epi32::<8>(c1)), w(_mm512_and_si512(c0, m), _mm512_and_si512(c1, m)))
}

#[cfg(target_feature = "avx512f")]
#[inline(always)]
unsafe fn order32(a: &[__m512i; 4]) -> __m512i {
    let e0 = _mm512_sub_epi16(a[0], _mm512_slli_epi16::<8>(a[1]));
    let e1 = _mm512_sub_epi16(a[2], _mm512_slli_epi16::<8>(a[3]));
    let t1 = _mm512_add_epi16(_mm512_shuffle_i64x2::<0x44>(e0, e1), _mm512_shuffle_i64x2::<0xee>(e0, e1));
    let t2 = _mm512_add_epi16(_mm512_shuffle_i64x2::<0x44>(a[1], a[3]), _mm512_shuffle_i64x2::<0xee>(a[1], a[3]));
    let u = _mm512_add_epi16(_mm512_shuffle_i64x2::<0x88>(t1, t2), _mm512_shuffle_i64x2::<0xdd>(t1, t2));
    let (e, o) = (_mm512_shuffle_i64x2::<0x50>(u, u), _mm512_shuffle_i64x2::<0xfa>(u, u));
    _mm512_mask_blend_epi64(0xcc, _mm512_unpacklo_epi16(e, o), _mm512_unpackhi_epi16(e, o))
}

#[cfg(target_feature = "avx512f")]
#[inline(always)]
unsafe fn decide_block(hv: __m512i, lv: __m512i, sp: *const u8, rt: &RTab, ist: *const i16, tin: bool) -> (u32, u32) {
    let r = _mm_loadu_si128(sp as *const _);
    let m = _mm_set1_epi8(0x0f);
    let idx = _mm512_cvtepu8_epi16(_mm256_set_m128i(_mm_and_si128(_mm_srli_epi16::<4>(r), m), _mm_and_si128(r, m)));
    let lk = |t: &[i16; 32]| _mm512_permutexvar_epi16(idx, _mm512_loadu_si512(t.as_ptr() as *const _));
    let ldt = |f: usize| _mm512_loadu_si512(ist.add(ISTRIDE * f) as *const _);
    let ti = if tin { 2 } else { 4 };
    kern::cmp2w(hv, lv, [ldt(ti), ldt(ti + 1), ldt(4), ldt(5)], (lk(&rt.w[0]), lk(&rt.w[1])), (lk(&rt.w[2]), lk(&rt.w[3])))
}

/// `kern::int_level` (AVX-512), and with KM > 0 the constants of the block's 32 rows added to its sums.
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl")]
unsafe fn int_level_v<const KM: u8>(codes: *const u8, cst: *const u8, kf: f32, lut: &LevelLut, sp: *const u8, rt: &RTab, ist: *mut i16, decide: bool, tin: bool) -> (u32, u32) {
    let m0f = _mm512_set1_epi8(0x0f);
    let z = _mm512_setzero_si512();
    let mut acc = [[z; 4]; 2];
    for pl in &lut.parts {
        let (c, th, tl) = (codes.add(pl.g0 * 64), lut.hi.as_ptr().add(pl.g0 * 64), lut.lo.as_ptr().add(pl.g0 * 64));
        for g in 0..pl.groups {
            let cv = _mm512_loadu_si512(c.add(g * 64) as *const _);
            let lo = _mm512_and_si512(cv, m0f);
            let hi = _mm512_and_si512(_mm512_srli_epi16::<4>(cv), m0f);
            for (k, t) in [th, tl].into_iter().enumerate() {
                let t = _mm512_loadu_si512(t.add(g * 64) as *const _);
                let (r0, r1) = (_mm512_shuffle_epi8(t, lo), _mm512_shuffle_epi8(t, hi));
                let a = &mut acc[k];
                a[0] = _mm512_add_epi16(a[0], r0);
                a[1] = _mm512_add_epi16(a[1], _mm512_srli_epi16::<8>(r0));
                a[2] = _mm512_add_epi16(a[2], r1);
                a[3] = _mm512_add_epi16(a[3], _mm512_srli_epi16::<8>(r1));
            }
        }
    }
    let mut hv = _mm512_add_epi16(_mm512_loadu_si512(ist as *const _), order32(&acc[0]));
    let mut lv = _mm512_add_epi16(_mm512_loadu_si512(ist.add(ISTRIDE) as *const _), order32(&acc[1]));
    if KM != 0 {
        let (h, l) = corr(KM >= 3, cst, _mm512_set1_ps(kf));
        hv = _mm512_add_epi16(hv, h);
        lv = _mm512_add_epi16(lv, l);
    }
    _mm512_storeu_si512(ist as *mut _, hv);
    _mm512_storeu_si512(ist.add(ISTRIDE) as *mut _, lv);
    if !decide {
        return (0, 0);
    }
    decide_block(hv, lv, sp, rt, ist, tin)
}

/// `kern::int_thresholds_sel` (AVX-512); with BM > 0 the row's constant B (f32, or f16 when BM = 2) enters as
/// a = alr (mr - s B) in f64, the referee's §7 step 7.
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl,f16c")]
unsafe fn thr_v<const BM: u8, const IN: bool, const OUT: bool>(s: &[f32], mr: &[f32], b: *const u8, n: usize, cin: f64, cout: f64, alr: f64, mag: f64, sigma: f64, ist: &mut [i16]) {
    use kern::{TMAX, TMIN};
    let eps = 2f64.powi(-46);
    let (vcin, vcout, valr, vmag) = (_mm512_set1_pd(cin), _mm512_set1_pd(cout), _mm512_set1_pd(alr), _mm512_set1_pd(mag));
    let (vinv, veps, vse) = (_mm512_set1_pd(1.0 / sigma), _mm512_set1_pd(eps), _mm512_set1_pd(eps / sigma));
    let (lo, hi) = (_mm512_set1_pd(TMIN as f64), _mm512_set1_pd(TMAX as f64));
    let put = |v: __m512d, k: usize, f: usize, ist: &mut [i16]| {
        let v = _mm512_cvtpd_epi32(_mm512_min_pd(_mm512_max_pd(v, lo), hi));
        _mm_storeu_si128(ist.as_mut_ptr().add(ip(k, f)) as *mut _, _mm256_cvtepi32_epi16(_mm256_srai_epi32::<8>(v)));
        _mm_storeu_si128(ist.as_mut_ptr().add(ip(k, f + 1)) as *mut _, _mm256_cvtepi32_epi16(_mm256_and_si256(v, _mm256_set1_epi32(255))));
    };
    for k in (0..n).step_by(8) {
        let sd = _mm512_cvtps_pd(_mm256_loadu_ps(s.as_ptr().add(k)));
        let r = _mm512_div_pd(_mm512_set1_pd(1.0), sd);
        let mrd = _mm512_cvtps_pd(_mm256_loadu_ps(mr.as_ptr().add(k)));
        let (a, ex) = if BM == 0 {
            (_mm512_mul_pd(valr, mrd), _mm512_setzero_pd())
        } else {
            let bb = if BM == 1 { _mm512_cvtps_pd(_mm256_loadu_ps((b as *const f32).add(k))) } else { _mm512_cvtps_pd(_mm256_cvtph_ps(_mm_loadu_si128((b as *const u16).add(k) as *const _))) };
            let sb = _mm512_mul_pd(sd, bb);
            (_mm512_mul_pd(valr, _mm512_sub_pd(mrd, sb)), _mm512_abs_pd(_mm512_mul_pd(valr, sb)))
        };
        let slack = _mm512_mul_pd(_mm512_mul_pd(_mm512_add_pd(_mm512_add_pd(vmag, _mm512_abs_pd(a)), ex), r), vse);
        let yi = _mm512_mul_pd(_mm512_mul_pd(_mm512_sub_pd(vcin, a), r), vinv);
        let yo = _mm512_mul_pd(_mm512_mul_pd(_mm512_sub_pd(vcout, a), r), vinv);
        let ti = _mm512_roundscale_pd::<{ _MM_FROUND_TO_POS_INF | _MM_FROUND_NO_EXC }>(_mm512_add_pd(_mm512_add_pd(yi, slack), _mm512_mul_pd(_mm512_abs_pd(yi), veps)));
        let to = _mm512_roundscale_pd::<{ _MM_FROUND_TO_NEG_INF | _MM_FROUND_NO_EXC }>(_mm512_sub_pd(_mm512_sub_pd(yo, slack), _mm512_mul_pd(_mm512_abs_pd(yo), veps)));
        if IN {
            put(ti, k, 2, ist);
        }
        if OUT {
            put(to, k, 4, ist);
        }
    }
}

#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw")]
unsafe fn stream_block(p: *const u8, bytes: usize) -> u64 {
    let mut a = _mm512_setzero_si512();
    let mut o = 0;
    while o < bytes {
        a = _mm512_xor_si512(a, _mm512_loadu_si512(p.add(o) as *const _));
        o += 64;
    }
    _mm512_reduce_add_epi64(a) as u64
}

// ---- AVX2 ----

#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
unsafe fn corr(f16: bool, cst: *const u8, kf: __m256) -> [(__m256i, __m256i); 2] {
    let f = |i: usize| {
        if f16 {
            _mm256_cvtph_ps(_mm_loadu_si128((cst as *const u16).add(8 * i) as *const _))
        } else {
            _mm256_loadu_ps((cst as *const f32).add(8 * i))
        }
    };
    let c: [__m256i; 4] = core::array::from_fn(|i| _mm256_cvtps_epi32(_mm256_mul_ps(f(i), kf)));
    let m = _mm256_set1_epi32(255);
    let pk = |a: __m256i, b: __m256i| _mm256_permute4x64_epi64::<0xd8>(_mm256_packs_epi32(a, b));
    let hl = |a: __m256i, b: __m256i| (pk(_mm256_srai_epi32::<8>(a), _mm256_srai_epi32::<8>(b)), pk(_mm256_and_si256(a, m), _mm256_and_si256(b, m)));
    [hl(c[0], c[1]), hl(c[2], c[3])]
}

#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
unsafe fn look16(tlo: __m256i, thi: __m256i, idx: __m256i) -> (__m256i, __m256i) {
    let a = _mm256_shuffle_epi8(tlo, idx);
    let b = _mm256_shuffle_epi8(thi, idx);
    let u0 = _mm256_unpacklo_epi8(a, b);
    let u1 = _mm256_unpackhi_epi8(a, b);
    (_mm256_permute2x128_si256::<0x20>(u0, u1), _mm256_permute2x128_si256::<0x31>(u0, u1))
}

#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
unsafe fn ld32(p: &[u8; 32]) -> __m256i {
    _mm256_loadu_si256(p.as_ptr() as *const _)
}

#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
unsafe fn mask32(a: __m256i, b: __m256i) -> u32 {
    _mm256_movemask_epi8(_mm256_permute4x64_epi64::<0xd8>(_mm256_packs_epi16(a, b))) as u32
}

#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
unsafe fn decide_block(hv: [__m256i; 2], lv: [__m256i; 2], sp: *const u8, rt: &RTab, ist: *const i16, tin: bool) -> (u32, u32) {
    let r = _mm_loadu_si128(sp as *const _);
    let m = _mm_set1_epi8(0x0f);
    let idx = _mm256_set_m128i(_mm_and_si128(_mm_srli_epi16::<4>(r), m), _mm_and_si128(r, m));
    let z = _mm256_setzero_si256();
    let rih = look16(ld32(&rt.inh[0]), ld32(&rt.inh[1]), idx);
    let ril = look16(ld32(&rt.inl), z, idx);
    let roh = look16(ld32(&rt.outh[0]), ld32(&rt.outh[1]), idx);
    let rol = look16(ld32(&rt.outl), z, idx);
    let ti = if tin { 2 } else { 4 };
    let ldt = |f: usize, h: usize| _mm256_loadu_si256(ist.add(ISTRIDE * f + 16 * h) as *const _);
    let (i0, o0) = kern::cmp2w(hv[0], lv[0], [ldt(ti, 0), ldt(ti + 1, 0), ldt(4, 0), ldt(5, 0)], (rih.0, ril.0), (roh.0, rol.0));
    let (i1, o1) = kern::cmp2w(hv[1], lv[1], [ldt(ti, 1), ldt(ti + 1, 1), ldt(4, 1), ldt(5, 1)], (rih.1, ril.1), (roh.1, rol.1));
    (mask32(i0, i1), mask32(o0, o1))
}

/// `kern::int_level` (AVX2), and with KM > 0 the constants of the block's 32 rows added to its sums.
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma,f16c")]
unsafe fn int_level_v<const KM: u8>(codes: *const u8, cst: *const u8, kf: f32, lut: &LevelLut, sp: *const u8, rt: &RTab, ist: *mut i16, decide: bool, tin: bool) -> (u32, u32) {
    let (hs, ls) = (ist, ist.add(ISTRIDE));
    let mut acc = [[_mm256_setzero_si256(); 2]; 2];
    for pl in &lut.parts {
        let [(h0, h1), (l0, l1)] = kern::sums16::<2>(codes.add(pl.g0 * 64), [lut.hi.as_ptr().add(pl.g0 * 64), lut.lo.as_ptr().add(pl.g0 * 64)], pl.groups);
        acc[0][0] = _mm256_add_epi16(acc[0][0], h0);
        acc[0][1] = _mm256_add_epi16(acc[0][1], h1);
        acc[1][0] = _mm256_add_epi16(acc[1][0], l0);
        acc[1][1] = _mm256_add_epi16(acc[1][1], l1);
    }
    let cr = if KM != 0 { Some(corr(KM >= 3, cst, _mm256_set1_ps(kf))) } else { None };
    let mut hv = [_mm256_setzero_si256(); 2];
    let mut lv = [_mm256_setzero_si256(); 2];
    for h in 0..2 {
        hv[h] = _mm256_add_epi16(_mm256_loadu_si256(hs.add(16 * h) as *const _), acc[0][h]);
        lv[h] = _mm256_add_epi16(_mm256_loadu_si256(ls.add(16 * h) as *const _), acc[1][h]);
        if let Some(c) = &cr {
            hv[h] = _mm256_add_epi16(hv[h], c[h].0);
            lv[h] = _mm256_add_epi16(lv[h], c[h].1);
        }
        _mm256_storeu_si256(hs.add(16 * h) as *mut _, hv[h]);
        _mm256_storeu_si256(ls.add(16 * h) as *mut _, lv[h]);
    }
    if !decide {
        return (0, 0);
    }
    decide_block(hv, lv, sp, rt, ist, tin)
}

/// `kern::int_thresholds_sel` (AVX2) with the constant as in the AVX-512 copy.
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma,f16c")]
unsafe fn thr_v<const BM: u8, const IN: bool, const OUT: bool>(s: &[f32], mr: &[f32], b: *const u8, n: usize, cin: f64, cout: f64, alr: f64, mag: f64, sigma: f64, ist: &mut [i16]) {
    use kern::{TMAX, TMIN};
    let eps = 2f64.powi(-46);
    let (vcin, vcout, valr, vmag) = (_mm256_set1_pd(cin), _mm256_set1_pd(cout), _mm256_set1_pd(alr), _mm256_set1_pd(mag));
    let (vinv, veps, vse) = (_mm256_set1_pd(1.0 / sigma), _mm256_set1_pd(eps), _mm256_set1_pd(eps / sigma));
    let (lo, hi) = (_mm256_set1_pd(TMIN as f64), _mm256_set1_pd(TMAX as f64));
    let sign = _mm256_set1_pd(-0.0);
    let abs = |x: __m256d| _mm256_andnot_pd(sign, x);
    let put = |v: __m256d, k: usize, f: usize, ist: &mut [i16]| {
        let v = _mm256_cvtpd_epi32(_mm256_min_pd(_mm256_max_pd(v, lo), hi));
        let h = _mm_packs_epi32(_mm_srai_epi32::<8>(v), v);
        let l = _mm_packs_epi32(_mm_and_si128(v, _mm_set1_epi32(255)), v);
        _mm_storel_epi64(ist.as_mut_ptr().add(ip(k, f)) as *mut _, h);
        _mm_storel_epi64(ist.as_mut_ptr().add(ip(k, f + 1)) as *mut _, l);
    };
    for k in (0..n).step_by(4) {
        let sd = _mm256_cvtps_pd(_mm_loadu_ps(s.as_ptr().add(k)));
        let r = _mm256_div_pd(_mm256_set1_pd(1.0), sd);
        let mrd = _mm256_cvtps_pd(_mm_loadu_ps(mr.as_ptr().add(k)));
        let (a, ex) = if BM == 0 {
            (_mm256_mul_pd(valr, mrd), _mm256_setzero_pd())
        } else {
            let bb = if BM == 1 { _mm256_cvtps_pd(_mm_loadu_ps((b as *const f32).add(k))) } else { _mm256_cvtps_pd(_mm_cvtph_ps(_mm_loadl_epi64((b as *const u16).add(k) as *const _))) };
            let sb = _mm256_mul_pd(sd, bb);
            (_mm256_mul_pd(valr, _mm256_sub_pd(mrd, sb)), abs(_mm256_mul_pd(valr, sb)))
        };
        let slack = _mm256_mul_pd(_mm256_mul_pd(_mm256_add_pd(_mm256_add_pd(vmag, abs(a)), ex), r), vse);
        let yi = _mm256_mul_pd(_mm256_mul_pd(_mm256_sub_pd(vcin, a), r), vinv);
        let yo = _mm256_mul_pd(_mm256_mul_pd(_mm256_sub_pd(vcout, a), r), vinv);
        let ti = _mm256_ceil_pd(_mm256_add_pd(_mm256_add_pd(yi, slack), _mm256_mul_pd(abs(yi), veps)));
        let to = _mm256_floor_pd(_mm256_sub_pd(_mm256_sub_pd(yo, slack), _mm256_mul_pd(abs(yo), veps)));
        if IN {
            put(ti, k, 2, ist);
        }
        if OUT {
            put(to, k, 4, ist);
        }
    }
}

#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2")]
unsafe fn stream_block(p: *const u8, bytes: usize) -> u64 {
    let mut a = _mm256_setzero_si256();
    let mut o = 0;
    while o < bytes {
        a = _mm256_xor_si256(a, _mm256_loadu_si256(p.add(o) as *const _));
        o += 32;
    }
    (_mm256_extract_epi64::<0>(a) ^ _mm256_extract_epi64::<3>(a)) as u64
}

// ---------------- the level-0 visit of one cluster ----------------

/// Kernel: 0 the library's, 10 the copy, 1 i32, 2 s32, 3 i16, 4 s16, 20 stream of 16 B, 21 stream of 20 B.
/// Thresholds: 0 the library's, 10 the copy, 1 f32 constants, 2 f16.
#[inline(never)]
unsafe fn level0<const KM: u8, const TH: u8>(d: &Data, c: usize, sv: &mut Sv, st: &mut St) -> (u64, u64) {
    let nb = d.nb;
    let span = nb * BLK;
    let rows = d.rows;
    let t0 = _rdtsc();
    // init, as run_cluster's for dense candidates held in place
    let cands = &d.cands[..];
    sv.idx[..rows].copy_from_slice(cands);
    sv.idx[rows..span].fill(u32::MAX);
    // State::reset_for: the integer sums of the blocks used, zeroed
    for b in 0..nb + 1 {
        sv.ist[b * IBLK..b * IBLK + 2 * ISTRIDE].fill(0);
    }
    let r0 = c * span;
    let mn = _mm512_set1_ps(d.mn32);
    let one_mn2 = _mm512_set1_ps(1.0f32 + d.mn32 * d.mn32);
    let two_mn = _mm512_set1_ps(2.0f32 * d.mn32);
    let mn2 = _mm512_set1_ps(d.mn32 * d.mn32);
    let mut k = 0;
    while k < span {
        let m0: u16 = if span - k >= 16 { 0xffff } else { ((1u32 << (span - k)) - 1) as u16 };
        let iv0 = _mm512_maskz_loadu_epi32(m0, sv.idx.as_ptr().add(k) as *const _);
        let m = m0 & !_mm512_cmpeq_epi32_mask(iv0, _mm512_set1_epi32(-1));
        let raw = _mm512_maskz_mov_epi32(m, _mm512_cvtepi16_epi32(_mm256_loadu_si256(d.keys.as_ptr().add(r0 + k) as *const _)));
        let ah = _mm512_srai_epi32(_mm512_slli_epi32(raw, 16), 16);
        let a = _mm512_div_ps(_mm512_cvtepi32_ps(ah), _mm512_set1_ps(32767.0));
        let s2 = _mm512_sub_ps(one_mn2, _mm512_mul_ps(two_mn, a));
        let sc = _mm512_sqrt_ps(_mm512_div_ps(_mm512_max_ps(s2, _mm512_set1_ps(1e-12)), _mm512_set1_ps(d.lamsum)));
        _mm512_storeu_ps(sv.s.as_mut_ptr().add(k), sc);
        _mm512_storeu_ps(sv.mr.as_mut_ptr().add(k), _mm512_sub_ps(_mm512_mul_ps(mn, a), mn2));
        k += 16;
    }
    let (cin, cout, alr, mag, sigma) = (d.cin, d.cout, d.alr, d.mag, 1.0);
    let bsep: *const u8 = match TH {
        1 => d.s32.p(c * nb * 128),
        2 => d.s16.p(c * nb * 64),
        _ => std::ptr::null(),
    };
    let bsz = if TH == 2 { 2 } else { 4 };
    // lazy: the out thresholds now, the in ones for a block that needs them
    match TH {
        0 => kern::int_thresholds_sel::<false, true>(&sv.s, &sv.mr, span, cin, cout, alr, mag, sigma, &mut sv.ist),
        10 => thr_v::<0, false, true>(&sv.s, &sv.mr, bsep, span, cin, cout, alr, mag, sigma, &mut sv.ist),
        1 => thr_v::<1, false, true>(&sv.s, &sv.mr, bsep, span, cin, cout, alr, mag, sigma, &mut sv.ist),
        _ => thr_v::<2, false, true>(&sv.s, &sv.mr, bsep, span, cin, cout, alr, mag, sigma, &mut sv.ist),
    }
    let t1 = _rdtsc();
    // the level's blocks
    let (cbase, stride): (*const u8, usize) = match KM {
        1 | 21 => (d.i32b.p(c * nb * (CB + 128)), CB + 128),
        3 => (d.i16b.p(c * nb * (CB + 64)), CB + 64),
        _ => (d.base.p(c * nb * CB), CB),
    };
    let (csep, csz): (*const u8, usize) = match KM {
        2 => (d.s32.p(c * nb * 128), 128),
        4 => (d.s16.p(c * nb * 64), 64),
        _ => (std::ptr::null(), 0),
    };
    let sbase = d.scal.p(c * nb * 16);
    prefetch_lines(cbase, stride * PF.min(nb));
    if csz > 0 {
        prefetch_lines(csep, csz * PF.min(nb));
    }
    let lut = &d.lut;
    let rt = &d.rt;
    let none = _mm512_set1_epi32(-1);
    for b in 0..nb {
        let k0 = b * BLK;
        let l0 = _mm512_loadu_si512(sv.idx.as_ptr().add(k0) as *const _);
        let l1 = _mm512_loadu_si512(sv.idx.as_ptr().add(k0 + 16) as *const _);
        let act: u32 = (!_mm512_cmpeq_epi32_mask(l0, none)) as u32 | ((!_mm512_cmpeq_epi32_mask(l1, none)) as u32) << 16;
        st.enter += act.count_ones() as u64;
        if act == 0 {
            continue;
        }
        let k1 = k0 + PF * BLK;
        let live_ahead = || {
            let (x0, x1) = (_mm512_loadu_si512(sv.idx.as_ptr().add(k1) as *const _), _mm512_loadu_si512(sv.idx.as_ptr().add(k1 + 16) as *const _));
            _mm512_cmpeq_epi32_mask(x0, none) & _mm512_cmpeq_epi32_mask(x1, none) != 0xffff
        };
        if b + PF < nb && live_ahead() {
            prefetch_lines(cbase.add((b + PF) * stride), stride);
            if csz > 0 {
                prefetch_lines(csep.add((b + PF) * csz), csz);
            }
            _mm_prefetch::<_MM_HINT_T0>(sbase.add((b + PF) * 16) as *const i8);
        }
        let cp = cbase.add(b * stride);
        let sp = sbase.add(b * 16);
        if KM >= 20 {
            st.x = st.x.wrapping_add(stream_block(cp, stride));
            continue;
        }
        let ist = sv.ist.as_mut_ptr().add(ip(k0, 0));
        let (mut inm, mut outm) = match KM {
            0 => kern::int_level(cp, lut, sp, rt, ist, true, false),
            10 => int_level_v::<0>(cp, cp, d.kf, lut, sp, rt, ist, true, false),
            1 => int_level_v::<1>(cp, cp.add(CB), d.kf, lut, sp, rt, ist, true, false),
            3 => int_level_v::<3>(cp, cp.add(CB), d.kf, lut, sp, rt, ist, true, false),
            2 => int_level_v::<2>(cp, csep.add(b * csz), d.kf, lut, sp, rt, ist, true, false),
            _ => int_level_v::<4>(cp, csep.add(b * csz), d.kf, lut, sp, rt, ist, true, false),
        };
        if inm & act & !outm != 0 {
            st.lazy += 1;
            let (b0, b1) = (k0 / BLK * IBLK, (k0 / BLK + 1) * IBLK);
            match TH {
                0 => kern::int_thresholds_sel::<true, false>(&sv.s[k0..], &sv.mr[k0..], BLK, cin, cout, alr, mag, sigma, &mut sv.ist[b0..b1]),
                10 => thr_v::<0, true, false>(&sv.s[k0..], &sv.mr[k0..], bsep, BLK, cin, cout, alr, mag, sigma, &mut sv.ist[b0..b1]),
                1 => thr_v::<1, true, false>(&sv.s[k0..], &sv.mr[k0..], bsep.add(k0 * bsz), BLK, cin, cout, alr, mag, sigma, &mut sv.ist[b0..b1]),
                _ => thr_v::<2, true, false>(&sv.s[k0..], &sv.mr[k0..], bsep.add(k0 * bsz), BLK, cin, cout, alr, mag, sigma, &mut sv.ist[b0..b1]),
            }
            (inm, outm) = kern::int_decide(sp, rt, sv.ist.as_ptr().add(b0));
        }
        let (inm, outm) = (inm & act, outm & act);
        let keep = act & !(inm | outm);
        st.inn += inm.count_ones() as u64;
        st.out += outm.count_ones() as u64;
        // decided lanes become holes
        for h in 0..2 {
            let hm: u16 = (act >> (16 * h)) as u16;
            let kh = (keep >> (16 * h)) as u16;
            let gone = hm & !kh;
            if gone != 0 {
                _mm512_mask_storeu_epi32(sv.idx.as_mut_ptr().add(k0 + 16 * h) as *mut _, gone, _mm512_set1_epi32(-1));
            }
            st.kept += kh.count_ones() as u64;
        }
    }
    let t2 = _rdtsc();
    (t1 - t0, t2 - t1)
}

#[derive(Clone, Copy)]
struct Arm {
    name: &'static str,
    f: unsafe fn(&Data, usize, &mut Sv, &mut St) -> (u64, u64),
}

const ARMS: [Arm; 11] = [
    Arm { name: "lib", f: level0::<0, 0> },
    Arm { name: "copy", f: level0::<10, 0> },
    Arm { name: "i32", f: level0::<1, 0> },
    Arm { name: "s32", f: level0::<2, 0> },
    Arm { name: "i16", f: level0::<3, 0> },
    Arm { name: "s16", f: level0::<4, 0> },
    Arm { name: "t0", f: level0::<0, 10> },
    Arm { name: "t32", f: level0::<0, 1> },
    Arm { name: "t16", f: level0::<0, 2> },
    Arm { name: "st16", f: level0::<20, 0> },
    Arm { name: "st20", f: level0::<21, 0> },
];

fn median(v: &mut Vec<f64>) -> f64 {
    v.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let n = v.len();
    if n % 2 == 1 { v[n / 2] } else { 0.5 * (v[n / 2 - 1] + v[n / 2]) }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let get = |k: &str, d: &str| -> String { args.iter().find_map(|a| a.strip_prefix(&format!("{k}="))).unwrap_or(d).to_string() };
    let sizes: Vec<usize> = get("rows", "1000,2000").split(',').map(|x| x.parse().unwrap()).collect();
    let regimes: Vec<String> = get("regime", "hot,l3,dram").split(',').map(String::from).collect();
    let passes: usize = get("passes", "7").parse().unwrap();
    let base_mb: usize = get("mb", "512").parse().unwrap();
    let l3_mb: usize = get("l3mb", "32").parse().unwrap();
    let out = get("out", "");
    let isa = if cfg!(target_feature = "avx512f") { "avx512" } else { "avx2" };
    let mut lines: Vec<String> = Vec::new();
    for &rows in &sizes {
        let t = Instant::now();
        let d = Data::new(rows, base_mb, 0x9E3779B97F4A7C15 ^ rows as u64);
        let nb = d.nb;
        eprintln!("[{isa}] rows {rows}: {} clusters of {} blocks, data built in {:.1} s", d.k, nb, t.elapsed().as_secs_f64());
        let mut sv = Sv { idx: vec![u32::MAX; (nb + PF + 2) * BLK], s: vec![1.0; nb * BLK + 64], mr: vec![0.0; nb * BLK + 64], ist: vec![0i16; (nb + 2) * IBLK] };
        // check: the kernel's sums are the scalar ones (one block, empty state)
        unsafe {
            let mut ist = vec![0i16; 2 * IBLK];
            let sp = d.scal.p(0);
            kern::int_level(d.base.p(0), &d.lut, sp, &d.rt, ist.as_mut_ptr(), false, false);
            let bm = std::slice::from_raw_parts(d.base.p(0), CB);
            for i in 0..32 {
                let th = theta(bm, &d.lut, i);
                let got = (ist[i] as u16 as i64) * 256 + ist[ISTRIDE + i] as u16 as i64;
                assert_eq!(got & 0xffff_ffff, th & 0xffff_ffff, "sum of row {i}");
            }
        }
        // a fixed random order of the clusters
        let mut perm: Vec<usize> = (0..d.k).collect();
        let mut r = Rng(12345);
        for i in (1..perm.len()).rev() {
            let j = (r.next() % (i as u64 + 1)) as usize;
            perm.swap(i, j);
        }
        let k3 = ((l3_mb << 20) / (nb * CB)).clamp(1, d.k);
        for reg in &regimes {
            let seq: Vec<usize> = match reg.as_str() {
                "hot" => vec![perm[0]; d.k],
                "l3" => {
                    let sub: Vec<usize> = perm[..k3].to_vec();
                    (0..d.k).map(|i| sub[i % k3]).collect()
                }
                _ => perm.clone(),
            };
            let warm = reg.as_str() != "dram";
            let na = ARMS.len();
            let mut ini = vec![vec![0f64; passes]; na];
            let mut blk = vec![vec![0f64; passes]; na];
            let mut sts = vec![St::default(); na];
            let mut tsc_hz = Vec::new();
            // interleaved by cluster visit: visit j of pass p goes to arm (j + p) mod na, so the arms alternate every
            // few microseconds and, over na passes, each arm visits every entry of the sequence once (each cluster
            // is read once a pass, by one arm: cold in the dram regime whatever the arm's layout)
            if warm {
                let wn = if reg.as_str() == "hot" { 4 * na } else { k3.max(na) };
                let mut st = St::default();
                for (j, &c) in seq[..wn].iter().enumerate() {
                    unsafe { (ARMS[j % na].f)(&d, c, &mut sv, &mut st) };
                }
            }
            let mut tot = vec![vec![0f64; passes]; na];
            for p in 0..passes {
                // per visit (init, blocks) cycles, by arm
                let mut vis: Vec<Vec<(u64, u64)>> = (0..na).map(|_| Vec::with_capacity(seq.len() / na + 1)).collect();
                let t = Instant::now();
                let c0 = unsafe { _rdtsc() };
                for (j, &c) in seq.iter().enumerate() {
                    let a = (j + p) % na;
                    let (x, y) = unsafe { (ARMS[a].f)(&d, c, &mut sv, &mut sts[a]) };
                    vis[a].push((x, y));
                }
                let c1 = unsafe { _rdtsc() };
                tsc_hz.push((c1 - c0) as f64 / t.elapsed().as_secs_f64());
                // the median visit of the pass (a stall of the machine lands in a few visits of one arm)
                for a in 0..na {
                    let r = rows as f64;
                    ini[a][p] = median(&mut vis[a].iter().map(|v| v.0 as f64).collect()) / r;
                    blk[a][p] = median(&mut vis[a].iter().map(|v| v.1 as f64).collect()) / r;
                    tot[a][p] = median(&mut vis[a].iter().map(|v| (v.0 + v.1) as f64).collect()) / r;
                }
            }
            let hz = median(&mut tsc_hz.clone());
            let s0 = sts[0];
            eprintln!(
                "[{isa}] rows {rows} {reg}: per row entering level 0: out {:.3}, in {:.4}, kept {:.3}; lazy-in blocks {:.3} of blocks; TSC {:.3} GHz",
                s0.out as f64 / s0.enter as f64,
                s0.inn as f64 / s0.enter as f64,
                s0.kept as f64 / s0.enter as f64,
                s0.lazy as f64 / (s0.enter as f64 / rows as f64 * nb as f64),
                hz / 1e9
            );
            for a in 0..na {
                let s = sts[a];
                if a < 9 && (s.out, s.inn, s.kept, s.lazy) != (s0.out, s0.inn, s0.kept, s0.lazy) {
                    eprintln!("  ARM {} DECIDES DIFFERENTLY: {:?} vs {:?}", ARMS[a].name, (s.out, s.inn, s.kept, s.lazy), (s0.out, s0.inn, s0.kept, s0.lazy));
                }
                let rb: Vec<f64> = (0..passes).map(|p| blk[a][p] / blk[0][p]).collect();
                let rt: Vec<f64> = (0..passes).map(|p| tot[a][p] / tot[0][p]).collect();
                let db: Vec<f64> = (0..passes).map(|p| tot[a][p] - tot[0][p]).collect();
                let (mut rb2, mut rt2, mut db2) = (rb.clone(), rt.clone(), db.clone());
                let (mb, mt, md) = (median(&mut rb2), median(&mut rt2), median(&mut db2));
                // quartiles over the passes
                let mn = |v: &Vec<f64>| { let mut w = v.clone(); w.sort_by(|a, b| a.partial_cmp(b).unwrap()); w[w.len() / 4] };
                let mx = |v: &Vec<f64>| { let mut w = v.clone(); w.sort_by(|a, b| a.partial_cmp(b).unwrap()); w[(3 * w.len()) / 4] };
                let dbl: Vec<f64> = (0..passes).map(|p| blk[a][p] - blk[0][p]).collect();
                let mdb = median(&mut dbl.clone());
                let line = format!(
                    "{{\"isa\":\"{isa}\",\"rows\":{rows},\"regime\":\"{reg}\",\"arm\":\"{}\",\"blk_cyc_row\":{:.4},\"init_cyc_row\":{:.4},\"tot_cyc_row\":{:.4},\"ratio_blk\":{:.4},\"ratio_blk_q25\":{:.4},\"ratio_blk_q75\":{:.4},\"ratio_tot\":{:.4},\"ratio_tot_q25\":{:.4},\"ratio_tot_q75\":{:.4},\"dcyc_row_tot\":{:.4},\"dcyc_row_blk\":{:.4},\"passes\":{passes},\"tsc_ghz\":{:.4}}}",
                    ARMS[a].name,
                    median(&mut blk[a].clone()),
                    median(&mut ini[a].clone()),
                    median(&mut tot[a].clone()),
                    mb, mn(&rb), mx(&rb), mt, mn(&rt), mx(&rt), md, mdb, hz / 1e9
                );
                println!("{line}");
                lines.push(line);
            }
        }
    }
    if !out.is_empty() {
        std::fs::write(&out, lines.join("\n") + "\n").unwrap();
    }
}
