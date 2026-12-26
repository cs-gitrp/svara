/** A world and the story of the tabla on one canvas. A world only draws: a frame changes because somebody played or the tabla did. */

import type { Note, Taal } from "../engine/svara";
import { type Now, Story, type Tap, type Word } from "./story";

export type { Coming, Phase, Tap, Tihai, Word } from "./story";

export type Moment = Now & {
  /** Now, in seconds of the page's clock. Notes and taps carry the same clock: a note's time is when it is *heard*. */
  time: number;
  /** Seconds since the last frame, never more than a twentieth. */
  step: number;
  still: boolean;
  dark: boolean;
};

export interface World {
  resize(width: number, height: number): void;
  tap(tap: Tap): void;
  note(note: Note): void;
  frame(moment: Moment): void;
  end(): void;
}

const PIXELS = 2;

export class Stage {
  private readonly story: Story;
  private frameAsked = 0;
  private last = 0;
  private readonly quiet = matchMedia("(prefers-reduced-motion: reduce)");
  private readonly night = matchMedia("(prefers-color-scheme: dark)");
  private readonly sized: ResizeObserver;
  /** How long the last frames took to draw, in milliseconds. For the checks. */
  readonly took = new Float32Array(240);
  readonly gaps = new Float32Array(240);
  frames = 0;

  constructor(
    readonly canvas: HTMLCanvasElement,
    readonly world: World,
    taal: Taal,
    say: (word: Word) => void,
    private readonly theme: "light" | "dark" | null = null,
  ) {
    this.story = new Story(taal, { say, tap: (t) => world.tap(t), note: (n) => world.note(n) });
    this.sized = new ResizeObserver(() => this.size());
    this.sized.observe(canvas);
    this.size();
    this.frameAsked = requestAnimationFrame(this.frame);
  }

  get cycle() {
    return this.story.cycle;
  }

  get phase() {
    return this.story.phase;
  }

  private size(): void {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    const dense = Math.min(PIXELS, devicePixelRatio || 1);
    this.canvas.width = Math.round(w * dense);
    this.canvas.height = Math.round(h * dense);
    this.world.resize(this.canvas.width, this.canvas.height);
  }

  tap(time: number, at: { x: number; y: number } | null = null, force = 0.8): void {
    this.story.tap(time, at, force);
  }

  rest(): void {
    this.story.rest();
  }

  private readonly frame = (page: number): void => {
    this.frameAsked = requestAnimationFrame(this.frame);
    const step = Math.min(0.05, (page - this.last) / 1000);
    this.gaps[this.frames % 240] = page - this.last;
    this.last = page;
    const begin = performance.now();
    const now = this.story.look(step);
    this.world.frame({ ...now, time: performance.now() / 1000, step, still: this.quiet.matches, dark: this.theme ? this.theme === "dark" : this.night.matches });
    this.took[this.frames % 240] = performance.now() - begin;
    this.frames += 1;
  };

  end(): void {
    cancelAnimationFrame(this.frameAsked);
    this.sized.disconnect();
    this.world.end();
    this.story.end();
  }
}
