//! What a phrase is made of.

use serde::{Deserialize, Serialize};

use crate::rights::{Act, Kind, Owner, Rights};

/// The version of this shape. A reader refuses what it doesn't know.
pub const VERSION: u32 = 1;
/// How far apart the points of a contour are, in milliseconds.
pub const EVERY_MS: u32 = 10;
/// The finest place in a taal: 24 to a matra, as in the engine.
const TICKS: u32 = 24;
/// No voice or instrument we follow has its Sa outside these, in hertz.
const SA: std::ops::RangeInclusive<f64> = 40.0..=1000.0;
/// Two octaves below Sa to three above, in cents.
const REACH: std::ops::RangeInclusive<i16> = -2400..=3600;

/// The melody as it was sung: one point every ten milliseconds. The glides are here, before anyone calls them notes.
#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Contour {
    /// Cents from Sa; null where nobody sings.
    #[cfg_attr(feature = "export", schemars(with = "Vec<Option<i32>>"))]
    pub cents: Vec<Option<i16>>,
    /// How loud, in decibels under full scale (0 is the loudest there is).
    #[cfg_attr(feature = "export", schemars(with = "Vec<i32>"))]
    pub db: Vec<i8>,
}

/// The twelve places in an octave. Small letters are komal, except Ma: `m` is the natural one and `M` the sharp one.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[allow(non_camel_case_types, missing_docs)]
pub enum SwaraName {
    S,
    r,
    R,
    g,
    G,
    m,
    M,
    P,
    d,
    D,
    n,
    N,
}

/// One note, held or passed through.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Swara {
    /// Which.
    pub name: SwaraName,
    /// The octave: -1 mandra, 0 madhya, 1 taar.
    pub octave: i8,
    /// When it begins.
    pub start_ms: u32,
    /// When it ends.
    pub end_ms: u32,
    /// How far its middle was from the even-tempered place, in cents. A description, not a mistake: ragas move their notes.
    pub off_cents: i16,
    /// Whether it was held. A note only touched on the way is false.
    pub held: bool,
}

/// The kinds of movement we name.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(rename_all = "snake_case")]
pub enum OrnamentKind {
    /// A glide from one note to another.
    Meend,
    /// A slow swing on one note.
    Andolan,
    /// A touch of a neighbour on the way in.
    Kan,
    /// A quick turn through a few notes.
    Murki,
    /// A heavy, fast shake.
    Gamak,
    /// A fast cluster around one note.
    Khatka,
}

/// A movement the contour shows, given its name.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Ornament {
    /// Which.
    pub kind: OrnamentKind,
    /// When it begins.
    pub start_ms: u32,
    /// When it ends.
    pub end_ms: u32,
    /// The lowest or first place it touches, in cents from Sa.
    pub from_cents: i16,
    /// The highest or last.
    pub to_cents: i16,
    /// Swings a minute, for the ones that swing.
    pub per_minute: Option<u16>,
}

/// How sure we are of a raga.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(rename_all = "snake_case")]
pub enum Doubt {
    /// It could be too many things.
    CantTell,
    /// It is one of these few.
    Narrowing,
    /// It is this one, at the promised rate of being right.
    Sure,
    /// Somebody who knows said so: a teacher, a label, the person who sang it.
    Told,
}

/// One raga it could be.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Raga {
    /// Its id in the raga files.
    pub raga: String,
    /// The model's probability.
    pub p: f64,
}

/// The ragas it could be. "Can't tell yet" is one of the answers.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct RagaSet {
    /// How sure.
    pub doubt: Doubt,
    /// The likeliest first. Empty when it can't be told at all.
    pub members: Vec<Raga>,
    /// How much music this rests on, which is often more than the phrase.
    pub heard_ms: u32,
}

/// One moment whose place in the cycle is known.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Beat {
    /// When.
    pub at_ms: u32,
    /// Where: twenty-fourths of a matra from the sam the phrase's first cycle began with.
    pub tick: u32,
}

/// Where the phrase stands in its taal. With this it can be sung faster or slower and still land.
#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Timing {
    /// The taal's id in the taal files.
    pub taal: String,
    /// At least two, in order. Between two of them time runs evenly.
    pub beats: Vec<Beat>,
}

/// Where it was heard, so it can always be traced back.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Source {
    /// Where.
    pub kind: Kind,
    /// Whose music it is.
    pub owner: Owner,
    /// The Sa it was sung in, in hertz. This never changes, however far the phrase travels.
    pub sa_hz: f64,
    /// The recording, class or clip it comes from, if we keep it.
    pub of: Option<String>,
    /// Where in that recording it begins.
    pub at_ms: u32,
}

