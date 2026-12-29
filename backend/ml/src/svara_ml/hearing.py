"""How well the ear (core/svara-core/src/ear.rs) finds the strokes of a real tabla.

    python -m svara_ml.hearing train             # the training half, with the numbers in the engine
    python -m svara_ml.hearing search 300        # new numbers, from the training half only (needs core/build.sh --tune)
    python -m svara_ml.hearing test              # the test half, against the baseline. For the record, not for choosing

Recordings: IIT Bombay, "4-way tabla stroke transcription" (Zenodo 24908253, CC BY 4.0), in data/iitb-audio/. A stroke
is found when the ear names a time within 25 ms of it, each used once. The baseline is spectral flux with peak picking,
the usual first method (Boeck et al. 2012), which sees 23 ms windows.
"""

from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache, partial
from typing import Any

import numpy as np

from svara_ml.engine import ROOT, Engine
from svara_ml.players import TUNE

Sound = np.ndarray[Any, np.dtype[np.float64]]
DATA = ROOT / "data" / "iitb-audio" / "x" / "4way-tabla-ismir21-dataset"
FOUND = ROOT / ".scratch" / "ears.json"
NEAR = 0.025


def chosen() -> dict[str, float]:
    text = (ROOT / "core" / "svara-core" / "src" / "ear.rs").read_text(encoding="utf-8")
    block = text[text.index("tunable! {") :]
    return {n: float(v) for n, v in re.findall(r"^    (\w+) = ([\d.]+);", block[: block.index("\n}")], re.M)}


@lru_cache(maxsize=256)
def sound(path: str, seconds: float) -> tuple[Sound, int]:
    import soundfile

    x, rate = soundfile.read(path, always_2d=True)
    return x.mean(axis=1)[: int(seconds * rate)], rate


def marked(half: str, name: str, seconds: float) -> Sound:
    """Every stroke marked by hand, whichever of the four kinds it is. Two hands at once are one stroke."""
    times: list[float] = []
    for kind in ("b", "d", "rb", "rt"):
        file = DATA / half / "onsets" / kind / f"{name}.onsets"
        if file.exists():
            times += [float(line.split()[0]) for line in file.read_text().splitlines() if line.strip()]
    out: list[float] = []
    for t in sorted(times):
        if t < seconds and (not out or t - out[-1] > 0.01):
            out.append(t)
    return np.asarray(out)


def ours(x: Sound, rate: int, ears: dict[str, float] | None = None) -> Sound:
    engine = Engine(rate=rate, mute=1) if ears is None else Engine(rate=rate, file=TUNE, mute=1)
    for name, value in (ears or {}).items():
        engine.way(f"ear.{name}", value)
    return np.asarray([n.time for n in engine.listen(x)])


