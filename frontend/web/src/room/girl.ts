/**
 * The girl of the film, who lives in the room. She is no clip: head, eyes, mouth and arms are pictures of their own
 * (film/puppet/live.py), and what she does is decided here, from what is really heard. She moves fifteen times a second, as in the
 * film, and lands on the beat when there is one. What trembles, trembles at its own rate, and what is in tune stands still.
 */

import { clamp, mix, type Point, Spring } from "./hanging";
import type { Lens } from "./plan";

export type Doing =
  /** Nobody asks anything of her: she looks at what moves, and at you. */
  | "rests"
  /** The horn is open, and it is your turn: a hand at her ear. */
  | "waits"
  /** You sing. She shuts her eyes, and her hand is as high as your note. */
  | "hears"
  /** The horn sings, and she with it. */
  | "sings"
  /** She claps the taal, and waves where it is empty. */
  | "keeps"
  /** There is nothing to hear, or nobody can tell. */
  | "shrugs"
  | "sleeps";

export type Eyes = "open" | "shut" | "glad" | "wide" | "unsure" | "tight";
export type Mouth = "smile" | "hum" | "oh" | "aa" | "grin" | "wavy";
type Note = `note${0 | 1 | 2 | 3 | 4 | 5 | 6 | 7}`;
/** The arm on our left, and the one on our right. */
export type Left = "rest" | Note | "apart" | "near" | "clap" | "out" | "hello";
export type Right = "rest" | "apart" | "near" | "clap" | "out" | "up" | "think" | "ear";

/** How she is drawn at this moment. Angles in radians, lengths in units: her head is a little over one unit high. */
export type Look = {
  yaw: number; pitch: number; tilt: number; lean: number;
  /** How much taller than at rest, as a share, and how far she has gone down behind the box. */
  rise: number; down: number;
  /** How her hair hangs: aside, and up. */
  sway: number; lift: number;
  eyes: Eyes; mouth: Mouth; left: Left; right: Right;
  /** How far each arm is turned about its shoulder. */
  leftTurn: number; rightTurn: number;
};

/** Drawings a second. */
export const TWOS = 15;
/** The furthest her head turns, and how far it is from her middle. */
const YAW = 0.85;
const PITCH = 0.4;
/** Her face is this far above the edge she stands behind, in units, and her head is this wide and high. */
export const FACE = 1.06;
const HEAD = { rx: 0.72, ry: 0.72 };
/** Down so far, nothing of her is seen but her hands. */
const HID = 2.0;
/** After this long without anybody she falls asleep (seconds). */
const TIRED = 50;
/** One step of the hand that follows a note, turned about the shoulder. */
const STEP = 0.2;

/** How high each place of an arm is, counted in the steps of the hand that follows a note: between two that are far apart there is one more drawing. */
const HIGH: Record<Left | Right, number> = {
  rest: -1.5, note0: 0, note1: 1, note2: 2, note3: 3, note4: 4, note5: 5, note6: 6, note7: 7, apart: 1.5, near: 1.5, clap: 1.5, out: 2.2, hello: 5.3, think: 2.6, ear: 5, up: 6.5,
};

/** Where the claps of a taal are: "X Dha Dhin | 0 ..." gives [first matra, empty?] for every part. */
export function hands(theka: string): { at: number; empty: boolean }[] {
  let n = 0;
  return theka.split("|").map((part) => {
    const words = part.trim().split(/\s+/);
    const one = { at: n, empty: words[0] === "0" };
    n += words.length - 1;
    return one;
  });
}

/** Her two hands `left` seconds before a clap or a wave (after it, less than nothing), or null when neither is near. */
export function clapping(left: number, empty: boolean): { left: Left; right: Right } | null {
  if (left > 0.34 || left < -0.42) return null;
  if (empty) return left > 0 ? { left: "apart", right: "apart" } : { left: "out", right: "apart" };
  if (left > 0.07) return { left: "apart", right: "apart" };
  if (left > 0) return { left: "near", right: "near" };
  if (left > -0.12) return { left: "clap", right: "clap" };
  return left > -0.19 ? { left: "near", right: "near" } : { left: "apart", right: "apart" };
}

