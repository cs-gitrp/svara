"""The film's music, and the clock its pictures move by.

    python film/score.py test        the eleven seconds the three styles were tried on: film/out/test.wav, film/clock/test.json
    python film/score.py film        the film: film/out/film.wav, film/clock/film.json

The tune is ours. A record plays it, thin and old; a child hums along and can't reach the high Sa. When two notes are
almost the same they beat: the sound swells and sinks as many times a second as the notes are apart. Those beats are
real here (two tones, added), and the picture shakes with them: `beat` in the JSON is their phase. As she gets closer
they slow down, and when she is there they stop. That stillness is the moment the film is about.

The orchestra is VSCO 2 Community Edition (CC0). The child is a synthesiser in this file: nobody's voice was copied.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from functools import cache
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "data" / "samples" / "VSCO-2-CE"
OUT = ROOT / "film" / "out"
RATE = 48000
FPS = 24
SA = 293.665  # D4
STEPS = {"S": 0, "r": 1, "R": 2, "g": 3, "G": 4, "m": 5, "M": 6, "P": 7, "d": 8, "D": 9, "n": 10, "N": 11}
rng = np.random.default_rng(7)

Audio = np.ndarray


def hz(note: str) -> float:
    """S R G ... ; a dash above is the octave above, a comma the one below: S' is the high Sa."""
    up = note.count("'") - note.count(",")
    return SA * 2 ** (STEPS[note[0]] / 12 + up)


# ---- the orchestra -------------------------------------------------------------------------------------------------

BANDS = {
    "violins": ("Strings/Violin Section/susVib", "_v1"),
    "violins_full": ("Strings/Violin Section/susVib", "_v2"),
    "violas": ("Strings/Viola Section/susvib", "_v1"),
    "celli": ("Strings/Cello Section/susvib", "_v1"),
    "pizz": ("Strings/Violin Section/Pizz", "_v1_rr1"),
    "bass": ("Strings/Solo Contrabass/Pizz", "_v1_rr1"),
    "violin": ("Strings/Solo Violin/Arco Vib", "_p"),
    "harp": ("Strings/Harp", ""),
    "flute": ("Woodwinds/Flute/susvib", "_v1_1"),
    "clarinet": ("Woodwinds/Clarinet/susLong", "_v1"),
    "glock": ("Percussion/Glock", ""),
}


def pitch_of(x: Audio, rate: int, guess: float, octaves: tuple[int, ...] = (-1, 0, 1, 2)) -> float:
    """The real pitch of a sample, near what its name says, give or take octaves (the library counts octaves its own way)."""
    at = int(np.argmax(np.abs(x))) + int(0.08 * rate)
    n = 1 << 16
    part = x[at : at + n]
    part = np.pad(part * np.hanning(len(part)), (0, n - len(part)))
    spectrum = np.abs(np.fft.rfft(part, 4 * n))
    freqs = np.fft.rfftfreq(4 * n, 1 / rate)
    best, found = 0.0, guess
    for octave in octaves:
        for cents in range(-70, 71, 2):
            f = guess * 2 ** (octave + cents / 1200)
            if not 25 < f < 6000:
                continue
            k = np.arange(1, 7)
            idx = np.clip(np.round(f * k / freqs[1]).astype(int), 0, len(spectrum) - 1)
            # every harmonic counts, and the odd ones between them count against the octave below
            half = np.clip(np.round(f * (k - 0.5) / freqs[1]).astype(int), 0, len(spectrum) - 1)
            score = float(np.sum(np.log1p(spectrum[idx])) - 0.6 * np.sum(np.log1p(spectrum[half])))
            if score > best:
                best, found = score, f
    return found


@cache
def band(name: str) -> list[tuple[float, Audio]]:
    folder, mark = BANDS[name]
    out = []
    raw = []
    for file in sorted((SAMPLES / folder).glob("*.wav")):
        if mark and mark not in file.stem:
            continue
        found = re.search(r"_([A-G])(#?)(\d)", file.stem)
        if not found:
            continue
        semis = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[found[1]] + bool(found[2]) + 12 * (int(found[3]) + 1)
        x, rate = sf.read(file, always_2d=True)
        if x.shape[1] == 1:
            x = np.repeat(x, 2, axis=1)
        loud = np.abs(x).max(axis=1)
        start = max(0, int(np.argmax(loud > 0.02 * loud.max())) - int(0.004 * rate))
        x = x[start:]
        raw.append((440 * 2 ** ((semis - 69) / 12), x, rate))
    # all samples of an instrument are named the same number of octaves away from the truth: ask the majority
    votes = [round(np.log2(pitch_of(x.mean(axis=1), rate, named) / named)) for named, x, rate in raw]
    octave = 1 if name == "pizz" else max(set(votes), key=votes.count)  # the plucked ones are too short to vote
    for named, x, rate in raw:
        pitch = pitch_of(x.mean(axis=1), rate, named, (octave,))
        if rate != RATE:
            x = signal.resample_poly(x, RATE, rate, axis=0)
        out.append((pitch, x / max(1e-9, np.abs(x).max())))
    return out


