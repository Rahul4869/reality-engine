// PLACE canteen: a serving counter along the back wall with its trays and pans behind a glass, one long table with benches in the middle,
// small tables at the side walls. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, tiles, floorSheet, flat, stain, cable, lights, table, chair, clock, bin } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.7, tint: true }, add = x => { root.add(x); return x; }, W = 10.4, D = 9.2, HH = 3.0, wall = '#3d8894', wsh = '#2e6a74', tile = '#4f8898';
  add(floorSheet(W + 0.4, D + 0.4, tiles('#d8a85a', '#ccaa74', '#00000020', 2), 0, D / 2, [W / 0.6, D / 0.6]));
  const S = new Kit({ line: 0.8 }); S.box(W, HH, 0.12, wall, 0, HH / 2, -0.06, { sh: wsh }).box(0.12, HH, D + 1, dark(wall, 0.94), -W / 2 - 0.06, HH / 2, D / 2 + 0.5, { sh: wsh, line: 0, lit: true }).box(0.12, HH, D + 1, dark(wall, 0.94), W / 2 + 0.06, HH / 2, D / 2 + 0.5, { sh: wsh, line: 0, lit: true });
  S.box(W, 1.3, 0.02, tile, 0, 0.65, 0.01, { solid: false, line: 0 }).box(0.02, 1.3, D, dark(tile, 0.95), -W / 2 + 0.01, 0.65, D / 2, { solid: false, line: 0, lit: true }).box(0.02, 1.3, D, dark(tile, 0.95), W / 2 - 0.01, 0.65, D / 2, { solid: false, line: 0, lit: true }); S.box(W, 0.05, 0.04, '#2c5a6a', 0, 1.3, 0.02, { solid: false });
  // the hatch to the kitchen behind, the counter, its glass, pans, trays, a stack of plates; a tray on the floor
  S.box(4.2, 1.0, 0.05, '#3f7a86', 0, 1.85, 0.0, { solid: false, line: 0.6 }).box(4.0, 0.03, 0.06, '#2c5a6a', 0, 1.9, 0.04, { solid: false }); for (let i = 0; i < 6; i++) S.cyl(0.1 + 0.03 * (i % 2), 0.1 + 0.03 * (i % 2), 0.18, i % 3 ? '#4a8a9a' : '#3d7884', -1.6 + i * 0.62, 2.03, 0.05, { s: 10, solid: false }); S.box(4.2, 0.06, 0.05, '#2c5a6a', 0, 1.36, 0.04, { solid: false }).box(4.4, 0.08, 0.1, '#2c5a6a', 0, 2.38, 0.05, { solid: false });
  S.box(5.0, 0.92, 0.75, '#b9523d', 0, 0.46, 0.75, { sh: '#8a3c30' }).box(5.1, 0.04, 0.85, '#f4ecd8', 0, 0.94, 0.75); for (let i = 0; i < 6; i++) S.box(0.6, 0.06, 0.4, '#9aa0a2', -2.0 + i * 0.8, 0.98, 0.65, { solid: false, line: 0.5 }).box(0.55, 0.03, 0.35, ['#b8864a', '#8a9a5a', '#c9b47a', '#a86a4a', '#d8ccae', '#7a8a4a'][i], -2.0 + i * 0.8, 1.0, 0.65, { solid: false, line: 0 });
  S.box(5.0, 0.03, 0.4, '#9ab8c4', 0, 1.42, 0.9, { solid: false, line: 0.6 }); for (const x of [-2.4, 0, 2.4]) S.box(0.03, 0.45, 0.03, '#9aa0a2', x, 1.2, 1.05, { solid: false });
  S.box(4.8, 0.03, 0.3, '#9aa0a2', 0, 0.9, 1.28, { solid: false }); for (let i = 0; i < 8; i++) S.box(0.42, 0.02, 0.3, '#316ea2', 2.9 + (i % 2) * 0.01, 0.95 + i * 0.022, 0.6, { solid: false, line: 0.4 }); S.cyl(0.12, 0.12, 0.16, '#ece6d6', -2.85, 1.04, 0.6, { s: 12, solid: false });
  S.box(0.42, 0.02, 0.3, '#316ea2', -1.2, 0.01, 2.6, { ry: 0.4, solid: false, line: 0.4 });
  // the long table and its benches; small tables at the walls with chairs; a clock; a bin
  S.box(5.4, 0.05, 0.9, '#d99a38', 0, 0.75, 4.2, { sh: '#a87224' }); for (const x of [-2.4, 0, 2.4]) S.box(0.08, 0.72, 0.6, '#1c2c4a', x, 0.36, 4.2); for (const z of [3.55, 4.85]) { S.box(5.2, 0.05, 0.34, '#b9523d', 0, 0.45, z); for (const x of [-2.3, 0, 2.3]) S.box(0.06, 0.43, 0.25, '#1c2c4a', x, 0.215, z); }
  for (let i = 0; i < 4; i++) S.box(0.3, 0.02, 0.22, '#316ea2', -2.0 + i * 1.3, 0.785, 4.0 + (i % 2) * 0.4, { ry: i * 0.3, solid: false, line: 0.4 }); S.cyl(0.04, 0.035, 0.1, '#e6e0d4', 0.7, 0.83, 4.4, { s: 8, solid: false });
  for (const [x, z] of [[-4.55, 3.4], [-4.55, 6.2], [4.55, 3.4], [4.55, 6.2]]) { const t = table({ w: 0.8, d: 0.8, col: '#d99a38', leg: '#1c2c4a' }); t.root.position.set(x, 0, z); add(t.root); const c = chair({ col: '#1c2c4a', seat: '#3d7884' }); c.root.position.set(x + (x < 0 ? 0.62 : -0.62), 0, z + 0.05); c.root.rotation.y = x < 0 ? -Math.PI / 2 : Math.PI / 2; add(c.root); }
  const ck = clock({ r: 0.24, h: 12, m: 25 }); ck.root.position.set(-3.6, 2.3, 0.04); add(ck.root); const b = bin({ col: '#2f6a5e' }); b.root.position.set(4.6, 0, 1.0); add(b.root);
  add(stain(0.7, 0.4, '#8a7a5a', 1.6, 0.006, 2.4, { rx: -Math.PI / 2 }));
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 1, '#9fc8d0', 0, HH + 0.05, D / 2 + 0.5, { solid: false }); Cl.build(root); const Lt = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) Lt.box(1.4, 0.03, 0.3, '#f4f0e2', -3.4 + i * 3.4, HH - 0.02, 1.6 + j * 3); Lt.build(root);
  S.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front is open
  K.spots = { counter_l: { x: -2.0, z: 1.95, yaw: 0, what: 'counter' }, counter_m: { x: 0.2, z: 2.0, yaw: 0, what: 'counter' }, counter_r: { x: 2.2, z: 1.95, yaw: -0.3, what: 'counter' },
    table_a: { x: -1.3, z: 6.0, yaw: Math.PI, what: 'long table' }, table_b: { x: 1.5, z: 6.1, yaw: Math.PI, what: 'long table' }, side: { x: -3.6, z: 4.8, yaw: -1.2, what: 'small table' } };
  K.views = { front: { p: [0.0, 1.85, 9.0], look: [0.0, 1.2, 0], fov: 50 }, left: { p: [-4.6, 1.8, 8.6], look: [1.6, 1.1, 1.4], fov: 48 }, right: { p: [4.6, 1.8, 8.6], look: [-1.6, 1.1, 1.4], fov: 48 } };
  K.see = () => {};
  K.light = n => { const l = lights(n, { back: { day: '#d8d4c8', evening: '#5a5670', night: '#161c30' }, key: { day: [-0.3, 0.85, 0.45], evening: [0.5, 0.6, 0.5], night: [-0.2, 0.9, 0.4] } }); U.uKeyRoom.value.set(n === 'day' ? '#ffffff' : '#f2ecdc'); U.uShRoom.value.set(n === 'day' ? '#b8bcc6' : '#9498ae'); return l; }; // a room with no window: its own light
  K.things = {}; K.put = { counter: [0, 0.97, 1.0], table: [0, 0.78, 4.2] }; K.walls = { wall: { x: 3.6, y: 1.8, z: 0.012, yaw: 0 }, side: { x: -W / 2 + 0.03, y: 1.8, z: 7.5, yaw: Math.PI / 2 } };
  K.reset = () => {}; K.update = t => {};
  return K;
}
