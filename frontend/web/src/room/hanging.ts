/** The things on threads: how they are hung, how they swing, and what happens when somebody brushes past. */

import type { Voice } from "./strings";
import type { Plan } from "./plan";
import { type Bead, PICTURES, WAYS, type Way } from "./things";
import { type Tone, TONES } from "./tones";

export type Point = { x: number; y: number };
export type Dyes = readonly [number, number];

export const TONE = Object.fromEntries(TONES.map((t, i) => [t, i])) as Record<Tone, number>;
export const mix = (a: number, b: number, t: number): number => a + (b - a) * t;
export const clamp = (v: number, low: number, high: number): number => Math.min(high, Math.max(low, v));
export const ease = (t: number): number => {
  const x = clamp(t, 0, 1);
  return x * x * (3 - 2 * x);
};

/** A small weight on a spring. */
export class Spring {
  at = 0;
  speed = 0;
  constructor(private readonly stiff: number, private readonly slow: number) {}
  move(dt: number, to = 0): void {
    this.speed += (this.stiff * (to - this.at) - this.slow * this.speed) * dt;
    this.at += this.speed * dt;
  }
}

/** What a brush did, so that the room can sound it. */
export type Rung = { voice: Voice; step: number; force: number; x: number };

/** A weight on a thread, and what else sits on that thread. */
export class Hanging {
  way: Way | null = null;
  picture = 1;
  half = 20;
  tie: readonly [number, number] = [0, -0.9];
  lean = 0;
  dyes: Dyes = [0, 0];
  step = 0;
  voice: Voice = "bell";
  beads: { at: number; half: number; dyes: Dyes; step: number }[] = [];
  /** Where its nail is before anybody pulls. */
  home = 0;
  /** The nail, and the length of thread down to where it is tied. */
  nail: Point = { x: 0, y: 0 };
  long = 100;

  /** The thread's swing, the thing's own swing, and how far it is pulled down; each with its speed. */
  swing = 0;
  swinging = 0;
  turn = 0;
  turning = 0;
  drop = 0;
  dropping = 0;
  /** How much of it is there: the drums leave their thread when they come close. */
  there = 1;
  /** Pulled up out of sight. */
  up = false;
  /** Seconds until it moves at all: things come and go one after the other. */
  waits = 0;
  /** The string's own shake: how wide, since when, where it was touched. */
  private shake = 0;
  private shaken = 0;
  private touched = 0.5;
  private inside = false;

  /** Where the thread ends. */
  get end(): Point {
    const long = this.long + this.drop;
    return { x: this.nail.x + Math.sin(this.swing) * long, y: this.nail.y + Math.cos(this.swing) * long };
  }

  get middle(): Point {
    const end = this.end;
    const tie = this.turned(this.tie[0], this.tie[1]);
    return { x: end.x - tie.x, y: end.y - tie.y };
  }

  /** How it is turned on the screen. */
  get angle(): number {
    return this.lean - this.turn;
  }

  /** A place on the thing, as it hangs now. */
  on(x: number, y: number): Point {
    const c = this.middle;
    const p = this.turned(x, y);
    return { x: c.x + p.x, y: c.y + p.y };
  }

  private turned(x: number, y: number): Point {
    const [c, s] = [Math.cos(this.angle) * this.half, Math.sin(this.angle) * this.half];
    return { x: c * x - s * y, y: s * x + c * y };
  }

  get hidden(): boolean {
    return this.middle.y < -this.half * 1.4;
  }

  move(dt: number, unit: number, pointer: (Point & { speed: number }) | null): void {
    if (this.waits > 0) {
      this.waits -= dt;
      return;
    }
    // somebody wants to press it: it holds still
    const c = pointer && this.way ? this.middle : null;
    const wanted = pointer && c && pointer.speed < 260 && Math.hypot(pointer.x - c.x, pointer.y - c.y) < this.half * 1.3;
    this.swinging += (-((3900 * unit) / this.long) * Math.sin(this.swing) - (wanted ? 5 : 0.55) * this.swinging) * dt;
    // a thread doesn't swing over its own nail
    const over = Math.abs(this.swing) - 0.85;
    if (over > 0) this.swinging -= Math.sign(this.swing) * (420 * over + 10 * Math.abs(this.swinging)) * dt;
    this.swing += this.swinging * dt;
    this.turning += (-(this.way ? 70 : 160) * (this.turn - this.swing * 1.25) - (wanted ? 9 : 1.9) * this.turning) * dt;
    this.turn += this.turning * dt;
    const rest = this.up ? -(this.long + this.half * 2.6) : 0;
    const pull = this.up ? 46 : 190;
    this.dropping += (-pull * (this.drop - rest) - (this.up ? 13 : 9) * this.dropping) * dt;
    this.drop += this.dropping * dt;
  }

