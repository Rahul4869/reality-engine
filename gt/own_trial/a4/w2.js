import { K, seg, ring, lerp } from './motion.js'; import { kit, wordsign, unseen } from './daykit.js';
export const make = () => ({
  watch: kit(k => { k.box(0.21, 0.13, 0.035, '#d8b04a', 0, 0, -0.022); k.box(0.06, 0.2, 0.02, '#4a2e1e', 0, 0, -0.04); }),
  digits: wordsign(0.185, 0.105, '#10202a', '#7cf0c0') });
export function scene(c) {
  const t = c.t, people = {}, run = seg(t, 0, 0.95, 'lin'), up = seg(t, 0.95, 1.3, 'back'), age = seg(t, 2.61, 2.95, 'out'), jolt = ring(t, 1.45);
  const x = lerp(1.25, 0, run), z = lerp(1.0, 2.3, run), B = c.base.hero;
  const watchAt = [x + 0.29, 1.21 + 0.02 * jolt, z + 0.33];
  if (B) { let P;
    if (t < 0.95) { const pose = c.deed('run', 'hero', { from: { x: 1.25, z: 1.0, yaw: -0.77 }, to: { x: 0, z: 2.3, yaw: -0.77 }, d: 0.95 }); P = { ...pose(t), face: 'scared' }; }
    else { P = c.carry(B, { x: 0, z: 2.3, yaw: 0.1 }); for (const n of ['hL', 'hR', 'aL', 'aR', 'sit']) delete P[n];
      P.hL = [{ w: 1, p: [lerp(0.3, 0.2, up), lerp(0.95, 1.18, up), lerp(2.4, 2.58, up)], dir: [-1, 0.05, 0.05], nor: [0, -0.2, -1] }]; P.gL = { curl: [0.8, 0.9, 1.0, 1.05, 1.1], spread: 0.02 };
      P.hR = undefined; P.aR = { sw: 0.1, out: 0.1, el: 0.4 };
      Object.assign(P, { gaze: false, still: 1 - age * 0.5, eyes: watchAt, eyesK: 1, hp: 0.17 + 0.1 * age, hy: 0.14, lean: 0.04 + 0.08 * age, dy: -0.06 * age, shrug: lerp(0.5 * up, -0.3, age), jut: 0.04 * age,
        face: t < 1.45 ? 'calm' : t < 2.61 ? 'surprised' : 'tired' }); }
    people.hero = P; }
  unseen(c, people);
  const shown = t >= 1.0, wat = [lerp(0.3, watchAt[0], up), lerp(0.9, watchAt[1], up), lerp(2.45, watchAt[2], up)];
  const near = seg(t, 0.95, 1.45, 'io'), push = seg(t, 2.5, 3.4, 'io');
  const p = [lerp(x + 0.5, 0.42, near) - 0.12 * push, lerp(1.55, 1.6, near), lerp(z + 4.4, 4.2 - 0.3 * push, near)];
  const look = [lerp(x, 0.07, near), lerp(1.1, 1.45, near), lerp(z, 2.35, near)];
  return { people, things: { wristphone_case: { show: false }, watch: { show: shown, at: wat, turn: [-0.2, 0.08, 0] }, digits: { show: shown, at: [wat[0], wat[1], wat[2] + 0.004], turn: [-0.2, 0.08, 0], set: t < 1.45 ? '3:00' : '4:00' } },
    camera: { p, look, fov: 32 } }; }
