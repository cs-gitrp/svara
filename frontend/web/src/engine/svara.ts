/**
 * The page's side of the engine: starts the sound, tells it what the player did and when, and says where the pulse is now.
 *
 * There is one clock, the time at which a sound is *heard*, in seconds of the audio context. A finger lands at a moment of the
 * page's clock; {@link Clock} says what was coming out of the speaker then. So a slow phone never looks like a late player.
 */

export const SOURCE = { tap: 0, clap: 1, drum: 2, note: 3 } as const;
export type Source = keyof typeof SOURCE;

/** The numbers of `Dial` in core/svara-core/src/engine.rs. */
export const DIAL = {
  sa: 0, tanpura: 1, firstString: 2, tabla: 3, joinAfter: 4, ownBefore: 5, ownAfter: 6, air: 7, mute: 8, varyEvery: 9, jawari: 10, voice: 11, ownDrum: 12, round: 13,
} as const;
export type Dial = keyof typeof DIAL;

const WHAT = ["none", "heard", "joined", "matra", "stroke", "tihai", "round", "landed", "stopped", "struck", "sung", "held", "plucked"] as const;
export type What = (typeof WHAT)[number];

/** Something the engine did, with the time at which it is heard. The four details depend on what it is (see engine.rs). */
export type Note = { what: What; time: number; with: readonly [number, number, number, number] };

export type Place = {
  /** Matras since the first sam, or null while the tabla is silent. */
  at: number | null;
  /** Matras a second. */
  speed: number;
  /** The player's matra in seconds, once there is one. */
  matra: number | null;
  sure: number;
  habit: number;
  leads: number;
  /** The note of the dayan, in hertz. */
  note: number;
};

export type Taal = { theka: string; variations?: readonly string[] };

/** What a browser takes as leave to play sound. */
const GESTURES = ["pointerup", "touchend", "click", "keydown"] as const;
/** What the microphone hears is only looked at, and nobody's taps are in it. */
const NOBODY = 255;
const FIELDS = 6;
const RING = 256;
const STATE = 8;

type Stamp = { contextTime?: number; performanceTime?: number };

/** Turns moments of the page's clock (milliseconds) into heard time (seconds of the context), and back. */
export class Clock {
  private from = { heard: 0, page: 0 };
  private started = false;

  constructor(private readonly context: Pick<AudioContext, "currentTime" | "baseLatency"> & { outputLatency?: number; getOutputTimestamp?: () => Stamp }) {}

  /** Whether the sound has really begun to come out. */
  get running(): boolean {
    this.look();
    return this.started;
  }

  private look(): void {
    const page = performance.now();
    const stamp = this.context.getOutputTimestamp?.();
    let heard: number;
    if (stamp?.contextTime && stamp.performanceTime) heard = stamp.contextTime + (page - stamp.performanceTime) / 1000;
    else if (this.context.currentTime > 0) heard = this.context.currentTime - (this.context.outputLatency || this.context.baseLatency || 0);
    else return;
    if (!this.started) {
      this.from = { heard, page };
      this.started = true;
      return;
    }
    // the stamps jump by a few milliseconds from one look to the next; the true clock doesn't
    const guess = this.from.heard + (page - this.from.page) / 1000;
    const off = heard - guess;
    this.from = { heard: guess + (Math.abs(off) > 0.05 ? off : off * 0.05), page };
  }

  heard(page = performance.now()): number {
    this.look();
    return this.from.heard + (page - this.from.page) / 1000;
  }

  page(heard: number): number {
    return this.from.page + (heard - this.from.heard) * 1000;
  }
}

/** Reads what the audio thread wrote, whichever way it came. */
class Mail {
  private read = 0;
  private waiting: Note[] = [];
  private latest = new Float64Array(STATE + 1).fill(Number.NaN);
  private readonly copy = new Float64Array(STATE + 1);

  constructor(readonly shared: { notes: SharedArrayBuffer; state: SharedArrayBuffer } | null) {}

  put(notes: Float64Array, state: Float64Array, at: number): void {
    for (let i = 0; i < notes.length; i += FIELDS) this.waiting.push(note(notes, i));
    this.latest.set(state);
    this.latest[STATE] = at;
  }

  notes(): Note[] {
    if (!this.shared) return this.waiting.splice(0);
    const count = Atomics.load(new Int32Array(this.shared.notes, 0, 2), 0);
    const from = Math.max(this.read, count - RING);
    const all = new Float64Array(this.shared.notes, 8);
    const out: Note[] = [];
    for (let i = from; i < count; i++) out.push(note(all, (i % RING) * FIELDS));
    this.read = count;
    return out;
  }

  state(): Float64Array {
    if (!this.shared) return this.latest;
    const turn = new Int32Array(this.shared.state, 0, 2);
    const from = new Float64Array(this.shared.state, 8);
    for (let tries = 0; tries < 8; tries++) {
      const before = Atomics.load(turn, 0);
      this.copy.set(from);
      if (before % 2 === 0 && Atomics.load(turn, 0) === before) {
        this.latest.set(this.copy);
        break;
      }
    }
    return this.latest;
  }
}

function note(from: Float64Array, i: number): Note {
  return { what: WHAT[from[i]] ?? "none", time: from[i + 1], with: [from[i + 2], from[i + 3], from[i + 4], from[i + 5]] };
}

/** `context` is one that already plays something else; then it stays open when the engine ends. */
export type Start = { taal: Taal; dials?: Partial<Record<Dial, number>>; base?: string; context?: AudioContext };

export class Svara {
  private constructor(
    readonly context: AudioContext,
    readonly clock: Clock,
    private readonly node: AudioWorkletNode,
    private readonly mail: Mail,
    /** The last thing before the speaker, for a meter or a recording. */
    readonly out: GainNode,
    private readonly quiet: () => void,
    private readonly own: boolean,
  ) {}

