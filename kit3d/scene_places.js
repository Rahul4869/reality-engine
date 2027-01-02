// TRIAL of the places: one still a second, no film. Shot k is drawn at picture k*30 (+ n*30 inside the longer ones).
import * as THREE from 'three';
import { U, Puffs } from './paint.js';
import { Figure } from './figure.js';
import { body, place as put, eul } from './motion.js';
import { MEN } from './scene_ice.js';
import { PLACES, THINGS, WIN, ROOM, YOURS, setLight, keepAll, iceDust, snowBurst, ground } from './places_road.js';
import { onRoad } from './things_boat.js';
import { rifle } from './place_ice.js';
const V = (x, y, z) => new THREE.Vector3(x, y, z), PI = Math.PI, E = PI / 2, D = 1 / 30, F = 0.16;
const stand = (o = {}) => body({ hip: [0, 0.965, 0], turn: [0, 0.03, 0], chest: [0, 0.02, 0], head: o.hd || [0, 0.02, 0], l: { a: [0.11, 0.02] }, r: { a: [-0.11, -0.04] }, ...o });
const lie = (o = {}) => body({ hip: [0, 0.115, 0], turn: [0, -1.50, 0], chest: [0, 0.06, 0], head: [0, -1.25, 0], L: { h: [0.28, 0.10, 0.05], p: [0.8, 0.1, -0.3], d: [0, 0, 1], n: [0, -1, 0], c: 0.4 }, R: { h: [-0.24, 0.12, 0.02], p: [-0.8, 0.1, -0.3], d: [0, 0, 1], n: [0, -1, 0], c: 0.4 }, l: { a: [0.14, 0.085, 0.80], q: eul(0.2, -1.2, 0), k: [0.1, 1, 0.2] }, r: { a: [-0.12, 0.085, 0.82], q: eul(-0.2, -1.2, 0), k: [-0.1, 1, 0.2] }, ...o });
const KNEEL = body({ hip: [0, 0.57, -0.06], turn: [0, 0.16, 0], chest: [0, 0.16, 0], head: [0, 0.02, 0], L: { h: [0.24, 1.055, 0.50], p: [0.9, -0.3, -0.4], d: [-0.55, -0.02, 0.85], n: [0, -1, 0], c: 0.35 }, R: { h: [-0.24, 1.055, 0.50], p: [-0.9, -0.3, -0.4], d: [0.55, -0.02, 0.85], n: [0, -1, 0], c: 0.35 }, l: { a: [0.15, 0.20], yaw: 0.2, k: [0.35, 0.1, 1] }, r: { a: [-0.13, -0.50], yaw: -0.1, pitch: 1.15, k: [-0.1, -0.7, 0.8] } });
const shoot = put(body({ hip: [0.05, 0.93, -0.30], turn: [0.35, 0.34, 0], chest: [0.12, 0.10, 0], head: [0, 0.05, 0], L: { h: [0.05, 1.10, 0.42], p: [0.6, -0.5, -0.5], d: [0, 0, 1], n: [0, 1, 0], c: 0.5 }, R: { h: [-0.14, 1.12, 0.08], p: [-0.8, -0.5, -0.5], d: [0.3, 0, 1], n: [0, -1, 0], c: 0.6 }, l: { a: [0.2, 0] }, r: { a: [-0.2, -0.3] } }), WIN.x - 0.08, ROOM.y0, 75.62, PI);
const B = (x, lying, st = {}) => W => { const b = W.b, r = onRoad(x, 0); b.group.position.set(...r.p); b.group.quaternion.fromArray(r.q); b.set(0, { lying, ...st }); return b; };
const S = (n, c, o = {}) => ({ n, c, ...o });
const M = (n, len, c, act) => ({ n, c, act, len, sr: 3 });
const man = (p, P = stand()) => ['man', put(P, p[0], ground(p[0], p[2]) + (p[1] || 0), p[2], p[3] ?? E)];
export const SHOTS = [
  S('camber from the kerb', { p: [-46.4, 0.75, 0.5], l: [30, 1.1, 0], fov: 9 }, { who: [man([1.5, 0, 0.9]), man([41, 0, -2.2, -E])], boat: B(-2.2, 1) }),
  S('street wide', { p: [-44.2, 4.4, 15], l: [-12, 1.2, -8], fov: 44 }, { boat: B(-43.2, 0), who: [man([-46, 0, 0.1])], sr: 9 }),
  S('boat standing at his kerb', { p: [-38.9, 1.45, 3.4], l: [-43.6, 0.8, -0.1], fov: 36 }, { boat: B(-43.2, 0), who: [man([-45.5, 0, 0.35])] }),
  S('boat tipping', { p: [-38.9, 1.45, -3.6], l: [-43.2, 0.75, -0.4], fov: 36 }, { boat: B(-43.2, 0, { tip: 0.5 }), who: [man([-43.3, 0, 1.25, PI])] }),
  S('boat lying, mouth', { p: [-26.9, 1.25, -4.6], l: [-30.2, 0.6, 0], fov: 34 }, { boat: B(-30, 1, { hits: 7 }), in: 'inside' }),
  S('inside the boat', { in: 'inside', boat: B(-30, 1), rel: { p: [-0.02, 0.86, -0.92], l: [-0.06, 0.25, 0.75], fov: 62 }, sr: 1.6 }),
  S('inside, out through the mouth', { in: 'inside', boat: B(-30, 1), rel: { p: [-0.42, 0.62, -0.55], l: [1.6, 0.45, 1.5], fov: 62 }, sr: 1.6 }),
  S('boat, thick bottom, hits', { p: [-32.6, 1.0, 4.4], l: [-30.1, 0.65, 0], fov: 33 }, { boat: B(-30, 1, { hits: 9 }) }),
  S('boat in the far snow', { p: [39.4, 1.5, -4.2], l: [43.6, 0.5, -0.5], fov: 38 }, { boat: B(43.3, 1, { snow: 1 }), ed: 1, burst: 0.35 }),
  S('his kerb, opening', { p: [-41.2, 1.35, 2.9], l: [-46.0, 0.55, -1.2], fov: 42 }, { who: [man([-45.9, 0, 0.2])], sr: 4 }),
  S('behind the ridge', { p: [-49.6, 1.15, 5.9], l: [-46.0, 0.6, -0.8], fov: 44 }, { who: [man([-47.0, 0, 0.3, PI])], sr: 4 }),
  S('helmet on the head', { p: [-45.75, 1.80, 1.55], l: [-46.9, 1.66, 0.3], fov: 24 }, { who: [man([-46.9, 0, 0.3, 0.75])], worn: 1, sr: 1.5 }),
  S('bag and belt on him', { p: [-44.6, 1.35, 0.9], l: [-46.9, 1.0, 0.3], fov: 34 }, { who: [man([-46.9, 0, 0.3, 1.25])], worn: 1, sr: 1.8 }),
  S('what stayed', { p: [-46.7, 1.75, 4.4], l: [-49.0, 0.55, 7.4], fov: 46 }, { shop: 20, sr: 3 }),
  S('rope in the snow', { p: [-43.9, 0.85, -0.9], l: [-40.5, 0.25, 0.15], fov: 34 }, { rope: { a: [-2, 0.62, 0], b: [-45.6, 0.9, 0], tight: 0.25 }, sr: 2.6 }),
  S('rope pulled over the middle', { p: [-44.9, 1.0, -0.8], l: [-20, 0.9, 0.3], fov: 30 }, { rope: { a: [-0.9, 1.5, 0], b: [-45.6, 0.95, 0], tight: 1 }, boat: B(0.6, 1), sr: 3 }),
  S('rope cut', { p: [-24.5, 1.2, -4.8], l: [-21.0, 0.7, 0], fov: 46 }, { rope: { a: [-2, 0.62, 0], b: [-45.6, 0.9, 0], tight: 1, cut: 0.28, at: 0.45 }, sr: 4 }),
  S('end house, nine windows', { p: [-4, 2.0, 34], l: [0, 9.6, 75], fov: 32 }, { nine: 1, gun: 1, sr: 4 }),
  S('the rifle room', { p: [7.55, ROOM.y0 + 1.72, 79.2], l: [5.3, ROOM.y0 + 1.05, 75.2], fov: 58 }, { light: 'window', gun: 1, sniper: 1, crate: 1, sr: 3 }),
  S('room, towards the door', { p: [6.75, ROOM.y0 + 1.55, 75.75], l: [5.1, ROOM.y0 + 0.95, 79.6], fov: 58 }, { light: 'window', sr: 3.2 }),
  S('sill: cup, radio, marks', { p: [6.1, ROOM.y0 + 1.62, 76.9], l: [6.2, ROOM.y0 + 1.30, 75.2], fov: 46 }, { light: 'window', onsill: 1, gun: 1, tally: 23, sr: 1.5 }),
  S('through the scope', { p: [WIN.x, WIN.sill + 0.25, 74.7], l: [-46.6, 1.45, 0.2], fov: 2.2 }, { who: [man([-46.9, 0, 0.3, 0.5])], scope: 1, sr: 2 }),
  S('your window', { p: [-44, 2.2, -19], l: [-56, 8.6, YOURS.z], fov: 32 }, { sr: 4, light: 'your_window' }),
  S('from your window', { p: [YOURS.x - 1.5, YOURS.y0 + 1.62, YOURS.z - 0.05], l: [-43, 3.2, YOURS.z + 1.2], fov: 52 }, { boat: B(-30, 1), sr: 4, light: 'your_window' }),
  S('strap from behind', { p: [-48.4, 1.5, -0.6], l: [-46.9, 1.15, 0.3], fov: 36 }, { who: [man([-46.9, 0, 0.3, 1.25])], worn: 1, sr: 1.8 }),
  S('radio close', { p: [-44.05, 0.5, 1.0], l: [-44.55, 0.20, 0.25], fov: 42 }, { small: 1, sr: 0.9 }),
  S('orange, radio, cup', { p: [-44.05, 0.42, 1.0], l: [-44.5, 0.10, 0.32], fov: 30 }, { small: 1, sr: 0.9 }),
  S('drop', { p: [-44.72, 0.16, 0.38], l: [-44.33, 0.05, 0.0], fov: 40 }, { drop: 1, boat: B(-43.2, 1), sr: 0.9 }),
  S('kneeling with all on', { p: [-47.9, 1.75, -0.4], l: [-46.15, 0.85, -2.0], fov: 40 }, { kneels: 1, worn: 1, sr: 2.2 }),
  S('smoke', { p: [-44.6, 1.6, -6.5], l: [-38, 1.2, 3], fov: 50 }, { smoke: 1, sr: 6 }),
  S('late light', { p: [-38.9, 1.7, 4.8], l: [-43.6, 0.9, -0.1], fov: 42 }, { boat: B(-43.2, 0), who: [man([-45.5, 0, 0.35])], mood: 'late', sr: 5 }),
  S('burst', { p: [39.6, 1.3, -4.4], l: [44, 0.7, -0.3], fov: 44 }, { boat: B(43.3, 1, { snow: 1 }), ed: 1, burst: 0.28, sr: 4 }),
  M('tip', 1.6, { p: [-39.6, 1.5, -4.2], l: [-43.2, 0.7, -0.5], fov: 40 }, (W, t) => W.runs('boat', 'tip', { from: [-43.2, 0], len: 1.6 }, t)),
  M('slide', 4, { p: [-36.5, 1.0, -3.4], l: [-38.5, 0.5, 0], fov: 46 }, (W, t) => { const o = W.runs('boat', 'slide', { from: [-43.2, 0], to: [-27, 0], len: 7 }, t + 0.3); W.puff.push(...iceDust(t, o.p, o.state.v, 1)); return { cam: { p: [o.p[0] + 2.6, o.p[1] + 1.0, -4.2], l: [o.p[0] - 0.2, o.p[1] + 0.55, 0], fov: 46 } }; }),
  M('into the snow', 1.2, { p: [39.6, 1.3, -4.4], l: [44, 0.5, -0.3], fov: 44 }, (W, t) => { const o = W.runs('boat', 'stop', { from: [43.3, 0] }, t); W.puff.push(...snowBurst(t, [44.3, 0.1, 0], 1)); }),
  M('rope comes up', 1.8, { p: [-44.2, 1.25, -2.2], l: [-34, 0.3, 0.3], fov: 40 }, (W, t) => W.ropes({ a: [-2, 0.62, 0], b: [-45.6, 0.9, 0], ...W.t.rope.DO.lift({}).at(t).state })),
  M('rope cut', 1.2, { p: [-25.4, 2.0, -3.6], l: [-22.8, 0.9, 0], fov: 50 }, (W, t) => W.ropes({ a: [-2, 0.62, 0], b: [-45.6, 0.9, 0], ...W.t.rope.DO.cut({}).at(t).state, at: 0.45 })),
  M('orange', 2, { p: [-41.4, 0.35, 1.3], l: [-41.9, 0.16, 0.0], fov: 38 }, (W, t) => W.runs('orange', 'roll', { from: [-43.6, 0], to: [-3, 0], len: 12 }, t + 0.1)),
].map((s, k) => ({ ...s, c: s.c, a: k, b: k + 1, pre: 0.1 })); SHOTS.forEach(s => { if (s.c.in || s.c.rel) Object.assign(s, s.c); });
{ let T = 50; for (const s of SHOTS) if (s.act) { s.a = T; s.b = T + s.len; T += 5; } }
export const PRE = 0.1, LEN = 80;
export class World { constructor(log) { this.log = log; this.f = {}; const sc = this.sc = new THREE.Scene(), p = this.p = PLACES.road(), ad = n => { const q = THINGS[n](); q.group.visible = false; sc.add(q.group); return q; }; sc.add(p.group); this.b = ad('boat'); this.t = Object.fromEntries(['rope', 'helmet', 'worn_bag', 'belt', 'orange', 'radio', 'cup', 'water_drop', 'shop', 'scope', 'smoke'].map(n => [n, ad(n)])); this.gun = rifle(); this.gun.visible = false; sc.add(this.gun); this.puffs = new Puffs(); sc.add(this.puffs.o); this.cam = new THREE.PerspectiveCamera(30, 16 / 9, 0.05, 1500); }
  need(n) { if (!this.f[n]) { const m = { ...MEN[n] }; if (n === 'hat') Object.assign(m, MEN.man, { hat: 0, hairO: { close: 1 } }); this.f[n] = new Figure(n, m, this.log); this.sc.add(this.f[n].o); } return this.f[n]; }
  who(n, P, fl) { const f = this.need(n); if (this.new) { f.fresh = 1; for (const c of f.cl) { c.first = true; c.had = 0; c.calm = 0; } } f.o.visible = true; f.step(P, D, () => [-0.9, 0, -0.35], fl); return f; }
  begin(s) { this.S = s; this.new = 1; for (const n in this.f) this.f[n].o.visible = false; for (const n in this.t) this.t[n].group.visible = false; this.b.group.visible = this.gun.visible = false; }
  step(t) { const s = this.S, T = this.t, L = this.puff = [], fresh = this.new, on = (n, p, yaw = 0) => { const q = T[n]; q.group.visible = true; if (p) { q.group.position.set(...p); q.group.rotation.set(0, yaw, 0); } return q; }; U.uTime.value = t; setLight(s.mood || 'day'); if (s.smoke) { const q = T.smoke; q.set(t, { at: [-38, 3] }); L.push(...q.puffs); } if (s.light) U.uKey.value.set(...this.p.light[s.light].key).normalize(); this.p.set(t, { nine: !!s.nine, tally: s.tally ?? 23, old: 99 });
    let b = null; const ac = s.act ? s.act(this, t - s.a) : null; if (s.boat) { b = s.boat(this); b.group.visible = true; keepAll(b.group, fresh); } const rel = p => V(...p).applyMatrix4(b.group.matrixWorld).toArray(); let c = ac && ac.cam ? ac.cam : s.c; if (s.rel) c = { p: rel(s.rel.p), l: rel(s.rel.l), fov: s.rel.fov };
    const names = ['man', 'w3', 'w4']; (s.kneels ? [['man', put(KNEEL, -46.2, F, -2.0, E)]] : s.who || []).forEach(([, P], i) => { const f = this.who(s.worn ? 'hat' : names[i], P, 0.0); if (s.worn) for (const [n, bone] of [['helmet', 4], ['worn_bag', 0], ['belt', 0]]) { const q = on(n), M = new THREE.Matrix4().fromArray(f.data, bone * 16); q.group.matrixAutoUpdate = false; q.group.matrix.copy(M); if (n === 'worn_bag' && !q.fitted) { q.fit(f); q.fitted = 1; } q.set(t, { worn: 1, bones: [0, 1, 2, 3, 4].map(k => new THREE.Matrix4().fromArray(f.data, k * 16)) }); keepAll(q.group, fresh); } });
    if (s.in) { const q = b.spots[s.in], w = rel([q[0], q[1], q[2]]); this.who('man', put(lie(), w[0], w[1] - 0.0, w[2], E), 0); } if (s.ed) { const q = this.p.spots.far_kerb; this.who('eddie', put(body({ hip: [0, 0.125, 0], turn: [0, -0.6, 0], chest: [0, 0.3, 0], head: [0.2, -0.1, 0], l: { a: [0.17, 0.52], yaw: 0.25, k: [0.3, 1, 0.3] }, r: { a: [-0.16, 0.075, 0.84], q: eul(-0.35, -1.25, 0), k: [-0.35, 1, 0] } }), ...q), 0); } if (s.sniper) this.who('sniper', shoot, ROOM.y0);
    if (s.gun) { this.gun.visible = true; this.gun.position.set(WIN.x - 0.02, WIN.sill + 0.16, 75.10); this.gun.rotation.set(0.11, PI + 0.08, 0, 'YXZ'); this.gun.updateMatrixWorld(true); this.gun.traverse(o => { if (o.userData.m) o.userData.m.u.uM0.value.copy(o.matrixWorld); }); }
    if (s.rope) on('rope').set(t, { ...s.rope, fresh }); if (s.shop) { const q = this.p.spots.shop_place; on('shop', [q[0], q[1], q[2]], q[3]).set(t, { n: s.shop }); } if (s.crate) { const q = this.p.spots.crate_top; on('cup', [q[0] + 0.10, q[1], q[2] + 0.06], 0.5).set(t, {}); L.push(...T.cup.puffs); on('radio', [q[0] + 0.02, q[1], q[2] - 0.13], 0.25).set(t, { press: 0 }); }
    if (s.small) { const y = ground(-44.5, 0.3); on('orange', [-44.33, y + 0.046, 0.42], 0.4); on('radio', [-44.62, y, 0.30], 0.6).set(t, { press: 1, turn: 0.6 }); on('cup', [-44.45, y, 0.16], -0.4).set(t, {}); L.push(...T.cup.puffs); on('helmet', [-44.82, y, 0.02], 0.9).set(t, { worn: 0 }); T.helmet.group.matrixAutoUpdate = true; } if (s.drop) on('water_drop').set(t, { at: b.at('drip').slice(0, 3), moved: 0.072, fall: 0.475, dots: 3 });
    if (s.onsill) { const a = this.p.spots.sill_radio, c = this.p.spots.sill_cup; on('radio', a.slice(0, 3), a[3] + PI).set(t, {}); on('cup', c.slice(0, 3), c[3]).set(t, {}); L.push(...T.cup.puffs); } if (s.scope) { on('scope').set(t, { r: 0.9 }); U.uFog.value *= 0.35; } if (s.burst) L.push(...snowBurst(s.burst, [44.3, 0.1, 0], 1)); for (const n of ['rope', 'shop', 'cup', 'radio', 'orange', 'water_drop']) if (T[n].group.visible) keepAll(T[n].group, 1); if (s.small) keepAll(T.helmet.group, 1);
    const C = this.cam; C.fov = c.fov; C.near = s.light ? 0.03 : 0.05; C.position.set(...c.p); C.up.set(0, 1, 0); C.lookAt(...c.l); C.updateMatrixWorld(true); C.updateProjectionMatrix(); U.uVP0.value.copy(U.uVP.value); U.uVP.value.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse.copy(C.matrixWorld).invert()); if (fresh) U.uVP0.value.copy(U.uVP.value); this.new = 0; this.l = c.l; }
  runs(n, d, a, t) { const q = n === 'boat' ? this.b : this.t[n], o = (this.S['r' + d] ||= q.DO[d]({ ground, ...a })).at(Math.max(0, t)); q.group.visible = true; q.group.position.set(...o.p); q.group.quaternion.fromArray(o.q); q.set(t, o.state || {}); keepAll(q.group, this.new); return o; }
  ropes(st) { const q = this.t.rope; q.group.visible = true; q.set(0, { ...st, fresh: this.new }); this.puff.push(...q.puffs.slice(0, 80)); }
  view() { this.puffs.set(this.puff, this.cam); return { sh: { at: this.l, r: this.S.sr || 2.6 }, dof: null }; } }
