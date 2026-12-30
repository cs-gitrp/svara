/** What the shaders of the room share: the tones, and how a new colour runs through them from the place where it was touched. */

import { TONES } from "./tones";

/** How many colours can be on their way at once. */
export const WAVES = 3;

export const SHARED = `
${TONES.map((t, i) => `#define ${t.toUpperCase()} ${i}`).join("\n")}
uniform vec3 tones[${TONES.length * (WAVES + 1)}];
/** Each wave: where it began, and how far it has come, in pixels. */
uniform vec3 waves[${WAVES}];
float speck(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
float cloud(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(speck(i), speck(i + vec2(1, 0)), f.x), mix(speck(i + vec2(0, 1)), speck(i + vec2(1, 1)), f.x), f.y);
}
/** 1 where the colour has arrived. Its edge is dye creeping through felt, not a circle. */
float arrived(int w, vec2 px) {
  vec3 q = waves[w];
  if (q.z <= 0.0) return 0.0;
  float d = distance(px, q.xy);
  float ragged = (cloud(px * 0.012) - 0.5) * 130.0 + (cloud(px * 0.07) - 0.5) * 34.0;
  return smoothstep(0.0, 46.0, q.z - d + ragged * smoothstep(0.0, 240.0, q.z));
}
vec3 tone(int t, vec2 px) {
  vec3 c = tones[t];
  for (int w = 0; w < ${WAVES}; w++) c = mix(c, tones[t + (w + 1) * ${TONES.length}], arrived(w, px));
  return c;
}
vec3 screen(vec3 c) {
  c = clamp(c, 0.0, 1.0);
  return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
}
`;

export const WALL_VERTEX = `
in vec2 at;
void main() { gl_Position = vec4(at, 0.0, 1.0); }`;

export const WALL_FRAGMENT = `
out vec4 colour;
uniform vec2 size;
/** The lamp's pool on the wall: where and how wide. */
uniform vec3 lamp;
/** The horn's shadow: where, how wide, how dark. */
uniform vec4 shade;
uniform float unit;
void main() {
  vec2 px = vec2(gl_FragCoord.x, size.y - gl_FragCoord.y);
  vec3 wall = tone(WALL, px), glow = tone(GLOW, px), deep = tone(DEEP, px);
  float d = length((px - lamp.xy) * vec2(1.0, 1.15)) / lamp.z;
  vec3 c = mix(glow, wall, smoothstep(0.05, 0.85, d));
  c = mix(c, deep, 0.75 * smoothstep(0.75, 2.1, d));
  // felt: short fibres lying every way
  vec2 q = px / unit;
  float grain = cloud(q * vec2(0.9, 0.22)) + cloud(q.yx * vec2(0.8, 0.2) + 9.0) + 1.4 * cloud(q * 0.035) + 0.6 * speck(floor(px));
  c *= 1.0 + 0.052 * (grain - 1.95);
  float s = length((px - shade.xy) * vec2(1.0, 0.95)) / shade.z;
  c = mix(c, deep * 0.62, shade.w * (1.0 - smoothstep(0.35, 1.25, s)));
  colour = vec4(screen(c), 1.0);
}`;

/** The woollen things: one picture of light each, dyed here. */
export const THING_VERTEX = `
in vec2 at;
in vec4 where_; // middle, half size, turn
in vec4 what;   // picture, first dye, second dye, how much out of focus
in vec4 more;   // shadow, how much there, squash, which face of the drums (0 for none)
uniform vec2 size;
out vec2 uv;
out vec2 px;
flat out vec4 kind;
flat out vec3 also;
void main() {
  uv = at * vec2(0.5, -0.5) + 0.5;
  float c = cos(where_.w), s = sin(where_.w);
  vec2 q = vec2(at.x * (1.0 - more.z), -at.y * (1.0 + more.z)) * where_.z;
  px = where_.xy + vec2(c * q.x - s * q.y, s * q.x + c * q.y);
  kind = what;
  also = more.xyw;
  gl_Position = vec4(px / size * vec2(2.0, -2.0) + vec2(-1.0, 1.0), 0.0, 1.0);
}`;

export const THING_FRAGMENT = `
in vec2 uv;
in vec2 px;
flat in vec4 kind;
flat in vec3 also;
out vec4 colour;
uniform mediump sampler2DArray wool;
uniform mediump sampler2DArray cover;
/** For each of the two skins: how high its four movements stand; then the finger, its dent, and the shadow of the next hand. */
uniform vec4 beat[4];
/** Bessel's functions, which are the shapes a round skin moves in. Eight terms are plenty this near the middle. */
float bessel(int n, float x) {
  float q = -0.25 * x * x, term = n == 0 ? 1.0 : n == 1 ? 0.5 * x : 0.125 * x * x, sum = term;
  for (int k = 1; k < 8; k++) {
    term *= q / float(k * (k + n));
    sum += term;
  }
  return sum;
}
float height(vec2 p, vec4 moves, vec4 finger) {
  float r = length(p);
  float c = dot(p, normalize(finger.xy)) / max(r, 1e-3);
  vec2 d = p - finger.xy;
  return moves.x * bessel(0, 2.405 * r) + moves.y * bessel(1, 3.832 * r) * c + moves.z * bessel(2, 5.136 * r) * (2.0 * c * c - 1.0)
    + moves.w * bessel(0, 5.520 * r) - finger.z * 0.34 * exp(-dot(d, d) * 13.0);
}
void main() {
  vec3 at = vec3(uv, kind.x);
  float lit = 1.0;
  if (also.z > 0.0) {
    // a skin that moves: its slopes catch the light, and what lies on it goes with them
    vec2 p = (uv - 0.5) * vec2(2.0, -2.0) / 0.64;
    float r = length(p);
    if (r < 1.0) {
      int one = int(also.z) * 2 - 2;
      vec4 moves = beat[one], finger = beat[one + 1];
      float h = height(p, moves, finger);
      vec2 slope = vec2(height(p + vec2(0.02, 0.0), moves, finger), height(p + vec2(0.0, 0.02), moves, finger)) - h;
      slope *= 50.0 * smoothstep(1.0, 0.9, r);
      lit += clamp(dot(slope, vec2(0.62, -0.86)), -0.5, 0.45);
      at.xy += slope * vec2(-0.026, 0.026);
      vec2 d = p - finger.xy + vec2(-0.30, 0.42) * (1.0 - finger.w);
      lit *= 1.0 - 0.5 * finger.w * exp(-dot(d, d) * mix(5.0, 24.0, finger.w));
    }
  }
  if (also.x > 0.0) {
    float a = textureLod(cover, at, 3.4 + 1.4 * kind.w).r * also.x * also.y;
    colour = vec4(screen(tone(DEEP, px) * 0.42) * a, a);
    return;
  }
  vec3 l = kind.w > 0.0 ? textureLod(wool, at, kind.w).rgb : texture(wool, at, -0.6).rgb;
  float a = kind.w > 0.0 ? textureLod(cover, at, kind.w).r : texture(cover, at, -0.6).r;
  if (a < 0.004) discard;
  // what all three share is shine, and shine is white
  float shine = min(l.r, min(l.g, l.b));
  l -= shine;
  vec3 c = ((l.r * tone(int(kind.y), px) + l.g * tone(int(kind.z), px) + l.b * tone(PALE, px)) / 0.8 + shine) / a * lit;
  colour = vec4(screen(c), 1.0) * a * also.y;
}`;

/** Threads and lines of yarn: ribbons with a twist drawn on them. */
export const YARN_VERTEX = `
in vec4 at;   // x, y, along in pixels, across -1 to 1
in vec4 what; // half width, dye, shadow, how much there
uniform vec2 size;
out vec4 v;
flat out vec4 kind;
out vec2 px;
void main() {
  v = at;
  kind = what;
  px = at.xy;
  gl_Position = vec4(at.xy / size * vec2(2.0, -2.0) + vec2(-1.0, 1.0), 0.0, 1.0);
}`;

export const YARN_FRAGMENT = `
in vec4 v;
flat in vec4 kind;
in vec2 px;
out vec4 colour;
void main() {
  float x = v.w, w = kind.x;
  if (kind.z > 0.0) {
    float a = exp(-x * x * 5.0) * kind.z * kind.w;
    colour = vec4(screen(tone(DEEP, px) * 0.42) * a, a);
    return;
  }
  // the body of the yarn takes four fifths of the ribbon, stray fibres the rest
  float b = x / 0.78;
  float fuzz = cloud(vec2(v.z * 0.55, x * 2.5 + 7.0)) * 0.34;
  float a = 1.0 - smoothstep(0.86, 0.86 + 1.6 / w, abs(b) - fuzz * step(2.5, w));
  float round_ = sqrt(max(0.0, 1.0 - min(1.0, b * b)));
  float twist = 0.5 + 0.5 * sin((v.z / w + b * 1.25) * 2.1);
  float lit = 0.46 + 0.42 * round_ - 0.16 * b + 0.26 * twist * round_;
  lit *= 0.92 + 0.16 * cloud(vec2(v.z * 0.9, b * 6.0));
  colour = vec4(screen(tone(int(kind.y), px) * lit), 1.0) * a * kind.w;
}`;
