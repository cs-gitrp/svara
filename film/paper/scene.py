"""The girl as a paper theatre: sheets of cut paper, one behind another, lit from the back.

    blender -b --factory-startup -P film/paper/scene.py -- OUT --frames 0:136 --size 1280x720 --samples 96 [--gpu]

She is built of coloured paper, lit softly from the front so her face is always warm and easy to read, and by a lamp behind
the stage that shines through everything thin. The colour of the room is in sheets of tissue, and they open like the horn.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import acting
import kit
from blend import linear, run, towards

V = np.array
TWOS = 12
mats: dict[str, bpy.types.Material] = {}


def paper(name: str, colour: str, through: float, grain: float = 0.10) -> bpy.types.Material:
    """Paper: part of the light is thrown back, part goes through and takes the colour with it. Fibres make it uneven."""
    if name in mats:
        return mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    mix = nodes.new("ShaderNodeMixShader")
    back, front = nodes.new("ShaderNodeBsdfTranslucent"), nodes.new("ShaderNodeBsdfDiffuse")
    where = nodes.new("ShaderNodeNewGeometry")
    fibre = nodes.new("ShaderNodeTexNoise")
    fibre.inputs["Scale"].default_value, fibre.inputs["Detail"].default_value, fibre.inputs["Distortion"].default_value = 9, 9, 0.9
    links.new(where.outputs["Position"], fibre.inputs["Vector"])
    span = nodes.new("ShaderNodeMapRange")
    span.inputs["From Min"].default_value, span.inputs["From Max"].default_value = 0.3, 0.7
    span.inputs["To Min"].default_value, span.inputs["To Max"].default_value = 1 - 1.6 * grain, 1 + 1.6 * grain
    links.new(fibre.outputs[0], span.inputs["Value"])
    tint = nodes.new("ShaderNodeHueSaturation")
    tint.inputs["Color"].default_value = (*linear(colour), 1)
    links.new(span.outputs[0], tint.inputs["Value"])
    links.new(tint.outputs[0], back.inputs["Color"])
    links.new(tint.outputs[0], front.inputs["Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.25, 0.01
    links.new(fibre.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs[0], front.inputs["Normal"])
    mix.inputs["Fac"].default_value = through
    links.new(front.outputs[0], mix.inputs[1])
    links.new(back.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs[0])
    mats[name] = m
    return m


def cut(name: str, outlines: list[np.ndarray], y: float, mat: bpy.types.Material, thick: float = 0.004) -> None:
    """A sheet cut along closed outlines in x and z; an outline inside another is a hole."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.fill_mode, c.extrude = "2D", "BOTH", thick
    for line in outlines:
        sp = c.splines.new("POLY")
        sp.points.add(len(line) - 1)
        flat = np.zeros((len(line), 4), np.float32)
        flat[:, 0], flat[:, 1], flat[:, 3] = line[:, 0], line[:, 1], 1
        sp.points.foreach_set("co", flat.ravel())
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, c)
    ob.location = (0, y, 0)
    ob.rotation_euler = (math.pi / 2, 0, 0)
    c.materials.append(mat)
    bpy.context.collection.objects.link(ob)


def soft(points: list[tuple[float, float]], n: int = 120) -> np.ndarray:
    """A closed outline through a few points, drawn with one movement of the scissors."""
    p = V(points, float)
    p = np.vstack([p[-1], p, p[0], p[1]])
    s = np.linspace(0, len(points) - 1e-9, n, endpoint=False)
    i = s.astype(int)
    u = (s - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[(i + 3) % len(p)]
    return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u**2 + (3 * b - a - 3 * c + d) * u**3)


def spun(line: np.ndarray, angle: float, about: tuple[float, float] | np.ndarray = (0, 0), to: tuple[float, float] | np.ndarray = (0, 0), size: float = 1) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    return ((line - V(about)) * size) @ V([[c, s], [-s, c]]) + V(to)


def disc(x: float, z: float, rx: float, rz: float | None = None, n: int = 40) -> np.ndarray:
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([x + rx * np.cos(a), z + (rz or rx) * np.sin(a)], axis=-1)


