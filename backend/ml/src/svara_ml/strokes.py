"""How near the engine's tabla comes to a recorded one, and the search that set its numbers.

    python -m svara_ml.strokes check        # the engine's strokes against the recordings
    python -m svara_ml.strokes fit na 700   # new numbers for a stroke in core/svara-core/src/drum.rs

The recordings are mmiron's tabla kit (CC0, freesound.org pack 8162), 26 strokes of one tabla with its Sa near C#4, as
FLAC files in data/tabla-mmiron-cc0/. Distance is the root mean square difference of loudness in 24 bands over time, in
dB, once in short steps for the attack and once in long ones for the ring. It means little alone, so it is printed
beside the distance between two recorded takes of the same stroke. It is not a listening test.

Needs the `sound` extra (scipy, soundfile).
"""

from __future__ import annotations

import sys
from typing import Any

import numpy as np

from svara_ml.engine import ROOT, Engine

Sound = np.ndarray[Any, np.dtype[np.float64]]
KIT = ROOT / "data" / "tabla-mmiron-cc0"
RATE = 44_100
SA = 279.0
EDGES = np.geomspace(60, 14_000, 25)
# takes of the same stroke, what the notation calls it, and how long it is worth looking at (seconds)
TAKES: dict[str, tuple[tuple[str, ...], str, float]] = {
    "na": (("na", "na_o"), "Na", 0.5),
    "tin": (("tas1", "tas2"), "Tin", 0.8),
    "tun": (("tun1", "tun2", "tun3"), "Tun", 0.8),
    "te": (("te1", "te2", "te_m"), "Te", 0.15),
    "re": (("re", "te_ne"), "Re", 0.12),
    "ge": (("ghe2", "ghe3", "ghe7"), "Ge", 0.9),
    "ka": (("ke2", "ke3"), "Ka", 0.08),
}
DAYAN = (1.125, 2.0, 3.0, 4.06, 4.83, 5.22, 6.2, 7.4, 9.4)
BAYAN = (1.0, 1.9, 2.82, 3.02, 3.68, 4.03, 4.8, 5.02, 6.2)
MODES = len(DAYAN)


