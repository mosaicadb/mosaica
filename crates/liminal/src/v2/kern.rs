//! Fast-scan pieces: per-(query, cluster, level) 16-entry tables quantised to u8 (or two u8 halves of a u16) with a
//! bound on the quantisation error, re-packing of survivors into dense 32-item blocks (masked byte permutes over the
//! transposed nibble rows), and the shuffle-and-add accumulation of a part of a level over one block.
//!
//! Block layout: 32 items; a row is 16 bytes, byte p holds item p in the low nibble and item 16 + p in the high nibble.
//! A level of a cluster stores, per block, its code rows (one per 4-bit unit) contiguously.
use super::*;
use crate::simd::*;

pub const U32: f64 = 1.0 / 16777216.0;

#[derive(Clone, Debug, Default)]
pub struct PartLut {
    pub j: Option<usize>,
    pub g0: usize,     // first group (of 4 units) of this part within the level
    pub groups: usize,
    pub off: f32,      // sum of the units' minima
    pub scale: f32,
    pub err: f32,      // bound on |exact part value - (off + scale * S)|
}

#[derive(Default)]
pub struct LevelLut {
    pub parts: Vec<PartLut>,
    pub hi: Vec<u8>, // per group 64 bytes: lane j = unit 4g + j, 16 entries
    pub lo: Vec<u8>, // low bytes of the 16-bit tables
    pub qsum: f64,   // with a common step: a bound on the sum over units of the largest entry
    pub ext: Vec<f32>, // combine_lut's scratch for a long part's extremes (kept with the storage)
}

/// Build the level's tables from the cluster's combined weights w (det by coordinate, rand by n + position).
#[target_feature(enable = "avx2,fma")]
/// With `step`, every part uses that table step (the integer deterministic levels).
pub unsafe fn build_lut(w: &[f32], lp: &LevelPlan, et: &ExpTab, step: Option<f32>, out: &mut LevelLut) {
    let qmax: f32 = 65535.0;
    out.qsum = 0.0;
    out.parts.clear();
    out.hi.clear();
    out.lo.clear();
    out.hi.resize(lp.units * 16, 0);
    out.lo.resize(lp.units * 16, 0);
    let mut g0 = 0;
    let mut tabs: Vec<__m512> = Vec::new();
    for part in &lp.parts {
        let nu = part.units();
        tabs.clear();
        let mut rmax = 0f32;
        let mut sabs = 0f64;
        let mut off = 0f64;
        for fs in &part.ufields {
            // fields occupy disjoint bits, so the unit's extremes are the sums of the fields' extremes
            let mut t = _mm512_setzero_ps();
            let (mut sa, mut lo, mut hi) = (0f32, 0f32, 0f32);
            for &fi in fs {
                if fi == u16::MAX {
                    break;
                }
                let f = part.fields.get_unchecked(fi as usize);
                let w = *w.get_unchecked(f.widx as usize);
                let e = f.eid as usize;
                t = _mm512_fmadd_ps(_mm512_set1_ps(w), _mm512_loadu_ps(et.e.get_unchecked(e).as_ptr()), t);
                let (el, eh) = (*et.lo.get_unchecked(e), *et.hi.get_unchecked(e));
                let (a, b) = (w * el, w * eh);
                lo += a.min(b);
                hi += a.max(b);
                sa += w.abs() * eh.abs().max(el.abs());
            }
            // the computed minimum may differ from the f32 table's by rounding: covered by the f32 error term
            rmax = rmax.max(hi - lo);
            if let Some(st) = step {
                out.qsum += ((hi - lo) as f64 / st as f64 * (1.0 + 1e-5)).ceil() + 1.0;
            }
            sabs += sa as f64;
            off += lo as f64;
            tabs.push(_mm512_sub_ps(t, _mm512_set1_ps(lo)));
        }
        let scale = match step {
            Some(st) => st,
            None if rmax > 0.0 => rmax / qmax,
            None => 1e-30,
        };
        let inv = _mm512_set1_ps(1.0 / scale);
        for (u, t) in tabs.iter().enumerate() {
            let q = _mm512_min_epi32(_mm512_max_epi32(_mm512_cvtps_epi32(_mm512_mul_ps(*t, inv)), _mm512_setzero_si512()), _mm512_set1_epi32(qmax as i32));
            let gl = (g0 + u / 4) * 64 + (u % 4) * 16;
            _mm_storeu_si128(out.hi.as_mut_ptr().add(gl) as *mut _, _mm512_cvtepi32_epi8(_mm512_srli_epi32(q, 8)));
            _mm_storeu_si128(out.lo.as_mut_ptr().add(gl) as *mut _, _mm512_cvtepi32_epi8(_mm512_and_si512(q, _mm512_set1_epi32(255))));
        }
        // rounding to the grid (half a step per unit), the f32 error of weights, products, sums, the shift by the
        // minimum and the product with 1/scale (all relative to sum |w| max|exp| per unit), and of off + scale * S
        let err = nu as f64 * scale as f64 * 0.5 * (1.0 + 1e-6) + (48.0 + 2.0 * nu as f64) * U32 * sabs + 1e-30;
        out.parts.push(PartLut { j: part.j, g0, groups: nu / 4, off: off as f32, scale, err: err as f32 });
        g0 += nu / 4;
    }
}

/// Where a dest block's rows come from: the distinct source blocks (at most 32) with, for each, the dest bytes whose
/// low-nibble and high-nibble items it supplies; and for each dest byte the source byte of those items.
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vbmi"))]
pub struct Gather {
    pub ident: Option<usize>, // the whole block is source block s in order
    pub nsrc: usize,
    pub src: [u32; 32],
    pub mlo: [u64; 32],
    pub mhi: [u64; 32],
    pub idxlo: __m512i,
    pub idxhi: __m512i,
    pub shlo: u64,
    pub shhi: u64,
}

#[cfg(all(target_feature = "avx512f", target_feature = "avx512vbmi"))]
#[inline(always)]
fn rep16(m: u16) -> u64 {
    let m = m as u64;
    m | m << 16 | m << 32 | m << 48
}

/// Plan the gather of 32 survivors (local item indices, ascending; u32::MAX for empty lanes).
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vbmi"))]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl,avx512vbmi")]
pub unsafe fn plan_gather(lanes: &[u32; 32], g: &mut Gather) {
    let l0 = _mm512_loadu_si512(lanes.as_ptr() as *const _);
    let l1 = _mm512_loadu_si512(lanes.as_ptr().add(16) as *const _);
    let first = lanes[0];
    if first != u32::MAX && first % 32 == 0 {
        let iota0 = _mm512_add_epi32(_mm512_set1_epi32(first as i32), _mm512_setr_epi32(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15));
        let iota1 = _mm512_add_epi32(iota0, _mm512_set1_epi32(16));
        if _mm512_cmpeq_epi32_mask(l0, iota0) == 0xffff && _mm512_cmpeq_epi32_mask(l1, iota1) == 0xffff {
            g.ident = Some(first as usize / 32);
            return;
        }
    }
    g.ident = None;
    let none = _mm512_set1_epi32(-1);
    let v0 = !_mm512_cmpeq_epi32_mask(l0, none);
    let v1 = !_mm512_cmpeq_epi32_mask(l1, none);
    let b0 = _mm512_srli_epi32(l0, 5);
    let b1 = _mm512_srli_epi32(l1, 5);
    // survivors ascend, so the source blocks are runs: peel them off in order
    let mut left: u32 = v0 as u32 | (v1 as u32) << 16;
    let mut ns = 0;
    while left != 0 {
        let d = left.trailing_zeros() as usize;
        let b = lanes[d] >> 5;
        let bv = _mm512_set1_epi32(b as i32);
        let m0 = _mm512_cmpeq_epi32_mask(b0, bv) & v0;
        let m1 = _mm512_cmpeq_epi32_mask(b1, bv) & v1;
        g.src[ns] = b;
        g.mlo[ns] = rep16(m0);
        g.mhi[ns] = rep16(m1);
        ns += 1;
        left &= !(m0 as u32 | (m1 as u32) << 16);
    }
    g.nsrc = ns;
    let f = _mm512_set1_epi32(15);
    let s16 = _mm512_set1_epi32(16);
    let ilo = _mm512_cvtepi32_epi8(_mm512_and_si512(l0, f));
    let ihi = _mm512_cvtepi32_epi8(_mm512_and_si512(l1, f));
    let shlo = _mm512_test_epi32_mask(l0, s16) & v0;
    let shhi = !_mm512_test_epi32_mask(l1, s16) & v1;
    let lane_off = _mm512_set_epi8(48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 32, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    g.idxlo = _mm512_add_epi8(_mm512_broadcast_i32x4(ilo), lane_off);
    g.idxhi = _mm512_add_epi8(_mm512_broadcast_i32x4(ihi), lane_off);
    g.shlo = rep16(shlo);
    g.shhi = rep16(shhi);
}

/// Assemble `rows` rows of a dest block from the source blocks at `base` (row stride `rows` x 16 per block) into dst.
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vbmi"))]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl,avx512vbmi")]
pub unsafe fn gather_rows(g: &Gather, base: *const u8, rows: usize, dst: *mut u8) {
    let stride = rows * 16;
    let m0f = _mm512_set1_epi8(0x0f);
    let mf0 = _mm512_set1_epi8(0xf0u8 as i8);
    let ng = (rows + 3) / 4;
    // each source block's rows are a stream of `stride` bytes that this loop reads 64 at a time, all sources in step:
    // their first 256 bytes are read ahead now, then each stream 256 bytes ahead of its reads
    for s in 0..g.nsrc {
        prefetch_lines(base.add(*g.src.get_unchecked(s) as usize * stride), stride.min(256));
    }
    for gi in 0..ng {
        let mut t1 = _mm512_setzero_si512();
        let mut t2 = _mm512_setzero_si512();
        if (gi + 4) * 64 < stride {
            for s in 0..g.nsrc {
                _mm_prefetch::<_MM_HINT_T0>(base.add(*g.src.get_unchecked(s) as usize * stride + (gi + 4) * 64) as *const i8);
            }
        }
        for s in 0..g.nsrc {
            let (ml, mh) = (*g.mlo.get_unchecked(s), *g.mhi.get_unchecked(s));
            if ml | mh == 0 {
                continue;
            }
            let v = _mm512_loadu_si512(base.add(*g.src.get_unchecked(s) as usize * stride + gi * 64) as *const _);
            t1 = _mm512_mask_permutexvar_epi8(t1, ml, g.idxlo, v);
            t2 = _mm512_mask_permutexvar_epi8(t2, mh, g.idxhi, v);
        }
        let lo = _mm512_and_si512(_mm512_mask_blend_epi8(g.shlo, t1, _mm512_srli_epi16(t1, 4)), m0f);
        let hi = _mm512_and_si512(_mm512_mask_blend_epi8(g.shhi, t2, _mm512_slli_epi16(t2, 4)), mf0);
        _mm512_storeu_si512(dst.add(gi * 64) as *mut _, _mm512_or_si512(lo, hi));
    }
}

/// The two tables of a 16-bit part (high and low bytes, the same codes) over one block, 256 S_hi + S_lo for items
/// 0..15 and 16..31: each block of codes is read and split into nibbles once for both tables.
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl")]
pub unsafe fn part_sums2(codes: *const u8, th: *const u8, tl: *const u8, groups: usize) -> (__m512, __m512) {
    let m0f = _mm512_set1_epi8(0x0f);
    let z = _mm512_setzero_si512();
    let mut acc = [[z; 4]; 2];
    for g in 0..groups {
        let c = _mm512_loadu_si512(codes.add(g * 64) as *const _);
        let lo = _mm512_and_si512(c, m0f);
        let hi = _mm512_and_si512(_mm512_srli_epi16(c, 4), m0f);
        for (k, t) in [th, tl].into_iter().enumerate() {
            let t = _mm512_loadu_si512(t.add(g * 64) as *const _);
            let (r0, r1) = (_mm512_shuffle_epi8(t, lo), _mm512_shuffle_epi8(t, hi));
            let a = &mut acc[k];
            a[0] = _mm512_add_epi16(a[0], r0);
            a[1] = _mm512_add_epi16(a[1], _mm512_srli_epi16(r0, 8));
            a[2] = _mm512_add_epi16(a[2], r1);
            a[3] = _mm512_add_epi16(a[3], _mm512_srli_epi16(r1, 8));
        }
    }
    let w = |a: &[__m512i; 4], h: usize| lane_sum_i(_mm512_sub_epi16(a[2 * h], _mm512_slli_epi16(a[2 * h + 1], 8)), a[2 * h + 1]);
    let s = |h: usize| _mm512_cvtepi32_ps(_mm512_add_epi32(_mm512_slli_epi32(w(&acc[0], h), 8), w(&acc[1], h)));
    (s(0), s(1))
}

/// e: words = sums of even bytes per 128-bit lane, o: odd; sum the four lanes and interleave to item order, as i32.
#[cfg(target_feature = "avx512f")]
#[inline(always)]
unsafe fn lane_sum_i(e: __m512i, o: __m512i) -> __m512i {
    let f = |x: __m512i| {
        let x = _mm512_add_epi16(x, _mm512_shuffle_i64x2(x, x, 0x4e));
        _mm512_castsi512_si128(_mm512_add_epi16(x, _mm512_shuffle_i64x2(x, x, 0xb1)))
    };
    let (e, o) = (f(e), f(o));
    _mm512_cvtepu16_epi32(_mm256_set_m128i(_mm_unpackhi_epi16(e, o), _mm_unpacklo_epi16(e, o)))
}

#[cfg(all(target_feature = "avx512f", target_feature = "avx512vbmi"))]
impl Gather {
    pub fn new() -> Gather {
        let z = unsafe { _mm512_setzero_si512() };
        Gather { ident: None, nsrc: 0, src: [0; 32], mlo: [0; 32], mhi: [0; 32], idxlo: z, idxhi: z, shlo: 0, shhi: 0 }
    }
}

/// Where a dest block's rows come from: the distinct source blocks (at most 32) with, for each, the byte shuffles that
/// move its items into their dest bytes (0x80, a zero byte, for the dest bytes of other sources' items): of the
/// low-nibble items (dest items 0..15), then of the high-nibble items (16..31), each repeated in both 128-bit lanes
/// (two rows a shuffle); and for each dest byte whether its item sits in the other nibble of its source byte. With AVX2,
/// and with AVX-512 without VBMI (whose byte permutes the AVX-512 gather takes).
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi")))]
pub struct Gather {
    pub ident: Option<usize>, // the whole block is source block s in order
    pub nsrc: usize,
    pub src: [u32; 32],
    pub slo: [[u8; 32]; 32],
    pub shi: [[u8; 32]; 32],
    pub shlo: [u8; 16], // the low-nibble item is in the high nibble of its source byte
    pub shhi: [u8; 16], // the high-nibble item is in the low nibble of its source byte
}

#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi")))]
impl Gather {
    pub fn new() -> Gather {
        Gather { ident: None, nsrc: 0, src: [0; 32], slo: [[0; 32]; 32], shi: [[0; 32]; 32], shlo: [0; 16], shhi: [0; 16] }
    }
}

/// Plan the gather of 32 survivors (local item indices, ascending; u32::MAX for empty lanes).
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi")))]
pub unsafe fn plan_gather(lanes: &[u32; 32], g: &mut Gather) {
    // the vector plan packs block numbers into 16-bit lanes
    if lanes.iter().all(|&l| l == u32::MAX || l < 1 << 20) {
        plan_gather_v(lanes, g)
    } else {
        plan_gather_s(lanes, g)
    }
}

