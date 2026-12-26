/**
 * Under the skin. You are inside the drum, looking up. Light falls through two skins, and on the other side somebody is playing:
 * you see the shadows of their hands. A hand that is far off is large and soft; it sharpens as it comes down, and touches in one
 * frame. So every stroke can be seen coming, as you would see it sitting opposite a player.
 *
 * Your own finger is a shadow too, in another ink. Where the skin is struck the light breaks through. On sam both hands come
 * down together and there is only light.
 */

import { type Bol, HANDS, type LeftHand, type RightHand, SPELLINGS } from "../bols";
import type { Note } from "../engine/svara";
import type { Moment, Tap, World } from "../stage/stage";
import { ink, Paint } from "./gl";

const DAY = { out: "#1d1bd1", skin: "#e4f04f", paste: "#b9c62f", hand: "#1d1bd1", you: "#ff4a26", light: "#ffffff" };
const NIGHT = { out: "#0a0716", skin: "#ff5b6e", paste: "#b92f57", hand: "#1a0626", you: "#ffd640", light: "#fff3dd" };

const HAND = 13; // capsules in a hand
const HITS = 6;

const VERTEX = `
const vec2 at[3] = vec2[3](vec2(-1., -1.), vec2(3., -1.), vec2(-1., 3.));
void main() { gl_Position = vec4(at[gl_VertexID], 0., 1.); }`;

const FRAGMENT = `
uniform vec2 size;
uniform vec4 drum[2];             // middle, radius, how far the light has flooded out
uniform vec3 paste[2];            // the black at the middle of a real tabla: place and radius, as shares of the skin
uniform vec4 bone[${2 * HAND}];   // from, to
uniform vec4 flesh[${2 * HAND}];  // radius at both ends, blur at both ends
uniform vec2 dark;                // how dark each hand is
uniform vec4 hit[${2 * HITS}];    // place, seconds ago, strength
uniform vec4 finger[2];           // yours: place, height, darkness
uniform vec3 cOut, cSkin, cPaste, cHand, cYou, cLight;
out vec4 colour;

float edge(float d, float soft) { return clamp(.5 - d / soft, 0., 1.); }

// how much light a hand keeps away: its bones are joined like flesh, and each part is as soft as it is far away
float shade(vec2 p, int from, float r) {
  float d = 1e5, soft = 0., all = 1e-5;
  for (int i = from; i < from + ${HAND}; i++) {
    vec2 a = bone[i].xy, b = bone[i].zw - a, q = p - a;
    float h = clamp(dot(q, b) / max(dot(b, b), 1e-6), 0., 1.);
    float one = length(q - b * h) - mix(flesh[i].x, flesh[i].y, h);
    float k = .085 * r, m = clamp(.5 + .5 * (d - one) / k, 0., 1.);
    d = mix(d, one, m) - k * m * (1. - m);
    float near = exp(-max(one, 0.) / (.09 * r));
    soft += near * mix(flesh[i].z, flesh[i].w, h);
    all += near;
  }
  float s = max(1.5, soft / all);
  return smoothstep(1., 0., .5 + d / s);
}

void main() {
  vec2 p = vec2(gl_FragCoord.x, size.y - gl_FragCoord.y);
  vec3 c = cOut;
  float open_[2] = float[2](0., 0.);
  for (int d = 0; d < 2; d++) {
    vec2 q = p - drum[d].xy;
    float r = drum[d].z * (1. + drum[d].w), far = length(q);
    if (far > r + 1.) continue;
    float own = drum[d].z;
    // where the skin was struck, light breaks through and closes again; the wave runs out to the rim and back
    float ring = 0., burst = 0.;
    for (int i = d * ${HITS}; i < (d + 1) * ${HITS}; i++) {
      float ago = hit[i].z, s = hit[i].w;
      if (s <= 0.) continue;
      float x = length(p - hit[i].xy);
      burst = max(burst, edge(x - own * s * max(0., .62 * exp(-ago / .085) + .10 * exp(-ago / .3) - .025), 1.5));
      float wide = own * .075 * s * exp(-ago / .17);
      ring = max(ring, edge(abs(x - own * (.3 + 4.6 * ago)) - wide, 1.5) * step(own * .006, wide));
    }
    vec3 skin = cSkin;
    skin = mix(skin, cPaste, edge(length(q / own - paste[d].xy) - paste[d].z, 2.5 / own));
    skin = mix(skin, cLight, .8 * ring);
    skin = mix(skin, cLight, max(burst, clamp(drum[d].w * 2.2, 0., 1.)));
    vec4 f = finger[d];
    if (f.w > 0.) {
      vec2 g = p - f.xy;
      float tip = .19 * own * (1. + .3 * f.z), y = clamp(g.y, 0., 4. * own);
      float body = length(vec2(g.x - y * .16, g.y - y)) - tip * (1. + .32 * smoothstep(0., 1.5, y / own) - .06 * smoothstep(.12, .3, y / own) * smoothstep(.62, .3, y / own));
      float s = max(1.5, own * .34 * f.z);
      skin = mix(skin, cYou * mix(vec3(1.), skin, .25), f.w * smoothstep(1., 0., .5 + body / s));
    }
    float in_ = edge(far - r, 1.5);
    c = mix(c, skin, in_);
    open_[d] = in_;
  }
  // a shadow falls on its own skin; when the light has flooded out, on everything
  for (int d = 0; d < 2; d++)
    if (dark[d] > 0. && open_[d] > 0.) c = mix(c, cHand, open_[d] * dark[d] * shade(p, d * ${HAND}, drum[d].z));
  colour = vec4(c, 1.);
}`;

