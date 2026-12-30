/**
 * The room: a wall, a gramophone that listens, and woollen things on threads. Everything that moves here was moved by something: a
 * hand, a sound, or a neighbour. It all runs on one canvas; words and buttons lie over it as ordinary HTML.
 */

import { Paint } from "../worlds/gl";
import { clamp, type Dyes, ease, hang, type Hanging, type Point, Spring, TONE } from "./hanging";
import { type Doing, Girl } from "./girl";
import { Gramophone, OPENING } from "./gramophone";
import { HORN_FRAGMENT, HORN_VERTEX, shape } from "./horn";
import { SHARED, THING_FRAGMENT, THING_VERTEX, WALL_FRAGMENT, WALL_VERTEX, WAVES, YARN_FRAGMENT, YARN_VERTEX } from "./paint";
import type { Near, Piece } from "./near";
import { type Lens, type Plan, plan } from "./plan";
import { GIRL_FRAGMENT, GIRL_VERTEX, Puppet } from "./puppet";
import { Rope } from "./rope";
import { SA, SCALE, step, Strings, type Voice } from "./strings";
import { PICTURES, WAYS } from "./things";
import { type Accent, list, type Theme, THEMES, TONES, tones } from "./tones";
import { type Place, VoiceLine } from "./voice";
import type { Yarn } from "./yarn";

const CORNERS = 14_000;
const MANY = 160;
/** How far up the rope and what hangs on it have to go to be out of sight. */
const ROPE = 300;
const STAND_PICTURE = PICTURES.indexOf("stand");

export type Heard = (what: "named" | "inside") => void;
type Wide = number | ((i: number) => number);

export class Room {
  readonly strings = new Strings();
  readonly gramophone = new Gramophone();
  readonly girl: Girl;
  readonly rope = new Rope();
  /** Told where everything is, whenever the room gets another size, and how far the rope is pulled. */
  onplan: ((plan: Plan) => void) | null = null;
  /** The pictures are here and the room can be seen. */
  onready: (() => void) | null = null;
  onrope: ((at: number) => void) | null = null;
  /** Asked once a frame, before anything moves: whoever is listening hands over what was heard. */
  readonly before = new Set<(dt: number) => void>();
  /** The voice's clock, in seconds: the time at the horn's lip. */
  now = () => performance.now() / 1000;
  private readonly gl: WebGL2RenderingContext;
  private readonly wall: Paint;
  private readonly horn: Paint;
  private readonly thing: Paint;
  private readonly yarn: Paint;
  private readonly skin: Paint;
  private readonly puppet: Puppet;
  /** Without a box: how high the button is that she stands behind, or null for the lower edge of the screen. The page says so. */
  ledge: number | null = null;
  private readonly edge = new Spring(90, 14);
  private readonly sheets: { array: WebGLVertexArrayObject; buffer: WebGLBuffer }[] = [];
  private faces = 0;
  private readonly things = new Float32Array(12 * MANY);
  private readonly ribbon = new Float32Array(8 * CORNERS);
  private corners = 0;
  private count = 0;
  private readonly sized: ResizeObserver;
  private frameAsked = 0;
  private last = 0;
  private dense = 1;
  /** How many looks in a row found late frames. */
  private lates = 0;
  private size: Plan = plan(1180, 900);
  private hanging: Hanging[] = [];
  private pointer: (Point & { speed: number; time: number }) | null = null;
  /** The petal under the pointer, or -1. */
  private over = -1;
  readonly still: boolean;
  private colours: number[][];
  private theme: Theme;
  private waves: { x: number; y: number; since: number }[] = [];
  private opened = Number.POSITIVE_INFINITY;
  /** Whether a finger or the pointer may pluck what is close. Not while somebody sings. */
  brushes = true;
  /** Something lies over the whole room, so there is nothing to draw. */
  covered = false;
  private sung = -1;
  private gone = false;
  /** The line of wool on the wall, and when its singing began. */
  voice: VoiceLine | null = null;
  private singing: { at: number; long: number } | null = null;
  /** What has come close: the drums, or the tanpura. */
  private close: Near | null = null;
  /** What the girl does while the horn doesn't sing. */
  asks: Doing = "rests";
  /** Where the ball is that runs along a tune while it is played. */
  private ball: Point | null = null;
  /** The notes she gives when somebody taps her: one after the other, up and down. */
  private tapped = 0;
  /** For the checks: how long the last frames took, and how far apart they were. */
  readonly took = new Float32Array(240);
  readonly gaps = new Float32Array(240);
  frames = 0;

