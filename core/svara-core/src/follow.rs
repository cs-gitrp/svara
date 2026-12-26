//! Following a player's tempo.
//!
//! What a player gives us is a list of moments: taps, claps, strokes, the starts of sung notes. Behind them is a pulse only the
//! player knows. This module keeps a small set of explanations of what has been heard so far ("this was the next matra", "this
//! was half a matra", "that was an accident", "they have just sped up") and carries each one forward with a Kalman filter. The
//! best explanation says where the pulse is now and when the next matra will come. Nothing is random: the same taps always give
//! the same answer.
//!
//! **Who is leading?** People land a little early against a beat they hear. A follower that takes that for speeding up moves its
//! beat earlier, the player hears it and lands earlier still, and the two run away together: a player who is always 30 ms early
//! drags a plain filter from 100 to 250 matras a minute within a minute. From the sounds alone, that habit and a wish to go
//! faster look the same. So the follower is also told what the player *heard*: the times of our own beats ([`Follower::played`]).
//! Each explanation then holds three numbers, when the player's last matra was, how long their matra is and their **habit** (how
//! early or late they land against us), and one trait: how strongly our beat pulls them. A leader isn't pulled; someone
//! playing along is. This is the linear phase correction model of tapping research (Mates 1994, Vorberg and Schulze 2002),
//! used backwards: from the taps to the player.

/// The most explanations kept at once.
pub const KEPT: usize = 40;
const SPOTS: usize = 6;

/// Who made the sound. Each kind lands on the pulse with its own care.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u32)]
pub enum Source {
    /// A finger on a screen or a key.
    Tap = 0,
    /// A clap heard by the microphone.
    Clap = 1,
    /// A stroke on a tabla or another drum.
    Drum = 2,
    /// The start of a sung or played note.
    Note = 3,
}

impl Source {
    /// From the number used across the WASM border.
    pub fn from_u32(n: u32) -> Self {
        match n {
            1 => Self::Clap,
            2 => Self::Drum,
            3 => Self::Note,
            _ => Self::Tap,
        }
    }

    fn manner(self) -> Manner {
        match self {
            Self::Tap => {
                Manner { blur_s: 0.010, blur: 0.012, half: 0.030, third: 0.002, quarter: 0.002, stray: 0.010, skip: 0.10 }
            }
            Self::Clap => {
                Manner { blur_s: 0.012, blur: 0.012, half: 0.030, third: 0.002, quarter: 0.002, stray: 0.030, skip: 0.15 }
            }
            Self::Drum => {
                Manner { blur_s: 0.008, blur: 0.012, half: 0.250, third: 0.020, quarter: 0.120, stray: 0.050, skip: 0.45 }
            }
            Self::Note => {
                Manner { blur_s: 0.030, blur: 0.050, half: 0.200, third: 0.030, quarter: 0.100, stray: 0.300, skip: 0.60 }
            }
        }
    }
}

/// How a kind of player lands on the pulse. Shares are of all sounds, before looking at the time.
#[derive(Clone, Copy)]
struct Manner {
    /// Spread of the hand itself, in seconds.
    blur_s: f64,
    /// Spread that grows with the matra, as a share of it.
    blur: f64,
    half: f64,
    third: f64,
    quarter: f64,
    /// Share of sounds that have nothing to do with the pulse.
    stray: f64,
    /// Chance that a matra passes in silence.
    skip: f64,
}

/// How much the matra may change between two sounds, and how often each happens.
const MOODS: [(f64, f64); 3] = [(0.86, 0.005), (0.10, 0.030), (0.04, 0.130)];
/// The player's own clock wanders by this share of a matra, each matra.
const WANDER: f64 = 0.012;
/// How far a habit is from zero as a rule, and how fast it may drift (seconds). It also takes up the delay of a touch screen.
const HABIT: (f64, f64) = (0.025, 0.0008);
/// How strongly our beat pulls the player's next one, and how common each kind is. 0 leads, 1 only follows.
const PULLS: [(f64, f64); 3] = [(0.0, 0.3), (0.4, 0.4), (0.8, 0.3)];
/// The chance that a player turns from one kind into another between two sounds.
const TURN: f64 = 0.02;
/// Explanations this much less likely than the best (as a log) are dropped.
const HOPELESS: f64 = 14.0;

/// The shortest and longest matra that can be tapped, in seconds.
pub const MATRA: (f64, f64) = (0.18, 2.4);

