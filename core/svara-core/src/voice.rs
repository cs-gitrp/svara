//! Hears how high a voice is, a hundred times a second.
//!
//! A held note is a shape that repeats. Every ten milliseconds the last few hundredths of a second are laid over themselves, shifted
//! by every possible period; where they fit best is a candidate (the normalised square difference of McLeod and Wyvill, 2005). A
//! voice doesn't jump an octave from one moment to the next, so the candidates are followed over time and the likeliest path wins
//! (after Mauch and Dixon's pYIN, 2014). No training, no tables: this is what the learned tracker (R2) will have to beat.

crate::tunable! {
    /// The numbers behind the voice tracker.
    Ways:
    /// A fit worse than this is not a note at all.
    fit = 0.5927;
    /// What it is worth to call a moment silent or unpitched, on the same scale as a fit.
    silent = 0.3916;
    /// Going from silence to a note or back costs this much.
    turn = 0.0875;
    /// A move of an octave between two moments costs this much; smaller moves in proportion.
    leap = 0.6672;
    /// Among fits that are as good, the shorter period is the note: the longer ones cost this much an octave.
    under = 0.0284;
    /// After a breath a voice goes on near where it was: an octave away costs this much, less and less as the breath gets longer.
    recall = 0.8757;
    /// Louder than this many times the room, how loud it is says nothing more.
    over_room = 22.0016;
    /// As quiet as the room itself, silence is worth this much more.
    hush = 0.6831;
}

/// The lowest and the highest note, in hertz.
pub const RANGE: (f32, f32) = (62.0, 1300.0);
/// Seconds between two answers.
pub const HOP: f64 = 0.01;
const LAGS: usize = 212;
const WINDOW: usize = 420;
const KEPT: usize = LAGS + WINDOW;
const MANY: usize = 6;
/// How fast the note before a breath is forgotten, in answers.
const BREATH: f32 = 40.0;

/// One moment of a voice.
#[derive(Clone, Copy, Debug, PartialEq, Default)]
pub struct Sung {
    /// When, in seconds: the middle of the stretch it was heard in.
    pub time: f64,
    /// How high, in hertz; 0 while nobody sings.
    pub hz: f32,
    /// How well the stretch repeats itself, 0 to 1.
    pub sure: f32,
    /// How loud, in dB below full scale.
    pub loud: f32,
}

#[derive(Clone, Copy, Default)]
struct Guess {
    /// The period in samples; 0 is "no note".
    lag: f32,
    fit: f32,
    score: f32,
    /// For "no note": the period of the note before it, and how many answers ago that was.
    was: f32,
    ago: f32,
}

#[derive(Clone, Copy, Default)]
struct Low {
    b: [f32; 3],
    a: [f32; 2],
    z: [f32; 2],
}

impl Low {
    fn new(rate: f64, hz: f64, q: f64) -> Self {
        let w = core::f64::consts::TAU * hz / rate;
        let (s, c) = w.sin_cos();
        let al = s / (2.0 * q);
        let n = 1.0 / (1.0 + al);
        let k = (1.0 - c) * 0.5 * n;
        Self { b: [k as f32, (2.0 * k) as f32, k as f32], a: [(-2.0 * c * n) as f32, ((1.0 - al) * n) as f32], z: [0.0; 2] }
    }
    fn go(&mut self, x: f32) -> f32 {
        let y = self.b[0] * x + self.z[0];
        self.z[0] = self.b[1] * x - self.a[0] * y + self.z[1];
        self.z[1] = self.b[2] * x - self.a[1] * y;
        y
    }
}

/// Follows one voice.
#[derive(Clone)]
pub struct Voice {
    /// How it listens.
    pub ways: Ways,
    /// Samples a second after thinning.
    slow: f64,
    thin: u32,
    skipped: u32,
    low: [Low; 3],
    kept: [f32; KEPT],
    /// Samples since the last answer, in the thinned sound, and how many make a hop (a fraction, so it never drifts).
    since: f64,
    hop: f64,
    guesses: [Guess; MANY + 1],
    many: usize,
    room: f32,
}

