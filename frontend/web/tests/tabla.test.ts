import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { cycle, empty, PHRASES, said, tihai } from "../src/bols";
import { around } from "../src/room/laya";
import { plan } from "../src/room/plan";
import { TAALS } from "../src/taals";

type Engine = {
  memory: WebAssembly.Memory;
  svara_begin(rate: number): void;
  svara_text_at(): number;
  svara_taal(slot: number, length: number): number;
};

test("the engine reads every taal the page offers", async () => {
  const bytes = await readFile(new URL("../public/engine/svara.wasm", import.meta.url));
  const engine = (await WebAssembly.instantiate(bytes)).instance.exports as unknown as Engine;
  engine.svara_begin(48_000);
  for (const { name, theka } of TAALS) {
    const text = new TextEncoder().encode(theka);
    new Uint8Array(engine.memory.buffer, engine.svara_text_at(), text.length).set(text);
    assert.equal(engine.svara_taal(0, text.length), 0, name);
  }
});

test("a taal has as many balls as beats, and each has its word", () => {
  const beats = { teentaal: 16, ektaal: 12, jhaptaal: 10, keherwa: 8, rupak: 7, dadra: 6 } as const;
  for (const { id, theka } of TAALS) {
    const n = beats[id as keyof typeof beats];
    assert.equal(said(theka).length, n, id);
    assert.equal(empty(theka).length, n, id);
    assert.equal(cycle(theka).matras, n, id);
  }
  assert.deepEqual(said("X DhaGe TiRaKiTa | 0 Kat -Ta"), ["Dhage", "Tirakita", "Kat", "Ta"]);
  assert.deepEqual(empty("X Dha Na | 0 Tin Na"), [false, false, true, true]);
});

test("a tihai says its phrase three times and its last word is on sam", () => {
  PHRASES.forEach((_, which) => {
    const all = tihai(24 * 9, 24 * 2, 24, which);
    const last = all.filter((s) => s.round === 2).at(-1);
    assert.ok(last && Math.abs(last.before - 1) < 1e-9, `${which}`);
    assert.equal(all.length % 3, 0);
  });
});

test("the balls lie at even distances on every necklace", () => {
  for (const [wide, high] of [[1440, 900], [1920, 1080], [1280, 720], [820, 1180], [390, 844], [360, 640], [430, 932]]) {
    const { ring } = plan(wide, high).laya;
    const at = Array.from({ length: 64 }, (_, i) => around(ring, i / 64));
    const gaps = at.map((p, i) => Math.hypot(p.x - at[(i + 1) % 64].x, p.y - at[(i + 1) % 64].y));
    assert.ok(Math.max(...gaps) / Math.min(...gaps) < 1.06, `${wide}x${high}: ${Math.max(...gaps) / Math.min(...gaps)}`);
  }
});

test("the necklace, its words and the drums stay in the room", () => {
  for (const [wide, high] of [[1440, 900], [1920, 1080], [1280, 720], [1180, 820], [1040, 900], [820, 1180], [768, 1024], [390, 844], [360, 640], [430, 932], [320, 568]]) {
    const { ring, words, faces } = plan(wide, high).laya;
    const where = `${wide}x${high}`;
    assert.ok(ring.x - ring.rx - words > 0 && ring.x + ring.rx + words < wide, where);
    assert.ok(ring.y - ring.ry - words > 0 && ring.y + ring.ry + words < high - 150, where);
    // the skins and their hoops, without the hair, don't cover the thread
    for (const f of faces) assert.ok(((Math.abs(f.x - ring.x) + 0.8 * f.size) / ring.rx) ** 2 < 1.12, where);
    const [a, b] = faces;
    assert.ok(Math.hypot(a.x - b.x, a.y - b.y) > 0.8 * (a.size + b.size), where);
  }
});
