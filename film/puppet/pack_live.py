"""Puts the pieces of the girl on a few sheets the page can load, and writes down where each is.

    python film/puppet/pack_live.py film/out/live frontend/web/public/room/girl/large --dense 260     # two dots to a pixel
    python film/puppet/pack_live.py film/out/live frontend/web/public/room/girl/medium --dense 200
    python film/puppet/pack_live.py film/out/live frontend/web/public/room/girl/small --dense 120     # phones

The light is multiplied by the shape in linear light (as in pack.py). The faces that are laid over a head fade out at their edges:
the skin around them is the same skin, so nobody finds the seam. Every piece is cut to what there is of it.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

SHEET = 2048
GAP = 3  # so that a sheet can be seen smaller without neighbours running into each other
SOFT = 0.05  # units over which a face fades into its head

Picture = np.ndarray


def linear(c: Picture) -> Picture:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def screen(c: Picture) -> Picture:
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)


def edge(high: int, wide: int, soft: float) -> Picture:
    x, y = (np.minimum(np.arange(n) + 0.5, n - np.arange(n) - 0.5) / soft for n in (wide, high))
    m = np.clip(np.minimum(x[None], y[:, None]), 0, 1)
    return (m * m * (3 - 2 * m))[..., None]


def load(file: Path, dense: int) -> tuple[Picture, float, float]:
    """The picture with its light multiplied by its shape, and where its left and upper edges are, in pixels from her origin."""
    about = json.loads(file.with_suffix(".json").read_text(encoding="utf-8"))
    p = np.asarray(Image.open(file).convert("RGBA")).astype(np.float32) / 255
    a = p[..., 3:]
    if file.name.startswith(("eyes", "mouth")):
        a = a * edge(*a.shape[:2], SOFT * about["dense"])
    p = np.concatenate([linear(p[..., :3]) * a, a], axis=-1)
    k = dense / about["dense"]
    wide, high = round(p.shape[1] * k), round(p.shape[0] * k)
    small = np.stack([np.asarray(Image.fromarray(p[..., i]).resize((wide, high), Image.Resampling.BOX if k <= 0.5 else Image.Resampling.HAMMING)) for i in range(4)], axis=-1)
    left, top = about["left"] * dense, about["high"] * dense
    seen = small[..., 3] > 0.012
    ys, xs = np.where(seen.any(1))[0], np.where(seen.any(0))[0]
    y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1
    return small[y0:y1, x0:x1], left + x0, top - y0


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("source", type=Path)
    a.add_argument("to", type=Path)
    a.add_argument("--dense", type=int, default=200)
    a.add_argument("--quality", type=int, default=82)
    o = a.parse_args()
    pieces = {f.stem: load(f, o.dense) for f in sorted(o.source.glob("*.png"))}
    sheets: list[Picture] = []
    places: dict[str, list[float]] = {}
    x = y = row = SHEET  # so that the first one opens a sheet
    for name, (p, left, top) in sorted(pieces.items(), key=lambda q: -q[1][0].shape[0]):
        high, wide = p.shape[:2]
        if x + wide > SHEET:
            x, y, row = 0, y + row + GAP, high
        if y + high > SHEET:
            sheets.append(np.zeros((SHEET, SHEET, 4), np.float32))
            x, y, row = 0, 0, high
        sheets[-1][y : y + high, x : x + wide] = p
        places[name] = [len(sheets) - 1, x, y, wide, high, round(left, 2), round(top, 2)]
        x += wide + GAP
    o.to.mkdir(parents=True, exist_ok=True)
    for old in o.to.glob("girl-*.webp"):
        old.unlink()
    for i, s in enumerate(sheets):
        out = np.concatenate([screen(s[..., :3]), s[..., 3:]], axis=-1)
        # exact: what lies outside her stays black, or small pictures of her would get a rim
        Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(o.to / f"girl-{i}.webp", quality=o.quality, method=6, exact=True)
    middles = {f.stem[5:]: json.loads(f.read_text(encoding="utf-8"))["middle"][::2] for f in sorted(o.source.glob("head-*.json"))}
    about = {"dense": o.dense, "sheets": len(sheets), "middles": middles, "places": dict(sorted(places.items()))}
    (o.to / "girl.json").write_text(json.dumps(about, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(len(pieces), "pieces on", len(sheets), "sheets,", sum(f.stat().st_size for f in o.to.glob("girl-*.webp")) // 1000, "kB")


main()
