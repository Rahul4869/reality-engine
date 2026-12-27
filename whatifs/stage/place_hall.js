// PLACE hall: narrow. The front door in the back wall (z = 0), a mirror and coat hooks on the left wall, stairs going down on the right
// behind a rail, a lamp. The contract is place_kitchen.js's head; the views look along the hall.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, tiles, floorSheet, flat, stain, cable, lights, door, mirror, stairs, lamp } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.7, tint: true }, add = x => { root.add(x); return x; }, W = 2.3, D = 8.2, HH = 2.6, wall = '#4f86a4', wsh = '#3c6884', x0 = -W / 2, x1 = W / 2, sx0 = 0.12, sz0 = 2.6, sz1 = 5.0;
  const ft = tiles('#e0cfa8', '#3a5a7a', '#00000030', 2); add(floorSheet(W, sz0, ft, 0, sz0 / 2, [W / 0.5, sz0 / 0.5])); add(floorSheet(W, D - sz1, ft, 0, (sz1 + D) / 2, [W / 0.5, (D - sz1) / 0.5])); add(floorSheet(sx0 - x0, sz1 - sz0, ft, (x0 + sx0) / 2, (sz0 + sz1) / 2, [(sx0 - x0) / 0.5, (sz1 - sz0) / 0.5])); // a hole for the stairs
  const S = new Kit({ line: 0.8 }); S.box(W, HH, 0.12, wall, 0, HH / 2, -0.06, { sh: wsh }).box(0.12, HH, D, dark(wall, 0.95), x0 - 0.06, HH / 2, D / 2, { sh: wsh, line: 0, lit: true }).box(0.12, HH, D, dark(wall, 0.95), x1 + 0.06, HH / 2, D / 2, { sh: wsh, line: 0, lit: true });
  for (const [x, ry] of [[x0 + 0.015, 0], [x1 - 0.015, 0]]) S.box(0.03, 0.05, D, '#e0d8c6', x, 0.95, D / 2, { solid: false }).box(0.03, 0.1, D, '#23355a', x, 0.05, D / 2, { solid: false }); S.box(W, 0.05, 0.03, '#e0d8c6', 0, 0.95, 0.015, { solid: false });
  S.box(W, 0.95, 0.02, dark(wall, 0.85), 0, 0.475, 0.01, { solid: false, line: 0 }).box(0.02, 0.95, D, dark(wall, 0.82), x0 + 0.01, 0.475, D / 2, { solid: false, line: 0, lit: true }).box(0.02, 0.95, D, dark(wall, 0.82), x1 - 0.01, 0.475, D / 2, { solid: false, line: 0, lit: true });
  // the stairwell: a dark well, the stairs going down, a rail round it
  S.box(x1 - sx0, 2.5, 0.06, '#23355a', (sx0 + x1) / 2, -1.25, sz0, { solid: false }).box(0.06, 2.5, sz1 - sz0, '#23355a', sx0, -1.25, (sz0 + sz1) / 2, { solid: false }).box(x1 - sx0, 0.05, sz1 - sz0, '#2c2826', (sx0 + x1) / 2, -2.5, (sz0 + sz1) / 2, { solid: false });
  const st = stairs({ w: x1 - sx0 - 0.05, n: 9, rise: 0.19, run: 0.26, col: '#a8704a', down: true }); st.root.position.set((sx0 + x1) / 2, 0, sz1); st.root.rotation.y = Math.PI; add(st.root);
  S.box(0.05, 0.95, sz1 - sz0, '#8a4a2a', sx0 + 0.02, 0.475, (sz0 + sz1) / 2, { line: 0.8 }); S.box(0.08, 0.06, sz1 - sz0 + 0.1, '#8a4a2a', sx0 + 0.02, 0.97, (sz0 + sz1) / 2); for (let i = 0; i <= 8; i++) S.box(0.03, 0.9, 0.03, '#e0d8c6', sx0 + 0.02, 0.45, sz0 + i * (sz1 - sz0) / 8, { solid: false });
  S.box(x1 - sx0, 0.95, 0.05, '#8a4a2a', (sx0 + x1) / 2, 0.475, sz0 - 0.02).box(x1 - sx0, 0.06, 0.08, '#8a4a2a', (sx0 + x1) / 2, 0.97, sz0 - 0.02);
  // the door, its mat, shoes, a pile of post; the mirror a little crooked; hooks with two coats; a scuff on the wall
  const d = door({ col: '#b9523d', frame: '#e0d8c6' }); d.root.position.set(0, 0, 0.0); add(d.root);
  S.box(0.9, 0.012, 0.55, '#d99a38', 0, 0.006, 0.45, { solid: false, line: 0.5 }); for (const [x, z, r] of [[-0.7, 0.5, 0.3], [-0.55, 0.62, -0.2], [0.65, 0.4, 1.2]]) S.box(0.11, 0.08, 0.27, '#1c2c4a', x, 0.04, z, { ry: r, solid: false, line: 0.6 });
  for (let i = 0; i < 3; i++) S.box(0.16, 0.004, 0.23, '#ece6d6', 0.28 + i * 0.05, 0.016 + i * 0.004, 0.5 + i * 0.03, { ry: i * 0.4, solid: false, line: 0.4 });
  const m = mirror({ w: 0.55, h: 0.85, frame: '#d99a38' }); m.root.position.set(x0 + 0.03, 1.55, 2.2); m.root.rotation.set(0, Math.PI / 2, 0.035); add(m.root);
  S.box(0.04, 0.08, 0.9, '#8a4a2a', x0 + 0.03, 1.75, 4.0, { solid: false, lit: true }); for (let i = 0; i < 4; i++) S.rod([x0 + 0.04, 1.75, 3.65 + i * 0.23], [x0 + 0.12, 1.79, 3.65 + i * 0.23], 0.012, '#b8a06a', { solid: false });
  for (const [z, c, h] of [[3.75, '#316ea2', 0.95], [4.25, '#b9523d', 0.85]]) S.box(0.16, 0.2, 0.36, c, x0 + 0.12, 1.66, z, { sh: dark(c), lit: true }).box(0.2, h - 0.2, 0.46, c, x0 + 0.14, 1.56 - h / 2, z, { rx: 0.03, sh: dark(c), lit: true }).box(0.04, h - 0.25, 0.04, dark(c, 0.8), x0 + 0.25, 1.5 - h / 2, z, { solid: false, line: 0.5, lit: true }); // two coats on their hooks
  add(stain(0.5, 0.25, '#4a4038', x1 - 0.005, 0.7, 6.3, { ry: -Math.PI / 2 }));
  const lm = lamp({ kind: 'hang', shade: '#e2d8c0', len: 0.3 }); lm.root.position.set(0, HH, 3.2); add(lm.root);
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.3, 0.1, D, '#d4dcec', 0, HH + 0.05, D / 2, { solid: false }); Cl.build(root); S.build(root);
  K.inside = [x0, x1, 0, HH, 0, D];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front is open
  K.spots = { door: { x: -0.2, z: 0.95, yaw: Math.PI, what: 'door' }, post: { x: 0.6, z: 1.75, yaw: -0.6, what: 'post' }, mirror: { x: -0.58, z: 2.6, yaw: -Math.PI / 2, what: 'mirror' },
    rail: { x: -0.55, z: 3.35, yaw: Math.PI / 2, what: 'stairs' }, coats: { x: -0.5, z: 4.6, yaw: -Math.PI / 2, what: 'coats' }, front: { x: 0.35, z: 5.3, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.05, 1.62, 7.9], look: [0.0, 1.3, 0], fov: 46 }, left: { p: [-0.62, 1.7, 7.8], look: [0.45, 1.2, 1.2], fov: 48 }, right: { p: [0.65, 1.7, 7.8], look: [-0.45, 1.2, 1.2], fov: 48 } };
  K.see = () => {};
  K.light = n => lights(n, { lamp: [0, 1.7, 3.2, 2.4], back: { day: '#cfc6b4', evening: '#4c4660', night: '#121830' }, key: { day: [0.3, 0.85, 0.4], evening: [0.6, 0.6, 0.5], night: [0.1, 0.9, 0.4] } });
  K.things = { door: { open: k => d.open(k), at: d.at } };
  K.put = { rail: [sx0 + 0.02, 1.0, 3.8] }; K.walls = { wall: { x: x1 - 0.012, y: 1.6, z: 6.6, yaw: -Math.PI / 2 }, door: { x: 0.0, y: 1.5, z: 0.04, yaw: 0 } };
  K.reset = () => d.open(0); K.update = t => {};
  return K;
}
