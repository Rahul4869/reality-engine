// DEEDS A: twelve movements and their partners, for anybody, anywhere. Everything follows a.from, a.yaw, a.with and a.thing.
// A deed writes the man as body() takes him, in a room of its own (the spot he works from), and places that room in the world.
// Measured only against a stand-in for motion.js written from the job text; the real one was not to hand.
// Assumed: turn, chest and head are [yaw,pitch,roll], each on top of the one before; h is the middle of the hand.
// open_door: a door thing has at = middle of its foot and yaw = the door's yaw; 1.0 wide, handle 1.02 high on his right, it swings away from him.
// carry_in_arms goes 0.8 m straight ahead and sets the other down (the one carried cannot know a.to).
import * as THREE from 'three';
import { body, place as put, K, lerp, eul } from './motion.js';
import { clamp } from './sdf.js';

const PI = Math.PI, sin = Math.sin, cos = Math.cos, hypot = Math.hypot, atan2 = Math.atan2;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], len3 = a => hypot(a[0], a[1], a[2]), unit = a => mul(a, 1 / (len3(a) || 1));
const lv = (a, b, k) => a.map((v, i) => lerp(v, b[i], k)), rot = (q, v) => V(v[0], v[1], v[2]).applyQuaternion(q).toArray();
const sm = (u, t0, t1) => K(u, [[t0, 0], [t1, 1]]), lim = (x, lo, hi) => Math.max(lo, Math.min(hi, x)), wrap = x => atan2(sin(x), cos(x)), S = a => a.speed || 1;

// ---- spots and rooms: a spot is { x, z, yaw, w } (w widens the stance)
const spot = (x, z, yaw = 0, w = 0) => ({ x, z, yaw, w }), HERE = spot(0, 0);
const toRoom = (o, x, z, yaw = 0) => { const dx = x - o.x, dz = z - o.z, c = cos(o.yaw), s = sin(o.yaw); return spot(dx * c - dz * s, dx * s + dz * c, wrap(yaw - o.yaw)); };
const toWorld = (o, p) => { const c = cos(o.yaw), s = sin(o.yaw); return [o.x + p[0] * c + p[2] * s, p[1], o.z - p[0] * s + p[2] * c]; };
const endAt = (o, x, z, yaw = 0, as = 'stand') => { const p = toWorld(o, [x, 0, z]); return { at: [p[0], p[2]], yaw: wrap(o.yaw + yaw), as }; };

// ---- feet: a man who goes from spot A to spot B between t0 and t1, one step after the other, never sliding
const BASE = { l: [0.12, 0.03, 0.16], r: [-0.11, -0.05, -0.2] };
const print = (P, side) => { const b = BASE[side], bx = b[0] + (side === 'l' ? P.w : -P.w), c = cos(P.yaw), s = sin(P.yaw); return [P.x + bx * c + b[1] * s, P.z - bx * s + b[1] * c, P.yaw + b[2]]; };
const between = (A, B, f) => spot(lerp(A.x, B.x, f), lerp(A.z, B.z, f), A.yaw + wrap(B.yaw - A.yaw) * f, lerp(A.w, B.w, f));
const leg = (x, z, fy, y = 0.075, pitch = 0, k) => ({ a: y > 0.0752 ? [x, y, z] : [x, z], yaw: fy, pitch, k: k || [sin(fy), 0, cos(fy)] });
const ankle = l => l.a.length === 3 ? l.a : [l.a[0], 0.075, l.a[1]];
function walk(u, t0, t1, A, B) {
  const far = hypot(B.x - A.x, B.z - A.z) + Math.abs(wrap(B.yaw - A.yaw)) * 0.2 + Math.abs(B.w - A.w) * 2;
  const feet = {}, frac = { l: 0, r: 0 }, lift = { l: 0, r: 0 };
  if (far > 0.015) {
    const n = Math.max(2, 1 + Math.ceil(far / 0.5)), tau = (t1 - t0) / n;
    for (let i = 1; i <= n; i++) {
      const side = i % 2 ? 'r' : 'l', f = Math.min(1, i / (n - 1)), k = clamp((u - t0 - (i - 1) * tau) / tau);
      if (k <= 0) continue;
      lift[side] = k < 1 ? sin(PI * k) * Math.min(0.09, 0.03 + far * 0.1) : 0;
      frac[side] = lerp(frac[side], f, sm(k, 0.12, 0.88));
    }
  } else frac.l = frac.r = 1;
  for (const side of ['l', 'r']) { const p = print(between(A, B, frac[side]), side); feet[side] = leg(p[0], p[1], p[2], 0.075 + lift[side]); }
  const go = clamp((u - t0) / (t1 - t0)), at = between(A, B, far > 0.015 ? go * go * (3 - 2 * go) : 1), pl = print(between(A, B, frac.l), 'l'), pr = print(between(A, B, frac.r), 'r');
  const split = Math.max(0, Math.abs((pl[0] - pr[0]) * sin(at.yaw) + (pl[1] - pr[1]) * cos(at.yaw)) - 0.1);
  let hy = 0.955 - Math.min(0.1, 0.2 * split * split) - 0.2 * at.w;
  for (const [side, k] of [['l', 0.09], ['r', -0.09]]) {
    const p = ankle(feet[side]), out = hypot(p[0] - at.x - k * cos(at.yaw), p[2] - at.z + k * sin(at.yaw));
    hy = Math.min(hy, p[1] + Math.sqrt(Math.max(0.3, 0.884 * 0.884 - out * out)));
  }
  return { ...at, l: feet.l, r: feet.r, hy };
}

