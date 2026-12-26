//! Sargam as a teacher writes it, turned into a sung phrase: `N. R G - ~R - S -`
//!
//! It reads like the taals do: one word is one matra, `-` lets the last note go on, and a word of several notes shares the
//! matra between them (`GR` is two halves). A dot after a note is the octave below, `'` the octave above, `_` a breath.
//! `~G` glides into Ga (a meend), `(M)G` touches Ma on the way in (a kan), `G%` swings slowly (andolan).
//!
//! This is how Svara writes what it sings itself. What people sing is heard, and needs none of it.

use crate::phrase::{Beat, Contour, Ornament, OrnamentKind, Phrase, Source, Swara, SwaraName, Timing, EVERY_MS, VERSION};
use crate::rights::{Kind, Owner, Rights};

/// Where each note stands, in cents from Sa: the pure ratios a tanpura leads the ear to.
const PURE: [i16; 12] = [0, 112, 204, 316, 386, 498, 590, 702, 814, 884, 996, 1088];
const NAMES: [(char, SwaraName); 12] = {
    use SwaraName::{d, g, m, n, r, D, G, M, N, P, R, S};
    [('S', S), ('r', r), ('R', R), ('g', g), ('G', G), ('m', m), ('M', M), ('P', P), ('d', d), ('D', D), ('n', n), ('N', N)]
};
/// An ordinary step from note to note, a touched note, and how far under a voice begins.
const STEP_MS: f64 = 80.0;
const KAN_MS: u32 = 70;
const SCOOP: f64 = 70.0;
/// Andolan: how far each way, and swings a minute.
const SWING: i16 = 35;
const SWINGS: u16 = 170;

/// What a phrase is written down with.
#[derive(Clone, Copy, Debug)]
pub struct Page<'a> {
    /// The notes.
    pub sargam: &'a str,
    /// The taal it stands in, and the matra it begins on (0 is sam).
    pub taal: Option<(&'a str, u32)>,
    /// How long a matra is.
    pub matra_ms: u32,
    /// Sa, in hertz.
    pub sa_hz: f64,
}

struct Sung {
    place: usize,
    octave: i8,
    start: f64,
    end: f64,
    glide: bool,
    swing: bool,
    kan: Option<i16>,
    /// It follows a breath, or nothing.
    fresh: bool,
}

