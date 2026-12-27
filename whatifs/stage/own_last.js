// own=last: the last second, on the ground of own_stop.js. Rows: 0 wide, everything stands, his hand is over the post; 1 her face and her hand at the open door; 2 his hand over the post, close; 3 the slap, and the bus swings round him; 4 past the wall and on; 5 she leans out of the door going by; 6 he stands and sees it get small.
import * as STOP from './own_stop.js'; import { seg, lerp } from './motion.js'; import { houseFront } from './stock.js'; import { kit, PI } from './daykit.js';
const F = -2.146714195, Z = 4.393, YAW = PI - 0.056, HIT = 0.24;
export const make = () => ({ ...STOP.make(), wall: kit(k => { k.box(0.5, 2.6, 4.6, '#c8707c', 0, 1.3, 0); for (let r = 0; r < 8; r++) for (let i = 0; i < 5; i++) k.box(0.03, 0.27, 0.84, (r + i) % 3 ? '#d8828a' : '#b8606e', 0.255, 0.17 + r * 0.32, -1.84 + i * 0.92 + (r % 2) * 0.16, { line: 0.4 }); k.box(0.62, 0.14, 4.7, '#f0d4b8', 0, 2.66, 0); }), glow0: kit(k => k.ball(0.09, 0.09, 0.05, '#fff2b0', 0, 0, 0), { glow: 1 }) });
// the nose of the bus and where it points, u seconds after the slap: it stands on its nose, swings round him into the road, and rolls on
const road = u => { const a = seg(u, 0, 0.55, 'io'), b = seg(u, 0.35, 1.25, 'io'), go = Math.max(0, u - 0.3); return { x: F + 0.12 * a - 0.55 * a - 7.2 * go - 1.1 * go * go * 0.4, z: Z + 2.55 * a + 0.25 * b, yaw: YAW + 0.34 * a - 0.40 * b }; };
export function scene(c) {
  const r = c.row, k = c.t - c.rowAt, u = r < 3 ? -1 : r === 3 ? k - HIT : r === 4 ? k + 0.45 : r === 5 ? k + 0.55 : k + 1.7, base = STOP.scene({ ...c, t: 3.9, dur: 4 }), B = road(Math.max(u, 0)), id = c.base.hero ? 'hero' : 'you', cs = Math.cos(B.yaw), sn = Math.sin(B.yaw);
  const pt = (s, h, b) => [B.x - s * cs + b * sn, h, B.z + s * sn + b * cs].map((v, i) => i === 1 ? h : v), at = (P, s, h, b, dy) => c.carry(P, { x: pt(s, h, b)[0], z: pt(s, h, b)[2], y: P.y, yaw: P.yaw + dy });
  const th = { ...base.things, wall: { at: [F - 4.3, 0, Z + 0.2] }, detail: { ...base.things.detail, show: false }, glow0: { show: false } }, moved = u >= 0, mid = pt(5.2, 0, 0); th.coach = { ...base.things.coach, at: moved ? mid : base.things.coach.at, turn: moved ? [0.05 * Math.sin(u * 9) * Math.exp(-2.5 * u), B.yaw, 0] : base.things.coach.turn }; if (moved) for (const n of ['wing', 'casework', 'terrier', 'fetch', 'china']) th[n] = { ...th[n], show: false };
  const H = { ...base.people[id] }, N0 = base.people.nina, D0 = base.people.driver; let people = { [id]: H, nina: N0, driver: D0 }, camera;
  if (r < 4) { const lift = r < 3 ? 1 : 1 - seg(k, HIT - 0.12, HIT, 'in'); for (const s of 'L') H['h' + s] = H['h' + s].map(a => ({ ...a, p: [a.p[0] - 0.06 * lift, a.p[1] + 0.05 * lift + 0.004 * Math.sin(c.t * 24) * (r < 3), a.p[2] - 0.24 * lift] })); const pg = th.page.at; th.page = { ...th.page, at: [pg[0] - 0.06 * lift, pg[1] + 0.05 * lift, pg[2] - 0.24 * lift] }; }
  if (moved) { const dy = B.yaw - YAW, s0 = 1.161, b0 = 1.36; people.nina = { ...at(N0, s0, 0.318, b0, dy), face: r === 5 ? 'happy' : 'wide' }; people.driver = at(D0, 0.657, 0.676, 0.643, dy); }
  if (r === 5) { people.nina = { ...people.nina, face: { base: 'happy', tear: 1 }, lean: 0.34 }; H.hy = 0.2; }
  if (r >= 4) { const P = people[id] = { ...c.carry(c.base[id], { x: -2.45, z: 3.1, yaw: r === 6 ? -PI / 2 : lerp(1.2, -1.35, seg(u, 0.2, 1.2, 'io')) }), gaze: false, still: 1, face: r === 6 ? 'happy' : 'stunned' }; delete P.hL; delete P.hR; th.page = { ...th.page, at: [-1.95, 1.36, 2.79], turn: [0, 0, 0] }; }
  if (r === 0) camera = { p: [-5.4 + 0.12 * k, 1.35, 9.6], look: [-1.0, 1.25, 3.6], fov: 41 };
  if (r === 1) camera = { p: [N0.x - 1.75, 1.72, N0.z - 0.85 + 0.03 * k], look: [N0.x, 1.68, N0.z], fov: 32 };
  if (r === 2) camera = { p: [-1.55, 1.25, 1.55], look: [-2.0, 1.12, 2.7], fov: 33 - 1.2 * k };
  if (r === 3) camera = { p: [-6.2, 1.5, 10.6], look: [-1.6 - 0.8 * seg(k, 0.3, 1.2), 1.15, 4.2], fov: 46 };
  if (r === 4) camera = { p: [-15.5, 1.3, 9.9], look: [-5.4, 1.35, 5.0], fov: 46 };
  if (r === 5) { const q = people.nina; camera = { p: [q.x - 2.0, 1.62, q.z - 1.75], look: [q.x + 0.1, 1.6, q.z], fov: 36 }; }
  if (r === 6) camera = { p: [0.3, 1.55, 3.0], look: [-6, 1.15, 5.2], fov: 42 };
  return { people, things: th, camera, hide: ['kitchenDoor'], key: [0.5, 0.8, r === 2 ? -0.4 : 0.6] }; }
