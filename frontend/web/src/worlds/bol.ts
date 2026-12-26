/**
 * Bol. A tabla player speaks what the hands play: dha dhin dhin dha. Here the whole screen is that writing.
 *
 * The rules, which hold everywhere in Svara:
 *
 * - **Everything hangs from a line**, as Devanagari does. The line is a string: slack in silence, ringing under the right hand,
 *   and when somebody sings it bends with the voice.
 * - **Width is time.** A letter is as wide as it lasts. Play faster and the rows pull in and lean into the run; play slower and
 *   air comes between the letters. A row keeps the tempo it was played at, so the page shows what you did.
 * - **A stroke takes its room at once** and squeezes the others; what moves afterwards is only the letting go. The left hand
 *   makes a letter wide and heavy and drops its belly, the right hand makes it ring.
 * - **Yellow is you.** Every tap is a block of your colour under the letter it was meant for, as early or late as it was. On time,
 *   the blocks close into one band.
 * - **The inks change only when you land together.**
 */

import type { Cycle } from "../bols";
import type { Note } from "../engine/svara";
import { CROWN, LETTERS, type Letter, LINE, type Pose, trace } from "../letters/letters";
import type { Moment, Tap, World } from "../stage/stage";

type Inks = { field: string; ink: string };
export const YOU = "#ffe03a";
/** Sindoor, rani, parrot, peacock. Your yellow stands at 3.2:1 or more on every one of them. */
const DAY: Inks[] = [
  { field: "#e2350e", ink: "#1f0408" },
  { field: "#d81e6b", ink: "#22031a" },
  { field: "#00875f", ink: "#01201c" },
  { field: "#0077b6", ink: "#021430" },
];
const NIGHT: Inks[] = [
  { field: "#1d0505", ink: "#ff5a2e" },
  { field: "#1f0414", ink: "#ff5f9e" },
  { field: "#03201a", ink: "#21c78e" },
  { field: "#03162b", ink: "#3fa9f5" },
];

const NEVER = Number.NEGATIVE_INFINITY;

type Cell = {
  /** What is said, for those who read Latin letters. */
  name: string;
  letter: Letter;
  /** Matras from where its row counts, and how many it lasts. */
  at: number;
  lasts: number;
  struck: number;
  force: number;
  /** The room is kept but nothing stands there: the last stroke of a tihai, which is the sam itself. */
  hole: boolean;
  /** 1 when the left hand played it. */
  bass: number;
  /** How much of the screen it takes: 1 on the sam you land on, a little on the others. */
  flood: number;
  /** Seconds in a matra when it was played; 0 until then. */
  beat: number;
  // where it stands now
  x: number;
  width: number;
  heat: number;
};
type Row = {
  cells: Cell[];
  from: number;
  to: number;
  yours: boolean;
  rang: number;
  ring: number;
  // where it stands now
  heat: number;
  x: number;
  y: number;
  height: number;
  /** The share of the page's width it takes, the air between its letters and how far it leans: the tempo, drawn. */
  share: number;
  air: number;
  lean: number;
};
type Mark = { time: number; apart: number };

const newCell = (name: string, letter: string, at = 0, lasts = 1): Cell => ({
  name, letter: LETTERS[letter] ?? LETTERS.Dha, at, lasts, struck: NEVER, force: 0.7, hole: false, bass: 0, flood: 0, beat: 0, x: 0, width: 0, heat: 0,
});
const newRow = (cells: Cell[], from: number, to: number, yours = false): Row => ({
  cells, from, to, yours, rang: NEVER, ring: 0, heat: 0, x: 0, y: 0, height: 0, share: 1, air: 0, lean: 0,
});

/** The part of a row above its line, where vowel signs stand, and the part under the feet that is yours. */
const ABOVE = (CROWN - LINE) / CROWN;
const BAND = 0.15;

const clamp = (v: number, low: number, high: number) => Math.min(high, Math.max(low, v));

