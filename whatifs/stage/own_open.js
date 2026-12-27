// own=open: a jammed street that opens before him like a zip. Rows: 0 he slaps the note, the jam behind him; 1 high behind him, it opens; 2 low, he walks through it.
import { K, seg } from './motion.js'; import { houseFront } from './stock.js'; import { mob, car, aside, hash, PI, sign, kit } from './daykit.js';
const CAR = [], MEN = [], LANES = [4.3, 6.5, 8.7]; for (let i = 0; i < 6; i++) LANES.forEach((z, j) => { if ((i + j) % 7 !== 3) CAR.push([-3.6 + i * 4.5 + 0.7 * hash(i, j), z, (i * 3 + j) % 7, hash(i, j + 5) < 0.5 ? 0 : PI]); });
for (let i = 0; i < 28; i++) MEN.push([-5.4 + i * 0.82 + 0.4 * hash(i, 1), (i % 2 ? 5.42 : 7.6) + 0.16 * hash(i, 2), -PI / 2 + 0.7 * (hash(i, 3) - 0.5), i % 6 === 2 ? 'hold_phone' : 'stand']);
const ROW = 6.5, side = z => z < ROW ? -1 : 1;      // the zip runs down the street, 11 m a second
export const make = () => { const T = { mob: mob({ at: MEN, seed: 5 }), light: kit(k => { k.cyl(0.07, 0.09, 3.2, '#2c2440', 0, 1.6, 0, { s: 10 }).box(0.42, 1.1, 0.34, '#2c2440', 0, 3.3, 0); k.ball(0.13, 0.13, 0.05, '#5a2430', 0, 3.62, 0.17).ball(0.13, 0.13, 0.05, '#6a5024', 0, 3.3, 0.17).ball(0.14, 0.14, 0.06, '#57e07a', 0, 2.98, 0.17); }) };
  CAR.forEach((c, i) => { T['car' + i] = car(c[2]); }); for (let i = 0; i < 6; i++) T['house' + i] = houseFront({ w: 6.4, floors: 2 + i % 2, col: ['#f2c9a0', '#e9a7a0', '#f4e0b0', '#a8d4c4', '#f0b98a', '#e8d0b8'][i], trim: '#fff2d8', glass: '#8cc4ea', roof: '#a8503c', seed: i, real: [] });
  T.page = sign(0.34, 0.26, (g, W, H) => { g.fillStyle = '#ffd23c'; g.fillRect(0, 0, W, H); g.fillStyle = '#241c40'; for (let i = 0; i < 3; i++) g.fillRect(W * 0.12, H * (0.2 + 0.24 * i), W * (i === 2 ? 0.42 : 0.74), H * 0.09); }); return T; };
export function scene(c) {
  const r = c.row, t = c.t, k1 = t - c.rowAt, u = r === 0 ? -1 : r === 1 ? k1 - 0.35 : 99;
  const things = { bus: { show: false } }, tr = x => (x + 6.4) / 11;
  CAR.forEach(([x, z, , yaw], i) => { const s = z < ROW ? -1 : 1, a = aside(u, tr(x)), d = z === ROW ? 2.9 : z < ROW ? 1.3 : 2.7; things['car' + i] = { at: [x + 0.12 * Math.sin(t * 9 + i) * (u < 0 ? 0.12 : 0), 0, z + s * d * a.k], turn: [s * a.tip, yaw, 0] }; });
  for (let i = 0; i < 6; i++) things['house' + i] = c.painted ? { show: false } : { at: [-9 + i * 6.4, 0, 12.6], turn: [0, PI, 0] };
  things.light = { at: [-4.6, 0, 3.3], turn: [0, -PI / 2, 0] };
  things.mob = { at: [0, 0, 0], set: { t, go: (i, h) => { const a = aside(u, tr(h.x)), s = h.z < ROW ? -1 : 1; return { z: h.z + s * (0.5 - (s > 0 ? 0.42 : 0) + 0.3 * hash(i, 8)) * a.k, roll: s * a.tip * 1.6, hidden: r === 2 && h.x > P.x + 0.2 ? 1 : 0, ...(a.k > 0.9 ? { look: [-6 + 1.4 * Math.max(u, 0), 1.5, ROW] } : {}) }; } } };
  const H = c.base.hero, x0 = -8.2; let P, camera;
  if (r === 0) { P = { ...c.carry(H, { x: x0, z: ROW, yaw: -PI / 2 + 0.25 }), face: seg(t, 0.2, 0.4) > 0.5 ? 'sly' : 'angry', gaze: false, hy: 0.1 }; const k = K(t, [[0, 0], [0.35, 0], [0.55, 1, 'in'], [2, 1]]), hand = [x0 - 0.42, 1.22 + 0.3 * (1 - k), ROW - 0.34]; P.hR = [{ w: 1, p: hand, dir: [-0.2, 0.95, 0.2], nor: [-1, 0, 0] }]; P.gR = { curl: [0.4, 0.3, 0.3, 0.3, 0.4], spread: 0.05 };
    things.page = { at: [x0 - 0.47, 1.36 + 0.3 * (1 - k), ROW - 0.34], turn: [0, -PI / 2, 0] }; camera = { p: [x0 - 2.35, 1.5, ROW + 0.55], look: [x0 + 1.2, 1.36, ROW - 0.12], fov: 41 }; }
  else { const w = c.deed('walk', 'hero', { from: { x: x0, z: ROW, yaw: PI / 2 }, to: { x: x0 + 14, z: ROW, yaw: PI / 2 } }), s = r === 1 ? Math.max(0, c.t - c.rowAt - 0.7) : c.t - c.rowAt + 8.6; P = { ...w(s), face: r === 1 ? 'surprised' : 'proud', gaze: false };
    things.page = { show: false }; const k = c.t - c.rowAt; camera = r === 1 ? { p: [x0 - 4.4 + 0.5 * k, 3.5 + 0.35 * k, ROW + 0.35], look: [x0 + 9, 0.6, ROW], fov: 47 } : { p: [P.x + 3.0, 1.2, ROW + 0.42], look: [P.x - 1.4, 1.3, ROW - 0.03], fov: 50 }; }
  return { people: { hero: P }, things, camera, hide: ['kitchenDoor'] }; }
