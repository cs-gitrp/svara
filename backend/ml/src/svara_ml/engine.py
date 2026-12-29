"""The engine, from Python: the same WASM file the browser runs (ADR-0006)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import wasmtime

ROOT = Path(__file__).resolve().parents[4]
WASM = ROOT / "frontend" / "web" / "public" / "engine" / "svara.wasm"
TEENTAAL = "X Dha Dhin Dhin Dha | 2 Dha Dhin Dhin Dha | 0 Dha Tin Tin Ta | 3 Ta Dhin Dhin Dha"
WHAT = (
    "none",
    "heard",
    "joined",
    "matra",
    "stroke",
    "tihai",
    "round",
    "landed",
    "stopped",
    "struck",
    "sung",
    "held",
    "plucked",
)
SOURCES = {"tap": 0, "clap": 1, "drum": 2, "note": 3}
DIALS = {
    "sa": 0, "tanpura": 1, "first_string": 2, "tabla": 3, "join_after": 4, "own_before": 5, "own_after": 6,
    "air": 7, "mute": 8, "vary_every": 9, "jawari": 10, "voice": 11, "own_drum": 12, "round": 13,
}  # fmt: skip
FIELDS = 6
BLOCK = 128


@lru_cache(maxsize=2)
def _compiled(file: Path) -> tuple[wasmtime.Engine, wasmtime.Module]:
    config = wasmtime.Config()
    config.cranelift_opt_level = "speed"
    engine = wasmtime.Engine(config)
    return engine, wasmtime.Module(engine, file.read_bytes())


def fingerprint() -> str:
    """Which engine file was measured. Every results file carries this."""
    return hashlib.sha256(WASM.read_bytes()).hexdigest()


@dataclass(frozen=True)
class Note:
    what: str
    time: float
    data: tuple[float, float, float, float]


class Engine:
    """One player's engine. `now` moves only when `skip` or `play` is called."""

    def __init__(self, taal: str = TEENTAAL, rate: float = 48_000.0, file: Path = WASM, **dials: float) -> None:
        engine, module = _compiled(file)
        self._store = wasmtime.Store(engine)
        exports: Any = wasmtime.Instance(self._store, module, []).exports
        self._x: Any = exports(self._store)
        self.rate, self.now = float(rate), 0.0
        self._x["svara_begin"](self._store, float(rate))
        self.load(0, taal)
        for name, value in dials.items():
            self.set(name, value)

    def _view(self, where: str, count: int, kind: Any) -> np.ndarray[Any, Any]:
        at = self._x[where](self._store)
        size = count * np.dtype(kind).itemsize
        return np.frombuffer(self._x["memory"].read(self._store, at, at + size), dtype=kind)

    def load(self, slot: int, taal: str) -> None:
        text = taal.encode()
        at = self._x["svara_text_at"](self._store)
        self._x["memory"].write(self._store, text, at)
        wrong = self._x["svara_taal"](self._store, slot, len(text))
        if wrong:
            raise ValueError(f"taal not accepted ({wrong}): {taal}")

    def set(self, dial: str, value: float) -> None:
        self._x["svara_set"](self._store, DIALS[dial], float(value))

    def way(self, name: str, value: float) -> None:
        """Change one of the follower's numbers. Only in the build for the search (`core/build.sh --tune`)."""
        text = name.encode()
        self._x["memory"].write(self._store, text, self._x["svara_text_at"](self._store))
        if not self._x["svara_way"](self._store, len(text), float(value)):
            raise ValueError(f"no number called {name}")

    def hear(self, t: float, source: str = "tap", force: float = 0.8) -> None:
        self._x["svara_hear"](self._store, t, SOURCES[source], force)

    def listen(self, sound: np.ndarray[Any, Any], source: str | None = None, start: float = 0.0) -> list[Note]:
        """Give it a whole recording through the microphone, while it plays. What it heard comes back as notes."""
        piece, notes = 2048, []
        at = self._x["svara_mic_at"](self._store)
        x = np.asarray(sound, dtype=np.float32)
        for i in range(0, len(x), piece):
            part = x[i : i + piece]
            notes += self.skip(start + i / self.rate)
            self._x["memory"].write(self._store, part.tobytes(), at)
            self._x["svara_listen"](self._store, start + i / self.rate, len(part), SOURCES[source] if source else 9)
        return notes + self.skip(start + len(x) / self.rate + 0.2)

    def tihai(self) -> None:
        self._x["svara_tihai"](self._store)

    def stop(self) -> None:
        self._x["svara_stop"](self._store)

    def _notes(self, count: int) -> list[Note]:
        if not count:
            return []
        rows = self._view("svara_notes_at", count * FIELDS, np.float64).reshape(count, FIELDS).tolist()
        return [Note(WHAT[int(r[0])], r[1], (r[2], r[3], r[4], r[5])) for r in rows]

    def skip(self, until: float) -> list[Note]:
        """Run without keeping the sound."""
        notes: list[Note] = []
        while self.now < until:
            self.now = self._x["svara_skip"](self._store, self.now, until, self.rate)
            left = self._view("svara_state_at", 9, np.float64)[8]
            notes += self._notes(int(left))
        return notes

    def play(self, seconds: float) -> tuple[np.ndarray[Any, Any], list[Note]]:
        """Run and keep the sound, two channels."""
        blocks, notes = [], []
        for _ in range(int(np.ceil(seconds * self.rate / BLOCK))):
            count = self._x["svara_play"](self._store, self.now, BLOCK)
            left = self._view("svara_left_at", BLOCK, np.float32)
            blocks.append(np.stack([left, self._view("svara_right_at", BLOCK, np.float32)]))
            notes += self._notes(count)
            self.now += BLOCK / self.rate
        return np.concatenate(blocks, axis=1), notes

    def state(self) -> dict[str, float]:
        names = ("at", "speed", "matra", "sure", "habit", "leads", "note_hz", "lost")
        return dict(zip(names, self._view("svara_state_at", 9, np.float64)[:8].tolist(), strict=True))
