//! Tihais: one phrase three times, and the last stroke of the third falls on sam.
//!
//! The landing is arithmetic, not luck. A phrase whose last stroke stands `length` ticks after its first, played three times with
//! `rest` ticks between, ends `3 * length + 2 * rest` after it began. We look for a phrase and a rest that make this reach sam
//! exactly from a place we can still start at. If there is none, there is no tihai.

use crate::taal::{phrase, Stroke, TICKS};

/// The phrases to choose from, simplest first. The last stroke is the one that lands.
pub const PHRASES: [&str; 6] =
    ["Dha -Dha", "TiTa Dha", "Dha TiRaKiTa Dha", "TiRaKiTa DhaTi Dha", "TiTa KaTa GaDi GiNa Dha", "DhaTi DhaGe TiNa KaTa Dha"];
/// The most strokes one phrase has.
pub const LONGEST: usize = 24;

/// A tihai, ready to be played.
#[derive(Clone, Copy, Debug)]
pub struct Tihai {
    strokes: [Stroke; LONGEST],
    count: usize,
    /// Ticks from a phrase's first stroke to its last.
    pub length: u32,
    /// Ticks of rest after the last stroke before the phrase begins again.
    pub rest: u32,
    /// Ticks before sam at which it begins.
    pub before: u32,
    /// Which of [`PHRASES`] it is.
    pub which: usize,
}

impl Tihai {
    /// The strokes of one of the three rounds, as ticks **before** sam and the stroke itself. The very last is 0.
    pub fn round(&self, round: u32) -> impl Iterator<Item = (u32, Stroke)> + '_ {
        let start = round * (self.length + self.rest);
        self.strokes[..self.count].iter().map(move |s| (self.before - start - s.tick, *s))
    }

    /// Whether it lands. Checked before every one that is played.
    pub fn lands(&self) -> bool {
        self.count > 0
            && self.strokes[self.count - 1].tick == self.length
            && 3 * self.length + 2 * self.rest == self.before
            && self.round(2).last().is_some_and(|(before, _)| before == 0)
    }
}

/// Finds a tihai that begins at most `room` ticks before sam. `speed` is how many times faster than written the phrase may
/// be played (1 or 2), `prefer` picks among the ones that fit.
pub fn find(room: u32, speed: u32, prefer: usize) -> Option<Tihai> {
    let mut best: Option<(u32, Tihai)> = None;
    for turn in 0..PHRASES.len() {
        let which = (prefer + turn) % PHRASES.len();
        let mut strokes = [Stroke::default(); LONGEST];
        let mut count = 0;
        if phrase(PHRASES[which], &mut strokes, &mut count).is_err() || count == 0 {
            continue;
        }
        if strokes[..count].iter().any(|s| !s.tick.is_multiple_of(speed)) {
            continue;
        }
        for s in &mut strokes[..count] {
            s.tick /= speed;
            s.force = 0.8;
        }
        strokes[count - 1].force = 0.95;
        let length = strokes[count - 1].tick;
        // rests from half a matra to three, in halves
        for half in 1..=6 {
            let rest = half * TICKS / 2;
            let before = 3 * length + 2 * rest;
            if before > room {
                continue;
            }
            let t = Tihai { strokes, count, length, rest, before, which };
            // begin on a matra if possible, use the room there is, and take the preferred phrase
            let off = if before.is_multiple_of(TICKS) { 0 } else { 40 };
            let cost = off + (room - before) / TICKS * 2 + turn as u32 * 5;
            if t.lands() && best.as_ref().is_none_or(|(c, _)| cost < *c) {
                best = Some((cost, t));
            }
        }
    }
    best.map(|(_, t)| t)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_tihai_lands_on_sam() {
        let mut found = 0;
        for room in 0..(32 * TICKS) {
            for speed in [1, 2] {
                for prefer in 0..PHRASES.len() {
                    if let Some(t) = find(room, speed, prefer) {
                        found += 1;
                        assert!(t.lands() && t.before <= room);
                        let mut hits: Vec<u32> = Vec::new();
                        for round in 0..3 {
                            hits.extend(t.round(round).map(|(b, _)| b));
                        }
                        // three equal rounds, in order, the last stroke at 0
                        assert!(hits.windows(2).all(|w| w[0] > w[1]), "{hits:?}");
                        assert_eq!(*hits.last().unwrap(), 0);
                        let n = hits.len() / 3;
                        for i in 0..n {
                            assert_eq!(hits[i] - hits[n + i], hits[n + i] - hits[2 * n + i]);
                        }
                    }
                }
            }
        }
        assert!(found > 5000);
    }

    #[test]
    fn with_no_room_there_is_none() {
        assert!(find(TICKS, 1, 0).is_none());
    }

    #[test]
    fn it_begins_on_a_matra_when_it_can() {
        for matras in 5..=16 {
            let t = find(matras * TICKS, 1, 0).unwrap();
            assert!(t.before.is_multiple_of(TICKS), "{matras} {t:?}");
        }
    }
}
