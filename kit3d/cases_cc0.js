// What is drawn: one case per movement (6 pictures) and one film of eight in a row. No drawing here, no figure: a local run may load it.
import { DEEDS, INFO } from './deeds_cc0.js';
import { mix, E } from './motion.js';
import data from './moves_cc0.json' with { type: 'json' };
const M = data.moves;
export const GROUPS = {
  go: ['walk', 'walk_formal', 'jog', 'sprint', 'crouch_walk', 'carry', 'push'],
  stand: ['stand', 'talk', 'fold_arms', 'no', 'yes', 'lantern', 'torch'],
  chair: ['sit_down', 'sit', 'sit_talk', 'stand_up', 'drive', 'phone', 'consume'],
  work: ['pick_up', 'repair', 'plant', 'harvest', 'water', 'chop', 'throw'],
  body: ['jump', 'jump_land', 'roll', 'climb', 'slide', 'crouch_wait', 'dance'],
  hurt: ['hit_chest', 'hit_head', 'knocked_back', 'fall_dead', 'get_up', 'swim', 'tread_water'],
  fight: ['punch', 'jab', 'hook', 'pistol_ready', 'pistol_aim', 'pistol_shoot', 'pistol_reload'],
  rail: ['rail_lean', 'rail_call'] };
export const ORDER = Object.values(GROUPS).flat();
const FAR = { walk: 2.8, walk_formal: 2.8, jog: 10, sprint: 12, crouch_walk: 2.4, carry: 2.8, push: 1.8, swim: 6 };
export const SLOT = 12;
export const FILM = ['walk', 'pick_up', 'carry', 'push', 'sit_down', 'stand_up', 'fall_dead', 'get_up'];
const GO = { walk: 2.0, carry: 2.0, push: 1.2 };

// deeds one after the other, joined as the player joins them
export function chain(list, far) {
  const segs = []; let from = [0, 0], yaw = 0, t = 0, prev = null;
  for (const n of list) {
    const id = 'lib_' + n, d = far[n] || 0, to = [from[0] + Math.sin(yaw) * d, from[1] + Math.cos(yaw) * d];
    const r = DEEDS[id](null, { from, to, yaw, speed: 1, until: Math.max(1, M[id].len), as: INFO[id].from[0] });
    segs.push({ n, t, r, from, yaw, prev, join: prev ? r.join ?? 0.25 : 0 });
    t += r.len; prev = r.pose(r.len); from = r.end.at; yaw = r.end.yaw;
  }
  return { segs, len: t };
}
export function poseAt(c, t) {
  let s = c.segs[0]; for (const x of c.segs) if (t >= x.t - 1e-9) s = x;
  const u = Math.max(0, Math.min(t - s.t, s.r.len)); let P = s.r.pose(u);
  if (s.join && u < s.join) P = mix(s.prev, P, E.io(u / s.join));
  return { P, s, u };
}
export const CASES = ORDER.map(n => ({ n, ...chain([n], FAR) }));
CASES.push({ n: 'film', ...chain(FILM, GO) });
export const LENGTH = CASES.at(-1).len;
// the picture numbers (30 a second)
export function pictures(i) {
  const c = CASES[i], a = i * SLOT, id = 'lib_' + c.n, at = t => Math.round((a + t) * 30);
  if (c.n === 'film') return Array.from({ length: 300 }, (_, k) => at(0) + 2 * k);
  const L = c.len, m = M[id], cyc = m.len;
  let T;
  if (m.kind === 'gait' && !m.water) { const mid = Math.max(0, L / 2 - cyc / 2); T = [0, mid, mid + cyc / 4, mid + cyc / 2, mid + 3 * cyc / 4, L - 0.03]; }
  else if (m.kind === 'once') T = [0, 0.2, 0.4, 0.6, 0.8, 1].map(k => k * (L - 0.02));
  else T = [0, 1, 2, 3, 4, 5].map(k => k / 6 * Math.min(L, m.len));
  return T.map(at);
}
