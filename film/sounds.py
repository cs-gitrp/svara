"""Fetches the instruments the film's music is played on: two sample libraries in the public domain (CC0), at fixed versions.

    python film/sounds.py

VSCO 2 Community Edition and the Versilian Community Sample Library, both by Versilian Studios. They land in
data/samples/<library>/ (git-ignored); film/score.py turns them into the music.
"""

from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "data" / "samples"
LIBRARIES = {
    "VSCO-2-CE": (
        "52ceb8232052f43e60090dbdccc6eff7d0252ac2",
        [
            "Strings/Violin Section/susVib", "Strings/Violin Section/Pizz", "Strings/Viola Section/susvib",
            "Strings/Cello Section/susvib", "Strings/Cello Section/pizzT", "Strings/Solo Contrabass/Pizz",
            "Strings/Solo Violin/Arco Vib", "Strings/Harp", "Woodwinds/Flute/susvib", "Woodwinds/Flute/expvib",
            "Woodwinds/Clarinet/susLong", "Percussion/Glock", "Miscellania Raw/Misc 2/NepaleseBells",
        ],
    ),
}  # fmt: skip


def main() -> None:
    for name, (commit, folders) in LIBRARIES.items():
        with urllib.request.urlopen(f"https://api.github.com/repos/sgossner/{name}/git/trees/{commit}?recursive=1") as r:
            tree = json.load(r)["tree"]
        wanted = [t["path"] for t in tree if t["type"] == "blob" and t["path"].lower().endswith(".wav") and t["path"].rsplit("/", 1)[0] in folders]

        def get(path: str, name: str = name, commit: str = commit) -> None:
            to = HERE / name / path
            if to.exists():
                return
            to.parent.mkdir(parents=True, exist_ok=True)
            part = to.with_suffix(".part")
            urllib.request.urlretrieve(f"https://raw.githubusercontent.com/sgossner/{name}/{commit}/{urllib.parse.quote(path)}", part)
            part.rename(to)

        with ThreadPoolExecutor(6) as pool:
            list(pool.map(get, wanted))
        print(name, len(wanted), "files")


if __name__ == "__main__":
    sys.exit(main())
