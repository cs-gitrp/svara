//! Takes our own tanpura back out of what the microphone hears.
//!
//! Through a speaker the strings come back into the microphone, and there they would be taken for a voice that is perfectly in tune.
//! But we know every partial we play. All that a speaker, a room and the way back can do to a steady tone is to make it louder or
//! softer and to shift it, so for each pitch there is one arrow to learn, and strings that share a pitch share its arrow. Only tones that run exactly in step with our own are taken
//! away; a voice that sings the same note drifts past them within a second, and stays.

use crate::engine::BLOCK;
use crate::tanpura::{Tone, TONES};

crate::tunable! {
    /// How fast it learns: seconds until an arrow has gone two thirds of its way.
    Ways:
    /// When it has just begun and nobody sings.
    quick = 0.2;
    /// While nobody sings.
    calm = 0.3;
    /// While something is heard on one of our own notes: the strings, or somebody who sings with them.
    with_us = 0.5;
    /// While somebody sings another note: their voice pulls at the arrows too.
    sung = 1.0;
    /// It has just begun for this long, in seconds.
    begun = 1.5;
    /// Once it has begun, sound this many times stronger than what we expect of ourselves is somebody else's: it learns less from it.
    more = 2.0;
    /// What we expect at the least, next to what we play (power): the way back may have changed.
    least = 0.0001;
    /// A note of ours that is left over has to be louder than what was taken away, less this many decibels, to be a voice.
    shy = 8.0;
    /// Partials weaker than this, next to the strongest (power), learn more slowly: there is little of them to learn from.
    weak = 0.003;
}

/// How many blocks back we remember how loud each partial was: a third of a second at 48 kHz.
const KEPT: usize = 128;
/// Partials this much weaker than the strongest are left alone (power).
const FAINT: f32 = 1e-5;

/// What the voice tracker makes of what was left.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Heard {
    /// Silence, or no note.
    Nobody,
    /// One of the notes our own strings make.
    Ours,
    /// Another note: that must be somebody.
    Voice,
}

/// Knows how our own tones come back.
#[derive(Clone)]
pub struct Own {
    /// How fast it learns.
    pub ways: Ways,
    arrows: [(f32, f32); TONES],
    /// For each partial, the first one at the same pitch: a room does the same to both.
    same: [u8; TONES],
    /// The pitch each arrow was learnt at, as a turn per sample.
    turns: [f64; TONES],
    past: [[f32; TONES]; KEPT],
    at: usize,
    /// Seconds of learning so far.
    learnt: f32,
    /// How strong our own tones have been in the microphone in the last moments (power).
    back: f32,
    /// How much of what we play comes back (power), once we know. It outlives a tuning and another microphone: somebody who is
    /// already singing when the strings come to their note must not be taken for our own echo.
    gain: Option<f32>,
    /// What it looks like so far, before we know.
    guess: f32,
    /// How strong the microphone has been in the last moments, all of it (power).
    whole: f32,
    /// Whether our strings sound at all.
    sounds: bool,
}

impl Own {
    /// It knows nothing yet.
    pub fn new() -> Self {
        Self {
            ways: Ways::CHOSEN,
            arrows: [(0.0, 0.0); TONES],
            same: [0; TONES],
            turns: [0.0; TONES],
            past: [[0.0; TONES]; KEPT],
            at: 0,
            learnt: 0.0,
            back: 0.0,
            gain: None,
            guess: 0.0,
            whole: 0.0,
            sounds: false,
        }
    }

    /// Another microphone, perhaps in another room.
    pub fn begin(&mut self) {
        *self = Self { ways: self.ways, gain: self.gain, ..Self::new() };
    }

    /// The strings were tuned: what the room does to the new tones has to be learnt.
    pub fn forget(&mut self) {
        // people hum the moment the horn opens, and the strings come to them before there was a quiet second: the old strings
        // have told us enough about the room
        if self.gain.is_none() && self.learnt > 0.3 {
            self.gain = Some(self.guess);
        }
        self.learnt = 0.0;
    }

