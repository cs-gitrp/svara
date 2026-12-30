/**
 * The tanpura from close by. Its four strings run across the whole room, and high is high: every string lies at the height of its
 * note. When you sing, the strings part around the note you are on, so that a few cents become something you can see. The string you
 * mean trembles as often a second as your two notes are apart, and lies still when they are one.
 */

import { clamp, type Dyes, ease, mix, type Point, Spring, TONE } from "./hanging";
import type { Near, Piece, Strand } from "./near";
import type { Lens, Plan } from "./plan";
import { PICTURES } from "./things";
import { PLACES } from "./yarn";

const TAU = Math.PI * 2;
/** The strings move this much slower than they sound, so that an eye can follow. */
const SLOWER = 40;
/** The strings part most within this many cents of the note. */
const NEAR = 60;
/** Another note has to be this much nearer before we take it for the one you mean (cents). */
const STAYS = 14;
/** As near as this and you are on it (cents). */
export const ON = 12;
/** The last ones you held on each note stay on its string. */
const KEPT = 10;
/** The highest note there is always room for, in cents from Sa. */
const HIGH = 1500;
/** Between which pitches the engine tunes the two strings of Sa, in hertz (core/svara-core/src/tanpura.rs). */
const MADE = [92.5, 250] as const;
/** Where the four strings leave the bridge, in halves of the gourd's picture. */
const BRIDGE = [-0.12, -0.035, 0.043, 0.125] as const;
const NECK = PICTURES.indexOf("neck");
const GOURD = PICTURES.indexOf("gourd");

type Line = { c: number; /** Where it is being tuned to. */ to: number; hz: number; age: number; force: number; at: number };
type Ball = { place: number; c: number; time: number; age: number; x: number | null };
/** A string, or a note that has none and shows only when you are near it. */
export type Thread = { c: number; y: number; there: number; string: number };

/** The note nearest to a pitch, both in cents from Sa. It keeps to the one it had unless another is clearly nearer. */
export function nearest(c: number, had: number | null = null): number {
  const octave = Math.floor(c / 1200) * 1200;
  let best = octave;
  for (const p of [...PLACES, 1200]) if (Math.abs(c - octave - p) < Math.abs(c - best)) best = octave + p;
  return had !== null && Math.abs(c - had) < Math.abs(c - best) + STAYS ? had : best;
}

export class Tanpura implements Near {
  readonly way = "drone";
  private readonly close = new Spring(46, 11.5);
  /** The strings run out of it, once it is here. */
  private readonly out = new Spring(34, 8.5);
  private goes = 0;
  /** In the order in which they are plucked. */
  readonly strings: Line[] = [-498, 0, 1.2, -1200].map((c) => ({ c, to: c, hz: 138.6 * 2 ** (c / 1200), age: 99, force: 0, at: 0.1 }));
  /** The first string, as a ratio to Sa. */
  private first = 1.5;
  /** Seconds since the last voice. The strings wait for the next note through a breath. */
  private idle = 9;
  /** Whether the strings may part: not while it still looks for your Sa. */
  parts = true;
  /** Where the strings part, in cents from Sa, and how far. */
  private readonly middle = new Spring(210, 27);
  private readonly parted = new Spring(70, 15);
  private readonly slide = new Spring(40, 12);
  /** The note you mean, how far you are from it in cents, and how often a second the two notes beat. */
  place: number | null = null;
  off = 0;
  private beats = 0;
  private turned = 0;
  private readonly shaking = new Spring(120, 20);
  private readonly quiet = new Spring(9, 6);
  /** A note it wants to show you while nobody sings. */
  point: number | null = null;
  private pointed = { age: 99, force: 0 };
  readonly balls: Ball[] = [];
  /** The string that is being pulled, or -1; the one that was last; and by how many pixels. */
  private pulled = -1;
  private bent = 0;
  private readonly bend = new Spring(420, 10);
  private plan: Plan | null = null;
  private origin: Lens | null = null;

  constructor(private readonly still = false) {}

  get there(): number {
    return clamp(this.close.at, 0, 1);
  }
  get gone(): boolean {
    return this.goes === 0 && this.close.at < 0.004;
  }
  /** How often a second your note and the string beat against each other; nothing when you are one, or silent. */
  get beating(): number {
    return this.place === null ? 0 : this.beats;
  }

  get calm(): number {
    return clamp(this.quiet.at, 0, 1);
  }

  come(): void {
    this.goes = 1;
    if (this.still) this.close.at = this.out.at = 1;
  }