/// One explanation of everything heard so far.
#[derive(Clone, Copy, Debug)]
struct Story {
    /// The matra position of the last sound it explains.
    at: f64,
    /// When the player lands on that position, their matra, their habit.
    x: [f64; 3],
    /// How sure each of the three is, and how they lean on each other.
    p: [[f64; 3]; 3],
    /// Which of [`PULLS`] this player is.
    pull: usize,
    /// Log of how well it explains the sounds.
    fit: f64,
}

impl Story {
    const NONE: Self = Self { at: 0.0, x: [0.0, 1.0, 0.0], p: [[0.0; 3]; 3], pull: 0, fit: f64::NEG_INFINITY };

    /// When our beat should fall on a position, so that this player lands on it as they do.
    fn time_of(&self, at: f64) -> f64 {
        self.x[0] - self.x[2] + (at - self.at) * self.x[1]
    }

    /// This story continued to position `to`, with the matra allowed to change by `change` of itself. `beat` is the last beat of
    /// ours the player heard before that, as (position, time).
    fn carried(&self, to: f64, change: f64, beat: Option<(f64, f64)>) -> Self {
        let step = to - self.at;
        let matra = self.x[1];
        let mut s = *self;
        s.at = to;
        // the next landing is their own plan, drawn towards our beat: x0' = keep * x0 + reach * matra + pull * (habit + ours)
        let (keep, reach, pull, ours) = match beat {
            Some((position, time)) if PULLS[self.pull].0 > 0.0 => {
                let keep = (1.0 - PULLS[self.pull].0).powf(step);
                (keep, keep * step + (1.0 - keep) * (to - position), 1.0 - keep, time)
            }
            _ => (1.0, step, 0.0, 0.0),
        };
        s.x[0] = keep * self.x[0] + reach * matra + pull * (self.x[2] + ours);
        // P <- F P F' + Q, with F = [keep reach pull; 0 1 0; 0 0 1]
        let p = &self.p;
        let row = |j: usize| keep * p[0][j] + reach * p[1][j] + pull * p[2][j];
        let (r0, r1, r2) = (row(0), row(1), row(2));
        s.p[0][0] = keep * r0 + reach * r1 + pull * r2;
        s.p[0][1] = r1;
        s.p[0][2] = r2;
        let n = step.max(0.25);
        s.p[0][0] += n * (WANDER * matra).powi(2);
        // the change happens somewhere between the two sounds, so the time moves with it
        let v = n * (change * matra).powi(2);
        s.p[1][1] += v;
        s.p[0][1] += v * reach * 0.5;
        s.p[0][0] += v * reach * reach / 3.0;
        if s.p[2][2] > 0.0 {
            s.p[2][2] += n * HABIT.1 * HABIT.1;
        }
        s.p[1][0] = s.p[0][1];
        s.p[2][0] = s.p[0][2];
        s
    }

    /// The story after a sound at `t`. `r` is the variance of the landing.
    fn hears(mut self, t: f64, r: f64) -> Self {
        let miss = t - self.x[0];
        let ph = [self.p[0][0], self.p[1][0], self.p[2][0]];
        let s = ph[0] + r;
        for i in 0..3 {
            self.x[i] += ph[i] / s * miss;
            for j in 0..3 {
                self.p[i][j] -= ph[i] * ph[j] / s;
            }
        }
        self.fit += -0.5 * (miss * miss / s + (s * core::f64::consts::TAU).ln());
        self
    }
}

/// Where the pulse is: matra `at` falls at `time`, and matras are `matra` seconds long.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Pulse {
    /// A position, in matras since the first sound.
    pub at: f64,
    /// When that position is, in seconds.
    pub time: f64,
    /// The length of a matra, in seconds.
    pub matra: f64,
    /// The share of explanations that agree with this one, 0 to 1.
    pub sure: f64,
    /// How early (negative) or late this player lands against the beat, in seconds.
    pub habit: f64,
    /// How much of the tempo is the player's: 1 when they lead and we follow, near 0 when they only play along.
    pub leads: f64,
}

impl Pulse {
    /// When a position falls.
    pub fn time_of(&self, at: f64) -> f64 {
        self.time + (at - self.at) * self.matra
    }
    /// Which position a time falls on.
    pub fn position(&self, time: f64) -> f64 {
        self.at + (time - self.time) / self.matra
    }
}

const BEATS: usize = 16;

/// Follows one player.
#[derive(Clone)]
pub struct Follower {
    stories: [Story; KEPT],
    next: [Story; KEPT],
    count: usize,
    /// Our last beats, as (position, time heard).
    beats: [(f64, f64); BEATS],
    heard: u32,
    first: f64,
    last: f64,
    together: bool,
}

