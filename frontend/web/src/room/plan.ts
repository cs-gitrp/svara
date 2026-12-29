/**
 * Where everything is. There are three rooms: a wide one; a tall one, where the horn stands lower and things hang around it; and a
 * phone, where the horn leans in from the edge, the ways in hang on a rope you can pull along, and the button is under your thumb.
 * The canvas and the page both read this, so a name is always under its thing.
 */

import { BEADS, type Bead, WAYS } from "./things";

export type Lens = { x: number; y: number; size: number };
export type Line = { from: number; to: number; y: number; high: number; thick: number };
/** The necklace of a taal: its middle, and how far it reaches sideways and up. */
export type Ring = { x: number; y: number; rx: number; ry: number };
/** The tanpura close by, and its strings across the room, where high is high. */
export type Loom = {
  /** The middle of the gourd, half of its picture. */
  gourd: Lens;
  /** Where each string bends over its ball, and where the notes you held gather. */
  ball: number;
  rest: number;
  /** Between which heights everything stays. */
  top: number;
  bottom: number;
  /** How far the strings part around the note you sing. */
  part: number;
  /** How fast your line runs, in pixels a second. */
  run: number;
};
/** A thing on a thread: its middle, half its size, and how high its nail is. */
export type Hung = { x: number; y: number; half: number; nail: number };
export type Plan = {
  kind: "wide" | "tall" | "phone";
  /** A wide room as low as a phone that lies on its side: the words need more of it. */
  low: boolean;
  wide: number;
  high: number;
  /** What one unit of the drawing is, in pixels, and the same for the opening. */
  unit: number;
  first: number;
  /** In the order of WAYS. */
  ways: Hung[];
  beads: (Hung & Pick<Bead, "dyes" | "step" | "on">)[];
  /** The rope's height and how far it can be pulled, when there is one. */
  rope: { y: number; most: number } | null;
  /** The horn: at home, while it listens, while your tune is looked at, beside the drums, and at the end of the strings. */
  horn: readonly [home: Lens, listens: Lens, shown: Lens, drums: Lens, strings: Lens];
  /** The drums close by: their necklace, half a ball of it, how far the words stand from it, and the two faces, right and left. */
  laya: { ring: Ring; ball: number; words: number; faces: readonly [Lens, Lens] };
  loom: Loom;
  /** The box it stands on, or where its pipe leaves the room; and how far to the side the box is for each place of the horn. */
  box: { x: number; y: number; half: number; goes: readonly [number, number, number, number, number] } | null;
  pipe: { x: number; y: number };
  /** Where the girl stands while the horn is at home: the middle of the edge she looks over, and how many pixels a unit of her is.
   *  Without a box she stands behind whatever button is there (Room.ledge), or behind the lower edge of the screen. */
  girl: Lens;
  /** A voice coming out of the horn: pixels to a second, and the height of its middle. */
  run: number;
  voice: number;
  shown: Line;
  kept: Line;
};

/** The tall room: `x` is a share of the width, `y` in units. */
const TALL: Record<string, readonly [x: number, y: number]> = {
  drone: [0.1, 520], tabla: [0.27, 226], lessons: [0.178, 852], listen: [0.72, 222], today: [0.8, 846], words: [0.908, 500],
};
/** The low room, in the same way. */
const LOW: Record<string, readonly [x: number, y: number]> = {
  drone: [0.082, 318], tabla: [0.2, 172], lessons: [0.315, 420], listen: [0.69, 170], today: [0.81, 372], words: [0.915, 262],
};
/** The rope on a phone: how long each thread is, for a phone 390 wide. */
const THREADS: Record<string, number> = { drone: 18, tabla: 26, lessons: 46, listen: 22, today: 38, words: 20 };

