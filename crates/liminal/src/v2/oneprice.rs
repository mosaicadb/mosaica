//! The one-price stop's arithmetic (the less-work handover, item 4; the reader is `adaptive::Adaptive::knn_oneprice`):
//! the normal upper tail, the plug-in threshold tau-hat and the dial's calibration from example queries. Approximate
//! k-NN runs the stop only where the index holds a calibration from at least `MIN_QUERIES` example queries
//! (`Calibration::usable`); otherwise today's stop answers, and the query's info says why (`AdaptiveInfo::fallback`).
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
/// that are priced first, those of largest mu + 4 rad s (16); `f`: the screen's margin on the cheap spread
/// (rad s scaled per query, see the reader) when deciding which further clusters get their sigma (1.15). The psi of the
/// index path's level widths and randomised-level dial (`KnnReader::with_width`, `Adaptive::dial`), `width(gamma)`:
/// `width_slope` gamma + `width_offset` (at least 0) when `width_slope` > 0, else `width_psi`. The default, 2 gamma - 1.6,
/// is the line through today's reader's psi against the stop's gamma at the same recall (0.9 / 0.95 / 0.99) over glove,
/// yahoo and LAION image and text at 1M (3 build seeds) and LAION image and text at 4.82M (84 points, rms 0.37 in psi;
/// `impl/item4-onestop/width_default.py`), so the two read inside a cluster alike and differ in which clusters they
/// read. A calibration with example queries fits the line to its index instead (`Adaptive::calibrate`). A fixed width
/// does not do: 4.5 caps LAION image at recall 0.976. The dial
/// gamma itself is the query's psi argument.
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

/// A calibration: per target recall, the gamma and kappa chosen, the rows a training query reads there (idealised:
/// whole clusters), and (`rules`, one a target) the rule's m and f chosen with them, the sigmas a query computes and its
/// modelled cost; what the queries were, and a warning when they were corpus rows (out-of-distribution queries need
/// their own sample: handover item 4, risk 3).
#[derive(Clone, Debug, Default)]
pub struct Calibration {
    pub targets: Vec<(f64, f64, f64, f64)>, // (recall, gamma, kappa, rows)
    pub rules: Vec<(usize, f64, f64, f64)>, // (m, f, sigmas, cost in us)
    /// per target, today's reader's psi delivering it on the calibration's queries (empty when the width was not fitted)
    pub psi_today: Vec<f64>,
    pub source: String,
    pub queries: usize,
    /// the k the calibration was fitted at (0: not stored, from a file written before it was): its gammas deliver their
    /// targets at this k only (recall@1 at a k = 10 calibration's 0.9 gamma was 0.62 to 0.71, `impl/filt1-onestop`),
    /// so a query at any other k takes today's stop
    pub k: usize,
    pub warning: Option<String>,
    pub op: Option<OnePrice>,
    /// whether each gamma was raised until the reader itself delivered its target on the training queries
    pub refined: bool,
}

/// The kappas a calibration chooses among.
pub const KAPPAS: [f64; 3] = [1.0, 4.0, 16.0];
/// The rule's m and f a calibration chooses among (with kappa, at the least modelled cost: rows read and sigmas
/// computed, by the index's measured constants).
pub const MS: [usize; 2] = [8, 16];
pub const FS: [f64; 3] = [1.0, 1.15, 1.3];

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
        serde_json::to_string_pretty(&serde_json::json!({"targets": t, "source": self.source, "queries": self.queries, "k": self.k, "warning": self.warning, "rule": op, "refined": self.refined})).unwrap()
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
        Ok(Calibration { targets, rules, psi_today, source: v["source"].as_str().unwrap_or("").into(), queries: v["queries"].as_u64().unwrap_or(0) as usize,
                         k: v["k"].as_u64().unwrap_or(0) as usize,
                         warning: v["warning"].as_str().map(|s| s.to_string()), op, refined: v["refined"].as_bool().unwrap_or(false) })
    }

    /// The gamma and kappa for a target recall: the stored target's, or the next higher one's when it is not stored.
    pub fn dial(&self, recall: f64) -> Option<(f64, f64)> {
        self.dial_rule(recall).map(|x| (x.0, x.1))
    }

    /// Whether the stop may run by this calibration: at least `MIN_QUERIES` example queries and a target; else why not.
    pub fn usable(&self) -> Result<(), &'static str> {
        if self.targets.is_empty() || self.op.is_none() {
            Err("empty calibration")
        } else if self.queries < MIN_QUERIES {
            Err("too few queries")
        } else {
            Ok(())
        }
    }

    /// `usable` for a query at k = `kk`: also the k the calibration was fitted at (`Calibration::k`).
    pub fn usable_at(&self, kk: usize) -> Result<(), &'static str> {
        self.usable()?;
        if self.k == 0 {
            Err("no k stored")
        } else if self.k != kk {
            Err("other k")
        } else {
            Ok(())
        }
    }

    /// The settings the stop reads with at dial gamma: the width fitted to the index (`op`) and the kappa, m and f of
    /// the target whose gamma is nearest.
    pub fn op_for(&self, gamma: f64) -> OnePrice {
        let base = self.op.unwrap_or_default();
        let i = (0..self.targets.len()).min_by(|&a, &b| (self.targets[a].1 - gamma).abs().total_cmp(&(self.targets[b].1 - gamma).abs()));
        match i {
            Some(i) => {
                let (m, f, _, _) = self.rules.get(i).copied().unwrap_or((base.m, base.f, 0.0, 0.0));
                OnePrice { kappa: self.targets[i].2, m, f, ..base }
            }
            None => base,
        }
    }

    /// `dial` with the rule's m and f: (gamma, kappa, m, f).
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
                              psi_today: vec![4.0, 5.0], source: "x".into(), queries: 2, k: 10, warning: None, op: Some(OnePrice::default()), refined: false };
        let d = Calibration::from_json(&c.to_json()).unwrap();
        assert_eq!(d.targets, c.targets);
        assert_eq!(d.k, 10);
        assert_eq!(d.dial(0.93), Some((2.5, 4.0)));
        assert_eq!(d.dial_rule(0.93), Some((2.5, 4.0, 8, 1.0)));
        assert_eq!(d.rules, c.rules);
        assert_eq!(d.psi_today, c.psi_today);
        assert_eq!(d.dial(0.99), None);
    }
}
