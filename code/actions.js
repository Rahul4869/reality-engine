// ACTIONS: reusable moves. Each takes time and returns joint numbers for Figure.apply.
import { K, E, seg, clamp, lerp, noise, blink, walk, ring } from './motion.js';
// always-on life: breath, weight, eyes
export function life(t, P, { blinks = [], darts = 1, seed = 0 } = {}) {
  P.breath = (P.breath || 0) + Math.sin(t * 2.4 + seed); P.side = (P.side || 0) + 0.012 * noise(t * 0.7, seed); P.hr = (P.hr || 0) + 0.02 * noise(t * 0.8, seed + 3); P.hp = (P.hp || 0) + 0.018 * noise(t * 0.9, seed + 5);
  P.blink = Math.max(P.blink || 0, blink(t, blinks)); if (darts && P.face) { const q = Math.floor(t * 2.3 + seed), h = v => { const s = Math.sin(v * 91.7) * 4373.1; return s - Math.floor(s) - 0.5; }, k = E.out(clamp((t * 2.3 + seed - q) * 6)); P.face = { ...P.face, px: P.face.px + 0.28 * darts * lerp(h(q - 1), h(q), k), py: P.face.py + 0.12 * darts * lerp(h(q + 7), h(q + 8), k) }; } return P; }
// walk + arms + head that bobs late
export function walking(t, o, P = {}) {
  const w = walk(t, o), W = w.w, k = w.on, late = walk(t - 0.07, o), a = s => { const q = -s * w.swing * W.arm; return { sw: W.armF * clamp(0.3 + k) + q, out: o.style === 'sneak' ? 0.16 : 0.14, el: lerp(0.35, W.el, clamp(0.25 + k)) + 0.25 * Math.max(q, 0), palm: o.style === 'sneak' ? [0, -1, 0.15] : undefined, wr: o.style === 'sneak' ? 0.75 + 0.22 * Math.sin(t * 7.9 + s) : 0.12 }; };
  const fin = s => ({ curl: [0.25, 0.3, 0.36, 0.42, 0.48].map((c, i) => c + 0.17 * Math.sin(t * 5.2 + i * 1.1 + s)), spread: 0.14 });
  return { x: w.x, z: w.z, yaw: w.yaw, dy: w.dy, roll: w.roll, hipYaw: w.hipYaw, tw: w.tw, lean: w.lean, side: -w.roll * 0.8, fL: w.L, fR: w.R, aL: a(1), aR: a(-1), gL: fin(1), gR: fin(-1), hp: W.lean * 0.35 + (late.dy - w.dy) * 2.2, jut: W.lean * 0.12, w, ...P };
}
// turn on the spot: eyes, head, chest, hips, then feet one after the other
export function turn(t, { x, z, from, to, t0, d = 0.55, width = 0.085, first = -1 }) {
  const D = to - from, pos = (yaw, s) => [x + s * width * Math.cos(yaw), 0, z - s * width * Math.sin(yaw)], S = (a, b, e) => seg(t, t0 + a * d, t0 + b * d, e);
  const root = from + D * S(0.12, 1.0, 'io') + D * 0.05 * ring(t, t0 + d * 0.95, 2.2, 6), foot = s => { const st = s === first ? [[0.02, 0.42, 0, 0.55], [0.66, 1.0, 0.55, 1]] : [[0.32, 0.74, 0, 1]]; let y = from, h = 0, p = pos(from, s); for (const [a, b, ya, yb] of st) { const k = S(a, b); if (k > 0) { y = from + D * lerp(ya, yb, k); const A = pos(from + D * ya, s), B = pos(from + D * yb, s); p = A.map((v, i) => lerp(v, B[i], k)); h = Math.sin(Math.PI * k) * 0.055; } } return { p: [p[0], h, p[2]], yaw: y, pitch: h * 6, toe: h * 3 }; };
  const hd = from + D * S(-0.16, 0.62, 'io') + D * 0.06 * ring(t, t0 + d * 0.6, 2.0, 5), cap = v => clamp(v, -1.35, 1.35);
  return { x, z, yaw: root, tw: clamp((from + D * S(0.0, 0.85) - root) * 0.8, -0.6, 0.6), hy: cap(hd - root), dy: -0.035 * Math.sin(Math.PI * S(0, 1, 'lin')), roll: 0.05 * Math.sin(Math.PI * 2 * S(0, 1, 'lin')), fL: foot(1), fR: foot(-1) };
}
export const stand = (x, z, yaw, o = {}) => { const w = o.width || 0.095, c = Math.cos(yaw), s = Math.sin(yaw), up = o.toes || 0; return { x, z, yaw, fL: { p: [x + w * c + 0.05 * s, 0, z - w * s + 0.05 * c], yaw: yaw + 0.2, pitch: up, toe: 0 }, fR: { p: [x - w * c + 0.05 * s, 0, z + w * s + 0.05 * c], yaw: yaw - 0.2, pitch: up, toe: 0 } }; };
export const fingers = (c, sp = 0.12) => ({ curl: Array.isArray(c) ? c : [c * 0.7, c, c, c, c], spread: sp });
export const shake = (t, t0, a, f = 9, d = 9) => t < t0 ? [0, 0] : [a * Math.exp(-d * (t - t0)) * Math.cos((t - t0) * f * 6.28), a * 0.8 * Math.exp(-d * (t - t0)) * Math.sin((t - t0) * f * 5.1 + 1)];
