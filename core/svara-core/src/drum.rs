//! A tabla, played by rule instead of from recordings.
//!
//! Each drum head is a handful of modes that ring and die away. A stroke puts energy into some of them and rests a finger on
//! others, so a ringing Na is really choked by the dry Ti that follows, as on the skin. The black patch of the dayan makes its
//! first modes stand in whole-number steps (Raman, 1934), which is why this drum can be tuned to a note at all: here, to the
//! player's Sa.

use crate::taal::{Bol, Left, Right};

const MODES: usize = 9;

/// Small, fast, repeatable noise.
#[derive(Clone, Copy, Debug)]
pub struct Dice(u32);

impl Dice {
    /// The same seed gives the same throws.
    pub const fn new(seed: u32) -> Self {
        Self(seed | 1)
    }
    /// Between -1 and 1.
    pub fn throw(&mut self) -> f32 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 17;
        self.0 ^= self.0 << 5;
        self.0 as i32 as f32 / 2_147_483_648.0
    }
}

/// What one stroke does to a head.
#[derive(Clone, Copy)]
struct Touch {
    /// Energy given to each mode.
    gives: [f32; MODES],
    /// How long each mode rings afterwards, in seconds, to one e-th.
    rings: [f32; MODES],
    /// Length of the contact, in seconds. A soft finger is longer and duller.
    contact: f32,
    /// Loudness of the skin noise, its length in seconds and its colour in hertz.
    noise: (f32, f32, f32),
}

/// One head: modes as turning arrows, so that a stroke adds to what already rings.
#[derive(Clone)]
struct Head {
    ratios: [f32; MODES],
    re: [f32; MODES],
    im: [f32; MODES],
    fade: [f32; MODES],
    push: [f32; MODES],
    contact: (u32, u32),
    noise: (f32, f32),
    band: [f32; 2],
    tone: (f32, f32),
    dice: Dice,
}

impl Head {
    const fn new(ratios: [f32; MODES], seed: u32) -> Self {
        Self {
            ratios,
            re: [0.0; MODES],
            im: [0.0; MODES],
            fade: [0.0; MODES],
            push: [0.0; MODES],
            contact: (0, 1),
            noise: (0.0, 0.0),
            band: [0.0; 2],
            tone: (0.1, 0.5),
            dice: Dice::new(seed),
        }
    }

    fn strike(&mut self, touch: &Touch, force: f32, rate: f32) {
        // no two strokes are the same: the finger lands a hair elsewhere
        let hard = 0.55 + 0.45 * force;
        for m in 0..MODES {
            let near = 1.0 + 0.10 * self.dice.throw();
            // a harder stroke is brighter, not only louder
            let bright = hard.powf(m as f32 * 0.35);
            self.push[m] = touch.gives[m] * force * near * bright;
            self.fade[m] = (-1.0 / (touch.rings[m] * rate)).exp();
        }
        let n = (touch.contact * (1.25 - 0.4 * force) * rate).max(8.0) as u32;
        self.contact = (n, n);
        let (loud, length, colour) = touch.noise;
        self.noise = (loud * force * force, (-1.0 / (length * rate)).exp());
        let w = (core::f32::consts::TAU * colour / rate).min(1.2);
        self.tone = (w, 0.9);
    }

    /// Adds `out.len()` samples. `pitch` is the first mode in hertz, moving to `pitch_to` over the block.
    fn ring(&mut self, out: &mut [f32], pitch: f32, pitch_to: f32, rate: f32) {
        let n = out.len() as f32;
        let turn = core::f32::consts::TAU / rate;
        for m in 0..MODES {
            if self.contact.0 == 0 && self.re[m].abs() + self.im[m].abs() < 1e-6 {
                continue;
            }
            let (from, to) = (pitch * self.ratios[m] * turn, pitch_to * self.ratios[m] * turn);
            if from > 2.8 {
                continue;
            }
            let (mut c, mut s) = (from.cos(), from.sin());
            // turn the turning, for a gliding note
            let (dc, ds) = (((to - from) / n).cos(), ((to - from) / n).sin());
            let (mut re, mut im, fade) = (self.re[m], self.im[m], self.fade[m]);
            let (mut left, whole) = self.contact;
            let push = self.push[m];
            for o in out.iter_mut() {
                if left > 0 {
                    // the push of a finger: a smooth hump whose area is one
                    let x = left as f32 / whole as f32;
                    re += push * 6.0 * x * (1.0 - x) / whole as f32;
                    left -= 1;
                }
                (re, im) = (fade * (re * c - im * s), fade * (re * s + im * c));
                (c, s) = (c * dc - s * ds, c * ds + s * dc);
                *o += im;
            }
            self.re[m] = re;
            self.im[m] = im;
        }
        self.contact.0 = self.contact.0.saturating_sub(out.len() as u32);
        if self.noise.0 > 1e-5 {
            let (w, q) = self.tone;
            for o in out.iter_mut() {
                // a band of noise around the colour of the skin
                let x = self.dice.throw() * self.noise.0;
                self.band[0] += w * self.band[1];
                let high = x - self.band[0] - q * self.band[1];
                self.band[1] += w * high;
                *o += self.band[1];
                self.noise.0 *= self.noise.1;
            }
        }
    }
}

