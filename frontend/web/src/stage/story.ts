/**
 * What happens when somebody plays with the tabla: the sound, the taps, the clock and the story ("tap, it joins, you speed up, it
 * lands"). It draws nothing. Whoever draws asks it once a frame how things are.
 */

import { type Bol, type Cycle, cycle, type Stroke, TICKS, tihai } from "../bols";
import { type Dial, type Note, Svara, type Taal } from "../engine/svara";

export type Phase = "waiting" | "counting" | "together" | "landing";

export type Tap = {
  /** Where on the screen, 0 to 1; the middle for a key. */
  x: number;
  y: number;
  /** A finger or a mouse, and not a key. */
  finger: boolean;
  /** Which tap this is, from 1. */
  count: number;
  /** Seconds after (or before, negative) our nearest matra. 0 while there is none. */
  apart: number;
  /** That matra, counted from the first sam; null while there is none. */
  matra: number | null;
  time: number;
};

export type Now = {
  phase: Phase;
  /** Matras since the first sam; null while the tabla is silent. Negative while it waits for the first one. */
  at: number | null;
  /** Seconds in a matra: the tabla's, or the player's own before it joins. */
  matra: number | null;
  /** How far the player is from us lately, in matras: negative when they push ahead. */
  lean: number;
  /** How much faster than when we joined, as a ratio. */
  faster: number;
  /** What the page is saying at this moment. */
  word: Word;
  /** The strokes of the next matras, soonest first, so that hands can be seen coming. */
  coming: readonly Coming[];
  /** The tihai being played: its strokes, and the matras at which it began and will land, all counted from the first sam. */
  landing: Tihai | null;
  /** Nobody has tapped for a while: the tabla keeps the time alone. */
  alone: boolean;
};

export type Tihai = { from: number; land: number; strokes: (Stroke & { round: number })[] };
export type Coming = { bol: Bol; /** Matras from now. */ left: number; sam: boolean };

export type Word = "tap" | "more" | "joined" | "faster" | "one" | "two" | "three" | "sam" | "keep" | "none" | "failed";
const ROUNDS = ["one", "two", "three"] as const;

/** Seconds without a tap before the tabla finishes the piece by itself, and how long it must have been when it does. */
const LEAVE = 14;
const ALONE = 10;
/** Seconds after which a sound that hasn't begun won't. */
const LATE = 5;

export type Listener = {
  say(word: Word): void;
  tap?(tap: Tap): void;
  /** Called when the note is heard, not when it is made; its time is in seconds of the page's clock. */
  note?(note: Note): void;
};

export type Sound = { dials?: Partial<Record<Dial, number>>; context?: () => AudioContext | null };

export class Story {
  cycle: Cycle;
  phase: Phase = "waiting";
  private svara: Svara | null = null;
  private starting: { since: number; taps: { time: number; force: number }[] } | null = null;
  private readonly engine = Svara.fetch();
  private waiting: Note[] = [];
  private count = 0;
  private lean = 0;
  private joinedSpeed = 0;
  private landings = 0;
  /** They have pulled the tempo somewhere at least once, so nobody has to tell them again. */
  private moved = false;
  private leaving = false;
  private landedAt = Number.NEGATIVE_INFINITY;
  /** How often a tihai was asked for, at which tempo and at which matra. */
  private asked = 0;
  private askedAt = 1;
  private askedMatra = 0;
  private alone = false;
  private lastTap = 0;
  private matra: number | null = null;
  private word: Word = "tap";
  /** The tihai that was announced: its strokes, as matras from the first sam. */
  private plan: Tihai | null = null;
  private matras = 0;
  private over = false;

  constructor(private taal: Taal, private readonly to: Listener, private readonly sound: Sound = {}) {
    this.cycle = cycle(taal.theka);
    this.engine.catch(() => this.tell("failed"));
  }

  private tell(word: Word): void {
    if (word === this.word) return;
    this.word = word;
    this.to.say(word);
  }

