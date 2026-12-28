import { seg, ring, lerp } from './motion.js'; import { kit, unseen } from './daykit.js';
export const make = () => ({
  table: kit(k => { k.box(1.1, 0.06, 0.68, '#a8703e', 0, 0.74, 0); for (const x of [-0.48, 0.48]) for (const z of [-0.27, 0.27]) k.box(0.07, 0.72, 0.07, '#6e4526', x, 0.36, z); }),
  seat: kit(k => { k.box(0.46, 0.06, 0.44, '#8a5a34', 0, 0.45, 0); k.box(0.46, 0.55, 0.05, '#8a5a34', 0, 0.76, -0.22); for (const x of [-0.19, 0.19]) for (const z of [-0.18, 0.18]) k.box(0.05, 0.44, 0.05, '#6e4526', x, 0.22, z); }),
  mug: kit(k => { k.cyl(0.05, 0.045, 0.11, '#d8e2ea', 0, 0.055, 0); k.cyl(0.042, 0.042, 0.006, '#5a3a22', 0, 0.112, 0); }),
  lamp: kit(k => { k.cyl(0.08, 0.1, 0.03, '#3a3d45', 0, 0.015, 0); k.rod([0, 0.02, 0], [0, 0.3, 0], 0.014, '#3a3d45'); k.lathe([[0.14, 0.26], [0.07, 0.42], [0.001, 0.43]], '#ffd878', 0, 0, 0); }) });
export function scene(c) {
  const t = c.t, people = {}, drop = seg(t, 0.06, 0.34, 'in'), sink = seg(t, 1.74, 2.05, 'io'), swear = seg(t, 2.32, 3.2, 'io'), set = ring(t, 0.34), x = 0.0, z = 1.5;
  const B = c.base.hero_old;
  if (B) { const P = c.carry(B, { x, z, yaw: 0.08 }); for (const n of ['hL', 'hR', 'aL', 'aR']) delete P[n];
    P.sit = { h: 0.48, k: 1 };
    for (const [f, s] of [['fL', 1], ['fR', -1]]) if (P[f]) P[f] = { ...P[f], p: [x + 0.13 * s, 0, z + 0.45], yaw: 0, pitch: 0, toe: 0 };
    const face = s => [x + 0.09 * s, 1.24, z + 0.24], down = s => [0.17 * s, 0.805, 1.95];
    P.hL = [{ w: 1, p: face(1).map((v, i) => lerp(v, down(1)[i], drop)), dir: [-0.45 * drop, 1 - drop, 0.9 * drop], nor: [0, -drop, drop - 1] }]; P.gL = { curl: [0.4, 0.3, 0.35, 0.4, 0.45], spread: 0.05 };
    const rest = face(-1).map((v, i) => lerp(v, down(-1)[i] + (i === 1 ? 0.012 * set : 0), drop)), heart = [0.08, 1.02, z + 0.24];
    P.hR = [{ w: 1, p: rest.map((v, i) => lerp(v, heart[i], swear)), dir: [lerp(0.45 * drop, 0.85, swear), lerp(1 - drop, 0.5, swear), lerp(0.9 * drop, -0.1, swear)], nor: [0, lerp(-drop, 0, swear), lerp(drop - 1, -1, swear)] }]; P.gR = { curl: [0.3, 0.1, 0.12, 0.15, 0.2], spread: 0.05 };
    Object.assign(P, { gaze: false, still: 1, lean: 0.14 + 0.1 * sink - 0.16 * swear, hp: 0.42 - 0.24 * drop + 0.2 * sink - 0.34 * swear, shrug: -0.3 * (1 - swear), eyes: swear > 0.3 ? [0.35, 1.4, 4.2] : [0.3, 0.9, 2.05], eyesK: 1, face: t < 2.6 ? 'tired' : 'calm' });
    people.hero_old = P; }
  unseen(c, people);
  return { people, things: { table: { show: true, at: [0, 0, 2.14] }, seat: { show: true, at: [0, 0, z - 0.02] }, mug: { show: true, at: [0.34, 0.77, 2.08] }, lamp: { show: true, at: [-0.42, 0.77, 2.1] } },
    camera: { p: [0.5, 1.45, 4.55 - 0.3 * seg(t, 0, 3.77)], look: [0.0, 0.98, 1.75], fov: 32 } }; }
