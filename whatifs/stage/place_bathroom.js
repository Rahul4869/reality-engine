// PLACE bathroom: a small bathroom. A big mirror over a wash basin on the back wall (a calm lighter field with one diagonal streak,
// no real reflection), a shower with a curtain, a bath mat, a shelf with bottles and two toothbrushes in a cup, a small frosted
// window, a towel on a hook, a door. Turquoise tiles with a dark grout line; a warm bulb over the mirror. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { drawTex } from './shapes.js';
import { Kit, group, dark, tiles, floorSheet, flat, lights } from './stock.js'; import { pools } from './law.js';
const TILE = '#278a84', TILE2 = '#2b9891', GROUT = '#25646a';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.55, tint: true, edge: ['#1f6f6a', '#e8ddc2'] }, add = x => { root.add(x); return x; }, W = 5.2, D = 4.6, HH = 2.7;
  add(floorSheet(W + 0.4, D + 0.4, tiles('#2e6468', '#2a5c62', '#122e34', 2), 0, D / 2, [W / 1.0, D / 1.0]));
  const tileTex = drawTex(512, 512, (g, w, h) => { const s = 64; for (let j = 0; j < h / s; j++) for (let i = 0; i < w / s; i++) { g.fillStyle = (i + j) % 2 ? TILE2 : TILE; g.fillRect(i * s, j * s, s, s); }
    g.fillStyle = GROUT; for (let i = 0; i <= w / s; i++) { g.fillRect(i * s - 2, 0, 4, h); g.fillRect(0, i * s - 2, w, 4); } }, { repeat: 1 });
  const tileFlat = (w, h, x, y, z, o) => { const m = flat(w, h, tileTex, x, y, z, o); m.material.uniforms.uTile.value.set(Math.max(1, Math.round(w / 2.6)), Math.max(1, Math.round(h / 2.7))); add(m); return m; };
  const S = new Kit({ line: 0.8 });
  S.box(W, HH, 0.12, TILE, 0, HH / 2, -0.06, { sh: '#1f6f6a' }).box(W, 0.09, 0.03, '#25646a', 0, 0.045, 0.015, { solid: false });
  S.box(0.12, HH, D + 1.4, TILE, W / 2 + 0.06, HH / 2, D / 2 + 0.7, { line: 0, lit: true, sh: '#1f6f6a' });
  S.box(0.12, HH, 2.55, TILE, -W / 2 - 0.06, HH / 2, 1.275, { line: 0, lit: true, sh: '#1f6f6a' }).box(0.12, HH, 2.5, TILE, -W / 2 - 0.06, HH / 2, 4.75, { line: 0, lit: true, sh: '#1f6f6a' }).box(0.12, HH - 2.15, 0.95, TILE, -W / 2 - 0.06, (2.15 + HH) / 2, 3.025, { line: 0, lit: true, sh: '#1f6f6a' });
  S.build(root);
  tileFlat(W, HH, 0, HH / 2, 0.012, {}); tileFlat(D + 1.4, HH, W / 2 - 0.012, HH / 2, D / 2 + 0.7, { ry: -Math.PI / 2 });
  tileFlat(2.55, HH, -W / 2 + 0.012, HH / 2, 1.275, { ry: Math.PI / 2 }); tileFlat(2.5, HH, -W / 2 + 0.012, HH / 2, 4.75, { ry: Math.PI / 2 }); tileFlat(0.95, HH - 2.15, -W / 2 + 0.012, (2.15 + HH) / 2, 3.025, { ry: Math.PI / 2 });
  // ---- the basin on the back wall, its tap, the bath mat before it
  const basinG = group(-0.9, 0, 0.3); add(basinG); const BZ = new Kit({ line: 0.85 });
  BZ.cyl(0.2, 0.23, 0.06, '#dde5de', 0, 0.03, 0.05, { s: 14 }).cyl(0.1, 0.15, 0.6, '#eef2ee', 0, 0.34, 0.05, { s: 14 }).cyl(0.4, 0.22, 0.24, '#f2f4f0', 0, 0.74, 0.05, { s: 18 });
  BZ.add(new THREE.TorusGeometry(0.39, 0.028, 8, 24), '#f7f8f5', 0, 0.86, 0.05, { rx: Math.PI / 2, solid: false });
  BZ.cyl(0.31, 0.31, 0.012, '#a9cfdd', 0, 0.815, 0.05, { s: 18, solid: false, line: 0 }); BZ.build(basinG);
  const tapG = group(0, 0.84, -0.16); basinG.add(tapG); const TP = new Kit({ line: 0.8 });
  TP.cyl(0.035, 0.048, 0.12, '#b9c2c6', 0, 0.06, 0, { s: 10, solid: false }).rod([0, 0.13, 0], [0, 0.17, 0.2], 0.015, '#b9c2c6', { solid: false }).cyl(0.015, 0.017, 0.06, '#b9c2c6', 0, 0.145, 0.2, { s: 8, solid: false }); TP.build(tapG);
  const leverG = group(0.02, 0.13, 0); tapG.add(leverG); const LV = new Kit({ line: 0.7 }); LV.box(0.16, 0.02, 0.03, '#8a9498', 0.08, 0.012, 0, { solid: false }).ball(0.022, 0.022, 0.022, '#c9542e', 0.16, 0.012, 0, { solid: false, s: 8, s2: 6 }); LV.build(leverG);
  const ST = new Kit({ line: 0, cast: false, nosolid: true }); ST.cyl(0.011, 0.014, 0.3, '#a8d4e8', -0.9, 0.82, 0.34); const streamG = ST.build(root); streamG.visible = false;
  const MT = new Kit({ line: 0.7 }); MT.box(1.05, 0.02, 0.68, '#cf6238', -0.85, 0.012, 1.18, { solid: false }).box(1.05, 0.006, 0.09, '#f0e6d2', -0.85, 0.024, 0.92, { solid: false, line: 0 }).box(1.05, 0.006, 0.09, '#f0e6d2', -0.85, 0.024, 1.44, { solid: false, line: 0 }); MT.build(root);
  // ---- the big mirror over the basin: a calm field and one diagonal streak; the warm bulb bar above it
  const mirTex = drawTex(256, 192, (g, w, h) => { const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#6e857d'); q.addColorStop(0.55, '#5a736c'); q.addColorStop(1, '#667f76'); g.fillStyle = q; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(232,242,238,0.32)'; g.beginPath(); g.moveTo(w * 0.24, h); g.lineTo(w * 0.5, 0); g.lineTo(w * 0.6, 0); g.lineTo(w * 0.36, h); g.closePath(); g.fill(); });
  const MF = new Kit({ line: 0.85 });
  MF.box(1.49, 0.07, 0.035, '#6e5546', -0.9, 2.265, 0.03, { solid: false }).box(1.49, 0.07, 0.035, '#6e5546', -0.9, 1.295, 0.03, { solid: false }).box(0.07, 1.04, 0.035, '#6e5546', -1.61, 1.78, 0.03, { solid: false }).box(0.07, 1.04, 0.035, '#6e5546', -0.19, 1.78, 0.03, { solid: false }); MF.build(root);
  add(flat(1.35, 0.9, mirTex, -0.9, 1.78, 0.052)).userData.dive = { kind: 'mirror', w: 1.35, h: 0.9 };
  const BB = new Kit({ line: 0.8 }); BB.box(0.95, 0.06, 0.07, '#3a3f44', -0.9, 2.38, 0.09, { solid: false }); BB.build(root);
  const BG = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (const bx of [-1.2, -0.9, -0.6]) BG.ball(0.037, 0.037, 0.037, '#ffe9ae', bx, 2.38, 0.15, { s: 10, s2: 7 }); const bulbG = BG.build(root);
  // ---- a shelf with bottles and a cup with two toothbrushes, left of the mirror
  const SH = new Kit({ line: 0.8 });
  SH.box(0.95, 0.04, 0.24, '#8a6a52', -2.05, 1.44, 0.14).box(0.04, 0.14, 0.2, '#6e543f', -2.42, 1.35, 0.12, { solid: false }).box(0.04, 0.14, 0.2, '#6e543f', -1.68, 1.35, 0.12, { solid: false });
  SH.cyl(0.035, 0.042, 0.19, '#e8e2d2', -2.4, 1.555, 0.15, { s: 10, solid: false }).cyl(0.02, 0.02, 0.045, '#c9542e', -2.4, 1.675, 0.15, { s: 8, solid: false });
  SH.box(0.07, 0.23, 0.05, '#3d8a9a', -2.24, 1.575, 0.15, { solid: false }).box(0.05, 0.04, 0.05, '#e8e2d2', -2.24, 1.71, 0.15, { solid: false, line: 0 });
  SH.cyl(0.03, 0.036, 0.16, '#cf6238', -2.08, 1.54, 0.16, { s: 10, solid: false }).box(0.065, 0.12, 0.045, '#5b7a4a', -1.94, 1.52, 0.15, { solid: false });
  SH.cyl(0.05, 0.042, 0.12, '#d96a4a', -1.76, 1.52, 0.16, { s: 12, solid: false });
  SH.box(0.018, 0.25, 0.012, '#2f639c', -1.79, 1.67, 0.16, { rz: 0.28, solid: false }).box(0.02, 0.05, 0.014, '#f4ecd8', -1.825, 1.79, 0.16, { rz: 0.28, solid: false, line: 0 });
  SH.box(0.018, 0.25, 0.012, '#c9542e', -1.73, 1.67, 0.16, { rz: -0.22, solid: false }).box(0.02, 0.05, 0.014, '#f4ecd8', -1.702, 1.785, 0.16, { rz: -0.22, solid: false, line: 0 });
  SH.build(root);
  // ---- the small frosted window high on the back wall, right of the mirror
  const frostTex = drawTex(128, 128, (g, w, h) => { const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#cfe0dc'); q.addColorStop(1, '#aec8c6'); g.fillStyle = q; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(255,255,255,0.35)'; for (const [x, y, r] of [[30, 34, 16], [82, 60, 22], [46, 96, 13], [100, 22, 10]]) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); } });
  const WN = new Kit({ line: 0.8 }); WN.box(0.92, 0.72, 0.05, '#e8e2d2', 0.95, 2.1, 0.03, { solid: false }).box(1.02, 0.05, 0.14, '#d8d2c2', 0.95, 1.72, 0.08, { solid: false }); WN.build(root);
  add(flat(0.8, 0.6, frostTex, 0.95, 2.1, 0.06));
  const WB = new Kit({ line: 0.6 }); WB.box(0.04, 0.6, 0.02, '#e8e2d2', 0.95, 2.1, 0.07, { solid: false }).box(0.8, 0.04, 0.02, '#e8e2d2', 0.95, 2.1, 0.07, { solid: false }); WB.build(root);
  // ---- the shower in the back right corner: tray, head, taps, a curtain that draws aside and sways
  const SW = new Kit({ line: 0.85 });
  SW.box(1.3, 0.1, 1.5, '#e6efec', 1.93, 0.05, 0.78).box(1.05, 0.02, 1.25, '#c9dcd6', 1.93, 0.11, 0.78, { solid: false, line: 0.5 }).cyl(0.045, 0.045, 0.015, '#8a9498', 2.3, 0.115, 1.2, { s: 10, solid: false, line: 0 });
  SW.rod([2.35, 0.98, 0.09], [2.35, 2.14, 0.09], 0.016, '#b9c2c6', { solid: false }).rod([2.35, 2.12, 0.09], [2.35, 2.1, 0.42], 0.014, '#b9c2c6', { solid: false }).cyl(0.04, 0.095, 0.09, '#aab4b8', 2.35, 2.06, 0.45, { s: 12, solid: false });
  SW.cyl(0.035, 0.035, 0.05, '#b9c2c6', 2.12, 1.06, 0.07, { rx: Math.PI / 2, s: 10, solid: false }).cyl(0.035, 0.035, 0.05, '#b9c2c6', 2.35, 1.06, 0.07, { rx: Math.PI / 2, s: 10, solid: false });
  SW.rod([1.32, 2.0, 1.48], [2.56, 2.0, 1.48], 0.014, '#7a8488', { solid: false }); SW.build(root);
  const curtainG = group(2.52, 2.0, 1.48); add(curtainG); const CU = new Kit({ line: 0.8 });
  for (let i = 0; i < 5; i++) { const cx = -0.14 - i * 0.24; CU.box(0.23, 1.82, 0.03, '#c85a3c', cx, -0.95, 0, { solid: false }).box(0.23, 0.14, 0.036, '#b04a30', cx, -1.79, 0.002, { solid: false, line: 0 }); }
  CU.build(curtainG);
  // ---- a towel on a hook on the left wall
  const TW = new Kit({ line: 0.8 });
  TW.rod([-2.6, 1.66, 1.9], [-2.44, 1.66, 1.9], 0.012, '#7a8488', { solid: false }).box(0.04, 0.66, 0.46, '#f0e6d2', -2.51, 1.28, 1.9, { solid: false }).box(0.045, 0.09, 0.46, '#d96a4a', -2.51, 1.02, 1.9, { solid: false, line: 0 }).box(0.055, 0.09, 0.46, '#e2d4b8', -2.51, 1.58, 1.9, { solid: false }); TW.build(root);
  // ---- the door in the left wall: a hinged leaf with panels both sides, opening into the room
  const doorG = group(-2.6, 0, 3.5); add(doorG); const DL = new Kit({ line: 0.9 });
  DL.box(0.045, 2.1, 0.9, '#9a6a48', -0.0, 1.06, -0.47);
  for (const s of [-1, 1]) { DL.box(0.012, 0.72, 0.62, '#8a5c3e', s * 0.03, 1.52, -0.47, { solid: false, line: 0.5 }).box(0.012, 0.62, 0.62, '#8a5c3e', s * 0.03, 0.62, -0.47, { solid: false, line: 0.5 }); }
  DL.ball(0.032, 0.032, 0.032, '#c9b07a', 0.07, 1.02, -0.85, { s: 8, s2: 6, solid: false }).box(0.05, 0.12, 0.03, '#8f8470', 0.03, 1.02, -0.85, { solid: false }); DL.build(doorG);
  const DF = new Kit({ line: 0.8 }); DF.box(0.14, 2.15, 0.08, '#e2dacb', -2.6, 1.075, 2.52, { solid: false }).box(0.14, 2.15, 0.08, '#e2dacb', -2.6, 1.075, 3.52, { solid: false }).box(0.14, 0.08, 1.08, '#e2dacb', -2.6, 2.17, 3.02, { solid: false }); DF.build(root);
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 1.6, '#d9e8e0', 0, HH + 0.05, D / 2 + 0.7, { solid: false }); Cl.build(root);
  const CD = new Kit({ line: 0.7 }); CD.cyl(0.16, 0.2, 0.05, '#f4ecd8', 0.4, 2.66, 2.3, { solid: false }); CD.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];
  K.spots = { basin: { x: -0.9, z: 1.08, yaw: Math.PI, what: 'basin' }, away: { x: -0.15, z: 1.05, yaw: 0, what: 'basin' },
    shower: { x: 1.95, z: 2.1, yaw: Math.PI, what: 'shower' }, towel: { x: -1.7, z: 2.2, yaw: -Math.PI / 2, what: 'towel' },
    talk_l: { x: -0.55, z: 2.95, yaw: Math.PI / 2, what: '' }, talk_r: { x: 0.6, z: 2.95, yaw: -Math.PI / 2, what: '' } };
  K.views = { front: { p: [0, 1.6, 4.5], look: [0, 1.2, 0], fov: 56 }, left: { p: [-1.95, 1.65, 4.25], look: [1.3, 1.1, 0.9], fov: 50 }, right: { p: [2.0, 1.65, 4.25], look: [-1.3, 1.1, 0.9], fov: 50 } };
  K.see = () => {};
  K.light = n => { bulbG.children.forEach(m => { if (m.material.uniforms?.uGlow) m.material.uniforms.uGlow.value = n === 'day' ? 0.35 : 1; });
    pools(n === 'day' ? [{ kind: 'shaft', at: [0.95, 2.1, 0.08], dir: [-0.25, -0.5, 1], half: [0.34, 0.36], col: '#eef6ff', gain: 1.15 }]
      : [{ kind: 'cone', at: [-0.9, 2.36, 0.24], to: [-0.9, 0.82, 0.42], deg: 26, col: '#ffd9a0', gain: n === 'night' ? 1.45 : 1.25 }]);
    return lights(n, { lamp: [-0.9, 2.3, 0.4, 2.0], back: { day: '#a9c6bb', evening: '#504a66', night: '#131a2e' }, key: { day: [-0.3, 0.8, 0.5], evening: [0.55, 0.5, 0.55], night: [0.1, 0.85, 0.45] } }); };
  K.things = { door: { open: k => { doorG.rotation.y = -1.35 * k; }, at: [-2.5, 1.02, 2.65] },
    tap: { open: k => { leverG.rotation.z = -0.7 * k; streamG.visible = k > 0.03; }, at: [-0.7, 0.97, 0.14] },
    shower: { open: k => { curtainG.scale.x = 1 - 0.55 * k; }, at: [1.42, 1.85, 1.5] } };
  K.put = { basin: [-0.9, 0.89, 0.7], shelf: [-2.05, 1.48, 0.16] };
  K.walls = { wall: { x: 0.9, y: 1.0, z: 0.012, yaw: 0 }, side: { x: -2.56, y: 1.85, z: 1.1, yaw: Math.PI / 2 }, shower: { x: 2.56, y: 1.6, z: 1.9, yaw: -Math.PI / 2 } };
  K.reset = () => { K.things.door.open(0); K.things.tap.open(0); K.things.shower.open(0); };
  K.update = t => { curtainG.rotation.x = 0.035 * Math.sin((+t || 0) * 0.9); };
  return K;
}
