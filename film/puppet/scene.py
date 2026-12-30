"""The opening film: wool felt, yarn hair, glass eyes. She moves fifteen times a second, as puppets do; light and camera thirty.

    blender -b --factory-startup -P film/puppet/scene.py -- OUT --frames 0:867 --size 1280x720 --samples 96 [--gpu] [--no-fuzz]

Every picture is made from nothing for its moment (story.pose), so any frame can be made alone, on any machine. The wool is
resettled each time, as fingers do between two pictures: that little restlessness is what stop-motion looks like. The last
picture looks into the horn from exactly where the page's own horn begins (frontend/web/src/room/gramophone.ts, JOIN).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from mathutils import Matrix

import kit
import story
import things
from blend import linear, run, towards
from kit import turn

V = np.array
FPS, TWOS = 30, 15  # pictures a second, and how many of them she moves in
# The film is staged twice: lying, and standing for phones, where the room is tall and the gramophone stands closer to her.
WIDE, HIGH = (int(v) for v in sys.argv[sys.argv.index("--size") + 1].split("x")) if "--size" in sys.argv else (1280, 720)
TALL = HIGH > WIDE
CLOSER = -0.36 if TALL else 0.0
EDGE = 0.90 if TALL else 0.40  # how far behind its middle the front of the colour is: standing up she is nearer to the horn, and must not be reached too soon


# awake colour, and what it sleeps in: the room is the grey of a rainy day; she never loses her own warmth, only some of its light
WOOL = {
    "skin": ("#c47546", "#a8745a"), "blush": ("#ea6a58", "#b26f66"), "hair": ("#23152f", "#241d30"), "hair2": ("#43265a", "#332a44"),
    "frock": ("#ffb91f", "#a9afb4"), "trim": ("#ff2f94", "#b98f93"), "lip": ("#a8383e", "#8e4a4c"),
    "mouth": ("#4a0f22", "#3c1a2a"), "tongue": ("#ff6f7d", "#c9707a"), "tooth": ("#fff4e2", "#e9e4dc"), "brow": ("#23152f", "#241d30"),
    "wall": ("#58cabd", "#7e909c"), "box": ("#ff2f94", "#7b8796"), "box2": ("#ffb91f", "#a7b1ba"), "pale": ("#fff1dc", "#bcc7ce"),
    "clip": ("#12a897", "#5fa39c"), "dark": ("#20131f", "#22222c"), "boot": ("#12a897", "#6f8288"), "leaf": ("#0f8f74", "#6d8a86"),
    # what is heard has its colour from the start: her note is gold, the gramophone's is pink
    "hers": ("#ffb91f", "#ffb91f"), "its": ("#ff2f94", "#ff2f94"),
}  # fmt: skip


class Set:
    def __init__(self, gen: np.random.Generator, fuzz: bool) -> None:
        self.gen, self.fuzz = gen, fuzz
        self.mats: dict[str, bpy.types.Material] = {}
        self.wake = 0.0
        self.given, self.gift = 0.0, V([0.0, 0.0, 0.0])  # how far colour has come from the flower she holds, and where that is
        self.coat: dict[str, list[tuple[np.ndarray, np.ndarray, float]]] = {}

    def wool(self, name: str) -> bpy.types.Material:
        """Felt: a soft matt colour that varies a little, bumps from pressed fibres, light caught at the edges."""
        if name in self.mats:
            return self.mats[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        tree = m.node_tree
        nodes, links = tree.nodes, tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        b = nodes.new("ShaderNodeBsdfPrincipled")
        links.new(b.outputs[0], out.inputs[0])
        awake, asleep = (linear(c) for c in WOOL[name])
        where = nodes.new("ShaderNodeNewGeometry")
        # colour comes in from the horn outwards
        far = nodes.new("ShaderNodeVectorMath")
        far.operation = "DISTANCE"
        far.inputs[1].default_value = (1.05 + CLOSER, -0.1, 0.55)
        links.new(where.outputs["Position"], far.inputs[0])
        edge = nodes.new("ShaderNodeTexNoise")
        edge.inputs["Scale"].default_value = 2.2
        links.new(where.outputs["Position"], edge.inputs["Vector"])
        add = nodes.new("ShaderNodeMath")
        add.operation = "MULTIPLY_ADD"
        add.inputs[1].default_value = 0.9
        links.new(edge.outputs[0], add.inputs[0])
        links.new(far.outputs["Value"], add.inputs[2])
        reach = nodes.new("ShaderNodeMapRange")
        reach.interpolation_type = "SMOOTHSTEP"
        front = self.wake * 8.0 - EDGE
        reach.inputs["From Min"].default_value = front + 0.75
        reach.inputs["From Max"].default_value = front - 0.15
        links.new(add.outputs[0], reach.inputs["Value"])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        links.new(reach.outputs[0], mix.inputs["Factor"])
        if self.given > 0:  # and from her hands
            near = nodes.new("ShaderNodeVectorMath")
            near.operation = "DISTANCE"
            near.inputs[1].default_value = tuple(self.gift)
            links.new(where.outputs["Position"], near.inputs[0])
            rough = nodes.new("ShaderNodeMath")
            rough.operation = "MULTIPLY_ADD"
            rough.inputs[1].default_value = 0.5
            links.new(edge.outputs[0], rough.inputs[0])
            links.new(near.outputs["Value"], rough.inputs[2])
            hers = nodes.new("ShaderNodeMapRange")
            hers.interpolation_type = "SMOOTHSTEP"
            hers.inputs["From Min"].default_value, hers.inputs["From Max"].default_value = 2.3 * self.given + 0.05, 2.3 * self.given - 0.35
            links.new(rough.outputs[0], hers.inputs["Value"])
            both = nodes.new("ShaderNodeMath")
            both.operation = "MAXIMUM"
            links.new(reach.outputs[0], both.inputs[0])
            links.new(hers.outputs[0], both.inputs[1])
            links.new(both.outputs[0], mix.inputs["Factor"])
        mix.inputs[6].default_value = (*asleep, 1)
        mix.inputs[7].default_value = (*awake, 1)
        # clumps of wool, a little lighter and darker
        clump = nodes.new("ShaderNodeTexNoise")
        clump.inputs["Scale"].default_value = 26
        clump.inputs["Detail"].default_value = 5
        links.new(where.outputs["Position"], clump.inputs["Vector"])
        vary = nodes.new("ShaderNodeHueSaturation")
        spread = nodes.new("ShaderNodeMapRange")
        spread.inputs["To Min"].default_value, spread.inputs["To Max"].default_value = (0.93, 1.07) if name in ("skin", "blush") else (0.72, 1.28)
        links.new(clump.outputs[0], spread.inputs["Value"])
        links.new(spread.outputs[0], vary.inputs["Value"])
        links.new(mix.outputs[2], vary.inputs["Color"])
        links.new(vary.outputs[0], b.inputs["Base Color"])
        fibre = nodes.new("ShaderNodeTexNoise")
        fibre.inputs["Scale"].default_value = 170
        fibre.inputs["Detail"].default_value = 3
        fibre.inputs["Distortion"].default_value = 1.6
        links.new(where.outputs["Position"], fibre.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.55
        bump.inputs["Distance"].default_value = 0.012
        links.new(fibre.outputs[0], bump.inputs["Height"])
        links.new(bump.outputs[0], b.inputs["Normal"])
        b.inputs["Roughness"].default_value = 0.95
        b.inputs["Specular IOR Level"].default_value = 0.15
        b.inputs["Sheen Weight"].default_value = 0.55
        b.inputs["Sheen Roughness"].default_value = 0.4
        if name in ("skin", "blush"):
            b.inputs["Subsurface Weight"].default_value = 0.25
            b.inputs["Subsurface Radius"].default_value = (0.10, 0.035, 0.02)
        self.mats[name] = m
        return m

    def plain(self, name: str, colour: str, rough: float, metal: float = 0.0, coat: float = 0.0, glow: float = 0.0) -> bpy.types.Material:
        if name in self.mats:
            return self.mats[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*linear(colour), 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        b.inputs["Coat Weight"].default_value = coat
        if glow:
            b.inputs["Emission Color"].default_value = (*linear(colour), 1)
            b.inputs["Emission Strength"].default_value = glow
        self.mats[name] = m
        return m

    def put(self, name: str, shape: kit.Shape, mat: str | bpy.types.Material, hairs: int = 0, long: float = 0.035, smooth: bool = True) -> bpy.types.Object:
        p, f = shape
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(p))
        me.vertices.foreach_set("co", p.astype(np.float32).ravel())
        me.loops.add(f.size)
        me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
        me.update(calc_edges=True)
        if smooth:
            me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
        me.validate()
        ob = bpy.data.objects.new(name, me)
        me.materials.append(self.wool(mat) if isinstance(mat, str) else mat)
        bpy.context.collection.objects.link(ob)
        if hairs and self.fuzz and isinstance(mat, str):
            self.coat.setdefault(mat, []).append((*kit.scatter(shape, hairs, self.gen), long))
        return ob

    def grow(self) -> None:
        """The loose fibres that stand off wool: without them it is plastic."""
        for mat, coats in self.coat.items():
            roots = np.concatenate([c[0] for c in coats])
            out = np.concatenate([c[1] for c in coats])
            long = np.concatenate([np.full(len(c[0]), c[2]) for c in coats])
            n = len(roots)
            wild = self.gen.standard_normal((2, n, 3))
            far = (long * np.clip(self.gen.gamma(3.0, 0.27, n), 0.2, 1.7))[:, None]
            a = out * 0.55 + wild[0] * 0.55
            b = a + wild[1] * 0.7
            pts = np.stack([roots, roots + a * far * 0.5, roots + b * far], axis=1).astype(np.float32)
            hair = bpy.data.hair_curves.new(f"coat {mat}")
            hair.add_curves([3] * n)
            hair.position_data.foreach_set("vector", pts.ravel())
            radius = hair.attributes.get("radius") or hair.attributes.new("radius", "FLOAT", "POINT")
            radius.data.foreach_set("value", np.tile(np.array([0.0011, 0.0009, 0.0003], np.float32), n))
            hair.materials.append(self.wool(mat))
            coat = bpy.data.objects.new(f"coat {mat}", hair)
            coat.visible_shadow = False  # from close by, the shadow of every fibre is a speck on what it grows on
            bpy.context.collection.objects.link(coat)


class Nowhere:
    """For asking where something would be, without making it."""

    def plain(self, *_: object, **__: object) -> None:
        pass

    def put(self, *_: object, **__: object) -> None:
        pass


class Turned:
    """The same set, but everything put on it is turned round an upright line first."""

    def __init__(self, on: Set | Nowhere, axis: np.ndarray, by: float) -> None:
        self.on, self.axis, self.by = on, axis, turn(0, 0, by)
        self.plain = on.plain

    def put(self, name: str, shape: kit.Shape, mat: str | bpy.types.Material, hairs: int = 0, long: float = 0.035) -> None:
        self.on.put(name, ((shape[0] - self.axis) @ self.by.T + self.axis, shape[1]), mat, hairs, long)


def head_shape(p: np.ndarray) -> np.ndarray:
    """A child's head: a high round forehead, cheeks low and full, a small chin."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    cheek = 1 + 0.13 * np.exp(-(((z + 0.34) / 0.30) ** 2))
    chin = 1 - 0.10 * np.clip(-z - 0.62, 0, 1) / 0.38
    fx = 0.575 * cheek * chin
    fy = 0.535 * (1 + 0.06 * np.exp(-(((z + 0.38) / 0.30) ** 2)) * (y < 0)) * chin
    return np.stack([x * fx, y * fy, z * 0.53 - 0.012 * (z < -0.8)], axis=-1)


