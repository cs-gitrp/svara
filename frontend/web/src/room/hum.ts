/**
 * You hum, and it becomes a line of wool. This is the part between the engine, which hears, and the room, which draws: it opens
 * the microphone, gathers what was sung, notices when you have finished, and lets go of the microphone again.
 */

import { type Note, Svara } from "../engine/svara";
import { TEENTAAL } from "../taals";
import type { Doing } from "./girl";
import type { Room } from "./room";
import { cents, hertz, loudness, Yarn } from "./yarn";

export type Step =
  /** The browser is asking. */
  | "asking"
  /** They said no, or there is no microphone, or it didn't start. */
  | "refused"
  | "missing"
  | "failed"
  /** Open, and nothing yet; then nothing for a while; then not even the noise of a room. */
  | "open"
  | "quiet"
  | "dead"
  | "singing"
  /** It lies still, to be looked at and heard again. */
  | "shown";

/** Silence for this long means they have finished (seconds). */
const DONE = 1.3;
/** Less singing than this is a cough or a chair. */
const ENOUGH = 0.45;
/** After this long without a voice it says that it hears none. */
const WAITING = 6;
/** Nobody hums for longer than this in one breath; after it the line is laid out anyway. */
const MOST = 60;

/** What the girl does meanwhile. */
const HERS: Record<Step, Doing> = {
  asking: "waits", open: "waits", quiet: "waits", singing: "hears", shown: "rests", refused: "shrugs", missing: "shrugs", failed: "shrugs", dead: "shrugs",
};

/** Opens the microphone, and says what became of it. */
export async function listen(svara: Svara): Promise<"open" | "refused" | "missing" | "failed"> {
  try {
    await svara.listen();
    return "open";
  } catch (e) {
    const why = e instanceof DOMException ? e.name : "";
    return why === "NotAllowedError" ? "refused" : why === "NotFoundError" ? "missing" : "failed";
  }
}

export class Hum {
  yarn = new Yarn();
  private svara: Svara | null = null;
  private starting: Promise<Svara> | null = null;
  private readonly engine = Svara.fetch();
  private step: Step | null = null;
  /** The page's clock less the voice's, in seconds, when a moment arrives here: the wool leaves the horn as soon as we know it. */
  private behind = 0.1;
  private since = 0;
  private loudest = -120;

  constructor(private readonly room: Room, private readonly tell: (step: Step | null) => void) {
    this.engine.catch(() => {});
    room.before.add(this.frame);
  }

  private say(step: Step | null): void {
    if (step === this.step) return;
    this.step = step;
    this.room.asks = step ? HERS[step] : "rests";
    if (step === "shown") this.room.girl.cheer(0.8);
    this.tell(step);
  }

  /** From a tap or a key. */
  async open(): Promise<void> {
    const { room } = this;
    this.say("asking");
    room.wake();
    room.gramophone.goes = 1;
    room.clear(true);
    room.put(null, 0);
    try {
      this.starting ??= Svara.start({ taal: TEENTAAL, dials: { tanpura: 0 }, context: room.strings.context ?? undefined }, this.engine);
      this.svara = await this.starting;
      this.svara.set("tanpura", 0);
    } catch {
      this.starting = null;
      return this.say("failed");
    }
    const mic = await listen(this.svara);
    if (mic !== "open") return this.say(mic);
    if (this.step !== "asking") return void this.svara.deafen(); // they went back before the browser answered
    this.begin();
    this.say("open");
  }

  private begin(): void {
    this.yarn = new Yarn();
    this.since = performance.now() / 1000;
    this.loudest = -120;
    this.room.now = () => performance.now() / 1000 - this.behind;
    this.room.put(this.yarn, 0);
  }

  private readonly frame = (): void => {
    const s = this.svara;
    if (!s) return;
    for (const n of s.notes()) this.hear(n);
    if (!s.listening) return;
    const now = performance.now() / 1000;
    // while nobody has sung, the clock of the voice may not have begun
    const silent = this.yarn.empty ? now - this.since : now - this.behind - this.yarn.to;
    if (this.step === "singing" && (silent > DONE || this.yarn.to - this.yarn.from > MOST)) {
      if (this.yarn.sung < ENOUGH && !this.yarn.held.length) {
        this.begin();
        this.say("open");
      } else this.finish();
    } else if ((this.step === "open" || this.step === "quiet") && silent > WAITING) this.say(this.loudest < -85 ? "dead" : "quiet");
  };

  private hear({ what, time, with: w }: Note): void {
    if (this.step === "shown" || this.step === null) return;
    if (what === "sung") {
      const [hz, , db] = w;
      const late = performance.now() / 1000 - time;
      if (!this.yarn.moments.length) this.behind = late;
      this.behind += (late - this.behind) * (late < this.behind ? 1 : 0.02);
      this.loudest = Math.max(this.loudest, db);
      this.yarn.moments.push({ t: time, c: hz > 0 ? cents(hz) : null, loud: loudness(db) });
      this.room.girl.hear(hz > 0 ? cents(hz) : null, loudness(db));
      if (hz > 0) this.room.gramophone.hold(3, 0.1 * loudness(db), 0.01);
      if (hz > 0 && this.step !== "singing" && this.yarn.sung > 0.1) this.say("singing");
    } else if (what === "held") {
      const [hz, long, over] = w;
      const last = this.yarn.held.at(-1);
      const note = { from: time, to: time + long, c: cents(hz), over: over === 1 };
      if (last && Math.abs(last.from - time) < 1e-6) Object.assign(last, note);
      else this.yarn.held.push(note);
    }
  }

  /** It is over: the microphone is let go, and the line is laid out. */
  finish(): void {
    this.svara?.deafen();
    this.yarn.guess();
    this.room.put(this.yarn, 1);
    this.room.gramophone.goes = 2;
    this.drone();
    this.say("shown");
  }

  /** The tanpura takes the Sa we think it is, in its own octave. */
  private drone(): void {
    let sa = hertz(this.yarn.sa);
    while (sa > 233) sa /= 2;
    while (sa < 104) sa *= 2;
    this.svara?.set("sa", sa);
    this.svara?.set("tanpura", 0.26);
  }

  /** "This one is my Sa." */
  call(c: number): void {
    this.yarn.sa = c;
    this.drone();
  }

  /** Back to the room. What was sung stays there if it was kept. */
  close(keep: boolean): void {
    const { room } = this;
    this.svara?.deafen();
    this.svara?.set("tanpura", 0);
    room.gramophone.goes = 0;
    room.clear(false);
    room.put(keep ? this.yarn : null, 2);
    this.say(null);
  }

  end(): void {
    this.room.before.delete(this.frame);
    this.starting?.then((s) => s.end()).catch(() => {});
  }
}
