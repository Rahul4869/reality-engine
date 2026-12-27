// PLACE office: desks with screens and chairs, a large wall clock with a thin red second hand (it runs with t), a lift with two doors
// (open(k) slides them apart), a printer, a window high above a town. A teal wall behind every face, mint above, petrol below; the rooms's light falls
// in hard cones from two ceiling fittings. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, tiles, floorSheet, flat, stain, cable, lights, plant, bin, clock, viewTex } from './stock.js'; import { pools, near } from './law.js'; import { officechair } from './props.js';
const TEAL = '#ffe8bc', MINT = '#f4e2b6', PETROL = '#3f7f96', NAVY = '#1c2c4a', WOOD = '#d99a38', CREAM = '#f4ecd8', CORAL = '#b9523d';
// a mug with its own colour
const mug = (k, col, x, y, z) => { k.cyl(0.045, 0.04, 0.1, col, x, y + 0.05, z, { s: 12, solid: false }); k.add(new THREE.TorusGeometry(0.028, 0.008, 5, 12), col, x + 0.052, y + 0.052, z); };
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.8, edge: [WOOD, PETROL] }, add = x => { root.add(x); return x; }, W = 10, D = 8.6, HH = 3.0;
  add(floorSheet(W + 0.4, D + 0.4, tiles('#86a8ba', '#7c9eb0', '#00000018', 2), 0, D / 2, [W / 1.2, D / 1.2]));
  const S = new Kit({ line: 0.8 }); const wx0 = 2.95, wx1 = 4.6, wy0 = 0.9, wy1 = 2.2;
  S.box(wx0 + W / 2, HH, 0.12, TEAL, (-W / 2 + wx0) / 2, HH / 2, -0.06).box(W / 2 - wx1, HH, 0.12, TEAL, (wx1 + W / 2) / 2, HH / 2, -0.06).box(wx1 - wx0, wy0, 0.12, TEAL, (wx0 + wx1) / 2, wy0 / 2, -0.06).box(wx1 - wx0, HH - wy1, 0.12, TEAL, (wx0 + wx1) / 2, (HH + wy1) / 2, -0.06);
  S.box(0.12, HH, D + 1.4, TEAL, -W / 2 - 0.06, HH / 2, D / 2 + 0.7, { line: 0, lit: true }).box(0.12, HH, D + 1.4, TEAL, W / 2 + 0.06, HH / 2, D / 2 + 0.7, { line: 0, lit: true });
  // the two bands round the room: mint over the heads, petrol under the hands
  S.box(wx1 < W / 2 ? W : W, 0.7, 0.02, MINT, 0, 2.62, 0.006, { solid: false, line: 0.5 }).box(wx0 + W / 2, 0.62, 0.025, PETROL, (-W / 2 + wx0) / 2, 0.31, 0.01, { solid: false }).box(W / 2 - wx0, 0.62, 0.025, PETROL, (wx0 + W / 2) / 2, 0.31, 0.01, { solid: false });
  for (const x of [-W / 2 + 0.012, W / 2 - 0.012]) S.box(0.02, 0.7, D, MINT, x, 2.62, D / 2, { solid: false, line: 0.5, lit: true }).box(0.025, 0.62, D, PETROL, x, 0.31, D / 2, { solid: false, lit: true });
  for (let i = 0; i <= 2; i++) S.box(0.06, wy1 - wy0, 0.1, CREAM, wx0 + i * (wx1 - wx0) / 2, (wy0 + wy1) / 2, 0.0, { solid: false }); for (const y of [wy0, wy1]) S.box(wx1 - wx0, 0.06, 0.12, CREAM, (wx0 + wx1) / 2, y, 0.02, { solid: false }); S.box(wx1 - wx0 + 0.1, 0.05, 0.25, CREAM, (wx0 + wx1) / 2, wy0 - 0.05, 0.1, { solid: false });
  // a glass door in the right wall, its badge reader beside it
  S.box(0.04, 2.2, 1.0, NAVY, W / 2 - 0.02, 1.1, 4.2, { solid: false }).box(0.02, 2.04, 0.86, '#6fa8c0', W / 2 - 0.045, 1.04, 4.2, { solid: false, line: 0.4 }).box(0.03, 0.05, 0.86, CREAM, W / 2 - 0.05, 1.05, 4.2, { solid: false }).box(0.04, 0.16, 0.1, NAVY, W / 2 - 0.04, 1.2, 4.88, { solid: false }).box(0.015, 0.03, 0.04, '#7fd08a', W / 2 - 0.065, 1.24, 4.88, { solid: false, line: 0 });
  const town = viewTex('town', 1024, 512); add(flat(wx1 - wx0 + 0.5, wy1 - wy0 + 0.5, town, (wx0 + wx1) / 2, (wy0 + wy1) / 2, -0.5)); K.town = town;
  // the lift: a steel frame, a dark car behind, two doors
  const lx = -3.1; S.box(1.5, 2.45, 0.14, '#4a86a8', lx, 1.225, 0.02, { solid: false }); S.box(1.2, 2.2, 0.05, NAVY, lx, 1.1, -0.9, { solid: false }); S.box(0.05, 2.2, 0.9, '#5a5e66', lx - 0.6, 1.1, -0.45, { solid: false }).box(0.05, 2.2, 0.9, '#5a5e66', lx + 0.6, 1.1, -0.45, { solid: false }).box(1.2, 0.04, 0.9, '#6a6458', lx, 0.0, -0.45, { solid: false });
  S.box(0.1, 0.22, 0.04, '#5c6066', lx + 0.95, 1.2, 0.03, { solid: false }); S.ball(0.025, 0.025, 0.01, '#d8c07a', lx + 0.95, 1.25, 0.055, { solid: false, line: 0 }); S.ball(0.025, 0.025, 0.01, '#d8c07a', lx + 0.95, 1.15, 0.055, { solid: false, line: 0 });
  K.liftDoors = [-1, 1].map(s => { const g = group(lx + s * 0.3, 0, 0.06), d = new Kit({ line: 0.8 }); d.box(0.6, 2.2, 0.04, '#6aa5c2', 0, 1.1, 0, { solid: false }); d.box(0.01, 2.0, 0.045, NAVY, -s * 0.29, 1.1, 0.002, { line: 0, solid: false }); d.build(g); add(g); return { g, s }; });
  // desks, screens, wheeled chairs: two of them with a mug each, and one bigger desk
  const desk = (x, z, ry, n) => { const g = group(x, 0, z, ry), k = new Kit({ line: 0.8 }); k.box(1.4, 0.045, 0.72, WOOD, 0, 0.74, 0).box(0.05, 0.72, 0.68, NAVY, -0.66, 0.36, 0).box(0.05, 0.72, 0.68, NAVY, 0.66, 0.36, 0).box(1.3, 0.35, 0.02, PETROL, 0, 0.5, -0.33, { solid: false });
    k.box(0.56, 0.34, 0.03, NAVY, 0.1, 1.06, -0.18, { solid: false }); const sc = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); sc.box(0.5, 0.28, 0.005, '#7fc0c8', 0.1, 1.06, -0.163); sc.build(g); k.box(0.05, 0.16, 0.05, NAVY, 0.1, 0.84, -0.18, { solid: false }).box(0.2, 0.012, 0.15, NAVY, 0.1, 0.766, -0.16, { solid: false }).box(0.44, 0.015, 0.14, NAVY, 0.1, 0.768, 0.1, { solid: false, line: 0.5 });
    if (n % 2) k.box(0.21, 0.02, 0.3, CREAM, -0.42, 0.77, 0.05, { ry: 0.25, solid: false, line: 0.5 }); if (n === 0) mug(k, '#2f8f5a', 0.5, 0.763, 0.12); if (n === 2) mug(k, '#316ea2', -0.45, 0.763, 0.14);
    cable(k, [0.3, 0.75, -0.3], [0.2, 0.02, -0.3], 0.05); k.build(g); add(g);
    const c = officechair({ col: CORAL }); c.root.position.set(x + Math.sin(ry) * 0.7 + (n === 2 ? 0.25 : 0), 0, z + Math.cos(ry) * 0.7); c.root.rotation.y = ry + Math.PI + (n === 2 ? 0.6 : 0); add(c.root); };
  desk(-2.1, 2.6, 0, 0); desk(0.7, 2.6, 0, 1); desk(3.4, 2.6, 0, 2); desk(-0.7, 4.9, 0, 3);
  // the bigger desk: a bowl and spoon, a paper, a pen, a drawer left a little open
  const H = new Kit({ line: 0.9 }); H.box(1.7, 0.06, 0.85, '#8a4a2a', 2.3, 0.73, 4.9).box(0.45, 0.68, 0.78, '#6e3820', 1.7, 0.35, 4.9).box(0.07, 0.7, 0.78, '#6e3820', 3.08, 0.35, 4.9).box(0.4, 0.16, 0.06, '#8a4a2a', 1.7, 0.55, 5.36, { solid: false }).box(0.14, 0.025, 0.03, WOOD, 1.7, 0.56, 5.4, { solid: false });
  H.lathe([[0.02, 0], [0.085, 0.005], [0.12, 0.06], [0.105, 0.062], [0.075, 0.02], [0, 0.018]], CREAM, 2.0, 0.762, 4.98, { s: 20, solid: false }).cyl(0.096, 0.096, 0.01, '#d9702e', 2.0, 0.808, 4.98, { s: 20, solid: false, line: 0 }).box(0.17, 0.012, 0.022, '#c9d2dc', 2.19, 0.766, 5.08, { ry: -0.5, solid: false }).box(0.23, 0.008, 0.31, CREAM, 2.5, 0.766, 5.0, { ry: -0.12, solid: false, line: 0.5 }).box(0.16, 0.004, 0.012, NAVY, 2.5, 0.772, 4.92, { ry: -0.12, solid: false, line: 0 }).box(0.16, 0.004, 0.012, NAVY, 2.49, 0.772, 4.96, { ry: -0.12, solid: false, line: 0 }).box(0.014, 0.014, 0.15, NAVY, 2.7, 0.775, 5.02, { ry: 0.5, solid: false }); H.build(root);
  { const c = officechair({ col: NAVY }); c.root.position.set(2.3, 0, 4.2); add(c.root); }
  const P = new Kit({ line: 0.8 }); P.box(0.6, 0.7, 0.55, PETROL, -4.55, 0.35, 4.2).box(0.55, 0.3, 0.5, CREAM, -4.55, 0.85, 4.2).box(0.4, 0.04, 0.3, '#ece6d8', -4.55, 1.02, 4.25, { solid: false }).box(0.3, 0.02, 0.22, '#2c2f34', -4.4, 1.0, 4.0, { solid: false, line: 0.4 }); cable(P, [-4.8, 0.85, 4.45], [-4.95, 0.3, 4.6], 0.1);
  const ck = K.clock = clock({ r: 0.32, second: true, rim: NAVY, face: CREAM }); ck.root.position.set(-0.8, 2.32, 0.05); add(ck.root);
  const pl = plant({ h: 0.9, leaf: '#3d8a6a', pot: CORAL }); pl.root.position.set(4.6, 0, 0.6); add(pl.root); const b = bin({ col: NAVY }); b.root.scale.setScalar(0.6); b.root.position.set(4.2, 0, 3.4); add(b.root);
  add(stain(0.12, 0.12, '#6a4a3a', 0.4, 0.762, 2.75, { rx: -Math.PI / 2 }));
  P.box(0.05, 1.0, 1.6, '#ffe8b8', -W / 2 + 0.04, 1.6, 2.2, { solid: false, lit: true }); for (const [y, z, c, r] of [[1.85, 1.75, CREAM, 0.05], [1.8, 2.15, '#e2b866', -0.04], [1.45, 1.9, CREAM, 0.02], [1.5, 2.5, MINT, 0.08], [1.85, 2.6, CREAM, -0.03]]) P.box(0.01, 0.28, 0.21, c, -W / 2 + 0.075, y, z, { rx: r, solid: false, lit: true, line: 0.5 }); P.build(root); // a pinboard, papers, no words
  // ceiling: two long fittings and no more, casting nothing
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 0.4, '#f0dcb4', 0, HH + 0.05, D / 2, { solid: false }); Cl.build(root); const Lt = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (const [x, z] of [[-2.0, 2.4], [1.9, 4.6]]) Lt.box(1.5, 0.03, 0.4, '#fff4d6', x, HH - 0.02, z); Lt.build(root);
  S.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front (past the floor's end) is open
  K.spots = { lift: { x: -3.1, z: 1.1, yaw: 0, what: 'lift' }, clock: { x: -0.7, z: 1.25, yaw: 0, what: 'clock' }, window: { x: 2.1, z: 1.3, yaw: 0.2, what: 'window' },
    desks: { x: -3.9, z: 3.8, yaw: 0.8, what: 'desk' }, aisle: { x: 0.8, z: 3.85, yaw: Math.PI, what: '' }, front: { x: 3.9, z: 6.6, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.3, 1.95, 8.4], look: [0.3, 1.15, 0], fov: 50 }, left: { p: [-4.4, 1.7, 7.9], look: [2.0, 1.25, 1.0], fov: 48 }, right: { p: [4.5, 1.7, 7.9], look: [-2.0, 1.25, 1.0], fov: 48 } };
  // before the lens: the corner of a desk, its two mugs
  near(K, 'front', { x: -0.64, top: 0.11, w: 0.42, d: 1.6 }, (k, w, h) => { k.box(w, 0.055, 0.4, WOOD, 0, -0.03, -0.1); k.box(w * 0.94, h, 0.06, NAVY, 0, -0.06 - h / 2, -0.02); mug(k, '#2f8f5a', -0.08 * w, 0, -0.08); mug(k, '#316ea2', 0.12 * w, 0, -0.14); });
  K.see = () => {};
  const STATES = { day: { lit: '#fffaf2', shade: '#93a4c8', key: [-0.4, 0.75, 0.52], back: '#8fc4d8', pool: 1.18 }, evening: { lit: '#ffeeda', shade: '#a8988e', key: [0.62, 0.5, 0.58], back: '#4c5a8c', pool: 1.28 }, night: { lit: '#eef0ff', shade: '#6c76b0', key: [-0.35, 0.82, 0.45], back: '#1c2c52', pool: 1.42 } };
  K.light = n => { const S = STATES[n] || STATES.day; town.set(STATES[n] ? n : 'day'); lights(n, {}); U.uRimOn.value = n === 'night' ? 1 : 0; U.uKeyRoom.value.set(S.lit); U.uShRoom.value.set(S.shade);
    pools([[1.9, 4.6, 2.2, 4.8]].map(([x, z, tx, tz]) => ({ kind: 'cone', at: [x, HH - 0.04, z], to: [tx, 0, tz], deg: 27, col: '#ffedc4', gain: S.pool }))); return { key: S.key, back: S.back }; };
  K.things = { lift: { open: k => K.liftDoors.forEach(({ g, s }) => g.position.x = lx + s * (0.3 + 0.56 * k)), at: [lx + 0.95, 1.2, 0.1] } };
  K.put = { desk: [0.7, 0.76, 2.6], printer: [-4.55, 1.03, 4.2] }; K.walls = { wall: { x: -4.4, y: 1.6, z: 0.012, yaw: 0 }, lift: { x: -1.9, y: 1.5, z: 0.012, yaw: 0 } };
  K.reset = () => K.things.lift.open(0); K.update = t => { const s = 10 * 3600 + 20 * 60 + 12 + t; ck.set(Math.floor(s / 3600), Math.floor(s / 60) % 60, Math.floor(s % 60)); }; // the second hand ticks, it does not glide
  return K;
}
