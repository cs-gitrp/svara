/**
 * Practice with a tanpura. It plays in your Sa; you sing, and it answers with what is true: which note you are on, how far from it, and,
 * when you stop, the one thing worth another try. The engine hears and plays, {@link Tanpura} draws, and this stands in between.
 */

import { type Note, Svara } from "../engine/svara";
import type { Phrase } from "../phrase/phrase";
import { TEENTAAL } from "../taals";
import type { Doing } from "./girl";
import { listen } from "./hum";
import { petalOf, type Room } from "./room";
import { FIRST, keep, mine } from "./sa";
import { SA } from "./strings";
import { nearest, ON, Tanpura } from "./tanpura";
import { cents, loudness, Yarn } from "./yarn";

export type Step =
  /** The tanpura plays and nobody listens. */
  | "rings"
  | "asking" | "refused" | "missing" | "failed"
  /** It wants to know your Sa, and then has it. */
  | "sa" | "found"
  /** It listens: nobody has sung yet, nobody for a while, not even the noise of a room. */
  | "open" | "quiet" | "dead"
  | "singing"
  /** You stopped. This is worth another try, or everything sat. */
  | "try" | "sat"
  /** It plays you the note, and then it is your turn. */
  | "hear" | "yours";

/** One note over all your tries: how often you held it, how often on the same side of it, and by how much, in cents. */
export type Habit = { place: number; tries: number; aside: number; off: number };
export type Told = {
  step: Step;
  sa: number;
  /** The note you are on, in cents from Sa, how far you are from it, and since when it says so; null while you glide or are silent. */
  on: { place: number; off: number; since: number } | null;
  worth: Habit | null;
  held: number;
  kept: boolean;
};

/** What the girl does meanwhile. */
const HERS: Record<Step, Doing> = {
  rings: "rests", asking: "waits", refused: "shrugs", missing: "shrugs", failed: "shrugs", sa: "waits", found: "rests", open: "waits", quiet: "waits", dead: "shrugs",
  singing: "hears", try: "rests", sat: "rests", hear: "rests", yours: "waits",
};

/** Seconds of silence after which you have stopped, and after which a new phrase begins. */
const STOPPED = 2.2;
const BREATH = 1.3;
/** Seconds on one note until it is your Sa. */
const HOLD = 0.8;
/** What it says about a note stands for at least this long: words that flicker can't be read (seconds). */
const STANDS = 0.6;
/** A held note shorter than this says little about how you hold it (seconds). */
const LONG = 0.35;
/** Seconds of your line that are kept to be drawn. */
const DRAWN = 14;
const WAITING = 8;
/** Seconds the note rings that it plays for you. Nothing is heard in that time: it would be hearing itself. */
const RINGS = 2.4;
const SESSIONS = "svara.sessions";

/** How far off a note is, as an ear says it: 0 on it, 1 a little, 2 clearly; under it with a minus. */
export const lean = (off: number): number => (Math.abs(off) < ON ? 0 : Math.sign(off) * (Math.abs(off) < 25 ? 1 : 2));

/** What is worth another try: a note held at least three times, off to the same side in two of three, by more than an ear forgives. */
export function worth(held: readonly { place: number; c: number }[]): Habit | null {
  const by = new Map<number, number[]>();
  for (const { place, c } of held) by.set(place, [...(by.get(place) ?? []), c - place]);
  let most: Habit | null = null;
  for (const [place, all] of by) {
    const last = all.slice(-8);
    if (last.length < 3) continue;
    const off = [...last].sort((a, b) => a - b)[last.length >> 1];
    const aside = last.filter((o) => Math.sign(o) === Math.sign(off) && Math.abs(o) >= ON).length;
    if (Math.abs(off) < ON || aside * 3 < last.length * 2) continue;
    if (!most || Math.abs(off) * aside > Math.abs(most.off) * most.aside) most = { place, tries: last.length, aside, off };
  }
  return most;
}

export class Drone {
  readonly tanpura: Tanpura;
  private svara: Svara | null = null;
  private told: Told;
  /** The Sa that sounds now. It glides to the one that was asked for. */
  private sa: number;
  /** The end of your line, for the eye; and the whole phrase, which can be kept. */
  private line = new Yarn();
  private phrase = new Yarn();
  private readonly held: { place: number; c: number; long: number }[] = [];
  /** How much later than it was sung a moment arrives here, in seconds; and when the last voice was heard, by the page's clock. */
  private behind = 0.1;
  private late = false;
  private voiced = 0;
  private since = 0;
  private loudest = -120;
  /** Nothing is heard until then. */
  private deafTill = 0;
  private readonly began = Date.now();
  private over = false;

  constructor(private readonly room: Room, private readonly tell: (told: Told) => void, private muted: boolean) {
    this.sa = mine() ?? FIRST;
    this.told = { step: "rings", sa: this.sa, on: null, worth: null, held: 0, kept: false };
    this.tanpura = new Tanpura(room.still);
    this.tanpura.tune(this.sa);
    room.wake();
    room.gramophone.goes = 4;
    room.clear(true, "drone");
    room.near = this.tanpura;
    this.tanpura.come();
    this.draw();
    room.before.add(this.frame);
    this.start();
  }

