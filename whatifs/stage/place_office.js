// PLACE office: desks with screens and chairs, a large wall clock with a thin red second hand (it runs with t), a lift with two doors
// (open(k) slides them apart), a printer, a window high above a town. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, tiles, floorSheet, flat, stain, cable, lights, plant, bin, clock, chair, table, viewTex } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root }, add = x => { root.add(x); return x; }, W = 10, D = 8.6, HH = 3.0, wall = '#acb184', wsh = '#888c68';
  add(floorSheet(W + 0.4, D + 0.4, tiles('#5e7884', '#58717c', '#00000020', 2), 0, D / 2, [W / 0.6, D / 0.6]));
  const S = new Kit({ line: 0.8 }); const wx0 = 0.6, wx1 = 4.6, wy0 = 0.9, wy1 = 2.6;
  S.box(wx0 + W / 2, HH, 0.12, wall, (-W / 2 + wx0) / 2, HH / 2, -0.06, { sh: wsh }).box(W / 2 - wx1, HH, 0.12, wall, (wx1 + W / 2) / 2, HH / 2, -0.06, { sh: wsh }).box(wx1 - wx0, wy0, 0.12, wall, (wx0 + wx1) / 2, wy0 / 2, -0.06, { sh: wsh }).box(wx1 - wx0, HH - wy1, 0.12, wall, (wx0 + wx1) / 2, (HH + wy1) / 2, -0.06, { sh: wsh });
  S.box(0.12, HH, D + 1.4, dark(wall, 0.94), -W / 2 - 0.06, HH / 2, D / 2 + 0.7, { sh: wsh, line: 0 }).box(0.12, HH, D + 1.4, dark(wall, 0.94), W / 2 + 0.06, HH / 2, D / 2 + 0.7, { sh: wsh, line: 0 }); S.box(W, 0.1, 0.03, '#4a4a44', 0, 0.05, 0.015, { solid: false });
  for (let i = 0; i <= 4; i++) S.box(0.06, wy1 - wy0, 0.1, '#6c6e66', wx0 + i * (wx1 - wx0) / 4, (wy0 + wy1) / 2, 0.0, { solid: false }); S.box(wx1 - wx0, 0.06, 0.12, '#6c6e66', (wx0 + wx1) / 2, wy0, 0.02, { solid: false }).box(wx1 - wx0, 0.06, 0.12, '#6c6e66', (wx0 + wx1) / 2, wy1, 0.02, { solid: false }).box(wx1 - wx0 + 0.1, 0.05, 0.25, '#c8c2b0', (wx0 + wx1) / 2, wy0 - 0.05, 0.1, { solid: false });
  const town = viewTex('town', 1024, 512); add(flat(wx1 - wx0 + 1.6, wy1 - wy0 + 1.0, town, (wx0 + wx1) / 2, (wy0 + wy1) / 2, -0.5)); K.town = town;
  // the lift: a steel frame, a dark car behind, two doors
  const lx = -3.1; S.box(1.5, 2.45, 0.14, '#9aa0a2', lx, 1.225, 0.02, { solid: false, sh: '#767c80' }); S.box(1.2, 2.2, 0.05, '#3a3e46', lx, 1.1, -0.9, { solid: false }); S.box(0.05, 2.2, 0.9, '#5a5e66', lx - 0.6, 1.1, -0.45, { solid: false }).box(0.05, 2.2, 0.9, '#5a5e66', lx + 0.6, 1.1, -0.45, { solid: false }).box(1.2, 0.04, 0.9, '#6a6458', lx, 0.0, -0.45, { solid: false });
  S.box(0.1, 0.22, 0.04, '#5c6066', lx + 0.95, 1.2, 0.03, { solid: false }); S.ball(0.025, 0.025, 0.01, '#d8c07a', lx + 0.95, 1.25, 0.055, { solid: false, line: 0 }); S.ball(0.025, 0.025, 0.01, '#d8c07a', lx + 0.95, 1.15, 0.055, { solid: false, line: 0 });
  K.liftDoors = [-1, 1].map(s => { const g = group(lx + s * 0.3, 0, 0.06), d = new Kit({ line: 0.8 }); d.box(0.6, 2.2, 0.04, '#b4b8b8', 0, 1.1, 0, { sh: '#8c9294', solid: false }); d.box(0.01, 2.0, 0.045, '#8c9294', -s * 0.29, 1.1, 0.002, { line: 0, solid: false }); d.build(g); add(g); return { g, s }; });
  // desks, screens, chairs; a printer on a cabinet; papers, a mug ring, a cable bundle, a plant that gave up
  const desk = (x, z, ry, n) => { const g = group(x, 0, z, ry), k = new Kit({ line: 0.8 }); k.box(1.4, 0.04, 0.72, '#c4ad88', 0, 0.74, 0, { sh: '#9a8666' }).box(0.04, 0.72, 0.68, '#5a5a58', -0.66, 0.36, 0).box(0.04, 0.72, 0.68, '#5a5a58', 0.66, 0.36, 0).box(1.3, 0.35, 0.02, '#5a5a58', 0, 0.5, -0.33, { solid: false });
    k.box(0.56, 0.34, 0.03, '#26292e', 0.1, 1.06, -0.18, { solid: false }); const sc = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); sc.box(0.5, 0.28, 0.005, ['#6a8aa6', '#7a9a86', '#8a7a9a', '#6a8aa6'][n % 4], 0.1, 1.06, -0.163); sc.build(g); k.box(0.05, 0.16, 0.05, '#26292e', 0.1, 0.84, -0.18, { solid: false }).box(0.2, 0.012, 0.15, '#26292e', 0.1, 0.766, -0.16, { solid: false }).box(0.44, 0.015, 0.14, '#3a3d44', 0.1, 0.768, 0.1, { solid: false, line: 0.5 });
    if (n % 2) k.box(0.21, 0.02, 0.3, '#ece6d8', -0.42, 0.77, 0.05, { ry: 0.25, solid: false, line: 0.5 }); if (n === 1) k.cyl(0.04, 0.035, 0.1, '#7a4a3e', 0.5, 0.81, 0.12, { s: 8, solid: false }); cable(k, [0.3, 0.75, -0.3], [0.2, 0.02, -0.3], 0.05); k.build(g); add(g);
    const c = chair({ col: '#3c4352', seat: '#46506a' }); c.root.position.set(x + Math.sin(ry) * 0.7 + (n === 2 ? 0.25 : 0), 0, z + Math.cos(ry) * 0.7); c.root.rotation.y = ry + Math.PI + (n === 2 ? 0.6 : 0); add(c.root); };
  desk(-2.1, 2.6, 0, 0); desk(0.7, 2.6, 0, 1); desk(3.4, 2.6, 0, 2); desk(-0.7, 4.9, 0, 3); desk(2.3, 4.9, 0, 1);
  const P = new Kit({ line: 0.8 }); P.box(0.6, 0.7, 0.55, '#7c7f78', -4.55, 0.35, 4.2).box(0.55, 0.3, 0.5, '#d6d2c8', -4.55, 0.85, 4.2, { sh: '#a8a498' }).box(0.4, 0.04, 0.3, '#ece6d8', -4.55, 1.02, 4.25, { solid: false }).box(0.3, 0.02, 0.22, '#2c2f34', -4.4, 1.0, 4.0, { solid: false, line: 0.4 }); cable(P, [-4.8, 0.85, 4.45], [-4.95, 0.3, 4.6], 0.1);
  const ck = K.clock = clock({ r: 0.32, second: true, rim: '#2e2e34', face: '#ebe6d8' }); ck.root.position.set(-0.8, 2.3, 0.04); add(ck.root);
  const pl = plant({ h: 0.9, leaf: '#8a8456', pot: '#5e6066' }); pl.root.position.set(4.6, 0, 0.6); add(pl.root); const b = bin({ col: '#4a4e54' }); b.root.scale.setScalar(0.6); b.root.position.set(4.2, 0, 3.4); add(b.root);
  add(stain(0.12, 0.12, '#6a4a3a', 0.4, 0.762, 2.75, { rx: -Math.PI / 2 }));
  P.box(0.05, 1.0, 1.6, '#9a7a5a', -W / 2 + 0.03, 1.6, 2.2, { solid: false }); for (const [y, z, c, r] of [[1.85, 1.75, '#ece6d8', 0.05], [1.8, 2.15, '#d9c48a', -0.04], [1.45, 1.9, '#ece6d8', 0.02], [1.5, 2.5, '#b8c9b0', 0.08], [1.85, 2.6, '#ece6d8', -0.03]]) P.box(0.01, 0.28, 0.21, c, -W / 2 + 0.06, y, z, { rx: r, solid: false, line: 0.5 }); P.build(root); // a pinboard, papers, no words
  // ceiling with its lights, casting nothing
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 0.4, '#d2c4a2', 0, HH + 0.05, D / 2, { solid: false, sh: '#c4bfb0' }); Cl.build(root); const Lt = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) Lt.box(1.2, 0.03, 0.3, '#f4f0e2', -3.2 + i * 3.2, HH - 0.02, 1.6 + j * 2.6); Lt.build(root);
  S.build(root);
  K.spots = { lift: { x: -3.1, z: 1.1, yaw: 0, what: 'lift' }, clock: { x: -0.7, z: 1.25, yaw: 0, what: 'clock' }, window: { x: 2.1, z: 1.3, yaw: 0.2, what: 'window' },
    desks: { x: -3.9, z: 3.8, yaw: 0.8, what: 'desk' }, aisle: { x: 0.8, z: 3.85, yaw: Math.PI, what: '' }, front: { x: 3.9, z: 6.6, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.3, 1.95, 8.4], look: [0.3, 1.15, 0], fov: 50 }, left: { p: [-4.4, 1.7, 7.9], look: [2.0, 1.25, 1.0], fov: 48 }, right: { p: [4.5, 1.7, 7.9], look: [-2.0, 1.25, 1.0], fov: 48 } };
  K.see = () => {};
  K.light = n => { town.set(n); const l = lights(n, { back: { day: '#d6d4c8', evening: '#5a5670', night: '#161c30' }, key: { day: [-0.3, 0.8, 0.5], evening: [0.6, 0.5, 0.6], night: [-0.2, 0.9, 0.4] } }); U.uKeyRoom.value.set(n === 'day' ? '#ffffff' : '#eee6d6'); U.uShRoom.value.set(n === 'day' ? '#b6b8c4' : '#8e92aa'); return l; };
  K.things = { lift: { open: k => K.liftDoors.forEach(({ g, s }) => g.position.x = lx + s * (0.3 + 0.56 * k)), at: [lx + 0.95, 1.2, 0.1] } };
  K.put = { desk: [0.7, 0.76, 2.6], printer: [-4.55, 1.03, 4.2] }; K.walls = { wall: { x: -4.4, y: 1.6, z: 0.012, yaw: 0 }, lift: { x: -1.9, y: 1.5, z: 0.012, yaw: 0 } };
  K.reset = () => K.things.lift.open(0); K.update = t => { const s = 9 * 3600 + 41 * 60 + 12 + t; ck.set(Math.floor(s / 3600), Math.floor(s / 60) % 60, Math.floor(s % 60)); }; // the second hand ticks, it does not glide
  return K;
}
