/** Draws the girl (girl.ts) from her pieces: where each lies on the sheets, how the pieces hang together, and how a head turns between two drawings. */

import type { Paint } from "../worlds/gl";
import type { Eyes, Look, Mouth } from "./girl";
import { clamp } from "./hanging";
import type { Lens } from "./plan";

/** What film/puppet/pack_live.py wrote down: a piece's sheet, its place there and size, and where its left and upper edges are from her origin, all in pixels. */
type Place = readonly [sheet: number, x: number, y: number, wide: number, high: number, left: number, top: number];
type Pieces = { dense: number; sheets: number; middles: Record<string, readonly [number, number]>; places: Record<string, Place> };

/** The edge she stands behind, her neck, and her shoulders, in the units she was drawn in. */
const EDGE = -0.42;
const NECK = { x: 0, y: 0.24 };
const SHOULDER = { x: 0.205, y: 0.08 };
/** Her hands on the edge: all that is seen of her arms while she hides. */
const HAND = { x: 0.41, y: -0.475, wide: 0.13 };
/** The directions her head was drawn in, seven from side to side and three from low to high, and the steps between them. */
const YAWS = { step: 0.25, most: 3 };
const PITCHES = { step: 0.28, most: 1 };
const SHEET = 2048;
/** Rows that go to the graphics card in one frame. More, and the frame is late. */
const ROWS = 512;

/** x' = a x + c y + e, y' = b x + d y + f. */
type Affine = readonly [a: number, b: number, c: number, d: number, e: number, f: number];
const after = (p: Affine, q: Affine): Affine => [
  p[0] * q[0] + p[2] * q[1], p[1] * q[0] + p[3] * q[1], p[0] * q[2] + p[2] * q[3], p[1] * q[2] + p[3] * q[3],
  p[0] * q[4] + p[2] * q[5] + p[4], p[1] * q[4] + p[3] * q[5] + p[5],
];
/** Turned about a point, clockwise as we see it. */
const turned = (by: number, at: { x: number; y: number }): Affine => {
  const [c, s] = [Math.cos(by), Math.sin(by)];
  return [c, -s, s, c, at.x - c * at.x - s * at.y, at.y + s * at.x - c * at.y];
};

export const GIRL_VERTEX = `
in vec2 at;
uniform vec2 size;
uniform mat3 to;
uniform vec4 part; // left, bottom, wide, high, in units
out vec2 p;
out vec2 px;
void main() {
  p = part.xy + (at * 0.5 + 0.5) * part.zw;
  px = (to * vec3(p, 1.0)).xy;
  gl_Position = vec4(px / size * vec2(2.0, -2.0) + vec2(-1.0, 1.0), 0.0, 1.0);
}`;

export const GIRL_FRAGMENT = `
in vec2 p;
in vec2 px;
out vec4 colour;
uniform mediump sampler2DArray girl;
/** A head, its eyes and its mouth; or one piece alone. On the sheet: x, y, wide, high. From her origin: left, top, the sheet, and 1 if it is there. */
uniform vec4 from[3];
uniform vec4 lies[3];
uniform float dense;
/** The middle of the head, and how far it is turned beyond the drawing; no radius for what is not a head. */
uniform vec4 middle;
uniform float ball;
uniform vec3 sway; // the hair: aside, up, and 1 where all of it hangs free
uniform int worn;
uniform vec3 shadow; // how dark, how soft, and 1 for a shadow on something near
uniform vec3 ring; // only what is inside it is seen: its middle, and its radius if there is one
vec4 seen(int i, vec2 at, float blur) {
  vec2 q = vec2(at.x * dense - lies[i].x, lies[i].y - at.y * dense);
  vec2 inside = step(vec2(0.0), q) * step(q, from[i].zw);
  vec3 where_ = vec3((from[i].xy + clamp(q, vec2(0.5), from[i].zw - 0.5)) / ${SHEET}.0, lies[i].z);
  vec4 c = blur > 0.0 ? textureLod(girl, where_, blur) : texture(girl, where_, -0.6);
  return c * inside.x * inside.y * lies[i].w;
}
void main() {
  vec2 at = p;
  if (ball > 0.0) {
    // a head is a ball: turned a little further, its middle moves most and its rim not at all
    vec2 d = (p - middle.xy) / ball;
    float deep = sqrt(max(0.0, 1.0 - dot(d, d)));
    at -= sin(middle.zw) * deep * ball;
  }
  // hair hangs from the crown: the lower, the further it swings, and beside the face more than before it
  vec2 h = p - middle.xy;
  float low = smoothstep(0.35, -0.85, h.y);
  float side = max(sway.z, smoothstep(0.34, 0.66, abs(h.x)));
  at -= vec2(sway.x, sway.y * 0.6) * low * low * side;
  if (shadow.x > 0.0) {
    float a = 0.0;
    for (int i = 0; i < 8; i++) {
      float t = float(i) * 2.399;
      a += seen(0, at + vec2(cos(t), sin(t)) * shadow.y * sqrt(float(i) + 0.5) * 0.35, 2.0).a;
    }
    a = a / 8.0 * shadow.x;
    if (ring.z > 0.0) a *= smoothstep(ring.z + shadow.y, ring.z - shadow.y, distance(p, ring.xy));
    colour = vec4(shadow.z > 0.0 ? vec3(0.0) : screen(tone(DEEP, px) * 0.42) * a, a);
    return;
  }
  vec4 c = seen(0, at, 0.0);
  for (int i = 1; i < 3; i++) if (lies[i].w > 0.0) {
    vec4 o = seen(i, at, 0.0);
    c = o + c * (1.0 - o.a);
  }
  if (ring.z > 0.0) c *= smoothstep(ring.z, ring.z - 0.02, distance(p, ring.xy));
  if (c.a < 0.004) discard;
  vec3 l = c.rgb / c.a;
  if (worn == 1) {
    float shine = min(l.r, min(l.g, l.b));
    l -= shine;
    l = (l.r * tone(HORN, px) + l.g * tone(GOLD, px) + l.b * tone(PALE, px)) / 0.8 + shine;
  }
  colour = vec4(screen(l), 1.0) * c.a;
}`;

