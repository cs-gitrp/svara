/**
 * The tabla. The pair that hangs in the room comes close and turns its faces, and around it hangs the taal as a necklace: a ball for
 * every matra, sam on top. Its thread is dyed as the cycle is played. Your own taps lie on it where they really fell.
 */

import type { LeftHand, RightHand } from "../bols";
import { empty, HANDS, said } from "../bols";
import type { Note, Taal } from "../engine/svara";
import type { Now, Tap, Tihai } from "../stage/story";
import { clamp, type Dyes, ease, mix, type Point, Spring, TONE } from "./hanging";
import type { Near, Piece, Strand } from "./near";
import type { Lens, Plan, Ring } from "./plan";
import { PICTURES } from "./things";

/** The knots of the necklace that move by themselves; a push runs around it from one to the next. */
const KNOTS = 96;
const TAU = Math.PI * 2;
/** The skins move this much slower than they sound, so that an eye can follow. They die away as fast as the sound does. */
const SLOWER = 40;

type Stroke = RightHand | LeftHand;
/**
 * The first four ways a skin moves, for every stroke: how strong and how long (seconds). They are the engine's own numbers
 * (core/svara-core/src/drum.rs, measured on a recorded tabla): the whole skin, two halves, four quarters, a ring within a ring.
 */
const MOVES: Record<Stroke, { gives: readonly number[]; rings: readonly number[]; at: Point }> = {
  na: { gives: [0.0493, 0.0239, 0.2708, 0.2239], rings: [0.1727, 0.2105, 0.0644, 0.0428], at: { x: -0.6, y: 0.62 } },
  tin: { gives: [0.6641, 0.0529, 0.0373, 0.0705], rings: [0.0054, 0.2926, 0.0401, 0.0332], at: { x: -0.36, y: 0.46 } },
  tun: { gives: [0.7746, 0.0472, 0.5574, 0.2456], rings: [0.3256, 0.4217, 0.0699, 0.0366], at: { x: 0.04, y: 0.1 } },
  te: { gives: [0.4693, 0.0645, 0.0968, 0.0388], rings: [0.0058, 0.0045, 0.0061, 0.0047], at: { x: -0.08, y: 0.02 } },
  re: { gives: [0.4846, 0.0051, 0.0425, 0.0348], rings: [0.0106, 0.0283, 0.0214, 0.003], at: { x: 0.14, y: -0.06 } },
  ge: { gives: [0.6802, 0.0351, 0.1157, 1.8606], rings: [0.2596, 0.687, 0.2695, 0.0581], at: { x: 0.12, y: 0.68 } },
  ka: { gives: [0.5308, 0.0711, 0.0272, 0.0103], rings: [0.0109, 0.0141, 0.0177, 0.0045], at: { x: 0.02, y: 0.12 } },
};
const RATIOS = [[1.125, 2, 3, 4.06], [1, 1.9, 2.82, 3.02]] as const;
const RIGHT: readonly (RightHand | undefined)[] = [undefined, "na", "tin", "tun", "te", "re"];
const LEFT: readonly (LeftHand | undefined)[] = [undefined, "ge", "ka"];

/** One of the two faces. */
class Face {
  private moves: { high: number; ring: number; hz: number }[] = [];
  private age = 9;
  private spot: Point = { x: 0, y: 0.5 };
  private dent = 0;
  /** The hand that is about to come down: 0 far, 1 on the skin. */
  shade = 0;
  shadeAt: Point = { x: 0, y: 0.5 };
  readonly bob = new Spring(340, 11);
  readonly tilt = new Spring(190, 7);

  constructor(private readonly ratios: readonly number[], private readonly side: number) {}

  strike(stroke: Stroke, force: number, note: number): void {
    const m = MOVES[stroke];
    this.age = 0;
    this.spot = m.at;
    this.dent = force;
    // what a skin does when it gives off this much sound falls with the square of the pitch; the small ones are drawn larger than life
    this.moves = m.gives.map((g, i) => ({ high: force * 0.8 * (g / this.ratios[i] ** 2) ** 0.4, ring: m.rings[i] + 0.02, hz: (note * this.ratios[i]) / SLOWER }));
    this.bob.speed += (stroke === "ge" ? 520 : 330) * force;
    this.tilt.speed += 2.4 * force * this.side * (stroke === "na" || stroke === "ge" ? 1 : 0.4);
  }