impl Default for Follower {
    fn default() -> Self {
        Self::new()
    }
}

impl Follower {
    /// A follower that has heard nothing.
    pub const fn new() -> Self {
        Self {
            stories: [Story::NONE; KEPT],
            next: [Story::NONE; KEPT],
            count: 0,
            beats: [(f64::NAN, 0.0); BEATS],
            heard: 0,
            first: 0.0,
            last: f64::NEG_INFINITY,
            together: false,
        }
    }

    /// Forget everything.
    pub fn reset(&mut self) {
        self.count = 0;
        self.beats = [(f64::NAN, 0.0); BEATS];
        self.heard = 0;
        self.last = f64::NEG_INFINITY;
        self.together = false;
    }

    /// How many sounds were heard.
    pub fn heard(&self) -> u32 {
        self.heard
    }

    /// The player hears our beat for matra `at` at time `t` (seconds). From the first one on, a habit may show.
    pub fn played(&mut self, at: i64, t: f64) {
        self.beats[at.rem_euclid(BEATS as i64) as usize] = (at as f64, t);
        if !self.together {
            self.together = true;
            self.meet();
        }
    }

    /// Every explanation splits by what kind of player this may be.
    fn meet(&mut self) {
        let n = self.count;
        self.next[..n].copy_from_slice(&self.stories[..n]);
        self.count = 0;
        for i in 0..n {
            for (pull, &(_, often)) in PULLS.iter().enumerate() {
                let mut s = self.next[i];
                s.pull = pull;
                s.fit += often.ln();
                s.p[2][2] = HABIT.0 * HABIT.0;
                if self.count < KEPT {
                    self.stories[self.count] = s;
                    self.count += 1;
                }
            }
        }
    }

    /// The last beat of ours that was heard before position `to`.
    fn beat_before(&self, to: f64) -> Option<(f64, f64)> {
        let mut at = to.ceil() - 1.0;
        for _ in 0..4 {
            let beat = self.beats[(at as i64).rem_euclid(BEATS as i64) as usize];
            if beat.0 == at {
                return Some(beat);
            }
            at -= 1.0;
        }
        None
    }

    /// A sound at time `t` (seconds). `None` until there have been two.
    pub fn hear(&mut self, t: f64, source: Source) -> Option<Pulse> {
        let manner = source.manner();
        // one finger can't tap twice in 60 ms; that is a bouncing key or an echo
        if t - self.last < 0.06 {
            return self.pulse();
        }
        self.heard += 1;
        match self.heard {
            1 => {
                self.first = t;
                self.last = t;
                return None;
            }
            2 => self.begin(t, manner),
            _ => self.go_on(t, manner),
        }
        self.last = t;
        self.pulse()
    }

    /// Two sounds: a first guess at the matra.
    fn begin(&mut self, t: f64, manner: Manner) {
        let gap = t - self.first;
        if gap > MATRA.1 {
            // too long ago to belong together
            self.first = t;
            self.heard = 1;
            return;
        }
        let matra = gap.max(MATRA.0);
        let r = manner.blur_s.powi(2) + (manner.blur * matra).powi(2);
        let mut s = Story::NONE;
        s.at = 1.0;
        s.x = [t, matra, 0.0];
        s.p = [[r, r, 0.0], [r, 2.0 * r + (0.06 * matra).powi(2), 0.0], [0.0; 3]];
        s.fit = 0.0;
        self.stories[0] = s;
        self.count = 1;
        if self.together {
            self.meet();
        }
    }