  private say(told: Partial<Told>): void {
    const { step } = this.told;
    this.told = { ...this.told, ...told };
    const { girl } = this.room;
    if (this.told.step !== step) {
      this.room.asks = HERS[this.told.step];
      if (this.told.step === "found") girl.cheer(0.6);
      if (this.told.step === "sat") girl.cheer(1);
      if (this.told.step === "yours") girl.give();
    }
    this.tell(this.told);
  }
  get step(): Step {
    return this.told.step;
  }

  private async start(): Promise<void> {
    try {
      const svara = await Svara.start({ taal: TEENTAAL, dials: { sa: this.sa, tanpura: 0.5, tabla: 0, mute: this.muted ? 1 : 0 }, context: this.room.strings.context ?? undefined });
      if (this.over) return void svara.end();
      this.svara = svara;
    } catch {
      this.say({ step: "failed" });
    }
  }
  private draw(): void {
    this.room.now = () => performance.now() / 1000 - this.behind;
    this.room.put(this.line, 0);
    const { voice } = this.room;
    if (!voice) return;
    voice.axis = (c) => this.tanpura.y(c - cents(this.sa));
    this.fit();
  }

  private fit(): void {
    const { voice, plan } = this.room;
    if (voice) Object.assign(voice, { speeds: plan.loom.run, ends: plan.loom.rest - 34 * plan.unit });
  }

  private hush(): void {
    this.tanpura.sing(null, this.sa);
  }

  // ---- what people do

  /** From a tap or a key: opens the horn. */
  async listen(): Promise<void> {
    if (!this.svara) return;
    this.say({ step: "asking" });
    const mic = await listen(this.svara);
    if (this.step !== "asking") return void this.svara.deafen();
    if (mic !== "open") return this.say({ step: mic });
    this.since = performance.now() / 1000;
    this.loudest = -120;
    this.late = false;
    this.room.brushes = false;
    this.tanpura.parts = mine() !== null;
    this.say({ step: mine() === null ? "sa" : "open" });
  }

  deafen(): void {
    this.svara?.deafen();
    this.room.brushes = true;
    this.hush();
    this.tanpura.point = null;
    this.tanpura.parts = true;
    this.say({ step: "rings", on: null });
  }

  /** "That's not my Sa." */
  again(): void {
    this.since = performance.now() / 1000;
    this.tanpura.balls.length = this.held.length = 0;
    this.tanpura.point = null;
    this.tanpura.parts = false;
    this.say({ step: "sa", held: 0, worth: null });
  }

  /** Tunes it. The strings glide there. */
  tune(sa: number, now = false): void {
    const to = Math.min(520, Math.max(65, sa));
    if (now) this.set(to);
    keep(to);
    this.say({ sa: to });
  }
  private set(sa: number): void {
    this.sa = sa;
    this.svara?.set("sa", sa);
    this.tanpura.tune(sa);
  }
  /** The first string: Pa, or Ma or Ni for ragas that leave Pa out. `ratio` is from Sa. */
  first(ratio: number): void {
    this.svara?.set("firstString", ratio);
    this.tanpura.tune(this.sa, ratio);
  }
  bright(to: number): void {
    this.svara?.set("jawari", to);
  }
  mute(to: boolean): void {
    this.muted = to;
    this.svara?.set("mute", to ? 1 : 0);
  }

  /** It plays you a note, and then it is your turn. */
  show(place: number): void {
    const hz = this.sa * 2 ** (place / 1200);
    this.hush();
    this.tanpura.point = place;
    this.tanpura.ring();
    // the room's strings are made for the middle of the page; a low note is played as low as it is
    this.room.strings.play("pluck", hz / SA, 1);
    this.deafTill = performance.now() / 1000 + RINGS + this.behind;
    this.say({ step: "hear", on: null });
  }

  /** What was sung last, to be kept like any other phrase. */
  last(): Phrase | null {
    if (this.phrase.empty) return null;
    this.phrase.sa = cents(this.sa);
    this.say({ kept: true });
    return this.phrase.phrase(`mine-${Date.now()}`);
  }

  // ---- what it hears

  private readonly frame = (dt: number): void => {
    const { svara, tanpura, told } = this;
    if (!svara) return;
    this.fit();
    const apart = 1200 * Math.log2(told.sa / this.sa);
    if (apart !== 0) this.set(Math.abs(apart) < 0.6 ? told.sa : this.sa * 2 ** ((apart * (1 - Math.exp(-dt * 7))) / 1200));
    for (const n of svara.notes()) this.hear(n);
    const now = performance.now() / 1000;
    const { step } = this.told;
    if (step === "hear" && now > this.deafTill) {
      this.since = now;
      this.say({ step: "yours" });
    }
    if (!svara.listening || step === "hear") return;
    const silent = now - Math.max(this.voiced, this.since);
    if (step === "singing" && silent > STOPPED) this.stopped();
    else if ((step === "open" || step === "quiet") && silent > WAITING) this.say({ step: this.loudest < -85 ? "dead" : "quiet" });
    else if (step === "found" && silent > 3.5) this.say({ step: "open" });
    if (silent > 0.6 && told.on) this.say({ on: null });
    if (tanpura.place !== null) this.room.gramophone.hold(petalOf(tanpura.place), 0.55, dt);
  };

