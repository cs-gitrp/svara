//! Who may do what with a phrase, decided by where it was heard and by whose it is. In code, not only in words.

use serde::{Deserialize, Serialize};

/// Where a phrase was heard.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    /// The microphone: you, or the concert you are sitting in.
    Mic,
    /// A browser tab that is playing.
    Tab,
    /// A recording you gave us.
    Upload,
    /// A class with your guru.
    Lesson,
    /// One of Svara's own clips.
    Clip,
    /// Made by Svara, note by note.
    Generated,
}

/// Whose music it is.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(rename_all = "snake_case")]
pub enum Owner {
    /// The person using Svara.
    Me,
    /// Anyone else: a guru, a singer on stage, the makers of a song.
    Other,
    /// Us.
    Svara,
}

/// Something that takes a phrase out of the moment it was heard in.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Act {
    /// Keep it on this device or in your account.
    Save,
    /// Write it out as notes, for your own use.
    Export,
    /// Let someone else have it.
    Share,
    /// Show its notes to an assistant you are talking to. Never its sound: a phrase holds none.
    Send,
}

/// What may be done with a phrase. Practising is always allowed.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[cfg_attr(feature = "export", derive(schemars::JsonSchema))]
#[serde(deny_unknown_fields)]
pub struct Rights {
    /// Keep it.
    pub save: bool,
    /// Write it out as notes, for your own use.
    pub export: bool,
    /// Let someone else have it.
    pub share: bool,
    /// Show its notes to an assistant.
    pub send: bool,
}

impl Rights {
    /// Everything.
    pub const ALL: Self = Self { save: true, export: true, share: true, send: true };
    /// Only practise it, now.
    pub const NONE: Self = Self { save: false, export: false, share: false, send: false };

    /// The most that can ever be allowed for something heard here and made by them.
    ///
    /// Nothing from a tab leaves the moment, whoever made it: we can't know what was playing. What someone else made can be
    /// kept, written down and asked about, for your own practice, and never passed on.
    #[must_use]
    pub const fn most(kind: Kind, owner: Owner) -> Self {
        match (kind, owner) {
            (Kind::Tab, _) => Self::NONE,
            (_, Owner::Other) => Self { share: false, ..Self::ALL },
            _ => Self::ALL,
        }
    }

    /// Only what both allow.
    #[must_use]
    pub const fn and(self, other: Self) -> Self {
        Self {
            save: self.save && other.save,
            export: self.export && other.export,
            share: self.share && other.share,
            send: self.send && other.send,
        }
    }

    /// Whether nothing here is allowed that the other forbids.
    #[must_use]
    pub fn within(self, other: Self) -> bool {
        self.and(other) == self
    }

    /// Whether this may be done.
    #[must_use]
    pub const fn allow(self, act: Act) -> bool {
        match act {
            Act::Save => self.save,
            Act::Export => self.export,
            Act::Share => self.share,
            Act::Send => self.send,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const KINDS: [Kind; 6] = [Kind::Mic, Kind::Tab, Kind::Upload, Kind::Lesson, Kind::Clip, Kind::Generated];
    const OWNERS: [Owner; 3] = [Owner::Me, Owner::Other, Owner::Svara];
    const ACTS: [Act; 4] = [Act::Save, Act::Export, Act::Share, Act::Send];

    #[test]
    fn nothing_from_a_tab_is_kept_written_shared_or_sent() {
        for owner in OWNERS {
            assert!(ACTS.iter().all(|&act| !Rights::most(Kind::Tab, owner).allow(act)));
        }
    }

    #[test]
    fn what_someone_else_made_is_never_passed_on() {
        assert!(KINDS.iter().all(|&kind| !Rights::most(kind, Owner::Other).share));
    }

    #[test]
    fn joining_two_never_allows_more_than_either() {
        for a in 0..16_u8 {
            for b in 0..16_u8 {
                let [a, b] = [a, b].map(|n| Rights { save: n & 1 > 0, export: n & 2 > 0, share: n & 4 > 0, send: n & 8 > 0 });
                assert!(a.and(b).within(a) && a.and(b).within(b));
                assert_eq!(a.and(b), b.and(a));
            }
        }
    }
}
