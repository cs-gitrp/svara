"""What she does, and when: one performance for every style.

Times are seconds of film/out/test.wav (film/score.py). Each line of the table is one thing about her, as a list of (time, value) that a
hand would key: hold, move, overshoot, settle. Nothing moves at the same moment as everything else, because nothing alive
does. `pose(t)` gives all of it for one moment, with what the sound itself is doing mixed in.
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

CLOCK = json.loads((Path(__file__).parent / "clock" / "test.json").read_text(encoding="utf-8"))
FOUND, BLOOM = CLOCK["marks"]["found"], CLOCK["marks"]["bloom"]
BEAT = CLOCK["beat_s"]

# (time, value): it eases from one to the next; a third number other than 1 makes the move snappier or lazier
KEYS: dict[str, list[tuple[float, ...]]] = {
    # how far she stretches up, 0 kneeling at rest, 1 as tall as she gets
    "rise": [(0, 0.10), (0.55, 0.14), (0.95, 0.52), (1.25, 0.62), (2.3, 0.55), (2.95, 0.08), (3.25, -0.10), (3.6, 0.0), (3.95, 0.02), (4.35, 0.22),
             (4.6, 0.38), (5.9, 0.74), (6.9, 0.76), (7.08, 0.42), (7.3, 1.12), (7.6, 0.96), (8.4, 1.0), (11.4, 0.95)],
    # leaning towards the horn (+) or back (-)
    "lean": [(0, 0.30), (0.9, 0.18), (1.3, 0.10), (2.9, 0.16), (3.2, 0.34), (3.6, 0.42), (4.1, 0.34), (4.6, 0.20), (5.9, 0.10), (6.9, 0.08),
             (7.08, 0.24), (7.35, -0.16), (8.2, -0.05), (11.4, -0.08)],
    # the head: nod (+ chin up), turn (+ towards the horn), tilt (+ ear to the shoulder on the horn's side)
    "nod": [(0, 0.06), (0.55, 0.10), (0.95, 0.40), (1.3, 0.46), (2.4, 0.38), (2.95, -0.18), (3.3, -0.24), (3.62, 0.02), (4.0, 0.0), (4.35, 0.16),
            (4.7, 0.20), (5.9, 0.30), (6.4, 0.28), (6.8, 0.16), (7.08, -0.05), (7.32, 0.36), (8.1, 0.22), (11.4, 0.24)],
    "turn": [(0, 0.30), (0.9, 0.22), (2.9, 0.24), (3.3, 0.40), (3.62, 0.66), (4.1, 0.52), (4.5, 0.24), (5.9, 0.10), (6.35, 0.10), (6.75, 0.50),
             (7.08, 0.42), (7.4, 0.02), (8.2, -0.16), (9.2, 0.10), (11.4, 0.0)],
    "tilt": [(0, 0.10), (0.6, 0.14), (1.0, -0.04), (2.4, -0.10), (3.0, 0.08), (3.62, 0.26), (4.1, 0.20), (4.6, 0.02), (5.9, -0.06), (6.9, -0.04),
             (7.35, 0.10), (7.8, -0.12), (8.7, 0.14), (9.6, -0.10), (11.4, 0.06)],
    # shoulders up to the ears when she strains
    "shrug": [(0, 0.05), (0.8, 0.10), (1.05, 0.75), (2.3, 0.80), (2.95, 0.0), (3.2, -0.12), (3.95, 0.0), (4.35, 0.55), (4.6, 0.34), (5.9, 0.10),
              (6.2, 0.0), (7.05, 0.2), (7.3, 0.45), (7.7, 0.1), (11.4, 0.08)],
    # eyes: 0 shut, 1 open, above 1 wide; `squeeze` is how hard they are shut
    "eyes": [(0, 0), (2.92, 0), (3.02, 0.62), (3.3, 0.55), (3.36, 0), (3.44, 0.0), (3.52, 1.0), (4.02, 0.9), (4.14, 0), (6.42, 0), (6.54, 0.85), (6.72, 1.12),
             (7.06, 1.15), (7.18, 0.0), (8.55, 0.0), (8.68, 0.95), (9.5, 0.95), (9.56, 0), (9.64, 0.95), (10.4, 0.9), (10.5, 0), (11.4, 0)],
    "squeeze": [(0, 0.0), (0.8, 0.1), (1.05, 0.9), (2.5, 1.0), (2.92, 0.3), (4.2, 0.1), (4.6, 0.45), (5.4, 0.3), (5.95, 0.0), (7.1, 0.0), (11.4, 0)],
    # brows: up (+) and the worried slant, inner ends up (+)
    "brow": [(0, 0.1), (0.8, 0.25), (1.05, -0.25), (2.4, -0.2), (3.0, 0.0), (3.5, 0.35), (4.1, 0.15), (4.6, 0.30), (5.9, 0.62), (6.5, 0.7),
             (6.75, 1.0), (7.1, 0.7), (7.35, 0.85), (11.4, 0.6)],
    "worry": [(0, 0.1), (0.9, 0.3), (1.1, -0.7), (2.4, -0.4), (2.95, 0.8), (3.4, 0.6), (4.2, 0.2), (4.6, 0.5), (5.6, 0.5), (6.0, 0.15), (7.2, 0.1), (11.4, 0.0)],
    # the mouth: smile (+) or not (-), width, and how open it is beyond what the voice asks for
    "smile": [(0, 0.35), (0.8, 0.2), (1.05, -0.55), (2.4, -0.6), (2.95, -0.45), (3.5, -0.1), (3.7, 0.15), (4.4, 0.0), (5.4, 0.05), (6.1, 0.35),
              (6.8, 0.85), (7.1, 0.8), (7.3, 1.0), (11.4, 1.0)],
    "wide": [(0, 0.5), (1.05, 0.62), (2.4, 0.6), (2.95, 0.35), (3.08, 0.22), (3.3, 0.4), (4.3, 0.36), (5.9, 0.5), (6.8, 0.75), (7.3, 1.0), (11.4, 0.95)],
    "gape": [(0, 0), (2.94, 0), (3.04, 0.22), (3.28, 0.0), (3.9, 0), (4.05, 0.30), (4.34, 0.22), (4.44, 0), (6.7, 0), (6.9, 0.22), (7.12, 0.15), (7.24, 0.4), (11.4, 0.2)],
    # the hand that follows the note in the air, as singers' hands do: across, up, and how open it is
    "hand_x": [(0, 0.10), (0.6, 0.16), (1.05, 0.30), (2.4, 0.28), (3.0, 0.05), (4.3, 0.06), (4.65, 0.30), (5.9, 0.42), (6.9, 0.42), (7.08, 0.2),
               (7.36, 0.95), (7.8, 0.82), (8.7, 0.95), (9.6, 0.8), (11.4, 0.85)],
    "hand_y": [(0, -0.30), (0.6, -0.12), (1.05, 0.28), (2.4, 0.20), (3.05, -0.72), (4.3, -0.62), (4.65, -0.10), (5.3, 0.24), (5.9, 0.46), (6.9, 0.47),
               (7.08, 0.05), (7.36, 0.98), (7.8, 0.78), (8.4, 0.95), (9.0, 0.75), (9.6, 0.92), (11.4, 0.8)],
    "hand": [(0, 0.35), (1.05, 0.05), (2.5, 0.0), (3.0, 0.5), (4.3, 0.4), (4.7, 0.3), (5.95, 0.75), (6.4, 1.0), (7.1, 0.5), (7.35, 1.0), (11.4, 1.0)],
    # the other hand holds her frock, then flies
    "other_x": [(0, 0.0), (1.05, -0.06), (2.95, 0.02), (6.9, 0.0), (7.08, -0.05), (7.42, -0.92), (7.9, -0.78), (8.8, -0.9), (11.4, -0.8)],
    "other_y": [(0, -0.72), (1.05, -0.50), (2.4, -0.50), (3.05, -0.78), (4.35, -0.62), (5.9, -0.55), (7.08, -0.62), (7.42, 0.86), (7.9, 0.62), (8.7, 0.84),
                (9.3, 0.62), (11.4, 0.7)],
    # what her hair and frock are thrown by, on top of what follows from the moves
    "puff": [(0, 0), (3.02, 0), (3.12, 1.0), (3.34, 0.2), (3.5, 0.0), (11.4, 0)],
    # the room: how far the colour has come in, and how much sun
    "wake": [(0, 0.0), (0.9, 0.10), (1.3, 0.04), (2.9, 0.0), (4.6, 0.06), (5.9, 0.34), (6.9, 0.42), (7.15, 0.46), (7.9, 1.0), (11.4, 1.0)],
    "sun": [(0, 0.0), (4.6, 0.0), (5.95, 0.22), (6.9, 0.34), (7.12, 0.34), (7.5, 1.0), (11.4, 0.92)],
    # the horn turns a little towards her when the record starts again
    "horn": [(0, 0.0), (3.35, 0.0), (3.72, 1.12), (3.95, 1.0), (7.1, 1.0), (7.3, 1.4), (7.6, 1.15), (11.4, 1.2)],
}  # fmt: skip


def ease(x: float) -> float:
    """Slow out, slow in, a little faster at the start than at the end: how a hand would draw it."""
    x = min(1.0, max(0.0, x))
    s = x * x * (3 - 2 * x)
    return s + 0.12 * math.sin(math.pi * s) * (1 - s)


def key(name: str, t: float) -> float:
    keys = KEYS[name]
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in itertools.pairwise(keys):
        if t < b[0]:
            return a[1] + (b[1] - a[1]) * ease((t - a[0]) / (b[0] - a[0]))
    return keys[-1][1]


def heard(name: str, t: float) -> float:
    frames = CLOCK["frames"][name]
    at = min(len(frames) - 1.001, max(0.0, t * CLOCK["fps"]))
    i = int(at)
    return float(frames[i] + (frames[i + 1] - frames[i]) * (at - i))


def pose(t: float) -> dict[str, float]:
    p = {name: key(name, t) for name in KEYS}
    hum, off = heard("hum", t), heard("beat_hz", t)
    # the beats between her note and the record's, as a push: strong when she is off, slower as she comes closer, gone when there
    p["shake"] = (math.sin(2 * math.pi * heard("beat", t)) if off > 0.05 else 0.0) * min(1.0, hum * 1.6) * min(1.0, off / 3)
    p["hum"], p["sing"], p["loud"], p["off"] = hum, heard("open", t), heard("loud", t), off
    # breathing: small, and held while she holds the note
    p["breath"] = 0.5 + 0.5 * math.sin(2 * math.pi * t / 2.6)
    if t > BLOOM:  # she sways with the dadra: one swing to three beats
        turn = (t - BLOOM) / (3 * BEAT)
        grow = min(1.0, (t - BLOOM) / 0.6)
        p["lean"] += 0.13 * grow * math.sin(math.pi * turn)
        p["tilt"] += 0.12 * grow * math.sin(math.pi * (turn - 0.18))
        p["rise"] += 0.07 * grow * abs(math.sin(math.pi * turn))
    p["swing"] = p["lean"] - key("lean", t - 0.14)  # what hangs from her comes after her
    p["lift"] = p["rise"] - key("rise", t - 0.12)
    p["spin"] = p["turn"] - key("turn", t - 0.12)
    p["t"] = t
    return p