type Point = readonly [number, number];
type Pose = { /** Where the striking finger lands: across the hand, and along it away from the wrist, as shares of the skin. */ at: Point; fingers: readonly number[]; /** How the hand is turned. */ turn: number };

// thumb, index, middle, ring, little: which of them come down (1), rest close (0.5) or stay up (0)
const RIGHT: Record<RightHand, Pose> = {
  na: { at: [0.28, 0.82], fingers: [0, 1, 0.1, 0.55, 0.1], turn: 0.12 },
  tin: { at: [0.2, 0.54], fingers: [0, 1, 0.05, 0.4, 0.1], turn: 0.02 },
  tun: { at: [0.04, 0.12], fingers: [0, 1, 0, 0, 0], turn: -0.1 },
  te: { at: [0.12, 0.2], fingers: [0, 0.1, 1, 1, 0.8], turn: 0.14 },
  re: { at: [0.1, 0.1], fingers: [0, 1, 0.1, 0, 0], turn: -0.16 },
};
const LEFT: Record<LeftHand, Pose> = {
  ge: { at: [-0.04, 0.5], fingers: [0, 0.75, 1, 0.75, 0], turn: 0 },
  ka: { at: [0, 0.62], fingers: [0.6, 1, 1, 1, 1], turn: 0.08 },
};
/** An open hand seen from above, fingers up, in units of its own palm: knuckle, tip, thickness. */
const FINGERS: readonly { knuckle: Point; tip: Point; thick: number }[] = [
  { knuckle: [-0.4, -0.86], tip: [-0.92, -0.24], thick: 0.19 },
  { knuckle: [-0.38, -0.14], tip: [-0.47, 0.68], thick: 0.158 },
  { knuckle: [-0.1, -0.06], tip: [-0.12, 0.86], thick: 0.164 },
  { knuckle: [0.18, -0.1], tip: [0.21, 0.76], thick: 0.156 },
  { knuckle: [0.42, -0.24], tip: [0.51, 0.44], thick: 0.132 },
];

const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const ease = (t: number) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));

type Side = {
  pose: Pose;
  from: Pose;
  /** When it last struck, in seconds. */
  struck: number;
  /** How high the hand is: 0 on the skin, 1 far off. */
  height: number;
  here: number;
};