  leave(): void {
    this.goes = 0;
    this.place = this.point = null;
    if (this.still) this.close.at = this.out.at = 0;
  }

  // ---- what it hears

  /** How the strings lie under a Sa: for a very high voice they are an octave lower, as in life. */
  tune(sa: number, first = this.first): void {
    this.first = first;
    let middle = sa;
    while (middle >= MADE[1]) middle /= 2;
    while (middle < MADE[0]) middle *= 2;
    const down = 1200 * Math.log2(middle / sa);
    [1200 * Math.log2(first / 2), 0, 1.2, -1200].forEach((c, i) => {
      this.strings[i].to = c + down;
    });
  }

  /** A string was plucked: the engine says which, and how high it is. */
  pluck(i: number, hz: number, force = 1, at = 0.1): void {
    Object.assign(this.strings[i], { hz, age: 0, force, at });
  }

  /** The note it shows you was played. */
  ring(): void {
    this.pointed = { age: 0, force: 1 };
  }

  /** One moment of your voice, in cents from your Sa, or null for silence. */
  sing(c: number | null, sa: number): void {
    if (c === null) {
      this.place = null;
      return;
    }
    this.idle = 0;
    this.place = nearest(c, this.place);
    this.off = c - this.place;
    this.beats = Math.abs(sa * (2 ** (c / 1200) - 2 ** (this.place / 1200)));
    this.point = null;
  }

  /** You held a note. It rides along on your line, and stays on its string. */
  hold(c: number, time: number): Ball {
    const place = nearest(c);
    const of = this.balls.filter((b) => b.place === place);
    if (of.length >= KEPT) this.balls.splice(this.balls.indexOf(of[0]), 1);
    const ball = { place, c, time, age: 0, x: null };
    this.balls.push(ball);
    return ball;
  }

  /** Bends a string by its ball, or lets it go. */
  pull(i: number, by: number): void {
    this.pulled = i;
    if (i >= 0) this.bent = i;
    if (i >= 0 || this.still) Object.assign(this.bend, { at: i < 0 ? 0 : by, speed: 0 });
  }

  // ---- how it moves

  move(dt: number): void {
    this.close.move(dt, this.goes);
    this.out.move(dt, this.goes && this.close.at > 0.6 ? 1 : 0);
    const to = this.place ?? this.point;
    // where nobody sang before, the strings part at once where you are, and don't come running from somewhere else
    if (to !== null && this.parted.at < 0.05) Object.assign(this.middle, { at: to, speed: 0 });
    this.middle.move(dt, to ?? this.middle.at);
    this.idle += dt;
    const wide = (to === null && this.idle > 1.2) || !this.parts ? 0 : 1;
    this.parted.move(dt, wide);
    if (this.still) Object.assign(this.parted, { at: wide, speed: 0 });
    const on = this.place !== null && this.parts;
    this.shaking.move(dt, on ? clamp((Math.abs(this.off) - 3) / 24, 0, 1) : 0);
    this.quiet.move(dt, on && Math.abs(this.off) < ON ? 1 : 0);
    this.turned += TAU * this.beats * dt;
    if (this.pulled < 0) this.bend.move(dt);
    for (const s of this.strings) {
      s.age += dt;
      s.c += (s.to - s.c) * Math.min(1, dt * 9);
    }
    for (const b of this.balls) b.age += dt;
    this.pointed.age += dt;
    const p = this.plan?.loom;
    if (!p) return;
    // very high and very low voices: the whole ladder moves
    const y = this.ladder(this.middle.at);
    this.slide.move(dt, to === null && this.idle > 1.2 ? 0 : clamp(y, p.top + 34, p.bottom - 20) - y);
    for (const b of this.balls) {
      const n = this.balls.filter((o) => o.place === b.place).indexOf(b);
      const goal = p.rest + n * 1.75 * this.size;
      if (b.x !== null) b.x += (goal - b.x) * Math.min(1, dt * 7);
    }
  }

  /** Half a ball. */
  private get size(): number {
    return (this.plan?.kind === "phone" ? 12 : 17) * (this.plan?.unit ?? 1);
  }

  /** The height of a note while nobody sings: from the lowest string to a third over the high Sa. */
  private ladder(c: number): number {
    const p = this.plan?.loom;
    if (!p) return 0;
    return p.top + ((HIGH - c) * (p.bottom - p.top - p.part)) / (HIGH + 50 - this.strings[3].c);
  }

  /** The height of a note, in cents from your Sa. */
  y(c: number): number {
    return this.ladder(c) + this.slide.at - (this.plan?.loom.part ?? 0) * this.parted.at * Math.tanh((c - this.middle.at) / NEAR);
  }

