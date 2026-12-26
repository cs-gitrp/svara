/**
 * What the room sounds like when you touch it. Every sound is made once, here, as a short recording; playing one costs the audio
 * thread almost nothing. All of it is tuned to the room's Sa and to the five notes of Bhoop, so that nothing you brush can clash.
 */

import type { Phrase } from "../phrase/phrase";
import { sing } from "../phrase/sing";

/** Sa re ga pa dha, in just intonation. */
const FIVE = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3] as const;
/** Which of the seven petals each of them is. */
const PETAL = [0, 1, 2, 4, 5] as const;
export const SCALE = [1, 9 / 8, 5 / 4, 45 / 32, 3 / 2, 5 / 3, 15 / 8] as const;

export type Voice = "pluck" | "bell" | "skin" | "thud";

export const step = (n: number): { ratio: number; petal: number } => {
  const octave = Math.floor(n / FIVE.length);
  const i = n - octave * FIVE.length;
  return { ratio: FIVE[i] * 2 ** octave, petal: PETAL[i] };
};

/** The room's Sa, in hertz. */
export const SA = 293.66;
/** After this many touches in a few seconds the room has grown quiet. */
const TIRED = 14;
/** As many sounds as are kept once they are made. */
const KEPT = 80;

export class Strings {
  /** The one audio clock of the page; the engine plays on it too. */
  context: AudioContext | null = null;
  private out: GainNode | null = null;
  private readonly made = new Map<string, AudioBuffer>();
  private lately = 0;
  private last = 0;
  muted = false;

  /** From a tap or a key: a browser gives no sound before. */
  wake(): void {
    if (!this.context) {
      const context = new AudioContext({ latencyHint: "interactive" });
      this.context = context;
      const soft = new BiquadFilterNode(context, { type: "highshelf", frequency: 3200, gain: -7 });
      const room = new ConvolverNode(context, { buffer: hall(context) });
      const wet = new GainNode(context, { gain: 0.22 });
      this.out = new GainNode(context, { gain: 0.5 });
      this.out.connect(soft).connect(context.destination);
      soft.connect(room).connect(wet).connect(context.destination);
    }
    if (this.context.state !== "running") this.context.resume().catch(() => {});
  }

  get awake(): boolean {
    return this.context?.state === "running";
  }

  get now(): number {
    return this.context?.currentTime ?? 0;
  }

  /** `ratio` from Sa, `force` 0 to 1, `side` -1 to 1, `after` seconds from now. A tease grows quieter the more there are of them. */
  play(voice: Voice, ratio: number, force: number, side = 0, after = 0, tease = false): void {
    const { context, out } = this;
    if (!context || !out || this.muted || context.state !== "running") return;
    let gain = 0.25 + 0.75 * Math.min(1, force);
    if (tease) {
      const t = context.currentTime;
      this.lately = Math.max(0, this.lately - (t - this.last) * 2.2) + 1;
      this.last = t;
      if (this.lately > TIRED * 2) return;
      gain *= 0.5 / (1 + (this.lately / TIRED) ** 2);
    }
    const key = `${voice}${ratio.toFixed(4)}`;
    let buffer = this.made.get(key);
    if (!buffer) {
      buffer = make(context, voice, SA * ratio);
      this.made.set(key, buffer);
      // strings can be tuned to anything: only the latest sounds are kept
      if (this.made.size > KEPT) this.made.delete(this.made.keys().next().value as string);
    }
    const source = new AudioBufferSourceNode(context, { buffer });
    source
      .connect(new GainNode(context, { gain }))
      .connect(new StereoPannerNode(context, { pan: Math.max(-0.8, Math.min(0.8, side * 0.7)) }))
      .connect(out);
    source.start(context.currentTime + after);
  }

  /** Sings a phrase and says when it began and how long it is, in seconds of the audio clock. */
  sing(phrase: Phrase): { at: number; long: number } | null {
    const { context, out } = this;
    if (!context || !out) return null;
    const at = context.currentTime + 0.08;
    const voice = new GainNode(context, { gain: 0.6 });
    voice.connect(out);
    return { at, long: sing(context, phrase, at, voice) };
  }

  /** What is being heard at this moment, and not what is being made. */
  get heard(): number {
    const c = this.context;
    return c ? c.currentTime - (c.outputLatency || c.baseLatency || 0) : 0;
  }

  end(): void {
    this.context?.close().catch(() => {});
    this.context = null;
  }
}

