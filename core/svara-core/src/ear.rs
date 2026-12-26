//! Hears when something is struck: a clap, a stroke on a drum, the start of a note.
//!
//! The sound is split into bands. In each, what is there now is set against what was there just before; a stroke is the moment
//! when many bands rise at once. Working on the loudness in steps of about a millisecond, and not on spectra of 20 ms, keeps the
//! time sharp. The answer comes about 25 ms after the stroke, once the strongest moment is behind it, and names the time exactly.

crate::tunable! {
    /// The numbers behind the ear, set on the training half of the IIT Bombay tabla recordings (`backend/ml/src/svara_ml/hearing.py`).
    Ears:
    /// How fast the loudness now follows the sound, and how fast the loudness before does (seconds).
    now = 0.00603;
    before = 0.00919;
    /// A rise counts from this many times the quiet of the room.
    over_quiet = 8.6;
    /// Rises smaller than this are only the flicker of the sound, most of all in the low bands (natural log).
    flicker = 0.339;
    /// The most that one band can say (as a natural log of the rise).
    most = 4.76;
    /// The mean rise that is a stroke, and the share of the strokes just heard that it must reach.
    least = 0.45;
    share = 0.0999;
    /// How long after the first sign the strongest moment is looked for (seconds).
    look = 0.0229;
    /// The rise must fall to this share of its top before another stroke can be heard, and never sooner than this (seconds).
    rearm = 0.234;
    apart = 0.03;
    /// The time between a stroke and its first sign here (seconds).
    late = 0.00635;
}

const BANDS: usize = 8;
const CENTRES: [f32; BANDS] = [90.0, 180.0, 380.0, 800.0, 1600.0, 3200.0, 5600.0, 9000.0];

/// Something was struck.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Struck {
    /// When, in seconds.
    pub time: f64,
    /// How clear it was: the mean rise over the bands.
    pub clear: f32,
    /// How loud, in dB below full scale.
    pub loud: f32,
}

#[derive(Clone, Copy)]
struct Band {
    on: bool,
    g: f32,
    k: f32,
    one: f32,
    two: f32,
    sum: f32,
    now: f32,
    before: f32,
    quiet: f32,
    slow: f32,
}

/// Listens to one microphone.
#[derive(Clone)]
pub struct Ear {
    /// How it listens.
    pub ears: Ears,
    rate: f64,
    bands: [Band; BANDS],
    step: u32,
    filled: u32,
    steps: u64,
    /// The stroke being looked at: when it was first seen, its top so far and the loudness there.
    seen: Option<(f64, f32, f32)>,
    armed: bool,
    top: f32,
    last: f64,
    /// How clear strokes have been lately.
    usual: f32,
    rise: f32,
}

impl Ear {
    /// An ear for sound at this sample rate.
    pub fn new(rate: f64) -> Self {
        let band = |hz: f32| {
            let on = f64::from(hz) < rate * 0.42;
            let g = (core::f32::consts::PI * hz / rate as f32).min(1.4).tan();
            Band {
                on,
                g,
                k: 1.2,
                one: 0.0,
                two: 0.0,
                sum: 0.0,
                now: 0.0,
                before: 0.0,
                quiet: 1e-7,
                slow: (0.0013 * hz * 1.5).min(1.0),
            }
        };
        Self {
            ears: Ears::CHOSEN,
            rate,
            bands: CENTRES.map(band),
            step: (rate * 0.0013).round().max(8.0) as u32,
            filled: 0,
            steps: 0,
            seen: None,
            armed: true,
            top: 0.0,
            last: f64::NEG_INFINITY,
            usual: 0.0,
            rise: 0.0,
        }
    }

    /// How much is rising now, for the eye: 0 is still.
    pub fn rise(&self) -> f32 {
        self.rise
    }

    /// Listens to a piece of sound whose first sample was made at `t`. Gives at most one stroke; pieces longer than `apart`
    /// should be cut by the caller.
    pub fn hear(&mut self, t: f64, sound: &[f32]) -> Option<Struck> {
        let mut out = None;
        for (i, &x) in sound.iter().enumerate() {
            for b in self.bands.iter_mut().filter(|b| b.on) {
                // a state variable filter (Simper's form), its band output
                let a = 1.0 / (1.0 + b.g * (b.g + b.k));
                let v1 = a * (b.one + b.g * (x - b.two));
                let v2 = b.two + b.g * v1;
                b.one = 2.0 * v1 - b.one;
                b.two = 2.0 * v2 - b.two;
                b.sum += v1 * v1;
            }
            self.filled += 1;
            if self.filled == self.step {
                self.filled = 0;
                out = self.look(t + (i + 1) as f64 / self.rate).or(out);
            }
        }
        out
    }

