// own=sets: he before the window full of televisions (own_tv.js). Rows: 0 he writes, the sets behind him; 1 he sticks the leaf on the window's frame.
import { make as sets, scene as from, faces } from './own_tv.js'; import { sign, PI, unseen } from './daykit.js';
const X = 200; export const make = async () => ({ ...await sets(), big: sign(3.7, 2.36, (await faces()).calm, '#000', '#000', { glow: 0.35 }) });
export function scene(c) {
  const r = c.row, k = c.t - c.rowAt, id = c.base.hero ? 'hero' : Object.keys(c.base)[0], F = from({ ...c, row: 1, rowAt: c.t }), th = { ...F.things, desk: { show: false }, back: { show: false }, big: { show: true, at: [X, 2.07, 0.05], turn: [0, 0, 0] } }, people = {}, B = c.base[id];
  if (B) people[id] = { ...c.carry(B, r ? { x: X - 1.5, z: 0.85, yaw: PI + 0.55 } : { x: X + 0.5, z: 3.6, yaw: 0.12 }), gaze: false, still: 1 };
  unseen(c, people); return { people, things: th, camera: r ? { p: [X - 3.5 + 0.1 * k, 1.6, 2.7], look: [X - 1.55, 1.5, 0.55], fov: 40 } : { p: [X + 0.35, 1.35, 6.5 - 0.12 * k], look: [X + 0.1, 1.55, 3.0], fov: 38 }, hide: ['kitchenDoor'] }; }
export { pictures } from './own_tv.js';
