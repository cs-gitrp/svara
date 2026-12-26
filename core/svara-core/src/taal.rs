//! Taals, read from the notation musicians use.
//!
//! A taal is written the way a teacher writes it, one vibhag after another, each with its sign:
//!
//! ```text
//! X Dha Dhin Dhin Dha | 2 Dha Dhin Dhin Dha | 0 Dha Tin Tin Ta | 3 Ta Dhin Dhin Dha
//! ```
//!
//! One word is one matra. `DhaGe` is two strokes in one matra, `TiRaKiTa` four, `-` a matra or a part of one that rings on.

/// The finest place a stroke can stand on: 1/24 of a matra (halves, thirds, quarters, sixths and eighths).
pub const TICKS: u32 = 24;
/// The longest cycle, in matras.
pub const MATRAS: usize = 32;
/// The most strokes in one cycle.
pub const STROKES: usize = 192;

/// What the right hand does on the dayan, the small high drum.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
#[repr(u8)]
pub enum Right {
    /// Nothing.
    #[default]
    None = 0,
    /// Na or Ta: the rim, with the third finger resting. Bright, and it rings.
    Na = 1,
    /// Tin: softer, further in, ringing.
    Tin = 2,
    /// Tu or Tun: the open centre, the deep note of the small drum.
    Tun = 3,
    /// Ti or Te: the flat fingers on the black centre. Dry.
    Te = 4,
    /// Ra or the last Ta of TiRaKiTa: the first finger on the centre. Dry and lighter.
    Re = 5,
}

/// What the left hand does on the bayan, the large low drum.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
#[repr(u8)]
pub enum Left {
    /// Nothing.
    #[default]
    None = 0,
    /// Ge or Ghe: open, with the heel of the hand bending the note.
    Ge = 1,
    /// Ka, Ke, Ki or Kat: the flat hand. A slap.
    Ka = 2,
}

/// One syllable of the drum's language.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
pub struct Bol {
    /// The right hand.
    pub right: Right,
    /// The left hand.
    pub left: Left,
    /// Which spelling was written, as an index into [`SPELLINGS`].
    pub word: u8,
}

/// Every spelling the notation knows.
pub const SPELLINGS: [(&str, Right, Left); 20] = [
    ("Dha", Right::Na, Left::Ge),
    ("Dhin", Right::Tin, Left::Ge),
    ("Dhi", Right::Tin, Left::Ge),
    ("Na", Right::Na, Left::None),
    ("Ta", Right::Na, Left::None),
    ("Tin", Right::Tin, Left::None),
    ("Tu", Right::Tun, Left::None),
    ("Tun", Right::Tun, Left::None),
    ("Ti", Right::Te, Left::None),
    ("Te", Right::Te, Left::None),
    ("Ra", Right::Re, Left::None),
    ("Re", Right::Re, Left::None),
    ("Ge", Right::None, Left::Ge),
    ("Ghe", Right::None, Left::Ge),
    ("Gi", Right::None, Left::Ge),
    ("Ga", Right::None, Left::Ge),
    ("Ka", Right::None, Left::Ka),
    ("Ke", Right::None, Left::Ka),
    ("Ki", Right::None, Left::Ka),
    ("Kat", Right::None, Left::Ka),
];
/// `Di` as in GaDi GiNa: an open centre stroke. It stands apart from the table because `Dhi` starts the same way.
const DI: (Right, Left) = (Right::Tun, Left::None);
/// The word number of `Di`.
pub const DI_WORD: u8 = SPELLINGS.len() as u8;

/// A stroke and where it stands.
#[derive(Clone, Copy, Debug, PartialEq, Default)]
pub struct Stroke {
    /// Ticks from the start of the cycle or phrase.
    pub tick: u32,
    /// What is struck.
    pub bol: Bol,
    /// How hard, 0 to 1.
    pub force: f32,
}

/// The sign over a vibhag.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
#[repr(u8)]
pub enum Sign {
    /// The one everybody lands on.
    Sam = 0,
    /// A clap.
    #[default]
    Taali = 1,
    /// The empty wave of the hand.
    Khali = 2,
    /// Sam and khali at once, as in rupak.
    KhaliSam = 3,
}