// ---- the man
const H = (h, p, d, n, c) => ({ h, p, d, n, c });
const mixHand = (a, b, k) => H(lv(a.h, b.h, k), lv(a.p, b.p, k), lv(a.d, b.d, k), lv(a.n, b.n, k), lerp(a.c, b.c, k));
// hands over time: [[second, hand], ...]
function arm(u, keys) {
  let i = 0;
  while (i < keys.length - 1 && u >= keys[i + 1][0]) i++;
  const a = keys[i], b = keys[i + 1];
  return !b || u <= a[0] ? a[1] : mixHand(a[1], b[1], sm(u, a[0], b[0]));
}
// he is posed as if his walk stood at 0,0 looking along +z (the feet alone are already in the room); land() carries him there
function man(w) {
  const rest = k => H([k * 0.235, w.hy - 0.09, 0.03], [k * 0.35, -0.2, -1], [0, -1, 0.12], [-k, 0, 0], 0.4);
  return { w, hy: w.hy, hip: [0.012, w.hy, 0], turn: [0, 0.02, 0.012], chest: [0, 0.03, -0.012], head: [0, 0.03, 0], L: rest(1), R: rest(-1), l: w.l, r: w.r, shr: [0, 0] };
}
function land(m) {
  if (!m.w) return m;
  const { x, z, yaw } = m.w, c = cos(yaw), s = sin(yaw);
  const dir = (a, b, d) => [a * c + d * s, b, -a * s + d * c], at = (a, b, d) => add([x, 0, z], dir(a, b, d));
  const hand = h => H(at(...h.h), dir(...h.p), dir(...h.d), dir(...h.n), h.c);
  return { ...m, w: null, at, hip: at(...m.hip), turn: [yaw + m.turn[0], m.turn[1], m.turn[2]], L: hand(m.L), R: hand(m.R) };
}
const stood = (u, A = HERE) => man(walk(u, 0, 0.6, A, HERE));
// where his chest, head and hips are, to lay hands on them
function rig(m) {
  const qt = eul(...m.turn), o = add(m.hip, rot(qt, [0, 0.12, 0]));
  const qc = qt.clone().multiply(eul(...m.chest)), neck = add(o, rot(qc, [0, 0.42, 0]));
  const qn = qc.clone().multiply(eul(...m.head));
  return { chest: v => add(o, rot(qc, v)), head: v => add(neck, rot(qn, v)), waist: v => add(m.hip, rot(qt, v)) };
}
// no hand is asked further than the arm goes
function fit(m) {
  const g = rig(m);
  for (const [side, k, i] of [['L', 1, 0], ['R', -1, 1]]) {
    const sh = g.chest([k * 0.18, 0.38 + m.shr[i], 0]), d = sub(m[side].h, sh), l = len3(d);
    if (l > 0.6) m[side] = { ...m[side], h: add(sh, mul(d, 0.6 / l)) };
  }
  return m;
}
const make = m => { const { hip, turn, chest, head, L, R, l, r, shr } = fit(land(m)); return body({ hip, turn, chest, head, L, R, l, r, shr }); };
// T = seconds at normal speed; f(u) = the man at second u, in the room of spot o
// turn = where he stands at the start, if he is alone in this and may have to come far round: he does that first
function deed(a, T, o, f, { end, face, thing, fx, turn } = {}) {
  const s = S(a), far = turn ? Math.abs(turn.yaw) : 0, lag = far > 0.7 ? 0.25 + 0.15 * clamp((far - 0.7) / 2) : 0, first = lag ? { ...turn } : null;
  if (lag) turn.yaw = 0;
  const u = t => lim(t * s - lag, 0, T), at = t => { const v = lim(t * s, 0, T + lag); return v < lag ? man(walk(v, 0, lag, first, turn)) : f(v - lag); };
  const out = { len: (T + lag) / s, pose: t => put(make(at(t)), o.x, 0, o.z, o.yaw) };
  if (end) out.end = end;
  if (face) out.face = t => face(u(t));
  if (thing) out.thing = t => thing(u(t));
  if (fx) out.fx = fx.map(([t, n, k]) => [(t + lag) / s, n, k]);
  return out;
}
const alone = a => spot(a.from[0], a.from[1], a.yaw || 0);
// where a man stands to work on another who is there: `gap` short of him, on the line between them
function short(a, gap) {
  const [x, z] = a.from, yaw = a.yaw || 0;
  const [ox, oz] = a.with && a.with.at ? a.with.at : [x + sin(yaw) * gap, z + cos(yaw) * gap];
  const face = hypot(ox - x, oz - z) > 0.02 ? atan2(ox - x, oz - z) : yaw;
  const o = spot(ox - sin(face) * gap, oz - cos(face) * gap, face);
  return { o, A: toRoom(o, x, z, yaw) };
}
// two who face each other `gap` apart, each reckoning the same middle
function pair(a, gap) {
  const [x, z] = a.from, yaw = a.yaw || 0;
  const [ox, oz] = a.with && a.with.at ? a.with.at : [x + sin(yaw) * gap, z + cos(yaw) * gap];
  const face = hypot(ox - x, oz - z) > 0.02 ? atan2(ox - x, oz - z) : yaw;
  const o = spot((x + ox) / 2 - sin(face) * gap / 2, (z + oz) / 2 - cos(face) * gap / 2, face);
  return { o, A: toRoom(o, x, z, yaw) };
}
// the other one's body, seen from here, when he does what I do
const across = gap => p => [-p[0], p[1], gap - p[2]];

// ---- 1. embrace
function hug(a, lead) {
  const G = 0.30, T = 3.2, { o, A } = pair(a, G), BACK = spot(0, -0.13), there = across(G);
  const f = u => {
    const m = man(u < 2.45 ? walk(u, 0, 0.7, A, HERE) : walk(u, 2.45, 3.1, HERE, BACK));
    const close = K(u, [[0.5, 0], [1.15, 1], [2.2, 1], [2.75, 0]]), press = K(u, [[1.1, 0], [1.4, 1], [1.9, 0.7], [2.2, 0]]);
    m.chest = [0, 0.03 + 0.08 * close + 0.03 * press, -0.012 - 0.04 * close];
    m.head = [0.2 * close, 0.03 + (lead ? 0.08 : 0.2) * close, -0.24 * close];
    m.hip = add(m.hip, [0.025 * close, 0, 0]);
    const g = rig(m), y = m.hip[1];
    const openL = H([0.43, y + 0.37, m.hip[2] + 0.22], [1, -0.4, -0.3], [0.2, 0, 1], [-1, 0, 0], 0.15);
    const openR = H([-0.43, y + 0.19, m.hip[2] + 0.22], [-1, -0.5, -0.3], [-0.2, 0, 1], [1, 0, 0], 0.15);
    const roundL = H([0.35, 1.40, 0.43], [1, -0.1, -0.2], [-0.4, -0.1, 1], [-1, 0, 0], 0.15);
    const roundR = H([-0.34, 1.14, 0.43], [-1, -0.5, -0.2], [0.4, 0, 1], [1, 0, 0], 0.15);
    const pat = lead ? 0.015 * sin(u * 11) * press : 0;
    const backL = H(add(there(g.chest([-0.08, 0.28, -0.135])), [0, pat, 0]), [1, 0.1, -0.2], [-0.95, -0.25, 0], [0, 0, -1], 0.25);
    const backR = H(there(g.chest([0.03, 0.04, -0.13])), [-1, -0.4, -0.2], [0.95, 0.15, 0], [0, 0, -1], 0.25);
    const q = lead ? 0 : 0.08;
    m.L = arm(u, [[0.28 + q, m.L], [0.68 + q, openL], [0.92 + q, roundL], [1.18 + q, backL], [2.15, backL], [2.45, roundL], [2.95, m.L]]);
    m.R = arm(u, [[0.28 + q, m.R], [0.68 + q, openR], [0.92 + q, roundR], [1.18 + q, backR], [2.15, backR], [2.45, roundR], [2.95, m.R]]);
    return m;
  };
  return deed(a, T, o, f, { end: endAt(o, 0, BACK.z), face: u => ({ lid: K(u, [[0, 0.9], [1.0, 0.9], [1.35, 0.08], [2.2, 0.08], [2.7, 0.7]]), raise: 0.15, open: 0.05, pinch: lead ? 0.3 : 0.6, curve: lead ? 0.15 : -0.1, angle: 0.2 }), fx: [[1.3, 'breath', 0.4]] });
}

