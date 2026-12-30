/**
 * The horn that listens. Seven petals out of a throat, and a neck. It is one shape with two ends: open it is a gramophone's horn,
 * folded it is Svara's mark, and the petals travel between the two like a fan. Everything is worked out in the vertex shader.
 */

const PETALS = 7;
const PETAL = 0;
const RIM = 1;
const NECK = 2;
const DOT = 3;

/** kind, and then: petal and neck (which, along, across), rim (which, across, around), dot (which end of the neck, up, around). */
export function shape(): { points: Float32Array; faces: Uint16Array } {
  const points: number[] = [];
  const faces: number[] = [];
  const sheet = (rows: number, columns: number, point: (r: number, c: number) => readonly number[]) => {
    const from = points.length / 4;
    for (let r = 0; r < rows; r++) for (let c = 0; c < columns; c++) points.push(...point(r / (rows - 1), c / (columns - 1)));
    for (let r = 0; r < rows - 1; r++) {
      for (let c = 0; c < columns - 1; c++) {
        const a = from + r * columns + c;
        faces.push(a, a + 1, a + columns, a + 1, a + columns + 1, a + columns);
      }
    }
  };
  for (let k = 0; k < PETALS; k++) {
    // closer together towards the rim, where it bends most, and towards the folds
    sheet(40, 25, (r, c) => [PETAL, k, 1 - (1 - r) ** 1.7, Math.sin((c - 0.5) * Math.PI)]);
    sheet(49, 9, (r, c) => [RIM, k, Math.sin((r - 0.5) * Math.PI), c]);
  }
  sheet(44, 17, (r, c) => [NECK, 0, r, c]);
  // one in the throat, and one that rounds the far end of the neck
  for (const end of [0, 1]) sheet(13, 25, (r, c) => [DOT, end, r, c]);
  return { points: new Float32Array(points), faces: new Uint16Array(faces) };
}

/** The mark, in its own units: the throat at 0, up is up. Shared by the shader and by the drawing in Mark.tsx. */
export const MARK = {
  from: -0.12,
  spread: 2.55,
  half: 0.215,
  inner: 0.3,
  short: 0.6,
  long: 1.12,
  tip: 0.2,
  gap: 0.028,
  dot: 0.16,
  neck: [[0, 0, 0], [-0.636, -0.273, 0], [-0.545, -0.886, 0], [0.318, -0.795, 0]],
  wide: [0.114, 0.08],
} as const;

const f = (n: number) => n.toFixed(5);