function make(context: BaseAudioContext, voice: Voice, hz: number): AudioBuffer {
  const rate = context.sampleRate;
  const long = Math.ceil(rate * (voice === "bell" ? 2.6 : voice === "pluck" ? 1.9 : 0.7));
  const buffer = new AudioBuffer({ length: long, sampleRate: rate });
  const to = buffer.getChannelData(0);
  if (voice === "pluck") pluck(to, rate, hz);
  else ring(to, rate, hz, PARTS[voice]);
  let top = 0;
  for (const v of to) top = Math.max(top, Math.abs(v));
  const fade = Math.floor(rate * 0.06);
  for (let i = 0; i < long; i++) to[i] *= (0.7 / top) * Math.min(1, (long - i) / fade);
  return buffer;
}

/** A string: a burst that runs round a loop as long as one wave and gets duller each time (Karplus and Strong, 1983). */
export function pluck(to: Float32Array, rate: number, hz: number): void {
  const period = rate / hz;
  const whole = Math.floor(period - 0.6);
  // the part of a sample that is left over goes into an all-pass, or high strings would be out of tune
  const part = period - 0.5 - whole;
  const c = (1 - part) / (1 + part);
  const raw = new Float32Array(whole);
  let seed = 7;
  let soft = 0;
  for (let i = 0; i < whole * 2; i++) {
    // a fingertip, not a pick: a soft burst
    seed = (seed * 16807) % 2147483647;
    soft += 0.3 * ((seed / 2147483647) * 2 - 1 - soft);
    raw[i % whole] = soft;
  }
  const finger = Math.floor(whole * 0.23);
  const line = raw.map((v, i) => v - 0.9 * raw[(i + whole - finger) % whole]);
  const mean = line.reduce((x, y) => x + y, 0) / whole;
  const keep = 10 ** (-3 / (hz * 2.6));
  let [last, inn, out] = [0, 0, 0];
  for (let i = 0, at = 0; i < to.length; i++, at = (at + 1) % whole) {
    const now = i < whole ? line[at] - mean : line[at];
    const duller = keep * 0.5 * (now + last);
    last = now;
    out = c * duller + inn - c * out;
    inn = duller;
    line[at] = out;
    to[i] = now * Math.min(1, i / (rate * 0.0015));
  }
}

type Part = { at: number; loud: number; long: number };
const PARTS: Record<Exclude<Voice, "pluck">, readonly Part[]> = {
  bell: [
    { at: 1, loud: 1, long: 1.5 }, { at: 1.003, loud: 0.5, long: 1.4 }, { at: 2.01, loud: 0.5, long: 0.9 },
    { at: 2.99, loud: 0.28, long: 0.6 }, { at: 4.17, loud: 0.16, long: 0.35 }, { at: 5.43, loud: 0.09, long: 0.2 },
  ],
  skin: [
    { at: 1, loud: 1, long: 0.34 }, { at: 2, loud: 0.62, long: 0.26 }, { at: 3.01, loud: 0.4, long: 0.18 },
    { at: 4, loud: 0.2, long: 0.1 }, { at: 5.03, loud: 0.1, long: 0.07 },
  ],
  thud: [{ at: 0.25, loud: 1, long: 0.2 }, { at: 0.41, loud: 0.4, long: 0.08 }],
};

function ring(to: Float32Array, rate: number, hz: number, parts: readonly Part[]): void {
  for (const { at, loud, long } of parts) {
    // a pointer that turns and gets shorter: twenty times quicker than a sine and a power for every sample, so nothing waits for it
    const turn = (2 * Math.PI * hz * at) / rate;
    const less = Math.exp(-4.6 / (long * 1.6 * rate));
    const [c, s] = [Math.cos(turn) * less, Math.sin(turn) * less];
    let [x, y] = [loud, 0];
    for (let i = 0; i < to.length; i++) {
      to[i] += y * Math.min(1, i / (0.0025 * rate));
      [x, y] = [x * c - y * s, x * s + y * c];
    }
  }
}

/** A small warm room, made of noise that dies away. */
function hall(context: BaseAudioContext): AudioBuffer {
  const rate = context.sampleRate;
  const long = Math.floor(rate * 1.4);
  const buffer = new AudioBuffer({ length: long, numberOfChannels: 2, sampleRate: rate });
  let seed = 11;
  for (let c = 0; c < 2; c++) {
    const to = buffer.getChannelData(c);
    let soft = 0;
    for (let i = 0; i < long; i++) {
      seed = (seed * 16807) % 2147483647;
      const t = i / long;
      soft += (0.5 - 0.42 * t) * ((seed / 2147483647) * 2 - 1 - soft);
      to[i] = soft * (1 - t) ** 3 * Math.min(1, i / (rate * 0.008));
    }
  }
  return buffer;
}
