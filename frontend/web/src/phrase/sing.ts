/**
 * Sings a phrase, in whatever Sa it is in: one voice that follows the contour, so every glide is there. A plain flute-like tone
 * for now, until the engine has a voice of its own.
 */

import type { Phrase } from "./phrase";

/** Steps between two values of the curves, in seconds. The contour has one point every ten milliseconds. */
const EVERY = 0.01;

export function sing(context: AudioContext, phrase: Phrase, at: number, out: AudioNode, speed = 1): number {
  const { cents, db } = phrase.contour;
  const lasts = (cents.length * EVERY) / speed;
  const pitch = new Float32Array(cents.length);
  let last = cents.find((c) => c !== null) ?? 0;
  cents.forEach((c, i) => {
    last = c ?? last;
    pitch[i] = phrase.sa_hz * 2 * 2 ** (last / 1200);
  });
  const loud = Float32Array.from(db, (d, i) => (cents[i] === null ? 0 : 10 ** (d / 20)));
  loud[loud.length - 1] = 0;

  const tone = new OscillatorNode(context, {
    type: "custom",
    periodicWave: context.createPeriodicWave(new Float32Array(9), new Float32Array([0, 1, 0.42, 0.2, 0.1, 0.045, 0.03, 0.012, 0.008])),
  });
  const breath = new AudioBufferSourceNode(context, { buffer: hiss(context), loop: true });
  const throat = new BiquadFilterNode(context, { type: "bandpass", Q: 7 });
  const air = new GainNode(context, { gain: 0.16 });
  const level = new GainNode(context, { gain: 0 });
  tone.frequency.setValueCurveAtTime(pitch, at, lasts);
  throat.frequency.setValueCurveAtTime(pitch, at, lasts);
  level.gain.setValueCurveAtTime(loud, at, lasts);
  tone.connect(level);
  breath.connect(throat).connect(air).connect(level);
  level.connect(out);
  tone.start(at);
  breath.start(at);
  tone.stop(at + lasts);
  breath.stop(at + lasts);
  return lasts;
}

let noise: AudioBuffer | null = null;
function hiss(context: AudioContext): AudioBuffer {
  if (noise?.sampleRate === context.sampleRate) return noise;
  noise = context.createBuffer(1, context.sampleRate * 2, context.sampleRate);
  const x = noise.getChannelData(0);
  for (let i = 0; i < x.length; i++) x[i] = Math.random() * 2 - 1;
  return noise;
}
