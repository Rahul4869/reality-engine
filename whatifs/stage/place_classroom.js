// PLACE classroom: a school classroom seen from behind the pupils. A wide dark green board with chalk lines that say nothing on the back
// wall, the teacher's desk before it, six small desks with chairs in two rows of three, tall windows down the left wall with the day
// falling in as hard shapes, a globe, coat hooks with three small jackets on the right wall and a door at the back right. Warm orange
// over a dark red band; the contract is place_kitchen.js's head.
import * as THREE from 'three'; import { U } from './ink.js'; import { drawTex } from './shapes.js';
import { Kit, group, dark, planks, floorSheet, flat, lights, plant, door, table, chair, lamp, clock, viewTex } from './stock.js'; import { pools } from './law.js';
const WALL = '#c75d22', BAND = '#7e2d1f', CREAM = '#f4ecd8', WOOD = '#c98a44', DARKWOOD = '#8a5a34', RED = '#b9523d';
export function place(o = {}) {
  const root = new THREE.Group(), K = { root, sat: 1.55, edge: ['#c98a44', '#8a5a34'] }, add = x => { root.add(x); return x; }, W = 9, D = 7.4, HH = 3.1;
  add(floorSheet(W + 0.4, D + 0.4, planks('#9c6234', '#8f582c', '#00000038', 8), 0, D / 2, [W / 1.5, D / 1.5]));
  const S = new Kit({ line: 0.8 });
  // the back wall with a doorway hole at its right (x 3.05 to 3.95, up to 2.15)
  S.box(7.55, HH, 0.12, WALL, -0.725, HH / 2, -0.06, { sh: '#a34c1c' }).box(0.55, HH, 0.12, WALL, 4.225, HH / 2, -0.06, { sh: '#a34c1c' }).box(0.9, HH - 2.15, 0.12, WALL, 3.5, (HH + 2.15) / 2, -0.06, { sh: '#a34c1c' });
  S.box(0.12, HH, D + 1.2, dark(WALL, 0.93), W / 2 + 0.06, HH / 2, D / 2 + 0.6, { sh: '#9c481a', line: 0, lit: true });
  // the left wall: a red band below the tall windows (y 0.85 to 2.7), pillars between the three windows
  const wins = [[1.2, 2.45], [3.1, 4.35], [5.0, 6.25]];
  S.box(0.12, 0.85, D, BAND, -W / 2 - 0.06, 0.425, D / 2, { sh: '#632419' }).box(0.12, HH - 2.7, D, WALL, -W / 2 - 0.06, (HH + 2.7) / 2, D / 2, { sh: '#a34c1c' });
  for (const [a, b] of [[0, 1.2], [2.45, 3.1], [4.35, 5.0], [6.25, D]]) S.box(0.12, 1.85, b - a, WALL, -W / 2 - 0.06, 1.775, (a + b) / 2, { sh: '#a34c1c' });
  // the dark red band and its cream line on the back and right walls
  S.box(7.55, 0.85, 0.03, BAND, -0.725, 0.425, 0.012, { solid: false }).box(0.55, 0.85, 0.03, BAND, 4.225, 0.425, 0.012, { solid: false }).box(7.55, 0.06, 0.04, CREAM, -0.725, 0.88, 0.015, { solid: false }).box(0.55, 0.06, 0.04, CREAM, 4.225, 0.88, 0.015, { solid: false });
  S.box(0.03, 0.85, D, BAND, W / 2 - 0.015, 0.425, D / 2, { solid: false, lit: true }).box(0.04, 0.06, D, CREAM, W / 2 - 0.02, 0.88, D / 2, { solid: false, lit: true });
  for (const [a, b] of [[0, 1.2], [2.45, 3.1], [4.35, 5.0], [6.25, D]]) S.box(0.03, 0.06, b - a, CREAM, -W / 2 + 0.015, 0.88, (a + b) / 2, { solid: false, lit: true });
  // the doorway recess and the door in it
  S.box(0.95, 2.15, 0.05, '#1c2438', 3.5, 1.075, -0.55, { solid: false }).box(0.05, 2.15, 0.55, '#5e3a28', 3.03, 1.075, -0.28, { solid: false }).box(0.05, 2.15, 0.55, '#5e3a28', 3.97, 1.075, -0.28, { solid: false });
  const dr = door({ w: 0.9, h: 2.12, col: '#a8452f', frame: CREAM }); dr.root.position.set(3.5, 0, 0); add(dr.root);
  // the wide dark green board: frame, chalk tray, chalk lines with no words (strokes and one circle)
  S.box(4.95, 1.7, 0.08, DARKWOOD, -0.2, 1.82, 0.04).box(4.75, 1.5, 0.05, '#3d8160', -0.2, 1.82, 0.085, { sh: '#31684d' }).box(4.75, 0.05, 0.16, DARKWOOD, -0.2, 1.05, 0.14, { solid: false });
  const chalk = drawTex(640, 200, (g, w, h) => { g.clearRect(0, 0, w, h); g.strokeStyle = 'rgba(242,242,230,0.88)'; g.lineWidth = 3; g.lineCap = 'round';
    for (let r = 0; r < 6; r++) { const y = 28 + r * 28; let x = 24 + (r * 53) % 40; for (let sLine = 0; sLine < 3; sLine++) { const len = 70 + ((r * 97 + sLine * 61) % 130); g.beginPath(); g.moveTo(x, y + (sLine % 2) * 3); g.lineTo(x + len, y); g.stroke(); x += len + 34; if (x > w - 130) break; } }
    g.beginPath(); g.arc(w - 62, 52, 22, 0, Math.PI * 2); g.stroke(); g.beginPath(); g.moveTo(24, 182); g.lineTo(300, 182); g.stroke(); });
  add(flat(4.55, 1.42, chalk, -0.2, 1.82, 0.115, { transparent: true, order: 1 }));
  S.box(0.09, 0.015, 0.015, '#ffffff', -1.8, 1.09, 0.16, { solid: false, line: 0 }).box(0.22, 0.035, 0.06, '#5e3a28', 1.2, 1.095, 0.15, { solid: false });
  // tall windows on the left wall: cream frames, sills, a sky behind; the middle one opens
  const skyT = viewTex('sky', 1024, 384); add(flat(D + 1.6, 2.9, skyT, -W / 2 - 1.15, 1.75, D / 2, { ry: Math.PI / 2 }));
  for (const [a, b] of wins) { const zc = (a + b) / 2, wd = b - a;
    S.box(0.1, 0.07, wd + 0.14, CREAM, -W / 2, 2.735, zc, { solid: false }).box(0.1, 0.07, wd + 0.14, CREAM, -W / 2, 0.895, zc, { solid: false }).box(0.1, 1.91, 0.07, CREAM, -W / 2, 1.815, a - 0.035, { solid: false }).box(0.1, 1.91, 0.07, CREAM, -W / 2, 1.815, b + 0.035, { solid: false }).box(0.26, 0.05, wd + 0.2, CREAM, -W / 2 + 0.1, 0.86, zc, { solid: false }); }
  for (const [a, b] of [wins[0], wins[2]]) { const zc = (a + b) / 2; S.box(0.06, 1.85, 0.05, CREAM, -W / 2, 1.8, zc, { solid: false }).box(0.06, 0.05, b - a, CREAM, -W / 2, 1.8, zc, { solid: false }); }
  const paneG = group(-W / 2, 1.8, wins[1][0] + 0.03); add(paneG); const PK = new Kit({ line: 0.7 });
  PK.box(0.05, 1.85, 0.05, CREAM, 0, 0, 0.03, { solid: false }).box(0.05, 1.85, 0.05, CREAM, 0, 0, 1.19, { solid: false }).box(0.05, 0.05, 1.22, CREAM, 0, 0.9, 0.61, { solid: false }).box(0.05, 0.05, 1.22, CREAM, 0, -0.9, 0.61, { solid: false }).box(0.05, 1.85, 0.045, CREAM, 0, 0, 0.61, { solid: false }).box(0.05, 0.045, 1.22, CREAM, 0, 0, 0.61, { solid: false }); PK.build(paneG);
  S.rod([-W / 2 + 0.22, 2.62, 2.95], [-W / 2 + 0.22, 2.62, 4.5], 0.012, '#3c3a38', { solid: false });
  const curtainG = [3.25, 4.2].map(z => { const g = group(-W / 2 + 0.2, 2.6, z); add(g); const CK = new Kit({ line: 0.6 }); CK.box(0.05, 1.55, 0.36, '#a8452f', 0, -0.78, 0, { sh: '#8a3725', solid: false }); CK.build(g); return g; });
  const sillPlant = plant({ h: 0.45, leaf: '#2f7a5a', pot: '#8a4a2a' }); sillPlant.root.position.set(-W / 2 + 0.12, 0.885, 1.85); add(sillPlant.root);
  // the teacher's desk before the board, its drawer opening, books and an apple on top
  S.box(1.7, 0.06, 0.8, DARKWOOD, -0.6, 0.75, 1.5).box(0.45, 0.7, 0.72, '#6e4526', -1.25, 0.36, 1.5).box(0.08, 0.7, 0.72, '#6e4526', 0.18, 0.36, 1.5).box(1.55, 0.4, 0.04, '#6e4526', -0.6, 0.48, 1.2, { solid: false });
  S.box(0.34, 0.045, 0.26, '#316ea2', -1.05, 0.8, 1.38, { ry: 0.2, solid: false }).box(0.3, 0.04, 0.23, RED, -1.05, 0.845, 1.38, { ry: -0.12, solid: false }).box(0.26, 0.008, 0.19, CREAM, -0.3, 0.785, 1.62, { ry: 0.45, solid: false });
  S.ball(0.045, 0.042, 0.045, '#c23a2e', 0.02, 0.82, 1.42, { s: 10, s2: 8, solid: false }).rod([0.02, 0.86, 1.42], [0.03, 0.905, 1.42], 0.006, '#5e3a28', { solid: false, line: 0 });
  const drawerG = group(-1.25, 0, 1.87); add(drawerG); const DK = new Kit({ line: 0.8 });
  DK.box(0.4, 0.16, 0.4, '#7a4e2c', 0, 0.6, -0.2).box(0.46, 0.22, 0.04, DARKWOOD, 0, 0.6, 0.02).box(0.16, 0.03, 0.03, '#d9b06a', 0, 0.6, 0.055, { solid: false }); DK.build(drawerG);
  // six small desks with chairs, two rows of three, chairs behind the desks facing the board
  const bookCols = ['#316ea2', RED, '#2f8f5a', '#d99a38', '#7a5a9c', '#316ea2'];
  let bi = 0;
  for (const z of [3.15, 4.65]) for (const x of [-2.3, 0, 2.3]) {
    const t = table({ w: 0.98, d: 0.56, h: 0.68, col: WOOD, leg: '#4a3826' }); t.root.position.set(x, 0, z); add(t.root);
    const bk = new Kit({ line: 0.6 }); bk.box(0.34, 0.035, 0.25, bookCols[bi++], x + 0.08, 0.7, z - 0.05, { ry: (bi % 3 - 1) * 0.25, solid: false }); bk.build(root);
    const c = chair({ col: '#8a3725', seat: RED }); c.root.position.set(x, 0, z + 0.62); c.root.rotation.y = Math.PI; add(c.root); }
  // the globe on its stand in the back left corner; it turns slowly
  const globeBase = new Kit({ line: 0.7 }); globeBase.cyl(0.24, 0.28, 0.05, DARKWOOD, -3.55, 0.025, 1.05, { s: 14 }).rod([-3.55, 0.05, 1.05], [-3.55, 0.78, 1.05], 0.025, DARKWOOD, { solid: false }); globeBase.build(root);
  const globeG = group(-3.55, 1.12, 1.05); globeG.rotation.z = 0.41; add(globeG); const GK = new Kit({ line: 0.7 });
  GK.ball(0.34, 0.34, 0.34, '#2f6fb2', 0, 0, 0, { s: 18, s2: 12 }).rod([0, -0.42, 0], [0, 0.42, 0], 0.014, '#8a7a5e', { solid: false, line: 0 });
  for (const [px, py, pz, ry] of [[0.18, 0.16, 0.24, 0.6], [-0.24, 0.1, 0.2, -0.8], [0.05, -0.2, 0.26, 0.2], [-0.1, 0.26, -0.2, 2.4], [0.26, -0.12, -0.16, 1.2]]) GK.ball(0.11, 0.09, 0.045, '#3d8a5a', px, py, pz, { ry, solid: false, s: 8, s2: 6 });
  GK.build(globeG);
  // coat hooks with three small jackets on the right wall
  S.box(0.05, 0.18, 1.9, DARKWOOD, W / 2 - 0.03, 1.55, 2.2, { solid: false });
  const jacketCols = ['#b5432f', '#d99a38', '#316ea2'];
  for (let i = 0; i < 3; i++) { const z = 1.55 + i * 0.65;
    S.rod([W / 2 - 0.05, 1.52, z], [W / 2 - 0.2, 1.46, z], 0.014, '#8a7a5e', { solid: false });
    S.box(0.13, 0.64, 0.42, jacketCols[i], W / 2 - 0.16, 1.13, z, { sh: dark(jacketCols[i], 0.8) }).box(0.11, 0.5, 0.1, dark(jacketCols[i], 0.88), W / 2 - 0.16, 1.18, z - 0.27, { solid: false }).box(0.11, 0.5, 0.1, dark(jacketCols[i], 0.88), W / 2 - 0.16, 1.18, z + 0.27, { solid: false }); }
  S.build(root);
  const ck = K.clock = clock({ r: 0.27, second: true, rim: '#5e3a28', face: CREAM }); ck.root.position.set(-0.2, 2.82, 0.06); add(ck.root);
  K.lamps = [[-1.4, 2.6], [1.2, 4.6]].map(([x, z]) => { const l = lamp({ kind: 'hang', shade: '#8a5a34', len: 0.45 }); l.root.position.set(x, HH, z); return add(l.root); });
  const Cl = new Kit({ line: 0.8, cast: false, flat: 1 }); Cl.box(W + 0.4, 0.1, D + 1.2, '#6e5844', 0, HH + 0.05, D / 2 + 0.6, { solid: false }); Cl.build(root);
  K.inside = [-W / 2, W / 2, 0, HH, 0, D + 0.2];      // the inside box, from its own walls: side and back walls, floor, ceiling; the front is open
  K.spots = { board: { x: -2.05, z: 1.05, yaw: 0, what: 'board' }, teacher: { x: 1.0, z: 1.35, yaw: 0, what: 'teacher desk' },
    middle_l: { x: -0.6, z: 2.5, yaw: Math.PI / 2, what: '' }, middle_r: { x: 0.6, z: 2.5, yaw: -Math.PI / 2, what: '' },
    seat_a: { x: 0, z: 3.77, yaw: Math.PI, what: 'desk', seat: [0, 0.47, 3.77], sit: true }, seat_b: { x: 0, z: 5.27, yaw: Math.PI, what: 'desk', seat: [0, 0.47, 5.27], sit: true } };
  K.views = { front: { p: [0.25, 1.8, 7.35], look: [0, 1.2, 0], fov: 49 }, left: { p: [-3.85, 1.75, 6.8], look: [1.9, 1.15, 0.9], fov: 48 }, right: { p: [3.85, 1.75, 6.8], look: [-1.9, 1.15, 0.9], fov: 48 } };
  K.see = () => {};
  K.light = n => { const s = n === 'day' || n === 'evening' || n === 'night' ? n : 'day'; skyT.set(s);
    if (s === 'day') pools([{ kind: 'shaft', at: [-W / 2 + 0.1, 1.9, 1.85], dir: [0.78, -0.5, 0.22], half: [0.62, 0.9], bar: 0.07, col: '#fff0c8', gain: 1.35 }, { kind: 'shaft', at: [-W / 2 + 0.1, 1.9, 3.75], dir: [0.82, -0.48, 0.1], half: [0.55, 0.8], bar: 0.07, col: '#fff0c8', gain: 1.25 }]);
    else if (s === 'evening') pools([{ kind: 'cone', at: [-1.4, 2.6, 2.6], to: [-1.25, 0, 2.9], deg: 36, col: '#ffd9a0', gain: 1.3 }, { kind: 'cone', at: [1.2, 2.6, 4.6], to: [1.1, 0, 4.8], deg: 36, col: '#ffd9a0', gain: 1.05 }]);
    else pools([{ kind: 'cone', at: [1.2, 2.6, 4.6], to: [1.05, 0, 4.85], deg: 32, col: '#ffdfae', gain: 1.5 }]);
    const r = lights(s, { lamp: [-1.4, 2.45, 2.6, 3.4], back: { day: '#a8c4d8', evening: '#5a4a66', night: '#141a30' }, key: { day: [-0.62, 0.55, 0.42], evening: [0.45, 0.42, 0.62], night: [-0.2, 0.82, 0.5] } });
    const T = { day: ['#fffaf2', '#93a4c8'], evening: ['#ffe3c2', '#8a7cb4'], night: ['#d6def5', '#5f6cae'] }[s]; U.uKeyRoom.value.set(T[0]); U.uShRoom.value.set(T[1]); return r; };
  K.things = { door: { open: k => dr.open(k), at: [3.86, 1.05, 0.08] }, window: { open: k => { paneG.rotation.y = 1.1 * k; }, at: [-W / 2 + 0.12, 1.8, 3.15] },
    drawer: { open: k => { drawerG.position.z = 1.87 + 0.34 * k; }, at: [-1.25, 0.6, 1.95] } };
  K.put = { teacher_desk: [-0.9, 0.79, 1.5], desk: [0, 0.71, 3.15] };
  K.walls = { board_side: { x: -3.5, y: 1.85, z: 0.012, yaw: 0 }, coats: { x: W / 2 - 0.03, y: 1.9, z: 5.4, yaw: -Math.PI / 2 } };
  K.reset = () => { dr.open(0); paneG.rotation.y = 0; drawerG.position.z = 1.87; };
  K.update = t => { const s = 9 * 3600 + 4 * 60 + 30 + Math.floor(t || 0); ck.set(Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60);
    globeG.rotation.y = (t || 0) * 0.25; curtainG.forEach((g, i) => { g.rotation.z = 0.045 * Math.sin((t || 0) * 0.9 + i * 1.7); }); };
  return K;
}
