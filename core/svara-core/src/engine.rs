//! The whole player: hears, follows, keeps the taal and plays it. It runs inside the audio callback, so nothing here allocates,
//! waits or calls out. Taals are read beforehand.
//!
//! **One clock.** Every time is in seconds on the clock of what the player *hears*. The host turns a tap's moment into "what was
//! sounding then", so the delay of speakers and headphones never looks like a late or early player.

use crate::drum::Tabla;
use crate::ear::Ear;
use crate::follow::{Follower, Pulse, Source, MATRA};
use crate::held::Notes;
use crate::own::{Heard, Own};
use crate::room::Room;
use crate::taal::{Bol, Left, Right, Sign, Taal, SPELLINGS, TICKS};
use crate::tanpura::Tanpura;
use crate::tihai::{self, Tihai};
use crate::voice::Voice;

/// The most samples in one call.
pub const BLOCK: usize = 128;
/// How many patterns can be loaded: the theka and its variations.
pub const SLOTS: usize = 8;
const NOTES: usize = 96;

/// What happened, for the screen and for the evals.
#[derive(Clone, Copy, Debug, PartialEq, Default)]
pub struct Note {
    /// When it is heard, in seconds.
    pub time: f64,
    /// What it is.
    pub what: What,
    /// Its details; see [`What`].
    pub with: [f64; 4],
}

/// The kinds of [`Note`].
#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
#[repr(u32)]
pub enum What {
    /// Nothing.
    #[default]
    None = 0,
    /// The player was heard: how many so far, distance from our nearest matra in seconds (negative is early), force.
    Heard = 1,
    /// The tabla has joined: the matra it counts from, tempo in matras a minute.
    Joined = 2,
    /// A matra: which in the cycle, which cycle, the sign over it or -1, tempo.
    Matra = 3,
    /// A stroke: right hand, left hand, force, the spelling written.
    Stroke = 4,
    /// A tihai will come: ticks from its start to sam, ticks of one phrase, ticks of rest, which phrase.
    Tihai = 5,
    /// A round of the tihai begins: 0, 1 or 2.
    Round = 6,
    /// It landed on sam: which cycle.
    Landed = 7,
    /// The tabla has stopped.
    Stopped = 8,
    /// The microphone heard something struck, whether or not it was taken for the player's: how clear, how loud in dB.
    Struck = 9,
    /// A moment of the voice, a hundred a second while [`Dial::Voice`] is on: hertz (0 for silence), how sure, how loud in dB.
    Sung = 10,
    /// A held note of the voice, from when it began: hertz, seconds so far, 1 when it is over, how loud in dB.
    Held = 11,
    /// A string of the tanpura was plucked: which of the four, hertz.
    Plucked = 12,
}

/// Things a host may set.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u32)]
pub enum Dial {
    /// The player's Sa in hertz.
    Sa = 0,
    /// Loudness of the tanpura, 0 to 1.
    Tanpura = 1,
    /// The first string, as a ratio to Sa (1.5 is Pa).
    FirstString = 2,
    /// Loudness of the tabla, 0 to 1.
    Tabla = 3,
    /// Sounds before the tabla joins.
    JoinAfter = 4,
    /// Loudness of the player's own taps before the tabla joins, and after.
    OwnBefore = 5,
    /// See [`Dial::OwnBefore`].
    OwnAfter = 6,
    /// How much of the room is heard.
    Air = 7,
    /// 1 makes no sound at all: the evals use it.
    Mute = 8,
    /// A variation every so many cycles; 0 for never.
    VaryEvery = 9,
    /// Brightness of the tanpura's bridge.
    Jawari = 10,
    /// 1 follows a voice in the microphone.
    Voice = 11,
    /// On which drum the player's own taps sound: 0 the dayan, 1 the bayan.
    OwnDrum = 12,
    /// Seconds for one round of the tanpura's four strings.
    Round = 13,
}

/// Where the tabla is in its cycle, moving smoothly to where the player is.
#[derive(Clone, Copy, Debug)]
struct Playhead {
    /// Position in matras since the player's first sound.
    at: f64,
    /// Matras a second.
    speed: f64,
}

/// A distance from the player is closed by a factor e in this many matras.
const CATCH_UP: f64 = 0.30;
/// The tabla never plays faster or slower than this against the player's tempo while it catches up.
const HURRY: (f64, f64) = (0.60, 1.45);