/** Where she has to turn to look at a spot, from where her face is. `far` is how deep the room is for her, in pixels. */
export function towards(from: Point, to: Point, far: number): { yaw: number; pitch: number } {
  return { yaw: clamp(Math.atan2(to.x - from.x, far), -YAW, YAW), pitch: clamp(Math.atan2(from.y - to.y, far * 1.5), -PITCH, PITCH) };
}

const REST: Look = { yaw: 0, pitch: 0.04, tilt: 0, lean: 0, rise: 0, down: 0, sway: 0, lift: 0, eyes: "open", mouth: "smile", left: "rest", right: "rest", leftTurn: 0, rightTurn: 0 };

export class Girl {
  /** What is drawn. */
  look: Look = { ...REST };
  /** Where you sing between low and high, 0 to 1, or null; how loud; and how much in tune everything is. */
  note: number | null = null;
  loud = 0;
  calm = 0;
  /** How many times a second two notes beat against each other: she feels it. */
  off = 0;
  /** What she should look at while she waits, hears, sings or keeps the taal; null is you. */
  seen: Point | null = null;

  private does_: Doing = "rests";
  private age = 0;
  private readonly yaw = new Spring(95, 15);
  private readonly pitch = new Spring(95, 15);
  private readonly tilt = new Spring(70, 11);
  private readonly lean = new Spring(60, 10);
  private readonly rise = new Spring(130, 12);
  private readonly down = new Spring(70, 12.5);
  private readonly hand = new Spring(120, 19);
  private readonly sway = new Spring(75, 6);
  private readonly lift = new Spring(75, 6);
  private to = { yaw: 0, pitch: 0.04, tilt: 0, lean: 0, rise: 0, down: HID, hand: 0 };
  private eyes: Eyes = "open";
  private mouth: Mouth = "smile";
  private arms: { left: Left; right: Right } = { left: "rest", right: "rest" };
  /** For how much longer, in seconds. */
  private glad = 0;
  private tight = 0;
  private wide = 0;
  private hello = 0;
  private gives = 0;
  private blink = 2;
  private beat = 0;
  private breath = 0;
  /** What catches her eye while nothing moves, and until when. */
  private interest: Point | null = null;
  private bored = 0;
  private alone = 0;
  /** For how much longer her hand stays up after the last note (seconds). */
  private stays = 0;
  private was: { x: number; y: number } | null = null;
  private speed = 0;
  private seed = 4;
  private taal: { left: Left; right: Right } | null = null;
  /** The lowest and the highest that was sung, in cents. */
  private reach: [low: number, high: number] | null = null;
  /** Where her entrance is, in seconds; past its end she is simply there. */
  private enters = Number.POSITIVE_INFINITY;
  private hidden = true;

  constructor(readonly still = false) {}

  private chance(): number {
    this.seed = (this.seed * 16807) % 2147483647;
    return this.seed / 2147483647;
  }

  get does(): Doing {
    return this.does_;
  }
  set does(to: Doing) {
    if (to === this.does_) return;
    this.does_ = to;
    this.age = 0;
    this.note = null;
    this.off = this.calm = this.loud = 0;
    this.seen = null;
    this.taal = null;
    this.reach = null;
    if (to !== "sleeps") this.alone = 0;
  }

  /** What is sung, in cents from anywhere: her hand finds its own middle between your lowest note and your highest. */
  hear(c: number | null, loud: number): void {
    this.loud = loud;
    if (c === null) {
      this.note = null;
      return;
    }
    const [low, high] = this.reach ?? [c - 350, c + 350];
    this.reach = [Math.min(low, c), Math.max(high, c)];
    this.note = 0.1 + (0.8 * (c - this.reach[0])) / (this.reach[1] - this.reach[0]);
  }

  /** Nothing of her is there to be drawn. */
  get away(): boolean {
    return this.hidden;
  }

  /** She comes up from behind the box: her hands first, then her eyes, then all of her. */
  come(): void {
    if (!this.hidden) return;
    this.hidden = false;
    if (this.still) {
      this.enters = Number.POSITIVE_INFINITY;
      this.to.down = this.down.at = 0;
      return;
    }
    this.enters = 0;
    this.down.at = this.to.down = HID;
    this.down.speed = 0;
    this.look = { ...REST, down: HID };
  }

