import { K, seg, ring, lerp } from './motion.js'; import { kit, unseen } from './daykit.js'; import { rope } from './rope.js';
const RED = '#d8452f', Z = 1.62, leaf = () => kit(k => { k.box(0.52, 2.0, 0.06, '#8c2a1e', 0, 0, 0); k.box(0.34, 0.9, 0.03, '#9fd0e8', 0, 0.38, 0.035); k.box(0.035, 2.0, 0.02, '#1c1c22', 0.245, 0, 0.035); k.box(0.035, 2.0, 0.02, '#1c1c22', -0.245, 0, 0.035); });
export const make = () => ({
  side: kit(k => { k.box(3.0, 2.55, 0.1, RED, -1.15, 1.55, 0); k.box(1.7, 2.55, 0.1, RED, 2.2, 1.55, 0); k.box(1.0, 0.5, 0.1, RED, 0.85, 2.58, 0); k.box(1.0, 0.24, 0.14, '#3a3d45', 0.85, 0.16, 0);
    k.box(1.0, 2.05, 0.02, '#141218', 0.85, 1.3, -0.1); for (const x of [-2.1, -1.1, -0.1, 1.95, 2.8]) k.box(0.7, 0.66, 0.03, '#9fd0e8', x, 1.95, 0.06);
    k.box(3.0, 0.14, 0.04, '#f4e2bd', -1.15, 1.34, 0.06); k.box(1.7, 0.14, 0.04, '#f4e2bd', 2.2, 1.34, 0.06);
    for (const x of [-1.6, 2.35]) { k.cyl(0.4, 0.4, 0.16, '#1c1c22', x, 0.38, 0.1, { rx: 1.5708 }); k.cyl(0.17, 0.17, 0.18, '#b8bcc4', x, 0.38, 0.11, { rx: 1.5708 }); } }),
  doorL: leaf(), doorR: leaf(),
  tail0: rope({ r: 0.05, col: '#5f8a34', sh: '#3f6224' }), tail1: rope({ r: 0.05, col: '#5f8a34', sh: '#3f6224' }), tail2: rope({ r: 0.05, col: '#5f8a34', sh: '#3f6224' }), tail3: rope({ r: 0.022, col: '#3f6224', sh: '#2c4618' }) });
export function scene(c) {
  const t = c.t, people = {}, shut = seg(t, 0.87, 1.06, 'in'), jerk = ring(t, 1.25), tug = K(t, [[0, 0], [2.0, 0], [2.32, 0.1, 'in'], [2.6, 0, 'out']]);
  const x = K(t, [[0, 0.82], [0.9, 0.22, 'lin'], [1.22, -0.12, 'out'], [1.45, 0.02, 'out']]) - tug, z = K(t, [[0, 1.95], [0.9, 2.14, 'lin'], [1.22, 2.22, 'out']]), yaw = -1.3, held = seg(t, 1.18, 1.4, 'out'), look = seg(t, 1.45, 1.75, 'back');
  const bx = Math.sin(yaw), bz = Math.cos(yaw), hip = [x - 0.13 * bx, 0.98 - 0.05 * held, z - 0.13 * bz], seam = [0.85, 0.86, Z + 0.09];
  if (c.base.hero) { let P;
    if (t < 1.18) { const pose = c.deed('walk', 'hero', { from: { x: 0.82, z: 1.95, yaw }, to: { x: -0.12, z: 2.22, yaw }, d: 1.18 }); P = { ...pose(t), face: 'calm' }; }
    else { P = c.carry(c.base.hero, { x, z, yaw }); for (const n of ['hL', 'hR', 'aL', 'aR', 'sit']) delete P[n];
      P.aL = { sw: lerp(0.3, -0.75, held), out: 0.22, el: 0.45 }; P.aR = { sw: lerp(-0.3, 1.5, held) - 3 * tug, out: 0.5 * held, el: 0.7 };
      Object.assign(P, { lean: 0.28 - 0.34 * held + 0.14 * jerk + 2.2 * tug, dy: -0.07 * held, hy: 1.15 * look, tw: 0.4 * look, hp: 0.2 * look, gaze: false, still: 0, face: t < 1.75 ? 'surprised' : 'scared', eyes: look > 0.3 ? seam : [x - 2, 1.5, z + 0.4], eyesK: 1 }); }
    people.hero = P; }
  if (c.base.driver) { people.driver = { ...c.carry(c.base.driver, { x: 0, z: -30, yaw: 0 }), gaze: false }; delete people.driver.hL; delete people.driver.hR; }
  unseen(c, people);
  const things = { bus: { show: false }, side: { show: true, at: [0, 0, Z] }, doorL: { show: true, at: [lerp(0.12, 0.6, shut), 1.3, Z + 0.075] }, doorR: { show: true, at: [lerp(1.58, 1.1, shut), 1.3, Z + 0.075] } };
  const end = [lerp(0.86, seam[0], shut), seam[1], lerp(Z - 0.02, seam[2], shut)], sag = 0.22 * (1 - held);
  for (let i = 0; i < 4; i++) { const a = [hip[0], hip[1] - 0.065 * i, hip[2]], b = [end[0], end[1] - 0.06 * i, end[2]];
    things['tail' + i] = { show: true, set: [0, 0.25, 0.5, 0.75, 1].map(k => [lerp(a[0], b[0], k), lerp(a[1], b[1], k) - sag * 4 * k * (1 - k), lerp(a[2], b[2], k)]) }; }
  return { people, things, camera: { p: [-0.25, 1.55, 5.75], look: [0.25, 1.02, 1.9], fov: 36 } }; }