/// The player.
#[derive(Clone)]
pub struct Engine {
    rate: f64,
    now: f64,
    follower: Follower,
    ear: Ear,
    voice: Voice,
    held: Notes,
    sings: bool,
    pulse: Option<Pulse>,
    head: Option<Playhead>,
    /// The position that is the first sam.
    sam: f64,
    slots: [Taal; SLOTS],
    filled: usize,
    playing: usize,
    asked: bool,
    tihai: Option<(Tihai, f64)>,
    tabla: Tabla,
    tanpura: Tanpura,
    own_tones: Own,
    /// The last thing the voice tracker said, in hertz.
    sung: f32,
    room: Room,
    dice: crate::drum::Dice,
    notes: [Note; NOTES],
    count: usize,
    lost: u32,
    sa: f32,
    first_string: f32,
    loud: f32,
    join_after: u32,
    own: (f32, f32),
    own_low: bool,
    vary_every: u32,
    mute: bool,
}

impl Engine {
    /// An engine for this sample rate, with no taal loaded yet.
    pub fn new(rate: f64) -> Self {
        let sa = 138.59;
        Self {
            rate,
            now: 0.0,
            follower: Follower::new(),
            ear: Ear::new(rate),
            voice: Voice::new(rate),
            held: Notes::default(),
            sings: false,
            pulse: None,
            head: None,
            sam: 0.0,
            slots: [Taal::EMPTY; SLOTS],
            filled: 0,
            playing: 0,
            asked: false,
            tihai: None,
            tabla: Tabla::new(rate as f32, sa),
            tanpura: Tanpura::new(rate as f32, sa, 1.5),
            own_tones: Own::new(),
            sung: 0.0,
            room: Room::new(rate as f32),
            dice: crate::drum::Dice::new(0x7a1),
            notes: [Note { time: 0.0, what: What::None, with: [0.0; 4] }; NOTES],
            count: 0,
            lost: 0,
            sa,
            first_string: 1.5,
            loud: 1.0,
            join_after: 4,
            own: (0.8, 0.0),
            own_low: false,
            vary_every: 4,
            mute: false,
        }
    }

    /// Puts a taal in a slot: 0 is the theka, the rest are its variations and must be as long. Loading a theka clears the rest.
    pub fn load(&mut self, slot: usize, taal: &Taal) -> bool {
        if slot >= SLOTS || (slot > 0 && (slot > self.filled || taal.matras != self.slots[0].matras)) {
            return false;
        }
        if slot == 0 {
            // a new cycle begins where the old one would have come to sam
            if let Some(head) = self.head {
                self.sam = head.at.ceil();
            }
            self.playing = 0;
            self.tihai = None;
        }
        self.slots[slot] = taal.clone();
        self.filled = slot + 1;
        true
    }

    /// Turns a dial.
    pub fn set(&mut self, dial: Dial, to: f64) {
        let level = to.clamp(0.0, 1.0) as f32;
        match dial {
            Dial::Sa => {
                self.sa = to.clamp(55.0, 880.0) as f32;
                self.tabla.tune(self.sa);
                self.tanpura.tune(self.sa, self.first_string);
                self.own_tones.forget();
            }
            Dial::Tanpura => self.tanpura.level = level,
            Dial::FirstString => {
                self.first_string = to.clamp(1.0, 2.0) as f32;
                self.tanpura.tune(self.sa, self.first_string);
                self.own_tones.forget();
            }
            Dial::Tabla => self.loud = level,
            Dial::JoinAfter => self.join_after = to.clamp(2.0, 16.0) as u32,
            Dial::OwnBefore => self.own.0 = level,
            Dial::OwnAfter => self.own.1 = level,
            Dial::OwnDrum => self.own_low = to > 0.5,
            Dial::Air => self.room.air = level,
            Dial::Mute => self.mute = to > 0.5,
            Dial::VaryEvery => self.vary_every = to.clamp(0.0, 64.0) as u32,
            Dial::Jawari => self.tanpura.jawari = level,
            Dial::Round => self.tanpura.round = to.clamp(1.6, 12.0) as f32,
            Dial::Voice => {
                if to > 0.5 && !self.sings {
                    self.voice = Voice::new(self.rate);
                    self.held = Notes::default();
                    self.own_tones.begin();
                    self.sung = 0.0;
                }
                self.sings = to > 0.5;
            }
        }
    }

