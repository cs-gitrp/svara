"""Following recorded musicians: a tabla player (F8) and singers (F9) of evals/bars/2026-12-26-following.json.

    python -m svara_ml.recorded tabla [date]
    python -m svara_ml.recorded singer [date]

**Tabla.** Eleven thekas by one player (IIT Bombay, CC BY 4.0), each stroke marked by hand. A theka says on which
matra each stroke falls, so the matras are known. A recording is two cycles (one is four); it is repeated four times and
stretched: at 60, 80, 100 and 120% of its speed, and from 60 to 120% and back down. The ear hears the recording as it is
and its strokes are stretched with it, so what stretched sound would do to the ear is not measured. The recordings are
in the half the ear's numbers were set on.

The offline baseline sees all strokes at once: a hidden Markov model over tempo and place in the matra (Krebs, Boeck and
Widmer 2015, the model behind madmom's beat tracker), written here from the paper. It runs with the usual stiffness and
with a looser one, and the better of the two on each row is what we are held against.

**Singers.** The Carnatic Varnam recordings (one voice, nobody keeping time for them; sam and counts marked by hand).
The follower is given the counts of one cycle, then only what the ear hears of the voice. Licence CC BY-NC-ND: measured
here, nothing of it is shared.
"""

from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np

from svara_ml.engine import ROOT, Engine, fingerprint
from svara_ml.hearing import ours

BARS = "evals/bars/2026-12-26-following.json"
Array = np.ndarray[Any, np.dtype[np.float64]]
TABLA = ROOT / "data" / "iitb-audio" / "x" / "4way-tabla-ismir21-dataset" / "train" / "audios"
BOLS = ROOT / "data" / "iitb-tabla-v2" / "bol annotations"
VARNAM = ROOT / "data" / "varnam" / "x" / "carnatic_varnam_1.1"

EKTAAL = "0 1 2 3 3.5 4 5 6 7 8 9 9.5 10 11"
FOUR = " {0} {0}.25 {0}.5 {0}.75 "
# where each stroke of one cycle falls, in matras
THEKAS = {
    "SK_teentaal": (16, " ".join(map(str, range(16)))),
    "SK_teentaal_drut": (16, " ".join(map(str, range(16)))),
    "SK_teentaal_mahadrut": (16, " ".join(map(str, range(16)))),
    "SK_teentaal_punjabi": (16, "0 1.5 2.5 3 4 5.5 6.5 7 8 9.5 10.5 11 12 13.5 14.5 15"),
    "SK_teentaal_vilambit": (
        16,
        "0 .75 1 1.75 2 2.5 3 4 4.75 5 5.75 6 6.5 7 8 8.75 9 9.75 10 10.5 11"
        + FOUR.format(12)
        + "13 13.75 14 14.5 15 15.5",
    ),
    "SK_dadra": (6, "0 1 2 3 4 5"),
    "SK_roopak": (7, "0 1 2 3 4 5 6"),
    "SK_ektaal": (12, EKTAAL),
    "SK_ektaal_drut": (12, EKTAAL),
    "SK_ektaal_vilambit": (
        12,
        "0 1 2 2.5" + FOUR.format(3) + "4 5 5.5 5.75 6 7 8 8.5" + FOUR.format(9) + "10 11 11.5 11.75",
    ),
    "SK_jhoomra": (
        14,
        "0 1.5" + FOUR.format(2) + "3 4 5 5.5" + FOUR.format(6) + "7 8.5" + FOUR.format(9) + "10 11 12 12.5"
        + FOUR.format(13),
    ),
}  # fmt: skip
STRETCHES = {"60%": (0.6, 0.6), "80%": (0.8, 0.8), "100%": (1.0, 1.0), "120%": (1.2, 1.2)}
STRETCHES |= {"60 to 120%": (0.6, 1.2), "120 to 60%": (1.2, 0.6)}
TIMES = 4
NEAR = 0.070


def theka(name: str) -> tuple[Array, Array, float]:
    """Strokes and matras of a recording, from its first sam to its last, and how long that is."""
    matras, places = THEKAS[name]
    at = np.asarray([float(p) for p in places.split()])
    marks = np.asarray([float(x.split()[0]) for x in (BOLS / f"{name}.txt").read_text().splitlines() if x.strip()])
    cycles, left = divmod(len(marks) - 1, len(at))
    if left:
        raise ValueError(f"{name}: {len(marks)} strokes, not whole cycles of {len(at)} and a sam")
    place = np.concatenate([*(at + k * matras for k in range(cycles)), [cycles * matras]])
    whole = place % 1 == 0
    beats = np.interp(np.arange(cycles * matras), place[whole], marks[whole])
    return marks[:-1] - marks[0], beats - marks[0], float(marks[-1] - marks[0])


def repeated(x: Array, length: float) -> Array:
    return np.concatenate([x + k * length for k in range(TIMES)])


def stretched(x: Array, length: float, how: tuple[float, float]) -> Array:
    """Times when the recording's speed goes evenly from the first number to the second."""
    grid = np.linspace(0.0, length, 4001)
    slow = 1.0 / np.interp(grid, [0.0, length], how)
    out = np.concatenate([[0.0], np.cumsum((slow[1:] + slow[:-1]) / 2 * np.diff(grid))])
    return np.asarray(np.interp(x, grid, out))


