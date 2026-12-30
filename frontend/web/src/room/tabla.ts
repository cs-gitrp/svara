/** Between the story of the tabla and the room that shows it. */

import { PHRASES, said } from "../bols";
import type { Note } from "../engine/svara";
import { type Now, Story, type Word } from "../stage/story";
import { type Named, TEENTAAL } from "../taals";
import { Laya } from "./laya";
import { hands } from "./girl";
import type { Room } from "./room";
import { mine } from "./sa";

/** What the page needs to know: what is being said, how fast it goes (matras a minute, once it plays), and the words of a tihai. */
export type Told = { word: Word; tempo: number | null; phrase: string };

/** The room's Sa, D, in the octave of a tanpura, until we know yours. */
const SA = 146.83;

export class Tabla {
  readonly laya: Laya;
  readonly story: Story;
  private readonly sa = mine() ?? SA;
  private told: Told = { word: "tap", tempo: null, phrase: "" };
  private low = false;
  private force = 0.8;

  constructor(private readonly room: Room, private readonly tell: (told: Told) => void, muted: boolean, public taal: Named = TEENTAAL) {
    this.laya = new Laya(taal, room.still);
    this.story = new Story(
      taal,
      { say: (word) => this.say({ word }), tap: (t) => this.laya.tap(t, this.low, this.force, 2 * this.sa), note: (n) => this.hear(n) },
      { dials: { sa: this.sa, tanpura: 0.24, ownAfter: 0.2, mute: muted ? 1 : 0 }, context: () => room.strings.context },
    );
    room.wake();
    room.gramophone.goes = 3;
    room.clear(true, "tabla");
    room.put(null, 2);
    room.near = this.laya;
    this.laya.come();
    room.before.add(this.frame);
    // whoever came here pressed something, so the sound may start now and the first tap is heard at once
    this.story.wake();
  }

  private say(told: Partial<Told>): void {
    this.told = { ...this.told, ...told };
    this.tell(this.told);
  }

  /** `at` is where a finger came down, in pixels of the page; a key names its drum instead. */
  tap(time: number, at: { x: number; y: number } | null, low: boolean, force = 0.8): void {
    if (at) {
      const [right, left] = this.room.plan.laya.faces;
      low = Math.hypot(at.x - left.x, at.y - left.y) / left.size < Math.hypot(at.x - right.x, at.y - right.y) / right.size;
    }
    if (low !== this.low) this.story.set("ownDrum", low ? 1 : 0);
    this.low = low;
    this.force = force;
    this.story.tap(time, null, force);
    this.room.girl.nod(0.5);
  }

  choose(taal: Named): void {
    this.taal = taal;
    this.story.play(taal);
    this.laya.take(taal);
    this.say({ tempo: null });
  }

  mute(to: boolean): void {
    this.story.set("mute", to ? 1 : 0);
  }

  private readonly frame = (step: number): void => {
    const now = this.story.look(step);
    this.laya.see(now);
    this.show(now);
  };

  /** The girl claps the taal while it is played, and waves where it is empty. */
  private show({ at, matra }: Now): void {
    const { room, taal, laya } = this;
    const plays = at !== null && matra !== null;
    room.asks = plays ? "keeps" : "rests";
    if (!plays || room.girl.does !== "keeps") return;
    const n = laya.matras;
    const here = ((at % n) + n) % n;
    room.girl.keep(here, matra, hands(taal.theka), n);
    // she watches the ball go round, and looks at you when it comes to sam
    room.girl.seen = here < 1.4 || here > n - 0.6 ? null : laya.runs(room.plan);
  }

  private hear(note: Note): void {
    this.laya.hear(note, 2 * this.sa);
    const horn = this.room.gramophone;
    const { what, with: w } = note;
    if (what === "stroke") {
      // it is tuned to Sa: the petal of Sa answers the dayan, and the bass moves them all
      if (w[0]) horn.sing(0, 0.55 * w[2]);
      if (w[1] === 1) for (let k = 0; k < 7; k++) horn.sing(k, 0.2 * w[2]);
    } else if (what === "landed") {
      for (let k = 0; k < 7; k++) horn.sing(k, 1.15);
      this.room.girl.cheer(1);
    } else if (what === "matra") {
      this.room.girl.nod(w[0] === 0 ? 1 : 0.4);
      this.say({ tempo: Math.round(w[3]) });
    }
    else if (what === "tihai") this.say({ phrase: said(`X ${PHRASES[w[3]] ?? ""}`).join(" ") });
  }

  /** Back to the room: it stops, and the pair goes back to its thread. */
  end(): void {
    const { room } = this;
    room.before.delete(this.frame);
    this.story.end();
    this.laya.onmatra = null;
    this.laya.leave();
    room.asks = "rests";
    room.gramophone.goes = 0;
    room.clear(false);
  }
}
