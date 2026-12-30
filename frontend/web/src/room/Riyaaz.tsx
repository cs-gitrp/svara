"use client";

import "./riyaaz.css";
import { type KeyboardEvent as Key, type PointerEvent as Pointer, type RefObject, useEffect, useRef, useState } from "react";
import type { Phrase } from "../phrase/phrase";
import { Drone, lean, type Step, type Told } from "./drone";
import type { Plan } from "./plan";
import type { Room } from "./room";
import { called, FIRST, mine } from "./sa";
import type { Thread } from "./tanpura";
import { isFlat, say, WRITTEN } from "./yarn";

const FIRSTS = [{ name: "Pa", ratio: 3 / 2 }, { name: "Ma", ratio: 4 / 3 }, { name: "Ni", ratio: 15 / 8 }] as const;
/** As many names as can stand beside their strings at once. */
const LANES = 16;

const SAYS: Record<Exclude<Step, "singing" | "try" | "sat" | "hear" | "found">, readonly [title: string, more: string]> = {
  rings: ["Let it ring.", "Open the horn and hum, and the strings come to your pitch. Or pull a ball to tune them."],
  asking: ["May I listen?", "Your browser will ask. I hear you only while the horn is open, and nothing you sing leaves this computer."],
  refused: ["I can’t hear you.", "The microphone is off for this page. You can allow it beside the address, then open the horn again."],
  missing: ["No microphone here.", "The strings still play. Plug one in, or use your phone, and I can listen too."],
  failed: ["It didn’t start.", "The sound engine didn’t load. Go back and try once more."],
  sa: ["Hum your Sa.", "The note you come home to. Hold it for a breath."],
  open: ["Sing with it.", "The strings part where you are. Yours trembles until you’re right on it."],
  quiet: ["No voice yet.", "I can hear the room. Come a little closer, or sing a little louder."],
  dead: ["Not a sound.", "The microphone gives nothing at all. It may be muted, or another one may be chosen."],
  yours: ["Now you.", "Sing it, and watch the string."],
};

/** A note as people say it. */
const spoken = (c: number): string => {
  const { name, octave } = say(c, 0);
  return `${octave > 0 ? "high " : octave < 0 ? "low " : ""}${WRITTEN[name].long}`;
};
const capital = (s: string) => s[0].toUpperCase() + s.slice(1);
const LEANS = ["low", "a little low", "right on it", "a little high", "high"] as const;

type Props = { room: RefObject<Room | null>; plan: Plan; muted: boolean; onback: () => void; onkeep: (phrase: Phrase) => void };

