// FIGURE: a jointed man built from a LOOK (data). apply(P) takes joint numbers, never drawings.
import * as THREE from 'three';
import { mat, inked, inkMat } from './ink.js';
import { V, Loft, oval, tube, table, ball, drawTex } from './shapes.js';
import { Spring, clamp, lerp } from './motion.js';
import { drawFace, BOX, SCALE, FACES } from './face.js';
const Q = () => new THREE.Quaternion(), AX = V(1, 0, 0), AY = V(0, 1, 0), AZ = V(0, 0, 1);
const rx = a => Q().setFromAxisAngle(AX, a), ry = a => Q().setFromAxisAngle(AY, a), rz = a => Q().setFromAxisAngle(AZ, a), A = a => V(a[0], a[1], a[2]);

export const HERO = {
  skin: '#ea965b', skinSh: '#cb7446', lid: '#d9844f', stubble: '#c98258', tick: '#4a2618', white: '#fff4dd', ink: '#170f1c', brow: '#1d141c', mouth: '#4a1420', tongue: '#d9606a',
  hair: '#33262f', hairSh: '#1f161d', card: '#64893b', cardSh: '#456428', band: '#4c6f2d', bandLine: '#2f4a1d', tee: '#f7ead0', teeSh: '#d8c4a0', legs: '#434669', legsSh: '#2f3150',
  shoe: '#8a4e2b', shoeSh: '#633418', sole: '#3a2016', sock: '#ff7d1c', sockSh: '#db5c0c', sock2: '#33334a', rim: '#5a2f22',
};
export const DIM = { hip: 0.745, thigh: 0.35, shin: 0.34, up: 0.265, fore: 0.245, sp1: 0.25, sp2: 0.275 };
const HEAD = [[0, 0.050, 0.120, 0.02, 2.6], [0.012, 0.070, 0.136, -0.01, 2.8], [0.05, 0.098, 0.142, -0.045, 3], [0.09, 0.122, 0.139, -0.085, 3], [0.14, 0.139, 0.135, -0.118, 2.9], [0.20, 0.147, 0.133, -0.145, 2.8], [0.28, 0.150, 0.132, -0.16, 2.6], [0.34, 0.136, 0.112, -0.15, 2.4], [0.385, 0.09, 0.06, -0.1, 2.2], [0.40, 0.03, 0.0, -0.05, 2], [0.402, 0.001, -0.02, -0.024, 2]];
// clumps: x,y,z, radius, stretch, lag group ; hooks: base, bend dir
const CLUMPS = [[0, 0.405, 0.055, 0.074, 0], [-0.085, 0.395, 0.06, 0.066, 0], [0.085, 0.4, 0.05, 0.068, 0], [-0.03, 0.452, 0.0, 0.07, 1], [0.055, 0.448, -0.02, 0.07, 1], [-0.115, 0.42, -0.02, 0.066, 1], [0.13, 0.415, -0.03, 0.066, 1], [0, 0.44, -0.09, 0.075, 2], [-0.09, 0.42, -0.11, 0.07, 2], [0.095, 0.42, -0.115, 0.07, 2],
  [-0.155, 0.355, 0.015, 0.06, 1], [0.16, 0.35, 0.01, 0.06, 1], [-0.17, 0.33, -0.06, 0.066, 2], [0.172, 0.33, -0.065, 0.066, 2], [-0.155, 0.265, -0.1, 0.06, 2], [0.157, 0.265, -0.1, 0.06, 2], [-0.12, 0.34, -0.155, 0.072, 2], [0.12, 0.34, -0.155, 0.072, 2], [0, 0.36, -0.175, 0.078, 2],
  [-0.115, 0.255, -0.155, 0.062, 2], [0.115, 0.255, -0.155, 0.062, 2], [0, 0.27, -0.185, 0.072, 2], [-0.075, 0.19, -0.15, 0.055, 2], [0.075, 0.19, -0.15, 0.055, 2], [0, 0.185, -0.165, 0.056, 2],
  [-0.128, 0.372, 0.07, 0.047, 0], [-0.052, 0.392, 0.105, 0.045, 0], [0.036, 0.402, 0.102, 0.043, 0], [0.122, 0.38, 0.065, 0.047, 0], [-0.150, 0.322, 0.03, 0.036, 1], [0.152, 0.322, 0.028, 0.036, 1]];
