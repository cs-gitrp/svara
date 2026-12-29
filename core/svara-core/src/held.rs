//! Finds the notes somebody holds in a voice that never stops moving.
//!
//! A held note is a stretch where the voice stays around one place long enough to be meant. A shake around it still counts, a slide
//! through it doesn't. It is told twice: once as soon as we are sure, so that a screen can answer while it is being sung, and once
//! when it is over, with its real length and its real middle.

use crate::voice::Sung;

/// The voice may be this far from the middle of the note, in cents.
const WIDE: f32 = 75.0;
/// This long and it was meant (seconds).
pub const MEANT: f64 = 0.12;
/// The tally of where the voice was goes this far to both sides of where the note began, in steps of this many cents.
const STEPS: usize = 88;
const STEP: f32 = 4.0;
/// Being away for this long ends it (seconds). A consonant is shorter.
const AWAY: f64 = 0.05;

/// A note that was held.
#[derive(Clone, Copy, Debug, PartialEq, Default)]
pub struct Held {
    /// When it began, in seconds.
    pub from: f64,
    /// How long it has lasted.
    pub long: f64,
    /// Its middle, in hertz.
    pub hz: f32,
    /// How loud, in dB below full scale: the average.
    pub loud: f32,
    /// Whether it is over.
    pub over: bool,
}

/// How long the voice was at which pitch while one note was held. Its middle is the median: the scoop into a note and the way out of
/// it, which every singer has, don't move it.
#[derive(Clone, Copy)]
struct Tally {
    from: f32,
    at: [u16; STEPS],
}

impl Default for Tally {
    fn default() -> Self {
        Self { from: 0.0, at: [0; STEPS] }
    }
}

impl Tally {
    fn new(around: f32, moments: f32) -> Self {
        let mut new = Self { from: around - STEP * (STEPS / 2) as f32, at: [0; STEPS] };
        new.at[STEPS / 2] = moments as u16;
        new
    }

    fn add(&mut self, c: f32) {
        let i = ((c - self.from) / STEP).clamp(0.0, (STEPS - 1) as f32) as usize;
        self.at[i] = self.at[i].saturating_add(1);
    }

    fn middle(&self) -> f32 {
        let half = 0.5 * self.at.iter().map(|&n| f32::from(n)).sum::<f32>();
        let mut below = 0.0;
        for (i, &n) in self.at.iter().enumerate() {
            let n = f32::from(n);
            if n > 0.0 && below + n >= half {
                return self.from + STEP * (i as f32 + (half - below) / n);
            }
            below += n;
        }
        self.from
    }
}

/// Watches one voice.
#[derive(Clone, Copy, Default)]
pub struct Notes {
    from: f64,
    last: f64,
    /// The middle so far, in cents from 1 Hz, and how much has gone into it.
    middle: f32,
    tally: Tally,
    loud: f32,
    count: f32,
    told: bool,
    /// Where the voice went when it left, in case it stays there.
    next: Option<(f64, f32, f32, f32)>,
}

fn cents(hz: f32) -> f32 {
    1200.0 * hz.log2()
}

impl Notes {
    /// The next moment of the voice. Gives a note when one is sure, and again when it is over.
    pub fn hear(&mut self, s: Sung) -> Option<Held> {
        if s.hz > 0.0 {
            let c = cents(s.hz);
            if self.count > 0.0 && (c - self.middle).abs() < WIDE {
                self.count += 1.0;
                // the start of a note is often a scoop from below; the middle follows quickly at first and then settles
                let share = (1.0 / self.count).max(0.02);
                self.middle += share * (c - self.middle);
                self.tally.add(c);
                self.loud += share * (s.loud - self.loud);
                self.last = s.time;
                self.next = None;
                if !self.told && s.time - self.from >= MEANT {
                    self.told = true;
                    return Some(self.held(false));
                }
                return None;
            }
            // somewhere else: perhaps a new note, perhaps on the way to one
            self.next = Some(match self.next {
                Some((from, middle, loud, n)) if (c - middle).abs() < WIDE => {
                    let n = n + 1.0;
                    (from, middle + (c - middle) / n, loud + (s.loud - loud) / n, n)
                }
                _ => (s.time, c, s.loud, 1.0),
            });
        }
        if self.count > 0.0 && s.time - self.last < AWAY {
            return None;
        }
        let out = self.told.then(|| self.held(true));
        *self = match self.next {
            Some((from, middle, loud, count)) if s.hz > 0.0 => {
                Self { from, last: s.time, middle, tally: Tally::new(middle, count), loud, count, told: false, next: None }
            }
            _ => Self::default(),
        };
        out
    }

