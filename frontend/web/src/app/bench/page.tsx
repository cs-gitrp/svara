"use client";

import { useEffect, useRef, useState } from "react";
import { type Note, Svara } from "@/engine/svara";
import { TEENTAAL } from "@/taals";

/** The engine with nothing in front of it, for measuring on a real phone. Not a screen of the product. */
export default function Bench() {
  const svara = useRef<Svara | null>(null);
  const engine = useRef<Promise<ArrayBuffer> | null>(null);
  const starting = useRef<{ time: number; force: number }[] | null>(null);
  const [lines, setLines] = useState<string[]>([]);
  const [facts, setFacts] = useState("Tap anywhere, four times or more.");

  useEffect(() => {
    engine.current = Svara.fetch();
    const seen: Note[] = [];
    Object.assign(window, { bench: { svara, seen } });
    let frame = 0;
    const look = () => {
      frame = requestAnimationFrame(look);
      const s = svara.current;
      if (!s) return;
      const notes = s.notes();
      if (notes.length) {
        seen.push(...notes);
        setLines((l) => [...notes.map((n) => `${n.time.toFixed(3)} ${n.what} ${n.with.map((w) => +w.toFixed(3)).join(" ")}`), ...l].slice(0, 24));
      }
      const p = s.place();
      setFacts(
        `sound reaches you after ${(s.delay * 1000).toFixed(0)} ms · ${s.context.sampleRate} Hz · ` +
          (p.at === null ? "listening" : `matra ${p.at.toFixed(2)} · ${(60 * p.speed).toFixed(1)} a minute · habit ${(1000 * p.habit).toFixed(0)} ms · leads ${p.leads.toFixed(2)}`),
      );
    };
    look();
    return () => {
      cancelAnimationFrame(frame);
      void svara.current?.end();
      svara.current = null;
    };
  }, []);

  const tap = (time: number, force: number) => {
    if (svara.current) return svara.current.hear(time, force);
    if (starting.current) return void starting.current.push({ time, force });
    starting.current = [{ time, force }];
    Svara.start({ taal: TEENTAAL, dials: { tanpura: 0.4 } }, engine.current ?? undefined).then(
      (s) => {
        const wait = () => {
          if (!s.clock.running) return void requestAnimationFrame(wait);
          for (const t of starting.current ?? []) s.hear(t.time, t.force);
          svara.current = s;
        };
        wait();
      },
      (e: Error) => setFacts(e.message),
    );
  };

  return (
    <main
      style={{ minHeight: "100dvh", padding: 20, font: "15px/1.5 ui-monospace, monospace", touchAction: "manipulation", userSelect: "none" }}
      onPointerDown={(e) => tap(e.timeStamp, 0.8)}
    >
      <p>{facts}</p>
      <pre>{lines.join("\n")}</pre>
    </main>
  );
}