impl Voice {
    /// For sound at this sample rate.
    pub fn new(rate: f64) -> Self {
        let thin = (rate / 12_800.0).round().max(1.0);
        let slow = rate / thin;
        let cut = (slow * 0.36).min(rate * 0.45);
        Self {
            ways: Ways::CHOSEN,
            slow,
            thin: thin as u32,
            skipped: 0,
            // sixth-order Butterworth
            low: [
                Low::new(rate, cut, 0.5176),
                Low::new(rate, cut, core::f64::consts::FRAC_1_SQRT_2),
                Low::new(rate, cut, 1.9319),
            ],
            kept: [0.0; KEPT],
            since: 0.0,
            hop: slow * HOP,
            guesses: [Guess::default(); MANY + 1],
            many: 1,
            room: 1e-3,
        }
    }

    /// Listens to a piece of sound whose first sample was made at `t`. A piece no longer than [`HOP`] gives at most one answer.
    pub fn hear(&mut self, t: f64, sound: &[f32], rate: f64) -> Option<Sung> {
        let mut out = None;
        for (i, &x) in sound.iter().enumerate() {
            let mut y = if x.is_finite() { x } else { 0.0 };
            for l in &mut self.low {
                y = l.go(y);
            }
            self.skipped += 1;
            if self.skipped < self.thin {
                continue;
            }
            self.skipped = 0;
            self.kept.copy_within(1.., 0);
            self.kept[KEPT - 1] = y;
            self.since += 1.0;
            if self.since >= self.hop {
                self.since -= self.hop;
                out = Some(self.look(t + (i + 1) as f64 / rate));
            }
        }
        out
    }

    /// The fit at every shift: 1 when the stretch repeats itself exactly.
    fn fits(&self, to: &mut [f32; LAGS]) {
        let x = &self.kept;
        // the newest sound is always in it; longer shifts look further back
        let head = &x[LAGS..];
        let own: f32 = head.iter().map(|v| v * v).sum();
        let mut other = own;
        for (lag, fit) in to.iter_mut().enumerate() {
            let tail = &x[LAGS - lag..LAGS - lag + WINDOW];
            if lag > 0 {
                let (new, gone) = (x[LAGS - lag], x[LAGS - lag + WINDOW]);
                other = (other + new * new - gone * gone).max(0.0);
            }
            let mut sums = [0.0f32; 4];
            for (a, b) in head.as_chunks::<4>().0.iter().zip(tail.as_chunks::<4>().0) {
                for k in 0..4 {
                    sums[k] += a[k] * b[k];
                }
            }
            *fit = 2.0 * sums.iter().sum::<f32>() / (own + other + 1e-9);
        }
    }

    fn look(&mut self, now: f64) -> Sung {
        let w = self.ways;
        let power = self.kept[KEPT - WINDOW / 2..].iter().map(|v| v * v).sum::<f32>() / (WINDOW / 2) as f32;
        let loud = power.sqrt();
        // the room is as loud as its quietest moments: down at once, up slowly
        self.room = if loud < self.room { self.room + 0.3 * (loud - self.room) } else { self.room * 1.0025 }.clamp(2e-5, 0.02);
        let mut fit = [0.0f32; LAGS];
        self.fits(&mut fit);

        let mut next = [Guess::default(); MANY + 1];
        let mut many = 1;
        let over = loud / self.room;
        let hush = w.hush as f32 * (1.0 - over.max(1.0).ln() / (w.over_room as f32).ln()).max(0.0);
        if over > 1.1 {
            let (first, last) = ((self.slow as f32 / RANGE.1) as usize, LAGS - 2);
            // past the first dip: a sound always fits itself when it isn't shifted
            let mut lag = first.max(fit.iter().position(|&f| f < 0.0).unwrap_or(first));
            while lag <= last && many <= MANY {
                let f = fit[lag];
                if f > w.fit as f32 && f >= fit[lag - 1] && f > fit[lag + 1] {
                    let (at, top) = peak(&fit, lag);
                    next[many] = Guess { lag: at, fit: top.min(1.0), ..Guess::default() };
                    many += 1;
                }
                lag += 1;
            }
        }

        let mut best = f32::MIN;
        for (i, g) in next[..many].iter_mut().enumerate() {
            let worth = if i == 0 { w.silent as f32 + hush } else { g.fit - w.under as f32 * (g.lag / 10.0).log2() };
            let away = |from: f32| if from > 0.0 { (g.lag / from).log2().abs().min(1.0) } else { 0.0 };
            let (from, last) = self.guesses[..self.many]
                .iter()
                .enumerate()
                .map(|(j, p)| {
                    let step = match (i, j) {
                        (0, 0) => 0.0,
                        (0, _) => w.turn as f32,
                        (_, 0) => w.turn as f32 + w.recall as f32 * (-p.ago / BREATH).exp() * away(p.was),
                        _ => w.leap as f32 * away(p.lag),
                    };
                    (p.score - step, p)
                })
                .fold((f32::MIN, &self.guesses[0]), |a, b| if b.0 > a.0 { b } else { a });
            g.score = worth + from;
            if i == 0 {
                (g.was, g.ago) = if last.lag > 0.0 { (last.lag, 1.0) } else { (last.was, last.ago + 1.0) };
            }
            best = best.max(g.score);
        }
        for g in &mut next[..many] {
            g.score -= best;
        }
        self.guesses = next;
        self.many = many;
        let (which, chosen) =
            next[..many].iter().enumerate().max_by(|a, b| a.1.score.total_cmp(&b.1.score)).map_or((0, next[0]), |(i, g)| (i, *g));
        let (hz, sure, lag) =
            if which == 0 { (0.0, 0.0, 0.0) } else { (self.slow as f32 / self.finer(&fit, chosen.lag), chosen.fit, chosen.lag) };
        Sung { time: now - (WINDOW as f64 + f64::from(lag)) * 0.5 / self.slow, hz, sure, loud: 20.0 * (loud + 1e-6).log10() }
    }

