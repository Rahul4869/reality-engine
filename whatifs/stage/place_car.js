// PLACE car: the inside of a car driving in town, made for talks between the people in it. The front camera sits where the windscreen is,
// about 1.7 m before the front faces and looks in: driver and passenger large side by side, the wheel's top arc and the dashboard edge
// with its small lights along the bottom, the back bench and its two people between and behind them, and through the back window the
// street going away. The side cameras stand outside the open windows: the nearer profile large, the other behind, houses sliding past
// the far window. Outside everything moves front to back at 10 m a second in every view; at night a passing lamp lays one warm pool
// that travels over the seats. Dark blue doors and roof, red seats with head rests, one warm dome lamp. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U, mat } from './ink.js'; import { drawTex } from './shapes.js'; import { weather } from './place_kitchen.js';
import { Kit, group, dark, tiles, floorSheet, flat, lights, viewTex } from './stock.js'; import { pools, near } from './law.js';
const IN = '#2e4f7d', IN2 = '#263d66', BODY = '#44679c', RED = '#bc4630', REDSH = '#8f3527', GOLD = '#d7a94c', NAVY = '#1e3358', ROOFIN = '#41679c', TRIM = '#33507c', DARKM = '#232936';
const TOWN = { day: { sky: ['#8fb6d9', '#c3d7e2'], band: '#4a78a6', house: ['#5d7d9c', '#52748f'], roof: '#3c4c62', win: '#33465e' },
  evening: { sky: ['#e89a5c', '#b98a9c'], band: '#86689a', house: ['#4a3f66', '#41365c'], roof: '#2c2444', win: '#f2b45c' },
  night: { sky: ['#1a2c52', '#3c5a92'], band: '#4f6fa6', house: ['#22365c', '#1d2f50'], roof: '#131f38', win: '#f2c46a' } };
