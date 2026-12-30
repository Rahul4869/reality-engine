// own=pulled: she who walked beside him is dragged off backwards by the rule: one arm still out to us, her heels skid, she is gone down the street.
import { lerp } from './motion.js'; import { PI, unseen } from './daykit.js'; import { throwTo } from './own_rush.js';
export const make = () => ({});
export function scene(c) {
  const k = c.t - c.rowAt, n = c.base.nina ? 'nina' : Object.keys(c.base)[0], u = Math.max(0, k - 0.22), go = 0.35 * throwTo(k, 0.04, 0.3) + 3.4 * u * u, x = -1.6 - 0.25 * go, z = 6.1 - 0.12 * go, X = x - go, people = {}, P = people[n] = { ...c.carry(c.base[n], { x: X, z, yaw: PI / 2 - 0.25 }), gaze: false, still: 1, face: 'scared', card: 'shocked', lean: 0.32 * throwTo(k, 0.1, 0.4), hr: 0.12 * Math.sin(k * 17), roll: 0.05 * Math.sin(k * 21), eyes: [X + 4, 1.5, 6.4] }; for (const h of ['hL', 'hR', 'aL', 'aR']) delete P[h];
  P.hL = [{ w: 1, p: [X + 0.58, 1.4 + 0.05 * Math.sin(k * 19), z + 0.1], dir: [0.95, 0.25, 0.1], nor: [0, -0.9, 0.3] }]; P.gL = { curl: [0.1, 0.05, 0.05, 0.05, 0.1], spread: 0.3 }; P.aR = { sw: 0.7 + 0.5 * Math.sin(k * 15), out: 1.0, el: 0.4 };
  unseen(c, people); void lerp; return { people, things: { bus: { show: false } }, camera: { p: [-0.05, 1.5, 6.75], look: [-2.4, 1.35, 6.0], fov: 44 }, hide: ['kitchenDoor'] }; }
