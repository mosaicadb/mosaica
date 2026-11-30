//! The one-price stop's arithmetic (the less-work handover, item 4; the reader is `adaptive::Adaptive::knn_oneprice`):
//! the normal upper tail, the plug-in threshold tau-hat and the dial's calibration across k from example queries.
//! Approximate k-NN runs the stop only by a calibration across k (at least two stored k) made from at least
//! `MIN_QUERIES` example queries whose refinement reached every target, in the current file format
//! (`Calibration::usable`), and only for a k inside its stored range: any k without a
//! visible set, and under a visible set spread as a random draw and not sparse, the effective k = k N / N_vis
//! (`VIS_DISP_MAX`, `VIS_ROWS_MIN`, the guard `GUARD_DELTA`). Its settings at a k are read off the stored curve
//! (`Calibration::op_at`). Everything else takes today's stop, and the query's info says why
//! (`AdaptiveInfo::fallback`). Nothing is kept between queries.
//!
//! The rule (Theorem 6.2.4 of `theory/06-approximate.md` at the plug-in threshold): solve
//! sum_c n_c Phi-bar((t - mu_c) / sigma_c) = kappa k for t over a set of clusters, then read every cluster with
//! zeta_c = (tau - mu_c) / sigma_c <= gamma, gamma one number for all queries, chosen on training queries for a target
//! recall. The sum runs over the clusters the reader prices first (`OnePrice::m` of them, see the reader), not over all
//! K: the cut does not need the full sum's root as long as the dial is calibrated with the same rule
//! (`theory/program/less-work/impl/item4-onestop/RESULTS.md`).

use std::f64::consts::{FRAC_1_SQRT_2, LN_2};

/// ln(2 pi) / 2.
const LN_SQRT_2PI: f64 = 0.918_938_533_204_672_8;

/// ln Phi-bar(z), Phi-bar the standard normal upper tail, from erfc by the Chebyshev fit of Numerical Recipes
/// (`erfcc`: fractional error below 1.2e-7 for every argument), whose logarithm needs no exp for z >= 0. For z < 0,
/// ln(1 - erfc(|z| / sqrt 2) / 2).
pub fn ln_sf(z: f64) -> f64 {
    if z.is_nan() {
        return f64::NAN;
    }
    let x = z * FRAC_1_SQRT_2;
    let ax = x.abs();
    let t = 1.0 / (1.0 + 0.5 * ax);
    let p = -ax * ax - 1.265_512_23
        + t * (1.000_023_68 + t * (0.374_091_96 + t * (0.096_784_18 + t * (-0.186_288_06 + t * (0.278_868_07
        + t * (-1.135_203_98 + t * (1.488_515_87 + t * (-0.822_152_23 + t * 0.170_872_77))))))));
    let ln_erfc = t.ln() + p;
    if x >= 0.0 { ln_erfc - LN_2 } else { (-0.5 * ln_erfc.exp()).ln_1p() }
}

/// ln phi(z), phi the standard normal density.
#[inline]
pub fn ln_pdf(z: f64) -> f64 {
    -0.5 * z * z - LN_SQRT_2PI
}

/// f(t) = ln sum_c n_c Phi-bar((t - mu_c) / sigma_c) - ln target and its derivative in t, over the clusters given
/// (`ln_n` = ln n_c, sigma > 0).
fn f_and_slope(mu: &[f64], sg: &[f64], ln_n: &[f64], ln_target: f64, t: f64) -> (f64, f64) {
    let mut mx = f64::NEG_INFINITY;
    for i in 0..mu.len() {
        mx = mx.max(ln_n[i] + ln_sf((t - mu[i]) / sg[i]));
    }
    let (mut sw, mut sd) = (0f64, 0f64);
    for i in 0..mu.len() {
        let z = (t - mu[i]) / sg[i];
        sw += (ln_n[i] + ln_sf(z) - mx).exp();
        sd += (ln_n[i] + ln_pdf(z) - sg[i].ln() - mx).exp();
    }
    (mx + sw.ln() - ln_target, -sd / sw)
}

/// The plug-in threshold: the t with sum_c n_c Phi-bar((t - mu_c) / sigma_c) = target over the clusters given, by
/// Newton's method on its logarithm from `t0`, each step kept inside the bracket the signs found so far give (a step
/// that leaves it is replaced by bisection; while one side is open, the bracket grows by twice the largest sigma, doubling),
/// stopped when a step is below 1e-10 (in the scores' units) or after `maxit` steps. Returns tau and the steps
/// taken. When the clusters' rows are at most `target` the sum never reaches it: minus infinity (every cluster is above
/// tau). The sum is decreasing in t, from sum n_c to 0, so the root is unique.
pub fn tau_newton(mu: &[f64], sg: &[f64], n: &[f64], target: f64, t0: f64, maxit: usize) -> (f64, usize) {
    assert!(mu.len() == sg.len() && mu.len() == n.len(), "one mu, sigma and n a cluster");
    assert!(target > 0.0, "the expected rows above tau are positive, not {target}");
    if n.iter().sum::<f64>() <= target || mu.is_empty() {
        return (f64::NEG_INFINITY, 0);
    }
    let ln_n: Vec<f64> = n.iter().map(|&x| x.ln()).collect();
    let ln_target = target.ln();
    let smax = sg.iter().fold(0f64, |a, &b| a.max(b));
    let (mut lo, mut hi) = (f64::NEG_INFINITY, f64::INFINITY);
    let mut step_open = 2.0 * smax;
    let mut t = t0;
    let mut it = 0;
    while it < maxit {
        it += 1;
        let (f, g) = f_and_slope(mu, sg, &ln_n, ln_target, t);
        if f == 0.0 {
            break;
        }
        if f > 0.0 {
            lo = t;
        } else {
            hi = t;
        }
        let mut tn = if g < 0.0 && g.is_finite() { t - f / g } else { f64::NAN };
        // while a side is open, a step towards it goes no further than the growing bracket step (a flat tail's slope
        // would otherwise throw it arbitrarily far)
        if (hi.is_infinite() && tn > t + step_open) || (lo.is_infinite() && tn < t - step_open) {
            tn = f64::NAN;
        }
        if !(tn >= lo && tn <= hi) {
            tn = if lo.is_finite() && hi.is_finite() {
                0.5 * (lo + hi)
            } else {
                let s = step_open;
                step_open *= 2.0;
                if f > 0.0 { t + s } else { t - s }
            };
        }
        let step = (tn - t).abs();
        t = tn;
        if step < 1e-10 {
            break;
        }
    }
    (t, it)
}

