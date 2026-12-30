/** What comes close when you take a way in: the drums, or the tanpura. The room moves and draws it without knowing which it is. */

import type { Dyes, Point } from "./hanging";
import type { Lens, Plan } from "./plan";

export type Strand = (points: readonly Point[], w: number | ((i: number) => number), dye: number, shade: number, there?: number, from?: number) => void;
export type Piece = (at: Point, half: number, turn: number, picture: number, dyes: Dyes, more?: { shade?: number; squash?: number; there?: number; face?: number }) => void;

export interface Near {
  /** The way in whose thing it is. It leaves its thread while this is here. */
  readonly way: string;
  /** How much of it is here, 0 to 1, and whether it has gone back altogether. */
  readonly there: number;
  readonly gone: boolean;
  move(dt: number): void;
  /** What the horn looks at. */
  sees(plan: Plan): Point;
  /** `from` is where its thing hung, and half its size. First what lies under the threads, then these, then what lies on them. */
  under?(plan: Plan, from: Lens, piece: Piece): void;
  threads(plan: Plan, from: Lens, strand: Strand): void;
  wool?(plan: Plan, from: Lens, piece: Piece): void;
  /** Over the voice's line; `lip` is where that leaves the horn, and `now` the time there. */
  over?(plan: Plan, lip: number, now: number, piece: Piece): void;
  /** For the skins of the drums: how they move now. */
  readonly beat?: number[];
  /** How still everything is because somebody is in tune, 0 to 1. The light answers it. */
  readonly calm?: number;
  /** The pointer went from one place to another: what it plucked on the way. */
  brush?(from: Point, to: Point, speed: number, plan: Plan): { hz: number; force: number; x: number }[];
}