/// A cycle: its matras, its vibhags and the strokes that keep it.
#[derive(Clone, Debug)]
pub struct Taal {
    /// Matras in the cycle.
    pub matras: u32,
    /// For each matra: the sign that stands over it, if a vibhag begins there.
    pub signs: [Option<Sign>; MATRAS],
    /// The theka.
    pub strokes: [Stroke; STROKES],
    /// How many strokes there are.
    pub count: usize,
}

/// What is wrong with a written taal.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u32)]
pub enum Unreadable {
    /// A syllable that isn't a bol.
    Bol = 1,
    /// More than [`MATRAS`] matras or [`STROKES`] strokes.
    TooLong = 2,
    /// Nothing written.
    Empty = 3,
    /// The number of syllables doesn't fit a matra evenly.
    Uneven = 4,
}

/// Reads one matra: its syllables, spread evenly over [`TICKS`].
fn matra(word: &str, start: u32, out: &mut [Stroke], count: &mut usize) -> Result<(), Unreadable> {
    let parts = word.bytes().filter(|b| b.is_ascii_uppercase() || *b == b'-').count() as u32;
    if parts == 0 {
        return Err(Unreadable::Bol);
    }
    if !TICKS.is_multiple_of(parts) {
        return Err(Unreadable::Uneven);
    }
    let mut rest = word;
    let mut before: Option<Bol> = None;
    for part in 0..parts {
        let end = rest[1..].find(|c: char| c.is_ascii_uppercase() || c == '-').map_or(rest.len(), |i| i + 1);
        let (syllable, after) = rest.split_at(end);
        rest = after;
        if syllable == "-" {
            continue;
        }
        let mut bol = if syllable == "Di" {
            Bol { right: DI.0, left: DI.1, word: DI_WORD }
        } else {
            let word = SPELLINGS.iter().position(|s| s.0 == syllable).ok_or(Unreadable::Bol)?;
            Bol { right: SPELLINGS[word].1, left: SPELLINGS[word].2, word: word as u8 }
        };
        // the Ta of TiRaKiTa, KaTa and TiTa is a dry one
        if syllable == "Ta" && before.is_some_and(|b| b.left == Left::Ka || b.right == Right::Te) {
            bol.right = Right::Re;
        }
        let slot = out.get_mut(*count).ok_or(Unreadable::TooLong)?;
        *slot = Stroke { tick: start + part * TICKS / parts, bol, force: if part == 0 { 0.72 } else { 0.55 } };
        *count += 1;
        before = Some(bol);
    }
    Ok(())
}

/// Reads a run of bols that isn't a whole cycle, such as `TiTa KaTa GaDi GiNa Dha`. Returns its length in matras.
pub fn phrase(text: &str, out: &mut [Stroke], count: &mut usize) -> Result<u32, Unreadable> {
    *count = 0;
    let mut matras = 0;
    for word in text.split_ascii_whitespace() {
        matra(word, matras * TICKS, out, count)?;
        matras += 1;
    }
    if matras == 0 {
        Err(Unreadable::Empty)
    } else {
        Ok(matras)
    }
}

impl Taal {
    /// A taal with nothing in it.
    pub const EMPTY: Self = Self {
        matras: 0,
        signs: [None; MATRAS],
        strokes: [Stroke { tick: 0, bol: Bol { right: Right::None, left: Left::None, word: 0 }, force: 0.0 }; STROKES],
        count: 0,
    };

