// PLACE airport: one bright hall. A queue of belt barriers (open(k) folds the belts back into their posts), a glass wall at its right
// side with a glass door, a small sign beside it with one person and one plane drawn by code; desks at the back, seats on the left.
// One teal wall behind every face, frosted panels on the glass as high as a head, a photo booth in the far left; the light falls in pools.
// The right half has a second counter with a wide mirror above it (a Reflector: whoever stands before it is truly mirrored, the same
// at every run), a clock K.clock(h, m) sets, a ticket window whose shutter falls (open(k), 1 = fallen shut), and in the right wall a
// wide open door with runway lamps outside; on the floor from the queue to that door a painted white boat and arrow. New views:
// counter (from behind the second counter, over it at two people), mirror (their faces in the mirror), over (from above).
// The contract is place_kitchen.js's head. No written word: the board shows blank rows.
import * as THREE from 'three'; import { U, mat } from './ink.js'; import { drawTex } from './shapes.js'; import { Reflector } from 'three/addons/objects/Reflector.js';
import { Kit, group, dark, tiles, floorSheet, flat, stain, cable, lights, plant, bin, clock } from './stock.js'; import { pools, near } from './law.js';
const WALL = '#ecd6ac', DESK = '#a84f42', FLOOR = '#c0aacc', NAVY = '#1c2c4a', AMBER = '#d99a38', CREAM = '#f4ecd8';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.5, edge: [DESK, AMBER] }, add = x => { root.add(x); return x; }, W = 12, D = 9.5, HH = 4.6;
  const fl = add(floorSheet(W + 1, D + 1, tiles(FLOOR, '#b49dc2', '#00000018', 2), 0, D / 2, [W / 1.5, D / 1.5])); fl.userData.mirror = 0.32;
  const S = new Kit({ line: 0.8 }); S.box(W, HH, 0.12, WALL, 0, HH / 2, -0.06); S.box(0.12, HH, D, WALL, -W / 2 - 0.06, HH / 2, D / 2, { lit: true }); S.box(W, 0.9, 0.04, DESK, 0, 0.45, 0.02, { solid: false }); S.box(0.04, 0.9, D, DESK, -W / 2 + 0.02, 0.45, D / 2, { solid: false, lit: true });
  for (const x of [-5.6, 5.6]) S.box(0.5, HH, 0.25, DESK, x, HH / 2, 0.1); // a pillar at each end of the back wall, none behind a face
  S.box(W, 0.12, 0.04, NAVY, 0, 0.06, 0.02, { solid: false }); S.box(0.04, 0.12, D, NAVY, -W / 2 + 0.02, 0.06, D / 2, { solid: false });
  // desks at the back with a belt for bags, a screen each
  for (let i = 0; i < 3; i++) { const x = -3.2 + i * 2.6; S.box(1.8, 1.0, 0.7, DESK, x, 0.5, 0.95).box(1.85, 0.05, 0.75, CREAM, x, 1.02, 0.95).box(0.6, 0.06, 0.6, NAVY, x + 1.25, 0.33, 1.05).box(0.36, 0.22, 0.04, NAVY, x + 0.55, 1.18, 0.8, { ry: 0.25 }); }
  // the board high on the back wall: blank rows, no words
  S.box(4.4, 1.3, 0.1, NAVY, 0, 3.35, 0.12, { solid: false }); const brd = drawTex(512, 160, (g, w, h) => { g.fillStyle = '#1c2028'; g.fillRect(0, 0, w, h); for (let r = 0; r < 5; r++) { const y = 14 + r * 29; g.fillStyle = '#f0b848'; for (let c = 0; c < 4; c++) g.fillRect(18 + c * 17 + (c > 1 ? 7 : 0), y, 12, 17); g.fillStyle = '#f4ecd8'; let x = 112; for (let c = 0; c < 3; c++) { const l = 34 + (r * 47 + c * 31) % 70; g.fillRect(x, y + 2, l, 13); x += l + 10; } g.fillStyle = '#f4ecd8'; g.fillRect(398, y + 2, 34, 13); g.fillStyle = (r * 3) % 5 < 3 ? '#5cc07a' : '#e0624a'; g.fillRect(452, y, 40, 17); } });
  add(flat(4.2, 1.15, brd, 0, 3.35, 0.18, {}));
  // seats on the left: a row joined on one beam; a cup someone left; a plant; a bin; a cable taped across the floor
  for (let i = 0; i < 5; i++) { const z = 2.8 + i * 0.62; S.box(0.5, 0.06, 0.5, AMBER, -5.25, 0.46, z).box(0.08, 0.5, 0.5, AMBER, -5.52, 0.72, z, { rz: 0.12 }); } S.box(0.1, 0.06, 3.1, NAVY, -5.25, 0.4, 4.04).box(0.08, 0.4, 0.08, NAVY, -5.25, 0.2, 3.0).box(0.08, 0.4, 0.08, NAVY, -5.25, 0.2, 5.1);
  S.cyl(0.04, 0.035, 0.1, '#e6e0d4', -5.2, 0.54, 4.06, { s: 8, solid: false }); cable(S, [-4.4, 0.01, 0.2], [-4.4, 0.01, 2.0], 0.0, '#3a3a40'); S.box(0.12, 0.003, 1.8, AMBER, -4.4, 0.004, 1.1, { line: 0, solid: false });
  S.box(0.08, 1.5, 2.6, NAVY, -W / 2 + 0.05, 2.4, 6.2, { solid: false }); const pst = drawTex(256, 160, (g, w, h) => { const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#e2b98a'); q.addColorStop(1, '#9ab8c0'); g.fillStyle = q; g.fillRect(0, 0, w, h); g.fillStyle = '#5c7a86'; g.beginPath(); g.moveTo(0, h); g.lineTo(70, 70); g.lineTo(120, 110); g.lineTo(175, 50); g.lineTo(w, h); g.fill(); g.fillStyle = '#f2e2c0'; g.beginPath(); g.arc(190, 40, 16, 0, 7); g.fill(); g.fillStyle = '#3e5a64'; g.fillRect(0, h * 0.86, w, h); });
  add(flat(2.4, 1.35, pst, -W / 2 + 0.1, 2.4, 6.2, { ry: Math.PI / 2 })); // a light box with a picture of hills, no words
  const Cl = new Kit({ line: 0.8, cast: false }); Cl.box(W + 0.4, 0.1, D + 0.4, CREAM, 0, HH + 0.05, D / 2, { solid: false }); Cl.build(root); const Lt = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) Lt.box(1.6, 0.03, 0.3, '#f6f0e0', -4.5 + i * 3, HH - 0.02, 1.8 + j * 2.8); Lt.build(root);
  S.build(root); const p = plant({ h: 1.2 }); p.root.position.set(-5.4, 0, 7.6); add(p.root); const b = bin({ col: NAVY }); b.root.position.set(-1.4, 0, 1.6); add(b.root);
  // ---- the right half, added: a south wall behind the cameras (it is what the mirror shows behind a face), the second counter,
  // its mirror and clock, the ticket window, the solid right wall with its wide open door, lamps outside it, the floor sign
  let manualClock = null;
  const C2 = new Kit({ line: 0.8 });
  C2.box(W, HH, 0.12, WALL, 0, HH / 2, D + 0.14, { lit: true }).box(W, 0.12, 0.04, NAVY, 0, 0.06, D + 0.06, { solid: false, lit: true }); // the south wall
  C2.build(root);
  const counter2G = group(4.05, 0, 0.95); root.add(counter2G); const C3 = new Kit({ line: 0.8 });
  C3.box(1.9, 1.0, 0.7, DESK, 0, 0.5, 0).box(1.97, 0.05, 0.78, CREAM, 0, 1.025, 0).box(0.36, 0.22, 0.04, NAVY, 0.5, 1.18, -0.13, { ry: 0.25 }).box(0.42, 0.03, 0.3, CREAM, -0.45, 1.07, 0.17, { ry: 0.2, solid: false });
  C3.build(counter2G);
  const MF = new Kit({ line: 0.8 }); MF.box(2.16, 1.46, 0.08, NAVY, 0, 0, -0.03, { solid: false }).box(2.16, 0.07, 0.05, AMBER, 0, 0.72, 0.01, { solid: false }).box(2.16, 0.07, 0.05, AMBER, 0, -0.72, 0.01, { solid: false }); const mfG = group(0, 1.78, -0.83); counter2G.add(mfG); MF.build(mfG);
  const mirrorG = group(0, 1.78, -0.78); counter2G.add(mirrorG);
  const mirrorShader = { name: 'AirportMirror', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null } }, vertexShader: Reflector.ReflectorShader.vertexShader,
    fragmentShader: `uniform sampler2D tDiffuse; varying vec4 vUv; void main(){ vec4 b = texture2DProj(tDiffuse, vUv); gl_FragColor = vec4(b.rgb * vec3(0.92, 0.96, 1.0), 1.0);
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` };
  const mirror = new Reflector(new THREE.PlaneGeometry(1.95, 1.25), { clipBias: 0.003, textureWidth: 2048, textureHeight: 1312, color: 0x808080, multisample: 4, shader: mirrorShader });
  mirror.userData.nosolid = true; mirror.castShadow = false; mirrorG.add(mirror);
  // while the glass is drawn the room gives way to one wide calm wall, a shade lighter because glass takes light away: chairs, belts and windows behind a face would make it restless; the people are not the room's and stay
  const calmG = group(0, 0, 0); calmG.visible = false; root.add(calmG); const CW = new Kit({ line: 0, cast: false, nosolid: true }); CW.box(60, 24, 0.12, '#f2dfba', 0, 4, D + 0.14, { lit: true, solid: false }); CW.build(calmG);
  // a note or a clock face marked userData.readable is turned for the glass only: a stranger took the mirrored note for a mistake (27 Dec 2026)
  const glass = mirror.onBeforeRender; mirror.onBeforeRender = (...a) => { const turn = []; a[1].traverseVisible(o => { if (o.userData.readable) turn.push(o); }); const swap = () => turn.forEach(o => { o.scale.x *= -1; o.updateMatrixWorld(true); }); const off = root.children.filter(o => o.visible && o !== counter2G); off.forEach(o => { o.visible = false; }); calmG.visible = true; swap(); try { glass.apply(mirror, a); } finally { swap(); calmG.visible = false; off.forEach(o => { o.visible = true; }); } };
  const ST = new Kit({ line: 0, flat: 1, cast: false, nosolid: true }); ST.box(1.4, 0.028, 0.006, '#eaf6ff', -0.2, 0.08, 0.012, { rz: -0.16, solid: false }); ST.build(mirrorG); // one thin bright streak: the only sign it is a mirror
  const ck2 = clock({ r: 0.38, second: true, rim: NAVY, face: CREAM }); ck2.root.position.set(4.05, 3.4, 0.14); add(ck2.root);
  const TX = 5.42, tk = drawTex(256, 128, (g, w, h) => { g.fillStyle = '#d99a38'; g.fillRect(0, 0, w, h); g.fillStyle = '#1c2c4a'; g.beginPath(); g.moveTo(w * 0.5, h * 0.18); g.lineTo(w * 0.62, h * 0.55); g.lineTo(w * 0.95, h * 0.62); g.lineTo(w * 0.62, h * 0.68); g.lineTo(w * 0.58, h * 0.85); g.lineTo(w * 0.47, h * 0.85); g.lineTo(w * 0.44, h * 0.68); g.lineTo(w * 0.08, h * 0.62); g.lineTo(w * 0.42, h * 0.55); g.closePath(); g.fill(); });
  const T2 = new Kit({ line: 0.8 });
  T2.box(1.04, 1.42, 0.09, CREAM, TX, 1.67, 0.1).box(0.86, 1.14, 0.03, '#20344e', TX, 1.63, 0.15, { solid: false, line: 0.4 }).box(1.12, 0.06, 0.24, CREAM, TX, 0.98, 0.18);
  T2.box(1.04, 1.3, 0.2, NAVY, TX, 2.95, 0.14); T2.build(root); add(flat(0.82, 0.42, tk, TX, 3.18, 0.25));
  const shutterG = group(TX, 3.54, 0.2); root.add(shutterG); const Sh = new Kit({ line: 0.7 });
  for (let i = 0; i < 7; i++) Sh.box(0.86, 0.16, 0.025, i % 2 ? '#33506e' : NAVY, 0, -0.1 - i * 0.17, 0, { solid: false });
  Sh.box(0.9, 0.09, 0.04, AMBER, 0, -1.26, 0.01, { solid: false }).box(0.3, 0.04, 0.03, AMBER, 0, -1.38, 0.04, { solid: false }); Sh.build(shutterG);
  const fallShutter = k => { shutterG.position.y = 2.3 + 1.24 * (1 - Math.min(Math.max(+k || 0, 0), 1)); };
  const RW = new Kit({ line: 0.8 });
  RW.box(0.12, HH, 1.3, WALL, W / 2 + 0.06, HH / 2, 5.85, { lit: true }).box(0.12, HH, 1.4, WALL, W / 2 + 0.06, HH / 2, 8.8, { lit: true }).box(0.12, HH - 2.7, 1.6, WALL, W / 2 + 0.06, 2.7 + (HH - 2.7) / 2, 7.3, { lit: true });
  RW.box(0.06, 2.7, 0.1, AMBER, W / 2 - 0.03, 1.35, 6.5, { solid: false }).box(0.06, 2.7, 0.1, AMBER, W / 2 - 0.03, 1.35, 8.1, { solid: false }).box(0.06, 0.1, 1.7, AMBER, W / 2 - 0.03, 2.72, 7.3, { solid: false }).box(0.34, 0.03, 1.6, CREAM, W / 2, 0.015, 7.3, { solid: false });
  RW.build(root);
  const leafG = group(W / 2 - 0.06, 0, 8.08); leafG.rotation.y = Math.PI - 0.12; root.add(leafG); const DL = new Kit({ line: 0.9 });
  DL.box(0.05, 2.55, 1.56, NAVY, 0, 1.32, -0.78).box(0.025, 1.65, 1.05, '#2c4a72', 0.045, 1.4, -0.78, { solid: false }).ball(0.045, 0.045, 0.045, AMBER, 0.09, 1.05, -1.42, { solid: false, s: 8, s2: 6 }); DL.build(leafG);
  const apron = add(floorSheet(5.5, 13, tiles('#33415e', '#2c3852', '#00000030', 2), 8.6, 4.75, [4, 10])); apron.position.y = 0.005;
  const EL = new Kit({ line: 0.7, cast: false, nosolid: true }), EG = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
  for (const [x, off] of [[6.9, 1.45], [7.8, 1.1], [8.7, 0.8], [9.3, 0.55]]) for (const s of [-1, 1]) { EL.box(0.16, 0.12, 0.16, NAVY, x, 0.06, 7.3 + s * off).cyl(0.035, 0.035, 0.3, NAVY, x, 0.26, 7.3 + s * off, { s: 8 }); EG.ball(0.11, 0.09, 0.11, '#ffe9b0', x, 0.46, 7.3 + s * off, { s: 8, s2: 6 }); }
  EL.build(root); const extGlow = EG.build(root);
  const boatTex = drawTex(512, 224, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = '#ffffff'; g.lineWidth = 13; g.lineJoin = 'round'; g.lineCap = 'round';
    g.beginPath(); g.moveTo(42, 104); g.lineTo(282, 104); g.quadraticCurveTo(322, 108, 318, 132); g.quadraticCurveTo(300, 162, 220, 166); g.lineTo(96, 166); g.quadraticCurveTo(52, 164, 42, 104); g.stroke();
    g.strokeRect(118, 58, 96, 46); g.beginPath(); g.moveTo(166, 58); g.lineTo(166, 22); g.moveTo(166, 26); g.lineTo(214, 100); g.lineTo(166, 100); g.stroke();
    g.lineWidth = 10; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(100 + i * 70, 186, 22, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke(); }
    g.lineWidth = 15; g.beginPath(); g.moveTo(348, 104); g.lineTo(452, 104); g.moveTo(420, 68); g.lineTo(468, 104); g.lineTo(420, 140); g.stroke(); });
  const signG = group(3.95, 0.014, 5.85, -0.62); root.add(signG); signG.add(flat(4.6, 2.0, boatTex, 0, 0, 0, { rx: -Math.PI / 2, transparent: true, order: 1 }));
  add(stain(0.8, 0.5, '#8a8070', 1.6, 0.006, 5.6, { rx: -Math.PI / 2 })); // a dull patch where a mop missed
  // what the floor is told to do, and what is left on it: queue marks, a strip of photos, a ticket with a plane on it
  const M = new Kit({ line: 0, cast: false, nosolid: true }); for (const [x, z] of [[-0.4, 3.65], [0.7, 3.65], [1.8, 3.65]]) M.box(0.34, 0.004, 0.12, AMBER, x, 0.006, z); for (let i = 0; i < 4; i++) M.box(0.22, 0.004, 0.1, DESK, -0.4 + i * 1.1, 0.006, 4.0);
  M.box(0.09, 0.004, 0.34, CREAM, -3.9, 0.008, 6.1, { ry: 0.5 }); for (let i = 0; i < 4; i++) M.box(0.065, 0.004, 0.06, DESK, -3.9 + Math.sin(0.5) * (i - 1.5) * 0.078, 0.011, 6.1 + Math.cos(0.5) * (i - 1.5) * 0.078, { ry: 0.5 }); M.box(0.3, 0.004, 0.13, CREAM, 2.1, 0.008, 5.4, { ry: -0.3 }).box(0.07, 0.004, 0.02, NAVY, 2.1, 0.012, 5.4, { ry: -0.3 }).box(0.02, 0.004, 0.08, NAVY, 2.1, 0.012, 5.4, { ry: -0.3 }); M.build(root);
  // the photo booth in the far left corner: a white ground, a camera on its pillar, a folding chair
  const Ph = new Kit({ line: 0.9 }); Ph.box(0.06, 2.1, 1.3, CREAM, -W / 2 + 0.07, 1.05, 1.5, { solid: false }).box(0.7, 0.08, 1.4, NAVY, -5.6, 2.2, 1.5, { solid: false }).box(0.9, 2.0, 0.07, DESK, -5.5, 1.0, 0.75).cyl(0.05, 0.07, 1.15, NAVY, -4.35, 0.58, 1.5, { s: 8 }).box(0.16, 0.2, 0.26, NAVY, -4.35, 1.25, 1.5).cyl(0.05, 0.05, 0.05, CREAM, -4.44, 1.26, 1.5, { rz: Math.PI / 2, s: 12, solid: false });
  Ph.box(0.36, 0.04, 0.36, AMBER, -5.3, 0.45, 1.5).box(0.04, 0.4, 0.36, AMBER, -5.48, 0.68, 1.5); for (const z of [1.34, 1.66]) Ph.rod([-5.48, 0, z], [-5.12, 0.45, z], 0.014, NAVY, { solid: false }).rod([-5.12, 0, z], [-5.48, 0.45, z], 0.014, NAVY, { solid: false }); Ph.build(root);
  // the glass wall at the right side, a glass door in it, the night or the day outside
  const outT = drawTex(1024, 512, () => {}), OUT = { day: ['#5484b4', '#7aa6c8', '#527a8a'], evening: ['#46538e', '#a87448', '#3a4c74'], night: ['#2c4472', '#5478ac', '#22365e'] };
  const paint = n => { const c = OUT[n]; outT.redraw((g, w, h) => { const q = g.createLinearGradient(0, 0, 0, h * 0.75); q.addColorStop(0, c[0]); q.addColorStop(1, c[1]); g.fillStyle = q; g.fillRect(0, 0, w, h); g.fillStyle = c[2]; g.fillRect(0, h * 0.72, w, h); g.fillStyle = CREAM; for (let i = 0; i < 14; i++) g.fillRect(40 + i * 71, h * 0.8 + (i % 3) * 8, 8, 6);
    g.save(); g.translate(w * 0.62, h * 0.3); g.rotate(-0.16); g.fillStyle = CREAM; g.beginPath(); g.ellipse(0, 0, 66, 9, 0, 0, 7); g.fill(); g.beginPath(); g.moveTo(-8, 0); g.lineTo(-34, 34); g.lineTo(-18, 34); g.lineTo(18, 0); g.fill(); g.beginPath(); g.moveTo(-52, 0); g.lineTo(-68, -24); g.lineTo(-56, -24); g.lineTo(-36, 0); g.fill(); g.restore(); }); };
  paint('day'); add(flat(D + 4, 6, outT, W / 2 + 3.5, 2.6, D / 2, { ry: -Math.PI / 2 }));
  const G = new Kit({ line: 0.9 }); for (let i = 0; i <= 6; i++) G.box(0.08, HH, 0.08, NAVY, W / 2, HH / 2, i * D / 6); G.box(0.1, 0.08, D, NAVY, W / 2, 2.6, D / 2, { solid: false }).box(0.1, 0.1, D, NAVY, W / 2, 0.05, D / 2); G.box(0.03, 2.2, 3.0, '#3f86a2', W / 2 - 0.03, 1.1, 1.55, { solid: false }); for (const y of [0.9, 1.0]) G.box(0.04, 0.04, 3.0, CREAM, W / 2 - 0.035, y, 1.55, { solid: false, line: 0 }); G.build(root);
  const gt = drawTex(64, 64, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = 'rgba(200,225,235,0.22)'; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,0.18)'; g.beginPath(); g.moveTo(0, h * 0.8); g.lineTo(w * 0.5, 0); g.lineTo(w * 0.62, 0); g.lineTo(w * 0.12, h * 0.8); g.fill(); }); add(flat(D, HH, gt, W / 2 - 0.01, HH / 2, D / 2, { ry: -Math.PI / 2, transparent: true, glow: 0.7, order: 3 }));
  const door = group(W / 2 - 0.05, 0, 3.5), dk = new Kit({ line: 0.9 }); dk.box(0.06, 2.3, 0.05, AMBER, 0, 1.15, 0, { solid: false }).box(0.06, 2.3, 0.05, AMBER, 0, 1.15, 1.5, { solid: false }).box(0.06, 0.06, 1.5, AMBER, 0, 2.3, 0.75, { solid: false }).box(0.06, 0.06, 1.5, AMBER, 0, 0.03, 0.75, { solid: false }).box(0.05, 0.4, 0.03, CREAM, -0.05, 1.05, 1.32, { solid: false }); dk.build(door); add(door);
  // the sign: one person and one plane, drawn by code, white on dark blue
  const sg = drawTex(256, 128, (g, w, h) => { g.fillStyle = '#2a3a5c'; g.fillRect(0, 0, w, h); g.fillStyle = '#eef0f0'; g.beginPath(); g.arc(62, 30, 13, 0, 7); g.fill(); g.fillRect(50, 46, 24, 40); g.fillRect(50, 84, 9, 34); g.fillRect(65, 84, 9, 34); g.fillRect(40, 48, 8, 34); g.fillRect(76, 48, 8, 34);
    g.save(); g.translate(176, 64); g.rotate(-0.5); g.beginPath(); g.moveTo(-50, 0); g.lineTo(44, -6); g.quadraticCurveTo(58, 0, 44, 6); g.lineTo(-50, 4); g.closePath(); g.fill(); g.beginPath(); g.moveTo(0, 0); g.lineTo(-22, -38); g.lineTo(-10, -38); g.lineTo(22, 0); g.lineTo(-10, 38); g.lineTo(-22, 38); g.closePath(); g.fill(); g.beginPath(); g.moveTo(-40, 0); g.lineTo(-52, -16); g.lineTo(-44, -16); g.lineTo(-30, 0); g.lineTo(-44, 16); g.lineTo(-52, 16); g.closePath(); g.fill(); g.restore(); });
  const ck = clock({ r: 0.42, second: true, rim: NAVY, face: CREAM }); ck.root.position.set(W / 2 - 0.12, 3.35, 5.75); ck.root.rotation.y = -Math.PI / 2; add(ck.root);
  const sb = new Kit({ line: 0.8 }); sb.box(0.06, 0.48, 0.92, NAVY, W / 2 - 0.1, 2.85, 2.6, { solid: false }); sb.build(root); add(flat(0.88, 0.44, sg, W / 2 - 0.14, 2.85, 2.6, { ry: -Math.PI / 2 }));
  // the queue: posts and belts; open(k) folds each belt back into its post
  const posts = [[-1.4, 3.0], [0.6, 3.0], [2.6, 3.0], [-1.4, 4.3], [0.6, 4.3], [2.6, 4.3]], P = new Kit({ line: 0.8 }); posts.forEach(([x, z]) => P.cyl(0.18, 0.2, 0.04, NAVY, x, 0.02, z, { s: 12 }).cyl(0.03, 0.03, 0.95, AMBER, x, 0.5, z, { s: 8 }).cyl(0.045, 0.045, 0.12, NAVY, x, 0.95, z, { s: 8 })); P.build(root);
  K.belts = [[0, 1], [1, 2], [3, 4], [4, 5], [2, 5]].map(([a, c]) => { const [x0, z0] = posts[a], [x1, z1] = posts[c], g = group(x0, 0.92, z0, -Math.atan2(z1 - z0, x1 - x0)), L = Math.hypot(x1 - x0, z1 - z0), bk = new Kit({ line: 0.6 }); bk.box(L, 0.05, 0.01, NAVY, L / 2, 0, 0); bk.build(g); return add(g); });
  K.inside = [-W / 2, W / 2, 0, HH, 0, D];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front is open
  K.spots = { desk: { x: -3.2, z: 1.9, yaw: 0, what: 'desk' }, queue: { x: -0.4, z: 3.65, yaw: 0.0, what: 'queue' }, queue2: { x: 1.6, z: 3.65, yaw: Math.PI / 2, what: 'queue' },
    glass: { x: 4.9, z: 2.6, yaw: -Math.PI / 2, what: 'glass door' }, seats: { x: -4.2, z: 4.6, yaw: -1.3, what: 'seats' }, front: { x: 0.8, z: 6.2, yaw: Math.PI, what: '' },
    counter2: { x: 3.55, z: 2.0, yaw: Math.PI, what: 'counter' }, counter2_front: { x: 3.0, z: 3.0, yaw: Math.PI, what: 'counter' } };
  K.views = { front: { p: [0.2, 1.6, 9.2], look: [0.2, 1.5, 0], fov: 46 }, left: { p: [-5.3, 1.65, 8.9], look: [2.5, 1.3, 2.0], fov: 46 }, right: { p: [5.4, 1.65, 8.9], look: [-2.2, 1.3, 2.0], fov: 46 },
    counter: { p: [3.98, 1.38, 0.42], look: [3.95, 1.42, 2.2], fov: 48 }, mirror: { p: [3.3, 1.6, 1.7], look: [3.35, 1.62, 0.17], fov: 20 }, over: { p: [-0.8, 4.3, 8.8], look: [2.4, 0, 4.6], fov: 55 } };
  // before the lens: the top of a counter and a post with its belt
  near(K, 'front', { x: -0.6, top: 0.09, w: 0.5, d: 1.8 }, (k, w, h) => { k.box(w, 0.05, 0.3, CREAM, 0, -0.025, -0.08); k.box(w * 0.96, h, 0.06, DESK, 0, -0.05 - h / 2, -0.01); });
  near(K, 'front', { x: 0.7, top: 0.2, w: 0.3, d: 2.1 }, (k, w, h) => { k.cyl(0.035, 0.035, h, AMBER, w * 0.2, -h / 2, 0, { s: 10 }).cyl(0.055, 0.055, 0.1, NAVY, w * 0.2, -0.02, 0, { s: 10 }).box(w * 0.7, 0.055, 0.012, NAVY, -w * 0.15, -0.03, 0); });
  K.see = () => {};
  const STATES = { day: { lit: '#fffcf4', shade: '#98a8cc', key: [-0.35, 0.82, 0.45], back: '#9cc4d8', pool: 1.12 }, evening: { lit: '#fff0dc', shade: '#8682b8', key: [-0.62, 0.55, 0.55], back: '#5c5a8c', pool: 1.25 }, night: { lit: '#fff2de', shade: '#a08cb4', key: [-0.3, 0.84, 0.44], back: '#1c2c52', pool: 1.36 } };
  K.light = n => { const s = STATES[n] ? n : 'day', S = STATES[s]; paint(s); lights(s, {}); U.uRimOn.value = s === 'night' ? 1 : 0; U.uKeyRoom.value.set(S.lit); U.uShRoom.value.set(S.shade); extGlow.visible = s !== 'day';
    pools([[0.8, 3.6], [-3.2, 2.4]].map(([x, z]) => ({ kind: 'cone', at: [x, HH - 0.05, z], to: [x, 0, z - 0.1], deg: 19, col: '#ffefc8', gain: S.pool }))); return { key: S.key, back: S.back }; };
  K.things = { barrier: { open: k => K.belts.forEach(g => g.scale.x = Math.max(1 - k, 0.02)), at: [0.6, 0.95, 3.0] }, door: { open: k => { door.rotation.y = -1.2 * k; }, at: [W / 2 - 0.1, 1.05, 4.8] },
    ticket_window: { open: k => fallShutter(k), fall: k => fallShutter(k), at: [TX, 1.65, 0.3] },
    counter2: { root: counter2G, open: k => { const q = Math.min(1, Math.max(0, +k || 0)); mfG.rotation.x = mirrorG.rotation.x = -0.22 * q; }, at: [4.05, 1.05, 1.32] } };
  K.clock = (h, m, s = 0) => { manualClock = { h: +h || 0, m: +m || 0, s: +s || 0 }; ck.set(manualClock.h, manualClock.m, manualClock.s); ck2.set(manualClock.h, manualClock.m, manualClock.s); };
  K.put = { desk: [-3.2, 1.1, 0.95], counter2: [4.05, 1.06, 0.95] }; K.walls = { pillar: { x: -5.6, y: 1.6, z: 0.23, yaw: 0 }, glass: { x: W / 2 - 0.03, y: 1.5, z: 6.5, yaw: -Math.PI / 2 }, ticket: { x: TX, y: 1.65, z: 0.26, yaw: 0 } };
  K.reset = () => { K.things.barrier.open(0); K.things.door.open(0); fallShutter(0); K.things.counter2.open(0); manualClock = null; }; K.update = t => { const s = manualClock ? manualClock.h * 3600 + manualClock.m * 60 + manualClock.s + (+t || 0) % 60 : 7 * 3600 + 24 * 60 + (+t || 0); ck.set(Math.floor(s / 3600), Math.floor(s / 60) % 60, Math.floor(s % 60)); ck2.set(Math.floor(s / 3600), Math.floor(s / 60) % 60, Math.floor(s % 60)); };
  return K;
}
