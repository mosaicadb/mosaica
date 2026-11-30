//! Process-global runtime switches for experimental reader changes (the less-work handover,
//! `theory/program/less-work/HANDOVER-implementation.md`).
//!
//! Every reader change under trial goes behind one bit of [`OPTS`], default off, so the arms can be timed interleaved
//! on one opened index in one process (flip the mask between passes). A reader reads the mask once per query with
//! [`get`] (one relaxed atomic load) and tests bits on the local copy; it never loads per row. A zero mask is today's
//! behaviour exactly.
//!
//! Python: `pyliminal.set_opts(mask)` / `pyliminal.get_opts()`.
//!
//! Bits (reserve a new one here, with its item, before using it):
//!
//! | bit | constant         | item | meaning when set                                                         |
//! |-----|------------------|------|--------------------------------------------------------------------------|
//! | 0   | [`MEASURE_PRICED`] | 3  | approximate k-NN's path choice by `adaptive::Measured::priced` (reads timed as a query meets them, a group's set-up over its sharing), today's first `adaptive::Z_DIRECT` direct reads kept |
//! | 1   | [`ONE_PRICE_OFF`]  | 4  | today's stop even where the index holds a usable one-price calibration (the stop runs by that calibration, not by a bit; this bit lets one opened index time both) |
//! | 2   | [`CHEAP_OPEN`]     | 5  | the cheaper cluster open: group tables plus a per-row constant (`v2::cheap`); set before the open |
//! | 3   | [`ROUTING_LEVEL`]  | 6  | a stored routing level over the centres                                  |
//! | 9   | [`HEAP_STREAM`]    | 6  | approximate k-NN's stream as the max-heap of every key it was before item 6 (`adaptive::HeapStream`), a timing arm only: the same order as the default `adaptive::TopStream` |
//! | 8   | [`MEASURE_SHARE`]  | 3  | item 3's sharing alone: as `MEASURE_PRICED` but with today's timed constants (`adaptive::Measured::shared`); overrides bit 0 |
//! | 11  | [`CUT_AGAIN`]      | 7  | a timing arm only: an index-path read finds its centre score and sorted range again rather than take the path choice's (approximate k-NN's `q::KnnReader::visit`, the approximate threshold's probe); the same answers |
//! | 12  | [`CAND_ALLOC`]     | 7  | a timing arm only: approximate k-NN's index-path read allocates its candidate list afresh rather than reuse the reader's (`q::KnnReader::visit`); the same answers |
//! | 13  | [`CENTRE_CODE_OFF`] | -  | today's centre scores even where the index holds the centres' own code (`v2::ccode`, built by default: `BuildOptions::centre_code`); a test and timing switch |
//! | 14  | [`TABLE_NO_CUT`]   | –  | a timing arm only (research/anchors-from-centres): the support table decides no whole cluster (`q::support_pre`); the same answers |
//! | 15  | [`TABLE_NO_RANGE`] | –  | a timing arm only: the sorted range uses the centre's bound alone, not the table's (`q::cut_params2` with beta = 0); the same answers |
//! | 16  | [`TABLE_NO_SEED`]  | –  | a timing arm only: exact k-NN's seed from the levels ranks clusters by the centre's bound, not the table's (`q::seed2`); the same answers |
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};

/// The switch mask; 0 (the default) is today's reader.
pub static OPTS: AtomicU64 = AtomicU64::new(0);

/// Item 3: path choice priced in place.
pub const MEASURE_PRICED: u64 = 1 << 0;
/// Item 4: today's stop for approximate k-NN even where the index holds a usable one-price calibration (which, not a
/// bit, turns the stop on: `adaptive::Adaptive::cal`). For timing both readers on one opened index.
pub const ONE_PRICE_OFF: u64 = 1 << 1;
/// Item 5: the cheaper cluster open. Set it before the index is opened or built: its per-row constants (`v2::cheap`)
/// are computed only with the switch on then, and an index opened with it off opens its clusters as before even if it
/// is set later.
pub const CHEAP_OPEN: u64 = 1 << 2;
/// Item 6: a stored routing level over the centres.
pub const ROUTING_LEVEL: u64 = 1 << 3;
/// Item 3, its sharing alone (a timing arm): a group's set-up over its sharing and today's first direct reads kept,
/// with today's timed constants. Bit 8, clear of the next items' bits.
pub const MEASURE_SHARE: u64 = 1 << 8;

/// Item 6, a timing arm: the k-NN stream as today's heap over every key (same order as the default).
pub const HEAP_STREAM: u64 = 1 << 9;

/// Item 7 (`01-reuse-sorted-range`), a timing arm: each index-path read finds its sorted range again (the same answers).
pub const CUT_AGAIN: u64 = 1 << 11;
/// Item 7 (`04-candidate-buffer`), a timing arm: each index-path read allocates its candidate list (the same answers).
pub const CAND_ALLOC: u64 = 1 << 12;
/// Today's centre scores (approximate k-NN's int8 scan of every centre) even where the index holds the centres' own
/// code (`v2::ccode`), which every index built with the default options does. For tests and for timing both on one
/// opened index.
pub const CENTRE_CODE_OFF: u64 = 1 << 13;

/// research/anchors-from-centres, a timing arm: the support table decides no whole cluster (the same answers).
pub const TABLE_NO_CUT: u64 = 1 << 14;
/// research/anchors-from-centres, a timing arm: the sorted range from the centre's bound alone (the same answers).
pub const TABLE_NO_RANGE: u64 = 1 << 15;
/// research/anchors-from-centres, a timing arm: exact k-NN's seed ranks clusters by the centre's bound (the same answers).
pub const TABLE_NO_SEED: u64 = 1 << 16;

/// The current mask (one relaxed load: call once per query, then test bits on the copy). In the library's own tests a
/// thread may set its own mask (`with_local`), which then takes the place of the global one on that thread: tests run
/// side by side, and a global mask set by one would change the others' queries.
#[inline(always)]
pub fn get() -> u64 {
    #[cfg(test)]
    if let Some(m) = LOCAL.with(|c| c.get()) {
        return m;
    }
    OPTS.load(Relaxed)
}

#[cfg(test)]
thread_local! {
    static LOCAL: std::cell::Cell<Option<u64>> = const { std::cell::Cell::new(None) };
}

/// Tests only: `f` run with this thread's mask set to `mask` (queries read the mask where they start, `q::prep2`, on
/// the caller's thread, so a query begun inside `f` keeps it on every thread it uses).
#[cfg(test)]
pub fn with_local<R>(mask: u64, f: impl FnOnce() -> R) -> R {
    let was = LOCAL.with(|c| c.replace(Some(mask)));
    let r = f();
    LOCAL.with(|c| c.set(was));
    r
}

/// Replaces the mask.
pub fn set(mask: u64) {
    OPTS.store(mask, Relaxed)
}

/// Whether `bit` is set now (one relaxed load; for per-query use, not per row).
#[inline(always)]
pub fn on(bit: u64) -> bool {
    get() & bit != 0
}

#[cfg(test)]
mod tests {
    #[test]
    fn bits_distinct() {
        use super::*;
        let all = [MEASURE_PRICED, ONE_PRICE_OFF, CHEAP_OPEN, ROUTING_LEVEL, MEASURE_SHARE, HEAP_STREAM, CUT_AGAIN, CAND_ALLOC, CENTRE_CODE_OFF];
        assert_eq!(all.iter().fold(0, |a, b| a | b).count_ones() as usize, all.len());
    }
}
