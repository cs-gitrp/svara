// Written by core/schema.sh from core/svara-schema. Change it there.

/** A phrase. */
export type Phrase = {
  /** The melody. */
  contour: Contour;
  /** Its name for the machine. */
  id: string;
  /** When it was made, in milliseconds since 1970. */
  made_at: number;
  /** The movements in it, in order of their beginning. */
  ornaments: Ornament[];
  /** The phrase this one was made from. */
  parent: string | null;
  /** The ragas it could be, if anyone has asked. */
  raga: RagaSet | null;
  /** What may be done with it. */
  rights: Rights;
  /** The Sa it is in now, in hertz. */
  sa_hz: number;
  /** Where it was heard. */
  source: Source;
  /** The notes in it, in order. */
  swaras: Swara[];
  /** Where it stands in a taal, if it does. */
  timing: Timing | null;
  /** The version of this shape: 1. */
  version: number;
};

/** One moment whose place in the cycle is known. */
export type Beat = {
  /** When. */
  at_ms: number;
  /** Where: twenty-fourths of a matra from the sam the phrase's first cycle began with. */
  tick: number;
};

/** The melody as it was sung: one point every ten milliseconds. The glides are here, before anyone calls them notes. */
export type Contour = {
  /** Cents from Sa; null where nobody sings. */
  cents: (number | null)[];
  /** How loud, in decibels under full scale (0 is the loudest there is). */
  db: number[];
};

/** How sure we are of a raga. */
export type Doubt = "cant_tell" | "narrowing" | "sure" | "told";

/** Where a phrase was heard. */
export type Kind = "mic" | "tab" | "upload" | "lesson" | "clip" | "generated";

/** A movement the contour shows, given its name. */
export type Ornament = {
  /** When it ends. */
  end_ms: number;
  /** The lowest or first place it touches, in cents from Sa. */
  from_cents: number;
  /** Which. */
  kind: OrnamentKind;
  /** Swings a minute, for the ones that swing. */
  per_minute: number | null;
  /** When it begins. */
  start_ms: number;
  /** The highest or last. */
  to_cents: number;
};

/** The kinds of movement we name. */
export type OrnamentKind = "meend" | "andolan" | "kan" | "murki" | "gamak" | "khatka";

/** Whose music it is. */
export type Owner = "me" | "other" | "svara";

/** One raga it could be. */
export type Raga = {
  /** The model's probability. */
  p: number;
  /** Its id in the raga files. */
  raga: string;
};

/** The ragas it could be. "Can't tell yet" is one of the answers. */
export type RagaSet = {
  /** How sure. */
  doubt: Doubt;
  /** How much music this rests on, which is often more than the phrase. */
  heard_ms: number;
  /** The likeliest first. Empty when it can't be told at all. */
  members: Raga[];
};

/** What may be done with a phrase. Practising is always allowed. */
export type Rights = {
  /** Write it out as notes, for your own use. */
  export: boolean;
  /** Keep it. */
  save: boolean;
  /** Show its notes to an assistant. */
  send: boolean;
  /** Let someone else have it. */
  share: boolean;
};

/** Where it was heard, so it can always be traced back. */
export type Source = {
  /** Where in that recording it begins. */
  at_ms: number;
  /** Where. */
  kind: Kind;
  /** The recording, class or clip it comes from, if we keep it. */
  of: string | null;
  /** Whose music it is. */
  owner: Owner;
  /** The Sa it was sung in, in hertz. This never changes, however far the phrase travels. */
  sa_hz: number;
};

/** One note, held or passed through. */
export type Swara = {
  /** When it ends. */
  end_ms: number;
  /** Whether it was held. A note only touched on the way is false. */
  held: boolean;
  /** Which. */
  name: SwaraName;
  /** The octave: -1 mandra, 0 madhya, 1 taar. */
  octave: number;
  /** How far its middle was from the even-tempered place, in cents. A description, not a mistake: ragas move their notes. */
  off_cents: number;
  /** When it begins. */
  start_ms: number;
};

/** The twelve places in an octave. Small letters are komal, except Ma: `m` is the natural one and `M` the sharp one. */
export type SwaraName = "S" | "r" | "R" | "g" | "G" | "m" | "M" | "P" | "d" | "D" | "n" | "N";

/** Where the phrase stands in its taal. With this it can be sung faster or slower and still land. */
export type Timing = {
  /** At least two, in order. Between two of them time runs evenly. */
  beats: Beat[];
  /** The taal's id in the taal files. */
  taal: string;
};

/** The most that can ever be allowed, by where a phrase was heard and whose it is. */
export const MOST = {
  mic_me: { save: true, export: true, share: true, send: true },
  mic_other: { save: true, export: true, share: false, send: true },
  mic_svara: { save: true, export: true, share: true, send: true },
  tab_me: { save: false, export: false, share: false, send: false },
  tab_other: { save: false, export: false, share: false, send: false },
  tab_svara: { save: false, export: false, share: false, send: false },
  upload_me: { save: true, export: true, share: true, send: true },
  upload_other: { save: true, export: true, share: false, send: true },
  upload_svara: { save: true, export: true, share: true, send: true },
  lesson_me: { save: true, export: true, share: true, send: true },
  lesson_other: { save: true, export: true, share: false, send: true },
  lesson_svara: { save: true, export: true, share: true, send: true },
  clip_me: { save: true, export: true, share: true, send: true },
  clip_other: { save: true, export: true, share: false, send: true },
  clip_svara: { save: true, export: true, share: true, send: true },
  generated_me: { save: true, export: true, share: true, send: true },
  generated_other: { save: true, export: true, share: false, send: true },
  generated_svara: { save: true, export: true, share: true, send: true },
} as const satisfies Record<`${Kind}_${Owner}`, Rights>;