  move(dt: number, still: boolean): void {
    this.age += dt;
    if (still) return;
    this.bob.move(dt);
    this.tilt.move(dt);
  }

  /** For the shader: how high each movement stands now, then the finger, its dent, and the shadow of the next. */
  get beat(): number[] {
    const { age } = this;
    const now = this.moves.map(({ high, ring, hz }) => high * Math.sin(TAU * hz * age) * Math.exp(-age / ring));
    while (now.length < 4) now.push(0);
    const spot = age < 0.09 || this.shade === 0 ? this.spot : this.shadeAt;
    return [...now, spot.x, spot.y, this.dent * Math.exp(-age / 0.07), age < 0.09 ? 0 : this.shade];
  }
}

/** The necklace's line: places at equal distances, though it isn't always a circle. */
export function around({ x, y, rx, ry }: Ring, s: number): Point & { out: Point } {
  // equal steps along the line, not equal angles: s = a - k sin 2a, turned round in three goes
  const k = (ry * ry - rx * rx) / (4 * (rx * rx + ry * ry));
  let a = s * TAU;
  for (let i = 0; i < 3; i++) a = s * TAU + k * Math.sin(2 * a);
  const [sin, cos] = [Math.sin(a), Math.cos(a)];
  const long = Math.hypot(sin / rx, cos / ry);
  return { x: x + rx * sin, y: y - ry * cos, out: { x: sin / rx / long, y: -cos / ry / long } };
}

export class Laya implements Near {
  readonly way = "tabla";
  /** 0 hanging in the room, 1 here. */
  private readonly near = new Spring(46, 11.5);
  private readonly open = new Spring(70, 10);
  private goes = 0;
  readonly faces = [new Face(RATIOS[0], 1), new Face(RATIOS[1], -1)] as const;
  /** How far each knot is pushed out, in units, and how fast it goes. */
  private readonly out = new Float32Array(KNOTS);
  private readonly speed = new Float32Array(KNOTS);
  /** How far the thread flares between the balls: the faster, the wider, and all the way when you land together. */
  private readonly flare = new Spring(44, 3.4);
  private readonly pops: { age: number; force: number }[] = [];
  private words: string[] = [];
  private hollow: boolean[] = [];
  private firsts: number[] = [];
  private now: Now | null = null;
  private marks: { at: number; age: number }[] = [];
  /** Before it joins: where the taps have brought us, counted down to sam. */
  private count = { taps: 0, at: 0, since: 0 };
  private runner = 0;
  private lastCycle = { n: -1, age: 9 };
  private shaken = 0;
  /** Called when a matra is heard, with its number in the cycle, or null when the tabla rests. */
  onmatra: ((matra: number | null) => void) | null = null;

  /** `still`: nothing swings, jumps or flies out. What is played is still seen, on the skins, the thread and the words. */
  constructor(taal: Taal, private readonly still = false) {
    this.take(taal);
  }

  take(taal: Taal): void {
    this.words = said(taal.theka);
    this.hollow = empty(taal.theka);
    let n = 0;
    this.firsts = taal.theka.split("|").map((part) => {
      const first = n;
      n += part.trim().split(/\s+/).length - 1;
      return first;
    });
    this.pops.length = 0;
    this.words.forEach(() => this.pops.push({ age: 9, force: 0 }));
    this.marks = [];
    this.count = { taps: 0, at: 0, since: 0 };
    // a new necklace is thrown around the drums
    if (!this.still) this.speed.fill(-260);
  }

  get matras(): number {
    return this.words.length;
  }

  /** Where the pair hung when it was called; it may have been pulled up since. */
  private origin: Lens | null = null;
  private start(pair: Lens): Lens {
    if (!this.goes) return pair;
    this.origin ??= pair;
    return this.origin;
  }

  /** How much of it is here, 0 to 1. */
  get there(): number {
    return clamp(this.near.at, 0, 1);
  }

