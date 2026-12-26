"""Made-up players who hear the tabla and react to it, for measuring the follower in a closed loop.

A player has a plan (the tempo they mean to play), a clock that wanders, a hand that isn't exact, a habit of landing
early or late, and an ear: part of every distance they hear between themselves and the tabla goes into their next tap.
This is the linear model of tapping research (Wing and Kristofferson 1973; Mates 1994; Vorberg and Schulze 2002).
Made-up players are for building and for stress. The claim rests on recorded people.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from svara_ml.engine import ROOT, WASM, Engine

TUNE = ROOT / ".scratch" / "svara-tune.wasm"

Plan = Callable[[float, int], float]


def steady(matra: float) -> Plan:
    return lambda _t, _k: matra


def ramp(bpm_from: float, bpm_to: float, seconds: float, start: float = 8.0) -> Plan:
    def plan(t: float, _k: int) -> float:
        share = min(max((t - start) / seconds, 0.0), 1.0)
        return 60.0 / (bpm_from + (bpm_to - bpm_from) * share)

    return plan


def step(matra: float, factor: float, at: int) -> Plan:
    """From matra `at` on, `factor` times the speed."""
    return lambda _t, k: matra / factor if k >= at else matra


def breathing(matra: float, depth: float, cycle: int) -> Plan:
    return lambda _t, k: matra * (1.0 + depth * float(np.sin(2 * np.pi * k / cycle)))


def brake(matra: float, per: float, at: int, over: int) -> Plan:
    """From matra `at` on, each matra is `per` times the one before, `over` times. It stays where one can tap."""
    return lambda _t, k: min(max(matra * per ** min(max(k - at, 0), over), 0.26), 1.4)


def wild(matra: float, spread: float, seed: int) -> Plan:
    """No beat: every gap is another."""
    gaps = matra * np.exp(np.random.default_rng([seed, 7]).normal(0.0, spread, 400))
    return lambda _t, k: float(gaps[k % 400]) if k > 4 else matra


@dataclass(frozen=True)
class Player:
    plan: Plan
    clock: float = 0.02
    """Spread of the inner clock, as a share of a matra."""
    hand: float = 0.008
    """Spread of the hand, seconds."""
    habit: float = -0.015
    """Lands this much after (or before) a beat they hear, seconds."""
    ear: float = 0.3
    """Share of a heard distance that goes into the next tap."""
    copies: float = 0.0
    """Share of the tabla's tempo that replaces their own, each matra. A leader has none."""
    miss: float = 0.0
    bounce: float = 0.0
    stray: float = 0.0
    delay: float = 0.045
    """How late the engine learns of a tap, seconds."""


@dataclass
class Session:
    """What happened, matra by matra."""

    player: list[float] = field(default_factory=list)
    """Where the player's own matra was, without the hand's error and the habit."""
    taps: list[float] = field(default_factory=list)
    tabla: list[float] = field(default_factory=list)
    plan: list[float] = field(default_factory=list)
    """The matra they meant."""
    ours: list[float] = field(default_factory=list)
    """The matra the tabla played at that moment."""
    leads: list[float] = field(default_factory=list)
    joined_at: int = 0

    def errors(self) -> np.ndarray[tuple[int], np.dtype[np.float64]]:
        """Tabla minus player, seconds, for every matra after it joined."""
        return np.asarray(self.tabla[self.joined_at :]) - np.asarray(self.player[self.joined_at :])

    def tempo_errors(self) -> np.ndarray[tuple[int], np.dtype[np.float64]]:
        return np.asarray(self.ours[self.joined_at :]) / np.asarray(self.plan[self.joined_at :]) - 1.0


def perform(
    player: Player,
    seconds: float,
    seed: int,
    join_after: int = 4,
    ways: dict[str, float] | None = None,
    rate: float = 48_000.0,
    follow: bool = True,
) -> Session:
    """One player and the engine, together until `seconds`.

    `ways` changes the follower's numbers, for the search only. Without `follow` the tabla hears the taps that start it
    and then keeps its own tempo, like a tabla app does.
    """
    rng = np.random.default_rng(seed)
    engine = Engine(mute=1, join_after=join_after, vary_every=0, rate=rate, file=TUNE if ways is not None else WASM)
    for name, value in (ways or {}).items():
        engine.way(name, value)
    s = Session(joined_at=join_after)
    heard: dict[int, float] = {}
    speeds: dict[int, float] = {}
    count = 0

    def run(until: float) -> None:
        nonlocal count
        for note in engine.skip(until):
            if note.what == "matra":
                heard[join_after + count] = note.time
                speeds[join_after + count] = 60.0 / note.data[3]
                count += 1

    own, matra = 0.5, player.plan(0.0, 0)
    k = 0
    while own < seconds:
        habit = player.habit if k > join_after else 0.0
        tap = own + habit + rng.normal(0.0, player.hand)
        run(tap + player.delay)
        counted_in = k > join_after  # a slip while counting in is another count, not a lost place
        if (follow or k < join_after) and (not counted_in or rng.random() >= player.miss):
            engine.hear(tap)
        if follow and rng.random() < player.bounce:
            engine.hear(tap + 0.035)
        if follow and counted_in and rng.random() < player.stray:
            engine.hear(tap + matra * rng.uniform(0.2, 0.8))
        s.player.append(own)
        s.taps.append(tap)
        s.plan.append(player.plan(own, k))
        s.leads.append(engine.state()["leads"])
        # they hear the tabla's beat, before their own or a little after, and only then plan the next one
        run(max(engine.now, own + 0.4 * matra))
        # the next matra: their own clock, their ear for the tabla, their will
        matra = player.plan(own, k + 1) if player.copies == 0.0 else matra
        ours = heard.get(k)
        if ours is not None and k > join_after and player.copies > 0.0 and k - 1 in heard:
            matra += player.copies * (ours - heard[k - 1] - matra)
        pull = player.ear * (ours - own) if ours is not None and k >= join_after else 0.0
        own += matra * (1.0 + rng.normal(0.0, player.clock)) + pull
        k += 1
    run(own + 0.5)
    n = min(len(s.player), join_after + count)
    s.player, s.taps, s.plan, s.leads = s.player[:n], s.taps[:n], s.plan[:n], s.leads[:n]
    s.tabla = [heard.get(i, float("nan")) for i in range(n)]
    s.ours = [speeds.get(i, float("nan")) for i in range(n)]
    return s