def play(name: str, f: float | Audio, lasts: float, gain: float = 1.0, attack: float = 0.005, release: float = 0.12) -> Audio:
    """One note on an instrument. `f` may be a curve, one value a sample: then the note glides."""
    first = float(np.atleast_1d(f)[0])
    pitch, x = min(band(name), key=lambda p: abs(np.log2(p[0] / first)))
    n = int((lasts + release) * RATE)
    speed = np.broadcast_to(np.asarray(f, float) / pitch, (n,)) if np.ndim(f) == 0 else np.resize(np.asarray(f, float) / pitch, n)
    where = np.concatenate([[0.0], np.cumsum(speed)[:-1]])
    where = where[where < len(x) - 3]
    y = np.stack([map_coordinates(x[:, c], [where], order=3, mode="constant") for c in (0, 1)], axis=1)
    y = np.pad(y, ((0, n - len(y)), (0, 0)))
    env = np.ones(n)
    a, r = int(attack * RATE), int(release * RATE)
    env[:a] = np.linspace(0, 1, a) ** 1.5 if a else 1
    env[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return gain * y * env[:, None]


class Page:
    """Sheet music with a tape under it."""

    def __init__(self, lasts: float) -> None:
        self.tape = np.zeros((int(lasts * RATE), 2))

    def put(self, at: float, x: Audio, pan: float = 0.0) -> None:
        i = int(at * RATE)
        n = min(len(x), len(self.tape) - i)
        if n <= 0:
            return
        side = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * np.sqrt(2)
        self.tape[i : i + n] += (x if x.ndim == 2 else np.repeat(x[:, None], 2, axis=1))[:n] * side


# ---- the child -----------------------------------------------------------------------------------------------------


def slow(n: int, a_second: float, gen: np.random.Generator) -> Audio:
    """A slow random wander, about this many turns a second, between about -1 and 1."""
    knots = max(4, int(n / RATE * a_second) + 4)
    return np.interp(np.linspace(0, knots - 1, n), np.arange(knots), gen.standard_normal(knots)) * 0.7


def voice(f: Audio, loud: Audio, open_: Audio, seed: int = 3, nudge: Audio | float = 0.0, press: Audio | float = 0.0) -> Audio:
    """A small voice following a pitch curve. `open_` goes from 0 (humming, lips closed) to 1 ("aa").

    Harmonics of the pitch, each as strong as a throat of a child's size lets it be, with the little unevenness every
    voice has, and breath that comes and goes with each opening of the vocal folds. `nudge` moves its phase, in radians.
    `press` is effort: a tight throat has stronger harmonics and more air in it, and it shakes.
    """
    gen = np.random.default_rng(seed)
    n = len(f)
    f = f * 2 ** ((slow(n, 9, gen) * 5 + slow(n, 31, gen) * 3) * (1 + 1.1 * press) / 1200)
    phase = 2 * np.pi * np.cumsum(f) / RATE + nudge
    out = np.zeros(n)
    # where the throat rings: frequency, width, strength; humming goes through the nose
    hum = [(300, 140, 1.0), (1150, 260, 0.10), (2300, 420, 0.07), (3400, 500, 0.03)]
    aa = [(980, 170, 1.0), (1650, 190, 0.62), (3250, 300, 0.30), (4300, 380, 0.20), (5400, 500, 0.08)]

    def ring(shape: list[tuple[float, float, float]], at: Audio) -> Audio:
        total = np.zeros_like(at)
        for centre, wide, strong in shape:
            total += strong / np.sqrt(1 + ((at - centre) / wide) ** 2) ** 1.6
        return total

    for k in range(1, 28):
        here = k * f
        if here.min() > 9500:
            break
        tilt = k ** (-1.35 + 0.35 * loud * open_ + 0.45 * press)
        level = (1 - open_) * (ring(hum, here) + 0.16 * press * ring(aa, here)) * k**-0.55 + open_ * 1.5 * ring(aa, here)
        shimmer = 1 + 0.05 * slow(n, 14, gen)
        out += tilt * level * shimmer * np.sin(k * phase + 0.4 * k) * (here < 9500)
    noise = gen.standard_normal(n)
    air_hum = signal.sosfilt(signal.butter(2, [250, 1500], "band", fs=RATE, output="sos"), noise)
    air_aa = signal.sosfilt(signal.butter(2, [1500, 7500], "band", fs=RATE, output="sos"), noise)
    puff = 0.55 + 0.45 * np.sin(phase)
    out += puff * (0.045 * (1 + 1.4 * press) * (1 - open_) * air_hum + 0.06 * open_ * air_aa)
    return out * loud * (1 + 0.22 * press * np.sin(2 * np.pi * np.cumsum(7.5 + 1.2 * slow(n, 3, gen)) / RATE))


def breath(lasts: float, seed: int = 5) -> Audio:
    """A small breath in, before a note."""
    gen = np.random.default_rng(seed)
    n = int(lasts * RATE)
    x = signal.sosfilt(signal.butter(2, [900, 5200], "band", fs=RATE, output="sos"), gen.standard_normal(n))
    t = np.linspace(0, 1, n)
    return x * np.sin(np.pi * t**0.75) ** 2


def curve(points: list[tuple[float, float]], n: int, smooth: float = 0.03) -> Audio:
    """Straight between points (seconds, value), with the corners rounded."""
    t = np.arange(n) / RATE
    x, y = zip(*points, strict=True)
    out = np.interp(t, x, y)
    w = max(3, int(smooth * RATE))
    kernel = np.hanning(w)
    return np.convolve(np.pad(out, w, mode="edge"), kernel / kernel.sum(), mode="same")[w:-w]


# ---- the room and the record ---------------------------------------------------------------------------------------


def room(x: Audio, lasts: float, bright: float, seed: int = 11) -> Audio:
    gen = np.random.default_rng(seed)
    n = int(lasts * RATE)
    t = np.arange(n) / RATE
    tail = gen.standard_normal((n, 2)) * np.exp(-6.9 * t / lasts)[:, None]
    tail = signal.sosfilt(signal.butter(1, bright, "low", fs=RATE, output="sos"), tail, axis=0)
    tail = signal.sosfilt(signal.butter(1, 180, "high", fs=RATE, output="sos"), tail, axis=0)
    tail[: int(0.012 * RATE)] *= np.linspace(0, 1, int(0.012 * RATE))[:, None]
    tail /= np.sqrt((tail**2).sum(axis=0))
    return np.stack([signal.fftconvolve(x[:, c], tail[:, c])[: len(x)] for c in (0, 1)], axis=1)


def horn(x: Audio) -> Audio:
    """What a gramophone's horn lets through: the middle, a little pinched, in one place."""
    mono = x.mean(axis=1)
    y = signal.sosfilt(signal.butter(3, [330, 3300], "band", fs=RATE, output="sos"), mono)
    for centre, q, gain in ((820, 2.2, 0.9), (1900, 2.6, 0.7)):
        b, a = signal.iirpeak(centre, q, fs=RATE)
        y = y + gain * signal.lfilter(b, a, y)
    y = np.tanh(1.6 * y) / 1.6
    return np.repeat(y[:, None], 2, axis=1)


def crackle(n: int, seed: int = 13) -> Audio:
    """Dust in the groove: a soft hiss, and ticks that come round with the record (78 turns a minute)."""
    gen = np.random.default_rng(seed)
    out = 0.010 * signal.sosfilt(signal.butter(1, [600, 6000], "band", fs=RATE, output="sos"), gen.standard_normal(n))
    turn = 60 / 78
    marks = gen.uniform(0, turn, 5)
    ticks = [m + k * turn + gen.normal(0, 0.002) for k in range(int(n / RATE / turn) + 1) for m in marks]
    ticks += list(gen.uniform(0, n / RATE, int(n / RATE * 9)))
    for at in ticks:
        i = int(at * RATE)
        long = int(gen.uniform(0.0004, 0.0022) * RATE)
        if 0 <= i < n - long:
            out[i : i + long] += gen.normal(0, 0.05) * np.hanning(long) * np.sign(gen.standard_normal(long))
    return np.repeat(out[:, None], 2, axis=1)


def fade(n: int, points: list[tuple[float, float]]) -> Audio:
    return curve(points, n, 0.06)[:, None]


# ---- the test: she hums, misses, finds the note, lights up -----------------------------------------------------------

BEAT = 0.3
BAR = 6 * BEAT


def test() -> None:
    lasts = 11.4
    n = int(lasts * RATE)
    t = np.arange(n) / RATE
    top = hz("S'")
    found, bloom = 5.95, 4 * BAR

    # how far she is from the record, in cents
    first = [(0.0, 20), (BEAT * 2, 15), (BEAT * 2.2, 15), (0.98, -95), (1.35, -62), (1.8, -74), (2.45, -96), (2.9, -190)]
    second = [(4.42, -260), (4.62, -64), (4.9, -34), (5.2, -21), (5.55, -9), (found, 0), (12, 0)]
    away = curve(first + second, n, 0.05)

    # the notes under it: Pa, Dha, high Sa, twice
    steps = curve(
        [(0, 7), (0.55, 7), (0.63, 9), (0.86, 9), (0.95, 12), (3.4, 12), (3.41, 12), (12, 12)], n, 0.03
    )  # fmt: skip
    joy = [
        (bloom + 0.0, "S'", 2), (bloom + 0.6, "R'", 1), (bloom + 0.9, "G'", 2), (bloom + 1.5, "R'", 1),
        (bloom + 1.8, "S'", 2), (bloom + 2.4, "D", 1), (bloom + 2.7, "P", 4),
    ]  # fmt: skip
    f = SA * 2 ** (steps / 12 + away / 1200)
    for at, note, _ in joy:
        blend = np.clip((t - at + 0.035) / 0.07, 0, 1)
        blend = blend * blend * (3 - 2 * blend)
        f = f ** (1 - blend) * hz(note) ** blend
    shake = curve([(0, 0), (1.2, 0), (2, 12), (3, 6), (5.9, 0), (6.9, 0), (7.4, 10), (9, 24), (12, 30)], n, 0.1)
    f = f * 2 ** (shake * np.sin(2 * np.pi * np.cumsum(5.4 + 0.5 * slow(n, 2, rng)) / RATE) / 1200)
    loud = curve(
        [(0, 0), (0.05, 0.5), (0.55, 0.6), (0.6, 0.45), (0.66, 0.6), (0.9, 0.62), (1.1, 0.75), (2.2, 0.62), (2.75, 0.2), (2.95, 0),
         (4.4, 0), (4.5, 0.45), (5.2, 0.6), (5.95, 0.75), (6.9, 0.8), (7.13, 0.55), (7.25, 1), (8.9, 0.95), (9.0, 0.8), (9.1, 1), (9.85, 0.9),
         (11.0, 0.5), (11.3, 0)], n, 0.03
    )  # fmt: skip
    open_ = curve([(0, 0), (6.95, 0.0), (7.25, 1), (12, 0.9)], n, 0.08)
    # the record: a violin with a clarinet under it. It runs unevenly while she is off, and evens out as she gets closer.
    record = Page(lasts)
    wow = curve([(0, 1), (4.4, 0.8), (found, 0), (12, 0)], n, 0.2)

    def groove(at: float, long: float) -> Audio:
        part = slice(int(at * RATE), min(n, int((at + long + 0.3) * RATE)))
        # it never drifts so far that her beats with it would be a lie: the drift is part of `apart` below
        return 2 ** (wow[part] * 7 * np.sin(2 * np.pi * 1.3 * t[part]) / 1200)

    for start in (0.0, 2 * BAR):
        for at, note, beats in ((0, "P", 2), (2, "D", 1), (3, "S'", 8.6)):
            long = beats * BEAT if start == 0 or beats < 8 else bloom - start - at * BEAT
            g = groove(start + at * BEAT, long)
            # the clarinet has no vibrato: two steady tones are what beats are made of
            record.put(start + at * BEAT, play("clarinet", hz(note) * g, long, 0.44, 0.05, 0.16))
            record.put(start + at * BEAT, play("violin", hz(note) / 2 * g, long, 0.22, 0.08, 0.16))
    for start in (0.0, 2 * BAR):
        for at, notes in ((0, "S G"), (3, "S P"), (6, "S G"), (9, "S P")):
            for i, note in enumerate(notes.split()):
                record.put(start + at * BEAT + 0.012 * i, play("harp", hz(note) / (2 if i == 0 else 1), 1.0, 0.16, 0.001, 0.4))
    old = horn(record.tape) + crackle(n)

    # Two people who have found the same note hold on to each other. From there to the bloom she keeps step with the record,
    # and the last of the glide brings her in where the two waves lift each other.
    only = signal.butter(3, [500, 680], "band", fs=RATE, output="sos")
    turn = [np.unwrap(np.angle(signal.hilbert(signal.sosfiltfilt(only, x)))) for x in (old[:, 0], voice(f, loud, open_))]
    apart_ = turn[0] - turn[1]
    i, j, k = int(5.0 * RATE), int(found * RATE), int((bloom - 0.15) * RATE)
    nudge = np.zeros(n)
    nudge[j:k] = apart_[j:k] - apart_[j] + (apart_[j] + np.pi) % (2 * np.pi) - np.pi
    nudge[i:j] = nudge[j] * np.linspace(0, 1, j - i) ** 2
    nudge[k:] = nudge[k - 1]
    child = voice(f, loud, open_, nudge=signal.sosfiltfilt(signal.butter(2, 12, "low", fs=RATE, output="sos"), nudge))
    for at, long, level in ((3.95, 0.42, 0.055), (6.98, 0.2, 0.05)):
        b = breath(long)
        child[int(at * RATE) : int(at * RATE) + len(b)] += level * b

    # the bloom: everything the horn was holding back
    full = Page(lasts)
    for i, note in enumerate(["S,", "G,", "P,", "S", "R", "G", "P", "D", "S'", "R'", "G'", "P'", "D'", "S''"]):
        full.put(bloom - 0.42 + i * 0.03, play("harp", hz(note), 1.6, 0.10 + 0.012 * i, 0.001, 0.8), -0.5 + i / 14)
    for at, note, beats in joy:
        full.put(at, play("violins_full", hz(note), beats * BEAT, 0.34, 0.03, 0.22), -0.25)
        full.put(at, play("flute", hz(note) * 2, beats * BEAT, 0.13, 0.03, 0.18), 0.3)
        full.put(at, play("glock", hz(note) * 2, 1.2, 0.075, 0.001, 0.6), 0.45)
    chords = [(0, "S, P, G S'"), (6, "D,, S, G D"), (9, "P,, S, G P")]
    for at, notes in chords:
        long = (6 if at == 0 else 3 if at == 6 else 5) * BEAT
        for i, note in enumerate(notes.split()):
            who = ("celli", "celli", "violas", "violins")[i]
            full.put(bloom + at * BEAT, play(who, hz(note), long, (0.30, 0.22, 0.22, 0.16)[i], 0.06, 0.3), (0.4, 0.3, 0.1, -0.35)[i])
    for bar, root in ((0, "S,"), (1, "D,,"), (1.5, "P,,")):
        full.put(bloom + bar * BAR, play("bass", hz(root) / 2, 0.9, 0.5, 0.001, 0.3), 0.1)
    for b in range(12):
        if b % 6 in (1, 2, 4, 5):
            root = "S G" if b < 6 else ("D, S" if b < 9 else "S P")
            for note in root.split():
                full.put(bloom + b * BEAT, play("pizz", hz(note), 0.3, 0.11, 0.001, 0.2), -0.3)

    hers = np.repeat(child[:, None], 2, axis=1)
    old_level = fade(n, [(0, 1), (bloom - 0.1, 1.0), (bloom + 0.25, 0.0), (12, 0)])
    # two tones beat deepest when they are equally loud: she sings as loud as the record's note, where she closes in on it
    close = signal.sosfiltfilt(only, np.stack([old[:, 0], child]))
    near = slice(int(4.8 * RATE), int(5.9 * RATE))
    hers *= 0.62 * float(np.sqrt((close[0, near] ** 2).mean() / (close[1, near] ** 2).mean()))
    dry = 0.62 * old * old_level + hers + full.tape
    small = room(0.62 * old * old_level + hers, 0.55, 3800)
    large = room(full.tape + hers * fade(n, [(0, 0), (bloom - 0.3, 0.05), (bloom, 1), (12, 1)]), 2.2, 6500, 17)
    mix = dry + 0.26 * small + 0.34 * large
    mix *= fade(n, [(0, 1), (lasts - 0.9, 1), (lasts - 0.05, 0), (12, 0)])
    mix = signal.sosfilt(signal.butter(2, 45, "high", fs=RATE, output="sos"), mix, axis=0)
    peak = np.abs(mix).max()
    mix = np.tanh(mix / peak * 1.25) / np.tanh(1.25) * 0.89

    OUT.mkdir(exist_ok=True)
    sf.write(OUT / "test.wav", mix, RATE, subtype="PCM_24")

    # the clock: what the picture needs, once for every frame
    drift = wow * 7 * np.sin(2 * np.pi * 1.3 * t)
    singing = loud > 0.03
    apart = np.where(singing & (t < bloom), away - drift, 0.0)
    hertz = np.where(singing & (t < bloom), np.abs(top * (2 ** (apart / 1200) - 1)), 0.0)
    beat = np.cumsum(hertz) / RATE
    env = signal.sosfiltfilt(signal.butter(2, 9, "low", fs=RATE, output="sos"), np.abs(mix).mean(axis=1))
    at = (np.arange(int(lasts * FPS)) * RATE // FPS).astype(int)
    frames = {
        "apart": np.round(apart[at], 1), "beat_hz": np.round(hertz[at], 2), "beat": np.round(beat[at], 3),
        "hum": np.round(np.where(singing, loud, 0)[at], 3), "open": np.round(open_[at] * singing[at], 3),
        "loud": np.round(np.clip(env[at] / env.max(), 0, 1), 3),
    }  # fmt: skip
    marks = {
        "breath": 3.95, "second": 4.45, "found": found, "bloom": bloom, "joy": [[round(a, 3), x, b] for a, x, b in joy],
        "gives_up": 2.9, "miss": 0.98,
    }  # fmt: skip
    clock = {"fps": FPS, "lasts": lasts, "beat_s": BEAT, "marks": marks, "frames": {k: v.tolist() for k, v in frames.items()}}
    (ROOT / "film" / "clock" / "test.json").write_text(json.dumps(clock, separators=(",", ":")), encoding="utf-8", newline="\n")
    rms = 20 * np.log10(np.sqrt((mix**2).mean()))
    print(f"{lasts} s, peak before {peak:.2f}, level {rms:.1f} dB, {len(at)} frames; beats stop at {found} s")


# ---- the film --------------------------------------------------------------------------------------------------------

# The needle comes down, then a dadra of six quick beats to a bar. She tries three times, and the third time she has it. The record
# falls silent and only she is left (TOUCH); the gramophone answers her with three notes of its own (ANSWER); she sings them back
# (BACK); and then everything opens (BLOOM).
NEEDLE, START = 0.42, 0.9
FIRST, SECOND, THIRD, TOUCH, ANSWER, BACK, BLOOM, LAST = (START + bar * BAR for bar in (2, 4, 6, 8, 9, 10, 11, 15))
FOUND = THIRD + 2.35
LETS_GO = TOUCH + 0.98  # the end of her note
GULP = TOUCH + 1.52  # the horn has taken it in
SONG = [(0, "S'", 2), (2, "R'", 1), (3, "G'", 2), (5, "R'", 1), (6, "S'", 2), (8, "D", 1), (9, "P", 3)]
CLIMB = [(12, "P", 2), (14, "D", 1), (15, "S'", 2), (17, "R'", 1), (18, "G'", 2), (20, "R'", 1), (21, "G'", 1), (22, "P'", 1), (23, "D'", 1), (24, "S''", 7)]
THREE = [(0, "S'", 2), (2, "R'", 1), (3, "G'", 3)]  # what the horn says to her, and she says back


def tabla(lasts: float) -> Audio:
    """Svara's own tabla: the engine is tapped a pulse, plays dadra with it, and lands its tihai on the last sam."""
    sys.path.insert(0, str(ROOT / "backend" / "ml" / "src"))
    from svara_ml.engine import Engine

    e = Engine("X Dha Dhin Na | 0 Dha Tun Na", rate=RATE, sa=SA, tanpura=0, tabla=1, join_after=4, vary_every=0)
    start = BLOOM - 10 * BEAT  # it joins after four taps and calls the next sam its own
    parts = []
    for k in range(35):
        parts.append(e.play(start + k * BEAT - e.now)[0])
        if k < 34:
            e.hear(e.now, "tap", 0.8)
        if k == 26:
            e.tihai()
    e.stop()
    parts.append(e.play(2.0)[0])
    x = np.concatenate(parts, axis=1).T.astype(float)
    x[: int((BLOOM - 0.02) * RATE)] = 0
    out = np.zeros((int(lasts * RATE), 2))
    out[: min(len(out), len(x))] = x[: len(out)]
    return out / np.abs(out).max()


def film() -> None:
    lasts = 33.4
    n = int(lasts * RATE)
    t = np.arange(n) / RATE
    top = hz("S'")

    def then(start: float, points: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [(start + at, v) for at, v in points]

    # how far she is from the record, in cents: a miss, a near miss, and there. She slides into her notes from below, as children do.
    miss = [(-0.5, -210), (0.0, -210), (0.13, 15), (0.6, 15), (0.66, -70), (0.98, -95), (1.35, -62), (1.8, -74), (2.45, -96), (2.9, -190), (3.0, -190)]
    near = [(-0.1, -190), (0.0, -190), (0.13, 9), (0.6, 9), (0.66, -40), (0.98, -58), (1.25, -26), (1.7, -31), (2.15, -17), (2.45, -22), (2.75, -70), (2.90, -170)]
    there = [(0.82, -260), (1.02, -64), (1.3, -34), (1.6, -21), (1.95, -9), (2.35, 0), (20, 0)]
    away = curve([(0, 0), *then(FIRST, miss), *then(SECOND, near), *then(THIRD, there)], n, 0.05)
    # the notes under it: Pa, Dha, high Sa. After the second slip a small "oh" that falls. The third time she goes straight for the high one
    up = [(-0.1, 7), (0.55, 7), (0.63, 9), (0.86, 9), (0.95, 12), (2.9, 12)]
    steps = curve([(0, 7), *then(FIRST, up), *then(SECOND, up), *then(SECOND, [(2.96, 11.5), (3.24, 6)]), (THIRD + 0.1, 12), (40, 12)], n, 0.03)
    f = SA * 2 ** (steps / 12 + away / 1200)
    laugh = [(GULP + 0.05, 740, 0.55), (GULP + 0.19, 700, 0.62), (GULP + 0.33, 640, 0.36)]
    hers_ = [(at, pitch) for at, pitch, _ in laugh] + [(BACK + b * BEAT, hz(note)) for b, note, _ in THREE]
    hers_ += [(BLOOM + b * BEAT, hz(note)) for b, note, _ in SONG + CLIMB[:-4]] + [(LAST - 3 * BEAT, hz("S'"))]
    for at, pitch in hers_:
        blend = np.clip((t - at + 0.035) / 0.07, 0, 1)
        blend = blend * blend * (3 - 2 * blend)
        f = f ** (1 - blend) * pitch**blend
    for at, _, _ in laugh:  # each "ha" falls a little
        f = f * 2 ** (np.where((t > at) & (t < at + 0.12), -220 * (t - at) / 0.12, 0) / 1200)
    shake = curve([(0, 0), (FIRST + 1.2, 0), (FIRST + 2, 14), (SECOND, 4), (SECOND + 1.6, 10), (THIRD, 4), (FOUND, 0), (TOUCH, 0), (LETS_GO - 0.3, 16), (BACK, 6), (BACK + 1.6, 20),
                   (BLOOM + 0.2, 10), (BLOOM + 1.8, 22), (40, 26)], n, 0.1)  # fmt: skip
    f = f * 2 ** (shake * np.sin(2 * np.pi * np.cumsum(5.4 + 0.5 * slow(n, 2, rng)) / RATE) / 1200)
    # the first gives way with a crack (2.40), the second just as she thinks she has it
    try1 = [(0, 0), (0.06, 0.55), (0.5, 0.66), (0.6, 0.42), (0.68, 0.66), (0.9, 0.70), (1.15, 0.92), (2.1, 0.86), (2.38, 0.74), (2.42, 0.10), (2.47, 0.42), (2.8, 0.20), (2.95, 0)]
    try2 = [(0, 0), (0.06, 0.55), (0.5, 0.64), (0.6, 0.42), (0.68, 0.64), (0.9, 0.68), (1.25, 0.84), (2.2, 0.88), (2.5, 0.72), (2.75, 0.30), (2.88, 0), (2.95, 0), (3.0, 0.42), (3.24, 0)]
    try3 = [(0.8, 0), (0.92, 0.62), (1.6, 0.80), (2.35, 0.92), (3.2, 0.94)]
    alone = [(0.3, 0.98), (0.62, 0.92), (0.98, 0)]
    back = [(-0.05, 0), (0.03, 0.85), (0.56, 0.8), (0.6, 0.62), (0.66, 0.9), (0.86, 0.8), (0.9, 0.66), (0.97, 1), (1.55, 1), (1.66, 0)]
    sings = [(-0.07, 0.55), (0.05, 1), (1.7, 0.95), (1.8, 0.8), (1.9, 1), (2.65, 0.9), (3.5, 0.6), (3.56, 0), (3.6, 0), (3.66, 0.8), (6.2, 1), (6.35, 0.9), (6.9, 0.9), (7.15, 0.4), (7.2, 0)]
    ha = [(at + d, v * level) for at, _, level in laugh for d, v in ((-0.01, 0), (0.03, 1), (0.08, 0.5), (0.115, 0))]
    loud = curve([(0, 0), *then(FIRST, try1), *then(SECOND, try2), *then(THIRD, try3), *then(TOUCH, alone), *ha, *then(BACK, back), *then(BLOOM, sings), (40, 0)], n, 0.024)
    # her lips are shut while she hums. When the note is hers they open, and it is a song
    open_ = curve([(0, 0), (SECOND + 2.88, 0), (SECOND + 2.96, 0.45), (SECOND + 3.24, 0.5), (SECOND + 3.4, 0), (TOUCH - 0.12, 0), (TOUCH + 0.34, 0.85), (40, 1)], n, 0.06)
    press = curve([(0, 0), (FIRST + 0.6, 0.1), (FIRST + 1.1, 0.7), (FIRST + 2.4, 1), (FIRST + 3, 0.3), (SECOND + 0.6, 0.1), (SECOND + 1.1, 0.6), (SECOND + 1.8, 0.45), (SECOND + 2.4, 0.2),
                   (SECOND + 2.7, 0.8), (SECOND + 3.1, 0), (THIRD + 0.9, 0.5), (THIRD + 1.6, 0.35), (FOUND, 0.05), (TOUCH, 0), (40, 0)], n, 0.08)  # fmt: skip

    # the record: a violin with a clarinet under it. It runs unevenly while she is off, and evens out as she gets closer.
    record = Page(lasts)
    wow = curve([(0, 1), (SECOND, 0.9), (THIRD + 0.8, 0.7), (FOUND, 0), (40, 0)], n, 0.2)

    def groove(at: float, long: float) -> Audio:
        part = slice(int(at * RATE), min(n, int((at + long + 0.3) * RATE)))
        return 2 ** (wow[part] * 7 * np.sin(2 * np.pi * 1.3 * t[part]) / 1200)

    def line(at: float, note: str, long: float, under: float = 0.22) -> None:
        g = groove(at, long)
        # the clarinet has no vibrato: two steady tones are what beats are made of
        record.put(at, play("clarinet", hz(note) * g, long, 0.44, 0.05, 0.16))
        record.put(at, play("violin", hz(note) / 2 * g, long, under, 0.08, 0.16))

    for b, note, beats in SONG:  # first the whole song, small and far away
        line(START + b * BEAT, note, beats * BEAT)
    for start, hold in ((FIRST, 8.6), (SECOND, 8.6), (THIRD, 9.0)):
        for b, note, beats in ((0, "P", 2), (2, "D", 1), (3, "S'", hold)):
            line(start + b * BEAT, note, beats * BEAT, 0.12)
    for b, notes in ((0, "S G"), (3, "S P"), (6, "S G"), (9, "S P"), (12, "S G")):  # the harp stops where she begins
        for i, note in enumerate(notes.split()):
            record.put(START + b * BEAT + 0.012 * i, play("harp", hz(note) / (2 if i == 0 else 1), 1.0, 0.16, 0.001, 0.4))
    # it has heard her: a small "hm?" of its own, up from Pa
    g = np.linspace(0, 1, int(0.60 * RATE))
    said = play("clarinet", hz("P") * 2 ** ((5 + 4 * np.clip(g * 2.4 - 0.35, 0, 1) ** 0.7) / 12), 0.30, 0.5, 0.03, 0.12)
    record.put(GULP + 0.02, said)
    # She is close to us and the record is far away. While she tries, it steps back; when she stops, there it is again: that one, that note.
    steps_back = curve([(0, 1), (FIRST - 0.15, 1), (FIRST + 0.1, 0.42), (FIRST + 2.7, 0.42), (FIRST + 3.1, 0.95), (SECOND - 0.15, 0.95), (SECOND + 0.1, 0.42), (SECOND + 2.6, 0.42),
                        (SECOND + 3.0, 0.95), (THIRD + 0.6, 0.95), (THIRD + 1.0, 0.46), (TOUCH, 0.46), (LETS_GO, 1), (40, 1)], n, 0.12)  # fmt: skip
    far = horn(record.tape) * steps_back[:, None]
    dust = crackle(n) * fade(n, [(0, 0), (NEEDLE - 0.01, 0), (NEEDLE, 1), (40, 1)])
    old = far + dust
    # the needle touching down
    thump = np.zeros(n)
    i = int(NEEDLE * RATE)
    k = np.arange(int(0.16 * RATE)) / RATE
    thump[i : i + len(k)] = 0.30 * np.sin(2 * np.pi * 74 * k) * np.exp(-34 * k) + 0.10 * rng.standard_normal(len(k)) * np.exp(-190 * k)
    # and the horn swallowing, somewhere down in the box
    i, k = int((GULP - 0.03) * RATE), np.arange(int(0.22 * RATE)) / RATE
    thump[i : i + len(k)] += 0.26 * np.sin(2 * np.pi * np.cumsum(np.linspace(170, 88, len(k))) / RATE) * np.sin(np.pi * k / k[-1]) ** 2

    # two who have found the same note hold on to each other: from there on she keeps step with the record
    only = signal.butter(3, [500, 680], "band", fs=RATE, output="sos")
    turn = [np.unwrap(np.angle(signal.hilbert(signal.sosfiltfilt(only, x)))) for x in (old[:, 0], voice(f, loud, open_, press=press))]
    apart_ = turn[0] - turn[1]
    i, j, k_ = int((FOUND - 0.95) * RATE), int(FOUND * RATE), int((TOUCH - 0.05) * RATE)
    nudge = np.zeros(n)
    nudge[j:k_] = apart_[j:k_] - apart_[j] + (apart_[j] + np.pi) % (2 * np.pi) - np.pi
    nudge[i:j] = nudge[j] * np.linspace(0, 1, j - i) ** 2
    nudge[k_:] = nudge[k_ - 1]
    child = voice(f, loud, open_, nudge=signal.sosfiltfilt(signal.butter(2, 12, "low", fs=RATE, output="sos"), nudge), press=press)
    breaths = ((FIRST - 0.44, 0.38, 0.10), (SECOND - 0.46, 0.40, 0.11), (THIRD + 0.33, 0.46, 0.13), (LETS_GO + 0.16, 0.30, 0.10), (BACK - 0.34, 0.28, 0.09), (BLOOM - 0.2, 0.16, 0.06),
               (BLOOM + 3.54, 0.12, 0.05))  # fmt: skip
    for at, long, level in breaths:
        b = breath(long, int(at * 10))
        child[int(at * RATE) : int(at * RATE) + len(b)] += level * b
    for at, _, level in laugh:
        b = breath(0.10, int(at * 100))
        child[int((at - 0.06) * RATE) : int((at - 0.06) * RATE) + len(b)] += 0.16 * level * b
    huff = breath(0.36, 9) * np.linspace(1.4, 0.3, int(0.36 * RATE))  # she lets the first one go
    child[int((FIRST + 3.02) * RATE) : int((FIRST + 3.02) * RATE) + len(huff)] += 0.13 * huff

    # The answer: the horn's own voice, and it isn't small any more. What it sings comes out of the old sound into a real one.
    answer = Page(lasts)
    for b, note, beats in THREE:
        at, long = ANSWER + b * BEAT, beats * BEAT
        answer.put(at, play("violin", hz(note), long, 0.34, 0.06, 0.4))
        answer.put(at, play("violins", hz(note), long, 0.16, 0.10, 0.4))
        answer.put(at, play("clarinet", hz(note) / 2, long, 0.20, 0.05, 0.3))
        answer.put(at, play("harp", hz(note), 1.6, 0.20, 0.001, 0.8))
    for i, note in enumerate("S P G S'".split()):
        answer.put(ANSWER + 0.05 + 0.03 * i, play(("celli", "celli", "violas", "violas")[i], hz(note) / 2, 5.6 * BEAT, 0.12, 0.7, 0.5))
    grown = curve([(0, 0), (ANSWER, 0.0), (ANSWER + 1.3, 1.0), (40, 1)], n, 0.3)[:, None]
    answer_ = 2.4 * (horn(answer.tape) * (1 - grown) * 0.8 + answer.tape * grown)

    # the flower opens in her hands, she sings the three notes back, and the horn takes a breath as deep as the room
    full = Page(lasts)
    lands = ANSWER + 1.2
    for i, note in enumerate(["S'", "G'", "P'", "S''", "G''", "P''"]):
        full.put(lands + 0.055 * i, play("harp", hz(note), 1.4, 0.13, 0.001, 0.8), -0.4 + 0.1 * i)
        full.put(lands + 0.055 * i, play("glock", hz(note), 1.2, 0.045, 0.001, 0.6), 0.1 * i)
    for b, note, beats in THREE:
        full.put(BACK + b * BEAT, play("flute", hz(note), beats * BEAT, 0.10, 0.04, 0.2), 0.3)
        full.put(BACK + b * BEAT, play("harp", hz(note) / 2, 1.2, 0.12, 0.001, 0.5), -0.3)
    for i, note in enumerate("P, R P R'".split()):  # held back, and growing: it wants to go home
        n_ = int((6 * BEAT + 0.12) * RATE)
        full.put(BACK, play(("celli", "violas", "violas", "violins")[i], hz(note), 6 * BEAT, (0.48, 0.34, 0.31, 0.25)[i], 0.1, 0.12) * np.linspace(0.18, 1.0, n_)[:, None] ** 1.4, (0.4, 0.2, 0.1, -0.35)[i])
    for b in (1, 2, 4, 5):
        for note in ("P", "R'"):
            full.put(BACK + b * BEAT, play("pizz", hz(note), 0.3, 0.06 + 0.012 * b, 0.001, 0.2), -0.3)
    long = int(0.62 * RATE)
    air = signal.sosfilt(signal.butter(2, [400, 5200], "band", fs=RATE, output="sos"), np.random.default_rng(23).standard_normal((long, 2)), axis=0)
    full.put(BLOOM - 0.64, 0.085 * air * (np.linspace(0, 1, long) ** 2.4 * np.minimum(1, np.linspace(14, 0, long)))[:, None])

    # the bloom: everything the horn was holding back
    for i, note in enumerate(["S,", "G,", "P,", "S", "R", "G", "P", "D", "S'", "R'", "G'", "P'", "D'", "S''"]):
        full.put(BLOOM - 0.42 + i * 0.03, play("harp", hz(note), 1.6, 0.10 + 0.012 * i, 0.001, 0.8), -0.5 + i / 14)
        full.put(LAST - 0.42 + i * 0.03, play("harp", hz(note), 2.2, 0.08 + 0.010 * i, 0.001, 1.2), 0.5 - i / 14)
    for b, note, beats in SONG + CLIMB:
        at, long = BLOOM + b * BEAT, beats * BEAT
        end = 1.6 if b == 24 else 0.22
        full.put(at, play("violins_full", hz(note), long, 0.30 if b < 24 else 0.26, 0.03, end), -0.25)
        full.put(at, play("flute", hz(note) * (2 if b < 18 else 1), long, 0.13, 0.03, end), 0.3)
        full.put(at, play("glock", hz(note) * (2 if b < 22 else 1), 1.2, 0.075, 0.001, 0.6), 0.45)
        if 12 <= b < 24:  # the climb is answered a sixth below
            under = {"P": "R", "D": "G", "S'": "P", "R'": "D", "G'": "S'", "P'": "R'", "D'": "G'"}[note]
            full.put(at, play("violas", hz(under), long, 0.20, 0.04, 0.2), 0.2)
    chords = [(0, 6, "S, P, G S'"), (6, 3, "D,, S, G D"), (9, 3, "P,, S, G P"), (12, 3, "P,, R, D R'"), (15, 3, "D,, S, G D"), (18, 3, "S, P, G S'"), (21, 3, "P,, R, P R'"),
              (24, 7, "S,, P, G S'")]  # fmt: skip
    for b, beats, notes in chords:
        for i, note in enumerate(notes.split()):
            who = ("celli", "celli", "violas", "violins")[i]
            full.put(BLOOM + b * BEAT, play(who, hz(note), beats * BEAT, (0.30, 0.22, 0.22, 0.16)[i], 0.06, 2.0 if b == 24 else 0.3), (0.4, 0.3, 0.1, -0.35)[i])
        full.put(BLOOM + b * BEAT, play("bass", hz(notes.split()[0]) / 2, 0.9, 0.5, 0.001, 0.3), 0.1)
    for b in range(24):
        if b % 6 in (1, 2, 4, 5):
            root = next(c for at, long, c in reversed(chords) if at <= b).split()
            for note in root[-2:]:
                full.put(BLOOM + b * BEAT, play("pizz", hz(note), 0.3, 0.11, 0.001, 0.2), -0.3)
    drums = tabla(lasts)

    hers = np.repeat(child[:, None], 2, axis=1)
    old_level = fade(n, [(0, 1), (BLOOM - 0.1, 1.0), (BLOOM + 0.25, 0.0), (40, 0)])
    # how loud she is: a little louder than the record where it plays alone, so well above it where it steps back for her
    near_ = signal.sosfiltfilt(signal.butter(2, [200, 5000], "band", fs=RATE, output="sos"), np.stack([horn(record.tape)[:, 0], child]))
    song, tries = slice(int((START + 0.2) * RATE), int((FIRST - 0.3) * RATE)), slice(int((FIRST + 1.1) * RATE), int((FIRST + 2.3) * RATE))
    hers *= 0.62 * 1.4 * float(np.sqrt((near_[0, song] ** 2).mean() / (near_[1, tries] ** 2).mean()))
    hers *= fade(n, [(0, 1), (TOUCH, 1), (TOUCH + 0.4, 0.72), (BACK, 0.62), (BLOOM - 0.3, 0.64), (BLOOM, 0.86), (40, 0.86)])
    thump = np.repeat(thump[:, None], 2, axis=1)
    record_ = 0.62 * old * old_level
    dry = record_ + thump + hers + 0.62 * answer_ + full.tape + 0.62 * drums
    small = room(1.5 * record_ + 0.7 * hers + thump + 0.62 * answer_ * (1 - grown), 0.55, 3800)  # she stands closer to us than the horn does
    opens = fade(n, [(0, 0), (TOUCH - 0.1, 0.0), (TOUCH + 0.6, 0.55), (BACK, 0.6), (BLOOM, 1), (40, 1)])  # the walls go back as soon as the note is hers
    large = room(full.tape + 0.62 * answer_ * grown + 0.3 * drums + hers * opens, 2.2, 6500, 17)
    mix = dry + 0.26 * small + 0.34 * large
    mix *= fade(n, [(0, 1), (LAST + 2.4, 1), (lasts - 0.05, 0), (40, 0)])
    mix = signal.sosfilt(signal.butter(2, 45, "high", fs=RATE, output="sos"), mix, axis=0)
    # the quiet half is brought a little closer to the loud one: on a phone's speaker she has to be heard too
    mix *= fade(n, [(0, 1.4), (ANSWER, 1.4), (BLOOM - 0.05, 1.12), (40, 1.12)])
    peak = np.abs(mix).max()
    mix = np.tanh(mix / peak * 1.7) / np.tanh(1.7) * 0.89
    OUT.mkdir(exist_ok=True)
    sf.write(OUT / "film.wav", mix, RATE, subtype="PCM_24")

    # who is heard, in decibels: she has to lead wherever she sings
    hear = signal.butter(2, [200, 5000], "band", fs=RATE, output="sos")
    parts = [signal.sosfilt(hear, x) for x in (hers[:, 0], (record_ + 0.62 * answer_)[:, 0], (full.tape + 0.62 * drums).mean(axis=1))]
    for name, a, b in (("listens", START, FIRST - 0.2), ("first", FIRST + 0.1, FIRST + 2.6), ("second", SECOND + 0.1, SECOND + 2.6), ("third", THIRD + 1.0, FOUND), ("found", FOUND, TOUCH),
                       ("alone", TOUCH, LETS_GO - 0.1), ("answer", ANSWER, BACK), ("back", BACK, BLOOM - 0.3), ("song", BLOOM, BLOOM + 3.4), ("climb", BLOOM + 3.7, LAST - 0.5)):  # fmt: skip
        level = [10 * np.log10((x[int(a * RATE) : int(b * RATE)] ** 2).mean() + 1e-12) for x in parts]
        print(f"{name:8s} she {level[0]:6.1f}   the horn {level[1]:6.1f}   everything {level[2]:6.1f}")

    # the clock: what the picture needs, thirty times a second
    fps = 30
    drift = wow * 7 * np.sin(2 * np.pi * 1.3 * t)
    sounds = loud > 0.03
    with_it = sounds & (t < TOUCH) & ~((t > SECOND + 2.9) & (t < THIRD))
    apart = np.where(with_it, away - drift, 0.0)
    hertz = np.where(with_it, np.abs(top * (2 ** (apart / 1200) - 1)), 0.0)
    env = signal.sosfiltfilt(signal.butter(2, 9, "low", fs=RATE, output="sos"), np.abs(mix).mean(axis=1))
    at = (np.arange(int(lasts * fps)) * RATE // fps).astype(int)
    frames = {
        "apart": np.round(apart[at], 1), "beat_hz": np.round(hertz[at], 2), "beat": np.round((np.cumsum(hertz) / RATE)[at], 3),
        "hum": np.round(np.where(sounds, loud, 0)[at], 3), "open": np.round((open_ * sounds)[at], 3), "loud": np.round(np.clip(env[at] / env.max(), 0, 1), 3),
        "step": np.round(12 * np.log2(f[at] / top), 2),  # how high she sings, in semitones from the high Sa
    }  # fmt: skip
    marks = {"needle": NEEDLE, "start": START, "first": FIRST, "second": SECOND, "third": THIRD, "found": FOUND, "touch": TOUCH, "lets_go": LETS_GO, "gulp": GULP, "answer": ANSWER,
             "lands": lands, "back": BACK, "bloom": BLOOM, "last": LAST,
             "record": [[round(START + b * BEAT, 3), round(12 * np.log2(hz(note) / top), 2)] for b, note, _ in SONG]
             + [[round(s_ + b * BEAT, 3), v] for s_ in (FIRST, SECOND, THIRD) for b, v in ((0, -5), (2, -3), (3, 0))],
             "song": [[round(BLOOM + b * BEAT, 3), note, beats] for b, note, beats in SONG + CLIMB]}  # fmt: skip
    clock = {"fps": fps, "lasts": lasts, "beat_s": BEAT, "marks": marks, "frames": {k: v.tolist() for k, v in frames.items()}}
    (ROOT / "film" / "clock" / "film.json").write_text(json.dumps(clock, separators=(",", ":")), encoding="utf-8", newline="\n")
    rms = 20 * np.log10(np.sqrt((mix**2).mean()))
    print(f"{lasts} s, peak before {peak:.2f}, level {rms:.1f} dB, {len(at)} frames; found at {FOUND:.2f}, opens at {BLOOM:.2f}, last at {LAST:.2f}")


PARTS: dict[str, Callable[[], None]] = {"test": test, "film": film}

if __name__ == "__main__":
    PARTS[sys.argv[1]]()
