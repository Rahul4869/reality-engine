// own=last: the last second, on the ground of own_stop.js. Rows: 0 wide, everything stands, his hand is over the post; 1 her face and her hand at the open door; 2 his hand over the post, close; 3 the slap, and the bus swings round him; 4 past the wall and on; 5 she leans out of the door going by; 6 he stands and sees it get small; 7 she again, nearer, laughing.
import * as STOP from './own_stop.js'; import { seg, lerp } from './motion.js'; import { houseFront } from './stock.js'; import { kit, sign, PI, unseen } from './daykit.js';
const F = -2.146714195, Z = 4.393, YAW = PI - 0.056, HIT = 0.24;
export const make = () => ({ ...STOP.make(), wall: kit(k => { k.box(0.5, 2.6, 4.6, '#c8707c', 0, 1.3, 0); for (let r = 0; r < 8; r++) for (let i = 0; i < 5; i++) for (const s of [-1, 1]) k.box(0.03, 0.27, 0.84, (r + i) % 3 ? '#d8828a' : '#b8606e', 0.255 * s, 0.17 + r * 0.32, -1.84 + i * 0.92 + (r % 2) * 0.16, { line: 0.4 }); k.box(0.62, 0.14, 4.7, '#f0d4b8', 0, 2.66, 0); }), leaf: sign(0.3, 0.22, (g, W, H) => { g.fillStyle = '#ffd23c'; g.fillRect(0, 0, W, H); g.fillStyle = '#f0b428'; g.fillRect(0, 0, W, H * 0.07); }), glow0: kit(k => k.ball(0.09, 0.09, 0.05, '#fff2b0', 0, 0, 0), { glow: 1 }) });
// the nose of the bus and where it points, u seconds after the slap: it stands on its nose, swings round him into the road, and rolls on
const road = u => { const a = seg(u, 0, 0.55, 'io'), b = seg(u, 0.35, 1.25, 'io'), go = Math.max(0, u - 0.3); return { x: F + 0.12 * a - 0.55 * a - 7.2 * go - 1.1 * go * go * 0.4, z: Z + 3.0 * a + 0.5 * b, yaw: YAW + 0.34 * a - 0.40 * b }; };
export function scene(c) {
  const R = c.row, r = R >= 8 ? 0 : R, k = c.t - c.rowAt, u = r < 3 ? -1 : r === 3 ? k - HIT : r === 4 ? k + 0.45 : r === 5 ? k + 0.55 : r === 7 ? k + 0.8 : k + 1.7, base = STOP.scene({ ...c, t: 3.9, dur: 4 }), B = road(Math.max(u, 0)), id = c.base.hero ? 'hero' : 'you', cs = Math.cos(B.yaw), sn = Math.sin(B.yaw);
  const pt = (s, h, b) => [B.x - s * cs + b * sn, h, B.z + s * sn + b * cs].map((v, i) => i === 1 ? h : v), at = (P, s, h, b, dy) => c.carry(P, { x: pt(s, h, b)[0], z: pt(s, h, b)[2], y: P.y, yaw: P.yaw + dy });
  const th = { ...base.things, wall: { show: r !== 5 && r !== 7, at: [F - 4.3, 0, Z - 0.8] }, leaf: { show: false }, detail: { ...base.things.detail, show: false }, glow0: { show: false } }, moved = u >= 0, mid = pt(5.2, 0, 0); th.coach = { ...base.things.coach, at: moved ? mid : base.things.coach.at, turn: moved ? [0.05 * Math.sin(u * 9) * Math.exp(-2.5 * u), B.yaw, 0] : base.things.coach.turn }; if (moved) for (const n of ['wing', 'casework', 'terrier', 'fetch', 'china']) th[n] = { ...th[n], show: false };
  const H = { ...base.people[id] }, N0 = base.people.nina, D0 = base.people.driver; let people = { [id]: H, nina: N0, driver: D0 }, camera;
  if (r < 4 && R < 8) { const lift = r < 3 ? 1 : 1 - seg(k, HIT - 0.12, HIT, 'in'); for (const s of 'L') H['h' + s] = H['h' + s].map(a => ({ ...a, p: [a.p[0] - 0.06 * lift, a.p[1] + 0.05 * lift + 0.004 * Math.sin(c.t * 24) * (r < 3), a.p[2] - 0.24 * lift] })); if (r === 2) { H.hL = H.hL.map(a => ({ ...a, p: [a.p[0] - 0.13, a.p[1] - 0.17, a.p[2]] })); } const w = H.hL[0].p; th.leaf = { show: true, at: [w[0] + 0.17, w[1] + 0.06, w[2] + 0.05], turn: [0, 0.1, 0.06 * Math.sin(c.t * 19) * (r < 3)] }; }
  if (moved) { const dy = B.yaw - YAW, s0 = 1.161, b0 = 1.36; people.nina = { ...at(N0, s0, 0.318, b0, dy), face: r === 5 || r === 7 ? 'happy' : 'wide' }; people.driver = at(D0, 0.657, 0.676, 0.643, dy); }
  if (r === 5) { people.nina = { ...people.nina, face: { base: 'happy', tear: 1 }, lean: 0.34 }; H.hy = 0.2; }
  if (r === 7) people.nina = { ...people.nina, face: { base: 'laugh', tear: 1 }, lean: 0.4 };
  if (r >= 4) { const P = people[id] = { ...c.carry(c.base[id], { x: -2.45, z: 3.1, yaw: r === 6 ? -PI / 2 : lerp(1.2, -1.35, seg(u, 0.2, 1.2, 'io')) }), gaze: false, still: 1, face: r === 6 ? 'happy' : 'stunned' }; delete P.hL; delete P.hR; if (r === 6) { const q = c.carry(P, { x: -2.6, z: 5.6, yaw: -0.7 }); q.eyes = [-14, 1.5, 9]; people[id] = q; } }
  if (r === 0) camera = { p: [-2.9, 1.5, 0.35 + 0.22 * k], look: [-3.05, 1.2, 3.5], fov: 62 };   // from the pavement: she in the open door on the left, he in the middle, the wall on the right
  if (r === 1) camera = { p: [N0.x - 1.75, 1.62, N0.z - 1.85 + 0.05 * k], look: [N0.x - 0.05, 1.6, N0.z], fov: 27 };
  if (r === 2) camera = { p: [-1.62, 1.22, 1.35], look: [-1.86, 1.1, 2.7], fov: 36 - 1.2 * k };
  if (r === 3) camera = { p: [-2.9, 1.5, 0.42], look: [-3.05 - 0.7 * seg(k, 0.4, 1.2), 1.25, 3.5], fov: 62 };
  if (r === 4) camera = { p: [-15.2, 1.35, 3.7], look: [-6.0, 1.35, 6.8], fov: 44 };
  if (r === 5) { const q = people.nina; camera = { p: [q.x - 2.0, 1.62, q.z - 1.75], look: [q.x + 0.1, 1.6, q.z], fov: 36 }; }
  if (r === 7) { const q = people.nina; camera = { p: [q.x - 1.7, 1.68, q.z - 1.15], look: [q.x + 0.05, 1.66, q.z], fov: 31 }; }
  if (r === 6) camera = { p: [-1.52, 1.6, 6.0], look: [-9, 1.4, 6.6], fov: 34 };
  if (R === 8) camera = { p: [-3.5 + 0.12 * k, 0.6, 2.5 + 0.08 * k], look: [-2.2, 0.62, 3.6], fov: 40 };   // the inch between the bus and his knee
  if (R === 9) camera = { p: [F - 3.75 + 0.3 * k, 1.45, Z - 0.9], look: [F + 0.2, 1.3, Z - 0.95], fov: 38 };   // from the wall: what it would have had
  if (R === 8) for (const n of ['terrier', 'fetch']) th[n] = { ...th[n], show: false };
  unseen(c, people); return { people, things: th, camera, hide: ['kitchenDoor'], key: [0.5, 0.8, r === 2 ? -0.4 : 0.6] }; }
