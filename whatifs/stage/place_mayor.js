// PLACE mayor: the mayor's room - dark wood panelling up to 1.2 m with a calm light wall above, one tall window over the town,
// a flag on a pole, a gold-framed portrait of a man with a moustache and a chain of office, and a broad desk with the great red chair
// behind it, so a person behind the desk and a person before it are both seen from front, left and right. Day and evening: daylight
// shafts through the window by day, the hanging lamp's cone over the desk by evening. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, tiles, floorSheet, flat, lights, plant, viewTex } from './stock.js'; import { pools, near } from './law.js'; import { mayorchair } from './things_mayor.js';
const WALL = '#f4e7c4', WOOD = '#5e3b26', WOOD2 = '#6d4a2f', CREAM = '#f8eeda', GOLD = '#c9a24a', RED = '#8e2430';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, edge: [WOOD, GOLD] }, add = x => { root.add(x); return x; }, W = 8, D = 7.2, HH = 3.1;
  K.states = ['day', 'evening'];
  add(floorSheet(W + 0.4, D + 0.4, tiles('#7d5c3a', '#6f5133', '#00000022', 2), 0, D / 2, [W / 1.2, D / 1.2]));
  const S = new Kit({ line: 0.8 }); const wx0 = -3.35, wx1 = -2.15, wy0 = 0.78, wy1 = 2.62;
  S.box(wx0 + W / 2, HH, 0.12, WALL, (-W / 2 + wx0) / 2, HH / 2, -0.06, { line: 0 }).box(W / 2 - wx1, HH, 0.12, WALL, (wx1 + W / 2) / 2, HH / 2, -0.06, { line: 0 }).box(wx1 - wx0, wy0, 0.12, WALL, (wx0 + wx1) / 2, wy0 / 2, -0.06, { line: 0 }).box(wx1 - wx0, HH - wy1, 0.12, WALL, (wx0 + wx1) / 2, (HH + wy1) / 2, -0.06, { line: 0 });
  S.box(0.12, HH, D + 0.4, WALL, -W / 2 - 0.06, HH / 2, D / 2, { line: 0, lit: true }).box(0.12, HH, D + 0.4, WALL, W / 2 + 0.06, HH / 2, D / 2, { line: 0, lit: true });
  // dark wood panelling to 1.2 m on the back wall, its cap rail at a hand's height, stiles between the panels
  const PW = 1.2, PZ = 0.02;
  S.box(wx0 + W / 2, PW, 0.04, WOOD, (-W / 2 + wx0) / 2, PW / 2, PZ, { solid: false }).box(W / 2 - wx1, PW, 0.04, WOOD, (wx1 + W / 2) / 2, PW / 2, PZ, { solid: false }).box(wx1 - wx0, wy0, 0.04, WOOD, (wx0 + wx1) / 2, wy0 / 2, PZ, { solid: false });
  S.box(wx0 + W / 2, 0.07, 0.07, WOOD2, (-W / 2 + wx0) / 2, PW + 0.035, PZ + 0.015, { solid: false }).box(W / 2 - wx1, 0.07, 0.07, WOOD2, (wx1 + W / 2) / 2, PW + 0.035, PZ + 0.015, { solid: false });
  for (let x = -W / 2 + 0.55; x < W / 2 - 0.3; x += 1.1) { if (x > wx0 - 0.2 && x < wx1 + 0.2) continue; S.box(0.055, PW - 0.14, 0.02, WOOD2, x, PW / 2, PZ + 0.028, { solid: false, line: 0.5 }); }
  S.box(W, 0.1, 0.03, WOOD2, 0, 0.05, PZ + 0.01, { solid: false });
  for (const s of [-1, 1]) { S.box(0.03, PW, D, WOOD, s * (W / 2 - 0.015), PW / 2, D / 2, { solid: false, lit: true }).box(0.045, 0.07, D, WOOD2, s * (W / 2 - 0.02), PW + 0.035, D / 2, { solid: false, lit: true }); }
  // the one tall window: cream frame and bars, a sill, the town behind it
  for (let i = 0; i <= 2; i++) S.box(0.06, wy1 - wy0, 0.1, CREAM, wx0 + i * (wx1 - wx0) / 2, (wy0 + wy1) / 2, 0.0, { solid: false }); for (const y of [wy0, wy1, (wy0 + wy1) / 2]) S.box(wx1 - wx0, 0.06, 0.12, CREAM, (wx0 + wx1) / 2, y, 0.02, { solid: false }); const SK2 = new Kit({ line: 0.8, cast: false }); SK2.box(wx1 - wx0 + 0.12, 0.05, 0.26, CREAM, (wx0 + wx1) / 2, wy0 - 0.05, 0.1, { solid: false });
  S.build(root); SK2.build(root);
  const town = viewTex('town', 1024, 1024); add(flat(wx1 - wx0 + 0.5, wy1 - wy0 + 0.5, town, (wx0 + wx1) / 2, (wy0 + wy1) / 2, -0.55)); K.town = town;
  // the portrait: a man with a moustache and a chain of office, in a gold frame over the chair
  const ptex = drawTex(512, 576, (g, W2, H2) => { g.fillStyle = '#77644a'; g.fillRect(0, 0, W2, H2); g.fillStyle = '#68543c'; g.fillRect(0, H2 * 0.55, W2, H2 * 0.45);
    g.fillStyle = '#26355e'; g.beginPath(); g.moveTo(W2 * 0.16, H2); g.lineTo(W2 * 0.30, H2 * 0.58); g.lineTo(W2 * 0.70, H2 * 0.58); g.lineTo(W2 * 0.84, H2); g.closePath(); g.fill();
    g.fillStyle = '#f2ead8'; g.beginPath(); g.moveTo(W2 * 0.42, H2 * 0.60); g.lineTo(W2 * 0.58, H2 * 0.60); g.lineTo(W2 * 0.50, H2 * 0.78); g.closePath(); g.fill();
    g.fillStyle = '#8e2430'; g.beginPath(); g.moveTo(W2 * 0.46, H2 * 0.62); g.lineTo(W2 * 0.54, H2 * 0.62); g.lineTo(W2 * 0.52, H2 * 0.86); g.lineTo(W2 * 0.48, H2 * 0.86); g.closePath(); g.fill();
    g.fillStyle = '#e8b48c'; g.beginPath(); g.ellipse(W2 * 0.5, H2 * 0.40, W2 * 0.205, H2 * 0.235, 0, 0, 7); g.fill();
    g.fillStyle = '#e8e4da'; g.beginPath(); g.ellipse(W2 * 0.335, H2 * 0.34, W2 * 0.055, H2 * 0.13, 0.25, 0, 7); g.fill(); g.beginPath(); g.ellipse(W2 * 0.665, H2 * 0.34, W2 * 0.055, H2 * 0.13, -0.25, 0, 7); g.fill();
    g.beginPath(); g.ellipse(W2 * 0.5, H2 * 0.22, W2 * 0.16, H2 * 0.07, 0, Math.PI, 0); g.fill();
    g.fillStyle = '#4a3a2c'; g.beginPath(); g.ellipse(W2 * 0.44, H2 * 0.36, W2 * 0.035, H2 * 0.012, -0.15, 0, 7); g.fill(); g.beginPath(); g.ellipse(W2 * 0.56, H2 * 0.36, W2 * 0.035, H2 * 0.012, 0.15, 0, 7); g.fill();
    g.fillStyle = '#2c2118'; g.beginPath(); g.arc(W2 * 0.44, H2 * 0.405, 9, 0, 7); g.fill(); g.beginPath(); g.arc(W2 * 0.56, H2 * 0.405, 9, 0, 7); g.fill();
    g.strokeStyle = '#c98a64'; g.lineWidth = 7; g.beginPath(); g.moveTo(W2 * 0.5, H2 * 0.43); g.lineTo(W2 * 0.485, H2 * 0.49); g.stroke();
    g.fillStyle = '#4a3525'; g.beginPath(); g.ellipse(W2 * 0.5, H2 * 0.515, W2 * 0.145, H2 * 0.042, 0, 0, 7); g.fill();
    g.fillStyle = '#6e5a44'; g.beginPath(); g.ellipse(W2 * 0.375, H2 * 0.52, W2 * 0.06, H2 * 0.05, 0.55, 0, 7); g.fill(); g.beginPath(); g.ellipse(W2 * 0.625, H2 * 0.52, W2 * 0.06, H2 * 0.05, -0.55, 0, 7); g.fill();
    g.strokeStyle = '#d9a441'; g.lineWidth = 26; g.beginPath(); g.arc(W2 * 0.5, H2 * 0.62, W2 * 0.26, 0.35, Math.PI - 0.35); g.stroke();
    g.fillStyle = '#d9a441'; g.beginPath(); g.arc(W2 * 0.5, H2 * 0.92, 34, 0, 7); g.fill(); g.fillStyle = '#8e2430'; g.beginPath(); g.arc(W2 * 0.5, H2 * 0.92, 15, 0, 7); g.fill(); });
  const PF = new Kit({ line: 0.8 });
  PF.box(1.22, 1.15, 0.04, WOOD, 0, 2.42, 0.015, { solid: false }).box(1.22, 0.09, 0.07, GOLD, 0, 2.95, 0.04, { solid: false }).box(1.22, 0.09, 0.07, GOLD, 0, 1.89, 0.04, { solid: false }).box(0.09, 1.15, 0.07, GOLD, -0.565, 2.42, 0.04, { solid: false }).box(0.09, 1.15, 0.07, GOLD, 0.565, 2.42, 0.04, { solid: false });
  PF.build(root); add(flat(1.0, 0.93, ptex, 0, 2.42, 0.045));
  // the flag on its pole, in the right corner: a red cloth flying left from the pole top, gold disc and fringe
  const flagG = group(2.85, 0, 0.42); add(flagG);
  const FK = new Kit({ line: 0.85 });
  FK.lathe([[0.001, 0], [0.19, 0], [0.20, 0.03], [0.10, 0.09], [0.045, 0.12]], WOOD2, 0, 0, 0, { s: 18 }).cyl(0.022, 0.026, 2.78, WOOD, 0, 1.48, 0, { s: 12 }).ball(0.045, 0.045, 0.045, GOLD, 0, 2.92, 0, { s: 12 });
  FK.build(flagG);
  const cloth = group(0, 2.56, 0); flagG.add(cloth);
  const CK = new Kit({ line: 0.8, cast: false });
  for (let i = 0; i < 3; i++) CK.box(0.36, 0.52, 0.018, RED, -0.16 - i * 0.30, -0.012 * Math.sin(i * 1.4), 0.028 * Math.sin(i * 1.4), { ry: 0.10 * Math.sin(i * 1.4), rz: 0.03 * Math.sin(i * 2.1), sh: '#661824' });
  for (let i = 0; i < 3; i++) CK.box(0.36, 0.05, 0.02, GOLD, -0.16 - i * 0.30, -0.30, 0.028 * Math.sin(i * 1.4), { ry: 0.10 * Math.sin(i * 1.4), line: 0.5 });
  CK.cyl(0.025, 0.025, 0.03, GOLD, 0, 0.24, 0, { s: 10 });
  CK.build(cloth);
  const EK = new Kit({ line: 0, cast: false }); EK.cyl(0.11, 0.11, 0.012, GOLD, -0.50, 0, 0.085, { rx: Math.PI / 2, s: 20 }).cyl(0.11, 0.11, 0.012, GOLD, -0.42, 0, -0.045, { rx: Math.PI / 2, s: 20 }); EK.build(cloth);
  // the broad desk: two pedestals with drawers, a knee hole, papers, a book, a bell and a lamp on top
  const DK = new Kit({ line: 0.85 });
  DK.box(2.4, 0.06, 0.95, WOOD2, 0, 0.78, 2.7, { sh: WOOD }).box(2.4, 0.025, 0.03, GOLD, 0, 0.762, 3.185, { solid: false, line: 0.5 });
  for (const s of [-1, 1]) { DK.box(0.62, 0.72, 0.85, WOOD, s * 0.85, 0.36, 2.7, { sh: '#402817' });
    for (const y of [0.58, 0.34]) { DK.box(0.52, 0.19, 0.02, WOOD2, s * 0.85, y, 3.13, { solid: false }).box(0.16, 0.025, 0.025, GOLD, s * 0.85, y, 3.15, { solid: false, line: 0.5 }); } }
  DK.box(1.06, 0.42, 0.03, WOOD, 0, 0.52, 2.36, { solid: false });
  DK.box(0.42, 0.025, 0.30, CREAM, -0.55, 0.825, 2.62, { ry: 0.15, solid: false, line: 0.5 }).box(0.34, 0.05, 0.24, RED, 0.62, 0.835, 2.62, { ry: -0.1, solid: false }).box(0.30, 0.012, 0.20, '#f2ead8', 0.62, 0.866, 2.62, { ry: -0.1, solid: false, line: 0.5 });
  DK.cyl(0.045, 0.038, 0.10, WOOD, 0.38, 0.86, 2.95, { s: 12, solid: false }).rod([0.36, 0.88, 2.93], [0.40, 1.0, 2.97], 0.007, '#26355e', { s: 6, solid: false, line: 0.4 });
  DK.build(root);
  const GK = new Kit({ line: 0.8, glow: 1, cast: false, nosolid: true });
  GK.lathe([[0.058, 0], [0.055, 0.015], [0.038, 0.05], [0.014, 0.068], [0.001, 0.072]], GOLD, 0.98, 0.81, 2.95, { s: 14 }); GK.ball(0.014, 0.014, 0.014, GOLD, 0.98, 0.885, 2.95, { s: 8 });
  // the desk lamp on the left of the desk: stem, angled arm, green shade
  const LK = new Kit({ line: 0.8 });
  LK.cyl(0.09, 0.11, 0.025, '#3a3d42', -0.98, 0.825, 2.48, { s: 14, solid: false }).rod([-0.98, 0.84, 2.48], [-0.90, 1.18, 2.52], 0.013, '#3a3d42', { s: 8, solid: false }).rod([-0.90, 1.18, 2.52], [-0.68, 1.28, 2.62], 0.013, '#3a3d42', { s: 8, solid: false });
  LK.add(new THREE.CylinderGeometry(0.04, 0.14, 0.17, 16), '#2e6b4f', -0.64, 1.27, 2.64, { rx: 0.55, solid: false, sh: '#1e4a36' });
  LK.build(root);
  const BK = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); BK.ball(0.035, 0.035, 0.035, '#fff1c2', -0.64, 1.21, 2.69, { s: 10 }); BK.build(root);
  // the great chair behind the desk, sunk a little
  const chair = mayorchair({ sink: 0.18 }); chair.root.position.set(0, 0, 1.92); add(chair.root);
  // a rug under desk and chair
  const RK2 = new Kit({ line: 0.6 }); RK2.box(3.6, 0.02, 3.0, '#7a3a2e', 0, 0.01, 2.6, { solid: false, sh: '#5c2a20' }).box(3.3, 0.006, 2.7, '#8a4636', 0, 0.022, 2.6, { solid: false, line: 0.4 }); RK2.build(root);
  // a plant by the window, below the sill
  const pl = plant({ h: 1.05, leaf: '#3d8a6a', pot: WOOD2 }); pl.root.position.set(-3.55, 0, 1.25); add(pl.root);
  // ceiling and the hanging lamp over the desk
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 0.4, '#efe0bc', 0, HH + 0.05, D / 2, { solid: false }); Cl.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D];
  K.spots = { desk: { x: 1.55, z: 2.0, yaw: -0.4, what: 'desk' }, visitor: { x: 0.95, z: 3.85, yaw: Math.PI, what: 'desk' },
    left: { x: -0.69, z: 3.55, yaw: Math.PI, what: '' }, right: { x: 2.5, z: 3.6, yaw: -0.7, what: '' },
    middle: { x: -1.9, z: 5.4, yaw: 0.2, what: '' }, front: { x: 2.6, z: 5.2, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0, 1.85, 7.0], look: [0, 1.2, 1.2], fov: 40 }, left: { p: [-3.5, 1.75, 6.6], look: [1.2, 1.2, 1.2], fov: 42 }, right: { p: [3.5, 1.75, 6.6], look: [-1.2, 1.2, 1.2], fov: 42 } };
  K.see = () => {};
  near(K, 'left', { x: 0.62, top: 0.11, w: 0.42, d: 1.6 }, (k, w, h) => { k.box(w, 0.055, 0.4, WOOD2, 0, -0.03, -0.1); k.box(w * 0.94, h, 0.06, WOOD, 0, -0.06 - h / 2, -0.02); k.box(0.3, 0.02, 0.21, CREAM, 0.05 * w, 0.005, -0.08, { ry: -0.2, solid: false, line: 0.5 }); });
  near(K, 'right', { x: -0.62, top: 0.11, w: 0.42, d: 1.6 }, (k, w, h) => { k.box(w, 0.055, 0.4, WOOD2, 0, -0.03, -0.1); k.box(w * 0.94, h, 0.06, WOOD, 0, -0.06 - h / 2, -0.02); k.box(0.3, 0.02, 0.21, CREAM, -0.05 * w, 0.005, -0.08, { ry: 0.2, solid: false, line: 0.5 }); });
  near(K, 'front', { x: -0.62, top: 0.11, w: 0.42, d: 1.6 }, (k, w, h) => { k.box(w, 0.055, 0.4, WOOD2, 0, -0.03, -0.1); k.box(w * 0.94, h, 0.06, WOOD, 0, -0.06 - h / 2, -0.02); k.box(0.3, 0.02, 0.21, CREAM, -0.05 * w, 0.005, -0.08, { ry: 0.2, solid: false, line: 0.5 }); k.box(0.24, 0.045, 0.17, RED, 0.12 * w, 0.022, -0.14, { ry: 0.3, solid: false }); k.box(0.2, 0.014, 0.14, CREAM, 0.12 * w, 0.05, -0.14, { ry: 0.3, solid: false, line: 0.5 }); });
  const STATES = { day: { lit: '#fffaf2', shade: '#93a4c8', key: [-0.42, 0.74, 0.52], back: '#9fc3d8', pool: [{ kind: 'shaft', at: [-2.75, 2.15, 0.05], dir: [0.35, -0.5, 0.8], half: [0.6, 0.62], bar: 0.05, col: '#fff0c8', gain: 1.1 }] },
    evening: { lit: '#fff3e0', shade: '#9a8bb8', key: [0.5, 0.42, 0.62], back: '#565073', pool: [{ kind: 'cone', at: [-0.64, 1.26, 2.64], to: [-0.3, 0.78, 2.75], deg: 42, col: '#ffedc4', gain: 1.3 }] } };
  K.light = n => { const S = STATES[n] || STATES.day; town.set(STATES[n] ? n : 'day'); lights(STATES[n] ? n : 'day', { lamp: [-0.64, 1.22, 2.64, 1.3] }); U.uRimOn.value = 0; U.uKeyRoom.value.set(S.lit); U.uShRoom.value.set(S.shade);
    pools(S.pool); return { key: S.key, back: S.back }; };
  K.things = { chair: { open: k => chair.sink(k), at: [0.52, 0.9, 2.2] } };
  K.put = { desk: [0, 0.82, 2.7] }; K.walls = { wall: { x: 1.85, y: 1.85, z: 0.03, yaw: 0 }, left_wall: { x: -1.35, y: 1.85, z: 0.03, yaw: 0 } };
  K.reset = () => { chair.sink(0.18); cloth.rotation.set(0, 0, 0); };
  K.update = t => { cloth.rotation.y = 0.035 * Math.sin(t * 0.7); cloth.rotation.z = 0.012 * Math.sin(t * 1.1 + 1); };
  return K;
}
