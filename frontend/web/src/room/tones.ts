/**
 * One colour gives the whole room its tones. Everything is made in OKLCH, where the same lightness looks equally light in every
 * hue, so words keep their contrast whichever note is chosen.
 */

export type Rgb = readonly [number, number, number];
/** A colour you can choose: a hue in degrees and how strong it is, 0 to 1. */
export type Accent = { hue: number; strength: number };

export const NOTES = ["sa", "re", "ga", "ma", "pa", "dha", "ni"] as const;

type Preset = Accent & { name: string; /** The hue of the horn and the first wool, and of the second. */ horn: number; gold: number };
/** The seven beads. The partners are picked by eye; any other hue takes its partners from its two neighbours here. */
export const PRESETS: readonly Preset[] = [
  { name: "Coral", hue: 32, strength: 1, horn: 352, gold: 88 },
  { name: "Marigold", hue: 82, strength: 1, horn: 12, gold: 200 },
  { name: "Leaf", hue: 135, strength: 1, horn: 35, gold: 92 },
  { name: "Teal", hue: 182, strength: 1, horn: 2, gold: 84 },
  { name: "Sky", hue: 238, strength: 1, horn: 34, gold: 90 },
  { name: "Violet", hue: 300, strength: 1, horn: 66, gold: 352 },
  { name: "Pink", hue: 354, strength: 1, horn: 24, gold: 84 },
];

export type Theme = { ground: number; colour: number; ink: number };
/** How light the room is. */
export const THEMES = {
  day: { ground: 0.805, colour: 0.115, ink: 0.23 },
  dusk: { ground: 0.4, colour: 0.095, ink: 0.965 },
} as const satisfies Record<string, Theme>;

/** The order in which the shaders know them. */
export const TONES = ["wall", "glow", "deep", "ink", "horn", "gold", "pale", "you"] as const;
export type Tone = (typeof TONES)[number];
export type Tones = Record<Tone, Rgb>;

const rad = Math.PI / 180;

/** Linear light, not yet fitted to what a screen can show. */
function light(l: number, c: number, h: number): Rgb {
  const a = c * Math.cos(h * rad);
  const b = c * Math.sin(h * rad);
  const x = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const y = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const z = (l - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [
    4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z,
    -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
    -0.0041960863 * x - 0.7034186147 * y + 1.707614701 * z,
  ];
}

/** The colour as asked for, or with only as much strength taken away as the screen needs. */
export function oklch(l: number, c: number, h: number): Rgb {
  const fits = (rgb: Rgb) => rgb.every((v) => v >= -0.0005 && v <= 1.0005);
  let [low, high] = [0, c];
  let best = light(l, c, h);
  if (!fits(best)) {
    for (let i = 0; i < 18; i++) {
      const mid = (low + high) / 2;
      const now = light(l, mid, h);
      if (fits(now)) [low, best] = [mid, now];
      else high = mid;
    }
    best = light(l, low, h);
  }
  return best.map((v) => Math.min(1, Math.max(0, v))) as unknown as Rgb;
}

const curve = (v: number) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
export const css = (rgb: Rgb): string => `#${rgb.map((v) => Math.round(curve(v) * 255).toString(16).padStart(2, "0")).join("")}`;

/** WCAG contrast. */
export function contrast(a: Rgb, b: Rgb): number {
  const of = (c: Rgb) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2] + 0.05;
  const [x, y] = [of(a), of(b)];
  return Math.max(x, y) / Math.min(x, y);
}

const around = (from: number, to: number) => ((((to - from) % 360) + 540) % 360) - 180;

/** The partners of any hue, between those of the two presets it lies between. */
function partners(hue: number): { horn: number; gold: number } {
  const h = ((hue % 360) + 360) % 360;
  const n = PRESETS.length;
  for (let i = 0; i < n; i++) {
    const a = PRESETS[i];
    const b = PRESETS[(i + 1) % n];
    const wide = (((b.hue - a.hue) % 360) + 360) % 360;
    const in_ = (((h - a.hue) % 360) + 360) % 360;
    if (in_ > wide) continue;
    const t = in_ / wide;
    return { horn: a.horn + around(a.horn, b.horn) * t, gold: a.gold + around(a.gold, b.gold) * t };
  }
  return PRESETS[3];
}

export function tones({ hue, strength }: Accent, theme: Theme = THEMES.day): Tones {
  const { horn, gold } = partners(hue);
  const dark = theme.ground < 0.6;
  const c = theme.colour * strength;
  return {
    wall: oklch(theme.ground, c, hue),
    glow: oklch(theme.ground + (dark ? 0.1 : 0.075), c * (dark ? 1.1 : 0.7), hue),
    deep: oklch(theme.ground - (dark ? 0.12 : 0.13), c * (dark ? 0.9 : 1.25), hue + 6),
    ink: oklch(theme.ink, dark ? 0.02 : 0.06 * strength, hue + 20),
    horn: oklch(bright(horn), 0.225, horn),
    gold: oklch(0.8, 0.16, gold),
    pale: oklch(0.95, 0.03, 80),
    you: oklch(0.6, 0.2, horn),
  };
}

/** Orange and yellow turn to brown unless they are lighter than the others. */
const bright = (hue: number) => 0.62 + 0.13 * Math.max(0, 1 - Math.abs(around(78, hue)) / 48);

/** All the tones as one list for a shader. */
export const list = (t: Tones): number[] => TONES.flatMap((name) => [...t[name]]);
