"""Fetches the published recordings that the measurements need, and checks that they are what was published.

    python -m svara_ml.fetch vocadito iitb bols varnam taps

They go to data/, which git ignores: several licences let us measure on them but not pass them on
(docs/product/DATA.md).
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from svara_ml.engine import ROOT

DATA = ROOT / "data"
ZENODO = "https://zenodo.org/api/records/{}/files/{}/content"
#: name: record, file, its md5 on Zenodo, where it is unpacked
ZIPS = {
    "vocadito": ("5578807", "vocadito.zip", "dea40fd18f14d899643c4ba221b33a46", "vocadito"),
    "iitb": ("24908253", "4way-tabla-ismir21-dataset.zip", "fcddb565f260d4170877f70a7c33d69d", "iitb-audio/x"),
    "bols": ("24908253", "bol_annotations.zip", "1c34dc57df994f9d3e73cadf22370114", "iitb-tabla-v2"),
    "varnam": ("7726167", "carnatic_varnam_1.1.zip", "87afaf907e1fbfa5928ef4e93ead1fba", "varnam/x"),
}
OSF = "https://api.osf.io/v2/nodes/evnht/files/osfstorage/6598666d7094e9844fa1748c/?page[size]=100"
#: of the taps as written below, from the files as they were on 26 Dec 2026
TAPS_SHA256 = "e10c482758caae9ef74506a6c1a13f3cd06d60db899781ce594b120680560c26"


def get(url: str) -> bytes:
    if not url.startswith("https://"):
        raise ValueError(url)
    for last in (False, False, True):
        try:
            with urllib.request.urlopen(url, timeout=120) as answer:  # noqa: S310
                return bytes(answer.read())
        except OSError:
            if last:
                raise
    raise AssertionError


def unpack(name: str) -> None:
    record, file, md5, place = ZIPS[name]
    body = get(ZENODO.format(record, file))
    if hashlib.md5(body, usedforsecurity=False).hexdigest() != md5:
        raise SystemExit(f"{name}: not the file that was published")
    to = DATA / place
    to.mkdir(parents=True, exist_ok=True)
    (to.parent / f"{name}.zip").write_bytes(body)
    with zipfile.ZipFile(to.parent / f"{name}.zip") as packed:
        packed.extractall(to, [m for m in packed.namelist() if "__MACOSX" not in m])


def taps() -> None:
    """People tapping to a beat that changes its tempo (osf.io/evnht): only when they tapped."""
    import scipy.io

    folder = DATA / "taps-tempo-steps-osf-evnht"
    folder.mkdir(parents=True, exist_ok=True)
    page: str | None = OSF
    wanted: dict[str, str] = {}
    while page:
        listed: dict[str, Any] = json.loads(get(page))
        wanted |= {Path(e["attributes"]["name"]).name: e["links"]["download"] for e in listed["data"]}
        page = listed["links"]["next"]
    names = [n for n in wanted if n.endswith("_Data.mat")]
    with ThreadPoolExecutor(8) as pool:
        for name, body in zip(names, pool.map(get, [wanted[n] for n in names]), strict=True):
            (folder / name).write_bytes(body)
    rows = []
    for file in sorted(folder.glob("*_Data.mat"), key=lambda f: f.name):
        log = scipy.io.loadmat(file, squeeze_me=True, struct_as_record=False)["log"]
        for b, block in enumerate(np.atleast_1d(log.taptimes)):
            trials = np.atleast_2d(np.asarray(block, dtype=object))
            for name, *columns in trials if trials.size else []:
                cols = [c if isinstance(c, str) else np.atleast_1d(np.asarray(c, float)).tolist() for c in columns]
                rows.append({"who": file.name[:3], "file": file.name, "block": b, "name": str(name), "cols": cols})
    text = json.dumps(rows)
    if hashlib.sha256(text.encode()).hexdigest() != TAPS_SHA256:
        raise SystemExit("taps: not the files that were measured before")
    (DATA / "taps-evnht.json").write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    for name in sys.argv[1:]:
        taps() if name == "taps" else unpack(name)
        print(name, "is here and is what was published", flush=True)


if __name__ == "__main__":
    main()
