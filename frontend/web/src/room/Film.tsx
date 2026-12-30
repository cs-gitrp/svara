"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { JOIN } from "./gramophone";

/**
 * The opening film. A finished still waits for the needle; the first touch starts picture and sound together, and at JOIN the
 * page's own horn takes over from the last picture while the music rings on. The app is ready underneath all the time.
 */

/** What is happening, for whoever watches without sound. */
const SAYS: readonly [from: number, to: number, words: string][] = [
  [1, 4.2, "An old song, on an old record."],
  [4.6, 7.7, "She hums along. Not quite."],
  [8.2, 10.6, "Closer…"],
  [10.9, 11.6, "Oh no."],
  [11.9, 13.9, "Once more."],
  [14.1, 15.3, "There."],
];
/** For those who asked for less movement: nine pictures, each at its moment. */
const STILLS = [0, 5.7, 10.1, 11, 14.4, 15.55, 19.4, 22.35, 23.4] as const;

/** Below this many megabits a second a film would stop and start (the picture needs three). */
const SLOW = 4.5;
/** Seconds it may stand still before the sound goes on without it. */
const STUCK = 1.2;

/** How fast the line is: the room's own pictures have just come over it. What the browser says itself is too often wrong. */
const slow = (): boolean => {
  if ((navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return true;
  const seen = performance.getEntriesByType("resource") as PerformanceResourceTiming[];
  const speeds = seen
    .filter((r) => r.name.includes("/room/") && r.transferSize > 100_000)
    .map((r) => (r.transferSize * 8) / 1000 / Math.max(1, r.responseEnd - r.responseStart));
  // the pictures come side by side and share the line
  return speeds.length > 0 && speeds.reduce((a, b) => a + b, 0) < SLOW;
};
/** Only the sound, a twentieth of the whole. The nine stills are the picture then. */
const light = (v: HTMLVideoElement): string => (v.canPlayType('audio/webm; codecs="opus"') ? "/film/sound.webm" : "/film/sound.m4a");

type Props = {
  /** The room underneath is there; the film may use the connection now. */
  ready: boolean;
  /** She starts at once: it was asked for again. */
  again: boolean;
  muted: boolean;
  onmute: () => void;
  /** The needle is down: from here on the page may sound. */
  onneedle: () => void;
  /** The last picture: the horn is the page's now. */
  onjoin: () => void;
  onskip: () => void;
  /** The last of the music has rung out. */
  onend: () => void;
};

export function Film({ ready, again, muted, onmute, onneedle, onjoin, onskip, onend }: Props) {
  const video = useRef<HTMLVideoElement>(null);
  const [state, setState] = useState<"waits" | "winds" | "plays" | "over">(again ? "winds" : "waits");
  const [says, setSays] = useState("");
  const [shape, setShape] = useState<"wide" | "tall">(() => (again && innerWidth < innerHeight ? "tall" : "wide"));
  const [still, setStill] = useState<number | null>(null);
  const joined = useRef(false);

  useEffect(() => {
    setShape(innerWidth >= innerHeight ? "wide" : "tall");
  }, []);

  const join = useCallback(() => {
    if (joined.current) return;
    joined.current = true;
    setState("over");
    onjoin();
  }, [onjoin]);

  const start = useCallback(() => {
    const v = video.current;
    if (!v) return;
    onneedle();
    setState((s) => (s === "plays" ? s : "winds"));
    if (!v.src && (matchMedia("(prefers-reduced-motion: reduce)").matches || slow())) {
      v.src = light(v);
      setStill(0);
    }
    v.currentTime = 0;
    // if the film can't come, nobody waits for it: the room opens by itself
    v.play().then(() => setState("plays")).catch((e: Error) => e.name !== "AbortError" && join());
  }, [join, onneedle]);

  useEffect(() => {
    if (again) start();
  }, [again, start]);

  // a film that is still on its way after this long is not worth the wait
  useEffect(() => {
    if (state !== "winds") return;
    const late = setTimeout(join, 9000);
    return () => clearTimeout(late);
  }, [state, join]);

  useEffect(() => {
    const v = video.current;
    if (state !== "plays" || !v) return;
    let asked = 0;
    const look = () => {
      asked = requestAnimationFrame(look);
      const t = v.currentTime;
      setSays(SAYS.find(([from, to]) => t >= from && t < to)?.[2] ?? "");
      setStill((k) => (k === null ? k : STILLS.findLastIndex((at) => t >= at)));
      if (t >= JOIN.at || v.ended) join();
    };
    asked = requestAnimationFrame(look);
    // the line turns out too slow: the sound goes on, and the stills stand in for the picture
    let stuck = 0;
    const waits = () => {
      clearTimeout(stuck);
      stuck = window.setTimeout(() => {
        const at = v.currentTime;
        v.src = light(v);
        v.currentTime = at;
        v.play().catch((e: Error) => e.name !== "AbortError" && join());
        setStill(0);
      }, STUCK * 1000);
    };
    const goes = () => clearTimeout(stuck);
    if (!v.src) {
      v.addEventListener("waiting", waits);
      v.addEventListener("playing", goes);
    }
    return () => {
      cancelAnimationFrame(asked);
      clearTimeout(stuck);
      v.removeEventListener("waiting", waits);
      v.removeEventListener("playing", goes);
    };
  }, [state, join]);

  const skip = () => {
    const v = video.current;
    if (v) {
      const from = v.volume;
      const began = performance.now();
      const quieter = () => {
        const k = Math.min(1, (performance.now() - began) / 260);
        v.volume = from * (1 - k);
        if (k < 1) requestAnimationFrame(quieter);
        else onend();
      };
      quieter();
    }
    setState("over");
    onskip();
  };

  return (
    <div className={`film ${state}`}>
      <video
        key={shape}
        ref={video}
        playsInline
        preload={ready ? "auto" : "none"}
        muted={muted}
        onEnded={onend}
        aria-label="A small girl hums along with a gramophone, misses the note twice, finds it, and dances."
      >
        <source src={`/film/${shape}.webm`} type='video/webm; codecs="av01.0.08M.08, opus"' />
        <source src={`/film/${shape}.mp4`} type='video/mp4; codecs="avc1.64002a, mp4a.40.2"' />
      </video>
      {state !== "plays" && state !== "over" && (
        <picture>
          <source media="(orientation: portrait)" srcSet="/film/tall-0.webp" />
          <img src="/film/wide-0.webp" alt="" fetchPriority="high" />
        </picture>
      )}
      {still !== null && state === "plays" && STILLS.map((at, k) => k <= still + 1 && <img key={at} className={k <= still ? "shown" : ""} src={`/film/${shape}-${k}.webp`} alt="" />)}

      {(state === "waits" || state === "winds") && (
        <button type="button" className="needle" onClick={start} disabled={state === "winds"}>
          <span>{state === "waits" ? "Put the needle down" : "Winding it up…"}</span>
        </button>
      )}
      {state === "plays" && muted && <p className="says" aria-live="off">{says}</p>}
      {state !== "over" && (
        <div className="over">
          <button type="button" onClick={onmute} aria-pressed={muted}>{muted ? "Sound off" : "Sound on"}</button>
          <button type="button" onClick={skip}>Skip</button>
        </div>
      )}
    </div>
  );
}
