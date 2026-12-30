/** Where a voice's line of wool lies on the screen, and how it gets from one place to another. */

import { clamp, mix, type Point } from "./hanging";
import type { Plan } from "./plan";
import type { HeldNote, Moment, Yarn } from "./yarn";

/** A pause longer than this cuts the wool. A consonant is a hundredth of that. */
const GAP = 0.09;
const CRUMB = 0.07;

export type Spot = Point & { t: number; loud: number };
export type Laid = { strands: Spot[][]; beads: (Point & { half: number; note: HeldNote; age: number })[]; thick: number };

/** 0 running out of the horn, 1 laid out to be looked at, 2 hanging by the gramophone. */
export type Place = 0 | 1 | 2;

export class VoiceLine {
  private at: number;
  private speed = 0;
  goes: Place;
  /** What is seen of the pitch while it runs: the middle in cents, and pixels to a cent. */
  private middle: number | null = null;
  private scale = 0.16;
  /** How high each pitch lies and how fast the line runs, when something else decides it: the strings of a tanpura. */
  axis: ((c: number) => number) | null = null;
  speeds: number | null = null;
  /** Where it ends, in pixels from the left, instead of leaving the room. */
  ends = Number.NEGATIVE_INFINITY;
  /** Between which heights it has been: in what is still in the room, and altogether. */
  private near: [number, number] | null = null;
  private whole: [number, number] = [0, 0];

  constructor(readonly yarn: Yarn, place: Place) {
    this.at = place;
    this.goes = place;
  }

  /** Once a frame, before it moves. */
  look(now: number, f: Plan): void {
    if (this.axis) return;
    if (this.at < 0.98) this.near = this.yarn.reach(now - f.wide / (f.run));
    this.whole = this.yarn.reach() ?? [0, 0];
  }

  move(dt: number): void {
    this.speed += (42 * (this.goes - this.at) - 12.5 * this.speed) * dt;
    this.at += this.speed * dt;
    if (!this.near) return;
    const [low, high] = this.near;
    const want = (low + high) / 2;
    if (this.middle === null) this.middle = want;
    // the picture makes room for a wide phrase, and never jumps
    this.middle += clamp(want - this.middle, -900 * dt, 900 * dt) * 0.9;
    const scale = Math.min(0.19, 330 / Math.max(400, high - low));
    this.scale += (scale - this.scale) * Math.min(1, dt * 3);
  }

  private high(c: number, f: Plan): number {
    return f.voice - (c - (this.middle ?? c)) * this.scale * f.unit;
  }

  private fit(place: 1 | 2, f: Plan) {
    const l = place === 1 ? f.shown : f.kept;
    const [low, high] = this.whole;
    const span = Math.max(place === 1 ? 420 : 200, high - low);
    const [from, to] = [this.yarn.from, Math.max(this.yarn.from + 0.5, this.yarn.to)];
    return (t: number, c: number): Point => ({
      x: mix(l.from, l.to, (t - from) / (to - from)),
      y: l.y - l.high * ((c - (low + high) / 2) / span),
    });
  }

  /** Where each moment lies. `lip` is where the wool leaves the horn. */
  lay(now: number, lip: number, f: Plan): Laid {
    const { at, yarn } = this;
    const { axis } = this;
    const fast = this.speeds ?? f.run;
    const run = (t: number, c: number): Point => ({ x: lip - (now - t) * fast, y: axis ? axis(c) : this.high(c, f) });
    const [shown, kept] = [this.fit(1, f), this.fit(2, f)];
    const spot = (t: number, c: number): Point => {
      const k = clamp(at, 0, 2);
      if (k === 0) return run(t, c);
      const [a, b, m] = k < 1 ? [run(t, c), shown(t, c), k] : [shown(t, c), kept(t, c), k - 1];
      return { x: mix(a.x, b.x, m), y: mix(a.y, b.y, m) };
    };
    const strands: Spot[][] = [];
    const first = at < 0.02 ? now - Math.min(f.wide, lip - this.ends) / fast - (this.axis ? 0 : 0.2) : Number.NEGATIVE_INFINITY;
    const list: readonly Moment[] = yarn.moments;
    const every = Math.max(1, Math.round(list.length / 700));
    let last = Number.NEGATIVE_INFINITY;
    for (let i = 0; i < list.length; i += every) {
      const { t, c, loud } = list[i];
      if (c === null || t < first) continue;
      if (t - last > GAP + every * 0.01) strands.push([]);
      strands[strands.length - 1].push({ ...spot(t, c), t, loud });
      last = t;
    }
    // less than a blink of a voice, and no note in it, is a click or a breath
    const crumb = (s: Spot[]) =>
      s[s.length - 1].t - s[0].t < CRUMB && now - s[s.length - 1].t > 0.12 && !yarn.held.some((h) => h.from < s[s.length - 1].t && h.to > s[0].t);
    const whole = strands.filter((s) => s.length > 1 && !crumb(s));
    for (const s of whole) soften(s);
    const thick = at <= 1 ? f.shown.thick : mix(f.shown.thick, f.kept.thick, at - 1);
    const size = thick * (at <= 1 ? 2 : mix(2, 1.75, at - 1));
    const beads = yarn.held
      .filter((h) => h.to > first)
      .map((h) => ({ ...spot((h.from + h.to) / 2, h.c), half: size * (0.85 + 0.35 * Math.min(1, h.to - h.from)), note: h, age: now - h.from }));
    return { strands: whole, beads, thick };
  }

  /** Where the beads will be once the line has come to rest, and where there is room for each name: over it, under it, or nowhere. */
  names(f: Plan): (Point & { note: HeldNote; side: "over" | "under" | "none" })[] {
    this.look(0, f);
    const to = this.fit(1, f);
    const beads = this.yarn.held.map((note) => ({ ...to((note.from + note.to) / 2, note.c), note }));
    const [wide, high] = [f.kind === "phone" ? 34 : 46 * f.unit + 6, f.kind === "phone" ? 26 : 38 * f.unit];
    const taken: Point[] = [];
    const free = (x: number, y: number) => {
      const ok = !taken.some((t) => Math.abs(t.x - x) < wide && Math.abs(t.y - y) < high)
        && !beads.some((b) => Math.abs(b.x - x) < wide * 0.6 && Math.abs(b.y - y) < high * 0.6);
      if (ok) taken.push({ x, y });
      return ok;
    };
    // the longest notes choose first
    const sides = new Map<HeldNote, "over" | "under" | "none">();
    const off = f.shown.thick * 2 + high * 0.75;
    for (const b of [...beads].sort((a, c) => c.note.to - c.note.from - (a.note.to - a.note.from)))
      sides.set(b.note, free(b.x, b.y - off) ? "over" : free(b.x, b.y + off) ? "under" : "none");
    return beads.map((b) => ({ ...b, side: sides.get(b.note) ?? "none" }));
  }
}

/** Wool doesn't bend like wire. */
function soften(s: Spot[]): void {
  for (let turn = 0; turn < 2; turn++) {
    let before = s[0].y;
    for (let i = 1; i < s.length - 1; i++) {
      const y = s[i].y;
      s[i].y = (before + 2 * y + s[i + 1].y) / 4;
      before = y;
    }
  }
}
