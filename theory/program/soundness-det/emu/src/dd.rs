//! Double-double arithmetic (about 106 bits), enough to take the references of the f64 and f32 quantities checked.
#[derive(Clone, Copy, Debug)]
pub struct DD(pub f64, pub f64);
#[inline]
fn two_sum(a: f64, b: f64) -> (f64, f64) {
    let s = a + b;
    let bb = s - a;
    (s, (a - (s - bb)) + (b - bb))
}
#[inline]
fn two_prod(a: f64, b: f64) -> (f64, f64) {
    let p = a * b;
    (p, a.mul_add(b, -p))
}
impl DD {
    pub const ZERO: DD = DD(0.0, 0.0);
    pub fn from(a: f64) -> DD {
        DD(a, 0.0)
    }
    pub fn add(self, o: DD) -> DD {
        let (s, e) = two_sum(self.0, o.0);
        let e = e + self.1 + o.1;
        let (s, e) = two_sum(s, e);
        DD(s, e)
    }
    pub fn sub(self, o: DD) -> DD {
        self.add(DD(-o.0, -o.1))
    }
    pub fn mul(self, o: DD) -> DD {
        let (p, e) = two_prod(self.0, o.0);
        let e = e + self.0 * o.1 + self.1 * o.0;
        let (p, e) = two_sum(p, e);
        DD(p, e)
    }
    pub fn mulf(self, b: f64) -> DD {
        self.mul(DD::from(b))
    }
    pub fn addf(self, b: f64) -> DD {
        self.add(DD::from(b))
    }
    pub fn prod(a: f64, b: f64) -> DD {
        let (p, e) = two_prod(a, b);
        DD(p, e)
    }
    pub fn f(self) -> f64 {
        self.0 + self.1
    }
    pub fn abs(self) -> DD {
        if self.0 < 0.0 || (self.0 == 0.0 && self.1 < 0.0) { DD(-self.0, -self.1) } else { self }
    }
    pub fn sqrt(self) -> DD {
        if self.0 <= 0.0 {
            return DD::ZERO;
        }
        let x = self.0.sqrt();
        // one Newton step: x + (a - x^2) / (2x)
        let r = self.sub(DD::prod(x, x));
        DD::from(x).addf(r.f() / (2.0 * x))
    }
}
/// sum a_i b_i in double-double.
pub fn dot(a: impl Iterator<Item = (f64, f64)>) -> DD {
    let mut s = DD::ZERO;
    for (x, y) in a {
        s = s.add(DD::prod(x, y));
    }
    s
}
