"""What she does in the film, from the needle to the horn: twenty-three and a half seconds in one take.

The try, the search and the finding are the performance that the three styles were tested on (acting.py), moved to their places.
Before them she listens; between them she comes close and slips; after them she dances. `pose(t)` gives all of it for one moment.
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import acting
from acting import ease

CLOCK = json.loads((Path(__file__).parent / "clock" / "film.json").read_text(encoding="utf-8"))
MARKS = CLOCK["marks"]
BEAT = CLOCK["beat_s"]
NEEDLE, FIRST, SECOND, THIRD, FOUND, BLOOM, LAST = (MARKS[k] for k in ("needle", "first", "second", "third", "found", "bloom", "last"))
JOIN = 23.4  # from here on the horn fills the picture, and the page takes over
Keys = list[tuple[float, float]]

LISTENS: dict[str, Keys] = {  # the needle, the song, a small wish
    "rise": [(0, 0.06), (0.30, 0.18), (0.55, 0.0), (1.2, 0.08), (2.4, 0.12), (4.1, 0.16)],
    "lean": [(0, 0.46), (0.42, 0.52), (0.75, 0.24), (1.5, 0.34), (2.4, 0.22), (3.3, 0.34), (4.2, 0.30)],
    "nod": [(0, -0.30), (0.42, -0.34), (0.62, 0.06), (1.6, 0.12), (3.5, 0.10), (3.8, 0.0), (4.2, 0.06)],
    "turn": [(0, 0.86), (0.42, 0.90), (0.8, 0.56), (1.8, 0.34), (3.3, 0.36), (3.65, 0.66), (4.15, 0.36)],
    "tilt": [(0, 0.06), (0.6, 0.10), (1.35, 0.20), (2.25, -0.04), (3.15, 0.20), (3.8, 0.06), (4.2, 0.10)],
    "shrug": [(0, 0.10), (0.42, 0.35), (0.7, 0.0), (3.6, 0.0), (4.15, 0.25)],
    "eyes": [(0, 1.08), (0.42, 1.12), (0.48, 0), (0.56, 0), (0.66, 1.0), (1.55, 0.92), (1.80, 0), (3.30, 0), (3.46, 0.95), (4.22, 0.95), (4.36, 0)],
    "squeeze": [(0, 0)],
    "brow": [(0, 0.55), (0.42, 0.75), (0.5, 0.2), (0.7, 0.85), (1.8, 0.35), (3.4, 0.5), (4.3, 0.1)],
    "worry": [(0, 0.2), (0.8, 0.0), (3.4, 0.15), (3.9, 0.45), (4.3, 0.1)],
    "smile": [(0, 0.05), (0.45, 0.1), (0.9, 0.55), (2.4, 0.8), (3.6, 0.55), (4.2, 0.35)],
    "wide": [(0, 0.35), (0.9, 0.55), (2.4, 0.65), (4.2, 0.5)],
    "gape": [(0, 0.10), (0.42, 0.16), (0.6, 0), (4.02, 0), (4.16, 0.28), (4.38, 0.2), (4.48, 0)],
    "hand_x": [(0, 0.0), (0.42, 0.04), (4.1, -0.02), (4.4, 0.06)],
    "hand_y": [(0, -0.50), (0.42, -0.40), (0.8, -0.56), (4.0, -0.56), (4.4, -0.34)],
    "hand": [(0, 0.5), (0.8, 0.3), (4.4, 0.35)],
    "other_x": [(0, 0.10), (4.4, 0.04)],
    "other_y": [(0, -0.62), (0.42, -0.52), (0.8, -0.64), (4.4, -0.72)],
    "puff": [(0, 0)],
    "wake": [(0, 0.0), (0.5, 0.0), (0.9, 0.07), (2.4, 0.09), (4.4, 0.02)],
    "sun": [(0, 0)],
    "horn": [(0, 0.0), (0.45, 0.0), (0.6, 0.10), (0.9, 0.0)],
}  # fmt: skip

SLIPS: dict[str, Keys] = {  # the second try, from SECOND: so close that she already smiles, and then it goes
    "rise": [(-0.25, 0.0), (0.55, 0.14), (0.95, 0.50), (1.25, 0.66), (2.3, 0.74), (2.75, 0.48), (3.0, 0.10), (3.3, 0.04)],
    "lean": [(-0.25, 0.40), (0.2, 0.28), (0.9, 0.18), (1.3, 0.06), (2.2, 0.02), (2.9, 0.22), (3.3, 0.36)],
    "nod": [(-0.2, 0.02), (0.55, 0.10), (0.95, 0.32), (1.4, 0.36), (2.3, 0.42), (2.8, 0.04), (3.1, -0.14), (3.42, 0.02)],
    "turn": [(-0.12, 0.66), (0.3, 0.40), (0.8, 0.20), (2.4, 0.12), (2.84, 0.10), (2.97, -0.16), (3.10, 0.24), (3.22, -0.10), (3.34, 0.20), (3.52, 0.60)],
    "tilt": [(-0.12, 0.26), (0.6, 0.10), (1.0, -0.02), (2.3, -0.08), (3.0, 0.04), (3.5, 0.24)],
    "shrug": [(-0.2, 0.0), (0.8, 0.10), (1.05, 0.52), (1.7, 0.60), (2.3, 0.35), (2.75, 0.10), (3.0, -0.08)],
    "eyes": [(-0.60, 0.55), (-0.54, 0.0), (-0.44, 0.0), (-0.34, 1.0), (0.02, 0.9), (0.16, 0), (2.70, 0), (2.80, 1.05), (3.24, 1.0), (3.31, 0), (3.39, 0.95)],
    "squeeze": [(0.8, 0.05), (1.05, 0.55), (1.5, 0.7), (2.1, 0.25), (2.6, 0.1)],
    "brow": [(0.0, 0.25), (1.05, 0.0), (1.6, 0.4), (2.3, 0.75), (2.8, 0.95), (3.1, 0.15), (3.45, 0.35)],
    "worry": [(0.0, 0.3), (1.1, -0.4), (1.6, 0.3), (2.3, 0.5), (2.85, 0.8), (3.2, 0.9), (3.5, 0.6)],
    "smile": [(-0.3, 0.1), (0.5, 0.2), (1.05, -0.3), (1.7, 0.0), (2.35, 0.40), (2.75, -0.1), (2.95, -0.55), (3.4, -0.2)],
    "wide": [(0.4, 0.45), (1.05, 0.55), (2.35, 0.58), (2.85, 0.28), (3.4, 0.4)],
    "gape": [(-0.42, 0), (-0.28, 0.28), (-0.06, 0.2), (0.0, 0), (2.70, 0), (2.84, 0.34), (3.08, 0.10), (3.2, 0)],
    "hand_x": [(0.0, 0.10), (0.6, 0.20), (1.05, 0.34), (2.3, 0.40), (2.75, 0.30), (3.1, 0.04)],
    "hand_y": [(-0.3, -0.62), (0.1, -0.30), (0.6, -0.04), (1.05, 0.30), (1.7, 0.38), (2.3, 0.46), (2.72, 0.24), (3.1, -0.60)],
    "hand": [(0.0, 0.4), (1.05, 0.10), (1.7, 0.2), (2.3, 0.6), (2.8, 1.0), (3.1, 0.15)],
    "other_x": [(0.0, 0.0), (1.05, -0.08), (2.9, 0.0)],
    "other_y": [(0.0, -0.70), (1.05, -0.48), (2.4, -0.46), (3.0, -0.72)],
    "puff": [(2.86, 0), (2.96, 0.55), (3.16, 0.1), (3.3, 0)],
    "wake": [(0.0, 0.02), (1.25, 0.10), (2.3, 0.20), (2.9, 0.05)],
    "sun": [(1.25, 0.0), (2.3, 0.10), (2.9, 0.0)],
    "horn": [(-0.25, 0.0), (0.12, 1.12), (0.35, 1.0)],
}  # fmt: skip

DANCES: dict[str, Keys] = {  # from BLOOM, in seconds; six beats are 1.8 of them
    "rise": [(0.75, 0.80), (1.2, 1.0), (1.8, 0.92), (3.4, 1.0), (3.6, 0.80), (3.9, 1.0), (4.5, 0.80), (4.8, 1.0), (5.4, 0.72), (5.8, 1.05), (6.4, 0.9), (7.2, 1.05)],
    "lean": [(0.75, 0.0), (1.05, 0.30), (1.95, -0.32), (3.4, 0.0), (3.9, 0.32), (4.8, -0.32), (5.5, 0.0), (6.3, 0.26), (6.9, 0.34), (7.2, 0.28)],
    "nod": [(0.8, 0.22), (1.8, 0.16), (2.6, 0.30), (3.6, 0.16), (5.4, 0.10), (5.9, 0.32), (6.5, 0.12), (7.2, 0.18)],
    "turn": [(0.7, 0.0), (1.05, -0.18), (1.95, 0.16), (3.6, 0.0), (3.9, 0.22), (4.8, -0.22), (5.6, 0.0), (6.2, 0.30), (6.7, 0.66), (7.2, 0.50), (7.6, 0.20)],
    "tilt": [(0.7, 0.05), (1.05, 0.36), (1.95, -0.36), (3.4, 0.0), (3.9, 0.34), (4.8, -0.34), (5.6, 0.0), (6.9, 0.10), (7.3, 0.22)],
    "shrug": [(0.7, 0.05), (3.9, 0.2), (4.35, 0.0), (4.8, 0.2), (5.4, 0.0), (7.1, 0.3), (7.5, 0.05)],
    "eyes": [(0.60, 0), (1.32, 0), (1.44, 0.95), (1.98, 0.95), (2.06, 0), (3.52, 0), (3.64, 1.0), (4.62, 1.0), (4.68, 0), (4.76, 1.0), (5.34, 1.0), (5.42, 0), (6.24, 0),
             (6.36, 1.05), (7.12, 1.05), (7.24, 0)],
    "squeeze": [(0.6, 0)],
    "brow": [(0.7, 0.7), (3.7, 0.9), (5.4, 0.6), (6.4, 0.95), (7.3, 0.7)],
    "worry": [(0.6, 0.0)],
    "smile": [(0.6, 1.0)],
    "wide": [(0.6, 1.0)],
    "gape": [(0.7, 0.3), (1.8, 0.25), (3.5, 0.45), (3.75, 0.2), (5.6, 0.5), (6.3, 0.3), (7.1, 0.35), (7.4, 0.15)],
    # up and swaying, out for the first turn, one and then the other, together over her head for the second, and to the horn
    "hand_x": [(0.55, 0.74), (1.05, 0.95), (1.95, 0.50), (2.25, 1.0), (3.1, 1.0), (3.5, 0.40), (3.9, 0.34), (4.35, 0.42), (4.8, 0.62), (5.3, 0.40), (5.6, 0.16), (6.1, 0.18),
               (6.5, 0.72), (6.95, 0.84), (7.2, 0.88), (8.1, 0.80)],
    "hand_y": [(0.55, 0.92), (1.05, 0.70), (1.95, 0.98), (2.25, 0.18), (3.1, 0.22), (3.5, 0.30), (3.9, 1.05), (4.35, 0.75), (4.8, -0.42), (5.3, -0.20), (5.6, 1.10), (6.1, 1.12),
               (6.5, 0.20), (6.95, 0.26), (7.2, 0.36), (8.1, 0.36)],
    "hand": [(0.55, 1.0), (3.6, 1.0), (4.8, 0.2), (5.4, 0.8), (7.2, 1.0)],
    "other_x": [(0.55, -0.78), (1.05, -0.50), (1.95, -0.95), (2.25, -1.0), (3.1, -1.0), (3.5, -0.40), (3.9, -0.62), (4.35, -0.45), (4.8, -0.34), (5.3, -0.45), (5.6, -0.16),
                (6.1, -0.18), (6.5, -0.60), (7.0, -0.50), (7.3, -0.85)],
    "other_y": [(0.55, 0.90), (1.05, 0.98), (1.95, 0.68), (2.25, 0.18), (3.1, 0.22), (3.5, -0.10), (3.9, -0.42), (4.35, 0.10), (4.8, 1.05), (5.3, 0.5), (5.6, 1.10), (6.1, 1.12),
                (6.5, 0.10), (7.0, -0.20), (7.3, 0.45)],
    "puff": [(0.6, 0)],
    "wake": [(0.8, 1.0)],
    "sun": [(0.6, 1.0)],
    "horn": [(0.6, 1.1)],
}  # fmt: skip

# what only the film has: where she stands, on her feet or on her knees, and how far she has turned round
WHOLE: dict[str, Keys] = {
    "x": [(BLOOM + 0.4, 0.0), (BLOOM + 1.05, 0.14), (BLOOM + 1.95, -0.16), (BLOOM + 3.4, 0.05), (BLOOM + 3.9, 0.18), (BLOOM + 4.8, -0.14), (BLOOM + 5.6, 0.08), (BLOOM + 6.2, 0.24),
          (BLOOM + 6.85, 0.84), (BLOOM + 7.2, 0.90)],
    "stand": [(BLOOM - 0.25, 0.0), (BLOOM + 0.10, 1.0)],
    "whirl": [(BLOOM + 1.95, 0.0), (BLOOM + 2.15, -0.30), (BLOOM + 3.35, 6.50), (BLOOM + 3.6, 6.283), (BLOOM + 5.35, 6.283), (BLOOM + 5.5, 5.95), (BLOOM + 6.15, 12.70), (BLOOM + 6.35, 12.566)],
    # the horn turns to us
    "faces": [(LAST - 0.02, 0.0), (LAST + 0.62, 1.0)],
}  # fmt: skip
# (when, how long, how high): off the ground on the first beat, and small hops while she climbs with the tune
HOPS = [(BLOOM - 0.06, 0.52, 0.38), *((BLOOM + b * BEAT, 0.28, 0.15) for b in (3, 4.5, 6)), *((BLOOM + b * BEAT, 0.30, 0.21) for b in (12, 13.5, 15, 16.5)), (BLOOM + 20.9 * BEAT, 0.3, 0.12)]


def join(name: str) -> Keys:
    test = [(k[0], k[1]) for k in acting.KEYS[name]]
    parts = [
        LISTENS[name],
        [(FIRST + t, v) for t, v in test if t <= 3.3],
        [(SECOND + t, v) for t, v in SLIPS[name]],
        [(THIRD - 3.6 + t, v) for t, v in test if 3.6 < t <= 7.7],
        [(BLOOM + t, v) for t, v in DANCES[name]],
    ]
    out: Keys = []
    for part in parts:  # a part begins where its first key is: what the one before had planned after that is dropped
        if part:
            out = [k for k in out if k[0] < part[0][0] - 0.03] + part
    return out


KEYS = {name: join(name) for name in LISTENS} | WHOLE


def key(name: str, t: float) -> float:
    keys = KEYS[name]
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in itertools.pairwise(keys):
        if t < b[0]:
            return a[1] + (b[1] - a[1]) * ease((t - a[0]) / (b[0] - a[0]))
    return keys[-1][1]


def heard(name: str, t: float) -> float:
    row = CLOCK["frames"][name]
    at = min(len(row) - 1.001, max(0.0, t * CLOCK["fps"]))
    i = int(at)
    return float(row[i] + (row[i + 1] - row[i]) * (at - i))


def hop(t: float) -> float:
    return sum(4 * high * u * (1 - u) for at, long, high in HOPS if 0 < (u := (t - at) / long) < 1)


def pose(t: float) -> dict[str, float]:
    p = {name: key(name, t) for name in KEYS}
    hum, off = heard("hum", t), heard("beat_hz", t)
    # the beats between her note and the record's, as a push: strong when she is off, slower as she comes closer, gone when there
    p["shake"] = (math.sin(2 * math.pi * heard("beat", t)) if off > 0.05 else 0.0) * min(1.0, hum * 1.6) * min(1.0, off / 3)
    p["hum"], p["sing"], p["loud"], p["off"] = hum, heard("open", t), heard("loud", t), off
    p["breath"] = 0.5 + 0.5 * math.sin(2 * math.pi * t / 2.6)
    p["jump"] = hop(t)
    p["swing"] = p["lean"] - key("lean", t - 0.14) + 0.5 * (p["x"] - key("x", t - 0.14))  # what hangs from her comes after her
    p["lift"] = p["rise"] - key("rise", t - 0.12) + 0.9 * (p["jump"] - hop(t - 0.10)) + 0.3 * (p["stand"] - key("stand", t - 0.12))
    p["spin"] = p["turn"] - key("turn", t - 0.12)
    p["fling"] = (p["whirl"] - key("whirl", t - 0.10)) / 0.10  # radians a second
    p["t"] = t
    return p