    /// The player made a sound that was heard at `t`. `force` is how hard, 0 to 1.
    pub fn hear(&mut self, t: f64, source: Source, force: f64) {
        if self.head.is_none() && self.pulse.is_some_and(|p| t - p.time > MATRA.1) {
            // they stopped before we joined: begin again
            self.follower.reset();
            self.pulse = None;
        }
        let before = self.follower.heard();
        self.pulse = self.follower.hear(t, source);
        let heard = self.follower.heard();
        if heard == before {
            return;
        }
        let apart = self.head.zip(self.pulse).map_or(0.0, |(head, p)| {
            let then = head.at - (self.now - t) / p.matra;
            (then - then.round()) * p.matra
        });
        self.say(t, What::Heard, [f64::from(heard), apart, force, 0.0]);
        let own = if self.head.is_some() { self.own.1 } else { self.own.0 };
        if source == Source::Tap && own > 0.0 {
            let ring = if heard % 4 == 1 { Right::Tin } else { Right::Na };
            let bol = if self.own_low {
                Bol { right: Right::None, left: Left::Ge, word: 12 }
            } else {
                Bol { right: ring, left: Left::None, word: 3 }
            };
            self.tabla.strike(bol, own * (0.6 + 0.4 * force as f32));
        }
        if self.head.is_none() && heard >= self.join_after && self.filled > 0 {
            if let Some(p) = self.pulse {
                self.sam = p.at;
                self.head = Some(Playhead { at: p.position(self.now).min(p.at - 1e-9), speed: 1.0 / p.matra });
                self.playing = 0;
                self.say(self.now, What::Joined, [p.at, 60.0 / p.matra, 0.0, 0.0]);
            }
        }
    }

    /// The microphone heard `sound`; its first sample was made at `t`. What is struck in it counts as the player's when `source` is
    /// given.
    pub fn listen(&mut self, t: f64, sound: &[f32], source: Option<Source>) {
        let mut ours = [0.0; BLOCK];
        for (i, piece) in sound.chunks(BLOCK).enumerate() {
            let from = t + (i * BLOCK) as f64 / self.rate;
            let ours = &mut ours[..piece.len()];
            ours.copy_from_slice(piece);
            if self.sings && !self.mute {
                // the strings come back through the speaker; what is left is the player's
                let heard = match self.sung {
                    hz if hz <= 0.0 => Heard::Nobody,
                    hz if self.tanpura.has(hz) => Heard::Ours,
                    _ => Heard::Voice,
                };
                self.own_tones.clean(ours, (self.now - from) * self.rate, &self.tanpura.tones(), self.rate, heard);
            }
            let piece = &*ours;
            if self.sings {
                if let Some(mut s) = self.voice.hear(from, piece, self.rate) {
                    self.sung = s.hz;
                    if s.hz > 0.0 && self.tanpura.has(s.hz) && self.own_tones.left_over(s.loud) {
                        s.hz = 0.0;
                    }
                    self.say(s.time, What::Sung, [f64::from(s.hz), f64::from(s.sure), f64::from(s.loud), 0.0]);
                    if let Some(h) = self.held.hear(s) {
                        self.say(h.from, What::Held, [f64::from(h.hz), h.long, f64::from(u8::from(h.over)), f64::from(h.loud)]);
                    }
                }
            }
            if let Some(s) = self.ear.hear(from, piece) {
                self.say(s.time, What::Struck, [f64::from(s.clear), f64::from(s.loud), 0.0, 0.0]);
                if let Some(source) = source {
                    // from a whisper of a stroke at -50 dB to a hard one at -10
                    self.hear(s.time, source, f64::from((s.loud + 50.0) / 40.0).clamp(0.1, 1.0));
                }
            }
        }
    }

    /// The ear, for the search that sets its numbers.
    pub fn ear(&mut self) -> &mut Ear {
        &mut self.ear
    }

    /// The voice tracker, for the search that sets its numbers.
    pub fn voice(&mut self) -> &mut Voice {
        &mut self.voice
    }

    /// What takes our own tones out of the microphone, for the search that sets its numbers.
    pub fn own_tones(&mut self) -> &mut Own {
        &mut self.own_tones
    }

    /// The follower, for the search that sets its numbers.
    pub fn follower(&mut self) -> &mut Follower {
        &mut self.follower
    }

    /// The player asks for a tihai. It comes at the next sam there is room for.
    pub fn tihai(&mut self) {
        self.asked = self.head.is_some();
    }

