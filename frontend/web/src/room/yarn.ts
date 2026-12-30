/**
 * A voice as a line of wool: what was sung, moment by moment, and the notes that were held. It is the same line wherever it is:
 * running out of the horn while you sing, laid out for you to look at, or hanging by the gramophone when you come back.
 */

import type { Phrase, SwaraName } from "../phrase/phrase";
import { MOST } from "../phrase/phrase";

/** Cents are counted from here until we know the Sa. */
const FROM = 220;
export const cents = (hz: number): number => 1200 * Math.log2(hz / FROM);
export const hertz = (c: number): number => FROM * 2 ** (c / 1200);

/** One moment, in seconds and cents; `c` is null where nobody sang. `loud` is 0 to 1. */
export type Moment = { t: number; c: number | null; loud: number };
export type HeldNote = { from: number; to: number; c: number; over: boolean };

const NAMES: readonly SwaraName[] = ["S", "r", "R", "g", "G", "m", "M", "P", "d", "D", "n", "N"];
/** Where each of the twelve lies in just intonation, in cents. */
export const PLACES = [0, 112, 204, 316, 386, 498, 590, 702, 814, 884, 996, 1088] as const;
export type Said = { name: SwaraName; octave: number; off: number };

export function say(c: number, sa: number): Said {
  const up = c - sa;
  let octave = Math.floor(up / 1200);
  const inside = up - octave * 1200;
  let best = 0;
  PLACES.forEach((p, i) => {
    if (Math.abs(inside - p) < Math.abs(inside - PLACES[best])) best = i;
  });
  if (1200 - inside < Math.abs(inside - PLACES[best])) {
    best = 0;
    octave += 1;
  }
  return { name: NAMES[best], octave, off: up - octave * 1200 - PLACES[best] };
}

/** How each note is written for a reader, and how it is said aloud. */
export const WRITTEN: Record<SwaraName, { short: string; long: string }> = {
  S: { short: "Sa", long: "Sa" }, r: { short: "Re", long: "flat Re" }, R: { short: "Re", long: "Re" }, g: { short: "Ga", long: "flat Ga" },
  G: { short: "Ga", long: "Ga" }, m: { short: "Ma", long: "Ma" }, M: { short: "Ma", long: "sharp Ma" }, P: { short: "Pa", long: "Pa" },
  d: { short: "Dha", long: "flat Dha" }, D: { short: "Dha", long: "Dha" }, n: { short: "Ni", long: "flat Ni" }, N: { short: "Ni", long: "Ni" },
};
export const isFlat = (n: SwaraName): boolean => "rgdn".includes(n);

export class Yarn {
  readonly moments: Moment[] = [];
  readonly held: HeldNote[] = [];
  /** The Sa, in cents from {@link FROM}: a guess until somebody says so. */
  sa = 0;

  static of(phrase: Phrase): Yarn {
    const y = new Yarn();
    const sa = cents(phrase.sa_hz);
    phrase.contour.cents.forEach((c, i) => y.moments.push({ t: i / 100, c: c === null ? null : c + sa, loud: loudness(phrase.contour.db[i]) }));
    for (const s of phrase.swaras) {
      if (!s.held) continue;
      const c = PLACES[NAMES.indexOf(s.name)] + s.octave * 1200 + s.off_cents;
      y.held.push({ from: s.start_ms / 1000, to: s.end_ms / 1000, c: c + sa, over: true });
    }
    y.sa = sa;
    return y;
  }

  /** What is sung at this second of it. */
  at(t: number): Moment | null {
    // the moments are ten milliseconds apart, but for the pauses of an engine that slept
    let [low, high] = [0, this.moments.length - 1];
    while (low < high) {
      const mid = (low + high + 1) >> 1;
      if (this.moments[mid].t <= t) low = mid;
      else high = mid - 1;
    }
    const m = this.moments[low];
    return m && Math.abs(m.t - t) < 0.03 ? m : null;
  }

  get empty(): boolean {
    return !this.moments.some((m) => m.c !== null);
  }
  get from(): number {
    return this.moments.find((m) => m.c !== null)?.t ?? 0;
  }
  get to(): number {
    return this.moments.findLast((m) => m.c !== null)?.t ?? 0;
  }
  /** Seconds of singing in it. */
  get sung(): number {
    return this.moments.reduce((n, m) => n + (m.c === null ? 0 : 0.01), 0);
  }

  /** Between which heights the voice has been since a moment. A croak or a squeak of a few hundredths of a second doesn't count. */
  reach(since = Number.NEGATIVE_INFINITY): [number, number] | null {
    const all = this.moments.filter((m) => m.c !== null && m.t >= since).map((m) => m.c as number).sort((a, b) => a - b);
    if (!all.length) return null;
    const held = this.held.filter((h) => h.to > since).map((h) => h.c);
    const few = Math.floor(all.length * 0.03);
    return [Math.min(all[few], ...held), Math.max(all[all.length - 1 - few], ...held)];
  }

  /**
   * A first guess at the Sa: the note you stayed on longest, and the one you came to rest on, count most. It is only a guess, and
   * the screen says so.
   */
  guess(): number {
    let best = this.held[0]?.c ?? this.reach()?.[0] ?? 0;
    let most = 0;
    this.held.forEach((h) => {
      let worth = 0;
      this.held.forEach((o, i) => {
        const apart = Math.abs((((o.c - h.c) % 1200) + 1800) % 1200 - 600);
        if (apart < 50) worth += (o.to - o.from) * (i === this.held.length - 1 ? 1.7 : 1);
      });
      if (worth > most) [most, best] = [worth, h.c];
    });
    this.sa = best;
    return best;
  }

  /** What was sung, as the phrase that every part of Svara understands. */
  phrase(id: string): Phrase {
    const [from, to] = [this.from, this.to];
    const inside = this.moments.filter((m) => m.t >= from - 1e-6 && m.t <= to + 1e-6);
    const ms = (t: number) => Math.max(0, Math.round((t - from) * 1000));
    const long = inside.length * 10;
    const sa_hz = Math.round(hertz(this.sa) * 100) / 100;
    return {
      version: 1,
      id,
      parent: null,
      made_at: Date.now(),
      sa_hz,
      contour: {
        cents: inside.map((m) => (m.c === null ? null : Math.round(m.c - this.sa))),
        db: inside.map((m) => Math.round(m.c === null ? -90 : -40 + 34 * m.loud)),
      },
      swaras: this.held.map((h) => {
        const { name, octave, off } = say(h.c, this.sa);
        return { name, octave, off_cents: Math.round(off), start_ms: Math.min(ms(h.from), long), end_ms: Math.min(ms(h.to), long), held: true };
      }),
      ornaments: [],
      timing: null,
      raga: null,
      source: { kind: "mic", owner: "me", sa_hz, of: null, at_ms: 0 },
      rights: { ...MOST.mic_me },
    };
  }
}

/** Decibels under full scale to 0 to 1, between a whisper and a full voice. */
export const loudness = (db: number): number => Math.min(1, Math.max(0, (db + 46) / 34));
