"""Puts the props into two pictures the page can load: their light, and their shape.

    python film/puppet/pack.py film/out/props frontend/web/public/room

The light is multiplied by the shape before it is made smaller, in linear light, so that no dark rim shows when the page draws them
small or blurred.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ORDER = ("lacquer", "bead", "drums", "tanpura", "record", "cassette", "bells", "strip", "stand", "dayan", "bayan", "neck", "gourd", "tape", "wound", "hub")


def main(source: Path, to: Path) -> None:
    light, shape = [], []
    for name in ORDER:
        half = ("neck", "gourd").index(name) if name in ("neck", "gourd") else None
        p = np.asarray(Image.open(source / f"{name if half is None else 'close'}.png").convert("RGBA")).astype(np.float32) / 255
        if half is not None:
            p = np.split(p, 2)[half]
        c, a = p[..., :3], p[..., 3:]
        c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        # the ball of paint is looked up by direction and never seen whole, so it goes on past its own edge
        c = np.where(a > 0.5, c / np.maximum(a, 1e-3), c[256, 500]) if name == "lacquer" else c * a
        light.append(np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055))
        shape.append(a[..., 0])
    to.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.concatenate(light) * 255 + 0.5).astype(np.uint8)).save(to / "wool.webp", quality=86, method=6)
    Image.fromarray((np.concatenate(shape) * 255 + 0.5).astype(np.uint8)).save(to / "cover.webp", quality=82, method=6)


main(Path(sys.argv[1]), Path(sys.argv[2]))
