// own=wake: the alarm rings and he sits up on the edge of his own bed (place bedroom).
import { PI, unseen } from './daykit.js'; import { seg } from './motion.js';
export const make = () => ({});
export function scene(c) {
  const k = c.t - c.rowAt, id = c.base.hero ? 'hero' : 'you', B = c.base[id], people = {}, x = -1.1, z = 1.3, yaw = 0.8, s = Math.sin(yaw), q = Math.cos(yaw), w = seg(k, 0.35, 0.6, 'io');
  if (B) { const P = people[id] = { ...c.carry(B, { x, z, y: 0, yaw }), gaze: false, sit: { h: 0.6, k: 1 }, lean: 0.12, hp: 0.12, hy: 0.55 * w, eyes: w > 0.5 ? [-0.6, 0.6, 0.35] : [x + 2 * s, 0.9, z + 2 * q] };
    for (const [f, g] of [['fL', 1], ['fR', -1]]) P[f] = { ...P[f], p: [x + 0.46 * s + 0.12 * q * g, 0, z + 0.46 * q - 0.12 * s * g], yaw: yaw + 0.15 * g, pitch: 0 }; }
  void PI; unseen(c, people); return { people, things: {}, camera: { p: [0.75 - 0.06 * k, 1.4, 4.7 - 0.12 * k], look: [-0.8, 0.88, 1.0], fov: 36 } }; }