  pluck(at: number, force: number, way: number, unit: number, now: number): void {
    this.shake = Math.max(Math.abs(this.shake) * Math.exp((this.shaken - now) * 3.4), (3 + 11 * force) * unit) * (way || 1);
    this.shaken = now;
    this.touched = clamp(at, 0.08, 0.92);
    this.swinging += way * 0.1 * force;
  }

  push(by: number): void {
    this.swinging += by * (this.way ? 1.5 : 2.6);
    this.turning += by * 2.2;
  }

  /** The rope was pulled along: the nail moves, and what hangs on it is left behind a little. */
  pulled(x: number, y: number, jerk: number, dt: number): void {
    this.nail.x = x;
    this.nail.y = y;
    // threads this short would whip over the rope: they feel an eighth of it
    this.swinging -= (jerk / this.long) * Math.cos(this.swing) * 0.13 * dt;
  }

  /** The pointer went from one place to another. */
  brush(from: Point, to: Point, speed: number, vx: number, unit: number, now: number): Rung[] {
    const out: Rung[] = [];
    const end = this.end;
    const at = (p: Point) => (p.y - this.nail.y) / (end.y - this.nail.y);
    const side = (p: Point) => p.x - mix(this.nail.x, end.x, at(p));
    const t = at(to);
    if (side(from) * side(to) < 0 && t > 0 && t < 1) {
      const force = Math.min(1, speed / 1800);
      this.pluck(t, force, Math.sign(vx), unit, now);
      out.push({ voice: "pluck", step: this.step, force: 0.2 + 0.6 * force, x: to.x });
    }
    const c = this.middle;
    const inside = Math.hypot(to.x - c.x, to.y - c.y) < this.half * 0.72;
    if (inside && !this.inside && speed > 60) {
      const by = clamp(vx / 1500, -1, 1);
      this.push(by);
      out.push({ voice: this.way ? this.voice : "bell", step: this.step, force: 0.25 + 0.5 * Math.abs(by), x: c.x });
    }
    this.inside = inside;
    return out;
  }

  leave(): void {
    this.inside = false;
  }

  /** The thread as it is now: straight, or shaking from where it was touched. */
  thread(now: number): Point[] {
    const end = this.end;
    const parts = 36;
    const since = now - this.shaken;
    const wide = Math.abs(this.shake) * Math.exp(-since * 3.4);
    const out: Point[] = [];
    for (let i = 0; i <= parts; i++) {
      const s = i / parts;
      let off = 0;
      if (wide > 0.05) {
        // the first three movements of a plucked string, each slowed from what no screen can show to what an eye enjoys
        for (let m = 1; m <= 3; m++) {
          const turn = Math.cos(m * Math.PI * 15 * since) * Math.exp(-since * (m - 1) * 3);
          off += (Math.sin(m * Math.PI * this.touched) / m) * Math.sin(m * Math.PI * s) * turn;
        }
        off *= wide * Math.sign(this.shake);
      }
      out.push({ x: mix(this.nail.x, end.x, s) + off, y: mix(this.nail.y, end.y, s) });
    }
    return out;
  }

  /** The same thing in a room of another size goes on moving as it did. */
  take(before: Hanging | undefined): this {
    if (before) {
      const { swing, swinging, turn, turning, drop, dropping, up, waits } = before;
      Object.assign(this, { swing, swinging, turn, turning, drop, dropping, up, waits });
    }
    return this;
  }
}

/** Hangs everything where the plan says. */
export function hang(plan: Plan, before: readonly Hanging[]): Hanging[] {
  const dyes = (b: Pick<Bead, "dyes">): Dyes => [TONE[b.dyes[0]], TONE[b.dyes[1]]];
  const make = (i: number, x: number, y: number, nail: number, part: Partial<Hanging>): Hanging =>
    Object.assign(new Hanging(), { nail: { x, y: nail }, home: x, long: y - nail }, part).take(before[i]);
  const ways = WAYS.map((way, i) => {
    const { x, y: middle, half, nail } = plan.ways[i];
    const [tx, ty] = way.tie;
    const [c, s] = [Math.cos(way.lean) * half, Math.sin(way.lean) * half];
    const y = middle + s * tx + c * ty;
    return make(i, x + c * tx - s * ty, y, nail, {
      way, picture: PICTURES.indexOf(way.picture), half, tie: way.tie, lean: way.lean, dyes: [TONE.horn, TONE.gold], step: way.step, voice: way.voice,
      beads: plan.beads.filter((b) => b.on === way.id).map((b) => ({ at: (b.y - nail) / (y - nail), half: b.half, dyes: dyes(b), step: b.step })),
    });
  });
  const loose = plan.beads.filter((b) => !b.on).map((b, i) =>
    make(WAYS.length + i, b.x, b.y - b.half * 0.9, b.nail, { half: b.half, dyes: dyes(b), step: b.step, lean: ((i * 1.7) % 1.2) - 0.6 }));
  return [...ways, ...loose];
}
