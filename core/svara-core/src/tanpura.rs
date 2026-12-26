//! A tanpura: four strings that never stop, each a stack of partials whose brightness slides down as it rings.
//!
//! The thread under the string on the bridge (jawari) makes the string buzz against the wood. What the ear hears is a peak that
//! starts high in the partials after the pluck and glides down through them. That glide is drawn here directly.

const PARTIALS: usize = 22;
const STRINGS: usize = 4;
/// Every tone a tanpura makes.
pub const TONES: usize = STRINGS * PARTIALS;

/// One partial of one string.
#[derive(Clone, Copy, Debug, Default)]
pub struct Tone {
    /// How far it turns in one sample, in radians.
    pub turn: f64,
    /// Where its arrow points at the next sample to be played.
    pub re: f32,
    /// See [`Tone::re`].
    pub im: f32,
    /// How loud it is now.
    pub level: f32,
}

#[derive(Clone)]
struct StringOf {
    hz: f32,
    since: f32,
    level: [f32; PARTIALS],
    re: [f32; PARTIALS],
    im: [f32; PARTIALS],
    pan: f32,
}

/// Four strings, plucked one after another for as long as it is on.
#[derive(Clone)]
pub struct Tanpura {
    rate: f32,
    strings: [StringOf; STRINGS],
    next: usize,
    wait: f32,
    /// Seconds for one round of the four strings.
    pub round: f32,
    /// Where the bridge sits: 0 dull, 1 bright.
    pub jawari: f32,
    gain: f32,
    /// Loudness to move to, 0 to 1.
    pub level: f32,
}

impl Tanpura {
    /// Strings tuned to `sa` in hertz; `first` is the first string as a ratio to the Sa below (3/2 for Pa, 4/3 for Ma).
    pub fn new(rate: f32, sa: f32, first: f32) -> Self {
        let string =
            |pan| StringOf { hz: 100.0, since: 99.0, level: [0.0; PARTIALS], re: [1.0; PARTIALS], im: [0.0; PARTIALS], pan };
        let mut t = Self {
            rate,
            strings: [string(-0.5), string(0.2), string(0.45), string(-0.1)],
            next: 0,
            wait: 0.0,
            round: 4.4,
            jawari: 0.55,
            gain: 0.0,
            level: 0.0,
        };
        t.tune(sa, first);
        t
    }

    /// Retunes without stopping.
    pub fn tune(&mut self, sa: f32, first: f32) {
        // tanpuras are made for low and for high voices, and none is higher or lower than these
        let mut middle = sa;
        while middle >= 250.0 {
            middle *= 0.5;
        }
        while middle < 92.5 {
            middle *= 2.0;
        }
        // the two middle strings are never quite the same: that is the slow beating
        for (s, ratio) in self.strings.iter_mut().zip([first * 0.5, 1.0, 1.0007, 0.5]) {
            s.hz = middle * ratio;
        }
    }

    /// Whether a note is one of its strings, or what several of them together may be taken for: the same note an octave or two below.
    pub fn has(&self, hz: f32) -> bool {
        self.strings.iter().any(|s| (1..=4).any(|n| (1200.0 * (hz * n as f32 / s.hz).log2()).abs() < 12.0))
    }

    /// Every partial of every string as it stands now.
    pub fn tones(&self) -> [Tone; TONES] {
        let mut out = [Tone::default(); TONES];
        for (s, tones) in self.strings.iter().zip(out.as_chunks_mut::<PARTIALS>().0) {
            for (k, t) in tones.iter_mut().enumerate() {
                let turn = core::f64::consts::TAU * f64::from(s.hz) * (k + 1) as f64 / f64::from(self.rate);
                if turn > 2.6 {
                    break;
                }
                *t = Tone { turn, re: s.re[k], im: s.im[k], level: s.level[k] };
            }
        }
        out
    }

