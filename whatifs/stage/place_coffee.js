// PLACE coffee: a small coffee bar. A counter on the right with a machine, a glass case, cups; a large window to a street in the back wall;
// a back door; two small tables with chairs by the window, stools at the counter. The contract is place_kitchen.js's head. No words:
// the board behind the counter is drawn with blank lines and a cup.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js'; import { weather } from './place_kitchen.js';
import { Kit, group, dark, planks, floorSheet, flat, stain, cable, lights, plant, door, table, chair, lamp, viewTex } from './stock.js';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.7, tint: true }, add = x => { root.add(x); return x; }, wet = weather(o) !== 'dry', W = 8, D = 7.4, HH = 3.0, wall = '#3d8a86', wsh = '#2e6a68', pan = '#23506a';
  add(floorSheet(W + 0.4, D + 0.4, planks('#b07a4a', '#a67244', '#00000040', 8), 0, D / 2, [W / 1.6, D / 1.6]));
  const S = new Kit({ line: 0.8 }), wx0 = -3.4, wx1 = 0.9, wy0 = 0.75, wy1 = 2.55;
  S.box(wx0 + W / 2, HH, 0.12, wall, (-W / 2 + wx0) / 2, HH / 2, -0.06, { sh: wsh }).box(W / 2 - wx1, HH, 0.12, wall, (wx1 + W / 2) / 2, HH / 2, -0.06, { sh: wsh }).box(wx1 - wx0, wy0, 0.12, pan, (wx0 + wx1) / 2, wy0 / 2, -0.06).box(wx1 - wx0, HH - wy1, 0.12, wall, (wx0 + wx1) / 2, (HH + wy1) / 2, -0.06, { sh: wsh });
  S.box(0.12, HH, D + 1.2, dark(wall, 0.93), -W / 2 - 0.06, HH / 2, D / 2 + 0.6, { sh: wsh, line: 0, lit: true }).box(0.12, HH, D + 1.2, dark(wall, 0.93), W / 2 + 0.06, HH / 2, D / 2 + 0.6, { sh: wsh, line: 0, lit: true });
  S.box(W / 2 + wx0, 1.0, 0.03, pan, (-W / 2 + wx0) / 2, 0.5, 0.015, { solid: false }).box(W / 2 - wx1, 1.0, 0.03, pan, (wx1 + W / 2) / 2, 0.5, 0.015, { solid: false }).box(0.03, 1.0, D, pan, -W / 2 + 0.015, 0.5, D / 2, { solid: false, lit: true }).box(W, 0.05, 0.05, '#1c2c4a', 0, 1.0, 0.03, { solid: false }).box(0.05, 0.05, D, '#1c2c4a', -W / 2 + 0.03, 1.0, D / 2, { solid: false, lit: true });
  for (let i = 0; i <= 3; i++) S.box(0.07, wy1 - wy0, 0.1, '#1c2c4a', wx0 + i * (wx1 - wx0) / 3, (wy0 + wy1) / 2, 0.0, { solid: false }); S.box(wx1 - wx0, 0.08, 0.12, '#1c2c4a', (wx0 + wx1) / 2, wy1, 0.0, { solid: false }).box(wx1 - wx0 + 0.1, 0.06, 0.35, '#8a4a2a', (wx0 + wx1) / 2, wy0, 0.14);
  const st = viewTex('street', 1024, 512); add(flat(wx1 - wx0 + 2, wy1 - wy0 + 1.5, st, (wx0 + wx1) / 2, (wy0 + wy1) / 2 + 0.2, -1.2)); K.street = st; const view = root.children[root.children.length - 1];
  // the pane is tinted: the street behind a face is one calm colour, not a chequer of windows
  const pane = drawTex(4, 4, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(74,134,168,0.62)'; g.fillRect(0, 0, w, h); }); add(flat(wx1 - wx0, wy1 - wy0, pane, (wx0 + wx1) / 2, (wy0 + wy1) / 2, -0.08, { flat: 1, transparent: true, order: 2 }));
  const bd = door({ col: '#b9523d', frame: '#1c2c4a' }); bd.root.position.set(2.75, 0, 0.0); add(bd.root);
  // the counter along the right, its machine, a glass case, cups, a board with no words
  S.box(0.75, 1.0, 3.6, '#8a4a2a', 3.15, 0.5, 2.8, { sh: '#6e3820' }).box(0.85, 0.05, 3.7, '#f4ecd8', 3.12, 1.025, 2.8).box(0.04, 0.85, 3.5, '#b9523d', 2.76, 0.45, 2.8, { solid: false });
  S.box(0.55, 0.45, 0.62, '#b8bcbc', 3.25, 1.275, 1.6, { sh: '#8a8e90' }).box(0.5, 0.06, 0.6, '#2c2c30', 3.25, 1.51, 1.6).box(0.12, 0.14, 0.1, '#2c2c30', 3.0, 1.12, 1.45, { solid: false }).box(0.12, 0.14, 0.1, '#2c2c30', 3.0, 1.12, 1.75, { solid: false }).cyl(0.03, 0.03, 0.06, '#e6e0d4', 2.98, 1.08, 1.45, { s: 8, solid: false });
  for (let i = 0; i < 5; i++) S.cyl(0.04, 0.035, 0.09, '#e6e0d4', 3.35, 1.58 + i * 0.07, 1.95, { s: 8, solid: false, rz: i === 4 ? 0.12 : 0 }); cable(S, [3.5, 1.2, 1.3], [3.95, 0.4, 1.2], 0.1);
  S.box(0.6, 0.38, 1.0, '#c9d2d2', 3.12, 1.24, 3.4, { solid: false, line: 0.6 }).box(0.56, 0.02, 0.96, '#a8805a', 3.12, 1.15, 3.4, { solid: false, line: 0 }); for (let i = 0; i < 4; i++) S.ball(0.07, 0.035, 0.07, i % 2 ? '#c9965a' : '#b8804a', 3.12, 1.18, 3.0 + i * 0.25, { solid: false, line: 0.5, s: 8, s2: 5 });
  const bt = drawTex(256, 192, (g, w, h) => { g.fillStyle = '#23272a'; g.fillRect(0, 0, w, h); g.strokeStyle = '#d8d2c4'; g.lineWidth = 3; for (let r = 0; r < 6; r++) { g.beginPath(); g.moveTo(20, 30 + r * 24); g.lineTo(130 + (r * 37) % 60, 30 + r * 24); g.stroke(); g.beginPath(); g.moveTo(200, 30 + r * 24); g.lineTo(232, 30 + r * 24); g.stroke(); } g.beginPath(); g.arc(196, 170, 14, 0, Math.PI); g.stroke(); });
  S.box(0.05, 0.9, 1.25, '#1c2c4a', W / 2 - 0.03, 2.05, 2.6, { solid: false, lit: true }); add(flat(1.15, 0.8, bt, W / 2 - 0.07, 2.05, 2.6, { ry: -Math.PI / 2 })).rotation.z = 0.03;
  for (const z of [2.4, 3.3, 4.2]) S.cyl(0.18, 0.18, 0.05, '#1c2c4a', 2.3, 0.72, z, { s: 10 }).cyl(0.03, 0.03, 0.7, '#1c2c4a', 2.3, 0.35, z, { s: 6 }).cyl(0.17, 0.2, 0.03, '#1c2c4a', 2.3, 0.015, z, { s: 10 }); // stools
  S.build(root);
  // two small tables by the window; pendant lamps; a plant; a sugar spill
  for (const [x, z] of [[-2.6, 1.5], [-0.4, 1.45]]) { const t = table({ round: true, w: 0.66, h: 0.74, col: '#1c2c4a', leg: '#2c2c30' }); t.root.position.set(x, 0, z); add(t.root); for (const [dx, ry] of [[-0.58, Math.PI / 2], [0.58, -Math.PI / 2 + 0.25]]) { const c = chair({ col: '#8a4a2a', seat: '#d99a38' }); c.root.position.set(x + dx, 0, z + 0.05); c.root.rotation.y = ry; add(c.root); } }
  const tt = new Kit({ line: 0.6 }); tt.cyl(0.04, 0.035, 0.09, '#e6e0d4', -2.5, 0.79, 1.4, { s: 8, solid: false }).cyl(0.1, 0.1, 0.01, '#e6e0d4', -2.5, 0.745, 1.4, { s: 10, solid: false }).box(0.15, 0.004, 0.08, '#efe8d8', -0.3, 0.744, 1.6, { solid: false, line: 0 }); tt.build(root);
  add(stain(0.18, 0.1, '#f0ead8', -0.48, 0.743, 1.35, { rx: -Math.PI / 2 }));
  K.lamps = [-2.6, -0.4, 3.1].map((x, i) => { const l = lamp({ kind: 'hang', shade: '#1c2c4a', len: 0.9 }); l.root.position.set(x, HH, i === 2 ? 2.4 : 1.5); return add(l.root); });
  const p = plant({ h: 1.1, leaf: '#2f7a5a', pot: '#8a4a2a' }); p.root.position.set(-3.55, 0, 3.4); add(p.root);
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 0.4, '#23506a', 0, HH + 0.05, D / 2, { solid: false }); Cl.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front is open
  K.spots = { window: { x: -1.5, z: 1.35, yaw: 0, what: 'window' }, counter: { x: 1.75, z: 1.8, yaw: -Math.PI / 2, what: 'counter' }, door: { x: 2.0, z: 0.75, yaw: 0, what: 'back door' },
    tables: { x: -2.6, z: 2.7, yaw: Math.PI, what: 'table' }, middle: { x: 0.0, z: 3.0, yaw: 0.5, what: '' }, front: { x: 1.3, z: 4.6, yaw: Math.PI, what: '' } };
  K.views = { front: { p: [0.4, 1.7, 7.1], look: [0.2, 1.3, 0], fov: 52 }, left: { p: [-3.35, 1.7, 6.6], look: [2.2, 1.25, 1.2], fov: 50 }, right: { p: [1.6, 1.7, 6.9], look: [-2.2, 1.25, 1.0], fov: 50 } };
  K.see = () => {};
  K.light = n => { st.set('day', wet); view.material.uniforms.uColor.value.set({ day: '#d8e4f8', evening: '#f0c8d0', night: '#a8bcff' }[n] || '#d8e4f8'); return lights(n, { lamp: [-1.5, 1.4, 1.6, 2.4], back: { day: '#cfc8b8', evening: '#4c4460', night: '#141a2c' }, key: { day: [-0.2, 0.8, 0.55], evening: [0.6, 0.5, 0.6], night: [0.1, 0.9, 0.4] } }); };
  K.things = { door: { open: k => bd.open(k), at: [2.75 + 0.34, 1.0, 0.06] } };
  K.put = { counter: [2.95, 1.06, 2.6], table: [-2.6, 0.76, 1.5] }; K.walls = { wall: { x: 1.6, y: 1.7, z: 0.012, yaw: 0 }, side: { x: -W / 2 + 0.04, y: 1.7, z: 5.0, yaw: Math.PI / 2 } };
  K.reset = () => bd.open(0); K.update = t => {};
  return K;
}