  constructor(readonly canvas: HTMLCanvasElement, accent: Accent, private readonly say: Heard, theme: Theme = THEMES.day) {
    this.still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.gramophone.still = this.still;
    this.wall = new Paint(canvas, WALL_VERTEX, SHARED + WALL_FRAGMENT, { antialias: true, alpha: false });
    this.horn = new Paint(canvas, HORN_VERTEX, SHARED + HORN_FRAGMENT);
    this.thing = new Paint(canvas, THING_VERTEX, SHARED + THING_FRAGMENT);
    this.yarn = new Paint(canvas, YARN_VERTEX, SHARED + YARN_FRAGMENT);
    this.skin = new Paint(canvas, GIRL_VERTEX, SHARED + GIRL_FRAGMENT);
    this.girl = new Girl(this.still);
    this.gl = this.wall.gl;
    this.theme = theme;
    this.colours = [list(tones(accent, theme))];
    this.puppet = new Puppet(this.skin, this.shapes());
    this.sized = new ResizeObserver(() => this.resize());
    this.sized.observe(canvas);
    this.resize();
    this.pictures().then(() => {
      if (!this.gone) this.frameAsked = requestAnimationFrame(this.frame);
    });
  }

  /** Makes all the shapes, and returns the plain sheet a picture lies on. */
  private shapes(): WebGLVertexArrayObject {
    const { gl } = this;
    const array = (paint: Paint, data: Float32Array | number, parts: [name: string, size: number, each?: number][]) => {
      const vao = gl.createVertexArray();
      const buffer = gl.createBuffer();
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      if (typeof data === "number") gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW);
      else gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      const stride = parts.reduce((s, p) => s + p[1], 0) * 4;
      let from = 0;
      for (const [name, size, each = 0] of parts) {
        const at = paint.where(name);
        gl.enableVertexAttribArray(at);
        gl.vertexAttribPointer(at, size, gl.FLOAT, false, stride, from);
        gl.vertexAttribDivisor(at, each);
        from += size * 4;
      }
      this.sheets.push({ array: vao, buffer });
      return vao;
    };
    const quad = new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]);
    array(this.wall, quad, [["at", 2]]);
    const { points, faces } = shape();
    array(this.horn, points, [["at", 4]]);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, faces, gl.STATIC_DRAW);
    this.faces = faces.length;
    array(this.thing, this.things.byteLength, [["where_", 4, 1], ["what", 4, 1], ["more", 4, 1]]);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, quad, gl.STATIC_DRAW);
    const at = this.thing.where("at");
    gl.enableVertexAttribArray(at);
    gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
    array(this.yarn, this.ribbon.byteLength, [["at", 4], ["what", 4]]);
    const sheet = array(this.skin, quad, [["at", 2]]);
    gl.bindVertexArray(null);
    return sheet;
  }

  private async pictures(): Promise<void> {
    const { gl } = this;
    const load = async (name: string, slot: number, inner: number) => {
      const got = await fetch(`/room/${name}.webp`);
      const sheet = await createImageBitmap(await got.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
      const size = sheet.width;
      const texture = gl.createTexture();
      const cells = await Promise.all(PICTURES.map((_, i) => createImageBitmap(sheet, 0, i * size, size, size)));
      gl.activeTexture(gl.TEXTURE0 + slot);
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, texture);
      gl.texStorage3D(gl.TEXTURE_2D_ARRAY, Math.log2(size) + 1, inner, size, size, PICTURES.length);
      cells.forEach((cell, i) => {
        gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, size, size, 1, gl.RGBA, gl.UNSIGNED_BYTE, cell);
        cell.close();
      });
      sheet.close();
      gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    };
    await Promise.all([load("wool", 0, gl.SRGB8_ALPHA8), load("cover", 1, gl.RGBA8)]);
  }

  private resize(): void {
    const { clientWidth: wide, clientHeight: high } = this.canvas;
    this.dense = Math.min(2, devicePixelRatio || 1);
    this.lates = 0;
    this.stretch();
    this.lay(plan(Math.max(1, wide), Math.max(1, high)));
  }

  private stretch(): void {
    this.canvas.width = Math.round(this.canvas.clientWidth * this.dense);
    this.canvas.height = Math.round(this.canvas.clientHeight * this.dense);
  }

  /** Once a second: when one frame in eight comes late and it isn't our own sums that take the time, the picture gets a little coarser.
   *  Wool can bear it, a stutter can't be borne. */
  private spare(): void {
    if (this.covered || this.frames % 60 || this.frames < 180) return;
    let [late, sums] = [0, 0];
    for (let i = 1; i <= 60; i++) {
      const k = (this.frames - i) % 240;
      if (this.gaps[k] > 24) late += 1;
      sums += this.took[k] / 60;
    }
    // half of them late: that needs no second look
    this.lates = late >= 6 && sums < 8 ? this.lates + (late > 30 ? 2 : 1) : 0;
    if (this.lates < 2 || this.dense < 0.7) return;
    this.dense *= 0.85;
    this.lates = 0;
    this.stretch();
  }

  private lay(to: Plan): void {
    this.size = to;
    this.hanging = hang(to, this.hanging);
    this.rope.most = to.rope?.most ?? 0;
    this.rope.at = Math.min(this.rope.at, this.rope.most);
    this.onplan?.(to);
  }

  get near(): Near | null {
    return this.close;
  }

  set near(to: Near | null) {
    const before = this.hung;
    if (before) before.there = 1;
    this.close = to;
  }

  /** The thing on its thread that has come close. */
  private get hung(): Hanging | undefined {
    return this.hanging.find((h) => h.way?.id === this.close?.way);
  }

  get plan(): Plan {
    return this.size;
  }

  // ---- what people do

  /** From the first tap or key on: the room may sound. */
  wake(): void {
    this.strings.wake();
  }

  /** Pulls back from the horn, folds it into the mark, and opens the room out of it. */
  open(): void {
    this.girl.hide();
    if (this.still) return this.skip();
    this.opened = performance.now() / 1000;
    this.sung = -1;
    if (this.size.rope) {
      Object.assign(this.rope, { lift: 1, up: false, waits: OPENING.open + 0.2 });
      this.hanging.forEach((h, i) => { h.swinging = i % 2 ? 2 : -2; });
      return;
    }
    for (const h of this.hanging) {
      h.drop = -1.15 * this.size.high;
      h.dropping = 0;
      h.waits = OPENING.open + 0.1 + 1.1 * Math.min(0.6, Math.abs(h.nail.x / this.size.wide - 0.5)) + (h.way ? 0 : 0.12);
    }
  }

  /** Straight to the room. */
  skip(): void {
    this.opened = performance.now() / 1000 - OPENING.end;
    this.rope.waits = 0;
    for (const h of this.hanging) {
      h.waits = 0;
      if (h.drop < -20) h.drop = -60 * this.size.unit;
    }
    this.say("inside");
  }

  /** Everything that doesn't help you now is pulled up out of sight, or let down again. */
  clear(up: boolean, but: string | null = null): void {
    if (this.size.rope) {
      this.rope.up = up;
      if (this.still) this.rope.lift = up ? 1 : 0;
      return;
    }
    for (const h of this.hanging) {
      h.up = up && (but === null || h.way?.id !== but);
      h.waits = 0.5 * Math.min(0.8, Math.abs(h.nail.x / this.size.wide - (up ? 0.85 : 0.5)));
      if (this.still) h.drop = h.up ? -2 * this.size.high : 0;
    }
  }

  /** A new colour runs through the room from a spot. */
  dye(accent: Accent, from: Point | null, theme: Theme = this.theme): void {
    this.theme = theme;
    const next = list(tones(accent, theme));
    if (!from || this.still) {
      this.colours = [next];
      this.waves = [];
      return;
    }
    if (this.waves.length === WAVES) this.settle();
    this.waves.push({ ...from, since: performance.now() / 1000 });
    this.colours.push(next);
  }

  private settle(): void {
    this.waves.shift();
    this.colours.shift();
  }

  /** The pointer goes from thing to thing, and they answer. */
  tease(to: Point, time: number): void {
    const from = this.pointer;
    const long = from ? Math.max(1, time - from.time) / 1000 : 1;
    const far = from ? Math.hypot(to.x - from.x, to.y - from.y) : 0;
    const speed = from && long < 0.12 ? (from.speed + far / long) / 2 : 0;
    this.pointer = { ...to, speed, time };
    if (!from || long > 0.25 || !this.inside || this.rope.pulled) return;
    for (const r of this.brushes ? (this.close?.brush?.(from, to, speed, this.size) ?? []) : []) this.strings.play("pluck", r.hz / SA, r.force, (r.x / this.size.wide) * 2 - 1, 0, true);
    if (this.gramophone.goes > 0) return;
    const vx = (to.x - from.x) / long;
    for (const h of this.hanging) {
      for (const r of h.brush(from, to, speed, vx, this.size.unit, performance.now() / 1000)) this.sound(r.voice, r.step, r.force, r.x, true);
    }
    const { x, y, size } = this.gramophone.home(this.size);
    if (this.girl.on(to, this.her)) {
      if (this.girl.brush(from, to, speed, vx, this.her)) [7, 9].forEach((n, i) => this.strings.play("bell", step(n).ratio, 0.16, (to.x / this.size.wide) * 2 - 1, i * 0.07, true));
      return;
    }
    const d = Math.hypot(to.x - x, to.y - y) / size;
    const k = d < 1.02 && d > 0.25 ? this.gramophone.petal(to.x - x, to.y - y) : -1;
    if (k >= 0 && k !== this.over && speed > 40) {
      this.gramophone.sing(k, 0.5 + 0.5 * Math.min(1, speed / 1500));
      this.strings.play("pluck", SCALE[k], 0.35, 0, 0, true);
    }
    this.over = k;
  }

  /** Somebody tapped the picture. True when it was the girl: she hops, and sings the next note of the scale with the horn. */
  poke(at: Point): boolean {
    if (!this.inside || this.gramophone.goes > 0 || !this.girl.on(at, this.her)) return false;
    const n = [0, 1, 2, 3, 4, 5, 4, 3, 2, 1][this.tapped++ % 10];
    this.girl.stir();
    this.girl.cheer(0.45);
    this.sound("bell", n, 0.7, at.x);
    return true;
  }

  private get her(): Lens {
    const { girl, box } = this.size;
    if (box) return this.gramophone.girl(performance.now() / 1000 - this.opened, this.size);
    return { ...girl, y: this.edge.at };
  }
  /** The edge she stands behind where there is no box. Her hands lie on it. */
  private get stands(): number {
    return (this.ledge ?? this.size.high) - 0.09 * this.size.girl.size;
  }

  leave(): void {
    this.pointer = null;
    for (const h of this.hanging) h.leave();
  }

  /** A way in was reached with a key, or is being pressed. */
  nudge(id: string, force = 0.6): void {
    if (this.size.rope) this.rope.show(this.size.ways[WAYS.findIndex((w) => w.id === id)]?.x ?? 0, this.size.wide);
    const h = this.hanging.find((one) => one.way?.id === id);
    if (!h) return;
    h.dropping += 420 * force * this.size.unit;
    h.turning += (h.nail.x > this.size.wide / 2 ? -1 : 1) * 1.4 * force;
    this.sound(h.voice, h.step, force, h.middle.x);
  }

  private sound(voice: Voice, n: number, force: number, x: number, tease = false): void {
    const { ratio, petal } = step(n);
    this.strings.play(voice, voice === "skin" ? ratio * 0.5 : ratio, force, (x / this.size.wide) * 2 - 1, 0, tease);
    this.gramophone.sing(petal, force * 0.6);
  }

  // ---- the voice

  /** Puts a line of wool on the wall: running out of the horn, laid out, or hanging by the gramophone. */
  put(yarn: Yarn | null, place: Place): void {
    if (yarn && this.voice?.yarn === yarn) this.voice.goes = place;
    else this.voice = yarn && new VoiceLine(yarn, place);
    this.singing = null;
  }

  /** Where the names of the held notes go once the line lies still. */
  names() {
    return this.voice?.names(this.size) ?? [];
  }

  play(): void {
    if (this.voice && !this.singing) this.singing = this.strings.sing(this.voice.yarn.phrase("played"));
  }

  get playing(): boolean {
    return this.singing !== null;
  }

  private get inside(): boolean {
    return performance.now() / 1000 - this.opened > OPENING.end - 0.4;
  }

  // ---- one frame

  private readonly frame = (stamp: number): void => {
    this.frameAsked = requestAnimationFrame(this.frame);
    const began = performance.now();
    this.gaps[this.frames % 240] = stamp - this.last;
    let left = Math.min(0.05, (stamp - this.last) / 1000);
    this.last = stamp;
    for (const ask of this.before) ask(left);
    const seen = this.seen();
    this.voice?.look(this.now(), this.size);
    const { rope } = this;
    while (left > 0) {
      const dt = Math.min(left, 1 / 240);
      if (this.size.rope) {
        const jerk = rope.move(dt);
        const y = this.size.rope.y - rope.lift * ROPE;
        for (const h of this.hanging) h.pulled(h.home - rope.at, y, jerk, dt);
      }
      for (const h of this.hanging) h.move(dt, this.size.unit, this.pointer);
      this.gramophone.move(dt, seen, this.size);
      this.voice?.move(dt);
      this.close?.move(dt);
      this.girl.move(dt);
      if (this.still) this.edge.at = this.stands;
      else this.edge.move(dt, this.stands);
      this.follow(dt);
      left -= dt;
    }
    const { close, hung } = this;
    if (close && hung) {
      hung.there = 1 - ease(close.there / 0.35);
      if (close.gone) this.near = null;
    }
    if (this.size.rope) this.onrope?.(rope.at);
    this.mind(Math.min(0.05, this.gaps[this.frames % 240] / 1000));
    this.spare();
    if (!this.covered || this.frames < 3) this.draw(began / 1000);
    this.took[this.frames % 240] = performance.now() - began;
    this.frames += 1;
    if (this.frames === 1) this.onready?.();
  };

  /** What goes on in the girl. */
  private mind(dt: number): void {
    const { girl, puppet, size: f } = this;
    if (this.frames === 2) puppet.load(f.girl.size * this.dense).catch(() => {});
    puppet.feed();
    if (this.covered || !puppet.ready) return;
    if (girl.away) this.edge.at = this.stands;
    if (girl.away && performance.now() / 1000 - this.opened > OPENING.end - 0.5) girl.come();
    const does = this.singing ? "sings" : this.asks;
    if (does !== "rests" || girl.does !== "sleeps") girl.does = does;
    if (does === "sings" && this.ball) girl.seen = this.ball;
    const at = this.pointer;
    const { home, goes } = { home: this.gramophone.home(f), goes: this.gramophone.goes };
    const around = goes === 0 ? [...this.hanging.filter((h) => h.way && !h.hidden).map((h) => h.middle), { x: home.x, y: home.y }] : [];
    girl.think(dt, this.her, 460 * f.unit, at && { at, since: (performance.now() - at.time) / 1000 }, around);
  }

  /** What the horn looks at: the end of the line while it listens, else whatever moves. */
  private seen(): Point | null {
    if (this.gramophone.goes === 0) return this.pointer;
    if (this.close && this.gramophone.goes > 2) return this.close.sees(this.size);
    const { wide, high, unit, voice: middle } = this.size;
    const pen = this.voice?.goes === 0 ? this.voice.lay(this.now(), 0, this.size).strands.at(-1)?.at(-1) : null;
    return { x: wide * 0.6, y: pen ? clamp(pen.y, 100 * unit, high - 200 * unit) : middle };
  }

  /** While a phrase is played, each held note keeps its petal open. */
  private follow(dt: number): void {
    const s = this.singing;
    if (!s || !this.voice) return;
    if (this.asks === "rests") this.girl.stir();
    const { yarn } = this.voice;
    const at = this.strings.heard - s.at + yarn.from;
    if (at > yarn.to + 0.2) this.singing = null;
    const note = yarn.held.find((h) => at >= h.from && at < h.to);
    if (note) this.gramophone.hold(petalOf(note.c - yarn.sa), 1, dt);
    const moment = yarn.at(at);
    this.girl.hear(moment?.c ?? null, moment?.loud ?? 0);
  }

  private opening(t: number): void {
    const n = Math.floor((t - OPENING.sing) / OPENING.note);
    while (this.sung < Math.min(6, n)) {
      this.sung += 1;
      if (this.sung === 0) this.say("named");
      this.gramophone.sing(this.sung, 1);
      this.strings.play("bell", SCALE[this.sung], 0.5, this.sung / 6 - 0.5);
      if (this.sung === 6) this.strings.play("bell", 2, 0.7, 0, OPENING.note);
    }
    if (this.sung === 6 && t > OPENING.open) {
      this.sung = 7;
      this.say("inside");
      for (let k = 0; k < 7; k++) this.gramophone.sing(k, 0.9);
    }
  }

  private draw(now: number): void {
    const { gl, size: f } = this;
    const { wide, high, unit: u } = f;
    const reach = Math.hypot(wide, high) + 220;
    const spread = this.waves.map((w) => 1500 * u * (now - w.since) ** 1.35);
    while (spread.length && spread[0] > reach) {
      spread.shift();
      this.settle();
    }
    const dyes = new Float32Array(TONES.length * 3 * (WAVES + 1));
    for (let i = 0; i <= WAVES; i++) dyes.set(this.colours[Math.min(i, this.colours.length - 1)], i * TONES.length * 3);
    const waves = new Float32Array(WAVES * 3);
    this.waves.forEach((w, i) => waves.set([w.x, w.y, spread[i]], i * 3));
    const share = (paint: Paint) => {
      paint.use();
      paint.set("size", [wide, high]);
      paint.set("tones", dyes);
      paint.set("waves", waves);
      paint.set("wool", 0);
      paint.set("cover", 1);
    };

    const t = now - this.opened;
    if (t < OPENING.end) this.opening(t);
    const horn = this.gramophone.pose(t, f);
    gl.viewport(0, 0, this.canvas.width, this.canvas.height);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);

    share(this.wall);
    const d = this.dense;
    this.wall.set("size", [this.canvas.width, this.canvas.height]);
    this.wall.set("waves", waves.map((v) => v * d));
    this.wall.set("unit", u * d);
    this.wall.set("lamp", [horn.x * d, (horn.y - 40 * u) * d, 660 * (1 + 0.75 * (this.close?.calm ?? 0)) * u * d]);
    this.wall.set("shade", [(horn.x + 46 * u) * d, (horn.y + 62 * u) * d, horn.size * 1.04 * d, 0.34 * (1 - horn.flat)]);
    gl.bindVertexArray(this.sheets[0].array);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);

    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (t > OPENING.open) {
      gl.enable(gl.BLEND);
      const { close, hung } = this;
      const from = hung ? { ...hung.middle, size: hung.half } : { x: 0, y: 0, size: 1 };
      close?.under?.(f, from, this.lays);
      this.show(share);
      this.threads(now);
      close?.threads(f, from, this.strand);
      this.spin(share);
      this.wool(now);
      this.stand(t, share);
      close?.wool?.(f, from, this.lays);
      this.show(share, close?.beat ?? null);
      gl.disable(gl.BLEND);
    }

    gl.enable(gl.DEPTH_TEST);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    share(this.horn);
    this.horn.set("lacquer", 0);
    this.horn.set("place", [horn.x, horn.y, horn.size, horn.depth]);
    this.horn.set("turn", horn.turn);
    this.horn.set("fold", horn.fold);
    this.horn.set("sing", this.gramophone.petals.map((k) => k.at));
    this.horn.set("neck", horn.neck);
    this.horn.set("wide", horn.wide);
    this.horn.set("dot_", horn.dot);
    this.horn.set("foot", horn.foot);
    gl.bindVertexArray(this.sheets[1].array);
    gl.drawElements(gl.TRIANGLES, this.faces, gl.UNSIGNED_SHORT, 0);

    if (this.voice && t > OPENING.open) {
      gl.disable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);
      this.lines(this.voice, horn.mouth, horn, ease((t - OPENING.open - 0.6) / 0.6), share);
    }
  }

  // ---- wool

  private readonly strand = (points: readonly Point[], w: Wide, dye: number, shade: number, there = 1, from = 0): void => {
    if (this.corners + points.length * 2 + 2 > CORNERS) return;
    const out = this.ribbon;
    const corner = (x: number, y: number, along: number, across: number, wide: number) => {
      out.set([x, y, along, across, wide, dye, shade, there], this.corners * 8);
      this.corners += 1;
    };
    let along = from;
    points.forEach((p, i) => {
      const a = points[Math.max(0, i - 1)];
      const b = points[Math.min(points.length - 1, i + 1)];
      const d = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      const wide = typeof w === "number" ? w : w(i);
      const [nx, ny] = [(-(b.y - a.y) / d) * wide, ((b.x - a.x) / d) * wide];
      if (i > 0) along += Math.hypot(p.x - points[i - 1].x, p.y - points[i - 1].y);
      if (i === 0 && this.corners > 0) corner(p.x + nx, p.y + ny, along, 1, wide);
      corner(p.x + nx, p.y + ny, along, 1, wide);
      corner(p.x - nx, p.y - ny, along, -1, wide);
      if (i === points.length - 1) corner(p.x - nx, p.y - ny, along, -1, wide);
    });
  };

  private spin(share: (paint: Paint) => void): void {
    const { gl } = this;
    if (this.corners) {
      share(this.yarn);
      gl.bindVertexArray(this.sheets[3].array);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.sheets[3].buffer);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.ribbon, 0, this.corners * 8);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, this.corners);
    }
    this.corners = 0;
  }

  private piece(at: Point, half: number, turn: number, picture: number, dyes: Dyes, blur = 0, more: { shade?: number; squash?: number; there?: number; face?: number } = {}): void {
    if (this.count === MANY) return;
    const { shade = 0, squash = 0, there = 1, face = 0 } = more;
    this.things.set([at.x, at.y, half, turn, picture, dyes[0], dyes[1], blur, shade, there, squash, face], this.count * 12);
    this.count += 1;
  }

  /** The same, for what has come close. */
  private readonly lays: Piece = (at, half, turn, picture, dyes, more) => this.piece(at, half, turn, picture, dyes, 0, more);

  private show(share: (paint: Paint) => void, beat: number[] | null = null): void {
    const { gl } = this;
    if (this.count) {
      share(this.thing);
      if (beat) this.thing.set("beat", beat);
      gl.bindVertexArray(this.sheets[2].array);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.sheets[2].buffer);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.things, 0, this.count * 12);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, this.count);
    }
    this.count = 0;
  }

  private threads(now: number): void {
    const u = this.size.unit;
    const seen = this.hanging.filter((h) => !h.hidden && h.there > 0.02 && h.nail.x > -90 && h.nail.x < this.size.wide + 90);
    const { rope: r, wide } = this.size;
    if (r) this.rail(r.y - this.rope.lift * ROPE, wide, seen);
    const lines = seen.map((h) => h.thread(now));
    lines.forEach((line, i) => this.strand(line.map((p) => ({ x: p.x + 20 * u, y: p.y + 28 * u })), 7 * u, TONE.deep, 0.3, seen[i].there));
    lines.forEach((line, i) => this.strand(line, 2.5 * u, TONE.pale, 0, seen[i].there));
    for (const h of seen) for (const [x, y] of h.way?.sling ?? []) this.strand([h.end, h.on(x, y)], 2.5 * u, TONE.pale, 0, h.there);
  }

  /** The rope itself, pulled down a little by everything on it. */
  private rail(y: number, wide: number, on: readonly Hanging[]): void {
    const line = Array.from({ length: Math.ceil(wide / 8) + 6 }, (_, i) => {
      const x = i * 8 - 20;
      return { x, y: y - 3 + on.reduce((sum, h) => sum + (h.way ? 6 : 2.5) * Math.exp(-(((x - h.nail.x) / 24) ** 2)), 0) };
    });
    this.strand(line.map((p) => ({ x: p.x + 6, y: p.y + 9 })), 6, TONE.deep, 0.3, 1, this.rope.at);
    this.strand(line, 3.4, TONE.gold, 0, 1, this.rope.at);
  }

  private wool(now: number): void {
    const u = this.size.unit;
    const all = this.hanging.filter((h) => !h.hidden).flatMap((h) => {
      const line = h.beads.length ? h.thread(now) : [];
      const squash = clamp(h.dropping / (9000 * u), -0.12, 0.12);
      return [
        ...h.beads.map((b) => ({ at: line[Math.round(b.at * (line.length - 1))], half: b.half, turn: b.step - h.swing, picture: 1, dyes: b.dyes, squash: 0, there: h.there })),
        { at: h.middle, half: h.half, turn: h.angle, picture: h.picture, dyes: h.dyes, squash, there: h.there },
      ];
    });
    for (const a of all) this.piece({ x: a.at.x + 20 * u, y: a.at.y + 28 * u }, a.half * 1.03, a.turn, a.picture, a.dyes, 0, { shade: 0.5, squash: a.squash, there: a.there });
    for (const a of all) this.piece(a.at, a.half, a.turn, a.picture, a.dyes, 0, { squash: a.squash, there: a.there });
  }

  /** The girl, the box she stands behind, and her hands on it. */
  private stand(t: number, share: (paint: Paint) => void): void {
    const { girl, puppet, size: f } = this;
    const u = f.unit;
    const box = this.gramophone.box(t, f);
    const half = f.box?.half ?? 0;
    if (box) this.piece({ x: box.x + 26 * u, y: box.y + 16 * u }, half, 0, STAND_PICTURE, [TONE.horn, TONE.gold], 0.6, { shade: 0.5 });
    this.show(share);
    const her = girl.away ? null : this.her;
    if (her) {
      share(this.skin);
      // a button is not as high as she is: nothing of her is seen under it
      const { gl } = this;
      const cut = box === null && this.ledge !== null;
      if (cut) {
        gl.enable(gl.SCISSOR_TEST);
        const up = Math.round((f.high - Math.max(this.ledge ?? 0, her.y) - 24) * this.dense);
        gl.scissor(0, up, this.canvas.width, this.canvas.height);
      }
      puppet.behind(girl.look, her, u);
      if (cut) gl.disable(gl.SCISSOR_TEST);
    }
    if (box) this.piece(box, half, 0, STAND_PICTURE, [TONE.horn, TONE.gold]);
    this.show(share);
    if (!her) return;
    share(this.skin);
    puppet.before(girl.look, her, u);
  }

  /** The voice's line, over everything: its shadow, the wool, and the notes that were held as balls on it. */
  private lines(voice: VoiceLine, throat: Point, horn: { x: number; size: number }, there: number, share: (paint: Paint) => void): void {
    const u = this.size.unit;
    const now = this.now();
    const lip = horn.x - horn.size * 0.86;
    const { strands, beads, thick } = voice.lay(now, lip, this.size);
    const s = this.singing;
    const at = s ? this.strings.heard - s.at + voice.yarn.from : Number.POSITIVE_INFINITY;
    const pen = strands.at(-1)?.at(-1);
    const fresh = voice.goes === 0 && pen && now - pen.t < 0.12 ? strands.at(-1) : null;
    for (const line of strands) {
      // the shadow is softer than the wool: it takes the average of its neighbours
      const soft = line.map((p, i) => {
        const some = line.slice(Math.max(0, i - 5), i + 6);
        return { x: p.x + 9 * u, y: some.reduce((sum, q) => sum + q.y, 0) / some.length + 13 * u };
      });
      this.strand(soft, thick * 1.8, TONE.deep, 0.34, there);
    }
    for (const line of strands) {
      // the ends are round
      const end = (i: number) => Math.sqrt(Math.min(1, (i + 0.4) / 4, (line.length - i - 0.6) / 4));
      const wide = (from: number) => (i: number) => thick * (0.62 + 0.55 * line[from + i].loud) * (line === fresh ? 1 : end(from + i)) * Math.sqrt(clamp((line[from + i].x - voice.ends) / (70 * u), 0, 1));
      const cut = line.findIndex((p) => p.t > at);
      const sung = cut < 0 ? line.length : cut;
      if (sung < line.length - 1) this.strand(line.slice(sung), wide(sung), TONE.pale, 0, there);
      if (sung > 1) this.strand(line.slice(0, sung + 1), wide(0), TONE.horn, 0, there);
    }
    if (fresh && pen) {
      // from the pen back into the horn
      const back = Array.from({ length: 16 }, (_, i) => {
        const k = i / 15;
        const q = 1 - k;
        const bend = { x: (pen.x + throat.x) / 2 + 30 * u, y: pen.y };
        return { x: q * q * pen.x + 2 * q * k * bend.x + k * k * throat.x, y: q * q * pen.y + 2 * q * k * bend.y + k * k * throat.y };
      });
      this.strand(back, (i) => thick * (0.62 + 0.55 * pen.loud) * (1 - 0.55 * (i / 15)), TONE.horn, 0);
    }
    this.spin(share);
    for (const b of beads) this.piece({ x: b.x + 9 * u, y: b.y + 13 * u }, b.half * pop(b.age) * 1.05, 0, 1, [TONE.gold, TONE.horn], 0, { shade: 0.45 * there });
    for (const b of beads) if (there > 0.5) this.piece(b, b.half * pop(b.age), b.note.from * 3, 1, [TONE.gold, TONE.horn]);
    if (s) {
      const ball = strands.flat().find((p) => p.t >= at);
      if (ball) this.piece(ball, thick * 2.5, at * 6, 1, [TONE.pale, TONE.horn]);
      this.ball = ball ?? null;
    }
    this.close?.over?.(this.size, lip, now, this.lays);
    this.show(share);
  }

  end(): void {
    this.gone = true;
    cancelAnimationFrame(this.frameAsked);
    this.sized.disconnect();
    this.strings.end();
    this.puppet.end();
    for (const p of [this.wall, this.horn, this.thing, this.yarn, this.skin]) p.end();
  }
}

/** A ball lands on the thread and bounces a little. */
const pop = (age: number): number => (age > 0.7 || age < 0 ? 1 : 1 - Math.exp(-age * 9) * Math.cos(age * 22));

/** The petal of a note, from its cents above Sa. */
export const petalOf = (up: number): number => Math.round(((((up % 1200) + 1200) % 1200) / 1200) * 7) % 7;
