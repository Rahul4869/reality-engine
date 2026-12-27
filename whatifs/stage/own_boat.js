// own=boat: a small sailing boat on the lake of a park glides in, he stands at its bow and lifts his arm ahead. One row.
import { seg } from './motion.js'; import { sign, kit, hash, unseen } from './daykit.js'; import { sailboat } from './things_film1.js';
const X = 200;
export const make = () => { const b = sailboat({ text: '1 COIN' }); return { boat: { root: b.root, update: t => b.rock(t) },
  sky: sign(40, 20, (g, W, H) => { const q = g.createLinearGradient(0, 0, 0, H); q.addColorStop(0, '#a8dcf4'); q.addColorStop(0.7, '#fff0d0'); q.addColorStop(1, '#fff0d0'); g.fillStyle = q; g.fillRect(0, 0, W, H); g.fillStyle = '#ffffff'; for (const [x, y, r] of [[0.36, 0.42, 0.03], [0.39, 0.4, 0.04], [0.43, 0.42, 0.03], [0.62, 0.34, 0.025], [0.65, 0.33, 0.034]]) { g.beginPath(); g.arc(W * x, H * y, W * r, 0, 7); g.fill(); } }, '#000', '#000', { glow: 0 }),
  shore: kit(k => { k.box(44, 0.5, 3, '#7cb84a', 0, 0.2, -9.5, { sh: '#4f8a3a' }); for (let i = 0; i < 16; i++) { const x = -15 + 2 * i + hash(i, 1), s = 0.8 + 0.5 * hash(i, 2); k.cyl(0.1, 0.13, 1.1, '#7a4a30', x, 0.9, -9.6, { s: 8 }).ball(s, s * 0.95, s * 0.8, ['#5fa83e', '#86c04a', '#e8a838'][i % 3], x, 1.5 + s * 0.7, -9.6, { s: 12, s2: 9 }); } }),
  water: kit(k => k.box(44, 0.1, 22, '#4aa8d0', 0, 0.12, 2, { sh: '#3a7fb0', line: 0 }), { cast: false }),
  waves: kit(k => { for (let i = 0; i < 46; i++) k.box(0.5 + 0.9 * hash(i, 1), 0.012, 0.035, '#d8f2fa', -9 + 18 * hash(i, 2), 0.18, -6 + 9 * hash(i, 3), { line: 0 }); }, { cast: false }),
  bow: kit(k => { for (const s of [-1, 1]) for (let i = 0; i < 4; i++) k.ball(0.16 - 0.025 * i, 0.07, 0.07, '#ffffff', 1.45 - 0.24 * i, 0.2, s * (0.2 + 0.1 * i), { s: 9, s2: 6, line: 0.5 }); }, { cast: false }) }; };
export const pictures = { shore: { file: 'park_day_front', for: 'sky', hide: ['sky', 'shore'], at: [X, -5.2, -8.9], w: 36, n: 3, far: 1 } };
export function scene(c) {
  const k = c.t - c.rowAt, id = c.base.hero ? 'hero' : 'you', B = c.base[id], people = {}, x = X - 0.75 + 0.62 * k, th = { bus: { show: false } };
  for (const [n, at] of [['sky', [X, 6, -16]], ['shore', [X, 0, 0]], ['water', [X, 0, 0]], ['waves', [X - 0.35 * k, 0, 0]], ['bow', [x, 0.03 * Math.sin(k * 9), 0]]]) th[n] = { show: true, at };
  th.boat = { show: true, at: [x, 0, 0], t: k };
  if (B) { const up = seg(k, 0.1, 0.42, 'back'), y = 0.65 + 0.025 * Math.sin(k * 2.1 + 1.2), P = people[id] = { ...c.carry(B, { x: x + 1.24, z: 0.02, y, yaw: 0.62 }), gaze: false, still: 1, face: 'happy', eyes: [x + 3.4, 2.4, 3.2], hp: -0.08 }; for (const h of ['hL', 'hR', 'aL', 'aR', 'sit', 'hipY']) delete P[h]; for (const [f, s] of [['fL', 1], ['fR', -1]]) if (P[f]) P[f] = { ...P[f], p: [x + 1.24 + 0.13 * s * Math.cos(0.62), P[f].p[1], 0.02 - 0.13 * s * Math.sin(0.62)], yaw: 0.62 };
    P.hL = [{ w: up, p: [x + 1.86, y + 1.42, 0.34], dir: [0.88, 0.25, 0.4], nor: [0, -1, 0] }]; P.gL = { curl: [0.9, 0.03, 1.35, 1.4, 1.4], spread: 0.02 }; P.hR = [{ w: 1, p: [x + 1.02, y + 0.98, 0.16], dir: [0.6, -0.3, 0.5], nor: [0.4, 0, -0.9] }]; }
  unseen(c, people); return { people, things: th, camera: { p: [X + 0.55, 1.5, 5.1 - 0.35 * k], look: [X + 0.5, 1.42, 0], fov: 38 }, key: [-0.4, 0.8, 0.6] }; }