// ---- 6. kiss
function lips(a, lead) {
  const G = 0.35, T = 2.8, { o, A } = pair(a, G), BACK = spot(0, -0.09), there = across(G);
  const f = u => {
    const m = man(u < 2.25 ? walk(u, 0, 0.65, A, HERE) : walk(u, 2.25, 2.75, HERE, BACK));
    const lean = K(u, [[0.65, 0], [1.15, 1], [1.9, 1], [2.25, 0]]), tilt = K(u, [[0.45, 0], [0.95, 1], [2.0, 1], [2.45, 0]]);
    m.chest = [0, 0.03 + 0.08 * lean, -0.012 * (1 - tilt)];
    m.head = [0, 0.03 - 0.08 * lean, -0.22 * tilt];
    const mouth = rig(m).head([0, 0.09, 0.11]);
    m.hip = add(m.hip, [-mouth[0] * lean, 0, (G / 2 - 0.004 - mouth[2]) * lean]);
    const g = rig(m);
    const L = lead
      ? H(there(g.waist([-0.19, 0.13, 0])), [1, -0.2, -0.5], [-0.15, -0.1, 1], [-1, 0, 0], 0.3)
      : H(there(g.chest([-0.1, 0.22, 0.14])), [1, -0.9, 0], [-0.25, 0.95, 0.15], [0, 0, 1], 0.2);
    const R = lead
      ? H(there(g.head([0.09, 0.085, 0.06])), [-0.5, -1, 0], [0, 0.6, 0.8], [1, 0, 0.2], 0.2)
      : H(there(g.chest([0.1, 0.2, 0.14])), [-1, -0.9, 0], [0.25, 0.95, 0.15], [0, 0, 1], 0.2);
    const via = k => H([k * 0.3, 1.22, 0.24], [k, -0.8, -0.2], [0, 0.5, 1], [-k, 0, 0.3], 0.25);
    m.L = arm(u, [[0.35, m.L], [0.65, via(1)], [1.05, L], [2.0, L], [2.3, via(1)], [2.7, m.L]]);
    m.R = arm(u, [[0.35, m.R], [0.65, via(-1)], [1.05, R], [2.0, R], [2.3, via(-1)], [2.7, m.R]]);
    return m;
  };
  return deed(a, T, o, f, { end: endAt(o, 0, BACK.z), face: u => ({ lid: K(u, [[0, 0.85], [0.75, 0.6], [1.1, 0.04], [1.95, 0.04], [2.4, 0.75]]), raise: 0.2, open: K(u, [[0.9, 0.05], [1.15, 0.14], [1.9, 0.14], [2.2, 0.06]]), wide: 0.85, curve: 0.1, pinch: 0.1 }), fx: [[2.15, 'breath', 0.3]] });
}

// ---- 3. open_door
function door(a) {
  const T = 2.8, [fx, fz] = a.from, th = a.thing && a.thing.at ? a.thing : null, to = a.to || a.from;
  const far = th ? hypot(th.at[0] - fx, th.at[2] - fz) : 0;
  const head = far > 0.1 ? atan2(th.at[0] - fx, th.at[2] - fz) : hypot(to[0] - fx, to[1] - fz) > 0.1 ? atan2(to[0] - fx, to[1] - fz) : a.yaw || 0;
  const o = spot(fx, fz, head), D = far > 0.1 ? far : 0.6, A = toRoom(o, fx, fz, a.yaw || 0);
  const g = toRoom(o, to[0], to[1]), E = g.z > D + 0.3 && g.z < D + 1.3 && Math.abs(g.x) < 0.4 ? spot(g.x, g.z) : spot(0, D + 0.75);
  const P1 = spot(-0.08, D - 0.43), P2 = spot(-0.08, D + 0.1);
  const swing = u => K(u, [[0.75, 0], [1.25, 0.7], [1.75, 1.75]]);
  const handle = q => [0.5 - 0.9 * cos(q) - 0.07 * sin(q), 1.02, D + 0.9 * sin(q) - 0.07 * cos(q)];
  const f = u => {
    const w = u < 0.75 ? walk(u, 0, 0.6, A, P1) : u < 1.3 ? walk(u, 0.75, 1.3, P1, P2) : walk(u, 1.3, 2.65, P2, E);
    const m = man(w), from = u < 0.75 ? P1 : w;
    const at = K(u, [[0.15, 0], [0.55, 1], [1.2, 1], [1.5, 0]]);
    m.chest = [0.12 * at, 0.03 + 0.1 * at, -0.012];
    m.head = [-0.12 * at, 0.03 + 0.2 * at, 0];
    const turned = K(u, [[0.55, 0], [0.72, 1], [1.1, 1], [1.3, 0]]);
    const grip = handle(swing(Math.min(u, 1.2))), seen = toRoom(from, grip[0], grip[2]);
    const hold = H([seen.x, grip[1] - 0.025 * turned, seen.z], [-1, -0.5, -0.4], [0.2, -0.1 - 0.3 * turned, 1], [0.7 * turned, -1 + turned * 0.5, 0], 0.25 + 0.55 * sm(u, 0.45, 0.6));
    const via = H([-0.3, 1.0, 0.28], [-0.7, -0.2, -1], [0, -0.4, 1], [1, -0.2, 0], 0.25);
    m.R = arm(u, [[0.1, m.R], [0.32, via], [0.58, hold], [1.2, hold], [1.65, m.R]]);
    return m;
  };
  const thing = th && (u => {
    const q = swing(u), h = [th.at[0] + 0.5 * cos(head), th.at[2] - 0.5 * sin(head)], dx = th.at[0] - h[0], dz = th.at[2] - h[1];
    return { p: [h[0] + dx * cos(q) + dz * sin(q), th.at[1], h[1] - dx * sin(q) + dz * cos(q)], q: eul((th.yaw || 0) + q, 0, 0).toArray() };
  });
  return deed(a, T, o, f, { turn: A, end: endAt(o, E.x, E.z), thing, face: () => ({ lid: 0.85, raise: 0.1, open: 0.03, pinch: 0.1 }) });
}

// ---- 4. sob_wipe_tears
function sob(a) {
  const T = 3.8, o = alone(a);
  const f = u => {
    const m = stood(u);
    const E = K(u, [[0, 0], [0.4, 1], [1.5, 0.45], [1.9, 1], [2.9, 0.7], [3.4, 0.25], [3.75, 0]]), bow = K(u, [[0, 0], [0.6, 1], [3.0, 1], [3.75, 0]]);
    const j = sin(u * 2 * PI * 3.4) * E;
    m.hip = add(m.hip, [0, -0.008 * Math.max(0, j), 0]);
    m.chest = [0, 0.03 + 0.14 * bow + 0.028 * j, -0.012];
    m.head = [0.05 * sin(u * 2.3) * bow, 0.03 + 0.28 * bow + 0.035 * j, 0.07 * bow];
    m.shr = [0.02 * E + 0.022 * Math.max(0, j), 0.02 * E + 0.022 * Math.max(0, j)];
    const g = rig(m);
    const eye = (x, k) => H(g.head([x, 0.17, 0.125]), [k * 0.6, -1, 0.15], [-k * 0.6, 0.8, -0.1], [k * 0.1, 0, -1], 0.6);
    const via = k => H([k * 0.2, 1.27, 0.3], [k * 0.7, -1, -0.1], [-k * 0.4, 0.8, 0.2], [0, 0, -1], 0.45);
    const nose = H(g.head([-0.02, 0.105, 0.135]), [-0.7, -1, 0.15], [0.9, 0.4, 0], [0, 0, -1], 0.5);
    m.R = arm(u, [[0.35, m.R], [0.7, via(-1)], [1.0, eye(-0.06, -1)], [1.27, eye(-0.012, -1)], [1.52, eye(-0.06, -1)], [1.82, nose], [2.15, nose], [2.5, via(-1)], [2.95, m.R]]);
    m.L = arm(u, [[1.45, m.L], [1.8, via(1)], [2.15, eye(0.012, 1)], [2.42, eye(0.062, 1)], [2.68, eye(0.012, 1)], [2.92, eye(0.062, 1)], [3.2, via(1)], [3.65, m.L]]);
    return m;
  };
  return deed(a, T, o, f, { end: endAt(o, 0, 0), face: u => ({ lid: K(u, [[0, 0.7], [0.4, 0.15], [1.6, 0.25], [1.9, 0.05], [3.0, 0.2], [3.8, 0.6]]), raise: 0.3, angle: 0.5, pinch: 1, open: 0.15 + 0.15 * Math.max(0, sin(u * 2 * PI * 1.7)), wide: 1.15, curve: -0.75 }), fx: [[0.35, 'breath', 0.6], [1.9, 'breath', 0.8], [3.2, 'breath', 0.5]] });
}