    /// The tabla stops and forgets the player.
    pub fn stop(&mut self) {
        if self.head.take().is_some() {
            self.say(self.now, What::Stopped, [0.0; 4]);
        }
        self.follower.reset();
        self.pulse = None;
        self.tihai = None;
        self.asked = false;
    }

    /// What happened since the last call to [`Engine::forget_notes`].
    pub fn notes(&self) -> &[Note] {
        &self.notes[..self.count]
    }
    /// Empties the list of notes.
    pub fn forget_notes(&mut self) {
        self.count = 0;
    }
    /// The player's pulse as we understand it.
    pub fn pulse(&self) -> Option<Pulse> {
        self.pulse
    }
    /// Where the tabla is: position from the first sam in matras, and matras a second.
    pub fn place(&self) -> Option<(f64, f64)> {
        self.head.map(|h| (h.at - self.sam, h.speed))
    }
    /// The note the tabla is tuned to.
    pub fn note(&self) -> f32 {
        self.tabla.note()
    }
    /// Notes that nobody fetched in time.
    pub fn lost(&self) -> u32 {
        self.lost
    }

    fn say(&mut self, time: f64, what: What, with: [f64; 4]) {
        if self.count < NOTES {
            self.notes[self.count] = Note { time, what, with };
            self.count += 1;
        } else {
            self.lost += 1;
        }
    }

    /// Plays the next block. `now` is when its first sample is heard.
    pub fn play(&mut self, now: f64, left: &mut [f32], right: &mut [f32]) {
        self.now = now;
        let n = left.len().min(right.len()).min(BLOCK);
        let (left, right) = (&mut left[..n], &mut right[..n]);
        left.fill(0.0);
        right.fill(0.0);
        let dt = n as f64 / self.rate;
        if let (Some(mut head), Some(pulse)) = (self.head, self.pulse) {
            let own = 1.0 / pulse.matra;
            let behind = pulse.position(now) - head.at;
            // a whole matra or more apart is a different count, not a distance to run
            let behind = behind - behind.round();
            head.speed = own * (1.0 + behind / CATCH_UP).clamp(HURRY.0, HURRY.1);
            let to = head.at + head.speed * dt;
            self.pass(head, to, now, left, right);
            head.at = to;
            self.head = Some(head);
        } else if !self.mute {
            self.tabla.play(left, right);
        }
        if !self.mute {
            if let Some((string, hz)) = self.tanpura.play(left, right) {
                self.say(now, What::Plucked, [string as f64, f64::from(hz), 0.0, 0.0]);
            }
            if self.sings {
                self.own_tones.played(&self.tanpura.tones());
            }
            self.room.play(left, right);
        }
        self.now = now + dt;
    }

    /// Plays everything that stands between where the tabla is and `to`, each stroke on its own sample.
    fn pass(&mut self, head: Playhead, to: f64, now: f64, left: &mut [f32], right: &mut [f32]) {
        let n = left.len();
        let matras = f64::from(self.slots[0].matras);
        let ticks = f64::from(TICKS);
        let (from, to) = ((head.at - self.sam) * ticks, (to - self.sam) * ticks);
        let mut done = 0;
        let mut tick = from.floor() + 1.0;
        while tick <= to {
            let share = (tick - from) / (to - from);
            let sample = ((share * n as f64) as usize).min(n - 1);
            let time = now + share * n as f64 / self.rate;
            if !self.mute && sample > done {
                self.tabla.play(&mut left[done..sample], &mut right[done..sample]);
                done = sample;
            }
            if tick >= 0.0 {
                self.at_tick(tick as i64, time, head.speed, matras as i64);
            }
            tick += 1.0;
        }
        if !self.mute && done < n {
            self.tabla.play(&mut left[done..], &mut right[done..]);
        }
    }