  hide(): void {
    this.hidden = true;
  }

  /** Something good happened: how good, 0 to 1. */
  cheer(much: number): void {
    this.glad = Math.max(this.glad, 0.7 + 1.1 * much);
    if (much > 0.7) this.hello = 1.1;
    this.hop(much);
  }

  /** She holds out a hand to you: your turn. */
  give(): void {
    this.gives = 1.3;
  }

  hop(force: number): void {
    if (!this.still) this.rise.speed += 1.5 * force;
  }

  /** A beat goes through her. */
  nod(force: number): void {
    if (this.still) return;
    this.pitch.speed -= 1.5 * force;
    this.rise.speed -= 0.35 * force;
  }

  /** Somebody is here: a key, the pointer, a finger. */
  stir(): void {
    this.alone = 0;
    if (this.does_ !== "sleeps") return;
    this.does = "rests";
    this.wide = 0.55;
    this.hop(0.6);
  }

  /** Her hands for the taal. `at` is the matra now, with what has passed of it, `matra` how long one is in seconds. */
  keep(at: number, matra: number, parts: readonly { at: number; empty: boolean }[], matras: number): void {
    let best: ReturnType<typeof clapping> = null;
    let near = Number.POSITIVE_INFINITY;
    for (const p of parts) for (const turn of [0, matras]) {
      const left = (p.at + turn - at) * matra;
      const pose = clapping(left, p.empty);
      if (pose && Math.abs(left) < near) [best, near] = [pose, Math.abs(left)];
    }
    this.taal = best;
  }

  /** Whether a spot is on her head. */
  on(spot: Point, her: Lens): boolean {
    const face = this.face(her);
    return !this.hidden && Math.hypot((spot.x - face.x) / HEAD.rx, (spot.y - face.y) / HEAD.ry) < her.size;
  }

  /** The middle of her face, in pixels. */
  face({ x, y, size }: Lens): Point {
    const up = FACE * (1 + this.look.rise) - this.look.down;
    return { x: x + (this.look.lean * FACE + 0.6 * Math.sin(this.look.tilt)) * size, y: y - up * size };
  }

  /** The pointer goes over her: slowly she likes it, fast it blows through her hair. True when it surprised her. */
  brush(from: Point, to: Point, speed: number, vx: number, her: Lens): boolean {
    if (this.still || !this.on(to, her) || this.enters < 1.5) return false;
    this.sway.speed += clamp((vx / her.size) * 0.16, -2.6, 2.6);
    if (speed < 900) {
      if (speed > 30 && this.does_ === "rests") this.glad = Math.max(this.glad, 0.3);
      return false;
    }
    if (this.on(from, her) || this.tight > 0) return false;
    this.tight = 0.34;
    this.glad = 1.1;
    this.tilt.speed += Math.sign(vx) * 2.4;
    this.lift.speed += 1.6;
    return true;
  }

  /** Once a frame. `her` is where she stands and how many pixels a unit is, `others` what hangs around her. */
  think(dt: number, her: Lens, far: number, pointer: { at: Point; since: number } | null, others: readonly Point[]): void {
    if (this.hidden) return;
    this.age += dt;
    this.alone += dt;
    for (const what of ["glad", "tight", "wide", "hello", "gives"] as const) this[what] = Math.max(0, this[what] - dt);
    this.blink -= dt;
    if (this.blink < -0.13) this.blink = 2.2 + 3.8 * this.chance();
    this.breath += dt * (this.does_ === "sleeps" ? 0.21 : 0.31);
    this.beat += dt * this.off;
    if (this.was) this.speed = dt > 0 ? (her.x - this.was.x) / her.size / dt : 0;
    this.was = { x: her.x, y: her.y };
    if (this.does_ === "rests" && this.alone > TIRED && !this.still) this.does = "sleeps";

    this.behave(dt, her, far, pointer, others);
    this.enter(dt);
    if (this.still) this.settle();
    this.draw(dt);
  }

