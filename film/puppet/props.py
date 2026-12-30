"""The things that hang in Svara's room, drawn once as light and shade, with no colour in them.

    blender -b --factory-startup -P film/puppet/props.py -- OUT --size 512x512 --samples 96 [--only drums]

Each picture carries three lights instead of a colour: red is how lit the first wool is, green the second, blue the pale
one. The page adds the three up in the colours of the day (src/room), so one picture serves every accent, and where two
wools lie over each other the mix is right. Shine is in all three, so it stays white. Alpha is the shape.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import things
from blend import towards
from things import DARK, PALE, A, B, lathe

V = np.array
gen = np.random.default_rng(5)
PAINT = {A: (0.80, 0, 0), B: (0, 0.80, 0), DARK: (0.012, 0.005, 0.016), PALE: (0, 0, 0.80)}


def material(paint: str, felt: bool = True) -> bpy.types.Material:
    name = f"{paint}{felt}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]
    where = nodes.new("ShaderNodeTexCoord")
    clump = nodes.new("ShaderNodeTexNoise")
    clump.inputs["Scale"].default_value, clump.inputs["Detail"].default_value = 14, 6
    links.new(where.outputs["Object"], clump.inputs["Vector"])
    vary = nodes.new("ShaderNodeHueSaturation")
    vary.inputs["Color"].default_value = (*PAINT[paint], 1)
    span = nodes.new("ShaderNodeMapRange")
    span.inputs["To Min"].default_value, span.inputs["To Max"].default_value = (0.74, 1.26) if felt else (0.95, 1.05)
    links.new(clump.outputs[0], span.inputs["Value"])
    links.new(span.outputs[0], vary.inputs["Value"])
    links.new(vary.outputs[0], b.inputs["Base Color"])
    if felt:
        fibre = nodes.new("ShaderNodeTexNoise")
        fibre.inputs["Scale"].default_value, fibre.inputs["Detail"].default_value, fibre.inputs["Distortion"].default_value = 85, 3, 1.6
        links.new(where.outputs["Object"], fibre.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.6, 0.02
        links.new(fibre.outputs[0], bump.inputs["Height"])
        links.new(bump.outputs[0], b.inputs["Normal"])
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.95, 0.12
        b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = 0.35, 0.45
    else:
        b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0.35, 0.7, 0.12
    return m


coats: dict[str, list[tuple[np.ndarray, np.ndarray, float]]] = {}


def put(shape: kit.Shape, paint: str, hairs: int = 0, long: float = 0.035, felt: bool = True, bare: Callable[[np.ndarray], np.ndarray] | None = None) -> None:
    p, f = shape
    me = bpy.data.meshes.new("part")
    me.from_pydata(p.tolist(), [], f.tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    me.materials.append(material(paint, felt))
    bpy.context.collection.objects.link(bpy.data.objects.new("part", me))
    if hairs:
        roots, out = kit.scatter(shape, hairs, gen)
        some = np.ones(len(roots), bool) if bare is None else ~bare(roots)
        coats.setdefault(paint, []).append((roots[some], out[some], long))


def grow() -> None:
    for paint, parts in coats.items():
        roots, out = (np.concatenate([c[k] for c in parts]) for k in (0, 1))
        long = np.concatenate([np.full(len(c[0]), c[2]) for c in parts])
        n = len(roots)
        wild = gen.standard_normal((2, n, 3))
        far = (long * np.clip(gen.gamma(3.0, 0.27, n), 0.2, 1.8))[:, None]
        a = out * 0.55 + wild[0] * 0.55
        pts = np.stack([roots, roots + a * far * 0.5, roots + (a + wild[1] * 0.7) * far], axis=1).astype(np.float32)
        hair = bpy.data.hair_curves.new("coat")
        hair.add_curves([3] * n)
        hair.position_data.foreach_set("vector", pts.ravel())
        radius = hair.attributes.get("radius") or hair.attributes.new("radius", "FLOAT", "POINT")
        radius.data.foreach_set("value", np.tile(np.array([0.0026, 0.0021, 0.0007], np.float32), n))
        hair.materials.append(material(paint))
        bpy.context.collection.objects.link(bpy.data.objects.new("coat", hair))
    coats.clear()


def stand() -> None:
    """The gramophone's box with a record on it, seen a little from above. The horn that lives in the page grows out of its back."""
    lean = kit.turn(0.42, 0, 0)

    def slab(w: float, d: float, h0: float, h1: float, soft: float) -> kit.Shape:
        q = np.linspace(0, 2 * np.pi, 200, endpoint=False)
        x, y = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** 0.22, np.sign(np.sin(q)) * np.abs(np.sin(q)) ** 0.22
        rows = [(0.02, h0), (1, h0), (1, h1 - soft), (1 - soft * 0.35, h1 - soft * 0.3), (1 - soft, h1), (0.02, h1)]
        p = np.concatenate([np.stack([(w - 1 + k) * x, (d - 1 + k) * y, np.full(200, z)], axis=-1) if k > 0.5 else np.stack([k * x, k * y, np.full(200, z)], axis=-1) for k, z in rows])
        return p @ lean.T, kit.grid(len(rows), 200)

    put(slab(0.98, 0.72, -1.3, 0.0, 0.10), A, 60000, 0.026)
    put(slab(1.01, 0.75, -0.20, -0.10, 0.04), B, 14000, 0.018)
    prof = [(0.001, 0.075)] + [(0.24 + 0.40 * k / 49, 0.075 + 0.004 * (k % 2) * (0 if k % 12 == 0 else 1)) for k in range(50)] + [(0.655, 0.06), (0.655, 0.035), (0.64, 0.02)]
    a = np.linspace(0, 2 * np.pi, 220, endpoint=False)
    rows = [np.stack([q * np.cos(a), q * np.sin(a), np.full(220, h)], axis=-1) for q, h in prof]
    put((np.concatenate(rows) @ lean.T, kit.grid(len(rows), 220)), DARK, felt=False)
    put(lathe([(0.001, 0.090), (0.19, 0.088), (0.215, 0.076)], lean, V([0, 0, 0]), n=12), B, 5000, 0.012)
    put(lathe([(0.001, 0.120), (0.022, 0.118), (0.028, 0.09)], lean, V([0, 0, 0]), n=8), PALE, felt=False)


