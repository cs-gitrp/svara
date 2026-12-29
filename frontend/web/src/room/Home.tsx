"use client";

import "./room.css";
import "./film.css";
import { type CSSProperties, useCallback, useEffect, useRef, useState } from "react";
import type { Phrase } from "../phrase/phrase";
import { Drums } from "./Drums";
import { Film } from "./Film";
import { Hum, type Step } from "./hum";
import { Mark } from "./Mark";
import { type Plan, plan } from "./plan";
import { Riyaaz } from "./Riyaaz";
import { Room } from "./room";
import { SCALE } from "./strings";
import { WAYS } from "./things";
import { type Accent, css, NOTES, PRESETS, THEMES, type Tones, TONES, tones } from "./tones";
import { isFlat, say, WRITTEN, Yarn } from "./yarn";

const COLOUR = "svara.accent";
const LAST = "svara.last";
const BEEN = "svara.been";

/** The words and buttons take their colours from the same tones as the canvas. */
const dress = (t: Tones) => Object.fromEntries(TONES.map((name) => [`--${name}`, css(t[name])])) as CSSProperties;

type Now = "closed" | "opening" | "named" | "inside";
type Name = { x: number; y: number; c: number; key: number; side: "over" | "under" | "none" };

/** What the room says while it listens. Nothing while you sing. */
const SAYS: Record<Step, readonly [title: string, more: string]> = {
  asking: ["May I listen?", "Your browser will ask. I hear you only while the horn is open, and nothing you sing leaves this computer."],
  refused: ["I can’t hear you.", "The microphone is off for this page. You can allow it beside the address, then open the horn again."],
  missing: ["No microphone here.", "Plug one in, or use your phone. The tabla and the drone work without one."],
  failed: ["It didn’t start.", "The sound engine didn’t load. Open the horn again to try once more."],
  open: ["Hum anything.", "A tune, a scale, a line from a film. Stop when you’ve finished."],
  quiet: ["No voice yet.", "I can hear the room. Come a little closer, or hum a little louder."],
  dead: ["Not a sound.", "The microphone gives nothing at all. It may be muted, or another one may be chosen."],
  singing: ["", ""],
  shown: ["Your tune.", ""],
};

