// own=fish: the waiter holds a plate up to us; the fish on it turns its eye from him to us. One row.
import { seg, lerp } from './motion.js'; import { unseen } from './daykit.js'; import { fishplate } from './things_film1.js';
export const make = () => { const f = fishplate(); f.root.scale.setScalar(1.3); return { fish: { root: f.root, set: f.eye } }; };
export function scene(c) {
  const k = c.t - c.rowAt, B = c.base.waiter, people = {}, x = -0.2, z = 6.3, up = seg(k, 0, 0.18, 'back'), at = [x + 0.03, 1.16 + 0.1 * up, z + 0.46];
  if (B) { const P = people.waiter = { ...c.carry(B, { x, z, yaw: 0.04 }), gaze: false, still: 1, eyes: k < 0.62 ? [x + 0.5, 1.5, z + 3] : [at[0], at[1], at[2]], hp: 0.04 }; for (const n of ['hL', 'hR', 'aL', 'aR']) delete P[n]; for (const [n, s] of [['hL', 1], ['hR', -1]]) P[n] = [{ w: 1, p: [at[0] + 0.25 * s, at[1] - 0.05, at[2] - 0.02], dir: [-0.45 * s, 0.1, 0.88], nor: [-0.25 * s, 0.95, 0] }]; }
  unseen(c, people); return { people, things: { fish: { show: true, at, turn: [0.55, -0.06, 0], set: lerp(-1, 0.25, seg(k, 0.42, 0.6)) } }, camera: { p: [x + 0.05, 1.58, z + 2.12 - 0.1 * k], look: [x + 0.03, 1.47, z + 0.3], fov: 35 } }; }