export class Bol implements World {
  private readonly ctx: CanvasRenderingContext2D;
  private w = 1;
  private h = 1;
  private rows: Row[] = [];
  private poster: Row[] = [];
  /** Where the rows count from, in matras from the first sam. */
  private start = 0;
  private marks = new Map<number, Mark>();
  private inks = 0;
  private matra = -1;
  private beat = 0.6;
  /** The tempo a full row stands for: the one we last landed at. */
  private usual = 0.6;
  private round = -1;
  private strokes = 0;
  private slack = 1;
  private slackSpeed = 0;
  /** How much of the page is yours: 1 while you play. */
  private yours = 0;
  private touch: { x: number; y: number; time: number } | null = null;
  private spoken: { name: string } | null = null;
  private written = false;
  private shown: Inks | null = null;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    private readonly cycle: Cycle,
  ) {
    this.ctx = canvas.getContext("2d", { alpha: false }) as CanvasRenderingContext2D;
    this.clear();
  }

  private clear(): void {
    this.rows = [newRow([newCell("", "tap")], 0, 1)];
    this.marks.clear();
    this.matra = -1;
    this.round = -1;
    this.start = 0;
    this.written = false;
    this.spoken = null;
    this.yours = 0;
  }

  resize(width: number, height: number): void {
    this.w = width;
    this.h = height;
  }

  end(): void {}

  tap(tap: Tap): void {
    this.touch = tap.finger ? { x: tap.x * this.w, y: tap.y * this.h, time: tap.time } : null;
    this.yours = 1;
    if (tap.matra !== null && this.matra >= 0) {
      this.marks.set(Math.max(0, tap.matra), { time: tap.time, apart: clamp(tap.apart / this.beat, -0.5, 0.5) });
      return;
    }
    // before the tabla joins, every tap writes one letter of your own row
    if (tap.count === 1 || !this.rows[0].yours) this.rows = [newRow([], 0, 1, true)];
    const row = this.rows[0];
    if (row.cells.length >= 8) row.cells.shift();
    const name = tap.count % 4 === 1 ? "Tin" : "Na";
    const cell = newCell(name, name);
    row.cells.push(cell);
    this.strike(row, cell, tap.time, 0.8, 0);
    this.slackSpeed -= 6;
  }

  private strike(row: Row, cell: Cell, time: number, force: number, bass: number, flood = 0): void {
    cell.struck = time;
    cell.force = force;
    cell.bass = bass;
    cell.flood = flood;
    cell.beat = this.beat;
    // flat strokes don't ring
    const dry = ["Ti", "Te", "Ra", "Re", "Ka", "Ke", "Ki", "Kat"].includes(cell.name);
    row.rang = time;
    row.ring = dry ? 0.15 * force : force;
    this.spoken = { name: cell.name };
  }

  note(note: Note): void {
    if (note.what === "matra") {
      this.matra = note.with[0];
      this.strokes = 0;
      if (note.with[3] > 0) this.beat = 60 / note.with[3];
      if (this.matra === 0) this.sam(note.with[1]);
    } else if (note.what === "round") this.round = note.with[0];
    else if (note.what === "stopped") this.clear();
    else if (note.what === "stroke") this.stroke(note);
  }

  private sam(cycle: number): void {
    this.start = cycle * this.cycle.matras;
    for (const matra of this.marks.keys()) if (matra < this.start) this.marks.delete(matra);
    const landed = this.round >= 0;
    if (cycle === 0) this.usual = this.beat;
    if (landed) {
      this.inks = (this.inks + 1) % DAY.length;
      this.usual = this.beat;
    }
    this.round = -1;
    if (cycle > 0) this.written = true;
    let from = 0;
    this.poster = this.cycle.vibhags.map((matras, i) => {
      const to = from + matras;
      const cells = this.cycle.strokes.filter((s) => s.at >= from && s.at < to).map((s) => newCell(s.bol, s.letter, s.at, s.lasts));
      const row = newRow(cells, from, to);
      // a row goes on from how it stood, so that nothing jumps
      const old = this.poster[i];
      if (old && !landed) Object.assign(row, { share: old.share, air: old.air, lean: old.lean });
      from = to;
      return row;
    });
    this.rows = this.written ? this.poster : [this.poster[0]];
  }

  private stroke(note: Note): void {

    const bass = note.with[1] === 0 ? 0 : 1;
    if (this.round >= 0) {
      const row = this.rows[this.round];
      const cell = row?.cells.find((c) => c.struck === NEVER);
      if (cell) this.strike(row, cell, note.time, note.with[2], bass);
      return;
    }
    const row = this.poster.find((r) => this.matra >= r.from && this.matra < r.to);
    const cell = row?.cells.filter((c) => c.at >= this.matra && c.at < this.matra + 1)[this.strokes++];
    if (!row || !cell) return;
    if (!this.written && !this.rows.includes(row)) this.rows.push(row);
    const sam = this.matra === 0 && cell.at === 0;
    // the landing is the only thing that takes everything
    this.strike(row, cell, note.time, note.with[2], bass, sam ? (this.shownLanding ? 1 : 0.12) : 0);
    if (sam) this.shownLanding = false;
  }
  private shownLanding = false;

  /** The three rounds of a tihai stand there from its beginning: what is coming can be read before it is played. */
  private rounds(m: Moment): void {
    if (!m.landing || this.round < 0 || this.shownLanding) return;
    const { land, strokes } = m.landing;
    this.shownLanding = true;
    this.start = 0;
    const before = this.rows[0];
    this.rows = [0, 1, 2].map((round) => {
      const cells = strokes
        .filter((s) => s.round === round)
        .map((s) => Object.assign(newCell(s.bol, s.letter, s.at, s.lasts), { hole: s.at > land - 0.01 }));
      const last = cells[cells.length - 1];
      return Object.assign(newRow(cells, cells[0].at, last.hole ? land : last.at + last.lasts), { share: before?.share ?? 1, lean: before?.lean ?? 0 });
    });
  }

  frame(m: Moment): void {
    if (m.phase === "waiting" && (this.matra >= 0 || this.rows[0].yours)) this.clear();
    this.rounds(m);
    const { ctx, w, h } = this;
    const inks = (m.dark ? NIGHT : DAY)[this.inks];
    if (inks !== this.shown) {
      // the few words on the page use the same inks
      this.shown = inks;
      this.canvas.parentElement?.style.setProperty("--ink", inks.ink);
      this.canvas.parentElement?.style.setProperty("--field", inks.field);
    }
    ctx.fillStyle = inks.field;
    ctx.fillRect(0, 0, w, h);
    const low = Math.round(Math.max(0.11 * h, 0.13 * Math.min(w, h)));
    const side = 0.035 * w;
    const top = 0.03 * h;
    if (m.alone || m.phase === "waiting") this.yours *= Math.exp(-m.step / 0.4);
    // before the last blow everything draws in, as a body does before a jump
    const left = m.landing && m.at !== null ? m.landing.land - m.at : 9;
    const crouch = m.still ? 0 : clamp(1 - left / 0.7, 0, 1) ** 2 * 0.07 * h;
    this.arrange(m, side, top + crouch, w - 2 * side, h - low - top - 2 * crouch);
    this.hang(m);
    for (const row of this.rows) this.band(row, m);
    for (const row of this.rows) this.letters(row, m, inks);
    if (this.spoken?.name && this.matra >= 0) {
      ctx.fillStyle = inks.ink;
      ctx.font = `700 ${Math.round(low * 0.5)}px "Anek Latin", sans-serif`;
      ctx.textBaseline = "alphabetic";
      ctx.fillText(this.spoken.name.toLowerCase(), side, h - low * 0.32);
    }
  }

  /** The tempo of a row as it is drawn: the share of the width, the air, the lean. */
  private pace(row: Row, m: Moment, wound: number): void {
    const now = m.matra ?? this.beat;
    let sum = 0;
    for (const c of row.cells) sum += c.beat || now;
    const faster = row.yours || !row.cells.length ? 1 : this.usual / (sum / row.cells.length);
    const goal = faster > 1 ? Math.max(0.42, faster ** -1.6) : 1;
    const ease = m.still ? 1 : 1 - Math.exp(-m.step / 0.11);
    row.share += (goal * (1 - 0.16 * wound) - row.share) * ease;
    row.air += ((faster < 1 ? Math.min(0.5, 1 - faster ** 1.6) : 0) - row.air) * ease;
    row.lean += (clamp(1.05 * Math.log(faster), -0.24, 0.42) - row.lean) * ease;
  }

  /** Gives every row and letter its room. A letter that was just struck has the most; what is lent comes back within the matra. */
  private arrange(m: Moment, x: number, y: number, width: number, height: number): void {
    const beat = m.matra ?? this.beat;
    const { matras } = this.cycle;
    const wound = m.landing && m.at !== null ? clamp((m.at - m.landing.from) / (m.landing.land - m.landing.from), 0, 1) : 0;
    // sam can be seen coming: over the last matras the page makes room where it will fall
    const left = m.at !== null && this.written && this.round < 0 ? matras - (((m.at % matras) + matras) % matras) : 9;
    const room = m.still ? 0 : clamp(1 - left / 1.6, 0, 1) ** 2;
    const loud = m.alone ? 0.55 : 1;
    let rows = 0;
    const weights: number[] = [];
    const floods: number[] = [];
    for (const row of this.rows) {
      let warm = 0;
      let flood = 0;
      const longest = Math.max(...row.cells.map((c) => c.lasts), 0.01);
      for (const c of row.cells) {
        const since = Math.min(60, Math.max(0, m.time - c.struck));
        const share = since / beat;
        const force = c.force * loud;
        c.heat = m.still ? (share < 0.9 ? 0.35 : 0) : force * (Math.exp(-share / 0.62) + 0.1 * Math.exp(-since / 0.09) * Math.sin(since * 34));
        c.width = 0.62 * (c.lasts / longest) ** 0.7 + (c.bass ? 3.1 : 1.9) * Math.max(0, c.heat);
        if (c.flood && !m.still) {
          const all = c.flood * (70 * Math.exp(-share / 0.16) + 9 * Math.exp(-share / 0.42));
          c.width += all;
          flood += all;
        }
        if (room && c === this.rows[0].cells[0]) {
          c.width += 1.6 * room;
          flood += 0.9 * room;
        }
        warm = Math.max(warm, force * Math.exp(-share / 1.5));
      }
      row.heat = m.still ? 0.3 : warm;
      this.pace(row, m, wound);
      const weight = 0.62 + 1.25 * row.heat + flood;
      weights.push(weight);
      floods.push(clamp(flood / 6, 0, 1));
      rows += weight;
    }
    let at = y;
    this.rows.forEach((row, i) => {
      row.y = at;
      row.height = (height * weights[i]) / rows;
      at += row.height;
      if (!row.cells.length) return;
      // the landing opens a row to its full width, whatever the tempo
      const share = row.share + (1 - row.share) * floods[i];
      const lean = Math.abs(m.still ? 0 : row.lean) * Math.min(row.height * 0.8, 0.4 * width);
      const last = row.cells[row.cells.length - 1];
      const inner = Math.max(0.2 * width, Math.min(width * share, width - lean));
      const all = row.cells.reduce((sum, c) => sum + c.width, 0) + last.width * Math.max(0, last.letter.over - 0.035);
      row.x = x + lean / 2;
      let from = row.x;
      for (const c of row.cells) {
        const slot = (inner * c.width) / all;
        c.x = from;
        c.width = slot * (1 - row.air * (1 - clamp(c.heat, 0, 1)));
        from += slot;
      }
    });
  }

  /** The line everything hangs from: slack while nobody plays, tight as soon as somebody does. */
  private hang(m: Moment): void {
    const goal = m.phase === "waiting" ? 1 : 0;
    this.slackSpeed += (260 * (goal - this.slack) - 15 * this.slackSpeed) * m.step;
    this.slack += this.slackSpeed * m.step;
    if (m.still) this.slack = 0;
  }

  private feet(row: Row): { line: number; size: number; band: number } {
    // drawn tall, like the lettering of a film title, but not until it is all stem
    const band = row.yours ? 0 : BAND * row.height * this.yours;
    const body = row.height * (1 - ABOVE) * 0.94 - band;
    const widest = Math.max(1, ...row.cells.map((c) => c.width));
    const size = clamp(widest * 3.4, Math.min(body, row.height * 0.2), body);
    const line = row.y + row.height * ABOVE + (body - size) * 0.5;
    return { line, size, band };
  }

  /** Where a moment stands in a row. A row is a stretch of time: between two letters it runs evenly. */
  private place(row: Row, at: number): number {
    let c = row.cells[0];
    for (const next of row.cells) if (next.at <= at + 1e-6) c = next;
    return c.x + clamp((at - c.at) / c.lasts, -0.5, 1.5) * c.width;
  }

  private band(row: Row, m: Moment): void {
    if (row.yours || !row.cells.length || this.yours < 0.01) return;
    const { ctx, start } = this;
    const { line, size, band } = this.feet(row);
    const foot = line + size;
    const lean = m.still ? 0 : row.lean;
    const slant = (y: number) => lean * (line + size / 2 - y);
    ctx.fillStyle = YOU;
    for (let matra = Math.ceil(row.from - 0.5); matra < row.to - 0.01; matra++) {
      // one that comes early for the next sam already stands under its letter
      const mark = this.marks.get(start + matra) ?? (matra === 0 && this.round < 0 ? this.marks.get(this.cycle.matras + start) : undefined);
      if (!mark) continue;
      const since = Math.max(0, m.time - mark.time) / this.beat;
      // your hand: the whole letter at once, then it sinks into the band and stays there for the cycle
      const tall = m.still ? 0 : Math.exp(-since / 0.2);
      const top = foot + band * 0.28 - tall * (size + band * 0.28);
      const bottom = foot + band * 0.96;
      const from = this.place(row, matra + mark.apart);
      const to = Math.max(from + 3, this.place(row, matra + 1 + mark.apart));
      ctx.beginPath();
      ctx.moveTo(from + slant(bottom), bottom);
      ctx.lineTo(to + slant(bottom), bottom);
      ctx.lineTo(to + slant(top), top);
      ctx.lineTo(from + slant(top), top);
      ctx.fill();
    }
  }

  private letters(row: Row, m: Moment, inks: Inks): void {
    if (!row.cells.length) return;
    const { ctx } = this;
    const { line, size } = this.feet(row);
    const first = row.cells[0];
    const last = row.cells[row.cells.length - 1];
    ctx.fillStyle = row.yours ? YOU : inks.ink;
    if (row.height < 0.036 * this.h) {
      // too flat to be read: what is left of it is its line
      const thick = Math.max(1, row.height * 0.34);
      ctx.fillRect(first.x, row.y + (row.height - thick) / 2, last.x + last.width - first.x, thick);
      return;
    }
    const since = Math.min(60, Math.max(0, m.time - row.rang));
    const short = Math.min(this.w, this.h);
    const touched = this.touch ? Math.max(0, m.time - this.touch.time) : 9;
    const push = m.still ? 0 : 0.055 * short * Math.exp(-touched / 0.1);
    const pose: Pose = {
      x: 0, y: line, width: 0, height: size, weight: 0, lean: m.still ? 0 : row.lean, belly: 0,
      swing: m.still ? 0 : row.ring * 0.035 * size * Math.exp(-since / 0.16) * Math.sin(since * 62),
      waves: 3, from: first.x, to: last.x + last.width,
      touch: this.touch && push > 0.5 ? { x: this.touch.x, y: this.touch.y, push, reach: 0.17 * short } : null,
    };
    if (Math.abs(this.slack) > 0.002 && this.matra < 0) {
      pose.waves = 1;
      pose.swing += this.slack * 0.055 * this.h;
    }
    const calm = row.cells.length === 1 && this.matra < 0 ? 0.75 : m.alone ? 0.14 : 0.34;
    ctx.beginPath();
    for (const c of row.cells) {
      if (c.width < 1 || c.hole) continue;
      if (c.width < 0.035 * this.w) {
        // squeezed past reading: only its piece of the line is left
        ctx.rect(c.x, line, c.width + 1, size * 0.05);
        continue;
      }
      pose.x = c.x;
      pose.width = c.width;
      pose.weight = clamp(calm + (c.bass ? 0.85 : 0.55) * c.heat, 0, 1);
      const ago = Math.min(60, Math.max(0, m.time - c.struck));
      pose.belly = m.still ? 0 : c.bass * c.force * 0.16 * size * Math.exp(-ago / 0.2) * Math.cos(ago * 16);
      trace(ctx, c.letter, pose);
    }
    ctx.fill();
  }
}
