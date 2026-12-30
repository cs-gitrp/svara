import type { Taal } from "./engine/svara";

export type Named = Taal & { id: string; name: string };

/**
 * Written the way teachers write them: X is sam, 0 is khali, numbers are claps. These are the thekas as they are commonly taught;
 * every gharana has its own turns. Rupak begins on its khali.
 */
export const TAALS: readonly Named[] = [
  { id: "teentaal", name: "Teentaal", theka: "X Dha Dhin Dhin Dha | 2 Dha Dhin Dhin Dha | 0 Dha Tin Tin Ta | 3 Ta Dhin Dhin Dha" },
  { id: "ektaal", name: "Ektaal", theka: "X Dhin Dhin | 0 DhaGe TiRaKiTa | 2 Tun Na | 0 Kat Ta | 3 DhaGe TiRaKiTa | 4 Dhin Na" },
  { id: "jhaptaal", name: "Jhaptaal", theka: "X Dhin Na | 2 Dhin Dhin Na | 0 Tin Na | 3 Dhin Dhin Na" },
  { id: "keherwa", name: "Keherwa", theka: "X Dha Ge Na Ti | 0 Na Ka Dhin Na" },
  { id: "rupak", name: "Rupak", theka: "0 Tin Tin Na | 1 Dhin Na | 2 Dhin Na" },
  { id: "dadra", name: "Dadra", theka: "X Dha Dhin Na | 0 Dha Tin Na" },
];

export const TEENTAAL: Named = TAALS[0];
