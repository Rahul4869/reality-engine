// DEEDS from a free library: Universal Animation Library 1 and 2 (Standard) by Quaternius (quaternius.com), CC0 1.0 (public domain).
// moves_cc0.json holds them laid onto our figure (retarget.py); here they are only put in the world. All names begin with lib_.
// A walk or run goes to a spot and starts and ends standing; a holding move goes on as long as the shot needs; lying is on the back, feet forward.
// chair moves: the seat is about 0.48 m high. swim and tread_water: the spot's height is the water. lib_climb ends 1 m higher: give the next shot its own "at" spot up there.
import data from './moves_cc0.json' with { type: 'json' };
import { place, mix } from './motion.js';

const M = data.moves, W = 63, PI = Math.PI, STAND = 'lib_stand';
const PART = [['h', 3], ['p', 3], ['d', 3], ['n', 3], ['c', 1], ['a', 3], ['f', 4], ['k', 3], ['t', 1]];
const POS = ['hip', 'hL', 'hR', 'aL', 'aR'];
const SHIFT = { lib_sit: 0.28, lib_sit_talk: 0.28, lib_stand_up: 0.28, lib_drive: 0.28, lib_get_up: 0.32 };   // so that the hips are on the spot
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };

const CACHE = {};
const keys = name => CACHE[name] ||= Array.from({ length: M[name].n }, (_, i) => {
  const k = M[name].k, o = i * W, take = (j, n) => k.slice(j, j + n);
  const P = { hip: take(o, 3), qh: take(o + 3, 4), qc: take(o + 7, 4), qn: take(o + 11, 4), shr: [0, 0] };
  let j = o + 15;
  for (const s of 'LR') for (const [p, n] of PART) { P[p + s] = take(j, n); j += n; }
  return P;
});
const move = (P, x, y, z) => { const o = { ...P }; for (const k of POS) o[k] = [P[k][0] + x, P[k][1] + y, P[k][2] + z]; return o; };
const spot = (name, u) => { const m = M[name], f = clamp(u / m.len, 0, 1) * (m.n - 1), i = Math.min(Math.floor(f), m.n - 2); return [i, f - i]; };
const frame = (name, u) => { const [i, f] = spot(name, u), K = keys(name); return move(mix(K[i], K[i + 1], f), 0, 0, SHIFT[name] || 0); };
const way = (name, u) => { const [i, f] = spot(name, u), r = M[name].r; return [0, 1, 2].map(j => r[3 * i + j] + (r[3 * i + 3 + j] - r[3 * i + j]) * f); };
const turned = (at, yaw, x, z) => [at[0] + x * Math.cos(yaw) + z * Math.sin(yaw), at[1] - x * Math.sin(yaw) + z * Math.cos(yaw)];
const put = (P, at, yaw) => place(P, at[0], 0, at[1], yaw);

// a move held or repeated where he is
const hold = name => (fig, a) => {
  const m = M[name], sp = a.speed || 1, len = clamp(a.until ?? 4, 1, 60);
  return { len, pose: t => put(frame(name, ((Math.max(0, t) * sp) % m.len + m.len) % m.len), a.from, a.yaw), end: { at: a.from, yaw: a.yaw, as: m.to } };
};

// a move done one time, with the way it travels
const once = name => (fig, a) => {
  const m = M[name], sp = a.speed || 1, len = m.len / sp;
  const local = u => { const r = way(name, u); return move(frame(name, u), r[0], r[1], r[2]); };
  const last = local(m.len), sh = SHIFT[name] || 0;
  let at = way(name, m.len);
  if (m.to === 'lie') at = [last.hip[0], 0, last.hip[2]];            // the lying stance is where the hips lie
  else if (name === 'lib_sit_down') at = [0, 0, -0.28];             // the chair stance is where he sits
  else at = [at[0], 0, at[2] + (m.to === 'stand' ? sh : 0)];
  return { len, join: m.join, pose: t => put(local(clamp(t * sp, 0, m.len)), a.from, a.yaw), end: { at: turned(a.from, a.yaw, at[0], at[2]), yaw: a.yaw, as: m.to } };
};

