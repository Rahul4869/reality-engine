// PLACE rooftop: the flat roof of the highest house around, outside. A low brick wall (0.45 m) along the far edge, one stone broken out
// of its middle wide enough to fall through; behind it only sky, the horizon at the hips or lower, and far below the city seen from
// above: lower rooftops in three depths, streets with tiny lights crawling along them, three slim towers at the sides only. A stair
// house with a metal door, a water tank, warm bulbs, a crate and air units stand at the sides, never in the middle. The contract is
// place_kitchen.js's head.
import * as THREE from 'three'; import { mat } from './ink.js'; import { drawTex } from './shapes.js'; import { weather } from './place_kitchen.js';
import { Kit, group, dark, tiles, floorSheet, flat, stain, lights, door, car, CAR_COLS } from './stock.js'; import { pools, near } from './law.js';
const BRICK = '#9c4f36', BRICK2 = '#743826', UNIT = '#6d8098', STREET = -10; // the street far below our roof
// the sky dome: strong blue by day, burning orange-red at the horizon in the evening, deep blue with stars at night. At the horizon
// beat (where a face stands before it) every state keeps one calm colour, 45 of 255 away from hair and from skin (law.js).
const SKY = {
  day: [['#2b68ba'], ['#336fb2'], ['#3d80c4'], ['#4488cc'], ['#527fab'], ['#3d5578'], ['#2c3a54']],
  evening: [['#3f4478'], ['#5c4476'], ['#7d4f66'], ['#c85a34'], ['#d86036'], ['#a85a48'], ['#4e425e'], ['#342f4a']],
  night: [['#243c6e'], ['#2f5488'], ['#3f689c'], ['#4c74ac'], ['#3e5a86'], ['#2c3f60'], ['#1f2b46']] };