  /** A finger or a key. `time` is the event's own `timeStamp`. */
  tap(time: number, at: { x: number; y: number } | null = null, force = 0.8): void {
    this.alone = false;
    this.leaving = false;
    this.count += 1;
    this.lastTap = performance.now();
    let apart = 0;
    let matra: number | null = null;
    if (this.svara) {
      this.svara.hear(time, force);
      const p = this.svara.place();
      if (p.at !== null && p.speed > 0) {
        const at = p.at - ((performance.now() - time) / 1000) * p.speed;
        matra = Math.round(at);
        apart = (at - matra) / p.speed;
        this.lean += 0.4 * (apart * p.speed - this.lean);
      }
    } else {
      this.wake();
      this.starting?.taps.push({ time, force });
    }
    if (this.phase === "waiting") this.phase = "counting";
    if (this.phase === "counting" && this.word !== "failed") this.tell("more");
    this.to.tap?.({ x: at?.x ?? 0.5, y: at?.y ?? 0.5, finger: at !== null, count: this.count, apart, matra, time: performance.now() / 1000 });
  }

  /** Starts the sound. Call it from a tap or a key; taps that come before it runs are kept. */
  wake(): void {
    if (this.svara || this.starting) return;
    const starting = { since: performance.now(), taps: [] as { time: number; force: number }[] };
    this.starting = starting;
    // the player's own taps stay audible, quietly, so that a tap always answers
    const dials = { tanpura: 0.32, ownAfter: 0.16, ...this.sound.dials };
    Svara.start({ taal: this.taal, dials, context: this.sound.context?.() ?? undefined }, this.engine).then(
      (s) => {
        const ready = () => {
          if (this.over) return void s.end();
          if (!s.clock.running) return void requestAnimationFrame(ready);
          for (const t of starting.taps) s.hear(t.time, t.force);
          this.starting = null;
          this.svara = s;
          if (this.word === "failed") this.tell(this.count ? "more" : "tap");
        };
        ready();
      },
      () => {
        this.starting = null;
        this.tell("failed");
      },
    );
  }

  /** Another cycle. The tabla puts its hands down first. */
  play(taal: Taal): void {
    this.rest();
    this.taal = taal;
    this.cycle = cycle(taal.theka);
    this.svara?.load(taal);
  }

  set(dial: Dial, to: number): void {
    this.sound.dials = { ...this.sound.dials, [dial]: to };
    this.svara?.set(dial, to);
  }

  /** The tabla puts its hands down. The next four taps wake it again. */
  rest(): void {
    this.svara?.stop();
    this.phase = "waiting";
    this.count = 0;
    this.lean = 0;
    this.matra = null;
    this.alone = false;
    this.leaving = false;
    this.plan = null;
    this.landedAt = Number.NEGATIVE_INFINITY;
    this.tell("tap");
  }

  /** How things are now. Once a frame, `step` seconds after the last. */
  look(step: number): Now {
    const s = this.svara;
    let at: number | null = null;
    let faster = 1;
    if (s) {
      this.waiting.push(...s.notes());
      // half a frame early is as close as a screen can get
      const due = s.clock.heard() + 0.008;
      while (this.waiting.length && this.waiting[0].time <= due) this.hear(this.waiting.shift() as Note, s);
      const p = s.place();
      if (this.phase === "together" || this.phase === "landing") {
        at = p.at;
        if (p.speed > 0 && this.joinedSpeed > 0) faster = p.speed / this.joinedSpeed;
        if (p.speed > 0) this.matra = 1 / p.speed;
      } else this.matra = p.matra;
      this.story(at, faster);
      if (this.phase === "counting" && performance.now() - this.lastTap > 3200) {
        // they stopped before we joined; the engine forgets them too
        this.phase = "waiting";
        this.count = 0;
        this.tell("tap");
      }
    }
    // the sound was asked for and doesn't come: say so, and don't let anyone tap into silence
    if (this.starting && performance.now() - this.starting.since > LATE * 1000) this.tell("failed");
    this.lean *= Math.exp(-step / 1.2);
    const { plan } = this;
    return {
      phase: this.phase, at, matra: this.matra, lean: this.lean, faster, word: this.word, alone: this.alone,
      coming: at === null ? [] : this.ahead(at),
      landing: at !== null && plan && at >= plan.from && at < plan.land ? plan : null,
    };
  }