    /// Whether a note at one of our own pitches, this loud in dB, is only what couldn't be taken away.
    pub fn left_over(&self, loud: f32) -> bool {
        self.sounds && (self.learnt < 0.6 || loud < 10.0 * self.back.max(1e-12).log10() - self.ways.shy as f32)
    }

    /// Remembers how loud each partial was in the block that has just been played.
    pub fn played(&mut self, tones: &[Tone; TONES]) {
        self.at = (self.at + 1) % KEPT;
        for (p, t) in self.past[self.at].iter_mut().zip(tones) {
            *p = t.level;
        }
    }

    /// How loud a partial was `back` samples before the next one we will play.
    fn level(&self, tone: usize, back: f64) -> f32 {
        let blocks = (back / BLOCK as f64).clamp(0.0, (KEPT - 2) as f64);
        let (whole, part) = (blocks as usize, blocks.fract() as f32);
        let at = |b: usize| self.past[(self.at + KEPT - b) % KEPT][tone];
        at(whole) * (1.0 - part) + at(whole + 1) * part
    }

    /// Takes our tones out of `x`, whose first sample was made `back` samples before the next one we will play. `heard` says what
    /// the voice tracker makes of it.
    pub fn clean(&mut self, x: &mut [f32], back: f64, tones: &[Tone; TONES], rate: f64, heard: Heard) {
        let n = x.len();
        // how loud each partial was at the first of these samples, and how much louder it got with every one
        let mut level = [(0.0f32, 0.0f32); TONES];
        let mut top = 0.0f32;
        for (k, l) in level.iter_mut().enumerate() {
            let (a, b) = (self.level(k, back), self.level(k, back - n as f64));
            *l = (a, (b - a) / n as f32);
            top = top.max(a * a).max(b * b);
        }
        self.sounds = top >= 1e-9;
        if !self.sounds {
            return;
        }
        let first = |t: &Tone| {
            let (s, c) = (-t.turn * back).sin_cos();
            let (s, c) = (s as f32, c as f32);
            (t.re * c - t.im * s, t.re * s + t.im * c)
        };
        if self.learnt == 0.0 {
            for k in 0..TONES {
                let near = |o: &usize| (tones[*o].turn - tones[k].turn).abs() < 0.0015 * tones[k].turn;
                self.same[k] = (0..k).find(near).unwrap_or(k) as u8;
                // far from where it was learnt an arrow points anywhere
                if (tones[k].turn - self.turns[k]).abs() > 0.004 * self.turns[k] {
                    self.arrows[k] = (0.0, 0.0);
                }
                self.turns[k] = tones[k].turn;
            }
        }
        let faint = |(a, more): (f32, f32)| (a + 0.5 * more * n as f32).powi(2) < top * FAINT;
        let whole: f32 = x.iter().map(|v| v * v).sum();
        let mut back_again = [0.0f32; BLOCK];
        for ((t, &l), &same) in tones.iter().zip(&level).zip(&self.same) {
            let arrow = self.arrows[same as usize];
            if faint(l) || (arrow.0 == 0.0 && arrow.1 == 0.0) {
                continue;
            }
            let (s, c) = (t.turn.sin() as f32, t.turn.cos() as f32);
            let (mut re, mut im) = first(t);
            let (mut a, more) = l;
            for v in &mut back_again[..n] {
                *v += a * (arrow.0 * re + arrow.1 * im);
                a += more;
                (re, im) = (re * c - im * s, re * s + im * c);
            }
        }
        let expected: f32 = back_again[..n].iter().map(|v| v * v).sum();
        for (v, own) in x.iter_mut().zip(&back_again) {
            *v -= own;
        }
        let long = (n as f64 / rate) as f32;
        self.back += (expected / n as f32 - self.back) * (long / 0.2).min(1.0);
        let whole = whole / n as f32;
        self.whole += (whole - self.whole) * (long / if whole > self.whole { 0.01 } else { 0.06 }).min(1.0);
        let w = self.ways;
        let new = f64::from(self.learnt) < w.begun;
        let slow = match heard {
            Heard::Voice => w.sung,
            _ if new => w.quick,
            Heard::Ours => w.with_us,
            Heard::Nobody => w.calm,
        };
        let played: f32 = level.iter().map(|l| l.0 * l.0).sum::<f32>() * 0.5 * n as f32;
        let share = match self.gain {
            None => 1.0,
            Some(gain) => {
                // right after a tuning only what we know counts, or a voice that is held just then would talk us into it
                let known = gain.max(if new { 1e-6 } else { w.least as f32 }) * played / n as f32;
                let ours = if new { known } else { known.max(self.back) };
                (w.more as f32 * ours / self.whole.max(1e-12)).min(1.0)
            }
        };
        let gain = expected / played;
        self.guess += (gain - self.guess) * (long / 0.1);
        if !new {
            let had = self.gain.unwrap_or(gain);
            self.gain = Some(had + (gain - had) * (long / 2.0));
        }
        self.learnt += long;
        let step = (2.0 / n as f32) * (long / slow as f32) * share;
        // for each pitch: which way what is left points, and how much of that pitch there is
        let mut pulls = [(0.0f32, 0.0f32, 0.0f32); TONES];
        for ((t, &l), &same) in tones.iter().zip(&level).zip(&self.same) {
            if faint(l) {
                continue;
            }
            let a = l.0 + 0.5 * l.1 * n as f32;
            let (s, c) = (t.turn.sin() as f32, t.turn.cos() as f32);
            let (mut re, mut im) = first(t);
            let (mut with, mut beside) = (0.0f32, 0.0f32);
            for v in x.iter() {
                with += v * re;
                beside += v * im;
                (re, im) = (re * c - im * s, re * s + im * c);
            }
            let p = &mut pulls[same as usize];
            *p = (p.0 + a * with, p.1 + a * beside, p.2 + a * a);
        }
        for (arrow, (with, beside, power)) in self.arrows.iter_mut().zip(pulls) {
            let k = step / (power + w.weak as f32 * top);
            arrow.0 += k * with;
            arrow.1 += k * beside;
        }
    }
}