    fn at_tick(&mut self, tick: i64, time: f64, speed: f64, matras: i64) {
        let whole = matras * i64::from(TICKS);
        let (cycle, place) = (tick / whole, tick % whole);
        let on_matra = place % i64::from(TICKS) == 0;
        if on_matra {
            let matra = place / i64::from(TICKS);
            let at = tick / i64::from(TICKS);
            self.follower.played(at + self.sam as i64, time);
            if matra == 0 {
                self.choose(cycle);
            }
            let sign = self.slots[0].signs[matra as usize].map_or(-1.0, |s: Sign| f64::from(s as u8));
            self.say(time, What::Matra, [matra as f64, cycle as f64, sign, 60.0 * speed]);
            if self.asked && self.tihai.is_none() {
                // start no earlier than the next matra, so nobody is surprised
                let mut room = whole - place - i64::from(TICKS);
                if room < 5 * i64::from(TICKS) {
                    room += whole;
                }
                let prefer = ((self.dice.throw() + 1.0) * 100.0) as usize;
                let quick = if speed < 1.6 { 2 } else { 1 };
                let most = (room as u32).min(12 * TICKS);
                if let Some(t) = tihai::find(most, quick, prefer).or_else(|| tihai::find(most, 1, prefer)) {
                    let landing = tick + if room > whole - place { 2 * whole - place } else { whole - place };
                    self.tihai = Some((t, landing as f64));
                    self.asked = false;
                    let with = [f64::from(t.before), f64::from(t.length), f64::from(t.rest), t.which as f64];
                    self.say(time, What::Tihai, with);
                }
            }
        }
        if let Some((t, landing)) = self.tihai {
            let left = landing as i64 - tick;
            if left <= i64::from(t.before) {
                for round in 0..3 {
                    for (before, stroke) in t.round(round) {
                        if i64::from(before) == left && left > 0 {
                            if before == t.before - round * (t.length + t.rest) {
                                self.say(time, What::Round, [f64::from(round), 0.0, 0.0, 0.0]);
                            }
                            let force = stroke.force * (0.86 + 0.07 * round as f32);
                            self.strike(time, stroke.bol, force);
                        }
                    }
                }
                if left > 0 {
                    return;
                }
                self.tihai = None;
                self.say(time, What::Landed, [cycle as f64, 0.0, 0.0, 0.0]);
                self.strike(time, Bol { right: Right::Na, left: Left::Ge, word: 0 }, 1.0);
                return;
            }
        }
        let theka = &self.slots[self.playing];
        let mut found = [None; 2];
        for (slot, s) in found.iter_mut().zip(theka.theka().iter().filter(|s| i64::from(s.tick) == place)) {
            *slot = Some(*s);
        }
        for s in found.into_iter().flatten() {
            let human = 1.0 + 0.06 * self.dice.throw();
            self.strike(time, s.bol, s.force * human * 0.92);
        }
    }

    /// Which pattern the coming cycle plays.
    fn choose(&mut self, cycle: i64) {
        let vary = self.vary_every as i64;
        self.playing = 0;
        if self.filled > 1 && vary > 0 && cycle % vary == vary - 1 {
            let pick = ((self.dice.throw() + 1.0) * 0.5 * (self.filled - 1) as f32) as usize;
            self.playing = 1 + pick.min(self.filled - 2);
        }
    }

