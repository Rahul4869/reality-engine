// own=swerve: he jumps before the bus, on the ground of own_stop.js. Rows: 0 he runs out and stands, arms wide; 1 the bus comes on, its lamps on him; 2 it swings away from him, towards the wall; 3 she hangs out of the open door, her hand out to him; 4 his face, and his hand goes for the note; 5 past her shoulder: the wall comes nearer.
import * as STOP from './own_stop.js'; import { seg, lerp } from './motion.js'; import { make as lastMake } from './own_last.js'; import { PI, unseen } from './daykit.js';
const F = -2.146714195, Z = 4.393, YAW = PI - 0.056;
export const make = lastMake;
export function scene(c) {
  const r = c.row, k = c.t - c.rowAt, base = STOP.scene({ ...c, t: 3.9, dur: 4 }), id = c.base.hero ? 'hero' : 'you', people = {}, d = r === 0 ? 24 : r === 1 ? Math.max(3.0, 20 - 6.7 * k) : r === 2 ? 5.4 - 3.0 * k : r === 3 ? 2.3 - 0.8 * k : r === 5 ? 0.9 - 0.7 * k : 1.0 - 0.3 * k, sw = r === 2 ? seg(k, 0.15, 0.9, 'io') : r > 2 ? 1 : 0, B = { x: F + d, z: Z + 1.0 * (r > 1 ? 1 - sw : 1), yaw: YAW - 0.13 * Math.sin(PI * sw) - 0.03 }, cs = Math.cos(B.yaw), sn = Math.sin(B.yaw);
  const pt = (s, h, b) => [B.x - s * cs + b * sn, h, B.z + s * sn + b * cs], at = (P, s, b) => c.carry(P, { x: pt(s, 0, b)[0], z: pt(s, 0, b)[2], y: P.y, yaw: P.yaw + B.yaw - YAW }), th = { ...base.things, wall: { at: [F - 4.3, 0, Z - 0.8] }, glow0: { show: false }, leaf: { show: false }, detail: { ...base.things.detail, show: false } }; for (const n of ['wing', 'casework', 'terrier', 'fetch', 'china', 'page']) th[n] = { ...th[n], show: false };
  th.coach = { ...base.things.coach, at: pt(5.2, 0, 0), turn: [r === 2 ? 0.09 * Math.sin(PI * sw) : 0, B.yaw, 0] }; people.driver = { ...at(base.people.driver, 0.657, 0.643), face: r > 0 ? 'scared' : 'calm' }; people.nina = { ...at(base.people.nina, 1.161, 1.36), face: 'scared' };
  let P, camera; if (r === 0) { P = { ...c.deed('run', id, { from: { x: -4.4, z: 1.6, yaw: 0.9 }, to: { x: F - 0.55, z: Z + 0.3, yaw: 0.9 } })(k), face: 'angry', gaze: false }; camera = { p: [F + 0.0, 0.15, Z + 1.4], look: [P.x, 1.12, P.z], fov: 52 }; }
  else { P = { ...c.carry(c.base[id], { x: F - 0.6, z: r === 4 ? 3.25 : Z + 0.35, yaw: PI / 2 - 0.1 }), face: 'scared', gaze: false, still: 1, lean: -0.06 - 0.1 * (r === 1 ? seg(k, 0.6, 1.4) : 1), aL: { sw: 0.5, out: 1.35, el: 0.15 }, aR: { sw: 0.5, out: 1.35, el: 0.15 } }; delete P.hL; delete P.hR;
    if (r === 1) camera = { p: [F - 3.4, 1.5, Z + 1.35], look: [F + 3, 1.25, Z + 0.4], fov: 44 };
    if (r === 2) { P.hy = -0.5 * sw; camera = { p: [4.6, 1.75, 0.75], look: [F - 1.5, 1.15, Z - 0.2], fov: 50 }; }
    if (r === 3) { const q = people.nina; camera = { p: [q.x - 2.2, 1.55, q.z - 1.35], look: [q.x, 1.62, q.z], fov: 36 }; }
    if (r === 4) { P.aR = { sw: lerp(0.3, 2.3, seg(k, 0.1, 0.4)), out: 0.4, el: 0.4 }; camera = { p: [F + 1.2, 1.55, 4.3], look: [F - 0.55, 1.47, 3.25], fov: 34 }; }
    if (r === 5) { const q = people.nina; camera = { p: [q.x + 2.1, 1.75, q.z - 1.5], look: [q.x - 2.4, 1.35, q.z - 0.5], fov: 44 }; P.hy = -0.4; } }
  people[id] = P; unseen(c, people); return { people, things: th, camera, hide: ['kitchenDoor'] }; }