export class Skin implements World {
  private readonly paint: Paint;
  private w = 1;
  private h = 1;
  private drums = new Float32Array(8);
  private readonly bones = new Float32Array(8 * HAND);
  private readonly flesh = new Float32Array(8 * HAND);
  private readonly hits: { x: number; y: number; time: number; force: number }[][] = [[], []];
  private readonly sides: [Side, Side] = [
    { pose: LEFT.ge, from: LEFT.ge, struck: -99, height: 1, here: 0 },
    { pose: RIGHT.na, from: RIGHT.na, struck: -99, height: 1, here: 0 },
  ];
  private finger = { x: 0, y: 0, drum: 1, time: -99 };
  private flood = -99;
  private inks: typeof DAY | null = null;
  private beat = 0.6;

  constructor(private readonly canvas: HTMLCanvasElement) {
    this.paint = new Paint(canvas, VERTEX, FRAGMENT);
  }

  resize(w: number, h: number): void {
    this.w = w;
    this.h = h;
    this.paint.gl.viewport(0, 0, w, h);
    const tall = h > w * 1.05;
    // the big bass skin and the small one, as they stand before a player; the phone looks at them upright
    this.drums = tall
      ? new Float32Array([w * 0.41, h * 0.245, Math.min(w * 0.5, h * 0.235), 0, w * 0.585, h * 0.665, Math.min(w * 0.43, h * 0.2), 0])
      : new Float32Array([w * 0.3, h * 0.45, Math.min(h * 0.42, w * 0.25), 0, w * 0.715, h * 0.5, Math.min(h * 0.345, w * 0.2), 0]);
  }

  end(): void {
    this.paint.end();
  }

  tap(tap: Tap): void {
    const x = tap.x * this.w;
    const y = tap.y * this.h;
    const far = [0, 1].map((d) => Math.hypot(x - this.drums[d * 4], y - this.drums[d * 4 + 1]) / this.drums[d * 4 + 2]);
    const drum = far[0] < far[1] ? 0 : 1;
    // a finger beside the skins still lands on the nearest one
    const pull = Math.min(1, 0.82 / Math.max(0.01, far[drum]));
    const [cx, cy] = [this.drums[drum * 4], this.drums[drum * 4 + 1]];
    this.finger = { x: cx + (x - cx) * pull, y: cy + (y - cy) * pull, drum, time: tap.time };
    this.hit(drum, this.finger.x, this.finger.y, tap.time, 0.62);
  }

  private hit(drum: number, x: number, y: number, time: number, force: number): void {
    this.hits[drum].unshift({ x, y, time, force });
    this.hits[drum].length = Math.min(this.hits[drum].length, HITS);
  }

  note(note: Note): void {
    if (note.what === "matra" && note.with[3] > 0) this.beat = 60 / note.with[3];
    if ((note.what === "matra" && note.with[0] === 0) || note.what === "landed") this.flood = note.time;
    if (note.what !== "stroke") return;
    const bol = SPELLINGS[note.with[3]] ?? "Dha";
    const hands = HANDS[bol];
    // the engine knows best which hand really struck
    if (note.with[0] > 0 && hands.right) this.land(1, RIGHT[hands.right], note.time, note.with[2]);
    if (note.with[1] > 0 && hands.left) this.land(0, LEFT[hands.left], note.time, note.with[2]);
  }

  private land(side: 0 | 1, pose: Pose, time: number, force: number): void {
    const s = this.sides[side];
    s.pose = pose;
    s.from = pose;
    s.struck = time;
    const [x, y, r] = this.drums.subarray(side * 4, side * 4 + 3);
    const [dx, dy] = this.spot(side, pose.at);
    this.hit(side, x + dx * r, y + dy * r, time, Math.min(1, force * 1.15));
  }

