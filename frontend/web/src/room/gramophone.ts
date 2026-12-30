/** Where the horn is, which way it looks, how far it is folded and how its pipe bends: open it is a horn, folded it is the mark. */

import { clamp, ease, mix, type Point, Spring } from "./hanging";
import { MARK } from "./horn";
import type { Lens, Plan } from "./plan";
import { STAND } from "./things";

/** When each part of the opening happens, in seconds. */
export const OPENING = { back: 1.5, fold: 1.45, folded: 2.35, sing: 2.45, note: 0.13, open: 4.15, end: 5.4 } as const;
/** How strong the perspective of the horn is: one over how far away the eye is, in horns. */
const DEPTH = 0.16;
/**
 * The last picture of the film, which is the first one of the page: how the horn is turned there, how far away the eye is, how long
 * the lens is in pixels of a film 1080 on its shorter side, and how far above the middle the horn is. film/puppet/scene.py has the
 * same numbers.
 */
export const JOIN = { at: 23.4, yaw: -0.12, pitch: 0.11, far: 1.6, lens: (40 / 36) * 1920, up: 0.03 } as const;
/** How much a film that fills the window is stretched. It is made twice: lying, and standing for phones. */
export const cover = (wide: number, high: number): number => (wide >= high ? Math.max(wide / 1920, high / 1080) : Math.max(wide / 1080, high / 1920));
const TAU = Math.PI * 2;
const away = (t: number) => 1 - (1 - clamp(t, 0, 1)) ** 4;
const slow = (t: number) => { const k = clamp(t, 0, 1); return k * k * k * (k * (6 * k - 15) + 10); };

export type Pose = {
  x: number; y: number; size: number; depth: number; flat: number; fold: number[]; turn: number[]; neck: number[]; wide: number[]; dot: number; foot: number;
  /** Where something going into the horn is lost to the eye: deep in it from the front, sooner when a petal is in the way. */
  mouth: Point;
};

export class Gramophone {
  /** Each petal's own movement. */
  readonly petals = Array.from({ length: 7 }, () => ({ at: 0, speed: 0 }));
  /** Its place among those of the plan: at home, aside for a voice, out of the way of a tune that is looked at, beside the drums, at the end of the strings. */
  goes: 0 | 1 | 2 | 3 | 4 = 0;
  /** It changes its place without travelling. */
  still = false;
  /** Where it is on its way there, and how fast each of the three moves. */
  private at: Lens | null = null;
  private going: Lens = { x: 0, y: 0, size: 0 };
  private room: Plan | null = null;
  /** How far to the side of its place at home the box is. */
  private readonly aside = new Spring(30, 10.5);
  private readonly look = { yaw: -0.3, pitch: 0.12, yawing: 0, pitching: 0 };

  /** A petal opens with its note. */
  sing(k: number, force: number): void {
    this.petals[k].speed += 13 * force;
  }

  /** A petal is held open for as long as this is called. */
  hold(k: number, force: number, dt: number): void {
    this.petals[k].speed += 190 * force * dt;
  }

  /** The petal under a spot, from the middle of the horn. */
  petal(dx: number, dy: number): number {
    const a = Math.atan2(-dy, dx) - (MARK.from + MARK.spread / 2);
    return ((Math.round((a / TAU) * 7 + 3) % 7) + 7) % 7;
  }

  home(f: Plan): Lens {
    // a room of another size is not something to travel through
    if (!this.at || this.room !== f) {
      this.room = f;
      this.at = { ...f.horn[this.goes] };
      this.going = { x: 0, y: 0, size: 0 };
      this.aside.at = f.box?.goes[this.goes] ?? 0;
      this.aside.speed = 0;
    }
    return this.at;
  }

  /** How far the box still has to come up, in pixels. */
  risen(t: number, { unit }: Plan): number {
    return 420 * unit * (1 - away((t - OPENING.open) / 0.9));
  }

  /** The middle of the box, if there is one. */
  box(t: number, f: Plan): Point | null {
    return f.box && { x: f.box.x + this.aside.at, y: f.box.y + this.risen(t, f) };
  }

  /** Where the girl stands: wherever the box goes, she goes too. */
  girl(t: number, f: Plan): Lens {
    return { x: f.girl.x + this.aside.at, y: f.girl.y + this.risen(t, f), size: f.girl.size };
  }

  /** Where the pipe ends: on the box, or outside the room. */
  private foot(t: number, f: Plan): Point {
    const box = this.box(t, f);
    if (box) return { x: box.x + STAND.foot[0] * f.unit, y: box.y + STAND.foot[1] * f.unit };
    const [now, home] = [this.home(f), f.horn[0]];
    return { x: f.pipe.x + now.x - home.x, y: f.pipe.y + now.y - home.y };
  }