// a walk or run to a spot: he starts standing, sets off from a planted foot, keeps the planted foot still and stops standing
const gait = (name, opt = {}) => (fig, a) => {
  const m = M[name], K = keys(name), half = m.len / 2, stride = m.r[3 * (m.n - 1) + 2] / 2, water = !!m.water, sp = a.speed || 1;
  const to = a.to || a.from, dx = to[0] - a.from[0], dz = to[1] - a.from[1], far = Math.hypot(dx, dz), yaw = far >= 0.3 ? Math.atan2(dx, dz) : a.yaw;
  if (opt.short && far >= 0.3 && far < 1.5 * stride) return gait(opt.short)(fig, a);   // too near to run: he walks
  const dyaw = Math.abs(Math.atan2(Math.sin(yaw - a.yaw), Math.cos(yaw - a.yaw))), join = 0.25 + 0.35 * dyaw / PI;
  if (water) {
    const D = far >= 0.3 ? far : 2 * stride, len = D / (m.pace * sp);
    const pose = t => { const s = clamp(t / len, 0, 1); return put(move(frame(name, (s * D / stride * half) % m.len), 0, 0, D * s), a.from, yaw); };
    return { len, join, pose, end: { at: turned(a.from, yaw, 0, D), yaw, as: 'stand' } };
  }
  // the moment in the middle of a step where the feet pass each other
  let u0 = 0;
  for (let i = 0; i < m.n - 1; i++) { const d = K[i].aL[2] - K[i].aR[2], e = K[i + 1].aL[2] - K[i + 1].aR[2]; if (d !== 0 && d * e <= 0) { u0 = (i + d / (d - e)) / (m.n - 1) * m.len; break; } }
  const N = far >= 0.3 ? Math.max(1, Math.round(far / stride)) : 2, U = N * half, u1 = u0 + U;
  const wrap = u => ((u % m.len) + m.len) % m.len;
  const down = u => { const P = frame(name, wrap(u)); return P.aL[1] < P.aR[1] ? 'L' : 'R'; };
  const walked = u => Math.floor(u / m.len) * 2 * stride + way(name, wrap(u))[2];
  const feet = (u, k) => { const P = frame(name, wrap(u)); for (const s of 'LR') P['a' + s] = [P['a' + s][0], P['a' + s][1], P['a' + s][2] * k]; return P; };
  // the standing body whose foot is exactly where the planted foot is
  const rest = (u, k) => {
    const C = feet(u, k), s = down(u), w = s === 'L' ? 'R' : 'L';
    if (opt.keep) {                                                   // what he carries stays in his arms: only the swinging foot comes down
      const R = { ...C }; R['a' + w] = [C['a' + s][0] + (w === 'L' ? 0.19 : -0.19), 0.085, C['a' + s][2]]; R['f' + w] = C['f' + s]; R['t' + w] = [0];
      return [R, 0, 0];
    }
    const S = frame(opt.rest || STAND, 0), ox = C['a' + s][0] - S['a' + s][0], oz = C['a' + s][2] - S['a' + s][2];
    return [move(S, ox, 0, oz), ox, oz];
  };
  let k = 1, R0 = rest(u0, 1), R1 = rest(u1, 1);
  if (far >= 0.3) for (let i = 0; i < 3; i++) { k = clamp((far + R0[2] - R1[2]) / (walked(u1) - walked(u0)), N === 1 ? 0.5 : 0.8, 1.2); R0 = rest(u0, k); R1 = rest(u1, k); }
  const D = k * (walked(u1) - walked(u0)), x0 = -R0[1], z0 = -R0[2];
  const Tr = Math.min(0.4, U), T = U + Tr, Tb = Math.min(opt.slow || 0.35, T / 2), len = T / sp;
  const clock = s => { if (s < Tr) { const q = s / Tr; return u0 + Tr * (q * q * q - q * q * q * q / 2); } if (s > T - Tr) { const q = (T - s) / Tr; return u1 - Tr * (q * q * q - q * q * q * q / 2); } return u0 + Tr / 2 + (s - Tr); };
  const at = (P, u) => move(P, x0, 0, z0 + k * (walked(u) - walked(u0)));
  const pose = t => {
    const s = clamp(t * sp, 0, T), u = clock(s);
    let P = at(feet(u, k), u);
    // the foot that was in the air is lifted on its way down to standing, it does not scrape
    const lift = (w, v) => { const n = down(v) === 'L' ? 'aR' : 'aL'; P[n] = [P[n][0], P[n][1] + 0.16 * w * (1 - w), P[n][2]]; };
    if (s < Tb) { const w = sm(s / Tb); P = mix(at(R0[0], u0), P, w); lift(w, u0); }
    if (s > T - Tb) { const w = sm((s - T + Tb) / Tb); P = mix(P, at(R1[0], u1), w); lift(w, u1); }
    return put(P, a.from, yaw);
  };
  return { len, join, pose, end: { at: turned(a.from, yaw, x0 + R1[1], z0 + D + R1[2]), yaw, as: 'stand' } };
};

const GAIT = { lib_jog: { short: 'lib_walk' }, lib_sprint: { short: 'lib_walk' }, lib_carry: { keep: 1 }, lib_push: { slow: 0.6 }, lib_crouch_walk: { rest: 'lib_crouch_wait' } };
export const DEEDS = {}, INFO = {};
for (const name in M) {
  const m = M[name], is = m.kind;
  DEEDS[name] = is === 'gait' ? gait(name, GAIT[name]) : is === 'hold' ? hold(name) : once(name);
  INFO[name] = { from: [m.from], to: m.to, say: m.say, reach: 0, head: m.head ? 1 : 0, face: '', sound: [] };
  Object.assign(INFO[name], is === 'gait' ? { takes: 0, least: 0.6, target: 'spot', sound: m.water ? [] : [['step', 'each ' + Math.round(m.len * 50) / 100]] } : is === 'hold' ? { takes: 3, least: 1 } : { takes: m.len, least: Math.round(m.len * 70) / 100 });
}
// the chair stances are called 'chair' (the kit's 'sit' is sitting on the ground)
for (const name in INFO) { const I = INFO[name]; I.from = I.from.map(s => s === 'sit' ? 'chair' : s); if (I.to === 'sit') I.to = 'chair'; M[name].from = I.from[0]; M[name].to = I.to; }
export const STANCES = { chair: () => frame('lib_sit', 0) };