/// The pair of drums.
#[derive(Clone)]
pub struct Tabla {
    rate: f32,
    right: Head,
    left: Head,
    /// First mode of the dayan, in hertz.
    high: f32,
    /// Resting pitch of the bayan, in hertz.
    low: f32,
    /// The heel of the left hand: how far up it presses the note now, and where it is going.
    press: (f32, f32, f32),
}

const NA: Touch = Touch {
    gives: [0.05, 0.62, 0.50, 0.17, 0.10, 0.06, 0.035, 0.02, 0.01],
    rings: [0.05, 0.42, 0.33, 0.18, 0.11, 0.07, 0.05, 0.04, 0.03],
    contact: 0.0007,
    noise: (0.30, 0.0028, 4200.0),
};
const TIN: Touch = Touch {
    gives: [0.34, 0.50, 0.16, 0.06, 0.03, 0.015, 0.0, 0.0, 0.0],
    rings: [0.38, 0.50, 0.30, 0.14, 0.08, 0.05, 0.04, 0.03, 0.03],
    contact: 0.0014,
    noise: (0.10, 0.0030, 2600.0),
};
const TUN: Touch = Touch {
    gives: [0.95, 0.10, 0.08, 0.03, 0.02, 0.0, 0.0, 0.0, 0.0],
    rings: [0.55, 0.22, 0.16, 0.10, 0.06, 0.04, 0.03, 0.03, 0.03],
    contact: 0.0022,
    noise: (0.07, 0.0040, 1800.0),
};
const TE: Touch = Touch {
    gives: [0.42, 0.30, 0.26, 0.20, 0.14, 0.09, 0.05, 0.03, 0.02],
    rings: [0.014, 0.013, 0.011, 0.009, 0.008, 0.007, 0.006, 0.005, 0.005],
    contact: 0.0009,
    noise: (0.42, 0.0060, 1500.0),
};
const RE: Touch = Touch {
    gives: [0.30, 0.26, 0.22, 0.14, 0.10, 0.06, 0.03, 0.02, 0.01],
    rings: [0.012, 0.011, 0.010, 0.008, 0.007, 0.006, 0.005, 0.005, 0.005],
    contact: 0.0008,
    noise: (0.30, 0.0045, 2100.0),
};
const GE: Touch = Touch {
    gives: [1.35, 0.30, 0.16, 0.09, 0.05, 0.03, 0.02, 0.0, 0.0],
    rings: [0.46, 0.16, 0.09, 0.05, 0.03, 0.02, 0.02, 0.02, 0.02],
    contact: 0.0030,
    noise: (0.12, 0.0050, 900.0),
};
const KA: Touch = Touch {
    gives: [0.40, 0.34, 0.26, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02],
    rings: [0.018, 0.016, 0.013, 0.011, 0.010, 0.008, 0.007, 0.006, 0.005],
    contact: 0.0012,
    noise: (0.50, 0.0085, 1050.0),
};

impl Tabla {
    /// A pair tuned to `sa`, in hertz.
    pub fn new(rate: f32, sa: f32) -> Self {
        let mut t = Self {
            rate,
            right: Head::new([1.0, 2.0, 3.0, 4.01, 5.03, 6.06, 7.10, 8.2, 9.3], 0x5a17),
            left: Head::new([1.0, 1.72, 2.41, 3.05, 3.78, 4.6, 5.4, 6.3, 7.2], 0x9e37),
            high: 0.0,
            low: 0.0,
            press: (0.0, 0.0, 0.0),
        };
        t.tune(sa);
        t
    }

    /// Tunes the ring of the dayan to the octave of `sa` that suits a real drum, and the bayan near the Sa two octaves below.
    pub fn tune(&mut self, sa: f32) {
        let mut ring = sa;
        while ring < 246.0 {
            ring *= 2.0;
        }
        while ring >= 492.0 {
            ring *= 0.5;
        }
        // what we hear as the drum's note is its second mode
        self.high = ring / 2.0;
        let mut low = ring;
        while low > 112.0 {
            low *= 0.5;
        }
        self.low = low;
    }

    /// The note the dayan rings at, in hertz.
    pub fn note(&self) -> f32 {
        self.high * 2.0
    }

    /// One stroke, now.
    pub fn strike(&mut self, bol: Bol, force: f32) {
        let touch = match bol.right {
            Right::None => None,
            Right::Na => Some(&NA),
            Right::Tin => Some(&TIN),
            Right::Tun => Some(&TUN),
            Right::Te => Some(&TE),
            Right::Re => Some(&RE),
        };
        if let Some(touch) = touch {
            self.right.strike(touch, force, self.rate);
        }
        match bol.left {
            Left::None => {}
            Left::Ge => {
                self.left.strike(&GE, force, self.rate);
                // the heel presses in just after the stroke and lets go: the wah of the bayan
                self.press = (-0.10, 0.22 + 0.20 * force, 0.0);
            }
            Left::Ka => self.left.strike(&KA, force, self.rate),
        }
    }

