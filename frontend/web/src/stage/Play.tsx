"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import { TEENTAAL } from "../taals";
import { Stage, type Word, type World } from "./stage";

type Props = {
  world: (canvas: HTMLCanvasElement) => World;
  words: (word: Word, rest: () => void) => ReactNode;
  className: string;
};

const SILENT: readonly Word[] = ["tap", "more", "failed"];

/** A whole screen that is played. Fingers and the space bar both count. */
export function Play({ world, words, className }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const stage = useRef<Stage | null>(null);
  const [word, say] = useState<Word>("tap");

  useEffect(() => {
    if (!canvas.current) return;
    const asked = new URLSearchParams(location.search).get("theme");
    const s = new Stage(canvas.current, world(canvas.current), TEENTAAL, say, asked === "light" || asked === "dark" ? asked : null);
    stage.current = s;
    Object.assign(window, { stage: s });
    const key = (e: KeyboardEvent) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "Escape") return s.rest();
      if (e.target instanceof HTMLButtonElement || (e.key !== " " && e.key !== "Enter" && e.key.length > 1)) return;
      e.preventDefault();
      s.tap(e.timeStamp);
    };
    addEventListener("keydown", key);
    return () => {
      removeEventListener("keydown", key);
      s.end();
      stage.current = null;
    };
  }, [world]);

  return (
    <main className={SILENT.includes(word) ? className : `${className} playing`}>
      <canvas
        ref={canvas}
        role="img"
        aria-label="A tabla that follows your taps"
        onPointerDown={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          stage.current?.tap(e.timeStamp, { x: (e.clientX - box.left) / box.width, y: (e.clientY - box.top) / box.height });
        }}
      />
      {words(word, () => stage.current?.rest())}
    </main>
  );
}
