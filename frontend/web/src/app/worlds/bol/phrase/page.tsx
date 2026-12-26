"use client";

import { useEffect, useRef, useState } from "react";
import type { Phrase } from "@/phrase/phrase";
import { sing } from "@/phrase/sing";
import { Line } from "@/worlds/line";
import "../bol.css";

/** The test of the language: can it carry a melody with a glide in it? */
export default function Page() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const play = useRef<() => void>(() => {});
  const [sung, hear] = useState(false);

  useEffect(() => {
    const el = canvas.current;
    const ctx = el?.getContext("2d", { alpha: false });
    if (!el || !ctx) return;
    let asked = 0;
    let context: AudioContext | null = null;
    let began: number | null = null;
    let lasts = 0;
    let gone = false;
    const dark = new URLSearchParams(location.search).get("theme") === "dark" || (!location.search && matchMedia("(prefers-color-scheme: dark)").matches);
    const look = dark ? { field: "#03162b", ink: "#3fa9f5" } : { field: "#0077b6", ink: "#021430" };
    el.parentElement?.style.setProperty("--ink", look.ink);
    el.parentElement?.style.setProperty("--field", look.field);
    const still = matchMedia("(prefers-reduced-motion: reduce)");
    fetch("/phrases/yaman.json").then(async (r) => {
      const phrase = (await r.json()) as Phrase;
      if (gone) return;
      const line = new Line(ctx, phrase);
      const frame = () => {
        asked = requestAnimationFrame(frame);
        const dense = Math.min(2, devicePixelRatio || 1);
        const [w, h] = [Math.round(el.clientWidth * dense), Math.round(el.clientHeight * dense)];
        if (el.width !== w || el.height !== h) [el.width, el.height] = [w, h];
        const now = context && began !== null ? (context.currentTime - (context.outputLatency || 0) - began) * 1000 : null;
        line.draw(now !== null && now >= 0 && now < lasts * 1000 ? now : null, w, h, look, still.matches);
      };
      frame();
      play.current = () => {
        context ??= new AudioContext({ latencyHint: "interactive" });
        void context.resume();
        if (began !== null && context.currentTime < began + lasts) return;
        began = context.currentTime + 0.06;
        lasts = sing(context, phrase, began, context.destination);
        hear(true);
      };
    });
    return () => {
      gone = true;
      cancelAnimationFrame(asked);
      void context?.close();
    };
  }, []);

  return (
    <main className={sung ? "bol playing" : "bol"}>
      {/* biome-ignore lint: the whole screen is the control; keys are handled by the button below */}
      <canvas ref={canvas} role="img" aria-label="A phrase of raga Yaman: ni re ga, a glide to re, sa" onClick={() => play.current()} />
      <div className="low">
        <p className="big">{sung ? "" : "Hear it"}</p>
        <button type="button" onClick={() => play.current()}>
          {sung ? "Again" : "Play"}
        </button>
      </div>
    </main>
  );
}