/// The cluster-law gate's solve (`gates/cluster-law/laws.py` `tau_hat`, normal law): `it` bisection steps of the same
/// equation over [min mu, max (mu + 30 sigma)]. The reference the tests check `tau_newton` against.
pub fn tau_bisect(mu: &[f64], sg: &[f64], n: &[f64], target: f64, it: usize) -> f64 {
    let mut lo = mu.iter().cloned().fold(f64::INFINITY, f64::min);
    let mut hi = mu.iter().zip(sg).map(|(&m, &s)| m + 30.0 * s).fold(f64::NEG_INFINITY, f64::max);
    let ln_n: Vec<f64> = n.iter().map(|&x| x.ln()).collect();
    for _ in 0..it {
        let t = 0.5 * (lo + hi);
        let (f, _) = f_and_slope(mu, sg, &ln_n, target.ln(), t);
        if f > 0.0 {
            lo = t;
        } else {
            hi = t;
        }
    }
    0.5 * (lo + hi)
}

/// The one-price stop's settings. `kappa`: the expected rows above tau-hat in units of k (the handover's {1, 4, 16};
/// 16 by default, the value training chose almost everywhere in the replay); `m`: the clusters the sum runs over and
/// that are priced first, those of largest mu + 4 rad s (16; grown to 2 kappa k rows, see the reader); `f`: the screen's
/// margin on the cheap spread (rad s scaled per query, see the reader) when deciding which further clusters get their
/// sigma (1.15). The psi of the index path's level widths and randomised-level dial (`KnnReader::with_width`,
/// `Adaptive::dial`), `width(gamma)`: `width_slope` gamma + `width_offset` (at least 0) when `width_slope` > 0, else
/// `width_psi`. The default, 2 gamma - 1.6, is the line through today's reader's psi against the stop's gamma at the
/// same recall (0.9 / 0.95 / 0.99) over glove, yahoo and LAION image and text at 1M (3 build seeds) and LAION image and
/// text at 4.82M (84 points, rms 0.37 in psi; `impl/item4-onestop/width_default.py`), so the two read inside a cluster
/// alike and differ in which clusters they read; a calibration takes it as its width line (`Adaptive::calibrate`). A
/// fixed width does not do: 4.5 caps LAION image at recall 0.976. A query reads with the settings its calibration gives
/// at its k (`Calibration::op_at`: kappa, m, f and a fixed `width_psi`).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct OnePrice {
    pub kappa: f64,
    pub m: usize,
    pub f: f64,
    pub width_psi: f64,
    pub width_slope: f64,
    pub width_offset: f64,
}

impl Default for OnePrice {
    fn default() -> OnePrice {
        OnePrice { kappa: 16.0, m: 16, f: 1.15, width_psi: super::adaptive::PSI, width_slope: 2.0, width_offset: -1.6 }
    }
}

impl OnePrice {
    /// The level widths' psi at dial gamma.
    pub fn width(&self, gamma: f64) -> f64 {
        if self.width_slope > 0.0 { (self.width_slope * gamma + self.width_offset).max(0.0) } else { self.width_psi }
    }

    pub fn check(&self) -> Result<(), String> {
        if !(self.kappa > 0.0 && self.kappa.is_finite()) {
            return Err(format!("kappa is a positive number, not {}", self.kappa));
        }
        if self.m == 0 {
            return Err("m is at least 1".into());
        }
        if !(self.f > 0.0 && self.f.is_finite()) {
            return Err(format!("f is a positive number, not {}", self.f));
        }
        if self.width_psi.is_nan() || self.width_psi < 0.0 {
            return Err(format!("width_psi is at least 0 (infinity: certified widths), not {}", self.width_psi));
        }
        if !(self.width_slope >= 0.0 && self.width_slope.is_finite() && self.width_offset.is_finite()) {
            return Err(format!("width_slope is a finite number of at least 0 and width_offset a finite number, not {} and {}", self.width_slope, self.width_offset));
        }
        Ok(())
    }
}

/// One query's part of a calibration, for one kappa: per cluster that may be read, the least gamma at which the reader
/// reads it (`gamma_c`), its rows, and how many of the query's true k nearest it holds.
#[derive(Clone, Debug, Default)]
pub struct CalQuery {
    pub gamma_c: Vec<f64>,
    pub rows: Vec<f64>,
    pub found: Vec<f64>,
    /// the least gamma at which the cluster gets its sigma (minus infinity: priced first), and what reading it costs
    /// (microseconds, the measured constants); empty in the tests of `gamma_for`
    pub gamma_s: Vec<f64>,
    pub cost: Vec<f64>,
}