    fn go_on(&mut self, t: f64, manner: Manner) {
        core::mem::swap(&mut self.stories, &mut self.next);
        let before = self.count;
        self.count = 0;
        let mut best = f64::NEG_INFINITY;
        for i in 0..before {
            let s = self.next[i];
            let matra = s.x[1];
            let r = manner.blur_s.powi(2) + (manner.blur * matra).powi(2);
            // it had nothing to do with the pulse
            let mut stray = s;
            stray.fit += (manner.stray / matra).ln();
            self.keep(stray, &mut best);
            let whole = 1.0 - manner.half - manner.third - manner.quarter - manner.stray;
            let since = s.at + (t - s.x[0]) / matra;
            let near = since.round();
            let half = (since - 0.5).round() + 0.5;
            let third = if (since * 3.0).round() % 3.0 == 0.0 { f64::NAN } else { (since * 3.0).round() / 3.0 };
            let quarter = if (since * 4.0).round() % 2.0 == 0.0 { f64::NAN } else { (since * 4.0).round() / 4.0 };
            let beside = if since > near { near + 1.0 } else { near - 1.0 };
            let spots: [(f64, f64); SPOTS] = [
                (near, whole),
                (beside, whole),
                (half, manner.half),
                (third, manner.third * 0.5),
                (quarter, manner.quarter * 0.5),
                (s.at + 1.0, whole),
            ];
            for (k, &(to, share)) in spots.iter().enumerate() {
                if to.is_nan() || to <= s.at + 0.1 || (k == 5 && (to == near || to == beside)) {
                    continue;
                }
                let silent = ((to - s.at).ceil() - 1.0).max(0.0);
                let chance = share.ln() + silent * manner.skip.ln();
                let beat = if self.together { self.beat_before(to) } else { None };
                let kinds = if beat.is_some() { PULLS.len() } else { 1 };
                for turn in 0..kinds {
                    let mut kind = s;
                    kind.pull = (s.pull + turn) % PULLS.len();
                    let turned = if turn == 0 { 0.0 } else { TURN.ln() };
                    for &(often, change) in &MOODS {
                        let mut c = kind;
                        c.fit += chance + turned + often.ln();
                        if c.fit + 6.0 < best - HOPELESS {
                            continue;
                        }
                        let c = c.carried(to, change, beat).hears(t, r);
                        if c.x[1] > MATRA.0 && c.x[1] < MATRA.1 && c.fit.is_finite() {
                            self.keep(c, &mut best);
                        }
                    }
                }
            }
        }
        for s in &mut self.stories[..self.count] {
            s.fit -= best;
        }
    }

    /// Add an explanation: joined with one that says the same, or in place of the least likely.
    fn keep(&mut self, new: Story, best: &mut f64) {
        if new.fit < *best - HOPELESS {
            return;
        }
        let mut worst = 0;
        for i in 0..self.count {
            let s = &mut self.stories[i];
            if s.pull == new.pull
                && (s.at - new.at).abs() < 1e-6
                && (s.x[0] - new.x[0]).abs() < 0.02 * s.x[1]
                && (s.x[1] - new.x[1]).abs() < 0.02 * s.x[1]
            {
                // two that agree on the place and nearly on the time are one, a little less sure
                let top = s.fit.max(new.fit);
                let (a, b) = ((s.fit - top).exp(), (new.fit - top).exp());
                let (a, b) = (a / (a + b), b / (a + b));
                let d = [new.x[0] - s.x[0], new.x[1] - s.x[1], new.x[2] - s.x[2]];
                for i in 0..3 {
                    s.x[i] += b * d[i];
                    for j in 0..3 {
                        s.p[i][j] = a * s.p[i][j] + b * new.p[i][j] + a * b * d[i] * d[j];
                    }
                }
                s.fit = top - a.max(b).ln();
                *best = best.max(s.fit);
                return;
            }
            if s.fit < self.stories[worst].fit {
                worst = i;
            }
        }
        if self.count < KEPT {
            self.stories[self.count] = new;
            self.count += 1;
        } else if new.fit > self.stories[worst].fit {
            self.stories[worst] = new;
        } else {
            return;
        }
        *best = best.max(new.fit);
    }

