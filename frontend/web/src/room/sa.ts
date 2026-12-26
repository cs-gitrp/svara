/** Your Sa: found once, kept on this computer, and the same for the drone and the drums. */

const KEPT = "svara.sa";
/** C sharp, where many tanpuras for a low voice are tuned. */
export const FIRST = 138.59;
const LETTERS = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"] as const;

export function mine(): number | null {
  const hz = Number(localStorage.getItem(KEPT));
  return hz >= 60 && hz <= 600 ? hz : null;
}
export const keep = (hz: number): void => localStorage.setItem(KEPT, hz.toFixed(2));

/** What a piano would call it, and how many cents off. */
export function called(hz: number): { name: string; off: number } {
  const n = 12 * Math.log2(hz / 440) + 69;
  const near = Math.round(n);
  return { name: `${LETTERS[((near % 12) + 12) % 12]}${Math.floor(near / 12) - 1}`, off: Math.round((n - near) * 100) };
}