def lacquer() -> None:
    """A ball of the horn's paint: how it looks from every side, for the horn that lives in the page (a matcap)."""
    put(kit.ball(V([0, 0, 0]), 1.0, None, 120, 180), A, felt=False)


WOOLLEN = {"drums": 2.35, "tanpura": 2.75, "record": 2.35, "cassette": 2.35, "bells": 2.35, "strip": 2.62, "bead": 2.2, "dayan": 2.5, "bayan": 2.5, "close": 4.7, "tape": 2.35, "wound": 2.1, "hub": 2.1}
TWICE = ("close",)  # as high as two pictures
TURNS = ("wound", "hub")  # they turn in the page, so their light may not come from one side
PROPS = {name: (partial(getattr(things, name), put), wide) for name, wide in WOOLLEN.items()} | {"stand": (stand, 2.35), "lacquer": (lacquer, 2.0)}


def lamp(power: float, where: tuple[float, float, float], size: float) -> None:
    d = bpy.data.lights.new("lamp", "AREA")
    d.energy, d.shape, d.size = power, "DISK", size
    ob = bpy.data.objects.new("lamp", d)
    ob.location, ob.rotation_euler = where, towards(-V(where))
    bpy.context.collection.objects.link(ob)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("--size", default="512x512")
    a.add_argument("--samples", type=int, default=64)
    a.add_argument("--only", nargs="*")
    o = a.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = Path(o.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for name, (build, wide) in PROPS.items():
        if o.only and name not in o.only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        cy = scene.cycles
        cy.samples, cy.use_denoising, cy.film_exposure = o.samples, True, 1.0
        cy.max_bounces, cy.diffuse_bounces = 6, 4
        scene.render.film_transparent = True
        scene.render.resolution_x, scene.render.resolution_y = (int(v) for v in o.size.split("x"))
        scene.render.resolution_y *= 1 + (name in TWICE)
        scene.view_settings.view_transform = "Standard"
        scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
        scene.render.filepath = str(out / f"{name}.png")
        build()
        grow()
        for power, where, size in ((420, (0, -6.5, 0), 5.0),) if name in TURNS else ((430, (-3.4, -4.2, 4.2), 2.2), (110, (3.8, -3.6, -0.6), 3.0), (170, (1.6, 3.2, 3.2), 1.4)):
            lamp(power, where, size)
        w = bpy.data.worlds.new("air")
        scene.world = w
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
        w.node_tree.nodes["Background"].inputs[1].default_value = 0.30
        c = bpy.data.cameras.new("eye")
        c.type, c.ortho_scale = "ORTHO", wide
        ob = bpy.data.objects.new("eye", c)
        ob.location, ob.rotation_euler = (0, -8, 0), towards(V([0, 1, 0]))
        bpy.context.collection.objects.link(ob)
        scene.camera = ob
        bpy.ops.render.render(write_still=True)
        print("drew", name, flush=True)


main()
