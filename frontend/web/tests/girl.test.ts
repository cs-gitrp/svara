import assert from "node:assert/strict";
import { test } from "node:test";
import { clapping, Girl, hands, towards, TWOS } from "../src/room/girl";
import { TAALS } from "../src/taals";

const HER = { x: 700, y: 780, size: 140 };
const go = (g: Girl, seconds: number, each?: (t: number) => void) => {
  for (let i = 0; i < seconds * 60; i++) {
    each?.(i / 60);
    g.think(1 / 60, HER, 460, null, []);
    for (let k = 0; k < 4; k++) g.move(1 / 240);
  }
};
const there = () => {
  const g = new Girl();
  g.come();
  go(g, 5);
  return g;
};

test("she claps where the taal claps, and waves where it is empty", () => {
  const of = Object.fromEntries(TAALS.map((t) => [t.id, hands(t.theka)]));
  assert.deepEqual(of.teentaal.map((p) => p.at), [0, 4, 8, 12]);
  assert.deepEqual(of.teentaal.map((p) => p.empty), [false, false, true, false]);
  assert.deepEqual(of.rupak.map((p) => [p.at, p.empty]), [[0, true], [3, false], [5, false]]);
  assert.equal(clapping(0.03, false)?.left, "near");
  assert.equal(clapping(0, false)?.left, "clap");
  assert.equal(clapping(-0.05, true)?.left, "out");
  assert.equal(clapping(1, false), null);
});

test("a clap is drawn on its beat, not a drawing later", () => {
  for (const matra of [0.3, 0.6, 1.1]) {
    const g = there();
    g.does = "keeps";
    const parts = hands(TAALS[0].theka);
    let clap = Number.NaN;
    go(g, 4.5 * matra, (t) => {
      if (Number.isNaN(clap) && t > matra && g.look.left === "clap") clap = t;
      g.keep(t / matra, matra, parts, 16);
    });
    // what is drawn was decided one frame before: the clap of the fifth matra
    assert.ok(Math.abs(clap - 4 * matra) <= 2.1 / 60, `${matra}: ${clap - 4 * matra}`);
  }
});

test("she comes up from behind the box, and is drawn fifteen times a second", () => {
  const g = new Girl();
  assert.ok(g.away);
  g.come();
  go(g, 0.3);
  assert.ok(g.look.down > 1.9, "first only her hands");
  go(g, 0.7);
  assert.ok(g.look.down > 0.7 && g.look.down < 1.3, "then her eyes");
  go(g, 4);
  assert.ok(g.look.down < 0.02);
  let drawings = 0;
  let last = g.look;
  go(g, 2, () => {
    if (g.look !== last) drawings += 1;
    last = g.look;
  });
  assert.ok(Math.abs(drawings - 2 * TWOS) <= 1, String(drawings));
});

test("her hand is as high as your note, and she stands still when it is in tune", () => {
  const g = there();
  g.does = "hears";
  const high: string[] = [];
  for (const c of [0, 1200]) {
    go(g, 1.2, () => g.hear(c === 0 && g.look.left === "rest" ? 0 : c, 0.6));
    high.push(g.look.left);
  }
  assert.ok(high[0] < high[1] && high.every((h) => h.startsWith("note")), high.join());
  assert.equal(g.look.eyes, "shut");
  const moves = (calm: number, off: number) => {
    const tilts: number[] = [];
    go(g, 1.5, () => {
      Object.assign(g, { note: 0.5, calm, off });
      tilts.push(g.look.tilt);
    });
    const late = tilts.slice(30);
    return Math.max(...late) - Math.min(...late);
  };
  assert.ok(moves(0, 5) > 0.02, "off, she trembles");
  assert.ok(moves(1, 0) < 0.004, "in tune, she doesn't");
});

test("she looks where something is", () => {
  const right = towards({ x: 700, y: 600 }, { x: 1300, y: 200 }, 460);
  assert.ok(right.yaw > 0.5 && right.pitch > 0.2);
  assert.ok(towards({ x: 700, y: 600 }, { x: 100, y: 600 }, 460).yaw < -0.5);
});

test("nobody there for a while, and she sleeps; somebody comes, and she wakes", () => {
  const g = there();
  go(g, 60);
  assert.equal(g.does, "sleeps");
  assert.equal(g.look.eyes, "shut");
  g.stir();
  assert.equal(g.does, "rests");
});

test("with less motion she is simply there and nothing swings", () => {
  const g = new Girl(true);
  g.come();
  go(g, 0.2);
  assert.equal(g.look.down, 0);
  go(g, 3);
  assert.equal(g.look.sway, 0);
  assert.equal(g.look.rise, 0);
});
