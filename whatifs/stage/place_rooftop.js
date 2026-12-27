// PLACE rooftop: the flat roof of a tall city house, outside. A low brick wall along the far edge in front of a wide city skyline (lower
// rooftops below ours, lit windows at night), a stair house with a metal door at the back right, two big air units with fans that turn, a
// water tank on legs at the back left, a line of warm bulbs between two poles, a crate to sit on. The contract is place_kitchen.js's head.
import * as THREE from 'three'; import { drawTex } from './shapes.js'; import { weather } from './place_kitchen.js';
import { Kit, group, dark, tiles, floorSheet, flat, stain, lights, door } from './stock.js'; import { pools, near } from './law.js';
const BRICK = '#b05838', BRICK2 = '#7e3a26', UNIT = '#6d8098';
// the skyline canvas: sky, far towers, then one calm building band at the height of a head, lit windows low and in the towers
const CITY = {
  day: { sky: ['#5b8ec6', '#a8c8e4'], far: '#7488b0', mass: '#5a74a8', win: '#4c648e', lit: '#e8c88a', low: '#54688c' },
  evening: { sky: ['#56508e', '#c97e56'], far: '#4a4468', mass: '#6470b4', win: '#545a9c', lit: '#f2c46a', low: '#4c4a72' },
  night: { sky: ['#141c3c', '#2c3f6e'], far: '#232c4c', mass: '#5e75a0', win: '#4c6188', lit: '#f2c46a', low: '#2a3454' } };
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, kind: 'outside', sat: 1.8, tint: true, edge: [BRICK, '#d99a38'] }, add = x => { root.add(x); return x; }, wet = weather(o) !== 'dry', fans = [];
  add(floorSheet(11.4, 10.6, tiles('#3d5478', '#354c6e', '#00000030', 2), 0, 5.6, [11.4 / 1.2, 10.6 / 1.2]));
  const S = new Kit({ line: 0.8 });
  // low walls: the far edge and both sides; the front (south) stays open to the camera
  S.box(11.4, 0.55, 0.28, BRICK, 0, 0.275, 1.05, { sh: '#8a4028' }).box(11.5, 0.07, 0.38, BRICK2, 0, 0.585, 1.05, { solid: false });
  for (const s of [-1, 1]) S.box(0.28, 0.55, 9.5, BRICK, s * 5.55, 0.275, 5.8, { sh: '#8a4028' }).box(0.38, 0.07, 9.5, BRICK2, s * 5.55, 0.585, 5.8, { solid: false });
  // the stair house at the back right: brick walls, a door hole in the south wall, a flat roof with vent and antenna
  S.box(2.3, 2.55, 0.12, BRICK, 4.25, 1.275, 1.36).box(0.12, 2.55, 2.1, BRICK, 3.16, 1.275, 2.35, { lit: true }).box(0.12, 2.55, 2.1, BRICK, 5.34, 1.275, 2.35);
  S.box(0.75, 2.55, 0.12, BRICK, 3.475, 1.275, 3.4).box(0.75, 2.55, 0.12, BRICK, 5.025, 1.275, 3.4).box(0.8, 0.5, 0.12, BRICK, 4.25, 2.3, 3.4);
  S.box(2.06, 2.4, 0.05, '#241e1a', 4.25, 1.2, 1.55, { solid: false, line: 0 }).box(2.06, 0.04, 1.86, '#3a3230', 4.25, 0.02, 2.35, { solid: false });
  S.box(2.54, 0.12, 2.34, '#7e6a5a', 4.25, 2.61, 2.35).cyl(0.16, 0.19, 0.5, '#8a94a2', 3.6, 2.92, 1.8, { s: 12 }).cyl(0.24, 0.24, 0.06, '#71879c', 3.6, 3.2, 1.8, { s: 12, solid: false });
  S.rod([5.0, 2.67, 1.7], [5.0, 4.1, 1.7], 0.02, '#3a3f48', { solid: false }).rod([4.82, 3.9, 1.7], [5.18, 3.9, 1.7], 0.012, '#3a3f48', { solid: false }).rod([5.0, 3.55, 1.52], [5.0, 3.55, 1.88], 0.012, '#3a3f48', { solid: false });
  // a vent stack south of the second air unit
  S.cyl(0.09, 0.11, 0.95, '#71879c', -0.55, 0.475, 3.5, { s: 10 }).cyl(0.17, 0.19, 0.06, '#5a6c82', -0.55, 1.06, 3.5, { s: 12, solid: false }).rod([-0.55, 0.95, 3.5], [-0.55, 1.05, 3.5], 0.02, '#5a6c82', { solid: false }).box(0.3, 0.12, 0.3, '#5a6a7c', -0.55, 0.06, 3.5);
  // crates: the one to sit on, and a smaller one beside it
  S.box(0.6, 0.55, 0.6, '#9a6c40', -1.3, 0.275, 5.3, { sh: '#7a5330' }).box(0.45, 0.45, 0.45, '#8f6a48', -2.05, 0.225, 5.15, { ry: 0.4, sh: '#715232' });
  for (const [x, z] of [[-1.57, 5.03], [-1.03, 5.03], [-1.57, 5.57], [-1.03, 5.57]]) S.box(0.07, 0.57, 0.07, '#5f4126', x, 0.285, z, { solid: false });
  S.box(0.62, 0.06, 0.62, '#5f4126', -1.3, 0.52, 5.3, { solid: false, line: 0.5 });
  // the roof hatch in the open south-east area, its lid hinged on the north edge
  S.box(0.9, 0.35, 0.9, '#7a8a9a', 3.4, 0.175, 5.6, { sh: '#5f7182' }).box(0.8, 0.03, 0.78, '#22262c', 3.4, 0.355, 5.6, { solid: false, line: 0 });
  // the string-light poles
  for (const [x, z] of [[-2.45, 4.55], [2.9, 4.7]]) S.cyl(0.035, 0.05, 2.7, '#3a3f48', x, 1.35, z, { s: 8 }).cyl(0.22, 0.26, 0.06, '#3a3f48', x, 0.03, z, { s: 10 }).ball(0.06, 0.06, 0.06, '#3a3f48', x, 2.72, z, { solid: false, s: 8, s2: 6 });
  S.build(root);
  const lidG = group(3.4, 0.37, 5.17); add(lidG); const HD = new Kit({ line: 0.9 }); HD.box(0.9, 0.06, 0.88, '#93a5b8', 0, 0.03, 0.44).rod([-0.18, 0.09, 0.72], [0.18, 0.09, 0.72], 0.018, '#5a6a7c', { solid: false }); HD.build(lidG);
  const sd = door({ w: 0.8, h: 2.05, col: '#5f7a8a', frame: '#3a3a40' }); sd.root.position.set(4.25, 0, 3.4); add(sd.root);
  const beaconG = group(5.0, 4.18, 1.7); add(beaconG); const BC = new Kit({ line: 0, glow: 1, cast: false, nosolid: true }); BC.ball(0.055, 0.055, 0.055, '#ff5a4a', 0, 0, 0, { solid: false, s: 8, s2: 6 }); BC.build(beaconG);
  // the water tank on legs at the back left, with its ladder and pipe
  const tankG = group(-4.4, 0, 2.6); add(tankG); const TK = new Kit({ line: 0.8 });
  for (const [x, z] of [[-0.75, -0.75], [0.75, -0.75], [-0.75, 0.75], [0.75, 0.75]]) TK.box(0.09, 1.7, 0.09, '#6e4a34', x, 0.85, z);
  TK.rod([-0.75, 0.2, 0.75], [0.75, 1.45, 0.75], 0.025, '#6e4a34', { solid: false }).rod([0.75, 0.2, 0.75], [-0.75, 1.45, 0.75], 0.025, '#6e4a34', { solid: false });
  TK.rod([0.75, 0.2, -0.75], [0.75, 1.45, 0.75], 0.025, '#6e4a34', { solid: false }).rod([0.75, 0.2, 0.75], [0.75, 1.45, -0.75], 0.025, '#6e4a34', { solid: false });
  TK.box(1.85, 0.09, 1.85, '#8a5f38', 0, 1.74, 0).cyl(0.85, 0.85, 1.35, '#9a5a3c', 0, 2.46, 0, { s: 18, sh: '#7a4630' });
  for (const y of [2.05, 2.85]) TK.cyl(0.87, 0.87, 0.07, '#5e3a2a', 0, y, 0, { s: 18, solid: false });
  TK.lathe([[0.92, 0], [0.55, 0.18], [0.08, 0.38], [0, 0.4]], '#7a4630', 0, 3.13, 0, { s: 18 });
  TK.cyl(0.05, 0.05, 1.7, '#5a5e66', 0.95, 0.85, 0.3, { s: 8, solid: false }).rod([0.95, 1.68, 0.3], [0.6, 1.78, 0.2], 0.045, '#5a5e66', { solid: false });
  TK.rod([-0.35, 0.1, 0.95], [-0.35, 3.05, 0.95], 0.02, '#5a5e66', { solid: false }).rod([0.05, 0.1, 0.95], [0.05, 3.05, 0.95], 0.02, '#5a5e66', { solid: false });
  for (let i = 0; i < 9; i++) TK.rod([-0.35, 0.35 + i * 0.3, 0.95], [0.05, 0.35 + i * 0.3, 0.95], 0.014, '#5a5e66', { solid: false });
  TK.build(tankG);
  // two big air units: a fan turning on top of each, a grille on the front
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
  unit(-4.7, 4.9, Math.PI / 2); unit(1.9, 2.0, 0);
  // the string of warm bulbs between the poles, swaying a little (update)
  const stringG = group(0.225, 2.66, 4.625); add(stringG);
  const SK = new Kit({ line: 0.4, cast: false }); const BK = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
  const A = [-2.675, 0.04, -0.075], B = [2.675, 0.04, 0.075], P = t => [A[0] + (B[0] - A[0]) * t, 0.04 - 1.52 * t * (1 - t), A[2] + (B[2] - A[2]) * t];
  for (let i = 0; i < 8; i++) SK.rod(P(i / 8), P((i + 1) / 8), 0.008, '#2c2c30', { solid: false, s: 4 });
  for (let i = 1; i < 8; i++) { const [x, y, z] = P(i / 8); SK.cyl(0.018, 0.018, 0.05, '#2c2c30', x, y - 0.03, z, { s: 6, solid: false }); BK.ball(0.045, 0.06, 0.045, '#ffdf9a', x, y - 0.11, z, { s: 8, s2: 6, solid: false }); }
  SK.build(stringG); BK.build(stringG);
  // lower rooftops beyond the edge: their tops and lit south faces lie below our roof
  const CB = new Kit({ line: 0.7 }), DW = new Kit({ line: 0, cast: false, nosolid: true }), GW = new Kit({ line: 0, glow: 1, cast: false, nosolid: true });
  [[-7, -9, 8, 7, -1.6], [4.5, -10, 9, 8, -2.4], [-3, -17, 11, 9, -3.4], [9, -17, 9, 9, -2.2], [-13, -18, 10, 10, -3.0], [0, -26, 14, 10, -4.2]].forEach(([x, z, w, d, top], bi) => {
    CB.box(w, top + 20, d, bi % 2 ? '#46536a' : '#3f4c63', x, (top - 20) / 2, z).box(w + 0.25, 0.18, d + 0.25, '#5a687c', x, top + 0.09, z, { solid: false });
    CB.box(w * 0.25, 0.5, d * 0.3, '#525f74', x - w * 0.2, top + 0.43, z, { solid: false }).cyl(0.4, 0.4, 0.7, '#525f74', x + w * 0.28, top + 0.53, z - d * 0.2, { s: 10, solid: false });
    const zf = z + d / 2; let row = 0;
    for (let y = top - 0.9; y > top - 6.2; y -= 1.15, row++) for (let wx = x - w / 2 + 0.7; wx < x + w / 2 - 0.5; wx += 0.9) {
      if ((wx * 7 + y * 3 + bi) % 4 < 1.2) GW.box(0.42, 0.55, 0.03, '#f2c46a', wx, y, zf + 0.02, { solid: false }); else DW.box(0.42, 0.55, 0.03, '#2c3648', wx, y, zf + 0.02, { solid: false }); } });
  CB.build(root); DW.build(root); const glowWin = GW.build(root);
  // the wide skyline behind: one flat picture, repainted for each light and for rain
  const cityT = drawTex(1024, 512, () => {});
  const paintCity = (n, isWet) => { const C = CITY[n] || CITY.day; cityT.redraw((g, w, h) => {
    const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, C.sky[0]); q.addColorStop(1, C.sky[1]); g.fillStyle = q; g.fillRect(0, 0, w, h);
    if (n === 'night') { g.fillStyle = '#e8e4cc'; for (let i = 0; i < 70; i++) g.fillRect((i * 137.5) % w, (i * 71.3) % (h * 0.38), 1 + i % 2, 1 + i % 2); g.beginPath(); g.arc(w * 0.8, h * 0.16, h * 0.055, 0, 7); g.fill(); }
    for (let i = 0; i < 18; i++) { const x = i * w / 18, bw = w / 18 + 2, top = h * (0.26 + ((i * 37) % 12) * 0.016); g.fillStyle = i % 2 ? C.far : dark(C.far, 0.88); g.fillRect(x, top, bw, h * 0.50 - top);
      for (let yy = top + 8; yy < h * 0.46; yy += 13) for (let xx = x + 6; xx < x + bw - 6; xx += 13) { const on = n !== 'day' && ((xx * 7 + yy * 3 + i) % 5 < 2); g.fillStyle = on ? C.lit : dark(C.mass, 0.82); g.fillRect(xx, yy, 5, 7); } }
    g.fillStyle = C.mass; g.fillRect(0, h * 0.46, w, h * 0.54); // the calm band at the height of a head, deep and high enough for a face picture's ground
    for (let yy = h * 0.475; yy < h * 0.99; yy += 15) for (let xx = 8; xx < w; xx += 21) { const on = n !== 'day' && ((xx * 7 + yy * 3) % 19 < 2); g.fillStyle = on ? C.lit : C.win; g.fillRect(xx, yy, 6, 8); }
    if (isWet) { g.strokeStyle = 'rgba(220,228,235,0.5)'; g.lineWidth = 1.2; for (let i = 0; i < 120; i++) { const x = (i * 97.13) % w, y = (i * 53.7) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 5, y + 22); g.stroke(); } } }); };
  paintCity('day', wet); add(flat(130, 58, cityT, 0, 13, -42));
  for (const s of [-1, 1]) add(flat(96, 58, cityT, s * 56, 13, 4, { ry: -s * Math.PI / 2 })); // the same skyline continues round both sides
  // rain: streaks in the air and puddles on the roof, only in wet weather
  const rt = drawTex(256, 512, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(225,232,240,0.55)'; g.lineWidth = 1.5; for (let i = 0; i < 90; i++) { const x = (i * 83.7) % w, y = (i * 151.3) % h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 3, y + 26); g.stroke(); } }, { repeat: 1 });
  const rain = [2.5, 5.5, 8.5].map((z, i) => { const m = flat(14, 7, rt, 0, 3.5, z, { transparent: true, glow: 0.5, order: 3 }); m.material.uniforms.uTile.value.set(8 + i * 3, 2); m.visible = wet; return add(m); });
  const puddles = group(); add(puddles);
  for (const [x, z, a, b] of [[-0.6, 7.4, 2.2, 1.1], [2.2, 6.2, 1.6, 0.9], [-3.4, 7.8, 1.4, 0.8]]) puddles.add(stain(a, b, '#b8c6d0', x, 0.012, z, { rx: -Math.PI / 2 })); puddles.visible = wet;
  add(stain(1.2, 0.7, '#39424f', 1.4, 0.006, 3.4, { rx: -Math.PI / 2, rz: 0.3 }));
  K.spots = { edge_left: { x: -2.6, z: 1.9, yaw: 0.15, what: 'parapet' }, edge_right: { x: 0.4, z: 1.9, yaw: -0.15, what: 'parapet' },
    unit: { x: -3.1, z: 4.9, yaw: -0.5, what: 'air unit' }, stair: { x: 3.6, z: 4.15, yaw: 0.25, what: 'stair door' },
    crate: { x: -1.3, z: 5.95, yaw: 0.05, what: 'crate', seat: [-1.3, 0.56, 5.3] }, talk: { x: -0.14, z: 5.95, yaw: -1.35, what: '' } };
  K.views = { front: { p: [0, 2.1, 10.2], look: [0, 1.15, 1.2], fov: 52 }, left: { p: [-4.9, 2.0, 9.3], look: [2.4, 1.05, 2.4], fov: 50 }, right: { p: [4.9, 2.0, 9.3], look: [-2.4, 1.05, 2.4], fov: 50 } };
  // before the lens: the dark cap of the near roof edge
  const nearEdge = (k, w, h) => { k.box(w, 0.04, 0.26, '#39424f', 0, -0.02, -0.08); k.box(w, 0.05, 0.3, BRICK2, 0, -0.065, -0.08, { solid: false, line: 0.5 }); k.box(w * 0.94, h, 0.06, '#5a687c', 0, -0.09 - h / 2, -0.07); };
  near(K, 'front', { x: -0.58, top: 0.09, w: 0.4, d: 1.7 }, nearEdge); near(K, 'left', { x: -0.55, top: 0.09, w: 0.4, d: 1.7 }, nearEdge); near(K, 'right', { x: 0.55, top: 0.09, w: 0.4, d: 1.7 }, nearEdge);
  K.see = () => {};
  K.light = n => { const s = n === 'evening' || n === 'night' ? n : 'day'; paintCity(s, wet); glowWin.visible = s !== 'day'; puddles.visible = wet; rain.forEach(m => { m.visible = wet; });
    pools(s === 'day' ? [] : [{ kind: 'cone', at: [0.2, 2.55, 4.6], to: [0.2, 0, 5.3], deg: 42, col: '#ffd9a0', gain: s === 'night' ? 1.4 : 1.25 }]);
    return lights(s, { back: { day: '#7aa6c8', evening: '#6a5a9c', night: '#2c3a66' }, key: { day: [-0.35, 0.8, 0.55], evening: [0.7, 0.42, 0.5], night: [0.3, 0.85, 0.45] } }); };
  K.things = { door: { open: k => sd.open(k), at: [4.56, 1.0, 3.48] }, hatch: { open: k => { lidG.rotation.x = -1.05 * k; }, at: [3.4, 0.42, 5.6] } };
  K.put = { unit: [1.45, 1.21, 2.3], crate: [-1.3, 0.56, 5.3] };
  K.walls = { parapet: { x: -0.8, y: 0.3, z: 1.21, yaw: 0 }, stair: { x: 3.5, y: 1.7, z: 3.48, yaw: 0 } };
  K.reset = () => { K.things.door.open(0); K.things.hatch.open(0); fans.forEach(f => { f.rotation.y = 0; }); stringG.position.set(0.225, 2.66, 4.625); stringG.rotation.set(0, 0, 0); beaconG.scale.set(1, 1, 1); };
  K.update = t => { fans.forEach(f => { f.rotation.y = t * 2.2; }); stringG.position.y = 2.66 + 0.02 * Math.sin(t * 0.9); stringG.rotation.x = 0.01 * Math.sin(t * 0.7 + 1);
    const b = (t % 1.6) < 0.9 ? 1 : 0.3; beaconG.scale.set(b, b, b);
    rain.forEach((m, i) => { m.position.y = 5.5 - ((t * (3 + i * 0.7)) % 5); }); }; // fans turn, bulbs sway, the beacon blinks: the same t, the same picture
  return K;
}
