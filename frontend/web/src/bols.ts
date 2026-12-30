/** The engine's spellings, in its order (SPELLINGS in core/svara-core/src/taal.rs). A `stroke` note names one by its number. */
export const SPELLINGS = [
  "Dha", "Dhin", "Dhi", "Na", "Ta", "Tin", "Tu", "Tun", "Ti", "Te", "Ra", "Re", "Ge", "Ghe", "Gi", "Ga", "Ka", "Ke", "Ki", "Kat", "Di",
] as const;
export type Bol = (typeof SPELLINGS)[number];

export type Stroke = {
  /** Matras from the beginning. */
  at: number;
  /** Matras until the next stroke. */
  lasts: number;
  bol: Bol;
  /** Which of the baked letters is written for it. */
  letter: string;
};
export type Cycle = { matras: number; vibhags: number[]; strokes: Stroke[] };

/** How a bol is written: तिट and तिरकिट end in ट, कत in त, and in a quick run the vowels are short. */
export function letterOf(bol: Bol, before: Bol | null): string {
  if (!before) return bol;
  if (bol === "Ta") return ["Ti", "Te", "Ki", "Ke"].includes(before) ? "tta" : "ta";
  return bol === "Na" ? "na" : bol === "Di" ? "di" : bol;
}

/** Reads a theka the way the engine does, for the screen: which bol falls on which matra. */
export function cycle(theka: string): Cycle {
  const strokes: Stroke[] = [];
  const vibhags: number[] = [];
  let matra = 0;
  for (const part of theka.split("|")) {
    const words = part.trim().split(/\s+/);
    if (/^[X0-9]+$/.test(words[0])) words.shift();
    vibhags.push(words.length);
    for (const word of words) {
      const pieces = word.match(/[A-Z][a-z]*|-/g) ?? [];
      let before: Bol | null = null;
      pieces.forEach((p, i) => {
        if (!(SPELLINGS as readonly string[]).includes(p)) return;
        const bol = p as Bol;
        strokes.push({ at: matra + i / pieces.length, lasts: 0, bol, letter: letterOf(bol, before) });
        before = bol;
      });
      matra += 1;
    }
  }
  strokes.forEach((s, i) => {
    s.lasts = (strokes[i + 1]?.at ?? matra) - s.at;
  });
  return { matras: matra, vibhags, strokes };
}

/** What each hand does. `na` rim, `tin` open, `tun` centre, `te` and `re` flat on the black; `ge` open bass, `ka` the slap. */
export type RightHand = "na" | "tin" | "tun" | "te" | "re";
export type LeftHand = "ge" | "ka";
export const HANDS: Record<Bol, { right?: RightHand; left?: LeftHand }> = {
  Dha: { right: "na", left: "ge" }, Dhin: { right: "tin", left: "ge" }, Dhi: { right: "tin", left: "ge" },
  Na: { right: "na" }, Ta: { right: "na" }, Tin: { right: "tin" }, Tu: { right: "tun" }, Tun: { right: "tun" },
  Ti: { right: "te" }, Te: { right: "te" }, Ra: { right: "re" }, Re: { right: "re" }, Di: { right: "tun" },
  Ge: { left: "ge" }, Ghe: { left: "ge" }, Gi: { left: "ge" }, Ga: { left: "ge" },
  Ka: { left: "ka" }, Ke: { left: "ka" }, Ki: { left: "ka" }, Kat: { left: "ka" },
};

/** The engine's tihai phrases, in its order (PHRASES in core/svara-core/src/tihai.rs), and its ticks in a matra. */
export const PHRASES = [
  "Dha -Dha", "TiTa Dha", "Dha TiRaKiTa Dha", "TiRaKiTa DhaTi Dha", "TiTa KaTa GaDi GiNa Dha", "DhaTi DhaGe TiNa KaTa Dha",
] as const;
export const TICKS = 24;

/** The strokes of a tihai, in matras before the sam it lands on. The numbers are those of the engine's `tihai` note. */
export function tihai(before: number, length: number, rest: number, which: number): (Omit<Stroke, "at"> & { before: number; round: number })[] {
  const written = cycle(PHRASES[which] ?? PHRASES[0]).strokes;
  const last = written[written.length - 1].at;
  const scale = length / TICKS / last;
  return [0, 1, 2].flatMap((round) =>
    written.map((s) => ({
      before: (before - round * (length + rest)) / TICKS - s.at * scale,
      // the last stroke of a phrase rings through the rest
      lasts: s.at === last ? rest / TICKS : s.lasts * scale,
      bol: s.bol,
      letter: s.letter,
      round,
    })),
  );
}

/** What is said on each matra, as one word: "Dha", "Dhage", "Tirakita". */
export const said = (theka: string): string[] =>
  theka.split("|").flatMap((part) => part.trim().split(/\s+/).filter((w) => !/^[X0-9]+$/.test(w)))
    .map((w) => w.replaceAll("-", "").replace(/(?!^)[A-Z]/g, (c) => c.toLowerCase()));

/** Which matras are khali, the empty part of the cycle: the hand is waved there and not clapped. */
export const empty = (theka: string): boolean[] =>
  theka.split("|").flatMap((part) => {
    const [sign, ...words] = part.trim().split(/\s+/);
    return words.map(() => sign.includes("0"));
  });
