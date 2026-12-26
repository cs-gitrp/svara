/** What hangs in the room and where, in a room 900 units high. `x` is a share of the width. The words are in the page, never on the canvas. */

import type { Voice } from "./strings";

/** The pictures, in the order in which film/puppet/pack.py stacked them. */
export const PICTURES = ["lacquer", "bead", "drums", "tanpura", "record", "cassette", "bells", "strip", "stand", "dayan", "bayan", "neck", "gourd"] as const;
export type Picture = (typeof PICTURES)[number];

export type Way = {
  id: string;
  picture: Picture;
  x: number;
  y: number;
  /** Half its size. */
  half: number;
  /** Where the thread is tied, from the middle, in halves; and how it hangs turned from how it was drawn. */
  tie: readonly [number, number];
  lean: number;
  /** Two more places it is held by, when one thread would tip it over. */
  sling?: readonly (readonly [number, number])[];
  voice: Voice;
  /** The note of its thread, as a step of the five-note scale. */
  step: number;
  name: string;
  says: string;
  to: string;
};

export const WAYS: readonly Way[] = [
  { id: "drone", picture: "tanpura", x: 0.083, y: 396, half: 138, tie: [0.218, -0.7], lean: -0.36, voice: "pluck", step: -5, name: "Drone", says: "A tanpura in your pitch", to: "/drone" },
  { id: "tabla", picture: "drums", x: 0.205, y: 206, half: 98, tie: [0.02, -0.86], lean: 0, sling: [[-0.37, -0.36], [0.31, -0.4]], voice: "skin", step: 0, name: "Tabla", says: "Tap, and it follows you", to: "/tabla" },
  { id: "lessons", picture: "cassette", x: 0.302, y: 500, half: 88, tie: [0.0, -0.5], lean: 0.02, voice: "pluck", step: 2, name: "Lessons", says: "Your teacher’s phrases", to: "/lessons" },
  { id: "listen", picture: "record", x: 0.7, y: 200, half: 92, tie: [-0.04, -0.79], lean: 0, voice: "bell", step: 5, name: "Listen", says: "What raga is this?", to: "/listen" },
  { id: "today", picture: "bells", x: 0.806, y: 452, half: 92, tie: [0.01, -0.9], lean: 0, voice: "bell", step: 10, name: "Today", says: "A five minute practice", to: "/today" },
  { id: "words", picture: "strip", x: 0.913, y: 232, half: 104, tie: [-0.266, -0.88], lean: 0.16, voice: "pluck", step: 8, name: "Words", says: "Write a song to a tune", to: "/words" },
];

/** Balls of wool: the notes that flew out of the horn. `on` is the way in on whose thread it sits, or its own place in the room. */
export type Bead = { x: number; y: number; half: number; dyes: readonly ["horn" | "gold" | "pale" | "deep", "horn" | "gold" | "pale" | "deep"]; step: number; on?: string; far?: number };
export const BEADS: readonly Bead[] = [
  { x: 0, y: 128, half: 21, dyes: ["gold", "horn"], step: -3, on: "drone" },
  { x: 0, y: 236, half: 15, dyes: ["pale", "gold"], step: -2, on: "lessons" },
  { x: 0, y: 330, half: 23, dyes: ["deep", "pale"], step: 1, on: "lessons" },
  { x: 0, y: 168, half: 24, dyes: ["horn", "pale"], step: 7, on: "today" },
  { x: 0, y: 252, half: 15, dyes: ["gold", "pale"], step: 6, on: "today" },
  { x: 0.146, y: 590, half: 27, dyes: ["horn", "gold"], step: -1 },
  { x: 0.392, y: 116, half: 19, dyes: ["gold", "pale"], step: 3 },
  { x: 0.607, y: 74, half: 25, dyes: ["deep", "gold"], step: 4 },
  { x: 0.772, y: 322, half: 17, dyes: ["pale", "horn"], step: 9 },
  { x: 0.857, y: 150, half: 20, dyes: ["gold", "horn"], step: 11 },
  { x: 0.98, y: 440, half: 24, dyes: ["horn", "pale"], step: 12 },
];

/** The gramophone: where the box is from the horn's middle, and where the pipe meets the box, in units. */
export const STAND = { foot: [120, -40] } as const;