/// A phrase.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Phrase {
    /// The version of this shape: 1.
    pub version: u32,
    /// Its name for the machine.
    pub id: String,
    /// The phrase this one was made from.
    pub parent: Option<String>,
    /// When it was made, in milliseconds since 1970.
    pub made_at: u64,
    /// The Sa it is in now, in hertz.
    pub sa_hz: f64,
    /// The melody.
    pub contour: Contour,
    /// The notes in it, in order.
    pub swaras: Vec<Swara>,
    /// The movements in it, in order of their beginning.
    pub ornaments: Vec<Ornament>,
    /// The ragas it could be, if anyone has asked.
    pub raga: Option<RagaSet>,
    /// Where it stands in a taal, if it does.
    pub timing: Option<Timing>,
    /// Where it was heard.
    pub source: Source,
    /// What may be done with it.
    pub rights: Rights,
}

/// Why something isn't a phrase we can use.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Fault {
    /// Written by a newer Svara.
    Version,
    /// No id, or it is its own parent.
    Id,
    /// No such Sa.
    Sa,
    /// Loudness and pitch have different lengths, or a pitch nobody can sing.
    Contour,
    /// Notes out of order, overlapping, empty or past the end.
    Swaras,
    /// A movement that is empty, out of order or past the end.
    Ornaments,
    /// Probabilities that aren't, or "sure" of anything but one.
    Raga,
    /// Beats that go backwards, or fewer than two.
    Timing,
    /// More is allowed than its source can allow.
    Rights,
}

impl Phrase {
    /// How long it is.
    #[must_use]
    pub fn length_ms(&self) -> u32 {
        u32::try_from(self.contour.cents.len()).unwrap_or(u32::MAX).saturating_mul(EVERY_MS)
    }

    /// Whether this may be done with it.
    #[must_use]
    pub const fn may(&self, act: Act) -> bool {
        self.rights.allow(act)
    }

    /// The same phrase in another Sa, as a new one. Only the Sa changes: everything else is measured from it.
    #[must_use]
    pub fn in_sa(&self, sa_hz: f64, id: String, made_at: u64) -> Self {
        Self { id, made_at, sa_hz, parent: Some(self.id.clone()), ..self.clone() }
    }

    /// Allows no more than this from now on. There is no way back.
    pub fn narrow(&mut self, to: Rights) {
        self.rights = self.rights.and(to);
    }

    /// Whether it holds together. Everything that comes from outside goes through here first.
    ///
    /// # Errors
    /// The first [`Fault`] found.
    pub fn check(&self) -> Result<(), Fault> {
        let end = self.length_ms();
        let sure = |ok: bool, fault: Fault| if ok { Ok(()) } else { Err(fault) };
        sure(self.version == VERSION, Fault::Version)?;
        sure(!self.id.is_empty() && self.parent.as_ref() != Some(&self.id), Fault::Id)?;
        sure(SA.contains(&self.sa_hz) && SA.contains(&self.source.sa_hz), Fault::Sa)?;
        let c = &self.contour;
        sure(!c.cents.is_empty() && c.cents.len() == c.db.len(), Fault::Contour)?;
        sure(c.cents.iter().flatten().all(|v| REACH.contains(v)) && c.db.iter().all(|&v| v <= 0), Fault::Contour)?;
        let mut last = 0;
        for one in &self.swaras {
            sure(one.start_ms >= last && one.end_ms > one.start_ms && one.end_ms <= end, Fault::Swaras)?;
            sure((-2..=2).contains(&one.octave), Fault::Swaras)?;
            last = one.end_ms;
        }
        last = 0;
        for one in &self.ornaments {
            sure(one.start_ms >= last && one.end_ms > one.start_ms && one.end_ms <= end, Fault::Ornaments)?;
            last = one.start_ms;
        }
        if let Some(set) = &self.raga {
            let p = set.members.iter().map(|m| m.p);
            sure(p.clone().all(|p| (0.0..=1.0).contains(&p)) && p.sum::<f64>() <= 1.0 + 1e-6, Fault::Raga)?;
            sure(!matches!(set.doubt, Doubt::Sure | Doubt::Told) || set.members.len() == 1, Fault::Raga)?;
        }
        if let Some(timing) = &self.timing {
            sure(timing.beats.len() >= 2 && !timing.taal.is_empty(), Fault::Timing)?;
            sure(timing.beats.windows(2).all(|w| w[1].at_ms > w[0].at_ms && w[1].tick > w[0].tick), Fault::Timing)?;
        }
        sure(self.rights.within(Rights::most(self.source.kind, self.source.owner)), Fault::Rights)
    }
}

