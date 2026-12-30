// own=back: before his own old door he holds out a coin to the man who stands in it; the hand stops well short of him.
import { make as home } from './own_home.js'; import { PI, unseen } from './daykit.js'; import { seg } from './motion.js';
const DX = -0.85, HAVE = ['frame', 'hall', 'leaf', 'coin']; export const make = () => { const T = home(); return Object.fromEntries(HAVE.map(n => [n, T[n]])); };
export function scene(c) {
  const k = c.t - c.rowAt, id = c.base.hero ? 'hero' : 'you', o = Object.keys(c.base).find(n => n !== id), B = c.base[id], G = c.base[o], people = {}, th = { bus: { show: false } }, yaw = PI + 0.7, s = Math.sin(yaw), q = Math.cos(yaw), hx = DX + 0.98, hz = 1.6, a = 0.28 + 0.24 * seg(k, 0.05, 0.3, 'out');
  for (const [n, at, turn] of [['frame', [DX, 0, 0.1], [0, 0, 0]], ['hall', [DX, 0, 0.05], [0, 0, 0]], ['leaf', [DX - 0.46, 0, 0.12], [0, -1.9, 0]]]) th[n] = { show: true, at, turn };
  const m = [hx + a * s - 0.1 * q, 1.3 + 0.012 * Math.sin(k * 17), hz + a * q + 0.1 * s]; th.coin = { show: true, at: [m[0] + 0.05 * s, m[1] + 0.07, m[2] + 0.05 * q], turn: [PI / 2, 0, 0] };
  if (G) people[o] = { ...c.carry(G, { x: DX + 0.02, z: 0.46, y: 0.12, yaw: 0.55 }), gaze: false, still: 1, eyes: [m[0], m[1], m[2]] };
  if (B) { const P = people[id] = { ...c.carry(B, { x: hx, z: hz, yaw }), gaze: false, still: 1, lean: 0.12, eyes: [DX, 1.75, 0.46] }; for (const h of ['hL', 'hR', 'aL', 'aR']) delete P[h]; P.hR = [{ w: 1, p: m, dir: [s, 0.15, q], nor: [0, 1, 0] }]; }
  unseen(c, people); return { people, things: th, camera: { p: [DX - 0.75 + 0.05 * k, 1.5, 2.9 - 0.05 * k], look: [DX + 0.52, 1.42, 1.15], fov: 38 }, hide: ['kitchenDoor'] }; }