def at(az: float | np.ndarray, el: float | np.ndarray, off: float = 0.0) -> np.ndarray:
    """A place on the face: az to her left (our right), el up, off the skin by `off`."""
    az, el = np.broadcast_arrays(np.asarray(az, float), np.asarray(el, float))
    d = np.stack([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)], axis=-1)
    return head_shape(d) + d * off


def patch(outline_az: np.ndarray, outline_el: np.ndarray, off: float, thick: float) -> kit.Shape:
    """A flat piece of felt laid on the face: a middle and rings out to its edge, with a rounded border."""
    ca, ce = outline_az.mean(), outline_el.mean()
    rings = []
    for share, height in ((0.02, 1.0), (0.4, 1.0), (0.75, 0.97), (0.92, 0.75), (1.0, 0.2), (1.01, -0.6)):
        rings.append(at(ca + (outline_az - ca) * share, ce + (outline_el - ce) * share, off + thick * height))
    return np.concatenate(rings), kit.grid(len(rings), len(outline_az))


def lips(p: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """Just in front of her mouth, and which way that is: the same sums as in `girl`, before she has got up."""
    tremble = 0.018 * p["shake"]
    neck = V([-0.98 + p["x"] + 0.80 * p["lean"] + tremble * 0.6, -0.05, 0.32 * p["stand"] + p["jump"] + 0.34 * p["rise"] + 0.015 * p["breath"]])
    look = turn(0, 0, p["turn"] * 0.95) @ turn(0, 0.42 * p["tilt"] + tremble * 1.1, 0) @ turn(-0.62 * p["nod"], 0, 0)
    centre = neck + V([0.0, 0.0, 0.10 - 0.035 * p["shrug"]]) + look @ V([0, -0.045, 0.43])
    return centre + look @ at(0.0, -0.475, 0.16), look @ V([0, -1.0, 0])


def outside(rings: np.ndarray, pts: np.ndarray, room: np.ndarray) -> tuple[float, np.ndarray]:
    """How deep the worst of these points is inside a frock (or nearer to it than `room`), and which way out is."""
    mids = rings.mean(axis=1)
    order = np.argsort(mids[:, 2])
    worst, way = 0.0, V([0.0, 0.0, 0.0])
    for q, near in zip(pts, room, strict=True):
        if not mids[order[0], 2] < q[2] < mids[order[-1], 2]:
            continue
        k = float(np.interp(q[2], mids[order, 2], order))
        i = min(len(rings) - 2, int(k))
        ring = rings[i] + (rings[i + 1] - rings[i]) * (k - i)
        d = (q - ring.mean(axis=0))[:2]
        round_ = ring[:, :2] - ring.mean(axis=0)[:2]
        a = np.arctan2(round_[:, 1], round_[:, 0])
        j = np.argsort(a)
        edge = float(np.interp(math.atan2(d[1], d[0]), a[j], np.linalg.norm(round_, axis=1)[j], period=2 * math.pi))
        deep = edge + near - float(np.linalg.norm(d))
        if deep > worst:
            worst, way = deep, V([*(d / (np.linalg.norm(d) + 1e-9)), 0.0])
    return worst, way


def girl(on: Set | Nowhere, p: dict[str, float]) -> dict[int, np.ndarray]:
    """All of her. Says where the palms of her hands are."""
    t = p["t"]
    s = Turned(on, V([-0.98 + p["x"], 0, 0]), p["whirl"])
    fling, stand = min(1.0, abs(p["fling"]) / 9), p["stand"]
    gen = np.random.default_rng(int(t * TWOS) + 50)
    tremble = 0.018 * p["shake"]
    floor = V([-0.98 + p["x"], 0.0, -1.18])
    base = floor + V([0, 0, 0.32 * stand + p["jump"]])
    rise = 0.34 * p["rise"]
    lean = p["lean"]

    # the back: a curve from the floor to the neck
    hip = base + V([0, 0, 0.20])
    chest = hip + V([0.42 * lean, -0.02, 0.52 + 0.55 * rise])
    neck = hip + V([0.80 * lean + tremble * 0.6, -0.05, 0.98 + rise + 0.015 * p["breath"]])
    spine = kit.smooth_line(V([hip, chest, neck]), 26)

    # the frock: a bell of felt with folds, swinging after her
    m, n = 26, 120
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    down = np.linspace(0, 1, m)[:, None]
    fold = np.cos(9 * a + 1.3 * np.sin(2 * a))[None, :]
    r = 0.155 + 0.17 * np.clip(down / 0.32, 0, 1) ** 0.8 + (0.36 - 0.08 * stand + 0.30 * fling) * down**1.9 * (1 + 0.28 * float(np.clip(-p["lift"] * 2.4, -0.6, 1.0))) + 0.055 * down**1.6 * fold
    line = spine[::-1]
    swing = V([-1.1 * p["swing"], 0, 0])
    ring = np.stack([r * np.cos(a)[None], 0.82 * r * np.sin(a)[None], np.zeros((m, n))], axis=-1)
    frock = line[:, None, :] + ring + (down[..., None] ** 2) * swing
    frock[..., 2] += (0.16 * fling + float(np.clip(-0.35 * p["lift"], -0.05, 0.12))) * down**2.4 - 0.10 * down**2.2 - 0.02 * down * fold
    s.put("frock", (frock.reshape(-1, 3), kit.grid(m, n)), "frock", 60000, 0.020)
    hem = frock[-1]
    s.put("hem", kit.tube(np.vstack([hem, hem[:2]]), 0.022, 10, caps=False), "trim", 5000, 0.022)
    collar = [spine[-2] + V([0.165 * math.cos(b), 0.15 * math.sin(b) - 0.01, 0.01 - 0.02 * math.sin(b)]) for b in np.linspace(0, 2 * math.pi, 40)]
    s.put("collar", kit.tube(V(collar), 0.030, 12, caps=False), "trim", 3000, 0.022)
    for k in range(3):
        c = kit.smooth_line(V([hip, chest, neck]), 60)[52 - 9 * k]
        s.put(f"button{k}", kit.ball(c + V([0.03, -0.17 - 0.052 * k, 0]), V([0.032, 0.018, 0.032]), rows=10, around=16), s.plain("button", "#ff5d73", 0.25, coat=0.5))

    # legs and boots, once she is up: she steps with the first beat of every three
    if stand > 0.05:
        step = (t - story.BLOOM) / (3 * story.BEAT)
        for side in (-1, 1):
            up = 0.10 * max(0.0, math.sin(math.pi * (step + 0.5 * (side + 1)))) * (1 - fling) * (t > story.BLOOM + 0.5)
            air = p["jump"]
            foot = floor + V([side * (0.13 + 0.10 * min(1.0, air * 3)), -0.02 - 0.5 * up + 0.30 * min(0.3, air), 0.085 + up + 0.80 * air])
            top_ = hip + V([side * 0.11, 0, -0.02])
            knee = (foot + top_) / 2 + V([side * 0.02, -0.06 - 0.5 * up, 0])
            s.put(f"leg{side}", kit.tube(kit.smooth_line(V([top_, knee, foot + V([0, 0.02, 0.02])]), 14), 0.062, 14), "skin")
            tipped = turn(-0.9 * min(1.0, air * 3) - 1.5 * up, 0, side * 0.25)
            s.put(f"boot{side}", kit.ball(foot + V([0, -0.045, -0.01]), V([0.092, 0.150, 0.080]), tipped, 16, 24), "boot", 2600, 0.016)
            cuff_ = [foot + V([0.078 * math.cos(q), 0.02 + 0.078 * math.sin(q), 0.085]) for q in np.linspace(0, 2 * math.pi, 24)]
            s.put(f"sock{side}", kit.tube(V(cuff_), 0.026, 10, caps=False), "pale", 900, 0.016)

    # the head
    shrug = p["shrug"]
    look = turn(0, 0, p["turn"] * 0.95) @ turn(0, 0.42 * p["tilt"] + tremble * 1.1, 0) @ turn(-0.62 * p["nod"], 0, 0)
    centre = neck + V([0.0, 0.0, 0.10 - 0.035 * shrug]) + look @ V([0, -0.045, 0.43])
    s.put("neck", kit.tube(V([spine[-3], neck + V([0, 0, 0.04]), centre - look @ V([0, 0, 0.36])]), 0.115, 16), "skin")

    def put(name: str, shape: kit.Shape, mat: str | bpy.types.Material, hairs: int = 0, long: float = 0.02) -> None:
        s.put(name, (shape[0] @ look.T + centre, shape[1]), mat, hairs, long)

    put("head", kit.ball(V([0, 0, 0]), 1, rows=56, around=84, shape=head_shape), "skin")
    for side in (-1, 1):
        ear = turn(0, 0, side * 0.35)
        put(f"ear{side}", kit.ball(V([side * 0.60, 0.03, -0.075]), V([0.075, 0.055, 0.115]), ear, 16, 24), "skin")
        put(f"earin{side}", kit.ball(V([side * 0.622, -0.012, -0.075]), V([0.042, 0.032, 0.07]), ear, 12, 18), "blush", 300, 0.012)
        b = np.linspace(0, 2 * np.pi, 36, endpoint=False)
        puffed = 1 + 0.10 * p["puff"]
        put(f"cheek{side}", patch(side * 0.80 + 0.21 * puffed * np.cos(b), -0.33 + 0.155 * puffed * np.sin(b), -0.006, 0.014), "blush", 7000, 0.011)
    put("nose", kit.ball(at(0, -0.17, 0.018), V([0.052, 0.045, 0.042]), None, 14, 20), "skin")

    # eyes: glass beads when open, a line of wool when shut
    opened = min(1.0, p["eyes"])
    wide = 1 + 0.18 * max(0.0, p["eyes"] - 1) / 0.15
    bead = s.plain("bead", "#120a18", 0.04, coat=1.0)
    for side in (-1, 1):
        ea, ee = side * 0.40, -0.045
        if opened > 0.42:  # eyes are changed between two pictures, open or shut, as puppets' are
            h = 0.098 * opened * wide
            put(f"eye{side}", kit.ball(at(ea, ee, -0.010), V([0.074 * wide, 0.046, h]), turn(0, 0, side * 0.40), 24, 32), bead)
            put(f"light{side}", kit.ball(at(ea + 0.045, ee + 0.075 * opened, 0.046), V([0.020, 0.010, 0.022 * opened]), None, 10, 14), s.plain("light", "#ffffff", 0.3, glow=1.4))
            put(f"light2{side}", kit.ball(at(ea - 0.035, ee - 0.065 * opened, 0.036), V([0.009, 0.006, 0.009]), None, 8, 10), s.plain("light", "#ffffff", 0.3, glow=1.4))
            u = np.linspace(-1, 1, 15)
            lid = at(ea + 0.155 * wide * u, ee + (0.20 * opened * wide) * np.sqrt(np.clip(1 - u**2 * 0.92, 0, 1)) - 0.012, 0.012)
            put(f"lash{side}", kit.tube(lid, 0.0135 * (1.15 - 0.6 * u**2), 10), "brow", 160, 0.016)
        else:
            u = np.linspace(-1, 1, 17)
            happy = max(0.0, p["smile"] - 0.5) * 2 * (1 - p["squeeze"])
            bend = (0.095 * happy - 0.075 * (1 - happy)) * (1 - 0.75 * p["squeeze"])
            slant = -0.055 * p["squeeze"] * side * u
            lid = at(ea + (0.165 - 0.02 * p["squeeze"]) * u, ee - 0.02 + bend * (1 - u**2) - 0.35 * bend + slant, 0.010)
            put(f"lid{side}", kit.tube(lid, 0.0165 * (1.15 - 0.55 * u**2), 10), "brow", 200, 0.016)
            if p["squeeze"] > 0.5:
                e = at(ea + side * V([0.20, 0.255]), ee + V([0.0, 0.035]) - 0.02, 0.006)
                put(f"crease{side}", kit.tube(kit.smooth_line(e, 6), 0.007, 8), "blush")
        u = np.linspace(-1, 1, 13)
        high = 0.335 + 0.085 * p["brow"] - 0.05 * p["squeeze"]
        inner = -side * u  # 1 at the nose
        brow = at(ea + side * 0.015 + 0.165 * u, high + 0.045 * (1 - u**2) + 0.060 * p["worry"] * inner, 0.020)
        put(f"brow{side}", kit.tube(brow, 0.026 * (1.05 - 0.55 * u**2), 10, 0.8), "brow", 700, 0.026)

    # the mouth: a stitch while she hums, a little felt hole when it opens
    open_ = max(p["gape"], p["sing"] * (0.55 + 0.45 * p["loud"]))
    half, smile = 0.13 + 0.135 * p["wide"], p["smile"]
    me = -0.475
    if open_ < 0.06:
        u = np.linspace(-1, 1, 25)
        wave = 0.018 * max(0.0, -smile) * np.sin(3.2 * np.pi * u + 6 * p["shake"])
        line_ = at(half * u, me + 0.075 * smile * (u**2 - 0.4) + wave, 0.008)
        put("lips", kit.tube(line_, 0.0155 * (1.1 - 0.4 * u**2), 10), "lip", 260, 0.012)
    else:
        b = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        c, d = np.cos(b), np.sin(b)
        tall = 0.055 + 0.235 * open_
        round_ = np.clip(1 - smile, 0, 1)
        top = tall * (0.30 + 0.45 * round_)
        low = tall * 1.05
        wd = half * (0.92 - 0.42 * round_ * min(1.0, open_ * 1.5))
        ox, oy = wd * np.sign(c) * np.abs(c) ** 0.85, np.where(d > 0, top * d, low * d) + 0.055 * smile * (np.abs(c) ** 2 - 0.35)
        put("hole", patch(ox, me + oy, 0.004, 0.012), "mouth", 500, 0.010)
        put("lips", kit.tube(at(np.append(ox, ox[:2]), me + np.append(oy, oy[:2]), 0.012), 0.0135, 10, caps=False), "lip", 500, 0.012)
        if open_ > 0.25:
            put("tongue", patch(0.62 * wd * c, me - low * 0.66 + 0.30 * low * d, 0.012, 0.014), "tongue", 500, 0.010)
            for x in (-0.36, 0.30):  # two milk teeth and the gap between them
                put(f"tooth{x}", patch(wd * x + 0.052 * c, me + top * 0.66 - 0.030 + 0.040 * d, 0.014, 0.012), "tooth")

    # hair: locks of yarn from a parting, hanging, thrown by every move
    away = look.T @ V([-0.9 * p["swing"], 0.0, -0.10 - 0.55 * float(np.clip(p["lift"], -0.5, 0.30))])
    away = away + V([0.26 * p["spin"], 0, 0])
    locks = 0
    for layer, (count, thick, out) in enumerate(((46, 0.072, 0.045), (40, 0.060, 0.085))):
        for k in range(count):
            a0 = -math.pi + 2 * math.pi * (k + 0.5 * layer) / count + gen.normal(0, 0.02)
            front = abs(a0)
            rough = np.random.default_rng(1000 * layer + k)
            fringe = front < 0.78
            low_ = (0.31 + 0.10 * abs(math.sin(2.4 * a0 + 0.6)) if fringe else -0.62 - 0.10 * rough.random()) + 0.03 * rough.normal()
            if 0.78 <= front < 1.02:
                low_ = -0.34 - 0.1 * rough.random()  # shorter beside the face, in front of the ears
            root_az = a0 * 0.55 - 0.30  # the parting, on one side
            el = np.linspace(1.28, low_, 11)
            u = np.linspace(0, 1, 11)
            az_ = root_az + (a0 - root_az) * np.clip(u * 1.9, 0, 1) ** 0.8
            pts = at(az_, np.maximum(el, -0.02), out + 0.012 * rough.random())
            under = np.clip(-0.02 - el, 0, None)  # below the widest place it hangs straight down
            pts[:, 2] -= under * 0.62
            d = np.stack([np.sin(az_), -np.cos(az_)], axis=-1)
            pts[:, :2] += d * (0.05 * np.clip(u - 0.75, 0, 1) * 4)[:, None] * (0.4 if fringe else 1.0)
            loose = (u**2.2)[:, None] * (0.45 if fringe else 1.0)
            pts[:, :2] += d * loose * 0.42 * fling
            pts[:, 2] += loose[:, 0] * 0.26 * fling
            pts = pts + loose * (away * V([1, 1, 0.25 if fringe and away[2] < 0 else 1])) * (0.8 + 0.5 * rough.random())
            if fringe:
                pts = pts + loose * V([0, -0.10, 0.34]) * p["puff"]
            pts[:, 0] += loose[:, 0] * 0.018 * rough.normal()
            radius = thick * np.array([0.55, 0.8, 0.95, 1, 1, 1, 0.98, 0.92, 0.8, 0.6, 0.30])
            put(f"lock{locks}", kit.tube(kit.smooth_line(pts, 22), np.interp(np.linspace(0, 10, 22), np.arange(11), radius), 9, 0.62), "hair2" if rough.random() < 0.22 else "hair", 900, 0.022)
            locks += 1
    put("cap", kit.ball(V([0, 0.035, 0.055]), V([0.585, 0.545, 0.525]), None, 26, 40), "hair")
    grip = at(np.linspace(0.62, 0.95, 6), np.linspace(0.66, 0.42, 6), 0.165)
    put("clip", kit.tube(kit.smooth_line(grip, 12), 0.032, 12, 0.6), "clip", 500, 0.014)

    # arms
    chest_ = spine[-4]
    palms: dict[int, np.ndarray] = {}
    for side, (hx, hy, spread) in {1: (p["hand_x"], p["hand_y"], p["hand"]), -1: (p["other_x"], p["other_y"], p.get("other", max(0.25, min(1.0, p["other_y"] + 0.3))))}.items():
        shoulder = chest_ + V([side * 0.205, -0.03, -0.035 + 0.075 * shrug])
        front = -0.36 if abs(hx) < 0.6 else -0.20
        hand = shoulder + V([side * (0.12 if side == 1 else 0.06) + hx * 0.92, front - 0.05 * spread - p.get("reach", 0.0), hy * 0.68 + tremble * (1.5 if side == 1 else 0.6)])

        def held(hand: np.ndarray, shoulder: np.ndarray = shoulder) -> np.ndarray:
            far = hand - shoulder
            return shoulder + far * min(1.0, 0.80 / float(np.linalg.norm(far)))

        # neither her hand nor her arm goes into her frock: it lies on it
        hand, wide = held(hand), 0.7
        bend = kit.elbow(shoulder, hand, 0.42, 0.42, V([side * wide, 0.10, -0.9]))
        if "reach" in p:
            for _ in range(24):
                bend = kit.elbow(shoulder, hand, 0.42, 0.42, V([side * wide, 0.10, -0.9]))
                out = (hand - bend) / np.linalg.norm(hand - bend)
                along = np.linspace(0.0, 1.0, 9)[:, None]
                deep, way = outside(frock, np.vstack([bend + (hand - bend) * along, hand + out * 0.06, hand + out * 0.16]), np.array([0.072] * 7 + [0.070, 0.075, 0.085, 0.045]))
                if deep < 0.002:
                    break
                wide = min(3.0, wide + 0.12)
                hand = held(hand + (way + V([0, -0.25, 0.05])) * min(0.06, deep))
        arm = kit.smooth_line(V([shoulder, (shoulder + bend) / 2 + V([side * 0.012, 0, -0.01]), bend, (bend + hand) / 2, hand]), 24)
        s.put(f"arm{side}", kit.tube(arm, np.linspace(0.080, 0.056, 24), 16), "skin")
        puffy = shoulder + (bend - shoulder) * 0.18
        s.put(f"sleeve{side}", kit.ball(puffy, V([0.150, 0.140, 0.145]), None, 20, 30), "frock", 12000, 0.018)
        cuff_d = bend - shoulder
        cuff_d = cuff_d / np.linalg.norm(cuff_d)
        c0 = shoulder + cuff_d * 0.20
        _, s1, s2 = kit.frames(V([c0, c0 + cuff_d * 0.01, c0 + cuff_d * 0.02]))
        cuff = V([c0 + 0.100 * (math.cos(q) * s1[0] + math.sin(q) * s2[0]) for q in np.linspace(0, 2 * math.pi, 26)])
        s.put(f"cuff{side}", kit.tube(cuff, 0.024, 10, caps=False), "trim", 1000, 0.018)
        # a mitten hand with four short fingers and a thumb: `spread` opens it
        along = hand - bend
        along = along / (np.linalg.norm(along) + 1e-9)
        up = V([0, 0, 1.0]) if spread > 0.6 else along
        way = along * (1 - 0.55 * spread) + up * 0.55 * spread
        way /= np.linalg.norm(way)
        across = np.cross(way, V([0, -1.0, 0]))
        across /= np.linalg.norm(across) + 1e-9
        roll = p.get("roll" if side == 1 else "other_roll", 0.0)  # the film leaves her palms to us; clapping, they face each other
        across = across * math.cos(roll) + np.cross(way, across) * math.sin(roll)
        palm_n = np.cross(across, way)
        palm = hand + way * 0.050
        rot = np.stack([across, palm_n, way], axis=1)
        s.put(f"palm{side}", kit.ball(palm, V([0.070, 0.040, 0.078]), rot, 16, 24), "skin")
        for q in range(4):
            fan = (q - 1.5) * (0.13 + 0.20 * spread)
            curl = (1 - spread) * 1.5
            root = palm + across * (q - 1.5) * 0.036 + way * 0.052
            d1 = way * math.cos(fan) + across * math.sin(fan)
            d2 = d1 * math.cos(curl) - palm_n * math.sin(curl) * -1
            size = (0.92, 1.05, 1.0, 0.80)[q]
            tip = root + d1 * 0.040 * size + d2 * 0.040 * size
            s.put(f"finger{side}{q}", kit.tube(kit.smooth_line(V([root, root + d1 * 0.040 * size, tip]), 8), 0.0215, 10), "skin")
        palms[side] = (palm - s.axis) @ s.by.T + s.axis
        thumb = palm - across * side * 0.055
        s.put(f"thumb{side}", kit.tube(V([thumb, thumb - across * side * 0.038 + way * 0.030, thumb - across * side * 0.050 + way * 0.068]), 0.0225, 10), "skin")
    return palms


def lacquer(s: Set, inside: bool) -> bpy.types.Material:
    """The horn is painted metal, not brass: the page's own pink, and it wakes first."""
    name = "horn in" if inside else "horn out"
    if name in s.mats:
        return s.mats[name]
    awake, asleep = ("#ff2f94", "#8d8f9b") if inside else ("#e01a78", "#5b6478")
    m = s.plain(name, awake, 0.28, coat=0.6)
    k = min(1.0, 0.16 + 2.9 * s.wake)
    a, b = linear(asleep), linear(awake)
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*(a[i] + (b[i] - a[i]) * k for i in range(3)), 1)
    return m