impl Timing {
    /// Where in the cycle a moment falls, in matras from the first sam. Past the ends it goes on at the nearest speed.
    #[must_use]
    pub fn matra(&self, at_ms: f64) -> f64 {
        let after = self.beats.iter().position(|b| f64::from(b.at_ms) >= at_ms).unwrap_or(self.beats.len() - 1);
        let (a, b) = (self.beats[after.max(1) - 1], self.beats[after.max(1)]);
        let part = (at_ms - f64::from(a.at_ms)) / f64::from(b.at_ms - a.at_ms);
        (f64::from(a.tick) + part * f64::from(b.tick - a.tick)) / f64::from(TICKS)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{sing, Page};

    fn yaman() -> Phrase {
        let page = Page { sargam: "N. R G - ~R - S -", taal: Some(("teentaal", 8)), matra_ms: 640, sa_hz: 146.83 };
        sing(&page, "one".into(), 1_798_243_200_000).unwrap()
    }

    #[test]
    fn a_trip_through_json_changes_nothing() {
        let p = yaman();
        let back: Phrase = serde_json::from_str(&serde_json::to_string(&p).unwrap()).unwrap();
        assert_eq!(back, p);
        assert!(serde_json::from_str::<Phrase>(&serde_json::to_string(&p).unwrap().replace("\"of\"", "\"off\"")).is_err());
    }

    #[test]
    fn in_your_sa_only_the_sa_is_new() {
        let p = yaman();
        let mine = p.in_sa(220.0, "two".into(), p.made_at + 1);
        mine.check().unwrap();
        assert_eq!((mine.sa_hz, mine.source.sa_hz, mine.parent.as_deref()), (220.0, 146.83, Some("one")));
        assert_eq!(
            (&mine.contour, &mine.swaras, &mine.ornaments, &mine.timing),
            (&p.contour, &p.swaras, &p.ornaments, &p.timing)
        );
    }

    #[test]
    fn rights_only_get_narrower_and_a_phrase_that_claims_more_is_refused() {
        let mut p = yaman();
        p.narrow(Rights { share: false, ..Rights::ALL });
        p.narrow(Rights::ALL);
        assert!(!p.may(Act::Share) && p.may(Act::Save));
        assert!(!p.in_sa(200.0, "two".into(), 0).may(Act::Share));
        p.source.kind = Kind::Tab;
        assert_eq!(p.check(), Err(Fault::Rights));
        p.narrow(Rights::NONE);
        p.check().unwrap();
    }

    #[test]
    fn what_does_not_hold_together_is_refused() {
        let broken = |change: fn(&mut Phrase), fault: Fault| {
            let mut p = yaman();
            p.check().unwrap();
            change(&mut p);
            assert_eq!(p.check(), Err(fault));
        };
        broken(|p| p.version = 2, Fault::Version);
        broken(|p| p.parent = Some(p.id.clone()), Fault::Id);
        broken(|p| p.sa_hz = f64::NAN, Fault::Sa);
        broken(|p| p.contour.db.truncate(3), Fault::Contour);
        broken(|p| p.contour.cents[5] = Some(9000), Fault::Contour);
        broken(|p| p.swaras.swap(0, 1), Fault::Swaras);
        broken(|p| p.ornaments[0].end_ms = 90_000, Fault::Ornaments);
        broken(|p| p.timing.as_mut().unwrap().beats.truncate(1), Fault::Timing);
        let two = vec![Raga { raga: "yaman".into(), p: 0.6 }, Raga { raga: "bhupali".into(), p: 0.2 }];
        let mut p = yaman();
        p.raga = Some(RagaSet { doubt: Doubt::Narrowing, members: two, heard_ms: 5000 });
        p.check().unwrap();
        p.raga.as_mut().unwrap().doubt = Doubt::Sure;
        assert_eq!(p.check(), Err(Fault::Raga));
    }

    #[test]
    fn the_place_in_the_taal_can_be_asked_at_any_moment() {
        let t = Timing {
            taal: "teentaal".into(),
            beats: vec![Beat { at_ms: 100, tick: 0 }, Beat { at_ms: 700, tick: 24 }, Beat { at_ms: 1200, tick: 48 }],
        };
        for (at, matra) in [(100.0, 0.0), (400.0, 0.5), (700.0, 1.0), (950.0, 1.5), (1700.0, 3.0), (-500.0, -1.0)] {
            assert!((t.matra(at) - matra).abs() < 1e-9, "{at}");
        }
    }
}