const SKYAT = { day: [0, 0.34, 0.43, 0.5, 0.55, 0.66, 1], evening: [0, 0.28, 0.42, 0.47, 0.5, 0.56, 0.7, 1], night: [0, 0.3, 0.42, 0.5, 0.56, 0.7, 1] };
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, kind: 'outside', sat: 1.8, tint: true, edge: [BRICK, '#d99a38'] }, add = x => { root.add(x); return x; }, wet = weather(o) !== 'dry', fans = [], carLights = [];
  // ---- the sky: one dome round the roof, redrawn for each light and for rain; stars only at night, the moon is a ball to the north-east
  const skyT = drawTex(1024, 512, () => {});
  const paintSky = (n, isWet) => { const stops = SKY[n] || SKY.day, at = SKYAT[n] || SKYAT.day; skyT.redraw((g, w, h) => {
    const q = g.createLinearGradient(0, 0, 0, h); stops.forEach((c, i) => q.addColorStop(at[i], c[0])); g.fillStyle = q; g.fillRect(0, 0, w, h);
    if (n === 'night') { g.fillStyle = '#e8e6d2'; for (let i = 0; i < 230; i++) { g.globalAlpha = 0.35 + ((i * 37) % 10) / 22; const s = i % 4 === 0 ? 2 : 1, y = i < 60 ? (i * 71.3) % (h * 0.3) : h * 0.32 + (i * 71.3) % (h * 0.15); g.fillRect((i * 137.5) % w, y, s, s); } g.globalAlpha = 1; }
    if (isWet) { g.fillStyle = 'rgba(122,136,150,0.38)'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(220,228,235,0.5)'; g.lineWidth = 1.2;
      for (let i = 0; i < 130; i++) { const x = (i * 97.13) % w, y = (i * 53.7) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 5, y + 22); g.stroke(); } } }); };
  paintSky('day', wet);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(115, 36, 18), mat('#ffffff', { map: skyT, flat: 1, side: THREE.BackSide }));
  dome.position.set(0, 0, 4); dome.userData.nosolid = true; dome.castShadow = false; dome.receiveShadow = false; add(dome);
  const moonG = group(22, 15, -72); add(moonG); const MK = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); MK.ball(2.4, 2.4, 2.4, '#e8e4cc', 0, 0, 0, { solid: false, s: 16, s2: 12 }); MK.build(moonG); moonG.visible = false;
  // ---- our roof: slab and tiles, the low walls. The far wall is 0.45 m high with the middle broken out: stepped ends, fallen stones
  const fl = add(floorSheet(11.4, 9.8, tiles('#3d5478', '#354c6e', '#00000030', 2), 0, 5.8, [9.5, 8])); fl.position.y = 0.005;
  const S = new Kit({ line: 0.8 });
  S.box(11.4, 0.32, 9.8, '#5a687c', 0, -0.16, 5.75, { sh: '#46536a' });
  const wallRun = (cx, cz, len, alongX) => { // one straight low wall, 0.45 m to the top of its cap, brick courses on both faces
    if (alongX) { S.box(len, 0.39, 0.28, BRICK, cx, 0.195, cz, { sh: '#8a4028' }).box(len + 0.04, 0.06, 0.38, BRICK2, cx, 0.42, cz, { solid: false });
      for (const y of [0.13, 0.26]) S.box(len, 0.018, 0.012, '#8a4028', cx, y, cz + 0.146, { solid: false, line: 0.4 }).box(len, 0.018, 0.012, '#8a4028', cx, y, cz - 0.146, { solid: false, line: 0.4 }); }
    else { S.box(0.28, 0.39, len, BRICK, cx, 0.195, cz, { sh: '#8a4028' }).box(0.38, 0.06, len + 0.04, BRICK2, cx, 0.42, cz, { solid: false });
      for (const y of [0.13, 0.26]) S.box(0.012, 0.018, len, '#8a4028', cx + 0.146, y, cz, { solid: false, line: 0.4 }).box(0.012, 0.018, len, '#8a4028', cx - 0.146, y, cz, { solid: false, line: 0.4 }); } };
  wallRun(-3.16, 1.05, 5.08, true); wallRun(3.16, 1.05, 5.08, true); // the far edge, from -5.7 to -0.62 and from 0.62 to 5.7: the gap between is the broken stone
  for (const s of [-1, 1]) { // the jagged broken ends stepping down to the gap, and the side walls
    S.box(0.16, 0.22, 0.28, BRICK, s * 0.55, 0.11, 1.05, { sh: '#8a4028' }).box(0.16, 0.1, 0.28, BRICK, s * 0.4, 0.05, 1.05, { sh: '#8a4028' });
    wallRun(s * 5.55, 5.85, 9.5, false); }
  S.box(0.34, 0.11, 0.2, BRICK, -0.38, 0.06, 1.42, { ry: 0.5, solid: false }).box(0.26, 0.09, 0.17, BRICK2, 0.52, 0.05, 1.5, { ry: -0.4, solid: false }); // fallen stones inside the gap
  // the stair house at the back right (east): brick walls, a door hole in the south wall, a flat roof with vent and antenna
  S.box(2.3, 2.55, 0.12, BRICK, 4.25, 1.275, 1.36).box(0.12, 2.55, 2.1, BRICK, 3.16, 1.275, 2.35, { lit: true }).box(0.12, 2.55, 2.1, BRICK, 5.34, 1.275, 2.35);
  S.box(0.75, 2.55, 0.12, BRICK, 3.475, 1.275, 3.4).box(0.75, 2.55, 0.12, BRICK, 5.025, 1.275, 3.4).box(0.8, 0.5, 0.12, BRICK, 4.25, 2.3, 3.4);
  S.box(2.06, 2.4, 0.05, '#241e1a', 4.25, 1.2, 1.55, { solid: false, line: 0 }).box(2.06, 0.04, 1.86, '#3a3230', 4.25, 0.02, 2.35, { solid: false });
  S.box(2.54, 0.12, 2.34, '#7e6a5a', 4.25, 2.61, 2.35).cyl(0.16, 0.19, 0.5, '#8a94a2', 3.6, 2.92, 1.8, { s: 12 }).cyl(0.24, 0.24, 0.06, '#71879c', 3.6, 3.2, 1.8, { s: 12, solid: false });
  S.rod([5.0, 2.67, 1.7], [5.0, 4.1, 1.7], 0.02, '#3a3f48', { solid: false }).rod([4.82, 3.9, 1.7], [5.18, 3.9, 1.7], 0.012, '#3a3f48', { solid: false }).rod([5.0, 3.55, 1.52], [5.0, 3.55, 1.88], 0.012, '#3a3f48', { solid: false });
  // the roof hatch in the open south-east, the crates beside the west air unit
  S.box(0.9, 0.35, 0.9, '#7a8a9a', 2.95, 0.175, 8.35, { sh: '#5f7182' }).box(0.8, 0.03, 0.78, '#22262c', 2.95, 0.355, 8.35, { solid: false, line: 0 });
  S.box(0.62, 0.55, 0.62, '#9a6c40', -3.8, 0.275, 4.3, { sh: '#7a5330' }).box(0.45, 0.45, 0.45, '#8f6a48', -3.05, 0.225, 4.55, { ry: 0.4, sh: '#715232' });
  for (const [x, z] of [[-4.07, 4.03], [-3.53, 4.03], [-4.07, 4.57], [-3.53, 4.57]]) S.box(0.07, 0.57, 0.07, '#5f4126', x, 0.285, z, { solid: false });
  S.box(0.64, 0.06, 0.64, '#5f4126', -3.8, 0.52, 4.3, { solid: false, line: 0.5 });
  // the south pole of the bulb line; the north end hangs on the stair house corner
  S.cyl(0.035, 0.05, 2.7, '#3a3f48', 4.6, 1.35, 8.3, { s: 8 }).cyl(0.22, 0.26, 0.06, '#3a3f48', 4.6, 0.03, 8.3, { s: 10 }).ball(0.06, 0.06, 0.06, '#3a3f48', 4.6, 2.72, 8.3, { solid: false, s: 8, s2: 6 });
  S.box(0.1, 0.16, 0.08, '#3a3f48', 5.05, 2.6, 3.44, { solid: false });
  S.build(root);
  const lidG = group(2.95, 0.37, 7.92); add(lidG); const HD = new Kit({ line: 0.9 }); HD.box(0.9, 0.06, 0.88, '#93a5b8', 0, 0.03, 0.44).rod([-0.18, 0.09, 0.72], [0.18, 0.09, 0.72], 0.018, '#5a6a7c', { solid: false }); HD.build(lidG);
  const sd = door({ w: 0.8, h: 2.05, col: '#5f7a8a', frame: '#3a3a40' }); sd.root.position.set(4.25, 0, 3.4); add(sd.root);
  const beaconG = group(5.0, 4.18, 1.7); add(beaconG); const BC = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); BC.ball(0.055, 0.055, 0.055, '#ff5a4a', 0, 0, 0, { solid: false, s: 8, s2: 6 }); BC.build(beaconG);
  // the water tank on legs at the back left (west), with its ladder and pipe
  const tankG = group(-4.55, 0, 2.45); add(tankG); const TK = new Kit({ line: 0.8 });
  for (const [x, z] of [[-0.75, -0.75], [0.75, -0.75], [-0.75, 0.75], [0.75, 0.75]]) TK.box(0.09, 1.7, 0.09, '#6e4a34', x, 0.85, z);
  TK.rod([-0.75, 0.2, 0.75], [0.75, 1.45, 0.75], 0.025, '#6e4a34', { solid: false }).rod([0.75, 0.2, 0.75], [-0.75, 1.45, 0.75], 0.025, '#6e4a34', { solid: false });
  TK.rod([0.75, 0.2, -0.75], [0.75, 1.45, 0.75], 0.025, '#6e4a34', { solid: false }).rod([0.75, 0.2, 0.75], [0.75, 1.45, -0.75], 0.025, '#6e4a34', { solid: false });
  TK.box(1.85, 0.09, 1.85, '#8a5f38', 0, 1.74, 0).cyl(0.85, 0.85, 1.35, '#8f5138', 0, 2.46, 0, { s: 18, sh: '#6e3e2a' });
  for (const y of [2.05, 2.85]) TK.cyl(0.87, 0.87, 0.07, '#5e3a2a', 0, y, 0, { s: 18, solid: false });
  TK.lathe([[0.92, 0], [0.55, 0.18], [0.08, 0.38], [0, 0.4]], '#7a4630', 0, 3.13, 0, { s: 18 });
  TK.cyl(0.05, 0.05, 1.7, '#5a5e66', 0.95, 0.85, 0.3, { s: 8, solid: false }).rod([0.95, 1.68, 0.3], [0.6, 1.78, 0.2], 0.045, '#5a5e66', { solid: false });
  TK.rod([-0.35, 0.1, 0.95], [-0.35, 3.05, 0.95], 0.02, '#5a5e66', { solid: false }).rod([0.05, 0.1, 0.95], [0.05, 3.05, 0.95], 0.02, '#5a5e66', { solid: false });
  for (let i = 0; i < 9; i++) TK.rod([-0.35, 0.35 + i * 0.3, 0.95], [0.05, 0.35 + i * 0.3, 0.95], 0.014, '#5a5e66', { solid: false });
  TK.build(tankG);
  // two big air units at the sides, grilles turned inwards: a fan turning on top of each
  const unit = (x, z, ry) => { const g = group(x, 0, z, ry), k = new Kit({ line: 0.8 });
    k.box(1.7, 1.05, 1.1, UNIT, 0, 0.6, 0, { sh: '#5a6c82' }).box(1.78, 0.08, 1.18, '#5a6c82', 0, 1.16, 0, { solid: false });
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) k.box(0.12, 0.16, 0.12, '#4a5568', sx * 0.7, 0.08, sz * 0.42);
    k.box(1.3, 0.62, 0.03, '#5a6a7c', 0, 0.58, 0.565, { solid: false, line: 0.5 }).cyl(0.06, 0.06, 0.7, '#5a6a7c', 0.92, 0.75, 0.3, { s: 8, solid: false });
    for (let i = 0; i < 5; i++) k.box(1.3, 0.025, 0.035, UNIT, 0, 0.36 + i * 0.11, 0.575, { solid: false, line: 0 });
    k.cyl(0.44, 0.44, 0.05, '#3a4654', 0, 1.21, 0, { s: 18, solid: false }); k.build(g);
    const fg = group(0, 1.25, 0); g.add(fg); const fk = new Kit({ line: 0.6 });
    fk.box(0.72, 0.02, 0.11, '#2e3844', 0, 0, 0, { solid: false }).box(0.11, 0.02, 0.72, '#2e3844', 0, 0, 0, { solid: false });
    fk.box(0.62, 0.02, 0.1, '#2e3844', 0, 0, 0, { ry: Math.PI / 4, solid: false }).box(0.62, 0.02, 0.1, '#2e3844', 0, 0, 0, { ry: -Math.PI / 4, solid: false });
    fk.cyl(0.09, 0.09, 0.05, '#5a6a7c', 0, 0.01, 0, { s: 10, solid: false }); fk.build(fg); fans.push(fg); add(g); };
  unit(-4.75, 5.0, Math.PI / 2); unit(4.65, 6.3, -Math.PI / 2);
  // the string of warm bulbs down the east side, from the stair house corner to the pole, swaying a little (update)
  const stringG = group(4.82, 2.65, 5.9); add(stringG);
  const SK = new Kit({ line: 0.4, cast: false }); const BK = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
  const A = [0.23, 0.03, -2.45], B = [-0.22, 0.03, 2.4], P = t => [A[0] + (B[0] - A[0]) * t, 0.03 - 1.2 * t * (1 - t), A[2] + (B[2] - A[2]) * t];
  for (let i = 0; i < 8; i++) SK.rod(P(i / 8), P((i + 1) / 8), 0.008, '#2c2c30', { solid: false, s: 4 });
  for (let i = 1; i < 8; i++) { const [x, y, z] = P(i / 8); SK.cyl(0.018, 0.018, 0.05, '#2c2c30', x, y - 0.03, z, { s: 6, solid: false }); BK.ball(0.045, 0.06, 0.045, '#ffdf9a', x, y - 0.11, z, { s: 8, s2: 6, solid: false }); }
  SK.build(stringG); BK.build(stringG);
  // ---- our own house falling away below the edge: three floors of windows on the north face, more round the sides, down to the street
  const H = new Kit({ line: 0.7 }), DW = new Kit({ line: 0, cast: false, nosolid: true }), GW = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
  H.box(11.4, -STREET, 9.7, '#86705f', 0, STREET / 2, 5.75, { sh: '#6a584c' }).box(11.5, 0.8, 9.8, '#4a3f3a', 0, STREET + 0.4, 5.75, { solid: false });
  const winN = (x, y, seed) => { const lit = ((seed * 3) % 4) < 1; H.box(0.95, 1.35, 0.06, '#d8cfbd', x, y, 0.89, { solid: false, line: 0.6 }).box(1.05, 0.07, 0.12, '#d8cfbd', x, y - 0.72, 0.87, { solid: false, line: 0.6 });
    (lit ? GW : DW).box(0.8, 1.2, 0.03, lit ? '#e4bf7a' : '#33415c', x, y, 0.865, { solid: false }); };
  for (let f = 0; f < 3; f++) for (let i = 0; i < 7; i++) winN(-4.9 + i * 1.63, -2.0 - f * 3, f * 7 + i);
  for (const s of [-1, 1]) for (let f = 0; f < 3; f++) for (let i = 0; i < 4; i++) { const z = 2.4 + i * 2.1, y = -2.0 - f * 3, lit = ((i * 5 + f * 3 + (s > 0 ? 1 : 0)) % 4) < 1;
    H.box(0.06, 1.35, 0.95, '#d8cfbd', s * 5.72, y, z, { solid: false, line: 0.6 }); (lit ? GW : DW).box(0.03, 1.2, 0.8, lit ? '#e4bf7a' : '#33415c', s * 5.74, y, z, { solid: false }); }
  for (const y of [-3.4, -6.4]) H.box(11.44, 0.14, 0.06, '#d8cfbd', 0, y, 0.89, { solid: false, line: 0.5 });
  // ---- the city far below, seen from above: flat roofs in three depths (and a far fourth), streets between them as lines
  const gd = add(floorSheet(240, 110, tiles('#46536e', '#404e66', '#00000020', 2), 0, 3, [48, 22])); gd.position.y = STREET;
  const ST = new Kit({ line: 0, cast: false });
  for (const z of [-2.6, -14, -24.5, -34.8]) ST.box(190, 0.06, 3.4, '#242c40', 0, STREET + 0.03, z, { solid: false });
  for (const x of [-5.2, 5.2, -16, 16]) ST.box(3.2, 0.06, 110, '#242c40', x, STREET + 0.03, -20, { solid: false });
  for (const x of [-7.8, 7.8]) ST.box(3, 0.06, 64, '#242c40', x, STREET + 0.03, -6, { solid: false });
  for (const z of [-2.6, -14, -24.5, -34.8]) for (let x = -36; x <= 36; x += 3) ST.box(1.4, 0.07, 0.18, '#c9c2a8', x, STREET + 0.045, z, { solid: false, line: 0 });
  ST.build(root);
  const CB = new Kit({ line: 0.7 });
  const block = (x, z, w, d, top, col, seed) => {
    CB.box(w, top - STREET, d, col, x, (top + STREET) / 2, z, { sh: dark(col, 0.85) }).box(w + 0.25, 0.18, d + 0.25, '#7d8ea8', x, top + 0.09, z, { solid: false });
    CB.box(w * 0.24, 0.8, d * 0.3, dark(col, 0.9), x - w * 0.22, top + 0.58, z - d * 0.14, { solid: false });
    if (seed % 2) CB.cyl(0.45, 0.45, 0.95, dark(col, 0.88), x + w * 0.27, top + 0.65, z - d * 0.18, { s: 10, solid: false });
    const wins = (face) => { for (let y = top - 1.1; y > STREET + 1.1; y -= 1.5) { const row = Math.round((top - y) * 2);
      if (face === 's') for (let wx = x - w / 2 + 0.85; wx < x + w / 2 - 0.5; wx += 1.15) { const lit = ((wx * 7 + row * 3 + seed * 5) % 5) < 2; (lit ? GW : DW).box(0.55, 0.75, 0.04, lit ? '#f2c46a' : '#2e3a52', wx, y, z + d / 2 + 0.03, { solid: false }); }
      else { const fx = face === 'w' ? x - w / 2 - 0.03 : x + w / 2 + 0.03; for (let wz = z - d / 2 + 0.95; wz < z + d / 2 - 0.6; wz += 1.3) { const lit = ((wz * 7 + row * 3 + seed * 5) % 5) < 2; (lit ? GW : DW).box(0.04, 0.75, 0.55, lit ? '#f2c46a' : '#2e3a52', fx, y, wz, { solid: false }); } } } };
    wins('s'); wins('w'); wins('e'); };
  block(-11, -7.5, 6, 6, -1.6, '#5f708f', 1); block(0, -8, 6, 7, -2.2, '#576a8a', 2); block(11, -7.5, 6, 6, -1.5, '#5f708f', 3);
  block(-12.5, -19.5, 7, 7, -3.4, '#556582', 4); block(0, -19.5, 7, 7, -4.0, '#4f5f7c', 5); block(12.5, -19.5, 7, 7, -3.2, '#556582', 6);
  block(-1, -29, 9, 8, -5.6, '#4b5a78', 8);
  block(-17, -41, 11, 9, -7.4, '#42506c', 10); block(-5, -41, 11, 9, -7.8, '#3e4c66', 11); block(17, -41, 11, 9, -7.0, '#42506c', 12);
  block(-13, 4.5, 6, 9, -2.6, '#5a6a88', 13); block(13, 4.5, 6, 9, -2.2, '#5a6a88', 14);
  // three slim towers only, all at the sides, never behind the talking spots in the middle
  const tower = (x, z, w, top, seed) => {
    CB.box(w, top - STREET, w, '#46587a', x, (top + STREET) / 2, z, { sh: dark('#46587a', 0.85) }).box(w + 0.3, 0.25, w + 0.3, '#5f7296', x, top + 0.12, z, { solid: false });
    CB.rod([x, top + 0.25, z], [x, top + 1.5, z], 0.03, '#2e3844', { solid: false });
    GW.ball(0.1, 0.1, 0.1, '#ff5a4a', x, top + 1.58, z, { solid: false, s: 8, s2: 6 });
    for (let y = top - 1.1; y > STREET + 1.1; y -= 1.35) { const row = Math.round((top - y) * 2);
      for (const dx of [-w * 0.28, 0, w * 0.28]) { const lit = ((dx * 7 + row * 3 + seed * 5) % 4) < 2; (lit ? GW : DW).box(0.62, 0.85, 0.04, lit ? '#f2c46a' : '#2c3a54', x + dx, y, z + w / 2 + 0.03, { solid: false }); }
      for (const s of [-1, 1]) { const lit = ((s * 3 + row * 5 + seed) % 4) < 2; (lit ? GW : DW).box(0.04, 0.85, 0.62, lit ? '#f2c46a' : '#2c3a54', x + s * (w / 2 + 0.03), y, z, { solid: false }); } } };
  tower(-15, -29, 3.2, 5.0, 21); tower(15, -29, 3.2, 4.2, 22); tower(34, -46, 3.4, 6.0, 23);
  CB.build(root); H.build(root); DW.build(root); const glowWin = GW.build(root);
  // tiny lights crawling along the streets far below: cars on the near street, in the gaps of the first rows, and far off
  const cars = [];
  const streetCar = (col, x0, z0, x1, z1, speed, ph) => { const c = car({ col }), g = c.root, len = Math.hypot(x1 - x0, z1 - z0);
    g.rotation.y = Math.atan2(-(z1 - z0), x1 - x0); add(g);
    const LG = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
    for (const s of [-0.55, 0.55]) LG.box(0.06, 0.14, 0.3, '#ffe9b0', 2.03, 0.72, s, { solid: false }).box(0.06, 0.13, 0.3, '#e05a4a', -2.03, 0.75, s, { solid: false });
    const lg = LG.build(g); carLights.push(lg);
    cars.push({ g, x0, z0, x1, z1, len, speed, ph }); };
  streetCar(CAR_COLS[0], -28, -2.0, 28, -2.0, 7, 4); streetCar(CAR_COLS[1], 28, -3.4, -28, -3.4, 6, 38);
  streetCar(CAR_COLS[2], 5.9, -1.5, 5.9, -46, 6, 8); streetCar(CAR_COLS[0], 4.5, -46, 4.5, -1.5, 5.5, 30); streetCar(CAR_COLS[1], -5.9, -1.5, -5.9, -20, 6.5, 50); streetCar(CAR_COLS[2], -4.5, -20, -4.5, -1.5, 6, 22);
  streetCar(CAR_COLS[2], -25, -13.2, 25, -13.2, 7, 18); streetCar(CAR_COLS[1], 25, -14.8, -25, -14.8, 6.5, 40); streetCar(CAR_COLS[0], 25, -35.5, -25, -35.5, 6, 14);
  const carsAt = t => { for (const c of cars) { const u = (((c.ph + c.speed * t) % c.len) + c.len) % c.len, f = u / c.len;
    c.g.position.set(c.x0 + (c.x1 - c.x0) * f, STREET + 0.02, c.z0 + (c.z1 - c.z0) * f); } };
  // rain: streaks in the air and puddles on the roof, only in wet weather
  const rt = drawTex(256, 512, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(225,232,240,0.55)'; g.lineWidth = 1.5; for (let i = 0; i < 90; i++) { const x = (i * 83.7) % w, y = (i * 151.3) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 3, y + 26); g.stroke(); } }, { repeat: 1 });
  const rain = [2.5, 5.5, 8.5].map((z, i) => { const m = flat(14, 7, rt, 0, 3.5, z, { transparent: true, glow: 0.5, order: 3 }); m.material.uniforms.uTile.value.set(8 + i * 3, 2); m.visible = wet; return add(m); });
  const puddles = group(); add(puddles);
  for (const [x, z, a, b] of [[-0.6, 7.4, 2.2, 1.1], [2.2, 6.2, 1.6, 0.9], [-3.4, 7.8, 1.4, 0.8]]) puddles.add(stain(a, b, '#b8c6d0', x, 0.012, z, { rx: -Math.PI / 2 })); puddles.visible = wet;
  add(stain(1.2, 0.7, '#39424f', 1.4, 0.006, 3.4, { rx: -Math.PI / 2, rz: 0.3 }));
  K.spots = { edge: { x: 0, z: 1.65, yaw: 0, what: 'parapet' }, edge2: { x: 1.0, z: 1.65, yaw: -0.35, what: 'parapet' },
    talk: { x: -1.35, z: 4.6, yaw: 0.25, what: '' }, unit: { x: 3.3, z: 5.2, yaw: 1.25, what: 'air unit' },
    stair: { x: 3.6, z: 4.15, yaw: 0.25, what: 'stair door' }, crate: { x: -3.8, z: 5.02, yaw: 0.12, what: 'crate', seat: [-3.8, 0.56, 4.3] } };
  // front stands a little higher and looks slightly down past the edge; left and right stand out past the corners, a little higher
  // again, and look along the edge: the outer wall of our own house falls away below the parapet with its rows of windows to the street
  K.views = { front: { p: [0, 3.3, 10.3], look: [0, 0.9, 0.9], fov: 52 }, left: { p: [-8.5, 4.6, -3.5], look: [1.5, 0.8, 2.2], fov: 50 }, right: { p: [8.5, 4.6, -3.5], look: [-1.5, 0.8, 2.2], fov: 50 } };
  // before the lens: the dark cap of the near roof edge
  const nearEdge = (k, w, h) => { k.box(w, 0.04, 0.26, '#39424f', 0, -0.02, -0.08); k.box(w, 0.05, 0.3, BRICK2, 0, -0.065, -0.08, { solid: false, line: 0.5 }); k.box(w * 0.94, h, 0.06, '#5a687c', 0, -0.09 - h / 2, -0.07); };
  near(K, 'front', { x: -0.58, top: 0.09, w: 0.4, d: 1.7 }, nearEdge); near(K, 'left', { x: -0.55, top: 0.09, w: 0.4, d: 1.7 }, nearEdge); near(K, 'right', { x: 0.55, top: 0.09, w: 0.4, d: 1.7 }, nearEdge);
  K.see = () => {};
  K.light = n => { const s = n === 'evening' || n === 'night' ? n : 'day'; paintSky(s, wet); glowWin.visible = s !== 'day'; carLights.forEach(g => { g.visible = s !== 'day'; });
    moonG.visible = s === 'night'; puddles.visible = wet; rain.forEach(m => { m.visible = wet; });
    pools(s === 'day' ? [] : [{ kind: 'cone', at: [4.8, 2.5, 5.9], to: [4.2, 0, 5.9], deg: 42, col: '#ffd9a0', gain: s === 'night' ? 1.35 : 1.2 }]);
    return lights(s, { back: { day: '#4488cc', evening: '#c65c36', night: '#4c74ac' }, key: { day: [-0.35, 0.8, 0.55], evening: [-0.72, 0.38, 0.5], night: [0.3, 0.85, 0.45] } }); };
  K.things = { door: { open: k => sd.open(k), at: [4.56, 1.0, 3.48] }, hatch: { open: k => { lidG.rotation.x = -1.05 * k; }, at: [2.95, 0.42, 8.35] } };
  K.put = { unit: [4.65, 1.21, 6.3], crate: [-3.8, 0.56, 4.3] };
  K.walls = { parapet: { x: -0.8, y: 0.3, z: 1.21, yaw: 0 }, stair: { x: 3.5, y: 1.7, z: 3.48, yaw: 0 } };
  K.reset = () => { K.things.door.open(0); K.things.hatch.open(0); fans.forEach(f => { f.rotation.y = 0; }); stringG.position.set(4.82, 2.65, 5.9); stringG.rotation.set(0, 0, 0); beaconG.scale.set(1, 1, 1); carsAt(0); };
  K.update = t => { fans.forEach(f => { f.rotation.y = t * 2.2; }); stringG.position.set(4.82 + 0.025 * Math.sin(t * 0.8), 2.65 + 0.015 * Math.sin(t * 0.9 + 1), 5.9); stringG.rotation.z = 0.012 * Math.sin(t * 0.7);
    const b = (t % 1.6) < 0.9 ? 1 : 0.3; beaconG.scale.set(b, b, b); carsAt(t);
    rain.forEach((m, i) => { m.position.y = 5.5 - ((t * (3 + i * 0.7)) % 5); }); }; // fans turn, bulbs sway in the wind, the beacon blinks, cars crawl: the same t, the same picture
  carsAt(0);
  return K;
}