    /// The same period measured over as many repeats as fit in the window: a tenth of the error for ten of them.
    fn finer(&self, fit: &[f32; LAGS], lag: f32) -> f32 {
        let mut best = lag;
        let mut times = 2.0;
        while best * times < (LAGS - 3) as f32 {
            let about = best * times;
            let from = (about - 1.5).max(1.0) as usize;
            let Some(top) = (from..=(about + 2.5) as usize).filter(|&i| i + 1 < LAGS).max_by(|&a, &b| fit[a].total_cmp(&fit[b]))
            else {
                break;
            };
            if fit[top] < fit[top - 1] || fit[top] < fit[top + 1] || fit[top] < 0.75 {
                break;
            }
            let (at, _) = peak(fit, top);
            // a gliding voice has a different period further back: only believe what agrees
            if (at / times / best - 1.0).abs() > 0.006 {
                break;
            }
            best = at / times;
            times += 1.0;
        }
        best
    }
}

/// The top of a peak, between the samples.
fn peak(fit: &[f32; LAGS], at: usize) -> (f32, f32) {
    let (a, b, c) = (fit[at - 1], fit[at], fit[at + 1]);
    let bend = a - 2.0 * b + c;
    let off = if bend < -1e-9 { (0.5 * (a - c) / bend).clamp(-0.5, 0.5) } else { 0.0 };
    (at as f32 + off, b - 0.25 * (a - c) * off)
}

#[cfg(test)]
mod tests {
    use super::*;
    use core::f64::consts::TAU;

    const RATE: f64 = 48_000.0;

    /// A voice with this many cents above 220 Hz at each time, and this mix of partials.
    fn sung(seconds: f64, cents: impl Fn(f64) -> f64, partials: &[f64], noise: f64) -> Vec<f32> {
        let mut dice = crate::drum::Dice::new(5);
        let mut turn = 0.0;
        (0..(seconds * RATE) as usize)
            .map(|i| {
                let t = i as f64 / RATE;
                turn += TAU * 220.0 * (cents(t) / 1200.0).exp2() / RATE;
                let v: f64 = partials.iter().enumerate().map(|(k, a)| a * (turn * (k + 1) as f64).sin()).sum();
                (0.2 * v + noise * f64::from(dice.throw())) as f32
            })
            .collect()
    }

    fn track(sound: &[f32]) -> Vec<Sung> {
        let mut v = Voice::new(RATE);
        sound.chunks(128).enumerate().filter_map(|(i, p)| v.hear((i * 128) as f64 / RATE, p, RATE)).collect()
    }