  /** The way the fingers point. The player sits across from you: the hands come from the top and the far side. */
  private angle(side: 0 | 1): number {
    const tall = this.h > this.w * 1.05;
    const [x, y] = side ? (tall ? [-0.86, 0.5] : [-0.42, 0.9]) : tall ? [0.42, 0.9] : [0.3, 0.95];
    return Math.atan2(x, -y);
  }

  /** A place in the hand's own terms, turned the way the hand points. */
  private spot(side: 0 | 1, [across, along]: Point): [number, number] {
    const a = this.angle(side);
    const x = across * (side ? -1 : 1);
    return [x * Math.cos(a) + along * Math.sin(a), x * Math.sin(a) - along * Math.cos(a)];
  }

  /** Puts the thirteen bones of a hand where they are now. `down` is the height of each finger. */
  private hand(side: 0 | 1, at: Point, turn: number, lift: number, down: number[]): void {
    const [cx, cy, r] = this.drums.subarray(side * 4, side * 4 + 3);
    // the light is above the middle of the skin, so a hand that is higher throws a larger shadow, further out
    const big = r * (side ? 0.74 : 0.66) * (1 + 0.3 * lift);
    const angle = this.angle(side) + turn * (side ? -1 : 1);
    const [ax, ay] = this.spot(side, at);
    const [sin, cos] = [Math.sin(angle), Math.cos(angle)];
    const flip = side ? -1 : 1;
    // the tip of the index or middle finger is what must land on the spot
    const lead = side ? FINGERS[1].tip : FINGERS[2].tip;
    const put = (p: Point): [number, number] => {
      const x = (p[0] - lead[0]) * flip * big;
      const y = -(p[1] - lead[1]) * big;
      return [cx + ax * r * (1 + 0.16 * lift) + x * cos - y * sin, cy + ay * r * (1 + 0.16 * lift) + x * sin + y * cos];
    };
    let i = side * HAND;
    const bone = (a: Point, b: Point, ra: number, rb: number, ha: number, hb: number) => {
      this.bones.set([...put(a), ...put(b)], i * 4);
      this.flesh.set([ra * big, rb * big, r * (0.004 + 0.5 * ha), r * (0.004 + 0.5 * hb)], i * 4);
      i++;
    };
    const palm = 0.03 + 0.97 * lift;
    bone([-0.24, -0.36], [-0.16, -0.98], 0.3, 0.32, palm, palm);
    bone([0.24, -0.42], [0.14, -1.0], 0.31, 0.31, palm, palm);
    bone([-0.02, -1.2], [-0.02, -4.2], 0.34, 0.46, palm + 0.1, palm + 0.6);
    FINGERS.forEach((f, k) => {
      const up = down[k];
      // a lifted finger is bent, so its shadow is shorter
      const short = 1 - 0.26 * Math.min(1, up);
      const tip: Point = [mix(f.knuckle[0], f.tip[0], short), mix(f.knuckle[1], f.tip[1], short)];
      const joint: Point = [mix(f.knuckle[0], tip[0], 0.52), mix(f.knuckle[1], tip[1], 0.52)];
      const middle = (palm + up) / 2;
      bone(f.knuckle, joint, f.thick * 1.08, f.thick, palm, middle);
      bone(joint, tip, f.thick, f.thick * 0.82, middle, up);
    });
  }

