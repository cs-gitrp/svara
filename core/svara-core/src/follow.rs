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
//!
//! **Somebody must hold the time.** A follower that lands exactly where the player is about to land is a mirror. Someone who
//! only plays along then follows themselves, and the tempo drifts wherever small errors push it. So once we play, we keep a
//! time of our own and give way to the player by how clear the difference is: a little when it could be the hand, all the way
//! when it can't be ([`give`]). A leader is followed a breath later; someone playing along is held.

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

crate::tunable! {
    /// The numbers behind the following. They were set by a search on made-up players (`backend/ml/src/svara_ml/tune.py`) and
    /// judged on others, and on recorded people.
    Ways:
    /// How much the matra changes between two sounds as a rule, as a share of it.
    calm = 0.01573;
    /// The same when they are speeding up or slowing down, and how often that is.
    moving = 0.01482;
    moving_often = 0.08485;
    /// The same for a jump.
    jump = 0.1602;
    jump_often = 0.0848;
    /// Someone who is slowing down goes on slowing down. How much that trend changes in a matra (as a share of the matra) as a rule
    /// and while they are moving, and how much of it is left after a matra.
    drift = 0.0001811;
    drifting = 0.007696;
    drift_left = 0.94;
    /// The player's own clock wanders by this share of a matra, each matra.
    wander = 0.01301;
    /// How unsteady hands are, against what [`Source`] says.
    hands = 1.511;
    /// How far a habit is from zero as a rule (seconds), and the share of it that is left after a matra when nothing confirms it.
    /// Without that pull back to what is human, our own lateness ends up in it.
    habit = 0.02458;
    habit_left = 0.9994;
    /// There are three kinds of player. They lead; they lead and listen; they go along with us. `*_beat` is the share of the
    /// distance to our beat that goes into their next one, `along_tempo` the share of our tempo that replaces theirs each matra.
    listen_beat = 0.98;
    along_beat = 0.98;
    along_tempo = 0.5291;
    /// How common the last two are. The rest leads.
    listen_often = 0.1977;
    along_often = 0.4034;
    /// The chance that a player turns from one kind into another between two sounds.
    turn = 0.004769;
    /// How fast we learn that somebody plays every matra once, and how much rarer everything else is then.
    plainly = 0.5;
    plain = 0.98;
    /// Up to the first we hold our own time, from the second on we go wherever the player goes ([`Pulse::leads`]).
    leads_no = 0.6373;
    leads_yes = 1.673;
    /// While we hold: the part of a difference in place we always give way to, and how far the player's place must be from ours
    /// for us to go half of the rest, as a share of a matra.
    least = 0.08478;
    clear = 0.0584;
    /// The same for the tempo, as a share of it: in one sound, and as an average of the last ones.
    at_once = 0.1791;
    lasting = 0.05869;
    /// How much each sound counts in that average.
    average = 0.5043;
    /// When our guesses keep failing there is no beat to follow, and we keep our own: how much each miss counts, and the usual miss
    /// (as a share of a matra) at which we give way only half as much.
    missed = 0.07198;
    blind = 0.06355;
    /// The share of a small move that goes back each sound, and the move that is no longer small.
    back = 0.0289;
    moved = 0.01433;
}

/// The kinds of player.
const LEADER: usize = 0;
const LISTENER: usize = 1;
const ALONG: usize = 2;
const KINDS: usize = 3;

impl Ways {
    /// How strongly our beat pulls theirs, and our tempo theirs.
    fn pull(&self, kind: usize) -> (f64, f64) {
        match kind {
            LEADER => (0.0, 0.0),
            LISTENER => (self.listen_beat, 0.0),
            _ => (self.along_beat, self.along_tempo),
        }
    }
    fn often(&self, kind: usize) -> f64 {
        match kind {
            LEADER => 1.0 - self.listen_often - self.along_often,
            LISTENER => self.listen_often,
            _ => self.along_often,
        }
    }
    fn moods(&self) -> [Mood; 3] {
        let calm = 1.0 - self.moving_often - self.jump_often;
        [
            Mood { often: calm.ln(), change: self.calm, drift: self.drift },
            Mood { often: self.moving_often.ln(), change: self.moving, drift: self.drifting },
            Mood { often: self.jump_often.ln(), change: self.jump, drift: self.drift },
        ]
    }
}

