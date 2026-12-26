"""Sets the follower's numbers (`Ways` in core/svara-core/src/follow.rs) by a search on made-up players.

    bash core/build.sh --tune
    python -m svara_ml.tune search 40        # generations; prints the best numbers so far
    python -m svara_ml.tune score            # the numbers in the engine as it is

The search takes an hour or more, so it runs on Kaggle (`tools/kaggle_run.py`). Every generation meets new players, so
nothing is learnt by heart. Seeds here are below 1,000,000: those from there on belong to the measurement
(`following.py`) and are never used for a choice.
"""

from __future__ import annotations

import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from svara_ml import players
from svara_ml.engine import ROOT

WORKERS = int(os.environ.get("SVARA_WORKERS", "3"))
START = int(os.environ.get("SVARA_START", "0"))  # another start meets other players and draws other numbers
FOUND = ROOT / ".scratch" / "tuned.json"
STATE = ROOT / ".scratch" / "tuned.npz"
FIXED = {"leads_no", "leads_yes"}


def chosen() -> dict[str, float]:
    text = (ROOT / "core" / "svara-core" / "src" / "follow.rs").read_text(encoding="utf-8")
    block = text[text.index("\ncrate::tunable! {") :]
    return {n: float(v) for n, v in re.findall(r"^    (\w+) = ([\d.]+);", block[: block.index("\n}")], re.M)}


