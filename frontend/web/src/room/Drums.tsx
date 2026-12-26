"use client";

import "./drums.css";
import { type CSSProperties, type RefObject, useEffect, useRef, useState } from "react";
import { empty, said } from "../bols";
import type { Word } from "../stage/story";
import { type Named, TAALS, TEENTAAL } from "../taals";
import { around } from "./laya";
import type { Plan } from "./plan";
import type { Room } from "./room";
import { Tabla, type Told } from "./tabla";

/** What the tabla says. In between, while you simply play together, it only shows how fast you go. */
const SAYS: Record<Exclude<Word, "none">, readonly [title: string, more: string]> = {
  tap: ["Tap a beat.", ""],
  more: ["Keep going.", ""],
  joined: ["I’m with you.", ""],
  faster: ["Now speed up.", "Or slow down. I’ll come along."],
  one: ["One.", ""],
  two: ["Two.", ""],
  three: ["Three.", ""],
  sam: ["Sam!", ""],
  keep: ["Still here.", "Tap again, and you lead."],
  failed: ["It didn’t start.", "The sound engine didn’t load. Go back and try once more."],
};
/** The left hand's side of a keyboard plays the bass. */
const LEFT = new Set("qwertasdfgzxcvb12345");

type Props = { room: RefObject<Room | null>; plan: Plan; muted: boolean; onback: () => void };

export function Drums({ room, plan, muted, onback }: Props) {
  const tabla = useRef<Tabla | null>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const words = useRef<HTMLOListElement>(null);
  const back = useRef(onback);
  back.current = onback;
  const [{ word, tempo, phrase }, setTold] = useState<Told>({ word: "tap", tempo: null, phrase: "" });
  const [taal, setTaal] = useState<Named>(TEENTAAL);

  // biome-ignore lint: it begins once, with whatever the sound was then
  useEffect(() => {
    const r = room.current;
    if (!r) return;
    const t = new Tabla(r, setTold, muted);
    tabla.current = t;
    Object.assign(window, { tabla: t });
    title.current?.focus({ preventScroll: true });
    t.laya.onmatra = (n) => {
      const all = words.current?.children;
      if (!all) return;
      for (let i = 0; i < all.length; i++) all[i].classList.toggle("now", i === n);
    };
    const key = (e: KeyboardEvent) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "Escape") return t.story.phase === "waiting" ? back.current() : t.story.rest();
      const on = e.target;
      if (on instanceof HTMLButtonElement && (e.key === " " || e.key === "Enter")) return;
      if (e.key !== " " && (e.key.length > 1 || !/\S/.test(e.key))) return;
      e.preventDefault();
      t.tap(e.timeStamp, null, LEFT.has(e.key.toLowerCase()));
    };
    const down = (e: PointerEvent) => {
      if (e.button === 0) t.tap(e.timeStamp, { x: e.clientX, y: e.clientY }, false, e.pressure && e.pointerType !== "mouse" ? 0.45 + 0.55 * Math.min(1, e.pressure) : 0.8);
    };
    addEventListener("keydown", key);
    r.canvas.addEventListener("pointerdown", down);
    return () => {
      removeEventListener("keydown", key);
      r.canvas.removeEventListener("pointerdown", down);
      t.end();
      tabla.current = null;
    };
  }, [room]);

  useEffect(() => tabla.current?.mute(muted), [muted]);

  const choose = (to: Named) => {
    tabla.current?.choose(to);
    setTaal(to);
    title.current?.focus({ preventScroll: true });
  };

  const { ring, words: far } = plan.laya;
  const bols = said(taal.theka);
  const hollow = empty(taal.theka);
  const playing = word !== "tap" && word !== "more" && word !== "failed";
  const [says, more] = word === "none" ? [String(tempo ?? ""), "beats a minute, and you lead."] : SAYS[word];
  const tihai = word === "one" || word === "two" || word === "three";
  return (
    <>
      <ol ref={words} key={taal.id} className={tihai ? "bols held" : "bols"} aria-label={`${taal.name}, ${bols.length} beats`}>
        {bols.map((bol, i) => {
          const { x, y, out } = around(ring, i / bols.length);
          // a word stands outside its ball: beside it at the sides, above or below it at the top and the bottom
          const off = far * (0.72 + 0.28 * Math.abs(out.y) + (i ? 0 : 0.16));
          return (
            <li key={`${i}${bol}`} className={i === 0 ? "sam" : hollow[i] ? "khali" : ""} style={{ left: x + out.x * off, top: y + out.y * off, "--side": out.x } as CSSProperties}>
              {bol.length > 5 ? <>{bol.slice(0, bol.length / 2)}<wbr />{bol.slice(bol.length / 2)}</> : bol}
            </li>
          );
        })}
      </ol>
      <section className={`ask drums ${playing ? "plays" : ""}`}>
        <h1 ref={title} tabIndex={-1} aria-live={word === "none" ? "off" : "polite"}><span key={word === "none" ? "tempo" : word}>{says}</span></h1>
        <p className={tihai ? "phrase" : ""}>{tihai ? phrase : word === "tap" ? <>Four taps, and I come in on the fifth.<span className="keys"> Any key will do.</span></> : more}</p>
        <div className="row">
          {playing && <button type="button" className="side" onClick={() => tabla.current?.story.rest()}>Stop</button>}
          <button type="button" className="side" onClick={onback}>Back to the room</button>
        </div>
      </section>
      <fieldset className={playing || word === "more" ? "taals away" : "taals"} style={{ "--under": `${ring.y + ring.ry + far}px` } as CSSProperties}>
        <legend>Taal</legend>
        {TAALS.map((t) => (
          <label key={t.id}>
            <input type="radio" name="taal" checked={t.id === taal.id} onChange={() => choose(t)} />
            <Necklace n={said(t.theka).length} />
            <b>{t.name}</b>
            <span>{said(t.theka).length}</span>
          </label>
        ))}
      </fieldset>
    </>
  );
}

function Necklace({ n }: { n: number }) {
  return (
    <svg viewBox="-20 -20 40 40" aria-hidden="true">
      <circle r="15" />
      {Array.from({ length: n }, (_, i) => {
        const a = (i / n) * 2 * Math.PI;
        return <circle key={a} className="ball" cx={15 * Math.sin(a)} cy={-15 * Math.cos(a)} r={i ? 2.1 : 4.2} />;
      })}
    </svg>
  );
}
