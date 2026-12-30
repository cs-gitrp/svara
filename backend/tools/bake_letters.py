"""Turns syllables into outlines the screen can bend: each at the four corners of the font (thin, heavy, narrow, wide).

    uv run --no-project --with fonttools==4.60.1 --with uharfbuzz==0.57.0 python tools/bake_letters.py FONT.ttf

A variable font can only be set by the browser, one style at a time. We want a letter that swells where it was struck,
so we need its points. Anek Devanagari (Ek Type, Mumbai; SIL Open Font License) keeps the same points at every corner,
so any style in between, and any push on it, is arithmetic. Writes frontend/web/src/letters/anek.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parents[2] / "frontend" / "web" / "src" / "letters" / "anek.json"
# the names are the engine's own spellings (SPELLINGS in core/svara-core/src/taal.rs)
SYLLABLES = {
    "Dha": "धा", "Dhin": "धिं", "Dhi": "धि", "Na": "ना", "Ta": "ता", "Tin": "तिं", "Tu": "तू", "Tun": "तूं", "Ti": "ति",
    "Te": "ते", "Ra": "र", "Re": "रे", "Ge": "गे", "Ghe": "घे", "Gi": "गि", "Ga": "ग", "Ka": "क", "Ke": "के", "Ki": "कि",
    "Kat": "कत्", "Di": "दी", "S": "सा", "R": "रे", "G": "ग", "m": "म", "P": "प", "D": "ध", "N": "नि",
    # inside a quick run the vowels are short, and the last stroke of TiTa and TiRaKiTa is written with the other T
    "ta": "त", "na": "न", "di": "दि", "tta": "ट",
    "tap": "थाप", "1": "१", "2": "२", "3": "३", "4": "४",
}  # fmt: skip
CORNERS = [(100, 75), (100, 125), (800, 75), (800, 125)]
LONG = 150  # a straight side longer than this gets points in between, or it couldn't bend


def shape(face: hb.Face, text: str, weight: int, width: int) -> tuple[list[tuple[int, int, int]], int]:
    font = hb.Font(face)
    font.set_variations({"wght": weight, "wdth": width})
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    out, x = [], 0
    for info, at in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
        out.append((info.codepoint, x + at.x_offset, at.y_offset))
        x += at.x_advance
    return out, x


def outline(ttf: TTFont, glyphs: list[tuple[int, int, int]], weight: int, width: int) -> tuple[str, list[float]]:
    """One letter for each command, then the points: M moves, L is a line, Q a curve with one handle, Z closes."""
    names = ttf.getGlyphOrder()
    shapes = ttf.getGlyphSet(location={"wght": weight, "wdth": width})
    how = ""
    points: list[float] = []
    for glyph, dx, dy in glyphs:
        pen = DecomposingRecordingPen(shapes)
        shapes[names[glyph]].draw(pen)
        for name, args in pen.value:
            at = [(x + dx, y + dy) for x, y in args if (x, y) is not None] if args and args[0] is not None else []
            if name == "moveTo":
                how, points = how + "M", [*points, *at[0]]
            elif name == "lineTo":
                how, points = how + "L", [*points, *at[0]]
            elif name == "qCurveTo":
                handles, end = at[:-1], at[-1]
                for i, h in enumerate(handles):
                    last = i == len(handles) - 1
                    to = end if last else ((h[0] + handles[i + 1][0]) / 2, (h[1] + handles[i + 1][1]) / 2)
                    how, points = how + "Q", [*points, *h, *to]
            elif name == "closePath":
                how += "Z"
    return how, points


def bendable(corners: list[tuple[str, list[float]]]) -> tuple[str, list[list[float]]]:
    """Closes every shape with a real side, and puts points into long sides, at the same places in all four corners."""
    how = corners[0][0]
    if any(c[0] != how for c in corners):
        raise ValueError("the corners don't match")
    xs = [c[1] for c in corners]
    out, k = "", 0
    points: list[list[float]] = [[] for _ in xs]
    start = here = [(0.0, 0.0)] * len(xs)

    def line(to: list[tuple[float, float]]) -> None:
        nonlocal out, here
        far = max(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in zip(here, to, strict=True))
        parts = max(1, round(far / LONG))
        for p in range(1, parts + 1):
            out += "L"
            for q, a, b in zip(points, here, to, strict=True):
                q += [a[0] + (b[0] - a[0]) * p / parts, a[1] + (b[1] - a[1]) * p / parts]
        here = to

    for c in how:
        if c == "Z":
            if here != start:
                line(start)
            out += "Z"
            continue
        size = 4 if c == "Q" else 2
        now = [x[k : k + size] for x in xs]
        k += size
        to = [(n[-2], n[-1]) for n in now]
        if c == "L":
            line(to)
            continue
        out += c
        for q, n in zip(points, now, strict=True):
            q += n
        here = to
        if c == "M":
            start = to
    return out, points


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    file = sys.argv[1]
    face, ttf = hb.Face(hb.Blob.from_file_path(file)), TTFont(file)
    letters: dict[str, dict[str, Any]] = {}
    for name, text in SYLLABLES.items():
        shaped = [shape(face, text, *c) for c in CORNERS]
        drawn = [outline(ttf, glyphs, *c) for (glyphs, _), c in zip(shaped, CORNERS, strict=True)]
        how, points = bendable(drawn)
        letters[name] = {
            "text": text, "how": how, "wide": [w for _, w in shaped], "at": [[round(v) for v in p] for p in points],
        }  # fmt: skip
    em = ttf["head"].unitsPerEm
    tops = [v for one in letters.values() for v in one["at"][3][1::2]]
    out = {"em": em, "top": max(tops), "bottom": min(tops), "letters": letters}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(OUT.name, OUT.stat().st_size, "bytes; em", em, "top", out["top"], "bottom", out["bottom"])
    for name, one in letters.items():
        ys = one["at"][3][1::2]
        print(name, one["text"], len(one["how"]), "commands, wide", one["wide"], "y", min(ys), max(ys))


if __name__ == "__main__":
    main()