    /// Adds the strings, and says which one was plucked just now and its pitch in hertz. Costs nothing once it has faded out.
    pub fn play(&mut self, left: &mut [f32], right: &mut [f32]) -> Option<(usize, f32)> {
        let n = left.len();
        let dt = n as f32 / self.rate;
        self.gain += (self.level - self.gain) * (1.0 - (-dt / 0.6).exp());
        if self.level == 0.0 && self.gain < 1e-4 {
            self.wait = 0.0;
            self.next = 0;
            return None;
        }
        self.wait -= dt;
        let mut plucked = None;
        if self.wait <= 0.0 && self.level > 0.0 {
            self.strings[self.next].since = 0.0;
            plucked = Some((self.next, self.strings[self.next].hz));
            // Pa . Sa . Sa . low Sa . . : the last string is given longer
            self.wait += self.round * if self.next == 3 { 0.34 } else { 0.22 };
            self.next = (self.next + 1) % STRINGS;
        }
        for s in &mut self.strings {
            s.since += dt;
            let peak = 3.0 + (9.0 + 8.0 * self.jawari) * (-s.since / 0.9).exp();
            let swell = 1.0 - (-s.since / 0.035).exp();
            for k in 0..PARTIALS {
                let number = (k + 1) as f32;
                let w = core::f32::consts::TAU * s.hz * number / self.rate;
                if w > 2.6 {
                    break;
                }
                let own = number.powf(-1.15) * (-s.since * (0.28 + 0.075 * number)).exp();
                let off = (number - peak) / (1.6 + 0.12 * peak);
                let buzz = 0.42 * self.jawari * (-0.5 * off * off).exp() * (-s.since * 0.55).exp() / (1.0 + 0.10 * number);
                let goal = swell * (own + buzz) * self.gain;
                let step = (goal - s.level[k]) / n as f32;
                let (c, si) = (w.cos(), w.sin());
                let (mut re, mut im, mut level) = (s.re[k], s.im[k], s.level[k]);
                let (gl, gr) = (0.055 * (1.0 - s.pan), 0.055 * (1.0 + s.pan));
                for (l, r) in left.iter_mut().zip(right.iter_mut()) {
                    (re, im) = (re * c - im * si, re * si + im * c);
                    level += step;
                    *l += gl * level * im;
                    *r += gr * level * im;
                }
                // keep the arrow at length one
                let fix = 1.5 - 0.5 * (re * re + im * im);
                s.re[k] = re * fix;
                s.im[k] = im * fix;
                s.level[k] = goal;
            }
        }
        plucked
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn render(t: &mut Tanpura, seconds: f32) -> Vec<f32> {
        let mut out = Vec::new();
        for _ in 0..(seconds * t.rate / 128.0) as usize {
            let (mut l, mut r) = ([0.0; 128], [0.0; 128]);
            t.play(&mut l, &mut r);
            out.extend_from_slice(&l);
        }
        out
    }

    #[test]
    fn silent_until_asked_and_silent_again_after() {
        let mut t = Tanpura::new(48_000.0, 138.59, 1.5);
        assert!(render(&mut t, 0.5).iter().all(|v| *v == 0.0));
        t.level = 1.0;
        assert!(render(&mut t, 2.0).iter().any(|v| v.abs() > 0.02));
        t.level = 0.0;
        render(&mut t, 8.0);
        assert!(render(&mut t, 0.5).iter().all(|v| *v == 0.0));
    }

    #[test]
    fn there_are_no_clicks() {
        let mut t = Tanpura::new(48_000.0, 138.59, 1.5);
        t.level = 1.0;
        let x = render(&mut t, 12.0);
        let jump = x.windows(2).map(|w| (w[1] - w[0]).abs()).fold(0.0, f32::max);
        let top = x.iter().fold(0.0f32, |m, v| m.max(v.abs()));
        assert!(jump < 0.35 * top && top < 1.0, "jump {jump}, top {top}");
    }

    #[test]
    fn it_says_which_string_was_plucked() {
        let mut t = Tanpura::new(48_000.0, 138.59, 1.5);
        t.level = 1.0;
        let (mut l, mut r) = ([0.0; 128], [0.0; 128]);
        let all: Vec<_> = (0..(4.3 * 375.0) as usize).filter_map(|_| t.play(&mut l, &mut r)).collect();
        assert_eq!(all.iter().map(|p| p.0).collect::<Vec<_>>(), [0, 1, 2, 3]);
        for ((_, hz), right) in all.iter().zip([103.94, 138.59, 138.69, 69.295]) {
            assert!((hz - right).abs() < 0.01, "{hz} for {right}");
        }
        // nobody plucks a string that is fading out
        t.level = 0.0;
        assert!((0..4 * 375).all(|_| t.play(&mut l, &mut r).is_none()));
    }

    #[test]
    fn sa_is_exact() {
        let mut t = Tanpura::new(48_000.0, 138.59, 1.5);
        t.level = 1.0;
        let x = render(&mut t, 10.0);
        // the strongest frequency near Sa, over ten seconds, to a fraction of a cent
        let mut best = (0.0, 0.0);
        for tenth in -60..=60 {
            let hz = 138.59 * 2f64.powf(f64::from(tenth) / 12_000.0);
            let (mut c, mut s) = (0.0, 0.0);
            for (i, v) in x.iter().enumerate() {
                let w = core::f64::consts::TAU * hz * i as f64 / 48_000.0;
                c += f64::from(*v) * w.cos();
                s += f64::from(*v) * w.sin();
            }
            if c * c + s * s > best.1 {
                best = (f64::from(tenth) / 10.0, c * c + s * s);
            }
        }
        assert!(best.0.abs() <= 1.5, "{best:?}");
    }
}
