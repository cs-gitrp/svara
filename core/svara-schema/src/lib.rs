//! The phrase: the one object every part of Svara passes around.
//!
//! You hear it at a concert, find it in your guru's class or hum it. You practise it, the tabla plays under it, the coach
//! brings it back tomorrow, and Claude can be asked about it. It is the same thing all the way (PRD CN1).
//!
//! Three rules hold it together:
//!
//! 1. **Everything is measured from Sa.** The contour is in cents from the Sa, never in hertz, so a phrase arrives in your Sa
//!    by changing one number and nothing else.
//! 2. **A phrase is never edited.** Slower, higher and "again" belong to whoever plays it. A changed phrase is a new one that
//!    remembers which it came from.
//! 3. **What may be done with it comes from where it was heard**, and only ever gets narrower on the way ([`Rights`]).
//!
//! Times are whole milliseconds from the start of the phrase, pitches whole cents, so that a trip through JSON, TypeScript and
//! Python gives back exactly what went in. This crate is where the types are written; the others are generated from it.

mod phrase;
mod rights;
mod sargam;

pub use phrase::{
    Beat, Contour, Doubt, Fault, Ornament, OrnamentKind, Phrase, Raga, RagaSet, Source, Swara, SwaraName, Timing, EVERY_MS,
    VERSION,
};
pub use rights::{Act, Kind, Owner, Rights};
pub use sargam::{sing, Page};
