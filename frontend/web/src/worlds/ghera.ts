/**
 * Ghera. A Kathak dancer seen from straight above: a circle of cloth with sixteen panels, one for every matra. Each matra turns her by
 * one panel, so a cycle is one full turn and on sam she faces you again.
 *
 * Nothing here is drawn frame by frame. Her body follows the tabla; the cloth follows her body, late, as cloth does. So a turn
 * winds its stripes into a spiral, speed lifts the hem, strokes run through it as waves, and when a tihai ends and she stops
 * dead on sam, the skirt goes on without her, wraps round and comes back.
 */

import type { Note } from "../engine/svara";
import type { Moment, Tap, World } from "../stage/stage";
import { ink, Paint } from "./gl";

type Inks = { floor: string; shade: string; one: string; two: string; hem: string; skin: string; hair: string; top: string; you: string };
const DAY: Inks[] = [
  { floor: "#ffb81c", shade: "#f29a00", one: "#e3123f", two: "#ff86ad", hem: "#5b0a3c", skin: "#7a3b22", hair: "#23101a", top: "#5b0a3c", you: "#ffffff" },
  { floor: "#ff7fa6", shade: "#f05f8c", one: "#00615c", two: "#8fe6cf", hem: "#ffd43a", skin: "#7a3b22", hair: "#23101a", top: "#ffd43a", you: "#ffffff" },
];
const NIGHT: Inks[] = [
  { floor: "#190b2e", shade: "#0e051d", one: "#ff2f63", two: "#ff96b8", hem: "#ffc931", skin: "#b06a45", hair: "#05020a", top: "#ffc931", you: "#7df0d0" },
  { floor: "#2b0820", shade: "#1a0413", one: "#ffb51f", two: "#ffe08a", hem: "#ff4d7d", skin: "#b06a45", hair: "#05020a", top: "#ff4d7d", you: "#7df0d0" },
];

const RINGS = 12;
const LIMBS = 10;

const VERTEX = `
const vec2 at[3] = vec2[3](vec2(-1., -1.), vec2(3., -1.), vec2(-1., 3.));
void main() { gl_Position = vec4(at[gl_VertexID], 0., 1.); }`;

const FRAGMENT = `
uniform vec2 size, middle;
uniform float unit;              // pixels in one unit: her skirt at rest is about one
uniform float turn[${RINGS}];    // how far each ring of the cloth has turned, waist to hem
uniform float hem;               // how far out the hem is
uniform float full;              // 0 hangs in folds, 1 flat out
uniform vec4 lobes;              // height, place, height, place of the waves that run round the hem
uniform vec4 limb[${LIMBS}];
uniform vec2 thick[${LIMBS}];
uniform vec4 step_[4];           // your steps: place, seconds ago, strength
uniform vec3 cFloor, cShade, cOne, cTwo, cHem, cSkin, cHair, cTop, cYou;
uniform float wash;              // the new floor runs out from under her on sam
uniform vec3 cOld;
out vec4 colour;
const float TAU = 6.2831853;

float edge(float d) { return clamp(.5 - d * unit, 0., 1.); }
float limbs(vec2 p, int a, int b) {
  float d = 1e5;
  for (int i = a; i < b; i++) {
    vec2 q = p - limb[i].xy, v = limb[i].zw - limb[i].xy;
    float h = clamp(dot(q, v) / max(dot(v, v), 1e-6), 0., 1.);
    float one = length(q - v * h) - mix(thick[i].x, thick[i].y, h), m = clamp(.5 + .5 * (d - one) / .03, 0., 1.);
    d = mix(d, one, m) - .03 * m * (1. - m);
  }
  return d;
}
float wave(float a, float r) {
  // cloth that is thrown out makes a few long waves; cloth that hangs makes one fold for every panel
  return r * r * (lobes.x * cos(3. * a - lobes.y) + lobes.z * cos(5. * a - lobes.w));
}
float turned(float r) {
  float x = clamp(r, 0., .999) * float(${RINGS - 1});
  int i = int(x);
  return mix(turn[i], turn[i + 1], fract(x));
}
float rim(float a) {
  float u = a - turn[${RINGS - 1}];
  return hem * (1. + .55 * wave(a, 1.) + mix(.085, .012, full) * cos(16. * u) * (1. - .3 * cos(32. * u)));
}

void main() {
  vec2 p = (vec2(gl_FragCoord.x, size.y - gl_FragCoord.y) - middle) / unit;
  vec3 c = mix(cOld, cFloor, edge(length(p) - wash));
  for (int i = 0; i < 4; i++) {
    if (step_[i].w <= 0.) continue;
    float ago = step_[i].z, x = length(p - step_[i].xy), front = .16 + 2.3 * ago, wide = .15 * exp(-ago / .16);
    c = mix(c, cYou, step(.006, wide) * edge(abs(x - front) - wide));
    c = mix(c, cYou, edge(x - .2 * exp(-ago / .13)));
  }
  // the hem rises as it opens, so its shadow slips away from it
  vec2 s = p - vec2(.05, .10) * (.5 + 1.8 * full);
  c = mix(c, cShade, edge(length(s) - rim(atan(s.x, -s.y))));
  float r = length(p), a = atan(p.x, -p.y), out_ = rim(a);
  if (r < out_ + .01) {
    float k = clamp(r / out_, 0., 1.);
    float u = (a - turned(k)) * 16. / TAU, in_ = abs(fract(u) - .5) * 2.;
    // a pleat has a face and a fold; opening the skirt shows more of the fold
    float fold = mix(.40, .52, full) * mix(.7, 1., k);
    float soft = 16. / TAU / max(r, .02) / unit * 2.;
    vec3 cloth = mix(cTwo, cOne, clamp((in_ - fold) / soft + .5, 0., 1.));
    // where a wave turns away from the light it is one step darker, and one flat edge says so
    float slope = wave(a + .10, k) - wave(a - .10, k);
    float turnedAway = clamp((slope * 9. - .55) / .06, 0., 1.);
    cloth = mix(cloth, cloth * mix(vec3(1.), cHem, .55), turnedAway * .8);
    float band = smoothstep(.0, 1., (k - .905) * hem * unit) * (1. - smoothstep(.0, 1., (k - .965) * hem * unit));
    cloth = mix(cloth, cHem, band);
    c = mix(c, cloth, edge(r - out_));
  }
  // arms throw a shadow on the cloth
  c = mix(c, c * .62, edge(limbs(p - vec2(.035, .07), 0, 7)) * step(r, out_));
  c = mix(c, cSkin, edge(limbs(p, 0, 6)));
  c = mix(c, cTop, edge(limbs(p, 6, 7)));
  c = mix(c, cHair, edge(limbs(p, 7, 9)));
  // jasmine round the knot of hair
  vec2 g = p - limb[9].xy;
  float around = atan(g.y, g.x) * 9. / TAU, bead = (fract(around) - .5) * TAU / 9. * thick[9].x;
  c = mix(c, vec3(1.), edge(length(vec2(bead, length(g) - thick[9].x)) - thick[9].y));
  colour = vec4(c, 1.);
}`;