# How the page's horn looks at us when it takes over: turned and tipped a little, one petal up. The same numbers are in gramophone.ts.
YAW, PITCH, ROLL = -0.12, 0.11, -0.12 + 2.55 / 2 - math.pi / 7
BACK = 1.10  # the page counts from here, in front of the throat
FAR = 1.6  # how far the eye is from there at the end


def to_us() -> np.ndarray:
    cy, sy, cp, sp = math.cos(YAW), math.sin(YAW), math.cos(PITCH), math.sin(PITCH)
    page = V([[cy, 0, sy], [sy * sp, cp, -cy * sp], [-sy * cp, sp, cy * cp]])
    return V([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) @ page @ turn(0, 0, ROLL)


BOX = V([1.42 + CLOSER, 0.25, -1.18])
THROAT = BOX + V([0.44, 0.10, 1.30])


def facing(p: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """How the horn is turned, and where its throat is. It listens, so it can turn its head; and at the end it turns to us."""
    calm, bow, side = 1 - p["faces"], 0.40 * p["horn"] + 0.048 * p["shake"], p["cock"]
    face = turn(-0.35 * side, -0.55 * side, 0.45 * side) @ turn(0, 0, 0.30 * bow) @ turn(0, -0.98 + 0.20 * bow, 0) @ turn(0.62, 0, 0)  # opens to the left, towards her, and a little to us
    turned = Matrix(face.tolist()).to_quaternion().slerp(Matrix(to_us().tolist()).to_quaternion(), p["faces"])
    face = V(turned.to_matrix())
    face /= np.linalg.norm(face, axis=0)
    return face, THROAT + calm * V([-0.07 * (p["horn"] - 1), -0.05 * side, -0.03 * abs(p["horn"] - 1) - 0.09 * p["draw"]])


def gramophone(s: Set, p: dict[str, float]) -> None:
    base = BOX
    # the box, a little felt-covered chest with a yellow line round it, and the record
    q = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    square = lambda e: np.sign(np.cos(q)) * np.abs(np.cos(q)) ** e, lambda e: np.sign(np.sin(q)) * np.abs(np.sin(q)) ** e
    rows = []
    for z, r in ((0.0, 0.60), (0.0, 0.66), (0.05, 0.68), (0.10, 0.65), (0.14, 0.60), (0.46, 0.58), (0.50, 0.62), (0.55, 0.63), (0.58, 0.60), (0.585, 0.02)):
        rows.append(np.stack([r * square[0](0.28), 0.86 * r * square[1](0.28), np.full(200, z)], axis=-1))
    s.put("box", (np.concatenate(rows) + base, kit.grid(len(rows), 200)), "box", 16000, 0.024)
    for z in (0.17, 0.43):
        ring = np.stack([0.605 * square[0](0.28), 0.86 * 0.605 * square[1](0.28), np.full(200, z)], axis=-1) + base
        s.put(f"line{z}", kit.tube(np.vstack([ring, ring[:2]]), 0.013, 8, caps=False), "box2", 2600, 0.014)
    wob = 0.012 * (1 - min(1.0, p["wake"] * 2.5)) * math.sin(2 * math.pi * 1.3 * p["t"])
    tip = turn(wob * 2, wob * 3, -2 * math.pi * 78 / 60 * p["t"])
    disc = []
    for r, z in ((0.0, 0.0), (0.10, 0.0), (0.16, 0.006), (0.50, 0.006), (0.515, 0.0), (0.50, -0.012)):
        disc.append(np.stack([r * np.cos(q), 0.92 * r * np.sin(q), np.full(200, z)], axis=-1))
    top = base + V([0, 0, 0.64])
    s.put("record", (np.concatenate(disc) @ tip.T + top, kit.grid(len(disc), 200)), s.plain("shellac", "#120c1c", 0.22, coat=0.8))
    s.put("label", kit.ball(top + V([0, 0, 0.008]), V([0.15, 0.14, 0.008]), None, 8, 40), "box2", 500, 0.010)

    # the arm with the needle: it waits beside the record, and comes down
    gold = s.plain("gold", "#" + "".join(f"{round(a + (b - a) * min(1.0, 0.25 + 1.8 * s.wake)):02x}" for a, b in ((0xA7, 0xFF), (0xB1, 0xC2), (0xBA, 0x3A))), 0.3, coat=0.5)
    down = story.ease((p["t"] - 0.08) / (story.NEEDLE - 0.08)) if p["t"] < story.NEEDLE + 0.1 else 1.0
    bounce = 0.02 * math.exp(-14 * max(0.0, p["t"] - story.NEEDLE)) * abs(math.sin(24 * max(0.0, p["t"] - story.NEEDLE)))
    arm = kit.smooth_line(V([(0.44, 0.22, 0.60), (0.44, 0.12, 0.86), (0.24, -0.16, 0.86), (0.02, -0.33, 0.80)]), 26)
    u = np.linspace(0, 1, 26)[:, None] ** 1.5
    arm = arm + u * V([0.16 * (1 - down), -0.02, 0.20 * (1 - down) + bounce]) + base
    s.put("arm", kit.tube(arm, np.linspace(0.034, 0.022, 26), 12), gold)
    head = arm[-1]
    s.put("soundbox", kit.ball(head, V([0.085, 0.034, 0.085]), turn(0.15, 0, 0.35), 18, 28), gold)
    s.put("needle", kit.tube(V([head + V([0, -0.01, -0.06]), head + V([-0.012, -0.015, -0.142])]), 0.007, 8), gold)

    # the neck and the horn. What it swallows can be seen going down
    face, throat = facing(p)
    neck = kit.smooth_line(V([base + V([0.42, 0.20, 0.58]), base + V([0.62, 0.22, 0.86]), throat - face[:, 2] * 0.22, throat, throat + face[:, 2] * 0.12]), 44)
    s.put("neck pipe", kit.tube(neck, np.linspace(0.045, 0.062, 44) * (1 + 0.95 * np.exp(-(((np.linspace(0, 1, 44) - 1.1 + 2.6 * (p["t"] - story.GULP + 0.12)) / 0.13) ** 2))), 18), lacquer(s, False))
    calm = 1 - p["faces"]
    pulse = 1 + calm * (p["perk"] - 1 + 0.030 * p["loud"] * (1.0 if p["t"] > story.BLOOM else 0.35) + 0.010 * p["shake"])
    pts, f = kit.horn(petals=7, around=224, mouth=pulse, long=1.35 * (1 - 0.10 * calm * p["draw"]), deep=0.17 / 1.5)
    n = kit.normals((pts, f))
    s.put("horn inside", (pts @ face.T + throat, f), lacquer(s, True))
    s.put("horn outside", ((pts + n * -0.012) @ face.T + throat, f[:, ::-1]), lacquer(s, False))
    rim = pts.reshape(60, 224, 3)[-1] @ face.T + throat
    s.put("rim", kit.tube(np.vstack([rim, rim[:2]]), 0.020, 10, caps=False), gold)


# (what, where it hangs, how big, turned): what comes down on threads when the music opens, and hangs in the page afterwards
HANGS = [
    ("tanpura", V([-2.86, 0.75, 0.52]), 0.46, -0.30), ("drums", V([-2.28, 1.25, 1.70]), 0.36, 0.0), ("cassette", V([1.72, 1.45, 2.06]), 0.31, 0.05),
    ("record", V([0.36, 1.30, 1.72]), 0.34, 0.0), ("strip", V([2.92, 1.00, 1.42]), 0.38, 0.10), ("bells", V([3.12, 0.55, 0.30]), 0.36, 0.0),
]  # fmt: skip
if TALL:
    HANGS = [
        ("tanpura", V([-1.72, 0.75, 2.42]), 0.50, -0.30), ("drums", V([-0.80, 1.25, 3.25]), 0.46, 0.0), ("cassette", V([1.52, 1.45, 2.30]), 0.36, 0.05),
        ("record", V([0.18, 1.30, 2.35]), 0.42, 0.0), ("strip", V([1.42, 1.00, 3.55]), 0.46, 0.10), ("bells", V([-1.72, 0.55, 4.20]), 0.38, 0.0),
    ]  # fmt: skip
NAIL = 8.5  # out of every picture
PAINTS = {things.A: "box", things.B: "box2", things.DARK: "dark", things.PALE: "pale"}


def reached(where: np.ndarray) -> float:
    """When colour comes to this place on its way out of the horn."""
    far = float(np.linalg.norm(where - V([1.05 + CLOSER, -0.1, 0.55])))
    return next(t for t in np.arange(story.BLOOM - 0.1, story.BLOOM + 4, 1 / FPS) if story.key("wake", t) * 8.0 - EDGE - 0.35 > min(far, 6.4))


def hanging(s: Set, t: float) -> None:
    for i, (name, at_, size, lean) in enumerate(HANGS):
        u = t - reached(V([at_[0], at_[1], at_[2]]))
        if u < 0:
            continue
        drop = math.exp(-4.4 * u) * math.cos(7.6 * u)
        nail = V([at_[0], at_[1], NAIL])
        long = NAIL - at_[2] - size - 3.4 * drop
        swing = 0.075 * math.sin(2 * math.pi * u / 1.8 + 1.9 * i) * min(1.0, 0.4 + u) + 0.10 * drop
        end = nail + long * V([math.sin(swing), 0, -math.cos(swing)])
        rot = turn(0, lean - 1.6 * swing, 0)
        middle = end - rot @ V([0, 0, size])
        tops = [(-1.0, 0.0)]  # the highest point of what hangs: the thread is tied there

        def put(shape: kit.Shape, paint: str, hairs: int = 0, long: float = 0.035, felt: bool = True, rot: np.ndarray = rot * size, middle: np.ndarray = middle, i: int = i, tops: list[tuple[float, float]] = tops, size: float = size) -> None:
            near = shape[0][np.abs(shape[0][:, 0]) < 0.25]
            if len(near):
                top = float(near[:, 2].max())
                tops.append((top, float(near[near[:, 2] > top - 0.02, 0].mean())))
            mat = PAINTS[paint] if felt else s.plain("shellac", "#120c1c", 0.22, coat=0.8) if paint == things.DARK else PAINTS[paint]
            s.put(f"hang{i}", (shape[0] @ rot.T + middle, shape[1]), mat, int(hairs * 0.30), long * size * 1.15)

        getattr(things, name)(put)
        s.put(f"thread{i}", kit.tube(np.linspace(nail, middle + rot @ V([max(tops)[1], 0, max(tops)[0] - 0.04]) * size, 6), 0.011, 8), "pale", 700, 0.010)


# ---- what they give each other ---------------------------------------------------------------------------------------

MEET = V([-0.26, -1.00, 0.76]) if TALL else V([-0.22, -0.86, 0.74])  # where her note and the record's can touch


def tuned(p: dict[str, float]) -> float:
    """How far her thread's end is under the other's: small differences are drawn large, as they are heard."""
    step = float(np.clip(story.heard("step", p["t"]), -9.0, 0.6))
    return math.copysign(0.30 * min(1.0, abs(step)) ** 0.6 + 0.050 * max(0.0, abs(step) - 1.0), step)


def song_at(t: float) -> float:
    """Where the end of the record's thread is: it goes up and down with the tune."""
    notes = story.MARKS["record"]
    was = 0.0
    for at_, step in notes:
        if t < at_ - 0.03:
            break
        was += (0.062 * step - was) * story.ease((t - at_ + 0.03) / 0.16)
    return was


def way_in(p: dict[str, float], q: dict[str, float], meet: np.ndarray = MEET) -> tuple[np.ndarray, int]:
    """From her lips past the meeting place into the horn, and which point of it is the meeting place."""
    a, out = lips(q)
    face, throat = facing(p)
    mouth = throat + face[:, 2] * 1.12
    a = a + out * 0.10 + V([0.20, 0, -0.02])  # in the air beside her lips: it is a sound and not a string
    cheek = V([a[0] + 0.42 * (meet[0] - a[0]), min(a[1], meet[1]) - 0.05, a[2] - 0.05 + (0.06 if meet[2] > a[2] else 0.30) * (meet[2] - a[2])])
    line = kit.smooth_line(V([a, cheek, meet, (meet + mouth) / 2 + V([0, -0.04, 0.03]), mouth, throat + face[:, 2] * 0.30]), 361)
    return line, 144


def ribbon(s: Set, name: str, line: np.ndarray, mat: str, thick: float = 0.027, soft: float = 0.11) -> None:
    """A strand of wool with its ends drawn thin. `soft` is how slowly it begins."""
    if len(line) < 6 or thick < 0.001:  # it has just begun, or has thinned to nothing
        return
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    thin = np.clip(np.minimum(far / soft, (far[-1] - far) / 0.11), 0.08, 1) ** 0.7
    _, one, two = kit.frames(line)
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)[None]
    ply = np.abs(np.sin(1.5 * (a - 34.0 * far[:, None]))) ** 0.7  # three strands, twisted: grooves run round it
    r = ((thick * thin)[:, None] * (0.74 + 0.30 * ply))[..., None]
    s.put(name, ((line[:, None] + r * (np.cos(a)[..., None] * one[:, None] + np.sin(a)[..., None] * two[:, None])).reshape(-1, 3), kit.grid(len(line), 24)), mat, int(3400 * far[-1]), 0.011)


def quiver(p: dict[str, float], line: np.ndarray, side: float) -> np.ndarray:
    """Two notes that are nearly the same shake each other, as many times a second as they are apart."""
    u = np.linspace(0, 1, len(line))
    still = 1 - story.ease((p["t"] - story.FOUND + 0.2) / 0.3)
    alone = 1 - story.ease((p["t"] - story.FIRST) / 0.4)  # nobody sings yet: the tune plays about
    idle = (0.018 + 0.042 * alone) * np.sin(5.0 * u - (2.1 + 3.6 * alone) * p["t"] + 2 * side) * u * still
    return line + (idle + side * 0.055 * p["shake"] * np.sin(1.5 * math.pi * u) * (0.3 + 0.7 * u))[:, None] * V([0.15, 0, 1.0])


def hum(p: dict[str, float], q: dict[str, float], began: float) -> np.ndarray:
    """Her thread, as far as it has come since she began: it reaches for the other one, and ends too low."""
    low = tuned(p)
    line, meet = way_in(p, q, MEET + V([-0.03 - 0.16 * min(0.45, abs(low)), 0, low]))
    line = line[: meet + 1]
    come = 1 - math.exp(-(p["t"] - began) / 0.24)
    return quiver(p, line[: max(8, int(come * len(line)))], -1.0)


def threads(s: Set, p: dict[str, float], q: dict[str, float]) -> None:
    """The record's note floats out of the horn on a thread. Hers goes out to meet it, and falls; and at last the two are one yarn."""
    t = p["t"]
    began = story.MARKS["start"] - 0.10
    if not began < t < story.GULP + 0.03:
        return
    line, meet = way_in(p, q)
    if t < story.FOUND - 0.05:
        its = line[meet:][::-1]
        u = np.linspace(0, 1, len(its))[:, None]
        away = 0.03 + 0.20 * min(0.45, abs(tuned(p))) * (story.heard("hum", t) > 0) if t > story.FIRST else 0.0
        its = its + V([0, 0, 1.0]) * song_at(t) * u**1.6 + V([1.0, 0, 0]) * away * 0.5 * u**2
        its = its[: max(8, int((1 - math.exp(-(t - began) / 0.35)) * len(its)))]
        ribbon(s, "its note", quiver(p, its, 1.0), "its")
        for start, end in ((story.FIRST, story.FIRST + 2.88), (story.SECOND, story.SECOND + 2.82), (story.THIRD + 0.84, 99.0)):
            if start < t <= end:
                ribbon(s, "her note", hum(p, q, start), "hers", soft=0.34)
            elif end < t < end + 0.62:  # it falls, the far end first
                then = story.pose(end)
                then |= {"x": q["x"]}
                rope = hum(then, then, start)
                u = np.linspace(0, 1, len(rope))
                fell = np.clip(t - end - 0.10 * (1 - u), 0, None)
                rope = rope - V([0.10, 0.10, 0])[None] * fell[:, None] - V([0, 0, 1.0])[None] * (4.6 * fell**2 + 0.05 * np.sin(9 * u) * fell)[:, None]
                ribbon(s, "her note", rope, "hers", 0.027 * (1 - story.ease((t - end - 0.08) / 0.42)), 0.34)
        return
    # one yarn: each winds itself along the other to where that one came from
    n = len(line)
    s_ = np.linspace(0, 1, n)
    wound = story.ease((t - story.FOUND + 0.05) / 0.95)
    gone = max(0.0, (t - story.LETS_GO) / (story.GULP - story.LETS_GO)) ** 1.8
    middle = meet / (n - 1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    _, one, two = kit.frames(line)
    turns = 2 * math.pi * 4.6 * far - 5.0 * wound - 16 * gone
    tail = np.exp(-np.clip(s_ - gone, 0, None) / 0.10) * min(1.0, 6 * gone) * 0.10
    line = line + (tail * np.sin(26 * s_ - 30 * (t - story.LETS_GO)))[:, None] * V([0, 0.3, 1.0])
    first, last = {}, {}
    first["hers"], last["hers"] = gone, middle + (1 - middle) * wound
    first["its"], last["its"] = max(gone, middle * (1 - wound)), 1.0
    lo, hi = first["its"], last["hers"]  # where there are two, they lie round each other
    ply = np.clip((s_ - lo + 0.02) / 0.05, 0, 1) * np.clip((hi + 0.02 - s_) / 0.05, 0, 1) if hi > lo else np.zeros(n)
    for half, mat in ((0.0, "hers"), (math.pi, "its")):
        strand = line + 0.0215 * ply[:, None] * (np.cos(turns + half)[:, None] * one + np.sin(turns + half)[:, None] * two)
        ribbon(s, f"yarn {mat}", strand[(s_ >= first[mat]) & (s_ <= last[mat] + 1e-9)], mat, 0.024, 0.22 if gone == 0 else 0.05)


def flower(s: Set, name: str, middle: np.ndarray, size: float, rot: np.ndarray, opened: float, mat: str, heart: str, petals: int = 7, hairs: int = 2600, rim: str = "") -> None:
    """A felt flower with as many petals as the horn has. Shut it is a bud."""
    opened = float(np.clip(opened, 0, 1.12))
    a = np.linspace(0, 2 * np.pi, petals * 14, endpoint=False)
    uu, aa = np.meshgrid(np.linspace(0, 1, 18), a, indexing="ij")
    back = np.abs(np.sin(petals * aa / 2)) ** 0.6  # 1 along the middle of a petal, 0 between two
    r = (0.10 + 0.90 * uu) * (1 - 0.40 * (1 - back) * uu**1.5) * (0.30 + 0.70 * opened)
    z = (1.05 - 0.72 * opened) * uu ** (1.0 + 0.9 * opened) - 0.10 * opened * uu**3 * (1 - back)
    pts = np.stack([r * np.cos(aa), r * np.sin(aa), z], axis=-1).reshape(-1, 3)
    s.put(name, (pts @ rot.T * size + middle, kit.grid(18, len(a))), mat, hairs, 0.12 * size)
    if rim:
        edge = pts.reshape(18, -1, 3)[-1] @ rot.T * size + middle
        s.put(f"{name} rim", kit.tube(np.vstack([edge, edge[:2]]), 0.050 * size, 8, caps=False), rim, hairs // 3, 0.08 * size)
    s.put(f"{name} heart", kit.ball(middle + rot @ V([0, 0, 0.10]) * size, V([0.27, 0.27, 0.17]) * size, rot, 14, 22), heart, hairs // 4, 0.10 * size)


def gift(s: Set, p: dict[str, float], palms: dict[int, np.ndarray]) -> None:
    """What the gramophone makes of the yarn: a flower of both colours, for her. She throws it up, and it is the first of all of them."""
    t = p["t"]
    if not story.ANSWER + 0.02 < t < story.BLOOM + 1.2:
        return
    hands = (palms[1] + palms[-1]) / 2 + V([0, -0.03, 0.13])
    face, throat = facing(p)
    u = (t - story.ANSWER) / (story.LANDS - story.ANSWER)
    size, opened, spin = 0.235, 0.55 + 0.45 * story.ease((t - story.LANDS + 0.10) / 0.35), 1.4 * t
    if u < 1:  # out of the horn, up, and down to her like something that weighs nothing
        a, b, c = throat + face[:, 2] * 0.55, throat + face[:, 2] * 1.5 + V([-0.10, -0.45, 0.50]), hands + V([0.56, -0.16, 0.40])
        v = story.ease(u) * 0.55 + u * 0.45
        where = (1 - v) ** 3 * a + 3 * (1 - v) ** 2 * v * b + 3 * (1 - v) * v**2 * c + v**3 * hands
        where = where + V([0.10, 0, 0.04]) * math.sin(3.2 * math.pi * v) * v * (1 - v) * 2.2
        size *= min(1.0, 0.25 + 1.6 * u)
    elif t < story.TOSS:
        where = hands
        size *= 1 + 0.16 * math.exp(-5 * (t - story.LANDS)) * math.sin(14 * (t - story.LANDS))
    else:
        d = t - story.TOSS
        then = girl(Nowhere(), staged(story.pose(math.floor(story.TOSS * TWOS) / TWOS)))
        where = (then[1] + then[-1]) / 2 + V([0, -0.03, 0.13]) + V([0.10, -0.25, 3.9]) * d - V([0, 0, 0.9]) * d * d
        spin += 9 * d
    rot = turn(0.95 + 0.25 * math.sin(2.6 * t), 0.35 * math.sin(2.1 * t + 1), 0) @ turn(0, 0, spin if u < 1 or t > story.TOSS else 1.4 * story.LANDS)
    flower(s, "gift", where, size, rot, opened, "its", "hers", hairs=5200, rim="hers")


# what grows when the world wakes: across, back, how tall, how wide, and which wool
GROWS = [
    (-2.95, 0.55, 0.62, 0.30, "box2"), (-2.45, 1.15, 0.98, 0.34, "box"), (-2.05, 0.30, 0.36, 0.23, "pale"), (-1.72, 1.45, 0.74, 0.30, "box2"), (-1.38, 0.75, 0.34, 0.22, "box"),
    (-0.72, 1.55, 0.92, 0.30, "pale"), (-0.30, 0.95, 0.46, 0.25, "box2"), (0.10, 1.65, 0.70, 0.28, "box"), (0.42, 0.55, 0.30, 0.20, "pale"), (0.62, 1.20, 0.52, 0.24, "box2"),
    (2.28, 0.95, 0.80, 0.31, "box2"), (2.55, 0.25, 0.40, 0.25, "pale"), (2.98, 1.25, 1.08, 0.36, "box"), (3.35, 0.45, 0.60, 0.29, "box2"), (-3.45, 1.35, 0.86, 0.35, "pale"), (3.70, 1.55, 0.78, 0.33, "pale"),
    (-2.70, -0.45, 0.24, 0.20, "box"), (2.72, -0.50, 0.26, 0.21, "box"), (-0.05, -0.30, 0.20, 0.15, "box2"),
]  # fmt: skip


def meadow(s: Set, t: float) -> None:
    """Flowers come up where the colour has got to, and sway with the music."""
    for i, (x, y, tall, size, mat) in enumerate(GROWS):
        u = t - reached(V([x, y, -1.0])) - 0.05
        if u < 0:
            continue
        up = 1 - math.exp(-4.6 * u) * math.cos(8.5 * u)
        sway = 0.085 * math.sin(math.pi * (t - story.BLOOM) / (3 * story.BEAT) + 0.9 * x) + 0.05 * math.exp(-3 * u) * math.sin(11 * u)
        root = V([x, y, -1.20])
        top = root + V([math.sin(sway) * tall, -0.05, tall * up])
        stem = kit.smooth_line(V([root, (root + top) / 2 + V([0.05 * math.sin(3.1 * i), 0, 0]), top]), 14)
        s.put(f"stem{i}", kit.tube(stem, 0.024, 10), "leaf", 500, 0.014)
        for side in (-1, 1):
            leaf = stem[4 + side] + V([side * 0.085 * min(1.0, up), -0.02, 0.05])
            s.put(f"leaf{i}{side}", kit.ball(leaf, V([0.10, 0.045, 0.030]) * min(1.0, up), turn(0, -side * 0.55, side * 0.3), 10, 16), "leaf", 260, 0.012)
        rot = turn(1.12 + 0.14 * math.sin(2.7 * i), sway * 1.6 + 0.22 * math.sin(1.9 * i), 0) @ turn(0, 0, 1.7 * i)
        flower(s, f"flower{i}", top, size * min(1.1, max(0.05, up)), rot, (u - 0.10) / 0.42 + 0.10 * math.exp(-4 * u), mat, "box2" if mat != "box2" else "pale", 7, 2200)


def aside(t: float, pts: np.ndarray) -> np.ndarray:
    """At the end the way into the horn is clear: whatever floats there drifts outwards, and is gone where the page takes over."""
    k = story.ease((t - story.LAST + 0.7) / 1.3)
    front = THROAT + to_us()[:, 2] * BACK
    way = pts[:, [0, 2]] - front[[0, 2]]
    d = np.linalg.norm(way, axis=1, keepdims=True) + 1e-6
    out = pts.copy()
    out[:, [0, 2]] += way / d * np.clip(1.9 - d, 0, None) * k
    return out


def clear(p: dict[str, float], pts: np.ndarray) -> np.ndarray:
    """Nothing that floats comes between us and her face, or between us and the horn's throat."""
    eye = seen_from(p["t"])[0]
    out = pts.copy()
    hers = V([-0.98 + p["x"] + 0.5 * p["lean"], -0.35, 0.62 + 0.32 * p["stand"] + p["jump"]])
    for spot, room in ((THROAT + V([-0.24, 0, 0.24]), 0.55), (hers, 0.76)):  # her face last: it matters more
        k = np.clip((pts[:, 1:2] - eye[1]) / (spot[1] - eye[1]), 0, None)
        off = (out - (eye + k * (spot - eye)))[:, [0, 2]]
        far = np.linalg.norm(off, axis=1, keepdims=True) + 1e-6
        out[:, [0, 2]] += off / far * np.clip(room * k - far, 0, None) * (k < 1)
    return out


def thrown(s: Set, t: float) -> None:
    """Every note of the tune comes out of the horn as a ball of wool, over her or past us."""
    out = V([1.02 + CLOSER, -0.18, 0.55])
    hers = staged(story.pose(t))
    notes = story.MARKS["song"][:-1]  # the last one is hers and the horn's
    for i, (at_, _, beats) in enumerate(notes):
        u = t - at_
        if not 0 <= u < 2.6:
            continue
        way, fall = ((V([-1.75, -0.55, 2.55]), 1.15), (V([0.75, -2.10, 0.50]), 0.55), (V([0.95, -0.90, 2.30]), 1.0), (V([-0.35, -1.95, -0.62]), 0.10))[i % 4 if i < len(notes) - 6 else 2 - i % 2]
        way = way * (0.9 + 0.2 * math.sin(3.7 * i))
        where = out + way * (1 - math.exp(-1.1 * u)) * 1.25 - V([0, 0, fall * u * u * 0.5])
        where = clear(hers, aside(t, where[None]))[0]
        size = (0.070 + 0.022 * beats) * min(1.0, 0.25 + 4.5 * u)
        spin = turn(2.2 * u + i, 1.7 * u, i)
        s.put(f"ball{i}", kit.ball(where, size, None, 22, 32), ("box2", "box", "pale", "clip")[(i * 3) % 4], 14000, 0.17 * size)
        a = np.linspace(0, 2 * np.pi, 50)
        band = np.stack([np.cos(a), np.sin(a), 0 * a], axis=-1) @ spin.T * size * 1.04 + where
        s.put(f"band{i}", kit.tube(band, size * 0.055, 8, caps=False), ("box", "box2", "box", "box2")[i % 4], 900, 0.10 * size)


def place(s: Set, p: dict[str, float]) -> None:
    # a wall of felt that turns into the floor without a corner
    x = np.linspace(-9, 9, 24)
    bend = np.linspace(0, math.pi / 2, 120)
    line = np.concatenate([V([[0, y, -1.20] for y in np.linspace(-9.8, 0.35, 70, endpoint=False)]), np.stack([0 * bend, 0.35 + 2.3 * np.sin(bend), -1.20 + 2.3 * (1 - np.cos(bend))], axis=-1), V([[0, 2.65, z] for z in np.linspace(1.1, 9.0, 71)[1:]])])
    pts = (line[:, None, :] + np.stack([x, 0 * x, 0 * x], axis=-1)[None]).reshape(-1, 3)
    s.put("wall", (pts, kit.grid(260, 24, closed=False)), "wall")
    # wool dust in the light: shaken by the beats, still when she has the note, thrown when she sings
    gen = np.random.default_rng(4)
    t, bloom, found = p["t"], story.BLOOM, story.FOUND
    n = 110
    home = np.stack([gen.uniform(-2.3, 2.3, n) * (0.75 if TALL else 1), gen.uniform(-1.0, 1.2, n), gen.uniform(-0.9, 3.4 if TALL else 1.5, n)], axis=-1)
    drift = np.stack([np.sin(0.5 * t + 6 * gen.random(n)), np.cos(0.4 * t + 6 * gen.random(n)), np.sin(0.3 * t + 6 * gen.random(n))], axis=-1) * 0.05
    size = np.minimum(gen.gamma(4, 0.0045, n), 0.030)
    mouth = V([0.65 + CLOSER, -0.25, 0.65])
    throat_ = np.linalg.norm(home - THROAT, axis=1) < 0.95  # none of it sits in the horn
    home[throat_, 0] -= 1.1
    here = home + drift + gen.standard_normal((n, 3)) * 0.05 * p["shake"]
    if t > found - 1.2:  # they gather on rings around the horn, as sand does on a singing plate
        k = min(1.0, max(0.0, (t - found + 1.0) / 1.6))
        k = k * k * (3 - 2 * k)
        way = home - mouth
        d = np.linalg.norm(way, axis=1, keepdims=True)
        ring = np.maximum(np.round(d / 0.42) * 0.42, 0.84) + 0.02
        here = here + (mouth + way / d * ring - here) * k * 0.92
    here = here + (mouth - here) * 0.42 * p["draw"] * np.exp(-np.linalg.norm(home - mouth, axis=1, keepdims=True) / 1.6)  # drawn in with its breath
    if t > bloom:
        u = t - bloom
        way = here - mouth
        way = way / np.linalg.norm(way, axis=1, keepdims=True)
        go = (1 - math.exp(-2.6 * u)) * (1.3 + 1.2 * gen.random((n, 1)))
        here = here + way * go + V([0, 0, 0.35]) * u * 0.5
        size = size * (1 + 1.6 * min(1.0, u * 2.5))
    here = clear(p, aside(t, here))
    names = ["box2", "trim", "clip", "box", "pale"]
    for k in range(n):
        s.put(f"dust{k}", kit.ball(here[k], size[k], None, 12, 18), names[k % 5], 420 if size[k] > 0.02 else 90, 0.22 * size[k])


def light(p: dict[str, float]) -> None:
    def lamp(name: str, kind: str, power: float, colour: str, where: tuple[float, float, float], to: tuple[float, float, float], size: float) -> None:
        d = bpy.data.lights.new(name, kind)
        d.energy, d.color = power, linear(colour)
        if kind == "AREA":
            d.shape, d.size = "DISK", size
        if kind == "SUN":
            d.angle = size
        ob = bpy.data.objects.new(name, d)
        way = V(to) - V(where)
        ob.location = where
        ob.rotation_euler = towards(way)
        bpy.context.collection.objects.link(ob)

    sun = p["sun"]
    flicker = 1 + 0.012 * math.sin(97.0 * p["t"])
    lamp("rain", "AREA", (760 - 480 * sun) * flicker, "#c9dcec", (-3.4, -3.0, 3.0), (-0.2, 0, 0.1), 2.4)
    lamp("fill", "AREA", 150 - 70 * sun, "#c7c4e8" if sun < 0.5 else "#ffeef0", (2.8, -3.8, 1.2), (0, 0, -0.2), 3.0)
    lamp("face", "AREA", 95 * sun, "#fff1e2", (-1.6, -4.6, 1.5), (-1.0, 0, 0.7), 1.6)  # she is what you look at
    lamp("back", "AREA", 210 - 40 * sun, "#d6e6ff" if sun < 0.3 else "#fff0d8", (1.4, 1.7, 2.6), (-0.8, 0, 0.3), 1.2)
    lamp("sun", "SUN", 2.0 * sun, "#ffe6c4", (-3.4, -2.0, 3.1), (0.2, 0.3, -0.3), 0.05)
    if 0 < p["given"] and p["t"] < story.BLOOM + 0.6:  # what she holds shines up at her
        lamp("gift", "AREA", 7.5 * p["given"] * (1 - story.ease((p["t"] - story.BLOOM + 0.3) / 0.8)), "#ffc27a", (-0.98 + p["x"], -1.15, 0.10), (-0.98 + p["x"], -0.2, 0.75), 0.5)
    w = bpy.data.worlds.new("air")
    bpy.context.scene.world = w
    w.use_nodes = True
    back = w.node_tree.nodes["Background"]
    cold, warm = linear("#6f8496"), linear("#eee6ea")
    back.inputs[0].default_value = (*(cold[i] + (warm[i] - cold[i]) * sun for i in range(3)), 1)
    back.inputs[1].default_value = 0.75 - 0.27 * sun


# (seconds, where the eye is, where it looks: across and up). One take, from the whole room into the horn.
EYE = [
    (0.0, (0.30, -9.60, 1.05), (0.28, 0.10)), (0.9, (0.29, -9.30, 0.98), (0.27, 0.12)), (4.3, (0.00, -5.60, 0.44), (0.00, 0.35)), (8.1, (-0.04, -5.40, 0.44), (-0.04, 0.38)),
    (11.7, (-0.08, -5.20, 0.44), (-0.08, 0.40)), (14.3, (-0.16, -4.90, 0.44), (-0.16, 0.45)), (15.6, (-0.12, -4.86, 0.44), (-0.12, 0.47)), (17.1, (-0.02, -5.00, 0.44), (-0.02, 0.47)),
    (18.4, (-0.08, -5.05, 0.44), (-0.08, 0.43)), (19.2, (-0.05, -5.75, 0.47), (-0.05, 0.56)), (20.1, (0.02, -6.35, 0.49), (0.02, 0.62)), (20.9, (0.12, -6.95, 0.50), (0.12, 0.62)), (21.9, (0.22, -7.25, 0.48), (0.22, 0.52)),
    (24.3, (0.20, -6.95, 0.42), (0.20, 0.46)), (26.3, (0.26, -6.60, 0.38), (0.26, 0.44)), (27.8, (0.56, -6.10, 0.36), (0.58, 0.46)),
]  # fmt: skip


if TALL:
    EYE = [
        (0.0, (0.00, -9.80, 1.70), (0.00, 1.20)), (0.9, (0.00, -9.50, 1.60), (0.00, 1.16)), (4.3, (-0.04, -7.50, 0.98), (-0.04, 0.92)), (8.1, (-0.05, -7.35, 0.96), (-0.05, 0.90)),
        (11.7, (-0.07, -7.20, 0.94), (-0.07, 0.88)), (14.3, (-0.10, -6.90, 0.90), (-0.10, 0.84)), (15.6, (-0.10, -6.88, 0.90), (-0.10, 0.84)), (17.1, (-0.09, -6.95, 0.92), (-0.09, 0.86)),
        (18.4, (-0.10, -6.95, 0.92), (-0.10, 0.86)), (19.2, (-0.09, -7.35, 1.00), (-0.11, 0.98)), (20.1, (-0.06, -7.90, 1.12), (-0.06, 1.24)), (20.9, (-0.03, -8.70, 1.25), (-0.03, 1.50)), (21.9, (0.00, -9.10, 1.30), (0.00, 1.56)),
        (24.3, (-0.02, -8.90, 1.25), (-0.02, 1.50)), (26.3, (0.02, -8.60, 1.10), (0.02, 1.38)), (27.8, (0.26, -7.30, 0.70), (0.28, 0.86)),
    ]  # fmt: skip


def smooth(xs: list[float], ys: np.ndarray, x: float) -> np.ndarray:
    """Through every point without overshooting any (Fritsch and Carlson)."""
    xs_, h = V(xs), np.diff(V(xs))
    d = np.diff(ys, axis=0) / h[:, None]
    m = np.zeros_like(ys)
    same = d[:-1] * d[1:] > 0
    w = V([(2 * h[1:] + h[:-1]), (h[1:] + 2 * h[:-1])])[..., None]
    with np.errstate(divide="ignore", invalid="ignore"):
        m[1:-1] = np.where(same, (w[0] + w[1]) / (w[0] / d[:-1] + w[1] / d[1:]), 0)
    i = int(np.clip(np.searchsorted(xs_, x) - 1, 0, len(h) - 1))
    u = float(np.clip((x - xs_[i]) / h[i], 0, 1))
    return (2 * u**3 - 3 * u**2 + 1) * ys[i] + (u**3 - 2 * u**2 + u) * h[i] * m[i] + (3 * u**2 - 2 * u**3) * ys[i + 1] + (u**3 - u**2) * h[i] * m[i + 1]


def seen_from(t: float) -> tuple[np.ndarray, np.ndarray]:
    """Where the eye is at this moment, and what it looks at. At the end it stands straight before the horn, whose middle is a little above the picture's."""
    front = THROAT + to_us()[:, 2] * BACK
    last = front + V([0, -FAR, -0.03 * FAR * 0.9 * (16 / 9 if TALL else 9 / 16) / (16 / 9 if TALL else 1)])
    points = [(at_, *eye, look[0], look[1]) for at_, eye, look in EYE] + [(story.JOIN, *last, last[0], last[2])]
    x, y, z, across, up = smooth([q[0] for q in points], V([q[1:] for q in points]), t)
    return V([x, y, z]), V([across, max(0.0, y + 1.0), up])


def camera(t: float) -> None:
    c = bpy.data.cameras.new("eye")
    c.lens, c.sensor_width, c.sensor_fit = 40 * (16 / 9 if TALL else 1), 36, "HORIZONTAL"
    ob = bpy.data.objects.new("eye", c)
    where, to = seen_from(t)
    ob.location, ob.rotation_euler = where, towards(to - where)
    into = story.ease((t - story.LAST + 0.3) / 0.9)
    c.dof.use_dof = True
    c.dof.focus_distance = (1 - into) * float(np.linalg.norm(V([-0.9, -0.45, 0.4]) - where)) + into * FAR
    c.dof.aperture_fstop = (1.1 + 0.5 * max(0.0, -where[1] - (6.6 if TALL else 5.2)) + 14 * into) * (16 / 9 if TALL else 1)
    bpy.context.collection.objects.link(ob)
    bpy.context.scene.camera = ob


def staged(p: dict[str, float]) -> dict[str, float]:
    """She stops beside the horn wherever it stands. Standing up the picture has no room for her to kneel further off."""
    aside_ = 0.35 if TALL and p["t"] < story.BLOOM + 0.4 else 1.0
    return p | {"x": p["x"] * aside_ + CLOSER * story.ease((p["t"] - story.BLOOM - 6.0) / 0.9)}


def build(t: float, fuzz: bool) -> None:
    hers = math.floor(t * TWOS + 1e-6) / TWOS
    p, q = (staged(story.pose(x)) for x in (t, hers))
    s = Set(np.random.default_rng(int(hers * TWOS)), fuzz)
    s.wake = p["wake"]
    s.given, s.gift = p["given"] if t < story.BLOOM + 2.2 else 0.0, V([-0.98 + p["x"], -0.55, 0.02])
    place(s, p)
    gramophone(s, p)
    hanging(s, t)
    meadow(s, t)
    thrown(s, t)
    threads(s, p, q)
    gift(s, p, girl(s, q))
    s.grow()
    light(p)
    camera(t)


if __name__ == "__main__":
    run(build, FPS, "Khronos PBR Neutral", "None")