  private behave(dt: number, her: Lens, far: number, pointer: { at: Point; since: number } | null, others: readonly Point[]): void {
    const { to, does_: does } = this;
    const face = this.face(her);
    const at = (spot: Point | null) => (spot ? towards(face, spot, far) : { yaw: 0, pitch: 0.05 });
    const breath = Math.sin(2 * Math.PI * this.breath);
    Object.assign(to, { tilt: 0, lean: 0, rise: 0.006 * breath * (1 - this.calm), down: 0 });
    this.eyes = "open";
    this.mouth = "smile";
    this.arms = { left: "rest", right: "rest" };

    if (does === "rests") {
      let spot = pointer && pointer.since < 4 ? pointer.at : null;
      if (!spot) {
        // nothing moves: she looks about, and at you in between
        this.bored -= dt;
        if (this.bored < 0) {
          this.interest = this.interest === null && others.length ? others[Math.floor(this.chance() * others.length)] : null;
          this.bored = this.interest ? 1 + 1.6 * this.chance() : 2.4 + 3 * this.chance();
          // eyes shut for a moment while they go somewhere else
          this.blink = Math.min(this.blink, 0);
        }
        spot = this.interest;
      }
      Object.assign(to, at(spot));
      to.tilt = 0.13 * to.yaw;
      to.lean = 0.05 * to.yaw;
    } else if (does === "waits") {
      Object.assign(to, { yaw: -0.3, pitch: 0.06, tilt: 0.17, lean: 0.03 });
      // a hand at her ear, now and then: nobody stands like that for a minute
      if (this.age < 3.4 || this.age % 11 < 2.2) this.arms.right = "ear";
    } else if (does === "hears") {
      const n = this.note ?? 0.4;
      Object.assign(to, { yaw: 0.1 + 0.25 * (n - 0.5), pitch: 0.06 + 0.3 * (n - 0.5), tilt: -0.09 + 0.1 * (n - 0.5), lean: 0.07 * (n - 0.5) });
      this.eyes = "shut";
      this.mouth = this.calm > 0.6 ? "smile" : "hum";
      this.sing(false, dt);
    } else if (does === "sings") {
      Object.assign(to, at(this.seen));
      to.tilt = 0.12 * to.yaw;
      this.sing(true, dt);
    } else if (does === "keeps") {
      Object.assign(to, at(this.seen));
      to.tilt = 0.1 * to.yaw;
      if (this.taal) this.arms = this.taal;
    } else if (does === "shrugs") {
      Object.assign(to, { yaw: 0, pitch: 0.02, tilt: 0.2, rise: 0.02 });
      this.eyes = "unsure";
      this.mouth = "wavy";
      if (this.age < 2.2) this.arms = { left: "out", right: "out" };
    } else {
      Object.assign(to, { yaw: 0.22, pitch: -0.3, tilt: 0.3, down: 0.36, rise: 0.02 * breath });
      this.eyes = "shut";
      this.mouth = "hum";
    }
    // she holds on to a box that travels
    to.lean += clamp(-0.05 * this.speed, -0.3, 0.3);

    if (this.gives > 0) {
      Object.assign(to, { yaw: 0, pitch: 0.06, tilt: 0.08 });
      this.arms.left = "out";
    }
    if (this.glad > 0) [this.eyes, this.mouth] = ["glad", "grin"];
    if (this.wide > 0) [this.eyes, this.mouth] = ["wide", "oh"];
    if (this.tight > 0) [this.eyes, this.mouth] = ["tight", "hum"];
    if (this.hello > 0) this.arms = this.does_ === "keeps" ? { left: "hello", right: "up" } : { ...this.arms, left: "hello" };
    if (this.blink < 0 && this.eyes === "open") this.eyes = "shut";
  }

  /** Her hand goes to the height of the note, and her mouth to what the voice does. */
  private sing(aloud: boolean, dt: number): void {
    const { note } = this;
    this.stays = note === null ? this.stays - dt : 0.8;
    if (note !== null) {
      this.to.hand = clamp(note, 0, 1) * 7;
      if (aloud) this.mouth = this.loud < 0.25 ? "hum" : this.loud > 0.72 ? "aa" : "oh";
    }
    if (this.stays > 0) this.arms.left = `note${Math.round(clamp(this.hand.at, 0, 7)) as 0}`;
  }

