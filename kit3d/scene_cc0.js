// A bare place to look at the library's movements: one case of cases_cc0.js each SLOT seconds, then the film. Grid lines every half metre show whether a foot slides.
import * as THREE from 'three';
import { CASES, SLOT, poseAt } from './cases_cc0.js';
import { MEN } from './scene_ice.js';
import { Figure } from './figure.js';
import { U, geo, thing, mats, hex } from './paint.js';
import { Hard } from './sdf.js';
const D = 1 / 30;
export const SHOTS = CASES.map((c, i) => ({ n: c.n, a: i * SLOT, b: i * SLOT + (c.n === 'film' ? 24 : SLOT - 0.1), c })), PRE = 0.4, LEN = SHOTS.at(-1).b;
const solid = (sc, f, o = {}) => { const h = new Hard(); f(h); const m = thing(geo([h.done()]), mats({}, {}, o)); sc.add(m); return m; };
const AZ = { walk: 75, walk_formal: 75, jog: 75, sprint: 75, crouch_walk: 70, carry: 60, push: 80, swim: 75, slide: 75, roll: 75, climb: 75, jump: 45, sit_down: 70, stand_up: 70, sit: 55, drive: 55, pistol_aim: 75, pistol_shoot: 75, pistol_ready: 70, punch: 70, jab: 70, yes: 70, no: 20, consume: 60, chop: 60, water: 65, knocked_back: 80, fall_dead: 80, get_up: 80, rail_lean: 75, rail_call: 75, film: 68 };
export class World {
  constructor(log) {
    this.log = log; this.sc = new THREE.Scene(); this.f = {}; this.cam = new THREE.PerspectiveCamera(30, 1, 0.05, 1500);
    this.floor = solid(this.sc, g => g.quad([-40, 0, 60], [40, 0, 60], [40, 0, -40], [-40, 0, -40], [0.80, 0.80, 0.78], 8), { noink: 1, nosh: 1 }); this.floor.userData.nosh = 1;
    this.grid = solid(this.sc, g => { for (let i = -16; i <= 60; i++) g.box(0, 0.001, i * 0.5, 4, 0.001, 0.007, hex('#55606c'), 5); for (let i = -8; i <= 8; i++) g.box(i * 0.5, 0.001, 12, 0.007, 0.001, 20, hex('#55606c'), 5); }, { noink: 1, nosh: 1 });
    const wood = hex('#8a6a48'), iron = hex('#4a4d52');
    const prop = f => { const m = solid(this.sc, f); m.visible = false; return m; };
    this.P = {
      chair: prop(g => { g.box(0, 0.445, 0, 0.23, 0.022, 0.21, wood, 5); g.box(0, 0.74, -0.21, 0.22, 0.24, 0.018, wood, 5); for (const x of [-0.2, 0.2]) for (const z of [-0.18, 0.18]) g.box(x, 0.215, z, 0.022, 0.215, 0.022, wood, 5); }),
      table: prop(g => { g.box(0, -0.02, 0, 0.38, 0.02, 0.22, wood, 5); for (const x of [-0.34, 0.34]) g.box(x, -0.42, 0, 0.025, 0.40, 0.025, wood, 5); }),
      crate: prop(g => g.box(0, 0.64, 0.25, 0.36, 0.64, 0.25, wood, 5)),
      rail: prop(g => { g.box(0, 0, 0, 0.8, 0.025, 0.03, iron, 5); for (const x of [-0.75, 0.75]) g.box(x, -0.5, 0, 0.022, 0.5, 0.022, iron, 5); }),
      ledge: prop(g => g.box(0, 0.5, 0.8, 0.8, 0.5, 0.8, hex('#8a867f'), 5)),
      lamp: prop(g => { g.box(0, -0.13, 0, 0.055, 0.075, 0.055, hex('#e8b04a'), 5); g.box(0, -0.04, 0, 0.012, 0.03, 0.012, iron, 5); }),
      torch: prop(g => { g.box(0, 0.09, 0, 0.018, 0.17, 0.018, wood, 5); g.box(0, 0.30, 0, 0.04, 0.05, 0.04, hex('#e06a2a'), 5); }),
      gun: prop(g => { g.box(0, 0.015, 0.05, 0.016, 0.022, 0.09, iron, 5); g.box(0, -0.04, -0.02, 0.014, 0.045, 0.022, iron, 5); }),
      can: prop(g => { g.box(0, -0.09, 0.02, 0.065, 0.075, 0.095, iron, 5); g.box(0, -0.005, 0.02, 0.012, 0.012, 0.07, iron, 5); g.box(0, -0.085, 0.17, 0.012, 0.012, 0.07, iron, 5); }),
      axe: prop(g => { g.box(0, 0, 0.28, 0.016, 0.016, 0.30, wood, 5); g.box(0, -0.06, 0.55, 0.012, 0.07, 0.05, iron, 5); }) };
  }
  need() { if (!this.f.man) { const f = this.f.man = new Figure('man', { ...MEN.man, fine: 0 }, this.log); this.sc.add(f.o); } return this.f.man; }
  begin(S) {
    this.S = S; const f = this.need(), c = S.c; f.o.visible = true; f.fresh = 1; for (const q of f.cl) { q.first = true; q.had = 0; q.calm = 0; }
    for (const n in this.P) { this.P[n].visible = false; this.P[n].traverse(x => { x.userData.last = null; }); }
    const water = c.n === 'swim' || c.n === 'tread_water'; this.floor.visible = !water; this.water = water; this.first = 1;
    // where the things of each movement stand
    this.fix = [];
    for (const s of c.segs) {
      const q = s.r, n = s.n, w = (x, y, z) => [s.from[0] + x * Math.cos(s.yaw) + z * Math.sin(s.yaw), y, s.from[1] - x * Math.sin(s.yaw) + z * Math.cos(s.yaw)];
      const local = P => { const o = {}; for (const k of ['hip', 'hL', 'hR', 'aL', 'aR']) { const dx = P[k][0] - s.from[0], dz = P[k][2] - s.from[1]; o[k] = [dx * Math.cos(s.yaw) - dz * Math.sin(s.yaw), P[k][1], dx * Math.sin(s.yaw) + dz * Math.cos(s.yaw)]; } return o; };
      const all = Array.from({ length: 41 }, (_, i) => local(q.pose(q.len * i / 40))), put = (name, p, t0, t1) => this.fix.push({ name, p, yaw: s.yaw, t0, t1 });
      if (n === 'sit_down') put('chair', w(0, 0, -0.29), s.t - 0.05, s.t + q.len + 1.4);
      if (['sit', 'sit_talk', 'drive', 'stand_up'].includes(n)) { if (!this.fix.some(x => x.name === 'chair')) put('chair', w(0, 0, -0.01), s.t - 9, 1e9); }
      if (n === 'pick_up') { let low = [0, 9, 0]; for (const P of all) for (const k of ['hL', 'hR']) if (P[k][2] > 0.25 && P[k][1] < low[1]) low = P[k]; put('table', w(0, low[1] - 0.03, low[2] + 0.12), s.t - 9, s.t + q.len + 0.4); }
      if (n === 'rail_lean' || n === 'rail_call') { const P = all[0]; put('rail', w(0, Math.min(P.hL[1], P.hR[1]) - 0.035, (P.hL[2] + P.hR[2]) / 2 + 0.03), s.t - 9, 1e9); }
      if (n === 'climb') { let z = 9; for (const P of all) if (Math.min(P.aL[1], P.aR[1]) > 0.98) z = Math.min(z, P.aL[2], P.aR[2]); put('ledge', w(0, 0, (z < 9 ? z : 1.4) - 0.22), s.t - 9, 1e9); }
    }
  }
  things(t) {
    for (const n in this.P) this.P[n].visible = false;
    const c = this.S.c, { P, s, u } = poseAt(c, Math.max(0, t)), set = (name, p, yaw, pitch = 0) => { const o = this.P[name]; o.visible = true; o.position.set(...p); o.rotation.set(pitch, yaw, 0, 'YXZ'); o.updateMatrixWorld(true); o.traverse(x => { if (!x.userData.m) return; x.userData.m.u.uM0.value.copy(x.userData.last || x.matrixWorld); (x.userData.last ||= new THREE.Matrix4()).copy(x.matrixWorld); }); };
    for (const f of this.fix) if (t >= f.t0 && t <= f.t1) set(f.name, f.p, f.yaw);
    const hand = (k, out) => [P['h' + k][0] + P['d' + k][0] * out, P['h' + k][1] + P['d' + k][1] * out, P['h' + k][2] + P['d' + k][2] * out], aim = k => { const d = P['d' + k], l = Math.hypot(...d); return [Math.atan2(d[0], d[2]), -Math.asin(d[1] / l)]; };
    if (s.n === 'push') { const fw = [Math.sin(s.yaw), Math.cos(s.yaw)], a = Math.min(...['hL', 'hR'].map(k => P[k][0] * fw[0] + P[k][2] * fw[1])) + 0.07, mid = (P.hL[0] + P.hR[0]) / 2 * fw[1] - (P.hL[2] + P.hR[2]) / 2 * fw[0]; set('crate', [mid * fw[1] + a * fw[0], 0, -mid * fw[0] + a * fw[1]], s.yaw); }
    if (s.n === 'lantern') set('lamp', hand('R', 0.07), s.yaw);
    if (s.n === 'torch') set('torch', hand('L', 0.06), s.yaw);
    if (s.n.startsWith('pistol')) set('gun', hand('R', 0.08), ...aim('R'));
    if (s.n === 'water') set('can', hand('R', 0.06), aim('R')[0]);
    if (s.n === 'chop') set('axe', hand('R', 0.05), ...aim('R'));
  }
  step(T) {
    const t = T - this.S.a, f = this.need(), { P } = poseAt(this.S.c, Math.max(0, t)); U.uTime.value = Math.max(0, t);
    f.step(P, D, () => [0, 0, 0], this.water ? -2 : 0); f.face(); this.things(t);
    // the camera goes along with him
    const c = this.S.c; let x = 0, z = 0; const K = c.n === 'film' ? [-0.6, -0.3, 0, 0.3, 0.6] : [0];
    for (const k of K) { const H = poseAt(c, Math.max(0, Math.min(c.len, t + k))).P.hip; x += H[0] / K.length; z += H[2] / K.length; }
    const az = (AZ[c.n] ?? 50) * Math.PI / 180, R = c.n === 'film' ? 5.4 : ['jog', 'sprint', 'knocked_back', 'fall_dead'].includes(c.n) ? 5.4 : 4.6;
    const y = c.n === 'climb' ? 1.35 : this.water ? 0.1 : 0.92, l = [x, y, z], C = this.cam; this.look = l;
    C.fov = 30; C.position.set(x + Math.sin(az) * R, y + 0.55, z + Math.cos(az) * R); C.up.set(0, 1, 0); C.lookAt(...l); C.updateMatrixWorld(true); C.updateProjectionMatrix();
    U.uVP0.value.copy(U.uVP.value); U.uVP.value.multiplyMatrices(C.projectionMatrix, C.matrixWorldInverse.copy(C.matrixWorld).invert()); if (this.first) { U.uVP0.value.copy(U.uVP.value); this.first = 0; }
  }
  view() { return { sh: { at: this.look, r: 2.4 }, dof: null }; }
}
