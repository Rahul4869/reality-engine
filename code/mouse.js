// MOUSE: the same parts as the man (lofts + ink), four legs, a tail that lags by a wave.
import * as THREE from 'three';
import { mat } from './ink.js'; import { V, Loft, tube, table, ball } from './shapes.js'; import { lerp, clamp } from './motion.js';
const C = { fur: '#8f8a93', furSh: '#635f70', belly: '#d9cfc6', pink: '#ff9bab', pinkSh: '#dd6f86', ink: '#170f1c' };
export class Mouse {
  constructor() {
    const r = this.root = new THREE.Group(), M = (c, s, o = {}) => mat(c, { fig: 1, shade: s, ...o }); this.L = {}; const add = (n, m, p = r, o = { line: 0.8 }) => this.L[n] = new Loft(m, o).addTo(p);
    const fur = M(C.fur, C.furSh), pink = M(C.pink, C.pinkSh); add('body', fur); add('tail', pink, r, { line: 0.7 }); for (const n of ['a', 'b', 'c', 'd']) { add('leg' + n, fur); add('paw' + n, pink, r, { line: 0.6 }); }
    const h = this.head = new THREE.Group(); r.add(h); add('skull', fur, h); tube(this.L.skull, [V(0, 0, -0.03), V(0, 0.0, 0.02), V(0, -0.012, 0.066)], s => table([[0, 0.040, 0.038], [0.35, 0.043, 0.04], [0.7, 0.026, 0.024], [1, 0.013, 0.012]], s), V(0, 1, 0), { n: 12, S: 16 });
    h.add(ball(0.010, 0.009, 0.009, C.pink, 0, -0.010, 0.083, { fig: 1, shade: C.pinkSh, line: 0.6 })); this.ears = []; this.lids = []; this.pup = [];
    for (const s of [-1, 1]) { const e = new THREE.Group(); e.position.set(s * 0.030, 0.026, -0.020); const out = ball(0.044, 0.044, 0.010, C.fur, 0, 0.034, 0, { fig: 1, shade: C.furSh, line: 0.8 }), inn = ball(0.034, 0.034, 0.008, C.pink, 0, 0.034, 0.006, { fig: 1, shade: C.pinkSh, line: 0 }); e.add(out, inn); e.rotation.set(-0.15, s * 0.35, -s * 0.75); h.add(e); this.ears.push(e);
      const w = ball(0.0165, 0.0165, 0.0115, '#fff4dd', s * 0.020, 0.013, 0.030, { fig: 1, shade: '#d8c4a0', line: 0.6 }); w.rotation.y = s * 0.55; h.add(w); const p = ball(0.0066, 0.0072, 0.004, C.ink, 0, -0.001, 0.0100, { fig: 1, line: 0 }); w.add(p); this.pup.push(p); const l = ball(0.0180, 0.0180, 0.0135, C.fur, 0, 0.0, 0, { fig: 1, shade: C.furSh, line: 0.5 }); l.scale.set(1, 0.5, 1); l.position.y = 0.010; w.add(l); this.lids.push(l);
      for (const q of [-1, 0, 1]) { const wh = new THREE.Mesh(new THREE.CylinderGeometry(0.0009, 0.0005, 0.05, 4), mat(C.ink, { fig: 1, glow: 1 })); wh.position.set(s * 0.034, -0.012 + q * 0.007, 0.060); wh.rotation.z = Math.PI / 2 + q * 0.25 * s; h.add(wh); } 
      const ck = ball(0.020, 0.019, 0.019, C.fur, s * 0.017, -0.016, 0.040, { fig: 1, shade: C.furSh, line: 0.7 }); h.add(ck); (this.cheeks ||= []).push(ck); }
  }
  // x,y,z = ground under the body; yaw; rear 0 on four feet .. 1 sitting up; run = phase; len stretch; hp head pitch; chew 0..1; lid
  apply(P) {
    const r = this.root, k = P.rear || 0, len = P.len || 1, t = P.t || 0; r.position.set(P.x, P.y, P.z); r.rotation.set(0, P.yaw || 0, 0); r.rotateX(P.tilt || 0); const sz = P.size || 1.15; r.scale.set(sz / Math.sqrt(len) * (1 + (P.sq || 0) * 0.5), sz / Math.sqrt(len) * (1 - (P.sq || 0)), sz * len);
    const ph = (P.run || 0) * 2 * Math.PI, on = P.on ?? 0, b = on * 0.016 * Math.sin(ph), fl = on * 0.30 * Math.sin(ph + 0.8), low = P.low || 0;
    const rump = V(0, lerp(0.046, 0.044, k) - low * 0.012 + b * 0.6, lerp(-0.060, -0.030, k)), mid = V(0, lerp(0.060, 0.082, k) - low * 0.022 + b + Math.abs(fl) * 0.02, lerp(-0.005, -0.022, k)), ch = V(0, lerp(0.056, 0.125, k) - low * 0.022 + b * 1.2, lerp(0.050, 0.004, k)); const br = 1 + 0.03 * Math.sin(t * 9);
    tube(this.L.body, [rump, mid, ch], s => table([[0, 0.044, 0.042], [0.4, 0.047 * br, 0.045 * br], [0.75, 0.037, 0.036], [1, 0.029, 0.029]], s), V(0, 0.4, 1), { n: 16, S: 24, round: 0.5 });
    const hd = V(0, lerp(0.082, 0.158, k) - low * 0.034 + b * 1.4 + (P.hy || 0), lerp(0.082, 0.020, k) + (P.hz || 0)); this.head.position.copy(hd); this.head.rotation.set((P.hp || 0) + fl * 0.3, P.hyaw || 0, P.hr || 0);
    const cw = P.chew ? P.chew * (0.5 + 0.5 * Math.sin(t * 2 * Math.PI * 5.5)) : 0; this.cheeks.forEach((c, i) => { const g = (P.puff || 0), a = g * (1 + 0.28 * Math.sin(t * 2 * Math.PI * 5.5 + i * 2)); c.scale.setScalar(0.75 + a * 0.75); });
    this.L.skull.obj.scale.set(1, 1 - 0.05 * cw, 1); this.ears.forEach((e, i) => { const s = i ? 1 : -1; e.rotation.set(-0.15 - (P.ear || 0) * 0.9 + 0.05 * Math.sin(t * 8 + i), s * 0.35, -s * (0.75 + 0.06 * Math.sin(t * 6 + i * 2) + (P.ear || 0) * 0.2)); });
    const lid = clamp(P.lid ?? 0.4); this.lids.forEach(l => { l.position.y = lerp(0.017, 0.001, lid); l.scale.y = lerp(0.25, 1.02, lid); }); this.pup.forEach(p => { p.position.x = (P.px || 0) * 0.006; p.position.y = -0.001 + (P.py || 0) * 0.005; });
    const F = (n, sx, z, hip, phs) => { const q = ph + phs, sw = Math.sin(q) * 0.040 * on, li = Math.max(0, Math.cos(q)) * 0.022 * on; const st = P.stretch || 0; const foot = V(sx * 1.15, 0.006 + li + st * 0.03, z + sw + st * (z > 0 ? 0.05 : -0.06)); return [hip, hip.clone().lerp(foot, 0.5).add(V(sx * 0.4, 0.006, z > 0 ? -0.012 : 0.016)), foot]; };
    for (const [n, s, front, p] of [['a', 1, 1, 0], ['b', -1, 1, 0.7], ['c', 1, 0, Math.PI], ['d', -1, 0, Math.PI + 0.7]]) { let j = front ? F(n, s * 0.022, 0.048, ch.clone().add(V(s * 0.018, -0.010, -0.004)), p) : F(n, s * 0.032, lerp(-0.045, 0.012, k), rump.clone().add(V(s * 0.028, -0.006, 0.01)), p);
      if (front && k > 0) { const up = V(s * 0.020, hd.y - 0.030 + 0.006 * cw + (P.paw || 0), hd.z + 0.050); j = j.map((v, i) => v.clone().lerp(i === 2 ? up : i === 1 ? V(s * 0.042, ch.y - 0.026, ch.z + 0.022) : v, k)); }
      tube(this.L['leg' + n], j, q => front ? 0.0095 : lerp(0.019, 0.010, q), V(0, 0, 1), { n: 8, S: 9 }); const e = j[2]; tube(this.L['paw' + n], [e.clone().add(V(0, 0, -0.004)), e.clone().add(V(0, front && k > 0.5 ? 0.006 : -0.001, front ? 0.014 : 0.026))], () => 0.0085, V(0, 1, 0), { n: 4, S: 8 }); }
    const T = []; for (let i = 0; i < 7; i++) { const s = i / 6; T.push(V(Math.sin(t * 7 - s * 4) * 0.045 * s * (1 + on) + (P.tailx || 0) * s * s, rump.y - 0.012 + (P.tail ?? 0.06) * Math.sin(s * 2.6) + s * s * (P.tailUp || 0) + 0.02 * s * Math.sin(t * 9 - s * 5), rump.z - 0.035 - s * 0.17)); } tube(this.L.tail, T, s => 0.0082 * (1 - s * 0.7), V(1, 0, 0), { n: 20, S: 8, round: 0.5 });
  }
}
