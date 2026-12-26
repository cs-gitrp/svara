//! A tabla, played by rule instead of from recordings.
//!
//! Each drum head is a handful of modes that ring and die away. A stroke puts energy into some of them and rests a finger on
//! others, so a ringing Na is really choked by the dry Ti that follows, as on the skin. The black patch of the dayan makes its
//! first modes stand in nearly whole-number steps (Raman, 1934), which is why this drum can be tuned to a note at all: here, to
//! the player's Sa. How strongly each mode speaks and how long it rings was measured on a recorded tabla.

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
    /// The note of the dayan, in hertz.
    high: f32,
    /// Resting pitch of the bayan, in hertz.
    low: f32,
    /// The heel of the left hand: how far up it pressed the note, and how long ago, in seconds.
    press: f32,
    pressed: f32,
}

// Fitted to a recorded tabla (mmiron's kit, CC0, freesound.org pack 8162, two or three takes of each stroke) by the search in
// `backend/ml/src/svara_ml/strokes.py`, which also measures how far each lands from the recordings.
const NA: Touch = Touch {
    gives: [0.0493, 0.0239, 0.2708, 0.2239, 0.0609, 0.012, 0.1388, 0.0907, 0.1609],
    rings: [0.1727, 0.2105, 0.0644, 0.0428, 0.0051, 0.0162, 0.0209, 0.0095, 0.0082],
    contact: 0.0003,
    noise: (0.358, 0.005, 1944.0),
};
const TIN: Touch = Touch {
    gives: [0.6641, 0.0529, 0.0373, 0.0705, 0.0014, 0.0052, 0.0573, 0.0304, 0.0344],
    rings: [0.0054, 0.2926, 0.0401, 0.0332, 0.0037, 0.0392, 0.0186, 0.0101, 0.0127],
    contact: 0.0004,
    noise: (0.337, 0.0054, 2232.0),
};
const TUN: Touch = Touch {
    gives: [0.7746, 0.0472, 0.5574, 0.2456, 0.1889, 0.8219, 0.052, 0.0142, 0.751],
    rings: [0.3256, 0.4217, 0.0699, 0.0366, 0.0086, 0.0236, 0.0067, 0.0125, 0.0205],
    contact: 0.002,
    noise: (0.274, 0.0059, 1343.0),
};
const TE: Touch = Touch {
    gives: [0.4693, 0.0645, 0.0968, 0.0388, 0.0645, 0.0181, 0.0722, 0.098, 0.0369],
    rings: [0.0058, 0.0045, 0.0061, 0.0047, 0.01, 0.0176, 0.0059, 0.0065, 0.0094],
    contact: 0.0003,
    noise: (0.182, 0.0045, 1917.0),
};
const RE: Touch = Touch {
    gives: [0.4846, 0.0051, 0.0425, 0.0348, 0.0325, 0.2549, 0.0701, 0.3754, 0.0034],
    rings: [0.0106, 0.0283, 0.0214, 0.003, 0.0106, 0.0151, 0.0344, 0.0088, 0.0043],
    contact: 0.0009,
    noise: (0.211, 0.0105, 1217.0),
};
const GE: Touch = Touch {
    gives: [0.6802, 0.0351, 0.1157, 1.8606, 0.1296, 0.0363, 0.1399, 0.0872, 1.0878],
    rings: [0.2596, 0.687, 0.2695, 0.0581, 0.2308, 0.0425, 0.0806, 0.119, 0.0345],
    contact: 0.0037,
    noise: (0.663, 0.0066, 736.0),
};
const KA: Touch = Touch {
    gives: [0.5308, 0.0711, 0.0272, 0.0103, 0.0714, 0.0159, 0.0458, 0.0543, 0.2589],
    rings: [0.0109, 0.0141, 0.0177, 0.0045, 0.003, 0.0203, 0.0105, 0.0074, 0.0087],
    contact: 0.0009,
    noise: (0.216, 0.0117, 864.0),
};

impl Tabla {
    /// A pair tuned to `sa`, in hertz.
    pub fn new(rate: f32, sa: f32) -> Self {
        let mut t = Self {
            rate,
            right: Head::new([1.125, 2.0, 3.0, 4.06, 4.83, 5.22, 6.2, 7.4, 9.4], 0x5a17),
            left: Head::new([1.0, 1.9, 2.82, 3.02, 3.68, 4.03, 4.8, 5.02, 6.2], 0x9e37),
            high: 0.0,
            low: 0.0,
            press: 0.0,
            pressed: 1.0,
        };
        t.tune(sa);
        t
    }

    /// Tunes the ring of the dayan to the octave of `sa` that suits a real drum, and the bayan below it as on the drums we measured.
    pub fn tune(&mut self, sa: f32) {
        let mut ring = sa;
        while ring < 246.0 {
            ring *= 2.0;
        }
        while ring >= 492.0 {
            ring *= 0.5;
        }
        // on the recorded drum (Sa near C#4) the ringing modes stand at 2, 3 and 4 times the note itself
        self.high = ring;
        // the recorded bayan rests a twelfth below the dayan; on a high one that is too high for a bayan
        self.low = if ring < 354.0 { ring / 3.0 } else { ring / 4.0 };
    }

    /// The note the dayan rings at, in hertz.
    pub fn note(&self) -> f32 {
        self.high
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
                // the heel is pressed in when the finger lands, and lets go: the note falls from about 122 to 92 Hz
                self.press = 0.08 + 0.26 * force;
                self.pressed = 0.0;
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
        // held for a tenth of a second, then let go
        let bent = |since: f32| 1.0 + self.press * (-(since - 0.10).max(0.0) / 0.09).exp();
        let before = self.pressed;
        self.pressed = (before + n as f32 / self.rate).min(10.0);
        self.left.ring(&mut low[..n], self.low * bent(before), self.low * bent(self.pressed), self.rate);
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
    fn na_rings_on_twice_and_three_times_sa_within_five_cents() {
        let x = render(NA_BOL, 0.5);
        for (times, from) in [(2.0, 4800), (3.0, 1200)] {
            let mut best = (0.0, 0.0);
            for cents in -60..=60 {
                let v = at(&x[from..], times * 277.18 * 2f32.powf(cents as f32 / 1200.0));
                if v > best.1 {
                    best = (cents as f32, v);
                }
            }
            assert!(best.0.abs() <= 5.0, "{times}: {best:?}");
        }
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