    fn held(&self, over: bool) -> Held {
        let middle = if over { self.tally.middle() } else { self.middle };
        Held { from: self.from, long: self.last - self.from, hz: (middle / 1200.0).exp2(), loud: self.loud, over }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(way: impl Fn(f64) -> Option<f32>, seconds: f64) -> Vec<Held> {
        let mut n = Notes::default();
        (0..(seconds * 100.0) as usize)
            .filter_map(|i| {
                let time = i as f64 / 100.0;
                let hz = way(time).map_or(0.0, |c| 220.0 * (c / 1200.0).exp2());
                n.hear(Sung { time, hz, sure: 0.9, loud: -20.0 })
            })
            .collect()
    }
    fn over(all: &[Held]) -> Vec<(f64, f64, f32)> {
        all.iter().filter(|h| h.over).map(|h| (h.from, h.long, 1200.0 * (h.hz / 220.0).log2())).collect()
    }

    #[test]
    fn a_note_is_told_while_it_is_sung_and_again_when_it_is_over() {
        let all = run(|t| (t < 0.8).then_some(0.0), 1.2);
        assert_eq!(all.len(), 2);
        assert!(!all[0].over && (all[0].long - MEANT).abs() < 0.011);
        assert!(all[1].over && (all[1].long - 0.79).abs() < 0.011 && all[1].from < 0.001);
    }

    #[test]
    fn steps_become_notes_and_the_slide_between_them_does_not() {
        // sa for half a second, a meend of a fifth over 0.35 s, pa for half a second
        let all = over(&run(|t| (t < 1.35).then_some((700.0 * (t - 0.5) / 0.35).clamp(0.0, 700.0) as f32), 1.6));
        assert_eq!(all.len(), 2, "{all:?}");
        assert!(all[0].2.abs() < 12.0 && (all[1].2 - 700.0).abs() < 12.0, "{all:?}");
    }

    #[test]
    fn a_shake_is_one_note_around_its_middle() {
        let all = over(&run(|t| (t < 1.5).then_some(400.0 + 45.0 * (t * 5.5 * core::f64::consts::TAU).sin() as f32), 1.7));
        assert_eq!(all.len(), 1, "{all:?}");
        assert!((all[0].2 - 400.0).abs() < 14.0, "{all:?}");
    }

    #[test]
    fn the_slides_into_a_note_and_out_of_it_do_not_move_its_middle() {
        // up from Re in 90 ms, Ga for 0.6 s with a small shake, and down again
        let way = |t: f64| {
            let k = if t < 0.4 { 0.0 } else { ((t - 0.4) / 0.09).min(1.0) - ((t - 1.09) / 0.09).clamp(0.0, 1.0) };
            204.0 + 182.0 * k + 7.0 * (t * 5.2 * core::f64::consts::TAU).sin()
        };
        let all = over(&run(|t| (t < 1.6).then_some(way(t) as f32), 1.8));
        assert_eq!(all.len(), 3, "{all:?}");
        assert!((all[1].2 - 386.0).abs() < 3.0, "{all:?}");
    }

    #[test]
    fn the_same_note_sung_twice_is_two_notes_but_a_consonant_does_not_cut_one() {
        let twice = over(&run(|t| (t < 0.4 || (0.55..1.0).contains(&t)).then_some(0.0), 1.3));
        assert_eq!(twice.len(), 2, "{twice:?}");
        let once = over(&run(|t| (t < 0.4 || (0.43..1.0).contains(&t)).then_some(0.0), 1.3));
        assert_eq!(once.len(), 1, "{once:?}");
    }

    #[test]
    fn a_touch_on_the_way_is_not_a_held_note() {
        let all = over(&run(|t| (t < 1.0).then_some(if (0.45..0.52).contains(&t) { 200.0 } else { 0.0 }), 1.3));
        assert!(all.iter().all(|h| h.2.abs() < 12.0), "{all:?}");
    }
}
