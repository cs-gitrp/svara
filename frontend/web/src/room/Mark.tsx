/** The mark, drawn from the same numbers as the horn that folds into it. One colour, one filled shape. */

import { MARK } from "./horn";

type P = readonly [number, number];
const path = (points: readonly P[]) => `M${points.map(([x, y]) => `${(x * 44).toFixed(2)} ${(-y * 44).toFixed(2)}`).join("L")}Z`;

function petal(k: number): P[] {
  const long = MARK.short + ((MARK.long - MARK.short) * k) / 6;
  const middle = MARK.from + (MARK.spread * k) / 6;
  const shoulder = long - MARK.tip;
  const half = (r: number) =>
    (MARK.half * (0.8 + (0.2 * (r - MARK.inner)) / (long - MARK.inner)) - MARK.gap / r) * Math.sqrt(Math.max(0, 1 - Math.max(0, (r - shoulder) / MARK.tip) ** 2));
  const edge = Array.from({ length: 40 }, (_, i) => {
    const r = MARK.inner + (long - MARK.inner) * (1 - (1 - i / 39) ** 2);
    return [r, half(r)] as const;
  });
  const at = (r: number, a: number): P => [r * Math.cos(middle + a), r * Math.sin(middle + a)];
  return [...edge.map(([r, h]) => at(r, -h)), ...edge.reverse().map(([r, h]) => at(r, h))];
}

function neck(): P[] {
  const [a, b, c, d] = MARK.neck;
  const line = Array.from({ length: 41 }, (_, i) => {
    const t = i / 40;
    const q = 1 - t;
    return [0, 1].map((n) => q ** 3 * a[n] + 3 * q * q * t * b[n] + 3 * q * t * t * c[n] + t ** 3 * d[n]) as unknown as P;
  });
  const side = (s: number) =>
    line.map(([x, y], i): P => {
      const [p, n] = [line[Math.max(0, i - 1)], line[Math.min(40, i + 1)]];
      const l = Math.hypot(n[0] - p[0], n[1] - p[1]);
      const w = MARK.wide[0] + ((MARK.wide[1] - MARK.wide[0]) * i) / 40;
      return [x - ((n[1] - p[1]) / l) * w * s, y + ((n[0] - p[0]) / l) * w * s];
    });
  const [end, w] = [line[40], MARK.wide[1]];
  const turn = Math.atan2(end[1] - line[39][1], end[0] - line[39][0]);
  const cap = Array.from({ length: 11 }, (_, i): P => {
    const a_ = turn + Math.PI / 2 - ((i + 1) / 12) * Math.PI;
    return [end[0] + w * Math.cos(a_), end[1] + w * Math.sin(a_)];
  });
  return [...side(1), ...cap, ...side(-1).reverse()];
}

const round = Array.from({ length: 36 }, (_, i): P => [MARK.dot * Math.cos((i / 18) * Math.PI), MARK.dot * Math.sin((i / 18) * Math.PI)]);
export const PATH = [...Array.from({ length: 7 }, (_, k) => path(petal(k))), path(neck()), path(round)].join("");

export function Mark({ className }: { className?: string }) {
  return (
    <svg viewBox="-46 -53 98 98" className={className} aria-hidden="true">
      <path d={PATH} fill="currentColor" />
    </svg>
  );
}
