"use client";

import { Play } from "@/stage/Play";
import type { Word } from "@/stage/stage";
import { Ghera } from "@/worlds/ghera";
import "./ghera.css";

const SAYS: Record<Word, string> = {
  tap: "Tap a beat",
  more: "Keep going",
  joined: "",
  faster: "Now speed up",
  one: "One",
  two: "Two",
  three: "Three",
  sam: "Sam!",
  keep: "Still here. Tap.",
  none: "",
  failed: "The sound didn’t load. Reload the page.",
};
const make = (canvas: HTMLCanvasElement) => new Ghera(canvas);

export default function Page() {
  return (
    <Play
      className="ghera"
      world={make}
      words={(word, rest) => (
        <div className="low">
          <p key={word} aria-live="polite">
            {SAYS[word]}
          </p>
          {word !== "tap" && word !== "more" && word !== "failed" && (
            <button type="button" onClick={rest}>
              Stop
            </button>
          )}
        </div>
      )}
    />
  );
}