  get gone(): boolean {
    return this.goes === 0 && this.near.at < 0.004;
  }

  /** For the shader. */
  get beat(): number[] {
    return this.faces.flatMap((face) => face.beat);
  }

  sees({ laya: { ring } }: Plan): Point {
    return ring;
  }

  come(): void {
    this.goes = 1;
    if (this.still) this.near.at = this.open.at = 1;
  }

  leave(): void {
    this.goes = 0;
    if (this.still) this.near.at = this.open.at = 0;
  }

  /** The knot of a matra. */
  private knot(at: number): number {
    return ((Math.round((at / this.matras) * KNOTS) % KNOTS) + KNOTS) % KNOTS;
  }

  private kick(at: number, by: number): void {
    if (this.still) return;
    const k = this.knot(at);
    for (const [d, share] of [[-1, 0.6], [0, 1], [1, 0.6]]) this.speed[(k + d + KNOTS) % KNOTS] += by * share;
  }

  tap({ count, apart, matra }: Tap, low: boolean, force: number, note: number): void {
    this.faces[low ? 1 : 0].strike(low ? "ge" : "na", 0.55 * force, note);
    const at = matra === null ? null : matra + apart / (this.now?.matra || 0.6);
    if (at === null) this.count = { taps: count, at: this.count.at, since: 0 };
    else {
      this.marks.push({ at, age: 0 });
      if (this.marks.length > this.matras) this.marks.shift();
      // a tap that falls beside the beat shakes the thread there; one that falls on it leaves it alone
      this.kick(at, clamp(Math.abs(apart) / 0.05, 0, 1) * 420);
    }
  }

  hear({ what, with: w }: Note, note: number): void {
    if (what === "stroke") {
      const [right, left] = [RIGHT[w[0]], LEFT[w[1]]];
      if (right) this.faces[0].strike(right, w[2], note);
      if (left) this.faces[1].strike(left, w[2], note / 3);
    } else if (what === "matra") {
      const n = w[0];
      this.pops[n] = { age: 0, force: n === 0 ? 1.4 : 1 };
      this.kick(n, n === 0 ? 520 : 300);
      if (n === 0) this.lastCycle = { n: w[1] - 1, age: 0 };
      this.onmatra?.(n);
    } else if (what === "landed") {
      // together: it opens like a skirt
      this.flare.speed += 460;
      this.shaken = 1;
      this.pops.forEach((p, i) => { p.age = -0.035 * Math.min(i, this.matras - i); p.force = 1.6; });
    }
  }

  move(dt: number): void {
    this.near.move(dt, this.goes);
    this.open.move(dt, this.goes && this.near.at > 0.55 ? 1 : 0);
    for (const f of this.faces) f.move(dt, this.still);
    const bpm = this.now?.at !== null && this.now?.matra ? 60 / this.now.matra : 0;
    if (!this.still) this.flare.move(dt, bpm ? clamp((bpm - 70) / 6, 0, 24) : 0);
    this.shaken *= Math.exp(-dt / 0.6);
    const { out, speed } = this;
    // a push runs once around in nine tenths of a second
    const run = (KNOTS / 0.9) ** 2;
    for (let i = 0; i < KNOTS; i++) {
      const pull = out[(i + 1) % KNOTS] + out[(i + KNOTS - 1) % KNOTS] - 2 * out[i];
      speed[i] += (run * pull - 130 * out[i] - 3.6 * speed[i]) * dt;
    }
    for (let i = 0; i < KNOTS; i++) out[i] += speed[i] * dt;
    for (const p of this.pops) p.age += dt;
    for (const m of this.marks) m.age += dt;
    this.lastCycle.age += dt;
    this.count.since += dt;
  }

