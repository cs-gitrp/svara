"""The girl of the film, taken apart, so that the page can move her itself: she answers to what is heard, and no clip can do that.

    blender -b --factory-startup -P film/puppet/live.py -- OUT --part 0:20 --samples 64 [--only 'head-31.*'] [--dense 320]

Her head is drawn in 21 directions, and for each of them five more pairs of eyes and five more mouths, as puppets have boxes of
faces. Her arms are drawn one by one in the places the page needs: on the box, following a note, clapping a taal. Skin and hair
keep their own colours. What she wears is drawn like the props, as light without colour (props.py), so it takes the room's.
Everything is seen by the same eye, so a picture's place is known without asking: OUT/<name>.json has it, in units.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from zlib import crc32

import bpy
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import kit
import scene
from blend import towards
from kit import turn

V = np.array
YAWS = [-0.75, -0.50, -0.25, 0.0, 0.25, 0.50, 0.75]  # of the head, in radians: to our left, to our right
PITCHES = [-0.28, 0.0, 0.28]  # down, level, up
LEFT, RIGHT, LOW, HIGH = -1.3, 1.3, -1.1, 1.7  # what the eye sees, in units: she kneels at -0.98, her neck begins near 0.2

REST = {
    "rise": 0.6, "lean": 0.0, "nod": 0.0, "turn": 0.0, "tilt": 0.0, "shrug": 0.05, "eyes": 0.95, "squeeze": 0.0, "brow": 0.35, "worry": 0.10, "smile": 0.55, "wide": 0.5, "gape": 0.0,
    "hand_x": 0.08, "hand_y": -0.70, "hand": 0.15, "other_x": -0.147, "other_y": -0.70, "other": 0.15, "puff": 0.0, "stand": 0.0, "whirl": 0.0, "fling": 0.0, "swing": 0.0, "lift": 0.0,
    "spin": 0.0, "shake": 0.0, "sing": 0.0, "loud": 0.0, "breath": 0.5, "jump": 0.0, "x": 0.98, "t": 0.0,
}  # fmt: skip
EYES = {
    "shut": {"eyes": 0.0, "smile": 0.2, "brow": 0.45}, "glad": {"eyes": 0.0, "smile": 1.0, "brow": 0.75}, "wide": {"eyes": 1.12, "brow": 1.0, "worry": 0.0},
    "unsure": {"eyes": 0.85, "brow": 0.30, "worry": 1.0}, "tight": {"eyes": 0.0, "squeeze": 1.0, "brow": -0.2, "worry": -0.5},
}  # fmt: skip
MOUTHS = {
    "hum": {"smile": 0.05, "wide": 0.25}, "oh": {"gape": 0.34, "smile": 0.0, "wide": 0.30}, "aa": {"gape": 0.80, "smile": 0.45, "wide": 0.70}, "grin": {"gape": 0.42, "smile": 1.0, "wide": 1.0},
    "wavy": {"smile": -0.6, "wide": 0.6},
}  # fmt: skip
LEFT_ARM = {  # her right one, on our left
    "rest": {}, **{f"note{k}": {"other_x": x, "other_y": y, "other": 0.7} for k, (x, y) in enumerate([(-0.20, -0.34), (-0.30, -0.12), (-0.36, 0.10), (-0.40, 0.32), (-0.42, 0.54), (-0.42, 0.76), (-0.38, 0.98), (-0.30, 1.20)])},
    "apart": {"other_x": -0.10, "other_y": -0.10, "other": 1.0, "other_roll": -1.15}, "near": {"other_x": 0.12, "other_y": -0.12, "other": 1.0, "other_roll": -1.15},
    "clap": {"other_x": 0.250, "other_y": -0.14, "other": 1.0, "other_roll": -1.15}, "out": {"other_x": -0.55, "other_y": 0.02, "other": 0.9}, "hello": {"other_x": -0.36, "other_y": 0.86, "other": 1.0},
}  # fmt: skip
RIGHT_ARM = {
    "rest": {}, "apart": {"hand_x": 0.03, "hand_y": -0.10, "hand": 1.0, "roll": 1.15}, "near": {"hand_x": -0.19, "hand_y": -0.12, "hand": 1.0, "roll": 1.15},
    "clap": {"hand_x": -0.315, "hand_y": -0.14, "hand": 1.0, "roll": 1.15}, "up": {"hand_x": 0.40, "hand_y": 1.02, "hand": 1.0}, "think": {"hand_x": -0.15, "hand_y": 0.12, "hand": 0.1},
    "out": {"hand_x": 0.50, "hand_y": 0.02, "hand": 0.9}, "ear": {"hand_x": 0.34, "hand_y": 0.72, "hand": 0.35},
}  # fmt: skip
WORN = {"frock": "#00e700", "trim": "#e70000", "skin": "#8c8c8c", "hair": "#262626", "hair2": "#303030", "blush": "#8c8c8c"}  # as light: 0.8 of green is the second wool, of red the first
OWN = scene.WOOL | {"clip": scene.WOOL["pale"]}  # in the film the room is teal and so is her clip; here the room can be any colour
RAISED = ("note2", "note3", "note4", "note5", "note6", "note7", "hello", "up", "ear", "think")  # arms beside her face: her hair keeps the light off them, and is not there


def owner(name: str, yaw: float) -> str:
    """Which piece of her something belongs to, when her head is turned by `yaw`."""
    if m := re.fullmatch(r"(arm|palm|finger|thumb|sleeve|cuff)(-1|1).*", name):
        return ("sleeve" if m[1] in ("sleeve", "cuff") else "arm") + (" left" if m[2] == "-1" else " right")
    if re.fullmatch(r"frock|hem|collar|button.*", name):
        return "frock"
    if m := re.fullmatch(r"lock(\d+)", name):  # what hangs at her back lies behind the frock
        k = int(m[1])
        round_ = (k + 0.5) / 46 if k < 46 else (k - 45) / 40  # scene.girl lays 46 locks from the back round to the back, and 40 over them
        away = abs((round_ - 0.5 + yaw / (2 * np.pi) + 0.5) % 1 - 0.5)  # from us, in turns
        return "back" if away > 0.29 else "head"
    return "neck" if name == "neck" else "none" if re.match(r"leg|boot|sock", name) else "head"


class Pieces(scene.Set):
    """A set that knows whose every object is, and settles each object's wool alike in every picture, so that faces can be swapped."""

    def __init__(self, yaw: float) -> None:
        super().__init__(np.random.default_rng(0), True)
        self.yaw = yaw
        self.wake = 1.0
        self.whose: dict[str, list[bpy.types.Object]] = {}
        self.coats: dict[str, dict[str, list[tuple[np.ndarray, np.ndarray, float]]]] = {}

    def put(self, name: str, shape: kit.Shape, mat: str | bpy.types.Material, hairs: int = 0, long: float = 0.035, smooth: bool = True) -> bpy.types.Object:
        who = owner(name, self.yaw)
        self.gen, self.coat = np.random.default_rng(crc32(name.encode())), self.coats.setdefault(who, {})
        ob = super().put(name, shape, mat, hairs, long, smooth)
        self.whose.setdefault(who, []).append(ob)
        return ob

    def grow(self) -> None:
        for who, coat in self.coats.items():
            for mat, parts in coat.items():
                before = set(bpy.context.collection.objects)
                self.gen, self.coat = np.random.default_rng(crc32(mat.encode())), {mat: parts}
                super().grow()
                self.whose[who] += set(bpy.context.collection.objects) - before


