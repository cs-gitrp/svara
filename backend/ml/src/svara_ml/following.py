"""Measures the following against evals/bars/2026-12-26-following.json and writes results/.

    python -m svara_ml.following made-up     # F1 to F5
    python -m svara_ml.following taps        # F6 and F7: recorded people, needs data/taps-evnht.json

The engine is the file the app ships. Nothing here may be used to choose the follower's numbers.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np

from svara_ml import players
from svara_ml.engine import ROOT, Engine, fingerprint
from svara_ml.players import Player
from svara_ml.tune import floor

BARS = "evals/bars/2026-12-26-following.json"
FIRST_SEED = 1_000_000
MANY = 200
WORKERS = 3
Array = np.ndarray[Any, np.dtype[np.float64]]


def person(seed: int) -> tuple[dict[str, float], np.random.Generator]:
    r = np.random.default_rng(seed)
    hand = {
        "clock": r.uniform(0.010, 0.030), "hand": r.uniform(0.004, 0.013),
        "habit": float(np.clip(r.normal(-0.012, 0.018), -0.05, 0.04)), "ear": r.uniform(0.0, 0.55),
    }  # fmt: skip
    return hand, r


def bootstrap(groups: list[Array], of: Callable[[Array], float], times: int = 1000) -> list[float]:
    """95% interval, drawing whole players (or people) and not single matras."""
    r = np.random.default_rng(0)
    draws = [of(np.concatenate([groups[i] for i in r.integers(0, len(groups), len(groups))])) for _ in range(times)]
    return [round(float(v), 4) for v in np.quantile(draws, [0.025, 0.975])]


def one_made_up(job: tuple[str, int]) -> dict[str, Any]:
    row, seed = job
    hand, r = person(seed)
    out: dict[str, Any] = {"row": row}
    if row == "F1":
        s = players.perform(Player(players.ramp(60, 120, 120), **hand), 135.0, seed)
        out["tempo"] = (np.diff(s.tabla[7:]) / np.asarray(s.plan[8:]) - 1.0).tolist()
        out["apart"] = s.errors()[4:].tolist()
    elif row == "F2":
        matra, at, way = r.uniform(0.4, 0.9), 24, 1.1 if seed % 2 else 1 / 1.1
        s = players.perform(Player(players.step(matra, way, at), **hand), 44 * matra, seed)
        # matra `at` is the first whose gap is new, so tap `at` is the first that shows it
        out["done"] = ((np.diff(s.tabla[at - 1 : at + 10]) / matra - 1.0) / (1.0 / way - 1.0)).tolist()
    elif row == "F3":
        hand["ear"] = r.uniform(0.3, 0.9)
        matra = r.uniform(0.4, 0.9)
        s = players.perform(Player(players.steady(matra), copies=r.uniform(0.08, 0.6), **hand), 120.0, seed)
        gaps = np.diff(s.tabla[4:])
        out["end"] = float(gaps[-12:].mean() / gaps[:8].mean() - 1.0)
    elif row == "F4":
        matra = r.uniform(0.4, 0.9)
        s = players.perform(Player(players.steady(matra), miss=0.05, bounce=0.03, stray=0.02, **hand), 120.0, seed)
        out["wrong"] = np.abs(np.round(s.errors() / matra)).clip(0, 1).tolist()
    else:
        matra = {"F5-60": 1.0, "F5-100": 0.6, "F5-160": 0.375}[row]
        who = Player(players.steady(matra), **hand)
        s = players.perform(who, 60.0, seed)
        still = players.perform(who, 60.0, seed, follow=False)
        out["place"], out["still"] = s.errors()[4:].tolist(), still.errors()[4:].tolist()
        out["best"] = np.random.default_rng(seed).normal(0.0, floor(who, matra), len(out["place"])).tolist()
    return out


def made_up() -> dict[str, Any]:
    rows = ("F1", "F2", "F3", "F4", "F5-60", "F5-100", "F5-160")
    jobs = [(row, FIRST_SEED + 10_000 * i + k) for i, row in enumerate(rows) for k in range(MANY)]
    with ProcessPoolExecutor(WORKERS) as pool:
        found = list(pool.map(one_made_up, jobs, chunksize=10))
    of = {row: [f for f in found if f["row"] == row] for row in rows}
    out: dict[str, Any] = {}

    def size(x: Array) -> float:
        return float(np.median(np.abs(x)))

    def tail(x: Array) -> float:
        return float(np.quantile(np.abs(x), 0.95))

    tempo = [np.asarray(f["tempo"]) for f in of["F1"]]
    got = size(np.concatenate(tempo))
    apart = np.concatenate([np.asarray(f["apart"]) for f in of["F1"]])
    out["F1"] = {
        "median_tempo_error": round(got, 4), "interval": bootstrap(tempo, size), "passed": got <= 0.02,
        "median_place_ms": round(1000 * size(apart), 1), "p95_place_ms": round(1000 * tail(apart), 1),
    }  # fmt: skip
    done = np.median(np.asarray([f["done"] for f in of["F2"]]), axis=0)
    reached = int(np.argmax(done >= 0.8)) if (done >= 0.8).any() else -1
    out["F2"] = {
        "matras": reached,
        "share_done_by_matra": [round(float(d), 2) for d in done],
        "passed": 0 <= reached <= 2,
    }
    end = np.asarray([f["end"] for f in of["F3"]])
    held = float(np.mean(np.abs(end) <= 0.05))
    out["F3"] = {
        "held": round(held, 3), "passed": held >= 0.95, "median_change": round(float(np.median(end)), 4),
        "p5_to_p95": [round(float(v), 3) for v in np.quantile(end, [0.05, 0.95])],
    }  # fmt: skip
    wrong = [np.asarray(f["wrong"]) for f in of["F4"]]
    share = float(np.concatenate(wrong).mean())
    out["F4"] = {
        "wrong_count": round(share, 4),
        "interval": bootstrap(wrong, lambda x: float(x.mean())),
        "passed": share <= 0.01,
    }
    for row in rows[4:]:
        out[row] = {
            name: {"median_ms": round(1000 * size(x), 1), "p95_ms": round(1000 * tail(x), 1)}
            for name, x in (
                (n, np.concatenate([np.asarray(f[n]) for f in of[row]])) for n in ("place", "still", "best")
            )
        }
    return {"players": MANY, "first_seed": FIRST_SEED, "rows": out}


def one_trial(job: tuple[str, list[float], float, float]) -> dict[str, Any] | None:
    who, taps, before, after = job
    gaps = np.diff(taps)
    # where the person's own tempo turned: the cut that leaves the least distance to the two tempos of the click
    left = np.cumsum((gaps - before) ** 2)
    right = np.cumsum(((gaps - after) ** 2)[::-1])[::-1]
    cut = int(np.argmin([left[c - 1] + right[c] for c in range(1, len(gaps))])) + 1
    if (
        cut < 6
        or len(gaps) - cut < 4
        or np.any(gaps > 1.6 * max(before, after))
        or np.any(gaps < 0.6 * min(before, after))
    ):
        return None
    engine = Engine(mute=1, join_after=4, vary_every=0)
    tabla: list[float] = []
    for t in taps:
        tabla += [n.time for n in engine.skip(t + 0.045) if n.what == "matra"]
        engine.hear(t)
    tabla += [n.time for n in engine.skip(taps[-1] + 1.0) if n.what == "matra"]
    x = np.asarray(taps)
    ours, fixed = {}, float(np.mean(gaps[:3]))
    for k in range(4, cut + 1):
        ours[k] = (
            tabla[k - 4] - x[k], x[k - 1] + gaps[k - 2] - x[k],
            x[k - 1] + float(np.mean(gaps[max(0, k - 5) : k - 1])) - x[k], x[3] + (k - 3) * fixed - x[k],
        )  # fmt: skip
    beats = np.diff(tabla)
    person_there = next((k for k in range(cut, len(gaps)) if abs(gaps[k] / after - 1) <= 0.05), None)
    tabla_there = next(
        (k for k in range(cut, len(gaps)) if k - 4 < len(beats) and abs(beats[k - 4] / after - 1) <= 0.05), None
    )
    late = None if person_there is None else (len(gaps) if tabla_there is None else tabla_there) - person_there
    return {"who": who, "errors": list(ours.values()), "late": late}


def taps() -> dict[str, Any]:
    trials = json.loads((ROOT / "data" / "taps-evnht.json").read_text(encoding="utf-8"))
    jobs = []
    for t in trials:
        kind, first, second, _ = t["name"].split("_")
        if kind == "tap" and t["cols"] and len(t["cols"][0]) >= 11 and t["who"].startswith("S"):
            jobs.append((t["who"], t["cols"][0], 1 / float(first[:-2]), 1 / float(second[:-2])))
    with ProcessPoolExecutor(WORKERS) as pool:
        found = [f for f in pool.map(one_trial, jobs, chunksize=50) if f]
    people = sorted({f["who"] for f in found})
    errors = [np.abs(np.concatenate([np.asarray(f["errors"]) for f in found if f["who"] == p])) for p in people]
    every = np.concatenate(errors)
    names = ("ours", "last_gap", "mean_of_four", "fixed")
    middle = {n: round(1000 * float(np.median(every[:, i])), 1) for i, n in enumerate(names)}
    r = np.random.default_rng(0)
    against = {}
    for i, n in enumerate(names[1:], 1):
        draws = []
        for _ in range(1000):
            x = np.concatenate([errors[j] for j in r.integers(0, len(people), len(people))])
            draws.append(1000 * float(np.median(x[:, 0]) - np.median(x[:, i])))
        against[n] = [round(float(v), 2) for v in np.quantile(draws, [0.025, 0.975])]
    late = np.asarray([f["late"] for f in found if f["late"] is not None])
    return {
        "trials": len(found), "left_out": len(jobs) - len(found), "people": len(people),
        "rows": {
            "F6": {
                "median_error_ms": middle, "ours_minus_other_ms_interval": against,
                "passed": all(v[1] < 0 for v in against.values()),
            },
            "F7": {
                "median_matras_late": float(np.median(late)), "p90": float(np.quantile(late, 0.9)),
                "share_within_2": round(float(np.mean(late <= 2)), 3), "passed": float(np.median(late)) <= 2,
            },
        },
    }  # fmt: skip


def main() -> None:
    what = sys.argv[1]
    result = {"made-up": made_up, "taps": taps}[what]()
    day = sys.argv[2] if len(sys.argv) > 2 else None
    full = {"what": f"following: {what}", "bar_file": BARS, "engine_sha256": fingerprint(), **result}
    print(json.dumps(full, indent=1))
    if day:
        path = ROOT / "results" / f"{day}-following-{what}.json"
        path.write_text(json.dumps({"date": day, **full}, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