impl Default for Own {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::tanpura::Tanpura;

    const RATE: f64 = 48_000.0;

    /// Plays the tanpura into a room that echoes and gives it back 37 ms later, with `voice` on top. Returns what was heard and what was left.
    fn through(seconds: f64, voice: impl Fn(f64) -> f32) -> (Vec<f32>, Vec<f32>) {
        let (mut t, mut own) = (Tanpura::new(RATE as f32, 138.59, 1.5), Own::new());
        t.level = 1.0;
        let late = 1776;
        let mut out = vec![0.0f32; late + 700];
        let (mut heard, mut left) = (Vec::new(), Vec::new());
        for b in 0..(seconds * RATE / BLOCK as f64) as usize {
            let start = b * BLOCK;
            let mut x = [0.0f32; BLOCK];
            for (i, v) in x.iter_mut().enumerate() {
                let at = start + i + 700;
                *v = 0.5 * out[at] + 0.3 * out[at - 317] - 0.2 * out[at - 689] + voice((start + i) as f64 / RATE);
            }
            heard.extend_from_slice(&x);
            own.clean(&mut x, late as f64, &t.tones(), RATE, Heard::Nobody);
            left.extend_from_slice(&x);
            let (mut l, mut r) = ([0.0f32; BLOCK], [0.0f32; BLOCK]);
            t.play(&mut l, &mut r);
            own.played(&t.tones());
            out.extend(l.iter().zip(&r).map(|(l, r)| l + r));
        }
        (heard, left)
    }

    fn loud(x: &[f32]) -> f32 {
        (x.iter().map(|v| v * v).sum::<f32>() / x.len() as f32).sqrt()
    }

    #[test]
    fn our_own_strings_are_gone_after_a_moment() {
        let (heard, left) = through(12.0, |_| 0.0);
        let half = heard.len() / 2;
        let quieter = 20.0 * (loud(&heard[half..]) / loud(&left[half..])).log10();
        assert!(quieter > 26.0, "{quieter} dB");
    }