def middle(p: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """The middle of her head, and how it is turned: the same sums as in scene.girl."""
    look = turn(0, 0, p["turn"] * 0.95) @ turn(-0.62 * p["nod"], 0, 0)
    neck = V([0.0, -0.05, 0.34 * p["rise"] + 0.015 * p["breath"]])
    return neck + V([0, 0, 0.10 - 0.035 * p["shrug"]]) + look @ V([0, -0.045, 0.43]), look


def patch(p: dict[str, float], az: tuple[float, float], el: tuple[float, float]) -> list[float]:
    """Where a part of the face is on the picture: left, low, right, high."""
    centre, look = middle(p)
    a, e = (g.ravel() for g in np.meshgrid(np.linspace(*az, 25), np.linspace(*el, 15)))
    pts = scene.at(a, e, 0.03) @ look.T + centre
    return [float(pts[:, 0].min()) - 0.06, float(pts[:, 2].min()) - 0.05, float(pts[:, 0].max()) + 0.06, float(pts[:, 2].max()) + 0.05]


type Picture = tuple[dict[str, float], str, tuple[str, ...], tuple[str, ...], list[float], bool]


def pictures() -> dict[str, Picture]:
    """Name, and: her pose, what is drawn, what it is cut by, what isn't there at all, the piece of the picture, and whether it is worn."""
    out: dict[str, Picture] = {}
    bare = ("arm left", "arm right", "sleeve left", "sleeve right")
    for i, yaw in enumerate(YAWS):
        for k, pitch in enumerate(PITCHES):
            p = REST | {"turn": yaw / 0.95, "nod": pitch / 0.62}
            out[f"head-{i}{k}"] = (p, "head", (), (), [-1.05, -0.35, 1.05, 1.62], False)
            out[f"back-{i}{k}"] = (p, "back", (), (), [-1.05, -0.45, 1.05, 1.62], False)
            for name, face in EYES.items():
                out[f"eyes-{i}{k}-{name}"] = (p | face, "head", (), (), patch(p, (-0.78, 0.78), (-0.24, 0.62)), False)
            for name, face in MOUTHS.items():
                out[f"mouth-{i}{k}-{name}"] = (p | face, "head", (), (), patch(p, (-0.42, 0.42), (-0.86, -0.27)), False)
    out["neck"] = (REST, "neck", (), (*bare, "head", "back"), [-0.3, -0.2, 0.3, 0.7], False)
    out["frock"] = (REST, "frock", ("neck",), bare, [-0.8, -1.1, 0.8, 0.5], True)
    for side, arms in (("left", LEFT_ARM), ("right", RIGHT_ARM)):
        box = [LEFT, -0.75, 0.35, 1.35] if side == "left" else [-0.35, -0.75, RIGHT, 1.35]
        for name, pose in arms.items():
            gone = ("head", "back") if name in RAISED else ()
            out[f"arm-{side}-{name}"] = (REST | pose, f"arm {side}", ("frock",), gone, box, False)
            out[f"sleeve-{side}-{name}"] = (REST | pose, f"sleeve {side}", ("frock", f"arm {side}"), gone, box, True)
    return out


def lights() -> None:
    """The film's own light on a sunny day, moved to where she is."""
    before = set(bpy.context.collection.objects)
    scene.light({"sun": 1.0, "t": 0.0})
    for ob in set(bpy.context.collection.objects) - before:
        ob.location.x += 0.98


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("--part", default="0:1", help="this one of so many equal parts")
    a.add_argument("--only", default=".*")
    a.add_argument("--dense", type=int, default=320, help="pixels to a unit")
    a.add_argument("--samples", type=int, default=64)
    o = a.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = Path(o.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    first, parts = (int(v) for v in o.part.split(":"))
    todo = [(n, p) for n, p in pictures().items() if re.fullmatch(o.only, n)][first::parts]
    wide, high = round((RIGHT - LEFT) * o.dense), round((HIGH - LOW) * o.dense)
    for name, (pose, shown, cut, gone, box, worn) in todo:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = bpy.context.scene
        s.render.engine = "CYCLES"
        cy = s.cycles
        cy.samples, cy.use_denoising, cy.max_bounces, cy.diffuse_bounces, cy.seed = o.samples, True, 6, 4, 1
        r = s.render
        r.film_transparent, r.use_border, r.use_crop_to_border = True, True, True
        r.resolution_x, r.resolution_y, r.resolution_percentage = wide, high, 100
        # whole pixels, so that a face lies exactly on the head it belongs to
        x0, z0, x1, z1 = (round(np.clip((v - at) * o.dense, 0, most)) for v, at, most in zip(box, (LEFT, LOW, LEFT, LOW), (wide, high, wide, high), strict=True))
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (x0 + 0.2) / wide, (x1 + 0.2) / wide, (z0 + 0.2) / high, (z1 + 0.2) / high  # it cuts what is left of a pixel
        s.view_settings.view_transform = "Standard" if worn else "Khronos PBR Neutral"  # light has to stay as it is, her own colours look as in the film
        s.view_settings.exposure = -0.45 if worn else 0.0  # the film's sun is brighter than the lamps over the props
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
        r.filepath = str(out / f"{name}.png")

        scene.WOOL.update(OWN)
        if worn:
            scene.WOOL.update({k: (v, v) for k, v in WORN.items()})
        on = Pieces(pose["turn"] * 0.95)
        if worn:
            on.plain("button", "#e70000", 0.25, coat=0.5)
        scene.girl(on, pose)
        on.grow()
        for who, obs in on.whose.items():
            for ob in obs:
                ob.visible_camera = who == shown or who in cut
                ob.is_holdout = who in cut
                ob.hide_render = who == "none" or who in gone
        lights()
        c = bpy.data.cameras.new("eye")
        c.type, c.ortho_scale = "ORTHO", max(RIGHT - LEFT, HIGH - LOW)
        ob = bpy.data.objects.new("eye", c)
        ob.location, ob.rotation_euler = ((LEFT + RIGHT) / 2, -8, (LOW + HIGH) / 2), towards(V([0, 1, 0]))
        bpy.context.collection.objects.link(ob)
        s.camera = ob
        bpy.ops.render.render(write_still=True)
        got = bpy.data.images.load(r.filepath)
        assert tuple(got.size) == (x1 - x0, z1 - z0), (name, tuple(got.size), x1 - x0, z1 - z0)
        centre = middle(pose)[0]
        (out / f"{name}.json").write_text(json.dumps({"dense": o.dense, "left": x0 / o.dense + LEFT, "high": z1 / o.dense + LOW, "middle": [round(float(v), 4) for v in centre]}))
        print("drew", name, flush=True)


if __name__ == "__main__":
    main()
