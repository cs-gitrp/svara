"""The pass bars: read them out of EVALS.md, register them once, and prove that nobody moved one.

    python tools/bars.py register 2026-12-26-evals   # writes evals/bars/<name>.json from the tables in EVALS.md
    python tools/bars.py check                       # what CI runs

`check` fails when a committed bar file differs from its first commit, when EVALS.md says something else than the file
that was registered from it, or when a result was committed before the bar it is judged by.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BARS = ROOT / "evals" / "bars"
EVALS = ROOT / "docs" / "product" / "EVALS.md"
REGISTERED = BARS / "2026-12-26-evals.json"
RULE = (
    "Written before any result exists. Never edited: a deviation is a new dated file in this folder, "
    "with the reason, written before the next run."
)


def rows(text: str) -> list[dict[str, str]]:
    """Every row of every table in EVALS.md that has a bar column, with the section it stands in."""
    found: list[dict[str, str]] = []
    section = ""
    header: list[str] = []
    for line in text.splitlines():
        if line.startswith("#"):
            section, header = line.lstrip("# ").strip(), []
        elif line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
            if not header:
                header = cells
            elif not set(line) <= set("|-: "):
                row = dict(zip(header, cells, strict=False))
                if any(key.startswith("Bar") for key in row):
                    found.append({"section": section, **row})
        else:
            header = []
    return found


def registered_from(text: str) -> dict[str, Any]:
    bars: list[dict[str, str]] = []
    for row in rows(text):
        number = re.match(r"[\d.]+", row["section"])
        same = [b for b in bars if b["id"].split("/")[0] == (number.group().rstrip(".") if number else row["section"])]
        name = f"{number.group().rstrip('.') if number else row['section']}/{len(same) + 1}"
        bars.append({"id": name, **row})
    return {"registered": "2026-12-26", "source": "docs/product/EVALS.md", "rule": RULE, "bars": bars}


def git(*args: str) -> str:
    run = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False)
    return run.stdout


def problems() -> list[str]:
    bad: list[str] = []
    for path in sorted(BARS.glob("*.json")):
        name = path.relative_to(ROOT).as_posix()
        now = json.loads(path.read_text(encoding="utf-8"))
        if "registered" not in now:
            bad.append(f"{name}: no `registered` date")
        first = git("log", "--diff-filter=A", "--format=%H", "--", name).split()
        if first and json.loads(git("show", f"{first[-1]}:{name}")) != now:
            bad.append(f"{name}: changed since it was registered. Put the old text back and write a deviation file")
    if REGISTERED.exists():
        was = json.loads(REGISTERED.read_text(encoding="utf-8"))["bars"]
        now_bars = registered_from(EVALS.read_text(encoding="utf-8"))["bars"]
        kept = [{**b, "id": ""} for b in now_bars]
        for bar in was:
            if {**bar, "id": ""} not in kept:
                bad.append(f"EVALS.md no longer says what was registered as {bar['id']}")
    for path in sorted((ROOT / "results").glob("*.json")):
        name = path.relative_to(ROOT).as_posix()
        judged_by = json.loads(path.read_text(encoding="utf-8")).get("bar_file")
        if judged_by is None:
            continue
        if not (ROOT / judged_by).exists():
            bad.append(f"{name}: is judged by {judged_by}, which does not exist")
            continue
        added = git("log", "--diff-filter=A", "--format=%H", "--", name).split()
        bar_added = git("log", "--diff-filter=A", "--format=%H", "--", judged_by).split()
        if added and (not bar_added or added[-1] == bar_added[-1]):
            bad.append(f"{name}: its bar was not committed before it")
        elif added and git("merge-base", bar_added[-1], added[-1]).strip() != bar_added[-1]:
            bad.append(f"{name}: its bar was not committed before it")
    return bad


def main() -> None:
    if sys.argv[1:2] == ["register"]:
        target = BARS / f"{sys.argv[2]}.json"
        if target.exists():
            raise SystemExit(f"{target.name} is registered already")
        target.parent.mkdir(parents=True, exist_ok=True)
        found = registered_from(EVALS.read_text(encoding="utf-8"))
        target.write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"{target.name}: {len(found['bars'])} bars")
        return
    bad = problems()
    print("\n".join(bad) if bad else f"{len(list(BARS.glob('*.json')))} bar files, none moved")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
