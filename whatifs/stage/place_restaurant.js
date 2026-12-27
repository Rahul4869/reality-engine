// PLACE restaurant: a good restaurant in the evening. One round table for two in the middle with a white cloth to the floor, a candle and
// glasses, two chairs; behind it a long red bench along the back wall with two small tables; a bar with bottles at the right side, a swing
// door to the kitchen in the back wall, hanging brass lamps. The ruling wall is dark wine red with one brass line; the contract is
// place_kitchen.js's head. No window, so no weather.
import * as THREE from 'three';
import { Kit, group, dark, planks, floorSheet, stain, cable, lights, plant, table, chair } from './stock.js';
import { pools, paint, near } from './law.js';
const PAINT = { // the wine wall repainted so its lit tone keeps the same brightness in every light
  day: { wall: ['#ba405a', '#93344a'], wsh: ['#8a2f44', '#6e2638'] },
  evening: { wall: ['#bc3c54', '#8f3046'], wsh: ['#832a3e', '#652233'] },
  night: { wall: ['#c85068', '#9c3a50'], wsh: ['#93344a', '#743040'] } };
const POOL = {
  day: [{ kind: 'cone', at: [0, 2.35, 4.3], to: [0, 0.78, 4.3], deg: 36, col: '#fff2d8', gain: 0.75 }],
  evening: [{ kind: 'cone', at: [0, 2.35, 4.3], to: [0, 0.78, 4.3], deg: 38, col: '#ffd9a0', gain: 0.72 }, { kind: 'cone', at: [-2.4, 2.35, 1.9], to: [-2.4, 0.74, 1.9], deg: 34, col: '#ffd9a0', gain: 0.85 }],
  night: [{ kind: 'cone', at: [0, 2.35, 4.3], to: [0, 0.78, 4.3], deg: 36, col: '#ffd9a0', gain: 0.8 }] }; // night: one warm pool on the round table
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.45, edge: ['#b03048', '#c9862e'] }, add = x => { root.add(x); return x; }, W = 10, D = 9, HH = 3.2;
  add(floorSheet(W + 0.4, D + 1.2, planks('#7a4a30', '#6e3f28', '#00000040', 8), 0, 4.9, [(W + 0.4) / 1.6, (D + 1.2) / 1.6]));
  const S = new Kit({ line: 0.8 });
  // back wall in segments round the swing-door hole (x 1.9..2.9, up to y 2.1); side walls keep the lit tone
  S.box(6.9, HH, 0.12, '$wall', -1.55, HH / 2, -0.06).box(2.1, HH, 0.12, '$wall', 3.95, HH / 2, -0.06).box(1.0, HH - 2.1, 0.12, '$wall', 2.4, (HH + 2.1) / 2, -0.06);
  S.box(0.12, HH, D + 1.4, '$wall', -W / 2 - 0.06, HH / 2, 4.9, { line: 0, lit: true }).box(0.12, HH, D + 1.4, '$wall', W / 2 + 0.06, HH / 2, 4.9, { line: 0, lit: true });
  // wainscot and the one brass line, both stopped at the door
  S.box(6.9, 1.0, 0.03, '$wsh', -1.55, 0.5, 0.015, { solid: false }).box(2.1, 1.0, 0.03, '$wsh', 3.95, 0.5, 0.015, { solid: false });
  S.box(0.03, 1.0, D + 1.2, '$wsh', -W / 2 + 0.015, 0.5, 4.9, { solid: false, lit: true }).box(0.03, 1.0, D + 1.2, '$wsh', W / 2 - 0.015, 0.5, 4.9, { solid: false, lit: true });
  S.box(6.9, 0.045, 0.04, '#c9862e', -1.55, 1.06, 0.03, { solid: false, line: 0.5 }).box(2.1, 0.045, 0.04, '#c9862e', 3.95, 1.06, 0.03, { solid: false, line: 0.5 });
  S.box(0.04, 0.045, D + 1.2, '#c9862e', -W / 2 + 0.02, 1.06, 4.9, { solid: false, line: 0.5, lit: true }).box(0.04, 0.045, D + 1.2, '#c9862e', W / 2 - 0.02, 1.06, 4.9, { solid: false, line: 0.5, lit: true });
  S.box(6.9, 0.09, 0.04, '#4a2430', -1.55, 0.045, 0.02, { solid: false }).box(2.1, 0.09, 0.04, '#4a2430', 3.95, 0.045, 0.02, { solid: false });
  // two framed pictures over the bench: a sun disc and a hill band, no words
  for (const [x, sun] of [[-3.5, 1], [-1.3, 0]]) { S.box(0.78, 0.6, 0.04, '#c9862e', x, 2.05, 0.03, { solid: false, line: 0.6 }).box(0.66, 0.48, 0.045, '#e8d9b0', x, 2.05, 0.035, { solid: false, line: 0 });
    if (sun) S.cyl(0.1, 0.1, 0.05, '#d9732e', x - 0.15, 2.18, 0.04, { rx: Math.PI / 2, s: 14, solid: false, line: 0 }); else S.box(0.5, 0.1, 0.05, '#7a8a5a', x, 1.92, 0.04, { rz: 0.18, solid: false, line: 0 }); }
  // the long red bench along the back wall: base, cushion, back, brass top rail and studs
  S.box(3.5, 0.34, 0.48, '#74202f', -2.4, 0.17, 0.5).box(3.6, 0.18, 0.55, '#b03048', -2.4, 0.42, 0.55, { sh: '#8a2438' }).box(3.6, 0.8, 0.14, '#a82c44', -2.4, 0.88, 0.14);
  S.box(3.6, 0.05, 0.18, '#c9862e', -2.4, 1.3, 0.14, { solid: false }).box(0.14, 0.34, 0.48, '#74202f', -4.13, 0.17, 0.5).box(0.14, 0.34, 0.48, '#74202f', -0.67, 0.17, 0.5);
  for (let i = 0; i < 11; i++) S.ball(0.022, 0.022, 0.022, '#c9862e', -4.05 + i * 0.33, 1.12, 0.23, { solid: false, line: 0, s: 6, s2: 4 });
  // the swing door: a dark kitchen behind the hole, two batwing panels on side hinges
  S.box(1.3, 2.2, 0.05, '#24161c', 2.4, 1.1, -0.7, { solid: false, line: 0 }).box(1.0, 0.04, 0.2, '#4a3430', 2.4, 1.5, -0.55, { solid: false }).box(0.3, 0.4, 0.04, '#7a4a26', 2.15, 1.25, -0.66, { solid: false, line: 0 });
  for (let i = 0; i < 3; i++) S.cyl(0.07, 0.08, 0.14, '#6a5a52', 2.15 + i * 0.25, 1.59, -0.55, { s: 8, solid: false });
  S.box(0.08, 2.1, 0.16, '#5e3423', 1.92, 1.05, 0.02, { solid: false }).box(0.08, 2.1, 0.16, '#5e3423', 2.88, 1.05, 0.02, { solid: false }).box(1.04, 0.08, 0.16, '#5e3423', 2.4, 2.12, 0.02, { solid: false });
  const panel = s => { const g = group(s < 0 ? 1.96 : 2.84, 0, 0.06), k = new Kit({ line: 0.9 }); k.box(0.44, 1.02, 0.045, '#8a4a2a', -s * 0.22, 1.45, 0);
    k.box(0.44, 0.09, 0.055, '#c9862e', -s * 0.22, 1.92, 0, { solid: false }).box(0.44, 0.09, 0.055, '#c9862e', -s * 0.22, 0.98, 0, { solid: false });
    k.cyl(0.12, 0.12, 0.055, '#c9862e', -s * 0.22, 1.58, 0, { rx: Math.PI / 2, s: 14, solid: false }).cyl(0.095, 0.095, 0.06, '#e8d9b0', -s * 0.22, 1.58, 0, { rx: Math.PI / 2, s: 14, solid: false, line: 0 }); k.build(g); add(g); return g; };
  const doors = [panel(-1), panel(1)];
  // the bar at the right side: counter, brass rail, shelves on a dark panel with bottles, stools, a till
  S.box(0.7, 1.02, 3.4, '#5e3423', 4.35, 0.51, 3.0, { sh: '#4a2818' }).box(0.85, 0.05, 3.55, '#8a5a34', 4.32, 1.045, 3.0);
  S.rod([3.92, 0.28, 1.4], [3.92, 0.28, 4.6], 0.025, '#c9862e', { solid: false });
  S.box(0.05, 1.5, 3.2, '#3a2c34', 4.95, 1.95, 3.0, { solid: false, lit: true });
  for (const y of [1.45, 1.9, 2.35]) S.box(0.26, 0.04, 3.0, '#4a2a1c', 4.8, y, 3.0);
  const BOTTLE = ['#3f7a4a', '#8a5a26', '#7a2f3a', '#c9c2b2', '#4a6a8a'];
  for (let r = 0; r < 3; r++) for (let i = 0; i < 9; i++) { if ((i * 7 + r * 3) % 5 === 0) continue; const z = 1.7 + i * 0.32, y = [1.45, 1.9, 2.35][r], c = BOTTLE[(i + r * 2) % 5];
    S.cyl(0.042, 0.048, 0.26, c, 4.8, y + 0.15, z, { s: 8, solid: false }).cyl(0.014, 0.02, 0.1, c, 4.8, y + 0.33, z, { s: 6, solid: false }); }
  for (const z of [2.0, 3.0, 4.0]) S.cyl(0.19, 0.19, 0.05, '#a82c44', 3.3, 0.72, z, { s: 12 }).cyl(0.03, 0.03, 0.68, '#3a2418', 3.3, 0.36, z, { s: 6 }).cyl(0.17, 0.2, 0.03, '#3a2418', 3.3, 0.015, z, { s: 10 });
  S.build(root);
  const tillG = group(4.35, 1.07, 4.35); add(tillG); const TK = new Kit({ line: 0.9 });
  TK.box(0.42, 0.34, 0.42, '#8a94a2', 0, 0.19, 0, { sh: '#6a7482' }).box(0.03, 0.18, 0.34, '#3a3f48', -0.22, 0.25, 0, { solid: false });
  TK.box(0.04, 0.14, 0.3, '#2c2f36', -0.08, 0.48, 0, { solid: false }).box(0.05, 0.05, 0.05, '#2c2f36', -0.08, 0.38, 0, { solid: false });
  for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) TK.box(0.015, 0.035, 0.07, '#e8d9b0', -0.245, 0.19 + r * 0.06, -0.11 + c * 0.11, { solid: false, line: 0 });
  TK.build(tillG);
  const SG = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); SG.box(0.015, 0.1, 0.24, '#ffe9b0', -0.105, 0.48, 0, { solid: false }); SG.build(tillG);
  const drawerG = group(); tillG.add(drawerG); const DR = new Kit({ line: 0.8 });
  DR.box(0.36, 0.1, 0.38, '#6a7078', -0.05, 0.07, 0).box(0.04, 0.14, 0.4, '#c9862e', -0.25, 0.09, 0, { solid: false }).rod([-0.28, 0.09, -0.07], [-0.28, 0.09, 0.07], 0.012, '#8a5a26', { solid: false });
  DR.build(drawerG);
  for (let i = 0; i < 4; i++) { const g = new Kit({ line: 0.5 }); g.cyl(0.035, 0.03, 0.1, '#bfd8de', 4.02, 1.12, 1.9 + i * 0.45, { s: 8, solid: false }); g.build(root); }
  // two small tables in front of the bench, a chair at the outer side of each
  for (const [x, ry] of [[-3.5, Math.PI / 2], [-1.3, -Math.PI / 2], [-4.32, 0], [-0.48, 0]]) {
    if (Math.abs(x) > 4 || x === -0.48) { const c = chair({ col: '#5e3423', seat: '#a82c44' }); c.root.position.set(x, 0, 1.75); c.root.rotation.y = x < -4 ? Math.PI / 2 : -Math.PI / 2; add(c.root); }
    else { const t = table({ round: true, w: 0.84, h: 0.74, col: '#5e3423', leg: '#3a2418' }); t.root.position.set(x, 0, 1.75); add(t.root);
      const d = new Kit({ line: 0.5 }); d.cyl(0.3, 0.3, 0.015, '#f2ead8', x, 0.748, 1.75, { s: 16, solid: false }).cyl(0.04, 0.035, 0.08, '#f2ead8', x + 0.15, 0.79, 1.65, { s: 8, solid: false }); d.build(root); } }
  const p = plant({ h: 1.0, leaf: '#2f7a5a', pot: '#8a4a2a' }); p.root.position.set(-4.55, 0, 2.9); add(p.root);
  // the round table in the middle: a white cloth to the floor, a rug under it, two chairs, candle, glasses, plates
  const rug = new Kit({ line: 0.4 }); rug.cyl(1.35, 1.35, 0.012, '#6e2436', 0, 0.006, 4.3, { s: 24, solid: false }); rug.build(root);
  const RT = new Kit({ line: 0.8 }); RT.lathe([[0.6, 0.01], [0.58, 0.08], [0.52, 0.5], [0.48, 0.78], [0, 0.78]], '#f2ead8', 0, 0, 4.3, { s: 24, sh: '#d8cdb4' });
  RT.cyl(0.05, 0.065, 0.025, '#c9862e', 0, 0.793, 4.3, { s: 12, solid: false }).cyl(0.024, 0.027, 0.1, '#f2ead8', 0, 0.855, 4.3, { s: 10, solid: false });
  for (const [x, z] of [[0.26, 4.48], [-0.26, 4.12]]) RT.lathe([[0, 0], [0.04, 0], [0.04, 0.008], [0.01, 0.02], [0.01, 0.07], [0.045, 0.09], [0.05, 0.15], [0.042, 0.16]], '#bfd8de', x, 0.78, z, { s: 12, solid: false, line: 0.4 });
  for (const [x, z] of [[0.3, 4.18], [-0.3, 4.42]]) RT.cyl(0.11, 0.09, 0.016, '#f2ead8', x, 0.788, z, { s: 16, solid: false }).box(0.015, 0.006, 0.16, '#b8bcc2', x * 1.25, 0.784, z, { solid: false, line: 0 });
  RT.build(root);
  const flameG = group(0, 0.93, 4.3); add(flameG); const FL = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); FL.ball(0.016, 0.042, 0.016, '#ffc46a', 0, 0.03, 0, { s: 8, s2: 6, solid: false }); FL.build(flameG);
  for (const [x, set] of [[-0.78, '#a82c44'], [0.78, '#a82c44']]) { const c = chair({ col: '#5e3423', seat: set }); c.root.position.set(x, 0, 4.3); c.root.rotation.y = x < 0 ? Math.PI / 2 : -Math.PI / 2; add(c.root); }
  add(stain(0.7, 0.45, '#8a6a4a', 1.9, 0.006, 6.1, { rx: -Math.PI / 2, rz: 0.4 }));
  const bulbMats = [];
  const lamps = [[0, 4.3], [-2.4, 1.9], [4.35, 3.0]].map(([x, z]) => { const g = group(x, HH, z); add(g); const k = new Kit({ line: 0.7 });
    k.rod([0, 0, 0], [0, -0.62, 0], 0.012, '#3a2a1c', { solid: false }).lathe([[0.2, -0.14], [0.185, -0.13], [0.07, 0.06], [0.045, 0.09], [0, 0.09]], '#d98a34', 0, -0.62, 0, { s: 16, solid: false }); k.build(g);
    const B = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); B.ball(0.045, 0.05, 0.045, '#ffe9ae', 0, -0.73, 0, { s: 10, s2: 7, solid: false }); const bg = B.build(g);
    bg.traverse(o => { if (o.material?.uniforms?.uGlow) bulbMats.push(o.material.uniforms.uGlow); }); return g; });
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 1.2, '#6e2a3a', 0, HH + 0.05, 4.9, { solid: false }); Cl.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];      // the inside box, from its own walls: back and side walls, floor, ceiling; the front is open
  K.spots = { bench: { x: -2.6, z: 1.5, yaw: 0.25, what: 'bench' },
    table_west: { x: -1.5, z: 4.3, yaw: 1.25, what: 'round table', seat: [-0.78, 0.47, 4.3] },
    table_east: { x: 1.5, z: 4.3, yaw: -1.25, what: 'round table', seat: [0.78, 0.47, 4.3] },
    bar: { x: 2.65, z: 2.9, yaw: 1.25, what: 'bar' },
    talk_left: { x: -0.58, z: 6.5, yaw: 1.4, what: '' }, talk_right: { x: 0.58, z: 6.5, yaw: -1.4, what: '' } };
  K.views = { front: { p: [0.2, 1.9, 9.6], look: [0.2, 1.2, 0.8], fov: 52 }, left: { p: [-4.5, 1.85, 8.6], look: [2.0, 1.15, 1.6], fov: 50 }, right: { p: [4.5, 1.85, 8.6], look: [-2.0, 1.15, 1.6], fov: 50 } };
  // before the lens: the dark wood edge of a near table with its brass line
  const nearEdge = (k, w, h) => { k.box(w, 0.045, 0.24, '#5e3423', 0, -0.022, -0.07); k.box(w, 0.012, 0.25, '#c9862e', 0, -0.004, -0.07, { solid: false, line: 0 }); k.box(w * 0.94, h, 0.05, '#4a2818', 0, -0.045 - h / 2, -0.06); };
  near(K, 'front', { x: -0.58, top: 0.1, w: 0.38, d: 1.7 }, nearEdge); near(K, 'left', { x: -0.55, top: 0.1, w: 0.38, d: 1.7 }, nearEdge); near(K, 'right', { x: 0.55, top: 0.1, w: 0.38, d: 1.7 }, nearEdge);
  K.see = () => {};
  K.light = n => { const s = PAINT[n] ? n : 'day'; paint(root, PAINT[s]); pools(POOL[s]); flameG.visible = s !== 'day'; bulbMats.forEach(u => { u.value = s === 'day' ? 0.15 : 1; });
    return lights(s, { lamp: [0, 2.2, 4.3, 2.9], back: { day: '#c8b8a8', evening: '#4c3a4c', night: '#141a2c' }, key: { day: [-0.35, 0.8, 0.55], evening: [0.55, 0.45, 0.6], night: [0.25, 0.85, 0.45] } }); };
  K.things = { swing_doors: { open: k => { doors[0].rotation.y = 1.15 * k; doors[1].rotation.y = -1.15 * k; }, at: [2.4, 1.45, 0.12] },
    till: { open: k => { drawerG.position.x = -0.2 * k; }, at: [4.11, 1.27, 4.35] } };
  K.put = { table: [0, 0.79, 4.3], bar: [4.35, 1.08, 3.0], bench_table: [-3.5, 0.75, 1.75] };
  K.walls = { back: { x: 0.9, y: 2.05, z: 0.012, yaw: 0 }, bench: { x: -2.4, y: 2.05, z: 0.012, yaw: 0 }, side: { x: -W / 2 + 0.03, y: 1.85, z: 4.6, yaw: Math.PI / 2 } };
  K.reset = () => { K.things.swing_doors.open(0); K.things.till.open(0); lamps.forEach(l => { l.rotation.x = 0; l.rotation.z = 0; }); flameG.scale.set(1, 1, 1); flameG.position.set(0, 0.93, 4.3); };
  K.update = t => { flameG.scale.set(1 + 0.18 * Math.sin(t * 11.3), 1 + 0.3 * Math.sin(t * 9.7 + 1.3), 1 + 0.18 * Math.sin(t * 12.9 + 2)); flameG.position.x = 0.004 * Math.sin(t * 7.1);
    lamps.forEach((l, i) => { l.rotation.x = 0.02 * Math.sin(t * 0.9 + i * 1.7); l.rotation.z = 0.016 * Math.sin(t * 0.7 + i * 2.3); }); }; // the candle flickers, the lamps sway: the same t, the same picture
  return K;
}
