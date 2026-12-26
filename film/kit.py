"""Shapes, as plain arrays: points and faces. No drawing here, so every style can use them."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

A = np.ndarray
Shape = tuple[A, A]


def turn(x: float = 0, y: float = 0, z: float = 0) -> A:
    """Turns about x, then y, then z, in radians."""
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rz @ ry @ rx


def grid(rows: int, around: int, closed: bool = True) -> A:
    """Faces between rows of points; each row goes around."""
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(around if closed else around - 1), indexing="ij")
    a = i * around + j
    b = i * around + (j + 1) % around
    return np.stack([a, b, b + around, a + around], axis=-1).reshape(-1, 4)


def ball(centre: A, radii: A | float, rot: A | None = None, rows: int = 24, around: int = 36, shape: Callable[[A], A] | None = None) -> Shape:
    el = np.linspace(-np.pi / 2, np.pi / 2, rows)
    az = np.linspace(0, 2 * np.pi, around, endpoint=False)
    e, a = np.meshgrid(el, az, indexing="ij")
    p = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], axis=-1).reshape(-1, 3)
    p = shape(p) if shape else p * radii
    if rot is not None:
        p = p @ rot.T
    return p + centre, grid(rows, around)


def smooth_line(points: A, n: int) -> A:
    """A curve through the points (Catmull-Rom), n points along it."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    s = np.linspace(0, len(p) - 3 - 1e-9, n)
    i = s.astype(int)
    u = (s - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3)


def frames(line: A) -> tuple[A, A, A]:
    """Along a line: its direction and two sides that don't twist."""
    tangent = np.gradient(line, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True) + 1e-12
    up = np.array([0.0, 0, 1]) if abs(tangent[0, 2]) < 0.9 else np.array([0.0, 1, 0])
    side = np.cross(tangent[0], up)
    side /= np.linalg.norm(side)
    sides = [side]
    for k in range(1, len(line)):
        s = sides[-1] - tangent[k] * np.dot(sides[-1], tangent[k])
        sides.append(s / (np.linalg.norm(s) + 1e-12))
    sides_ = np.array(sides)
    return tangent, sides_, np.cross(tangent, sides_)


def tube(line: A, radii: A | float, around: int = 14, flat: float = 1.0, caps: bool = True) -> Shape:
    """A soft rope along a line. `flat` squashes it on its second side."""
    line = np.asarray(line, float)
    r = np.broadcast_to(np.asarray(radii, float), (len(line),)).copy()
    if caps:  # round ends
        t = line[1] - line[0]
        t /= np.linalg.norm(t) + 1e-12
        u = line[-1] - line[-2]
        u /= np.linalg.norm(u) + 1e-12
        bow = np.array([0.02, 0.45, 0.8])
        back = np.sqrt(1 - bow**2)
        line = np.vstack([line[0] - t * (r[0] * back)[:, None], line, (line[-1] + u * (r[-1] * back)[:, None])[::-1]])
        r = np.concatenate([r[0] * bow, r, (r[-1] * bow)[::-1]])
    _, s1, s2 = frames(line)
    a = np.linspace(0, 2 * np.pi, around, endpoint=False)
    ring = np.cos(a)[None, :, None] * s1[:, None] + flat * np.sin(a)[None, :, None] * s2[:, None]
    return (line[:, None] + r[:, None, None] * ring).reshape(-1, 3), grid(len(line), around)


def elbow(shoulder: A, hand: A, upper: float, lower: float, out: A) -> A:
    """Where the elbow goes when the hand is there."""
    d = hand - shoulder
    far = min(np.linalg.norm(d), (upper + lower) * 0.995)
    d = d / (np.linalg.norm(d) + 1e-9)
    a = (upper**2 - lower**2 + far**2) / (2 * far)
    h = np.sqrt(max(0.0, upper**2 - a**2))
    side = out - d * np.dot(out, d)
    return shoulder + d * a + side / (np.linalg.norm(side) + 1e-9) * h


def horn(petals: int = 9, rows: int = 60, around: int = 216, mouth: float = 1.0, long: float = 1.35, deep: float = 0.10) -> Shape:
    """The horn, opening along +z from its throat at 0: a trumpet that ends as a flower. Its rim goes in and out with the petals."""
    s = np.linspace(0, 1, rows)
    a = np.linspace(0, 2 * np.pi, around, endpoint=False)
    ss, aa = np.meshgrid(s, a, indexing="ij")
    flare = 0.055 + 0.20 * ss**1.5 + 0.72 * ss**5.2
    crease = np.abs(np.sin(petals * aa / 2)) ** 0.55  # 0 in the fold between two petals, 1 on the back of one
    grow = np.clip((ss - 0.25) / 0.75, 0, 1) ** 1.6
    r = mouth * flare * (1 - deep * 1.5 * grow * (1 - crease))
    z = long * (ss - 0.10 * ss**7) + mouth * 0.10 * grow**3 * (crease - 0.6)
    return np.stack([r * np.cos(aa), r * np.sin(aa), z], axis=-1).reshape(-1, 3), grid(rows, around)


def normals(shape: Shape) -> A:
    p, f = shape
    n = np.cross(p[f[:, 2]] - p[f[:, 0]], p[f[:, 3]] - p[f[:, 1]])
    out = np.zeros_like(p)
    for k in range(4):
        np.add.at(out, f[:, k], n)
    return out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-12)


def scatter(shape: Shape, count: int, gen: np.random.Generator) -> tuple[A, A]:
    """Points spread evenly over a surface, and which way is out at each."""
    p, f = shape
    q = p[f]
    area = np.linalg.norm(np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]), axis=1)
    pick = gen.choice(len(f), count, p=area / area.sum())
    u, v = gen.random((2, count, 1))
    c = q[pick]
    at = (1 - u) * (1 - v) * c[:, 0] + u * (1 - v) * c[:, 1] + u * v * c[:, 2] + (1 - u) * v * c[:, 3]
    n = np.cross(c[:, 2] - c[:, 0], c[:, 3] - c[:, 1])
    return at, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