/// `plan_gather` with vector compares (local item indices below 2^20): the source blocks are runs, each found by one
/// compare of every lane's block with that of the first lane left.
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi")))]
#[target_feature(enable = "avx2,fma")]
unsafe fn plan_gather_v(lanes: &[u32; 32], g: &mut Gather) {
    let ld = |i: usize| _mm256_loadu_si256(lanes.as_ptr().add(8 * i) as *const _);
    let (l0, l1, l2, l3) = (ld(0), ld(1), ld(2), ld(3));
    let none = _mm256_set1_epi32(-1);
    let first = lanes[0];
    if first != u32::MAX && first % 32 == 0 {
        let iota = _mm256_add_epi32(_mm256_set1_epi32(first as i32), _mm256_setr_epi32(0, 1, 2, 3, 4, 5, 6, 7));
        let e = |l: __m256i, k: i32| _mm256_movemask_epi8(_mm256_cmpeq_epi32(l, _mm256_add_epi32(iota, _mm256_set1_epi32(k)))) == -1;
        if e(l0, 0) && e(l1, 8) && e(l2, 16) && e(l3, 24) {
            g.ident = Some(first as usize / 32);
            return;
        }
    }
    g.ident = None;
    // 16-bit lanes in item order (packs_epi32 interleaves the 128-bit halves; the permute puts them back)
    let pk = |a: __m256i, b: __m256i| _mm256_permute4x64_epi64::<0xd8>(_mm256_packs_epi32(a, b));
    // 16 bytes from 16-bit lanes (each in -1..=15, which packs_epi16's saturation to -128..=127 keeps)
    let b16 = |w: __m256i| _mm_packs_epi16(_mm256_castsi256_si128(w), _mm256_extracti128_si256::<1>(w));
    // each lane's block (an empty lane: -1), its byte in a source row, whether it is a high-nibble item, whether it is
    // a survivor
    let blk = |l: __m256i| _mm256_or_si256(_mm256_srli_epi32::<5>(l), _mm256_cmpeq_epi32(l, none));
    let byte = |l: __m256i| _mm256_and_si256(l, _mm256_set1_epi32(15));
    let hib = |l: __m256i| _mm256_cmpeq_epi32(_mm256_and_si256(l, _mm256_set1_epi32(16)), _mm256_set1_epi32(16));
    let valid = |l: __m256i| _mm256_xor_si256(_mm256_cmpeq_epi32(l, none), none);
    let (b01, b23) = (pk(blk(l0), blk(l1)), pk(blk(l2), blk(l3)));
    let (ilo, ihi) = (b16(pk(byte(l0), byte(l1))), b16(pk(byte(l2), byte(l3))));
    let (h01, h23) = (b16(pk(hib(l0), hib(l1))), b16(pk(hib(l2), hib(l3))));
    let (v01, v23) = (b16(pk(valid(l0), valid(l1))), b16(pk(valid(l2), valid(l3))));
    _mm_storeu_si128(g.shlo.as_mut_ptr() as *mut _, _mm_and_si128(h01, v01));
    _mm_storeu_si128(g.shhi.as_mut_ptr() as *mut _, _mm_andnot_si128(h23, v23));
    let z80 = _mm_set1_epi8(0x80u8 as i8);
    let bits = |a: __m128i, b: __m128i| (_mm_movemask_epi8(a) as u32 & 0xffff) | (_mm_movemask_epi8(b) as u32) << 16;
    let mut left = bits(v01, v23);
    let mut ns = 0;
    while left != 0 {
        let d = left.trailing_zeros() as usize;
        let b = _mm256_set1_epi16((lanes[d] >> 5) as i16);
        let (e01, e23) = (b16(_mm256_cmpeq_epi16(b01, b)), b16(_mm256_cmpeq_epi16(b23, b)));
        let (sl, sh) = (_mm_blendv_epi8(z80, ilo, e01), _mm_blendv_epi8(z80, ihi, e23));
        _mm256_storeu_si256(g.slo[ns].as_mut_ptr() as *mut _, _mm256_set_m128i(sl, sl));
        _mm256_storeu_si256(g.shi[ns].as_mut_ptr() as *mut _, _mm256_set_m128i(sh, sh));
        g.src[ns] = lanes[d] >> 5;
        ns += 1;
        left &= !bits(e01, e23);
    }
    g.nsrc = ns;
}

/// `plan_gather` lane by lane.
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi")))]
unsafe fn plan_gather_s(lanes: &[u32; 32], g: &mut Gather) {
    let first = lanes[0];
    if first != u32::MAX && first % 32 == 0 && (1..32).all(|d| lanes[d] == first + d as u32) {
        g.ident = Some(first as usize / 32);
        return;
    }
    g.ident = None;
    g.shlo = [0; 16];
    g.shhi = [0; 16];
    // survivors ascend, so the source blocks are runs
    let mut ns = 0;
    for d in 0..32 {
        let v = lanes[d];
        if v == u32::MAX {
            continue;
        }
        let b = v >> 5;
        if ns == 0 || g.src[ns - 1] != b {
            g.src[ns] = b;
            g.slo[ns] = [0x80; 32];
            g.shi[ns] = [0x80; 32];
            ns += 1;
        }
        let (src_byte, src_hi) = ((v & 15) as u8, v & 16 != 0);
        if d < 16 {
            g.slo[ns - 1][d] = src_byte;
            g.slo[ns - 1][d + 16] = src_byte;
            g.shlo[d] = if src_hi { 0xff } else { 0 };
        } else {
            g.shi[ns - 1][d - 16] = src_byte;
            g.shi[ns - 1][d] = src_byte;
            g.shhi[d - 16] = if src_hi { 0 } else { 0xff };
        }
    }
    g.nsrc = ns;
}

#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi")))]
#[inline(always)]
unsafe fn bcast16(p: &[u8; 16]) -> __m256i {
    _mm256_broadcastsi128_si256(_mm_loadu_si128(p.as_ptr() as *const _))
}

/// Assemble `rows` rows of a dest block from the source blocks at `base` (row stride `rows` x 16 per block) into dst,
/// two rows per pass (dst gets whole pairs of rows): each source's items shuffled into their dest bytes (the others
/// zero) and OR-ed together, then each item's nibble moved where its dest byte holds it.
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi")))]
#[target_feature(enable = "avx2,fma")]
pub unsafe fn gather_rows(g: &Gather, base: *const u8, rows: usize, dst: *mut u8) {
    let stride = rows * 16;
    let m0f = _mm256_set1_epi8(0x0f);
    let mf0 = _mm256_set1_epi8(0xf0u8 as i8);
    let (slo, shi) = (bcast16(&g.shlo), bcast16(&g.shhi));
    let np = (rows + 1) / 2;
    // each source block's rows are a stream of `stride` bytes that this loop reads 32 at a time, all sources in step:
    // their first 256 bytes are read ahead now, then each stream 256 bytes ahead of its reads
    for s in 0..g.nsrc {
        prefetch_lines(base.add(*g.src.get_unchecked(s) as usize * stride), stride.min(256));
    }
    for gi in 0..np {
        let mut t1 = _mm256_setzero_si256();
        let mut t2 = _mm256_setzero_si256();
        if gi % 2 == 0 && (gi + 8) * 32 < stride {
            for s in 0..g.nsrc {
                _mm_prefetch::<_MM_HINT_T0>(base.add(*g.src.get_unchecked(s) as usize * stride + (gi + 8) * 32) as *const i8);
            }
        }
        for s in 0..g.nsrc {
            let v = _mm256_loadu_si256(base.add(*g.src.get_unchecked(s) as usize * stride + gi * 32) as *const _);
            t1 = _mm256_or_si256(t1, _mm256_shuffle_epi8(v, _mm256_loadu_si256(g.slo.get_unchecked(s).as_ptr() as *const _)));
            t2 = _mm256_or_si256(t2, _mm256_shuffle_epi8(v, _mm256_loadu_si256(g.shi.get_unchecked(s).as_ptr() as *const _)));
        }
        let lo = _mm256_and_si256(_mm256_blendv_epi8(t1, _mm256_srli_epi16::<4>(t1), slo), m0f);
        let hi = _mm256_and_si256(_mm256_blendv_epi8(t2, _mm256_slli_epi16::<4>(t2), shi), mf0);
        _mm256_storeu_si256(dst.add(gi * 32) as *mut _, _mm256_or_si256(lo, hi));
    }
}

/// part_sums2 on AVX2: 256 S_hi + S_lo of a 16-bit part for items 0..15 and 16..31, the codes read once.
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma")]
pub unsafe fn part_sums2(codes: *const u8, th: *const u8, tl: *const u8, groups: usize) -> (__m512, __m512) {
    let [(h0, h1), (l0, l1)] = sums16::<2>(codes, [th, tl], groups);
    let f = |h: __m256i, l: __m256i, k: i32| {
        let hh = if k == 0 { _mm256_cvtepu16_epi32(_mm256_castsi256_si128(h)) } else { _mm256_cvtepu16_epi32(_mm256_extracti128_si256::<1>(h)) };
        let ll = if k == 0 { _mm256_cvtepu16_epi32(_mm256_castsi256_si128(l)) } else { _mm256_cvtepu16_epi32(_mm256_extracti128_si256::<1>(l)) };
        _mm256_cvtepi32_ps(_mm256_add_epi32(_mm256_slli_epi32::<8>(hh), ll))
    };
    (__m512(f(h0, l0, 0), f(h0, l0, 1)), __m512(f(h1, l1, 0), f(h1, l1, 1)))
}

/// Table sums of one part over one block for each of NT tables (the same codes), as u16 in item order: items 0..15
/// and items 16..31. Each sum is exact while it is below 65,536.
#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
pub unsafe fn sums16<const NT: usize>(codes: *const u8, tabs: [*const u8; NT], groups: usize) -> [(__m256i, __m256i); NT] {
    let m0f = _mm256_set1_epi8(0x0f);
    let z = _mm256_setzero_si256();
    let mut acc = [[z; 4]; NT];
    for h in 0..2 * groups {
        let c = _mm256_loadu_si256(codes.add(h * 32) as *const _);
        let lo = _mm256_and_si256(c, m0f);
        let hi = _mm256_and_si256(_mm256_srli_epi16::<4>(c), m0f);
        for k in 0..NT {
            let t = _mm256_loadu_si256(tabs[k].add(h * 32) as *const _);
            let r0 = _mm256_shuffle_epi8(t, lo);
            let r1 = _mm256_shuffle_epi8(t, hi);
            let a = &mut acc[k];
            a[0] = _mm256_add_epi16(a[0], r0);
            a[1] = _mm256_add_epi16(a[1], _mm256_srli_epi16::<8>(r0));
            a[2] = _mm256_add_epi16(a[2], r1);
            a[3] = _mm256_add_epi16(a[3], _mm256_srli_epi16::<8>(r1));
        }
    }
    core::array::from_fn(|k| {
        let a = &acc[k];
        (order16(_mm256_sub_epi16(a[0], _mm256_slli_epi16::<8>(a[1])), a[1]), order16(_mm256_sub_epi16(a[2], _mm256_slli_epi16::<8>(a[3])), a[3]))
    })
}

/// e: words = sums of even bytes per 128-bit lane, o: odd; sum the two lanes and interleave to item order.
#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
unsafe fn order16(e: __m256i, o: __m256i) -> __m256i {
    let f = |x: __m256i| _mm_add_epi16(_mm256_castsi256_si128(x), _mm256_extracti128_si256::<1>(x));
    let (e, o) = (f(e), f(o));
    _mm256_set_m128i(_mm_unpackhi_epi16(e, o), _mm_unpacklo_epi16(e, o))
}

// ---------------- integer deterministic levels ----------------
//
// A cluster's deterministic levels share one table step sigma, chosen so that the units' largest entries theta_u(e)
// (each at most 65,535, stored as a high and a low byte) sum to at most 256 IHMAX over all deterministic levels. The
// item's accumulators Hs (sum of high bytes) and Ls (sum of low bytes) run over every deterministic level:
// Theta = 256 Hs + Ls, Hs <= IHMAX, Ls <= 64 x 255. With B_l the sum of the
// units' minima and e_l the tables' error bound through level l, |sigma Theta + B_l - A| <= e_l for the real table sum
// A. Per item, from its key: Tin = ceil(Kin / sigma), Tout = floor(Kout / sigma), Kin = (t + fixed - qm - alr mr) / s,
// Kout = (t - D fixed - qm - alr mr) / s. Per level and norm code n, with X(n) = dwa pconst ntab(n) (1 + 1e-6) + ewdet:
// Rin(n) = ceil((X(n) + e_l - B_l) / sigma), Rout(n) = ceil((B_l + e_l + D X(n)) / sigma).
// IN iff Theta - Rin >= Tin; OUT iff Theta + Rout < Tout. Both imply the real-valued bound (dividing it by s > 0).
//
// Ranges. Tin and Tout are clamped to [TMIN, TMAX], so their high words lie in [-24000, 24000] and Hs - TH is exact in
// i16. Clamping is sound: raising Tin or lowering Tout only withholds decisions; lowering Tin to TMAX cannot make an
// IN, because Theta - Rin <= THETA_MAX - RIN_MIN < TMAX; raising Tout to TMIN cannot make an OUT, because
// Theta + Rout >= ROUT_MIN > TMIN. A margin outside [RIN_MIN or ROUT_MIN, RSENT) is replaced by RSENT, which never
// decides (THETA_MAX - RSENT < TMIN and RSENT > TMAX); so is the escape code 15. The rest of each compare saturates in
// the order (Hs - TH), then -/+ RH, then + (g >> 8), with g = Ls - TL -/+ RL in [-510, 16575]: a saturated word has
// magnitude at least 32,768, which g >> 8 (in [-2, 64]) cannot bring across zero.

pub const IHMAX: i64 = 8128;
/// The most units the deterministic levels may have together: Ls, the sum of their low bytes, must stay within
/// 64 x 255 for the two-word compare.
pub const DET_UNITS_MAX: usize = 64;
pub const THETA_MAX: i64 = 256 * IHMAX + 64 * 255;
pub const TMIN: i64 = -24000 * 256;
pub const TMAX: i64 = 24000 * 256 + 255;
pub const RSENT: i64 = 32767 * 256;
pub const RIN_MIN: i64 = THETA_MAX - TMAX + 1;
pub const ROUT_MIN: i64 = TMIN;

/// The units of the deterministic levels `levels`, checked against DET_UNITS_MAX.
pub fn det_units(levels: &[LevelPlan]) -> usize {
    let units = levels.iter().map(|l| l.units).sum();
    assert!(units <= DET_UNITS_MAX, "{units} deterministic units overflow the 16-bit low-byte sums; at most {DET_UNITS_MAX} fit (deterministic levels ending at {} bytes)", DET_UNITS_MAX / 2);
    units
}

/// The table step of a cluster's deterministic levels: the sum of the units' ranges (each the sum of its fields'
/// ranges, as `build_lut` finds it) over the budget 256 IHMAX, or the widest unit range over 65,535 if that is larger,
/// with margins for rounding.
pub fn int_sigma(w: &[f32], levels: &[LevelPlan], et: &ExpTab) -> f32 {
    let units = det_units(levels);
    let mut rmax = 0f64;
    let mut rsum = 0f64;
    for lp in levels {
        for part in &lp.parts {
            for fs in &part.ufields {
                let mut r = 0f64;
                for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
                    let f = &part.fields[fi as usize];
                    r += (w[f.widx as usize] as f64).abs() * (et.hi[f.eid as usize] as f64 - et.lo[f.eid as usize] as f64).abs();
                }
                rmax = rmax.max(r);
                rsum += r;
            }
        }
    }
    let budget = (256 * IHMAX - 3 * units as i64) as f64;
    ((rsum * (1.0 + 1.0 / 512.0) / budget).max(rmax * (1.0 + 1.0 / 512.0) / 65535.0) as f32).max(1e-30)
}

/// A level's margins over the norm code: in and out, each as a signed high word (low- and high-byte tables) and a low
/// byte, every table repeated in both 128-bit lanes for byte shuffles.
#[cfg(not(target_feature = "avx512f"))]
#[derive(Clone)]
pub struct RTab {
    pub inh: [[u8; 32]; 2],
    pub inl: [u8; 32],
    pub outh: [[u8; 32]; 2],
    pub outl: [u8; 32],
    pub sent: u32, // codes whose in (bit n) or out (bit 16 + n) margin is the sentinel
}

/// A level's margins over the norm code as words for word permutes: in high word, in low byte, out high word, out low
/// byte (entries 16..31 unused).
#[cfg(target_feature = "avx512f")]
#[derive(Clone)]
pub struct RTab {
    pub w: [[i16; 32]; 4],
    pub sent: u32, // codes whose in (bit n) or out (bit 16 + n) margin is the sentinel
}

/// Margins in fine steps (real values; None for the escape code), rounded up and checked against their ranges.
pub fn rtab(rin: &[Option<f64>; 16], rout: &[Option<f64>; 16]) -> RTab {
    let up = |x: f64| (x + (x.abs() + 1.0) * 1e-12).ceil();
    let (mut ri, mut ro, mut sent) = ([0i64; 16], [0i64; 16], 0u32);
    for n in 0..16 {
        ri[n] = match rin[n] {
            Some(x) if up(x) >= RIN_MIN as f64 && up(x) < RSENT as f64 => up(x) as i64,
            _ => {
                sent |= 1 << n;
                RSENT
            }
        };
        ro[n] = match rout[n] {
            Some(x) if up(x) >= ROUT_MIN as f64 && up(x) < RSENT as f64 => up(x) as i64,
            _ => {
                sent |= 1 << (16 + n);
                RSENT
            }
        };
    }
    rtab_pack(&ri, &ro, sent)
}