    #[test]
    fn a_voice_on_the_same_note_stays() {
        // Sa, with the small unsteadiness every voice has
        let voice = |t: f64| {
            let off = 0.35 * (t * 5.1).sin() + 0.25 * (t * 1.7).sin() + 0.1;
            let turn = core::f64::consts::TAU * 138.59 * t + off * 2.4;
            (0.08 * turn.sin() + 0.05 * (2.0 * turn).sin() + 0.03 * (3.0 * turn).sin()) as f32
        };
        let (_, left) = through(12.0, voice);
        let half = left.len() / 2;
        let alone: Vec<f32> = (0..left.len()).map(|i| voice(i as f64 / RATE)).collect();
        let kept = 20.0 * (loud(&left[half..]) / loud(&alone[half..])).log10();
        assert!(kept > -3.0, "{kept} dB");
    }

    /// Headphones: nothing comes back. Somebody begins to sing after `quiet` seconds; one second later the strings come to that
    /// note, which goes on for two seconds and then moves up to Re. How much of Re is right, in dB.
    fn tuned_to_a_voice(quiet: f64) -> f32 {
        let (mut t, mut own) = (Tanpura::new(RATE as f32, 138.59, 1.5), Own::new());
        t.level = 1.0;
        let (mut turn, mut sung, mut wrong) = (0.0f64, 0.0f32, 0.0f32);
        // the strings have been playing for a while when the horn opens
        for _ in 0..(2.0 * RATE / BLOCK as f64) as usize {
            let (mut l, mut r) = ([0.0f32; BLOCK], [0.0f32; BLOCK]);
            t.play(&mut l, &mut r);
            own.played(&t.tones());
        }
        for b in 0..((quiet + 4.0) * RATE / BLOCK as f64) as usize {
            let now = (b * BLOCK) as f64 / RATE;
            if now >= quiet + 1.0 && now - (BLOCK as f64 / RATE) < quiet + 1.0 {
                t.tune(174.61, 1.5);
                own.forget();
            }
            let hz = if now < quiet {
                0.0
            } else if now < quiet + 3.0 {
                174.61
            } else {
                196.44
            };
            let mut x = [0.0f32; BLOCK];
            for v in &mut x {
                turn += core::f64::consts::TAU * hz / RATE;
                *v = if hz > 0.0 {
                    (0.08 * turn.sin() + 0.05 * (2.0 * turn).sin() + 0.03 * (3.0 * turn).sin()) as f32
                } else {
                    0.0
                };
            }
            let voice = x;
            let heard = if hz == 0.0 {
                Heard::Nobody
            } else if t.has(hz as f32) {
                Heard::Ours
            } else {
                Heard::Voice
            };
            own.clean(&mut x, 1776.0, &t.tones(), RATE, heard);
            if now > quiet + 3.0 {
                sung += voice.iter().map(|v| v * v).sum::<f32>();
                wrong += voice.iter().zip(&x).map(|(v, x)| (v - x) * (v - x)).sum::<f32>();
            }
            let (mut l, mut r) = ([0.0f32; BLOCK], [0.0f32; BLOCK]);
            t.play(&mut l, &mut r);
            own.played(&t.tones());
        }
        10.0 * (sung / wrong).log10()
    }

    #[test]
    fn a_voice_is_not_learnt_when_the_strings_are_tuned_to_it() {
        let quieter = tuned_to_a_voice(3.0);
        assert!(quieter > 25.0, "{quieter} dB");
    }

    #[test]
    fn not_even_when_it_sang_from_the_first_moment() {
        let quieter = tuned_to_a_voice(0.0);
        assert!(quieter > 25.0, "{quieter} dB");
    }

    #[test]
    fn without_our_strings_every_note_is_somebody() {
        let mut own = Own::new();
        let t = Tanpura::new(RATE as f32, 138.59, 1.5);
        own.clean(&mut [0.1; BLOCK], 500.0, &t.tones(), RATE, Heard::Nobody);
        assert!(!own.left_over(-60.0));
    }

    #[test]
    fn it_does_nothing_while_the_tanpura_is_silent() {
        let mut own = Own::new();
        let t = Tanpura::new(RATE as f32, 138.59, 1.5);
        let mut x = [0.25f32; BLOCK];
        own.clean(&mut x, 500.0, &t.tones(), RATE, Heard::Nobody);
        assert_eq!(x, [0.25; BLOCK]);
    }
}