    fn look(&mut self, t: f64) -> Option<Struck> {
        let w = self.ears;
        let dt = f64::from(self.step) / self.rate;
        let (now, before) = ((1.0 - (-dt / w.now).exp()) as f32, (1.0 - (-dt / w.before).exp()) as f32);
        let (fall, climb) = ((1.0 - (-dt / 0.15).exp()) as f32, (dt / 4.0) as f32);
        self.steps += 1;
        let (mut rise, mut loud, mut on) = (0.0f32, 1e-9f32, 0.0f32);
        for b in self.bands.iter_mut().filter(|b| b.on) {
            let e = b.sum / self.step as f32;
            b.sum = 0.0;
            // a slow band can't be asked about a shorter time than its own waves take
            b.now += now.min(b.slow) * (e - b.now);
            let floor = b.quiet * w.over_quiet as f32 + 1e-9;
            rise += (((b.now + floor) / (b.before + floor)).ln().min(w.most as f32) - w.flicker as f32).max(0.0);
            b.before += before * (b.now - b.before);
            // the quiet of the room: falls quickly to what is there, climbs slowly
            b.quiet = if b.now < b.quiet { b.quiet + fall * (b.now - b.quiet) } else { b.quiet * (1.0 + climb) + 1e-12 };
            loud += b.now;
            on += 1.0;
        }
        self.rise = rise / on;
        if self.steps < (0.1 / dt) as u64 {
            return None; // the filters are still filling
        }
        if !self.armed {
            self.top = self.top.max(self.rise);
            self.armed = self.rise < self.top * w.rearm as f32 && t - self.last > w.apart;
            return None;
        }
        if let Some((first, top, top_loud)) = self.seen {
            if self.rise > top {
                self.seen = Some((first, self.rise, top_loud.max(loud)));
            }
            if t - first < w.look {
                return None;
            }
            self.seen = None;
            self.armed = false;
            self.top = top;
            self.last = first;
            self.usual += 0.2 * (top - self.usual);
            return Some(Struck { time: first - w.late, clear: top, loud: 10.0 * top_loud.max(loud).log10() });
        }
        // after a long silence, what was usual means less
        self.usual *= (-dt / 6.0).exp() as f32;
        if self.rise > (w.least as f32).max(w.share as f32 * self.usual) {
            self.seen = Some((t, self.rise, loud));
        }
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::drum::{Dice, Tabla};
    use crate::taal::{Bol, Left, Right};

    fn hear(rate: f64, x: &[f32]) -> Vec<Struck> {
        let mut ear = Ear::new(rate);
        x.chunks(128).enumerate().filter_map(|(i, c)| ear.hear(i as f64 * 128.0 / rate, c)).collect()
    }

    fn strokes(times: &[f64], noise: f32) -> Vec<f32> {
        let mut dice = Dice::new(5);
        let mut tabla = Tabla::new(48_000.0, 277.0);
        let mut out = Vec::new();
        let mut next = 0;
        for block in 0..(48_000 * 5 / 64) {
            if next < times.len() && (block * 64) as f64 / 48_000.0 >= times[next] {
                let right = [Right::Na, Right::Tin, Right::Te][next % 3];
                tabla.strike(Bol { right, left: if next % 2 == 0 { Left::Ge } else { Left::None }, word: 0 }, 0.7);
                next += 1;
            }
            let (mut l, mut r) = ([0.0; 64], [0.0; 64]);
            tabla.play(&mut l, &mut r);
            out.extend(r.iter().map(|v| v * 0.3 + noise * dice.throw()));
        }
        out
    }

    #[test]
    fn it_hears_every_stroke_once_and_on_time() {
        let times: Vec<f64> = (0..18).map(|i| 0.5 + 0.23 * f64::from(i)).collect();
        for noise in [0.0, 0.002] {
            let got = hear(48_000.0, &strokes(&times, noise));
            assert_eq!(got.len(), times.len(), "noise {noise}");
            for (g, t) in got.iter().zip(&times) {
                assert!((g.time - t).abs() < 0.006, "noise {noise}: {} for {t}", g.time);
            }
        }
    }

    #[test]
    fn silence_and_steady_noise_are_not_strokes() {
        let mut dice = Dice::new(9);
        let noise: Vec<f32> = (0..48_000 * 5).map(|_| 0.05 * dice.throw()).collect();
        assert!(hear(48_000.0, &[0.0; 96_000]).is_empty());
        assert!(hear(48_000.0, &noise).len() <= 1);
    }

    #[test]
    fn it_works_at_any_sample_rate() {
        let clicks: Vec<f32> = (0..16_000 * 3).map(|i| if i > 4000 && i % 8000 < 40 { 0.5 } else { 0.0 }).collect();
        let got = hear(16_000.0, &clicks);
        assert_eq!(got.len(), 5, "{got:?}");
    }
}