export function plan(wide: number, high: number): Plan {
  if (wide < 600 && high > wide) return phone(wide, high);
  if (wide / high < 1.15) return tall(wide, high);
  const u = Math.min(high / 900, wide / 1180);
  const low = high < 520;
  const at = (w: { id: string; x: number; y: number }) => (low ? LOW[w.id] : [w.x, w.y]);
  const horn = (x: number): Lens => ({ x: x * wide, y: Math.min(316 * u + (high - 900 * u) * 0.5, high * 0.48), size: 204 * u });
  const over = 0.335 * wide;
  const box = { x: 0.5 * wide + 44 * u, y: high - 76 * u, half: 196 * u, goes: [0, over, over, over, over] as const };
  const ring = { x: Math.min(0.445 * wide, 0.835 * wide - 562 * u), y: Math.min(366 * u + (high - 900 * u) * 0.35, high * 0.42), rx: 282 * u, ry: 282 * u };
  return {
    kind: "wide", low, wide, high, unit: u, first: u,
    ways: WAYS.map((w) => ({ x: at(w)[0] * wide, y: at(w)[1] * u, half: w.half * u, nail: -24 * u })),
    beads: BEADS.map((b) => ({ ...b, x: b.x * wide, y: b.y * u * (low ? 0.72 : 1), half: b.half * u, nail: -24 * u })),
    rope: null,
    horn: [horn(0.5), horn(0.835), horn(0.835), horn(0.835), horn(0.835)],
    laya: { ring, ball: 21 * u, words: 46 * u, faces: [{ x: ring.x + 126 * u, y: ring.y + 16 * u, size: 124 * u }, { x: ring.x - 118 * u, y: ring.y + 4 * u, size: 150 * u }] },
    loom: { top: 98 * u, bottom: high - (low ? 176 : 262 * u), part: (low ? 60 : 84) * u, gourd: { x: 44 * u, y: low ? 0.3 * high : 412 * u + (high - 900 * u) * 0.5, size: 232 * u }, ball: 326 * u, rest: 440 * u, run: 150 * u },
    box, pipe: { x: box.x + over, y: box.y }, girl: { x: box.x - 20 * u, y: box.y - 47 * u, size: 140 * u },
    run: 215 * u, voice: high * 0.44,
    shown: { from: 0.065 * wide, to: 0.655 * wide, y: high - 490 * u, high: 250 * u, thick: 8.5 * u },
    kept: { from: 0.655 * wide, to: 0.968 * wide, y: high - (low ? 246 : 196) * u, high: 84 * u, thick: 6.5 * u },
  };
}

function tall(wide: number, high: number): Plan {
  const u = Math.min(wide / 960, high / 1300);
  const s = 0.86 * u;
  const horn = { x: 0.5 * wide, y: Math.max(560 * u, high * 0.46), size: 250 * u };
  const over = 0.27 * wide;
  const box = { x: horn.x + 50 * u, y: high - 82 * u, half: 214 * u, goes: [0, over, over, over, over] as const };
  const ring = { x: 0.5 * wide, y: Math.max(420 * u, high * 0.35), rx: 330 * u, ry: 330 * u };
  return {
    kind: "tall", low: false, wide, high, unit: u, first: Math.min(u, wide / 760),
    ways: WAYS.map((w) => ({ x: TALL[w.id][0] * wide, y: TALL[w.id][1] * u, half: w.half * s, nail: -24 * u })),
    beads: BEADS.map((b) => ({ ...b, x: b.x * wide, y: b.on ? (b.y / (WAYS.find((w) => w.id === b.on)?.y ?? 1)) * TALL[b.on][1] * u : Math.min(b.y, 300) * u, half: b.half * s, nail: -24 * u })),
    rope: null,
    horn: [horn, { ...horn, x: 0.77 * wide }, { x: 0.95 * wide, y: high * 0.52, size: 186 * u }, { x: 1.3 * wide, y: high * 0.62, size: 176 * u }, { x: 0.97 * wide, y: high * 0.4, size: 190 * u }],
    laya: { ring, ball: 24 * u, words: 52 * u, faces: [{ x: ring.x + 148 * u, y: ring.y + 18 * u, size: 146 * u }, { x: ring.x - 138 * u, y: ring.y + 4 * u, size: 176 * u }] },
    loom: { top: 130 * u, bottom: high - 330 * u, part: 92 * u, gourd: { x: 16 * u, y: high * 0.4, size: 220 * u }, ball: 270 * u, rest: 380 * u, run: 130 * u },
    box, pipe: { x: box.x, y: box.y }, girl: { x: box.x - 40 * u, y: box.y - 51 * u, size: 160 * u },
    run: 190 * u, voice: high * 0.42,
    shown: { from: 0.07 * wide, to: 0.93 * wide, y: high * 0.27, high: 265 * u, thick: 8.5 * u },
    kept: { from: 0.77 * wide, to: 0.96 * wide, y: high - 250 * u, high: 84 * u, thick: 6.5 * u },
  };
}