/// Sings what is written.
///
/// # Errors
/// The place in the text, in bytes, of the first thing that isn't sargam.
pub fn sing(page: &Page<'_>, id: String, made_at: u64) -> Result<Phrase, usize> {
    let (notes, matras) = read(page.sargam)?;
    let matra = f64::from(page.matra_ms.max(100));
    let ms = |at: f64| (at * matra).round() as u32;
    let cents = |n: &Sung| f64::from(PURE[n.place]) + 1200.0 * f64::from(n.octave);

    let mut contour = Contour::default();
    let mut ornaments = Vec::new();
    for i in 0..ms(f64::from(matras)) / EVERY_MS {
        let at = f64::from(i * EVERY_MS) + f64::from(EVERY_MS) / 2.0;
        let k = notes.iter().rposition(|n| n.start * matra <= at);
        let here = k.map(|k| &notes[k]).filter(|n| n.end * matra > at);
        contour.cents.push(here.map(|n| {
            let k = k.unwrap_or(0);
            let since = at - n.start * matra;
            // the way from the note before: a step is quick, a meend was already under way in the note it leaves
            let from = if n.fresh { cents(n) - SCOOP } else { cents(&notes[k - 1]) };
            let mut y = cents(n) + (from - cents(n)) * (1.0 - smooth(0.5 + since / STEP_MS));
            if n.glide {
                y = cents(n);
            }
            if let Some(next) = notes.get(k + 1).filter(|x| x.glide && !x.fresh) {
                let way = meend(n, matra);
                y += (cents(next) - cents(n)) * smooth(1.0 - (n.end * matra - at) / way);
            } else if let Some(next) = notes.get(k + 1).filter(|x| !x.fresh && x.kan.is_none()) {
                y += (cents(next) - cents(n)) * smooth(0.5 - (n.end * matra - at) / STEP_MS);
            }
            if let Some(kan) = n.kan {
                y += (f64::from(kan) - cents(n)) * (1.0 - smooth(since / f64::from(KAN_MS) - 0.4));
            }
            if n.swing {
                let turn = since / 60_000.0 * f64::from(SWINGS) * std::f64::consts::TAU;
                y -= f64::from(SWING) * turn.sin() * smooth(since / 200.0);
            }
            y.round() as i16
        }));
        contour.db.push(here.map_or(-90, |n| {
            let (since, left) = (at - n.start * matra, n.end * matra - at);
            let in_ = if n.fresh { smooth(since / 60.0) } else { 1.0 - 0.12 * (1.0 - smooth(since / 90.0)) };
            let last = notes.last().is_some_and(|l| std::ptr::eq(l, n));
            let out = if last { smooth(left / 220.0) } else { 1.0 };
            (-14.0 + 40.0 * (in_ * out).max(0.02).log10()).round() as i8
        }));
    }

    let mut swaras = Vec::new();
    for (k, n) in notes.iter().enumerate() {
        let (start_ms, end_ms) = (ms(n.start), ms(n.end));
        let c = cents(n) as i16;
        if let Some(kan) = n.kan {
            let end_ms = (start_ms + KAN_MS).min(end_ms);
            ornaments.push(Ornament {
                kind: OrnamentKind::Kan,
                start_ms,
                end_ms,
                from_cents: kan,
                to_cents: c,
                per_minute: None,
            });
        }
        if n.swing {
            let (from_cents, to_cents) = (c - SWING, c + SWING);
            ornaments.push(Ornament {
                kind: OrnamentKind::Andolan,
                start_ms,
                end_ms,
                from_cents,
                to_cents,
                per_minute: Some(SWINGS),
            });
        }
        if let Some(next) = notes.get(k + 1).filter(|x| x.glide && !x.fresh) {
            let start_ms = end_ms - meend(n, matra).round() as u32;
            let to_cents = cents(next) as i16;
            ornaments.push(Ornament { kind: OrnamentKind::Meend, start_ms, end_ms, from_cents: c, to_cents, per_minute: None });
        }
        swaras.push(Swara {
            name: NAMES[n.place].1,
            octave: n.octave,
            start_ms,
            end_ms,
            off_cents: PURE[n.place] - 100 * n.place as i16,
            held: f64::from(end_ms - start_ms) > 1.5 * STEP_MS,
        });
    }
    ornaments.sort_by_key(|o| o.start_ms);
    let timing = page.taal.map(|(taal, from)| Timing {
        taal: taal.to_owned(),
        beats: (0..=matras).map(|m| Beat { at_ms: ms(f64::from(m)), tick: 24 * (from + m) }).collect(),
    });
    let source = Source { kind: Kind::Generated, owner: Owner::Svara, sa_hz: page.sa_hz, of: None, at_ms: 0 };
    Ok(Phrase {
        version: VERSION,
        id,
        parent: None,
        made_at,
        sa_hz: page.sa_hz,
        contour,
        swaras,
        ornaments,
        raga: None,
        timing,
        source,
        rights: Rights::ALL,
    })
}

/// How long the glide out of a note takes: most of it, but never so long that the note itself isn't heard.
fn meend(n: &Sung, matra: f64) -> f64 {
    ((n.end - n.start) * matra * 0.62).min(900.0)
}

fn smooth(x: f64) -> f64 {
    let x = x.clamp(0.0, 1.0);
    x * x * (3.0 - 2.0 * x)
}

fn read(text: &str) -> Result<(Vec<Sung>, u32), usize> {
    let mut notes: Vec<Sung> = Vec::new();
    let (mut matras, mut quiet) = (0_u32, true);
    let mut at = 0;
    for word in text.split_inclusive(char::is_whitespace) {
        let here = at;
        at += word.len();
        let word = word.trim_end();
        if word.is_empty() || word == "|" {
            continue;
        }
        let parts = split(word).map_err(|e| here + e)?;
        let share = 1.0 / parts.len() as f64;
        for (i, (from, part)) in parts.iter().enumerate() {
            let start = f64::from(matras) + i as f64 * share;
            match *part {
                "-" => match notes.last_mut() {
                    Some(n) if !quiet => n.end = start + share,
                    _ => return Err(here + from), // nothing is sounding
                },
                "_" => quiet = true,
                note => {
                    let mut n = one(note).ok_or(here + from)?;
                    (n.start, n.end, n.fresh) = (start, start + share, quiet);
                    n.glide &= !quiet;
                    notes.push(n);
                    quiet = false;
                }
            }
        }
        matras += 1;
    }
    if notes.is_empty() {
        Err(0)
    } else {
        Ok((notes, matras))
    }
}

