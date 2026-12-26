import assert from "node:assert/strict";
import { test } from "node:test";
import { contrast, PRESETS, tones } from "../src/room/tones";

test("words can be read in every colour somebody may choose", () => {
  for (const accent of [...PRESETS, ...Array.from({ length: 72 }, (_, i) => ({ hue: i * 5, strength: 1 }))]) {
    const t = tones(accent);
    for (const ground of [t.wall, t.glow] as const) assert.ok(contrast(t.ink, ground) >= 4.5, `ink at ${accent.hue}: ${contrast(t.ink, ground)}`);
    // the light around the edges of the room is the darkest place words stand on
    const edge = t.wall.map((v, i) => 0.55 * v + 0.45 * t.deep[i]) as unknown as typeof t.wall;
    assert.ok(contrast(t.ink, edge) >= 4.5, `the edge at ${accent.hue}: ${contrast(t.ink, edge)}`);
  }
});