export const HORN_VERTEX = `
in vec4 at;
uniform vec2 size;
/** Where the throat is, in pixels from the top left; how big; how strong the perspective is. */
uniform vec4 place;
uniform mat3 turn;
uniform float fold[7];
uniform float sing[7];
uniform vec3 neck[4];
uniform vec2 wide;
uniform float dot_;
/** The pipe opens a little where it meets the box. */
uniform float foot;
out vec3 facing;
out vec3 how; // along, across, kind
out float folded;
out vec2 px;
const float TAU = 6.28318531;

vec3 petal(float k, float u, float v) {
  int i = int(k);
  float m = fold[i];
  float s = sing[i];
  // the horn
  float back = pow(abs(cos(v * 1.5707963)), 0.55);
  float grow = pow(clamp((u - 0.25) / 0.75, 0.0, 1.0), 1.6);
  float flare = 0.055 + 0.20 * pow(u, 1.5) + 0.72 * pow(u, 5.2);
  float r0 = flare * (1.0 - 0.17 * grow * (1.0 - back)) * (1.0 + 0.10 * s * grow * back);
  float z0 = 1.35 * (u - 0.10 * pow(u, 7.0)) + 0.11 * grow * grow * grow * (back - 0.6) - 0.20 * s * pow(u, 6.0) * back - 1.10;
  float a0 = ${f(MARK.from + MARK.spread / 2)} + (k - 3.0 + 0.5 * v) * TAU / 7.0;
  // the mark
  float long_ = mix(${f(MARK.short)}, ${f(MARK.long)}, k / 6.0) * (1.0 + 0.16 * s);
  float r1 = mix(${f(MARK.inner)}, long_, u);
  float shoulder = long_ - ${f(MARK.tip)};
  float half_ = ${f(MARK.half)} * mix(0.80, 1.0, (r1 - ${f(MARK.inner)}) / (long_ - ${f(MARK.inner)})) - ${f(MARK.gap)} / r1;
  float t = clamp((r1 - shoulder) / ${f(MARK.tip)}, 0.0, 1.0);
  float a1 = ${f(MARK.from)} + ${f(MARK.spread)} * k / 6.0 + v * half_ * sqrt(1.0 - t * t);
  float a = mix(a0, a1, m);
  float r = mix(r0, r1, m);
  return vec3(r * cos(a), r * sin(a), z0 * (1.0 - m));
}
vec3 bend(float t) {
  float q = 1.0 - t;
  return q * q * q * neck[0] + 3.0 * q * q * t * neck[1] + 3.0 * q * t * t * neck[2] + t * t * t * neck[3];
}
/** A pipe's skin: the way out from its middle. */
vec3 out_(vec3 along, vec3 up, float a) {
  vec3 side = normalize(cross(along, up));
  return cos(a) * side + sin(a) * cross(side, along);
}
void main() {
  float kind = at.x, k = at.y, u = at.z, v = at.w;
  vec3 p, n;
  folded = fold[int(k)];
  if (kind < 0.5) {
    p = petal(k, u, v);
    float e = 0.004;
    float su = u > 0.5 ? -1.0 : 1.0, sv = v > 0.0 ? -1.0 : 1.0;
    vec3 du = (petal(k, u + su * e, v) - p) * su, dv = (petal(k, u, v + sv * e) - p) * sv;
    n = cross(du, dv);
    n = dot(n, n) > 1e-16 ? normalize(n) : vec3(0.0, 0.0, 1.0);
    p = turn * p;
    n = turn * n;
    how = vec3(u, v, kind);
  } else if (kind < 1.5) {
    vec3 c = petal(k, 1.0, u);
    float s = u > 0.0 ? -1.0 : 1.0;
    vec3 along = normalize((petal(k, 1.0, u + s * 0.01) - c) * s);
    vec3 o = out_(along, vec3(0.0, 0.0, 1.0), v * TAU);
    p = turn * (c + o * 0.020 * (1.0 - fold[int(k)]));
    n = turn * o;
    how = vec3(1.0, u, kind);
  } else if (kind < 2.5) {
    vec3 c = bend(u);
    vec3 along = normalize(bend(min(u + 0.01, 1.0)) - bend(max(u - 0.01, 0.0)));
    vec3 o = out_(along, vec3(0.0, 0.05, 1.0), v * TAU);
    p = c + o * mix(wide.x, wide.y, u) * (1.0 + foot * smoothstep(0.94, 0.99, u));
    n = o;
    how = vec3(u, v, kind);
  } else {
    float up = (u - 0.5) * 3.14159265;
    n = vec3(cos(up) * cos(v * TAU), cos(up) * sin(v * TAU), sin(up));
    p = k < 0.5 ? neck[0] + n * dot_ : neck[3] + n * wide.y * smoothstep(0.6, 1.0, fold[0]);
    how = vec3(u, v, kind);
  }
  facing = n;
  float near = 1.0 / (1.0 - p.z * place.w);
  px = place.xy + vec2(p.x, -p.y) * place.z * near;
  gl_Position = vec4(px / size * vec2(2.0, -2.0) + vec2(-1.0, 1.0), -p.z * 0.22, 1.0);
}`;

export const HORN_FRAGMENT = `
in vec3 facing;
in vec3 how;
in float folded;
in vec2 px;
out vec4 colour;
uniform mediump sampler2DArray wool;
uniform float lacquer;
void main() {
  vec3 n = normalize(facing);
  if (n.z < 0.0) n = -n;
  vec3 l = texture(wool, vec3(n.xy * vec2(0.485, -0.485) + 0.5, lacquer)).rgb;
  float shine = min(l.g, l.b);
  float lit = max(l.r - shine, 0.0) / 0.8;
  bool rim = how.z > 0.5 && how.z < 1.5;
  vec3 dye = rim ? tone(GOLD, px) : tone(HORN, px);
  vec3 c = dye * lit;
  if (how.z < 0.5) {
    // the light doesn't reach into the throat or into the folds
    float in_ = smoothstep(0.02, 0.86, how.x);
    float fold_ = mix(1.0, smoothstep(-0.05, 0.34, 1.0 - abs(how.y)), 0.42 * how.x);
    c = mix(dye * dye * 0.16, c, in_) * fold_;
    shine *= in_ * fold_;
    // the lamp lies along the middle of a petal: one that turns its flat side to it glows, and isn't white all over
    float streak = exp(-how.y * how.y * 5.5) * (1.0 - smoothstep(0.86, 0.99, how.x));
    c += dye * shine * (1.0 - streak);
    shine *= streak;
  }
  if (how.z > 1.5 && how.z < 2.5) {
    float out_ = smoothstep(0.0, 0.2, how.x);
    c *= out_;
    shine *= out_;
  }
  if (how.z > 2.5) {
    // nobody sees where the sound comes from
    c = dye * dye * 0.10;
    shine = 0.0;
  }
  c += shine;
  float flat_ = smoothstep(0.55, 1.0, folded);
  c = mix(c, tone(INK, px), flat_);
  colour = vec4(screen(c), 1.0);
}`;
