// PLACE livingroom: a family living room. A big rust sofa with cushions facing the camera, a little turned, under a shelf with
// framed pictures (no faces); a window with curtains to a street on the left; a standing lamp by the sofa's left end; a television
// on a low board angled at the right side, its drawer opening; a rug; a door to the hall on the back wall. Deep plum walls, wood
// floor. The contract is place_kitchen.js's head; the two sofa spots are free floor before the cushions, seat = where the sitter lands.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, planks, floorSheet, flat, lights, plant, door, viewTex } from './stock.js'; import { pools } from './law.js';
const PLUM = '#6b3a68', BAND = '#44234c', RUST = '#bc5636', GOLD = '#d99a38', CREAM = '#f0e2c4', NAVY = '#1c2c4a';
const picTex = kind => drawTex(256, 192, (g, w, h) => { g.fillStyle = '#e8d8b8'; g.fillRect(0, 0, w, h);
  if (kind === 0) { g.fillStyle = '#d99a38'; g.beginPath(); g.arc(w * 0.68, h * 0.3, 26, 0, 7); g.fill(); g.fillStyle = '#7a4a72'; g.beginPath(); g.moveTo(0, h); g.lineTo(w * 0.4, h * 0.45); g.lineTo(w * 0.72, h); g.closePath(); g.fill(); g.fillStyle = '#5e7a9a'; g.beginPath(); g.moveTo(w * 0.45, h); g.lineTo(w * 0.8, h * 0.55); g.lineTo(w, h); g.closePath(); g.fill(); }
  else if (kind === 1) { g.strokeStyle = '#2f6a8a'; g.lineWidth = 9; for (let i = 0; i < 3; i++) { g.beginPath(); for (let x = 0; x <= w; x += 8) g.lineTo(x, h * (0.35 + i * 0.2) + Math.sin(x / 24 + i * 2) * 9); g.stroke(); } g.fillStyle = '#b9523d'; g.beginPath(); g.arc(w * 0.25, h * 0.22, 15, 0, 7); g.fill(); }
  else { g.fillStyle = '#8a5a34'; g.fillRect(w * 0.34, h * 0.52, w * 0.32, h * 0.34); g.fillStyle = '#b9543d'; g.beginPath(); g.moveTo(w * 0.28, h * 0.54); g.lineTo(w * 0.5, h * 0.28); g.lineTo(w * 0.72, h * 0.54); g.closePath(); g.fill(); g.fillStyle = '#f4e8c8'; g.fillRect(w * 0.45, h * 0.66, w * 0.1, h * 0.2); g.fillStyle = '#3f6a8a'; g.fillRect(w * 0.36, h * 0.6, w * 0.07, h * 0.08); g.fillRect(w * 0.57, h * 0.6, w * 0.07, h * 0.08); } });
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.6 }, add = x => { root.add(x); return x; }, W = 7.4, D = 6.2, HH = 2.9;
  add(floorSheet(W + 0.4, D + 0.4, planks('#a57645', '#9a6a3e', '#00000038', 8), 0, D / 2, [W / 1.5, D / 1.5]));
  const S = new Kit({ line: 0.8 }), wx0 = -3.0, wx1 = -1.2, wy0 = 0.82, wy1 = 2.38, wsh = dark(PLUM, 0.82);
  S.box(wx0 + W / 2, HH, 0.12, PLUM, (-W / 2 + wx0) / 2, HH / 2, -0.06, { sh: wsh }).box(W / 2 - wx1, HH, 0.12, PLUM, (wx1 + W / 2) / 2, HH / 2, -0.06, { sh: wsh }).box(wx1 - wx0, wy0, 0.12, PLUM, (wx0 + wx1) / 2, wy0 / 2, -0.06, { sh: wsh }).box(wx1 - wx0, HH - wy1, 0.12, PLUM, (wx0 + wx1) / 2, (HH + wy1) / 2, -0.06, { sh: wsh });
  S.box(0.12, HH, D + 1.4, PLUM, -W / 2 - 0.06, HH / 2, D / 2 + 0.7, { sh: wsh, line: 0, lit: true }).box(0.12, HH, D + 1.4, PLUM, W / 2 + 0.06, HH / 2, D / 2 + 0.7, { sh: wsh, line: 0, lit: true });
  S.box(W, 0.5, 0.03, BAND, 0, 0.25, 0.015, { solid: false }).box(W, 0.045, 0.04, CREAM, 0, 0.52, 0.02, { solid: false }).box(0.03, 0.5, D, BAND, -W / 2 + 0.015, 0.25, D / 2, { solid: false, lit: true }).box(0.03, 0.5, D, BAND, W / 2 - 0.015, 0.25, D / 2, { solid: false, lit: true });
  for (let i = 0; i <= 3; i++) S.box(0.07, wy1 - wy0, 0.1, CREAM, wx0 + i * (wx1 - wx0) / 3, (wy0 + wy1) / 2, 0.0, { solid: false }); for (const y of [wy0, wy1]) S.box(wx1 - wx0, 0.08, 0.12, CREAM, (wx0 + wx1) / 2, y, 0.0, { solid: false }); S.box(wx1 - wx0 + 0.12, 0.05, 0.3, '#8a6a48', (wx0 + wx1) / 2, wy0 - 0.04, 0.14);
  const st = viewTex('street', 1024, 512); add(flat(wx1 - wx0 + 2, wy1 - wy0 + 1.5, st, (wx0 + wx1) / 2, (wy0 + wy1) / 2 + 0.2, -1.2)); K.street = st;
  const pane = drawTex(4, 4, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(96,124,176,0.5)'; g.fillRect(0, 0, w, h); }); add(flat(wx1 - wx0, wy1 - wy0, pane, (wx0 + wx1) / 2, (wy0 + wy1) / 2, -0.08, { flat: 1, transparent: true, order: 2 }));
  const bd = door({ col: '#a85438', frame: CREAM }); bd.root.position.set(2.55, 0, 0.0); add(bd.root);
  S.build(root);
  // curtains on a rod, each hanging from its own top pivot so update(t) can sway it a little
  const RK = new Kit({ line: 0.7 }); RK.rod([wx0 - 0.42, 2.52, 0.16], [wx1 + 0.42, 2.52, 0.16], 0.014, '#5e4630', { solid: false }); RK.ball(0.035, 0.035, 0.035, '#5e4630', wx0 - 0.45, 2.52, 0.16, { solid: false, s: 8, s2: 6 }).ball(0.035, 0.035, 0.035, '#5e4630', wx1 + 0.45, 2.52, 0.16, { solid: false, s: 8, s2: 6 }); RK.build(root);
  const curts = [-3.2, -1.0].map(cx => { const g = group(cx, 2.5, 0.16); const ck = new Kit({ line: 0.7 }); for (let i = 0; i < 4; i++) ck.box(0.095, 1.82, 0.05, i % 2 ? '#b57d33' : GOLD, -0.145 + i * 0.097, -0.93, (i % 2) * 0.02, { solid: false, sh: '#8a5f26' }); ck.box(0.42, 0.09, 0.055, '#8a5f26', 0, -1.8, 0.01, { solid: false }); ck.build(g); add(g); return g; });
  // the sofa: a little turned, its seat cushions puffed, throw pillows at the two ends
  const sg = group(0.6, 0, 1.02, 0.1); add(sg); const SF = new Kit({ line: 0.9 });
  SF.box(2.3, 0.1, 0.82, '#8a3d28', 0, 0.06, 0).box(2.5, 0.3, 0.94, RUST, 0, 0.26, 0, { sh: '#8a3d28' }).box(2.5, 0.78, 0.22, RUST, 0, 0.64, -0.37, { sh: '#8a3d28' });
  for (const s of [-1, 1]) { SF.box(0.24, 0.56, 0.94, '#b04e32', s * 1.13, 0.56, 0, { sh: '#7e3822' }); SF.ball(0.14, 0.09, 0.48, '#b85738', s * 1.13, 0.86, 0, { solid: false }); }
  for (const s of [-1, 1]) { SF.ball(0.52, 0.15, 0.34, '#c8643e', s * 0.58, 0.45, 0.08, { sh: '#9a4a2c' }); SF.ball(0.5, 0.34, 0.14, '#c25a38', s * 0.58, 0.8, -0.2, { rx: -0.18, sh: '#8f452c' }); }
  SF.box(0.37, 0.37, 0.12, GOLD, -0.9, 0.62, 0.04, { rz: 0.18, rx: -0.15, sh: '#b57c26' }).box(0.37, 0.37, 0.12, CREAM, 0.92, 0.6, 0.04, { rz: -0.15, rx: -0.15, sh: '#c9b896' });
  SF.build(sg);
  // the standing lamp by the sofa's left end: pole and shade in one kit, the bulb in its own so light() can put it out by day
  const lg = group(-1.15, 0, 0.5); add(lg); const LK = new Kit({ line: 0.8 });
  LK.cyl(0.17, 0.19, 0.035, '#3a2f3f', 0, 0.018, 0, { s: 14 }).rod([0, 0.02, 0], [0, 1.42, 0], 0.014, '#3a2f3f', { solid: false });
  LK.lathe([[0.24, 1.26], [0.25, 1.29], [0.17, 1.58], [0.16, 1.6]], GOLD, 0, 0, 0, { s: 16, solid: false, sh: '#b57c26' }); LK.build(lg);
  const BG = new Kit({ glow: 1, line: 0, cast: false }); BG.ball(0.055, 0.055, 0.055, '#ffe9ae', 0, 1.36, 0, { solid: false }); const bulb = BG.build(lg);
  // shelf above the sofa with framed pictures that have no faces, and two books at its left end
  const SH = new Kit({ line: 0.7 }); SH.box(1.55, 0.05, 0.26, '#8a6a48', 0.6, 1.78, 0.15).box(0.05, 0.2, 0.05, '#5e4630', 0.0, 1.66, 0.1, { solid: false }).box(0.05, 0.2, 0.05, '#5e4630', 1.2, 1.66, 0.1, { solid: false });
  for (const [x, c] of [[-0.08, '#b9543d'], [-0.03, '#3f6a8a']]) SH.box(0.045, 0.24, 0.18, c, x, 1.925, 0.14, { solid: false });
  SH.build(root);
  for (const [x, w, h, k] of [[0.24, 0.44, 0.34, 0], [0.73, 0.5, 0.38, 1], [1.2, 0.4, 0.3, 2]]) { const F = new Kit({ line: 0.7 }); F.box(w, h, 0.04, '#5e4630', x, 1.805 + h / 2, 0.14, { solid: false }); F.build(root); add(flat(w - 0.09, h - 0.09, picTex(k), x, 1.805 + h / 2, 0.165)); }
  { const F = new Kit({ line: 0.7 }); F.box(0.04, 0.52, 0.72, '#5e4630', -W / 2 + 0.03, 1.85, 3.3, { solid: false, lit: true }); F.build(root); add(flat(0.62, 0.43, picTex(1), -W / 2 + 0.055, 1.85, 3.3, { ry: Math.PI / 2 })); } // a framed picture on the left wall
  // the rug before the sofa, its border stitched in gold strips
  const RG = new Kit({ line: 0.5, cast: false }); RG.box(3.1, 0.018, 2.0, '#9e4a32', 0.55, 0.012, 2.55, { ry: 0.1, solid: false, sh: '#7c3826' }).box(2.72, 0.008, 1.66, '#b05a3a', 0.55, 0.024, 2.55, { ry: 0.1, solid: false });
  for (const [w, d, dx, dz] of [[2.72, 0.07, 0, -0.8], [2.72, 0.07, 0, 0.8], [0.07, 1.66, -1.33, 0], [0.07, 1.66, 1.33, 0]]) RG.box(w, 0.006, d, GOLD, 0.55 + dx, 0.032, 2.55 + dz, { ry: 0.1, solid: false, line: 0 });
  RG.build(root);
  // television on a low board angled at the right side: screen bands that glow, a dot that travels, a drawer that slides out
  const tvG = group(2.85, 0, 2.85, -0.85); add(tvG); const TB = new Kit({ line: 0.8 });
  TB.box(1.6, 0.07, 0.38, '#4a3626', 0, 0.035, 0).box(1.7, 0.4, 0.44, '#6e4a34', 0, 0.24, 0, { sh: '#543826' }).box(1.78, 0.05, 0.5, '#8a5f42', 0, 0.465, 0).box(0.72, 0.26, 0.02, '#7d5540', 0.44, 0.22, 0.225, { solid: false }).box(0.68, 0.18, 0.02, '#3a2a22', -0.45, 0.3, 0.222, { solid: false, line: 0 });
  TB.box(0.07, 0.07, 0.18, NAVY, -0.45, 0.525, -0.02, { solid: false }).box(0.07, 0.07, 0.18, NAVY, 0.45, 0.525, -0.02, { solid: false }).box(1.3, 0.78, 0.06, NAVY, 0, 0.95, -0.02, { sh: '#141f38' });
  TB.build(tvG);
  const drG = group(-0.45, 0.3, 0.24); tvG.add(drG); const DK = new Kit({ line: 0.8 }); DK.box(0.68, 0.18, 0.045, '#96684a', 0, 0, 0.02).box(0.3, 0.03, 0.03, '#5e4630', 0, 0, 0.055, { solid: false }); DK.build(drG);
  const TG = new Kit({ glow: 1, line: 0, cast: false, nosolid: true });
  TG.box(1.18, 0.3, 0.012, '#8fc0e8', 0, 1.15, 0.018, { solid: false }).box(1.18, 0.22, 0.012, '#5fa873', 0, 0.9, 0.018, { solid: false }).box(1.18, 0.16, 0.012, '#e0aa4e', 0, 0.72, 0.018, { solid: false }).ball(0.07, 0.07, 0.012, '#f4d878', 0.38, 1.18, 0.02, { s: 12, s2: 8, solid: false });
  const tvGlow = TG.build(tvG);
  const tvDot = group(-0.5, 1.15, 0.032); tvG.add(tvDot); const TD = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); TD.ball(0.034, 0.034, 0.01, '#ffffff', 0, 0, 0, { s: 10, s2: 7, solid: false }); TD.build(tvDot);
  const BK = new Kit({ line: 0.6 }); BK.box(0.3, 0.035, 0.22, '#b9543d', -0.68, 0.51, 0.14, { ry: 0.3, solid: false }).box(0.26, 0.03, 0.19, CREAM, -0.68, 0.545, 0.14, { ry: 0.12, solid: false }); BK.cyl(0.035, 0.03, 0.08, CREAM, 0.7, 0.53, 0.12, { s: 10, solid: false }); BK.build(tvG);
  const pl = plant({ h: 1.1, leaf: '#3d7a52', pot: '#8a4a34' }); pl.root.position.set(3.35, 0, 1.55); add(pl.root);
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 1.4, '#7a4a6e', 0, HH + 0.05, D / 2 + 0.5, { solid: false }); Cl.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front is open
  K.spots = { window: { x: -2.15, z: 1.15, yaw: 0, what: 'window' }, sofa_l: { x: 0.12, z: 2.0, yaw: 0.1, what: 'sofa', seat: [0.04, 0.56, 1.26] }, sofa_r: { x: 1.27, z: 1.89, yaw: 0.1, what: 'sofa', seat: [1.2, 0.56, 1.14] },
    door: { x: 2.55, z: 1.15, yaw: 0, what: 'door' }, talk_l: { x: 0.15, z: 3.7, yaw: Math.PI / 2, what: '' }, talk_r: { x: 1.3, z: 3.7, yaw: -Math.PI / 2, what: '' } };
  K.views = { front: { p: [0.35, 1.75, 7.0], look: [0.2, 1.25, 0.4], fov: 52 }, left: { p: [-2.9, 1.7, 6.5], look: [1.8, 1.15, 0.8], fov: 50 }, right: { p: [2.7, 1.65, 6.6], look: [-1.8, 1.2, 1.0], fov: 50 } };
  K.see = () => {};
  let cur = 'day';
  const POOL = n => n === 'day' ? [{ kind: 'shaft', at: [-2.1, 1.7, 0.05], dir: [0.38, -0.55, 0.72], half: [0.85, 0.6], bar: 0.07, col: '#fff0c8', gain: 1.35 }]
    : n === 'evening' ? [{ kind: 'cone', at: [-1.15, 1.5, 0.55], to: [-0.6, 0, 1.7], deg: 44, col: '#ffdca0', gain: 1.5 }, { kind: 'shaft', at: [-2.1, 1.5, 0.05], dir: [0.5, -0.35, 0.79], half: [0.8, 0.45], bar: 0.08, col: '#ffb37a', gain: 1.45 }]
    : [{ kind: 'cone', at: [-1.15, 1.5, 0.55], to: [-0.5, 0, 1.8], deg: 36, col: '#ffdca0', gain: 1.4 }, { kind: 'cone', at: [2.2, 1.0, 2.5], to: [1.2, 1.75, 0], deg: 62, col: '#b4c8ff', gain: 1.6 }];      // at night the television lights the wall behind the talk: dark hair must stand out before it
  const TINT = { day: ['#fffaf2', '#93a4c8'], evening: ['#ffe2c4', '#6f669e'], night: ['#d4daf6', '#5c66a4'] };
  K.light = n => { cur = ['day', 'evening', 'night'].includes(n) ? n : 'day'; st.set(cur); pane.redraw((g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = cur === 'night' ? 'rgba(120,160,200,0.7)' : 'rgba(96,124,176,0.5)'; g.fillRect(0, 0, w, h); }); pools(POOL(cur)); bulb.visible = cur !== 'day';
    const r = lights(cur, { lamp: [-1.15, 1.45, 0.5, 2.2], back: { day: '#b8c4d4', evening: '#57486a', night: '#141a2e' }, key: { day: [-0.35, 0.8, 0.55], evening: [0.7, 0.35, 0.55], night: [-0.2, 0.85, 0.45] } });
    U.uKeyRoom.value.set(TINT[cur][0]); U.uShRoom.value.set(TINT[cur][1]); return r; };
  K.things = { door: { open: k => bd.open(k), at: [2.55 + 0.34, 1.0, 0.06] }, tv_drawer: { open: k => { drG.position.z = 0.24 + 0.3 * k; }, at: [2.3, 0.34, 2.43] } };
  K.put = { board: [2.3, 0.49, 2.43], shelf: [0.6, 1.81, 0.15], sill: [-2.1, 0.79, 0.14] }; K.walls = { wall: { x: 1.75, y: 1.65, z: 0.012, yaw: 0 }, side: { x: -W / 2 + 0.04, y: 1.7, z: 5.0, yaw: Math.PI / 2 } };
  K.reset = () => { bd.open(0); drG.position.z = 0.24; curts.forEach(g => g.rotation.set(0, 0, 0)); tvDot.position.set(-0.5, 1.15, 0.032); };
  K.update = t => { const q = +t || 0; curts.forEach((g, i) => g.rotation.x = 0.03 * Math.sin(q * 0.9 + i * 1.7));
    tvDot.position.x = -0.5 + (((q * 0.32) % 1) + 1) % 1 * 1.0;
    const gv = (cur === 'day' ? 0.7 : cur === 'evening' ? 0.95 : 0.85) + 0.12 * Math.sin(q * 2.1);
    tvGlow.children.forEach(m => { if (m.material?.uniforms) m.material.uniforms.uGlow.value = gv; }); };
  return K;
}