/// What may have happened to the tempo between two sounds: the chance (as a log), how much the matra changes, and its trend.
#[derive(Clone, Copy)]
struct Mood {
    often: f64,
    change: f64,
    drift: f64,
}

/// Explanations this much less likely than the best (as a log) are dropped.
const HOPELESS: f64 = 14.0;

/// The shortest and longest matra that can be tapped, in seconds.
pub const MATRA: (f64, f64) = (0.18, 2.4);

const PARTS: usize = 4;

/// One explanation of everything heard so far.
#[derive(Clone, Copy, Debug)]
struct Story {
    /// The matra position of the last sound it explains.
    at: f64,
    /// When the player lands on that position, their matra, their habit, and how much each matra is longer than the one before.
    x: [f64; PARTS],
    /// How sure each of these is, and how they lean on each other.
    p: [[f64; PARTS]; PARTS],
    /// Which kind of player this is.
    pull: usize,
    /// Log of how well it explains the sounds.
    fit: f64,
}

impl Story {
    const NONE: Self = Self { at: 0.0, x: [0.0, 1.0, 0.0, 0.0], p: [[0.0; PARTS]; PARTS], pull: 0, fit: f64::NEG_INFINITY };

    /// The matra that comes next.
    fn matra(&self) -> f64 {
        self.x[1] + self.x[3]
    }

    /// When our beat should fall on a position, so that this player lands on it as they do.
    fn time_of(&self, at: f64) -> f64 {
        let step = at - self.at;
        self.x[0] - self.x[2] + step * self.x[1] + 0.5 * step * (step + 1.0) * self.x[3]
    }

    /// This story continued to position `to` in one of the moods. `beat` is the last beat of ours the player heard before that.
    fn carried(&self, to: f64, mood: Mood, beat: Option<Beat>, ways: &Ways) -> Self {
        let step = to - self.at;
        let matra = self.x[1];
        // the next landing is their own plan, drawn towards our beat: x0' = keep * x0 + reach * matra + pull * (habit + ours)
        let (pull_beat, pull_tempo) = ways.pull(self.pull);
        let (keep, reach, pull, ours) = match beat {
            Some(beat) if pull_beat > 0.0 => {
                let keep = (1.0 - pull_beat).powf(step);
                (keep, keep * step + (1.0 - keep) * (to - beat.at), 1.0 - keep, beat.time)
            }
            _ => (1.0, step, 0.0, 0.0),
        };
        // and their matra is drawn towards ours: x1' = own * x1 + (1 - own) * our matra
        let (own, our_matra) = match beat {
            Some(Beat { matra: Some(m), .. }) => ((1.0 - pull_tempo).powf(step), m),
            _ => (1.0, 0.0),
        };
        let left = ways.habit_left.powf(step);
        let f = [
            [keep, reach, pull, 0.5 * reach * (step + 1.0)],
            [0.0, own, 0.0, own * step],
            [0.0, 0.0, left, 0.0],
            [0.0, 0.0, 0.0, own * ways.drift_left.powf(step)],
        ];
        let mut s = *self;
        s.at = to;
        s.x = f.map(|row| dot(&row, &self.x));
        s.x[0] += pull * ours;
        s.x[1] += (1.0 - own) * our_matra;
        let half = f.map(|row| core::array::from_fn(|j| (0..PARTS).map(|k| row[k] * self.p[k][j]).sum()));
        for i in 0..PARTS {
            for j in i..PARTS {
                s.p[i][j] = dot(&half[i], &f[j]);
                s.p[j][i] = s.p[i][j];
            }
        }
        let n = step.max(0.25);
        s.p[0][0] += n * (ways.wander * matra).powi(2);
        // the change happens somewhere between the two sounds, so the time moves with it
        let v = n * (mood.change * matra).powi(2);
        s.p[1][1] += v;
        s.p[0][1] += v * reach * 0.5;
        s.p[1][0] = s.p[0][1];
        s.p[0][0] += v * reach * reach / 3.0;
        s.p[3][3] += n * (mood.drift * matra).powi(2);
        if self.p[2][2] > 0.0 {
            s.p[2][2] += (1.0 - left * left) * ways.habit * ways.habit;
        }
        s
    }

