// own=chair: the great chair of the mayor's room, place mayor. Rows: 0 the mayor steps aside and his hand offers the chair; 1 the visitor swings into it from the side and lands; 2 it sinks with him until only his hair is seen over the desk, and the mayor's eyes follow him down.
import { seg, lerp } from './motion.js'; import { unseen } from './daykit.js';
export const make = () => ({});
const DOWN = 0.6, HANDS = ['hL', 'hR', 'aL', 'aR'], POINT = { curl: [0.9, 0.03, 1.35, 1.4, 1.4], spread: 0.02 };
export function scene(c) {
  const r = c.row, k = c.t - c.rowAt, id = c.base.hero ? 'hero' : 'you', B = c.base[id], M = c.base.mayor, people = {}, said = c.says.filter(w => w.who === 'mayor' && w.t0 >= c.rowAt - 0.05), t0 = said.length ? said[said.length - 1].t0 - c.rowAt : 0.7;
  const q = r < 2 ? 0 : seg(k, t0, t0 + DOWN, 'in'), open = 0.1 + 0.9 * q, h = 0.62 - 0.5 * open, ring = u => u > 0 ? Math.exp(-9 * u) * Math.cos(28 * u) : 0, bump = r === 1 ? -0.05 * ring(k - 0.62) : r === 2 && q >= 1 ? 0.03 * ring(k - t0 - DOWN) : 0;
  const seated = (P, dy = 0) => { P.sit = { h: h + bump + dy, k: 1 }; for (const [f, s] of [['fL', 1], ['fR', -1]]) if (P[f]) P[f] = { ...P[f], p: [0.13 * s, P[f].p[1], 2.44], yaw: 0 }; for (const [n, s] of [['hL', 1], ['hR', -1]]) P[n] = [{ w: 1, p: [0.36 * s, h + bump + 0.36, 2.16], dir: [0, 0, 1], nor: [0, -1, 0] }]; };
  const body = (P0, to, o) => { const P = { ...c.carry(P0, to), gaze: false, still: 1, ...o }; for (const n of HANDS) delete P[n]; return P; };
  let camera;
  if (r === 0) { const s = seg(k, 0.12, 0.5, 'io');
    if (M) { const P = people.mayor = body(M, { x: lerp(0.22, 1.08, s), z: 2.0, y: 0.03 * Math.sin(Math.PI * s), yaw: -0.1 }, { eyes: [-0.6, 1.5, 4.4], hp: 0.12 * s, lean: 0.1 * s }); P.hR = [{ w: seg(k, 0.3, 0.6), p: [0.62, 1.12, 2.3], dir: [-0.85, -0.2, 0.3], nor: [0.1, 0.9, 0.3] }]; }
    if (B) people[id] = body(B, { x: -0.62, z: 3.95, yaw: Math.PI - 0.35 }, { eyes: [0.6, 1.5, 2.0] });
    camera = { p: [0.1, 1.55, 5.75 - 0.15 * k], look: [0.35, 1.36, 2.2], fov: 32 }; }
  else { const s = r === 1 ? seg(k, 0.12, 0.62, 'in') : 1;
    if (B) { const P = people[id] = body(B, { x: lerp(-1.05, 0, s), z: lerp(2.0, 1.98, s), y: r === 1 ? 0.34 * Math.sin(Math.PI * Math.min(1, s)) : 0, yaw: lerp(1.2, 0, s) }, { face: r === 1 ? (k < 0.62 ? 'happy' : 'proud') : k < t0 ? 'proud' : 'surprised', eyes: r === 1 || k < t0 ? [0.3, 1.4, 6] : [0.2, 1.3 + 0.5 * q, 6] }); if (s >= 1) seated(P, -0.1 * q); else P.sit = { h: 0.57, k: 0.75 * s }; }
    if (M) { const P = people.mayor = body(M, { x: 1.06, z: 2.02, yaw: -0.22 }, { eyes: r === 1 ? [lerp(-1.05, 0, s), 1.4, 2.3] : [0.05, h + 0.72, 2.3], hy: -0.22, hp: 0.05 + 0.2 * q }); if (r === 2) { P.hR = [{ w: seg(k, 0.05, 0.3), p: [0.74, 1.12, 2.36], dir: [-0.5, -0.65, 0.3], nor: [-0.4, 0.2, -0.9] }]; P.gR = POINT; } }
    camera = r === 1 ? { p: [0.1, 1.42, 6.0 - 0.14 * k], look: [0.1, 1.24, 2.0], fov: 32 } : { p: [0.42, 1.36, 5.5 - 0.12 * k], look: [0.42, 1.24, 2.0], fov: 32 }; }
  unseen(c, people); return { people, things: { chair: { open } }, camera }; }
