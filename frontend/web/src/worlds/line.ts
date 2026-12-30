/**
 * A phrase, in the language of Bol. The line the letters hang from is the voice: it rises and falls with the melody, a step is
 * a sharp bend and a meend a long slope. A letter is as wide as its note lasts. While it is sung, the ink swells where the
 * voice is, and the swelling runs along the line without a break, as the voice does.
 */

import { CROWN, LETTERS, LINE, type Pose, thick, trace } from "../letters/letters";
import type { Phrase, Swara } from "../phrase/phrase";

export type Look = { field: string; ink: string };
const SAID: Record<string, string> = { S: "sa", r: "re", R: "re", g: "ga", G: "ga", m: "ma", M: "ma", P: "pa", d: "dha", D: "dha", n: "ni", N: "ni" };
const LETTER: Record<string, string> = { r: "R", g: "G", M: "m", d: "D", n: "N" };

/** On either side of a note the voice is on its way, in milliseconds. The letter stands between; there is only the line. */
const ROAD = 48;
const THIN = 0.3;

type Note = Swara & { x: number; width: number; heat: number };
type Row = { from: number; to: number; notes: Note[]; y: number; height: number };

const clamp = (v: number, low: number, high: number) => Math.min(high, Math.max(low, v));
const smooth = (x: number) => x * x * (3 - 2 * x);

export class Line {
  private rows: Row[] = [];
  private matras = 0;
  private readonly low: number;
  private readonly high: number;
  private readonly length: number;

  constructor(
    private readonly ctx: CanvasRenderingContext2D,
    private readonly phrase: Phrase,
  ) {
    this.length = phrase.contour.cents.length * 10;
    const sung = phrase.contour.cents.filter((c): c is number => c !== null);
    this.low = Math.min(...sung);
    this.high = Math.max(...sung);
  }

  /** `now` is the moment being heard, in milliseconds of the phrase; null while it is quiet. */
  draw(now: number | null, w: number, h: number, look: Look, still: boolean): void {
    const { ctx } = this;
    this.cut(w > 1.15 * h ? 8 : 4);
    ctx.fillStyle = look.field;
    ctx.fillRect(0, 0, w, h);
    const low = Math.round(Math.max(0.11 * h, 0.13 * Math.min(w, h)));
    const side = 0.05 * w;
    const loud = now === null ? 0 : this.loud(now);
    let all = 0;
    const weights = this.rows.map((row) => {
      let warm = 0;
      for (const n of row.notes) {
        // the swelling slides over from one letter to the next as the voice goes
        const near = now === null ? 0 : smooth(clamp((now - n.start_ms) / 140 + 0.5, 0, 1)) * smooth(clamp((n.end_ms - now) / 140 + 0.5, 0, 1));
        n.heat = near * loud;
        warm = Math.max(warm, n.heat);
      }
      const weight = 1 + (still || this.rows.length < 2 ? 0 : 0.6 * warm);
      all += weight;
      return weight;
    });
    const top = 0.04 * h;
    let y = top;
    this.rows.forEach((row, i) => {
      row.y = y;
      row.height = ((h - low - top) * weights[i]) / all;
      y += row.height;
      const wide = row.notes.map((n) => (n.end_ms - n.start_ms) * (still ? 1 : 1 + 0.8 * n.heat));
      const sum = wide.reduce((a, b) => a + b, 0);
      let x = side;
      row.notes.forEach((n, k) => {
        n.x = x;
        n.width = ((w - 2 * side) * wide[k]) / sum;
        x += n.width;
      });
      this.row(row, w, look, now !== null && now >= row.from && now < row.to ? now : null, loud);
    });
    const here = now === null ? undefined : this.phrase.swaras.find((n) => now >= n.start_ms && now < n.end_ms);
    if (here) {
      ctx.fillStyle = look.ink;
      ctx.font = `700 ${Math.round(low * 0.5)}px "Anek Latin", sans-serif`;
      ctx.fillText(SAID[here.name], side, h - low * 0.32);
    }
  }

  /** A row holds this many matras: half a cycle where there is room, a quarter on a phone held upright. */
  private cut(matras: number): void {
    if (matras === this.matras) return;
    this.matras = matras;
    const { timing, swaras } = this.phrase;
    const beats = timing?.beats ?? [{ at_ms: 0 }];
    const cuts = beats.filter((_, i) => i % matras === 0).map((b) => b.at_ms);
    if (cuts[cuts.length - 1] < this.length - ROAD * 2) cuts.push(this.length);
    this.rows = cuts.slice(1).map((to, i) => ({
      from: cuts[i],
      to,
      y: 0,
      height: 0,
      notes: swaras.filter((s) => s.start_ms >= cuts[i] && s.start_ms < to).map((s) => ({ ...s, x: 0, width: 0, heat: 0 })),
    }));
  }

  private loud(at: number): number {
    const { db } = this.phrase.contour;
    return clamp(10 ** ((db[clamp(Math.floor(at / 10), 0, db.length - 1)] + 14) / 20), 0, 1);
  }