def limb(points: list[np.ndarray], radii: list[float], n: int = 24) -> np.ndarray:
    line = kit.smooth_line(V(points), n)
    r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)[:, None]
    d = np.gradient(line, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    side = np.stack([-d[:, 1], d[:, 0]], axis=-1)
    a = np.linspace(-np.pi / 2, np.pi / 2, 9)[1:-1]
    end = line[-1] + r[-1] * (np.cos(a)[:, None] * d[-1] - np.sin(a)[:, None] * side[-1])
    start = line[0] - r[0] * (np.cos(a)[:, None] * d[0] - np.sin(a)[:, None] * side[0])
    return np.vstack([line + r * side, end, (line - r * side)[::-1], start])


def flower(x: float, z: float, r: float, petals: int, deep: float, spin: float, squash: float = 1.0, tilt: float = 0.0) -> np.ndarray:
    a = np.linspace(0, 2 * np.pi, petals * 26, endpoint=False)
    rr = r * (1 - deep + deep * np.abs(np.sin(petals * (a - spin) / 2)) ** 0.6)
    p = np.stack([rr * np.cos(a) * squash, rr * np.sin(a)], axis=-1)
    return spun(p, tilt, to=(x, z))


def girl(p: dict[str, float]) -> None:
    skin, shade = paper("skin", "#c97f50", 0.22), paper("shade", "#a9613a", 0.25)
    hair, sheen = paper("hair", "#35204f", 0.12), paper("sheen", "#4d3170", 0.2)
    dress, print_ = paper("dress", "#ffc24a", 0.45), paper("print", "#ff6f59", 0.5)
    cheek, rib, ink, white = paper("cheek", "#f0735c", 0.4), paper("ribbon", "#ff4d6a", 0.4), paper("ink", "#2a1836", 0.05), paper("white", "#fff6ea", 0.5)
    shake = 0.022 * p["shake"]
    hip = V([-1.16, -1.10])
    neck = hip + V([0.52 * p["lean"] + shake * 0.5, 0.80 + 0.30 * p["rise"] + 0.012 * p["breath"]])
    lean = math.atan2(neck[0] - hip[0], neck[1] - hip[1])

    # the frock: a bell of yellow paper with coral flowers laid on it
    sway = -0.9 * p["swing"]
    flare = 0.10 * max(0.0, p["lift"] * 2.5)
    outline = soft([(-0.12, 0.02), (0.10, 0.03), (0.17, -0.10), (0.22, -0.36), (0.36 + flare, -0.72 + 0.3 * p["lift"]), (0.55 + 1.6 * flare + sway, -1.12),
                    (0.36 + sway, -1.17), (0.18 + sway, -1.12), (-0.02 + sway, -1.17), (-0.24 + sway, -1.12), (-0.48 - 1.2 * flare + sway, -1.13), (-0.33 - flare, -0.72), (-0.22, -0.36), (-0.19, -0.12)], 240)  # fmt: skip
    cut("frock", [spun(outline, -lean, to=neck)], 0.02, dress)
    for row, (z, count, r) in enumerate(((-0.99, 6, 0.058), (-0.78, 5, 0.048), (-0.58, 3, 0.040))):
        half = 0.42 - 0.10 * row
        for k in range(count):
            x = -half + 2 * half * (k + 0.5) / count + sway * max(0.0, -z - 0.3)
            shape = [flower(x, z + 0.02 * math.cos(3 * x), r, 5, 0.42, 0.3 * k), disc(x, z + 0.02 * math.cos(3 * x), r * 0.28, n=16)]
            cut(f"print{row}{k}", [spun(o, -lean, to=neck) for o in shape], 0.008, print_)

    # the head, from the side: a high round forehead, a button of a nose, a full cheek, a small chin that drops when she sings
    open_ = max(p["gape"], p["sing"] * (0.6 + 0.4 * p["loud"]))
    jaw, smile = 0.13 * open_, p["smile"]
    puffed = 0.018 * p["puff"] + 0.008 * max(0.0, -smile)
    face = [(-0.10, 0.44), (0.12, 0.455), (0.29, 0.38), (0.385, 0.24), (0.402, 0.08), (0.392, -0.02), (0.410, -0.050), (0.442, -0.078), (0.432, -0.112), (0.398, -0.132),
            (0.392, -0.165), (0.401 + puffed, -0.195), (0.394 + puffed - 0.05 * open_, -0.222), (0.398 + puffed - 0.12 * jaw, -0.250 - 0.55 * jaw), (0.380 - 0.2 * jaw, -0.290 - 0.9 * jaw),
            (0.352 - 0.2 * jaw, -0.345 - jaw), (0.27 - 0.1 * jaw, -0.400 - jaw), (0.13, -0.420 - 0.8 * jaw), (-0.02, -0.37 - 0.25 * jaw), (-0.14, -0.26), (-0.28, -0.10), (-0.36, 0.14), (-0.28, 0.34)]  # fmt: skip
    nod = 0.60 * p["nod"] - 0.22 * p["tilt"] - 0.5 * lean + shake
    pivot = V([-0.04, -0.36])
    centre = neck + V([0.0, 0.060 - 0.03 * p["shrug"]])

    def on(line: np.ndarray) -> np.ndarray:
        return spun(line, nod, pivot, centre, 1.10)

    cut("neck", [limb([neck + V([-0.02, -0.08]), centre + V([0.03, 0.10])], [0.078, 0.070])], 0.0, shade)
    cut("head", [on(soft(face, 260))], -0.02, skin)
    # the mouth sits at the edge of the profile: a small line while she hums, a warm hole when she sings
    if open_ < 0.07:
        u = np.linspace(0, 1, 6)
        stitch = np.stack([0.392 + puffed - 0.105 * u * (0.7 + 0.3 * p["wide"]), -0.222 + (0.062 * smile * u**1.6) + 0.006 * np.sin(9 * u) * max(0.0, -smile)], axis=-1)
        cut("mouth", [on(limb([stitch[0], stitch[2], stitch[5]], [0.0085, 0.0085, 0.004], 14))], -0.027, ink)
    else:
        deep_ = 0.055 + 0.07 * p["wide"]
        hole = soft([(0.402 + puffed, -0.205), (0.402 - 0.55 * deep_, -0.200 + 0.012 * smile), (0.398 - deep_ * 1.5, -0.205 + 0.030 * smile), (0.390 - deep_ * 1.2, -0.232 - 0.7 * jaw),
                     (0.392 - 0.6 * deep_, -0.236 - 1.02 * jaw), (0.400 - 0.12 * jaw, -0.235 - 0.92 * jaw)], 60)  # fmt: skip
        cut("mouth", [on(hole)], -0.027, paper("throat", "#6e1d33", 0.2))
        if open_ > 0.25:
            cut("tongue", [on(disc(0.392 - 0.62 * deep_, -0.236 - 0.80 * jaw, 0.42 * deep_ + 0.012, 0.018 + 0.16 * jaw))], -0.031, paper("tongue", "#ff7f86", 0.3))
            cut("tooth", [on(soft([(0.392, -0.200), (0.362, -0.198), (0.364, -0.226), (0.390, -0.228)], 20))], -0.032, white)
    cut("cheek", [on(disc(0.205, -0.140, 0.082 * (1 + 0.2 * p["puff"]), 0.068))], -0.024, cheek)
    ear = [disc(-0.075, -0.045, 0.070, 0.095)]
    cut("ear", [on(e) for e in ear], -0.030, skin)
    cut("inner", [on(disc(-0.068, -0.045, 0.036, 0.055))], -0.034, shade)

    # her eye, near the front of the face: a dark almond with a light in it, or a lid with lashes
    ex, ez, opened = 0.262, 0.010, min(1.12, p["eyes"])
    if opened > 0.12:
        cut("eye", [on(disc(ex, ez, 0.046, 0.082 * opened))], -0.028, ink)
        cut("glint", [on(disc(ex + 0.016, ez + 0.032 * opened, 0.015, 0.019 * opened, 20))], -0.032, white)
        cut("glint2", [on(disc(ex - 0.014, ez - 0.036 * opened, 0.007, n=14))], -0.032, white)
        u = np.linspace(-1, 1, 5)
        lid = [V([ex + 0.066 * v, ez + 0.092 * opened * math.sqrt(max(0.0, 1 - 0.9 * v * v))]) for v in u]
        cut("lash", [on(limb(lid, [0.004, 0.009, 0.011, 0.007], 18))], -0.029, ink)
    else:
        happy = smile > 0.5 and p["squeeze"] < 0.4
        bow = (0.044 if happy else -0.040) * (1 - 0.6 * p["squeeze"])
        u = np.linspace(-1, 1, 5)
        lid = [V([ex + 0.078 * v, ez - 0.010 + bow * (1 - v * v) - 0.030 * p["squeeze"] * v]) for v in u]
        cut("lid", [on(limb(lid, [0.004, 0.0105, 0.0105, 0.005], 18))], -0.028, ink)
        if not happy:
            for v in (0.35, 0.75):
                root = V([ex + 0.078 * v, ez - 0.010 + bow * (1 - v * v) - 0.030 * p["squeeze"] * v])
                cut(f"hair{v}", [on(limb([root, root + V([0.022, -0.020])], [0.0055, 0.002], 6))], -0.028, ink)
    brow = ez + 0.150 + 0.035 * p["brow"] - 0.035 * p["squeeze"]
    cut("brow", [on(limb([V([ex - 0.080, brow - 0.028 * p["worry"]]), V([ex, brow + 0.018]), V([ex + 0.080, brow + 0.030 * p["worry"]])], [0.005, 0.0135, 0.006], 18))], -0.028, hair)

    # the hair: a bob with a fringe that stops above the brows, tucked behind the ear; it swings after the head
    after, lift, blow = -1.0 * p["swing"] - 0.35 * p["spin"], 0.6 * p["lift"], 0.06 * p["puff"]
    behind_ = [(-0.02, 0.53), (0.10, 0.45), (0.06, 0.10), (0.02, -0.15), (0.03 + after * 0.6, -0.36 + lift * 0.6), (0.00 + after, -0.47 + lift), (-0.16 + after, -0.49 + lift * 1.1), (-0.34 + after, -0.46 + lift * 1.2),
               (-0.50 + after * 0.8, -0.38 + lift), (-0.495, -0.14), (-0.50, 0.12), (-0.41, 0.36), (-0.22, 0.50)]  # fmt: skip
    cut("bob", [on(soft(behind_, 200))], 0.004, hair)
    top = [(-0.02, 0.555), (0.20, 0.53), (0.36, 0.425), (0.435, 0.285), (0.418, 0.205 + blow), (0.365, 0.235 + blow), (0.330, 0.190 + blow), (0.275, 0.232 + blow), (0.235, 0.180 + blow), (0.180, 0.225), (0.135, 0.150),
           (0.075, 0.150), (0.045, 0.030), (-0.02, 0.055), (-0.115, 0.075), (-0.165, -0.10), (-0.175 + after * 0.5, -0.30 + lift * 0.4), (-0.21 + after, -0.44 + lift), (-0.36 + after, -0.43 + lift * 1.2), (-0.50 + after * 0.8, -0.36 + lift),
           (-0.505, -0.14), (-0.515, 0.12), (-0.42, 0.37), (-0.22, 0.515)]  # fmt: skip
    cut("hair", [on(soft(top, 300))], -0.045, hair)
    for k in range(5):
        x0 = -0.44 + 0.062 * k
        strand = [V([x0 * 0.70, 0.40 - 0.015 * k]), V([x0 * 1.03, 0.12]), V([x0 * 1.03 + after * 0.45, -0.15]), V([x0 * 0.99 + after * 0.8, -0.33 + lift * 0.8])]
        cut(f"strand{k}", [on(limb(strand, [0.002, 0.0075, 0.007, 0.002], 18))], -0.050, sheen)
    cut("flower", [on(flower(0.02, 0.33, 0.092, 5, 0.40, 0.2)), on(disc(0.02, 0.33, 0.024, n=18))], -0.060, rib)

    # arms in one soft piece each, and a hand that opens around the note
    for side, y, (hx, hy, spread) in ((1, -0.085, (p["hand_x"], p["hand_y"], p["hand"])), (-1, 0.05, (p["other_x"], p["other_y"], 0.8))):
        root = neck + V([0.02 if side == 1 else 0.05, -0.17 + 0.05 * p["shrug"]])
        reach = V([0.44 + 0.40 * hx, 0.56 * hy + shake]) if side == 1 else V([0.10 - 0.62 * hx * (1 if hy < 0 else -0.55), 0.62 * hy])
        far = float(np.linalg.norm(reach))
        reach = reach * min(1.0, 0.66 / far)
        hand = root + reach
        w = reach / (np.linalg.norm(reach) + 1e-9)
        slack = math.sqrt(max(0.0, 0.35**2 - (np.linalg.norm(reach) / 2) ** 2))
        bend = root + reach / 2 + V([w[1], -w[0]]) * slack * 0.9
        paint = skin if side == 1 else shade
        cut(f"arm{side}", [limb([root, (root + bend) / 2 + V([0, -0.01]), bend, (bend + hand) / 2, hand], [0.066, 0.058, 0.052, 0.044, 0.034], 40)], y, paint)
        way = math.atan2(hand[1] - bend[1], hand[0] - bend[0]) + 0.35 * spread * side
        d, q_ = V([math.cos(way), math.sin(way)]), V([-math.sin(way), math.cos(way)])
        palm = hand + d * 0.052
        cut(f"palm{side}", [spun(disc(0, 0, 0.060, 0.048), way, to=palm)], y - 0.004, paint)
        for q in range(4):
            fan = way + (q - 1.5) * (0.10 + 0.20 * spread)
            first = palm + q_ * (q - 1.5) * 0.023 + d * 0.028
            size = (0.85, 1.0, 1.05, 0.95)[q] * 0.80
            mid = first + V([math.cos(fan), math.sin(fan)]) * 0.050 * size
            curl = -(1 - spread) * 1.5
            cut(f"finger{side}{q}", [limb([first, mid, mid + V([math.cos(fan + curl), math.sin(fan + curl)]) * 0.045 * size], [0.0175, 0.0165, 0.0125], 12)], y - 0.006 - 0.0015 * q, paint)
        th = way + 0.95
        cut(f"thumb{side}", [limb([palm - d * 0.02, palm + V([math.cos(th), math.sin(th)]) * 0.075], [0.019, 0.013], 10)], y - 0.012, paint)
        sleeve = soft([(-0.11, 0.06), (0.04, 0.10), (0.13, 0.02), (0.12, -0.11), (0.0, -0.15), (-0.12, -0.08)], 80)
        cut(f"sleeve{side}", [spun(sleeve, 0.45 * math.atan2(bend[1] - root[1], bend[0] - root[0]) + 0.55, to=root)], y - 0.020 if side == 1 else y + 0.004, dress)


def gramophone(p: dict[str, float]) -> None:
    deep, box, line = paper("horn", "#c8326e", 0.35), paper("box", "#4b3aa8", 0.2), paper("line", "#ffb627", 0.6)
    gold = paper("gold", "#ffd166", 0.8)
    base = V([1.15, -1.45])
    bow = 0.10 * (p["horn"] - 0.6) + 0.015 * p["shake"]
    body = soft([(-0.56, 0.0), (0.0, -0.01), (0.56, 0.0), (0.60, 0.05), (0.52, 0.10), (0.50, 0.40), (0.56, 0.46), (0.0, 0.475), (-0.56, 0.46), (-0.50, 0.40), (-0.52, 0.10), (-0.60, 0.05)], 160)
    lattice = [flower(x, 0.25, 0.085, 6, 0.4, 0.0) for x in (-0.34, -0.115, 0.115, 0.34)]
    cut("box", [body + base, *(x + base for x in lattice)], 0.10, box)
    cut("tissue", [spun(disc(0, 0.25, 0.47, 0.13), 0, to=base)], 0.14, line)
    cut("plate", [disc(base[0], base[1] + 0.515, 0.47, 0.030)], 0.08, box)
    throat = base + V([0.36, 1.06])
    cut("pipe", [limb([base + V([0.40, 0.48]), base + V([0.52, 0.74]), base + V([0.50, 0.98]), throat], [0.030, 0.034, 0.042, 0.052])], 0.09, deep)
    # the horn from the side: a trumpet, and the flower it ends in, seen aslant
    way = 2.62 + bow
    m = throat + V([math.cos(way), math.sin(way)]) * 0.78
    n = V([-math.sin(way), math.cos(way)])
    s = np.linspace(0, 1, 40)[:, None]
    r = 0.052 + 0.10 * s**1.5 + 0.50 * s**5
    axis = throat + (m - throat) * s
    cut("trumpet", [np.vstack([axis + n * r, (axis - n * r)[::-1]])], 0.06, deep)
    pulse = 1 + 0.05 * p["loud"] * (1 if p["t"] > acting.BLOOM else 0.4)
    for k, (size, mat) in enumerate(((0.70, deep), (0.56, paper("coral", "#ff6a55", 0.5)), (0.36, paper("rose", "#ff9d7d", 0.55)), (0.17, paper("throat", "#6e1d33", 0.2)))):
        cut(f"mouth{k}", [flower(*(m + V([math.cos(way), math.sin(way)]) * (0.03 - 0.035 * k)), size * pulse, 9, 0.16, 0.2, 0.46, way)], 0.045 - 0.014 * k, mat)
    cut(
        "rim",
        [flower(*(m + V([math.cos(way), math.sin(way)]) * 0.03), 0.725 * pulse, 9, 0.16, 0.2, 0.46, way), flower(*(m + V([math.cos(way), math.sin(way)]) * 0.03), 0.690 * pulse, 9, 0.16, 0.2, 0.46, way)],
        0.036,
        gold,
    )


def behind(p: dict[str, float]) -> None:
    """The tissue that opens from the horn: circle behind circle, each a flower, each its own colour."""
    t, wake = p["t"], p["wake"]
    centre = V([0.52, 0.10])
    colours = ["#ffd166", "#ff8a5c", "#ff5d8f", "#c04df0", "#4f7cff", "#19b8a6", "#8bd450"]
    for k, colour in enumerate(colours):
        go = acting.ease((wake * 1.5 - 0.10 * k - 0.10) / 0.75) if wake > 0.02 else 0
        r = (0.42 + 0.50 * k) * go * (1 + 0.02 * p["shake"] + 0.035 * math.sin(math.pi * (t / (3 * acting.BEAT)) - 0.5 * k) * min(1.0, wake))
        if r < 0.05:
            continue
        outer = flower(*centre, r, 9 + 3 * k, 0.12, 0.10 * k + 0.25 * go * (1 if k % 2 else -1) + 0.05 * t)
        inner = flower(*centre, max(0.02, r - 0.47), 9 + 3 * k, 0.12, 0.10 * k)
        cut(f"tissue{k}", [outer, inner] if k else [outer], 0.50 + 0.10 * k, paper(f"tissue{k}", colour, 0.93, 0.16), 0.0015)
    # the paper everything stands against
    side = V([(-5, -3), (5, -3), (5, 3.4), (-5, 3.4)], float)
    cut("back", [side], 1.62, paper("back", "#e9e4f5", 0.95, 0.14), 0.002)
    hill = soft([(-5, -3), (5, -3), (5, -1.42), (2.4, -1.44), (0.4, -1.46), (-2.0, -1.42), (-5, -1.44)], 60)
    cut("ground", [hill], 0.16, paper("ground", "#6a5cc0", 0.18))


def frame() -> None:
    """The mouth of the little theatre: leaves in the dark, out of focus."""
    dark = paper("dark", "#2b1f63", 0.05)
    gen = np.random.default_rng(3)
    for k in range(26):
        left = k % 2 == 0
        x, z = (-2.62 if left else 2.66) + gen.normal(0, 0.10), gen.uniform(-1.7, 1.75)
        a, size = (gen.uniform(-0.9, 0.9) if left else math.pi + gen.uniform(-0.9, 0.9)), gen.uniform(0.40, 0.85)
        leaf = soft([(0, 0), (0.30, 0.15), (0.68, 0.13), (1, 0), (0.68, -0.13), (0.30, -0.15)], 40)
        cut(f"leaf{k}", [spun(leaf, a, to=(x, z), size=size)], -0.95 - 0.03 * k, dark)


def dust(p: dict[str, float]) -> None:
    """Small holes of light: punched circles that hang on threads."""
    gen = np.random.default_rng(4)
    n, t = 70, p["t"]
    home = np.stack([gen.uniform(-2.4, 2.4, n), gen.uniform(-1.2, 1.5, n)], axis=-1)
    mouth = V([0.45, 0.10])
    here = home + 0.03 * np.stack([np.sin(0.6 * t + np.arange(n)), np.cos(0.5 * t + 2 * np.arange(n))], axis=-1) + gen.standard_normal((n, 2)) * 0.05 * p["shake"]
    k = acting.ease((t - acting.FOUND + 1.0) / 1.6)
    way = home - mouth
    d = np.linalg.norm(way, axis=1, keepdims=True) + 1e-9
    here = here + (mouth + way / d * (np.round(d / 0.36) * 0.36 + 0.04) - here) * k * 0.92
    if t > acting.BLOOM:
        u = t - acting.BLOOM
        here = here + way / d * (1 - math.exp(-2.4 * u)) * (0.8 + gen.random((n, 1))) + V([0, 0.12 * u])
    names = [("gold", "#ffd166"), ("rose", "#ff9a7a"), ("coral", "#ff5a4e"), ("mint", "#7ef0d0")]
    for i in range(n):
        name, colour = names[i % 4]
        cut(f"dot{i}", [disc(*here[i], 0.012 + 0.020 * gen.random() * (1 + 0.8 * min(1.0, p["wake"])), n=16)], -0.3 + 0.7 * gen.random(), paper(name, colour, 0.8))


def light(p: dict[str, float]) -> None:
    def lamp(name: str, power: float, colour: tuple[float, float, float], where: tuple[float, float, float], to: tuple[float, float, float], size: float) -> None:
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.color, d.shape, d.size = power, colour, "DISK", size
        ob = bpy.data.objects.new(name, d)
        ob.location, ob.rotation_euler = where, towards(V(to) - V(where))
        bpy.context.collection.objects.link(ob)

    sun = p["sun"]
    cold, warm = V(linear("#8fa8d8")), V(linear("#ffd9a0"))
    colour = tuple(cold + (warm - cold) * min(1.0, sun * 1.3))
    flick = 1 + 0.02 * math.sin(83.0 * p["t"]) + 0.05 * p["shake"]
    lamp("lamp", (420 + 1500 * sun) * flick, colour, (0.7, 4.6, 0.25), (0.5, 0, 0.1), 0.9 + 1.6 * sun)
    lamp("wide", 260 + 900 * sun, colour, (-1.2, 6.5, 1.6), (-0.4, 0, 0), 4.0)
    lamp("front", 520 + 260 * sun, tuple(V(linear("#dfe0f5")) * (1 - sun) + V(linear("#ffe0c4")) * sun), (-2.6, -4.6, 3.0), (-0.3, 0, 0), 1.3)
    lamp("bounce", 110 + 60 * sun, linear("#ffd8c8"), (2.6, -4.2, -0.6), (0.2, 0, 0), 2.5)
    w = bpy.data.worlds.new("air")
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.0


def camera(p: dict[str, float]) -> None:
    c = bpy.data.cameras.new("eye")
    c.lens = 45
    ob = bpy.data.objects.new("eye", c)
    near = acting.ease((p["t"] - 3.2) / 4.0)
    back = acting.ease((p["t"] - acting.BLOOM) / 0.9)
    where = V([-0.05 + 0.05 * math.sin(0.25 * p["t"]), -5.5 + 0.35 * near - 0.45 * back, 0.05])
    ob.location, ob.rotation_euler = where, towards(V([-0.03, 0, 0.02]) - where)
    c.dof.use_dof = True
    c.dof.focus_distance, c.dof.aperture_fstop = float(-where[1] - 0.03), 0.8
    bpy.context.collection.objects.link(ob)
    bpy.context.scene.camera = ob


def build(t: float, _: bool) -> None:
    mats.clear()
    p = acting.pose(t)
    behind(p)
    girl(p)
    gramophone(p)
    frame()
    dust(p)
    light(p)
    camera(p)


run(build, TWOS, bounces=8)