// ---- 5. catch_one_hand
function snatch(a) {
  const T = 2.2, [x, z] = a.from, th = a.thing && a.thing.at ? a.thing : null;
  const face = th && hypot(th.at[0] - x, th.at[2] - z) > 0.4 ? atan2(th.at[0] - x, th.at[2] - z) : a.yaw || 0;
  const o = spot(x, z, face), A = toRoom(o, x, z, a.yaw || 0);
  const r0 = th ? toRoom(o, th.at[0], th.at[2]) : null, P0 = th ? [r0.x, th.at[1], r0.z] : [-0.35, 1.7, 1.5];
  const k = P0[0] > 0.15 ? 1 : -1, C = [k * 0.22, lim(P0[1], 1.25, 1.68), 0.44];
  const grip = [-k * 0.25, 0.35, 0.9], tip = mul(unit(grip), 0.06);
  const flight = u => {
    const p = clamp((u - 0.05) / 0.53), w = (1 - p) * sm(u, 0.02, 0.14);
    return add(lv(P0, C, p), [0.07 * sin(u * 31) * w, 0.05 * sin(u * 43) * w, 0]);
  };
  const f = u => {
    const m = man(walk(u, 0, 0.5, A, HERE));
    const reach = K(u, [[0.3, 0], [0.58, 1], [0.95, 1], [1.4, 0.2], [2.2, 0]]);
    m.chest = [-k * 0.2 * reach, 0.03 + 0.05 * reach, -0.012];
    m.shr = k > 0 ? [0.035 * reach, 0] : [0, 0.035 * reach];
    const cocked = H([k * 0.27, 1.28, 0.17], [k, -0.8, -0.3], [-k * 0.2, 0.8, 0.5], [-k * 0.4, 0, 1], 0.15);
    const open = H(sub(C, tip), [k, -0.9, -0.1], grip, [-k, -0.2, 0.2], 0.1), shut = { ...open, c: 0.82 };
    const look = H([k * 0.08, 1.34, 0.34], [k, -0.9, -0.2], [-k * 0.4, 0.6, 0.7], [-k * 0.5, 0.1, -0.85], 0.82);
    const keep = H([k * 0.22, 1.02, 0.27], [k * 0.5, -0.2, -1], [-k * 0.2, -0.2, 1], [-k, 0.2, 0], 0.85);
    const key = k > 0 ? 'L' : 'R';
    m[key] = arm(u, [[0.05, m[key]], [0.34, cocked], [0.58, open], [0.66, shut], [0.92, shut], [1.4, look], [1.75, look], [2.18, keep]]);
    const t = u < 0.62 ? flight(u) : add(m[key].h, mul(unit(m[key].d), 0.06));
    const see = K(u, [[0, 0], [0.2, 1], [1.75, 1], [2.18, 0.2]]), dz = t[2] - 0.08, side = Math.max(0.05, hypot(t[0], dz));
    m.head = [lim(atan2(t[0], Math.max(dz, 0.05)), -0.9, 0.9) * see, 0.03 + lim(atan2(1.66 - t[1], side), -0.5, 0.55) * see, 0];
    return m;
  };
  const thing = th && (u => {
    if (u < 0.58) return { p: toWorld(o, flight(u)), q: eul((th.yaw || 0) + 14 * sm(u, 0.05, 0.58), 0, 0).toArray() };
    const h = fit(land(f(u)))[k > 0 ? 'L' : 'R'];
    return { p: toWorld(o, add(h.h, mul(unit(h.d), 0.06))), q: eul((th.yaw || 0) + 14, 0, 0).toArray() };
  });
  return deed(a, T, o, f, { turn: A, end: endAt(o, 0, 0), thing, face: u => ({ lid: K(u, [[0, 0.8], [0.2, 0.95], [0.8, 0.9], [1.4, 0.65]]), raise: K(u, [[0, 0.1], [0.3, 0.7], [1.0, 0.3], [2.2, 0.15]]), open: K(u, [[0.2, 0.05], [0.5, 0.25], [0.7, 0.05]]), pinch: 0.4, gy: -0.1 }), fx: [[0.6, 'puff', 0.15]] });
}