export function Home() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const room = useRef<Room | null>(null);
  const hum = useRef<Hum | null>(null);
  const kept = useRef<Yarn | null>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const [now, setNow] = useState<Now>("closed");
  const [step, setStep] = useState<Step | null>(null);
  const [accent, setAccent] = useState<Accent>(PRESETS[3]);
  const [muted, setMuted] = useState(false);
  const [own, setOwn] = useState(false);
  const [names, setNames] = useState<Name[]>([]);
  const [at, setAt] = useState<Plan>(() => plan(1440, 900));
  const [choosing, setChoosing] = useState(false);
  const nav = useRef<HTMLElement>(null);
  /** The film was seen, or skipped, in this visit. */
  const played = useRef(false);
  /** The finger on the rope: where it went down, when it last moved, and whether that was a pull and not a tap. */
  const finger = useRef<{ x: number; time: number; pulled: boolean } | null>(null);
  const [sa, setSa] = useState(0);
  /** The film: before the first visit, asked for again, or not there. */
  const [film, setFilm] = useState<"first" | "again" | null>("first");
  const [ready, setReady] = useState(false);
  /** The way in that was taken, or none. */
  const [way, setWay] = useState<"tabla" | "drone" | null>(null);

  useEffect(() => {
    if (!canvas.current) return;
    const asked = new URLSearchParams(location.search);
    const hue = asked.get("hue") ?? localStorage.getItem(COLOUR);
    const first: Accent = hue === null ? PRESETS[3] : { hue: Number(hue), strength: 1 };
    setAccent(first);
    const r = new Room(canvas.current, first, setNow);
    const h = new Hum(r, setStep);
    room.current = r;
    hum.current = h;
    r.onplan = setAt;
    r.onready = () => setReady(true);
    setAt(r.plan);
    r.onrope = (x) => {
      if (nav.current) nav.current.style.transform = `translateX(${-x}px)`;
    };
    Object.assign(window, { room: r, hum: h });
    if (asked.has("in") || localStorage.getItem(BEEN)) {
      setFilm(null);
      r.skip();
    } else r.covered = true;

    const show = (phrase: Phrase) => {
      kept.current = Yarn.of(phrase);
      r.put(kept.current, 2);
    };
    const last = localStorage.getItem(LAST);
    if (last) {
      setOwn(true);
      show(JSON.parse(last) as Phrase);
    } else fetch("/phrases/yaman.json").then((got) => got.json()).then(show).catch(() => {});

    const wake = () => r.wake();
    const move = (e: PointerEvent) => {
      if (e.pointerType === "touch" && e.buttons === 0) return;
      for (const one of e.getCoalescedEvents?.() ?? [e]) r.tease({ x: one.clientX, y: one.clientY }, one.timeStamp);
    };
    const leave = () => r.leave();
    const stir = () => r.girl.stir();
    const poke = (e: PointerEvent) => void r.poke({ x: e.clientX, y: e.clientY });
    for (const what of ["pointerup", "keydown", "click"]) addEventListener(what, wake, true);
    for (const what of ["pointermove", "pointerdown", "keydown"]) addEventListener(what, stir, true);
    canvas.current.addEventListener("pointerdown", poke);
    addEventListener("pointermove", move);
    document.documentElement.addEventListener("pointerleave", leave);
    return () => {
      for (const what of ["pointerup", "keydown", "click"]) removeEventListener(what, wake, true);
      for (const what of ["pointermove", "pointerdown", "keydown"]) removeEventListener(what, stir, true);
      removeEventListener("pointermove", move);
      document.documentElement.removeEventListener("pointerleave", leave);
      h.end();
      r.end();
      room.current = null;
    };
  }, []);

  useEffect(() => {
    if (now !== "inside") return;
    localStorage.setItem(BEEN, "1");
    // the buttons over the film are gone, and with them the place of whoever goes through the page by keys
    if (played.current && document.activeElement === document.body) title.current?.focus({ preventScroll: true });
  }, [now]);

  // the names stand where the beads will lie, once the line has come to rest
  useEffect(() => {
    if (step !== "shown") return setNames([]);
    setSa(hum.current?.yarn.sa ?? 0);
    const place = () => setNames((room.current?.names() ?? []).map(({ x, y, note, side }) => ({ x, y, side, c: note.c, key: note.from })));
    place();
  }, [step, at]);

  useEffect(() => {
    if (step !== null && step !== "singing") title.current?.focus({ preventScroll: true });
  }, [step]);

  // on a phone the girl stands behind whatever button is at her place, and goes with it
  useEffect(() => {
    const r = room.current;
    if (!r || at.kind !== "phone") return;
    let n = 0;
    const look = () => {
      if (n++ % 8) return;
      const row = [...document.querySelectorAll<HTMLElement>(".ask button")].filter((b) => {
        const { left, right } = b.getBoundingClientRect();
        return left < at.girl.x && right > at.girl.x && !b.closest(".still:not(.stirred)");
      });
      r.ledge = row.length ? Math.min(...row.map((b) => b.getBoundingClientRect().top)) : null;
    };
    r.before.add(look);
    return () => {
      r.before.delete(look);
      r.ledge = null;
    };
  }, [at]);

  const mute = () => {
    if (room.current) room.current.strings.muted = !muted;
    setMuted(!muted);
  };
  const needle = useCallback(() => {
    played.current = true;
    room.current?.wake();
  }, []);
  /** The film's last picture and the room's first are the same: from here the horn is live. */
  const join = useCallback(() => {
    const r = room.current;
    if (!r) return;
    r.covered = false;
    r.open();
    setNow((n) => (n === "closed" ? "opening" : n));
  }, []);
  const skip = useCallback(() => {
    const r = room.current;
    if (!r) return;
    played.current = true;
    r.wake();
    r.covered = false;
    r.skip();
  }, []);
  const over = useCallback(() => setFilm(null), []);
  const replay = () => {
    delete document.documentElement.dataset.been;
    if (room.current) room.current.covered = true;
    room.current?.wake();
    setNow("closed");
    setFilm("again");
  };

  const back = (keep: boolean) => {
    const h = hum.current;
    if (!h) return;
    if (keep) {
      kept.current = h.yarn;
      setOwn(true);
      localStorage.setItem(LAST, JSON.stringify(h.yarn.phrase(`mine-${Date.now()}`)));
    }
    h.close(keep);
    if (!keep) room.current?.put(kept.current, 2);
  };

  const enter = (id: string) => {
    if (id === "tabla" || id === "drone") setWay(id);
  };
  const keep = (phrase: Phrase) => {
    kept.current = Yarn.of(phrase);
    setOwn(true);
    localStorage.setItem(LAST, JSON.stringify(phrase));
  };
  const home = () => {
    setWay(null);
    room.current?.put(kept.current, 2);
  };

  const pick = (to: Accent, from: { x: number; y: number }, note: number) => {
    const r = room.current;
    if (!r) return;
    r.wake();
    r.dye(to, from);
    r.gramophone.sing(note, 1);
    r.strings.play("bell", SCALE[note], 0.8, (from.x / innerWidth) * 2 - 1);
    setAccent(to);
    localStorage.setItem(COLOUR, String(to.hue));
  };

  const listening = step === "asking" || step === "open" || step === "quiet" || step === "dead" || step === "singing";
  return (
    <main className={`room ${at.kind}${at.low ? " low" : ""} ${now} ${step ? `hums ${step}` : way ? `hums ${way}` : "home"}`} style={dress(tones(accent, THEMES.day))}>
      <canvas ref={canvas} aria-hidden="true" />

      {film && (
        <Film
          key={film}
          ready={ready}
          again={film === "again"}
          muted={muted}
          onmute={mute}
          onneedle={needle}
          onjoin={join}
          onskip={skip}
          onend={over}
        />
      )}
      {(now === "opening" || now === "named") && (
        <button type="button" className="skip" onClick={() => room.current?.skip()}>
          Skip
        </button>
      )}
      <p className="name" aria-hidden="true">svara</p>

      <header>
        <button type="button" onClick={way ? home : replay} aria-label={way ? "Svara. Back to the room" : "Svara. See the film again"} title={way ? "Back to the room" : "See the film again"}>
          <Mark className="mark" />
          <span>svara</span>
        </button>
      </header>

      {way === "tabla" ? (
        <Drums room={room} plan={at} muted={muted} onback={home} />
      ) : way === "drone" ? (
        <Riyaaz room={room} plan={at} muted={muted} onback={home} onkeep={keep} />
      ) : step === null ? (
        <section className="ask">
          <h1 ref={title} tabIndex={-1}>Hum something.</h1>
          <p>It becomes a line of wool, with your notes on it.</p>
          <button type="button" className="main" onClick={() => hum.current?.open()}>Open the horn</button>
        </section>
      ) : (
        <section className="ask" aria-live="polite">
          <h1 ref={title} tabIndex={-1}>{SAYS[step][0]}</h1>
          {step === "shown" ? (
            <p>
              I took <b>Sa</b> to be the note you rested on. If it’s another, press that one.
            </p>
          ) : (
            <p>{SAYS[step][1]}</p>
          )}
          {step === "shown" && (
            <div className="row">
              <button type="button" className="main" onClick={() => room.current?.play()}>Hear it</button>
              <button type="button" className="side" onClick={() => hum.current?.open()}>Hum again</button>
              <button type="button" className="side" onClick={() => back(true)}>Keep it</button>
              <button type="button" className="side" onClick={() => back(false)}>Let it go</button>
            </div>
          )}
          {step !== "shown" && (
            <div className="row">
              {!listening && <button type="button" className="main" onClick={() => hum.current?.open()}>Open the horn</button>}
              <button type="button" className="side" onClick={() => back(false)}>{listening ? "Close the horn" : "Back"}</button>
            </div>
          )}
        </section>
      )}

      {names.length > 0 && (
        <ol className="notes" aria-label="The notes you held">
          {names.map((n) => {
            const { name, octave } = say(n.c, sa);
            const { short, long } = WRITTEN[name];
            const mark = `${isFlat(name) ? "flat" : name === "M" ? "sharp" : ""}${octave > 0 ? " high" : octave < 0 ? " low" : ""}`;
            return (
              <li key={n.key} className={n.side} style={{ left: n.x, top: n.y }}>
                <button
                  type="button"
                  className={mark}
                  aria-label={`${long}${octave > 0 ? ", high" : octave < 0 ? ", low" : ""}. Make this Sa`}
                  onClick={() => {
                    hum.current?.call(n.c);
                    setSa(n.c);
                  }}
                >
                  <span>{short}</span>
                </button>
              </li>
            );
          })}
        </ol>
      )}

      <nav
        ref={nav}
        aria-label="Ways in"
        style={at.rope ? undefined : { transform: "none" }}
        onPointerDown={(e) => {
          if (!at.rope || !e.isPrimary) return;
          room.current?.rope.grab(e.clientX);
          finger.current = { x: e.clientX, time: e.timeStamp, pulled: false };
        }}
        onPointerMove={(e) => {
          const f = finger.current;
          if (!f || !e.isPrimary) return;
          if (!f.pulled && Math.abs(e.clientX - f.x) > 7) {
            f.pulled = true;
            e.currentTarget.setPointerCapture(e.pointerId);
          }
          if (f.pulled) room.current?.rope.drag(e.clientX, (e.timeStamp - f.time) / 1000);
          f.time = e.timeStamp;
        }}
        onPointerUp={() => room.current?.rope.drop()}
        onPointerCancel={() => room.current?.rope.drop()}
        onClickCapture={(e) => {
          if (finger.current?.pulled) e.preventDefault();
          finger.current = null;
        }}
      >
        {WAYS.map((w, i) => (
          <a
            key={w.id}
            href={w.to}
            draggable={false}
            style={{ left: at.ways[i].x, top: at.ways[i].y - at.ways[i].half, "--half": `${at.ways[i].half}px` } as CSSProperties}
            onFocus={() => room.current?.nudge(w.id, 0.5)}
            onPointerDown={() => room.current?.nudge(w.id, 0.9)}
            onClick={(e) => {
              e.preventDefault();
              enter(w.id);
            }}
          >
            <b>{w.name}</b>
            <span>{w.says}</span>
          </a>
        ))}
      </nav>

      <section className="last" style={at.kind === "phone" ? { top: at.kept.y - 46 } : at.kind === "tall" ? { left: at.kept.from, top: at.kept.y + 0.6 * at.kept.high } : undefined}>
        <button type="button" className="side" aria-label="Play the last tune" onClick={() => room.current?.play()}>
          <svg viewBox="0 0 20 20" aria-hidden="true">
            <path d="M5 2.6v14.8c0 .9 1 1.4 1.7.9l10.4-7.4c.6-.4.6-1.3 0-1.8L6.7 1.7C6 1.200 5 1.700 5 2.600z" />
          </svg>
          <span>Play</span>
        </button>
        <p>{own ? <b>The last tune you kept</b> : <><b>A phrase in Yaman</b><span>, to begin with. Yours will hang here.</span></>}</p>
      </section>

      <button type="button" className="colour" aria-expanded={choosing} aria-label="Colour" onClick={() => setChoosing(!choosing)} />
      <fieldset className={choosing ? "beads open" : "beads"}>
        <legend>Colour</legend>
        {PRESETS.map((p, i) => (
          <button
            key={p.name}
            type="button"
            aria-label={`${p.name}, the note ${NOTES[i]}`}
            aria-pressed={p.hue === accent.hue}
            style={{ "--bead": css(tones(p).wall), "--edge": css(tones(p).deep) } as CSSProperties}
            onClick={(e) => {
              const b = e.currentTarget.getBoundingClientRect();
              pick(p, { x: b.x + b.width / 2, y: b.y + b.height / 2 }, i);
            }}
          />
        ))}
      </fieldset>

      <button
        type="button"
        className="mute"
        aria-pressed={muted}
        onClick={mute}
      >
        {muted ? "Sound off" : "Sound on"}
      </button>
    </main>
  );
}