/// What the queries pay at dial gamma (mean a query): sigmas computed, and microseconds, `sig_us` each sigma plus the
/// clusters read (`CalQuery::cost`).
pub fn cost_at(qs: &[CalQuery], gamma: f64, sig_us: f64) -> (f64, f64) {
    let nq = qs.len().max(1) as f64;
    let (mut sig, mut us) = (0f64, 0f64);
    for q in qs {
        for i in 0..q.gamma_s.len() {
            if q.gamma_s[i] <= gamma {
                sig += 1.0;
            }
            if q.gamma_c[i] <= gamma {
                us += q.cost[i];
            }
        }
    }
    (sig / nq, (us + sig * sig_us) / nq)
}

/// The least gamma at which the mean recall over the queries reaches `target`, and the mean rows a query reads there:
/// every (query, cluster) pair in increasing gamma_c, recall counted as found / k, ties taken together.
pub fn gamma_for(qs: &[CalQuery], k: usize, target: f64) -> Option<(f64, f64)> {
    let nq = qs.len() as f64;
    let mut all: Vec<(f64, f64, f64)> = qs.iter().flat_map(|q| (0..q.gamma_c.len()).map(move |i| (q.gamma_c[i], q.rows[i], q.found[i]))).collect();
    all.sort_by(|a, b| a.0.total_cmp(&b.0));
    let (mut rows, mut found) = (0f64, 0f64);
    let need = target * nq * k as f64 - 1e-9;
    let mut i = 0;
    while i < all.len() {
        let g = all[i].0;
        while i < all.len() && all[i].0 == g {
            rows += all[i].1;
            found += all[i].2;
            i += 1;
        }
        if found >= need {
            return Some((g, rows / nq));
        }
    }
    None
}

/// A calibration across k (`Adaptive::calibrate`): at its own k, per target recall, the gamma and kappa chosen, the
/// rows a training query reads there (idealised: whole clusters), and (`rules`, one a target, the same rule for all) the
/// rule's m and f, the sigmas a query computes and its modelled cost; the curve of every stored k; what the queries
/// were, and a warning when they were corpus rows (out-of-distribution queries need their own sample: handover item 4,
/// risk 3).
#[derive(Clone, Debug, Default)]
pub struct Calibration {
    pub targets: Vec<(f64, f64, f64, f64)>, // (recall, gamma, kappa, rows)
    pub rules: Vec<(usize, f64, f64, f64)>, // (m, f, sigmas, cost in us)
    /// per target, the level width's psi at the own k: the width line (`op`) at the target's gamma
    pub psi_today: Vec<f64>,
    pub source: String,
    pub queries: usize,
    /// the calibration's own k: the psi argument of a query is a gamma of this k (the dial), placed among its targets'
    /// gammas and read at the query's k off the curve (`op_at`). 0 in a file written before calibrations stored it
    /// (never used)
    pub k: usize,
    pub warning: Option<String>,
    /// the base settings the calibration was made with (its width line)
    pub op: Option<OnePrice>,
    /// whether each gamma was raised until the reader itself delivered its target on the training queries
    pub refined: bool,
    /// the gammas and level widths of each stored k, in increasing k, the own k among them; a query at any k from the
    /// first to the last runs the stop at the gamma and width read off them (`op_at`). Fewer than two stored k: never
    /// used (`usable`)
    pub curve: Vec<KPoint>,
    /// (k, target recall) the refinement did not reach at its ceiling (the idealised gamma + 3, stored as that k's gamma
    /// for the target): the truth or the queries were wrong, or the reader cannot deliver the target. Any: never used
    /// (`usable`, "target not reached")
    pub unreached: Vec<(usize, f64)>,
    /// read from a file older than `CAL_FORMAT`: made with exact k-NN's answer read as if in score order, which put
    /// gammas up to 3 too high (the refinement's ceiling). Never used (`usable`, "stale calibration")
    pub stale: bool,
}

/// One stored k of a calibration across k: per target (in the order of `Calibration::targets`) the gamma that
/// delivers it at this k (idealised, plus the refinement: measured on the reader at the own and the largest k, carried
/// to the others; kept rising with the target) and the level width's psi the stop reads with there (the width line at
/// that gamma).
#[derive(Clone, Debug, Default, PartialEq)]
pub struct KPoint {
    pub k: usize,
    pub gammas: Vec<f64>,
    pub psi_today: Vec<f64>,
}

/// The k a calibration across k stores by default (with the knee of `Calibration::kappa_at`): gamma is close to linear
/// in log k between them. Replayed on glove, LAION image and text (`impl/filt2-onestop`): piecewise linear in log k
/// through these delivered every held-out k (2, 5, 20, 50, 200, 500) within 0.01 of its target; through 1, 10, 100,
/// 1,000 alone it missed by up to 0.016 on LAION image, and without the knee by up to 0.019 at k = 200.
pub const CURVE_KS: [usize; 7] = [1, 3, 10, 30, 100, 300, 1000];


/// The most a visible set's rows may be dispersed over the clusters (`dispersion`) for a calibration across k to run
/// the stop under it, at the effective k = k N / N_vis. Replayed on glove and LAION (`impl/filt2-onestop`): a set drawn
/// at random, whatever its share, has a dispersion of about 1 (0.98 to 1.0) and the effective k met its targets there;
/// so did 25% sets tilted smoothly across the space (a cluster's share exp(alpha z), dispersion 1.3 to 108); sets held
/// in islands (300-centre regions: 380 to 530; the 1% around one row: 42 and 312) missed by up to 0.5. 10 stays a
/// factor of 4 below the least dispersion that failed.
pub const VIS_DISP_MAX: f64 = 10.0;

