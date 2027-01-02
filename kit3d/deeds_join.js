// DEEDS, joined: the second part's movements under the paper's names and with the player's measures; the rifle deeds in the same hands as the shot.
import { DEEDS as M } from './deeds_moves2.js';
import { aim, target } from './deeds_ice.js';
import { K } from './motion.js';
const hash = s => { let h = 7; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) % 9973; return h; };
const KIND = { helmet: 'helmet', bag: 'bag', worn_bag: 'bag', belt: 'belt', orange: 'orange', radio: 'radio' };
const put = (r, more) => ({ ...r, pose: r.pose, things: r.things, face: r.face, ...more });
// heights: the player lifts a man to his floor, so here the floor is 0 and what he reaches for is measured from it
const call = (d, more = {}) => (fig, a) => { const fl = a.floor || 0, b = { ...a, y: 0, i: a.i ?? hash(a.name) % 8, name: a.name, ...more }; if (a.thing?.at) b.thing = { ...a.thing, at: [a.thing.at[0], a.thing.at[1] - fl, a.thing.at[2]] }; if (!b.pose0) delete b.pose0; const r = M[d](fig, b), g = a.pose0?.g; return put(r, { join: 0.25, ...(g ? { pose: t => { const P = r.pose(t); return P.g ? P : { ...P, g }; } } : {}) }); };
// where the rope runs, seen from him: on his left or on his right
const ropeSide = a => { const p = a.thing?.at || [a.from[0], 0, 0], x = p[0] - a.from[0], z = p[2] - a.from[1], v = x * Math.cos(a.yaw) - z * Math.sin(a.yaw); return Math.abs(v) < 0.02 ? 1 : -Math.sign(v); };
const scope = (len, up, face) => (fig, a) => { const b = target(a), s = a.speed || 1; return { len: len / s, pose: t => { const u = up(Math.min(t * s, len)); return aim(fig, b, { pitch: 0.03 * u, y: -0.012 * u }, { up: u, yaw: 0.12 * u, lift: [0.03, 0.12, -0.10] }); }, face: t => face(up(Math.min(t * s, len))) }; };
const eye = u => ({ lid: 0.55 + 0.2 * u, lidR: 0.62 + 0.1 * u, pinch: 0.7, angle: 0.7, curve: -0.3 });
const two = d => (fig, a) => { const r = call(d)(fig, { ...a, from: a.frame ? [0, 0] : a.from, yaw: a.frame ? Math.PI : a.yaw }); return { ...r, end: { at: a.frame ? [0, 0] : a.from, yaw: a.frame ? Math.PI : a.yaw, as: a.frame ? 'in_boat' : a.as } }; };
const mine = {
  take_off: (fig, a) => { const k = KIND[a.thing?.is] || 'helmet'; return call(k + '_off')(fig, a); },
  fumble_buckle: call('buckle_fail'), help_buckle: call('buckle_help'),
  pull_rope: (fig, a) => call('pull', { side: ropeSide(a), beats: Math.max(1, Math.min(6, Math.round((a.until ?? 3) / 1.5))) })(fig, a),
  fall_back: (fig, a) => { const r = call('rope_gone', { side: ropeSide(a) })(fig, a), h = r.pose(r.len).hip; return { ...r, join: 0.1, end: { at: [h[0], h[2]], yaw: a.yaw, as: 'sit' } }; },
  // the next round: the bolt open, a hand to it, the bolt closed; the eye stays over the glass the whole time
  load: (fig, a) => { const b = target(a), s = a.speed || 1, L = 1.1; return { len: L / s, pose: t => { t = Math.min(t * s, L); const back = K(t, [[0.16, 0], [0.30, 1, 'out3'], [0.72, 1], [0.86, 0, 'io']]), rot = K(t, [[0.06, 0], [0.17, 1, 'out'], [0.86, 1], [0.97, 0, 'out']]), hand = K(t, [[0, 0], [0.10, 1, 'io'], [1.0, 1], [1.1, 0.4, 'io']]), up = K(t, [[0, 0.4], [0.2, 1, 'io5']]); return aim(fig, b, { rot, back, hand, pitch: -0.03 * back + 0.02 * up, z: 0.016 * back }, { up, yaw: 0.12, lift: [0.0, 0.10, -0.09] }); }, face: () => eye(1) }; },
  eye_off: scope(0.6, t => K(t, [[0.02, 0], [0.5, 1, 'io5']]), eye), eye_on: scope(0.6, t => 1 - K(t, [[0.04, 0], [0.55, 1, 'io5']]), eye),
  shield: two('shield'), shielded: two('shielded'), pull_in: two('pull_in'), pulled_in: two('pulled_in')
};
export const DEEDS = { ...mine }; for (const d of ['hand_over', 'receive', 'hold_sleeve', 'close_buckle', 'tie_belts', 'set_down', 'give_push', 'talk', 'press_radio', 'point', 'laugh']) if (M[d]) DEEDS[d] = call(d);
const same = (say, from, o = {}) => ({ say, from, to: 'same', takes: 1, least: 1, ...o });
export const INFO = { shield: { partner: 'shielded', share: 1 }, pull_in: { partner: 'pulled_in', share: 1, to: 'in_boat' }, shielded: same('is pulled under him', ['in_boat', 'propped', 'lie'], { head: 1, share: 1 }), pulled_in: same('is pulled into the boat', ['propped', 'lie', 'sit'], { head: 1, share: 1 }), receive: same('takes what is given', ['stand', 'kneel'], { target: 'person', takes: 1.1 }), hand_over: { partner: 'receive' }, tie_belts: { head: 1 }, set_down: { head: 1 }, load: { head: 1 }, eye_off: { head: 1 }, eye_on: { head: 1 } };