  private hear(note: Note, svara: Svara): void {
    if (note.what === "joined") {
      this.phase = "together";
      this.joinedSpeed = note.with[1] / 60;
      this.asked = 0;
      this.askedAt = 1;
      this.askedMatra = 0;
      this.landings = 0;
      this.moved = false;
      this.leaving = false;
      this.tell("joined");
    } else if (note.what === "round") {
      this.phase = "landing";
      this.tell(ROUNDS[note.with[0]] ?? "three");
    } else if (note.what === "landed") {
      this.phase = "together";
      this.landings += 1;
      this.landedAt = performance.now();
      this.tell("sam");
      // nobody came back: it has finished the piece, and rests
      if (this.leaving && this.silence() > ALONE) setTimeout(() => this.leaving && this.rest(), 1600);
    }
    if (note.what === "matra") this.matras = note.with[1] * this.cycle.matras + note.with[0];
    if (note.what === "tihai") {
      // the engine lands on the next sam, or on the one after it when there isn't room for five matras
      const whole = this.cycle.matras;
      const here = this.matras % whole;
      const land = this.matras - here + (whole - here - 1 < 5 ? 2 : 1) * whole;
      const [before, length, rest, which] = note.with;
      this.plan = { from: land - before / TICKS, land, strokes: tihai(before, length, rest, which).map(({ before: b, ...s }) => ({ ...s, at: land - b })) };
    }
    if (note.what === "matra" && note.with[0] === 0) navigator.vibrate?.(18);
    this.to.note?.({ ...note, time: svara.clock.page(note.time) / 1000 });
  }

  private ahead(at: number): Coming[] {
    const whole = this.cycle.matras;
    const until = at + 2;
    const out: Coming[] = [];
    const plan = this.plan && this.plan.land > at ? this.plan : null;
    for (let c = Math.floor(at / whole); c * whole < until; c++)
      for (const s of this.cycle.strokes) {
        const when = c * whole + s.at;
        if (when > at && when < until && when >= 0 && !(plan && when >= plan.from && when < plan.land))
          out.push({ bol: s.bol, left: when - at, sam: s.at === 0 });
      }
    for (const s of plan?.strokes ?? [])
      if (s.at > at && s.at < Math.min(until, (plan as { land: number }).land - 0.001)) out.push({ bol: s.bol, left: s.at - at, sam: false });
    return out.sort((a, b) => a.left - b.left);
  }

  /** Seconds since the last tap. */
  private silence(): number {
    return (performance.now() - this.lastTap) / 1000;
  }

  /**
   * What to say, and when to go for a landing. The first one comes by itself, on the first sam, whoever is tapping: landing
   * together is what this is about. After that it comes when they have really pulled the tempo somewhere, or every fourth cycle.
   */
  private story(at: number | null, faster: number): void {
    if (this.phase !== "together" || at === null) return;
    const whole = this.cycle.matras;
    const away = Math.abs(Math.log(faster / this.askedAt));
    if (Math.abs(Math.log(faster)) > 0.05) this.moved = true;
    const quiet = this.silence();
    this.alone = quiet > Math.max(2.2, 3.2 * (this.matra ?? 0.6));
    const since = at - this.askedMatra;
    const go =
      (this.asked === 0 && at > whole * 0.4) || (this.asked > 0 && ((away > 0.09 && since > whole * 1.05) || since > whole * 3.4)) || (this.alone && quiet > LEAVE && !this.leaving);
    if (go) {
      this.asked += 1;
      this.askedAt = faster;
      this.askedMatra = at;
      this.leaving = this.alone && quiet > LEAVE;
      this.svara?.tihai();
    }
    if (performance.now() - this.landedAt < 2600) return;
    this.tell(this.alone ? "keep" : this.landings > 0 && !this.moved ? "faster" : at < 3 ? "joined" : "none");
  }

  end(): void {
    this.over = true;
    void this.svara?.end();
    this.svara = null;
  }
}