  /** Fetch the engine ahead of the first tap, so that the tap itself only has to start the sound. */
  static async fetch(base = "/engine"): Promise<ArrayBuffer> {
    const got = await fetch(`${base}/svara.wasm`);
    if (!got.ok) throw new Error(`the engine didn't load (${got.status})`);
    return got.arrayBuffer();
  }

  /**
   * Call it from the first tap or key. A finger going *down* is not yet leave to play: browsers wait for it to lift. So the sound
   * is asked for again at every such moment, for as long as it isn't running; a phone call or another tab can also stop it later.
   */
  static async start({ taal, dials = {}, base = "/engine", context: given }: Start, engine: Promise<ArrayBuffer> = Svara.fetch(base)): Promise<Svara> {
    const context = given ?? new AudioContext({ latencyHint: "interactive" });
    const wake = () => {
      if (context.state !== "running" && context.state !== "closed") context.resume().catch(() => {});
    };
    for (const what of GESTURES) addEventListener(what, wake, { capture: true, passive: true });
    const quiet = () => {
      for (const what of GESTURES) removeEventListener(what, wake, { capture: true });
    };
    wake();
    const [bytes] = await Promise.all([engine, context.audioWorklet.addModule(`${base}/worklet.js`)]);
    const share = typeof SharedArrayBuffer !== "undefined" && globalThis.crossOriginIsolated;
    const shared = share
      ? { notes: new SharedArrayBuffer(8 + RING * FIELDS * 8), state: new SharedArrayBuffer(8 + (STATE + 1) * 8) }
      : null;
    const node = new AudioWorkletNode(context, "svara", {
      numberOfInputs: 1,
      outputChannelCount: [2],
      processorOptions: { bytes, taals: written(taal), dials: Object.entries(dials).map(([d, to]) => [DIAL[d as Dial], to]), ...shared },
    });
    const mail = new Mail(shared);
    await new Promise<void>((ready, failed) => {
      node.onprocessorerror = () => failed(new Error("the audio thread stopped"));
      node.port.onmessage = ({ data }) => {
        if (data.ready) ready();
        else if (data.wrong) failed(new Error(`taal ${data.slot} can't be read (${data.wrong})`));
        else if (data.notes) mail.put(data.notes, data.state, data.at);
      };
    });
    const out = new GainNode(context);
    node.connect(out).connect(context.destination);
    return new Svara(context, new Clock(context), node, mail, out, quiet, !given);
  }

  /** The player made a sound. `when` is the event's own `timeStamp`, not the moment the page got round to it. */
  hear(when: number = performance.now(), force = 0.8, source: Source = "tap"): void {
    this.node.port.postMessage({ hear: this.clock.heard(when), source: SOURCE[source], force });
  }

  set(dial: Dial, to: number): void {
    this.node.port.postMessage({ dial: DIAL[dial], to });
  }

  load(taal: Taal): void {
    this.node.port.postMessage({ taals: written(taal) });
  }

  tihai(): void {
    this.node.port.postMessage({ tihai: true });
  }

  stop(): void {
    this.node.port.postMessage({ stop: true });
  }

  /** What happened since the last call. A note may lie a few milliseconds ahead: it is heard at its own time, not yet now. */
  notes(): Note[] {
    return this.mail.notes();
  }

  /**
   * Opens the microphone. The browser asks first; a refusal comes back as an error whose name says why. Nothing is recorded or
   * sent: the sound goes into the engine and is forgotten. The browser's own "improvements" are off, they are made for speech and
   * bend a held note.
   */
  async listen(source: Source | null = null): Promise<void> {
    if (this.mic) return;
    const mic = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1 },
    });
    const [track] = mic.getAudioTracks();
    const late = (track.getSettings() as { latency?: number }).latency ?? 0;
    const into = new MediaStreamAudioSourceNode(this.context, { mediaStream: mic });
    into.connect(this.node);
    this.mic = { mic, into };
    // a sound that answers what is heard arrives here after both delays
    this.node.port.postMessage({ mic: true, late: late + (this.context.outputLatency || this.context.baseLatency || 0), source: source ? SOURCE[source] : NOBODY });
    this.set("voice", source ? 0 : 1);
  }

  /** Lets go of the microphone, and the browser's red dot goes out. */
  deafen(): void {
    this.set("voice", 0);
    this.node.port.postMessage({ mic: false });
    this.mic?.into.disconnect();
    for (const track of this.mic?.mic.getTracks() ?? []) track.stop();
    this.mic = null;
  }

  get listening(): boolean {
    return this.mic !== null;
  }
  private mic: { mic: MediaStream; into: MediaStreamAudioSourceNode } | null = null;

  /** Where the pulse is at the moment being heard. */
  place(): Place {
    const s = this.mail.state();
    const speed = s[1] || 0;
    const now = Number.isNaN(s[0]) ? null : s[0] + (this.clock.heard() - s[STATE]) * speed;
    return { at: now, speed, matra: Number.isNaN(s[2]) ? null : s[2], sure: s[3] || 0, habit: s[4] || 0, leads: s[5] || 0, note: s[6] || 0 };
  }

  /** How long a sound takes from the engine to the ear, in seconds, as the browser knows it. */
  get delay(): number {
    return this.context.currentTime - this.clock.heard();
  }

  async end(): Promise<void> {
    this.quiet();
    this.deafen();
    this.node.port.postMessage({ end: true });
    this.node.disconnect();
    if (this.own) await this.context.close();
  }
}

const letters = new TextEncoder();
function written({ theka, variations = [] }: Taal): Uint8Array[] {
  return [theka, ...variations].map((t) => letters.encode(t));
}
