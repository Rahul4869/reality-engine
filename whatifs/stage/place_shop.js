// PLACE shop: a small supermarket at its till. A till with a short belt and a glowing red reader in the middle right, two tall shelves
// with rows of coloured boxes and cans (no words), a fridge wall with glass doors and cold light at the back, a stand with baskets,
// a glass door to the street. Strong amber-yellow above deep blue walls; the contract is place_kitchen.js's head.
import * as THREE from 'three'; import { drawTex } from './shapes.js';
import { Kit, group, dark, tiles, floorSheet, flat, lights, clock, lamp, viewTex } from './stock.js'; import { pools } from './law.js';
const YEL = '#9d6f0c', BLUE = '#a26a80', FRAME = '#74465e', NAVY = '#4e2c48', CORAL = '#c9542e', CREAM = '#f0e2c0';
const PAL = ['#c43d2e', '#3d8a4a', '#b8641e', '#5f7d94', '#2f639c'];
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.65, tint: true, edge: [FRAME, '#c9a45c'] }, add = x => { root.add(x); return x; }, W = 8.8, D = 6.4, HH = 3.1;
  add(floorSheet(W + 0.4, D + 0.4, tiles('#2f5c8c', '#2a547f', '#101f33', 2), 0, D / 2, [W / 1.2, D / 1.2]));
  const S = new Kit({ line: 0.8 }), dx0 = 3.3, dx1 = 4.25;   // the glass door's opening in the back wall
  S.box(dx0 + W / 2, 1.95, 0.12, BLUE, (dx0 - W / 2) / 2, 0.975, -0.06).box(dx0 + W / 2, HH - 1.95, 0.12, YEL, (dx0 - W / 2) / 2, (1.95 + HH) / 2, -0.06);
  S.box(W / 2 - dx1, 1.95, 0.12, BLUE, (dx1 + W / 2) / 2, 0.975, -0.06).box(W / 2 - dx1, HH - 1.95, 0.12, YEL, (dx1 + W / 2) / 2, (1.95 + HH) / 2, -0.06);
  S.box(dx1 - dx0, HH - 2.3, 0.12, YEL, (dx0 + dx1) / 2, (2.3 + HH) / 2, -0.06);
  S.box(dx0 + W / 2, 0.07, 0.03, NAVY, (dx0 - W / 2) / 2, 1.95, 0.015, { solid: false }).box(dx0 + W / 2, 0.09, 0.03, NAVY, (dx0 - W / 2) / 2, 0.045, 0.015, { solid: false });
  for (const s of [-1, 1]) { S.box(0.12, 1.95, D + 1.4, BLUE, s * (W / 2 + 0.06), 0.975, D / 2 + 0.7, { line: 0, lit: true }).box(0.12, HH - 1.95, D + 1.4, YEL, s * (W / 2 + 0.06), (1.95 + HH) / 2, D / 2 + 0.7, { line: 0, lit: true }); }
  S.box(0.08, 2.3, 0.16, NAVY, dx0 + 0.02, 1.15, -0.02, { solid: false }).box(0.08, 2.3, 0.16, NAVY, dx1 - 0.02, 1.15, -0.02, { solid: false }).box(dx1 - dx0, 0.09, 0.16, NAVY, (dx0 + dx1) / 2, 2.32, -0.02, { solid: false });
  const glassTex = drawTex(128, 128, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(190,220,232,0.10)'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,0.18)'; g.beginPath(); g.moveTo(0, h * 0.85); g.lineTo(w * 0.45, 0); g.lineTo(w * 0.62, 0); g.lineTo(w * 0.17, h * 0.85); g.closePath(); g.fill(); });
  // the street behind the glass door
  const street = viewTex('street', 1024, 512); add(flat(8, 3.6, street, 3.8, 1.6, -1.4)); K.street = street; const streetView = root.children[root.children.length - 1];
  // a poster of plain shapes on the yellow wall: a ball, a triangle, two bars; no words anywhere
  const poster = drawTex(256, 128, (g, w, h) => { g.fillStyle = '#7d6c4e'; g.fillRect(0, 0, w, h); g.fillStyle = '#c9542e'; g.beginPath(); g.arc(56, 58, 32, 0, 7); g.fill(); g.fillStyle = '#3d8a4a'; g.beginPath(); g.moveTo(150, 26); g.lineTo(192, 94); g.lineTo(108, 94); g.closePath(); g.fill(); g.fillStyle = '#33679f'; g.fillRect(206, 38, 12, 52); g.fillRect(226, 38, 12, 52); g.fillStyle = '#18374d'; g.fillRect(0, h - 12, w, 12); });
  add(flat(1.5, 0.75, poster, -0.55, 2.52, 0.015));
  // ---- the fridge wall at the back: a cold interior, shelves of cans, three glass doors; the middle one opens
  const fx0 = -4.35, fx1 = -1.15, fcx = (fx0 + fx1) / 2, fw = fx1 - fx0;
  S.box(fw, 0.16, 0.62, '#b07088', fcx, 0.08, 0.33).box(fw, 0.12, 0.62, '#b07088', fcx, 2.56, 0.33).box(0.1, 2.62, 0.62, '#b07088', fx0 + 0.05, 1.31, 0.33).box(0.1, 2.62, 0.62, '#b07088', fx1 - 0.05, 1.31, 0.33);
  S.box(fw - 0.1, 2.38, 0.04, '#4a687c', fcx, 1.35, 0.1, { solid: false, line: 0.4 });
  for (const y of [0.62, 1.12]) S.box(fw - 0.16, 0.03, 0.34, '#64808f', fcx, y, 0.36, { solid: false, line: 0.5 });
  const FI = new Kit({ line: 0.6 });
  for (const y0 of [0.64, 1.14]) for (let i = 0; i < 9; i++) { const x = fx0 + 0.28 + i * 0.34, p = (i * 2 + (y0 > 1 ? 1 : 0)) % 4, cc = ['#5f7d94', '#b04a3c', '#4a7a56', '#b8641e'][p];
    if (i % 3 === 2) FI.cyl(0.045, 0.045, 0.24, cc, x, y0 + 0.12, 0.4, { s: 9, solid: false }); else FI.box(0.2, 0.3, 0.18, cc, x, y0 + 0.15, 0.4, { solid: false }); }
  for (const mx of [-3.25, -2.22]) S.box(0.06, 2.38, 0.05, '#b07088', mx, 1.35, 0.58, { solid: false });
  const doorG = (hx, opens) => { const g = group(hx, 0, 0.63); const dk = new Kit({ line: 0.8 });
    dk.box(1.0, 0.08, 0.045, '#b07088', 0.5, 2.46, 0, { solid: false }).box(1.0, 0.14, 0.045, '#b07088', 0.5, 0.16, 0, { solid: false }).box(0.07, 2.5, 0.045, '#b07088', 0.035, 1.32, 0, { solid: false }).box(0.07, 2.5, 0.045, '#b07088', 0.965, 1.32, 0, { solid: false });
    dk.cyl(0.016, 0.016, 0.34, '#c9a45c', 0.88, 1.15, 0.05, { s: 8, solid: false }); dk.build(g);
    g.add(flat(0.86, 2.22, glassTex, 0.5, 1.32, 0.008, { transparent: true, order: 3 })); add(g); return g; };
  doorG(fx0 + 0.08, false); const fridgeDoor = doorG(-3.24, true); doorG(-2.21, false);
  const FS = new Kit({ glow: 1, line: 0, cast: false, nosolid: true });
  FS.box(fw - 0.3, 0.05, 0.05, '#d8f2ff', fcx, 2.38, 0.52); FS.build(root);
  // ---- two tall shelves: gondolas along z, coloured boxes and cans on both sides
  const shelfG = cx => { const g = group(cx, 0, 2.3); add(g); const F = new Kit({ line: 0.8 });
    for (const px of [-0.26, 0.26]) for (const pz of [-0.94, 0.94]) F.box(0.07, 1.72, 0.07, FRAME, px, 0.86, pz);
    F.box(0.58, 1.68, 0.05, CORAL, 0, 0.9, 0.96).box(0.58, 1.68, 0.05, CORAL, 0, 0.9, -0.96).box(0.6, 0.06, 2.04, CORAL, 0, 1.74, 0);
    F.box(0.05, 1.64, 1.92, '#1d4262', 0, 0.92, 0, { solid: false });
    for (const y of [0.22, 0.6, 0.98, 1.36]) F.box(0.56, 0.04, 2.0, FRAME, 0, y, 0);
    F.box(0.46, 0.2, 0.02, CREAM, 0, 1.44, 0.995, { solid: false }); F.ball(0.11, 0.11, 0.015, CREAM, 0, 1.06, 0.995, { solid: false, s: 12, s2: 8 });
    F.build(g);
    const M = new Kit({ line: 0.7 });
    for (const lv of [0, 1, 2, 3]) { const yb = [0.24, 0.62, 1.0, 1.38][lv]; for (const side of [-1, 1]) for (let i = 0; i < 7; i++) { const z = -0.9 + i * 0.3, p = (i * 2 + lv * 3 + (side > 0 ? 1 : 0)) % 5;
      if (p < 3) M.box(0.18, 0.28, 0.24, PAL[p], side * 0.185, yb + 0.14, z, { solid: false }); else M.cyl(0.05, 0.05, 0.24, PAL[p], side * 0.19, yb + 0.12, z, { s: 9, solid: false }); } }
    M.build(g); return g; };
  shelfG(-2.7); shelfG(-0.85);
  // ---- the till in the middle right: counter, short belt, glowing red reader, screen, a drawer that slides out
  const tillG = group(2.6, 0, 2.45); add(tillG); const T = new Kit({ line: 0.8 });
  T.box(1.85, 0.9, 0.8, FRAME, 0, 0.47, 0).box(1.98, 0.05, 0.92, CREAM, 0, 0.945, 0).box(1.7, 0.16, 0.03, CORAL, 0, 0.62, 0.415, { solid: false });
  T.box(1.05, 0.025, 0.52, '#23272c', -0.38, 0.985, 0.02, { solid: false });
  for (let i = 0; i < 5; i++) T.box(0.035, 0.008, 0.52, '#454c54', -0.82 + i * 0.22, 1.0, 0.02, { solid: false, line: 0.4 });
  T.box(0.22, 0.16, 0.18, PAL[0], -0.62, 1.08, 0.05, { ry: 0.2, solid: false }).cyl(0.05, 0.05, 0.2, PAL[1], -0.3, 1.1, -0.05, { s: 9, solid: false }).box(0.2, 0.14, 0.16, PAL[3], -0.05, 1.07, 0.12, { ry: -0.15, solid: false });
  T.box(0.06, 0.24, 0.06, '#23272c', 0.78, 1.09, -0.18, { solid: false }).box(0.32, 0.22, 0.1, '#2c3138', 0.78, 1.28, -0.18, { rx: -0.35, solid: false });
  T.box(0.05, 0.2, 0.05, '#23272c', 0.55, 1.07, -0.32, { solid: false }).box(0.44, 0.32, 0.03, '#22262c', 0.55, 1.32, -0.32, { rx: 0.18, solid: false }).box(0.36, 0.025, 0.16, '#3a4046', 0.5, 0.985, -0.08, { ry: -0.15, solid: false });
  T.build(tillG);
  const RD = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); RD.box(0.24, 0.15, 0.02, '#ff3524', 0.78, 1.3, -0.12, { rx: -0.35 }); const readerG = RD.build(tillG);
  const SC = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); SC.box(0.37, 0.25, 0.006, '#a8d8c8', 0.55, 1.325, -0.34, { rx: 0.18 }); SC.build(tillG);
  const readerMesh = readerG.children.find(o => o.isMesh && o.material.uniforms?.uGlow);
  const drawerG = group(0.45, 0.55, -0.18); tillG.add(drawerG); const DW = new Kit({ line: 0.8 });
  DW.box(0.72, 0.03, 0.5, '#5a646e', 0, -0.08, 0.02, { solid: false }).box(0.03, 0.14, 0.5, '#5a646e', -0.35, -0.02, 0.02, { solid: false }).box(0.03, 0.14, 0.5, '#5a646e', 0.35, -0.02, 0.02, { solid: false }).box(0.75, 0.27, 0.03, NAVY, 0, 0, -0.24, { solid: false }).box(0.3, 0.045, 0.03, '#c9a45c', 0, 0.03, -0.27, { solid: false }); DW.build(drawerG);
  // ---- a stand with stacked baskets by the door; cardboard boxes by the fridge
  const standG = group(3.6, 0, 3.6); add(standG); const BS = new Kit({ line: 0.8 });
  for (const px of [-0.28, 0.28]) for (const pz of [-0.3, 0.3]) BS.box(0.05, 0.95, 0.05, FRAME, px, 0.48, pz);
  for (const by of [0.14, 0.45, 0.76]) BS.box(0.6, 0.03, 0.64, FRAME, 0, by, 0, { solid: false });
  BS.build(standG); const BK = new Kit({ line: 0.7 });
  for (let lvl = 0; lvl < 3; lvl++) { const by = 0.17 + lvl * 0.31, xo = lvl % 2 ? 0.03 : -0.03;
    BK.box(0.5, 0.03, 0.56, CORAL, xo, by, 0, { solid: false });
    BK.box(0.5, 0.22, 0.025, '#cf5f36', xo, by + 0.11, 0.29, { rx: 0.16, solid: false }).box(0.5, 0.22, 0.025, '#cf5f36', xo, by + 0.11, -0.29, { rx: -0.16, solid: false });
    BK.box(0.025, 0.22, 0.56, '#cf5f36', xo - 0.26, by + 0.11, 0, { rz: 0.16, solid: false }).box(0.025, 0.22, 0.56, '#cf5f36', xo + 0.26, by + 0.11, 0, { rz: -0.16, solid: false });
    BK.box(0.58, 0.035, 0.64, '#a83e22', xo, by + 0.23, 0, { solid: false }).box(0.48, 0.015, 0.54, '#6e2812', xo, by + 0.245, 0, { solid: false, line: 0 }); }
  BK.build(standG);
  S.box(0.55, 0.45, 0.5, '#c9914e', -3.95, 0.24, 0.95).box(0.45, 0.38, 0.42, '#bd8746', -3.9, 0.66, 0.98, { ry: 0.15 }).box(0.56, 0.05, 0.51, '#e8cf9e', -3.95, 0.47, 0.95, { solid: false, line: 0.4 });
  // ---- the glass door to the street: hinged leaf with two panes and a bar handle
  const leafG = group(dx0 + 0.08, 0, 0.02); add(leafG); const LF = new Kit({ line: 0.85 });
  LF.box(0.06, 2.26, 0.045, FRAME, 0.03, 1.13, 0, { solid: false }).box(0.06, 2.26, 0.045, FRAME, 0.87, 1.13, 0, { solid: false }).box(0.9, 0.09, 0.045, FRAME, 0.45, 2.22, 0, { solid: false }).box(0.9, 0.2, 0.045, FRAME, 0.45, 0.1, 0, { solid: false }).box(0.9, 0.07, 0.045, FRAME, 0.45, 1.12, 0, { solid: false });
  LF.cyl(0.016, 0.016, 0.32, '#c9a45c', 0.79, 1.02, 0.06, { s: 8, solid: false }); LF.build(leafG);
  leafG.add(flat(0.78, 0.98, glassTex, 0.45, 1.68, 0.01, { transparent: true, order: 3 })); leafG.add(flat(0.78, 0.88, glassTex, 0.45, 0.63, 0.01, { transparent: true, order: 3 }));
  FI.build(root);
  const ck = clock({ r: 0.22, second: true, rim: NAVY, face: CREAM }); ck.root.position.set(1.9, 2.62, 0.05); add(ck.root);
  const lm = lamp({ kind: 'hang', shade: CORAL, len: 0.75 }); lm.root.position.set(2.6, HH, 2.45); add(lm.root);
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 1.6, '#e8d9b0', 0, HH + 0.05, D / 2 + 0.7, { solid: false }); Cl.build(root);
  const PN = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (const [px, pz] of [[-2.6, 2.0], [0.6, 2.0], [2.4, 2.0], [0.2, 4.9]]) PN.box(1.6, 0.03, 0.35, '#fff4d6', px, HH - 0.02, pz); const panelsG = PN.build(root);
  S.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];
  K.spots = { shelf: { x: -1.78, z: 1.25, yaw: Math.PI, what: 'shelf' }, side: { x: -3.69, z: 3.0, yaw: Math.PI / 2, what: 'shelf' },
    till: { x: 0.95, z: 3.3, yaw: Math.PI, what: 'till' }, cashier: { x: 2.05, z: 1.45, yaw: 0, what: 'till' },
    talk_l: { x: 0.15, z: 4.55, yaw: Math.PI / 2, what: '' }, talk_r: { x: 1.3, z: 4.55, yaw: -Math.PI / 2, what: '' } };
  K.views = { front: { p: [0.2, 1.75, 7.35], look: [0.2, 1.2, 0], fov: 56 }, left: { p: [-3.7, 1.7, 6.9], look: [1.8, 1.15, 1.0], fov: 50 }, right: { p: [3.8, 1.7, 6.9], look: [-1.8, 1.1, 1.2], fov: 50 } };
  K.see = () => {};
  K.light = n => { street.set(n, false); streetView.material.uniforms.uColor.value.set({ day: '#93a9bf', evening: '#b08a7a', night: '#8fa4d8' }[n] || '#93a9bf');
    const pg = n === 'day' ? 0.5 : n === 'evening' ? 0.95 : 0.45; panelsG.children.forEach(m => { if (m.material.uniforms?.uGlow) m.material.uniforms.uGlow.value = pg; });
    pools(n === 'day' ? [{ kind: 'shaft', at: [3.78, 2.1, 0.06], dir: [-0.3, -0.5, 1], half: [0.48, 1.05], bar: 0.07, col: '#fff3cf', gain: 1.25 }]
      : n === 'evening' ? [{ kind: 'cone', at: [2.6, 2.2, 2.45], to: [2.6, 0.95, 2.45], deg: 34, col: '#ffd9a0', gain: 1.35 }, { kind: 'cone', at: [-1.9, HH - 0.05, 2.5], to: [-1.9, 0.2, 2.5], deg: 30, col: '#ffe9bf', gain: 1.15 }]
      : [{ kind: 'cone', at: [2.6, 2.2, 2.45], to: [2.6, 0.95, 2.45], deg: 30, col: '#ffd9a0', gain: 1.5 }]);
    return lights(n, { lamp: [2.6, 2.25, 2.45, 2.1], back: { day: '#b9c9cf', evening: '#4c4a68', night: '#131a30' }, key: { day: [-0.35, 0.8, 0.55], evening: [0.6, 0.45, 0.55], night: [0.15, 0.85, 0.45] } }); };
  K.things = { till: { open: k => { drawerG.position.z = -0.18 - 0.34 * k; }, at: [3.05, 0.72, 2.04] },
    fridge: { open: k => { fridgeDoor.rotation.y = -1.25 * k; }, at: [-2.37, 1.1, 0.7] },
    door: { open: k => { leafG.rotation.y = -1.25 * k; }, at: [4.12, 1.05, 0.12] } };
  K.put = { till: [2.6, 0.99, 2.45], shelf: [-2.7, 1.78, 2.3] };
  K.walls = { wall: { x: 0.9, y: 2.45, z: 0.012, yaw: 0 }, side: { x: -4.36, y: 1.75, z: 5.0, yaw: Math.PI / 2 }, door: { x: 3.78, y: 2.55, z: 0.012, yaw: 0 } };
  K.reset = () => { K.things.till.open(0); K.things.fridge.open(0); K.things.door.open(0); if (readerMesh) readerMesh.material.uniforms.uGlow.value = 0.85; };
  K.update = t => { if (readerMesh) readerMesh.material.uniforms.uGlow.value = 0.72 + 0.28 * Math.sin(t * 4.4); const s = 18 + (+t || 0); ck.set(9, 41 + Math.floor(s / 60), Math.floor(s) % 60); };
  return K;
}