  /** Once a frame, after the story was asked. */
  see(now: Now): void {
    const was = this.now;
    this.now = now;
    if (now.phase === "waiting" && was && was.phase !== "waiting") {
      this.marks = [];
      this.count = { taps: 0, at: 0, since: 0 };
      this.onmatra?.(null);
    }
    if (now.at !== null) this.runner = now.at;
    else {
      // four taps are the last four matras before sam
      const { taps, since } = this.count;
      const goal = now.phase === "counting" ? taps - 5 + Math.min(0.96, now.matra ? since / now.matra : 0) : -4;
      this.runner = Math.min(0, goal);
    }
    // the hands come down in the last fifth of a second
    for (const [i, f] of this.faces.entries()) {
      f.shade = 0;
      const next = now.coming.find((c) => (i ? HANDS[c.bol].left : HANDS[c.bol].right));
      const hand = next && (i ? HANDS[next.bol].left : HANDS[next.bol].right);
      if (!next || !hand) continue;
      const left = next.left * (now.matra ?? 0.6);
      f.shade = left < 0.2 ? 1 - left / 0.2 : 0;
      f.shadeAt = MOVES[hand].at;
    }
  }

  private place(ring: Ring, unit: number, s: number, between = true): Point & { out: Point } {
    const p = around(ring, s);
    const k = (((s % 1) + 1) % 1) * KNOTS;
    const i = Math.floor(k) % KNOTS;
    let off = mix(this.out[i], this.out[(i + 1) % KNOTS], k - Math.floor(k));
    // between two balls the thread flies out
    if (between) off += this.flare.at * Math.abs(Math.sin(Math.PI * s * this.matras)) ** 0.8;
    const grown = this.open.at;
    return { x: ring.x + (p.x - ring.x) * grown + p.out.x * off * unit, y: ring.y + (p.y - ring.y) * grown + p.out.y * off * unit, out: p.out };
  }

  /** Where the two faces are now, coming from the pair that hangs at `from`. */
  private heads({ laya }: Plan, from: Lens): (Lens & { nail: Point })[] {
    const k = this.near.at;
    // where each face is in the picture of the pair
    const small = [{ x: 0.39, y: -0.24, size: 0.46 }, { x: -0.45, y: -0.14, size: 0.59 }];
    return laya.faces.map((to, i) => {
      const s = small[i];
      const a = { x: from.x + s.x * from.size, y: from.y + s.y * from.size };
      const size = mix(s.size * from.size, to.size, k);
      return { x: mix(a.x, to.x, k), y: mix(a.y, to.y, k) - Math.sin(Math.PI * clamp(k, 0, 1)) * 0.1 * size, size, nail: { x: mix(from.x, to.x, k), y: -30 } };
    });
  }

  /** Where the ball is that runs around with the time. */
  runs({ laya, unit }: Plan): Point {
    return this.place(laya.ring, unit, this.runner / this.matras);
  }

  /** The threads: those the drums hang on, and the necklace. */
  threads(plan: Plan, pair: Lens, strand: Strand): void {
    const from = this.start(pair);
    const u = plan.unit;
    const { ring } = plan.laya;
    const seen = ease((this.near.at - 0.25) / 0.4);
    if (seen <= 0) return;
    const hang = this.heads(plan, from).map(({ x, y, size, nail }) => [nail, { x, y: y - 0.7 * size }]);
    const there = clamp(this.open.at * 1.6, 0, 1);
    const top = this.place(ring, u, 0, false);
    hang.push([{ x: ring.x, y: -30 }, top]);
    for (const line of hang) strand(line.map((p) => ({ x: p.x + 20 * u, y: p.y + 28 * u })), 7 * u, TONE.deep, 0.3, seen);
    for (const line of hang) strand(line, 2.5 * u, TONE.pale, 0, seen);
    if (there <= 0.02) return;
    const n = this.matras;
    const part = (a: number, b: number) => {
      const many = Math.max(2, Math.ceil((b - a) * 14));
      return Array.from({ length: many + 1 }, (_, i) => this.place(ring, u, (a + ((b - a) * i) / many) / n));
    };
    const whole = part(0, n);
    strand(whole.map((p) => ({ x: p.x + 12 * u, y: p.y + 17 * u })), 8 * u, TONE.deep, 0.34, there);
    strand(whole, 4.4 * u, TONE.pale, 0, there);
    // what has been played is dyed; at sam the thread is washed for the next one
    const at = this.runner;
    const { age } = this.lastCycle;
    if (at >= 0 && this.lastCycle.n >= 0 && age < 0.7) strand(whole, 4.6 * u, TONE.horn, 0, there * (1 - age / 0.7));
    const from_ = at < 0 ? n - 4 : 0;
    const to = at < 0 ? n + at : at % n;
    if (to - from_ > 0.02) strand(part(from_, to), 4.6 * u, TONE.horn, 0, there);
  }