// ---- 7. carry_in_arms: both reckon the same room, that of the one who carries, standing where he picks up
// a plain two-bone knee, to know where to put an arm under it
function knee(hip, side) {
  const d = sub(ankle(side), hip), l = Math.min(0.879, len3(d)), n = unit(d);
  const x = (0.45 * 0.45 - 0.43 * 0.43 + l * l) / (2 * l), h = Math.sqrt(Math.max(0, 0.45 * 0.45 - x * x));
  const k = side.k, dot = k[0] * n[0] + k[1] * n[1] + k[2] * n[2];
  return add(add(hip, mul(n, x)), mul(unit(sub(k, mul(n, dot))), h));
}
function cradle(a, carrier) {
  const T = 5.4, G = 0.36, W = 0.8, mine = a.from, theirs = a.with && a.with.at, yaw0 = a.yaw || 0;
  const kAt = carrier ? mine : theirs || [mine[0] - sin(yaw0) * G, mine[1] - cos(yaw0) * G];
  const cAt = carrier ? theirs || [mine[0] + sin(yaw0) * G, mine[1] + cos(yaw0) * G] : mine;
  const face = hypot(cAt[0] - kAt[0], cAt[1] - kAt[1]) > 0.02 ? atan2(cAt[0] - kAt[0], cAt[1] - kAt[1]) : yaw0;
  const o = spot(cAt[0] - sin(face) * G, cAt[1] - cos(face) * G, face);
  const kYaw = carrier ? yaw0 : a.with && a.with.yaw != null ? a.with.yaw : face;
  const cYaw = carrier ? (a.with && a.with.yaw != null ? a.with.yaw : face + PI) : yaw0;
  const kA = toRoom(o, kAt[0], kAt[1], kYaw), cA = toRoom(o, cAt[0], cAt[1], cYaw), kB = spot(0, 0, 0, 0.09), cB = spot(0, G, -PI / 2);
  const kWalk = u => u < 2.55 ? walk(u, 0, 0.85, kA, kB) : walk(u, 2.55, 3.85, kB, spot(0, W, 0, 0.09));
  const raise = u => K(u, [[1.7, 0], [2.55, 1], [3.85, 1], [4.6, 0]]);
  const gone = u => u < 2.55 ? 0 : kWalk(u).z;
  // the one carried, in the carrier's room: on the feet when v = 0, lying across both arms when v = 1
  const borne = u => {
    const z = gone(u), v = raise(u), w = walk(u, 0, 0.85, cA, cB);
    w.z += z;
    w.l = { ...w.l, a: add(ankle(w.l), [0, 0, z]) }; w.r = { ...w.r, a: add(ankle(w.r), [0, 0, z]) };
    const m = land(man(w));
    m.hip = lv(m.hip, [-0.06, 1.08, 0.30 + z], v);
    m.turn = [w.yaw, lerp(0.02, -1.1, v), 0.012 * (1 - v)];
    m.chest = [0, lerp(0.03, 0.16, v), 0];
    m.head = [0, lerp(0.03, 0.42, v), 0.24 * v];
    for (const [key, up] of [['l', [-0.55, 0.76, 0.37 + z]], ['r', [-0.58, 0.72, 0.24 + z]]]) {
      const g = w[key].a, h = v * v;
      m[key] = leg(lerp(g[0], up[0], h), lerp(g[2], up[2], h), w[key].yaw, lerp(g[1], up[1], v), 0.6 * v, unit(lv(w[key].k, [-0.4, 1, 0], v)));
    }
    return m;
  };
  const carrying = u => {
    const c = borne(u), v = raise(u), w = kWalk(u), m = land(man(w));
    const low = K(u, [[0.9, 0], [1.6, 1], [1.75, 1], [2.55, 0], [3.9, 0], [4.6, 1], [4.7, 1], [5.3, 0]]);
    m.hip = add(m.hip, [0, -0.40 * low, -0.05 * low + 0.02 * v]);
    m.turn = [w.yaw, 0.02 + 0.14 * low, 0.012];
    m.chest = [0, 0.03 + 0.36 * low - 0.11 * v * (1 - low), -0.012 * (1 - low)];
    m.head = [0.18 * v * (1 - low), 0.03 + 0.05 * low + 0.22 * v, 0];
    for (const key of ['l', 'r']) { const sgn = key === 'l' ? 1 : -1; m[key] = { ...m[key], k: unit([m[key].k[0] + sgn * 0.6 * low, 0, m[key].k[2]]) }; }
    const back = rig(c).chest([0.09, 0.27, -0.12]);
    const under = mul(unit(lv([1, 0, 0], [0.1, -1, 0], v)), 0.07);
    const joint = add(c.hip, rot(eul(...c.turn), [-0.09, 0, 0]));
    const crook = add(add(lv(joint, knee(joint, c.r), 0.8), under), [0, 0, 0.04]);
    const palm = unit(lv([-1, 0, 0], [0, 1, 0], v));
    const hl = H(back, [1, -0.5, -0.4], [-0.35, 0.1, 1], palm, 0.3);
    const hr = H(crook, [-1, -0.4, -0.3], [0.55, 0, 1], palm, 0.35);
    const viaL = H(m.at(0.36, 1.02, 0.28), [1, -0.3, -0.5], [0, -0.3, 1], [-1, 0, 0], 0.25);
    const viaR = H(m.at(-0.36, 0.8, 0.3), [-1, -0.3, -0.5], [0, -0.3, 1], [1, 0, 0], 0.25);
    m.L = arm(u, [[0.8, m.L], [1.15, viaL], [1.6, hl], [4.6, hl], [4.95, viaL], [5.35, m.L]]);
    m.R = arm(u, [[0.8, m.R], [1.15, viaR], [1.6, hr], [4.6, hr], [4.95, viaR], [5.35, m.R]]);
    return m;
  };
  const held = u => {
    const c = borne(u), v = raise(u), z = gone(u);
    // an arm round the neck of the one who carries, wherever that neck is just now
    const neck = H(rig(carrying(u)).chest([-0.07, 0.41, -0.09]), [0.3, 0.1, -1], [-1, 0, -0.2], [0, 0, 1], 0.4);
    const via = H([0.02, 1.38, 0.02 + z], [0.3, 0.3, 1], [-1, 0.1, 0], [0, 0, 1], 0.3);
    const lap = H(rig(c).waist([0.02, 0.15, 0.14]), [1, -0.3, 0.4], unit(lv([-1, -0.2, 0], [0, -0.2, -1], v)), unit(lv([0, 0, 1], [0, -1, 0], v)), 0.35);
    c.R = arm(u, [[0.9, c.R], [1.25, via], [1.65, neck], [4.55, neck], [4.9, via], [5.35, c.R]]);
    c.L = arm(u, [[1.6, c.L], [2.4, lap], [3.9, lap], [4.65, c.L]]);
    return c;
  };
  const end = carrier ? endAt(o, 0, W) : endAt(o, 0, G + W, -PI / 2);
  const look = carrier
    ? u => ({ lid: 0.8, raise: 0.1, open: K(u, [[1.7, 0.05], [2.1, 0.25], [2.6, 0.08]]), pinch: 0.5, curve: -0.15 })
    : u => ({ lid: K(u, [[0, 0.8], [1.8, 0.6], [2.6, 0.15], [3.8, 0.15], [5.0, 0.7]]), raise: 0.2, open: 0.08, pinch: 0.3, curve: -0.2, angle: 0.25 });
  return deed(a, T, o, carrier ? carrying : held, { end, face: look, fx: carrier ? [[1.85, 'breath', 0.7], [4.7, 'breath', 0.5]] : undefined });
}

// ---- 8. kneel_bow_head
function kneel(a) {
  const T = 2.6, o = alone(a);
  const f = u => {
    const m = man({ ...walk(u, 0, 1, HERE, HERE), hy: 0.955 });
    m.hip = [K(u, [[0, 0.012], [0.7, 0]]), K(u, [[0.1, 0.955], [0.72, 0.57], [0.85, 0.57], [1.45, 0.52], [2.3, 0.50]]), K(u, [[0.1, 0], [0.72, -0.09], [1.45, -0.02], [2.3, -0.07]])];
    for (const [key, t0, t1, x] of [['r', 0.08, 0.7, -0.12], ['l', 0.82, 1.42, 0.12]]) {
      const b = BASE[key], k = clamp((u - t0) / (t1 - t0)), h = sm(k, 0.12, 0.88);
      const y = 0.075 + (k > 0 && k < 1 ? 0.09 * sin(PI * k) : 0);
      m[key] = leg(lerp(b[0], x, h), lerp(b[1], -0.43, h), b[2] * (1 - h), y, 1.15 * h, unit([0.06 * Math.sign(x), -0.7 * h, 1 - 0.2 * h]));
    }
    const bow = K(u, [[0.5, 0], [1.2, 0.35], [2.25, 1]]);
    m.turn = [0, 0.02 + 0.18 * bow, 0.012 * (1 - bow)];
    m.chest = [0, 0.03 + 0.26 * bow, 0];
    m.head = [0, 0.03 + 0.6 * bow, 0];
    const thigh = k => H([k * 0.125, 0.37, 0.06], [k, 0.1, -0.5], [-k * 0.25, -0.75, 0.6], [0, -0.45, -0.9], 0.3);
    const via = k => H([k * 0.26, K(u, [[0, 0.86], [0.7, 0.56]]), 0.2], [k * 0.6, 0, -1], [0, -1, 0.3], [-k, 0, 0], 0.35);
    m.L = arm(u, [[0.2, m.L], [0.8, via(1)], [1.6, thigh(1)]]);
    m.R = arm(u, [[0.2, m.R], [0.8, via(-1)], [1.6, thigh(-1)]]);
    return m;
  };
  return deed(a, T, o, f, { end: endAt(o, 0, 0, 0, 'kneel'), face: u => ({ lid: K(u, [[0, 0.8], [1.4, 0.35], [2.2, 0.1]]), raise: 0.05, angle: 0.25, pinch: 0.4, curve: -0.3, open: 0.02, gy: -0.4 }), fx: [[1.5, 'breath', 0.4]] });
}