  sees(plan: Plan): Point {
    this.plan = plan;
    return { x: plan.wide * 0.4, y: this.y(this.place ?? this.point ?? -300) };
  }

  /** Every string there is to see, for the wool and for the names. */
  lines(): Thread[] {
    const all: Thread[] = this.strings.map(({ c }, i) => ({ c, y: this.y(c), there: 1, string: i }));
    const [to, wide] = [this.middle.at, clamp(this.parted.at, 0, 1)];
    for (let octave = -2; octave < 4; octave++) {
      for (const p of PLACES) {
        const c = octave * 1200 + p;
        if (this.strings.some((s) => Math.abs(s.c - c) < 8)) continue;
        const kept = this.balls.some((b) => b.place === c) ? 0.5 : 0;
        const there = Math.max(kept, wide * Math.exp(-(((c - to) / 150) ** 2)));
        if (there > 0.03) all.push({ c, y: this.y(c), there, string: -1 });
      }
    }
    return all;
  }

  /** How far a string is from its place, `s` of the way along. */
  private sway(t: Thread, s: number): number {
    if (this.still) return 0;
    const u = this.plan?.unit ?? 1;
    let y = 0;
    const own = t.string >= 0 ? this.strings[t.string] : this.point !== null && Math.abs(this.point - t.c) < 8 ? { ...this.pointed, hz: 260, at: 0.12 } : null;
    if (own && own.age < 5) {
      // what is bright in the sound runs down through the partials after the pluck, and so do these
      const top = 1 + 5 * Math.exp(-own.age / 0.9);
      const slow = (own.hz / SLOWER) * TAU * own.age;
      const less = (this.place === null ? 1 : 0.35) * own.force * Math.exp(-own.age / 1.4) * Math.min(1, own.age / 0.02);
      for (let m = 1; m <= 7; m++) y += (6 * less * Math.exp(-0.5 * ((m - top) / 1.1) ** 2) * Math.sin(m * Math.PI * s) * Math.cos(m * slow)) / m ** 0.4;
    }
    if (this.place !== null && Math.abs(this.place - t.c) < 8) y += 9 * this.shaking.at * Math.sin(3 * Math.PI * s) * Math.sin(this.turned);
    return y * u;
  }

  /** The bend of a string that is pulled by its ball, or was, `s` of the way along. */
  bow(string: number, s: number): number {
    return string === this.bent ? this.bend.at * (1 - s) ** 1.5 : 0;
  }

  // ---- how it is drawn

  private gourd({ loom }: Plan, from: Lens): Lens {
    if (this.goes) this.origin ??= from;
    const a = this.origin ?? from;
    const k = this.close.at;
    // where the gourd is in the small picture that hangs in the room
    const small = { x: a.x - 0.04 * a.size, y: a.y + 0.57 * a.size, size: 0.36 * a.size };
    return { x: mix(small.x, loom.gourd.x, k), y: mix(small.y, loom.gourd.y, k), size: mix(small.size, loom.gourd.size, k) };
  }

  under(plan: Plan, from: Lens, piece: Piece): void {
    this.plan = plan;
    const seen = ease((this.close.at - 0.04) / 0.3);
    if (seen <= 0) return;
    const { x, y, size } = this.gourd(plan, from);
    const u = plan.unit;
    const dyes: Dyes = [TONE.horn, TONE.gold];
    for (const [picture, up] of [[NECK, 2], [GOURD, 0]] as const) piece({ x: x + 26 * u, y: y - up * size + 34 * u }, size, 0, picture, dyes, { shade: 0.5, there: seen });
    for (const [picture, up] of [[NECK, 2], [GOURD, 0]] as const) piece({ x, y: y - up * size }, size, 0, picture, dyes, { there: seen });
  }

