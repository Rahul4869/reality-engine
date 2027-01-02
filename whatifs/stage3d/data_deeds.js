// A DEED FROM DATA: hand, foot, hip, chest and head targets in metres become the kit's own poses (motion.js body), with wind-up, settling, a held thing and a second man.
import * as THREE from 'three';
import { shoulderAt } from './figure.js';
import { body, place as put, play, breathe } from './motion.js';
import { clamp, sst } from './sdf.js';
const D2R = Math.PI / 180, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), QA = a => new THREE.Quaternion().fromArray(a), Y = () => V(0, 1, 0), X = () => V(1, 0, 0);
const num = (v, d = 0, a = -50, b = 50) => Number.isFinite(+v) && v !== null && v !== '' ? clamp(+v, a, b) : d, v3 = (v, d, a, b) => Array.isArray(v) ? [0, 1, 2].map(i => num(v[i], d[i], a, b)) : d.slice();
export const FACES = { calm: { lid: 0.8 }, narrow: { lid: 0.4, pinch: 0.85, angle: 0.85, curve: -0.3 }, watch: { lid: 0.72, pinch: 0.5, angle: 0.5, curve: -0.2 }, strain: { lid: 0.72, pinch: 0.9, angle: 0.8, open: 0.05, wide: 1.1, curve: -0.5 }, fear: { lid: 0.95, raise: 0.9, pinch: 0.5, angle: -0.5, open: 0.12, wide: 0.9 }, pain: { lid: 0.35, pinch: 1, angle: 0.3, open: 0.35, wide: 1.25, curve: -0.6 }, shock: { lid: 1, raise: 1, open: 0.4, wide: 0.85 }, shout: { lid: 0.9, raise: 0.7, open: 0.85, wide: 0.9 }, cold: { lid: 0.6, pinch: 0.5, angle: 0.4, curve: -0.5 }, hard: { lid: 0.58, pinch: 0.75, angle: 0.8, curve: -0.3 }, happy: { lid: 0.7, raise: 0.3, open: 0.15, wide: 1.2, curve: 0.8 } };
const HIP = { stand: 0.95, kneel: 0.55, sit: 0.55, chair: 0.53, stool: 0.86, float: 1.35, hang: 1.25, swim: 0.35, fall: 1.1 };
const stanceOf = (s, y) => s === 'stool' && y > 0.7 && y < 0.92 ? 'stool' : y > 0.72 ? (['float', 'hang', 'swim', 'fall'].includes(s) ? s : 'stand') : s === 'sit' || s === 'chair' ? 'sit' : s === 'swim' ? 'swim' : 'kneel';
// what the keys say so far: each key gives only what changes
function states(keys, from, to, len) {
  const K = (Array.isArray(keys) ? keys : []).slice(0, 40).filter(k => k && typeof k === 'object').map(k => ({ ...k, t: num(k.t, 0, 0, len) })).sort((a, b) => a.t - b.t);
  if (!K.length || K[0].t > 0) K.unshift({ t: 0 }); if (K[K.length - 1].t < len - 0.05) K.push({ t: len });
  const cur = { hips: [0, HIP[from] ?? 0.95, 0], chest: [0, 0, 0], head: [0, 0], hand_l: 'down', hand_r: 'down', foot_l: null, foot_r: null, stance: from, tool: [0, 0, 0] };
  return K.map((k, i) => { if (k.hips !== undefined) cur.hips = v3(k.hips, cur.hips); if (k.tool !== undefined) cur.tool = v3(k.tool, cur.tool, -720, 720); for (const n of ['chest', 'head']) if (k[n] !== undefined) { const a = Array.isArray(k[n]) ? k[n] : [k[n]]; cur[n] = cur[n].map((v, j) => num(a[j], v, -180, 180)); } for (const n of ['hand_l', 'hand_r', 'foot_l', 'foot_r']) if (k[n] !== undefined) cur[n] = k[n];
    if (i === K.length - 1 && k.hips === undefined && HIP[to] !== undefined && from !== to) cur.hips = [cur.hips[0], HIP[to], cur.hips[2]];
    return { t: k.t, ease: k.ease, ...JSON.parse(JSON.stringify({ ...cur, stance: stanceOf(i && cur.hips[1] < 0.72 ? (/sit|chair/.test(to + from) ? 'sit' : to) : from, cur.hips[1]) })) }; });
}
function feet(st) {
  const [hx, hy, hz] = st.hips, at = (v, d) => Array.isArray(v) ? (v.length > 2 ? [num(v[0], d[0]), num(v[1], 0.075), num(v[2], d[1])] : [num(v[0], d[0]), num(v[1], d[1])]) : d;
  if (st.stance === 'stool') return { l: { a: [hx + 0.13, 0.27, hz + 0.36], k: [0.12, 0.55, 1] }, r: { a: [hx - 0.13, 0.27, hz + 0.36], k: [-0.12, 0.55, 1] } };
  if (st.stance === 'kneel') return { l: { a: at(st.foot_l, [hx + 0.13, hz + 0.34]), k: [0.12, 0.25, 1] }, r: { a: at(st.foot_r, [hx - 0.12, hz - 0.46]), pitch: 1.35, yaw: -0.05, k: [-0.05, -0.75, 0.66] } };
  if (st.stance === 'sit') return { l: { a: at(st.foot_l, [hx + 0.13, hz + 0.42]), k: [0.12, 0.55, 1] }, r: { a: at(st.foot_r, [hx - 0.13, hz + 0.42]), k: [-0.12, 0.55, 1] } };
  const air = (x, y, z, pitch, k) => ({ a: [x, Math.max(0.06, y), z], pitch, k });
  if (st.stance === 'float') return { l: air(hx + 0.16, hy - 0.78, hz - 0.1, 0.5, [0.2, 0, 1]), r: air(hx - 0.1, hy - 0.62, hz + 0.12, 0.7, [-0.2, 0.3, 1]) };
  if (st.stance === 'hang') return { l: air(hx + 0.09, hy - 0.84, hz - 0.02, 0.55, [0.1, 0, 1]), r: air(hx - 0.1, hy - 0.82, hz - 0.08, 0.7, [-0.1, 0, 1]) };
  if (st.stance === 'swim') return { l: air(hx + 0.13, hy + 0.05, hz - 0.86, 1.3, [0.1, -1, 0.2]), r: air(hx - 0.13, hy - 0.08, hz - 0.8, 1.3, [-0.1, -1, 0.2]) };
  if (st.stance === 'fall') return { l: air(hx + 0.28, hy - 0.55, hz + 0.45, -0.3, [0.2, 1, 0.3]), r: air(hx - 0.2, hy - 0.72, hz + 0.18, 0.4, [-0.2, 0.5, 1]) };
  return { l: { a: at(st.foot_l, [hx * 0.5 + 0.11, hz * 0.6 + 0.02]), yaw: 0.14 }, r: { a: at(st.foot_r, [hx * 0.5 - 0.11, hz * 0.6 - 0.04]), yaw: -0.14 } };
}
// one pose. targets: hand -> {p: [x,y,z] middle of the hand, d, n, c} or null = hangs down
function pose(st, targets, log, when) {
  let [hx, hy, hz] = st.hips; let [lean, turn, tilt] = st.chest.map(v => v * D2R); const [down, look] = st.head.map(v => v * D2R);
  const lie = st.stance === 'swim' ? 1.35 : st.stance === 'fall' ? -0.35 : 0;
  const make = () => ({ hip: [hx, hy, hz], turn: [turn * 0.25, lean * 0.3 + lie, 0], chest: [turn * 0.75, lean * 0.7, tilt], head: [look + turn * 0.7, down + (lie > 1 ? 0.1 : lean * 0.25 + lie * 0.5), 0], ...feet({ ...st, hips: [hx, hy, hz] }) });
  let o = make(), P = body(o), out = {};
  for (let pass = 0; pass < 9; pass++) { let worst = 0; for (const [k, s] of [['L', 1], ['R', -1]]) { const t = targets[k]; if (!t) continue; const sh = shoulderAt(V(...P.hip), QA(P.qh), QA(P.qc), s), T = V(...t.p), w = wrist(t, s, sh).w; worst = Math.max(worst, w.distanceTo(sh) - 0.535); void T; }
    if (worst <= 0) break; const low = Math.min(...['L', 'R'].filter(k => targets[k]).map(k => targets[k].p[1])); if (low < 1.25 && lean < 55 * D2R) lean = Math.min(55 * D2R, lean + 7 * D2R); if (low < 0.9 && hy > 0.74 && st.stance === 'stand') hy -= 0.05; if (low >= 1.25) { const far = ['L', 'R'].map(k => targets[k]?.p).filter(Boolean); hz += clamp((far.reduce((a, p) => a + p[2], 0) / far.length - hz) * 0.15, -0.03, 0.03); } o = make(); P = body(o); }
  for (const [k, s] of [['L', 1], ['R', -1]]) { const t = targets[k]; if (!t) continue; const sh = shoulderAt(V(...P.hip), QA(P.qh), QA(P.qc), s); let { w, d, n } = wrist(t, s, sh); const over = w.distanceTo(sh) - 0.545; if (over > 0) { w = sh.clone().addScaledVector(w.clone().sub(sh).normalize(), 0.545); if (log && over > 0.04) log.push({ t: when, hand: k === 'L' ? 'hand_l' : 'hand_r', short: +over.toFixed(2) }); }
    const high = t.p[1] > 1.6; out[k] = { h: w.toArray(), p: t.elbow || (high ? [s, -0.35, -0.15] : [s * 0.6, -0.72, -0.4]), d: d.toArray(), n: n.toArray(), c: t.c ?? 0.4 }; }
  return body({ ...o, ...out });
}
function wrist(t, s, sh) {
  const T = V(...t.p), ray = T.clone().sub(sh).normalize(), d = t.d ? V(...t.d).normalize() : ray.clone().add(V(0, T.y > 1.6 ? 0.9 : 0.05, T.y > 1.6 ? 0.2 : 0.7)).normalize(); let n = t.n ? V(...t.n) : V(-s * 0.55, -0.9, 0); n.addScaledVector(d, -n.dot(d)); if (n.lengthSq() < 0.01) n = V(-s, 0, 0).addScaledVector(d, s * d.x); n.normalize(); return { w: T.clone().addScaledVector(d, -0.075).addScaledVector(n, -0.035), d, n };
}
export const palm = (P, k) => [0, 1, 2].map(i => P['h' + k][i] + P['d' + k][i] * 0.075 + P['n' + k][i] * 0.035);
// places on a body that a hand may be sent to
export function spotOn(P, what) {
  const hip = V(...P.hip), qh = QA(P.qh), qc = QA(P.qc), mid = shoulderAt(hip, qh, qc, 1).add(shoulderAt(hip, qh, qc, -1)).multiplyScalar(0.5);
  if (what === 'head' || what === 'face') return mid.clone().add(V(0, 0.16, 0.1).applyQuaternion(QA(P.qn))).toArray();
  if (what === 'chest') return mid.clone().add(V(0, -0.14, 0.13).applyQuaternion(qc)).toArray();
  if (what === 'shoulder' || what === 'shoulder_r') return shoulderAt(hip, qh, qc, -1).add(V(0, 0.05, 0.03)).toArray();
  if (what === 'shoulder_l') return shoulderAt(hip, qh, qc, 1).add(V(0, 0.05, 0.03)).toArray();
  if (what === 'back') return mid.clone().add(V(0, -0.14, -0.14).applyQuaternion(qc)).toArray();
  if (what === 'hand_l' || what === 'hand') return palm(P, 'L'); if (what === 'hand_r') return palm(P, 'R');
  if (what === 'waist' || what === 'hips') return hip.clone().add(V(0, 0.08, 0.13).applyQuaternion(qh)).toArray();
  return null;
}
const headOf = P => { const hip = V(...P.hip), mid = shoulderAt(hip, QA(P.qh), QA(P.qc), 1).add(shoulderAt(hip, QA(P.qh), QA(P.qc), -1)).multiplyScalar(0.5); return mid.add(V(0, 0.185, 0.005).applyQuaternion(QA(P.qn))); };
const EASE = { slow: 'io5', strike: 'snap', hold: 'io' };
const keyList = (sts, poses) => sts.map((s, i) => [s.t, poses[i], s.ease ? { e: EASE[s.ease] || 'io5' } : i && i < sts.length - 1 ? { go: 1 } : { e: 'io5' }]);
const toolQ = v => new THREE.Quaternion().setFromEuler(new THREE.Euler(v[1] * D2R, v[0] * D2R, v[2] * D2R, 'YXZ'));
function toolAt(sts, t) { let i = 0; while (i < sts.length - 2 && t >= sts[i + 1].t) i++; const a = sts[i], b = sts[i + 1] || a; let k = clamp((t - a.t) / ((b.t - a.t) || 1)); k = b.ease === 'strike' ? k * k * k : k * k * (3 - 2 * k); return a.tool.map((v, j) => v + (b.tool[j] - v) * k); }
// the whole deed worked out in the man's own room. thing = {grip, box, rest} of the held thing (in the man's room), or null
const seatName = s => s === 'sit' ? 'chair' : s;
export function plan(def, thing) {
  const len = num(def.len, 3, 0.3, 30), from = seatName(String(def.from || 'stand')), to = seatName(String(def.to || from)), prop = def.prop && typeof def.prop === 'object' ? def.prop : null, par = def.partner && typeof def.partner === 'object' ? def.partner : null;
  const short = [], contacts = [];
  let rest = null, leaveAt = null, grip = [0, 0, 0], yawT = 0, halfW = 0.1, take = null, leave = null, both = false, hand = 'R';
  const keys = (Array.isArray(def.keys) ? def.keys : []).slice();
  if (prop) { take = num(prop.take, len * 0.25, 0, len); leave = prop.leave === undefined ? null : num(prop.leave, len * 0.8, take, len); both = /both|two/.test(String(prop.hand)); hand = /left/.test(String(prop.hand)) ? 'L' : 'R';
    rest = thing?.rest || v3(prop.rest, [-0.2, 0.9, 0.45]); const g = (Array.isArray(prop.grip) ? v3(prop.grip, [0, 0.05, 0]) : null) || thing?.grip || [0, 0.05, 0]; yawT = Math.hypot(g[0], g[2]) > 0.02 ? Math.PI - Math.atan2(g[0], g[2]) : 0; grip = V(...g).applyAxisAngle(Y(), yawT).toArray(); halfW = clamp((thing?.width ?? 0.2) / 2, 0.04, 0.4);
    leaveAt = prop.to === 'head' ? 'head' : prop.to === 'flipped' ? [rest[0] + 2 * grip.x, rest[1] + 2 * grip.y, rest[2] + 2 * grip.z] : v3(prop.to, rest);
    for (const t of [take, leave]) if (t !== null && !keys.some(k => Math.abs(num(k?.t, -9) - t) < 0.08)) keys.push({ t }); }
  const sts = states(keys, from, to, len);
  const psts = par ? states(par.keys, seatName(String(par.from || 'stand')), seatName(String(par.to || par.from || 'stand')), len) : null, pat = par ? [num(par.at?.[0], 0), num(par.at?.[1], 0.9), num(par.at?.[2], 180, -360, 360) * D2R] : null;
  const toMine = p => V(...p).applyAxisAngle(Y(), pat[2]).add(V(pat[0], 0, pat[1])).toArray(), toTheirs = p => V(...p).sub(V(pat[0], 0, pat[1])).applyAxisAngle(Y(), -pat[2]).toArray();
  const targets = (st, i, other, mine) => { const out = {};
    for (const [k, s, n] of [['L', 1, 'hand_l'], ['R', -1, 'hand_r']]) { let v = st[n], t = null;
      if (Array.isArray(v) && typeof v[0] !== 'string') t = { p: v3(v, [0.2 * s, 1, 0.35]) };
      else if (typeof v === 'string' || Array.isArray(v)) { const name = String(Array.isArray(v) ? v[0] : v), off = Array.isArray(v) ? v3(v.slice(1).flat(), [0, 0, 0]) : [0, 0, 0];
        if (name.startsWith('other.') && other) { const p = spotOn(other, name.slice(6)); if (p) t = { p: p.map((q, j) => q + off[j]), c: /hand/.test(name) ? 0.65 : 0.25, want: 1 }; }
        else if (/^thing/.test(name) && rest) t = { p: [0, 1, 2].map(j => rest[j] + grip[j] + off[j]), c: 0.75 }; }
      // while a thing is taken or left, the hand that holds it is on its grip
      if (mine && prop && (both || k === hand)) { const at = Math.abs(st.t - take) < 0.08 ? rest : leave !== null && Math.abs(st.t - leave) < 0.08 ? (leaveAt === 'head' ? null : leaveAt) : undefined, held = st.t >= take - 0.08 && (leave === null || st.t <= leave + 0.08);
        const gr = V(...grip).applyQuaternion(toolQ(st.tool)).toArray(); if (at) t = { p: [0, 1, 2].map(j => at[j] + (at === leaveAt ? gr[j] : grip[j]) + (j === 0 && both ? s * (halfW + 0.012) : 0)), c: both ? 0.45 : 0.85, n: both ? [-s, -0.1, 0] : undefined, d: both ? [0, -0.15, 1] : undefined };
        else if (held && t) { t.c = both ? 0.45 : 0.85; if (both) { t.n = [-s, -0.1, 0]; t.p = [t.p[0] + 0, t.p[1], t.p[2]]; } } }
      if (t) out[k] = t; }
    return out; };
  // twice round when there are two: first each alone, then each knowing where the other is
  let A = sts.map((st, i) => pose(st, targets(st, i, null, 1))), B = null;
  const atT = (list, ss, t) => { const P = play(t, keyList(ss, list), 0); return P; };
  if (par) { B = psts.map((st, i) => pose(st, targets(st, i, null, 0)));
    const mineIn = t => moveP(atT(A, sts, t), toTheirs, -pat[2]), theirsIn = t => moveP(atT(B, psts, t), toMine, pat[2]);
    A = sts.map((st, i) => pose(st, targets(st, i, theirsIn(st.t), 1), short, st.t)); B = psts.map((st, i) => pose(st, targets(st, i, mineIn(st.t), 0), short, st.t));
    for (const [list, ss, other, who] of [[A, sts, theirsIn, 'actor'], [B, psts, mineIn, 'partner']]) ss.forEach((st, i) => { for (const [k, n] of [['L', 'hand_l'], ['R', 'hand_r']]) { const v = String(Array.isArray(st[n]) ? st[n][0] : st[n]); if (!v.startsWith('other.')) continue; const want = spotOn(other(st.t), v.slice(6)), off = Array.isArray(st[n]) ? v3(st[n].slice(1).flat(), [0, 0, 0]) : [0, 0, 0]; if (!want) { contacts.push({ t: st.t, who, what: v, miss: 9 }); continue; } const got = palm(list[i], k); contacts.push({ t: st.t, who, what: v, miss: +Math.hypot(...got.map((g, j) => g - want[j] - off[j])).toFixed(3) }); } }); }
  else A = sts.map((st, i) => pose(st, targets(st, i, null, 1), short, st.t));
  return { len, from, to, sts, psts, A, B, pat, prop, take, leave, both, hand, rest, leaveAt, grip, yawT, short, contacts, keys: keyList(sts, A), pkeys: B && keyList(psts, B) };
}
function moveP(P, pt, yaw) { const o = { ...P }, q = new THREE.Quaternion().setFromAxisAngle(Y(), yaw), rot = v => V(...v).applyQuaternion(q).toArray(); for (const k of ['hip', 'hL', 'hR', 'aL', 'aR']) o[k] = pt(P[k]); for (const k of ['dL', 'dR', 'nL', 'nR', 'pL', 'pR', 'kL', 'kR']) if (P[k]) o[k] = rot(P[k]); for (const k of ['qh', 'qc', 'qn', 'fL', 'fR']) if (P[k]) o[k] = q.clone().multiply(QA(P[k])).toArray(); return o; }
export function deed(def, name, things = {}) {
  const prop = def.prop, par = def.partner, T = prop && things[prop.thing], from = seatName(String(def.from || 'stand')), to = seatName(String(def.to || from)), len = num(def.len, 3, 0.3, 30), face = FACES[def.face] || FACES.calm;
  const info = (target, extra = {}) => ({ from: def.seated ? ['chair', 'stool', 'sit'] : [from], to: to === from ? 'same' : to, takes: len, least: +(len * 0.7).toFixed(1), say: String(def.say || name).slice(0, 120), sound: Array.isArray(def.sound) ? def.sound.slice(0, 20) : [], head: 1, target, face: def.face || 'calm', ...extra });
  const measure = thing => { if (!thing?.is) return null; const t = things[thing.is]; if (!t) return null; const box = boxes(t); return { grip: v3(t.grip, [(box[0][0] + box[1][0]) / 2, (box[0][1] + box[1][1]) / 2, (box[0][2] + box[1][2]) / 2]), width: box[1][0] - box[0][0] }; };
  // written for a chair: on a bar stool everything sits 0.33 higher
  const onStool = d => { const up = v => Array.isArray(v) && typeof v[0] !== 'string' ? [v[0], v[1] + 0.33, v[2]] : v, k9 = k => { const o = { ...k }; if (o.hips && o.hips[1] < 0.75) o.hips = up(o.hips); const low = (o.hips ? o.hips[1] : 0) < 0.92 && !(o.foot_l || o.foot_r); if (low) for (const n of ['hand_l', 'hand_r']) if (o[n] !== undefined) o[n] = up(o[n]); return o; };
    return { ...d, from: 'stool', to: d.to === d.from ? 'stool' : d.to, keys: d.keys.map(k9), ...(d.prop ? { prop: { ...d.prop, rest: up(d.prop.rest), to: up(d.prop.to) } } : {}) }; };
  const run = who => (fig, a) => {
    let yaw = a.yaw || 0, from2 = a.from, m = null; const d2 = def.seated && a.as === 'stool' ? onStool(def) : def, to2 = seatName(String(d2.to || d2.from || 'stand'));
    if (prop) { m = measure(a.thing) || (T && measure({ is: prop.thing })) || {}; if (a.thing?.at) { const rel = V(a.thing.at[0] - a.from[0], a.thing.at[1] - (a.floor || 0), a.thing.at[2] - a.from[1]).applyAxisAngle(Y(), -yaw), d = Math.hypot(rel.x, rel.z); if (d > 0.15 && d < 0.95 && rel.y > -0.05 && rel.y < 1.8 && rel.z > -0.1) m.rest = rel.toArray(); } }
    const p = plan(d2, m), other = who === 1;
    // two in one deed: the one who does it turns so that the other one's place is where that one stands already
    if (par && a.with) { const dx = (other ? a.from[0] - a.with.at[0] : a.with.at[0] - a.from[0]), dz = (other ? a.from[1] - a.with.at[1] : a.with.at[1] - a.from[1]);
      if (Math.hypot(dx, dz) > 0.05) { const face = Math.atan2(dx, dz) - Math.atan2(p.pat[0], p.pat[1]); if (other) a = { ...a, with: { ...a.with, yaw: face } }; else yaw = face; } }
    if (other && a.with) { yaw = a.with.yaw + p.pat[2]; const o = V(p.pat[0], 0, p.pat[1]).applyAxisAngle(Y(), a.with.yaw); from2 = [a.with.at[0] + o.x, a.with.at[1] + o.z]; }
    const keys = other ? p.pkeys : p.keys, local = t => play(clamp(t, 0, len), keys), world = t => { const P = local(t); return put(breathe(P, t, 0.6), from2[0], 0, from2[1], yaw); };
    const last = (other ? p.psts : p.sts).at(-1).hips, walked = to2 === 'stand' && Math.hypot(last[0], last[2]) > 0.08, c9 = Math.cos(yaw), s9 = Math.sin(yaw);
    const out = { len, pose: world, face: () => face, end: { at: walked ? [from2[0] + last[0] * c9 + last[2] * s9, from2[1] - last[0] * s9 + last[2] * c9] : from2, yaw, as: to2 }, plan: p };
    if (!other && Array.isArray(def.also)) out.also = def.also.filter(x => Array.isArray(x) && x.length === 2).map(x => [num(x[0], 0, 0, len), String(x[1])]);
    if (prop && !other) { const wq = new THREE.Quaternion().setFromAxisAngle(Y(), yaw), q0 = new THREE.Quaternion().setFromAxisAngle(Y(), p.yawT), toW = v => V(...v).applyAxisAngle(Y(), yaw).add(V(from2[0], a.floor || 0, from2[1])).toArray();
      const holdAt = t => { const P = play(t, p.keys), c = p.both ? palm(P, 'L').map((v, i) => (v + palm(P, 'R')[i]) / 2) : palm(P, p.hand); const g = p.sts.some(s => s.tool.some(Boolean)) ? V(...p.grip).applyQuaternion(toolQ(toolAt(p.sts, t))).toArray() : p.grip, tip = def.prop.on_tip ? 0.095 * sst(0, 0.6, t - p.take) : 0; return [0, 1, 2].map(i => c[i] - g[i] + (i === 1 ? tip : 0)); };
      out.thing = t => { let local3 = p.rest, q = q0.clone(); const t1 = p.leave ?? len + 1;
        if (t >= p.take) { if (t <= t1) { const k = sst(0, 0.16, t - p.take), h = holdAt(t); local3 = h.map((v, i) => p.rest[i] + (v - p.rest[i]) * k); const dy = holdAt(t + 0.04)[1] - holdAt(t - 0.04)[1]; if (p.sts.some(s => s.tool.some(Boolean))) q.premultiply(toolQ(toolAt(p.sts, t))); else if (!p.both && !def.prop.on_tip) q.premultiply(new THREE.Quaternion().setFromAxisAngle(X(), clamp(dy / 0.08 * 0.35, -0.4, 0.4) * k)); }
          else if (p.leaveAt !== 'head') { const h = holdAt(t1), k = sst(0, 0.12, t - t1); local3 = h.map((v, i) => v + (p.leaveAt[i] - v) * k); q.premultiply(toolQ(toolAt(p.sts, t1))); } }
        if (p.leaveAt === 'head' && p.leave !== null && t > p.leave - 0.35) { const P = play(Math.min(t, len), p.keys), up = headOf(P).add(V(0, 0.062, 0).applyQuaternion(QA(P.qn))).toArray(), k = sst(-0.35, 0.05, t - p.leave); local3 = local3.map((v, i) => v + (up[i] - v) * k); q.slerp(QA(P.qn), k); }
        return { p: toW(local3), q: wq.clone().multiply(q).toArray() }; };
      if (p.leaveAt === 'head') out.wears = (p.leave ?? len) + 0.1; }
    return out; };
  const DEEDS = { [name]: run(0) }, INFO = { [name]: info(par ? 'person' : prop ? 'thing' : null, { ...(prop ? { holds: prop.leave === undefined ? 1 : 0, prop: String(prop.thing) } : {}), ...(par ? { partner: name + '_other' } : {}) }) };
  if (par) { DEEDS[name + '_other'] = run(1); INFO[name + '_other'] = { ...info('person'), from: [seatName(String(par.from || 'stand'))], to: String(par.to || par.from || 'stand') === String(par.from || 'stand') ? 'same' : seatName(String(par.to)), say: 'the other of ' + name, sound: [] }; }
  return { DEEDS, INFO };
}
// the room a thing takes, from its numbers alone (near enough to find its grip and its width)
function boxes(t) { let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; const add = (at, s) => { lo = lo.map((v, i) => Math.min(v, at[i] - (i === 1 ? 0 : s[i] / 2))); hi = hi.map((v, i) => Math.max(v, at[i] + (i === 1 ? s[i] : s[i] / 2))); };
  const walk = (list, o, d) => { for (const p of Array.isArray(list) ? list : []) { const at = v3(p.at, [0, 0, 0]).map((v, i) => v + o[i]); if (p.parts && d < 4) walk(p.parts, at, d + 1); else if (p.profile) { const r = Math.max(...p.profile.map(q => +q?.[0] || 0)), ys = p.profile.map(q => +q?.[1] || 0); add(at, [r * 2, Math.max(...ys) - Math.min(...ys), r * 2]); } else if (p.path) for (const q of p.path) add(at.map((v, i) => v + (+q?.[i] || 0)), [0.02, 0.02, 0.02]); else { const s = Array.isArray(p.size) ? p.size : [p.size || 0.1]; add(at, [+s[0] || 0.1, +(s[1] ?? s[0]) || 0.1, +(s[2] ?? s[0]) || 0.1]); } } };
  walk(t.parts, [0, 0, 0], 0); if (lo[0] > hi[0]) return [[0, 0, 0], [0.1, 0.1, 0.1]]; return [lo, hi]; }