def somebody(seed: int) -> tuple[str, players.Player, float]:
    """A made-up player from a wide range. A third only play along."""
    r = np.random.default_rng(seed)
    matra = float(np.exp(r.uniform(np.log(0.34), np.log(1.05))))
    hand = {
        "clock": r.uniform(0.010, 0.030),
        "hand": r.uniform(0.004, 0.013),
        "habit": float(np.clip(r.normal(-0.012, 0.018), -0.05, 0.04)),
    }
    if seed % 3 == 0:
        plan = players.steady(matra)
        return (
            "along",
            players.Player(plan, ear=r.uniform(0.3, 1.0), copies=r.uniform(0.08, 1.0), **hand),
            90 * matra + 20,
        )
    if seed % 15 == 1:
        # a hand as even as a machine's: whatever it does is meant, so there is nothing to be careful about
        hand = {"clock": r.uniform(0.0005, 0.003), "hand": r.uniform(0.0005, 0.002), "habit": hand["habit"] / 3}
        per = float(np.exp(r.choice([-1, 1]) * r.uniform(0.005, 0.02)))
        jump = float(np.exp(r.choice([-1, 1]) * r.uniform(0.05, 0.2)))
        plan = (
            players.brake(matra, per, int(r.integers(8, 30)), 40)
            if seed % 2
            else players.step(matra, jump, int(r.integers(8, 30)))
        )
        return "exact", players.Player(plan, ear=0.0, copies=0.0, **hand), 80 * matra + 8
    kind = ("steady", "ramp", "step", "breathing", "messy", "ramp", "brake", "wild")[(seed // 3) % 8]
    ear, copies = r.uniform(0.0, 0.55), 0.0
    length = 90 * matra + 8
    if kind == "ramp":
        # up or down by as much as twice, over 20 seconds to 2 minutes
        end = float(np.clip(matra * np.exp(r.uniform(-0.7, 0.5)), 0.28, 1.3))
        seconds = r.uniform(20, 120)
        plan, length = players.ramp(60 / matra, 60 / end, seconds), min(seconds, 80) + 20
    elif kind == "step":
        plan = players.step(matra, float(np.exp(r.choice([-1, 1]) * r.uniform(0.05, 0.33))), int(r.integers(16, 40)))
    elif kind == "brake":
        # hard on the brake or the pedal: 2 to 8% every matra, for 6 to 16 of them, and then they stay there
        per = float(np.exp(r.choice([-1, 1]) * r.uniform(0.02, 0.08)))
        plan = players.brake(matra, per, int(r.integers(12, 40)), int(r.integers(6, 17)))
    elif kind == "wild":
        # no beat at all, as strangers tap: nothing to follow, so the tabla should keep its calm
        plan, length = players.wild(matra, r.uniform(0.15, 0.4), seed), 60 * matra + 8
    elif kind == "breathing":
        plan = players.breathing(matra, r.uniform(0.02, 0.08), int(r.integers(8, 48)))
    else:
        plan = players.steady(matra)
    if kind == "messy":
        hand |= {"miss": 0.05, "bounce": 0.03, "stray": 0.02}
    return kind, players.Player(plan, ear=ear, copies=copies, **hand), length


def floor(player: players.Player, matra: float) -> float:
    """The spread (seconds) left for somebody who knew this player's numbers and only had to guess the next matra."""
    q, r = (player.clock * matra) ** 2, player.hand**2
    p = q
    for _ in range(60):
        p = p * r / (p + r) + q
    return float(np.sqrt(p))


def cost(session: players.Session, player: players.Player, kind: str) -> dict[str, float]:
    plan = np.asarray(session.plan[session.joined_at :])[4:]
    apart = session.errors()[4:]
    tabla = np.asarray(session.tabla[session.joined_at :])[3:]
    if len(apart) < 12 or np.isnan(apart).any():
        return {"kind_cost": 6.0, "lost": 1.0}
    gaps = np.diff(tabla)
    uneven = float(np.median(np.abs(np.diff(gaps)) / gaps[1:]))
    if kind == "along":
        away = abs(float(np.log(gaps[-12:].mean() / session.plan[0])))
        return {"kind_cost": min(away / 0.04, 5.0) + uneven / 0.02, "away": away, "uneven": uneven, "lost": 0.0}
    lurch = float(np.quantile(np.abs(np.diff(np.log(gaps))), 0.95))
    if kind == "wild":
        away = abs(float(np.log(np.median(gaps) / np.median(session.plan))))
        return {"kind_cost": min(lurch / 0.05, 8.0) + away / 0.3, "away": away, "lurch": lurch, "lost": 0.0}
    turns = np.round(apart / plan)
    lost = float(np.mean(turns != 0))
    inside = np.abs(apart - turns * plan)
    base = max(floor(player, float(np.median(plan))), 0.008)  # nobody hears less than that
    middle, tail = float(np.median(inside)) / (0.674 * base), float(np.quantile(inside, 0.95)) / (1.96 * base)
    return {
        "kind_cost": 0.6 * middle + 0.6 * tail + uneven / 0.02 + 0.5 * lurch / 0.1 + 6.0 * lost,
        "middle": middle, "tail": tail, "uneven": uneven, "lurch": lurch, "lost": lost,
    }  # fmt: skip


def meet(job: tuple[int, dict[str, float]]) -> tuple[str, dict[str, float]]:
    seed, ways = job
    kind, player, length = somebody(seed)
    session = players.perform(player, length, seed, ways=ways, rate=16_000.0)
    return kind, cost(session, player, kind)


def score(pool: ProcessPoolExecutor, ways: list[dict[str, float]], seeds: range) -> list[float]:
    """The mean cost of each set of numbers over the same players; each kind of player counts the same."""
    found = list(pool.map(meet, [(s, w) for w in ways for s in seeds], chunksize=12))
    means = []
    for k in range(len(ways)):
        part = found[k * len(seeds) : (k + 1) * len(seeds)]
        kinds: dict[str, list[float]] = {}
        for kind, c in part:
            kinds.setdefault(kind, []).append(c["kind_cost"])
        # somebody who only plays along weighs as much as two of the others
        weights = {k: 2.0 if k in ("along", "ramp") else 1.0 for k in kinds}
        means.append(sum(weights[k] * float(np.mean(v)) for k, v in kinds.items()) / sum(weights.values()))
    return means


# the most a share may be, and those that are nearly one: they move by what is missing from it
MOST = {
    "listen_beat": 0.98,
    "along_beat": 0.98,
    "along_tempo": 0.98,
    "least": 0.95,
    "average": 0.95,
    "plain": 0.98,
    "plainly": 0.5,
    "learnt": 0.6,
    "even": 1.0,
}
NEARLY = ("habit_left", "drift_left")


def to_ways(x: np.ndarray, names: list[str], start: dict[str, float]) -> dict[str, float]:
    ways = {n: start[n] * float(np.exp(v)) for n, v in zip(names, x, strict=False)}
    for n in NEARLY:
        ways[n] = max(0.0, 1.0 - (1.0 - start[n]) * float(np.exp(x[names.index(n)])))
    for n, most in MOST.items():
        ways[n] = min(ways[n], most)
    # the three kinds of player, and the three moods, share one whole
    for a, b in (("listen_often", "along_often"), ("moving_often", "jump_often")):
        rest = 1.0 - start[a] - start[b]
        whole = ways[a] + ways[b] + rest
        ways[a], ways[b] = ways[a] / whole, ways[b] / whole
    ways["leads_no"] = float(np.clip(start["leads_no"] + 0.3 * x[len(names)], 0.0, 0.95))
    ways["leads_yes"] = ways["leads_no"] + (start["leads_yes"] - start["leads_no"]) * float(np.exp(x[len(names) + 1]))
    return ways


def search(generations: int) -> None:
    """CMA-ES (Hansen 2016), written out: the plain version with rank-one and rank-mu updates.

    It goes on from where the last run stopped, so that it can take short turns on a shared computer.
    """
    start = chosen()
    names = [n for n in start if n not in FIXED]
    n = len(names) + 2
    size, players_each = 16, 96
    keep = size // 2
    w = np.log(keep + 0.5) - np.log(np.arange(1, keep + 1))
    w /= w.sum()
    mu = 1.0 / float(np.sum(w**2))
    cc, cs = (4 + mu / n) / (n + 4 + 2 * mu / n), (mu + 2) / (n + mu + 5)
    c1 = 2 / ((n + 1.3) ** 2 + mu)
    cmu = min(1 - c1, 2 * (mu - 2 + 1 / mu) / ((n + 2) ** 2 + mu))
    damp = 1 + 2 * max(0.0, np.sqrt((mu - 1) / (n + 1)) - 1) + cs
    long = np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n**2))
    mean, sigma, cov = np.zeros(n), float(os.environ.get("SVARA_STEP", "0.25")), np.eye(n)
    path_c, path_s = np.zeros(n), np.zeros(n)
    first = 0
    if STATE.exists():
        with np.load(STATE) as kept:
            mean, cov, path_c, path_s = kept["mean"], kept["cov"], kept["path_c"], kept["path_s"]
            sigma, first = float(kept["sigma"]), int(kept["next"])
    r = np.random.default_rng([START, first])
    with ProcessPoolExecutor(WORKERS) as pool:
        for g in range(first, first + generations):
            values, basis = np.linalg.eigh(cov)
            root = np.sqrt(np.maximum(values, 1e-12))
            z = r.standard_normal((size, n))
            y = (z * root) @ basis.T
            xs = mean + sigma * y
            seeds = range((START * 250 + g + 1) * 1000, (START * 250 + g + 1) * 1000 + players_each)
            trial = [to_ways(x, names, start) for x in xs]
            costs = np.asarray(score(pool, [*trial, to_ways(mean, names, start), start], seeds))
            order = np.argsort(costs[:size])[:keep]
            step = w @ y[order]
            mean = mean + sigma * step
            path_s = (1 - cs) * path_s + np.sqrt(cs * (2 - cs) * mu) * (basis @ ((basis.T @ step) / root))
            fast = np.linalg.norm(path_s) / np.sqrt(1 - (1 - cs) ** (2 * (g + 1))) < (1.4 + 2 / (n + 1)) * long
            path_c = (1 - cc) * path_c + fast * np.sqrt(cc * (2 - cc) * mu) * step
            cov = (1 - c1 - cmu) * cov + c1 * np.outer(path_c, path_c) + cmu * (y[order].T * w) @ y[order]
            sigma *= float(np.exp((cs / damp) * (np.linalg.norm(path_s) / long - 1)))
            print(
                f"{g:3d} start {costs[-1]:.3f} mean {costs[-2]:.3f} best {costs[:size].min():.3f} sigma {sigma:.3f}",
                flush=True,
            )
            np.savez(STATE, mean=mean, cov=cov, path_c=path_c, path_s=path_s, sigma=sigma, next=g + 1)
            FOUND.write_text(json.dumps(to_ways(mean, names, start), indent=1), encoding="utf-8")


def report(ways: dict[str, float], seeds: range) -> None:
    with ProcessPoolExecutor(WORKERS) as pool:
        found = list(pool.map(meet, [(s, ways) for s in seeds], chunksize=12))
    for kind in ("steady", "ramp", "step", "breathing", "messy", "brake", "wild", "exact", "along"):
        part = [c for k, c in found if k == kind]
        line = {
            key: float(np.mean([c[key] for c in part if key in c]))
            for key in ("kind_cost", "middle", "tail", "uneven", "lurch", "away", "lost")
            if any(key in c for c in part)
        }
        print(f"{kind:10s} {len(part):3d} " + "  ".join(f"{k} {v:.3f}" for k, v in line.items()))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "score"
    if what == "search":
        search(int(sys.argv[2]))
    else:
        report(json.loads(FOUND.read_text(encoding="utf-8")) if what == "tuned" else {}, range(900_000, 900_360))