// ---- 2. cover_mouth: another's if there is another, else his own
function hush(a) {
  const T = 2.2, w = a.with && a.with.at ? a.with : null;
  let o = alone(a), A = HERE, behind = false, G = 0;
  if (w) {
    const their = w.yaw ?? atan2(a.from[0] - w.at[0], a.from[1] - w.at[1]);
    behind = sin(their) * (a.from[0] - w.at[0]) + cos(their) * (a.from[1] - w.at[1]) < 0;
    G = behind ? 0.31 : 0.48;
    const s = behind ? -1 : 1;
    o = spot(w.at[0] + s * sin(their) * G, w.at[1] + s * cos(their) * G, behind ? their : wrap(their + PI));
    A = toRoom(o, a.from[0], a.from[1], a.yaw || 0);
  }
  const f = u => {
    const m = man(walk(u, 0, w ? 0.7 : 0.4, A, HERE));
    const jerk = K(u, [[0, 0], [0.2, 1], [0.6, 0]]), on = K(u, [[0.15, 0], [0.6, 1], [1.75, 1], [2.15, 0]]);
    if (!w) {
      m.chest = [0, 0.03 - 0.08 * jerk + 0.05 * on, -0.012];
      m.head = [0, 0.03 - 0.1 * jerk + 0.08 * on, 0];
      m.shr = [0.035 * on, 0.035 * on];
      const g = rig(m);
      const via = k => H([k * 0.17, 1.3, 0.3], [k * 0.5, -1, 0], [-k * 0.5, 0.8, 0.2], [0, 0, -1], 0.15);
      const mr = H(g.head([-0.025, 0.088, 0.135]), [-0.45, -1, 0.1], [0.85, 0.5, -0.15], [0, 0, -1], 0.15);
      const ml = H(g.head([0.032, 0.075, 0.165]), [0.45, -1, 0.1], [-0.85, 0.5, -0.15], [0, 0, -1], 0.15);
      m.R = arm(u, [[0.02, m.R], [0.36, via(-1)], [0.62, mr], [1.65, mr], [1.9, via(-1)], [2.2, m.R]]);
      m.L = arm(u, [[0.12, m.L], [0.48, via(1)], [0.76, ml], [1.6, ml], [1.88, via(1)], [2.2, m.L]]);
      return m;
    }
    m.chest = [(behind ? 0.1 : 0.14) * on, 0.03 + 0.08 * on, -0.012];
    m.head = [behind ? 0.22 * on : 0, 0.03 + 0.06 * on, behind ? -0.12 * on : 0];
    const mz = behind ? G + 0.153 : G - 0.155;
    const mouth = H([0, 1.585, mz], behind ? [-1, -0.2, -0.2] : [-0.6, -1, 0], behind ? [1, 0.1, 0.1] : [0.95, 0.3, 0], [0, 0, behind ? -1 : 1], 0.2);
    const viaR = H(behind ? [-0.24, 1.62, 0.34] : [-0.2, 1.4, 0.24], [-1, -0.5, -0.2], [0.5, 0.5, 0.7], [0.2, 0, behind ? -0.5 : 1], 0.15);
    const holdL = behind ? H([0.0, 1.31, G + 0.145], [1, -0.4, -0.1], [-1, 0.15, 0], [0, 0, -1], 0.35) : H([0.185, 1.43, G - 0.03], [1, -0.7, 0], [0, 0.3, 1], [-1, 0, 0], 0.5);
    const viaL = H(behind ? [0.3, 1.3, 0.28] : [0.3, 1.25, 0.22], [1, -0.6, -0.3], [-0.2, 0.2, 1], [-1, 0, 0], 0.2);
    m.R = arm(u, [[0.05, m.R], [0.6, viaR], [0.9, mouth], [1.45, mouth], [1.75, viaR], [2.2, m.R]]);
    m.L = arm(u, [[0.12, m.L], [0.65, viaL], [0.95, holdL], [1.45, holdL], [1.75, viaL], [2.2, m.L]]);
    return m;
  };
  return deed(a, T, o, f, { turn: w ? A : undefined, end: endAt(o, 0, 0), face: w ? () => ({ lid: 0.85, raise: -0.3, pinch: 0.7, open: 0.05, curve: -0.2, angle: -0.2 }) : u => ({ lid: K(u, [[0, 0.8], [0.2, 1], [1.7, 0.9], [2.2, 0.75]]), raise: 0.9, open: 0.35, pinch: 0.5, wide: 0.9, curve: -0.4, angle: 0.35 }), fx: [[0.12, 'breath', 0.7]] });
}

// ---- 9. wipe: another's face, or an object
function wipe(a) {
  let T = 2.8;
  const th = a.thing && a.thing.at ? a.thing : null, cloth = !!th && /cloth|rag|kerchief|hanky|towel|napkin|sleeve/i.test(th.name || '');
  const w = a.with && a.with.at ? a.with : null, obj = !w && th && !cloth;
  let o = alone(a), A = HERE, G = 0.46, y = 0, bend = 0, via = null, late = 0, E = 0;
  if (w) {
    const their = w.yaw ?? atan2(a.from[0] - w.at[0], a.from[1] - w.at[1]);
    o = spot(w.at[0] + sin(their) * G, w.at[1] + cos(their) * G, wrap(their + PI));
    A = toRoom(o, a.from[0], a.from[1], a.yaw || 0);
    const dx = a.from[0] - w.at[0], dz = a.from[1] - w.at[1];
    if (sin(their) * dx + cos(their) * dz < 0) {
      const side = cos(their) * dx - sin(their) * dz < 0 ? -1 : 1;
      via = toRoom(o, w.at[0] + side * cos(their) * 0.55, w.at[1] - side * sin(their) * 0.55, wrap(their - side * PI / 2));
      late = 1.15; E = 0.5; T += E;
    }
  } else if (obj) {
    const dx = th.at[0] - a.from[0], dz = th.at[2] - a.from[1], face = hypot(dx, dz) > 0.05 ? atan2(dx, dz) : a.yaw || 0;
    G = 0.4; y = th.at[1];
    o = spot(th.at[0] - sin(face) * G, th.at[2] - cos(face) * G, face);
    A = toRoom(o, a.from[0], a.from[1], a.yaw || 0);
    const gapAt = b => { const p = 0.02 + 0.35 * b, q = p + 0.03 + 0.4 * b; return len3(sub([-0.06, y + 0.03, G], [-0.18, 0.955 - 0.42 * b + 0.12 * cos(p) + 0.38 * cos(q), -0.08 * b + 0.12 * sin(p) + 0.38 * sin(q)])); };
    while (bend < 1.4 && gapAt(bend) > 0.54) bend += 0.05;
  }
  const act = 0.9 + late;
  const f = u => {
    const m = man(!via ? walk(u, 0, 0.7, A, HERE) : u < 0.8 ? walk(u, 0, 0.8, A, via) : walk(u, 0.8, 1.65, via, HERE));
    const on = K(u, [[0.25 + late, 0], [act, 1], [2.2 + E, 1], [2.7 + E, 0]]), rub = sm(u, act, act + 0.15) * (1 - sm(u, 2.0 + E, 2.2 + E)), ph = (u - act) * 2 * PI * 1.6;
    const sx = sin(ph) * rub, sy = (1 - cos(ph)) * 0.5 * rub, b = bend * on;
    const grip = cloth ? 0.55 : 0.75;
    const hands = (key, from, to, R, mid) => { m[key] = u >= from && u <= to ? R : arm(u, [[0.15 + late, m[key]], [0.55 + late, mid], [from, R], [to, R], [2.45 + E, mid], [2.75 + E, m[key]]]); };
    if (w) {
      m.chest = [0.08 * on, 0.03 + 0.05 * on, -0.012];
      m.head = [0.04 * on, 0.03 + 0.06 * on, 0.1 * on];
      const R = H([-0.048 + 0.027 * sx, 1.635 - 0.012 * sy, G - 0.142], [-0.6, -1, 0], [0.25, 0.9, 0.35], [0.2, 0, 1], grip);
      const L = H([0.185, 1.43, G - 0.03], [1, -0.7, 0], [0, 0.3, 1], [-1, 0, 0], 0.4);
      const mid = k => H([k * 0.25, 1.32, 0.26], [k * 0.7, -1, -0.2], [0, 0.6, 1], [-k, 0, 0.3], 0.4);
      hands('R', act, 2.2 + E, R, mid(-1));
      hands('L', act + 0.05, 2.15 + E, L, mid(1));
    } else if (obj) {
      m.hip = add(m.hip, [0, -0.42 * b, -0.08 * b]);
      m.turn = [m.turn[0], 0.02 + 0.35 * b, 0.012];
      m.chest = [0, 0.03 + 0.4 * b, -0.012];
      m.head = [0, 0.03 + lim(atan2(1.65 - y, G) - 0.75 * b, -0.35, 0.8) * on, 0];
      const front = y > 1.2;
      const R = H([-0.04 + 0.05 * sx, y + (front ? 0.025 * sy : 0.03), front ? G - 0.035 : G + 0.02 * (sy - 0.5)], [-1, -0.4, -0.3], front ? [0.4, 0.9, 0.2] : [0.3, -0.05, 1], front ? [0, 0, 1] : [0, -1, 0], grip);
      const L = H([0.09, y, G], [1, -0.4, -0.3], [-0.4, 0, 1], [-1, 0, 0], 0.5);
      const mid = k => H([k * 0.28, m.hy - 0.42 * b + 0.15, 0.28], [k, -0.3, -0.5], [0, -0.3, 1], [-k, 0, 0], 0.4);
      hands('R', act, 2.2 + E, R, mid(-1));
      hands('L', act + 0.05, 2.2, L, mid(1));
    } else {
      m.head = [-0.05 * on, 0.03 + 0.4 * on, 0];
      m.chest = [0, 0.03 + 0.07 * on, -0.012];
      const L = H([0.07, 1.14, 0.3], [1, -0.5, -0.4], [-0.7, 0.1, 0.7], [0, 1, 0], 0.4);
      const R = H([0.0 + 0.04 * sx, 1.18 - 0.008 * sy, 0.32], [-1, -0.5, -0.4], [0.6, -0.1, 0.75], [0, -1, 0], grip);
      m.R = u >= act && u <= 2.2 ? R : arm(u, [[0.25, m.R], [act, R], [2.2, R], [2.7, m.R]]);
      m.L = arm(u, [[0.15, m.L], [0.7, L], [2.25, L], [2.75, m.L]]);
    }
    return m;
  };
  const thing = cloth ? u => {
    const h = fit(land(f(u))).R, p = toWorld(o, add(h.h, mul(unit(h.n), 0.015)));
    return { p: lv(th.at, p, sm(u, 0, 0.3)), q: eul((th.yaw || 0) + wrap(o.yaw - (th.yaw || 0)) * sm(u, 0, 0.3), 0, 0).toArray() };
  } : undefined;
  return deed(a, T, o, f, { end: endAt(o, 0, 0), thing, face: () => ({ lid: 0.65, raise: 0.1, angle: 0.15, pinch: 0.3, curve: w ? 0.05 : -0.1, open: 0.03, gy: -0.2 }) });
}