type Point = readonly [number, number];
/** Where both hands are, seen from above, she looking down the screen: elbow, then hand; left, then right. */
type Pose = readonly [Point, Point, Point, Point];
const REST: Pose = [[-0.3, 0.1], [-0.12, 0.26], [0.3, 0.1], [0.12, 0.26]];
const POSES: readonly Pose[] = [
  [[-0.36, 0.0], [-0.72, 0.1], [0.3, 0.14], [0.08, 0.34]],
  [[-0.3, 0.14], [-0.08, 0.34], [0.36, 0.0], [0.72, 0.1]],
  [[-0.36, -0.05], [-0.68, -0.2], [0.36, -0.05], [0.68, -0.2]],
  [[-0.27, 0.16], [-0.02, 0.4], [0.27, 0.16], [0.02, 0.42]],
];
const SPIN: Pose = [[-0.38, 0.0], [-0.8, 0.04], [0.38, 0.0], [0.8, 0.04]];
/** Landed: one arm to you, the other far out behind. */
const SAM: Pose = [[-0.2, 0.3], [-0.1, 0.74], [0.38, -0.12], [0.74, -0.36]];

const TAU = Math.PI * 2;
const PANEL = TAU / 16;

export class Ghera implements World {
  private readonly paint: Paint;
  private w = 1;
  private h = 1;
  /** The sam that was last landed on, so that it isn't danced twice. */
  private done = Number.NEGATIVE_INFINITY;
  private readonly turn = new Float32Array(RINGS);
  private readonly speed = new Float32Array(RINGS);
  private hem = 1;
  private hemSpeed = 0;
  private readonly lobe = { a: 0, pa: 0, b: 0, pb: 0 };
  private arms: Pose = REST;
  private body = 0;
  private spun: { from: number; to: number; begin: number; land: number } | null = null;
  private steps: { x: number; y: number; time: number }[] = [];
  private struck = -99;
  private samAt = -99;
  private landedAt = -99;
  private vibhag = 0;
  private inks = -1;
  private set = 0;
  private was: Inks | null = null;
  private pose: Pose = REST;

  constructor(private readonly canvas: HTMLCanvasElement) {
    this.paint = new Paint(canvas, VERTEX, FRAGMENT);
  }