    /// Adds the drums to the right and left hand of the listener.
    pub fn play(&mut self, left: &mut [f32], right: &mut [f32]) {
        debug_assert!(left.len() == right.len() && left.len() <= 128);
        let mut high = [0.0f32; 128];
        let mut low = [0.0f32; 128];
        let n = left.len();
        self.right.ring(&mut high[..n], self.high, self.high, self.rate);
        let from = self.low * (1.0 + self.press.0);
        let dt = n as f32 / self.rate;
        self.press.2 += dt;
        // press in over 90 ms, let go over 300
        let goal = if self.press.2 < 0.11 { self.press.1 } else { 0.0 };
        let speed = if self.press.2 < 0.11 { 0.045 } else { 0.16 };
        self.press.0 += (goal - self.press.0) * (1.0 - (-dt / speed).exp());
        self.left.ring(&mut low[..n], from, self.low * (1.0 + self.press.0), self.rate);
        for i in 0..n {
            left[i] += 0.42 * high[i] + 0.72 * low[i];
            right[i] += 0.62 * high[i] + 0.50 * low[i];
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn render(bol: Bol, seconds: f32) -> Vec<f32> {
        let mut t = Tabla::new(48_000.0, 277.18);
        t.strike(bol, 0.8);
        let mut out = Vec::new();
        for _ in 0..(seconds * 375.0) as usize {
            let (mut l, mut r) = ([0.0; 128], [0.0; 128]);
            t.play(&mut l, &mut r);
            out.extend_from_slice(&r);
        }
        out
    }

    /// Strength of one frequency.
    fn at(x: &[f32], hz: f32) -> f32 {
        let (mut c, mut s) = (0.0f64, 0.0f64);
        for (i, v) in x.iter().enumerate() {
            let w = core::f64::consts::TAU * f64::from(hz) * i as f64 / 48_000.0;
            c += f64::from(*v) * w.cos();
            s += f64::from(*v) * w.sin();
        }
        ((c * c + s * s).sqrt() / x.len() as f64) as f32
    }

    const NA_BOL: Bol = Bol { right: Right::Na, left: Left::None, word: 3 };
    const TE_BOL: Bol = Bol { right: Right::Te, left: Left::None, word: 9 };

    #[test]
    fn na_rings_at_sa_within_five_cents() {
        let x = render(NA_BOL, 0.5);
        let mut best = (0.0, 0.0);
        for cents in -60..=60 {
            let hz = 277.18 * 2f32.powf(cents as f32 / 1200.0);
            let v = at(&x[2400..], hz);
            if v > best.1 {
                best = (cents as f32, v);
            }
        }
        assert!(best.0.abs() <= 5.0, "{best:?}");
    }

    #[test]
    fn a_dry_stroke_is_dry_and_chokes_a_ringing_one() {
        let loud = |x: &[f32]| (x.iter().map(|v| v * v).sum::<f32>() / x.len() as f32).sqrt();
        let (na, te) = (render(NA_BOL, 0.4), render(TE_BOL, 0.4));
        assert!(loud(&te[7200..]) < 0.02 * loud(&na[7200..]));
        let mut t = Tabla::new(48_000.0, 277.18);
        let mut tail = [0.0f32; 128];
        t.strike(NA_BOL, 0.8);
        for block in 0..150 {
            if block == 20 {
                t.strike(TE_BOL, 0.6);
            }
            tail = [0.0; 128];
            let mut l = [0.0; 128];
            t.play(&mut l, &mut tail);
        }
        assert!(loud(&tail) < 0.02 * loud(&na[19_000..19_128]).max(1e-4));
    }

    #[test]
    fn it_is_tuned_to_any_sa() {
        for sa in [110.0, 146.8, 220.0, 293.7, 440.0] {
            let t = Tabla::new(48_000.0, sa);
            let octaves = (t.note() / sa).log2();
            assert!((octaves - octaves.round()).abs() < 1e-3 && (246.0..492.0).contains(&t.note()));
        }
    }

    #[test]
    fn it_never_blows_up() {
        let mut t = Tabla::new(44_100.0, 300.0);
        let mut top = 0.0f32;
        let bols = crate::taal::SPELLINGS;
        for i in 0..4000 {
            if i % 7 == 0 {
                let b = bols[i % bols.len()];
                t.strike(Bol { right: b.1, left: b.2, word: 0 }, 1.0);
            }
            let (mut l, mut r) = ([0.0; 128], [0.0; 128]);
            t.play(&mut l, &mut r);
            top = l.iter().chain(&r).fold(top, |m, v| m.max(v.abs()));
        }
        assert!(top.is_finite() && top < 4.0, "{top}");
    }
}