const BANDY = { day: [0.3, 0.78], evening: [0.24, 0.88], night: [0.27, 0.85] };   // of the side strip's height: the one calm tone the head band falls on
const SPEED = 10;   // metres a second past the windows: a car in town
const streaks = (g, w, h) => { g.strokeStyle = 'rgba(220,228,235,0.5)'; g.lineWidth = 1.2; for (let i = 0; i < 110; i++) { const x = (i * 97.13) % w, y = (i * 53.7) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 5, y + 22); g.stroke(); } };
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, seated: true, sat: 1.6, edge: [IN, BODY] }, add = x => { root.add(x); return x; }, wet = weather(o) !== 'dry';
  // ---- ground: the lane under the car, pavements beside it; road and pavements slide with the car (one tile at a time, seamless)
  const base = add(floorSheet(90, 110, tiles('#26344e', '#232f47', '#00000018', 2), 0, -5, [30, 36])); base.position.y = -0.02;
  const road = add(floorSheet(2.6, 80, tiles('#2e3c58', '#2b3852', '#00000018', 2), 0, -5, [2, 66]));
  const paves = [-1, 1].map(s => { const p = add(floorSheet(2.3, 80, tiles('#8a97a8', '#7d8b9e', '#00000020', 2), s * 2.45, -5, [2, 66])); p.position.y = 0.012; return p; });
  // ---- sky dome far round, and the far end of the street seen through the back window: sky, one calm band at head height, road and houses under it
  const far = viewTex('sky', 1024, 512); far.wrapS = THREE.RepeatWrapping;
  const sky3 = new THREE.Mesh(new THREE.CylinderGeometry(26, 26, 24, 24, 1, true), mat('#ffffff', { map: far, flat: 1, side: THREE.BackSide }));
  sky3.position.set(0, 9, -2); sky3.material.uniforms.uTile.value.set(6, 1); sky3.userData.nosolid = true; sky3.receiveShadow = false; add(sky3);
  const posterT = drawTex(1024, 512, () => {}); posterT.wrapS = posterT.wrapT = THREE.RepeatWrapping;
  const drawPoster = (n, isWet) => posterT.redraw((g, w, h) => { const T = TOWN[n], q = g.createLinearGradient(0, 0, 0, h * 0.2);
    q.addColorStop(0, T.sky[0]); q.addColorStop(1, T.sky[1]); g.fillStyle = q; g.fillRect(0, 0, w, h * 0.2);
    g.fillStyle = T.band; g.fillRect(0, h * 0.15, w, h * 0.73);   // the calm band: most of what a head is seen against through the back window
    g.fillStyle = T.house[1]; for (const sx of [0, 1]) for (let i = 0; i < 6; i++) { const x = sx ? w - i * 52 : i * 52, top = h * (0.86 + ((i * 29) % 3) * 0.015); g.fillRect(x, top, 54, h * 0.14); }
    for (let i = 0; i < 14; i++) { const sx = i < 7 ? i * w * 0.055 : w - (i - 6) * w * 0.055; g.fillStyle = (n === 'day' || (i * 5) % 3) ? T.win : '#e8b45c'; g.fillRect(sx, h * 0.9 + (i % 3) * 10, 9, 10); }
    g.fillStyle = '#39496a'; g.beginPath(); g.moveTo(w * 0.46, h * 0.88); g.lineTo(w * 0.54, h * 0.88); g.lineTo(w * 0.74, h); g.lineTo(w * 0.26, h); g.closePath(); g.fill();
    g.fillStyle = '#e8e2cc'; for (let i = 0; i < 4; i++) { const y = h * (0.91 + i * 0.025), ww = w * (0.012 + i * 0.006); g.fillRect(w / 2 - ww / 2, y, ww, 4 + i * 2); }
    g.fillStyle = T.house[0]; g.fillRect(0, h * 0.95, w * 0.26, h * 0.05); g.fillRect(w * 0.74, h * 0.95, w * 0.26, h * 0.05);
    if (isWet) streaks(g, w, h); });
  drawPoster('day', wet); const poster = add(flat(16, 9, posterT, 0, 2.2, -16, {}));
  const rainT = drawTex(256, 128, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(225,232,240,0.65)'; g.lineWidth = 1.6; for (let i = 0; i < 46; i++) { const x = (i * 53.7) % w, y = (i * 29.3) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 4, y + 20); g.stroke(); } for (let i = 0; i < 40; i++) { g.fillStyle = 'rgba(225,232,240,0.5)'; g.beginPath(); g.arc((i * 71.1) % w, (i * 41.7) % h, 1.6, 0, 7); g.fill(); } }, { repeat: 1 });
  const rainGlass = add(flat(1.3, 0.62, rainT, 0, 1.52, 0.5, { transparent: true, order: 3 })); rainGlass.visible = wet; K.rainGlass = rainGlass;
  // ---- the street close beside the car behind the back window: two low house fronts that slide away
  const corrT = drawTex(512, 256, () => {}); corrT.wrapS = corrT.wrapT = THREE.RepeatWrapping;
  const drawCorr = (n, isWet) => corrT.redraw((g, w, h) => { const T = TOWN[n], q = g.createLinearGradient(0, 0, 0, h * 0.3);
    q.addColorStop(0, T.sky[0]); q.addColorStop(1, T.band); g.fillStyle = q; g.fillRect(0, 0, w, h * 0.3);
    for (let i = 0; i < 2; i++) { const x = i * w / 2, top = h * (0.22 + ((i * 37) % 3) * 0.05); g.fillStyle = T.house[i % 2]; g.fillRect(x, top, w / 2 + 1, h - top);
      g.fillStyle = T.roof; g.beginPath(); g.moveTo(x - 4, top); g.lineTo(x + w * 0.25, top - h * 0.1); g.lineTo(x + w / 2 + 4, top); g.closePath(); g.fill();
      for (let r2 = 0; r2 < 3; r2++) for (let k2 = 0; k2 < 3; k2++) { const on = n !== 'day' && ((i * 7 + r2 * 3 + k2) % 4 === 0); g.fillStyle = on ? T.win : (n === 'day' ? T.win : T.roof); g.fillRect(x + 24 + k2 * w * 0.14, top + 18 + r2 * h * 0.2, 20, 26); } }
    g.fillStyle = '#24344c'; g.fillRect(0, h * 0.9, w, h * 0.1); if (isWet) streaks(g, w, h); });
  drawCorr('day', wet);
  const corrs = [-1, 1].map(s => { const m = add(flat(18, 1.3, corrT, s * 1.65, 0.65, -8.6, { ry: s > 0 ? -Math.PI / 2 : Math.PI / 2 })); m.material.uniforms.uTile.value.set(6, 1); return m; });
  // ---- the town strips each side, a near row of lamp glows, and lamp posts: all slide front to back with t
  const sideT = drawTex(1024, 256, () => {}); sideT.wrapS = sideT.wrapT = THREE.RepeatWrapping;
  const drawSide = (n, isWet) => sideT.redraw((g, w, h) => { const T = TOWN[n], [b0, b1] = BANDY[n], q = g.createLinearGradient(0, 0, 0, h * b0);
    q.addColorStop(0, T.sky[0]); q.addColorStop(0.75, T.sky[1]); q.addColorStop(1, T.band); g.fillStyle = q; g.fillRect(0, 0, w, h * b0);
    g.fillStyle = T.band; g.fillRect(0, h * b0, w, h * (b1 - b0));
    for (let i = 0; i < 24; i++) { const x = i * w / 24, top = h * b1 + ((i * 37) % 4) * 5; g.fillStyle = T.house[i % 2]; g.fillRect(x, top, w / 24 + 1, h - top);
      g.fillStyle = T.roof; g.fillRect(x, top, w / 24 + 1, 7);
      for (let k2 = 0; k2 < 2; k2++) { const on = n !== 'day' && ((i * 5 + k2 * 3) % 4 === 0); g.fillStyle = on ? T.win : (n === 'day' ? T.win : T.roof); g.fillRect(x + 8 + k2 * 16, top + 14 + (i % 2) * 8, 8, 11); } }
    g.fillStyle = '#26344e'; g.fillRect(0, h * 0.93, w, h * 0.07); if (isWet) streaks(g, w, h); });
  drawSide('day', wet);
  const sides = [-1, 1].map(s => { const m = add(flat(90, 5, sideT, s * 6.5, 1.9, -4, { ry: s > 0 ? -Math.PI / 2 : Math.PI / 2 })); m.material.uniforms.uTile.value.set(6, 1); return m; });
  const glowT = drawTex(512, 64, (g, w, h) => { g.clearRect(0, 0, w, h); for (let i = 0; i < 2; i++) { const x = 128 + i * 256, q = g.createRadialGradient(x, 32, 2, x, 32, 31); q.addColorStop(0, 'rgba(255,236,180,1)'); q.addColorStop(0.35, 'rgba(255,214,140,0.55)'); q.addColorStop(1, 'rgba(255,214,140,0)'); g.fillStyle = q; g.fillRect(x - 32, 0, 64, 64); } }, { repeat: 1 });
  const glows = [-1, 1].map(s => { const m = add(flat(80, 2.0, glowT, s * 3.3, 2.15, -4, { ry: s > 0 ? -Math.PI / 2 : Math.PI / 2, transparent: true, glow: 1, order: 2 })); m.material.uniforms.uTile.value.set(8, 1); m.visible = false; return m; });
  const lampG = group(0, 0, 0); add(lampG); const LP = new Kit({ line: 0.8 }), LG2 = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
  for (const s of [-1, 1]) for (const z of [-16, -6, 4, 14]) { LP.cyl(0.05, 0.07, 3.1, DARKM, s * 3.3, 1.55, z, { s: 8 }).rod([s * 3.3, 3.05, z], [s * 2.75, 3.22, z], 0.03, DARKM, { solid: false }).box(0.2, 0.1, 0.16, DARKM, s * 2.7, 3.2, z, { solid: false }); LG2.ball(0.1, 0.055, 0.1, '#ffe9b0', s * 2.7, 3.12, z, { s: 8, s2: 6, solid: false }); }
  LP.build(lampG); const lampHeads = LG2.build(lampG); lampHeads.visible = false;
  // ---- the body: floor pan, lower doors with real window holes, pillars, roof; the front clip and trunk sit outside every picture's faces
  const B = new Kit({ line: 0.85 });
  B.box(1.82, 0.16, 3.6, IN2, 0, 0.26, 1.75, { sh: NAVY }).box(1.66, 0.03, 3.1, NAVY, 0, 0.355, 1.65, { solid: false });
  B.box(1.78, 0.12, 2.7, BODY, 0, 1.99, 1.65, { sh: dark(BODY, 0.82) }).box(1.68, 0.03, 2.6, ROOFIN, 0, 1.92, 1.65, { solid: false, lit: true, line: 0 });   // roof, underside lit so it stays a calm mid blue
  B.box(1.7, 0.08, 1.15, BODY, 0, 1.03, 3.55, { rx: -0.1, sh: dark(BODY, 0.82) }).box(1.72, 0.5, 0.12, BODY, 0, 0.72, 4.08, { sh: dark(BODY, 0.82) }).box(1.7, 0.07, 0.9, BODY, 0, 1.0, -0.12, { rx: 0.14, sh: dark(BODY, 0.82) });
  for (const s of [-1, 1]) {
    if (s < 0) { B.box(0.08, 0.7, 2.45, BODY, s * 0.88, 0.67, 1.22, { sh: dark(BODY, 0.82) }).box(0.08, 0.7, 0.45, BODY, s * 0.88, 0.67, 2.72, { sh: dark(BODY, 0.82), solid: false }); }
    else B.box(0.08, 0.7, 1.52, BODY, s * 0.88, 0.67, 0.76, { sh: dark(BODY, 0.82) }).box(0.08, 0.7, 0.43, BODY, s * 0.88, 0.67, 2.73, { sh: dark(BODY, 0.82) });   // the passenger door is its own hinged panel, below
    if (s < 0) B.box(0.03, 0.52, 2.3, TRIM, s * 0.82, 0.72, 1.7, { solid: false, lit: true });
    else B.box(0.03, 0.52, 1.4, TRIM, s * 0.82, 0.72, 0.82, { solid: false, lit: true }).box(0.03, 0.52, 0.36, TRIM, s * 0.82, 0.72, 2.73, { solid: false, lit: true });   // interior door cards
    B.box(0.09, 1.0, 0.16, BODY, s * 0.88, 1.48, 2.72, { rx: -0.42, sh: dark(BODY, 0.82) });   // windscreen pillars, raking back
    B.box(0.09, 0.93, 0.12, BODY, s * 0.88, 1.48, 1.47, { sh: dark(BODY, 0.82) });   // the pillar between the windows
    B.box(0.09, 0.93, 0.3, BODY, s * 0.88, 1.42, 0.58, { rx: 0.25, sh: dark(BODY, 0.82) });   // rear pillars
    if (s < 0) B.box(0.09, 0.13, 2.45, BODY, s * 0.88, 1.885, 1.68, { sh: dark(BODY, 0.82) });
    else B.box(0.09, 0.13, 1.0, BODY, s * 0.88, 1.885, 1.02, { sh: dark(BODY, 0.82) }).box(0.09, 0.13, 0.4, BODY, s * 0.88, 1.885, 2.72, { sh: dark(BODY, 0.82) });   // roof rails over the windows
    B.cyl(0.32, 0.32, 0.2, '#1f2430', s * 0.86, 0.32, 3.25, { rz: Math.PI / 2, s: 14, solid: false }).cyl(0.14, 0.14, 0.22, '#8a929e', s * 0.86, 0.32, 3.25, { rz: Math.PI / 2, s: 10, solid: false });
    B.cyl(0.32, 0.32, 0.2, '#1f2430', s * 0.86, 0.32, 0.85, { rz: Math.PI / 2, s: 14, solid: false }).cyl(0.14, 0.14, 0.22, '#8a929e', s * 0.86, 0.32, 0.85, { rz: Math.PI / 2, s: 10, solid: false });
  }
  B.box(0.18, 0.09, 70, '#8a94a8', -1.34, 0.045, -5, { solid: false, line: 0.3 }).box(0.18, 0.09, 70, '#8a94a8', 1.34, 0.045, -5, { solid: false, line: 0.3 });   // kerb edges
  // rear panel under the back window, lit: the calm ground under the back heads
  B.box(1.66, 0.3, 0.05, TRIM, 0, 1.08, 0.52, { solid: false, lit: true }).box(1.82, 0.13, 0.1, BODY, 0, 1.885, 0.52, { sh: dark(BODY, 0.82) }).box(0.2, 0.72, 0.1, BODY, -0.76, 1.52, 0.52, { sh: dark(BODY, 0.82) }).box(0.2, 0.72, 0.1, BODY, 0.76, 1.52, 0.52, { sh: dark(BODY, 0.82) });
  // the bonnet's back edge before the windscreen, all the front camera sees in its lower third: the air slots and two wipers at rest
  for (let i = 0; i < 9; i++) B.box(0.11, 0.012, 0.035, NAVY, -0.6 + i * 0.15, 1.038, 3.1, { rx: -0.1, solid: false, line: 0.6 });
  for (const x of [-0.62, 0.06]) B.ball(0.03, 0.022, 0.03, DARKM, x, 1.05, 3.2, { solid: false, s: 8, s2: 6 }).rod([x, 1.06, 3.2], [x + 0.3, 1.075, 3.16], 0.011, DARKM, { solid: false }).rod([x + 0.06, 1.082, 3.13], [x + 0.6, 1.09, 3.2], 0.015, DARKM, { solid: false });
  for (const s of [-1, 1]) B.box(0.02, 0.014, 0.8, TRIM, s * 0.4, 1.083, 3.66, { rx: -0.1, solid: false, line: 0.6 });
  // dashboard: top pad the front camera looks down on, its edge lights, the column and console
  B.box(1.66, 0.22, 0.36, IN2, 0, 1.01, 2.83, { sh: NAVY }).box(1.66, 0.04, 0.4, NAVY, 0, 1.13, 2.84, { solid: false }).box(1.66, 0.34, 0.04, IN, 0, 0.8, 2.66, { solid: false, lit: true });
  B.box(0.5, 0.07, 0.22, NAVY, -0.43, 1.17, 2.78, { solid: false }).box(0.28, 0.24, 0.85, IN2, 0, 0.62, 2.1, { solid: false });
  B.rod([-0.43, 0.96, 2.8], [-0.43, 1.05, 2.52], 0.03, DARKM, { solid: false }).rod([0, 0.74, 2.32], [0, 0.88, 2.26], 0.016, DARKM, { solid: false });
  B.ball(0.032, 0.032, 0.032, DARKM, 0, 0.9, 2.25, { solid: false, s: 8, s2: 6 });
  // mirror and visors high at the windscreen header, clear of every head
  B.box(0.22, 0.07, 0.03, TRIM, 0, 1.8, 2.95, { solid: false }).box(0.19, 0.05, 0.012, '#9fc4dc', 0, 1.8, 2.93, { solid: false, line: 0 }).rod([0, 1.84, 2.96], [0, 1.94, 3.04], 0.012, DARKM, { solid: false });
  for (const s of [-1, 1]) B.box(0.42, 0.02, 0.18, TRIM, s * 0.42, 1.85, 2.9, { rx: 0.5, solid: false });
  // seats: red cushions and backs with head rests; every part carries no solid, so a sitting spot stands clear of them
  const seatAt = (x, z) => { B.box(0.54, 0.16, 0.5, RED, x, 0.64, z, { sh: REDSH, solid: false }).box(0.44, 0.3, 0.4, '#333d52', x, 0.45, z - 0.02, { solid: false })
    .box(0.5, 0.035, 0.02, GOLD, x, 0.7, z + 0.26, { solid: false, line: 0.4 }).box(0.54, 0.62, 0.12, RED, x, 1.08, z - 0.28, { rx: -0.1, solid: false, lit: true, sh: REDSH })
    .box(0.46, 0.36, 0.1, RED, x, 1.7, z - 0.34, { solid: false, lit: true, sh: REDSH }).rod([x - 0.08, 1.39, z - 0.32], [x - 0.08, 1.54, z - 0.33], 0.012, DARKM, { solid: false }).rod([x + 0.08, 1.39, z - 0.32], [x + 0.08, 1.54, z - 0.33], 0.012, DARKM, { solid: false }); };
  seatAt(-0.43, 2.02); seatAt(0.43, 2.02);
  B.box(1.5, 0.16, 0.5, RED, 0, 0.64, 1.02, { sh: REDSH, solid: false }).box(1.5, 0.3, 0.4, '#333d52', 0, 0.45, 1.0, { solid: false })
    .box(1.5, 0.62, 0.12, RED, 0, 1.08, 0.74, { rx: -0.1, solid: false, lit: true, sh: REDSH }).box(1.44, 0.035, 0.02, GOLD, 0, 0.7, 1.28, { solid: false, line: 0.4 });
  for (const x of [-0.3, 0.3]) B.box(0.46, 0.36, 0.1, RED, x, 1.7, 0.68, { solid: false, lit: true, sh: REDSH });
  B.build(root);
  // the passenger door (+x) on its front hinge, swinging out; the glovebox flap under the dash on the passenger side
  const doorG = group(0.88, 0, 2.52); add(doorG); const DR = new Kit({ line: 0.85 });
  DR.box(0.08, 0.7, 1.0, BODY, 0, 0.67, -0.5, { sh: dark(BODY, 0.82) }).box(0.08, 0.13, 1.0, BODY, 0, 1.885, -0.5, { sh: dark(BODY, 0.82) }).box(0.08, 0.8, 0.1, BODY, 0, 1.42, -0.95, { sh: dark(BODY, 0.82) })
    .box(0.03, 0.52, 0.9, TRIM, -0.055, 0.72, -0.5, { solid: false, lit: true }).box(0.04, 0.03, 0.16, GOLD, -0.07, 0.98, -0.85, { solid: false }); DR.build(doorG);
  const gloveG = group(0.45, 0.88, 2.66); add(gloveG); const GL = new Kit({ line: 0.8 });
  GL.box(0.52, 0.24, 0.04, IN, 0, 0.12, 0, { sh: IN2, solid: false, lit: true }).box(0.18, 0.03, 0.03, GOLD, 0, 0.2, -0.03, { solid: false }); GL.build(gloveG);
  // the wheel: its top arc at the bottom of the front picture, within the driver's reach
  const wheelG = group(-0.43, 1.06, 2.46); wheelG.rotation.x = -0.48; add(wheelG); const WK = new Kit({ line: 0.7 });
  WK.add(new THREE.TorusGeometry(0.19, 0.025, 8, 24), DARKM, 0, 0, 0, { solid: false }).box(0.37, 0.035, 0.03, DARKM, 0, 0, 0, { solid: false }).box(0.035, 0.18, 0.03, DARKM, 0, -0.09, 0, { solid: false }).ball(0.05, 0.05, 0.045, '#333d52', 0, 0, 0, { solid: false, s: 10, s2: 8 }); WK.build(wheelG);
  // small lights along the dashboard's top edge, and the one warm dome lamp in the roof
  const DL = new Kit({ glow: 1, line: 0, cast: false, nosolid: true });
  [-0.5, -0.25, 0, 0.25, 0.5].forEach((x, i) => DL.ball(0.018, 0.018, 0.014, ['#7fd08a', '#f2c46a', '#d94035', '#7fd08a', '#f2c46a'][i], x, 1.16, 2.72, { s: 8, s2: 6, solid: false }));
  DL.ball(0.026, 0.02, 0.014, '#e08a3a', 0.68, 1.16, 2.72, { s: 8, s2: 6, solid: false }); DL.build(root);
  const DM = new Kit({ line: 0.8 }); DM.cyl(0.07, 0.09, 0.03, TRIM, 0, 1.905, 1.55, { s: 12, solid: false }); DM.build(root);
  const DG = new Kit({ glow: 1, line: 0, cast: false, nosolid: true }); DG.ball(0.05, 0.035, 0.05, '#ffe9ae', 0, 1.885, 1.55, { s: 10, s2: 8, solid: false }); const dome = DG.build(root);
  K.spots = { driver: { x: -0.43, z: 2.02, yaw: 0, what: 'driver seat', seat: [-0.43, 0.72, 2.02], sit: true }, passenger: { x: 0.43, z: 2.02, yaw: 0, what: 'passenger seat', seat: [0.43, 0.72, 2.02], sit: true },
    back_l: { x: -0.3, z: 1.02, yaw: 0, what: 'back bench', seat: [-0.3, 0.72, 1.02], sit: true }, back_r: { x: 0.3, z: 1.02, yaw: 0, what: 'back bench', seat: [0.3, 0.72, 1.02], sit: true },
    kerb_l: { x: -1.55, z: 1.35, yaw: -Math.PI / 2, what: 'kerb' }, kerb_r: { x: 1.55, z: 1.35, yaw: Math.PI / 2, what: 'kerb' } };
  K.views = { front: { p: [0, 1.58, 3.62], look: [0, 1.36, 1.7], fov: 46 }, left: { p: [-2.6, 1.52, 2.55], look: [0.25, 1.33, 1.45], fov: 52 }, right: { p: [2.6, 1.52, 2.55], look: [-0.25, 1.33, 1.45], fov: 52 } };
  near(K, 'front', { x: -0.72, top: 0.09, w: 0.3, d: 0.62 }, (k, w, h) => { k.box(w, 0.03, 0.15, BODY, 0, -0.015, 0); k.box(w * 0.96, h, 0.08, IN, 0, -0.03 - h / 2, -0.01); k.ball(0.018, 0.018, 0.013, '#7fd08a', -w * 0.3, 0.004, 0.03, { s: 8, s2: 6 }); k.ball(0.018, 0.018, 0.013, '#f2c46a', w * 0.25, 0.004, 0.03, { s: 8, s2: 6 }); });
  K.see = () => {}; [sky3, poster, ...sides, ...corrs].forEach(m => { m.material.userData.far = true; });
  let cur = 'day';
  const domePool = { kind: 'cone', at: [0, 1.88, 1.55], to: [0, 0.7, 1.7], deg: 42, col: '#ffd890', gain: 1.0 };
  const STATES = { day: { lit: '#fffaf2', shade: '#93a4c8', key: [-0.35, 0.75, 0.6], back: '#9ec4de' }, evening: { lit: '#fff3e0', shade: '#8a7cb4', key: [0.6, 0.45, 0.55], back: '#6a5f92' }, night: { lit: '#eef0ff', shade: '#6c76b0', key: [-0.25, 0.85, 0.45], back: '#16264c' } };
  K.light = n => { const s = n === 'day' || n === 'evening' || n === 'night' ? n : 'day', S = STATES[s]; cur = s;
    drawSide(s, wet); drawPoster(s, wet); drawCorr(s, wet); far.set(s, wet);
    glows.forEach(m => { m.visible = s !== 'day'; m.material.uniforms.uGlow.value = s === 'night' ? 1 : 0.55; }); lampHeads.visible = s !== 'day'; dome.children[0].material.uniforms.uGlow.value = s === 'day' ? 0.25 : 1;
    lights(s, { lamp: [0, 1.88, 1.55, 1.35] }); U.uRimOn.value = s === 'night' ? 1 : 0; U.uKeyRoom.value.set(S.lit); U.uShRoom.value.set(S.shade);
    if (s === 'day') pools([{ kind: 'cone', at: [-1.2, 1.9, 2.1], to: [0.3, 0.7, 1.7], deg: 32, col: '#fff2c4', gain: 1.3 }]);
    else pools([domePool]);
    return { key: S.key, back: S.back }; };
  K.things = { wheel: { open: k => { wheelG.rotation.z = 1.2 * k; }, at: [-0.43, 1.23, 2.37] }, door: { open: k => { doorG.rotation.y = -1.15 * k; }, at: [0.92, 1.0, 1.7] },
    glovebox: { open: k => { gloveG.rotation.x = -1.2 * k; }, at: [0.45, 1.0, 2.64] } };
  K.put = { dash: [0.3, 1.16, 2.84], bench: [0, 0.73, 1.02] };
  K.walls = { door_l: { x: -0.8, y: 0.72, z: 2.0, yaw: Math.PI / 2 }, door_r: { x: 0.8, y: 0.72, z: 1.0, yaw: -Math.PI / 2 } };
  K.reset = () => { doorG.rotation.y = 0; gloveG.rotation.x = 0; wheelG.rotation.z = 0; };
  K.update = t => { const dz = (t || 0) * SPEED;
    sides.forEach(m => m.position.z = -4 - (dz % 15)); corrs.forEach(m => m.position.z = -8.6 - (dz % 3));
    glows.forEach(m => m.position.z = -4 - (dz % 10)); lampG.position.z = -(dz % 10);
    road.position.z = -5 - (dz % (80 / 66)); paves.forEach(m => m.position.z = -5 - (dz % (80 / 66)));
    if (cur !== 'day') { const lz = 2.6 - (dz % 10);   // the lamp beside the front seats at t = 0, travelling back over them
      pools([{ kind: 'cone', at: [-3.3, 2.7, lz], to: [0.4, 0.85, lz - 1.2], deg: 26, col: '#ffd890', gain: cur === 'night' ? 1.25 : 0.85 }, domePool]); } };
  return K;
}