  resize(w: number, h: number): void {
    this.w = w;
    this.h = h;
    this.paint.gl.viewport(0, 0, w, h);
  }

  end(): void {
    this.paint.end();
  }

  private get unit(): number {
    return Math.min(this.w * 0.33, this.h * 0.24);
  }

  tap(tap: Tap): void {
    const x = (tap.x * this.w - this.w / 2) / this.unit;
    const y = (tap.y * this.h - this.h * 0.45) / this.unit;
    this.steps.unshift({ x, y, time: tap.time });
    this.steps.length = Math.min(4, this.steps.length);
    // your step shakes the cloth on your side
    this.lobe.a += 0.035;
    this.lobe.pa = 3 * Math.atan2(x, -y);
    this.hemSpeed += 0.5;
  }

  note(note: Note): void {
    if (note.what === "stroke") {
      this.struck = note.time;
      const [right, left, force] = note.with;
      if (left > 0) {
        this.lobe.b += 0.045 * force;
        this.hemSpeed += 0.9 * force;
      }
      if (right > 0) this.lobe.a += 0.022 * force;
    } else if (note.what === "matra") {
      const matra = note.with[0];
      this.vibhag = Math.floor(matra / 4);
      if (matra === 0) {
        this.samAt = note.time;
        this.set += 1;
      }
    } else if (note.what === "landed") {
      this.landedAt = note.time;
      if (this.spun) {
        this.done = this.spun.land;
        this.body = this.spun.to;
      }
      this.spun = null;
    }
  }

  /** Which way she faces. Panel by panel with the matras; three whole turns in a tihai; dead still when it lands. */
  private face(m: Moment): number {
    if (m.at === null) return this.body;
    if (m.landing && m.landing.land > this.done) {
      if (!this.spun) {
        const land = Math.round(m.landing.land / 16) * TAU;
        const from = this.body;
        let to = land;
        while (to < from + 2.6 * TAU) to += TAU;
        this.spun = { from, to, begin: m.landing.from, land: m.landing.land };
      }
      const share = Math.min(1, Math.max(0, (m.at - this.spun.begin) / (m.landing.land - this.spun.begin)));
      return this.spun.from + (this.spun.to - this.spun.from) * share;
    }
    const at = Math.max(0, m.at);
    const whole = Math.floor(at);
    // a step: the turn is quick, then she stands
    const part = 1 - (1 - Math.min(1, (at - whole) / 0.42)) ** 3;
    const goal = (whole - 1 + part) * PANEL;
    // after spins she is some whole turns further round
    return goal + Math.round((this.body - goal) / TAU) * TAU;
  }

  frame(m: Moment): void {
    const { turn, speed, lobe } = this;
    const waiting = m.phase === "waiting" || m.phase === "counting";
    this.body = m.still ? Math.round(this.face(m) / PANEL) * PANEL : this.face(m);
    if (waiting) this.body = Math.round(this.body / TAU) * TAU;

    // the cloth: rings that pull on their neighbours, driven at the waist
    const parts = 6;
    const dt = m.step / parts;
    for (let n = 0; n < parts; n++) {
      speed[0] = (this.body - turn[0]) / Math.max(dt, 1e-4);
      turn[0] = this.body;
      for (let i = 1; i < RINGS; i++) {
        const next = i < RINGS - 1 ? turn[i + 1] - turn[i] : 0;
        const pull = 1500 * (turn[i - 1] - turn[i] + next);
        speed[i] += (pull - 1.9 * speed[i]) * dt;
      }
      for (let i = 1; i < RINGS; i++) turn[i] += speed[i] * dt;
    }
    if (m.still) turn.fill(this.body);
    const spin = Math.abs(speed[RINGS - 1]);
    const out = 1 + 1.25 * (1 - Math.exp(-((spin / 5.2) ** 1.5)));
    this.hemSpeed += ((out - this.hem) * (out > this.hem ? 46 : 20) - 6.4 * this.hemSpeed) * m.step;
    this.hem = Math.max(0.9, this.hem + this.hemSpeed * m.step);
    if (m.still) this.hem = 1.25;
    const full = Math.min(1, Math.max(0, (this.hem - 0.98) / 1.05));
    const calm = Math.exp(-m.step / 0.5);
    lobe.a = Math.min(0.12, lobe.a * calm);
    lobe.b = Math.min(0.1, lobe.b * calm);
    lobe.pa += m.step * (3 * speed[RINGS - 1] * 0.72 + 2.2);
    lobe.pb += m.step * (5 * speed[RINGS - 1] * 0.72 - 3);

    // arms: a pose for every vibhag, open in a spin, and to you on sam
    const landed = m.time - this.landedAt < 1.6 * (m.matra ?? 0.6) || (m.at !== null && m.time - this.samAt < 0.9 * (m.matra ?? 0.6));
    const goal = waiting ? REST : landed ? SAM : m.landing ? SPIN : POSES[this.vibhag % POSES.length];
    const quick = m.still || (landed && this.pose !== goal) ? 1 : 1 - Math.exp(-m.step / 0.07);
    this.pose = goal;
    this.arms = this.arms.map((p, i) => [p[0] + (goal[i][0] - p[0]) * quick, p[1] + (goal[i][1] - p[1]) * quick] as const) as unknown as Pose;
    this.draw(m, full);
  }