    /// The story after a sound at `t`. `r` is the variance of the landing.
    fn hears(mut self, t: f64, r: f64) -> Self {
        let miss = t - self.x[0];
        let ph = self.p.map(|row| row[0]);
        let s = ph[0] + r;
        for i in 0..PARTS {
            self.x[i] += ph[i] / s * miss;
            for j in 0..PARTS {
                self.p[i][j] -= ph[i] * ph[j] / s;
            }
        }
        self.fit += -0.5 * (miss * miss / s + (s * core::f64::consts::TAU).ln());
        self
    }
}

fn dot(a: &[f64; PARTS], b: &[f64; PARTS]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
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
    /// If they lead: when they land on `at`, and the matra they want, in seconds.
    pub wish: (f64, f64),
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

/// A beat of ours the player heard: which matra, when, and how long after the one before.
#[derive(Clone, Copy)]
struct Beat {
    at: f64,
    time: f64,
    matra: Option<f64>,
}

/// How much of a difference we give way to: `least` when it is nothing, half of the rest at `clear`, all of it far beyond.
fn give(difference: f64, clear: f64, least: f64) -> f64 {
    let far = difference * difference;
    least + (1.0 - least) * far / (far + clear * clear)
}

/// Follows one player.
#[derive(Clone)]
pub struct Follower {
    /// How it follows.
    pub ways: Ways,
    stories: [Story; KEPT],
    next: [Story; KEPT],
    count: usize,
    /// Our last beats, as (position, time heard).
    beats: [(f64, f64); BEATS],
    heard: u32,
    first: f64,
    last: f64,
    together: bool,
    /// How surely this player plays every matra once, 0 to 1.
    plain: f64,
    /// Our last beat, as (position, time heard), and the matra we hold.
    ours: (f64, f64),
    hold: f64,
    /// The matra we go back to when a small difference fades.
    home: f64,
    /// How much faster or slower than that they have been going lately, as a share.
    lasting: f64,
    said: Option<Pulse>,
    /// Where they were going after the last sound, and how far off that has been lately, as a share of a matra.
    going: Option<Pulse>,
    doubt: f64,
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
            ways: Ways::CHOSEN,
            stories: [Story::NONE; KEPT],
            next: [Story::NONE; KEPT],
            count: 0,
            beats: [(f64::NAN, 0.0); BEATS],
            heard: 0,
            first: 0.0,
            last: f64::NEG_INFINITY,
            together: false,
            plain: 0.0,
            ours: (0.0, 0.0),
            hold: 0.0,
            home: 0.0,
            lasting: 0.0,
            said: None,
            going: None,
            doubt: 0.0,
        }
    }

    /// Forget everything.
    pub fn reset(&mut self) {
        self.count = 0;
        self.beats = [(f64::NAN, 0.0); BEATS];
        self.heard = 0;
        self.last = f64::NEG_INFINITY;
        self.together = false;
        self.plain = 0.0;
        self.lasting = 0.0;
        self.said = None;
        self.going = None;
        self.doubt = 0.0;
    }

    /// How many sounds were heard.
    pub fn heard(&self) -> u32 {
        self.heard
    }

    /// The player hears our beat for matra `at` at time `t` (seconds). From the first one on, a habit may show.
    pub fn played(&mut self, at: i64, t: f64) {
        self.beats[at.rem_euclid(BEATS as i64) as usize] = (at as f64, t);
        self.ours = (at as f64, t);
        if !self.together {
            self.together = true;
            self.hold = self.said.map_or(0.0, |p| p.matra);
            self.home = self.hold;
            self.meet();
        }
    }

    /// Every explanation splits by what kind of player this may be.
    fn meet(&mut self) {
        let n = self.count;
        self.next[..n].copy_from_slice(&self.stories[..n]);
        self.count = 0;
        for i in 0..n {
            for pull in 0..KINDS {
                let mut s = self.next[i];
                s.pull = pull;
                s.fit += self.ways.often(pull).ln();
                s.p[2][2] = self.ways.habit * self.ways.habit;
                if self.count < KEPT {
                    self.stories[self.count] = s;
                    self.count += 1;
                }
            }
        }
    }

    /// The last beat of ours that was heard before position `to`.
    fn beat_before(&self, to: f64) -> Option<Beat> {
        let find = |at: f64| {
            let beat = self.beats[(at as i64).rem_euclid(BEATS as i64) as usize];
            (beat.0 == at).then_some(beat.1)
        };
        let mut at = to.ceil() - 1.0;
        for _ in 0..4 {
            if let Some(time) = find(at) {
                return Some(Beat { at, time, matra: find(at - 1.0).map(|before| time - before) });
            }
            at -= 1.0;
        }
        None
    }

    /// A sound at time `t` (seconds). `None` until there have been two.
    pub fn hear(&mut self, t: f64, source: Source) -> Option<Pulse> {
        let mut manner = source.manner();
        manner.blur_s *= self.ways.hands;
        manner.blur *= self.ways.hands;
        // one finger can't tap twice in 60 ms; that is a bouncing key or an echo
        if t - self.last < 0.06 {
            return self.said;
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
        let theirs = self.theirs();
        if let (Some(now), Some(before)) = (theirs, self.going) {
            let once = f64::from(u8::from((now.at - before.at - 1.0).abs() < 0.01));
            self.plain += self.ways.plainly * (once - self.plain);
            let at = before.position(t);
            self.doubt += self.ways.missed * ((at - at.round()).abs() - self.doubt);
        }
        self.going = theirs;
        self.said = theirs.map(|p| self.answer(p));
        self.said
    }

    /// Where we play, given where the player is going.
    fn answer(&mut self, mut p: Pulse) -> Pulse {
        if !self.together || self.hold == 0.0 {
            return p;
        }
        let w = self.ways;
        let trust = 1.0 / (1.0 + (self.doubt / w.blind).powi(4));
        // one hurried tap says little about the tempo, unless it is far off; a small difference has to last
        let apart = p.wish.1 / self.hold - 1.0;
        self.lasting += w.average * (apart - self.lasting);
        let once = give(apart * apart, w.at_once * w.at_once, 0.0) * apart;
        let slow = give(self.lasting * self.lasting, w.lasting * w.lasting, 0.0) * self.lasting;
        let held = if once.abs() > slow.abs() { once } else { slow };
        // somebody who leads is simply followed
        let share = ((p.leads - w.leads_no) / (w.leads_yes - w.leads_no)).clamp(0.0, 1.0);
        let go = trust * (held + share * (apart - held));
        self.hold *= 1.0 + go;
        self.lasting -= go;
        // small moves are lent, not given: without this every little push would stay, and they add up
        let gone = self.hold / self.home - 1.0;
        if gone.abs() > w.moved {
            self.home = self.hold;
        } else {
            self.hold -= (1.0 - share) * w.back * gone * self.home;
        }
        // the place is compared where it was heard. Compared at the next matra it would carry the difference in tempo with it, and
        // someone who copies our tempo would push us faster and faster
        let kept = self.ours.1 + (p.at - 1.0 - self.ours.0) * self.hold;
        let apart = p.time - p.matra - kept;
        let held = give(apart / self.hold, w.clear, w.least) * apart;
        let theirs = p.wish.0 - kept - self.hold;
        p.time = kept + self.hold + trust * (held + share * (theirs - held));
        p.matra = self.hold;
        p
    }

    /// Where our beat should be, as well as it is known now.
    pub fn pulse(&self) -> Option<Pulse> {
        self.said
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
        s.x = [t, matra, 0.0, 0.0];
        s.p[0][..2].copy_from_slice(&[r, r]);
        s.p[1][..2].copy_from_slice(&[r, 2.0 * r + (0.06 * matra).powi(2)]);
        s.fit = 0.0;
        self.stories[0] = s;
        self.count = 1;
        if self.together {
            self.meet();
        }
    }

    fn go_on(&mut self, t: f64, mut manner: Manner) {
        // someone who has played every matra once so far is not likely to leave one out now
        let rare = 1.0 - self.ways.plain * self.plain;
        manner.skip *= rare;
        manner.half *= rare;
        manner.third *= rare;
        manner.quarter *= rare;
        core::mem::swap(&mut self.stories, &mut self.next);
        let before = self.count;
        self.count = 0;
        let mut best = f64::NEG_INFINITY;
        let (moods, turn_ln, ways) = (self.ways.moods(), self.ways.turn.ln(), self.ways);
        for i in 0..before {
            let s = self.next[i];
            let matra = s.matra();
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
                let kinds = if beat.is_some() { KINDS } else { 1 };
                for turn in 0..kinds {
                    let mut kind = s;
                    kind.pull = (s.pull + turn) % KINDS;
                    let turned = if turn == 0 { 0.0 } else { turn_ln };
                    for &mood in &moods {
                        let mut c = kind;
                        c.fit += chance + turned + mood.often;
                        if c.fit + 6.0 < best - HOPELESS {
                            continue;
                        }
                        let c = c.carried(to, mood, beat, &ways).hears(t, r);
                        if c.x[1] > MATRA.0 && c.matra() > MATRA.0 && c.x[1] < MATRA.1 && c.fit.is_finite() {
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
                && (s.x[3] - new.x[3]).abs() < 0.01 * s.x[1]
            {
                // two that agree on the place and nearly on the time are one, a little less sure
                let top = s.fit.max(new.fit);
                let (a, b) = ((s.fit - top).exp(), (new.fit - top).exp());
                let (a, b) = (a / (a + b), b / (a + b));
                let d: [f64; PARTS] = core::array::from_fn(|i| new.x[i] - s.x[i]);
                for i in 0..PARTS {
                    s.x[i] += b * d[i];
                    for j in 0..PARTS {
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

    /// Where the player is going.
    fn theirs(&self) -> Option<Pulse> {
        let stories = &self.stories[..self.count];
        let best = stories.iter().max_by(|a, b| a.fit.total_cmp(&b.fit))?;
        let ahead = best.at.floor() + 1.0;
        let when = best.time_of(ahead);
        let (mut total, mut agree, mut time, mut matra, mut habit, mut leads) = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
        let mut led = [0.0; 2];
        for s in stories {
            let w = s.fit.exp();
            total += w;
            let theirs = s.time_of(ahead);
            if (theirs - when).abs() < 0.10 * best.matra() && (s.matra() / best.matra() - 1.0).abs() < 0.10 {
                agree += w;
                time += w * theirs;
                matra += w * s.matra();
                habit += w * s.x[2];
                if s.pull != ALONG {
                    leads += w;
                    led[0] += w * theirs;
                    led[1] += w * s.matra();
                }
            }
        }
        Some(Pulse {
            at: ahead,
            time: time / agree,
            matra: matra / agree,
            sure: agree / total,
            habit: habit / agree,
            leads: leads / agree,
            wish: if leads > 1e-6 * agree { (led[0] / leads, led[1] / leads) } else { (time / agree, matra / agree) },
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