def offline(strokes: Array, stiff: float, rate: int = 100) -> Array:
    """The most likely beats behind all the strokes (Viterbi over tempo and place in the beat)."""
    count = int((strokes[-1] + 1.0) * rate)
    heard = np.full(count, 0.01)
    for t in strokes:
        k = np.arange(max(0, int(t * rate) - 3), min(count, int(t * rate) + 5))
        heard[k] = np.maximum(heard[k], 0.9 * np.exp(-0.5 * ((k / rate - t) / 0.012) ** 2))
    longs = np.arange(int(rate * 60 / 330), int(rate * 60 / 25) + 1)  # the follower's own range
    longest = int(longs[-1])
    turn = -stiff * np.abs(longs[None, :] / longs[:, None] - 1.0)
    turn -= np.log(np.exp(turn).sum(axis=1, keepdims=True))
    on = np.arange(longest)[None, :] * 16 < longs[:, None]
    there = np.arange(longest)[None, :] < longs[:, None]
    score = np.where(there, -np.log(longs.sum()), -np.inf)
    came = np.zeros((count, len(longs)), dtype=np.int16)
    last = (np.arange(len(longs)), longs - 1)
    for f in range(count):
        ends = score[last][:, None] + turn
        came[f] = ends.argmax(axis=0)
        score[:, 1:] = score[:, :-1]
        score[:, 0] = ends.max(axis=0)
        score = np.where(there, score + np.where(on, np.log(heard[f]), np.log((1 - heard[f]) / 15)), -np.inf)
    tempo, place = np.unravel_index(int(score.argmax()), score.shape)
    beats, f, i, p = [], count - 1, int(tempo), int(place)
    while f - p >= 0:
        f -= p
        beats.append(f / rate)
        i = int(came[f][i])
        f, p = f - 1, int(longs[i]) - 1
    return np.asarray(beats[::-1])


def measure(found: Array, true: Array) -> float:
    """F-measure with 70 ms either side, each beat used once."""
    hit = i = j = 0
    while i < len(found) and j < len(true):
        if abs(found[i] - true[j]) <= NEAR:
            hit, i, j = hit + 1, i + 1, j + 1
        elif found[i] < true[j]:
            i += 1
        else:
            j += 1
    return 2 * hit / max(1, len(found) + len(true))


def follow(strokes: Array, source: str) -> Array:
    engine = Engine(mute=1, vary_every=0)
    beats: list[float] = []
    for t in strokes:
        # what is heard now is known a moment later, as in life
        beats += [n.time for n in engine.skip(t + 0.03) if n.what == "matra"]
        engine.hear(t, source)
    return np.asarray(beats + [n.time for n in engine.skip(float(strokes[-1]) + 0.3) if n.what == "matra"])


def one_theka(job: tuple[str, str]) -> dict[str, Any]:
    import soundfile

    name, how = job
    marks, beats, length = theka(name)
    x, rate = soundfile.read(TABLA / f"{name}.wav", always_2d=True)
    first = float((BOLS / f"{name}.txt").read_text().split()[0])
    heard = ours(x.mean(axis=1), rate) - first
    heard = heard[(heard > -0.05) & (heard < length - 0.05)]
    out: dict[str, Any] = {"name": name, "how": how}
    true = stretched(repeated(beats, length), TIMES * length, STRETCHES[how])
    for kind, strokes in (("marked", marks), ("heard", heard)):
        s = stretched(np.maximum(repeated(strokes, length), 0.0), TIMES * length, STRETCHES[how])
        got = follow(s, "drum")
        # everybody is judged from where our tabla came in
        begin = got[0] - NEAR
        rows = {"ours": got, "offline_stiff": offline(s, 100.0), "offline_loose": offline(s, 30.0)}
        out[kind] = {k: measure(v[v >= begin], true[true >= begin]) for k, v in rows.items()}
    return out


def tabla(pool: ProcessPoolExecutor) -> dict[str, Any]:
    found = list(pool.map(one_theka, [(n, h) for n in THEKAS for h in STRETCHES]))
    rows: dict[str, Any] = {}
    for kind in ("marked", "heard"):
        rows[kind] = {}
        for how in (*STRETCHES, "all"):
            part = [f[kind] for f in found if how in (f["how"], "all")]
            mean = {k: round(float(np.mean([p[k] for p in part])), 3) for k in part[0]}
            best = max(mean["offline_stiff"], mean["offline_loose"])
            rows[kind][how] = {**mean, "points_behind": round(100 * (best - mean["ours"]), 1)}
        rows[kind]["by_theka"] = {
            n: round(float(np.mean([f[kind]["ours"] for f in found if f["name"] == n])), 3) for n in THEKAS
        }
    passed = {k: rows[k]["all"]["points_behind"] <= 8.0 for k in ("marked", "heard")}
    return {"recordings": len(THEKAS), "players": 1, "rows": {"F8": {**rows, "passed": passed}}}