  private enter(dt: number): void {
    const t = this.enters;
    if (t > 9) return;
    this.enters += dt;
    const { to } = this;
    if (t < 0.45) to.down = HID;
    else if (t < 1.25) {
      // only her eyes, over the edge
      Object.assign(to, { down: 1.02, tilt: 0, lean: 0, pitch: 0.1, yaw: t < 0.85 ? -0.42 : 0.42 });
      this.eyes = "open";
    } else if (t < 2.7) {
      Object.assign(to, { down: 0, yaw: 0, pitch: 0.05, tilt: 0.1 });
      this.glad = Math.max(this.glad, 0.05);
      [this.eyes, this.mouth] = ["glad", "grin"];
      if (t > 1.45) this.arms.left = "hello";
    } else this.enters = Number.POSITIVE_INFINITY;
  }

  /** Nothing swings: she is simply where she should be. */
  private settle(): void {
    const { to } = this;
    for (const what of ["yaw", "pitch", "tilt", "lean", "rise", "down"] as const) {
      this[what].at = what === "rise" ? 0 : to[what] * (what === "tilt" || what === "yaw" ? 0.5 : 1);
      this[what].speed = 0;
    }
    this.hand.at = to.hand;
    this.sway.at = this.lift.at = 0;
  }

  move(dt: number): void {
    if (this.hidden || this.still) return;
    const { to } = this;
    for (const what of ["yaw", "pitch", "tilt", "lean", "rise", "down", "hand"] as const) this[what].move(dt, to[what]);
    // hair comes after the head
    this.sway.move(dt, clamp(-0.1 * this.yaw.speed - 0.34 * this.lean.speed - 0.14 * this.tilt.speed - 0.05 * this.speed, -0.3, 0.3));
    this.lift.move(dt, clamp(0.1 * (this.down.speed - this.rise.speed), -0.12, 0.3));
  }

  private drawn = 0;
  private shaken = 0;
  /** One more drawing, if it is time for it. A clap doesn't wait for its turn. */
  private draw(dt: number): void {
    this.drawn += dt;
    const { look, arms } = this;
    const clap = this.does_ === "keeps" && this.taal !== null && (look.left !== arms.left || look.right !== arms.right);
    // the trembling is seen as it is, sixty times a second
    const shake = this.off > 0 && this.note !== null ? 0.02 * Math.sin(2 * Math.PI * this.beat) * Math.min(1, this.off / 3) * (1 - this.calm) : 0;
    if (!clap && this.drawn < 1 / TWOS) {
      look.tilt += shake - this.shaken;
      this.shaken = this.still ? 0 : shake;
      return;
    }
    this.drawn = clap ? 0 : this.drawn % (1 / TWOS);
    const left = clap ? arms.left : through(look.left, arms.left, (n) => `note${clamp(Math.round(n), 0, 7) as 0}`);
    const right = clap ? arms.right : through<Right>(look.right, arms.right, () => "apart");
    const wave = this.still ? 0 : Math.sin(2 * Math.PI * 2.5 * this.age);
    this.shaken = this.still ? 0 : shake;
    this.look = {
      yaw: this.yaw.at, pitch: this.pitch.at, tilt: this.tilt.at + this.shaken, lean: this.lean.at, rise: this.rise.at, down: Math.max(0, this.down.at),
      sway: this.sway.at, lift: this.lift.at, eyes: this.eyes, mouth: this.mouth, left, right,
      leftTurn: left === "hello" ? 0.17 * wave : left.startsWith("note") && arms.left.startsWith("note") ? STEP * (clamp(this.hand.at, 0, 7) - HIGH[left]) : 0,
      rightTurn: right === "up" ? -0.14 * wave : 0,
    };
  }
}

/** From one place of an arm to another that is far away there is a drawing in between. */
function through<T extends Left | Right>(from: T, to: T, between: (n: number) => T): T {
  if (from === to || Math.abs(HIGH[from] - HIGH[to]) <= 2.6) return to;
  const mid = between(mix(HIGH[from], HIGH[to], 0.55));
  return mid === from ? to : mid;
}
