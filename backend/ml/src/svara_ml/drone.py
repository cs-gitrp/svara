"""How well the engine hears a singer while its own tanpura comes out of a speaker beside the microphone.

    python -m svara_ml.drone set              # clips 1 to 10, which set the numbers
    python -m svara_ml.drone made-up          # singers made by rule, on the strings' own notes and beside them
    python -m svara_ml.drone record <date>    # clips 11 to 40, once, and the made-up ones, into results/

The remover is core/svara-core/src/own.rs, the bars are in evals/bars/2026-12-26-drone.json. The speaker, the room and
the way back are made up, so this says what the method can do and not what a certain phone does. "Without" needs the
tune build (core/build.sh --tune): it switches the remover off.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterable, Iterator
from typing import Any

import numpy as np

from svara_ml.engine import BLOCK, ROOT, WASM, Engine, Note, fingerprint
from svara_ml.players import TUNE
from svara_ml.singing import Line, by_hand, sound

#: How loud the drone comes back, in dB beside the voice. None: headphones, nothing comes back. "alone": no drone.
Level = float | str | None
#: How much later than played a sound is back, in seconds: a wired laptop, a phone, a slow phone.
WAYS_BACK = (0.05, 0.09, 0.17)
#: Seconds before the singing begins.
QUIET = 2.0
OFF = {"own.quick": 1e9, "own.calm": 1e9, "own.with_us": 1e9, "own.sung": 1e9}


def room(rate: int, seed: int) -> Line:
    """A small speaker without lows, six early echoes and a tail of a third of a second."""
    from scipy.signal import butter, sosfilt

    r = np.random.default_rng(seed)
    n = int(0.35 * rate)
    h = np.zeros(n)
    h[0] = 1
    for ms, k in ((3.1, 0.5), (7.7, 0.45), (11.9, -0.4), (17.3, 0.35), (23.9, -0.3), (31, 0.25)):
        h[int(ms * (1 + 0.1 * r.standard_normal()) * rate / 1000)] += k
    h += r.standard_normal(n) * np.exp(-np.arange(n) / rate * 6.9 / 0.35) * 0.06
    out: Line = sosfilt(butter(2, 220, "high", fs=rate, output="sos"), h)
    return out


def home(hz: Line) -> float:
    """The note that is sung most: the tanpura is tuned to it."""
    c = 1200 * np.log2(hz[hz > 0] / 55)
    h = np.histogram(c % 1200, bins=120, range=(0, 1200))[0]
    h = h + np.roll(h, 1) + np.roll(h, -1)
    sa = 55 * 2 ** ((h.argmax() * 10 + 5) / 1200)
    while sa * 2 < np.median(hz[hz > 0]) * 1.15:
        sa *= 2
    return float(sa)


def over_the_drone(
    voice: Line, rate: int, sa: float, loud: float, db: Level, seed: int, off: bool
) -> tuple[list[Note], float]:
    """One engine plays the tanpura and hears the microphone, as in the browser. Its notes, and how late they are."""
    from scipy.signal import fftconvolve

    late = WAYS_BACK[seed % 3]
    h = room(rate, seed)
    gain = 0.0
    if isinstance(db, float):
        played, _ = Engine(rate=rate, tabla=0, tanpura=0.5, sa=sa).play(12)
        back = fftconvolve(played.mean(0), h)[2 * rate : 12 * rate]
        gain = loud * 10 ** (db / 20) / float(np.sqrt(np.mean(back**2)))
    e = Engine(rate=rate, tabla=0, tanpura=0 if db == "alone" else 0.5, sa=sa, voice=1, file=TUNE if off else WASM)
    for name, value in OFF.items() if off else ():
        e.way(name, value)
    x: Any = e._x
    store = e._store
    memory, mic = x["memory"], x["svara_mic_at"](store)
    sides = (x["svara_left_at"](store), x["svara_right_at"](store))
    behind = int(late * rate)
    blocks = len(voice) // BLOCK
    air = np.zeros((blocks + 2) * BLOCK + behind + len(h) + BLOCK, np.float32)
    air[: len(voice)] = voice
    notes: list[Note] = []
    for b in range(blocks):
        at = b * BLOCK
        memory.write(store, air[at : at + BLOCK].tobytes(), mic)
        x["svara_listen"](store, at / rate - late, BLOCK, 9)
        count = x["svara_play"](store, at / rate, BLOCK)
        if gain:
            both = [np.frombuffer(memory.read(store, s, s + 4 * BLOCK), np.float32) for s in sides]
            wet = fftconvolve((both[0] + both[1]) * 0.5, h) * gain
            air[at + behind : at + behind + len(wet)] += wet.astype(np.float32)
        notes += e._notes(count)
    return notes, late


def told(notes: Iterable[Note], late: float, times: Line) -> Line:
    """What the engine said at each of these moments, in hertz; 0 for nobody."""
    s = [(n.time + late, n.data[0]) for n in notes if n.what == "sung"]
    at, hz = np.array(s).T
    out: Line = hz[np.clip(np.searchsorted(at, times), 1, len(at) - 1)]
    return out


def compare(clip: int, db: Level, off: bool = False) -> dict[str, float]:
    x, rate = sound(clip)
    times, true = by_hand(clip)
    sings = true > 0
    loud = float(np.sqrt(np.mean(x[np.interp(np.arange(len(x)) / rate, times, sings.astype(float)) > 0.5] ** 2)))
    hush = 1e-5 * np.random.default_rng(2).standard_normal(int(QUIET * rate))
    times = times + QUIET
    notes, late = over_the_drone(np.concatenate([hush, x]), rate, home(true), loud, db, clip, off)
    said = told(notes, late, times)
    voiced = said > 0
    apart = np.where(sings & voiced, 1200 * np.log2(np.maximum(said, 1) / np.maximum(true, 1)), 1e9)

    def nobody(n: Note) -> bool:
        during = sings[(times >= n.time + late) & (times <= n.time + late + n.data[1])]
        return bool(during.size == 0 or during.mean() < 0.2)

    held = [n for n in notes if n.what == "held" and n.data[2] == 1 and n.data[1] >= 0.3]
    return {
        "sings": int(sings.sum()), "right": int((np.abs(apart) <= 50).sum()), "close": int((np.abs(apart) <= 25).sum()),
        "silent": int((~sings).sum()), "invented": int((~sings & voiced).sum()), "nobody": sum(nobody(n) for n in held),
    }  # fmt: skip


def total(clips: range, db: Level, off: bool = False) -> dict[str, float]:
    rows = {c: compare(c, db, off) for c in clips}
    s = {k: sum(r[k] for r in rows.values()) for k in rows[clips[0]]}
    worst = min(rows, key=lambda c: rows[c]["right"] / rows[c]["sings"])
    return {
        "RPA": round(100 * s["right"] / s["sings"], 2), "RPA_25_cents": round(100 * s["close"] / s["sings"], 2),
        "false_voice": round(100 * s["invented"] / s["silent"], 2), "notes_nobody_sang": int(s["nobody"]),
        "worst_clip": worst, "worst_clip_RPA": round(100 * rows[worst]["right"] / rows[worst]["sings"], 1),
    }  # fmt: skip


Meant = list[int | None]


def made_up(seed: int, rate: int = 48_000) -> tuple[Line, float, Line, Meant]:
    """A student who wanders by a few cents and shakes a little: the sound, Sa, the true line and the note meant."""
    r = np.random.default_rng(seed)
    sa = float(r.choice([130.8, 146.8, 174.6, 207.7, 220.0, 246.9]))
    line, on, last = [0.0] * 200, [0.0] * 200, 0.0
    meant: Meant = [None] * 200
    for i, place in enumerate([0, 0, 204, 386, 204, 0, -498, 0, 702, 498, 386, 204, 0, -498, 0, 0, 204, 0]):
        n = int(100 * r.uniform(0.6, 1.6))
        aim = place + r.normal(0, 8 if place else 4)
        line += [*np.linspace(last, aim, 10), *[aim] * (n - 10)]
        on += [1.0] * n
        meant += [None] * 18 + [place] * (n - 18)
        last = aim
        if i in (1, 5, 7, 12):
            m = int(100 * r.uniform(0.3, 0.9))
            line, on, meant = line + [aim] * m, on + [0.0] * m, meant + [None] * m
    k = len(line)
    steps = np.arange(k)
    knots = np.arange(k // 40 + 2)
    true: Line = np.array(line) + np.interp(steps, knots * 40, r.normal(0, 4, len(knots)))
    t = np.arange(k * rate // 100) / rate
    cents = np.interp(t, steps / 100, true) + r.uniform(4, 25) * np.sin(2 * np.pi * r.uniform(4.6, 6) * t)
    swell = 1 + 0.15 * np.interp(steps, knots * 40, r.standard_normal(len(knots)))
    loud = np.interp(t, steps / 100, np.convolve(on, np.ones(5) / 5, "same") * swell)
    turn = 2 * np.pi * np.cumsum(sa * 2 ** (cents / 1200)) / rate
    dull = r.uniform(0.5, 0.8)
    x = sum(np.sin(j * turn + j) * dull ** (j - 1) for j in range(1, 12)) * loud * 0.09
    return x + r.standard_normal(len(t)) * 3e-4, sa, true, meant


def each_note(meant: Meant) -> Iterator[tuple[int, int, int]]:
    start = 0
    for i in range(1, len(meant) + 1):
        if i == len(meant) or meant[i] != meant[start]:
            place = meant[start]
            if place is not None and i - start > 20:
                yield place, start, i
            start = i


def on_the_strings(db: Level, off: bool = False, singers: int = 8) -> dict[str, float]:
    """What we would tell a student about each note they held, against what they sang, in cents."""
    wrong: list[tuple[bool, float]] = []
    for seed in range(singers):
        x, sa, true, meant = made_up(seed)
        notes, late = over_the_drone(x, 48_000, sa, float(np.sqrt(np.mean(x[np.abs(x) > 1e-2] ** 2))), db, seed, off)
        said = told(notes, late, np.arange(len(true)) / 100)
        for place, a, b in each_note(meant):
            heard = said[a:b][said[a:b] > 0]
            apart = float(np.median(1200 * np.log2(heard / sa)) - np.median(true[a:b])) if len(heard) > 5 else 1e9
            wrong.append((place % 1200 in (0, 702), abs(apart)))
    out: dict[str, float] = {}
    for name, ours in (("on_the_strings", True), ("beside_them", False)):
        e = np.array([w for o, w in wrong if o is ours])
        out |= {
            f"{name}_notes": len(e),
            f"{name}_middle_cents": round(float(np.median(e)), 1),
            f"{name}_over_12_cents": int((e > 12).sum()),
        }
    return out


def main() -> None:
    what = sys.argv[1]
    out: dict[str, Any] = {}
    if what != "made-up":
        clips = range(1, 11) if what == "set" else range(11, 41)
        rows: dict[str, tuple[Level, bool]] = {
            "no_drone": ("alone", False),
            "headphones": (None, False),
            "minus_14": (-14.0, False),
            "minus_8": (-8.0, False),
            "minus_14_without_the_remover": (-14.0, True),
            "minus_8_without_the_remover": (-8.0, True),
        }
        for name, (db, off) in rows.items():
            out[name] = total(clips, db, off)
            print(name, json.dumps(out[name]), flush=True)
    made: dict[str, tuple[Level, bool]] = {
        "headphones": (None, False),
        "minus_14": (-14.0, False),
        "minus_8": (-8.0, False),
        "minus_8_without_the_remover": (-8.0, True),
    }
    singers = {name: on_the_strings(db, off) for name, (db, off) in made.items()}
    print("made-up singers", json.dumps(singers, indent=1))
    if what == "record":
        a, h, d, e = (out[k] for k in ("no_drone", "headphones", "minus_14", "minus_8"))
        passed = {
            "D1": d["RPA"] >= a["RPA"] - 2,
            "D2": e["RPA"] >= a["RPA"] - 4,
            "D3": d["false_voice"] <= a["false_voice"] + 3,
            "D4": d["notes_nobody_sang"] <= 3,
            "D5": h["RPA"] >= a["RPA"] - 0.5,
        }
        file = ROOT / "results" / f"{sys.argv[2]}-drone.json"
        about = {
            "bars": "evals/bars/2026-12-26-drone.json",
            "engine": fingerprint(),
            "clips": "11 to 40",
            "echo": "made up",
        }
        made_up_singers = {"registered": False, **singers}
        whole = {**about, **out, "made_up_singers": made_up_singers, "passed": passed}
        file.write_text(json.dumps(whole, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