  /** How far under the highest note the voice is, 0 to 1. */
  private under(at: number): number {
    const { cents } = this.phrase.contour;
    const i = clamp(at / 10 - 0.5, 0, cents.length - 1.001);
    const a = cents[Math.floor(i)] ?? cents[Math.ceil(i)] ?? this.low;
    const b = cents[Math.ceil(i)] ?? a;
    return (this.high - (a + (b - a) * (i % 1))) / Math.max(1, this.high - this.low);
  }

  private row(row: Row, w: number, look: Look, now: number | null, loud: number): void {
    const { notes } = row;
    if (!notes.length) return;
    const { ctx } = this;
    const open = row.height * 0.94;
    // an octave may take a third of the row, and a letter keeps a height it can be read at
    const rise = Math.min(0.36 * open, ((this.high - this.low) / 1200) * open);
    const wing = w * 0.62;
    const size = Math.min((open - rise) * (LINE / CROWN), wing);
    const top = row.y + (open - rise - size * (CROWN / LINE)) / 2 + size * (CROWN / LINE - 1);
    const first = notes[0];
    const last = notes[notes.length - 1];
    const end = last.x + last.width;
    const time = (n: Note, x: number) => n.start_ms + clamp((x - n.x) / n.width, 0, 1) * (n.end_ms - n.start_ms);
    const pose: Pose = { x: 0, y: top, width: 0, height: size, weight: 0, lean: 0, belly: 0, swing: 0, waves: 1, from: first.x, to: end };
    ctx.fillStyle = look.ink;
    ctx.beginPath();
    for (const n of notes) {
      const road = (n.width * ROAD) / (n.end_ms - n.start_ms);
      const [left, right] = [n.x + road, n.x + n.width - road];
      pose.x = left;
      pose.width = right - left;
      pose.weight = THIN + (1 - THIN) * n.heat;
      pose.bend = (x) => rise * this.under(time(n, clamp(x, left, right)));
      trace(ctx, LETTERS[LETTER[n.name] ?? n.name], pose);
      // a dot under the letter is the octave below, one over it the octave above
      if (n.octave !== 0) {
        const r = size * (0.028 + 0.03 * pose.weight);
        const x = n.x + n.width * 0.5;
        const y = pose.bend(x) + (n.octave < 0 ? top + size + 2.6 * r : top - 0.3 * size);
        ctx.moveTo(x + r, y);
        ctx.arc(x, y, r, 0, 7);
      }
    }
    ctx.fill();

    // the voice itself, over the tops of the letters and across the roads between them
    const step = Math.max(2, w / 500);
    const count = Math.ceil((end - first.x) / step);
    const upper: number[] = [];
    const under: number[] = [];
    let k = 0;
    const at = (x: number) => {
      while (k < notes.length - 1 && x >= notes[k + 1].x) k++;
      while (k > 0 && x < notes[k].x) k--;
      return time(notes[k], x);
    };
    const sung = now === null ? null : this.place(notes, now);
    for (let i = 0; i <= count; i++) {
      const x = first.x + ((end - first.x) * i) / count;
      const t = at(x);
      const n = notes[k];
      const road = (n.width * ROAD) / (n.end_ms - n.start_ms);
      // the weight goes over from one letter's to the next's on the road
      const other = x - n.x < road ? notes[k - 1] : n.x + n.width - x < road ? notes[k + 1] : undefined;
      const share = other ? 0.5 - 0.5 * smooth(clamp(Math.min(x - n.x, n.x + n.width - x) / road, 0, 1)) : 0;
      const heat = n.heat + ((other?.heat ?? n.heat) - n.heat) * share;
      const half = (thick(THIN + (1 - THIN) * heat) * size) / 2;
      const y = top + half + rise * this.under(t);
      const slope = (rise * (this.under(at(x + 1)) - this.under(at(x - 1)))) / 2;
      const long = Math.hypot(1, slope);
      const swell = sung === null ? 0 : loud * size * 0.075 * Math.exp(-(((x - sung) / (size * 0.16)) ** 2));
      const [nx, ny] = [slope / long, 1 / long];
      upper.push(x + nx * (half + swell), y - ny * (half + swell));
      under.push(x - nx * (half + swell), y + ny * (half + swell));
    }
    ctx.beginPath();
    ctx.moveTo(upper[0], upper[1]);
    for (let i = 2; i < upper.length; i += 2) ctx.lineTo(upper[i], upper[i + 1]);
    for (let i = under.length - 2; i >= 0; i -= 2) ctx.lineTo(under[i], under[i + 1]);
    ctx.fill();
  }

  private place(notes: Note[], now: number): number {
    const n = notes.find((one) => now < one.end_ms) ?? notes[notes.length - 1];
    return n.x + clamp((now - n.start_ms) / (n.end_ms - n.start_ms), 0, 1) * n.width;
  }
}