// ---- 10. held_at_gunpoint
function gunpoint(a) {
  const T = 3.0, o = alone(a);
  let side = -1;
  if (a.with && a.with.at) side = toRoom(o, a.with.at[0], a.with.at[1]).x > 0.02 ? 1 : -1;
  const f = u => {
    const m = stood(u);
    const jolt = K(u, [[0, 0], [0.18, 1], [0.5, 0.6], [2.5, 0.6], [2.95, 0]]), stiff = K(u, [[0, 0], [0.3, 1], [2.5, 1], [2.95, 0]]);
    const breath = sin(u * 2 * PI * 1.5) * stiff, gulp = K(u, [[1.35, 0], [1.5, 1], [1.7, 0]]), shake = 0.004 * sin(u * 47) * stiff;
    m.hip = add(m.hip, [0, 0.004 * stiff, -0.02 * stiff]);
    m.chest = [0, 0.03 - 0.07 * stiff - 0.02 * jolt - 0.006 * breath, -0.012 + 0.05 * side * stiff];
    m.head = [-0.08 * side * stiff, 0.03 - 0.24 * stiff - 0.04 * jolt + 0.06 * gulp, 0.12 * side * stiff];
    const up = 0.04 * stiff + 0.006 * breath;
    m.shr = [up, up];
    const low = k => H([k * 0.31 + shake, m.hy + 0.005, 0.09], [k * 0.5, -0.2, -1], [k * 0.2, -1, 0.25], [0, 0, 1], 0.06);
    m.L = arm(u, [[0, m.L], [0.35, low(1)], [2.45, low(1)], [2.95, m.L]]);
    m.R = arm(u, [[0.03, m.R], [0.38, low(-1)], [2.45, low(-1)], [2.95, m.R]]);
    return m;
  };
  return deed(a, T, o, f, { end: endAt(o, 0, 0), face: () => ({ lid: 0.95, raise: 0.75, angle: 0.3, pinch: 0.45, open: 0.12, wide: 0.9, curve: -0.25, gx: 0.8 * side, gy: -0.15 }), fx: [[0.15, 'breath', 0.7], [1.75, 'breath', 0.25]] });
}

// ---- 11. punch_kick
function beat(a) {
  const T = 2.6, D = 0.82, { o, A } = short(a, D);
  const f = u => {
    const m = man(walk(u, 0, 0.5, A, HERE));
    m.hip = add(m.hip, [K(u, [[1.0, 0], [1.25, 0.09], [1.85, 0.09], [2.15, 0]]), K(u, [[0.4, 0], [0.7, -0.04], [2.2, -0.03], [2.5, 0]]), K(u, [[0.55, 0], [0.72, 0.02], [0.88, 0.14], [1.0, 0.14], [1.3, 0.02], [1.56, -0.14], [1.75, -0.14], [2.05, 0]])]);
    m.chest = [K(u, [[0.45, 0], [0.72, -0.38], [0.88, 0.55], [1.0, 0.55], [1.3, 0]]), K(u, [[0.2, 0.03], [0.5, 0.08], [0.88, 0.24], [1.0, 0.24], [1.25, 0.08], [1.42, -0.04], [1.56, -0.14], [1.75, -0.12], [2.1, 0.08], [2.5, 0.03]]), -0.012];
    m.head = [-0.6 * m.chest[0], 0.1 * sm(u, 0.2, 0.6) * (1 - sm(u, 2.1, 2.5)), 0];
    const guard = k => H([k * 0.14, 1.29, 0.25], [k * 0.8, -1, -0.2], [-k * 0.2, 0.6, 0.8], [-k, 0, 0], 1);
    const back = H([-0.27, 1.15, -0.04], [-0.4, 0.1, -1], [0, 0, 1], [0, 1, 0], 1);
    const hit = H([-0.03, 1.10, D - 0.14], [-1, -0.5, -0.2], [0.1, 0, 1], [0, -1, 0], 1);
    const pull = H([0.24, 1.18, 0.14], [0.6, -0.3, -1], [0, 0.2, 1], [-1, 0, 0], 1);
    m.R = arm(u, [[0.2, m.R], [0.5, guard(-1)], [0.72, back], [0.88, hit], [1.0, hit], [1.3, guard(-1)], [2.1, guard(-1)], [2.5, m.R]]);
    m.L = arm(u, [[0.2, m.L], [0.5, guard(1)], [0.72, guard(1)], [0.9, pull], [1.0, pull], [1.3, guard(1)], [2.1, guard(1)], [2.5, m.L]]);
    for (const [t0, t1, z0, z1] of [[0.54, 0.8, 0.03, 0.15], [1.0, 1.2, 0.15, -0.05], [2.16, 2.46, -0.05, 0.03]]) {
      if (u < t0) continue;
      const k = clamp((u - t0) / (t1 - t0));
      m.l = leg(0.12, lerp(z0, z1, sm(k, 0.12, 0.88)), 0.16, 0.075 + (k < 1 ? 0.045 * sin(PI * k) : 0));
    }
    if (u > 1.1 && u < 2.12) {
      const y = K(u, [[1.12, 0.075], [1.4, 0.5], [1.56, 0.8], [1.7, 0.8], [1.88, 0.45], [2.1, 0.075]]);
      const z = K(u, [[1.18, -0.05], [1.4, 0.06], [1.56, D - 0.21], [1.7, D - 0.21], [1.88, 0.1], [2.06, -0.05]]);
      const up = clamp((y - 0.075) / 0.5);
      m.r = leg(-0.11 + 0.04 * up, z, -0.2 * (1 - up), y, K(u, [[1.12, 0], [1.4, 0.6], [1.56, -0.45], [1.7, -0.45], [1.9, 0.4], [2.1, 0]]), unit([-0.05, up, 1 - 0.6 * up]));
    }
    return m;
  };
  return deed(a, T, o, f, { turn: A, end: endAt(o, 0, 0), face: u => ({ lid: 0.65, raise: -0.6, angle: -0.45, pinch: 0.8, open: K(u, [[0.6, 0.05], [0.88, 0.4], [1.1, 0.08], [1.56, 0.4], [1.9, 0.05]]), wide: 1.1, curve: -0.45 }), fx: [[0.74, 'breath', 0.6], [0.88, 'puff', 0.5], [1.48, 'breath', 0.7], [1.56, 'puff', 0.7]] });
}

