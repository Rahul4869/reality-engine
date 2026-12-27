// PLACE bedroom: a bed, a wardrobe (opens), a window with a wide night sky, a shelf with an alarm clock, a ceiling lamp.
// The contract is place_kitchen.js's head; its main light is night.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, planks, floorSheet, flat, stain, cable, lights, bed, wardrobe, window, lamp, chair, shelf } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.5, tint: true }, add = x => { root.add(x); return x; }, W = 6.2, D = 5.6, HH = 2.7, wall = '#5084a8', wsh = '#3c6888';
  add(floorSheet(W + 0.4, D + 1.6, planks('#b07a4c', '#a47046', '#00000038', 8), 0, D / 2 + 0.6, [W / 1.4, D / 1.4]));
  const S = new Kit({ line: 0.8 }), wx0 = 2.05, wx1 = 2.95, wy0 = 0.85, wy1 = 2.35;
  S.box(wx0 + W / 2, HH, 0.12, wall, (-W / 2 + wx0) / 2, HH / 2, -0.06, { sh: wsh }).box(W / 2 - wx1, HH, 0.12, wall, (wx1 + W / 2) / 2, HH / 2, -0.06, { sh: wsh }).box(wx1 - wx0, wy0, 0.12, wall, (wx0 + wx1) / 2, wy0 / 2, -0.06, { sh: wsh }).box(wx1 - wx0, HH - wy1, 0.12, wall, (wx0 + wx1) / 2, (HH + wy1) / 2, -0.06, { sh: wsh });
  S.box(0.12, HH, D + 1.4, dark(wall, 0.93), -W / 2 - 0.06, HH / 2, D / 2 + 0.7, { sh: wsh, line: 0, lit: true }).box(0.12, HH, D + 1.4, dark(wall, 0.93), W / 2 + 0.06, HH / 2, D / 2 + 0.7, { sh: wsh, line: 0, lit: true }); S.box(W, 0.08, 0.03, '#5e4a3c', 0, 0.04, 0.015, { solid: false });
  const win = window({ w: wx1 - wx0 - 0.1, h: wy1 - wy0 - 0.1, kind: 'sky', frame: '#e2dacb' }); win.root.position.set((wx0 + wx1) / 2, (wy0 + wy1) / 2, 0.0); add(win.root);
  for (const s of [-1, 1]) S.box(0.42, 1.75, 0.06, '#5a7ab8', (wx0 + wx1) / 2 + s * ((wx1 - wx0) / 2 + 0.22), 1.6, 0.14, { solid: false, sh: '#44609a' }); S.rod([wx0 - 0.6, 2.5, 0.16], [wx1 + 0.6, 2.5, 0.16], 0.012, '#3c3a38', { solid: false });
  // the bed, its head to the back wall; a duvet half off; a sock on the floor; a chair with clothes
  const b = bed({ w: 1.5, l: 2.05, col: '#8a4a2a', sheet: '#d8d0c0', cover: '#b9523d' }); b.root.position.set(-1.75, 0, 0.04); add(b.root);
  S.box(0.45, 0.5, 0.4, '#8a4a2a', -0.7, 0.25, 0.25).box(0.04, 0.02, 0.3, '#c9c2b2', -0.6, 0.51, 0.25, { solid: false }); // bedside chest
  const sk = new Kit({ line: 0.6 }); sk.box(0.2, 0.02, 0.08, '#8a96a6', 0.2, 0.01, 2.6, { ry: 0.7, solid: false }).box(0.07, 0.02, 0.1, '#8a96a6', 0.27, 0.01, 2.66, { ry: 0.7, solid: false }); cable(sk, [-0.6, 0.52, 0.2], [-0.4, 0.3, 0.03], 0.08); sk.build(root);
  const ch = chair({ col: '#5a4a3e', seat: '#6e5a48' }); ch.root.position.set(-2.55, 0, 3.4); ch.root.rotation.y = 1.2; add(ch.root); const cl = new Kit({ line: 0.7 }); cl.box(0.45, 0.07, 0.4, '#b9523d', -2.55, 0.52, 3.4, { ry: 1.0, solid: false }).box(0.12, 0.35, 0.3, '#b9523d', -2.72, 0.75, 3.35, { ry: 1.2, solid: false }); cl.build(root);
  // the shelf and its alarm clock; the wardrobe on the right wall; a lamp from the ceiling
  const sh = shelf({ w: 0.7, rows: 1, items: false }); sh.root.position.set(-0.55, 2.05, 0); add(sh.root); const bk = new Kit({ line: 0.7 }); for (let i = 0; i < 4; i++) bk.box(0.045, 0.2 + 0.03 * (i % 2), 0.17, ['#7a5a4c', '#5c6a7a', '#8a7a5a', '#6a7a5c'][i], -0.8 + i * 0.05, 2.17, 0.12, { solid: false }); bk.build(root);
  const al = group(-0.35, 2.07, 0.12), ak = new Kit({ line: 0.8 }); ak.cyl(0.07, 0.07, 0.05, '#8a3c38', 0, 0.08, 0, { rx: Math.PI / 2, s: 14, solid: false }).cyl(0.058, 0.058, 0.01, '#ece6d6', 0, 0.08, 0.026, { rx: Math.PI / 2, s: 14, solid: false, line: 0 }).ball(0.03, 0.02, 0.03, '#b8a06a', -0.05, 0.155, 0, { solid: false, s: 8, s2: 5 }).ball(0.03, 0.02, 0.03, '#b8a06a', 0.05, 0.155, 0, { solid: false, s: 8, s2: 5 }).box(0.008, 0.04, 0.004, '#1f1d24', 0, 0.095, 0.033, { solid: false, line: 0 }).box(0.03, 0.006, 0.004, '#1f1d24', 0.012, 0.08, 0.033, { solid: false, line: 0 }).rod([-0.04, 0.03, 0], [-0.055, 0.0, 0], 0.006, '#3c3a38', { solid: false }).rod([0.04, 0.03, 0], [0.055, 0.0, 0], 0.006, '#3c3a38', { solid: false }); ak.build(al); add(al); K.alarm = al;
  const wr = wardrobe({ w: 1.1, h: 2.05, d: 0.6, col: '#527e9e' }); wr.root.position.set(W / 2, 0, 2.6); wr.root.rotation.y = -Math.PI / 2; add(wr.root); wr.root.traverse(o => { if (o.isMesh && o.material.side !== THREE.BackSide && o.material.uniforms?.uFlat) { o.material.uniforms.uFlat.value = 1; o.castShadow = false; } });
  const lm = lamp({ kind: 'hang', shade: '#e2b866', len: 0.5 }); lm.root.position.set(0.2, HH, 2.4); add(lm.root);
  add(stain(0.6, 0.4, '#6a5a44', -2.9, 2.2, 1.0, { ry: Math.PI / 2 })); // a mark on the wall where the bed rubs
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 1.4, '#d4dcec', 0, HH + 0.05, D / 2 + 0.7, { solid: false }); Cl.build(root); S.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 1.4];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front is open
  K.spots = { bedside: { x: -0.35, z: 1.05, yaw: -0.4, what: 'bed' }, window: { x: 1.4, z: 0.95, yaw: 0, what: 'window' }, foot: { x: -1.75, z: 2.75, yaw: 0, what: 'bed' },
    middle: { x: 0.55, z: 2.4, yaw: 0.3, what: '' }, wardrobe: { x: 1.75, z: 3.35, yaw: -Math.PI / 2, what: 'wardrobe' }, front: { x: -0.6, z: 3.95, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.1, 1.6, 6.3], look: [0.1, 1.2, 0], fov: 50 }, left: { p: [-2.5, 1.65, 5.9], look: [1.5, 1.05, 0.8], fov: 48 }, right: { p: [2.4, 1.65, 6.0], look: [-1.6, 1.05, 0.8], fov: 48 } };
  K.see = () => {};
  K.light = n => { win.set(n); return lights(n, { lamp: [0.2, 1.6, 2.4, 2.6], back: { day: '#cfc6b4', evening: '#4c4660', night: '#121830' }, key: { day: [0.4, 0.75, 0.55], evening: [0.7, 0.45, 0.55], night: [0.2, 0.85, 0.5] } }); };
  K.things = { wardrobe: { open: k => wr.open(k), at: [W / 2 - 0.66, 1.05, 2.54] }, window: { open: k => win.open(k), at: [wx1 - 0.2, 1.6, 0.05] } };
  K.put = { shelf: [-0.55, 2.08, 0.12], chest: [-0.7, 0.51, 0.25] }; K.walls = { wall: { x: -1.75, y: 1.7, z: 0.012, yaw: 0 }, wardrobe: { x: W / 2 - 0.61, y: 1.5, z: 2.9, yaw: -Math.PI / 2 } };
  K.reset = () => { wr.open(0); win.open(0); }; K.update = t => { K.alarm.rotation.z = 0; };
  return K;
}