export function Riyaaz({ room, plan, muted, onback, onkeep }: Props) {
  const drone = useRef<Drone | null>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const words = useRef<HTMLElement>(null);
  const lanes = useRef<HTMLOListElement>(null);
  const balls = useRef<HTMLDivElement>(null);
  const space = useRef(26);
  space.current = plan.kind === "phone" ? 21 : 27 * plan.unit + 2;
  const back = useRef(onback);
  back.current = onback;
  const [told, setTold] = useState<Told>({ step: "rings", sa: FIRST, on: null, worth: null, held: 0, kept: false });
  const [first, setFirst] = useState(0);
  const pull = useRef<{ string: number; y: number; sa: number; moved: boolean } | null>(null);

  // biome-ignore lint: it begins once, with whatever the sound was then
  useEffect(() => {
    const r = room.current;
    if (!r) return;
    const d = new Drone(r, setTold, muted);
    drone.current = d;
    Object.assign(window, { drone: d });
    title.current?.focus({ preventScroll: true });
    // the names and the handles stand where their strings are
    const follow = () => {
      const { tanpura } = d;
      const lines = tanpura.lines();
      const meant = tanpura.place ?? tanpura.point;
      const is = (t: Thread) => meant !== null && tanpura.parts && Math.abs(t.c - meant) < 8;
      // the note you are on is named first, then the strings, then whoever still has room; the second string of Sa has the name of the first
      const free: number[] = [];
      const named = lines
        .filter((t) => t.string !== 2)
        .sort((a, b) => Number(is(b)) - Number(is(a)) || Number(b.string >= 0) - Number(a.string >= 0) || b.there - a.there)
        .filter((t) => {
          const room = !free.some((y) => Math.abs(y - t.y) < space.current);
          if (room) free.push(t.y);
          return room;
        });
      const all = lanes.current?.children;
      for (let i = 0; all && i < all.length; i++) {
        const li = all[i] as HTMLElement;
        const t = named[i];
        const there = !t || tanpura.there < 0.9 ? 0 : t.string >= 0 ? 1 : Math.min(1, t.there * 1.3);
        li.style.opacity = there.toFixed(2);
        if (!there) continue;
        const { name, octave } = say(t.c, 0);
        const mark = `${isFlat(name) ? "flat" : name === "M" ? "sharp" : ""}${octave > 0 ? " high" : octave < 0 ? " low" : ""}`;
        const near = is(t);
        const as = `${mark}${near ? " near" : ""}`;
        if (li.className !== as) li.className = as;
        const span = li.firstElementChild as HTMLElement;
        if (span.textContent !== WRITTEN[name].short) span.textContent = WRITTEN[name].short;
        li.style.transform = `translateY(${(t.y + (t.string < 0 ? 0 : tanpura.bow(t.string, 0.02))).toFixed(1)}px)`;
      }
      const handles = tanpura.handles();
      for (const [i, b] of [...(balls.current?.children ?? [])].entries()) (b as HTMLElement).style.transform = `translate(${handles[i].x}px, ${handles[i].y.toFixed(1)}px) translate(-50%, -50%)`;
    };
    r.before.add(follow);
    const key = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (d.step === "rings" || d.step === "failed") back.current();
      else d.deafen();
    };
    // while you sing the buttons are gone; a hand that moves brings them back for a moment
    let gone = 0;
    const stir = () => {
      words.current?.classList.add("stirred");
      clearTimeout(gone);
      gone = window.setTimeout(() => words.current?.classList.remove("stirred"), 1600);
    };
    addEventListener("keydown", key);
    addEventListener("pointermove", stir);
    addEventListener("pointerdown", stir);
    return () => {
      clearTimeout(gone);
      removeEventListener("pointermove", stir);
      removeEventListener("pointerdown", stir);
      removeEventListener("keydown", key);
      r.before.delete(follow);
      d.end();
      drone.current = null;
    };
  }, [room]);

  useEffect(() => drone.current?.mute(muted), [muted]);
  const { step, sa, on, worth, held, kept } = told;
  const loud = step === "singing";
  // the button that was pressed is gone, or you have stopped singing: the words say what happened
  useEffect(() => {
    if (!loud && (step !== "rings" || document.activeElement === document.body)) title.current?.focus({ preventScroll: true });
  }, [loud, step]);

  const listening = !["rings", "refused", "missing", "failed"].includes(step);
  const { name: pitch, off: apart } = called(sa);
  const tuned = `${pitch}${Math.abs(apart) < 5 ? "" : apart > 0 ? ", a little over" : ", a little under"}`;

  let [says, more]: [string, string] = ["", ""];
  if (step === "singing") [says, more] = on ? [capital(spoken(on.place)), LEANS[lean(on.off) + 2]] : ["", ""];
  else if (step === "found") [says, more] = ["That’s your Sa.", `${tuned}. Now sing anything.`];
  else if (step === "try" && worth) {
    says = `Your ${spoken(worth.place)} sits ${worth.off < 0 ? "low" : "high"}.`;
    more = `${worth.aside} of ${worth.tries} times, by about ${Math.abs(Math.round(worth.off))} cents.`;
  } else if (step === "sat") [says, more] = ["Nothing leans.", `You held ${held} notes, and none is low or high again and again.`];
  else if (step === "hear") [says, more] = ["Listen.", "This is where it lies."];
  else if (step in SAYS) [says, more] = SAYS[step as keyof typeof SAYS];

  const turn = (by: number) => {
    const to = (first + by + FIRSTS.length) % FIRSTS.length;
    setFirst(to);
    drone.current?.first(FIRSTS[to].ratio);
  };
  const keys = (e: Key, string: number) => {
    const by = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[e.key];
    if (!by) return;
    e.preventDefault();
    if (string === 0) turn(by);
    else {
      // to the next note of a piano, or a hair with Shift
      const n = 12 * Math.log2(sa / 440);
      const to = e.shiftKey ? n + by * 0.05 : by > 0 ? Math.floor(n + 0.02) + 1 : Math.ceil(n - 0.02) - 1;
      drone.current?.tune(440 * 2 ** (to / 12));
    }
  };
  const move = (e: Pointer) => {
    const p = pull.current;
    const d = drone.current;
    if (!p || !d) return;
    const by = e.clientY - p.y;
    if (Math.abs(by) > 4) p.moved = true;
    if (!p.moved) return;
    if (p.string === 0) {
      d.tanpura.pull(0, Math.max(-46, Math.min(46, by)));
      if (Math.abs(by) > 40) {
        turn(by < 0 ? 1 : -1);
        p.y = e.clientY;
      }
      return;
    }
    d.tanpura.pull(p.string, 70 * Math.tanh(by / 70));
    // three cents to a pixel, and the notes of a piano hold on to it a little
    const n = 12 * Math.log2(p.sa / 440) - (by * 3) / 100;
    const near = Math.round(n);
    d.tune(440 * 2 ** ((Math.abs(n - near) < 0.13 ? near : n) / 12), true);
  };
  const drop = () => {
    const p = pull.current;
    pull.current = null;
    drone.current?.tanpura.pull(-1, 0);
    if (p && !p.moved && p.string === 0) turn(1);
  };

  const quiet = loud || step === "hear";
  return (
    <>
      <ol ref={lanes} className="lanes" aria-hidden="true" style={{ left: plan.loom.ball }}>
        {Array.from({ length: LANES }, (_, i) => <li key={i}><span /></li>)}
      </ol>
      <div ref={balls} className={listening ? "balls away" : "balls"} inert={listening}>
        {[0, 1, 3].map((string) => (
          <button
            key={string}
            type="button"
            role="slider"
            aria-label={string === 0 ? "First string" : string === 1 ? "Sa" : "Low Sa"}
            aria-orientation="vertical"
            aria-valuemin={string ? 65 : 0}
            aria-valuemax={string ? 520 : 2}
            aria-valuenow={string ? Math.round(sa) : first}
            aria-valuetext={string ? tuned : FIRSTS[first].name}
            onKeyDown={(e) => keys(e, string)}
            onPointerDown={(e) => {
              e.currentTarget.setPointerCapture(e.pointerId);
              pull.current = { string, y: e.clientY, sa, moved: false };
            }}
            onPointerMove={move}
            onPointerUp={drop}
            onPointerCancel={drop}
          >
            {string === 1 && <small>{pitch}</small>}
          </button>
        ))}
      </div>
      <section ref={words} className={`ask riyaaz ${step}${quiet ? " still" : ""}`}>
        <h1 ref={title} tabIndex={-1} aria-live={loud ? "off" : "polite"}><span key={loud ? "note" : step}>{says || " "}</span></h1>
        <p className={loud ? "lean" : ""}>
          {more || " "}
          {loud && on && <i> {on.off > 0 ? "+" : on.off < 0 ? "−" : ""}{Math.abs(on.off)}</i>}
        </p>
        <div className="row">
          {!listening && step !== "failed" && <button type="button" className="main" onClick={() => drone.current?.listen()}>Open the horn</button>}
          {step === "try" && worth && <button type="button" className="main" onClick={() => drone.current?.show(worth.place)}>Play me {spoken(worth.place)}</button>}
          {(step === "try" || step === "sat") && (
            <button type="button" className="side" aria-disabled={kept} onClick={() => { const p = kept ? null : drone.current?.last(); if (p) onkeep(p); }}>{kept ? "Kept" : <>Keep<span> that phrase</span></>}</button>
          )}
          {listening && step !== "asking" && step !== "sa" && mine() !== null && <button type="button" className="side" onClick={() => drone.current?.again()}>Another Sa</button>}
          {listening ? <button type="button" className="side" onClick={() => drone.current?.deafen()}>Close<span> the horn</span></button> : <button type="button" className="side" onClick={onback}>Back to the room</button>}
          {!listening && step !== "failed" && (
            <label className="buzz">
              <span>Soft</span>
              <input type="range" min="0" max="1" step="0.01" defaultValue="0.55" aria-label="How bright the strings are" onInput={(e) => drone.current?.bright(Number(e.currentTarget.value))} />
              <span>Bright</span>
            </label>
          )}
        </div>
      </section>
    </>
  );
}