  private play(side: 0 | 1, m: Moment): void {
    const s = this.sides[side];
    const here = m.phase === "together" || m.phase === "landing" ? 1 : m.phase === "counting" ? 0.7 : 0;
    s.here += (here - s.here) * Math.min(1, m.step * (here > s.here ? 5 : 2.5));
    const next = m.coming.find((c) => (side ? HANDS[c.bol].right : HANDS[c.bol].left));
    const beat = m.matra ?? this.beat;
    let pose = s.from;
    let turn = s.from.turn;
    let at: Point = s.from.at;
    // fast playing stays close to the skin
    const high = Math.min(1, Math.max(0.24, beat * 1.15));
    let drop = 1;
    if (next) {
      const name = HANDS[next.bol] as { right?: RightHand; left?: LeftHand };
      const goal = side ? RIGHT[name.right as RightHand] : LEFT[name.left as LeftHand];
      const seconds = next.left * beat;
      // the hand is over the next spot a little before it falls, and the fall itself takes a tenth of a second
      const there = ease(1 - (seconds - 0.1) / Math.max(0.12, 0.45 * beat));
      at = [mix(s.from.at[0], goal.at[0], there), mix(s.from.at[1], goal.at[1], there)];
      turn = mix(s.from.turn, goal.turn, there);
      if (there > 0.5) pose = goal;
      drop = Math.min(1, seconds / 0.1) ** 1.6;
      // and before a sam it is lifted higher
      if (next.sam) drop *= 1 + 0.35 * ease(1 - seconds / (1.6 * beat));
    }
    const since = Math.max(0, m.time - s.struck);
    // after the stroke it springs off the skin
    const up = 1 - Math.exp(-since / (0.09 + 0.1 * beat));
    const follow = m.phase === "counting" ? 0.62 + 0.38 * (1 - Math.exp(-Math.max(0, m.time - this.finger.time) / 0.12)) : 1;
    const lift = m.still ? 0.28 : high * Math.min(up, drop) * follow;
    s.height = lift;
    const down = pose.fingers.map((f) => (m.still ? (since < 0.25 * beat ? 1 - f : 0.4) : Math.max(0, lift * mix(1.25, 0.85, f) + (1 - f) * 0.22 * (0.4 + lift))));
    this.hand(side, at, turn, 0.52 * lift + 0.02, down);
  }

  frame(m: Moment): void {
    const { paint, drums } = this;
    const { gl } = paint;
    const inks = m.dark ? NIGHT : DAY;
    if (inks !== this.inks) {
      this.inks = inks;
      for (const [name, key] of [["cOut", "out"], ["cSkin", "skin"], ["cPaste", "paste"], ["cHand", "hand"], ["cYou", "you"], ["cLight", "light"]] as const)
        paint.set(name, ink(inks[key]));
      this.canvas.parentElement?.style.setProperty("--ink", inks.skin);
      this.canvas.parentElement?.style.setProperty("--field", inks.out);
    }
    this.play(0, m);
    this.play(1, m);
    const share = Math.min(20, Math.max(0, m.time - this.flood) / (m.matra ?? this.beat));
    const flood = m.still ? 0 : 5 * Math.exp(-share / 0.11) + 0.16 * Math.exp(-share / 0.4);
    drums[3] = flood;
    drums[7] = flood;
    paint.set("size", [this.w, this.h]);
    paint.set("drum", drums);
    paint.set("paste", [0.12, 0.2, 0.4, 0, 0, 0.42]);
    paint.set("bone", this.bones);
    paint.set("flesh", this.flesh);
    paint.set("dark", [this.sides[0].here * (1 - 0.42 * this.sides[0].height), this.sides[1].here * (1 - 0.42 * this.sides[1].height)]);
    const hits = new Float32Array(8 * HITS);
    this.hits.forEach((list, d) =>
      list.forEach((hit, i) => {
        const ago = Math.max(0, m.time - hit.time);
        if (ago < 1.6 && !m.still) hits.set([hit.x, hit.y, ago, hit.force], (d * HITS + i) * 4);
      }),
    );
    paint.set("hit", hits);
    const ago = Math.max(0, m.time - this.finger.time);
    const height = 1 - Math.exp(-ago / 0.16);
    const f = [this.finger.x, this.finger.y, height, Math.max(0, 1 - ago / 0.7) ** 0.6 * 0.96];
    paint.set("finger", this.finger.drum ? [0, 0, 1, 0, ...f] : [...f, 0, 0, 1, 0]);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}

/** Which bols this world can show; all of them. */
export const shows = (bol: Bol): boolean => Boolean(HANDS[bol].left || HANDS[bol].right);