  private hear({ what, time, with: w }: Note): void {
    const { tanpura } = this;
    const { sa } = this;
    if (what === "plucked") tanpura.pluck(w[0], w[1]);
    const now = performance.now() / 1000;
    if (!this.svara?.listening || now < this.deafTill) return;
    if (what === "sung") {
      const [hz, , db] = w;
      const late = now - time;
      if (!this.late) this.behind = late;
      this.late = true;
      this.behind += (late - this.behind) * (late < this.behind ? 1 : 0.02);
      this.loudest = Math.max(this.loudest, db);
      const c = hz > 0 ? cents(hz) : null;
      const moment = { t: time, c, loud: loudness(db) };
      this.line.moments.push(moment);
      if (this.line.moments.length > 2 * DRAWN * 100) this.line.moments.splice(0, DRAWN * 100);
      if (c !== null) {
        if (now - this.voiced > BREATH) this.phrase = new Yarn();
        this.voiced = now;
      }
      if (this.phrase.moments.length < 6000) this.phrase.moments.push(moment);
      tanpura.sing(c === null ? null : c - cents(sa), sa);
      const { girl } = this.room;
      girl.note = c === null ? null : (c - cents(sa) + 250) / 1700;
      girl.loud = loudness(db);
      girl.calm = tanpura.calm;
      girl.off = tanpura.beating;
      if (this.step === "sa") return this.home();
      if (c === null) return;
      // "that's your Sa" stays for a moment, though you may be singing on
      if (this.step !== "singing" && (this.step !== "found" || now - this.since > 1.8) && this.phrase.sung > 0.12) this.say({ step: "singing", worth: null, kept: false });
      this.place();
    } else if (what === "held") {
      const [hz, long, over] = w;
      if (over !== 1) return;
      this.phrase.held.push({ from: time, to: time + long, c: cents(hz), over: true });
      if (this.step === "sa" || long < LONG) return;
      const c = cents(hz) - cents(sa);
      tanpura.hold(c, time + long / 2);
      this.held.push({ place: nearest(c), c, long });
      this.say({ held: this.held.length });
    }
  }

  /** The note you are on, once you have been on it for a moment. */
  private place(): void {
    const was = this.told.on;
    const now = performance.now() / 1000;
    const some = this.line.moments.slice(-28).filter((m) => m.c !== null).map((m) => (m.c as number) - cents(this.sa));
    if (some.length < 24) return;
    const last = some[some.length - 1];
    const c = some.sort((a, b) => a - b);
    const middle = c[c.length >> 1];
    // a note is a place you stay at: not the way there, and not the way on to the next one
    if (c[c.length - 3] - c[2] > 70 || Math.abs(last - middle) > 35) return;
    // the name comes from where you have been, and so does how far you are from it
    const place = nearest(middle, was?.place ?? null);
    const off = Math.round(middle - place);
    if (was && now - was.since < STANDS && was.place === place) return;
    if (!was || was.place !== place || lean(was.off) !== lean(off)) this.say({ on: { place, off, since: now } });
  }

  /** You hold a note: that is Sa. */
  private home(): void {
    const some = this.line.moments.slice(-HOLD * 100);
    if (some.length < HOLD * 100 || some.some((m) => m.c === null)) return;
    const c = some.map((m) => m.c as number).sort((a, b) => a - b);
    if (c[Math.floor(c.length * 0.92)] - c[Math.floor(c.length * 0.08)] > 60) return;
    this.tune(220 * 2 ** (c[c.length >> 1] / 1200));
    this.since = performance.now() / 1000;
    this.tanpura.parts = true;
    this.say({ step: "found" });
  }

  private stopped(): void {
    const w = worth(this.held);
    this.tanpura.point = w?.place ?? null;
    const enough = this.held.length >= 4;
    this.since = performance.now() / 1000;
    this.say({ step: w ? "try" : enough ? "sat" : "open", worth: w, on: null });
  }

  /** Back to the room. What you held is remembered, for the day a coach asks. */
  end(): void {
    this.over = true;
    const { room, held, svara } = this;
    room.before.delete(this.frame);
    svara?.set("tanpura", 0);
    svara?.deafen();
    // the strings may ring out
    if (svara) setTimeout(() => svara.end(), 1200);
    if (held.length) {
      const all = JSON.parse(localStorage.getItem(SESSIONS) ?? "[]") as unknown[];
      const notes = held.map(({ place, c, long }) => [place, Math.round(c - place), Math.round(long * 1000)]);
      localStorage.setItem(SESSIONS, JSON.stringify([...all, { at: this.began, sa: this.told.sa, notes }].slice(-60)));
    }
    this.tanpura.leave();
    room.asks = "rests";
    room.brushes = true;
    room.gramophone.goes = 0;
    room.now = () => performance.now() / 1000;
    room.clear(false);
  }
}