function phone(wide: number, high: number): Plan {
  const k = wide / 390;
  const u = 0.72 * k;
  const step = 106 * k;
  const y = 66;
  const ways = WAYS.map((w, i) => {
    const half = w.half * 0.49 * k;
    return { x: 62 * k + i * step, y: y + THREADS[w.id] * k - w.tie[1] * half, half, nail: y };
  });
  // a ball between every two things
  const beads = BEADS.filter((b) => !b.on).slice(0, WAYS.length - 1).map((b, i) => ({
    ...b, x: 62 * k + (i + 0.52) * step, y: y + [34, 58, 26, 62, 30][i] * k, half: b.half * 0.44 * k, nail: y,
  }));
  // what the words and the button need below, then the line that was kept, and the horn gets the rest
  const words = 106 + 0.252 * wide;
  const [top, bottom] = [y + 156 * k, high - words - 92];
  const size = Math.min(0.4 * wide, Math.max(74 * k, (bottom - top) / 2.1));
  const home = { x: wide * 0.56, y: (top + bottom) / 2, size };
  // the necklace gets what the header and the words leave, and is taller than wide so that both drums can be big
  const room = high - 62 - 251 - 76 * k;
  const ry = Math.min(196 * k, room / 2);
  const rx = Math.min(142 * k, ry * 0.95);
  const ring = { x: wide / 2, y: 62 + 38 * k + ry, rx, ry };
  return {
    kind: "phone", low: false, wide, high, unit: u, first: wide / 740,
    ways, beads,
    rope: { y, most: Math.max(0, 62 * k * 2 + (WAYS.length - 1) * step - wide) },
    horn: [home, { x: wide * 0.99, y: high * 0.4, size: 0.37 * wide }, { x: wide * 1.24, y: high * 0.3, size: 0.34 * wide }, { x: wide * 1.35, y: high - 122, size: 0.24 * wide }, { x: 1.17 * wide, y: high * 0.36, size: 0.34 * wide }],
    laya: { ring, ball: 11.5 * k, words: 26 * k, faces: [{ x: ring.x + 0.36 * rx, y: ring.y - 0.33 * ry, size: 0.51 * Math.min(rx, 0.8 * ry) }, { x: ring.x - 0.27 * rx, y: ring.y + 0.27 * ry, size: 0.63 * Math.min(rx, 0.8 * ry) }] },
    loom: { top: 66, bottom: high - 292, part: 50 * k, gourd: { x: -26 * k, y: 66 + (high - 358) * 0.56, size: 112 * k }, ball: 104 * k, rest: 158 * k, run: 74 * k },
    box: null, pipe: { x: wide + 60 * u, y: home.y + size * 1.35 }, girl: { x: 0.812 * wide, y: high, size: 0.19 * wide },
    run: 112 * k, voice: high * 0.36,
    shown: { from: 24, to: wide - 24, y: 66 + (high - 66 - 292) / 2, high: Math.min(0.4 * wide, high - 66 - 292 - 110), thick: 5.6 * k },
    kept: { from: 84, to: wide - 24, y: high - words - 52, high: 46, thick: 4.6 * k },
  };
}