    /// Reads a taal in the notation above.
    pub fn read(text: &str) -> Result<Self, Unreadable> {
        let mut taal = Self::EMPTY;
        for (n, vibhag) in text.split('|').enumerate() {
            let mut words = vibhag.split_ascii_whitespace();
            let sign = match words.next().ok_or(Unreadable::Empty)? {
                "X" => Sign::Sam,
                "0" if n == 0 => Sign::KhaliSam,
                "0" => Sign::Khali,
                _ => Sign::Taali,
            };
            let (first, start) = (taal.count, taal.matras as usize);
            for word in words {
                if taal.matras as usize == MATRAS {
                    return Err(Unreadable::TooLong);
                }
                matra(word, taal.matras * TICKS, &mut taal.strokes, &mut taal.count)?;
                taal.matras += 1;
            }
            if taal.matras as usize == start {
                return Err(Unreadable::Empty);
            }
            taal.signs[start] = Some(sign);
            // sam is the heaviest, a clapped vibhag leans, khali is light
            let lean = match sign {
                Sign::Sam | Sign::KhaliSam => 1.0,
                Sign::Taali => 0.85,
                Sign::Khali => 0.68,
            };
            if let Some(s) = taal.strokes[first..taal.count].first_mut() {
                s.force = lean;
            }
        }
        if taal.matras == 0 {
            Err(Unreadable::Empty)
        } else {
            Ok(taal)
        }
    }

    /// The strokes of the theka.
    pub fn theka(&self) -> &[Stroke] {
        &self.strokes[..self.count]
    }

    /// The length of the cycle in ticks.
    pub fn ticks(&self) -> u32 {
        self.matras * TICKS
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const TEENTAAL: &str = "X Dha Dhin Dhin Dha | 2 Dha Dhin Dhin Dha | 0 Dha Tin Tin Ta | 3 Ta Dhin Dhin Dha";
    const EKTAAL: &str = "X Dhin Dhin | 0 DhaGe TiRaKiTa | 2 Tu Na | 0 Kat Ta | 3 DhaGe TiRaKiTa | 4 Dhin Na";

    #[test]
    fn teentaal_is_read_as_written() {
        let t = Taal::read(TEENTAAL).unwrap();
        assert_eq!((t.matras, t.count), (16, 16));
        let signs: Vec<_> = t.signs.iter().enumerate().filter_map(|(i, s)| s.map(|s| (i, s))).collect();
        assert_eq!(signs, [(0, Sign::Sam), (4, Sign::Taali), (8, Sign::Khali), (12, Sign::Taali)]);
        // the bayan falls silent from Tin on and comes back before the cycle does
        let low: Vec<_> = t.theka().iter().map(|s| s.bol.left == Left::Ge).collect();
        assert_eq!(low.iter().filter(|x| !**x).count(), 4);
        assert!(!low[9] && !low[12] && low[13]);
        assert!(t.theka()[0].force > t.theka()[4].force && t.theka()[4].force > t.theka()[8].force);
    }

    #[test]
    fn matras_split_evenly_and_the_last_ta_of_tirakita_is_dry() {
        let t = Taal::read(EKTAAL).unwrap();
        assert_eq!(t.matras, 12);
        let four: Vec<_> = t.theka().iter().filter(|s| s.tick / TICKS == 3).map(|s| (s.tick % TICKS, s.bol.right)).collect();
        assert_eq!(four, [(0, Right::Te), (6, Right::Re), (12, Right::None), (18, Right::Re)]);
        // but the Ta after Kat is its own matra, and rings
        assert_eq!(t.theka().iter().find(|s| s.tick == 7 * TICKS).unwrap().bol.right, Right::Na);
    }

    #[test]
    fn rupak_begins_empty_handed() {
        let t = Taal::read("0 Tin Tin Na | 2 Dhi Na | 3 Dhi Na").unwrap();
        assert_eq!((t.matras, t.signs[0]), (7, Some(Sign::KhaliSam)));
    }

    #[test]
    fn mistakes_are_named() {
        assert_eq!(Taal::read("X Dha Boom").unwrap_err(), Unreadable::Bol);
        assert_eq!(Taal::read("").unwrap_err(), Unreadable::Empty);
        assert_eq!(Taal::read("X DhaDhaDhaDhaDha").unwrap_err(), Unreadable::Uneven);
        assert_eq!(Taal::read(&format!("X {}", "Dha ".repeat(40))).unwrap_err(), Unreadable::TooLong);
    }

    #[test]
    fn a_phrase_has_a_length() {
        let mut out = [Stroke::default(); 32];
        let mut n = 0;
        assert_eq!(phrase("TiTa KaTa GaDi GiNa Dha", &mut out, &mut n), Ok(5));
        assert_eq!((n, out[8].tick, out[5].bol.right), (9, 4 * TICKS, Right::Tun));
    }
}