/// Cuts a word into its notes, each with everything that belongs to it.
fn split(word: &str) -> Result<Vec<(usize, &str)>, usize> {
    let mut out = Vec::new();
    let (mut from, mut open, mut named) = (0, false, false);
    for (i, c) in word.char_indices() {
        let begins = !open && (matches!(c, '~' | '(' | '-' | '_') || (c.is_ascii_alphabetic() && named));
        if begins && named {
            out.push((from, &word[from..i]));
            (from, named) = (i, false);
        }
        match c {
            '(' => open = true,
            ')' => open = false,
            '-' | '_' => named = true,
            c if c.is_ascii_alphabetic() => named |= !open,
            '~' | '.' | '\'' | '%' => {}
            _ => return Err(i),
        }
    }
    out.push((from, &word[from..]));
    Ok(out)
}

fn one(text: &str) -> Option<Sung> {
    let glide = text.starts_with('~');
    let mut rest = text.trim_start_matches('~');
    let mut kan = None;
    if let Some(inside) = rest.strip_prefix('(') {
        let (touched, after) = inside.split_once(')')?;
        let (place, octave, left) = pitch(touched)?;
        kan = left.is_empty().then_some(PURE[place] + 1200 * i16::from(octave));
        kan?;
        rest = after;
    }
    let (place, octave, left) = pitch(rest)?;
    let swing = left == "%";
    (swing || left.is_empty()).then_some(Sung { place, octave, start: 0.0, end: 0.0, glide, swing, kan, fresh: false })
}

fn pitch(text: &str) -> Option<(usize, i8, &str)> {
    let place = NAMES.iter().position(|(c, _)| text.starts_with(*c))?;
    let rest = &text[1..];
    let marks = rest.len() - rest.trim_start_matches(['.', '\'']).len();
    let octave = rest[..marks].chars().map(|c| if c == '.' { -1 } else { 1 }).sum::<i8>();
    (-2..=2).contains(&octave).then_some((place, octave, &rest[marks..]))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sung(sargam: &str) -> Result<Phrase, usize> {
        sing(&Page { sargam, taal: Some(("teentaal", 8)), matra_ms: 600, sa_hz: 146.83 }, "a".into(), 0)
    }

    #[test]
    fn notes_octaves_and_shared_matras_are_read() {
        let p = sung("N. R GM - _ S'").unwrap();
        let read: Vec<_> = p.swaras.iter().map(|s| (s.name, s.octave, s.start_ms, s.end_ms)).collect();
        use SwaraName::{G, M, N, R, S};
        assert_eq!(read, [(N, -1, 0, 600), (R, 0, 600, 1200), (G, 0, 1200, 1500), (M, 0, 1500, 2400), (S, 1, 3000, 3600)]);
        assert_eq!(p.contour.cents[270], None, "a breath is silent");
        assert_eq!(p.length_ms(), 3600);
        p.check().unwrap();
    }

    #[test]
    fn a_meend_never_breaks_into_steps() {
        let p = sung("G - ~R - S").unwrap();
        let c: Vec<i32> = p.contour.cents.iter().flatten().map(|&c| i32::from(c)).collect();
        let glide = &p.ornaments[0];
        assert_eq!((glide.kind, glide.from_cents, glide.to_cents, glide.end_ms), (OrnamentKind::Meend, 386, 204, 1200));
        assert!(c.windows(2).skip(10).all(|w| (w[1] - w[0]).abs() < 40), "nowhere a jump");
        let part = &c[glide.start_ms as usize / 10..glide.end_ms as usize / 10];
        assert!(part.windows(2).all(|w| w[1] <= w[0]) && part.iter().filter(|&&c| (215..375).contains(&c)).count() > 30);
    }

    #[test]
    fn a_kan_touches_and_an_andolan_swings_about_its_note() {
        let p = sung("(M)G - g% - - -").unwrap();
        assert!(p.contour.cents[0].unwrap() > 540, "it comes in from Ma");
        assert!((p.contour.cents[40].unwrap() - 386).abs() < 3);
        let swing: Vec<i16> = p.contour.cents[150..350].iter().flatten().copied().collect();
        let (low, high) = (*swing.iter().min().unwrap(), *swing.iter().max().unwrap());
        assert!((low - 281).abs() < 4 && (high - 351).abs() < 4, "{low} {high}");
        assert_eq!(p.ornaments.len(), 2);
    }

    #[test]
    fn what_is_not_sargam_is_pointed_at() {
        assert_eq!(sung("S R X").err(), Some(4));
        assert_eq!(sung("- S").err(), Some(0));
        assert_eq!(sung("S R?").err(), Some(2 + 1));
        assert!(sung("").is_err() && sung("(S").is_err() && sung("S'''").is_err());
    }
}