const HOOKS = [[[-0.10, 0.462, 0.02], [-0.150, 0.505, 0.02], [-0.125, 0.545, 0.02], 1], [[0.03, 0.50, -0.01], [0.045, 0.575, -0.01], [0.105, 0.555, -0.01], 1], [[0.12, 0.465, 0.02], [0.175, 0.495, 0.02], [0.185, 0.45, 0.02], 1], [[-0.16, 0.42, 0], [-0.225, 0.45, 0], [-0.235, 0.395, 0], 1], [[0.165, 0.42, -0.02], [0.23, 0.44, -0.02], [0.24, 0.385, -0.02], 1], [[0.2, 0.31, -0.05], [0.25, 0.3, -0.05], [0.235, 0.255, -0.05], 2], [[-0.2, 0.3, -0.06], [-0.25, 0.285, -0.06], [-0.23, 0.24, -0.06], 2],
  [[0.0, 0.40, 0.138], [-0.022, 0.335, 0.150], [0.012, 0.318, 0.152], 0], [[0.085, 0.385, 0.11], [0.112, 0.34, 0.120], [0.088, 0.322, 0.130], 0], [[0, 0.42, -0.24], [0.0, 0.41, -0.29], [0.0, 0.35, -0.28], 2]];

export class Figure {
  constructor(look = HERO) {
    this.look = look; const L = look, root = this.root = new THREE.Group(); root.matrixAutoUpdate = false; this.lofts = {};
    const M = (c, s, o = {}) => mat(c, { fig: 1, shade: s, ...o });
    const m = { skin: M(L.skin, L.skinSh), card: M(L.card, L.cardSh), band: M(L.band, L.cardSh, { stripe: 46, stripeCol: L.bandLine }), cuff: M(L.band, L.cardSh), tee: M(L.tee, L.teeSh), legs: M(L.legs, L.legsSh), shoe: M(L.shoe, L.shoeSh), sole: M(L.sole, L.sole), sock: M(L.sock, L.sockSh), sock2: M(L.sock2, L.sock2) };
    const add = (n, mm, o) => this.lofts[n] = new Loft(mm, o).addTo(root);
    add('pelvis', m.legs); add('tee', m.tee); add('shell', m.card); add('hem', m.cuff); add('band', m.band, { line: 0.8 }); add('neck', m.skin);
    for (const s of 'LR') { add('leg' + s, m.legs); add('cuffleg' + s, m.legs, { line: 0.8 }); add('ank' + s, s === 'R' ? m.sock : m.sock2); add('foot' + s, s === 'R' ? m.sock : m.shoe); if (s === 'L') add('sole' + s, m.sole); add('arm' + s, m.card); add('cuff' + s, m.cuff, { line: 0.8 }); add('palm' + s, m.skin); for (let i = 0; i < 5; i++) add('f' + s + i, m.skin, { line: 0.8 }); }
    // head
    const h = this.head = new THREE.Group(); root.add(h);
    const W = Math.round(BOX[2] * SCALE), H = Math.round(BOX[3] * SCALE); this.tex = drawTex(W, H, () => {}, {});
    const sk = M(L.skin, L.skinSh, { map: this.tex, box: new THREE.Vector4(...BOX), th: 0.02 });
    new Loft(sk).addTo(h).set(HEAD.map(([y, a, f, b, n]) => ({ c: V(0, y, (f + b) / 2), u: V(1, 0, 0), v: V(0, 0, 1), pts: oval(a, (f - b) / 2, (f - b) / 2, n, 40) })));
    // nose: a wedge; the hull draws its line only where it stands out
    const N = [[0, 0.232, 0.126], [0, 0.124, 0.212], [-0.031, 0.114, 0.126], [0.031, 0.114, 0.126], [0, 0.110, 0.126], [-0.013, 0.117, 0.198], [0.013, 0.117, 0.198]], F = [[0, 1, 6], [0, 6, 3], [0, 5, 1], [0, 2, 5], [1, 5, 6], [5, 2, 4], [5, 4, 6], [6, 4, 3]];
    const ng = new THREE.BufferGeometry(); ng.setAttribute('position', new THREE.Float32BufferAttribute(F.flat().flatMap(i => N[i]), 3)); ng.setAttribute('uv', new THREE.Float32BufferAttribute(new Array(F.length * 6).fill(0), 2)); ng.computeVertexNormals();
    h.add(inked(ng, M(L.skin, L.skinSh, { th: -0.1 }), { smooth: true, cast: false, line: 0.85 }));
    for (const s of [-1, 1]) { const e = ball(0.018, 0.042, 0.033, L.skin, s * 0.152, 0.185, -0.015, { fig: 1, shade: L.skinSh }); e.rotation.y = s * 0.35; e.rotation.x = -0.12; h.add(e);
      const arc = new THREE.Mesh(new THREE.TorusGeometry(0.02, 0.0028, 6, 16, 3.6), inkFlat(L.ink)); arc.position.set(s * 0.169, 0.188, -0.012); arc.rotation.set(0, s * (Math.PI / 2 - 0.1), s > 0 ? -0.4 : -0.4); h.add(arc);
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.0565, 0.0046, 8, 40), inkFlat(L.rim)); rim.position.set(s * 0.0655, 0.211, 0.146); rim.rotation.y = s * 0.10; h.add(rim);
      const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.0042, 0.0042, 0.155, 6), inkFlat(L.rim)); arm.position.set(s * 0.139, 0.219, 0.068); arm.rotation.set(Math.PI / 2, 0, s * 0.17); h.add(arm); }
    const br = new THREE.Mesh(new THREE.TorusGeometry(0.0115, 0.0044, 6, 12, Math.PI), inkFlat(L.rim)); br.position.set(0, 0.216, 0.151); h.add(br);
    // hair: a cap that stays, clumps and hooks that lag
    const hm = M(L.hair, L.hairSh, { th: 0.3 }); const cap = new THREE.SphereGeometry(1, 32, 20); cap.scale(0.160, 0.128, 0.165); cap.computeVertexNormals(); const cg = inked(cap, hm); cg.position.set(0, 0.338, -0.045); h.add(cg);
    this.clumps = CLUMPS.map(([x, y, z, r, g], i) => { const e = ball(r * (1 + 0.12 * Math.sin(i * 3.1)), r * (0.94 + 0.1 * Math.cos(i * 1.7)), r, L.hair, x, y, z, { fig: 1, shade: L.hairSh, th: 0.3, s: 20, s2: 14, line: 0.9 }); h.add(e); return { o: e, p: V(x, y, z), g, k: 0.6 + r * 6 }; });
    for (const [a, b, c, g] of HOOKS) { const lf = new Loft(hm, { line: 0.8 }); const grp = new THREE.Group(); lf.addTo(grp); const c2 = A(c).add(A(c).sub(A(b)).multiplyScalar(0.12)).lerp(A(a), 0.18); tube(lf, [A(a), A(b), A(c), c2], s => 0.024 * (1 - s) ** 0.75 + 0.003, V(0, 0, 1), { n: 12, S: 8, round: 0.5 }); h.add(grp); this.clumps.push({ o: grp, p: V(), g, k: 1.5 }); }
    this.springs = { h0: new Spring(230, 12), h1: new Spring(170, 9), h2: new Spring(130, 9), hem: new Spring(110, 8), head: new Spring(150, 13) }; this.last = null;
  }
  reset() { for (const s of Object.values(this.springs)) s.reset(); this.last = null; }
  // skeleton only: joints from numbers
  joints(P) {
    const D = DIM, q = ry(P.yaw), qB = q.clone().multiply(rx(P.pitch || 0)).multiply(rz(P.bank || 0)), hip = V(P.x, (P.hipY ?? D.hip) + (P.dy || 0), P.z);
    const qHip = qB.clone().multiply(ry(P.hipYaw || 0)).multiply(rz(P.roll || 0)).multiply(rx(P.hipP || 0)), qC = qB.clone().multiply(ry(P.tw || 0)).multiply(rx(P.lean || 0)).multiply(rz(P.side || 0)), qM = qHip.clone().slerp(qC, 0.5);
    const p1 = hip.clone().add(V(0, D.sp1, 0).applyQuaternion(qM)), nb = p1.clone().add(V(0, D.sp2 + (P.shrug || 0) * 0.2, 0).applyQuaternion(qC));
    const lag = this.springs.head.x, qH = q.clone().multiply(ry(P.hy || 0)).multiply(rx((P.hp || 0) + lag[2] * 1.0)).multiply(rz((P.hr || 0) - lag[0] * 1.0));
    const nk = nb.clone().add(V(0, 0.088 + (P.neck || 0) + lag[1] * 0.12, 0.012 + (P.jut || 0)).applyQuaternion(qC.clone().slerp(qH, 0.45)));
    const J = { q, qB, hip, qHip, qC, qM, p1, nb, qH, nk, headPos: nk.clone().sub(V(0, 0.075, -0.04).applyQuaternion(qH)) };
    for (const s of ['L', 'R']) { const k = s === 'L' ? 1 : -1, a = P['a' + s] || {}, i = P['h' + s];
      const up = clamp(((a.sw || 0) - 1) * 0.04 + (P.shrug || 0) * 0.1, 0, 0.06); const sh = nb.clone().add(V(k * 0.158, -0.062 + up, (P['sf' + s] || 0)).applyQuaternion(qC));
      const o = (a.out ?? 0.12), sw = a.sw || 0, d1 = V(k * Math.sin(o), -Math.cos(o) * Math.cos(sw), Math.cos(o) * Math.sin(sw)), hint = A(a.hint || [-k * 0.35, 0.35, 1]).normalize(); const b = hint.addScaledVector(d1, -hint.dot(d1)).normalize(), d2 = d1.clone().multiplyScalar(Math.cos(a.el ?? 0.3)).addScaledVector(b, Math.sin(a.el ?? 0.3));
      let el = sh.clone().addScaledVector(d1.applyQuaternion(qC), D.up), wr = el.clone().addScaledVector(d2.applyQuaternion(qC), D.fore);
      if (i && i.w > 0) { const tg = wr.clone().lerp(A(i.p), i.w), pole = el.clone().lerp(sh.clone().add(A(i.pole || [k * 0.6, -0.6, -0.5]).applyQuaternion(q)), i.w); [el, wr] = ik(sh, tg, D.up, D.fore, pole, 1.45); }
      const dir = wr.clone().sub(el).normalize(), pn = V(-k, 0, 0.15).applyQuaternion(qC); if (a.palm) pn.lerp(A(a.palm).applyQuaternion(qC), 1); let hd = dir.clone(), hn = pn.addScaledVector(dir, -pn.dot(dir)).normalize(); hd.multiplyScalar(Math.cos(a.wr || 0)).addScaledVector(hn, Math.sin(a.wr || 0)); hn.addScaledVector(hd, -hn.dot(hd)).normalize();
      if (i && i.dir) { hd.lerp(A(i.dir), i.w).normalize(); hn.lerp(A(i.nor), i.w); hn.addScaledVector(hd, -hn.dot(hd)).normalize(); }
      J['arm' + s] = { sh, el, wr, hd, hn };
      // leg
      const hj = hip.clone().add(V(k * 0.078, -0.03, 0).applyQuaternion(qHip)), f = P['f' + s] || { p: [P.x, 0, P.z], yaw: P.yaw, pitch: 0, toe: 0 }; let qF = ry(f.yaw), qHeel = qF.clone().multiply(rx(f.pitch || 0)), qToe = qF.clone().multiply(rx(f.toe || 0)), ballP = A(f.p);
      if (P.trail) { const t = P.trail, kick = (P['kick' + s] || 0); const legDir = V(k * 0.10, -1, -0.12 + kick).normalize().applyQuaternion(qB); const an = hj.clone().addScaledVector(legDir, (D.thigh + D.shin) * (P.legLen || 0.97)); const qT = qB.clone().multiply(rx(1.15 + kick)); const bp = an.clone().add(V(0, -0.075, 0.115).applyQuaternion(qT)); ballP.lerp(bp, t); qHeel.slerp(qT, t); qToe.slerp(qT, t); }
      const ank = ballP.clone().add(V(0, 0.075, -0.115).applyQuaternion(qHeel)); const pole = hj.clone().add(ank).multiplyScalar(0.5).add(V(k * 0.10 + (f.knee || 0) * k, 0, 1).applyQuaternion(P.trail > 0.5 ? qB : q.clone().slerp(ry(f.yaw), 0.5)));
      const [kn, an2] = ik(hj, ank, D.thigh, D.shin, pole, 1.12); J['leg' + s] = { hj, kn, ank: an2, ballP: ballP.add(an2.clone().sub(ank)), qHeel, qToe };
    }
    return J;
  }
  // one step of the lagging parts
  sim(P, dt) {
    const J = this.joints(P), hp = V(0, 0.35, 0).applyQuaternion(J.qH).add(J.headPos), hi = J.nb.clone(); const l = this.last; this.last = { hp, hi, v: V(), w: V() };
    if (!l) return; const v = hp.clone().sub(l.hp).divideScalar(dt), w = hi.clone().sub(l.hi).divideScalar(dt); this.last.v = v; this.last.w = w; this.last.n = (l.n || 0) + 1; if (this.last.n < 3) return;
    const lim = (a, m) => { const L = a.length(); return L > m ? a.multiplyScalar(m / L) : a; }; const ac = lim(v.sub(l.v).divideScalar(dt), 28).applyQuaternion(J.qH.clone().invert()).multiplyScalar(-1), aw = lim(w.sub(l.w).divideScalar(dt), 28).applyQuaternion(J.q.clone().invert()).multiplyScalar(-1), S = this.springs;
    S.h0.step([ac.x * 0.35, ac.y * 0.35, ac.z * 0.35], dt); S.h1.step([ac.x * 0.4, ac.y * 0.4, ac.z * 0.4], dt); S.h2.step([ac.x * 0.4, ac.y * 0.4, ac.z * 0.4], dt); S.hem.step([aw.x * 1.0, aw.y * 0.6, aw.z * 1.0], dt); S.head.step([aw.x * 0.5, aw.y * 0.5, aw.z * 0.5], dt);
  }
  apply(P) {
    const J = this.J = this.joints(P), L = this.lofts, u = q => V(1, 0, 0).applyQuaternion(q), f = q => V(0, 0, 1).applyQuaternion(q), up = q => V(0, 1, 0).applyQuaternion(q);
    const br = 1 + 0.018 * (P.breath || 0);
    const spine = s => { // s: 0 hip .. 1 neck base
      const c = V(); let q; if (s < 0) { q = J.qHip.clone(); c.copy(J.hip).addScaledVector(up(q), s * 0.525); } else { const a = J.hip, b = J.p1, d = J.nb, m = b.clone().multiplyScalar(2).sub(a.clone().add(d).multiplyScalar(0.5)); const t = s; c.copy(a).multiplyScalar((1 - t) ** 2).addScaledVector(m, 2 * t * (1 - t)).addScaledVector(d, t * t); q = J.qHip.clone().slerp(J.qC, clamp(s * 1.15)); } return { c, q }; };
    const body = (tb, a, b, n, ex) => Array.from({ length: n }, (_, i) => { const s = lerp(a, b, i / (n - 1)), { c, q } = spine(s), [w, fr, bk] = table(tb, s), z = s > 0.3 ? br : 1; return { c, u: u(q), v: f(q), pts: oval(w, fr * z, bk, ex, 24) }; });
    L.pelvis.set(body([[-0.2, 0.001, 0.001, 0.001], [-0.19, 0.06, 0.05, 0.06], [-0.13, 0.122, 0.09, 0.1], [0, 0.14, 0.1, 0.108], [0.14, 0.13, 0.095, 0.095], [0.16, 0.12, 0.085, 0.085]], -0.2, 0.16, 9, 2.2));
    L.tee.set(body([[0.05, 0.12, 0.09, 0.09], [0.1, 0.132, 0.102, 0.098], [0.3, 0.132, 0.102, 0.098], [0.6, 0.15, 0.112, 0.1], [0.82, 0.155, 0.1, 0.1], [0.93, 0.1, 0.066, 0.082], [0.99, 0.066, 0.05, 0.06], [1, 0.01, 0.01, 0.01]], 0.05, 1, 16, 2.2));
    // open cardigan
    const hem = this.springs.hem.x, SH = [[-0.30, 0.176, 0.142, 0.146, 1.0], [-0.1, 0.168, 0.132, 0.136, 0.88], [0.15, 0.156, 0.124, 0.122, 0.70], [0.4, 0.156, 0.124, 0.118, 0.60], [0.65, 0.170, 0.128, 0.12, 0.62], [0.84, 0.168, 0.112, 0.118, 0.78], [0.95, 0.108, 0.080, 0.096, 1.05], [1.0, 0.082, 0.066, 0.078, 1.3], [1.02, 0.080, 0.064, 0.076, 1.35]];
    const openK = P.open || 0;
    const ringAt = (s, off = 0) => { const { c, q } = spine(s), [w, fr, bk, gap] = table(SH, s), low = clamp((0.45 - s) / 0.75), z = s > 0.3 ? br : 1; const sw = V(hem[0], hem[1] * 0.4, hem[2] - (P.hemB || 0)).multiplyScalar(low * low * 1.5).applyQuaternion(J.q); c.add(sw); const flare = 1 + low * clamp(Math.abs(hem[1]) * 2, 0, 0.15); return { c, uu: u(q), vv: f(q), w: (w + off) * flare, fr: (fr + off) * z * flare, bk: (bk + off) * flare, gap: gap + openK * low }; };
    const at = (r, th, off = 0) => { const n = 2.2, C = Math.sin(th), S = Math.cos(th); return [Math.sign(C) * Math.abs(C) ** (2 / n) * (r.w + off), Math.sign(S) * Math.abs(S) ** (2 / n) * ((S > 0 ? r.fr : r.bk) + off)]; }; // th from the front, + = his left
    const shell = (a, b, n, off, thick) => Array.from({ length: n }, (_, i) => { const r = ringAt(lerp(a, b, i / (n - 1)), off), pts = [], m = 24; for (let j = 0; j < m; j++) pts.push(at(r, lerp(r.gap, 2 * Math.PI - r.gap, j / (m - 1)))); for (let j = m - 1; j >= 0; j--) pts.push(at(r, lerp(r.gap + 0.02, 2 * Math.PI - r.gap - 0.02, j / (m - 1)), -thick)); return { c: r.c, u: r.uu, v: r.vv, pts }; });
    L.shell.set(shell(-0.28, 1.02, 18, 0, 0.014)); L.hem.set(shell(-0.32, -0.22, 4, 0.006, 0.024));
    const pa = []; const W3 = (r, th, off) => { const [a, b] = at(r, th, off); return r.c.clone().addScaledVector(r.uu, a).addScaledVector(r.vv, b); }; const out = (r, th) => W3(r, th, 0.03).sub(W3(r, th, 0)).normalize();
    const NB = 13; for (let i = 0; i < NB; i++) { const r = ringAt(lerp(-0.32, 0.99, i / (NB - 1))); pa.push([W3(r, -r.gap, 0.004), out(r, -r.gap)]); } { const r = ringAt(1.0); for (let i = 1; i < 6; i++) { const th = lerp(-r.gap, -2 * Math.PI + r.gap, i / 6); pa.push([W3(r, th, 0.006).addScaledVector(up(J.qC), 0.012), out(r, th)]); } } for (let i = NB - 1; i >= 0; i--) { const r = ringAt(lerp(-0.32, 0.99, i / (NB - 1))); pa.push([W3(r, r.gap, 0.004), out(r, r.gap)]); }
    L.band.set(pa.map(([c, o], i) => { const t = pa[Math.min(i + 1, pa.length - 1)][0].clone().sub(pa[Math.max(i - 1, 0)][0]).normalize(); const v = o.clone().addScaledVector(t, -o.dot(t)).normalize(); return { c, u: V().crossVectors(v, t), v, pts: oval(0.021, 0.011, 0.011, 4, 10) }; }));
    tube(L.neck, [J.nb.clone().addScaledVector(up(J.qC), -0.03), J.nk.clone().addScaledVector(up(J.qH), 0.05).addScaledVector(f(J.qH), -0.005)], s => 0.056 - 0.004 * s, f(J.qC), { n: 6, S: 16 });
    for (const s of ['L', 'R']) { const k = s === 'L' ? 1 : -1, a = J['arm' + s], g = J['leg' + s];
      const st = clamp(a.sh.distanceTo(a.el) / DIM.up, 0.8, 1.6), th = 1 / Math.sqrt(st);
      const cu = a.wr.clone().addScaledVector(a.wr.clone().sub(a.el).normalize(), -0.012);
      tube(L['arm' + s], [a.sh, a.el, cu], q => table([[0, 0.060], [0.35, 0.056], [0.55, 0.053], [1, 0.047]], q)[0] * th, V(0, 0, 1).applyQuaternion(J.qC), { n: 18, S: 14, round: 0.34, cap: [0.9, 0.3] });
      tube(L['cuff' + s], [cu.clone().lerp(a.el, 0.13), cu.clone().addScaledVector(a.wr.clone().sub(a.el).normalize(), 0.006)], () => 0.051 * th, V(0, 0, 1).applyQuaternion(J.qC), { n: 4, S: 14, cap: [0.3, 0.3] });
      this.hand(s, k, a, P['g' + s] || {});
      tube(L['leg' + s], [g.hj, g.kn, g.ank.clone().lerp(g.kn, 0.24)], q => table([[0, 0.086], [0.3, 0.074], [0.5, 0.062], [0.75, 0.056], [1, 0.057]], q)[0], V(0, 0, 1).applyQuaternion(J.qB), { n: 20, S: 16, round: 0.36, cap: [0.8, 0.1] });
      tube(L['cuffleg' + s], [g.ank.clone().lerp(g.kn, 0.30), g.ank.clone().lerp(g.kn, 0.21)], () => 0.060, V(0, 0, 1).applyQuaternion(J.qB), { n: 3, S: 16, cap: [0.2, 0.2] });
      tube(L['ank' + s], [g.ank.clone().lerp(g.kn, 0.3), g.ank], () => 0.039, V(0, 0, 1).applyQuaternion(J.qB), { n: 5, S: 12 });
      const F = s === 'R' ? [[-0.168, 0.03, 0.001], [-0.165, 0.045, 0.014], [-0.155, 0.075, 0.034], [-0.115, 0.105, 0.042], [-0.06, 0.094, 0.043], [0, 0.064, 0.049], [0.045, 0.05, 0.046], [0.075, 0.036, 0.03], [0.085, 0.016, 0.006], [0.087, 0.012, 0.001]] : [[-0.178, 0.04, 0.001], [-0.175, 0.05, 0.018], [-0.165, 0.09, 0.04], [-0.115, 0.118, 0.048], [-0.055, 0.102, 0.049], [0, 0.076, 0.056], [0.055, 0.066, 0.053], [0.092, 0.048, 0.036], [0.104, 0.02, 0.008], [0.106, 0.014, 0.001]];
      const rings = (y0, hh, ww) => F.map(([z, h, w]) => { const q = z < 0 ? g.qHeel : g.qToe, H = hh || h; const c = V(0, y0 + H / 2, z).applyQuaternion(q).add(g.ballP); return { c, u: u(q), v: up(q), pts: oval(w + ww, H / 2, H / 2, 2.6, 16) }; });
      L['foot' + s].set(rings(0.004, 0, 0)); if (s === 'L') L['sole' + s].set(rings(0, 0.022, 0.005));
    }
    this.head.position.copy(J.headPos); this.head.quaternion.copy(J.qH);
    for (const c of this.clumps) { const x = this.springs['h' + c.g].x; c.o.position.copy(c.p).add(V(clamp(x[0], -0.06, 0.06), clamp(x[1], -0.045, 0.06), clamp(x[2], -0.06, 0.06)).multiplyScalar(c.k)); }
    const face = { ...FACES.deadpan, ...(P.face || {}) }; const b = P.blink || 0; if (b) { face.lidL = lerp(face.lidL, 1, b); face.lidR = lerp(face.lidR, 1, b); }
    this.tex.redraw((g, W, H) => drawFace(g, W, H, face, this.look)); 
    // smear: stretch everything along one direction about a point
    const m = new THREE.Matrix4(); if (P.smear && P.smear.k !== 1) { const d = A(P.smear.d).normalize(), k = P.smear.k, w = 1 / Math.sqrt(k), o = A(P.smear.o || J.hip.toArray()); const e = new THREE.Matrix4().set(w + (k - w) * d.x * d.x, (k - w) * d.x * d.y, (k - w) * d.x * d.z, 0, (k - w) * d.x * d.y, w + (k - w) * d.y * d.y, (k - w) * d.y * d.z, 0, (k - w) * d.x * d.z, (k - w) * d.y * d.z, w + (k - w) * d.z * d.z, 0, 0, 0, 0, 1); m.makeTranslation(o.x, o.y, o.z).multiply(e).multiply(new THREE.Matrix4().makeTranslation(-o.x, -o.y, -o.z)); }
    this.root.matrix.copy(m); this.root.matrixWorldNeedsUpdate = true;
  }
  hand(s, k, a, g) { // g: { curl:[thumb,1,2,3,4], spread, size }
    const z = 1.14 * (g.size || 1), hd = a.hd, hn = a.hn, lat = V().crossVectors(hd, hn).multiplyScalar(k); // lat points to the thumb
    const at = (x, y, n) => a.wr.clone().addScaledVector(hd, x * z).addScaledVector(lat, y * z).addScaledVector(hn, n * z), L = this.lofts;
    tube(L['palm' + s], [at(-0.005, 0, 0), at(0.045, 0, 0), at(0.085, 0, 0.002)], q => table([[0, 0.027, 0.02], [0.4, 0.040, 0.021], [1, 0.043, 0.017]], q).map(v => v * z), hn, { n: 7, S: 16, cap: [0.6, 0.6], e: 2.4 });
    const c = g.curl || [0.3, 0.35, 0.4, 0.45, 0.5], sp = g.spread ?? 0.12, len = [0.062, 0.070, 0.078, 0.072, 0.058];
    for (let i = 0; i < 5; i++) { const pts = []; let p, d; if (i === 0) { p = at(0.022, 0.030, 0.004); d = lat.clone().multiplyScalar(0.85 - 0.5 * c[0]).addScaledVector(hd, 0.62).addScaledVector(hn, 0.25 + 0.7 * c[0]).normalize(); } else { const y = (2.5 - i) * 0.0225; p = at(0.082, y, 0); d = hd.clone().addScaledVector(lat, (2.5 - i) * sp).normalize(); }
      pts.push(p.clone()); const axis = i === 0 ? V().crossVectors(d, hn).normalize() : V().crossVectors(hd, hn).normalize(); const n = 3; for (let j = 0; j < n; j++) { d.applyAxisAngle(axis, c[i] * (i === 0 ? 0.35 : (j === 0 ? 0.85 : 0.95))); p = p.clone().addScaledVector(d, len[i] * z * [0.42, 0.32, 0.26][j]); pts.push(p); }
      tube(L['f' + s + i], pts, q => (i === 0 ? 0.0145 : 0.0125) * z * (1 - 0.12 * q), hn.clone().add(hd.clone().multiplyScalar(0.01)), { n: 11, S: 9, round: 0.45 }); }
  }
}
function inkFlat(c) { return mat(c, { fig: 1, glow: 1 }); }
function ik(a, t, l1, l2, pole, maxS) { // two bones; stretches up to maxS, else falls short
  let d = t.clone().sub(a), L = d.length(); const full = l1 + l2; let s = 1; if (L > full * 0.995) { s = Math.min(L / (full * 0.995), maxS); } l1 *= s; l2 *= s; const m = (l1 + l2) * 0.9995; if (L > m) { L = m; } if (L < Math.abs(l1 - l2) + 0.02) L = Math.abs(l1 - l2) + 0.02; d.normalize();
  const x = (l1 * l1 - l2 * l2 + L * L) / (2 * L), h = Math.sqrt(Math.max(l1 * l1 - x * x, 0)); const p = pole.clone().sub(a); p.addScaledVector(d, -p.dot(d)); if (p.lengthSq() < 1e-9) p.set(0, 0, 1); p.normalize();
  return [a.clone().addScaledVector(d, x).addScaledVector(p, h), a.clone().addScaledVector(d, L)];
}
