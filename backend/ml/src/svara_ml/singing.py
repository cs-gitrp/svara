"""How well the engine hears how high somebody sings (core/svara-core/src/voice.rs).

    python -m svara_ml.singing set               # clips 1 to 10, with the numbers in the engine
    python -m svara_ml.singing search 100        # new numbers from those clips (needs core/build.sh --tune)
    python -m svara_ml.singing record <date>     # clips 11 to 40, once, into results/

The bars are in evals/bars/2026-12-26-voice.json. Recordings: vocadito (Zenodo 5578807, CC BY 4.0) in data/vocadito/.
The baseline needs librosa, which the project doesn't: run with `uv run --no-sync --with librosa`. Its answers are kept
in .scratch/.
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

import numpy as np

from svara_ml.engine import ROOT, Engine, fingerprint
from svara_ml.players import TUNE

Line = np.ndarray[Any, np.dtype[np.float64]]
DATA = ROOT / "data" / "vocadito"
KEPT = ROOT / ".scratch" / "pyin"
RANGE = (62.0, 1300.0)


def sound(clip: int) -> tuple[Line, int]:
    import soundfile

    x, rate = soundfile.read(DATA / "Audio" / f"vocadito_{clip}.wav", always_2d=True)
    return x.mean(axis=1), rate


def by_hand(clip: int) -> tuple[Line, Line]:
    rows = np.loadtxt(DATA / "Annotations" / "F0" / f"vocadito_{clip}_f0.csv", delimiter=",")
    return rows[:, 0], rows[:, 1]


def ours(clip: int, ways: dict[str, float] | None = None) -> tuple[Line, Line]:
    x, rate = sound(clip)
    engine = Engine(rate=rate, mute=1, voice=1, **({} if ways is None else {"file": TUNE}))  # type: ignore[arg-type]
    for name, value in (ways or {}).items():
        engine.way(f"voice.{name}", value)
    heard = [n for n in engine.listen(x) if n.what == "sung"]
    return np.array([n.time for n in heard]), np.array([n.data[0] for n in heard])


def pyin(clip: int) -> tuple[Line, Line]:
    file = KEPT / f"{clip}.npy"
    if not file.exists():
        import librosa

        x, rate = sound(clip)
        hop = round(rate / 100)
        hz, _, _ = librosa.pyin(x, fmin=RANGE[0], fmax=RANGE[1], sr=rate, frame_length=2048, hop_length=hop)
        KEPT.mkdir(parents=True, exist_ok=True)
        np.save(file, np.stack([np.arange(len(hz)) * hop / rate, np.nan_to_num(hz)]))
    times, hz = np.load(file)
    return times, hz


def compare(clip: int, how: str, ways: dict[str, float] | None = None) -> dict[str, float]:
    """Counts, so that clips can be added up. Every moment marked by hand gets the answer nearest in time."""
    times, true = by_hand(clip)
    at, hz = ours(clip, ways) if how == "ours" else pyin(clip)
    near = np.clip(np.searchsorted(at, times), 1, len(at) - 1)
    near -= times - at[near - 1] < at[near] - times
    said = hz[near]
    sings, voiced = true > 0, said > 0
    both = sings & voiced
    off = np.full(len(true), 1e9)
    off[both] = 1200 * np.log2(said[both] / true[both])
    folded = np.where(both, np.abs((off + 600) % 1200 - 600), 1e9)
    right = np.abs(off) <= 50
    return {
        "moments": len(true), "sings": int(sings.sum()), "right": int(right.sum()), "folded": int((folded <= 50).sum()),
        "close": int((np.abs(off) <= 25).sum()), "missed": int((sings & ~voiced).sum()),
        "invented": int((~sings & voiced).sum()),
        "still": int((~sings & ~voiced).sum()), "off": float(np.sum(np.abs(off[right]))),
    }  # fmt: skip


def total(clips: range, how: str, ways: dict[str, float] | None = None) -> dict[str, float]:
    rows = {c: compare(c, how, ways) for c in clips}
    s = {k: sum(r[k] for r in rows.values()) for k in rows[clips[0]]}
    worst = min(rows, key=lambda c: rows[c]["right"] / rows[c]["sings"])
    return {
        "RPA": round(100 * s["right"] / s["sings"], 2), "RCA": round(100 * s["folded"] / s["sings"], 2),
        "RPA_25_cents": round(100 * s["close"] / s["sings"], 2),
        "OA": round(100 * (s["right"] + s["still"]) / s["moments"], 2),
        "missed": round(100 * s["missed"] / s["sings"], 2),
        "invented": round(100 * s["invented"] / (s["moments"] - s["sings"]), 2),
        "mean_cents_off": round(s["off"] / max(1, s["right"]), 1), "worst_clip": worst,
        "worst_clip_RPA": round(100 * rows[worst]["right"] / rows[worst]["sings"], 1), "moments": int(s["moments"]),
    }  # fmt: skip


def search(rounds: int) -> None:
    """Random steps from the best so far. Notes count twice as much as the silences between, a wrong octave more."""
    text = (ROOT / "core" / "svara-core" / "src" / "voice.rs").read_text(encoding="utf-8")
    best = {n: float(v) for n, v in re.findall(r"^    (\w+) = ([\d.]+);", text[: text.index("\n}")], re.M)}
    r = np.random.default_rng(1)

    def worth(ways: dict[str, float]) -> tuple[float, dict[str, float]]:
        t = total(range(1, 11), "ours", ways)
        return 2 * t["RPA"] + t["OA"] - 2 * (t["RCA"] - t["RPA"]), t

    top, row = worth(best)
    print(round(top, 2), row, flush=True)
    for k in range(rounds):
        step = 0.35 * (1 - k / rounds) + 0.05
        ways = {n: v * float(np.exp(step * r.standard_normal())) if r.random() < 0.5 else v for n, v in best.items()}
        score, row = worth(ways)
        if score > top:
            top, best = score, ways
            print(k, round(top, 2), {n: round(v, 4) for n, v in best.items()}, row, flush=True)


def main() -> None:
    what = sys.argv[1]
    if what == "search":
        return search(int(sys.argv[2]))
    clips = range(1, 11) if what == "set" else range(11, 41)
    out = {how: total(clips, how) for how in ("ours", "pyin")}
    for how, row in out.items():
        print(how, json.dumps(row))
    if what == "record":
        o, p = out["ours"], out["pyin"]
        file = ROOT / "results" / f"{sys.argv[2]}-voice.json"
        passed = {"V1": o["RPA"] >= p["RPA"] - 2, "V2": o["OA"] >= p["OA"] - 2, "V3": o["RCA"] - o["RPA"] <= 1}
        about = {"bars": "evals/bars/2026-12-26-voice.json", "engine": fingerprint(), "clips": "11 to 40"}
        file.write_text(json.dumps({**about, **out, "passed": passed}, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