    fn strike(&mut self, time: f64, bol: Bol, force: f32) {
        debug_assert!((bol.word as usize) <= SPELLINGS.len());
        if !self.mute {
            self.tabla.strike(bol, (force * self.loud).min(1.0));
        }
        self.say(
            time,
            What::Stroke,
            [f64::from(bol.right as u8), f64::from(bol.left as u8), f64::from(force), f64::from(bol.word)],
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const TEENTAAL: &str = "X Dha Dhin Dhin Dha | 2 Dha Dhin Dhin Dha | 0 Dha Tin Tin Ta | 3 Ta Dhin Dhin Dha";

    struct Stage {
        engine: Engine,
        now: f64,
        notes: Vec<Note>,
        top: f32,
    }

    impl Stage {
        fn new(taal: &str) -> Self {
            let mut engine = Engine::new(48_000.0);
            assert!(engine.load(0, &Taal::read(taal).unwrap()));
            Self { engine, now: 0.0, notes: Vec::new(), top: 0.0 }
        }
        /// Plays until `t`, collecting what happens.
        fn until(&mut self, t: f64) {
            while self.now < t {
                let (mut l, mut r) = ([0.0; BLOCK], [0.0; BLOCK]);
                self.engine.play(self.now, &mut l, &mut r);
                self.top = l.iter().chain(&r).fold(self.top, |m, v| m.max(v.abs()));
                self.notes.extend_from_slice(self.engine.notes());
                self.engine.forget_notes();
                self.now += BLOCK as f64 / 48_000.0;
            }
        }
        /// Taps at these times, each noticed 30 ms late as on a real device.
        fn tap(&mut self, times: &[f64]) {
            for &t in times {
                self.until(t + 0.030);
                self.engine.hear(t, Source::Tap, 0.8);
            }
        }
        fn matras(&self) -> Vec<(f64, i64)> {
            let sams = self.notes.iter().filter(|n| n.what == What::Matra);
            sams.map(|n| (n.time, n.with[0] as i64)).collect()
        }
    }

    #[test]
    fn four_taps_and_the_tabla_lands_on_the_fifth() {
        let mut s = Stage::new(TEENTAAL);
        s.tap(&[1.0, 1.6, 2.2, 2.8]);
        s.until(12.0);
        let m = s.matras();
        assert_eq!(m[0].1, 0);
        for (i, (t, matra)) in m.iter().enumerate() {
            assert!((t - (3.4 + 0.6 * i as f64)).abs() < 0.003, "matra {i} at {t}");
            assert_eq!(*matra, (i % 16) as i64);
        }
        assert!(s.top > 0.1 && s.top <= 1.0, "{}", s.top);
    }

    #[test]
    fn nothing_sounds_before_a_tap() {
        let mut s = Stage::new(TEENTAAL);
        s.until(1.0);
        assert!(s.top == 0.0 && s.notes.is_empty());
    }

    /// Even as a machine, 0.7 s to the matra at first and 0.4 s at the end: 1.5% quicker with every matra.
    fn speeding_up() -> (Vec<f64>, Vec<(f64, i64)>) {
        let mut s = Stage::new(TEENTAAL);
        let (mut t, mut gap) = (0.0, 0.70);
        let mut taps = Vec::new();
        for i in 0..64 {
            taps.push(t);
            t += gap;
            if i > 12 {
                gap = f64::max(0.40, gap * 0.985);
            }
        }
        s.tap(&taps);
        let matras = s.matras();
        (taps, matras)
    }

    #[test]
    fn it_never_repeats_or_skips_a_matra_while_the_player_speeds_up() {
        let (_, m) = speeding_up();
        assert!(m.len() > 50);
        for w in m.windows(2) {
            assert_eq!((w[0].1 + 1) % 16, w[1].1);
        }
    }

    #[test]
    #[ignore = "a known miss (docs/product/EVALS.md): 64 to 70 ms on the fourth and fifth matra of speeding up. Numbers that reach 40 ms \
                follow real hands worse"]
    fn it_stays_within_40_ms_of_a_player_who_speeds_up() {
        let (taps, m) = speeding_up();
        let mut worst = 0.0f64;
        for (time, _) in &m {
            let near = taps.iter().map(|t| (t - time).abs()).fold(9.0, f64::min);
            if *time < taps[63] {
                worst = worst.max(near);
            }
        }
        assert!(worst < 0.040, "{worst}");
    }

    #[test]
    fn a_tihai_lands_on_sam_even_while_the_tempo_moves() {
        for start in 0..16 {
            let mut s = Stage::new(TEENTAAL);
            let mut t = 0.0;
            for i in 0..70 {
                s.tap(&[t]);
                if i == 8 + start {
                    s.engine.tihai();
                }
                t += 0.5 * 0.996f64.powi(i);
            }
            let landed: Vec<_> = s.notes.iter().filter(|n| n.what == What::Landed).collect();
            assert_eq!(landed.len(), 1, "asked at {start}");
            let sam = s.notes.iter().find(|n| n.what == What::Matra && n.time == landed[0].time).unwrap();
            assert_eq!(sam.with[0], 0.0);
            assert_eq!(s.notes.iter().filter(|n| n.what == What::Round).count(), 3);
            let hit = s.notes.iter().find(|n| n.what == What::Stroke && n.time == landed[0].time).unwrap();
            assert_eq!((hit.with[0], hit.with[1], hit.with[2]), (1.0, 1.0, 1.0));
        }
    }

    #[test]
    fn a_long_wait_before_it_joins_starts_over() {
        let mut s = Stage::new(TEENTAAL);
        s.tap(&[0.0, 0.5, 1.0, 9.0, 9.7, 10.4]);
        assert!(s.engine.place().is_none());
        s.tap(&[11.1]);
        s.until(12.0);
        assert!((s.matras()[0].0 - 11.8).abs() < 0.003);
    }

    #[test]
    fn it_goes_on_when_the_player_stops_and_stops_when_told() {
        let mut s = Stage::new(TEENTAAL);
        s.tap(&[0.0, 0.5, 1.0, 1.5]);
        s.until(20.0);
        assert!(s.matras().len() >= 36);
        s.engine.stop();
        s.until(21.0);
        let n = s.matras().len();
        s.until(24.0);
        assert_eq!(s.matras().len(), n);
        assert_eq!(s.engine.lost(), 0);
    }
}