export class Puppet {
  private pieces: Pieces | null = null;
  private texture: WebGLTexture | null = null;
  /** What still has to go to the graphics card, a strip at a time. */
  private readonly strips: { sheet: number; y: number; map: ImageBitmap }[] = [];
  private asked = false;
  private gone = false;

  constructor(private readonly paint: Paint, private readonly array: WebGLVertexArrayObject) {}

  /** All of her is here. */
  get ready(): boolean {
    return this.texture !== null && !this.strips.length;
  }

  /** Fetches her, drawn for this many dots to a unit. */
  async load(dots: number): Promise<void> {
    if (this.asked) return;
    this.asked = true;
    const folder = `/room/girl/${dots < 125 ? "small" : dots < 215 ? "medium" : "large"}`;
    const got = await fetch(`${folder}/girl.json`);
    if (!got.ok) return;
    const pieces = (await got.json()) as Pieces;
    const strips = await Promise.all(Array.from({ length: pieces.sheets }, async (_, sheet) => {
      const blob = await (await fetch(`${folder}/girl-${sheet}.webp`)).blob();
      // said twice: a strip cut without it would be multiplied by its shape once more, and get a dark rim
      const plain = { colorSpaceConversion: "none", premultiplyAlpha: "none" } as const;
      const whole = await createImageBitmap(blob, plain);
      const some = await Promise.all(Array.from({ length: SHEET / ROWS }, async (_, i) => ({ sheet, y: i * ROWS, map: await createImageBitmap(whole, 0, i * ROWS, SHEET, ROWS, plain) })));
      whole.close();
      return some;
    }));
    if (this.gone) return;
    const { gl } = this.paint;
    this.pieces = pieces;
    this.texture = gl.createTexture();
    this.bind();
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 4, gl.SRGB8_ALPHA8, SHEET, SHEET, pieces.sheets);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.strips.push(...strips.flat());
  }

  private bind(): void {
    const { gl } = this.paint;
    gl.activeTexture(gl.TEXTURE2);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.texture);
  }

  /** One strip a frame, so that nothing stops while she arrives. */
  feed(): void {
    const strip = this.strips.shift();
    if (!strip) return;
    const { gl } = this.paint;
    this.bind();
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, strip.y, strip.sheet, SHEET, ROWS, 1, gl.RGBA, gl.UNSIGNED_BYTE, strip.map);
    strip.map.close();
    if (!this.strips.length) gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
  }

  // ---- how the pieces hang together

  private stand(her: Lens): Affine {
    return [her.size, 0, 0, -her.size, her.x, her.y + EDGE * her.size];
  }
  private body(look: Look, her: Lens): Affine {
    const up = 1 + look.rise;
    return after(this.stand(her), [1, 0, look.lean, up, -look.lean * EDGE, EDGE - EDGE * up - look.down]);
  }

  private piece(name: string, to: Affine, more: { eyes?: string; mouth?: string; middle?: readonly number[]; ball?: number; sway?: readonly number[]; worn?: boolean; shadow?: readonly number[]; ring?: readonly number[] } = {}): void {
    const { paint, pieces } = this;
    const at = pieces?.places[name];
    if (!pieces || !at) return;
    const { gl } = paint;
    const { dense } = pieces;
    const all = [at, more.eyes ? pieces.places[more.eyes] : undefined, more.mouth ? pieces.places[more.mouth] : undefined];
    paint.set("from", all.flatMap((q) => (q ? [q[1], q[2], q[3], q[4]] : [0, 0, 1, 1])));
    paint.set("lies", all.flatMap((q) => (q ? [q[5], q[6], q[0], 1] : [0, 0, 0, 0])));
    const { sway = [0, 0, 0], shadow = [0, 0, 0] } = more;
    const room = Math.abs(sway[0]) + Math.abs(sway[1]) + 2 * shadow[1] + 0.01;
    const [left, top, wide, high] = [at[5] / dense, at[6] / dense, at[3] / dense, at[4] / dense];
    paint.set("part", [left - room, top - high - room, wide + 2 * room, high + 2 * room]);
    paint.set("to", [to[0], to[1], 0, to[2], to[3], 0, to[4], to[5], 1]);
    paint.set("middle", more.middle ?? [0, 0, 0, 0]);
    paint.set("ball", more.ball ?? 0);
    paint.set("sway", sway);
    paint.set("worn", more.worn ? 1 : 0);
    paint.set("shadow", shadow);
    paint.set("ring", more.ring ?? [0, 0, 0]);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  private begin(): boolean {
    const { paint, pieces } = this;
    if (!pieces || !this.ready) return false;
    this.bind();
    paint.set("girl", 2);
    paint.set("dense", pieces.dense);
    paint.gl.bindVertexArray(this.array);
    return true;
  }

  /** What is behind the box: her shadow on the wall, her hair, her frock and her head. `u` is a unit of the room, in pixels. */
  behind(look: Look, her: Lens, u: number): void {
    if (!this.pieces || !this.begin()) return;
    const body = this.body(look, her);
    const neck = after(body, [1, 0, 0, 1, NECK.x, NECK.y]);
    // her head keeps its shape whatever her body does
    const straight: Affine = [her.size, 0, 0, -her.size, neck[4], neck[5]];
    const head = after(straight, after(turned(look.tilt + 0.5 * look.lean, { x: 0, y: 0 }), [1, 0, 0, 1, -NECK.x, -NECK.y]));
    const i = Math.round(clamp(look.yaw / YAWS.step, -YAWS.most, YAWS.most));
    const k = Math.round(clamp(look.pitch / PITCHES.step, -PITCHES.most, PITCHES.most));
    const way = `${i + YAWS.most}${k + PITCHES.most}`;
    const middle = [...this.pieces.middles[way], clamp(look.yaw - i * YAWS.step, -0.2, 0.2), clamp(look.pitch - k * PITCHES.step, -0.2, 0.2)];
    const hair = [look.sway, look.lift, 0];
    const cast = (to: Affine): Affine => after([1, 0, 0, 1, 24 * u, 34 * u], to);
    const soft = [0.5, 0.07, 0];
    this.piece(`head-${way}`, cast(head), { middle, sway: hair, shadow: soft });
    this.piece("frock", cast(body), { shadow: soft });
    this.piece(`back-${way}`, head, { middle, sway: [look.sway, look.lift, 1] });
    this.piece("neck", body);
    this.piece("frock", body, { worn: true });
    this.piece(`head-${way}`, head, { middle, ball: 0.6, sway: hair, eyes: laid("eyes", way, look.eyes), mouth: laid("mouth", way, look.mouth) });
  }

  /** What is before it: her arms. While she is behind the box only her hands are seen, on its edge. */
  before(look: Look, her: Lens, u: number): void {
    if (!this.begin()) return;
    const body = this.body(look, her);
    const down = look.down > 0.2;
    for (const [side, name, by, x] of [["left", look.left, look.leftTurn, -SHOULDER.x], ["right", look.right, look.rightTurn, SHOULDER.x]] as const) {
      const planted = name === "rest";
      const to = planted ? (down ? this.stand(her) : this.body({ ...look, down: 0 }, her)) : after(body, turned(by, { x, y: SHOULDER.y }));
      const ring = planted && down ? [Math.sign(x) * HAND.x, HAND.y, HAND.wide] : undefined;
      if (planted) this.piece(`arm-${side}-rest`, after([1, 0, 0, 1, 3 * u, 7 * u], to), { shadow: [0.3, 0.03, 1], ring: [Math.sign(x) * HAND.x, HAND.y, HAND.wide] });
      this.piece(`arm-${side}-${name}`, to, { ring });
      if (!ring) this.piece(`sleeve-${side}-${name}`, to, { worn: true });
    }
  }

  end(): void {
    this.gone = true;
    for (const s of this.strips) s.map.close();
    this.paint.gl.deleteTexture(this.texture);
  }
}

/** The face that is laid over a head, or nothing for the one it was drawn with. */
const laid = (what: "eyes" | "mouth", way: string, name: Eyes | Mouth): string | undefined => (name === "open" || name === "smile" ? undefined : `${what}-${way}-${name}`);