// new ways to be: off the ground
export const STANCES = Object.fromEntries(['float', 'hang', 'swim', 'fall'].map(s => [s, () => { const st = states([{ t: 0 }], s, s, 1)[0]; const H = { float: { L: { p: [0.62, 1.45, 0.18], c: 0.2 }, R: { p: [-0.56, 1.75, 0.2], c: 0.2 } }, hang: { L: { p: [0.2, 2.22, 0.02], c: 0.95, d: [0, 1, 0], n: [0, 0, 1] }, R: { p: [-0.2, 2.22, 0.02], c: 0.95, d: [0, 1, 0], n: [0, 0, 1] } }, swim: { L: { p: [0.25, 0.45, 0.95], c: 0.15 }, R: { p: [-0.38, 0.3, 0.3], c: 0.15 } }, fall: { L: { p: [0.5, 1.85, 0.2], c: 0.15 }, R: { p: [-0.45, 1.95, 0.35], c: 0.15 } } }[s]; return pose(st, H); }]));
// on a seat 0.46 high, hands on the thighs
export const STOOL = () => pose({ hips: [0, 0.86, -0.04], chest: [6, 0, 0], head: [4, 0], stance: 'stool' }, { L: { p: [0.13, 0.97, 0.2], d: [-0.12, -0.12, 1], n: [0, -1, 0] }, R: { p: [-0.13, 0.97, 0.2], d: [0.12, -0.12, 1], n: [0, -1, 0] } });
export const CHAIR = () => pose({ hips: [0, 0.53, -0.04], chest: [6, 0, 0], head: [4, 0], stance: 'sit', foot_l: [0.13, 0.36], foot_r: [-0.13, 0.33] }, { L: { p: [0.13, 0.64, 0.2], d: [-0.12, -0.12, 1], n: [0, -1, 0], c: 0.22 }, R: { p: [-0.13, 0.64, 0.2], d: [0.12, -0.12, 1], n: [0, -1, 0], c: 0.22 } });