/// The fewest visible rows a cluster holding one must hold on average for a calibration across k to run the stop under
/// a visible set. Timed on glove and LAION (`impl/filt2-onestop`): at 25% (250 to 300 visible rows a cluster) the stop
/// took 0.75 to 1.02 of today's time; at 1% (about 10) it touched fewer rows but visited 5 to 14 times the clusters and
/// took 1.10 to 2.07 of today's time. Today's stop reads a cluster of at most r (16) visible rows straight into a batch,
/// unpriced, where the stop pays a cluster's fixed cost; 64 is 4 r. Between 10 and 250 is untested.
pub const VIS_ROWS_MIN: f64 = 64.0;

/// The guard of the stop under a visible set (`Adaptive::knn_oneprice`): it reads its first cluster directly and,
/// when at least `GUARD_ROWS` visible rows there have a mean z = (s - mu) / sigma below `GUARD_DELTA`, hands the query
/// to today's stop. A set spread as a random draw can still hold, in every cluster, the rows that score low for the
/// query (each cluster's lowest quarter: dispersion 0, the effective k delivering 0.71 to 0.94 for targets 0.9 to 0.99
/// on LAION); there the first cluster's mean z is -0.9 to -1.6 (p5 to p95), against -0.12 to +0.11 for random 25% sets
/// and +0.9 to +1.5 for the highest quarters (where the stop delivers). Under 30 rows (1% sets) the mean is too noisy
/// (5 to 8% of random 1% queries fall below -0.5) and the guard does not decide.
pub const GUARD_ROWS: f64 = 30.0;
pub const GUARD_DELTA: f64 = -0.5;

/// A visible set's rows against a random draw of its share p over the clusters: the mean over clusters holding rows
/// of (v_c - p n_c)^2 / (p (1 - p) n_c), v_c of the cluster's n_c rows visible (0 when every row is visible). Returns
/// (visible rows, dispersion).
pub fn dispersion(n: &[usize], v: &[usize]) -> (usize, f64) {
    let (nall, nvis): (usize, usize) = (n.iter().sum(), v.iter().sum());
    let p = nvis as f64 / nall.max(1) as f64;
    if nvis == 0 || p >= 1.0 {
        return (nvis, 0.0);
    }
    let (mut s, mut live) = (0f64, 0usize);
    for (&nc, &vc) in n.iter().zip(v) {
        if nc > 0 {
            let e = p * nc as f64;
            s += (vc as f64 - e).powi(2) / (e * (1.0 - p));
            live += 1;
        }
    }
    (nvis, s / live.max(1) as f64)
}

/// The kappas a calibration chooses among.
pub const KAPPAS: [f64; 3] = [1.0, 4.0, 16.0];
/// The rule's m and f a calibration chooses among (with kappa, at the least modelled cost: rows read and sigmas
/// computed, by the index's measured constants).
pub const MS: [usize; 2] = [8, 16];
pub const FS: [f64; 3] = [1.0, 1.15, 1.3];

/// The calibration file's format: 2 from the truth put in score order before its prefixes were read
/// (`Adaptive::calibrate`) and the targets the refinement did not reach recorded; a file without it is stale.
pub const CAL_FORMAT: u64 = 2;

/// The calibration file in an index directory.
pub const CAL_FILE: &str = "oneprice-calibration.json";

/// The fewest example queries a calibration may be made from and still turn the stop on (below it the reader keeps
/// today's stop). Set from how far delivered recall missed its target as the number of example queries fell
/// (`impl/item4-onestop/RESULTS.md`, "How many example queries").
pub const MIN_QUERIES: usize = 500;

/// The file of the calibration named `name` in an index directory: `CAL_FILE` for "default", else
/// `oneprice-calibration-NAME.json` (an index serving two kinds of queries keeps one each and chooses which is active).
pub fn cal_file(name: &str) -> String {
    if name == "default" { CAL_FILE.to_string() } else { format!("oneprice-calibration-{name}.json") }
}

impl Calibration {
    /// As JSON (the index directory's `CAL_FILE`).
    pub fn to_json(&self) -> String {
        let t: Vec<serde_json::Value> = self.targets.iter().enumerate().map(|(i, &(r, g, k, rows))| {
            let (m, f, sig, us) = self.rules.get(i).copied().unwrap_or((16, 1.15, f64::NAN, f64::NAN));
            serde_json::json!({"recall": r, "gamma": g, "kappa": k, "rows": rows, "m": m, "f": f, "sigmas": sig, "cost_us": us,
                               "psi_today": self.psi_today.get(i)})
        }).collect();
        let op = self.op.map(|o| serde_json::json!({"m": o.m, "f": o.f, "width_psi": o.width_psi, "width_slope": o.width_slope, "width_offset": o.width_offset}));
        let mut v = serde_json::json!({"targets": t, "source": self.source, "queries": self.queries, "k": self.k, "warning": self.warning, "rule": op, "refined": self.refined,
                                     "format": CAL_FORMAT, "unreached": self.unreached});
        // no curve, no key (an old calibration of one k reads back as it was written)
        if !self.curve.is_empty() {
            v["curve"] = self.curve.iter().map(|p| serde_json::json!({"k": p.k, "gammas": p.gammas, "psi_today": p.psi_today})).collect();
        }
        serde_json::to_string_pretty(&v).unwrap()
    }