def one_singer(file: str) -> list[dict[str, Any]]:
    import soundfile

    raga, who = file.split("/")
    text = (VARNAM / "Notations_Annotations" / "annotations" / "taalas" / raga / f"{who}.svl").read_text("utf-8")
    marks = [(int(a) / 44_100, int(b)) for a, b in re.findall(r'frame="(\d+)" label="\d+\.(\d+)"', text)]
    t = np.asarray([m[0] for m in marks])
    sams = [i for i, m in enumerate(marks) if m[1] == 1 and i + 8 < len(marks) and marks[i + 8][1] == 1]
    usual = float(np.median([t[i + 8] - t[i] for i in sams]))
    whole = [i for i in sams if abs((t[i + 8] - t[i]) / usual - 1) < 0.25]
    runs: list[list[int]] = []
    for i in whole:
        if runs and runs[-1][-1] + 8 == i:
            runs[-1].append(i)
        else:
            runs.append([i])
    sound = next((VARNAM / "Audio").glob(f"*-by-{who}-in-{raga}-raaga.mp3"))
    x, rate = soundfile.read(sound, always_2d=True)
    notes = ours(x.mean(axis=1), rate)
    # counts that are exactly even were filled in between two sams and tell nothing about the voice
    real = float(np.median(np.abs(np.diff(t, 2)))) > 0.002
    out = []
    for run in runs:
        if len(run) < 8:
            continue
        first, last = run[0], run[-1] + 8
        given, begin = t[first : first + 9], t[first]
        voice = notes[(notes > given[-1] + 0.05) & (notes < t[last] + 0.1)]
        engine, beats = Engine(mute=1, vary_every=0), []
        for time, source in [(v, "tap") for v in given] + [(v, "note") for v in voice]:
            beats += [n.time for n in engine.skip(time - begin + 0.03) if n.what == "matra"]
            engine.hear(time - begin, source)
        beats += [n.time for n in engine.skip(t[last] - begin + 1.0) if n.what == "matra"]
        ours_, cycle, told, lost = [], [], [], []
        for i in run[2:]:
            matra = (t[i + 8] - t[i]) / 8
            k = i - first - 4  # the tabla joins on the fifth count
            nearest = np.asarray(beats)[np.abs(np.asarray(beats) - (t[i] - begin)).argmin()]
            ours_.append(float(nearest - (t[i] - begin)))
            lost.append(k >= len(beats) or abs(beats[k] - nearest) > matra / 2)
            cycle.append(float(2 * t[i - 8] - t[i - 16] - t[i]))
            told.append(float(t[i - 1] + np.mean(np.diff(t[i - 5 : i])) - t[i]))
        out.append(
            {
                "file": file, "who": who, "real": real, "ours": ours_, "last_cycle": cycle, "told_every_count": told,
                "lost": lost, "notes_a_count": len(voice) / max(1, last - first - 8),
            }
        )  # fmt: skip
    return out


def singer(pool: ProcessPoolExecutor) -> dict[str, Any]:
    folder = VARNAM / "Notations_Annotations" / "annotations" / "taalas"
    files = sorted(f"{p.parent.name}/{p.stem}" for p in folder.glob("*/*.svl"))
    runs = [r for part in pool.map(one_singer, files) for r in part]

    def line(some: list[dict[str, Any]], key: str) -> dict[str, float]:
        x = 1000 * np.abs(np.concatenate([r[key] for r in some]))
        return {
            "median_ms": round(float(np.median(x)), 1), "p95_ms": round(float(np.quantile(x, 0.95)), 1),
            "within_60_ms": round(float(np.mean(x <= 60)), 3),
        }  # fmt: skip

    real = [r for r in runs if r["real"]]
    rows: dict[str, Any] = {
        "ours": line(runs, "ours"), "same_as_the_last_cycle": line(runs, "last_cycle"),
        "told_every_count_before_sam": line(real, "told_every_count"),
        "share_of_sams_on_another_count": round(float(np.mean(np.concatenate([r["lost"] for r in runs]))), 3),
        "notes_a_count": round(float(np.mean([r["notes_a_count"] for r in runs])), 2),
        "by_singer": {w: line([r for r in runs if r["who"] == w], "ours") for w in sorted({r["who"] for r in runs})},
    }  # fmt: skip
    return {
        "recordings": len({r["file"] for r in runs}), "singers": len({r["who"] for r in runs}),
        "sams": sum(len(r["ours"]) for r in runs), "rows": {"F9": {**rows, "passed": rows["ours"]["p95_ms"] <= 60}},
    }  # fmt: skip


def main() -> None:
    what = sys.argv[1]
    with ProcessPoolExecutor(3) as pool:
        result = {"tabla": tabla, "singer": singer}[what](pool)
    day = sys.argv[2] if len(sys.argv) > 2 else None
    full = {"what": f"following: {what}", "bar_file": BARS, "engine_sha256": fingerprint(), **result}
    print(json.dumps(full, indent=1))
    if day:
        path = ROOT / "results" / f"{day}-following-{what}.json"
        path.write_text(json.dumps({"date": day, **full}, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
