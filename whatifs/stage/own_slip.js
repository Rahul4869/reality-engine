// own=slip: at the barber's: a customer sits before us with a bald stripe across the hair, the barber behind holds the machine up and looks at what it did. One row.
import { seg } from './motion.js'; import { unseen, kit } from './daykit.js'; import { clippers } from './things_film1.js';
export const make = () => { const m = clippers(); return { machine: m, seat: kit(k => k.box(0.56, 0.1, 0.5, '#c0392b', 0, 0.42, 0, { sh: '#8e2430' }).cyl(0.06, 0.06, 0.36, '#9aa0ac', 0, 0.2, 0, { s: 12 }).cyl(0.26, 0.28, 0.05, '#565b62', 0, 0.03, 0, { s: 18 })) }; };
export function scene(c) {
  const k = c.t - c.rowAt, id = Object.keys(c.base).find(n => n !== 'barber'), A = c.base[id], B = c.base.barber, people = {}, x = 0.7, z = 4.4, th = {}, up = seg(k, 0.02, 0.22, 'back');
  if (A) { const P = people[id] = { ...c.carry(A, { x, z, yaw: 0 }), gaze: false, still: 1, sit: { h: 0.4, k: 1 }, face: k < 0.45 ? 'calm' : 'scared', eyes: k < 0.45 ? [x, 1.2, z + 4] : [x - 0.6, 2.2, z + 1.5], hp: 0.14 }; for (const [f, s] of [['fL', 1], ['fR', -1]]) if (P[f]) P[f] = { ...P[f], p: [x + 0.12 * s, P[f].p[1], z + 0.46] }; for (const n of ['hL', 'hR', 'aL', 'aR']) delete P[n]; }
  const at = [x + 0.2, 1.5 + 0.16 * up, z - 0.06];
  if (B) { const P = people.barber = { ...c.carry(B, { x: x + 0.52, z: z - 0.34, yaw: -0.12 }), gaze: false, still: 1, eyes: k < 0.55 ? [x, 1.4, z] : [x + 0.4, 1.6, z + 4], hp: 0.12 }; for (const n of ['hL', 'hR', 'aL', 'aR']) delete P[n]; P.hR = [{ w: 1, p: [at[0] + 0.03, at[1] - 0.06, at[2] - 0.07], dir: [-0.15, 0.95, 0.2], nor: [-0.2, -0.1, 0.97] }]; P.gR = { curl: [0.7, 0.9, 0.95, 1, 1], spread: 0.02 }; }
  th.machine = { show: true, at: [at[0], at[1] - 0.08, at[2]], turn: [0, 0.15, 0.1] }; th.seat = { show: true, at: [x, 0, z] };
  unseen(c, people); return { people, things: th, camera: { p: [x + 0.3, 1.46, z + 2.35 - 0.1 * k], look: [x + 0.26, 1.4, z - 0.1], fov: 36 } }; }