    pub fn from_json(s: &str) -> Result<Calibration, String> {
        let v: serde_json::Value = serde_json::from_str(s).map_err(|e| e.to_string())?;
        let num = |x: &serde_json::Value, k: &str| x[k].as_f64().ok_or_else(|| format!("the calibration has no number {k}"));
        let (mut targets, mut rules, mut psi_today) = (Vec::new(), Vec::new(), Vec::new());
        for x in v["targets"].as_array().ok_or("the calibration has no targets")? {
            targets.push((num(x, "recall")?, num(x, "gamma")?, num(x, "kappa")?, num(x, "rows")?));
            rules.push((x["m"].as_u64().unwrap_or(16) as usize, x["f"].as_f64().unwrap_or(1.15), x["sigmas"].as_f64().unwrap_or(f64::NAN),
                        x["cost_us"].as_f64().unwrap_or(f64::NAN)));
            if let Some(p) = x["psi_today"].as_f64() {
                psi_today.push(p);
            }
        }
        let op = v["rule"].as_object().map(|o| OnePrice {
            kappa: 16.0,
            m: o["m"].as_u64().unwrap_or(16) as usize,
            f: o["f"].as_f64().unwrap_or(1.15),
            width_psi: o["width_psi"].as_f64().unwrap_or(super::adaptive::PSI),
            width_slope: o["width_slope"].as_f64().unwrap_or(0.0),
            width_offset: o["width_offset"].as_f64().unwrap_or(0.0),
        });
        let mut curve = Vec::new();
        if let Some(c) = v["curve"].as_array() {
            let nums = |x: &serde_json::Value, key: &str| -> Result<Vec<f64>, String> {
                x[key].as_array().ok_or_else(|| format!("a curve point has no {key}"))?.iter().map(|y| y.as_f64().ok_or_else(|| format!("a curve point's {key} holds a non-number"))).collect()
            };
            for x in c {
                let p = KPoint { k: x["k"].as_u64().ok_or("a curve point has no k")? as usize, gammas: nums(x, "gammas")?, psi_today: nums(x, "psi_today")? };
                if p.k == 0 || p.gammas.len() != targets.len() || p.psi_today.len() != targets.len() {
                    return Err(format!("curve point at k {} does not hold one gamma and one psi a target", p.k));
                }
                curve.push(p);
            }
            curve.sort_by_key(|p| p.k);
            if let Some(w) = curve.windows(2).find(|w| w[0].k == w[1].k) {
                return Err(format!("the curve holds k {} twice", w[0].k));
            }
        }
        let mut unreached = Vec::new();
        for x in v["unreached"].as_array().map_or(&[][..], |a| a.as_slice()) {
            match (x[0].as_u64(), x[1].as_f64()) {
                (Some(k), Some(r)) => unreached.push((k as usize, r)),
                _ => return Err("an unreached target is not a (k, recall) pair".into()),
            }
        }
        let stale = v["format"].as_u64().unwrap_or(1) < CAL_FORMAT;
        Ok(Calibration { targets, rules, psi_today, source: v["source"].as_str().unwrap_or("").into(), queries: v["queries"].as_u64().unwrap_or(0) as usize,
                         k: v["k"].as_u64().unwrap_or(0) as usize,
                         warning: v["warning"].as_str().map(|s| s.to_string()), op, refined: v["refined"].as_bool().unwrap_or(false), curve,
                         unreached, stale })
    }

    /// A calibration across k's kappa at (effective) k: its own kappa up to its own k, then scaled down so that
    /// kappa k stays at its own k's value, but not below 1 (replayed: at k 200 to 1,000 LAION image read 1.04 to 1.27
    /// times today's rows at the own kappa 16, 0.74 to 0.99 at kappa 1).
    pub fn kappa_at(&self, k: f64) -> f64 {
        let k0 = self.targets.first().map_or(16.0, |t| t.2);
        if self.k == 0 || k <= self.k as f64 {
            k0
        } else {
            (k0 * self.k as f64 / k).clamp(k0.min(1.0), k0)
        }
    }

