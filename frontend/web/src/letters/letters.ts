/** Letters as points. Any weight and width between the four corners of the font, and then bent, squeezed or struck. */

import baked from "./anek.json";

type Baked = { em: number; letters: Record<string, { text: string; how: string; wide: number[]; at: number[][] }> };

/** The line that Devanagari letters hang from, in font units; the feet stand on 0. */
export const LINE = 1266;
/** The highest vowel sign above it. */
export const CROWN = 1800;

export type Letter = {
  text: string;
  how: Uint8Array;
  points: Float32Array;
  wide: readonly [number, number, number, number];
  /** How far a dot or a vowel sign stands out past the end of the letter's line, as a share of its width. */
  over: number;
};

const M = 0;
const L = 1;
const Q = 2;
const Z = 3;

/** a + w b + u c + w u d, for each number: w is the weight and u the width, both 0 to 1. */
function corners([thinNarrow, thinWide, fatNarrow, fatWide]: number[]): [number, number, number, number] {
  return [thinNarrow, fatNarrow - thinNarrow, thinWide - thinNarrow, fatWide - fatNarrow - thinWide + thinNarrow];
}

/** The top edge of the line at each corner. The font lets it wander by a few units; here every letter hangs from one height. */
const TOP = corners([1271, 1230, 1308, 1266]);

/** How thick the line is at a weight, as a share of a letter's height. */
export const thick = (weight: number): number => (29 + weight * 212) / LINE;

export const LETTERS: Record<string, Letter> = Object.fromEntries(
  Object.entries((baked as Baked).letters).map(([name, { text, how, wide, at }]) => {
    const points = new Float32Array(at[0].length * 4);
    for (let i = 0; i < at[0].length; i++) points.set(corners([at[0][i], at[1][i], at[2][i], at[3][i]]), i * 4);
    const over = Math.max(...at.map((one, i) => Math.max(...one.filter((_, k) => k % 2 === 0)) / wide[i] - 1));
    return [name, { text, how: Uint8Array.from(how, (c) => "MLQZ".indexOf(c)), points, wide: corners(wide), over }];
  }),
);

export const wideness = (l: Letter, weight: number, width: number): number =>
  l.wide[0] + weight * l.wide[1] + width * (l.wide[2] + weight * l.wide[3]);

/** How a letter stands on the canvas. */
export type Pose = {
  /** The left end of its line. */
  x: number;
  y: number;
  /** Width of the whole letter and height from its feet to its line, in pixels. */
  width: number;
  height: number;
  weight: number;
  /** Forward lean, as a slope. */
  lean: number;
  /** The belly drops by this many pixels, as under a stroke of the left hand. */
  belly: number;
  /** The line swings by this many pixels, with this many half waves across the row, and where the row begins and ends. */
  swing: number;
  waves: number;
  from: number;
  to: number;
  /** A finger on the page: the ink gives way around it, by `push` pixels within about `reach`. */
  touch?: { x: number; y: number; push: number; reach: number } | null;
  /** The line itself bends: how far down it hangs at a place on the page, in pixels. What hangs from it goes along. */
  bend?: ((x: number) => number) | null;
};

/** Adds the letter's shape to the path being drawn. */
export function trace(ctx: CanvasRenderingContext2D, letter: Letter, p: Pose): void {
  const sy = p.height / LINE;
  // first the font's own width, then rubber for the rest
  const narrow = wideness(letter, p.weight, 0);
  const wide = wideness(letter, p.weight, 1);
  const u = Math.min(1, Math.max(0, (p.width / sy - narrow) / (wide - narrow)));
  const natural = wideness(letter, p.weight, u);
  const sx = p.width / natural;
  const { how, points } = letter;
  const w = p.weight;
  const wu = w * u;
  const k = (Math.PI * p.waves) / Math.max(1, p.to - p.from);
  const level = LINE / (TOP[0] + w * TOP[1] + u * TOP[2] + wu * TOP[3]);
  const touch = p.touch && p.touch.push > 0.5 ? p.touch : null;
  const near = touch ? 1 / (touch.reach * touch.reach) : 0;
  let i = 0;
  let X = 0;
  let Y = 0;
  const next = () => {
    const x = points[i] + w * points[i + 1] + u * points[i + 2] + wu * points[i + 3];
    const y = level * (points[i + 4] + w * points[i + 5] + u * points[i + 6] + wu * points[i + 7]);
    i += 8;
    const up = y / LINE;
    const across = x / natural;
    X = p.x + x * sx + p.lean * (y - LINE * 0.5) * sy;
    Y = p.y + p.height - y * sy;
    if (p.belly) Y += p.belly * (1 - up) * 4 * across * (1 - across);
    if (p.swing) Y += p.swing * Math.sin(k * (X - p.from));
    if (p.bend) Y += p.bend(X);
    if (touch) {
      const dx = X - touch.x;
      const dy = Y - touch.y;
      const far = (dx * dx + dy * dy) * near;
      if (far < 6) {
        const push = (touch.push * Math.exp(-far)) / Math.sqrt(far + 0.04) / touch.reach;
        X += dx * push;
        Y += dy * push;
      }
    }
  };
  for (const c of how) {
    if (c === Z) {
      ctx.closePath();
      continue;
    }
    next();
    if (c === M) ctx.moveTo(X, Y);
    else if (c === L) ctx.lineTo(X, Y);
    else if (c === Q) {
      const cx = X;
      const cy = Y;
      next();
      ctx.quadraticCurveTo(cx, cy, X, Y);
    }
  }
}