  /** `at` is what it looks at, if anything. */
  move(dt: number, at: Point | null, f: Plan): void {
    for (const k of this.petals) {
      k.speed += (-210 * k.at - 11 * k.speed) * dt;
      k.at += k.speed * dt;
    }
    const here = this.home(f);
    const to = f.horn[this.goes];
    const over = f.box?.goes[this.goes] ?? 0;
    if (this.still) {
      Object.assign(here, to);
      this.aside.at = over;
    } else {
      this.aside.move(dt, over);
      for (const k of ["x", "y", "size"] as const) {
        this.going[k] += (30 * (to[k] - here[k]) - 10.5 * this.going[k]) * dt;
        here[k] += this.going[k] * dt;
      }
    }
    const { x, y } = here;
    const l = this.look;
    const near = at ? { x: (at.x - x) / f.wide, y: (at.y - y) / f.high } : null;
    const yaw = near ? clamp(near.x * 1.5, -0.62, 0.62) : -0.26;
    const pitch = near ? clamp(-near.y * 0.95, -0.42, 0.42) : 0.1;
    l.yawing += ((yaw - l.yaw) * 26 - l.yawing * 8.5) * dt;
    l.pitching += ((pitch - l.pitch) * 26 - l.pitching * 8.5) * dt;
    l.yaw += l.yawing * dt;
    l.pitch += l.pitching * dt;
  }

  /** Everything the shader needs, `t` seconds after the opening began. */
  pose(t: number, f: Plan): Pose {
    const { wide, high, first } = f;
    const home = this.home(f);
    const middle = { x: wide / 2, y: high * 0.47 };
    const mark = { x: middle.x - 178 * first, y: middle.y + 40 * first, size: 172 * first };
    const opening = t < OPENING.end;
    const back = opening ? slow(t / OPENING.back) : 1;
    const [a, b] = [OPENING.fold, OPENING.folded];
    const fold = Array.from({ length: 7 }, (_, k) => {
      if (!opening) return 0;
      const shut = ease((t - a - (6 - k) * 0.045) / (b - a - 0.27));
      return shut * (1 - ease((t - OPENING.open - k * 0.04) / 0.62));
    });
    const flat = opening ? ease((t - a) / (b - a)) * (1 - ease((t - OPENING.open) / 0.8)) : 0;
    const leave = opening ? ease((t - OPENING.open) / 0.9) : 1;
    const to = opening ? ease((t - a + 0.1) / (b - a)) : 0;
    // the eye goes straight back from where the film left it, so that size and perspective change together
    const film = cover(wide, high);
    const lens = JOIN.lens * film;
    const far = JOIN.far * (lens / (300 * first) / JOIN.far) ** back;
    const depth = mix(1 / far, DEPTH, back);
    const from = high / 2 - JOIN.up * (wide >= high ? 1080 : 1920) * film;
    const x = mix(mix(middle.x, mark.x, to), home.x, leave);
    const y = mix(mix(mix(from, middle.y, back), mark.y, to), home.y, leave);
    const size = mix(mix(lens / far, mark.size, to), home.size, leave);
    const yaw = mix(JOIN.yaw, this.look.yaw, back) * (1 - flat);
    const pitch = mix(JOIN.pitch, this.look.pitch, back) * (1 - flat);
    const [cy, sy, cp, sp] = [Math.cos(yaw), Math.sin(yaw), Math.cos(pitch), Math.sin(pitch)];
    // columns: where the horn's right, up and front point
    const turn = [cy, sy * sp, -sy * cp, 0, cp, sp, sy, -cy * sp, cy * cp];
    const behind = (z: number) => [turn[6] * z, turn[7] * z, turn[8] * z];
    // the eye sees far things nearer the middle; the foot has to stand on the box all the same
    const deep = -0.9;
    const near = 1 - deep * depth;
    const end = this.foot(opening ? t : OPENING.end + 9, f);
    const foot = [((end.x - x) / size) * near, ((y - end.y) / size) * near, deep];
    const deepest = behind(mix(-0.95, -0.3, clamp(Math.hypot(yaw, pitch) / 0.62, 0, 1)));
    const seen = size / (1 - deepest[2] * depth);
    const mouth = { x: x + deepest[0] * seen, y: y - deepest[1] * seen };
    // it leaves the horn to the right, whichever way that looks: under it stands the girl
    const back_ = behind(-2.05);
    const pipe = [behind(-1.1), f.box ? [mix(Math.max(back_[0], 0.42), back_[0], flat), back_[1], back_[2]] : back_, [foot[0] + 0.16, foot[1] + 1.05, deep - 0.25], foot];
    return {
      x, y, size, depth, flat, fold, turn, mouth, foot: 0.75 * (1 - flat), dot: mix(0.075, MARK.dot, flat),
      neck: pipe.flatMap((p, i) => p.map((v, c) => mix(v, MARK.neck[i][c], flat))),
      wide: MARK.wide.map((w, i) => mix(i ? 0.088 : 0.062, w, flat)),
    };
  }
}