    /// The gamma and settings the stop reads with at (effective) k `k` for the dial `dial` (a gamma of the own k), not
    /// checking `usable` (approximate k-NN does first, `Adaptive::oneprice_route`; a caller handing the gamma on as a
    /// psi must too: an unusable calibration's gammas are not its targets'): the
    /// one reader of a calibration's settings, the own k read as every other k. `dial_at`'s gamma and width,
    /// `kappa_at`'s kappa, the rule's m and f (one rule for every target). Err: "no k range" (no curve across k),
    /// "k out of range" (`k` outside the stored k).
    pub fn op_at(&self, dial: f64, k: f64) -> Result<(f64, OnePrice), &'static str> {
        let (g, w) = self.dial_at(dial, k)?;
        let base = self.op.unwrap_or_default();
        let (m, f) = self.rules.first().map_or((base.m, base.f), |r| (r.0, r.1));
        Ok((g, OnePrice { kappa: self.kappa_at(k), m, f, width_psi: w, width_slope: 0.0, width_offset: 0.0 }))
    }

    /// The k a calibration across k covers, first and last (None: fewer than two stored k, a calibration of one k).
    pub fn k_range(&self) -> Option<(usize, usize)> {
        if self.curve.len() < 2 {
            return None;
        }
        Some((self.curve.first()?.k, self.curve.last()?.k))
    }

    /// The gamma and the level width's psi the stop reads with for a query at (effective) k `k`, the dial being a
    /// gamma of the calibration's own k (`self.k`, the psi argument as `dial` gives it): the dial's place among the
    /// targets' gammas at the calibration's own k (piecewise linear between them; below the first or above the last,
    /// its offset from that end, carried unchanged to gamma and times the width line's slope to psi), the same
    /// place among each stored k's gammas and psis, then piecewise linear in ln k between the two stored k around `k`.
    /// Err: "no k range" (a calibration of one k), "k out of range" (`k` before the first stored k or past the last:
    /// only the stored range was validated, so nothing is extrapolated).
    fn dial_at(&self, dial: f64, k: f64) -> Result<(f64, f64), &'static str> {
        let (lo, hi) = self.k_range().ok_or("no k range")?;
        if !(k >= lo as f64 && k <= hi as f64) {
            return Err("k out of range");
        }
        let own = self.curve.iter().find(|p| p.k == self.k && !p.gammas.is_empty()).ok_or("no k range")?;
        let g = &own.gammas;
        let n = g.len();
        let (i, t, off) = if dial <= g[0] {
            (0, 0.0, dial - g[0])
        } else if dial >= g[n - 1] {
            (n - 1, 0.0, dial - g[n - 1])
        } else {
            let i = (0..n - 1).find(|&i| dial <= g[i + 1]).unwrap();
            let d = g[i + 1] - g[i];
            (i, if d > 0.0 { (dial - g[i]) / d } else { 0.0 }, 0.0)
        };
        let at = |v: &[f64]| if i + 1 < n { v[i] + t * (v[i + 1] - v[i]) } else { v[i] };
        let j = self.curve.partition_point(|p| (p.k as f64) < k).min(self.curve.len() - 1);
        let (gk, pk) = if self.curve[j].k as f64 == k || j == 0 {
            (at(&self.curve[j].gammas), at(&self.curve[j].psi_today))
        } else {
            let (a, b) = (&self.curve[j - 1], &self.curve[j]);
            let w = (k / a.k as f64).ln() / (b.k as f64 / a.k as f64).ln();
            let (ga, gb, pa, pb) = (at(&a.gammas), at(&b.gammas), at(&a.psi_today), at(&b.psi_today));
            (ga + w * (gb - ga), pa + w * (pb - pa))
        };
        let slope = self.op.map_or(0.0, |o| o.width_slope);
        Ok((gk + off, (pk + slope * off).max(0.0)))
    }

    /// Whether the stop may run by this calibration at all, before any k is looked at: a target ("empty calibration"),
    /// at least `MIN_QUERIES` example queries ("too few queries"), and a curve of at least two stored k with the own k
    /// stored ("no k range": a calibration of one k, or a file written before calibrations stored their k), every
    /// target reached by the refinement ("target not reached": `unreached`; its stored gamma is a ceiling, not the
    /// target's), and a file of the current format ("stale calibration": older than `CAL_FORMAT`; calibrate again).
    /// Whether it covers a query's k is `op_at`'s to say. A calibration that fails here is never used.
    pub fn usable(&self) -> Result<(), &'static str> {
        if self.targets.is_empty() || self.op.is_none() {
            Err("empty calibration")
        } else if self.stale {
            Err("stale calibration")
        } else if !self.unreached.is_empty() {
            Err("target not reached")
        } else if self.queries < MIN_QUERIES {
            Err("too few queries")
        } else if self.k == 0 || self.k_range().is_none() {
            Err("no k range")
        } else {
            Ok(())
        }
    }

    /// The gamma, kappa, m and f for a target recall: the stored target's, or the next higher one's when it is not
    /// stored. Not checked against `usable`, as `op_at`.
    pub fn dial_rule(&self, recall: f64) -> Option<(f64, f64, usize, f64)> {
        let mut t: Vec<(usize, (f64, f64, f64, f64))> = self.targets.iter().copied().enumerate().collect();
        t.sort_by(|a, b| a.1 .0.total_cmp(&b.1 .0));
        t.iter().find(|x| x.1 .0 >= recall - 1e-12).map(|&(i, x)| {
            let (m, f, _, _) = self.rules.get(i).copied().unwrap_or((16, 1.15, 0.0, 0.0));
            (x.1, x.2, m, f)
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ln_sf_matches_reference_values() {
        // Phi-bar from a high-precision table
        for (z, p) in [(0.0, 0.5), (1.0, 0.158_655_253_931_457), (-2.0, 0.977_249_868_051_821), (3.0, 1.349_898_031_630_09e-3),
                       (6.0, 9.865_876_450_376_98e-10), (10.0, 7.619_853_024_160_53e-24), (-6.0, 1.0 - 9.865_876_450_376_98e-10)] {
            let e = (ln_sf(z) - f64::ln(p)).abs();
            assert!(e < 2e-7, "ln Phi-bar({z}) = {}, reference {}", ln_sf(z), f64::ln(p));
        }
    }

    fn lcg(s: &mut u64) -> f64 {
        *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        (*s >> 11) as f64 / (1u64 << 53) as f64
    }

    /// Newton from the reader's start agrees with the gate's 36-step bisection to 1e-4 (in fact to the bisection's own
    /// resolution) on random sets of clusters shaped as the data's: scores in [-0.2, 0.9], spreads 0.02 to 0.12,
    /// 200 to 5,000 rows, 1 to 1,000 clusters, kappa k from 10 to 160.
    #[test]
    fn newton_agrees_with_bisection() {
        let mut s = 7u64;
        for case in 0..400 {
            let kc = 1 + (lcg(&mut s) * 1000.0) as usize;
            let mu: Vec<f64> = (0..kc).map(|_| -0.2 + 1.1 * lcg(&mut s)).collect();
            let sg: Vec<f64> = (0..kc).map(|_| 0.02 + 0.1 * lcg(&mut s)).collect();
            let n: Vec<f64> = (0..kc).map(|_| (200.0 + 4800.0 * lcg(&mut s)).round()).collect();
            let target = [10.0, 40.0, 160.0][case % 3];
            let mut u: Vec<f64> = mu.iter().zip(&sg).map(|(&m, &g)| m + 4.0 * g).collect();
            u.sort_by(|a, b| b.total_cmp(a));
            let t0 = u[9.min(kc - 1)];
            let (tn, it) = tau_newton(&mu, &sg, &n, target, t0, 60);
            if n.iter().sum::<f64>() <= target {
                assert_eq!(tn, f64::NEG_INFINITY);
                continue;
            }
            let tb = tau_bisect(&mu, &sg, &n, target, 36);
            assert!((tn - tb).abs() < 1e-4, "case {case}: K {kc}, newton {tn} ({it} steps), bisection {tb}");
            assert!(it <= 30, "case {case}: {it} steps");
        }
    }

    /// An adverse start (far above or below the root) still converges, by the bracket.
    #[test]
    fn newton_converges_from_any_start() {
        let mu = [0.5, 0.4, 0.3, 0.1];
        let sg = [0.05, 0.08, 0.1, 0.02];
        let n = [2000.0, 1500.0, 3000.0, 800.0];
        let tb = tau_bisect(&mu, &sg, &n, 10.0, 60);
        for t0 in [-5.0, -0.3, 0.0, 0.6, 1.0, 3.0, 20.0] {
            let (tn, _) = tau_newton(&mu, &sg, &n, 10.0, t0, 200);
            assert!((tn - tb).abs() < 1e-8, "start {t0}: {tn} against {tb}");
        }
    }

    #[test]
    fn gamma_for_takes_the_least_gamma_reaching_the_target() {
        let q = |g: &[f64], f: &[f64]| CalQuery { gamma_c: g.to_vec(), rows: vec![100.0; g.len()], found: f.to_vec(), gamma_s: vec![f64::NEG_INFINITY; g.len()],
                                                   cost: vec![2.0; g.len()] };
        let qs = [q(&[1.0, 2.0, 3.0], &[6.0, 3.0, 1.0]), q(&[1.5, 2.5], &[9.0, 1.0])];
        // recall after 1.0: 6/20; 1.5: 15/20; 2.0: 18/20; 2.5: 19/20; 3.0: 20/20
        assert_eq!(gamma_for(&qs, 10, 0.75), Some((1.5, 100.0)));
        assert_eq!(gamma_for(&qs, 10, 0.9), Some((2.0, 150.0)));
        assert_eq!(gamma_for(&qs, 10, 1.0), Some((3.0, 250.0)));
        assert_eq!(gamma_for(&qs[..1], 10, 1.01), None);
        // every cluster priced first: 5 sigmas over 2 queries; read at gamma 2: 3 clusters at 2 us
        assert_eq!(cost_at(&qs, 2.0, 1.0), (2.5, (6.0 + 5.0) / 2.0));
        let c = Calibration { targets: vec![(0.9, 2.0, 16.0, 1.0), (0.95, 2.5, 4.0, 2.0)], rules: vec![(16, 1.15, 10.0, 100.0), (8, 1.0, 12.0, 120.0)],
                              psi_today: vec![4.0, 5.0], source: "x".into(), queries: 2, k: 10, warning: None, op: Some(OnePrice::default()), refined: false,
                              curve: Vec::new(), ..Default::default() };
        assert!(!c.to_json().contains("curve"), "a calibration of one k is written as before");
        let d = Calibration::from_json(&c.to_json()).unwrap();
        assert_eq!(d.targets, c.targets);
        assert_eq!(d.k, 10);
        assert_eq!(d.dial_rule(0.93), Some((2.5, 4.0, 8, 1.0)));
        assert_eq!(d.rules, c.rules);
        assert_eq!(d.psi_today, c.psi_today);
        assert_eq!(d.dial_rule(0.99), None);
        assert_eq!(d.op_at(2.0, 10.0).map(|x| x.0), Err("no k range"));
        // a calibration of one k is never used, at its own k either
        let enough = Calibration { queries: MIN_QUERIES, ..d.clone() };
        assert_eq!(enough.usable(), Err("no k range"));
        assert_eq!(enough.op_at(2.0, 1.0).map(|x| x.0), Err("no k range"));
    }

    /// A calibration across k: read back from JSON; at a stored k and a target's gamma, that k's gamma and psi; between
    /// stored k, linear in ln k; between targets, linear in the dial's place; past the targets, the offset carried; k
    /// outside the stored k refused.
    #[test]
    fn the_curve_reads_gamma_at_any_k() {
        let mut c = Calibration { targets: vec![(0.9, 2.0, 16.0, 1.0), (0.95, 3.0, 16.0, 2.0)], rules: vec![(8, 1.0, 1.0, 1.0); 2], psi_today: vec![4.0, 5.0],
                                  source: "x".into(), queries: 600, k: 10, warning: None,
                                  op: Some(OnePrice { width_slope: 2.0, width_offset: 0.0, ..OnePrice::default() }), refined: true, curve: Vec::new(),
                                  ..Default::default() };
        c.curve = vec![KPoint { k: 1, gammas: vec![3.0, 4.0], psi_today: vec![5.0, 6.0] }, KPoint { k: 10, gammas: vec![2.0, 3.0], psi_today: vec![4.0, 5.0] },
                       KPoint { k: 100, gammas: vec![1.0, 2.5], psi_today: vec![3.0, 4.0] }];
        let d = Calibration::from_json(&c.to_json()).unwrap();
        assert_eq!(d.curve, c.curve);
        assert_eq!(d.k_range(), Some((1, 100)));
        let close = |a: (f64, f64), b: (f64, f64)| (a.0 - b.0).abs() < 1e-12 && (a.1 - b.1).abs() < 1e-12;
        assert!(close(d.dial_at(2.0, 1.0).unwrap(), (3.0, 5.0)));
        assert!(close(d.dial_at(3.0, 100.0).unwrap(), (2.5, 4.0)));
        // halfway in ln k between 10 and 100, halfway between the targets
        let (g, p) = d.dial_at(2.5, 10f64.powf(1.5)).unwrap();
        assert!((g - 0.5 * (2.5 + 1.75)).abs() < 1e-12 && (p - 0.5 * (4.5 + 3.5)).abs() < 1e-12, "{g} {p}");
        // below the first target: the offset carried, psi by the width line's slope
        assert!(close(d.dial_at(1.5, 100.0).unwrap(), (0.5, 2.0)));
        assert_eq!(d.dial_at(2.0, 0.5), Err("k out of range"));
        // nothing past the last stored k
        assert_eq!(d.dial_at(2.0, 100.5), Err("k out of range"));
        assert_eq!(d.usable(), Ok(()));
        for k in [1.0, 3.0, 100.0] {
            assert!(d.op_at(2.0, k).is_ok(), "k {k}");
        }
        assert_eq!(d.op_at(2.0, 101.0).map(|x| x.0), Err("k out of range"));
        assert_eq!(d.op_at(2.0, 0.5).map(|x| x.0), Err("k out of range"));
        // kappa: the own one (16) up to the own k, then kappa k held at 160, not below 1
        assert_eq!((d.kappa_at(1.0), d.kappa_at(10.0), d.kappa_at(40.0), d.kappa_at(100.0), d.kappa_at(1000.0)), (16.0, 16.0, 4.0, 1.6, 1.0));
        let (g, op) = d.op_at(2.5, 40.0).unwrap();
        assert_eq!((g, op.width_psi), d.dial_at(2.5, 40.0).unwrap());
        assert_eq!((op.kappa, op.m, op.f, op.width_slope), (4.0, 8, 1.0, 0.0));
    }

    /// A curve of one stored k is a calibration of one k: no k range, never used; a curve holding a k twice is refused.
    #[test]
    fn a_one_point_curve_is_unusable_and_a_duplicate_k_refused() {
        let c = Calibration { targets: vec![(0.9, 2.0, 16.0, 1.0), (0.95, 3.0, 16.0, 2.0)], rules: vec![(8, 1.0, 1.0, 1.0); 2], psi_today: vec![4.0, 5.0],
                              source: "x".into(), queries: MIN_QUERIES, k: 10, warning: None, op: Some(OnePrice::default()), refined: true,
                              curve: vec![KPoint { k: 10, gammas: vec![2.0, 3.0], psi_today: vec![4.0, 5.0] }], ..Default::default() };
        let d = Calibration::from_json(&c.to_json()).unwrap();
        assert_eq!(d.curve.len(), 1);
        assert_eq!(d.k_range(), None);
        assert_eq!(d.usable(), Err("no k range"));
        assert_eq!(d.op_at(2.0, 10.0).map(|x| x.0), Err("no k range"));
        let mut two = c.clone();
        two.curve.push(KPoint { k: 30, gammas: vec![1.5, 2.5], psi_today: vec![3.0, 4.0] });
        assert_eq!(Calibration::from_json(&two.to_json()).unwrap().usable(), Ok(()));
        two.curve[1].k = 10;
        let e = Calibration::from_json(&two.to_json()).unwrap_err();
        assert!(e.contains("k 10 twice"), "{e}");
    }

    /// A file written before `CAL_FORMAT` (no "format": its truth read off exact k-NN's unordered answer) reads back
    /// stale and is never used; targets the refinement did not reach survive JSON and turn the stop off.
    #[test]
    fn stale_and_unreached_calibrations_are_never_used() {
        let mut c = Calibration { targets: vec![(0.9, 2.0, 16.0, 1.0), (0.95, 3.0, 16.0, 2.0)], rules: vec![(8, 1.0, 1.0, 1.0); 2], psi_today: vec![4.0, 5.0],
                                  source: "x".into(), queries: MIN_QUERIES, k: 10, op: Some(OnePrice::default()), refined: true,
                                  curve: vec![KPoint { k: 10, gammas: vec![2.0, 3.0], psi_today: vec![4.0, 5.0] },
                                              KPoint { k: 30, gammas: vec![1.5, 2.5], psi_today: vec![3.0, 4.0] }], ..Default::default() };
        let d = Calibration::from_json(&c.to_json()).unwrap();
        assert!(!d.stale);
        assert_eq!(d.usable(), Ok(()));
        // the same file as written before the format was stored
        let mut v: serde_json::Value = serde_json::from_str(&c.to_json()).unwrap();
        v.as_object_mut().unwrap().remove("format");
        v.as_object_mut().unwrap().remove("unreached");
        let old = Calibration::from_json(&v.to_string()).unwrap();
        assert!(old.stale);
        assert_eq!(old.usable(), Err("stale calibration"));
        assert_eq!(old.curve, c.curve, "a stale file still reads back whole");
        c.unreached = vec![(30, 0.95)];
        let d = Calibration::from_json(&c.to_json()).unwrap();
        assert_eq!(d.unreached, vec![(30, 0.95)]);
        assert_eq!(d.usable(), Err("target not reached"));
    }

    /// The dispersion of a visible set over the clusters: 0 when every cluster holds exactly its share, about 1 for a
    /// random draw, large for a set held in a quarter of the clusters.
    #[test]
    fn dispersion_tells_a_random_draw_from_a_clustered_set() {
        let n = vec![200usize; 400];
        let exact: Vec<usize> = n.iter().map(|&x| x / 4).collect();
        assert_eq!(dispersion(&n, &exact), (20_000, 0.0));
        let mut s = 3u64;
        let draw: Vec<usize> = n.iter().map(|&x| (0..x).filter(|_| lcg(&mut s) < 0.25).count()).collect();
        let (_, d) = dispersion(&n, &draw);
        assert!((0.8..1.2).contains(&d), "a random draw: {d}");
        let held: Vec<usize> = (0..400).map(|c| if c < 100 { 200 } else { 0 }).collect();
        assert!(dispersion(&n, &held).1 > 100.0);
        assert_eq!(dispersion(&n, &n).1, 0.0);
        assert_eq!(dispersion(&n, &vec![0; 400]), (0, 0.0));
    }
}
