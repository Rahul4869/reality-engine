// own=wake: he sleeps flat on his back; the alarm rings, throws him off the mattress, and he comes down sitting on the edge of his own bed, wide awake (place bedroom).
import { unseen } from './daykit.js'; import { seg, lerp } from './motion.js';
export const make = () => ({});
export const UP = 0.24, TOP = 0.5, DOWN = 0.78, HIGH = 0.72;      // the alarm throws him up; the highest point; he sits
export function scene(c) {
  const k = c.t - c.rowAt, id = c.base.hero ? 'hero' : 'you', B = c.base[id], people = {}, x1 = -1.1, z1 = 1.3, yaw = 0.8, air = Math.min(1, Math.max(0, (k - UP) / (DOWN - UP))), jump = 4 * HIGH * air * (1 - air), land = Math.max(0, k - DOWN), bump = land ? 0.07 * Math.exp(-land * 9) * Math.sin(land * 30) : 0;
  if (B) {
    if (k < TOP) { const L = c.deed('fall', id, { from: { x: 0, z: 0, yaw: 0 } })(1.3), u = seg(k, UP, UP + 0.12, 'out'), ring = k < UP ? 0.012 * Math.sin(k * 90) : 0, P = people[id] = { ...c.carry(L, { x: -1.72 + ring, z: 1.72, y: 0.52 + jump, yaw: 0 }), gaze: false, face: u > 0.3 ? 'scared' : 'calm', asleep: u > 0.3 ? 0 : 1, blink: u > 0.3 ? 0 : 1 };
      P.kickL = lerp(0.06, 0.95, u); P.kickR = lerp(0.04, 0.55, u); P.aL = { sw: lerp(0.1, 0.9, u), out: lerp(0.35, 1.35, u), el: 0.4 }; P.aR = { sw: lerp(0.1, 1.5, u), out: lerp(0.35, 1.1, u), el: 0.3 }; P.hp = lerp(0, 0.5, u); P.eyes = [-0.35, 2.1, 0.6]; }
    else { const u = seg(k, TOP, DOWN, 'out'), tuck = 1 - seg(k, DOWN - 0.1, DOWN + 0.06, 'in'), s = Math.sin(yaw), q = Math.cos(yaw), P = people[id] = { ...c.carry(B, { x: lerp(-1.4, x1, u), z: lerp(1.4, z1, u), y: jump + bump, yaw: yaw * u + 0.3 * (1 - u) }), gaze: false, face: k > DOWN + 0.45 ? 'angry' : 'scared', blink: 0, sit: { h: 0.6, k: 1 }, lean: 0.1 - 0.75 * (1 - u) + 0.25 * bump, hp: 0.1 + bump, hy: 0.55 * seg(k, DOWN + 0.2, DOWN + 0.4, 'io'), eyes: k > DOWN + 0.3 ? [-0.35, 2.1, 0.4] : [0.6, 1.3, 4.6] };
      for (const h of ['hL', 'hR']) delete P[h]; const w = 1 - seg(k, DOWN, DOWN + 0.25, 'io'); P.aL = { sw: 0.35 + 0.8 * w, out: 0.35 + 0.9 * w, el: 0.5 }; P.aR = { sw: 0.35 + 0.6 * w, out: 0.35 + 1.0 * w, el: 0.5 };
      for (const [f, g] of [['fL', 1], ['fR', -1]]) P[f] = { ...P[f], p: [P.x + (0.46 + 0.2 * tuck) * s + (0.12 + 0.1 * tuck) * q * g, (jump + 0.52) * tuck + 0.16 * tuck * (g > 0 ? 1 : 0), P.z + (0.46 + 0.2 * tuck) * q - (0.12 + 0.1 * tuck) * s * g], yaw: yaw + 0.15 * g, pitch: -0.7 * tuck }; } }
  const hit = Math.max(Math.exp(-Math.max(0, k - UP) / 0.07) * (k > UP ? 1 : 0), Math.exp(-land / 0.08) * (land ? 1 : 0)), sh = 0.03 * hit;
  unseen(c, people); return { people, things: {}, camera: { p: [0.7 + sh * Math.sin(k * 70), 1.42 + sh * Math.cos(k * 61), 4.3 - 0.35 * seg(k, UP, DOWN, 'io')], look: [-1.2, 0.9 + 0.55 * jump, 1.0], fov: 36 - 3 * hit } }; }
