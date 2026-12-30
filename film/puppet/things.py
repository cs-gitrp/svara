"""The woollen things of Svara's world as shapes: the page has pictures of them (props.py), the film hangs them up (scene.py).

Each is built around the middle, about two units tall, and hands its parts to `put(shape, paint, hairs, long, felt)`. A near thing may
also say where no hair grows (`bare`), because something lies on it.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable

import numpy as np

import kit

V = np.array
Put = Callable[..., None]
A, B, DARK, PALE = "a", "b", "dark", "pale"


def lathe(profile: list[tuple[float, float]], rot: np.ndarray, at: np.ndarray, around: int = 96, n: int = 60) -> kit.Shape:
    """A shape turned on a wheel: (radius, height) pairs."""
    line = kit.smooth_line(V([(r, z, 0) for r, z in profile]), n)
    a = np.linspace(0, 2 * np.pi, around, endpoint=False)
    r = np.maximum(line[:, :1], 0.001)
    p = np.stack([r * np.cos(a), r * np.sin(a), np.repeat(line[:, 1:2], around, axis=1)], axis=-1).reshape(-1, 3)
    return p @ rot.T + at, kit.grid(n, around)


def ring(r: float, z: float, thick: float, rot: np.ndarray, at: np.ndarray, squash: float = 1.0) -> kit.Shape:
    a = np.linspace(0, 2 * np.pi, 98)
    return kit.tube(np.stack([r * np.cos(a), r * squash * np.sin(a), np.full(98, z)], axis=-1) @ rot.T + at, thick, 12, caps=False)


def drums(put: Put) -> None:
    for at, lean, prof, head, laces in (
        (V([0.44, 0.0, -0.10]), kit.turn(0.60, 0.16, 0), [(0.02, -0.62), (0.36, -0.60), (0.42, -0.50), (0.43, -0.10), (0.38, 0.30), (0.35, 0.42), (0.345, 0.44)], 0.345, 13),
        (V([-0.47, 0.05, -0.20]), kit.turn(0.64, -0.14, 0), [(0.02, -0.52), (0.24, -0.50), (0.42, -0.32), (0.53, -0.02), (0.52, 0.26), (0.48, 0.40), (0.475, 0.42)], 0.475, 15),
    ):
        top = prof[-1][1]
        put(lathe(prof, lean, at), A, 26000, 0.030)
        put(lathe([(0.001, top + 0.020), (head * 0.5, top + 0.020), (head * 0.93, top + 0.012), (head * 1.02, top - 0.02), (head * 1.03, top - 0.07)], lean, at), PALE, 9000, 0.016)
        off = V([0.0 if head < 0.4 else 0.09, -0.02, 0]) @ lean.T
        put(lathe([(0.001, top + 0.034), (head * 0.36, top + 0.032), (head * 0.44, top + 0.018)], lean, at + off, n=20), DARK, 2500, 0.010)
        put(ring(head * 1.04, top - 0.045, 0.034, lean, at), B, 6000, 0.018)
        zig = []
        for k in range(laces * 2 + 1):
            a = k * math.pi / laces
            z = top - 0.09 if k % 2 == 0 else prof[1][1] + 0.10
            r = float(np.interp(z, [q[1] for q in prof], [q[0] for q in prof])) + 0.022
            zig.append((r * math.cos(a), r * math.sin(a), z))
        for u, v in itertools.pairwise(zig):
            mid = [(u[i] + v[i]) / 2 * (1.03 if i < 2 else 1) for i in range(3)]
            put(kit.tube(kit.smooth_line(V([u, mid, v]), 14) @ lean.T + at, 0.017, 8), B, 420, 0.010)


def tanpura(put: Put) -> None:
    lean = kit.turn(0.10, 0.36, 0)
    at = V([-0.30, 0, -0.62])
    put(lathe([(0.02, -0.40), (0.26, -0.36), (0.41, -0.16), (0.42, 0.04), (0.33, 0.22), (0.16, 0.36), (0.085, 0.46), (0.08, 0.50)], lean, at), A, 30000, 0.028)
    put(kit.tube(kit.smooth_line(V([(0, -0.01, 0.34), (0, -0.02, 0.9), (0, -0.02, 1.48), (0, 0.03, 1.66)]), 40) @ lean.T + at, np.linspace(0.085, 0.066, 40), 18), A, 9000, 0.022)
    put(ring(0.093, 0.47, 0.022, lean, at), B, 1200, 0.014)
    for k, z in enumerate((1.33, 1.46, 1.33, 1.46)):
        side = 1 if k < 2 else -1
        peg = V([(side * 0.05, 0, z), (side * 0.15, 0, z)]) @ lean.T + at
        put(kit.tube(peg, 0.017, 10), B, 200, 0.012)
        put(kit.ball(peg[1], 0.040, None, 14, 18), B, 500, 0.014)
    for k in range(4):
        x = (k - 1.5) * 0.026
        put(kit.tube(V([(x * 1.5, -0.42, -0.10), (x * 1.3, -0.40, 0.05), (x, -0.105, 0.55), (x, -0.095, 1.50)]) @ lean.T + at, 0.0055, 6), PALE, felt=False)
    put(kit.ball(V([0, -0.405, -0.06]) @ lean.T + at, V([0.10, 0.03, 0.022]), lean, 12, 20), B, 700, 0.012)
    flower = lathe([(0.001, 0.02), (0.075, 0.016), (0.09, -0.01)], lean @ kit.turn(math.pi / 2, 0, 0), V([0, -0.405, 0.13]) @ lean.T + at, n=12)
    put(flower, B, 500, 0.012)


def record(put: Put) -> None:
    lean = kit.turn(0, 0, 0.30) @ kit.turn(1.32, 0, 0) @ kit.turn(0, 0, 0.3)
    r, prof = 0.98, []
    prof.append((0.001, 0.030))
    for k in range(60):
        u = 0.34 + 0.62 * k / 59
        prof.append((u, 0.030 + 0.0045 * (k % 2) * (0 if k % 15 == 0 else 1)))
    prof += [(r, 0.012), (r, -0.012), (r - 0.02, -0.03)]
    a = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    rows = [np.stack([q * np.cos(a), q * np.sin(a), np.full(200, h)], axis=-1) for q, h in prof]
    put((np.concatenate(rows) @ lean.T, kit.grid(len(rows), 200)), DARK, felt=False)
    put(lathe([(0.03, 0.046), (0.18, 0.050), (0.30, 0.046), (0.32, 0.030)], lean, V([0, 0, 0]), n=20), A, 7000, 0.020)
    put(ring(0.235, 0.052, 0.012, lean, V([0, 0, 0])), B, 1200, 0.012)
    put(lathe([(0.001, 0.056), (0.030, 0.055), (0.038, 0.040)], lean, V([0, 0, 0]), n=10), DARK)


def cassette(put: Put) -> None:
    lean = kit.turn(0.10, -0.10, 0.22)
    q = np.linspace(0, 2 * np.pi, 160, endpoint=False)

    def slab(w: float, h: float, y0: float, y1: float, soft: float, at: tuple[float, float] = (0, 0)) -> kit.Shape:
        e = 0.18
        x, z = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** e, np.sign(np.sin(q)) * np.abs(np.sin(q)) ** e
        rows = [(0.02, y0), (1 - soft, y0), (1 - soft * 0.3, y0 + (y1 - y0) * 0.12), (1, y0 + (y1 - y0) * 0.35), (1, y1), (0.02, y1)]
        p = np.concatenate([np.stack([w * s * x + at[0], np.full(160, y), h * s * z + at[1]], axis=-1) for s, y in rows])
        return p @ lean.T, kit.grid(len(rows), 160)

    put(slab(0.92, 0.60, -0.10, 0.10, 0.05), A, 30000, 0.028)
    put(slab(0.76, 0.36, -0.125, -0.09, 0.04, (0, 0.08)), PALE, 9000, 0.016)
    put(slab(0.42, 0.115, -0.140, -0.11, 0.06, (0, 0.02)), DARK, 1500, 0.010)
    for x in (-0.26, 0.26):
        turn = lean @ kit.turn(math.pi / 2, 0, 0)
        put(ring(0.075, 0, 0.026, turn, V([x, -0.150, 0.02]) @ lean.T), B, 900, 0.012)
    for z in (0.30, 0.235):
        put(kit.tube(kit.smooth_line(V([(-0.62, -0.128, z), (-0.2, -0.132, z + 0.012), (0.25, -0.132, z - 0.010), (0.60 if z > 0.25 else 0.2, -0.128, z)]), 30) @ lean.T, 0.011, 8), B, 500, 0.010)
    put(slab(0.56, 0.10, -0.130, -0.08, 0.05, (0, -0.47)), A, 3000, 0.020)
    for x in (-0.34, 0.34):
        put(kit.ball(V([x, -0.125, -0.47]) @ lean.T, V([0.04, 0.02, 0.04]), lean, 10, 16), DARK)
    # the tape has come out a little, and it hums
    loop = [(-0.10, -0.09, -0.56), (-0.16, -0.12, -0.80), (0.05, -0.16, -0.96), (0.26, -0.12, -0.84), (0.16, -0.10, -0.72), (0.34, -0.10, -0.90), (0.62, -0.12, -0.98)]
    put(kit.tube(kit.smooth_line(V(loop), 90) @ lean.T, 0.020, 10, 0.5), B, 3500, 0.014)


def bells(put: Put) -> None:
    cord = kit.smooth_line(V([(0, 0, 1.0), (0.02, 0, 0.62), (-0.03, 0, 0.30), (0.02, 0, 0.12)]), 40)
    put(kit.tube(cord, 0.040, 12), B, 5000, 0.024)
    for at, r, lean in ((V([-0.36, 0.0, -0.28]), 0.36, 0.30), (V([0.40, -0.08, -0.36]), 0.40, -0.30), (V([0.02, -0.26, -0.66]), 0.30, 0.05)):
        rot = kit.turn(0.12, lean, 0.3)
        top = V([0, 0, r * 1.28]) @ rot.T + at
        put(kit.tube(kit.smooth_line(V([cord[-1], (cord[-1] + top) / 2 + V([0, -0.03, 0.03]), top]), 16), 0.026, 10), B, 900, 0.018)
        put(kit.ball(at, r, rot, 40, 60), A, 16000, 0.024)
        put(ring(r * 1.03, 0.0, 0.036, rot, at), B, 3400, 0.016)
        put(ring(r * 0.24, r * 1.08, 0.034, rot, at), A, 900, 0.016)
        slit = [(r * 1.004 * math.sin(a), -0.02, -r * 1.004 * math.cos(a)) for a in np.linspace(-0.95, 0.95, 20)]
        put(kit.tube(V(slit) @ rot.T + at, 0.034, 10, 0.5), DARK, 300, 0.008)
        for a in (-0.95, 0.95):
            put(kit.ball(V([r * math.sin(a), -0.02, -r * math.cos(a)]) @ rot.T + at, r * 0.13, None, 14, 18), DARK, 200, 0.008)


def strip(put: Put) -> None:
    """A strip of film that has curled up. Its pictures are empty: they are waiting for words."""
    n, wide = 260, 0.34
    path = kit.smooth_line(V([(-0.42, 0, 0.96), (-0.50, -0.10, 0.62), (-0.20, -0.22, 0.30), (0.26, -0.16, 0.16), (0.42, 0.02, -0.10), (0.10, 0.16, -0.32), (-0.28, 0.02, -0.40), (-0.30, -0.18, -0.66), (0.10, -0.26, -0.86), (0.46, -0.20, -0.92)]), n)
    lean = kit.turn(0, 0.34, 0)
    along = np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.tile(V([0.80, 0.30, 0.52]), (n, 1))
    side -= along * (side * along).sum(1, keepdims=True)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    out = np.cross(along, side)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])

    def patch(s0: float, s1: float, w0: float, w1: float, lift: float, thick: float) -> kit.Shape:
        s = np.linspace(s0, s1, max(6, int((s1 - s0) * 60)))
        c, sd, ou = (np.stack([np.interp(s, far, q[:, k]) for k in range(3)], axis=1) for q in (path, side, out))
        loop = [(w0, lift - thick), (w1, lift - thick), (w1, lift), (w0, lift)]
        rows = np.stack([c + sd * w + ou * h for w, h in loop], axis=1)
        rows = np.concatenate([rows[:1].mean(1, keepdims=True).repeat(4, 1), rows, rows[-1:].mean(1, keepdims=True).repeat(4, 1)])
        return rows.reshape(-1, 3) @ lean.T, kit.grid(len(rows), 4)

    long = float(far[-1])
    put(patch(0, long, -wide, wide, 0.022, 0.044), A, 26000, 0.016)
    for face in (1, -1):
        lift = 0.030 if face > 0 else -0.022
        for k in range(int((long + 0.05) / 0.47)):
            put(patch(0.06 + k * 0.47, 0.06 + k * 0.47 + 0.36, -wide * 0.58, wide * 0.58, lift, 0.008), PALE, 1400, 0.010)
        for k in range(int(long / 0.118)):
            for w in (-wide * 0.90, wide * 0.72):
                put(patch(0.03 + k * 0.118, 0.03 + k * 0.118 + 0.055, w, w + wide * 0.18, lift, 0.008), B, 60, 0.006)


def bead(put: Put) -> None:
    put(kit.ball(V([0, 0, 0]), 0.86, None, 60, 90), A, 60000, 0.050)
    put(ring(0.90, 0.0, 0.042, kit.turn(0.10, 0.35, 0), V([0, 0, 0])), B, 5000, 0.024)


def head(put: Put, body: list[tuple[float, float]], black: tuple[float, float, float], straps: int, pegs: bool) -> None:
    """A drum looked at from above: its skin, the braid that holds it, and the straps that run down its sides. `black` is x, y, radius."""
    up = kit.turn(math.pi / 2, 0, 0)
    here = V([0.0, 0, 0])

    def across(line: list[tuple[float, float, float]] | np.ndarray, n: int = 14) -> np.ndarray:
        return kit.smooth_line(V(line), n) @ up.T

    put(lathe(body, up, here, 160), A, 60000, 0.050)
    for k in range(straps):
        a = (k + 0.5) * 2 * math.pi / straps
        line = []
        for r, z in ((0.86, 0.02), (0.95, -0.03), (1.035, -0.22), (1.03, -0.50)):
            line.append((r * math.cos(a), r * math.sin(a), z))
        put(kit.tube(across(line), 0.034, 10, 0.55), PALE, 700, 0.014)
        if pegs and k % 2 == 0:
            b = a + math.pi / straps
            ends = [(1.045 * math.cos(b + s * 0.13), 1.045 * math.sin(b + s * 0.13), -0.20) for s in (-1, 0, 1)]
            put(kit.tube(across(ends, 10), 0.060, 14), B, 900, 0.018)
    # two strands wound round each other
    a = np.linspace(0, 2 * np.pi, 640)
    for side in (0, math.pi):
        turn = 26 * a + side
        r = 0.855 + 0.040 * np.cos(turn)
        braid = np.stack([r * np.cos(a), r * np.sin(a), 0.030 + 0.040 * np.sin(turn)], axis=-1)
        put(kit.tube(braid @ up.T, 0.046, 12, caps=False), B, 9000, 0.018)
    put(lathe([(0.001, 0.000), (0.40, 0.000), (0.62, 0.000), (0.80, -0.010), (0.83, -0.06)], up, here, 160), PALE, 26000, 0.016)
    put(lathe([(0.615, 0.000), (0.625, 0.026), (0.70, 0.030), (0.79, 0.018), (0.81, -0.02)], up, here, 160), PALE, 14000, 0.018)
    put(ring(0.612, 0.012, 0.011, up, here), B, 700, 0.008)
    x, y, r = black
    put(lathe([(0.001, 0.040), (r * 0.80, 0.036), (r * 0.96, 0.022), (r, 0.0)], up, V([x, 0, y]), 120, 24), DARK, 9000, 0.012)


def dayan(put: Put) -> None:
    head(put, [(0.02, -1.30), (0.90, -1.25), (1.02, -0.80), (1.01, -0.40), (0.93, -0.08), (0.84, 0.0)], (0, 0, 0.335), 16, True)


def bayan(put: Put) -> None:
    head(put, [(0.02, -0.95), (0.62, -0.90), (0.94, -0.62), (1.03, -0.30), (0.95, -0.05), (0.84, 0.0)], (0.06, 0.15, 0.285), 18, False)


def close(put: Put) -> None:
    """The tanpura from very near, twice as high as it is wide: its gourd, the bridge the strings run over, and the start of its neck."""
    up = kit.turn(0, 0, 0)
    here = V([0, 0, -1.175])
    body = [(0.02, -1.0), (0.42, -0.95), (0.84, -0.62), (1.0, -0.10), (0.94, 0.34), (0.68, 0.74), (0.40, 1.02), (0.28, 1.28), (0.25, 1.55)]
    put(lathe(body, up, here, 160, 90), A, 120000, 0.040)
    put(kit.tube(V([(0, 0, z) for z in np.linspace(0.2, 2.6, 60)]), 0.25, 40), A, 30000, 0.030)
    # the face: a shield of felt laid on the gourd's front, higher than it is wide
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    edge = np.stack([0.80 * np.sin(a) * (1 - 0.20 * np.maximum(0, np.cos(a)) ** 2), 0.80 * np.cos(a) + 0.10 * np.maximum(0, np.cos(a)) ** 3], axis=-1)
    rows = [np.stack([k * edge[:, 0], np.full(220, y), k * edge[:, 1]], axis=-1) for k, y in ((0.01, -1.05), (0.5, -1.045), (0.85, -1.02), (0.96, -0.985), (1.0, -0.90), (0.98, -0.70))]
    put((np.concatenate(rows) + here, kit.grid(len(rows), 220)[:, ::-1]), B, 60000, 0.026)
    rim = np.concatenate([edge, edge[:1]])
    for side in (0, math.pi):
        turn = np.linspace(0, 30 * 2 * np.pi, 221) + side
        r = 1.035 + 0.032 * np.cos(turn)[:, None]
        put(kit.tube(np.stack([rim[:, 0] * r[:, 0], -0.93 - 0.032 * np.sin(turn), rim[:, 1] * r[:, 0]], axis=-1) + here, 0.040, 12, caps=False), PALE, 5000, 0.014)
    # seven leaves round the foot of the face, as a tanpura has them
    for k in range(7):
        b = math.radians(180 + (k - 3) * 21)
        c = V([0.62 * math.sin(b), -1.035, 0.62 * math.cos(b)]) + here
        put(kit.ball(c, V([0.055, 0.020, 0.115]), kit.turn(0, b, 0), 14, 22), A, 900, 0.014)
    # the bridge, and the strings that come down to it
    put(kit.ball(V([0, -1.10, -0.06]) + here, V([0.30, 0.09, 0.055]), None, 24, 40), PALE, 2600, 0.012)
    for x in (-0.22, 0.22):
        put(kit.ball(V([x, -1.09, -0.13]) + here, V([0.06, 0.07, 0.07]), None, 14, 20), PALE, 500, 0.012)
    for k in range(4):
        x = (k - 1.5) * 0.095
        put(kit.tube(V([(x, -1.205, -1.235), (x * 0.95, -1.09, -0.2), (x * 0.86, -0.40, 0.9), (x * 0.80, -0.32, 2.6)]), 0.012, 8), PALE, felt=False)
    put(ring(0.30, 1.18, 0.045, up, here), B, 2400, 0.018)


def soft_slab(w: float, h: float, y0: float, y1: float, soft: float, at: tuple[float, float] = (0, 0), e: float = 0.18, n: int = 220) -> kit.Shape:
    """A flat piece of felt seen from the front, with round corners. `w` and `h` are half its width and height, `y0` its near side."""
    q = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x, z = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** e, np.sign(np.sin(q)) * np.abs(np.sin(q)) ** e
    deep = y1 - y0
    rows = [(1.0, y0 + 0.0), (0.45, y0 + 0.0), (0.12, y0 + deep * 0.05), (0.0, y0 + deep * 0.30), (0.0, y1)]
    loops = [np.stack([0.0005 * x + at[0], np.full(n, y0), 0.0005 * z + at[1]], axis=-1)]
    loops += [np.stack([(w - soft * k) * x + at[0], np.full(n, y), (h - soft * k) * z + at[1]], axis=-1) for k, y in rows]
    return np.concatenate(loops), kit.grid(len(loops), n)


def stitches(put: Put, w: float, h: float, y: float, at: tuple[float, float], count: int, thick: float, long: float, e: float = 0.18) -> None:
    """Short stitches along the edge of a soft_slab."""
    q = np.linspace(0, 2 * np.pi, 4001)
    x, z = w * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** e, h * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** e
    far = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
    for k in range(count):
        s = np.linspace(0, 1, 9) * long * far[-1] / count + k * far[-1] / count
        lift = 0.6 * thick * np.sin(np.linspace(0, np.pi, 9))
        put(kit.tube(np.stack([np.interp(s, far, x) + at[0], y - lift, np.interp(s, far, z) + at[1]], axis=-1), thick, 8), B, 60, 0.008)


# the near cassette, in halves of its picture's width: where its reels turn, how big they get, and where the yarn runs out (reels.ts knows these)
REELS, REEL_Y, ROLLERS, ROLLER_Y = 0.405, -0.075, 0.60, -0.575


def tape(put: Put) -> None:
    """A cassette from close by. Its reels are pictures of their own, because they turn; the page writes on its label."""

    def under(p: np.ndarray) -> np.ndarray:
        """No fur where the label lies and where the window is."""
        window = np.abs(p[:, 0] / 0.865) ** 3.2 + np.abs((p[:, 2] - REEL_Y) / 0.39) ** 3.2 < 1
        return window | ((np.abs(p[:, 0]) < 0.93) & (np.abs(p[:, 2] - 0.445) < 0.185))

    put(soft_slab(1.10, 0.735, -0.16, 0.12, 0.075), A, 150000, 0.029, bare=under)
    stitches(put, 1.045, 0.680, -0.160, (0, 0), 64, 0.013, 0.52)
    put(soft_slab(0.93, 0.185, -0.195, -0.10, 0.030, (0, 0.445), 0.14), PALE, 36000, 0.014)
    stitches(put, 0.900, 0.158, -0.197, (0, 0.445), 58, 0.0085, 0.50, 0.14)
    # the window: a rim of felt round a hole you look into
    q = np.linspace(0, 2 * np.pi, 241)
    e = 0.62
    rim = np.stack([0.845 * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** e, np.full(241, -0.150), 0.370 * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** e + REEL_Y], axis=-1)
    put(soft_slab(0.845, 0.370, -0.166, -0.10, 0.02, (0, REEL_Y), e), DARK)
    for side in (0, math.pi):
        turn = 34 * q + side
        out = rim - V([0, 0, REEL_Y])
        out[:, 1] = 0
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        line = rim + out * (0.017 * np.cos(turn))[:, None] + V([0, -0.020, 0]) + np.outer(0.017 * np.sin(turn), V([0, 1, 0]))
        put(kit.tube(line, 0.023, 10, caps=False), B, 5000, 0.012)
    # the foot, and the two rollers the yarn runs over
    foot = V([(-0.78, 0, -0.735), (-0.70, 0, -0.485), (0.70, 0, -0.485), (0.78, 0, -0.735)])
    put(kit.tube(kit.smooth_line(foot + V([0, -0.165, 0]), 90), 0.012, 8), B, 1500, 0.009)
    front = kit.turn(math.pi / 2, 0, 0)
    for x in (-ROLLERS, ROLLERS):
        at = V([x, -0.17, ROLLER_Y])
        put(lathe([(0.001, 0.062), (0.030, 0.062), (0.060, 0.056), (0.074, 0.030), (0.076, 0.0)], front, at, 60, 24), PALE, 2600, 0.012)
        put(kit.ball(at + V([0, -0.060, 0]), V([0.022, 0.012, 0.022]), None, 10, 16), DARK)
    for x, z in ((-0.985, 0.61), (0.985, 0.61), (-0.985, -0.61), (0.985, -0.61)):
        for a in (0.6, 0.6 + math.pi / 2):
            d = 0.030 * V([math.cos(a), 0, math.sin(a)])
            end = V([x, -0.150, z])
            put(kit.tube(V([end - d, end - V([0, 0.030, 0]), end + d]), 0.011, 8), PALE, 80, 0.007)


def wound(put: Put) -> None:
    """Yarn wound on a reel, seen from its flat side. It turns in the page, so its light comes from the front and looks the same all round."""
    front = kit.turn(math.pi / 2, 0, 0)
    put(lathe([(0.28, -0.10), (0.30, -0.02), (0.60, 0.005), (0.90, -0.02), (0.93, -0.10)], front, V([0.0, 0, 0]), 120, 30), A)
    # two strands side by side, so that a reel can hold two voices
    turns = 5.5
    a = np.linspace(0, turns * 2 * np.pi, 1300)
    for paint, start in ((A, 0.0), (B, math.pi)):
        r = 0.315 + 0.615 * a / a[-1] + 0.007 * np.sin(a * 2.3 + start) + 0.004 * np.sin(a * 5.1)
        y = -0.045 * np.sin(np.pi * np.clip((r - 0.30) / 0.68, 0, 1)) - 0.012 + 0.010 * np.sin(a * 3.7 + start)
        put(kit.tube(np.stack([r * np.cos(a + start), y, r * np.sin(a + start)], axis=-1), 0.052, 14), paint, 11000, 0.020)
    # where it was wound in a hurry, the yarn lies across: this is what shows that it turns
    for paint, b, wide, r0, r1 in ((A, 0.4, 1.15, 0.56, 0.88), (B, 2.3, 1.35, 0.86, 0.48), (A, 3.6, 0.95, 0.64, 0.90), (B, 5.1, 1.20, 0.88, 0.56)):
        t = np.linspace(0, 1, 40)
        r, c = r0 + (r1 - r0) * t, b + wide * t
        y = 0.030 - 0.150 * np.sin(np.pi * t) ** 0.7
        put(kit.tube(np.stack([r * np.cos(c), y, r * np.sin(c)], axis=-1), 0.047, 14), paint, 700, 0.020)


def hub(put: Put) -> None:
    """What a reel is wound on: a ring with six teeth, as a pencil finds them."""
    front = kit.turn(math.pi / 2, 0, 0)
    here = V([0.0, 0, 0])
    put(lathe([(0.001, -0.10), (0.62, -0.10), (0.66, -0.04)], front, here, 120, 20), DARK)
    put(lathe([(0.60, -0.06), (0.62, 0.10), (0.70, 0.16), (0.86, 0.15), (0.95, 0.08), (0.97, -0.06)], front, here, 160, 40), A, 34000, 0.030)
    for k in range(6):
        c = k * math.pi / 3
        line = V([(r * math.cos(c), y, r * math.sin(c)) for r, y in ((0.70, -0.09), (0.56, -0.11), (0.40, -0.09))])
        put(kit.tube(kit.smooth_line(line, 14), 0.080, 14), A, 1800, 0.022)
    put(kit.tube(V([(0.86 * math.cos(c), -0.165, 0.86 * math.sin(c)) for c in np.linspace(0.2, 1.1, 24)]), 0.022, 8), B, 260, 0.012)