    /// The pulse, as well as it is known now.
    pub fn pulse(&self) -> Option<Pulse> {
        let stories = &self.stories[..self.count];
        let best = stories.iter().max_by(|a, b| a.fit.total_cmp(&b.fit))?;
        let ahead = best.at.floor() + 1.0;
        let when = best.time_of(ahead);
        let (mut total, mut agree, mut time, mut matra, mut habit, mut leads) = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
        for s in stories {
            let w = s.fit.exp();
            total += w;
            let theirs = s.time_of(ahead);
            if (theirs - when).abs() < 0.10 * best.x[1] && (s.x[1] / best.x[1] - 1.0).abs() < 0.10 {
                agree += w;
                time += w * theirs;
                matra += w * s.x[1];
                habit += w * s.x[2];
                leads += w * (1.0 - PULLS[s.pull].0);
            }
        }
        Some(Pulse {
            at: ahead,
            time: time / agree,
            matra: matra / agree,
            sure: agree / total,
            habit: habit / agree,
            leads: leads / agree,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn tapped(times: &[f64]) -> Follower {
        let mut f = Follower::new();
        for &t in times {
            f.hear(t, Source::Tap);
        }
        f
    }

    #[test]
    fn says_nothing_before_two_taps() {
        let mut f = Follower::new();
        assert!(f.pulse().is_none());
        assert!(f.hear(1.0, Source::Tap).is_none());
        assert!(f.hear(1.6, Source::Tap).is_some());
    }

    #[test]
    fn steady_taps_give_their_own_tempo() {
        let f = tapped(&[0.0, 0.6, 1.2, 1.8, 2.4]);
        let p = f.pulse().unwrap();
        assert!((p.matra - 0.6).abs() < 1e-3, "{p:?}");
        assert!((p.time_of(5.0) - 3.0).abs() < 2e-3, "{p:?}");
        assert!(p.sure > 0.9);
    }

    #[test]
    fn a_missed_tap_is_not_half_the_speed() {
        let f = tapped(&[0.0, 0.5, 1.0, 1.5, 2.5, 3.0]);
        let p = f.pulse().unwrap();
        assert!((p.matra - 0.5).abs() < 0.01, "{p:?}");
        assert!((p.position(3.0) - 6.0).abs() < 0.03, "{p:?}");
    }

    #[test]
    fn a_stray_tap_does_not_throw_it() {
        let f = tapped(&[0.0, 0.5, 1.0, 1.5, 2.0, 2.31, 2.5, 3.0]);
        let p = f.pulse().unwrap();
        assert!((p.matra - 0.5).abs() < 0.01, "{p:?}");
        assert!((p.time_of(7.0) - 3.5).abs() < 0.015, "{p:?}");
    }

    #[test]
    fn a_bouncing_key_is_one_tap() {
        let f = tapped(&[0.0, 0.02, 0.5, 0.53, 1.0, 1.5]);
        assert_eq!(f.heard(), 4);
        assert!((f.pulse().unwrap().matra - 0.5).abs() < 0.01);
    }

    #[test]
    fn a_ten_percent_step_is_followed_within_two_matras() {
        let mut f = tapped(&[0.0, 0.6, 1.2, 1.8, 2.4, 3.0, 3.6, 4.2]);
        let mut t = 4.2;
        for _ in 0..2 {
            t += 0.54;
            f.hear(t, Source::Tap);
        }
        let p = f.pulse().unwrap();
        assert!((p.matra / 0.54 - 1.0).abs() < 0.02, "{p:?}");
    }

    #[test]
    fn doubling_the_speed_is_understood() {
        let mut f = tapped(&[0.0, 0.8, 1.6, 2.4, 3.2]);
        let mut t = 3.2;
        for _ in 0..8 {
            t += 0.4;
            f.hear(t, Source::Tap);
        }
        // either reading is musical: twice the matras, or the same matra with taps between. It must be one of them, exactly.
        let m = f.pulse().unwrap().matra;
        assert!((m - 0.4).abs() < 0.01 || (m - 0.8).abs() < 0.01, "{m}");
    }

    #[test]
    fn an_even_early_habit_is_learnt_and_not_chased() {
        let mut f = tapped(&[0.0, 0.6, 1.2, 1.8]);
        for at in 4..64 {
            // this player has no plan at all: always 30 ms early against wherever we now play
            let beat = f.pulse().unwrap().time_of(at as f64);
            f.played(at, beat);
            f.hear(beat - 0.030, Source::Tap);
        }
        let p = f.pulse().unwrap();
        assert!((p.matra / 0.6 - 1.0).abs() < 0.06, "ran away: {p:?}");
        assert!((p.habit + 0.030).abs() < 0.006, "{p:?}");
    }

    #[test]
    fn a_player_who_really_speeds_up_while_hearing_us_is_followed() {
        let mut f = tapped(&[0.0, 0.6, 1.2, 1.8]);
        let (mut t, mut gap) = (1.8, 0.6);
        for at in 4..36 {
            let beat = f.pulse().unwrap().time_of(at as f64);
            f.played(at, beat);
            gap *= 0.985;
            t += gap;
            f.hear(t, Source::Tap);
        }
        let p = f.pulse().unwrap();
        assert!((p.matra / gap - 1.0).abs() < 0.03, "{p:?} against {gap}");
    }

    #[test]
    fn it_is_the_same_every_time() {
        let t = [0.0, 0.51, 1.0, 1.52, 1.97, 2.5, 2.96, 3.38, 3.8];
        assert_eq!(tapped(&t).pulse(), tapped(&t).pulse());
    }
}