/// A deterministic level's margins (`rtab`) over its 15 norm codes (code 15 escapes), four codes at a time with the
/// scalar version's f64 operations: the half-width at code c, x = dw ntab[c] + ew; in (x + e - b) / sg, out
/// (b + e + d x) / sg.
#[target_feature(enable = "avx2,fma")]
#[allow(clippy::too_many_arguments)]
pub unsafe fn rtab_det(dw: f64, ntab: &[f32; 16], ew: f64, b: f64, e: f64, d: f64, sg: f64) -> RTab {
    let (mut ri, mut ro) = ([0i64; 16], [0i64; 16]);
    let mut sent = 0u32;
    let (vdw, vew, vb, ve, vd, vsg) = (_mm256_set1_pd(dw), _mm256_set1_pd(ew), _mm256_set1_pd(b), _mm256_set1_pd(e), _mm256_set1_pd(d), _mm256_set1_pd(sg));
    let (one, tiny, sign) = (_mm256_set1_pd(1.0), _mm256_set1_pd(1e-12), _mm256_set1_pd(-0.0));
    // up(x) = ceil(x + (|x| + 1) 1e-12), and whether lo <= up(x) < RSENT (false for a NaN)
    let up = |x: __m256d, lo: f64| {
        let u = _mm256_ceil_pd(_mm256_add_pd(x, _mm256_mul_pd(_mm256_add_pd(_mm256_andnot_pd(sign, x), one), tiny)));
        let ok = _mm256_and_pd(_mm256_cmp_pd::<_CMP_GE_OQ>(u, _mm256_set1_pd(lo)), _mm256_cmp_pd::<_CMP_LT_OQ>(u, _mm256_set1_pd(RSENT as f64)));
        (u, _mm256_movemask_pd(ok) as u32)
    };
    for c0 in (0..16).step_by(4) {
        let nt = _mm256_cvtps_pd(_mm_loadu_ps(ntab.as_ptr().add(c0)));
        let x = _mm256_add_pd(_mm256_mul_pd(vdw, nt), vew);
        let vin = _mm256_div_pd(_mm256_sub_pd(_mm256_add_pd(x, ve), vb), vsg);
        let vout = _mm256_div_pd(_mm256_add_pd(_mm256_add_pd(vb, ve), _mm256_mul_pd(vd, x)), vsg);
        let (ui, oki) = up(vin, RIN_MIN as f64);
        let (uo, oko) = up(vout, ROUT_MIN as f64);
        let (mut a, mut z) = ([0f64; 4], [0f64; 4]);
        _mm256_storeu_pd(a.as_mut_ptr(), ui);
        _mm256_storeu_pd(z.as_mut_ptr(), uo);
        for i in 0..4 {
            let c = c0 + i;
            // code 15 is the escape: no margin
            let (gi, go) = (c < 15 && oki >> i & 1 == 1, c < 15 && oko >> i & 1 == 1);
            ri[c] = if gi { a[i] as i64 } else { RSENT };
            ro[c] = if go { z[i] as i64 } else { RSENT };
            sent |= (!gi as u32) << c | (!go as u32) << (16 + c);
        }
    }
    rtab_pack(&ri, &ro, sent)
}

/// The margins (fine steps, RSENT for none) as `RTab` lays them out, with the codes whose margin is the sentinel.
fn rtab_pack(ri: &[i64; 16], ro: &[i64; 16], sent: u32) -> RTab {
    #[cfg(not(target_feature = "avx512f"))]
    let mut r = RTab { inh: [[0; 32]; 2], inl: [0; 32], outh: [[0; 32]; 2], outl: [0; 32], sent };
    #[cfg(target_feature = "avx512f")]
    let mut r = RTab { w: [[0; 32]; 4], sent };
    for n in 0..16 {
        let (ri, ro) = (ri[n], ro[n]);
        #[cfg(target_feature = "avx512f")]
        {
            r.w[0][n] = (ri >> 8) as i16;
            r.w[1][n] = (ri & 255) as i16;
            r.w[2][n] = (ro >> 8) as i16;
            r.w[3][n] = (ro & 255) as i16;
        }
        #[cfg(not(target_feature = "avx512f"))]
        for lane in [n, n + 16] {
            let (hi, lo) = ((ri >> 8) as i16, (ri & 255) as u8);
            r.inh[0][lane] = hi as u16 as u8;
            r.inh[1][lane] = (hi as u16 >> 8) as u8;
            r.inl[lane] = lo;
            let (hi, lo) = ((ro >> 8) as i16, (ro & 255) as u8);
            r.outh[0][lane] = hi as u16 as u8;
            r.outh[1][lane] = (hi as u16 >> 8) as u8;
            r.outl[lane] = lo;
        }
    }
    r
}

/// The integer state of the slots is stored by block of 32: six rows of 32 words, Hs, Ls, TinH, TinL, ToutH, ToutL,
/// each followed by 16 words of padding, so that a 16-word store starting anywhere in a row stays in it (`cs_int`).
pub const IROWS: usize = 6;
/// Words from one row of the integer state to the next.
pub const ISTRIDE: usize = 48;
/// Words of the integer state of one block.
pub const IBLK: usize = ISTRIDE * IROWS;
/// Position of field f of slot k in the integer state.
#[inline(always)]
pub fn ip(k: usize, f: usize) -> usize {
    (k / 32) * IBLK + f * ISTRIDE + (k & 31)
}

/// Per-item thresholds for slots 0..n (rounded up to 4; s and mr are read that far) from s and mr:
/// kin = (cin - alr mr) / s and kout = (cout - alr mr) / s, divided by sigma and rounded outward with a slack covering
/// the f64 evaluation (`mag` bounds |t| + |fixed| + |qm|).
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma")]
pub unsafe fn int_thresholds(s: &[f32], mr: &[f32], n: usize, cin: f64, cout: f64, alr: f64, mag: f64, sigma: f64, ist: &mut [i16]) {
    int_thresholds_sel::<true, true>(s, mr, n, cin, cout, alr, mag, sigma, ist)
}

