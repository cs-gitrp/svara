"""The girl as a puppet: wool felt, yarn hair, glass eyes, filmed the way stop-motion is, twelve pictures a second.

    blender -b --factory-startup -P film/puppet/scene.py -- OUT --frames 0:136 --size 1280x720 --samples 96 [--gpu] [--no-fuzz]

Every picture is made from nothing for its moment (acting.pose), so any frame can be made alone, on any machine. The
wool is resettled each time, as fingers do between two pictures: that little restlessness is what stop-motion looks like.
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
from kit import turn

V = np.array
TWOS = 12  # pictures a second


# awake colour, and what it sleeps in: the room is the grey of a rainy day; she never loses her own warmth, only some of its light
WOOL = {
    "skin": ("#c47546", "#a8745a"), "blush": ("#ea6a58", "#b26f66"), "hair": ("#23152f", "#241d30"), "hair2": ("#43265a", "#332a44"),
    "frock": ("#f9b41c", "#a9afb4"), "frock2": ("#ff7a3c", "#8d97a3"), "trim": ("#ff5d73", "#b98f93"), "lip": ("#a8383e", "#8e4a4c"),
    "mouth": ("#4a0f22", "#3c1a2a"), "tongue": ("#ff6f7d", "#c9707a"), "tooth": ("#fff4e2", "#e9e4dc"), "brow": ("#23152f", "#241d30"),
    "wall": ("#1f9e96", "#7e909c"), "floor": ("#f0705a", "#738390"), "table": ("#3d3a8c", "#46566a"), "box": ("#e8447a", "#7b8796"),
    "box2": ("#ffc93c", "#a7b1ba"), "curtain": ("#ffd9c7", "#bcc7ce"), "clip": ("#19c3b0", "#5fa39c"),
}  # fmt: skip


class Set:
    def __init__(self, gen: np.random.Generator, fuzz: bool) -> None:
        self.gen, self.fuzz = gen, fuzz
        self.mats: dict[str, bpy.types.Material] = {}
        self.wake = 0.0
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
        far.inputs[1].default_value = (0.75, -0.1, 0.55)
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
        front = self.wake * 5.4 - 0.4
        reach.inputs["From Min"].default_value = front + 0.75
        reach.inputs["From Max"].default_value = front - 0.15
        links.new(add.outputs[0], reach.inputs["Value"])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        links.new(reach.outputs[0], mix.inputs["Factor"])
        mix.inputs[6].default_value = (*asleep, 1)
        mix.inputs[7].default_value = (*awake, 1)
        # clumps of wool, a little lighter and darker
        clump = nodes.new("ShaderNodeTexNoise")
        clump.inputs["Scale"].default_value = 26
        clump.inputs["Detail"].default_value = 5
        links.new(where.outputs["Position"], clump.inputs["Vector"])
        vary = nodes.new("ShaderNodeHueSaturation")
        spread = nodes.new("ShaderNodeMapRange")
        spread.inputs["To Min"].default_value, spread.inputs["To Max"].default_value = 0.72, 1.28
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
            bpy.context.collection.objects.link(bpy.data.objects.new(f"coat {mat}", hair))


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


def girl(s: Set, p: dict[str, float]) -> None:
    t = p["t"]
    gen = np.random.default_rng(int(t * TWOS) + 50)
    tremble = 0.018 * p["shake"]
    base = V([-0.98, 0.0, -1.18])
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
    r = 0.155 + 0.17 * np.clip(down / 0.32, 0, 1) ** 0.8 + 0.36 * down**1.9 * (1 + 0.28 * max(0.0, p["lift"] * 2.4)) + 0.055 * down**1.6 * fold
    line = spine[::-1]
    swing = V([-1.1 * p["swing"], 0, 0])
    ring = np.stack([r * np.cos(a)[None], 0.82 * r * np.sin(a)[None], np.zeros((m, n))], axis=-1)
    frock = line[:, None, :] + ring + (down[..., None] ** 2) * swing
    frock[..., 2] -= 0.10 * down**2.2 + 0.02 * down * fold
    s.put("frock", (frock.reshape(-1, 3), kit.grid(m, n)), "frock", 60000, 0.020)
    hem = frock[-1]
    s.put("hem", kit.tube(np.vstack([hem, hem[:2]]), 0.022, 10, caps=False), "trim", 5000, 0.022)
    collar = [spine[-2] + V([0.165 * math.cos(b), 0.15 * math.sin(b) - 0.01, 0.01 - 0.02 * math.sin(b)]) for b in np.linspace(0, 2 * math.pi, 40)]
    s.put("collar", kit.tube(V(collar), 0.030, 12, caps=False), "trim", 3000, 0.022)
    for k in range(3):
        c = kit.smooth_line(V([hip, chest, neck]), 60)[52 - 9 * k]
        s.put(f"button{k}", kit.ball(c + V([0.03, -0.17 - 0.052 * k, 0]), V([0.032, 0.018, 0.032]), rows=10, around=16), s.plain("button", "#ff5d73", 0.25, coat=0.5))

    # the head
    shrug = p["shrug"]
    look = turn(0, 0, p["turn"] * 0.95) @ turn(0, 0.42 * p["tilt"] + tremble * 1.1, 0) @ turn(-0.62 * p["nod"], 0, 0)
    centre = neck + V([0.0, 0.0, 0.10 - 0.035 * shrug]) + look @ V([0, -0.045, 0.43])
    s.put("neck", kit.tube(V([spine[-3], neck + V([0, 0, 0.04]), centre - look @ V([0, 0, 0.36])]), 0.115, 16), "skin", 1500, 0.02)

    def put(name: str, shape: kit.Shape, mat: str | bpy.types.Material, hairs: int = 0, long: float = 0.02) -> None:
        s.put(name, (shape[0] @ look.T + centre, shape[1]), mat, hairs, long)

    put("head", kit.ball(V([0, 0, 0]), 1, rows=56, around=84, shape=head_shape), "skin", 60000, 0.010)
    for side in (-1, 1):
        ear = turn(0, 0, side * 0.35)
        put(f"ear{side}", kit.ball(V([side * 0.60, 0.03, -0.075]), V([0.075, 0.055, 0.115]), ear, 16, 24), "skin", 1200)
        put(f"earin{side}", kit.ball(V([side * 0.622, -0.012, -0.075]), V([0.042, 0.032, 0.07]), ear, 12, 18), "blush", 300, 0.012)
        b = np.linspace(0, 2 * np.pi, 36, endpoint=False)
        puffed = 1 + 0.10 * p["puff"]
        put(f"cheek{side}", patch(side * 0.80 + 0.21 * puffed * np.cos(b), -0.33 + 0.155 * puffed * np.sin(b), -0.006, 0.014), "blush", 7000, 0.011)
    put("nose", kit.ball(at(0, -0.17, 0.018), V([0.052, 0.045, 0.042]), None, 14, 20), "skin", 1400, 0.008)

    # eyes: glass beads when open, a line of wool when shut
    opened = min(1.0, p["eyes"])
    wide = 1 + 0.18 * max(0.0, p["eyes"] - 1) / 0.15
    bead = s.plain("bead", "#120a18", 0.04, coat=1.0)
    for side in (-1, 1):
        ea, ee = side * 0.40, -0.045
        if opened > 0.12:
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
    away = look.T @ V([-0.9 * p["swing"], 0.0, -0.10 - 0.55 * p["lift"]])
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
            pts = pts + loose * away * (0.8 + 0.5 * rough.random())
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
    for side, (hx, hy, spread) in {1: (p["hand_x"], p["hand_y"], p["hand"]), -1: (p["other_x"], p["other_y"], max(0.25, min(1.0, p["other_y"] + 0.3)))}.items():
        shoulder = chest_ + V([side * 0.205, -0.03, -0.035 + 0.075 * shrug])
        front = -0.36 if abs(hx) < 0.6 else -0.20
        hand = shoulder + V([side * (0.12 if side == 1 else 0.06) + hx * 0.92, front - 0.05 * spread, hy * 0.68 + tremble * (1.5 if side == 1 else 0.6)])
        far = hand - shoulder
        if np.linalg.norm(far) > 0.80:
            hand = shoulder + far / np.linalg.norm(far) * 0.80
        bend = kit.elbow(shoulder, hand, 0.42, 0.42, V([side * 0.7, 0.10, -0.9]))
        arm = kit.smooth_line(V([shoulder, (shoulder + bend) / 2 + V([side * 0.012, 0, -0.01]), bend, (bend + hand) / 2, hand]), 24)
        s.put(f"arm{side}", kit.tube(arm, np.linspace(0.080, 0.056, 24), 16), "skin", 9000, 0.010)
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
        palm_n = np.cross(across, way)
        palm = hand + way * 0.050
        rot = np.stack([across, palm_n, way], axis=1)
        s.put(f"palm{side}", kit.ball(palm, V([0.070, 0.040, 0.078]), rot, 16, 24), "skin", 2600, 0.009)
        for q in range(4):
            fan = (q - 1.5) * (0.13 + 0.20 * spread)
            curl = (1 - spread) * 1.5
            root = palm + across * (q - 1.5) * 0.036 + way * 0.052
            d1 = way * math.cos(fan) + across * math.sin(fan)
            d2 = d1 * math.cos(curl) - palm_n * math.sin(curl) * -1
            size = (0.92, 1.05, 1.0, 0.80)[q]
            tip = root + d1 * 0.040 * size + d2 * 0.040 * size
            s.put(f"finger{side}{q}", kit.tube(kit.smooth_line(V([root, root + d1 * 0.040 * size, tip]), 8), 0.0215, 10), "skin", 600, 0.008)
        thumb = palm - across * side * 0.055
        s.put(f"thumb{side}", kit.tube(V([thumb, thumb - across * side * 0.038 + way * 0.030, thumb - across * side * 0.050 + way * 0.068]), 0.0225, 10), "skin", 600, 0.008)


def lacquer(s: Set, inside: bool) -> bpy.types.Material:
    """The horn is painted metal, not brass: coral inside, a deep plum outside, and it wakes first."""
    name = "horn in" if inside else "horn out"
    if name in s.mats:
        return s.mats[name]
    m = s.plain(name, "#ff5a4e" if inside else "#a62b6d", 0.28, coat=0.6)
    b = m.node_tree.nodes["Principled BSDF"]
    awake, asleep = linear("#ff5a4e" if inside else "#a62b6d"), linear("#8d8f9b" if inside else "#5b6478")
    k = min(1.0, 0.22 + 1.9 * s.wake)
    b.inputs["Base Color"].default_value = (*(asleep[i] + (awake[i] - asleep[i]) * k for i in range(3)), 1)
    return m


def gramophone(s: Set, p: dict[str, float]) -> None:
    base = V([1.12, 0.25, -1.18])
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

    # the neck and the horn: it listens, so it can turn its head
    bow = 0.10 * p["horn"] + 0.012 * p["shake"]
    face = turn(0, -0.98 + 0.20 * bow * 4, 0) @ turn(0.62, 0, 0)  # opens to the left, towards her, and a little to us
    face = turn(0, 0, 0.30 * bow * 4) @ face
    throat = base + V([0.44, 0.10, 1.30])
    neck = kit.smooth_line(V([base + V([0.42, 0.20, 0.58]), base + V([0.60, 0.20, 0.86]), base + V([0.62, 0.16, 1.16]), throat, throat + face @ V([0, 0, 0.12])]), 40)
    s.put("neck pipe", kit.tube(neck, np.linspace(0.045, 0.062, 40), 18), lacquer(s, False))
    pulse = 1 + 0.030 * p["loud"] * (1.0 if p["t"] > acting.BLOOM else 0.35) + 0.010 * p["shake"]
    pts, f = kit.horn(mouth=1.02 * pulse, long=1.12)
    n = kit.normals((pts, f))
    outside = (pts + n * -0.012) @ face.T + throat
    s.put("horn inside", (pts @ face.T + throat, f), lacquer(s, True))
    s.put("horn outside", (outside, f[:, ::-1]), lacquer(s, False))
    rim = pts.reshape(60, 216, 3)[-1] @ face.T + throat
    s.put("rim", kit.tube(np.vstack([rim, rim[:2]]), 0.017, 10, caps=False), s.plain("rim", "#ffd45e" if s.wake > 0.4 else "#b8bec6", 0.3, coat=0.5))


def place(s: Set, p: dict[str, float]) -> None:
    # a wall of felt that turns into the floor without a corner
    x = np.linspace(-6, 6, 60)
    prof = [(-4.0, -1.20), (0.6, -1.20), (1.3, -1.19), (1.75, -1.10), (2.0, -0.85), (2.1, -0.4), (2.12, 1.0), (2.12, 5.0)]
    line = kit.smooth_line(V([(0, y, z) for y, z in prof]), 40)
    pts = (line[:, None, :] + np.stack([x, 0 * x, 0 * x], axis=-1)[None]).reshape(-1, 3)
    s.put("wall", (pts, kit.grid(40, 60, closed=False)), "wall")
    # wool dust in the light: shaken by the beats, still when she has the note, thrown when she sings
    gen = np.random.default_rng(4)
    t, bloom, found = p["t"], acting.BLOOM, acting.FOUND
    n = 110
    home = np.stack([gen.uniform(-2.3, 2.3, n), gen.uniform(-1.0, 1.2, n), gen.uniform(-0.9, 1.5, n)], axis=-1)
    drift = np.stack([np.sin(0.5 * t + 6 * gen.random(n)), np.cos(0.4 * t + 6 * gen.random(n)), np.sin(0.3 * t + 6 * gen.random(n))], axis=-1) * 0.05
    size = gen.gamma(4, 0.0045, n)
    mouth = V([0.35, -0.25, 0.65])
    here = home + drift + gen.standard_normal((n, 3)) * 0.05 * p["shake"]
    if t > found - 1.2:  # they gather on rings around the horn, as sand does on a singing plate
        k = min(1.0, max(0.0, (t - found + 1.0) / 1.6))
        k = k * k * (3 - 2 * k)
        way = home - mouth
        d = np.linalg.norm(way, axis=1, keepdims=True)
        ring = np.round(d / 0.42) * 0.42 + 0.02
        here = here + (mouth + way / d * ring - here) * k * 0.92
    if t > bloom:
        u = t - bloom
        way = here - mouth
        way = way / np.linalg.norm(way, axis=1, keepdims=True)
        go = (1 - math.exp(-2.6 * u)) * (1.3 + 1.2 * gen.random((n, 1)))
        here = here + way * go + V([0, 0, 0.35]) * u * 0.5
        size = size * (1 + 1.6 * min(1.0, u * 2.5))
    names = ["box2", "trim", "clip", "frock2", "curtain"]
    for k in range(n):
        s.put(f"dust{k}", kit.ball(here[k], size[k], None, 8, 12), names[k % 5], 160 if size[k] > 0.02 else 60, 0.35 * size[k])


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
    lamp("rain", "AREA", (760 - 300 * sun) * flicker, "#c9dcec", (-3.4, -3.0, 3.0), (-0.2, 0, 0.1), 2.4)
    lamp("fill", "AREA", 150 + 90 * sun, "#c7c4e8" if sun < 0.5 else "#ffd9d0", (2.8, -3.8, 1.2), (0, 0, -0.2), 3.0)
    lamp("back", "AREA", 210 + 120 * sun, "#d6e6ff" if sun < 0.3 else "#ffe2b0", (1.4, 1.7, 2.6), (-0.8, 0, 0.3), 1.2)
    lamp("sun", "SUN", 5.2 * sun, "#ffd08a", (-3.4, -2.0, 3.1), (0.2, 0.3, -0.3), 0.05)
    w = bpy.data.worlds.new("air")
    bpy.context.scene.world = w
    w.use_nodes = True
    back = w.node_tree.nodes["Background"]
    cold, warm = linear("#6f8496"), linear("#f2c7a8")
    back.inputs[0].default_value = (*(cold[i] + (warm[i] - cold[i]) * sun for i in range(3)), 1)
    back.inputs[1].default_value = 0.75 + 0.35 * sun


def camera(p: dict[str, float]) -> None:
    c = bpy.data.cameras.new("eye")
    c.lens = 40
    c.sensor_width = 36
    ob = bpy.data.objects.new("eye", c)
    near = acting.ease((p["t"] - 3.2) / 4.0)  # it creeps closer while she looks for the note, and lets go at the bloom
    back = acting.ease((p["t"] - acting.BLOOM) / 0.9)
    where = V([-0.02 - 0.10 * near + 0.10 * back, -5.15 + 0.34 * near - 0.42 * back, 0.42])
    to = V([-0.02 - 0.10 * near + 0.10 * back, 0, 0.33 + 0.07 * near])
    ob.location = where
    ob.rotation_euler = towards(to - where)
    c.dof.use_dof = True
    c.dof.focus_distance = float(np.linalg.norm(V([-0.9, -0.45, 0.4]) - where))
    c.dof.aperture_fstop = 1.1
    bpy.context.collection.objects.link(ob)
    bpy.context.scene.camera = ob


def build(t: float, fuzz: bool) -> None:
    p = acting.pose(t)
    s = Set(np.random.default_rng(int(t * TWOS)), fuzz)
    s.wake = p["wake"]
    place(s, p)
    girl(s, p)
    gramophone(s, p)
    s.grow()
    light(p)
    camera(p)


run(build, TWOS)
