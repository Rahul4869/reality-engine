import { seg, ring, lerp } from './motion.js'; import { kit, unseen } from './daykit.js'; import { rope } from './rope.js';
export const make = () => ({
  stall: kit(k => { k.box(1.24, 0.08, 0.56, '#a8703e', 0, 0.91, 0); k.box(1.12, 0.86, 0.46, '#6e4526', 0, 0.43, 0); }),
  pan: kit(k => { k.cyl(0.14, 0.12, 0.1, '#4a4e5a', 0, 0, 0); k.cyl(0.118, 0.118, 0.012, '#ffb020', 0, 0.052, 0); k.rod([-0.12, 0.02, 0], [-0.44, 0.02, 0], 0.022, '#2c2f38'); }),
  key: kit(k => { k.cyl(0.05, 0.05, 0.022, '#e8b93c', -0.075, 0, 0); k.cyl(0.022, 0.022, 0.026, '#8a6418', -0.075, 0, 0); k.box(0.15, 0.022, 0.026, '#e8b93c', 0.035, 0, 0); k.box(0.022, 0.022, 0.06, '#e8b93c', 0.1, 0, 0.035); k.box(0.022, 0.022, 0.045, '#e8b93c', 0.06, 0, 0.03); }),
  pool: kit(k => { k.cyl(0.14, 0.15, 0.014, '#ffb020', 0, 0, 0); }, { cast: false }),
  pour: rope({ r: 0.024, col: '#ffc030', sh: '#e07800' }) });
export function scene(c) {
  const t = c.t, people = {}, down = seg(t, 0.04, 0.27, 'in'), snatch = seg(t, 0.31, 0.56, 'out'), tip = seg(t, 0.45, 1.25, 'io'), hold = ring(t, 0.56);
  const lie = [0.24, 0.975, 2.06], high = [0.56, 1.25 + 0.025 * hold, 2.32], ready = [0.66, 1.12, 2.24];
  const hand = t < 0.31 ? ready.map((v, i) => lerp(v, lie[i] + [0.03, 0.04, 0][i], down)) : [0, 1, 2].map(i => lerp(lie[i] + [0.03, 0.04, 0][i], high[i], snatch));
  const rz = -1.1 * tip, px = 0.0, py = 1.24, pz = 1.98, grip = [px - 0.38 * Math.cos(rz), py - 0.38 * Math.sin(rz), pz];
  if (c.base.hero) { const P = c.carry(c.base.hero, { x: 0.84, z: 1.98, yaw: -1.2 }); for (const n of ['hL', 'hR', 'aL', 'aR', 'sit']) delete P[n];
    P.hL = [{ w: 1, p: hand, dir: [-0.85, -0.4 * (1 - snatch) + 0.4 * snatch, -0.15], nor: [0, -1, 0.2], max: 1 }]; P.gL = t < 0.29 ? { curl: [0.3, 0.15, 0.2, 0.25, 0.3], spread: 0.2 } : { curl: [0.9, 1.3, 1.4, 1.45, 1.5], spread: 0.02 };
    P.hR = undefined; P.aR = { sw: lerp(0.1, -0.6, snatch), out: 0.25, el: 0.7 };
    Object.assign(P, { lean: 0.1 + 0.34 * down - 0.48 * snatch, dy: -0.1 * down + 0.08 * snatch, hp: 0.2 * (1 - snatch), gaze: false, still: 0, eyes: t < 1.2 ? hand : [0.0, 1.2, 1.98], eyesK: 1, face: t < 0.3 ? 'effort' : 'scared' });
    people.hero = P; }
  if (c.base.father) { const F = c.carry(c.base.father, { x: -0.74, z: 1.92, yaw: 1.35 }); for (const n of ['hL', 'hR', 'aL', 'aR', 'sit']) delete F[n];
    for (const [n, s] of [['hL', -1], ['hR', 1]]) F[n] = [{ w: 1, p: [grip[0] - 0.025 * s, grip[1] - 0.01 * s, grip[2] + 0.04 * s], dir: [0.3, -0.1, -0.9 * s], nor: [0, -0.9, -0.3 * s], max: 1 }];
    F.gL = F.gR = { curl: [0.75, 0.95, 1, 1.05, 1.1], spread: 0.02 };
    Object.assign(F, { lean: 0.08 + 0.1 * tip, gaze: false, still: 1, eyes: [0.2, 0.98, 2.04], face: 'sly' });
    people.father = F; }
  const lip = [px + 0.13 * Math.cos(rz) - 0.05 * Math.sin(rz), py + 0.13 * Math.sin(rz) + 0.05 * Math.cos(rz), pz], fall = seg(t, 0.8, 1.15, 'in');
  const end = [lip[0] + 0.13 * fall, lerp(lip[1], 0.965, fall), 2.04], mid = k => [lerp(lip[0], end[0], Math.sqrt(k)), lerp(lip[1], end[1], k * k), lerp(lip[2], end[2], k)];
  unseen(c, people);
  return { people, things: { keys: { show: false }, plate: { show: false }, stall: { show: true, at: [0.03, 0, 1.98] }, pan: { show: true, at: [px, py, pz], turn: [0, 0, rz] },
      key: t < 0.31 ? { show: true, at: lie, turn: [0, 0.25, 0] } : { show: true, at: [hand[0] - 0.05, hand[1] - 0.02, hand[2] + 0.07], turn: [1.2 * snatch, 0.25, 0.5 * snatch] },
      pour: { show: t > 0.8, set: [lip, mid(0.25), mid(0.5), mid(0.75), end] }, pool: { show: t > 1.14, at: [0.25, 0.958, 2.04] } },
    camera: { p: [0.2, 1.62, 4.45 - 0.18 * seg(t, 0, 2.9)], look: [0.03, 1.2, 1.98], fov: 34 } }; }
