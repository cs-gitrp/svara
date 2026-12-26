"""What every Blender scene of the film shares: reading the command line, making one picture for each moment, drawing it."""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import bpy
import mathutils
import numpy as np


def linear(hexa: str) -> tuple[float, float, float]:
    c = [int(hexa[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)  # type: ignore[return-value]


def towards(way: np.ndarray) -> Any:
    """How a camera or a lamp must be turned to look this way."""
    return mathutils.Vector(way).to_track_quat("-Z", "Y").to_euler()


def run(build: Callable[[float, bool], None], rate: int, view: str = "AgX", look: str = "AgX - Punchy", bounces: int = 6) -> None:
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("--frames", default="0:1", help="first:last:step")
    a.add_argument("--at", type=float, nargs="*", help="moments in seconds, in place of frames")
    a.add_argument("--size", default="1280x720")
    a.add_argument("--samples", type=int, default=64)
    a.add_argument("--gpu", action="store_true")
    a.add_argument("--no-fuzz", action="store_true")
    o = a.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    o.out = str(Path(o.out).resolve())  # Blender counts a relative path from the disk, not from here
    Path(o.out).mkdir(parents=True, exist_ok=True)
    first, last, *step = (int(v) for v in o.frames.split(":"))
    todo = [(f"at{t:05.2f}", t) for t in o.at] if o.at else [(f"{k:04d}", k / rate) for k in range(first, last, *(step or [1]))]
    for name, t in todo:
        file = Path(o.out) / f"{name}.png"
        if file.exists() and not o.at:
            continue
        began = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        cy = scene.cycles
        cy.samples, cy.use_denoising, cy.use_adaptive_sampling = o.samples, True, True
        cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = bounces, 3, 2, bounces
        cy.seed = int(t * rate)
        if o.gpu:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "OPTIX"
            prefs.get_devices()
            assert any(d.type == "OPTIX" for d in prefs.devices), "no OptiX card"
            for d in prefs.devices:
                d.use = d.type == "OPTIX"
            cy.device = "GPU"
        w, h = (int(v) for v in o.size.split("x"))
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = w, h, 100
        scene.view_settings.view_transform = view
        scene.view_settings.look = look
        assert (scene.view_settings.view_transform, scene.view_settings.look) == (view, look)  # one wrong machine would make the film flicker
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(file)
        build(t, not o.no_fuzz)
        built = time.time() - began
        bpy.ops.render.render(write_still=True)
        print(f"{file.name} built in {built:.1f} s, drawn in {time.time() - began - built:.1f} s", flush=True)
