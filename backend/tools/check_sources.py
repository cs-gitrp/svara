"""Three promises about where sound comes from, kept by code.

1. Nothing in this repo can fetch audio from YouTube or a streaming service.
2. Every sound, picture, model or font file in git is listed in media.csv with its maker and licence.
3. No AGPL package is a dependency of anything that ships.

Run from anywhere: `python backend/tools/check_sources.py [folder]`.
"""

from __future__ import annotations

import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SELF = {"backend/tools/check_sources.py", "backend/tools/tests/test_check_sources.py"}
CODE = {".py", ".ts", ".tsx", ".js", ".mjs", ".rs", ".sh", ".yml", ".yaml", ".toml", ".json", ".ipynb", ".txt", ".lock"}
DOWNLOADERS = re.compile(
    r"yt[-_]?dlp|youtube[-_]?dl|pytube|pafy|ytdl|youtube[-_]?explode|spotdl|spotify[-_]?dl|savify|deezer[-_]?dl|"
    r"youtubei\.js|innertube|gallery[-_]dl|streamlink|you-get|jiosaavn|saavn(?:py|\.dev)|gaana[-_]?dl",
    re.I,
)
# reading a link is fine, opening the audio or video behind it is not
STREAM_HOSTS = re.compile(r"googlevideo\.com|youtube\.com/(?:watch|embed|shorts)|youtu\.be/|scdn\.co/|saavncdn", re.I)
AGPL = re.compile(r"""["'\s](essentia(?:-tensorflow|\.js)?|compiam|swarasense)["'\s=<>@~\[;,]""", re.I)
MEDIA = {
    ".wav", ".mp3", ".ogg", ".opus", ".m4a", ".aac", ".flac", ".aif", ".aiff", ".webm", ".mp4", ".mov",
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".onnx", ".wasm", ".woff", ".woff2", ".ttf", ".otf", ".mid",
}  # fmt: skip
MANIFESTS = {"pyproject.toml", "package.json", "Cargo.toml", "requirements.txt"}


def tracked(root: Path) -> list[str]:
    run = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=root, capture_output=True, text=True, encoding="utf-8", check=True,
    )  # fmt: skip
    return [f for f in run.stdout.splitlines() if (root / f).is_file()]


def problems(root: Path, files: list[str] | None = None) -> list[str]:
    bad: list[str] = []
    files = tracked(root) if files is None else files
    listed: dict[str, dict[str, str]] = {}
    manifest = root / "media.csv"
    if manifest.exists():
        with manifest.open(encoding="utf-8", newline="") as f:
            listed = {row["file"]: row for row in csv.DictReader(f)}
    for name in files:
        path = root / name
        if path.suffix.lower() in MEDIA:
            row = listed.get(name)
            if row is None:
                bad.append(f"{name}: not listed in media.csv")
            elif not (row["made_by"] and row["licence"] and row["source"]):
                bad.append(f"{name}: media.csv lacks its maker, licence or source")
        if name in SELF or path.suffix.lower() not in CODE:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if DOWNLOADERS.search(line):
                bad.append(f"{name}:{number}: a downloader for YouTube or a streaming service")
            if STREAM_HOSTS.search(line):
                bad.append(f"{name}:{number}: opens a YouTube or streaming address")
            if path.name in MANIFESTS and AGPL.search(line):
                bad.append(f"{name}:{number}: an AGPL package may not be a dependency")
    bad += [f"media.csv lists {name}, which is not in the repo" for name in listed if name not in files]
    return bad


if __name__ == "__main__":
    where = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT
    found = problems(where)
    print("\n".join(found) or "sources: no downloader, every media file has a maker and a licence")
    sys.exit(bool(found))