// ---- 12. seize_collar
function collar(a) {
  const T = 2.4, G = 0.50, { o, A } = short(a, G);
  const f = u => {
    const m = man(walk(u, 0, 0.5, A, HERE));
    const grab = K(u, [[0.3, 0], [0.62, 1], [1.95, 1], [2.35, 0]]), yank = K(u, [[0.62, 0], [0.76, 1], [1.05, 0.6], [1.95, 0.6], [2.2, 0]]);
    const shake = sin(u * 2 * PI * 5) * K(u, [[0.7, 0], [0.8, 1], [1.35, 0]]);
    m.hip = add(m.hip, [0, 0, 0.05 * grab]);
    m.chest = [0.04 * shake, 0.03 + 0.14 * grab - 0.04 * yank, -0.012];
    m.head = [0, 0.03 + 0.06 * grab, 0.05 * grab];
    m.shr = [0.035 * yank, 0.035 * yank];
    const near = k => H([k * 0.17, 1.34, 0.26], [k, -0.8, -0.2], [-k * 0.3, 0.3, 1], [-k, 0, 0], 0.1);
    const grip = (k, c) => H([k * 0.052, 1.425 + 0.03 * yank + 0.008 * shake, G - 0.118 - 0.012 * yank], [k, -0.9, 0], [-k * 0.75, 0.25, 0.6], [-k * 0.4, -0.9, 0], c);
    m.R = u > 0.72 && u < 1.95 ? grip(-1, 1) : arm(u, [[0.14, m.R], [0.48, near(-1)], [0.65, grip(-1, 0.25)], [0.72, grip(-1, 1)], [1.95, grip(-1, 1)], [2.35, m.R]]);
    m.L = u > 0.76 && u < 1.95 ? grip(1, 1) : arm(u, [[0.18, m.L], [0.52, near(1)], [0.69, grip(1, 0.25)], [0.76, grip(1, 1)], [1.95, grip(1, 1)], [2.35, m.L]]);
    return m;
  };
  return deed(a, T, o, f, { turn: A, end: endAt(o, 0, 0), face: u => ({ lid: 0.9, raise: -0.65, angle: -0.5, pinch: 0.9, open: K(u, [[0.5, 0.05], [0.8, 0.5], [1.2, 0.2], [1.5, 0.4], [2.0, 0.05]]), wide: 1.2, curve: -0.55 }), fx: [[0.74, 'puff', 0.3], [0.85, 'breath', 0.8]] });
}

export const DEEDS = {
  embrace: (fig, a) => hug(a, true),
  embraced: (fig, a) => hug(a, false),
  cover_mouth: (fig, a) => hush(a),
  open_door: (fig, a) => door(a),
  sob_wipe_tears: (fig, a) => sob(a),
  catch_one_hand: (fig, a) => snatch(a),
  kiss: (fig, a) => lips(a, true),
  kissed: (fig, a) => lips(a, false),
  carry_in_arms: (fig, a) => cradle(a, true),
  carried: (fig, a) => cradle(a, false),
  kneel_bow_head: (fig, a) => kneel(a),
  wipe: (fig, a) => wipe(a),
  held_at_gunpoint: (fig, a) => gunpoint(a),
  punch_kick: (fig, a) => beat(a),
  seize_collar: (fig, a) => collar(a)
};

const info = (takes, least, say, more = {}) => ({ from: ['stand'], to: 'stand', takes, least, say, target: '', reach: 0, head: 1, face: '', sound: [], ...more });
export const INFO = {
  embrace: info(3.2, 2.0, 'puts both arms round the other and pulls close', { target: 'person', reach: 0.4, partner: 'embraced', sound: [['step', 0.25], ['cloth', 1.15]] }),
  embraced: info(3.2, 2.0, 'is pulled close and holds on', { target: 'person', reach: 0.4, sound: [['step', 0.3]] }),
  cover_mouth: info(2.2, 1.2, 'claps a hand over a mouth, own or the other one\'s', { target: 'any', reach: 0.45, sound: [['breath', 0.12]] }),
  open_door: info(2.8, 2.0, 'opens the door and steps through', { target: 'thing', reach: 0.6, head: 0, sound: [['door', 0.6], ['step', 1.1], ['step', 1.8], ['step', 2.3]] }),
  sob_wipe_tears: info(3.8, 2.4, 'shoulders shaking, wipes the tears from the eyes', { sound: [['sob', 0.35], ['sob', 1.9]] }),
  catch_one_hand: info(2.2, 1.3, 'snatches a small flying thing out of the air', { target: 'thing', holds: 1, sound: [['catch', 0.6]] }),
  kiss: info(2.8, 1.8, 'leans in and kisses', { target: 'person', reach: 0.35, partner: 'kissed', sound: [['step', 0.2], ['kiss', 1.2]] }),
  kissed: info(2.8, 1.8, 'meets the kiss', { target: 'person', reach: 0.35 }),
  carry_in_arms: info(5.4, 4.4, 'lifts the other in both arms, carries a few steps and sets down', { target: 'person', reach: 0.4, partner: 'carried', sound: [['cloth', 1.6], ['step', 2.8], ['step', 3.3], ['step', 3.8]] }),
  carried: info(5.4, 4.4, 'is lifted in both arms, carried and set down', { target: 'person', reach: 0.4, sound: [['cloth', 1.9]] }),
  kneel_bow_head: info(2.6, 1.6, 'goes down on both knees and bows the head', { to: 'kneel', sound: [['thud', 0.7], ['thud', 1.4]] }),
  wipe: info(2.8, 1.8, 'wipes a face or a thing with thumb or cloth', { target: 'any', reach: 0.45, sound: [['cloth', 1.0]] }),
  held_at_gunpoint: info(3.0, 1.2, 'stands rigid, chin up, hands low and open', { sound: [['breath', 0.15]] }),
  punch_kick: info(2.6, 1.8, 'drives a fist into the stomach, then kicks', { target: 'person', reach: 0.82, sound: [['step', 0.2], ['hit', 0.88], ['hit', 1.56]] }),
  seize_collar: info(2.4, 1.4, 'seizes the other by the collar and holds', { target: 'person', reach: 0.5, sound: [['cloth', 0.7]] })
};

