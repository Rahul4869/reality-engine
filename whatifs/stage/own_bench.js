// own=bench: two old people on ONE bench of the park. Rows: 0 both, he speaks to her; 1 nearer, his hand goes onto hers; 2 her face; 3 they lean together, his arm round her.
import { seg } from './motion.js'; import { throwTo } from './own_rush.js'; import { unseen } from './daykit.js';
export const make = () => ({});
export function scene(c) {
  const r = c.row, k = c.t - c.rowAt, [p, q] = Object.keys(c.base), th = { bus: { show: false } }, people = {}, Z = 0.55, near = r === 3 ? seg(k, 0, 0.45, 'io') : 0; let camera;
  const sit = (n, x, yaw, o = {}) => { const B = c.base[n], P = people[n] = { ...c.carry(B, { x, z: Z, yaw }), gaze: false, still: 1, sit: { h: 0.46, k: 1 }, ...o }; for (const [f, s] of [['fL', 1], ['fR', -1]]) if (P[f]) P[f] = { ...P[f], p: [x + 0.1 * s, P[f].p[1], Z + 0.44] }; for (const h of ['hL', 'hR', 'aL', 'aR']) delete P[h]; return P; };
  const A = p && sit(p, -0.31 + 0.05 * near, 0.35 - 0.2 * near, { hy: 0.45 - 0.3 * near, hr: -0.24 * near }), L = q && sit(q, 0.31 - 0.05 * near, -0.3 + 0.2 * near, { hy: r === 0 ? 0.1 : -0.45 * (r === 2 ? seg(k, 0.1, 0.4) : 1) + 0.3 * near, hr: 0.24 * near });
  if (A) A.eyes = [0.31, 1.12, Z + 0.15]; if (L) L.eyes = r === 0 ? [0.5, 0.9, 3.5] : [-0.31, 1.15, Z + 0.15];
  if (r > 0 && r < 3) { const w = r === 1 ? seg(k, 0.1, 0.5, 'io') : 1; if (L) { L.hR = [{ w: 1, p: [0.17, 0.62, Z + 0.3], dir: [-0.3, -0.1, 0.9], nor: [0, -1, 0] }]; } if (A) A.hL = [{ w, p: [0.13, 0.68, Z + 0.3], dir: [0.6, -0.15, 0.7], nor: [0, -1, 0] }]; }
  if (r === 0 && A) { const J = [0.1, 0.6, 1.1].map(a => throwTo(k, a, a + 0.24)), n = J[0] + J[1] + J[2], tap = Math.sin(Math.PI * (n % 1)); A.hR = [{ w: 1, p: [-0.62 - 0.05 * n, 0.95 + 0.16 * n + 0.12 * tap, Z + 0.42], dir: [-0.1, 0.95, 0.2], nor: [0, 0, 0.9] }]; A.gR = { curl: [0.9, 0.03, n > 0.9 ? 0.05 : 1.35, n > 1.9 ? 0.05 : 1.4, 1.4], spread: 0.12 }; A.lean = 0.1 * tap; A.hr = 0.1 * Math.sin(k * 7); if (L) { L.hr = 0.12 * Math.sin(k * 5); L.hy = -0.45; L.eyes = [-0.31, 1.15, Z + 0.15]; } }      // three buses: one, two, three fingers
  if (r === 3 && A) A.hL = [{ w: near, p: [0.46, 0.98, Z + 0.06], dir: [0.5, -0.5, 0.4], nor: [-0.8, 0, -0.5] }];
  if (r === 0) camera = { p: [0.3 - 0.12 * k, 1.28, 3.35], look: [-0.05, 1.0, Z], fov: 34 }; else if (r === 1) camera = { p: [-0.35, 1.3, 3.3], look: [0, 0.95, Z], fov: 33 }; else if (r === 2) camera = { p: [-0.25, 1.25, 2.5 - 0.06 * k], look: [0.26, 1.1, Z], fov: 27 }; else camera = { p: [0.1, 1.25, 3.2 - 0.12 * k], look: [0, 1.02, Z], fov: 32 };
  unseen(c, people); return { people, things: th, camera }; }