  threads(plan: Plan, from: Lens, strand: Strand): void {
    this.plan = plan;
    const run = clamp(this.out.at, 0, 1.2);
    if (run < 0.01) return;
    const { x, y, size } = this.gourd(plan, from);
    const { ball } = plan.loom;
    const u = plan.unit;
    const end = plan.wide + 40;
    for (const t of this.lines()) {
      const reach = ball + (end - ball) * run;
      const line: Point[] = [];
      if (t.string >= 0) {
        const off = BRIDGE[t.string] * size;
        line.push({ x: x + off, y: y + 0.03 * size });
        if (run < 0.12) continue;
      }
      const parts = 84;
      const twin = t.string === 2 ? 7 * u : 0;
      for (let i = 0; i <= parts; i++) {
        const s = i / parts;
        const at = ball + (end - ball) * s;
        if (at > reach) break;
        line.push({ x: at, y: t.y + twin + this.sway(t, s) + this.bow(t.string === 2 ? 1 : t.string, s) });
      }
      if (line.length < 2) continue;
      const low = t.string === 3;
      const w = (t.string < 0 ? 1.9 : low ? 3.6 : 2.7) * u + 0.3;
      // no shadow on the gourd itself
      strand(line.slice(t.string < 0 ? 0 : 1).map((p) => ({ x: p.x + 7 * u, y: p.y + 11 * u })), w * 2.1, TONE.deep, 0.3 * t.there);
      strand(line, w, low ? TONE.gold : TONE.pale, 0, t.there);
    }
  }

  /** The balls the strings bend over: they tune them. */
  wool(plan: Plan, _from: Lens, piece: Piece): void {
    const run = ease((this.out.at - 0.1) / 0.5);
    if (run <= 0) return;
    const u = plan.unit;
    const all = this.handles().map((h, i) => ({ at: { x: h.x, y: h.y }, half: (i === 1 ? 19 : 16) * u * run * (plan.kind === "phone" ? 1.12 : 1), dyes: (i === 1 ? [TONE.gold, TONE.horn] : [TONE.horn, TONE.gold]) as Dyes, turn: 0.4 + i + this.bend.at * (i === this.bent ? 0.02 : 0) }));
    for (const b of all) piece({ x: b.at.x + 9 * u, y: b.at.y + 13 * u }, b.half * 1.05, b.turn, 1, b.dyes, { shade: 0.45, there: run });
    for (const b of all) piece(b.at, b.half, b.turn, 1, b.dyes, { there: run });
  }

  /** The three balls: on the first string, on the two of Sa, and on the low Sa. */
  handles(): (Point & { string: number })[] {
    const x = this.plan?.loom.ball ?? 0;
    return [0, 1, 3].map((string) => ({ string, x, y: this.y(this.strings[string].c) + (string === 1 ? 3.5 * (this.plan?.unit ?? 1) : 0) + this.bow(string, 0) }));
  }

  /** The notes you held. They leave the horn on your line and stop at the end of their string, one behind the other. */
  over(plan: Plan, lip: number, now: number, piece: Piece): void {
    const u = plan.unit;
    const out: { at: Point; half: number; dyes: Dyes; turn: number }[] = [];
    for (const b of this.balls) {
      if (b.x === null) {
        const n = this.balls.filter((o) => o.place === b.place).indexOf(b);
        const riding = lip - (now - b.time) * plan.loom.run;
        const goal = plan.loom.rest + n * 1.75 * this.size;
        if (riding <= goal) b.x = goal;
        else out.push(this.shaped(b, riding));
      }
      if (b.x !== null) out.push(this.shaped(b, b.x));
    }
    const there = clamp(this.out.at, 0, 1);
    for (const b of out) piece({ x: b.at.x + 7 * u, y: b.at.y + 10 * u }, b.half * 1.05, b.turn, 1, b.dyes, { shade: 0.4, there });
    for (const b of out) piece(b.at, b.half, b.turn, 1, b.dyes, { there });
  }

  private shaped(b: Ball, x: number) {
    const pop = b.age > 0.7 ? 1 : 1 - Math.exp(-b.age * 9) * Math.cos(b.age * 22);
    const dyes: Dyes = Math.abs(b.c - b.place) < ON ? [TONE.gold, TONE.horn] : [TONE.pale, TONE.horn];
    return { at: { x, y: this.y(b.c) }, half: this.size * pop, dyes, turn: x * 0.02 };
  }

  /** The pointer runs over the strings like a finger. */
  brush(from: Point, to: Point, speed: number, plan: Plan): { hz: number; force: number; x: number }[] {
    const { ball } = plan.loom;
    if (to.x < ball + 20 || this.out.at < 0.9) return [];
    const rung: { hz: number; force: number; x: number }[] = [];
    this.strings.forEach((s, i) => {
      if (i === 2) return;
      const y = this.y(s.c);
      if ((from.y - y) * (to.y - y) >= 0) return;
      const force = 0.25 + 0.6 * Math.min(1, speed / 1800);
      Object.assign(s, { age: 0, force, at: (to.x - ball) / (plan.wide - ball) });
      rung.push({ hz: s.hz, force, x: to.x });
    });
    return rung;
  }
}