  /** The faces, the balls and the marks. */
  wool(plan: Plan, pair: Lens, piece: Piece): void {
    const from = this.start(pair);
    const u = plan.unit;
    const { ring, ball } = plan.laya;
    const seen = ease((this.near.at - 0.04) / 0.3);
    if (seen <= 0) return;
    const heads = this.heads(plan, from).map((h, i) => {
      const { bob, tilt } = this.faces[i];
      return { at: { x: h.x, y: h.y + bob.at * 0.7 * u }, half: h.size * (1 - bob.at * 0.0026), turn: tilt.at, picture: PICTURES.indexOf(i ? "bayan" : "dayan") };
    });
    for (const h of heads) piece({ x: h.at.x + 24 * u, y: h.at.y + 34 * u }, h.half * 1.02, h.turn, h.picture, [TONE.horn, TONE.gold], { shade: 0.5, there: seen });
    heads.forEach((h, i) => piece(h.at, h.half, h.turn, h.picture, [TONE.horn, TONE.gold], { there: seen, face: i + 1 }));

    const there = clamp(this.open.at * 1.6, 0, 1);
    if (there <= 0.02) return;
    const n = this.matras;
    const at = this.runner;
    const landing = this.now?.landing ?? null;
    const balls = this.words.map((_, i) => {
      const first = this.firsts.includes(i);
      const { age, force } = this.pops[i];
      const pop = age < 0 || age > 1.2 ? 0 : force * Math.exp(-age * 5.5) * Math.cos(age * 19);
      const half = ball * (i === 0 ? 1.55 : first ? 1.12 : 0.82) * (1 + 0.34 * pop) * clamp(this.open.at * 1.5 - (0.5 * Math.min(i, n - i)) / n, 0, 1.2);
      const dyes: Dyes = i === 0 ? [TONE.gold, TONE.horn] : this.hollow[i] ? [TONE.pale, TONE.horn] : [TONE.horn, TONE.gold];
      return { at: this.place(ring, u, i / n), half, turn: i * 2.1 + 0.5 * pop, dyes };
    });
    const small: { at: Point; half: number; turn: number; dyes: Dyes }[] = [];
    // where your own taps fell, for one round
    for (const m of this.marks) {
      const p = this.place(ring, u, m.at / n);
      const fades = clamp((n * (this.now?.matra ?? 0.6) - m.age) / 0.4, 0, 1) * clamp(m.age / 0.08, 0, 1);
      small.push({ at: { x: p.x - p.out.x * 1.75 * ball, y: p.y - p.out.y * 1.75 * ball }, half: 0.42 * ball * fades, turn: m.at, dyes: [TONE.pale, TONE.horn] });
    }
    if (landing && at >= 0) for (const s of tihaiOn(landing, at, n)) small.push({ at: this.place(ring, u, s.at / n), half: 0.62 * ball, turn: s.at * 3, dyes: [TONE.gold, TONE.pale] });
    const run = this.place(ring, u, at / n);
    const running = this.now && this.now.phase !== "waiting";
    for (const b of [...balls, ...small]) piece({ x: b.at.x + 10 * u, y: b.at.y + 14 * u }, b.half * 1.05, b.turn, 1, b.dyes, { shade: 0.45, there });
    for (const b of [...balls, ...small]) piece(b.at, b.half, b.turn, 1, b.dyes, { there });
    if (running) piece(run, 0.62 * ball, at * 5, 1, [TONE.pale, TONE.gold], { there });
  }

  /** How strongly the horn answers: more when you have just landed together. */
  get glad(): number {
    return this.shaken;
  }
}

/** The strokes of a tihai still to come, for as far as one round of the necklace shows them. */
const tihaiOn = (t: Tihai, at: number, n: number) => t.strokes.filter((s) => s.at > at && s.at < Math.min(at + n - 0.5, t.land - 0.01));
