import assert from "node:assert/strict";
import { test } from "node:test";
import { lean, worth } from "../src/room/drone";
import { plan } from "../src/room/plan";
import { called } from "../src/room/sa";
import { nearest, ON, Tanpura } from "../src/room/tanpura";

const GA = 386.3137;
const held = (place: number, ...off: number[]) => off.map((o) => ({ place, c: place + o }));

test("it names the note you are nearest to, and keeps to it through a shake", () => {
  assert.equal(Math.round(nearest(380)), 386);
  assert.equal(nearest(-3), 0);
  assert.equal(nearest(1190), 1200);
  assert.equal(nearest(-1204), -1200);
  // half way between flat Ga (316) and Ga (386): whichever it was before
  assert.equal(Math.round(nearest(352, 316)), 316);
  assert.equal(Math.round(nearest(350, nearest(386))), 386);
  // clearly the other one
  assert.equal(Math.round(nearest(375, 316)), 386);
});

test("a note is worth another try only when it leans the same way again and again", () => {
  assert.equal(worth([]), null);
  assert.equal(worth(held(GA, -30, -28)), null, "twice is not a habit");
  assert.equal(worth(held(GA, 8, -9, 11, -4)), null, "within what an ear forgives");
  assert.equal(worth(held(GA, 40, -35, 38, -41)), null, "now over, now under");
  const low = worth([...held(0, 2, -3, 4, 1), ...held(GA, -22, -25, 3, -24)]);
  assert.deepEqual([low?.place, low?.tries, low?.aside, low && Math.round(low.off)], [GA, 4, 3, -22]);
  // of two habits the bigger one
  assert.equal(worth([...held(204, 14, 15, 16), ...held(702, -30, -33, -31)])?.place, 702);
  // what you did long ago is forgiven
  assert.equal(worth(held(GA, -40, -40, -40, ...Array(8).fill(2))), null);
});

test("on it, a little, clearly", () => {
  assert.deepEqual([0, ON - 1, -(ON - 1), ON, -20, 30, -60].map((o) => Math.abs(lean(o)) * Math.sign(o || 1)), [0, 0, -0, 1, -1, 2, -2]);
});

test("a pitch has the name a piano gives it", () => {
  assert.deepEqual([called(440).name, called(440).off + 0], ["A4", 0]);
  assert.equal(called(138.59).name, "C♯3");
  assert.equal(called(261.63 * 2 ** (30 / 1200)).off, 30);
});

test("on every screen every string stays between the header and the words, for every voice", () => {
  for (const [w, h] of [[1440, 900], [1280, 720], [1920, 1080], [820, 1180], [390, 844], [360, 640], [320, 568]]) {
    for (const sa of [98, 138.59, 174.61, 233.08, 330, 415.3]) {
      const p = plan(w, h);
      const t = new Tanpura(true);
      t.tune(sa);
      t.come();
      t.sees(p);
      for (let i = 0; i < 400; i++) t.move(1 / 60);
      for (const c of [null, 0, 386, 702, 1200, 1586, -498]) {
        t.sing(c, sa);
        for (let i = 0; i < 400; i++) t.move(1 / 60);
        const lines = t.lines();
        // the string you are on is on the screen and clear of the words, whatever you sing
        if (c !== null) {
          const y = t.y(nearest(c));
          assert.ok(y >= p.loom.top && y <= p.loom.bottom + 1, `${w}x${h} Sa ${sa}, singing ${c}: at ${y.toFixed(0)}, room ${p.loom.top.toFixed(0)} to ${p.loom.bottom.toFixed(0)}`);
        }
        // high is high
        const down = [...lines].sort((a, b) => b.c - a.c).map((l) => l.y);
        assert.ok(down.every((y, i) => i === 0 || y >= down[i - 1] - 1e-6), "a higher note lies higher");
      }
    }
  }
});