  private draw(m: Moment, full: number): void {
    const { paint, lobe } = this;
    const { gl } = paint;
    const list = m.dark ? NIGHT : DAY;
    const inks = list[(this.set ? this.set - 1 : 0) % list.length];
    const key = (this.set % 100) * 2 + (m.dark ? 1 : 0);
    if (key !== this.inks) {
      this.inks = key;
      paint.set("cOld", ink((this.was ?? inks).floor));
      this.was = inks;
      for (const [name, k] of [["cFloor", "floor"], ["cShade", "shade"], ["cOne", "one"], ["cTwo", "two"], ["cHem", "hem"], ["cSkin", "skin"], ["cHair", "hair"], ["cTop", "top"], ["cYou", "you"]] as const)
        paint.set(name, ink(inks[k]));
      this.canvas.parentElement?.style.setProperty("--ink", m.dark ? inks.two : inks.hair);
      this.canvas.parentElement?.style.setProperty("--field", inks.floor);
    }
    const unit = this.unit;
    // on sam she comes nearer for a moment: the whole screen is cloth
    const share = (m.time - this.samAt) / (m.matra ?? 0.6);
    const near = m.still || share < 0 || share > 6 ? 0 : 0.5 * Math.exp(-share / 0.3);
    paint.set("size", [this.w, this.h]);
    paint.set("middle", [this.w / 2, this.h * 0.45]);
    paint.set("unit", unit * (1 + near));
    // the same angles, without the whole turns, or the shader runs out of digits
    const whole = Math.round(this.turn[0] / TAU) * TAU;
    paint.set("turn", this.turn.map((a) => a - whole));
    paint.set("hem", this.hem);
    paint.set("full", full);
    paint.set("lobes", m.still ? [0, 0, 0, 0] : [lobe.a, lobe.pa % TAU, lobe.b, lobe.pb % TAU]);
    paint.set("wash", m.still ? 99 : 1 + 14 * Math.max(0, m.time - this.samAt));
    const steps = new Float32Array(16);
    this.steps.forEach((s, i) => {
      const ago = m.time - s.time;
      if (ago < 1.2) steps.set([s.x, s.y, Math.max(0, m.still ? 0.02 : ago), 1], i * 4);
    });
    paint.set("step_", steps);
    this.limbs(m);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  private limbs(m: Moment): void {
    const [sin, cos] = [Math.sin(this.body), Math.cos(this.body)];
    // she looks down the screen when the body's angle is a whole turn
    const big = 1.22;
    const put = ([x, y]: Point): [number, number] => [big * (x * cos - y * sin), big * (x * sin + y * cos)];
    const nod = m.still ? 0 : 0.03 * Math.exp(-Math.max(0, m.time - this.struck) / 0.08);
    const [le, lh, re, rh] = this.arms;
    const bones: [Point, Point, number, number][] = [
      [[-0.17, 0.0], le, 0.078, 0.066], [le, lh, 0.064, 0.044], [lh, [lh[0] * 1.17, lh[1] * 1.17], 0.056, 0.022],
      [[0.17, 0.0], re, 0.078, 0.066], [re, rh, 0.064, 0.044], [rh, [rh[0] * 1.17, rh[1] * 1.17], 0.056, 0.022],
      [[-0.16, 0.0], [0.16, 0.0], 0.108, 0.108],
      [[0, 0.02 + nod], [0, 0.05 + nod], 0.125, 0.116], [[0, -0.13 + nod], [0, -0.15 + nod], 0.078, 0.076],
      [[0, -0.145 + nod], [0, -0.145 + nod], 0.098, 0.027],
    ];
    const at = new Float32Array(4 * LIMBS);
    const thick = new Float32Array(2 * LIMBS);
    bones.forEach(([a, b, ra, rb], i) => {
      at.set([...put(a), ...put(b)], i * 4);
      thick.set([ra * big, rb * big], i * 2);
    });
    this.paint.set("limb", at);
    this.paint.set("thick", thick);
  }
}
