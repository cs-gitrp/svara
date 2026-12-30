"use client";

import { cycle } from "@/bols";
import { Play } from "@/stage/Play";
import type { Word } from "@/stage/stage";
import { TEENTAAL } from "@/taals";
import { Bol } from "@/worlds/bol";
import "./bol.css";

const SAYS: Record<Word, string> = {
  tap: "Tap a beat",
  more: "Keep going",
  joined: "",
  faster: "Speed up. It follows you.",
  one: "One",
  two: "Two",
  three: "Three",
  sam: "Sam: beat one, together.",
  keep: "Still here. Tap.",
  none: "",
  failed: "No sound came. Is it blocked for this page?",
};
/** Said in one breath, so they may be as big as the page allows. */
const BIG: readonly Word[] = ["tap", "more", "one", "two", "three"];
const make = (canvas: HTMLCanvasElement) => new Bol(canvas, cycle(TEENTAAL.theka));

export default function Page() {
  return (
    <Play
      className="bol"
      world={make}
      words={(word, rest) => (
        <div className="low">
          <p key={word} className={BIG.includes(word) ? "big" : undefined} aria-live="polite">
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