def even(x: Sound) -> Sound:
    """Starts at the stroke, and the first quarter second has an energy of one."""
    x = x - np.median(x[-200:])
    x = x[max(0, int(np.argmax(np.abs(x) > 0.04 * np.abs(x).max())) - 6) :]
    return np.asarray(x / np.sqrt(np.sum(x[: RATE // 4] ** 2)))


def recorded(name: str) -> Sound:
    import soundfile

    x, rate = soundfile.read(KIT / f"tabla_{name}.flac", always_2d=True)
    if rate != RATE:
        raise ValueError(f"{name}: {rate} Hz")
    return even(x.mean(axis=1))


def played(bol: str, seconds: float) -> Sound:
    """One stroke by the engine as shipped, dry."""
    engine = Engine(f"X {bol} - - -", rate=RATE, tanpura=0, air=0, own_before=0, own_after=0, sa=SA, vary_every=0)
    for k in range(4):
        engine.play(0.1 + 1.5 * k - engine.now)
        engine.hear(0.1 + 1.5 * k)
    sound, notes = engine.play(1.6 + seconds)
    start = next(n.time for n in notes if n.what == "stroke")
    begin = engine.now - sound.shape[1] / RATE
    return even(sound.mean(axis=0)[int((start - begin) * RATE) - 40 :].astype(np.float64))


def picture(x: Sound, seconds: float) -> list[Sound]:
    from scipy.signal import stft

    n = int(seconds * RATE)
    x = np.pad(x[:n], (256, max(0, n - len(x)) + 256))
    out = []
    for window, hop in ((256, 64), (2048, 512)):
        f, _, z = stft(x, RATE, nperseg=window, noverlap=window - hop)
        band, power = np.digitize(f, EDGES), np.abs(z) ** 2
        rows = [power[band == i].sum(axis=0) for i in range(1, len(EDGES)) if (band == i).any()]
        level = 10 * np.log10(np.asarray(rows) + 1e-12)
        level = level[:, : int((0.03 if window == 256 else seconds) * RATE / hop) + 2]
        out.append(np.maximum(level, level.max() - 55))
    return out


def distance(a: list[Sound], b: list[Sound]) -> float:
    return float(np.sqrt(np.mean([np.mean((p - q[:, : p.shape[1]]) ** 2) for p, q in zip(a, b, strict=True)])))


def between_takes(pictures: list[list[Sound]]) -> float:
    return float(np.mean([distance(a, b) for i, a in enumerate(pictures) for b in pictures[i + 1 :]]))


def check() -> dict[str, dict[str, float]]:
    out = {}
    for name, (takes, bol, seconds) in TAKES.items():
        real = [picture(recorded(t), seconds) for t in takes]
        ours = picture(played(bol, seconds), seconds)
        out[name] = {
            "ours_to_recorded_db": round(float(np.mean([distance(r, ours) for r in real])), 1),
            "between_two_takes_db": round(between_takes(real), 1),
        }
    return out


def model(v: Sound, ratios: tuple[float, ...], pitch: Sound, noise: Sound) -> Sound:
    """The same drum head as in drum.rs, written with arrays. `v` holds logs: gives, rings, contact, skin noise."""
    n, m = len(pitch), MODES
    t = np.arange(n) / RATE
    contact = max(8, int(np.clip(np.exp(v[2 * m]), 0.0003, 0.006) * RATE))
    h = np.arange(contact, 0, -1) / contact
    push = 6 * h * (1 - h) / contact
    turn = 2 * np.pi * np.cumsum(pitch) / RATE
    y = np.zeros(n)
    for ratio, gives, rings in zip(ratios, np.exp(v[:m]), np.clip(np.exp(v[m : 2 * m]), 0.003, 0.8), strict=True):
        z = np.zeros(n, complex)
        z[:contact] = push * np.exp(-1j * turn[:contact] * ratio + t[:contact] / rings)
        y += gives * np.imag(np.cumsum(z) * np.exp(1j * turn * ratio - t / rings))
    loud, length, colour = np.exp(v[2 * m + 1 :])
    k = min(n, int(length * RATE * 9) + 1)
    x = noise[:k] * loud * np.exp(-np.arange(k) / (length * RATE))
    w, low, band = min(2 * np.pi * colour / RATE, 1.2), 0.0, 0.0
    for i, value in enumerate(x):
        low += w * band
        band += w * (value - low - 0.9 * band)
        y[i] += band
    return np.asarray(y / np.sqrt(np.sum(y[: RATE // 4] ** 2)))


def fit(name: str, steps: int) -> None:
    takes, _, seconds = TAKES[name]
    real = [picture(recorded(t), seconds) for t in takes]
    r = np.random.default_rng(1)
    noise = np.random.default_rng(3).uniform(-1, 1, 2 * RATE)
    left = name in ("ge", "ka")
    t = np.arange(int(seconds * RATE)) / RATE
    pitch = np.full(len(t), 112.0 if left else SA)
    if name == "ge":
        pitch = 92.0 + 30.0 * np.exp(-np.maximum(t - 0.1, 0) / 0.09)
    dry = name in ("te", "re", "ka")
    rings = np.full(MODES, 0.006) if dry else 0.3 / np.arange(1, MODES + 1) ** 1.6
    v = np.log(np.concatenate([1.0 / np.arange(1, MODES + 1), rings, [0.0012, 0.4, 0.005, 1800.0]]))
    spread = np.concatenate([np.full(MODES, 0.5), np.full(MODES, 0.35), [0.3, 0.5, 0.4, 0.3]])

    def loss(u: Sound) -> float:
        ours = picture(model(u, BAYAN if left else DAYAN, pitch, noise), seconds)
        return float(np.mean([distance(p, ours) for p in real]))

    best, size = loss(v), 1.0
    for _ in range(steps):
        u = v + (r.random(len(v)) < 0.3) * spread * size * r.standard_normal(len(v))
        if (now := loss(u)) < best:
            best, v, size = now, u, min(size * 1.15, 1.5)
        else:
            size = max(size * 0.985, 0.06)
    print(f"{name}: {best:.1f} dB from the recordings, two takes are {between_takes(real):.1f} dB apart")
    print("gives", np.exp(v[:MODES]).round(4).tolist(), "\nrings", np.exp(v[MODES : 2 * MODES]).round(4).tolist())
    print("contact, noise", np.exp(v[2 * MODES :]).round(4).tolist())


if __name__ == "__main__":
    if sys.argv[1] == "fit":
        fit(sys.argv[2], int(sys.argv[3]))
    else:
        for stroke, row in check().items():
            ours, apart = row["ours_to_recorded_db"], row["between_two_takes_db"]
            print(f"{stroke:4s} {ours:5.1f} dB from the recordings, two takes {apart:.1f} dB apart")