    const OPEN: [f64; 8] = [1.0, 0.8, 0.5, 0.35, 0.3, 0.2, 0.1, 0.05];
    const NASAL: [f64; 6] = [0.08, 1.0, 0.7, 0.2, 0.5, 0.1];

    fn off(s: &Sung, cents: f64) -> f64 {
        1200.0 * (f64::from(s.hz) / 220.0).log2() - cents
    }

    #[test]
    fn a_held_note_is_right_to_a_cent_from_low_to_high() {
        for held in [-2000.0, -1200.0, -437.0, 0.0, 386.0, 1200.0, 2150.0] {
            for voice in [&OPEN[..], &NASAL[..]] {
                let heard = track(&sung(0.5, |_| held, voice, 0.0));
                for s in &heard[8..] {
                    assert!(s.hz > 0.0 && off(s, held).abs() < 1.0, "{held}: {} off by {:.2}", s.hz, off(s, held));
                }
            }
        }
    }

    #[test]
    fn a_glide_and_a_shake_are_followed_where_they_are() {
        // a meend of a fifth in 0.4 s, and an andolan five times a second
        let meend = |t: f64| 700.0 * ((t - 0.2) / 0.4).clamp(0.0, 1.0);
        let andolan = |t: f64| 45.0 * (TAU * 5.0 * t).sin();
        for (name, way, most) in [("meend", &meend as &dyn Fn(f64) -> f64, 14.0), ("andolan", &andolan, 14.0)] {
            let heard = track(&sung(1.0, way, &OPEN, 0.0));
            let mut worst: f64 = 0.0;
            for s in &heard[8..] {
                assert!(s.hz > 0.0, "{name} was lost at {:.2}", s.time);
                worst = worst.max(off(s, way(s.time)).abs());
            }
            assert!(worst < most, "{name}: {worst:.1} cents");
        }
    }

    #[test]
    fn a_room_and_silence_are_not_a_voice() {
        let hiss = track(&sung(2.0, |_| 0.0, &[0.0], 0.02));
        let wrong = hiss.iter().filter(|s| s.hz > 0.0).count();
        assert!(wrong * 50 < hiss.len(), "{wrong} of {}", hiss.len());
        assert!(track(&vec![0.0; 48_000]).iter().all(|s| s.hz == 0.0));
    }

    #[test]
    fn a_breath_ends_the_note_and_the_next_begins_at_once() {
        let mut sound = sung(0.6, |_| 0.0, &OPEN, 0.002);
        sound.extend(sung(0.3, |_| 0.0, &[0.0], 0.002));
        sound.extend(sung(0.6, |_| 200.0, &OPEN, 0.002));
        let heard = track(&sound);
        let is = |from: f64, to: f64| heard.iter().filter(move |s| s.time > from && s.time < to);
        assert!(is(0.05, 0.56).all(|s| off(s, 0.0).abs() < 5.0));
        assert!(is(0.66, 0.86).all(|s| s.hz == 0.0), "a note in the pause");
        assert!(is(0.96, 1.45).all(|s| off(s, 200.0).abs() < 5.0));
    }

    #[test]
    fn noise_as_loud_as_a_soft_voice_does_not_move_it_an_octave() {
        let heard = track(&sung(3.0, |t| 500.0 * (TAU * 0.4 * t).sin(), &NASAL, 0.045));
        let voiced: Vec<_> = heard[8..].iter().filter(|s| s.hz > 0.0).collect();
        assert!(voiced.len() * 10 > heard.len() * 9);
        let far = voiced.iter().filter(|s| off(s, 500.0 * (TAU * 0.4 * s.time).sin()).abs() > 50.0).count();
        assert!(far * 50 < voiced.len(), "{far} of {}", voiced.len());
    }

    #[test]
    fn other_sample_rates_hear_the_same() {
        for rate in [44_100.0, 16_000.0, 96_000.0] {
            let sound: Vec<f32> =
                (0..(rate * 0.4) as usize).map(|i| (0.3 * (TAU * 330.0 * i as f64 / rate).sin()) as f32).collect();
            let mut v = Voice::new(rate);
            let last = sound.chunks(64).enumerate().filter_map(|(i, p)| v.hear((i * 64) as f64 / rate, p, rate)).last().unwrap();
            assert!((last.hz - 330.0).abs() < 0.2, "{rate}: {}", last.hz);
        }
    }
}
