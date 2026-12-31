// own=lone: he walks on towards us, she who walked with him stands far down the street and gets smaller.
import { unseen } from './daykit.js';
export const make = () => ({});
export function scene(c) {
  const k = c.t - c.rowAt, id = c.base.hero ? 'hero' : 'you', o = Object.keys(c.base).find(n => n !== id), people = {}, a = { x: -2.6, z: 2.0, yaw: Math.PI / 2 }, b = { x: 1.6, z: 2.0, yaw: Math.PI / 2 };
  if (c.base[id]) { const P = people[id] = { ...c.deed('walk', id, { from: a, to: b })(k + 0.6), gaze: false, face: 'sad' }; P.eyes = [P.x + 3, 1.25, 2.2]; } if (o) people[o] = { ...c.carry(c.base[o], { x: -6.6, z: 2.3, yaw: Math.PI / 2 }), gaze: false, still: 1, face: 'sad' };
  const x = people[id]?.x ?? 0; unseen(c, people); return { people, things: { bus: { show: false } }, camera: { p: [x + 3.1 + 0.1 * k, 1.5, 2.75], look: [x - 0.6, 1.33, 2.1], fov: 36 }, hide: ['kitchenDoor'] }; }