/// `int_thresholds` writing the in thresholds (`IN`) and the out ones (`OUT`) only: the same values.
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma")]
pub unsafe fn int_thresholds_sel<const IN: bool, const OUT: bool>(s: &[f32], mr: &[f32], n: usize, cin: f64, cout: f64, alr: f64, mag: f64, sigma: f64, ist: &mut [i16]) {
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
        let r = _mm256_div_pd(_mm256_set1_pd(1.0), _mm256_cvtps_pd(_mm_loadu_ps(s.as_ptr().add(k))));
        let a = _mm256_mul_pd(valr, _mm256_cvtps_pd(_mm_loadu_ps(mr.as_ptr().add(k))));
        let slack = _mm256_mul_pd(_mm256_mul_pd(_mm256_add_pd(vmag, abs(a)), r), vse);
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

/// int_thresholds eight slots at a time (slots 0..n rounded up to 8; s and mr are read that far): the same f64
/// operations on each slot.
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl")]
pub unsafe fn int_thresholds(s: &[f32], mr: &[f32], n: usize, cin: f64, cout: f64, alr: f64, mag: f64, sigma: f64, ist: &mut [i16]) {
    int_thresholds_sel::<true, true>(s, mr, n, cin, cout, alr, mag, sigma, ist)
}

/// `int_thresholds` writing the in thresholds (`IN`) and the out ones (`OUT`) only: the same values.
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl")]
pub unsafe fn int_thresholds_sel<const IN: bool, const OUT: bool>(s: &[f32], mr: &[f32], n: usize, cin: f64, cout: f64, alr: f64, mag: f64, sigma: f64, ist: &mut [i16]) {
    let eps = 2f64.powi(-46);
    let (vcin, vcout, valr, vmag) = (_mm512_set1_pd(cin), _mm512_set1_pd(cout), _mm512_set1_pd(alr), _mm512_set1_pd(mag));
    let (vinv, veps, vse) = (_mm512_set1_pd(1.0 / sigma), _mm512_set1_pd(eps), _mm512_set1_pd(eps / sigma));
    let (lo, hi) = (_mm512_set1_pd(TMIN as f64), _mm512_set1_pd(TMAX as f64));
    // within [TMIN, TMAX] the high word and the low byte fit i16, so the truncating packs keep them
    let put = |v: __m512d, k: usize, f: usize, ist: &mut [i16]| {
        let v = _mm512_cvtpd_epi32(_mm512_min_pd(_mm512_max_pd(v, lo), hi));
        _mm_storeu_si128(ist.as_mut_ptr().add(ip(k, f)) as *mut _, _mm256_cvtepi32_epi16(_mm256_srai_epi32::<8>(v)));
        _mm_storeu_si128(ist.as_mut_ptr().add(ip(k, f + 1)) as *mut _, _mm256_cvtepi32_epi16(_mm256_and_si256(v, _mm256_set1_epi32(255))));
    };
    for k in (0..n).step_by(8) {
        let r = _mm512_div_pd(_mm512_set1_pd(1.0), _mm512_cvtps_pd(_mm256_loadu_ps(s.as_ptr().add(k))));
        let a = _mm512_mul_pd(valr, _mm512_cvtps_pd(_mm256_loadu_ps(mr.as_ptr().add(k))));
        let slack = _mm512_mul_pd(_mm512_mul_pd(_mm512_add_pd(vmag, _mm512_abs_pd(a)), r), vse);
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

/// The 16 i16 words looked up from a high-word table pair (low, high bytes) by the nibbles in idx (lane 0: items 0..15,
/// lane 1: items 16..31), as (items 0..15, items 16..31).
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

/// The two-word compares for 16 slots: in lanes where Theta - Rin >= Tin, out lanes where Theta + Rout < Tout (all ones).
#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
pub unsafe fn cmp2w(hs: __m256i, ls: __m256i, t: [__m256i; 4], rin: (__m256i, __m256i), rout: (__m256i, __m256i)) -> (__m256i, __m256i) {
    let d = _mm256_subs_epi16(_mm256_subs_epi16(hs, t[0]), rin.0);
    let g = _mm256_sub_epi16(_mm256_sub_epi16(ls, t[1]), rin.1);
    let vin = _mm256_adds_epi16(d, _mm256_srai_epi16::<8>(g));
    let d = _mm256_adds_epi16(_mm256_subs_epi16(hs, t[2]), rout.0);
    let g = _mm256_sub_epi16(_mm256_add_epi16(ls, rout.1), t[3]);
    let vout = _mm256_adds_epi16(d, _mm256_srai_epi16::<8>(g));
    (_mm256_cmpgt_epi16(vin, _mm256_set1_epi16(-1)), _mm256_cmpgt_epi16(_mm256_setzero_si256(), vout))
}

/// 32-bit item-order mask from 16-bit lane masks of items 0..15 and 16..31.
#[cfg(not(target_feature = "avx512f"))]
#[inline(always)]
unsafe fn mask32(a: __m256i, b: __m256i) -> u32 {
    _mm256_movemask_epi8(_mm256_permute4x64_epi64::<0xd8>(_mm256_packs_epi16(a, b))) as u32
}

/// One deterministic level of one block of 32 slots on the integer path: adds the level's sums to Hs and Ls of the
/// block's state (`ist`, its six rows) and, when `decide`, returns the (in, out) masks from its thresholds and the
/// margins by the norm code in the scalar row sp.
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma")]
pub unsafe fn int_level(codes: *const u8, lut: &LevelLut, sp: *const u8, rt: &RTab, ist: *mut i16, decide: bool, tin: bool) -> (u32, u32) {
    let (hs, ls) = (ist, ist.add(ISTRIDE));
    let mut acc = [[_mm256_setzero_si256(); 2]; 2];
    for pl in &lut.parts {
        let [(h0, h1), (l0, l1)] = sums16::<2>(codes.add(pl.g0 * 64), [lut.hi.as_ptr().add(pl.g0 * 64), lut.lo.as_ptr().add(pl.g0 * 64)], pl.groups);
        acc[0][0] = _mm256_add_epi16(acc[0][0], h0);
        acc[0][1] = _mm256_add_epi16(acc[0][1], h1);
        acc[1][0] = _mm256_add_epi16(acc[1][0], l0);
        acc[1][1] = _mm256_add_epi16(acc[1][1], l1);
    }
    let mut hv = [_mm256_setzero_si256(); 2];
    let mut lv = [_mm256_setzero_si256(); 2];
    for h in 0..2 {
        hv[h] = _mm256_add_epi16(_mm256_loadu_si256(hs.add(16 * h) as *const _), acc[0][h]);
        lv[h] = _mm256_add_epi16(_mm256_loadu_si256(ls.add(16 * h) as *const _), acc[1][h]);
        _mm256_storeu_si256(hs.add(16 * h) as *mut _, hv[h]);
        _mm256_storeu_si256(ls.add(16 * h) as *mut _, lv[h]);
    }
    if !decide {
        return (0, 0);
    }
    decide_block(hv, lv, sp, rt, ist, tin)
}

/// The (in, out) masks of a block of the integer state whose sums are hv, lv, from its thresholds and the margins by the
/// norm code in sp; without `tin`, the in test against the out thresholds (Tout <= Tin: a superset of the in lanes).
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
    let (i0, o0) = cmp2w(hv[0], lv[0], [ldt(ti, 0), ldt(ti + 1, 0), ldt(4, 0), ldt(5, 0)], (rih.0, ril.0), (roh.0, rol.0));
    let (i1, o1) = cmp2w(hv[1], lv[1], [ldt(ti, 1), ldt(ti + 1, 1), ldt(4, 1), ldt(5, 1)], (rih.1, ril.1), (roh.1, rol.1));
    (mask32(i0, i1), mask32(o0, o1))
}

/// The (in, out) masks of a block from its stored sums and every threshold (`int_level`'s, once the in thresholds are in).
#[cfg(not(target_feature = "avx512f"))]
#[target_feature(enable = "avx2,fma")]
pub unsafe fn int_decide(sp: *const u8, rt: &RTab, ist: *const i16) -> (u32, u32) {
    let ld = |f: usize, h: usize| _mm256_loadu_si256(ist.add(ISTRIDE * f + 16 * h) as *const _);
    decide_block([ld(0, 0), ld(0, 1)], [ld(1, 0), ld(1, 1)], sp, rt, ist, true)
}

/// The two-word compares for 32 slots: the slots where Theta - Rin >= Tin, and where Theta + Rout < Tout.
#[cfg(target_feature = "avx512f")]
#[inline(always)]
pub unsafe fn cmp2w(hs: __m512i, ls: __m512i, t: [__m512i; 4], rin: (__m512i, __m512i), rout: (__m512i, __m512i)) -> (u32, u32) {
    let d = _mm512_subs_epi16(_mm512_subs_epi16(hs, t[0]), rin.0);
    let g = _mm512_sub_epi16(_mm512_sub_epi16(ls, t[1]), rin.1);
    let vin = _mm512_adds_epi16(d, _mm512_srai_epi16::<8>(g));
    let d = _mm512_adds_epi16(_mm512_subs_epi16(hs, t[2]), rout.0);
    let g = _mm512_sub_epi16(_mm512_add_epi16(ls, rout.1), t[3]);
    let vout = _mm512_adds_epi16(d, _mm512_srai_epi16::<8>(g));
    (_mm512_cmpgt_epi16_mask(vin, _mm512_set1_epi16(-1)), _mm512_cmplt_epi16_mask(vout, _mm512_setzero_si512()))
}

/// int_level with the block's 32 slots in one register: the four byte lanes of a group (one unit each) accumulate
/// apart over every part and are summed once, as 16-bit sums modulo 2^16 like the parts' sums they add up to.
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl")]
pub unsafe fn int_level(codes: *const u8, lut: &LevelLut, sp: *const u8, rt: &RTab, ist: *mut i16, decide: bool, tin: bool) -> (u32, u32) {
    let m0f = _mm512_set1_epi8(0x0f);
    let z = _mm512_setzero_si512();
    // per table: even and odd bytes of the low-nibble items (0..15), then of the high-nibble items (16..31)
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
    let hv = _mm512_add_epi16(_mm512_loadu_si512(ist as *const _), order32(&acc[0]));
    let lv = _mm512_add_epi16(_mm512_loadu_si512(ist.add(ISTRIDE) as *const _), order32(&acc[1]));
    _mm512_storeu_si512(ist as *mut _, hv);
    _mm512_storeu_si512(ist.add(ISTRIDE) as *mut _, lv);
    if !decide {
        return (0, 0);
    }
    decide_block(hv, lv, sp, rt, ist, tin)
}

/// The (in, out) masks of a block of the integer state whose sums are hv, lv, from its thresholds and the margins by the
/// norm code in sp; without `tin`, the in test against the out thresholds (Tout <= Tin: a superset of the in lanes).
#[cfg(target_feature = "avx512f")]
#[inline(always)]
unsafe fn decide_block(hv: __m512i, lv: __m512i, sp: *const u8, rt: &RTab, ist: *const i16, tin: bool) -> (u32, u32) {
    let r = _mm_loadu_si128(sp as *const _);
    let m = _mm_set1_epi8(0x0f);
    let idx = _mm512_cvtepu8_epi16(_mm256_set_m128i(_mm_and_si128(_mm_srli_epi16::<4>(r), m), _mm_and_si128(r, m)));
    let lk = |t: &[i16; 32]| _mm512_permutexvar_epi16(idx, _mm512_loadu_si512(t.as_ptr() as *const _));
    let ldt = |f: usize| _mm512_loadu_si512(ist.add(ISTRIDE * f) as *const _);
    let ti = if tin { 2 } else { 4 };
    cmp2w(hv, lv, [ldt(ti), ldt(ti + 1), ldt(4), ldt(5)], (lk(&rt.w[0]), lk(&rt.w[1])), (lk(&rt.w[2]), lk(&rt.w[3])))
}

/// The (in, out) masks of a block from its stored sums and every threshold (`int_level`'s, once the in thresholds are in).
#[cfg(target_feature = "avx512f")]
#[target_feature(enable = "avx512f,avx512bw,avx512dq,avx512vl")]
pub unsafe fn int_decide(sp: *const u8, rt: &RTab, ist: *const i16) -> (u32, u32) {
    let ld = |f: usize| _mm512_loadu_si512(ist.add(ISTRIDE * f) as *const _);
    decide_block(ld(0), ld(1), sp, rt, ist, true)
}

/// The 32 word sums in item order from a table's accumulators (even and odd bytes of items 0..15, of items 16..31,
/// each summed over the four lanes).
#[cfg(target_feature = "avx512f")]
#[inline(always)]
unsafe fn order32(a: &[__m512i; 4]) -> __m512i {
    let e0 = _mm512_sub_epi16(a[0], _mm512_slli_epi16::<8>(a[1]));
    let e1 = _mm512_sub_epi16(a[2], _mm512_slli_epi16::<8>(a[3]));
    // lanes [e0, e1, o0, o1], each the sum of its four lanes
    let t1 = _mm512_add_epi16(_mm512_shuffle_i64x2::<0x44>(e0, e1), _mm512_shuffle_i64x2::<0xee>(e0, e1));
    let t2 = _mm512_add_epi16(_mm512_shuffle_i64x2::<0x44>(a[1], a[3]), _mm512_shuffle_i64x2::<0xee>(a[1], a[3]));
    let u = _mm512_add_epi16(_mm512_shuffle_i64x2::<0x88>(t1, t2), _mm512_shuffle_i64x2::<0xdd>(t1, t2));
    // [e0, e0, e1, e1] with [o0, o0, o1, o1]: items 0..7, 8..15, 16..23, 24..31
    let (e, o) = (_mm512_shuffle_i64x2::<0x50>(u, u), _mm512_shuffle_i64x2::<0xfa>(u, u));
    _mm512_mask_blend_epi64(0xcc, _mm512_unpacklo_epi16(e, o), _mm512_unpackhi_epi16(e, o))
}

#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi2")))]
const fn compress16_lut() -> [[u8; 16]; 256] {
    let mut t = [[0x80u8; 16]; 256];
    let mut m = 0;
    while m < 256 {
        let mut k = 0;
        let mut i = 0;
        while i < 8 {
            if m >> i & 1 == 1 {
                t[m][2 * k] = 2 * i as u8;
                t[m][2 * k + 1] = 2 * i as u8 + 1;
                k += 1;
            }
            i += 1;
        }
        m += 1;
    }
    t
}
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi2")))]
static C16: [[u8; 16]; 256] = compress16_lut();

/// Move the kept slots of o..o+16 (o a multiple of 16) to slots w.. of the integer state, every row (w <= o: only
/// slots already read are overwritten). Each row's kept words are stored whole from w (16 words: those past the kept
/// ones land on slots already read, or in the row's padding), and again ending at the next block's start when they
/// spill over into it (the words before it land in the padding of the row before): no copy of variable length. With
/// AVX2, and with AVX-512 without VBMI2 (whose word compresses the AVX-512 form takes).
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi2")))]
#[inline(always)]
pub unsafe fn cs_int(v: &mut [i16], w: usize, m: u16, o: usize) {
    cs_int_rows::<true>(v, w, m, o)
}

/// `cs_int` of the sums and the out thresholds, and the in thresholds when `TIN`.
#[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi2")))]
#[inline(always)]
pub unsafe fn cs_int_rows<const TIN: bool>(v: &mut [i16], w: usize, m: u16, o: usize) {
    let (m0, m1) = ((m & 255) as usize, (m >> 8) as usize);
    let (c0, n) = (m0.count_ones() as usize, m.count_ones() as usize);
    let n1 = n.min(32 - (w & 31));
    let (l0, l1) = (_mm_loadu_si128(C16[m0].as_ptr() as *const _), _mm_loadu_si128(C16[m1].as_ptr() as *const _));
    debug_assert!(ip(w, IROWS - 1) + 16 <= v.len() && ip(o, IROWS - 1) + 16 <= v.len());
    let p = v.as_mut_ptr();
    for f in 0..IROWS {
        if !TIN && (f == 2 || f == 3) {
            continue;
        }
        let x = _mm256_loadu_si256(p.add(ip(o, f)) as *const _);
        let a = _mm_shuffle_epi8(_mm256_castsi256_si128(x), l0);
        let b = _mm_shuffle_epi8(_mm256_extracti128_si256::<1>(x), l1);
        let d = p.add(ip(w, f));
        _mm_storeu_si128(d as *mut _, a);
        _mm_storeu_si128(d.add(c0) as *mut _, b);
        if n > n1 {
            let d = p.add(ip(w + n1, f) - n1);
            _mm_storeu_si128(d as *mut _, a);
            _mm_storeu_si128(d.add(c0) as *mut _, b);
        }
    }
}

/// cs_int with word compresses and masked stores: the first kept slots up to the end of w's block, the rest from the
/// start of the next.
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vbmi2"))]
#[inline(always)]
pub unsafe fn cs_int(v: &mut [i16], w: usize, m: u16, o: usize) {
    cs_int_rows::<true>(v, w, m, o)
}

/// `cs_int` of the sums and the out thresholds, and the in thresholds when `TIN`.
#[cfg(all(target_feature = "avx512f", target_feature = "avx512vbmi2"))]
#[inline(always)]
pub unsafe fn cs_int_rows<const TIN: bool>(v: &mut [i16], w: usize, m: u16, o: usize) {
    let n = m.count_ones();
    let n1 = n.min(32 - (w & 31) as u32);
    // the kept slots that go to w's block, and the rest
    let ma = _pdep_u32((1u32 << n1) - 1, m as u32) as u16;
    let mb = m & !ma;
    let (sa, sb) = (((1u32 << n1) - 1) as u16, ((1u32 << (n - n1)) - 1) as u16);
    for f in 0..IROWS {
        if !TIN && (f == 2 || f == 3) {
            continue;
        }
        let x = _mm256_loadu_si256(v.as_ptr().add(ip(o, f)) as *const _);
        _mm256_mask_storeu_epi16(v.as_mut_ptr().add(ip(w, f)), sa, _mm256_maskz_compress_epi16(ma, x));
        if mb != 0 {
            _mm256_mask_storeu_epi16(v.as_mut_ptr().add(ip(w + n1 as usize, f)), sb, _mm256_maskz_compress_epi16(mb, x));
        }
    }
}

/// Nibble of every lane of a scalar row (lanes 0..15 low nibbles, 16..31 high nibbles) as i32.
#[inline(always)]
pub unsafe fn row_nibbles(p: *const u8) -> (__m512i, __m512i) {
    let v = _mm512_cvtepu8_epi32(_mm_loadu_si128(p as *const _));
    (_mm512_and_si512(v, _mm512_set1_epi32(15)), _mm512_srli_epi32(v, 4))
}

// ---------------- tables per (group, level) and the per-cluster combine ----------------
//
// A cluster's weights are w = wq - alpha wm (wq per query and group, wm the centre's, per cluster), and a unit's table
// is linear in the weights: tau_u(e) = Tq_u(e) - alpha tau^m_u(e). Tq is built in f32 once per (query, group, level);
// tau^m is stored per (cluster, level) as 16-bit entries theta^m on a step sigma_m per part, shifted to a minimum of 0:
// |sigma_m theta^m_u(e) + lo^m_u - tau^m_u(e)| summed over a part's units is at most err_m. The combine quantises
// v_u(e) = Tq_u(e) - alpha sigma_m theta^m_u(e) on the cluster's step sigma_c from mu_u, a lower bound of v_u known
// without reading the entries: theta_u(e) = round((v_u(e) - mu_u) / sigma_c), so that the table value is
// sigma_c theta_u(e) + mu_u - alpha lo^m_u, and the part's offset is the sum of mu_u - alpha lo^m_u.

/// The f32 tables of the query weights of one (group, level): per unit 16 entries, their extremes, and per part the
/// bound on the f32 build error (summed over the part's units).
#[derive(Default)]
pub struct GTab {
    pub t: Vec<[f32; 16]>,
    pub tmin: Vec<f32>,
    pub tmax: Vec<f32>,
    pub err: Vec<f64>,
}

/// The centre's tables of one (cluster, level): per unit 16 entries theta^m and their largest, and per part the step,
/// the sum of the units' minima lo^m and the error bound.
#[derive(Default, Clone)]
pub struct CTab {
    pub th: Vec<[u16; 16]>,
    pub tmax: Vec<u16>,
    pub step: Vec<f32>,
    pub off: Vec<f64>,
    pub err: Vec<f64>,
}

/// f32 tables of weights w over a level's units.
#[target_feature(enable = "avx2,fma")]
pub unsafe fn group_tab(w: &[f32], lp: &LevelPlan, et: &ExpTab) -> GTab {
    let nunits: usize = lp.parts.iter().map(|p| p.units()).sum();
    let mut g = GTab { t: Vec::with_capacity(nunits), tmin: Vec::with_capacity(nunits + 8), tmax: Vec::with_capacity(nunits + 8), err: Vec::with_capacity(lp.parts.len()) };
    // each unit's 16 entries written in place
    let tp = g.t.as_mut_ptr() as *mut f32;
    let mut u = 0;
    for part in &lp.parts {
        let mut sabs = 0f64;
        for fs in &part.ufields {
            let mut t = _mm512_setzero_ps();
            for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
                let f = part.fields.get_unchecked(fi as usize);
                let w = *w.get_unchecked(f.widx as usize);
                let e = f.eid as usize;
                t = _mm512_fmadd_ps(_mm512_set1_ps(w), _mm512_loadu_ps(et.e.get_unchecked(e).as_ptr()), t);
                // |w| max(|hi|, |lo|): the codebook's largest magnitude, found once (ExpTab::amax)
                sabs += w.abs() as f64 * *et.amax.get_unchecked(e) as f64;
            }
            _mm512_storeu_ps(tp.add(16 * u), t);
            u += 1;
        }
        // each entry: at most 4 fields, a rounded product and sum each
        g.err.push(8.0 * U32 * sabs * (1.0 + 1e-6));
    }
    g.t.set_len(u);
    // the units' extremes, eight at a time
    let nu = g.t.len();
    g.tmin.resize(nu + 8, 0.0);
    g.tmax.resize(nu + 8, 0.0);
    let mut u0 = 0;
    while u0 < nu {
        let mut mn = [_mm256_setzero_ps(); 8];
        let mut mx = [_mm256_setzero_ps(); 8];
        for i in 0..8 {
            let p = g.t.get_unchecked((u0 + i).min(nu - 1)).as_ptr();
            let (a, b) = (_mm256_loadu_ps(p), _mm256_loadu_ps(p.add(8)));
            mn[i] = _mm256_min_ps(a, b);
            mx[i] = _mm256_max_ps(a, b);
        }
        _mm256_storeu_ps(g.tmin.as_mut_ptr().add(u0), reduce8::<false>(&mn));
        _mm256_storeu_ps(g.tmax.as_mut_ptr().add(u0), reduce8::<true>(&mx));
        u0 += 8;
    }
    g.tmin.truncate(nu);
    g.tmax.truncate(nu);
    g
}

/// The centre's tables of one (cluster, level) from its weights wm, as build_lut quantises them (16-bit).
pub fn centre_tab(wm: &[f32], lp: &LevelPlan, et: &ExpTab) -> CTab {
    let mut lut = LevelLut::default();
    unsafe { build_lut(wm, lp, et, None, &mut lut) };
    let mut c = CTab::default();
    for pl in &lut.parts {
        c.step.push(pl.scale);
        c.off.push(pl.off as f64);
        c.err.push(pl.err as f64);
        for u in 0..pl.groups * 4 {
            let gl = (pl.g0 + u / 4) * 64 + (u % 4) * 16;
            let th: [u16; 16] = core::array::from_fn(|e| (lut.hi[gl + e] as u16) << 8 | lut.lo[gl + e] as u16);
            c.tmax.push(*th.iter().max().unwrap());
            c.th.push(th);
        }
    }
    c
}

/// A unit's combined values v = Tq - alpha sigma_m theta^m in f32 (entries 0..7, 8..15) and their extremes (the
/// reference of `combine_lut`'s and `det_ext`'s eight at a time).
#[cfg(test)]
#[inline(always)]
pub unsafe fn unit_v(gt: &GTab, ct: &CTab, u: usize, am: __m256) -> (__m256, __m256, f32, f32) {
    let tq = gt.t.get_unchecked(u).as_ptr();
    let tm = _mm256_loadu_si256(ct.th.get_unchecked(u).as_ptr() as *const _);
    let m0 = _mm256_cvtepi32_ps(_mm256_cvtepu16_epi32(_mm256_castsi256_si128(tm)));
    let m1 = _mm256_cvtepi32_ps(_mm256_cvtepu16_epi32(_mm256_extracti128_si256::<1>(tm)));
    let v0 = _mm256_fnmadd_ps(m0, am, _mm256_loadu_ps(tq));
    let v1 = _mm256_fnmadd_ps(m1, am, _mm256_loadu_ps(tq.add(8)));
    let hred = |x: __m256, f: &dyn Fn(__m128, __m128) -> __m128| {
        let a = f(_mm256_castps256_ps128(x), _mm256_extractf128_ps::<1>(x));
        let b = f(a, _mm_movehl_ps(a, a));
        _mm_cvtss_f32(f(b, _mm_shuffle_ps::<1>(b, b)))
    };
    let lo = hred(_mm256_min_ps(v0, v1), &|a, b| _mm_min_ps(a, b));
    let hi = hred(_mm256_max_ps(v0, v1), &|a, b| _mm_max_ps(a, b));
    (v0, v1, lo, hi)
}

/// Lane u of the result: the smallest (MAX: largest) of the 8 lanes of x[u].
#[inline(always)]
unsafe fn reduce8<const MAX: bool>(x: &[__m256; 8]) -> __m256 {
    let f = |a: __m256, b: __m256| if MAX { _mm256_max_ps(a, b) } else { _mm256_min_ps(a, b) };
    let t01 = f(_mm256_unpacklo_ps(x[0], x[1]), _mm256_unpackhi_ps(x[0], x[1]));
    let t23 = f(_mm256_unpacklo_ps(x[2], x[3]), _mm256_unpackhi_ps(x[2], x[3]));
    let t45 = f(_mm256_unpacklo_ps(x[4], x[5]), _mm256_unpackhi_ps(x[4], x[5]));
    let t67 = f(_mm256_unpacklo_ps(x[6], x[7]), _mm256_unpackhi_ps(x[6], x[7]));
    let u03 = f(_mm256_shuffle_ps::<0x44>(t01, t23), _mm256_shuffle_ps::<0xee>(t01, t23));
    let u47 = f(_mm256_shuffle_ps::<0x44>(t45, t67), _mm256_shuffle_ps::<0xee>(t45, t67));
    f(_mm256_permute2f128_ps::<0x20>(u03, u47), _mm256_permute2f128_ps::<0x31>(u03, u47))
}

/// The cluster's level tables from the group's f32 tables and the centre's stored ones, with `step` (the integer
/// deterministic levels) or a step per part. Writes the same LevelLut as build_lut. Each unit is shifted by mu_u, the
/// smallest of its computed values, so its entries run from 0. The units' extremes are reduced eight at a time; the
/// tables equal combine_lut_unitwise's. `div`: the error terms divided by the step, as before item 7's reciprocal (the
/// timing arm `opts::RCP_OFF`; the same tables, the bounds within 2^-52 relative).
#[target_feature(enable = "avx2,fma")]
pub unsafe fn combine_lut(gt: &GTab, ct: &CTab, lp: &LevelPlan, alpha: f32, step: Option<f32>, div: bool, out: &mut LevelLut) {
    lut_room(lp, out);
    // the units' extremes, eight at a time, a part at a time (on the stack unless a part is long: then in the
    // table's own scratch, kept with its storage)
    let maxu = lp.parts.iter().map(|p| p.units()).max().unwrap_or(0) + 8;
    let (mut ls, mut hs) = ([0f32; 136], [0f32; 136]);
    let mut ext = std::mem::take(&mut out.ext);
    let (los, his): (&mut [f32], &mut [f32]) = if maxu <= 136 {
        (&mut ls, &mut hs)
    } else {
        if ext.len() < 2 * maxu {
            ext.resize(2 * maxu, 0f32);
        }
        ext.split_at_mut(maxu)
    };
    let (mut g0, mut u0) = (0, 0);
    for (p, part) in lp.parts.iter().enumerate() {
        let nu = part.units();
        let rmax = part_ext(gt, ct, u0, nu, _mm256_set1_ps(alpha * ct.step[p]), los, his);
        if div {
            part_quant::<true>(gt, ct, p, part.j, u0, g0, nu, alpha, step, rmax, los, his, out);
        } else {
            part_quant::<false>(gt, ct, p, part.j, u0, g0, nu, alpha, step, rmax, los, his, out);
        }
        g0 += nu / 4;
        u0 += nu;
    }
    out.ext = ext;
}

/// The cheap opening's tables of a (query, group, level) (`v2::cheap`): `combine_lut` at alpha = 0, which reads no
/// value of the centre's table `ct` it is given (the products with it are by 0: Proposition C2), so any cluster's of
/// the group serves. A randomised part's value is then corrected per row by one fused operation, fl32(P^g - alpha b^_P)
/// (Proposition C5), whose rounding, 2^-23 P^g_max with P^g_max = |off| + step sum_u theta_max_u, is added to that
/// part's bound here; the cluster's share, 3 2^-24 |alpha| A_P, is added by the reader.
#[target_feature(enable = "avx2,fma")]
pub unsafe fn group_lut(gt: &GTab, ct: &CTab, lp: &LevelPlan, step: Option<f32>, div: bool, out: &mut LevelLut) {
    combine_lut(gt, ct, lp, 0.0, step, div, out);
    for pl in out.parts.iter_mut().filter(|p| p.j.is_some()) {
        let mut tsum = 0f64;
        for gu in pl.g0..pl.g0 + pl.groups {
            for k in 0..4 {
                let b = gu * 64 + k * 16;
                tsum += (0..16).map(|e| (out.hi[b + e] as u32) << 8 | out.lo[b + e] as u32).max().unwrap() as f64;
            }
        }
        let pmax = (pl.off as f64).abs() + pl.scale as f64 * tsum;
        let e = (pl.err as f64 + 2.0 * U32 * pmax) * (1.0 + 1e-6);
        let ef = e as f32;
        pl.err = if (ef as f64) < e { f32::from_bits(ef.to_bits() + 1) } else { ef };
    }
}

/// The group's integer step sigma^g at alpha = 0 (`CQ2::enable_int`'s rule on the group's tables alone) from the
/// deterministic levels' f32 group tables; `cts` any cluster's centre tables of the group (read times 0).
#[target_feature(enable = "avx2,fma")]
pub unsafe fn group_sigma(gts: &[&GTab], cts: &[CTab], levels: &[LevelPlan]) -> f32 {
    let units = det_units(levels);
    let (mut lo, mut hi) = ([0f32; DET_UNITS_MAX + 8], [0f32; DET_UNITS_MAX + 8]);
    let (s, m) = det_ext(gts, cts, levels, 0.0, &mut lo, &mut hi);
    let budget = (256 * IHMAX - 3 * units as i64) as f64;
    ((s * (1.0 + 1.0 / 512.0) / budget).max(m * (1.0 + 1.0 / 512.0) / 65533.0) as f32).max(1e-30)
}

/// combine_lut on the integer deterministic levels' common `step`, with every unit's extremes given in unit order
/// (`det_ext`, which finds them as combine_lut does): its second pass alone, the same tables.
#[target_feature(enable = "avx2,fma")]
pub unsafe fn combine_lut_ext(gt: &GTab, ct: &CTab, lp: &LevelPlan, alpha: f32, step: f32, los: &[f32], his: &[f32], div: bool, out: &mut LevelLut) {
    lut_room(lp, out);
    let (mut g0, mut u0) = (0, 0);
    for (p, part) in lp.parts.iter().enumerate() {
        let nu = part.units();
        let (l, h) = (&los[u0..u0 + nu], &his[u0..u0 + nu]);
        if div {
            part_quant::<true>(gt, ct, p, part.j, u0, g0, nu, alpha, Some(step), 0.0, l, h, out);
        } else {
            part_quant::<false>(gt, ct, p, part.j, u0, g0, nu, alpha, Some(step), 0.0, l, h, out);
        }
        g0 += nu / 4;
        u0 += nu;
    }
}

/// The deterministic levels' extremes of every combined unit (each level's units in order, then the next level's),
/// found as combine_lut finds them (`part_ext`), into lo and hi (room for the units and 8 more), and the sum and the
/// largest of the units' ranges, for the integer step.
#[target_feature(enable = "avx2,fma")]
pub unsafe fn det_ext(gts: &[&GTab], cts: &[CTab], levels: &[LevelPlan], alpha: f32, lo: &mut [f32], hi: &mut [f32]) -> (f64, f64) {
    let (mut s, mut m) = (0f64, 0f64);
    let mut base = 0;
    for ((gt, ct), lp) in gts.iter().zip(cts).zip(levels) {
        let mut u0 = 0;
        for (p, part) in lp.parts.iter().enumerate() {
            let nu = part.units();
            part_ext(gt, ct, u0, nu, _mm256_set1_ps(alpha * ct.step[p]), &mut lo[base + u0..], &mut hi[base + u0..]);
            for k in base + u0..base + u0 + nu {
                let r = (hi[k] - lo[k]) as f64;
                s += r;
                m = m.max(r);
            }
            u0 += nu;
        }
        base += lp.units;
    }
    (s, m)
}

/// A level's table storage cleared and sized for its units.
#[inline(always)]
fn lut_room(lp: &LevelPlan, out: &mut LevelLut) {
    out.qsum = 0.0;
    out.parts.clear();
    out.hi.clear();
    out.lo.clear();
    out.hi.resize(lp.units * 16, 0);
    out.lo.resize(lp.units * 16, 0);
}

/// combine_lut's first pass over one part (units u0..u0 + nu, `am` alpha times the part's centre step): each unit's
/// smallest and largest combined value v = Tq - am theta^m into los/his[0..nu] (eight units at a time, so up to 7
/// entries past nu are written too), and the largest range.
#[inline(always)]
unsafe fn part_ext(gt: &GTab, ct: &CTab, u0: usize, nu: usize, am: __m256, los: &mut [f32], his: &mut [f32]) -> f32 {
    debug_assert!(los.len() >= (nu + 7) / 8 * 8 && his.len() >= (nu + 7) / 8 * 8);
    let mut rmaxv = _mm256_setzero_ps();
    let mut k0 = 0;
    while k0 < nu {
        let mut mn = [_mm256_setzero_ps(); 8];
        let mut mx = [_mm256_setzero_ps(); 8];
        for i in 0..8 {
            // past the part's units, repeat its last one
            let u = u0 + (k0 + i).min(nu - 1);
            let tq = gt.t.get_unchecked(u).as_ptr();
            let tm = _mm256_loadu_si256(ct.th.get_unchecked(u).as_ptr() as *const _);
            let m0 = _mm256_cvtepi32_ps(_mm256_cvtepu16_epi32(_mm256_castsi256_si128(tm)));
            let m1 = _mm256_cvtepi32_ps(_mm256_cvtepu16_epi32(_mm256_extracti128_si256::<1>(tm)));
            let v0 = _mm256_fnmadd_ps(m0, am, _mm256_loadu_ps(tq));
            let v1 = _mm256_fnmadd_ps(m1, am, _mm256_loadu_ps(tq.add(8)));
            mn[i] = _mm256_min_ps(v0, v1);
            mx[i] = _mm256_max_ps(v0, v1);
        }
        let lo = reduce8::<false>(&mn);
        let hi = reduce8::<true>(&mx);
        _mm256_storeu_ps(los.as_mut_ptr().add(k0), lo);
        _mm256_storeu_ps(his.as_mut_ptr().add(k0), hi);
        rmaxv = _mm256_max_ps(rmaxv, _mm256_sub_ps(hi, lo));
        k0 += 8;
    }
    let rmax = reduce8::<true>(&[rmaxv; 8]);
    _mm_cvtss_f32(_mm256_castps256_ps128(rmax))
}

/// combine_lut's second pass over part p (units u0..u0 + nu, groups from g0, its units' extremes in los/his[0..nu]
/// and the largest range `rmax`, read without a common `step`): the part's tables, offset, step and error bound. The
/// error terms' x / sc are x (1 / sc) (`DIV`: divided, as before item 7): within 2^-52 relative of the quotient, which
/// qsum's 1e-6 margin and ey's 4 U32 factor absorb, so both stay upper bounds; the tables use the f32 1 / sc as before.
#[inline(always)]
#[allow(clippy::too_many_arguments)]
unsafe fn part_quant<const DIV: bool>(gt: &GTab, ct: &CTab, p: usize, j: Option<usize>, u0: usize, g0: usize, nu: usize, alpha: f32, step: Option<f32>, rmax: f32, los: &[f32], his: &[f32], out: &mut LevelLut) {
    debug_assert!(nu % 4 == 0);
    let sm = ct.step[p];
    let am = _mm256_set1_ps(alpha * sm);
    let sc = match step {
        Some(s) => s,
        None => (rmax / 65533.0).max(1e-30),
    };
    let inv = 1.0 / sc;
    let a = _mm256_set1_ps(inv);
    let (mut off, mut ey) = (0f64, 0f64);
    let asm = (alpha as f64 * sm as f64).abs();
    // each unit's terms of the error bound (and of qsum), four units at a time (a part has a multiple of 4 units,
    // `Part::pack`) with the f64 operations of `combine_lut_unitwise`'s scalar form, summed in unit order
    let (mut eyt, mut qst) = ([0f64; 4], [0f64; 4]);
    let (vasm, vsc, c4, c3, q6, one) = (_mm256_set1_pd(asm), _mm256_set1_pd(sc as f64), _mm256_set1_pd(4.0 * U32), _mm256_set1_pd(3.0 * U32 * 65536.0), _mm256_set1_pd(1.0 + 1e-6), _mm256_set1_pd(1.0));
    let vinv = _mm256_set1_pd(1.0 / sc as f64);
    let absf = _mm_castsi128_ps(_mm_set1_epi32(0x7fff_ffff));
    for k in 0..nu {
        let u = u0 + k;
        let tq = gt.t.get_unchecked(u).as_ptr();
        let tm = _mm256_loadu_si256(ct.th.get_unchecked(u).as_ptr() as *const _);
        let m0 = _mm256_cvtepi32_ps(_mm256_cvtepu16_epi32(_mm256_castsi256_si128(tm)));
        let m1 = _mm256_cvtepi32_ps(_mm256_cvtepu16_epi32(_mm256_extracti128_si256::<1>(tm)));
        let v0 = _mm256_fnmadd_ps(m0, am, _mm256_loadu_ps(tq));
        let v1 = _mm256_fnmadd_ps(m1, am, _mm256_loadu_ps(tq.add(8)));
        let lo = *los.get_unchecked(k);
        off += lo as f64;
        if k % 4 == 0 {
            // f32 error of v (the product alpha sigma_m theta^m and the fused subtraction) and of (v - mu) / sc, in
            // steps: (max(|tmin|, |tmax|) + asm theta^m_max + max(|lo|, |hi|)) / sc
            let (l4, h4) = (_mm_loadu_ps(los.as_ptr().add(k)), _mm_loadu_ps(his.as_ptr().add(k)));
            let gm = _mm_max_ps(_mm_and_ps(_mm_loadu_ps(gt.tmin.as_ptr().add(u)), absf), _mm_and_ps(_mm_loadu_ps(gt.tmax.as_ptr().add(u)), absf));
            let cm = _mm256_cvtepi32_pd(_mm_cvtepu16_epi32(_mm_loadl_epi64(ct.tmax.as_ptr().add(u) as *const _)));
            let lm = _mm_max_ps(_mm_and_ps(l4, absf), _mm_and_ps(h4, absf));
            let m = _mm256_add_pd(_mm256_add_pd(_mm256_cvtps_pd(gm), _mm256_mul_pd(vasm, cm)), _mm256_cvtps_pd(lm));
            let mag = if DIV { _mm256_div_pd(m, vsc) } else { _mm256_mul_pd(m, vinv) };
            _mm256_storeu_pd(eyt.as_mut_ptr(), _mm256_add_pd(_mm256_mul_pd(c4, mag), c3));
            if step.is_some() {
                let r = _mm256_cvtps_pd(_mm_sub_ps(h4, l4));
                let r = if DIV { _mm256_div_pd(r, vsc) } else { _mm256_mul_pd(r, vinv) };
                let q = _mm256_add_pd(_mm256_ceil_pd(_mm256_mul_pd(r, q6)), one);
                _mm256_storeu_pd(qst.as_mut_ptr(), q);
            }
        }
        if step.is_some() {
            out.qsum += qst[k % 4];
        }
        ey += eyt[k % 4];
        let mu = _mm256_set1_ps(lo);
        let y0 = _mm256_mul_ps(_mm256_sub_ps(v0, mu), a);
        let y1 = _mm256_mul_ps(_mm256_sub_ps(v1, mu), a);
        // to u16 (saturating; the step keeps every value within 0..65535), then high and low bytes
        let v = _mm256_permute4x64_epi64::<0xd8>(_mm256_packus_epi32(_mm256_cvtps_epi32(y0), _mm256_cvtps_epi32(y1)));
        let hl = _mm256_permute4x64_epi64::<0xd8>(_mm256_packus_epi16(_mm256_srli_epi16::<8>(v), _mm256_and_si256(v, _mm256_set1_epi16(255))));
        let gl = (g0 + k / 4) * 64 + (k % 4) * 16;
        _mm_storeu_si128(out.hi.as_mut_ptr().add(gl) as *mut _, _mm256_castsi256_si128(hl));
        _mm_storeu_si128(out.lo.as_mut_ptr().add(gl) as *mut _, _mm256_extracti128_si256::<1>(hl));
    }
    off -= alpha as f64 * ct.off[p];
    let err = gt.err[p] + (alpha as f64).abs() * ct.err[p] + sc as f64 * (nu as f64 * 0.5 * (1.0 + 1e-6) + ey) + 4.0 * U32 * off.abs() + 1e-30;
    out.parts.push(PartLut { j, g0, groups: nu / 4, off: off as f32, scale: sc, err: err as f32 });
}

/// combine_lut one unit at a time (each unit's extremes by its own horizontal reduction); kept as its reference.
#[cfg(test)]
/// The cluster's level tables from the group's f32 tables and the centre's stored ones, with `step` (the integer
/// deterministic levels) or a step per part. Writes the same LevelLut as build_lut. Each unit is shifted by mu_u, the
/// smallest of its computed values, so its entries run from 0.
#[target_feature(enable = "avx2,fma")]
pub unsafe fn combine_lut_unitwise(gt: &GTab, ct: &CTab, lp: &LevelPlan, alpha: f32, step: Option<f32>, out: &mut LevelLut) {
    out.qsum = 0.0;
    out.parts.clear();
    out.hi.clear();
    out.lo.clear();
    out.hi.resize(lp.units * 16, 0);
    out.lo.resize(lp.units * 16, 0);
    let mut g0 = 0;
    let mut u0 = 0;
    let mut vs: Vec<(__m256, __m256, f32, f32)> = Vec::with_capacity(64);
    for (p, part) in lp.parts.iter().enumerate() {
        let nu = part.units();
        let sm = ct.step[p];
        let am = _mm256_set1_ps(alpha * sm);
        vs.clear();
        let mut rmax = 0f32;
        for u in u0..u0 + nu {
            let x = unit_v(gt, ct, u, am);
            rmax = rmax.max(x.3 - x.2);
            vs.push(x);
        }
        let sc = match step {
            Some(s) => s,
            None => (rmax / 65533.0).max(1e-30),
        };
        let inv = 1.0 / sc;
        let a = _mm256_set1_ps(inv);
        let (mut off, mut ey) = (0f64, 0f64);
        let asm = (alpha as f64 * sm as f64).abs();
        let inv64 = 1.0 / sc as f64;
        for (k, u) in (u0..u0 + nu).enumerate() {
            let (v0, v1, lo, hi) = vs[k];
            off += lo as f64;
            if step.is_some() {
                out.qsum += ((hi - lo) as f64 * inv64 * (1.0 + 1e-6)).ceil() + 1.0;
            }
            // f32 error of v (the product alpha sigma_m theta^m and the fused subtraction) and of (v - mu) / sc, in steps
            let mag = (gt.tmin[u].abs().max(gt.tmax[u].abs()) as f64 + asm * ct.tmax[u] as f64 + (lo.abs().max(hi.abs())) as f64) * inv64;
            ey += 4.0 * U32 * mag + 3.0 * U32 * 65536.0;
            let mu = _mm256_set1_ps(lo);
            let y0 = _mm256_mul_ps(_mm256_sub_ps(v0, mu), a);
            let y1 = _mm256_mul_ps(_mm256_sub_ps(v1, mu), a);
            // to u16 (saturating; the step keeps every value within 0..65535), then high and low bytes
            let v = _mm256_permute4x64_epi64::<0xd8>(_mm256_packus_epi32(_mm256_cvtps_epi32(y0), _mm256_cvtps_epi32(y1)));
            let hl = _mm256_permute4x64_epi64::<0xd8>(_mm256_packus_epi16(_mm256_srli_epi16::<8>(v), _mm256_and_si256(v, _mm256_set1_epi16(255))));
            let gl = (g0 + k / 4) * 64 + (k % 4) * 16;
            _mm_storeu_si128(out.hi.as_mut_ptr().add(gl) as *mut _, _mm256_castsi256_si128(hl));
            _mm_storeu_si128(out.lo.as_mut_ptr().add(gl) as *mut _, _mm256_extracti128_si256::<1>(hl));
        }
        off -= alpha as f64 * ct.off[p];
        let err = gt.err[p] + (alpha as f64).abs() * ct.err[p] + sc as f64 * (nu as f64 * 0.5 * (1.0 + 1e-6) + ey) + 4.0 * U32 * off.abs() + 1e-30;
        out.parts.push(PartLut { j: part.j, g0, groups: nu / 4, off: off as f32, scale: sc, err: err as f32 });
        g0 += nu / 4;
        u0 += nu;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn nib(buf: &[u8], row: usize, item: usize) -> u8 {
        let b = buf[row * 16 + item % 16];
        if item < 16 { b & 15 } else { b >> 4 }
    }

    /// The two-word compares against i64 arithmetic over the full ranges, Ls up to DET_UNITS_MAX units of 255, with the
    /// extremes over-sampled; thresholds beyond the clamp must never give a decision the true threshold would not.
    #[test]
    fn two_word_compare_matches_i64() {
        let mut x = 0x9E3779B97F4A7C15u64;
        let mut rnd = |lo: i64, hi: i64| {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            match x % 8 {
                0 => lo,
                1 => hi,
                2 => lo + (x >> 8) as i64 % 3,
                3 => hi - (x >> 8) as i64 % 3,
                _ => lo + ((x >> 8) % (hi - lo + 1) as u64) as i64,
            }
        };
        let split = |v: i64| ((v >> 8) as i16, (v & 255) as i16);
        let mut wrong = 0;
        for _ in 0..200_000 {
            let mut hs = [0i16; 16];
            let mut ls = [0i16; 16];
            let mut t = [[0i16; 16]; 4];
            let mut rr = [[0i16; 16]; 4];
            let mut want = [(false, false); 16];
            for i in 0..16 {
                let (h, l) = (rnd(0, IHMAX), rnd(0, DET_UNITS_MAX as i64 * 255));
                hs[i] = h as i16;
                ls[i] = l as i16;
                let theta = 256 * h + l;
                // true thresholds may lie far outside the clamp
                let (tin, tout) = (rnd(-3 * THETA_MAX - TMAX, 3 * TMAX), rnd(-3 * TMAX, 3 * TMAX));
                let rin = if rnd(0, 4) == 0 { RSENT } else { rnd(RIN_MIN, RSENT - 1) };
                let rout = if rnd(0, 6) == 0 { RSENT } else { rnd(ROUT_MIN, RSENT - 1) };
                let ci = split(tin.clamp(TMIN, TMAX));
                let co = split(tout.clamp(TMIN, TMAX));
                (t[0][i], t[1][i], t[2][i], t[3][i]) = (ci.0, ci.1, co.0, co.1);
                let (a, b) = split(rin);
                (rr[0][i], rr[1][i]) = (a, b);
                let (a, b) = split(rout);
                (rr[2][i], rr[3][i]) = (a, b);
                let tin_c = tin.clamp(TMIN, TMAX);
                let tout_c = tout.clamp(TMIN, TMAX);
                let got = (theta - rin >= tin_c && rin != RSENT, theta + rout < tout_c && rout != RSENT);
                // the clamped decision must be implied by the true one, and equal the exact clamped arithmetic
                assert!(!got.0 || theta - rin >= tin, "clamped IN not implied");
                assert!(!got.1 || theta + rout < tout, "clamped OUT not implied");
                assert!(!(rin == RSENT && theta - rin >= tin_c) && !(rout == RSENT && theta + rout < tout_c), "sentinel decided");
                want[i] = got;
            }
            #[cfg(not(target_feature = "avx512f"))]
            let (gi, go) = {
                let ld = |a: &[i16; 16]| unsafe { _mm256_loadu_si256(a.as_ptr() as *const _) };
                let (mi, mo) = unsafe { cmp2w(ld(&hs), ld(&ls), [ld(&t[0]), ld(&t[1]), ld(&t[2]), ld(&t[3])], (ld(&rr[0]), ld(&rr[1])), (ld(&rr[2]), ld(&rr[3]))) };
                let (mut gi, mut go) = ([0i16; 16], [0i16; 16]);
                unsafe {
                    _mm256_storeu_si256(gi.as_mut_ptr() as *mut _, mi);
                    _mm256_storeu_si256(go.as_mut_ptr() as *mut _, mo);
                }
                (gi, go)
            };
            // the 16 cases in both halves of the 32 lanes
            #[cfg(target_feature = "avx512f")]
            let (gi, go) = {
                let ld = |a: &[i16; 16]| unsafe { _mm512_broadcast_i64x4(_mm256_loadu_si256(a.as_ptr() as *const _)) };
                let (mi, mo) = unsafe { cmp2w(ld(&hs), ld(&ls), [ld(&t[0]), ld(&t[1]), ld(&t[2]), ld(&t[3])], (ld(&rr[0]), ld(&rr[1])), (ld(&rr[2]), ld(&rr[3]))) };
                assert!(mi >> 16 == mi & 0xffff && mo >> 16 == mo & 0xffff);
                (core::array::from_fn::<i16, 16, _>(|i| (mi >> i & 1) as i16), core::array::from_fn::<i16, 16, _>(|i| (mo >> i & 1) as i16))
            };
            for i in 0..16 {
                if (gi[i] != 0, go[i] != 0) != want[i] {
                    wrong += 1;
                }
            }
        }
        assert_eq!(wrong, 0);
    }

    /// int_level against i64 arithmetic: the sums added to Hs and Ls over two parts, and the decisions from the clamped
    /// thresholds and the margins by norm code (the escape code's is the sentinel); without `decide` the sums alone;
    /// with the in thresholds left out (`tin` false, the lazy path), the in test against the out thresholds, and then,
    /// once the block's in thresholds are in, `int_decide` on the stored sums gives the decisions `tin` does.
    #[test]
    fn int_level_matches_scalar() {
        let mut x = 0x2545F4914F6CDD1Du64;
        let mut rnd = |n: u64| {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            x % n
        };
        let up = |x: f64| (x + (x.abs() + 1.0) * 1e-12).ceil();
        let (g0, g1) = (3usize, 2usize);
        for _ in 0..2000 {
            let codes: Vec<u8> = (0..(g0 + g1) * 64).map(|_| rnd(256) as u8).collect();
            let parts = vec![PartLut { j: None, g0: 0, groups: g0, ..Default::default() }, PartLut { j: None, g0, groups: g1, ..Default::default() }];
            let lut = LevelLut { parts, hi: (0..(g0 + g1) * 64).map(|_| rnd(256) as u8).collect(), lo: (0..(g0 + g1) * 64).map(|_| rnd(256) as u8).collect(), qsum: 0.0, ext: Vec::new() };
            let sp: Vec<u8> = (0..16).map(|_| rnd(256) as u8).collect();
            let mut rin = [None; 16];
            let mut rout = [None; 16];
            for n in 0..15 {
                rin[n] = Some(match rnd(5) {
                    0 => RSENT as f64 + 10.0,
                    _ => (RIN_MIN + rnd((RSENT - RIN_MIN) as u64) as i64) as f64 - 0.5,
                });
                rout[n] = Some(match rnd(5) {
                    0 => ROUT_MIN as f64 - 10.0,
                    _ => (ROUT_MIN + rnd((RSENT - ROUT_MIN) as u64) as i64) as f64 + 0.25,
                });
            }
            let rt = rtab(&rin, &rout);
            let mut ist = vec![0i16; IBLK];
            let mut want = [(0i64, 0i64, false, false, false); 32];
            for i in 0..32 {
                let (h, l) = (rnd(3000) as i64, rnd(11000) as i64);
                let tin = (TMIN + rnd((TMAX - TMIN + 1) as u64) as i64).clamp(TMIN, TMAX);
                let tout = (TMIN + rnd((TMAX - TMIN + 1) as u64) as i64).clamp(TMIN, TMAX);
                for (f, v) in [h, l, tin >> 8, tin & 255, tout >> 8, tout & 255].into_iter().enumerate() {
                    ist[ip(i, f)] = v as i16;
                }
                let nib = |u: usize| (if i < 16 { codes[u * 16 + i] & 15 } else { codes[u * 16 + i - 16] >> 4 }) as usize;
                let hs = h + (0..(g0 + g1) * 4).map(|u| lut.hi[u * 16 + nib(u)] as i64).sum::<i64>();
                let ls = l + (0..(g0 + g1) * 4).map(|u| lut.lo[u * 16 + nib(u)] as i64).sum::<i64>();
                let code = (if i < 16 { sp[i] & 15 } else { sp[i - 16] >> 4 }) as usize;
                let (ri, ro) = (rt.sent >> code & 1 == 0, rt.sent >> (16 + code) & 1 == 0);
                let theta = 256 * hs + ls;
                let din = ri && theta - up(rin[code].unwrap()) as i64 >= tin;
                let dout = ro && theta + (up(rout[code].unwrap()) as i64) < tout;
                let din_out = ri && theta - up(rin[code].unwrap()) as i64 >= tout;
                want[i] = (hs, ls, din, dout, din_out);
            }
            let (mut lazy, mut sums) = (ist.clone(), ist.clone());
            let (inm, outm) = unsafe { int_level(codes.as_ptr(), &lut, sp.as_ptr(), &rt, ist.as_mut_ptr(), true, true) };
            let (lin, lout) = unsafe { int_level(codes.as_ptr(), &lut, sp.as_ptr(), &rt, lazy.as_mut_ptr(), true, false) };
            assert_eq!(unsafe { int_level(codes.as_ptr(), &lut, sp.as_ptr(), &rt, sums.as_mut_ptr(), false, true) }, (0, 0));
            assert_eq!(lazy, ist, "the sums and thresholds int_level leaves, the in test against the out thresholds or not");
            assert_eq!(sums, ist, "the sums int_level adds without deciding");
            assert_eq!(unsafe { int_decide(sp.as_ptr(), &rt, sums.as_ptr()) }, (inm, outm), "int_decide on the stored sums");
            for i in 0..32 {
                let got = (ist[ip(i, 0)] as i64, ist[ip(i, 1)] as i64, inm >> i & 1 == 1, outm >> i & 1 == 1, lin >> i & 1 == 1);
                assert_eq!(got, want[i], "item {i}");
                assert_eq!(lout >> i & 1, outm >> i & 1, "item {i}: the out test with the in thresholds left out");
            }
        }
    }

    /// int_thresholds against the same f64 operations one slot at a time.
    #[test]
    fn int_thresholds_match_scalar() {
        let mut x = 0x9E3779B97F4A7C15u64;
        let mut rnd = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            (x >> 11) as f64 / (1u64 << 53) as f64
        };
        for trial in 0..200 {
            let n = 1 + trial % 70;
            let s: Vec<f32> = (0..n + 8).map(|_| (0.05 + 2.0 * rnd()) as f32).collect();
            let mr: Vec<f32> = (0..n + 8).map(|_| (2.0 * rnd() - 1.0) as f32).collect();
            let (cin, cout, alr) = (4.0 * rnd() - 2.0, 4.0 * rnd() - 2.0, 3.0 * rnd() - 1.5);
            let mag = cin.abs() + cout.abs() + 1.0;
            let sigma = 10f64.powf(-6.0 * rnd() - 1.0);
            let mut ist = vec![0i16; (n + 32) / 32 * IBLK];
            unsafe { int_thresholds(&s, &mr, n, cin, cout, alr, mag, sigma, &mut ist) };
            // the in thresholds alone (where a block of the lazy path needs them) and the out ones alone: the same
            // words, the others left as they were
            for f in [2, 4] {
                let mut part = vec![0x5a5ai16; ist.len()];
                unsafe {
                    if f == 2 {
                        int_thresholds_sel::<true, false>(&s, &mr, n, cin, cout, alr, mag, sigma, &mut part);
                    } else {
                        int_thresholds_sel::<false, true>(&s, &mr, n, cin, cout, alr, mag, sigma, &mut part);
                    }
                }
                for k in 0..n {
                    for g in 0..IROWS {
                        let want = if g == f || g == f + 1 { ist[ip(k, g)] } else { 0x5a5a };
                        assert_eq!(part[ip(k, g)], want, "trial {trial} slot {k} row {g}, thresholds {f}");
                    }
                }
            }
            let eps = 2f64.powi(-46);
            for k in 0..n {
                let r = 1.0 / s[k] as f64;
                let a = alr * mr[k] as f64;
                let slack = (mag + a.abs()) * r * (eps / sigma);
                let yi = (cin - a) * r * (1.0 / sigma);
                let yo = (cout - a) * r * (1.0 / sigma);
                let ti = (yi + slack + yi.abs() * eps).ceil().clamp(TMIN as f64, TMAX as f64) as i64;
                let to = (yo - slack - yo.abs() * eps).floor().clamp(TMIN as f64, TMAX as f64) as i64;
                let want = [ti >> 8, ti & 255, to >> 8, to & 255];
                let got: Vec<i64> = (2..6).map(|f| ist[ip(k, f)] as i64).collect();
                assert_eq!(got, want, "trial {trial} slot {k}");
            }
        }
    }

    #[test]
    #[ignore]
    fn int_level_speed() {
        let groups = 2;
        let nb: usize = std::env::var("NB").map(|v| v.parse().unwrap()).unwrap_or(4096);
        let codes: Vec<u8> = (0..nb * groups * 64).map(|i| (i * 37 % 251) as u8).collect();
        let lut = LevelLut { parts: vec![PartLut { j: None, g0: 0, groups, off: 0.0, scale: 1.0, err: 0.0 }], hi: vec![3; groups * 64], lo: vec![7; groups * 64], qsum: 0.0, ext: Vec::new() };
        let rt = rtab(&[Some(100.0); 16], &[Some(100.0); 16]);
        let sp: Vec<u8> = (0..nb * 16).map(|i| (i * 13 % 256) as u8).collect();
        let mut ist = vec![3i16; 64 * IBLK];
        let mut x = 0u32;
        let t = std::time::Instant::now();
        let reps = (200_000 / nb).max(3);
        for _ in 0..reps {
            for b in 0..nb {
                let (i, o) = unsafe { int_level(codes.as_ptr().add(b * groups * 64), &lut, sp.as_ptr().add(b * 16), &rt, ist.as_mut_ptr().add(b % 64 * IBLK), true, true) };
                x = x.wrapping_add(i ^ o);
            }
        }
        let ns = t.elapsed().as_nanos() as f64 / (reps * nb * 32) as f64;
        println!("int_level, 8 units: {ns:.3} ns per item ({x})");
    }

    /// rtab_det's vector margins are rtab's from the scalar f64 values, byte for byte, over widths, offsets and steps
    /// from tiny to past the sentinel, NaN and infinities among them.
    #[test]
    fn rtab_det_is_rtab() {
        let mut x = 0x2545F4914F6CDD1Du64;
        let mut rnd = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            x
        };
        let mut val = |scale: f64| -> f64 {
            let r = rnd();
            match r % 16 {
                0 => 0.0,
                1 => f64::NAN,
                2 => f64::INFINITY,
                3 => -scale,
                _ => ((r >> 11) as f64 / (1u64 << 53) as f64 * 2.0 - 1.0) * scale * 10f64.powi((r % 7) as i32 - 3),
            }
        };
        for _ in 0..20_000 {
            let (dw, ew, b, e, d) = (val(3.0).abs(), val(1e-3).abs(), val(1e4), val(10.0).abs(), val(1.0).abs());
            let sg = val(1e-2).abs().max(1e-30);
            let ntab: [f32; 16] = std::array::from_fn(|_| val(2.0).abs() as f32);
            let (mut rin, mut rout) = ([None; 16], [None; 16]);
            for n in 0..15 {
                let x = dw * ntab[n] as f64 + ew;
                rin[n] = Some((x + e - b) / sg);
                rout[n] = Some((b + e + d * x) / sg);
            }
            let (a, v) = (rtab(&rin, &rout), unsafe { rtab_det(dw, &ntab, ew, b, e, d, sg) });
            assert_eq!(a.sent, v.sent, "{dw} {ew} {b} {e} {d} {sg} {ntab:?}");
            #[cfg(not(target_feature = "avx512f"))]
            assert!(a.inh == v.inh && a.inl == v.inl && a.outh == v.outh && a.outl == v.outl, "{dw} {ew} {b} {e} {d} {sg} {ntab:?}");
            #[cfg(target_feature = "avx512f")]
            assert!(a.w == v.w, "{dw} {ew} {b} {e} {d} {sg} {ntab:?}");
        }
    }

    #[test]
    fn cs_int_keeps_order() {
        for (w, o) in [(3usize, 16usize), (25, 32), (31, 48), (40, 48), (0, 0), (17, 32), (30, 64), (63, 64), (60, 80)] {
            for m in [0u16, 1, 0x8000, 0xffff, 0x5a5a, 0x00f0, 0x0f0f, 0x1234, 0xff00, 0x00ff, 0xfffe] {
                let mut v: Vec<i16> = (0..4 * IBLK).map(|i| i as i16).collect();
                let src: Vec<Vec<i16>> = (0..IROWS).map(|f| (0..16).filter(|&i| m >> i & 1 == 1).map(|i| v[ip(o + i, f)]).collect()).collect();
                let before = v.clone();
                // without the in thresholds (the lazy path's), the other rows alike and those two untouched
                let mut lazy = v.clone();
                unsafe {
                    cs_int(&mut v, w, m, o);
                    cs_int_rows::<false>(&mut lazy, w, m, o);
                }
                for f in 0..IROWS {
                    let got: Vec<i16> = (0..src[f].len()).map(|k| v[ip(w + k, f)]).collect();
                    assert_eq!(got, src[f], "w {w} o {o} m {m:#x} row {f}");
                    // slots before w and from the end of those read on are as they were
                    for k in (0..w).chain(o + 16..4 * 32) {
                        assert_eq!(v[ip(k, f)], before[ip(k, f)], "w {w} o {o} m {m:#x} row {f}: slot {k} overwritten");
                    }
                    let want = if f == 2 || f == 3 { &before } else { &v };
                    assert!((0..4 * 32).all(|k| lazy[ip(k, f)] == want[ip(k, f)]), "w {w} o {o} m {m:#x} row {f}: without the in thresholds");
                }
            }
        }
    }

    #[test]
    fn part_sums2_match_scalar() {
        let groups = 5;
        let codes: Vec<u8> = (0..groups * 64).map(|i| (i * 37 % 251) as u8).collect();
        let th: Vec<u8> = (0..groups * 64).map(|i| (i * 91 % 256) as u8).collect();
        let tl: Vec<u8> = (0..groups * 64).map(|i| (i * 13 % 256) as u8).collect();
        let (s0, s1) = unsafe { part_sums2(codes.as_ptr(), th.as_ptr(), tl.as_ptr(), groups) };
        let mut got = [0f32; 32];
        unsafe {
            _mm512_storeu_ps(got.as_mut_ptr(), s0);
            _mm512_storeu_ps(got.as_mut_ptr().add(16), s1);
        }
        for item in 0..32 {
            let sum = |t: &[u8]| -> u32 { (0..groups * 4).map(|row| t[row * 16 + nib(&codes, row, item) as usize] as u32).sum() };
            assert_eq!(got[item], (256 * sum(&th) + sum(&tl)) as f32, "item {item}");
        }
    }

    #[test]
    fn part_sums2_at_the_largest_part() {
        // 64 groups (256 units, the most Part::pack allows) of all-255 tables: 65,280, the largest 16-bit sum
        let groups = 64;
        let codes: Vec<u8> = (0..groups * 64).map(|i| (i * 37 % 251) as u8).collect();
        let tab = vec![255u8; groups * 64];
        let (s0, s1) = unsafe { part_sums2(codes.as_ptr(), tab.as_ptr(), tab.as_ptr(), groups) };
        let mut got = [0f32; 32];
        unsafe {
            _mm512_storeu_ps(got.as_mut_ptr(), s0);
            _mm512_storeu_ps(got.as_mut_ptr().add(16), s1);
        }
        assert!(got.iter().all(|&x| x == (257 * 255 * 4 * groups) as f32), "{got:?}");
    }

    #[test]
    #[cfg(not(all(target_feature = "avx512f", target_feature = "avx512vbmi")))]
    fn gather_plans_agree() {
        // the vector plan against the lane-by-lane one, through the gather, on random ascending survivors
        let rows = 7;
        let nblk = 40;
        let src: Vec<u8> = (0..nblk * rows * 16 + 128).map(|i| (i * 97 % 251) as u8).collect();
        let mut x = 12345u64;
        for t in 0..2000 {
            x = x.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let n = (x >> 40) as usize % 33;
            let mut v: Vec<u32> = (0..n).map(|i| ((x >> (i % 30)) as u32 ^ (i as u32).wrapping_mul(2654435761)) % (nblk as u32 * 32)).collect();
            if t % 7 == 0 {
                v = (0..n as u32).map(|i| 64 + i).collect();
            }
            v.sort();
            v.dedup();
            let mut lanes = [u32::MAX; 32];
            lanes[..v.len()].copy_from_slice(&v);
            let (mut a, mut b) = (Gather::new(), Gather::new());
            unsafe {
                plan_gather_s(&lanes, &mut a);
                plan_gather_v(&lanes, &mut b);
            }
            assert_eq!(a.ident, b.ident, "{lanes:?}");
            if a.ident.is_none() {
                let (mut da, mut db) = (vec![0u8; rows * 16 + 64], vec![0u8; rows * 16 + 64]);
                unsafe {
                    gather_rows(&a, src.as_ptr(), rows, da.as_mut_ptr());
                    gather_rows(&b, src.as_ptr(), rows, db.as_mut_ptr());
                }
                assert_eq!(da, db, "{lanes:?}");
            }
        }
    }

    #[test]
    fn gather_rows_match_scalar() {
        let rows = 5;
        let nblk = 6;
        let src: Vec<u8> = (0..nblk * rows * 16 + 128).map(|i| (i * 53 % 256) as u8).collect();
        let mut lanes = [u32::MAX; 32];
        let picks = [1u32, 2, 17, 31, 32, 40, 63, 64, 65, 66, 80, 95, 100, 120, 130, 150, 160, 161, 170, 175, 180, 190];
        lanes[..picks.len()].copy_from_slice(&picks);
        let mut g = Gather::new();
        unsafe { plan_gather(&lanes, &mut g) };
        let mut dst = vec![0u8; rows * 16 + 64];
        unsafe { gather_rows(&g, src.as_ptr(), rows, dst.as_mut_ptr()) };
        for (d, &v) in lanes.iter().enumerate() {
            for row in 0..rows {
                let want = if v == u32::MAX { 0 } else { nib(&src[(v as usize / 32) * rows * 16..], row, v as usize % 32) };
                assert_eq!(nib(&dst, row, d), want, "lane {d} row {row}");
            }
        }
    }

    /// The combined tables against f64 tables of the weights wq - alpha wm: for random weights, signs of alpha and
    /// codes, every part's value off + scale S is within its error bound of the exact sum, on a step per part and on a
    /// common step.
    #[test]
    fn combine_lut_within_bound() {
        let mut x = 0x2545F4914F6CDD1Du64;
        let mut rnd = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            (x >> 11) as f64 / (1u64 << 53) as f64
        };
        let mut et = ExpTab::default();
        let n = 64;
        // 2-bit fields over n coordinates, then 1-bit fields: 2 parts
        let mk = |j: Option<usize>, nb: u8, et: &mut ExpTab, r: &mut dyn FnMut() -> f64| {
            let fields: Vec<Field> = (0..n).map(|c| Field { widx: c as u16, nb, unit: 0, off: 0, kind: FK::Rand { d: 0 }, eid: 0 }).collect();
            let vals: Vec<[f32; 16]> = (0..n).map(|_| core::array::from_fn(|k| if k < 1 << nb { (r() * 4.0 - 2.0) as f32 } else { 0.0 })).collect();
            Part::pack(j, fields, vals, et)
        };
        let parts = vec![mk(None, 2, &mut et, &mut rnd), mk(Some(1), 1, &mut et, &mut rnd)];
        let units = parts.iter().map(|p| p.units()).sum();
        let lp = LevelPlan { parts, units, srows: 0 };
        for trial in 0..200 {
            let wq: Vec<f32> = (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32 * 10f32.powi(trial % 3 - 1)).collect();
            let wm: Vec<f32> = (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32).collect();
            let alpha = ((rnd() * 2.0 - 1.0) * 3.0) as f32;
            let gt = unsafe { group_tab(&wq, &lp, &et) };
            let ct = centre_tab(&wm, &lp, &et);
            let (mut lo, mut hi) = (vec![0f32; units + 8], vec![0f32; units + 8]);
            let (_, rmax) = unsafe { det_ext(&[&gt], std::slice::from_ref(&ct), std::slice::from_ref(&lp), alpha, &mut lo, &mut hi) };
            for step in [None, Some((rmax / 60000.0 * (1.0 + rnd())) as f32)] {
                let mut lut = LevelLut::default();
                unsafe { combine_lut(&gt, &ct, &lp, alpha, step, false, &mut lut) };
                let mut lr = LevelLut::default();
                unsafe { combine_lut_unitwise(&gt, &ct, &lp, alpha, step, &mut lr) };
                assert!(lut.hi == lr.hi && lut.lo == lr.lo && lut.qsum == lr.qsum);
                for (a, b) in lut.parts.iter().zip(&lr.parts) {
                    assert!(a.off == b.off && a.scale == b.scale && a.err == b.err && a.g0 == b.g0);
                }
                // the error terms divided by the step (`opts::RCP_OFF`): the same tables, the bounds within rounding
                let mut ld = LevelLut::default();
                unsafe { combine_lut(&gt, &ct, &lp, alpha, step, true, &mut ld) };
                assert!(lut.hi == ld.hi && lut.lo == ld.lo && (lut.qsum - ld.qsum).abs() <= lp.units as f64);
                for (a, b) in lut.parts.iter().zip(&ld.parts) {
                    assert!(a.off == b.off && a.scale == b.scale && a.g0 == b.g0 && (a.err - b.err).abs() <= 1e-6 * b.err);
                }
                for _ in 0..20 {
                    let codes: Vec<u8> = (0..units).map(|_| (rnd() * 16.0) as u8 & 15).collect();
                    for (pl, part) in lut.parts.iter().zip(&lp.parts) {
                        let (mut exact, mut sum) = (0f64, 0f64);
                        for (k, fs) in part.ufields.iter().enumerate() {
                            let u = pl.g0 * 4 + k;
                            let e = codes[u] as usize;
                            for &fi in fs.iter().take_while(|&&f| f != u16::MAX) {
                                let f = &part.fields[fi as usize];
                                exact += (wq[f.widx as usize] as f64 - alpha as f64 * wm[f.widx as usize] as f64) * et.e[f.eid as usize][e] as f64;
                            }
                            let gl = (pl.g0 + k / 4) * 64 + (k % 4) * 16;
                            sum += ((lut.hi[gl + e] as u32) << 8 | lut.lo[gl + e] as u32) as f64;
                        }
                        let got = pl.off as f64 + pl.scale as f64 * sum;
                        assert!((got - exact).abs() <= pl.err as f64, "trial {trial} step {step:?}: |{got} - {exact}| > {}", pl.err);
                    }
                }
            }
        }
    }

    /// Timing only (`cargo test --release -p liminal-index --lib combine_lut_speed -- --ignored --nocapture`, pinned):
    /// combine_lut's cycles a unit with the error terms multiplied by 1 / step (item 7) and divided by it (`div`), on a
    /// step per part and on a common step, alternating the two in rounds; the medians over rounds.
    #[test]
    #[ignore]
    fn combine_lut_speed() {
        let mut x = 0x2545F4914F6CDD1Du64;
        let mut rnd = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            (x >> 11) as f64 / (1u64 << 53) as f64
        };
        let mut et = ExpTab::default();
        let n: usize = std::env::var("N").map(|v| v.parse().unwrap()).unwrap_or(256);
        let mk = |j: Option<usize>, nb: u8, et: &mut ExpTab, r: &mut dyn FnMut() -> f64| {
            let fields: Vec<Field> = (0..n).map(|c| Field { widx: c as u16, nb, unit: 0, off: 0, kind: FK::Rand { d: 0 }, eid: 0 }).collect();
            let vals: Vec<[f32; 16]> = (0..n).map(|_| core::array::from_fn(|k| if k < 1 << nb { (r() * 4.0 - 2.0) as f32 } else { 0.0 })).collect();
            Part::pack(j, fields, vals, et)
        };
        let parts = vec![mk(None, 2, &mut et, &mut rnd), mk(Some(1), 1, &mut et, &mut rnd)];
        let units = parts.iter().map(|p| p.units()).sum::<usize>();
        let lp = LevelPlan { parts, units, srows: 0 };
        let wq: Vec<f32> = (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32).collect();
        let wm: Vec<f32> = (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32).collect();
        let gt = unsafe { group_tab(&wq, &lp, &et) };
        let ct = centre_tab(&wm, &lp, &et);
        let (mut lo, mut hi) = (vec![0f32; units + 8], vec![0f32; units + 8]);
        let (_, rmax) = unsafe { det_ext(&[&gt], std::slice::from_ref(&ct), std::slice::from_ref(&lp), 0.7, &mut lo, &mut hi) };
        let reps = 20_000;
        let mut lut = LevelLut::default();
        for step in [None, Some((rmax / 60000.0) as f32)] {
            let mut cyc = [Vec::new(), Vec::new()];
            for round in 0..21 {
                for k in 0..2 {
                    let div = (k + round) % 2 == 1;
                    let c0 = unsafe { core::arch::x86_64::_rdtsc() };
                    for _ in 0..reps {
                        unsafe { combine_lut(&gt, &ct, &lp, 0.7, step, div, &mut lut) };
                        std::hint::black_box(&lut);
                    }
                    cyc[div as usize].push((unsafe { core::arch::x86_64::_rdtsc() } - c0) as f64 / (reps * units) as f64);
                }
            }
            for c in cyc.iter_mut() {
                c.sort_by(|a, b| a.total_cmp(b));
            }
            println!("combine_lut, {units} units, step {step:?}: 1 / step {:.2} cycles a unit, divided {:.2} (medians of 21 rounds; ratio {:.3})",
                     cyc[0][10], cyc[1][10], cyc[0][10] / cyc[1][10]);
        }
    }

    /// The deterministic levels' unit extremes and their ranges' sum and largest (`det_ext`, eight units at a time,
    /// level after level) against each unit's own (`unit_v`), and the tables on a common step from those extremes
    /// (`combine_lut_ext`) against `combine_lut`'s: the same bits, over two levels of two parts each and random
    /// weights, centres and signs of alpha.
    #[test]
    fn det_ext_and_combine_lut_ext_match_their_references() {
        let mut x = 0x9E3779B97F4A7C15u64;
        let mut rnd = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            (x >> 11) as f64 / (1u64 << 53) as f64
        };
        let mut et = ExpTab::default();
        let n = 48;
        let mk = |j: Option<usize>, nb: u8, c0: usize, et: &mut ExpTab, r: &mut dyn FnMut() -> f64| {
            let fields: Vec<Field> = (c0..c0 + 16 * 4 / nb as usize).map(|c| Field { widx: (c % n) as u16, nb, unit: 0, off: 0, kind: FK::Rand { d: 0 }, eid: 0 }).collect();
            let vals: Vec<[f32; 16]> = fields.iter().map(|_| core::array::from_fn(|k| if k < 1 << nb { (r() * 4.0 - 2.0) as f32 } else { 0.0 })).collect();
            Part::pack(j, fields, vals, et)
        };
        let lps: Vec<LevelPlan> = [(2u8, 1u8, 0usize), (1, 4, 20)].iter().map(|&(a, b, c0)| {
            let parts = vec![mk(None, a, c0, &mut et, &mut rnd), mk(Some(0), b, c0 + 7, &mut et, &mut rnd), mk(Some(1), a, c0 + 3, &mut et, &mut rnd)];
            let units = parts.iter().map(|p| p.units()).sum();
            LevelPlan { parts, units, srows: 0 }
        }).collect();
        let total: usize = lps.iter().map(|l| l.units).sum();
        for trial in 0..100 {
            let wq: Vec<f32> = (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32 * 10f32.powi(trial % 3 - 1)).collect();
            let wm: Vec<f32> = (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32).collect();
            let alpha = ((rnd() * 2.0 - 1.0) * 3.0) as f32;
            let gts: Vec<GTab> = lps.iter().map(|lp| unsafe { group_tab(&wq, lp, &et) }).collect();
            let cts: Vec<CTab> = lps.iter().map(|lp| centre_tab(&wm, lp, &et)).collect();
            let (mut lo, mut hi) = (vec![0f32; total + 8], vec![0f32; total + 8]);
            let (sum, max) = unsafe { det_ext(&gts.iter().collect::<Vec<_>>(), &cts, &lps, alpha, &mut lo, &mut hi) };
            // each unit's extremes by its own reduction, in unit order, and their ranges' sum and largest
            let (mut rs, mut rm, mut base) = (0f64, 0f64, 0);
            for ((gt, ct), lp) in gts.iter().zip(&cts).zip(&lps) {
                let mut u = 0;
                for (p, part) in lp.parts.iter().enumerate() {
                    for _ in 0..part.units() {
                        let (_, _, l, h) = unsafe { unit_v(gt, ct, u, _mm256_set1_ps(alpha * ct.step[p])) };
                        assert!(l == lo[base + u] && h == hi[base + u], "trial {trial}: unit {u} of a level from {base}");
                        rs += (h - l) as f64;
                        rm = rm.max((h - l) as f64);
                        u += 1;
                    }
                }
                base += lp.units;
            }
            assert!(sum.to_bits() == rs.to_bits() && max.to_bits() == rm.to_bits(), "trial {trial}: {sum} {max} against {rs} {rm}");
            let step = (sum / 60000.0 * (1.0 + rnd())) as f32;
            let mut base = 0;
            for ((gt, ct), lp) in gts.iter().zip(&cts).zip(&lps) {
                let (mut a, mut b) = (LevelLut::default(), LevelLut::default());
                unsafe {
                    combine_lut(gt, ct, lp, alpha, Some(step), false, &mut a);
                    combine_lut_ext(gt, ct, lp, alpha, step, &lo[base..], &hi[base..], false, &mut b);
                }
                assert!(a.hi == b.hi && a.lo == b.lo && a.qsum.to_bits() == b.qsum.to_bits(), "trial {trial}: the tables of the level from {base}");
                for (pa, pb) in a.parts.iter().zip(&b.parts) {
                    assert!(pa.off.to_bits() == pb.off.to_bits() && pa.scale == pb.scale && pa.err.to_bits() == pb.err.to_bits() && (pa.g0, pa.groups, pa.j) == (pb.g0, pb.groups, pb.j), "trial {trial}");
                }
                base += lp.units;
            }
        }
    }

    /// The cheap opening's kernel bound (referee-cheap-open §8, tests 1 and 2), against an f64 reference, for random
    /// weights in several regimes (uniform at three scales, heavy-tailed, sparse), a query along alpha times the centre
    /// (w_q = alpha w_m (1 +- 1e-3)), a query scaled by 1e-4 and by 1e-12 with alpha of order 1 (the constructed query:
    /// the group's tables vanish while alpha stays), and |alpha| up to 30 of both signs; rows with every unit at each of
    /// the 16 codes, and random rows:
    ///
    /// - per-part steps (the randomised levels' form, Proposition C5): v = fl32(P^g - alpha b^_P), the reader's f32
    ///   operations, is within err'_P = err^g_P (with its 2^-23 P^g_max, `group_lut`) + 3 2^-24 |alpha| A_P of the
    ///   part's ideal sum;
    /// - the integer step (the deterministic levels' form, Theorem C3 with Proposition C4 (b)): with eta and m.r a
    ///   row's, eta (sigma^g Theta^g + B^g) + alpha varpi^ is within eta delta^g + |alpha| eps_varpi of eta S + alpha m.r,
    ///   varpi^ = fl32(m.r - eta S^m) and eps_varpi as `cheap` computes it;
    /// - the group's tables do not depend on the centre's table they are given (two different ones, bit for bit), and
    ///   on sigma^g the sum of the units' largest entries is at most 256 IHMAX;
    /// - the control: b^ read off the stored 16-bit centre tables, with the bound as RESULTS §4.3 listed it (no
    ///   |alpha| err_m), is broken, on the constructed query above all.
    #[test]
    fn cheap_open_kernel_bound() {
        let mut x = 0x5DEECE66Du64;
        let mut rnd = || {
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            (x >> 11) as f64 / (1u64 << 53) as f64
        };
        let mut et = ExpTab::default();
        let n = 64;
        let mk = |j: Option<usize>, nb: u8, et: &mut ExpTab, r: &mut dyn FnMut() -> f64| {
            let fields: Vec<Field> = (0..n).map(|c| Field { widx: c as u16, nb, unit: 0, off: 0, kind: FK::Rand { d: 0 }, eid: 0 }).collect();
            let vals: Vec<[f32; 16]> = (0..n).map(|_| core::array::from_fn(|k| if k < 1 << nb { (r() * 4.0 - 2.0) as f32 } else { 0.0 })).collect();
            Part::pack(j, fields, vals, et)
        };
        // a deterministic-like part (2-bit fields) and a randomised one (1-bit fields): 32 + 16 units
        let parts = vec![mk(None, 2, &mut et, &mut rnd), mk(Some(1), 1, &mut et, &mut rnd)];
        let units = parts.iter().map(|p| p.units()).sum();
        let lp = LevelPlan { parts, units, srows: 0 };
        let u24 = 1.0 / 16777216.0f64;
        let u40 = 1.0 / 1099511627776.0f64;
        let (mut worst_pp, mut worst_int, mut checked) = (0f64, 0f64, 0u64);
        let (mut ctrl_bad, mut ctrl_worst) = (0u64, 0f64);
        for trial in 0..600 {
            let regime = trial % 8;
            let wm: Vec<f32> = (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32).collect();
            let mut alpha = ((rnd() * 2.0 - 1.0) * 3.0) as f32;
            let wq: Vec<f32> = match regime {
                0 | 1 | 2 => (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32 * 10f32.powi(regime as i32 - 1)).collect(),
                // heavy-tailed: a ratio of uniforms
                3 => (0..n).map(|_| ((rnd() - 0.5) / (rnd() + 1e-3)) as f32).collect(),
                // sparse: most weights 0
                4 => (0..n).map(|_| if rnd() < 0.1 { (rnd() * 2.0 - 1.0) as f32 } else { 0.0 }).collect(),
                // along alpha times the centre
                5 => (0..n).map(|c| alpha * wm[c] * (1.0 + if rnd() < 0.5 { 1e-3 } else { -1e-3 })).collect(),
                // the constructed query: the group's tables vanish, alpha of order 1
                6 => {
                    alpha = if rnd() < 0.5 { 1.0 } else { -0.7 };
                    (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32 * if trial % 16 < 8 { 1e-4 } else { 1e-12 }).collect()
                }
                // |alpha| up to 30, both signs
                _ => {
                    alpha = ((rnd() * 2.0 - 1.0) * 30.0) as f32;
                    (0..n).map(|_| (rnd() * 2.0 - 1.0) as f32).collect()
                }
            };
            let gt = unsafe { group_tab(&wq, &lp, &et) };
            let ct = centre_tab(&wm, &lp, &et);
            let ct2 = centre_tab(&wm.iter().map(|&v| -2.5 * v + 0.1).collect::<Vec<f32>>(), &lp, &et);
            let sg = unsafe { group_sigma(&[&gt], std::slice::from_ref(&ct), std::slice::from_ref(&lp)) };
            assert_eq!(sg.to_bits(), unsafe { group_sigma(&[&gt], std::slice::from_ref(&ct2), std::slice::from_ref(&lp)) }.to_bits(), "trial {trial}: sigma^g depends on the centre");
            let mut luts = Vec::new();
            for step in [None, Some(sg)] {
                let (mut a, mut b) = (LevelLut::default(), LevelLut::default());
                unsafe {
                    group_lut(&gt, &ct, &lp, step, false, &mut a);
                    group_lut(&gt, &ct2, &lp, step, false, &mut b);
                }
                assert!(a.hi == b.hi && a.lo == b.lo && a.qsum.to_bits() == b.qsum.to_bits(), "trial {trial} step {step:?}: the group's tables depend on the centre's");
                for (pa, pb) in a.parts.iter().zip(&b.parts) {
                    assert!(pa.off.to_bits() == pb.off.to_bits() && pa.scale.to_bits() == pb.scale.to_bits() && pa.err.to_bits() == pb.err.to_bits(), "trial {trial} step {step:?}");
                }
                if step.is_some() {
                    let big: u64 = (0..units).map(|u| (0..16).map(|e| (a.hi[(u / 4) * 64 + (u % 4) * 16 + e] as u64) << 8 | a.lo[(u / 4) * 64 + (u % 4) * 16 + e] as u64).max().unwrap()).sum();
                    assert!(big <= (256 * IHMAX) as u64 && a.qsum <= (256 * IHMAX) as f64, "trial {trial}: largest entries sum to {big}, qsum {}", a.qsum);
                }
                luts.push(a);
            }
            // the centre's unit tables in f64 (`cheap::unit_tabs`) and A_P per part
            let ctabs: Vec<(Vec<[f64; 16]>, f64)> = lp.parts.iter().map(|p| super::super::cheap::unit_tabs(&wm, p, &et)).collect();
            let qtabs: Vec<(Vec<[f64; 16]>, f64)> = lp.parts.iter().map(|p| super::super::cheap::unit_tabs(&wq, p, &et)).collect();
            let nrow = 16 + 48;
            for row in 0..nrow {
                let codes: Vec<usize> = (0..units).map(|_| if row < 16 { row } else { (rnd() * 16.0) as usize & 15 }).collect();
                let (eta, mr) = (0.5 + 1.5 * rnd(), (rnd() * 2.0 - 1.0) * 0.8);
                let (eta32, mr32) = (eta as f32, mr as f32);
                let (eta, mr) = (eta32 as f64, mr32 as f64);
                let (mut u0, mut sq_all, mut sm_all, mut a_all) = (0usize, 0f64, 0f64, 0f64);
                let (mut theta, mut bsum, mut dsum) = (0u64, 0f64, 0f64);
                for (p, part) in lp.parts.iter().enumerate() {
                    let nu = part.units();
                    let sq: f64 = (0..nu).map(|k| qtabs[p].0[k][codes[u0 + k]]).sum();
                    let sm: f64 = (0..nu).map(|k| ctabs[p].0[k][codes[u0 + k]]).sum();
                    let ideal = sq - alpha as f64 * sm;
                    // per-part steps: the reader's fmadd, then fnmadd with b^
                    let pl = &luts[0].parts[p];
                    let ssum: u32 = (0..nu).map(|k| {
                        let gl = (pl.g0 + k / 4) * 64 + (k % 4) * 16 + codes[u0 + k];
                        (luts[0].hi[gl] as u32) << 8 | luts[0].lo[gl] as u32
                    }).sum();
                    let pg = (ssum as f32).mul_add(pl.scale, pl.off);
                    let bh = sm as f32;
                    let v = (-alpha).mul_add(bh, pg);
                    let errp = pl.err as f64 + 3.0 * u24 * (alpha as f64).abs() * ctabs[p].1 * (1.0 + 1e-12);
                    let r = (v as f64 - ideal).abs() / errp;
                    worst_pp = worst_pp.max(r);
                    assert!(r <= 1.0, "trial {trial} regime {regime} row {row} part {p}: |{v} - {ideal}| > err' {errp}");
                    // the control: b^ from the stored centre table, bound without |alpha| err_m
                    let bct: f64 = (0..nu).map(|k| ct.step[p] as f64 * ct.th[u0 + k][codes[u0 + k]] as f64).sum::<f64>() + ct.off[p];
                    let vc = (-alpha).mul_add(bct as f32, pg);
                    let rc = (vc as f64 - ideal).abs() / errp;
                    ctrl_worst = ctrl_worst.max(rc);
                    ctrl_bad += (rc > 1.0) as u64;
                    // integer step, the whole level
                    let pi = &luts[1].parts[p];
                    theta += (0..nu).map(|k| {
                        let gl = (pi.g0 + k / 4) * 64 + (k % 4) * 16 + codes[u0 + k];
                        (luts[1].hi[gl] as u64) << 8 | luts[1].lo[gl] as u64
                    }).sum::<u64>();
                    bsum += pi.off as f64;
                    dsum += pi.err as f64;
                    sq_all += sq;
                    sm_all += sm;
                    a_all += ctabs[p].1;
                    u0 += nu;
                    checked += 1;
                }
                let dg = dsum * (1.0 + 1e-6);
                let varpi = (mr - eta * sm_all) as f32;
                let ewv = (2.0 * u24 * (varpi as f64).abs() + u40 * (mr.abs() + eta * a_all)) * (1.0 + 1e-6);
                let got = eta * (sg as f64 * theta as f64 + bsum) + alpha as f64 * varpi as f64;
                let want = eta * sq_all + alpha as f64 * (mr - eta * sm_all);
                let bound = eta * dg + (alpha as f64).abs() * ewv;
                let r = (got - want).abs() / bound;
                worst_int = worst_int.max(r);
                assert!(r <= 1.0, "trial {trial} regime {regime} row {row}: integer step |{got} - {want}| > {bound}");
            }
        }
        assert!(checked > 50_000);
        // the repaired bound holds, and the unrepaired one does not
        assert!(ctrl_bad > 0 && ctrl_worst > 10.0, "the control (b^ from the stored centre tables, no |alpha| err_m) was never broken: worst {ctrl_worst}");
        eprintln!("cheap_open_kernel_bound: {checked} part values; worst |error| / bound: per-part {worst_pp:.3}, integer {worst_int:.3}; control broken {ctrl_bad} times, worst {ctrl_worst:.1}");
    }

    #[test]
    fn compress_keeps_order() {
        let v: Vec<i32> = (0..16).map(|i| 100 + i).collect();
        for m in 0..=u16::MAX {
            let mut out = [0i32; 16];
            unsafe {
                let x = _mm512_loadu_si512(v.as_ptr() as *const _);
                _mm512_storeu_si512(out.as_mut_ptr() as *mut _, _mm512_maskz_compress_epi32(m, x));
            }
            let want: Vec<i32> = (0..16).filter(|&i| m >> i & 1 == 1).map(|i| 100 + i).collect();
            assert_eq!(&out[..want.len()], &want[..]);
            assert!(out[want.len()..].iter().all(|&x| x == 0));
            // the store: the kept lanes in order, nothing written past 16 lanes
            let mut buf = [-7i32; 20];
            unsafe { compress_store_epi32(buf.as_mut_ptr().add(2), m, _mm512_loadu_si512(v.as_ptr() as *const _)) };
            assert_eq!(&buf[2..2 + want.len()], &want[..], "m {m:#x}");
            assert!(buf[..2].iter().chain(&buf[18..]).all(|&x| x == -7), "m {m:#x}");
        }
    }
}