def flux(x: Sound, rate: int, over: float = 0.12) -> Sound:
    """The baseline: rises of the log spectrum, summed; a peak is kept when it stands above its surroundings."""
    window, hop = int(0.0232 * rate), int(0.005 * rate)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, (window // 2, window)), window)[::hop]
    power = np.abs(np.fft.rfft(frames * np.hanning(window), axis=1))
    edges = np.unique(np.geomspace(2, power.shape[1] - 1, 50).astype(int))
    bands = np.log1p(100 * np.add.reduceat(power, edges, axis=1) / window)
    rise = np.maximum(bands[2:] - bands[:-2], 0).mean(axis=1)
    out: list[float] = []
    for i in range(1, len(rise) - 1):
        around = rise[max(0, i - 20) : i + 2]
        time = (i + 1) * hop / rate
        if rise[i] >= rise[max(0, i - 6) : i + 2].max() and rise[i] > around.mean() + over:
            if not out or time - out[-1] > 0.03:
                out.append(time)
    return np.asarray(out)


def match(found: Sound, true: Sound) -> tuple[int, list[float]]:
    """How many were found, and by how much each was late."""
    late, i, j = [], 0, 0
    while i < len(found) and j < len(true):
        gap = found[i] - true[j]
        if abs(gap) <= NEAR:
            late.append(float(gap))
            i, j = i + 1, j + 1
        elif gap < 0:
            i += 1
        else:
            j += 1
    return len(late), late


def one(name: str, half: str, how: str, seconds: float, ears: dict[str, float] | None) -> dict[str, Any]:
    x, rate = sound(str(DATA / half / "audios" / f"{name}.wav"), seconds)
    true = marked(half, name, min(seconds, len(x) / rate))
    # the ear needs a moment to get used to the room, as it does in life
    true = true[true > 0.15]
    found = flux(x, rate) if how == "flux" else ours(x, rate, ears)
    found = found[found > 0.15 - NEAR]
    hit, late = match(found, true)
    return {"name": name, "hit": hit, "found": len(found), "true": len(true), "late": late}


def total(rows: list[dict[str, Any]]) -> dict[str, float]:
    hit, found, true = (sum(r[k] for r in rows) for k in ("hit", "found", "true"))
    late = np.concatenate([np.asarray(r["late"]) for r in rows if r["late"]]) if hit else np.zeros(1)
    return {
        "f": round(2 * hit / max(1, found + true), 4), "precision": round(hit / max(1, found), 4),
        "recall": round(hit / max(1, true), 4), "late_ms": round(1000 * float(np.median(late)), 1),
        "spread_ms": round(1000 * float(np.std(late)), 1), "strokes": true,
    }  # fmt: skip


def names(half: str) -> list[str]:
    return sorted(p.stem for p in (DATA / half / "audios").glob("*.wav"))


def not_strokes() -> list[tuple[Sound, int]]:
    """Ten seconds each of what must not be taken for a stroke: hiss, a rumble, a hum, a tanpura."""
    r, rate = np.random.default_rng(4), 16_000
    t = np.arange(10 * rate) / rate
    hiss = 0.03 * r.standard_normal(len(t))
    rumble = np.convolve(r.standard_normal(len(t)), np.hanning(400) / 200, mode="same") * 0.2
    hum = 0.1 * np.sin(2 * np.pi * 50 * t) + 0.05 * np.sin(2 * np.pi * 150 * t) + 0.002 * r.standard_normal(len(t))
    tanpura = Engine(rate=rate, tabla=0, tanpura=0.8).play(10.0)[0].mean(axis=0).astype(np.float64)
    return [(hiss, rate), (rumble, rate), (hum, rate), (tanpura, rate)]


def wrong(ears: dict[str, float] | None) -> float:
    """False strokes a minute in those."""
    return sum(int((ours(x, rate, ears) > 0.5).sum()) for x, rate in not_strokes()) / (4 * 9.5 / 60)


def trial(ears: dict[str, float], some: list[str]) -> float:
    score = total([one(n, "train", "ear", 60.0, ears) for n in some])
    askew = 0.0005 * score["spread_ms"] + 0.001 * abs(score["late_ms"])
    return score["f"] - 0.002 * min(wrong(ears), 60.0) - askew


def search(rounds: int) -> None:
    """Random steps from the best so far, on every other training file, whole: the start of a recording is slower than
    the rest, and would teach the wrong thing. One process, beside other work."""
    r = np.random.default_rng(0)
    some = names("train")[::2]
    best = json.loads(FOUND.read_text(encoding="utf-8")) if FOUND.exists() else chosen()
    top = trial(best, some)
    print(f"start {top:.4f}", flush=True)
    for k in range(rounds):
        ears = {n: float(v * np.exp((r.random() < 0.35) * r.normal(0, 0.25))) for n, v in best.items()}
        if (got := trial(ears, some)) > top:
            top, best = got, ears
            print(f"{k} {top:.4f}", flush=True)
            FOUND.write_text(json.dumps(best, indent=1), encoding="utf-8")


def main() -> None:
    what = sys.argv[1]
    if what == "search":
        return search(int(sys.argv[2]))
    half = "test" if what == "test" else "train"
    ears = json.loads(FOUND.read_text(encoding="utf-8")) if what == "found" else None
    with ProcessPoolExecutor(3) as pool:
        for how in ("ear", "flux"):
            rows = list(pool.map(partial(one, half=half, how=how, seconds=60.0, ears=ears), names(half), chunksize=4))
            print(how, json.dumps(total(rows)))
    print("false strokes a minute in hiss, rumble, hum and tanpura:", round(wrong(ears), 1))


if __name__ == "__main__":
    main()
